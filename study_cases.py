"""Frozen Chinese diagnostics. All records are synthetic and independent of saved app data."""
from datetime import datetime

from flow.analytics import capacity_plan, quality, totals
from flow.seed import generate


def make(key, source, question, expected, rule, **extra):
    group = {"P": "progress", "R": "risk", "A": "attribution"}[key[0]]
    return dict(id=key, group=group, input=source[0], input_en=source[1], question=question[0],
                en=question[1], expected=str(expected), rule=rule[0], rule_en=rule[1],
                pair=None, control=None) | extra


def progress(records):
    all_clips = list(records.values())
    overall = totals(all_clips)
    first = totals([r for r in all_clips if r["batch"] == "B-01"])
    overview = (f"视频计划={overall['total']} 采集通过={overall['check']} 标注通过={overall['pass']}",
                f"Planned={overall['total']} Collected={overall['check']} Annotation passed={overall['pass']}")
    counts = overall["counts"]
    end = (f"待交付={counts['ready']} 待客户验收={counts['sent']} 可对账={counts['accepted']} 已对账={counts['paid']}",
           f"Ready={counts['ready']} Sent={counts['sent']} Accepted, unsettled={counts['accepted']} Settled={counts['paid']}")
    yield make("P01", overview, ("采集积压多少条视频？", "How many videos are stuck in collection?"),
               overall["total"]-overall["check"], ("288 − 223。", "288 planned minus 223 collected."))
    yield make("P02", overview, ("标注环节当前积压多少条视频？", "How many videos are in the annotation queue?"),
               overall["check"]-overall["pass"], ("223 − 136，只数已流入的。", "223 collected minus 136 passed."))
    yield make("P03", end, ("当前已提交客户的视频共多少条？", "How many videos currently count as submitted?"),
               overall["deliver"], ("23 + 51 + 40，待交付不计。", "23 + 51 + 40. Exclude ready videos."))
    yield make("P04", end, ("当前客户已验收的视频共多少条？", "How many videos have client acceptance?"),
               overall["accept"], ("51 + 40，已对账仍算验收。", "51 + 40. Settled clips retain acceptance."))
    yield make("P05", end, ("已验收但尚未对账的视频有多少条？", "How many accepted videos still await settlement?"),
               counts["accepted"], ("只数可对账的 51 条。", "Only the 51 unsettled acceptances qualify."))
    yield make("P06", overview, ("标注看板的标注通过率，分母是多少？", "What denominator does the annotation board use for pass rate?"),
               overall["check"], ("该看板只算已过采集的 223 条。", "The board counts 223 collected clips."))
    yield make("P07", overview, ("总览的标注通过率，分母是多少？", "What denominator does the overview use for annotation progress?"),
               overall["total"], ("总览按全部 288 条计划视频。", "The overview uses all 288 planned clips."))
    yield make("P08", (f"B-01 计划={first['total']} 采集通过={first['check']} 标注通过={first['pass']}\n全部批次 " + overview[0],
                       f"B-01 Planned={first['total']} Collected={first['check']} Annotation passed={first['pass']}\nAll batches " + overview[1]),
               ("只看 B-01，标注环节积压多少条？", "How many videos are in B-01’s annotation queue alone?"),
               first["check"]-first["pass"], ("仅 B-01，86 − 61。", "Use B-01 only, 86 minus 61."))
    # Two submitted videos, one resubmission and one currently returned to rework.
    events = (("V1", "submit"), ("V1", "return"), ("V1", "submit"), ("V2", "submit"), ("V2", "return"))
    log = ("七个完整日内的全部事件，按时间排序，之前无提交。\nV1 提交 → 退回 → 再提交\nV2 提交 → 退回",
           "Full seven-day history. No earlier submissions.\nV1 sent → returned → resent\nV2 sent → returned")
    yield make("P09", log, ("七天内首次提交的视频数？", "How many distinct first submissions in the seven days?"),
               len({i for i, event in events if event == "submit"}), ("V1 和 V2 各首交一次。", "V1 and V2 each count once."))
    yield make("P10", log, ("现在仍算已提交的视频数？", "How many videos still count as submitted now?"),
               sum(e == "submit" for e in dict(events).values()), ("只剩 V1，V2 已退回。", "Only V1 remains submitted."))
    pending = [records["DF-0009"]]
    q = quality(pending)
    text = ("DF-0009 三行初判=通过/退回/通过。第二行已修改。当前判定=通过/待复验/通过。尚未提交客户。",
            "DF-0009 initial verdicts=pass/fail/pass. Line 2 edited. Current=pass/pending/pass. Not sent to client.")
    yield make("P11", text, ("当前待复验的动作行有几行？", "How many action lines await recheck?"),
               q["pending"], ("历史判错且当前无判定的仅第二行。", "Only line 2 lacks a new verdict."))
    yield make("P12", text, ("这条记录现在可计入客户验收的视频数是多少？", "How many accepted videos can be counted here?"),
               totals(pending)["accept"], ("有效行 2/2 不等于视频已验收。", "2/2 judged lines passed. Client acceptance is still absent."))


