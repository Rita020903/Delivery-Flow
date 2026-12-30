"""Compare deadline policies at a frozen clock and replay unseen simulated days."""
from collections import defaultdict
from datetime import datetime
from random import Random
from statistics import median
from flow.analytics import dashboard, capacity_plan
from flow.seed import generate


def frozen(offset=2):
    now = datetime(2030, 1, 7, 12)
    records, dates = {}, defaultdict(dict)
    for record, action, _, stamp in generate(now):
        key = record["id"]
        records[key] = record
        dates[key].setdefault(action, stamp.date().isoformat())
    values = list(records.values())
    original = dashboard(values, dates, now.date(), 0)
    proposal = dashboard(values, dates, now.date(), offset, all_items=values, focus="B-01")
    result = proposal["schedules"]
    # Existing projections and the two full-scope schedules must agree.
    for table, scenario in ((original["deadlines"],"base"),(proposal["deadlines"],"all")):
        assert [x["accept"]["gap"] for x in table] == [x["accept"]["gap"] for x in result[scenario]]
    return {label:[(r["batches"], r["due"], r["accept"]["todo"], r["accept"]["capacity"], r["accept"]["gap"])
                  for r in result[label]] for label in ("base","one","all")}


def weeks():
    # Each row is an independent workweek with a prior week and a new queue.
    # The completed-work sequence is sampled without calling the predictor.
    rng = Random(1701)
    for _ in range(60):
        demand = rng.randint(54, 92)
        rate = rng.randint(8, 13)
        history = [rate + rng.randint(-3, 3) for _ in range(7)]
        change = rng.choice((-3, -1, 0, 1, 3))
        events = [max(0, rate + change + rng.randint(-4, 4)) for _ in range(7)]
        yield demand, history, events


def first_warning(demand, history, events, strategy):
    observed = list(history)
    for day in range(7):
        days = 7 - day
        if demand <= 0:
            break
        if strategy == "rolling":
            alarm = capacity_plan(demand, days, sum(observed[-7:]))["gap"] > 0
        elif strategy == "frozen":
            alarm = capacity_plan(demand, days, sum(history))["gap"] > 0
        else:
            alarm = strategy == "always"
        if alarm:
            return days  # including the day of the alert
        demand -= events[day]
        observed.append(events[day])
    return 0


def backtest(strategy):
    tp, fp, fn, tn = 0, 0, 0, 0
    leads = []
    for demand, history, events in weeks():
        lead = first_warning(demand, history, events, strategy)
        late = sum(events) < demand
        if late and lead:
            tp += 1
            leads.append(lead)
        elif late:
            fn += 1
        elif lead:
            fp += 1
        else:
            tn += 1
    return dict(hit=tp, false_alarm=fp, missed=fn, clear=tn, alerts=tp+fp,
                median_days=median(leads) if leads else None)


if __name__ == "__main__":
    for label, table in frozen().items():
        print(label, table)
    for strategy in ("never","always","frozen","rolling"):
        print(strategy, backtest(strategy))
