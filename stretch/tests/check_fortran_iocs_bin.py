#!/usr/bin/env python3
"""check_fortran_iocs_bin.py [--sub OLD NEW]... [--asm-only] -- R3d item 3:
binary disk as a pseudo tape (decks/fortran_lib/iocs_bin.strap) run on
the model under a driver that replays CHITRAN's binary statements, its
disk hook FIODSK copying arcs to and from a memory image of the disk
(SCAFFOLD).  Plan: docs/reading_notes/fortran_bss_plan.md "R3d item 3".

CHITRAN's SEQUENCE (decks/fortran/ad0646577_chitran.cards), in its order:
  main  REWIND 10; the cards read as check_fortran_iocs_in.py reads them;
        per sample  READ 100,NOBS,INTOV,NOINT,(INTER(L),L=1,NOINT)
                    WRITE(10)NOBS,INTOV,NOINT,(INTER(K),K=1,NOINT)  (l.45)
  CHI, once for X (T1) and once for LN X (T2), GROUP 2 (pooled):
        REWIND 10, REWIND 12                                        (l.108)
        per sample  READ(10)NOBS,INTOV,NOINT,(INTER(I),I=1,NOINT)   (l.116)
                    FNOBS=NOBS (the NOBS READ BACK), SUM, MEAN, OBSERP,
                    SUM2, MAXMIN, MAXP/MINP (l.122-141), SUM2P, FNOBSP
                    WRITE(12)(OBSERP(I),I=1,NOBS)                   (l.144)
        group 4     MEAN=0, SDEV=SQRT(SUM2P/(FNOBSP-FLOAT(NOJOBS))),
                    RANGE, DELTA=RANGE/FNTERV, IFREQ=0              (l.204-)
                    REWIND 12; per sample NOBS=NOBSA(K)
                    READ(12)(OBSERV(L),L=1,NOBS)                    (l.192)
                    JJ=(OBSERV-MIN)/DELTA, IFREQ(JJ+1)+1.0; the last
                    interval takes IFREQ(INTERV+1)                  (l.196-)
                    PRINT 30,MEAN,SDEV; PRINT 8,RANGE,MAX,MIN,DELTA
So READ(10) and WRITE(12) alternate (one arc buffer, two files).  The
tape is read once (item 4 is the tape), and LN X through alog.strap, as
check_fortran_iocs_in.py does.  JJ is made an integer by an unnormalized
add of a zero with exponent 38 (truncation, CHOSEN: the compiled code is
not held); its low 18 bits index IFREQ.

THE ORACLES.
  - The transcription: tests 4 and 8's MEAN / STANDARD DEVIATION line
    (FORMAT 30, output lines 137 and 318) and RANGE / MAXIMUM / MINIMUM /
    INTERVAL WIDTH line (FORMAT 8, 138 and 319), printed by iocs_out.strap
    from the model's values, "?" matching anything.  The SD comes from
    SUM2P in memory, as in CHITRAN; it depends on the disk through the
    NOBS read back from file 10.
  - THE DISK ORACLE: the pooled FREQUENCY column of tests 4 and 8 (F7.0,
    40 rows each), counted on the model from the words READ(12) brought
    back, against the transcription.  (The host replay in IEEE double
    bins four test-4 observations differently, decks/fortran/README.md;
    this count is in the model's arithmetic.)
  - Every word READ(12) and READ(10) brought back equals, bit for bit,
    what was written (OBSERP on the model; the cards' integers).
  - THE LAYOUT (CHOSEN, fortran_bss_plan.md): the disk image is parsed
    on the host -- each file's stream from word 0 to the table's end of
    data: segments in one arc, a not-last segment ending at its arc's
    end, the first / last flags, the refill field = the previous
    segment's words, bits 18-27 and 24-27 zero, nothing in a reserved
    flag -- and the records reassembled equal what was written.
  - SYNTHETIC (CHITRAN's records fit in one arc): unit 14, five arcs,
    records of 300, 300, 1000, 440, 1 and 0 words (pseudo-random bit
    patterns), so a record crosses one arc, one crosses two, a control
    word sits on an arc's last word (the 1-word record), and an empty
    record; read back with a short list skipping across an arc (p.14),
    the 1000 words whole, an empty list over 440 words.  Then, each
    through FLIBER exactly once: a READ past the last record; a list
    longer than its record; unit 15 (one arc) given two records, rewound,
    rewritten with one (the file now ends there) and read past that end,
    where the old second record still looks like a record; unit 77 (two
    arcs) given a 1023-word record,
    whose 1023rd word is beyond the file (p.26) -- the 1022 that fit read
    back whole; REWIND 99, a unit with no disk IOD.
  - $0, $1, $5-$14 unchanged ($2-$4 are the driver's loops).

REWIND OF A UNIT WITH NO DISK IOD (R3d item 4, second slice): IOREW now
goes to the loading deck's FIOREW (iocs_tape.strap's IOTREW in a deck with
a decimal tape).  This deck's FIOREW is B,IOERR, so REWIND 99 still fails
loud, once.  Re-run 2026-12-03 after the change: 0 failed (47 PASS),
10,096,888 model steps.  IOREW still finds its unit through IOBFND
(whose miss exit is FIOREW for IOREW, IOERR otherwise), so B2 and B9 were
re-run, through --sub:
  B2 `        BAE, IOBFN2` -> `        B, IOBFN2`: step cap; the script
     counts 35 checks failed (36 FAIL lines with the halt-PC line).
  B9 `        SV, $3, 7.0($1)                 !no segment before it` ->
     `        NOP`: the same 2 FAILs as below (units 12 and 15, refill
     125 and 2).

GREEN RUN 2026-12-03: 0 checks failed (47 PASS), 10,050,520 model steps;
FIODSK 38 arc reads, 21 arc writes.  Test 8's pooled FREQUENCY agrees in
all 40 cells; test 4's in 36, the 4 others pinned as a FINDING
(FREQ_DIFFER below), not the disk.

INJECTIONS, OBSERVED 2026-12-03 (each through --sub on iocs_bin.strap in
a temporary copy; the fragment on disk untouched), every one caught.
"FLIBER" is the counts check (want [0, 1, 2, 3, 4, 4, 5]):
  B1 no arc read at a WRITE's start (one buffer, CHI's interleave): 9
     FAILs -- READ(12) bit for bit (4), both pooled FREQUENCY columns
     (4/40, 2/40 as printed), unit 12's layout and records (WRITE(12)
     overlaid file 10's arc), FLIBER [532, ...].
  B2 the unit lookup always takes the first entry: step cap, 36 FAILs
     (every check after the first READ(10)).
  B3 no new control word when a record crosses an arc: 8 FAILs -- units
     14 and 77's layout and records, records 3 and 5 read back, FLIBER
     [1006, ...], unit 77's 1022 words.
  B4 no reserved-arcs check in IOBWI: 4 FAILs -- unit 77's record is 1023
     words, its 1023rd written into arc 3007, unit 15's (its layout and
     record FAIL), FLIBER [0, 1, 2, 3, 3, 4, 5].
  B5 the unread words not spaced over (p.14): 3 FAILs -- records 3 and 5
     read back, FLIBER [1006, ...].  Only the synthetic short list
     reaches it: CHITRAN's lists read whole records.
  B6 the refill field (previous segment's words) not written: 4 FAILs,
     the layout of units 12, 10, 14, 77 (the read path does not use it).
  B7 IOBWE does not write the arc back: step cap, 39 FAILs.
  B8 no end-of-data check in IOBRS: 1 FAIL, FLIBER [0, 1, 2, 2, 3, 3, 4]
     (unit 15's old second record read as if it were still there).  The
     unit-14 read past the end is caught without it (the image beyond
     holds no record start).
  B9 REWIND does not reset the previous-segment count: 2 FAILs, the
     layout of units 12 and 15 (refill 125 and 2 at word 0).

END FILE AND BACKSPACE (2026-12-24; run on the emulator only, not yet on the
Bluespec model).  Unit 16, three arcs: BACKSPACE at its start fails loud;
records of 20, 1000 (over two arcs) and 0 words, the mark, 7 words; back and
forth over all of them, the words read back compared; a WRITE over record 2
ends the file there, and a second mark; the image parsed with its mark.
READing the mark fails loud.  END FILE 99 and BACKSPACE 99 go to the deck's
FIOEFL and FIOBSP, here IOERR.
Test 4's pooled FREQUENCY now agrees in all 40 cells (FREQ_DIFFER below).
INJECTIONS, OBSERVED 2026-12-24 on the emulator, FAIL lines:
  B10 END FILE does not move the end of the data: 1, unit 16's image
  B11 BACKSPACE stays in the arc: 5, unit 16's image, the FLIBER counts and
      three of the four read-backs
  B12 BACKSPACE stops at the last segment, not the first: 5, the same
  B13 BACKSPACE goes on past a mark: 1, the FLIBER counts
  B14 the mark written as a one-segment empty record: 5, as B11
  B15 the input conversion's quotient truncated to 48 bits: 1, test 4's
      FREQUENCY
  B16 its result stored, not rounded: 1, the same

--sub OLD NEW replaces the one occurrence of OLD in the assembled source
in a temporary copy ("\\n" is a newline); --asm-only prints the source.
"""
import os
import random
import re
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
from check_fortran_iocs_out import (a8_words, fword, iword, statements,   # noqa: E402
                                    format_text, decode_line, DECK)
