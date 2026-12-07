#!/usr/bin/env python3
"""F3 family (F) of docs/pu_fast_plan.md: the floating-point built-ins run
on the held words from SYNTHETIC pre-states (ref/pu/readme/family_f.md).

    python3 ref/pu/synth_float.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_float.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_float.py --inject NAME [KIND ...]
    python3 ref/pu/synth_float.py --observe         print what the pins hold
    python3 ref/pu/synth_float.py --words           the held words run

THE KINDS.  The decode table has three entries for the single floats a
guard uses, and this harness names each sub-operation as a kind of its
own (docs/float.md section 2, assembler/inst_tab.kl1):
  23:E6 floating_point (35e0)            floating_point
  23:FC f_r_r(F) (35e8; the decode       F 0 floating_point_equal, 1 _not_equal,
    table's name integer_to_floating_point)  2 _less_than, 3 _not_less_than,
                                         4 floating_point_to_integer,
                                         5 integer_to_floating_point
  23:FD f_r_r_r(F) (3649; named          F 0 floating_point_add, 1 _subtract,
    floating_point_divide)               2 _multiply, 3 _divide
The census counts (tools/boot_census/full_kinds.tsv): floating_point
20932 (first at boot instruction 195,119,033), 23:FC 30865 (first at u3e
390, floating_point_not_less_than on a string: HELD), 23:6E
extended_floating_point 14.  Also run here: the body forms 22:CE f_r_r(F)
(F 0 b_floating_point_to_integer, 1 b_integer_to_floating_point) and 22:CF
f_r_r_r(F) (F 0-3 b_floating_point_add .. _divide), and 23:6E's fail arms
on operands that are NOT extended floats (F 0-8).  The extended float
itself (23:6E on an extended operand, 23:6F, 22:BC-BF) is NOT run
(family_f.md "Left (family F)").

The method is ref/pu/synth_check.py's (family (A)): each case takes the
model's (ref/pimf) state at u3e's step 67 (less_than; synth_check's
'guard' base) for the guards, or at u3e's step 455 (b_add; the 'body'
base) for the bodies, and replaces the instruction cell (the kind's
opcode, the function F in x, y 1, z 0, and for 23:FD the second cell
{00, w << 24}, w 3) and A[1] / A[0] (or A[x] for floating_point).
Nothing else is touched but R03 (planted, below).
The held words run through routine_check.held_run; pimf
(ref/pimf/float.py: the PIMOS manual's contract and pimm.py's IEEE single
arithmetic for the results, plus the held words' side effects, HELD-derived,
family_f.md) steps the same state, and
routine_check.compare compares R, A, all memory, W1f, istr, the flags and
the next pc, no field masked.

THE FPU QUESTION.  No FPU chip is in the PIM/m PE's path: the held words
compute every single float on the integer ALU (unpack 367f / 368d, the
operand classes 3666-367e, prior-normalise 37d7-37de, round and pack
369b-36a2 / 37ce-37e9; family_f.md "The float format and the FPU
question").  So there is no FPU
datasheet to cite (docs/float.md's MC68882 INFERENCE was for PSI-UX's
inference unit and the extended floats).

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is
done until it is re-run at a shape the boot reaches.  The cases where the
held words differ from the contract are pinned in FINDINGS, each with the
held words that decide it and the oracle it differs from (pimm.py, the
PIMOS manual, IEEE 754, VPIM: family_f.md "FINDINGs, oracle by oracle").
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import routine_check as RC  # noqa: E402
import synth_check as SC  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import pimf  # noqa: E402
import state as ST  # noqa: E402
import float as FL  # noqa: E402  (ref/pimf/float.py)

INT, FLT = ST.INT, ST.FLT
KEEP = SC.KEEP


def I(n):
    return (INT, n & 0xffffffff)


def F(bits):
    return (FLT, bits)


# IEEE single constants (bits), written by hand
ONE, TWO, THREE, HALF, M1, M2 = 0x3f800000, 0x40000000, 0x40400000, 0x3f000000, 0xbf800000, 0xc0000000
ZERO, NZERO, INF, NINF, NAN = 0x00000000, 0x80000000, 0x7f800000, 0xff800000, 0x7fc00000
MAXF, MINN, DEN, DEN2 = 0x7f7fffff, 0x00800000, 0x00000001, 0x00400000
P24_2, ONEP5, TWOP25, TEN = 0x4b800001, 0x3fc00000, 0x40100000, 0x41200000
P31, NP31, BELOW31 = 0x4f000000, 0xcf000000, 0x4effffff
ST_ = (ST.STRG, 0xe0400100)         # a string held directly (as u3e 390)
MEM = ((0xe0400100, (ST.CDESC, 0x03000001)), (0xe0400101, I(0x41424344)),
       (0xe0400110, F(ONE)), (0xe0400111, F(TWO)), (0xe0400120, I(7)))
R1, R2 = (ST.REF, 0xe0400110), (ST.REF, 0xe0400111)     # REFo to 1.0 / 2.0

# R03 (rassy's lc) planted in every pre-state (OURS): the guard base has
# {INTo, 0}, which the multiply / divide loops also leave, so their R03
# side effect would not show (the body base already has {INTo, 5})
R03_PLANT = I(5)

# the sub-operations: kind -> (decode name, F)
SUB = {'floating_point_equal': ('integer_to_floating_point', 0),
       'floating_point_not_equal': ('integer_to_floating_point', 1),
       'floating_point_less_than': ('integer_to_floating_point', 2),
       'floating_point_not_less_than': ('integer_to_floating_point', 3),
       'floating_point_to_integer': ('integer_to_floating_point', 4),
       'integer_to_floating_point': ('integer_to_floating_point', 5),
       'floating_point_add': ('floating_point_divide', 0),
       'floating_point_subtract': ('floating_point_divide', 1),
       'floating_point_multiply': ('floating_point_divide', 2),
       'floating_point_divide': ('floating_point_divide', 3)}
EXT = ('extended_floating_point_equal', 'extended_floating_point_not_equal',
       'extended_floating_point_less_than', 'extended_floating_point_not_less_than',
       'extended_floating_point_to_integer', 'integer_to_extended_floating_point',
       'extended_floating_point_to_floating_point', 'floating_point_to_extended_floating_point',
       'extended_floating_point')
SUB.update({k: ('extended_floating_point', f) for f, k in enumerate(EXT)})
SUB.update({'b_floating_point_to_integer': ('b_integer_to_floating_point', 0),
            'b_integer_to_floating_point': ('b_integer_to_floating_point', 1),
            'b_floating_point_add': ('b_floating_point_divide', 0),
            'b_floating_point_subtract': ('b_floating_point_divide', 1),
            'b_floating_point_multiply': ('b_floating_point_divide', 2),
            'b_floating_point_divide': ('b_floating_point_divide', 3)})
TWO_CELL = ('floating_point_divide', 'b_floating_point_divide')
W = 3                   # 23:FD's output register (the second cell's top byte)


def ff(a, b):
    return [(F(x), F(y)) for x, y in ((a, b),)]


CMP_PAIRS = [(F(ONE), F(TWO)), (F(TWO), F(ONE)), (F(ONE), F(ONE)), (F(ZERO), F(NZERO)),
             (F(M1), F(ONE)), (F(M2), F(M1)), (F(M1), F(M2)), (F(INF), F(MAXF)), (F(NINF), F(M1)),
             (F(DEN), F(ZERO)), (F(ZERO), F(DEN)), (F(DEN2), F(DEN)), (F(NAN), F(ONE)), (F(ONE), F(NAN)),
             (F(NAN), F(NAN)), (I(1), F(ONE)), (F(ONE), I(1)), (ST_, F(ONE)), (R1, F(TWO)), (R2, F(ONE)),
             (F(NZERO), F(ZERO)), (F(NZERO), F(DEN)), (F(0x3f800001), F(ONE)), (F(INF), F(INF))]
TOI = [F(ONE), F(ONEP5), F(0xbfc00000), F(HALF), F(NZERO), F(TEN), F(P31), F(NP31), F(BELOW31),
       F(INF), F(NINF), F(NAN), F(DEN), F(0x4b800001), I(3), R1,
       F(0xbf000000), F(0xcf000001), F(0x3f7fffff), F(0x4b000001), F(0xc0b00000)]
TOF = [I(0), I(1), I(-1), I(7), I(16777216), I(16777217), I(16777219), I(0x7fffffff), I(-0x80000000),
       I(0x12345678), I(-0x12345679), I(10), F(ONE), (ST.REF, 0xe0400120),
       I(-16777217), I(16777221), I(-16777219), I(0x7fffffc0), I(0x7fffffbf), I(0x1000003)]
ARITH = [(F(ONE), F(TWO)), (F(TWO), F(ONE)), (F(ONEP5), F(TWOP25)), (F(ONE), F(THREE)),
         (F(TEN), F(THREE)), (F(P24_2), F(ONE)), (F(MAXF), F(MAXF)), (F(MINN), F(HALF)),
         (F(DEN), F(DEN)), (F(DEN2), F(TWO)), (F(INF), F(ONE)), (F(INF), F(NINF)), (F(INF), F(INF)),
         (F(ZERO), F(INF)), (F(ZERO), F(ZERO)), (F(ONE), F(ZERO)), (F(M1), F(ZERO)), (F(ZERO), F(NZERO)),
         (F(ONE), F(M1)), (F(NAN), F(ONE)), (F(M1), F(THREE)), (I(1), F(ONE)), (F(ONE), I(1)), (R1, F(TWO)),
         (F(ONE), F(NAN)), (F(0xcb800001), F(ONE)), (F(ONE), F(0x33800000)), (F(ONE), F(0x33800001)),
         (F(ONE), F(0x33000000)), (F(0x3f800001), F(0x3f800001)), (F(0x3f800003), F(0x3f7ffffd)),
         (F(0x7f000000), F(0x3fc00000)), (F(0x00ffffff), F(0x00800001))]
FP_TYPE = [F(ONE), F(ZERO), F(NAN), (FLT | 1, ONE), I(5), (ST.ATOM, 3), ST_, R1]

CASES = {'floating_point': [(a, None) for a in FP_TYPE]}
for k in ('floating_point_equal', 'floating_point_not_equal', 'floating_point_less_than',
          'floating_point_not_less_than'):
    CASES[k] = list(CMP_PAIRS)
CASES['floating_point_to_integer'] = [(a, None) for a in TOI]
CASES['integer_to_floating_point'] = [(a, None) for a in TOF]
for k in ('floating_point_add', 'floating_point_subtract', 'floating_point_multiply',
          'floating_point_divide'):
    CASES[k] = list(ARITH)

# 23:6E on operands that are not extended floats (the fail arms only)
EXT_OPS = [(I(5), I(6)), (F(ONE), F(TWO)), ((ST.ATOM, 3), I(6)), (ST_, F(ONE))]
for k in EXT:
    CASES[k] = list(EXT_OPS)
CASES['integer_to_extended_floating_point'] = [(F(ONE), I(6)), ((ST.ATOM, 3), I(6)), (ST_, I(6))]
CASES['floating_point_to_extended_floating_point'] = [(I(5), I(6)), ((ST.ATOM, 3), I(6)), (ST_, I(6))]

# the body forms (base 'body', u3e 455 b_add): the guards' finite cases
# and the rounding ties (an exception, a NaN or a REF operand is not run)
BODY_ARITH = [c for c in ARITH if all(w[0] == FLT and not FL.is_nan(w[1]) for w in c)
              and all(FL.f32_op(f, c[0][1], c[1][1]) is not None for f in range(4))]
CASES['b_floating_point_to_integer'] = [(a, None) for a in TOI if a[0] == FLT and FL.f32_to_int(a[1]) is not None]
CASES['b_integer_to_floating_point'] = [(a, None) for a in TOF if a[0] == INT]
for k in ('b_floating_point_add', 'b_floating_point_subtract', 'b_floating_point_multiply',
          'b_floating_point_divide'):
    CASES[k] = list(BODY_ARITH)

# -- the word-scoped readings this family needs (applied here only; inert in
# pu.py until plan F5 moves them; family_f.md "Decisions") ----------------
FAMF_FORMS = {'floating_point': ('x', None),            # INFERENCE (35e0 reads MDR1 first)
              'floating_point_divide': ('f_r_r', None),  # 23:FC's nano-code (identical)
              'extended_floating_point': ('f_r_r', None),  # 23:FC's but EMO2 (22 for 13)
              # the bodies: calculate_priority_from_minimum's nano-code
              # (ACF 5, DFF 2, ODPF 0, OS1F 0, OS2F 0, ODSF 0): its form
              'b_integer_to_floating_point': ('x', None),
              'b_floating_point_divide': ('x', None)}
FAMF_SPECIAL_DST_WORDS = {0x364b, 0x3662}               # jr := the previous word's ALU
FAMF_SPECIAL_DST_WRBF_WORDS = {0x3600}
FAMF_MULTIWAY_WORDS = {0x364d, 0x3601, 0x3664}          # base(goto(jr), 35d0)
FAMF_LOAD_JR_WORDS = {0x35f0, 0x36c3, 0x36f7, 0x3727, 0x3731, 0x377b, 0x3784}
FAMF_JR_PLUS_N_WORDS = {0x366b, 0x3670, 0x3671, 0x3676, 0x3677, 0x3678, 0x367d, 0x367e}
FAMF_SHIFT_WORDS = {0x3636, 0x3680, 0x3682, 0x3688, 0x368a, 0x368b, 0x368c, 0x368e, 0x3690, 0x3696,
                    0x3698, 0x3699, 0x37b5, 0x37b8, 0x37ba, 0x37bd, 0x37bf, 0x37ce, 0x37d2, 0x37d9,
                    0x37dc, 0x37e0, 0x37e4, 0x37e7}
FAMF_PRIOR_WORDS = {0x3634, 0x37d7, 0x37da, 0x37de}
FAMF_CND1_WORDS = {0x5861, 0x3613, 0x361f, 0x363b, 0x363c, 0x369c, 0x36bd, 0x36be, 0x36c0, 0x36d7, 0x36e1,
                   0x36f0, 0x371d, 0x3720, 0x3721, 0x3729, 0x3775, 0x377d, 0x377e, 0x37b6}
FAMF_MCF_LC_ALF_WORDS = {0x3765, 0x37b6}
FAMF_ALF_CARRY_WORDS = {0x3768}
FAMF_END_DROPS_WORDS = {0x37f5}
FAMF_J1_CNDF_WORDS = {0x3602, 0x360a, 0x360f, 0x361a, 0x3622}  # an eop word's own CNDF forms COND (as 297a)
# exsw01 / exsw02: MCF EM1 0a / 02 sub-key 16 / 17 (rassy's set_ / reset_
# list, positions 22 / 23 after exsw00's 21; cond positions 22 / 23)
FAMF_FLAG_OPS = {(0x0a, 0x16): ('exsw01', True), (0x02, 0x16): ('exsw01', False),
                 (0x0a, 0x17): ('exsw02', True), (0x02, 0x17): ('exsw02', False)}
FAMF_FLAG_CONDS = {0x16: 'exsw01', 0x17: 'exsw02'}
SETS = (('SPECIAL_DST_WORDS', FAMF_SPECIAL_DST_WORDS),
        ('SPECIAL_DST_WRBF_WORDS', FAMF_SPECIAL_DST_WRBF_WORDS),
        ('MULTIWAY_JR_WORDS', FAMF_MULTIWAY_WORDS), ('LOAD_JR_WORDS', FAMF_LOAD_JR_WORDS),
        ('JR_PLUS_N_WORDS', FAMF_JR_PLUS_N_WORDS), ('GSET_SHIFT_WORDS', FAMF_SHIFT_WORDS),
        ('PRIOR_WORDS', FAMF_PRIOR_WORDS), ('CND1_WORDS', FAMF_CND1_WORDS),
        ('MCF_LC_ALF_WORDS', FAMF_MCF_LC_ALF_WORDS), ('ALF_CARRY_WORDS', FAMF_ALF_CARRY_WORDS),
        ('END_DROPS_MSTK_WORDS', FAMF_END_DROPS_WORDS), ('J1_CNDF_WORDS', FAMF_J1_CNDF_WORDS))


def apply_famf():
    for name, words in SETS:
        getattr(PU, name).update(words)
    PU.MCF_SUB_FLAGS.update(FAMF_FLAG_OPS)
    PU.FLAG_CONDS.update(FAMF_FLAG_CONDS)
    SU.FORMS.update(FAMF_FORMS)


def make(kind, a, b):
    """the case's pre-state: the guard base, the instruction replaced"""
    if kind == 'floating_point':
        return SC.make('floating_point', 'guard', a, KEEP, (('mem', MEM),))
    name, f = SUB[kind]
    ext = [('regs', (f, 1, 0)), ('mem', MEM)]
    if b is not None:
        ext.append(('z', b))
    if name in TWO_CELL:
        ext.append(('cell2', W << 24))
    st = SC.make(name, 'body' if kind.startswith('b_') else 'guard', KEEP, a, tuple(ext))
    st.r[3] = R03_PLANT
    return st


