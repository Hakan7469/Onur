"""Pull as-reported annual (period 12) line items. Codes first, names as fallback."""

from __future__ import annotations

from typing import Any

INDUSTRIAL_CODES = {
    "revenue": ("3C",),
    "gross_profit": ("3D", "3CAB"),
    "ebit": ("3DF",),
    "net_income": ("3Z", "3L", "3J"),
    "total_assets": ("1BL",),
    "current_assets": ("1A",),
    "current_liab": ("2A",),
    "equity": ("2O", "2N"),
    "cash": ("1AA",),
    "st_debt": ("2AA",),
    "lt_debt": ("2BA",),
    "operating_cf": ("4C",),
    "fcf": ("4CB",),
    "financial_expense": ("3HC",),
}

BANK_CODES = {
    "net_interest_income": ("3C", "3AAR"),  # net faiz / katılım net kâr payı
    "net_income": ("3Z", "2OV"),
    "total_assets": ("1Z",),
    "equity": ("2O",),
    "loans": ("1AF",),
    "deposits": ("2A",),  # mevduat veya toplanan fonlar
    "revenue": ("3CE", "3ABH", "3C", "3AAR"),
}

INSURANCE_CODES = {
    "tech_income_nonlife": ("3A",),
    "tech_income_life": ("3D",),
    "net_income": ("3Z",),
    "total_assets": ("1Z",),
    "equity": ("2O",),
}

INDUSTRIAL_NAMES = {
    "revenue": ("Satış Gelirleri",),
    "gross_profit": ("BRÜT KAR (ZARAR)",),
    "ebit": ("FAALİYET KARI (ZARARI)",),
    "net_income": ("Ana Ortaklık Payları", "DÖNEM KARI (ZARARI)"),
    "total_assets": ("TOPLAM VARLIKLAR",),
    "equity": ("Ana Ortaklığa Ait Özkaynaklar", "Özkaynaklar"),
    "cash": ("Nakit ve Nakit Benzerleri",),
    "fcf": ("Serbest Nakit Akım",),
}

BANK_NAMES = {
    "net_income": ("XXIII. NET DÖNEM KARI/ZARARI (XVII+XXII)",),
    "total_assets": ("AKTİF TOPLAMI",),
    "equity": ("XVI. ÖZKAYNAKLAR",),
    "loans": ("VI. KREDİLER",),
    "deposits": ("I. MEVDUAT",),
}


def family_of(company_type: str | None, name: str | None = None) -> str:
    if company_type == "bank":
        return "bank"
    if company_type == "insurance":
        return "insurance"
    n = (name or "").upper().replace("İ", "I")
    if any(k in n for k in ("SIGORTA", "HAYAT EMEKLILIK", "HAYAT EMEKLİLİK")):
        return "insurance"
    if "KATILIM BANK" in n or n.endswith("BANKASI A.S.") or " BANKASI " in n:
        return "bank"
    return "industrial"


def load_annual_maps(conn, ticker: str, group: str) -> dict[int, dict[str, tuple[str, float]]]:
    """year -> {line_code: (name, value), and name -> too via parallel}."""
    rows = conn.execute(
        """
        SELECT fiscal_year, line_code, line_name_tr, value
        FROM financial_line_items
        WHERE ticker = ? AND fiscal_period = 12 AND financial_group = ?
        """,
        (ticker, group),
    ).fetchall()
    by_year: dict[int, dict[str, tuple[str, float]]] = {}
    for year, code, name, value in rows:
        if year is None or value is None:
            continue
        by_year.setdefault(int(year), {})
        if code:
            by_year[int(year)][str(code)] = (name or "", float(value))
            if name:
                by_year[int(year)][f"name:{name.strip()}"] = (name, float(value))
    return by_year


def preferred_group(conn, ticker: str, family: str) -> str:
    want = "UFRS" if family in {"bank", "insurance"} else "XI_29"
    have = [
        r[0]
        for r in conn.execute(
            "SELECT DISTINCT financial_group FROM financial_line_items WHERE ticker = ?",
            (ticker,),
        )
    ]
    if want in have:
        return want
    return have[0] if have else want


def pick(year_map: dict[str, tuple[str, float]], codes: tuple[str, ...], names: tuple[str, ...] = ()) -> float | None:
    for c in codes:
        if c in year_map:
            return year_map[c][1]
    for n in names:
        key = f"name:{n}"
        if key in year_map:
            return year_map[key][1]
    return None


def _blank_items() -> dict[str, Any]:
    return {
        "revenue": None,
        "gross_profit": None,
        "ebit": None,
        "net_income": None,
        "total_assets": None,
        "current_assets": None,
        "current_liab": None,
        "equity": None,
        "cash": None,
        "financial_debt": None,
        "operating_cf": None,
        "fcf": None,
        "financial_expense": None,
        "loans": None,
        "deposits": None,
        "net_interest_income": None,
    }


def extract_year(year_map: dict[str, tuple[str, float]], family: str) -> dict[str, Any]:
    if family == "insurance":
        codes, names = INSURANCE_CODES, BANK_NAMES
        nonlife = pick(year_map, codes["tech_income_nonlife"])
        life = pick(year_map, codes["tech_income_life"])
        revenue = None if nonlife is None and life is None else (nonlife or 0) + (life or 0)
        out = _blank_items()
        out.update(
            {
                "revenue": revenue,
                "net_income": pick(year_map, codes["net_income"], names.get("net_income", ())),
                "total_assets": pick(year_map, codes["total_assets"], names.get("total_assets", ())),
                "equity": pick(year_map, codes["equity"], names.get("equity", ())),
            }
        )
        return out
    if family == "bank":
        codes, names = BANK_CODES, BANK_NAMES
        revenue = pick(year_map, codes["revenue"], ())
        nii = pick(year_map, codes["net_interest_income"], ())
        if revenue is None:
            revenue = nii
        out = _blank_items()
        out.update(
            {
                "revenue": revenue,
                "net_income": pick(year_map, codes["net_income"], names.get("net_income", ())),
                "total_assets": pick(year_map, codes["total_assets"], names.get("total_assets", ())),
                "equity": pick(year_map, codes["equity"], names.get("equity", ())),
                "loans": pick(year_map, codes["loans"], names.get("loans", ())),
                "deposits": pick(year_map, codes["deposits"], names.get("deposits", ())),
                "net_interest_income": nii,
            }
        )
        return out
    codes, names = INDUSTRIAL_CODES, INDUSTRIAL_NAMES
    st = pick(year_map, codes["st_debt"])
    lt = pick(year_map, codes["lt_debt"])
    debt = None if st is None and lt is None else (st or 0) + (lt or 0)
    return {
        "revenue": pick(year_map, codes["revenue"], names["revenue"]),
        "gross_profit": pick(year_map, codes["gross_profit"], names["gross_profit"]),
        "ebit": pick(year_map, codes["ebit"], names["ebit"]),
        "net_income": pick(year_map, codes["net_income"], names["net_income"]),
        "total_assets": pick(year_map, codes["total_assets"], names["total_assets"]),
        "current_assets": pick(year_map, codes["current_assets"]),
        "current_liab": pick(year_map, codes["current_liab"]),
        "equity": pick(year_map, codes["equity"], names["equity"]),
        "cash": pick(year_map, codes["cash"], names["cash"]),
        "financial_debt": debt,
        "operating_cf": pick(year_map, codes["operating_cf"]),
        "fcf": pick(year_map, codes["fcf"], names["fcf"]),
        "financial_expense": pick(year_map, codes["financial_expense"]),
        "loans": None,
        "deposits": None,
        "net_interest_income": None,
    }
