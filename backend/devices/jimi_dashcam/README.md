# Jimi IoT JC400 dashcam — JT/T 808

* TCP **6808**. JT/T 808-2013 frames (0x7E … 0x7E, escaping 0x7D). Register 0x0100 → 0x8100, auth/heartbeat → 0x8001,
  location 0x0200 (+ SuBiao 0x65 DSM driver alarm). `protocol.py`.
* Video / live stream are mocked (`/mock/camera`, `/mock/clip.mp4`). Status: mock.
