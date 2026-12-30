# 指标口径与接口约定

[返回使用说明](../README.zh-CN.md) · [状态机](../flow/domain.py) · [统计](../flow/analytics.py) · [存储](../flow/storage.py) · [HTTP](../flow/server.py)

## 一条视频和多行动作

`id` 唯一标识一条计划视频。重采时换的是 `clip` 视频标识，原任务编号保留。多条视频可以共享一套场景、房间、任务和变体。预置数据中，4 个场景各有 2 个房间，每个房间包含 3 个任务、每个任务有 2 个变体。每套脚本由 2 家虚构供应商分别在 3 个批次提交，共 288 条视频。

每条视频有 1–24 个中文动作步骤，英译行数和顺序需要对应。`lines` 从提交中文步骤起出现，尚未标注的记录为空列表。每行保留中文 `zh`、初译 `original`、当前译文 `en`、首次判定 `first`、当前判定 `last` 和最近一次退回原因 `issue`。单条详情中的 `flags` 按当前文本临时计算，不写入历史快照。

## 各环节进度

所有统计先取全局筛选的交集，再计算总量和各维度分组。分组按字段值合并。同名的房间或任务如需分别查看，请先限定上级场景。下方状态、文本搜索和分页不会改变看板指标。

| 字段 | 计数规则 |
| --- | --- |
| `total` | 当前筛选范围内的计划视频数，每个编号只计一次 |
| `counts` | 按当前状态统计视频数，未出现的状态按 0 处理 |
| `check` | 采集通过。除 `plan / clip / retake` 外的所有视频 |
| `pass` | 当前标注通过。处于 `ready / sent / accepted / paid` 的视频 |
| `deliver` | 当前已提交量。处于 `sent / accepted / paid` 的视频 |
| `accept` | 客户验收量。处于 `accepted / paid` 的视频 |
| `payable` | 仅 `accepted` 的单价之和，单位为分 |
| `settled` | 仅 `paid` 的单价之和，单位为分 |

总览中采集和标注进度的分母均为 `total`。标注看板关注已经流入该节点的视频，分母为 `check`。采集积压为 `total - check`，标注积压为 `check - pass`。检查恒等式时，应满足 `0 ≤ accept ≤ deliver ≤ pass ≤ check ≤ total`。交付后若客户退回，当前标注通过量减少，复验通过后再恢复。

对账资格按整条视频判定。三行都通过只产生一条待交付记录。客户验收通过后才可以登记对账，登记只把金额从 `payable` 移到 `settled`，客户验收量不变。系统没有支付接口。

## 逐行质检

判定取值为 `true`、`false` 或 `null`，分别表示通过、退回和暂时没有有效判定。每次退回须一次选全问题行，未勾选行视为通过。同次退回共用一个错误类别。首次判定在首次行质检时写入，之后保留。补交稿中只要某行译文发生变化，该行的当前判定立即变为 `null`，等待复验。

| `quality` 字段 | 口径 |
| --- | --- |
| `rows` | 已录入的中文步骤总行数，含尚未判定的步骤 |
| `first / first_n` | 首次判为正确的行数 ÷ 有首次判定的行数 |
| `last / last_n` | 当前判为正确的行数 ÷ 有当前判定的行数 |
| `resolved` | 初判错、当前通过的行数 |
| `new_errors` | 初判通过、当前退回的行数 |
| `pending` | 有首次判定、当前等待复验判定的行数 |
| `issues` | 每行按最近一次退回类别计一次，含已修复的行 |

`records[].pending` 表示该视频当前被判错的行数（`last == false`）。它和上表的 `quality.pending` 统计对象不同。分母为零时界面显示“—”。

以 DF-0001 为例，第二步被退回。假设只修改第二行，其余两行不变。

| 节点 | 首次正确率 | 当前正确率 | 等待复验的行 | 可对账 |
| --- | --- | --- | --- | --- |
| 退回后 | 2/3 | 2/3 | 0 | 否 |
| 补交后 | 2/3 | 2/2 | 1 | 否 |
| 复验通过 | 2/3 | 3/3 | 0 | 否 |
| 客户验收通过 | 2/3 | 3/3 | 0 | 是 |

补交后当前正确率已经达到 100%，此时仍缺少第二行的有效判断。比较正确率需要同时核对分母、人工修订和版本。若要评估模型迭代，应另用固定测试集和一致的人工参照。方向、数量、长度规则只做启发式提示，可能漏掉术语、视角、复合方向和语义差异。最终判定由人提交。

## 日均速率与截止风险

`series` 使用本机日期之前的 7 个完整自然日，今天的操作会改变当前状态，次日才进入速率统计。每条视频分别取最早的 `check`、`pass`、`deliver` 和 `accept` 事件日期。客户退回会使当前已提交量下降，重复提交时首交速率只计算第一次。复验后再次通过不会增加首次通过量，客户退回也不会删除之前的首次通过事件。没有记录的日子计零。`pace` 和各分组的 `speed` 都用七天合计除以 7。

