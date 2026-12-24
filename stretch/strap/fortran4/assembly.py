"""assembly.py -- the STRAP step after the compiler: strap/strap2 assembles a
unit, and strap_asm gives a second opinion on the words."""
import re

import strap_asm
from strap2.cards import deck_cards
from strap2.pass1 import Pass1
from strap2.pass2 import Pass2
from strap2.punch import RINSTR_ROOM, Punch


class Pass2C(Pass2):
    """strap2's Pass 2 stops (TypeError in _punch_unit) at a CNOP that fills
    a half-word under PUNREL: it records nothing for OUTPUT about the unit.
    Here the filler is recorded as the instruction it is.  A workaround until
    strap/strap2, another stream's, does it (docs/fortran4_compiler.md)."""

    def cnop_b(self, unit, at, pending):
        before = self.running
        r = super().cnop_b(unit, at, pending)
        if self.rel and at != before and self.printed.get(unit) is None:
            self.printed[unit] = ('INSTR', before, at - before, 'CNOP')
        return r


class PunchC(Punch):
    """strap2's relocatable instruction card starts a new card at the unit's
    first bit, the rounding before it included; when a card fills up at a VF
    (25 bits, on half-word boundaries) that is not a half-word, and it stops
    with `unwritten`.  Here the rounding bits, zeros, are left behind.  A
    workaround, as Pass2C."""

    def rel_data(self, unit, at, nbits, value, instr, reloc):
        pad = -at % 32
        if instr and pad:
            start = self.ri_start if self.ri_bits else at + pad
            new = dict(self.ri_reloc)
            for b, side, reg in reloc:
                new[(b - start) // 32] = (side, reg)
            if not self.ri_bits or at != self.ri_start + self.ri_bits or \
                    self._ri_room(self.ri_bits + nbits, new) > RINSTR_ROOM:
                self._punch_ri(unit)
                if nbits <= pad:
                    return
                at, nbits, value = at + pad, nbits - pad, value & ((1 << (nbits - pad)) - 1)
        super().rel_data(unit, at, nbits, value, instr, reloc)

    def slc(self, unit, value=None):
        """strap2 leaves the common before the card in process goes out, so
        its loading base (column 10) says program for data of the last named
        common.  Here the card goes first."""
        if self.region is not None:
            self._punch(unit)
        super().slc(unit, value)


def assemble(source):
    """The Pass 2 object: .image.words, .punch.cards.  Raises on any message."""
    p1 = Pass1(deck_cards(source))
    p1.run()
    p2 = Pass2C(p1, None, 'N28-1081')
    p2.punch.__class__ = PunchC
    p2.run()
    bad = list(p2.msg.items)
    if bad or p2.comrec_errors() or p2.punch.unwritten:
        raise AssertionError('strap2: %r %r %r' % (bad[:5], sorted(p2.comrec_errors()),
                                                   p2.punch.unwritten))
    return p2


def second_opinion(source, words):
    """strap_asm on the same text.  It has none of the relocation pseudo-ops
    (PUNREL, PUNFPC, ENTER, PUNCDC, COMBLOCK, SLCRCOM), so those lines are
    taken out, and each common becomes reserved storage at its own address, 0
    up (its DATA words are not compared).  Returns the words that differ, the
    program's own (below LASTWRD) only."""
    out, com = ['        SLC, 0.0'], False
    for l in source.splitlines():
        op = re.match(r'[A-Z]*', l[8:].strip()).group() if l[:1] != '!' else ''
        if op in ('PUNREL', 'PUNFPC', 'ENTER', 'PUNCDC', 'COMBLOCK'):
            continue
        if op == 'SLCRCOM':
            out.append('        SLC, 0.0')
            com = True
            continue
        if com and op == 'DD':
            l = l[:8] + 'DR(N), (1)'
        out.append(l)
    got = strap_asm.assemble('\n'.join(out) + '\n').words
    return [(a, words.get(a, 0), got.get(a, 0)) for a in sorted(set(words) | set(got))
            if words.get(a, 0) != got.get(a, 0)]
