"""Step 3: turn one year of raw API reports into the three component-level tables.

Reads   fa26/dataset/pipeline_work/raw_api/FY<year>/page_*.json
Writes  fa26/dataset/pipeline_work/staging/FY<year>/
          component_master_no_03_06_11.csv
          other_reasons_03_11.csv
          exemption_statutes_06.csv
          build_notes.json   (things the check step should look at)

The output has exactly the columns of the published files, in the same order,
so it can be added to them without changing anything else.

How a report becomes rows (see component_level/README.md for the meaning):
- field_map.csv says which API field fills which of the 244 data columns,
  both for an office (component_field) and for the agency total (overall_field).
- Agency Overall row: the agency total fields of the report.
- An agency that reports as one organization (no office named, or one office and no table where
  it sits next to entries linked to no office) gets only the Agency Overall row. Where foia.gov has
  no total, that one entry's own value is used (added up if it has two entries in a table).
- Otherwise each office gets a "component" row (also an office that appears only
  in the 06 statutes: an empty row), a second entry for the same office in a data
  type gets a "second_entry" row, and an entry linked to no office gets a
  "no_component" row. In 06, an office listed twice under one statute stays "component".
- These are the rules of the October build (build_component_tables_from_api.py, in the earlier dashboard_v4d folder).
- Values are copied as the API gives them; only spaces around them are removed.
  The text columns of 03/11 and 06 are cleaned with scripts/clean_text_03_06_11.py.
- Exclude From Component Sum flags come from manual_flags.csv (set by people).

Run on its own:   python fa26/pipeline/step3_build_tables.py --year 2026
"""
import argparse
import json
import sys
from collections import Counter, defaultdict

import pandas as pd

import config
from foia_api import attr, rel_ids, index_included

sys.path.insert(0, str(config.SCRIPTS_DIR))
from clean_text_03_06_11 import clean_text  # noqa: E402  (the same cleaning used for FY2008-2025)

REASON_SECTIONS = [  # (data type no., section field, field holding the list of reasons)
    ("03", "field_foia_requests_vb2", "field_foia_req_vb2_info"),
    ("11", "field_admin_app_vic3", "field_admin_app_vic3_info"),
]


class BuildError(RuntimeError):
    pass


def as_text(v):
    """A value as text, as the API gave it: spaces around it removed, runs of spaces made single.

    (The same reading as the October build: build_component_tables_from_api.py / foia_fields.val.)
    """
    if v is None:
        return ""
    return " ".join(str(v).split())


as_name = as_text  # agency and office names are read the same way


def summable(col):
    """Can the column be added up? Counts, dollars and staff yes; days, dates, medians, percents no.
    (The same rule as the dashboard's foia_fields.summable.)"""
    f = col.split("[")[0]
    if f.endswith("Date") or f.endswith("Text"):
        return False
    if f.endswith("DaysValue") or f.endswith("PendingDaysQuantity") or f.endswith("Percent"):
        return False
    if f.endswith("Amount") or "FullTime" in f:
        return True
    return f.endswith("Quantity")


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def fmt(x):
    return str(int(x)) if float(x).is_integer() else f"{x:.4f}".rstrip("0").rstrip(".")


def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def write_csv(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator=config.CSV_LINE_END, encoding="utf-8")


def published_columns():
    return {f: list(pd.read_csv(config.COMPONENT_DIR / f, nrows=0).columns) for f in config.TABLE_FILES}


def load_field_map():
    fmap = read_csv(config.FIELD_MAP_FILE)
    by_section = defaultdict(list)
    for r in fmap.itertuples(index=False):
        by_section[r.section_field].append((r.component_field, r.overall_field, r.column))
    return by_section


def agency_name_lookup():
    """How each agency's name is spelled in the data, by abbreviation.

    1. agency_names.csv: the spelling used in FY2008-2025 (one name per abbreviation in all 18 years).
       It also works when the tables start empty, e.g. when every year is rebuilt for a test.
    2. the published data (newest spelling), for agencies not in that list.
    An agency in neither keeps foia.gov's spelling, and step 4 warns about it.
    """
    m = read_csv(config.COMPONENT_DIR / config.MASTER_FILE)[["Fiscal Year", "Agency", "Agency Abbreviation"]]
    m = m.assign(fy=m["Fiscal Year"].astype(int)).sort_values("fy", kind="stable")
    names = dict(zip(m["Agency Abbreviation"], m["Agency"]))
    if config.AGENCY_NAMES_FILE.exists():
        fixed = read_csv(config.AGENCY_NAMES_FILE)
        names.update(zip(fixed["Agency Abbreviation"], fixed["Agency"]))
    return names


