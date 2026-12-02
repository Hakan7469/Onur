# BIST-VIA (Faz 1)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil; bu dizin kendi başına durur.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 1 kapsamı:** Python ortamı, klasörler, SQLite şema, kaynak connectivity, alan envanteri, lisans notları.

**Yok:** değerleme, AL/BEKLE/SAT/İZLE/REDDET motoru, otomatik emir, LLM, TMS 29 düzeltmesi, örnek veriyi gerçek evren gibi gösterme.

## Kilitler

- Evren: BIST 100
- Finansallar: as-reported saklanır
- Fiyat: kişisel analiz için denenebilir; ToS rapora yazılır
- Çalışma yeri: bu PC, yerel dosya
- Faz 1–2: LLM yok
- Emir: yok

## Kurulum

```bash
cd bist_via
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # EVDS_API_KEY doldur (isteğe bağlı)
.venv/bin/python db/init_db.py
.venv/bin/python scripts/check_env.py
.venv/bin/python scripts/connectivity_test.py
```

`borsapy==0.11.0` PyPI’de `tradingview-screener>=3.0.0` ister; 2 Aralık 2026’da bu paket PyPI’de yoktu. Ayrıntı: `FAZ1_RAPOR.md`.

## Dizinler

```
bist_via/
  config/          yollar, .env
  db/              schema.sql, init_db.py
  data/            sqlite (gitignore)
  ingestion/       Faz 1 boş (probe scriptte)
  universe/        BIST 100 veri modeli, sabit liste yok
  analysis/        stub
  portfolio/       stub
  decision/        stub
  reporting/       stub
  scripts/         check_env, connectivity_test
```

## Rapor

Kaynak testleri, alanlar, lisans ve boşluklar: `FAZ1_RAPOR.md`.
