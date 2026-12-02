@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0BIST-VIA.html" (
  start "" "%~dp0BIST-VIA.html"
) else (
  echo BIST-VIA.html bu klasorde yok.
  pause
)
