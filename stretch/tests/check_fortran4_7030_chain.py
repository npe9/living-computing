#!/usr/bin/env python3
"""check_fortran4_7030_chain.py [ALL] -- the whole 7030 FORTRAN IV compiler, one run
after another: a program unit's source cards to PH3, its text to PH2-1, and so on
through PH2-2, PH2-3 and PH1's tables; PH1's cards to the 7030 SMAC
(decks/smac7030_shell.strap) with the generators of strap/fortran4/ph1.smac; and
what comes out against the host compiler's STRAP II source.  Nothing of the
host's goes in between: each program has the words the last one left in core.

CHITRAN's 16 units; with ALL also C22-6751's example programs, the other four
decks, HAS and IMSCAT.

>>> RECONSTRUCTIONS throughout.  Agreement with the host compiler says nothing of
>>> IBM's. <<<

GREEN 2026-12-25 by emu/with_emu.sh: CHITRAN 1,799 SMAC cards and 3,124 STRAP II cards;
ALL 78 units, 20,817 and 31,171.  The phases run on the emulator's binary itself.  NOT YET RUN ON THE
BLUESPEC MODEL.
"""
import os
import sys
import tempfile

import check_fortran4_7030_lib as L
import check_fortran4_smac as S
import check_smac7030 as c
from fortran4 import smacgen


def moved(res, prog, at, words=None):
    """The output of a run as the next one's input: its words, from `at`."""
    out, a, b = {}, at, prog.word('TEXTB')
    while True:
        out[a] = res.mem[b]
        step = (res.mem[b] >> 14) & 0x3FFFF
        if not res.mem[b] >> 40:
            return out
        for k in range(1, step):
            out[a + k] = res.mem[b + k]
        a, b = a + step, b + step


def compile_unit(progs, u):
    """(the SMAC cards PH1 leaves, instructions, None), or (None, _, what failed)."""
    p = progs['ph3']
    a, b, e = (p.word(x) for x in ('TEXTA', 'TEXTB', 'TEXTE'))
    words = {a + k: w for k, w in enumerate(L.card_words(u.cards))}
    words[p.word('NCARDS')], words[p.word('FCARD')] = len(u.cards) << 46, u.first << 46
    steps = 0
    for name in L.PHASES[:4]:
        p = progs[name]
        r = L.run(p, words, [(b, e - b)])
        steps += r.steps
        if not r.done:
            return None, steps, '%s: code %d at card %d' % (name, r.err, r.card)
        words = moved(r, p, a)
    p, b = progs['ph1'], max(words) + 1
    words[p.word('OUTFIL')] = b << 46
    r = L.run(p, words, [(b, e - b), (p.word('OUTCNT'), 1)])
    steps += r.steps
    if not r.done:
        return None, steps, 'ph1: code %d' % r.err
    out = []
    for k in range(r.mem[p.word('OUTCNT')] >> 46):
        t = b''.join(r.mem[b + 10 * k + j].to_bytes(8, 'big') for j in range(10))
        out.append(''.join(L.INV7[x] for x in t).rstrip())
    return out, steps, None


def main():
    everything = 'ALL' in sys.argv
    us = [(n, u) for n, u in L.units() if everything or n.startswith('ad0646577_chitran')]
    progs = {n: L.phase(n) for n in L.PHASES}
    bad, steps, both = [], 0, []
    for name, u in us:
        got, n, why = compile_unit(progs, u)
        steps += n
        if why:
            bad.append('%s: %s' % (name, why))
            continue
        both.append((got, smacgen.strap_cards(u.strap)))
    L.result(not bad, '%d units, %d source cards, through the five phases: %d SMAC cards, %d instructions%s'
             % (len(us), sum(len(u.cards) for _, u in us), sum(len(x) for x, _ in both), steps,
                ''.join('\n  ' + b for b in bad[:5])))
    lib = smacgen.library()
    c.fails = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, (src, want) in enumerate(S.batches(both), 1):
            m = 'StretchFortran47030Chain%dTb' % k
            c.STEPS[m] = 400000000
            _, err, got, note = c.run_7030(m, lib, src, len(want) + 20, tmp)
            c.compare('part %d: PH1\'s cards on the 7030 SMAC (QERR %s): the host compiler\'s STRAP II'
                      % (k, err), got, want, note)
    L.fails += c.fails
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
