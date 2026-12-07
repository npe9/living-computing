"""pimf: family (F) of docs/pu_fast_plan.md F3, the floating-point
built-ins: the guard type test floating_point (23:E6), the 23:FC guards
f_r_r(F) (the decode table names the entry integer_to_floating_point: F 0
floating_point_equal, 1 _not_equal, 2 _less_than, 3 _not_less_than, 4
floating_point_to_integer, 5 integer_to_floating_point) and the 23:FD
guards f_r_r_r(F) (named floating_point_divide: F 0 add, 1 subtract, 2
multiply, 3 divide).  See pimf.py for the labels, ref/pu/readme/family_f.md
for the write-up.  Imported in pimf.py as 'float_family' (the module name
would shadow the builtin).

The results (the value written, success or fail) are written from the
built-ins' contracts, NOT from the held words (so the compare with ref/pu
is not circular).  The side effects no contract states are HELD-derived,
read off the held words, and marked so where they are written: R03
(rassy's lc) after add / subtract (lc_align) and multiply / divide
(lc_muldiv), the bodies' R03 := 2 / 3, 23:6E F8's NewX write before its
fail, and 23:6E F4-F7's fail exit R04 := R11 + 1.  The contracts:
  PRINTED      the PIMOS manual (pimosman.tar.Z) e-builtin.tex:423-610:
               "Fail, Exception" if an input is not a float (an integer
               for integer_to_floating_point), on an invalid operation
               (inf + -inf, inf - inf, 0 * inf, 0/0, inf/inf) and on
               floating_point_to_integer's overflow; overflow gives
               infinity (509, 526, 544, 561); x/0 for x not 0 is the
               infinity of the signs (561); floating_point_to_integer
               "ignoring decimal" (582).  In a guard "Fail" (e-builtin.tex:20).
  PRINTED      e-syntax.tex:243: single precision (32 bits) per IEEE (of
               Multi-PSI; docs/float.md section 1 links it to PIM/m).
  pimm.py      ref/pimm/pimm.py f32 / to_f32 / int_to_f32 / f32_to_int /
               f32_op and float_compare: the same contract computed in
               doubles and rounded once to single (round to nearest even,
               docs/float.md "Rounding": INFERENCE, IEEE's default); a
               NaN operand fails an arithmetic guard (OURS in pimm.py);
               the comparisons are Python's (IEEE: a NaN is unordered,
               so not_equal holds).
  SECONDARY    VPIM klb_guard_blt_floating_point.psl.c: VPIM's guards
               work on FPU registers holding doubles and do NOT fail on
               an infinite or NaN result ("the result's NaN is checked by
               floating_point/2"); PIM/m's instructions are the f_r_r
               ones on A registers (docs/float.md section 2), so VPIM is
               not the contract here.
The operand roles are the S-stage form's (setup.FORMS 'f_r_r',
INFERENCE, U3e fifteenth step; 23:FD has 23:FC's nano-code): A[y] is
dereferenced by the S stage (sderef), A[z] is read as it is (35ea /
364a load MDR2 from the register file, SC1F @(r3)); a REF in A[z] or an
unbound A[y] (the suspension) is not run: Unreached.  The fail exit is
guards.fail_alt (R04 := R11; 23:6E F4-F7: R11 + 1); a failing guard
writes nothing (but 23:6E F8, which writes NewX first).
Every arm here is SYNTHETIC (ref/pu/synth_float.py) but the
not_less_than on a string (HELD 390 / 571 / 965, bodies.py's old arm).
"""
import math
import struct

import pimf
from pimf import routine, Unreached, fmt, M32, INT, REF, UNDF
from state import FLT
from guards import sderef, fail_alt, fail_alt_plus1

FLT_TAGS = (FLT, FLT | 1)       # FLTo, FLTx (docs/float.md: no FLTx word is made)


def f32(bits):
    return struct.unpack('>f', struct.pack('>I', bits & M32))[0]


