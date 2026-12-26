#!/usr/bin/env python3
"""Where do two independent readings of the scan agree against the transcription?

    python3 pim/tools/retypeset/ocrvote.py DOC [--all]

The transcription is read from the retypeset PDF's own text layer
(pdftotext -bbox-layout), one entry per printed line.  The scan readings
are the held OCR pages beside the scan, pim/docs/nonlocal/ocr/lit/trtm/
<doc>/p000N.{vis,ndl,tes}.tsv (Apple Vision, NDL OCR, tesseract; columns
y x conf text w h, normalised to the page).  Each output line is matched,
per engine, to the reading whose box overlaps it (scan placement: 562.5 bp
normalised to the A4 page, which the output page matches) and whose text is most like it.

For every character edit from the transcription to a reading, the edit
is printed when at least two engines make the same edit at the same
place: two OCR engines rarely misread a glyph the same way, so this is
where the transcription most likely differs from the print (a dropped
kana, a changed digit).  It is a triage list, not a verdict: look at the
scan for each.  --all also prints the lines no engine reading matched.

Edits listed in DOC/ocrvote_allow.tsv (page, transcription line text,
reason) are reviewed readings and are not printed.  Exit 1 if any edit
is printed.  Written for the six cloud memos; works for any document
whose scan has held OCR pages.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PW, PH = 595.276, 841.89
ENGINES = ("vis", "ndl", "tes")
NORM = str.maketrans({"，": ",", "、": ",", "．": ".", "（": "(", "）": ")", "：": ":", "；": ";",
                      "［": "[", "］": "]", "　": "", " ": "", "−": "-", "―": "-", "‐": "-", "－": "-",
                      "”": '"', "“": '"', "’": "'", "‘": "'", "×": "x", "〜": "~", "～": "~",
                      "／": "/", "＝": "=", "＋": "+", "＊": "*", "『": "「", "』": "」"})


def norm(s):
    s = s.translate(NORM).translate(LIG) if "LIG" in globals() else s.translate(NORM)
    s = "".join(chr(ord(c) - 0xFEE0) if "！" <= c <= "～" else c for c in s)
    return s


def out_lines(pdf, page):
    x = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(page), "-l", str(page), pdf, "-"],
                       capture_output=True, text=True, check=True).stdout
    x = re.sub(r"<!DOCTYPE[^>]*>", "", x)
    x = x.replace('xmlns="http://www.w3.org/1999/xhtml"', "")
    # a font slot with no Unicode mapping comes out as a C0 control (TM-0857/0858:
    # ESC), which is not XML: keep the word, as U+FFFD
    x = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "\ufffd", x)
    root = ET.fromstring(x)
    out = []
    for ln in root.iter("line"):
        words = [w.text or "" for w in ln.iter("word")]
        t = "".join(words) if any(ord(c) > 0x2000 for c in "".join(words)) else " ".join(words)
        y0, y1 = float(ln.get("yMin")), float(ln.get("yMax"))
        x0, x1 = float(ln.get("xMin")), float(ln.get("xMax"))
        # the held readings are normalised to the scan PDF's A4 page, which
        # the output page matches (rt.py draws the scan at the same place)
        out.append((x0 / PW, y0 / PH, x1 / PW, y1 / PH, t))
    return out


def scan_lines(doc, page, eng):
    f = os.path.join(OCR, doc, "p%04d.%s.tsv" % (page, eng))
    if not os.path.exists(f):
        return []
    out = []
    for ln in open(f, encoding="utf-8"):
        c = ln.rstrip("\n").split("\t")
        if len(c) < 6:
            continue
        y, x, w, h = float(c[0]), float(c[1]), float(c[4]), float(c[5])
        out.append((x, y, x + w, y + h, c[3]))
    return out


def match(o, cands):
    best, bs = None, 0.3
    for c in cands:
        ov = min(o[3], c[3]) - max(o[1], c[1])
        if ov < 0.3 * min(o[3] - o[1], c[3] - c[1]):
            continue
        if min(o[2], c[2]) - max(o[0], c[0]) <= 0:
            continue
        r = difflib.SequenceMatcher(None, norm(o[4]), norm(c[4]), autojunk=False).ratio()
        if r > bs:
            best, bs = c, r
    return best


# glyph pairs the engines confuse at 96 ppi (seen on TR-0733 and the
# memos); an edit made only of these is not counted.  Digit for digit is
# never folded.
FOLD = [set(p) for p in ("こと", "バパ", "ブプ", "ベペ", "ボポ", "ビピ", "テチ", "にK", "ごど",
                         "]}", "Il|", "O0", "ロ口", "カ力", "エ工", "ニ二", "ー-一–", "へヘ", "ぺペ", "べベ", "•・",
                         '*"', "→-", "場揚", "域城")]
LIG = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


def folded(a, b):
    if len(a) != len(b) or not a:
        return False
    return all(x == y or any(x in f and y in f for f in FOLD) for x, y in zip(a, b))


def edits(t, r):
    sm = difflib.SequenceMatcher(None, t, r, autojunk=False)
    return set((i1, i2, r[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")


def cfg_of(rt, doc):
    return rt.load(doc)[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("doc")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    import rt  # noqa: E402
    global OCR
    OCR = os.path.join(rt.ocr_lib.nonlocal_dir(), "ocr", os.path.dirname(cfg_of(rt, a.doc)["scan"]))
    d, cfg = rt.load(a.doc)
    name = os.path.splitext(os.path.basename(cfg["scan"]))[0]
    pdf = os.path.join(d, cfg["output"])
    pmap = dict((int(k), int(v)) for k, v in (x.split("=") for x in cfg.get("page_map", "").split(",") if x))
    npages = int(subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
    allow = set()
    af = os.path.join(d, "ocrvote_allow.tsv")
    if os.path.exists(af):
        for ln in open(af, encoding="utf-8"):
            f = ln.rstrip("\n").split("\t")
            if len(f) >= 2 and f[0].isdigit():
                allow.add((int(f[0]), f[1]))
    flagged = lines = unmatched = 0
    for sp in range(1, 20):
        op = pmap.get(sp, sp)
        if op > npages or not os.path.exists(os.path.join(OCR, name, "p%04d.vis.tsv" % sp)):
            continue
        reads = {e: scan_lines(name, sp, e) for e in ENGINES}
        ol = out_lines(pdf, op)
        nums = set(norm(o[4]) for o in ol if re.fullmatch(r"[0-9.]+", norm(o[4])))
        for o in ol:
            t = norm(o[4])
            if len(t) < 2:
                continue
            lines += 1
            ms = {e: match(o, reads[e]) for e in ENGINES}
            got = {e: norm(m[4]) for e, m in ms.items() if m}
            if not got:
                unmatched += 1
                if a.all:
                    print("p%d UNMATCHED  %s" % (sp, o[4]))
                continue
            es = {e: edits(t, r) for e, r in got.items()}
            votes = {}
            for e, s in es.items():
                for ed in s:
                    votes.setdefault(ed, []).append(e)
            # long one-sided runs are the text layer joining two columns'
            # lines or splitting a heading from its number; bandcheck sees
            # whole lines
            # a section number the text layer put on its own line
            agreed0 = [(ed, v) for ed, v in votes.items()
                       if not (ed[0] == ed[1] == 0 and re.fullmatch(r"[0-9.]+", ed[2]) and ed[2] in nums)]
            agreed = sorted((ed, v) for ed, v in agreed0 if len(v) >= 2
                            and not folded(t[ed[0]:ed[1]], ed[2])
                            and not ((ed[1] - ed[0] == 0 or not ed[2]) and max(ed[1] - ed[0], len(ed[2])) >= 4))
            if not agreed or (sp, o[4]) in allow:
                continue
            flagged += 1
            desc = " ".join("[%s>%s %s]" % (t[i1:i2] or "_", r or "_", "+".join(v)) for (i1, i2, r), v in agreed)
            print("p%d %s  | %s" % (sp, desc, o[4]))
    print("ocrvote %s: %d lines, %d with edits two engines agree on, %d unmatched" % (name, lines, flagged, unmatched))
    sys.exit(1 if flagged else 0)


if __name__ == "__main__":
    main()
