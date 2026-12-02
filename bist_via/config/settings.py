from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT / "vendor"))

DB_PATH = ROOT / "data" / "bist_via.db"
SCHEMA_PATH = ROOT / "db" / "schema.sql"

# E2 test set (locked). Not a fake BIST 100.
TEST_TICKERS = ("THYAO", "EREGL", "TUPRS", "AKBNK", "BIMAS")

INDEX_CODE = "XU100"
FINANCIAL_START_YEAR = 2016  # 5–10y priority; 2016–2026 ≈ 10y
FINANCIAL_END_YEAR = 2026
PRICE_PERIOD = "10y"
REQUEST_SLEEP_S = 0.7
USER_AGENT = "BIST-VIA/faz2 personal-research (this-machine only; no redistrib)"

# Never log or print the key. Only whether it is present.
EVDS_KEY_PRESENT = bool(os.environ.get("EVDS_API_KEY", "").strip())


def evds_api_key() -> str | None:
    value = os.environ.get("EVDS_API_KEY", "").strip()
    return value or None
