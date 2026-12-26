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

An output line rtcheck left unpaired (EXTRA: Vision read two columns'
lines on the scan as one) is diffed against the stretch of a scan reading
it aligns with (scan_part); before 2026-12-26 it was diffed against
nothing, i.e. only against the output's own earlier reading (62 of
TM-1022's lines).  The output side of every pair is the stretch of the
PDF's text layer aligned with Vision's reading of the output, so the
baseline holds only the scan's misreadings.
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


def scan_part(o, scans):
    """The part of a scan reading an unpaired output line was read in.

    rtcheck pairs one output line per scan reading; where Vision read two
    columns' lines on the scan as one, the second output line is EXTRA
    (no scan text), and diffing it against nothing only compares the output
    with its own earlier reading.  Find the scan reading that holds it and
    cut the stretch aligned with it; None if no reading holds it (3/4 of
    its characters in order, one run of a third).
    """
    fo = o.translate(FOLD)
    best = None
    for s in scans:
        fs = s.translate(FOLD)
        bl = [m for m in difflib.SequenceMatcher(None, fs, fo, autojunk=False).get_matching_blocks() if m.size]
        got = sum(m.size for m in bl)
        # three quarters of the line found, in order, with one run of a
        # third of it: common kana alone (の, を) align with any reading
        if (bl and got * 4 >= len(fo) * 3 and max(m.size for m in bl) * 3 >= len(fo)
                and (best is None or got > best[0])):
            a0 = max(0, bl[0].a - bl[0].b)
            a1 = min(len(s), bl[-1].a + bl[-1].size + (len(fo) - bl[-1].b - bl[-1].size))
            best = (got, s[a0:a1])
    return best[1] if best else None


def load(checkdir, held=None, layer=None):
    """held(page) -> the held OCR readings of that scan page (NDL, tesseract);
    layer(page) -> the output PDF's text-layer lines for that scan page."""
    rows = []
    for f in sorted(glob.glob(os.path.join(checkdir, "lines_p*.tsv"))):
        p = int(re.search(r"lines_p(\d+)\.tsv$", f).group(1))
        # rtcheck writes these bare (no quoting): a scan line starting with '"'
        # swallowed the rest of the page when read with csv quoting (TR-0742 p10)
        rs = list(csv.DictReader(open(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
        scans = [r["scan"] for r in rs if r.get("scan")]
        for r in rs:
            if r["status"].startswith("NUMBER"):
                continue
            s, o = r.get("scan") or "", r.get("out") or ""
            # the output side from the PDF's own text layer, which is exact:
            # Vision's reading of the output drops characters too (it read
            # TM-1022's "ジャンプ命令は" as "命は"), and a misreading kept in the
            # baseline hides the same fault planted there (2026-12-26)
            if o and layer:
                o = scan_part(o, layer(p)) or o
            if not s and len(o) >= 4:
                # Vision's own reading first; where Vision read nothing on
                # the scan (TM-1022 p.2's left column), the held NDL and
                # tesseract readings of the same scan page
                s = scan_part(o, scans) or (held and scan_part(o, held(p))) or ""
            rows.append((p, s, o))
    return rows


def main():
    sys.path.insert(0, HERE)
    import rt  # noqa: E402
    d, cfg = rt.load(sys.argv[1])
    checkdir = os.path.join(d, "check")
    BASE = os.path.join(d, "text_baseline.tsv")
    import ocrvote  # noqa: E402
    ocrvote.OCR = os.path.join(rt.ocr_lib.nonlocal_dir(), "ocr", os.path.dirname(cfg["scan"]))
    name = os.path.splitext(os.path.basename(cfg["scan"]))[0]
    pmap = dict((int(k), int(v)) for k, v in (x.split("=") for x in cfg.get("page_map", "").split(",") if x))
    pdf = os.path.join(d, cfg["output"])

    def held(p):  # lines_pN is numbered by scan page
        return [r[4] for e in ("ndl", "tes") for r in ocrvote.scan_lines(name, p, e)]

    def layer(p):
        return [ocrvote.norm(r[4]) for r in ocrvote.out_lines(pdf, pmap.get(p, p))]
    rows = load(checkdir, held, layer)
    if "--write" in sys.argv:
        # csv quoting: a scan line that starts with '"' (Vision) swallowed the
        # rows after it when written bare, and the reader then crashed (TM-1159)
        with open(BASE, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["page", "scan", "diffs"])
            for p, s, o in rows:
                w.writerow([p, s, json.dumps(diffs(s, o), ensure_ascii=False)])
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
