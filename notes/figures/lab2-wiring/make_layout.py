"""Breadboard wiring layout for Lab 2 (group final code), seen from above with the
USB at the bottom, like the bench photo of 2026-10-13. Parts are drawn to scale
(1 unit = 0.1 in = 2.54 mm) from their datasheets:
  Pico 2 (51 x 21 mm), MCP4822 PDIP-8, Bourns PEC11 encoder, Same Sky SJ1-3553NG jack.
4760 VGA adapter board drawn from a photo (header beside Pico pins 21-27).

    /usr/bin/python3 make_layout.py .
"""
import math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Wedge, Polygon, Ellipse

OUT = sys.argv[1]
MM = 1 / 2.54                     # millimetres -> breadboard units
INK = "#1f2328"; MUTE = "#8c959f"
RED = "#d1242f"; BLACK = "#24292f"; GREEN = "#1a7f37"; BLUE = "#0969da"; ORANGE = "#e36209"; PURPLE = "#8250df"
GOLD = "#d9b44a"; SILVER = "#c9ccd1"; PCB = "#2b7a3d"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

LM, LP = -3.2, -2.2               # left rails: minus, plus
LH = [0, 1, 2, 3, 4]              # left half columns
RH = [7, 8, 9, 10, 11]            # right half columns
RM, RP = 13.2, 14.2               # right rails: minus, plus
ROWS = range(1, 44)

fig, ax = plt.subplots(figsize=(16, 14))
ax.set_xlim(-33, 23); ax.set_ylim(-1.8, 46.8); ax.set_aspect("equal"); ax.axis("off")


def rbox(x, y, w, h, fc, ec=INK, r=0.2, lw=1.0, z=3, alpha=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z, alpha=alpha))


def hole(x, y):
    ax.add_patch(FancyBboxPatch((x - 0.15, y - 0.15), 0.3, 0.3, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="#55524a", ec="none", zorder=1))


# ================================================================ breadboard
rbox(-4.1, 0.0, 19.4, 44.9, "#f3f1ea", ec="#cfc9b8", r=0.5, lw=1.2, z=0)
ax.add_patch(Rectangle((4.65, 0.4), 1.7, 44.1, fc="#e4e0d3", ec="none", zorder=0))          # middle channel
for x, c in ((LM - 0.55, BLUE), (LP + 0.55, RED), (RM - 0.55, BLUE), (RP + 0.55, RED)):
    ax.plot([x, x], [0.6, 44.3], color=c, lw=1.1, alpha=0.75, zorder=0)
for x in (LM, LP, RM, RP):
    for r in ROWS:
        if r % 6:                                   # rail holes come in groups of 5
            hole(x, r)
for x in LH + RH:
    for r in ROWS:
        hole(x, r)
for r in range(5, 44, 5):
    ax.text(-1.1, r, str(r), ha="center", va="center", fontsize=5.5, color="#9a9384")
ax.text(LM, 45.4, "−", ha="center", fontsize=13, weight="bold", color=BLUE)
ax.text(LP, 45.4, "+", ha="center", fontsize=13, weight="bold", color=RED)
ax.text(RM, 45.4, "−", ha="center", fontsize=13, weight="bold", color=BLUE)
ax.text(RP, 45.4, "+", ha="center", fontsize=13, weight="bold", color=RED)


def wire(pts, c, lw=3.0, label=None, lpos=None):
    """jumper wire: insulated core with bare metal tips in the holes"""
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color="#00000055", lw=lw + 1.6, solid_capstyle="round", solid_joinstyle="round", zorder=8)
    ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=8)
    for p in (pts[0], pts[-1]):
        ax.add_patch(Circle(p, 0.17, fc=SILVER, ec="#6e7781", lw=0.6, zorder=9))
    if label:
        x, y = lpos if lpos else ((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2)
        ax.text(x, y, label, fontsize=6.8, color=c, ha="center", va="center", zorder=10,
                bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.9))


def leg_marker(x, y, label=None, dx=0.4, ha="left", color="white"):
    """where a part's leg goes into the board (drawn on top of the part)"""
    ax.add_patch(Circle((x, y), 0.2, fc="#e8e8e8", ec="#3d444d", lw=0.8, zorder=7))
    if label:
        ax.text(x + dx, y, label, fontsize=6, color=color, ha=ha, va="center", zorder=7, weight="bold")


