@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Day motnghin len GitHub
set "REPO=https://github.com/toan704/motnghin-seller.git"
where git >nul 2>nul
if errorlevel 1 (
  echo Chua co Git. Tai o https://git-scm.com/download/win roi chay lai file nay.
  pause
  exit /b 1
)
if not exist .git git init -b main
git config user.name >nul 2>nul || git config user.name "toan704"
git config user.email >nul 2>nul || git config user.email "toan704@users.noreply.github.com"
git remote get-url origin >nul 2>nul || git remote add origin %REPO%
git add -A
git ls-files | findstr /r /c:"^\.env$" /c:"^data/" /c:"\.db$" >nul
if not errorlevel 1 (
  echo DUNG LAI: thay .env hoac du lieu khach trong danh sach gui len. Chua day gi ca.
  git reset >nul
  pause
  exit /b 1
)
git diff --cached --quiet && echo Khong co thay doi moi. || git commit -q -m "Cap nhat %date% %time:~0,5%"
git branch -M main
echo Dang day len %REPO%
echo Neu hien cua so dang nhap, chon Sign in with your browser.
git push -u origin main
if errorlevel 1 ( echo CHUA DAY DUOC, xem loi o tren. ) else ( echo XONG. Mo https://github.com/toan704/motnghin-seller de xem. )
pause
