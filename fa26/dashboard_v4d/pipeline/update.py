"""Update the dashboard's data from the foia.gov API.

  1 List every annual report on foia.gov (about 40 requests).
  2 Pick the years to download again:
      - the last fiscal year in the dashboard (where late and corrected reports are most likely),
      - every year whose number of reports on foia.gov is not the number of agencies in the dashboard,
      - the next fiscal year, once the agencies that have filed their report for it received at least 95% of the
        requests received in the last fiscal year shown (each agency weighed by its requests received that year:
        the Department of Homeland Security alone had about 60% in FY2025, the Department of Justice about 9%),
      - and any year given with --years.
  3 Download those years' reports (about 7 minutes a year) and build their rows of the three tables with
    build_component_tables_from_api.py.
  4 Put those rows in data/ in place of the same years' rows; the other years are not touched.
  5 Checks. If one fails, nothing is written and the script exits with 1:
      - a year downloaded again has no fewer agencies than before;
      - no data column empties: among the agencies in both, a column filled in for at least half of the agencies
        (Agency Overall rows), or of their components, in that year before (for a new year, the year before) is
        still filled in for at least half as many. A field foia.gov renames would come through empty. From one
        year to the next over FY2008-FY2025 a column never lost more than a fifth of its share.
  6 pipeline/prep.py rebuilds docs/data/foia.json (its date is the day of the run).
  7 A summary, printed and, on GitHub, shown on the run's page.

Usage: python pipeline/update.py [--years 2024 2025 | --years all] [--api-dir DIR] [--dry-run]
  --api-dir  keep the downloaded reports in DIR (and reuse those already there) instead of a temporary folder
  --dry-run  do everything but write data/ and docs/data/foia.json
"""
import argparse
import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
PAGE_DATA = ROOT / "docs" / "data" / "foia.json"
TABLES = ["component_master_no_03_06_11.csv", "other_reasons_03_11.csv", "exemption_statutes_06.csv"]
MASTER = TABLES[0]
NEW_YEAR_SHARE = 0.95  # of the last year's requests received, by the agencies that have filed the next year (Dec. 1, user)
RECEIVED = "01_Requests__ProcessingStatisticsReceivedQuantity"
ORDER = {"agency_overall": 0, "component": 1, "second_entry": 2, "no_component": 3}
ID = ["Fiscal Year", "Agency", "Row Type", "Component", "Component Name"]

sys.path.insert(0, str(HERE))
import download_api_annual as dl  # noqa: E402

csv.field_size_limit(10**9)
key = lambda r: (r["Fiscal Year"], r["Agency"], ORDER[r["Row Type"]], r["Component"], r["Component Name"])
SORT = {TABLES[0]: key, TABLES[1]: lambda r: key(r) + (r["Data Type No."],), TABLES[2]: key}  # as the build script


def read(path):
    with open(path, newline="", encoding="utf-8") as h:
        r = csv.DictReader(h)
        return r.fieldnames, list(r)


