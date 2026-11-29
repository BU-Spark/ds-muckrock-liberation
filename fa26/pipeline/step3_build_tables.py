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
- An agency that reports as one organization (at most one component, and no
  data type other than 03/11 with more than one entry) gets only the Agency Overall row. Where
  foia.gov has no total, that one entry's own value is used.
- Otherwise each office gets a "component" row, a second entry for the same
  office in a data type gets a "second_entry" row, and an entry linked to no
  office gets a "no_component" row.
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
    """A value as text, exactly as the API gave it, without spaces around it."""
    if v is None:
        return ""
    return str(v).strip()


def as_name(v):
    """An agency or office name: spaces around it removed and double spaces inside made single."""
    return " ".join(as_text(v).split())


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
    """Agency names as spelled in the published data (newest spelling per abbreviation)."""
    m = read_csv(config.COMPONENT_DIR / config.MASTER_FILE)[["Fiscal Year", "Agency", "Agency Abbreviation"]]
    m = m.assign(fy=m["Fiscal Year"].astype(int)).sort_values("fy", kind="stable")
    return dict(zip(m["Agency Abbreviation"], m["Agency"]))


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
    """All rows of one agency's report: (master_rows, reason_rows, statute_rows)."""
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

    def comp_of(paragraph):
        ids = rel_ids(paragraph, "field_agency_component")
        return ids[0] if ids else None

    def comp_names(cid):
        c = get(cid, "agency component")
        return as_name(attr(c, "abbreviation")), as_name(attr(c, "title"))

    sections = {sec: [get(i, sec) for i in rel_ids(node, sec)] for sec in fmap}
    statutes = [get(i, "statute") for i in rel_ids(node, "field_statute_iv")]
    statute_details = {st["id"]: [get(i, "statute detail") for i in rel_ids(st, "field_agency_component_inf")]
                       for st in statutes}

    distinct = {comp_of(p) for ps in sections.values() for p in ps}
    distinct |= {comp_of(d) for ds in statute_details.values() for d in ds}
    distinct.discard(None)
    # Several "Other" reasons (03, 11) are often entered as separate entries for the same office;
    # those do not make an agency multi-office (FY2025: FRB, NARA). A second entry in any other
    # data type does (FY2025: EXIM).
    reason_sections = {sec for _, sec, _ in REASON_SECTIONS}
    most_entries = max((len(ps) for sec, ps in sections.items() if sec not in reason_sections), default=0)
    one_org = len(distinct) <= 1 and most_entries <= 1

    base = {"Fiscal Year": str(year), "Agency": agency_name, "Agency Abbreviation": abbr,
            "Exclude From Component Sum": "", "Exclude Reason": ""}
    overall_ids = {**base, "Component": "Agency Overall", "Component Name": agency_name,
                   "Row Type": "agency_overall"}

    def ids_for(cid, occurrence):
        a, nm = comp_names(cid) if cid else ("", "")
        if occurrence > 0:
            rt = "second_entry"
        else:
            rt = "component" if cid else "no_component"
        return {**base, "Component": a, "Component Name": nm, "Row Type": rt}

    def sort_rows(rows):
        return sorted(rows, key=lambda r: (config.ROW_TYPE_ORDER[r["Row Type"]], r["Component"], r["Component Name"]))

    # ---- master table
    overall = dict(overall_ids)
    for sec, cols in fmap.items():
        ps = sections[sec]
        for comp_field, overall_field, col in cols:
            v = as_text(attr(node, overall_field)) if overall_field else ""
            if one_org and v == "" and ps:
                v = as_text(attr(ps[0], comp_field))
            overall[col] = v
    master = [overall]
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
        master += sort_rows(others.values())

    # ---- 03/11 "Other" reasons
    reasons = []
    for no, sec, info_field in REASON_SECTIONS:
        seen = Counter()
        for p in sections[sec]:
            cid = comp_of(p)
            ids = overall_ids if one_org else ids_for(cid, seen[cid])
            seen[cid] += 1
            for info in (get(i, "reason") for i in rel_ids(p, info_field)):
                reasons.append({**ids, "Data Type No.": no, "Data Type": config.DATA_TYPE_NAMES_03_11[no],
                                "Reason": clean_text(as_text(attr(info, "field_desc_oth_reasons"))),
                                "Quantity": as_text(attr(info, "field_num_relied_upon"))})
    reasons = sorted(reasons, key=lambda r: (config.ROW_TYPE_ORDER[r["Row Type"]], r["Component"],
                                             r["Component Name"], r["Data Type No."]))

    # ---- 06 Exemption 3 statutes
    statute_rows, detail_rows = [], []
    for st in statutes:
        text = {"Statute": clean_text(as_text(attr(st, "field_statute"))),
                "Type of Information Withheld": clean_text(as_text(attr(st, "field_type_of_info_withheld"))),
                "Case Citation": clean_text(as_text(attr(st, "field_case_citation")))}
        details = statute_details[st["id"]]
        total = as_text(attr(st, "field_total_num_relied_by_agency"))
        if one_org and total == "" and len(details) == 1:
            total = as_text(attr(details[0], "field_num_relied_by_agency_comp"))
        statute_rows.append({**overall_ids, **text, "Number of Times Relied Upon": total})
        if not one_org:
            seen = Counter()
            for d in details:
                cid = comp_of(d)
                ids = ids_for(cid, seen[cid])
                seen[cid] += 1
                detail_rows.append({**ids, **text,
                                    "Number of Times Relied Upon": as_text(attr(d, "field_num_relied_by_agency_comp"))})
    statute_rows += sorted(detail_rows, key=lambda r: (config.ROW_TYPE_ORDER[r["Row Type"]], r["Component"],
                                                       r["Component Name"]))

    notes["agencies"].append({"abbreviation": abbr, "one_organization": one_org,
                              "components": len(distinct)})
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
