"""Lab 3 report in three colours: the original draft in pink, what the group has
already added (found in their latest PDF) in blue, and what is still left to add
in black (no highlight). Pictures get a border in the same three colours.

usage: python3 lab3_three_colour.py orig_report.md ops.json out.docx latest_raw.txt
  latest_raw.txt : pdftotext -raw of the group's latest PDF
  orig_report.md : the Google Doc's "report" tab as markdown (the original draft)
  ops.json       : the section texts written for the missing sections
"""
import json, os, re, sys, difflib
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
PINK = "F8C8DC"


def pink_run(r):
    rPr = r._r.get_or_add_rPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), PINK)
    rPr.append(shd)

orig_path, ops_path, out, latest_path = sys.argv[1:5]
import unicodedata
BLUE = "CFE2FF"
BORDER = {"pink": "E05297", "blue": "2A78D6", "black": "000000"}
NG = 5


def norm(w):
    w = unicodedata.normalize("NFKC", w).lower()
    for a, b in (("\u2212", "-"), ("\u2013", "-"), ("\u2014", "-"), ("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u200b", "")):
        w = w.replace(a, b)
    return w.strip(".,;:!?()[]{}\"'*`|\u25cf")


_lt = [x for x in (norm(w) for w in open(latest_path, encoding="utf-8").read().split()) if x]
# only the words the group ADDED count as blue: blank out stretches of the latest PDF that are original text
_ot = [x for x in (norm(w) for w in open(os.path.join(os.path.dirname(os.path.abspath(orig_path)), "orig.txt"), encoding="utf-8").read().split()) if x]
_og = {tuple(_ot[i:i + 5]) for i in range(len(_ot) - 4)}
_isorig = [False] * len(_lt)
for i in range(len(_lt) - 4):
    if tuple(_lt[i:i + 5]) in _og:
        for j in range(i, i + 5):
            _isorig[j] = True
_lt = [w if not o else "\u0000" for w, o in zip(_lt, _isorig)]
LATEST = set()
for k in range(1, NG + 1):
    LATEST |= {g for g in (tuple(_lt[i:i + k]) for i in range(len(_lt) - k + 1)) if "\u0000" not in g}


def present(words):
    """flags: True where a word sits in a run (NG words, or the whole text if shorter) found in the latest PDF"""
    idx = [i for i, w in enumerate(words) if w]
    seq = [words[i] for i in idx]
    hit = [False] * len(seq)
    n = min(NG, len(seq))
    for i in range(len(seq) - n + 1):
        if n and tuple(seq[i:i + n]) in LATEST:
            for j in range(i, i + n):
                hit[j] = True
    f = [False] * len(words)
    for k, i in enumerate(idx):
        f[i] = hit[k]
    for i, w in enumerate(words):
        if not w and 0 < i < len(words) - 1:
            f[i] = f[i - 1] and f[i + 1]
    return f


def shade(r, fill):
    rPr = r._r.get_or_add_rPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    rPr.append(shd)
HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "lab3-figures")
ops = json.load(open(ops_path))
O = open(orig_path, encoding="utf-8").read().split("\n")

H1 = {"Introduction", "Design and Testing Methods", "Results", "Conclusions", "References",
      "Appendix A: Code Listing", "Appendix B: AI prompt log"}
H2 = {"Physics and Control Method", "Software", "Hardware", "Development setup and debugging tools",
      "Testing methods", "Use of AI", "Week-by-week table"}
ORIG_IMAGES = ["fig01-group-architecture.png", "fig02-isr-sequence.png", "fig03-sensor-fusion.png",
               "fig04-pid-feedforward.png", "fig05-vga-plot.png", "fig06-button-schedule.png",
               "fig08-motor-driver-schematic.png", "fig09-block-diagram.png"]
IMG_W = {"fig02-isr-sequence.png": 3.6, "fig05-vga-plot.png": 5.5, "fig08-motor-driver-schematic.png": 5.5}

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(11)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9)


STAR = "\ue000"


def unesc(t):
    """undo Google Docs markdown escapes; a literal * becomes STAR so it isn't read as italics"""
    t = t.replace("\\*", STAR)
    return re.sub(r"\\([\\`_{}\[\]()#+\-.!<>|~])", r"\1", t)


