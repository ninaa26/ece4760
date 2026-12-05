"""Diagrams for the Lab 2 report, drawn from the group's final code and wiring.

    /usr/bin/python3 make_figures.py figures

(/usr/bin/python3 is the Python on this Mac that has matplotlib.)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch, Rectangle
import math, os, sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
INK = "#1f2328"; MUTE = "#57606a"; BLUE = "#0969da"; GREEN = "#1a7f37"; ORANGE = "#bc4c00"; PURPLE = "#8250df"; RED = "#cf222e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def box(ax, x, y, w, h, label, fc="#f6f8fa", ec=INK, fs=9, weight="normal", r=0.02, lw=1.2, ha="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))
    tx = x + w / 2 if ha == "center" else x + 0.15
    ax.text(tx, y + h / 2, label, ha=ha, va="center", fontsize=fs, weight=weight, color=INK)


def wire(ax, pts, color=INK, lw=1.3, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round")


def arrow(ax, a, b, color=INK, text=None, rad=0.0, fs=8, lw=1.3, toff=(0, 0), ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if text:
        mx, my = (a[0] + b[0]) / 2 + toff[0], (a[1] + b[1]) / 2 + toff[1]
        ax.text(mx, my, text, ha="center", va="center", fontsize=fs, color=color,
                bbox=dict(fc="white", ec="none", pad=1.2))


def dot(ax, x, y, c=INK):
    ax.add_patch(Circle((x, y), 0.07, color=c, zorder=5))


def resistor(ax, x0, x1, y, label, color=INK):
    """horizontal zig-zag resistor between x0 and x1"""
    n = 6; w = x1 - x0; xs = [x0]; ys = [y]
    for i in range(n):
        xs.append(x0 + w * (i + 0.5) / n); ys.append(y + (0.13 if i % 2 == 0 else -0.13))
    xs.append(x1); ys.append(y)
    ax.plot(xs, ys, color=color, lw=1.2)
    ax.text((x0 + x1) / 2, y + 0.3, label, ha="center", fontsize=7.5, color=color)


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# (the schematic is drawn by make_schematic.py with schemdraw)

# ================================================================ block diagram
fig, ax = plt.subplots(figsize=(13, 6.4))
ax.set_xlim(0, 26); ax.set_ylim(0, 12.4); ax.axis("off")
box(ax, 0.3, 9.6, 4.4, 1.6, "Rotary encoder\nA, B (GP2, GP3)", fc="#eaf5ea", fs=8.5)
box(ax, 6.0, 9.6, 6.2, 1.6, "encoder_callback  (GPIO interrupt)\nfalling edge of A, 3 ms debounce,\nread B -> encoder_delta += 1 / -= 1", fc="#eaf5ea", fs=8)
arrow(ax, (4.7, 10.4), (6.0, 10.4))
box(ax, 13.6, 9.6, 4.4, 1.6, "Encoder push switch\n(GP4)", fc="#f5f0ff", fs=8.5)
arrow(ax, (14.2, 9.6), (11.6, 8.3), text="gpio_get once a frame", fs=7, color=PURPLE)
# shared variables
box(ax, 0.3, 0.8, 4.4, 7.5,
    "shared variables\n\nencoder_delta\nmode, num_balls\nbounce_percent,\nbounciness\n\nball_x, ball_y,\nball_vx, ball_vy,\nlast_peg  (21700 each)\n\nhistogram[17],\ntotal_fallen\n(hist_lock spinlock)\n\ncore1_first, core1_last",
    fc="#fbfbfb", fs=7.8)
arrow(ax, (7.0, 9.6), (3.4, 8.3), text="encoder_delta", fs=7, color=GREEN)
# cores
box(ax, 6.0, 5.0, 6.2, 3.3, "Core 0: protothread_anim\n(once per VGA frame)\n\nbutton + knob, add new balls,\nballs 0 ... split-1,\npegs, histogram, text, LED", fc="#f6f8fa", fs=8.2)
box(ax, 6.0, 0.8, 6.2, 2.6, "Core 1: core1_main\n\nballs split ... n-1", fc="#f6f8fa", fs=8.2)
arrow(ax, (7.6, 5.0), (7.6, 3.4), text="FIFO: go", fs=7, color=PURPLE)
arrow(ax, (10.6, 3.4), (10.6, 5.0), text="FIFO: done +\ntime (us)", fs=7, color=PURPLE)
for y in (6.6, 2.1):
    arrow(ax, (6.0, y), (4.7, y), color=MUTE, lw=1.0)
    arrow(ax, (4.7, y - 0.4), (6.0, y - 0.4), color=MUTE, lw=1.0)
# bus from both cores to the outputs
wire(ax, [(12.2, 6.6), (13.2, 6.6)], color=INK); wire(ax, [(12.2, 2.1), (13.2, 2.1)], color=INK)
wire(ax, [(13.2, 2.1), (13.2, 6.6)], color=INK)
ax.text(13.35, 3.3, "both\ncores", fontsize=7, color=MUTE, va="center")
arrow(ax, (13.2, 6.9), (14.6, 6.9), text="", color=BLUE)
ax.text(13.9, 7.35, "draw", fontsize=7, color=BLUE, ha="center")
arrow(ax, (13.2, 2.1), (14.6, 2.1), color=ORANGE)
ax.text(13.9, 2.5, "playThunk", fontsize=7, color=ORANGE, ha="center")
box(ax, 14.6, 5.0, 5.4, 3.3, "VGA driver (Hunter's library)\nPIO state machines 0, 1, 2\n+ DMA channels\n2 frame buffers x 38.4 KB\n(1 bit per pixel)", fc="#eef3fb", fs=8)
arrow(ax, (14.6, 5.4), (12.2, 5.4), text="start_flag\n(start drawing)", fs=7, color=BLUE, toff=(0.2, -0.5))
box(ax, 21.2, 5.6, 4.4, 2.1, "monitor\n640 x 480, 60 Hz", fc="#eef3fb", fs=8.5)
arrow(ax, (20.0, 6.65), (21.2, 6.65), color=BLUE)
box(ax, 14.6, 0.8, 5.4, 2.6, "audio DMA channel\n(thunk_lock spinlock)\npaced by DMA timer 0, 52.6 kHz\n2048 samples = 38.9 ms", fc="#fff4e5", fs=8)
box(ax, 21.2, 0.8, 4.4, 2.6, "SPI0 -> MCP4822 DAC\n-> audio jack", fc="#fff4e5", fs=8.5)
arrow(ax, (20.0, 2.1), (21.2, 2.1), color=ORANGE)
save(fig, "fig_block")

# ================================================================ encoder timing / rule
fig, ax = plt.subplots(figsize=(12, 4.6))
ax.set_xlim(0, 24); ax.set_ylim(-0.5, 9.2); ax.axis("off")


def wave(ax, x0, y0, edges, start, label, color):
    """edges: list of x where the level flips; start: initial level 0/1"""
    lvl = start; xs = [x0]; ys = [y0 + lvl]
    for e in edges:
        xs += [e, e]; ys += [y0 + lvl, y0 + 1 - lvl]; lvl = 1 - lvl
    xs.append(x0 + 9.5); ys.append(y0 + lvl)
    ax.plot(xs, ys, color=color, lw=1.6)
    ax.text(x0 - 0.3, y0 + 0.5, label, ha="right", va="center", fontsize=9, weight="bold", color=color)


for x0, title, aedges, bedges, res in [(1.2, "Clockwise click", [3.0, 7.0], [5.0, 9.0], "+1"),
                                         (13.2, "Counter-clockwise click", [5.0, 9.0], [3.0, 7.0], "-1")]:
    ax.text(x0 + 4.7, 8.7, title, ha="center", fontsize=10, weight="bold")
    wave(ax, x0, 5.6, [e - 1.2 + x0 - 1.2 + 1.2 for e in aedges], 1, "A", GREEN)
    wave(ax, x0, 3.4, [e - 1.2 + x0 - 1.2 + 1.2 for e in bedges], 1, "B", BLUE)
    fa = aedges[0] - 1.2 + x0
    ax.axvline(fa, ymin=0.2, ymax=0.83, color=RED, lw=1.0, ls="--")
    ax.text(fa, 7.4, "A falls:\ninterrupt", ha="center", fontsize=7.5, color=RED)
    blevel = "B HIGH" if res == "+1" else "B LOW"
    ax.text(fa + 0.15, 2.7, f"read B -> {blevel}\nencoder_delta {res}", fontsize=8, color=RED, va="top")
    ax.text(x0 + 0.2, 1.2, "detent\n(A=B=1)", fontsize=7, color=MUTE, ha="center")
    ax.text(x0 + 9.1, 1.2, "next detent\n(A=B=1)", fontsize=7, color=MUTE, ha="center")
ax.text(12, -0.3, "A and B are pulled up and the switches inside the encoder pull them LOW. One detent = one full A/B cycle. "
        "Edges of A closer than 3 ms to the last counted edge are ignored (debounce).",
        ha="center", fontsize=7.5, color=MUTE)
save(fig, "fig_encoder")

# ================================================================ UI state machine
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.set_xlim(0, 20); ax.set_ylim(0, 8.8); ax.axis("off")
ax.add_patch(Circle((5, 4.4), 2.3, fc="#eaf5ea", ec=INK, lw=1.5))
ax.text(5, 4.4, "MODE_BALLS\n\nknob: num_balls\n± 100 per click\n(100 ... 21700)", ha="center", va="center", fontsize=8.5)
ax.add_patch(Circle((15, 4.4), 2.3, fc="#fff4e5", ec=INK, lw=1.5))
ax.text(15, 4.4, "MODE_BOUNCINESS\n\nknob: bounce_percent\n± 5 per click\n(5 ... 100)", ha="center", va="center", fontsize=8.5)
arrow(ax, (7.2, 5.3), (12.8, 5.3), text="button press\n(HIGH->LOW, >200 ms since last)", rad=-0.25, fs=8, toff=(0, 1.2))
arrow(ax, (12.8, 3.5), (7.2, 3.5), text="button press", rad=-0.25, fs=8, toff=(0, -1.0))
ax.annotate("", xy=(3.2, 6.1), xytext=(4.6, 6.7), arrowprops=dict(arrowstyle="-|>", color=GREEN, connectionstyle="arc3,rad=1.6", lw=1.2))
ax.text(1.0, 7.9, "knob click: value changed?\n-> resetCounts()", fontsize=7.5, color=GREEN)
ax.annotate("", xy=(16.8, 6.1), xytext=(15.4, 6.7), arrowprops=dict(arrowstyle="-|>", color=ORANGE, connectionstyle="arc3,rad=-1.6", lw=1.2))
ax.text(15.6, 7.9, "knob click: value changed?\n-> resetCounts()", fontsize=7.5, color=ORANGE)
arrow(ax, (0.3, 4.4), (2.7, 4.4), text="reset", fs=8)
ax.text(10, 0.4, "Screen: the selected parameter has a '>' in front of it. resetCounts() clears histogram[] and total_fallen.",
        ha="center", fontsize=8, color=MUTE)
save(fig, "fig_ui_fsm")

# ================================================================ board geometry / collision search
fig, ax = plt.subplots(figsize=(10, 6.2))
pegs = []
for row in range(16):
    for col in range(row + 1):
        pegs.append((320 - row * 19 + col * 38, 80 + row * 19, row))
for x, y, row in pegs:
    hl = row in (6, 7)
    ax.add_patch(Circle((x, y), 6, fc=BLUE if hl else "#9fb7d9", ec="none"))
bx, by = 246, 213          # an example ball between rows 6 and 7
ax.add_patch(Circle((bx, by), 4, fc=ORANGE, ec=INK, lw=0.8, zorder=6))
ax.add_patch(Circle((bx, by), 10, fc="none", ec=ORANGE, lw=1.0, ls="--", zorder=6))
ax.axhspan(by - 10, by + 10, color=ORANGE, alpha=0.12)
ax.annotate("ball (radius 4) and its\ncollision distance (4 + 6 = 10 px)", xy=(bx + 9, by - 6), xytext=(40, 150), fontsize=8,
            arrowprops=dict(arrowstyle="->", color=ORANGE), color=ORANGE)
ax.annotate("only rows whose pegs are within 10 px\nvertically can be touched (rows 6-7 here),\nand in each row only the nearest peg",
            xy=(300, 205), xytext=(380, 150), fontsize=8, arrowprops=dict(arrowstyle="->", color=BLUE), color=BLUE)
for k in range(17):
    xc = 16 + 38 * k
    ax.plot([xc - 18, xc + 18], [463, 463], color=GREEN, lw=1)
    ax.text(xc, 472, str(k), ha="center", fontsize=6.5, color=GREEN)
ax.text(320, 455, "17 bins, bin k centered at x = 16 + 38k (between bottom-row pegs)", ha="center", fontsize=8, color=GREEN)
ax.annotate("", xy=(320 - 19, 99), xytext=(320 + 19, 99), arrowprops=dict(arrowstyle="<->", color=MUTE))
ax.text(320, 104, "38 px", ha="center", va="top", fontsize=7, color=MUTE)
ax.annotate("", xy=(340, 80), xytext=(340, 99), arrowprops=dict(arrowstyle="<->", color=MUTE))
ax.text(345, 89, "19 px", fontsize=7, color=MUTE, va="center")
ax.plot(320, 30, "o", color=ORANGE); ax.text(328, 30, "spawn (320, 30), vy = 0, vx random in ±0.5 px/frame", fontsize=8, va="center")
ax.set_xlim(0, 640); ax.set_ylim(480, 0); ax.set_aspect("equal")
ax.set_xticks(range(0, 641, 80)); ax.set_yticks(range(0, 481, 80)); ax.tick_params(labelsize=7)
ax.set_xlabel("x (pixels)"); ax.set_ylabel("y (pixels)")
save(fig, "fig_geometry")

# ================================================================ thunk waveform (design)
N = 2048; FS = 52643
t = [i / FS * 1000 for i in range(N)]
s = []
for i in range(N):
    env = 1 - i / N
    v = 2048 + int(1800 * env * math.sin(2 * math.pi * 18 * i / N))
    s.append(min(4095, max(0, v)))
fig, ax = plt.subplots(figsize=(9, 3.2))
ax.plot(t, s, color=ORANGE, lw=0.9)
ax.plot(t, [2048 + 1800 * (1 - i / N) for i in range(N)], color=MUTE, lw=0.8, ls="--")
ax.plot(t, [2048 - 1800 * (1 - i / N) for i in range(N)], color=MUTE, lw=0.8, ls="--")
ax.set_xlabel("time after the hit (ms)"); ax.set_ylabel("DAC code (0-4095)")
ax.set_xlim(0, t[-1]); ax.set_ylim(0, 4095)
ax.text(t[-1] * 0.55, 3500, f"2048 samples at {FS} Hz = {N / FS * 1000:.1f} ms\n18 periods -> {18 * FS / N:.0f} Hz tone, linear fade-out",
        fontsize=8)
ax.grid(alpha=0.3)
save(fig, "fig_thunk")
print("done")
