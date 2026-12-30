# Delivery Flow

**[Live demo](https://rita020903.github.io/Delivery-Flow/?lang=en)** · [60-second tour](https://rita020903.github.io/Delivery-Flow/?lang=en&tour=1) · [中文](README.zh-CN.md) · [Portfolio](https://rita020903.github.io/Rita020903/) · [Download source](https://github.com/Rita020903/Delivery-Flow/archive/refs/heads/main.zip)

**Can the second deadline still hold?** Under Deadline risk, select Client acceptance and try two extra days. Compare moving one batch with moving all dates. In a fixed replay the second shortfall stayed at 32 clips when only the first batch moved. Moving every date reduced it to eight. [Three schedules and 60 simulated weeks](docs/product-evaluation.md)

Trace a video for embodied AI from collection to supplier reconciliation. Select a stage, compare the action storyboard with a flagged translation and follow the corrected clip through client acceptance.

**What did zero missed warnings cost?** I ran Qwen2.5-1.5B-Instruct locally on 48 Chinese prompts about fictional deliveries. It passed **2/12** progress checks, **12/24** risk calls and **6/12** attribution tasks. It missed two projected shortfalls and raised ten false alarms. Given computed demand and capacity, it flagged all 24 cases. The demo triggers warnings with the capacity formula.

[Compare team scopes](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en#R16) · [Replay both misses](https://rita020903.github.io/Delivery-Flow/docs/study.html?lang=en&group=risk&result=missed) · [Study and reproduction](docs/model-evaluation.md)

[![Six pipeline stages for 288 sample videos. The 87-clip annotation queue opens beside the storyboard and mistranslated second action of DF-0001.](docs/screenshots/demo-en.jpg)](https://rita020903.github.io/Delivery-Flow/?lang=en)

**Which clip is stuck, and why?** The pipeline opens on **Annotation**, the largest queue with 87 clips. Select **DF-0001**. Frame 2 puts the paper star on the left, but the caption says `right`. Choose **Open clip** to correct the line, then watch the clip move to the next queue.

**Can the first batch meet its deadline?** Open **First projected shortfall**, select **Client acceptance** and choose **Focus on this batch**. Compare the batch’s recent pace with assigning the entire team to the same backlog. Try the suggested extension and check other stages before making a promise. [Review the capacity tests](tests/test_capacity.py).

> The demo runs Python and SQLite in your browser using Pyodide. Reloading resets the sample workspace. Run locally to retain task history and use the HTTP API.

## Internship work and delivery decisions

**Two suppliers** managed day-to-day work for **about 300 annotators** in total. I independently built the frontend and backend of the collection and annotation dashboards with AI-assisted coding. I compared each stage’s throughput with the time left before delivery, then traced delays from a scene to the individual records holding it up. Scene-level spreadsheet updates gave the team and suppliers a shared record for reconciliation.

An action could appear in the original annotation and disappear from the English translation. I tracked these omissions across batches, followed corrections through review and kept the examples for regression checks. A corrected line helps the current delivery. To assess model improvement, I would rerun the same examples against a fixed human reference.

Sometimes the client and supplier interpreted an acceptance rule differently. I worked on an assistant to clarify those disagreements. A separate [fictional category example](examples/data-delivery-desk/) shows how the answer to one question about category depth changes which records need rework.

## How the design evolved

- **Find the bottleneck.** The [early prototype](examples/prototype/) compared scene backlogs with recent capacity. I split collection and annotation into separate views in the full app. An empty annotation queue can mean collection has stalled. Compare both before moving people between tasks.
- **Keep the original judgment.** A revision clears the current verdict for each changed line and keeps its first verdict. Reviewers can inspect **Activity** and export translation issues for regression checks. [Storage tests](tests/test_store.py) check that earlier versions survive a return.
- **Count the right unit.** The public version exports a CSV for reconciliation. Quality counts action lines, delivery counts distinct videos and reconciliation requires client acceptance. Sending a clip twice never doubles throughput.

## Follow one fictional video

**A supplier fixed one word and accuracy rose to 100%. Is the clip ready for delivery?** Open **DF-0001** in the annotation queue to see which line drops out of the calculation.

Choose **Use sample revision**, check the change to `left` and follow the steps below.

| Step | First review | Current review | What the team can do |
| --- | --- | --- | --- |
| Before editing | 2/3 | 2/3 | Request a correction |
| Submit revision | 2/3 | 2/2 | Recheck the edited line. Its verdict is still pending. |
| Approve all lines | 2/3 | 3/3 | Send one video to the client |
| Send to client, then Accept delivery | 2/3 | 3/3 | Reconcile that video once |

Choose **EN** or **中文** to switch languages in place. English opens by default.

[Metric definitions and API reference in Chinese](docs/metrics.md)

## Run locally

Use Python 3.10+ with SQLite and a modern browser. No packages or build step are required. In the folder containing `run.py`, run the following command.

```sh
python3 run.py
```

On Windows, use `py -3 run.py`. Open [http://127.0.0.1:8751](http://127.0.0.1:8751). Stop with Ctrl+C.

The default workspace starts with 288 fictional video tasks. To start before capture, open **DF-0002** in the **Collection** queue. Confirm the clip ID, review the instruction, record the Chinese steps and submit English translations. Try the sample mistranslation to explore rejection and rework.

Video IDs, illustrated paper-star sequences and written action steps stand in for video files. Sample translations are scripted. Rule-based cues support human review. No model, external delivery channel or payment service is connected.

Under **Quality & rework**, export **Compare revisions** to inspect each disputed step's original text, most recent rejected version, rationale and current verdict. Manually check revised examples before using them in regression tests. This subset cannot estimate batch accuracy.

## Start empty

```sh
python3 run.py --empty --data .flow/my-project --port 8752
```

Open [http://127.0.0.1:8752](http://127.0.0.1:8752). Use **Import tasks** to download the CSV template. Each row creates one planned video. Keep the column order, unique IDs, UTF-8 encoding and ISO dates. Prices are in yuan per video. A batch accepts at most 500 rows. One invalid row cancels the entire import.

The server binds to loopback. Browsers share one unencrypted SQLite workspace without user accounts. Keep it local. The default file is `.flow/flow.sqlite3`. Changes persist across restarts. The `--empty` option suppresses seed generation and never deletes existing data. Keep using it to leave a new workspace empty.

Top filters apply to exports, counts and forecasts. Status and search only narrow the working list and bulk actions, including other pages. Reconcile one supplier per transaction. Quality counts reviewed steps, while payment eligibility counts accepted videos. First delivery and client acceptance are counted separately. Resubmissions do not inflate the first-delivery rate. Forecasts use the seven preceding complete calendar days and count days with no history as zero.

Run `python3 -m unittest discover -v` for isolated tests. HTTP tests require loopback access.

## Earlier examples

- [Early campus signage prototype](examples/prototype/)
- [Data Delivery Desk · clarify category requirements before acceptance](examples/data-delivery-desk/)

[Build and deploy the browser demo](demo/README.md)
