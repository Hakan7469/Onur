"""BIST 100 company-list data model.

No hardcoded constituents. Rows are filled only from a live source
(index snapshot) in a later phase. Faz 1 defines the shape only.
"""

from __future__ import annotations

from dataclasses import dataclass, fields


@dataclass
class Company:
    ticker: str
    source: str
    name: str | None = None
    isin: str | None = None
    kap_member_oid: str | None = None
    mkk_member_oid: str | None = None
    sector: str | None = None
    industry: str | None = None
    market: str | None = None
    reporting_currency: str | None = None
    company_type: str | None = None  # industrial/bank/insurance/holding/gyo/other
    website: str | None = None
    updated_at: str | None = None


@dataclass
class IndexConstituent:
    index_code: str  # XU100
    ticker: str
    as_of: str
    source: str
    name: str | None = None
    weight: float | None = None


COMPANY_FIELDS = tuple(f.name for f in fields(Company))
CONSTITUENT_FIELDS = tuple(f.name for f in fields(IndexConstituent))