对每个原截止日，把该日及更早截止的任务放在一起，按节点计算。设 `S` 是筛选后该节点过去 7 天首次达成该节点的视频总数，`offset` 是模拟顺延的自然日数。

```text
可用天数 days     = max(0, 原截止日 − 今天 + 1 + offset)
累计待办 todo     = 截止至该日、当前尚未通过此节点的视频数
预计容量 capacity = floor(S × days / 7)
缺口 gap          = max(0, todo − capacity)
```

例如某节点前 7 天通过 14 条，今天截止的待办有 3 条，明天另有 2 条。今天的待办与容量是 3 和 2，明天累计是 5 和 4。两行缺口各为 1，不能加成 2。模拟顺延 1 天后，容量分别为 4 和 6。原始日期、待办和历史保持不变。

下游的累计待办包含上游尚未流入的视频。同一节点的所有截止日都用当前筛选范围内的历史速率。若只想看一家供应商的缺口，需先按供应商筛选。推演假设近期处理速度可以延续，没有模拟跨节点等待、未来返工或人力变化。冷启动时缺少历史，容量可能为零，这时应优先检查样本覆盖。

## 状态与提交动作

`create` 是导入或生成任务时自动记录的建档事件。每条记录从 `plan`、修订号 `0` 开始。所有写入都在本机完成。

| 当前状态 | `action` | 下一状态 | 附加字段与校验 |
| --- | --- | --- | --- |
| `plan` 待采集、`retake` 待重采 | `capture` | `clip` 待指令质检 | `clip` 必填，最多 100 字符。重采需要不同于上次的标识 |
| `clip` | `reshoot` | `retake` | `note` 写明重采原因 |
| `clip` | `check` | `write` 待中文标注 | `instruction` 必填，最多 240 字符 |
| `write` | `annotate` | `translate` 待英译 | `zh` 为 1–24 个非空字符串，每行最多 500 字符 |
| `translate` | `translate` | `review` 待行质检 | `en` 逐行对应 `zh`，每行最多 500 字符 |
| `review`、`retry` 待复验 | `fail` | `fix` 待返工 | `errors`、`category`、`note` 均必填 |
| `review`、`retry` | `pass` | `ready` 待交付 | 所有行确认通过，`errors` 省略或为空数组 |
| `fix` | `correct` | `retry` | `en` 提供全量译文，每条退回行都要修订 |
| `fix` | `appeal` | `appeal` 待仲裁 | `note` 写明申诉依据 |
| `appeal` | `uphold` | `retry` | `note` 写明支持理由，仍须复验 |
| `appeal` | `deny` | `fix` | `note` 写明驳回理由 |
| `ready` | `deliver` | `sent` 待客户验收 | 每行 `last` 都必须为 `true` |
| `sent` | `return` | `fix` | `errors`、`category`、`note` 均必填 |
| `sent` | `accept` | `accepted` 可对账 | 有问题行时须先退回，不能直接验收 |
| `accepted` | `settle` | `paid` 已对账 | 同一事务限一家供应商，写入共同的 `receipt` 单号 |
| `paid` | 无 | 终态 | 保留历史与导出能力 |

`errors` 为从 1 开始的整数行号数组。`category` 取自 `/api/view` 里的 `categories`。`note` 最多 500 字符。重采、退回、申诉和仲裁时必填。提交字符串会折叠多余空白。

## HTTP API

默认地址为 `http://127.0.0.1:8751`。仅接受本机地址，请使用同源页面或本机脚本。POST 请求头须带 `Content-Type: application/json` 和 `X-Flow: 1`。请求体最多 2,200,000 字节。返回的 JSON 默认使用 UTF-8，下载文件为 UTF-8 BOM CSV。

| 请求 | 输入和返回 |
| --- | --- |
| `GET /api/view` | 可选 `batch`、`vendor`、`scene`、`room`、`task`、`variant` 精确筛选及 `offset` 整数 0–30。返回统计、`groups`、`series`、`deadlines`、任务摘要 `records`、全库筛选选项 `options` 及状态字典 |
| `GET /api/case?id=DF-0001` | 返回当前 `case` 和按修订号倒序的 `events`。每个事件包含时间、动作、说明及当时的指令、视频标识、步骤和对账单号 |
| `POST /api/transition` | `action`、`items` 和上表的附加字段。每个元素包含 `id` 和读取时的整数 `rev`。成功返回 `count` 及 `receipt`，未对账时单号为空字符串 |
| `POST /api/import` | JSON 对象中的 `csv` 为含表头的 CSV 全文。成功返回 201 和 `count` |
| `GET /api/export?kind=template` | 导入模板及一条示例任务 |
| `GET /api/export?kind=progress` | 按场景归总计划、里程碑和金额 |
| `GET /api/export?kind=issues` | 曾被退回的动作行，每个视频编号和行号仅一条。含初译、首次判定、最近一次退回时的版本与依据、当前译文和判定。完整历史可查单条明细。 |
| `GET /api/export?kind=delivery` | 已提交客户的双语动作行，限 `sent / accepted / paid` |
| `GET /api/export?kind=ledger` | 已验收的视频，限 `accepted / paid`，含单价与已生成的对账单号 |

