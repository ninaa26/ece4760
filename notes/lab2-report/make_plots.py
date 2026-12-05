"""Plots for the Lab 2 report from the board's USB bench log (and the simulator sweep).

    /usr/bin/python3 make_plots.py data/bench_board.txt data/sim_sweep.txt figures

bench_board.txt: what the bench test build printed over USB (LOAD / SWEEP / LONG lines).
sim_sweep.txt:   "<bounce %> <17 bin counts>" per line, from tools/galton-sim --hist.
Also writes figures/stats.json with every number the report quotes.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import json, math, re, sys

bench, simfile, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
INK = "#1f2328"; MUTE = "#57606a"; BLUE = "#0969da"; GREEN = "#1a7f37"; ORANGE = "#bc4c00"; RED = "#cf222e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
IDEAL = [math.comb(16, k) / 2 ** 16 for k in range(17)]


def stats(h):
    n = sum(h)
    p = [x / n for x in h]
    m = sum(k * q for k, q in enumerate(p))
    sd = math.sqrt(sum((k - m) ** 2 * q for k, q in enumerate(p)))
    tv = 0.5 * sum(abs(a - b) for a, b in zip(p, IDEAL))
    return n, m, sd, tv


rows = []
lines = open(bench).read().splitlines()
for i, l in enumerate(lines):
    m = re.match(r"(LOAD|SWEEP|LONG) (.*)", l)
    if not m:
        continue
    d = dict(kv.split("=") for kv in m.group(2).split())
    d = {k: int(v) for k, v in d.items()}
    d["kind"] = m.group(1)
    h = lines[i + 1].split("hist:")[1].split()
    d["hist"] = [int(x) for x in h]
    rows.append(d)

load = [r for r in rows if r["kind"] == "LOAD"]
sweep = [r for r in rows if r["kind"] == "SWEEP"]
long_ = [r for r in rows if r["kind"] == "LONG"]
sim = {}
for l in open(simfile):
    p = l.split()
    sim[int(p[0])] = [int(x) for x in p[1:]]

out = {"load": [], "sweep": [], "long": None, "sim_sweep": []}

# ---------------------------------------------------------------- frame time vs ball count
fig, ax = plt.subplots(figsize=(8.5, 4.2))
x = [r["balls"] for r in load]
ax.plot(x, [r["ft_mean"] / 1000 for r in load], "o-", color=BLUE, label="mean compute time per frame")
ax.plot(x, [r["ft_max"] / 1000 for r in load], "s--", color=ORANGE, ms=4, label="worst frame in 5 s")
ax.plot(x, [r["core0"] / 1000 for r in load], "^:", color=GREEN, ms=4, label="core 0 ball time (mean)")
ax.axhline(16.667, color=RED, lw=1, ls="--")

period = load[-1]["period_mean"] / 1000
ax.axhline(period, color=MUTE, lw=1, ls=":")

# linear fit
n = len(x); mx = sum(x) / n; my = sum(r["ft_mean"] for r in load) / n
b = sum((xi - mx) * (r["ft_mean"] - my) for xi, r in zip(x, load)) / sum((xi - mx) ** 2 for xi in x)
a = my - b * mx
ax.plot([0, 22500], [a / 1000, (a + b * 22500) / 1000], color=BLUE, lw=0.6, alpha=0.5)
ax.text(1500, 14.0, f"fit: {a / 1000:.2f} ms + {b:.3f} us per ball", color=BLUE, fontsize=8)
ins = ax.inset_axes([0.58, 0.08, 0.4, 0.38])
ins.plot(x, [r["ft_mean"] / 1000 for r in load], "o-", color=BLUE, ms=4)
ins.plot(x, [r["ft_max"] / 1000 for r in load], "s--", color=ORANGE, ms=3)
ins.axhline(16.667, color=RED, lw=1, ls="--"); ins.axhline(period, color=MUTE, lw=1, ls=":")
ins.text(19100, 16.64, "code deadline 16.667", color=RED, fontsize=6.5, va="top")
ins.text(19100, period + 0.03, f"VGA frame {period:.3f}", color=MUTE, fontsize=6.5, va="bottom")
ins.set_xlim(19000, 22200); ins.set_ylim(15.2, 17.1); ins.tick_params(labelsize=6.5); ins.grid(alpha=0.3)
ins.set_title("zoom: near the limit (ms)", fontsize=7)
ax.set_xlabel("balls animated (bounciness 0.20)"); ax.set_ylabel("time (ms)")
ax.set_xlim(0, 22500); ax.set_ylim(0, 18.5); ax.grid(alpha=0.3); ax.legend(fontsize=7.5, loc="upper left")
fig.savefig(f"{OUT}/plot_frametime.png", dpi=200, bbox_inches="tight"); plt.close(fig)
for r in load:
    out["load"].append({k: r[k] for k in ("balls", "ft_mean", "ft_max", "late", "frames", "period_mean", "period_max", "core0", "core1", "thunks_per_s")})
out["fit_fixed_us"] = round(a, 1); out["fit_per_ball_us"] = round(b, 4)

# ---------------------------------------------------------------- histogram vs ideal (long run at 0.20)
L = long_[0]
n_, m_, sd_, tv_ = stats(L["hist"])
fig, ax = plt.subplots(figsize=(8.5, 4.0))
ks = list(range(17))
ax.bar(ks, [h / n_ for h in L["hist"]], color="#9fb7d9", edgecolor=BLUE, label=f"board, bounciness 0.20 ({n_:,} balls)")
ax.plot(ks, IDEAL, "o", color=RED, ms=5, label="ideal binomial B(16, 0.5)")
g = [1 / (2 * math.sqrt(2 * math.pi)) * math.exp(-(k - 8) ** 2 / 8) for k in [i / 10 for i in range(0, 161)]]
ax.plot([i / 10 for i in range(0, 161)], g, color=RED, lw=0.9, alpha=0.7, label="Gaussian, mean 8, sd 2")
ax.set_xlabel("bin"); ax.set_ylabel("fraction of balls"); ax.set_xticks(ks); ax.grid(alpha=0.3, axis="y")
ax.legend(fontsize=7.5)
ax.text(0.2, max(IDEAL) * 0.9, f"measured mean {m_:.2f}, sd {sd_:.2f} bins\nideal mean 8, sd 2", fontsize=8)
fig.savefig(f"{OUT}/plot_histogram.png", dpi=200, bbox_inches="tight"); plt.close(fig)
out["long"] = {"balls": n_, "mean": round(m_, 3), "sd": round(sd_, 3), "tv": round(tv_, 4), "hist": L["hist"],
               "ft_mean": L["ft_mean"], "ft_max": L["ft_max"], "late": L["late"], "frames": L["frames"],
               "period_mean": L["period_mean"], "period_max": L["period_max"], "thunks_per_s": L["thunks_per_s"]}

# ---------------------------------------------------------------- bounciness sweep: board vs simulator
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
bx = [r["bounce"] / 100 for r in sweep]
bsd = [stats(r["hist"])[2] for r in sweep]
btv = [stats(r["hist"])[3] for r in sweep]
sx = sorted(sim)
ssd = [stats(sim[k])[2] for k in sx]
stv = [stats(sim[k])[3] for k in sx]
ax1.plot(bx, bsd, "o-", color=BLUE, label="board (20 s each)")
ax1.plot([k / 100 for k in sx], ssd, "s--", color=ORANGE, ms=4, label="simulator (60 s each)")
ax1.axhline(2, color=RED, ls="--", lw=1); ax1.text(0.62, 2.15, "ideal sd = 2 bins", color=RED, fontsize=8)
ax1.set_xlabel("bounciness"); ax1.set_ylabel("histogram sd (bins)"); ax1.grid(alpha=0.3); ax1.legend(fontsize=7.5)
ax2.plot(bx, btv, "o-", color=BLUE, label="board"); ax2.plot([k / 100 for k in sx], stv, "s--", color=ORANGE, ms=4, label="simulator")
ax2.set_xlabel("bounciness"); ax2.set_ylabel("distance from ideal binomial\n(fraction of balls in the wrong bins)")
ax2.grid(alpha=0.3); ax2.legend(fontsize=7.5)
fig.tight_layout(); fig.savefig(f"{OUT}/plot_bounce_sweep.png", dpi=200, bbox_inches="tight"); plt.close(fig)
for r, sdv, tvv in zip(sweep, bsd, btv):
    out["sweep"].append({"bounce": r["bounce"], "balls_counted": sum(r["hist"]), "sd": round(sdv, 3), "tv": round(tvv, 4),
                         "mean": round(stats(r["hist"])[1], 3), "ft_mean": r["ft_mean"], "ft_max": r["ft_max"],
                         "late": r["late"], "frames": r["frames"], "period_max": r["period_max"], "thunks_per_s": r["thunks_per_s"]})
for k in sx:
    n2, m2, s2, t2 = stats(sim[k])
    out["sim_sweep"].append({"bounce": k, "balls": n2, "mean": round(m2, 3), "sd": round(s2, 3), "tv": round(t2, 4)})

# ---------------------------------------------------------------- histograms at 3 bounciness values (board)
pick = [r for r in sweep if r["bounce"] in (10, 20, 50)]
fig, axs = plt.subplots(1, len(pick), figsize=(11, 3.0), sharey=False)
for ax, r in zip(axs, pick):
    n3, m3, s3, t3 = stats(r["hist"])
    ax.bar(ks, [h / n3 for h in r["hist"]], color="#9fb7d9", edgecolor=BLUE)
    ax.plot(ks, IDEAL, "o", color=RED, ms=3)
    ax.set_title(f"bounciness {r['bounce'] / 100:.2f}: sd {s3:.2f} bins", fontsize=9)
    ax.set_xticks([0, 4, 8, 12, 16]); ax.grid(alpha=0.3, axis="y"); ax.set_xlabel("bin")
axs[0].set_ylabel("fraction of balls")
fig.tight_layout(); fig.savefig(f"{OUT}/plot_hist_three.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- peg hits per second vs DAC sample rate
fig, ax = plt.subplots(figsize=(8.5, 3.6))
ax.plot(x, [r["thunks_per_s"] / 1000 for r in load], "o-", color=ORANGE, label="new-peg hits per second (board)")
ax.axhline(52.643, color=MUTE, ls="--", lw=1); ax.text(800, 54, "DAC sample rate 52.6 kHz", color=MUTE, fontsize=8)
ax.axhline(1 / 0.0389 / 1000, color=GREEN, ls=":", lw=1)
ax.text(9000, 6.5, "one full thunk lasts 38.9 ms, so at most ~26 can finish per second", color=GREEN, fontsize=8)
ax.set_xlabel("balls animated (bounciness 0.20)"); ax.set_ylabel("thousands per second"); ax.grid(alpha=0.3)
ax.legend(fontsize=7.5, loc="upper left")
fig.savefig(f"{OUT}/plot_thunks.png", dpi=200, bbox_inches="tight"); plt.close(fig)

json.dump(out, open(f"{OUT}/stats.json", "w"), indent=1)
print(json.dumps({"fit": [out["fit_fixed_us"], out["fit_per_ball_us"]], "long": {k: v for k, v in out["long"].items() if k != "hist"}}, indent=1))
