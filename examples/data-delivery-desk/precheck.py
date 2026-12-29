"""根据参照路径检查供应商提交的商品类目。"""

import argparse
import csv
from pathlib import Path

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "batch.csv"
FIELDS = ["id", "product", "submitted_category", "reference_path"]
MODES = {"pending": "待确认", "leaf": "需补标", "top": "符合"}


def classify(submitted, reference, mode):
    """只有提交值恰好是正确的一级类目时，验收口径才影响结论。"""
    actual = [part.strip() for part in submitted.split(">")]
    expected = [part.strip() for part in reference.split(">")]
    if not all(actual):
        return "需补标"
    if not all(expected):
        return "待确认"
    if actual == expected:
        return "符合"
    if actual == expected[:1]:
        return MODES[mode]
    return "需补标"


def check_batch(path, mode):
    groups = {"符合": [], "待确认": [], "需补标": []}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError("表头应为 " + ",".join(FIELDS))
        for row in reader:
            if len(row) != len(FIELDS):
                raise ValueError(f"第 {reader.line_num} 行应有 4 列")
            item_id, product, submitted, reference = map(str.strip, row)
            if not item_id or not product or item_id in seen:
                raise ValueError(f"第 {reader.line_num} 行缺少 ID、商品名或 ID 重复")
            seen.add(item_id)
            groups[classify(submitted, reference, mode)].append(item_id)
    if not seen:
        raise ValueError("没有商品记录")
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="pending", choices=MODES,
                        help="pending 口径待定（默认），leaf 要求完整路径，top 也接受正确一级类目")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="待检查的 CSV 路径")
    args = parser.parse_args()
    try:
        groups = check_batch(args.csv, args.mode)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"预检模式 {args.mode}  |  共 {sum(map(len, groups.values()))} 条")
    print("  |  ".join(f"{label} {len(ids)} 条" for label, ids in groups.items()))
    for label in ("待确认", "需补标"):
        if groups[label]:
            print(f"{label}样本 ID  " + "、".join(groups[label]))


if __name__ == "__main__":
    main()
