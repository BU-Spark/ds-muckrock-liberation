# Federal FOIA Dashboard (v4d)

Federal agencies' annual FOIA reports, FY2008–FY2025, made for MuckRock by a BU Spark! (DS 701) team.

Live page: https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/

## Data

The page reads one file, `docs/data/foia.json`, made by `pipeline/prep.py` from the component table in
BU-Spark/ds-muckrock-liberation (`fa26/dataset/component_level/`). On the 2nd of every month,
`.github/workflows/refresh-data.yml` rebuilds it and commits it only if a figure changed.

```bash
python pipeline/prep.py --components fa26/dataset/component_level/component_master_no_03_06_11.csv \
  --types fa26/dataset/data_type_map.csv --out docs/data
```

## Editing the page

```bash
python tools/page_code.py unpack cells   # the page's code, one file per cell
python tools/page_code.py pack cells     # back into docs/index.html
python tools/serve.py 8000 docs          # preview at http://127.0.0.1:8000/
```
