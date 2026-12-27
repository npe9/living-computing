#!/usr/bin/env python3
"""The merger's unify-time cases on the held firmware (U3e, the merger
replacement, 2026-12-01; ref/pu/readme/u3e.md "The merger's cases").

    python3 ref/pu/u3e_merger.py [-v] [NAME ...]     the probes, pinned
    python3 ref/pu/u3e_merger.py --inject NAME

The u3e ipl run (u3e_ipl.py) reaches instruction 339, get_value 0, 3:
A0 = {LISTo, f3000004} (a one-message list, its cdr {REFo, f2000009}
to an unbound variable) unified with A3 = {REFo, f200000c}, the input
cell {MGHOK, R} of the second merger (R = e000483d, the record
{output {REFo, f200000b}, {GOAL, 1}, {FPREC, cfpp}, {MOD, m}, {INTo, 3f}}).
The pinned run takes the reuse arm (the twelfth step).  Each probe here
copies the firmware's state at that instruction (the same set-up, the
same held routine from get_value's decode entry), changes ONE thing
(OURS, the probe's), runs the held words and pins what they write: the
word count, the stop if any, and every memory and register write.  The
changes are the cases pimm.py's merger meets (scratch census of its
reference runs, 2026-12-01) and the cases PDSS's unify.c names.  No
compare with pimm.py: these are readings of the firmware, the evidence
for pimm.py's merger (ref/pimm/pimm.py "The merger").

Since the CSP-built start (2026-12-02, ref/pu/readme/u3e.md "The
CSP-built start"), the firmware's heap begins at the CSP's ihp: every
firmware address in the pins moved by -8050 (R, e000483d, was
e000c88d), the writes otherwise unchanged (checked before re-pinning).

A probe's state is the firmware's own except the change; where a probe
needs a cell the run does not have (a second cons, a vector's cells, a
foster-parent record) it is written at an address no run uses
(f3000100.., e000f000..; OURS).

Injections (--inject NAME: a merger-step rule of pu.py off), OBSERVED
2026-12-01: sra_off vect2 STOP 0b6d; ttv_0b6c_off vect2 STOP 0b6c;
dr_wrb_off and shl_3c4c_off strmx, strmx_listx, strmx_nil STOP 3e40 /
3c4c; adf3_3c7f_off tail_nil, nil, vect0, strmx_nil, nil_out_hook,
nil_out_input STOP 3c7f; adf3_3d92_off listx, strmx, strmx_listx,
listx_out_hook, cdr_undf_x STOP 3d92; adf3_3e3e_off strmx* STOP 3e3e;
adf3_3d5c_off out_hook, listx_out_hook STOP 3d5c.

The pimm.py pass (2026-12-01, the merger replacement's second part):
pimm.py's merger_bind on the same probe states, its writes compared with
the firmware's (compare_pimm, below).  Its injections (pimm.py's merger
broken one way each), OBSERVED: pimm_close_no_count FAILs tail_nil,
tail_nil_count2, nil, nil_count2, vect0, strmx_nil; pimm_car_unmarked
listx, strmx, strmx_listx; pimm_reuse_always listx, strmx, strmx_listx;
pimm_strmx_off strmx, strmx_listx, strmx_nil.
alf_prev_off (added 2026-12-01, moved here from u3e_ipl.py, whose run
now takes the copying arm and never reaches 3cff), OBSERVED: the 11
reuse-arm probes STOP 3d00 (reuse, tail_list, tail_nil,
tail_nil_count2, tail_vect2, out_hook, out_input, out_bound, parent_ok,
parent_set, cdr_undf).
long_em1_free_w_off (pu.py's 3da2 rule off; added 2026-12-01 with the
probes listx_tail_list, listx_tail_nil, listx_tail_vect2, vect2x,
vect2x_cellvar), OBSERVED: listx_tail_vect2, vect2x and vect2x_cellvar STOP 3da2.
U3e fourteenth step (2026-12-03), OBSERVED: tdar_held_off: listx_tail_vect2,
vect2x, vect2x_cellvar STOP 0e36 (case_branch without a set-up; tail_vect2
and vect2, MRB off, never reach 0e36); shl_3c57_off: tail_vect2,
listx_tail_vect2, vect2, vect2x, vect2x_cellvar STOP 3c57 (shift_left);
long_em1_free_w_3c5e_off: the same five STOP 3c5e (select d EM1 18);
alf_sign_poison: the same five STOP 3c5e (COND_UNKNOWN); nothing else moves.
"""
import contextlib
import copy
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import u3e_ipl as E  # noqa: E402

