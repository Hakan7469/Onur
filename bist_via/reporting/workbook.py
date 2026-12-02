"""Windows double-click deliverables: one Excel file + one HTML file. Not an order."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from db.store import now_iso
from followup.engine import current_alerts, diff_runs

ORDER = ("AL", "BEKLE", "SAT", "İZLE", "REDDET")
FAMILY_TR = {
    "bank": "banka",
    "insurance": "sigorta",
    "industrial": "sanayi",
}
ACTION_FILL = {
    "AL": "C6EFCE",
    "BEKLE": "FFEB9C",
    "SAT": "FFC7CE",
    "İZLE": "BDD7EE",
    "REDDET": "D9D9D9",
}
HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=16, color="1F4E79")
NOTE_FONT = Font(italic=True, color="666666")
THIN = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)
XLSX_NAME = "BIST-VIA-Rapor.xlsx"
HTML_NAME = "BIST-VIA-Rapor.html"


def load_report_data(conn) -> dict[str, Any]:
    return _load(conn)


def write_desktop_reports(conn, out_dir: Path) -> dict[str, str]:
    """Write the files a person double-clicks on Windows. Emir yok."""
    out_dir.mkdir(parents=True, exist_ok=True)
    data = _load(conn)
    xlsx_path = out_dir / XLSX_NAME
    html_path = out_dir / HTML_NAME
    _write_xlsx(data, xlsx_path)
    html_path.write_text(_write_html(data), encoding="utf-8")
    (out_dir / "OKU.txt").write_text(_oku_txt(), encoding="utf-8")
    from reporting.ui import write_ui

    ui_path = write_ui(data, out_dir)
    return {
        "xlsx": str(xlsx_path),
        "html": str(html_path),
        "ui": str(ui_path),
        "oku": str(out_dir / "OKU.txt"),
    }


def _family(v: str | None) -> str:
    return FAMILY_TR.get(v or "", v or "")


def _load(conn) -> dict[str, Any]:
    decisions = [
        dict(r)
        for r in conn.execute(
            """
            SELECT d.*, v.price_adj, v.price_date, v.fiscal_year, c.name AS company_name
            FROM decision_latest d
            LEFT JOIN valuation_latest v ON v.ticker = d.ticker
            LEFT JOIN companies c ON c.ticker = d.ticker
            ORDER BY CASE d.action
                WHEN 'AL' THEN 1 WHEN 'BEKLE' THEN 2 WHEN 'SAT' THEN 3
                WHEN 'İZLE' THEN 4 ELSE 5 END, d.ticker
            """
        )
    ]
    counts = {k: sum(1 for r in decisions if r["action"] == k) for k in ORDER}
    meta_row = conn.execute("SELECT * FROM portfolio_meta WHERE id = 1").fetchone()
    meta = dict(meta_row) if meta_row else {}
    positions = [
        dict(r)
        for r in conn.execute(
            """
            SELECT p.*, c.name AS company_name
            FROM portfolio_position p
            LEFT JOIN companies c ON c.ticker = p.ticker
            ORDER BY p.weight DESC, p.ticker
            """
        )
    ]
    skipped = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM portfolio_skipped ORDER BY skip_reason, ticker"
        )
    ]
    run = conn.execute(
        "SELECT * FROM followup_run ORDER BY id DESC LIMIT 1"
    ).fetchone()
    followup: dict[str, Any] = {}
    if run:
        snap = dict(run)
        followup = {
            "snapshot": snap,
            "diff": diff_runs(conn, snap["id"], snap.get("prev_run_id")),
            "alerts": current_alerts(conn),
        }
    return {
        "decisions": decisions,
        "counts": counts,
        "meta": meta,
        "positions": positions,
        "skipped": skipped,
        "followup": followup,
        "written_at": now_iso(),
    }


def _oku_txt() -> str:
    return (
        "BIST-VIA raporları (kişisel, bu PC). Emir yok. Nihai karar sende.\n\n"
        "1) BIST-VIA.html dosyasına çift tıkla → arayüz (Edge/Chrome).\n"
        "   veya BIST-VIA-Ac.bat (aynı klasörde).\n"
        "2) BIST-VIA-Rapor.xlsx → Excel tablosu.\n\n"
        "GitHub sayfasında HTML kaynak kodu görünür; o normal. Dosyayı indirip\n"
        "kendi bilgisayarında aç.\n"
        "Onur-main zip'i yanlış daldır; bist_via klasörü olan zip'i kullan.\n"
    )


def _fill(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def _header(ws: Worksheet, row: int, headers: list[str]) -> None:
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row, col, h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = THIN


def _cell(ws: Worksheet, row: int, col: int, value, fmt: str | None = None, fill=None):
    cell = ws.cell(row, col, value)
    cell.border = THIN
    cell.alignment = Alignment(vertical="center", wrap_text=True)
    if fmt:
        cell.number_format = fmt
    if fill is not None:
        cell.fill = fill
    return cell


def _widths(ws: Worksheet, widths: list[float]) -> None:
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _write_xlsx(data: dict[str, Any], path: Path) -> None:
    wb = Workbook()
    _sheet_oku(wb.active, data)
    _sheet_portfoy(wb.create_sheet("2-Portföy"), data)
    _sheet_karar(wb.create_sheet("3-Karar"), data)
    _sheet_skipped(wb.create_sheet("4-Alınmayan"), data)
    _sheet_izleme(wb.create_sheet("5-İzleme"), data)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _sheet_oku(ws: Worksheet, data: dict[str, Any]) -> None:
    ws.title = "1-Oku"
    counts = data["counts"]
    meta = data["meta"]
    ws["A1"] = "BIST-VIA rapor"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:F1")
    lines = [
        (3, "Bu dosyaya çift tıklayınca Excel açılır. GitHub kod göstermez."),
        (4, "Kişisel, yalnız bu bilgisayar. Otomatik emir yok. Nihai karar sende."),
        (5, "A2: SAT = alım yapılmasın; elde varsa sat."),
        (6, "Kalite ile Graham MOS ayrı eşik; birleşik skor yok. CPI ≠ TMS 29."),
        (8, f"Yazım (Europe/Istanbul): {data['written_at']}"),
        (10, "Dağılım"),
    ]
    for row, text in lines:
        ws.cell(row, 1, text)
    r = 11
    _header(ws, r, ["Durum", "Adet"])
    for k in ORDER:
        r += 1
        fill = _fill(ACTION_FILL[k])
        _cell(ws, r, 1, k, fill=fill)
        _cell(ws, r, 2, counts.get(k, 0), fill=fill)
    r += 2
    ws.cell(r, 1, "Kâğıt portföy (D2 dengeli, örnek 1.000.000 TL, %15 nakit)").font = Font(bold=True)
    r += 1
    if meta:
        ws.cell(r, 1, f"Hisse: {meta.get('n_holdings')} / azami {meta.get('max_names')}")
        r += 1
        cash = meta.get("cash_try")
        cash_s = f"{cash:,.0f}".replace(",", ".") if cash is not None else "—"
        ws.cell(r, 1, f"Nakit: {cash_s} TL")
    r += 2
    ws.cell(r, 1, "Sekmeler: 2-Portföy · 3-Karar · 4-Alınmayan · 5-İzleme").font = NOTE_FONT
    r += 1
    ws.cell(
        r, 1, "29 AL adayı ≠ 8’li kâğıt liste. Aile/finans tavanı kalanları 4. sekmeye yazar."
    ).font = NOTE_FONT
    _widths(ws, [88, 12, 14, 14, 14, 14])
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "A3"
    ws.print_title_rows = "1:2"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _sheet_portfoy(ws: Worksheet, data: dict[str, Any]) -> None:
    headers = [
        "Ticker",
        "Aile",
        "Ağırlık",
        "Tutar TL",
        "Fiyat",
        "Tahmini pay",
        "Kalite",
        "MOS",
        "Not",
    ]
    _header(ws, 1, headers)
    r = 1
    for p in data["positions"]:
        r += 1
        fill = _fill(ACTION_FILL.get(p.get("action") or "AL", "C6EFCE"))
        _cell(ws, r, 1, p["ticker"], fill=fill)
        _cell(ws, r, 2, _family(p.get("family")), fill=fill)
        _cell(ws, r, 3, p.get("weight"), "0.0%", fill=fill)
        _cell(ws, r, 4, p.get("amount_try"), "#,##0", fill=fill)
        _cell(ws, r, 5, p.get("price_adj"), "0.00", fill=fill)
        _cell(ws, r, 6, p.get("shares_est"), "0", fill=fill)
        _cell(ws, r, 7, p.get("quality_score"), "0.0", fill=fill)
        _cell(ws, r, 8, p.get("mos_graham"), "0%", fill=fill)
        _cell(ws, r, 9, "kâğıt; emir değil", fill=fill)
    meta = data["meta"]
    if meta:
        r += 1
        fill = _fill("FFF2CC")
        _cell(ws, r, 1, "NAKİT", fill=fill)
        _cell(ws, r, 2, "", fill=fill)
        _cell(ws, r, 3, meta.get("cash_weight"), "0.0%", fill=fill)
        _cell(ws, r, 4, meta.get("cash_try"), "#,##0", fill=fill)
        for c in range(5, 10):
            _cell(ws, r, c, "", fill=fill)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{max(r, 1)}"
    _widths(ws, [12, 12, 12, 14, 12, 14, 10, 10, 22])
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"


def _sheet_karar(ws: Worksheet, data: dict[str, Any]) -> None:
    headers = [
        "Ticker",
        "Durum",
        "Aile",
        "Kural",
        "Kalite",
        "MOS",
        "PE",
        "Kazanç verimi",
        "Elde varsa",
        "Elde yoksa",
        "Gerekçe",
    ]
    _header(ws, 1, headers)
    r = 1
    for d in data["decisions"]:
        r += 1
        fill = _fill(ACTION_FILL.get(d["action"], "FFFFFF"))
        _cell(ws, r, 1, d["ticker"], fill=fill)
        _cell(ws, r, 2, d["action"], fill=fill)
        _cell(ws, r, 3, _family(d.get("family")), fill=fill)
        _cell(ws, r, 4, d.get("rule_id"), fill=fill)
        _cell(ws, r, 5, d.get("quality_score"), "0.0", fill=fill)
        _cell(ws, r, 6, d.get("mos_graham"), "0%", fill=fill)
        _cell(ws, r, 7, d.get("pe"), "0.0", fill=fill)
        _cell(ws, r, 8, d.get("earnings_yield"), "0.0%", fill=fill)
        _cell(ws, r, 9, d.get("if_held"), fill=fill)
        _cell(ws, r, 10, d.get("if_not_held"), fill=fill)
        _cell(ws, r, 11, d.get("reason_tr"), fill=fill)
    last = max(r, 1)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:K{last}"
    _widths(ws, [12, 12, 12, 32, 10, 10, 10, 14, 36, 36, 70])
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"


def _sheet_skipped(ws: Worksheet, data: dict[str, Any]) -> None:
    headers = ["Ticker", "Aile", "Kalite", "MOS", "Neden"]
    _header(ws, 1, headers)
    r = 1
    for s in data["skipped"]:
        r += 1
        _cell(ws, r, 1, s["ticker"])
        _cell(ws, r, 2, _family(s.get("family")))
        _cell(ws, r, 3, s.get("quality_score"), "0.0")
        _cell(ws, r, 4, s.get("mos_graham"), "0%")
        _cell(ws, r, 5, s.get("skip_reason"))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:E{max(r, 1)}"
    _widths(ws, [12, 12, 10, 10, 22])
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _sheet_izleme(ws: Worksheet, data: dict[str, Any]) -> None:
    fu = data["followup"]
    ws["A1"] = "Aylık izleme"
    ws["A1"].font = TITLE_FONT
    if not fu:
        ws["A3"] = "Henüz izleme kaydı yok. scripts/monthly.py --aylik sonrası dolar."
        _widths(ws, [80, 40, 20])
        return
    snap, diff, alerts = fu["snapshot"], fu["diff"], fu["alerts"]
    ws["A3"] = (
        f"Çalıştırma: {snap.get('kind')} id={snap.get('id')} "
        f"(önceki: {snap.get('prev_run_id')})  XU100={snap.get('xu100_n')}  "
        f"kâğıt={snap.get('portfolio_n')}"
    )
    ws["A5"] = "Bugünkü uyarılar"
    ws["A5"].font = Font(bold=True)
    r = 6
    _header(ws, r, ["Ticker", "Kod", "Metin"])
    if not alerts:
        r += 1
        _cell(ws, r, 1, "—")
        _cell(ws, r, 2, "")
        _cell(ws, r, 3, "Portföy adları hâlâ AL ve XU100 içinde.")
    else:
        for a in alerts:
            r += 1
            _cell(ws, r, 1, a.get("ticker"))
            _cell(ws, r, 2, a.get("code"))
            _cell(ws, r, 3, a.get("text"))
    r += 2
    ws.cell(r, 1, "Önceki izlemeye göre").font = Font(bold=True)
    r += 1
    ws.cell(r, 1, diff.get("note") or "")
    r += 2
    _header(ws, r, ["Konu", "Değer"])

    def _fmt(items: list) -> str:
        if not items:
            return "yok"
        if items and isinstance(items[0], dict):
            return ", ".join(
                f"{i.get('ticker')} {i.get('from')}→{i.get('to')}" for i in items
            )
        return ", ".join(str(x) for x in items)

    rows = [
        ("XU100 giren", _fmt(diff.get("xu100_joined") or [])),
        ("XU100 çıkan", _fmt(diff.get("xu100_left") or [])),
        ("Karar değişimi", _fmt(diff.get("action_changes") or [])),
        ("Portföye eklenen", _fmt(diff.get("portfolio_added") or [])),
        ("Portföyden çıkan", _fmt(diff.get("portfolio_removed") or [])),
        ("Yeni mali yıl", _fmt(diff.get("fiscal_year_changes") or [])),
    ]
    for label, val in rows:
        r += 1
        _cell(ws, r, 1, label)
        _cell(ws, r, 2, val)
    _widths(ws, [22, 28, 90])
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _write_html(data: dict[str, Any]) -> str:
    counts = data["counts"]
    dist = "".join(
        f"<li><span class='pill {escape(k)}'>{escape(k)}</span> {counts.get(k, 0)}</li>"
        for k in ORDER
    )
    pos_rows = []
    for p in data["positions"]:
        mos = "—" if p.get("mos_graham") is None else f"{p['mos_graham']:.0%}"
        q = "—" if p.get("quality_score") is None else f"{p['quality_score']:.0f}"
        amt = f"{(p.get('amount_try') or 0):,.0f}".replace(",", ".")
        w = f"{(p.get('weight') or 0):.1%}"
        shares = f"{(p.get('shares_est') or 0):.0f}"
        pos_rows.append(
            "<tr>"
            f"<td>{escape(p['ticker'])}</td>"
            f"<td>{escape(_family(p.get('family')))}</td>"
            f"<td>{escape(w)}</td>"
            f"<td>{escape(amt)}</td>"
            f"<td>{escape(str(p.get('price_adj') or '—'))}</td>"
            f"<td>{escape(shares)}</td>"
            f"<td>{escape(q)}</td>"
            f"<td>{escape(mos)}</td>"
            "</tr>"
        )
    meta = data["meta"]
    cash_w = f"{(meta.get('cash_weight') or 0):.1%}" if meta else "—"
    cash_t = (
        f"{(meta.get('cash_try') or 0):,.0f}".replace(",", ".") if meta else "—"
    )
    skip_rows = []
    for s in data["skipped"]:
        mos = "—" if s.get("mos_graham") is None else f"{s['mos_graham']:.0%}"
        q = "—" if s.get("quality_score") is None else f"{s['quality_score']:.0f}"
        skip_rows.append(
            "<tr>"
            f"<td>{escape(s['ticker'])}</td>"
            f"<td>{escape(_family(s.get('family')))}</td>"
            f"<td>{escape(q)}</td>"
            f"<td>{escape(mos)}</td>"
            f"<td>{escape(s.get('skip_reason') or '')}</td>"
            "</tr>"
        )
    karar_rows = []
    for d in data["decisions"]:
        mos = "—" if d.get("mos_graham") is None else f"{d['mos_graham']:.0%}"
        q = "—" if d.get("quality_score") is None else f"{d['quality_score']:.1f}"
        pe = "—" if d.get("pe") is None else f"{d['pe']:.1f}"
        karar_rows.append(
            f"<tr class='{escape(d['action'])}'>"
            f"<td>{escape(d['ticker'])}</td>"
            f"<td>{escape(d['action'])}</td>"
            f"<td>{escape(_family(d.get('family')))}</td>"
            f"<td>{escape(d.get('rule_id') or '')}</td>"
            f"<td>{escape(q)}</td>"
            f"<td>{escape(mos)}</td>"
            f"<td>{escape(pe)}</td>"
            f"<td>{escape(d.get('reason_tr') or '')}</td>"
            "</tr>"
        )
    fu = data["followup"]
    if fu:
        alerts = fu["alerts"]
        al = (
            "".join(
                f"<li>{escape(a.get('ticker') or '')}: {escape(a.get('text') or '')}</li>"
                for a in alerts
            )
            or "<li>yok</li>"
        )
        diff = fu["diff"]
        snap = fu["snapshot"]

        def _li(items: list) -> str:
            if not items:
                return "yok"
            if items and isinstance(items[0], dict):
                return ", ".join(
                    f"{i.get('ticker')} {i.get('from')}→{i.get('to')}" for i in items
                )
            return ", ".join(str(x) for x in items)

        izleme = f"""
