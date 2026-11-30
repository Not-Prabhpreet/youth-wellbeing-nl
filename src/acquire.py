"""Step 1: download the raw sources and write the source manifest.

    python src/acquire.py            # download anything missing, then checksum everything
    python src/acquire.py --refresh  # re-download every source

Raw files land in data/raw/ unchanged (StatCan zips are extracted next to the zip).
Every source gets a row in data/metadata/source_manifest.csv with its URLs, retrieval
date, licence, SHA-256 and status. A failed core source stops the pipeline; nothing is
skipped silently.
"""
import csv
import datetime as dt
import hashlib
import sys
import urllib.request
import zipfile

from config import META_DIR, RAW_DIR, STATCAN_CSV, STATCAN_LICENCE

UA = {"User-Agent": "Mozilla/5.0 (youth-wellbeing-nl data pipeline)"}
CIHI_TERMS = ("CIHI terms of use (https://www.cihi.ca/en/terms-of-use): reproduction for non-commercial "
              "purposes with attribution. Raw workbook not redistributed; only derived aggregates.")

SOURCES = [
    dict(id="A", provider="Statistics Canada", table="37-10-0196-01", core=True,
         title="Percentage of 15- to 29-year-olds in education and not in education, by labour force status, "
               "highest level of education attained, age group and gender",
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710019601",
         url=STATCAN_CSV.format(pid="37100196"), file="37100196-eng.zip", licence=STATCAN_LICENCE,
         notes="Labour Force Survey. Provincial NEET rates are the January-March average. Values rounded to whole %; "
               "standard errors published alongside."),
    dict(id="B", provider="Statistics Canada", table="14-10-0327-01", core=True,
         title="Labour force characteristics by gender and detailed age group, annual",
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410032701",
         url=STATCAN_CSV.format(pid="14100327"), file="14100327-eng.zip", licence=STATCAN_LICENCE,
         notes="Labour Force Survey annual averages. Canada excludes the territories. Counts in thousands."),
    dict(id="C", provider="Statistics Canada", table="11-10-0135-01", core=True,
         title="Low income statistics by age, gender and economic family type",
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1110013501",
         url=STATCAN_CSV.format(pid="11100135"), file="11100135-eng.zip", licence=STATCAN_LICENCE,
         notes="Canadian Income Survey. No youth age band is published: closest groups are under 18 and 18 to 64. "
               "Quality flags A-E by coefficient of variation."),
    dict(id="G", provider="Canadian Institute for Health Information", table="Indicator 885", core=False,
         title="Youth age 12 to 25 who accessed Integrated Youth Services for mental health, substance use and "
               "well-being support",
         landing="https://www.cihi.ca/en/indicators/youth-age-12-to-25-who-accessed-integrated-youth-services-for-"
                 "mental-health-substance-use-and-well",
         url="https://www.cihi.ca/sites/default/files/document/data-file/885-youth-age-12-to-25-who-accessed-"
             "integrated-youth-services-for-mental-health-substance-use-and-well-being-support-data-table-en.xlsx",
         file="cihi_iys_indicator.xlsx", licence=CIHI_TERMS,
         notes="Fiscal years 2022-2023 to 2025-2026. Crude rate per 100,000 youth. Coverage flag per jurisdiction."),
]

# Sources reviewed but not downloaded by script (context figures are transcribed by hand, with citation,
# into data/metadata/context_housing.csv).
MANUAL = [
    dict(id="D", provider="Statistics Canada", table="98-10-0113-01", core=False,
         title="Census 2021: Market Basket Measure poverty status by age and family characteristics",
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=9810011301",
         url=STATCAN_CSV.format(pid="98100113"), file="", licence=STATCAN_LICENCE,
         notes="Not used. Full CSV is 1.9 GB; income reference year is 2020, a year distorted by pandemic "
               "benefits, so a census-division snapshot would not be comparable with the annual series."),
    dict(id="E", provider="Housing, Infrastructure and Communities Canada", table="National Shelter Study 2025",
         title="Homelessness data snapshot: The National Shelter Study 2025 Update",
         landing="https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/"
                 "data-shelter-2025-donnees-refuge-eng.html",
         url="", file="", licence="Government of Canada terms (https://www.canada.ca/en/transparency/terms.html)",
         notes="National figures only; no provincial breakdown. Figures transcribed from the page's text tables."),
    dict(id="F", provider="Housing, Infrastructure and Communities Canada", table="Youth homelessness snapshot",
         title="Homelessness Data Snapshot: Youth homelessness in Canada (2020-2022 Point-in-Time Counts)",
         landing="https://housing-infrastructure.canada.ca/homelessness-sans-abri/reports-rapports/"
                 "youth-homelessness-2024-itinerance-jeunes-eng.html",
         url="", file="", licence="Government of Canada terms (https://www.canada.ca/en/transparency/terms.html)",
         notes="National point-in-time survey, 87 communities. No NL estimate published."),
]

FIELDS = ["source_id", "provider", "table_id", "title", "landing_url", "download_url", "file_name",
          "retrieved_utc", "bytes", "sha256", "licence", "notes", "status"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    req = urllib.request.Request(url, headers=UA)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as fh:
        while chunk := r.read(1 << 20):
            fh.write(chunk)
    tmp.replace(dest)


def main(refresh=False):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)
    rows, failed = [], []
    for s in SOURCES:
        dest = RAW_DIR / s["file"]
        status = "ok"
        try:
            if refresh or not dest.exists():
                print(f"  downloading {s['table']} ...")
                download(s["url"], dest)
            if dest.suffix == ".zip":
                with zipfile.ZipFile(dest) as z:
                    z.extractall(RAW_DIR)
        except Exception as e:  # log and carry on so every failure is reported at once
            status = f"failed: {e}"
            failed.append((s, e))
        ok = dest.exists() and status == "ok"
        rows.append({
            "source_id": s["id"], "provider": s["provider"], "table_id": s["table"], "title": s["title"],
            "landing_url": s["landing"], "download_url": s["url"], "file_name": s["file"],
            "retrieved_utc": dt.datetime.fromtimestamp(dest.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
            if ok else "", "bytes": dest.stat().st_size if ok else "", "sha256": sha256(dest) if ok else "",
            "licence": s["licence"], "notes": s["notes"], "status": status})
        print(f"  {s['table']:<16} {status}")
    for s in MANUAL:
        rows.append({"source_id": s["id"], "provider": s["provider"], "table_id": s["table"], "title": s["title"],
                     "landing_url": s["landing"], "download_url": s["url"], "file_name": s["file"],
                     "retrieved_utc": "", "bytes": "", "sha256": "", "licence": s["licence"], "notes": s["notes"],
                     "status": "manual / context only" if s["id"] != "D" else "reviewed, not used"})
    with open(META_DIR / "source_manifest.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"  manifest: {len(rows)} sources -> data/metadata/source_manifest.csv")
    core_failed = [s["table"] for s, _ in failed if s["core"]]
    if core_failed:
        sys.exit(f"Core source(s) failed to download: {', '.join(core_failed)}")
    for s, e in failed:
        print(f"  WARNING: optional source {s['table']} unavailable ({e}); its pages will show an empty state.")


if __name__ == "__main__":
    main(refresh="--refresh" in sys.argv)
