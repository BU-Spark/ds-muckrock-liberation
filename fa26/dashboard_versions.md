# Dashboard versions

This branch keeps each version of the dashboard in its own folder, with its commit history, as a record of the work. It is not meant to be merged. The final version is `fa26/foia_dashboard` on the branch `fa26-Tianqi-FOIA-Dashboard`.

| Folder | Dates (2026) | What it is | Live page |
|---|---|---|---|
| `dashboard_v1` | Nov. 2–5 | The first prototype: the six questions in the sidebar, charts and tables for any agency or component, and an Explore view of all the data; shown at the Nov. 3 client meeting | no longer online |
| `dashboard_v3` | Nov. 6 | Six cards on the start page in the client's order, each step with a reading guide and Back/Next, years as buttons, lists largest first (v2), plus the laws behind Exemption 3 (v3) | no longer online |
| `dashboard_v4` | Nov. 13–14 | Storylines on the start page, opened step by step, and a guide | no longer online |
| `dashboard_v4b` | Nov. 14–26 | One page for each of the six guiding questions; shown at the Nov. 17 client meeting | https://crazythursv50.github.io/client-meeting-1117/ |
| `dashboard_v4c` | Nov. 26–28 | v4b with five findings, "What the reports show", on the start page; the version the PM reviewed | https://crazythursv50.github.io/foia-dashboard-v4c/ |
| `dashboard_v4d` | Nov. 28–Dec. 1 | After the PM's feedback: compared entries on one chart, subject titles, the MuckRock logo; how much of the last fiscal year is in (top bar); its own data update from foia.gov on the 1st and the 15th of each month (`pipeline/update.py`), shown at the Dec. 1 client meeting. The folder also has the branch `volume-threshold` (eeb02b0), not yet on the live page: a new fiscal year comes in once the agencies that have filed it received at least 95% of the requests the year before, in place of once Homeland Security has filed | https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/ |

`dashboard_v4d/pipeline/` and its workflow are how the live v4d page updates from foia.gov in its own repository; they do not run here. The team's pipeline is `fa26/pipeline/`.