<h2>İzleme</h2>
<p>Çalıştırma {escape(str(snap.get('kind')))} id={escape(str(snap.get('id')))}.</p>
<h3>Bugünkü uyarılar</h3>
<ul>{al}</ul>
<ul>
<li>XU100 giren: {escape(_li(diff.get('xu100_joined') or []))}</li>
<li>XU100 çıkan: {escape(_li(diff.get('xu100_left') or []))}</li>
<li>Karar değişimi: {escape(_li(diff.get('action_changes') or []))}</li>
<li>Portföye eklenen: {escape(_li(diff.get('portfolio_added') or []))}</li>
<li>Portföyden çıkan: {escape(_li(diff.get('portfolio_removed') or []))}</li>
</ul>
"""
    else:
        izleme = "<h2>İzleme</h2><p>Henüz izleme kaydı yok.</p>"

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>BIST-VIA rapor</title>
<style>
body {{ font-family: Segoe UI, sans-serif; font-size: 13px; margin: 24px; color: #222; }}
h1 {{ font-size: 22px; color: #1F4E79; }}
h2 {{ font-size: 16px; margin-top: 1.6em; color: #1F4E79; }}
.banner {{ background: #FFF3CD; border: 1px solid #FFECB5; padding: 10px 12px; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 20px; }}
th, td {{ border: 1px solid #ccc; padding: 5px 7px; text-align: left; }}
th {{ background: #1F4E79; color: #fff; }}
tr.AL td {{ background: #C6EFCE; }}
tr.BEKLE td {{ background: #FFEB9C; }}
tr.SAT td {{ background: #FFC7CE; }}
tr.İZLE td {{ background: #BDD7EE; }}
tr.REDDET td {{ background: #D9D9D9; }}
.pill {{ display: inline-block; padding: 1px 8px; border-radius: 10px; }}
.pill.AL {{ background: #C6EFCE; }}
.pill.BEKLE {{ background: #FFEB9C; }}
.pill.SAT {{ background: #FFC7CE; }}
.pill.İZLE {{ background: #BDD7EE; }}
.pill.REDDET {{ background: #D9D9D9; }}
.note {{ color: #555; }}
@media print {{ .banner {{ display: none; }} }}
</style>
</head>
<body>
<p class="banner">GitHub’da bu dosya kod gibi görünür — normal. <strong>Download</strong>
ile indir, İndirilenler’de çift tıkla. Daha rahatı: <code>BIST-VIA-Rapor.xlsx</code>.</p>
<h1>BIST-VIA rapor</h1>
<p>Kişisel, bu PC. <strong>Emir yok.</strong> Nihai karar sende.
Kalite ile MOS ayrı. SAT = alım yapılmasın; elde varsa sat (A2).
Yazım: {escape(data['written_at'])}</p>
<ul>{dist}</ul>
<h2>Kâğıt portföy (D2)</h2>
<p>Örnek sermaye {(meta.get('capital_try') or 0):,.0f} TL. Nakit {escape(cash_w)}
({escape(cash_t)} TL). 29 AL ≠ bu 8 isim.</p>
<table>
<thead><tr><th>Ticker</th><th>Aile</th><th>Ağırlık</th><th>Tutar</th><th>Fiyat</th><th>Pay</th><th>Kalite</th><th>MOS</th></tr></thead>
<tbody>
{"".join(pos_rows)}
<tr><td>NAKİT</td><td></td><td>{escape(cash_w)}</td><td>{escape(cash_t)}</td><td></td><td></td><td></td><td></td></tr>
</tbody></table>
<h2>AL olup alınmayanlar</h2>
<table>
<thead><tr><th>Ticker</th><th>Aile</th><th>Kalite</th><th>MOS</th><th>Neden</th></tr></thead>
<tbody>{"".join(skip_rows)}</tbody>
</table>
<h2>Karar listesi</h2>
<table>
<thead><tr><th>Ticker</th><th>Durum</th><th>Aile</th><th>Kural</th><th>Kalite</th><th>MOS</th><th>PE</th><th>Gerekçe</th></tr></thead>
<tbody>{"".join(karar_rows)}</tbody>
</table>
{izleme}
<p class="note">Otomatik emir yok. LLM hesap motoru değil. CPI ≠ TMS 29.
PDF için tarayıcıdan Yazdır.</p>
</body>
</html>
"""
