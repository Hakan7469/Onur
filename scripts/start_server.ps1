# Start Onur research cockpit on port 8005
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$server = Join-Path $root 'server.py'

if (-not (Test-Path -LiteralPath $server)) {
    throw "server.py not found: $server"
}

$old = Get-NetTCPConnection -LocalPort 8005 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty OwningProcess
if ($old) {
    Stop-Process -Id $old -Force
    Start-Sleep -Seconds 1
}

$p = Start-Process -FilePath 'python' -ArgumentList @($server, '--serve') -WorkingDirectory $root -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 3
(Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8005/api/health' -TimeoutSec 10).Content
"PID=$($p.Id)"
