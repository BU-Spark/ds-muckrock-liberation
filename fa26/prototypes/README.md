# Dashboard prototypes (Bekaiym)

Two dashboard design prototypes I made for the MuckRock FOIA dashboard, FY2008–FY2025.

## 1. `dashboard_design_prototype/` — first design prototype (Nov 2026)

A stand-alone design prototype of a FOIA annual report explorer, made to get feedback from MuckRock (Dillon) on layout and design.
Original repo: https://github.com/bekaiymbekturganova/foia-dashboard-prototype

- 128 agencies and their components, FY2008–FY2025, all 32 annual report data types
- year range filter, one chart per data type, top-10 agencies view
- MuckRock color palette
- `index.html` (page and chart code, Chart.js), `data1.js` + `data2.js` (the data, built from the foia.gov annual reports)

Run: open `dashboard_design_prototype/index.html` in a browser (or `python3 -m http.server` in that folder).

## 2. `dashboard_v4_restyle/` — v4 dashboard in my design (Nov 17–30, 2026)

A restyle of Tianqi's v4 dashboard (same data, questions, charts, tables and storyline cards) in the look of my prototype.
Tianqi's dashboard code and data are not copied here; these are only the files I added on top of it.
Live page: https://bekaiymbekturganova.github.io/foia-dashboard-v4/
Repo and branch: https://github.com/bekaiymbekturganova/foia-dashboard-v4/tree/bekaiym-style

| File | What it does |
|---|---|
| `theme.css` | the new look: white header with a MuckRock-blue rule, Source Sans 3, light-blue page, rounded cards, blue pill buttons for questions and tabs, KPI-style summary tiles |
| `period.js` | a period bar at the top: a timeline of FY2008–FY2025 (click a start year, then an end year) plus All years / Last 10 / Last 5 / FY2025 only; it drives the dashboard's own fiscal-year input |
| `search.js` | search boxes above the Agency and Component lists (type part of a name, or initials like DHS) |

How it is applied to the v4 dashboard's `index.html`: load the font and add the three files at the end of the page,

```html
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
...
<link rel="stylesheet" href="theme.css"><script src="period.js"></script><script src="search.js"></script>
```

and replace the navbar title with the new header (title "FOIA Annual Report Explorer", subtitle and a "Prototype · for feedback" tag).
Nothing in the v4 data (`data/foia.json`) or the dashboard code changes.
