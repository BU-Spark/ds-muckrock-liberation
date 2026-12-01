"""Step 4: check a newly built year before it is published.

Reads   fa26/dataset/pipeline_work/staging/FY<year>/  (output of step 3)
Writes  fa26/dataset/pipeline_work/reports/FY<year>_check_report.md
        fa26/dataset/pipeline_work/reports/FY<year>_component_sum_differences.csv

Two kinds of checks:

ERRORS stop the pipeline. Nothing is published.
  - the columns of each table are not exactly the published columns, in order
  - a row has the wrong Fiscal Year, an unknown Row Type or no agency
  - an agency has no Agency Overall row, or more than one
  - two master rows have the same key (Fiscal Year + Agency Abbreviation +
    Component + Component Name + Row Type)
  - in 03/11, an agency has both Agency Overall rows and other rows
  - fewer agencies than step 1 requires, or the main count column is mostly empty

WARNINGS are written to the report for a person to read. They are the kind of
source problems already listed under "Known issues" in component_level/README.md.
  - components that do not add up to the Agency Overall row (counts, dollars, FTE only)
  - a component row that looks like a copy of the agency total (like Commerce FY2025 "DOC")
  - a blank Agency Overall cell while the components have numbers
  - negative numbers, leftover HTML codes in text
  - agencies added or removed compared with the year before, new agency names

Run on its own:   python fa26/pipeline/step4_validate.py --year 2026
"""
import argparse
import json
import math
import re
import sys

import pandas as pd

import config
from step3_build_tables import read_csv, published_columns

sys.path.insert(0, str(config.SCRIPTS_DIR))
from clean_text_03_06_11 import leftover_entities  # noqa: E402

NUMBER = re.compile(r"^-?(\d+(\.\d*)?|\.\d+)$")
KEY = ["Fiscal Year", "Agency Abbreviation", "Component", "Component Name", "Row Type"]
PARTS = ["component", "second_entry", "no_component"]
MAIN_COUNT_COLUMN = "01_Requests__ProcessingStatisticsReceivedQuantity"


def to_number(v):
    v = v.replace(",", "").strip()
    return float(v) if NUMBER.match(v) else None


def addable_columns(columns):
    """Columns that can be added up: counts, dollars and FTE. Not days, dates, medians or percentages."""
    out = []
    for c in columns[len(config.ID_COLUMNS):]:
        field = c.split("__", 1)[1]
        if c[:2] in ("13", "20", "28") or "Days" in field or "Percent" in field:
            continue
        if field.endswith("Quantity") or field.endswith("Amount") or "Quantity[" in field:
            out.append(c)
    return out


