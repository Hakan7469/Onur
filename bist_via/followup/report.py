"""Turkish markdown + print-ready HTML for monthly follow-up."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any


def write_reports(conn, payload: dict[str, Any], out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "izleme.md"
    html_path = out_dir / "izleme.html"
    md_path.write_text(_markdown(payload), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    from reporting.workbook import write_desktop_reports

    desktop = write_desktop_reports(conn, out_dir)
    return {
        "markdown": str(md_path),
        "html_print_to_pdf": str(html_path),
        "xlsx": desktop["xlsx"],
        "desktop_html": desktop["html"],
    }


def _li(items: list) -> str:
    if not items:
        return "_yok_"
    if items and isinstance(items[0], dict):
        return ", ".join(
            f"{i.get('ticker')} {i.get('from')}→{i.get('to')}" for i in items
        )
    return ", ".join(str(x) for x in items)


def _markdown(p: dict[str, Any]) -> str:
    s, d = p["snapshot"], p["diff"]
    alerts = p.get("alerts") or []
    lines = [
        "# BIST-VIA aylık izleme",
        "",
        "Kişisel, bu PC. **Emir yok.** E1: ayda bir fiyat/KAP + yeni tablo yenileme.",
        "B1: XU100’den çıkan kâğıt evren dışına düşer.",
        "",
        f"- Çalıştırma: `{s['kind']}` id={s['run_id']} (önceki: {s['prev_run_id']})",
        f"- XU100: {s['xu100_n']} · kâğıt portföy: {s['portfolio_n']}",
        "",
        "## Bugünkü uyarılar (geçmiş gerekmez)",
        "",
    ]
    if not alerts:
        lines.append("Portföy adları hâlâ AL ve XU100 içinde.")
    else:
        for a in alerts:
            lines.append(f"- **{a['ticker']}** `{a['code']}`: {a['text']}")
    lines += [
        "",
        "## Önceki izlemeye göre",
        "",
        d.get("note") or "",
        "",
        f"- XU100 giren: {_li(d.get('xu100_joined') or [])}",
        f"- XU100 çıkan: {_li(d.get('xu100_left') or [])}",
        f"- Karar değişimi: {_li(d.get('action_changes') or [])}",
        f"- Portföye eklenen: {_li(d.get('portfolio_added') or [])}",
        f"- Portföyden çıkan: {_li(d.get('portfolio_removed') or [])}",
        f"- Yeni mali yıl: {_li(d.get('fiscal_year_changes') or [])}",
        "",
        "## Uyarı",
        "",
        "Bu rapor emir değildir. Windows: `BIST-VIA-Rapor.xlsx` çift tıkla.",
        "",
    ]
    return "\n".join(lines) + "\n"


def _html(p: dict[str, Any]) -> str:
    s, d = p["snapshot"], p["diff"]
    alerts = p.get("alerts") or []
    al = "".join(f"<li>{escape(a['ticker'])}: {escape(a['text'])}</li>" for a in alerts) or "<li>yok</li>"
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"/>
<title>BIST-VIA aylık izleme</title>
<style>
body {{ font-family: sans-serif; font-size: 13px; margin: 24px; }}
@media print {{ a {{ color: black; }} }}
</style></head>
<body>
<p style="background:#FFF3CD;padding:8px;">GitHub kod gösterir. Download ile indirip çift tıkla,
veya <code>BIST-VIA-Rapor.xlsx</code> aç.</p>
<h1>BIST-VIA aylık izleme</h1>
<p>Emir yok. Çalıştırma {escape(str(s['kind']))} id={s['run_id']}. Yazdır → PDF.</p>
<h2>Bugünkü uyarılar</h2>
<ul>{al}</ul>
<h2>Önceki izlemeye göre</h2>
<p>{escape(d.get('note') or '')}</p>
<ul>
<li>XU100 giren: {escape(_li(d.get('xu100_joined') or []))}</li>
<li>XU100 çıkan: {escape(_li(d.get('xu100_left') or []))}</li>
<li>Karar değişimi: {escape(_li(d.get('action_changes') or []))}</li>
<li>Portföye eklenen: {escape(_li(d.get('portfolio_added') or []))}</li>
<li>Portföyden çıkan: {escape(_li(d.get('portfolio_removed') or []))}</li>
<li>Yeni mali yıl: {escape(_li(d.get('fiscal_year_changes') or []))}</li>
</ul>
</body></html>
"""
