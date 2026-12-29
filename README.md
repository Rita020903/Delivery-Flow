# Delivery Flow

**[Try the live demo](https://rita020903.github.io/Delivery-Flow/)** · [中文](README.zh-CN.md) · [Download source](https://github.com/Rita020903/Delivery-Flow/archive/refs/heads/main.zip)

A supplier fixed a mistranslated direction. Is the video ready for payment? Open **DF-0001** in the guide and follow the revision through recheck, client acceptance and reconciliation.

> The demo runs Python and SQLite in your browser using Pyodide. Reloading resets the sample workspace. Run locally to retain task history and use the HTTP API.

Track video collection, bilingual action labels, line-by-line review, client acceptance and supplier reconciliation. Choose **EN** or **中文** to switch languages in place. English opens by default.

[Metric definitions and API reference in Chinese](docs/metrics.md)

## Run locally

Use Python 3.10+ with SQLite and a modern browser. No packages or build step are required. In the folder containing `run.py`, run the following command.

```sh
python3 run.py
```

On Windows, use `py -3 run.py`. Open [http://127.0.0.1:8751](http://127.0.0.1:8751). Stop with Ctrl+C.

The default workspace starts with 288 fictional video tasks. Open **Guide and metrics** to try either example.

- **DF-0001** has a left/right translation error. Apply the sample correction and resubmit. The revised line needs a fresh review. Submit the video for client acceptance before reconciling it.
- **DF-0002** starts before capture. Confirm the clip ID, review the instruction, record the Chinese steps and submit English translations. Try the sample mistranslation to explore rejection and rework.

Video IDs and text storyboards stand in for media. Sample translations are scripted. Rule-based cues support human review. No model, external delivery channel or payment service is connected.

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
