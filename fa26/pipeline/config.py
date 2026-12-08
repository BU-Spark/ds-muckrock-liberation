"""Settings shared by every pipeline script.

Change things here, not inside the scripts: folder paths, file names,
how many agencies must have reported before a new year counts as ready,
and how patient the downloader is with the foia.gov API.
"""
from pathlib import Path

# ---------------------------------------------------------------- folders
PIPELINE_DIR = Path(__file__).resolve().parent          # fa26/pipeline
FA26_DIR = PIPELINE_DIR.parent                          # fa26
DATASET_DIR = FA26_DIR / "dataset"
COMPONENT_DIR = DATASET_DIR / "component_level"         # the files the dashboard reads
QUARTERLY_DIR = DATASET_DIR / "quarterly"               # quarterly data (idle by default; see quarterly_download.py)
WORK_DIR = DATASET_DIR / "pipeline_work"                # the pipeline's own working area
RAW_DIR = WORK_DIR / "raw_api"                          # raw API pages, one folder per year
STAGING_DIR = WORK_DIR / "staging"                      # a new year is built and checked here
REPORTS_DIR = WORK_DIR / "reports"                      # check reports, readable by people
SCRIPTS_DIR = FA26_DIR / "scripts"                      # holds clean_text_03_06_11.py
DATA_TYPE_MAP = DATASET_DIR / "data_type_map.csv"       # the 32 data types (the dashboard reads it too)

# ---------------------------------------------------------------- the dashboard (read only, never changed)
# The dashboard builds its data file docs/data/foia.json from the component master with its own
# pipeline/prep.py. The pipeline runs that script on the new data, in a temporary folder, to make
# sure the dashboard can read it. If the folder is not there, the dashboard check is skipped.
DASHBOARD_DIR = FA26_DIR / "foia_dashboard"
DASHBOARD_PREP = DASHBOARD_DIR / "pipeline" / "prep.py"
DASHBOARD_JSON = DASHBOARD_DIR / "docs" / "data" / "foia.json"

# ---------------------------------------------------------------- the three published tables
MASTER_FILE = "component_master_no_03_06_11.csv"
REASONS_FILE = "other_reasons_03_11.csv"
STATUTES_FILE = "exemption_statutes_06.csv"
TABLE_FILES = [MASTER_FILE, REASONS_FILE, STATUTES_FILE]

# The published CSVs use Windows line endings. Writing them the same way keeps
# every old row byte-for-byte identical when a new year is added.
CSV_LINE_END = "\r\n"

# ---------------------------------------------------------------- pipeline settings files
FIELD_MAP_FILE = PIPELINE_DIR / "field_map.csv"         # API field -> column name
MANUAL_FLAGS_FILE = PIPELINE_DIR / "manual_flags.csv"   # Exclude From Component Sum flags set by people
AGENCY_NAMES_FILE = PIPELINE_DIR / "agency_names.csv"   # how each agency's name is spelled in the data

# ---------------------------------------------------------------- columns
ID_COLUMNS = [
    "Fiscal Year", "Agency", "Agency Abbreviation", "Component", "Component Name",
    "Row Type", "Exclude From Component Sum", "Exclude Reason",
]
ROW_TYPE_ORDER = {"agency_overall": 0, "component": 1, "second_entry": 2, "no_component": 3}
DATA_TYPE_NAMES_03_11 = {
    "03": 'Requests - Dis. - "Other" Reasons',
    "11": 'Appeals - Dis. - "Other" Reasons',
}

# ---------------------------------------------------------------- when is a new year "ready"?
# Agencies post their annual reports on different days. A new fiscal year is
# only built once at least this share of last year's agencies have a report
# on foia.gov (FY2025 had 118 agencies, so 0.93 means 110 or more).
READY_SHARE_OF_LAST_YEAR = 0.93

# ---------------------------------------------------------------- foia.gov API
API_BASE = "https://api.foia.gov/api"
API_KEY_ENV_NAME = "FOIA_API_KEY"   # the name of the secret, never the key itself
PAGE_LIMIT_FULL_REPORTS = 5         # full reports are large; foia.gov's own site asks for 5 at a time
PAGE_LIMIT_LIGHT = 50               # Drupal's maximum page size, used for short lists
REQUEST_TIMEOUT_SECONDS = 180
MAX_RETRIES = 5                     # tries per request before the run stops
PAUSE_BETWEEN_REQUESTS_SECONDS = 1  # be polite to the API
