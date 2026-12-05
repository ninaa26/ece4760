"""Equation images for the sections added to the Lab 3 report (numbered as they appear)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

matplotlib.rcParams["mathtext.fontset"] = "cm"
HERE = os.path.dirname(os.path.abspath(__file__))
DPI = 300
EQ = {
    1: r"$F(\theta_{set}) = 4700\,\cos^{1.8}\theta_{set}\quad (\cos\theta_{set} > 0)$",
    2: r"$t_{ramp} = \dfrac{82^\circ}{60^\circ/\mathrm{s}} \approx 1.37\ \mathrm{s}$",
    3: r"$T_{screen} = 530 \times 40\ \mathrm{ms} = 21.2\ \mathrm{s}$",
    4: r"$K_p\,e = 80 \times 34^\circ \approx 2700$",
    5: r"$T_{PWM} = \dfrac{(\mathrm{WRAP}+1)\cdot \mathrm{div}}{f_{clk}} = \dfrac{6001 \times 25}{150\ \mathrm{MHz}} = 1.00017\ \mathrm{ms}$",
    6: r"$t_{I^2C} \approx \dfrac{155\ \mathrm{bits}}{400\ \mathrm{kHz}} \approx 0.39\ \mathrm{ms}\ (39\%\ \mathrm{of}\ T_{PWM})$",
    7: r"$\tau = \dfrac{-\Delta t}{\ln(1-0.05)} = \dfrac{-1\ \mathrm{ms}}{\ln 0.95} \approx 19.5\ \mathrm{ms}$",
    8: r"$I_{hold} = u_{hold} - F(\theta_{set}),\qquad \mathrm{e.g.}\ \ 5370 - 3630 \approx 1740\ \ \mathrm{at}\ +30^\circ$",
}
for n, tex in EQ.items():
    fig = plt.figure(figsize=(8, 0.9), dpi=DPI)
    fig.text(0.02, 0.5, tex, fontsize=15, va="center", ha="left")
    fig.text(0.98, 0.5, f"({n})", fontsize=13, va="center", ha="right")
    fig.savefig(os.path.join(HERE, f"eq{n}.png"), dpi=DPI, facecolor="white")
    plt.close(fig)
print("ok")
