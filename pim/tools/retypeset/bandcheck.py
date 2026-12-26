#!/usr/bin/env python3
"""Line-by-line ink check of a retypeset page against the scan.

    python3 pim/tools/retypeset/bandcheck.py DOC [--tol 10] [--min-corr 0.5]

For every text column listed in DOC/doc.json "text_columns"

    {"page": 1, "box": [x0, y0, x1, y1]}      (300-dpi scan pixels)

the ink of the scan page and of the output page is cut the same way into
line bands (rows darker than 160 in the box; runs split at gaps over 4 px;
bands under 6 px dropped).  The column must give the same number of bands
on both (a line lost, added or split fails here: bands are paired by
centre within 20 px and each unpaired one is reported).  Per line it compares,
after removing the column's median offset:

  * the left and right ends of the ink (dl, dr; px);
  * the band centre (dy);
  * the column ink profile, box-filtered over 17 px: best shift within
    +-8 px and its correlation.

A line fails past --tol px on dl, dr, dy or the shift, or below
--min-corr.  Lines listed in DOC/band_allow.tsv (page, column index from
0, line from 1, reason; tab-separated) are standing exceptions: printed
ALLOWED, not counted.  Exit status 1 if any other line fails.

What it cannot see: a character dropped from a justified line keeps both
line ends and, at 96 ppi, the profile too (tried on TR-0733); textcheck.py
diffs the text.  From TR-0733's src/gen/bandcheck.py, made generic.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TH = 160


def load(png):
    o = subprocess.run(["magick", png, "-colorspace", "gray", "-depth", "8", "pgm:-"],
                       capture_output=True, check=True).stdout
    parts = o.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]


def rows(img, x0, x1, y0, y1):
    w, h, d = img
    return [sum(1 for c in d[y * w + x0:y * w + x1] if c < TH) for y in range(y0, y1)]


def cols(img, x0, x1, y0, y1):
    w, h, d = img
    c = [0] * (x1 - x0)
    for y in range(y0, y1):
        for i, v in enumerate(d[y * w + x0:y * w + x1]):
            if v < TH:
                c[i] += 1
    return c


def runs(prof, minv=1, gap=0):
    out, s = [], None
    for i, v in enumerate(prof + [0]):
        if v >= minv and s is None:
            s = i
        if v < minv and s is not None:
            out.append((s, i - 1))
            s = None
    if gap:
        m = []
        for a, b in out:
            if m and a - m[-1][1] <= gap:
                m[-1] = (m[-1][0], b)
            else:
                m.append((a, b))
        out = m
    return out


def bands(img, x0, y0, x1, y1):
    # a row is ink with 3 dark pixels; the 96-ppi scan's blur joins close
    # lines with a few grey pixels, which the split below undoes
    out = []
    rr = rows(img, x0, x1, y0, y1)
    spans = [(a, c) for a, c in runs(rr, 3, gap=4) if c - a >= 6]
    # tight leading on the blurred scan joins two lines into one band: a
    # band over 1.6 times the median height is split at its lightest row
    if spans:
        med = sorted(c - a for a, c in spans)[len(spans) // 2]
        work, spans = spans, []
        while work:
            a, c = work.pop(0)
            if c - a > 1.6 * med and c - a > 20:
                lo, hi = a + int(0.3 * (c - a)), c - int(0.3 * (c - a))
                k = min(range(lo, hi + 1), key=lambda y: rr[y])
                work[:0] = [(a, k - 1), (k + 1, c)]
            else:
                spans.append((a, c))
    for a, c in spans:
        a += y0
        c += y0
        nz = [i for i, v in enumerate(cols(img, x0, x1, a, c + 1)) if v]
        out.append((a, c, x0 + nz[0], x0 + nz[-1]))
    return out


def smooth(p, w=17):
    h = w // 2
    return [sum(p[max(0, i - h):i + h + 1]) / len(p[max(0, i - h):i + h + 1]) for i in range(len(p))]


def corr(a, b, s):
    n = len(a)
    xs = [a[i] for i in range(max(0, -s), min(n, n - s))]
    ys = [b[i + s] for i in range(max(0, -s), min(n, n - s))]
    if len(xs) < 2:
        return 0.0
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = sum((x - mx) ** 2 for x in xs) ** .5
    sy = sum((y - my) ** 2 for y in ys) ** .5
    return sxy / (sx * sy) if sx and sy else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("doc")
    ap.add_argument("--tol", type=float, default=10.0)
    ap.add_argument("--min-corr", type=float, default=0.5)
    ap.add_argument("--out", help="output PDF (default the document's)")
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    import rt  # noqa: E402
    d, cfg = rt.load(a.doc)
    scan = rt.scan_path(cfg)
    out = a.out or os.path.join(d, cfg["output"])
    pmap = dict((int(k), int(v)) for k, v in (x.split("=") for x in cfg.get("page_map", "").split(",") if x))
    allow = set()
    yallow = []  # unpaired lines: (page, col, top y within 10 px)
    af = os.path.join(d, "band_allow.tsv")
    if os.path.exists(af):
        for ln in open(af, encoding="utf-8"):
            f = ln.rstrip("\n").split("\t")
            if f[0] and not f[0].startswith("#") and f[0] != "page":
                if f[2].startswith("y="):
                    yallow.append((int(f[0]), int(f[1]), int(f[2][2:])))
                else:
                    allow.add((int(f[0]), int(f[1]), int(f[2])))
    bad = total = nallow = 0
    imgs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for ci, col in enumerate(cfg["text_columns"]):
            p = col["page"]
            if p not in imgs:
                pair = []
                for pdf, pg, tag in ((scan, p, "s"), (out, pmap.get(p, p), "o")):
                    png = os.path.join(tmp, "%s-%d" % (tag, p))
                    subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile",
                                    "-f", str(pg), "-l", str(pg), pdf, png], check=True)
                    pair.append(load(png + ".png"))
                imgs[p] = pair
            S, O = imgs[p]
            x0, y0, x1, y1 = col["box"]
            sb, ob = bands(S, x0, y0, x1, y1), bands(O, x0, y0, x1, y1)
            if not sb and not ob:
                continue
            if len(sb) != len(ob):
                # pair by centre (within 20 px); report the lines with no partner
                pairs, j, miss, extra = [], 0, [], []
                for s in sb:
                    while j < len(ob) and (ob[j][0] + ob[j][1]) / 2 < (s[0] + s[1]) / 2 - 20:
                        extra.append(ob[j]); j += 1
                    if j < len(ob) and abs((ob[j][0] + ob[j][1]) / 2 - (s[0] + s[1]) / 2) <= 20:
                        pairs.append((s, ob[j])); j += 1
                    else:
                        miss.append(s)
                extra += ob[j:]
                for t, where in [(t, "scan") for t in miss] + [(t, "output") for t in extra]:
                    ok = any(q == p and c == ci and abs(y - t[0]) <= 10 for q, c, y in yallow)
                    print("p%d col %d (y %d-%d, x %d-%d): %s line in the %s only" % ((p, ci) + t + ("ALLOWED" if ok else "FAIL", where)))
                    if ok:
                        nallow += 1
                    else:
                        bad += 1
                sb, ob = [a for a, b in pairs], [b for a, b in pairs]
                if not sb:
                    continue
            mdl = statistics.median(o[2] - s[2] for s, o in zip(sb, ob))
            mdr = statistics.median(o[3] - s[3] for s, o in zip(sb, ob))
            mdy = statistics.median((o[0] + o[1] - s[0] - s[1]) / 2 for s, o in zip(sb, ob))
            nf = 0
            for i, (s, o) in enumerate(zip(sb, ob)):
                total += 1
                dl, dr = o[2] - s[2] - mdl, o[3] - s[3] - mdr
                dy = (o[0] + o[1] - s[0] - s[1]) / 2 - mdy
                lo, hi = min(s[2], o[2]) - 10, max(s[3], o[3]) + 10
                ps = smooth(cols(S, lo, hi, s[0], s[1] + 1))
                po = smooth(cols(O, lo, hi, o[0], o[1] + 1))
                # search around zero and around the column's median offset: a column whose output sits
                # more than 8 px off (a page fit TM-0862 p. 8 needs) would otherwise fail
                # every line on correlation alone
                k0 = round(mdl)
                sh, c = max(((k, corr(ps, po, k)) for k in range(min(-8, k0 - 8), max(9, k0 + 9))), key=lambda t: t[1])
                sh -= round(mdl)
                why = []
                if abs(dl) > a.tol: why.append("left %+.0f" % dl)
                if abs(dr) > a.tol: why.append("right %+.0f" % dr)
                if abs(dy) > a.tol: why.append("y %+.0f" % dy)
                if abs(sh) > a.tol + 2: why.append("shift %+d" % sh)
                if c < a.min_corr: why.append("corr %.2f" % c)
                if not why:
                    continue
                tag = "ALLOWED" if (p, ci, i + 1) in allow else "FAIL"
                if tag == "FAIL":
                    nf += 1
                else:
                    nallow += 1
                print("p%d col %d line %d (y %d): %s %s" % (p, ci, i + 1, s[0], tag, ", ".join(why)))
            bad += nf
            print("p%d col %d: %d lines, median offset dl %+.1f dr %+.1f dy %+.1f px, %d failing" % (
                p, ci, len(sb), mdl, mdr, mdy, nf))
    print("bandcheck: %d lines, %d failing, %d allowed (standing)" % (total, bad, nallow))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
