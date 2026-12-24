#!/usr/bin/env python3
"""check_fortran4_decks.py -- the five real 7030 FORTRAN IV decks
(decks/fortran/) through strap/fortran4, on the host only.

  - PH3's statement kinds against tests/verify_fortran_decks.py's
    classifier, written for the transcriptions and independent of the
    compiler, over every statement of the five decks.
  - Every program unit compiles; strap/strap2 assembles it with no message;
    strap_asm gives the same words (the relocation pseudo-ops, which it does
    not have, taken out: strap/fortran4/assembly.py).
Nothing is run: tests/check_fortran4_chitran.py does that.

ONE CARD IS CHANGED: NECKLACE card 44 punches a semicolon, (FE(I),I=1;N),
confirmed at 600 dpi (decks/fortran/README.md); the semicolon is not in the
48-character set, and PH3 refuses it.  Whatever IBM's compiler made of the
card, here it is read as a comma.

INJECTIONS, OBSERVED 2026-12-24 (--sub MODULE OLD NEW, in the process only):
  D1 PH3 takes no format array in READ f: 2 FAILs, BI-CHI's kinds and compile.
  D2 a FUNCTION's result keeps the function's name as its symbol: 14 FAILs,
     every FUNCTION (the symbol is ENTER's too).
  D3 assembly.PunchC's workaround off: 14 FAILs, strap2's punch stops.
  D4 the test for an assignment left out: RecursionError, no verdict.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import fortran4                                                  # noqa: E402
from fortran4 import assembly, syntax                            # noqa: E402
import verify_fortran_decks as V                                 # noqa: E402

DECKS = os.path.join(HERE, '..', 'decks', 'fortran')
CHANGED = {('la3115_necklace', 44): ('I=1;N', 'I=1,N')}
UNITS = {'ad0646577_chitran': 16, 'ad0663887_bichi': 1, 'ad0665291_kolmogorov': 1,
         'la3115_necklace': 5, 'la3428_hotflo': 7}


def main():
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    if '--sub' in sys.argv:
        from check_fortran4_language import inject
        i = sys.argv.index('--sub')
        inject(*sys.argv[i + 1:i + 4])
    classify = V.Deck.__new__(V.Deck)
    for path in sorted(glob.glob(os.path.join(DECKS, '*.cards'))):
        name = os.path.basename(path)[:-6]
        cards = [l.rstrip('\n') for l in open(path)]
        for (d, k), (old, new) in CHANGED.items():
            if d == name:
                assert old in cards[k - 1]
                cards[k - 1] = cards[k - 1].replace(old, new)
        n, bad = 0, []
        for ctl, first, sub in fortran4.split_deck(cards):
            if ctl is not None and 'SUBTYPE,FORTRAN' not in ctl:
                continue
            for k, _, text in syntax.statements(sub, first):
                n += 1
                sq = text.replace(' ', '')
                want = 'FORMAT' if sq.startswith('FORMAT(') else \
                    classify.classify(V.hollerith_strip(text)[0].replace(' ', ''))[0]
                try:
                    kind = syntax.parse(text, k)[0]
                except fortran4.CompileError as e:
                    kind = str(e)
                if kind != want:
                    bad.append('card %d: %s, want %s' % (k, kind, want))
        check(not bad, '%s: %d statements, the kinds as verify_fortran_decks.py classifies them%s'
              % (name, n, ' -- ' + '; '.join(bad[:4]) if bad else ''))
        try:
            units = fortran4.compile_deck(cards)
        except fortran4.CompileError as e:
            check(False, '%s: %s' % (name, e))
            continue
        check(len(units) == UNITS[name], '%s: %d program units' % (name, len(units)))
        for u in units:
            try:
                words = assembly.assemble(u.strap).image.words
            except AssertionError as e:
                check(False, '%s %s: %s' % (name, u.name, e))
                continue
            d = assembly.second_opinion(u.strap, words)
            check(not d, '%s %s: no message, %d words, the two assemblers agree%s'
                  % (name, u.name, len(words), ' -- %d differ' % len(d) if d else ''))
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