# ================================================================ Raspberry Pi Pico 2 (51 x 21 mm), rows 1-20
px0, px1 = 5.5 - 10.5 * MM, 5.5 + 10.5 * MM          # 21 mm wide, centred between the pin rows
py0, py1 = 10.5 - 25.5 * MM, 10.5 + 25.5 * MM        # 51 mm long
rbox(px0, py0, px1 - px0, py1 - py0, PCB, ec="#174d25", r=0.35, lw=1.2, z=3)
# castellated gold pads (pin 1, 3 ... square-ish) with plated holes
for r in range(1, 21):
    for x in (2, 9):
        ax.add_patch(FancyBboxPatch((x - 0.32, r - 0.3), 0.64, 0.6, boxstyle="round,pad=0,rounding_size=0.12",
                                    fc=GOLD, ec="#a8862c", lw=0.5, zorder=4))
        ax.add_patch(Circle((x, r), 0.17, fc="#4a3f22", zorder=5))
# micro-USB (overhangs the bottom edge)
ax.add_patch(Rectangle((5.5 - 4.0 * MM, py0 - 1.3 * MM), 8.0 * MM, 5.5 * MM, fc="#d7dadf", ec="#6e7781", lw=0.9, zorder=5))
ax.add_patch(Rectangle((5.5 - 3.0 * MM, py0 - 1.3 * MM), 6.0 * MM, 1.0 * MM, fc="#4d5359", ec="none", zorder=6))
# BOOTSEL button, LED, inductor, flash, crystal, RP2350, debug connector (kept in the middle strip,
# clear of the pin labels)
rbox(5.75, 2.25, 1.0, 1.0, "#e9e9e9", ec="#8c959f", r=0.1, z=5)
ax.add_patch(Circle((6.25, 2.75), 0.3, fc="#fafafa", ec="#c0c4c8", zorder=6))
ax.text(6.25, 3.45, "BOOTSEL", fontsize=3.8, color="white", ha="center", zorder=6)
ax.add_patch(Rectangle((4.45, 2.4), 0.3, 0.45, fc="#7ee787", ec="#2da44e", lw=0.6, zorder=6))
ax.text(4.6, 3.05, "LED", fontsize=3.6, color="white", ha="center", zorder=6)
rbox(4.6, 4.3, 1.3, 1.3, "#2b2f33", ec="#111", r=0.1, z=5)                   # inductor
rbox(4.75, 7.3, 1.5, 1.9, "#1e2124", ec="#111", r=0.05, z=5)                 # QSPI flash (SOIC-8)
for i in range(4):
    for sx in (4.6, 6.25):
        ax.add_patch(Rectangle((sx, 7.5 + i * 0.45), 0.15, 0.18, fc=SILVER, ec="none", zorder=5))
rbox(5.0, 10.0, 1.0, 0.55, "#d0d3d8", ec="#8c959f", r=0.08, z=5)              # crystal
c = 7 * MM
rbox(5.5 - c / 2, 12.6 - c / 2, c, c, "#1b1d20", ec="#000", r=0.08, z=5)      # RP2350A (7 x 7 mm QFN)
ax.text(5.5, 12.75, "RP2350", fontsize=5.0, color="#d0d0d0", ha="center", va="center", zorder=6)
ax.text(5.5, 12.2, "A2", fontsize=4.0, color="#9a9a9a", ha="center", va="center", zorder=6)
rbox(4.6, 19.3, 1.8, 0.85, "#f2f2f0", ec="#b8b8b8", r=0.08, z=5)             # 3-pin debug connector
ax.text(5.5, 18.75, "DEBUG", fontsize=3.8, color="white", ha="center", zorder=6)
ax.text(5.2, 17.0, "Pico", fontsize=8.5, color="white", ha="center", va="center", weight="bold", zorder=6)
rbox(6.0, 16.6, 0.75, 0.8, "white", ec="none", r=0.12, z=6)
ax.text(6.38, 17.0, "2", fontsize=7.5, color=PCB, ha="center", va="center", weight="bold", zorder=7)
# pin labels in silkscreen style, just inside the pads
left = {1: "40 VBUS", 2: "39 VSYS", 3: "38 GND", 4: "37 3V3_EN", 5: "36 3V3(OUT)", 6: "35 VREF", 7: "34 GP28", 8: "33 AGND",
        9: "32 GP27", 10: "31 GP26", 11: "30 RUN", 12: "29 GP22", 13: "28 GND", 14: "27 GP21", 15: "26 GP20", 16: "25 GP19",
        17: "24 GP18", 18: "23 GND", 19: "22 GP17", 20: "21 GP16"}
