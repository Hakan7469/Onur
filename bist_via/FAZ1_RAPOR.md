# BIST-VIA Faz 1 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: ortam, kütüphaneler, klasörler, SQLite şema, BIST 100 modeli, kaynak connectivity, alan envanteri, lisans.  
Yok: değerleme, AL/BEKLE/SAT/İZLE/REDDET, otomatik emir, LLM, TMS 29 düzeltmesi, Faz 2 ingest.  
Kod: `/workspace/bist_via/` (Onur dosyalarına dokunulmadı). Repo kopyası: `/workspace/bist_via/FAZ1_RAPOR.md`.

**Kullanım (kullanıcı, 2 Aralık 2026, Europe/Istanbul):** kişisel; yalnızca bu bilgisayarda yerel dosya; ticari ürün / yeniden dağıtım / barındırılan servis yok. İş Yatırım ve borsapy “kişisel/eğitim” ToS’u bu çerçeveye uyar. Borsa İstanbul ticari veri lisansı gerekmez. `.env`, SQLite ve EVDS anahtarı git’e girmez; anahtar chate yazılmaz. GitHub’da `cursor/bist-via-faz1-01ef` branch’i daha önce push edildi — “yalnızca bu PC” ile çelişirse remote silme kararı kullanıcıda.

## 1. Ortam

| Öğe | Sonuç |
|-----|--------|
| Python | 3.12.3 (`bist_via/.venv`) |
| sqlite3 (stdlib) | kütüphane 3.45.1 |
| OS | Linux, venv ile izole |
| EVDS_API_KEY | yok (`.env` yok; `.env.example` hazır) |
| Onur kokpiti | değiştirilmedi |

Çalıştırma: `bist_via/.venv/bin/python db/init_db.py`, `scripts/check_env.py`, `scripts/connectivity_test.py`.

## 2. Kütüphaneler (gerçekten kurulan pinler)

`requirements.txt` tam freeze. Doğrudan istekler:

| Paket | Sürüm | Not |
|-------|--------|-----|
| pandas | 2.3.3 | İlk çözüm 3.1.2 idi; 2.x’e çekildi |
| sqlite3 | stdlib | pip yok |
| isyatirimhisse | 5.0.1 | MIT; resmi İş Yatırım kütüphanesi değil |
| borsapy | 0.11.0 | `--no-deps` + eksik bağımlılık hariç kuruldu |
| pymupdf | 2.2 | `import pymupdf` / deprecated `fitz`; AGPL-3.0 |
| tradingview-screener | **yok** | PyPI 404 (sürüm listesi boş), 2 Aralık 2026 |
| evds / evdsAPI | **kurulmadı** | EVDS2 dönemi; EVDS3 kırık |
| KAP pip | **yok** | Resmi istemci yok |

borsapy 0.11.0 `tradingview-screener>=3.0.0` ister. Paket PyPI’de yok. `bist_via/vendor/tradingview_screener` **yalnızca import stub**; screener/scan çalışmaz. Stub ile `import borsapy` ve `Ticker`/`Index`/`EVDS` yüklendi. openai 3.62.2 borsapy bağımlılığı olarak geldi; Faz 1–2’de LLM çağrısı yok.

## 3. Klasörler

```
bist_via/
  config/ settings.py
  db/ schema.sql, init_db.py
  data/ sqlite (gitignore; örnek şirket yok)
  ingestion/ README only
  universe/ Company, IndexConstituent — sabit liste yok
  analysis/ portfolio/ decision/ reporting/  README only
  scripts/ check_env.py, connectivity_test.py
  vendor/ tradingview_screener stub
  requirements.txt, .env.example, FAZ1_RAPOR.md
```

Değerleme ve AL-SAT kodu yok.

## 4. SQLite

Dosya: `data/bist_via.db` (gitignore). Tablolar: `schema_meta`, `companies`, `index_constituents`, `financial_line_items`, `prices`, `macro_series`, `kap_disclosures`, `source_runs`.

