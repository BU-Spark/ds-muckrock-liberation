# FA26: FOIA annual report data

FOIA annual report data from foia.gov for fiscal years 2008-2025. Every federal agency files one report per year. The report is split into 32 data types (Requests, Exemptions, Appeals, Backlog, ...); `dataset/data_type_map.csv` lists them all.

## Folder layout

```
fa26/
├── scripts/                  code that downloads and builds the data
│   ├── foia_downloader.py        downloads one CSV per data type per year from foia.gov
│   ├── inspect_foia_page.py      helper to fix the downloader if the foia.gov page changes
│   ├── README_foia_downloader.md how to run the downloader
│   ├── merge_by_year.py          builds dataset/agency_level/ from the yearly zips
│   └── clean_text_03_06_11.py    text clean-up used for the component-level text columns
├── pipeline/                 yearly update of dataset/component_level/ from the foia.gov API
│                             (see pipeline/README.md for local runs and scheduling)
├── foia_dashboard/           Tianqi’s dashboard, including the JSON build and local preview
├── guide/                    Jingyi’s public guides and figure assets
└── dataset/
    ├── data_type_map.csv     the 32 data types: number, foia.gov name, file name, column prefix
    ├── raw_agency_level/     raw downloads: <year>/NN_<data type>.csv, agency totals only (no components)
    ├── agency_level/         cleaned: one row per agency per year (start here); api_fills/ holds API rows the zips lack
    ├── component_level/      cleaned: one row per agency office (component) per year
    └── pipeline_work/        the pipeline's raw downloads, build area and check reports
```

## Which file to use

| Question | File |
|---|---|
| Agency totals over time | `dataset/agency_level/FOIA_agency_FY2008-2025.csv` |
| One year only | `dataset/agency_level/FY<year>.csv` |
| Numbers for each office inside an agency | `dataset/component_level/component_master_no_03_06_11.csv` |
| Exemption 3 statutes | `dataset/agency_level/exemption_statutes_FY2008-2025.csv` (agency) or `dataset/component_level/exemption_statutes_06.csv` (component) |
| Free-text "Other" denial reasons | `dataset/component_level/other_reasons_03_11.csv` |

Each data folder has its own README with column definitions and known issues.

## How the data was collected

All data is public and comes from foia.gov in four ways:

1. **Report page, by browser automation** (`scripts/foia_downloader.py` → `dataset/raw_agency_level/`). The script uses Playwright to drive Chromium on foia.gov's "Create an Annual Report" page. For each year and data type it selects all agencies, clicks View Report, waits for the page to finish loading its data from api.foia.gov, then clicks Download CSV.
2. **Yearly bulk zips** (input to `scripts/merge_by_year.py` → `dataset/agency_level/`). These are the "All Agency Data set" CSV zips from https://www.foia.gov/foia-dataset-download.html. They are downloaded by hand and not stored in this repo.
3. **Gap fills.** Thirteen tables in the zips are blank, incomplete or mislabeled. `merge_by_year.py` replaces them with the matching single-table downloads in `dataset/raw_agency_level/` (method 1). Agency-years missing from the zips were taken from the foia.gov API (`dataset/agency_level/api_fills/`).
4. **foia.gov API** (→ `dataset/component_level/`). The component-level tables are built from the API's annual reports (api.foia.gov, the data behind foia.gov's report pages), downloaded October 18-19, 2026. New years are added by `pipeline/` (see pipeline/README.md). The [dashboard build](foia_dashboard/README.md) converts the component master CSV into `foia.json`. See the [public guide](guide/FOIA_Public_Guide.md) and the [data guide for types 17–24](dataset/DATA_GUIDE_17_24.md).

## Setup

```bash
pip install pandas playwright
playwright install chromium
```

## Storyline notebooks and per-agency tools

[Jingyi’s storylines](storyline/) cover personnel costs, staffing and backlog,
and cost and output across agencies. Run the notebooks from `fa26/storyline/`
with the dependencies in [requirements.txt](storyline/requirements.txt). They
use the component CSV snapshot and CPI data bundled in that folder.

[Jingyi’s FOIA.gov downloader](dataset/foia_agency_downloader.py) uses Playwright
to export reports for an agency and its components. From the repository root,
install Playwright and its Chromium browser, then run the script with the
agency name as it appears on FOIA.gov.

```bash
python -m pip install playwright
python -m playwright install chromium
python fa26/dataset/foia_agency_downloader.py \
  --agency "Administrative Conference of the United States" \
  --report annual --headless --output /tmp/foia-agency-download
```

[Bekayim’s standalone exporter](scripts/agency_files_yearly.py) uses FOIA.gov’s
FY2008–FY2025 bulk ZIPs to write one CSV per agency, with metrics as rows and
fiscal years as columns. It uses the [agency list](scripts/agency_presence_2008_2025.csv)
to map names across years. Jerry’s pipeline and Tianqi’s dashboard use their
own inputs.

```bash
python -m pip install pandas requests
python fa26/scripts/agency_files_yearly.py \
  --agencies fa26/scripts/agency_presence_2008_2025.csv \
  --start 65 --end 128 --out /tmp/foia-agency-files --cache /tmp/foia-bulk-zips
```

**Known exporter limitation.** The export keeps the first value when more than
one Exemption 3 row shares the same statute, agency, and fiscal year. This can
undercount uses. For statute analysis, use the row-level
[agency exemption statutes CSV](dataset/agency_level/exemption_statutes_FY2008-2025.csv)
and review the case citation and type of information fields before aggregating.
