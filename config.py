from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def run_output_dir(run_date: date) -> Path:
    """Directory for a single pipeline run: data/YYYY-MM-DD/"""
    path = DATA_DIR / run_date.isoformat()
    path.mkdir(parents=True, exist_ok=True)
    return path

NSE_BASE = "https://www.nse.co.ke"
NSE_DATASERVICES_AJAX = f"{NSE_BASE}/dataservices/wp-admin/admin-ajax.php"
NSE_MAIN_AJAX = f"{NSE_BASE}/wp-admin/admin-ajax.php"
NSE_MARKET_STATS_URL = f"{NSE_BASE}/dataservices/market-statistics/"

KENYA_LAW_BASE = "https://new.kenyalaw.org"
KENYA_LAW_GAZETTES_URL = f"{KENYA_LAW_BASE}/gazettes"

SECTORS = {
    "agric": "AGRICULTURAL",
    "auto": "AUTOMOBILES",
    "bank": "BANKING",
    "comm": "COMMERCIAL",
    "const": "CONSTRUCTION",
    "energy": "ENERGY",
    "insr": "INSURANCE",
    "invest": "INVESTMENT",
    "investse": "INVESTMENT SERVICES",
    "manu": "MANUFACTURING",
    "tele": "TELECOMMUNICATION",
    "real": "REAL ESTATE",
    "exchange": "ETF",
}

NSE_NEWS_FEEDS = {
    "listed_company_announcements": 15,
    "press_releases": 1,
    "corporate_actions": 34,
}

USER_AGENT = "Mozilla/5.0 (compatible; NSE-Data-Pipeline/1.0)"
REQUEST_TIMEOUT = 60
GAZETTE_LOOKBACK_DAYS = 14
GAZETTE_MAX_PDF_DOWNLOADS = 10
NEWS_LOOKBACK_YEARS = 1
