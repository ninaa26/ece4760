#!/usr/bin/env python3
"""Breadboard view of the Lab 1 birdsong build, as wired and tested on the
bench (2026-09-25).

    python3 make_breadboard.py OUTDIR      # writes lab1_breadboard.svg (+ .png on macOS)

Every hole position below is a real breadboard hole (column 1-63, row a-j).
Parts are drawn to look like the real ones; the keypad, slider and speaker are
off the board and scaled down to fit.
"""
import os, subprocess, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
P = 18                      # one hole pitch (0.1 in) in px
X0 = 70                     # x of column 1
W, H = 1250, 880

def X(col):
    return X0 + (col - 1) * P

# rows ------------------------------------------------------------------
Y = {"T+": 230, "T-": 248}
for i, r in enumerate("abcde"):
    Y[r] = 284 + i * P
for i, r in enumerate("fghij"):
    Y[r] = Y["e"] + 3 * P + i * P          # the centre gap is 0.3 in
Y["B-"], Y["B+"] = Y["j"] + 2 * P, Y["j"] + 3 * P
BOARD = (X0 - 26, Y["T+"] - 22, X(63) + 26 - (X0 - 26), Y["B+"] + 20 - (Y["T+"] - 22))

def H_(col, row):
    return X(col), Y[row]

svg = []
def add(s):
    svg.append(s)

# colours ---------------------------------------------------------------
C = dict(
    v33="#d62728", gnd="#1f1f1f", cs="#ff7f0e", sck="#f2c500", sdi="#1f77d4",
    adc="#8e44ad", aud="#8c564b", kcol="#2ca02c", krow="#f7f7f7", probe="#7f7f7f",
)
OUTLINE = {"krow": "#9a9a9a", "sck": "#a88800"}

def wire(a, b, color, bulge=0.18, key=None, width=4.2, down=False):
    """Jumper wire from hole a to hole b: a gentle arc with an outline and
    little metal pins at both ends. down=True always bows the arc downward."""
    (x1, y1), (x2, y2) = a, b
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = max((dx * dx + dy * dy) ** 0.5, 1)
    k = min(bulge * L, 60)
    nx, ny = -dy / L, dx / L
    if down and ny < 0:
        nx, ny = -nx, -ny
    cx, cy = mx + nx * k, my + ny * k
    d = f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f}"
    ol = OUTLINE.get(key, "#000000")
    add(f'<path d="{d}" fill="none" stroke="{ol}" stroke-opacity="0.55" stroke-width="{width+2}" stroke-linecap="round"/>')
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')
    for x, y in (a, b):
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#c8c8c8" stroke="#555" stroke-width="0.8"/>')

def text(x, y, s, size=11, anchor="start", color="#222", weight="normal", rot=None, family="Arial"):
    tr = f' transform="rotate({rot} {x} {y})"' if rot is not None else ""
    add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" text-anchor="{anchor}" '
        f'fill="{color}" font-weight="{weight}"{tr}>{s}</text>')

def label(x, y, lines, tx, ty, anchor="start", below=False):
    """Part label with a thin leader line to the part at (x,y). The leader
    starts at the label's left edge, or under the text when below=True."""
    if below:
        sx, sy = tx + 4, ty + 4 + (len(lines) - 1) * 13 + 6
    else:
        sx, sy = tx, ty
    add(f'<line x1="{sx}" y1="{sy}" x2="{x}" y2="{y}" stroke="#666" stroke-width="0.8"/>')
    for i, s in enumerate(lines):
        text(tx + (4 if anchor == "start" else -4), ty + 4 + i * 13, s, 11 if i == 0 else 9.5,
             anchor, "#111" if i == 0 else "#555", "bold" if i == 0 else "normal")

# ---------------------------------------------------------------- canvas
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 36, "Lab 1 birdsong synthesizer: breadboard wiring", 18, weight="bold")
text(40, 56, "Raspberry Pi Pico 2 + MCP4822 DAC + 3.5 mm jack + 10 kΩ slide pot + 3×4 keypad. "
     "Hole positions are real; off-board parts are scaled down.", 11, color="#555")

