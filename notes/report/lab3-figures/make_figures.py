"""Lab 3 report figures, from bench numbers recorded on 4 Nov 2026 (notes/report/lab3-report-sections.html, Tables R2-R4)."""
import math, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, INK, MUTED, SURF = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "axes.spines.top": False, "axes.spines.right": False})

# Fig R2: overshoot per gain set, demo sequence, cap 5800, before I was frozen in the ramp
gains = ["200/200/20", "200/200/30", "200/200/40", "150/200/30", "150/120/30", "150/80/30", "200/120/30", "150/120/40"]
start = [4.8, 5.6, 6.6, 7.5, 5.3, 3.4, 3.2, 6.2]      # rest -> 0 overshoot (deg)
down  = [24.1, 9.7, 0.0, 0.1, -0.7, -1.6, 7.1, -0.2]  # +30 -> -30 overshoot (deg); negative = never reached
down  = [max(0, d) for d in down]
fig, ax = plt.subplots(figsize=(7.2, 3.2))
x = range(len(gains)); w = 0.38
ax.bar([i - w/2 - 0.01 for i in x], start, w, color=BLUE, label="Rest → 0°", zorder=2)
ax.bar([i + w/2 + 0.01 for i in x], down, w, color=ORANGE, label="+30° → −30°", zorder=2)
ax.set_xticks(list(x)); ax.set_xticklabels(gains, rotation=0, fontsize=8)
ax.set_xlabel("Kp / Ki / Kd"); ax.set_ylabel("Overshoot (deg)")
ax.yaxis.grid(True, color="#e6e5e0", zorder=0); ax.legend(frameon=False, loc="upper right")
ax.annotate("chosen", (3, 7.5), xytext=(3, 13), ha="center", color=INK, fontsize=9,
            arrowprops=dict(arrowstyle="-", color=MUTED))
fig.tight_layout(); fig.savefig("notes/report/lab3-figures/fig13-gain-overshoot.png", dpi=200)

# Fig R3: hold command vs angle, final gains, against the feedforward curve
pts = [(0.1, 5068), (0.39, 4883), (0.16, 5046), (30.01, 5384), (30.15, 5363), (30.05, 5367),
       (-30.04, 2830), (-30.06, 2856), (-30.1, 2893), (0.03, 4628), (-0.21, 4606),
       (44.95, 5385), (-44.62, 2320), (14.64, 4683), (60.0, 4626), (-60.0, 1030)]
fig, ax = plt.subplots(figsize=(7.2, 3.4))
th = [a / 2 for a in range(-140, 141)]
ax.plot(th, [4700 * max(0, math.cos(math.radians(t))) ** 1.8 for t in th], color=ORANGE, lw=2,
        label="Feedforward 4700·cos(θ)^1.8", zorder=2)
ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=40, color=BLUE, edgecolor=SURF, lw=1.5,
           label="Measured hold command (end of step)", zorder=3)
ax.axhline(5800, color=MUTED, lw=1, ls="--", zorder=1); ax.text(-68, 5880, "motor cap 5800", color=MUTED, fontsize=8)
ax.set_xlim(-70, 70); ax.set_ylim(0, 6300)
ax.set_xlabel("Arm angle θ (deg)"); ax.set_ylabel("Motor command (of 6000)")
ax.yaxis.grid(True, color="#e6e5e0", zorder=0); ax.legend(frameon=False, loc="lower center", fontsize=8)
fig.tight_layout(); fig.savefig("notes/report/lab3-figures/fig14-hold-command.png", dpi=200)
