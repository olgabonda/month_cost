from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

PRICES_FILE = DATA_DIR / "prices.csv"
PURCHASES_FILE = DATA_DIR / "purchases.csv"
REPORT_FILE = OUTPUT_DIR / "budget_report.txt"