"""Step 8: README.md and docs/research_brief.md, rendered from metrics.json so every number
in the docs matches the pipeline. The brief is also printed to docs/research_brief.pdf with
Microsoft Edge (headless) when Edge is installed.
"""
import html
import json
import re
import subprocess
from pathlib import Path

from config import DOCS_DIR, METRICS_JSON, POWERBI_DIR, ROOT

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def links():
    p = POWERBI_DIR / "live_links.json"
    return json.loads(p.read_text()) if p.exists() else {}


def brief(M):
    n, lb, li, iy, h = M["neet"], M["labour"], M["low_income"], M["iys"], M["housing"]
    L = [
        "# Youth Well-being in Newfoundland and Labrador: what public data shows",
        "",
        f"*Research brief, {M.get('generated', '30 November 2026')}. Independent portfolio project using public aggregate "
        "data only; not commissioned by or affiliated with Choices for Youth or Becket.*",
        "",
        "## Purpose",
        "",
        "To describe, for a non-technical nonprofit evaluation team, how youth employment, education participation and "
        "economic vulnerability in Newfoundland and Labrador (NL) have changed, how NL compares with Canada and the other "
        "Atlantic provinces, and what public data can and cannot say about youth housing instability and access to "
        "integrated support services. Population trends here do not measure the impact of any program.",
        "",
        "## Method",
        "",
        "Four official tables were downloaded unchanged (StatCan 37-10-0196-01, 14-10-0327-01, 11-10-0135-01; CIHI "
        "indicator 885) and cleaned with a Python pipeline that keeps published age and gender labels, quality flags and "
        "suppressed values (left blank, never zero). National shelter and Point-in-Time figures were transcribed with "
        "citations as context. 22 automated checks cover keys, ranges, coverage and flags, and a sample of 36 values was "
        "reconciled against StatCan's Web Data Service with no mismatches. Gaps are percentage points (pts) between rates "
        "with the same definition, period, age band and gender; no rates are averaged across provinces or overlapping "
        "ages. NEET gaps are tested with StatCan's standard errors (95%); labour force gaps are described only, because "
        "that table publishes no standard errors.",
        "",
        "## Findings",
        "",
    ]
    for f in M["findings"]:
        L += [f"**{f['id']}. {f['title']}.** {f['text']}", "",
              f"*Caveat:* {f['caveat']} *Source:* {f['source']}.", ""]
    L += [
        "## Follow-up research questions",
        "",
    ]
    for f in M["findings"]:
        L.append(f"- {f['follow_up']}")
    L += [
        "",
        "## Limitations and data gaps",
        "",
        f"- **Youth poverty:** the annual low-income table has no youth age band (closest: under 18, 18 to 64), and NL "
        f"estimates carry quality flags C to E.",
        f"- **Housing instability:** no NL youth homelessness estimate is published in the federal shelter or "
        f"Point-in-Time snapshots. Nationally, youth were {h['youth_share_2025']}% of shelter users in 2025 and "
        f"{h['pit_first_before_25']}% of Point-in-Time respondents first became homeless before 25, but hidden "
        "homelessness (couch surfing), common among youth, is largely missed by both methods.",
        f"- **Services:** CIHI counts service use, not need, quality or outcomes; NL coverage was partial before "
        f"2024-2025 and reporting practices changed after. The Canada rate covers {len(iy['reporting_jurisdictions'])} "
        "reporting provinces only.",
        "- **Timing and precision:** NEET rates are January-March averages rounded to whole percents; small provinces "
        "have wide sampling error.",
        "- **Aggregate data:** none of these figures describe individuals or show causes.",
        "",
        "## References",
        "",
        "- Statistics Canada. Table 37-10-0196-01, Percentage of 15- to 29-year-olds in education and not in education by "
        "labour force status... (retrieved 30 Nov 2026). https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710019601",
        "- Statistics Canada. Table 14-10-0327-01, Labour force characteristics by gender and detailed age group, annual. "
        "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410032701",
        "- Statistics Canada. Table 11-10-0135-01, Low income statistics by age, gender and economic family type. "
        "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1110013501",
        "- Canadian Institute for Health Information. Youth age 12 to 25 who accessed Integrated Youth Services "
        "(indicator data file, Oct 2026). https://www.cihi.ca/en/indicators/youth-age-12-to-25-who-accessed-integrated-"
        "youth-services-for-mental-health-substance-use-and-well",
        "- Housing, Infrastructure and Communities Canada. Homelessness data snapshot: The National Shelter Study 2025 "
        "Update. https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/data-shelter-2025-"
        "donnees-refuge-eng.html",
        "- Housing, Infrastructure and Communities Canada. Homelessness Data Snapshot: Youth homelessness in Canada. "
        "https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/youth-homelessness-2024-"
        "itinerance-jeunes-eng.html",
    ]
    return "\n".join(L) + "\n"