def run_case(kind, a, b):
    """-> (result, words, detail, held): result 'equal', 'unequal', 'STOP'
    (ref/pu) or 'UNREACHED' (pimf); held the held words' outcome"""
    st = make(kind, a, b)
    p, pc, n, stop = RC.held_run(st, SUB.get(kind, (kind,))[0])
    words = {u for u, _ in p.trace}
    held = held_outcome(st, p, pc, kind, stop)
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else ''), held
    if stop:
        return 'STOP', words, stop, held
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3]), held


def held_outcome(st, p, pc, kind, stop):
    """what the held words did: 'fail', 'on', or the result word"""
    if stop:
        return stop.split(':')[0]
    if RC.held_npc(p, pc) == st.r[0x11][1]:
        return 'fail'
    if kind in SUB and SUB[kind][0] in TWO_CELL:
        return ST.fmt(RC.plain(p.an.get(W)))
    if kind in ('floating_point_to_integer', 'integer_to_floating_point', 'b_floating_point_to_integer',
                'b_integer_to_floating_point'):
        return ST.fmt(RC.plain(p.an.get(0)))
    return 'on'


def fmt_case(a, b):
    return '%s%s' % (ST.fmt(a), '' if b is None else ', ' + ST.fmt(b))


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for a, b in CASES[kind]:
        r, w, det, held = run_case(kind, a, b)
        words |= w
        res.append((a, b, r, det, held))
        if verbose or (r != 'equal' and not quiet):
            print('   %-28s %-24s %s%s  held %s' % (kind, fmt_case(a, b), r, ': ' + det if det else '', held))
    eq = sum(1 for x in res if x[2] == 'equal')
    return len(res), eq, len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, nw, _ = run_kind(k, verbose and not quiet, quiet)
        out[k] = (n, eq, nw)
        if not quiet:
            print('%-28s %2d SYNTHETIC cases, %2d equal, %3d held words' % (k, n, eq, nw))
    return out


