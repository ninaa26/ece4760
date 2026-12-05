# Lab notebook — Lab 2, Digital Galton Board

ECE 4760 (undergraduate), Cornell, Fall 2026
Board: Raspberry Pi Pico 2 / RP2350
Field guide: https://claude.ai/artifact/1DHuDbKJNWfoRbP3T7d65Z

Fields written as `___` still need to be filled in from the bench. Don't write
a number here that wasn't read off an instrument or the screen.

---

## 1. Timeline

| Date | Work |
| --- | --- |
| 2026-09-23 | VS Code set up. `Lab2_Galton/` copied from the course Animation Demo (GitHub version of 15 Sep 2026). VGA adapter and encoder on a fresh breadboard. **Week 1, step 1 working on the board** (the unmodified demo shows two balls bouncing in a box), on the second monitor tried. |

---

## 2. Hardware as built

A fresh breadboard; nothing is carried over from Lab 1.

| Part | Connection | Notes |
| --- | --- | --- |
| Pico 2 | lies along the breadboard, USB at the left end | pins 40 → 21 along the top edge, 1 → 20 along the bottom |
| 4760 VGA Adapter Board (V. Hunter Adams) | its 7-pin header sits one hole above Pico pins 27 → 21, in the same numbered strips | order left to right: RED, BLUE, H GREEN, L GREEN, GND, VSYNC, HSYNC = GP21, GP20, GP19, GP18, GND, GP17, GP16. The four colour resistors are on the adapter; values ___ |
| VGA cable | adapter → monitor | |
| Rotary encoder, Bourns PEC11 | A → GP2 (pin 4), B → GP3 (pin 5), C → GND | as in the group's encoder code; part number ___; not yet pushed into the breadboard (wires on its legs) |
| Encoder push switch | → GP4 (pin 6) and GND | wired (final) |
| MCP4822 DAC + audio jack (Same Sky SJ1-3553NG) | GP5/6/7 → CS/SCK/SDI; VOUTA (pin 8) → jack tip (pin 2), sleeve (pin 1) → GND, ring not connected; LDAC, VSS → GND; VDD 3.3 V | final wiring 2026-10-23 (`notes/lab2-report/figures/fig_breadboard.png`) |
| Reset button (optional) | across RUN (pin 30) and GND (pin 28) | press = restart; flashing still needs BOOTSEL held while plugging in USB |

---

## 3. Bench log

### Step 1 — the demo, unmodified (2026-09-23)

1. Flashed `Lab2_Galton` (the untouched demo). **Monitor 1 stayed plain black**
   with its input on VGA. It didn't show a "no signal" message.
2. Flashed `tools/vga-test`: four full-height colour stripes, and the on-board
   LED toggled every 30 frames. **LED blinked about once a second, but monitor 1
   was still black.** A 1 s blink means the Pico was producing 60 frames per
   second, so the chip, the VGA library and the build were all fine.
3. Checked the wiring from an overhead photo. The adapter header is in the same
   numbered strips as Pico pins 27–21, HSYNC is on pin 21, and nothing is in a
   power rail.
4. **Monitor 2 showed the demo correctly.** Cause: monitor 1 (model ___).
   It didn't accept the Pico's 640 × 480 signal, or its VGA input or cable was
   faulty; not narrowed down further.

Lesson for the report: blink an LED from the frame loop to split "the Pico
isn't producing frames" from "the frames don't reach the screen."

### Step 2 — rotary encoder (2026-09-23)

The group wrote its own encoder program: an interrupt on A's falling edge, a
3 ms time-based debounce, and B read at that moment to get the direction.
On the board it sometimes needed 2 clicks to change the count (23 Sep).
Claude pointed out two ways that version could miscount (A also rattles as it
opens, half-way through a clockwise click, when B is already LOW; and the
datasheet allows up to 5 ms of bounce against a 3 ms filter), and changed it
to interrupt on both edges of A and B and follow the four-state quadrature
sequence with a lookup table, counting only when the knob is back at rest.
Checked on the laptop: 10 clicks each way exact, including 4 rattles on every
edge. Merged into the demo as week 1 step 2 in `Lab2_Galton/animation.c`.
The fixed version is in `Lab2_Galton/animation.c` (guide step 3) but was not
flashed this session. Accuracy test on the board (10 clicks each way, slow and
fast): ___

### Flashing notes

- The Mac only sees the Pico in BOOTSEL mode. The course demos don't enable USB
  serial, so a running Pico doesn't show up over USB at all.
- `./flash.sh` builds, waits up to 2 minutes for the RP2350 drive, and copies the
  program. If the build fails, it now stops and lists the errors instead of
  flashing the previous `.uf2`.

---

### Final code, USB test build (2026-10-13)

