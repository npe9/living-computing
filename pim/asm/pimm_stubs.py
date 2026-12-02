#!/usr/bin/env python3
"""Code stubs for body built-ins that must wait (the project's design).

When a body built-in meets an unbound input, the PIM/m firmware kept it
for later; how is lost with the firmware.  PDSS, the sibling emulator,
turns it into a goal of a small code object (`body_builtin_suspend`,
emulator/goal.c, with the `dc_*` pseudo-predicates of dcode.c): inputs
as arguments, a fresh variable for each output.  We do the same with
ordinary KL1-B code, so that a waiting built-in needs no machinery of
its own: its goal's code is a stub

    <the built-in> 0, 1, .. n-1      inputs in r[k], outputs to r[n+j]
    get_value n+j, k                 one per output operand k
    proceed

where the goal's n arguments are the instruction's n operands in order
(an output operand's argument is the fresh variable).  The stubs are a
fixed table placed directly after the IPL image, one per body built-in
whose encoding and operand directions are both known
(docs/kl1_encoding.md, asm/bltdir.py).  Both models load the same
table: the reference model calls build(), the Bluespec loads it as
part of generated/pimm_ipl.hex.

The floating-point body built-ins (2026-11-30, owner "go"; the IFS
sweep's mmi and mssd stopped at b_floating_point_multiply waiting on
an unbound input) have stubs too.  Their operands are not x, y, z:
an f_r_r(F) or f_r_r_r(F) instruction carries the function number F
in x and its registers in y, z and, for f_r_r_r, the top byte of a
second cell, an integer word (klb_opr.kl1:268-282, docs/float.md 2,
PRINTED/HELD-SOURCE).  Their stubs are FLOAT_FORMS below, placed after
every other stub so that no stub made before them moves (OURS).  That
an unbound input suspends them is PRINTED (PIMOS manual
e-builtin.tex:18); that it is by a stub is the design above (OURS).

    python3 asm/pimm_stubs.py --check

--check: the counts (PINNED) and the addresses PINNED_ADDR.  The
waiting float forms are run, on both models, by ref/pimm/lockstep_float.py
(parts bwait0-3, bwtoint, bwtoflt), whose header has the injections
(2026-11-30, OBSERVED): this table without the multiply stub ({117, 393})
or without integer_to_floating_point's ({117, 394}) fails --check and
the run; the float stubs made in the compiler table's order fail
--check (the stubs after them moved); the f_r_r_r stub's third register
at the wrong byte fails only the run.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bltdir  # noqa: E402
from unlsav import load_opcodes  # noqa: E402

REGS = {'r': 1, 'r_r': 2, 'r_r_r': 3, 'r4': 4, 'r5': 5, 'r6': 6, 'r7': 7}
GET_VALUE = (0x23, 0xbc)
PROCEED = (0x23, 0x60)

PINNED = dict(stubs=118, cells=397)   # 83, 284 before the float forms (2026-11-30)
# Where stubs are (cell index from the table's start): the stubs made
# before the float forms stay where they were (83 stubs in 284 cells),
# the float forms after them
PINNED_ADDR = {'apply': 75, 'extended_floating_point_to_binary': 250, '$merger_unify': 256,
               '$unify_step': 258, '$to_processor0': 260, '$to_processor11': 282,
               'b_floating_point_to_integer': 284, 'b_floating_point_multiply': 298,
               'extended_floating_point_atanh': 394}

# The merger's goal (2026-12-01).  The firmware's merger, given a vector
# on an input or a list for an output that is another merger's input,
# makes a goal of two arguments whose code is {COD, 210} (3d6d's
# immediate, ref/pu/u3e_merger.py 'vect2', 'out_input'); no held source
# gives what lies at 210.  Here that goal's code is this stub of two PIM/m
# instructions, get_value 0, 1; proceed: the active unification of its
# arguments (PDSS emulator/unify.c dc_unify; OURS code).  It takes the
# cells of the stub merge_in (22:00, not a PIM/m instruction), which the
# merger used before it became the firmware's.

# The step of a unification of two structures.  NOT a PIM/m instruction
# either (22:01 has no entry in the firmware's table).  PDSS does not
# unify two lists or two vectors where it meets them: it makes a goal
# of a pseudo-predicate (emulator/unify.c
# make_unify_vector_vector_goal_and_enqueue, dc_unify_vector_vector2:
# arguments X, Y and the element to go on from) that unifies the
# elements when it runs.  Here that goal's code is this stub:
# unify_step 0, 1, 2 unifies element r2 of r0 and r1, adds one to r2
# and is taken again, until r2 is the size.
UNIFY_STEP = (0x22, 0x01)

# Goal@processor(P) with P unbound: the goal waits for the number.
# Carried over from VPIM, agreeing with KLIC; the PIM/m firmware's
# behaviour is not held.  VPIM (src/interpreter/klb_fork.psl.c
# klb_enqueue_to_processor, its comment, lines 406-447) makes the goal's
# arguments a vector and hooks on P a D-code goal
# `dcode_enqueue_processor(Processor,Code,Argv) :- integer(Processor) |
# dcode_apply(Code,Argv)@processor(Processor).`; KLIC
# (runtime/sched.c enqueue_throw_goal, 267-330) makes a goal of
# wait_penum_preds that waits for the node number.  Here (OURS) the
# waiting goal's code is a stub to_processor N, N + 1, N, one per arity
# N = 0..11: its arguments the goal's N arguments (in the record, not a
# vector), then P (rN), then the goal's code address (rN+1).  22:02 is not a PIM/m
# instruction either; both models refuse it anywhere but at its stub.
TO_PROCESSOR = (0x22, 0x02)
TO_PROCESSOR_MAX = 11

# The operand forms with a function number (klb_opr.kl1 f_r_r, f_r_r_r):
# how many register operands.  Their stubs follow the to_processor ones.
FLOAT_FORMS = {'f_r_r': 2, 'f_r_r_r': 3}


def form(typ):
    """(form, F) of a type such as f_r_r_r(2) or f_r_r(16#"22"), else
    (typ, None)"""
    m = re.fullmatch(r'(f_r_r(?:_r)?)\((?:(\d+)|16#"([0-9a-fA-F]+)")\)', typ)
    if not m:
        return typ, None
    return m.group(1), int(m.group(2)) if m.group(2) else int(m.group(3), 16)


def encode_f(tag, op, fn, regs):
    """The cells of an f_r_r(fn) or f_r_r_r(fn) instruction: fn and two
    registers in the first cell, a third in the top byte of a second,
    an integer word (docs/float.md 2: 22:cf000207 then 01000000)."""
    cells = [(tag, op << 24 | fn << 16 | regs[0] << 8 | regs[1])]
    if len(regs) > 2:
        cells.append((0x00, regs[2] << 24))
    return cells


def encode(tag, op, regs):
    """The cells of an instruction with register operands (klb_opr.kl1
    p(r_r_r..r7)): three in the first cell, the rest from the top byte
    of a second."""
    r = list(regs) + [0] * (7 - len(regs))
    cells = [(tag, op << 24 | r[0] << 16 | r[1] << 8 | r[2])]
    if len(regs) > 3:
        cells.append((0x00, r[3] << 24 | r[4] << 16 | r[5] << 8 | r[6]))
    return cells


def build(base):
    """Return (cells, table): the stub cells, to be placed at cell index
    `base`, and name -> dict(addr, dirs, words) with addr a cell index
    and words the length of the built-in instruction itself."""
    enc = {}
    for op, ents in load_opcodes().items():
        for name, typ, tag in ents:
            enc.setdefault(name, (tag, op, typ))
    cells, table = [], {}
    rows, _count = bltdir.table()

    def stub(name, dirs, n, enc1):
        regs, outs = [], []
        for k, d in enumerate(dirs):
            if d == 'i':
                regs.append(k)
            else:
                regs.append(n + len(outs))
                outs.append((n + len(outs), k))
        ins = enc1(regs)
        table[name] = dict(addr=base + len(cells), dirs=dirs, words=len(ins))
        cells.extend(ins)
        for r, k in outs:
            cells.append((GET_VALUE[0], GET_VALUE[1] << 24 | r << 16 | k << 8))
        cells.append((PROCEED[0], PROCEED[1] << 24))

    for kind, name, dirs, _src in rows:
        if kind != 'body' or name not in enc or name in table:
            continue
        tag, op, typ = enc[name]
        n = REGS.get(typ)
        if n is None or n != len(dirs) or '?' in dirs or 'i' not in dirs:
            continue
        stub(name, dirs, n, lambda regs: encode(tag, op, regs))
    # $merger_unify 0, 1: get_value 0, 1; proceed (the merger's goal)
    table['$merger_unify'] = dict(addr=base + len(cells), dirs='ii', words=1)
    cells.append((GET_VALUE[0], GET_VALUE[1] << 24 | 0 << 16 | 1 << 8))
    cells.append((PROCEED[0], PROCEED[1] << 24))
    # unify_step 0, 1, 2: the two structures, the element to go on from
    table['$unify_step'] = dict(addr=base + len(cells), dirs='iii', words=1)
    cells.append((UNIFY_STEP[0], UNIFY_STEP[1] << 24 | 0 << 16 | 1 << 8 | 2))
    cells.append((PROCEED[0], PROCEED[1] << 24))
    # to_processor N, N + 1, N: N arguments, then P, then the code
    for n in range(TO_PROCESSOR_MAX + 1):
        table['$to_processor%d' % n] = dict(addr=base + len(cells), dirs='i' * (n + 2), words=1)
        cells.append((TO_PROCESSOR[0], TO_PROCESSOR[1] << 24 | n << 16 | (n + 1) << 8 | n))
        cells.append((PROCEED[0], PROCEED[1] << 24))
    # the f_r_r and f_r_r_r forms (the floating-point body built-ins),
    # in the compiler table's order, after everything else
    for kind, name, dirs, _src in rows:
        if kind != 'body' or name not in enc or name in table:
            continue
        tag, op, typ = enc[name]
        f, fn = form(typ)
        n = FLOAT_FORMS.get(f)
        if n is None or n != len(dirs) or '?' in dirs or 'i' not in dirs:
            continue
        stub(name, dirs, n, lambda regs: encode_f(tag, op, fn, regs))
        table[name]['fn'] = fn
    return cells, table


def main(argv):
    cells, table = build(0)
    got = dict(stubs=len(table), cells=len(cells))
    if '--check' not in argv:
        for name, e in table.items():
            print('%5d %-36s %s' % (e['addr'], name, e['dirs']))
        print(got)
        return 0
    if got != PINNED:
        print('pimm_stubs: FAIL %r, pinned %r' % (got, PINNED))
        return 1
    moved = {k: table.get(k, {}).get('addr') for k, a in PINNED_ADDR.items()
             if table.get(k, {}).get('addr') != a}
    if moved:
        print('pimm_stubs: FAIL stubs moved %r, pinned %r' % (moved, PINNED_ADDR))
        return 1
    print('pimm_stubs: PASS (%d built-in stubs, %d cells)' % (got['stubs'], got['cells']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