INJ_STEP = 3    # an injection re-runs every third case (the suite's time)


def all_cases(step=1):
    out = {}
    for k in CASES:
        for i, (a, b) in enumerate(CASES[k]):
            if i % step:
                continue
            r, _, det, held = run_case(k, a, b)
            out[(k, i)] = (r, det, held)
    return out


def findings(base=None):
    """the cases where the held words and the contract differ: kind ->
    [(case index, 'pimf <...> / held <...>')]"""
    base = base or all_cases()
    out = {}
    for (k, i), (r, det, held) in sorted(base.items()):
        if r == 'unequal':
            out.setdefault(k, []).append((i, det.split(';')[0]))
    return out


def held_words():
    w = set()
    for k in CASES:
        for a, b in CASES[k]:
            w |= run_case(k, a, b)[1]
    return w


# OBSERVED 2026-12-06 (python3 ref/pu/synth_float.py --observe --inject-all)
PIN = {'b_floating_point_add': (23, 21, 131),
 'b_floating_point_divide': (23, 23, 149),
 'b_floating_point_multiply': (23, 23, 141),
 'b_floating_point_subtract': (23, 22, 132),
 'b_floating_point_to_integer': (14, 13, 42),
 'b_integer_to_floating_point': (18, 15, 32),
 'extended_floating_point': (4, 4, 7),
 'extended_floating_point_equal': (4, 4, 7),
 'extended_floating_point_less_than': (4, 4, 7),
 'extended_floating_point_not_equal': (4, 4, 7),
 'extended_floating_point_not_less_than': (4, 4, 7),
 'extended_floating_point_to_floating_point': (4, 4, 12),
 'extended_floating_point_to_integer': (4, 4, 11),
 'floating_point': (8, 7, 4),
 'floating_point_add': (33, 29, 151),
 'floating_point_divide': (33, 31, 168),
 'floating_point_equal': (24, 23, 77),
 'floating_point_less_than': (24, 24, 81),
 'floating_point_multiply': (33, 31, 158),
 'floating_point_not_equal': (24, 21, 74),
 'floating_point_not_less_than': (24, 23, 82),
 'floating_point_subtract': (33, 30, 152),
 'floating_point_to_extended_floating_point': (3, 3, 13),
 'floating_point_to_integer': (21, 20, 37),
 'integer_to_extended_floating_point': (3, 3, 12),
 'integer_to_floating_point': (20, 17, 32)}
