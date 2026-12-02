"""Nominal ratios + CPI-real growth. No intrinsic value, no AL/SAT."""

from __future__ import annotations

import json
from typing import Any

from analysis.cpi import BASE_YEAR, ingest_cpi, load_december_cpi, real_amount, real_yoy
from analysis.extract import extract_year, family_of, load_annual_maps, preferred_group
from db.store import log_run, now_iso, replace_analysis, xu100_tickers

TMS29_NOTE = (
    "CPI ile reel büyüme hesaplanır; bu tam TMS 29 (IAS 29) tablo yeniden "
    "düzenlemesi değildir. Döviz çevirisi TMS 29 yerine geçmez. "
    "As-reported satırlar financial_line_items'ta değişmez."
)


def _div(a: float | None, b: float | None) -> float | None:
    if a is None or b in (None, 0):
        return None
    return a / b


def _yoy(cur: float | None, prev: float | None) -> float | None:
    if cur is None or prev in (None, 0):
        return None
    return cur / prev - 1.0


def _flags(family: str, row: dict[str, Any], n_years: int, has_cpi: bool) -> list[str]:
    flags = []
    if row.get("revenue") is None:
        flags.append("missing_revenue")
    if row.get("net_income") is None:
        flags.append("missing_net_income")
    if row.get("equity") is None:
        flags.append("missing_equity")
    elif row["equity"] <= 0:
        flags.append("negative_or_zero_equity")
    if row.get("total_assets") is None:
        flags.append("missing_assets")
    if n_years < 5:
        flags.append("short_history")
    if not has_cpi:
        flags.append("cpi_missing_real_growth_null")
    if row.get("fiscal_year") and row["fiscal_year"] > BASE_YEAR:
        flags.append("cpi_not_december")
    if family in {"bank", "insurance"}:
        flags.append(f"{family}_ratios_not_industrial")
        flags.append("current_ratio_na")
    if family == "insurance" and row.get("company_type") != "insurance":
        flags.append("family_from_name_not_company_type")
    flags.append("cpi_deflation_is_not_tms29")
    return flags


def analyze_ticker(conn, ticker: str, cpi: dict[int, float], cpi_base: float | None) -> list[dict[str, Any]]:
    rec = conn.execute(
        "SELECT company_type, name FROM companies WHERE ticker = ?", (ticker,)
    ).fetchone()
    company_type = rec[0] if rec else None
    name = rec[1] if rec else None
    family = family_of(company_type, name)
    group = preferred_group(conn, ticker, family)
    by_year = load_annual_maps(conn, ticker, group)
    years = sorted(by_year)
    extracted = {y: extract_year(by_year[y], family) for y in years}
    out = []
    computed = now_iso()
    for y in years:
        e = extracted[y]
        prev = extracted.get(y - 1, {})
        eq_prev = prev.get("equity")
        eq = e.get("equity")
        avg_eq = None if eq is None else (eq if eq_prev is None else (eq + eq_prev) / 2)
        assets = e.get("total_assets")
        fin_exp = e.get("financial_expense")
        cov = None
        if e.get("ebit") is not None and fin_exp not in (None, 0):
            cov = e["ebit"] / abs(fin_exp)
        cpi_y = cpi.get(y)
        has_cpi = cpi_y is not None and cpi_base is not None
        row = {
            "ticker": ticker,
            "fiscal_year": y,
            "company_type": company_type,
            "family": family,
            **e,
            "gross_margin": _div(e.get("gross_profit"), e.get("revenue")),
            "ebit_margin": _div(e.get("ebit"), e.get("revenue")),
            "net_margin": _div(e.get("net_income"), e.get("revenue")),
            "roe": _div(
                e.get("net_income"),
                avg_eq if avg_eq is not None and avg_eq > 0 else None,
            ),
            "roa": _div(e.get("net_income"), assets if assets is not None and assets > 0 else None),
            "current_ratio": _div(e.get("current_assets"), e.get("current_liab")),
            "debt_to_equity": _div(
                e.get("financial_debt"),
                eq if eq is not None and eq > 0 else None,
            ),
            "interest_coverage": cov,
            "fcf_to_net_income": _div(e.get("fcf"), e.get("net_income")),
            "equity_to_assets": _div(eq, assets),
            "loans_to_deposits": _div(e.get("loans"), e.get("deposits")),
            "revenue_yoy_nominal": _yoy(e.get("revenue"), prev.get("revenue")),
            "net_income_yoy_nominal": _yoy(e.get("net_income"), prev.get("net_income")),
            "equity_yoy_nominal": _yoy(eq, eq_prev),
            "cpi_index": cpi_y,
            "cpi_base_index": cpi_base,
            "revenue_real": real_amount(e.get("revenue"), cpi_y, cpi_base),
            "net_income_real": real_amount(e.get("net_income"), cpi_y, cpi_base),
            "equity_real": real_amount(eq, cpi_y, cpi_base),
            "revenue_yoy_real": real_yoy(
                e.get("revenue"), prev.get("revenue"), cpi_y, cpi.get(y - 1)
            ),
            "net_income_yoy_real": real_yoy(
                e.get("net_income"), prev.get("net_income"), cpi_y, cpi.get(y - 1)
            ),
            "equity_yoy_real": real_yoy(eq, eq_prev, cpi_y, cpi.get(y - 1)),
            "tms29_note": TMS29_NOTE,
            "computed_at": computed,
        }
        row["data_quality"] = json.dumps(
            _flags(family, row, len(years), has_cpi), ensure_ascii=False
        )
        out.append(row)
    return out


def run_analysis(conn, tickers: list[str] | None = None, refresh_cpi: bool = True) -> dict:
    started = now_iso()
    cpi_info = ingest_cpi(conn) if refresh_cpi else {"status": "skip"}
    cpi = load_december_cpi(conn)
    cpi_base = cpi.get(BASE_YEAR)
    names = tickers or xu100_tickers(conn)
    n = 0
    empty = []
    for t in names:
        rows = analyze_ticker(conn, t, cpi, cpi_base)
        if not rows:
            empty.append(t)
            continue
        n += replace_analysis(conn, rows)
        conn.commit()
    log_run(
        conn,
        "analysis.annual",
        "ok" if n else "fail",
        started,
        note=f"rows={n} tickers={len(names)-len(empty)} empty={empty} cpi={cpi_info.get('status')}",
    )
    conn.commit()
    return {
        "status": "ok" if n else "fail",
        "analysis_rows": n,
        "empty": empty,
        "cpi": cpi_info,
        "cpi_years": sorted(cpi),
        "cpi_base_year": BASE_YEAR,
        "cpi_base": cpi_base,
    }