def load_manual_flags():
    if not config.MANUAL_FLAGS_FILE.exists():
        return []
    return read_csv(config.MANUAL_FLAGS_FILE).to_dict("records")


def load_pages(raw_dir):
    files = sorted(raw_dir.glob("page_*.json"))
    if not files:
        raise BuildError(f"No downloaded pages in {raw_dir}. Run step 2 first.")
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def build_report(node, idx, fmap, names, year, notes):
    """All rows of one agency's report: (master_rows, reason_rows, statute_rows).

    The rules are those of the October build (build_component_tables_from_api.py), which made FY2008-2025.
    """
    def get(entity_id, what):
        ent = idx.get(entity_id)
        if ent is None:
            raise BuildError(f"The API answer is missing a part ({what}, id {entity_id}). "
                             "The include list in foia_api.py may be incomplete.")
        return ent

    agency = get(rel_ids(node, "field_agency")[0], "agency")
    abbr = as_name(attr(agency, "abbreviation"))
    agency_name = names.get(abbr)
    if agency_name is None:
        agency_name = as_name(attr(agency, "name"))
        notes["new_agency_names"].append({"abbreviation": abbr, "name": agency_name})

    def comp_of(entity):
        """The office an entry is linked to (None if it is linked to no office)."""
        ids = rel_ids(entity, "field_agency_component")
        return ids[0] if ids and ids[0] in idx else None

    def comp_names(cid):
        c = idx[cid]
        return as_name(attr(c, "abbreviation")), as_name(attr(c, "title"))

    sections = {sec: [get(i, sec) for i in rel_ids(node, sec)] for sec in fmap}
    statutes = [get(i, "statute") for i in rel_ids(node, "field_statute_iv")]
    statute_details = {st["id"]: [idx[i] for i in rel_ids(st, "field_agency_component_inf") if i in idx]
                       for st in statutes}

    # One organization: no office named, or one office and no table where it sits next to entries linked to
    # no office. A second entry for the same office does not count (FY2010 MSPB, FY2025 FRB and NARA).
    owners = [{comp_of(p) for p in ps} for ps in sections.values()]
    owners.append({comp_of(d) for ds in statute_details.values() for d in ds})
    named = set().union(*owners) - {None}
    one_org = not named or (len(named) == 1 and not any(len(o) > 1 for o in owners))

    base = {"Fiscal Year": str(year), "Agency": agency_name, "Agency Abbreviation": abbr,
            "Exclude From Component Sum": "", "Exclude Reason": ""}
    overall_ids = {**base, "Component": "Agency Overall", "Component Name": agency_name,
                   "Row Type": "agency_overall"}

    def ids_for(cid, occurrence=0):
        a, nm = comp_names(cid) if cid else ("", "")
        rt = "second_entry" if occurrence > 0 else ("component" if cid else "no_component")
        return {**base, "Component": a, "Component Name": nm, "Row Type": rt}

    def sort_rows(rows):
        return sorted(rows, key=lambda r: (config.ROW_TYPE_ORDER[r["Row Type"]], r["Component"], r["Component Name"]))

    # ---- master table: the Agency Overall row
    overall = dict(overall_ids)
    for sec, cols in fmap.items():
        ps = sections[sec]
        for comp_field, overall_field, col in cols:
            v = as_text(attr(node, overall_field)) if overall_field else ""
            if v == "" and one_org:  # no total written: the one organization's own entry (added up if two)
                vals = [x for x in (as_text(attr(p, comp_field)) for p in ps) if x != ""]
                if len(vals) > 1 and summable(col) and all(num(x) is not None for x in vals):
                    v = fmt(sum(num(x) for x in vals))
                else:
                    v = vals[0] if vals else ""
            overall[col] = v
    master = [overall]

    # ---- master table: one row per office, second entry, and entries linked to no office
    if not one_org:
        others = {}
        for sec, cols in fmap.items():
            seen = Counter()
            for p in sections[sec]:
                cid = comp_of(p)
                key = (cid, seen[cid])
                seen[cid] += 1
                if key not in others:
                    others[key] = ids_for(*key)
                for comp_field, _, col in cols:
                    others[key][col] = as_text(attr(p, comp_field))
        for d in (d for ds in statute_details.values() for d in ds):  # offices with 06 statutes only: empty row
            key = (comp_of(d), 0)
            if key not in others:
                others[key] = ids_for(*key)
        master += sort_rows(others.values())

    # ---- 03/11 "Other" reasons
    reasons = []
    for no, sec, info_field in REASON_SECTIONS:
        seen = Counter()
        for p in sections[sec]:
            cid = comp_of(p)
            ids = overall_ids if one_org else ids_for(cid, seen[cid])
            seen[cid] += 1
            for info in (idx[i] for i in rel_ids(p, info_field) if i in idx):
                reasons.append({**ids, "Data Type No.": no, "Data Type": config.DATA_TYPE_NAMES_03_11[no],
                                "Reason": clean_text(as_text(attr(info, "field_desc_oth_reasons"))),
                                "Quantity": as_text(attr(info, "field_num_relied_upon"))})
    reasons = sorted(reasons, key=lambda r: (config.ROW_TYPE_ORDER[r["Row Type"]], r["Component"],
                                             r["Component Name"], r["Data Type No."]))

    # ---- 06 Exemption 3 statutes: the agency total of each statute, then each office's number
    statute_rows = []
    for st in statutes:
        text = {"Statute": clean_text(as_text(attr(st, "field_statute"))),
                "Type of Information Withheld": clean_text(as_text(attr(st, "field_type_of_info_withheld"))),
                "Case Citation": clean_text(as_text(attr(st, "field_case_citation")))}
        total = as_text(attr(st, "field_total_num_relied_by_agency"))
        if not (one_org and total == ""):
            statute_rows.append({**overall_ids, **text, "Number of Times Relied Upon": total})
        for d in statute_details[st["id"]]:
            q = as_text(attr(d, "field_num_relied_by_agency_comp"))
            if one_org:
                if total != "":
                    continue  # the agency total of this statute is already there
                statute_rows.append({**overall_ids, **text, "Number of Times Relied Upon": q})
            else:  # an office listed twice under one statute keeps "component" (no second_entry in 06)
                statute_rows.append({**ids_for(comp_of(d)), **text, "Number of Times Relied Upon": q})
    statute_rows = sort_rows(statute_rows)

    notes["agencies"].append({"abbreviation": abbr, "one_organization": one_org, "components": len(named)})
    return master, reasons, statute_rows


