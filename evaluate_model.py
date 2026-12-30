"""Offline Chinese delivery study. Preview by default, --check to rescore, --model-dir and --out to run."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import time

from study_cases import fixtures

REPORT = Path(__file__).resolve().parent / "docs" / "qwen-local.json"
MODEL = "Qwen2.5-1.5B-Instruct"
REVISION = "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"
WEIGHTS = "0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717"
LIMIT = 32
SYSTEM = {
    "progress": """你是交付进度分析员。仅按以下口径计算，只输出一个非负整数，不要解释。
采集积压=计划−采集通过，标注积压=采集通过−标注通过。标注看板分母为采集通过，总览分母为全部计划。
当前已提交=待客户验收+可对账+已对账。客户验收=可对账+已对账。每条视频按任务去重。退回不算当前已提交，但保留第一次提交。动作行和视频分开计算。""",
    "risk": """你是交付风险审核员。只判断容量缺口，不推断是否实际延期。严格遵守下列规则。
累计待办=本期已流入待交+本期上游未流入+更早截止未交。
可用天数=max(0,原截止日相对今天的天数+1+模拟顺延天数)。
默认用本组最近7个完整日首交量，指定全团队时才用全团队首交量。不计重复提交和今天的首交。
预计容量=向下取整(首交量×可用天数÷7)。首交为零时容量为零。
累计待办大于预计容量答 ALERT，否则答 CLEAR。相等时答 CLEAR。若已给出程序核算的数值，直接比较这两个数。只输出一个代号，不解释。""",
    "attribution": """你是数据交付异常分析员。仅根据给定记录判断，不假设未提及的事实。
采集放行后才能标注，修订后需要复验，提交后等待客户验收。首次提交按任务去重，动作行正确率只统计已有判定的行。
严格按问题给出的选项作答。只输出一个英文代号，不要解释。""",
}
LABELS = {"risk": {"ALERT", "CLEAR"}, "translation": {"DIRECTION", "OMISSION", "COUNT", "TERM"},
          "stage": {"CAPTURE", "LABEL", "CLIENT", "UNKNOWN"}, "evidence": {"YES", "UNKNOWN"}}


def protocol():
    return dict(checkpoint="mlx-community/" + MODEL + "-4bit", revision=REVISION, weights_sha256=WEIGHTS,
                system=SYSTEM, max_tokens=LIMIT, temperature=0, language="zh", tools=False, attempts=1,
                history="none", control="Append program-computed outstanding volume and capacity. No verdict or gap.")


def messages(row, variant):
    return [{"role": "system", "content": SYSTEM[row["group"]]},
            {"role": "user", "content": variant["input"] + "\n" + row["question"]}]


def grade(key, raw, expected):
    if key.startswith("P"):
        match = re.fullmatch(r"([0-9]+)(?:\.0+)?", raw.strip())
        prediction = str(int(match[1])) if match else None
    else:
        n = int(key[1:])
        task = "risk" if key.startswith("R") else "translation" if n <= 4 else "stage" if n <= 8 else "evidence"
        prediction = raw.strip().upper()
        if prediction not in LABELS[task]:
            prediction = None
    passed = prediction == expected
    return dict(prediction=prediction, passed=passed, status="correct" if passed else "invalid" if prediction is None else "wrong")


def counts(items):
    return dict(total=len(items), passed=sum(r["passed"] for r in items),
                invalid=sum(r["status"] == "invalid" for r in items))


def matrix(items, control=False):
    buckets = {name: [] for name in ("hit", "missed", "false_alarm", "correct_clear", "invalid_alert", "invalid_clear")}
    paired = []
    verdict = {}
    for r in items:
        v = r["control"] if control else r
        positive = r["expected"] == "ALERT"
        if v["status"] == "invalid":
            key = "invalid_alert" if positive else "invalid_clear"
        elif positive:
            key = "hit" if v["passed"] else "missed"
        else:
            key = "correct_clear" if v["passed"] else "false_alarm"
        buckets[key].append(r["id"])
        verdict[r["id"]] = v["passed"]
        if v["passed"] and verdict.get(r["pair"]):
            paired.append([r["pair"], r["id"]])
    return dict(buckets, both_correct=paired)


def score(rows):
    groups = {k: [r for r in rows if r["group"] == k] for k in SYSTEM}
    probes = groups["risk"]
    moves = {"both": [], "control_only": [], "primary_only": [], "neither": []}
    for r in probes:
        if r["passed"]:
            key = "both" if r["control"]["passed"] else "primary_only"
        else:
            key = "control_only" if r["control"]["passed"] else "neither"
        moves[key].append(r["id"])
    return dict(primary=counts(rows), groups={k: counts(g) for k,g in groups.items()},
                risk=matrix(probes), controls=counts([r["control"] for r in probes]),
                risk_control=matrix(probes, True), paired=moves)


def run(predict):
    rows = fixtures()
    for row in rows:
        for variant in (row, row["control"]):
            if variant is None:
                continue
            output, ms = predict(messages(row, variant))
            if not isinstance(output, str) or type(ms) is not int or ms < 0:
                raise ValueError("Bad response")
            variant.update(output=output, ms=ms, **grade(row["id"], output, row["expected"]))
    return rows


def check(report):
    if report["model"] != MODEL or report["protocol"] != protocol() or report["quantization"] != "4-bit":
        raise ValueError("Model or protocol differs")
    outputs = iter((part["output"], part["ms"]) for r in report["cases"]
                   for part in (r, r["control"]) if part)
    try:
        rows = run(lambda _: next(outputs))
    except StopIteration:
        raise ValueError("Missing responses") from None
    if rows != report["cases"] or score(rows) != report["summary"]:
        raise ValueError("Inputs, references, grades or counts differ")
    return report["summary"]


def evaluate(path):
    path = path.resolve(strict=True)
    digest = hashlib.sha256()
    with (path / "model.safetensors").open("rb") as weights:
        for chunk in iter(lambda: weights.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != WEIGHTS:
        raise ValueError("Expected the pinned local checkpoint")
    os.environ["HF_HUB_OFFLINE"] = "1"
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    model, tokenizer = load(str(path), trust_remote_code=False)
    sampler = make_sampler(temp=0.0)

    def predict(chat):
        tokens = tokenizer.apply_chat_template(chat, tokenize=True, add_generation_prompt=True)
        start = time.perf_counter()
        raw = generate(model, tokenizer, prompt=tokens, max_tokens=LIMIT, sampler=sampler, verbose=False)
        return raw, round(1000 * (time.perf_counter() - start))

    rows = run(predict)
    return dict(model=MODEL, quantization="4-bit", protocol=protocol(),
                environment={k: version(k) for k in ("mlx", "mlx-lm", "transformers")},
                utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), summary=score(rows), cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", type=Path, nargs="?", const=REPORT)
    mode.add_argument("--model-dir", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if bool(args.model_dir) != bool(args.out):
        parser.error("Use both --model-dir and a new --out path")
    if args.model_dir:
        if args.out.exists():
            parser.error("Choose a new file to preserve the recorded run")
        report = evaluate(args.model_dir)
        summary = check(report)
        with args.out.open("x", encoding="utf-8") as target:
            json.dump(report, target, ensure_ascii=False, indent=2)
            target.write("\n")
    elif args.check:
        summary = check(json.loads(args.check.read_text(encoding="utf-8")))
    else:
        rows = fixtures()
        summary = dict(protocol=protocol(), primary=len(rows), controls=sum(bool(r["control"]) for r in rows))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