def to_f32(v):
    """a double rounded once to single (pimm.py to_f32): the bits; a
    finite value too large becomes the infinity of its sign"""
    try:
        return struct.unpack('>I', struct.pack('>f', v))[0]
    except OverflowError:
        return 0xff800000 if v < 0 else 0x7f800000


def is_nan(bits):
    return bits & 0x7f800000 == 0x7f800000 and bits & 0x7fffff


def f32_op(fn, a, b):
    """pimm.py f32_op: add / subtract / multiply / divide (fn 0-3) of two
    singles' bits -> the result's bits, or None for an invalid operation
    or a NaN operand"""
    if is_nan(a) or is_nan(b):
        return None
    x, y = f32(a), f32(b)
    if fn == 0:
        if math.isinf(x) and math.isinf(y) and (x > 0) != (y > 0):
            return None
        r = x + y
    elif fn == 1:
        if math.isinf(x) and math.isinf(y) and (x > 0) == (y > 0):
            return None
        r = x - y
    elif fn == 2:
        if (x == 0 and math.isinf(y)) or (math.isinf(x) and y == 0):
            return None
        r = x * y
    else:
        if (x == 0 and y == 0) or (math.isinf(x) and math.isinf(y)):
            return None
        if y == 0:
            neg = (math.copysign(1, x) < 0) != (math.copysign(1, y) < 0)
            return 0xff800000 if neg else 0x7f800000
        r = x / y
    if 'float_round_zero' in pimf.INJECTED and not math.isinf(r) and r != 0:
        b = to_f32(r)
        if abs(f32(b)) > abs(r):
            b -= 1
        return b
    return to_f32(r)


def f32_to_int(bits):
    """floating_point_to_integer: towards zero; None on the overflow (an
    infinity, a NaN, or a value outside the 32-bit integers)"""
    v = f32(bits)
    if v != v or math.isinf(v):
        return None
    t = int(v)
    return t if -(1 << 31) <= t < 1 << 31 else None


def int_to_f32(i):
    return to_f32(float(i))


def lc_align(m, a, b):
    """add / subtract's side effect on R03 (rassy's lc), HELD-derived (the
    one write a contract does not give; family_f.md "R03"): the alignment
    count.  With e the biased exponent fields of the larger and the
    smaller magnitude, R03 := {FLTo, e_big - e_small}, less one unless
    e_big is 0 (two zeros or subnormals) or ff (an infinity: R03 is left
    so); two infinities or a NaN leave R03 as it was (36d1 W03 := XR - YR,
    the alignment loop's '-- lc')"""
    if 'float_lc_off' in pimf.INJECTED:
        return
    if is_nan(a) or is_nan(b):
        return
    ea, eb = a >> 23 & 255, b >> 23 & 255
    if ea == 255 and eb == 255:
        return
    big, small = (ea, eb) if a & 0x7fffffff >= b & 0x7fffffff else (eb, ea)
    d = big - small
    if big not in (0, 255):
        d -= 1
    m.setR(3, (FLT, d & M32))


def lc_muldiv(m, f, a, b):
    """multiply / divide's side effect on R03 (lc), HELD-derived: the
    mantissa loop (multiply 3763-376f, divide 37b0-37bf) leaves lc at 0
    ({INTo, 0}); it does not run when an operand is a zero or an
    infinity, nor for a multiply of two subnormals (exponent fields both
    0): R03 is left as it was (synth_float's R03 grids, family_f.md)"""
    if 'float_lc_off' in pimf.INJECTED:
        return
    if is_nan(a) or is_nan(b):
        return
    for v in (a, b):
        if v & 0x7fffffff == 0 or v & 0x7fffffff == 0x7f800000:
            return
    if f == 2 and not a & 0x7f800000 and not b & 0x7f800000:
        return
    m.setR(3, (INT, 0))


def lc_effect(m, f, a, b):
    if f in (0, 1):
        lc_align(m, a, b)
    else:
        lc_muldiv(m, f, a, b)


COMPARE = {0: lambda a, b: a == b, 1: lambda a, b: a != b,
           2: lambda a, b: a < b, 3: lambda a, b: a >= b}


