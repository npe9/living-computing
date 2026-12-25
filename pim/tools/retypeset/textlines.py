#!/usr/bin/env python3
"""Line-placed text for originals that were not set by TeX.

    textlines.py measure SCAN.pdf WORK FIRST LAST
        deskew each page, OCR it (tesseract) and write WORK/lines-NN.txt
        (x0, x1, baseline in bp from the page's top left, draft text) and
        WORK/angles.txt
    textlines.py emit DOCDIR WORK
        read DOCDIR/text.txt (one printed line per line, '=N' starts PDF page
        N) and write DOCDIR/pNN.tex: each line at its measured baseline and
        left edge, in URW Times, stretched or shrunk at the word spaces to its measured width

text.txt markers: @r running head (its text is given once and reused), '=N ragged'
for a list page with no justified lines, @t bold title, @b bold head, @h section
heading (_x_ is small capitals), @k bold small-capital heading, @i italic,
@c centred roman heading.  An extra space in a line is printed as typed.
Figures and tables are not handled here.
"""
import csv
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

PT = 72.0 / 300


def measure(scan, work, first, last):
    os.makedirs(work, exist_ok=True)
    angles = []
    for p in range(first, last + 1):
        raw = "%s/r-%02d" % (work, p)
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile",
                        "-f", str(p), "-l", str(p), scan, raw], check=True)
        im = Image.open(raw + ".png").convert("L")
        ink = Image.fromarray(((np.array(im) < 150) * 255).astype(np.uint8))

        def score(a):
            r = np.array(ink.rotate(a, resample=Image.BILINEAR, center=(0, 0)))
            return (np.diff(r.sum(1).astype(float)) ** 2).sum()

        a = max(np.arange(-1.2, 1.21, 0.1), key=score)
        a = round(float(max(np.arange(a - 0.1, a + 0.101, 0.02), key=score)), 2)
        angles.append((p, a))
        dk = im.rotate(a, resample=Image.BICUBIC, center=(0, 0), fillcolor=255)
        png = "%s/d-%02d.png" % (work, p)
        dk.save(png)
        subprocess.run(["tesseract", png, "%s/ocr-%02d" % (work, p), "--psm", "4",
                        "tsv"], capture_output=True, check=True)
        _lines(dk, "%s/ocr-%02d.tsv" % (work, p), "%s/lines-%02d.txt" % (work, p))
    with open(work + "/angles.txt", "w") as f:
        f.write("".join("%d %s\n" % x for x in angles))


