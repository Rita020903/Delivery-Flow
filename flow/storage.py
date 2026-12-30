"""SQLite event history and current snapshots, written in a single transaction."""
import csv
import io
import json
import re
import secrets
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from . import seed
from .domain import (BULK, FILTERS, STATES, Conflict, change, field, new_case, public_detail)
from .analytics import dashboard

HEADER=["id","scene","room","task","variant","batch","vendor","instruction","due","unit_price"]


def pack(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"))


def text_csv(rows):
    out=io.StringIO(newline="")
    writer=csv.writer(out)
    def safe(cell):
        text=str(cell)
        return "'"+text if text.lstrip().startswith(("=","+","-","@")) else text
    for row in rows:
        writer.writerow([safe(cell) for cell in row])
    return out.getvalue()


def parse_csv(raw):
    if not isinstance(raw,str) or not 0<len(raw)<=500000:
        raise ValueError("仅支持 50 万字符内的 UTF-8 CSV。")
    reader=csv.reader(io.StringIO(raw.lstrip("\ufeff"),newline=""),strict=True)
    result=[]
    try:
        if next(reader,None)!=HEADER:
            raise ValueError("表头与模板不一致，请下载模板。")
        for row in reader:
            if not row:
                continue
            if len(result)>=500 or len(row)!=len(HEADER):
                raise ValueError("行列数不符或超过 500 条。")
            c={k:field(v,240 if k=="instruction" else 60) for k,v in zip(HEADER,row)}
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",c["id"]):
                raise ValueError("编号需为 1–40 位字母、数字、连字符或下划线，以字母或数字开头。")
            if date.fromisoformat(c["due"]).isoformat()!=c["due"]:
                raise ValueError("截止日期格式应为 YYYY-MM-DD。")
            amount=c.pop("unit_price")
            if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,2})?",amount):
                raise ValueError("单价需为非负数，最多 6 位整数、2 位小数。")
            c.update(cents=int(Decimal(amount)*100),example=None)
            result.append(new_case(c))
    except (csv.Error,ValueError) as ex:
        raise ValueError(f"CSV 第 {reader.line_num} 行异常。{ex}") from None
    if not result:
        raise ValueError("请至少提供一条任务。")
    return result


