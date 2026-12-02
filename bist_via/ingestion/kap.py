"""KAP public website JSON: enrich companies + recent disclosure metadata. Official REST not used."""

from __future__ import annotations

from datetime import date, timedelta

import requests

from db.store import insert_disclosures, log_run, now_iso, upsert_company, xu100_tickers
from ingestion.common import KAP_HEADERS, company_type_from_text, normalize_ticker, sleep

IGS_URL = "https://www.kap.org.tr/tr/api/company/items/IGS/A"
FILTER_URL = "https://www.kap.org.tr/tr/api/member/filter/{ticker}"
CRITERIA_URL = "https://www.kap.org.tr/tr/api/disclosure/members/byCriteria"


def ingest_kap_companies(conn) -> dict:
    started = now_iso()
    sleep()
    r = requests.get(IGS_URL, headers=KAP_HEADERS, timeout=60)
    r.raise_for_status()
    data = r.json()
    universe = set(xu100_tickers(conn))
    n = 0
    matched = set()
    for item in data if isinstance(data, list) else []:
        raw = str(item.get("stockCode") or "")
        candidates = {normalize_ticker(p) for p in raw.replace(";", ",").split(",") if p.strip()}
        ticker = next((c for c in candidates if c in universe), normalize_ticker(raw))
        if not ticker or ticker not in universe:
            continue
        matched.add(ticker)
        title = item.get("kapMemberTitle")
        ctype = company_type_from_text(title, item.get("financialType"), item.get("kapTypes") and str(item.get("kapTypes")))
        upsert_company(
            conn,
            {
                "ticker": ticker,
                "name": title,
                "kap_member_oid": item.get("kapMemberOid"),
                "mkk_member_oid": item.get("mkkMemberOid"),
                "company_type": ctype,
                "reporting_currency": "TRY",
                "source": "kap.company.items.IGS",
                "updated_at": now_iso(),
            },
        )
        n += 1
    missing = sorted(universe - matched)
    for ticker in missing:
        sleep()
        fr = requests.get(
            FILTER_URL.format(ticker=ticker),
            headers={**KAP_HEADERS, "Referer": "https://www.kap.org.tr/tr/"},
            timeout=30,
        )
        if fr.status_code != 200:
            continue
        info = fr.json()
        rec = info[0] if isinstance(info, list) and info else info
        if not isinstance(rec, dict):
            continue
        title = rec.get("title") or rec.get("kapMemberTitle")
        upsert_company(
            conn,
            {
                "ticker": ticker,
                "name": title,
                "mkk_member_oid": rec.get("mkkMemberOid"),
                "company_type": company_type_from_text(title, ticker),
                "reporting_currency": "TRY",
                "source": "kap.member.filter",
                "updated_at": now_iso(),
            },
        )
        n += 1
        matched.add(ticker)
    conn.commit()
    log_run(
        conn,
        "kap.igs.enrich",
        "ok",
        started,
        http_status=r.status_code,
        fields=list(data[0].keys()) if data else [],
        note=f"matched {n} of IGS {len(data) if isinstance(data, list) else 0} to XU100",
    )
    conn.commit()
    return {"status": "ok", "matched": n, "igs_n": len(data) if isinstance(data, list) else 0}


def ingest_kap_disclosures(conn, days: int = 7) -> dict:
    started = now_iso()
    end = date.today()
    start = end - timedelta(days=days)
    sleep()
    r = requests.post(
        CRITERIA_URL,
        headers={**KAP_HEADERS, "Content-Type": "application/json", "Referer": "https://www.kap.org.tr/tr/bildirim-sorgu"},
        json={
            "fromDate": start.isoformat(),
            "toDate": end.isoformat(),
            "mkkMemberOidList": [],
            "subjectList": [],
        },
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    universe = set(xu100_tickers(conn))
    fetched = now_iso()
    rows = []
    for d in data if isinstance(data, list) else []:
        ticker = normalize_ticker(d.get("stockCodes") or d.get("relatedStocks"))
        if ticker and ticker not in universe:
            continue
        if not ticker:
            continue
        rows.append(
            {
                "disclosure_index": d.get("disclosureIndex"),
                "ticker": ticker,
                "publish_date": d.get("publishDate"),
                "title": d.get("kapTitle"),
                "subject": d.get("subject"),
                "summary": d.get("summary"),
                "disclosure_class": d.get("disclosureClass"),
                "disclosure_type": d.get("disclosureType"),
                "attachment_count": d.get("attachmentCount"),
                "source": "kap.byCriteria",
                "fetched_at": fetched,
            }
        )
    n = insert_disclosures(conn, rows)
    conn.commit()
    log_run(
        conn,
        "kap.byCriteria",
        "ok",
        started,
        http_status=r.status_code,
        fields=list(data[0].keys()) if data else [],
        note=f"window {start}..{end} raw={len(data) if isinstance(data, list) else 0} stored_xu100={n}",
    )
    conn.commit()
    return {"status": "ok", "stored": n, "raw": len(data) if isinstance(data, list) else 0}
