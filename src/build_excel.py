"""Step 7: Excel indicator dictionary (docs/indicator_dictionary.xlsx).

One row per indicator: definition, numerator, denominator, unit, source table, geography,
age/gender groups, periods actually present in the processed data, frequency, quality flags,
limitations and refresh method. A second sheet holds the source manifest, a third the
validation results.
"""
import csv

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from config import DOCS_DIR, META_DIR, PROCESSED_DIR

REFRESH = "python run_all.py (re-downloads with python src/acquire.py --refresh)"


def span(df, col="year"):
    v = df[col].dropna()
    return f"{v.min()} to {v.max()}" if len(v) else ""


def rows():
    neet, lab, li, iys = (pd.read_csv(PROCESSED_DIR / f) for f in
                          ("fact_neet.csv", "fact_labour.csv", "fact_low_income.csv", "fact_iys.csv"))
    nt = neet[neet["value_pct"].notna()]
    geo = "NL, PE, NS, NB, QC, ON, MB, SK, AB, BC, Canada (Canada excludes territories)"
    out = [
        ["NEET", "NEET rate", "Share of the age group not employed and not in education or training (official StatCan / "
         "Pan-Canadian Education Indicators definition).", "Youth not employed and not in formal education",
         "All youth in the age group", "Percent of population (whole %)", "StatCan 37-10-0196-01 (A)", geo,
         "15 to 29, 15 to 19, 15 to 24, 18 to 24, 20 to 24, 25 to 29; Total, Men+, Women+", span(nt),
         "Annual (January-March average for provinces)", "Status x / F / .. kept blank; standard error published",
         "Rounded to whole percent; Q1 only, misses summer work; small provinces have wide sampling error.", REFRESH],
        ["NEET_UNEMP / NEET_NILF", "NEET components", "NEET youth split into unemployed (looking for work) and not in "
         "the labour force.", "NEET youth by labour force status", "All youth in the age group", "Percent of population",
         "StatCan 37-10-0196-01 (A)", geo, "As NEET", span(nt), "Annual (Jan-Mar)", "As NEET",
         "Components add to the NEET sub-total within 1 pt rounding (checked).", REFRESH],
        ["UR", "Unemployment rate", "Unemployed people as a share of the labour force.", "Unemployed",
         "Labour force (employed + unemployed)", "Percent", "StatCan 14-10-0327-01 (B)", geo,
         "15 to 24, 15 to 19, 20 to 24, 25 to 29, 25 to 54, 15+; Total, Men+, Women+", span(lab), "Annual average",
         "Suppressed below 500 persons in NL (x)", "No standard errors in this table; gaps described, not tested.", REFRESH],
        ["ER", "Employment rate", "Employed people as a share of the population.", "Employed", "Population 15+ in group",
         "Percent", "StatCan 14-10-0327-01 (B)", geo, "As UR", span(lab), "Annual average", "As UR", "As UR", REFRESH],
        ["PR", "Participation rate", "Labour force as a share of the population.", "Labour force", "Population in group",
         "Percent", "StatCan 14-10-0327-01 (B)", geo, "As UR", span(lab), "Annual average", "As UR", "As UR", REFRESH],
        ["POV_MBM23", "Poverty rate (Official Poverty Line)", "Share of persons whose disposable family income is below "
         "the Market Basket Measure threshold, 2023 base.", "Persons below MBM", "All persons in the group",
         "Percent of persons", "StatCan 11-10-0135-01 (C)", geo,
         "All persons; under 18; 18 to 64; Men+/Women+ 18 to 64; non-seniors not in an economic family",
         span(li[li["income_line"] == "Market basket measure, 2023 base"]), "Annual (reference year)",
         "Quality A-E by coefficient of variation; F = too unreliable (blank)",
         "No youth age band published. 2020-2021 lowered by pandemic benefits. Not a homelessness measure.", REFRESH],
        ["POV_MBM18", "Poverty rate, MBM 2018 base", "As above with the 2018-base basket. Kept as a separate series; "
         "never joined to the 2023 base.", "Persons below MBM (2018 base)", "All persons in the group", "Percent",
         "StatCan 11-10-0135-01 (C)", geo, "As POV_MBM23",
         span(li[li["income_line"] == "Market basket measure, 2018 base"]), "Annual", "As POV_MBM23",
         "Different threshold from the 2023 base; do not compare levels across bases.", REFRESH],
        ["LIM_AT", "Low income measure, after tax", "Share below 50% of adjusted median household income (relative "
         "measure). Kept separate from MBM.", "Persons below LIM-AT", "All persons in the group", "Percent",
         "StatCan 11-10-0135-01 (C)", geo, "As POV_MBM23", span(li[li["income_line"] == "Low income measure after tax"]),
         "Annual", "As POV_MBM23", "Relative measure; not the official poverty line.", REFRESH],
        ["IYS_RATE", "Youth accessing Integrated Youth Services", "Youth aged 12 to 25 who accessed mental health, "
         "substance use and well-being support through a provincial/territorial IYS network, per 100,000 youth.",
         "Unique youth served by IYS sites", "Youth population aged 12 to 25 (as published by CIHI)", "Rate per 100,000",
         "CIHI indicator 885 (G)", "Reporting provinces/territories; Canada = reporting jurisdictions only",
         "12 to 25; age groups 12-14, 15-17, 18-21, 22-25; gender identity counts", span(iys, "fiscal_year"),
         "Fiscal year (April-March)", "Data coverage complete/partial; suppressed small counts",
         "Use is not need, quality or outcome. Reporting practices changed 2024-2026. NL network = Becket.", REFRESH],
        ["SHELTER_CTX", "Shelter and youth homelessness context", "Emergency shelter users and Point-in-Time Count "
         "findings, national only.", "Varies by measure (see data/metadata/context_housing.csv)", "Varies",
         "Persons / percent / per 10,000 / days", "HICC National Shelter Study 2025 (E); Youth homelessness snapshot (F)",
         "Canada only (no NL estimate published)", "13 to 24; 15-19, 20-24, 25-29 for shelter rates", "2015 to 2025",
         "Annual (shelter); 2020-2022 (PiT)", "None published",
         "Transcribed from text tables; excludes DV shelters, transitional housing, hidden homelessness.",
         "Manual: update data/metadata/context_housing.csv from the source pages"],
    ]
    return out


