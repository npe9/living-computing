#!/usr/bin/env python3
"""check_fortran4_7030_model.py [--sub PHASE OLD NEW] -- the five phases of the 7030
FORTRAN IV compiler by way of run_program.sh, so on the Bluespec model as on the
emulator (emu/with_emu.sh): one small subroutine through all of them, each phase
given the words the last one left.  The other checks (check_fortran4_7030_ph*.py,
_chain.py, _lpc.py) run the emulator's binary itself on 78 program units.

The program is OURS.  It has a COMMON with DATA, a statement function, an array with a
variable dimension, a DO, an IF of each kind, a call, a FORMAT and a WRITE, so that every
table of the compiler has something in it.

>>> RECONSTRUCTIONS on both sides, one written from the other: agreement says nothing of
>>> IBM's compiler. <<<

GREEN 2026-12-25 on the emulator, 458,837 instructions in all; NOT YET RUN ON THE BLUESPEC
MODEL.

INJECTION, OBSERVED (--sub ph23 'LV, $12, KAXC' 'LV, $12, KLXC': a dummy array's address
loaded, not added): PH23 FAIL and PH1 FAIL, which is given PH23's words; the other 3 pass.
"""
import os
import re
import subprocess
import sys
import tempfile

import check_fortran4_7030_lib as L
from fortran4 import deck, smacgen

CARDS = L.program('''
SUBROUTINE TRY(A,N,S)
COMMON /BLK/T(3),U
DATA T(2)(1.5,2.E-3)
DIMENSION A(N,4)
SQ(X) = X*X
S = 0.
DO 10 I=1,N
IF (A(I,2)-T(3)) 5,10,10
5 S = S+SQ(A(I,1))+T(2)**3
10 CONTINUE
IF (S.GT.U.AND.N.NE.0) CALL OUT(S,3HEND)
WRITE (6,20) S,(T(I),I=1,3)
20 FORMAT (6H SUM =,4F10.3)
RETURN
END
''')
BSV = os.path.join(L.HERE, '..', 'bsv')
STEPS = 100000000                       # a runaway cap, in clocks on the model


def run(name, words, first, count, tmp, edit):
    """A phase over words in core, by run_program.sh; its core from `first`."""
    p = L.phase(name, edit)
    data = {**words, **{a: words.get(a, w) for a, w in p.words.items()}}
    module = 'StretchFortran47030%sTb' % name.capitalize()
    path = os.path.join(tmp, module + '.strap')
    with open(path, 'w') as fh:
        fh.write('\n'.join(L.data_cards(data, zeros=True)
                           + ['        SLC, 300.0', 'START   B, %d.0' % p.word('START'), '        END, START']) + '\n')
    args = [os.path.join(L.HERE, 'run_program.sh'), path, module, 'DUMP=%d,%d' % (first, count),
            'STEPS=%d' % STEPS, 'FASTLOAD=' + os.path.join(tmp, module + '.hex'),
            'DONE:%d=0x%x' % (p.word('DONE'), 1 << 46)]
    r = subprocess.run(args, capture_output=True, text=True, cwd=L.HERE)
    for n in os.listdir(BSV):           # by exact name, never a glob
        if n in (module + '.bsv', module + '_sim', module + '_sim.so'):
            os.remove(os.path.join(BSV, n))
    out = r.stdout + r.stderr
    mem = {int(a): int(v, 16) for a, v in re.findall(r'MEMDUMP (\d+) ([0-9a-f]+)', out)}
    ok = re.search(r'^PASS DONE', out, re.M) is not None and 'step cap' not in out
    return p, mem, None if ok else out[-600:]


def main():
    edits = dict.fromkeys(L.PHASES, lambda t: t)
    if '--sub' in sys.argv:
        k = sys.argv.index('--sub')
        edits[sys.argv[k + 1]] = L.substitution(['--sub'] + sys.argv[k + 2:])
    u = deck.Unit(1, CARDS)
    p = L.phase('ph3', edits['ph3'])
    a, b = p.word('TEXTA'), p.word('TEXTB')
    words = {a + k: w for k, w in enumerate(L.card_words(CARDS))}
    words[p.word('NCARDS')] = len(CARDS) << 46
    with tempfile.TemporaryDirectory() as tmp:
        for name in L.PHASES[:4]:
            want = getattr(u, name)
            size = len(L.record_words(want))
            p, mem, why = run(name, words, b, size + 40, tmp, edits[name])
            got = L.record_lines(mem, b) if not why else []
            L.result(got == want, '%s: %d records%s' % (name.upper(), len(want), '' if got == want else
                                                      ': ' + (why or L.difference(got, want))))
            words = {a + k: mem[b + k] for k in range(size)} if not why else \
                {a + k: w for k, w in enumerate(L.record_words(want))}
        want = smacgen.smac_cards(u.ph23)
        p, mem, why = run('ph1', words, b, 10 * len(want) + 11, tmp, edits['ph1'])
        got = []
        for k in range(len(want) + 1 if not why else 0):
            t = b''.join(mem[b + 10 * k + j].to_bytes(8, 'big') for j in range(10))
            got.append(''.join(L.INV7.get(c, '?') for c in t).rstrip())
        # behind the last card is a zero word, then what the cards moved down left
        L.result(got[:-1] == want and mem[b + 10 * len(want)] == 0,
                 'PH1: %d SMAC cards%s' % (len(want), '' if got[:-1] == want else ': ' + (why or L.difference(got, want))))
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