def operand_y(m):
    """A[y], the S stage's dereference (setup 'f_r_r')"""
    v, refs = sderef(m, m.A(m.y))
    if v is None:
        raise Unreached('%s: an unbound operand (the suspension arm) not run' % m.name)
    return v


def operand_z(m):
    w = m.A(m.z)
    if w[0] & ~1 in (REF, UNDF):
        raise Unreached('%s: A[z] %s (35ea reads the register as it is; not run)' % (m.name, fmt(w)))
    return w


@routine('floating_point')
def floating_point_35e0(m):
    """23:E6 floating_point(X): A[x] a float, on; anything else, the fail
    exit.  The form (setup.FORMS via synth_float.FAMF_FORMS: MDR1 := A[x],
    no dereference, DFF 0) is INFERENCE; a REF or an unbound A[x] is not
    run (the contract dereferences, the nano-code does not)"""
    w = m.A(m.x)
    if w[0] & ~1 in (REF, UNDF):
        raise Unreached('floating_point on %s: the dereference not decided' % fmt(w))
    if w[0] not in FLT_TAGS:
        fail_alt(m)


@routine('integer_to_floating_point')
def float_frr_35e8(m):
    """23:FC f_r_r(F), F in x: the compares (0-3) and the conversions (4
    to integer, 5 to float).  The string arm is HELD (390, 571, 965)"""
    f = m.x
    if f > 5:
        raise Unreached('23:FC function %d: not a built-in' % f)
    a = operand_y(m)
    if f == 5:
        if a[0] & ~1 != INT:
            return fail_alt(m)
        m.setA(m.z, (FLT, int_to_f32(a[1] - (1 << 32) if a[1] & 0x80000000 else a[1])))
        return
    if a[0] not in FLT_TAGS:
        return fail_alt(m)
    if f == 4:
        v = f32_to_int(a[1])
        if v is None:
            return fail_alt(m)
        m.setA(m.z, (INT, v & M32))
        return
    b = operand_z(m)
    if b[0] not in FLT_TAGS:
        return fail_alt(m)
    if not COMPARE[f](f32(a[1]), f32(b[1])):
        fail_alt(m)


@routine('floating_point_divide')
def float_frrr_3649(m):
    """23:FD f_r_r_r(F), F in x: A[w] := A[y] op A[z], w the second
    cell's top byte; R04 := pc + 3 (END_WORD_R04), on to pc + 2"""
    f = m.x
    if f > 3:
        raise Unreached('23:FD function %d: not a built-in' % f)
    a = operand_y(m)
    b = operand_z(m)
    if a[0] not in FLT_TAGS or b[0] not in FLT_TAGS:
        return fail_alt(m)
    r = f32_op(f, a[1], b[1])
    if r is None:
        return fail_alt(m)
    lc_effect(m, f, a[1], b[1])
    w = m.M(m.pc + 1)[1] >> 24
    m.setA(w, (FLT, r))
    m.setR(4, (pimf.COD, m.pc + 3))
    m.npc = m.pc + 2


# -- the body forms 22:CE f_r_r(F) (F 0 b_floating_point_to_integer, 1
# b_integer_to_floating_point; the decode table's b_integer_to_floating_point)
# and 22:CF f_r_r_r(F) (F 0-3 b_floating_point_add .. _divide; named
# b_floating_point_divide).  Contract: the guards' arithmetic above; what
# fails a guard is the built-in's exception in a body (e-builtin.tex:20;
# invalid_floating_point_operation, e-shoen.tex:544) and an unbound input
# suspends (e-builtin.tex:18): neither is run here (Unreached, as family
# (A)'s bodies).  The operands are taken held directly: a REF operand
# (b_add's detours 0d88 / 0d89 run on them) is not run here.  The entries
# call 0d88 (y) and, for 22:CF, 0d89 (z) whatever the operand, which load
# R03 with the operand's position, 2 / 3 (HELD-derived, as vector.py's
# bodies): BODY_LC.
def body_operand(m, n, want):
    w = m.A(n)
    if w[0] & ~1 in (REF, UNDF):
        raise Unreached('%s: operand %s (the detour / suspension) not run' % (m.name, fmt(w)))
    ok = w[0] in FLT_TAGS if want == 'flt' else w[0] & ~1 == INT
    if not ok:
        raise Unreached('%s: the exception on %s (not modelled)' % (m.name, fmt(w)))
    return w[1]