U3, SU, PU = E.U3, E.SU, E.PU
PC339 = 12852                 # get_value 0, 3 (instruction 339; its first run, at 168, binds a variable)
OCCURRENCE = 2
X = 0xf3000100                # cells of the probes' own (OURS)
FP = 0xe000f000
LIMIT = 4000


def _set_list_cdr(v):
    def f(p, x, y, c, r):
        p.mem[0xf3000005] = v
    return f


def _fake_fp(word1):
    def f(p, x, y, c, r):
        for i in range(32):
            p.mem[FP + i] = (0, 0)
        p.mem[FP + 1] = (0, word1)
        p.mem[r + 2] = (p.mem[r + 2][0], FP)
    return f


def _seq(*fs):
    def f(p, x, y, c, r):
        for g in fs:
            g(p, x, y, c, r)
    return f


def _ax(v):
    return lambda p, x, y, c, r: p.an.__setitem__(x, v if not callable(v) else v(p.an[x]))


def _ay_marked(p, x, y, c, r):
    p.an[y] = (p.an[y][0] | 1, p.an[y][1])


def _out(cell):
    return lambda p, x, y, c, r: p.mem.__setitem__(r, (0x06, cell))


def _count(n):
    return lambda p, x, y, c, r: p.mem.__setitem__(r + 1, (0x3c, n))


def _tail_list(p, x, y, c, r):
    p.mem[X] = (0x00, 9)
    p.mem[X + 1] = p.mem[0xf3000005]
    p.mem[0xf3000005] = (0x04, X)


def _vect2(p, x, y, c, r):
    p.mem[X] = (0x06, X + 0x10)
    p.mem[X + 1] = (0x06, X + 0x11)
    p.mem[X + 0x10] = (0x08, 0)
    p.mem[X + 0x11] = (0x08, 0)
    p.an[x] = (0x14, X)


def _tail_vect2(p, x, y, c, r):
    p.mem[X] = (0x06, X + 0x10)
    p.mem[X + 1] = (0x06, X + 0x11)
    p.mem[X + 0x10] = (0x08, 0)
    p.mem[X + 0x11] = (0x08, 0)
    p.mem[0xf3000005] = (0x14, X)


def _vect2x_cellvar(p, x, y, c, r):
    # a VECT2x whose element cells are themselves unbound variables, as
    # the IPL's marked vectors were on pimm.py (2026-12-02 census of
    # ref_scsi's first two parts: 35 of 38 elements in-cell variables, 3
    # atoms, no pointer).  The firmware stops on it at 1965 (pinned): the
    # fourteenth step's evidence that its layout is not the firmware's.
    # Since the fifteenth step (2026-12-03) pimm.py's write_variable
    # writes the firmware's layout ({REFo, cell} per element, as vect2x),
    # so no model builds this vector; the probe is kept as that evidence.
    p.mem[X] = (0x08, 0)
    p.mem[X + 1] = (0x08, 0)
    p.an[x] = (0x15, X)


def _var(p, x, y, c, r):
    p.mem[X] = (0x08, 0)
    p.an[x] = (0x06, X)


LISTX = _ax(lambda w: (0x05, w[1]))
NIL = _ax((0x02, 0))
HOOKED = 0xf2000006           # the first merger's output: a reader waits on it ({HOOKo, goal})
INPUT1 = 0xf2000007           # the first merger's input cell ({MGHOK, ..})

