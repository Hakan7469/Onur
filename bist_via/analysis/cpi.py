"""CPI for real-vs-nominal growth. Not a full TMS 29 restatement of the statements."""

from __future__ import annotations

from db.store import insert_macro, log_run, now_iso
from ingestion.common import sleep

BASE_YEAR = 2025  # December CPI used as presentation base
YEARS = range(2016, 2027)


def load_december_cpi(conn) -> dict[int, float]:
    rows = conn.execute(
        """
        SELECT date, value FROM macro_series
        WHERE series_code = 'CPI_DEC' AND source LIKE 'borsapy.Inflation%'
        """
    ).fetchall()
    out = {}
    for date_s, val in rows:
        try:
            y = int(str(date_s)[:4])
            out[y] = float(val)
        except (TypeError, ValueError):
            continue
    return out


def ingest_cpi(conn) -> dict:
    """December CPI index via TCMB calculator wrapped by borsapy. Personal use."""
    started = now_iso()
    from borsapy.inflation import Inflation

    inf = Inflation()
    fetched = now_iso()
    rows = []
    errors = []
    end = f"{BASE_YEAR}-12"
    for year in YEARS:
        sleep(0.35)
        try:
            if year > BASE_YEAR:
                # December of a future year is not published yet; use latest month.
                res = inf.calculate(100.0, end, f"{year}-10")
                cpi = res.get("end_cpi")
                date_s = f"{year}-10-01"
            elif year == BASE_YEAR:
                res = inf.calculate(100.0, f"{year - 1}-12", end)
                cpi = res.get("end_cpi")
                date_s = f"{year}-12-01"
            else:
                res = inf.calculate(100.0, f"{year}-12", end)
                cpi = res.get("start_cpi")
                date_s = f"{year}-12-01"
            if cpi is None:
                errors.append({"year": year, "error": "no cpi"})
                continue
            name = (
                "TÜFE son ay endeksi (Aralık henüz yok; borsapy/TCMB hesaplayıcı)"
                if year > BASE_YEAR
                else "TÜFE Aralık endeksi (borsapy/TCMB hesaplayıcı)"
            )
            rows.append(
                {
                    "series_code": "CPI_DEC",
                    "series_name": name,
                    "date": date_s,
                    "value": float(cpi),
                    "unit": "index",
                    "frequency": "annual",
                    "source": "borsapy.Inflation.calculate TCMB",
                    "fetched_at": fetched,
                }
            )
        except Exception as exc:
            errors.append({"year": year, "error": str(exc)[:200]})
    conn.execute("DELETE FROM macro_series WHERE series_code = 'CPI_DEC'")
    n = insert_macro(conn, rows)
    conn.commit()
    # also store base
    base_rows = [r for r in rows if r["date"].startswith(str(BASE_YEAR))]
    status = "ok" if n else "fail"
    log_run(
        conn,
        "tcmb.cpi.december",
        status,
        started,
        note=(
            f"n={n} base_year={BASE_YEAR} errors={errors!r}. "
            "CPI deflation ≠ TMS 29. Personal this-PC. Cite TCMB."
        ),
    )
    conn.commit()
    return {"status": status, "rows": n, "errors": errors, "base": base_rows}


def real_amount(nominal: float | None, cpi_year: float | None, cpi_base: float | None) -> float | None:
    if nominal is None or not cpi_year or not cpi_base:
        return None
    return nominal * (cpi_base / cpi_year)


def real_yoy(nom_t, nom_p, cpi_t, cpi_p) -> float | None:
    if None in (nom_t, nom_p, cpi_t, cpi_p) or nom_p == 0 or cpi_t == 0:
        return None
    return (nom_t / nom_p) * (cpi_p / cpi_t) - 1.0
