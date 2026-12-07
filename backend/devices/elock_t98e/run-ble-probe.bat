@echo off
REM Sends READ-ONLY query commands over Bluetooth (debug).
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -c "import bleak" 2>nul || ".venv\Scripts\pip.exe" install -q bleak
".venv\Scripts\python.exe" -m devices.elock_t98e.ble_probe
pause
