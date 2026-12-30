from datetime import date
from unittest import TestCase
from flow.analytics import dashboard


class Schedules(TestCase):
    def load(self, days):
        today = date(2030, 1, 7)
        items = [dict(id=str(i), batch=key, status="paid" if i < 7 else "plan",
                      due=f"2030-01-{due:02d}",room="demo", task="t", vendor="v", scene="s",
                      variant="1", cents=100, lines=[])
                 for i, (key,due) in enumerate([("A",8)]*11+[("B",10)]*3+[("C",13)])]
        times = {c['id']: {"accept":"2030-01-05"} if i<7 else {} for i,c in enumerate(items)}
        return dashboard(items[:11],times,today,days,all_items=items)["schedules"]

    def test_shared_deadline_and_capacity(self):
        plan = self.load(2)
        self.assertEqual(plan["base"][1]["accept"]["gap"], 3)
        self.assertEqual(plan["all"][1]["accept"]["gap"], 1)
        self.assertEqual(plan["one"][0]["batches"], ["A","B"])
        self.assertEqual(plan["one"][0]["accept"]["gap"], 3)

    def test_resort_after_crossing(self):
        revised = self.load(4)["one"]
        self.assertEqual([r["batches"] for r in revised], [["B"], ["A"], ["C"]])
        self.assertEqual([r["accept"]["todo"] for r in revised], [3,7,8])
        self.assertEqual(revised[1]["accept"]["extra"], 1)
        self.assertEqual(self.load(0)["base"], self.load(0)["one"])

    def test_synthetic_trace_and_morning_cutoff(self):
        from evaluate_product import frozen, backtest, first_warning
        self.assertEqual([rows[1][-1] for rows in frozen().values()], [32,32,8])
        self.assertEqual([backtest(k)["false_alarm"] for k in ("always","frozen","rolling")], [22,3,4])
        self.assertEqual(backtest("rolling")["missed"], 1)
        self.assertEqual(first_warning(70,[10]*7,[0]+[100]*6,"rolling"), 6)
        self.assertEqual(first_warning(70,[10]*7,[0]*7,"rolling"), 6)
