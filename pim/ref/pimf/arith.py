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
from pimf import routine, Unreached, fmt, M32, INT, REF, REFx, UNDF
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


# the bodies whose y was run unbound (decision 25; F4 twenty-third: b_add
# at ipl:boot/0 562454, b_and at 568907: 29a1 'call 29ba', 29ba 'call 0d88')
# and b_or at 568908 (29a9 'call 29ba')
# (add_extended: F4 thirty-third milestone, OBSERVED ipl:boot/0 199293725,
# 29c9 'call 0d88', return 29ca; injection 'addx_y_unbound_off')
Y_UNBOUND_RUN = {'b_add', 'b_and', 'b_or', 'add_extended'}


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
    if v is not None and v[0] == INT | 1 and len(refs) == 1 and 'iy_intx_off' not in pimf.INJECTED:
        # (a REF to an INTx: the value, its cell kept, 0dc4; F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199482061.  Injection 'iy_intx_off')
        m.setR(3, (INT, 2))
        return (INT, v[1])
    if v is None and m.name in Y_UNBOUND_RUN and len(refs) == 1 and refs[0][0] == REF \
            and m.M(refs[0][1])[0] == UNDF and 'ba_y_unbound_off' not in pimf.INJECTED \
            and not (m.name == 'add_extended' and 'addx_y_unbound_off' in pimf.INJECTED):
        # F4 twenty-third milestone (owner decision 25; OBSERVED ipl:boot/0
        # 562454, b_add's y a REFo to an unbound variable): 2929 'call
        # 2930', 2930 'W11 <- MDR1' (x's value) 'call 0d88' -> 0dd2 ->
        # 0de0-0de2 (jr 2) -> 0dda 'opd9 <- XR' (x's value) -> 0de3 'opda
        # <- MAR1' (the REF) -> 4d80, the shared suspension
        # (bodies.body_builtin_suspend), its two frames 292a / 2931 left
        # (f4_count bb_susp_frame_ba_y).  Injection 'ba_y_unbound_off'
        m.setR(3, (INT, 2))
        import bodies
        bodies.body_builtin_suspend(m, w, refs, 2, (X_VALUE[0],))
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


# -- multiply_extended, divide_extended (F3 family (A), the remaining kinds,
# 2026-12-06, SYNTHETIC).  The results from the contracts (the PIMOS
# manual, VPIM, pimm.py); the R03 / R04 side effects HELD-derived (the held
# words' loop counter lc and the exits' order, each with a model injection).
def mul_ext_lc(a, b, r03):
    """R03 after the held multiply_extended 254d-2575 (HELD-derived): the
    smaller factor m (unsigned, 254d) is the multiplier; 2552 / 2553 write
    0, 0 for m = 0 and leave lc; else 2558 / 255b load lc := 33 - the
    leading zeros (the bits of m, plus one), one pass per bit, the last
    pass (m's bit 'bits', 0) returning at 2568 with lc 0.  For m of 32
    bits the extra pass tests m's bit 0 again (rotated round): set, it
    returns at 256e before 2568's '-- lc', so lc is left at 1"""
    if 'mul_ext_lc_off' in pimf.INJECTED:
        return r03
    m = min(a, b)
    if m == 0:
        return r03
    return (INT, 1 if m >> 31 and m & 1 else 0)


@routine('multiply_extended')
def multiply_extended_29e8(m):
    """body multiply_extended(X, Y, ^Zh, ^Zl): X * Y read as 32-bit
    unsigned, Zh := the high word, Zl := the low (the PIMOS manual
    e-builtin.tex 638-645; VPIM kblt_b_multiply_extended,
    klb_body_blt_bignum.psl.c 221-238; pimm.py i_multiply_extended).  The
    operands as add_extended's (ext_x, int_operand_y); R03 mul_ext_lc"""
    def f(a, b):
        p = a * b
        return p >> 32, p
    a = ext_x(m)
    X_VALUE[0] = a
    try:
        b = int_operand_y(m)
    finally:
        X_VALUE[0] = None
    hi, lo = f(a[1] & M32, b[1] & M32)
    w4 = m.M(m.pc + 1)[1] >> 24
    m.setR(3, mul_ext_lc(a[1] & M32, b[1] & M32, m.R(3)))
    m.setA(m.z, (INT, hi))
    m.setA(w4, (INT, lo & M32))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


