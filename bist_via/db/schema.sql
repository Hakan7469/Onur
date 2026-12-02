-- BIST-VIA Faz 1 SQLite schema
-- Policy: store financials as-reported. TMS 29 adjustment is analysis-layer only (later).
-- No valuation, no AL/BEKLE/SAT/İZLE/REDDET tables, no order tables.
-- Do not seed sample companies. Universe is filled only from a live source.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR REPLACE INTO schema_meta (key, value) VALUES
    ('schema_version', '1'),
    ('tms29_storage_policy', 'as_reported'),
    ('universe', 'BIST 100 (XU100)'),
    ('auto_orders', 'false'),
    ('llm_phase_1_2', 'false');

-- Master of issuers we may track. Not a hardcoded BIST 100 list.
CREATE TABLE IF NOT EXISTS companies (
    ticker              TEXT PRIMARY KEY,
    name                TEXT,
    isin                TEXT,
    kap_member_oid      TEXT,
    mkk_member_oid      TEXT,
    sector              TEXT,
    industry            TEXT,
    market              TEXT,
    reporting_currency  TEXT,
    company_type        TEXT,  -- industrial | bank | insurance | holding | gyo | other (unset in Faz 1)
    website             TEXT,
    source              TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

-- Point-in-time XU100 (or other index) membership. as_of is the fetch date.
CREATE TABLE IF NOT EXISTS index_constituents (
    index_code  TEXT NOT NULL,          -- XU100
    ticker      TEXT NOT NULL,
    name        TEXT,
    weight      REAL,
    as_of       TEXT NOT NULL,          -- ISO date of the snapshot
    source      TEXT NOT NULL,
    PRIMARY KEY (index_code, ticker, as_of, source)
);

-- Long-format financials. One row = one line item × one period × one source.
-- Values are as published (as-reported). tms29_status stays 'as_reported' in Faz 1.
CREATE TABLE IF NOT EXISTS financial_line_items (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker               TEXT NOT NULL,
    statement_type       TEXT NOT NULL,  -- balance_sheet | income_stmt | cashflow | unclassified
    period_end           TEXT,           -- ISO date if known
    period_label         TEXT NOT NULL,  -- source label, e.g. 2024/12
    period_type          TEXT,           -- annual | quarterly | ytd
    fiscal_year          INTEGER,
    fiscal_period        INTEGER,        -- 3, 6, 9, 12
    line_code            TEXT,           -- source-native itemCode
    line_name_tr         TEXT,
    line_name_en         TEXT,
    value                REAL,
    currency             TEXT,
    unit                 TEXT,           -- as source reports (TL, thousand TL, …)
    financial_group      TEXT,           -- XI_29 | UFRS | UFRS_K
    consolidation        TEXT,
    tms29_status         TEXT NOT NULL DEFAULT 'as_reported'
                         CHECK (tms29_status = 'as_reported'),
    source               TEXT NOT NULL,
    fetched_at           TEXT NOT NULL,
    UNIQUE (
        ticker, statement_type, period_label, line_code,
        financial_group, currency, source
    )
);

CREATE INDEX IF NOT EXISTS idx_fin_ticker_period
    ON financial_line_items (ticker, period_label);

-- Personal-analysis prices. Source and ToS must be recorded; never invent series.
CREATE TABLE IF NOT EXISTS prices (
    ticker        TEXT NOT NULL,
    date          TEXT NOT NULL,
    open          REAL,
    high          REAL,
    low           REAL,
    close         REAL,
    adj_close     REAL,
    volume        REAL,
    currency      TEXT,
    adjusted_flag TEXT,              -- unknown | split | split_div | raw
    source        TEXT NOT NULL,
    fetched_at    TEXT NOT NULL,
    PRIMARY KEY (ticker, date, source)
);

-- TCMB EVDS (and similar) macro series. Key required for official series data.
CREATE TABLE IF NOT EXISTS macro_series (
    series_code  TEXT NOT NULL,
    series_name  TEXT,
    date         TEXT NOT NULL,
    value        REAL,
    unit         TEXT,
    frequency    TEXT,
    source       TEXT NOT NULL,
    fetched_at   TEXT NOT NULL,
    PRIMARY KEY (series_code, date, source)
);

-- KAP disclosure metadata only. PDF bodies are not stored in Faz 1.
CREATE TABLE IF NOT EXISTS kap_disclosures (
    disclosure_index   INTEGER NOT NULL,
    ticker             TEXT,
    publish_date       TEXT,
    title              TEXT,
    subject            TEXT,
    summary            TEXT,
    disclosure_class   TEXT,
    disclosure_type    TEXT,
    attachment_count   INTEGER,
    source             TEXT NOT NULL,
    fetched_at         TEXT NOT NULL,
    PRIMARY KEY (disclosure_index, source)
);

-- Connectivity / fetch audit. No secrets.
CREATE TABLE IF NOT EXISTS source_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT NOT NULL,
    started_at   TEXT NOT NULL,
    finished_at  TEXT,
    status       TEXT NOT NULL,      -- ok | fail | skip | blocked | license_unclear
    http_status  INTEGER,
    fields_json  TEXT,               -- observed field names, not row dumps
    note         TEXT
);

