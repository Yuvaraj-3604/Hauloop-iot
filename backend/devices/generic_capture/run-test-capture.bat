@echo off
REM Sends fake JT808 / GT06 / text packets to port 5050. Start the backend first.
cd /d "%~dp0..\.."
".venv\Scripts\python.exe" -m devices.generic_capture.test_capture
pause
