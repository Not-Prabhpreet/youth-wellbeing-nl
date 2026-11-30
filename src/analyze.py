"""Step 4: every number used in the brief, README, dashboard site and Power BI checks.

Outputs
  data/processed/metrics.json   headline values, gaps, changes and the findings
  docs/figures/*.png            static charts for the README and research brief

Rules: gaps are percentage points (pts) between rates for the same definition, period, age
band and gender; no rates are averaged or summed across geographies or overlapping age bands.
NEET differences are tested with the published standard errors (95% level, |diff| > 1.96 x SE);
the LFS annual table publishes no standard errors, so its gaps are described, not tested.
"""
import json
import math

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from config import (ATL_COLOR, ATLANTIC, BENCHMARK, CA_COLOR, FIG_DIR, FOCUS, GRID, INK, INK2, METRICS_JSON,
                    NL_COLOR, OTHER_COLOR, PRE_PANDEMIC_YEAR, PROCESSED_DIR)

NEET_ALL = "Sub-total, not in employment, education or training (NEET)"
EDU_ALL = "Total, all education levels"
MBM = "Market basket measure, 2023 base"
MBM18 = "Market basket measure, 2018 base"
ATL_ORDER = [FOCUS] + [g for g in ATLANTIC if g != FOCUS] + [BENCHMARK]
SHORT = {"Newfoundland and Labrador": "NL", "Prince Edward Island": "PE", "Nova Scotia": "NS",
         "New Brunswick": "NB", "Canada": "Canada", "Quebec": "QC", "Ontario": "ON", "Manitoba": "MB",
         "Saskatchewan": "SK", "Alberta": "AB", "British Columbia": "BC"}


def load(name):
    return pd.read_csv(PROCESSED_DIR / f"{name}.csv")


def r1(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 1)


# ---------------------------------------------------------------------------------------------
def neet_series(neet, age="Total, 15 to 29 years", gender="Total"):
    t = neet[(neet["lfs_status"] == NEET_ALL) & (neet["education"] == EDU_ALL) & (neet["age_group"] == age)
             & (neet["gender"] == gender)]
    return t.pivot(index="year", columns="geo", values="value_pct"), t.pivot(index="year", columns="geo",
                                                                             values="standard_error")


def diff_test(a, sa, b, sb):
    """Difference a-b and whether it is outside the 95% interval built from independent SEs."""
    if any(pd.isna(v) for v in (a, sa, b, sb)):
        return None
    se = math.sqrt(sa ** 2 + sb ** 2)
    d = a - b
    return {"diff_pts": r1(d), "se": round(se, 2), "ci95": [r1(d - 1.96 * se), r1(d + 1.96 * se)],
            "significant_95": bool(abs(d) > 1.96 * se)}


def lfs(lab, char, age="15 to 24 years", gender="Total"):
    t = lab[(lab["characteristic"] == char) & (lab["age_group"] == age) & (lab["gender"] == gender)]
    return t.pivot(index="year", columns="geo", values="value")


def low_income_series(li, group, line=MBM):
    t = li[(li["person_group"] == group) & (li["income_line"] == line)]
    return (t.pivot(index="year", columns="geo", values="value_pct"),
            t.pivot(index="year", columns="geo", values="quality_flag"))