# ---------------------------------------------------------------- breadboard
bx, by, bw, bh = BOARD
add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8" fill="#f4f1ea" stroke="#cfc9bb"/>')
gap_y = (Y["e"] + Y["f"]) / 2
add(f'<rect x="{bx}" y="{gap_y-7}" width="{bw}" height="14" fill="#e6e1d5"/>')
for rail, col in (("T+", C["v33"]), ("T-", "#1f5fbf"), ("B-", "#1f5fbf"), ("B+", C["v33"])):
    off = -10 if rail in ("T+", "B-") and rail == "T+" else (10 if rail == "B+" else (10 if rail == "T-" else -10))
    add(f'<line x1="{X(1)}" y1="{Y[rail]+off}" x2="{X(63)}" y2="{Y[rail]+off}" stroke="{col}" stroke-width="1.4"/>')
    text(bx + 8, Y[rail] + 4, "+" if "+" in rail else "−", 13, color=col, weight="bold")
    text(bx + bw - 14, Y[rail] + 4, "+" if "+" in rail else "−", 13, color=col, weight="bold")
for col in range(1, 64):
    for r in "abcdefghij":
        add(f'<rect x="{X(col)-2.6}" y="{Y[r]-2.6}" width="5.2" height="5.2" rx="1" fill="#3b3b3b"/>')
    if col % 6:
        for rail in ("T+", "T-", "B-", "B+"):
            add(f'<rect x="{X(col)-2.6}" y="{Y[rail]-2.6}" width="5.2" height="5.2" rx="1" fill="#3b3b3b"/>')
    if col % 5 == 0 or col == 1:
        text(X(col), Y["a"] - 10, str(col), 8, "middle", "#8a8578")
        text(X(col), Y["j"] + 16, str(col), 8, "middle", "#8a8578")
for r in "abcdefghij":
    text(bx + 12, Y[r] + 3, r, 8, "middle", "#8a8578")
    text(bx + bw - 12, Y[r] + 3, r, 8, "middle", "#8a8578")

# ---------------------------------------------------------------- Pico 2
# USB to the left, so pins 1-20 run along row h and pins 40-21 along row c.
top_pins = {41 - k: k for k in range(1, 21)}       # pin -> column (row c)
bot_pins = {k: k for k in range(1, 21)}            # pin -> column (row h)
names = {1: "GP0", 2: "GP1", 3: "GND", 4: "GP2", 5: "GP3", 6: "GP4", 7: "GP5", 8: "GND",
         9: "GP6", 10: "GP7", 11: "GP8", 12: "GP9", 13: "GND", 14: "GP10", 15: "GP11",
         16: "GP12", 17: "GP13", 18: "GND", 19: "GP14", 20: "GP15", 21: "GP16", 22: "GP17",
         23: "GND", 24: "GP18", 25: "GP19", 26: "GP20", 27: "GP21", 28: "GND", 29: "GP22",
         30: "RUN", 31: "GP26", 32: "GP27", 33: "AGND", 34: "GP28", 35: "VREF", 36: "3V3",
         37: "3V3_EN", 38: "GND", 39: "VSYS", 40: "VBUS"}
used = {3, 4, 7, 9, 10, 12, 14, 15, 16, 17, 19, 20, 28, 30, 31, 36, 38}
px0, px1 = X(1) - 0.9 * P, X(20) + 0.7 * P
py0, py1 = Y["c"] - 0.62 * P, Y["h"] + 0.62 * P
add(f'<rect x="{px0-22}" y="{(py0+py1)/2-15}" width="26" height="30" rx="3" fill="#b9bcc0" stroke="#7d8084"/>')
add(f'<rect x="{px0-22}" y="{(py0+py1)/2-9}" width="10" height="18" rx="2" fill="#8e9195"/>')
add(f'<rect x="{px0}" y="{py0}" width="{px1-px0}" height="{py1-py0}" rx="6" fill="#1f8a4c" stroke="#15623a"/>')
for pin, col in list(top_pins.items()) + list(bot_pins.items()):
    row = "c" if pin > 20 else "h"
    x, y = X(col), Y[row]
    add(f'<circle cx="{x}" cy="{y}" r="5.2" fill="#d9b44a" stroke="#9c7b22" stroke-width="0.8"/>')
    add(f'<circle cx="{x}" cy="{y}" r="2.2" fill="#6b5412"/>')
    nm = names[pin]
    colr = "#ffffff" if pin in used else "#9fd4b3"
    wt = "bold" if pin in used else "normal"
    if row == "c":
        text(x + 3, y + 10, f"{nm}", 7.5, "end", colr, wt, rot=-90)
    else:
        text(x + 3, y - 10, f"{nm}", 7.5, "start", colr, wt, rot=-90)
