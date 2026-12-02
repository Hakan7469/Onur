#!/usr/bin/env python3
"""Faz 1 connectivity probes. One ticker, short windows, no DB seed, no valuation.

Observed field names are recorded. Row values are not treated as a canonical
universe. Failures are reported as failures — sources are not assumed to work.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))

from config.settings import DB_PATH, EVDS_KEY_PRESENT, evds_api_key  # noqa: E402

IST = timezone(timedelta(hours=3), name="Europe/Istanbul")
UA = "BIST-VIA/faz1 personal-research (connectivity; no commercial redistrib)"
KAP_HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "tr",
    "Referer": "https://www.kap.org.tr/tr/bist-sirketler",
}
PROBE_TICKER = "THYAO"
SLEEP_S = 0.6


def _now() -> str:
    return datetime.now(IST).isoformat()


def _fields_from(obj: Any) -> list[str]:
    if obj is None:
        return []
    try:
        import pandas as pd

        if isinstance(obj, pd.DataFrame):
            return [str(c) for c in obj.columns.tolist()]
        if isinstance(obj, pd.Series):
            return [str(obj.name)] if obj.name is not None else list(map(str, obj.index[:50]))
    except Exception:
        pass
    if isinstance(obj, dict):
        return [str(k) for k in obj.keys()]
    if isinstance(obj, list) and obj:
        first = obj[0]
        if isinstance(first, dict):
            return [str(k) for k in first.keys()]
    return [type(obj).__name__]


def _shape(obj: Any) -> dict[str, Any]:
    try:
        import pandas as pd

        if isinstance(obj, pd.DataFrame):
            return {"rows": int(len(obj)), "cols": int(obj.shape[1])}
        if isinstance(obj, pd.Series):
            return {"rows": int(len(obj))}
    except Exception:
        pass
    if isinstance(obj, list):
        return {"n": len(obj)}
    if isinstance(obj, dict):
        return {"n_keys": len(obj)}
    return {}


def _run(name: str, fn) -> dict[str, Any]:
    started = _now()
    rec: dict[str, Any] = {
        "source": name,
        "started_at": started,
        "status": "fail",
        "http_status": None,
        "fields": [],
        "shape": {},
        "note": "",
        "error": None,
    }
    try:
        payload = fn(rec) or {}
        rec.update({k: v for k, v in payload.items() if k not in ("source",)})
        if rec["status"] == "fail" and not rec.get("error"):
            rec["status"] = "ok"
    except Exception as exc:
        rec["status"] = "fail"
        rec["error"] = f"{type(exc).__name__}: {exc}"
        rec["trace"] = traceback.format_exc(limit=4)
    rec["finished_at"] = _now()
    time.sleep(SLEEP_S)
    return rec


def probe_isyatirim_stock(rec: dict[str, Any]) -> dict[str, Any]:
    from datetime import datetime as dt

    from isyatirimhisse import fetch_stock_data

    end = dt.now(IST).date()
    start = end - timedelta(days=10)
    df = fetch_stock_data(
        symbols=PROBE_TICKER,
        start_date=start.strftime("%d-%m-%Y"),
        end_date=end.strftime("%d-%m-%Y"),
        save_to_excel=False,
    )
    rec["fields"] = _fields_from(df)
    rec["shape"] = _shape(df)
    rec["note"] = (
        "Unofficial wrapper of isyatirim.com.tr HisseTekil. Personal use only. "
        "Not İş Yatırım's official library. ToS of the website apply. "
        "Prices for personal analysis; adjustment quality unknown."
    )
    rec["endpoint"] = (
        "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
    )
    rec["license"] = "library MIT; data: İş Yatırım website ToS, unofficial, personal"
    return rec


def probe_isyatirim_index(rec: dict[str, Any]) -> dict[str, Any]:
    from datetime import datetime as dt

    from isyatirimhisse import fetch_index_data

    end = dt.now(IST).date()
    start = end - timedelta(days=10)
    df = fetch_index_data(
        indices="XU100",
        start_date=start.strftime("%d-%m-%Y"),
        end_date=end.strftime("%d-%m-%Y"),
        save_to_excel=False,
    )
    rec["fields"] = _fields_from(df)
    rec["shape"] = _shape(df)
    rec["note"] = "XU100 index *level* history, not constituent list."
    rec["endpoint"] = (
        "https://www.isyatirim.com.tr/_Layouts/15/IsYatirim.Website/Common/ChartData.aspx/IndexHistoricalAll"
    )
    rec["license"] = "library MIT; data: İş Yatırım website ToS, unofficial, personal"
    return rec


def probe_isyatirim_financials(rec: dict[str, Any]) -> dict[str, Any]:
    from isyatirimhisse import fetch_financials

    df = fetch_financials(
        symbols=PROBE_TICKER,
        start_year=2024,
        end_year=2024,
        exchange="TRY",
        financial_group="1",
        save_to_excel=False,
    )
    rec["fields"] = _fields_from(df)
    rec["shape"] = _shape(df)
    rec["note"] = (
        "MaliTablo as-reported (financial_group=1 XI_29). "
        "itemCode prefixes in borsapy docs: 1/2 balance, 3 income, 4 cashflow. "
        "TMS 29 not applied. One year, one ticker only."
    )
    rec["endpoint"] = (
        "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo"
    )
    rec["license"] = "library MIT; data: İş Yatırım website ToS, unofficial, personal"
    rec["financial_group"] = "XI_29"
    return rec


def _call_timeout(fn, seconds: float):
    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

    with ThreadPoolExecutor(max_workers=1) as pool:
        fut = pool.submit(fn)
        try:
            return fut.result(timeout=seconds)
        except FuturesTimeout as exc:
            raise TimeoutError(f"timed out after {seconds}s") from exc


def probe_borsapy_ticker(rec: dict[str, Any]) -> dict[str, Any]:
    from borsapy.ticker import Ticker

    t = Ticker(PROBE_TICKER)
    info = None
    hist = None
    statements: dict[str, Any] = {}
    notes = []
    try:
        info = _call_timeout(lambda: t.info, 25)
        notes.append("info ok")
    except Exception as exc:
        notes.append(f"info fail: {type(exc).__name__}: {exc}")
    try:
        hist = _call_timeout(lambda: t.history(period="5d"), 25)
        notes.append("history ok")
    except Exception as exc:
        notes.append(f"history fail: {type(exc).__name__}: {exc}")
    for attr in ("balance_sheet", "income_stmt", "cashflow", "isin"):
        try:
            val = getattr(t, attr)
            statements[attr] = {"fields": _fields_from(val), "shape": _shape(val)}
            notes.append(f"{attr} ok")
        except Exception as exc:
            statements[attr] = {"error": f"{type(exc).__name__}: {exc}"}
            notes.append(f"{attr} fail: {type(exc).__name__}")

    rec["fields"] = _fields_from(info) + (["history:" + c for c in _fields_from(hist)] if hist is not None else [])
    rec["shape"] = {"info": _shape(info), "history": _shape(hist), "statements": statements}
    rec["note"] = (
        "import borsapy works only with bist_via/vendor/tradingview_screener stub "
        "(real package missing from PyPI). history/info typically TradingView "
        "(delayed); financials typically İş Yatırım MaliTablo. Personal/educational "
        "disclaimer in borsapy README; commercial BIST data needs a Borsa İstanbul "
        "license. TradingView ToS applies to price series if that path is used. "
        "Screener/scan remains blocked."
    )
    rec["license"] = (
        "library Apache-2.0; underlying data mixed (İş Yatırım, KAP, TradingView, BIST). "
        "borsapy itself: personal/educational only per its README."
    )
    rec["detail"] = notes
    if info is None and hist is None and all("error" in v for v in statements.values() if isinstance(v, dict)):
        rec["status"] = "fail"
        rec["error"] = "; ".join(notes)
    return rec


def probe_borsapy_index(rec: dict[str, Any]) -> dict[str, Any]:
    from borsapy.index import Index

    idx = Index("XU100")
    comps = idx.components
    rec["fields"] = _fields_from(comps)
    rec["shape"] = _shape(comps)
    rec["constituent_count"] = len(comps) if comps is not None else 0
    rec["note"] = (
        "XU100 constituents via borsapy Index, which uses "
        "https://www.borsaistanbul.com/datum/hisse_endeks_ds.csv when that fetch works. "
        "Count is observed at probe time, not stored as the project universe. "
        "Borsa İstanbul market-data license applies to redistribution."
    )
    rec["license"] = "BIST CSV: Borsa İstanbul; library Apache-2.0 personal/educational"
    rec["endpoint"] = "https://www.borsaistanbul.com/datum/hisse_endeks_ds.csv"
    if not comps:
        rec["status"] = "fail"
        rec["error"] = "empty components"
    return rec


def probe_borsapy_evds_catalog(rec: dict[str, Any]) -> dict[str, Any]:
    from borsapy.evds import EVDS

    ev = EVDS()
    cats = ev.categories
    rec["fields"] = _fields_from(cats)
    rec["shape"] = _shape(cats)
    rec["note"] = (
        "EVDS3 catalogue (anonymous SPA endpoints). Series history needs EVDS_API_KEY. "
        "Cite TCMB as source. PyPI package `evds` is EVDS2-era and was not used."
    )
    rec["license"] = "TCMB EVDS terms of use; free personal API key; cite source"
    rec["endpoint"] = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    rec["evds_key_present"] = EVDS_KEY_PRESENT
    return rec


def probe_kap_companies(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    url = "https://www.kap.org.tr/tr/api/company/items/IGS/A"
    r = requests.get(url, headers=KAP_HEADERS, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = (
        "KAP/MKK public website JSON — not the official Veri Yayın Servisi. "
        "Official REST requires Borsa İstanbul data-distribution contract + MKK IP/API key. "
        "High-volume site scraping is discouraged by KAP. Personal analysis only; "
        "redistribution/license for bulk website JSON is unclear."
    )
    r.raise_for_status()
    data = r.json()
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = (
        "IGS/A is all active BIST-listed companies, not XU100. "
        f"n={len(data) if isinstance(data, list) else 'n/a'}"
    )
    return rec


def probe_kap_member_filter(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    url = f"https://www.kap.org.tr/tr/api/member/filter/{PROBE_TICKER}"
    r = requests.get(url, headers={**KAP_HEADERS, "Referer": "https://www.kap.org.tr/tr/"}, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = "KAP public website JSON; official API licensed separately"
    r.raise_for_status()
    data = r.json()
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = "Ticker → mkkMemberOid / permaLink lookup."
    return rec


def probe_kap_disclosures(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    url = "https://www.kap.org.tr/tr/api/disclosures"
    r = requests.get(
        url,
        headers={**KAP_HEADERS, "Referer": "https://www.kap.org.tr/tr/bildirim-sorgu"},
        timeout=30,
    )
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = "KAP public website JSON; official API licensed separately"
    r.raise_for_status()
    data = r.json()
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = "Recent disclosure list (website API). PDF attachments not downloaded."
    return rec


def probe_kap_by_criteria(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    day = (date.today() - timedelta(days=1)).isoformat()
    url = "https://www.kap.org.tr/tr/api/disclosure/members/byCriteria"
    r = requests.post(
        url,
        headers={
            **KAP_HEADERS,
            "Content-Type": "application/json",
            "Referer": "https://www.kap.org.tr/tr/bildirim-sorgu",
        },
        json={
            "fromDate": day,
            "toDate": day,
            "mkkMemberOidList": [],
            "subjectList": [],
        },
        timeout=30,
    )
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = "KAP public website JSON; official API licensed separately"
    r.raise_for_status()
    data = r.json()
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = f"One calendar day ({day}) to stay small. Cap ~2000."
    return rec


def probe_kap_excel_list(rec: dict[str, Any]) -> dict[str, Any]:
    import io

    import pandas as pd
    import requests

    url = "https://www.kap.org.tr/tr/api/company/generic/excel/IGS/A"
    r = requests.get(url, headers=KAP_HEADERS, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = "KAP public export; not XU100; official API licensed separately"
    r.raise_for_status()
    df = pd.read_excel(io.BytesIO(r.content))
    rec["fields"] = _fields_from(df)
    rec["shape"] = _shape(df)
    rec["note"] = "Excel dump of IGS members (borsapy KAPProvider.EXCEL_URL). Not BIST 100."
    return rec


def probe_evds_catalog_http(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    url = "https://evds3.tcmb.gov.tr/igmevdsms-dis/categories/withDatagroups/type=json"
    r = requests.get(url, headers={"User-Agent": UA, "Accept": "application/json"}, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = "TCMB EVDS terms; catalogue may work without key"
    if r.status_code >= 400:
        rec["status"] = "fail"
        rec["error"] = r.text[:300]
        rec["note"] = "Catalogue HTTP failed."
        return rec
    try:
        data = r.json()
    except Exception:
        rec["status"] = "fail"
        rec["error"] = f"non-json body ({r.headers.get('content-type')})"
        rec["note"] = r.text[:200]
        return rec
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = "Anonymous EVDS3 catalogue."
    return rec


def probe_evds_series(rec: dict[str, Any]) -> dict[str, Any]:
    import requests

    key = evds_api_key()
    end = date.today()
    start = end - timedelta(days=14)
    # EVDS3 REST is path-style (no '?'). A '?' URL 404s — borsapy documents this.
    url = (
        "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
        f"series=TP.DK.USD.A.YTL"
        f"&startDate={start.strftime('%d-%m-%Y')}"
        f"&endDate={end.strftime('%d-%m-%Y')}"
        "&type=json"
    )
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if key:
        headers["key"] = key
    r = requests.get(url, headers=headers, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = (
        "https://evds3.tcmb.gov.tr/igmevdsms-dis/series=TP.DK.USD.A.YTL&type=json"
    )
    rec["license"] = "TCMB EVDS; key in header `key`; cite TCMB; do not charge extra for the data"
    rec["evds_key_present"] = bool(key)
    if not key:
        rec["note"] = (
            "EVDS_API_KEY not set. Series request sent without key to record status. "
            "Expected 403 on official REST. Not treated as a working series source."
        )
        if r.status_code == 200:
            rec["status"] = "ok"
            rec["fields"] = _fields_from(_safe_json(r))
            rec["shape"] = _shape(_safe_json(r))
            rec["note"] += " Unexpected 200 without key — inspect before relying on it."
        else:
            rec["status"] = "skip"
            rec["error"] = f"HTTP {r.status_code} without key"
        return rec
    r.raise_for_status()
    data = r.json()
    rec["fields"] = _fields_from(data)
    rec["shape"] = _shape(data)
    rec["note"] = "USD/TRY buying (TP.DK.USD.A.YTL), two-week window. Key used, not logged."
    return rec


def _safe_json(r) -> Any:
    try:
        return r.json()
    except Exception:
        return {"_text": r.text[:200]}


def probe_bist_csv(rec: dict[str, Any]) -> dict[str, Any]:
    import io

    import pandas as pd
    import requests

    url = "https://www.borsaistanbul.com/datum/hisse_endeks_ds.csv"
    r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    rec["http_status"] = r.status_code
    rec["endpoint"] = url
    rec["license"] = (
        "Borsa İstanbul official constituents CSV. Personal analysis. "
        "Redistribution of BIST data is typically licensed; do not treat as open data."
    )
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), sep=";")
    rec["fields"] = _fields_from(df)
    rec["shape"] = _shape(df)
    xu = None
    if "ENDEKS KODU" in df.columns:
        xu = df[df["ENDEKS KODU"].astype(str).str.upper() == "XU100"]
        rec["xu100_row_count"] = int(len(xu))
    rec["note"] = (
        "Official BIST index-constituent file used by borsapy.BistIndexProvider. "
        "If XU100 rows exist this is a candidate universe source — not stored."
    )
    return rec


def persist_runs(results: list[dict[str, Any]]) -> None:
    if not DB_PATH.exists():
        return
    conn = sqlite3.connect(DB_PATH)
    try:
        for rec in results:
            conn.execute(
                """
                INSERT INTO source_runs
                    (source, started_at, finished_at, status, http_status, fields_json, note)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.get("source"),
                    rec.get("started_at"),
                    rec.get("finished_at"),
                    rec.get("status"),
                    rec.get("http_status"),
                    json.dumps(rec.get("fields") or [], ensure_ascii=False),
                    (rec.get("note") or "")[:2000],
                ),
            )
        conn.commit()
    finally:
        conn.close()