# ---------------------------------------------------------------------------------------------
def build_metrics():
    neet, lab, li, iys, ctx = load("fact_neet"), load("fact_labour"), load("fact_low_income"), load("fact_iys"), \
        load("context_housing")
    M = {"focus": FOCUS, "benchmark": BENCHMARK, "pre_pandemic_year": PRE_PANDEMIC_YEAR}

    # --- NEET -----------------------------------------------------------------------------
    v, se = neet_series(neet)
    ny = int(v[FOCUS].dropna().index.max())
    M["neet"] = {
        "latest_year": ny, "period_label": f"January-March {ny}", "age": "15 to 29",
        "nl": r1(v.at[ny, FOCUS]), "ca": r1(v.at[ny, BENCHMARK]), "nl_se": r1(se.at[ny, FOCUS]),
        "nl_pre": r1(v.at[PRE_PANDEMIC_YEAR, FOCUS]), "ca_pre": r1(v.at[PRE_PANDEMIC_YEAR, BENCHMARK]),
        "gap_latest": diff_test(v.at[ny, FOCUS], se.at[ny, FOCUS], v.at[ny, BENCHMARK], se.at[ny, BENCHMARK]),
        "gap_pre": diff_test(v.at[PRE_PANDEMIC_YEAR, FOCUS], se.at[PRE_PANDEMIC_YEAR, FOCUS],
                             v.at[PRE_PANDEMIC_YEAR, BENCHMARK], se.at[PRE_PANDEMIC_YEAR, BENCHMARK]),
        "nl_change_since_pre": diff_test(v.at[ny, FOCUS], se.at[ny, FOCUS], v.at[PRE_PANDEMIC_YEAR, FOCUS],
                                         se.at[PRE_PANDEMIC_YEAR, FOCUS]),
        "nl_peak": {"year": int(v[FOCUS].idxmax()), "value": r1(v[FOCUS].max())},
        "nl_years_above_ca": int((v[FOCUS] > v[BENCHMARK]).sum()), "years": len(v),
        "atlantic_latest": {SHORT[g]: r1(v.at[ny, g]) for g in ATL_ORDER},
        "rounding_note": "Published to the nearest whole percent.",
    }
    by_age = {}
    for age in ["15 to 19 years", "20 to 24 years", "25 to 29 years"]:
        a, s = neet_series(neet, age)
        by_age[age] = {"nl": r1(a.at[ny, FOCUS]), "ca": r1(a.at[ny, BENCHMARK]),
                       "gap": diff_test(a.at[ny, FOCUS], s.at[ny, FOCUS], a.at[ny, BENCHMARK], s.at[ny, BENCHMARK]),
                       "nl_avg_2015_on": r1(a[FOCUS].mean())}
    M["neet"]["by_age"] = by_age
    m, sm = neet_series(neet, gender="Men+")
    w, sw = neet_series(neet, gender="Women+")
    M["neet"]["gender"] = {"men": r1(m.at[ny, FOCUS]), "women": r1(w.at[ny, FOCUS]),
                           "gap": diff_test(m.at[ny, FOCUS], sm.at[ny, FOCUS], w.at[ny, FOCUS], sw.at[ny, FOCUS]),
                           "years_men_higher": int((m[FOCUS] > w[FOCUS]).sum()), "years": len(m),
                           "ca_men": r1(m.at[ny, BENCHMARK]), "ca_women": r1(w.at[ny, BENCHMARK])}
    # NEET composition: looking for work vs not in labour force
    comp = neet[(neet["education"] == EDU_ALL) & (neet["age_group"] == "Total, 15 to 29 years")
                & (neet["gender"] == "Total") & (neet["year"] == ny) & neet["geo"].isin([FOCUS, BENCHMARK])]
    comp = comp.pivot(index="lfs_status", columns="geo", values="value_pct")
    M["neet"]["composition"] = {
        "nl_unemployed": r1(comp.at["Unemployed, Not in employment, education or training (NEET)", FOCUS]),
        "nl_not_in_lf": r1(comp.at["Not in the labour force, Not in employment, education or training (NEET)", FOCUS]),
        "ca_unemployed": r1(comp.at["Unemployed, Not in employment, education or training (NEET)", BENCHMARK]),
        "ca_not_in_lf": r1(comp.at["Not in the labour force, Not in employment, education or training (NEET)", BENCHMARK])}

    # --- Labour force (15-24) ---------------------------------------------------------------
    ur, er, pr = lfs(lab, "Unemployment rate"), lfs(lab, "Employment rate"), lfs(lab, "Participation rate")
    ly = int(ur[FOCUS].dropna().index.max())
    urm, urw = lfs(lab, "Unemployment rate", gender="Men+"), lfs(lab, "Unemployment rate", gender="Women+")
    teen = lfs(lab, "Unemployment rate", age="15 to 19 years")
    M["labour"] = {
        "latest_year": ly, "age": "15 to 24",
        "ur_nl": r1(ur.at[ly, FOCUS]), "ur_ca": r1(ur.at[ly, BENCHMARK]),
        "ur_gap": r1(ur.at[ly, FOCUS] - ur.at[ly, BENCHMARK]),
        "ur_nl_pre": r1(ur.at[PRE_PANDEMIC_YEAR, FOCUS]), "ur_ca_pre": r1(ur.at[PRE_PANDEMIC_YEAR, BENCHMARK]),
        "ur_gap_pre": r1(ur.at[PRE_PANDEMIC_YEAR, FOCUS] - ur.at[PRE_PANDEMIC_YEAR, BENCHMARK]),
        "ur_nl_change_pre": r1(ur.at[ly, FOCUS] - ur.at[PRE_PANDEMIC_YEAR, FOCUS]),
        "ur_ca_change_pre": r1(ur.at[ly, BENCHMARK] - ur.at[PRE_PANDEMIC_YEAR, BENCHMARK]),
        "ur_nl_low": {"year": int(ur[FOCUS].idxmin()), "value": r1(ur[FOCUS].min())},
        "ur_ca_2023": r1(ur.at[2023, BENCHMARK]), "ur_nl_2023": r1(ur.at[2023, FOCUS]),
        "er_nl": r1(er.at[ly, FOCUS]), "er_ca": r1(er.at[ly, BENCHMARK]),
        "pr_nl": r1(pr.at[ly, FOCUS]), "pr_ca": r1(pr.at[ly, BENCHMARK]),
        "ur_men": r1(urm.at[ly, FOCUS]), "ur_women": r1(urw.at[ly, FOCUS]),
        "ur_years_men_higher": int((urm[FOCUS] > urw[FOCUS]).sum()), "ur_years": len(urm),
        "teen_ur_nl": r1(teen.at[ly, FOCUS]), "teen_ur_ca": r1(teen.at[ly, BENCHMARK]),
        "atlantic_ur": {SHORT[g]: r1(ur.at[ly, g]) for g in ATL_ORDER},
        "pop_nl_15_24_thousands": r1(lfs(lab, "Population").at[ly, FOCUS]),
    }

    # --- Low income (MBM 2023 base) ----------------------------------------------------------
    li_out = {"line": "Market Basket Measure, 2023 base"}
    for key, grp in [("children", "Persons under 18 years"), ("adults", "Persons 18 to 64 years"),
                     ("unattached", "Non-seniors not in an economic family"), ("all", "All persons")]:
        s, q = low_income_series(li, grp)
        yy = int(s[FOCUS].dropna().index.max())
        li_out[key] = {"group": grp, "latest_year": yy, "nl": r1(s.at[yy, FOCUS]), "ca": r1(s.at[yy, BENCHMARK]),
                       "nl_flag": q.at[yy, FOCUS], "first_year": int(s.index.min()),
                       "nl_first": r1(s.at[int(s.index.min()), FOCUS]), "nl_flag_first": q.at[int(s.index.min()), FOCUS],
                       "nl_peak": {"year": int(s[FOCUS].idxmax()), "value": r1(s[FOCUS].max())},
                       "atlantic": {SHORT[g]: r1(s.at[yy, g]) for g in ATL_ORDER}}
    M["low_income"] = li_out

    # --- Integrated Youth Services -------------------------------------------------------------
    h = iys[iys["breakdown"] == "Not applicable"].set_index(["geo", "fiscal_year"])
    fy = sorted(iys["fiscal_year"].unique())[-1]
    nl = h.loc[FOCUS]
    ages = iys[(iys["geo"] == FOCUS) & (iys["fiscal_year"] == fy) & (iys["breakdown"] == "Age group")
               & iys["rate_per_100k"].notna()]
    sites_op = iys[(iys["breakdown"] == "IYS site status") & (iys["breakdown_value"] == "Operational")
                   & (iys["fiscal_year"] == fy)].set_index("geo")["sites"]
    reporting = h.xs(fy, level="fiscal_year")
    reporting = reporting[reporting["rate_per_100k"].notna()]
    M["iys"] = {
        "latest_fy": fy, "nl_rate": r1(nl.at[fy, "rate_per_100k"]), "ca_rate": r1(h.at[(BENCHMARK, fy), "rate_per_100k"]),
        "nl_youth": int(nl.at[fy, "youth_served"]), "nl_pop": int(nl.at[fy, "youth_population"]),
        "nl_visits": int(nl.at[fy, "visits"]), "nl_sites_operational": int(sites_op.get(FOCUS, 0)),
        "ca_sites_operational": int(sites_op.get(BENCHMARK, 0)),
        "nl_coverage": nl.at[fy, "coverage"],
        "nl_series": {k: {"rate": r1(r["rate_per_100k"]), "youth": int(r["youth_served"]), "visits": int(r["visits"]),
                          "coverage": r["coverage"]} for k, r in nl.iterrows()},
        "nl_by_age": {r["breakdown_value"]: r1(r["rate_per_100k"]) for _, r in ages.iterrows()},
        "reporting_jurisdictions": sorted(SHORT.get(g, g) for g in reporting.index if g != BENCHMARK),
        "visits_per_youth_nl": r1(nl.at[fy, "visits"] / nl.at[fy, "youth_served"]),
    }

    # --- Housing context (national only) -----------------------------------------------------
    c = ctx.set_index(["measure_id", "period", "age_group"])["value"]
    M["housing"] = {
        "shelter_users_2025": int(c[("shelter_users", "2025", "All ages")]),
        "shelter_users_2019": int(c[("shelter_users", "2019", "All ages")]),
        "youth_share_2015": c[("shelter_youth_share", "2015", "13 to 24 years")],
        "youth_share_2025": c[("shelter_youth_share", "2025", "13 to 24 years")],
        "youth_stay_2015": c[("youth_shelter_stay", "2015", "Youth shelters")],
        "youth_stay_2025": c[("youth_shelter_stay", "2025", "Youth shelters")],
        "pit_first_before_25": int(c[("pit_first_before_25", "2020-2022", "All respondents")]),
        "pit_youth_interpersonal": int(c[("pit_youth_interpersonal", "2020-2022", "13 to 24 years")]),
        "pit_older_interpersonal": int(c[("pit_older_interpersonal", "2020-2022", "25 years and over")]),
        "pit_youth_share": int(c[("pit_youth_share", "2020-2022", "13 to 24 years")]),
        "nl_estimate": None,
    }
    return M, (v, se, ur, er, pr, urm, urw, teen, neet, li, iys)


