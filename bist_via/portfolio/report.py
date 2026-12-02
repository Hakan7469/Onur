"""Turkish markdown + print-ready HTML for the proposed sleeve."""

from __future__ import annotations

from html import escape
from pathlib import Path


def _pct(v) -> str:
    if v is None:
        return "—"
    return f"{v:.1%}"


def _try(v) -> str:
    if v is None:
        return "—"
    return f"{v:,.0f}".replace(",", ".")


def write_reports(conn, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = conn.execute("SELECT * FROM portfolio_meta WHERE id = 1").fetchone()
    meta_d = dict(meta) if meta else {}
    positions = [dict(r) for r in conn.execute(
        "SELECT * FROM portfolio_position ORDER BY weight DESC, ticker"
    )]
    skipped = [dict(r) for r in conn.execute(
        "SELECT * FROM portfolio_skipped ORDER BY skip_reason, ticker"
    )]
    md_path = out_dir / "portfoy.md"
    html_path = out_dir / "portfoy.html"
    md_path.write_text(_markdown(meta_d, positions, skipped), encoding="utf-8")
    html_path.write_text(_html(meta_d, positions, skipped), encoding="utf-8")
    from reporting.workbook import write_desktop_reports

    desktop = write_desktop_reports(conn, out_dir)
    return {
        "markdown": str(md_path),
        "html_print_to_pdf": str(html_path),
        "xlsx": desktop["xlsx"],
        "desktop_html": desktop["html"],
    }


def _markdown(meta: dict, positions: list, skipped: list) -> str:
    lines = [
        "# BIST-VIA önerilen portföy (kâğıt)",
        "",
        "Kişisel, bu PC. **Emir yok.** D2 dengeli. D1/D3/D4 varsayılan (kilit değil).",
        "Sadece Faz 5 AL adayları. 29 AL ≠ bu liste.",
        "",
        f"- Örnek sermaye (D1): {_try(meta.get('capital_try'))} TL",
        f"- Hisse sayısı: {meta.get('n_holdings')} / azami {meta.get('max_names')}",
        f"- Nakit: {_pct(meta.get('cash_weight'))} ({_try(meta.get('cash_try'))} TL)",
        f"- Aile tavanı: {_pct(meta.get('family_cap'))}; tek hisse tavanı {_pct(meta.get('max_weight'))}",
        "",
        "## Pozisyonlar",
        "",
        "| Ticker | Aile | Ağırlık | Tutar TL | Fiyat | Tahmini pay | Kalite | MOS |",
        "|--------|------|---------|----------|-------|-------------|--------|-----|",
    ]
    for r in positions:
        mos = "—" if r.get("mos_graham") is None else f"{r['mos_graham']:.0%}"
        q = "—" if r.get("quality_score") is None else f"{r['quality_score']:.0f}"
        lines.append(
            f"| {r['ticker']} | {r.get('family') or ''} | {_pct(r['weight'])} | "
            f"{_try(r['amount_try'])} | {r.get('price_adj') or '—'} | "
            f"{r.get('shares_est') or 0:.0f} | {q} | {mos} |"
        )
    lines += [
        "",
        f"| NAKİT | | {_pct(meta.get('cash_weight'))} | {_try(meta.get('cash_try'))} | | | | |",
        "",
        "## AL olup alınmayanlar",
        "",
        "| Ticker | Aile | Kalite | MOS | Neden |",
        "|--------|------|--------|-----|-------|",
    ]
    for r in skipped:
        mos = "—" if r.get("mos_graham") is None else f"{r['mos_graham']:.0%}"
        q = "—" if r.get("quality_score") is None else f"{r['quality_score']:.0f}"
        lines.append(
            f"| {r['ticker']} | {r.get('family') or ''} | {q} | {mos} | {r['skip_reason']} |"
        )
    lines += [
        "",
        "## Uyarı",
        "",
        meta.get("notes") or "",
        "",
        "Windows: `BIST-VIA-Rapor.xlsx` çift tıkla. PDF için `portfoy.html` yazdırılır.",
        "",
    ]
    return "\n".join(lines) + "\n"


def _html(meta: dict, positions: list, skipped: list) -> str:
    rows = []
    for r in positions:
        mos = "—" if r.get("mos_graham") is None else f"{r['mos_graham']:.0%}"
        q = "—" if r.get("quality_score") is None else f"{r['quality_score']:.0f}"
        shares = f"{(r.get('shares_est') or 0):.0f}"
        rows.append(
            "<tr>"
            f"<td>{escape(r['ticker'])}</td>"
            f"<td>{escape(str(r.get('family') or ''))}</td>"
            f"<td>{escape(_pct(r['weight']))}</td>"
            f"<td>{escape(_try(r['amount_try']))}</td>"
            f"<td>{escape(str(r.get('price_adj') or '—'))}</td>"
            f"<td>{escape(shares)}</td>"
            f"<td>{escape(q)}</td>"
            f"<td>{escape(mos)}</td>"
            "</tr>"
        )
    skip_rows = []
    for r in skipped:
        mos = "—" if r.get("mos_graham") is None else f"{r['mos_graham']:.0%}"
        q = "—" if r.get("quality_score") is None else f"{r['quality_score']:.0f}"
        skip_rows.append(
            "<tr>"
            f"<td>{escape(r['ticker'])}</td>"
            f"<td>{escape(str(r.get('family') or ''))}</td>"
            f"<td>{escape(q)}</td>"
            f"<td>{escape(mos)}</td>"
            f"<td>{escape(r['skip_reason'])}</td>"
            "</tr>"
        )
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"/>
<title>BIST-VIA önerilen portföy</title>
<style>
body {{ font-family: sans-serif; font-size: 12px; margin: 24px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ccc; padding: 4px 6px; text-align: left; }}
th {{ background: #eee; }}
@media print {{ a {{ color: black; }} }}
</style></head>
<body>
<p style="background:#FFF3CD;padding:8px;">GitHub kod gösterir. Download ile indirip çift tıkla,
veya <code>BIST-VIA-Rapor.xlsx</code> aç.</p>
<h1>BIST-VIA önerilen portföy (kâğıt)</h1>
<p>Emir yok. D2 dengeli. Örnek sermaye {_try(meta.get("capital_try"))} TL.
Nakit {_pct(meta.get("cash_weight"))}. Yazdır → PDF.</p>
<table><thead><tr>
<th>Ticker</th><th>Aile</th><th>Ağırlık</th><th>Tutar</th><th>Fiyat</th><th>Pay</th><th>Kalite</th><th>MOS</th>
</tr></thead><tbody>
{"".join(rows)}
</tbody></table>
<h2>AL olup alınmayanlar</h2>
<table><thead><tr><th>Ticker</th><th>Aile</th><th>Kalite</th><th>MOS</th><th>Neden</th></tr></thead>
<tbody>{"".join(skip_rows)}</tbody></table>
<p>{escape(meta.get("notes") or "")}</p>
</body></html>
"""
