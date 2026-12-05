#!/usr/bin/env python3
"""Long-running recorder: Pico USB serial + Mac microphone, both written to
disk as they arrive, stamped with wall-clock time.

    python3 recorder.py NAME MINUTES

data/NAME.log  every serial line, prefixed with Unix time
data/NAME.wav  48 kHz mono; data/NAME.start holds the Unix time of sample 0
"""
import glob, os, select, sys, threading, time, wave
import sounddevice as sd

name, mins = sys.argv[1], float(sys.argv[2])
here = os.path.dirname(os.path.abspath(__file__)); d = os.path.join(here, "data")
os.makedirs(d, exist_ok=True)
end = time.time() + mins * 60
FS = 48000

wav = wave.open(os.path.join(d, name + ".wav"), "wb")
wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(FS)
lock = threading.Lock(); started = []
def cb(indata, frames, t, status):
    if not started:
        started.append(time.time() - frames / FS)
        open(os.path.join(d, name + ".start"), "w").write(f"{started[0]:.3f}\n")
    with lock:
        wav.writeframes(indata.tobytes())

def serial_loop():
    log = open(os.path.join(d, name + ".log"), "a", buffering=1)
    buf = b""; fd = None
    while time.time() < end:
        if fd is None:
            ports = glob.glob("/dev/cu.usbmodem*")
            if not ports:
                time.sleep(0.5); continue
            os.system(f"stty -f {ports[0]} 115200 raw -echo")
            fd = os.open(ports[0], os.O_RDONLY | os.O_NONBLOCK)
            log.write(f"{time.time():.3f} # opened {ports[0]}\n")
        try:
            r, _, _ = select.select([fd], [], [], 0.2)
            if r:
                chunk = os.read(fd, 4096)
                if not chunk:
                    raise OSError("closed")
                buf += chunk
        except OSError:
            os.close(fd); fd = None
            log.write(f"{time.time():.3f} # port lost\n"); continue
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            log.write(f"{time.time():.3f} {line.decode(errors='replace').rstrip()}\n")

threading.Thread(target=serial_loop, daemon=True).start()
with sd.InputStream(samplerate=FS, channels=1, dtype="int16", callback=cb):
    while time.time() < end:
        time.sleep(0.5)
with lock:
    wav.close()
print("done")
