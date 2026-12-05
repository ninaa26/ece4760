#!/usr/bin/env python3
"""Report figures from the measurement session (data/session3.*).

    python3 make_figures.py OUTDIR

Writes fig_accuracy.png and fig_swoop.png and prints the
numbers each figure is built from.
"""
import os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import spectrogram

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
NAME = "session3"
FS = 48000
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})

t0 = float(open(f"data/{NAME}.start").read())
raw = open(f"data/{NAME}.wav", "rb").read()[44:]
audio = np.frombuffer(raw[:len(raw) // 2 * 2], dtype=np.int16) / 32768
log = [l.rstrip("\n") for l in open(f"data/{NAME}.log")]

def adc_to_hz(adc):
    """Same mapping as adc_to_phase_incr(), then back to hertz."""
    incr = np.floor(np.asarray(adc, float) * 10000.0 / 4095.0 * 2**32 / 50000)
    return incr * 50000 / 2**32

# ---------------------------------------------------------------- accuracy
rows = []
for line in open("data/accuracy.txt").read().splitlines()[1:]:
    v = line.split()
    rows.append(dict(adc=float(v[1]), sd=float(v[2]), exp=float(v[3]),
                     meas=float(v[4]), err=float(v[5])))
fig, ax = plt.subplots(figsize=(6.2, 2.8))
x = [r["exp"] for r in rows]; y = [r["err"] for r in rows]
ax.axhline(0, color=INK2, lw=1)
ax.plot(x, y, "o", ms=6, color=BLUE, mec="white", mew=1.5, zorder=3)
# label offsets (points) chosen by hand so the crowded high end doesn't collide
place = [(0, -24), (0, 9), (-8, 9), (0, -24), (-16, 9), (16, -24)]
for r, (dx, dy) in zip(sorted(rows, key=lambda r: r["exp"]), place):
    ax.annotate(f'{r["meas"]:.1f} Hz\n({r["err"]:+.3f} %)', (r["exp"], r["err"]),
                textcoords="offset points", xytext=(dx, dy),
                ha="center", fontsize=7.5, color=INK2)
ax.set_xscale("log")
ax.set_xlim(20, 20000); ax.set_ylim(-0.8, 0.6)
ax.set_xlabel("Pitch the code asked for (Hz, log scale)")
ax.set_ylabel("Measured − expected (%)")
fig.savefig(f"{OUT}/fig_accuracy.png"); plt.close(fig)

# ---------------------------------------------------------------- swoop
def last(pattern):
    hits = [l for l in log if re.search(pattern, l)]
    return hits[-1]
rec = last(r"RECORD key=2 ")
dump = last(r"DUMP key=2 ")
samples = np.array(list(map(int, dump.split()[3:])))
held_us = int(re.search(r"held_us=(\d+)", rec)[1])
t_rec_end = float(rec.split()[0])
t_rec_start = t_rec_end - held_us / 1e6
plays = [l for l in log if "PLAYBACK key=2 " in l][-3:]
play_starts = [float(l.split()[0]) - int(re.search(r"dur_us=(\d+)", l)[1]) / 1e6 for l in plays]
play_durs = [int(re.search(r"dur_us=(\d+)", l)[1]) / 1e6 for l in plays]
target = adc_to_hz(samples)
print(f"recording: held {held_us/1e6:.3f} s, {len(samples)} samples, "
      f"{target.min():.0f}-{target.max():.0f} Hz")
print("playbacks (s):", [f"{d:.4f}" for d in play_durs],
      "speed-up:", [f"{held_us/1e6/d:.2f}" for d in play_durs])

def spec(t_start, length, nper):
    i0 = int((t_start - t0) * FS); seg = audio[max(i0, 0): i0 + int(length * FS)]
    f, t, S = spectrogram(seg, FS, window="hann", nperseg=nper, noverlap=nper * 7 // 8)
    return f, t, 10 * np.log10(S + 1e-14)

def find_offset():
    """The WAV drops the odd buffer over a long session, so its timeline drifts
    from the Pico's timestamps. The three playbacks are known to start
    play_starts[k] apart and to sweep above 5 kHz, so slide a three-pulse
    template over the 5-7.5 kHz energy and keep the best match."""
    ts = play_starts[0] - 5; length = play_starts[-1] - play_starts[0] + 6
    i0 = int((ts - t0) * FS); seg = audio[i0:i0 + int(length * FS)]
    f, t, S = spectrogram(seg, FS, nperseg=256, noverlap=0)
    e = S[(f > 5000) & (f < 7500)].sum(0); e = e / e.max()
    dt = t[1] - t[0]; best = (-1, 0)
    for off in np.arange(-4.5, 0.9, dt):
        # every pulse must land on a burst: score by the weakest of the three
        sc = []
        for ps, d in zip(play_starts, play_durs):
            j0 = int((ps + off - ts - t[0]) / dt); j1 = j0 + max(int(d / dt), 1)
            sc.append(e[j0:j1].mean() if 0 <= j0 and j1 < len(e) else 0)
        best = max(best, (min(sc), off))
    return best[1]

off = find_offset()
rec_t, play_t = t_rec_start + off, play_starts[0] + off
print(f"audio timeline offset {off*1000:+.0f} ms (applied to recording and playback)")

def refine(ts, step, nper, search):
    """Match the loudest pitch in each spectrogram column (the ridge) to the
    stored pitch, sliding +-search s; keep the offset with the least error."""
    L = len(target) * step
    f, t, S = spec(ts - search, L + 2 * search, nper)
    band = (f > 200) & (f < 8000)
    ridge = f[band][np.argmax(S[band], axis=0)]
    best = (1e18, 0)
    for off in np.arange(0, 2 * search, (t[1] - t[0]) / 2):
        tt = np.arange(len(target)) * step + off
        r = np.interp(tt, t, ridge)
        best = min(best, (np.median(np.abs(r - target)), off - search))
    return ts + best[1], best[1]

rec_t, d1 = refine(rec_t, 0.010, 2048, 0.3)
play_t, d2 = refine(play_t, 0.001, 256, 0.06)
print(f"fine alignment: recording {d1*1000:+.0f} ms, playback {d2*1000:+.0f} ms")

fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
for ax, (ts, step, nper, title) in zip(axes, [
        (rec_t, 0.010, 2048, f"(a) While recording: key held {held_us/1e6:.2f} s"),
        (play_t, 0.001, 256, f"(b) Playback: {np.mean(play_durs)*1000:.0f} ms, {held_us/1e6/np.mean(play_durs):.2f}× faster")]):
    pad = 0.15 * len(target) * step
    f, t, S = spec(ts - pad, len(target) * step + 2 * pad, nper)
    vmax = np.percentile(S[f < 9000], 99.7)
    ax.pcolormesh((t - pad) * 1000 if step < 0.005 else t - pad, f / 1000, S,
                  cmap="Greys", vmin=vmax - 45, vmax=vmax, shading="auto", rasterized=True)
    tt = np.arange(len(target)) * step
    ax.plot(tt * 1000 if step < 0.005 else tt, target / 1000, color=ORANGE, lw=1.2,
            ls=(0, (3, 2)), label="pitch stored in the recording")
    ax.set_ylim(0, 9); ax.grid(False)
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    ax.set_xlabel("time (ms)" if step < 0.005 else "time (s)")
axes[0].set_ylabel("frequency (kHz)")
axes[1].legend(loc="upper right", fontsize=7.5, frameon=False)
fig.savefig(f"{OUT}/fig_swoop.png"); plt.close(fig)

print("wrote", OUT)