def validate(year, staging_dir=None):
    staging_dir = staging_dir or config.STAGING_DIR / f"FY{year}"
    errors, warnings = [], []
    cols = published_columns()
    t = {}
    for f in config.TABLE_FILES:
        path = staging_dir / f
        if not path.exists():
            errors.append(f"{f} was not built.")
            continue
        t[f] = read_csv(path)
        if list(t[f].columns) != cols[f]:
            errors.append(f"{f}: columns differ from the published file "
                          f"(missing {sorted(set(cols[f]) - set(t[f].columns))}, "
                          f"extra {sorted(set(t[f].columns) - set(cols[f]))}, or a different order).")
    if errors:
        return finish(year, errors, warnings, {})
    master, reasons, statutes = t[config.MASTER_FILE], t[config.REASONS_FILE], t[config.STATUTES_FILE]

    # ---------------------------------------------------------------- errors
    for name, df in t.items():
        if (df["Fiscal Year"] != str(year)).any():
            errors.append(f"{name}: some rows are not FY{year}.")
        bad = sorted(set(df["Row Type"]) - set(config.ROW_TYPE_ORDER))
        if bad:
            errors.append(f"{name}: unknown Row Type values {bad}.")
        if ((df["Agency"] == "") | (df["Agency Abbreviation"] == "")).any():
            errors.append(f"{name}: some rows have no agency.")

    ao = master[master["Row Type"] == "agency_overall"]
    counts = ao["Agency Abbreviation"].value_counts()
    if (counts > 1).any():
        errors.append(f"More than one Agency Overall row for: {sorted(counts[counts > 1].index)}")
    no_total = sorted(set(master["Agency Abbreviation"]) - set(ao["Agency Abbreviation"]))
    if no_total:
        errors.append(f"No Agency Overall row for: {no_total}")
    dups = master[master.duplicated(KEY, keep=False)]
    if len(dups):
        errors.append("Duplicate master keys:\n" + dups[KEY].drop_duplicates().to_string(index=False))
    mixed = reasons.groupby("Agency Abbreviation")["Row Type"].agg(lambda s: "agency_overall" in set(s) and len(set(s)) > 1)
    if mixed.any():
        errors.append(f"03/11: Agency Overall rows and other rows for the same agency: {sorted(mixed[mixed].index)}")

    # What to compare the new year with: the year before it; if that is not published, the same year as
    # published now (when a year is rebuilt, e.g. FY2008); if the new year is after a gap, the newest year.
    prev = read_csv(config.COMPONENT_DIR / config.MASTER_FILE)
    totals = prev[prev["Row Type"] == "agency_overall"]
    published = set(totals["Fiscal Year"].astype(int))
    if year - 1 in published:
        compare_year = year - 1
    elif year in published:
        compare_year = year
    elif published and year > max(published):
        compare_year = max(published)
    else:
        compare_year = None
    prev_year = totals[totals["Fiscal Year"] == str(compare_year)]
    needed = math.ceil(config.READY_SHARE_OF_LAST_YEAR * len(prev_year))
    if len(ao) < needed:
        errors.append(f"Only {len(ao)} agencies (need {needed}).")
    filled = (ao[MAIN_COUNT_COLUMN] != "").mean() if len(ao) else 0
    if filled < 0.9:
        errors.append(f"Requests received is blank for {1 - filled:.0%} of agencies; the data looks incomplete.")

    # ---------------------------------------------------------------- warnings
    if prev_year.empty:  # nothing published yet (e.g. the first year of a rebuild): nothing to compare with
        added, removed = [], []
        warnings.append("No earlier year in the published data, so agencies added or removed are not listed.")
    else:
        added = sorted(set(ao["Agency Abbreviation"]) - set(prev_year["Agency Abbreviation"]))
        removed = sorted(set(prev_year["Agency Abbreviation"]) - set(ao["Agency Abbreviation"]))
    if added:
        warnings.append(f"Agencies added since the year before ({len(added)}): {', '.join(added)}")
    if removed:
        warnings.append(f"Agencies not reported this year ({len(removed)}): {', '.join(removed)}")
    notes_file = staging_dir / "build_notes.json"
    if notes_file.exists():
        notes = json.loads(notes_file.read_text(encoding="utf-8"))
        for n in notes.get("new_agency_names", []):
            warnings.append(f"New agency name (not in the published data): {n['abbreviation']} = {n['name']}")

    add_cols = addable_columns(cols[config.MASTER_FILE])
    diffs = []
    for abbr, g in master.groupby("Agency Abbreviation", sort=False):
        parts = g[g["Row Type"].isin(PARTS) & (g["Exclude From Component Sum"] != "yes")]
        if parts.empty:
            continue
        total_row = g[g["Row Type"] == "agency_overall"].iloc[0]
        for c in add_cols:
            vals = [to_number(v) for v in parts[c] if v != ""]
            nums = [v for v in vals if v is not None]
            if not nums:
                continue
            total = to_number(total_row[c]) if total_row[c] != "" else None
            s = sum(nums)
            if total_row[c] == "" and s != 0:
                diffs.append({"Agency Abbreviation": abbr, "Column": c, "Agency Overall": "(blank)",
                              "Components added up": s, "Kind": "blank total"})
            elif total is not None and abs(s - total) > 0.5:
                diffs.append({"Agency Abbreviation": abbr, "Column": c, "Agency Overall": total_row[c],
                              "Components added up": s, "Kind": "does not add up"})
        data_cols = cols[config.MASTER_FILE][len(config.ID_COLUMNS):]
        comp_rows = g[g["Row Type"] == "component"]
        if len(comp_rows) >= 2:
            filled_total = [c for c in data_cols if total_row[c] != ""]
            for _, r in comp_rows.iterrows():
                same = sum(r[c] == total_row[c] for c in filled_total)
                if filled_total and same / len(filled_total) >= 0.95 and r["Exclude From Component Sum"] != "yes":
                    warnings.append(f"{abbr} '{r['Component']}' ({r['Component Name']}) matches the Agency Overall "
                                    f"row in {same} of {len(filled_total)} filled columns: probably a copy of the total. "
                                    "If so, add it to manual_flags.csv and build again.")
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    diff_file = config.REPORTS_DIR / f"FY{year}_component_sum_differences.csv"
    pd.DataFrame(diffs, columns=["Agency Abbreviation", "Column", "Agency Overall", "Components added up", "Kind"]
                 ).to_csv(diff_file, index=False)
    if diffs:
        by_agency = pd.DataFrame(diffs).groupby(["Agency Abbreviation", "Kind"]).size()
        warnings.append("Components vs Agency Overall (full list in " + diff_file.name + "):\n"
                        + "\n".join(f"    {a}: {n} columns ({k})" for (a, k), n in by_agency.items()))

    negatives = [(r["Agency Abbreviation"], r["Component"], c, r[c]) for _, r in master.iterrows()
                 for c in add_cols if r[c].startswith("-")]
    if negatives:
        warnings.append("Negative numbers: " + "; ".join(f"{a} {comp} {c} = {v}" for a, comp, c, v in negatives[:20]))
    for name, df, text_cols in [(config.REASONS_FILE, reasons, ["Reason"]),
                                (config.STATUTES_FILE, statutes, ["Statute", "Type of Information Withheld", "Case Citation"])]:
        left = sum(bool(leftover_entities(v)) for c in text_cols for v in df[c])
        if left:
            warnings.append(f"{name}: {left} text cells still contain HTML codes.")

    with_comp = master[master["Row Type"] == "component"]
    summary = {"Fiscal Year": year, "Data types": 32, "Agencies reporting": len(ao),
               "Agencies with components": with_comp["Agency Abbreviation"].nunique(),
               "Component rows": len(with_comp), "Agencies added vs prior year": len(added),
               "Agencies removed vs prior year": len(removed),
               "Master rows": len(master), "03/11 rows": len(reasons), "06 rows": len(statutes)}
    return finish(year, errors, warnings, summary)


