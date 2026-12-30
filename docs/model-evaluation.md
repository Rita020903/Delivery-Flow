# Would you act on every delivery warning?

[中文](#中文) · [Inspect a missed warning](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#R16) · [Raw replies](qwen-local.json) · [Cases](../study_cases.py) · [Scorer](../evaluate_model.py)

**Both runs got 12 of 24 warning decisions right. Their operational costs differ.** Given the raw records, Qwen raised 20 warnings and missed two capacity gaps. With computed demand and capacity supplied, it warned on all 24 cases. Every safe case became a false alarm.

I would let the [capacity rule](../flow/analytics.py) trigger alerts, show the active team and time window, and let reviewers inspect the blocked clips before assigning a cause. The public demo uses this rule. Its [four capacity checks](../tests/test_capacity.py) are separate from the local model study.

## What the two runs caught

| Inputs to Qwen | Hits out of 12 gaps | Missed gaps | False alarms out of 12 covered | Correct clears | Correct decisions |
|---|---:|---:|---:|---:|---:|
| Raw delivery records | 10 | [2](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en&group=risk&result=missed) | [10](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en&group=risk&result=false_alarm) | 2 | 12/24 |
| Same records plus computed counts | 12 | 0 | [12](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en&mode=control&result=false_alarm) | 0 | 12/24 |

On the raw prompts, 10 of 20 alerts were false. Among the 12 covered cases, the false-positive rate was 10/12. The retest recovered R02 and R16 at the cost of R01 and R15. Always issuing a warning also scores 12/24 on this balanced set. **Each of the 12 pairs changed one input and crossed the decision threshold. Neither run got both sides of any pair right.** No risk output was invalid.

| Change | Rule-based decision | Raw replies | With counts |
|---|---|---|---|
| [R01 → R02](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#R02) · Due today | Capacity 2. Two clips fit, three leave a gap of 1. | CLEAR → CLEAR | ALERT → ALERT |
| [R15 → R16](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#R16) · Same nine clips, three days | The full team’s 29 first submissions per week cover 12 clips. The selected group’s one per week covers zero. | CLEAR → CLEAR | ALERT → ALERT |
| [R17 → R18](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#R18) · One more day | 49 clips at 80 first submissions per week. Capacity rises from 45 to 57. The gap closes. | ALERT → ALERT | ALERT → ALERT |

Nine cases had exactly enough capacity. Qwen raised eight false alarms there on the raw records. It also raised two on the three cases with spare capacity. This is a small collection of boundary cases. It cannot establish a general error rate or which internal calculation failed.

## Progress and attribution

| Primary task | Strict passes | Invalid format | Example |
|---|---:|---:|---|
| [Progress](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#P12) | 2/12 | 4 | DF-0009 had two approved lines and one pending revision. Qwen correctly counted the pending line, then counted one client acceptance despite no submission. Each question started fresh. |
| [Capacity warning](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en&group=risk) | 12/24 | 0 | Changing from full-team to group pace left the model’s verdict unchanged. |
| [Attribution](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#A07) | 6/12 | 0 | All five clips had been submitted. Qwen assigned the block to annotation instead of client acceptance. |
| **Total** | **20/48** | **4** | The 24 retests are scored separately. |

- [P09 and P10](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#P09) share an event log. Both videos had a first submission. Only one was still submitted after returns. Qwen answered one for each.
- [A01–A04](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#A01) tested draft translation errors. Qwen missed all four categories. It called left becoming right an omission. Locating the blocked stage scored 3/4 and evaluating evidence scored 3/4.
- [A12](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#A12) correctly withheld a claim about a model upgrade because tasks and reviewers changed. [A10](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#A10) withheld an explanation even though the record showed exactly how removing a pending line changed the denominator.

## How to interpret the run

- One offline run of Qwen2.5-1.5B-Instruct, 4-bit. There were 48 primary prompts and 24 additional controls. Every call used an empty history, one Chinese question, a task-specific system prompt and text records. No tools, answer corrections, hidden retries or English inference. The model saw the draft English translations for the four classification items. The English interface translates the cases for readers.
- The [synthetic generator](../flow/seed.py) is frozen at 2030-01-07 noon for reproducibility. P01–P08 use the 288-video workload and B-01. P11–P12 and A01–A04 use individual records. P09–P10, the risk pairs and A05–A12 are constructed scenarios. These examples contain no employer records, actual supplier evaluations or internship outcomes.
- The target is a projected **capacity shortfall at client submission** under the demo’s [planning rules](metrics.md). A warning is correct when cumulative unfinished clips exceed capacity. This is a test of rule application. Actual late deliveries were never observed. No history implies zero modeled capacity and calls for a coverage check.
- Outstanding clips include earlier unfinished work and current upstream clips. Days include today and the deadline, plus a simulated extension, with a lower bound of zero. Capacity is the floor of seven-day first submissions times available days divided by seven. Repeats and today’s incomplete volume are excluded. The whole-team scenario changes the pace only. The control appends demand and capacity without the gap or verdict.
- Progress accepts one nonnegative integer, including trailing decimal zeros. Other tasks require one allowed code, ignoring case and surrounding whitespace. Invalid replies fail strict scoring and are recorded separately. The limit of 32 generated tokens can truncate explanations. [P01](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#P01) contained the right count of 65 plus prose. A manual reading accepting that reply gives 3/12 for progress and 21/48 overall. Published scores keep the original rule.

## 中文

[回放漏报](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh&group=risk&result=missed) · [查看误报](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh&group=risk&result=false_alarm) · [程序补数后的复测](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh&mode=control)

**两轮预警都答对了 12/24。第二轮做到了零漏报，也把所有没有缺口的案例都报了一遍。** 对交付团队而言，第一轮会遗漏两次需要关注的缺口，第二轮要多核查两次无效警报。我的选择是让程序计算并触发预警，显示团队范围、日期和缺口，再由复核人沿记录查原因。

| 模型输入 | 命中 | 漏报 | 误报 | 正确放行 | 通过 |
|---|---:|---:|---:|---:|---:|
| 原始交付记录 | 10 | 2 | 10 | 2 | 12/24 |
| 同一记录加上累计待办和预计容量 | 12 | 0 | 12 | 0 | 12/24 |

原始输入下，20 次预警中有 10 次误报。在 12 道无缺口的题中，误报率为 10/12。复测挽回了 R02、R16，也把原本正确放行的 R01、R15 改判为预警。这组题正负各半，即使始终报警也能答对一半。

### 只改一个条件，判断有没有跟着变

- [R01 与 R02](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#R02) 当天截止，容量 2 条。待办从 2 条增至 3 条，缺口从 0 变成 1。主测两次都放行。
- [R15 与 R16](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#R16) 同样是 9 条待办、3 天可用。按全团队 7 天首交 29 条估算，可覆盖 12 条。仅按本组 7 天首交 1 条估算，容量取整后为 0。主测均放行，漏掉 9 条缺口。
- [R17 与 R18](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#R18) 待办 49 条，近 7 天首交 80 条。顺延 1 天时容量 45，顺延 2 天时容量 57，后者已经够用。两轮均持续报警。

12 对案例每对只变一个条件，按规则都应翻转。两轮模型均未完整答对任何一对。9 道容量刚好够的题里，主测误报 8 道。另有 3 道有余量的题，误报 2 道。样本特意覆盖临界情况，无法据此认定具体哪一步推理出了错。

### 进度与归因

48 道主测严格通过 **20 道**，其中进度 **2/12**、预警 **12/24**、归因 **6/12**。其余 28 条中，24 条答案错误，4 条进度答复格式不合规。24 道预警复测单列。

- [P09 与 P10](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#P09) 中，两个任务都首交过，退回后只剩一个仍算已提交。模型两题都答 1。[P11 与 P12](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#P12) 中，模型认出一行待复验，又把未提交的视频计入验收。
- [A01 至 A04](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#A01) 四道错译分类全错，左格译成右格被判为动作遗漏。流程卡点判断通过 3/4，[A07](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#A07) 已经提交、等待客户验收，却判在标注环节。
- 证据判断通过 3/4。[A12](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#A12) 中任务和审核员都换了，模型正确保留了对模型升级效果的疑问。[A10](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#A10) 的复验记录已能解释分母从 3 降到 2，模型仍答证据不足。

### 方法与边界

同一份本机 Qwen2.5-1.5B-Instruct 4-bit 权重，中文提问，逐题独立，贪心解码，每题只跑一次。总计 72 次，无工具调用。英译错误题保留英文初稿，网站英文版供阅读。采用固定模拟时间和 288 条虚构任务，另构造退回日志、预警对照和归因情境。不含真实供应商数据，结果与实习成果、线上看板的应用回归测试分开。

本次按公开看板的容量公式计分，**判断的是预计提交缺口，未观察实际逾期结果**。累计待办包括更早截止的未交视频、当期已流入及上游未流入任务。今天和截止日均计入可用天数，叠加模拟顺延后最低取零。容量为近 7 个完整自然日首交数乘可用天数再除以 7，向下取整。重复提交和今天的首交不计入。仅当待办大于容量时预警。零历史按零容量处理，实际决策前仍须核实数据覆盖。复测仅补入待办和容量，未给出缺口或结论。

进度题只收一个非负整数，允许小数部分全为零。其他题只收题目给定的一个代号，忽略首尾空白和大小写。每次最多生成 32 个 token，长解释可能截断。格式不合规单列，预警组两轮均无无效格式。[P01](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=zh#P01) 虽附带算式，仍可读出正确的 65。若人工额外接受这条，进度变为 3/12，总分为 21/48。正式结果保留原评分。

## Reproduce locally · 本机复核

Run from the repository root with Python 3.12. Rescoring uses the saved outputs and needs no model. 在仓库根目录执行，直接复算原输出，无需下载模型。

```sh
python3 -B evaluate_model.py --check
python3 -B -m unittest tests.test_local_model
```

For new inference on Apple silicon, use a local copy of the [pinned model and tokenizer](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/tree/8b403126fc14f14cfc99bb4cfa72ecbc129ea677). The runner verifies the weight digest and refuses to overwrite prior runs. Results can vary across runtimes. 重新推理需要 Apple 芯片电脑和指定的完整权重、分词器。替换本地路径，结果写入新文件。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install mlx==0.33.0 mlx-lm==0.32.2 transformers==5.27.1
python3 -B evaluate_model.py --model-dir /path/to/local/model --out new-run.json
python3 -B evaluate_model.py --check new-run.json
```
