#!/usr/bin/env python3
"""Mechanical facsimile check: a retypeset PDF against the scan it copies.

    python3 pim/tools/retypeset/rtcheck.py SCAN.pdf OUT.pdf WORKDIR \
        [--pages 2-16] [--map 2=2,3=3] [--dpi 200] [--lang en|ja] [--keep]

For every page pair (scan page N against output page N unless --map says
otherwise) it

  1. renders both pages at the same dpi (pdftoppm -gray);
  2. reads BOTH images with the same engine (macOS Vision, via
     pim/tools/ocr/ocr_lib.py), so the check does not depend on the
     transcription that produced OUT.pdf;
  3. fits an affine map scan -> output from the line boxes whose text
     agrees (least squares, outliers over 3 pt dropped, twice), which
     absorbs the scan's offset, scale and skew;
  4. classifies every scan line, through that map, against the output
     lines at the same place:
       MATCH  same text (similarity >= 0.90), same first and last word,
              left, right and top edges within TOL pt (default 2.5);
       BREAK  the text is there but the line starts or ends on another word;
       POS    same words, an edge off by more than TOL;
       VPOS   same words found elsewhere on the output page (more than half
              a line higher or lower: list or float spacing), same breaks;
       TEXT   words differ (a transcription or OCR difference to read);
       MISS   nothing at that place in the output;
     and counts output lines with no scan line (EXTRA);
  5. warps the scan into the output frame, thresholds both, and measures
     ink agreement: the share of output ink within 2 px of scan ink at
     the check dpi, and the reverse;
  6. reports the page-level offset the fit absorbed: where the scan
     page's centre lands on the output page, minus the centre.  The
     affine fit is there to pair lines, not to excuse a misplaced page: an
     offset over --max-offset pt (default 3) in either direction prints
     OFFSET and the run exits 1 (TM-0862 and TR-0659 covers rendered an
     inch up and left for a day because the fit hid it).  On figure and
     title pages (--fig) the fit is a translation from one or two lines,
     so there the offset is those lines' offset; a page with no fit
     (NOFIT) fails the gate too, since its place was not checked.
     --allow FILE lists standing exceptions, page by page (TSV: page,
     max_dx, max_dy, reason): a listed page passes up to its own limits
     (never below --max-offset) and prints ALLOWED; every other page
     keeps the global limit, so new drift still fails;
  7. writes WORKDIR/check.tsv (one row per page), WORKDIR/lines_pN.tsv
     (one row per scan line) and, with --keep, WORKDIR/overlay_pN.png
     (scan red, output cyan, agreement black).

A page's line breaks match when every body line is MATCH (or POS/VPOS:
the break is right and only the position is off); its page break matches when
the first and last scan lines of the page are found on that output page.

No numpy: image work is ImageMagick, fitting is a 3x3 solve here.
"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ocr"))
import ocr_lib  # noqa: E402


def page_size(pdf, page):
    out = subprocess.run(["pdfinfo", "-f", str(page), "-l", str(page), pdf],
                         capture_output=True, text=True).stdout
    m = re.search(r"Page\s+%d size:\s+([\d.]+) x ([\d.]+)" % page, out) or \
        re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", out)
    return float(m.group(1)), float(m.group(2))


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", "", s).lower()


def tokens(s):
    s = unicodedata.normalize("NFKC", s).lower()
    t = re.findall(r"[0-9a-z]+|[^\x00-\x7f]", s)
    return t


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def boxes(rows, W, H):
    """rows (y, x, conf, text, w, h) normalised -> dicts in points."""
    out = []
    for y, x, c, t, w, h in rows:
        if not t.strip():
            continue
        out.append(dict(x0=x * W, y0=y * H, x1=(x + w) * W, y1=(y + h) * H, t=t))
    return out


def solve3(A, b):
    """Gaussian elimination for a 3x3 system."""
    M = [list(A[i]) + [b[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            return None
        M[c], M[p] = M[p], M[c]
        for r in range(3):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [M[r][k] - f * M[c][k] for k in range(4)]
    return [M[i][3] / M[i][i] for i in range(3)]


def fit_affine(pts):
    """pts: [((x, y), (u, v))]; least squares u = a x + b y + c, v = d x + e y + f."""
    if len(pts) < 3:
        return None
    S = [[0.0] * 3 for _ in range(3)]
    bu = [0.0] * 3
    bv = [0.0] * 3
    for (x, y), (u, v) in pts:
        r = (x, y, 1.0)
        for i in range(3):
            for j in range(3):
                S[i][j] += r[i] * r[j]
            bu[i] += r[i] * u
            bv[i] += r[i] * v
    pu, pv = solve3(S, bu), solve3(S, bv)
    if pu is None or pv is None:
        return None
    return pu + pv


def apply(T, x, y):
    return T[0] * x + T[1] * y + T[2], T[3] * x + T[4] * y + T[5]


def anchors(sb, ob):
    pts = []
    for s in sorted(sb, key=lambda s: -len(norm(s["t"]))):   # longest first
        if len(norm(s["t"])) < 16:     # figure labels are not anchors
            continue
        best, bo = 0.0, None
        for o in ob:
            r = sim(s["t"], o["t"])
            if r > best:
                best, bo = r, o
        if best >= 0.85:
            pts.append(((s["x0"], s["y0"]), (bo["x0"], bo["y0"])))
            pts.append(((s["x1"], s["y1"]), (bo["x1"], bo["y1"])))
    return pts


def robust_fit(pts):
    if 2 <= len(pts) < 6:
        # a figure page: few text lines (the caption, a few labels).  Fit a
        # translation only, from the longest line (the caption; labels are
        # part of what is being checked); the scale is the document's mag
        dx = (pts[0][1][0] - pts[0][0][0] + pts[1][1][0] - pts[1][0][0]) / 2
        dy = (pts[0][1][1] - pts[0][0][1] + pts[1][1][1] - pts[1][0][1]) / 2
        return [1.0, 0.0, dx, 0.0, 1.0, dy]
    T = fit_affine(pts)
    for _ in range(3):
        if T is None:
            return None
        keep = [p for p in pts if abs(apply(T, *p[0])[0] - p[1][0]) < 3 and
                abs(apply(T, *p[0])[1] - p[1][1]) < 3]
        if len(keep) < 6 or len(keep) == len(pts):
            break
        pts = keep
        T = fit_affine(pts)
    return T


def classify(sb, ob, T, tol):
    rows = []
    used = set()
    for s in sb:
        x0, y0 = apply(T, s["x0"], s["y0"])
        x1, y1 = apply(T, s["x1"], s["y1"])
        h = max(y1 - y0, 4.0)
        cand = [i for i, o in enumerate(ob)
                if abs((o["y0"] + o["y1"]) / 2 - (y0 + y1) / 2) < 0.5 * h and
                o["x1"] > x0 - 2 and o["x0"] < x1 + 2]
        cand.sort(key=lambda i: ob[i]["x0"])
        if not cand:
            # the line may be on the page at another height (a list or float
            # spaced differently): same words, so its breaks are the same
            far = [(sim(s["t"], o["t"]), i) for i, o in enumerate(ob) if i not in used]
            far = [f for f in far if f[0] >= 0.9]
            # a page number (1-3 digits) is too short for the test above:
            # accept the same number within 30pt and report how far it is
            if re.fullmatch(r"\s*\d{1,3}\s*", s["t"]):
                far = [(1.0, i) for i, o in enumerate(ob) if i not in used and
                       o["t"].strip() == s["t"].strip() and abs(o["y0"] - y0) < 30]
                if far:
                    i = far[0][1]
                    used.add(i)
                    o = ob[i]
                    rows.append(("POS", s["t"], o["t"], 1.0, o["x0"] - x0, o["x1"] - x1, o["y0"] - y0))
                    continue
            if far and len(norm(s["t"])) >= 8:
                r, i = max(far)
                used.add(i)
                o = ob[i]
                rows.append(("VPOS", s["t"], o["t"], r, o["x0"] - x0, o["x1"] - x1, o["y0"] - y0))
            else:
                rows.append(("MISS", s["t"], "", 0.0, 0, 0, 0))
            continue
        used.update(cand)
        ot = " ".join(ob[i]["t"] for i in cand)
        ox0 = min(ob[i]["x0"] for i in cand)
        ox1 = max(ob[i]["x1"] for i in cand)
        oy0 = min(ob[i]["y0"] for i in cand)
        r = sim(s["t"], ot)
        ts, to = tokens(s["t"]), tokens(ot)
        dx0, dx1, dy = ox0 - x0, ox1 - x1, oy0 - y0
        # same first and last word, allowing one OCR slip in either word
        # ("I/0" for "I/O"); a line that gained or lost a word changes its
        # end token AND its right edge by a word's width, so both must agree
        # before a fuzzy end is accepted
        def tok_eq(a, b):
            # one OCR slip in a word of about the same length; a hyphenated
            # fragment ("sequen" for "sequential") is a different word
            # numbers get no slip at all: "23" set as "28" must not pass
            if re.search(r"\d", a + b) and re.sub(r"[^\d]", "", a) != re.sub(r"[^\d]", "", b):
                return False
            return a == b or (len(a) > 2 and len(b) > 2 and abs(len(a) - len(b)) <= 1 and
                              difflib.SequenceMatcher(None, a, b).ratio() >= 0.6)
        ends = bool(ts) and bool(to) and (
            (ts[0] == to[0] and ts[-1] == to[-1]) or
            (tok_eq(ts[0], to[0]) and tok_eq(ts[-1], to[-1]) and abs(dx1) <= 3 * tol) or
            # short end tokens ("I/0" for "I/O", "Al" for "AI"): accept when the
            # whole line agrees, both edges are where they should be and no
            # word was gained or lost (a short word moved to the next line of
            # a justified paragraph keeps the edges).  Words are counted at
            # spaces, not tokens: "KL1" read as "K1.1" is one word, two tokens
            (r >= 0.95 and len(s["t"].split()) == len(ot.split()) and
             abs(dx0) <= tol and abs(dx1) <= tol))
        if r >= 0.90 and ends:
            st = "MATCH" if max(abs(dx0), abs(dx1), abs(dy)) <= tol else "POS"
        elif r >= 0.75 and not ends:
            st = "BREAK"
        else:
            st = "TEXT"
        rows.append((st, s["t"], ot, r, dx0, dx1, dy))
    extra = [o["t"] for i, o in enumerate(ob) if i not in used]
    return rows, extra


def ink(scan_png, out_png, T, W, H, dpi, work, n, keep):
    """Warp scan into output frame; return (out-ink-near-scan, scan-ink-near-out)."""
    k = dpi / 72.0
    # affine in pixel units: same matrix, translation scaled
    a, b, c, d, e, f = T
    aff = "%f,%f,%f,%f,%f,%f" % (a, d, b, e, c * k, f * k)
    wx, wy = int(round(W * k)), int(round(H * k))
    warped = os.path.join(work, "w%d.png" % n)
    subprocess.run([ocr_lib.im_cmd(), scan_png, "-virtual-pixel", "white", "-define",
                    "distort:viewport=%dx%d+0+0" % (wx, wy), "-distort",
                    "AffineProjection", aff, "+repage", "-threshold", "60%", warped],
                   check=True)
    outb = os.path.join(work, "o%d.png" % n)
    subprocess.run([ocr_lib.im_cmd(), out_png, "-resize", "%dx%d!" % (wx, wy), "-threshold", "60%",
                    outb], check=True)

    def frac(a_png, b_png):
        # share of a's ink (black) that lies within 1 px of b's ink
        r = subprocess.run(
            [ocr_lib.im_cmd(), a_png, "-negate", "(", b_png, "-negate", "-morphology", "Dilate",
             "Disk:2", ")", "-compose", "Multiply", "-composite", "-format",
             "%[fx:mean]", "info:"], capture_output=True, text=True, check=True)
        both = float(r.stdout)
        r2 = subprocess.run([ocr_lib.im_cmd(), a_png, "-negate", "-format", "%[fx:mean]", "info:"],
                            capture_output=True, text=True, check=True)
        tot = float(r2.stdout)
        return both / tot if tot > 0 else 1.0
    o_in_s = frac(outb, warped)
    s_in_o = frac(warped, outb)
    if keep:
        subprocess.run([ocr_lib.im_cmd(), warped, outb, "(", warped, outb, "-compose", "Lighten",
                        "-composite", ")", "-channel", "RGB", "-combine",
                        os.path.join(work, "overlay_p%d.png" % n)], check=True)
    for p in (warped, outb):
        os.remove(p)
    return o_in_s, s_in_o


def pdf_lines(pdf, page):
    """The output PDF's own text lines (pdftotext -bbox-layout), in points."""
    import html
    r = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-bbox-layout", pdf, "-"],
                       capture_output=True, text=True)
    out = []
    for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>',
                         r.stdout, re.S):
        words = re.findall(r"<word[^>]*>(.*?)</word>", m.group(5), re.S)
        t = html.unescape(" ".join(words))
        if t.strip():
            out.append(dict(x0=float(m.group(1)), y0=float(m.group(2)), x1=float(m.group(3)),
                            y1=float(m.group(4)), t=t))
    return out


