"""Flowcharts for the Lab 2 report (frame loop and per-ball physics), drawn with schemdraw.flow.

    <python with schemdraw> make_flowcharts.py figures
"""
import sys
import matplotlib
matplotlib.use("Agg")
import schemdraw
from schemdraw import flow
import schemdraw.elements as elm

OUT = sys.argv[1]
schemdraw.config(fontsize=9, lw=1.0)
BLUE = "#0969da"; ORANGE = "#bc4c00"; PURPLE = "#8250df"; GREEN = "#1a7f37"; RED = "#cf222e"; MUTE = "#57606a"
W = 4.6

# ---------------------------------------------------------------- frame loop (core 0, with core 1 alongside)
with schemdraw.Drawing(show=False) as d:
    d.config(unit=0.55)
    d += (st := flow.Start(w=3.2, h=0.9).label("frame loop\n(core 0)"))
    d += flow.Arrow().down()
    d += (wait := flow.Decision(w=4.6, h=1.6, S="yes", E="no").label("draw_start_signal()?\n(VGA swapped buffers)"))
    d += flow.Arrow().at(wait.E).right(0.8)
    d += flow.Line().toy(wait.N[1] + 0.3)
    d += flow.Arrow().tox(wait.N[0] + 0.05)
    d += elm.Label().at((wait.E[0] + 1.75, wait.E[1] - 0.45)).label("yield to\nscheduler", fontsize=8, color=MUTE)
    d += flow.Arrow().at(wait.S).down()
    d += flow.Box(w=W, h=0.8).label("clearLowFrame: erase back buffer")
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=1.0).label("checkButton (mode)\napplyEncoderClicks (value, reset)")
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=1.0).label("trim to num_balls, or add up to\n25 new balls (spawnBall)")
    d += flow.Arrow().down()
    d += (go := flow.Box(w=W, h=0.8).label("FIFO push \"go\" to core 1"))
    d += flow.Arrow().down()
    d += (c0 := flow.Box(w=W, h=1.0).label("animateBalls(0, split)\n(balls on core 0)"))
    d += flow.Arrow().down()
    d += (pop := flow.Box(w=W, h=0.8).label("FIFO pop: wait for core 1"))
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=1.2).label("drawGaltonScene: 136 pegs,\nbar heights (every 6th frame),\nbar outlines, bin counts")
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=0.8).label("draw text (settings, counts, times)")
    d += flow.Arrow().down()
    d += (late := flow.Decision(w=4.6, h=1.6, S="no", E="yes").label("frame time\n> 16667 us?"))
    d += flow.Arrow().at(late.E).right(0.8)
    d += (led := flow.Box(w=2.6, h=1.0).anchor("W").label("late_frames++\nLED on 30 frames"))
    d += flow.Arrow().at(late.S).down(0.7)
    d += (bot := flow.Box(w=W, h=0.8).label("LED on / off"))
    d += flow.Line().at(led.S).toy(bot.E[1]); d += flow.Arrow().tox(bot.E[0])
    d += flow.Line().at(bot.W).left(1.0)
    d += flow.Line().toy(wait.N[1] + 0.3)
    d += flow.Arrow().tox(wait.N[0] - 0.05)
    # core 1 column
    cx = go.E[0] + 3.4
    d += (c1w := flow.Box(w=3.6, h=0.9).at((cx, go.E[1])).anchor("W").label("core 1: FIFO pop\n(wait for go)").color(PURPLE))
    d += flow.Arrow().at(go.E).to(c1w.W).color(PURPLE)
    d += flow.Arrow().at(c1w.S).down(0.55).color(PURPLE)
    d += (c1a := flow.Box(w=3.6, h=1.0).label("animateBalls(split, n)\n(balls on core 1)").color(PURPLE))
    d += flow.Arrow().down(0.55).color(PURPLE)
    d += (c1p := flow.Box(w=3.6, h=0.9).label("FIFO push\n(time in us)").color(PURPLE))
    d += flow.Arrow().at(c1p.W).to(pop.E).color(PURPLE)
    d.save(f"{OUT}/fig_flow_frame.png", dpi=220)

# ---------------------------------------------------------------- per-ball physics
with schemdraw.Drawing(show=False) as d:
    d.config(unit=0.5)
    d += flow.Start(w=3.2, h=0.9).label("ball b")
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=1.0).label("x += vx,  y += vy\nvy += gravity (0.37)")
    d += flow.Arrow().down()
    d += flow.Box(w=W, h=1.0).label("rows within 10 px of y;\nnearest peg p in each row")
    d += flow.Arrow().down()
    d += (hit := flow.Decision(w=4.8, h=1.8, S="yes", E="no (next row;\nnone left)").label("|dx|,|dy| < 10 and\nalpha-max-beta-min\ndistance < 10?"))
    d += flow.Arrow().down().at(hit.S)
    d += flow.Box(w=W, h=1.0).label("n = (dx, dy) / distance\nput ball 11 px from peg along n")
    d += flow.Arrow().down()
    d += (away := flow.Decision(w=4.4, h=1.6, S="no", E="yes").label("n . v >= 0?\n(moving away)"))
    d += flow.Arrow().at(away.S).down()
    d += flow.Box(w=W, h=1.0).label("v += -2 (n . v) n\n(reflect)")
    d += flow.Arrow().down()
    d += (new := flow.Decision(w=4.4, h=1.6, S="no", E="yes").label("p != last_peg?"))
    d += flow.Arrow().at(new.E).right(0.7)
    d += (nb := flow.Box(w=3.4, h=1.2).anchor("W").label("v *= bounciness\nplayThunk()\nlast_peg = p").color(ORANGE))
    d += flow.Arrow().at(new.S).down()
    d += (walls := flow.Box(w=W, h=1.0).label("walls: clamp x / y,\nflip vx or vy"))
    d += flow.Line().at(nb.S).toy(walls.E[1] + 0.5); d += flow.Arrow().to((walls.E[0], walls.E[1] + 0.5))
    # skip paths
    d += flow.Line().at(hit.E).right(3.6)
    d += flow.Arrow().toy(walls.E[1] - 0.2).color(MUTE)
    d += flow.Arrow().at((hit.E[0] + 3.6, walls.E[1] - 0.2)).tox(walls.E[0]).color(MUTE)
    d += flow.Line().at(away.E).right(1.0); d += flow.Line().toy(walls.E[1] - 0.2)
    d += flow.Dot().at((away.E[0] + 1.0, walls.E[1] - 0.2))
    d += flow.Arrow().at(walls.S).down()
    d += (past := flow.Decision(w=4.6, h=1.6, S="no", E="yes").label("y > bottom row\n+ 10 px?"))
    d += flow.Arrow().at(past.E).right(0.7)
    d += (cnt := flow.Box(w=3.6, h=1.2).anchor("W").label("bin = (x + 3) / 38\nhistogram[bin]++\n(hist_lock), respawn").color(GREEN))
    d += flow.Arrow().at(past.S).down()
    d += (drw := flow.Box(w=W, h=0.8).label("drawBall: 2x2 dot"))
    d += flow.Line().at(cnt.S).toy(drw.E[1]); d += flow.Arrow().tox(drw.E[0])
    d.save(f"{OUT}/fig_flow_ball.png", dpi=220)
print("done")
