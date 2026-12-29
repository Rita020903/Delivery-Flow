"""Business rules and reproducible fixtures, exercised without storage or HTTP."""

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timedelta
import unittest

from flow import domain
from flow.samples import scenarios
from flow.seed import generate


ZH = ["拿起信封", "放入左格", "合上盒盖"]
EN = ["Pick up the envelope.", "Put it in the left compartment.", "Close the lid."]
DRAFT = ["Pick up the box.", "Put it in the right compartment.", EN[2]]
ISSUE = {"errors": [1, 2], "category": "对象错位", "note": "检查物品和位置。"}
STEPS = [
    ("capture", {"clip": "TAKE-01"}),
    ("check", {"instruction": "把信封放入左格。"}),
    ("annotate", {"zh": ZH}),
    ("translate", {"en": DRAFT}),
]


def build(count=4):
    case = domain.new_case({"id": "TEST-01"})
    for action, args in STEPS[:count]:
        domain.change(case, action, args)
    return case


def marks(case, key):
    return [line[key] for line in case["lines"]]


class TransitionTests(unittest.TestCase):
    def apply(self, case, action, status, **args):
        before = case["rev"]
        note = domain.change(case, action, args)
        self.assertEqual(case["status"], status)
        self.assertEqual(case["rev"], before + 1)
        return note

    def reject(self, case, action, args, error=ValueError):
        before = deepcopy(case)
        with self.assertRaises(error):
            domain.change(case, action, args)
        self.assertEqual(case, before)

    def test_retake_and_full_lifecycle(self):
        case = build(0)
        self.assertEqual((case["status"], case["rev"], case["lines"]), ("plan", 0, []))
        self.apply(case, "capture", "clip", clip="TAKE-01")
        self.apply(case, "reshoot", "retake", note="关键画面模糊。")
        self.apply(case, "capture", "clip", clip=" TAKE-02 ")
        self.assertEqual(case["clip"], "TAKE-02")
        self.apply(case, "check", "write", instruction="将信封放入左格。")
        self.assertEqual(case["instruction"], "将信封放入左格。")
        self.apply(case, "annotate", "translate", zh=ZH)
        self.assertEqual(marks(case, "zh"), ZH)
        self.assertEqual(marks(case, "en"), [""] * 3)
        self.apply(case, "translate", "review", en=EN)
        for key in ("first", "last"):
            self.assertEqual(marks(case, key), [None] * 3)
        self.apply(case, "pass", "ready")
        self.apply(case, "deliver", "sent")
        self.apply(case, "accept", "accepted")
        self.apply(case, "settle", "paid")
        self.assertEqual(marks(case, "first"), [True] * 3)
        self.assertEqual(marks(case, "last"), [True] * 3)
        self.assertEqual(case["rev"], 10)
        self.reject(case, "settle", {}, domain.Conflict)

    def test_retake_requires_a_new_clip_even_after_trimming(self):
        case = build(1)
        self.apply(case, "reshoot", "retake", note="纸张被遮挡。")
        for clip in ("TAKE-01", "  TAKE-01\n"):
            self.reject(case, "capture", {"clip": clip})
        self.apply(case, "capture", "clip", clip="TAKE-01-R")
        self.assertEqual(case["clip"], "TAKE-01-R")

    def test_customer_cannot_accept_while_any_line_is_flagged(self):
        case = build()
        self.apply(case, "pass", "ready")
        self.apply(case, "deliver", "sent")
        self.reject(case, "accept", {"errors": [2]})
        self.reject(case, "accept", ISSUE)
        self.apply(case, "accept", "accepted", errors=[])

    def test_multiline_rework_preserves_originals_and_first_verdicts(self):
        case = build()
        note = self.apply(case, "fail", "fix", **{**ISSUE, "errors": [2, 1]})
        self.assertIn("1, 2", note)
        self.assertIn(ISSUE["category"], note)
        self.assertIn(ISSUE["note"], note)
        initial = [False, False, True]
        self.assertEqual(marks(case, "first"), initial)
        self.assertEqual(marks(case, "last"), initial)
        self.reject(case, "correct", {"en": DRAFT})
        self.reject(case, "correct", {"en": [EN[0], DRAFT[1], EN[2]]})
        self.apply(case, "correct", "retry", en=[EN[0], "Place it on the right.", EN[2]])
        self.assertEqual(marks(case, "last"), [None, None, True])
        self.reject(case, "deliver", {}, domain.Conflict)
        self.apply(case, "fail", "fix", errors=[2], category="方向颠倒", note="仍为右侧。")
        self.assertEqual(marks(case, "last"), [True, False, True])
        self.apply(case, "correct", "retry", en=EN)
        self.assertEqual(marks(case, "last"), [True, None, True])
        self.apply(case, "pass", "ready")
        self.assertEqual(marks(case, "last"), [True] * 3)
        self.assertEqual(marks(case, "first"), initial)
        self.assertEqual(marks(case, "original"), DRAFT)
        self.assertEqual(marks(case, "en"), EN)

    def test_customer_return_and_arbitration_cannot_bypass_reinspection(self):
        case = build()
        self.apply(case, "pass", "ready")
        self.apply(case, "deliver", "sent")
        self.apply(case, "return", "fix", **ISSUE)
        self.assertEqual(marks(case, "first"), [True] * 3)
        self.assertEqual(marks(case, "last"), [False, False, True])
        self.apply(case, "appeal", "appeal", note="请复核观察视角。")
        self.apply(case, "deny", "fix", note="原操作方向有误。")
        self.apply(case, "correct", "retry", en=EN)
        self.apply(case, "fail", "fix", errors=[2], category="其他", note="请确认视角。")
        self.apply(case, "appeal", "appeal", note="请以拍摄者视角确认。")
        self.apply(case, "uphold", "retry", note="接受所附理由。")
        self.assertEqual(marks(case, "last")[1], False)
        self.reject(case, "accept", {}, domain.Conflict)
        self.reject(case, "deliver", {}, domain.Conflict)
        self.apply(case, "pass", "ready")
        self.apply(case, "deliver", "sent")
        self.apply(case, "accept", "accepted")
        self.assertEqual(marks(case, "last"), [True] * 3)

    def test_illegal_actions_are_rejected_before_payload_processing(self):
        self.assertEqual(set(domain.ALLOWED), set(domain.STATES))
        self.assertEqual(set(domain.ACTIONS), {a for group in domain.ALLOWED.values() for a in group})
        self.assertEqual(domain.BULK, {"deliver": "ready", "accept": "sent", "settle": "accepted"})
        for status, allowed in domain.ALLOWED.items():
            case = dict(build(), status=status)
            for action in set(domain.ACTIONS).union({"unknown"}) - set(allowed):
                with self.subTest(status=status, action=action):
                    self.reject(case, action, {}, domain.Conflict)

    def test_delivery_checks_line_verdicts_even_if_status_is_ready(self):
        for value in (None, False, 1):
            case = dict(build(), status="ready")
            for row in case["lines"]:
                row["last"] = True
            case["lines"][1]["last"] = value
            self.reject(case, "deliver", {}, domain.Conflict)
        self.reject(dict(build(0), status="ready"), "deliver", {}, domain.Conflict)

    def test_empty_and_misaligned_steps_cannot_partially_overwrite_a_case(self):
        for bad in (None, "整段文本", [], [" "], ["a", 4], ["a"] * 25, ["x" * 501], ["a\x00"]):
            with self.subTest(bad=bad):
                self.reject(build(2), "annotate", {"zh": bad})
        for bad in ([], EN[:2], EN + ["extra"], [EN[0], " ", EN[2]], EN[:2] + [None]):
            with self.subTest(bad=bad):
                self.reject(build(3), "translate", {"en": bad})
                case = build()
                self.apply(case, "fail", "fix", **ISSUE)
                self.reject(case, "correct", {"en": bad})
        case = build(2)
        self.apply(case, "annotate", "translate", zh=["字" * 500] * 24)
        self.apply(case, "translate", "review", en=["word"] * 24)
        self.assertEqual(len(case["lines"]), 24)

    def test_reject_invalid_line_numbers_categories_and_missing_evidence(self):
        case = build()
        for errors in (None, [], "2", [0], [-1], [4], [2, 4], [True], [1.0], ["2"]):
            with self.subTest(errors=errors):
                self.reject(case, "fail", {**ISSUE, "errors": errors})
        self.reject(case, "pass", {"errors": [1]})
        self.reject(case, "fail", {**ISSUE, "category": "不存在的类型"})
        self.reject(case, "fail", {**ISSUE, "category": ""})
        self.reject(dict(build(0), status="review"), "pass", {})
        for action, state in (("fail", "review"), ("return", "sent"), ("reshoot", "clip"),
                              ("appeal", "fix"), ("deny", "appeal"), ("uphold", "appeal")):
            with self.subTest(action=action):
                self.reject(dict(case, status=state), action, {**ISSUE, "note": "\t "})
        self.reject(build(0), "capture", {"clip": " "})
        self.reject(build(0), "capture", {"clip": "V" * 101})
        self.reject(build(1), "check", {"instruction": ""})
        self.assertEqual(domain.field(" a\n b\t c "), "a b c")

    def test_hints_are_advisory_and_do_not_change_original_rows(self):
        case = build()
        before = deepcopy(case)
        result = domain.public_detail(case)
        self.assertIn("方向可能相反", result["lines"][1]["flags"])
        self.assertIn("核对数字", domain.flags({"zh": "拿起 3 张纸", "en": "Pick up 2 sheets."}))
        self.assertIn("核对数字", domain.flags({"zh": "拿起三张纸", "en": "Pick up two sheets."}))
        self.assertNotIn("核对数字", domain.flags({"zh": "绕两圈", "en": "Wrap it twice."}))
        self.assertNotIn("方向可能相反", domain.flags({"zh": "从右向左", "en": "From right to left."}))
        self.assertIn("译文可能不完整", domain.flags({"zh": "把纸放回原来的纸盒", "en": "Put."}))
        self.assertTrue(all(not r["flags"] for r in domain.public_detail(build(3))["lines"]))
        self.assertEqual(case, before)
        self.assertEqual(marks(case, "last"), [None] * 3)