HEAD = ["Indicator ID", "Name", "Definition", "Numerator", "Denominator", "Unit", "Source / table", "Geography",
        "Age / gender groups", "Periods in data", "Frequency", "Quality flags", "Limitations", "Refresh method"]


def sheet(ws, head, data, widths):
    ws.append(head)
    for r in data:
        ws.append(r)
    fill = PatternFill("solid", fgColor="1F3A5F")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fill
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "Indicators"
    sheet(ws, HEAD, rows(), [14, 24, 44, 26, 26, 16, 24, 26, 30, 16, 18, 26, 44, 26])
    with open(META_DIR / "source_manifest.csv", encoding="utf-8") as fh:
        man = list(csv.reader(fh))
    sheet(wb.create_sheet("Sources"), man[0], man[1:], [8, 22, 16, 40, 40, 40, 20, 16, 10, 20, 40, 44, 14])
    with open(META_DIR / "validation_results.csv", encoding="utf-8") as fh:
        val = list(csv.reader(fh))
    sheet(wb.create_sheet("Validation"), val[0], val[1:], [70, 10, 80])
    DOCS_DIR.mkdir(exist_ok=True)
    wb.save(DOCS_DIR / "indicator_dictionary.xlsx")
    print(f"  docs/indicator_dictionary.xlsx: {len(rows())} indicators, {len(man) - 1} sources, {len(val) - 1} checks")


if __name__ == "__main__":
    main()