def scan_rows(scan_pdf, page, png, lang):
    """Reuse the OCR batch's Vision reading of the scan when it exists."""
    try:
        root = os.path.join(ocr_lib.nonlocal_dir(), "ocr")
        rel = os.path.relpath(os.path.abspath(scan_pdf), ocr_lib.nonlocal_dir())
        p = os.path.join(root, rel[:-4], "p%04d.vis.tsv" % page)
        if not rel.startswith("..") and os.path.exists(p):
            return ocr_lib.read_tsv(p), "cached"
    except Exception:
        pass
    return ocr_lib.read_pages([png], lang)[png], ocr_lib.engine()


NUM = re.compile(r"\d+(?:[.,]\d+)*")


def digit_diff(scan_pdf, page, srows, out_pdf, op):
    """Every number on the page: the scan's OCR (each held engine: vis, tes,
    ndl) against the output's own text layer, in reading order.  A number is
    SUSPECT when no engine reading agrees with the output at that place;
    read every SUSPECT on the page image.  Returns (n_out, suspects)."""
    olines = pdf_lines(out_pdf, op)
    readings = [[r[3] for r in srows]]
    try:
        rel = os.path.relpath(os.path.abspath(scan_pdf), ocr_lib.nonlocal_dir())
        for eng in ("tes", "ndl"):
            pth = os.path.join(ocr_lib.nonlocal_dir(), "ocr", rel[:-4], "p%04d.%s.tsv" % (page, eng))
            if not rel.startswith("..") and os.path.exists(pth):
                readings.append([r[3] for r in ocr_lib.read_tsv(pth)])
    except Exception:
        pass
    if ocr_lib.engine() == "tesseract":
        # no held Vision/NDL readings on Linux: two more tesseract readings
        # of the scan at other sizes, so one slip is not a suspect
        with tempfile.TemporaryDirectory() as td:
            for dpi, psm in ((288, 3), (384, 4)):
                png = ocr_lib.render(scan_pdf, page, page, dpi,
                                     os.path.join(td, "d%d" % dpi))[page]
                readings.append([r[3] for r in ocr_lib.tesseract(
                    png, "eng", psm=psm, gapsplit=1.25)])
            # a two-column page: each column read alone, left then right,
            # which is the order of the output's text layer
            png = ocr_lib.render(scan_pdf, page, page, 300, os.path.join(td, "c"))[page]
            split = ocr_lib.columns(ocr_lib.tesseract(png, "eng", gapsplit=1.25))
            if split:
                cols = ocr_lib.tesseract_columns(png, split, td, lang="eng")
                readings.append([r[3] for r in sorted(cols, key=lambda r: (r[1] >= split - 0.01, r[0]))])
                mid = split * page_size(out_pdf, op)[0]
                olines = sorted(olines, key=lambda l: (l["x0"] >= mid - 6, l["y0"]))
    out = NUM.findall(" ".join(l["t"] for l in olines))
    ok = [False] * len(out)
    for txt in readings:
        sc = NUM.findall(" ".join(txt))
        sm = difflib.SequenceMatcher(None, sc, out, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for j in range(j1, j2):
                    ok[j] = True
    sus = []
    for j, v in enumerate(out):
        if not ok[j]:
            ctx = " ".join(out[max(0, j - 2):j + 3])
            sus.append("%s (near: %s)" % (v, ctx))
    return len(out), sus


def ink_fit(spng, opng, dpi):
    """Translation (scan pt -> output pt) that lays the output page's ink on
    the scan's: figcheck.offset over the scan's inked area, +-240 px at the
    render dpi.  None for a blank page."""
    import figcheck
    A, B = figcheck.pgm(spng), figcheck.pgm(opng)
    box = figcheck.inkbox(A, 0, 0, A[0], A[1])
    if box is None:
        return None
    dx, dy = figcheck.offset(A, B, box)
    k = 72.0 / dpi
    return (1.0, 0.0, dx * k, 0.0, 1.0, dy * k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan")
    ap.add_argument("out")
    ap.add_argument("work")
    ap.add_argument("--pages", help="scan pages, e.g. 2-16 (default all)")
    ap.add_argument("--map", default="", help="scan=out page pairs, e.g. 1=1,2=3")
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--tol", type=float, default=2.5)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--max-offset", type=float, default=3.0,
                    help="largest page-level offset (pt) the fit may absorb before OFFSET")
    ap.add_argument("--allow", help="per-page offset allowances (TSV: page, max_dx, max_dy, reason): "
                    "standing exceptions measured and recorded in the document's notes")
    ap.add_argument("--fig", default="", help="figure pages (scan numbering), e.g. 4,5,7: "
                    "aligned on the caption alone (translation), labels are checked, not fitted")
    ap.add_argument("--engine", choices=("vision", "tesseract"),
                    help="OCR engine for both sides (default: vision on macOS, "
                    "tesseract elsewhere; or $PIM_OCR_ENGINE)")
    a = ap.parse_args()
    if a.engine:
        os.environ["PIM_OCR_ENGINE"] = a.engine
    langs = "en-US,ja-JP" if a.lang == "en" else "ja-JP,en-US"
    os.makedirs(a.work, exist_ok=True)
    ns = ocr_lib.n_pages(a.scan)
    if a.pages:
        lo, _, hi = a.pages.partition("-")
        pages = list(range(int(lo), int(hi or lo) + 1))
    else:
        pages = list(range(1, ns + 1))
    pmap = {p: p for p in pages}
    for kv in filter(None, a.map.split(",")):
        s, o = kv.split("=")
        pmap[int(s)] = int(o)
    figpages = {int(v) for v in a.fig.split(",") if v}
    tmp = os.path.join(a.work, "_png")
    os.makedirs(tmp, exist_ok=True)
    summary = []
    offset_fail = []
    # standing exceptions: page<TAB>max_dx<TAB>max_dy<TAB>reason, limits in pt
    # (never below --max-offset); a page not listed keeps the global limit
    allow, allow_file = {}, os.path.basename(a.allow or "")
    if a.allow:
        for line in open(a.allow):
            f = line.rstrip("\n").split("\t")
            if not f[0] or f[0].startswith("#") or f[0] == "page":
                continue
            allow[int(f[0])] = (max(a.max_offset, float(f[1])), max(a.max_offset, float(f[2])))
    for sp in pages:
        op = pmap[sp]
        spng = ocr_lib.render(a.scan, sp, sp, a.dpi, os.path.join(tmp, "s"))[sp]
        opng = ocr_lib.render(a.out, op, op, a.dpi, os.path.join(tmp, "o"))[op]
        SW, SH = page_size(a.scan, sp)
        OW, OH = page_size(a.out, op)
        srows, src = scan_rows(a.scan, sp, spng, langs)
        orows = ocr_lib.read_pages([opng], langs)[opng]
        sb, ob = boxes(srows, SW, SH), boxes(orows, OW, OH)
        if sp in figpages:
            realcap = [s for s in sb if re.match(r"\s*(Figure|Fig\.|Table|図|表)\s*\d", s["t"])]
            cap = realcap or sorted(sb, key=lambda s: -len(norm(s["t"])))[:1]     # title pages: longest line
            T = robust_fit(anchors(cap, ob)[:2]) if cap and ob else None
            # a figure page's caption may be unread on either side (TM-1074:
            # Vision drops the output's letterspaced 図 captions), and the
            # longest-line fallback can land on a label (TM-1074 p17, -20.5 pt):
            # then measure the page's translation by ink correlation
            # (figcheck.offset).  A fit on a caption the scan reading names is
            # kept: the ink search can lock onto a shifted copy of a regular
            # pattern (TR-0659 pp. 3 and 7: +16.8 and -3.2 pt against +0.6
            # and -0.6 from the caption)
            if T is None or not realcap:
                Ti = ink_fit(spng, opng, a.dpi)
                if Ti is not None and (T is None or abs(T[2] - Ti[2]) > a.max_offset
                                       or abs(T[5] - Ti[5]) > a.max_offset):
                    T, src = Ti, src + ", ink fit"
        else:
            an = anchors(sb, ob) if sb and ob else []
            T = robust_fit(an) if an else None
            # a short page (TM-0859's last, 5 lines) leaves the affine fit
            # ill-conditioned (scale 1.02 x 0.97, offset 11 pt): with fewer
            # than 8 scan lines the translation comes from the ink
            if len(sb) < 8:
                Ti = ink_fit(spng, opng, a.dpi)
                if Ti is not None:
                    T, src = Ti, src + ", ink fit (%d lines)" % len(sb)
        if T is None:
            summary.append((sp, op, len(sb), 0, 0, 0, 0, 0, len(ob), "-", "-", "NOFIT", "-"))
            print("p%d: no fit (scan %d lines, out %d lines): offset NOT checked" % (sp, len(sb), len(ob)))
            offset_fail.append(sp)      # a page the gate cannot see does not pass it
            continue
        rows, extra = classify(sb, ob, T, a.tol)
        # second reading of the OUTPUT side: its own text layer.  A scan line
        # Vision could not pair (Vision merges or drops lines on clean renders
        # too) is re-tried against it; the scan side stays OCR of the scan
        tl = pdf_lines(a.out, op)
        if tl:
            rows2, extra2 = classify(sb, tl, T, a.tol)
            good = ("MATCH", "POS", "VPOS")
            for i, (r1, r2) in enumerate(zip(rows, rows2)):
                if r1[0] not in good and r2[0] in good:
                    rows[i] = r2
            # extras: output lines neither reading paired
            extra = [t for t in extra if any(sim(t, x) > 0.8 for x in extra2)]
        cnt = {k: sum(1 for r in rows if r[0] == k) for k in ("MATCH", "POS", "VPOS", "BREAK", "TEXT", "MISS")}
        breaks_ok = cnt["BREAK"] == 0 and cnt["MISS"] == 0 and cnt["TEXT"] == 0
        page_ok = bool(rows) and rows[0][0] in ("MATCH", "POS", "VPOS") and \
            rows[-1][0] in ("MATCH", "POS", "VPOS")
        o_in_s, s_in_o = ink(spng, opng, T, OW, OH, a.dpi, a.work, sp, a.keep)
        nnum, sus = digit_diff(a.scan, sp, srows, a.out, op)
        with open(os.path.join(a.work, "lines_p%d.tsv" % sp), "w") as f:
            f.write("status\tsim\tdx_left\tdx_right\tdy\tscan\tout\n")
            for st, t, ot, r, dx0, dx1, dy in rows:
                f.write("%s\t%.3f\t%.2f\t%.2f\t%.2f\t%s\t%s\n" % (st, r, dx0, dx1, dy, t, ot))
            for t in extra:
                f.write("EXTRA\t0\t0\t0\t0\t\t%s\n" % t)
            for t in sus:
                f.write("NUMBER?\t0\t0\t0\t0\t\t%s\n" % t)
        scale = (T[0] * T[4] - T[1] * T[3]) ** 0.5
        cx, cy = SW / 2.0, SH / 2.0
        ox, oy = apply(T, cx, cy)
        ox, oy = ox - OW / 2.0, oy - OH / 2.0
        lx, ly = allow.get(sp, (a.max_offset, a.max_offset))
        off_ok = abs(ox) <= lx and abs(oy) <= ly
        allowed = off_ok and sp in allow and not (abs(ox) <= a.max_offset and abs(oy) <= a.max_offset)
        if not off_ok:
            offset_fail.append(sp)
        summary.append((sp, op, len(rows), cnt["MATCH"], cnt["POS"] + cnt["VPOS"], cnt["BREAK"], cnt["TEXT"],
                        cnt["MISS"], len(extra), "%.3f" % o_in_s, "%.3f" % s_in_o,
                        "yes" if breaks_ok else "no", "yes" if page_ok else "no", "%.4f" % scale,
                        nnum, len(sus), "%+.1f,%+.1f" % (ox, oy), "yes" if off_ok else "no"))
        print("p%d->%d: lines %d match %d pos %d vpos %d break %d text %d miss %d extra %d | ink %.3f/%.3f "
              "| lines-ok %s page-ok %s | numbers %d suspect %d | scale %.4f sx %.4f sy %.4f "
              "| offset %+.1f,%+.1f pt%s (%s)" % (
                  sp, op, len(rows), cnt["MATCH"], cnt["POS"], cnt["VPOS"], cnt["BREAK"], cnt["TEXT"],
                  cnt["MISS"], len(extra), o_in_s, s_in_o, "yes" if breaks_ok else "no",
                  "yes" if page_ok else "no", nnum, len(sus), scale, T[0], T[4], ox, oy,
                  " ALLOWED (standing, %s)" % allow_file if allowed else "" if off_ok else " OFFSET", src))
        for p in (spng, opng):
            os.remove(p)
    shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(a.work, "check.tsv"), "w") as f:
        f.write("scan_page\tout_page\tlines\tmatch\tpos\tbreak\ttext\tmiss\textra\t"
                "ink_out_in_scan\tink_scan_in_out\tline_breaks_match\tpage_break_match\tscale\t"
                "numbers\tnumbers_suspect\toffset_pt\toffset_ok\n")
        for r in summary:
            f.write("\t".join(str(v) for v in r) + "\n")
    if offset_fail:
        print("OFFSET: page(s) %s placed more than %.1f pt (or a listed page's allowance) from the scan's place, or not fitted" % (
            ",".join(str(p) for p in offset_fail), a.max_offset))
        sys.exit(1)


if __name__ == "__main__":
    main()