def finish(year, errors, warnings, summary):
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = config.REPORTS_DIR / f"FY{year}_check_report.md"
    lines = [f"# FY{year} data check", ""]
    lines.append("**Result: FAILED, nothing was published.**" if errors else
                 "**Result: passed. The new rows can be published.**")
    if summary:
        lines += ["", "## Summary", "", "| " + " | ".join(summary) + " |",
                  "|" + "---|" * len(summary), "| " + " | ".join(str(v) for v in summary.values()) + " |",
                  "", "The first seven numbers are the new line for the per-year table in "
                  "`dataset_documentation/FOIA_dataset_documentation.md` and `component_level/component_documentation.md`."]
    lines += ["", f"## Errors ({len(errors)})", ""] + ([f"- {e}" for e in errors] or ["None."])
    lines += ["", f"## Warnings ({len(warnings)})", "",
              "Known-issue type problems in foia.gov's data. Read them, and add the important ones to "
              "\"Known issues\" in `component_level/README.md`.", ""] + ([f"- {w}" for w in warnings] or ["None."])
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Check report: {report}")
    print(f"  {len(errors)} errors, {len(warnings)} warnings")
    for e in errors:
        print(f"  ERROR: {e}")
    return errors, warnings, report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, required=True)
    args = ap.parse_args()
    errors, _, _ = validate(args.year)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
