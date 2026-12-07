@echo off
REM Fake USB GSM modem for testing Automatic SMS without hardware.
REM Then in Device Capture choose port socket://127.0.0.1:7777 and Save ^& start.
cd /d %~dp0\..\..
.venv\Scripts\python.exe -m devices.gsm_modem.fake_modem --flip 3
pause
