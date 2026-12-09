"""Step 5: add the checked year to the three published tables.

For each of the three files in fa26/dataset/component_level/:
1. take out any rows of that year already in the file (so running twice never
   creates duplicates, and a corrected year can replace the old one);
2. add the new rows from staging/FY<year>/;
3. sort by Fiscal Year only, so every other row keeps its exact place;
4. save with the same line endings as before;
5. read the file back and check that all other years are exactly as they were.

Only run this after step 4 passed. run_pipeline.py does that for you.

Run on its own:   python fa26/pipeline/step5_publish.py --year 2026
"""
import argparse

import pandas as pd

import config
from step3_build_tables import read_csv, write_csv


class PublishError(RuntimeError):
    pass


def publish(year, staging_dir=None):
    staging_dir = staging_dir or config.STAGING_DIR / f"FY{year}"
    for fname in config.TABLE_FILES:
        path = config.COMPONENT_DIR / fname
        old = read_csv(path)
        new = read_csv(staging_dir / fname)
        if list(new.columns) != list(old.columns):
            raise PublishError(f"{fname}: columns differ; run step 4 first.")
        keep = old[old["Fiscal Year"] != str(year)]
        replaced = len(old) - len(keep)
        combined = pd.concat([keep, new], ignore_index=True)
        combined = combined.iloc[combined["Fiscal Year"].astype(int).argsort(kind="stable")]
        write_csv(combined, path)

        check = read_csv(path)
        others_before = keep.reset_index(drop=True)
        others_after = check[check["Fiscal Year"] != str(year)].reset_index(drop=True)
        if not others_before.equals(others_after):
            raise PublishError(f"{fname}: other years changed while saving. Restore the file with git.")
        what = f"replaced {replaced} old FY{year} rows with" if replaced else "added"
        print(f"  {fname}: {what} {len(new)} rows (now {len(check)} rows)")
    print(f"Published FY{year} into {config.COMPONENT_DIR}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int, required=True)
    args = ap.parse_args()
    publish(args.year)


if __name__ == "__main__":
    main()
