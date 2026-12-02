@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0reporting\BIST-VIA.html" (
  start "" "%~dp0reporting\BIST-VIA.html"
  exit /b 0
)
if exist "%~dp0BIST-VIA.html" (
  start "" "%~dp0BIST-VIA.html"
  exit /b 0
)
echo BIST-VIA.html bulunamadi. reporting klasorune bak.
pause
