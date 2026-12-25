#!/usr/bin/env python3
"""check_fortran4_smac.py [--sub OLD NEW] -- the FORTRAN IV compiler's PH1 as
SMAC I generators (strap/fortran4/ph1.smac), run by both SMACs.

>>> RECONSTRUCTIONS throughout: the compiler, ph1.smac and both SMACs.  The
>>> reference is the compiler's own Python PH1, smac1.py; agreement says
>>> nothing of what IBM's generators were. <<<

The programs are the five real decks (NECKLACE card 44 as
check_fortran4_decks.py has it), C22-6751's example programs, and CALLS below.

  Host: smacgen.py writes each program unit as SMAC I statements; strap/smac.py
    with ph1.smac must give smac1.py's STRAP card for card, comments left out,
    and strap2 the same punched cards from it.  Every operation must occur.
  7030: decks/smac7030_shell.strap with the generators in core (compiled by
    smac7030_build.py) must give the same cards from the same statements.
  Compiled there too: the 7030 SMAC with its special library compiles ph1.smac,
    and each generator must be smac7030_build.py's word for word.

Constants, labels and storage are cards smacgen.py writes itself; they pass
through SMAC and test nothing but that.

A LIMIT FOUND: smac7030_build.py cannot store a skeleton that holds a ";"
(strap_asm ends the text there).  smac1.py now puts a call's two VFs on two
cards; the punched cards of the 60 units looked at did not change.

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL: 62 units, 14,814 cards in, 23,203 out.

INJECTIONS into ph1.smac, OBSERVED 2026-12-24 (--sub; the control, a blank in a
comment, passes):
  S1 MCALL's arguments taken two at a time, not three: smac.py refuses it
     (SmacError, no verdict).
  S2 a floating point quotient not normalized: 13 FAILs, every program on the
     host and on the 7030.
  S3 the NOP after the first branch of a computed GO TO's table left out: 10
     FAILs, all programs but HOTFLO, which has no computed GO TO.
"""
import glob
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import check_fortran4_language as language                       # noqa: E402
import check_smac7030 as c                                       # noqa: E402
import smac                                                      # noqa: E402
import check_fortran4_decks as D                                  # noqa: E402
import fortran4                                                  # noqa: E402
from fortran4 import assembly, smacgen                           # noqa: E402


# branches on a value that a call leaves in the accumulator
CALLS = '''
      LOGICAL LF
      IF (LF(X).OR.LF(Y)) GO TO 1
      IF (F(X)) 1,2,3
    1 STOP
    2 X=1.
    3 STOP
      END
'''
ROOM = 6000                 # cards in and out that a run's core has room for


def batches(units):
    """[(cards in, cards out)], units together while they fit."""
    out = [([], [])]
    for s, w in units:
        if out[-1][0] and len(out[-1][0]) + len(out[-1][1]) + len(s) + len(w) > ROOM:
            out.append(([], []))
        out[-1][0].extend(s)
        out[-1][1].extend(w)
    return out


def groups():
    """[(name, units)]: C22-6751's example programs, then the real decks."""
    sources = [p['source'] for p in language.PROGRAMS.values()] + [language.COMPILED, CALLS]
    out = [('C22-6751', [u for s in sources for u in language.J.compile_text(s)])]
    return out + [(n, fortran4.compile_deck(cards)) for n, cards in decks()]


def decks():
    for path in sorted(glob.glob(os.path.join(D.DECKS, '*.cards'))):
        name = os.path.basename(path)[:-6]
        cards = [l.rstrip('\n') for l in open(path)]
        for (d, k), (old, new) in D.CHANGED.items():
            if d == name:
                cards[k - 1] = cards[k - 1].replace(old, new)
        yield name, cards

def main():
    edit = lambda text: text                                     # noqa: E731
    if '--sub' in sys.argv:
        old, new = (x.encode().decode('unicode_escape') for x in sys.argv[-2:])
        orig = open(os.path.join(smacgen.HERE, 'ph1.smac')).read()
        assert orig.count(old) == 1, orig.count(old)
        edit = lambda text: text.replace(old, new)               # noqa: E731
    lib = smacgen.library(edit)
    jobs, used = [], set()
    for name, units in groups():
        both, bad = [], []
        for u in units:
            s, w = smacgen.smac_cards(u.ph23), smacgen.strap_cards(u.strap)
            got = smac.expand(lib, '\n'.join(s))
            if got != w:
                k = next((i for i, (a, b) in enumerate(zip(got, w)) if a != b), min(len(got), len(w)))
                bad.append('%s card %d: %r, want %r' % (u.name, k, got[k:k + 1], w[k:k + 1]))
            elif images(smacgen.strap_text(got)) != images(u.strap):
                bad.append(u.name + ': its punched cards differ')
            both.append((s, w))
        src, want = (sum((x[i] for x in both), []) for i in (0, 1))
        used |= {re.split('[, ]', x[9:])[0] for x in src if x[0] != '*'}
        c.result(not bad, '%s on the host: %d units, %d cards in, %d out, as smac1.py writes them%s'
                 % (name, len(units), len(src), len(want), '' if not bad else
                    ' -- %d not; %s' % (len(bad), '; '.join(bad[:2]))))
        jobs += [('%s, part %d' % (name, k), *b) for k, b in enumerate(batches(both), 1)]
    c.result(set(lib.gens) <= used, 'every one of the %d operations is used%s'
             % (len(lib.gens), '' if set(lib.gens) <= used else ': not ' + ' '.join(set(lib.gens) - used)))
    if not c.FULL:      # on the model (not the emulator): the smallest run alone
        jobs = [min(jobs, key=lambda j: len(j[1]) + len(j[2]))]
        print('INFO one run of the 7030 SMAC, %s; SMAC7030_FULL=1 makes them all' % jobs[0][0])
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, src, want) in enumerate(jobs):
            m = 'StretchFortran4Smac%dTb' % i
            c.STEPS[m] = 400000000
            h, qerr, got, note = c.run_7030(m, lib, src, len(want) + 20, tmp)
            c.compare('%s on the 7030 SMAC (QERR %s)' % (name, qerr), got, want, note)
        if not c.FULL:
            print('%d checks failed' % c.fails if c.fails else 'ALL CHECKS PASSED')
            return 1 if c.fails else 0
        cards = [l for _, text in lib.sources for l in text.splitlines()]
        gens = [lib.gens[ops[0]] for ops, _ in lib.sources]
        q = c.build.shell_symbols()
        room = 5 + sum(2 * c.build.compile_generator(g, q, lib).count('\n') for g in gens)
        c.STEPS['StretchFortran4SmacGTb'] = 400000000
        res = c.run_7030('StretchFortran4SmacGTb', c.SPECIAL, cards, room, tmp)
        c.compare_images('ph1.smac compiled by the 7030 SMAC', res, gens, lambda g: lib)
    print('%d checks failed' % c.fails if c.fails else 'ALL CHECKS PASSED')
    return 1 if c.fails else 0


def images(strap):
    return assembly.assemble(strap).punch.images(clock=0)


if __name__ == '__main__':
    sys.exit(main())
