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

# Faz 6 portfolio. D2 balanced is locked. D1/D3/D4 are documented defaults, not user-locked.
PORTFOLIO_CAPITAL_TRY = 1_000_000.0  # D1 örnek sermaye; gerçek cüzdan değil
PORTFOLIO_MAX_NAMES = 10  # D3
PORTFOLIO_MAX_WEIGHT = 0.12
PORTFOLIO_FAMILY_CAP = 0.40  # en fazla ~4/10 aynı aile
PORTFOLIO_MIN_CASH = 0.15  # D4 nakit tamponu
PORTFOLIO_STYLE = "balanced"  # D2 kilit


def evds_api_key() -> str | None:
    value = os.environ.get("EVDS_API_KEY", "").strip()
    return value or None