# ---------------------------------------------------------------------------------------------
def findings(M):
    n, lb, li, iy = M["neet"], M["labour"], M["low_income"], M["iys"]
    g, gp, ch = n["gap_latest"], n["gap_pre"], n["nl_change_since_pre"]
    a20 = n["by_age"]["20 to 24 years"]
    gg = n["gender"]

    def sig(t):
        return "a real difference, not sampling noise" if t["significant_95"] else "within the margin of error"

    return [
        {"id": "1", "title": "More young people are out of work and school in NL than in Canada, but the gap has halved",
         "short": f"{n['nl']:.0f}% in NL vs {n['ca']:.0f}% in Canada. The gap was {gp['diff_pts']:.0f} points in 2019.",
         "text": f"In early {n['latest_year']}, {n['nl']:.0f}% of 15 to 29 year olds in NL were not working, studying or in "
                 f"training. Across Canada it was {n['ca']:.0f}%. That {g['diff_pts']:.0f}-point gap is down from "
                 f"{gp['diff_pts']:.0f} points in 2019, though NL has been higher every year since 2015. The gap is "
                 f"biggest for 20 to 24 year olds ({a20['nl']:.0f}% vs {a20['ca']:.0f}%).",
         "source": "Statistics Canada, table 37-10-0196-01",
         "filters": "All education levels, all genders, ages 15 to 29, January to March average",
         "calculation": "NL rate minus Canada rate, in percentage points. Margin of error from the published standard errors.",
         "caveat": f"NL's own drop since 2019 ({ch['diff_pts']:+.0f} points) is {sig(ch)}. Rates are rounded to whole "
                   "numbers and only cover January to March, so summer jobs are not counted.",
         "follow_up": "How many of these young people are looking for work, and how many are not (because of caregiving, "
                      "illness or discouragement)? Does it differ across the province?"},
        {"id": "2", "title": "Young men are more likely than young women to be out of work and school",
         "short": f"{gg['men']:.0f}% of young men vs {gg['women']:.0f}% of young women. Men have been higher every year since 2015.",
         "text": f"In early {n['latest_year']}, {gg['men']:.0f}% of young men in NL were not working or studying, compared "
                 f"with {gg['women']:.0f}% of young women. Men have been higher every year since 2015. Unemployment "
                 f"shows the same pattern: {lb['ur_men']}% for men and {lb['ur_women']}% for women aged 15 to 24 in "
                 f"{lb['latest_year']}.",
         "source": "Statistics Canada, tables 37-10-0196-01 and 14-10-0327-01",
         "filters": "Ages 15 to 29 (NEET) and 15 to 24 (unemployment), by gender",
         "calculation": "Men minus women, in percentage points",
         "caveat": f"This year's gap ({gg['gap']['diff_pts']:.0f} points) is {sig(gg['gap'])}. Statistics Canada "
                   "reports two gender groups, Men+ and Women+, and places non-binary people within them.",
         "follow_up": "Is the gap mostly among older youth (25 to 29) or those without a diploma, and why are young men "
                      "not working or studying?"},
        {"id": "3", "title": "Youth unemployment in NL is high, but the gap with Canada closed mostly because Canada got worse",
         "short": f"{lb['ur_nl']}% in NL vs {lb['ur_ca']}% in Canada. Canada is up {lb['ur_ca_change_pre']:.1f} points since 2019.",
         "text": f"{lb['ur_nl']}% of NL's 15 to 24 year olds in the labour force were unemployed in {lb['latest_year']}, "
                 f"against {lb['ur_ca']}% nationally. In 2019 the figures were {lb['ur_nl_pre']}% and {lb['ur_ca_pre']}%. "
                 f"NL moved {lb['ur_nl_change_pre']:+.1f} points since then, Canada {lb['ur_ca_change_pre']:+.1f}. "
                 f"Teen unemployment (15 to 19) in NL was {lb['teen_ur_nl']}%.",
         "source": "Statistics Canada, table 14-10-0327-01", "filters": "Annual averages, all genders",
         "calculation": "Difference between published rates, in percentage points",
         "caveat": "This table has no margins of error, so the gap is described, not tested. Unemployment only counts "
                   "people looking for work, so it is not the same as the NEET rate.",
         "follow_up": "Is the rise in teen unemployment linked to fewer entry-level or seasonal jobs? Do the 2026 "
                      "monthly figures show the same thing?"},
        {"id": "4", "title": "Child poverty in NL rose after the pandemic, and people living on their own are hit hardest",
         "short": f"{li['children']['nl']}% of children in {li['children']['latest_year']} (peak {li['children']['nl_peak']['value']}% "
                  f"in {li['children']['nl_peak']['year']}). {li['unattached']['nl']}% for adults living on their own.",
         "text": f"Using Canada's official poverty line, {li['children']['nl_first']}% of NL children lived in poverty in "
                 f"{li['children']['first_year']}. That rose to {li['children']['nl_peak']['value']}% in "
                 f"{li['children']['nl_peak']['year']} and was {li['children']['nl']}% in {li['children']['latest_year']} "
                 f"(Canada {li['children']['ca']}%). For adults under 65 who live alone or with roommates, a group with "
                 f"many young adults, it was {li['unattached']['nl']}% (Canada {li['unattached']['ca']}%), the highest in "
                 "Atlantic Canada.",
         "source": "Statistics Canada, table 11-10-0135-01",
         "filters": "Market Basket Measure, 2023 base; share of people below the line",
         "calculation": "Published percentages; differences in percentage points",
         "caveat": "There is no published poverty rate for youth specifically, so these groups are the closest available. "
                   "NL child figures are rated 'acceptable' or 'use with caution' for reliability. Pandemic benefits "
                   "lowered poverty in 2020 and 2021.",
         "follow_up": "Could Statistics Canada provide a custom poverty estimate for 18 to 29 year olds in NL?"},
        {"id": "5", "title": f"About 1 in {round(iy['nl_pop'] / iy['nl_youth'], -1):.0f} NL youth used Integrated Youth "
                            f"Services in {iy['latest_fy']}",
         "short": f"{iy['nl_youth']:,} young people, or {iy['nl_rate']:.0f} per 100,000 (Canada {iy['ca_rate']:.0f}). "
                  "Highest among 18 to 21 year olds.",
         "text": f"{iy['nl_youth']:,} young people aged 12 to 25 in NL used Integrated Youth Services in "
                 f"{iy['latest_fy']}, or {iy['nl_rate']:.0f} per 100,000 (Canada {iy['ca_rate']:.0f}). They made "
                 f"{iy['nl_visits']:,} visits, about {iy['visits_per_youth_nl']:.0f} each. Use was highest among 18 to "
                 f"21 year olds ({iy['nl_by_age'].get('18 to 21', 0):.0f} per 100,000).",
         "source": "CIHI, Youth age 12 to 25 who accessed Integrated Youth Services (October 2026 data)",
         "filters": "Provincial totals and age groups, fiscal years",
         "calculation": "CIHI's rate: youth served divided by youth population, times 100,000 (checked)",
         "caveat": "This counts who used services, not who needed them or how it went. NL's data was incomplete before "
                   "2024-25, reporting changed after that, and the Canada figure only covers "
                   f"{len(iy['reporting_jurisdictions'])} provinces.",
         "follow_up": "How does use vary across regions of NL, and how many young people who need support never reach "
                      "a service?"},
    ]