INLINE = re.compile(r"(\*\*\*.+?\*\*\*|\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|\*[^*]+\*)")


def add_runs(par, text, pink, size=None, italic=False, bold=False):
    if pink is True:
        return add_runs_fixed(par, text, PINK, size, italic, bold)
    if pink == "blue":
        return add_runs_fixed(par, text, BLUE, size, italic, bold)
    if pink == "black":
        return add_runs_fixed(par, text, None, size, italic, bold)
    # auto: blue where the words are already in the latest PDF, otherwise black
    toks = []
    for part in INLINE.split(text):
        if not part:
            continue
        b, i, code = bold, italic, False
        if part.startswith("***"):
            part, b, i = part[3:-3], True, True
        elif part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("`"):
            part, code = part[1:-1], True
        elif part.startswith("["):
            part = re.match(r"\[([^\]]+)\]", part).group(1)
        elif part.startswith("*") and len(part) > 2:
            part, i = part[1:-1], True
        for w in re.split(r"(\s+)", part.replace(STAR, "*")):
            if w:
                toks.append((w, (b, i, code)))
    fl = present([norm(w) if not w.isspace() else "" for w, _ in toks])
    cur = None
    def emit(c):
        (st, f), ws = c
        r = par.add_run("".join(ws))
        r.bold = st[0] or None; r.italic = st[1] or None
        if st[2]: r.font.name = "Courier New"
        if size: r.font.size = Pt(size)
        if f: shade(r, BLUE)
    for (w, st), f in zip(toks, fl):
        if cur and cur[0] == (st, f):
            cur[1].append(w)
        else:
            if cur: emit(cur)
            cur = [(st, f), [w]]
    if cur: emit(cur)


