"""End-to-end test: does the pipeline give the dashboard exactly the data it shows now?

It acts as if a year that is already published were the new year:
  1. download that year from the API again (or reuse the raw files with --offline),
  2. build it with the pipeline (step 3),
  3. put it into the master table in place of the published rows of that year,
  4. run the dashboard's own prep.py on that table (in a temporary folder),
  5. compare the result with the dashboard's live data file, foia_dashboard/docs/data/foia.json.

"IDENTICAL" means: when the pipeline adds a year, the dashboard shows exactly what it would show if
the data had been made by hand. Nothing in component_level/ or in the dashboard folder is changed.

    python fa26/pipeline/dashboard_test.py --year 2025             # download again, rebuild, compare
    python fa26/pipeline/dashboard_test.py --year 2025 --offline   # reuse raw files already downloaded

Writes  fa26/dataset/pipeline_work/reports/dashboard_test_FY<year>.md
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import config
import dashboard_check
import step2_download_reports as step2
import step3_build_tables as step3
from step3_build_tables import write_csv


def differences(old, new):
    """What differs between two foia.json files (the 'built' date aside), in words."""
    out = []
    for key in sorted(set(old) | set(new)):
        if key == "built" or old.get(key) == new.get(key):
            continue
        a, b = old.get(key), new.get(key)
        if isinstance(a, dict) and isinstance(b, dict):
            for k in sorted(set(a) | set(b)):
                if a.get(k) != b.get(k):
                    x, y = a.get(k), b.get(k)
                    if isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
                        n = sum(p != q for p, q in zip(x, y))
                        out.append(f"{key}.{k}: {n} of {len(x)} values differ")
                    else:
                        out.append(f"{key}.{k}: differs")
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            out.append(f"{key}: {sum(p != q for p, q in zip(a, b))} of {len(a)} entries differ")
        else:
            out.append(f"{key}: differs")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, default=2025)
    ap.add_argument("--offline", action="store_true", help="reuse raw files already downloaded")
    args = ap.parse_args()
    year = args.year
    if not config.DASHBOARD_PREP.exists() or not config.DASHBOARD_JSON.exists():
        sys.exit(f"The dashboard folder was not found ({config.DASHBOARD_DIR}).")

    if not args.offline:
        print(f"Downloading FY{year} again")
        step2.download(year)
    built = config.STAGING_DIR / f"dashboard_test_FY{year}"
    print(f"Rebuilding FY{year} with the pipeline into {built}")
    step3.build(year, out_dir=built)

    print("Running the dashboard's prep.py on the master table with the rebuilt year")
    with tempfile.TemporaryDirectory() as tmp:
        master = Path(tmp) / config.MASTER_FILE
        write_csv(dashboard_check.combined_master(year, built), master)
        done = dashboard_check.run_prep(master, Path(tmp) / "out")
        if done.returncode != 0:
            print(done.stdout, done.stderr)
            sys.exit("FAILED: the dashboard's prep.py could not read the table.")
        new = json.loads((Path(tmp) / "out" / "foia.json").read_text(encoding="utf-8"))
    live = json.loads(config.DASHBOARD_JSON.read_text(encoding="utf-8"))

    diffs = differences(live, new)
    n_agency, n_comp = dashboard_check.dashboard_rows(new, year)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = config.REPORTS_DIR / f"dashboard_test_FY{year}.md"
    report.write_text(
        f"# Dashboard end-to-end test, FY{year}\n\n"
        + ("**IDENTICAL: with FY%d rebuilt by the pipeline, the dashboard data (foia.json) is exactly the live "
           "dashboard data.**\n" % year if not diffs else
           "**DIFFERENCES FOUND** between the dashboard data built from the pipeline and the live dashboard data:\n\n"
           + "\n".join(f"- {d}" for d in diffs) + "\n")
        + f"\n| | |\n|---|---|\n| FY{year} rows on the dashboard | {n_agency} agencies, {n_comp} components |\n"
        + f"| All rows / columns | {len(new['ids']['FY'])} / {len(new['columns'])} |\n"
        + f"| Live data file | `{config.DASHBOARD_JSON.relative_to(config.FA26_DIR.parent)}` (built {live.get('built', '?')}) |\n",
        encoding="utf-8")
    print(f"FY{year} on the dashboard: {n_agency} agencies, {n_comp} components")
    print(("IDENTICAL" if not diffs else "DIFFERENCES FOUND:\n  " + "\n  ".join(diffs)) + f"\nReport: {report}")
    sys.exit(0 if not diffs else 1)


if __name__ == "__main__":
    main()
