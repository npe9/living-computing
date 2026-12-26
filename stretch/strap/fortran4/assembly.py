"""assembly.py -- the STRAP step after the compiler: strap/strap2 assembles a
unit, and strap_asm gives a second opinion on the words."""
import re

import strap_asm
from strap2.cards import deck_cards
from strap2.pass1 import Pass1
from strap2.pass2 import Pass2


def assemble(source):
    """The Pass 2 object: .image.words, .punch.cards.  Raises on any message."""
    p1 = Pass1(deck_cards(source))
    p1.run()
    p2 = Pass2(p1, None, 'N28-1081')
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