def int_operand_z(m, x, y):
    """divide_extended's third operand Y = A[z] (VPIM kblt_b_divide_extended:
    f_ActiveDeref, an INT or the exception, position 2): held directly, or
    through one REFo / REFx, dereferenced by 0d89 (2a03; R03 := 3, as 0d87
    / 0d88's 1 / 2; a REFo's cell onto R19 with VECT1o, as int_operand_y).
    Another bound value: the exit 2a0a-2a0d, W10 := 3 (INFERENCE: the
    position + 1, as 1 / 2 for x / y)"""
    w = m.A(m.z)
    if w[0] == INT:
        return w
    m.setR(3, (INT, 3))
    if bound_other(w):
        raise_exception(m, ILLEGAL, 2, x=x, y=y)
    v, refs = sderef(m, w)
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] not in (REF, REFx):
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    if refs[0][0] == REF:
        free_refo(m, refs[0], VECT1)
    return v


def div_ext_r03(h, lo, d, r03):
    """R03 after the held divide_extended 2576-25c6 (HELD-derived): 2578
    loads lc := 32 (with the zero divisor's branch: so 32 at that
    exception too); the loops count it to 0, and the paths with no loop
    keep 32: Xh = 0 with Xl < Y (257c / 258f: Z := 0) or with Y >= 2^31
    (258d: Z := 1).  The overflow exit (25aa) keeps 32"""
    if 'div_ext_lc_off' in pimf.INJECTED:
        return r03
    if d == 0 or h >= d or h == 0 and (lo < d or d >> 31):
        return (INT, 32)
    return (INT, 0)


@routine('divide_extended')
def divide_extended_29f8(m):
    """body divide_extended(Xh, Xl, Y, ^Z, ^Mod): the unsigned 64-bit Xh:Xl
    divided by the unsigned 32-bit Y, Z := the quotient, Mod := the
    remainder (the PIMOS manual e-builtin.tex 647-660 'devide_extended';
    VPIM kblt_b_divide_extended, klb_body_blt_bignum.psl.c 294-405: Y = 0
    is _INTEGER_ZERO_DIVISION_EXCP, then Xh >= Y (the quotient wider than
    32 bits) _INTEGER_OVERFLOW_EXCP; pimm.py i_divide_extended).  Xh =
    A[x], Xl = A[y], Y = A[z], Z = A[w4], Mod = A[w5], w4 / w5 the second
    cell's first two bytes.  R03 div_ext_r03; at the overflow R04 := the
    next instruction first (HELD-derived: 25a1 writes it before 25a3's
    test, so the exception sees it; the zero divisor's 257f does not)"""
    a = ext_x(m)
    X_VALUE[0] = a
    try:
        b = int_operand_y(m)
    finally:
        X_VALUE[0] = None
    c = int_operand_z(m, a, b)
    h, lo, d = a[1] & M32, b[1] & M32, c[1] & M32
    m.setR(3, div_ext_r03(h, lo, d, m.R(3)))
    if d == 0:
        raise_exception(m, ZERODIV, None, x=a, y=b)
    if h >= d:
        if 'div_ext_r04_late' not in pimf.INJECTED:
            m.setR(4, (pimf.COD, m.pc + 2))
        raise_exception(m, OVERFLOW, None, x=a, y=b)
    q, r = divmod(h << 32 | lo, d)
    w = m.M(m.pc + 1)[1]
    m.setA(w >> 24, (INT, q))
    m.setA(w >> 16 & 0xff, (INT, r))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2



# -- the bignum compares (F3 family (A), the bignum kinds, 2026-12-07,
# SYNTHETIC).  The results from the contracts (the PIMOS manual, VPIM,
# pimm.py), NOT from the held words.
STRG = 0x0e


def bignum_words(m, w):
    """the elements of a bignum operand, dereferenced as the S stage does
    (sderef: no cell freed), or None when it is not a 32-bit string
    multiple-precision integer: not a string, an element size other than
    32 (the descriptor's type, bits 26..24, other than 5), or a leading
    zero word (VPIM str_bignum.psl.c s_IfBignumLessThan: the guard fails;
    pimm.py bignum_order).  An unbound operand: Unreached (the suspension
    arm is not run)"""
    v, refs = sderef(m, w)
    if v is None:
        raise Unreached('%s: an unbound operand (the suspension arm) not run' % m.name)
    if v[0] & ~1 != STRG:
        return None
    d = m.M(v[1])[1]
    if (d >> 24) & 7 != 5:
        return None
    n = d & 0xffffff
    e = [m.M(v[1] + 1 + i)[1] & M32 for i in range(n)]
    if e and e[0] == 0:
        return None
    return e


