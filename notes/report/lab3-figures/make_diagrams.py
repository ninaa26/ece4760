"""Lab 3 report diagrams: Figure 1 (software architecture) and Figure 7 (whole circuit as built).
Wiring from the group repo README and helicopter.c header; motor-board details from the 4 Nov meter checks."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

INK, MUTED, EDGE, ACC, SURF = "#0b0b0b", "#52514e", "#3d3d3a", "#2a78d6", "#ffffff"
MOT = "#eb6834"  # motor-side (isolated) wiring


def box(ax, x, y, w, h, title, lines=(), accent=False, fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=6",
                                fc=(0.165, 0.47, 0.84, 0.10) if accent else SURF,
                                ec=ACC if accent else EDGE, lw=1.6 if accent else 1.1))
    ax.text(x + w / 2, y + h - 14, title, ha="center", va="center", fontsize=fs + 1, weight="bold", color=INK)
    for i, s in enumerate(lines):
        ax.text(x + 10, y + h - 34 - 15 * i, s, ha="left", va="center", fontsize=fs - 0.5, color=INK)


def wire(ax, pts, color=EDGE, lw=1.2, label=None, lx=None, ly=None, ha="left"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round")
    if label:
        ax.text(lx, ly, label, fontsize=7.5, color=MUTED if color == EDGE else color, ha=ha, va="bottom")


def setup(w, h):
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    fig.patch.set_facecolor(SURF)
    return fig, ax


# ---------------- Figure 7: whole circuit as built ----------------
W, H = 1100, 760
fig, ax = setup(W, H)
ax.text(20, H - 24, "Figure 7. The circuit as built: every Pico pin used, and the motor board's isolated side",
        fontsize=11, weight="bold", color=INK)
ax.text(20, H - 44, "Pico side in grey; motor side (own 12 V, 5 V and ground) in orange. Only light crosses the 4N35.",
        fontsize=8.5, color=MUTED)

# Pico
px, py, pw, ph = 320, 150, 250, 520
box(ax, px, py, pw, ph, "Raspberry Pi Pico 2 (RP2350)", accent=True)
pins = [("GP0  UART TX", 620), ("GP1  UART RX", 600), ("SWD debug port", 575),
        ("GP10  IMU 3.3 V (output)", 520), ("GP12  I2C0 SDA", 500), ("GP13  I2C0 SCL", 480),
        ("GP11  button (pull-up)", 420), ("GP14 / GP15  scope", 380),
        ("GP16  HSYNC", 330), ("GP17  VSYNC", 312), ("GP18  green low", 294), ("GP19  green high", 276),
        ("GP20  blue", 258), ("GP21  red", 240), ("GP4  PWM (slice 2 A)", 195), ("GND", 168)]
for s, y in pins:
    ax.text(px + 10, y, s, fontsize=8, color=INK, va="center")

# Debug probe (left)
box(ax, 20, 560, 240, 90, "Raspberry Pi Debug Probe", ["UART RX / TX / GND", "SWD to Pico debug port", "USB to the Mac"])
wire(ax, [(260, 620), (px, 620)], label="probe RX", lx=266, ly=621)
wire(ax, [(260, 600), (px, 600)], label="probe TX", lx=266, ly=601)
wire(ax, [(260, 575), (px, 575)], label="SWD", lx=266, ly=576)

# Button (left)
box(ax, 20, 390, 240, 60, "Pushbutton", ["GP11 to GND, no resistor"])
wire(ax, [(260, 420), (px, 420)])

# Scope (left)
box(ax, 20, 340, 240, 40, "Scope test points")
wire(ax, [(260, 360), (290, 360), (290, 380), (px, 380)])

# IMU (right)
box(ax, 640, 460, 260, 90, "MPU6050 IMU (on the arm)", ["VCC from GP10", "SDA GP12, SCL GP13", "I2C address 0x68, 400 kHz"])
for y in (520, 500, 480):
    wire(ax, [(px + pw, y), (640, y)])
ax.text(585, 522, "3.3 V", fontsize=7.5, color=MUTED); ax.text(585, 502, "SDA", fontsize=7.5, color=MUTED)
ax.text(585, 482, "SCL", fontsize=7.5, color=MUTED)

# VGA (right)
box(ax, 640, 220, 260, 130, "VGA adapter board", ["HSYNC, VSYNC direct", "green low: 470 ohm", "green high, blue, red: 330 ohm",
                                                  "to the monitor (DE-15)"])
for y in (330, 312, 294, 276, 258, 240):
    wire(ax, [(px + pw, y), (640, y)])

# Common ground bus
wire(ax, [(px + pw, 168), (630, 168)], lw=1.6)
ax.text(640, 168, "GND bus: probe, IMU, VGA, button, motor-board MCU GND", fontsize=7.5, color=MUTED, va="center")

# Motor board (bottom, orange side)
mx, my, mw, mh = 40, 20, 1020, 110
ax.add_patch(FancyBboxPatch((mx, my), mw, mh, boxstyle="round,pad=0,rounding_size=6", fc=SURF, ec=MOT, lw=1.4))
ax.text(mx + mw - 12, my + mh - 12, "Motor-driver PCB (motor side)", fontsize=10, weight="bold", color=INK, va="center", ha="right")
# opto
ox = 150
ax.add_patch(FancyBboxPatch((ox, 38), 150, 62, boxstyle="round,pad=0,rounding_size=4", fc=SURF, ec=EDGE, lw=1.1))
ax.text(ox + 75, 88, "4N35 optoisolator", fontsize=8.5, weight="bold", ha="center", color=INK)
ax.text(ox + 8, 70, "1 LED +  (PWM in)", fontsize=7.5, color=INK); ax.text(ox + 8, 56, "2 LED -  (MCU GND)", fontsize=7.5, color=INK)
ax.text(ox + 8, 44, "5 collector, 4 emitter", fontsize=7.5, color=MOT)
wire(ax, [(px + 40, py), (px + 40, 118), (ox + 30, 118), (ox + 30, 100)], label="GP4 PWM", lx=px + 46, ly=124)
# kill switch + 12V
ax.add_patch(FancyBboxPatch((350, 56), 200, 46, boxstyle="round,pad=0,rounding_size=4", fc=SURF, ec=MOT, lw=1.1))
ax.text(450, 90, "12 V gate supply", fontsize=8.5, weight="bold", ha="center", color=INK)
ax.text(358, 76, "via kill switch to pin 5", fontsize=7.5, color=INK)
ax.text(358, 63, "bleed 10 k: pin 5 to PS GND", fontsize=7.5, color=INK)
wire(ax, [(350, 76), (ox + 150, 76)], color=MOT)
# MOSFET
ax.add_patch(FancyBboxPatch((590, 40), 180, 60, boxstyle="round,pad=0,rounding_size=4", fc=SURF, ec=MOT, lw=1.1))
ax.text(680, 88, "IRF520 MOSFET", fontsize=8.5, weight="bold", ha="center", color=INK)
ax.text(598, 70, "gate from pin 4", fontsize=7.5, color=INK)
ax.text(598, 56, "gate 10 k to PS GND", fontsize=7.5, color=INK)
ax.text(598, 44, "source to PS GND", fontsize=7.5, color=INK)
wire(ax, [(ox + 150, 46), (590, 46)], color=MOT)
# Fan
ax.add_patch(FancyBboxPatch((800, 32), 250, 64, boxstyle="round,pad=0,rounding_size=4", fc=SURF, ec=MOT, lw=1.1))
ax.text(925, 84, "Ducted fan, 1.2 ohm winding", fontsize=8.5, weight="bold", ha="center", color=INK)
ax.text(808, 68, "MOTOR+ from 5 V barrel jack", fontsize=7.5, color=INK)
ax.text(808, 55, "MOTOR- to MOSFET drain", fontsize=7.5, color=INK)
ax.text(808, 42, "1N4001 + 0.1 uF ceramic across it", fontsize=7.5, color=INK)
wire(ax, [(770, 66), (800, 66)], color=MOT)
fig.savefig("notes/report/lab3-figures/fig07-circuit.png", facecolor=SURF)

# ---------------- Figure 1: software architecture ----------------
W, H = 1100, 560
fig, ax = setup(W, H)
ax.text(20, H - 24, "Figure 1. Control runs in a 1 kHz interrupt on core 0; drawing and input never delay it",
        fontsize=11, weight="bold", color=INK)
# Core 0
ax.add_patch(FancyBboxPatch((300, 150), 360, 340, boxstyle="round,pad=0,rounding_size=8", fc=SURF, ec=EDGE, lw=1.2))
ax.text(480, 475, "Core 0", fontsize=10, weight="bold", ha="center", color=INK)
box(ax, 320, 330, 320, 130, "on_pwm_wrap()  every 1.00017 ms", ["1 read IMU over I2C", "2 offsets, smoothing, atan2, gyro blend",
                                                              "3 ramp, PID, feedforward, anti-windup", "4 clamp 0..cap, write PWM level",
                                                              "5 display low-pass, store every 40th"], accent=True)
box(ax, 320, 240, 150, 70, "protothread_button", ["every 10 ms, 30 ms", "debounce, sequence"], fs=8.5)
box(ax, 490, 240, 150, 70, "protothread_serial", ["a p i d f x m t s", "commands"], fs=8.5)
ax.text(316, 222, "shared volatile globals:", fontsize=7.5, color=MUTED)
ax.text(316, 208, "target, gains, ff, cap, pid_on", fontsize=7.5, color=MUTED)
# Core 1
ax.add_patch(FancyBboxPatch((720, 240), 340, 140, boxstyle="round,pad=0,rounding_size=8", fc=SURF, ec=EDGE, lw=1.2))
ax.text(890, 362, "Core 1", fontsize=10, weight="bold", ha="center", color=INK)
box(ax, 740, 255, 300, 90, "protothread_draw", ["each VGA frame: axes, 530-point traces,", "header with target, gains, command"], fs=8.5)
wire(ax, [(640, 395), (720, 395), (720, 340)], label="angle_hist / target_hist / motor_hist", lx=650, ly=400)
# externals
box(ax, 30, 380, 210, 60, "MPU6050 IMU", ["accel + gyro, 44 Hz filter"])
box(ax, 30, 250, 210, 60, "Button GP11", ["held = motor off"])
box(ax, 30, 160, 210, 60, "Debug Probe UART", ["serial commands, 115200"])
box(ax, 760, 60, 280, 60, "VGA monitor", ["angle, target, low-passed command"])
box(ax, 300, 40, 360, 70, "Motor board and fan", ["PWM GP4, 1 kHz, 0..6000 (cap 5800)", "4N35, IRF520, ducted fan"])
wire(ax, [(240, 410), (320, 410)])
wire(ax, [(240, 280), (320, 280)])
wire(ax, [(240, 190), (520, 190), (520, 240)])
wire(ax, [(890, 255), (890, 120)])
wire(ax, [(480, 330), (480, 110)], label="motor_cmd", lx=486, ly=130)
# physical loop
wire(ax, [(300, 75), (14, 75), (14, 410), (30, 410)], color=ACC, lw=1.6)
ax.text(24, 16, "physical loop: thrust lifts the arm; the IMU on the arm measures it", fontsize=7.5, color=ACC)
fig.savefig("notes/report/lab3-figures/fig01-architecture.png", facecolor=SURF)
print("ok")
