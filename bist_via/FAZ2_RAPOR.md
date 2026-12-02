# BIST-VIA Faz 2 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: finansal veritabanı (canlı ingest).  
Yok: değerleme, AL/BEKLE/SAT/İZLE/REDDET, TMS 29 düzeltmesi, LLM, emir.  
Kod: `/workspace/bist_via/`. Kopya: `/workspace/bist_via/FAZ2_RAPOR.md`.  
SQLite gitignore’da (263 MB); bu makinede `bist_via/data/bist_via.db`.

**Kullanım:** kişisel, yalnızca bu PC, yerel dosya.

## Ne doldu (canlı, örnek liste yok)

| Tablo | Sonuç |
|-------|--------|
| XU100 | 100 bileşen, as_of **2026-12-02**, kaynak BIST `hisse_endeks_ds.csv` |
| companies | 100; KAP oid 100/100; bank 8, insurance 2, industrial 90 |
| financial_line_items | **602 241** satır, **100** ticker, 2016–2026, `tms29_status=as_reported` |
| groups | XI_29 486 445; UFRS 115 796 (banka/sigorta) |
| statements | bilanço 308 516; gelir 180 895; nakit 112 830 |
| prices | **298 958** satır, 100 ticker, **hepsinde adj_close** |
| fiyat aralığı | 2012-04-24 … 2026-12-02 (yeni halka arzlar daha kısa — gerçek) |
| B5 kanıt | THYAO 2012-05-14 close 2.4174 vs adj 2.3161; 220 138 satırda close≠adj |
| kap_disclosures | 232 (XU100, ~7 gün; ham 2000 tavan) |
| EVDS macro | **0** — bu VM’de `EVDS_API_KEY` yok (Cursor app secret VM’e inmez) |

E2 test beşlisi (THYAO, EREGL, TUPRS, AKBNK, BIMAS) dahil. AKBNK/GARAN/… UFRS.

## Nasıl

```bash
cd bist_via
.venv/bin/python scripts/ingest.py faz2           # evren + E2 beşli
.venv/bin/python scripts/ingest.py faz2 --xu100   # tam XU100 finans/fiyat
```

Sıra: BIST CSV → KAP IGS+filter → isyatirimhisse MaliTablo (as-reported) → borsapy `history(auto_adjust=True)` → KAP byCriteria → EVDS (key varsa).

## Boşluklar

- EVDS TÜFE/USD: kullanıcının PC `.env` (chate yazılmaz).
- KAP 7 günlük sorgu 2000 tavan; XU100 dışı atıldı.
- 5 XU100 IGS `stockCode` ilk turda kaçtı; `member/filter` ile 100/100.
- Yeni şirketlerde fiyat/finans tarihi kısa (PAHOL 259 gün) — uydurulmadı.
- `company_type` KAP unvan heuristiği; B2 eşikleri analiz fazında.
- Adj close: borsapy split+temettü (TradingView fiyat + temettü serisi). HisseTekil adj yok.
- Faz 3 (analiz / TMS 29 / Buffett–Graham) başlamadı.

## Lisans

Kişisel, bu PC. İş Yatırım / borsapy kişisel ToS; TradingView fiyat; BIST CSV yerel; KAP website JSON yeniden yayın yok; TCMB cite (seri henüz yok).