class SeedTests(unittest.TestCase):
    def test_script_contract(self):
        scripts = scenarios()
        self.assertEqual(len(scripts), 48)
        keys = ("scene", "room", "task", "variant")
        self.assertEqual(len({tuple(row[k] for k in keys) for row in scripts}), 48)
        self.assertEqual(sorted(Counter(s["scene"] for s in scripts).values()), [12] * 4)
        for row in scripts:
            self.assertEqual(len(row["steps"]), 3)
            self.assertTrue(all(len(pair) == 2 and all(pair) for pair in row["steps"]))
            self.assertIn(row["category"], domain.CATEGORIES)
            self.assertNotEqual(row["steps"][1][1], row["wrong"])
        scripts[0]["steps"][0][0] = "changed"
        self.assertNotEqual(scenarios()[0]["steps"][0][0], "changed")

    def test_cues_for_curated_numbers_and_clean_examples(self):
        for row in scenarios():
            with self.subTest(task=row["task"], variant=row["variant"]):
                for zh, en in row["steps"]:
                    self.assertEqual(domain.flags({"zh": zh, "en": en}), [])
                if row["category"] == "数量不符":
                    hints = domain.flags({"zh": row["steps"][1][0], "en": row["wrong"]})
                    self.assertIn("核对数字", hints)

    def test_seed_event_sequences_and_final_populations(self):
        now = datetime(2026, 2, 27, 12, 0)
        history = defaultdict(list)
        for case, action, note, at in generate(now):
            history[case["id"]].append((deepcopy(case), action, note, at))
        self.assertEqual(set(history), {f"DF-{i:04d}" for i in range(1, 289)})
        self.assertEqual(history["DF-0001"][-1][0]["status"], "fix")
        self.assertEqual(history["DF-0001"][-1][0]["lines"][1]["issue"], "方向颠倒")
        self.assertEqual(history["DF-0002"][-1][0]["status"], "plan")
        totals, variants = Counter(), Counter()
        vendors = defaultdict(set)
        for events in history.values():
            first, create, _, _ = events[0]
            self.assertEqual((create, first["status"], first["rev"]), ("create", "plan", 0))
            for prev, event in zip(events, events[1:]):
                old, _, _, start = prev
                row, action, _, end = event
                self.assertIn(action, domain.ALLOWED[old["status"]])
                self.assertEqual(row["status"], domain.ACTIONS[action][0])
                self.assertEqual(row["rev"], old["rev"] + 1)
                self.assertLess(start, end)
                self.assertLess(end, now)
            final = events[-1][0]
            status, batch = final["status"], final["batch"]
            totals[batch, status] += 1
            script = tuple(final[key] for key in ("scene", "room", "task", "variant"))
            variants[batch, script] += 1
            vendors[batch, script].add(final["vendor"])
            self.assertGreater(final["cents"], 0)
            days = {"B-01": 2, "B-02": 6, "B-03": 12}[batch]
            self.assertEqual(final["due"], (now.date() + timedelta(days=days)).isoformat())
            self.assertEqual(bool(final["receipt"]), status == "paid")
            self.assertEqual(bool(final["clip"]), status != "plan")
            if status in domain.COLLECT or status == "write":
                self.assertFalse(final["lines"])
                continue
            self.assertEqual(len(final["lines"]), 3)
            if status in ("translate", "review"):
                self.assertEqual(marks(final, "first"), [None] * 3)
                self.assertEqual(marks(final, "last"), [None] * 3)
            elif status in ("fix", "appeal", "retry"):
                self.assertEqual(marks(final, "first"), [True, False, True])
                self.assertEqual(marks(final, "last"), [True, None if status == "retry" else False, True])
            else:
                self.assertIn(status, {"ready", "sent", "accepted", "paid"})
                self.assertEqual(marks(final, "last"), [True] * 3)
                self.assertEqual(marks(final, "en"), [s[1] for s in final["example"]["steps"]])
        self.assertEqual(len(variants), 3 * 48)
        self.assertEqual(set(variants.values()), {2})
        self.assertEqual({len(v) for v in vendors.values()}, {2})
        for batch in ("B-01", "B-02", "B-03"):
            self.assertEqual(sum(totals[batch, s] for s in domain.STATES), 96)
            self.assertTrue(all(totals[batch, s] for s in domain.STATES))


if __name__ == "__main__":
    unittest.main()
