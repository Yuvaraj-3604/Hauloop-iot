"""Start everything in one process:
   FastAPI (REST/WS) + TCP ingestion servers + device simulator + offline watchdog + bridge.

   python main.py
"""
import asyncio
import os
import sys
import traceback
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

import config
from alerts.engine import offline_watchdog
from api.app import app
from bridge.mqtt_bridge import bridge
from ingest.server import start_all
from simulator import sim


def _log_task_error(task: asyncio.Task):
    if not task.cancelled() and task.exception():
        print(f"[task] {task.get_name()} crashed:")
        traceback.print_exception(task.exception())


@asynccontextmanager
async def lifespan(_app):
    servers = await start_all()
    from devices.generic_capture import capture
    servers.append(await capture.start())
    from devices.teltonika_gps.sms import restore_all as _restore_trackers
    _restore_trackers()
    from devices.gsm_modem import modem as _modem
    _modem.start()                     # automatic SMS (USB GSM modem) - idle until enabled on Device Capture
    from devices.jimi_dashcam import cloud as _jimi
    _jimi.start()                      # dashcam via Tracksolid Pro API (read only) - off unless JIMI_* env is set
    from store import tsstore
    tsstore.start()                    # raw + decoded data to MongoDB (demo) / TimescaleDB (production) - off unless DATA_STORE_URL
    from devices.elock_t98e.sms import poller as sms_poller
    asyncio.create_task(sms_poller())
    bridge.start()
    tasks = [asyncio.create_task(offline_watchdog(), name="offline_watchdog")]
    if config.RUN_SIMULATOR:
        sim.seed_history()
        tasks.append(asyncio.create_task(sim.run(), name="simulator"))
    else:
        print("[sim] disabled - waiting for real devices")
    for t in tasks:
        t.add_done_callback(_log_task_error)
    print(f"[api] http://localhost:{config.API_PORT}  (docs: http://localhost:{config.API_PORT}/docs)")
    yield
    for t in tasks:
        t.cancel()
    for s in servers:
        s.close()


app.router.lifespan_context = lifespan

if __name__ == "__main__":
    uvicorn.run(app, host=config.API_HOST, port=config.API_PORT, log_level="info")
