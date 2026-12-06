"""pimf: family (A) of docs/pu_fast_plan.md F3, the integer arithmetic and
bit built-ins (guards less_than .. exclusive_or, bodies b_and .. b_shift_right).
See pimf.py for the labels.

Written from the built-ins' contracts, NOT from the held words (so the
compare with ref/pu is not circular):
  HELD-SOURCE  VPIM src/interpreter/klb_guard_blt_arith.psl.c (the guards:
               kblt_integer_equal 89, not_equal 144, less_than 198,
               not_less_than 252, and 307, or 362, exclusive_or 417,
               shift_left 475, shift_right 541, add 609, subtract 670:
               "A1, A2 dereferenced, integers only"; the result into A3,
               the next instruction; on an overflow (add, subtract) or a
               shift count outside 0..31 the fail label) and
               klb_body_blt_arith.psl.c (the bodies, kblt_b_integer_*
               89-922: each operand dereferenced, unbound -> suspend,
               a non-integer -> the exception; the result into A3)
  pimm.py      the KL1-level results (i_add .. i_b_shift_right; pimm.py's
               guard subtract does not fail on an overflow, VPIM's does)
  HELD         ref/pu's run of the held words: less_than 67 / 157,
               not_less_than 159, and 425 (u3e); every other arm here
               is SYNTHETIC (ref/pu/synth_check.py: a pimf pre-state
               with the instruction and its operands replaced, labelled
               SYNTHETIC and MODEL-STARTED), and NOT counted as done
               until it is run at a shape the boot reaches.
The guard's fail exit is R04 := R11 as it is (guards.fail_alt, HELD 157);
an overflow leaves A3 as it was (VPIM: the fail label before any write).
The dereference of a guard operand is the S stage's (setup 's_odpf3_xy'):
it follows REF words and frees nothing (INFERENCE: no word of the guard
routines writes memory).  An unbound operand (suspension) and a body's
non-integer operand (the exception) are not run: Unreached.
"""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, REF
from guards import sderef, fail_alt, free_refo
from bodies import int_operand

VECT1 = 0x12


def _signed(v):
    return v - (1 << 32) if v & 0x80000000 else v


def guard_ints(m):
    """the two operands of a guard arithmetic built-in, dereferenced
    (S stage): (a, b) signed, or None when either is bound to a
    non-integer (the guard fails)"""
    out = []
    for n in (m.x, m.y):
        v, refs = sderef(m, m.A(n))
        if v is None:
            raise Unreached('%s: an unbound operand (the suspension arm) not run' % m.name)
        if refs and 'guard_deref_frees' in pimf.INJECTED:
            free_refo(m, refs[0])
        if v[0] & ~1 != INT:
            return None
        out.append(_signed(v[1]))
    return out


def guard_compare(m, f):
    ab = guard_ints(m)
    if ab is None or not f(*ab):
        fail_alt(m)


def guard_result(m, f):
    """A[z] := f(a, b) as an integer, or the fail exit when an operand is
    not an integer or f gives None (an overflow, a count out of range)"""
    ab = guard_ints(m)
    r = None if ab is None else f(*ab)
    if r is None:
        fail_alt(m)
        return
    m.setA(m.z, (INT, r & M32))


def no_overflow(v):
    return v if -(1 << 31) <= v < 1 << 31 else None


@routine('less_than')
def less_than_3a48(m):
    """A[x] < A[y]: on; else R04 := R11 (HELD 67, 157)"""
    guard_compare(m, lambda a, b: a < b)


@routine('not_less_than')
def not_less_than_3a50(m):
    """A[x] >= A[y] (HELD 159; the fail arm SYNTHETIC)"""
    guard_compare(m, lambda a, b: a >= b)


@routine('equal')
def equal_3a58(m):
    """A[x] = A[y] (VPIM 89; SYNTHETIC)"""
    guard_compare(m, lambda a, b: a == b)


@routine('not_equal')
def not_equal_3a60(m):
    """A[x] =\\= A[y] (VPIM 144; SYNTHETIC)"""
    guard_compare(m, lambda a, b: a != b)


@routine('add')
def add_3a68(m):
    """A[z] := A[x] + A[y], an overflow fails (VPIM 609; SYNTHETIC)"""
    guard_result(m, lambda a, b: no_overflow(a + b))


@routine('subtract')
def subtract_3a70(m):
    """A[z] := A[x] - A[y], an overflow fails (VPIM 670; SYNTHETIC)"""
    guard_result(m, lambda a, b: no_overflow(a - b))


@routine('and')
def and_3b08(m):
    """A[z] := A[x] & A[y] (HELD 425; the fail arm SYNTHETIC)"""
    guard_result(m, lambda a, b: a & b)


@routine('or')
def or_3b10(m):
    """A[z] := A[x] | A[y] (VPIM 362; SYNTHETIC)"""
    guard_result(m, lambda a, b: a | b)


@routine('exclusive_or')
def exclusive_or_3b18(m):
    """A[z] := A[x] ^ A[y] (VPIM 417; SYNTHETIC)"""
    guard_result(m, lambda a, b: a ^ b)


