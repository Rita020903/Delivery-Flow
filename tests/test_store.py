"""Round trips through real isolated SQLite files and the dashboard aggregations."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timedelta
import io
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from flow.analytics import dashboard
from flow.domain import Conflict, FILTERS
from flow.storage import HEADER, Store


def task(pid, **fields):
    values = dict(id=pid, scene="画室", room="小厅", task="折纸", variant="红色", batch="Q1",
                  vendor="新芽", instruction="将纸张放在左格。", due="2030-05-10", unit_price="12.05")
    return {**values, **fields}


def as_csv(*tasks):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=HEADER)
    writer.writeheader()
    writer.writerows(tasks)
    return stream.getvalue()


def read_csv(raw):
    return list(csv.DictReader(io.StringIO(raw, newline="")))


class StoreTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = directory.name
        self.store = Store(self.folder, empty=True)

    def refs(self, *ids):
        return [{"id": pid, "rev": self.store.detail(pid)["case"]["rev"]} for pid in ids]

    def move(self, pid, action, **args):
        return self.store.transition(dict(items=self.refs(pid), action=action, **args))

    def send_to_review(self, pid):
        self.move(pid, "capture", clip="SIM-" + pid)
        self.move(pid, "check", instruction="把纸放进左格。")
        self.move(pid, "annotate", zh=["拿起纸。", "放入左格。"])
        self.move(pid, "translate", en=["Pick up the paper.", "Put it in the left compartment."])

    def test_zero_data_and_no_matches(self):
        for query in ({}, {"vendor": "缺失"}):
            view = self.store.view(query)
            self.assertEqual(view["records"], [])
            self.assertEqual(view["deadlines"], [])
            self.assertEqual(view["pace"], {"check": 0, "pass": 0, "deliver": 0, "accept": 0})
            self.assertEqual(view["quality"]["last_n"], 0)
            self.assertEqual(view["counts"], {})
            self.assertTrue(all(not groups for groups in view["groups"].values()))
            for kind in ("delivery", "ledger", "progress"):
                self.assertEqual(read_csv(self.store.export(kind, query)), [])
            if not query:
                self.store.ingest(as_csv(task("A")))
        self.assertEqual(view["options"]["vendor"], ["新芽"])

    def test_template_bom_quoting_and_exact_money(self):
        template = self.store.export("template", {})
        self.assertEqual(self.store.ingest("\ufeff" + template), {"count": 1})
        self.assertEqual(self.store.detail("MY-0001")["case"]["cents"], 1250)
        self.store.ingest(as_csv(task("A", scene='纸,艺"组', unit_price="0.29"),
                                 task("B", unit_price="0"), task("C", unit_price="999999.99")))
        self.assertEqual(self.store.detail("A")["case"]["scene"], '纸,艺"组')
        for pid, cents in (("A", 29), ("B", 0), ("C", 99999999)):
            self.assertEqual(self.store.detail(pid)["case"]["cents"], cents)
        with self.assertRaises(ValueError):
            self.store.export("unsupported", {})

    def test_import_rolls_back_partial_data_and_rejects_bad_rows(self):
        self.store.ingest(as_csv(task("A")))
        for suffix in (task("A"), task("B")):
            with self.assertRaises(Conflict):
                self.store.ingest(as_csv(task("B"), suffix))
        for fields in ({"unit_price": "3.145"}, {"unit_price": "-1"}, {"unit_price": "1e4"},
                       {"due": "2027-02-29"}, {"room": " "}, {"id": "A/1"}, {"id": "x"*41}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.store.ingest(as_csv(task("B"), {**task("C"), **fields}))
        for raw in (None, "", "bad,header", as_csv(), as_csv() + "id,room", as_csv() + '"oops',
                    as_csv(*(task(f"P{i}") for i in range(501)))):
            with self.assertRaises(ValueError):
                self.store.ingest(raw)
        self.assertEqual([c["id"] for c in self.store.view({})["records"]], ["A"])
        self.assertEqual(len(self.store.detail("A")["events"]), 1)

    def test_filters_intersect_and_recompute_groups(self):
        seeded = Store(self.folder)
        full = seeded.view({})
        self.assertEqual(full["total"], 288)
        self.assertEqual(len(full["options"]["scene"]), 4)
        sample = full["records"][0]
        query = {}
        for key in FILTERS:
            query[key] = sample[key]
            selected = seeded.view(query)
            expected = [c for c in full["records"] if all(c[k] == v for k, v in query.items())]
            self.assertEqual(selected["records"], expected)
            self.assertEqual(selected["options"], full["options"])
            self.assertEqual(selected["counts"], dict(Counter(c["status"] for c in expected)))
            for groups in selected["groups"].values():
                self.assertEqual(sum(g["total"] for g in groups), len(expected))
                self.assertEqual(sum(g["payable"] for g in groups), selected["payable"])
                self.assertEqual(sum(g["quality"]["first_n"] for g in groups),
                                 selected["quality"]["first_n"])
        self.assertEqual(selected["total"], 1)
        self.assertNotIn("example", sample)
        self.assertNotIn("lines", sample)

    def test_history_immutable_after_rework_and_customer_return(self):
        self.store.ingest(as_csv(task("A")))
        self.send_to_review("A")
        self.move("A", "fail", errors=[1], note="漏词", category="动作遗漏")
        self.move("A", "correct", en=["Pick up a sheet of paper.", "Put it in the left compartment."])
        q = self.store.view({})["quality"]
        self.assertEqual((q["first"], q["first_n"], q["last"], q["last_n"], q["pending"]),
                         (1, 2, 1, 1, 1))
        self.move("A", "pass")
        self.move("A", "deliver")
        self.assertEqual(len(read_csv(self.store.export("delivery", {}))), 2)
        self.move("A", "return", note="确认方位", errors=[2], category="方向颠倒")
        reopened = Store(self.folder)
        view = reopened.view({})
        self.assertEqual((view["pass"], view["accept"], view["payable"]), (0, 0, 0))
        self.assertEqual(read_csv(reopened.export("delivery", {})), [])
        q = view["quality"]
        self.assertEqual((q["first"], q["first_n"], q["last"], q["last_n"]), (1, 2, 1, 2))
        self.assertEqual((q["resolved"], q["new_errors"], q["pending"]), (1, 1, 0))
        self.assertEqual(q["issues"], {"动作遗漏": 1, "方向颠倒": 1})
        events = reopened.detail("A")["events"]
        self.assertEqual([e["rev"] for e in events], list(range(9, -1, -1)))
        by_step = {e["action"]: e for e in events}
        self.assertEqual(by_step["fail"]["lines"][0]["en"], "Pick up the paper.")
        self.assertEqual(by_step["pass"]["lines"][0]["en"], "Pick up a sheet of paper.")
        self.assertIsNone(by_step["correct"]["lines"][0]["last"])
        self.assertTrue(by_step["pass"]["lines"][1]["last"])
        self.assertFalse(by_step["return"]["lines"][1]["last"])

    def test_case_and_history_use_same_normalized_id(self):
        self.store.ingest(as_csv(task("A")))
        self.assertEqual(self.store.detail(" A "), self.store.detail("A"))

    def test_concurrent_duplicate_writes_are_effectively_once(self):
        self.store.ingest(as_csv(task("A")))
        payload = dict(action="capture", items=self.refs("A"), clip="T-1")
        gate = Barrier(2, timeout=8)

        def submit():
            gate.wait()
            try:
                return self.store.transition(payload)["count"]
            except Conflict:
                return 0

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: submit(), range(2)))
        self.assertEqual(sorted(results), [0, 1])
        detail = self.store.detail("A")
        self.assertEqual(detail["case"]["rev"], 1)
        self.assertEqual([e["action"] for e in detail["events"]], ["capture", "create"])

    def test_bulk_atomicity_and_shared_receipt(self):
        self.store.ingest(as_csv(task("A", vendor="=17+3"), task("B", vendor="=17+3", unit_price="0.05")))
        for pid in ("A", "B"):
            self.send_to_review(pid)
        with self.assertRaises(ValueError):
            self.store.transition(dict(action="pass", items=self.refs("A", "B")))
        self.move("A", "pass")
        before = self.store.detail("A")
        a, b = self.refs("A", "B")
        for bad, error in ((a, Conflict), (b, Conflict), (dict(b, id="absent"), LookupError),
                           (dict(b, rev=0), Conflict)):
            with self.assertRaises(error):
                self.store.transition(dict(action="deliver", items=[a, bad]))
            self.assertEqual(self.store.detail("A"), before)
        self.move("B", "pass")
        self.assertFalse(read_csv(self.store.export("delivery", {})))
        for action in ("deliver", "accept"):
            refs = self.refs("A", "B")
            result = self.store.transition(dict(action=action, items=refs))
            self.assertEqual(result, {"count": 2, "receipt": ""})
            self.assertEqual(len(read_csv(self.store.export("delivery", {}))), 4)
            if action == "deliver":
                self.assertFalse(read_csv(self.store.export("ledger", {})))
        self.assertEqual(self.store.view({})["payable"], 1210)
        refs = self.refs("A", "B")
        paid = self.store.transition(dict(action="settle", items=refs))
        self.assertTrue(paid["receipt"].startswith("RC-"))
        with self.assertRaises(Conflict):
            self.store.transition(dict(action="settle", items=refs))
        ledger = read_csv(self.store.export("ledger", {"vendor": "=17+3"}))
        self.assertEqual([r["单价_元"] for r in ledger], ["12.05", "0.05"])
        self.assertTrue(all(r["供应商"] == "'=17+3" for r in ledger))
        self.assertEqual([r["对账单号"] for r in ledger], [paid["receipt"]] * 2)
        self.assertFalse(read_csv(self.store.export("ledger", {"vendor": "新芽"})))
        for pid in ("A", "B"):
            events = self.store.detail(pid)["events"]
            self.assertEqual(events[0]["receipt"], paid["receipt"])
            self.assertEqual(events[1]["receipt"], "")
            self.assertEqual(sum(e["action"] == "settle" for e in events), 1)
        view = self.store.view({})
        self.assertEqual((view["accept"], view["payable"], view["settled"]), (2, 0, 1210))
        progress, = read_csv(self.store.export("progress", {}))
        self.assertEqual((progress["已对账金额"], progress["可对账金额"]), ("12.10", "0.00"))

    def test_first_pass_only_counts_once_even_after_reopening(self):
        self.store.ingest(as_csv(task("A")))
        self.send_to_review("A")
        self.move("A", "pass")
        self.move("A", "deliver")
        self.move("A", "return", note="确认方位", errors=[2], category="方向颠倒")
        self.move("A", "appeal", note="复查")
        self.move("A", "uphold", note="同意")
        self.move("A", "pass")
        # Move both simulated passes into the observation window on different days.
        for rev, days in ((5, 3), (10, 1)):
            at = (datetime.now() - timedelta(days=days)).isoformat()
            with self.store.connect(True) as db:
                db.execute("UPDATE history SET at=? WHERE id='A' AND rev=?", (at, rev))
        view = self.store.view({})
        self.assertEqual(view["pace"]["pass"], 1 / 7)
        self.assertEqual([r["pass"] for r in view["series"]], [0, 0, 0, 0, 1, 0, 0])
        self.assertEqual(view["pace"]["check"], 0)
        self.assertEqual(view["groups"]["scene"][0]["speed"], view["pace"])

    def test_delivery_is_distinct_from_acceptance_and_counts_once(self):
        self.store.ingest(as_csv(task("DF-0001")))
        self.assertFalse(self.store.view({})["has_demo"])
        self.send_to_review("DF-0001")
        for action in ("pass", "deliver"):
            self.move("DF-0001", action)
        first = self.store.view({})
        self.assertEqual((first["deliver"], first["accept"], first["payable"]), (1, 0, 0))
        self.move("DF-0001", "return", note="确认方位", errors=[2], category="方向颠倒")
        self.assertEqual(self.store.view({})["deliver"], 0)
        self.move("DF-0001", "appeal", note="复查")
        self.move("DF-0001", "uphold", note="同意")
        for action in ("pass", "deliver", "accept"):
            self.move("DF-0001", action)
        with self.store.connect(True) as db:
            for rev, days in ((6, 5), (11, 1)):
                at = (datetime.now() - timedelta(days=days)).isoformat()
                db.execute("UPDATE history SET at=? WHERE id='DF-0001' AND rev=?", (at, rev))
        final = self.store.view({})
        self.assertEqual([r["deliver"] for r in final["series"]], [0, 0, 1, 0, 0, 0, 0])
        self.assertEqual(final["pace"]["deliver"], 1 / 7)
        self.assertEqual((final["deliver"], final["accept"], final["payable"]), (1, 1, 1205))
        self.assertEqual(read_csv(self.store.export("progress", {}))[0]["当前已提交"], "1")

    def test_issue_export_preserves_rejected_revision_and_respects_scope(self):
        self.store.ingest(as_csv(task("A")))
        self.send_to_review("A")
        start = self.store.detail("A")["case"]["lines"][1]["en"]
        self.move("A","fail",errors=[2],category="方向颠倒",note="检查隔间")
        self.move("A","correct",en=["Pick up paper.", "Use the middle compartment."])
        draft, = read_csv(self.store.export("issues", {}))
        self.assertEqual((draft["初译"],draft["当前判定"]),(start,"待复验"))
        self.move("A","pass")
        self.move("A","deliver")
        self.move("A","return",errors=[2],category="指令不符",note="应为左侧")
        self.move("A","correct",en=["Pick up paper.", "Use the left compartment."])
        self.move("A","pass")
        row, = read_csv(self.store.export("issues", {"batch":"Q1"}))
        self.assertEqual((row["初译"], row["退回时译文"], row["当前译文"]),
                         (start, "Use the middle compartment.", "Use the left compartment."))
        self.assertEqual((row["退回环节"],row["当前判定"],row["行号"]),("客户","通过","2"))
        self.assertIn("应为左侧",row["退回说明"])
        self.assertFalse(read_csv(self.store.export("issues", {"batch":"Q2"})))

    def test_mixed_suppliers_cannot_share_one_receipt(self):
        self.store.ingest(as_csv(task("A"), task("B", vendor="另一个组")))
        for pid in ("A", "B"):
            self.send_to_review(pid)
            for action in ("pass", "deliver", "accept"):
                self.move(pid, action)
        before = [self.store.detail(pid) for pid in ("A", "B")]
        with self.assertRaisesRegex(ValueError, "供应商"):
            self.store.transition(dict(action="settle", items=self.refs("A", "B")))
        self.assertEqual(before, [self.store.detail(pid) for pid in ("A", "B")])
        self.assertEqual(self.store.view({})["settled"], 0)

    def test_shared_capacity_and_shifted_deadlines(self):
        today = date(2030, 1, 10)
        self.store.ingest(as_csv(*(task(f"T{i}", batch=f"B{i // 2}",
                                       due=(today + timedelta(days=i // 2)).isoformat())
                                   for i in range(8))))
        items = [self.store.detail(f"T{i}")["case"] for i in range(8)]
        # Four completions five to eight days ago. The oldest is outside the window.
        for i, c in enumerate(items):
            c["status"] = "plan" if i < 4 else "write"
        dates = {c["id"]: {} for c in items}
        for days, c in enumerate(items[4:], 5):
            dates[c["id"]]["check"] = (today - timedelta(days=days)).isoformat()
        view = dashboard(items, dates, today, 0)
        self.assertEqual(view["pace"]["check"], 3 / 7)
        self.assertEqual(view["pace"]["pass"], 0)
        first, second, third, _ = view["deadlines"]
        self.assertEqual(first["days"], 1)
        self.assertEqual(second["check"], dict(todo=4, capacity=0, gap=4))
        self.assertEqual(third["check"], dict(todo=4, capacity=1, gap=3))
        self.assertEqual(third["pass"]["todo"], 6)
        self.assertEqual(third["accept"]["todo"], 6)
        later = dashboard(items, dates, today, 5)
        self.assertEqual(later["deadlines"][1]["check"], dict(todo=4, capacity=3, gap=1))
        for key in ("series", "counts", "pace", "quality", "accept"):
            self.assertEqual(later[key], view[key])
        expired = dashboard(items, dates, today + timedelta(days=10), 0)
        self.assertTrue(all(d["days"] == 0 for d in expired["deadlines"]))
        for offset in (-1, 31, "unexpected"):
            with self.assertRaises(ValueError):
                self.store.view({"offset": offset})


if __name__ == "__main__":
    unittest.main()
