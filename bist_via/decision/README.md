# decision/

Faz 5: hisse başı **AL / BEKLE / SAT / İZLE / REDDET**.

- Kalite skoru ve MOS ayrı eşik; ortalamaları alınmaz.
- SAT (A2): alım yapılmasın; elde varsa sat.
- Nihai karar kullanıcıda. Emir yok.
- Eksik veri AL üretmez (İZLE/REDDET).

```bash
.venv/bin/python scripts/decide.py
.venv/bin/python scripts/decide.py --test
```

Çıktı: `reporting/karar.md`, `reporting/karar.html` (yazdır → PDF).
