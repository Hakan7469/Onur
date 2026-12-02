# BIST-VIA Faz 3 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: finansal analiz (nominal oranlar + CPI reel büyüme + kalite bayrakları).  
Yok: Buffett–Graham skor, güvenlik marjı, AL/BEKLE/SAT/İZLE/REDDET, LLM hesap motoru, tam TMS 29 tablo yeniden yazımı, emir.  
Kod: `/workspace/bist_via/`. Kopya: store `docs/faz3-rapor.md`.  
Analiz tablosu `analysis_annual` yerel SQLite’ta (`data/bist_via.db`, gitignore).

**Kullanım:** kişisel, yalnızca bu PC.

## Ne hesaplandı (canlı, uydurma satır yok)

| Ölçüm | Sonuç |
|-------|--------|
| `analysis_annual` | **914** satır, **100** ticker, fiscal_period=12 |
| Aile | sanayi 806, banka 80, sigorta 28 |
| Yıl kapsamı | 2023–2025: 100/100; 2016: 79 (yeni halka arzlar eksik yıl — gerçek) |
| Reel YoY dolu | 803 / 914 (ilk yıl ve CPI eşiği dışında) |
| `missing_revenue` / `missing_equity` | **0** |
| CPI Aralık | 2016–2025 TCMB hesaplayıcı; 2025 taban **3513.87**; 2026 **Ekim** 4481.04 (Aralık yok) |
| TMS 29 | her satırda `cpi_deflation_is_not_tms29`; as-reported finansallar değişmedi |
| schema_version | 3 |

2026 mali yıl (period 12) henüz yok; analiz 2025’e kadar.

### CPI (borsapy.Inflation.calculate → TCMB)

| Tarih | Endeks |
|-------|--------|
| 2016-12 | 292.54 |
| 2017-12 | 327.41 |
| 2018-12 | 393.88 |
| 2019-12 | 440.50 |
| 2020-12 | 504.81 |
| 2021-12 | 686.95 |
| 2022-12 | 1128.45 |
| 2023-12 | 1859.38 |
| 2024-12 | 2684.55 |
| 2025-12 | 3513.87 (sunum tabanı) |
| 2026-10 | 4481.04 (Aralık değil) |

Reel tutar: `nominal × (CPI_2025 / CPI_yıl)`. Reel YoY: `(nom_t/nom_p)×(CPI_p/CPI_t)−1`. Bu, TMS 29 (IAS 29) parasal kalem/net parasal pozisyon yeniden düzenlemesi değildir.

### 2024 örnekleri (as-reported TRY, oranlar aynı yıl)

| Ticker | Aile | Satış / gelir | Net kâr | ROE | Nom. satış YoY | Reel satış YoY |
|--------|------|----------------|---------|-----|----------------|----------------|
| THYAO | sanayi | 975.7 milyar | 148.4 milyar | %22.0 | +%93.4 | +%34.0 |
| BIMAS | sanayi | 680.1 milyar | 24.3 milyar | %19.2 | +%43.4 | −%0.7 |
| AKBNK | banka | 144.0 milyar (3CE) | 42.4 milyar | %18.8 | +%4.6 | −%27.5 |
| ALBRK | katılım | 18.4 milyar (3ABH) | 4.31 milyar | %27.1 | +%4.5 | −%27.6 |
| ANSGR | sigorta | 58.8 milyar (3A+3D teknik gelir) | 10.9 milyar | %48.5 | +%65.6 | +%14.7 |
| ANHYT | hayat | 16.1 milyar (teknik gelir) | 4.07 milyar | %51.0 | +%30.6 | −%9.6 |

THYAO 2024 satış 975.7 milyar, Faz 2 kod envanteri ile uyumlu. BIMAS’ta nominal +%43 reel ~0: enflasyon satış büyümesini yiyor; fırsat diye sunulmaz.

## Nasıl

```bash
cd bist_via
.venv/bin/python scripts/analyze.py        # XU100 + CPI yenile
.venv/bin/python scripts/analyze.py --test # E2 beşli
.venv/bin/python scripts/analyze.py --no-refresh-cpi
```

Kalem seçimi: sanayi XI_29 kodları (3C, 3DF, 3Z, 1BL, 2O…); banka UFRS (3CE/3C/3ABH, 1Z, 2O, 1AF, 2A); katılım bankası 3ABH + 3AAR; sigorta 3A+3D teknik gelir, 1Z, 2O.

Oranlar: brüt/EBIT/net marj, ROE (ort. özkaynak, ≤0 ise boş), ROA, cari oran, borç/özkaynak, faiz karşılama, FCF/net kâr, kredi/mevduat. Banka/sigortada cari oran hesaplanmaz.

## Kalite bayrakları (914 satır)

| Bayrak | Adet | Anlam |
|--------|------|--------|
| `cpi_deflation_is_not_tms29` | 914 | CPI ≠ TMS 29 |
| `current_ratio_na` | 108 | banka + sigorta |
| `bank_ratios_not_industrial` | 80 | 8 banka × ~10 yıl |
| `insurance_ratios_not_industrial` | 28 | ANSGR, TURSG, ANHYT |
| `negative_or_zero_equity` | 21 | FENER (2016–2024), SOKM, AHGAZ, ENERY, … — ROE çoğu boş |
| `family_from_name_not_company_type` | 9 | ANHYT KAP tipi hâlâ `industrial` |
| `short_history` | 7 satır | PAHOL 3 yıl, BINHO 4 yıl |

Eksik gelir/özkaynak satırı kalmadı (ALBRK katılım kodu ve ANHYT sigorta ailesi düzeltildi).

## Bilinçli sınırlar

- Tam TMS 29 yok ve bu fazda yok. Döviz çevirisi de yok.
- EVDS hâlâ 0 (VM’de anahtar yok); CPI `borsapy.Inflation` TCMB hesaplayıcı. Kullanıcı PC `.env` chate yazılmaz.
- 2026 CPI Aralık değil (Ekim); fiscal 2026 period 12 yok.
- Sigorta “gelir” = teknik gelir (prim/üretim), teknik kâr değil. Banka “gelir” = faaliyet gelirleri (3CE) veya katılım 3ABH; net faiz/kâr payı ayrı kolon.
- `company_type` heuristiği ANHYT’i kaçırıyor; analiz `family` unvandan düzeltiyor, master tablo değişmedi.
- Faz 4 (Buffett–Graham, MOS) ve Faz 5 (AL/SAT) yok.

## Lisans

Kişisel, bu PC. TCMB TÜFE cite. İş Yatırım MaliTablo as-reported. Yeniden yayın yok.
