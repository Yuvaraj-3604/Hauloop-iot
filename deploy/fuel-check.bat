@echo off
REM Quick check of the GPS tracker + fuel sensor data, writes deploy\fuel-check.txt
cd /d "%~dp0"
set SERVER=frappe@164.52.215.82
(
echo ===== %date% %time%
ssh %SERVER% "curl -s -m 15 http://127.0.0.1:18000/iot/teltonika/live?imei=868618083943613"
echo.
echo ===== data store
ssh %SERVER% "curl -s -m 10 http://127.0.0.1:18000/iot/store/status; echo; ~/hauloop-iot/backend/.venv/bin/pip show pymongo psycopg2-binary 2>&1 | grep -e Name: -e Version: -e WARNING"
echo ----- camstream
ssh %SERVER% "curl -s -m 25 'http://127.0.0.1:18000/iot/jimi/stream?imei=864993061069051&channel=0' | cut -c1-600; echo; curl -s -m 25 'http://127.0.0.1:18000/iot/jimi/live-url?imei=864993061069051' | cut -c1-600; echo; grep -i -E 'stream|live|jimi' ~/hauloop-iot/logs/backend.log | tail -n 8 | cut -c1-300"
echo.
echo ----- elock
ssh %SERVER% "curl -s -m 10 'http://127.0.0.1:18000/api/method/cargoa_transport.api.timescale_telemetry.get_elock_status?objectno=TN09BY7788' | cut -c1-600; echo; curl -s -m 10 'http://127.0.0.1:18000/api/method/cargoa_transport.api.timescale_telemetry.get_elock_status?objectno=TN38AX4521'; echo; curl -s -m 10 'http://127.0.0.1:18000/api/method/cargoa_transport.api.timescale_telemetry.get_elock_events?objectno=TN09BY7788&limit=2' | cut -c1-500"
echo.
echo ----- intervals
ssh %SERVER% "echo aW1wb3J0IGpzb24sdXJsbGliLnJlcXVlc3QKcj1qc29uLmxvYWQodXJsbGliLnJlcXVlc3QudXJsb3BlbignaHR0cDovLzEyNy4wLjAuMToxODAwMC9pb3Qvc3RvcmUvdGVsZW1ldHJ5P2ltZWk9ODY4NjE4MDgzOTQzNjEzJmxpbWl0PTgwJyx0aW1lb3V0PTE1KSlbJ3Jvd3MnXQpyPVt4IGZvciB4IGluIHIgaWYgeC5nZXQoJ2NvbGxlY3Rpb24nKT09J2dwc19kYXRhJ10KZm9yIHggaW4gcjoKICAgIGQ9eFsnZGF0YSddOyBwcmludCh4Wyd0cyddLCAnaWduJyxkLmdldCgnaWduaXRpb24nKSwnbW92JyxkLmdldCgnbW92ZW1lbnQnKSwnZXZ0JyxkLmdldCgnZXZlbnRfaW8nKSwncHJpJyxkLmdldCgncHJpb3JpdHknKSwnY29kZWMnLGQuZ2V0KCdjb2RlYycpKQo= | base64 -d | python3"
echo.
echo.
echo ===== cam status
ssh %SERVER% "curl -s -m 10 http://127.0.0.1:18000/iot/jimi/cam-status?imei=864993061069051"
echo.
echo ===== notifications
ssh %SERVER% "curl -s -m 10 http://127.0.0.1:18000/iot/dash/notifications/count; echo; curl -s -m 10 \"http://127.0.0.1:18000/iot/dash/notifications?limit=3\""
echo.
ssh %SERVER% "curl -s -m 10 http://127.0.0.1:18000/iot/teltonika/tpms"
echo.
ssh %SERVER% "curl -s -m 10 \"http://127.0.0.1:18000/api/method/cargoa_transport.api.timescale_telemetry.get_live_telemetry?vehicle_id=TN09BY7788\""
echo.
ssh %SERVER% "grep -i -A3 traceback ~/hauloop-iot/logs/backend.log | tail -n 20"
) > fuel-check.txt 2>&1