def readme(M):
    lk = links()
    n, lb, li, iy = M["neet"], M["labour"], M["low_income"], M["iys"]
    dash = lk.get("dashboard_url")
    L = [
        "# Youth Well-being in Newfoundland and Labrador",
        "",
        "A look at public statistics on young people in Newfoundland and Labrador (NL): work, school, low income and use "
        "of Integrated Youth Services, compared with Canada and the other Atlantic provinces. Built for a non-technical "
        "nonprofit data and evaluation audience.",
        "",
    ]
    if dash:
        L += [f"**Live Power BI dashboard:** [open it in your browser]({dash}) (no sign-in needed).", ""]
    L += [
        "Research brief: [docs/research_brief.pdf](docs/research_brief.pdf) ([markdown](docs/research_brief.md)). "
        "Dashboard as a PDF: [powerbi/YouthWellbeingNL.pdf](powerbi/YouthWellbeingNL.pdf). "
        "Indicator dictionary: [docs/indicator_dictionary.xlsx](docs/indicator_dictionary.xlsx).",
        "",
        "This is an independent portfolio project. It uses public aggregate data only and is not affiliated with Choices "
        "for Youth or Becket. Nothing here measures any program's impact.",
        "",
        "## Headline numbers",
        "",
        "| Indicator | NL | Canada | Period |",
        "|---|---|---|---|",
        f"| NEET rate, 15 to 29 | {n['nl']:.0f}% | {n['ca']:.0f}% | {n['period_label']} |",
        f"| Unemployment rate, 15 to 24 | {lb['ur_nl']}% | {lb['ur_ca']}% | {lb['latest_year']} annual average |",
        f"| Children under 18 below the poverty line (MBM 2023 base) | {li['children']['nl']}% | {li['children']['ca']}% | "
        f"{li['children']['latest_year']} |",
        f"| Youth 12 to 25 using Integrated Youth Services, per 100,000 | {iy['nl_rate']:,.0f} | {iy['ca_rate']:,.0f} | "
        f"fiscal {iy['latest_fy']} |",
        "",
        "Each indicator keeps its own latest period; nothing is forced onto a common year.",
        "",
        "## Findings",
        "",
    ]
    for f in M["findings"]:
        L += [f"{f['id'][1:]}. **{f['title']}.** {f['text']} *Caveat:* {f['caveat']}", ""]
    L += [
        "![NEET trend](docs/figures/neet_trend.png)",
        "",
        "## Dashboard",
        "",
        "Five pages: Overview, Employment & Education, Housing & Economic Vulnerability, Access to Support Services, "
        "Data & Methods. Slicers (age group, gender, population group) only filter the visuals they are compatible with.",
        "",
    ]
    shots = sorted((POWERBI_DIR / "screenshots").glob("*.png"))
    for s in shots:
        L += [f"![{s.stem[3:].replace('_', ' ').title()}](powerbi/screenshots/{s.name})", ""]
    L += [
        "## Data",
        "",
        "| ID | Source | Used for |",
        "|---|---|---|",
        "| A | StatCan 37-10-0196-01 (Labour Force Survey) | NEET rates with standard errors |",
        "| B | StatCan 14-10-0327-01 (Labour Force Survey) | Youth unemployment, employment and participation rates |",
        "| C | StatCan 11-10-0135-01 (Canadian Income Survey) | Poverty (MBM 2023 base); 2018 base and LIM-AT kept separate |",
        "| G | CIHI indicator 885 | Integrated Youth Services access |",
        "| E, F | Housing, Infrastructure and Communities Canada | National shelter and Point-in-Time context (no NL figure) |",
        "| D | StatCan 98-10-0113-01 (Census) | Reviewed, not used (see decision log) |",
        "",
        "Full manifest with URLs, retrieval dates, licences and SHA-256 checksums: "
        "[data/metadata/source_manifest.csv](data/metadata/source_manifest.csv). Raw downloads are not committed; "
        "`src/acquire.py` fetches them. Statistics Canada data are used under the Statistics Canada Open Licence; CIHI "
        "figures are reproduced as published with attribution.",
        "",
        "## Running it",
        "",
        "```powershell",
        "pip install -r requirements.txt jsonschema pythonnet",
        "python run_all.py",
        "```",
        "",
        "`run_all.py` downloads anything missing, cleans the tables, runs the validation checks (including a "
        "reconciliation against StatCan's Web Data Service), recomputes the findings, rebuilds the Excel dictionary, "
        "this README and the brief, and regenerates the Power BI project. To refresh with newer releases, run "
        "`python src/acquire.py --refresh` first.",
        "",
        "To work on the dashboard, open `powerbi/YouthWellbeingNL.pbip` in Power BI Desktop and refresh. The model reads "
        "the CSVs in `data/processed/` through one parameter, `DataFolder`, which `run_all.py` points at your clone. With "
        "Desktop open, `python src/check_powerbi.py` refreshes the model, runs every visual's query and compares the DAX "
        "measures with the pandas results.",
        "",
        "Tests: `python -m pytest`.",
        "",
        "## Data model",
        "",
        "One fact table per source (NEET, Labour, Low Income, IYS), each joined many-to-one to a shared Geography "
        "dimension. Housing Context, Findings and Sources stand alone. There is no shared period or age dimension: "
        "calendar years, January-March averages and fiscal years stay separate, and each source keeps its own age and "
        "gender labels.",
        "",
        "## DAX measures",
        "",
        "Every rate measure returns BLANK unless exactly one published row is in context, so a rate is never summed or "
        "averaged by accident. Each source has the same family of measures:",
        "",
        "| Measure | What it does |",
        "|---|---|",
        "| `NEET %`, `Labour Rate`, `Low Income %`, `IYS Rate per 100k` | Selected value: `IF(COUNTROWS(fact) = 1, MAX(value))` |",
        "| `... Latest`, `... Latest Period` | Value at the latest period with a published value |",
        "| `... Canada`, `... Latest Canada` | Same selection with Geography set to Canada |",
        "| `... Gap vs Canada (pts)`, `... Latest Gap (pts)` | Selected minus Canada, BLANK if either side is missing |",
        "| `... Prior Period`, `... Change vs Prior (pts)` | Previous period and change in percentage points |",
        "| `NEET 2019 %`, `NEET Change since 2019 (pts)` | Pre-pandemic baseline and change |",
        "| `NEET 95% Margin`, `NEET Gap Significant` | Uses StatCan standard errors; no significance claimed elsewhere |",
        "| `Low Income Quality Flag`, `IYS Coverage` | Carry the publisher's quality notes into visuals |",
        "",
        "The full definitions are in `powerbi/YouthWellbeingNL.SemanticModel/definition/tables/Metrics.tmdl`.",
        "",
        "## Publication",
        "",
        "The report is published from Power BI Desktop to the Power BI service and shared with Publish to web, so anyone "
        "can view it without signing in. It is a snapshot of the processed data at publish time; the service does not "
        "refresh it (the source is local CSV). To update: run the pipeline, open the .pbip, refresh, save as .pbix and "
        "publish again (the public link stays the same).",
        "",
        "## Decision log",
        "",
        "- **Started from the three core StatCan tables** and added CIHI and housing only after checking they were usable.",
        "- **MBM 2023 base as the poverty line**, available 2020 onward; the 2018 base and LIM-AT are kept as separate "
        "series rather than spliced.",
        "- **No youth poverty rate.** The table has no youth band, so under 18, 18 to 64 and people under 65 outside an "
        "economic family are shown as context instead of building one.",
        "- **Census snapshot (98-10-0113-01) not used:** a 1.9 GB file for a 2020 income year distorted by pandemic "
        "benefits, which would not compare with the annual series.",
        "- **Housing is national context only.** Neither federal source publishes an NL youth figure; none is inferred.",
        "- **NEET differences tested with published standard errors; labour force differences described only.**",
        "- **Slicers scoped to compatible visuals** (NEET slicers drive NEET visuals, labour slicers drive labour visuals) "
        "rather than one global age or year filter.",
        "- **No composite well-being score, models or synthetic data**, per the brief.",
        "",
        "## Known limitations",
        "",
        "- NEET rates are whole-percent January-March estimates; small provinces have wide sampling error.",
        "- The annual labour force table has no standard errors.",
        "- CIHI reporting practices changed in 2024-2026, and NL coverage was partial before 2024-2025.",
        "- The public report does not refresh on its own; it is re-published after each pipeline run.",
        "",
        "## Repository layout",
        "",
        "```",
        "data/raw/          downloads (not committed)      data/processed/  tidy facts, metrics.json",
        "data/metadata/     source manifest, validation results, transcribed housing context",
        "src/               pipeline steps                  tests/           pytest checks",
        "powerbi/           PBIP project, .pbix, PDF, screenshots",
        "docs/              research brief, indicator dictionary, figures",
        "```",
    ]
    return "\n".join(L) + "\n"


