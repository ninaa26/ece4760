"""Schematic for lab question 1 (the extra 10k). Same layout as the course's motor-circuit schematic, with the
board as built (Studio nets in ece-helicopter/cad/helicopter.py, checked against a photo of the board):
IRF520 instead of IRLB8721, and the kill switch drawn as the two-way slide switch it is. Its common goes to the
4N35 collector, its ON side to +12 V, its OFF side through the extra 10k (red) to the power-supply ground.
4N35 pins: 1 anode, 2 cathode, 4 emitter, 5 collector, 6 base.

usage: python3 make_q1_schematic.py  (writes q1-killswitch.svg next to this file)
"""
import os
import schemdraw
import schemdraw.elements as elm

schemdraw.use("svg")
schemdraw.config(font="Times New Roman", fontsize=14, lw=1.3)
HERE = os.path.dirname(os.path.abspath(__file__))
RED = "#c81e1e"
GND_Y, TOP_Y = 0.0, 13.0


def lab(s, x, y, ha="left", color=None, size=14):
    e = elm.Label().at((x, y)).label(s, halign=ha, fontsize=size)
    if color:
        e.color(color)


with schemdraw.Drawing(show=False) as d:
    d.config(unit=3)
    # ---- MCU side: PWM -> 330 -> LED (pins 1, 2) -> MCU GND ------------------------------------------
    elm.Line().at((-3.2, 9)).right().length(4.7)
    lab("PWM from MCU", -3.2, 9.55)
    r330 = elm.Resistor().right().length(2.5)
    lab("330 Ω", r330.center[0], r330.center[1] + 0.65, "center")
    elm.Line().right().length(1.2)
    led = elm.LED().down().length(2.0)
    elm.Line().down().length(0.6)
    elm.Line().left().length(1.0)
    elm.Ground()
    lab("MCU GND", led.end[0] - 1.0, led.end[1] - 2.2, "center")
    lab("1", led.start[0] - 0.45, led.start[1] - 0.35, size=11)
    lab("2", led.end[0] - 0.45, led.end[1] + 0.15, size=11)

    # ---- phototransistor (pins 4, 5, 6) -------------------------------------------------------------
    q = elm.BjtNpn().anchor("base").at((led.start[0] + 2.4, led.center[1] - 0.2)).right()
    for k in (-0.2, 0.25):
        elm.Arrow().at((led.center[0] + 0.45, led.center[1] + k)).to((q.base[0] - 0.95, led.center[1] + k)).linewidth(1)
    lab("4N35", led.center[0] + 0.55, led.center[1] + 0.95, size=14)
    lab("5", q.collector[0] + 0.3, q.collector[1] + 0.1, size=11)
    lab("4", q.emitter[0] + 0.3, q.emitter[1] - 0.15, size=11)
    lab("6", q.base[0] - 0.35, q.base[1] + 0.35, size=11)
    # base: 1M down to the supply ground
    bx = q.base[0] - 0.6
    elm.Line().at(q.base).left().tox(bx)
    elm.Line().down().toy(3.4)
    r1m = elm.Resistor().down().toy(0.4)
    elm.Line().down().toy(GND_Y)
    lab("1 MΩ", r1m.center[0] - 0.45, r1m.center[1], "right")

    # ---- emitter -> gate node: 10k pull-down, then the MOSFET ---------------------------------------
    elm.Line().at(q.emitter).down().toy(4.6)
    gate = elm.Dot()
    r10 = elm.Resistor().down().toy(0.4)
    elm.Line().down().toy(GND_Y)
    lab("10 kΩ", r10.center[0] + 0.45, r10.center[1])
    fx = 16.0
    elm.Line().at(gate.center).right().tox(fx)
    fet = elm.NFet().anchor("gate").right()
    lab("IRF520", fet.center[0] + 1.6, fet.center[1] - 0.15)
    lab("D", fet.drain[0] + 0.25, fet.drain[1] - 0.35, size=10)
    lab("S", fet.source[0] + 0.25, fet.source[1] + 0.35, size=10)
    elm.Line().at(fet.source).down().toy(GND_Y)

    # ---- motor block: 1N4001, 0.1 µF and the fan between +5 V and the drain ---------------------------
    lo_y, hi_y = fet.drain[1] + 1.6, fet.drain[1] + 5.4
    elm.Line().at(fet.drain).up().toy(lo_y)
    xd, xc, xm, x5 = fet.drain[0] - 2.4, fet.drain[0], fet.drain[0] + 2.6, fet.drain[0] + 6.2
    elm.Line().at((xd, lo_y)).right().tox(xm)
    elm.Line().at((xd, hi_y)).right().tox(x5)
    di = elm.Diode().at((xd, lo_y)).up().toy(hi_y)
    ca = elm.Capacitor().at((xc, lo_y)).up().toy(hi_y)
    mo = elm.Motor().at((xm, lo_y)).up().toy(hi_y)
    lab("Motor", mo.center[0], mo.center[1] - 0.15, "center", size=10)
    lab("1N4001", di.center[0] + 0.5, di.center[1] - 0.6)
    lab("0.1 µF", ca.center[0] + 0.5, ca.center[1] - 0.6)

    for x in (xc, xm):
        elm.Dot().at((x, lo_y)); elm.Dot().at((x, hi_y))
    # 5 V supply
    elm.Line().at((x5, hi_y)).down().toy(4.0)
    b5 = elm.Battery().down().toy(2.2)
    elm.Line().down().toy(GND_Y)
    lab("5 V", b5.center[0] + 0.7, b5.center[1] + 0.3)
    lab("+", b5.center[0] - 0.55, b5.center[1] + 0.55, size=11)

    # ---- kill switch on the top wire: collector up and right to it, ON side on to the 12 V supply ----
    cx = q.collector[0]
    elm.Line().at(q.collector).up().toy(TOP_Y)
    px = cx + 1.4                                               # switch pivot (common)
    elm.Line().at((cx, TOP_Y)).right().tox(px)
    on_pt, off_pt = (px + 1.6, TOP_Y), (px + 1.6, TOP_Y - 0.9)
    for pt in ((px, TOP_Y), on_pt, off_pt):
        elm.Dot(open=True).at(pt)
    elm.Line().at((px + 0.1, TOP_Y + 0.05)).to((on_pt[0] - 0.1, TOP_Y + 0.55))      # lever, as in the course drawing
    lab("Killswitch", px + 0.8, TOP_Y + 1.0, "center")
    lab("ON", on_pt[0] - 0.05, on_pt[1] + 0.25, size=10)
    lab("OFF", off_pt[0] + 0.25, off_pt[1] - 0.15, size=10)
    x12 = x5 + 4.0
    elm.Line().at(on_pt).right().tox(x12)
    elm.Line().down().toy(4.0)
    b12 = elm.Battery().down().toy(2.2)
    elm.Line().down().toy(GND_Y)
    lab("12 V", b12.center[0] + 0.7, b12.center[1] + 0.3)
    lab("+", b12.center[0] - 0.55, b12.center[1] + 0.55, size=11)
    # OFF side: the extra 10k (red) down to the supply ground
    rb_x = off_pt[0]
    elm.Line().at(off_pt).down().toy(TOP_Y - 1.4).color(RED)
    rb = elm.Resistor().down().toy(TOP_Y - 3.6).color(RED)
    elm.Line().at((rb_x, TOP_Y - 3.6)).down().toy(GND_Y).color(RED)
    lab("extra 10 kΩ", rb.center[0] - 0.45, rb.center[1] + 0.25, "right", color=RED)
    lab("(bleed)", rb.center[0] - 0.45, rb.center[1] - 0.45, "right", color=RED)

    # ---- power-supply ground bus ------------------------------------------------------------------
    elm.Line().at((bx, GND_Y)).right().tox(x12)
    for x in (gate.center[0], rb_x, fet.source[0], x5):
        elm.Dot().at((x, GND_Y))
    elm.Ground().at((bx, GND_Y))
    lab("Power supply GND", bx, GND_Y - 1.5, "center")

    d.save(os.path.join(HERE, "q1-killswitch.svg"))
print("ok")
