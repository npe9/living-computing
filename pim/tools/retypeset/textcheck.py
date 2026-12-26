#!/usr/bin/env python3
"""Character check of a retypeset against the scan, through rtcheck's OCR.

    python3 pim/tools/retypeset/textcheck.py DOC [--write]

(From TR-0733's src/gen/textcheck.py, made generic.)  Run after
`rt.py check DOC`, which leaves DOC/check/lines_pN.tsv: each printed line as Vision read it on the scan and
on the output, paired.  The 96-ppi scan misreads (\u30d3/\u30d4, \u3001/\uff0c ...), so
the two never agree exactly; this check folds the confusions no 96-ppi
reading can settle (FOLD), then diffs every pair character by
character (difflib) and compares the differences with a baseline of the
standing ones (DOC/text_baseline.tsv, written with --write after the
pairs were reviewed).  A difference not in the baseline -- a character
dropped, added or changed in the transcription, a line lost -- is NEW and
fails (exit 1).  bandcheck.py checks where the ink is; this checks what
it says, which ink alone cannot see at 96 ppi (a kana dropped from a
justified line keeps both line ends and the cell rhythm).
"""
import csv
import difflib
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


# OCR confusions too fine for a 96-ppi scan (and for Vision on either
# side): folded before the diff, so they are never NEW
FOLD = str.maketrans({"プ": "ブ", "パ": "バ", "ピ": "ビ", "ペ": "ベ", "ポ": "ボ", "、": "，",
                      "，": "，", ",": "，", "．": "。", ".": "。", "一": "ー", "－": "ー",
                      "-": "ー", "“": '"', "”": '"', "•": "*", "・": "*", "（": "(",
                      "）": ")", "　": "", " ": "", "間": "問", "鳥": "島", "烏": "島",
                      # Latin l/I and bracket shapes (the memos, 2026-12-26)
                      "l": "I", "|": "I", "［": "[", "］": "]", "【": "[", "】": "]"})


def diffs(s, o):
    s, o = s.translate(FOLD), o.translate(FOLD)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s, o, autojunk=False).get_opcodes():
        if tag != "equal":
            out.append([tag, s[i1:i2], o[j1:j2]])
    return out


def load(checkdir):
    rows = []
    for f in sorted(glob.glob(os.path.join(checkdir, "lines_p*.tsv"))):
        p = int(re.search(r"lines_p(\d+)\.tsv$", f).group(1))
        for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
            if r["status"].startswith("NUMBER"):
                continue
            s, o = r.get("scan") or "", r.get("out") or ""
            rows.append((p, s, o))
    return rows


def main():
    sys.path.insert(0, HERE)
    import rt  # noqa: E402
    d, cfg = rt.load(sys.argv[1])
    checkdir = os.path.join(d, "check")
    BASE = os.path.join(d, "text_baseline.tsv")
    rows = load(checkdir)
    if "--write" in sys.argv:
        with open(BASE, "w", encoding="utf-8") as f:
            f.write("page\tscan\tdiffs\n")
            for p, s, o in rows:
                f.write("%d\t%s\t%s\n" % (p, s, json.dumps(diffs(s, o), ensure_ascii=False)))
        print("textcheck: baseline written, %d lines" % len(rows))
        return
    base = {}
    for r in csv.DictReader(open(BASE, encoding="utf-8"), delimiter="\t"):
        base.setdefault((int(r["page"]), r["scan"]), []).extend(
            tuple(d) for d in json.loads(r["diffs"]))
    new = 0
    for p, s, o in rows:
        known = base.get((p, s))
        for d in diffs(s, o):
            if known is None or tuple(d) not in known:
                new += 1
                print("p%d NEW %s %r -> %r | %s" % (p, d[0], d[1], d[2], (s or o)[:40]))
    print("textcheck: %d lines, %d NEW differences" % (len(rows), new))
    sys.exit(1 if new else 0)


if __name__ == "__main__":
    main()
