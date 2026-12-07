# Dallas DS18B20 temperature sensor

No separate connection: the probe is wired to the Teltonika 1-Wire input and arrives inside the GPS packet
(IO 72 = temperature ×10 °C, IO 76 = sensor ROM id). Decoded in `../teltonika_gps/protocol.py` (`dallas_temperature_c`).
Used for reefer (cold chain) temperature + temperature alerts (`config` thresholds). Status: mock.
