#!/usr/bin/env python3
"""Pure checks of the OCR helpers (no OCR engine, no PDFs; < 1 s).

    python3 pim/tools/ocr/test_ocr_lib.py

Injections, OBSERVED (2026-12-07; each planted in a private copy of
ocr_lib.py / ocr_grep.py, then restored and compared with cmp):
  join_words always inserting a space       -> join_cjk
  semiglobal charging for a skipped prefix  -> semiglobal_substring, truth_locate
                                               (it becomes plain edit distance)
  ocr_lib.norm without NFKC                 -> norm_fullwidth
  ocr_grep.form keeping CJK-adjacent spaces -> grep_form
Each failed exactly the checks listed, nothing else.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import ocr_lib as L    # noqa: E402
import ocr_grep as G   # noqa: E402

fails = []


def check(name, ok):
    if not ok:
        fails.append(name)
    print(("ok   " if ok else "FAIL ") + name)


check("join_cjk", L.join_words(["データ", "構造", "VPIM", "では"]) == "データ構造 VPIM では")
check("join_ascii", L.join_words(["a", "40-bit", "ALU"]) == "a 40-bit ALU")
check("norm_fullwidth", L.norm("ＶＰＩＭ　の （Tag）") == "VPIMの(Tag)")
check("semiglobal_substring", L.semiglobal("40-bit", "a 40-bit ALU") == 0 and
      L.semiglobal("10-bit", "a 40-bit ALU") == 1)
check("edit", L.edit("kitten", "sitting") == 3)
t = L.Truth("The PU chip comprises five pipeline stages: an instruction decode")
check("truth_locate", t.line_distance(L.norm("comprises flve pipeline")) == 1)
check("cjk_fraction", L.cjk_fraction([(0, 0, 1, "データab", 0, 0)]) >= 0.6 and
      L.cjk_fraction([(0, 0, 1, "ALU", 0, 0)]) == 0.0)
check("grep_form", G.form("浮 動 小 数 点 ＦＰＰ") == "浮動小数点FPP")
print("test_ocr_lib: %s" % ("PASS" if not fails else "FAIL " + " ".join(fails)))
sys.exit(1 if fails else 0)
