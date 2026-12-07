@echo off
REM Assigns the Jimi JC261 dashcam to TN09BY7788 on the dev server (our app only). Writes deploy\cam-onboard.txt
cd /d "%~dp0"
(
ssh frappe@164.52.215.82 "curl -s -X POST -H 'content-type: application/json' -d '{\"imei\":\"864993061069051\",\"device_type_key\":\"cam\",\"vehicle\":\"TN09BY7788\"}' http://127.0.0.1:18000/iot/fleeta/devices"
echo.
) > cam-onboard.txt 2>&1
exit
