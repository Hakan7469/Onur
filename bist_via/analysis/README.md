# analysis/

Faz 3: as-reported tablolardan **nominal** oranlar ve (CPI varsa) **reel büyüme**.

Faz 4: Buffett–Graham **kalite skoru** ve **güvenlik marjı (MOS)** ayrı kolonlarda.
Birleşik alım skoru yok. AL/SAT yok.

- TMS 29 tam tablo yeniden yazımı yok; CPI deflasyonu onun yerine geçmez.
- Hisse adedi: ödenmiş sermaye, 1 TL nominal varsayımı (bayraklı).
- Graham 22.5 BIST için kalibre edilmedi.

```bash
.venv/bin/python scripts/analyze.py        # XU100 oranlar
.venv/bin/python scripts/score.py          # kalite + MOS
.venv/bin/python scripts/score.py --test   # E2 beşli
```
