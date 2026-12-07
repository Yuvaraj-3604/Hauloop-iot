@echo off
REM Connect to the lock Nordic UART and send / receive bytes (debug).
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -c "import bleak" 2>nul || ".venv\Scripts\pip.exe" install -q bleak
set MAC=E4:3F:D4:1A:83:00
set /p MAC=Lock MAC address [E4:3F:D4:1A:83:00]: 
".venv\Scripts\python.exe" -m devices.elock_t98e.ble_bridge %MAC%
pause
