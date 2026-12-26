# Zippto Night Owl

**Arpit Verma · India AI Open · Round 2 · Data Analyst**

[Live Streamlit dashboard](https://zippto-night-owl-8w.adorablehill512.chatgpt.site/streamlit.html) · [Instant dashboard](https://zippto-night-owl-8w.adorablehill512.chatgpt.site/) · [Report](report/Zippto_Report.pdf) · [One-page CFO memo](report/Zippto_CFO_Memo.pdf) · [12 answers with SQL](results/answers.csv)

## Decision

Restore the ₹25 delivery fee. Keep Bengaluru as the paid pilot, test a smaller overnight footprint in Mumbai and pause Hyderabad and Gurugram where night costs can be avoided. Check incremental all-hour contribution and retention using matched service areas assigned to stay open or close overnight.

Across 28 September to 22 November 2026, 29,343 night orders earned ₹14.29 lakh before store costs. The 896 store-nights cost ₹20.61 lakh. All four cities lost money at the observed fee mix.

| Metric | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross AOV | ₹475.08 | ₹575.30 |
| Contribution per order | −₹21.52 | ₹97.17 |
| Refunded GMV / GMV | 2.72% | 1.81% |
| On time at promised speed | 80.31% | 66.58% |
| Within 10 minutes | 28.35% | 66.58% |

The waiver raised orders per assigned user by 14.855% (95% CI 10.09% to 19.83%). Night contribution before fixed costs fell ₹12.48 per assigned user. The order lift declined from 31.90% in weeks 1–2 to 3.67% in weeks 7–8. Both groups had night access. The experiment identifies the effect of the waiver. Measuring the effect of opening overnight requires a separate holdout.

## Local files

Open **Dashboard.html** for an interactive offline dashboard. The supplied ZIP also includes the raw data in `data/`, the exact v1.1 archive in `original_dataset/` and all 316,981 cleaned orders in `cleaned/delivered_orders.csv`. These local datasets and the DuckDB database are excluded from Git by default. A fresh GitHub clone can reproduce the data from the original URL. See [START_HERE.txt](START_HERE.txt) for Windows and GitHub steps.

## Run the dashboard

The Streamlit app reads only the included aggregate extract. Use Python 3.12 from the repository root.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

The public Streamlit version runs the same Python app in the browser using [Stlite](https://github.com/whitphx/stlite). Its first load requires downloading the runtime. The instant HTML dashboard uses the same 405 aggregate selections. City, band, launch week and experiment group filters recalculate repeat within each selection. Choose Stores to inspect a city, or Hours to see placement times.

## Rebuild and verify

```bash
python -m pip install -r requirements-analysis.txt
python build.py
python scripts/verify.py
python scripts/test_streamlit.py
```

The build first uses the files in `data/`, then the bundled archive when needed. If neither is available, it downloads the [original v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) and checks its SHA-256 digest. If offline, place the original archive at `source.zip` or extract it into `data/` first. Existing extracted files are used directly. Ignore raw files and the local DuckDB database in version control. The build regenerates SQL outputs, tests and dashboard data. The PDF files are the reviewed write-up for v1.1.

| Path | Contents |
|---|---|
| [sql/01_model.sql](sql/01_model.sql) | IST conversion, duplicate checks, status filters, refunds and full store-night calendar |
| [sql/02_answers.sql](sql/02_answers.sql) | All twelve answer queries, run against the model |
| [sql/03_economics.sql](sql/03_economics.sql) | City, band and hourly unit economics with an extra refund scenario |
| [sql/04_users.sql](sql/04_users.sql) | One row per assigned user, including non-buyers |
| [sql/05_audit.sql](sql/05_audit.sql) | Thirty data-quality counts, with raw status and city details in results |
| [scripts/experiment.py](scripts/experiment.py) | Balance, customer-level tests, ratio intervals, time contrasts and policy scenarios |
| [scripts/verify.py](scripts/verify.py) | Independent replay of all twelve answers in Pandas |
| [results](results) | Aggregate output tables and diagnostics, including the exact SQL alongside each answer |
| [report](report) | CFO memo and analysis, including AI judgement and validation on page 7 |
| [streamlit_app.py](streamlit_app.py) | Dashboard entry point for Streamlit or Streamlit Community Cloud |

## Conventions and checks

- The 16 weeks span 3 August through 22 November 2026. Launch is midnight IST on 28 September. Night is 00:00 inclusive to 04:00 exclusive. Weeks start on Mondays.
- Convert UTC by source and suffix, use the store city, and verify that duplicate events agree. Remove tests and cancellations. Strip the terminal `-R` on negative refunds, then join once by parent ID. A refund changes net GMV without adding an order.
- Revenue is 22% × (GMV − discount) + fee, following the cost sheet. Contribution deducts rider tariff, ₹7 packaging and the allocated ₹2,300 per enabled store-night. The 16 × 56 calendar includes any empty dates, with zero empty dates observed. Gross AOV and the primary revenue calculation use the original basket. The sensitivity case additionally deducts 22% of refunds.
- In [economics.csv](results/economics.csv), blank grouping keys denote all values. Each row already represents a total at its own grain. Filter to the intended grain before aggregating. Total CM divided by total units gives CM per order.
- Users are the randomisation unit. The two arms are compared on all 42,000 assignments. Reported tests are two-sided and use 95% intervals. Ratios use customer-level delta-method errors, relative lift uses the log scale, and the novelty test contrasts late and early weeks within user. Secondary tests are exploratory. Allocated CM is descriptive. Fixed costs cancel when estimating the fee effect on a fixed network.
- AI drafted the first cleanup, SQL and dashboard code. Exact duplicate matching initially missed 2,569 IDs. Comparing canonical rows and independently replaying the raw file in Pandas caught and corrected that error. The report gives the full reconciliation.

## Offline dashboard

Run `python scripts/instant.py` after changing the dashboard template. Running `python build.py` already regenerates the standalone dashboard. Its charts, filters, exports and local report links work without internet. The Streamlit link in the header opens the public app. To serve Streamlit locally, use the command above.
