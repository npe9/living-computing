#!/usr/bin/env python3
"""The merger's unify-time cases on the held firmware (U3e, the merger
replacement, 2026-12-01; ref/pu/readme/u3e.md "The merger's cases").

    python3 ref/pu/u3e_merger.py [-v] [NAME ...]     the probes, pinned
    python3 ref/pu/u3e_merger.py --inject NAME

The u3e ipl run (u3e_ipl.py) reaches instruction 339, get_value 0, 3:
A0 = {LISTo, f3000004} (a one-message list, its cdr {REFo, f2000009}
to an unbound variable) unified with A3 = {REFo, f200000c}, the input
cell {MGHOK, R} of the second merger (R = e000c8ad, the record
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
    ('nil', '[] bound to the input, the last one (count 1)', NIL),
    ('nil_count2', '[] bound, count 2', _seq(NIL, _count(2))),
    ('vect0', '{} bound (count 1)', _ax((0x10, 0))),
    ('vect2', 'a vector of two unbound variables bound to the input', _vect2),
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
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'listx': (90, None, [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 07:f200000c',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e000c890 -> 19:e000c890',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e000c890',
        'M f3000007 None -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'tail_list': (108, None, [
        'M e000c8ad 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 04:f3000100',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000005 04:f3000100 -> 06:f200000d',
        'M f3000101 06:f2000009 -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
    ]),
    'tail_nil': (97, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8ad',
        'M e000c8ad 06:f200000b -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000c8ad -> 11:f200000e',
        'M f200000d 11:f200000e -> 02:00000000',
        'M f3000005 02:00000000 -> 06:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'tail_nil_count2': (71, None, [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M e000c8ae 3c:00000002 -> 3c:00000001',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000c8ad -> 11:f200000e',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 02:00000000 -> 06:f200000d',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'nil': (61, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8ad',
        'M e000c8ad 06:f200000b -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000c8ad -> 11:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'nil_count2': (35, None, [
        'M e000c8ae 3c:00000002 -> 3c:00000001',
        'M f200000c 28:e000c8ad -> 11:f200000d',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'vect0': (61, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8ad',
        'M e000c8ad 06:f200000b -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000c8ad -> 11:f200000d',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'vect2': (90, '4d25: ALU operation em2_19', [
        'M a000bbfc 02:00000000 -> 0a:e000cfb8',
        'M e000c8ae 3c:00000001 -> 3c:00000002',
        'M e000cfb8 11:e000cfc8 -> 3c:00000002',
        'M e000cfb9 00:00000000 -> 06:f3000111',
        'M e000cfba 00:00000000 -> 06:f200000d',
        'M e000cfc4 00:00000000 -> 26:00000210',
        'M e000cfc5 00:00000000 -> 00:ffffffff',
        'M e000cfc6 00:00000000 -> 39:e000c7f0',
        'M e000cfc7 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 28:e000c8ad',
        'R03 00:0000000d -> 14:00000000',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e000cfb8 -> 11:e000cfc8',
    ]),
    'strmx': (103, None, [
        'M e000c8ad 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 07:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000c8ad -> 05:f3000004',
        'M f200000d 11:f200000e -> 28:e000c8ad',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000004 18:e000c890 -> 19:e000c890',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e000c890',
        'M f3000007 None -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'strmx_listx': (106, None, [
        'M e000c8ad 06:f200000b -> 06:f200000e',
        'M f2000009 08:00000000 -> 07:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000c8ad -> 05:f3000004',
        'M f200000d 11:f200000e -> 28:e000c8ad',
        'M f200000e 11:f200000f -> 08:f200000e',
        'M f3000004 18:e000c890 -> 19:e000c890',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e000c890',
        'M f3000007 None -> 06:f200000e',
        'R19 11:f200000d -> 11:f200000f',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'strmx_nil': (77, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8ad',
        'M e000c8ad 06:f200000b -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f200000b',
        'M f200000b 08:00000000 -> 02:00000000',
        'M f200000c 28:e000c8ad -> 03:00000000',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000d',
    ]),
    'out_hook': (102, None, [
        'M e000c84f 02:00000000 -> 0a:e000c850',
        'M e000c8ad 06:f2000006 -> 06:f200000d',
        'M f2000006 0a:e000c840 -> 04:f3000004',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R14 0a:e000c850 -> 0a:e000c840',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'listx_out_hook': (120, None, [
        'M e000c84f 02:00000000 -> 0a:e000c850',
        'M e000c8ad 06:f2000006 -> 06:f200000d',
        'M f2000006 0a:e000c840 -> 04:f3000006',
        'M f2000009 08:00000000 -> 07:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e000c890 -> 19:e000c890',
        'M f3000005 06:f2000009 -> 07:f2000009',
        'M f3000006 11:f3000008 -> 19:e000c890',
        'M f3000007 None -> 06:f200000d',
        'R14 0a:e000c850 -> 0a:e000c840',
        'R19 11:f200000d -> 11:f200000e',
        'R1a 11:f3000006 -> 11:f3000008',
    ]),
    'nil_out_hook': (90, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8ad',
        'M e000c84f 02:00000000 -> 0a:e000c850',
        'M e000c8ad 06:f2000006 -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f2000006',
        'M f2000006 0a:e000c840 -> 02:00000000',
        'M f200000c 28:e000c8ad -> 11:f200000d',
        'R14 0a:e000c850 -> 0a:e000c840',
        'R16 00:00000009 -> 00:00000008',
        'R19 11:f200000d -> 12:f200000c',
    ]),
    'out_input': (90, '4d25: ALU operation em2_19', [
        'M a000bbfc 02:00000000 -> 0a:e000cfb8',
        'M e000c8ad 06:f2000007 -> 06:f200000d',
        'M e000cfb8 11:e000cfc8 -> 3c:00000002',
        'M e000cfb9 00:00000000 -> 04:f3000004',
        'M e000cfba 00:00000000 -> 06:f2000007',
        'M e000cfc4 00:00000000 -> 26:00000210',
        'M e000cfc5 00:00000000 -> 00:ffffffff',
        'M e000cfc6 00:00000000 -> 39:e000c7f0',
        'M e000cfc7 00:00000000 -> 02:00000000',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R15 3c:00ffffb5 -> 3c:00ffffb4',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f200000d -> 11:f200000e',
        'R1b 00:e000cfb8 -> 11:e000cfc8',
    ]),
    'nil_out_input': (134, None, [
        'M a0000005 11:e000c8b2 -> 11:e000c8a8',
        'M e000c84f 02:00000000 -> 0a:e000c850',
        'M e000c8a8 06:f2000006 -> 11:e000c8ad',
        'M e000c8a9 3c:00000001 -> 06:f2000006',
        'M e000c8ad 06:f2000007 -> 11:e000c8b2',
        'M e000c8ae 3c:00000001 -> 06:f2000007',
        'M f2000006 0a:e000c840 -> 02:00000000',
        'M f2000007 28:e000c8a8 -> 12:f200000c',
        'M f200000c 28:e000c8ad -> 11:f200000d',
        'R14 0a:e000c850 -> 0a:e000c840',
        'R16 00:00000009 -> 00:00000007',
        'R19 11:f200000d -> 12:f2000007',
    ]),
    'out_bound': (41, '0e02: select d (WRBF clear) with EM1 1d: not decided (EM1 under 10 or over 1f, or used by another field)', [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'parent_ok': (88, None, [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f2000009 08:00000000 -> 06:f200000c',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 06:f2000009 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'parent_set': (68, '3e33: end with 1 return(s) pending', [
        'M e000cfb8 11:e000cfc8 -> 3c:00000002',
        'M e000cfb9 00:00000000 -> 06:f200000c',
        'M e000cfba 00:00000000 -> 04:f3000004',
        'M e000cfc4 00:00000000 -> 26:00000210',
        'M e000cfc5 00:00000000 -> 00:ffffffff',
        'M e000cfc6 00:00000000 -> 39:e000f000',
        'M e000f002 00:00000000 -> 0b:e000cfb8',
        'M e000f003 00:00000000 -> 00:00000001',
        'M e000f006 00:00000000 -> 00:ffffffff',
        'R1b 00:e000cfb8 -> 11:e000cfc8',
    ]),
    'int': (47, '1965: CCF: write of MDR1, read from memory never written', [
        'M a0000005 11:e000c8b2 -> 11:e000c8b7',
        'R03 00:0000000d -> 00:00000005',
    ]),
    'var': (13, None, [
        'M f3000100 08:00000000 -> 06:f200000c',
    ]),
    'self': (17, None, [
    ]),
    'cdr_undf': (65, None, [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000004',
        'M f200000c 28:e000c8ad -> 06:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000005 08:00000000 -> 06:f200000d',
        'R19 11:f200000d -> 11:f200000e',
    ]),
    'cdr_undf_x': (83, None, [
        'M e000c8ad 06:f200000b -> 06:f200000d',
        'M f200000b 08:00000000 -> 04:f3000006',
        'M f200000c 28:e000c8ad -> 07:f200000c',
        'M f200000d 11:f200000e -> 08:f200000d',
        'M f3000004 18:e000c890 -> 19:e000c890',
        'M f3000005 08:00000000 -> 07:f200000c',
        'M f3000006 11:f3000008 -> 19:e000c890',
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
}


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
    print('u3e merger probes: %d of %d as pinned: %s' % (len(names) - bad, len(names),
                                                         'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
