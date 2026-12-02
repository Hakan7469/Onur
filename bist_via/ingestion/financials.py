"""As-reported financials via isyatirimhisse. TMS 29 is not applied."""

from __future__ import annotations

from typing import Any, Iterable

import pandas as pd

from config.settings import FINANCIAL_END_YEAR, FINANCIAL_START_YEAR
from db.store import insert_financials, log_run, now_iso
from ingestion.common import sleep, statement_type_from_code


def _to_float(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if s in {"", "-", "None", "nan"}:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _period_type(period: int) -> str:
    return "annual" if period == 12 else "ytd"


def wide_to_rows(
    df: pd.DataFrame,
    ticker: str,
    financial_group: str,
    currency: str,
    fetched_at: str,
) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    id_cols = [
        c
        for c in ("FINANCIAL_ITEM_CODE", "FINANCIAL_ITEM_NAME_TR", "FINANCIAL_ITEM_NAME_EN", "SYMBOL")
        if c in df.columns
    ]
    period_cols = [c for c in df.columns if c not in id_cols]
    rows: list[dict[str, Any]] = []
    for _, rec in df.iterrows():
        code = None if pd.isna(rec.get("FINANCIAL_ITEM_CODE")) else str(rec.get("FINANCIAL_ITEM_CODE")).strip()
        stype = statement_type_from_code(code)
        for col in period_cols:
            label = str(col)
            if "/" not in label:
                continue
            try:
                year_s, per_s = label.split("/", 1)
                year = int(year_s)
                period = int(per_s)
            except ValueError:
                continue
            value = _to_float(rec.get(col))
            if value is None:
                continue
            rows.append(
                {
                    "ticker": ticker,
                    "statement_type": stype,
                    "period_end": None,
                    "period_label": label,
                    "period_type": _period_type(period),
                    "fiscal_year": year,
                    "fiscal_period": period,
                    "line_code": code,
                    "line_name_tr": None
                    if pd.isna(rec.get("FINANCIAL_ITEM_NAME_TR"))
                    else str(rec.get("FINANCIAL_ITEM_NAME_TR")).strip(),
                    "line_name_en": None
                    if pd.isna(rec.get("FINANCIAL_ITEM_NAME_EN"))
                    else str(rec.get("FINANCIAL_ITEM_NAME_EN")).strip(),
                    "value": value,
                    "currency": currency,
                    "unit": "as_reported",
                    "financial_group": financial_group,
                    "consolidation": None,
                    "source": "isyatirimhisse.MaliTablo",
                    "fetched_at": fetched_at,
                }
            )
    return rows


def groups_for_company_type(company_type: str | None) -> list[tuple[str, str]]:
    """(financial_group_api, label). C2: isyatirimhisse. Bank/insurance → UFRS first."""
    if company_type in {"bank", "insurance"}:
        return [("2", "UFRS"), ("1", "XI_29"), ("3", "UFRS_K")]
    return [("1", "XI_29"), ("2", "UFRS"), ("3", "UFRS_K")]


def fetch_one(
    ticker: str,
    company_type: str | None,
    start_year: int = FINANCIAL_START_YEAR,
    end_year: int = FINANCIAL_END_YEAR,
    currency: str = "TRY",
) -> tuple[list[dict[str, Any]], str, str]:
    from isyatirimhisse import fetch_financials

    last_err = ""
    for api_group, label in groups_for_company_type(company_type):
        frames = []
        for year in range(start_year, end_year + 1):
            sleep()
            try:
                df = fetch_financials(
                    symbols=ticker,
                    start_year=year,
                    end_year=year,
                    exchange=currency,
                    financial_group=api_group,
                    save_to_excel=False,
                )
                if df is not None and not df.empty:
                    frames.append(df)
            except Exception as exc:
                last_err = f"{label}/{year}: {exc}"
                continue
        if frames:
            combined = pd.concat(frames, ignore_index=True)
            fetched = now_iso()
            return wide_to_rows(combined, ticker, label, currency, fetched), label, ""
    return [], "", last_err or "no financials"


def ingest_financials(conn, tickers: Iterable[str], skip_existing: bool = True) -> dict:
    started = now_iso()
    ok, fail = [], []
    n_rows = 0
    types = {
        r["ticker"]: r["company_type"]
        for r in conn.execute("SELECT ticker, company_type FROM companies")
    }
    for ticker in tickers:
        ticker = ticker.upper().strip()
        existing = conn.execute(
            "SELECT COUNT(*) FROM financial_line_items WHERE ticker = ?", (ticker,)
        ).fetchone()[0]
        if skip_existing and existing:
            ok.append({"ticker": ticker, "group": "skip_existing", "rows": existing})
            print(f"  financials {ticker} skip_existing {existing}", flush=True)
            continue
        rows, label, err = fetch_one(ticker, types.get(ticker))
        if not rows:
            fail.append({"ticker": ticker, "error": err})
            continue
        n_rows += insert_financials(conn, rows)
        conn.commit()
        ok.append({"ticker": ticker, "group": label, "rows": len(rows)})
        print(f"  financials {ticker} {label} {len(rows)} rows", flush=True)
    status = "ok" if ok and not fail else ("fail" if not ok else "ok")
    log_run(
        conn,
        "isyatirimhisse.financials",
        status if fail else "ok",
        started,
        fields=["FINANCIAL_ITEM_CODE", "period_label", "value"],
        note=f"ok={len(ok)} fail={len(fail)} rows={n_rows} as_reported",
    )
    conn.commit()
    return {"status": status, "ok": ok, "fail": fail, "rows": n_rows}
