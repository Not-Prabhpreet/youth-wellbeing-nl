# Youth Well-being in Newfoundland and Labrador

A look at public statistics on young people in Newfoundland and Labrador (NL): work, school, low income and use of Integrated Youth Services, compared with Canada and the other Atlantic provinces. Built for a non-technical nonprofit data and evaluation audience.

**Live Power BI dashboard:** [open it in your browser](https://app.powerbi.com/view?r=eyJrIjoiZTMyYjUwNTAtNmM4Ni00OTdjLWIwYmQtNDFjN2UxNTk5YjYwIiwidCI6IjE0NmY1MTZlLTg0YTctNGJjOC05ZjVhLTA0Y2I5ZDk4MDkxZCJ9) (no sign-in needed).

Research brief: [docs/research_brief.pdf](docs/research_brief.pdf) ([markdown](docs/research_brief.md)). Dashboard as a PDF: [powerbi/YouthWellbeingNL.pdf](powerbi/YouthWellbeingNL.pdf). Indicator dictionary: [docs/indicator_dictionary.xlsx](docs/indicator_dictionary.xlsx).

This is an independent portfolio project. It uses public aggregate data only and is not affiliated with Choices for Youth or Becket. Nothing here measures any program's impact.

## Headline numbers

| Indicator | NL | Canada | Period |
|---|---|---|---|
| NEET rate, 15 to 29 | 15% | 12% | January-March 2026 |
| Unemployment rate, 15 to 24 | 16.4% | 13.8% | 2025 annual average |
| Children under 18 below the poverty line (MBM 2023 base) | 11.2% | 11.5% | 2024 |
| Youth 12 to 25 using Integrated Youth Services, per 100,000 | 767 | 833 | fiscal 2025-2026 |

Each indicator keeps its own latest period; nothing is forced onto a common year.

## Findings

1. **NL's NEET rate is still above Canada's, but the gap is smaller than before the pandemic.** In January-March 2026, 15% of NL youth aged 15 to 29 were not in employment, education or training, against 12% nationally: a gap of +3 pts (95% interval +1.0 to +5.0). In 2019 the gap was +6 pts (17% vs 11%). NL was above Canada in 12 of 12 years since 2015. The difference is largest at ages 20 to 24 (21% vs 12%), the only published age band where it is outside sampling error this year. *Caveat:* NL's own change since 2019 (-2 pts) is within sampling error. Rates are rounded to whole percents and cover January-March only, so they miss summer work.

2. **Young men in NL are more often NEET than young women, in every year since 2015.** In January-March 2026, 17% of young men+ and 13% of young women+ (15 to 29) in NL were NEET. Men+ were higher in 12 of 12 years. The youth unemployment rate shows the same direction in 2025: 18.2% for men+ and 14.5% for women+ aged 15 to 24. *Caveat:* The 2026 NEET gender gap (+4 pts) is outside sampling error at the 95% level. Gender categories are StatCan's Men+ and Women+ (non-binary people are distributed into these two groups for confidentiality).

3. **NL youth unemployment is high, but the gap with Canada narrowed mainly because Canada's rate rose.** Youth unemployment (15 to 24) in NL was 16.4% in 2025 vs 13.8% in Canada (+2.6 pts). In 2019 it was 17.6% vs 10.7% (+6.9 pts). Since then NL changed by -1.2 pts and Canada by +3.1 pts. Teen (15 to 19) unemployment in NL was 23.2% (19.5% nationally). *Caveat:* This annual table publishes no standard errors, so the gap is described, not tested. Unemployment counts only people looking for work; it is a different measure from NEET.

4. **Poverty among NL children and among people living outside a family rose after 2021.** Under the official poverty line (MBM 2023 base), NL children under 18 went from 6.4% in 2020 to a peak of 14.2% in 2023 and 11.2% in 2024 (Canada 11.5%). For people under 65 not living in an economic family, a group that includes many young adults living alone or with roommates, the NL rate was 35.5% in 2024 (Canada 33.3%), the highest of the four Atlantic provinces. *Caveat:* No youth age band is published, so this is context, not a youth poverty rate. NL child estimates carry quality flag D ('acceptable') and earlier years E ('use with caution'). 2020-2021 were lowered by temporary pandemic benefits.

5. **Integrated Youth Services reached about 0.8% of NL youth aged 12 to 25 in 2025-2026.** CIHI reports 619 NL youth served through IYS in 2025-2026 (767 per 100,000 youth aged 12 to 25; Canada 833), with 18,552 visits (about 30 per youth served). The rate was highest at ages 18 to 21 (904 per 100,000). *Caveat:* Use of services is not need, quality or outcome. NL coverage was partial in 2022-2023 and 2023-2024, CIHI warns that reporting practices changed in 2024-2025 and 2025-2026, and the Canada figure covers only the 8 reporting provinces.

![NEET trend](docs/figures/neet_trend.png)

## Dashboard

Five pages: Overview, Employment & Education, Housing & Economic Vulnerability, Access to Support Services, Data & Methods. Slicers (age group, gender, population group) only filter the visuals they are compatible with.

![Overview](powerbi/screenshots/01_overview.png)

![Employment Education](powerbi/screenshots/02_employment_education.png)

![Housing Economic Vulnerability](powerbi/screenshots/03_housing_economic_vulnerability.png)

![Access To Support Services](powerbi/screenshots/04_access_to_support_services.png)

![Data Methods](powerbi/screenshots/05_data_methods.png)

## Data

| ID | Source | Used for |
|---|---|---|
| A | StatCan 37-10-0196-01 (Labour Force Survey) | NEET rates with standard errors |
| B | StatCan 14-10-0327-01 (Labour Force Survey) | Youth unemployment, employment and participation rates |
| C | StatCan 11-10-0135-01 (Canadian Income Survey) | Poverty (MBM 2023 base); 2018 base and LIM-AT kept separate |
| G | CIHI indicator 885 | Integrated Youth Services access |
| E, F | Housing, Infrastructure and Communities Canada | National shelter and Point-in-Time context (no NL figure) |
| D | StatCan 98-10-0113-01 (Census) | Reviewed, not used (see decision log) |

Full manifest with URLs, retrieval dates, licences and SHA-256 checksums: [data/metadata/source_manifest.csv](data/metadata/source_manifest.csv). Raw downloads are not committed; `src/acquire.py` fetches them. Statistics Canada data are used under the Statistics Canada Open Licence; CIHI figures are reproduced as published with attribution.

## Running it

```powershell
pip install -r requirements.txt jsonschema pythonnet
python run_all.py
```

`run_all.py` downloads anything missing, cleans the tables, runs the validation checks (including a reconciliation against StatCan's Web Data Service), recomputes the findings, rebuilds the Excel dictionary, this README and the brief, and regenerates the Power BI project. To refresh with newer releases, run `python src/acquire.py --refresh` first.

To work on the dashboard, open `powerbi/YouthWellbeingNL.pbip` in Power BI Desktop and refresh. The model reads the CSVs in `data/processed/` through one parameter, `DataFolder`, which `run_all.py` points at your clone. With Desktop open, `python src/check_powerbi.py` refreshes the model, runs every visual's query and compares the DAX measures with the pandas results.

Tests: `python -m pytest`.

## Data model

One fact table per source (NEET, Labour, Low Income, IYS), each joined many-to-one to a shared Geography dimension. Housing Context, Findings and Sources stand alone. There is no shared period or age dimension: calendar years, January-March averages and fiscal years stay separate, and each source keeps its own age and gender labels.

## DAX measures

Every rate measure returns BLANK unless exactly one published row is in context, so a rate is never summed or averaged by accident. Each source has the same family of measures:

| Measure | What it does |
|---|---|
| `NEET %`, `Labour Rate`, `Low Income %`, `IYS Rate per 100k` | Selected value: `IF(COUNTROWS(fact) = 1, MAX(value))` |
| `... Latest`, `... Latest Period` | Value at the latest period with a published value |
| `... Canada`, `... Latest Canada` | Same selection with Geography set to Canada |
| `... Gap vs Canada (pts)`, `... Latest Gap (pts)` | Selected minus Canada, BLANK if either side is missing |
| `... Prior Period`, `... Change vs Prior (pts)` | Previous period and change in percentage points |
| `NEET 2019 %`, `NEET Change since 2019 (pts)` | Pre-pandemic baseline and change |
| `NEET 95% Margin`, `NEET Gap Significant` | Uses StatCan standard errors; no significance claimed elsewhere |
| `Low Income Quality Flag`, `IYS Coverage` | Carry the publisher's quality notes into visuals |

The full definitions are in `powerbi/YouthWellbeingNL.SemanticModel/definition/tables/Metrics.tmdl`.

## Publication

The report is published from Power BI Desktop to the Power BI service and shared with Publish to web, so anyone can view it without signing in. It is a snapshot of the processed data at publish time; the service does not refresh it (the source is local CSV). To update: run the pipeline, open the .pbip, refresh, save as .pbix and publish again (the public link stays the same).

## Decision log

- **Started from the three core StatCan tables** and added CIHI and housing only after checking they were usable.
- **MBM 2023 base as the poverty line**, available 2020 onward; the 2018 base and LIM-AT are kept as separate series rather than spliced.
- **No youth poverty rate.** The table has no youth band, so under 18, 18 to 64 and people under 65 outside an economic family are shown as context instead of building one.
- **Census snapshot (98-10-0113-01) not used:** a 1.9 GB file for a 2020 income year distorted by pandemic benefits, which would not compare with the annual series.
- **Housing is national context only.** Neither federal source publishes an NL youth figure; none is inferred.
- **NEET differences tested with published standard errors; labour force differences described only.**
- **Slicers scoped to compatible visuals** (NEET slicers drive NEET visuals, labour slicers drive labour visuals) rather than one global age or year filter.
- **No composite well-being score, models or synthetic data**, per the brief.

## Known limitations

- NEET rates are whole-percent January-March estimates; small provinces have wide sampling error.
- The annual labour force table has no standard errors.
- CIHI reporting practices changed in 2024-2026, and NL coverage was partial before 2024-2025.
- The public report does not refresh on its own; it is re-published after each pipeline run.

## Repository layout

```
data/raw/          downloads (not committed)      data/processed/  tidy facts, metrics.json
data/metadata/     source manifest, validation results, transcribed housing context
src/               pipeline steps                  tests/           pytest checks
powerbi/           PBIP project, .pbix, PDF, screenshots
docs/              research brief, indicator dictionary, figures
```