def add_runs_fixed(par, text, fill, size=None, italic=False, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        b, i, code = bold, italic, False
        if part.startswith("***"):
            part, b, i = part[3:-3], True, True
        elif part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("`"):
            part, code = part[1:-1], True
        elif part.startswith("["):
            part = re.match(r"\[([^\]]+)\]", part).group(1)
        elif part.startswith("*") and len(part) > 2:
            part, i = part[1:-1], True
        if not part:
            continue
        r = par.add_run(part.replace(STAR, "*"))
        r.bold = b or None; r.italic = i or None
        if code: r.font.name = "Courier New"
        if size: r.font.size = Pt(size)
        if fill: shade(r, fill)


def heading(text, level, pink):
    h = doc.add_heading(level=level)
    add_runs(h, text, pink)


ADDED_IMAGES = {"fig10-vga-demo-sequence.jpg", "fig11-vga-hold-plus60.jpg", "fig12-vga-step-minus60.jpg",
                "fig13-gain-overshoot.png", "fig14-hold-command.png"} | {f"eq{n}.png" for n in range(1, 9)}


def picture(name, w=None, colour=None):
    colour = colour or ("blue" if name in ADDED_IMAGES else "black")
    doc.add_picture(os.path.join(FIG, name), width=Inches(w or IMG_W.get(name, 6.0)))
    doc.paragraphs[-1].alignment = 1
    pic = doc.inline_shapes[-1]._inline.graphic.graphicData.pic
    ln = OxmlElement("a:ln"); ln.set("w", "38100")
    sf = OxmlElement("a:solidFill"); clr = OxmlElement("a:srgbClr"); clr.set("val", BORDER[colour])
    sf.append(clr); ln.append(sf); pic.spPr.append(ln)


def cell_with_equations(cell, txt, colour):
    """text with {{EQ:file.png}} tokens: each equation image on its own line inside the cell"""
    from PIL import Image
    p = cell.paragraphs[0]
    for k, part in enumerate(re.split(r"(\{\{EQ:[^}]+\}\})", txt)):
        m = re.match(r"\{\{EQ:([^}]+)\}\}", part)
        if m:
            path = os.path.join(FIG, m.group(1))
            w_in = min(Image.open(path).size[0] / 300 * 0.62, 4.3)
            q = cell.add_paragraph(); q.alignment = 1
            q.add_run().add_picture(path, width=Inches(w_in))
            p = cell.add_paragraph()
        elif part.strip():
            add_runs(p, part.strip(), colour, size=9)


def table(rows, pink):
    rows = [r for r in rows if any(c.strip() for c in r) and not all(re.fullmatch(r":?-+:?", c.strip() or "-") for c in r)]
    t = doc.add_table(rows=len(rows), cols=max(len(r) for r in rows)); t.style = "Table Grid"
    for i, row in enumerate(rows):
        rc = pink
        if any(QUESTIONS and c.strip() and c.strip() in QUESTIONS for c in row) and len(row) == 2 and (rows[0][0].strip() == "Question"):
            rc = "black"
        elif pink is not True and pink not in ("blue", "black"):
            words = [norm(w) for c in row for w in c.replace(STAR, "*").replace("**", "").split()]
            f = present(words)
            rc = "blue" if sum(f) >= 0.6 * max(1, sum(1 for w in words if w)) else "black"
        for j, txt in enumerate(row):
            p = t.cell(i, j).paragraphs[0]
            if "{{EQ:" in txt:
                cell_with_equations(t.cell(i, j), txt.strip(), rc if "rc" in dir() else pink)
                continue
            add_runs(p, txt.strip(), rc, size=9, bold=(i == 0 and pink is not True))
    doc.add_paragraph()


def code_block(lines, pinkflags, size=7.5):
    p = doc.add_paragraph()
    for k, (l, pk) in enumerate(zip(lines, pinkflags)):
        r = p.add_run(l.replace(STAR, "*") + ("\n" if k < len(lines) - 1 else ""))
        r.font.name = "Courier New"; r.font.size = Pt(size)
        if pk: shade(r, PINK)


def add_mixed(par, text, size=None, italic=False):
    """[[B]]..[[/B]] = blue (already added), [[K]]..[[/K]] = black (still to add); anything else: auto"""
    if "[[" not in text:
        return add_runs(par, text, False, size=size, italic=italic)
    for seg in re.split(r"(\[\[[BK]\]\].*?\[\[/[BK]\]\])", text):
        if not seg:
            continue
        m = re.match(r"\[\[([BK])\]\](.*)\[\[/[BK]\]\]$", seg, re.S)
        if m:
            add_runs(par, m.group(2), "blue" if m.group(1) == "B" else "black", size=size, italic=italic)
        else:
            add_runs(par, seg, False, size=size, italic=italic)


def appendix_b_table():
    """the full prompt log; rows the group kept are blue (their wording), the rest black"""
    theirs = {"23 Oct 19:08": "Explain the PWM changes",
              "23 Oct 20:01": "Read the serial output while we test; why the arm swings",
              "23 Oct 20:14": "A script to sweep P, I and D",
              "23 Oct 21:25": "Plan the overshoot fix;",
              "23 Oct 21:38": "Fix the upward overshoot: try a target ramp, an integral band and feedforward",
              "24 Oct 00:28": "Fan stays on with the kill switch off: find why the MOSFET failed",
              "4 Nov 22:58": "Recalibrate the IMU and find the missing low-pass filter"}
    src = [l for l in open(os.path.join(HERE, "lab3-appendixB.md"), encoding="utf-8").read().split("\n") if l.startswith("|")]
    cells = [[c.strip() for c in l.strip().strip("|").split("|")] for l in src]
    rows = [(["Total"] + c[2:]) if c[0] == "Total" else c[1:] for c in cells]
    rows = [r for r in rows if not all(re.fullmatch(r"-+", c) for c in r if c)]
    t = doc.add_table(rows=len(rows), cols=6); t.style = "Table Grid"
    for i, r in enumerate(rows):
        if i == 0:
            colour, r = "blue", ["Date and start time (UTC)", "What we asked for", "Prompts", "Words (us / Claude)", "Code edits suggested", "Accepted: commit, lines +/\u2212"]
        elif r[0] in theirs:
            colour = "blue"; r = [r[0], theirs[r[0]]] + r[2:]
        else:
            colour = "black"
        for j, txt in enumerate(r):
            add_runs(t.cell(i, j).paragraphs[0], txt, colour, size=9, bold=(i == 0))
    doc.add_paragraph()


# ---------------------------------------------------------------- additions (markdown)
def render_md(md):
    """Render the additions: no highlight."""
    L = md.split("\n"); i = 0
    while i < len(L):
        l = L[i]
        if not l.strip():
            i += 1; continue
        m = re.match(r"^(#{2,4}) (.*)", l)
        if m:
            heading(m.group(2), {2: 1, 3: 2, 4: 3}[len(m.group(1))], False); i += 1; continue
        if l.startswith("```"):
            i += 1; code = []
            while not L[i].startswith("```"):
                code.append(L[i]); i += 1
            code_block(code, [False] * len(code)); i += 1; continue
        if l.strip() == "@APPB":
            appendix_b_table(); i += 1; continue
        m = re.match(r"^@IMG (\S+)(?: (\d+(?:\.\d+)?))?$", l)
        if m:
            picture(m.group(1), float(m.group(2)) if m.group(2) else None); i += 1; continue
        if l.startswith("|"):
            rows = []
            while i < len(L) and L[i].startswith("|"):
                rows.append(L[i].strip().strip("|").split("|")); i += 1
            table(rows, False); continue
        m = re.match(r"^(- |\d+\. )(.*)", l)
        if m:
            if m.group(1) == "- ":
                p = doc.add_paragraph(style="List Bullet"); add_mixed(p, m.group(2))
            else:
                p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.3)
                p.paragraph_format.first_line_indent = Inches(-0.3)
                add_runs(p, m.group(1) + "\t" + m.group(2), False)
            i += 1; continue
        cap = re.match(r"^(Figure|Table|Photo) \d+", l)
        if l.startswith("Table 14."):
            l = "[[K]]" + l + "[[/K]]"
        p = doc.add_paragraph(); add_mixed(p, l, size=9.5 if cap else None, italic=bool(cap))
        i += 1