@routine('b_integer_to_floating_point')
def b_float_frr_3651(m):
    f = m.x
    if f in (0, 1):
        m.setR(3, (INT, 2))     # BODY_LC: 0d88 loads R03 with y's position, 2
    if f == 0:
        v = f32_to_int(body_operand(m, m.y, 'flt'))
        if v is None:
            raise Unreached('%s: the overflow exception (not modelled)' % m.name)
        m.setA(m.z, (INT, v & M32))
    elif f == 1:
        a = body_operand(m, m.y, 'int')
        m.setA(m.z, (FLT, int_to_f32(a - (1 << 32) if a & 0x80000000 else a)))
    else:
        raise Unreached('22:CE function %d: not a built-in' % f)


@routine('b_floating_point_divide')
def b_float_frrr_365b(m):
    f = m.x
    if f > 3:
        raise Unreached('22:CF function %d: not a built-in' % f)
    a = body_operand(m, m.y, 'flt')
    b = body_operand(m, m.z, 'flt')
    r = f32_op(f, a, b)
    if r is None:
        raise Unreached('%s: invalid_floating_point_operation (the exception, not modelled)' % m.name)
    m.setR(3, (INT, 3))     # BODY_LC: 0d89's operand position, the last detour
    lc_effect(m, f, a, b)
    m.setA(m.M(m.pc + 1)[1] >> 24, (FLT, r))
    m.setR(4, (pimf.COD, m.pc + 3))
    m.npc = m.pc + 2


# -- 23:6E, the extended floats' f_r_r guards (the decode table's
# extended_floating_point; docs/kl1_encoding.md 152-160: F 0 equal, 1
# not_equal, 2 less_than, 3 not_less_than, 4 extended_floating_point_to_
# integer, 5 integer_to_extended_floating_point, 6 extended_floating_point_
# to_floating_point, 7 floating_point_to_extended_floating_point, 8
# extended_floating_point(X, ^NewX), the type test).  Contract: pimm.py
# i_extended_floating_point / ext_float_compare (an operand that is not an
# extended float, tag 3Fh, fails the guard) and docs/float.md (the
# extended float is not modelled: an extended float, or the conversions
# that make one, are Unreached).  The fail exit for F 4-7 is
# guards.fail_alt_plus1 (R04 := R11 + 1, on to R11; HELD-derived, the
# exit 58e0 -> 5a2b / 5a2c), for F 0-3 and 8 fail_alt (5866 / 58e7).
EXFLT = 0x3f
EXT_INPUT = {0: 'ext', 1: 'ext', 2: 'ext', 3: 'ext', 4: 'ext', 5: 'int', 6: 'ext', 7: 'flt', 8: 'ext'}


@routine('extended_floating_point')
def ext_frr_5860(m):
    """23:6E f_r_r(F) on operands that are not extended floats"""
    f = m.x
    if f > 8:
        raise Unreached('23:6E function %d: not a built-in' % f)
    a = operand_y(m)
    want = EXT_INPUT[f]
    ok = {'ext': a[0] == EXFLT, 'int': a[0] & ~1 == INT, 'flt': a[0] in FLT_TAGS}[want]
    if ok:
        raise Unreached('23:6E function %d on %s: the extended float not modelled' % (f, fmt(a)))
    if f in (0, 1, 2, 3):
        b = operand_z(m)
        if b[0] == EXFLT:
            raise Unreached('23:6E function %d: an extended A[z] not modelled' % f)
    if f == 8:
        # HELD-derived: 58e1 W11 <- MDR1 writes NewX := X before the tag
        # test fails (a FINDING against pimm.py, which writes nothing)
        m.setA(m.z, a)
    (fail_alt_plus1 if 4 <= f <= 7 else fail_alt)(m)
