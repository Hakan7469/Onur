# BIST-VIA Faz 4 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: Buffett–Graham **kalite** ve **güvenlik marjı (MOS)**, ayrı kolonlar.  
Yok: AL/BEKLE/SAT/İZLE/REDDET, birleşik “alım skoru”, LLM hesap, tam TMS 29, emir.  
Kod: `/workspace/bist_via/`. Kopya: store `docs/faz4-rapor.md`.

**Kullanım:** kişisel, yalnızca bu PC. Sayılar öneri değildir.

## Ne hesaplandı (canlı)

| Ölçüm | Sonuç |
|-------|--------|
| `valuation_latest` | **100** / 100 XU100 |
| Kalite skoru | 100 dolu; ortalama **62.1** |
| Kalite bant | <40: 12 · 40–70: 44 · ≥70: 44 |
| MOS (Graham sayısı) | **82** ticker (18’inde EPS ≤0 → MOS boş) |
| Hisse adedi | 100 dolu; **hepsi** ödenmiş sermaye / 1 TL varsayımı |
| Aile | sanayi 89, banka 8, sigorta 3 |
| schema_version | 4 |
| `quality_mos_separated` | true |
| `decision_engine` | false |

Fiyat: yerel `prices.adj_close` (2026-12-02). Finans: son yıllık (çoğu 2025/12). Graham 22.5 **BIST için kalibre edilmedi**.

## Kalite ≠ MOS (kısıt 3)

Aynı evrende iki liste **çakışmaz**:

En yüksek kalite (örnek): AKBNK, ANSGR, GARAN, ISCTR, TCKRC, TSKB, TURSG, YKBNK — bir kısmının MOS’u negatif (TCKRC %100 kalite, MOS −%33: kaliteli ama Graham sayısının üstünde).

En geniş Graham MOS (örnek): AKFYE kalite 50 MOS +%95; BINHO kalite **22** MOS +%81; GLYHO kalite 30 MOS +%43.

**9** hisse: kalite ≥70 ve fiyat Graham sayısının üstünde (TUPRS, ASELS, ASTOR, …).  
**2** hisse: kalite <40 ve MOS >%30 (GLYHO, BINHO) — ucuz görünen düşük kalite **alım diye yazılmaz**.

## E2 beşli (2025 tablo + 2026-12-02 fiyat)

| Ticker | Kalite | PE | PB | Graham MOS | Not |
|--------|--------|----|----|------------|-----|
| THYAO | 60 (6/10) | 3.0 | 0.39 | +%77 | Cari oran/borç Graham’ı zayıf; ucuz ≠ kaliteli |
| EREGL | 40 (4/10) | 335 | 0.60 | −%198 | 2025 EPS çökmüş; Graham sayısı anlamsız derecede küçük |
| TUPRS | 80 (8/10) | 18.5 | 1.50 | −%11 | Yüksek kalite, fiyat 22.5 ekranının biraz üstünde |
| AKBNK | 100 (7/7) | 5.5 | 1.01 | +%50 | Banka testi daha az; Graham sanayi için tasarlandı (bayrak) |
| BIMAS | 70 (7/10) | 9.6 | 1.09 | +%32 | Reel satış CAGR 2024’te ~0 (Faz 3); kalite hâlâ orta-iyi |

Banka/sigorta 100 puan, sanayi 10 teste göre 100 ile **karşılaştırılmaz** (B2 ayrı eşik).

## Kalite testleri (fiyat yok)

Sanayi: ≥5 yıl, özkaynak >0, Graham cari oran ≥2, net işletme sermayesi > finansal borç, 5 yıl pozitif net kâr, Buffett ROE ort. ≥%15 (negatifsiz), D/E ≤0.5, faiz karşılama ≥4, FCF 3/5 pozitif, **reel** satış CAGR ≥0.

Banka: özkaynak/aktif ≥%8, kredi/mevduat ≤1.10, ROE ort. ≥%12, 4 yıl pozitif kâr, reel gelir CAGR. Cari oran yok.

Sigorta: özkaynak/aktif ≥%10 + ortak istikrar testleri.

XU100’de en çok kalan: faiz karşılama (78), cari oran ≥2 (64), WC>borç (57), ROE (48). Graham’ın ABD 1970 ekranı BIST’te sıkı — bu bir hata değil, ekranın kendisi.

## MOS (fiyata bağlı, kaliteye karışmaz)

- Hisse ≈ ödenmiş sermaye (2OA / banka 2NA / sigorta 2MEA), 1 TL nominal.  
  Çapraz: THYAO 2OA 1.380 milyar vs borsapy `sharesOutstanding` 1.396 milyar (~%1). Varsayım bayraklı.
- EPS = ana ortaklık net kâr / hisse; BVPS = özkaynak / hisse.
- Graham sayısı = √(22.5 × EPS × BVPS). MOS = (sayı − fiyat) / sayı.
- Ayrıca 15×EPS değeri ve kazanç verimi. PE>15, PB>1.5, PE×PB>22.5 ayrı bayrak.

18 ticker’da EPS ≤0 → Graham MOS yok (FENER dahil; negatif özkaynak). Eksik MOS fırsat diye sunulmaz.

## Nasıl

```bash
cd bist_via
.venv/bin/python scripts/analyze.py --no-refresh-cpi
.venv/bin/python scripts/score.py
.venv/bin/python scripts/score.py --test
```

## Bilinçli sınırlar

- Faz 5 karar motoru yok. Çıktıda AL/SAT yok.
- Graham 22.5 ve cari oran ≥2 BIST/enflasyon için yeniden kalibre edilmedi.
- Hisse adedi split/nominal 1 TL değilse EPS/MOS kayar; canlı MKK adedi yok.
- 2025 tablosu + 2026-12-02 fiyat (normal gecikme).
- CPI reel büyüme hâlâ TMS 29 değil.
- EVDS yok (VM anahtarsız).

## Lisans

Kişisel, bu PC. Fiyat TradingView/borsapy kişisel ToS; tablolar İş Yatırım as-reported. Yeniden yayın yok.
