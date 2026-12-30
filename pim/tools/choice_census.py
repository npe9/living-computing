#!/usr/bin/env python3
"""The held-code test of the two choice-point families (2026-12-29;
psi/kl0_opcodes.tsv rows e0-e5, c0-c5; TM-661 PDF pp. 4-5).

    python3 tools/choice_census.py      (all eleven held packages, ~1 min)

Each try_me_else chain (e4 .. e2 .. e0, or c4 .. c2 .. c0) is followed by its
alternatives (e4 / c4: cell + 3 + s16; e2 / c2: cell + 2 + s16).  A clause
but the last "cuts first" when, in address order between its choice cell and
the next one of the chain, a cut (d0, d2, d5) comes before any allocate (5f),
call / execute (60-7e), other cut-and-go (d0-de), proceed (f0, f1) or fail
(fe) -- espc.py's commits() rule.  TM-661 Table 2's first condition for the
neck-cut fast mode is that every clause but the last cuts with no user call
before the cut.  Printed 2026-12-29: e chains 5,808, all of them (13,617
clauses) cut first, n == arity in all; c chains 7,935, 62 of them (55 in
local predicates) also cut first in every clause; no method (kinds 25, 35,
36 hex) has an e chain.  Address order is not control flow (OURS); 121
chains whose alternatives do not land on a choice cell are not followed."""
import collections
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'psi'))
import librarian as LB, held
lib = LB.Librarian(); lib.load_held()
FAM = {0xe4: 'e', 0xe2: 'e', 0xe0: 'e', 0xc4: 'c', 0xc2: 'c', 0xc0: 'c'}
def commits(cells):
    for c in cells:
        if c[1] != 0x20:
            continue
        op = c[3] >> 24 & 0xff
        if op in (0xd0, 0xd2, 0xd5):
            return True
        if op == 0x5f or 0x60 <= op <= 0x7e or 0xd0 <= op <= 0xde or op in (0xf0, 0xf1, 0xfe):
            return False
    return False
st = collections.Counter(); kinds = collections.Counter(); ex = {}
for tid, t in lib.templates.items():
    for p in t.preds():
        if p is None:
            continue
        cells = sorted(p.cells)
        at = {c[0]: i for i, c in enumerate(cells)}
        starts = [i for i, c in enumerate(cells) if c[1] == 0x20 and (c[3] >> 24 & 0xff) in (0xe4, 0xc4)]
        if not starts:
            continue
        for si in starts:
            # the chain: follow each choice's alternative (e4/c4: cell + 3 + s16; e2/c2: cell + 2 + s16)
            chain, i = [si], si
            while True:
                c = cells[i]; op = c[3] >> 24 & 0xff
                if op in (0xe0, 0xc0):
                    break
                off = c[3] & 0xffff; off -= (off & 0x8000) << 1
                tgt = c[0] + (3 if op in (0xe4, 0xc4) else 2) + off
                if tgt not in at or (cells[at[tgt]][3] >> 24 & 0xff) not in FAM or cells[at[tgt]][1] != 0x20:
                    chain = None; break
                i = at[tgt]; chain.append(i)
                if len(chain) > 5000: chain = None; break
            if chain is None:
                st['chains not followed'] += 1; continue
            f = FAM[cells[si][3] >> 24 & 0xff]
            st['%s chains' % f] += 1
            kinds[(f, p.kind)] += 1
            clauses = [[c for c in cells[a + 1:b] if not (c[1] == 0x20 and (c[3] >> 24 & 0xff) in FAM)] for a, b in zip(chain, chain[1:])]
            ok = [commits(cl) for cl in clauses]
            st['%s clauses (not last)' % f] += len(ok)
            st['%s clauses that cut first' % f] += sum(ok)
            allok = all(ok)
            st['%s chains whose every clause but the last cuts first' % f] += allok
            if f == 'c' and allok:
                kinds[('c-allcut', p.kind)] += 1
                ex.setdefault('c all-cut', (tid, p.name, p.arity, p.kind))
            if f == 'e' and not allok:
                ex.setdefault('e not all-cut', (tid, p.name, p.arity, p.kind))
            n = cells[si][3] >> 16 & 0xff
            st['%s4 n == arity' % f if n == p.arity else '%s4 n == arity+1' % f if n == p.arity + 1 else '%s4 n other' % f] += 1
print('packages', len(held.PTF), 'templates', len(lib.templates))
for k in sorted(st): print(k, st[k])
print('kinds', sorted(kinds.items()))
print(ex)
