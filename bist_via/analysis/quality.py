"""Buffett + Graham *quality* tests. Price/MOS does not belong here."""

from __future__ import annotations

from typing import Any

LOOKBACK = 5

# Family-specific thresholds (B2). Documented defaults, not buy/sell rules.
CR_GRAHAM = 2.0
DE_BUFFETT = 0.5
INT_COV_BUFFETT = 4.0
ROE_INDUSTRIAL = 0.15
ROE_FINANCIAL = 0.12
EQ_ASSETS_BANK = 0.08
EQ_ASSETS_INS = 0.10
LOANS_DEPOSITS = 1.10


def _f(row: Any, key: str) -> float | None:
    v = row[key] if isinstance(row, dict) else row[key]
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _last_n(rows: list, n: int = LOOKBACK) -> list:
    return rows[-n:] if len(rows) >= n else rows


def _cagr(start: float | None, end: float | None, years: int) -> float | None:
    if start is None or end is None or start <= 0 or end <= 0 or years <= 0:
        return None
    return (end / start) ** (1.0 / years) - 1.0


def _test(
    tid: str,
    applicable: bool,
    passed: bool | None,
    value: float | None,
    threshold: float | None = None,
    note: str = "",
) -> dict[str, Any]:
    return {
        "id": tid,
        "applicable": applicable,
        "passed": passed if applicable else None,
        "value": value,
        "threshold": threshold,
        "note": note,
    }


def quality_tests(family: str, rows: list) -> dict[str, Any]:
    """rows: analysis_annual for one ticker, oldest to newest."""
    n_years = len(rows)
    last5 = _last_n(rows)
    latest = rows[-1] if rows else None
    tests: list[dict[str, Any]] = []

    tests.append(
        _test("years_ge_5", True, n_years >= LOOKBACK, float(n_years), float(LOOKBACK), "kısa tarih kaliteyi düşürür")
    )

    if not latest:
        return {"score": None, "passed": 0, "applicable": 0, "tests": tests}

    eq_vals = [_f(r, "equity") for r in last5]
    eq_known = [v for v in eq_vals if v is not None]
    tests.append(
        _test(
            "equity_positive_last_n",
            bool(eq_known),
            all(v > 0 for v in eq_known) if eq_known else None,
            min(eq_known) if eq_known else None,
            0.0,
        )
    )

    ni_vals = [_f(r, "net_income") for r in last5]
    ni_known = [v for v in ni_vals if v is not None]
    need_pos = 5 if family == "industrial" else 4
    tests.append(
        _test(
            "ni_positive_streak",
            len(ni_known) >= min(4, len(last5)),
            (sum(1 for v in ni_known if v > 0) >= need_pos) if ni_known else None,
            float(sum(1 for v in ni_known if v > 0)),
            float(need_pos),
            f"son {len(last5)} yılda pozitif net kâr sayısı",
        )
    )

    roe_vals = [_f(r, "roe") for r in last5]
    roe_known = [v for v in roe_vals if v is not None]
    roe_th = ROE_INDUSTRIAL if family == "industrial" else ROE_FINANCIAL
    roe_avg = sum(roe_known) / len(roe_known) if roe_known else None
    tests.append(
        _test(
            "roe_avg",
            len(roe_known) >= 3,
            (roe_avg is not None and roe_avg >= roe_th and all(v > 0 for v in roe_known)),
            roe_avg,
            roe_th,
            "Buffett: ortalama ROE; negatif yıl varsa kalmaz",
        )
    )

    first_real = _f(last5[0], "revenue_real") if len(last5) >= 2 else None
    last_real = _f(last5[-1], "revenue_real") if len(last5) >= 2 else None
    years_span = max(len(last5) - 1, 1)
    rev_cagr = _cagr(first_real, last_real, years_span)
    tests.append(
        _test(
            "real_revenue_cagr_ge_0",
            rev_cagr is not None,
            (rev_cagr >= 0) if rev_cagr is not None else None,
            rev_cagr,
            0.0,
            "CPI reel; TMS 29 değil. Nominal büyüme kullanılmaz.",
        )
    )

    if family == "industrial":
        cr = _f(latest, "current_ratio")
        tests.append(
            _test(
                "graham_current_ratio_ge_2",
                cr is not None,
                (cr >= CR_GRAHAM) if cr is not None else None,
                cr,
                CR_GRAHAM,
                "Graham klasik cari oran ≥ 2",
            )
        )
        ca, cl, debt = _f(latest, "current_assets"), _f(latest, "current_liab"), _f(latest, "financial_debt")
        wc = None if ca is None or cl is None else ca - cl
        tests.append(
            _test(
                "graham_wc_gt_debt",
                wc is not None and debt is not None,
                (wc > debt) if wc is not None and debt is not None else None,
                None if wc is None or debt is None else wc - debt,
                0.0,
                "net işletme sermayesi > finansal borç",
            )
        )
        de = _f(latest, "debt_to_equity")
        tests.append(
            _test(
                "buffett_de_le_0_5",
                de is not None,
                (de <= DE_BUFFETT) if de is not None else None,
                de,
                DE_BUFFETT,
            )
        )
        cov = _f(latest, "interest_coverage")
        tests.append(
            _test(
                "buffett_interest_cov",
                cov is not None,
                (cov >= INT_COV_BUFFETT) if cov is not None else None,
                cov,
                INT_COV_BUFFETT,
            )
        )
        fcf_vals = [_f(r, "fcf") for r in last5]
        fcf_known = [v for v in fcf_vals if v is not None]
        tests.append(
            _test(
                "buffett_fcf_positive_3of5",
                len(fcf_known) >= 3,
                (sum(1 for v in fcf_known if v > 0) >= 3) if fcf_known else None,
                float(sum(1 for v in fcf_known if v > 0)) if fcf_known else None,
                3.0,
                "sahip kazancı vekili; FCF yoksa test uygulanmaz",
            )
        )
    elif family == "bank":
        ea = _f(latest, "equity_to_assets")
        tests.append(
            _test(
                "bank_equity_assets",
                ea is not None,
                (ea >= EQ_ASSETS_BANK) if ea is not None else None,
                ea,
                EQ_ASSETS_BANK,
                "sanayi cari oranı yok",
            )
        )
        ltd = _f(latest, "loans_to_deposits")
        tests.append(
            _test(
                "bank_loans_deposits",
                ltd is not None,
                (ltd <= LOANS_DEPOSITS) if ltd is not None else None,
                ltd,
                LOANS_DEPOSITS,
            )
        )
    else:  # insurance
        ea = _f(latest, "equity_to_assets")
        tests.append(
            _test(
                "ins_equity_assets",
                ea is not None,
                (ea >= EQ_ASSETS_INS) if ea is not None else None,
                ea,
                EQ_ASSETS_INS,
            )
        )

    applicable = [t for t in tests if t["applicable"]]
    passed = [t for t in applicable if t["passed"]]
    score = round(100.0 * len(passed) / len(applicable), 1) if applicable else None
    return {
        "score": score,
        "passed": len(passed),
        "applicable": len(applicable),
        "tests": tests,
    }
