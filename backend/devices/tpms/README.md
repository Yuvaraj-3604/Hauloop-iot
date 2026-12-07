# TPMS (tyre pressure) receiver

* RF receiver → TCP **5031**. Frame (placeholder until the real receiver document arrives):
  `0xAA 0x55 | receiver id (6 ascii) | count | count × (position, sensor id, kPa, temp+50, battery %, flags) | XOR`
* Flags: bit0 leak, bit1 sensor low battery, bit2 signal lost → TPMS alerts.
* `protocol.py decode_frame()` is the only function to change for the real receiver. Status: mock.
