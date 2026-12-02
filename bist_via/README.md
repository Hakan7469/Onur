# BIST-VIA (Faz 2)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 2:** canlı XU100 evreni + as-reported finansallar + düzeltilmiş fiyat SQLite’ta.

**Yok:** değerleme, AL/BEKLE/SAT/İZLE/REDDET motoru, otomatik emir, LLM, TMS 29 düzeltmesi, örnek veriyi gerçek evren gibi gösterme.

## Kilitler

- Evren: BIST 100 (aylık güncel endeks)
- Finansallar: as-reported
- Fiyat: düzeltilmiş kapanış zorunlu (kaynak gerçekten veriyorsa)
- Çalışma yeri: bu PC, yerel dosya
- Faz 1–2: LLM yok
- Emir: yok

## Kurulum ve ingest

```bash
cd bist_via
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # EVDS_API_KEY yalnız bu PC; chate yapıştırma
.venv/bin/python db/init_db.py
.venv/bin/python scripts/ingest.py faz2          # evren + E2 beşli
.venv/bin/python scripts/ingest.py faz2 --xu100  # tam XU100
.venv/bin/python scripts/ingest.py summary
```

`data/bist_via.db` gitignore’dadır.

## Raporlar

- Faz 1: `FAZ1_RAPOR.md`
- Faz 2: `FAZ2_RAPOR.md`
