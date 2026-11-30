"""Step 2: raw downloads -> tidy facts in data/processed/.

Rules applied to every StatCan table:
  * keep provinces + Canada, years from START_YEAR (or the series start, if later)
  * keep the published age/gender labels exactly; only add short codes next to them
  * a status flag is never turned into a number: '..' (not available), 'x' (suppressed),
    'F' (too unreliable) leave VALUE empty and are carried in value_status
  * StatCan quality flags A-E (low income table) are kept in quality_flag
"""
import re

import pandas as pd

from config import ATLANTIC, GEOS, GEO_NAMES, META_DIR, PROCESSED_DIR, RAW_DIR, START_YEAR

STATUS = {"..": "not available", "x": "suppressed (confidentiality)", "F": "too unreliable to publish",
          "...": "not applicable"}
QUALITY = {"A": "Excellent (CV < 2%)", "B": "Very good (CV 2-4%)", "C": "Good (CV 4-8%)",
           "D": "Acceptable (CV 8-16%)", "E": "Use with caution (CV 16-33.3%)"}
GENDER = {"Total - Gender": "Total", "Men+": "Men+", "Women+": "Women+"}


def read_statcan(pid):
    df = pd.read_csv(RAW_DIR / f"{pid}.csv", low_memory=False, encoding="utf-8-sig")
    df = df[df["GEO"].isin(GEO_NAMES) & (df["REF_DATE"].astype(int) >= START_YEAR)].copy()
    df["REF_DATE"] = df["REF_DATE"].astype(int)
    return df


def status_cols(df):
    st = df["STATUS"].fillna("").astype(str).str.strip()
    is_flag = st.isin(list(STATUS))
    df["value_status"] = st.where(is_flag, "").map(lambda s: STATUS.get(s, "published"))
    df.loc[is_flag, "VALUE"] = pd.NA
    df["quality_flag"] = st.where(st.isin(list(QUALITY)), "")
    return df


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def neet():
    df = status_cols(read_statcan("37100196"))
    # Education breakdowns are only published for 25-29 (table note 12); other combinations are all '..'.
    df = df[(df["Educational attainment level"] == "Total, all education levels") | (df["Age group"] == "25 to 29 years")]
    keys = ["REF_DATE", "GEO", "Educational attainment level", "Labour force and education status", "Age group", "Gender"]
    p = df[df["Statistics"] == "Proportion"][keys + ["VALUE", "value_status", "VECTOR"]]
    se = df[df["Statistics"] == "Standard error"][keys + ["VALUE"]].rename(columns={"VALUE": "standard_error"})
    out = p.merge(se, on=keys, how="left")
    out = out.rename(columns={"REF_DATE": "year", "GEO": "geo", "Educational attainment level": "education",
                              "Labour force and education status": "lfs_status", "Age group": "age_group",
                              "Gender": "gender", "VALUE": "value_pct", "VECTOR": "vector"})
    out["gender"] = out["gender"].map(GENDER)
    out["is_neet_total"] = out["lfs_status"].str.startswith("Sub-total").astype(int)
    out["reference_period"] = out["year"].astype(str) + " Jan-Mar average"
    out["source_id"] = "A"
    return out.sort_values(["geo", "year", "age_group", "gender", "education", "lfs_status"])


LABOUR_AGES = ["15 to 24 years", "15 to 19 years", "20 to 24 years", "25 to 29 years", "25 to 54 years",
               "15 years and over"]


def labour():
    df = status_cols(read_statcan("14100327"))
    df = df[df["Age group"].isin(LABOUR_AGES)]
    out = df.rename(columns={"REF_DATE": "year", "GEO": "geo", "Labour force characteristics": "characteristic",
                             "Gender": "gender", "Age group": "age_group", "VALUE": "value", "UOM": "unit",
                             "VECTOR": "vector"})
    out["gender"] = out["gender"].map(GENDER)
    out["indicator_id"] = out["characteristic"].map(snake)
    out["source_id"] = "B"
    cols = ["year", "geo", "age_group", "gender", "characteristic", "indicator_id", "value", "unit",
            "value_status", "vector", "source_id"]
    return out[cols].sort_values(["geo", "year", "age_group", "gender", "characteristic"])


LOW_INCOME_GROUPS = ["All persons", "Persons under 18 years", "Persons 18 to 64 years",
                     "Non-seniors not in an economic family", "Men+, 18 to 64 years", "Women+, 18 to 64 years"]
GROUP_LABELS = {"All persons": "Everyone", "Persons under 18 years": "Children under 18",
                "Persons 18 to 64 years": "Adults 18 to 64",
                "Non-seniors not in an economic family": "Adults under 65 living alone or with non-family",
                "Men+, 18 to 64 years": "Men 18 to 64", "Women+, 18 to 64 years": "Women 18 to 64"}
