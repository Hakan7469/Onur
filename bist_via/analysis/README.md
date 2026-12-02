# analysis/

Faz 3: as-reported tablolardan **nominal** oranlar ve (CPI varsa) **reel büyüme**.

- TMS 29 tam tablo yeniden yazımı yok; CPI deflasyonu onun yerine geçmez.
- Kalite skoru, Graham sayısı, güvenlik marjı, AL/SAT yok (Faz 4–5).
- Eksik kalem `data_quality` bayrağı; fırsat diye sunulmaz.

```bash
.venv/bin/python scripts/analyze.py        # XU100
.venv/bin/python scripts/analyze.py --test # E2 beşli
```
