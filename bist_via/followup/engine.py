"""Snapshot current research state and diff versus the previous run."""

from __future__ import annotations

from datetime import date
from typing import Any

from db.store import log_run, now_iso, xu100_tickers


def _prev_run_id(conn) -> int | None:
    row = conn.execute("SELECT MAX(id) FROM followup_run").fetchone()
    return int(row[0]) if row and row[0] is not None else None


def take_snapshot(conn, kind: str | None = None) -> dict[str, Any]:
    started = now_iso()
    prev = _prev_run_id(conn)
    kind = kind or ("baseline" if prev is None else "monthly")
    xu = xu100_tickers(conn)
    al_n = conn.execute(
        "SELECT COUNT(*) FROM decision_latest WHERE action = 'AL'"
    ).fetchone()[0]
    port = list(conn.execute("SELECT ticker, weight, price_adj, shares_est, amount_try FROM portfolio_position"))
    cash = conn.execute("SELECT cash_weight FROM portfolio_meta WHERE id = 1").fetchone()
    cash_w = float(cash[0]) if cash else None
    cur = conn.execute(
        """
        INSERT INTO followup_run (
            as_of, kind, xu100_n, al_n, portfolio_n, cash_weight, prev_run_id, note, computed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            date.today().isoformat(),
            kind,
            len(xu),
            int(al_n),
            len(port),
            cash_w,
            prev,
            "E1 monthly snapshot. Personal this-PC. No orders.",
            now_iso(),
        ),
    )
    run_id = int(cur.lastrowid)
    conn.executemany(
        "INSERT INTO followup_xu100 (run_id, ticker) VALUES (?, ?)",
        [(run_id, t) for t in xu],
    )
    for row in conn.execute(
        """
        SELECT d.ticker, d.action, d.quality_score, d.mos_graham, v.fiscal_year
        FROM decision_latest d
        LEFT JOIN valuation_latest v ON v.ticker = d.ticker
        """
    ):
        conn.execute(
            """
            INSERT INTO followup_decision (
                run_id, ticker, action, quality_score, mos_graham, fiscal_year
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, row[0], row[1], row[2], row[3], row[4]),
        )
    for ticker, weight, price, shares, amount in port:
        action = conn.execute(
            "SELECT action FROM decision_latest WHERE ticker = ?", (ticker,)
        ).fetchone()
        conn.execute(
            """
            INSERT INTO followup_position (
                run_id, ticker, weight, price_adj, shares_est, amount_try, action
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (run_id, ticker, weight, price, shares, amount, action[0] if action else None),
        )
    conn.commit()
    log_run(conn, "followup.snapshot", "ok", started, note=f"run_id={run_id} kind={kind} prev={prev}")
    conn.commit()
    return {"run_id": run_id, "kind": kind, "prev_run_id": prev, "xu100_n": len(xu), "portfolio_n": len(port)}


def current_alerts(conn) -> list[dict[str, str]]:
    """Alerts that do not need a prior month: holdings vs live decision/index."""
    xu = set(xu100_tickers(conn))
    alerts = []
    for row in conn.execute("SELECT ticker FROM portfolio_position"):
        t = row[0]
        if t not in xu:
            alerts.append(
                {
                    "ticker": t,
                    "code": "B1_left_xu100",
                    "text": f"{t} kâğıt portföyde ama güncel XU100'de yok (B1: çıkan düşer).",
                }
            )
        act = conn.execute(
            "SELECT action FROM decision_latest WHERE ticker = ?", (t,)
        ).fetchone()
        if act and act[0] in {"SAT", "REDDET"}:
            alerts.append(
                {
                    "ticker": t,
                    "code": "A2_sell_if_held",
                    "text": f"{t} artık {act[0]}. Alım yapılmasın; elde varsa sat (A2). Emir yok.",
                }
            )
        elif act and act[0] != "AL":
            alerts.append(
                {
                    "ticker": t,
                    "code": "holding_not_al",
                    "text": f"{t} portföyde ama karar {act[0]} (AL değil). Eklemeyin.",
                }
            )
    return alerts


def diff_runs(conn, new_id: int, old_id: int | None) -> dict[str, Any]:
    if old_id is None:
        return {
            "has_previous": False,
            "note": "İlk izleme (baseline). Gelecek ay giren/çıkan ve karar farkı üretilecek.",
            "xu100_joined": [],
            "xu100_left": [],
            "action_changes": [],
            "portfolio_added": [],
            "portfolio_removed": [],
            "fiscal_year_changes": [],
        }

    def tickers(table: str, run_id: int) -> set[str]:
        return {r[0] for r in conn.execute(f"SELECT ticker FROM {table} WHERE run_id = ?", (run_id,))}

    new_x, old_x = tickers("followup_xu100", new_id), tickers("followup_xu100", old_id)
    new_p, old_p = tickers("followup_position", new_id), tickers("followup_position", old_id)

    def actions(run_id: int) -> dict[str, str]:
        return {
            r[0]: r[1]
            for r in conn.execute(
                "SELECT ticker, action FROM followup_decision WHERE run_id = ?", (run_id,)
            )
        }

    a_new, a_old = actions(new_id), actions(old_id)
    changes = []
    for t, act in a_new.items():
        if t in a_old and a_old[t] != act:
            changes.append({"ticker": t, "from": a_old[t], "to": act})

    fy = []
    old_fy = {
        r[0]: r[1]
        for r in conn.execute(
            "SELECT ticker, fiscal_year FROM followup_decision WHERE run_id = ?", (old_id,)
        )
    }
    for t, year in conn.execute(
        "SELECT ticker, fiscal_year FROM followup_decision WHERE run_id = ?", (new_id,)
    ):
        if t in old_fy and old_fy[t] is not None and year is not None and year != old_fy[t]:
            fy.append({"ticker": t, "from": old_fy[t], "to": year})

    return {
        "has_previous": True,
        "prev_run_id": old_id,
        "run_id": new_id,
        "note": "Önceki izleme ile fark. Uydurma hareket yok.",
        "xu100_joined": sorted(new_x - old_x),
        "xu100_left": sorted(old_x - new_x),
        "action_changes": changes,
        "portfolio_added": sorted(new_p - old_p),
        "portfolio_removed": sorted(old_p - new_p),
        "fiscal_year_changes": fy,
    }


def run_followup(conn) -> dict[str, Any]:
    snap = take_snapshot(conn)
    diff = diff_runs(conn, snap["run_id"], snap["prev_run_id"])
    alerts = current_alerts(conn)
    return {"snapshot": snap, "diff": diff, "alerts": alerts}
