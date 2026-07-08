# Quick safety validation for Onur repo
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$server = Join-Path $root 'server.py'

Write-Output '=== SHA256 ==='
Get-FileHash -Algorithm SHA256 -LiteralPath $server | Format-List

Write-Output '=== Health ==='
try {
    $h = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8005/api/health' -TimeoutSec 5
    Write-Output "status=$($h.StatusCode)"
    Write-Output $h.Content
} catch {
    Write-Output "health_error=$($_.Exception.Message)"
}

Write-Output '=== Order path scan ==='
Select-String -LiteralPath $server -Pattern 'POST /api/v3/order|DELETE /api/v3/order|POST /fapi/v1/order|DELETE /fapi/v1/order|new WebSocket|new EventSource|create_order|futures_create_order'