right = {1: "GP0 1", 2: "GP1 2", 3: "GND 3", 4: "GP2 4", 5: "GP3 5", 6: "GP4 6", 7: "GP5 7", 8: "GND 8", 9: "GP6 9",
         10: "GP7 10", 11: "GP8 11", 12: "GP9 12", 13: "GND 13", 14: "GP10 14", 15: "GP11 15", 16: "GP12 16",
         17: "GP13 17", 18: "GND 18", 19: "GP14 19", 20: "GP15 20"}
for r, t in left.items():
    ax.text(2.45, r, t, fontsize=4.8, color="white", va="center", zorder=6)
for r, t in right.items():
    ax.text(8.55, r, t, fontsize=4.8, color="white", va="center", ha="right", zorder=6)

# ================================================================ 4760 VGA adapter board
# Measured from the bench photo of 2026-10-14 (about 38 px per 0.1 in, board tilted ~2.3 degrees in the photo,
# corrected). The 7-pin header is in the column TWO holes left of the Pico's pins 21-27 (x = 0); the board's
# right edge just touches the Pico. Top edge is one straight line; the step is only on the bottom.
VG = "#17924a"; VG_TR = "#2fb466"; SILK = "#f4f4f4"
TOP, ARM_BOT, WIDE_BOT, STEP_X, LEFT_X, RIGHT_X = 21.0, 13.05, 8.4, -12.5, -25.8, 1.07
ax.add_patch(Polygon([(RIGHT_X, TOP), (RIGHT_X, ARM_BOT), (STEP_X, ARM_BOT), (STEP_X, WIDE_BOT), (LEFT_X, WIDE_BOT),
                      (LEFT_X, TOP)], closed=True, fc=VG, ec="#0b5e2d", lw=1.2, zorder=6, joinstyle="round"))
names = {20: "HSYNC", 19: "VSYNC", 18: "GND", 17: "L GREEN", 16: "H GREEN", 15: "BLUE", 14: "RED"}
# resistors R1-R4 (rows and pad positions measured; 1/4 W bodies, 6.4 mm long)
R = {1: (17.14, ["#e3c24a", "#7a4ea8", "#6b3a1e", None, "#c8a23a"]),     # 470 ohm: yellow violet brown . gold
     2: (15.74, ["#c8a23a", None, "#6b3a1e", "#e8742a", "#e8742a"]),     # 330 ohm, mounted the other way round
     3: (14.14, ["#e8742a", "#e8742a", "#6b3a1e", None, "#c8a23a"]),     # 330 ohm: orange orange brown . gold
     4: (12.64, ["#e8742a", "#e8742a", "#6b3a1e", None, "#c8a23a"])}
PL, PR = -17.7, -14.4                                  # resistor pad x positions
# traces (copper under solder mask: a lighter green)
def trace(pts):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=VG_TR, lw=1.1, zorder=7, solid_joinstyle="round")
for r in (20, 19, 18):
    trace([(0, r), (-19.6, r)])
for (r, jx), n in zip(((17, -13.9), (16, -13.6), (15, -13.3), (14, -12.9)), (1, 2, 3, 4)):
    trace([(0, r), (jx, r), (PR, R[n][0])])
    trace([(PL, R[n][0]), (-19.6, R[n][0])])
# header: 7 pins with silver solder blobs
for r, nm in names.items():
    ax.add_patch(Ellipse((0, r), 0.85, 0.62, fc="#c3c7cc", ec="#7d848c", lw=0.8, zorder=8))
    ax.add_patch(Circle((0, r), 0.16, fc="#8a9097", zorder=9))
    ax.text(-2.3, r + 0.46, nm, fontsize=13.5, color=SILK, ha="right", va="center", zorder=8, family="DejaVu Sans Mono")
