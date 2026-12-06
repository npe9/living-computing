#!/usr/bin/env python3
"""The firmware's low KL1-B block: every held microinstruction that forms
a KL1-B address in 200..20f (F3 family (C), cell 202; ref/pu/readme/u3e.md
"U3e, F3 family (C), cell 202: the held search").

    python3 ref/pu/dcode_sites.py            the census, one line a site
    python3 ref/pu/dcode_sites.py --check    compare with the pin (PASS/FAIL)
    python3 ref/pu/dcode_sites.py --check --inject NAME

WHAT IS READ (all held words, pimm.MEkbn's KL1 WCS as asm/pu_store.py
loads it; the field names and immediates are rassy's, HELD-SOURCE, as
ref/pu/pu.py reads them):
  - the S2-bus immediate of SC2F 8-c, assembled and byte-rotated as rassy's
    sc2f/8 prints it (pu.sc2_imm_rassy, RULES['sc2_imm'] 'rassy');
  - the S1-bus immediate of SC1F 5 / 6 / 7 (EM1 / EM2 / EM3, pu.S1_IMM);
  - DSTF 4, which rassy names `pc` (the KL1-B program counter, R04).
A site is a word whose S2 immediate is in 200..20f.  For each: the S2
value, the S1 immediate on the same word (when SC1F is 5-7), and the
offsets (0, 1, 2) of the words from it that write pc.  The sum the next
word forms (xr + yr) is NOT computed here: the doc reads it word by word
with rassy (2107-2108 = 202, 201c-201d and 2025-2026 = 20c, 4c4a-4c4b =
201, 4d00-4d01 = 201).

What it backs (the doc's table): the firmware itself names a block of
KL1-B cells at 200..20c, and loads pc from it (0321 202, 05b9 205, 201b
200 (whether conditionally NOT decided), 201d / 2026 20c, 22cb 203, 409b / 46af / 472e / 482d 202, 4c4b /
4d01 201), and writes 202 as the boot goal's code (2107-2108) and 208
into a record (4dd7).  It does NOT say what instruction lies at any of
those cells: no held loader writes them (the doc's negative list).

PIN: SITES_PIN, measured 2026-12-06 (41 sites).

Injections, OBSERVED (`--check --inject NAME`; each FAILs, the pin
restored by the code, nothing written):
  no_rotate      the S2 immediate not rotated (v, not v ror 8k)
                 -> FAIL: 30 pinned sites missing, 0 extra (the 11
                    SC2F c sites, rotated by 0, stay)
  s1_imm_off     the S1 immediate not read
                 -> FAIL: 8 differ (201c 2025 209f 2107 4c4a 6c49 78b9
                    78d5: S1 None)
  pc_dstf_5      DSTF 5 read as pc instead of 4
                 -> FAIL: 13 differ (0320 05b8 1b3a 201a 201c 2025 22c9
                    409a 46ae 472d 482c 4c4a 4d00: the pc writes)
The pin also discriminates the census's own reading: a site moved or
lost by a change to pu.sc2_imm_rassy / pu.S1_IMM fails here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402
import pu_store  # noqa: E402
from mekbn import field  # noqa: E402

LO, HI = 0x200, 0x20f
DSTF_PC = 4                     # rassy's `pc` (4d01, 2026: DSTF 4)
INJECT = {'no_rotate': False, 's1_imm_off': False, 'pc_dstf_5': False}

# (word, S2 immediate, S1 immediate or None, offsets of the pc writes)
SITES_PIN = [
    (0x0320, 0x202, None, (1,)), (0x05b8, 0x205, None, (1,)),
    (0x1344, 0x200, None, ()), (0x1381, 0x200, None, ()),
    (0x1af0, 0x20a, None, ()), (0x1b03, 0x20a, None, ()),
    (0x1b39, 0x200, None, ()), (0x1b3a, 0x200, None, (2,)),
    (0x1b8f, 0x200, None, ()), (0x201a, 0x200, None, (1,)),
    (0x201c, 0x200, 0xc, (1,)), (0x2025, 0x200, 0xc, (1,)),
    (0x209f, 0x200, 0x4, ()), (0x2107, 0x200, 0x2, ()),
    (0x2244, 0x200, None, ()), (0x22c9, 0x203, None, (2,)),
    (0x409a, 0x202, None, (1,)), (0x4696, 0x200, None, ()),
    (0x46ae, 0x202, None, (1,)), (0x46d5, 0x200, None, ()),
    (0x4717, 0x200, None, ()), (0x472d, 0x202, None, (1,)),
    (0x482c, 0x202, None, (1,)), (0x4830, 0x200, None, ()),
    (0x4c4a, 0x200, 0x1, (1,)), (0x4cd9, 0x200, None, ()),
    (0x4d00, 0x200, None, (1,)), (0x4dd7, 0x208, None, ()),
    (0x6432, 0x200, None, ()), (0x6c46, 0x200, None, ()),
    (0x6c49, 0x200, 0x2f, ()), (0x6c5f, 0x200, None, ()),
    (0x6d8f, 0x200, None, ()), (0x6e0c, 0x200, None, ()),
    (0x7487, 0x200, None, ()), (0x74b9, 0x200, None, ()),
    (0x74d2, 0x200, None, ()), (0x74d8, 0x200, None, ()),
    (0x78b9, 0x200, 0x3d, ()), (0x78d5, 0x200, 0x3d, ()),
    (0x7d2f, 0x200, None, ()),
]


def s2_imm(x):
    sc2 = field(x, 'SC2F')
    if INJECT['no_rotate']:
        keep = PU.ror32
        PU.ror32 = lambda v, n: v        # injection only: no byte rotation
        try:
            return PU.sc2_imm_rassy(x, sc2)
        finally:
            PU.ror32 = keep
    return PU.sc2_imm_rassy(x, sc2)


def s1_imm(x):
    if INJECT['s1_imm_off']:
        return None
    sel = PU.S1_IMM.get(field(x, 'SC1F'))
    return field(x, sel) if sel else None


def sites():
    wcs = pu_store.stores().kl1_wcs
    pc = 5 if INJECT['pc_dstf_5'] else DSTF_PC
    out = []
    for a, x in enumerate(wcs):
        if not x:
            continue
        v = s2_imm(x)
        if v is None or not LO <= v <= HI:
            continue
        pcw = tuple(d for d in (0, 1, 2)
                    if a + d < len(wcs) and wcs[a + d] and field(wcs[a + d], 'DSTF') == pc)
        out.append((a, v, s1_imm(x), pcw))
    return out


def fmt(s):
    a, v, s1, pcw = s
    return '%04x S2 %03x S1 %-4s pc written at %s' % (
        a, v, '-' if s1 is None else '%x' % s1,
        ', '.join('%04x' % (a + d) for d in pcw) or '-')


def check():
    got = sites()
    pin = {s[0]: s for s in SITES_PIN}
    have = {s[0]: s for s in got}
    missing = sorted(set(pin) - set(have))
    extra = sorted(set(have) - set(pin))
    differ = sorted(a for a in set(pin) & set(have) if pin[a] != have[a])
    if not (missing or extra or differ):
        print('dcode_sites: PASS %d sites (KL1-B 200..20f formed by held words), pc written at %d'
              % (len(got), sum(1 for s in got if s[3])))
        return 0
    print('dcode_sites: FAIL %d pinned sites missing, %d extra, %d differ%s'
          % (len(missing), len(extra), len(differ),
             (' (' + ' '.join('%04x' % a for a in differ) + ')') if differ else ''))
    return 1


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        if name not in INJECT:
            print('no injection %s (%s)' % (name, ', '.join(INJECT)))
            return 2
        INJECT[name] = True
    if '--check' in argv:
        return check()
    for s in sites():
        print(fmt(s))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
