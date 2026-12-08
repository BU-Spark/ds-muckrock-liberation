<h1 align="center">
  <br>
  <a href="https://www.bu.edu/spark/" target="_blank"><img src="https://www.bu.edu/spark/files/2023/08/logo.png" alt="BUSpark" width="200"></a>
  <br>
  MuckRock: Federal FOIA Dashboard
  <br>
</h1>

<h4 align="center">How U.S. federal agencies handle Freedom of Information Act requests, FY2008–FY2025</h4>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#project-goals">Project goals</a> •
  <a href="#outputs">Outputs</a> •
  <a href="#repository-structure">Repository structure</a> •
  <a href="#where-to-start">Where to start</a> •
  <a href="#handoff-notes-for-the-next-team">Handoff notes</a> •
  <a href="#previous-semesters">Previous semesters</a>
</p>

**Live dashboard:** https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/

## Overview

The Data Liberation Project, run by MuckRock, is an initiative to **identify, obtain, reformat, clean, document, publish, and disseminate government datasets of public interest**.

This repository holds the work of BU Spark! **DS 701 Tools for Data Science** teams for MuckRock. The current work is from **Fall 2026 (FA26)** and is in the [`fa26/`](fa26/) folder: FOIA annual report data for every federal agency from FY2008 to FY2025, cleaned into documented tables, and an interactive dashboard built on them. Earlier semesters (FA25 Team A and Team B, military base slot machine revenue) are in their own folders, see [Previous semesters](#previous-semesters).

**Client:** MuckRock (Dillon Bergin, Anna Massoglia)  
**FA26 team:** Tianqi Sun, Jerry Joseph, Jingyi Liang, Bekaiym Bekturganova  
**PM:** Tareq Hamad (BU Spark!) · **Technical manager:** Achuthan

---

## Project goals

Every federal agency files a FOIA annual report with the Department of Justice each fiscal year, and foia.gov publishes them. The reports are hard to use as they are: 32 separate tables per year, no office-level (component) detail in the CSV export, and no easy way to follow an agency over time.

The FA26 goals were to:

1. Collect every annual report from FY2008 to FY2025 at the **agency** and **component** (office) level.
2. Clean and document the data so anyone can use it without re-downloading hundreds of files.
3. Build an **interactive dashboard** that answers the client's guiding questions: how many requests come in, how many are granted, which exemptions are used, how long answers take, how big the backlog is, and how this changed by agency.
4. Write a **public guide** that explains how to read the numbers.
5. Leave a way to **add new years** when agencies file them.

## Outputs

| Output | Where |
|---|---|
| Interactive dashboard | Live: https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/ · code: [`fa26/foia_dashboard/`](fa26/foia_dashboard/) |
| Component-level tables (main dataset, 8,139 rows × 252 columns) | [`fa26/dataset/component_level/`](fa26/dataset/component_level/) |
| Agency-level tables (1,923 agency-years) | [`fa26/dataset/agency_level/`](fa26/dataset/agency_level/) |
| Raw foia.gov CSV exports (576 files) | [`fa26/dataset/raw_agency_level/`](fa26/dataset/raw_agency_level/) |
| Dataset documentation | [`fa26/dataset/dataset_documentation.md`](fa26/dataset/dataset_documentation.md) and [`dataset-documentation/DATASETDOC-fa26.md`](dataset-documentation/DATASETDOC-fa26.md) |
| Download and merge scripts | [`fa26/scripts/`](fa26/scripts/) |
| Yearly update pipeline | `fa26/pipeline/` on branch `fa26-Jerry` |
| Component tables build from the foia.gov API | `fa26/dashboard_v4d/pipeline/` on branch `fa26_pipeline_dashboard_test` |
| Public guide draft | `fa26/guide/FOIA-public-guide-draft.pdf` on branch `fa26-Tianqi` |
| EDA and analysis notebooks | team branches (`fa26-Jingyi`, `fa26-bekaiym`); full FY2008–2025 analysis in `fa26/analysis/` on `fa26-bekaiym` |
| Dashboard versions and prototypes | `fa26-Tianqi` (v1–v4), `fa26-bekaiym` (`fa26/prototypes/`) |
| Lessons learned | [`fa26/lessons-learned.md`](fa26/lessons-learned.md) |

A few findings from the data (FY2008 → FY2025): requests tripled from 560,978 to 1,707,434, and the Department of Homeland Security now receives about 60% of them; the share of requests granted in full fell from 41.6% to 9.5%; the backlog reached 339,759 requests in FY2025.

---

## Repository structure

```
ds-muckrock-liberation/
├── README.md                      this file
├── dataset-documentation/         Spark! dataset documentation (template + DATASETDOC-fa26.md)
├── fa26/                          Fall 2026: FOIA annual report data and dashboard
│   ├── README.md                  folder layout, which file to use, how the data was collected
│   ├── lessons-learned.md
│   ├── scripts/                   foia_downloader.py, merge_by_year.py, clean_text_03_06_11.py
│   ├── dataset/
│   │   ├── data_type_map.csv      the 32 data types and their column prefixes
│   │   ├── raw_agency_level/      foia.gov CSV exports, <year>/NN_<data type>.csv
│   │   ├── agency_level/          one row per agency per year
│   │   ├── component_level/       one row per agency office per year (start here)
│   │   └── dataset_documentation.md
│   └── foia_dashboard/            the dashboard: docs/ (site), pipeline/prep.py, tools/
├── fa25-team-a/                   Fall 2025 Team A
├── fa25-team-b/                   Fall 2025 Team B
└── tests/
```

Branches: `fa26-dev` is the team branch. Each FA26 member also has a personal branch (`fa26-Tianqi`, `fa26-Jerry`, `fa26-Jingyi`, `fa26-bekaiym`), plus `fa26_pipeline_dashboard_test` and `fa26_jerry_pipeline` for the pipeline work.

---

## Where to start

1. **Read [`fa26/README.md`](fa26/README.md)**, then [`fa26/dataset/component_level/README.md`](fa26/dataset/component_level/README.md). Together they take about 20 minutes and explain the data types, row types and known issues.
2. **Load the main table** and follow the one rule that matters: never sum `agency_overall` rows together with component rows.

   ```python
   import pandas as pd
   m = pd.read_csv("fa26/dataset/component_level/component_master_no_03_06_11.csv",
                   dtype=str, keep_default_na=False)
   overall = m[m["Row Type"] == "agency_overall"]                       # agency totals
   parts = m[(m["Row Type"] != "agency_overall") &
             (m["Exclude From Component Sum"] != "yes")]               # offices
   ```
3. **Run the dashboard locally:**

   ```bash
   pip install pandas
   python fa26/foia_dashboard/pipeline/prep.py \
     --components fa26/dataset/component_level/component_master_no_03_06_11.csv \
     --out fa26/foia_dashboard/docs/data
   python fa26/foia_dashboard/tools/serve.py 8000 fa26/foia_dashboard/docs
   ```
   Open http://127.0.0.1:8000/ (opening `index.html` directly won't load the data).
4. **To re-download raw data** (only if needed): `pip install pandas playwright && playwright install chromium`, then see [`fa26/scripts/README_foia_downloader.md`](fa26/scripts/README_foia_downloader.md).

---

## Handoff notes for the next team

### What we did and what the repo consists of

- Compared the foia.gov sources (CSV export, yearly zips, XML, quarterly reports, API) and chose the **API** for component-level data and the **yearly zips + CSV exports** for agency totals. The client chose **annual reports only** (quarterly reports carry only requests received, processed and backlog).
- Downloaded all 18 years × 32 data types, merged them into one row per agency per year, and built the component-level tables (master table, Exemption 3 statutes, "Other" reasons). Every cell was checked against the API by separate code.
- Explored each data type (each member took 8 of the 32), built per-agency files for all 128 agencies, and analyzed the guiding questions.
- Built the dashboard through several versions with client feedback at each meeting; the final version (v4d) is in `fa26/foia_dashboard/` and live on GitHub Pages.
- Built and tested a refresh pipeline that adds a new fiscal year from the foia.gov API and only publishes after checks pass.
- Wrote a public guide draft and the dataset documentation.

### Next tasks

1. **Merge the remaining branch work into `fa26-dev`.** The yearly update pipeline (`fa26/pipeline/` on `fa26-Jerry`) and the API build scripts for the component tables (`fa26_pipeline_dashboard_test`) are not on `fa26-dev` yet; `fa26/README.md` notes that the component build script is missing there.
2. **Move the live dashboard to a BU Spark! or MuckRock GitHub account.** It currently runs from a team member's personal account.
3. **Set up the yearly update in this repo** (GitHub Actions + a foia.gov API key as a repository secret) and agree on the rule for adding a new year: wait until DHS has filed, because DHS is about 60% of all requests.
4. **Add FY2026** when agencies file it (usually early in the next calendar year), and refresh FY2025, which was still incomplete when we downloaded it.
5. **Finish and publish the public guide** with the client's feedback, and link it from the dashboard.
6. **Clean names for analysis:** group the 1,588 different spellings of Exemption 3 statutes, and match agency and component names that change across years.
7. Optional, if the client asks: quarterly data (the pipeline has an idle quarterly section), more storylines on the dashboard start page.

### Guidance to start quickly

- **Week 1:** read the three READMEs above, run the dashboard locally, and open the live dashboard next to the data to see how each chart is built (`fa26/foia_dashboard/pipeline/prep.py` turns the component table into `docs/data/foia.json`).
- **Week 1–2:** meet the client with the list of next tasks above and confirm which ones they want first. Ask about hosting (task 2) early.
- **Week 2:** do task 1 first. Once everything is on `fa26-dev`, the pipeline and dashboard can be tested together in one place.
- Use the known-issues lists in the READMEs before reporting a "bug" in the numbers; most odd values are in foia.gov's own data.
- Read [`fa26/lessons-learned.md`](fa26/lessons-learned.md) before planning the semester.

---

## Previous semesters

| Semester | Team | Topic | README |
|---|---|---|---|
| Fall 2025 | Team A | Military base slot machine revenue: PDF table extraction, cleaned datasets, Datasette, EDA | [`fa25-team-a/README.md`](fa25-team-a/README.md) |
| Fall 2025 | Team B | US Military Base Slot Machine Revenue Explorer (PDF extraction, EDA, Datasette) | [`fa25-team-b/README.md`](fa25-team-b/README.md) |
