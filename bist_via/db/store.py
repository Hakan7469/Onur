"""SQLite helpers. As-reported only; no valuation writes."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from config.settings import DB_PATH, SCHEMA_PATH

IST = timezone(timedelta(hours=3), name="Europe/Istanbul")


def now_iso() -> str:
    return datetime.now(IST).isoformat()


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("schema_version", "7"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("tms29_analysis_policy", "cpi_deflation_not_full_ias29"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("quality_mos_separated", "true"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("decision_engine", "true"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("auto_orders", "false"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        ("portfolio_style", "balanced"),
    )
    conn.commit()


def log_run(
    conn: sqlite3.Connection,
    source: str,
    status: str,
    started_at: str,
    finished_at: str | None = None,
    http_status: int | None = None,
    fields: list | None = None,
    note: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO source_runs
            (source, started_at, finished_at, status, http_status, fields_json, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            source,
            started_at,
            finished_at or now_iso(),
            status,
            http_status,
            json.dumps(fields or [], ensure_ascii=False),
            (note or "")[:2000],
        ),
    )


def upsert_company(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    ticker = (row.get("ticker") or "").upper().strip()
    if not ticker:
        return
    conn.execute(
        """
        INSERT INTO companies (
            ticker, name, isin, kap_member_oid, mkk_member_oid, sector, industry,
            market, reporting_currency, company_type, website, source, updated_at
        ) VALUES (
            :ticker, :name, :isin, :kap_member_oid, :mkk_member_oid, :sector, :industry,
            :market, :reporting_currency, :company_type, :website, :source, :updated_at
        )
        ON CONFLICT(ticker) DO UPDATE SET
            name = CASE
                WHEN excluded.name IS NULL THEN companies.name
                WHEN companies.name IS NOT NULL
                     AND length(trim(companies.name)) > length(trim(excluded.name))
                    THEN companies.name
                ELSE excluded.name
            END,
            isin = COALESCE(excluded.isin, companies.isin),
            kap_member_oid = COALESCE(excluded.kap_member_oid, companies.kap_member_oid),
            mkk_member_oid = COALESCE(excluded.mkk_member_oid, companies.mkk_member_oid),
            sector = COALESCE(excluded.sector, companies.sector),
            industry = COALESCE(excluded.industry, companies.industry),
            market = COALESCE(excluded.market, companies.market),
            reporting_currency = COALESCE(excluded.reporting_currency, companies.reporting_currency),
            company_type = COALESCE(excluded.company_type, companies.company_type),
            website = COALESCE(excluded.website, companies.website),
            source = excluded.source,
            updated_at = excluded.updated_at
        """,
        {
            "ticker": ticker,
            "name": row.get("name"),
            "isin": row.get("isin"),
            "kap_member_oid": row.get("kap_member_oid"),
            "mkk_member_oid": row.get("mkk_member_oid"),
            "sector": row.get("sector"),
            "industry": row.get("industry"),
            "market": row.get("market"),
            "reporting_currency": row.get("reporting_currency") or "TRY",
            "company_type": row.get("company_type"),
            "website": row.get("website"),
            "source": row.get("source") or "unknown",
            "updated_at": row.get("updated_at") or now_iso(),
        },
    )


def upsert_constituent(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO index_constituents
            (index_code, ticker, name, weight, as_of, source)
        VALUES (:index_code, :ticker, :name, :weight, :as_of, :source)
        """,
        row,
    )


def insert_financials(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO financial_line_items (
                ticker, statement_type, period_end, period_label, period_type,
                fiscal_year, fiscal_period, line_code, line_name_tr, line_name_en,
                value, currency, unit, financial_group, consolidation,
                tms29_status, source, fetched_at
            ) VALUES (
                :ticker, :statement_type, :period_end, :period_label, :period_type,
                :fiscal_year, :fiscal_period, :line_code, :line_name_tr, :line_name_en,
                :value, :currency, :unit, :financial_group, :consolidation,
                'as_reported', :source, :fetched_at
            )
            """,
            row,
        )
        n += 1
    return n


def insert_prices(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO prices (
                ticker, date, open, high, low, close, adj_close, volume,
                currency, adjusted_flag, source, fetched_at
            ) VALUES (
                :ticker, :date, :open, :high, :low, :close, :adj_close, :volume,
                :currency, :adjusted_flag, :source, :fetched_at
            )
            """,
            row,
        )
        n += 1
    return n


