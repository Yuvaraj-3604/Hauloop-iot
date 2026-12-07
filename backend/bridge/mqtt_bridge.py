"""Production bridge: forward normalized events to the existing MQTT production system.

OFF by default (BRIDGE_ENABLED=0). Safe rollout controls:
  * BRIDGE_VEHICLE_ALLOWLIST  only these vehicles are forwarded (empty = all)
  * BRIDGE_ALLOW_SIMULATOR=0  simulator data never reaches production
  * outbox + retry: messages are queued and retried until the broker accepts them
The payload transformer (to_production_payload) is where the production team's
expected JSON format is mapped. Update it once they share topic + payload samples.
"""
import json
import queue
import threading
import time

import config
from store import state


def to_production_payload(evt: dict) -> dict:
    """Map our normalized event to the production MQTT payload. TODO: align with production samples."""
    return {"vehicle_no": evt["vehicle_id"], "type": evt["device_type"], "timestamp": evt["ts"], "data": evt["data"]}


class Bridge:
    def __init__(self):
        self.outbox: queue.Queue = queue.Queue(maxsize=50000)
        self.pushed = self.failed = self.skipped = 0
        self.client = None
        self.connected = False

    def start(self):
        if not config.BRIDGE_ENABLED:
            print("[bridge] disabled (set BRIDGE_ENABLED=1 to forward to production MQTT)")
            return
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            print("[bridge] paho-mqtt not installed; bridge disabled")
            return
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="hauloop-tcp-bridge")
        if config.BRIDGE_MQTT_USER:
            self.client.username_pw_set(config.BRIDGE_MQTT_USER, config.BRIDGE_MQTT_PASS)
        self.client.on_connect = lambda c, u, f, rc, p=None: setattr(self, "connected", rc == 0)
        self.client.on_disconnect = lambda *a: setattr(self, "connected", False)
        self.client.connect_async(config.BRIDGE_MQTT_HOST, config.BRIDGE_MQTT_PORT)
        self.client.loop_start()
        state.listeners.append(self.enqueue)
        threading.Thread(target=self._worker, daemon=True).start()
        print(f"[bridge] forwarding to mqtt://{config.BRIDGE_MQTT_HOST}:{config.BRIDGE_MQTT_PORT}")

    def enqueue(self, evt):
        if evt["source"] == "simulator" and not config.BRIDGE_ALLOW_SIMULATOR:
            self.skipped += 1; return
        if config.BRIDGE_VEHICLE_ALLOWLIST and evt["vehicle_id"] not in config.BRIDGE_VEHICLE_ALLOWLIST:
            self.skipped += 1; return
        try:
            self.outbox.put_nowait(evt)
        except queue.Full:
            self.failed += 1

    def _worker(self):
        while True:
            evt = self.outbox.get()
            topic = config.BRIDGE_TOPIC_TEMPLATE.format(vehicle_id=evt["vehicle_id"], device_type=evt["device_type"])
            payload = json.dumps(to_production_payload(evt), default=str)
            for attempt in range(6):
                if self.connected:
                    info = self.client.publish(topic, payload, qos=1)
                    if info.rc == 0:
                        self.pushed += 1
                        break
                time.sleep(min(30, 2 ** attempt))
            else:
                self.failed += 1
                state.mongo.insert("bridge_outbox", {"topic": topic, "payload": payload, "status": "dead_letter"})

    def status(self):
        return {"enabled": config.BRIDGE_ENABLED, "connected": self.connected, "pending": self.outbox.qsize(),
                "pushed": self.pushed, "failed": self.failed, "skipped": self.skipped}


bridge = Bridge()