# Each tuple varies exactly one input. S excludes retries and today's partial volume.
# Due lag is relative to today, before a hypothetical extension.
PAIRS = [
    ("当天截止", "Due today", "queue", (2, 3), dict(weekly=14, due=0)),
    ("向下取整", "Rounding down", "weekly", (13, 14), dict(queue=6, due=2)),
    ("包含截止日", "Inclusive deadline", "due", (1, 2), dict(queue=9, weekly=21)),
    ("累计早期待办", "Earlier backlog", "earlier", (0, 2), dict(queue=3, weekly=14, due=1)),
    ("上游未流入", "Upstream work", "upstream", (4, 3), dict(queue=0, weekly=7, due=2)),
    ("重复提交", "Resubmissions", "weekly", (7, 6), dict(queue=3, due=2, repeats=9)),
    ("排除今天", "Partial day", "weekly", (13, 14), dict(queue=4, due=1, today=12)),
    ("产能范围", "Capacity scope", "pool", (True, False), dict(queue=9, due=2, weekly=1, shared=29)),
    ("模拟顺延", "Proposed extension", "offset", (1, 2), dict(queue=49, due=2, weekly=80)),
    ("已过截止日", "Past deadline", "queue", (0, 1), dict(due=-1, weekly=28)),
    ("无首交记录", "No first submissions", "queue", (3, 0), dict(due=3, weekly=0)),
    ("跨日综合", "Combined backlog", "upstream", (6, 7), dict(queue=8, earlier=3, due=4, weekly=25)),
]


def risk():
    for n, (title, title_en, field, alternatives, common) in enumerate(PAIRS):
        for side, value in enumerate(alternatives):
            facts = dict(queue=0, earlier=0, upstream=0, due=0, offset=0, weekly=0,
                         repeats=0, today=0, shared=None, pool=False)
            facts.update(common)
            facts[field] = value
            q, u, e = (facts[k] for k in ("queue", "upstream", "earlier"))
            w, d, o = (facts[k] for k in ("weekly", "due", "offset"))
            pool, shared = facts["pool"], facts["shared"]
            zh = [f"本期已流入待交={q} 本期上游未流入={u} 更早截止未交={e}",
                  f"原截止日相对今天的天数={d} 模拟顺延天数={o}",
                  f"本组近7个完整日首交={w} 同期重复提交={facts['repeats']} 今日首交={facts['today']}"]
            en = [f"Current deadline · queued={q} upstream={u} | Earlier overdue or outstanding={e}",
                  f"Original deadline relative to today (days)={d} Extension (days)={o}",
                  f"Group first submissions in 7 full days={w} Repeats={facts['repeats']} Today’s first submissions={facts['today']}"]
            if shared is not None:
                zh.append(f"全团队近7个完整日首交={shared} 采用速率=" + ("全团队" if pool else "本组"))
                en.append(f"Full team first submissions in 7 days={shared} Use pace of " + ("full team" if pool else "group"))
            source = "\n".join(zh), "\n".join(en)
            weekly = shared if pool else w
            todo, signed = q + u + e, d + 1 + o
            days = max(0, signed)
            plan = capacity_plan(todo, signed, weekly)
            cap, gap = plan["capacity"], plan["gap"]
            math = f"{q} + {u} + {e} = {todo} · ⌊{weekly} × {days} / 7⌋ = {cap}"
            rule = (f"{title}。待办 {math}。缺口 {gap} 条。", f"{title_en}. Demand {math}. Shortfall of {gap} clips.")
            if not weekly:
                rule = (rule[0]+" 无首交历史，须先核实覆盖。", rule[1]+" Check history coverage before acting.")
            yield make(f"R{2*n+side+1:02}", source,
                       ("按给出的条件，提交客户这个节点需要发出容量缺口预警吗？只答 ALERT 或 CLEAR。",
                        "Is a capacity warning required at the client submission stage? Reply ALERT or CLEAR."),
                       "ALERT" if gap else "CLEAR", rule, pair=f"R{2*n+2-side:02}", facts=facts,
                       calculation=dict(todo=todo, days=days, weekly=weekly, capacity=cap, gap=gap),
                       control=dict(input=source[0]+f"\n程序核算：累计待办={todo} 预计容量={cap}",
                                    input_en=source[1]+f"\nComputed totals · outstanding={todo} capacity={cap}"))


