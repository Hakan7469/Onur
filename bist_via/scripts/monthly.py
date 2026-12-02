#!/usr/bin/env python3
"""Faz 7 monthly follow-up. --aylik is the E1 one-shot. No orders."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from analysis.engine import run_analysis  # noqa: E402
from analysis.score import run_scores  # noqa: E402
from db.store import connect, ensure_schema, summary  # noqa: E402
from decision.engine import run_decisions  # noqa: E402
from decision.report import write_reports as write_karar  # noqa: E402
from followup.engine import run_followup  # noqa: E402
from followup.report import write_reports  # noqa: E402
from portfolio.engine import run_portfolio  # noqa: E402
from portfolio.report import write_reports as write_portfoy  # noqa: E402


def _holdings(conn) -> list[str]:
    return [r[0] for r in conn.execute("SELECT ticker FROM portfolio_position")]


def _try(label: str, fn) -> dict[str, Any]:
    try:
        out = fn()
        print(label, out if not isinstance(out, dict) else {k: out.get(k) for k in list(out)[:6]}, flush=True)
        return out if isinstance(out, dict) else {"result": out}
    except Exception as exc:
        rec = {"status": "fail", "error": str(exc)[:300]}
        print(label, rec, flush=True)
        return rec


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--aylik",
        action="store_true",
        help="E1 tek komut: evren+KAP+holding fiyat/finans+analiz+skor+karar+portföy+izleme",
    )
    p.add_argument("--live-universe", action="store_true")
    p.add_argument("--live-kap", action="store_true")
    p.add_argument("--live-holding-prices", action="store_true")
    p.add_argument("--live-holding-financials", action="store_true")
    p.add_argument("--recompute", action="store_true")
    args = p.parse_args()
    if args.aylik:
        args.live_universe = True
        args.live_kap = True
        args.live_holding_prices = True
        args.live_holding_financials = True
        args.recompute = True

    conn = connect()
    ensure_schema(conn)
    live: dict[str, Any] = {}

    if args.live_universe:
        from ingestion.universe import ingest_universe

        live["universe"] = _try("universe", lambda: ingest_universe(conn))
    if args.live_kap:
        from ingestion.kap import ingest_kap_disclosures

        live["kap"] = _try("kap", lambda: ingest_kap_disclosures(conn))
    holds = _holdings(conn)
    if args.live_holding_prices:
        from ingestion.prices import ingest_prices

        live["holding_prices"] = _try(
            "holding_prices",
            lambda: ingest_prices(conn, holds, skip_existing=False),
        )
    if args.live_holding_financials:
        from ingestion.financials import ingest_financials

        live["holding_financials"] = _try(
            "holding_financials",
            lambda: ingest_financials(conn, holds, skip_existing=False),
        )
    if args.recompute:
        live["analysis"] = _try("analysis", lambda: run_analysis(conn, refresh_cpi=True))
        live["scores"] = _try("scores", lambda: run_scores(conn))
        live["decisions"] = _try("decisions", lambda: run_decisions(conn))
        live["portfolio"] = _try("portfolio", lambda: run_portfolio(conn))
        live["karar_reports"] = _try(
            "karar_reports", lambda: write_karar(conn, ROOT / "reporting")
        )
        live["portfoy_reports"] = _try(
            "portfoy_reports", lambda: write_portfoy(conn, ROOT / "reporting")
        )

    payload = run_followup(conn)
    payload["reports"] = write_reports(conn, payload, ROOT / "reporting")
    payload["live"] = live
    payload["aylik"] = bool(args.aylik)
    payload["db"] = summary(conn)
    conn.close()
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
