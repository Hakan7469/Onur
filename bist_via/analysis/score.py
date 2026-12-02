"""Faz 4 orchestrator: quality and MOS computed separately. No AL/SAT."""

from __future__ import annotations

import json
from typing import Any

from analysis.extract import family_of
from analysis.quality import quality_tests
from analysis.valuation import latest_price, paid_in_capital, valuation_block
from db.store import log_run, now_iso, replace_valuation, xu100_tickers


def _load_annual(conn, ticker: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM analysis_annual WHERE ticker = ? ORDER BY fiscal_year",
        (ticker,),
    ).fetchall()
    return [dict(r) for r in rows]


def score_ticker(conn, ticker: str) -> dict[str, Any] | None:
    annual = _load_annual(conn, ticker)
    if not annual:
        return None
    latest = annual[-1]
    rec = conn.execute(
        "SELECT company_type, name FROM companies WHERE ticker = ?", (ticker,)
    ).fetchone()
    family = family_of(rec[0] if rec else None, rec[1] if rec else latest.get("family"))
    year = int(latest["fiscal_year"])
    q = quality_tests(family, annual)
    price_date, price = latest_price(conn, ticker)
    shares, shares_src = paid_in_capital(conn, ticker, year, family)
    val = valuation_block(
        family,
        year,
        latest.get("net_income"),
        latest.get("equity"),
        price,
        price_date,
        shares,
        shares_src,
    )
    return {
        "ticker": ticker,
        "family": family,
        "fiscal_year": year,
        "price_date": val["price_date"],
        "price_adj": val["price_adj"],
        "shares": val["shares"],
        "shares_source": val["shares_source"],
        "market_cap": val["market_cap"],
        "eps": val["eps"],
        "bvps": val["bvps"],
        "pe": val["pe"],
        "pb": val["pb"],
        "graham_number": val["graham_number"],
        "mos_graham": val["mos_graham"],
        "value_15pe": val["value_15pe"],
        "mos_15pe": val["mos_15pe"],
        "earnings_yield": val["earnings_yield"],
        "quality_score": q["score"],
        "quality_passed": q["passed"],
        "quality_applicable": q["applicable"],
        "quality_tests_json": json.dumps(q["tests"], ensure_ascii=False),
        "valuation_flags_json": json.dumps(val["valuation_flags"], ensure_ascii=False),
        "notes": val["notes"],
        "computed_at": now_iso(),
    }


def run_scores(conn, tickers: list[str] | None = None) -> dict:
    started = now_iso()
    names = tickers or xu100_tickers(conn)
    rows = []
    empty = []
    for t in names:
        rec = score_ticker(conn, t)
        if rec is None:
            empty.append(t)
            continue
        rows.append(rec)
    n = replace_valuation(conn, rows)
    conn.commit()
    log_run(
        conn,
        "valuation.latest",
        "ok" if n else "fail",
        started,
        note=f"rows={n} empty={empty}. quality≠MOS. no AL/SAT.",
    )
    conn.commit()
    return {"status": "ok" if n else "fail", "valuation_rows": n, "empty": empty}