def int_operand_y(m):
    """a body's second operand: an INT held directly, or through one REFo,
    dereferenced by the @(r2) subroutine 0d88 (the bodies' 2930 / 29ba
    call it when the entry's tag test of A[y] fails): the REFo's cell onto
    R19 with the tag VECT1o, as set_vector_element's 0d87 / 0d88 (HELD
    429), and R03 := 2, the operand's position (0d87 / 0d88 / 0d89 load
    R03 with EM2 = 1 / 2 / 3; VPIM's D_WorkExcepArgPos, the exception's
    argument position, klb_body_blt_arith.psl.c 83, 106-112: INFERENCE).  SYNTHETIC
    (synth_check 'ref' P, xref)"""
    w = m.A(m.y)
    if w[0] == INT:
        return w
    v, refs = sderef(m, w)
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] != REF:
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    free_refo(m, refs[0], None if 'y_free_own_tag' in pimf.INJECTED else VECT1)
    if 'y_no_r03' not in pimf.INJECTED:
        m.setR(3, (INT, 2))
    return v


def count(b):
    """a shift count in 0..31 (VPIM: A2 >= 32 or A2 < 0 is out of range)"""
    return b if 0 <= b < 32 else None


@routine('shift_left')
def shift_left_3af0(m):
    """A[z] := A[x] << A[y], the bits shifted out lost; a count outside
    0..31 fails (VPIM 475-497; SYNTHETIC)"""
    guard_result(m, lambda a, b: None if count(b) is None else a << b)


@routine('shift_right')
def shift_right_3af8(m):
    """A[z] := A[x] >> A[y], logical (the PIMOS manual, shift_right, as
    pimm.py); a count outside 0..31 fails (VPIM 541-563; SYNTHETIC)"""
    guard_result(m, lambda a, b: None if count(b) is None else (a & M32) >> b)


def body_result(m, f):
    a = int_operand(m, m.x)
    b = int_operand_y(m)
    r = f(_signed(a[1]), _signed(b[1]))
    if r is None:
        raise Unreached('%s on %s, %s: the exception arm not run' % (m.name, fmt(a), fmt(b)))
    m.setA(m.z, (INT, r & M32))


@routine('b_add')
def b_add_2928(m):
    """A[z] := A[x] + A[y] (HELD 455, 636); an overflow is the exception
    (VPIM i_ExecuteBodyArith3Arg 1139-1141), not run"""
    body_result(m, lambda a, b: no_overflow(a + b))


@routine('b_subtract')
def b_subtract_2938(m):
    """A[z] := A[x] - A[y] (HELD 170); an overflow is the exception, not run"""
    body_result(m, lambda a, b: no_overflow(a - b))


@routine('b_shift_left')
def b_shift_left_2980(m):
    """A[z] := A[x] << A[y] (HELD 79; other counts SYNTHETIC); a count
    outside 0..31 is the exception (VPIM 1157-1160, InvalidArgRange), not run"""
    body_result(m, lambda a, b: None if count(b) is None else a << b)


@routine('b_shift_right')
def b_shift_right_2990(m):
    """A[z] := A[x] >> A[y], logical (SYNTHETIC); a count outside 0..31
    is the exception (VPIM 1161-1165), not run"""
    body_result(m, lambda a, b: None if count(b) is None else (a & M32) >> b)


@routine('b_and')
def b_and_29a0(m):
    """A[z] := A[x] & A[y] (VPIM 792; SYNTHETIC)"""
    body_result(m, lambda a, b: a & b)


@routine('b_or')
def b_or_29a8(m):
    """A[z] := A[x] | A[y] (VPIM 857; SYNTHETIC)"""
    body_result(m, lambda a, b: a | b)


@routine('b_exclusive_or')
def b_exclusive_or_29b0(m):
    """A[z] := A[x] ^ A[y] (VPIM 922; SYNTHETIC)"""
    body_result(m, lambda a, b: a ^ b)


# -- multiply / divide / modulo (F3 family (A), second milestone) ---------
# The contract (the result, the fail / exception cases):
#   VPIM klb_guard_blt_arith.psl.c kblt_integer_multiply 692-750 (A3 :=
#   A1 x A2; an overflow goes to Lfail), kblt_integer_divide 753-815 and
#   kblt_integer_modulo 817-879 (a zero divisor (p_IfZeroDivide) or an
#   overflow (p_IfOverflow) goes to Lfail; the 'overflow' of a division is
#   read as the one quotient that does not fit, the least integer by -1,
#   for modulo too: INFERENCE, VPIM holds no body for _Divide / _Modulo);
#   the bodies (klb_body_blt_arith.psl.c): the same cases are the
#   built-in's exception, not run here (Unreached).
#   The quotient truncated toward zero and the remainder with the
#   dividend's sign: pimm.py i_divide / i_modulo (PDSS's C / and %, 'not
#   established for PIM/m' there).  The held words give the same on
#   synth_check's signed cases (FINDING, SYNTHETIC).
# Side effects no contract names (HELD-derived, labelled so: the held
# routines' scratch, compared because compare masks nothing):
#   R03 (rassy's lc, the loop counter): mul_lc, div_lc below.
#   A guard multiply whose larger magnitude is 2^31 and whose product is
#   positive and not 0 (the least integer by itself or by a negative):
#   the held 24e3 writes A[z] := 0 (XR, the empty product) before the fail
#   exit; VPIM fails before any write.  FIRMWARE DIFFERS FROM THE
#   CONTRACT: kept to the contract here, and synth_check pins those cases
#   unequal (synth_check.KNOWN_UNEQUAL).

