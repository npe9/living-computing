#!/usr/bin/env python3
"""Arrowhead check: each arrowhead of the scan, measured on scan and output.

    python3 pim/tools/retypeset/arrowcheck.py DOC [--pdf OTHER.pdf] [--all]

rtcheck.py, wpcheck.py and figcheck.py compare text and ink, so an arrow
drawn the wrong way round, or a line with its head missing, passes all
three (planted 2026-12-25).  This check reads DOC/arrows.tsv, one row per
arrowhead the scan shows, accepted by eye:

    fig  page  x  y  dir  [note]

(x, y) is the tip in 300-dpi scan pixels, dir is l, r, u or d (the way the
head points) or aN (N degrees, y up).  For each row it renders the scan
page and the output page at 600 dpi, lays the output on the scan (ink
correlation over the figure's box in doc.json "fig_boxes", as figcheck.py
does), and walks back from the tip along the shaft measuring the ink width
across it.  From that profile it takes the head's length L, its widest
width W and the shaft width S (all in 300-dpi px), on both images, and
flags
    NOHEAD   the output has no head there (W < 1.5 S, or no ink at the tip; a
             line crossing the shaft, such as the box edge the tip
             touches, is left out of the widths):
             a missing head, or a head reversed to the other end;
    SIZE     the output head's W or L, measured on the output rendered at
             the scan's 96 ppi and blown up the same way (out96), differs
             from the scan's by more than max(4 px, 30%);
    SHAFT    the out96 shaft differs from the scan's by more than
             max(2 px, 40%).
The ICOT scans are 96-ppi images, so one scan pixel is 3.1 px here and
small differences are noise; SIZE/SHAFT are for review, NOHEAD is the gate
(exit 1).  With --all every row is printed, not only the flagged ones.

NOHEAD is not yet a clean gate: on the accepted outputs of 2026-12-25 it
fires on 1 (TM-0857), 1 (TM-0858), 12 (TM-1159) and 15 (TR-0799) rows,
nearly all marked scan-head-unclear (crowded heads, or heads the 96-ppi
scan shows as 1-2 px).  Compare a run's NOHEAD rows with the accepted
run's, not with zero.

Planted faults, OBSERVED 2026-12-25 (throwaway copies, then discarded):
    TM-1159 Fig 6, head 1363,2312 deleted           NOHEAD (12 -> 13)
    TM-1159 Fig 6, head 1462,2162 moved to the far
      end and reversed (tip on a T-join)            NOT caught: the
      crossing line at the old tip widens the profile, and a head
      where arrows.tsv lists none is not looked for
    TR-0799 Fig 3, head 329.5,129.96 bp deleted     NOHEAD
    TR-0799 Table 3, head 889,2646 reversed         NOHEAD (15 -> 17)
rtcheck.py and figcheck.py caught none of the four (verdicts unchanged).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "ocr"))
import figcheck as F  # noqa: E402
import ocr_lib  # noqa: E402

DIRS = {"r": 0, "u": 90, "l": 180, "d": -90}


def profile(img, x, y, ang, dx=0, dy=0, back=70, half=50):
    """Ink width (300-dpi px) across the shaft at 0.5 px steps back from
    the tip (x, y in 600-dpi px), for a head pointing at ang degrees."""
    w, h, d = img
    ux, uy = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
    px, py = -uy, ux
    out = []
    for k in range(-6, 2 * back):
        cx, cy = x + dx - ux * k, y + dy - uy * k
        run = []
        for i in range(-half, half + 1):
            xx, yy = int(round(cx + px * i)), int(round(cy + py * i))
            run.append(0 <= xx < w and 0 <= yy < h and d[yy * w + xx] < 128)
        c = half
        hit = sorted((i for i in range(c - 8, c + 9) if run[i]), key=lambda i: abs(i - c))
        if not hit:
            out.append(0.0)
            continue
        a = b = hit[0]
        while a > 0 and run[a - 1]:
            a -= 1
        while b < 2 * half and run[b + 1]:
            b += 1
        # a run reaching the window's edge is a line crossing the shaft
        # (the box edge the head touches): not part of the head
        out.append(-1.0 if a == 0 or b == 2 * half else (b - a + 1) / 2.0)
    return out


def summary(p):
    """(L, W, S): head length, widest width, shaft width, 300-dpi px."""
    nz = [i for i, v in enumerate(p) if v > 0]
    if not nz:
        return 0.0, 0.0, 0.0
    tail = sorted(v for v in p[-40:] if v > 0)
    s = tail[len(tail) // 2] if tail else 0.0
    head = p[:110]
    m = max(head) if head else 0.0
    if m <= 0:
        return 0.0, 0.0, s
    base = max(i for i, v in enumerate(head) if v >= 0.8 * m)
    return (base - nz[0] + 1) / 2.0, m, s


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    doc = args[0]
    other = None
    if "--pdf" in sys.argv:
        other = sys.argv[sys.argv.index("--pdf") + 1]
        args = [a for a in args if a != other]
    show_all = "--all" in sys.argv
    root = os.environ.get("PIM_RT_OUT") or os.path.normpath(
        os.path.join(HERE, "..", "..", "docs", "nonlocal", "retypeset"))
    d = os.path.join(root, doc)
    cfg = json.load(open(os.path.join(d, "doc.json")))
    scan = os.path.join(ocr_lib.nonlocal_dir(), cfg["scan"])
    out = other or os.path.join(d, cfg["output"])
    pmap = dict(p.split("=") for p in cfg.get("page_map", "").split(",") if p)
    rows = []
    for ln in open(os.path.join(d, "arrows.tsv"), encoding="utf-8"):
        if ln.strip() and not ln.startswith("#"):
            f = ln.rstrip("\n").split("\t")
            rows.append((f[0], int(f[1]), float(f[2]), float(f[3]), f[4], f[5] if len(f) > 5 else ""))
    import tempfile
    nflag = nhead = 0
    with tempfile.TemporaryDirectory() as tmp:
        imgs, offs = {}, {}
        for fig, page, x, y, dr, note in rows:
            if page not in imgs:
                sp = F.render(scan, page, os.path.join(tmp, "s%d.png" % page))
                op = F.render(out, int(pmap.get(str(page), page)), os.path.join(tmp, "o%d.png" % page))
                A0, B0 = F.pgm(sp), F.pgm(op)
                # the output as the scanner saw the print: 96 ppi, then
                # blown up to 600 dpi pixel by pixel, as the scan renders
                lp = os.path.join(tmp, "l%d.png" % page)
                import subprocess
                subprocess.run(["pdftoppm", "-r", "96", "-gray", "-png", "-f", str(int(pmap.get(str(page), page))),
                                "-l", str(int(pmap.get(str(page), page))), "-singlefile", out, lp[:-4]], check=True)
                ocr_lib.magick(lp, lp, ["-filter", "point", "-resize", "%dx%d!" % (B0[0], B0[1])])
                imgs[page] = (A0, B0, F.pgm(lp))
            A, B, C = imgs[page]
            if (page, fig) not in offs:
                box = None
                for fb in cfg.get("fig_boxes") or []:
                    if fb["page"] == page and fb["name"] == fig:
                        box = [int(v * F.K) for v in fb["box"]]
                if box is None:     # no box: a window round this arrow
                    box = [int((x - 150) * F.K), int((y - 150) * F.K), int((x + 150) * F.K), int((y + 150) * F.K)]
                ib = F.inkbox(A, *box) or box
                offs[(page, fig)] = F.offset(A, B, ib)
            ox, oy = offs[(page, fig)]
            ang = DIRS[dr] if dr in DIRS else float(dr[1:])
            X, Y = x * F.K, y * F.K
            sL, sW, sS = summary(profile(A, X, Y, ang))
            oL, oW, oS = summary(profile(B, X, Y, ang, ox, oy))
            # sizes are compared on the output seen at the scan's resolution
            cL, cW, cS = summary(profile(C, X, Y, ang, ox, oy))
            flags = []
            if oW == 0 or oW < 1.5 * max(oS, 1.0):
                flags.append("NOHEAD")
            elif sW >= 1.5 * max(sS, 1.0):
                if abs(cW - sW) > max(4, 0.3 * sW) or abs(cL - sL) > max(4, 0.3 * sL):
                    flags.append("SIZE")
            if sS and cS and abs(cS - sS) > max(2, 0.4 * sS):
                flags.append("SHAFT")
            if sW < 1.5 * max(sS, 1.0):
                flags.append("scan-head-unclear")
            nhead += "NOHEAD" in flags
            nflag += bool(flags)
            if flags or show_all:
                print("%-10s p%d %7.1f %7.1f %-5s scan L%4.1f W%4.1f S%3.1f  out96 L%4.1f W%4.1f S%3.1f"
                      "  out L%4.1f W%4.1f S%3.1f  %s %s"
                      % (fig, page, x, y, dr, sL, sW, sS, cL, cW, cS, oL, oW, oS, " ".join(flags), note))
    print("%s: %d arrowheads, %d flagged, %d NOHEAD" % (doc, len(rows), nflag, nhead))
    sys.exit(1 if nhead else 0)


if __name__ == "__main__":
    main()
