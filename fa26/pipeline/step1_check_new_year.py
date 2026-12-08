"""Step 1: is there a new fiscal year to add?

1. Reads the newest Fiscal Year already in component_master_no_03_06_11.csv
   (for example 2025).
2. Asks foia.gov how many agencies have an annual report for the next year
   (for example 2026).
3. The new year is "ready" when at least READY_SHARE_OF_LAST_YEAR (config.py)
   of last year's agencies have reported. Until then the pipeline waits for
   the next check (the 1st or the 15th of the month).

Run on its own:   python fa26/pipeline/step1_check_new_year.py
"""
import argparse
import math

import pandas as pd

import config
from foia_api import FoiaApi, attr, rel_ids, index_included, annual_report_params


def published_years():
    master = pd.read_csv(config.COMPONENT_DIR / config.MASTER_FILE, dtype=str,
                         keep_default_na=False, usecols=["Fiscal Year", "Agency Abbreviation", "Row Type"])
    return master


def latest_published_year():
    """The newest year in the master table, or None if the table is empty (only the header)."""
    years = published_years()["Fiscal Year"]
    return int(years.astype(int).max()) if len(years) else None


def agencies_in_published_year(year):
    m = published_years()
    m = m[(m["Fiscal Year"] == str(year)) & (m["Row Type"] == "agency_overall")]
    return sorted(m["Agency Abbreviation"].unique())


def agencies_with_reports(api, year):
    """Abbreviations of the agencies that have an annual report for `year` on foia.gov."""
    pages = list(api.pages("annual_foia_report", annual_report_params(year, light=True)))
    idx = index_included(pages)
    abbrs = []
    for page in pages:
        for node in page["data"]:
            ids = rel_ids(node, "field_agency")
            agency = idx.get(ids[0]) if ids else None
            abbrs.append(attr(agency, "abbreviation") if agency else "(no agency)")
    return sorted(abbrs)


def check(api=None, year=None):
    """Return a dict: year, ready (True/False), reported, needed, last_year_count."""
    last = latest_published_year()
    if year is None and last is None:
        raise SystemExit("The master table is empty: give the year to build with --year.")
    year = year or last + 1
    api = api or FoiaApi()
    reported = agencies_with_reports(api, year)
    last_count = len(agencies_in_published_year(year - 1)) or (len(agencies_in_published_year(last)) if last else 0)
    needed = math.ceil(config.READY_SHARE_OF_LAST_YEAR * last_count)
    return {
        "year": year,
        "latest_published": last,
        "reported": len(reported),
        "reported_agencies": reported,
        "needed": needed,
        "last_year_count": last_count,
        "ready": len(reported) > 0 and len(reported) >= needed,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, help="year to check (default: the year after the newest published year)")
    args = ap.parse_args()
    r = check(year=args.year)
    print(f"Newest year already published: {'FY%s' % r['latest_published'] if r['latest_published'] else 'none (empty table)'}")
    print(f"FY{r['year']}: {r['reported']} agencies have a report on foia.gov "
          f"(need {r['needed']}, = {config.READY_SHARE_OF_LAST_YEAR:.0%} of {r['last_year_count']}).")
    print("Ready to build." if r["ready"] else "Not ready yet; try again at the next check.")


if __name__ == "__main__":
    main()
