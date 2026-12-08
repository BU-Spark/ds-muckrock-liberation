***Project Information*** 

* What is the project name?  
  * MuckRock: FOIA Dashboard Redesign & Public Guide (Data Liberation Project)  
* What is the link to your project’s GitHub repository?   
  * https://github.com/BU-Spark/ds-muckrock-liberation (FA26 work is in the `fa26/` folder, team branch `fa26-dev`)  
* What is the link to your project’s Google Drive folder? \*\**This should be a Spark\! Owned Google Drive folder \- please contact your PM if you do not have access\*\**  
  * https://drive.google.com/drive/folders/1417PVd4GFNhAT9nRe5JM2p4ejvQYvTCs  
* In your own words, what is this project about? What is the goal of this project?   
  * Every federal agency has to file a FOIA (Freedom of Information Act) annual report with the Department of Justice each fiscal year. The reports are public on foia.gov, but they are split into 32 separate tables per year, the CSV exports have no office-level (component) detail, and it is hard to see how an agency changed over time. Our goal was to collect all annual reports from FY2008 to FY2025, clean them into a small set of documented tables at the agency and component level, and build an interactive dashboard and a public guide so that journalists and the public can see how agencies handle FOIA requests: how many requests come in, how many are granted, which exemptions are used, how long answers take, and how big the backlog is.  
* Who is the client for the project?  
  * MuckRock (Data Liberation Project)  
* Who are the client contacts for the project?  
  * Dillon Bergin and Anna Massoglia (MuckRock)  
* What class was this project part of?  
  * DS 701 Tools for Data Science (BU Spark!), Fall 2026

***Dataset Information***

* What data sets did you use in your project? Please provide a link to the data sets, this could be a link to a folder in your GitHub Repo, Spark\! owned Google Drive Folder for this project, or a path on the SCC, etc.  
  * FOIA annual report data from foia.gov, FY2008–FY2025, stored in [`fa26/dataset/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/dataset):  
    * [`raw_agency_level/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/dataset/raw_agency_level): foia.gov's own CSV export, 18 year folders × 32 data types = 576 CSV files, agency totals only.  
    * [`agency_level/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/dataset/agency_level): the 32 tables merged into one row per agency per year (`FOIA_agency_FY2008-2025.csv` and one file per year).  
    * [`component_level/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/dataset/component_level): built from the foia.gov API; one row per agency × component (office) per year, plus the agency total. This is the main dataset used by the dashboard.  
