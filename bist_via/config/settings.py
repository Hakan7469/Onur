from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DB_PATH = ROOT / "data" / "bist_via.db"
SCHEMA_PATH = ROOT / "db" / "schema.sql"

# Never log or print the key. Only whether it is present.
EVDS_KEY_PRESENT = bool(os.environ.get("EVDS_API_KEY", "").strip())


def evds_api_key() -> str | None:
    value = os.environ.get("EVDS_API_KEY", "").strip()
    return value or None
