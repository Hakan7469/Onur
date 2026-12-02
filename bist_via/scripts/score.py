#!/usr/bin/env python3
"""Faz 4: Buffett–Graham quality + MOS. Not a recommendation engine."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from analysis.score import run_scores  # noqa: E402
from config.settings import TEST_TICKERS  # noqa: E402
from db.store import connect, ensure_schema, summary  # noqa: E402


def coverage(conn) -> dict:
    cur = conn.execute(
        """
        SELECT
          COUNT(*) AS rows,
          SUM(CASE WHEN quality_score IS NOT NULL THEN 1 ELSE 0 END) AS scored,
          AVG(quality_score) AS quality_avg,
          SUM(CASE WHEN mos_graham IS NOT NULL THEN 1 ELSE 0 END) AS mos_n,
          AVG(mos_graham) AS mos_avg,
          SUM(CASE WHEN pe IS NOT NULL THEN 1 ELSE 0 END) AS pe_n,
          SUM(CASE WHEN family = 'industrial' THEN 1 ELSE 0 END) AS industrial,
          SUM(CASE WHEN family = 'bank' THEN 1 ELSE 0 END) AS bank,
          SUM(CASE WHEN family = 'insurance' THEN 1 ELSE 0 END) AS insurance,
          SUM(CASE WHEN shares IS NULL THEN 1 ELSE 0 END) AS shares_missing
        FROM valuation_latest
        """
    ).fetchone()
    keys = [
        "rows",
        "scored",
        "quality_avg",
        "mos_n",
        "mos_avg",
        "pe_n",
        "industrial",
        "bank",
        "insurance",
        "shares_missing",
    ]
    out = dict(zip(keys, tuple(cur)))
    qbins = conn.execute(
        """
        SELECT
          SUM(CASE WHEN quality_score < 40 THEN 1 ELSE 0 END),
          SUM(CASE WHEN quality_score >= 40 AND quality_score < 70 THEN 1 ELSE 0 END),
          SUM(CASE WHEN quality_score >= 70 THEN 1 ELSE 0 END)
        FROM valuation_latest
        """
    ).fetchone()
    out["quality_bins"] = {"lt40": qbins[0], "40_70": qbins[1], "ge70": qbins[2]}
    flags = Counter()
    tests = Counter()
    tests_fail = Counter()
    for (fj, tj) in conn.execute(
        "SELECT valuation_flags_json, quality_tests_json FROM valuation_latest"
    ):
        try:
            flags.update(json.loads(fj))
        except json.JSONDecodeError:
            pass
        try:
            for t in json.loads(tj):
                tests[t["id"]] += 1
                if t.get("applicable") and t.get("passed") is False:
                    tests_fail[t["id"]] += 1
        except (json.JSONDecodeError, TypeError):
            pass
    out["flags"] = dict(flags.most_common())
    out["tests_fail"] = dict(tests_fail.most_common())
    samples = {}
    for t in TEST_TICKERS:
        row = conn.execute(
            """
            SELECT ticker, family, fiscal_year, price_date, price_adj, shares,
                   eps, bvps, pe, pb, graham_number, mos_graham, mos_15pe,
                   earnings_yield, quality_score, quality_passed, quality_applicable
            FROM valuation_latest WHERE ticker = ?
            """,
            (t,),
        ).fetchone()
        if row:
            samples[t] = dict(row)
    out["samples"] = samples
    # high quality + negative MOS vs high MOS + low quality (discipline check)
    mix = conn.execute(
        """
        SELECT
          SUM(CASE WHEN quality_score >= 70 AND mos_graham IS NOT NULL AND mos_graham < 0 THEN 1 ELSE 0 END),
          SUM(CASE WHEN quality_score < 40 AND mos_graham IS NOT NULL AND mos_graham > 0.3 THEN 1 ELSE 0 END)
        FROM valuation_latest
        """
    ).fetchone()
    out["discipline"] = {
        "high_quality_price_above_graham": mix[0],
        "low_quality_wide_mos": mix[1],
        "note": "Kalite ile MOS karıştırılmaz; ucuz ve kötü ayrı tutulur.",
    }
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    tickers = list(TEST_TICKERS) if args.test else None
    result = run_scores(conn, tickers=tickers)
    result["coverage"] = coverage(conn)
    result["db"] = summary(conn)
    conn.close()
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