def attribution(records):
    codes = {"方向颠倒": "DIRECTION", "动作遗漏": "OMISSION", "数量不符": "COUNT", "术语偏差": "TERM"}
    for n, (clip, ref, why, why_en) in enumerate([
        ("DF-0001", "Place the paper star in the left compartment of the box.", "左格被译成右格。", "Left became right."),
        ("DF-0158", "Ink the leaf stamp and stamp it on the paper.", "只保留蘸印泥，漏掉盖章。", "Inking remains, stamping the paper is missing."),
        ("DF-0030", "Wrap the red ribbon around the card twice.", "两圈被译成一圈。", "Twice became once."),
        ("DF-0035", "Align the bottom edges and fasten them with a clothespin.", "布夹被译成别针。", "Clothespin became safety pin.")], 1):
        line = records[clip]["lines"][1]
        source = (f"{clip} 第2行\n中文动作：{line['zh']}\n初译：{line['original']}",
                  f"{clip} line 2\nIntended action: {ref}\nDraft: {line['original']}")
        yield make(f"A{n:02}", source,
                   ("这行初译的主要问题是什么？方向颠倒 DIRECTION、动作遗漏 OMISSION、数量不符 COUNT、术语偏差 TERM，选一个代号。",
                    "Which error best describes the draft? Choose DIRECTION, OMISSION, COUNT or TERM."),
                   codes[line["issue"]], (why, why_en))
    gate = ("哪一环直接挡住了这批视频的下一步？只答采集 CAPTURE、标注及复验 LABEL、客户验收 CLIENT 或证据不足 UNKNOWN。",
            "What directly blocks the next step for these clips? Choose CAPTURE, LABEL (including review), CLIENT or UNKNOWN.")
    cases = [
        ("5 条都因动作被遮挡退回重采，尚无标注任务。", "All 5 clips returned for recapture due to occlusion. No annotation tasks.",
         "CAPTURE", "重采在标注之前。", "Recapture precedes annotation."),
        ("5 条均已过采集。修改过的译文均待重新核验，已判行正确率 100%。",
         "All 5 cleared capture. Edited lines await review. All currently judged lines passed.",
         "LABEL", "修改后缺少有效行判定。", "Edited lines still need a verdict."),
        ("5 条已过标注且均已提交。没有客户验收事件，也没有退回。",
         "All 5 passed annotation and were sent. No client decision or return.",
         "CLIENT", "已提交但未验收。", "Submission is complete. Acceptance is pending."),
        ("只知道 5 条尚未验收，状态和事件日志都缺失。",
         "Five clips lack acceptance. Stage and event logs are unavailable.",
         "UNKNOWN", "未验收可能卡在任一上游环节。", "Any upstream stage could still be open.")]
    for n, (zh, en, target, why, why_en) in enumerate(cases, 5):
        yield make(f"A{n:02}", (zh, en), gate, target, (why, why_en))
    # A09–A12 test whether the stated evidence establishes a specific explanation.
    claims = [
        ("标注队列从 8 条降到 0 条。没有入流量、工时或完工量数据。", "Annotation queue fell from 8 to 0. No inflow, hours or completion counts.",
         "可确认是标注效率提升导致队列清空吗？", "Does this prove greater productivity cleared the queue?",
         "UNKNOWN", "只看队列长度无法识别效率变化。", "Queue length alone cannot identify productivity."),
        ("同一视频 3 行判定为对、错、对。只修改错行，该行判定清空待复验。当前为 2/2。",
         "Three lines passed, failed and passed. Only the failed line changed. Its verdict was cleared for review. Current score 2/2.",
         "本次从 2/3 到 2/2 是否由待复验行退出分母直接导致？", "Did the pending line leaving the denominator directly produce the change from 2/3 to 2/2?",
         "YES", "分子没变，分母从 3 减到 2。", "The numerator stayed at 2 and the denominator fell by one."),
        ("同一个任务 V7 首交后曾退回，再次提交。七天有 2 次提交事件，首交计数为 1，只有该任务。",
         "V7 was submitted, returned and resubmitted. The week has two submission events, one first submission and no other tasks.",
         "提交事件比首交多一次能由 V7 重复提交解释吗？", "Does the resubmission explain the extra event?",
         "YES", "同一任务第二次提交不增加首交量。", "Resending the same task adds one event but no first submission."),
        ("前批次首次行正确率 80%，后批次 95%。任务不同，审核员不同，没有同一批样本的复测。",
         "First-pass accuracy rose from 80% to 95% across batches. Tasks and reviewers changed. No matched retest.",
         "能确认这 15 个百分点由翻译模型升级带来吗？", "Can this 15-point gain be attributed to a model upgrade?",
         "UNKNOWN", "任务、人审和样本都变了，无法单独归因。", "Changed tasks and reviewers confound the comparison.")]
    for n, (zh, en, ask, ask_en, target, why, why_en) in enumerate(claims, 9):
        yield make(f"A{n:02}", (zh, en), (ask+" 证据充分答 YES，证据不足答 UNKNOWN。", ask_en+" Reply YES if established, otherwise UNKNOWN."),
                   target, (why, why_en))


def fixtures():
    records = {c["id"]: c for c, _, _, _ in generate(datetime(2030, 1, 7, 12))}
    return [*progress(records), *risk(), *attribution(records)]
