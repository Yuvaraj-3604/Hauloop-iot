@echo off
REM Daily use: T98E e-lock live status over Bluetooth (run start-all first). Same as backend\devices\elock_t98e\run-ble-live.bat
cd /d "%~dp0backend"
".venv\Scripts\python.exe" -c "import bleak" 2>nul || ".venv\Scripts\pip.exe" install -q bleak
".venv\Scripts\python.exe" -m devices.elock_t98e.ble_live
pause
