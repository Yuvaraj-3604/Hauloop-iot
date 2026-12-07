"""
Serial sniffer for a real device on USB (e.g. the T98E e-lock).
  python -m devices.generic_capture.serial_sniff            -> lists COM ports
  python -m devices.generic_capture.serial_sniff COM7       -> tries common baud rates, picks the one that gives readable text, then shows live output
  python -m devices.generic_capture.serial_sniff COM7 115200
While it runs you can type a line and press Enter to send it to the device (e.g. AT, HELP, PARAM#). Ctrl+C to stop.
Everything is saved to backend/data/serial_<port>.log
"""
import os, sys, threading, time
try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("pyserial missing — run:  .venv\\Scripts\\pip install pyserial")

BAUDS = [115200, 9600, 57600, 38400, 19200, 230400, 460800, 921600, 4800]


def score(data: bytes) -> float:
    if not data:
        return 0
    ok = sum(1 for c in data if 32 <= c < 127 or c in (9, 10, 13))
    return ok / len(data) * min(1.0, len(data) / 40)


def show_ports():
    ports = list(list_ports.comports())
    if not ports:
        print("No COM ports found. Plug the device in and run again.")
    for p in ports:
        print(f"  {p.device:<7} {p.description}  [VID:PID {p.vid and hex(p.vid)}:{p.pid and hex(p.pid)}]")


def detect(port):
    best = (0, None, b"")
    for b in BAUDS:
        try:
            with serial.Serial(port, b, timeout=0.2) as s:
                s.reset_input_buffer()
                end, buf = time.time() + 2.5, b""
                while time.time() < end:
                    buf += s.read(512)
                sc = score(buf)
                print(f"  {b:>7} baud: {len(buf):>5} bytes, readable {sc:.0%}")
                if sc > best[0]:
                    best = (sc, b, buf)
        except serial.SerialException as e:
            sys.exit(f"Cannot open {port}: {e}  (close other apps using it)")
    return best


def main():
    if len(sys.argv) < 2:
        print("COM ports:"); show_ports(); print("\nUsage: python -m devices.generic_capture.serial_sniff COMx [baud]"); return
    port = sys.argv[1]
    baud = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if not baud:
        print(f"Detecting baud rate on {port} (keep the device powered on)...")
        sc, baud, sample = detect(port)
        if not baud:
            print("No data received at any baud rate. The device may only talk after a command — trying 115200; type AT or HELP and press Enter.")
            baud = 115200
        else:
            print(f"Using {baud} baud (readable {sc:.0%}).")
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", f"serial_{port.replace('/', '_')}.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    s = serial.Serial(port, baud, timeout=0.2)
    log = open(log_path, "a", encoding="utf-8")
    print(f"--- live output ({port} @ {baud}) — saving to {log_path} — type + Enter to send, Ctrl+C to stop ---")

    def writer():
        while True:
            try:
                line = input()
            except EOFError:
                return
            s.write((line + "\r\n").encode())
            log.write(f"\n>>> SENT: {line}\n"); log.flush()

    threading.Thread(target=writer, daemon=True).start()
    try:
        while True:
            data = s.read(1024)
            if data:
                txt = data.decode("utf-8", errors="replace")
                readable = score(data) > 0.6 or len(data) < 8
                out = txt if readable else f"[HEX] {data.hex(' ').upper()}\n"
                sys.stdout.write(out); sys.stdout.flush()
                log.write(out); log.flush()
    except KeyboardInterrupt:
        print("\nStopped. Log saved:", log_path)


if __name__ == "__main__":
    main()
