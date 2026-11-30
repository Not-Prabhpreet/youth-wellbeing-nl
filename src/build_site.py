"""Step 5: build the public web dashboard (site/index.html) from metrics.json and series.json.

The page is a single static file with the data inlined, so it works on GitHub Pages or
opened straight from disk. Published by .github/workflows/pages.yml on every push to main.
"""
import csv
import datetime as dt
import json

from config import META_DIR, METRICS_JSON, PROCESSED_DIR, ROOT, SITE_DIR

REPO = "https://github.com/Not-Prabhpreet/youth-wellbeing-nl"


def main():
    tpl = (ROOT / "src" / "site_template.html").read_text(encoding="utf-8")
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    series = (PROCESSED_DIR / "series.json").read_text(encoding="utf-8")
    with open(META_DIR / "source_manifest.csv", encoding="utf-8") as fh:
        sources = [{k: r[k] for k in ("source_id", "provider", "table_id", "title", "landing_url", "retrieved_utc",
                                      "status")} for r in csv.DictReader(fh)]
    refreshed = max((s["retrieved_utc"] for s in sources if s["retrieved_utc"]), default="")[:10] or \
        dt.date.today().isoformat()
    html = (tpl.replace("__SERIES__", series)
               .replace("__METRICS__", json.dumps(metrics, default=str))
               .replace("__SOURCES__", json.dumps(sources))
               .replace("__REPO__", REPO)
               .replace("__REFRESHED__", refreshed))
    SITE_DIR.mkdir(exist_ok=True)
    (SITE_DIR / "index.html").write_text(html, encoding="utf-8")
    (SITE_DIR / ".nojekyll").write_text("")
    print(f"  site/index.html ({len(html) // 1024} KB)")


if __name__ == "__main__":
    main()
