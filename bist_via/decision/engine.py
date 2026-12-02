"""Map quality + MOS + data flags to AL/BEKLE/SAT/İZLE/REDDET.

Quality and MOS are never averaged into one score. First matching rule wins.
A2: SAT = alım yapılmasın; elde varsa sat. Nihai karar kullanıcıda. Emir yok.
"""

from __future__ import annotations

import json
from typing import Any

from db.store import log_run, now_iso, replace_decisions, xu100_tickers

# Documented defaults. Family gates differ (B2). Not a calibrated BIST optimizer.
Q_AL = 70.0
Q_REDDET = 40.0
MOS_AL_INDUSTRIAL = 0.25
MOS_SAT = -0.20
MOS_TRAP = 0.30  # wide MOS with low quality → İZLE, not AL
EY_AL_FINANCIAL = 0.12
PE_AL_FINANCIAL_MAX = 10.0

HELD = {
    "AL": "Elde varsa tut; ek alım kullanıcı onayıyla.",
    "BEKLE": "Elde varsa tut; fiyat veya kalite değişene kadar ekleme.",
    "SAT": "Elde varsa sat (A2). Emir yok — kullanıcı uygular.",
    "İZLE": "Elde varsa pozisyonu büyütme; izle.",
    "REDDET": "Elde varsa çık; kalite/veri yatırım tezi taşımaz.",
}
NOT_HELD = {
    "AL": "Elde yoksa alım adayı (kullanıcı onayı). Otomatik emir yok.",
    "BEKLE": "Elde yoksa alma; beklenen fiyat/kalite yok.",
    "SAT": "Elde yoksa alma (A2: alım yapılmasın).",
    "İZLE": "Elde yoksa alma; kanıt yetmez, fırsat diye sunulmaz.",
    "REDDET": "Elde yoksa alma.",
}


def _tests(blob: str | None) -> dict[str, dict]:
    out = {}
    if not blob:
        return out
    try:
        for t in json.loads(blob):
            out[t["id"]] = t
    except (json.JSONDecodeError, TypeError, KeyError):
        return {}
    return out


def _flags(blob: str | None) -> list[str]:
    if not blob:
        return []
    try:
        v = json.loads(blob)
        return v if isinstance(v, list) else []
    except json.JSONDecodeError:
        return []


