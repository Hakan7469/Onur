# BIST-VIA (Faz 6)

Kişisel BIST 100 değer-yatırımı araştırma iskeleti. Onur trading kokpitine bağlı değil.

**Kullanım:** yalnızca bu bilgisayarda, kişisel analiz. Ticari ürün, barındırılan servis veya veri yeniden dağıtımı yok. `.env` ve SQLite bu makinede kalır.

**Faz 6:** kâğıt üzeri dengeli portföy (D2). Emir yok. D1/D3/D4 CLI varsayılanı.

**Yok:** otomatik emir, LLM hesap motoru, tam TMS 29, örnek veriyi gerçek evren gibi gösterme.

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
```

Karar: `reporting/karar.md`. Portföy: `reporting/portfoy.md`.

## Raporlar

`FAZ1_RAPOR.md` … `FAZ6_RAPOR.md`
