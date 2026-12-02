# BIST-VIA Faz 7 raporu

Tarih: 2 Aralık 2026, Europe/Istanbul.  
Kapsam: aylık izleme (E1 + B1). Mimari sıranın son halkası.  
Yok: otomatik emir, uydurma ay farkı, broker senkronu.  
Kod: `/workspace/bist_via/`. Kopya: store `docs/faz7-rapor.md`.  
Liste: `reporting/izleme.md` + `reporting/izleme.html`.

**Kullanım:** kişisel, bu PC.

## Ne kuruldu

| Parça | Sonuç |
|-------|--------|
| `followup_run` | 2 kayıt: id=1 **baseline**, id=2 **monthly** |
| XU100 canlı CSV | 100 bileşen, as_of **2026-12-02** (B1) |
| Bugünkü uyarı | 8 kâğıt hisse hâlâ AL ve endekste |
| MoM fark | giren/çıkan/karar/portföy/mali yıl **hepsi boş** (aynı gün, uydurma yok) |
| schema_version | 7 |

Fark motoru ikinci çalıştırmada doldu; hareket olmadığı için listeler `_yok_`. Bu doğru.

## Uyarı türleri (gelecek ay)

- XU100 giren / çıkan (çıkan düşer, B1)
- Karar değişimi (ör. AL→SAT → A2 alma / elde varsa sat)
- Portföye eklenen / çıkan
- Yeni mali yıl (E1 tablo yenileme sinyali)
- Holding XU100 dışı veya SAT/REDDET (geçmiş gerekmez)

## Nasıl

```bash
cd bist_via
.venv/bin/python scripts/monthly.py
.venv/bin/python scripts/monthly.py --live-universe --live-kap --live-holding-prices --recompute
```

`--live-holding-prices` yalnız kâğıt 8 isim; 100 hisse finansalı her ay zorlanmaz. Yeni tablo için `--recompute` (analyze ayrı, E1).

Fiyat ingest artık `skip_existing=False` ile holding yenileyebilir (Faz 2 varsayılanı skip durur).

## Bilinçli sınırlar

- Emir yok. İzleme kâğıt portföy + araştırma DB.
- İlk gerçek MoM ancak bir sonraki ay/endeks veya karar değişince dolu görünür.
- Tam XU100 fiyat/finans her ay varsayılan değil (uzun; `--recompute` + ingest ayrı).
- LLM yok. CPI ≠ TMS 29.

## Mimari sıra (1–7)

Altyapı → DB → analiz → Buffett–Graham → karar → portföy → **izleme**. Hepsi `bist_via/` altında; Onur’a dokunulmadı.

## Lisans

Kişisel, bu PC. BIST CSV yerel kullanım. Yeniden yayın yok.
