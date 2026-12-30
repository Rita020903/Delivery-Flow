# Can the second deadline hold? · 第二批还能按时交吗？

[Try the planner](https://rita020903.github.io/Delivery-Flow/?lang=en) · [试算两天](https://rita020903.github.io/Delivery-Flow/?lang=zh) · [Script / 离线脚本](../evaluate_product.py)

## One change, three schedules

In Deadline risk, select Client acceptance and move B-01 by two days. The original what-if moved every deadline. The new comparison also shows what a single concession buys. It includes batches outside a filter, sorts revised dates, merges ties and counts the same team capacity just once.

The [seed replay](../flow/seed.py) starts at noon on 7 January 2030. All 288 simulated clips share the team's pace of 86 acceptances in the preceding seven complete days. The browser uses the current clock. Figures can differ.

| Acceptance checkpoint | Cumulative need | Original gap | Only B-01 +2 days | All +2 days |
| --- | ---: | ---: | ---: | ---: |
| B-01 | 50 | 14 | 0 | 0 |
| B-02 | 118 | 32 | 32 | 8 |
| B-03 | 197 | 38 | 38 | 13 |

Only the first deadline moved in the middle scenario. By 13 January capacity was still 86 for 118 outstanding clips. Closing that gap calls for at least five more acceptances per day over seven days. Check supply at earlier stages before committing. Gaps overlap. Never sum the rows.

## Simulated warning backtest

I generated 60 independent queues of 54–92 jobs. Each has seven prior days, followed by seven independently sampled daily capacity events conditional on pace and a weekly shock. Demand, pace, shifts and noise use a fixed seed. Each morning the planner sees only earlier events. A week counts as late if the realized capacity cannot cover demand. Count only the first alarm per week. Lead includes the warning day. No one intervenes in the simulation.

| Policy / 预警策略 | Correct alerts / 命中 | Missed / 漏报 | False alarms / 误报 | Reviews / 需复核周数 | Median days left on hits / 命中时剩余天数中位数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Never / 从不报警 | 0 | 38 | 0 | 0 | — |
| Always / 全部报警 | 38 | 0 | 22 | 60 | 7 |
| Freeze prior pace / 固定上周速率 | 37 | 1 | 3 | 40 | 7 |
| Rolling seven days / 滚动七日 | 37 | 1 | 4 | 41 | 7 |

Both pace rules updated outstanding demand daily. The rolling estimate produced one more false alarm at equal recall. This provides no reason to claim it is more accurate. The synthetic weeks isolate one milestone and omit supplier competition and dependencies. [Qwen’s 24 warning questions](model-evaluation.md) tested whether a model could apply a specified rule. They have no observed delivery outcomes.

## 中文

固定模拟时间为 2030 年 1 月 7 日中午，全队近七个完整自然日验收 86 条。旧推演统一移动截止日，新版增加只延一批的对照。筛选单批后仍能看见全队的交期压力。跨过其他批次时重新排序，同日合并，容量只算一次。

第一批顺延两天能补上首个缺口。若第二批仍需 1 月 13 日交付，累计待办 118 条，容量仍为 86 条，七天内平均每天至少多验收 5 条。只有全部交期都移动，第二个缺口才会降至 8 条。不能把累计缺口相加，承诺前还要检查上游供给。在线样例按当前日期生成，数字可能不同。

我另造 60 周独立任务，每周 54–92 条，先生成七天历史，再抽样当周的速率变化和每日波动。每天早上仅使用已发生的完工事件，周末按实际模拟容量能否覆盖本周任务判定延期。每周只计首次警报，剩余天数含当天。两种速率方案都每日更新待办，固定上周速率与滚动七日均漏报一次，后者多一次误报。这里仅模拟单节点，未加入干预及供应商争用。没有使用真实业务数据。原 Qwen 评测的 24 题用于检验规则理解，单独计分。

Run locally / 离线复算

```sh
python3 -B evaluate_product.py
python3 -B -m unittest tests.test_schedule tests.test_capacity
```