FINDINGS = {'b_floating_point_add': [(15, 'an 3 pimf 30:cb800000, held 30:cb800001'),
                          (16, 'an 3 pimf 30:3f800000, held 30:3f800001')],
 'b_floating_point_subtract': [(5, 'an 3 pimf 30:4b800000, held 30:4b800001')],
 'b_integer_to_floating_point': [(5, 'an 0 pimf 30:4b800000, held 30:4b800001'),
                                 (12, 'an 0 pimf 30:cb800000, held 30:cb800001'),
                                 (13, 'an 0 pimf 30:4b800002, held 30:4b800003')],
 'floating_point_add': [(19, 'r 4 pimf 06:e0003218, held 26:e0003215'),
                        (24, 'r 4 pimf 06:e0003218, held 26:e0003215'),
                        (25, 'an 3 pimf 30:cb800000, held 30:cb800001'),
                        (26, 'an 3 pimf 30:3f800000, held 30:3f800001')],
 'floating_point_divide': [(19, 'r 4 pimf 06:e0003218, held 26:e0003215'),
                           (24, 'r 4 pimf 06:e0003218, held 26:e0003215')],
 'floating_point_equal': [(23, 'r 4 pimf 26:e0003213, held 06:e0003218')],
 'floating_point_multiply': [(19, 'r 4 pimf 06:e0003218, held 26:e0003215'),
                             (24, 'r 4 pimf 06:e0003218, held 26:e0003215')],
 'floating_point_not_equal': [(12, 'r 4 pimf 26:e0003213, held 06:e0003218'),
                              (13, 'r 4 pimf 26:e0003213, held 06:e0003218'),
                              (14, 'r 4 pimf 26:e0003213, held 06:e0003218')],
 'floating_point_not_less_than': [(23, 'r 4 pimf 26:e0003213, held 06:e0003218')],
 'floating_point_subtract': [(5, 'an 3 pimf 30:4b800000, held 30:4b800001'),
                             (19, 'r 4 pimf 06:e0003218, held 26:e0003215'),
                             (24, 'r 4 pimf 06:e0003218, held 26:e0003215')],
 'floating_point_to_integer': [(7, 'r 4 pimf 26:e0003213, held 06:e0003218')],
 'integer_to_floating_point': [(5, 'an 0 pimf 30:4b800000, held 30:4b800001'),
                               (14, 'an 0 pimf 30:cb800000, held 30:cb800001'),
                               (15, 'an 0 pimf 30:4b800002, held 30:4b800003')]}
