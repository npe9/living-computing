#!/usr/bin/env python3
"""Line-by-line check of a word-processor (fixed-pitch) page against the scan.

    python3 pim/tools/retypeset/wpcheck.py DOC

rtcheck.py pairs Vision OCR lines; on letter-spaced fixed-pitch text Vision
splits words apart and a pasted-up, rotated page defeats its fit, so for
these pages this check measures ink directly.  For every column listed in
DOC/doc.json "wp_columns":

    {"page": 1, "box": [x0, y0, x1, y1], "text": "src/left.txt",
     "deskew": -0.72, "pitch": 35.6, "th": 128}

(optional for a Japanese word-processor page: "cells": true, "win": [-26, 4],
"min_corr": 0.6 -- see below)

(box in 300-dpi scan pixels of the deskewed scan; the same box is read on
the output, which is square; pitch: the line pitch to search near, in
px; th: the ink threshold, higher for a faint copy), it

  1. fits a baseline grid (pitch and phase) to the column on both images;
  2. per line, splits the ink into words (gaps wider than 17 px) and
     compares the word count with the transcription (one line per text
     line, '|' italic toggles ignored);
  3. per word, the start and end of its ink, scan vs output (dx, after
     removing the median offset of the column);
  4. per line, the best horizontal shift and the correlation of the two
     ink profiles (catches lines the word split cannot pair), and the
     baseline difference after removing the column's median.

A column with "cells": true is a Japanese word-processor grid (TM-0857):
no word spaces, so each line is one "word", its first and last ink, and
step 3 compares the line's two ends (a character dropped or added moves
the end by a cell, 38 px on TM-0857; a substituted character of the same
width is NOT caught).  "win" is the ink window about the baseline found
(default -22..+2, for Latin x-height), "min_corr" the correlation floor
(default 0.8; Mincho against the print's dot-matrix kanji gives 0.66-0.80
on clean lines, so it is lowered there).

It prints one line per column and every line or word out of tolerance:
dx > TOL px (default 6 px = 2 pixels of a 96-dpi scan), shift > TOL, or
correlation < 0.8.  Exit status 1 if any line fails.  No numpy: images are
PGM from pdftoppm / ImageMagick.
"""
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ocr"))
import ocr_lib  # noqa: E402


def pgm(path):
    o = subprocess.run(["magick", path, "-colorspace", "gray", "-depth", "8", "pgm:-"],
                       capture_output=True, check=True).stdout
    parts = o.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]


def render(pdf, page, out, deskew=0.0):
    subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-f", str(page), "-l", str(page),
                    "-singlefile", pdf, out[:-4]], check=True)
    if deskew:
        subprocess.run(["magick", out, "-background", "white", "-rotate", str(deskew),
                        "-gravity", "center", "-extent", "2480x3509", out], check=True)
    return pgm(out)


def rows(img, x0, x1, y0, y1, th=128):
    w, h, d = img
    return [sum(1 for c in d[y * w + x0:y * w + x1] if c < th) for y in range(y0, y1)]


def cols(img, x0, x1, y0, y1, th=128):
    w, h, d = img
    c = [0] * (x1 - x0)
    for y in range(y0, y1):
        for i, v in enumerate(d[y * w + x0:y * w + x1]):
            if v < th:
                c[i] += 1
    return c


def runs(prof, minv=1):
    out, s = [], None
    for i, v in enumerate(prof + [0]):
        if v >= minv and s is None:
            s = i
        if v < minv and s is not None:
            out.append((s, i - 1))
            s = None
    return out


def gridfit(img, x0, x1, y0, y1, p0=35.6, th=128):
    p = rows(img, x0, x1, y0, y1, th)
    d = [p[i] - max(p[i + 1:i + 4]) if i + 4 < len(p) else 0 for i in range(len(p))]
    best = None
    pitch = p0 - 0.15
    while pitch < p0 + 0.15:
        for b in range(int(pitch) + 1):
            s, i = 0, 0
            while b + i * pitch < len(d) - 2:
                y = int(round(b + i * pitch))
                s += max(d[max(0, y - 1):y + 2])
                i += 1
            s /= max(1, i)
            if best is None or s > best[0]:
                best = (s, pitch, b)
        pitch += 0.01
    _, pitch, b = best
    grid, i = [], 0
    while b + i * pitch < len(p) - 2:
        y = int(round(b + i * pitch))
        grid.append((y + y0, sum(p[max(0, y - 20):y + 1])))
        i += 1
    while grid and grid[0][1] < 200:
        grid = grid[1:]
    return pitch, grid


def analyse(img, box, lines, p0=35.6, th=128, cells=False, win=(-22, 2)):
    x0, y0, x1, y1 = box
    pitch, grid = gridfit(img, x0, x1, y0, y1, p0, th)
    res = []
    for i, t in enumerate(lines):
        if i >= len(grid):
            res.append(dict(i=i, missing=True))
            continue
        y = grid[i][0]
        vis = t.replace("|", "")
        if not vis.strip():
            res.append(dict(i=i, y=y, blank=True))
            continue
        c = cols(img, x0, x1, y + win[0], y + win[1], th)
        gl = [(a + x0, b + x0) for a, b in runs(c)]
        ws = []
        for g in gl:
            if ws and g[0] - ws[-1][-1][1] > 17:
                ws.append([g])
            elif ws:
                ws[-1].append(g)
            else:
                ws.append([g])
        tw = re.findall(r"\S+", vis)
        if cells:               # one line, one "word": its two ends
            ws = [gl] if gl else []
            tw = [vis.strip()]
        res.append(dict(i=i, y=y, t=vis, prof=[1 if v else 0 for v in c], tw=tw,
                        words=[(w[0][0], w[-1][1]) for w in ws], ntw=len(tw)))
    return pitch, res