def section(op_index, start=None, stop=None):
    c = ops[op_index]["content"]
    if start:
        c = c[c.index(start):]
    if stop:
        c = c[:c.index(stop)]
    return c


def fix(md):
    md = md.replace("<?claude block gainchart?>", "@IMG fig13-gain-overshoot.png\n\nFigure 13. Overshoot on take-off (rest to 0°) and on the downward step (+30° to −30°) for the eight gain sets we flew, one demo sequence each (cap 5800, 4 Nov, before I was frozen during the ramp). A missing bar means no overshoot; with Ki 80 and Ki 120 the −30° step stopped short of the target instead.")
    md = md.replace("<?claude block holdchart?>", "@IMG fig14-hold-command.png\n\nFigure 14. Motor command needed to hold each angle with the final settings (mean of the last 1.2 s of each step, Tables 10–11), against the feedforward term 4700·cos(θ)^1.8. The gap at each angle is what the integral term supplies.")
    md = md.replace("*[Insert the VGA photo whose header reads \"angle 0.1 deg\" here as Figure 10.]*", "@IMG fig10-vga-demo-sequence.jpg 5.5")
    md = md.replace("*[Insert the VGA photos whose headers read \"angle 60.0 deg\" (Figure 11) and \"angle −60.0 deg\" (Figure 12).]*",
                    "@IMG fig11-vga-hold-plus60.jpg 4.6\n\n@IMG fig12-vga-step-minus60.jpg 4.6")
    md = md.replace("settling times varied by at most 0.06 s", "settling times varied by at most 0.08 s")
    R = [('from −82° at 60°/s the setpoint alone needs 1.37 s to reach level, so the controller adds about 0.4 s.', 'from −82° at 60°/s the setpoint alone needs 1.37 s to reach level (Equation 2), so the controller adds about 0.4 s.'), ("at Kp 80 the arm sagged to about −34° (80 × 34 ≈ 2700). P alone can't hold level without a large error, which is why I is needed.", "at Kp 80 the arm sagged to about −34°, where P supplies only about 2700 (Equation 4). P alone can't hold level without a large error, which is why I is needed.\n\n@IMG eq4.png 5.5\n"), ('- **Control rate.** The PWM period is (6000 + 1) × 25 / 150 MHz = 1.00017 ms, so the controller runs at 999.8 Hz: 150,000 clock cycles per update.', '- **Control rate.** The PWM period (Equation 5) is 1.00017 ms, so the controller runs at 999.8 Hz: 150,000 clock cycles per update.\n\n@IMG eq5.png 5.5\n'), ('roughly 0.39 ms or 39% of the period. This is calculated from the bus timing, not measured.', 'roughly 0.39 ms or 39% of the period (Equation 6). This is calculated from the bus timing, not measured.'), ("but the interrupt's length; setting it high", "but the interrupt's length; setting it high"), ('the accelerometer smoothing has a time constant of about 20 ms.', 'the accelerometer smoothing has a time constant of about 20 ms (Equation 7).'), ('so the integral term supplies 1700–2900 there.', 'so the integral term supplies 1700–2900 there (Equation 8).')]
    for x, y in R:
        pass
        md = md.replace(x, y)
    md = md.replace("\n- **Sensor delay.**", "\n\n@IMG eq6.png 5.5\n\n- **Sensor delay.**")
    md = md.replace("is not smoothed by our code.\n", "is not smoothed by our code.\n\n@IMG eq7.png 5.5\n")
    md = md.replace("(Equation 8). ", "(Equation 8).\n\n@IMG eq8.png 5.5\n\n")
    md = md.replace("Table 9a. Development steps", "Table 9. Development steps")
    md = md.replace("3 repeat sequences (Table 9)", "3 repeat sequences (Table 10)")
    md = md.replace("The serial commands (Table 2)", "The serial commands (command table, Software)")
    md = md.replace("and drew Figures 1, 7, 13 and 14 from our wiring and logged numbers", "and drew Figures 7, 13 and 14 from our wiring and logged numbers")
    md = md.replace("revised the Design sections, ", "")
    assert "<?claude" not in md and "[Insert" not in md, md[:200]
    return md


