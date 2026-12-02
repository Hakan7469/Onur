#!/usr/bin/env python3
"""Faz 7: monthly follow-up. Optional live universe/KAP/holding prices. No orders."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from analysis.score import run_scores  # noqa: E402
from db.store import connect, ensure_schema, summary  # noqa: E402
from decision.engine import run_decisions  # noqa: E402
from followup.engine import run_followup  # noqa: E402
from followup.report import write_reports  # noqa: E402
from portfolio.engine import run_portfolio  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--live-universe", action="store_true", help="E1/B1: refresh XU100 CSV")
    p.add_argument("--live-kap", action="store_true")
    p.add_argument("--live-holding-prices", action="store_true", help="re-fetch adj close for paper holdings")
    p.add_argument("--recompute", action="store_true", help="score + decide + portfolio after live fetches")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    live = {}
    if args.live_universe:
        from ingestion.universe import ingest_universe

        live["universe"] = ingest_universe(conn)
        print("universe", live["universe"], flush=True)
    if args.live_kap:
        from ingestion.kap import ingest_kap_disclosures

        live["kap"] = ingest_kap_disclosures(conn)
        print("kap", {k: live["kap"].get(k) for k in ("status", "rows") if k in live["kap"]}, flush=True)
    if args.live_holding_prices:
        from ingestion.prices import ingest_prices

        holds = [r[0] for r in conn.execute("SELECT ticker FROM portfolio_position")]
        live["holding_prices"] = ingest_prices(conn, holds, skip_existing=False)
        print("holding_prices", live["holding_prices"].get("status"), flush=True)
    if args.recompute:
        live["scores"] = run_scores(conn)
        live["decisions"] = run_decisions(conn)
        live["portfolio"] = run_portfolio(conn)
        print("recompute", {k: live[k].get("status") for k in ("scores", "decisions", "portfolio")}, flush=True)
    payload = run_followup(conn)
    payload["reports"] = write_reports(conn, payload, ROOT / "reporting")
    payload["live"] = live
    payload["db"] = summary(conn)
    conn.close()
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