def bignum_lc(m, less):
    """R03 after the held compares 50c8 / 50e3 (HELD-derived, the loop
    counter lc): 50ca loads lc := A[x]'s element count, the descriptor's
    low 24 bits with its tag (CDESC), once A[x] is a string; the type,
    empty and leading-zero tests leave it.  Unequal lengths: lc - 1 when
    the guard fails (50d7 / its twin decrement before the fail jump), lc
    when it succeeds.  Equal lengths n, the first differing word i: 0
    when i >= n - 1, else n - 1 - i when A[x]'s word is the smaller, n -
    2 - i when the larger (one decrement per word pair, 50d7 / 50da,
    the ending word's own).  None: R03 unchanged (A[x] not a string)"""
    if 'bignum_lc_off' in pimf.INJECTED:
        return None
    vx, _ = sderef(m, m.A(m.x))
    if vx is None or vx[0] & ~1 != STRG:
        return None
    d = m.M(vx[1])
    lc = (d[0], d[1] & 0xffffff)
    a = bignum_words(m, m.A(m.x))
    b = bignum_words(m, m.A(m.y))
    if a is None or b is None or not a or not b:
        return lc
    if len(a) != len(b):
        ok = (len(a) < len(b)) == less
        return lc if ok else (lc[0], lc[1] - 1)
    n = len(a)
    i = next((k for k in range(n) if a[k] != b[k]), n)
    if i >= n - 1:
        return (lc[0], 0)
    return (lc[0], n - 1 - i if a[i] < b[i] else n - 2 - i)


def bignum_compare(m, less):
    """the guard's result on bignum_order, R03 bignum_lc"""
    o = bignum_order(m)
    lc = bignum_lc(m, less)
    if lc is not None:
        m.setR(3, lc)
    if o is None or (o >= 0 if less else o < 0):
        fail_alt(m)


def bignum_order(m):
    """-1, 0, 1 for A[x] against A[y] read as unsigned multiple-precision
    integers (the PIMOS manual e-builtin.tex 665-697: "32-bit strings ...
    handled as though they represented unsigned integer values.  The MSB
    is the zeroth element and is zero suppressed"; VPIM s_CompareBIGNUM:
    the longer is the larger, equal lengths word by word from element 0),
    or None when either is not a bignum (the guard fails)"""
    a = bignum_words(m, m.A(m.x))
    b = bignum_words(m, m.A(m.y))
    if a is None or b is None:
        return None
    if len(a) != len(b):
        return -1 if len(a) < len(b) else 1
    return (a > b) - (a < b)


@routine('bignum_less_than')
def bignum_less_than_50c8(m):
    """guard bignum_less_than(B1, B2): B1 < B2, else R04 := R11 (SYNTHETIC)"""
    bignum_compare(m, True)


@routine('bignum_not_less_than')
def bignum_not_less_than_50e3(m):
    """guard bignum_not_less_than(B1, B2): B1 >= B2, else R04 := R11 (SYNTHETIC)"""
    bignum_compare(m, False)


# -- add_bignum (F3 family (A), the bignum kinds, 2026-12-07, SYNTHETIC).  The
# value from the contracts (the PIMOS manual 703-717, VPIM kblt_b_add_bignum
# / f_Add_BIGNUM_Sub / s_Add_BIGNUM, pimm.py i_add_bignum); the record it is
# written into, the reclaim of the operands and R03 HELD-derived (each
# with a model injection).
BIGNUM_TYPE = 5


def body_bignum(m, n, pos):
    """a body bignum operand held directly (the REF arms, 0d87 / 0d88, are
    NOT run here): -> (word, elements); VPIM's Exception_<pos> when it is
    bound to anything other than a 32-bit string, or has a leading zero
    word (VPIM kblt_b_add_bignum: the type first, the leading zero after
    both types)"""
    w = m.A(n)
    if w[0] & ~1 == REF and len(sderef(m, w)[1]) == 1 and sderef(m, w)[0] is not None \
            and sderef(m, w)[0][0] & ~1 == STRG and 'bignum_ref_off' not in pimf.INJECTED:
        # (a string through one REF, 0d87's walk; F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199418222, multiply_bignum_word's X a REFo to
        # a STRGx, the cell kept.  Injection 'bignum_ref_off')
        from vector import body_operand
        w = body_operand(m, n, pos + 1)
    if w[0] & ~1 != STRG:
        if w[0] in UNBOUND_TAGS or w[0] & ~1 == REF:
            raise Unreached('%s: operand %s (the dereference / suspension) not run' % (m.name, fmt(w)))
        # not a string: the entry calls 0d87 / 0d88 (R03 := the position,
        # 1-based, as body_x / int_operand_y), which returns on it
        if 'bignum_exc_no_r03' not in pimf.INJECTED:
            m.setR(3, (INT, pos + 1))
        raise_exception(m, ILLEGAL, pos)
    d = m.M(w[1])[1]
    if (d >> 24) & 7 != BIGNUM_TYPE:
        raise_exception(m, ILLEGAL, pos)
    return w, [m.M(w[1] + 1 + i)[1] & M32 for i in range(d & 0xffffff)]


