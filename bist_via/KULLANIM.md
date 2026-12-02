# BIST-VIA — bu PC’de kullanım

Kişisel, yalnız bu bilgisayar. **Emir yok.** Nihai karar sende.

Kilit sıra (1–7) yazıldı. Yeni faz yok. D1 sermaye / D3 hisse sayısı / D4 nakit CLI ile değişir, kilit değil.

## İlk kurulum (bir kez)

```bash
cd bist_via
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# EVDS_API_KEY yalnız .env içine; chate yapıştırma
.venv/bin/python db/init_db.py
.venv/bin/python scripts/ingest.py faz2 --xu100
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/score.py
.venv/bin/python scripts/decide.py
.venv/bin/python scripts/portfolio.py
```

## Her ay (E1)

```bash
cd bist_via
.venv/bin/python scripts/monthly.py --aylik
```

Bu komut: güncel XU100, KAP özet, kâğıt 8 hissenin fiyatı ve finansalı, oran/CPI, skor, AL/BEKLE/SAT, dengeli kâğıt portföy, izleme farkı.

100 hissenin tüm finans tarihi her ay çekilmez. Tüm XU100’ü yenilemek için:

```bash
.venv/bin/python scripts/ingest.py financials --xu100 --refresh
.venv/bin/python scripts/ingest.py prices --xu100 --refresh
.venv/bin/python scripts/monthly.py --aylik
```

## Ne okunur (Windows: çift tıkla)

Asıl ekran: **`reporting/BIST-VIA.html`** veya kökteki **`BIST-VIA-Ac.bat`**.
GitHub sayfası kod gösterir; dosyayı indirip kendi PC’de aç.

| Dosya | Ne olur |
|-------|---------|
| `reporting/BIST-VIA.html` | Arayüz (Edge/Chrome) |
| `BIST-VIA-Ac.bat` | Aynı arayüzü açar |
| `reporting/BIST-VIA-Rapor.xlsx` | Excel tablosu |
| `reporting/OKU.txt` | kısa tarif |

Örnek sermayeyi değiştirmek: `scripts/portfolio.py --capital 500000`

BIST bülten kısa unvanı KAP uzun adı ezmez; `HAYAT EMEK` sigorta ailesi olarak kalır.

## Yapılmaz

- Otomatik emir
- 29 AL’yi toptan almak
- CPI reel büyümeyi TMS 29 sanmak
- EVDS anahtarını sohbete yazmak
- Onur kokpitine BIST-VIA kodu karıştırmak
