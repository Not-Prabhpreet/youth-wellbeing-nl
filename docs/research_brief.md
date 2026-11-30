# Youth Well-being in Newfoundland and Labrador: what public data shows

*Research brief, 30 November 2026. Independent portfolio project using public aggregate data only; not commissioned by or affiliated with Choices for Youth or Becket.*

## Purpose

To describe, for a non-technical nonprofit evaluation team, how youth employment, education participation and economic vulnerability in Newfoundland and Labrador (NL) have changed, how NL compares with Canada and the other Atlantic provinces, and what public data can and cannot say about youth housing instability and access to integrated support services. Population trends here do not measure the impact of any program.

## Method

Four official tables were downloaded unchanged (StatCan 37-10-0196-01, 14-10-0327-01, 11-10-0135-01; CIHI indicator 885) and cleaned with a Python pipeline that keeps published age and gender labels, quality flags and suppressed values (left blank, never zero). National shelter and Point-in-Time figures were transcribed with citations as context. 22 automated checks cover keys, ranges, coverage and flags, and a sample of 36 values was reconciled against StatCan's Web Data Service with no mismatches. Gaps are percentage points (pts) between rates with the same definition, period, age band and gender; no rates are averaged across provinces or overlapping ages. NEET gaps are tested with StatCan's standard errors (95%); labour force gaps are described only, because that table publishes no standard errors.

## Findings

**F1. NL's NEET rate is still above Canada's, but the gap is smaller than before the pandemic.** In January-March 2026, 15% of NL youth aged 15 to 29 were not in employment, education or training, against 12% nationally: a gap of +3 pts (95% interval +1.0 to +5.0). In 2019 the gap was +6 pts (17% vs 11%). NL was above Canada in 12 of 12 years since 2015. The difference is largest at ages 20 to 24 (21% vs 12%), the only published age band where it is outside sampling error this year.

*Caveat:* NL's own change since 2019 (-2 pts) is within sampling error. Rates are rounded to whole percents and cover January-March only, so they miss summer work. *Source:* StatCan 37-10-0196-01.

**F2. Young men in NL are more often NEET than young women, in every year since 2015.** In January-March 2026, 17% of young men+ and 13% of young women+ (15 to 29) in NL were NEET. Men+ were higher in 12 of 12 years. The youth unemployment rate shows the same direction in 2025: 18.2% for men+ and 14.5% for women+ aged 15 to 24.

*Caveat:* The 2026 NEET gender gap (+4 pts) is outside sampling error at the 95% level. Gender categories are StatCan's Men+ and Women+ (non-binary people are distributed into these two groups for confidentiality). *Source:* StatCan 37-10-0196-01; 14-10-0327-01.

**F3. NL youth unemployment is high, but the gap with Canada narrowed mainly because Canada's rate rose.** Youth unemployment (15 to 24) in NL was 16.4% in 2025 vs 13.8% in Canada (+2.6 pts). In 2019 it was 17.6% vs 10.7% (+6.9 pts). Since then NL changed by -1.2 pts and Canada by +3.1 pts. Teen (15 to 19) unemployment in NL was 23.2% (19.5% nationally).

*Caveat:* This annual table publishes no standard errors, so the gap is described, not tested. Unemployment counts only people looking for work; it is a different measure from NEET. *Source:* StatCan 14-10-0327-01.

**F4. Poverty among NL children and among people living outside a family rose after 2021.** Under the official poverty line (MBM 2023 base), NL children under 18 went from 6.4% in 2020 to a peak of 14.2% in 2023 and 11.2% in 2024 (Canada 11.5%). For people under 65 not living in an economic family, a group that includes many young adults living alone or with roommates, the NL rate was 35.5% in 2024 (Canada 33.3%), the highest of the four Atlantic provinces.

*Caveat:* No youth age band is published, so this is context, not a youth poverty rate. NL child estimates carry quality flag D ('acceptable') and earlier years E ('use with caution'). 2020-2021 were lowered by temporary pandemic benefits. *Source:* StatCan 11-10-0135-01.

**F5. Integrated Youth Services reached about 0.8% of NL youth aged 12 to 25 in 2025-2026.** CIHI reports 619 NL youth served through IYS in 2025-2026 (767 per 100,000 youth aged 12 to 25; Canada 833), with 18,552 visits (about 30 per youth served). The rate was highest at ages 18 to 21 (904 per 100,000).

*Caveat:* Use of services is not need, quality or outcome. NL coverage was partial in 2022-2023 and 2023-2024, CIHI warns that reporting practices changed in 2024-2025 and 2025-2026, and the Canada figure covers only the 8 reporting provinces. *Source:* CIHI indicator 885 (data file, October 2026 release).

## Follow-up research questions

- Which NEET youth in NL are looking for work and which are outside the labour force (caregiving, illness or disability, discouragement), and does that mix differ by region of the province?
- Is the gap concentrated in particular ages (e.g. 25 to 29) or education levels, and what do young men in NL report as reasons for not working or studying?
- Is the recent rise in NL teen unemployment linked to fewer entry-level or seasonal jobs, and is it visible in monthly LFS data for 2026?
- Can a custom CIS tabulation for ages 18 to 29 in NL be requested to measure young-adult poverty directly?
- How does IYS reach vary by region within NL, and what share of youth who need mental health or substance use support reach any service?

## Limitations and data gaps

- **Youth poverty:** the annual low-income table has no youth age band (closest: under 18, 18 to 64), and NL estimates carry quality flags C to E.
- **Housing instability:** no NL youth homelessness estimate is published in the federal shelter or Point-in-Time snapshots. Nationally, youth were 10.7% of shelter users in 2025 and 44% of Point-in-Time respondents first became homeless before 25, but hidden homelessness (couch surfing), common among youth, is largely missed by both methods.
- **Services:** CIHI counts service use, not need, quality or outcomes; NL coverage was partial before 2024-2025 and reporting practices changed after. The Canada rate covers 8 reporting provinces only.
- **Timing and precision:** NEET rates are January-March averages rounded to whole percents; small provinces have wide sampling error.
- **Aggregate data:** none of these figures describe individuals or show causes.

## References

- Statistics Canada. Table 37-10-0196-01, Percentage of 15- to 29-year-olds in education and not in education by labour force status... (retrieved 30 Nov 2026). https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710019601
- Statistics Canada. Table 14-10-0327-01, Labour force characteristics by gender and detailed age group, annual. https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410032701
- Statistics Canada. Table 11-10-0135-01, Low income statistics by age, gender and economic family type. https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1110013501
- Canadian Institute for Health Information. Youth age 12 to 25 who accessed Integrated Youth Services (indicator data file, Oct 2026). https://www.cihi.ca/en/indicators/youth-age-12-to-25-who-accessed-integrated-youth-services-for-mental-health-substance-use-and-well
- Housing, Infrastructure and Communities Canada. Homelessness data snapshot: The National Shelter Study 2025 Update. https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/data-shelter-2025-donnees-refuge-eng.html
- Housing, Infrastructure and Communities Canada. Homelessness Data Snapshot: Youth homelessness in Canada. https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/youth-homelessness-2024-itinerance-jeunes-eng.html