def main() -> None:
    os.chdir(ROOT)
    results = [
        _run("isyatirimhisse.fetch_stock_data", probe_isyatirim_stock),
        _run("isyatirimhisse.fetch_index_data", probe_isyatirim_index),
        _run("isyatirimhisse.fetch_financials", probe_isyatirim_financials),
        _run("borsapy.ticker", probe_borsapy_ticker),
        _run("borsapy.index.XU100", probe_borsapy_index),
        _run("borsapy.evds.catalogue", probe_borsapy_evds_catalog),
        _run("kap.company.items.IGS", probe_kap_companies),
        _run("kap.member.filter", probe_kap_member_filter),
        _run("kap.disclosures", probe_kap_disclosures),
        _run("kap.byCriteria", probe_kap_by_criteria),
        _run("kap.company.excel.IGS", probe_kap_excel_list),
        _run("bist.hisse_endeks_ds.csv", probe_bist_csv),
        _run("tcmb.evds.catalogue_http", probe_evds_catalog_http),
        _run("tcmb.evds.series", probe_evds_series),
    ]
    persist_runs(results)
    summary = {
        "checked_at": _now(),
        "probe_ticker": PROBE_TICKER,
        "evds_key_present": EVDS_KEY_PRESENT,
        "results": [
            {
                k: rec[k]
                for k in rec
                if k != "trace" or rec.get("status") != "ok"
            }
            for rec in results
        ],
    }
    out = ROOT / "data" / "connectivity_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(
        {
            "checked_at": summary["checked_at"],
            "evds_key_present": EVDS_KEY_PRESENT,
            "outcomes": [
                {
                    "source": r["source"],
                    "status": r["status"],
                    "http_status": r.get("http_status"),
                    "fields": r.get("fields"),
                    "error": r.get("error"),
                    "note": (r.get("note") or "")[:180],
                }
                for r in results
            ],
        },
        indent=2,
        ensure_ascii=False,
        default=str,
    ))


if __name__ == "__main__":
    main()
