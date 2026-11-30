"""Step 3: validate the processed facts and reconcile a sample against StatCan's live API.

Writes data/metadata/validation_results.csv and exits non-zero if any check fails.
The reconciliation pulls the latest periods for a sample of vectors from the StatCan Web
Data Service (independent of the bulk CSV), so a parsing error in transform.py would show up.
Use --offline to skip the API call.
"""
import csv
import json
import sys
import urllib.request

import pandas as pd

from config import ATLANTIC, BENCHMARK, FOCUS, META_DIR, PROCESSED_DIR

WDS = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


def load(name):
    return pd.read_csv(PROCESSED_DIR / f"{name}.csv")


def grain(df, name, keys):
    d = int(df.duplicated(keys).sum())
    check(f"{name}: unique at grain ({', '.join(keys)})", d == 0, f"{d} duplicates, {len(df)} rows")


def pct_range(df, name, col):
    v = df[col].dropna()
    check(f"{name}: {col} within 0-100", bool(((v >= 0) & (v <= 100)).all()), f"min {v.min()}, max {v.max()}")


def flags_not_zero(df, name, col):
    flagged = df[~df["value_status"].isin(["published"])]
    check(f"{name}: flagged values left empty (never 0)", bool(flagged[col].isna().all()),
          f"{len(flagged)} flagged rows")


def coverage(df, name, geos, years, filt):
    sub = df.query(filt)
    missing = [(g, int(y)) for g in geos for y in years if not ((sub["geo"] == g) & (sub["year"] == y)).any()]
    flagged = sub[sub["value_status"] != "published"]
    note = "; flagged (kept empty): " + ", ".join(f"{g} {y} {s}" for g, y, s in
                                                  flagged[["geo", "year", "value_status"]].itertuples(index=False))
    check(f"{name}: expected geography x year rows present", not missing, (f"missing {missing[:5]}" if missing else
          f"{len(geos)} geos x {len(years)} years") + (note if len(flagged) else ""))


def reconcile(samples):
    body = json.dumps([{"vectorId": int(v[1:]), "latestN": 3} for v in samples]).encode()
    req = urllib.request.Request(WDS, data=body, headers={"Content-Type": "application/json",
                                                          "User-Agent": "youth-wellbeing-nl validation"})
    with urllib.request.urlopen(req, timeout=60) as r:
        api = json.load(r)
    out = []
    for item in api:
        obj = item.get("object") or {}
        vec = f"v{obj.get('vectorId')}"
        for p in obj.get("vectorDataPoint", []):
            out.append({"vector": vec, "year": int(p["refPer"][:4]), "api_value": p["value"]})
    return pd.DataFrame(out)