def write(path, header, rows):  # as the build script writes them
    with open(path, "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def run(args):
    p = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"{Path(args[0]).name} failed:\n{p.stdout}\n{p.stderr}")
    return p.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="*", default=[])
    ap.add_argument("--api-dir")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    old = {t: read(DATA / t) for t in TABLES}
    agencies = Counter(r["Fiscal Year"] for r in old[MASTER][1] if r["Row Type"] == "agency_overall")
    last = max(agencies)
    nxt = str(int(last) + 1)
    work = Path(a.api_dir or tempfile.mkdtemp(prefix="foia_api_"))

    # 1-2 the list of reports, and which years to download
    index = dl.fetch_index(str(work))
    on_site = Counter(r["year"] for r in index)
    years = {last} | {y for y in agencies if on_site[y] != agencies[y]}
    asked = set(agencies) if a.years == ["all"] else set(a.years)
    if asked - set(agencies) - {nxt}:
        sys.exit(f"--years: only FY{min(agencies)}-FY{nxt} can be downloaded")
    years |= asked
    # the next year: the share of the last year's requests received by the agencies that have filed it. Matched by
    # foia.gov's abbreviation, the one in the table (FY2024 and FY2025: the same 122 and 118 agencies on both sides)
    weight = {r["Agency Abbreviation"]: (_count(r[RECEIVED]), r["Agency"])
              for r in old[MASTER][1] if r["Fiscal Year"] == last and r["Row Type"] == "agency_overall"}
    filed_next = {r["abbr"] for r in index if r["year"] == nxt}
    whole = sum(w for w, _ in weight.values())
    share = sum(w for a, (w, _) in weight.items() if a in filed_next) / whole if whole else 0.0
    waiting_for = sorted(((w, name) for a, (w, name) in weight.items() if a not in filed_next and w >= 0.001 * whole), reverse=True)[:3]
    next_ready = bool(filed_next) and share >= NEW_YEAR_SHARE
    if next_ready:
        years.add(nxt)
    later = sorted(y for y in on_site if y.isdigit() and int(y) > int(nxt))

    # 3 download and build those years only
    dl.download(str(HERE / "report_data_map.json"), str(work), index, sorted(years))
    stage, built = Path(tempfile.mkdtemp(prefix="foia_stage_")), Path(tempfile.mkdtemp(prefix="foia_built_"))
    shutil.copy(work / "_index.json", stage)
    for y in years:
        if (work / y).is_dir():
            os.symlink((work / y).resolve(), stage / y)
    agency_table = glob.glob(str(DATA / "FOIA_agency_FY*.csv"))
    assert len(agency_table) == 1, agency_table
    log = run([HERE / "build_component_tables_from_api.py", stage, HERE / "field_map.csv", HERE / "report_data_map.json",
               agency_table[0], DATA / MASTER, DATA / "data_type_map.csv", built])
    new = {t: read(built / t) for t in TABLES}

    # 4 the new rows in place of those years' rows
    merged = {}
    for t in TABLES:
        assert new[t][0] == old[t][0], f"{t}: the columns are not the same as in data/"
        assert {r["Fiscal Year"] for r in new[t][1]} <= years, t
        rows = [r for r in old[t][1] if r["Fiscal Year"] not in years] + new[t][1]
        merged[t] = sorted(rows, key=SORT[t])

    # 5 checks, and what changed
    by_year = lambda rows: _group(rows, "Fiscal Year")
    o_rows, n_rows = by_year(old[MASTER][1]), by_year(new[MASTER][1])
    data_cols = [c for c in old[MASTER][0] if c[:2].isdigit() and c[2] == "_"]
    problems, lines = [], []
    for y in sorted(years):
        o, n = o_rows.get(y, []), n_rows.get(y, [])
        o_ag = {r["Agency"] for r in o if r["Row Type"] == "agency_overall"}
        n_ag = {r["Agency"] for r in n if r["Row Type"] == "agency_overall"}
        if y in agencies and len(n_ag) < len(o_ag):
            problems.append(f"FY{y}: {len(n_ag)} agencies, {len(o_ag)} before (not on foia.gov now: {', '.join(sorted(o_ag - n_ag))})")
        before = o if y in agencies else o_rows.get(str(int(y) - 1), [])
        both = {r["Agency"] for r in before} & n_ag  # like with like: a new year may have only some agencies yet
        for rt, who in (("agency_overall", "agencies"), ("component", "components")):
            ref = [r for r in before if r["Row Type"] == rt and r["Agency"] in both]
            cur = [r for r in n if r["Row Type"] == rt and r["Agency"] in both]
            for c in data_cols if ref and cur else []:
                was, now = _filled(ref, c), _filled(cur, c)
                if was >= 0.5 and now < was / 2:
                    problems.append(f"FY{y}: {c} is filled in for {now:.0%} of the {who}, {was:.0%} before")
        lines.append(_year_line(y, y in agencies, o, n, o_ag, n_ag, on_site[y], data_cols))
    for t in TABLES[1:]:
        for y in sorted(years):
            o = sorted(tuple(r.values()) for r in old[t][1] if r["Fiscal Year"] == y)
            n = sorted(tuple(r.values()) for r in new[t][1] if r["Fiscal Year"] == y)
            if o != n and y in agencies:
                lines.append(f"- FY{y} {t}: {len(o)} rows before, {len(n)} now (some changed)")

    # 6 the page's data file, from the merged tables
    tmp = Path(tempfile.mkdtemp(prefix="foia_out_"))
    for t in TABLES:
        write(tmp / t, old[t][0], merged[t])
    run([HERE / "prep.py", "--components", tmp / MASTER, "--types", DATA / "data_type_map.csv",
         "--mapping", HERE / "column_mapping.csv", "--out", tmp])
    figures_changed = _without_date(tmp / "foia.json") != _without_date(PAGE_DATA)

    # 7 summary
    head = [f"## foia.gov check ({'dry run, nothing written' if a.dry_run else 'data/ and docs/data/foia.json updated'})", "",
            f"Downloaded again: FY{', FY'.join(sorted(years))}. Last year in the dashboard before: FY{last}.", ""]
    filed = (f"FY{nxt}: {on_site[nxt]} agencies have filed; in FY{last} they received {share:.1%} of all requests "
             f"(FY{nxt} is added at {NEW_YEAR_SHARE:.0%})")
    if next_ready:
        head.append(f"{filed}, so FY{nxt} is added. The others are added as they file.")
    else:
        head.append(f"{filed}. Waiting for more before adding FY{nxt}"
                    + (f"; the largest not filed yet: {', '.join(f'{n} ({w / whole:.1%})' for w, n in waiting_for)}." if waiting_for and whole else "."))
    if later:
        head.append(f"Reports for a later year are on foia.gov too (FY{', FY'.join(later)}): the next run adds the next year.")
    kept = a.dry_run or problems
    head += ["", "Per year downloaded:", *lines, "",
             ("Figures on the page would change." if kept else "Figures on the page changed.") if figures_changed
             else "No figure on the page changed."]
    names = sorted({x[len("note: "):] for x in log.splitlines() if x.startswith("note: ")})
    if names:
        head += ["", "Agency names:", *[f"- {x}" for x in names]]
    if problems:
        head += ["", "**Checks failed, nothing written:**", *[f"- {p}" for p in problems]]
    text = "\n".join(head)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(text + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        what = (f"FY{nxt} added" if next_ready else "") or ("figures changed" if figures_changed else "no figure changed")
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"message=Data from foia.gov: {what} (FY{', FY'.join(sorted(years))} downloaded again)\n")
    if problems:
        sys.exit(1)
    if not a.dry_run:
        for t in TABLES:
            shutil.copy(tmp / t, DATA / t)
        shutil.copy(tmp / "foia.json", PAGE_DATA)


