#!/usr/bin/env python3
"""Faz 2: fill SQLite from live sources. No valuation, no AL/SAT, no TMS 29 rewrite.

Usage:
  .venv/bin/python scripts/ingest.py faz2           # XU100 + KAP + E2 test financials/prices
  .venv/bin/python scripts/ingest.py faz2 --xu100   # same + financials/prices for full XU100
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from config.settings import TEST_TICKERS  # noqa: E402
from db.store import connect, ensure_schema, summary, xu100_tickers  # noqa: E402
from ingestion.evds import ingest_evds  # noqa: E402
from ingestion.financials import ingest_financials  # noqa: E402
from ingestion.kap import ingest_kap_companies, ingest_kap_disclosures  # noqa: E402
from ingestion.prices import ingest_prices  # noqa: E402
from ingestion.universe import ingest_universe  # noqa: E402


def _tickers(conn, xu100: bool) -> list[str]:
    if xu100:
        t = xu100_tickers(conn)
        if not t:
            raise SystemExit("XU100 empty — run universe first")
        return t
    return list(TEST_TICKERS)


def cmd_faz2(xu100: bool) -> dict:
    conn = connect()
    ensure_schema(conn)
    out = {"universe": ingest_universe(conn)}
    print("universe", out["universe"], flush=True)
    out["kap_companies"] = ingest_kap_companies(conn)
    print("kap_companies", out["kap_companies"], flush=True)
    tickers = _tickers(conn, xu100)
    print(f"financials/prices tickers n={len(tickers)}", flush=True)
    out["financials"] = ingest_financials(conn, tickers)
    print("financials", {k: out["financials"][k] for k in ("status", "rows") if k in out["financials"]}, flush=True)
    out["prices"] = ingest_prices(conn, tickers)
    print("prices", {k: out["prices"][k] for k in ("status", "rows") if k in out["prices"]}, flush=True)
    out["kap_disclosures"] = ingest_kap_disclosures(conn)
    print("kap_disclosures", out["kap_disclosures"], flush=True)
    out["evds"] = ingest_evds(conn)
    print("evds", out["evds"], flush=True)
    out["db"] = summary(conn)
    conn.close()
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["faz2", "universe", "financials", "prices", "kap", "evds", "summary"])
    p.add_argument("--xu100", action="store_true", help="use live XU100 list instead of E2 test five")
    p.add_argument("--refresh", action="store_true", help="do not skip tickers that already have rows")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    if args.command == "faz2":
        conn.close()
        result = cmd_faz2(args.xu100)
    elif args.command == "universe":
        result = ingest_universe(conn)
        conn.close()
    elif args.command == "financials":
        result = ingest_financials(
            conn, _tickers(conn, args.xu100), skip_existing=not args.refresh
        )
        conn.close()
    elif args.command == "prices":
        result = ingest_prices(
            conn, _tickers(conn, args.xu100), skip_existing=not args.refresh
        )
        conn.close()
    elif args.command == "kap":
        result = {
            "companies": ingest_kap_companies(conn),
            "disclosures": ingest_kap_disclosures(conn),
        }
        conn.close()
    elif args.command == "evds":
        result = ingest_evds(conn)
        conn.close()
    else:
        result = summary(conn)
        conn.close()
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
