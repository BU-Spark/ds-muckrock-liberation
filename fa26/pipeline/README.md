# FOIA data pipeline (component level)

This pipeline keeps the dashboard data up to date. Once a year it adds the newest fiscal year from the foia.gov API to the three component-level files in `fa26/dataset/component_level/`:

| File | What it holds |
|---|---|
| `component_master_no_03_06_11.csv` | One row per agency office per year; 244 data columns |
| `other_reasons_03_11.csv` | One row per "Other" reason (data types 03 and 11) |
| `exemption_statutes_06.csv` | One row per Exemption 3 statute (data type 06) |

The new year comes out in exactly the same format as FY2008–2025: the same columns, row types and text cleaning. The dashboard needs no changes.

It runs by itself on GitHub Actions. Nobody has to remember to start it. A person only reviews one pull request per year.

**Contents**
1. [What the pipeline does](#1-what-the-pipeline-does)
2. [Where everything is](#2-where-everything-is)
3. [The five steps](#3-the-five-steps)
4. [What it checks](#4-what-it-checks)
5. [Setup (once)](#5-setup-once)
6. [How to check the pipeline is working (on your laptop)](#6-how-to-check-the-pipeline-is-working-on-your-laptop)
7. [How the automatic update works](#7-how-the-automatic-update-works)
8. [How to verify the automatic update is working](#8-how-to-verify-the-automatic-update-is-working)
9. [Reports: what each one tells you](#9-reports-what-each-one-tells-you)
10. [Once a year: reviewing the new year](#10-once-a-year-reviewing-the-new-year)
11. [Quarterly data (stored only)](#11-quarterly-data-stored-only)
12. [Troubleshooting](#12-troubleshooting)
13. [Changing the pipeline](#13-changing-the-pipeline)
14. [Keeping the API key safe](#14-keeping-the-api-key-safe)
15. [Test history](#15-test-history)

---

## 1. What the pipeline does

foia.gov publishes every agency's annual FOIA report. The fiscal year runs October 1 to September 30. Agencies post their reports over the following months, usually early in the next calendar year.

On the 1st of every month, the pipeline asks foia.gov one question: *"Do enough agencies have a report for the next fiscal year yet?"*

- **No.** It stops. Nothing changes. This is what happens most months.
- **Yes.** It downloads every agency's report, builds the new rows, checks them, adds them to the three files, and opens a **pull request**. The new data reaches the `main` branch only after a person reviews and merges that pull request.

```
  every month              only when the new year is ready                        a person
┌──────────┐   ready?   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────┐
│ 1. check │ ─── yes ─▶ │2.download│ ─▶│ 3. build │ ─▶│ 4. check │ ─▶│5. publish│ ─▶│ pull request │ ─▶ merge
└──────────┘            └──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────────┘
      │ no                                                 │ error
      ▼                                                    ▼
 stop, nothing changes                             stop, nothing published
```

## 2. Where everything is

```
ds-muckrock-liberation/                    repo root
├── .env                                   your API key, on your laptop only (never committed)
├── .github/workflows/                     GitHub only runs workflow files from here
│   ├── yearly-update.yml                  monthly: the yearly update
│   └── quarterly-collect.yml              monthly: quarterly data, stored only
└── fa26/
    ├── scripts/clean_text_03_06_11.py     text cleaning, shared with FY2008–2025
    ├── pipeline/                          ← THIS FOLDER: the code
    │   ├── README.md                      this guide
    │   ├── run_pipeline.py                runs steps 1–5 (GitHub runs this)
    │   ├── step1_check_new_year.py        is the next year ready?
    │   ├── step2_download_reports.py      download the reports
    │   ├── step3_build_tables.py          build the three tables
    │   ├── step4_validate.py              check the new rows
    │   ├── step5_publish.py               add them to component_level/
    │   ├── self_test.py                   rebuild a published year and compare
    │   ├── quarterly_download.py          quarterly data (stored only)
    │   ├── foia_api.py                    talks to the foia.gov API
    │   ├── config.py                      all settings
    │   ├── field_map.csv                  API field → column name (244 lines)
    │   ├── manual_flags.csv               "Exclude From Component Sum" flags set by people
    │   ├── requirements.txt               Python packages
    │   └── github_workflows/              master copies of the two workflow files
    └── dataset/
        ├── component_level/               the 3 files the dashboard reads (only step 5 writes here)
        ├── quarterly/                     quarterly data (stored only)
        └── pipeline_work/                 the pipeline's working area (see its README.md)
            ├── raw_api/                   raw downloads (not in git)
            ├── staging/                   new year before publishing (not in git)
            ├── reports/                   check and self-test reports (in git)
            └── last_run_summary.md        summary of the latest run on this computer (not in git)
```

The two `.yml` files in `pipeline/github_workflows/` are the master copies. If you change one, copy it to `.github/workflows/` again.

## 3. The five steps

You can run each step on its own (`python fa26/pipeline/<script> --help`), but normally `run_pipeline.py` runs them in order.

| Step | Script | Reads | Writes | What it does |
|---|---|---|---|---|
| 1 | `step1_check_new_year.py` | `component_level/component_master_no_03_06_11.csv`, foia.gov API | (nothing) | Finds the newest published year (e.g. 2025). It then counts the agencies with a report for the next year (e.g. 2026). The year is **ready** when at least **93%** of last year's agencies have reported. FY2025 had 118 agencies, so FY2026 needs 110. |
| 2 | `step2_download_reports.py` | foia.gov API | `pipeline_work/raw_api/FY<year>/page_*.json`, `download_log.csv` | Downloads every agency's full report, 5 per page, about 25 pages per year. It downloads into a temporary folder and replaces the old one only when everything worked. |
| 3 | `step3_build_tables.py` | raw files, `field_map.csv`, `manual_flags.csv` | `pipeline_work/staging/FY<year>/` (3 CSVs + `build_notes.json`) | Turns each report into rows: an Agency Overall row, plus component / second_entry / no_component rows for agencies with offices. Values are copied as given, with spaces around them removed. The 03/11/06 text is cleaned with `clean_text_03_06_11.py`. |
| 4 | `step4_validate.py` | staging files, published files | `pipeline_work/reports/FY<year>_check_report.md`, `FY<year>_component_sum_differences.csv` | Checks the new rows. **Errors** stop the run. **Warnings** go in the report (see section 4). |
| 5 | `step5_publish.py` | staging files | the 3 files in `component_level/` | Takes out any old rows of that year, adds the new rows, and sorts by year only. It saves the file the same way as before, reads it back, and fails if any other year changed. |

**How a report becomes rows (step 3):**
- `field_map.csv` says which API field fills each of the 244 columns. `component_field` is used for an office row and `overall_field` for the Agency Overall row. It was made from foia.gov's own code (the "Create a report" page and the XML export in usdoj/foia-api).
- **One-organization agency**: at most one office, and no data type with more than one entry, not counting repeated "Other" reasons in 03/11. It gets only the Agency Overall row. Where foia.gov has no total, that one entry's own value is used.
- **Agency with offices**: each office gets a `component` row. A second entry for the same office in one data type gets a `second_entry` row. An entry linked to no office gets a `no_component` row.
- **Agency names** follow the published spelling for the same abbreviation. Double spaces inside names become single.

## 4. What it checks

### While downloading (step 2): the run stops if any of these fail

| Check | Why |
|---|---|
| Every API request succeeds. If the API is busy (HTTP 429) or has a server error (5xx), it waits and retries, up to 5 times. | A temporary problem should not break the run; a lasting one must stop it. |
| A refused key (HTTP 401/403) stops at once with a clear message. | Wrong or missing key. |
| Every answer is real API data, not an error page. | Catches outages and changes to the API. |
| Every report is an annual report for the requested year and names its agency. | Wrong data must never be built. |
| No agency has two reports for the same year. | A person should decide which one is right. |
| At least one report was returned. | Catches an empty answer. |

### After building (step 4): ERRORS, the run stops and nothing is published

| Check | Why |
|---|---|
| Each table has exactly the published columns, in the same order. | If foia.gov adds or renames a field, you find out instead of losing data. |
| Every row has the right Fiscal Year, a known Row Type and an agency. | Basic correctness. |
| Each agency has exactly one Agency Overall row. | Totals must not be missing or doubled. |
| No two master rows share a key (Fiscal Year + Agency Abbreviation + Component + Component Name + Row Type). | No duplicates. |
| In 03/11, no agency has both Agency Overall rows and other rows. | Same rule as FY2008–2025. |
| At least 93% of last year's number of agencies. | Same rule as step 1. |
| "Requests received" is filled for at least 90% of agencies. | Catches an almost empty download. |

### After building (step 4): WARNINGS, written to the report for a person

These are the same kinds of problems as the "Known issues" in `component_level/README.md`. They come from foia.gov's own data and are kept as reported.

| Warning | Example from FY2025 |
|---|---|
| Components do not add up to the Agency Overall row. Only counts, dollars and FTE are checked; medians, days and dates are not. | VA (44 columns), Defense (3), Commerce (2), Agriculture, Labor, EEOC (1 each) |
| Blank Agency Overall cell while the components have numbers | Data type 11 for Justice, VA, EEOC, Labor, Energy, Defense, Agriculture, Commerce |
| A component row matches the Agency Overall row in at least 95% of filled columns, so it is probably a copy of the total | Commerce "DOC" (238 of 239 columns) |
| Negative numbers | HHS ARPA-H, backlog last year −2 |
| HTML codes left in text after cleaning | (none) |
| Agencies added or removed since the year before | added CRCCRRB; not reported ONHIR, OPPR, SSAB, USADF, USIP |
| New agency name that is not in the published data | (none) |

### When publishing (step 5)

After saving, each file is read back. The run fails if any row of any other year changed. Publishing the same year twice gives identical files.

## 5. Setup (once)

1. **API key.** Get a free key at https://www.foia.gov/developer (keys are issued by api.data.gov).
   - **Laptop:** create `.env` in the **repo root** with one line, `FOIA_API_KEY=your-key`. Make sure `.env` is in the root `.gitignore`. Check with `git check-ignore .env`: it should print `.env`.
   - **GitHub** (repo admin): go to Settings → Secrets and variables → Actions → New repository secret. Name it `FOIA_API_KEY` and paste the key.
2. **Packages.** Run `pip install -r fa26/pipeline/requirements.txt` (pandas, requests, python-dotenv).
3. **Workflows.** From the repo root:
   ```bash
   mkdir -p .github/workflows
   cp fa26/pipeline/github_workflows/*.yml .github/workflows/
   ```
4. **GitHub settings** (repo admin):
   - Settings → Actions → General → "Allow GitHub Actions to create and approve pull requests".
   - If `main` is protected so that nobody can push to it directly, the quarterly workflow cannot commit. Either allow it, or change that workflow to open a pull request.
5. **Merge into `main`.** GitHub runs scheduled workflows only from the default branch.

## 6. How to check the pipeline is working (on your laptop)

Run these from the repo root. None of them print your key, and none change the published files.

| # | Command | What you should see | What it proves |
|---|---|---|---|
| 1 | `python -c "import sys; sys.path.insert(0,'fa26/pipeline'); import config; from foia_api import FoiaApi; p=FoiaApi().get(config.API_BASE+'/agency_components', {'page[limit]':'1','fields[agency_component]':'title'}); print('Key works:', p['data'][0]['attributes']['title'])"` | `Key works: ...` | The key is found and accepted |
| 2 | `python fa26/pipeline/step1_check_new_year.py --year 2025` | `FY2025: 118 agencies have a report ... Ready to build.` | The pipeline asks the API the right question (118 = the published count) |
| 3 | `python fa26/pipeline/step1_check_new_year.py` | `FY2026: N agencies ... Not ready yet` (until enough have reported) | The normal monthly check |
| 4 | `python fa26/pipeline/self_test.py --year 2025` | A table with 0 differences and **IDENTICAL** | The whole pipeline makes exactly the published data |
| 5 | `python fa26/pipeline/self_test.py --year 2024` | **IDENTICAL** | Same, for another year |
| 6 | `python fa26/pipeline/run_pipeline.py --year 2026 --no-publish` (once FY2026 is ready) | The check report, and nothing published | A dry run of the real update |

**The self-test is the most important check.** It downloads a published year again, rebuilds it with the pipeline, and compares every cell with the published file. If it says IDENTICAL, the pipeline can be trusted for new years. **Run it again after any change to the pipeline code**, and before trusting a year built after foia.gov changed its site.

After any run, `fa26/dataset/pipeline_work/last_run_summary.md` shows what happened.

## 7. How the automatic update works

GitHub Actions is a free service that runs scripts on a GitHub computer at set times. The file `.github/workflows/yearly-update.yml` tells it what to do:

```yaml
on:
  schedule:
    - cron: "17 9 1 * *"     # minute 17, hour 9 (UTC), day 1, every month
  workflow_dispatch:          # also a "Run workflow" button
```

09:17 UTC is 4:17 am in Boston in winter (5:17 am in summer). GitHub may start a scheduled run a little later when it is busy.

**What happens in each run:**
1. GitHub starts a fresh, empty Linux computer and copies the repo onto it (`actions/checkout`).
2. It installs Python 3.11 and the packages in `requirements.txt`.
3. It runs `python fa26/pipeline/run_pipeline.py`. The key comes from the `FOIA_API_KEY` secret. GitHub hides it in logs as `***`.
4. The pipeline does steps 1–5 (section 3).
5. Whatever happened, the `pipeline_work/` folder is uploaded as a downloadable **artifact** and kept for 90 days. It holds the raw downloads, the reports and the run summary.
6. **Only if a new year was published**, it opens a pull request named `Data update: FY<year> component-level FOIA data` on the branch `data/fy<year>`. The pull request holds:
   - the three changed CSVs, and the reports;
   - the check report, as its description.
7. The computer is deleted. Changes reach `main` only when a person merges the pull request.

**The four ways a run can end:**

| Result | Colour on GitHub | What changed | What to do |
|---|---|---|---|
| Not ready yet (most months) | green ✓ | nothing | nothing |
| Published: pull request opened (once a year) | green ✓ | a new pull request | review it (section 10) |
| Stopped by check errors | red ✗ | nothing | read the check report in the artifact (section 12) |
| Failed (API down, key missing, …) | red ✗ | nothing | read the run summary (section 12); usually just run it again later |

**Starting a run by hand on GitHub:** go to Actions → "Yearly FOIA data update" → **Run workflow**. You can type a year, and tick "force" to build even if few agencies have reported.

## 8. How to verify the automatic update is working

**Right after setup (once):**
1. Go to Actions → "Yearly FOIA data update" → Run workflow (leave the boxes empty).
2. Wait for the run to finish. It should be **green**.
3. Click the run. The **Summary** box at the top should say `Year checked: FY2026` and `Result: Not ready yet` (until FY2026 is ready), with the number of agencies.
4. Optional, for a full test on GitHub: run it with year `2025` and force ticked. It rebuilds FY2025 and opens a pull request. That pull request should show **no changes to the CSVs**, because FY2025 is rebuilt identically; only the report files change. Close that pull request without merging.

**Every month (takes 10 seconds):**
- On the Actions tab, a new "Yearly FOIA data update" run should appear on the 1st, and a "Quarterly FOIA data" run on the 20th.
- **If no run appears for a month**, GitHub has switched off the schedule. It does this after 60 days without any commit to the repo. Re-enable it on the workflow's page with "Enable workflow". The monthly quarterly commit normally prevents this.
- A red run means something needs a look (section 12). GitHub emails failed scheduled runs to the person who added or last changed the schedule (`cron:` line) in the workflow file.

**Once a year:**
- When foia.gov has the new year, a pull request appears. If it is spring and still no pull request has arrived, check the latest run summary: how many agencies have reported, and how many are needed.

**After any change to the pipeline code:**
- Run `self_test.py --year 2025` and `--year 2024` on your laptop. Both must say IDENTICAL before you push.

## 9. Reports: what each one tells you

All reports are in `fa26/dataset/pipeline_work/`. On GitHub, download them from the run's **Artifacts** section.

| Report | Made by | When | What to look at |
|---|---|---|---|
| `last_run_summary.md` (and the Summary box on GitHub) | `run_pipeline.py` | every run | When, where, which year, agencies reported vs needed, and the **result**. If the run failed, the problem. |
| `raw_api/FY<year>/download_log.csv` | step 2 | every download | One line per report: page, agency, report title, status `OK`. Count the lines to see how many agencies came in. |
| `reports/FY<year>_check_report.md` | step 4 | every build | **Result** (passed or FAILED); the **Summary** line (agencies, agencies with components, component rows, added or removed agencies; this is the new line for the per-year tables in the documentation); **Errors**; **Warnings**. |
| `reports/FY<year>_component_sum_differences.csv` | step 4 | every build | Every agency and column where the components do not add up to the Agency Overall row (`does not add up`), or the total is blank (`blank total`), with both numbers. |
| `staging/FY<year>/build_notes.json` | step 3 | every build | For each agency: one organization or with offices, and the number of offices. Also lists new agency names. |
| `reports/self_test_FY<year>.md` | `self_test.py` | when you run it | **IDENTICAL**, or the number of different rows and cells per table. |
| `reports/self_test_FY<year>_differences.csv` | `self_test.py` | when you run it | Each difference: table, kind (`different value`, `only in published`, `only in rebuilt`), the row, the column, both values. Up to 5 examples per column. |

**How to read the check report quickly:**
1. The **Result** line must say *passed*.
2. **Summary**: compare the numbers with last year in `component_level/component_documentation.md`. A big jump in agencies or component rows is worth a look.
3. **Warnings**: each one is either a known kind of source problem (write it in "Known issues") or a sign that something needs fixing (a copy-of-total row: add it to `manual_flags.csv`).

## 10. Once a year: reviewing the new year

When the pull request "Data update: FY<year> …" appears:

1. **Read its description.** That is the check report. The result must be *passed*.
2. **Look at the "Files changed" tab.**
   - Only the three CSVs in `component_level/` and files in `pipeline_work/reports/` should change.
   - In the CSVs, only rows of the new year should be added. GitHub shows them as green lines at the end of each file.
3. **Handle the warnings:**
   - *Copy of the total*: add a line to `manual_flags.csv` (table, year, agency abbreviation, component, component name, reason). Then rebuild on your laptop with `python fa26/pipeline/run_pipeline.py --year <year> --offline` (after downloading once without `--offline`), and push to the pull request's branch.
   - *Components do not add up*, *blank totals*, *negative numbers*: add them to "Known issues" in `component_level/README.md` and `component_documentation.md`.
4. **Update the documentation.** Add the Summary line to the per-year tables in `dataset_documentation/FOIA_dataset_documentation.md` and `component_level/component_documentation.md`. Change "FY2008–2025" to the new range where it appears.
5. **Merge.** The dashboard data now includes the new year.

## 11. Quarterly data (stored only)

`quarterly_download.py` and `.github/workflows/quarterly-collect.yml`:

- It runs on the 20th of every month (10:23 UTC). Each run downloads the last two finished fiscal quarters again (Q1 = Oct–Dec, Q2 = Jan–Mar, Q3 = Apr–Jun, Q4 = Jul–Sep), so late reports are picked up.
- It saves one row per agency office per quarter (requests received, processed, backlogged) in `fa26/dataset/quarterly/quarterly_component_data.csv`. A quarter that is downloaded again replaces its old rows.
- It commits only that file, straight to `main`. **The dashboard does not read it.**
- **Not yet tested against the live API.** Run `python fa26/pipeline/quarterly_download.py` once on your laptop and look at the CSV before relying on it.

## 12. Troubleshooting

| Message | Cause | Fix |
|---|---|---|
| `FOIA_API_KEY is not set` | No `.env` (laptop) or no secret (GitHub) | Laptop: `.env` in the repo root with `FOIA_API_KEY=...`. GitHub: add the repository secret. |
| `HTTP 403 ... the API key was refused` | Wrong key | Copy the key again; on GitHub, update the secret. |
| `The API kept failing (HTTP 5xx / connection problem)` | foia.gov is down or slow | Run again later (GitHub: "Re-run jobs"). |
| `Not ready yet` | Too few agencies have reported | Normal; wait for next month. |
| `ERROR: ... columns differ from the published file` | foia.gov added or renamed a field | Compare the API fields with `field_map.csv`; add or rename the column on purpose, then re-run the self-test. |
| `ERROR: Duplicate master keys` or `More than one Agency Overall row` | An unusual report structure | Look at that agency's report on foia.gov and in `raw_api/`; adjust `step3_build_tables.py`; re-run the self-test. |
| `The API answer is missing a part ... include list` | The API stopped sending a part of the report | Add the part to `ANNUAL_INCLUDES` in `foia_api.py`. |
| `These agencies have more than one FY<year> report` | foia.gov has two reports for one agency | Check foia.gov; usually one is a draft or a correction. Wait, or ask foia.gov. |
| `other years changed while saving` | Should never happen | Do not commit; restore the files with `git restore fa26/dataset/component_level/`. |
| Self-test says DIFFERENCES FOUND | The pipeline no longer matches the published data | Open `self_test_FY<year>_differences.csv`; the column and both values show what to fix. |
| No run on the Actions tab for over a month | The schedule was switched off after 60 days without commits | Actions → the workflow → "Enable workflow". |
| The pull request was not created | Actions may not create pull requests in this repo | Repo admin: Settings → Actions → General → allow it. |

## 13. Changing the pipeline

| To change… | Edit | Then |
|---|---|---|
| When a year counts as ready (93%) | `READY_SHARE_OF_LAST_YEAR` in `config.py` | nothing else |
| How patient the downloader is | `MAX_RETRIES`, `REQUEST_TIMEOUT_SECONDS`, `PAUSE_BETWEEN_REQUESTS_SECONDS` in `config.py` | nothing else |
| The run days and times | the `cron:` lines in `pipeline/github_workflows/*.yml` | copy them to `.github/workflows/` again |
| An "Exclude From Component Sum" flag | `manual_flags.csv` | rebuild the year (`--offline`) |
| Which API field fills a column | `field_map.csv` | **self-test 2025 and 2024** |
| How rows are built | `step3_build_tables.py` | **self-test 2025 and 2024** |
| A check | `step4_validate.py` | run it on a built year: `python fa26/pipeline/step4_validate.py --year 2025` after a self-test |

## 14. Keeping the API key safe

- The key lives in exactly two places: `ds-muckrock-liberation/.env` on your laptop, and the GitHub secret `FOIA_API_KEY`.
- Never put it in any file inside `fa26/`, never commit `.env`, and never paste it into a chat or a terminal command.
- The code reads the key from the environment and sends it only in the `X-Api-Key` request header. It is never in a URL, a log, a report or a CSV.
- When using an AI assistant with access to folders on your computer, connect only `fa26` (or folders inside it), never the repo root or your home folder.
- If the key is exposed, get a new one and replace it in `.env` and in the GitHub secret.

## 15. Test history

| Date | Test | Result |
|---|---|---|
| Nov 2026 | Offline: mock API answer, a local test server imitating the API (paging, retries, key check), and the real FY2008–2025 files | Rows built as expected. Publishing keeps every old byte, and publishing twice gives identical files. On real FY2025 data, step 4 finds exactly the known issues. |
| Nov 2026 | `self_test.py --year 2025` against the live API | First run found 3 problems, all fixed: two data type 10 API field names; repeated 03/11 entries must not make an agency multi-office (FRB, NARA); double spaces in office names. Then **IDENTICAL** (425 / 822 / 1,101 rows). |
| Nov 2026 | `self_test.py --year 2024` against the live API | **IDENTICAL** (432 / 850 / 1,088 rows) |
| Nov 2026 | `step1_check_new_year.py` for FY2025 and FY2026 | FY2025: 118 agencies, the published count. FY2026: 0, not ready yet. |
| — | `self_test.py --year 2012` (an older year) | not run yet |
| — | GitHub Actions run, and the quarterly script, against the live API | not run yet |

Add a line here each time you run a test or the yearly update.