class Store:
    def __init__(self,folder,empty=False):
        directory=Path(folder)
        directory.mkdir(exist_ok=True,parents=True)
        self.path=directory/"flow.sqlite3"
        with self.connect(True) as db:
            db.execute("CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, data TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS history(
                id TEXT REFERENCES cases(id), rev INTEGER,at TEXT,action TEXT,note TEXT,
                snapshot TEXT, PRIMARY KEY(id,rev))""")
            db.execute("CREATE INDEX IF NOT EXISTS by_action ON history(action,id,at)")
            if not empty and not db.execute("SELECT 1 FROM cases LIMIT 1").fetchone():
                for c,action,note,at in seed.generate(datetime.now()):
                    self.save(db,c,action,note,at)

    @contextmanager
    def connect(self,write=False):
        conn=sqlite3.connect(self.path,timeout=10)
        try:
            with conn:
                conn.execute("PRAGMA foreign_keys=ON")
                conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield conn
        finally:
            conn.close()

    @staticmethod
    def save(db,c,action,note,at):
        c["updated"]=at.isoformat(timespec="seconds")
        db.execute("""INSERT INTO cases VALUES (?,?)
                   ON CONFLICT(id) DO UPDATE SET data=excluded.data""",(c["id"],pack(c)))
        snapshot={k:c[k] for k in ("status","clip","instruction","lines","receipt")}
        db.execute("INSERT INTO history VALUES (?,?,?,?,?,?)",
                   (c["id"],c["rev"],c["updated"],action,note,pack(snapshot)))

    @staticmethod
    def load(db,pid):
        row=db.execute("SELECT data FROM cases WHERE id=?",(field(pid,40),)).fetchone()
        if not row:
            raise LookupError("记录不存在。")
        return json.loads(row[0])

    def detail(self,pid):
        with self.connect() as db:
            c=self.load(db,pid)
            events=[dict(rev=v,at=t,action=a,note=n,**json.loads(s)) for v,t,a,n,s in
                    db.execute("SELECT rev,at,action,note,snapshot FROM history WHERE id=? ORDER BY rev DESC",(c["id"],))]
        return dict(case=public_detail(c),events=events)

    def transition(self,args):
        action=field(args.get("action"),32)
        refs=args.get("items")
        if not isinstance(refs,list) or not 1<=len(refs)<=500 or any(not isinstance(x,dict) for x in refs):
            raise ValueError("一次请选择 1 至 500 条记录。")
        if len(refs)>1 and action not in BULK:
            raise ValueError("当前操作只能逐条处理。")
        at=datetime.now()
        receipt=("RC-"+at.strftime("%y%m%d")+"-"+secrets.token_hex(4).upper()) if action=="settle" else ""
        with self.connect(True) as db:
            ids=set()
            supplier=None
            for ref in refs:
                c=self.load(db,ref.get("id"))
                if receipt and supplier is not None and supplier!=c["vendor"]:
                    raise ValueError("一次只能对账一家供应商，请先筛选供应商。")
                supplier=c["vendor"]
                if c["id"] in ids:
                    raise Conflict("重复编号。")
                ids.add(c["id"])
                if type(ref.get("rev")) is not int or ref["rev"]!=c["rev"]:
                    raise Conflict("数据已变更，本次操作未写入。请刷新后重新核对。")
                note=change(c,action,args)
                if receipt:
                    c["receipt"]=receipt
                self.save(db,c,action,note,at)
        return dict(count=len(refs),receipt=receipt)

    def ingest(self,raw):
        cases=parse_csv(raw)
        at=datetime.now()
        with self.connect(True) as db:
            for c in cases:
                if db.execute("SELECT 1 FROM cases WHERE id=?",(c["id"],)).fetchone():
                    raise Conflict("编号 "+c["id"]+" 重复。整批未导入。")
                self.save(db,c,"create","CSV 导入",at)
        return {"count":len(cases)}

    @staticmethod
    def filtered(db,query):
        all_items=[json.loads(row[0]) for row in db.execute("SELECT data FROM cases ORDER BY id")]
        chosen=[c for c in all_items if all(not query.get(k) or query[k]==c[k] for k in FILTERS)]
        return all_items,chosen

    def view(self,query):
        offset=int(query.get("offset",0))
        if not 0<=offset<=30:
            raise ValueError("推演日期需在 0–30 天内。")
        with self.connect() as db:
            all_items,group=self.filtered(db,query)
            dates=defaultdict(dict)
            for pid,a,t in db.execute("""SELECT id,action,min(at) FROM history
                                      WHERE action IN ('check','pass','deliver','accept') GROUP BY id,action"""):
                dates[pid][a]=t[:10]
        result=dashboard(group,dates,date.today(),offset,all_items=all_items,focus=query.get("focus",""))
        result["has_demo"]=any(c.get("example") is not None for c in all_items)
        result["options"]={k:sorted(set(c[k] for c in all_items)) for k in FILTERS}
        result["records"]=[]
        for c in group:
            r={k:v for k,v in c.items() if k not in ("example","lines")}
            r["rows"]=len(c["lines"])
            r["issues"]=list(dict.fromkeys(x["issue"] for x in c["lines"] if x["issue"]))
            r["pending"]=sum(x["last"] is False for x in c["lines"])
            result["records"].append(r)
        return result

    @staticmethod
    def issue_csv(db,group):
        """One row per disputed step. Keep the latest rejection distinct from the initial draft."""
        rows=[["编号","批次","供应商","场景","任务","行号","中文动作","初译","首次判定",
               "最近退回版本","退回时译文","退回环节","问题类型","退回说明","当前译文","当前判定","视频状态"]]
        verdict={None:"待复验",True:"通过",False:"未通过"}
        for c in group:
            disputed={i for i,line in enumerate(c["lines"]) if line["issue"]}
            if not disputed:
                continue
            latest={}
            for rev,action,note,raw in db.execute(
                    "SELECT rev,action,note,snapshot FROM history WHERE id=? "
                    "AND action IN ('fail','return') ORDER BY rev DESC",(c["id"],)):
                for i,line in enumerate(json.loads(raw)["lines"]):
                    if line["last"] is False:
                        latest.setdefault(i,[rev,line["en"],"客户" if action=="return" else "行质检",
                                             line["issue"],note])
                if disputed.issubset(latest):
                    break
            for i in sorted(disputed):
                r=c["lines"][i]
                rows.append([c["id"],c["batch"],c["vendor"],c["scene"],c["task"],i+1,
                             r["zh"],r["original"],verdict[r["first"]],*latest[i],
                             r["en"],verdict[r["last"]],STATES[c["status"]]])
        return text_csv(rows)

    def export(self,kind,query):
        if kind=="template":
            return text_csv([HEADER,["MY-0001","拼贴工坊","北窗室","粘贴图案","蓝卡","B-04","示例组",
                                     "在蓝卡左侧贴一张圆形贴纸。",date.today().isoformat(),"12.50"]])
        if kind=="progress":
            rows=[["场景","总视频","已通过采集","当前标注通过","当前已提交","客户已验收","可对账金额","已对账金额"]]
            for g in self.view(query)["groups"]["scene"]:
                rows.append([g["name"],g["total"],g["check"],g["pass"],g["deliver"],g["accept"],
                             f'{g["payable"]/100:.2f}',f'{g["settled"]/100:.2f}'])
            return text_csv(rows)
        with self.connect() as db:
            _,group=self.filtered(db,query)
            if kind=="issues":
                return self.issue_csv(db,group)
        rows=[["编号","批次","供应商","场景","房间","任务","变体","视频标识","状态","修订号"]]
        if kind=="ledger":
            rows[0]+= ["单价_元","对账单号"]
        elif kind=="delivery":
            rows[0]+= ["指令","行号","中文动作","英文动作"]
        else:
            raise ValueError("导出类型错误。")
        for c in group:
            row=[c[k] for k in ("id","batch","vendor","scene","room","task","variant","clip")]
            row+=[STATES[c["status"]],c["rev"]]
            if kind=="ledger" and c["status"] in {"accepted","paid"}:
                rows.append(row+[f'{c["cents"]/100:.2f}',c["receipt"]])
            if kind=="delivery" and c["status"] in {"sent","accepted","paid"}:
                for i,r in enumerate(c["lines"],1):
                    rows.append(row+[c["instruction"],i,r["zh"],r["en"]])
        return text_csv(rows)
