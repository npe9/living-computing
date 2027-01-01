#!/usr/bin/env python3
"""sysidat decoded: the PSI-III's KL0 decode table (F6 / U5 of
docs/pu_fast_plan.md, step 1).

Source: PMPSI.DIR/sysidat in docs/nonlocal/psdpim.tar.Z (third-party,
read in memory by asm/psdpim.py; never copied into git, and neither is
any dump of it: --table prints at run time, --check pins counts and a
digest).  1,040 64-bit words after a 256-byte header (load 0x6800,
count 0x410, entry 0x5000; docs/psi_microword.md 4, 4.4).

WHAT IS DECIDED, AND ON WHAT

1. The packing (MEASURED, HELD-SOURCE comparison).  sysidat 0..0x1ff is
   word for word the class 0/1 half of the decode table in
   PMPSI.DIR/pimm.MEkbn (the Pseudo PIM/m firmware, whose classes 2/3
   ref/pu runs): with that table's entry ((v1, t1), (v2, t2)),
       sysidat[i] = (v1 & 0xffff) << 48 | t2 << 32 | v2
   in 496 of 512 entries (the 57 empty ones included).  v1's high half
   (0x4a01 in every populated entry) and t1 (0) are not in sysidat; bits
   47-40 are zero in every word.  So sysidat is the 56-bit nano-code
   setup.nano() already reads for KL1, (v1 & 0xffff) << 40 | t2 << 32 |
   v2, stored with 8 zero bits between the high 16 and the low 40:
   NANO56(w) = (w >> 48) << 40 | w & (2**40 - 1).  Fig. 3-22 (thesis
   p.127) is laid right-aligned on that, as setup.NANO (ACF 49-47 ...
   MAF 9-0): the same reading for both tables, so no new field reading is
   introduced here.
2. The 16 entries that differ, 0x1a0-0x1af (putBYTE .. getwTAG, the
   byte / vector / string I/O built-ins), are replaced, and pimm.MEkbn's
   versions of all 16 are sysidat 0x400-0x40f, in order (MEASURED, 16 of
   16).  INFERENCE: two variants of the I/O built-ins, the PSI-III's own
   in 0x1a0 and the Pseudo PIM/m's at 0x400 (which variant a machine
   loads is not stated by any held source).
3. The index (MEASURED, two independent witnesses).  Decode index =
   class << 8 | opcode, class 0 = pmi (cell tag 0x20), 1 = blt (0x21)
   (TR-265 3.4's 2-bit class field; layers/KL0.md 3).  Witnesses:
   (a) every one of psi/kl0_opcodes.tsv's 189 pmi / blt rows (each with a
   known-plaintext or inference witness of its own) lands on a populated
   entry; (b) sysinit's mnemonic table (0x5b81 + index, asm/pu_sysinit.py)
   names them: put_value_t a3 PVALT, add blt 40 ADD, proceed f0 PROC,
   allocate 5f ALLOC, get_integer 27 GINT, ... (--names prints all).
4. The start address (MEASURED, docs/psi_microword.md 4.4): bits 36-35
   of the word zero -> the low 15 bits; otherwise (index >> 7) << 11 |
   the low 10 bits (MAF).  471 of 471 populated entries land on a
   non-zero syspsi word.  It is the KL1 table's rule (mekbn.Firmware.
   start, tag & 0x18) on the same bits.  Which nano field bits 36-35
   are is open (they straddle Fig. 3-22's LNF / ODPF).

KL0-side facts of sysinit checked here (asm/pu_sysinit.py and
docs/pu_microcode_inference.md 5 have the rest)

5. The two non-KL1 tag tables 5280 and 52c0 both carry a column that
   steps by 2 over KL0 tags 16..23 (5280 column 5: 0c..1a; 52c0 column
   1, tags 17..22: 10..1a), the shape KL1's 5300 column 3 has over
   VECT0o..; tags 16..22 are svct0..svct6 in layers/KL0.md 2's table
   (pairing INFERENCE there).  MEASURED; meaning INFERENCE: both are
   KL0 tables.
6. Which table and column the KL0 S stage reads (second milestone,
   MEASURED; 'kl0_tgt'): of the KL0 entries with TDPF non-zero, 19 reach
   a case_branch (JMPF 2: base = its address + EM3 signed; JMPF 3 with
   CNDF 0: the page-relative base) on their straight line from the start
   before any E-stage case_tag_setup (CNDF 7 EM1 30-3f), so the TDAR it
   ORs in is the S stage's.  For each, every byte of the candidate
   column is ORed into the base: 5280 at column 7 - TDPF (KL1's rule,
   setup.TDAR_COLUMN) lands 184 of 184 bytes on non-zero syspsi words
   with no byte overlapping the base's bits; 5280 at column TDPF lands
   131 of 144 (12 clash), 52c0 118 of 157 / 118 of 139, the KL1 table
   5300 189 of 295 / 205 of 299.  So KL0's tag table is 5280, column
   7 - TDPF (kl0_pu.KL0_TGT); the 52c0 table's role is open.

Usage:
    python3 ref/psi3/sysidat.py --check        the pins (in run_tests.sh)
    python3 ref/psi3/sysidat.py --row IDX      one entry, decoded (hex index)
    python3 ref/psi3/sysidat.py --names        kl0_opcodes.tsv rows beside sysinit's names
    python3 ref/psi3/sysidat.py --table        every populated entry (terminal only)
    python3 ref/psi3/sysidat.py --inject NAME  a planted decoding error; --check must fail
    python3 ref/psi3/sysidat.py --injections   all of them, against INJ_OBSERVED
"""
import csv
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(PIM, 'asm'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pu'))
import pu_store      # noqa: E402
import pu_sysinit    # noqa: E402

TSV = os.path.join(PIM, 'psi', 'kl0_opcodes.tsv')
LOW40 = (1 << 40) - 1
EMPTY_KL1 = ((0x2000, 0), (0, 0))     # pimm.MEkbn's empty entry (psdpim.EMPTY)
ALT_LO, ALT_SRC, ALT_N = 0x400, 0x1a0, 16
CLASS = {'pmi': 0, 'blt': 1}
# Fig. 3-22 right-aligned on the 56-bit nano-code (= ref/pu/setup.NANO,
# kept equal by --check)
NANO = {'ACF': (49, 47), 'DFF': (45, 44), 'ODPF': (35, 33), 'OS1F': (32, 30),
        'OS2F': (29, 27), 'ODSF': (26, 25), 'TDPF': (22, 20), 'EMO1': (19, 16),
        'EMO2': (15, 10), 'MAF': (9, 0)}

# injection switches (--inject)
PACK_SHIFT = 48          # 'pack_shift40': the high half read at bit 40 (the KL1 compaction)
START_PAGE = True        # 'start_low15': always the low 15 bits
BLT_CLASS = 1            # 'blt_class0': blt opcodes indexed as class 0


def nano56(w):
    """The 56-bit nano-code of a sysidat word."""
    return (w >> PACK_SHIFT) << 40 | w & LOW40


def fields(w):
    n = nano56(w)
    return {k: n >> lo & ((1 << (hi - lo + 1)) - 1) for k, (hi, lo) in NANO.items()}


def start(idat, idx):
    """The microprogram start address of entry idx, or None if empty."""
    w = idat[idx]
    if not w:
        return None
    if (w >> 35) & 3 == 0 or not START_PAGE:
        return w & 0x7fff
    return (idx >> 7) << 11 | w & 0x3ff


def index(cls, op):
    """Decode index of a KL0 instruction cell: class (pmi / blt) and opcode byte."""
    return (BLT_CLASS if cls == 'blt' else 0) << 8 | op


def kl1_packed(fw, idx):
    (v1, t1), (v2, t2) = fw.entry(idx)
    if ((v1, t1), (v2, t2)) == EMPTY_KL1:
        return 0
    return (v1 & 0xffff) << 48 | t2 << 32 | v2


def kl1_nano56(fw, idx):
    """The KL1 table's own 56-bit reading of entry idx (as ref/pu/setup.nano)."""
    (v1, t1), (v2, t2) = fw.entry(idx)
    if ((v1, t1), (v2, t2)) == EMPTY_KL1:
        return 0
    return (v1 & 0xffff) << 40 | t2 << 32 | v2


def tsv_rows():
    with open(TSV) as f:
        return [r for r in csv.DictReader(f, delimiter='\t') if r['class'] in CLASS]


def svct_columns(st):
    """{table: [columns whose bytes over KL0 tags 17..22 step by +2]}"""
    out = {}
    for base in (0x5280, 0x52c0):
        T = pu_sysinit.tgt(st, base)
        out['%04x' % base] = [k for k in range(8)
                              if all(T[k][t + 1] - T[k][t] == 2 for t in range(17, 22))]
    return out


def first_case_branch(psi, a, depth=0):
    """The first case_branch on the straight line from a: ('S', its
    address, base) when no E-stage case_tag_setup precedes it, ('E', ...)
    when one does, None when the line ends or branches first."""
    import mekbn
    for k in range(a, a + 12):
        x = psi[k]
        if not x:
            return None
        if mekbn.field(x, 'CNDF') == 7 and 0x30 <= mekbn.field(x, 'EM1') <= 0x3f:
            return ('E', k, None)
        j = mekbn.field(x, 'JMPF')
        if j == 2:
            d = mekbn.field(x, 'EM3')
            return ('S', k, k + (d - 16 if d >= 8 else d))
        if j == 3 and mekbn.field(x, 'CNDF') == 0:
            return ('S', k, k & ~0x3ff | mekbn.field(x, 'EM') & 0x3ff)
        kind, t, falls = mekbn.flow(k, x)
        if kind == 'jump' and not falls and t is not None and t != k and depth < 2:
            return first_case_branch(psi, t, depth + 1)
        if not falls:
            return None
    return None


def kl0_tgt(st):
    """{'TABLE column-rule': (entries, bytes, landed, clashing with the base)}"""
    out = {}
    tabs = {b: pu_sysinit.tgt(st, b) for b in (0x5280, 0x52c0, 0x5300)}
    for i in range(0x200):
        if not st.idat[i] or fields(st.idat[i])['TDPF'] == 0:
            continue
        tdpf = fields(st.idat[i])['TDPF']
        fc = first_case_branch(st.psi, start(st.idat, i))
        if not fc or fc[0] != 'S':
            continue
        base = fc[2]
        for b, T in tabs.items():
            for rule, col in (('7-TDPF', 7 - tdpf), ('TDPF', tdpf)):
                ys = set(T[col])
                r = out.setdefault('%04x %s' % (b, rule), [0, 0, 0, 0])
                r[0] += 1
                r[1] += len(ys)
                r[2] += sum(1 for y in ys if not base & y and st.psi[base | y])
                r[3] += sum(1 for y in ys if base & y)
    return {k: tuple(v) for k, v in sorted(out.items())}


def measure(st=None):
    st = st or pu_store.stores()
    idat, fw, psi = st.idat, st.fw, st.psi
    m = {}
    m['words'] = len(idat)
    m['header'] = st.idat_header.hex()
    m['sha256'] = hashlib.sha256(b''.join(x.to_bytes(8, 'little') for x in idat)).hexdigest()[:16]
    m['populated'] = sum(1 for x in idat if x)
    m['populated_kl0'] = sum(1 for x in idat[:0x200] if x)
    m['zero_bits'] = [b for b in range(64) if not any(x >> b & 1 for x in idat)]
    m['equal_kl1_table'] = sum(1 for i in range(0x200) if nano56(idat[i]) == kl1_nano56(fw, i))
    m['alt_equal'] = sum(1 for i in range(ALT_N) if idat[ALT_LO + i] == kl1_packed(fw, ALT_SRC + i))
    m['alt_own_equal'] = sum(1 for i in range(ALT_N) if idat[ALT_SRC + i] == kl1_packed(fw, ALT_SRC + i))
    m['v1_high'] = sorted({'%04x' % (fw.entry(i)[0][0] >> 16) for i in range(0x200)
                           if kl1_packed(fw, i)})
    pop = [i for i, x in enumerate(idat) if x]
    m['start_lands'] = sum(1 for i in pop if psi[start(idat, i)])
    m['start_page_form'] = sum(1 for i in pop if (idat[i] >> 35) & 3)
    rows = tsv_rows()
    m['tsv_rows'] = len(rows)
    m['tsv_populated'] = sum(1 for r in rows if idat[index(r['class'], int(r['opcode'], 16))])
    m['named'] = {k: st.mnemonic(index(c, o)) for k, c, o in (
        ('put_value_t', 'pmi', 0xa3), ('put_integer', 'pmi', 0xa7), ('add', 'blt', 0x40),
        ('proceed', 'pmi', 0xf0), ('allocate', 'pmi', 0x5f), ('get_integer', 'pmi', 0x27))}
    m['svct_columns'] = svct_columns(st)
    m['kl0_tgt'] = kl0_tgt(st)
    return m


PINNED = {
    'words': 1040,
    'header': '006800001004000000500000',
    'sha256': '9db1d85d19e57f27',
    'populated': 471,
    'populated_kl0': 455,
    'zero_bits': [40, 41, 42, 43, 44, 45, 46, 47, 56, 61, 62, 63],
    'equal_kl1_table': 496,
    'alt_equal': 16,
    'alt_own_equal': 0,
    'v1_high': ['4a01'],
    'start_lands': 471,
    'start_page_form': 261,
    'tsv_rows': 297,           # 218 before the census rows (74 blt, pmi 65-71/76/77 and f4; every one populated in sysidat; 2026-12-31); 215 before cloud/integrate-2's three (blt 5a, 89, 8e; 2026-12-27); 204 before cloud/integrate-1's eleven (blt 4c 4e, espc; Kappa-II's 4d 11 57 58 5b 6b 7d 7f 92; 2026-12-27); 203 before blt 99 change_process (F6 fifteenth, 2026-12-24); 202 before blt 1e new_object (F6 fourteenth, 2026-12-22); 200 before CIL's blt 07 code and blt 0a location (2026-12-18); 199 before CIL's blt 8a bind_hook (2026-12-16); 197 before CIL's blt 53 complement and pmi d8 absolute_cut (2026-12-15); 196 before KWIC's blt 12 value; 195 before the F6 tenth milestone's blt 6a search_string_difference;
                               # 193 before the F6 eighth milestone's two (blt 39 first_location,
                               # 2d set_location_element); 189 before the F6 sixth milestone's four rows (e5, e9, f3, pmi 31);
                               # 177 before KNOV's five rows (2026-12-09); 182 before
                               # Utter's seven (pmi 28 2c 2e 3c 6d fd, blt 63; 2026-12-09)
    'tsv_populated': 297,      # 218 before the census rows (74 blt, pmi 65-71/76/77 and f4; every one populated in sysidat; 2026-12-31); 215 before cloud/integrate-2's three (2026-12-27); 204 before cloud/integrate-1's eleven (2026-12-27; every one populated in sysidat); 203 before blt 99 (2026-12-24); 202 before blt 1e (2026-12-22); 200 before blt 07 and 0a (2026-12-18); 199 before blt 8a (2026-12-16)
    'named': {'put_value_t': 'PVALT', 'put_integer': 'PINT', 'add': 'ADD',
              'proceed': 'PROC', 'allocate': 'ALLOC', 'get_integer': 'GINT'},
    'svct_columns': {'5280': [5], '52c0': [1]},
    'kl0_tgt': {'5280 7-TDPF': (19, 184, 184, 0), '5280 TDPF': (19, 144, 131, 12),
                '52c0 7-TDPF': (19, 157, 118, 28), '52c0 TDPF': (19, 139, 118, 11),
                '5300 7-TDPF': (19, 295, 189, 87), '5300 TDPF': (19, 299, 205, 72)},
}

INJECTIONS = {
    'pack_shift40': lambda: globals().update(PACK_SHIFT=40),
    'start_low15': lambda: globals().update(START_PAGE=False),
    'blt_class0': lambda: globals().update(BLT_CLASS=0),
}


# OBSERVED (2026-12-06): the pins each injection moves
INJ_OBSERVED = {'pack_shift40': ['equal_kl1_table'], 'start_low15': ['start_lands'],
                'blt_class0': ['tsv_populated', 'named']}


def injections():
    import subprocess
    bad = 0
    for n, want in INJ_OBSERVED.items():
        p = subprocess.run([sys.executable, os.path.abspath(__file__), '--inject', n],
                           stdout=subprocess.PIPE, universal_newlines=True)
        got = [l.split(':')[0][len('FAIL sysidat '):] for l in p.stdout.splitlines()
               if l.startswith('FAIL sysidat ')]
        if got != want:
            bad += 1
            print('FAIL sysidat --injections %s: moved %r, observed %r' % (n, got, want))
    if not bad:
        print('PASS sysidat --injections: %d of %d caught, each moving the pins observed'
              % (len(INJ_OBSERVED), len(INJ_OBSERVED)))
    return 1 if bad else 0


def check(verbose=True):
    import setup as _setup    # ref/pu/setup.py: the KL1 reading of the same layout
    got = measure()
    fails = ['%s: got %r, pinned %r' % (k, got.get(k), v) for k, v in PINNED.items()
             if got.get(k) != v]
    if NANO != _setup.NANO:
        fails.append('NANO differs from ref/pu/setup.NANO')
    for f in fails:
        print('FAIL sysidat ' + f)
    t = got['kl0_tgt']
    if [k for k, v in t.items() if v[2] == v[1] and not v[3]] != ['5280 7-TDPF']:
        fails.append('kl0_tgt: the only full landing is not 5280 at 7 - TDPF')
    if not fails and verbose:
        print('PASS sysidat: %d words, %d populated (%d KL0 + %d alternates); %d of 512 equal '
              'to pimm.MEkbn classes 0/1, the other 16 at 0x400-0x40f; starts land %d/%d; '
              'kl0_opcodes.tsv %d/%d rows populated; KL0 tag table 5280 column 7 - TDPF lands '
              '%d/%d case_branch bytes over %d entries, no other candidate all' % (
                  got['words'], got['populated'], got['populated_kl0'], got['alt_equal'],
                  got['equal_kl1_table'], got['start_lands'], got['populated'],
                  got['tsv_populated'], got['tsv_rows'], t['5280 7-TDPF'][2],
                  t['5280 7-TDPF'][1], t['5280 7-TDPF'][0]))
    return not fails


def row(st, idx):
    w = st.idat[idx]
    f = fields(w)
    a = start(st.idat, idx)
    return '%03x %-8s %016x start %s %s' % (
        idx, st.mnemonic(idx & 0x3ff) if idx < 0x400 else st.mnemonic(idx - ALT_LO + ALT_SRC),
        w, '%04x' % a if a is not None else '-', ' '.join('%s %x' % kv for kv in f.items()))


def main(argv):
    if argv[:1] == ['--injections']:
        return injections()
    if argv[:1] == ['--inject']:
        INJECTIONS[argv[1]]()
        argv = argv[2:] or ['--check']
    if not argv or argv[0] == '--check':
        return 0 if check() else 1
    st = pu_store.stores()
    if argv[0] == '--row':
        print(row(st, int(argv[1], 16)))
    elif argv[0] == '--table':
        for i, w in enumerate(st.idat):
            if w:
                print(row(st, i))
    elif argv[0] == '--names':
        for r in tsv_rows():
            i = index(r['class'], int(r['opcode'], 16))
            print('%s %s %-03x %-28s %s' % (r['class'], r['opcode'], i, r['mnemonic'], st.mnemonic(i)))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
