#!/usr/bin/env python3
"""Faz 6: proposed balanced sleeve. No orders. D1/D3/D4 CLI overrides."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from config.settings import (  # noqa: E402
    PORTFOLIO_CAPITAL_TRY,
    PORTFOLIO_FAMILY_CAP,
    PORTFOLIO_MAX_NAMES,
    PORTFOLIO_MAX_WEIGHT,
    PORTFOLIO_MIN_CASH,
)
from db.store import connect, ensure_schema, summary  # noqa: E402
from portfolio.engine import run_portfolio  # noqa: E402
from portfolio.report import write_reports  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--capital", type=float, default=PORTFOLIO_CAPITAL_TRY, help="D1 örnek TL")
    p.add_argument("--max-names", type=int, default=PORTFOLIO_MAX_NAMES, help="D3")
    p.add_argument("--max-weight", type=float, default=PORTFOLIO_MAX_WEIGHT)
    p.add_argument("--family-cap", type=float, default=PORTFOLIO_FAMILY_CAP)
    p.add_argument("--min-cash", type=float, default=PORTFOLIO_MIN_CASH, help="D4")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    result = run_portfolio(
        conn,
        capital_try=args.capital,
        max_names=args.max_names,
        max_weight=args.max_weight,
        family_cap=args.family_cap,
        min_cash=args.min_cash,
    )
    result["reports"] = write_reports(conn, ROOT / "reporting")
    result["holdings"] = [
        dict(r)
        for r in conn.execute(
            "SELECT ticker, family, weight, amount_try, quality_score, mos_graham "
            "FROM portfolio_position ORDER BY ticker"
        )
    ]
    result["skipped_by_reason"] = dict(
        conn.execute(
            "SELECT skip_reason, COUNT(*) FROM portfolio_skipped GROUP BY skip_reason"
        )
    )
    result["db"] = summary(conn)
    conn.close()
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
