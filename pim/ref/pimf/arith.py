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
routines writes memory).  An unbound operand (suspension) is not run:
Unreached.  A body's exception (a non-integer, an overflow, a zero
divisor, a shift count out of range) raises BodyException, an Unreached
that names VPIM's class: the exception routine itself (the firmware's
1924) is not modelled, and synth_check compares the state at its entry
(F3 family (A) leftovers, 2026-12-06, SYNTHETIC).
"""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, REF, REFx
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


# -- the bodies' exception arms (F3 family (A), leftovers, 2026-12-06) ------
# VPIM klb_body_blt_arith.psl.c (HELD-SOURCE): i_BodyBltArith3Arg_Sub
# 1062-1109 (A1 dereferenced first: not an integer and bound ->
# _ILLEGAL_INPUT_EXCP, argument position _ZERO, A2 not looked at; then A2:
# _ILLEGAL_INPUT_EXCP, _ONE); i_ExecuteBodyArith3Arg 1120-1215 (an add /
# subtract / multiply overflow, and the divide's 2^31 / -1 ->
# _INTEGER_OVERFLOW_EXCP, position D_NULL; a zero divisor ->
# _INTEGER_ZERO_DIVISION_EXCP, D_NULL; a shift count >= 32 or < 0 ->
# _RANGE_OVERFLOW_EXCP, _ONE); f_ActiveDeref dereferences A1 / A2 IN PLACE
# (their SUBARG MODIFY), so the exception sees the values, not the REFs.
# pimf stops at the exception's request (BodyException, an Unreached: the
# routine f_Exception_3Arg_IIO_Sub, the firmware's 1924, is not modelled);
# synth_check compares the held words' state at 1924's entry with it.
class BodyException(Unreached):
    """a body built-in raised its exception: cls VPIM's class, pos its
    D_WorkExcepArgPos (None for D_NULL)"""

    def __init__(self, name, cls, pos):
        Unreached.__init__(self, '%s: exception %s%s (not modelled)'
                           % (name, cls, '' if pos is None else ' %d' % pos))
        self.cls, self.pos = cls, pos


ILLEGAL, RANGE, OVERFLOW, ZERODIV = 'illegal_input', 'range_overflow', 'integer_overflow', 'zero_division'
UNBOUND_TAGS = {0x08, 0x0a, 0x0b, 0x0c, 0x28}      # UNDF, HOOKo/x, MHOOK, MGHOK


def bound_other(w):
    """w is bound to something not an integer (held directly: the REF
    arms are int_operand's / int_operand_y's)"""
    return w[0] & ~1 not in (INT, REF) and w[0] not in UNBOUND_TAGS


def raise_exception(m, cls, pos, x=None, y=None):
    """the exception request.  The held exits write A[x] := MDR1 and A[y]
    := MDR2 (2974-2977 / 29be-29c4: opd9 / opda) before W10 and 1924, as
    VPIM's in-place dereference leaves A1 / A2 (x, y: the values the
    operands were dereferenced to, None: as they are)"""
    if 'exc_no_args' not in pimf.INJECTED:
        if x is not None:
            m.setA(m.x, x)
        if y is not None:
            m.setA(m.y, y)
    raise BodyException(m.name, cls, pos)


def body_x(m):
    """a body's first operand, as int_operand, or VPIM's Exception_0 on
    one held directly bound to a non-integer.  The held entry's other row
    for it (entry | 4, synth_check FAMA3_ODPF2_ROW, INFERENCE) calls 0d87,
    which loads R03 := 1 (as 0d88's R03 := 2 for y: the argument position,
    1-based, VPIM's D_WorkExcepArgPos + 1, INFERENCE) and falls through
    to the illegal-input exit (entry | 7 -> 2975 / 29be: W10 := 1)"""
    w = m.A(m.x)
    if bound_other(w):
        if 'exc_x_no_r03' not in pimf.INJECTED:
            m.setR(3, (INT, 1))
        raise_exception(m, ILLEGAL, 0)
    return int_operand(m, m.x)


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
    if bound_other(w):
        # VPIM's Exception_1: the y detour (29ba / 2930 -> 0d88, R03 := 2)
        # returns on the non-integer, and the exit 2974 / 29c1 sets W10 := 2
        # (F3 family (A) leftovers, SYNTHETIC)
        m.setR(3, (INT, 2))
        raise_exception(m, ILLEGAL, 1, x=X_VALUE[0])
    v, refs = sderef(m, w)
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] not in (REF, REFx):
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    if refs[0][0] == REF or 'y_refx_frees' in pimf.INJECTED:
        free_refo(m, refs[0], None if 'y_free_own_tag' in pimf.INJECTED else VECT1)
    # a REFx (the MRB on, a shared reference): 0d88's REFx row ends at
    # 0da2 (ADF 3: MDR1, MAR1 := the value; family (B)'s reading), nothing
    # freed (F3 family (A) leftovers, SYNTHETIC, as int_operand's REFx x)
    if 'y_no_r03' not in pimf.INJECTED:
        m.setR(3, (INT, 2))
    return v


X_VALUE = [None]        # the first operand's value, for the exception's A[x]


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


def body_operands(m):
    a = body_x(m)
    X_VALUE[0] = a
    try:
        b = int_operand_y(m)
    finally:
        X_VALUE[0] = None
    return a, b


def overflow_dst(m, v):
    """VPIM's add / subtract / multiply write A3 BEFORE the overflow test
    (b_AddWithTag / b_SubtractWithTag / b_MultiplyWithTag, bsc_reg_ope.psl.c
    474-517: p_Add .. then p_MoveTag(src1, dst); kblt_b_integer_add's
    p_IfOverflow comes after), so the exception sees A3 = the result's low
    32 bits, INTo (HELD-SOURCE).  The held words restore A[z] (292a / 292b,
    24ef / 24f7): FIRMWARE DIFFERS, synth_check FAMA3_UNEQUAL"""
    if 'exc_dst_kept' not in pimf.INJECTED:
        m.setA(m.z, (INT, v & M32))


def body_result(m, f, cls=OVERFLOW, pos=None, raw=None):
    """A[z] := f(a, b); f None is the exception cls (VPIM's
    i_ExecuteBodyArith3Arg: the overflow, D_NULL, A3 written first (raw,
    overflow_dst); the shift count, _RANGE_OVERFLOW_EXCP, _ONE, tested
    before the shift, A3 not written)"""
    a, b = body_operands(m)
    r = f(_signed(a[1]), _signed(b[1]))
    if r is None:
        if raw is not None:
            overflow_dst(m, raw(_signed(a[1]), _signed(b[1])))
        raise_exception(m, cls, pos, x=a, y=b)
    m.setA(m.z, (INT, r & M32))


@routine('b_add')
def b_add_2928(m):
    """A[z] := A[x] + A[y] (HELD 455, 636); an overflow is the exception
    (VPIM i_ExecuteBodyArith3Arg 1139-1141)"""
    body_result(m, lambda a, b: no_overflow(a + b), raw=lambda a, b: a + b)


@routine('b_subtract')
def b_subtract_2938(m):
    """A[z] := A[x] - A[y] (HELD 170); an overflow is the exception"""
    body_result(m, lambda a, b: no_overflow(a - b), raw=lambda a, b: a - b)


@routine('b_shift_left')
def b_shift_left_2980(m):
    """A[z] := A[x] << A[y] (HELD 79; other counts SYNTHETIC); a count
    outside 0..31 is the exception (VPIM 1157-1160, InvalidArgRange), not run"""
    body_result(m, lambda a, b: None if count(b) is None else a << b, RANGE, 1)


@routine('b_shift_right')
def b_shift_right_2990(m):
    """A[z] := A[x] >> A[y], logical (SYNTHETIC); a count outside 0..31
    is the exception (VPIM 1161-1165), not run"""
    body_result(m, lambda a, b: None if count(b) is None else (a & M32) >> b, RANGE, 1)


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
    a, b = body_operands(m)
    sa, sb = _signed(a[1]), _signed(b[1])
    r = f(sa, sb)
    m.setR(3, lc(sa, sb, m.R(3)))
    if r is None:
        # the multiply's overflow: A3 written first (overflow_dst).  The
        # divide's zero divisor and 2^31 / -1: A3 is whatever the host's
        # _Divide / _Modulo leaves (VPIM's machine primitive, unspecified):
        # left as it was here (OURS)
        if f is mul_or_none:
            overflow_dst(m, sa * sb)
        raise_exception(m, ZERODIV if sb == 0 else OVERFLOW, None, x=a, y=b)
    m.setA(m.z, (INT, r & M32))


@routine('b_multiply')
def b_multiply_2948(m):
    """A[z] := A[x] x A[y]; an overflow is the exception (SYNTHETIC)"""
    body_muldiv(m, mul_or_none, mul_lc_r)


@routine('b_divide')
def b_divide_2958(m):
    """A[z] := A[x] / A[y] truncated; 0 or the overflow is the exception,
    not run (SYNTHETIC)"""
    body_muldiv(m, div_or_none, div_lc_r)


@routine('b_modulo')
def b_modulo_2968(m):
    """A[z] := A[x] mod A[y]; 0 or the overflow is the exception
    (SYNTHETIC)"""
    body_muldiv(m, mod_or_none, div_lc_r)


# -- complement, add_extended, subtract_extended (F3 family (A) leftovers,
# 2026-12-06, SYNTHETIC) ------------------------------------------------
@routine('complement')
def complement_3b20(m):
    """guard complement(Integer, ^NewInteger): A[y] := A[x] with every bit
    inverted; a non-integer fails (the PIMOS manual, e-builtin.tex 405-419;
    VPIM deleted kblt_integer_complement on 1990-02-28 and pimm.py has
    none, so the manual is the only contract).  A[x] held directly only:
    a REF x (whether the S stage dereferences for this nano-code, ACF 4
    DFF 2 ODPF 0, is not decided) and an unbound x are not run"""
    w = m.A(m.x)
    if w[0] & ~1 == REF or w[0] in UNBOUND_TAGS:
        raise Unreached('complement: operand %s (not run)' % fmt(w))
    if w[0] & ~1 != INT:
        fail_alt(m)
        return
    v = (w[1] ^ M32) if 'complement_neg' not in pimf.INJECTED else -_signed(w[1])
    m.setA(m.y, (INT, v & M32))


def ext_x(m):
    """an *_extended body's first operand.  Its entry is ODPF 3 (the
    guards' both-tested form): any operand not an integer held directly
    takes entry | 4, the call of 0d87 (R03 := 1), which dereferences x as
    0d88 does y (a REFo's cell freed onto R19 with VECT1o, a REFx's not)
    and returns to the entry on an integer, else the illegal-x exit 2a07
    (W10 := 1).  So R03 := 1 whenever x or y is not an integer held
    directly (y's 0d88 then makes it 2)"""
    w = m.A(m.x)
    if w[0] == INT and m.A(m.y)[0] == INT:
        return w
    m.setR(3, (INT, 1))
    if w[0] == INT:
        return w
    if bound_other(w):
        raise_exception(m, ILLEGAL, 0)
    v, refs = sderef(m, w)
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] not in (REF, REFx):
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    if refs[0][0] == REF:
        free_refo(m, refs[0], VECT1)
    return v


def extended(m, f):
    """two cells: body f(X = A[x], Y = A[y], ^Zh = A[z], ^Zl = A[w4]), w4 the
    second cell's first byte (VPIM klb_body_blt_bignum.psl.c: 'A1 | A2 /
    A3 | A4', I_DIntUDst = field 3, I_DIntLDst = field 4); X, Y read as
    32-bit unsigned (the PIMOS manual 622-638; VPIM kblt_b_add_extended 92,
    subtract 156; pimm.py i_add_extended / i_subtract_extended); the
    operands as the other bodies' (x first, a non-integer the exception,
    VPIM i_BodyBltExtendedInt4Arg_Sub).  Then R04 := the next instruction
    (pc + 2: HELD-derived, the end at 29d4 / 29e4 adds nothing, unlike
    the END_WORD_R04 bodies)"""
    a = ext_x(m)
    X_VALUE[0] = a
    try:
        b = int_operand_y(m)
    finally:
        X_VALUE[0] = None
    hi, lo = f(a[1] & M32, b[1] & M32)
    w4 = m.M(m.pc + 1)[1] >> 24
    m.setA(m.z, (INT, hi))
    m.setA(w4, (INT, lo & M32))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


@routine('add_extended')
def add_extended_29c8(m):
    """Zl := the low 32 bits of X + Y, Zh := the carry (SYNTHETIC)"""
    def f(a, b):
        s = a + b
        return (s >> 32 if 'ext_no_carry' not in pimf.INJECTED else 0), s
    extended(m, f)


@routine('subtract_extended')
def subtract_extended_29d8(m):
    """Z := X - Y modulo 2^32, Borrow := 1 when X < Y unsigned (SYNTHETIC)"""
    extended(m, lambda a, b: (1 if a < b else 0, a - b))
