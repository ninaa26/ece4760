#!/bin/bash
# Build a Lab 2 program for the Mac and run it in a window.
#
#   tools/galton-sim/run.sh                      # runs programs/checkpoint3.c
#   tools/galton-sim/run.sh Lab2_Galton/animation.c
#
# Needs: brew install sdl2
set -e
SIM="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$SIM/../.." && pwd)"
ARG="${1:-$SIM/programs/checkpoint3.c}"
PROG="$(cd "$(dirname "$ARG")" && pwd)/$(basename "$ARG")"
LIB="$REPO/Lab2_Galton"          # VGA library + protothreads header
OUT="$SIM/build"
mkdir -p "$OUT"

# The real VGA drawing code, minus the two functions that talk to PIO/DMA
# hardware (sim_main.c supplies those).
awk '
  /^void initVGA\(\)/ || /^int draw_start_signal\(void\)/ { skip = 1 }
  !skip { print }
  skip && /^}/ { skip = 0 }
' "$LIB/VGA/vga16_graphics_v3.c" > "$OUT/vga16_sim.c"

CFLAGS="$(sdl2-config --cflags) -O2 -g -fgnu89-inline -w -I$SIM/include -I$LIB -I$LIB/VGA"

cc $CFLAGS -c "$OUT/vga16_sim.c" -o "$OUT/vga.o"
cc $CFLAGS -include "$SIM/include/pt_sim_lc.h" -Dmain=pico_main -c "$PROG" -o "$OUT/program.o"
cc $CFLAGS -c "$SIM/sim_main.c" -o "$OUT/sim_main.o"
cc "$OUT/vga.o" "$OUT/program.o" "$OUT/sim_main.o" $(sdl2-config --libs) -lm -Wl,-w -o "$OUT/galton-sim"

echo "Running $(basename "$PROG")  (arrows / mouse wheel = knob, space = button, Esc = quit)"
exec "$OUT/galton-sim"