def insert_macro(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO macro_series (
                series_code, series_name, date, value, unit, frequency, source, fetched_at
            ) VALUES (
                :series_code, :series_name, :date, :value, :unit, :frequency, :source, :fetched_at
            )
            """,
            row,
        )
        n += 1
    return n


def insert_disclosures(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO kap_disclosures (
                disclosure_index, ticker, publish_date, title, subject, summary,
                disclosure_class, disclosure_type, attachment_count, source, fetched_at
            ) VALUES (
                :disclosure_index, :ticker, :publish_date, :title, :subject, :summary,
                :disclosure_class, :disclosure_type, :attachment_count, :source, :fetched_at
            )
            """,
            row,
        )
        n += 1
    return n


def xu100_tickers(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        """
        SELECT ticker FROM index_constituents
        WHERE index_code = 'XU100'
        ORDER BY ticker
        """
    ).fetchall()
    # latest snapshot only if multiple as_of
    latest = conn.execute(
        "SELECT MAX(as_of) FROM index_constituents WHERE index_code = 'XU100'"
    ).fetchone()[0]
    if not latest:
        return []
    rows = conn.execute(
        """
        SELECT DISTINCT ticker FROM index_constituents
        WHERE index_code = 'XU100' AND as_of = ?
        ORDER BY ticker
        """,
        (latest,),
    ).fetchall()
    return [r[0] for r in rows]


def replace_analysis(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO analysis_annual (
                ticker, fiscal_year, company_type, family,
                revenue, gross_profit, ebit, net_income, total_assets,
                current_assets, current_liab, equity, cash, financial_debt,
                operating_cf, fcf, financial_expense, loans, deposits, net_interest_income,
                gross_margin, ebit_margin, net_margin, roe, roa, current_ratio,
                debt_to_equity, interest_coverage, fcf_to_net_income, equity_to_assets,
                loans_to_deposits, revenue_yoy_nominal, net_income_yoy_nominal,
                equity_yoy_nominal, revenue_yoy_real, net_income_yoy_real, equity_yoy_real,
                cpi_index, cpi_base_index, revenue_real, net_income_real, equity_real,
                data_quality, tms29_note, computed_at
            ) VALUES (
                :ticker, :fiscal_year, :company_type, :family,
                :revenue, :gross_profit, :ebit, :net_income, :total_assets,
                :current_assets, :current_liab, :equity, :cash, :financial_debt,
                :operating_cf, :fcf, :financial_expense, :loans, :deposits, :net_interest_income,
                :gross_margin, :ebit_margin, :net_margin, :roe, :roa, :current_ratio,
                :debt_to_equity, :interest_coverage, :fcf_to_net_income, :equity_to_assets,
                :loans_to_deposits, :revenue_yoy_nominal, :net_income_yoy_nominal,
                :equity_yoy_nominal, :revenue_yoy_real, :net_income_yoy_real, :equity_yoy_real,
                :cpi_index, :cpi_base_index, :revenue_real, :net_income_real, :equity_real,
                :data_quality, :tms29_note, :computed_at
            )
            """,
            row,
        )
        n += 1
    return n


def replace_valuation(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO valuation_latest (
                ticker, family, fiscal_year, price_date, price_adj,
                shares, shares_source, market_cap, eps, bvps, pe, pb,
                graham_number, mos_graham, value_15pe, mos_15pe, earnings_yield,
                quality_score, quality_passed, quality_applicable,
                quality_tests_json, valuation_flags_json, notes, computed_at
            ) VALUES (
                :ticker, :family, :fiscal_year, :price_date, :price_adj,
                :shares, :shares_source, :market_cap, :eps, :bvps, :pe, :pb,
                :graham_number, :mos_graham, :value_15pe, :mos_15pe, :earnings_yield,
                :quality_score, :quality_passed, :quality_applicable,
                :quality_tests_json, :valuation_flags_json, :notes, :computed_at
            )
            """,
            row,
        )
        n += 1
    return n


