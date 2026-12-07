@echo off
REM Vehicle odometer -> 0 on the dev server (tracker counter / production not changed). Writes deploy\odometer-reset.txt
cd /d "%~dp0"
ssh frappe@164.52.215.82 "curl -s -X POST -H 'content-type: application/json' -d '{\"imei\":\"868618083943613\"}' http://127.0.0.1:18000/iot/teltonika/odometer-reset" > odometer-reset.txt 2>&1
exit
