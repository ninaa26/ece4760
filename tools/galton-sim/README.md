# galton-sim: run a Lab 2 program on the Mac

Runs the same C file you flash to the Pico, in a 640x480 window on the Mac.
Handy for checking physics and drawing when you're away from the bench.

    brew install sdl2                        # once
    tools/galton-sim/run.sh                  # runs programs/checkpoint3.c
    tools/galton-sim/run.sh Lab2_Galton/animation.c

| On the Pico | In the sim |
| --- | --- |
| VGA screen | the window (drawn with the real `vga16_graphics_v3.c`) |
| Turn the encoder | arrow keys or mouse wheel (right/up = clockwise) |
| Encoder push switch (GP4) | space bar |
| DAC through DMA | the Mac's speakers |

**How it works, in plain words:** the Pico SDK calls (GPIO, DMA, SPI, clocks)
are replaced by stand-ins in `include/pico_sim.h` and `sim_main.c`. Most do
nothing; the knob pretends to pull encoder pin A low with B high or low,
which calls your interrupt just like the real encoder. Every 1/60 s the sim
shows the buffer you drew and swaps buffers, like the VGA driver does.

**What it can't tell you:** the Mac is far faster than the Pico, so a
program that runs smoothly here may still drop frames on the board, and
timing and wiring bugs only show up on hardware. Always check on the board.

Snapshot without watching: `SIM_SNAPSHOT=out.bmp SIM_SECONDS=10 tools/galton-sim/run.sh`

(Verilator isn't used: it simulates chip designs written in Verilog, not C
programs, so it can't run this code.)
