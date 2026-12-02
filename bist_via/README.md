# BIST-VIA (Faz 4)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 4:** Buffett–Graham kalite skoru ve Graham güvenlik marjı **ayrı** tutulur. Birleşik alım skoru yok.

**Yok:** AL/BEKLE/SAT/İZLE/REDDET, otomatik emir, LLM hesap motoru, tam TMS 29 tablo yeniden yazımı, örnek veriyi gerçek evren gibi gösterme.

## Kilitler

- Evren: BIST 100 (aylık güncel endeks)
- Finansallar: as-reported; CPI deflasyonu TMS 29 değildir
- Kalite skoru ≠ güvenlik marjı
- Çalışma yeri: bu PC, yerel dosya
- Faz 1–4: LLM hesap motoru yok
- Emir: yok

## Kurulum

```bash
cd bist_via
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python db/init_db.py
.venv/bin/python scripts/ingest.py faz2 --xu100
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/score.py
```

`data/bist_via.db` gitignore’dadır.

## Raporlar

- Faz 1: `FAZ1_RAPOR.md`
- Faz 2: `FAZ2_RAPOR.md`
- Faz 3: `FAZ3_RAPOR.md`
- Faz 4: `FAZ4_RAPOR.md`
