"""Circuit schematic for the Lab 2 report, drawn with schemdraw.

    <python with schemdraw> make_schematic.py figures

Wiring as listed in the group's code (animation.c header, vga16_graphics_v3.h).
VGA resistor values are from the course VGA demo's header comment.
"""
import sys
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

OUT = sys.argv[1]
schemdraw.config(fontsize=10, lw=1.1)
P = lambda el, a: el.absanchors[a]
BLUE = "#0969da"; GREEN = "#1a7f37"; ORANGE = "#bc4c00"; MUTE = "#57606a"; RED = "#cf222e"; PURPLE = "#8250df"

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.5)
    # ---------------- Pico 2
    pico = d.add(elm.Ic(
        pins=[
            # left side (bottom to top)
            elm.IcPin(name="GND", pin="38", side="left", slot="1/9"),
            elm.IcPin(name="GP4", pin="6", side="left", slot="2/9"),
            elm.IcPin(name="GP3", pin="5", side="left", slot="3/9"),
            elm.IcPin(name="GP2", pin="4", side="left", slot="4/9"),
            elm.IcPin(name="GP7 SPI0 TX", pin="10", side="left", slot="6/9"),
            elm.IcPin(name="GP6 SPI0 SCK", pin="9", side="left", slot="7/9"),
            elm.IcPin(name="GP5 SPI0 CSn", pin="7", side="left", slot="8/9"),
            elm.IcPin(name="3V3(OUT)", pin="36", side="left", slot="9/9"),
            # right side (bottom to top)
            elm.IcPin(name="GP25 (LED)", pin="LED", side="right", slot="1/9"),
            elm.IcPin(name="GND", pin="23", side="right", slot="3/9"),
            elm.IcPin(name="RUN", pin="30", side="right", slot="2/9"),
            elm.IcPin(name="GP21", pin="27", side="right", slot="4/9"),
            elm.IcPin(name="GP20", pin="26", side="right", slot="5/9"),
            elm.IcPin(name="GP19", pin="25", side="right", slot="6/9"),
            elm.IcPin(name="GP18", pin="24", side="right", slot="7/9"),
            elm.IcPin(name="GP17", pin="22", side="right", slot="8/9"),
            elm.IcPin(name="GP16", pin="21", side="right", slot="9/9"),
        ],
        edgepadW=1.2, edgepadH=0.6, pinspacing=0.9, leadlen=0.9, lsize=9, plblsize=8).anchor("center").at((0, 0)))

    # ---------------- MCP4822 DAC, left of the Pico
    dac = d.add(elm.Ic(
        pins=[
            elm.IcPin(name="VSS", pin="7", side="left", slot="1/5"),
            elm.IcPin(name="LDAC", pin="5", side="left", slot="2/5"),
            elm.IcPin(name="VOUTB", pin="6", side="left", slot="3/5"),
            elm.IcPin(name="VOUTA", pin="8", side="left", slot="5/5"),
            elm.IcPin(name="SDI", pin="4", side="right", slot="2/5"),
            elm.IcPin(name="SCK", pin="3", side="right", slot="3/5"),
            elm.IcPin(name="CS", pin="2", side="right", slot="4/5"),
            elm.IcPin(name="VDD", pin="1", side="right", slot="5/5"),
        ],
        edgepadW=0.8, pinspacing=0.9, leadlen=0.6, lsize=9, plblsize=8, w=3.0).anchor("pin4").at((P(pico, "pin10")[0] - 3.2, P(pico, "pin10")[1])))
    d += elm.Wire().at(P(dac, "pin4")).to(P(pico, "pin10")).color(BLUE)
    d += elm.Wire().at(P(dac, "pin3")).to(P(pico, "pin9")).color(BLUE)
    d += elm.Wire().at(P(dac, "pin2")).to(P(pico, "pin7")).color(BLUE)
    d += elm.Wire().at(P(dac, "pin1")).to(P(pico, "pin36")).color(RED).label("3.3 V", loc="top", color=RED, fontsize=8)
    # LDAC and VSS to ground
    d += elm.Line().at(P(dac, "pin5")).left(0.5).dot()
    gl = d.here
    d += elm.Wire("-|").at(P(dac, "pin7")).to(gl)
    d += elm.Line().at(gl).down(0.6)
    d += elm.Ground()
    # audio jack on VOUTA (the code writes channel A)
    d += elm.Label().at((P(dac, "pin1")[0] - 1.6, P(dac, "pin1")[1] + 0.75)).label("MCP4822 DAC", fontsize=10)
    d += elm.Label().at(((P(pico, "pin36")[0] + P(pico, "pin21")[0]) / 2, P(pico, "pin36")[1] + 0.85)).label("Raspberry Pi Pico 2 (RP2350)", fontsize=10)
    d += elm.Line().at(P(dac, "pin8")).left(1.4).color(ORANGE)
    d += elm.Line().down(0.8).color(ORANGE)
    tip = d.here
    d += elm.Dot(open=True).at(tip).color(ORANGE).label("tip (pin 2)", loc="left", fontsize=8)
    sl = (tip[0], tip[1] - 0.9)
    d += elm.Dot(open=True).at(sl).label("sleeve (pin 1)", loc="left", fontsize=8)
    d += elm.Label().at((tip[0] - 0.7, tip[1] - 1.95)).label("SJ1-3553NG 3.5 mm jack\nring (pin 3): not connected\n-> speaker / scope", fontsize=8, color=ORANGE, halign="right")
    d += elm.Label().at((P(dac, "pin8")[0] - 4.2, P(dac, "pin8")[1] + 0.6)).label("tip on VOUTA (DAC A, the\nchannel the code writes)", color=ORANGE, fontsize=8, halign="left")
    d += elm.Line().at(sl).down(0.3)
    d += elm.Ground()
    d += elm.Label().at((P(dac, "pin6")[0] - 0.2, P(dac, "pin6")[1])).label("n/c", color=MUTE, fontsize=8, halign="right")

    # ---------------- Rotary encoder (A, B to GND through the switches), push switch to GND
    d += elm.Line().at(P(pico, "pin4")).left(3.4).color(GREEN)
    a_end = d.here
    d += elm.Switch().down(0.9).at(a_end).label("A", loc="left", fontsize=9).color(GREEN)
    a_low = d.here
    d += elm.Line().at(P(pico, "pin5")).left(2.2).color(GREEN)
    b_end = d.here
    d += elm.Switch().down(0.9).at(b_end).label("B", loc="left", fontsize=9).color(GREEN)
    b_low = d.here
    d += elm.Line().at(P(pico, "pin6")).left(1.0).color(PURPLE)
    s_end = d.here
    d += elm.Button().down(0.9).at(s_end).color(PURPLE)
    d += elm.Label().at((s_end[0] + 0.35, s_end[1] - 0.45)).label("push\nswitch", fontsize=8, color=PURPLE, halign="left")
    s_low = d.here
    ybus = min(a_low[1], b_low[1], s_low[1]) - 0.6
    for p in (a_low, b_low, s_low):
        d += elm.Line().at(p).toy(ybus)
    gx = P(pico, "pin38")[0] - 0.0
    d += elm.Line().at((a_low[0], ybus)).tox(gx)
    d += elm.Line().at((gx, ybus)).toy(P(pico, "pin38")[1])
    d += elm.Dot().at((a_low[0], ybus)); d += elm.Dot().at((b_low[0], ybus)); d += elm.Dot().at((s_low[0], ybus))
    d += elm.Label().at(((a_low[0] + s_low[0]) / 2, ybus - 0.45)).label("encoder C (common) and switch return -> GND", fontsize=8, color=MUTE)
    d += elm.Label().at((a_end[0] - 2.6, a_end[1] - 0.5)).label("rotary encoder\n(Bourns PEC11)\npull-ups inside\nthe Pico", fontsize=8, halign="right", color=GREEN)

    # ---------------- VGA adapter: resistors + DE-15
    vx = P(pico, "pin21")[0] + 4.6
    names = [("pin21", "HSYNC  (pin 13)", None, None), ("pin22", "VSYNC  (pin 14)", None, None),
             ("pin24", "GREEN  (pin 2)", "470 Ω", None), ("pin25", "GREEN  (pin 2)", "330 Ω", None),
             ("pin26", "BLUE  (pin 3)", "330 Ω", BLUE), ("pin27", "RED  (pin 1)", "330 Ω", None)]
    ends = {}
    for pin, dest, r, col in names:
        start = P(pico, pin)
        c = col or "black"
        if r:
            d += elm.Line().at(start).right(0.8).color(c)
            d += elm.Resistor().right(2.2).label(r, loc="top", fontsize=8).color(c)
            d += elm.Line().tox(vx).color(c)
        else:
            d += elm.Line().at(start).tox(vx).color(c)
        ends[pin] = d.here
        d += elm.Label().at((vx + 0.15, d.here[1])).label(dest, halign="left", fontsize=8.5, color=c)
    # the two green resistors join at the connector's green pin
    d += elm.Line().at(ends["pin24"]).to(ends["pin25"])
    d += elm.Dot().at(ends["pin24"]); d += elm.Dot().at(ends["pin25"])
    d += elm.Line().at(P(pico, "pin23")).tox(vx)
    d += elm.Label().at((vx + 0.15, d.here[1])).label("GND  (pins 5-8, 10)", halign="left", fontsize=8.5)
    d += elm.Label().at((vx + 0.15, ends["pin21"][1] + 0.9)).label("to VGA connector (DE-15)\neach color input: 75 Ω to\nground inside the monitor", halign="left", fontsize=8, color=MUTE)
    d += elm.Label().at((P(pico, "pin21")[0] + 0.9, ends["pin21"][1] + 0.9)).label("4760 VGA adapter board", halign="left", fontsize=8.5, color=MUTE)
    d += elm.Label().at((vx + 0.15, P(pico, "pin23")[1] - 0.9)).label("2-color mode: only BLUE\n(GP20, VGA_COLOR_PIN) is\ndriven; GP18, GP19, GP21\nstay low", halign="left", fontsize=8, color=BLUE)
    # LED
    d += elm.Line().at(P(pico, "pinLED")).right(0.8).color(RED)
    d += elm.LED().down(1.0).color(RED).label("on-board\nLED", loc="right", fontsize=8)
    d += elm.Ground()

    # optional reset button: RUN to GND
    d += elm.Line().at(P(pico, "pin30")).right(2.4)
    d += elm.Button().down(0.9).label("reset\n(optional)", loc="right", fontsize=8)
    d += elm.Ground()
    d.save(f"{OUT}/fig_schematic.png", dpi=220)
print("done")