def main(offline=False):
    neet, lab, li, iys = load("fact_neet"), load("fact_labour"), load("fact_low_income"), load("fact_iys")
    geo = load("dim_geography")
    grain(neet, "fact_neet", ["geo", "year", "education", "lfs_status", "age_group", "gender"])
    grain(lab, "fact_labour", ["geo", "year", "age_group", "gender", "characteristic"])
    grain(li, "fact_low_income", ["geo", "year", "person_group", "income_line"])
    grain(iys, "fact_iys", ["geo", "fiscal_year", "breakdown", "breakdown_value"])
    grain(geo, "dim_geography", ["geo"])
    pct_range(neet, "fact_neet", "value_pct")
    pct_range(lab[lab["unit"] == "Percent"], "fact_labour (rates)", "value")
    pct_range(li, "fact_low_income", "value_pct")
    flags_not_zero(neet, "fact_neet", "value_pct")
    flags_not_zero(lab, "fact_labour", "value")
    flags_not_zero(li, "fact_low_income", "value_pct")
    check("fact_labour: units are 'Persons in thousands' or 'Percent' only",
          set(lab["unit"]) <= {"Persons in thousands", "Percent"}, ", ".join(sorted(set(lab["unit"]))))
    for name, df in [("fact_neet", neet), ("fact_labour", lab), ("fact_low_income", li), ("fact_iys", iys)]:
        orphans = sorted(set(df["geo"]) - set(geo["geo"]))
        check(f"{name}: every geo exists in dim_geography", not orphans, ", ".join(orphans))
    geos = [FOCUS, BENCHMARK] + [g for g in ATLANTIC if g != FOCUS]
    ny = sorted(neet["year"].unique())
    coverage(neet, "fact_neet (NEET 15-29, total)", geos, ny,
             "is_neet_total == 1 and age_group == 'Total, 15 to 29 years' and gender == 'Total' "
             "and education == 'Total, all education levels'")
    ly = sorted(lab["year"].unique())
    coverage(lab, "fact_labour (unemployment rate 15-24)", geos, ly,
             "characteristic == 'Unemployment rate' and age_group == '15 to 24 years' and gender == 'Total'")
    mby = sorted(li.loc[li["income_line"] == "Market basket measure, 2023 base", "year"].unique())
    coverage(li, "fact_low_income (MBM 2023 base, under 18)", geos, mby,
             "income_line == 'Market basket measure, 2023 base' and person_group == 'Persons under 18 years'")
    nl_iys = iys[(iys["geo"] == FOCUS) & (iys["breakdown"] == "Not applicable")]
    check("fact_iys: NL headline rate = youth_served / youth_population x 100,000 (+-1)",
          bool(((nl_iys["youth_served"] / nl_iys["youth_population"] * 1e5 - nl_iys["rate_per_100k"]).abs() <= 1).all()),
          f"{len(nl_iys)} fiscal years")
    # cross-table sanity: NEET unemployed + NILF components add to the NEET sub-total within rounding
    t = neet[(neet["education"] == "Total, all education levels") & neet["value_pct"].notna()]
    piv = t.pivot_table(index=["geo", "year", "age_group", "gender"], columns="lfs_status", values="value_pct")
    sub = "Sub-total, not in employment, education or training (NEET)"
    parts = ["Unemployed, Not in employment, education or training (NEET)",
             "Not in the labour force, Not in employment, education or training (NEET)"]
    piv = piv.dropna(subset=[sub] + parts)
    gap = (piv[parts].sum(axis=1) - piv[sub]).abs()
    check("fact_neet: unemployed + not-in-labour-force NEET = NEET sub-total (+-1 pt rounding)",
          bool((gap <= 1.0).all()), f"{len(piv)} cells, max gap {gap.max():.1f}")

    if not offline:
        samp = pd.concat([
            neet[(neet["geo"].isin([FOCUS, BENCHMARK])) & (neet["is_neet_total"] == 1) & (neet["gender"] == "Total")
                 & (neet["age_group"] == "Total, 15 to 29 years") & (neet["education"] == "Total, all education levels")],
            lab[(lab["geo"].isin([FOCUS, BENCHMARK])) & (lab["age_group"] == "15 to 24 years") & (lab["gender"] == "Total")
                & lab["characteristic"].isin(["Unemployment rate", "Employment rate", "Participation rate"])]
            .rename(columns={"value": "value_pct"}),
            li[(li["geo"].isin([FOCUS, BENCHMARK])) & (li["income_line"] == "Market basket measure, 2023 base")
               & li["person_group"].isin(["Persons under 18 years", "Persons 18 to 64 years"])],
        ])[["vector", "year", "value_pct"]]
        try:
            api = reconcile(sorted(samp["vector"].unique()))
            m = samp.merge(api, on=["vector", "year"], how="inner")
            bad = m[(m["value_pct"] - m["api_value"]).abs() > 0.05]
            check("reconciliation: processed values match StatCan Web Data Service", len(m) > 0 and bad.empty,
                  f"{len(m)} vector-years compared, {len(bad)} mismatches")
            m.to_csv(META_DIR / "reconciliation_sample.csv", index=False)
        except Exception as e:
            check("reconciliation: StatCan Web Data Service reachable", False, str(e))

    with open(META_DIR / "validation_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["check", "result", "detail"])
        w.writeheader()
        w.writerows(results)
    failed = [r for r in results if r["result"] == "FAIL"]
    print(f"  {len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        sys.exit("Validation failed")


if __name__ == "__main__":
    main(offline="--offline" in sys.argv)