# chip, flash, LED, BOOTSEL, silkscreen
cx_ = X(9)
add(f'<rect x="{cx_}" y="{Y["e"]-4}" width="44" height="44" rx="3" fill="#222" stroke="#000"/>')
text(cx_ + 22, Y["e"] + 21, "RP2350", 7.5, "middle", "#bbb")
add(f'<rect x="{X(14)}" y="{Y["e"]+4}" width="22" height="16" rx="2" fill="#2a2a2a"/>')
add(f'<rect x="{X(3)-6}" y="{Y["e"]+2}" width="14" height="14" rx="2" fill="#eeeeee" stroke="#999"/>')
add(f'<circle cx="{X(3)+1}" cy="{Y["e"]+9}" r="4" fill="#ffffff" stroke="#bbb"/>')
text(X(3) + 1, Y["e"] + 28, "BOOTSEL", 6.5, "middle", "#e8f5ec")
add(f'<rect x="{X(2)-4}" y="{Y["f"]-4}" width="8" height="5" fill="#9cff9c" stroke="#3a3"/>')
text(X(2) + 8, Y["f"] + 1, "LED GP25", 6.5, "start", "#e8f5ec")
text(X(17), Y["e"] + 22, "Pico 2", 15, "middle", "#ffffff", "bold")
text(X(17), Y["e"] + 34, "Raspberry Pi", 7.5, "middle", "#e8f5ec")

# ---------------------------------------------------------------- MCP4822
# notch to the left: pins 1-4 along row f (left to right), 5-8 along row e (right to left)
dac = {1: (26, "f"), 2: (27, "f"), 3: (28, "f"), 4: (29, "f"),
       5: (29, "e"), 6: (28, "e"), 7: (27, "e"), 8: (26, "e")}
dnames = {1: "VDD", 2: "CS", 3: "SCK", 4: "SDI", 5: "LDAC", 6: "VOUTB", 7: "VSS", 8: "VOUTA"}
for pin, (col, row) in dac.items():
    add(f'<rect x="{X(col)-3}" y="{Y[row]-4}" width="6" height="8" fill="#c9c9c9" stroke="#777" stroke-width="0.6"/>')
dx0, dx1 = X(26) - 0.55 * P, X(29) + 0.55 * P
add(f'<rect x="{dx0}" y="{Y["e"]+3}" width="{dx1-dx0}" height="{Y["f"]-Y["e"]-6}" rx="2" fill="#262626" stroke="#000"/>')
add(f'<path d="M{dx0},{gap_y-6} A6,6 0 0 1 {dx0},{gap_y+6}" fill="#555"/>')
add(f'<circle cx="{X(26)}" cy="{Y["f"]-9}" r="2" fill="#888"/>')
text((dx0 + dx1) / 2 + 3, gap_y + 3, "MCP4822", 7.5, "middle", "#ddd", "bold")
for pin, (col, row) in dac.items():
    text(X(col), Y[row] + (-6 if row == "f" else 13), str(pin), 7, "middle", "#bbb")

# ---------------------------------------------------------------- audio jack (SJ1-3553NG)
# mouth facing down, straddling the gap: pins 2 (tip) and 3 (ring) at the back in row e,
# pin 1 (sleeve) near the mouth in row g
jack = {2: (33, "e"), 3: (37, "e"), 1: (35, "g")}
jx0, jx1 = X(32) + 4, X(38) - 4
jy0, jy1 = Y["d"] + 4, Y["i"] - 2
add(f'<rect x="{jx0}" y="{jy0}" width="{jx1-jx0}" height="{jy1-jy0}" rx="3" fill="#1c1c1c" stroke="#000"/>')
add(f'<rect x="{X(35)-13}" y="{jy1-6}" width="26" height="14" rx="3" fill="#111" stroke="#000"/>')
add(f'<circle cx="{X(35)}" cy="{jy1+2}" r="6" fill="#444" stroke="#000"/>')
for pin, (col, row) in jack.items():
    add(f'<rect x="{X(col)-3}" y="{Y[row]-3}" width="6" height="6" fill="#c9c9c9" stroke="#777" stroke-width="0.6"/>')
    text(X(col), Y[row] + (14 if row == "g" else -7), str(pin), 8, "middle", "#eee", "bold")
