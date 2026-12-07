@echo off
REM Re-adds the FMC920 GPS tracker on the dev server and lists real devices. Writes deploy\gps-onboard.txt
cd /d "%~dp0"
(
ssh frappe@164.52.215.82 "curl -s -X POST -H 'content-type: application/json' -d '{\"imei\":\"868618083943613\",\"device_type_key\":\"gps\",\"vehicle\":\"TN09BY7788\"}' http://127.0.0.1:18000/iot/fleeta/devices"
echo.
ssh frappe@164.52.215.82 "curl -s http://127.0.0.1:18000/iot/teltonika/real-devices; echo; curl -s http://127.0.0.1:18000/iot/jimi/status"
echo.
) > gps-onboard.txt 2>&1
exit
