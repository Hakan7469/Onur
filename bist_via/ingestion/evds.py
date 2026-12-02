"""TCMB EVDS series for later TMS 29 analysis. Not applied to stored financials."""

from __future__ import annotations

from datetime import date

import requests

from config.settings import USER_AGENT, evds_api_key
from db.store import insert_macro, log_run, now_iso

# Cite TCMB. Key in header `key`. Path-style URL (no '?').
SERIES = [
    ("TP.FG.J0", "TÜFE genel", "index", "monthly"),
    ("TP.DK.USD.A.YTL", "USD/TRY döviz alış", "TRY", "daily"),
]


def ingest_evds(conn, start: str = "01-01-2016") -> dict:
    started = now_iso()
    key = evds_api_key()
    if not key:
        log_run(
            conn,
            "tcmb.evds.series",
            "skip",
            started,
            http_status=None,
            note="EVDS_API_KEY not in this process env. Bound as Cursor app secret but values do not reach this VM. Put key in local bist_via/.env on the user's PC. Do not paste in chat.",
        )
        conn.commit()
        return {"status": "skip", "reason": "no_key"}

    end = date.today().strftime("%d-%m-%Y")
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json", "key": key}
    n = 0
    errors = []
    fetched = now_iso()
    for code, name, unit, freq in SERIES:
        url = (
            "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
            f"series={code}&startDate={start}&endDate={end}&type=json"
        )
        r = requests.get(url, headers=headers, timeout=60)
        if r.status_code != 200:
            errors.append({"code": code, "http": r.status_code})
            continue
        payload = r.json()
        items = payload.get("items") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            # EVDS sometimes uses {items: [...]} or a list of dated keys
            if isinstance(payload, dict):
                items = payload.get("items") or payload.get("data") or []
            else:
                items = []
        rows = []
        if isinstance(payload, dict) and not items:
            # column-oriented: UNIXTIME / Tarih / series code
            # keep generic parse
            for rec in payload.get("items") or []:
                rows.extend(_rows_from_record(code, name, unit, freq, rec, fetched))
        else:
            for rec in items:
                rows.extend(_rows_from_record(code, name, unit, freq, rec, fetched))
        n += insert_macro(conn, rows)
        conn.commit()

    status = "ok" if n else "fail"
    log_run(
        conn,
        "tcmb.evds.series",
        status if not errors else ("ok" if n else "fail"),
        started,
        note=f"rows={n} errors={errors!r} cite=TCMB EVDS; TMS29 not applied",
    )
    conn.commit()
    return {"status": status, "rows": n, "errors": errors}


def _rows_from_record(code, name, unit, freq, rec, fetched) -> list[dict]:
    if not isinstance(rec, dict):
        return []
    date_s = rec.get("Tarih") or rec.get("Date") or rec.get("date")
    val = rec.get(code) or rec.get(code.replace(".", "_")) or rec.get("Value") or rec.get("value")
    if date_s is None or val in (None, ""):
        # try any numeric field except UNIXTIME
        for k, v in rec.items():
            if k.lower() in {"tarih", "date", "unixtime"}:
                continue
            val = v
            break
    try:
        num = float(str(val).replace(",", "."))
    except (TypeError, ValueError):
        return []
    if date_s is None:
        return []
    return [
        {
            "series_code": code,
            "series_name": name,
            "date": str(date_s),
            "value": num,
            "unit": unit,
            "frequency": freq,
            "source": "tcmb.evds3",
            "fetched_at": fetched,
        }
    ]