def decide_row(row: dict[str, Any], dq: list[str]) -> dict[str, Any]:
    q = row.get("quality_score")
    mos = row.get("mos_graham")
    ey = row.get("earnings_yield")
    pe = row.get("pe")
    family = row.get("family") or "industrial"
    tests = _tests(row.get("quality_tests_json"))
    vflags = _flags(row.get("valuation_flags_json"))
    extra: list[str] = list(vflags)
    extra.extend(dq)

    def pack(action: str, rule_id: str, reason: str) -> dict[str, Any]:
        extra.append("not_an_order")
        extra.append("user_has_final_say")
        extra.append("quality_mos_not_blended")
        return {
            "ticker": row["ticker"],
            "family": family,
            "action": action,
            "if_held": HELD[action],
            "if_not_held": NOT_HELD[action],
            "rule_id": rule_id,
            "quality_score": q,
            "mos_graham": mos,
            "earnings_yield": ey,
            "pe": pe,
            "reason_tr": reason,
            "flags_json": json.dumps(sorted(set(extra)), ensure_ascii=False),
            "computed_at": now_iso(),
        }

    years_fail = tests.get("years_ge_5", {}).get("passed") is False
    eq_fail = tests.get("equity_positive_last_n", {}).get("passed") is False
    neg_eq = "negative_or_zero_equity" in dq

    if neg_eq or eq_fail:
        return pack(
            "REDDET",
            "R1_negative_equity",
            "Özkaynak ≤0 veya son yıllarda pozitif değil. Yatırım tezi yok.",
        )
    if years_fail:
        return pack(
            "İZLE",
            "I1_short_history",
            "5 yıldan kısa tarih. Eksik seri fırsat diye sunulmaz.",
        )
    if q is None:
        return pack("İZLE", "I2_quality_missing", "Kalite skoru yok; kanıt yetmez.")

    if q < Q_REDDET:
        if mos is not None and mos >= MOS_TRAP:
            return pack(
                "İZLE",
                "I3_low_quality_wide_mos",
                f"Kalite {q:.0f} < {Q_REDDET:.0f} ama Graham MOS geniş. Değer tuzağı adayı; AL değil.",
            )
        return pack(
            "REDDET",
            "R2_low_quality",
            f"Kalite {q:.0f} < {Q_REDDET:.0f}. Düşük kalite MOS ile telafi edilmez.",
        )

    if mos is None:
        return pack(
            "İZLE",
            "I4_mos_missing",
            "EPS/Graham MOS yok. Fiyatsız kalite AL üretmez.",
        )

    if mos <= MOS_SAT:
        return pack(
            "SAT",
            "S1_price_above_value",
            f"MOS {mos:.0%} ≤ {MOS_SAT:.0%}. Alım yapılmasın; elde varsa sat (A2).",
        )

    if q >= Q_AL:
        if family == "industrial" and mos >= MOS_AL_INDUSTRIAL:
            return pack(
                "AL",
                "A1_industrial_quality_and_mos",
                f"Sanayi: kalite {q:.0f}≥{Q_AL:.0f} ve Graham MOS {mos:.0%}≥{MOS_AL_INDUSTRIAL:.0%}. "
                "İki eşik ayrı geçti; birleşik skor yok.",
            )
        if family in {"bank", "insurance"}:
            pe_ok = pe is not None and 0 < pe <= PE_AL_FINANCIAL_MAX
            ey_ok = ey is not None and ey >= EY_AL_FINANCIAL
            if pe_ok and ey_ok:
                extra.append("al_financial_uses_earnings_yield_not_graham")
                return pack(
                    "AL",
                    "A2_financial_quality_and_yield",
                    f"{family}: kalite {q:.0f}≥{Q_AL:.0f}, kazanç verimi {ey:.0%}≥{EY_AL_FINANCIAL:.0%}, "
                    f"PE {pe:.1f}≤{PE_AL_FINANCIAL_MAX:.0f}. Graham sayısı AL tetiklemez.",
                )

    return pack(
        "BEKLE",
        "B1_wait",
        f"Kalite {q:.0f}, MOS {mos:.0%}. AL eşikleri birlikte yok; SAT kadar pahalı değil. Bekle.",
    )


def run_decisions(conn, tickers: list[str] | None = None) -> dict:
    started = now_iso()
    names = tickers or xu100_tickers(conn)
    rows = []
    empty = []
    for t in names:
        val = conn.execute(
            "SELECT * FROM valuation_latest WHERE ticker = ?", (t,)
        ).fetchone()
        if val is None:
            empty.append(t)
            continue
        drow = dict(val)
        latest_y = conn.execute(
            "SELECT MAX(fiscal_year) FROM analysis_annual WHERE ticker = ?", (t,)
        ).fetchone()[0]
        dq = []
        if latest_y is not None:
            blob = conn.execute(
                "SELECT data_quality FROM analysis_annual WHERE ticker = ? AND fiscal_year = ?",
                (t, latest_y),
            ).fetchone()
            if blob:
                try:
                    dq = json.loads(blob[0])
                except json.JSONDecodeError:
                    dq = []
        rows.append(decide_row(drow, dq))
    n = replace_decisions(conn, rows)
    conn.commit()
    log_run(
        conn,
        "decision.latest",
        "ok" if n else "fail",
        started,
        note=f"rows={n} empty={empty}. no orders. A1 five states. A2 SAT if-held.",
    )
    conn.commit()
    counts = {k: 0 for k in ("AL", "BEKLE", "SAT", "İZLE", "REDDET")}
    for r in rows:
        counts[r["action"]] = counts.get(r["action"], 0) + 1
    return {"status": "ok" if n else "fail", "decision_rows": n, "empty": empty, "counts": counts}
