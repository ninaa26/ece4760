#!/usr/bin/env python3
"""Find stretches where the slider was held still, and compare the tone the
microphone heard with the frequency the code asked for.

    python3 analyze_accuracy.py SESSION START_UNIX [END_UNIX]
"""
import re, sys, numpy as np
name, t_start = sys.argv[1], float(sys.argv[2])
t_end = float(sys.argv[3]) if len(sys.argv) > 3 else 1e12
t0 = float(open(f"data/{name}.start").read()); FS = 48000
raw = open(f"data/{name}.wav", "rb").read()[44:]
a = np.frombuffer(raw[:len(raw)//2*2], dtype=np.int16) / 32768
rows = []
for l in open(f"data/{name}.log"):
    if " STAT " not in l: continue
    t = float(l.split()[0])
    if not (t_start <= t <= t_end): continue
    d = dict(x.split("=") for x in l.split()[2:])
    if d["tone"] != "1" or d["playing"] != "0": continue
    rows.append((t, int(d["adc"]), int(d["incr"])))
# group consecutive readings whose ADC stays within +-50 counts (ADC noise is ~+-10)
segs, cur = [], []
for r in rows:
    if cur and (abs(r[1] - cur[0][1]) > 50 or r[0] - cur[-1][0] > 0.6):
        segs.append(cur); cur = []
    cur.append(r)
segs.append(cur)
segs = [s for s in segs if s[-1][0] - s[0][0] >= 2.0]
print("hold_s  adc_mean  adc_sd  f_expected_Hz  f_measured_Hz  error_%  snr_dB")
for s in segs:
    ts, te = s[0][0] + 0.3, s[-1][0]
    i0, i1 = int((ts - t0) * FS), int((te - t0) * FS)
    x = a[i0:i1]
    if len(x) < FS: continue
    incr = np.mean([r[2] for r in s])
    fexp = incr * 50000 / 2**32            # what the DDS was told to make
    N = len(x); X = np.abs(np.fft.rfft(x * np.hanning(N), n=4 * N))
    f = np.fft.rfftfreq(4 * N, 1 / FS)
    band = (f > fexp * 0.9) & (f < fexp * 1.1)
    k = np.argmax(np.where(band, X, 0))
    # ADC noise makes the pitch hop by a few Hz within a hold, so the tone is
    # a narrow cluster of lines: take its power-weighted centre (+-2 %)
    near = (f > fexp * 0.98) & (f < fexp * 1.02)
    P = X[near] ** 2
    fm = float((f[near] * P).sum() / P.sum())
    snr = 20 * np.log10(X[k] / np.median(X[(f > 100)]))
    print(f"{te-ts:5.1f}  {np.mean([r[1] for r in s]):8.1f}  {np.std([r[1] for r in s]):6.1f}  {fexp:13.2f}  {fm:13.2f}  {100*(fm-fexp)/fexp:7.3f}  {snr:6.1f}")
