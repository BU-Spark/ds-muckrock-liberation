"""Step 2: download every agency's annual report for one fiscal year.

Saves the API's answer page by page into
    fa26/dataset/pipeline_work/raw_api/FY<year>/page_001.json, page_002.json, ...
plus download_log.csv (one line per report: agency, title, status).

Checks while downloading (the run stops if one fails):
- every request succeeds (busy or failing API: wait and retry, see config.py);
- every answer is real JSON:API data, not an error page;
- every report is an annual report for the requested year and names its agency;
- no agency has two reports for the same year.

The download goes into a temporary folder first and only replaces the old
folder when everything worked, so a broken run never leaves half a year behind.
Raw files are not committed to git (see pipeline_work/.gitignore); on GitHub
they are kept as a downloadable "artifact" of the run.

Run on its own:   python fa26/pipeline/step2_download_reports.py --year 2026
"""
import argparse
import csv
import json
import shutil
from collections import Counter

import config
from foia_api import FoiaApi, attr, rel_ids, index_included, annual_report_params


class DownloadError(RuntimeError):
    pass


def raw_dir_for(year):
    return config.RAW_DIR / f"FY{year}"


def download(year, api=None):
    api = api or FoiaApi()
    final_dir = raw_dir_for(year)
    tmp_dir = final_dir.with_name(final_dir.name + ".partial")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    log_rows = []
    agencies = Counter()
    for n, page in enumerate(api.pages("annual_foia_report", annual_report_params(year)), start=1):
        (tmp_dir / f"page_{n:03d}.json").write_text(json.dumps(page), encoding="utf-8")
        idx = index_included([page])
        for node in page["data"]:
            title = attr(node, "title") or ""
            if not str(node.get("type", "")).startswith("annual_foia_report"):
                raise DownloadError(f"Page {n}: not an annual report: {node.get('type')} ({title})")
            node_year = str(attr(node, "field_foia_annual_report_yr") or "")
            if node_year != str(year):
                raise DownloadError(f"Page {n}: report '{title}' is for FY{node_year}, not FY{year}")
            ids = rel_ids(node, "field_agency")
            agency = idx.get(ids[0]) if ids else None
            if agency is None:
                raise DownloadError(f"Page {n}: report '{title}' does not name its agency")
            abbr = attr(agency, "abbreviation")
            agencies[abbr] += 1
            log_rows.append({"page": n, "agency_abbreviation": abbr, "agency": attr(agency, "name"),
                             "report_title": title, "report_id": node["id"], "status": "OK"})
        print(f"  page {n}: {len(page['data'])} reports (total so far {len(log_rows)})")

    doubles = [a for a, c in agencies.items() if c > 1]
    if doubles:
        raise DownloadError(f"These agencies have more than one FY{year} report: {doubles}. "
                            "Check foia.gov before building the year.")
    if not log_rows:
        raise DownloadError(f"No FY{year} annual reports were returned.")

    with open(tmp_dir / "download_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log_rows[0]))
        w.writeheader()
        w.writerows(log_rows)

    if final_dir.exists():
        shutil.rmtree(final_dir)
    tmp_dir.rename(final_dir)
    print(f"Downloaded {len(log_rows)} FY{year} reports into {final_dir}")
    return final_dir


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, required=True)
    args = ap.parse_args()
    download(args.year)


if __name__ == "__main__":
    main()