def apply_manual_flags(df, table, year, flags):
    for f in flags:
        if f["table"] != table or f["Fiscal Year"] != str(year):
            continue
        hit = ((df["Agency Abbreviation"] == f["Agency Abbreviation"]) & (df["Component"] == f["Component"])
               & (df["Component Name"] == f["Component Name"]))
        df.loc[hit, "Exclude From Component Sum"] = "yes"
        df.loc[hit, "Exclude Reason"] = f["Exclude Reason"]
    return df


def build(year, raw_dir=None, out_dir=None):
    raw_dir = raw_dir or config.RAW_DIR / f"FY{year}"
    out_dir = out_dir or config.STAGING_DIR / f"FY{year}"
    pages = load_pages(raw_dir)
    idx = index_included(pages)
    fmap = load_field_map()
    names = agency_name_lookup()
    flags = load_manual_flags()
    columns = published_columns()
    notes = {"year": year, "new_agency_names": [], "agencies": []}

    master, reasons, statutes = [], [], []
    for page in pages:
        for node in page["data"]:
            m, r, s = build_report(node, idx, fmap, names, year, notes)
            master += m
            reasons += r
            statutes += s

    tables = {config.MASTER_FILE: master, config.REASONS_FILE: reasons, config.STATUTES_FILE: statutes}
    for fname, rows in tables.items():
        df = pd.DataFrame(rows, columns=columns[fname]).fillna("")
        df = df.sort_values("Agency", kind="stable")  # agencies A-Z; row order inside an agency is kept
        df = apply_manual_flags(df, fname, year, flags)
        write_csv(df, out_dir / fname)
        print(f"  {fname}: {len(df)} rows")
    (out_dir / "build_notes.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
    print(f"Built FY{year} tables in {out_dir}")
    return out_dir


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, required=True)
    args = ap.parse_args()
    build(args.year)


if __name__ == "__main__":
    main()
