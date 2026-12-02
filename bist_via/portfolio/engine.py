"""Build a proposed equal-weight sleeve from AL names only. Not an order."""

from __future__ import annotations

from collections import Counter
from typing import Any

from config.settings import (
    PORTFOLIO_CAPITAL_TRY,
    PORTFOLIO_FAMILY_CAP,
    PORTFOLIO_MAX_NAMES,
    PORTFOLIO_MAX_WEIGHT,
    PORTFOLIO_MIN_CASH,
    PORTFOLIO_STYLE,
)
from db.store import log_run, now_iso, replace_portfolio

NOTES = (
    "D2 dengeli kilit. D1/D3/D4 belgelenmiş varsayılan, kullanıcı kilidi değil. "
    "Sadece AL adayları; SAT/İZLE/REDDET/BEKLE ağırlık almaz. "
    "Sıra: kalite sonra MOS (birleşik skor yok). Aile tavanı çeşitlendirir. "
    "Pay adedi tahmini emir değildir. Nihai karar kullanıcıda."
)


def _rank_key(row: dict[str, Any]) -> tuple:
    q = row["quality_score"] if row["quality_score"] is not None else -1.0
    mos = row["mos_graham"] if row["mos_graham"] is not None else -9.0
    return (-q, -mos, row["ticker"])


def run_portfolio(
    conn,
    capital_try: float = PORTFOLIO_CAPITAL_TRY,
    max_names: int = PORTFOLIO_MAX_NAMES,
    max_weight: float = PORTFOLIO_MAX_WEIGHT,
    family_cap: float = PORTFOLIO_FAMILY_CAP,
    min_cash: float = PORTFOLIO_MIN_CASH,
) -> dict:
    started = now_iso()
    computed = now_iso()
    al = [
        dict(r)
        for r in conn.execute(
            """
            SELECT d.ticker, d.family, d.action, d.quality_score, d.mos_graham,
                   v.price_adj
            FROM decision_latest d
            LEFT JOIN valuation_latest v ON v.ticker = d.ticker
            WHERE d.action = 'AL'
            """
        )
    ]
    ranked = sorted(al, key=_rank_key)
    max_per_fam = max(1, int(family_cap * max_names + 1e-9))
    selected: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    fam_n: Counter[str] = Counter()
    financial_n = 0

    for row in ranked:
        if row.get("price_adj") in (None, 0) or (row.get("price_adj") or 0) <= 0:
            skipped.append({**_skip_base(row, computed), "skip_reason": "no_price"})
            continue
        if len(selected) >= max_names:
            skipped.append({**_skip_base(row, computed), "skip_reason": "max_names"})
            continue
        fam = row.get("family") or "industrial"
        if fam_n[fam] >= max_per_fam:
            skipped.append({**_skip_base(row, computed), "skip_reason": "family_cap"})
            continue
        if fam in {"bank", "insurance"} and financial_n >= max_per_fam:
            skipped.append({**_skip_base(row, computed), "skip_reason": "financial_cap"})
            continue
        selected.append(row)
        fam_n[fam] += 1
        if fam in {"bank", "insurance"}:
            financial_n += 1

    n = len(selected)
    if n == 0:
        weight = 0.0
        cash_w = 1.0
    else:
        weight = min(max_weight, (1.0 - min_cash) / n)
        cash_w = 1.0 - n * weight

    positions = []
    for row in selected:
        amount = capital_try * weight
        price = float(row["price_adj"])
        positions.append(
            {
                "ticker": row["ticker"],
                "family": row.get("family"),
                "action": "AL",
                "quality_score": row.get("quality_score"),
                "mos_graham": row.get("mos_graham"),
                "weight": weight,
                "amount_try": amount,
                "price_adj": price,
                "shares_est": amount / price,
                "reason_tr": (
                    f"Eşit ağırlık {weight:.1%}; kalite {row.get('quality_score')}, "
                    f"MOS {row.get('mos_graham')}. Emir yok."
                ),
                "computed_at": computed,
            }
        )

    meta = {
        "style": PORTFOLIO_STYLE,
        "capital_try": capital_try,
        "max_names": max_names,
        "max_weight": max_weight,
        "family_cap": family_cap,
        "min_cash": min_cash,
        "n_holdings": n,
        "cash_weight": cash_w,
        "cash_try": capital_try * cash_w,
        "notes": NOTES,
        "computed_at": computed,
    }
    counts = replace_portfolio(conn, meta, positions, skipped)
    conn.commit()
    log_run(
        conn,
        "portfolio.proposed",
        "ok",
        started,
        note=(
            f"n={n} cash={cash_w:.1%} skipped={counts['skipped']} "
            f"style={PORTFOLIO_STYLE} no-orders"
        ),
    )
    conn.commit()
    return {
        "status": "ok",
        "style": PORTFOLIO_STYLE,
        "n_holdings": n,
        "cash_weight": cash_w,
        "family_counts": dict(fam_n),
        "financial_n": financial_n,
        "skipped": counts["skipped"],
        "al_universe": len(al),
        "max_per_family": max_per_fam,
        "capital_try": capital_try,
        "d1_d3_d4": "unlocked_defaults",
    }


def _skip_base(row: dict[str, Any], computed: str) -> dict[str, Any]:
    return {
        "ticker": row["ticker"],
        "family": row.get("family"),
        "action": row.get("action"),
        "quality_score": row.get("quality_score"),
        "mos_graham": row.get("mos_graham"),
        "computed_at": computed,
    }