除模板外，导出接受相同的六个维度筛选。状态、明细搜索和分页不影响导出。双语表逐行导出，对账表每条视频只出现一次。以 `=`、`+`、`-`、`@` 开头的单元格会加前导单引号，降低电子表格误当公式的风险。

### 可运行的写入示例

先在新目录启动独立空工作区，避免影响默认演示库。

```sh
python3 run.py --empty --data .flow/api-demo --port 8752
```

另开终端执行以下 Python 代码。它用下载的模板建一条记录，再把该视频推进到待指令质检。重复导入同一编号会收到 409。

```python
import json
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8752/api/"

def call(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(base + path, data=data, headers={
        "Content-Type": "application/json", "X-Flow": "1"
    })
    with urlopen(request, timeout=10) as response:
        return json.load(response)

with urlopen(base + "export?kind=template", timeout=10) as response:
    csv_text = response.read().decode("utf-8-sig")
call("import", {"csv": csv_text})
case = call("case?id=MY-0001")["case"]
call("transition", {
    "action": "capture",
    "items": [{"id": case["id"], "rev": case["rev"]}],
    "clip": "TAKE-1"
})
print(call("case?id=MY-0001")["case"]["status"])  # clip
```

### 导入与批量写入

CSV 要求表头严格对应 `id,scene,room,task,variant,batch,vendor,instruction,due,unit_price`。所有字段必填。每次最多 500 条、50 万字符，网页文件选择还限制为 2 MB。编号最多 40 个英文字母、数字、下划线或连字符，首位须是英文字母或数字。项目说明字段 `instruction` 最多 240 个字符，其余普通文本字段最多 60 个。日期须为 `YYYY-MM-DD`，单价按元填写，非负，最多六位整数和两位小数，存储时精确转换成整数分。

`deliver`、`accept`、`settle` 支持一次 1–500 条，其他动作只允许单条。界面批量操作覆盖当前状态和搜索条件下的全部匹配分页。SQLite 写事务内逐条核对编号和修订号，再同时保存当前记录与事件。出现重复、冲突或其他校验失败时，整批回滚。每个成功动作增加一次修订号。并发重复提交同一修订号时，只有一次能写入。

错误响应为带 `error` 的 JSON 对象。400 表示输入无效，403 表示来源或提交头不符合约定，404 表示记录或路由不存在，409 表示状态、版本或编号冲突，413 表示请求长度异常。遇到 409 时，先重新读取记录与事件确认实际进度，再决定是否继续。

## 比较同一批待办的两种产能安排

总览和采集、标注看板的「截止风险推演」可切换累计截止日与节点。先选一个批次，比较两种假设。当前范围速率按所选任务历史估算。全局优先保障假设把整个工作区该节点的历史处理能力集中给当前范围，可能挤占其他批次。上方队列、风险提示和下方原始表格始终使用当前范围速率。

令 `N` 为截止日前累计待办，`W` 为前七个完整自然日首次达成量，`D` 为截止日减今天再加 1 和模拟顺延天数。两种方案共用 `N` 和 `D`，只改变 `W`。

- 预计容量为 `floor(W × max(D, 0) ÷ 7)`，缺口为待办超出容量的部分。
- 当 D 大于零，每天至少完成 `ceil(N ÷ D)` 条。保持原有速率时，每天额外完成 `ceil(缺口 ÷ D)` 条即可覆盖该节点。可用时间耗尽时，不展示日目标。
- 出现缺口且 W 大于零，还需顺延 `ceil(7 × N ÷ W) − D` 天。这里保留已逾期天数。历史吞吐为零且仍有待办时，无法推断顺延多久能赶上。
- 可以在累计 30 天内试算顺延。当前筛选下的表格统一顺延。上方对照使用全队所有任务，独立比较原计划、只延指定批次、全部顺延。按每个新日期重新排序、合并同日需求，再计算累计待办与容量，始终共用一份产能。不会更改原始任务和历史。每个节点和截止日独立估算，缺口不可直接相加。实际调度还受上游供给、人员可调度性和其他客户承诺约束。

例如有 49 条待验收、3 天可用、上周验收 80 条。当前预计能处理 34 条。每天至少完成 17 条，或在原有速度上每天再处理 5 条。若保持速度，还需顺延 2 天。

`GET /api/view` 中的 `plans` 与 `deadlines` 按索引一一对应。每个环节分别给出 `scope` 及 `shared` 的 weekly、capacity、gap、target、extra 和 extension。无法估算的值为 null。[回归测试](../tests/test_capacity.py)覆盖日期取整、零速率、已逾期、筛选和历史不变性。
