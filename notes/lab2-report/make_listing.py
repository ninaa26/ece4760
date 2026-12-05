"""Builds appendix A (code listing) for the Lab 2 report as an HTML fragment.

    python3 make_listing.py <Digital_Galton_Board folder> <Hunter's Animation_Demo/VGA folder> listing.html

- animation.c in full, inside the course's AI-code banner (see the report's AI section
  for why the whole file is bannered and where each part of the logic came from)
- the group's changes to Hunter's VGA library as a unified diff against the course demo
"""
import difflib, html, sys
from pathlib import Path

src, hunter, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
BEGIN = "// ################## BEGIN AI-GENERATED CODE ##################"
END = "// ################### END AI-GENERATED CODE ###################"


def read(p):
    return p.read_text().replace("\r\n", "\n").rstrip("\n").split("\n")


def numbered(lines, start=1):
    rows = []
    for i, l in enumerate(lines, start):
        cls = ' class="ai"' if l.startswith("// ####") else ""
        rows.append(f'<span class="ln">{i:4d}</span>  <span{cls}>{html.escape(l)}</span>')
    return "\n".join(rows)


anim = read(src / "animation.c")
body = [BEGIN,
        "// (whole file: see report section 2.9 and Table A1 for which parts of the logic",
        "//  the group wrote and which were AI-generated or AI-modified)"] + anim + [END]
parts = ['<h3>A.1 animation.c (complete)</h3>',
         f'<pre class="code">{numbered(body)}</pre>']

parts.append('<h3>A.2 Changes to Hunter\'s VGA library (unified diff against the course Animation_Demo)</h3>')
parts.append('<p>Lines starting with <code>-</code> are Hunter\'s original; lines starting with <code>+</code> are ours. '
             'Everything not shown is unchanged from the course demo [4].</p>')
for f in ["vga16_graphics_v3.h", "vga16_graphics_v3.c", "rgb.pio", "hsync.pio", "vsync.pio"]:
    a, b = read(hunter / f), read(src / "VGA" / f)
    diff = list(difflib.unified_diff(a, b, f"Hunter: VGA/{f}", f"ours: VGA/{f}", n=2, lineterm=""))
    if not diff:
        continue
    rows = []
    for l in diff:
        c = "add" if l.startswith("+") and not l.startswith("+++") else "del" if l.startswith("-") and not l.startswith("---") else "hdr" if l.startswith("@@") else ""
        rows.append(f'<span class="{c}">{html.escape(l)}</span>')
    banner = {"vga16_graphics_v3.h": "2-color change: commit 55ae204 (AI-generated)",
              "vga16_graphics_v3.c": "2-color change: commit 55ae204 (AI-generated)",
              "rgb.pio": "2-color change: commit 55ae204 (AI-generated); clock divider x VGA_CLK_MULT: commit c5c1f25 (AI use: ___)",
              "hsync.pio": "clock divider x VGA_CLK_MULT: commit c5c1f25 (AI use: ___)",
              "vsync.pio": "clock divider x VGA_CLK_MULT: commit c5c1f25 (AI use: ___)"}[f]
    parts.append(f'<h4>VGA/{f}</h4><p class="sub">{banner}</p>')
    parts.append(f'<pre class="code diff">{html.escape(BEGIN)}\n' + "\n".join(rows) + f'\n{html.escape(END)}</pre>')
out.write_text("\n".join(parts))
print(f"wrote {out}: {len(anim)} lines of animation.c")
