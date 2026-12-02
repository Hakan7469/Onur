"""Price attractiveness (MOS). Never mixed into quality_score. Not AL/SAT."""

from __future__ import annotations

import math
from typing import Any

from analysis.extract import preferred_group

# Graham screen constants (Intelligent Investor ch.14 style). Not BIST-calibrated.
GRAHAM_PE = 15.0
GRAHAM_PB = 1.5
GRAHAM_PRODUCT = 22.5  # 15 × 1.5

SHARE_CODES = {
    "industrial": ("2OA",),
    "bank": ("2OA", "2NA"),
    "insurance": ("2MEA", "2MEB", "2OA"),
}

NOTES = (
    "Kalite skoru ile güvenlik marjı ayrıdır; ikisi birleşik alım sinyali değildir. "
    "Graham 22.5 (15×1.5) ABD klasik ekranıdır, BIST/enflasyon için kalibre edilmedi. "
    "Hisse adedi ödenmiş sermaye / 1 TL nominal varsayımı (BIST yaygın). "
    "CPI deflasyonu TMS 29 değildir. AL/BEKLE/SAT yok."
)


def _div(a: float | None, b: float | None) -> float | None:
    if a is None or b in (None, 0):
        return None
    return a / b


def _mos(value: float | None, price: float | None) -> float | None:
    """(value - price) / value. Positive = cheaper than that value. Not a buy flag."""
    if value in (None, 0) or price is None:
        return None
    return (value - price) / value


def latest_price(conn, ticker: str) -> tuple[str | None, float | None]:
    row = conn.execute(
        """
        SELECT date, adj_close FROM prices
        WHERE ticker = ? AND adj_close IS NOT NULL
        ORDER BY date DESC LIMIT 1
        """,
        (ticker,),
    ).fetchone()
    if not row:
        return None, None
    return row[0], float(row[1])


def paid_in_capital(conn, ticker: str, fiscal_year: int, family: str) -> tuple[float | None, str]:
    group = preferred_group(conn, ticker, family)
    codes = SHARE_CODES.get(family, SHARE_CODES["industrial"])
    for code in codes:
        row = conn.execute(
            """
            SELECT value FROM financial_line_items
            WHERE ticker = ? AND fiscal_year = ? AND fiscal_period = 12
              AND financial_group = ? AND line_code = ? AND value IS NOT NULL AND value > 0
            LIMIT 1
            """,
            (ticker, fiscal_year, group, code),
        ).fetchone()
        if row:
            return float(row[0]), f"paid_in_{code}_par1"
    row = conn.execute(
        """
        SELECT line_code, value FROM financial_line_items
        WHERE ticker = ? AND fiscal_year = ? AND fiscal_period = 12
          AND line_code IN ('2OA','2NA','2MEA','2MEB') AND value IS NOT NULL AND value > 0
        LIMIT 1
        """,
        (ticker, fiscal_year),
    ).fetchone()
    if row:
        return float(row[1]), f"paid_in_{row[0]}_par1_any_group"
    return None, "missing"


def valuation_block(
    family: str,
    fiscal_year: int,
    net_income: float | None,
    equity: float | None,
    price: float | None,
    price_date: str | None,
    shares: float | None,
    shares_source: str,
) -> dict[str, Any]:
    flags: list[str] = []
    eps = _div(net_income, shares)
    bvps = _div(equity, shares)
    pe = _div(price, eps if eps and eps > 0 else None)
    pb = _div(price, bvps if bvps and bvps > 0 else None)
    graham = None
    if eps is not None and bvps is not None and eps > 0 and bvps > 0:
        graham = math.sqrt(GRAHAM_PRODUCT * eps * bvps)
    value_15pe = 15.0 * eps if eps is not None and eps > 0 else None
    ey = _div(eps if eps and eps > 0 else None, price)
    mcap = price * shares if price is not None and shares is not None else None

    if shares_source.startswith("paid_in"):
        flags.append("shares_assumed_par_1_from_paid_in_capital")
    if shares is None:
        flags.append("shares_missing_mos_null")
    if eps is None or eps <= 0:
        flags.append("eps_nonpositive_or_missing")
    if bvps is None or bvps <= 0:
        flags.append("bvps_nonpositive_or_missing")
    if family in {"bank", "insurance"}:
        flags.append("graham_number_designed_for_industrials")
    if pe is not None and pe > GRAHAM_PE:
        flags.append("pe_above_graham_15")
    if pb is not None and pb > GRAHAM_PB:
        flags.append("pb_above_graham_1_5")
    if pe is not None and pb is not None and pe * pb > GRAHAM_PRODUCT:
        flags.append("pe_x_pb_above_22_5")
    mos_g = _mos(graham, price)
    mos_15 = _mos(value_15pe, price)
    if mos_g is not None and mos_g < 0:
        flags.append("price_above_graham_number")
    if price is None:
        flags.append("price_missing")
    flags.append("mos_is_not_buy_sell")
    flags.append("cpi_deflation_is_not_tms29")

    return {
        "fiscal_year": fiscal_year,
        "price_date": price_date,
        "price_adj": price,
        "shares": shares,
        "shares_source": shares_source,
        "market_cap": mcap,
        "eps": eps,
        "bvps": bvps,
        "pe": pe,
        "pb": pb,
        "graham_number": graham,
        "mos_graham": mos_g,
        "value_15pe": value_15pe,
        "mos_15pe": mos_15,
        "earnings_yield": ey,
        "valuation_flags": flags,
        "notes": NOTES,
    }
