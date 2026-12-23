@echo off
chcp 65001 >nul
cd /d "%~dp0"
title motnghin
set PYTHONUTF8=1
set "PY=%LocalAppData%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"
if not exist .env copy .env.example .env >nul
"%PY%" -m pip install -q -r backend\requirements.txt || echo [CANH BAO] Cai thu vien that bai, Auto Bank Vietcombank co the khong chay. Chay: pip install cryptography pillow ddddocr
echo ====================================================
echo   motnghin dang chay: http://localhost:8090
echo   Quan tri: http://localhost:8090/#/admin
echo ====================================================
set DEV_RELOAD=1
"%PY%" backend\server.py
pause
