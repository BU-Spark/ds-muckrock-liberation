"""Talks to the foia.gov API (api.foia.gov).

- Reads the API key from the FOIA_API_KEY environment variable. On your laptop
  that comes from the .env file in the repo root; on GitHub it comes from the
  repository secret. The key is sent in a request header, so it never appears
  in a URL, a log line or an error message.
- Retries when the API is busy (HTTP 429) or has a server error (HTTP 5xx).
- Follows the API's "next page" links until every page has been read.

The API is foia.gov's Drupal JSON:API. Annual reports are at
/api/annual_foia_report and quarterly reports at /api/quarterly_foia_report.
"""
import os
import time

import requests

import config

# Every part of an annual report that the three tables need. The API only
# sends the parts listed in "include", so this list must name all of them.
# It follows foia.gov's own report_data_map.json (one entry per data type),
# plus the "Other" reasons (03, 11) and the statute-to-component links (06).
ANNUAL_INCLUDES = [
    "field_agency",
    "field_agency_components",
    # 06 Exemption 3 statutes
    "field_statute_iv",
    "field_statute_iv.field_agency_component_inf",
    "field_statute_iv.field_agency_component_inf.field_agency_component",
    # 03 and 11 "Other" reasons
    "field_foia_requests_vb2",
    "field_foia_requests_vb2.field_agency_component",
    "field_foia_requests_vb2.field_foia_req_vb2_info",
    "field_admin_app_vic3",
    "field_admin_app_vic3.field_agency_component",
    "field_admin_app_vic3.field_admin_app_vic3_info",
]
# One section per data type (see field_map.csv, column section_field).
_SECTIONS = [
    "field_foia_requests_va", "field_foia_requests_vb1", "field_foia_requests_vb3",
    "field_admin_app_via", "field_admin_app_vib", "field_admin_app_vic1", "field_admin_app_vic2",
    "field_admin_app_vic4", "field_admin_app_vic5", "field_proc_req_viia", "field_proc_req_viib",
    "field_proc_req_viic1", "field_proc_req_viic2", "field_proc_req_viic3",
    "field_pending_requests_vii_d_", "field_admin_app_viie", "field_req_viiia", "field_req_viiib",
    "field_foia_pers_costs_ix", "field_fees_x", "field_sub_xia", "field_sub_xib", "field_foia_xiia",
    "field_foia_xiib", "field_foia_xiic", "field_foia_xiid1", "field_foia_xiid2",
    "field_foia_xiie1", "field_foia_xiie2",
]
for _s in _SECTIONS:
    ANNUAL_INCLUDES += [_s, f"{_s}.field_agency_component"]


class ApiError(RuntimeError):
    """The API could not be reached or kept failing. The run stops."""


def get_api_key():
    """Return the API key, or stop with a clear message if it is missing."""
    try:
        from dotenv import load_dotenv  # reads .env on your laptop; does nothing if there is none
        load_dotenv()
    except ImportError:
        pass
    key = os.environ.get(config.API_KEY_ENV_NAME, "").strip()
    if not key:
        raise SystemExit(
            f"{config.API_KEY_ENV_NAME} is not set.\n"
            "  On your laptop: put FOIA_API_KEY=... in the .env file in the repo root.\n"
            "  On GitHub: add a repository secret named FOIA_API_KEY."
        )
    return key


class FoiaApi:
    def __init__(self, api_key=None):
        self.session = requests.Session()
        self.session.headers["X-Api-Key"] = api_key or get_api_key()
        self.session.headers["Accept"] = "application/vnd.api+json"

    def get(self, url, params=None):
        """GET one page and return it as a dict. Retries on 429 and 5xx errors."""
        last_problem = ""
        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                resp = self.session.get(url, params=params, timeout=config.REQUEST_TIMEOUT_SECONDS)
            except requests.RequestException as e:
                last_problem = f"connection problem ({type(e).__name__})"
            else:
                if resp.status_code == 200:
                    try:
                        page = resp.json()
                    except ValueError:
                        last_problem = "the answer was not JSON (maybe an error page)"
                    else:
                        if "data" not in page:
                            raise ApiError(f"Unexpected answer from the API (no 'data'): {str(page)[:300]}")
                        time.sleep(config.PAUSE_BETWEEN_REQUESTS_SECONDS)
                        return page
                elif resp.status_code in (429, 500, 502, 503, 504):
                    last_problem = f"HTTP {resp.status_code}"
                elif resp.status_code in (401, 403):
                    raise ApiError(f"HTTP {resp.status_code}: the API key was refused. Check FOIA_API_KEY.")
                else:
                    raise ApiError(f"HTTP {resp.status_code} from the API: {resp.text[:300]}")
            wait = min(60, 5 * 2 ** (attempt - 1))
            print(f"    API: {last_problem}; try {attempt} of {config.MAX_RETRIES}, waiting {wait}s")
            time.sleep(wait)
        raise ApiError(f"The API kept failing ({last_problem}) after {config.MAX_RETRIES} tries.")

    def pages(self, path, params):
        """Yield every page of a list, following the API's 'next' links."""
        url = f"{config.API_BASE}/{path}"
        while url:
            page = self.get(url, params)
            yield page
            nxt = (page.get("links") or {}).get("next")
            url = nxt.get("href") if isinstance(nxt, dict) else nxt
            params = None  # the next link already holds the query


def annual_report_params(year, light=False):
    """Query for all annual reports of one fiscal year.

    light=True asks only for the agency of each report (used to count reports);
    light=False asks for the full report with all its sections.
    """
    params = {"filter[field_foia_annual_report_yr]": str(year)}
    if light:
        params.update({
            "include": "field_agency",
            "fields[annual_foia_report_data]": "title,field_foia_annual_report_yr,field_agency",
            "fields[agency]": "name,abbreviation",
            "page[limit]": str(config.PAGE_LIMIT_LIGHT),
        })
    else:
        params.update({
            "include": ",".join(ANNUAL_INCLUDES),
            "page[limit]": str(config.PAGE_LIMIT_FULL_REPORTS),
        })
    return params


# ---------------------------------------------------------------- helpers for reading JSON:API data
def index_included(pages):
    """Map id -> entity for every entity in the 'included' part of the pages."""
    idx = {}
    for page in pages:
        for ent in page.get("included", []) or []:
            idx[ent["id"]] = ent
    return idx


def rel_ids(entity, field):
    """The ids an entity points to through a relationship field (a list, maybe empty)."""
    rel = (entity.get("relationships") or {}).get(field) or {}
    data = rel.get("data")
    if data is None:
        return []
    if isinstance(data, dict):
        return [data["id"]]
    return [d["id"] for d in data if d]


def attr(entity, field):
    """An attribute value as the API stores it. Long text fields come as {'value': ...}."""
    v = (entity.get("attributes") or {}).get(field)
    if isinstance(v, dict):
        v = v.get("value")
    return v