# resistors
for n, (y, bands) in R.items():
    for x in (PL, PR):
        ax.add_patch(Circle((x, y), 0.3, fc="#c3c7cc", ec="#7d848c", lw=0.6, zorder=8))
    ax.plot([PL, PR], [y, y], color="#b9bec5", lw=1.4, zorder=8)
    ax.add_patch(Rectangle((-17.5, y - 0.62), 2.8, 0.1, fc=SILK, ec="none", zorder=7))         # silk outline edge
    rbox(-17.35, y - 0.48, 2.55, 0.96, "#e3c79a", ec="#a8875a", r=0.42, lw=0.6, z=9)           # body
    for k, col in enumerate(bands):
        if col:
            ax.add_patch(Rectangle((-16.95 + k * 0.42, y - 0.46), 0.2, 0.92, fc=col, ec="none", zorder=10))
    ax.text(-16.05, y - 0.85, f"R{n}", fontsize=5.5, color=SILK, ha="center", va="center", zorder=8)
# silkscreen text
ax.text(-19.7, 17.55, "102793344A_P2_250725", fontsize=8.5, color=SILK, rotation=270, ha="center", va="center",
        zorder=8, family="DejaVu Sans Mono")
ax.text(-19.75, 9.45, "4760 VGA Adapter Board\nV. Hunter Adams", fontsize=7.0, color=SILK, ha="left", va="center",
        zorder=8, family="DejaVu Sans Mono", linespacing=1.15)
# right-angle DE-15 (VGA) connector: orange mounting plate with 2 eyelets, gold pins, steel flange, D-shell
ax.add_patch(Rectangle((-24.4, 8.8), 4.3, 12.56, fc="#d4852b", ec="#a8661c", lw=1, zorder=7))
for yy in (20.35, 10.05):
    ax.add_patch(Circle((-22.25, yy), 0.68, fc="#cfd2d6", ec="#6e7781", lw=1, zorder=8))
    ax.add_patch(Circle((-22.25, yy), 0.32, fc="#2a2d31", zorder=9))
ax.add_patch(Rectangle((-25.6, 12.6), 0.9, 6.5, fc="#2b2d31", ec="#111", lw=0.8, zorder=8))      # black insulator
for row, (xe, dy) in enumerate(((-20.95, 0.0), (-21.55, 0.45), (-22.15, 0.0))):                  # 3 rows of 5 pins
    for k in range(5):
        yy = 13.55 + k * 0.9 + dy + row * 0.12
        ax.plot([-24.7, xe - 0.35, xe], [yy, yy, yy - 0.18], color="#d8b24a", lw=1.5, zorder=9,
                solid_capstyle="round", solid_joinstyle="round")
        ax.add_patch(Circle((xe, yy - 0.18), 0.13, fc="#a8862c", zorder=9))
ax.add_patch(Rectangle((-28.3, 8.7), 2.7, 13.9, fc="#d6d9dd", ec="#6e7781", lw=1.2, zorder=8))   # steel flange
for yy in (21.7, 9.6):
    ax.add_patch(Circle((-26.7, yy), 0.55, fc="#a2a8ae", ec="#57606a", lw=1, zorder=9))
ax.add_patch(FancyBboxPatch((-31.4, 12.8), 3.1, 6.8, boxstyle="round,pad=0,rounding_size=0.6", fc="#c4c8cd",
                            ec="#6e7781", lw=1.2, zorder=8))                                       # D-shell
ax.add_patch(FancyBboxPatch((-31.1, 13.3), 2.4, 5.8, boxstyle="round,pad=0,rounding_size=0.5", fc="#9ba1a8",
                            ec="none", zorder=9, alpha=0.6))

# ================================================================ reset button (optional): RUN row 11, GND row 13
rbox(-0.65, 10.6, 1.3, 2.4, "#2d3136", ec="#111", r=0.12, z=5)
rbox(-0.62, 12.55, 1.24, 0.42, "#c6c9cd", ec="none", r=0.08, z=5)
rbox(-0.62, 10.63, 1.24, 0.42, "#c6c9cd", ec="none", r=0.08, z=5)
rbox(-0.32, 11.2, 0.64, 1.25, "#16181b", ec="#000", r=0.1, z=6)
leg_marker(0, 11); leg_marker(0, 13)

