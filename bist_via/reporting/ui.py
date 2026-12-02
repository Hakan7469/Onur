"""Local PC UI: one HTML file, double-click, no server. Not an order ticket."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from reporting.workbook import FAMILY_TR, ORDER

UI_NAME = "BIST-VIA.html"
TEMPLATE = Path(__file__).with_name("arayuz.template.html")


def write_ui(data: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = _payload(data)
    blob = json.dumps(payload, ensure_ascii=False, default=str)
    blob = blob.replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__BIST_VIA_DATA__", blob)
    path = out_dir / UI_NAME
    path.write_text(html, encoding="utf-8")
    return path


def _fam(v: str | None) -> str:
    return FAMILY_TR.get(v or "", v or "")


def _payload(data: dict[str, Any]) -> dict[str, Any]:
    def drow(r: dict) -> dict:
        return {
            "ticker": r["ticker"],
            "name": (r.get("company_name") or "").strip(),
            "action": r["action"],
            "family": _fam(r.get("family")),
            "rule": r.get("rule_id") or "",
            "quality": r.get("quality_score"),
            "mos": r.get("mos_graham"),
            "pe": r.get("pe"),
            "ey": r.get("earnings_yield"),
            "price": r.get("price_adj"),
            "year": r.get("fiscal_year"),
            "held": r.get("if_held") or "",
            "not_held": r.get("if_not_held") or "",
            "reason": r.get("reason_tr") or "",
        }

    def prow(r: dict) -> dict:
        return {
            "ticker": r["ticker"],
            "name": (r.get("company_name") or "").strip(),
            "family": _fam(r.get("family")),
            "weight": r.get("weight"),
            "amount": r.get("amount_try"),
            "price": r.get("price_adj"),
            "shares": r.get("shares_est"),
            "quality": r.get("quality_score"),
            "mos": r.get("mos_graham"),
            "action": r.get("action") or "AL",
        }

    def srow(r: dict) -> dict:
        return {
            "ticker": r["ticker"],
            "family": _fam(r.get("family")),
            "quality": r.get("quality_score"),
            "mos": r.get("mos_graham"),
            "why": r.get("skip_reason") or "",
        }

    fu = data.get("followup") or {}
    snap = fu.get("snapshot") or {}
    diff = fu.get("diff") or {}
    return {
        "written_at": data.get("written_at"),
        "counts": {k: int(data.get("counts", {}).get(k, 0) or 0) for k in ORDER},
        "meta": {
            "capital": (data.get("meta") or {}).get("capital_try"),
            "n": (data.get("meta") or {}).get("n_holdings"),
            "max_n": (data.get("meta") or {}).get("max_names"),
            "cash_w": (data.get("meta") or {}).get("cash_weight"),
            "cash": (data.get("meta") or {}).get("cash_try"),
            "style": (data.get("meta") or {}).get("style"),
        },
        "positions": [prow(r) for r in data.get("positions") or []],
        "skipped": [srow(r) for r in data.get("skipped") or []],
        "decisions": [drow(r) for r in data.get("decisions") or []],
        "followup": {
            "kind": snap.get("kind"),
            "id": snap.get("id"),
            "prev": snap.get("prev_run_id"),
            "xu100": snap.get("xu100_n"),
            "portfolio_n": snap.get("portfolio_n"),
            "note": diff.get("note") or "",
            "alerts": fu.get("alerts") or [],
            "joined": diff.get("xu100_joined") or [],
            "left": diff.get("xu100_left") or [],
            "changes": diff.get("action_changes") or [],
            "added": diff.get("portfolio_added") or [],
            "removed": diff.get("portfolio_removed") or [],
        },
    }