* Please provide a link to any data dictionaries for the datasets in this project. If one does not exist, please create a data dictionary for the datasets used in this project. **(Example of data dictionary)**   
  * Full dataset documentation with every column group: [`fa26/dataset/dataset_documentation.md`](https://github.com/BU-Spark/ds-muckrock-liberation/blob/fa26-dev/fa26/dataset/dataset_documentation.md)  
  * Component-level columns, row types and known issues: [`fa26/dataset/component_level/README.md`](https://github.com/BU-Spark/ds-muckrock-liberation/blob/fa26-dev/fa26/dataset/component_level/README.md)  
  * Agency-level files and gap fills: [`fa26/dataset/agency_level/README.md`](https://github.com/BU-Spark/ds-muckrock-liberation/blob/fa26-dev/fa26/dataset/agency_level/README.md)  
  * The 32 data types with their foia.gov names and column prefixes: [`fa26/dataset/data_type_map.csv`](https://github.com/BU-Spark/ds-muckrock-liberation/blob/fa26-dev/fa26/dataset/data_type_map.csv)  
* What keywords or tags would you attach to the data set?  
  * Domain(s) of Application: Computer Vision, Object Detection, OCR, Image Classification, Image Segmentation, Facial Recognition, NLP, Topic Modeling, Sentiment Analysis, Named Entity Recognition, Text Classification, Summarization, Anomaly Detection, Other   
    * Other: data cleaning and integration, time series, exploratory data analysis, data visualization  
  * Sustainability, Health, Civic Tech, Voting, Housing, Policing, Budget, Education, Transportation, etc.   
    * Civic Tech, Government Transparency, Public Records, FOIA

*The following questions pertain to the datasets you used in your project.*   
*Motivation* 

* For what purpose was the dataset created? Was there a specific task in mind? Was there a specific gap that needed to be filled? Please provide a description.   
  * The source data is created by federal agencies because the FOIA law requires an annual report. We built our version of it to fill three gaps: foia.gov gives one table at a time (32 per year), its CSV export has no component (office) detail, and there was no single, checked table across all years. With one documented table per level, MuckRock and the public can compare agencies and offices over 18 years and power a dashboard without re-downloading and re-merging hundreds of files.

*Composition*

* What do the instances that comprise the dataset represent (e.g., documents, photos, people, countries)? Are there multiple types of instances (e.g., movies, users, and ratings; people and interactions between them; nodes and edges)? What is the format of the instances (e.g., image data, text data, tabular data, audio data, video data, time series, graph data, geospatial data, multimodal (please specify), etc.)? Please provide a description.   
  * Each instance is one federal agency (agency level) or one agency office/component (component level) in one fiscal year, with the numbers from that year's FOIA annual report.  
  * Component level has four row types: `agency_overall` (the agency total), `component` (one office), `second_entry` (a second entry foia.gov counts in the total) and `no_component` (numbers foia.gov does not tie to an office). Two long tables hold one row per Exemption 3 statute and one row per "Other" reason.  
  * Tabular data (CSV), a yearly time series.  
* How many instances are there in total (of each type, if appropriate)?  
  * Agency level: 1,923 agency-years (128 agencies over FY2008–2025).  
  * Component level master table: 8,139 rows = 1,923 `agency_overall` + 6,191 `component` + 10 `second_entry` + 15 `no_component`.  
  * `other_reasons_03_11.csv`: 13,903 rows. `exemption_statutes_06.csv`: 16,532 rows. Agency-level statute table: 6,307 rows.  
* Does the dataset contain all possible instances or is it a sample (not necessarily random) of instances from a larger set? If the dataset is a sample, then what is the larger set? Is the sample representative of the larger set? If so, please describe how this representativeness was validated/verified. If it is not representative of the larger set, please describe why not (e.g., to cover a more diverse range of instances, because instances were withheld or unavailable).  
  * It contains every annual report published on foia.gov for FY2008–FY2025 at the time of download. It is not a sample. The number of reporting agencies changes by year (71 in FY2008, 122 in FY2024, 118 in FY2025) because foia.gov only has reports for the agencies that filed. FY2025 was still incomplete when we downloaded it (some agencies had not filed yet). Reports before FY2008 are not on foia.gov in this format.  
* What data does each instance consist of? “Raw” data (e.g., unprocessed text or images) or features? In either case, please provide a description.   
  * The numbers as the agency reported them, not derived features. The master table has 8 ID columns (`Fiscal Year`, `Agency`, `Agency Abbreviation`, `Component`, `Component Name`, `Row Type`, `Exclude From Component Sum`, `Exclude Reason`) and 244 data columns covering 31 of the 32 data types: requests received/processed/pending, dispositions, exemptions used, appeals, processing times, fee waivers, staff, costs, backlog, consultations and year-to-year comparisons. Column names start with the data type number, e.g. `26_Backlog__BackloggedRequestQuantity`.  
* Is there any information missing from individual instances? If so, please provide a description, explaining why this information is missing (e.g., because it was unavailable). This does not include intentionally removed information, but might include redacted text.   
  * Yes. A blank usually means the component is not in that data type's table (for example, DOJ reports all its appeals under one office). Data types 24 (Exclusions) and 25 (Proactive Disclosures) are almost entirely blank before FY2017, in the foia.gov API too. In FY2025, 8 agencies have component values for data type 11 but a blank agency total. `N/A` means not applicable, and `0` in day columns usually means there were no such cases.  
* Are there recommended data splits (e.g., training, development/validation, testing)? If so, please provide a description of these splits, explaining the rationale behind them  
  * No. This is descriptive data, not a training set. The one important rule: never sum `agency_overall` rows together with component rows, because that doubles the totals.  
* Are there any errors, sources of noise, or redundancies in the dataset? If so, please provide a description.   
  * Yes, and they come from foia.gov's own data; we kept the numbers as reported and documented them:  
    * Commerce FY2025 "DOC" row copies the agency total; it is flagged `Exclude From Component Sum = yes`.  
    * In 13 agency-years the components do not add up to the agency total (e.g. Veterans Affairs FY2025, GSA FY2016).  
    * N/A is spelled 9 different ways, `<1` means less than one day, 4 counts are negative, one date has a different format.  
    * The same Exemption 3 statute is written in many ways (1,588 different texts; 30 for 26 U.S.C. § 6103).  
    * Agencies sometimes revise last year's numbers in this year's report (data types 29–32 show both).  
    * Full list: [`component_level/README.md`, "Known source issues"](https://github.com/BU-Spark/ds-muckrock-liberation/blob/fa26-dev/fa26/dataset/component_level/README.md).  
* Is the dataset self-contained, or does it link to or otherwise rely on external resources (e.g., websites, tweets, other datasets)? If it links to or relies on external resources,   
  * The CSVs in the repo are self-contained. New years and refreshes depend on foia.gov and its API (api.foia.gov).  
  * Are there guarantees that they will exist, and remain constant, over time;  
    * No. foia.gov is run by the Department of Justice and agencies can revise past reports. We noticed revisions in backlog numbers between years. Page layouts on foia.gov can also change, which breaks the browser download script.  
  * Are there official archival versions of the complete dataset (i.e., including the external resources as they existed at the time the dataset was created)?  
    * foia.gov offers a yearly "All Agency Data set" zip per fiscal year (https://www.foia.gov/foia-dataset-download.html). Our download dates are in the READMEs (component-level API data: October 18–19, 2026).  
  * Are there any restrictions (e.g., licenses, fees) associated with any of the external resources that might apply to a dataset consumer? Please provide descriptions of all external resources and any restrictions associated with them, as well as links or other access points as appropriate.   
    * No fees. The data is U.S. federal government public data. The foia.gov API needs a free api.data.gov key.  
* Does the dataset contain data that might be considered confidential (e.g., data that is protected by legal privilege or by doctor-patient confidentiality, data that includes the content of individuals’ non-public communications)? If so, please provide a description.   
  * No. All data is public and published by the government on foia.gov.  
* Does the dataset contain data that, if viewed directly, might be offensive, insulting, threatening, or might otherwise cause anxiety? If so, please describe why.   
  * No. It is counts, days and dollar amounts, plus short legal text (statute names, case citations, "Other" reasons).  
* Is it possible to identify individuals (i.e., one or more natural persons), either directly or indirectly (i.e., in combination with other data) from the dataset? If so, please describe how.   
  * No. The reports are aggregate numbers per agency and office. The "ten oldest" tables only give dates and days pending, not who made the request.  
* Dataset Snapshot, if there are multiple datasets please include multiple tables for each dataset. 

**Component-level master table** (`component_master_no_03_06_11.csv`)

| Size of dataset | about 14 MB (all 3 component-level CSVs) |
| :---- | :---- |
| Number of instances | 8,139 |
| Number of fields  | 252 (8 ID + 244 data columns) |
| Labeled classes | N/A |
| Number of labels  | N/A |

**Agency-level table** (`FOIA_agency_FY2008-2025.csv`)

| Size of dataset | about 9 MB (raw agency-level CSVs, 576 files) |
| :---- | :---- |
| Number of instances | 1,923 |
| Number of fields  | 247 |
| Labeled classes | N/A |
| Number of labels  | N/A |

**Long tables**

| Table | Instances | Fields |
| :---- | :---- | :---- |
| `component_level/other_reasons_03_11.csv` | 13,903 | 12 |
| `component_level/exemption_statutes_06.csv` | 16,532 | 12 |
| `agency_level/exemption_statutes_FY2008-2025.csv` | 6,307 | |

  
*Collection Process*

* What mechanisms or procedures were used to collect the data (e.g., API, artificially generated, crowdsourced \- paid, crowdsourced \- volunteer, scraped or crawled, survey, forms, or polls, taken from other existing datasets, provided by the client, etc)? How were these mechanisms or procedures validated?  
  * Four ways, all from foia.gov:  
    1. Browser automation (Playwright) on foia.gov's "Create an Annual Report" page, one CSV per data type per year (`fa26/scripts/foia_downloader.py` → `raw_agency_level/`).  
    2. foia.gov's yearly "All Agency Data set" zips, merged by `fa26/scripts/merge_by_year.py` → `agency_level/`.  
    3. Gap fills: 13 tables in the zips are blank, incomplete or mislabeled and were replaced with the single-table downloads; 2 missing agency-years and 56 agency-years of statutes came from the API.  
    4. The foia.gov API annual reports for the component-level tables.  
  * Validation: every component-level cell was checked a second time against the API by separate code (no differences); the agency totals were compared with the agency-level table across all 244 columns (469,204 cells match, 8 differ where the CSV export is blank and the API has a value); FY2024 components were compared with foia.gov's component CSV export (36,466 cells, all match). Each team member also reviewed 8 of the 32 data types by hand during EDA.  
* If the dataset is a sample from a larger set, what was the sampling strategy (e.g., deterministic, probabilistic with specific sampling probabilities)?  
  * Not a sample: all agencies and all years available on foia.gov were collected.  
* Over what timeframe was the data collected? Does this timeframe match the creation timeframe of the data associated with the instances (e.g., recent crawl of old news articles)? If not, please describe the timeframe in which the data associated with the instances was created.   
  * We collected the data in October–November 2026 (component-level API data on October 18–19, 2026; a full re-download and cell-by-cell comparison on November 26, 2026 found no changes). The reports themselves cover fiscal years 2008–2025 and were filed by agencies over 2009–2026, so the collection is later than the data was created.

*Preprocessing/cleaning/labeling* 

* Was any preprocessing/cleaning/labeling of the data done (e.g., discretization or bucketing, tokenization, part-of-speech tagging, SIFT feature extraction, removal of instances, processing of missing values)? If so, please provide a description. If not, you may skip the remaining questions in this section.   
  * Light cleaning only. Numbers are kept as reported (blank, 0, N/A and `<1` are not changed). Spaces around values were trimmed; the "All agencies" total row was left out of the merged agency table; one agency name was made consistent ("U.S. Chemical Safety and Hazard Investigation Board" → "Chemical Safety and Hazard Investigation Board"); the free-text columns of data types 03, 06 and 11 were cleaned (HTML codes, quote styles, line breaks, N/A spellings).  
* Were any transformations applied to the data (e.g., cleaning mismatched values, cleaning missing values, converting data types, data aggregation, dimensionality reduction, joining input sources, redaction or anonymization, etc.)? If so, please provide a description.   
  * Joining: the 32 tables per year were joined into one wide row per agency (and per component) per year. Data types 03/11 reasons and 06 statutes were moved to their own long tables. Row types and the `Exclude From Component Sum` flag were added so components can be summed correctly. No aggregation, redaction or anonymization.  
* Was the “raw” data saved in addition to the preprocessed/cleaned/labeled data (e.g., to support unanticipated future uses)? If so, please provide a link or other access point to the “raw” data, this could be a link to a folder in your GitHub Repo, Spark\! owned Google Drive Folder for this project, or a path on the SCC, etc.  
  * Yes: [`fa26/dataset/raw_agency_level/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/dataset/raw_agency_level) holds foia.gov's CSV exports for every year and data type. The yearly zips are not stored in the repo (they can be downloaded again from foia.gov).  
* Is the code that was used to preprocess/clean the data available? If so, please provide a link to it (e.g., EDA notebook/EDA script in the GitHub repository).   
  * [`fa26/scripts/`](https://github.com/BU-Spark/ds-muckrock-liberation/tree/fa26-dev/fa26/scripts): `foia_downloader.py`, `merge_by_year.py`, `clean_text_03_06_11.py`.  
  * Component-level build from the API: `build_component_tables_from_api.py` and `download_api_annual.py` on branch `fa26_pipeline_dashboard_test` (`fa26/dashboard_v4d/pipeline/`).  
  * Yearly update pipeline: `fa26/pipeline/` on branch `fa26-Jerry`.  
  * Per-agency files (agencies 1–64 and 65–128) and EDA notebooks are on the team members' branches (`fa26-Jingyi`, `fa26-bekaiym`); a full analysis notebook is in `fa26/analysis/` on `fa26-bekaiym`.

*Uses* 

* What tasks has the dataset been used for so far? Please provide a description.   
  * The interactive FOIA dashboard (https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/), the public guide draft, and exploratory analysis of the guiding questions: demand by agency, outcomes, exemptions, backlog and response times, appeals, staff and cost. For example, requests tripled from 560,978 (FY2008) to 1,707,434 (FY2025) and DHS now receives about 60% of all requests.  
* What (other) tasks could the dataset be used for?  
  * Journalism and accountability stories about specific agencies or offices, tracking the effect of policy changes or court decisions on exemption use, forecasting backlog, comparing agencies with similar workloads, and studying Exemption 3 statutes once statute names are grouped.  
* Is there anything about the composition of the dataset or the way it was collected and preprocessed/cleaned/labeled that might impact future uses?   
  * The number of reporting agencies changes over the years, so government-wide totals are not always comparable across years. DHS alone files about 60% of requests, so it drives national trends; show results with and without DHS. The latest year may be incomplete until all agencies file. Medians, averages and days cannot be summed. Agency names and component abbreviations can change between years.  
* Are there tasks for which the dataset should not be used? If so, please provide a description.  
  * It should not be used to judge an individual FOIA officer or requester (there is no person-level data), and the numbers should not be treated as audited; they are what agencies self-report.

*Distribution*

* Based on discussions with the client, what access type should this dataset be given (eg., Internal (Restricted), External Open Access, Other)?  
  * External Open Access. All data is public government data and the dashboard is public.

*Maintenance* 

* If others want to extend/augment/build on/contribute to the dataset, is there a mechanism for them to do so? If so, please provide a description. 
  * Yes. A new fiscal year can be added with the yearly pipeline (`fa26/pipeline/` on `fa26-Jerry`), which checks foia.gov on the 1st and 15th of each month and opens a pull request when the new year is ready. The dashboard is rebuilt from the component table with `fa26/foia_dashboard/pipeline/prep.py`. The agency-level tables can be rebuilt with `merge_by_year.py` (steps in `fa26/dataset/agency_level/README.md`). Contributions go through pull requests into `fa26-dev`.

*Other*

* Is there any other additional information that you would like to provide that has not already been covered in other sections?
  * The client decided to use annual reports only, not quarterly reports, because quarterly reports carry only three numbers (requests received, processed and backlog). When adding a new year, wait until DHS has filed, because without DHS the national numbers change sharply (in a test, FY2025 requests received would show −54% instead of +13.7%).
