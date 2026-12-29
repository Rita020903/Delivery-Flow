"""Count each case once per milestone, independent of resubmission count."""
from collections import Counter, defaultdict
from datetime import timedelta
from .domain import COLLECT, LABEL, ARRIVED, FILTERS

MILESTONES = ("check","pass","deliver","accept")


def measuring(c, step):
    if step=="check":
        return c["status"] not in COLLECT
    if step=="pass":
        return c["status"] not in COLLECT | LABEL
    if step=="deliver":
        return c["status"] in ARRIVED or c["status"]=="sent"
    return c["status"] in ARRIVED


def quality(items):
    rows=[r for c in items for r in c["lines"]]
    record={"rows":len(rows)}
    for field in ("first","last"):
        record[field]=sum(r[field] is True for r in rows)
        record[field+"_n"]=sum(r[field] is not None for r in rows)
    record["resolved"]=sum(r["first"] is False and r["last"] is True for r in rows)
    record["new_errors"]=sum(r["first"] is True and r["last"] is False for r in rows)
    record["pending"]=sum(r["first"] is not None and r["last"] is None for r in rows)
    record["issues"]=dict(Counter(r["issue"] for r in rows if r["issue"]).most_common())
    return record


def totals(items):
    status=Counter(c["status"] for c in items)
    return dict(total=len(items),counts=dict(status),
                **{k:sum(measuring(c,k) for c in items) for k in MILESTONES},
                payable=sum(c["cents"] for c in items if c["status"]=="accepted"),
                settled=sum(c["cents"] for c in items if c["status"]=="paid"))


def buckets(items,field):
    groups=defaultdict(list)
    for c in items:
        groups[c[field]].append(c)
    return groups


def dashboard(items,dates,today,offset):
    days=[(today-timedelta(days=i)).isoformat() for i in range(7,0,-1)]
    day_set=set(days)
    series=[dict(day=d,**{k:sum(dates[c["id"]].get(k)==d for c in items) for k in MILESTONES}) for d in days]
    pace={k:sum(r[k] for r in series)/7 for k in MILESTONES}
    groups={}
    for field in FILTERS:
        groups[field]=[dict(name=name,**totals(g),quality=quality(g),
                            speed={k:sum(dates[c["id"]].get(k) in day_set for c in g)/7 for k in MILESTONES})
                       for name,g in sorted(buckets(items,field).items())]
    # The demand up to each due date includes all upstream unfinished cases.
    # Capacity is shared by deadlines, not allocated afresh to each batch.
    deadlines=[]
    todo={k:0 for k in MILESTONES}
    for due,group in sorted(buckets(items,"due").items()):
        left=max(0,(today.fromisoformat(due)-today).days+1+offset)
        check={}
        for k in MILESTONES:
            todo[k]+=sum(not measuring(c,k) for c in group)
            cap=sum(day[k] for day in series)*left//7
            check[k]=dict(todo=todo[k],capacity=cap,gap=max(0,todo[k]-cap))
        deadlines.append(dict(due=due,days=left,batches=sorted(set(c["batch"] for c in group)),**check))
    return dict(**totals(items),quality=quality(items),groups=groups,series=series,
                pace=pace,deadlines=deadlines,today=today.isoformat(),offset=offset)
