"""Build the Lab 3 report as .docx from the final text, highlighting in blue every
run of words that was already in the earlier draft PDF (black = new).

usage: python3 lab3_build_docx.py report.md original.txt out.docx
report.md: the final report in markdown; image lines are ![caption-less](path).
original.txt: pdftotext output of the earlier draft.
"""
import re, sys, os, unicodedata
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

src, orig_path, out = sys.argv[1:4]
base = os.path.dirname(os.path.abspath(src))
N = 5          # a word counts as "already written" if it sits in a 5-word run found in the draft
BLUE = "CFE2FF"


def norm(w):
    w = unicodedata.normalize("NFKC", w).lower()
    w = w.replace("−", "-").replace("–", "-").replace("—", "-")
    w = w.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return w.strip(".,;:!?()[]{}\"'*`")


orig_text = open(orig_path, encoding="utf-8").read()
otoks = [t for t in (norm(w) for w in orig_text.split()) if t]
grams = {tuple(otoks[i:i + N]) for i in range(len(otoks) - N + 1)}
orig_lines = {re.sub(r"\s+", " ", l.strip()) for l in orig_text.splitlines() if l.strip()}


def flags_for(words):
    """words: list of normalized tokens (may contain '' for punctuation-only)."""
    idx = [i for i, w in enumerate(words) if w]
    seq = [words[i] for i in idx]
    hit = [False] * len(seq)
    for i in range(len(seq) - N + 1):
        if tuple(seq[i:i + N]) in grams:
            for j in range(i, i + N):
                hit[j] = True
    f = [False] * len(words)
    for k, i in enumerate(idx):
        f[i] = hit[k]
    # punctuation-only tokens and spaces between two blue words stay blue
    for i, w in enumerate(words):
        if not w and 0 < i < len(words) - 1:
            f[i] = f[i - 1] and f[i + 1]
    return f


def shade_run(run, fill):
    rPr = run._r.get_or_add_rPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    rPr.append(shd)


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|\*[^*]+\*)")


def segments(text):
    """markdown inline -> [(text, style)] with style in {'', 'b', 'i', 'code'}"""
    out = []
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            out.append((part[2:-2], "b"))
        elif part.startswith("`"):
            out.append((part[1:-1], "code"))
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            out.append((m.group(1), ""))
        elif part.startswith("*"):
            out.append((part[1:-1], "i"))
        else:
            out.append((part, ""))
    return out


def write_inline(par, text, size=None, force_style=None):
    toks = []  # (token, style) keeping whitespace tokens
    for s, st in segments(text):
        for t in re.split(r"(\s+)", s):
            if t:
                toks.append((t, force_style or st))
    words = [norm(t) if not t.isspace() else "" for t, _ in toks]
    fl = flags_for(words)
    # merge
    cur = None
    for (t, st), f in zip(toks, fl):
        key = (st, f)
        if cur and cur[0] == key:
            cur[1].append(t)
        else:
            if cur:
                emit(par, cur, size)
            cur = [key, [t]]
    if cur:
        emit(par, cur, size)


def emit(par, cur, size):
    (st, f), parts = cur
    r = par.add_run("".join(parts))
    if st == "b": r.bold = True
    if st == "i": r.italic = True
    if st == "code": r.font.name = "Courier New"
    if size: r.font.size = Pt(size)
    if f: shade_run(r, BLUE)


doc = Document()
stl = doc.styles["Normal"]; stl.font.name = "Arial"; stl.font.size = Pt(11)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9)

lines = open(src, encoding="utf-8").read().split("\n")
i = 0
while i < len(lines):
    l = lines[i]
    if not l.strip():
        i += 1; continue
    m = re.match(r"^(#{1,4}) (.*)", l)
    if m:
        h = doc.add_heading(level=len(m.group(1)) - 1 if len(m.group(1)) > 1 else 0)
        write_inline(h, m.group(2)); i += 1; continue
    if l.startswith("```"):
        lang = l[3:].strip(); i += 1; code = []
        while not lines[i].startswith("```"):
            code.append(lines[i]); i += 1
        i += 1
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(4)
        for k, cl in enumerate(code):
            r = p.add_run(cl + ("\n" if k < len(code) - 1 else ""))
            r.font.name = "Courier New"; r.font.size = Pt(7.5 if lang == "c" else 10)
            key = re.sub(r"\s+", " ", cl.strip())
            if key and key in orig_lines:
                shade_run(r, BLUE)
        continue
    m = re.match(r"^!\[(.*?)\]\((.*?)\)(?:\{(\d+(?:\.\d+)?)\})?", l)
    if m:
        w = float(m.group(3)) if m.group(3) else 6.0
        doc.add_picture(os.path.join(base, m.group(2)), width=Inches(w))
        doc.paragraphs[-1].alignment = 1
        i += 1; continue
    if l.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r"-+", c.replace(" ", "")) for c in cells):
                rows.append(cells)
            i += 1
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
        for r, row in enumerate(rows):
            for c, txt in enumerate(row):
                cell = t.cell(r, c); p = cell.paragraphs[0]
                write_inline(p, txt, size=9, force_style="b" if r == 0 else None)
        doc.add_paragraph()
        continue
    m = re.match(r"^(\s*)(- |\d+\. )(.*)", l)
    if m:
        style = "List Bullet" if m.group(2) == "- " else "List Number"
        p = doc.add_paragraph(style=style); write_inline(p, m.group(3)); i += 1; continue
    p = doc.add_paragraph()
    cap = re.match(r"^(Figure|Table|Photo) \d+", l)
    write_inline(p, l, size=9.5 if cap else None, force_style="i" if cap else None)
    i += 1

doc.save(out)
print("saved", out)