text(X(35), Y["e"] + 26, "SJ1-3553NG", 7, "middle", "#aaa")
# speaker plug and cable
add(f'<rect x="{X(35)-5}" y="{jy1+8}" width="10" height="40" fill="#d0d0d0" stroke="#888"/>')
for yy in (jy1 + 20, jy1 + 30):
    add(f'<rect x="{X(35)-5}" y="{yy}" width="10" height="3" fill="#222"/>')
add(f'<rect x="{X(35)-8}" y="{jy1+48}" width="16" height="36" rx="3" fill="#2b2b2b"/>')
add(f'<path d="M{X(35)},{jy1+84} C{X(35)},{jy1+120} {X(34)},{jy1+130} {X(34)},{jy1+150}" fill="none" stroke="#2b2b2b" stroke-width="4"/>')
spx, spy = X(34), jy1 + 150
add(f'<rect x="{spx-40}" y="{spy}" width="80" height="96" rx="10" fill="#333" stroke="#111"/>')
add(f'<circle cx="{spx}" cy="{spy+52}" r="30" fill="#555" stroke="#222" stroke-width="2"/>')
add(f'<circle cx="{spx}" cy="{spy+52}" r="11" fill="#2a2a2a"/>')
add(f'<circle cx="{spx}" cy="{spy+17}" r="6" fill="#555"/>')

# ---------------------------------------------------------------- slide pot (Adafruit 4219)
# pins 1 and 2 at the left end, pin 3 alone at the right end
sx0, sx1, sy = X(3), X(28), 96
add(f'<rect x="{sx0}" y="{sy}" width="{sx1-sx0}" height="30" rx="3" fill="#2b2b2b" stroke="#000"/>')
add(f'<rect x="{sx0+14}" y="{sy+13}" width="{sx1-sx0-28}" height="4" rx="2" fill="#777"/>')
kx = X(12)
add(f'<rect x="{kx-14}" y="{sy-8}" width="28" height="46" rx="4" fill="#111" stroke="#000"/>')
add(f'<line x1="{kx}" y1="{sy-4}" x2="{kx}" y2="{sy+34}" stroke="#fff" stroke-width="2"/>')
pot = {1: (sx0 + 12, sy + 36), 2: (sx0 + 30, sy + 36), 3: (sx1 - 12, sy + 36)}
for pin, (x, y) in pot.items():
    add(f'<rect x="{x-3}" y="{y-6}" width="6" height="10" fill="#c9c9c9" stroke="#777" stroke-width="0.6"/>')
    text(x, y + 16, str(pin), 9, "middle", "#333", "bold")

# ---------------------------------------------------------------- keypad (header plugged into row j, cols 44-51)
kcols = {"Col1": 44, "Col2": 45, "Col3": 46, "Row1": 47, "Row2": 48, "Row3": 49, "Row4": 50, "NC": 51}
kx0, kx1 = X(41), X(55)
ky0 = Y["B+"] + 50
add(f'<rect x="{kx0}" y="{ky0}" width="{kx1-kx0}" height="236" rx="8" fill="#222" stroke="#000"/>')
for nm, col in kcols.items():
    add(f'<line x1="{X(col)}" y1="{Y["j"]}" x2="{X(col)}" y2="{ky0+4}" stroke="#b9b9b9" stroke-width="2.4"/>')
    text(X(col) + 3, ky0 + 10, nm, 7.5, "start", "#ddd", rot=90)
add(f'<rect x="{X(44)-6}" y="{ky0-6}" width="{X(51)-X(44)+12}" height="8" fill="#111"/>')
keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"]
kw, kh = 50, 34
gx0 = (kx0 + kx1) / 2 - 1.5 * kw - 12
for i, k in enumerate(keys):
    r, c = divmod(i, 3)
    x = gx0 + c * (kw + 12)
    y = ky0 + 52 + r * (kh + 10)
    add(f'<rect x="{x}" y="{y}" width="{kw}" height="{kh}" rx="5" fill="#3a3a3a" stroke="#555"/>')
    text(x + kw / 2, y + 24, k, 18, "middle", "#f2f2f2", "bold")

