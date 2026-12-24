#!/usr/bin/python3
"""fortran_ink_layout.py -- measure, FROM THE PAGE IMAGE, where the ink of
a printed card listing lies: one row per printed line, with the card
columns (1-80) that carry ink.  The output is the independent oracle
verify_fortran_decks.py checks a transcription against, so the
transcription's column placement and per-page card count are not checked
against the transcription itself.

Run with /usr/bin/python3 (it has numpy and PIL; the Homebrew python3
the suite uses has neither).  The suite does not run this file: its
output, decks/fortran/<deck>.ink.tsv, is committed.

    /usr/bin/python3 fortran_ink_layout.py --params ../decks/fortran/<deck>.ink_params.tsv
    /usr/bin/python3 fortran_ink_layout.py PDF PAGE --col1 X [--y0 Y] [--dark G] [--rot DEG]

The grid model is strap/listing_grid.py's: a character cell's left edge
is phase0 + skew*y + k*cpitch, fitted per page by the circular
concentration of glyph midpoints.  Column numbering needs one anchor:
--col1 gives the x (at the page's mid y) of a glyph known to be in
column 1 (the class letter T/B or the comment C), read in the ink.

A cell is "inked" when more than INK_MIN pixels of the cell's inner
area (TRIM of the pitch trimmed each side) are dark.  The mask is printed as an
80-character string, '#' inked and '.' blank.
"""
import subprocess, sys, os, tempfile, argparse
import numpy as np
from PIL import Image

INK_MIN = 8
DARK = 200   # grey level below which a pixel is ink (faint print is 130-200)
TRIM = 0.25  # fraction of the pitch trimmed from each side of a cell before counting ink


def render(pdf, page, rot, dark=DARK):
    d = tempfile.mkdtemp()
    out = os.path.join(d, 'p')
    subprocess.check_call(['pdftoppm', '-f', str(page), '-l', str(page),
                           '-r', '300', '-gray', '-png', pdf, out])
    f = [x for x in os.listdir(d) if x.endswith('.png')][0]
    im = Image.open(os.path.join(d, f)).convert('L')
    if rot:
        im = im.rotate(rot, expand=True, fillcolor=255)
    a = np.array(im) < dark
    for x in os.listdir(d):
        os.remove(os.path.join(d, x))
    os.rmdir(d)
    return a


def runs(v):
    out = []; s = None
    for i, x in enumerate(v):
        if x and s is None: s = i
        elif not x and s is not None: out.append((s, i)); s = None
    if s is not None: out.append((s, len(v)))
    return out


def lines(ink, x0, x1, y0, y1, split=False):
    """Text lines: row bands with ink, 10..60 px tall; close gaps < 4.
    With split (a listing whose lines touch): columns inked in more than
    90% of the rows (scan-edge bars) are left out of the row profile, and
    a band taller than 60 px is cut into lines at its emptiest rows, the
    number of lines set by the page's median line pitch."""
    sub = ink[y0:y1, x0:x1]
    if split:
        sub = sub[:, sub.mean(axis=0) <= 0.9]
    cnt = sub.sum(axis=1)
    prof = cnt > 1
    rs = runs(prof)
    merged = []
    for a, b in rs:
        if merged and a - merged[-1][1] < 4:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    if not split:
        return [(a + y0, b + y0) for a, b in merged if 10 <= b - a <= 60]
    out = []
    st = [a for a, b in merged if b - a <= 60]
    gaps = [v - u for u, v in zip(st, st[1:]) if v - u <= 70]
    lp = float(np.median(gaps)) if gaps else 43.0   # line pitch
    for a, b in merged:
        if b - a > 60:
            k = max(2, int(round((b - a + (lp - 32)) / lp)))
            cuts = [a]
            for j in range(1, k):
                c = a + (b - a) * j // k
                lo, hi = c - 10, c + 10
                cuts.append(lo + int(np.argmin(cnt[lo:hi])))
            cuts.append(b)
            out.extend(zip(cuts, cuts[1:]))
        else:
            out.append((a, b))
    return [(a + y0, b + y0) for a, b in out if 10 <= b - a <= 60]


def fit(ink, lns, x0, x1, lo, hi):
    pts = []
    for a, b in lns:
        cp = ink[a:b, x0:x1].sum(axis=0)
        for c, d in runs(cp > 0):
            if 3 <= d - c <= int(lo * 1.1):
                pts.append(((c + d) / 2.0 + x0, (a + b) / 2.0))
    pts = np.array(pts)
    xs, ys = pts[:, 0], pts[:, 1]
    best = None
    for p in np.arange(lo, hi, 0.01):
        for sk in np.arange(-0.012, 0.0121, 0.0005):
            th = 2 * np.pi * ((xs - sk * ys) % p) / p
            R = float(np.hypot(np.cos(th).mean(), np.sin(th).mean()))
            if best is None or R > best[0]:
                best = (R, p, sk)
    R, p, sk = best
    th = 2 * np.pi * ((xs - sk * ys) % p) / p
    ang = np.arctan2(np.sin(th).mean(), np.cos(th).mean()) % (2 * np.pi)
    mid = ang * p / (2 * np.pi)          # glyph-midpoint phase
    return dict(cpitch=p, skew=sk, R=R, n=len(pts), mid=mid)


