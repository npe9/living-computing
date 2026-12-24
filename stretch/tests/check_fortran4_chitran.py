#!/usr/bin/env python3
"""check_fortran4_chitran.py [--as-is | --rounded] [--sub MODULE OLD NEW] --
CHITRAN (AD0646577, NWL Dahlgren 1967) COMPILED by strap/fortran4, loaded by
tests/fortran4_job.py, RUN on its transcribed cards and tape 4156, and its
printed output compared line by line with the report's
(decks/fortran/ad0646577_chitran.*, all read in the ink).

All 16 program units are compiled from their cards; nothing of the program is
hand-made.  The library is decks/fortran_lib's (ALOG, ATAN, FREQ, BOOL,
IOCS).  SCAFFOLD: the loader, and cards, tape, disk and printer as core
images (fortran4_job.py; the job through BSS and MCP is not this check).
STAND-IN: the initializing routine, which does nothing.

THE RUN ends as the program is written to: the main goes back to READ 400
after its two transformations and the system reader is out of cards, a good
stop (C22-6751 p.23).

THE COMPARISON.  Every printed line, carriage character and all, must be the
transcription's; a '?' there (an illegible digit) matches anything.
  - Four lines are printed that the report does not reproduce: tests 2 and 6
    print IDENT and FORMAT 7 before CALL TRAN and again after it (CHI cards
    after 27), and the first pair falls on a page of its own
    (ad0646577_chitran.output_notes.tsv, PDF p.34 and the like).
  - FREQ_LINES differ only in a last digit of CHI SQU CONTR or THEO FR, or in
    CHISQUARE, their sum: FREQ here is the normal distribution function and
    NWL's is not exactly (fortran_bss_plan.md R3 finding 1).  Each number must
    be within 0.0011, CHISQUARE within 0.0005.
  - EDGE_LINES, tests 1 and 4: observations that lie exactly on an interval's
    edge.  11.4 (twice) and 22.8 fall one interval lower in the report than
    here.  A FINDING ABOUT THE LIBRARY'S INPUT CONVERSION, settled below.

THE SECOND RUN (--rounded) IS AN EXPERIMENT, on a copy of the library's text:
iocs_in.strap's F conversion ends with a truncating /(N) by a power of ten;
the copy ends with D/(N) and STORE ROUNDED.  Then EVERY FREQUENCY cell of all
eight tests is the report's (EDGE_LINES is empty) and only FREQ_LINES remain.
So the report's bins need input converted to the nearest 48-bit number and
arithmetic that truncates, as tests/study_chitran_bin_edges.py had inferred
on the host for tests 1-4; it holds for the program's own statements in the
compiler's code.  decks/fortran_lib is not changed here.

GREEN RUN 2026-12-24, on the functional emulator (stretch/emu) only, NOT YET
RUN ON THE BLUESPEC MODEL: as is, 2,769,681 instructions; rounded, 2,771,166.

INJECTIONS, OBSERVED 2026-12-24 (--as-is --sub; the numbers are
check_fortran4_language.py's list).  Caught:
  I1  fixed point truncation that leaves ten bits below the point: 2 FAILs,
      142 lines as printed, 208 not.
  I3  a DO that stops before its last value: 3 FAILs (97 lines printed).
NOT CAUGHT HERE, I2 and I4-I14: CHITRAN has no array of two dimensions, no
**, no fixed point product, and so on; the language check or
check_fortran4_reports.py catches each but I11.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import fortran4_job as J                                         # noqa: E402
from check_fortran4_language import inject                       # noqa: E402

DECK = os.path.join(HERE, '..', 'decks', 'fortran', 'ad0646577_chitran')
FILES = [(12, 2899), (10, 101)]                 # the deck's 12B and 10B IOD cards
# (after this output line, how many printed lines the report leaves out)
OMITTED = {51: 2, 226: 2}
# Pinned: output lines (1 up, #PAGE lines not counted) that differ.
EDGE_LINES = {
    35: ' 11.4000 8. IXXXXXXXX 1.271 8.0 11.887',
    36: ' 12.3500 20. IXXXXXXXXXXXXXXXXXXXX 3.937 20.0 12.879',
    47: ' 22.8000 2. IXX', 48: ' 23.7500 3. IXXX',
    145: ' -1.5453 10. IXXXXXXXXXX 0.456 10.0 12.375',
    146: ' -1.0703 16. IXXXXXXXXXXXXXXXX 0.676 16.0 13.032',
    169: ' 9.8547 2. IXX', 170: ' 10.3297 3. IXXX',
}
EDGE_CHISQ = {51: '0CHISQUARE = 33.516786 WITH 12 DEGREES OF FREEDOM.',
              175: '0CHISQUARE = 69.355287 WITH 23 DEGREES OF FREEDOM.'}
FREQ_LINES = {30, 35, 37, 49, 51, 84, 111, 127, 145, 153, 173, 175, 217, 218, 224, 226, 243, 247,
              259, 291, 302, 324, 333, 336, 348, 350}
ROUNDED = [('''        /(N), IOP10($5)
IOVST   LV, $6, IOITM
        ST(U), 0($6)
''', '''        DL(N), $L                       !EXPERIMENT: the right half zero
        D/(N), IOP10($5)
        LV, $6, IOITM
        SRD(N), 0($6)                   !rounded
        B, IOVSS
IOVST   LV, $6, IOITM
        ST(U), 0($6)
IOVSS   NOP
''')]


def read(ext):
    return [l.rstrip('\n') for l in open(DECK + ext)]


def matches(want, got):
    return len(want) == len(got) and all(w in ('?', g) for w, g in zip(want, got))


def close(want, got):
    """The same but for numbers in their last places."""
    a, b = want.split(), got.split()
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if matches(x, y):
            continue
        if not (re.fullmatch(r'-?[\d?]*\.[\d?]+', x) and re.fullmatch(r'-?\d*\.\d+', y)):
            return False
        tol = {3: 0.0011, 6: 0.0005}.get(len(x) - x.index('.') - 1)
        readings = [x]
        while '?' in readings[0]:
            readings = [r.replace('?', d, 1) for r in readings for d in '0123456789']
        if tol is None or all(abs(float(r) - float(y)) > tol for r in readings):
            return False
    return True


def main():
    args, fails = sys.argv[1:], []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    if '--sub' in args:
        i = args.index('--sub')
        inject(*args[i + 1:i + 4])
    units = J.fortran4.compile_deck(read('.cards'))
    check(len(units) == 16, '%d program units compiled' % len(units))
    want = [l for l in read('.output') if not l.startswith('#')]
    runs = [('as is', ()), ('rounded', ROUNDED)]
    if '--as-is' in args or '--rounded' in args:
        runs = runs['--rounded' in args:][:1]
    for name, sub in runs:
        job = J.Job(units, cards=read('.data'), tape=read('.tape4156'), files=FILES, lib_sub=sub)
        if name == 'as is':
            print('LOADED: programs %d-%d, blank common %d, library routines %s'
                  % (33, job.end, job.blank, ' '.join(job.needed)))
        job.run('StretchFortran4Chitran%sTb' % ('' if not sub else 'R'), [(J.PRINT, 17 * 400)])
        check(job.halted and job.stop == 'no more cards',
              '%s: ran to %s (%s steps)' % (name, job.stop, job.steps))
        if not job.halted:
            print(job.out[-600:])
            continue
        got = job.lines()
        check(len(got) == len(want) + sum(OMITTED.values()), '%s: %d lines printed, the report has %d'
              % (name, len(got), len(want)))
        at, same, edge, freq, bad = 0, 0, {}, set(), []
        for k, w in enumerate(want, 1):
            g = got[at] if at < len(got) else ''
            at += 1
            if matches(w, g):
                same += 1
            elif close(w, g):
                freq.add(k)
            else:
                edge[k] = g
            at += OMITTED.get(k, 0)
        for k in sorted(freq):
            print('FINDING %s line %d: printed %s; here %s'
                  % (name, k, ' '.join(want[k - 1].split()), ' '.join(diff(want, got, k))))
        pin = {} if sub else {**EDGE_LINES, **EDGE_CHISQ}
        for k, g in sorted(edge.items()):
            t = ' '.join(g.split())
            ok = ' '.join(pin.get(k, '').split()) == t
            print('%s %s line %d: printed %s; here %s'
                  % ('FINDING' if ok else 'DIFFERS', name, k, ' '.join(want[k - 1].split()), t))
            if not ok:
                bad.append(k)
        check(not bad and set(edge) == set(pin),
              '%s: %d lines as the report prints them; %d with an interval count that differs, '
              '%s' % (name, same, len(edge), 'the pinned ones' if pin else 'none expected'))
        pinned = FREQ_LINES if sub else FREQ_LINES - set(pin)
        check(freq == pinned, '%s: %d lines differ in a last digit by FREQ, the pinned ones%s'
              % (name, len(freq), '' if freq == pinned else ' -- %s' % sorted(freq ^ pinned)))
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


def diff(want, got, k):
    g = got[k - 1 + sum(n for after, n in OMITTED.items() if after < k)]
    return [y for x, y in zip(want[k - 1].split(), g.split()) if not matches(x, y)]


if __name__ == '__main__':
    sys.exit(main())
