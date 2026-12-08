"""Dashboard check: can the dashboard read the data after this update?

The dashboard (fa26/foia_dashboard) builds its one data file, docs/data/foia.json, from
component_master_no_03_06_11.csv with its own script, foia_dashboard/pipeline/prep.py. Its monthly
workflow (refresh-data.yml, on the 2nd) runs that script on the team repository's component table.

This check runs the same prep.py on the master table as it will be after publishing (the published
rows of every other year + the new year from staging). It works in a temporary folder and never
changes anything in the dashboard folder.

ERROR (the pipeline stops, nothing is published) if prep.py fails. prep.py fails when, for example,
  - a data column has no foia.gov label in the dashboard's column_mapping.csv,
  - an agency has two Agency Overall rows in one year,
  - a cell holds text that is not a number and not an N/A spelling.
Otherwise it reports what the dashboard will show for the new year.

Writes  fa26/dataset/pipeline_work/reports/FY<year>_dashboard_check.md

Run on its own (after step 3):   python fa26/pipeline/dashboard_check.py --year 2026
"""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd

import config
from step3_build_tables import read_csv, write_csv


def combined_master(year, staging_dir):
    """The master table as step 5 would publish it: every other year as published + the new year."""
    old = read_csv(config.COMPONENT_DIR / config.MASTER_FILE)
    new = read_csv(Path(staging_dir) / config.MASTER_FILE)
    keep = old[old["Fiscal Year"] != str(year)]
    combined = pd.concat([keep, new], ignore_index=True)
    return combined.iloc[combined["Fiscal Year"].astype(int).argsort(kind="stable")]


def run_prep(master_csv, out_dir):
    """Run the dashboard's own prep.py (unchanged) and return the finished process."""
    return subprocess.run(
        [sys.executable, "-B", str(config.DASHBOARD_PREP), "--components", str(master_csv),
         "--types", str(config.DATA_TYPE_MAP), "--out", str(out_dir)],
        capture_output=True, text=True)


def dashboard_rows(foia, year):
    """How many agency and component rows the dashboard has for `year`."""
    c = Counter(lv for fy, lv in zip(foia["ids"]["FY"], foia["ids"]["level"]) if fy == year)
    return c.get("agency", 0), c.get("component", 0)


def check(year, staging_dir=None):
    """Return (errors, report_path). errors is empty when the dashboard can read the data.

    If the dashboard folder is not in this checkout, the check is skipped (errors empty, report says so).
    """
    staging_dir = Path(staging_dir or config.STAGING_DIR / f"FY{year}")
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = config.REPORTS_DIR / f"FY{year}_dashboard_check.md"
    lines = [f"# FY{year} dashboard check", ""]

    if not config.DASHBOARD_PREP.exists():
        lines.append(f"**Skipped:** the dashboard's `prep.py` was not found at `{config.DASHBOARD_PREP}`.")
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"  dashboard check skipped (no {config.DASHBOARD_PREP.name} found)")
        return [], report

    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        master = Path(tmp) / config.MASTER_FILE
        write_csv(combined_master(year, staging_dir), master)
        done = run_prep(master, Path(tmp) / "out")
        if done.returncode != 0:
            last = (done.stderr.strip().splitlines() or ["(no message)"])[-1]
            errors.append(f"The dashboard's prep.py cannot read the updated master table: {last}")
            lines += ["**Result: FAILED.** The dashboard could not read the data, so nothing was published.", "",
                      "```", (done.stdout + done.stderr).strip()[-3000:], "```"]
        else:
            foia = json.loads((Path(tmp) / "out" / "foia.json").read_text(encoding="utf-8"))
            years = sorted(set(foia["ids"]["FY"]))
            n_agency, n_comp = dashboard_rows(foia, year)
            if n_agency == 0:
                errors.append(f"The dashboard data has no FY{year} agency rows.")
            lines += [
                "**Result: passed. The dashboard can read the data.**" if not errors else "**Result: FAILED.**", "",
                "| | |", "|---|---|",
                f"| Years on the dashboard | FY{years[0]}–FY{years[-1]} ({len(years)} years) |",
                f"| FY{year} rows on the dashboard | {n_agency} agencies, {n_comp} components |",
                f"| All rows / columns | {len(foia['ids']['FY'])} / {len(foia['columns'])} |",
                "", "What the dashboard's prep.py printed:", "", "```", done.stdout.strip(), "```"]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Dashboard check: {report}")
    for e in errors:
        print(f"  ERROR: {e}")
    if not errors:
        print("  the dashboard can read the updated data")
    return errors, report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, required=True)
    args = ap.parse_args()
    errors, _ = check(args.year)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
