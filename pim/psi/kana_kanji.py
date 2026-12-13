#!/usr/bin/env python3
"""Pmacs's kana-kanji dictionary: SKK-JISYO, read as data (2026-12-12).

    python3 -I psi/kana_kanji.py stats     the counts and the sha256 of the
                                           dictionary file made (as in
                                           psi/skk_jisyo/README.md)
    python3 -I psi/kana_kanji.py check     those numbers against the README
    python3 -I psi/kana_kanji.py look KANA the line for a reading (KANA in
                                           hiragana, UTF-8)

SIMPOS's kana-kanji dictionary is lost: SIMPOS's conversion sits in the
keyboard handler (IPSJ 114007 §4), which is not held, and no dictionary
of it is held (pmacs.md §9.1).  The owner's decision of 2026-12-12: the
dictionary is SKK-JISYO (GPL), committed with its licence and source,
psi/skk_jisyo/ (README.md there: URL, commit, sha256, terms).  It is
OURS-SUBSTITUTE; the conversion that reads it is the Pmacs stand-in's
(psi/standin/kana_kanji_dictionary.esp, standard_editor.esp KANA-KANJI
CONVERSION), RECONSTRUCTED-FROM-MANUAL from IPSJ 114007 §4.

What is made (OURS, the converter's rules, applied to the two files as
they are, no entry edited by hand):
  - the okuri-nasi entries (SKK's own split, `;; okuri-nasi entries.`)
    whose reading is hiragana only (JIS row 0x24, and the long-vowel mark
    0x213c), of SKK-JISYO.M and SKK-JISYO.L;
  - each reading's candidates: M's first, in M's order, then L's that M
    lacks, in L's order (M is SKK's medium dictionary of common words, and
    its order puts 人工 before 人口 for じんこう as the museum video shows,
    simpos.wmv@112 `0. 人工 1. 人口 2. じんこう`; L alone puts 人口 first);
    SKK's annotations (after `;`) dropped; a candidate written as a Lisp
    form (`(concat ...)`) dropped; a candidate holding a code that no font
    of the window's ladder draws (psi/fonts/README.md: test_11, b_8_14,
    kanji_11) dropped, and counted, so no candidate can draw a box;
  - the reading itself is NOT put among the candidates here: the
    conversion offers it last (the video's `2. じんこう`);
  - the lines sorted by their reading's JIS codes (for the binary search
    of kana_kanji_dictionary.esp), each line in SKK's own form
    `reading /cand/cand/` with JIS codes: the reading, 0x2121 (the space),
    0x213f (`/`), each candidate and a 0x213f, then 0x000a;
  - the whole as a SIMPOS text file (16-bit words, psi/simpos_fs.py) at
    DICT_PATH, placed in a run by install(m) (as psi/kanji_font.py install
    places kanji_16.font): OURS path.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'skk_jisyo')
FILES = ('SKK-JISYO.M', 'SKK-JISYO.L')       # the search order (above)
DIR = '>sys>dictionary'                      # OURS
NAME = 'skk_jisyo.dic'                       # OURS
DICT_PATH = DIR + '>' + NAME
SPACE, SLASH, LF, CHOON = 0x2121, 0x213f, 0x000a, 0x213c

_LINES = None
_CODES = None
_STATS = {}


def _jis(b):
    """The JIS codes of EUC-JP bytes B, or None if B holds a code that is
    not a two-byte JIS X 0208 code (ASCII, half-width kana, JIS X 0212)."""
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if 0xa1 <= c <= 0xfe and i + 1 < len(b) and 0xa1 <= b[i + 1] <= 0xfe:
            out.append(((c & 0x7f) << 8) | (b[i + 1] & 0x7f))
            i += 2
        else:
            return None
    return out


def _okuri_nasi(path):
    """[(reading codes, [candidate bytes])] of the file's okuri-nasi part."""
    with open(path, 'rb') as f:
        lines = f.read().split(b'\n')
    start = lines.index(b';; okuri-nasi entries.') + 1
    out = []
    for line in lines[start:]:
        if not line or line.startswith(b';'):
            continue
        reading, _, rest = line.partition(b' ')
        r = _jis(reading)
        if not r or not all(0x2421 <= c <= 0x2473 or c == CHOON for c in r):
            continue
        cands = [c.split(b';')[0] for c in rest.strip(b'/').split(b'/')]
        out.append((tuple(r), cands))
    return out


