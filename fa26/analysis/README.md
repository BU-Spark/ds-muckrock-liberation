# FOIA analysis, FY2008–FY2025

A full analysis of every federal agency's FOIA annual report from FY2008 to FY2025, built on the team's component-level master table
(`fa26/dataset/component_level/component_master_no_03_06_11.csv`, 8,139 rows × 252 columns, from the foia.gov API).

Author: Bekaiym Bekturganova

## Files

| File | What it is |
|---|---|
| `foia_comprehensive_analysis.ipynb` | The analysis: code, tables and 12 charts, with all outputs saved (opens directly on GitHub) |
| `README.md` | This summary |

## How to run

```bash
pip install pandas numpy matplotlib scikit-learn jupyter
cd fa26/analysis
jupyter notebook foia_comprehensive_analysis.ipynb
```

The notebook reads `../dataset/component_level/component_master_no_03_06_11.csv`, so it runs from `fa26/analysis/` with the dataset included on the integration branch.

## What is analysed

| # | Section | Main measures |
|---|---|---|
| 0 | Data and completeness | rows by type, agencies and components per year, share of agencies reporting each of the 31 data types |
| 1 | Demand | requests received / processed / pending, growth rate, concentration (HHI, top-5 share), DHS share |
| 2 | Outcomes | full grant, partial grant, exemption denial, no records and other outcomes; full-grant rate with and without DHS; change by agency |
| 3 | Exemptions | use of each of the 14 exemptions, privacy share, exemptions per withholding decision |
| 4 | Backlog and timeliness | backlog by agency, months of backlog, share of simple and complex requests answered within 20 days, median days |
| 5 | Appeals | appeals per 1,000 processed requests, share of appeals won by the requester, appeal backlog |
| 6 | Resources | FOIA staff, total and litigation cost, cost per request, requests per staff, workload vs backlog (Spearman) |
| 7 | Expedited processing, fee waivers, proactive disclosure | grant rates over time |
| 8 | Agency profiles | k-means clustering of agencies (FY2021–25) on six standardised measures |
| 9 | Components | the largest offices nationally and inside Homeland Security |
| 10 | Data quality | request-flow identity and component vs agency totals |

## Key findings

1. **Demand tripled; Homeland Security drives it.** Requests rose from 560,978 (FY2008) to 1,707,434 (FY2025), 6.8% a year. DHS grew 14.1% a year vs 2.5% for all other agencies and now receives **59.7%** of all requests (19.4% in FY2008). USCIS alone receives 34.6% of all federal FOIA requests; the 12 largest components receive 79%.
2. **Full releases collapsed, and not only at DHS.** The full-grant rate fell from **41.6% to 9.5%** of processed requests. Without DHS it still fell from 48.7% to 20.7%, and 24 of 28 large agencies grant fewer full releases than in FY2008–10 (NLRB 81% → 12%, SSA 92% → 45%, State 32% → 2%). "No records" responses doubled, from 15% to 30%.
3. **The backlog is at a record.** 339,759 backlogged requests in FY2025, 4.9× the FY2010 low; DHS holds half. Seven agencies with at least 500 requests a year have a backlog larger than a full year of their output (OMB: 82 months).
4. **Complex requests got slower.** The share of complex requests answered within the 20-day legal limit fell from 58% to 23%.
5. **Privacy drives withholding.** Exemptions 6 and 7(C) went from 44% to 61% of all exemption uses; with 7(E) they are 85%. Exemption 2 nearly vanished after *Milner v. Department of the Navy* (2011).
6. **Appeals are rare but often succeed.** About 17 appeals per 1,000 processed requests, yet 47% of appeals decided on the merits win at least partly for the requester.
7. **Capacity lagged demand.** FOIA staff grew 48% (3,255 → 4,824) while requests grew 204%. Litigation rose from 5.0% to 7.7% of FOIA spending; fees cover 0.4% of costs. Expedited processing is granted in only 6.5% of cases (47% in FY2008).
8. **Complexity, not headcount, explains backlogs.** Workload per staff member is *negatively* correlated with backlog (Spearman ρ = −0.58). Clustering finds four agency profiles: mass processors (DHS, VA, NARA, EEOC), large departments (Justice, Defense, HHS, ...), efficient mid-size agencies (Labor, Treasury, SEC, USPS, ...) and a slow, costly group (State, Interior, EPA, Education, CIA, Commerce) with the biggest backlogs relative to intake (~36 per 100 requests) and ~$3,200 per processed request.

## Method notes

- Agency Overall rows are used for agency and national totals, component rows only for component analysis (never both, as the dataset README says). The Commerce FY2025 "DOC" row is excluded.
- `<1` day is read as 0.5 days; N/A spellings and blanks are missing values. Dollar amounts are nominal.
- Numbers are as reported to foia.gov and can be revised in later annual reports.
