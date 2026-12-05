#!/usr/bin/env python3
"""Two more Results figures, from numbers measured on 2026-09-25.

    python3 make_results_diagrams.py OUTDIR

fig_isr_budget.png   where each 20 us sample period goes (cycle counter)
fig_debounce_bug.png the misplaced-else bug losing a '#' press (serial log)
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, RED = "#2a78d6", "#eb6834", "#e34948"
INK, INK2, GRID, FREE = "#0b0b0b", "#52514e", "#e4e3df", "#eeede9"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})

# ---------------------------------------------------------------- ISR budget
PERIOD = 3000                                   # cycles per 20 us at 150 MHz
isr = {"tone on": 349.1, "tone off": 339.1}     # measured means (Table 2)
SPI = 120                                       # 16 bits at 20 MHz, calculated
fig, ax = plt.subplots(figsize=(6.4, 1.9))
for y, (name, c) in enumerate(isr.items()):
    ax.barh(y, c, color=BLUE, height=0.5, edgecolor="white", linewidth=2)
    ax.barh(y, PERIOD - c, left=c, color=FREE, height=0.5, edgecolor="white", linewidth=2)
    ax.text(c + 40, y, f"ISR {c:.0f} cycles = {c/150:.2f} µs ({100*c/PERIOD:.1f} %)",
            va="center", fontsize=8, color=INK)
    ax.text(PERIOD - 40, y, f"free for threads: {PERIOD-c:.0f}", va="center", ha="right",
            fontsize=8, color=INK2)
# the SPI share, calculated, drawn as a bracket under the tone-on bar
ax.annotate("", xy=(0, -0.38), xytext=(SPI, -0.38),
            arrowprops=dict(arrowstyle="|-|", color=INK2, lw=0.8, mutation_scale=3))
ax.text(SPI / 2, -0.55, "SPI word: 120 (calculated)", ha="left", va="top", fontsize=7, color=INK2)
ax.set_yticks([0, 1]); ax.set_yticklabels(list(isr)); ax.invert_yaxis()
ax.set_xlim(0, PERIOD); ax.set_ylim(1.45, -0.85)
ax.set_xlabel("CPU cycles in one 20 µs sample period (150 MHz → 3000 cycles)")
ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.savefig(f"{OUT}/fig_isr_budget.png"); plt.close(fig)

# ---------------------------------------------------------------- debounce bug
# Serial log, 10:40:11-10:40:14 (times in s after 10:40:11). RAW lines are
# printed when the 7-bit scan changes; the keypad thread scans every 30 ms.
presses = [  # key, first scan that saw it, first scan without it
    ("0", 0.855, 0.916), ("0", 2.156, 2.186), ("#", 3.117, 3.357), ("0", 3.508, 3.688)]
actions = [(0.885, "tone off"), (3.508, "tone on")]
# Debounce state, worked out from the code for that scan sequence
NP, MP, P, MNP = 0, 1, 2, 3
state = [(0.70, NP), (0.855, MP), (0.885, P), (0.916, MNP), (0.946, NP),
         (2.156, MP),                       # one-scan bounce: should fall back...
         (3.508, P), (3.688, MNP), (3.718, NP), (3.90, NP)]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.6, 3.1), sharex=True,
                             gridspec_kw=dict(height_ratios=[1, 1.5], hspace=0.12))
for key, t0, t1 in presses:
    a1.broken_barh([(t0, t1 - t0)], (0.2, 0.6), color=RED if key == "#" else BLUE)
    a1.text((t0 + t1) / 2, 1.0, f"key {key}", ha="center", va="bottom", fontsize=8, color=INK)
a1.set_ylim(0, 1.6); a1.set_yticks([]); a1.set_ylabel("key read", rotation=0, ha="right", va="center")
for s in ("left",): a1.spines[s].set_visible(False)
ts = [t for t, _ in state]; ss = [s for _, s in state]
a2.step(ts, ss, where="post", color=INK, lw=1.4)
a2.axvspan(2.186, 3.508, color=RED, alpha=0.08, lw=0)
a2.text(2.85, 2.55, "stuck in MAYBE_PRESSED\nwaiting for key 0", ha="center", fontsize=7.5, color=RED)
a2.annotate("# press ignored", xy=(3.2, MP), xytext=(3.2, -0.25), ha="center", fontsize=7.5,
            color=RED, arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.8))
for t, what in actions:
    a2.annotate(what, xy=(t, P), xytext=(t - 0.05, 3.35), ha="right", fontsize=7.5, color=BLUE,
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=0.8))
a2.set_yticks([NP, MP, P, MNP]); a2.set_yticklabels(["NOT_PRESSED", "MAYBE_PRESSED", "PRESSED", "MAYBE_NOT_PRESSED"], fontsize=7.5)
a2.set_ylim(-0.6, 3.8); a2.set_xlim(0.7, 3.9)
a2.set_xlabel("time after 10:40:11 (s)")
a2.yaxis.grid(True, color=GRID, lw=0.6)
fig.savefig(f"{OUT}/fig_debounce_bug.png"); plt.close(fig)
print("wrote", OUT)
