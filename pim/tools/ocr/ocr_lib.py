"""Shared pieces of the pim OCR reader (pim/tools/ocr/README.md).

Two INDEPENDENT engines read each page image, as in the Stretch method
(stretch/tools/README_vision.md, multi_read.py, tess_cache.py):

  - macOS Vision (vision_ocr.swift, usesLanguageCorrection OFF);
  - tesseract (LSTM, jpn / eng traineddata).

Both write the same TSV per page, one row per text line:

    y <TAB> x <TAB> confidence <TAB> text <TAB> w <TAB> h

y, x, w, h normalised to the full page, y from the top, rows sorted by
(y, x).  Where the two engines disagree a reader FLAGS it; nothing here
"fixes" a reading with a language model.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT = os.path.join(HERE, "vision_ocr.swift")


def main_checkout():
    """The repository's main working tree (not this agent worktree): the
    disk-only PDFs and the OCR output live there."""
    gd = subprocess.run(["git", "-C", HERE, "rev-parse", "--path-format=absolute",
                         "--git-common-dir"], capture_output=True, text=True,
                        check=True).stdout.strip()
    return os.path.dirname(gd)


def nonlocal_dir():
    return os.environ.get("PIM_OCR_PDFROOT") or os.path.join(
        main_checkout(), "pim", "docs", "nonlocal")


def ocr_root():
    """Gitignored output tree beside the PDFs.  A '.gitignore' holding '*'
    is put inside it, so it is ignored even before the committed rule
    (pim/docs/nonlocal/.gitignore '/ocr/') reaches the checkout."""
    d = os.environ.get("PIM_OCR_OUT") or os.path.join(nonlocal_dir(), "ocr")
    os.makedirs(d, exist_ok=True)
    gi = os.path.join(d, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as f:
            f.write("# OCR text of third-party PDFs: derived content, disk-only.\n*\n")
    return d


def vision_binary():
    """Compile vision_ocr.swift into <ocr_root>/bin when the source is newer."""
    b = os.path.join(ocr_root(), "bin", "vision_ocr")
    if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(SWIFT):
        os.makedirs(os.path.dirname(b), exist_ok=True)
        subprocess.run(["swiftc", "-O", "-o", b + ".tmp", SWIFT], check=True)
        os.replace(b + ".tmp", b)
    return b


# ---------------------------------------------------------------- render
def n_pages(pdf):
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    for ln in out.splitlines():
        if ln.startswith("Pages:"):
            return int(ln.split()[1])
    return 0


def render(pdf, first, last, dpi, outbase):
    """pdftoppm -gray; returns {page: png}."""
    subprocess.run(["pdftoppm", "-f", str(first), "-l", str(last), "-r", str(dpi),
                    "-gray", "-png", pdf, outbase], check=True,
                   stderr=subprocess.DEVNULL, timeout=600)
    d, b = os.path.split(outbase)
    got = {}
    for fn in os.listdir(d):
        m = re.match(re.escape(b) + r"-(\d+)\.png$", fn)
        if m:
            got[int(m.group(1))] = os.path.join(d, fn)
    return got


# ---------------------------------------------------------------- engines
def vision(pngs, langs, binary=None):
    """Run Vision once over several images; returns {png: [row]}."""
    binary = binary or vision_binary()
    r = subprocess.run([binary, "--lang", langs] + list(pngs),
                       capture_output=True, text=True, timeout=120 + 60 * len(pngs))
    if r.returncode != 0:          # never record a failed read as an empty page
        raise RuntimeError("vision_ocr exit %d: %s" % (r.returncode, r.stderr.strip()[:200]))
    out = r.stdout
    res = {p: [] for p in pngs}
    cur = pngs[0] if len(pngs) == 1 else None
    for ln in out.splitlines():
        if ln.startswith("#FILE "):
            cur = ln[6:]
            continue
        p = ln.split("\t")
        if cur is None or len(p) < 6:
            continue
        res[cur].append((float(p[0]), float(p[1]), float(p[2]), p[3],
                         float(p[4]), float(p[5])))
    return res


def tessdata_best():
    """tessdata_best models, fetched into the gitignored ocr/ tree (URL and
    sha256 in README.md); None when absent (then the system models)."""
    d = os.path.join(nonlocal_dir(), "ocr", "tessdata_best")
    return d if os.path.exists(os.path.join(d, "jpn.traineddata")) else None


def png_size(png):
    import struct
    with open(png, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def im_cmd():
    """ImageMagick 7 is 'magick'; ImageMagick 6 (Debian/Ubuntu) is 'convert'."""
    return "magick" if shutil.which("magick") else "convert"


def engine():
    """The facsimile checker's reader: $PIM_OCR_ENGINE ('vision' or
    'tesseract'), else Vision on macOS and tesseract elsewhere."""
    e = os.environ.get("PIM_OCR_ENGINE")
    if e and e not in ("vision", "tesseract"):
        raise ValueError("PIM_OCR_ENGINE must be vision or tesseract, not " + e)
    return e or ("vision" if sys.platform == "darwin" else "tesseract")


def read_pages(pngs, langs):
    """{png: [row]} by the chosen engine.  Tesseract joins text across a
    column gutter into one line, so its lines are split again at any gap
    wider than 1.25 line heights (the same rule for scan and render)."""
    if engine() == "vision":
        return vision(pngs, langs)
    lang = "+".join(dict.fromkeys({"en-US": "eng", "ja-JP": "jpn"}[x]
                                  for x in langs.split(",")))
    have = subprocess.run(["tesseract", "--list-langs"], capture_output=True,
                          text=True).stdout.split()
    lang = "+".join(x for x in lang.split("+") if x in have)
    return {p: tesseract(p, lang, psm=3, gapsplit=1.25) for p in pngs}


def magick(src, dst, ops):
    subprocess.run([im_cmd(), src] + ops + [dst], check=True, timeout=300,
                   stderr=subprocess.DEVNULL)
    return dst


def tesseract(png, lang, psm=3, tessdata=None, config=(), frame=None,
              gapsplit=None):
    """tesseract word TSV grouped into lines, in the Vision row format.
    tessdata: a --tessdata-dir (None = the installed models); config: extra
    -c settings; frame (x0, y0, w, h, W, H) maps a crop's pixels back to
    the full page's normalised coordinates."""
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    cmd = ["tesseract", png, "-", "-l", lang, "--psm", str(psm)]
    if tessdata:
        cmd += ["--tessdata-dir", tessdata]
    for c in config:
        cmd += ["-c", c]
    # TSV by variables, not the "tsv" config file: that file lives in the
    # installed tessdata/configs and is missing from a --tessdata-dir, where
    # tesseract then silently prints plain text (exit 0) instead.
    cmd += ["-c", "tessedit_create_tsv=1", "-c", "tessedit_create_txt=0"]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("tesseract exit %d: %s" % (r.returncode, r.stderr.strip()[:200]))
    out = r.stdout
    if not out.startswith("level\t"):
        raise RuntimeError("tesseract wrote no TSV: %s" % (r.stderr.strip() or out)[:200])
    lines = {}
    W = H = None
    for ln in out.splitlines()[1:]:
        p = ln.split("\t")
        if len(p) < 12:
            continue
        lvl = int(p[0])
        l, t, w, h = (int(v) for v in p[6:10])
        if lvl == 1:
            W, H = w, h
            continue
        if lvl != 5 or not p[11].strip():
            continue
        key = (int(p[2]), int(p[3]), int(p[4]))     # block, par, line
        lines.setdefault(key, []).append((l, t, w, h, float(p[10]), p[11]))
    rows = []
    if not W:
        return rows
    fx, fy, FW, FH = (frame[0], frame[1], frame[4], frame[5]) if frame else (0, 0, W, H)
    groups = []
    for ws in lines.values():
        ws.sort()
        if not gapsplit:
            groups.append(ws)
            continue
        hs = sorted(w[3] for w in ws)
        gap = gapsplit * hs[len(hs) * 3 // 4]
        cur = [ws[0]]
        for w in ws[1:]:
            if w[0] - (cur[-1][0] + cur[-1][2]) > gap:
                groups.append(cur)
                cur = []
            cur.append(w)
        groups.append(cur)
    for ws in groups:
        x0 = min(w[0] for w in ws); y0 = min(w[1] for w in ws)
        x1 = max(w[0] + w[2] for w in ws); y1 = max(w[1] + w[3] for w in ws)
        conf = sum(w[4] for w in ws) / len(ws) / 100.0
        text = join_words([w[5] for w in ws])
        rows.append(((fy + y0) / FH, (fx + x0) / FW, conf, text, (x1 - x0) / FW, (y1 - y0) / FH))
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def columns(rows, min_lines=5):
    """Two text columns from another engine's line boxes (as Stretch placed
    its crops from Vision's reading): the gap between lines that end left
    of the middle and lines that start right of it.  Returns the split x
    (normalised) or None for a one-column page."""
    left = [r for r in rows if r[1] + r[4] <= 0.53 and r[4] > 0.08]
    right = [r for r in rows if r[1] >= 0.47 and r[4] > 0.08]
    if len(left) < min_lines or len(right) < min_lines:
        return None
    lmax = sorted(r[1] + r[4] for r in left)[int(len(left) * 0.9) - 1]
    rmin = sorted(r[1] for r in right)[len(right) // 10]
    if rmin - lmax < 0.005:
        return None
    return (lmax + rmin) / 2


def tesseract_columns(png, split, td, **kw):
    """tesseract on each column crop alone (psm 4, one column), joined."""
    W, H = png_size(png)
    xs = int(split * W)
    rows = []
    for i, (x0, w) in enumerate(((0, xs), (xs, W - xs))):
        crop = magick(png, os.path.join(td, "col%d_%s" % (i, os.path.basename(png))),
                      ["-crop", "%dx%d+%d+0" % (w, H, x0), "+repage"])
        rows += tesseract(crop, psm=4, frame=(x0, 0, w, H, W, H), **kw)
        os.remove(crop)
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


NDL_DIR = "ndlocr"


def ndl_paths():
    """NDLOCR-Lite (National Diet Library, CC BY 4.0) unpacked under ocr/ndlocr
    with its own venv; see README.md.  None when not installed."""
    d = os.path.join(nonlocal_dir(), "ocr", NDL_DIR)
    src = os.path.join(d, "dl", "ndlocr-lite-master", "src")
    py = os.path.join(d, "venv", "bin", "python")
    return (py, src) if os.path.exists(os.path.join(src, "ocr.py")) and os.path.exists(py) else None


def ndl(pngs, td):
    """NDLOCR-Lite over several page images in one process; {png: [row]}."""
    py, src = ndl_paths()
    ind = os.path.join(td, "ndl_in"); outd = os.path.join(td, "ndl_out")
    for d in (ind, outd):
        os.makedirs(d, exist_ok=True)
    names = {}
    for i, p in enumerate(pngs):
        n = "i%04d.png" % i
        os.symlink(os.path.abspath(p), os.path.join(ind, n))
        names[n[:-4]] = p
    env = dict(os.environ, OMP_NUM_THREADS="1")
    r = subprocess.run([py, os.path.join(HERE, "ndl_run.py"), src,
                        "--sourcedir", ind, "--output", outd], cwd=src,
                       capture_output=True, text=True, env=env, timeout=300 + 60 * len(pngs))
    if r.returncode != 0:
        raise RuntimeError("ndlocr exit %d: %s" % (r.returncode, r.stderr.strip()[-300:]))
    res = {}
    import json
    for stem, p in names.items():
        jf = os.path.join(outd, stem + ".json")
        if not os.path.exists(jf):
            raise RuntimeError("ndlocr wrote no %s" % jf)
        d = json.load(open(jf))
        W, H = d["imginfo"]["img_width"], d["imginfo"]["img_height"]
        rows = []
        for block in d["contents"]:
            for c in block:
                t = (c.get("text") or "").replace("\t", " ")
                if not t.strip():
                    continue
                xs = [q[0] for q in c["boundingBox"]]; ys = [q[1] for q in c["boundingBox"]]
                rows.append((min(ys) / H, min(xs) / W, float(c.get("confidence", 0)), t,
                             (max(xs) - min(xs)) / W, (max(ys) - min(ys)) / H))
        rows.sort(key=lambda r: (r[0], r[1]))
        res[p] = rows
    import shutil
    shutil.rmtree(ind); shutil.rmtree(outd)
    return res


def join_words(ws):
    """tesseract's jpn model splits CJK runs into one 'word' per glyph;
    join without a space where both sides are CJK."""
    s = ""
    for w in ws:
        if s and not (is_cjk(s[-1]) and is_cjk(w[0])):
            s += " "
        s += w
    return s


# ---------------------------------------------------------------- text
def is_cjk(ch):
    o = ord(ch)
    return (0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x9FFF or
            0xF900 <= o <= 0xFAFF or 0xFF66 <= o <= 0xFF9F)


def cjk_fraction(rows):
    s = "".join(r[3] for r in rows)
    s = "".join(c for c in s if not c.isspace())
    return (sum(is_cjk(c) for c in s) / len(s)) if s else 0.0


def norm(s, drop=None):
    """Comparison/search form: NFKC (full-width to ASCII, half-width kana
    to full), all whitespace removed; `drop`, a regex, removes more."""
    s = re.sub(r"\s+", "", unicodedata.normalize("NFKC", s))
    return re.sub(drop, "", s) if drop else s


def write_tsv(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write("%.4f\t%.4f\t%.3f\t%s\t%.4f\t%.4f\n" % (r[0], r[1], r[2], r[3], r[4], r[5]))
    os.replace(tmp, path)


def read_tsv(path):
    rows = []
    with open(path) as f:
        for ln in f:
            p = ln.rstrip("\n").split("\t")
            if len(p) >= 4:
                rows.append((float(p[0]), float(p[1]), float(p[2]), p[3]) + tuple(
                    float(v) for v in p[4:6]))
    return rows


# ---------------------------------------------------------------- scoring
def pair(a, b):
    """Pair rows of two readings by box; returns [(ra, rb)]."""
    used = set()
    res = []
    for ra in a:
        ca = ra[0] + ra[5] / 2
        best = None
        for i, rb in enumerate(b):
            if i in used:
                continue
            cb = rb[0] + rb[5] / 2
            if abs(ca - cb) > max(ra[5], rb[5]) / 2:
                continue
            ov = min(ra[1] + ra[4], rb[1] + rb[4]) - max(ra[1], rb[1])
            if ov <= 0:
                continue
            if best is None or ov > best[0]:
                best = (ov, i)
        if best:
            used.add(best[1])
            res.append((ra, b[best[1]]))
    return res


def semiglobal(pat, txt):
    """Edit distance from pat to the best-matching substring of txt."""
    m = len(pat)
    prev = list(range(m + 1))
    best = m
    for c in txt:
        cur = [0]
        for j in range(1, m + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (pat[j - 1] != c)))
        best = min(best, cur[m])
        prev = cur
    return best


def edit(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


class Truth:
    """A truth string with a 3-gram index, for locating OCR lines in it."""

    def __init__(self, text, drop=None):
        self.drop = drop
        self.t = norm(text, drop)
        self.idx = {}
        for i in range(len(self.t) - 2):
            self.idx.setdefault(self.t[i:i + 3], []).append(i)

    def line_distance(self, line):
        """Best edit distance of a normalised line against the truth,
        over the top anchor candidates."""
        votes = {}
        for k in range(len(line) - 2):
            for pos in self.idx.get(line[k:k + 3], ())[:200]:
                votes[pos - k] = votes.get(pos - k, 0) + 1
        if not votes:
            return len(line)
        best = len(line)
        for s, _ in sorted(votes.items(), key=lambda kv: -kv[1])[:3]:
            a = max(0, s - 8); b = min(len(self.t), s + len(line) + 8)
            best = min(best, semiglobal(line, self.t[a:b]))
        return best


def score_lines(lines, truth, minlen=4):
    """(errors, chars) of OCR lines against a Truth; short lines skipped."""
    err = n = 0
    for ln in lines:
        s = norm(ln, truth.drop)
        if len(s) < minlen:
            continue
        err += min(truth.line_distance(s), len(s))
        n += len(s)
    return err, n
