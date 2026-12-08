# pipeline_work: the pipeline's working area

This folder is where the yearly pipeline (`fa26/pipeline/`) keeps its downloads, its work in progress and its reports. **The dashboard does not read anything here.** The dashboard (`fa26/dashboard_v4d`) reads only `../component_level/` and `../data_type_map.csv`, and only step 5 of the pipeline writes to `component_level/`.

How the pipeline works, how to run it and how to check it: see [`fa26/pipeline/README.md`](../../pipeline/README.md).

## What is in here

```
pipeline_work/
├── README.md                          this file
├── .gitignore                         keeps the large, re-creatable folders out of git
├── last_run_summary.md                summary of the latest run on this computer      (not in git)
├── raw_api/                           what the foia.gov API sent                       (not in git)
│   ├── FY2026/
│   │   ├── page_001.json …            one file per API page (5 agency reports each)
│   │   └── download_log.csv           one line per report: page, agency, title, status
│   ├── FY2026.partial/                only while a download is running; replaced at the end
│   └── quarterly/FY2026_Q4/ …         quarterly downloads (only if the quarterly script is run)
├── staging/                           a year built but not yet published               (not in git)
│   ├── FY2026/
│   │   ├── component_master_no_03_06_11.csv
│   │   ├── other_reasons_03_11.csv
│   │   ├── exemption_statutes_06.csv
│   │   └── build_notes.json           per agency: one organization or with offices; new names
│   ├── self_test_FY2025/              the same files, rebuilt by self_test.py
│   └── dashboard_test_FY2025/         the same files, rebuilt by dashboard_test.py
└── reports/                           what the checks found                            (in git)
    ├── FY2026_check_report.md
    ├── FY2026_component_sum_differences.csv
    ├── FY2026_dashboard_check.md          can the dashboard read the new data?
    ├── dashboard_test_FY2025.md           pipeline -> dashboard data = live dashboard data?
    ├── self_test_FY2025.md
    └── self_test_FY2025_differences.csv
```

## The reports

| File | Made by | What it tells you |
|---|---|---|
| `last_run_summary.md` | `run_pipeline.py`, every run | When and where it ran, which year it checked, how many agencies have reported (and how many are needed), and the result: not ready / stopped by errors / built / published / failed. On GitHub the same text is shown in the **Summary** box of the run. |
| `raw_api/FY<year>/download_log.csv` | step 2 | Which agency reports were downloaded. Every line should say `OK`. |
| `reports/FY<year>_check_report.md` | step 4 | **Result** (passed or FAILED), a **Summary** line (agencies, agencies with components, component rows, agencies added or removed), the **Errors** (these stop publishing) and the **Warnings** (source problems to review). It is also the description of the yearly pull request. |
| `reports/FY<year>_component_sum_differences.csv` | step 4 | Every agency and column where the components do not add up to the Agency Overall row, or where the total is blank, with both numbers. |
| `staging/FY<year>/build_notes.json` | step 3 | How each agency was read: one organization (Agency Overall row only) or with offices, and the number of offices. |
| `reports/FY<year>_dashboard_check.md` | `dashboard_check.py` (step 4b) | Whether the dashboard's own `prep.py` could read the master table with the new year. It lists the years the dashboard will cover and the new year's agency and component rows. If it failed, the error. |
| `reports/dashboard_test_FY<year>.md` | `dashboard_test.py` | **IDENTICAL** if the dashboard data built from the pipeline equals the live dashboard data (`dashboard_v4d/docs/data/foia.json`); otherwise what differs. |
| `reports/self_test_FY<year>.md` | `self_test.py` | **IDENTICAL** if the pipeline rebuilt a published year exactly; otherwise the number of different rows and cells per table. |
| `reports/self_test_FY<year>_differences.csv` | `self_test.py` | Each difference: table, kind, row, column, published value, rebuilt value. |

## In git or not

| Part | In git? | Why |
|---|---|---|
| `reports/` | yes | A small, permanent record of each update's checks. The yearly pull request adds that year's reports. |
| `raw_api/`, `staging/` | no | Large and can be made again from the API at any time. On GitHub they are kept for 90 days as the run's **artifact** (Actions → the run → Artifacts → `pipeline-work-…`). |
| `last_run_summary.md` | no | It changes on every run; on GitHub the same text is on the run's page. |

## Can I delete things here?

Yes. Everything in `raw_api/` and `staging/` is re-created by the next run. Deleting them never affects the dashboard data. Delete `reports/` files only if you no longer need the record. Never put the API key or a `.env` file in this folder.
