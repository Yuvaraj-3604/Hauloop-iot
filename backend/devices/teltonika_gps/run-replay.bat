@echo off
REM Sends the FMC920 sample payload to our TCP server (port 5027) every 5 s,
REM ignition ON 3 records / OFF 3 records - same as the yellow wire going on/off.
REM Start start-all.bat first, then open Device Capture -> "GPS tracker - live data".
cd /d %~dp0\..\..
.venv\Scripts\python.exe -m devices.teltonika_gps.replay_tracker --ignition toggle --every 5 %*
pause