-- Faz 3: analysis layer. Does not rewrite as-reported financials.
-- CPI-deflated growth is NOT a full TMS 29 restatement. No AL/SAT, no MOS.
CREATE TABLE IF NOT EXISTS analysis_annual (
    ticker                  TEXT NOT NULL,
    fiscal_year             INTEGER NOT NULL,
    company_type            TEXT,
    family                  TEXT,  -- industrial | bank | insurance | other
    -- as-reported (nominal TRY)
    revenue                 REAL,
    gross_profit            REAL,
    ebit                    REAL,
    net_income              REAL,
    total_assets            REAL,
    current_assets          REAL,
    current_liab            REAL,
    equity                  REAL,
    cash                    REAL,
    financial_debt          REAL,
    operating_cf            REAL,
    fcf                     REAL,
    financial_expense       REAL,
    -- banks
    loans                   REAL,
    deposits                REAL,
    net_interest_income     REAL,
    -- ratios from same-year as-reported (nominal)
    gross_margin            REAL,
    ebit_margin             REAL,
    net_margin              REAL,
    roe                     REAL,
    roa                     REAL,
    current_ratio           REAL,
    debt_to_equity          REAL,
    interest_coverage       REAL,
    fcf_to_net_income       REAL,
    equity_to_assets        REAL,
    loans_to_deposits       REAL,
    -- yoy
    revenue_yoy_nominal     REAL,
    net_income_yoy_nominal  REAL,
    equity_yoy_nominal      REAL,
    revenue_yoy_real        REAL,
    net_income_yoy_real     REAL,
    equity_yoy_real         REAL,
    -- CPI (analysis only)
    cpi_index               REAL,
    cpi_base_index          REAL,
    revenue_real            REAL,
    net_income_real         REAL,
    equity_real             REAL,
    data_quality            TEXT NOT NULL,
    tms29_note              TEXT NOT NULL,
    computed_at             TEXT NOT NULL,
    PRIMARY KEY (ticker, fiscal_year)
);

CREATE INDEX IF NOT EXISTS idx_analysis_year ON analysis_annual (fiscal_year);

