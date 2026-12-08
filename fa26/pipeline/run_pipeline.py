"""Runs the whole yearly update: steps 1 to 5 in order.

    python fa26/pipeline/run_pipeline.py                 # normal run (what GitHub runs on the 1st and 15th)
    python fa26/pipeline/run_pipeline.py --year 2026     # check and build a given year
    python fa26/pipeline/run_pipeline.py --year 2026 --force         # build even if few agencies reported
    python fa26/pipeline/run_pipeline.py --year 2026 --offline       # reuse the raw files already downloaded
    python fa26/pipeline/run_pipeline.py --year 2026 --no-publish    # stop after the checks

What happens:
  1. check   is the next fiscal year on foia.gov for enough agencies?  If not: stop, nothing changes.
  2. download every agency's report for that year (raw files)
  3. build   the three tables for that year in the published format (staging)
  4. check   the new rows; any ERROR stops the run here
     + dashboard check: the dashboard's own prep.py must be able to read the updated master table
  5. publish add the rows to fa26/dataset/component_level/

Every run, whatever happens, writes a short run summary:
  - fa26/dataset/pipeline_work/last_run_summary.md (on your laptop; not committed)
  - the "Summary" box on the run's page on GitHub (Actions tab -> click the run)

Exit code 0 = finished (or nothing new), 1 = stopped by an error.
On GitHub, the results are also written to $GITHUB_OUTPUT so the workflow knows
whether to open a pull request.
"""
import argparse
import datetime as dt
import os
import sys

import config
import dashboard_check
import step1_check_new_year as step1
import step2_download_reports as step2
import step3_build_tables as step3
import step4_validate as step4
import step5_publish as step5

RESULT_TEXT = {
    "not_ready": "Not ready yet: too few agencies have reported. Nothing changed.",
    "errors": "Stopped: the checks found errors. Nothing was published.",
    "dashboard": "Stopped: the dashboard could not read the new data. Nothing was published.",
    "built": "Built and checked, not published (--no-publish).",
    "published": "Published: the new year was added to the component-level files.",
    "failed": "Failed: the run stopped with a problem (see below). Nothing was published.",
}


def github_output(**values):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


def fy(v):
    return f"FY{v}" if isinstance(v, int) else str(v)


def write_summary(info):
    """One short page about this run, for people: where, when, what was checked, what happened."""
    where = "GitHub Actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "laptop"
    lines = [
        f"# FOIA pipeline run: FY{info.get('year', '?')}",
        "",
        "| | |",
        "|---|---|",
        f"| When (UTC) | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} |",
        f"| Where | {where} |",
        f"| Newest year already published | {fy(info.get('latest_published', '?'))} |",
        f"| Year checked | FY{info.get('year', '?')} |",
    ]
    if "reported" in info:
        lines.append(f"| Agencies with a report on foia.gov | {info['reported']} (need {info['needed']}) |")
    if "errors" in info:
        lines.append(f"| Check errors / warnings | {info['errors']} / {info['warnings']} |")
    if "report" in info:
        lines.append(f"| Check report | `{info['report']}` |")
    if "dashboard" in info:
        lines.append(f"| Dashboard check | {info['dashboard']} |")
    lines.append(f"| **Result** | **{RESULT_TEXT[info['result']]}** |")
    if info.get("problem"):
        lines += ["", "Problem:", "", "```", info["problem"], "```"]
    text = "\n".join(lines) + "\n"

    config.WORK_DIR.mkdir(parents=True, exist_ok=True)
    (config.WORK_DIR / "last_run_summary.md").write_text(text, encoding="utf-8")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(text)


def run(args, info):
    latest = step1.latest_published_year()
    if args.year is None and latest is None:
        raise SystemExit("The master table is empty: give the year to build with --year.")
    year = args.year or latest + 1
    info.update(year=year, latest_published=latest if latest else "none (empty table)")
    print(f"=== FOIA component-level update, FY{year} ===")

    if not args.offline:
        print("\n[1/5] Is the year ready?")
        r = step1.check(year=year)
        info.update(reported=r["reported"], needed=r["needed"])
        print(f"  {r['reported']} agencies have an FY{year} report (need {r['needed']}).")
        if not r["ready"] and not args.force:
            print("  Not ready yet. Nothing changed. (Use --force to build anyway.)")
            github_output(new_year="false")
            info["result"] = "not_ready"
            return 0
        print("\n[2/5] Downloading reports")
        step2.download(year)
    else:
        print("\n[1-2/5] Offline: using the raw files already downloaded")

    print("\n[3/5] Building the tables")
    step3.build(year)

    print("\n[4/5] Checking the new rows")
    errors, warnings, report = step4.validate(year)
    try:
        report_path = report.relative_to(config.FA26_DIR.parent).as_posix()  # repo-relative, for the pull request
    except ValueError:
        report_path = report.as_posix()
    info.update(errors=len(errors), warnings=len(warnings), report=report_path)
    if errors:
        print("\nStopped: the checks found errors. Nothing was published. See the report above.")
        github_output(new_year="false", year=year, report=report_path)
        info["result"] = "errors"
        return 1

    print("\n[4/5] Can the dashboard read the updated data?")
    d_errors, d_report = dashboard_check.check(year)
    skipped = not config.DASHBOARD_PREP.exists()
    info["dashboard"] = "skipped (no dashboard folder)" if skipped else ("FAILED" if d_errors else "passed")
    with open(report, "a", encoding="utf-8") as f:  # the check report is the pull request text: add the result
        f.write(f"\n## Dashboard check\n\n{info['dashboard'].capitalize()}. Details: `{d_report.name}`.\n"
                + "".join(f"\n- ERROR: {e}" for e in d_errors) + ("\n" if d_errors else ""))
    if d_errors:
        print("\nStopped: the dashboard could not read the new data. Nothing was published.")
        github_output(new_year="false", year=year, report=report_path)
        info["result"] = "dashboard"
        return 1

    if args.no_publish:
        print("\n--no-publish: stopping before step 5.")
        github_output(new_year="false", year=year, report=report_path)
        info["result"] = "built"
        return 0
    print("\n[5/5] Publishing")
    step5.publish(year)
    github_output(new_year="true", year=year, report=report_path)
    info["result"] = "published"
    print(f"\nDone. FY{year} is in the component-level files. Read the report: {report}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, help="fiscal year to build (default: the year after the newest published one)")
    ap.add_argument("--force", action="store_true", help="build even if step 1 says the year is not ready")
    ap.add_argument("--offline", action="store_true", help="skip steps 1-2 and use raw files already downloaded")
    ap.add_argument("--no-publish", action="store_true", help="stop after step 4")
    args = ap.parse_args()

    info = {}
    try:
        code = run(args, info)
    except (Exception, SystemExit) as e:   # API down, wrong key, missing files, ...
        if isinstance(e, SystemExit) and e.code in (0, None):
            raise
        info.update(result="failed", problem=f"{type(e).__name__}: {e}")
        write_summary(info)
        raise
    write_summary(info)
    return code


if __name__ == "__main__":
    sys.exit(main())
