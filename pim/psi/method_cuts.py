#!/usr/bin/env python3
"""Which cut instruction the held ESP compiler put in which kind of
predicate, counted over the eleven held packages.  OURS; reads only.

    python3 -I psi/method_cuts.py

The evidence for kl0.METHOD_CUT's 'primary' (psi/readme/gog_esp.md "The cut
of a primary"): the compiler has two sets of cuts.  dc / dd / de cut to the
barrier the predicate was GIVEN in register A_arity; d0 / d1 / d3 / d4 cut to
its OWN.  MEASURED: a primary uses only the first set, a demon or a local
only the second.  (db, relative_cut_and_fail, and the other cuts by level are
written by the program and not counted.)
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

GIVEN = {0xdc: 'dc', 0xdd: 'dd', 0xde: 'de'}
OWN = {0xd0: 'd0', 0xd1: 'd1', 0xd3: 'd3', 0xd4: 'd4'}


def counts():
    """-> ({(role, 'given' | 'own'): {opcode: n}}, classes read)"""
    import kl0 as K
    import librarian as LB
    lib = LB.Librarian()
    lib.load_held()
    m = K.Machine(lib)
    out = collections.defaultdict(collections.Counter)
    for cid in lib.templates:
        code = m.code(cid)
        starts = sorted(code.preds)
        for off, cell in code.cells.items():
            if cell[1] != 0x20:             # a PMI instruction
                continue
            op = cell[3] >> 24
            which = 'given' if op in GIVEN else 'own' if op in OWN else None
            if which is None:
                continue
            at = max(s for s in starts if s <= off)
            out[code.preds[at].role, which][(GIVEN if which == 'given' else OWN)[op]] += 1
    return {k: dict(sorted(v.items())) for k, v in out.items()}, len(lib.templates)


def main():
    got, n = counts()
    print('%d classes' % n)
    for (role, which), ops in sorted(got.items()):
        print('%-10s cuts to the barrier %-6s %5d  %s' % (role, which, sum(ops.values()), ops))


if __name__ == '__main__':
    main()