-- Faz 4: Buffett–Graham. Quality score and MOS are stored separately.
-- No AL/BEKLE/SAT/İZLE/REDDET. Not a recommendation engine.
CREATE TABLE IF NOT EXISTS valuation_latest (
    ticker                  TEXT PRIMARY KEY,
    family                  TEXT NOT NULL,
    fiscal_year             INTEGER NOT NULL,
    price_date              TEXT,
    price_adj               REAL,
    shares                  REAL,
    shares_source           TEXT,
    market_cap              REAL,
    eps                     REAL,
    bvps                    REAL,
    pe                      REAL,
    pb                      REAL,
    graham_number           REAL,
    mos_graham              REAL,
    value_15pe              REAL,
    mos_15pe                REAL,
    earnings_yield          REAL,
    quality_score           REAL,
    quality_passed          INTEGER,
    quality_applicable      INTEGER,
    quality_tests_json      TEXT NOT NULL,
    valuation_flags_json    TEXT NOT NULL,
    notes                   TEXT NOT NULL,
    computed_at             TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_valuation_quality ON valuation_latest (quality_score);
CREATE INDEX IF NOT EXISTS idx_valuation_mos ON valuation_latest (mos_graham);

-- Faz 5: per-ticker decision. Not an order. Quality and MOS stay separate inputs.
CREATE TABLE IF NOT EXISTS decision_latest (
    ticker           TEXT PRIMARY KEY,
    family           TEXT,
    action           TEXT NOT NULL
                     CHECK (action IN ('AL','BEKLE','SAT','İZLE','REDDET')),
    if_held          TEXT NOT NULL,
    if_not_held      TEXT NOT NULL,
    rule_id          TEXT NOT NULL,
    quality_score    REAL,
    mos_graham       REAL,
    earnings_yield   REAL,
    pe               REAL,
    reason_tr        TEXT NOT NULL,
    flags_json       TEXT NOT NULL,
    computed_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_decision_action ON decision_latest (action);

-- Faz 6: proposed paper portfolio. Not holdings at a broker. No orders.
CREATE TABLE IF NOT EXISTS portfolio_meta (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    style           TEXT NOT NULL,
    capital_try     REAL NOT NULL,
    max_names       INTEGER NOT NULL,
    max_weight      REAL NOT NULL,
    family_cap      REAL NOT NULL,
    min_cash        REAL NOT NULL,
    n_holdings      INTEGER NOT NULL,
    cash_weight     REAL NOT NULL,
    cash_try        REAL NOT NULL,
    notes           TEXT NOT NULL,
    computed_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portfolio_position (
    ticker          TEXT PRIMARY KEY,
    family          TEXT,
    action          TEXT NOT NULL,
    quality_score   REAL,
    mos_graham      REAL,
    weight          REAL NOT NULL,
    amount_try      REAL NOT NULL,
    price_adj       REAL,
    shares_est      REAL,
    reason_tr       TEXT NOT NULL,
    computed_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portfolio_skipped (
    ticker          TEXT PRIMARY KEY,
    family          TEXT,
    action          TEXT,
    quality_score   REAL,
    mos_graham      REAL,
    skip_reason     TEXT NOT NULL,
    computed_at     TEXT NOT NULL
);

-- Faz 7: monthly snapshots. Compare runs; no orders.
CREATE TABLE IF NOT EXISTS followup_run (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    as_of           TEXT NOT NULL,
    kind            TEXT NOT NULL,  -- baseline | monthly
    xu100_n         INTEGER,
    al_n            INTEGER,
    portfolio_n     INTEGER,
    cash_weight     REAL,
    prev_run_id     INTEGER,
    note            TEXT,
    computed_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS followup_xu100 (
    run_id          INTEGER NOT NULL,
    ticker          TEXT NOT NULL,
    PRIMARY KEY (run_id, ticker)
);

CREATE TABLE IF NOT EXISTS followup_decision (
    run_id          INTEGER NOT NULL,
    ticker          TEXT NOT NULL,
    action          TEXT NOT NULL,
    quality_score   REAL,
    mos_graham      REAL,
    fiscal_year     INTEGER,
    PRIMARY KEY (run_id, ticker)
);

CREATE TABLE IF NOT EXISTS followup_position (
    run_id          INTEGER NOT NULL,
    ticker          TEXT NOT NULL,
    weight          REAL,
    price_adj       REAL,
    shares_est      REAL,
    amount_try      REAL,
    action          TEXT,
    PRIMARY KEY (run_id, ticker)
);
