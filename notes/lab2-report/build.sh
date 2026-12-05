#!/bin/bash
# Rebuild the Lab 2 report: listing -> HTML -> PDF.
#   ./build.sh            (expects the group repo at ~/Developer/Active/RP2350-final, on main)
set -e
cd "$(dirname "$0")"
GROUP="${GROUP:-$HOME/Developer/Active/RP2350-final/Digital_Galton_Board}"
HUNTER="${HUNTER:-$HOME/Developer/Active/ECE4760/Hunter-Adams-RP2040-Demos/VGA_Graphics/Animation_Demo/VGA}"
python3 make_listing.py "$GROUP" "$HUNTER" listing.html
python3 - <<'PY'
s = open("lab2-report.src.html").read()
s = s.replace("<!--LISTING-->", open("listing.html").read())
open("lab2-report.html", "w").write(s)
PY
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="$PWD/lab2-report.pdf" "file://$PWD/lab2-report.html" 2>/dev/null
ls -la lab2-report.pdf
