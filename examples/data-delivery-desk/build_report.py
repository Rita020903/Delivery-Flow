"""用本地 CSV 生成可离线打开的批次报告。只使用本仓库的演示数据。"""

import csv
import json
from pathlib import Path

from precheck import DEFAULT_CSV, MODES, check_batch

ROOT = Path(__file__).resolve().parent


def main():
    with DEFAULT_CSV.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for mode in MODES:
        checks = check_batch(DEFAULT_CSV, mode)
        by_id = {item_id: state for state, ids in checks.items() for item_id in ids}
        for row in rows:
            row[mode] = by_id[row["id"].strip()]
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = (ROOT / "report" / "template.html").read_text(encoding="utf-8")
    assert template.count("__BATCH_DATA__") == 1
    (ROOT / "index.html").write_text(template.replace("__BATCH_DATA__", payload), encoding="utf-8")


if __name__ == "__main__":
    main()
