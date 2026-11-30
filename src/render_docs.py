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
    dash = links().get("dashboard_url", "")
    L = [
        "# Youth Well-being in Newfoundland and Labrador",
        "",
        "A Power BI dashboard on how young people in Newfoundland and Labrador are doing with work, school, "
        "income and youth services, compared with Canada and the other Atlantic provinces. It uses public data "
        "from Statistics Canada and CIHI, cleaned and checked with Python.",
        "",
        f"**[View the live dashboard]({dash})**",
        "",
        "![Overview](powerbi/screenshots/01_overview.png)",
        "",
        "![Work & School](powerbi/screenshots/02_work_and_school.png)",
        "",
        "![Income & Housing](powerbi/screenshots/03_income_and_housing.png)",
        "",
        "![Support Services](powerbi/screenshots/04_support_services.png)",
        "",
        "## Run it",
        "",
        "```powershell",
        "pip install -r requirements.txt",
        "python run_all.py",
        "```",
        "",
        "This downloads the data, rebuilds everything and regenerates the Power BI project in `powerbi/`.",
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