# name: (what, the change)
PROBES = [
    ('reuse', 'the pinned case: LISTo, tail unbound, output unbound', lambda *a: None),
    ('listx', 'the list MRB on (LISTx): the copying arm', LISTX),
    ('tail_list', 'two messages: the cdr a second cons', _tail_list),
    ('tail_nil', 'the cdr []: the input closed after the message', _set_list_cdr((0x02, 0))),
    ('tail_nil_count2', 'as tail_nil, two inputs counted', _seq(_set_list_cdr((0x02, 0)), _count(2))),
    ('tail_vect2', 'the cdr a vector of two unbound variables (PIMOS after the link)', _tail_vect2),
    ('listx_tail_list', 'LISTx (the copying arm), the cdr a second cons', _seq(LISTX, _tail_list)),
    ('listx_tail_nil', 'LISTx, the cdr []', _seq(LISTX, _set_list_cdr((0x02, 0)))),
    ('listx_tail_vect2', 'LISTx, the cdr a vector of two unbound variables', _seq(LISTX, _tail_vect2)),
    ('nil', '[] bound to the input, the last one (count 1)', NIL),
    ('nil_count2', '[] bound, count 2', _seq(NIL, _count(2))),
    ('vect0', '{} bound (count 1)', _ax((0x10, 0))),
    ('vect2', 'a vector of two unbound variables bound to the input', _vect2),
    ('vect2x', 'as vect2, the vector MRB on (VECT2x; the IPL binds such vectors)',
     _seq(_vect2, _ax(lambda w: (0x15, w[1])))),
    ('vect2x_cellvar', 'as vect2x, the element cells unbound variables (pimm.py\'s old layout;'
     ' no model writes it since the fifteenth step)', _vect2x_cellvar),
    ('strmx', 'the input reached through a REFx', _ay_marked),
    ('strmx_listx', 'REFx input, LISTx list', _seq(_ay_marked, LISTX)),
    ('strmx_nil', 'REFx input, []', _seq(_ay_marked, NIL)),
    ('out_hook', 'the output has a reader waiting (HOOKo)', _out(HOOKED)),
    ('listx_out_hook', 'LISTx, the output waited on', _seq(LISTX, _out(HOOKED))),
    ('nil_out_hook', '[] (count 1), the output waited on', _seq(NIL, _out(HOOKED))),
    ('out_input', 'the output is another merger\'s input cell', _out(INPUT1)),
    ('nil_out_input', '[] (count 1), the output another merger\'s input (its count 1)',
     _seq(NIL, _out(INPUT1))),
    ('out_bound', 'the output already bound ({INTo, 5})',
     lambda p, x, y, c, r: p.mem.__setitem__(p.mem[r][1], (0x00, 5))),
    ('parent_ok', 'the foster parent not cfpp, its word 1 = 0', _fake_fp(0)),
    ('parent_set', 'the foster parent not cfpp, its word 1 = ffff', _fake_fp(0xffff)),
    ('int', 'an integer bound to the input (illegal_merger_input)', _ax((0x00, 7))),
    ('var', 'an unbound variable unified with the input', _var),
    ('self', 'the input unified with itself', lambda p, x, y, c, r: p.an.__setitem__(x, p.an[y])),
    ('cdr_undf', 'the cdr cell itself {UNDF} (pimm.py\'s representation)', _set_list_cdr((0x08, 0))),
    ('cdr_undf_x', 'as cdr_undf, LISTx', _seq(_set_list_cdr((0x08, 0)), LISTX)),
]

