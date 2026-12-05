"""Lab 3 report: the group's original draft, verbatim, highlighted pink, with only the
missing sections added (no highlight). Writes a .docx.

usage: python3 lab3_merge_build.py orig_report.md ops.json out.docx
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
    if os.environ.get("NO_HIGHLIGHT"):
        return
    rPr = r._r.get_or_add_rPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), PINK)
    rPr.append(shd)

orig_path, ops_path, out = sys.argv[1:4]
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
        if pink: pink_run(r)


def heading(text, level, pink):
    h = doc.add_heading(level=level)
    add_runs(h, text, pink)


def picture(name, w=None):
    doc.add_picture(os.path.join(FIG, name), width=Inches(w or IMG_W.get(name, 6.0)))
    doc.paragraphs[-1].alignment = 1


def cell_with_equations(cell, txt, colour):
    """text with {{EQ:file.png}} tokens: each equation image on its own line inside the cell"""
    from PIL import Image
    p = cell.paragraphs[0]
    for k, part in enumerate(re.split(r"(\{\{EQ:[^}]+\}\})", txt)):
        m = re.match(r"\{\{EQ:([^}]+)\}\}", part)
        if m:
            path = os.path.join(FIG, m.group(1))
            w_in = Image.open(path).size[0] / 300 * 0.62
            q = cell.add_paragraph(); q.alignment = 1
            q.add_run().add_picture(path, width=Inches(w_in))
            p = cell.add_paragraph()
        elif part.strip():
            add_runs(p, part.strip(), colour, size=9)


def table(rows, pink):
    rows = [r for r in rows if any(c.strip() for c in r) and not all(re.fullmatch(r":?-+:?", c.strip() or "-") for c in r)]
    t = doc.add_table(rows=len(rows), cols=max(len(r) for r in rows)); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, txt in enumerate(row):
            p = t.cell(i, j).paragraphs[0]
            if "{{EQ:" in txt:
                cell_with_equations(t.cell(i, j), txt.strip(), rc if "rc" in dir() else pink)
                continue
            add_runs(p, txt.strip(), pink, size=9, bold=(i == 0 and not pink))
            if ORANGE_ON and len(row) > 1 and row[1].strip() in ORANGE_ROWS:
                for r_ in p.runs: orange_run(r_)
    doc.add_paragraph()


ORANGE_ON = bool(os.environ.get("ORANGE"))
ORANGE_ROWS = {"23 Oct 19:08", "23 Oct 19:40", "23 Oct 20:01", "23 Oct 21:38", "24 Oct 00:28", "4 Nov 21:28", "4 Nov 22:58", "4 Nov 23:04"}


def orange_run(r):
    rPr = r._r.get_or_add_rPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "FFD8A8")
    rPr.append(shd)


def orange_flags(code):
    """lines of code from the prompt-log rows the group picked: feedforward (23 Oct 21:38),
    IMU low-pass filter (4 Nov 22:58), anti-windup and final tune (4 Nov 23:04)"""
    keys = {"#define FF_GAIN 4700.0f", "volatile float ff_gain = FF_GAIN ;", "if (i_term < -ff_gain) i_term = -ff_gain ;",
            "float c = cosf(setpoint / RAD_TO_DEG) ;", "if (ff_gain > 0.0f && c > 0.0f) out += ff_gain * powf(c, 1.8f) ;",
            "#define MOTOR_CAP 5800", "volatile float Kp = 150.0f ;", "volatile float Kd = 30.0f ;",
            "if (!starting) i_term += Ki * error * DT ;",
            "if (!starting && ((out > motor_cap && error > 0.0f) || (out < 0 && error < 0.0f)))", "i_term -= Ki * error * DT ;",
            "uint8_t gyro_rate[] = {0x19, 0b00000000} ;", "i2c_write_blocking(I2C_CHAN, ADDRESS, gyro_rate, 2, false);",
            "uint8_t dlpf[] = {0x1a, 0b00000011} ;", "i2c_write_blocking(I2C_CHAN, ADDRESS, dlpf, 2, false);"}
    f = [l.strip() in keys for l in code]
    # the f (feedforward) serial command block
    for k, l in enumerate(code):
        if "// f: feedforward gain" in l:
            m = k
            while "ff_gain = float_in" not in code[m]:
                f[m] = True; m += 1
            f[m] = True
    # the comment lines right above a highlighted line go with it
    for k in range(len(code) - 1, 0, -1):
        if f[k]:
            m = k - 1
            while m >= 0 and code[m].strip().startswith("//") and "#####" not in code[m] and "----" not in code[m]:
                f[m] = True; m -= 1
    return f


def code_block(lines, pinkflags, size=7.5, oflags=None):
    p = doc.add_paragraph()
    oflags = oflags or [False] * len(lines)
    for k, (l, pk, ok) in enumerate(zip(lines, pinkflags, oflags)):
        r = p.add_run(l.replace(STAR, "*") + ("\n" if k < len(lines) - 1 else ""))
        r.font.name = "Courier New"; r.font.size = Pt(size)
        if pk: pink_run(r)
        if ok and ORANGE_ON: orange_run(r)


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
                p = doc.add_paragraph(style="List Bullet"); add_runs(p, m.group(2), False)
            else:
                p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.3)
                p.paragraph_format.first_line_indent = Inches(-0.3)
                add_runs(p, m.group(1) + "\t" + m.group(2), False)
            i += 1; continue
        cap = re.match(r"^(Figure|Table|Photo) \d+", l)
        p = doc.add_paragraph(); add_runs(p, l, False, size=9.5 if cap else None, italic=bool(cap))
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
    md = md.replace("We checked every number against the logs.", "We checked every number against the logs. We also had Claude rewrite the comments in our code in plainer words; the code itself did not change, and the AI-generated parts are still marked in Appendix A.")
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
        add_runs(p, "How to read this listing: blocks headed \"Hunter's demo code (unchanged)\" are from Hunter Adams' MPU6050_IMU_Demo [2] and we kept them as they were, including his header comment at the top. Blocks between BEGIN/END AI-GENERATED CODE markers are code we added with Claude's help, marked the way the course policy asks [8]. Blocks between GROUP-MEMBER markers were written by a teammate without AI. We found the blocks by comparing our file line by line with the course demo. Where we took out demo code, it was the raw accelerometer and gyro plotting, which we replaced with the angle, target and motor plots. After the listing is the one change we made to the course's mpu6050.c.", False)
        j = i + 1
        while not O[j].strip().startswith("# **Appendix B"):
            j += 1
        orig_set = {unesc(x).strip() for x in O[i + 1:j] if x.strip()}
        code = open(os.path.join(HERE, "lab3-listing", "helicopter_marked.c"), encoding="utf-8").read().rstrip("\n").split("\n")
        marker = lambda l: l.startswith("// ####") or l.startswith("// ---- ")
        pk = [(not marker(l)) and bool(l.strip()) and l.strip() in orig_set for l in code]
        code_block(code, pk, oflags=orange_flags(code))
        _mpu = "    // ################## BEGIN AI-GENERATED CODE ##################\n    // sample rate stays 1 kHz with the filter on (divider = 0)\n    uint8_t gyro_rate[] = {0x19, 0b00000000} ;\n    i2c_write_blocking(I2C_CHAN, ADDRESS, gyro_rate, 2, false);\n\n    // turn on the IMU's own low pass filter (~44 Hz, ~5 ms delay). without it\n    // the motor vibration messed up our angle readings\n    uint8_t dlpf[] = {0x1a, 0b00000011} ;\n    i2c_write_blocking(I2C_CHAN, ADDRESS, dlpf, 2, false);\n    // ################### END AI-GENERATED CODE ###################".split("\n")
        code_block(_mpu, [False] * len(_mpu), oflags=orange_flags(_mpu))
        i = j; continue
    m = re.match(r"^(#{1,3}) \*\*([^*].*?)\s*\*\*\s*$", s)
    if m and not s.startswith("# ***"):
        name = unesc(m.group(2)).strip()
        if name.startswith("ECE 4760 Lab 3 Report"):
            h = doc.add_heading(level=0); add_runs(h, unesc(m.group(2)).strip(), True)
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
        picture(ORIG_IMAGES[img_i]); img_i += 1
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
