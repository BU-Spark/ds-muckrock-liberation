"""Run the yearly update for several years in a row, oldest first (e.g. to rebuild FY2008-2023).

Each year goes through the normal pipeline (check, download, build, check, dashboard check, publish), exactly as
run_pipeline.py does it, with --force (the "enough agencies?" check compares with the year before, and the first
year of a rebuild has none). It stops at the first year that fails, so you can see why.

    python fa26/pipeline/run_years.py --from 2008 --to 2023
    python fa26/pipeline/run_years.py --from 2008 --to 2023 --offline    # reuse raw files already downloaded

Writes  fa26/dataset/pipeline_work/reports/run_years_FY<from>-FY<to>.md   (one line per year)
"""
import argparse
import sys
import time
from types import SimpleNamespace

import config
import run_pipeline


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="first", type=int, required=True)
    ap.add_argument("--to", dest="last", type=int, required=True)
    ap.add_argument("--offline", action="store_true", help="reuse raw files already downloaded")
    args = ap.parse_args()

    lines = []
    ok = True
    for year in range(args.first, args.last + 1):
        start = time.time()
        info = {}
        try:
            code = run_pipeline.run(SimpleNamespace(year=year, force=True, offline=args.offline, no_publish=False), info)
        except (Exception, SystemExit) as e:
            info.update(result="failed", problem=f"{type(e).__name__}: {e}")
            code = 1
        run_pipeline.write_summary(info)
        minutes = (time.time() - start) / 60
        lines.append(f"| FY{year} | {run_pipeline.RESULT_TEXT[info['result']]} | {info.get('warnings', '')} | "
                     f"{info.get('dashboard', '')} | {minutes:.1f} |")
        print(f"\n>>> FY{year}: {info['result']} ({minutes:.1f} min)\n")
        if code != 0 or info["result"] != "published":
            ok = False
            print(f"Stopped at FY{year}. See {config.WORK_DIR / 'last_run_summary.md'} and the reports.")
            break

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = config.REPORTS_DIR / f"run_years_FY{args.first}-FY{args.last}.md"
    report.write_text(f"# Pipeline runs FY{args.first}-FY{args.last}\n\n"
                      "| Year | Result | Warnings | Dashboard check | Minutes |\n|---|---|---|---|---|\n"
                      + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\n{'All years published.' if ok else 'Stopped early.'} Report: {report}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
