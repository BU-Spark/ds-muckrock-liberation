"""Tests for the yearly data pipeline (fa26/pipeline) and its connection with the dashboard (fa26/foia_dashboard).

Run from the repo root:   pytest tests/test_pipeline.py -v

None of these tests needs the API key or the internet, and none changes the published data or the dashboard:
every test that writes works in pytest's temporary folder. Tests that need the dashboard folder, or raw API
downloads, are skipped when those are not there.

What is tested:
- the pipeline's 244 columns are exactly the published columns, and every one has a dashboard label
- building rows from an API answer (one organization, offices, second entries, "Other" reasons, statutes)
- the checks: a broken table is stopped
- publishing: every other year stays byte-for-byte the same, and publishing twice gives the same files
- the dashboard: its own prep.py turns the published data into exactly the live foia.json, accepts a new
  year from the pipeline, and the dashboard check stops data the dashboard could not read
- with raw API files on disk: the pipeline rebuilds that year exactly (self-test), and the dashboard data
  built from the pipeline equals the live dashboard data (end-to-end)
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
FA26 = ROOT / "fa26"
sys.path.insert(0, str(FA26 / "pipeline"))

import config  # noqa: E402
import dashboard_check  # noqa: E402
import step3_build_tables as step3  # noqa: E402
import step4_validate as step4  # noqa: E402
import step5_publish as step5  # noqa: E402

PUBLISHED = FA26 / "dataset" / "component_level"
needs_dashboard = pytest.mark.skipif(not config.DASHBOARD_PREP.exists(), reason="no dashboard folder (fa26/foia_dashboard)")


# ---------------------------------------------------------------- helpers
@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """A copy of the published tables in a temporary folder; the pipeline's folders point there."""
    comp = tmp_path / "component_level"
    shutil.copytree(PUBLISHED, comp, ignore=shutil.ignore_patterns("*.md"))
    monkeypatch.setattr(config, "COMPONENT_DIR", comp)
    monkeypatch.setattr(config, "WORK_DIR", tmp_path / "pipeline_work")
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "pipeline_work" / "raw_api")
    monkeypatch.setattr(config, "STAGING_DIR", tmp_path / "pipeline_work" / "staging")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "pipeline_work" / "reports")
    return tmp_path


