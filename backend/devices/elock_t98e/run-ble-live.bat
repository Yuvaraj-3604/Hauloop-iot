@echo off
REM T98E live status over Bluetooth -> app. Start the backend first. Disconnect nRF Connect on the phone.
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -c "import bleak" 2>nul || ".venv\Scripts\pip.exe" install -q bleak
".venv\Scripts\python.exe" -m devices.elock_t98e.ble_live %*
pause
