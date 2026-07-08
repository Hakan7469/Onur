# Validation Checklist

## 1. SHA

```powershell
Get-FileHash -Algorithm SHA256 .\server.py
```

## 2. Server health

```powershell
Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8005/api/health' -TimeoutSec 5
```

## 3. `/api/run` schema (99 keys)

```powershell
Add-Type -AssemblyName System.Web.Extensions
$ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$ser.MaxJsonLength = 134217728
foreach($tf in @('3m','15m')){
  $txt=(Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:8005/api/run?symbol=SOLUSDT&tf=$tf" -TimeoutSec 180).Content
  $j=$ser.DeserializeObject($txt)
  "$tf keys=$($j.Keys.Count) real_order=$($j['real_order_will_be_sent'])"
}
```

Beklenen: `keys = 99`, `real_order_will_be_sent = false`

## 4. Order path scan

```powershell
Select-String -LiteralPath .\server.py -Pattern 'POST /api/v3/order|DELETE /api/v3/order|POST /fapi/v1/order|DELETE /fapi/v1/order|new WebSocket|new EventSource|create_order|futures_create_order'
```

Beklenen: gerçek aktif order send kanıtı yok.

## 5. Kokpit

http://127.0.0.1:8005/#mainWorkspaceTradingReport
