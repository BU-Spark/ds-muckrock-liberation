# Lessons learned (FA26)

Notes from the Fall 2026 DS 701 team (Tianqi Sun, Jerry Joseph, Jingyi Liang, Bekaiym Bekturganova) for whoever picks up the MuckRock FOIA project next.

## Data

- **Check every source before choosing one.** foia.gov has the report page CSV export, yearly zips, XML reports, quarterly reports and an API. The CSV export and the zips have no component (office) detail, and the client wanted components as the unit of analysis. We only found this out at the client kickoff. Compare the sources in the first week, against one agency you know well.
- **Don't trust the bulk files blindly.** 13 tables in foia.gov's yearly zips are blank, incomplete or hold another table's columns (see `fa26/dataset/agency_level/README.md`). Count agencies per table per year before merging; that is how we found them.
- **Check numbers with separate code.** Our component tables were checked cell by cell against the API by a second script, and the agency totals against a second source. This caught problems that looked fine in charts.
- **Agency totals and component rows never go in the same sum.** The component table has both; adding them doubles every number. We added `Row Type` and `Exclude From Component Sum` columns so this can't happen by accident.
- **Keep numbers as reported, document the oddities.** Negative counts, nine spellings of N/A, components that don't add up: we kept them and listed them in the READMEs instead of "fixing" them. That way anyone can trace a number back to foia.gov.
- **Agencies revise past numbers.** Backlog figures in one year's report are sometimes changed in the next report (data types 29–32). Say which report a number comes from.
- **DHS changes everything.** DHS files about 60% of all requests. Any national trend should be checked with and without DHS, and a rule like "publish a new year when 93% of agencies have filed" can publish a year without DHS and flip every headline. Base thresholds on share of requests, or wait for DHS.

## Dashboard

- **Agree on hosting early.** We spent time on Quarto, Vercel + Supabase and GitHub Pages versions before the team settled on GitHub Pages. Pick the hosting and the data format (one JSON built from the component table) in the first weeks, then design on top of it.
- **Prototypes are cheap, merging them is not.** Several of us built dashboard prototypes in parallel. Showing them to the client helped pick a design, but in the end one code base was kept. Decide early who owns the main dashboard code and bring other ideas in as small changes (theme, timeline, search) through pull requests.
- **Answer the guiding questions on the start page.** The client responded best to short findings on the first page with the chart behind each one, not to a page of filters.
- **Hosting on a personal account is a handoff risk.** The live dashboard runs from a team member's GitHub account. Move it to a BU Spark! or MuckRock account so it keeps working after the semester.

## Working as a team

- **One branch per person, pull requests into `fa26-dev`.** This kept `fa26-dev` clean, but work sitting on personal branches is easy to forget. Open a pull request as soon as something is useful, not at the end.
- **Large CSVs in git.** Collapse them in diffs (`.gitattributes`) and don't commit downloads you can rebuild (the yearly zips are not in the repo on purpose).
- **Write the README with the code.** Every data folder has its own README with sources, row counts and known issues. Writing it at the same time as the code was much easier than at the end, and it is what the next team will read first.
- **Meet the client with something to show.** Each client meeting (Oct 6, Oct 20, Nov 3, Nov 17, Dec 1) had a concrete artifact: questions, backlog findings, a prototype, the dashboard. Decisions came fastest when the client could react to a chart.
