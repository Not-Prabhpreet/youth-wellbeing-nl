"""Checks on the processed data and the findings. Run: python -m pytest"""
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
NL, CA = "Newfoundland and Labrador", "Canada"


@pytest.fixture(scope="module")
def neet():
    return pd.read_csv(P / "fact_neet.csv")


@pytest.fixture(scope="module")
def metrics():
    return json.loads((P / "metrics.json").read_text(encoding="utf-8"))


def neet_value(neet, geo, year, age="Total, 15 to 29 years", gender="Total"):
    r = neet[(neet.geo == geo) & (neet.year == year) & (neet.age_group == age) & (neet.gender == gender)
             & (neet.education == "Total, all education levels") & (neet.is_neet_total == 1)]
    assert len(r) == 1
    return r.value_pct.iloc[0]


def test_published_neet_values(neet):
    # values read from StatCan table 37-10-0196-01 (Oct 2026 release)
    assert neet_value(neet, NL, 2026) == 15
    assert neet_value(neet, CA, 2026) == 12
    assert neet_value(neet, NL, 2019) == 17


def test_suppressed_values_stay_blank(neet):
    flagged = neet[neet.value_status != "published"]
    assert len(flagged) > 0
    assert flagged.value_pct.isna().all()


def test_low_income_flagged_not_zero():
    li = pd.read_csv(P / "fact_low_income.csv")
    pei = li[(li.geo == "Prince Edward Island") & (li.year == 2021) & (li.person_group == "Persons under 18 years")
             & (li.income_line == "Market basket measure, 2023 base")]
    assert pei.value_pct.isna().all() and (pei.value_status == "too unreliable to publish").all()


def test_mbm_bases_not_mixed():
    li = pd.read_csv(P / "fact_low_income.csv")
    assert li.groupby(["geo", "year", "person_group", "income_line"]).size().max() == 1
    assert li[li.income_line == "Market basket measure, 2023 base"].year.min() == 2020


def test_iys_rate_matches_counts():
    iys = pd.read_csv(P / "fact_iys.csv")
    h = iys[(iys.breakdown == "Not applicable") & iys.rate_per_100k.notna()]
    assert ((h.youth_served / h.youth_population * 1e5 - h.rate_per_100k).abs() <= 1).all()


def test_gap_is_nl_minus_canada(metrics, neet):
    y = metrics["neet"]["latest_year"]
    assert metrics["neet"]["gap_latest"]["diff_pts"] == neet_value(neet, NL, y) - neet_value(neet, CA, y)


def test_findings_complete(metrics):
    assert 3 <= len(metrics["findings"]) <= 5
    for f in metrics["findings"]:
        for k in ("source", "filters", "calculation", "caveat", "follow_up"):
            assert f[k], (f["id"], k)


def test_no_housing_estimate_for_nl(metrics):
    assert metrics["housing"]["nl_estimate"] is None