from verify_problem_4_fp import fp_value                                  # noqa: E402

getcontext().prec = 60
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap', 'iocs_in.strap', 'iocs_bin.strap',
             'alog.strap']
MODULE = 'StretchFortranIocsBinTb'
# (output line of FORMAT 30, of FORMAT 8, of the table's heading) for
# tests 4 (X pooled) and 8 (LN X pooled)
POOLED = {4: (137, 138, 139), 8: (318, 319, 320)}

# The disk files: (unit, first arc SCAFFOLD, arcs reserved).  12B and 10B
# are CHITRAN's IOD cards (deck lines 6-7), placed in card order; 14 and
# 77 are the synthetic files.
FILES = [(12, 0, 2899), (10, 2899, 101), (14, 3000, 5), (77, 3005, 2), (15, 3007, 1), (16, 3008, 3)]
# the image: (first absolute arc, arcs held) -> slots in order
IMAGE = [(0, 2), (2899, 2), (3000, 5), (3005, 2), (3007, 1), (3008, 3)]
SYN_SIZES = [300, 300, 1000, 440, 1, 0]
LIMIT_N = 1023
# The pooled FREQUENCY cells where the count differs from the printed one,
# {test: {row: (printed, counted)}}: none.  Until 2026-12-24 test 4 differed
# in rows 12-13 (10 and 16 for 12 and 14) and 36-37 (2 and 3 for 3 and 2),
# pinned here as a FINDING: 11.4 (twice) and 22.8 lie exactly on a bin edge
# and fell one bin low on the 7030.  The plan's host study said a rounded
# input conversion would do that; iocs_in.strap now rounds, and all 40 cells
# are as printed.
FREQ_DIFFER = {4: {}, 8: {}}


def slot_of(arc):
    s = 0
    for a0, n in IMAGE:
        if a0 <= arc < a0 + n:
            return s + arc - a0
        s += n
    return None


def cards():
    return [l.rstrip('\n').ljust(80) for l in open(DECK + '.data')]


def tape():
    return [l.rstrip('\n').ljust(80) for l in open(DECK + '.tape4156')]


