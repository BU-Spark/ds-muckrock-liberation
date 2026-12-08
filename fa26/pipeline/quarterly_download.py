"""Quarterly data: download and STORE only. The dashboard does not read it.

IDLE BY DEFAULT: nothing runs this script automatically. Run it by hand (below),
or turn on the GitHub workflow: see "HOW TO TURN IT ON" at the top of
fa26/pipeline/github_workflows/quarterly-collect.yml.

foia.gov's quarterly reports give, for each agency office: requests received,
requests processed and backlogged requests in that quarter (fiscal quarters:
Q1 = Oct-Dec, Q2 = Jan-Mar, Q3 = Apr-Jun, Q4 = Jul-Sep).

    python fa26/pipeline/quarterly_download.py                     # the last two finished quarters
    python fa26/pipeline/quarterly_download.py --year 2026 --quarter 4

Writes  fa26/dataset/quarterly/quarterly_component_data.csv  (one row per office per quarter)
        fa26/dataset/pipeline_work/raw_api/quarterly/FY<year>_Q<n>/page_*.json  (raw, not in git)

A quarter that is downloaded again replaces its old rows, so agencies that
report late are picked up by the next monthly run. Values are kept as the API
gives them. NOTE: this script has not yet been run against the live API; run
it once by hand and check the CSV before relying on it.
"""
import argparse
import datetime as dt
import json
import shutil

import pandas as pd

import config
from foia_api import FoiaApi, attr, rel_ids, index_included
from step3_build_tables import as_text, read_csv, write_csv

OUT_FILE = config.QUARTERLY_DIR / "quarterly_component_data.csv"
COLUMNS = ["Fiscal Year", "Quarter", "Agency", "Agency Abbreviation", "Component", "Component Name",
           "Row Type", "Requests Received", "Requests Processed", "Backlogged Requests"]


def last_finished_quarters(today=None, n=2):
    """The n most recent fiscal quarters that have ended, newest first, as (year, quarter)."""
    today = today or dt.date.today()
    year = today.year
    q = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 7: 3, 8: 3, 9: 3, 10: 4, 11: 4, 12: 4}[today.month]
    out = []
    for _ in range(n):
        out.append((year, q))
        q -= 1
        if q == 0:
            year, q = year - 1, 4
    return out


def quarter_number(v):
    digits = [ch for ch in str(v) if ch.isdigit()]
    return int(digits[0]) if digits else None


def download_quarter(api, year, quarter):
    params = {"filter[field_quarterly_year]": str(year),
              "include": "field_agency,field_agency_components,field_quarterly_component_data,"
                         "field_quarterly_component_data.field_agency_component",
              "page[limit]": str(config.PAGE_LIMIT_LIGHT)}
    raw = config.RAW_DIR / "quarterly" / f"FY{year}_Q{quarter}"
    if raw.exists():
        shutil.rmtree(raw)
    raw.mkdir(parents=True)
    rows = []
    for n, page in enumerate(api.pages("quarterly_foia_report", params), start=1):
        (raw / f"page_{n:03d}.json").write_text(json.dumps(page), encoding="utf-8")
        idx = index_included([page])
        for node in page["data"]:
            if quarter_number(attr(node, "field_quarterly_quarter")) != quarter:
                continue
            agency = idx.get((rel_ids(node, "field_agency") or [None])[0])
            if agency is None:
                continue
            base = {"Fiscal Year": str(year), "Quarter": f"Q{quarter}",
                    "Agency": as_text(attr(agency, "name")), "Agency Abbreviation": as_text(attr(agency, "abbreviation"))}
            for pid in rel_ids(node, "field_quarterly_component_data"):
                p = idx.get(pid)
                if p is None:
                    continue
                cids = rel_ids(p, "field_agency_component")
                comp = idx.get(cids[0]) if cids else None
                rows.append({**base,
                             "Component": as_text(attr(comp, "abbreviation")) if comp else "",
                             "Component Name": as_text(attr(comp, "title")) if comp else "",
                             "Row Type": "component" if comp else "no_component",
                             "Requests Received": as_text(attr(p, "field_quarterly_received")),
                             "Requests Processed": as_text(attr(p, "field_quarterly_processed")),
                             "Backlogged Requests": as_text(attr(p, "field_quarterly_backlogged"))})
    return pd.DataFrame(rows, columns=COLUMNS)


def store(new, year, quarter):
    old = read_csv(OUT_FILE) if OUT_FILE.exists() else pd.DataFrame(columns=COLUMNS)
    keep = old[~((old["Fiscal Year"] == str(year)) & (old["Quarter"] == f"Q{quarter}"))]
    combined = pd.concat([keep, new], ignore_index=True)
    combined = combined.sort_values(["Fiscal Year", "Quarter", "Agency", "Component"], kind="stable")
    write_csv(combined, OUT_FILE)
    return len(old) - len(keep)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int)
    ap.add_argument("--quarter", type=int, choices=[1, 2, 3, 4])
    args = ap.parse_args()
    targets = [(args.year, args.quarter)] if args.year and args.quarter else last_finished_quarters()
    api = FoiaApi()
    for year, quarter in targets:
        print(f"FY{year} Q{quarter}: downloading")
        new = download_quarter(api, year, quarter)
        replaced = store(new, year, quarter)
        print(f"  {new['Agency Abbreviation'].nunique()} agencies, {len(new)} rows"
              + (f" (replaced {replaced} older rows)" if replaced else ""))
    print(f"Stored in {OUT_FILE}")


if __name__ == "__main__":
    main()
