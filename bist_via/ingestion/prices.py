"""Personal-analysis prices. B5: adjusted close required — only stored if the source actually returns it."""

from __future__ import annotations

from typing import Any, Iterable

import pandas as pd

from config.settings import PRICE_PERIOD
from db.store import insert_prices, log_run, now_iso
from ingestion.common import sleep


def _series_dt(idx) -> str:
    ts = pd.Timestamp(idx)
    return ts.strftime("%Y-%m-%d")


def fetch_borsapy_adj(ticker: str) -> tuple[list[dict[str, Any]], str]:
    from borsapy.ticker import Ticker

    sleep()
    t = Ticker(ticker)
    df = t.history(period=PRICE_PERIOD, interval="1d", auto_adjust=True)
    if df is None or df.empty:
        return [], "empty history"
    cols = {c.lower().replace(" ", "_"): c for c in df.columns}
    adj_col = None
    for key in ("adj_close", "adjclose"):
        if key in cols:
            adj_col = cols[key]
            break
    if adj_col is None:
        return [], f"no Adj Close column; have {list(df.columns)}"
    fetched = now_iso()
    rows = []
    for idx, rec in df.iterrows():
        adj = rec.get(adj_col)
        if adj is None or (isinstance(adj, float) and pd.isna(adj)):
            continue
        rows.append(
            {
                "ticker": ticker,
                "date": _series_dt(idx),
                "open": _num(rec.get("Open")),
                "high": _num(rec.get("High")),
                "low": _num(rec.get("Low")),
                "close": _num(rec.get("Close")),
                "adj_close": _num(adj),
                "volume": _num(rec.get("Volume")),
                "currency": "TRY",
                "adjusted_flag": "split_div",
                "source": "borsapy.Ticker.history(auto_adjust=True) TradingView+div",
                "fetched_at": fetched,
            }
        )
    return rows, ""


def _num(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def ingest_prices(conn, tickers: Iterable[str], skip_existing: bool = True) -> dict:
    started = now_iso()
    ok, fail = [], []
    n_rows = 0
    for ticker in tickers:
        ticker = ticker.upper().strip()
        existing = conn.execute(
            "SELECT COUNT(*) FROM prices WHERE ticker = ? AND adj_close IS NOT NULL",
            (ticker,),
        ).fetchone()[0]
        if skip_existing and existing:
            ok.append({"ticker": ticker, "rows": existing})
            print(f"  prices {ticker} skip_existing {existing}", flush=True)
            continue
        try:
            rows, err = fetch_borsapy_adj(ticker)
        except Exception as exc:
            fail.append({"ticker": ticker, "error": str(exc)[:300]})
            print(f"  prices {ticker} FAIL {exc}", flush=True)
            continue
        if not rows:
            fail.append({"ticker": ticker, "error": err or "no adj close"})
            print(f"  prices {ticker} FAIL {err}", flush=True)
            continue
        n_rows += insert_prices(conn, rows)
        conn.commit()
        ok.append({"ticker": ticker, "rows": len(rows)})
        print(f"  prices {ticker} adj {len(rows)} rows", flush=True)
    status = "ok" if ok else "fail"
    log_run(
        conn,
        "borsapy.prices.auto_adjust",
        status,
        started,
        fields=["Open", "High", "Low", "Close", "Adj Close", "Volume"],
        note=(
            "B5: only stored when Adj Close present. "
            "Source: borsapy auto_adjust (split+dividend). TradingView ToS; personal this-PC. "
            f"ok={len(ok)} fail={len(fail)} rows={n_rows}"
        ),
    )
    conn.commit()
    return {"status": status, "ok": ok, "fail": fail, "rows": n_rows}