def corr(a, b, s):
    n = len(a)
    return sum(a[i] * b[i + s] for i in range(max(0, -s), min(n, n - s)))


def check_column(scan_img, out_img, col, d, tol):
    lines = open(os.path.join(d, col["text"]), encoding="utf-8").read().rstrip("\n").split("\n")
    p0, th = col.get("pitch", 35.6), col.get("th", 128)
    cells, win = col.get("cells", False), tuple(col.get("win", (-22, 2)))
    min_corr = col.get("min_corr", 0.8)
    ps, A = analyse(scan_img, col["box"], lines, p0, th, cells, win)
    po, B = analyse(out_img, col["box"], lines, p0, th, cells, win)
    dxs, fails = [], []
    for ra, rb in zip(A, B):
        if ra.get("blank") or ra.get("missing") or rb.get("missing") or rb.get("blank"):
            if ra.get("missing") or rb.get("missing"):
                fails.append("line %d: missing on %s" % (ra["i"] + 1, "scan" if ra.get("missing") else "output"))
            continue
        if len(ra["words"]) == ra["ntw"] == len(rb["words"]):
            for wa, wb in zip(ra["words"], rb["words"]):
                dxs.append((wb[0] - wa[0], wb[1] - wa[1], ra["i"]))
    m0 = statistics.median([x[0] for x in dxs]) if dxs else 0
    m1 = statistics.median([x[1] for x in dxs]) if dxs else 0
    dys = [rb["y"] - ra["y"] for ra, rb in zip(A, B)
           if not (ra.get("blank") or ra.get("missing") or rb.get("missing") or rb.get("blank"))]
    mdy = statistics.median(dys) if dys else 0
    nbad_words = 0
    for ra, rb in zip(A, B):
        if ra.get("blank") or ra.get("missing") or rb.get("missing") or rb.get("blank"):
            continue
        pa, pb = ra["prof"], rb["prof"]
        best = max(range(-25, 26), key=lambda s: corr(pa, pb, s))
        c = corr(pa, pb, best) / max(1, (sum(pa) * sum(pb)) ** .5)
        dy = rb["y"] - ra["y"]
        bad = []
        if abs(dy - mdy) > tol:
            bad.append("dy %+d px" % (dy - mdy))
        if abs(best) > tol:
            bad.append("shift %+d px" % best)
        if c < min_corr:
            bad.append("corr %.2f" % c)
        if len(ra["words"]) == ra["ntw"] == len(rb["words"]):
            for k, (wa, wb) in enumerate(zip(ra["words"], rb["words"])):
                e0, e1 = wb[0] - wa[0] - m0, wb[1] - wa[1] - m1
                if ra["tw"][k][-1] in ".,;:" and 0 < e1 <= 24 and not cells:
                    e1 = 0      # a final stop or comma is often lost on the scan
                if max(abs(e0), abs(e1)) > tol:
                    bad.append("word %d dx %+.0f/%+.0f" % (k + 1, e0, e1))
                    nbad_words += 1
        if bad:
            fails.append("line %d (%s): %s" % (ra["i"] + 1, ra["t"][:32], ", ".join(bad)))
    head = ("page %d box %s: %d lines, pitch scan %.2f out %.2f px, %d words paired, "
            "median dx %+.1f/%+.1f px, %d words > %d px, %d lines flagged" % (
                col["page"], col["box"], sum(1 for r in A if not r.get("blank")), ps, po,
                len(dxs), m0, m1, nbad_words, tol, len(fails)))
    return head, fails


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    doc = sys.argv[1]
    tol = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    root = os.environ.get("PIM_RT_OUT") or os.path.normpath(
        os.path.join(HERE, "..", "..", "docs", "nonlocal", "retypeset"))
    d = os.path.join(root, doc)
    cfg = json.load(open(os.path.join(d, "doc.json")))
    scan = os.path.join(ocr_lib.nonlocal_dir(), cfg["scan"])
    out = os.path.join(d, cfg["output"])
    pmap = dict(p.split("=") for p in cfg.get("page_map", "").split(",") if p)
    nfail = 0
    with tempfile.TemporaryDirectory() as tmp:
        cache = {}
        for col in cfg["wp_columns"]:
            key = (col["page"], col.get("deskew", 0.0))
            if key not in cache:
                cache[key] = (render(scan, col["page"], os.path.join(tmp, "s%d.png" % col["page"]),
                                     col.get("deskew", 0.0)),
                              render(out, int(pmap.get(str(col["page"]), col["page"])),
                                     os.path.join(tmp, "o%d.png" % col["page"])))
            head, fails = check_column(cache[key][0], cache[key][1], col, d, tol)
            print(head)
            for f in fails:
                print("   " + f)
            nfail += len(fails)
    sys.exit(1 if nfail else 0)


if __name__ == "__main__":
    main()
