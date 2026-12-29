"""Pure transition rules. A case is a video, quality is measured per step."""
import re

STATES = {
    "plan":"待采集", "clip":"待指令质检", "retake":"待重采", "write":"待中文标注",
    "translate":"待英译", "review":"待行质检", "fix":"待返工", "retry":"待复验",
    "appeal":"待仲裁", "ready":"待交付", "sent":"待客户验收", "accepted":"可对账", "paid":"已对账",
}
# (next state, action label). A returned item always has to be checked again.
ACTIONS = {
    "capture":("clip","提交采集"),
    "reshoot":("retake","退回重采"),
    "check":("write","确认指令并放行"),
    "annotate":("translate","提交中文步骤"),
    "translate":("review","提交英文译文"),
    "fail":("fix","退回问题行"),
    "pass":("ready","逐行核验通过"),
    "correct":("retry","补交修订稿"),
    "appeal":("appeal","提交申诉"),
    "uphold":("retry","支持申诉，转复验"),
    "deny":("fix","驳回申诉"),
    "deliver":("sent","提交客户验收"),
    "accept":("accepted","客户验收通过"),
    "return":("fix","客户反馈退回"),
    "settle":("paid","确认对账"),
}
ALLOWED = {
    "plan":["capture"], "clip":["check","reshoot"], "retake":["capture"],
    "write":["annotate"], "translate":["translate"], "review":["pass","fail"],
    "fix":["correct","appeal"], "retry":["pass","fail"], "appeal":["uphold","deny"],
    "ready":["deliver"], "sent":["accept","return"], "accepted":["settle"], "paid":[],
}
CATEGORIES = ["方向颠倒","动作遗漏","数量不符","术语偏差","对象错位","指令不符","其他"]
COLLECT = {"plan","clip","retake"}
LABEL = {"write","translate","review","fix","retry","appeal"}
ARRIVED = {"accepted","paid"}
BULK = {"deliver":"ready","accept":"sent","settle":"accepted"}
FILTERS = ("batch","vendor","scene","room","task","variant")


class Conflict(ValueError):
    """Reload before attempting another write."""


def field(value, limit=240, required=True):
    if not isinstance(value,str) or len(value)>limit or any(ord(c)<32 and c not in '\n\t\r' for c in value):
        raise ValueError(f"请填写不超过 {limit} 个字符的有效文本。")
    value = ' '.join(value.split())
    if required and not value:
        raise ValueError("请完整填写必填项。")
    return value


def strings(values):
    if not isinstance(values,list) or not 1 <= len(values) <= 24:
        raise ValueError("每条视频需要 1 至 24 行动作步骤。")
    return [field(v,500) for v in values]


def flags(line):
    """Deterministic cues for the reviewer. Never issue a verdict here."""
    zh, en = line["zh"],line["en"].lower()
    hints = []
    for word,opposite in (("左","right"),("右","left"),("上方","below"),("下方","above")):
        if word in zh and not ("左" in zh and "右" in zh) and re.search(r"\b"+opposite+r"\b",en):
            hints.append("方向可能相反")
    zh_count = zh.translate(str.maketrans("二两三四五", "22345"))
    words = {"one":"1","once":"1","two":"2","twice":"2","three":"3","four":"4","five":"5"}
    en_count = re.sub(r"\b(one|once|two|twice|three|four|five)\b",lambda m:words[m[0]],en)
    if re.findall(r"\d+",zh_count) != re.findall(r"\d+",en_count):
        hints.append("核对数字")
    if len(en.split()) < 3 and len(zh) > 6:
        hints.append("译文可能不完整")
    return list(dict.fromkeys(hints))


def change(case, action, args):
    """Mutate a detached case only. Storage commits the result and event together."""
    if action not in ALLOWED[case["status"]]:
        raise Conflict("当前状态不允许该操作，请刷新并核对进度。")
    note = field(args.get("note",""),500,action in {"reshoot","fail","return","appeal","uphold","deny"})
    lines = case["lines"]
    if action=="capture":
        clip=field(args.get("clip"),100)
        if case["status"]=="retake" and clip==case["clip"]:
            raise ValueError("重采需要新的文件标识。")
        case["clip"]=clip
    elif action=="check":
        case["instruction"]=field(args.get("instruction"))
    elif action=="annotate":
        case["lines"]=[dict(zh=z,en="",first=None,last=None,issue="",original="") for z in strings(args.get("zh"))]
    elif action in {"translate","correct"}:
        en = strings(args.get("en"))
        if len(en)!=len(lines):
            raise ValueError("英文行数须与中文步骤逐行对应。")
        if action=="correct" and any(r["last"] is False and r["en"]==v for r,v in zip(lines,en)):
            raise ValueError("请逐一修订退回行，若原文无误可提交申诉。")
        for row, value in zip(lines,en):
            if action=="translate":
                row["original"]=value
            if row["en"]!=value:
                row["last"]=None
            row["en"]=value
    elif action in {"pass","fail","return"}:
        errors=args.get("errors",[])
        if (not isinstance(errors,list) or not lines or
                any(type(n) is not int or not 1<=n<=len(lines) for n in errors)):
            raise ValueError("请核对问题行号。")
        if bool(errors)!=(action!="pass"):
            raise ValueError("退回时请勾选问题行，通过时不能包含问题行。")
        category=field(args.get("category",""),40,False)
        if errors and category not in CATEGORIES:
            raise ValueError("请选择错误类型。")
        for i,row in enumerate(lines,1):
            ok=i not in errors
            if row["first"] is None:
                row["first"]=ok
            if not ok:
                row["issue"]=category
            row["last"]=ok
        if errors:
            note=f"{category} · 第 {', '.join(map(str,sorted(set(errors))))} 行 · {note}"
    elif action=="deliver":
        if not lines or not all(r["last"] is True for r in lines):
            raise Conflict("存在未复核的步骤，无法交付。")
    elif action=="accept" and args.get("errors"):
        raise ValueError("已勾选问题行，请退回修订或取消勾选。")
    case["status"]=ACTIONS[action][0]
    case["rev"]+=1
    return note


def new_case(values):
    return dict(**values, rev=0,status="plan",clip="",lines=[],receipt="")


def public_detail(case):
    return {**case,"lines":[{**r,"flags":flags(r) if r["en"] else []} for r in case["lines"]]}