ADD = {}
ADD["Development setup and debugging tools"] = fix(section(5, stop="| Tool |").split("\n\n", 1)[1])
ADD["Tools"] = fix(section(5, start="| Tool |", stop="### Testing methods"))
ADD["Design decisions"] = (
    "The design decisions table under Software lists each choice and its alternative. The numbers behind the main ones came from the bench:\n\n"
    "- **PWM about 1 kHz (divider 25, wrap 6000).** The handout limits the PWM frequency by the 4N35 optoisolator's speed [1]. Running the controller in the same PWM-wrap interrupt gives an exact 1 ms control period for free.\n"
    "- **Motor cap 5800.** The climb from level to +30° needs about 5700 for a few seconds; with the cap at 5600 the arm stalled at +26.3° (Testing, problem 8). Holding level takes only about 4600–5100 (Figure 14), so 5800 leaves headroom without letting the integral wind far above what the motor can use.\n"
    "- **Feedforward, Equation 1.** On 23 Oct we measured the command needed to hold each angle open loop (Table 7). Below level it fit 3850·cos(θ)^1.8 to within about 100. After the MOSFET was replaced (problem 6), holding level took about 4700, so the gain became 4700.\n\n@IMG eq1.png 5.5\n\n"
    "- **MPU6050 digital low-pass filter on (register 0x1A = 3, about 44 Hz, 4.9 ms delay [6]; register 0x19 = 0 keeps 1 kHz sampling).** It removes fan vibration inside the IMU, before our 1 kHz sampling can alias it into slow false angles. This was the biggest single fix (problem 7); the two register writes are at the end of Appendix A.\n"
    "- **Startup ramp 60°/s, integral frozen during it.** From rest at about −82° the setpoint takes about 1.4 s to reach level (Equation 2), which keeps the motor from jumping to full command at take-off (problems 5 and 9).\n\n@IMG eq2.png 5.5\n\n"
    "- **One plotted point every 40 ms.** The 530-point screen then holds 21.2 s (Equation 3), so the whole 20 s demo sequence fits (Figure 10).\n\n@IMG eq3.png 5.5")
