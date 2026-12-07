#!/usr/bin/env bash
APP="$HOME/hauloop-iot"
if pgrep -f "$APP/backend/main.py" >/dev/null; then echo "already running"; exit 0; fi
set -a; source "$APP/deploy/server.env"; [ -f "$APP/deploy/secrets.env" ] && source "$APP/deploy/secrets.env"; set +a
cd "$APP/backend"
nohup .venv/bin/python "$APP/backend/main.py" >> "$APP/logs/backend.log" 2>&1 &
sleep 4
"$APP/deploy/status.sh"
