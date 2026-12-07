# Deploy to the dev server (164.52.215.82)

Installs only into `/home/frappe/hauloop-iot`. `frappe-bench`, `hauloop-build`, databases, nginx, supervisor: **not touched**.
No sudo. Own Python venv, own SQLite file, own ports (see `server.env`), own process.

## Deploy / update (from your Windows laptop)
Double-click `deploy\deploy-to-server.bat`. It packs `backend` + `deploy`, copies them with `scp`, and runs `install.sh` on the server
(same SSH login you use: `ssh frappe@164.52.215.82`). First time it also copies your local onboarding database.
`install.sh` stops if any of our ports is already used by something else (nothing is changed then).

## Ports (server.env)
| What | Port |
|---|---|
| API for the web app | 18000 |
| Teltonika FMC920 (TCP) | **15027** |
| Italon / TPMS / CAN / JT808 / e-lock / raw capture | 15030 / 15031 / 15032 / 16808 / 15041 / 15050 |

## On the server
```
~/hauloop-iot/deploy/status.sh     # running? API answering? ports
~/hauloop-iot/deploy/stop.sh       # stop only our process
~/hauloop-iot/deploy/start.sh
tail -f ~/hauloop-iot/logs/backend.log
```
Auto-start after a server reboot is OFF (`AUTOSTART=0` in server.env) - it would add a line to the frappe user's crontab, outside our folder. After a reboot run `~/hauloop-iot/deploy/start.sh`.

## Frontend: which server
`frontend/server.config.json` → `"active": "local" | "dev" | "production"`, paste the production URL there, restart `start-frontend.bat`.
The BLE e-lock script (`elock-live.bat`) follows the same switch.

## Tracker -> server
Device Capture → Commands → "Point second server to our TCP (duplicate)" is already filled with `164.52.215.82` / `15027`.
Send that SMS text to the tracker SIM. Main AWS server is not changed.