ADD["Testing methods"] = fix(section(5, start="### Testing methods").split("\n\n", 1)[1])
ADD["Use of AI"] = fix(section(6, stop="### Week-by-week").split("\n\n", 1)[1])
ADD["Week-by-week table"] = fix(section(6, start="### Week-by-week").split("\n\n", 1)[1])
ADD["Results"] = fix(section(7).split("\n\n", 1)[1])
ADD["Conclusions"] = fix(section(9, start="**What we learned.**"))
QUESTIONS = open(os.path.join(HERE, "lab3-questions.md"), encoding="utf-8").read()
ADD["Conclusions"] += QUESTIONS
ADD["References"] = fix(section(10).split("\n\n", 1)[1])
ADD["Appendix B: AI prompt log"] = open(os.path.join(HERE, "lab3-appendixB.md"), encoding="utf-8").read()
ADD["Development setup and debugging tools"] = (
    "[[B]]We used the toolchain for Raspberry Pi Pico extension for VS Code, with the board set to pico2.[[/B]]"
    "[[K]] The toolchain is Pico SDK 2.3.1, ARM GNU toolchain 15.2, CMake and Ninja.[[/K]]"
    "[[B]] Each week\u2019s code in our group repository started from one of the course demos. Week 1 was based on PWM_Demo, and weeks 2 and 3 were based on MPU6050_IMU_Demo.[[/B]]"
    "[[K]] We added the extension's header block to the top of each CMakeLists.txt, so you can open any week's folder by itself in VS Code and get the Compile and Run buttons. You can also build from a terminal with `mkdir build && cd build && cmake .. -DPICO_BOARD=pico2 && make`.[[/K]]"
    "[[B]] We put the Pico into boot mode with a button we wired onto the breadboard, then dragged Helicopter.uf2 onto the drive that showed up. We also connected a Raspberry Pi Debug Probe, which did two jobs. Its UART side is wired to GPIO 0 and 1, and that\u2019s how we talked to the Pico over serial at 115200 baud. We typed the target angle, gains, motor cap and stop commands this way. During tuning we also used it to stream the angle and motor command back to a laptop so we could record each run. Its SWD side plugs into the Pico\u2019s debug port.[[/B]]"
    "[[K]] Starting on November 4 we used it to flash the code with OpenOCD (`program Helicopter.elf verify reset`), so we never had to unplug the Pico from the rig. We also used it to read the angle, target and motor command straight out of the Pico's memory while the arm was flying, without changing the code. All of our November 4 measurements were recorded that way.[[/K]]")
ADD["Use of AI"] = (
    "[[B]]We used Claude (Anthropic, through Claude Code). Appendix B is the prompt log, with the words exchanged and the edits suggested and accepted in each session. .[[/B]]"
    "[[K]] AI-written code is marked in Appendix A with the course's BEGIN/END AI-GENERATED CODE markers [8].[[/K]]\n\n"
    "- [[B]]**Code** Claude assisted us with the IMU low-pass setting and anti-windup.[[/B]][[K]] It also co-wrote most of the other code we added to the course demo: the angle calculation and calibration constants, the VGA plots, PID and the serial commands (week 2), and the button sequence, feedforward and startup ramp (week 3). Each of those commits carries a Co-Authored-By: Claude line in our repository [9]. The IMU power-cycle and the move of I\u00b2C to GPIO 12/13 are a teammate's commit with no AI. Hunter Adams' demos supplied the VGA driver, protothreads, MPU6050 driver and the program structure [2].[[/K]]\n"
    "- [[B]]**How we used its suggestions** Every change was built and flown on our rig before we kept it. Several suggestions were tried and dropped after testing.[[/B]][[K]] These were a target ramp and an integral band (problem 4), and an automatic \u201cno lift\u201d stop that we reverted before a powered test.[[/K]]\n"
    "- [[B]]**Testing** Claude wrote the trial scripts so it could run many angles then we could evaluate how we need to further tune the PID[[/B]][[K]]. It also ran the scripted bench runs over the Debug Probe while we watched the arm and held the kill switch. All measured values in this report come from those logs, our meter readings or the VGA screen.[[/K]]\n"
    "- [[B]]**Debugging** When we had unexplained problems that we were having trouble to fix we asked Claude for possible explanations for why things weren't working.[[/B]]\n"
    "- [[B]]**Understanding** Claude also helped explain to us the reason for the failed MOSFET and the IMU filter register issues.[[/B]]\n"
    "- [[K]]**This report** Claude drafted the Development setup, Testing, Results, Conclusions, References and Appendix B sections from our data and code, and drew Figures 7, 13 and 14. We checked every number against the logs.[[/K]]")
