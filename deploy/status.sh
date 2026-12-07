#!/usr/bin/env bash
APP="$HOME/hauloop-iot"
source "$APP/deploy/server.env"
if pgrep -f "$APP/backend/main.py" >/dev/null; then echo "Hauloop IoT: RUNNING (pid $(pgrep -f "$APP/backend/main.py" | head -1))"; else echo "Hauloop IoT: STOPPED"; fi
echo "API      http://$PUBLIC_HOST:$API_PORT     -> $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$API_PORT/iot/storage)"
echo "Tracker  TCP $PUBLIC_HOST:$PORT_TELTONIKA (Teltonika)"
(ss -tln 2>/dev/null || netstat -tln 2>/dev/null) | grep -E ":($API_PORT|$PORT_TELTONIKA)\b" || true
echo "log: tail -f $APP/logs/backend.log"