# ================================================================ Bourns PEC11 encoder: A C B in the right half, switch legs in the left half
# body 13.2 mm across the pin rows x 12.5 mm, centred between the two leg lines (14.5 mm apart)
ex, ey = 4.0, 25.0
bw, bh = 13.2 * MM, 12.5 * MM
ax.add_patch(Rectangle((ex - bw / 2 - 0.15, ey - 1.0), 0.5, 2.0, fc="#b9bec5", ec="#6e7781", lw=0.6, zorder=4))   # mounting tabs
ax.add_patch(Rectangle((ex + bw / 2 - 0.35, ey - 1.0), 0.5, 2.0, fc="#b9bec5", ec="#6e7781", lw=0.6, zorder=4))
rbox(ex - bw / 2, ey - bh / 2, bw, bh, "#cfd3d8", ec="#6e7781", r=0.25, lw=1, z=5)                                 # steel frame
rbox(ex - bw / 2 + 0.35, ey - bh / 2 + 0.35, bw - 0.7, bh - 0.7, "#2a2d31", ec="#111", r=0.2, z=5)                  # black housing
# knob: black, ribbed, white pointer line (as in the photo)
kr = 15.0 * MM / 2
ax.add_patch(Circle((ex, ey), kr, fc="#1d1f22", ec="#000", lw=1, zorder=6))
for k in range(18):
    a = 2 * math.pi * k / 18
    ax.plot([ex + (kr - 0.45) * math.cos(a), ex + kr * math.cos(a)], [ey + (kr - 0.45) * math.sin(a), ey + kr * math.sin(a)],
            color="#3a3e43", lw=1.2, zorder=6)
ax.add_patch(Circle((ex, ey), kr - 0.5, fc="#26292d", ec="#3a3e43", lw=0.8, zorder=6))
ax.add_patch(Polygon([(ex - 0.18, ey - 0.2), (ex + 0.18, ey - 0.2), (ex + 0.12, ey + kr - 0.6), (ex - 0.12, ey + kr - 0.6)],
                     fc="#f0f0f0", ec="none", zorder=7))
leg_marker(7, 26, "A", color=INK); leg_marker(7, 25, "C", color=INK); leg_marker(7, 24, "B", color=INK)
leg_marker(1, 26); leg_marker(1, 24)
for r in (26, 24):
    ax.text(1.0, r + (0.62 if r == 26 else -0.62), "switch", fontsize=5.8, ha="center", va="center", weight="bold", zorder=11, color=INK,
            bbox=dict(fc="white", ec="none", pad=0.3, alpha=0.9))

# ================================================================ MCP4822 (PDIP-8), straddling the gap, pin-1 end DOWN
dw, dl = 6.35 * MM, 9.8 * MM
dcx, dcy = 5.5, 31.5
for r in (30, 31, 32, 33):                                                                   # legs
    ax.add_patch(Rectangle((4.0 - 0.12, r - 0.12), 0.65, 0.24, fc=SILVER, ec="#8c959f", lw=0.4, zorder=4))
    ax.add_patch(Rectangle((7.0 - 0.53, r - 0.12), 0.65, 0.24, fc=SILVER, ec="#8c959f", lw=0.4, zorder=4))
rbox(dcx - dw / 2, dcy - dl / 2, dw, dl, "#212327", ec="#000", r=0.12, lw=1, z=5)
ax.add_patch(Wedge((dcx, dcy - dl / 2), 0.38, 0, 180, fc="#121315", ec="none", zorder=6))  # end notch
ax.add_patch(Circle((dcx + 0.55, dcy - dl / 2 + 0.55), 0.17, fc="#3a3d42", ec="#111", lw=0.5, zorder=6))  # pin-1 dot
ax.text(dcx, dcy + 0.25, "MCP4822", fontsize=5.0, color="#c8c8c8", ha="center", va="center", rotation=90, zorder=6)
for r, t in {30: "8", 31: "7", 32: "6", 33: "5"}.items():
    ax.text(4.32, r, t, fontsize=5.2, color="white", va="center", ha="left", zorder=7)
for r, t in {30: "1", 31: "2", 32: "3", 33: "4"}.items():
    ax.text(6.68, r, t, fontsize=5.2, color="white", va="center", ha="right", zorder=7)

