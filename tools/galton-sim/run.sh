#!/bin/bash
# Build and run the Galton board simulator on the Mac (needs: brew install sdl2).
#
#   tools/galton-sim/run.sh <Digital_Galton_Board folder>            # window
#   tools/galton-sim/run.sh <folder> --frames 1800 --snapshot a.bmp  # headless, 30 s
#       [--video a.mp4] [--report 60] [--keys "600:D,900:b"] [--hist]
#
# Window keys: arrows / mouse wheel = knob, space = button, q = quit.
# --keys (headless): at frame F, u/d = one click, U/D = 10 clicks, b = button.
#
# Compiles a copy of the folder's animation.c (unchanged) and the drawing
# half of its VGA/vga16_graphics_v3.c; initVGA's PIO/DMA setup is left out.
set -e
SIM="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "${1:?usage: run.sh <Digital_Galton_Board folder> [options]}" && pwd)"
shift
OUT="$SIM/build"
# The Command Line Tools SDK on this Mac (27.0) won't link; Xcode's does
export SDKROOT="${SDKROOT:-$(xcrun --sdk macosx --show-sdk-path)}"
rm -rf "${OUT:?}"; mkdir -p "$OUT/stubs/pico" "$OUT/stubs/hardware/structs" "$OUT/VGA"

for h in pico/stdlib.h pico/multicore.h hardware/gpio.h hardware/clocks.h hardware/dma.h \
         hardware/spi.h hardware/sync.h hardware/vreg.h hardware/pio.h \
         hardware/structs/qmi.h hardware/structs/ioqspi.h pico/rand.h pt_cornell_rp2040_v1_4.h \
         hsync.pio.h vsync.pio.h rgb.pio.h; do
  echo '#include "sim_pico.h"' > "$OUT/stubs/$h"
done

# The group's code, copied so its own pt_cornell header isn't picked up
cp "$SRC/animation.c" "$OUT/"
cp "$SRC"/VGA/*.h "$SRC/VGA/font_glcd.c" "$OUT/VGA/"
# Drop initVGA (PIO + DMA setup) from the VGA library; keep everything else
tr -d '\r' < "$SRC/VGA/vga16_graphics_v3.c" |
  awk '/^void initVGA\(\) *\{/{skip=1} !skip{print} skip&&/^}$/{skip=0; print "void initVGA() { current_draw_buffer = (char *)vga_buffer_0 ; }"}' \
  > "$OUT/VGA/vga16_graphics_v3.c"

CFLAGS="$(sdl2-config --cflags) -O2 -g -I$SIM -I$OUT/stubs -w"
cc $CFLAGS -Dmain=main_pico -c "$OUT/animation.c" -o "$OUT/animation.o"
cc $CFLAGS -c "$OUT/VGA/vga16_graphics_v3.c" -o "$OUT/vga.o"
cc $CFLAGS -c "$SIM/sim_main.c" -o "$OUT/sim_main.o"
cc "$OUT"/{animation,vga,sim_main}.o $(sdl2-config --libs) -lm -o "$OUT/galton-sim" 2>&1 | grep -v "ld: warning" || true
[ -x "$OUT/galton-sim" ] || { echo "link failed"; exit 1; }
exec "$OUT/galton-sim" "$@"
