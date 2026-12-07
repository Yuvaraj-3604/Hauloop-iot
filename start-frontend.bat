@echo off
cd /d "%~dp0frontend"
call npm install --no-audit --no-fund
call npm run dev
pause