Read over USB serial from the board (test build of the final code with
USB stdio on; USB needs ~2.4 KB of RAM, so this build has MAX_BALLS 21500,
not 21700). Bounciness 0.35, no screen connected.

- 21,500 balls: frame 16,352-16,494 us (budget 16,667), late frames 0
  over ~30 s. Core 0 ~13,950-14,100 us, core 1 ~13,900-14,130 us.
- Histogram after 119,116 balls: 1361 1550 2592 4193 6923 9754 11960 14163
  14723 13640 12236 9408 6680 4608 2460 1421 1444 (peak in the middle bin).
- RAM: 520,688 bytes static (balls 430,000).
- Final build (21,700 balls, no USB) not yet measured: ___ (frame time / LED)

Simulator check (tools/galton-sim): old and cleaned-up code give identical
ball counts, histograms and thunk counts for the same inputs.

### Final code, automatic bench run over USB (2026-10-13, 12:08-12:19)

Test copy of the final code (group repo `main`, 8e6eaad) with USB serial and an
automatic test plan; physics/drawing/sound unchanged. To make room for USB at
21,700 balls: no heap, smaller USB buffers, peg/histogram arrays (680 B) in
scratch RAM. Raw log: `notes/lab2-report/data/bench_board.txt`.

- Frame period (time between frame starts): 16,768 us (59.64 Hz), every run
  except bounciness 0.05.
- Bounciness 0.20, mean / worst frame compute time (us), late (> 16,667):
  1,000: 2,818 / 2,900 / 0 · 5,000: 5,547 / 5,659 / 0 · 10,000: 8,846 / 9,010 / 0 ·
  15,000: 12,134 / 12,361 / 0 · 20,000: 15,433 / 15,688 / 0 ·
  21,700: 16,507 / 16,720 / 7 of 300. Fit: 2,208 us + 0.661 us per ball.
- 60 s at 21,700 balls, bounciness 0.20: 302,382 balls, mean 7.994 bins,
  sd 2.069 bins; frame 16,552 mean / 16,778 worst; 107 of 3,600 late.
- New-peg hits (playThunk calls): 73,878 per second at 21,700 balls (DAC plays
  52,643 samples per second).
- Bounciness sweep at 21,700 (20 s each): best match to the ideal binomial at
  0.20 and 0.25 (sd 2.07, 2.11); 0.05 overloads (1,159 of 1,200 late).

## 4. AI use (for the report's prompt log)

Claude (Claude Code) was used on 2026-09-23 for:

- The field guide (requirements, wiring, explanations, week 1 step list).
- The week 1 edits to `animation.c`, shown step by step in the guide. Each step
  compiled; per-step counts of lines added and removed are shown in the guide.
  Which edits were typed as given and which were changed: ___
- `tools/vga-test` (the colour-stripe test).
- The fix to the group's encoder code (both-edge quadrature table), and the
  guide generator in `tools/lab2-guide/`.
- The `flash.sh` fixes (show build errors; work with folders like `tools/vga-test`)
  and the VS Code tasks.

Words exchanged: ___ (take from the session transcript when writing the report)

Claude (Claude Code) was used again on 2026-10-13, on the group repo
(`RP2350-projects-for-ECE4760`, branch `final-submission`, commit `3e7c33e`):

- Worked out the maximum ball count that fits in RAM by building the code at
  several values of `MAX_BALLS` (21,862 links, 21,900 does not).
- Set `MAX_BALLS` to 21700 (the student asked for this value).
- Reformatted `animation.c` to match the layout of Hunter's Animation_Demo.
  The logic is the same except: histogram counts use a spinlock instead of
  `__atomic` builtins, random vx uses `rand()` instead of `get_rand_32()`,
  and dead code was removed. Checked by a build and by diffing the code with
  comments and whitespace stripped. Not yet checked on the board: ___
- Restored Hunter's original whitespace in `VGA/vga16_graphics_v3.c`.
- Removed `build/` and `works` from the repo; rewrote the READMEs.
- Code lines added / removed (git diff --stat): ___ (from the commit)
- Rewrote the comments in `animation.c` and the group's comments in the
  VGA files, plus both READMEs, in a plainer style (commit after `3e7c33e`
  on `final-submission`). Hunter's original comments kept word for word.
  Code checked unchanged (comments-stripped diff, same simulator output).
- Wrote `tools/galton-sim/` (Mac simulator for the group's code) and a
  USB-report test build (not part of the submission).
- 2026-10-13 (afternoon): Claude wrote the USB bench build, the simulator
  additions, the report figures/plot scripts and the Lab 2 report draft
  (`notes/lab2-report/`). Report text is AI-drafted and must be cited or
  rewritten (see the draft's first box).
