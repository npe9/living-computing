#!/usr/bin/env python3
"""Search the OCR readings of the held PDFs (pim/tools/ocr/README.md).

    python3 pim/tools/ocr_grep.py PATTERN [-i] [-F] [--engine vis|tes|ndl|all]
                                  [--path REGEX] [--max N] [--agreed]

Prints one line per matching OCR line:

    lit/trtm/tm0862.pdf p.3 [vis*] y=0.412  PU has capability to ...

[vis] / [tes] / [ndl] says which engine read the line (macOS Vision,
tesseract, NDLOCR-Lite); a * marks a page where at least TWO engines
have a matching line (independent readings agree the pattern is there;
--agreed prints only those).  A match by one engine only is a lead to
check on the page image, not a reading.  For a character-level vote on
one page, `ocr/ocr_vote.py PDF PAGE`.

Matching is per OCR line, as a Python regex, on a normalised form: NFKC
(full-width letters and digits become ASCII, half-width kana full) and
whitespace next to a CJK character removed (tesseract's jpn model spaces
glyphs apart).  The pattern is normalised the same way.  A phrase broken
across two lines is not found; search for a shorter part of it.

The readings live in the main checkout's pim/docs/nonlocal/ocr/ (gitignored;
derived from third-party documents).  PIM_OCR_OUT overrides the location.
"""
import argparse
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr"))
import ocr_lib as L   # noqa: E402

CJK_WS = re.compile(r"(?<=[぀-ヿ㐀-鿿豈-﫿])\s+|\s+(?=[぀-ヿ㐀-鿿豈-﫿])")


def form(s):
    return CJK_WS.sub("", unicodedata.normalize("NFKC", s))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("pattern")
    ap.add_argument("-i", action="store_true", help="ignore case")
    ap.add_argument("-F", action="store_true", help="fixed string, not a regex")
    ap.add_argument("--engine", choices=["vis", "tes", "ndl", "all", "both"], default="all")
    ap.add_argument("--path", help="only PDFs whose path matches this regex")
    ap.add_argument("--max", type=int, default=500, help="stop after N lines")
    ap.add_argument("--agreed", action="store_true", help="only pages where >= 2 engines match")
    a = ap.parse_args()
    pat = form(a.pattern)
    rx = re.compile(re.escape(pat) if a.F else pat, re.I if a.i else 0)
    root = os.environ.get("PIM_OCR_OUT") or os.path.join(L.nonlocal_dir(), "ocr")
    if not os.path.isdir(root):
        sys.exit("no OCR output at %s" % root)
    engines = ["vis", "tes", "ndl"] if a.engine in ("all", "both") else [a.engine]
    n = 0
    for dp, dn, fn in os.walk(root):
        dn.sort()
        rel = os.path.relpath(dp, root) + ".pdf"
        if a.path and not re.search(a.path, rel):
            continue
        pages = sorted({f[1:5] for f in fn if re.match(r"p\d{4}\.(vis|tes|ndl)\.tsv$", f)})
        for pg in pages:
            hits = {}
            for e in engines:
                f = os.path.join(dp, "p%s.%s.tsv" % (pg, e))
                if not os.path.exists(f):
                    continue
                for r in L.read_tsv(f):
                    if rx.search(form(r[3])):
                        hits.setdefault(e, []).append(r)
            both = len(hits) >= 2
            if a.agreed and not both:
                continue
            for e in engines:
                for r in hits.get(e, []):
                    tag = e + ("*" if both else "")
                    print("%s p.%d [%s] y=%.3f  %s" % (rel, int(pg), tag, r[0], r[3]))
                    n += 1
                    if n >= a.max:
                        print("... stopped at --max %d" % a.max)
                        return


if __name__ == "__main__":
    main()