def measure(pdf, page, col1, rot=0.0, dark=DARK, x0=150, x1=None,
            y0=150, y1=None, pitch=(25.0, 31.0), split=False):
    """(header, rows) for one page; rows are (line, y_top, y_bot, first,
    last, mask)."""
    ink = render(pdf, page, rot, dark)
    H, W = ink.shape
    x1 = x1 or W - 100; y1 = y1 or H - 150
    lns = lines(ink, x0, x1, y0, y1, split)
    g = fit(ink, lns, x0, x1, *pitch)
    p, sk = g['cpitch'], g['skew']
    ymid = (lns[0][0] + lns[-1][1]) / 2.0
    # snap the column-1 anchor onto the fitted glyph phase
    k = round((col1 - sk * ymid - g['mid']) / p)
    c1 = g['mid'] + k * p
    hdr = ('pdf=%s page=%d rot=%g dark=%d cpitch=%.3f skew=%.4f R=%.3f '
           'glyphs=%d col1_centre_at_y0=%.1f lines=%d'
           % (os.path.basename(pdf), page, rot, dark, p, sk, g['R'],
              g['n'], c1, len(lns)))
    rows = []
    for i, (ya, yb) in enumerate(lns, 1):
        ym = (ya + yb) / 2.0
        mask = []
        for col in range(1, 81):
            cx = c1 + sk * ym + (col - 1) * p
            l = int(round(cx - p / 2 + TRIM * p))
            r = int(round(cx + p / 2 - TRIM * p))
            if r <= 0 or l >= W:
                mask.append('.'); continue
            n = int(ink[ya:yb, max(l, 0):min(r, W)].sum())
            mask.append('#' if n > INK_MIN else '.')
        m = ''.join(mask)
        rows.append((i, ya, yb, m.find('#') + 1, m.rfind('#') + 1, m))
    return hdr, rows


def run_params(params, only=None):
    """Regenerate decks/fortran/<deck>.ink.tsv from the parameter table
    decks/fortran/<deck>.ink_params.tsv (deck, pdf, page, col1, y0, dark, rot
    [, pitch_lo, pitch_hi, x0, x1])."""
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, '..')
    by = {}
    for ln in open(params):
        if ln.startswith('#') or not ln.strip():
            continue
        f = ln.rstrip('\n').split('\t')
        deck, pdf, page, col1, y0, dark, rot = f[:7]
        # optional: pitch_lo pitch_hi x0 x1 (a listing printed at another
        # pitch, or with binder holes inside the default strip)
        ex = dict(pitch=(25.0, 31.0), x0=150, x1=None)
        if len(f) > 7:
            ex = dict(pitch=(float(f[7]), float(f[8])), x0=int(f[9]),
                      x1=None if f[10] == '-' else int(f[10]))
        if len(f) > 11:   # optional 12th column: 'split' for touching lines
            ex['split'] = f[11] == 'split'
        by.setdefault(deck, []).append((pdf, int(page), float(col1), int(y0),
                                        int(dark), float(rot), ex))
    for deck, pages in by.items():
        if only and deck != only:
            continue
        out = os.path.join(os.path.dirname(os.path.abspath(params)), deck + '.ink.tsv')
        with open(out, 'w') as f:
            f.write('# %s: ink layout measured by tests/fortran_ink_layout.py '
                    '(generated; do not edit)\n' % deck)
            f.write('# page\tline\ty_top\ty_bot\tfirst\tlast\tmask\n')
            for pdf, page, col1, y0, dark, rot, ex in pages:
                hdr, rows = measure(os.path.join(root, pdf), page, col1,
                                    rot=rot, dark=dark, y0=y0, **ex)
                f.write('# ' + hdr + '\n')
                for r in rows:
                    f.write('%d\t%d\t%d\t%d\t%d\t%d\t%s\n' % ((page,) + r))
        print('wrote', out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf', nargs='?'); ap.add_argument('page', type=int, nargs='?')
    ap.add_argument('--params', help='regenerate every deck in this table')
    ap.add_argument('--deck', help='with --params: only this deck')
    ap.add_argument('--rot', type=float, default=0)
    ap.add_argument('--y0', type=int, default=150)
    ap.add_argument('--col1', type=float, default=None)
    ap.add_argument('--dark', type=int, default=DARK)
    a = ap.parse_args()
    if a.params:
        run_params(a.params, a.deck)
        return
    hdr, rows = measure(a.pdf, a.page, a.col1, rot=a.rot, dark=a.dark, y0=a.y0)
    print('# ' + hdr)
    print('# line\ty_top\ty_bot\tfirst\tlast\tmask')
    for r in rows:
        print('%d\t%d\t%d\t%d\t%d\t%s' % r)


if __name__ == '__main__':
    main()
