# BIST-VIA Faz 6 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: kâğıt üzeri **dengeli** portföy önerisi.  
Yok: emir, broker, canlı cüzdan, Faz 7 aylık takip.  
Kod: `/workspace/bist_via/`. Kopya: store `docs/faz6-rapor.md`.  
Liste: `reporting/portfoy.md` + `reporting/portfoy.html`.

**Kullanım:** kişisel, bu PC. Nihai karar kullanıcıda.

## D soruları

| ID | Durum | Bu fazda |
|----|--------|----------|
| D2 | **Kilit: dengeli** | Eşit ağırlık, nakit tampon, aile + finansal tavan |
| D1 | Kilit değil | Varsayılan **1.000.000 TL örnek** (`--capital`) |
| D3 | Kilit değil | Azami **10** hisse (`--max-names`); tavanlar 8’e indirdi |
| D4 | Kilit değil | Asgari nakit **%15** (`--min-cash`) |

Tek hisse tavanı %12. Aile tavanı %40 (en fazla 4/10). Banka+sigorta aynı tavana tabi (kalite 100 banka yığılması olmasın).

## Önerilen kâğıt (29 AL’den 8)

Eşit ağırlık **%10,6**; nakit **%15** (150.000 TL örnek).

| Ticker | Aile | Kalite | MOS | ~Pay |
|--------|------|--------|-----|------|
| TURSG | sigorta | 100 | +%82 | 38.496 |
| TSKB | banka | 100 | +%76 | 11.425 |
| ISCTR | banka | 100 | +%63 | 8.869 |
| ANSGR | sigorta | 100 | +%62 | 5.128 |
| TRGYO | sanayi | 90 | +%55 | 1.300 |
| LMKDC | sanayi | 90 | +%54 | 5.178 |
| GWIND | sanayi | 90 | +%53 | 6.023 |
| OYAKC | sanayi | 90 | +%35 | 5.756 |

Finansal 4/8 (%42 ağırlık, tavan 4 isim). Sanayi 4. AKBNK/GARAN/YKBNK `financial_cap` ile dışarıda. BIMAS ve diğer AL `family_cap` / sıra dışı.

THYAO portföyde yok (Faz 5 BEKLE). EREGL yok (SAT). Bu doğru.

## Nasıl

```bash
cd bist_via
.venv/bin/python scripts/portfolio.py
.venv/bin/python scripts/portfolio.py --capital 1000000 --max-names 10 --min-cash 0.15
```

Sıra: yalnız `action=AL` → kalite sonra MOS (birleşik skor yok) → tavanlar → eşit ağırlık.

## Bilinçli sınırlar

- Emir yok. Pay adedi fiyata bölünmüş tahmindir.
- 1 milyon TL örnek; kullanıcının gerçek sermayesi değil (D1 açık).
- Tavanlar 10 isim hedefini 8’e indirdi; boş slot düşük kalite AL ile doldurulmadı.
- Sektör (BIST alt kırılım) yok; aile = sanayi/banka/sigorta.
- Faz 7 (aylık sapma/XU100 çıkan düşer) yok.

## Lisans

Kişisel, bu PC. Yeniden yayın yok.
