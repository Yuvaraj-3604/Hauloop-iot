@echo off
REM Reads a device connected by USB serial.
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -c "import serial" 2>nul || ".venv\Scripts\pip.exe" install -q pyserial
".venv\Scripts\python.exe" -m devices.generic_capture.serial_sniff
echo.
set /p PORT=Type the COM port (example COM7): 
".venv\Scripts\python.exe" -m devices.generic_capture.serial_sniff %PORT%
pause
