# Onur — Trading Research Cockpit

Codex transfer paketinden (`D:\200`) temizlenmiş bağımsız geliştirme hattı.

## Güvenlik (sabit)

```text
REPLAY_REVIEW_READY = NO
EXECUTION = NO
LIVE_ORDER = NO
AUTHORIZATION = 0%
real_order_will_be_sent = false
/api/run field count = 99 (korunmalı)
```

Research/backtest çıktıları proof veya live yetkisi vermez.

## Baseline SHA256

```text
10F29C7E079C92ACAEB90C6D8B738102C2A12D2D8B7B974101E4A10A053C9BC0
```

Dosya: `server.py` (kaynak: `CANONICAL_FAZ255_STABLE_INSTITUTIONAL_BASELINE_20260514_222408.py`)

## Kurulum

```powershell
cd D:\Onur
python server.py --serve
```

Kokpit: http://127.0.0.1:8005/#mainWorkspaceTradingReport

## Doğrulama

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_server.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\validate.ps1
```

## Yapı

```text
Onur/
├── server.py          # Ana uygulama (tek dosya baseline)
├── docs/              # Güvenlik ve doğrulama
├── scripts/           # Başlatma ve kontrol
└── README.md
```

## Geliştirme notları

- İlk hedef: P0 verimlilik (response compaction, gzip, cache)
- Monolit modüllere aşamalı bölünecek
- Her değişiklik öncesi güvenlik checklist çalıştırılmalı
