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


def capacity_plan(todo, signed_days, weekly):
    """Plan at a fixed seven-day pace. Keep overdue days for extension math."""
    days = max(0, signed_days)
    capacity = weekly * days // 7
    gap = max(0, todo - capacity)
    # Round up to whole clips per day. No days left means renegotiate the date.
    target = (todo + days - 1) // days if days else None
    extra = (gap + days - 1) // days if days else None
    extension = 0
    if gap:
        extension = ((7 * todo + weekly - 1) // weekly - signed_days) if weekly else None
    return dict(weekly=weekly, capacity=capacity, gap=gap, target=target,
                extra=extra, extension=extension)


def schedule(items, today, weekly, offset, target=None):
    """Re-bucket by the simulated date before charging shared capacity once."""
    dates = defaultdict(list)
    for clip in items:
        due = today.fromisoformat(clip["due"])
        if target is None or target == clip["batch"]:
            due += timedelta(days=offset)
        dates[due].append(clip)
    rows, pending = [], Counter()
    for due, clips in sorted(dates.items()):
        days = (due - today).days + 1
        row = dict(due=due.isoformat(), batches=sorted({c["batch"] for c in clips}))
        for step in MILESTONES:
            pending[step] += sum(not measuring(c, step) for c in clips)
            row[step] = dict(todo=pending[step], **capacity_plan(pending[step], days, weekly[step]))
        rows.append(row)
    return rows


def dashboard(items,dates,today,offset,*,all_items=None,focus=""):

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
    plans=[]
    weekly = {k:sum(day[k] for day in series) for k in MILESTONES}
    # Keep the same demand and change only the source of the historical pace.
    shared = weekly if all_items is None else {
        k:sum(dates[c["id"]].get(k) in day_set for c in all_items)
        for k in MILESTONES
    }
    todo={k:0 for k in MILESTONES}
    for due,group in sorted(buckets(items,"due").items()):
        days = (today.fromisoformat(due)-today).days+1+offset
        left = max(0, days)
        plan = {}
        check={}
        for k in MILESTONES:
            todo[k]+=sum(not measuring(c,k) for c in group)
            scope = capacity_plan(todo[k], days, weekly[k])
            plan[k] = dict(scope=scope, shared=capacity_plan(todo[k], days, shared[k]))
            check[k]=dict(todo=todo[k],capacity=scope["capacity"],gap=scope["gap"])
        plans.append(plan)
        deadlines.append(dict(due=due,days=left,batches=sorted(set(c["batch"] for c in group)),**check))
    # Filtering the queue must not make the other deadlines disappear.
    portfolio = all_items if all_items is not None else items
    base = schedule(portfolio, today, shared, 0)
    batches = list(dict.fromkeys(batch for row in base for batch in row["batches"]))
    visible = {c["batch"] for c in items}
    target = focus if focus in batches else next((b for b in batches if b in visible), None)
    schedules = dict(base=base, target=target, batches=batches,
                     one=schedule(portfolio, today, shared, offset, target),
                     all=schedule(portfolio, today, shared, offset))
    return dict(**totals(items),quality=quality(items),groups=groups,series=series,schedules=schedules,
                pace=pace,deadlines=deadlines,plans=plans,today=today.isoformat(),offset=offset)