Finansal satırlar uzun format, `tms29_status='as_reported'` CHECK. Şirket tohumu yok.

## 5. BIST 100 modeli

`universe/model.py`: `Company`, `IndexConstituent`. Üyelik anlık görüntü (`as_of` + `source`). Sabit 100 ticker yok.

Canlı aday kaynak (saklanmadı): Borsa İstanbul `hisse_endeks_ds.csv` → 100 XU100 satırı; `borsapy.Index("XU100").components` → 100 (`symbol`, `name`). KAP IGS/A 756 şirket — XU100 değil.

## 6. Finansal şema

`financial_line_items`: ticker, statement_type, period_label, line_code, TR/EN ad, value, currency, unit, financial_group (XI_29/UFRS/UFRS_K), `tms29_status=as_reported`, source, fetched_at.

## 7. Connectivity (2 Aralık 2026, Europe/Istanbul)

Probe: THYAO, kısa pencere. İkinci turda İş Yatırım fiyatı boş döndü; birinci tur alanları rapora alındı. Kaynak “her zaman çalışır” denilmedi.

| Kaynak | Durum | HTTP |
|--------|--------|------|
| isyatirimhisse `fetch_stock_data` | 1. tur ok (7×31); 2. tur boş | — |
| isyatirimhisse `fetch_index_data` XU100 | ok (8×3, seviye) | — |
| isyatirimhisse `fetch_financials` 2024 XI_29 | ok (147×8) | — |
| borsapy.Ticker THYAO | ok (stub ile): info, history 10×5, BS 70, IS 43, CF 34, ISIN | — |
| borsapy.Index XU100 | ok, 100 bileşen | — |
| borsapy.EVDS catalogue | ok, 156 kategori | — |
| KAP `company/items/IGS/A` | ok, n=756 | 200 |
| KAP `member/filter/THYAO` | ok | 200 |
| KAP `api/disclosures` | **fail** ReadTimeout 30s | — |
| KAP `byCriteria` (2026-12-01) | ok, n=465 | 200 |
| KAP Excel IGS | ok, 788×4 (isimsiz kolonlar) | 200 |
| BIST `hisse_endeks_ds.csv` | ok, 5781 satır, XU100=100 | 200 |
| EVDS3 catalogue HTTP | ok, n=156 | 200 |
| EVDS3 series `TP.DK.USD.A.YTL` | **skip** anahtarsız | **403** |
| KAP resmi Veri Yayın API | **blocked** sözleşme + IP + key | — |
| PyPI `tradingview-screener` | **blocked** 404 | — |

EVDS seri URL’si path-style olmalı (`/igmevdsms-dis/series=...`, `?` yok). `?series=` 404 verir.

## 8. Kaynakların verdiği alanlar (gözlenen)

**isyatirimhisse fiyat (HisseTekil):** HGDG_HS_KODU, HGDG_TARIH, HGDG_KAPANIS, HGDG_AOF, HGDG_MIN, HGDG_MAX, HGDG_HACIM, END_*, DD_*, DOLAR_BAZLI_FIYAT, ENDEKS_BAZLI_FIYAT, DOLAR_HACIM, SERMAYE, HG_*, PD, PD_USD, HAO_PD, HAO_PD_USD, DOLAR_BAZLI_MIN/MAX/AOF. Düzeltilmiş kapanış belirsiz.

**isyatirimhisse endeks:** INDEX, DATE, VALUE. Bileşen listesi yok.

**isyatirimhisse MaliTablo:** FINANCIAL_ITEM_CODE, FINANCIAL_ITEM_NAME_TR/EN, `YYYY/3|6|9|12`, SYMBOL. Grup 1=XI_29, 2=UFRS, 3=UFRS_K. borsapy öneki: 1–2 bilanço, 3 gelir, 4 nakit.