def _lines(img, tsv, out):
    im = np.array(img) < 150
    words = {}
    for r in csv.DictReader(open(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "5" and r["text"].strip():
            k = (r["block_num"], r["par_num"], r["line_num"])
            words.setdefault(k, []).append(
                (int(r["left"]), int(r["top"]), int(r["width"]), int(r["height"]), r["text"]))
    res = []
    for ws in words.values():
        x0 = min(w[0] for w in ws)
        x1 = max(w[0] + w[2] for w in ws)
        y0 = int(np.median([w[1] for w in ws]))
        h = sorted(w[3] for w in ws)[len(ws) // 2]
        if x1 - x0 < 20 or h < 10 or h > 90:
            continue
        top = max(0, y0 - 5)
        a = im[top:y0 + h + 12, x0:x1]
        prof = a.sum(1).astype(float)
        d = prof[:-1] - prof[1:]
        half = len(d) // 3
        base = half + int(np.argmax(d[half:])) + 1 + top
        cols = np.where(a.any(0))[0]
        if len(cols):
            x0, x1 = x0 + cols[0], x0 + cols[-1] + 1
        res.append((base, x0, x1, " ".join(w[4] for w in ws)))
    with open(out, "w") as f:
        for base, x0, x1, t in sorted(res):
            f.write("%.1f\t%.1f\t%.1f\t%s\n" % (x0 * PT, x1 * PT, base * PT, t))


def _metrics(font):
    """Widths and kerns of an 8r font from its TFM (design units = 1)."""
    path = subprocess.run(["kpsewhich", font + ".tfm"], capture_output=True,
                          text=True, check=True).stdout.strip()
    pl = subprocess.run(["tftopl", path], capture_output=True, text=True).stdout

    def code(t, v):
        return ord(v) if t == "C" else int(v, 8 if t == "O" else 10)

    wd, kern, cur = {}, {}, None
    for m in re.finditer(r"\(CHARACTER (\w) (\S+?)\s|\(CHARWD R ([\d.]+)\)|"
                         r"\(LABEL (\w) (\S+?)\)|\(KRN (\w) (\S+?) R (-?[\d.]+)\)|\(STOP\)", pl):
        if m.group(1):
            cur = code(m.group(1), m.group(2))
        elif m.group(3):
            wd[cur] = float(m.group(3))
    labels = []
    for m in re.finditer(r"\(LABEL (\w) (\S+?)\)|\(KRN (\w) (\S+?) R (-?[\d.]+)\)|\(STOP\)", pl):
        if m.group(1):
            labels.append(code(m.group(1), m.group(2)))
        elif m.group(3):
            for c in labels:
                kern[c, code(m.group(3), m.group(4))] = float(m.group(5))
        else:
            labels = []
    return wd, kern


SPECIAL = {"µ": 181}
FONT = {"": "ptmr8r", "@r": "ptmr8r", "@t": "ptmb8r", "@b": "ptmb8r",
        "@h": "ptmr8r", "@k": "ptmb8r", "@i": "ptmri8r", "@c": "ptmr8r"}
SMALL = 0.78


def _runs(tag, text):
    """[(string, relative size)]"""
    if tag not in ("@h", "@k"):
        return [(text, 1.0)]
    return [(s, SMALL if i % 2 else 1.0) for i, s in enumerate(text.split("_")) if s]


def _natural(m, runs, spaces=True):
    wd, kern = m
    total = 0.0
    for s, k in runs:
        prev = None
        for ch in s:
            c = SPECIAL.get(ch, ord(ch))
            if ch == " ":
                total += 0.25 * k if spaces else 0
                prev = None
                continue
            total += k * (wd.get(c, 0.5) + kern.get((prev, c), 0))
            prev = c
    return total


def _tex(s):
    out = []
    for i, w in enumerate(s.split(" ")):
        if i:
            out.append("\\s ")
        for a, b in (("\\", "\\char92 "), ("{", "\\{"), ("}", "\\}"), ("&", "\\&"),
                     ("%", "\\%"), ("#", "\\#"), ("$", "\\$"), ("_", "\\_"),
                     ("^", "\\char94 "), ("~", "\\char126 "), ("µ", "\\char181 "),
                     ("fi", "f{}i"), ("fl", "f{}l")):
            w = w.replace(a, b)
        out.append(w)
    return "".join(out)


def emit(doc, work):
    pages, p, ragged = {}, None, set()
    for ln in open(doc + "/text.txt").read().split("\n"):
        if not ln or ln.startswith("#"):
            continue
        if ln[0] == "=":
            p = int(ln[1:].split()[0])
            if ln.endswith(" ragged"):   # a list page: no line sets the margin
                ragged.add(p)
            pages[p] = []
            continue
        tag = ""
        if re.match(r"@[rtbhkic]( |$)", ln):
            tag, ln = ln[:2], ln[3:]
        pages[p].append((tag, ln))
    angles = dict((int(a), float(b)) for a, b in
                  (ln.split() for ln in open(work + "/angles.txt")))
    head = next((t for v in pages.values() for g, t in v if g == "@r" and t), "")
    met = {f: _metrics(f) for f in set(FONT.values())}
    rows, fits = [], {}
    for p, lst in sorted(pages.items()):
        meas = [ln.split("\t") for ln in open("%s/lines-%02d.txt" % (work, p)).read().splitlines()]
        folio = [m for m in meas if float(m[2]) > 760]
        meas = [m for m in meas if float(m[2]) <= 760]
        if len(meas) != len(lst):
            sys.exit("page %d: %d lines transcribed, %d measured" % (p, len(lst), len(meas)))
        right = max(float(m[1]) for m in meas)
        for (tag, text), m in zip(lst, meas):
            text = head if tag == "@r" else text
            x0, x1, y = float(m[0]), float(m[1]), float(m[2])
            runs = _runs(tag, text)
            nat = _natural(met[FONT[tag]], runs)
            if not (tag == "" and x1 > right - 4.5 and p not in ragged):
                fits.setdefault(tag, []).append((x1 - x0) / nat)
            rows.append((p, tag, runs, x0, x1, y))
    size = {t: float(np.median(v)) for t, v in fits.items()}
    print("sizes (bp):", {t or "body": round(s, 2) for t, s in size.items()})
    for p in sorted(pages):
        out = ["% generated by textlines.py from text.txt; one \\L per printed line"]
        a = -angles[p]
        out.append("\\rtpage{\\special{pdf: btrans rotate %.2f}%%" % a)
        out.append("\\begin{picture}(0,0)")
        for q, tag, runs, x0, x1, y in rows:
            if q != p:
                continue
            s = size[tag]
            body = "".join("\\rtfont{%s}{%.2f}%s" % (FONT[tag], s * k, _tex(t)) for t, k in runs)
            # word space 0.25em; each line's excess is shared by its spaces
            out.append("\\L{%.1f}{%.1f}{%.1f}{%s}" % (x0, y, x1 - x0, body))
        out.append(_folio(work, p))
        out.append("\\end{picture}\\special{pdf: etrans}}")
        with open("%s/p%02d.tex" % (doc, p), "w") as f:
            f.write("\n".join(out) + "\n")


def _folio(work, p):
    """The page number '-- n --', placed on its ink box."""
    im = np.array(Image.open("%s/d-%02d.png" % (work, p))) < 150
    y0, y1, x0, x1 = 3150, 3300, 850, 1550
    g = np.array(Image.open("%s/d-%02d.png" % (work, p)))
    rows = np.where((g[y0:y1, x0:x1] < 150).sum(1) > 2)[0]   # the digits
    top, base = y0 + rows[0], y0 + rows[-1] + 1
    cols = np.where((g[top:base, x0:x1] < 215).sum(0) > 0)[0]  # faint dashes too
    return "\\folio{%.1f}{%.1f}{%.1f}{%d}" % (
        (x0 + cols[0]) * PT, base * PT, (cols[-1] + 1 - cols[0]) * PT, p - 1)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "measure":
        measure(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif len(sys.argv) == 4 and sys.argv[1] == "emit":
        emit(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
