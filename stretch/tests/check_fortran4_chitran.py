#!/usr/bin/env python3
"""check_fortran4_chitran.py [--sub MODULE OLD NEW] -- CHITRAN (AD0646577,
NWL Dahlgren 1967) COMPILED by strap/fortran4, loaded by tests/fortran4_job.py,
RUN on its transcribed cards and tape 4156, and its printed output compared
line by line with the report's (decks/fortran/ad0646577_chitran.*, all read in
the ink).

All 16 program units are compiled from their cards; the library is
decks/fortran_lib's as it stands, FISIP and the job's ends included.
SCAFFOLD: the loader, and cards, tape, disk and printer as core images
(fortran4_job.py).

THE RUN ends as the program is written to: the main goes back to READ 400
after its two transformations and the system reader is out of cards, a good
stop (C22-6751 p.23).  The library's FIEOF then prints EOF ON $READER, as
BI-CHI's report shows; CHITRAN's report does not show that line.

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
  - EVERY FREQUENCY CELL of the eight tests is the report's.  (Until the
    library's input conversion rounded, 2026-12-24, ten lines of tests 1 and 4
    had an observation on an interval's edge one interval off.)

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL: 2,785,896 instructions.

INJECTIONS, OBSERVED 2026-12-24 (--sub; the numbers are
check_fortran4_language.py's list): caught by
  I1  truncation by one add of a zero with exponent 38: 2 FAILs (208 lines).
  I3  a DO that stops before its last value: 3 FAILs (341 lines).
The rest change nothing here.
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
EOF = '0 EOF ON $READER'
# Pinned: output lines (1 up, #PAGE lines not counted) that differ.
FREQ_LINES = {30, 35, 37, 49, 51, 84, 111, 127, 145, 153, 173, 175, 217, 218, 224, 226, 243, 247,
              259, 291, 302, 324, 333, 336, 348, 350}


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


def compare(check, got):
    """The printed lines against the report's."""
    want = [l for l in read('.output') if not l.startswith('#')]
    check(got[-1:] == [EOF], 'the last line is the library\'s %r' % EOF)
    got = got[:-1]
    check(len(got) == len(want) + sum(OMITTED.values()), '%d lines before it, the report has %d'
          % (len(got), len(want)))
    at, same, freq, bad = 0, 0, set(), []
    for k, w in enumerate(want, 1):
        g = got[at] if at < len(got) else ''
        at += 1 + OMITTED.get(k, 0)
        if matches(w, g):
            same += 1
        elif close(w, g):
            freq.add(k)
            print('FINDING line %d: printed %s; here %s' % (k, ' '.join(w.split()), ' '.join(
                y for x, y in zip(w.split(), g.split()) if not matches(x, y))))
        else:
            bad.append(k)
            print('DIFFERS line %d:\n  printed %s\n  here    %s' % (k, w, g))
    check(not bad, '%d lines as the report prints them, %d not: every FREQUENCY cell of the eight '
          'tests agrees' % (same, len(bad)) if not bad else '%d lines differ' % len(bad))
    check(freq == FREQ_LINES, '%d lines differ in a last digit by FREQ, the pinned ones%s'
          % (len(freq), '' if freq == FREQ_LINES else ' -- %s' % sorted(freq ^ FREQ_LINES)))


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
    job = J.Job(units, cards=read('.data'), tape=read('.tape4156'), files=FILES)
    print('LOADED: programs %d-%d, blank common %d, library routines %s'
          % (33, job.end, job.blank, ' '.join(job.needed)))
    job.run('StretchFortran4ChitranTb', [(J.PRINT, 17 * 400)])
    check(job.halted and job.stop == 'no more cards', 'ran to %s (%s steps)' % (job.stop, job.steps))
    if not job.halted:
        print(job.out[-600:])
        return 1
    compare(check, job.lines())
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