def _group(rows, col):
    out = defaultdict(list)
    for r in rows:
        out[r[col]].append(r)
    return out


def _count(s):  # a count as the table has it ("1019496"; blank or not a number: 0)
    try:
        return float(s.replace(",", "").strip())
    except ValueError:
        return 0.0


def _filled(rows, c):
    return sum(1 for r in rows if r[c].strip()) / len(rows)


def _without_date(path):
    d = json.loads(Path(path).read_text())
    d.pop("built", None)
    return d


def _year_line(y, existed, o, n, o_ag, n_ag, filed, data_cols):
    if not existed:
        return f"- FY{y} (new): {len(n_ag)} agencies, {len(n)} rows"
    ok = {tuple(r[c] for c in ID): r for r in o}
    nk = {tuple(r[c] for c in ID): r for r in n}
    cells = sum(1 for k in ok.keys() & nk.keys() for c in data_cols if ok[k][c] != nk[k][c])
    s = f"- FY{y}: {filed} reports on foia.gov; {len(o_ag)} agencies before, {len(n_ag)} now"
    s += f"; rows {len(ok.keys() - nk.keys())} gone, {len(nk.keys() - ok.keys())} new; {cells} cells changed"
    if n_ag - o_ag:
        s += f" (added: {', '.join(sorted(n_ag - o_ag))})"
    return s


if __name__ == "__main__":
    main()