def mock_api_answer(raw_dir, year, overall_value="10", bad=False):
    """A small API answer in foia.gov's JSON:API shape, written as raw_dir/page_001.json.

    CSB: one organization (one office), with two "Other" reasons entered separately.
    DHS: two offices, a second entry for CBP and an entry linked to no office; components add up to the total.
    """
    fmap = step3.read_csv(config.FIELD_MAP_FILE)
    sections = fmap.groupby("section_field")
    included = []

    def ent(attrs, rels=None, t="paragraph"):
        e = {"type": t, "id": str(uuid.uuid4()), "attributes": attrs, "relationships": rels or {}}
        included.append(e)
        return e

    ref = lambda e: {"data": {"type": e["type"], "id": e["id"]}}
    refs = lambda es: {"data": [{"type": e["type"], "id": e["id"]} for e in es]}

    def para(sec, comp, v):
        attrs = {f: ("2025-01-15" if "date" in f else v) for f in sections.get_group(sec)["component_field"]}
        rels = {"field_agency_component": ref(comp) if comp else {"data": None}}
        if sec == "field_foia_requests_vb2":
            rels["field_foia_req_vb2_info"] = refs([ent({"field_desc_oth_reasons": "Withdrawn &amp;  closed",
                                                         "field_num_relied_upon": v})])
        if sec == "field_admin_app_vic3":
            rels["field_admin_app_vic3_info"] = {"data": []}
        return ent(attrs, rels)

    nodes = []

    def report(abbr, name, entries, overall, statute_details):
        ag = ent({"name": name, "abbreviation": abbr}, t="agency")
        comps = {c: ent({"title": f"{c}  office", "abbreviation": c}, t="agency_component")
                 for c in {c for c, _ in entries if c}}
        rels = {"field_agency": ref(ag), "field_agency_components": refs(list(comps.values()))}
        attrs = {"title": f"{abbr} - {year}", "field_foia_annual_report_yr": year}
        for sec, rows in sections:
            if abbr == "CSB" and sec == "field_foia_requests_vb2":  # two reasons, entered as two entries
                rels[sec] = refs([para(sec, comps["HQ"], "2"), para(sec, comps["HQ"], "3")])
            else:
                rels[sec] = refs([para(sec, comps.get(c), v) for c, v in entries])
            for f in rows["overall_field"]:
                if f:
                    attrs[f] = "2025-01-15" if "date" in f else overall
        ds = [ent({"field_num_relied_by_agency_comp": n}, {"field_agency_component": ref(comps[c])})
              for c, n in statute_details]
        rels["field_statute_iv"] = refs([ent({"field_statute": {"value": "26 U.S.C. § 6103"}, "field_case_citation": "N/A",
                                              "field_type_of_info_withheld": "tax", "field_total_num_relied_by_agency": "6"},
                                             {"field_agency_component_inf": refs(ds)})])
        nodes.append({"type": "annual_foia_report_data", "id": str(uuid.uuid4()), "attributes": attrs, "relationships": rels})

    report("CSB", "U.S. Chemical Safety Board", [("HQ", "5")], "5", [("HQ", "6")])
    report("DHS", "Department of Homeland Security", [("CBP", "4"), ("USCIS", "3"), ("CBP", "2"), (None, "1")],
           "12 days" if bad else overall_value, [("CBP", "1"), ("USCIS", "5")])
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "page_001.json").write_text(json.dumps({"data": nodes, "included": included, "links": {}}))
    return raw_dir


def build_mock(sandbox, year=2026, **kw):
    raw = mock_api_answer(config.RAW_DIR / f"FY{year}", year, **kw)
    return step3.build(year, raw_dir=raw)


# ---------------------------------------------------------------- columns
def test_field_map_covers_every_published_column_once():
    master_cols = list(pd.read_csv(PUBLISHED / config.MASTER_FILE, nrows=0).columns)
    fmap = step3.read_csv(config.FIELD_MAP_FILE)
    assert master_cols[:8] == config.ID_COLUMNS
    assert len(fmap) == 244 and fmap["column"].is_unique
    assert set(fmap["column"]) == set(master_cols[8:])


@needs_dashboard
def test_every_pipeline_column_has_a_dashboard_label():
    """The dashboard's prep.py needs one foia.gov label per data column (column_mapping.csv), as it looks them up."""
    types = step3.read_csv(config.DATA_TYPE_MAP)
    mapping = step3.read_csv(config.DASHBOARD_DIR / "pipeline" / "column_mapping.csv")
    by_no = {r["No."].zfill(2): r for _, r in types.iterrows()}
    for col in step3.read_csv(config.FIELD_MAP_FILE)["column"]:
        field = col.split("__", 1)[1]
        if field.endswith("ReceiptDate"):
            continue
        table = "foia-" + by_no[col[:2]]["Official file name (foia-*.csv)"]
        hits = mapping[(mapping.table == table) & (mapping.field == field)]
        assert len(hits) == 1, col


