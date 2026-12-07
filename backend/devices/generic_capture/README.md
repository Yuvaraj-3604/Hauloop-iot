# Generic capture — integrate ANY new device without a vendor document

| File | What it does |
|---|---|
| `capture.py` | TCP **5050**: accepts any device, saves every packet (hex + ascii) to `data/capture.jsonl` + DB, auto-detects and answers **JT/T 808**, **GT06/Concox**, text protocols so the device keeps sending |
| `api.py` | `/iot/capture` (live list for the Device Capture page), `/iot/capture/ble`, `/iot/capture/clear` |
| `test_capture.py` | Sends fake JT808 / GT06 / text packets to 5050 (`run-test-capture.bat`) |
| `serial_sniff.py` | Reads a device on USB serial (auto baud rate) (`run-serial-monitor.bat`) |

Steps for a new device: point it to `<server ip>:5050` → watch Device Capture → note what changes when you act on the
device → write a `protocol.py` in a new folder here → add a handler in `ingest/server.py`.
