"""Check the recorded run without importing MLX or contacting a service."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from demo.build import build
from evaluate_model import REPORT, SYSTEM, check, grade, matrix, run
from study_cases import fixtures


class DeliveryStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_replay_fixed_run(self):
        summary = check(self.report)
        self.assertEqual(summary["primary"], dict(total=48, passed=20, invalid=4))
        self.assertEqual(summary["groups"]["risk"], dict(total=24, passed=12, invalid=0))
        self.assertEqual(summary["risk"]["missed"], ["R02", "R16"])
        self.assertEqual(len(summary["risk"]["false_alarm"]), 10)
        self.assertEqual(summary["risk_control"]["missed"], [])
        self.assertEqual(len(summary["risk_control"]["false_alarm"]), 12)
        self.assertEqual(summary["risk"]["both_correct"], [])
        self.assertEqual(summary["risk_control"]["both_correct"], [])

    def test_counterfactuals_change_only_one_field(self):
        risks = {r["id"]: r for r in fixtures() if r["group"] == "risk"}
        self.assertEqual(len(risks), 24)
        for key, r in risks.items():
            f = r["facts"]
            other = risks[r["pair"]]
            self.assertEqual(other["pair"], key)
            self.assertEqual(sum(f[k] != other["facts"][k] for k in f), 1)
            self.assertNotEqual(r["expected"], other["expected"])
            days = max(0, f["due"] + 1 + f["offset"])
            weekly = f["shared"] if f["pool"] else f["weekly"]
            total = f["queue"] + f["earlier"] + f["upstream"]
            # Independent integer comparison, including exact equality.
            self.assertEqual(r["expected"], "ALERT" if 7*total > weekly*days else "CLEAR")
            self.assertEqual(r["calculation"]["capacity"], weekly*days//7)
            self.assertEqual(r["calculation"]["todo"], total)

    def test_prompt_isolation(self):
        sent = []
        def predict(messages):
            sent.append(messages)
            return "ALERT", 0
        rows = run(predict)
        self.assertEqual(len(sent), 72)
        for r in rows:
            for part in (r, r["control"]):
                if part is None:
                    continue
                chat = sent.pop(0)
                self.assertEqual(chat, [dict(role="system", content=SYSTEM[r["group"]]),
                                        dict(role="user", content=part["input"] + "\n" + r["question"])])
            if r["control"]:
                totals = r["calculation"]
                self.assertEqual(r["control"]["input"], r["input"] +
                                 f"\n程序核算：累计待办={totals['todo']} 预计容量={totals['capacity']}")
        self.assertFalse(sent)

    def test_score_changes_and_bad_format(self):
        self.assertTrue(grade("P01", "65.0", "65")["passed"])
        self.assertTrue(grade("R01", " clear\n", "CLEAR")["passed"])
        self.assertEqual(grade("P01", "65条", "65")["status"], "invalid")
        self.assertEqual(grade("A01", "COUNT", "TERM")["status"], "wrong")
        self.assertEqual(grade("A01", "LABEL", "TERM")["status"], "invalid")
        items = [r for r in run(lambda _: ("ALERT or CLEAR", 1)) if r["group"] == "risk"]
        m = matrix(items)
        self.assertEqual(len(m["invalid_alert"]), 12)
        self.assertEqual(len(m["invalid_clear"]), 12)
        self.assertFalse(m["missed"] or m["false_alarm"])

    def test_reject_changed_reference_or_control(self):
        for field, value in (("input", "different"), ("expected", "ALERT"), ("pair", "R21")):
            edited = deepcopy(self.report)
            edited["cases"][12][field] = value
            with self.assertRaises(ValueError):
                check(edited)
        edited = deepcopy(self.report)
        edited["cases"][12]["control"]["output"] = "CLEAR"
        with self.assertRaises(ValueError):
            check(edited)

    def test_demo_contains_replay(self):
        with TemporaryDirectory() as location:
            build(Path(location))
            for name in ("study.css", "study.js", "study.html", REPORT.name):
                self.assertEqual((Path(location) / "docs" / name).read_bytes(), (REPORT.parent / name).read_bytes())
