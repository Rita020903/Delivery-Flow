"""Reproducible capacity counterexamples with an explicit clock and first-passage dates."""
from datetime import date, timedelta
from tempfile import TemporaryDirectory
import unittest

from flow.analytics import capacity_plan, dashboard
from flow.storage import Store


class CapacityTests(unittest.TestCase):
    def test_daily_target_and_whole_day_extension(self):
        # 49 outstanding, 80 in seven days, 3 days left. 34 are covered.
        plan = capacity_plan(49, 3, 80)
        self.assertEqual(plan["capacity"], 34)
        self.assertEqual(plan["gap"], 15)
        self.assertEqual(plan["target"], 17)
        self.assertEqual(plan["extra"], 5)
        self.assertEqual(plan["extension"], 2)
        self.assertGreater(capacity_plan(49, 4, 80)["gap"], 0)
        self.assertEqual(capacity_plan(49, 5, 80)["gap"], 0)

    def test_insufficient_history_and_expired_dates(self):
        self.assertIsNone(capacity_plan(3, 2, 0)["extension"])
        self.assertEqual(capacity_plan(3, 2, 0)["extra"], 2)
        self.assertEqual(capacity_plan(0, -3, 0)["extension"], 0)
        expired = capacity_plan(4, -3, 14)
        self.assertIsNone(expired["target"])
        self.assertIsNone(expired["extra"])
        self.assertEqual(expired["extension"], 5)

    def test_filters_change_capacity_without_changing_demand(self):
        day = date(2030, 1, 7)
        cases = [
            dict(id=str(i), batch="A" if i < 10 else "B", status="plan" if i < 9 else "paid",
                 due=(day + timedelta(days=2 if i < 10 else 5)).isoformat(),
                 room="demo", task="t", vendor="v", scene="s", variant="1", cents=100, lines=[])
            for i in range(40)
        ]
        dates = {str(i): {"accept": (day - timedelta(days=1)).isoformat()} if i >= 9 else {} for i in range(40)}
        dates["39"]["accept"] = day.isoformat()  # today is incomplete
        dates["38"]["accept"] = (day - timedelta(days=8)).isoformat()
        result = dashboard(cases[:10], dates, day, 0, all_items=cases)
        row = result["plans"][0]["accept"]
        self.assertEqual(row["scope"]["weekly"], 1)
        self.assertEqual(row["shared"]["weekly"], 29)
        self.assertEqual(row["scope"]["gap"], 9)
        self.assertEqual(row["shared"]["gap"], 0)
        self.assertEqual(row["scope"]["target"], row["shared"]["target"])
        self.assertEqual(result["deadlines"][0]["accept"]["todo"], 9)
        self.assertEqual(result["deadlines"][0]["accept"]["gap"], 9)

    def test_replaying_the_scenario_does_not_write_new_dates_or_events(self):
        with TemporaryDirectory() as root:
            store = Store(root)
            initial = store.view({})
            batch = initial["deadlines"][0]["batches"][0]
            filtered = store.view({"batch": batch})
            shifted = store.view({"batch": batch, "offset": 2})
            self.assertEqual(filtered["records"], shifted["records"])
            for key in ("accept", "check", "pass", "deliver"):
                self.assertEqual(filtered["plans"][0][key]["shared"], initial["plans"][0][key]["scope"])
                self.assertLessEqual(shifted["plans"][0][key]["scope"]["gap"],
                                     filtered["plans"][0][key]["scope"]["gap"])
            self.assertEqual(store.view({"batch": "missing"})["plans"], [])
