#!/usr/bin/env python3
"""Per-character 2-of-3 vote between the three OCR readings of a page.

    python3 pim/tools/ocr/ocr_vote.py PDF-REL PAGE      # e.g. lit/trtm/tm0862.pdf 3
    python3 pim/tools/ocr/ocr_vote.py --summary [PATH-REGEX]   # decided share, all pages

Prints the page line by line in the pivot engine's reading order, each
character either DECIDED (at least two engines read it there) or
DISPUTED, shown as [pivot|other|other] ('_' = that engine has nothing
there).  A summary line gives the share of decided characters.

How: for each pivot line, each other engine's lines on the same text line
(vertical overlap at least half a line height, any horizontal overlap)
are joined in x order, since engines split lines and columns
differently; the pivot line is aligned character by character to the
best-matching stretch of that text (semi-global edit-distance alignment,
NFKC, whitespace removed), and for every pivot character the three
candidates are compared.  If two agree, that character is decided (it may be the
others' character, outvoting the pivot).  Characters only the others
have (insertions relative to the pivot) are decided and inserted when
both others insert the same character at the same place, else dropped.
A pivot line with no overlapping line in either other engine is all
disputed.  Text only the other engines read (lines the pivot missed) is
not voted on; ocr_grep.py still searches it.

This is a vote between readings, never a correction: nothing is
predicted, every output character was read by an engine.  The pivot is
NDLOCR on a Japanese page and Vision on an English one (the best single
engine for each, README.md "Round 2").
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ocr_lib as L   # noqa: E402


def align(a, b):
    """Semi-global alignment: all of a against the best-matching stretch of b
    (b's text before and after that stretch is free, since b may hold
    neighbouring lines the other engine joined to this one).  Returns, for
    each index of a, the character of b aligned to it ('' = gap), and for
    each gap position 0..len(a) the characters of b inserted there (inside
    the stretch only)."""
    n, m = len(a), len(b)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for i in range(1, n + 1):
        ai = a[i - 1]
        Di, Dp = D[i], D[i - 1]
        for j in range(1, m + 1):
            Di[j] = min(Dp[j] + 1, Di[j - 1] + 1, Dp[j - 1] + (ai != b[j - 1]))
    sub = [""] * n
    ins = [""] * (n + 1)
    j = min(range(m + 1), key=lambda k: (D[n][k], -k))
    i = n
    while i > 0:
        if j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            sub[i - 1] = b[j - 1]; i -= 1; j -= 1
        elif D[i][j] == D[i - 1][j] + 1:
            i -= 1
        else:
            ins[i] = b[j - 1] + ins[i]; j -= 1
    return sub, ins


def overlapping(r, rows):
    """The other engine's lines on the same text line as r (vertical overlap
    at least half the smaller height, any horizontal overlap), in x order,
    joined: engines split lines and columns differently."""
    got = []
    for o in rows:
        v = min(r[0] + r[5], o[0] + o[5]) - max(r[0], o[0])
        h = min(r[1] + r[4], o[1] + o[4]) - max(r[1], o[1])
        if v >= 0.5 * min(r[5], o[5]) and h > 0:
            got.append(o)
    got.sort(key=lambda o: o[1])
    return got


def vote_line(p, o1, o2):
    """p, o1, o2: normalised strings (o1/o2 may be None = no paired line).
    Returns [(char, decided, (p, o1, o2))]."""
    s1, i1 = align(p, o1) if o1 is not None else ([""] * len(p), [""] * (len(p) + 1))
    s2, i2 = align(p, o2) if o2 is not None else ([""] * len(p), [""] * (len(p) + 1))
    out = []
    for k in range(len(p) + 1):
        if i1[k] and i1[k] == i2[k]:
            for c in i1[k]:
                out.append((c, True, ("", c, c)))
        if k == len(p):
            break
        c0, c1, c2 = p[k], s1[k], s2[k]
        if c0 == c1 or c0 == c2:
            out.append((c0, True, (c0, c1, c2)))
        elif c1 and c1 == c2:
            out.append((c1, True, (c0, c1, c2)))
        else:
            out.append((c0, False, (c0, c1, c2)))
    return out


def vote_page(pivot, other1, other2, drop=None):
    """Rows of three readings -> [(pivot row, [(char, decided, cands)])]."""
    res = []
    for r in pivot:
        p = L.norm(r[3], drop)
        os1, os2 = overlapping(r, other1), overlapping(r, other2)
        o1 = "".join(L.norm(o[3], drop) for o in os1) if os1 else None
        o2 = "".join(L.norm(o[3], drop) for o in os2) if os2 else None
        res.append((r, vote_line(p, o1, o2)))
    return res


def render(voted):
    s = ""
    for c, ok, cands in voted:
        s += c if ok else "[%s]" % "|".join(x or "_" for x in cands)
    return s


# Pivot per page language (Vision's choice in meta.json), from the
# measurement (README.md "Round 2"): NDLOCR on Japanese, Vision on English.
# The disputed-character display order follows: [pivot|other|other].
PIVOT = {"ja": ("ndl", "vis", "tes"), "en": ("vis", "ndl", "tes")}


def page_lang(d, page):
    mp_ = os.path.join(d, "meta.json")
    if os.path.exists(mp_):
        import json
        m = json.load(open(mp_))
        return (m.get("pages", {}).get(str(page), {}).get("lang")
                or m.get("lang", {}).get(str(page)) or "ja")
    return "ja"


def vote_file(d, page):
    """(lang, voted lines) for one page with three readings, else None."""
    f = lambda e: os.path.join(d, "p%04d.%s.tsv" % (page, e))   # noqa: E731
    if not all(os.path.exists(f(e)) for e in ("ndl", "vis", "tes")):
        return None
    rows = {e: L.read_tsv(f(e)) for e in ("ndl", "vis", "tes")}
    lang = page_lang(d, page)
    order = PIVOT[lang]
    return lang, vote_page(rows[order[0]], rows[order[1]], rows[order[2]])


def summary(root, only):
    """Share of decided characters over every page with three readings."""
    import re
    tot = {"ja": [0, 0, 0], "en": [0, 0, 0]}     # pages, decided, chars
    for dp, dn, fn in os.walk(root):
        dn.sort()
        rel = os.path.relpath(dp, root) + ".pdf"
        if only and not re.search(only, rel):
            continue
        for f in sorted(fn):
            m = re.match(r"p(\d{4})\.ndl\.tsv$", f)
            if not m:
                continue
            got = vote_file(dp, int(m.group(1)))
            if not got:
                continue
            lang, voted = got
            T = tot[lang]
            T[0] += 1
            for _, v in voted:
                T[1] += sum(1 for x in v if x[1]); T[2] += len(v)
    for lang, (pg, dec, n) in tot.items():
        if n:
            print("%s pages %5d  characters %8d  decided %5.1f%%  disputed %5.1f%%  (pivot %s)" % (
                lang, pg, n, 100.0 * dec / n, 100.0 * (n - dec) / n, PIVOT[lang][0]))


def main():
    root = os.environ.get("PIM_OCR_OUT") or os.path.join(L.nonlocal_dir(), "ocr")
    if len(sys.argv) >= 2 and sys.argv[1] == "--summary":
        return summary(root, sys.argv[2] if len(sys.argv) > 2 else None)
    if len(sys.argv) != 3:
        sys.exit(__doc__.split("\n\n")[1])
    rel, page = sys.argv[1], int(sys.argv[2])
    d = os.path.join(root, rel[:-4])
    got = vote_file(d, page)
    if not got:
        sys.exit("%s p.%d lacks one of the three readings (ndl, vis, tes)" % (rel, page))
    lang, voted = got
    order = PIVOT[lang]
    dec = tot = 0
    for r, v in voted:
        print("%.3f  %s" % (r[0], render(v)))
        dec += sum(1 for x in v if x[1]); tot += len(v)
    print("# decided %d of %d characters (%.1f%%); %s page: pivot %s, others %s, %s" % (
        (dec, tot, 100.0 * dec / tot if tot else 0, lang) + order))


if __name__ == "__main__":
    main()
