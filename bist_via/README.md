# BIST-VIA (Faz 3)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 3:** as-reported tablolardan nominal oranlar + (CPI varsa) reel büyüme + `data_quality` bayrakları.

**Yok:** Buffett–Graham skor, güvenlik marjı, AL/BEKLE/SAT/İZLE/REDDET, otomatik emir, LLM hesap motoru, tam TMS 29 tablo yeniden yazımı, örnek veriyi gerçek evren gibi gösterme.

## Kilitler

- Evren: BIST 100 (aylık güncel endeks)
- Finansallar: as-reported saklanır; CPI deflasyonu analiz katmanında ve TMS 29 değildir
- Fiyat: düzeltilmiş kapanış (Faz 2)
- Çalışma yeri: bu PC, yerel dosya
- Faz 1–3: LLM hesap motoru yok
- Emir: yok

## Kurulum, ingest, analiz

```bash
cd bist_via
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # EVDS_API_KEY yalnız bu PC; chate yapıştırma
.venv/bin/python db/init_db.py
.venv/bin/python scripts/ingest.py faz2 --xu100
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/ingest.py summary
```

`data/bist_via.db` gitignore’dadır.

## Raporlar

- Faz 1: `FAZ1_RAPOR.md`
- Faz 2: `FAZ2_RAPOR.md`
- Faz 3: `FAZ3_RAPOR.md`
