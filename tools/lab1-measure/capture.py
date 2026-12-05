#!/usr/bin/env python3
"""Record the Mac microphone and the Pico's USB serial log at the same time.

    python3 capture.py NAME SECONDS

Writes data/NAME.wav (48 kHz mono) and data/NAME.log. Each log line starts
with its time in seconds since the audio started, so a line such as
"PLAYBACK key=1 ..." can be matched to the sound.
"""
import glob, os, sys, threading, time, wave
import numpy as np, sounddevice as sd

name, secs = sys.argv[1], float(sys.argv[2])
here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(here, "data"), exist_ok=True)
port = (glob.glob("/dev/cu.usbmodem*") or [None])[0]
FS = 48000

log_lines = []
def read_serial(t0):
    if not port:
        return
    os.system(f"stty -f {port} 115200 raw -echo")
    with open(port, "rb", buffering=0) as f:
        buf = b""
        while time.time() - t0 < secs:
            buf += f.read(1)
            if buf.endswith(b"\n"):
                log_lines.append(f"{time.time()-t0:9.3f} {buf.decode(errors='replace').rstrip()}")
                buf = b""

t0 = time.time()
th = threading.Thread(target=read_serial, args=(t0,), daemon=True); th.start()
audio = sd.rec(int(secs * FS), samplerate=FS, channels=1, dtype="int16"); sd.wait()
th.join(timeout=1)
with wave.open(os.path.join(here, "data", name + ".wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); w.writeframes(audio.tobytes())
open(os.path.join(here, "data", name + ".log"), "w").write("\n".join(log_lines) + "\n")
print(f"port={port} lines={len(log_lines)} peak={np.abs(audio).max()/32768:.3f}")
