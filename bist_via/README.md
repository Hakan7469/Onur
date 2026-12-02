# BIST-VIA (Faz 7)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 7:** aylık izleme (XU100 giren/çıkan, karar/portföy farkı). Emir yok.

Mimari sıra 1–7 bu dizinde tamamlandı.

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
.venv/bin/python scripts/portfolio.py
.venv/bin/python scripts/monthly.py --aylik
```

Aylık: `KULLANIM.md`. İzleme: `reporting/izleme.md`. Raporlar: `FAZ1_RAPOR.md` … `FAZ7_RAPOR.md`.
