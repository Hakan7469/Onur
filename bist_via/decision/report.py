"""Turkish CLI markdown + print-ready HTML. Not an order ticket."""

from __future__ import annotations

from html import escape
from pathlib import Path

ORDER = ("AL", "BEKLE", "SAT", "İZLE", "REDDET")


def _pct(v) -> str:
    if v is None:
        return "—"
    return f"{v:.0%}"


def _num(v, nd=1) -> str:
    if v is None:
        return "—"
    return f"{v:.{nd}f}"


def write_reports(conn, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT d.*, v.price_adj, v.price_date, v.fiscal_year
            FROM decision_latest d
            LEFT JOIN valuation_latest v ON v.ticker = d.ticker
            ORDER BY CASE d.action
                WHEN 'AL' THEN 1 WHEN 'BEKLE' THEN 2 WHEN 'SAT' THEN 3
                WHEN 'İZLE' THEN 4 ELSE 5 END, d.ticker
            """
        )
    ]
    counts = {k: sum(1 for r in rows if r["action"] == k) for k in ORDER}
    md = _markdown(rows, counts)
    html = _html(rows, counts)
    md_path = out_dir / "karar.md"
    html_path = out_dir / "karar.html"
    md_path.write_text(md, encoding="utf-8")
    html_path.write_text(html, encoding="utf-8")
    from reporting.workbook import write_desktop_reports

    desktop = write_desktop_reports(conn, out_dir)
    return {
        "markdown": str(md_path),
        "html_print_to_pdf": str(html_path),
        "xlsx": desktop["xlsx"],
        "desktop_html": desktop["html"],
    }


def _markdown(rows: list[dict], counts: dict) -> str:
    lines = [
        "# BIST-VIA karar özeti",
        "",
        "Kişisel, bu PC. **Emir yok.** Nihai karar kullanıcıda. Kalite ile MOS ayrı eşik.",
        "A2: SAT = alım yapılmasın; elde varsa sat.",
        "",
        "## Dağılım",
        "",
        "| Durum | Adet |",
        "|-------|------|",
    ]
    for k in ORDER:
        lines.append(f"| {k} | {counts.get(k, 0)} |")
    lines += [
        "",
        "## Liste",
        "",
        "| Ticker | Durum | Kural | Kalite | MOS | PE | Elde varsa | Elde yoksa | Gerekçe |",
        "|--------|-------|-------|--------|-----|----|------------|------------|---------|",
    ]
    for r in rows:
        reason = (r.get("reason_tr") or "").replace("|", "/")
        lines.append(
            f"| {r['ticker']} | {r['action']} | {r['rule_id']} | {_num(r.get('quality_score'))} | "
            f"{_pct(r.get('mos_graham'))} | {_num(r.get('pe'))} | {r['if_held']} | {r['if_not_held']} | {reason} |"
        )
    lines += [
        "",
        "## Uyarı",
        "",
        "Bu tablo AL/SAT emri değildir. Windows: `BIST-VIA-Rapor.xlsx` çift tıkla.",
        "",
    ]
    return "\n".join(lines) + "\n"


def _html(rows: list[dict], counts: dict) -> str:
    dist = "".join(f"<li><strong>{escape(k)}</strong>: {counts.get(k, 0)}</li>" for k in ORDER)
    body = []
    for r in rows:
        body.append(
            "<tr>"
            f"<td>{escape(r['ticker'])}</td>"
            f"<td>{escape(r['action'])}</td>"
            f"<td>{escape(r['rule_id'])}</td>"
            f"<td>{escape(_num(r.get('quality_score')))}</td>"
            f"<td>{escape(_pct(r.get('mos_graham')))}</td>"
            f"<td>{escape(_num(r.get('pe')))}</td>"
            f"<td>{escape(r['reason_tr'])}</td>"
            "</tr>"
        )
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8"/>
<title>BIST-VIA karar özeti</title>
<style>
body {{ font-family: sans-serif; font-size: 12px; margin: 24px; }}
h1 {{ font-size: 18px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ccc; padding: 4px 6px; text-align: left; }}
th {{ background: #eee; }}
.note {{ color: #444; margin-top: 1.5em; }}
@media print {{ a {{ color: black; text-decoration: none; }} }}
</style>
</head>
<body>
<p style="background:#FFF3CD;padding:8px;">GitHub kod gösterir. Download ile indirip çift tıkla,
veya <code>BIST-VIA-Rapor.xlsx</code> aç.</p>
<h1>BIST-VIA karar özeti</h1>
<p>Kişisel, bu PC. Emir yok. Nihai karar kullanıcıda. Kalite ile MOS ayrı eşik.
SAT = alım yapılmasın; elde varsa sat (A2). Yazdır → PDF.</p>
<ul>{dist}</ul>
<table>
<thead><tr><th>Ticker</th><th>Durum</th><th>Kural</th><th>Kalite</th><th>MOS</th><th>PE</th><th>Gerekçe</th></tr></thead>
<tbody>
{"".join(body)}
</tbody>
</table>
<p class="note">Otomatik emir yok. LLM hesap motoru değil. CPI ≠ TMS 29.</p>
</body>
</html>
"""
