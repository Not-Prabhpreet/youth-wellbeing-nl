"""Step 4: every number used in the brief, README, dashboard site and Power BI checks.

Outputs
  data/processed/metrics.json   headline values, gaps, changes and the findings
  data/processed/series.json    compact series for the web dashboard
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
    g = n["gap_latest"]
    gp = n["gap_pre"]
    ch = n["nl_change_since_pre"]
    return [
        {"id": "F1", "title": "NL's NEET rate is still above Canada's, but the gap is smaller than before the pandemic",
         "text": f"In {n['period_label']}, {n['nl']:.0f}% of NL youth aged 15 to 29 were not in employment, education or "
                 f"training, against {n['ca']:.0f}% nationally: a gap of {g['diff_pts']:+.0f} pts (95% interval "
                 f"{g['ci95'][0]:+.1f} to {g['ci95'][1]:+.1f}). In {M['pre_pandemic_year']} the gap was "
                 f"{gp['diff_pts']:+.0f} pts ({n['nl_pre']:.0f}% vs {n['ca_pre']:.0f}%). NL was above Canada in "
                 f"{n['nl_years_above_ca']} of {n['years']} years since 2015. The difference is largest at ages 20 to 24 "
                 f"({n['by_age']['20 to 24 years']['nl']:.0f}% vs {n['by_age']['20 to 24 years']['ca']:.0f}%), the only "
                 f"published age band where it is outside sampling error this year.",
         "source": "StatCan 37-10-0196-01", "filters": "Total, all education levels; NEET sub-total; 15 to 29; total gender; "
                                                      "January-March average",
         "calculation": "NL minus Canada, percentage points; 95% interval = diff +- 1.96 x sqrt(SE_NL^2 + SE_CA^2)",
         "caveat": f"NL's own change since {M['pre_pandemic_year']} ({ch['diff_pts']:+.0f} pts) is "
                   f"{'outside' if ch['significant_95'] else 'within'} sampling error. Rates are rounded to whole "
                   "percents and cover January-March only, so they miss summer work.",
         "follow_up": "Which NEET youth in NL are looking for work and which are outside the labour force (caregiving, "
                      "illness or disability, discouragement), and does that mix differ by region of the province?"},
        {"id": "F2", "title": "Young men in NL are more often NEET than young women, in every year since 2015",
         "text": f"In {n['period_label']}, {n['gender']['men']:.0f}% of young men+ and {n['gender']['women']:.0f}% of young "
                 f"women+ (15 to 29) in NL were NEET. Men+ were higher in {n['gender']['years_men_higher']} of "
                 f"{n['gender']['years']} years. The youth unemployment rate shows the same direction in "
                 f"{lb['latest_year']}: {lb['ur_men']}% for men+ and {lb['ur_women']}% for women+ aged 15 to 24.",
         "source": "StatCan 37-10-0196-01; 14-10-0327-01",
         "filters": "NEET sub-total, all education levels, 15 to 29, by gender; unemployment rate 15 to 24 by gender",
         "calculation": "Men+ minus women+, percentage points",
         "caveat": f"The {n['latest_year']} NEET gender gap ({n['gender']['gap']['diff_pts']:+.0f} pts) is "
                   + ("outside sampling error at the 95% level" if n['gender']['gap']['significant_95'] else
                      "within sampling error on its own; the consistency across years is the stronger evidence")
                   + ". Gender categories are StatCan's Men+ and Women+ (non-binary people are distributed into "
                     "these two groups for confidentiality).",
         "follow_up": "Is the gap concentrated in particular ages (e.g. 25 to 29) or education levels, and what do "
                      "young men in NL report as reasons for not working or studying?"},
        {"id": "F3", "title": "NL youth unemployment is high, but the gap with Canada narrowed mainly because Canada's rate rose",
         "text": f"Youth unemployment (15 to 24) in NL was {lb['ur_nl']}% in {lb['latest_year']} vs {lb['ur_ca']}% in "
                 f"Canada ({lb['ur_gap']:+.1f} pts). In {M['pre_pandemic_year']} it was {lb['ur_nl_pre']}% vs "
                 f"{lb['ur_ca_pre']}% ({lb['ur_gap_pre']:+.1f} pts). Since then NL changed by "
                 f"{lb['ur_nl_change_pre']:+.1f} pts and Canada by {lb['ur_ca_change_pre']:+.1f} pts. Teen (15 to 19) "
                 f"unemployment in NL was {lb['teen_ur_nl']}% ({lb['teen_ur_ca']}% nationally).",
         "source": "StatCan 14-10-0327-01", "filters": "Annual averages; total gender; 15 to 24 and 15 to 19",
         "calculation": "Percentage-point differences between published rates",
         "caveat": "This annual table publishes no standard errors, so the gap is described, not tested. "
                   "Unemployment counts only people looking for work; it is a different measure from NEET.",
         "follow_up": "Is the recent rise in NL teen unemployment linked to fewer entry-level or seasonal jobs, and "
                      "is it visible in monthly LFS data for 2026?"},
        {"id": "F4", "title": "Poverty among NL children and among people living outside a family rose after 2021",
         "text": f"Under the official poverty line (MBM 2023 base), NL children under 18 went from "
                 f"{li['children']['nl_first']}% in {li['children']['first_year']} to a peak of "
                 f"{li['children']['nl_peak']['value']}% in {li['children']['nl_peak']['year']} and "
                 f"{li['children']['nl']}% in {li['children']['latest_year']} (Canada {li['children']['ca']}%). "
                 f"For people under 65 not living in an economic family, a group that includes many young adults "
                 f"living alone or with roommates, the NL rate was {li['unattached']['nl']}% in "
                 f"{li['unattached']['latest_year']} (Canada {li['unattached']['ca']}%), the highest of the four "
                 f"Atlantic provinces.",
         "source": "StatCan 11-10-0135-01",
         "filters": "Market basket measure, 2023 base; percentage of persons in low income",
         "calculation": "Published percentages; differences in percentage points",
         "caveat": f"No youth age band is published, so this is context, not a youth poverty rate. NL child "
                   f"estimates carry quality flag {li['children']['nl_flag']} ('acceptable') and earlier years "
                   f"{li['children']['nl_flag_first']} ('use with caution'). 2020-2021 were lowered by temporary "
                   "pandemic benefits.",
         "follow_up": "Can a custom CIS tabulation for ages 18 to 29 in NL be requested to measure young-adult "
                      "poverty directly?"},
        {"id": "F5", "title": "Integrated Youth Services reached about 0.8% of NL youth aged 12 to 25 in 2025-2026",
         "text": f"CIHI reports {iy['nl_youth']:,} NL youth served through IYS in {iy['latest_fy']} "
                 f"({iy['nl_rate']:.0f} per 100,000 youth aged 12 to 25; Canada {iy['ca_rate']:.0f}), with "
                 f"{iy['nl_visits']:,} visits (about {iy['visits_per_youth_nl']:.0f} per youth served). The rate was "
                 f"highest at ages 18 to 21 ({iy['nl_by_age'].get('18 to 21', 0):.0f} per 100,000).",
         "source": "CIHI indicator 885 (data file, October 2026 release)",
         "filters": "Headline rate (no breakdown) and age-group breakdown; fiscal years",
         "calculation": "Published crude rate = youth served / youth population x 100,000 (checked)",
         "caveat": "Use of services is not need, quality or outcome. NL coverage was partial in 2022-2023 and "
                   "2023-2024, CIHI warns that reporting practices changed in 2024-2025 and 2025-2026, and the "
                   f"Canada figure covers only the {len(iy['reporting_jurisdictions'])} reporting provinces.",
         "follow_up": "How does IYS reach vary by region within NL, and what share of youth who need mental health or "
                      "substance use support reach any service?"},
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
def site_series(data):
    """Compact series for the web dashboard (one key per chart)."""
    v, se, ur, er, pr, urm, urw, teen, neet, li, iys = data

    def frame(df, geos=ATL_ORDER):
        df = df.sort_index()
        return {"years": [int(y) for y in df.index],
                "series": {SHORT[g]: [r1(x) for x in df[g].tolist()] for g in geos if g in df}}

    out = {"neet": frame(v), "neet_se": frame(se, [FOCUS, BENCHMARK])}
    for age in ["15 to 19 years", "20 to 24 years", "25 to 29 years"]:
        out[f"neet_{age[:2]}_{age[6:8]}"] = frame(neet_series(neet, age)[0], [FOCUS, BENCHMARK])
    for gname in ["Men+", "Women+"]:
        out[f"neet_{gname[:-1].lower()}"] = frame(neet_series(neet, gender=gname)[0], [FOCUS, BENCHMARK])
    out["ur"] = frame(ur.loc[ur.index >= 2015])
    out["er"] = frame(er.loc[er.index >= 2015])
    out["pr"] = frame(pr.loc[pr.index >= 2015])
    out["ur_men"] = frame(urm.loc[urm.index >= 2015], [FOCUS, BENCHMARK])
    out["ur_women"] = frame(urw.loc[urw.index >= 2015], [FOCUS, BENCHMARK])
    out["ur_teen"] = frame(teen.loc[teen.index >= 2015], [FOCUS, BENCHMARK])
    for key, grp in [("pov_children", "Persons under 18 years"), ("pov_adults", "Persons 18 to 64 years"),
                     ("pov_unattached", "Non-seniors not in an economic family"), ("pov_all", "All persons")]:
        s, q = low_income_series(li, grp)
        out[key] = frame(s)
        out[key]["flags"] = {SHORT[g]: [x if isinstance(x, str) else "" for x in q[g].tolist()] for g in ATL_ORDER}
        s18, _ = low_income_series(li, grp, MBM18)
        out[key + "_2018base"] = frame(s18)
    h = iys[iys["breakdown"] == "Not applicable"]
    out["iys"] = [{"geo": SHORT.get(r.geo, r.geo), "fy": r.fiscal_year, "rate": r1(r.rate_per_100k),
                   "youth": None if pd.isna(r.youth_served) else int(r.youth_served),
                   "visits": None if pd.isna(r.visits) else int(r.visits), "coverage": r.coverage if isinstance(
                       r.coverage, str) else "", "sites": None if pd.isna(r.sites) else int(r.sites)}
                  for r in h.itertuples() if r.geo in SHORT]
    a = iys[(iys["geo"] == FOCUS) & (iys["breakdown"] == "Age group") & iys["rate_per_100k"].notna()]
    out["iys_age"] = [{"fy": r.fiscal_year, "age": r.breakdown_value, "rate": r1(r.rate_per_100k)} for r in a.itertuples()]
    ctx = load("context_housing")
    out["housing"] = ctx.to_dict(orient="records")
    return out


def main():
    M, data = build_metrics()
    M["findings"] = findings(M)
    METRICS_JSON.write_text(json.dumps(M, indent=2, default=str), encoding="utf-8")
    (PROCESSED_DIR / "series.json").write_text(json.dumps(site_series(data), default=str), encoding="utf-8")
    figures(M, data)
    for f in M["findings"]:
        print(f"  {f['id']}: {f['title']}")
    print(f"  metrics.json, series.json and {len(list(FIG_DIR.glob('*.png')))} figures written")


if __name__ == "__main__":
    main()