# ---------------------------------------------------------------- building rows
def test_build_rows_from_an_api_answer(sandbox):
    out = build_mock(sandbox)
    m = step3.read_csv(out / config.MASTER_FILE)
    assert list(m.columns) == list(pd.read_csv(PUBLISHED / config.MASTER_FILE, nrows=0).columns)
    rows = {(r["Agency Abbreviation"], r["Component"], r["Row Type"]) for _, r in m.iterrows()}
    # one organization: only the Agency Overall row, even with two "Other" reason entries
    assert {r for r in rows if r[0] == "CSB"} == {("CSB", "Agency Overall", "agency_overall")}
    # offices: component, second_entry and no_component rows
    assert {r for r in rows if r[0] == "DHS"} == {("DHS", "Agency Overall", "agency_overall"), ("DHS", "CBP", "component"),
                                                  ("DHS", "CBP", "second_entry"), ("DHS", "USCIS", "component"),
                                                  ("DHS", "", "no_component")}
    col = "01_Requests__ProcessingStatisticsReceivedQuantity"
    dhs = m[m["Agency Abbreviation"] == "DHS"].set_index("Row Type")
    assert dhs.loc["agency_overall", col] == "10"
    assert m.loc[m["Component"] == "USCIS", "Component Name"].item() == "USCIS office"  # double space made single
    reasons = step3.read_csv(out / config.REASONS_FILE)
    csb = reasons[reasons["Agency Abbreviation"] == "CSB"]
    assert list(csb["Row Type"]) == ["agency_overall", "agency_overall"]
    assert set(reasons["Reason"]) == {"Withdrawn & closed"}  # HTML code and double space cleaned
    statutes = step3.read_csv(out / config.STATUTES_FILE)
    assert len(statutes[statutes["Agency Abbreviation"] == "CSB"]) == 1  # one organization: total row only
    assert len(statutes[statutes["Agency Abbreviation"] == "DHS"]) == 3  # total + 2 offices


def test_checks_pass_on_good_rows_and_stop_a_broken_table(sandbox, monkeypatch):
    monkeypatch.setattr(config, "READY_SHARE_OF_LAST_YEAR", 0.0)
    out = build_mock(sandbox)
    errors, _, _ = step4.validate(2026)
    assert errors == []
    m = step3.read_csv(out / config.MASTER_FILE)
    step3.write_csv(pd.concat([m, m.iloc[[0]]]), out / config.MASTER_FILE)  # a second Agency Overall row
    errors, _, _ = step4.validate(2026)
    assert any("More than one Agency Overall row" in e for e in errors)


# ---------------------------------------------------------------- publishing
def test_publish_keeps_every_other_year_byte_identical(sandbox):
    before = {f: (PUBLISHED / f).read_bytes() for f in config.TABLE_FILES}
    build_mock(sandbox)
    step5.publish(2026)
    after = {f: (config.COMPONENT_DIR / f).read_bytes() for f in config.TABLE_FILES}
    for f in config.TABLE_FILES:
        assert after[f].startswith(before[f]) and len(after[f]) > len(before[f]), f
    step5.publish(2026)  # twice: same files
    assert {f: (config.COMPONENT_DIR / f).read_bytes() for f in config.TABLE_FILES} == after


def test_publishing_a_published_year_again_changes_nothing(sandbox):
    staging = config.STAGING_DIR / "FY2025"
    for f in config.TABLE_FILES:
        d = step3.read_csv(PUBLISHED / f)
        step3.write_csv(d[d["Fiscal Year"] == "2025"], staging / f)
    step5.publish(2025)
    for f in config.TABLE_FILES:
        assert (config.COMPONENT_DIR / f).read_bytes() == (PUBLISHED / f).read_bytes(), f


# ---------------------------------------------------------------- the dashboard
@needs_dashboard
def test_dashboard_prep_turns_the_published_data_into_the_live_dashboard_data(tmp_path):
    if step3.read_csv(PUBLISHED / config.MASTER_FILE).empty:
        pytest.skip("the published tables are empty (rebuild test in progress)")
    done = dashboard_check.run_prep(PUBLISHED / config.MASTER_FILE, tmp_path)
    assert done.returncode == 0, done.stderr
    new, live = (json.loads(p.read_text()) for p in (tmp_path / "foia.json", config.DASHBOARD_JSON))
    new.pop("built"), live.pop("built", None)
    assert new == live


