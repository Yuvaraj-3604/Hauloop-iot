@echo off
REM Sets the e-lock SIM number for SMS (GPS query) on the dev server, writes deploy\elock-number.txt
cd /d "%~dp0"
set SERVER=frappe@164.52.215.82
(
echo ===== %date% %time%
ssh %SERVER% "curl -s -m 10 -X POST -H Content-Type:application/json -d '{\"lock_number\":\"8925453045\"}' http://127.0.0.1:18000/iot/sms/config"
) > elock-number.txt 2>&1