INJECT = {'alf_carry_off': (14, ['b_floating_point_multiply', 'floating_point_multiply']),
 'cnd1_off': (118,
              ['b_floating_point_add',
               'b_floating_point_divide',
               'b_floating_point_multiply',
               'b_floating_point_subtract',
               'b_floating_point_to_integer',
               'b_integer_to_floating_point',
               'extended_floating_point',
               'extended_floating_point_equal',
               'extended_floating_point_less_than',
               'extended_floating_point_not_equal',
               'extended_floating_point_not_less_than',
               'extended_floating_point_to_floating_point',
               'extended_floating_point_to_integer',
               'floating_point_add',
               'floating_point_divide',
               'floating_point_less_than',
               'floating_point_multiply',
               'floating_point_not_less_than',
               'floating_point_subtract',
               'floating_point_to_extended_floating_point',
               'floating_point_to_integer',
               'integer_to_extended_floating_point',
               'integer_to_floating_point']),
 'end_drops_off': (2, ['floating_point_divide', 'floating_point_subtract']),
 'exsw_flags_off': (54,
                    ['b_floating_point_add',
                     'b_floating_point_divide',
                     'b_floating_point_subtract',
                     'floating_point_add',
                     'floating_point_divide',
                     'floating_point_subtract']),
 'form_body_off': (32,
                   ['b_floating_point_add',
                    'b_floating_point_divide',
                    'b_floating_point_multiply',
                    'b_floating_point_subtract']),
 'form_frrr_y': (40,
                 ['floating_point_add',
                  'floating_point_divide',
                  'floating_point_multiply',
                  'floating_point_subtract']),
 'j1_cndf_off': (2, ['floating_point_less_than', 'floating_point_not_equal']),
 'jr_plus_n_off': (100,
                   ['b_floating_point_add',
                    'b_floating_point_divide',
                    'b_floating_point_multiply',
                    'b_floating_point_subtract',
                    'floating_point_add',
                    'floating_point_divide',
                    'floating_point_equal',
                    'floating_point_less_than',
                    'floating_point_multiply',
                    'floating_point_not_equal',
                    'floating_point_not_less_than',
                    'floating_point_subtract']),
 'load_jr_off': (100,
                 ['b_floating_point_add',
                  'b_floating_point_divide',
                  'b_floating_point_multiply',
                  'b_floating_point_subtract',
                  'floating_point_add',
                  'floating_point_divide',
                  'floating_point_equal',
                  'floating_point_less_than',
                  'floating_point_multiply',
                  'floating_point_not_equal',
                  'floating_point_not_less_than',
                  'floating_point_subtract']),
 'model_lc_off': (60,
                  ['b_floating_point_add',
                   'b_floating_point_divide',
                   'b_floating_point_multiply',
                   'b_floating_point_subtract',
                   'floating_point_add',
                   'floating_point_divide',
                   'floating_point_multiply',
                   'floating_point_subtract']),
 'model_round_zero': (13,
                      ['b_floating_point_add',
                       'b_floating_point_divide',
                       'b_floating_point_multiply',
                       'b_floating_point_subtract',
                       'floating_point_add',
                       'floating_point_divide',
                       'floating_point_multiply',
                       'floating_point_subtract']),
 'multiway_off': (96,
                  ['b_floating_point_add',
                   'b_floating_point_divide',
                   'b_floating_point_multiply',
                   'b_floating_point_subtract',
                   'floating_point_add',
                   'floating_point_divide',
                   'floating_point_equal',
                   'floating_point_less_than',
                   'floating_point_multiply',
                   'floating_point_not_equal',
                   'floating_point_not_less_than',
                   'floating_point_subtract']),
 'prior_plus1': (24,
                 ['b_floating_point_divide',
                  'b_floating_point_multiply',
                  'b_floating_point_subtract',
                  'b_integer_to_floating_point',
                  'floating_point_divide',
                  'floating_point_multiply',
                  'floating_point_subtract',
                  'integer_to_floating_point']),
 'shift_off': (122,
               ['b_floating_point_add',
                'b_floating_point_divide',
                'b_floating_point_multiply',
                'b_floating_point_subtract',
                'b_floating_point_to_integer',
                'b_integer_to_floating_point',
                'floating_point_add',
                'floating_point_divide',
                'floating_point_equal',
                'floating_point_less_than',
                'floating_point_multiply',
                'floating_point_not_equal',
                'floating_point_not_less_than',
                'floating_point_subtract',
                'floating_point_to_integer',
                'integer_to_floating_point'])}


