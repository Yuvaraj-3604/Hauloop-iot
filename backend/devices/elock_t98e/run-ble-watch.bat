@echo off
REM Watch the lock broadcast (battery / status bits) without connecting.
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -c "import bleak" 2>nul || ".venv\Scripts\pip.exe" install -q bleak
".venv\Scripts\python.exe" -m devices.elock_t98e.ble_bridge E4:3F:D4:1A:83:00 --adv
pause
