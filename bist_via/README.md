# BIST-VIA (Faz 5)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 5:** hisse başı AL / BEKLE / SAT / İZLE / REDDET. Kalite ve MOS ayrı eşik. Emir yok.

**Yok:** otomatik emir, portföy dağılımı, LLM hesap motoru, tam TMS 29, örnek veriyi gerçek evren gibi gösterme.

## Kilitler

- Evren: BIST 100
- Kalite skoru ≠ güvenlik marjı
- SAT: alım yapılmasın; elde varsa sat (A2)
- Nihai karar: kullanıcı
- Çalışma yeri: bu PC
- Faz 1–5: LLM hesap motoru yok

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
.venv/bin/python scripts/decide.py
```

`data/bist_via.db` gitignore’dadır. Karar listesi: `reporting/karar.md`.

## Raporlar

- Faz 1–4: `FAZ1_RAPOR.md` … `FAZ4_RAPOR.md`
- Faz 5: `FAZ5_RAPOR.md`