def replace_decisions(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    for row in rows:
        conn.execute(
            """
            INSERT OR REPLACE INTO decision_latest (
                ticker, family, action, if_held, if_not_held, rule_id,
                quality_score, mos_graham, earnings_yield, pe,
                reason_tr, flags_json, computed_at
            ) VALUES (
                :ticker, :family, :action, :if_held, :if_not_held, :rule_id,
                :quality_score, :mos_graham, :earnings_yield, :pe,
                :reason_tr, :flags_json, :computed_at
            )
            """,
            row,
        )
        n += 1
    return n


def replace_portfolio(
    conn: sqlite3.Connection,
    meta: dict[str, Any],
    positions: Iterable[dict[str, Any]],
    skipped: Iterable[dict[str, Any]],
) -> dict[str, int]:
    conn.execute("DELETE FROM portfolio_position")
    conn.execute("DELETE FROM portfolio_skipped")
    conn.execute("DELETE FROM portfolio_meta")
    conn.execute(
        """
        INSERT INTO portfolio_meta (
            id, style, capital_try, max_names, max_weight, family_cap, min_cash,
            n_holdings, cash_weight, cash_try, notes, computed_at
        ) VALUES (
            1, :style, :capital_try, :max_names, :max_weight, :family_cap, :min_cash,
            :n_holdings, :cash_weight, :cash_try, :notes, :computed_at
        )
        """,
        meta,
    )
    n_pos = 0
    for row in positions:
        conn.execute(
            """
            INSERT INTO portfolio_position (
                ticker, family, action, quality_score, mos_graham,
                weight, amount_try, price_adj, shares_est, reason_tr, computed_at
            ) VALUES (
                :ticker, :family, :action, :quality_score, :mos_graham,
                :weight, :amount_try, :price_adj, :shares_est, :reason_tr, :computed_at
            )
            """,
            row,
        )
        n_pos += 1
    n_skip = 0
    for row in skipped:
        conn.execute(
            """
            INSERT INTO portfolio_skipped (
                ticker, family, action, quality_score, mos_graham, skip_reason, computed_at
            ) VALUES (
                :ticker, :family, :action, :quality_score, :mos_graham, :skip_reason, :computed_at
            )
            """,
            row,
        )
        n_skip += 1
    return {"positions": n_pos, "skipped": n_skip}


def summary(conn: sqlite3.Connection) -> dict[str, Any]:
    def count(sql: str, args: tuple = ()) -> int:
        return int(conn.execute(sql, args).fetchone()[0])

    latest = conn.execute(
        "SELECT MAX(as_of) FROM index_constituents WHERE index_code = 'XU100'"
    ).fetchone()[0]
    return {
        "companies": count("SELECT COUNT(*) FROM companies"),
        "xu100_constituents": count(
            "SELECT COUNT(*) FROM index_constituents WHERE index_code = 'XU100' AND as_of = ?",
            (latest,),
        )
        if latest
        else 0,
        "xu100_as_of": latest,
        "financial_rows": count("SELECT COUNT(*) FROM financial_line_items"),
        "financial_tickers": count("SELECT COUNT(DISTINCT ticker) FROM financial_line_items"),
        "price_rows": count("SELECT COUNT(*) FROM prices"),
        "price_tickers": count("SELECT COUNT(DISTINCT ticker) FROM prices"),
        "adj_close_nonnull": count("SELECT COUNT(*) FROM prices WHERE adj_close IS NOT NULL"),
        "macro_rows": count("SELECT COUNT(*) FROM macro_series"),
        "kap_disclosures": count("SELECT COUNT(*) FROM kap_disclosures"),
        "source_runs": count("SELECT COUNT(*) FROM source_runs"),
        "analysis_rows": count("SELECT COUNT(*) FROM analysis_annual")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='analysis_annual'"
        ).fetchone()
        else 0,
        "analysis_tickers": count("SELECT COUNT(DISTINCT ticker) FROM analysis_annual")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='analysis_annual'"
        ).fetchone()
        else 0,
        "valuation_rows": count("SELECT COUNT(*) FROM valuation_latest")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='valuation_latest'"
        ).fetchone()
        else 0,
        "decision_rows": count("SELECT COUNT(*) FROM decision_latest")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='decision_latest'"
        ).fetchone()
        else 0,
        "portfolio_positions": count("SELECT COUNT(*) FROM portfolio_position")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='portfolio_position'"
        ).fetchone()
        else 0,
        "followup_runs": count("SELECT COUNT(*) FROM followup_run")
        if conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='followup_run'"
        ).fetchone()
        else 0,
    }