# ---------------------------------------------------------------------------------------------
def style(ax, title, unit, source):
    ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.set_ylabel(unit, color=INK2, fontsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.figure.text(0.01, 0.01, source, fontsize=7.5, color=INK2)


def line_fig(df, title, unit, source, fname, ylim=None):
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    for geo, col, lw, ls, mk in [(BENCHMARK, CA_COLOR, 2, "--", "s"), (FOCUS, NL_COLOR, 2.6, "-", "o")]:
        s = df[geo].dropna()
        ax.plot(s.index, s.values, color=col, lw=lw, ls=ls, marker=mk, ms=4, label=SHORT[geo] if geo != FOCUS else
                "Newfoundland and Labrador")
        ax.annotate(f"{s.iloc[-1]:g}%", (s.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                    color=col, fontsize=9, va="center", fontweight="bold")
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.set_xticks(list(df.index)[::2] if len(df) > 8 else list(df.index))
    style(ax, title, unit, source)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG_DIR / fname)
    plt.close(fig)


def bar_fig(vals, title, unit, source, fname):
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=150)
    names = list(vals)
    cols = [NL_COLOR if k == "NL" else CA_COLOR if k == "Canada" else OTHER_COLOR for k in names]
    hatch = ["" if k != "Canada" else "//" for k in names]
    bars = ax.bar(names, [vals[k] for k in names], color=cols, hatch=hatch, edgecolor="white")
    for b, k in zip(bars, names):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{vals[k]:g}%", ha="center", va="bottom",
                fontsize=9, color=INK)
    style(ax, title, unit, source)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIG_DIR / fname)
    plt.close(fig)