LOW_INCOME_LINES = ["Market basket measure, 2023 base", "Market basket measure, 2018 base",
                    "Low income measure after tax"]


def low_income():
    df = status_cols(read_statcan("11100135"))
    df = df[df["Persons in low income"].isin(LOW_INCOME_GROUPS) & df["Low income lines"].isin(LOW_INCOME_LINES)
            & df["Statistics"].isin(["Percentage of persons in low income", "Number of persons in low income"])]
    df["statistic"] = df["Statistics"].map({"Percentage of persons in low income": "percent",
                                            "Number of persons in low income": "number"})
    keys = ["REF_DATE", "GEO", "Persons in low income", "Low income lines"]
    pct = df[df["statistic"] == "percent"][keys + ["VALUE", "value_status", "quality_flag", "VECTOR"]]
    num = df[df["statistic"] == "number"][keys + ["VALUE"]].rename(columns={"VALUE": "persons"})
    out = pct.merge(num, on=keys, how="left").rename(columns={
        "REF_DATE": "year", "GEO": "geo", "Persons in low income": "person_group", "Low income lines": "income_line",
        "VALUE": "value_pct", "VECTOR": "vector"})
    out["quality_label"] = out["quality_flag"].map(QUALITY).fillna("")
    out["line_short"] = out["income_line"].map({"Market basket measure, 2023 base": "MBM 2023 base",
                                                "Market basket measure, 2018 base": "MBM 2018 base",
                                                "Low income measure after tax": "LIM-AT"})
    out["group_label"] = out["person_group"].map(GROUP_LABELS)
    out["source_id"] = "C"
    return out.sort_values(["geo", "income_line", "person_group", "year"])


def iys():
    raw = pd.read_excel(RAW_DIR / "cihi_iys_indicator.xlsx", sheet_name="Table 1", header=1, dtype=str)
    raw = raw[raw["Indicator"].notna() & raw["Place or organization"].notna()]
    raw = raw[raw["Place or organization"].isin(GEO_NAMES + ["Yukon", "Northwest Territories", "Nunavut"])]

    def num(s):
        s = s.fillna("").str.replace(",", "").str.strip()
        return pd.to_numeric(s.where(s.str.fullmatch(r"-?\d+(\.\d+)?"), None))

    def flag(s):
        s = s.fillna("").str.strip()
        return s.where(s.isin(["Suppressed", "Not applicable"]), "").replace("", None)

    out = pd.DataFrame({
        "geo": raw["Place or organization"],
        "fiscal_year": raw["Time frame"].str.replace("–", "-", regex=False).str.replace("–", "-", regex=False),
        "breakdown": raw["Level 1 breakdown"], "breakdown_value": raw["Level 1 breakdown value"],
        "rate_per_100k": num(raw["Crude rate"]), "coverage": raw["Crude rate: Data coverage"].where(
            raw["Crude rate: Data coverage"].isin(["Complete data coverage", "Partial data coverage"])),
        "youth_served": num(raw["Numerator"]), "youth_population": num(raw["Denominator"]),
        "visits": num(raw["Volume of visits to IYS"]), "sites": num(raw["Number of IYS sites"]),
        "numerator_status": flag(raw["Numerator"]),
    })
    out["fiscal_year_start"] = out["fiscal_year"].str[:4].astype(int)
    out["value_status"] = out["rate_per_100k"].notna().map({True: "published", False: "not reported"})
    out["source_id"] = "G"
    return out.reset_index(drop=True)


def dim_geography():
    rows = []
    for i, (name, code, atl) in enumerate(GEOS):
        group = "Newfoundland and Labrador" if code == "NL" else "Canada" if code == "CA" else \
            "Other Atlantic" if atl else "Other provinces"
        short = {"CA": "Canada", "PE": "PEI"}.get(code, code)
        rows.append({"geo": name, "geo_code": code, "geo_short": short, "is_atlantic": int(atl), "geo_group": group,
                     "geo_sort": i + 1})
    for i, t in enumerate(["Yukon", "Northwest Territories", "Nunavut"]):
        rows.append({"geo": t, "geo_code": ["YT", "NT", "NU"][i], "geo_short": ["YT", "NT", "NU"][i], "is_atlantic": 0,
                     "geo_group": "Territories",
                     "geo_sort": 20 + i})
    return pd.DataFrame(rows)


def context_housing():
    df = pd.read_csv(META_DIR / "context_housing.csv")
    df["period"] = df["period"].astype(str)
    return df


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    outs = {"fact_neet": neet(), "fact_labour": labour(), "fact_low_income": low_income(), "fact_iys": iys(),
            "context_housing": context_housing(), "dim_geography": dim_geography()}
    for name, df in outs.items():
        df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False, encoding="utf-8")
        print(f"  {name:<18} {len(df):>6} rows")
    assert set(ATLANTIC) <= set(outs["fact_labour"]["geo"])


if __name__ == "__main__":
    main()