@needs_dashboard
def test_dashboard_reads_a_new_year_from_the_pipeline(sandbox):
    if step3.read_csv(PUBLISHED / config.MASTER_FILE).empty:
        pytest.skip("the published tables are empty (rebuild test in progress)")
    build_mock(sandbox)
    errors, report = dashboard_check.check(2026)
    assert errors == [], report.read_text()
    assert "FY2008–FY2026" in report.read_text()
    assert "2 agencies, 2 components" in report.read_text()  # CSB + DHS; CBP (its second entry merged in) and USCIS


@needs_dashboard
def test_dashboard_check_stops_data_the_dashboard_cannot_read(sandbox):
    build_mock(sandbox, bad=True)  # "12 days" in count columns
    errors, report = dashboard_check.check(2026)
    assert errors and "12 days" in errors[0]


# ---------------------------------------------------------------- with raw API downloads on disk
def raw_year():
    for year in (2025, 2024):
        if any((config.RAW_DIR / f"FY{year}").glob("page_*.json")):
            return year
    return None


@pytest.mark.skipif(raw_year() is None, reason="no raw API files (run self_test.py --year 2025 once with the key)")
def test_pipeline_rebuilds_a_published_year_exactly(tmp_path):
    import self_test
    year = raw_year()
    step3.build(year, out_dir=tmp_path)
    summary, _ = self_test.compare(year, tmp_path)
    for s in summary:
        assert s["rows only in published"] == s["rows only in rebuilt"] == s["different cells"] == 0, s


@needs_dashboard
@pytest.mark.skipif(raw_year() is None, reason="no raw API files (run self_test.py --year 2025 once with the key)")
def test_dashboard_data_from_the_pipeline_equals_the_live_dashboard_data(tmp_path):
    year = raw_year()
    step3.build(year, out_dir=tmp_path / "built")
    step3.write_csv(dashboard_check.combined_master(year, tmp_path / "built"), tmp_path / config.MASTER_FILE)
    done = dashboard_check.run_prep(tmp_path / config.MASTER_FILE, tmp_path / "out")
    assert done.returncode == 0, done.stderr
    new, live = (json.loads(p.read_text()) for p in (tmp_path / "out" / "foia.json", config.DASHBOARD_JSON))
    new.pop("built"), live.pop("built", None)
    assert new == live


# ---------------------------------------------------------------- rebuilding every year from empty tables
def test_rebuild_from_empty_tables_keeps_the_published_agency_names(sandbox, monkeypatch):
    """Start from tables with only the header (as in the rebuild test), add two years one after the other."""
    from types import SimpleNamespace
    import run_pipeline
    import step1_check_new_year as step1
    for f in config.TABLE_FILES:
        p = config.COMPONENT_DIR / f
        step3.write_csv(step3.read_csv(p).iloc[0:0], p)
    assert step1.latest_published_year() is None
    for year in (2008, 2009):
        mock_api_answer(config.RAW_DIR / f"FY{year}", year)
        info = {}
        assert run_pipeline.run(SimpleNamespace(year=year, force=True, offline=True, no_publish=False), info) == 0
        assert info["result"] == "published"
    m = step3.read_csv(config.COMPONENT_DIR / config.MASTER_FILE)
    assert sorted(set(m["Fiscal Year"])) == ["2008", "2009"]
    # the spelling of the published data (agency_names.csv), not foia.gov's ("U.S. Chemical Safety Board")
    assert set(m.loc[m["Agency Abbreviation"] == "CSB", "Agency"]) == {"Chemical Safety and Hazard Investigation Board"}


def test_agency_names_list_matches_the_published_names():
    fixed = step3.read_csv(config.AGENCY_NAMES_FILE)
    m = step3.read_csv(PUBLISHED / config.MASTER_FILE)
    if m.empty:
        pytest.skip("the published tables are empty (rebuild test in progress)")
    assert fixed["Agency Abbreviation"].is_unique
    pairs = set(zip(m["Agency Abbreviation"], m["Agency"]))
    assert pairs <= set(zip(fixed["Agency Abbreviation"], fixed["Agency"]))
