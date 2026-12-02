"""XU100 constituents from Borsa İstanbul official CSV. Not a hardcoded list."""

from __future__ import annotations

import io
from datetime import date

import pandas as pd
import requests

from config.settings import INDEX_CODE, USER_AGENT
from db.store import log_run, now_iso, upsert_company, upsert_constituent
from ingestion.common import normalize_ticker, sleep

BIST_CSV = "https://www.borsaistanbul.com/datum/hisse_endeks_ds.csv"


def fetch_xu100() -> tuple[list[dict], str]:
    started = now_iso()
    r = requests.get(BIST_CSV, headers={"User-Agent": USER_AGENT}, timeout=60)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), sep=";")
    as_of = date.today().isoformat()
    if "TARIH(GG/AA/YYYY)" in df.columns:
        raw_dates = df["TARIH(GG/AA/YYYY)"].dropna().astype(str)
        if not raw_dates.empty:
            # file date is typically DD/MM/YYYY
            sample = raw_dates.iloc[-1]
            try:
                d, m, y = sample.split("/")
                as_of = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
            except Exception:
                pass
    xu = df[df["ENDEKS KODU"].astype(str).str.upper() == INDEX_CODE]
    rows = []
    for _, rec in xu.iterrows():
        ticker = normalize_ticker(rec.get("BILESEN KODU"))
        if not ticker:
            continue
        rows.append(
            {
                "index_code": INDEX_CODE,
                "ticker": ticker,
                "name": None if pd.isna(rec.get("BULTEN_ADI")) else str(rec.get("BULTEN_ADI")).strip(),
                "weight": None,
                "as_of": as_of,
                "source": "borsaistanbul.hisse_endeks_ds.csv",
            }
        )
    # unique tickers
    seen = {}
    for row in rows:
        seen[row["ticker"]] = row
    return list(seen.values()), started


def ingest_universe(conn) -> dict:
    started = now_iso()
    try:
        rows, _ = fetch_xu100()
        sleep()
        fetched = now_iso()
        for row in rows:
            upsert_constituent(conn, row)
            upsert_company(
                conn,
                {
                    "ticker": row["ticker"],
                    "name": row["name"],
                    "source": row["source"],
                    "updated_at": fetched,
                },
            )
        conn.commit()
        log_run(
            conn,
            "bist.xu100.csv",
            "ok",
            started,
            note=f"n={len(rows)} as_of={rows[0]['as_of'] if rows else ''}",
            fields=["ticker", "name", "as_of"],
        )
        conn.commit()
        return {"status": "ok", "n": len(rows), "as_of": rows[0]["as_of"] if rows else None}
    except Exception as exc:
        log_run(conn, "bist.xu100.csv", "fail", started, note=str(exc)[:500])
        conn.commit()
        return {"status": "fail", "error": str(exc)}
