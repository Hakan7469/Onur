from __future__ import annotations

import time

from config.settings import REQUEST_SLEEP_S, USER_AGENT

KAP_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "tr",
    "Referer": "https://www.kap.org.tr/tr/bist-sirketler",
}


def sleep(seconds: float | None = None) -> None:
    time.sleep(REQUEST_SLEEP_S if seconds is None else seconds)


def normalize_ticker(raw: str | None) -> str:
    if not raw:
        return ""
    t = str(raw).strip().upper()
    t = t.replace(".IS", "").replace(".E", "")
    if "," in t:
        t = t.split(",")[0].strip()
    return t


def statement_type_from_code(code: str | None) -> str:
    if not code:
        return "unclassified"
    c = str(code).strip()
    if c.startswith(("1", "2")):
        return "balance_sheet"
    if c.startswith("3"):
        return "income_stmt"
    if c.startswith("4"):
        return "cashflow"
    return "unclassified"


def company_type_from_text(*parts: str | None) -> str:
    blob = " ".join(p or "" for p in parts).upper()
    if "BANKA" in blob or "BANK" in blob:
        return "bank"
    if "SİGORTA" in blob or "SIGORTA" in blob or "INSUR" in blob:
        return "insurance"
    if "GYO" in blob or "GAYRIMENKUL YATIRIM ORTAKLI" in blob:
        return "gyo"
    if "HOLDING" in blob:
        return "holding"
    return "industrial"
