# Data Delivery Desk

**English** · [中文](README.zh-CN.md)

**Should a supplier have to relabel a thermos filed under “Home”?**

The client wants every product assigned to the correct category, “as specific as possible.” The supplier interprets that as a required top level and optional subcategories. Both agree on “Home.” The open question is whether the remaining levels are required for this batch.

| ID | Product | Submitted | Reference path |
| --- | --- | --- | --- |
| P001 | Stainless steel thermos | Home | Home › Drinkware › Thermoses |

All 100 records, dialogue and category paths are fictional. The dashboard runs locally. The clarification agent is a design prototype with a preset question and simulated replies. It does not call a model or contact anyone.

## Try it offline

Download the repository, extract it and open [index.html](index.html) in a browser. Keep `en.js` in this directory and the parent repository’s static assets in place. The page defaults to English. **EN / 中文** switches languages while keeping the current decision, filters, search and page. No account, installation or API key is required.

1. Leave **No reply yet** selected. Search for `P001`, `thermos` or `保温杯`. The first item is pending.
2. Select **Require the full path**. The item now needs rework. Clear the search to see the other affected records.
3. Choose **Accept the correct top level**. P001 passes. The original submission is unchanged.

## Who decides?

The agent drafts a question for the project lead to review.

> For P001, the stainless steel thermos, is “Home” enough for this batch, or do you need the full path “Home › Drinkware › Thermoses”? If there are exceptions, which categories do they cover?

The client sets the rule. If the reply is ambiguous, contradictory or covers only part of the batch, keep the records pending. The dashboard applies a rule only after someone selects it.

Each row below represents a different decision on the **same 100 records**.

| Simulated reply | Pass | Pending | Rework | Next step |
| --- | ---: | ---: | ---: | --- |
| No reply yet | 84 | 16 | 0 | Confirm the required depth with the client |
| Require the full path | 84 | 0 | 16 | Ask the supplier to complete 16 paths and resubmit |
| Accept the correct top level | 100 | 0 | 0 | Continue the remaining quality checks |

A record is affected when the two rules produce different outcomes. A pass covers this category check only. The client still decides final acceptance. The demo makes no claims about turnaround time, rework costs or model accuracy.

## Verify the results

[The Python checker](precheck.py) compares the [sample CSV](data/batch.csv) against supplied reference paths. A correct full path always passes. Only a correct top-level submission depends on the client's decision. Empty submissions, incorrect categories and other partial paths need rework. A well-formed submission without a usable reference path goes to manual review.

Run these commands in this directory with Python 3.9 or later. They use the standard library.

```sh
python3 precheck.py pending
python3 precheck.py leaf
python3 precheck.py top
python3 -m unittest -v
```

The CLI keeps the source labels `符合` (pass), `待确认` (pending) and `需补标` (rework). It counts unique IDs and rejects duplicates, empty batches and invalid headers. To try another local CSV, run `python3 precheck.py leaf --csv example.csv` with the same columns and `>` as the path separator.

[Agent design and evaluation cases](agent.md) are in Chinese. They include a reusable prompt and examples of when the agent should seek clarification.

To regenerate the report after editing the sample data or [template](report/template.html), run `python3 build_report.py`. The [builder](build_report.py) embeds every record in the HTML. Only use fictional records suitable for public sharing. Add English names for new products and categories to [en.js](en.js).

[Back to the portfolio](https://github.com/Rita020903)