def printed_freqs(out, head):
    """The FREQUENCY column (F7.0) of the table whose heading is output
    line head, to its "0X REPRESENTS"."""
    vals = []
    for ln in out[head:]:
        if ln.startswith('#'):
            continue
        if ln.startswith('0X REPRESENTS'):
            break
        vals.append(ln[19:26].strip())
    return vals


def parse_file(dump, base_word, unit_entry, slots_of_file):
    """Walk one file's stream in the image (the CHOSEN layout); return
    (records, problems)."""
    first_arc, arcs, eod_arc, eod_w = unit_entry
    eod = eod_arc * 512 + eod_w
    recs, probs = [], []
    pos, prev, cur = 0, 0, None
    while pos < eod:
        arc, w = divmod(pos, 512)
        sl = slots_of_file(first_arc + arc)
        if sl is None:
            probs.append('arc %d not in the image' % arc)
            break
        cw = dump[base_word + 512 * sl + w]
        n = cw >> 46
        low6 = (cw >> 40) & 0x3F
        mid = (cw >> 36) & 0xF
        flags = (cw >> 18) & 0x3FFFF
        refill = cw & 0x3FFFF
        if low6 or mid or flags & ~3 and (flags, n) != (4, 0):
            probs.append('word %d: control word %016x has bits outside its fields' % (pos, cw))
        if refill != prev:
            probs.append('word %d: refill %d, the previous segment held %d' % (pos, refill, prev))
        first, last = flags & 1, flags & 2
        if flags == 4:                          # END FILE's mark
            if cur is not None:
                probs.append('word %d: a mark inside a record' % pos)
            recs.append('MARK')
            prev, cur = n, None
            pos += 1
            continue
        if first:
            if cur is not None:
                probs.append('word %d: a first segment inside a record' % pos)
            cur = []
        elif cur is None:
            probs.append('word %d: a record without its first segment' % pos)
            cur = []
        if w + 1 + n > 512:
            probs.append('word %d: segment of %d words passes its arc' % (pos, n))
            break
        if not last and w + 1 + n != 512:
            probs.append('word %d: a not-last segment ends inside its arc' % pos)
        cur += [dump[base_word + 512 * sl + w + 1 + k] for k in range(n)]
        prev = n
        pos += 1 + n
        if last:
            recs.append(cur)
            cur = None
    if pos != eod:
        probs.append('stream ends at %d, the table says %d' % (pos, eod))
    if cur is not None:
        probs.append('a record without its last segment')
    return recs, probs


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    from strap_asm import assemble
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    stm = statements(10, 75)
    fm = {k: format_text(v) for k, v in stm.items() if v.lstrip().startswith('FORMAT')}
    chi = statements(77, 259)
    fc = {k: format_text(v) for k, v in chi.items() if v.lstrip().startswith('FORMAT')}
    data = cards()
    tp = tape()
    nobs = [int(data[4][:5]), int(data[5][:5])]
    ctl = [[int(data[4 + s][5 * k:5 * k + 5]) for k in range(3 + int(data[4 + s][10:15]))]
           for s in range(2)]
    rng = random.Random(7030)
    src = [rng.getrandbits(64) for _ in range(sum(SYN_SIZES))]

    L = ['! check_fortran_iocs_bin.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]
    lab = [0]

    def call(tv, a1, a2='0', label=None):
        return ['        CNOP', '        LVI, $15, $+1.0', '        B, TV' + tv,
                '%-7s VF, %s; VF, %s' % (label or '', a1, a2)]

    def newlab():
        lab[0] += 1
        return lab[0]

    def loop_items(tv, count_word, base, words=None):
        """(ITEM(I), I=1,N) through entry tv: N the FORTRAN integer at
        count_word, or a fixed count of words."""
        n = newlab()
        if words is None:
            head = ['        L(BU,38), %s+0.12' % count_word, '        ST(BU,19), LCNT',
                    '        LV, $3, LCNT']                      # N half-words
        else:
            head = ['        LVI, $3, %d' % words]             # N half-words
        return head + ['        LVI, $2, %s' % base,
                       'LP%d    KVI, $3, 0' % n, '        BXE, LQ%d' % n,
                       '        SV, $2, LA%d' % n] + call(tv, '0', label='LA%d' % n) + [
                       '        V+I, $2, 1.0', '        V-I, $3, 1', '        B, LP%d' % n,
                       'LQ%d    NOP' % n]

    def fread(fmt, its, unit='0'):
        out = call('IORS', fmt, unit)
        for it in its:
            out += call('IORI', it) if isinstance(it, str) else loop_items('IORI', *it)
        return out + call('IORE', '0')

    def bio(start, item, end, unit, its):
        out = call(start, unit)
        for it in its:
            out += call(item, it) if isinstance(it, str) else loop_items(item, *it)
        return out + call(end, '0')

    def bwrite(unit, its):
        return bio('IOBWS', 'IOBWI', 'IOBWE', unit, its)

    def bread(unit, its):
        return bio('IOBRS', 'IOBRI', 'IOBRE', unit, its)

    def errsnap(k):
        return ['        L(BU,64), ERRN', '        ST(BU,64), ESNAP+%d.0' % k]

    # ---- main: the cards, then WRITE(10) per sample ----
    L += call('IOREW', 'U10')                                   # 99 REWIND 10
    L += fread('F400', ['FORM+%d.0' % k for k in range(10)])
    L += fread('F100', ['NOSAM', 'TAPE', 'GROUP', 'NOTRAN', ('NOTRAN', 'IT')])
    L += fread('F400', ['POOLID+%d.0' % k for k in range(10)])
    L += fread('F101', ['INTOVP', 'NOINTP', ('NOINTP', 'INTERP')])
    for s in range(2):
        its = ['NOBS%d' % s, 'INTOV%d' % s, 'NOINT%d' % s, ('NOINT%d' % s, 'INTER%d' % s)]
        L += fread('F100', its)
        L += bwrite('U10', its)                                 # 200 WRITE(10)
    for s in range(2):                                          # the tape, once
        L += fread('C100', ['IDENT%d+%d.0' % (s, k) for k in range(10)], 'TAPE')
        L += fread('FORM', [('NOBS%d' % s, 'OBS%d' % s)], 'TAPE')
    for s in range(2):                                          # LN X, as T2
        k = newlab()
        L += ['        L(BU,38), NOBS%d+0.12' % s, '        ST(BU,19), LCNT',
              '        LV, $3, LCNT', '        LVI, $2, OBS%d' % s, '        LVI, $4, LOBS%d' % s,
              'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
              '        SV, $2, LA%d' % k] + call('ALOG', '0', label='LA%d' % k) + [
              '        ST(U), 0($4)', '        V+I, $2, 1.0', '        V+I, $4, 1.0',
              '        V-I, $3, 1', '        B, LP%d' % k, 'LQ%d    NOP' % k]

    # ---- CHI, X then LN X ----
    for t in range(2):
        L += call('IOREW', 'U10') + call('IOREW', 'U12')       # l.108-109
        L += ['        L(BU,64), ZERO', '        ST(BU,64), SUM2P', '        ST(BU,64), FNOBSP']
        for s in range(2):
            rn, ri = 'RN%d%d' % (t, s), 'RI%d%d' % (t, s)
            L += bread('U10', [rn, 'RV%d%d' % (t, s), 'RK%d%d' % (t, s),
                               ('RK%d%d' % (t, s), ri)])       # 20 READ(10)
            arr = ('OBS%d' if t == 0 else 'LOBS%d') % s
            obp = 'OBP%d%d' % (t, s)
            k = newlab()
            L += ['        L(N), %s' % rn, '        ST(U), FNOBS',      # FNOBS=NOBS
                  '        L(BU,64), ZERO', '        ST(BU,64), SUM', '        ST(BU,64), SUM2',
                  '        L(BU,38), %s+0.12' % rn, '        ST(BU,19), LCNT',
                  '        LV, $3, LCNT', '        LVI, $2, %s' % arr,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), SUM', '        +(N), 0($2)', '        ST(U), SUM',
                  '        V+I, $2, 1.0', '        V-I, $3, 1', '        B, LP%d' % k,
                  'LQ%d    L(N), SUM' % k, '        /(N), FNOBS', '        ST(U), MEAN']
            k = newlab()                                        # OBSERP, SUM2
            L += ['        LV, $3, LCNT', '        LVI, $2, %s' % arr, '        LVI, $4, %s' % obp,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), 0($2)', '        -(N), MEAN', '        ST(U), 0($4)',
                  '        *(N), 0($4)', '        +(N), SUM2', '        ST(U), SUM2',
                  '        V+I, $2, 1.0', '        V+I, $4, 1.0', '        V-I, $3, 1',
                  '        B, LP%d' % k, 'LQ%d    NOP' % k]
            k = newlab()                                        # MAXMIN (l.328-)
            L += ['        L(BU,64), %s' % arr, '        ST(BU,64), AMAX', '        ST(BU,64), AMIN',
                  '        LV, $3, LCNT', '        V-I, $3, 1', '        LVI, $2, %s+1.0' % arr,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), AMAX', '        K(N), 0($2)', '        BZAL, MX%d' % k,
                  '        L(BU,64), 0($2)', '        ST(BU,64), AMAX', '        B, MZ%d' % k,
                  'MX%d    L(N), AMIN' % k, '        K(N), 0($2)', '        BZAH, MZ%d' % k,
                  '        L(BU,64), 0($2)', '        ST(BU,64), AMIN',
                  'MZ%d    V+I, $2, 1.0' % k, '        V-I, $3, 1', '        B, LP%d' % k,
                  'LQ%d    NOP' % k]
            L += ['        L(N), AMAX', '        -(N), MEAN', '        ST(U), TMP']
            if s == 0:                                          # MAXP=MAX-MEAN
                L += ['        L(BU,64), TMP', '        ST(BU,64), MAXP',
                      '        L(N), AMIN', '        -(N), MEAN', '        ST(U), MINP']
            else:                                               # AMAX1, AMIN1
                k = newlab()
                L += ['        L(N), TMP', '        K(N), MAXP', '        BZAH, MA%d' % k,
                      '        ST(U), MAXP',
                      'MA%d    L(N), AMIN' % k, '        -(N), MEAN', '        ST(U), TMP',
                      '        K(N), MINP', '        BZAL, MB%d' % k, '        ST(U), MINP',
                      'MB%d    NOP' % k]
            L += ['        L(N), SUM2P', '        +(N), SUM2', '        ST(U), SUM2P',
                  '        L(N), FNOBSP', '        +(N), FNOBS', '        ST(U), FNOBSP']
            L += bwrite('U12', [(rn, obp)])                     # WRITE(12)
        # group 4 (l.204-)
        L += ['        L(N), NOSAM', '        ST(U), TMP', '        L(N), FNOBSP',
              '        -(N), TMP', '        ST(U), TMP', '        L(N), SUM2P',
              '        /(N), TMP', '        SRT(N), $L', '        ST(U), SDEV',
              '        L(N), MAXP', '        -(N), MINP', '        ST(U), RANGE',
              '        L(N), INTERP', '        ST(U), FNTERV',
              '        L(N), RANGE', '        /(N), FNTERV', '        ST(U), DELTA',
              '        L(BU,64), ZERO', '        LVI, $2, 0']
        k = newlab()
        L += ['LP%d    ST(BU,64), FRQ%d($2)' % (k, t), '        V+I, $2, 1.0',
              '        KVI, $2, 41.0', '        BXL, LP%d' % k]
        L += call('IOREW', 'U12')                               # l.189
        for s in range(2):
            rb = 'RB%d%d' % (t, s)
            L += bread('U12', [('NOBS%d' % s, rb)])             # l.192, NOBSA(K)
            k = newlab()
            L += ['        L(BU,38), NOBS%d+0.12' % s, '        ST(BU,19), LCNT',
                  '        LV, $3, LCNT', '        LVI, $2, %s' % rb,
                  'LP%d    KVI, $3, 0' % k, '        BXE, LQ%d' % k,
                  '        L(N), 0($2)', '        -(N), MINP', '        /(N), DELTA',
                  '        +(U), Z38', '        ST(U), TMP',      # JJ, a FORTRAN integer
                  '        L(BU,18), TMP+0.32', '        ST(BU,18), JJX',
                  '        LV, $4, JJX',
                  '        L(N), FRQ%d($4)' % t, '        +(N), ONE', '        ST(U), FRQ%d($4)' % t,
                  '        V+I, $2, 1.0', '        V-I, $3, 1', '        B, LP%d' % k,
                  'LQ%d    NOP' % k]
        L += ['        L(BU,38), INTERP+0.12', '        ST(BU,18), JJX', '        LV, $4, JJX',
              '        L(N), FRQ%d-1.0($4)' % t, '        +(N), FRQ%d($4)' % t,
              '        ST(U), FRQ%d-1.0($4)' % t]
        L += call('IOWS', 'C30') + call('IOWI', 'ZERO') + call('IOWI', 'SDEV') + call('IOWE', '0')
        L += call('IOWS', 'C8') + call('IOWI', 'RANGE') + call('IOWI', 'MAXP') + \
            call('IOWI', 'MINP') + call('IOWI', 'DELTA') + call('IOWE', '0')

    # ---- SYNTHETIC: unit 14 across arcs, then the errors ----
    off = 0
    for n in SYN_SIZES:
        L += bwrite('U14', [(None, 'SRC+%d.0' % off, n)] if n else [])
        off += n
    L += call('IOREW', 'U14')
    L += bread('U14', [(None, 'DST1', 300)])
    L += bread('U14', [(None, 'DST2', 5)])                      # short: spaced over
    L += bread('U14', [(None, 'DST3', 1000)])
    L += bread('U14', [])                                       # 440 spaced over
    L += bread('U14', ['DST5'])
    L += bread('U14', [])                                       # the empty record
    L += errsnap(0)
    L += bread('U14', [])                                       # past the end
    L += errsnap(1)
    L += call('IOREW', 'U14')
    L += bread('U14', [(None, 'DST6', 301)])                    # list > record
    L += errsnap(2)
    L += bwrite('U15', [(None, 'SRC', 2)]) + bwrite('U15', [(None, 'SRC+2.0', 2)])
    L += call('IOREW', 'U15')
    L += bwrite('U15', [(None, 'SRC', 2)])                      # the file ends here now
    L += call('IOREW', 'U15')
    L += bread('U15', [])
    L += bread('U15', [])                                       # old record 2: past the end
    L += errsnap(3)
    L += bwrite('U77', [(None, 'SRC', LIMIT_N)])                # p.26's limit
    L += errsnap(4)
    L += call('IOREW', 'U77')
    L += bread('U77', [(None, 'DST7', LIMIT_N - 1)])
    L += errsnap(5)
    L += call('IOREW', 'U99')                                   # no disk IOD
    L += errsnap(6)
    # ---- END FILE and BACKSPACE, unit 16 (three arcs) ----
    U16 = 'U16'
    L += call('IOBSP', U16) + errsnap(7)                        # at the start: fails
    L += bwrite(U16, [(None, 'SRC', 20)])                       # record 1
    L += bwrite(U16, [(None, 'SRC+20.0', 1000)])                # record 2: over two arcs
    L += bwrite(U16, [])                                        # record 3, empty
    L += call('IOEFL', U16)                                     # the mark
    L += bwrite(U16, [(None, 'SRC+1020.0', 7)])                 # a record after it
    L += call('IOBSP', U16) + bread(U16, [(None, 'DB1', 7)])    # back over it
    L += call('IOBSP', U16) + call('IOBSP', U16) + call('IOBSP', U16)   # rec, mark, rec 3
    L += bread(U16, []) + call('IOBRS', U16) + errsnap(8)           # record 3, then the mark: fails
    L += call('IOBSP', U16) + call('IOBSP', U16)                # record 3, record 2
    L += bread(U16, [(None, 'DB2', 1000)])                      # whole
    L += call('IOBSP', U16) + bread(U16, [(None, 'DB3', 3)])    # after a short read
    L += call('IOBSP', U16) + call('IOBSP', U16)                # records 2, 1
    L += bread(U16, [(None, 'DB4', 20)])
    L += call('IOBSP', U16) + call('IOBSP', U16) + errsnap(9)   # the start again: fails
    L += bread(U16, []) + bwrite(U16, [(None, 'SRC', 2)])       # a WRITE over record 2
    L += call('IOEFL', U16) + call('IOBRS', U16) + errsnap(10)      # nothing after the mark
    L += call('IOEFL', 'U99') + call('IOBSP', 'U99') + errsnap(11)
    L += ['        SX, $0, XOUT'] + ['        SX, $%d, XOUT+%d.0' % (r, r) for r in range(1, 15)]
    L += ['HALT    BEW, $']
    # ---- the loading deck's hooks (SCAFFOLD) ----
    L += ['FIOREW  B, IOERR                    !no decimal tape IOD here: REWIND 99 fails',
          'FIOEFL  B, IOERR', 'FIOBSP  B, IOERR',
          'FLIBER  SX, $14, ERS14              !SCAFFOLD error exit: count it',
          '        LX, $14, ERRN', '        V+I, $14, 1', '        SX, $14, ERRN',
          '        LX, $14, ERS14', '        B, 1.0($15)',
          'FIOGET  SX, $13, PUTS13             !SCAFFOLD reader / tape',
          '        SX, $14, PUTS14',
          '        LV, $13, 0.32($15)', '        LV, $13, 0($13)',
          '        KVI, $13, 0', '        BXE, FIOG1', '        LX, $14, TPX', '        B, FIOG2',
          'FIOG1   LX, $14, RDX', 'FIOG2   LV, $13, 0.0($15)']
    for k in range(10):
        L += ['        L(BU,64), %d.0($14)' % k, '        ST(BU,64), %d.0($13)' % k]
    L += ['        V+I, $14, 10.0', '        LV, $13, 0.32($15)', '        LV, $13, 0($13)',
          '        KVI, $13, 0', '        BXE, FIOG3', '        SX, $14, TPX', '        B, FIOG4',
          'FIOG3   SX, $14, RDX', 'FIOG4   LX, $13, PUTS13', '        LX, $14, PUTS14',
          '        B, 1.0($15)',
          'FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line',
          '        SX, $14, PUTS14', '        LV, $13, 0.0($15)', '        LX, $14, CAPX']
    for k in range(17):
        L += ['        L(BU,64), %d.0($13)' % k, '        ST(BU,64), %d.0($14)' % k]
    L += ['        V+I, $14, 17.0', '        SX, $14, CAPX', '        LX, $13, PUTS13',
          '        LX, $14, PUTS14', '        B, 1.0($15)']
    # FIODSK: a1 the buffer, a2 IOBDA (the arc) with IOBDD next to it
    L += ['FIODSK  SX, $12, DKS12              !SCAFFOLD disk: a memory image',
          '        SX, $13, DKS13', '        SX, $14, DKS14',
          '        LV, $13, 0.32($15)          !a2',
          '        LV, $14, 0($13)             !the absolute arc']
    s0 = 0
    for i, (a0, n) in enumerate(IMAGE):
        L += ['        KVI, $14, %d.0' % a0, '        BXL, DKB%d' % i,
              '        KVI, $14, %d.0' % (a0 + n), '        BXL, DKS%d' % i,
              'DKB%d    NOP' % i]
        s0 += n
    L += ['        LX, $12, DKBAD', '        V+I, $12, 1', '        SX, $12, DKBAD',
          '        B, DKX']
    s0 = 0
    for i, (a0, n) in enumerate(IMAGE):
        L += ['DKS%d    V-I, $14, %d.0' % (i, a0)]
        if s0:
            L += ['        V+I, $14, %d.0' % s0]
        L += ['        B, DKGO']
        s0 += n
    L += ['DKGO    LV, $14, DKTAB($14)         !the slot\'s first word',
          '        L(BU,1), 1.0($13)           !IOBDD bit 0: 1 write',
          '        ST(BU,1), DKDIR',
          '        LV, $13, 0.0($15)           !a1, the buffer',
          '        BB, DKDIR, DKW',
          '        LX, $12, DKRN', '        V+I, $12, 1', '        SX, $12, DKRN',
          '        LVI, $12, 512.0',
          'DKR1    L(BU,64), 0($14)', '        ST(BU,64), 0($13)',
          '        V+I, $14, 1.0', '        V+I, $13, 1.0', '        V-I, $12, 1.0',
          '        KVI, $12, 0', '        BXH, DKR1', '        B, DKX',
          'DKW     LX, $12, DKWN', '        V+I, $12, 1', '        SX, $12, DKWN',
          '        LVI, $12, 512.0',
          'DKW1    L(BU,64), 0($13)', '        ST(BU,64), 0($14)',
          '        V+I, $14, 1.0', '        V+I, $13, 1.0', '        V-I, $12, 1.0',
          '        KVI, $12, 0', '        BXH, DKW1',
          'DKX     LX, $12, DKS12', '        LX, $13, DKS13', '        LX, $14, DKS14',
          '        B, 1.0($15)']
    for name in ('IOWS', 'IOWI', 'IOWE', 'IORS', 'IORI', 'IORE', 'IOBWS', 'IOBWI', 'IOBWE',
                 'IOBRS', 'IOBRI', 'IOBRE', 'IOREW', 'IOEFL', 'IOBSP', 'ALOG'):
        L += ['        CNOP', 'TV%-6sB, %s' % (name, name), '        NOP']
    # data
    Dd = ['        CNOP']
    Dd += ['XIN     XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1)]
    Dd += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1, 15)]
    Dd += ['XOUT    DD(BU,64), 0', '        DR(N), (14)']
    words = lambda lab_, ws: ['%-7s DD(BU,64,8), (8)%022o' % (lab_ if k == 0 else '', w)
                              for k, w in enumerate(ws)]
    for name, f in (('F400', fm['400']), ('F100', fm['100']), ('F101', fm['101']),
                    ('C100', fc['100']), ('C30', fc['30']), ('C8', fc['8'])):
        Dd += words(name, a8_words(f))
    Dd += words('READER', [w for c in data for w in a8_words(c.ljust(80))])
    Dd += words('TAPEIM', [w for c in tp for w in a8_words(c)])
    Dd += ['RDX     XW, READER, 0, 0', 'TPX     XW, TAPEIM, 0, 0', 'CAPX    XW, CAP, 0, 0',
           'ERRN    XW, 0, 0, 0', 'ERS14   DD(BU,64), 0', 'PUTS13  DD(BU,64), 0',
           'PUTS14  DD(BU,64), 0', 'LCNT    DD(BU,64), 0', 'JJX     XW, 0, 0, 0',
           'DKS12   DD(BU,64), 0', 'DKS13   DD(BU,64), 0', 'DKS14   DD(BU,64), 0',
           'DKDIR   DD(BU,64), 0',
           'DKRN    XW, 0, 0, 0', 'DKWN    XW, 0, 0, 0', 'DKBAD   XW, 0, 0, 0']
    Dd += words('ONE', [fword(1)])
    Dd += words('Z38', [38 << 53])
    for u in (10, 12, 14, 15, 16, 77, 99):
        Dd += words('U%d' % u, [iword(u)])
    # FIOTAB: the number of files, then 8 words per disk IOD
    Dd += ['FIOTAB  XW, %d.0, 0, 0' % len(FILES)]
    for u, a0, n in FILES:
        Dd += words('', [iword(u)])
        Dd += ['        XW, %d.0, 0, 0' % a0, '        XW, %d.0, 0, 0' % n] + \
              ['        XW, 0, 0, 0'] * 5
    nslots = sum(n for _, n in IMAGE)
    Dd += ['DKTAB   XW, DISKIM, 0, 0'] + ['        XW, DISKIM+%d.0, 0, 0' % (512 * k)
                                          for k in range(1, nslots)]
    for name in ('ZERO', 'SUM', 'SUM2', 'SUM2P', 'MEAN', 'SDEV', 'FNOBS', 'FNOBSP', 'TMP',
                 'AMAX', 'AMIN', 'MAXP', 'MINP', 'RANGE', 'FNTERV', 'DELTA',
                 'NOSAM', 'TAPE', 'GROUP', 'NOTRAN', 'INTOVP', 'NOINTP',
                 'NOBS0', 'INTOV0', 'NOINT0', 'NOBS1', 'INTOV1', 'NOINT1', 'DST5'):
        Dd += ['%-7s DD(BU,64), 0' % name]
    arrays = [('FORM', 10), ('POOLID', 10), ('IT', 12), ('INTERP', 100), ('INTER0', 100),
              ('INTER1', 100), ('IDENT0', 10), ('IDENT1', 10), ('OBS0', nobs[0]),
              ('OBS1', nobs[1]), ('LOBS0', nobs[0]), ('LOBS1', nobs[1]), ('ESNAP', 12),
              ('FRQ0', 41), ('FRQ1', 41)]
    for t in range(2):
        for s in range(2):
            arrays += [('RN%d%d' % (t, s), 1), ('RV%d%d' % (t, s), 1), ('RK%d%d' % (t, s), 1),
                       ('RI%d%d' % (t, s), 100), ('OBP%d%d' % (t, s), nobs[s]),
                       ('RB%d%d' % (t, s), nobs[s])]
    arrays += [('DST1', 300), ('DST2', 5), ('DST3', 1000), ('DST6', 301), ('DST7', LIMIT_N),
               ('DB1', 7), ('DB2', 1000), ('DB3', 3), ('DB4', 20)]
    for name, n in arrays:
        Dd += ['%-7s DD(BU,64), 0' % name] + (['        DR(N), (%d)' % (n - 1)] if n > 1 else [])
    Dd += words('SRC', src)
    Dd += ['DISKIM  DD(BU,64), 0', '        DR(N), (%d)' % (512 * nslots - 1)]
    Dd += ['CAP     DD(BU,64), 0']
    srcs = '\n'.join(L) + '\n'
    for fr in FRAGMENTS:
        srcs += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        srcs += open(os.path.join(LIBDIR, fr)).read()
    srcs += '\n' + '\n'.join(Dd) + '\n        END, START\n'
    for old, new in subs:
        if srcs.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1' % (old, srcs.count(old)))
        srcs = srcs.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    if '--asm-only' in args:
        print(srcs)
        return 0
    prog = assemble(srcs)
    sym = prog.symtab
    w = lambda s: sym[s] // 64
    nprint = 4
    first = w('XIN')
    last = w('CAP') + 17 * nprint
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'iocs_bin_driver.strap')
        with open(deck, 'w') as f:
            f.write(srcs)
        env = dict(os.environ, STRETCH_HALT_REPORT='1')
        r = subprocess.run(['./run_program.sh', deck, MODULE, 'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, last - first), 'STEPS=30000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True, env=env)
    shown = [ln for ln in r.stdout.splitlines()
             if ln.startswith(('PASS', 'FAIL', 'ALL TESTS', 'StretchCore'))]
    print('\n'.join(shown))
    m = re.search(r'^HALTREPORT cycles=(\d+)', r.stdout, re.M)
    print('STEPS %s (model steps to HALT)' % (m.group(1) if m else '?'))
    check(r.returncode == 0 and any(ln.startswith('ALL TESTS PASSED') for ln in shown),
          'run_program.sh: halted at HALT (PC %d)' % (sym['HALT'] // 32))
    dump = {int(a): int(v, 16) for a, v in
            re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    if len(dump) != last - first:
        print(r.stdout[-3000:], r.stderr[-3000:])
        check(False, 'the dump holds %d of %d words' % (len(dump), last - first))
        print('FAILED')
        return 1
    img = prog.words
    val = lambda word: word >> 46                 # an XW's value, in words
    hw = lambda word: word >> 45                  # in half-words (V+I, $r, 1)
    for reg in (0, 1) + tuple(range(5, 15)):
        check(dump[w('XOUT') + reg] == img[first + reg], 'REGS $%d unchanged' % reg)
    print('FIODSK: %d arc reads, %d arc writes, %d arcs outside the image'
          % (hw(dump[w('DKRN')]), hw(dump[w('DKWN')]), hw(dump[w('DKBAD')])))
    check(dump[w('DKBAD')] == 0, 'FIODSK: every arc inside the image')
    # ---- CHITRAN's sequence ----
    for t in range(2):
        for s in range(2):
            got = [dump[w('RN%d%d' % (t, s))], dump[w('RV%d%d' % (t, s))],
                   dump[w('RK%d%d' % (t, s))]] + \
                  [dump[w('RI%d%d' % (t, s)) + k] for k in range(len(ctl[s]) - 3)]
            check(got == [iword(v) for v in ctl[s]],
                  'READ(10) in CHI call %d, sample %d: NOBS, INTOV, NOINT, INTER = %s, as '
                  'WRITE(10) wrote them in the main' % (t + 1, s + 1, ctl[s]))
            obp = [dump[w('OBP%d%d' % (t, s)) + k] for k in range(nobs[s])]
            rb = [dump[w('RB%d%d' % (t, s)) + k] for k in range(nobs[s])]
            bad = [k for k in range(nobs[s]) if obp[k] != rb[k]]
            check(not bad and any(obp), 'READ(12) in CHI call %d, sample %d: all %d words '
                  'bit for bit as WRITE(12) wrote OBSERP%s'
                  % (t + 1, s + 1, nobs[s], (': differ at %s' % bad[:5]) if bad else ''))
    out = [l.rstrip('\n') for l in open(DECK + '.output')]
    cap = w('CAP')
    for t, (q, (l30, l8, head)) in enumerate(sorted(POOLED.items())):
        for j, no in enumerate((l30, l8)):
            got = decode_line([dump[cap + 17 * (2 * t + j) + i] for i in range(17)]).rstrip()
            want = out[no - 1].rstrip()
            ok = len(got) == len(want) and all(p in ('?', o) for p, o in zip(want, got))
            check(ok, 'test %d pooled, PRINT %s on the model: %r, output line %d %r'
                  % (q, ('30', '8')[j], got, no, want))
        pr = printed_freqs(out, head)
        fr = [fword(D(x.rstrip('.'))) for x in pr]
        got = [dump[w('FRQ%d' % t) + k] for k in range(len(pr))]
        diff = {}
        for k in range(len(pr)):
            if got[k] != fr[k]:
                gv = fp_value(got[k])
                diff[k + 1] = (pr[k], int(gv) if gv is not None and gv == int(gv) else '%016x' % got[k])
        for row, (p_, m_) in sorted(diff.items()):
            print('FINDING test %d pooled FREQUENCY row %d: printed %s, the model counts %s'
                  % (q, row, p_, m_))
        total = sum(fp_value(x) or 0 for x in got)
        check(len(pr) == 40 and diff == FREQ_DIFFER[q] and total == sum(nobs),
              'test %d pooled FREQUENCY, counted on the model from the words READ(12) brought '
              'back: %d of 40 intervals as printed, the rest the pinned FINDING %s; %s counted '
              '(want %d)' % (q, 40 - len(diff), sorted(FREQ_DIFFER[q]), total, sum(nobs)))
    # ---- the layout in the image ----
    disk = w('DISKIM')
    tab = w('FIOTAB') + 1

    def slots(arc):
        return slot_of(arc)
    want_recs = {
        10: [[iword(v) for v in ctl[s]] for s in range(2)],
        12: [[dump[w('OBP1%d' % s) + k] for k in range(nobs[s])] for s in range(2)],
        14: [],
        77: [src[:LIMIT_N - 1]],
        15: [src[:2]],
        16: [src[:20], src[:2], 'MARK'],
    }
    off = 0
    for n in SYN_SIZES:
        want_recs[14].append(src[off:off + n])
        off += n
    for i, (u, a0, n) in enumerate(FILES):
        e = tab + 8 * i
        entry = (val(dump[e + 1]), val(dump[e + 2]), val(dump[e + 5]), val(dump[e + 6]))
        recs, probs = parse_file(dump, disk, entry, slots)
        check(not probs, 'unit %d: the image as the CHOSEN layout (end of data at arc %d word '
              '%d)%s' % (u, entry[2], entry[3], (': ' + '; '.join(probs[:4])) if probs else ''))
        check(recs == want_recs[u], 'unit %d: %d records reassembled from the image, sizes %s, '
              'as written (want %s)' % (u, len(recs), [len(x) for x in recs],
                                        [len(x) for x in want_recs[u]]))
    # ---- synthetic ----
    rd = lambda name, n: [dump[w(name) + k] for k in range(n)]
    check(rd('DST1', 300) == src[:300], 'unit 14: record 1 (300 words) read back')
    check(rd('DST2', 5) == src[300:305], 'unit 14: record 2 under a 5-word list (the rest, '
          'across an arc, spaced over)')
    check(rd('DST3', 1000) == src[600:1600], 'unit 14: record 3 (1000 words, two arc '
          'crossings) read back whole')
    check(rd('DST5', 1) == src[2040:2041], 'unit 14: record 5 (1 word; its control word on '
          'an arc\'s last word) after record 4 spaced over by an empty list')
    es = [hw(dump[w('ESNAP') + k]) for k in range(12)]
    check(es[7:] == [6, 7, 8, 9, 11], 'FLIBER counts after: BACKSPACE at unit 16\'s start '
          '(6), a READ meeting the mark (7), BACKSPACE at the start again (8), a READ past the '
          'second mark (9), END FILE 99 and BACKSPACE 99 (11): %s' % es[7:])
    es = es[:7]
    check(es == [0, 1, 2, 3, 4, 4, 5], 'FLIBER counts after: the reads (0), a READ past the end '
          '(1), a list longer than its record (2), unit 15 rewritten shorter and read past its new '
          'end, onto the old record (3), unit 77\'s 1023rd word beyond its 2 arcs (4), the 1022 '
          'read back (4), REWIND 99 (5): %s' % es)
    for name, a, n, what in (
            ('DB1', 1020, 7, 'the record after the mark, READ again after one BACKSPACE'),
            ('DB2', 20, 1000, 'record 2, over two arcs, after five BACKSPACEs (one the mark)'),
            ('DB3', 20, 3, 'record 2 again, a short list, after one'),
            ('DB4', 0, 20, 'record 1 after two')):
        check(rd(name, n) == src[a:a + n], 'unit 16: ' + what)
    check(rd('DST7', LIMIT_N - 1) == src[:LIMIT_N - 1], 'unit 77: the 1022 words that fit, '
          'read back whole after the abnormal end')
    print('check_fortran_iocs_bin: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
