"""Shared paths, geography and source settings. Every script imports from here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
META_DIR = ROOT / "data" / "metadata"
DOCS_DIR = ROOT / "docs"
FIG_DIR = DOCS_DIR / "figures"
SITE_DIR = ROOT / "site"
POWERBI_DIR = ROOT / "powerbi"
METRICS_JSON = PROCESSED_DIR / "metrics.json"

# Geography kept in every fact. Order = display order.
GEOS = [
    ("Newfoundland and Labrador", "NL", True),
    ("Prince Edward Island", "PE", True),
    ("Nova Scotia", "NS", True),
    ("New Brunswick", "NB", True),
    ("Quebec", "QC", False),
    ("Ontario", "ON", False),
    ("Manitoba", "MB", False),
    ("Saskatchewan", "SK", False),
    ("Alberta", "AB", False),
    ("British Columbia", "BC", False),
    ("Canada", "CA", False),
]
GEO_NAMES = [g[0] for g in GEOS]
ATLANTIC = [g[0] for g in GEOS if g[2]]
FOCUS, BENCHMARK = "Newfoundland and Labrador", "Canada"
START_YEAR = 2015          # analysis window starts here where the series allows it
PRE_PANDEMIC_YEAR = 2019   # baseline for "pre-pandemic vs recent" comparisons

STATCAN_CSV = "https://www150.statcan.gc.ca/n1/tbl/csv/{pid}-eng.zip"
STATCAN_LICENCE = "Statistics Canada Open Licence (https://www.statcan.gc.ca/en/terms-conditions/open-licence)"

# Colors (validated reference palette, light mode)
NL_COLOR, CA_COLOR, ATL_COLOR, OTHER_COLOR = "#2a78d6", "#52514e", "#eb6834", "#b4b2ab"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e4df"