def _off(name, words):
    def f():
        getattr(PU, name).difference_update(words)
    return f


def _form(kind, form):
    def f():
        if form is None:
            SU.FORMS.pop(kind, None)
        else:
            SU.FORMS[kind] = form
    return f


def _prior(mode):
    def f():
        PU.PRIOR_MODE[:] = [mode]
    return f


def _model(name):
    def f():
        pimf.INJECTED.add(name)
    return f


def _flags_off():
    for k in FAMF_FLAG_OPS:
        PU.MCF_SUB_FLAGS.pop(k, None)
    for k in FAMF_FLAG_CONDS:
        PU.FLAG_CONDS.pop(k, None)


# each injection takes one decision back (a word set off, a form, the
# prioritize mode) or plants one bug in the model; INJECT pins what changed
INJECTIONS = {
    'form_frrr_y': _form('floating_point_divide', ('y', None)),
    'form_body_off': _form('b_floating_point_divide', None),
    'multiway_off': _off('MULTIWAY_JR_WORDS', FAMF_MULTIWAY_WORDS),
    'load_jr_off': _off('LOAD_JR_WORDS', FAMF_LOAD_JR_WORDS),
    'jr_plus_n_off': _off('JR_PLUS_N_WORDS', FAMF_JR_PLUS_N_WORDS),
    'shift_off': _off('GSET_SHIFT_WORDS', FAMF_SHIFT_WORDS),
    'prior_plus1': _prior('plus1'),
    'cnd1_off': _off('CND1_WORDS', FAMF_CND1_WORDS),
    'alf_carry_off': _off('ALF_CARRY_WORDS', FAMF_ALF_CARRY_WORDS),
    'j1_cndf_off': _off('J1_CNDF_WORDS', FAMF_J1_CNDF_WORDS),
    'end_drops_off': _off('END_DROPS_MSTK_WORDS', FAMF_END_DROPS_WORDS),
    'exsw_flags_off': _flags_off,
    'model_round_zero': _model('float_round_zero'),
    'model_lc_off': _model('float_lc_off'),
}
_SAVE = {}
SAVED_SETS = tuple(name for name, _ in SETS)


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['mcf'] = dict(PU.MCF_SUB_FLAGS)
    _SAVE['conds'] = dict(PU.FLAG_CONDS)
    _SAVE['prior'] = list(PU.PRIOR_MODE)
    for name in SAVED_SETS:
        _SAVE[name] = set(getattr(PU, name))


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    PU.MCF_SUB_FLAGS.clear()
    PU.MCF_SUB_FLAGS.update(_SAVE['mcf'])
    PU.FLAG_CONDS.clear()
    PU.FLAG_CONDS.update(_SAVE['conds'])
    PU.PRIOR_MODE[:] = _SAVE['prior']
    for name in SAVED_SETS:
        getattr(PU, name).clear()
        getattr(PU, name).update(_SAVE[name])
    pimf.INJECTED.clear()