# ---------------------------------------------------------------- resistors (4 x 330 ohm)
# one per keypad row: from the keypad-row strip to a free strip 5 columns right
res = [(47, 52, "f"), (48, 53, "g"), (49, 54, "h"), (50, 55, "i")]
def resistor(c1, c2, row):
    x1, x2, y = X(c1), X(c2), Y[row]
    add(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#9a9a9a" stroke-width="1.6"/>')
    mx = (x1 + x2) / 2
    add(f'<rect x="{mx-16}" y="{y-6}" width="32" height="12" rx="6" fill="#e3c99a" stroke="#b09060"/>')
    for i, colr in enumerate(("#ff8c00", "#ff8c00", "#7b3f00", "#c8a200")):
        add(f'<rect x="{mx-10+i*6}" y="{y-6}" width="3" height="12" fill="{colr}"/>')
    for x in (x1, x2):
        add(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#c8c8c8" stroke="#555" stroke-width="0.8"/>')
for c1, c2, row in res:
    resistor(c1, c2, row)

# ---------------------------------------------------------------- reset button (RUN pin 30 -> GND pin 28)
add(f'<rect x="{X(11)-4}" y="{Y["a"]-8}" width="{X(13)-X(11)+8}" height="16" rx="2" fill="#2e2e2e" stroke="#000"/>')
add(f'<circle cx="{X(12)}" cy="{Y["a"]}" r="5" fill="#d33"/>')
for c in (11, 13):
    add(f'<circle cx="{X(c)}" cy="{Y["a"]}" r="2" fill="#c8c8c8"/>')

# ---------------------------------------------------------------- wires
w = wire
# power
w(H_(3, "a"), H_(3, "T-"), C["gnd"], 0.0)                     # Pico pin 38 GND -> top -
w(H_(5, "a"), H_(5, "T+"), C["v33"], 0.0)                     # Pico pin 36 3V3 -> top +
w(H_(3, "j"), H_(3, "B-"), C["gnd"], 0.0)                     # Pico pin 3 GND -> bottom -
w(H_(61, "T+"), H_(61, "B+"), C["v33"], -0.08)                # join the + rails
w(H_(62, "T-"), H_(62, "B-"), C["gnd"], 0.08)                 # join the - rails
# slide pot
w(pot[1], H_(7, "T+"), C["v33"], 0.15)
w(pot[2], H_(10, "a"), C["adc"], -0.12, key="adc")
w(pot[3], H_(25, "T-"), C["gnd"], -0.1)
# DAC
w(H_(26, "j"), H_(26, "B+"), C["v33"], 0.0)                   # VDD
w(H_(27, "b"), H_(27, "T-"), C["gnd"], 0.0)                   # VSS
w(H_(29, "b"), H_(29, "T-"), C["gnd"], 0.0)                   # LDAC
w(H_(7, "i"), H_(27, "h"), C["cs"], 0.05, down=True)                    # GP5 -> CS
w(H_(9, "i"), H_(28, "i"), C["sck"], 0.045, key="sck", down=True)        # GP6 -> SCK
w(H_(10, "i"), H_(29, "g"), C["sdi"], 0.04, down=True)                  # GP7 -> SDI
# audio: VOUTB -> jack tip and ring, sleeve -> ground
w(H_(28, "c"), H_(33, "c"), C["aud"], 0.25)
w(H_(33, "b"), H_(37, "b"), C["aud"], 0.3)
w(H_(35, "j"), H_(32, "B-"), C["gnd"], 0.2)
# keypad columns: plain wires to GP13, GP14, GP15
w(H_(44, "h"), H_(17, "j"), C["kcol"], 0.07, down=True)
w(H_(45, "i"), H_(19, "j"), C["kcol"], 0.075, down=True)
w(H_(46, "g"), H_(20, "j"), C["kcol"], 0.08, down=True)
# keypad rows: through the resistors to GP9..GP12
for (c1, c2, row), pico_col in zip(res, (12, 14, 15, 16)):
    w(H_(c2, "j"), H_(pico_col, "j"), C["krow"], 0.085 + 0.004 * (pico_col - 12), key="krow", down=True)
# scope probe points
w(H_(4, "j"), (X(4), Y["B+"] + 58), C["probe"], 0.0)
w(H_(37, "a"), (X(41), Y["T+"] - 30), C["probe"], 0.1)
add(f'<rect x="{X(4)-8}" y="{Y["B+"]+58}" width="16" height="22" rx="3" fill="#6b6b6b"/>')
text(X(4) + 14, Y["B+"] + 72, "scope: ISR timing (GP2)", 10, color="#333")
add(f'<rect x="{X(41)-8}" y="{Y["T+"]-52}" width="16" height="22" rx="3" fill="#6b6b6b"/>')
text(X(41) + 14, Y["T+"] - 38, "scope: DAC output (VOUTB)", 10, color="#333")

# ---------------------------------------------------------------- part labels
label(sx1, sy + 15, ["Slide pot, 10 kΩ linear (Adafruit 4219)",
                     "pin 1 → 3.3 V · pin 2 (wiper) → GP26 · pin 3 → GND"], sx1 + 30, sy + 8)
label(X(12), Y["a"] - 8, ["Reset button", "RUN (pin 30) → GND (pin 28)"], X(14) + 4, Y["T+"] - 42)
label(X(27.5), Y["e"] + 4, ["MCP4822 DAC", "1 VDD · 2 CS · 3 SCK · 4 SDI",
                            "5 LDAC · 6 VOUTB · 7 VSS · 8 VOUTA"], X(29), 140, below=True)
label(X(35), Y["d"] + 6, ["3.5 mm jack (SJ1-3553NG)", "2 tip + 3 ring → VOUTB",
                          "1 sleeve → GND"], X(40), 140, below=True)
label(X(52), Y["f"] - 6, ["4 × 330 Ω resistors", "orange-orange-brown",
                          "one per keypad row"], X(52), 140, below=True)
label(kx1, ky0 + 110, ["3×4 keypad", "Col1 Col2 Col3 Row1–4 NC",
                       "rows via 330 Ω → GP9–GP12", "columns → GP13–GP15"],
      kx1 + 16, ky0 + 110)
text(spx, spy + 116, "Speaker", 11, "middle", "#111", "bold")

# ---------------------------------------------------------------- legend
lx, ly = 40, Y["B+"] + 110
add(f'<rect x="{lx}" y="{ly}" width="380" height="186" rx="8" fill="#fafafa" stroke="#ddd"/>')
text(lx + 14, ly + 22, "Wire colours", 12, weight="bold")
items = [("v33", "3.3 V (Pico pin 36 → + rails)"), ("gnd", "Ground (− rails)"),
         ("cs", "GP5 → DAC CS"), ("sck", "GP6 → DAC SCK"), ("sdi", "GP7 → DAC SDI"),
         ("adc", "Slider wiper → GP26 (ADC0)"), ("aud", "DAC VOUTB → jack"),
         ("kcol", "Keypad columns → GP13–15"), ("krow", "Keypad rows (via 330 Ω) → GP9–12"),
         ("probe", "Oscilloscope test points")]
for i, (k, s) in enumerate(items):
    c, r = divmod(i, 5)
    xx, yy = lx + 16 + c * 188, ly + 44 + r * 28
    add(f'<line x1="{xx}" y1="{yy}" x2="{xx+26}" y2="{yy}" stroke="{OUTLINE.get(k, "#000")}" stroke-opacity="0.55" stroke-width="7" stroke-linecap="round"/>')
    add(f'<line x1="{xx}" y1="{yy}" x2="{xx+26}" y2="{yy}" stroke="{C[k]}" stroke-width="5" stroke-linecap="round"/>')
    text(xx + 34, yy + 4, s, 9.5, color="#333")

add("</svg>")

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "lab1_breadboard.svg")
open(path, "w").write("\n".join(svg))
print("wrote", path)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if os.path.exists(CHROME):
    png = os.path.abspath(os.path.join(OUT, "lab1_breadboard.png"))
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--window-size={W},{H}",
                    "--force-device-scale-factor=2", f"--screenshot={png}",
                    "file://" + os.path.abspath(path)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("wrote", png)
