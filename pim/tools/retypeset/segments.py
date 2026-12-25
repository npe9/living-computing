#!/usr/bin/env python3
"""Measure the straight rules of a scanned figure, for redrawing it.

    python3 pim/tools/retypeset/segments.py SCAN.pdf PAGE X0 Y0 X1 Y1 \
        [--dpi 300] [--min 8] [--origin X Y]

X0 Y0 X1 Y1: the crop in PDF points, y from the top of the page.  Prints
every horizontal and vertical ink run at least --min points long, merged
across neighbouring rows (a rule's thickness), as

    H  x0 x1  y   thick      (points; y from the top, or from --origin)
    V  x  y0 y1  thick

With --origin X Y the coordinates are given relative to that point with y
pointing UP, which is the picture environment's frame: a redraw can use
the numbers directly in \\put and \\line (divide by the document's
magnification first, see README.md "Figures").  Diagonals, circles and
text are not measured: read them on the image.  No numpy: the crop is a
PGM from pdftoppm, parsed here.
"""
import argparse
import os
import subprocess
import tempfile


def read_pgm(path):
    with open(path, "rb") as f:
        data = f.read()
    # P5 header: magic, width, height, maxval, separated by whitespace
    parts = []
    i = 0
    while len(parts) < 4:
        while data[i:i + 1].isspace():
            i += 1
        if data[i:i + 1] == b"#":
            while data[i:i + 1] != b"\n":
                i += 1
            continue
        j = i
        while not data[j:j + 1].isspace():
            j += 1
        parts.append(data[i:j])
        i = j
    i += 1
    w, h = int(parts[1]), int(parts[2])
    return w, h, data[i:i + w * h]


def runs(w, h, px, thr, horizontal, minpx):
    """[(fixed, start, end)] dark runs along rows (horizontal) or columns."""
    out = []
    n_outer, n_inner = (h, w) if horizontal else (w, h)
    for a in range(n_outer):
        start = None
        for b in range(n_inner + 1):
            dark = False
            if b < n_inner:
                v = px[a * w + b] if horizontal else px[b * w + a]
                dark = v < thr
            if dark and start is None:
                start = b
            elif not dark and start is not None:
                if b - start >= minpx:
                    out.append((a, start, b - 1))
                start = None
    return out


def merge(rs, gap=1, slack=3):
    """Merge runs on adjacent rows/cols with overlapping extent into rules."""
    rules = []
    for a, s, e in sorted(rs):
        for r in rules:
            if a - r["a1"] <= gap and abs(s - r["s"]) <= slack and abs(e - r["e"]) <= slack:
                r["a1"] = a
                r["s"] = min(r["s"], s)
                r["e"] = max(r["e"], e)
                break
        else:
            rules.append(dict(a0=a, a1=a, s=s, e=e))
    return rules


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("page", type=int)
    ap.add_argument("box", type=float, nargs=4)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--min", type=float, default=8.0, help="shortest rule, points")
    ap.add_argument("--thr", type=int, default=128)
    ap.add_argument("--origin", type=float, nargs=2)
    a = ap.parse_args()
    k = a.dpi / 72.0
    x0, y0, x1, y1 = a.box
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "c")
        subprocess.run(["pdftoppm", "-f", str(a.page), "-l", str(a.page), "-r", str(a.dpi),
                        "-gray", "-x", str(int(x0 * k)), "-y", str(int(y0 * k)),
                        "-W", str(int((x1 - x0) * k)), "-H", str(int((y1 - y0) * k)),
                        a.pdf, base], check=True)
        png = [f for f in os.listdir(td) if f.endswith(".pgm")][0]
        w, h, px = read_pgm(os.path.join(td, png))
    minpx = int(a.min * k)
    ox, oy = (a.origin if a.origin else (None, None))

    def X(p):
        v = x0 + p / k
        return v - ox if ox is not None else v

    def Y(p):
        v = y0 + p / k
        return oy - v if oy is not None else v
    hs = merge(runs(w, h, px, a.thr, True, minpx))
    vs = merge(runs(w, h, px, a.thr, False, minpx))
    for r in sorted(hs, key=lambda r: (r["a0"], r["s"])):
        print("H %7.1f %7.1f %7.1f %4.2f" % (X(r["s"]), X(r["e"] + 1), Y((r["a0"] + r["a1"] + 1) / 2),
                                            (r["a1"] - r["a0"] + 1) / k))
    for r in sorted(vs, key=lambda r: (r["a0"], r["s"])):
        print("V %7.1f %7.1f %7.1f %4.2f" % (X((r["a0"] + r["a1"] + 1) / 2), Y(r["s"]), Y(r["e"] + 1),
                                            (r["a1"] - r["a0"] + 1) / k))


if __name__ == "__main__":
    main()
