#!/usr/bin/env python3
"""Figure-label check: the words inside each figure, scan vs retypeset.

    python3 pim/tools/retypeset/figcheck.py DOC [--write-baseline] [--keep DIR]

rtcheck.py's line pairing and wpcheck.py's ink comparison both pass a
figure whose labels are swapped (MAR <-> MDR on TM-0858, planted
2026-12-25): the words have the same width and the page the same ink.
This check reads the labels themselves.  For every box in DOC/doc.json
"fig_boxes":

    {"page": 2, "name": "Figure 2", "box": [x0, y0, x1, y1]}

(scan page, box in 300-dpi scan pixels, generous: it is shrunk to the
ink inside it) it

  1. renders the scan page and the matching output page at 600 dpi;
  2. finds the output's offset for that box (ink correlation, searched
     +-240 px at 600 dpi), so a figure placed a few points off still pairs;
  3. reads both crops with the same engine (ocr_lib.engine(): macOS
     Vision, language correction off, DOC's language; tesseract elsewhere
     or with PIM_OCR_ENGINE=tesseract) and splits each reading into words,
     each word given its share of the line's box by character count;
  4. pairs every scan word with the output word whose centre is nearest,
     within one word height across and 0.6 of it down, and flags
         DIFF   a word at the same place reads differently (a swap);
         MISS   no output word at a scan word's place;
         EXTRA  an output word with no scan word at its place.

The scan's own misreadings give standing flags.  --write-baseline stores
the current flags as DOC/figlabels_baseline.tsv once they have been read
on the page image and accepted (under tesseract the file is
DOC/figlabels_baseline.tesseract.tsv, so it does not clash with a Vision
baseline); later runs print every flag, mark those
not in the baseline NEW, and exit 1 only if there is a NEW one.  A DIFF
or EXTRA flag is standing when the baseline holds the same OUTPUT word
within 20 px (300 dpi) of the same place in the same box (Vision's
reading of a poor scan varies from run to run; the output word is what
was accepted), a MISS when it holds the same scan word there.  So a swap
(each label now at the other's place) is NEW even where Vision could not
read the scan at all.

Before flagging, every DIFF, MISS and EXTRA word is read a second time
alone on both images (cropped to that word's place, doubled): a
low-resolution scan reads far better word by word, and an isolated word
on the clean render reads the same from run to run.  The flag is dropped
when the two second readings agree, and otherwise reports them.

Vision's readings still vary a little whenever any ink in the crop
changes, so once a baseline exists the check also compares the output
PDF's own words (pdftotext -bbox) in each box with those stored in the
baseline: a word whose text or place changed is NEW CHANGED / ADDED, and
a Vision flag at a place where the output's word is unchanged is
standing (the engine varied, the page did not).  The scan comparison
is the review done once, when the baseline is accepted; after that
every change to a label is caught exactly.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ocr"))
import ocr_lib  # noqa: E402

DPI = 600
TOL = 20      # px at 300 dpi: a baseline flag matches a new one this close
K = DPI / 300.0


def pgm(path):
    o = subprocess.run([ocr_lib.im_cmd(), path, "-colorspace", "gray", "-depth", "8", "pgm:-"],
                       capture_output=True, check=True).stdout
    parts = o.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]


def read(pngs, langs, single=False):
    """{png: [row]} by ocr_lib.engine(), as rtcheck.py does: macOS Vision as
    before; elsewhere tesseract, sparse text (psm 11) on a figure crop, one
    line (psm 7) on a single word read again."""
    if ocr_lib.engine() == "vision":
        return ocr_lib.vision(pngs, langs)
    lang = "+".join(dict.fromkeys({"en-US": "eng", "ja-JP": "jpn"}[x] for x in langs.split(",")))
    have = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split()
    lang = "+".join(x for x in lang.split("+") if x in have)
    def one(p):
        try:
            return ocr_lib.tesseract(p, lang, psm=7 if single else 11, gapsplit=1.25)
        except RuntimeError:
            if not single:          # a failed crop read is never an empty one
                raise
            return []               # a sliver (a rule read as a word): nothing to read
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 1) as ex:
        return dict(zip(pngs, ex.map(one, pngs)))


def baseline_name():
    """One baseline per engine: the engines misread differently."""
    e = ocr_lib.engine()
    return "figlabels_baseline.tsv" if e == "vision" else "figlabels_baseline.%s.tsv" % e


def render(pdf, page, out):
    subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-png", "-f", str(page), "-l", str(page),
                    "-singlefile", pdf, out[:-4]], check=True)
    return out


def inkbox(img, x0, y0, x1, y1, th=128):
    w, h, d = img
    xs, ys = [], []
    for y in range(max(0, y0), min(h, y1), 2):
        row = d[y * w + max(0, x0):y * w + min(w, x1)]
        for i in range(0, len(row), 2):
            if row[i] < th:
                xs.append(i + max(0, x0))
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def offset(A, B, box, R=240, step=4):
    """Output offset (dx, dy) in px that best lays B's ink on A's in box:
    a coarse search over +-R px (8 px steps, 800 ink points), then a fine
    one around the best (1 px steps, up to 3000 points)."""
    wa, ha, da = A
    wb, hb, db = B
    x0, y0, x1, y1 = box
    pts = [(x, y) for y in range(y0, y1, step) for x in range(x0, x1, step)
           if da[y * wa + x] < 128]
    if not pts:
        return 0, 0

    def score(dx, dy, sub):
        n = 0
        for x, y in sub:
            xx, yy = x + dx, y + dy
            if 0 <= xx < wb and 0 <= yy < hb and db[yy * wb + xx] < 160:
                n += 1
        return n
    coarse = pts[::max(1, len(pts) // 800)]
    _, bx, by = max(((score(dx, dy, coarse), dx, dy) for dx in range(-R, R + 1, 8)
                     for dy in range(-R, R + 1, 8)))
    fine = pts[::max(1, len(pts) // 3000)]
    best = max(((score(dx, dy, fine), dx, dy) for dx in range(bx - 8, bx + 9)
                for dy in range(by - 8, by + 9)))
    return best[1], best[2]


def words(rows, W, H):
    out = []
    for y, x, conf, t, w, h in rows:
        t = t.strip()
        if not t:
            continue
        px, py, pw, ph = x * W, y * H, w * W, h * H
        n = len(t)
        for m in re.finditer(r"\S+", t):
            a, b = m.start(), m.end()
            out.append(dict(t=m.group(0), cx=px + pw * (a + b) / 2.0 / n, cy=py + ph / 2.0, h=ph,
                            w=pw * (b - a) / n))
    return out


# Vision reads Latin capitals and digits as look-alike Cyrillic or Greek
# letters at random; map them back before comparing.
HOMO = str.maketrans("АВЕЗКМНОРСТХаеорсухіјѕЅІЈμ", "ABE3KMHOPCTXaeopcyxijsSIJu")


def norm(t):
    """Compare form: NFKC, homoglyphs mapped, punctuation trimmed at the ends."""
    import unicodedata
    t = unicodedata.normalize("NFKC", t).translate(HOMO)
    return re.sub(r"^[^\w(]+|[^\w)]+$", "", t)


def near(a, b):
    """Two output readings of one word: equal in compare form, or one has a
    single extra character at an end (a frame line read as 'I' or '|',
    a stop read or lost).  A changed letter inside (MAR / MDR) is not near."""
    a, b = norm(a), norm(b)
    if a == b:
        return True
    if abs(len(a) - len(b)) != 1:
        return False
    s, l = (a, b) if len(a) < len(b) else (b, a)
    return len(s) >= 2 and (l[1:] == s or l[:-1] == s)


def pair(sw, ow):
    used = set()
    flags = []
    for s in sw:
        best = None
        for j, o in enumerate(ow):
            if j in used:
                continue
            dx, dy = abs(o["cx"] - s["cx"]), abs(o["cy"] - s["cy"])
            if dx <= max(s["h"], 20) and dy <= 0.6 * max(s["h"], 20):
                d = dx + dy
                if best is None or d < best[0]:
                    best = (d, j)
        if best is None:
            flags.append(("MISS", s["t"], "", s))
            continue
        used.add(best[1])
        o = ow[best[1]]
        if norm(o["t"]) != norm(s["t"]):
            flags.append(("DIFF", s["t"], o["t"], s))
    for j, o in enumerate(ow):
        if j not in used:
            flags.append(("EXTRA", "", o["t"], o))
    return flags


def pdf_words(pdf, page):
    """The output PDF's own words on a page: (text, centre x, centre y) in px
    at DPI (pdftotext -bbox)."""
    import html
    r = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-bbox", pdf, "-"],
                       capture_output=True, text=True, check=True)
    out = []
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',
                         r.stdout):
        x0, y0, x1, y1 = (float(m.group(i)) * DPI / 72.0 for i in range(1, 5))
        out.append((html.unescape(m.group(5)), (x0 + x1) / 2, (y0 + y1) / 2))
    return out


def layer_at(layer, name, x, y):
    """The layer word of box `name` nearest (x, y) within TOL, or None."""
    c = [(abs(lx - x) + abs(ly - y), t) for n, t, lx, ly in layer
         if n == name and abs(lx - x) <= TOL and abs(ly - y) <= TOL]
    return min(c)[1] if c else None


def same(k, key):
    """A flag is standing if the baseline holds one at the same place in the
    same box with the same OUTPUT word (DIFF, EXTRA: the scan's reading may
    vary from run to run, the output's word is what was accepted), or, for
    MISS, the same scan word with no output word."""
    if k[0] != key[0] or abs(k[4] - key[4]) > TOL or abs(k[5] - key[5]) > TOL:
        return False
    if key[1] == "MISS":
        return k[1] == "MISS" and near(k[2], key[2])
    return k[1] in ("DIFF", "EXTRA") and near(k[3], key[3])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    doc = args[0]
    keep = None
    if "--keep" in sys.argv:
        keep = sys.argv[sys.argv.index("--keep") + 1]
        args = [a for a in args if a != keep]
        os.makedirs(keep, exist_ok=True)
    root = os.environ.get("PIM_RT_OUT") or os.path.normpath(
        os.path.join(HERE, "..", "..", "docs", "nonlocal", "retypeset"))
    d = os.path.join(root, doc)
    cfg = json.load(open(os.path.join(d, "doc.json")))
    scan = os.path.join(ocr_lib.nonlocal_dir(), cfg["scan"])
    out = os.path.join(d, cfg["output"])
    pmap = dict(p.split("=") for p in cfg.get("page_map", "").split(",") if p)
    lang = "ja-JP,en-US" if cfg.get("lang", "en") == "ja" else "en-US"
    bl_path = os.path.join(d, baseline_name())
    baseline, snap = set(), []
    have_bl = os.path.exists(bl_path)
    if have_bl:
        for ln in open(bl_path, encoding="utf-8"):
            if ln.strip() and not ln.startswith("#"):
                f = ln.rstrip("\n").split("\t")
                if f[1] == "LAYER":
                    snap.append((f[0], f[2], float(f[4]), float(f[5])))
                else:
                    baseline.add((f[0], f[1], f[2], f[3], float(f[4]), float(f[5])))
    layer = []
    allflags = []
    nnew = 0
    with tempfile.TemporaryDirectory() as tmp:
        imgs = {}
        pwords = {}
        crops = []
        for i, fb in enumerate(cfg.get("fig_boxes", [])):
            p = fb["page"]
            if p not in imgs:
                sp = render(scan, p, os.path.join(tmp, "s%d.png" % p))
                op = render(out, int(pmap.get(str(p), p)), os.path.join(tmp, "o%d.png" % p))
                imgs[p] = (sp, op, pgm(sp), pgm(op))
            sp, op, A, B = imgs[p]
            x0, y0, x1, y1 = [int(v * K) for v in fb["box"]]
            ib = inkbox(A, x0, y0, x1, y1)
            if ib is None:
                print("%s: no ink in box" % fb["name"])
                continue
            pad = 12
            bx = (max(0, ib[0] - pad), max(0, ib[1] - pad), min(A[0], ib[2] + pad), min(A[1], ib[3] + pad))
            dx, dy = offset(A, B, bx)
            sc = os.path.join(tmp, "c%ds.png" % i)
            oc = os.path.join(tmp, "c%do.png" % i)
            w, h = bx[2] - bx[0], bx[3] - bx[1]
            ocr_lib.magick(sp, sc, ["-crop", "%dx%d+%d+%d" % (w, h, bx[0], bx[1]), "+repage"])
            ocr_lib.magick(op, oc, ["-crop", "%dx%d+%d+%d" % (w, h, bx[0] + dx, bx[1] + dy), "+repage"])
            crops.append((fb, sc, oc, w, h, dx, dy, bx))
            if p not in pwords:
                pwords[p] = pdf_words(out, int(pmap.get(str(p), p)))
            for t, lx, ly in pwords[p]:
                x, y = lx - dx, ly - dy          # into the scan's frame
                if bx[0] <= x < bx[2] and bx[1] <= y < bx[3]:
                    layer.append((fb["name"], t, round(x / K), round(y / K)))
        res = read([c[1] for c in crops] + [c[2] for c in crops], lang) if crops else {}
        per = []
        recheck = []
        for ci, (fb, sc, oc, w, h, dx, dy, bx) in enumerate(crops):
            sw, ow = words(res[sc], w, h), words(res[oc], w, h)
            flags = pair(sw, ow)
            for fi, (kind, a, b, wd) in enumerate(flags):
                # re-read this word alone, 2x, on both images: a low-resolution
                # scan reads far better word by word, and an isolated word on
                # the clean render reads the same from run to run
                mx, my = wd["w"] / 2 + 0.5 * wd["h"], 0.9 * wd["h"]
                x0, y0 = max(0, int(wd["cx"] - mx)), max(0, int(wd["cy"] - my))
                x1, y1 = min(w, int(wd["cx"] + mx)), min(h, int(wd["cy"] + my))
                pair_ = []
                for tag, src in (("s", sc), ("o", oc)):
                    wc = os.path.join(tmp, "w%d_%d%s.png" % (ci, fi, tag))
                    ocr_lib.magick(src, wc, ["-crop", "%dx%d+%d+%d" % (x1 - x0, y1 - y0, x0, y0), "+repage",
                                             "-bordercolor", "white", "-border", "40", "-resize", "200%"])
                    pair_.append(wc)
                recheck.append((ci, fi, pair_[0], pair_[1]))
            per.append(flags)
        rr = read([r[2] for r in recheck] + [r[3] for r in recheck], lang, single=True) if recheck else {}

        def text(png):
            return " ".join(r[3].strip() for r in sorted(rr[png], key=lambda r: r[1])).strip()
        settled = set()
        for ci, fi, ws, wo in recheck:
            kind, a, b, wd = per[ci][fi]
            gs, go = text(ws), text(wo)
            if gs and go and norm(gs) == norm(go):
                settled.add((ci, fi))
            elif kind == "DIFF":
                per[ci][fi] = (kind, gs or a, go or b, wd)
            elif kind == "EXTRA":
                per[ci][fi] = (kind, gs, go or b, wd)
            else:
                per[ci][fi] = (kind, gs or a, go, wd)
        for ci, (fb, sc, oc, w, h, dx, dy, bx) in enumerate(crops):
            sw, ow = words(res[sc], w, h), words(res[oc], w, h)
            flags = [f for fi, f in enumerate(per[ci]) if (ci, fi) not in settled]
            if keep:
                base = re.sub(r"\W+", "_", fb["name"]) + "_p%d" % fb["page"]
                subprocess.run(["cp", sc, os.path.join(keep, base + "_scan.png")])
                subprocess.run(["cp", oc, os.path.join(keep, base + "_out.png")])
            agree = len(ow) - sum(1 for f in flags if f[0] in ("DIFF", "EXTRA"))
            print("%s (p%d): scan %d words, output %d, %d output words read the same on the scan, "
                  "offset %+d,%+d px at %d dpi, %d flags" % (
                      fb["name"], fb["page"], len(sw), len(ow), agree, dx, dy, DPI, len(flags)))
            for kind, a, b, wd in flags:
                # page position at 300 dpi, in the scan's frame
                key = (fb["name"], kind, a, b, round((bx[0] + wd["cx"]) / K), round((bx[1] + wd["cy"]) / K))
                new = not any(same(k, key) for k in baseline)
                if new and have_bl:
                    # the output's own word there unchanged since the baseline:
                    # the flag is the engine's reading varying, not the page
                    now = layer_at(layer, fb["name"], key[4], key[5])
                    new = now is None or now != layer_at(snap, fb["name"], key[4], key[5])
                nnew += new
                allflags.append(key)
                print("   %s%-5s scan %-18r output %-18r at %d,%d" % (
                    "NEW " if new else "    ", kind, a, b, key[4], key[5]))
    if have_bl and "--write-baseline" not in sys.argv:
        # the output's own words against the accepted ones: exact, no engine
        names = {fb["name"] for fb in cfg.get("fig_boxes", [])}
        for name in sorted(names):
            for n, t, x, y in snap:
                if n == name and not any(m == n and u == t and abs(a - x) <= TOL and abs(b - y) <= TOL
                                         for m, u, a, b in layer):
                    nnew += 1
                    print("   NEW CHANGED %s: output word %r at %d,%d is now %r" % (
                        name, t, x, y, layer_at(layer, name, x, y)))
            for n, t, x, y in layer:
                if n == name and not any(m == n and u == t and abs(a - x) <= TOL and abs(b - y) <= TOL
                                         for m, u, a, b in snap):
                    nnew += 1
                    print("   NEW ADDED   %s: output word %r at %d,%d not in the baseline" % (name, t, x, y))
    if "--write-baseline" in sys.argv:
        with open(bl_path, "w", encoding="utf-8") as f:
            f.write("# figcheck.py accepted flags (box, kind, scan text, output text, x, y at 300 dpi); "
                    "each read on the page image.\n# LAYER rows: the output PDF's own words in each box "
                    "when the flags were accepted.\n")
            for k in sorted(set(allflags)):
                f.write("\t".join(map(str, k)) + "\n")
            for n, t, x, y in layer:
                f.write("\t".join(map(str, (n, "LAYER", t, "", x, y))) + "\n")
        print("baseline: %d flags written to %s" % (len(set(allflags)), bl_path))
        return
    print("%d flags, %d NEW (not in %s)" % (len(allflags), nnew, os.path.basename(bl_path)))
    sys.exit(1 if nnew else 0)


if __name__ == "__main__":
    main()