def _drawable():
    import winfb
    import kanji11_font
    s = set(winfb.test_11().records)
    s |= set(kanji11_font.held_partner().records)
    s |= set(kanji11_font.font().records)
    return s


def lines():
    """[(reading codes, [candidate codes])], sorted by the reading."""
    global _LINES
    if _LINES is None:
        ok = _drawable()
        merged = {}
        lisp = undrawable = 0
        for name in FILES:
            for r, cands in _okuri_nasi(os.path.join(SRC, name)):
                have = merged.setdefault(r, [])
                for c in cands:
                    if c.startswith(b'('):
                        lisp += 1
                        continue
                    j = _jis(c)
                    if not j or not all(x in ok for x in j):
                        undrawable += 1
                        continue
                    if tuple(j) not in have:
                        have.append(tuple(j))
        _LINES = sorted((r, cs) for r, cs in merged.items() if cs)
        _STATS.update(readings=len(_LINES), lisp_dropped=lisp,
                      undrawable_dropped=undrawable,
                      candidates=sum(len(cs) for _, cs in _LINES))
    return _LINES


def codes():
    """The dictionary file's 16-bit words (the module docstring's form)."""
    global _CODES
    if _CODES is None:
        out = []
        for r, cs in lines():
            out += list(r) + [SPACE, SLASH]
            for c in cs:
                out += list(c) + [SLASH]
            out.append(LF)
        _CODES = out
    return _CODES


def stats():
    cs = codes()
    raw = b''.join(c.to_bytes(2, 'big') for c in cs)
    d = dict(_STATS)
    d.update(words=len(cs), sha256=hashlib.sha256(raw).hexdigest())
    for name in FILES:
        with open(os.path.join(SRC, name), 'rb') as f:
            d[name] = hashlib.sha256(f.read()).hexdigest()
    return d


def install(m):
    """Place the dictionary in machine M's file system as the text file
    DICT_PATH (version 1), making DIR if it is missing; -> the file.  OURS
    placement (the module docstring)."""
    import kl0 as K
    import kanji_font as KF
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')

    def find(d, name):
        return dict(KF._entries(m, d)).get(name)

    def add(d, name, node):
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), node]), m.get_slot(d, 'entries')))

    d = root
    path = ''
    for part in DIR.strip('>').split('>'):
        path += '>' + part
        nxt = find(d, part)
        if nxt is None:
            nxt = K.make_instance(m, 'simpos##directory')
            m.set_slot(nxt, 'name', K.Str(part))
            m.set_slot(nxt, 'full_name', K.Str(path))
            m.set_slot(nxt, 'entries', K.NIL)
            m.set_slot(nxt, 'parent', d)
            add(d, part, nxt)
        d = nxt
    f = find(d, NAME)
    if f is not None:
        return f
    cs = codes()
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(NAME))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', 2 * len(cs))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (DICT_PATH, 1)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(list(cs))
    m.set_slot(f, 'contents', s)
    add(d, NAME, f)
    return f


def _readme_numbers():
    import re
    with open(os.path.join(SRC, 'README.md'), encoding='utf-8') as f:
        text = f.read()
    return dict(re.findall(r'<!-- (\w+(?:[.-]\w+)*) --> `([^`]*)`', text))


def main(argv):
    sys.path.insert(0, HERE)
    if argv[:1] == ['stats']:
        for k, v in stats().items():
            print('%s %s' % (k, v))
        return 0
    if argv[:1] == ['check']:
        want = _readme_numbers()
        got = {k: str(v) for k, v in stats().items()}
        bad = [k for k in got if want.get(k) != got[k]]
        print('kana_kanji check: %s' % ('OK' if not bad else 'MISMATCH ' + ', '.join(
            '%s README %s made %s' % (k, want.get(k), got[k]) for k in bad)))
        return 1 if bad else 0
    if argv[:1] == ['look'] and len(argv) == 2:
        key = tuple(_jis(argv[1].encode('euc-jp')))
        for r, cs in lines():
            if r == key:
                print(' '.join(bytes(b for x in c for b in (x >> 8 | 0x80, x & 0xff | 0x80)
                                     ).decode('euc-jp') for c in cs))
                return 0
        print('not found')
        return 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
