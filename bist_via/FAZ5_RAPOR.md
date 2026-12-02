# BIST-VIA Faz 5 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: hisse başı **AL / BEKLE / SAT / İZLE / REDDET**.  
Yok: otomatik emir, portföy dağılımı (Faz 6), birleşik alım skoru, LLM hesap, TMS 29 tablo yeniden yazımı.  
Kod: `/workspace/bist_via/`. Kopya: store `docs/faz5-rapor.md`.  
Liste: `reporting/karar.md` + `reporting/karar.html` (yazdır → PDF).

**Kullanım:** kişisel, bu PC. Nihai karar kullanıcıda.

## Dağılım (XU100, 100/100)

| Durum | Adet | Anlam (A2) |
|-------|------|------------|
| AL | 29 | Alım **adayı**; emir yok |
| BEKLE | 32 | Elde tut / alma; eşikler birlikte yok |
| SAT | 14 | Alma; elde varsa sat |
| İZLE | 12 | Kanıt yetmez; fırsat değil |
| REDDET | 13 | Tez yok (özkaynak/kalite) |

Kalite &lt;70 ile AL: **0**. MOS ≤0 ile AL: **0**. İki eşik ayrı.

## Kurallar (ilk eşleşen)

| ID | Durum | Koşul |
|----|-------|--------|
| R1 | REDDET | Özkaynak ≤0 |
| I1 | İZLE | &lt;5 yıl tarih |
| I3 | İZLE | Kalite &lt;40 ve MOS ≥%30 (değer tuzağı adayı) |
| R2 | REDDET | Kalite &lt;40 (MOS telafi etmez) |
| I4 | İZLE | Graham MOS yok |
| S1 | SAT | MOS ≤ −%20 |
| A1 | AL | Sanayi: kalite ≥70 **ve** MOS ≥%25 |
| A2 | AL | Banka/sigorta: kalite ≥70 **ve** kazanç verimi ≥%12 **ve** PE ≤10 (Graham AL tetiklemez) |
| B1 | BEKLE | Kalan |

## E2 beşli

| Ticker | Durum | Neden |
|--------|-------|--------|
| THYAO | BEKLE | Kalite 60, MOS +%77 — ucuz ama kalite 70 değil |
| EREGL | SAT | MOS −%198 (2025 EPS çöküşü); alma / varsa sat |
| TUPRS | BEKLE | Kalite 80, MOS −%11 — kaliteli, SAT eşiğine inmemiş |
| AKBNK | AL | Banka: kalite 100, EY %18, PE 5.5 |
| BIMAS | AL | Sanayi: kalite 70 ve MOS +%32 |

## Örnekler (disiplin)

- **İZLE tuzak:** GLYHO kalite 30 MOS +%43. BINHO kısa tarih + geniş MOS → İZLE (I1), AL değil.
- **SAT kaliteli pahalı:** ASELS, ASTOR, TCKRC (kalite 100, MOS −%33).
- **REDDET özkaynak:** FENER, AHGAZ, ENERY, ENTRA, TABGD.
- **REDDET düşük kalite:** SASA, PETKM, HEKTS, VESTL, SAHOL, …
- AL 29 adet: Graham 22.5 BIST’te bol “ucuz” üretir; bu **29 hisse portföyü değil** (Faz 6). Banka/sigorta 10’u A2 ile (Graham’sız).

## Çıktı

```bash
cd bist_via
.venv/bin/python scripts/decide.py
```

- SQLite `decision_latest` (schema 5, `auto_orders=false`)
- `reporting/karar.md`
- `reporting/karar.html` — tarayıcı Yazdır → PDF (ayrı PDF kütüphanesi yok)

## Bilinçli sınırlar

- Emir yok. Kullanıcı onaylar.
- Portföy ağırlık / nakit / yoğunlaşma yok (Faz 6).
- Graham/MOS BIST kalibrasyonu yok; 29 AL aday şişkin olabilir.
- Hisse adedi 1 TL nominal varsayımı (Faz 4).
- PDF: HTML yazdırma; WeasyPrint/reportlab eklenmedi.
- LLM yok.

## Lisans

Kişisel, bu PC. Yeniden yayın yok.