def md_to_html(md, title):
    out, in_list = [], False
    for line in md.splitlines():
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
        esc = re.sub(r"\*(.+?)\*", r"<i>\1</i>", esc)
        esc = re.sub(r"(https?://\S+)", r'<a href="\1">\1</a>', esc)
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{esc[2:]}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if line.startswith("## "):
            out.append(f"<h2>{esc[3:]}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{esc[2:]}</h1>")
        elif line.strip():
            out.append(f"<p>{esc}</p>")
    css = ("@page{size:Letter;margin:13mm 14mm}body{font:8.6pt/1.33 'Segoe UI',sans-serif;color:#0b0b0b}"
           "h1{font-size:14pt;color:#1F3A5F;margin:0 0 4px}h2{font-size:10pt;color:#1F3A5F;margin:8px 0 2px;"
           "border-bottom:1px solid #e6e4df}p{margin:3px 0}ul{margin:2px 0;padding-left:16px}li{margin:1px 0}"
           "a{color:#2a78d6;word-break:break-all}")
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{css}</style></head><body>" \
           + "\n".join(out) + "</body></html>"


def main():
    M = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    b = brief(M)
    (DOCS_DIR / "research_brief.md").write_text(b, encoding="utf-8")
    (ROOT / "README.md").write_text(readme(M), encoding="utf-8")
    print("  README.md, docs/research_brief.md")
    if EDGE.exists():
        tmp = DOCS_DIR / "_brief.html"
        tmp.write_text(md_to_html(b, "Youth Well-being in NL: research brief"), encoding="utf-8")
        pdf = DOCS_DIR / "research_brief.pdf"
        subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf}", tmp.resolve().as_uri()], check=False, capture_output=True, timeout=120)
        tmp.unlink()
        print(f"  docs/research_brief.pdf ({'ok' if pdf.exists() else 'not created'})")


if __name__ == "__main__":
    main()
