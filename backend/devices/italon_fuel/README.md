# Italon fuel level sensor (LLS protocol, RS485)

* Path 1: sensor → Teltonika RS485 → arrives inside the GPS packet as IO 201 (level) / 202 (temp).
* Path 2: sensor → RS485-to-TCP gateway → TCP **5030**. Gateway sends `LOGIN,<serial>` then raw LLS frames.
* Frame: `0x3E | addr | 0x06 | temp | level(uint16 LE 0..4095) | freq | CRC8 (Dallas/Maxim)` — `protocol.py`.
* Level → litres with the tank calibration table in `protocol.py`.
* Alerts: refuel / fuel theft (`alerts/engine.py`). Status: mock.