def figures(M, data):
    v, se, ur, er, pr, urm, urw, teen, neet, li, iys = data
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    line_fig(v, "NEET rate, ages 15 to 29", "% of population (Jan-Mar average)",
             "Source: Statistics Canada, Table 37-10-0196-01. Whole-percent estimates.", "neet_trend.png", (0, 25))
    line_fig(ur.loc[ur.index >= 2015], "Unemployment rate, ages 15 to 24", "% of labour force (annual average)",
             "Source: Statistics Canada, Table 14-10-0327-01.", "youth_unemployment_trend.png", (0, 25))
    s, _ = low_income_series(li, "Persons under 18 years")
    line_fig(s, "Children under 18 below the poverty line (MBM 2023 base)", "% of persons",
             "Source: Statistics Canada, Table 11-10-0135-01. NL quality flags D-E.", "child_poverty_trend.png", (0, 20))
    bar_fig(M["neet"]["atlantic_latest"], f"NEET rate, ages 15 to 29, {M['neet']['period_label']}", "%",
            "Source: Statistics Canada, Table 37-10-0196-01.", "neet_atlantic.png")


# ---------------------------------------------------------------------------------------------
def main():
    M, data = build_metrics()
    M["findings"] = findings(M)
    METRICS_JSON.write_text(json.dumps(M, indent=2, default=str), encoding="utf-8")
    figures(M, data)
    for f in M["findings"]:
        print(f"  {f['id']}. {f['title']}")
    print(f"  metrics.json and {len(list(FIG_DIR.glob('*.png')))} figures written")


if __name__ == "__main__":
    main()