ADD["Appendix B: AI prompt log"] = (
    "[[B]]Counts come from the saved Claude Code session transcripts and from git. \u201cEdits suggested\u201d counts Claude's edits to our code files; \u201caccepted\u201d is what we committed. Edits that were not committed were tried on the bench and dropped.[[/B]]"
    "[[K]] \u201cWords\u201d counts the words we typed and the words Claude wrote in its replies, not code or tool output. Accepted lines count code files only (.c, .h, .py, CMakeLists.txt), leaving out the course's VGA and protothreads files. Work on CAD models of the rig is not included.[[/K]]\n\n"
    "@APPB\n\n"
    "[[B]]Table 13. Claude Code sessions that produced code in our submission, newest first.[[/B]]"
    "[[K]] The full log has one row per request, oldest first: rows 1\u201312 are session 1, rows 13\u201317 session 2 and rows 18\u201323 session 3, totalling 196 prompts, 8,317 / 67,267 words, 47 edits suggested and +1,202 / \u2212151 lines accepted. The teammate's \u201cWeek 2 checkoff\u201d commit (d92fcad) has no AI co-author.[[/K]]")
HARDWARE_ADD = ("@IMG fig07-circuit.png\n\nFigure 7. The whole circuit as built: every Pico pin used, and the motor board's isolated side (the board is now fitted with an IRF520 in place of the IRLB8721 shown in the course schematic above).\n\n"
                "@IMG bench-photo-6.jpg 3.0\n\nPhoto 1. The rig: the arm hangs from a hinge on the end of the wooden base, with the IMU near the hinge and the ducted fan at the tip.\n\n"
                "@IMG bench-photo-5.jpg 3.0\n\nPhoto 2. The breadboard from above: Pico 2, VGA adapter on GPIO 16–21, and the wires to the IMU, button and motor board.\n\n"
                "@IMG bench-photo-1.jpg 5.0\n\nPhoto 3. The bench during testing: the arm hangs off the table edge, with the breadboard, motor board and laptop behind it.")

# ---------------------------------------------------------------- AI markers for the original listing
MARK = open(os.path.join(HERE, "lab3-listing", "helicopter.c"), encoding="utf-8").read().split("\n")
status, mlines, cur = [], [], "demo"
for l in MARK:
    if "BEGIN AI-GENERATED" in l: cur = "ai"; continue
    if "BEGIN GROUP-MEMBER" in l: cur = "group"; continue
    if "END AI-GENERATED" in l or "END GROUP-MEMBER" in l: cur = "demo"; continue
    mlines.append(l.strip()); status.append(cur)
B_AI = "// ################## BEGIN AI-GENERATED CODE ##################"
E_AI = "// ################### END AI-GENERATED CODE ###################"
B_GR = "// ---- BEGIN GROUP-MEMBER CODE (no AI) ----"
E_GR = "// ---- END GROUP-MEMBER CODE ----"


def listing(orig_lines):
    src = [unesc(l) for l in orig_lines]
    sm = difflib.SequenceMatcher(None, [l.strip() for l in src], mlines, autojunk=False)
    st_of = ["demo"] * len(src)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                st_of[i1 + k] = status[j1 + k]
        elif tag == "replace":
            for k in range(i2 - i1):
                st_of[i1 + k] = status[min(j1 + k, j2 - 1)]
    # blank lines take the status of the line before, so markers don't split on blanks
    for k in range(1, len(src)):
        if not src[k].strip():
            st_of[k] = st_of[k - 1] if (k + 1 < len(src) and st_of[k + 1] == st_of[k - 1]) else "demo"
    out, pk, prev = [], [], "demo"
    for l, s in zip(src, st_of):
        if s != prev:
            if prev == "ai": out.append(E_AI); pk.append(False)
            if prev == "group": out.append(E_GR); pk.append(False)
            if s == "ai": out.append(B_AI); pk.append(False)
            if s == "group": out.append(B_GR); pk.append(False)
            prev = s
        out.append(l); pk.append(True)
    if prev == "ai": out.append(E_AI); pk.append(False)
    if prev == "group": out.append(E_GR); pk.append(False)
    return out, pk


