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
    a20, g = n["by_age"]["20 to 24 years"], n["gender"]
    ch, un = li["children"], li["unattached"]
    one_in = round(iy["nl_pop"] / iy["nl_youth"], -1)
    L = [
        "# Youth Well-being in Newfoundland and Labrador",
        "",
        "*Research brief, November 2026. An independent project using public data. "
        "Not affiliated with any organization.*",
        "",
        "## What I looked at",
        "",
        "How young people in NL are doing on work, school, income and support services, and how that compares "
        "with Canada and the other Atlantic provinces. I used Statistics Canada tables on the Labour Force Survey "
        "and the Canadian Income Survey, and CIHI data on Integrated Youth Services. Each number is the latest "
        "year its source publishes, so the years differ between sections.",
        "",
        "## Findings",
        "",
        f"**1. More young people are out of work and school in NL, but the gap has halved.** "
        f"In early {n['latest_year']}, {n['nl']:.0f}% of 15 to 29 year olds in NL were not working, studying or in "
        f"training, against {n['ca']:.0f}% across Canada. In 2019 the gap was {n['gap_pre']['diff_pts']:.0f} points. "
        f"It is widest at ages 20 to 24 ({a20['nl']:.0f}% vs {a20['ca']:.0f}%). These are January to March figures, "
        "so summer work isn't counted.",
        "",
        f"**2. Young men are more likely to be out of work and school.** "
        f"{g['men']:.0f}% of young men and {g['women']:.0f}% of young women in NL were in this group, and men have "
        f"been higher every year since 2015. Youth unemployment shows the same pattern ({lb['ur_men']}% vs "
        f"{lb['ur_women']}%).",
        "",
        f"**3. Youth unemployment is still high, but the gap closed because Canada's rose.** "
        f"{lb['ur_nl']}% of NL's 15 to 24 year olds in the labour force were unemployed in {lb['latest_year']}, "
        f"against {lb['ur_ca']}% nationally. In 2019 it was {lb['ur_nl_pre']}% vs {lb['ur_ca_pre']}%. "
        f"NL barely moved while Canada went up. Teen unemployment in NL was {lb['teen_ur_nl']}%.",
        "",
        f"**4. Child poverty rose after the pandemic.** "
        f"Using Canada's official poverty line, {ch['nl_first']}% of NL children were below it in {ch['first_year']}, "
        f"rising to {ch['nl_peak']['value']}% in {ch['nl_peak']['year']} and {ch['nl']}% in {ch['latest_year']} "
        f"(Canada {ch['ca']}%). For adults under 65 living alone or with roommates it was {un['nl']}%, the highest "
        "in Atlantic Canada. There is no published poverty rate for youth, and the NL child figures have a wide "
        "margin of error.",
        "",
        f"**5. About 1 in {one_in:.0f} young people used Integrated Youth Services.** "
        f"{iy['nl_youth']:,} people aged 12 to 25 in NL used them in {iy['latest_fy']}, or {iy['nl_rate']:.0f} per "
        f"100,000 (Canada {iy['ca_rate']:.0f}). Use was highest at ages 18 to 21. This counts who used services, "
        "not who needed them, and NL's data was incomplete before 2024-25.",
        "",
        "## Gaps in the data",
        "",
        "No housing or homelessness figures are published for NL youth. Canada-wide shelter data and street counts "
        "miss most young people who couch surf. The poverty table has no youth age group, and the service data "
        "can't tell us about unmet need.",
        "",
        "## Questions worth following up",
        "",
        "- Of the young people out of work and school, how many are looking for work and how many aren't, and why?",
        "- Could Statistics Canada provide a poverty estimate for 18 to 29 year olds in NL?",
        "- How does use of youth services vary across regions of the province?",
        "",
        "## Sources",
        "",
        "Statistics Canada tables 37-10-0196-01, 14-10-0327-01 and 11-10-0135-01. CIHI, Youth age 12 to 25 who "
        "accessed Integrated Youth Services (2026). Housing, Infrastructure and Communities Canada, National "
        "Shelter Study 2025. Code and data: github.com/Not-Prabhpreet/youth-wellbeing-nl",
    ]
    return "\n".join(L) + "\n"


def readme(M):
    dash = links().get("dashboard_url", "")
    return "\n".join([
        "# Youth Well-being in Newfoundland and Labrador",
        "",
        "Power BI dashboard on youth work, school, income and support services in NL, compared with Canada. "
        "Built from Statistics Canada and CIHI data.",
        "",
        f"[Live dashboard]({dash})",
        "",
        "![Overview](powerbi/screenshots/01_overview.png)",
        "![Work & School](powerbi/screenshots/02_work_and_school.png)",
        "![Income & Housing](powerbi/screenshots/03_income_and_housing.png)",
        "![Support Services](powerbi/screenshots/04_support_services.png)",
    ]) + "\n"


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
    css = ("@page{size:Letter;margin:13mm 14mm}body{font:10pt/1.45 'Segoe UI',sans-serif;color:#0b0b0b}"
           "h1{font-size:16pt;color:#1F3A5F;margin:0 0 4px}h2{font-size:11.5pt;color:#1F3A5F;margin:8px 0 2px;"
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
