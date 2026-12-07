#!/usr/bin/env bash
# Hauloop IoT - install / update in ~/hauloop-iot ONLY. Touches nothing else (no sudo, no Frappe, no system packages).
set -e
APP="$HOME/hauloop-iot"
PKG="$HOME/hauloop-iot-server.tar.gz"
cd "$HOME"
[ -f "$PKG" ] || { echo "missing $PKG"; exit 1; }

# 1) our ports must be free (if a port is used by something else we STOP - nothing is changed)
source <(grep -E '^[A-Z_]+=' "$APP/deploy/server.env" 2>/dev/null || tar -xzOf "$PKG" deploy/server.env | grep -E '^[A-Z_]+=')
OURS=$(pgrep -f "$APP/backend/main.py" || true)
for p in $API_PORT $PORT_TELTONIKA $PORT_ITALON_LLS $PORT_TPMS $PORT_CAN $PORT_JT808 $PORT_ELOCK $PORT_CAPTURE; do
  if (ss -tln 2>/dev/null || netstat -tln 2>/dev/null) | awk '{print $4}' | grep -qE "[:.]$p\$"; then
    if [ -z "$OURS" ]; then echo "PORT $p is already used by another program. Change it in deploy/server.env and run again."; exit 1; fi
  fi
done

# 2) stop our old copy (only our own process)
[ -x "$APP/deploy/stop.sh" ] && "$APP/deploy/stop.sh" || true

# 3) unpack; keep our data folder (database, settings)
mkdir -p "$APP"
tar -xzf "$PKG" -C "$APP"
mkdir -p "$APP/backend/data" "$APP/logs"
if [ -f "$HOME/hauloop-iot-seed.db" ] && [ ! -f "$APP/backend/data/hauloop_iot.db" ]; then
  mv "$HOME/hauloop-iot-seed.db" "$APP/backend/data/hauloop_iot.db"; echo "copied your devices/onboarding database"
fi
rm -f "$HOME/hauloop-iot-seed.db"

# 4) own python environment inside our folder
cd "$APP/backend"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv 2>/dev/null || { python3 -m pip install --user -q virtualenv && python3 -m virtualenv .venv; }
fi
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
chmod +x "$APP"/deploy/*.sh

# 5) start. Auto-start after reboot is OFF by default (it would add a line to this user's crontab, outside our folder).
#    Turn on only if approved: AUTOSTART=1 in deploy/server.env
if [ "${AUTOSTART:-0}" = "1" ] && command -v crontab >/dev/null; then
  ( crontab -l 2>/dev/null | grep -v 'hauloop-iot/deploy/start.sh' ; echo "@reboot $APP/deploy/start.sh" ) | crontab - || true
fi
"$APP/deploy/start.sh"
rm -f "$PKG"