def free_string(m, w):
    """the reclaim of an MRB-off string's record (HELD-derived: 5207 / 5208
    -> 520a -> 30b4, 30b7-30ba): cells := its words + 1; 1 cell onto R19
    (30b5), 2 onto R1a (30b6), 3 .. 7 onto the sized head (10 : cells)
    (30ba -> 3097 / 3098): the record's first cell := the old head, the
    head := {VECT0x, record}.  An MRB-on string is not reclaimed.
    Injection 'bignum_free_off'"""
    if w[0] & 1 or 'bignum_free_off' in pimf.INJECTED:
        return
    cells = (m.M(w[1])[1] & 0xffffff) + 1
    if cells == 1:
        h = m.R(0x19)
        m.setM(w[1], h)
        m.setR(0x19, (VECT0x, w[1]))
    elif cells == 2:
        h = m.R(0x1a)
        m.setM(w[1], h)
        m.setR(0x1a, (VECT0x, w[1]))
    elif cells <= 7:
        head = 0xa0000000 + cells
        m.setM(w[1], m.M(head))
        m.setM(head, (VECT0x, w[1]))
    else:
        raise Unreached('%s: the reclaim of a record of %d cells (30b9 -> 6c21) not run' % (m.name, cells))


VECT0x = 0x11


def bn_value(e):
    v = 0
    for x in e:
        v = v << 32 | x
    return v


@routine('add_bignum')
def add_bignum_5103(m):
    """body add_bignum(BigX = A[x], BigY = A[y], ^BigZ = A[z]): the unsigned
    sum.  X empty: A[z] := Y as it is, X reclaimed; Y empty: A[z] := X, Y
    reclaimed (VPIM: f_CopyStringMRB, a pointer copy of an MRB-off
    string).  Otherwise a new string of the longer's length, one word more
    when the last carry is 1, then X and Y reclaimed (MRB off).  The record
    (HELD-derived, add_bignum_record): one cell more than the words when
    the top words can carry (equal lengths with x0 + y0 + 1 >= 2^32, or the
    longer's top word all ones: 5120 / 5121), the words then moved down
    when no carry came (5145-5148), the record's last cell left with the
    low word.  SYNTHETIC"""
    from vector import _new_string_cell
    wx, ex = body_bignum(m, m.x, 0)
    X_VALUE[0] = None
    wy, ey = body_bignum(m, m.y, 1)
    if ex and ex[0] == 0:
        raise_exception(m, ILLEGAL, 0)
    if ey and ey[0] == 0:
        raise_exception(m, ILLEGAL, 1)
    if not ex or not ey:
        keep, drop = (wy, wx) if not ex else (wx, wy)
        m.setA(m.z, copy_mrb(m, keep))
        free_string(m, drop)
        return
    n = max(len(ex), len(ey))
    s = bn_value(ex) + bn_value(ey)
    if len(ex) == len(ey):
        wide = ex[0] + ey[0] + 1 > M32
    else:
        wide = (ex if len(ex) > len(ey) else ey)[0] == M32
    if 'add_bignum_record' in pimf.INJECTED:
        wide = s >> (32 * n) != 0
    words = n + (1 if s >> (32 * n) else 0)
    c = _new_string_cell(m, n + 1 + (1 if wide else 0))
    m.setM(c, (CDESC, BIGNUM_TYPE << 24 | words))
    for i in range(words):
        m.setM(c + 1 + i, (INT, (s >> (32 * (words - 1 - i))) & M32))
    if wide and words == n:
        m.setM(c + 1 + n, (INT, s & M32))
    m.setA(m.z, (STRG, c))
    if 'add_bignum_r03_off' not in pimf.INJECTED:
        m.setR(3, add_bignum_r03(ex, ey, words > n))
    free_string(m, wx)
    free_string(m, wy)