MIN32 = -(1 << 31)


def _digits16(v):
    n = 0
    while v:
        n += 1
        v >>= 4
    return n


def mul_lc(a, b):
    """R03 after the held multiply 24d2-24f7 (HELD-derived): 24da loads
    lc := 6 and each radix-16 pass ('-- lc' at 24e6) takes one digit of
    the smaller magnitude, at most 5 (the loop ends when the digits run
    out, or at lc 1: a factor of 6 digits cannot give a product that
    fits).  A zero factor, or a larger magnitude of 2^31 (24df's overflow
    test on 0 - it), runs no pass."""
    ma, mb = abs(a), abs(b)
    big, m = max(ma, mb), min(ma, mb)
    if m == 0 or big == 1 << 31:
        return 6
    return 6 - min(_digits16(m), 5)


def div_lc(a, b, r03):
    """R03 after the held divide 2521-2537 (HELD-derived): unchanged for a
    zero divisor (2522 -> 2541) or a zero dividend (2523 -> 253d); 2524
    lc := 32, which stays for a dividend of 2^31 by +-1 (2528 -> 2539);
    otherwise 2527 lc := the dividend's bits and the loop counts it down
    to 0."""
    if b == 0 or a == 0:
        return r03
    if a == MIN32 and abs(b) == 1:
        return (INT, 32)
    return (INT, 0)


def _quot(a, b):
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


def _rem(a, b):
    r = abs(a) % abs(b)
    return -r if a < 0 else r


def mul_or_none(a, b):
    return no_overflow(a * b)


def div_or_none(a, b):
    if b == 0 or (a == MIN32 and b == -1):
        return None
    return _quot(a, b)


def mod_or_none(a, b):
    if b == 0 or (a == MIN32 and b == -1):
        return None
    return _rem(a, b)


def mul_lc_r(a, b, r03):
    if 'mul_lc_off' in pimf.INJECTED:
        return r03
    return (INT, mul_lc(a, b))


def div_lc_r(a, b, r03):
    if 'div_lc_off' in pimf.INJECTED:
        return r03
    return div_lc(a, b, r03)


def guard_muldiv(m, f, lc):
    ab = guard_ints(m)
    if ab is None:
        fail_alt(m)
        return
    a, b = ab
    m.setR(3, lc(a, b, m.R(3)))
    r = f(a, b)
    if r is None:
        fail_alt(m)
        return
    m.setA(m.z, (INT, r & M32))


@routine('multiply')
def multiply_3a78(m):
    """A[z] := A[x] x A[y], an overflow fails (VPIM 692; SYNTHETIC)"""
    guard_muldiv(m, mul_or_none, mul_lc_r)


@routine('divide')
def divide_3a80(m):
    """A[z] := A[x] / A[y] truncated; 0 or the overflow fails (VPIM 753;
    SYNTHETIC)"""
    guard_muldiv(m, div_or_none, div_lc_r)


@routine('modulo')
def modulo_3a88(m):
    """A[z] := A[x] mod A[y], the dividend's sign; 0 or the overflow fails
    (VPIM 817; SYNTHETIC)"""
    guard_muldiv(m, mod_or_none, div_lc_r)


def body_muldiv(m, f, lc):
    a = int_operand(m, m.x)
    b = int_operand_y(m)
    sa, sb = _signed(a[1]), _signed(b[1])
    r = f(sa, sb)
    if r is None:
        raise Unreached('%s on %s, %s: the exception arm not run' % (m.name, fmt(a), fmt(b)))
    m.setR(3, lc(sa, sb, m.R(3)))
    m.setA(m.z, (INT, r & M32))


@routine('b_multiply')
def b_multiply_2948(m):
    """A[z] := A[x] x A[y]; an overflow is the exception, not run (SYNTHETIC)"""
    body_muldiv(m, mul_or_none, mul_lc_r)


@routine('b_divide')
def b_divide_2958(m):
    """A[z] := A[x] / A[y] truncated; 0 or the overflow is the exception,
    not run (SYNTHETIC)"""
    body_muldiv(m, div_or_none, div_lc_r)


@routine('b_modulo')
def b_modulo_2968(m):
    """A[z] := A[x] mod A[y]; 0 or the overflow is the exception, not run
    (SYNTHETIC)"""
    body_muldiv(m, mod_or_none, div_lc_r)
