# FOIA Dashboard

Federal FOIA annual report data, FY2008–FY2025, by agency and component. Built for MuckRock's Data Liberation Project.

Live: https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/

## Files

- `docs/` – the site. `docs/data/foia.json` is the only data file it reads.
- `pipeline/prep.py` – builds `foia.json` from the component table (uses `foia_fields.py` and `column_mapping.csv`).
- `tools/serve.py` – local preview server.
- `tools/page_code.py` – unpacks/packs the page code stored in `docs/index.html`.

## Preview

```
python fa26/foia_dashboard/tools/serve.py 8000 fa26/foia_dashboard/docs
```

Open http://127.0.0.1:8000/. Opening `index.html` directly won't load the data.

## Update the data

```
python fa26/foia_dashboard/pipeline/prep.py \
  --components fa26/dataset/component_level/component_master_no_03_06_11.csv \
  --out fa26/foia_dashboard/docs/data
```

Needs pandas. Downloading new reports from foia.gov isn't part of this folder; this step only needs the component table.