**borsapy.Ticker:** info keys: symbol, last, open, high, low, close, volume, amount, change, change_percent, update_time, currency, exchange, timezone, sector, industry, website, marketCap, sharesOutstanding, trailingPE, priceToBook, enterpriseToEbitda, netDebt, floatShares, foreignRatio, 52w/50d/200d, longBusinessSummary, dividendYield, exDividendDate, trailingAnnualDividend*, regularMarket*. history: Open High Low Close Volume (Adj Close bu çağrıda yok). Finansallar: yıl kolonları, satır adları TR (ör. Dönen Varlıklar). isin: TRATHYAO91M5 (tek ticker, evren değil).

**borsapy.Index / BIST CSV:** symbol/name; CSV: BILESEN KODU, BULTEN_ADI, ENDEKS KODU/ADI, ENDEKS INGILIZCE ADI, TARIH.

**KAP IGS JSON:** kapMemberOid, mkkMemberOid, kapMemberTitle, stockCode, paidCapital, cityName, financialType, faaliyetDurumu, payIslemDurumu, tax/trade alanları, kapTypes, sgbfOrtaklikYapisi, …

**KAP filter:** companyCode, mkkMemberOid, title, permaLink.

**KAP byCriteria:** publishDate, kapTitle, disclosureClass/Type/Category, summary, subject, relatedStocks, stockCodes, year, period, disclosureIndex, attachmentCount, modifyStatus, …

**EVDS katalog:** CATEGORY_ID, TOPIC_TITLE_TR/EN, PARENT/UST_CATEGORY_ID, LEVEL/SEVIYE, DATAGROUP_COUNT / DATAGROUPS. Seri gözlemi yok (403).

**pymupdf:** import ok; KAP PDF gövdesi Faz 1’de çekilmedi.

## 9. Eksik / blocked / lisans belirsiz

- **tradingview-screener:** PyPI yok; borsapy taraması kapalı.
- **EVDS zaman serisi:** bu VM’de key yok → 403. C5: anahtar kullanıcıda; chate yazılmaz; yerel `.env` (bu bilgisayar). Cloud app secret bağlanmadı (barındırılan uygulama yok).
- **KAP `/api/disclosures`:** timeout. `byCriteria` çalıştı.
- **KAP resmi REST:** ticari yayın için sözleşme+IP+key. Kişisel tek-PC kullanımda website JSON; yeniden yayın yok.
- **İş Yatırım:** resmi olmayan sarmalayıcı, kişisel kullanım (kullanıcı teyidi: bu PC, yerel dosya). Aşırı istek / IP ban uyarısı durur. 2. turda fiyat boş — süreklilik yok.
- **borsapy:** Apache-2.0 kod; README kişisel/eğitim — kullanıcı ticari ürün olmadığını teyit etti. Fiyat TradingView ToS (kişisel, yeniden dağıtım yok).
- **BIST CSV:** resmi bileşen dosyası; yerel analiz; yeniden dağıtım yok.
- **pymupdf:** AGPL-3.0 — kişisel tek makine OK; dağıtılan ürün yok.
- **Düzeltilmiş fiyat:** B5 kilit (düzeltilmiş kapanış zorunlu). HisseTekil adj belirsiz; borsapy `auto_adjust` Faz 1’de denenmedi — Faz 2’de kanıtlanacak, uydurulmayacak.
- **TMS 29:** saklama as-reported; analiz sonra.
- Örnek/uydurma BIST 100 listesi yok.

## 10. Sonraki faz (öneri)

**Faz 2 — finansal veritabanı** (değerleme yok): XU100’ü BIST CSV’den `index_constituents` + `companies` doldur; as-reported MaliTablo’yu `financial_line_items`’a yaz (sınai XI_29, banka UFRS); KAP `byCriteria` + member oid; EVDS key ile TÜFE/kur; fiyatı ToS ile `prices`’a, adj kalitesini işaretle; rate-limit. LLM yok. AL/SAT yok.

Açık kalanlar (Faz 2 öncesi pratik): EVDS anahtarını kullanıcının PC’sindeki `.env`’e yazması (değer chate gelmez); düzeltilmiş kapanışın hangi kaynağın gerçekten verdiğinin canlı kanıtı.
