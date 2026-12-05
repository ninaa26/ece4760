#!/usr/bin/env python3
"""Listen to the measurement build for N seconds and summarise.

    python3 listen.py 15

Prints every key/mode line as it arrives, then the range of slider (ADC)
readings seen and the ISR cycle counts.
"""
import glob, os, select, sys, time
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 10
port = glob.glob("/dev/cu.usbmodem*")[0]
os.system(f"stty -f {port} 115200 raw -echo")
fd = os.open(port, os.O_RDONLY | os.O_NONBLOCK)
t0 = time.time(); buf = b""; stats = []
while time.time() - t0 < secs:
    r, _, _ = select.select([fd], [], [], 0.2)
    if r:
        try: buf += os.read(fd, 4096)
        except BlockingIOError: pass
    while b"\n" in buf:
        line, buf = buf.split(b"\n", 1)
        line = line.decode(errors="replace").strip()
        if line.startswith("STAT"):
            stats.append(dict(kv.split("=") for kv in line.split()[1:]))
        elif line.startswith("DUMP"):
            print(f"{time.time()-t0:6.2f}s  DUMP ({len(line.split())-2} values)")
        elif line:
            print(f"{time.time()-t0:6.2f}s  {line}")
if not stats:
    sys.exit("no STAT lines: is the measurement build running?")
adc = [int(s["adc"]) for s in stats]
print(f"\nclock {int(stats[-1]['clk'])/1e6:.0f} MHz, {len(stats)} status lines")
print(f"slider ADC: min {min(adc)}  max {max(adc)}  last {adc[-1]}")
for k, name in (("on", "tone on"), ("off", "tone off")):
    n = sum(int(s[k + "_n"]) for s in stats)
    if n:
        tot = sum(int(s[k + "_sum"]) for s in stats)
        mn = min(int(s[k + "_min"]) for s in stats if int(s[k + "_n"]))
        mx = max(int(s[k + "_max"]) for s in stats if int(s[k + "_n"]))
        print(f"ISR {name}: {n} calls, mean {tot/n:.1f} cycles, min {mn}, max {mx}")
