import tempfile
import unittest
from pathlib import Path

from precheck import DEFAULT_CSV, check_batch, classify


class PrecheckTests(unittest.TestCase):
    def test_example_batch(self):
        partial = [f"P{i:03}" for i in range(1, 92, 6)]
        pending = check_batch(DEFAULT_CSV, "pending")
        self.assertEqual(len(pending["符合"]), 84)
        self.assertEqual(pending["待确认"], partial)
        self.assertEqual(pending["需补标"], [])
        leaf = check_batch(DEFAULT_CSV, "leaf")
        self.assertEqual(leaf["符合"], pending["符合"])
        self.assertEqual(leaf["待确认"], [])
        self.assertEqual(leaf["需补标"], partial)
        top = check_batch(DEFAULT_CSV, "top")
        self.assertEqual(top["符合"], [f"P{i:03}" for i in range(1, 101)])
        self.assertEqual(top["待确认"] + top["需补标"], [])

    def test_paths(self):
        ref = "家居 > 饮具 > 保温杯"
        for mode in ("pending", "leaf", "top"):
            self.assertEqual(classify(" 家居>饮具 >保温杯 ", ref, mode), "符合")
            for value in ("", "  ", "食品", "家居 > 饮具", "家居>>保温杯", "保温杯"):
                self.assertEqual(classify(value, ref, mode), "需补标")
            self.assertEqual(classify("家居", "", mode), "待确认")
            self.assertEqual(classify("", "", mode), "需补标")

    def test_custom_csv(self):
        header = "id,product,submitted_category,reference_path\n"
        row = 'X1,"A,B",家居,家居>饮具>保温杯\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_text(header + row, encoding="utf-8-sig")
            self.assertEqual(check_batch(path, "leaf")["需补标"], ["X1"])
            for invalid in ("id,product\n", header, header + "X1,A", header + row * 2):
                path.write_text(invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    check_batch(path, "pending")


if __name__ == "__main__":
    unittest.main()
