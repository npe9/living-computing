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
import subprocess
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


def tesseract(png, lang, psm=3):
    """tesseract word TSV grouped into lines, in the Vision row format."""
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    r = subprocess.run(["tesseract", png, "-", "-l", lang, "--psm", str(psm), "tsv"],
                       capture_output=True, text=True, env=env, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("tesseract exit %d: %s" % (r.returncode, r.stderr.strip()[:200]))
    out = r.stdout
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
    for ws in lines.values():
        ws.sort()
        x0 = min(w[0] for w in ws); y0 = min(w[1] for w in ws)
        x1 = max(w[0] + w[2] for w in ws); y1 = max(w[1] + w[3] for w in ws)
        conf = sum(w[4] for w in ws) / len(ws) / 100.0
        text = join_words([w[5] for w in ws])
        rows.append((y0 / H, x0 / W, conf, text, (x1 - x0) / W, (y1 - y0) / H))
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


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