# Observed 2026-12-01 (the pin): name -> (held words, stop, writes).
PINNED = {
    'reuse': (72, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'listx': (90, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 07:f200000c',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'tail_list': (108, None, [
        'M e000483d 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 04:f3000100',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000005 04:f3000100 -> 06:f200000d',
        'M f3000101 06:f2000009 -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
    ]),
    'tail_nil': (97, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e000483d 06:f200000b -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000483d -> 11:f200000e',
        'M f200000d 11:f200000e -> 02:00000000',
        'M f3000005 02:00000000 -> 06:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'tail_nil_count2': (71, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M e000483e 3c:00000002 -> 3c:00000001',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000483d -> 11:f200000e',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 02:00000000 -> 06:f200000d',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'nil': (61, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e000483d 06:f200000b -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000483d -> 11:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'nil_count2': (35, None, [
        'M e000483e 3c:00000002 -> 3c:00000001',
        'M f200000c 28:e000483d -> 11:f200000d',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'vect0': (61, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e000483d 06:f200000b -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000483d -> 11:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'vect2': (142, None, [
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483e 3c:00000001 -> 3c:00000002',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 06:f3000111',
        'M e0004f4a 00:00000000 -> 06:f200000d',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 28:e000483d',
        'M f3000110 08:00000000 -> 06:f200000c',
        'R03 00:0000000d -> 14:00000000',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    # the reuse arm, then the tail (a vector) back at 3c43: the vector
    # arm as 'vect2' (count 1 -> 2, the goal of the last element, the new
    # input cell f200000e), then on to the end as 'vect2' (added
    # 2026-12-01: PIMOS after the link binds a stream's tail to a vector
    # of two; stopped at the enqueue until 2026-12-02, at 3c57 until the
    # fourteenth step)
    'tail_vect2': (178, None, [
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483d 06:f200000b -> 06:f200000d',
        'M e000483e 3c:00000001 -> 3c:00000002',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 06:f3000111',
        'M e0004f4a 00:00000000 -> 06:f200000e',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f200000e 11:f200000f -> 28:e000483d',
        'M f3000005 14:f3000100 -> 06:f200000d',
        'M f3000110 08:00000000 -> 06:f200000c',
        'R03 00:0000000d -> 14:00000000',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000f',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    # the copying arm with a bound tail (added 2026-12-01 on review: the
    # tail reached through the copy is marked; listx_tail_vect2 needs
    # pu.py's long_em1_free_w at 3da2 and then runs the vector arm with
    # the vector MRB on: the element cell marked in place, the goal's a1
    # a REFx; past the enqueue 4d25 and the slit arm to the end since the
    # fourteenth step, 2026-12-03)
    'listx_tail_list': (141, None, [
        'M e000483d 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 07:f200000c',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000d 11:f200000e -> 04:f3000008',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 04:f3000100 -> 05:f3000100',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'M f3000008 11:f300000a -> 00:00000009',
        'M f3000009 None -> 06:f200000e',
        'M f3000101 06:f2000009 -> 07:f2000009',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f300000a',
    ]),
    'listx_tail_nil': (115, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e000483d 06:f200000b -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000483d -> 11:f200000e',
        'M f200000d 11:f200000e -> 02:00000000',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'listx_tail_vect2': (207, None, [
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483d 06:f200000b -> 06:f200000d',
        'M e000483e 3c:00000001 -> 3c:00000002',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 07:f3000111',
        'M e0004f4a 00:00000000 -> 06:f200000e',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f200000e 11:f200000f -> 28:e000483d',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 14:f3000100 -> 15:f3000100',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'M f3000100 06:f3000110 -> 07:f3000110',
        'M f3000101 06:f3000111 -> 07:f3000111',
        'M f3000110 08:00000000 -> 07:f200000c',
        'R03 00:0000000d -> 15:00000000',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f3000008',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    # vect2 with the vector MRB on (2026-12-01): through 3da2
    # (long_em1_free_w), the element cell marked in place, a1 a REFx;
    # since the fourteenth step (0e36's held TDAR, the slit arm 3c57-3c5e)
    # to the end: element 0's variable bound to the input cell,
    # f3000110 := {REFx, f200000c}
    'vect2x': (156, None, [
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483e 3c:00000001 -> 3c:00000002',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 07:f3000111',
        'M e0004f4a 00:00000000 -> 06:f200000d',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 28:e000483d',
        'M f3000100 06:f3000110 -> 07:f3000110',
        'M f3000101 06:f3000111 -> 07:f3000111',
        'M f3000110 08:00000000 -> 07:f200000c',
        'R03 00:0000000d -> 15:00000000',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    # vect2x with the element cells unbound variables (2026-12-02: pimm.py's
    # layout, its write_variable leaves the variable in the element cell).
    # Since the fourteenth step (2026-12-03) the firmware gets past 0e36
    # and makes element 0 a REFx to the new GOAL record e0004f48, the
    # goal's a1 the input cell itself, then STOPs at 1965: not a coherent
    # merge, where vect2x (the firmware's layout, the element a REFo to a
    # variable cell, as the held write_variable 3195-3199 writes) runs to
    # the end.  Evidence that the firmware's layout is the REFo one;
    # pimm.py is not changed here (u3e.md, fourteenth step).  Not compared
    'vect2x_cellvar': (173, '1965: CCF: write of MDR1, read from memory never written', [
        'M a0000005 11:e0004842 -> 11:e0004847',
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483e 3c:00000001 -> 3c:00000002',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 07:f200000c',
        'M e0004f4a 00:00000000 -> 06:f200000d',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 28:e000483d',
        'M f3000100 08:00000000 -> 07:e0004f48',
        'M f3000101 08:00000000 -> 07:f200000c',
        'R03 00:0000000d -> 00:00000005',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    'strmx': (103, None, [
        'M e000483d 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 07:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000483d -> 05:f3000004',
        'M f200000d 11:f200000e -> 28:e000483d',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'strmx_listx': (106, None, [
        'M e000483d 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 07:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000483d -> 05:f3000004',
        'M f200000d 11:f200000e -> 28:e000483d',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'strmx_nil': (77, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e000483d 06:f200000b -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000483d -> 03:00000000',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000d',
    ]),
    'out_hook': (102, None, [
        'M e00047df 02:00000000 -> 0a:e00047e0',
        'M e000483d 06:f2000006 -> 06:f200000d',
        'M f2000006 0a:e00047d0 -> 04:f3000004',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R14 0a:e00047e0 -> 0a:e00047d0',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'listx_out_hook': (120, None, [
        'M e00047df 02:00000000 -> 0a:e00047e0',
        'M e000483d 06:f2000006 -> 06:f200000d',
        'M f2000006 0a:e00047d0 -> 04:f3000006',
        'M f2000009 08:00000000 -> 07:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'R14 0a:e00047e0 -> 0a:e00047d0',
        'R19 11:f200000d -> 11:f200000e',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'nil_out_hook': (90, None, [
        'M a0000005 11:e0004842 -> 11:e000483d',
        'M e00047df 02:00000000 -> 0a:e00047e0',
        'M e000483d 06:f2000006 -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f2000006',
        'M f2000006 0a:e00047d0 -> 02:00000000',
        'M f200000c 28:e000483d -> 11:f200000d',
        'R14 0a:e00047e0 -> 0a:e00047d0',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'out_input': (95, '3d4d: ADF 3', [
        'M a0000014 None -> 06:a000bbfc',
        'M a000b802 02:00000000 -> 06:a000bbfc',
        'M a000bbfc 02:00000000 -> 0a:e0004f48',
        'M a000bbfd 02:00000000 -> 06:a000b800',
        'M e000483d 06:f2000007 -> 06:f200000d',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 04:f3000004',
        'M e0004f4a 00:00000000 -> 06:f2000007',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e0004780',
        'M e0004f57 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    'nil_out_input': (134, None, [
        'M a0000005 11:e0004842 -> 11:e0004838',
        'M e00047df 02:00000000 -> 0a:e00047e0',
        'M e0004838 06:f2000006 -> 11:e000483d',
        'M e0004839 3c:00000001 -> 06:f2000006',
        'M e000483d 06:f2000007 -> 11:e0004842',
        'M e000483e 3c:00000001 -> 06:f2000007',
        'M f2000006 0a:e00047d0 -> 02:00000000',
        'M f2000007 28:e0004838 -> 12:f200000c',
        'M f200000c 28:e000483d -> 11:f200000d',
        'R14 0a:e00047e0 -> 0a:e00047d0',
        'R16 00:00000009 -> 00:00000007',
        'R19 11:f200000d -> 12:f2000007',
    ]),
    'out_bound': (41, '0e02: select d (WRBF clear) with EM1 1d: not decided (EM1 under 10 or over 1f, or used by another field)', [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'parent_ok': (88, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'parent_set': (68, '3e33: end with 1 return(s) pending', [
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 00:00000000 -> 06:f200000c',
        'M e0004f4a 00:00000000 -> 04:f3000004',
        'M e0004f54 00:00000000 -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f56 00:00000000 -> 39:e000f000',
        'M e000f002 00:00000000 -> 0b:e0004f48',
        'M e000f003 00:00000000 -> 00:00000001',
        'M e000f006 00:00000000 -> 00:ffffffff',
        'R1b 00:e0004f48 -> 11:e0004f58',
    ]),
    'int': (47, '1965: CCF: write of MDR1, read from memory never written', [
        'M a0000005 11:e0004842 -> 11:e0004847',
        'R03 00:0000000d -> 00:00000005',
    ]),
    'var': (13, None, [
        'M f3000100 08:00000000 -> 06:f200000c',
    ]),
    'self': (17, None, [
    ]),
    'cdr_undf': (65, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000483d -> 06:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 08:00000000 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'cdr_undf_x': (83, None, [
        'M e000483d 06:f200000b -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000483d -> 07:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e0004820 -> 19:e0004820',
        'M f3000005 08:00000000 -> 07:f200000c',
        'M f3000006 11:f3000008 -> 19:e0004820',
        'M f3000007 None -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
}


def fmt(w):
    if w is None:
        return 'None'
    if isinstance(w, tuple) and len(w) == 2 and all(isinstance(v, int) for v in w):
        return '%02x:%08x' % w
    return repr(w)


def probe_all(names):
    """Run the ipl to instruction 339 and each probe from a copy of the
    firmware's state there.  Returns name -> (words, stop, writes)."""
    got = {}
    seen = [0]
    orig = SU.setup

    def setup(p, name):
        if SU.base(name) == 'get_value' and p.pc & 0xffff == (0xe0000000 + PC339) & 0xffff:
            seen[0] += 1
            if seen[0] == OCCURRENCE:
                x, y = p.ir_field('x'), p.ir_field('y')
                c = p.an[y][1]
                r = p.mem[c][1]
                for nm, _what, change in PROBES:
                    if nm not in names:
                        continue
                    q = copy.deepcopy(p)
                    change(q, x, y, c, r)
                    mem0, r0, an0, n0 = dict(q.mem), dict(q.r), dict(q.an), len(q.trace)
                    stop = None
                    try:
                        q.run(orig(q, name), limit=LIMIT)
                    except PU.Unmodelled as e:
                        stop = str(e)
                    writes = ['M %x %s -> %s' % (a, fmt(mem0.get(a)), fmt(q.mem.get(a)))
                              for a in sorted(set(q.mem) | set(mem0)) if q.mem.get(a) != mem0.get(a)]
                    writes += ['R%02x %s -> %s' % (n, fmt(r0.get(n)), fmt(q.r.get(n)))
                               for n in sorted(set(q.r) | set(r0)) if q.r.get(n) != r0.get(n)]
                    writes += ['A%d %s -> %s' % (n, fmt(an0.get(n)), fmt(q.an.get(n)))
                               for n in sorted(set(q.an) | set(an0)) if q.an.get(n) != an0.get(n)]
                    got[nm] = (len(q.trace) - n0, stop, writes,
                               [u for u, _ in q.trace[n0:]])
                raise _Done()
        return orig(p, name)

    return _run_to(setup, orig, got)


def _run_to(setup, orig, got):
    """The ipl run with setup hooked (the probes start from the held run's
    state: A0 MRB off; since F1's close the ipl itself runs on it, no
    merger_mrb to turn off), to _Done."""
    SU.setup = setup
    if E.VECTOR_LIMIT[0] is not None:
        U3.PARAM_OURS[E.VECTOR_LIMIT_N] = E.VECTOR_LIMIT[0]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                U3.run(False, prog='ipl')
            except _Done:
                pass
    finally:
        SU.setup = orig
        U3.PARAM_OURS.pop(E.VECTOR_LIMIT_N, None)
    return got


class _Done(Exception):
    pass


# ---- pimm.py's merger against these readings (2026-12-01) -----------------
# The same probe state, copied into a bare pimm.Machine (the tags and
# addresses are the firmware's: pimm.py's word encoding is the same),
# unified there (pimm.py Machine.unify) and its writes compared with the
# firmware's under a projection (OURS):
#   - a NEW cell is one the firmware took off a free list (its old value
#     tagged 11h, or none) or one pimm.py allocated (at or above its heap
#     pointer, f4000000 here, OURS); new cells are renamed in the order they
#     are first reached from the old cells' writes, and their contents
#     compared through that renaming;
#   - the firmware's frees are left out (a write tagging a cell 11h or 12h,
#     and the registers: R19, R1a, R1b, (10:5) are its free lists; pimm.py
#     has none) and so is the record's word 2 (pimm.py runs it with no
#     shoen, the foster parent 0: the count R16 is the shoen's, below);
#   - the reader's wake (HOOK) and the vector goal are NOT compared: the
#     two hold a waiting goal differently (a suspension record in pimm.py,
#     the goal itself in the firmware) and the goal's enqueue is not decoded.
MERGER_SIZE = 5
PIMM_HP = 0xf4000000
PIMM_SAME = ['reuse', 'listx', 'tail_list', 'tail_nil', 'tail_nil_count2', 'listx_tail_list',
             'listx_tail_nil', 'nil', 'nil_count2',
             'vect0', 'strmx', 'strmx_listx', 'strmx_nil', 'var', 'self']
PIMM_LOUD = ['int']     # the firmware stops (not decoded), pimm.py refuses (Unimplemented)
# Not compared: out_hook, listx_out_hook, nil_out_hook, nil_out_input (a
# reader woken: the waiting goal held differently), vect2, out_input (the
# goal of {COD, 210}; the firmware STOPs at 3d4d, ADF 3; pimm.py's goal is
# OURS), parent_ok, parent_set (a frame pimm.py has no record for: its
# foster parent is a shoen record, the check INFERENCE), cdr_undf,
# cdr_undf_x (pimm.py's in-cons variable, no firmware case), out_bound (the
# firmware stops, not decoded; pimm.py makes VPIM's unifier goal since
# 2026-12-27, ref/pimm/ref_merger_wait.py).


def _pimm():
    sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
    import pimm
    return pimm


def pimm_side(q, x, y):
    """Unify A[x], A[y] of firmware state q on a bare pimm.Machine.
    Returns (mem before, mem after, error or None)."""
    pimm = _pimm()
    m = pimm.Machine.__new__(pimm.Machine)
    m.mem = dict(q.mem)
    m.load, m.size, m.heap_limit = 0, 1 << 32, 0
    m.hp, m.rq, m.shoen = PIMM_HP, 0, 0
    m.stubs = {'$merger_unify': dict(addr=0x210)}       # the firmware's {COD, 210}
    m.argv = [(pimm.INT, 0)] * 8
    for a in [a for a, w in m.mem.items() if w[0] == pimm.MGHOK]:
        r = w = m.mem[a][1]
        if r in m.mem:
            m.mem[r + 2] = (m.mem[r + 2][0], 0)
    before = dict(m.mem)
    err = None
    try:
        m.unify(q.an[x], q.an[y])
    except pimm.Unimplemented as e:
        err = 'Unimplemented: %s' % e
    except KeyError as e:
        err = 'KeyError: %x (a cell the probe state does not hold)' % e.args[0]
    return before, m.mem, err


def _canon(before, after, is_new, skip):
    """The writes to old cells, new cells renamed in order reached."""
    names = {}
    out = []
    todo = []

    def nm(w):
        if w is None:
            return 'None'
        t, v = w
        if t == 0x08:
            return '08:-'           # an unbound cell's value word (the firmware's own address, pimm.py's 0)
        if is_new(v, before) and t & ~1 in (0x04, 0x06) or t == 0x28 and is_new(v, before):
            if v not in names:
                names[v] = 'N%d' % len(names)
                todo.append((v, 2 if t & ~1 == 0x04 else 1))
            return '%02x:%s' % (t, names[v])
        return '%02x:%08x' % (t, v)
    for a in sorted(set(after) | set(before)):
        if is_new(a, before) or a in skip:
            continue
        o, n = before.get(a), after.get(a)
        if o != n and not (n is not None and n[0] in (0x11, 0x12)):
            out.append('%x %s -> %s' % (a, nm(o), nm(n)))
    i = 0
    while i < len(todo):
        v, k = todo[i]
        for j in range(k):
            out.append('%s+%d = %s' % (names[v], j, nm(after.get(v + j))))
        i += 1
    return out


def compare_pimm(names):
    """name -> (ok, firmware's canon, pimm.py's canon, pimm.py's error)."""
    got = {}
    seen = [0]
    orig = SU.setup

    def fw_new(a, before):
        w = before.get(a)
        return w is None or w[0] == 0x11

    def pm_new(a, before):
        return a >= PIMM_HP

    def setup(p, name):
        if SU.base(name) == 'get_value' and p.pc & 0xffff == (0xe0000000 + PC339) & 0xffff:
            seen[0] += 1
            if seen[0] == OCCURRENCE:
                x, y = p.ir_field('x'), p.ir_field('y')
                c = p.an[y][1]
                r = p.mem[c][1]
                for nm, _what, change in PROBES:
                    if nm not in names:
                        continue
                    q = copy.deepcopy(p)
                    change(q, x, y, c, r)
                    b, a, err = pimm_side(q, x, y)
                    fw = copy.deepcopy(q)
                    mem0 = dict(fw.mem)
                    stop = None
                    try:
                        fw.run(orig(fw, name), limit=LIMIT)
                    except PU.Unmodelled as e:
                        stop = str(e)
                    skip = {r + 2}
                    if fw.mem.get(r + 1, (0, 0))[0] != 0x3c:
                        skip |= set(range(r, r + MERGER_SIZE))   # the record freed (closed)
                    f = _canon(mem0, fw.mem, fw_new, skip)
                    g = _canon(b, a, pm_new, skip)
                    got[nm] = (f, g, err, stop)
                raise _Done()
        return orig(p, name)

    return _run_to(setup, orig, got)


def pimm_verdicts(names):
    """(name, ok, line) for the pimm.py pass."""
    got = compare_pimm(set(names))
    out = []
    for nm in names:
        f, g, err, stop = got[nm]
        if nm in PIMM_LOUD:
            ok = bool(err and err.startswith('Unimplemented') and stop)
            out.append((nm, ok, 'firmware stop %s; pimm.py %s' % (stop.split(':')[0] if stop else None,
                                                                 err or 'no error')))
        else:
            ok = f == g and not err and not stop
            out.append((nm, ok, '%d writes the same' % len(f) if ok else
                        'firmware %r; pimm.py %r; %s' % (f, g, err)))
    return out


def _pimm_inject(name, fn):
    """Replace pimm.Machine.<name> by fn(old) (an injection)."""
    def go():
        pimm = _pimm()
        setattr(pimm.Machine, name, fn(getattr(pimm.Machine, name)))
    return go


def _no_count(old):
    def f(self, rec):
        self.mem[rec + 1] = (self.mem[rec + 1][0], self.mem[rec + 1][1] + 1)
        return old(self, rec)
    return f


def _car_unmarked(old):
    def f(self, c, rec, v):
        t = self.taken
        self.taken = lambda a, single=False, mark=False: t(a, single=True)
        try:
            return old(self, c, rec, v)
        finally:
            del self.taken
    return f


def _reuse_always(old):
    return lambda self, c, rec, v: old(self, c, rec, (v[0] & ~1, v[1]))


def _strmx_off(old):
    return lambda self, strm, w: old(self, (strm[0] & ~1, strm[1]), w)


INJECT_PIMM = {
    # pimm.py's merger broken one way each (observed below)
    'pimm_close_no_count': _pimm_inject('merger_close_input', _no_count),
    'pimm_car_unmarked': _pimm_inject('merger_message', _car_unmarked),
    'pimm_reuse_always': _pimm_inject('merger_message', _reuse_always),
    'pimm_strmx_off': _pimm_inject('merger_bind', _strmx_off),
}


INJECT = {
    # the merger-step rules of pu.py off, one at a time (observed below)
    'sra_off': lambda: PU.RULES.update(alu_sra=False),
    'ttv_0b6c_off': lambda: PU.TAG_TO_VALUE_WORDS.discard(0x0b6c),
    'dr_wrb_off': lambda: PU.DR_WRB_WORDS.discard(0x3e40),
    'shl_3c4c_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x3c4c),
    'adf3_3c7f_off': lambda: PU.ADF3_WORDS.discard(0x3c7f),
    'adf3_3d92_off': lambda: PU.ADF3_WORDS.discard(0x3d92),
    'adf3_3e3e_off': lambda: PU.ADF3_WORDS.discard(0x3e3e),
    'adf3_3d5c_off': lambda: PU.ADF3_WORDS.discard(0x3d5c),
    # the twelfth step's 3cff rule (pu.ALF_PREV_WORDS): the reuse-arm
    # probes reach it (and u3e_ipl's run again since F1's close)
    'alf_prev_off': lambda: PU.RULES.update(alf_prev=False),
    'long_em1_free_w_off': lambda: PU.RULES.update(long_em1_free_w=False),
    # the enqueue past 4d25 (2026-12-02): ALF 3 EM2 19 read as 9 (or), and
    # MCF 0a sub-key 19 set_slit_check
    'alu_em2_1x_off': lambda: PU.RULES.update(alu_em2_1x=False),
    'mcf_set_slit_off': lambda: PU.MCF_SUB_FLAGS.pop((0x0a, 0x19)),
    # U3e fourteenth step (2026-12-03): 0e36's held TDAR, the slit/istr
    # arm's shifts (3c57, 3c5c), 3c5e's W18, alf_sign
    'tdar_held_off': lambda: PU.RULES.update(tdar_held=False),
    'shl_3c57_off': lambda: (PU.GSET_SHIFT_WORDS.discard(0x3c57),
                             PU.GSET_SHIFT_WORDS.discard(0x3c5c)),
    'long_em1_free_w_3c5e_off': lambda: PU.LONG_EM1_FREE_W_WORDS.discard(0x3c5e),
    'alf_sign_poison': lambda: PU.__dict__.update(
        ALF_LATCHED=tuple(n for n in PU.ALF_LATCHED if n != 'alf_sign')),
}


INJECT.update(INJECT_PIMM)


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
        argv = [a for a in argv if a not in ('--inject', name)]
    names = [a for a in argv[1:] if not a.startswith('-')] or [n for n, _w, _c in PROBES]
    got = probe_all(set(names))
    bad = 0
    for nm in names:
        words, stop, writes, trace = got[nm]
        pin = PINNED.get(nm)
        ok = pin is not None and pin == (words, stop, writes)
        bad += not ok
        print('%s %-16s %3d words, %s, %d writes%s' % ('ok  ' if ok else 'FAIL', nm, words,
                                                    'stop %s' % stop if stop else 'no stop',
                                                    len(writes), '' if pin else ' (not pinned)'))
        if '-v' in argv or not ok:
            print('      words: %s' % ' '.join('%04x' % u for u in trace))
            for w in writes:
                print('      %s' % w)
            if pin and not ok:
                print('      pinned: %r' % (pin,))
    pn = [n for n in names if n in PIMM_SAME or n in PIMM_LOUD]
    pbad = 0
    for nm, ok, line in pimm_verdicts(pn):
        pbad += not ok
        print('%s pimm.py %-16s %s' % ('ok  ' if ok else 'FAIL', nm, line))
    print('u3e merger probes: %d of %d as pinned, pimm.py %d of %d as the firmware: %s'
          % (len(names) - bad, len(names), len(pn) - pbad, len(pn),
             'PASS' if not bad and not pbad else 'FAIL'))
    return 1 if bad or pbad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
