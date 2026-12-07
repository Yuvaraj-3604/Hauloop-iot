# CAN adapter — SAE J1939

* TCP **5032**, text lines: `LOGIN,<id>` then `CAN,<29-bit id hex>,<8 bytes hex>`; server answers `OK`.
* PGNs decoded in `protocol.py`: 61444 EEC1 (rpm), 65262 ET1 (coolant), 65276 DD (fuel level), 65217 VDHR (distance),
  65253 HOURS (engine hours), 65265 CCVS (wheel speed), 65226 DM1 (fault codes) → engine fault / overheat alerts. Status: mock.