def add_bignum_r03(ex, ey, carry):
    """R03 after the held add (HELD-derived): the word loops count lc down
    to 0 (5135 / 513b, lc tagged CDESC from the length); a last carry
    loads lc := the words - 1 = n at 5142 (the shorter's ... tag: INT when
    Y is the longer, CDESC otherwise, as observed).  Injection
    'add_bignum_r03_off'"""
    n = max(len(ex), len(ey))
    if not carry:
        return (CDESC, 0)
    return (INT if len(ey) > len(ex) else CDESC, n)


STRG, CDESC = 0x0e, 0x25


def bignum_operands(m):
    """X = A[x], Y = A[y] for add / subtract_bignum: (wx, ex, wy, ey), or
    VPIM's exception (kblt_b_add_bignum / kblt_b_subtract_bignum: X's type
    (position 0), Y's (1), then a leading zero word in X (0), in Y (1))"""
    wx, ex = body_bignum(m, m.x, 0)
    wy, ey = body_bignum(m, m.y, 1)
    if ex and ex[0] == 0:
        raise_exception(m, ILLEGAL, 0)
    if ey and ey[0] == 0:
        raise_exception(m, ILLEGAL, 1)
    return wx, ex, wy, ey


@routine('subtract_bignum')
def subtract_bignum_5149(m):
    """body subtract_bignum(BigX = A[x], BigY = A[y], ^Borrow = A[z], ^BigZ =
    A[w4]): |X - Y|, Borrow 1 when X < Y (the PIMOS manual 720-727; VPIM
    kblt_b_subtract_bignum / f_Subtract_BIGNUM_Sub; pimm.py
    i_subtract_bignum).  Y empty: Z := X, Borrow 0, Y reclaimed; X empty:
    Z := Y, Borrow 1, X reclaimed; X = Y: Z := a new empty string, Borrow
    0.  Otherwise a new string, then X and Y reclaimed (MRB off).
    The record (HELD-derived, labelled): equal lengths skip the equal top
    words (51b6-51bc), so it is sized by the words from the first that
    differs; unequal, by the longer; the difference is written at that
    width and, when it has leading zero words, its words moved down
    (51b0-51b5), the cells past them left as written.  SYNTHETIC"""
    from vector import _new_string_cell
    wx, ex, wy, ey = bignum_operands(m)
    w4 = m.M(m.pc + 1)[1] >> 24
    if not ey or not ex:
        keep, drop, borrow = (wx, wy, 0) if not ey else (wy, wx, 1)
        m.setA(m.z, (INT, borrow))
        m.setA(w4, copy_mrb(m, keep))
        free_string(m, drop)
        m.setR(4, (pimf.COD, m.pc + 2))
        m.npc = m.pc + 2
        return
    vx, vy = bn_value(ex), bn_value(ey)
    if vx == vy:
        c = _new_string_cell(m, 1)
        m.setM(c, (CDESC, BIGNUM_TYPE << 24))
        m.setR(3, (INT, 0xd))
        m.setA(m.z, (INT, 0))
        m.setA(w4, (STRG, c))
    else:
        n = max(len(ex), len(ey))
        if len(ex) == len(ey) and 'sub_bignum_no_skip' not in pimf.INJECTED:
            n -= next(i for i in range(n) if ex[i] != ey[i])
        d = abs(vx - vy)
        k = max(1, (d.bit_length() + 31) // 32)
        c = _new_string_cell(m, n + 1)
        for i in range(n):
            m.setM(c + 1 + i, (INT, (d >> (32 * (n - 1 - i))) & M32))
        for i in range(k):
            m.setM(c + 1 + i, (INT, (d >> (32 * (k - 1 - i))) & M32))
        m.setM(c, (CDESC, BIGNUM_TYPE << 24 | k))
        m.setA(m.z, (INT, 1 if vx < vy else 0))
        m.setA(w4, (STRG, c))
        if n > 1 and 'sub_bignum_r03_off' not in pimf.INJECTED:
            m.setR(3, sub_bignum_r03(ex, ey, n, k))
    free_string(m, wx)
    free_string(m, wy)
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


def sub_bignum_r03(ex, ey, n, k):
    """R03 after the held subtract of width n > 1 (HELD-derived; a width of
    1 takes 518c-5193, no loop, R03 as the allocation left it): the word
    loops count lc to 0; when the result's top word can be 0 (the larger's
    top word, from the first differing one, less the smaller's, 0 if it is
    shorter, is 1: 517e / 5187 'sub_with_one' zero, flag sw01) 51ae loads
    lc := n - 1 (from MDR2: tagged INT when Y is the longer, else CDESC),
    which the move-down loop (51b0-51b5) counts to 0 when leading zeros
    came (k < n); otherwise {CDESC, 0}.  Injection 'sub_bignum_r03_off'"""
    big, small = (ex, ey) if bn_value(ex) > bn_value(ey) else (ey, ex)
    i = len(big) - n
    top_s = small[i] if len(small) == len(big) else 0
    if big[i] - top_s != 1:
        return (CDESC, 0)
    tag = INT if len(ey) > len(ex) else CDESC
    return (tag, n - 1 if k == n else 0)


def copy_mrb(m, w):
    """VPIM f_CopyStringMRB: an MRB-off string's pointer as it is, an MRB-on
    one copied into a new record (vector.copy_string)"""
    if not w[0] & 1:
        return w
    from vector import copy_string
    return copy_string(m, w)


@routine('multiply_bignum_word')
def multiply_bignum_word_51bd(m):
    """body multiply_bignum_word(BigX = A[x], Y = A[y], ^BigZ = A[z]): X times
    Y read as 32-bit unsigned (the PIMOS manual 703-709; VPIM
    kblt_b_multiply_bignum_by_word / f_Multiply_BIGNUM_By_Word_Sub /
    s_Multiply_BIGNUM_By_Word; pimm.py i_multiply_bignum_word).  X's type,
    X's leading zero (position 0), then Y not an integer (position 1:
    0d88, R03 := 2).  X empty: A[z] := X (copied when MRB on, VPIM); Y =
    0: a new empty string, X reclaimed; otherwise a new string of X's
    length + 1 (VPIM's), the product written at that width and moved down
    a word when its top word is 0 (51e9-51ee: the record's last cell left
    as written), X not reclaimed (HELD-derived, below).  SYNTHETIC"""
    from vector import _new_string_cell
    wx, ex = body_bignum(m, m.x, 0)
    if ex and ex[0] == 0:
        raise_exception(m, ILLEGAL, 0)
    y = m.A(m.y)
    if y[0] != INT:
        if y[0] in UNBOUND_TAGS or y[0] & ~1 == REF:
            raise Unreached('%s: operand %s (the dereference / suspension) not run' % (m.name, fmt(y)))
        if 'bignum_exc_no_r03' not in pimf.INJECTED:
            m.setR(3, (INT, 2))
        raise_exception(m, ILLEGAL, 1)
    yv = y[1] & M32
    if not ex:
        # (through a REF the string itself, its MRB on, no copy: F4 thirty-
        # third milestone, OBSERVED ipl:boot/0 199418222, HELD .. 51d6.
        # Injection 'bignum_empty_copy')
        m.setA(m.z, wx if m.A(m.x)[0] & ~1 == REF and 'bignum_empty_copy' not in pimf.INJECTED
               else copy_mrb(m, wx))
        return
    if yv == 0:
        c = _new_string_cell(m, 1)
        m.setM(c, (CDESC, BIGNUM_TYPE << 24))
        m.setR(3, (INT, 0xd))
        m.setA(m.z, (STRG, c))
        free_string(m, wx)
        return
    n = len(ex) + 1
    p = bn_value(ex) * yv
    k = n if p >> (32 * (n - 1)) else n - 1
    c = _new_string_cell(m, n + 1)
    for i in range(n):
        m.setM(c + 1 + i, (INT, (p >> (32 * (n - 1 - i))) & M32))
    for i in range(k):
        m.setM(c + 1 + i, (INT, (p >> (32 * (k - 1 - i))) & M32))
    m.setM(c, (CDESC, BIGNUM_TYPE << 24 | k))
    m.setA(m.z, (STRG, c))
    if 'mul_bignum_r03_off' not in pimf.INJECTED:
        m.setR(3, (CDESC, 0))       # HELD-derived: the word loop's lc
    # HELD-derived (a FINDING against VPIM, heap only): X is NOT reclaimed
    # here.  51ee reads W11 for the reclaim test, and the word multiply
    # 2565 (multiply_extended's, F3 (A) remaining kinds) has overwritten
    # W11 with its high word, so 520c's tag test fails.  VPIM reclaims an
    # MRB-off X (f_Multiply_BIGNUM_By_Word_Sub L_END3).  Injection
    # 'mul_bignum_reclaim' (VPIM's)
    if 'mul_bignum_reclaim' in pimf.INJECTED:
        free_string(m, wx)
