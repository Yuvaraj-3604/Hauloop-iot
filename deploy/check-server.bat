@echo off
REM Checks the dev server and writes deploy\server-check.txt (read by Claude)
cd /d "%~dp0"
set SERVER=frappe@164.52.215.82
(
echo ===== %date% %time%
echo ===== status
ssh %SERVER% "~/hauloop-iot/deploy/status.sh"
echo ===== tracker TCP connections on 15027
ssh %SERVER% "ss -tn | grep :15027 || echo none"
echo ===== backend log without browser requests
ssh %SERVER% "grep -v ' HTTP/1.1' ~/hauloop-iot/logs/backend.log | tail -n 40"
echo ===== live tracker data
ssh %SERVER% "curl -s http://127.0.0.1:18000/iot/teltonika/live?imei=868618083943613"
echo.
echo ===== jimi dashcam
ssh %SERVER% "curl -s http://127.0.0.1:18000/iot/jimi/devices"
echo.
echo ===== cam status
ssh %SERVER% "curl -s http://127.0.0.1:18000/api/method/cargoa_transport.api.timescale_telemetry.get_cam_gps_status?vehicle_id=TN09BY7788"
echo.
echo ===== cam live url
ssh %SERVER% "curl -s http://127.0.0.1:18000/iot/jimi/live-url?imei=864993061069051"
echo.
echo ===== stream ch0
ssh %SERVER% "curl -s -w ' TIME=%%{time_total}s' 'http://127.0.0.1:18000/iot/jimi/stream?imei=864993061069051&channel=0'"
echo.
echo ===== stream ch1
ssh %SERVER% "curl -s -w ' TIME=%%{time_total}s' 'http://127.0.0.1:18000/iot/jimi/stream?imei=864993061069051&channel=1'"
echo.
echo ===== cam alarms raw
ssh %SERVER% "curl -s 'http://127.0.0.1:18000/iot/jimi/alarms?imei=864993061069051&hours=1'"
echo.
echo ===== jimi errors
ssh %SERVER% "curl -s http://127.0.0.1:18000/iot/jimi/status; echo; grep -i 'jimi\]' ~/hauloop-iot/logs/backend.log | tail -n 8"
echo.
echo ===== app popups
ssh %SERVER% "curl -s 'http://127.0.0.1:18000/iot/real/alarms?after=0'"
echo.
) > server-check.txt 2>&1
exit