def suite():
    t0 = time.time()
    good = True
    base = all_cases()
    out = report(list(CASES), quiet=True)
    ok = out == PIN
    good &= ok
    print('%-4s synth_float: %d kinds, %d SYNTHETIC cases, %d equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), '' if ok else '; got %s' % out))
    got = findings(base)
    ok = got == FINDINGS
    good &= ok
    print('%-4s synth_float: %d cases where the held words and the contract differ (FINDINGs, OBSERVED)%s'
          % ('ok' if ok else 'FAIL', sum(len(v) for v in got.values()), '' if ok else '; got %s' % got))
    for name in INJECTIONS:
        clear_injections()
        INJECTIONS[name]()
        try:
            got = all_cases(INJ_STEP)
        finally:
            clear_injections()
        new = sorted(kc for kc in got if got[kc] != base[kc])
        kinds = sorted({k for k, _ in new})
        res = (len(new), kinds)
        ok = INJECT is not None and INJECT.get(name) == res
        good &= ok
        print('%-4s injection %-28s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_float suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def main(argv):
    apply_famf()
    save()
    if '--suite' in argv:
        return suite()
    verbose = '-v' in argv
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        INJECTIONS[name]()
    if '--words' in argv:
        print(' '.join('%04x' % u for u in sorted(held_words())))
        return 0
    kinds = args or list(CASES)
    t0 = time.time()
    out = report(kinds, verbose)
    print('synth_float: %d kinds, %d SYNTHETIC cases, %d equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             time.time() - t0))
    if '--observe' in argv:
        base = all_cases()
        print('PIN', out)
        print('FINDINGS', findings(base))
        if '--inject-all' in argv:
            for name in INJECTIONS:
                clear_injections()
                INJECTIONS[name]()
                try:
                    got = all_cases(INJ_STEP)
                finally:
                    clear_injections()
                new = sorted(kc for kc in got if got[kc] != base[kc])
                print('INJECT %r: (%d, %s),' % (name, len(new), sorted({k for k, _ in new})))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