# ---------------------------------------------------------------- walk the original
img_i = 0
i = 0
while i < len(O):
    l = O[i]
    s = l.strip()
    if not s:
        i += 1; continue
    if s == "# **Appendix A: Code Listing**":
        heading("Appendix A: Code Listing", 1, True)
        p = doc.add_paragraph()
        add_runs(p, "Lines between \u201cAI-GENERATED CODE\u201d markers were written with Claude. The base of all code is adapted from Hunter Adams' MPU6050_IMU_Demo [2].", "blue")
        add_runs(p, " Lines between GROUP-MEMBER markers are a teammate's, written without AI. The markers come from comparing this file line by line with the course demo, as the course policy requires [8]. The listing is followed by the one change to the course's mpu6050.c.", "black")
        j = i + 1
        while not O[j].strip().startswith("# **Appendix B"):
            j += 1
        code, pk = listing([x for x in O[i + 1:j]])
        code_block(code, pk)
        render_md("```\n    // ################## BEGIN AI-GENERATED CODE ##################\n    // Sample rate: 1 kHz with the low-pass filter on, so the divider is 0\n    uint8_t gyro_rate[] = {0x19, 0b00000000} ;\n    i2c_write_blocking(I2C_CHAN, ADDRESS, gyro_rate, 2, false);\n\n    // Low-pass filter inside the IMU: about 44 Hz, 5 ms delay. It takes out\n    // motor vibration before we sample it, which would otherwise alias into\n    // slow false readings.\n    uint8_t dlpf[] = {0x1a, 0b00000011} ;\n    i2c_write_blocking(I2C_CHAN, ADDRESS, dlpf, 2, false);\n    // ################### END AI-GENERATED CODE ###################\n```")
        i = j; continue
    m = re.match(r"^(#{1,3}) \*\*([^*].*?)\s*\*\*\s*$", s)
    if m and not s.startswith("# ***"):
        name = unesc(m.group(2)).strip()
        if name.startswith("ECE 4760 Lab 3 Report"):
            h = doc.add_heading(level=0); add_runs(h, unesc(m.group(2)).strip(), True)
            for txt, col in (("Key (delete before submitting): ", "black"), ("pink = in the original draft", True), ("   ", "black"),
                             ("blue = already added in the latest version", "blue"), ("   ", "black"), ("no highlight = still left to add", "black")):
                pass
            key = doc.add_paragraph()
            add_runs(key, "Key (delete before submitting):  ", "black", size=9.5, bold=True)
            add_runs(key, "pink = in the original draft", True, size=9.5)
            add_runs(key, "   ", "black", size=9.5)
            add_runs(key, "blue = already added in the latest version", "blue", size=9.5)
            add_runs(key, "   no highlight = still left to add.", "black", size=9.5)
            add_runs(key, "  Pictures have a border in the same colour (black border = still to add).", "black", size=9.5)
        else:
            lvl = 1 if name in H1 else 2 if name in H2 else 3
            heading(unesc(m.group(2)).strip(), lvl, True)
        if name in ADD:
            # keep the original's own lines under this heading first (Conclusions has two paragraphs)
            j = i + 1
            while j < len(O) and not re.match(r"^#{1,3} \*\*[^*]", O[j].strip()):
                if O[j].strip():
                    p = doc.add_paragraph(); add_runs(p, unesc(re.sub(r"^#\s+", "", O[j].strip())), True)
                j += 1
            render_md(ADD[name])
            i = j; continue
        i += 1; continue
    if s.startswith("|"):
        rows = []
        while i < len(O) and O[i].strip().startswith("|"):
            rows.append([unesc(c) for c in O[i].strip().strip("|").split("|")]); i += 1
        table(rows, True); continue
    text = unesc(re.sub(r"^#{1,3}\s+", "", s))
    if "[image]" in text:
        before, after = text.split("[image]", 1)
        if before.strip():
            p = doc.add_paragraph(); add_runs(p, before.strip(), True)
        picture(ORIG_IMAGES[img_i], colour="pink"); img_i += 1
        if after.strip():
            p = doc.add_paragraph(); add_runs(p, after.strip(), True)
        i += 1; continue
    cap = re.match(r"^\*{0,3}Figure", text)
    p = doc.add_paragraph(); add_runs(p, text, True, size=9.5 if cap else None)
    if text.startswith("Figure x. Block diagram"):
        render_md(HARDWARE_ADD)
    i += 1

assert img_i == len(ORIG_IMAGES), img_i
doc.save(out)
print("saved", out, "images", img_i)
