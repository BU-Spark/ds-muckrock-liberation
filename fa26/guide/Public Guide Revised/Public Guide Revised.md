# How we built a dashboard to explore FOIA annual reports and what we found

**By Bekaiym Bekturganova, Tianqi Sun, Jerry Joseph, Jingyi Liang**

Every year, federal agencies report how many Freedom of Information Act (FOIA) requests they receive, how long they take to respond and how those requests end. MuckRock’s Data Liberation Project and Boston University’s BU Spark! program brought those figures together in a public dashboard covering fiscal years 2008 through 2025. Readers can explore trends across the federal government or follow one office over time without downloading and combining the annual reports themselves.

## Where the data comes from

The guide draws on federal agencies' annual FOIA reports collected by FOIA.gov, together with charts and analyses from the dashboard project. Data are reported by fiscal year: a federal fiscal year begins on October 1 of the preceding calendar year and ends on September 30 of the named year.

The figures and accompanying text identify the years, agencies, and measures being compared. Government-wide totals, individual agencies, and agency components represent different levels of reporting. Reporting coverage and completeness vary over time, which can also affect national totals.

The dataset covers 18 fiscal years, from 2008 through 2025, and 128 agencies that reported in at least one year. In GitHub, the component master table brings together agency totals and separate rows for their reporting offices, called components. Two companion tables preserve the more detailed information: one pairs agencies’ descriptions of “other” request and appeal closures with their counts, while the other lists the statutes cited under Exemption 3 and their counts.

## Backlogs, rejections and staffing

Readers can enter the dashboard through six questions drawn from the project brief, without having to know which table holds the answer. Four questions follow what agencies report about requests: how many come in and get processed, how long a response takes, how cases close and what happens on appeal. Two others put that work in context. One tracks staffing, spending and backlogs over time. The other compares the year-end backlog with the number of new requests received that year. Each view lets readers move from federal totals to an agency or one of its reporting offices.

![Dashboard overview](structure_assets/figure_1.png)

[Explore the FOIA Dashboard](https://crazythursv50.github.io/DS701-Muckrock-Foia-project-dashboard/)

Three findings help put these questions in context: how much overdue work remains, what happens when requests close, and how incoming work compares with staffing.

### Backlogs grew while incoming requests grew even faster

At the end of FY2025, agencies reported 339,759 backlogged requests, up from 130,535 in FY2008—about 2.6 times as many. Over the same period, annual requests received rose from 560,978 to 1,707,434, or about 3.04 times as many. Backlog means overdue requests still open at year-end, including requests received in earlier years.

![Requests received and year-end backlog, FY2008–FY2025.](structure_assets/figure_2.png)

*Figure 1. Backlog and requests received. Source: final FOIA Dashboard, Question 6; all reporting agencies, FY2008–FY2025.*

The blue line shows incoming requests; the purple line shows year-end backlog. Both grew, but intake grew faster. Consequently, backlog as a share of annual intake fell from 23.3% to 19.9%, even though the number of overdue requests increased. For requesters, checking both measures gives a clearer picture of an agency’s outstanding workload than the ratio alone.

### Fewer closed requests ended in a full release

Full grants fell from 41.6% of reported closures in FY2008 to 9.5% in FY2025, while partial grants rose from 17.8% to 37.7%. Full denials based on exemptions accounted for 3.2% in FY2025; a further 29.7% ended with no records found. These outcomes describe different reasons a requester may receive all, some, or none of the records sought.

![Legend for request outcomes.](structure_assets/figure_3.png)

![Shares of request outcomes, FY2008–FY2025.](structure_assets/figure_4.png)

*Figure 2. What happened to processed requests. Source: final FOIA Dashboard, Question 4; all reporting agencies, FY2008–FY2025.*

Each annual bar totals 100%. Follow the blue segment for full grants and the purple segment for partial grants; green marks full denials based on exemptions and yellow marks no records found. A lower full-grant share does not mean every remaining request was rejected. For someone seeking records, the outcome categories reveal more than a processing total: they distinguish a release from a closure without records.

### Incoming workloads grew faster than staffing

Requests received per full-time equivalent rose from about 172 in FY2008 to 354 in FY2025. Backlogged requests per FTE also increased, from 40.1 to 70.4. FTE measures staff effort: two people each contributing half of a full-time workload together represent one FTE.

![Requests received and year-end backlog per full-time equivalent, FY2008–FY2025.](structure_assets/figure_5.png)

*Figure 3. Requests received and backlog per FOIA staff member. Source: final FOIA Dashboard, Question 3, with “Per FOIA staff member” selected; all reporting agencies, FY2008–FY2025.*

Compare the blue bars for incoming work and the purple bars for backlog across years. By FY2025, each reported FTE corresponded to roughly twice as many incoming requests as in FY2008. The finding points to greater workload pressure even though total staffing increased over the period. It helps explain why staffing levels should be read alongside the volume of work an agency receives.

## Caveats and limitations

**What the numbers measure.** Processing a request means closing it, which may involve releasing all or some records, finding no records, or closing it for another reason. To understand what requesters received, look at the outcome categories alongside processing totals.

**How to make comparisons.** Agencies differ in request volume, complexity, records sought, and responsibilities. Agency totals already include their reporting components, so the two should not be added together. Reporting coverage also changes over time; for a consistent comparison, the dashboard offers a view of the 70 agencies that reported in all 18 years.

**What the patterns can tell us.** Changes in staffing, costs, and backlogs show relationships, but do not by themselves establish cause and effect. Incoming request volumes, task complexity, and workflows can also influence these trends.
