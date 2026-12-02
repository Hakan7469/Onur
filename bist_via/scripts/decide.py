#!/usr/bin/env python3
"""Faz 5: AL/BEKLE/SAT/İZLE/REDDET. Emir yok. Nihai karar kullanıcıda."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from config.settings import TEST_TICKERS  # noqa: E402
from db.store import connect, ensure_schema, now_iso, summary  # noqa: E402
from decision.engine import run_decisions  # noqa: E402
from decision.report import write_reports  # noqa: E402


def coverage(conn) -> dict:
    counts = {
        r[0]: r[1]
        for r in conn.execute(
            "SELECT action, COUNT(*) FROM decision_latest GROUP BY action"
        )
    }
    rules = dict(
        conn.execute(
            "SELECT rule_id, COUNT(*) FROM decision_latest GROUP BY rule_id ORDER BY 2 DESC"
        )
    )
    samples = {}
    for t in TEST_TICKERS:
        row = conn.execute(
            """
            SELECT ticker, family, action, rule_id, quality_score, mos_graham,
                   earnings_yield, pe, reason_tr, if_held, if_not_held
            FROM decision_latest WHERE ticker = ?
            """,
            (t,),
        ).fetchone()
        if row:
            samples[t] = dict(row)
    mix = conn.execute(
        """
        SELECT
          SUM(CASE WHEN action='AL' AND quality_score < 70 THEN 1 ELSE 0 END),
          SUM(CASE WHEN action='AL' AND (mos_graham IS NULL OR mos_graham < 0) THEN 1 ELSE 0 END)
        FROM decision_latest
        """
    ).fetchone()
    return {
        "counts": counts,
        "rules": rules,
        "samples": samples,
        "discipline": {
            "al_with_quality_below_70": mix[0],
            "al_with_nonpositive_mos": mix[1],
            "note": "AL yalnız kalite ve fiyat eşiği ayrı ayrı geçince.",
        },
        "flag_counts": _flag_counts(conn),
    }


def _flag_counts(conn) -> dict:
    c = Counter()
    for (blob,) in conn.execute("SELECT flags_json FROM decision_latest"):
        try:
            c.update(json.loads(blob))
        except json.JSONDecodeError:
            pass
    return dict(c.most_common(15))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    args = p.parse_args()
    conn = connect()
    ensure_schema(conn)
    tickers = list(TEST_TICKERS) if args.test else None
    result = run_decisions(conn, tickers=tickers)
    paths = write_reports(conn, ROOT / "reporting")
    result["coverage"] = coverage(conn)
    result["reports"] = paths
    result["db"] = summary(conn)
    result["computed_at"] = now_iso()
    conn.close()
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
