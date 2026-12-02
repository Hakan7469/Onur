#!/usr/bin/env python3
"""Faz 3: financial analysis on as-reported data. No valuation, no AL/SAT."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from analysis.engine import run_analysis  # noqa: E402
from config.settings import TEST_TICKERS  # noqa: E402
from db.store import connect, ensure_schema, summary  # noqa: E402


def coverage(conn) -> dict:
    cur = conn.execute(
        """
        SELECT
          COUNT(*) AS rows,
          COUNT(DISTINCT ticker) AS tickers,
          SUM(CASE WHEN revenue_yoy_real IS NOT NULL THEN 1 ELSE 0 END) AS real_yoy,
          SUM(CASE WHEN data_quality LIKE '%missing_revenue%' THEN 1 ELSE 0 END) AS missing_rev,
          SUM(CASE WHEN data_quality LIKE '%missing_equity%' THEN 1 ELSE 0 END) AS missing_eq,
          SUM(CASE WHEN family = 'industrial' THEN 1 ELSE 0 END) AS industrial,
          SUM(CASE WHEN family = 'bank' THEN 1 ELSE 0 END) AS bank,
          SUM(CASE WHEN family = 'insurance' THEN 1 ELSE 0 END) AS insurance
        FROM analysis_annual
        """
    ).fetchone()
    keys = [
        "rows",
        "tickers",
        "real_yoy",
        "missing_rev",
        "missing_eq",
        "industrial",
        "bank",
        "insurance",
    ]
    out = dict(zip(keys, cur))
    years = conn.execute(
        "SELECT fiscal_year, COUNT(*) FROM analysis_annual GROUP BY fiscal_year ORDER BY 1"
    ).fetchall()
    out["by_year"] = {int(y): int(n) for y, n in years}
    flags: Counter[str] = Counter()
    for (dq,) in conn.execute("SELECT data_quality FROM analysis_annual"):
        try:
            flags.update(json.loads(dq))
        except json.JSONDecodeError:
            flags["unparseable_data_quality"] += 1
    out["flags"] = dict(flags.most_common())
    samples = {}
    for t in ("THYAO", "AKBNK", "BIMAS", "ANSGR", "ANHYT", "ALBRK"):
        row = conn.execute(
            """
            SELECT ticker, fiscal_year, family, revenue, net_income, equity, roe, roa,
                   revenue_yoy_nominal, revenue_yoy_real, cpi_index
            FROM analysis_annual
            WHERE ticker = ? AND fiscal_year = 2024
            """,
            (t,),
        ).fetchone()
        if row:
            samples[t] = dict(row)
    out["samples_2024"] = samples
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true", help="E2 five tickers only")
    p.add_argument("--no-refresh-cpi", action="store_true")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    tickers = list(TEST_TICKERS) if args.test else None
    result = run_analysis(conn, tickers=tickers, refresh_cpi=not args.no_refresh_cpi)
    result["coverage"] = coverage(conn)
    result["db"] = summary(conn)
    conn.close()
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