# ================================================================ Same Sky SJ1-3553NG jack, opening pointing LEFT
# body 11.5 mm deep x 12 mm wide; barrel 7 mm diameter sticks out 3.5 mm; legs: 1 sleeve 3 mm behind the front,
# 2 tip and 3 ring 8 mm behind the front and 10 mm apart; plastic pegs beside pin 1
front = 0 - 3.0 * MM
jy = 38.0
rbox(front, jy - 6.0 * MM, 11.5 * MM, 12.0 * MM, "#1f2124", ec="#000", r=0.1, lw=1, z=5, alpha=0.82)
ax.add_patch(Rectangle((front + 6.5 * MM, jy - 6.0 * MM), 0.35, 12.0 * MM, fc="#2c2f33", ec="none", zorder=5))   # moulding line
ax.add_patch(Rectangle((front - 3.5 * MM, jy - 3.5 * MM), 3.5 * MM, 7.0 * MM, fc="#2a2d31", ec="#000", lw=1, zorder=5))
ax.add_patch(Ellipse((front - 3.5 * MM, jy), 0.55, 7.0 * MM, fc="#1b1d20", ec="#000", lw=1, zorder=6))
ax.add_patch(Ellipse((front - 3.5 * MM, jy), 0.35, 3.6 * MM, fc="#000", ec="#555", lw=0.6, zorder=6))
for r in (36, 40):
    ax.add_patch(Circle((0, r), 0.28, fc="#3d4249", ec="#6e7781", lw=0.6, zorder=7))      # plastic pegs
leg_marker(2, 36, "2 tip", dx=0.3); leg_marker(0, 38, "1 sleeve", dx=0.3); leg_marker(2, 40, "3 ring", dx=0.3)

# ================================================================ wires
wire([(1, 3), (LM, 3)], BLACK, label="GND", lpos=(-1.0, 3.6))
wire([(1, 5), (LP, 5)], RED, label="3.3 V", lpos=(-0.6, 5.6))
wire([(10, 3), (RM, 3)], BLACK, label="GND", lpos=(11.6, 3.6))
wire([(LP, 28), (RP, 28)], RED, lw=2.6, label="3.3 V", lpos=(5.5, 28.0))
wire([(10, 4), (10, 22.0), (8, 22.0), (8, 26)], GREEN)
wire([(11, 5), (11, 22.8), (9, 22.8), (9, 24)], GREEN)
wire([(10, 25), (RM, 25)], BLACK, lw=2.6, label="C→GND", lpos=(12.0, 25.5))
wire([(11, 6), (12.2, 6), (12.2, 21.3), (0, 21.3), (0, 26)], PURPLE)
wire([(0, 24), (LM, 24)], BLACK, lw=2.6, label="SW→GND", lpos=(-1.6, 24.55))
wire([(RP, 30), (8, 30)], RED, lw=2.6, label="VDD", lpos=(12.6, 30.5))
wire([(11, 7), (12.6, 7), (12.6, 31), (9, 31)], BLUE)
wire([(11, 9), (12.9, 9), (12.9, 32), (10, 32)], BLUE)
wire([(10, 10), (11.6, 10), (11.6, 33), (8, 33)], BLUE)
wire([(3, 31), (LM, 31)], BLACK, lw=2.6, label="VSS→GND", lpos=(-1.0, 31.55))
wire([(3, 33), (LM, 33)], BLACK, lw=2.6, label="LDAC→GND", lpos=(-1.0, 33.55))
wire([(2, 30), (2, 34.6), (4, 34.6), (4, 36)], ORANGE, label="VOUTA→tip", lpos=(2.0, 33.9))
wire([(4, 38), (4.0, 41.8), (LM, 41.8), (LM, 39.0)], BLACK, lw=2.6, label="sleeve→GND", lpos=(0.6, 41.8))

# ================================================================ notes
note = dict(fontsize=7.0, va="center", color=INK)
ax.text(16.0, 31.5, "DAC pins\n1 VDD     8 VOUTA\n2 CS       7 VSS\n3 SCK     6 VOUTB\n4 SDI      5 LDAC", fontsize=7.3, va="center",
        bbox=dict(fc="white", ec="#d0d7de"))
for r, t, c in [(3, "GND  →  right − rail", BLACK), (4, "GP2  →  encoder A", GREEN), (5, "GP3  →  encoder B", GREEN),
                (6, "GP4  →  encoder switch", PURPLE), (7, "GP5  →  DAC pin 2 (CS)", BLUE), (9, "GP6  →  DAC pin 3 (SCK)", BLUE),
                (10, "GP7  →  DAC pin 4 (SDI)", BLUE)]:
    ax.text(15.6, r, t, fontsize=7.5, color=c, va="center")
ax.set_title("Digital Galton Board: Breadboard Wiring Layout (Raspberry Pi Pico 2)", fontsize=12, weight="bold", pad=4)
fig.savefig(f"{OUT}/lab2-wiring-layout.png", dpi=220, bbox_inches="tight")
print("done")
