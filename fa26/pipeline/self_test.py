"""Self-test: rebuild a year that is already published and compare it cell by cell.

This is how you know the pipeline makes exactly the same data as the files you
have now. It never changes the published files.

    python fa26/pipeline/self_test.py --year 2025             # download FY2025 again, rebuild, compare
    python fa26/pipeline/self_test.py --year 2025 --offline   # reuse raw files already downloaded

Writes  fa26/dataset/pipeline_work/reports/self_test_FY<year>.md
        fa26/dataset/pipeline_work/reports/self_test_FY<year>_differences.csv

Result "identical" = the pipeline is safe to use for new years.
Any difference is listed by table and column, with examples, so it can be fixed.
"""
import argparse
import sys

import pandas as pd

import config
import step2_download_reports as step2
import step3_build_tables as step3
from step3_build_tables import read_csv

KEYS = {
    config.MASTER_FILE: ["Agency Abbreviation", "Component", "Component Name", "Row Type"],
    config.REASONS_FILE: ["Agency Abbreviation", "Component", "Component Name", "Row Type", "Data Type No.", "Reason"],
    config.STATUTES_FILE: ["Agency Abbreviation", "Component", "Component Name", "Row Type", "Statute",
                           "Type of Information Withheld", "Case Citation"],
}


def keyed(df, key):
    df = df.copy()
    df["_n"] = df.groupby(key).cumcount()  # tells repeated keys apart (e.g. a statute listed twice)
    return df.set_index(key + ["_n"])


def compare(year, built_dir):
    out_rows, summary = [], []
    for fname, key in KEYS.items():
        pub = read_csv(config.COMPONENT_DIR / fname)
        pub = pub[pub["Fiscal Year"] == str(year)]
        new = read_csv(built_dir / fname)
        a, b = keyed(pub, key), keyed(new, key)
        only_pub = a.index.difference(b.index)
        only_new = b.index.difference(a.index)
        both = a.index.intersection(b.index)
        cell_diffs = 0
        for col in [c for c in pub.columns if c not in key]:
            x, y = a.loc[both, col], b.loc[both, col]
            bad = x != y
            cell_diffs += int(bad.sum())
            for idx in x[bad].index[:5]:
                out_rows.append({"table": fname, "kind": "different value", "key": " | ".join(map(str, idx)),
                                 "column": col, "published": x[idx], "rebuilt": y[idx]})
            if bad.sum() > 5:
                out_rows.append({"table": fname, "kind": "different value", "key": f"... {int(bad.sum()) - 5} more",
                                 "column": col, "published": "", "rebuilt": ""})
        for kind, idxs in [("only in published", only_pub), ("only in rebuilt", only_new)]:
            for idx in idxs[:30]:
                out_rows.append({"table": fname, "kind": kind, "key": " | ".join(map(str, idx)),
                                 "column": "", "published": "", "rebuilt": ""})
        same_order = list(pub[key].itertuples(index=False)) == list(new[key].itertuples(index=False))
        summary.append({"table": fname, "published rows": len(pub), "rebuilt rows": len(new),
                        "rows only in published": len(only_pub), "rows only in rebuilt": len(only_new),
                        "different cells": cell_diffs, "same row order": same_order})
    return summary, out_rows


def markdown_table(df):
    head = "| " + " | ".join(df.columns) + " |"
    rule = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, rule] + body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, default=2025)
    ap.add_argument("--offline", action="store_true", help="reuse raw files already downloaded")
    args = ap.parse_args()
    year = args.year

    if not args.offline:
        print(f"Downloading FY{year} again")
        step2.download(year)
    built = config.STAGING_DIR / f"self_test_FY{year}"
    print(f"Rebuilding FY{year} into {built}")
    step3.build(year, out_dir=built)

    summary, diffs = compare(year, built)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    diff_file = config.REPORTS_DIR / f"self_test_FY{year}_differences.csv"
    pd.DataFrame(diffs, columns=["table", "kind", "key", "column", "published", "rebuilt"]).to_csv(diff_file, index=False)
    identical = all(s["rows only in published"] == 0 and s["rows only in rebuilt"] == 0 and s["different cells"] == 0
                    for s in summary)
    s_df = pd.DataFrame(summary)
    report = config.REPORTS_DIR / f"self_test_FY{year}.md"
    report.write_text(
        f"# Self-test FY{year}\n\n"
        + ("**Identical: the rebuilt data matches the published data.**\n\n" if identical else
           f"**Differences found. Details: `{diff_file.name}`.**\n\n")
        + markdown_table(s_df) + "\n", encoding="utf-8")
    print(s_df.to_string(index=False))
    print(f"\n{'IDENTICAL' if identical else 'DIFFERENCES FOUND'}. Report: {report}")
    sys.exit(0 if identical else 1)


if __name__ == "__main__":
    main()
