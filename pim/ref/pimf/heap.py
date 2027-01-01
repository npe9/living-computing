"""pimf: the marked moves, new_vector, merge and suspend.  See pimf.py
for the labels."""
import pimf
from pimf import (routine, Unreached, fmt, dispatch, argv_write, sp_write, INT, ATOM, REF, REFx,
                  HOOK, VDESC, VECT, MOD, CDESC, PREDH, MGHOK, NIL, COD, GOAL, LIST, STRG, UNDF, DREF, M32)
from state import MHOOK
from guards import FREE_STAMP, sderef, free_refo
VECT1, VECT6 = 0x12, 0x1c


def marked(m, n, unbound=False):
    """A[n] made a shared copy for a marked move -> the value, written
    back to A[n] (HELD 557, 946, 1135; F4 fifth milestone, SYNTHETIC on
    the held words at boot0 71, f4_arms smv_* / pmv_* / wmv_*, the rows
    32a0-32c8, 3262-3297, 3222-3257):
      an atomic value (INT, ATOM) with its MRB off; an MRB-off pointer
        (LIST, STRG, VECT1..6, VECT) with its MRB on (32a8, 3288, 3248);
        an MRB-on pointer as it stands;
      through one REFo: the value so, its cell freed onto R19 (R19's own
        tag) unless the value's MRB is on (3279 -> 3263 / 32c3 write the
        value back: kept);
      through one REFx: an atomic value with its MRB off, nothing freed
        (32a1 / 32a5, HELD 1135);
      a REFo to an unbound variable (put / write only, unbound): A[n] :=
        the REF with its MRB on, the variable kept (3272 / 3256).
    Other shapes raise."""
    w = m.A(n)
    more = 'mv_more_off' not in pimf.INJECTED
    # (put_marked_value the same, 327c 3283: 199508121; injection 'pmv_mod_off')
    if w[0] == pimf.MOD and (m.name == 'write_marked_value' or unbound and 'pmv_mod_off' not in pimf.INJECTED) and 'wmv_mod_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199273199, HELD
        # 323c 3243): a module held directly as it stands.  Injection
        # 'wmv_mod_off'
        return w
    if w[0] == REFx and unbound and m.M(w[1])[0] == pimf.COD and 'wmv_refx_code_off' not in pimf.INJECTED:
        # (a code word through a REFx: 199331784, HELD 323c 3241 323d 323e
        # 3253; injection 'wmv_refx_code_off')
        w = m.M(w[1])
        m.setA(n, w)
        return w
    if w[0] == pimf.COD and unbound and 'wmv_code_off' not in pimf.INJECTED:
        # (a COD the same: 199296585, HELD 323c 3253, and put_marked_value's
        # 199342441, 327c 3293 3297; injection 'wmv_code_off')
        return w
    mh = 'mhook_marked_off' not in pimf.INJECTED
    if w[0] == REF and more and unbound and (
            m.M(w[1])[0] == UNDF or mh and m.M(w[1])[0] == MHOOK
            or m.M(w[1])[0] & ~1 == HOOK and 'pmv_hook_off' not in pimf.INJECTED):
        # (an MHOOKed variable as an unbound one: F4 sixth milestone,
        # f4_arms pmv_mh_o / wmv_mh_o, 3279 3272 / 3239 3256 3257; a HOOKed
        # one the same: F4 nineteenth milestone, ipl:boot/0 4586,
        # put_marked_value 3278-327b 3272 3295 3296, the cell written and
        # written back as it was; injection 'pmv_hook_off')
        v = (REFx, w[1])
        m.setA(n, v)
        return v
    if w[0] == REFx and unbound and (
            m.M(w[1])[0] & ~1 == HOOK and 'pmv_refx_hook_off' not in pimf.INJECTED
            # (an UNDF the same: OBSERVED ipl:boot/0 68715; injection
            # 'pmv_refx_undf_off')
            or m.M(w[1])[0] == UNDF and 'pmv_refx_undf_off' not in pimf.INJECTED
            # (an MHOOK the same: F4 thirty-third milestone, OBSERVED
            # ipl:boot/0 199297002; injection 'pmv_refx_mhook_off')
            or m.M(w[1])[0] == MHOOK and 'pmv_refx_mhook_off' not in pimf.INJECTED):
        # F4 twenty-second milestone (owner decision 32; OBSERVED ipl:boot/0
        # 66757, put_marked_value on a REFx to a HOOKo: 327c 3281 327d 327e
        # 3292 3291 3297, nothing freed): A[n] := the REFx as held.  A
        # REFx to an UNDF / MHOOK, or a chain of two, NOT run.  Injection
        # 'pmv_refx_hook_off' (the old raise)
        m.setA(n, w)
        return w
    if w[0] == REFx and mh and not unbound and (
            m.M(w[1])[0] == MHOOK
            # F4 twenty-eighth milestone (OBSERVED ipl:boot/0 14376238,
            # set_marked_value of a REFx to an unbound variable, HELD 7
            # words 32b8 32b9 32a1 3298 3299 32b2 32b4): the same.
            # INFERENCE (one case).  Injection 'smv_refx_undf_off'
            or m.M(w[1])[0] == UNDF and 'smv_refx_undf_off' not in pimf.INJECTED
            # (a REFx to a HOOKx the same: OBSERVED ipl:boot/0 14392378, the
            # same 7 words; injection 'smv_refx_hookx_off')
            or m.M(w[1])[0] == HOOK | 1 and 'smv_refx_hookx_off' not in pimf.INJECTED):
        # F4 sixth milestone (f4_arms smv_mh_x: 32b4): set_marked_value of a
        # REFx to an MHOOKed variable: the REFx as held, A[n] unchanged.
        return w
    if w[0] == REF and mh and not unbound and 'smv_mhook_o_off' not in pimf.INJECTED \
            and (m.M(w[1])[0] == MHOOK
                 or m.M(w[1])[0] == UNDF and 'smv_unbound_o_off' not in pimf.INJECTED
                 # F4 twenty-first milestone (OBSERVED ipl:boot/0 5529, the
                 # same 8 held words on a REFo to a HOOKo variable; injection
                 # 'smv_hook_o_off')
                 or m.M(w[1])[0] == HOOK and 'smv_hook_o_off' not in pimf.INJECTED):
        # (an unbound variable the same: SYNTHETIC f4_arms smv_refo_unbound,
        # held-stop at 32d2 before the reading; injection 'smv_unbound_o_off')
        # F4 fourteenth milestone (OBSERVED, ipl:boot0 1703; 32b8 32ba-32bd
        # 32d2 32d4 32d5, with f4_count's 'smv_mhook_r19' reading of 32d2):
        # through a REFo, the cell is pushed on R19 and the push undone
        # (32ba / 32bb, 32d2 / 32d4: R19 and the cell as they were), and the
        # REF made MRB on: A[n] := {REFx, cell}, as put / write's arm above
        v = (REFx, w[1])
        m.setA(n, v)
        return v
    if w[0] & ~1 == REF and m.M(w[1])[0] == REFx and m.M(m.M(w[1])[1])[0] == MHOOK \
            and 'mv_refx_mhook_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: a chain to an MHOOKed variable whose
        # second word is a REFx.  set_marked_value (OBSERVED ipl:boot/0
        # 199344750, 199347689, HELD 10 words 32b8 32b9 (32a1 3298 3299) x2
        # 32b2 32b4): A[n] := the second REFx.  write_marked_value of a REFo
        # (199344513, HELD 9 words 3238-323b 3221 3234 3235 3252 3257): A[n]
        # := the REF itself, MRB on, the push on R19 undone.  Injection
        # 'mv_refx_mhook_off'
        if not unbound and w[0] == REFx:
            v = m.M(w[1])
            m.setA(n, v)
            return v
        # (set_marked_value of a REFo the same as write's: 199352610, HELD
        # 10 words; injection 'smv_refo_refx_mhook_off')
        if w[0] == REF and (unbound or 'smv_refo_refx_mhook_off' not in pimf.INJECTED):
            v = (REFx, w[1])
            m.setA(n, v)
            return v
    if not unbound and w[0] == REFx and m.M(w[1])[0] == REFx and m.M(m.M(w[1])[1])[0] == UNDF \
            and 'smv_refx2_undf_off' not in pimf.INJECTED:
        # MC-F4 (2026-12-30; MODEL-STARTED, the sweep's census 200707573):
        # set_marked_value of two REFx to an unbound variable, HELD 10
        # words 32b8 32b9 (32a1 3298 3299) x2 32b2 32b4, the words of the
        # MHOOK arm above: A[n] := the second REFx, nothing freed.
        # INFERENCE (word path).  Injection 'smv_refx2_undf_off'
        v = m.M(w[1])
        m.setA(n, v)
        return v
    if unbound and w[0] == REFx and m.M(w[1])[0] == REFx and m.name == 'write_marked_value' \
            and m.M(m.M(w[1])[1])[0] & ~1 in (INT, ATOM) and 'wmv_refx2_atomic_off' not in pimf.INJECTED:
        # MC-F4 (2026-12-30; MODEL-STARTED, census 193124594):
        # write_marked_value of two REFx to an atomic value, HELD 8 words
        # 323c (3241 323d 323e) x2 3242: A[n] := the value, MRB off, nothing
        # freed (as one REFx, below).  INFERENCE; an ATOMo run, the others
        # by the rule.  Injection 'wmv_refx2_atomic_off'
        v = m.M(m.M(w[1])[1])
        v = (v[0] & ~1, v[1])
        m.setA(n, v)
        return v
    if unbound and w[0] == REFx and m.M(w[1])[0] == REFx \
            and m.M(m.M(w[1])[1])[0] in (UNDF, HOOK, HOOK | 1, MHOOK) and 'wmv_refx2_off' not in pimf.INJECTED:
        # (two REFx to a variable: A[n] := the second; F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199380414, HELD 9 words 323c (3241
        # 323d 323e) x2 3252 3257.  Injection 'wmv_refx2_off')
        v = m.M(w[1])
        m.setA(n, v)
        return v
    if unbound and w[0] == REF and m.M(w[1])[0] == REF \
            and m.M(m.M(w[1])[1])[0] == 0x28 and 'pmv_chain2_merger_off' not in pimf.INJECTED:
        # (two REFo to a merger's input: the first cell freed, A[n] := the
        # second, MRB on; F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199394763, HELD 10 words (3278 3279 327a) x2 327b 3272 3295 3296.
        # Injection 'pmv_chain2_merger_off')
        v = (REFx, m.M(w[1])[1])
        free_refo(m, w, FREE_STAMP)
        m.setA(n, v)
        return v
    if unbound and w[0] == REF and m.M(w[1])[0] == REF and m.M(m.M(w[1])[1])[0] in (0x0a, 0x0b, MHOOK) \
            and 'pmv_chain2_hook_off' not in pimf.INJECTED:
        # (two REFo to a hooked variable the same: 199978934; injection
        # 'pmv_chain2_hook_off')
        v = (REFx, m.M(w[1])[1])
        free_refo(m, w, FREE_STAMP)
        m.setA(n, v)
        return v
    v, refs = sderef(m, w)
    if unbound and v is not None and len(refs) == 1 and refs[0][0] == REF and v[0] == pimf.COD \
            and 'pmv_refo_code_off' not in pimf.INJECTED:
        # (a REFo to a code: the code as it is, its cell lost: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199831244, HELD 6
        # words 3278 3279 327a 327b 3273 3296.  Injection 'pmv_refo_code_off')
        # 3279's push is undone on R19 (3273) but the cell keeps the link;
        # write_marked_value's 3255 puts the code back (199925070; injection
        # 'wmv_refo_code_lost')
        if m.name != 'write_marked_value' or 'wmv_refo_code_lost' in pimf.INJECTED:
            m.setM(refs[0][1], m.R(0x19))
        m.setA(n, v)
        return v
    # (set_marked_value the same: 200241177, HELD 9 words 32b8 (32ba-32bc)
    # x2 32bd 32d0; injection 'smv_chain2_off')
    if (unbound or 'smv_chain2_off' not in pimf.INJECTED) and v is not None and len(refs) == 2 and refs[0][0] == REF and refs[1][0] == REF \
            and not v[0] & 1 and v[0] < 0x20 and 'mv_chain2_off' not in pimf.INJECTED:
        # (two REFo to an MRB-off value: the first cell freed, then as one
        # REFo: F4 thirty-third milestone, OBSERVED ipl:boot/0 199806377,
        # 199832995, a STRGo, HELD 8 words (3238-323a) x2 323b 3230.
        # Injection 'mv_chain2_off')
        free_refo(m, refs[0], FREE_STAMP)
        refs = refs[1:]
    if v is None or len(refs) > 1:
        raise Unreached('%s of %s' % (m.name, fmt(w)))
    t = v[0] & ~1
    atomic = t in (INT, ATOM)
    pointer = more and (t in (LIST, STRG, VECT) or VECT1 <= t <= VECT6)
    # (a REFx to an MRB-on pointer, put / write_marked_value: the value, its
    # MRB on, nothing freed; F4 thirty-third milestone, OBSERVED ipl:boot/0
    # 199501791, HELD 327c 3281 327d 327e 3283.  Injection 'pmv_refx_ptr_off')
    # (set_marked_value of a REFx to a pointer, MRB on or off: the value,
    # its MRB on, nothing freed; MC-F4 2026-12-30, MODEL-STARTED: census
    # 200853491 a LISTo, HELD 32b8 32b9 32a1 3298 3299 32a8 (A[n] := LISTx),
    # and 201153280 a STRGx, ... 3299 32a3 (as it stands).  INFERENCE.
    # Injection 'smv_refx_ptr_off')
    smv_ptr = m.name == 'set_marked_value' and not unbound and 'smv_refx_ptr_off' not in pimf.INJECTED
    # (write_marked_value of a REFx to an MRB-off pointer the same: MC-F4
    # 2026-12-30, SYNTHETIC f4_arms wmv_refx_listo / wmv_refx_vect3o on the
    # held words with f4_count's odpf0_refx_wmv_listo / _vect3o rows; the
    # sweep's census 200500310 / 200664795.  INFERENCE.  Injection
    # 'wmv_refx_ptr_o_off')
    smv_ptr = smv_ptr or m.name == 'write_marked_value' and unbound and not v[0] & 1 \
        and 'wmv_refx_ptr_o_off' not in pimf.INJECTED
    if not atomic and not pointer or refs and refs[0][0] == REFx and not atomic \
            and not (unbound and v[0] & 1 and 'pmv_refx_ptr_off' not in pimf.INJECTED or smv_ptr):
        raise Unreached('%s of %s' % (m.name, fmt(w)))
    # (an atomic value with its MRB on the same: F4 thirty-third milestone,
    # OBSERVED ipl:boot/0 199282739, write_marked_value of a REFo to an INTx,
    # HELD 3238-323b 3224 3254 3255: the push undone, the cell as it was.
    # Injection 'mv_refo_intx_free')
    if refs and refs[0][0] == REF and not (
            (pointer or 'mv_refo_intx_free' not in pimf.INJECTED) and v[0] & 1):
        free_refo(m, refs[0], FREE_STAMP)
    v = (t, v[1]) if atomic else (v[0] | 1, v[1])
    if v != w:
        m.setA(n, v)
    return v


@routine('put_marked_value')
def put_marked_value_3278(m):
    """A[x] := A[y] marked (327c held directly, HELD 164; 3278 the REFo
    row, HELD 557; marked())"""
    v = marked(m, m.y, unbound=True)
    m.setA(m.x, v)


@routine('set_marked_value')
def set_marked_value_32b8(m):
    """argv[x] := A[y] marked, A[y] := the value (32b8; HELD 946, 1035,
    1135; marked())"""
    v = marked(m, m.y)
    argv_write(m, m.x, v)


@routine('write_marked_value')
def write_marked_value_323c(m):
    """the value at sp, R02 + 1: A[x] marked (HELD 1121: an MRB-on value
    held directly; 159: an INT held directly, 323c -> 3242; marked())"""
    w = m.A(m.x)
    if w[0] == INT and 'wmv_int_off' in pimf.INJECTED:
        raise Unreached('write_marked_value of %s' % fmt(w))
    sp_write(m, marked(m, m.x, unbound=True))


VECTOR_LIMIT_CELL = 0xa000002a      # (10 : 42), decimal 42, u3e_ipl.VECTOR_LIMIT (meaning INFERENCE, value OURS)
NV_SMALL_RUN = {1, 2, 3, 4, 5, 6}            # new_vector's small sizes run (F4 twenty-first: 2 at 5209, 3 at 7128; twenty-fifth: 6 at 1143344, HELD 37 words, injection 'nv_small6_off')
# (5: F4 thirtieth milestone, OBSERVED ipl:boot/0 30974553, HELD 36 words
# 1e7a .. 1f0b-1f0d 1e35 3338-3346 1e81 1f0e-1f12 1f12 1f13 1f14 1f17 1e82
# 1e83 1e89: five cells off (10 : 5), the fill loop run as 6's, R03 run out;
# injection 'nv_small5_off')
NV_CLASS_RUN = {8, 9, 16, 17, 32, 64, 128, 0x93, 0x9f}   # (twenty-sixth: 9 at 10758096, HELD 50 words, off R1b as 16, injection 'nv_class9_off')
# F4 thirty-second milestone (OBSERVED ipl:boot/0 129454089, new_vector 7,
# HELD 60 words 1e7a 0d87 .. 1f0b-1f0d 1e37 333e 333f 3343-3346 1e81
# 1f0e-1f12 1f12 x3 1f13 1f14 1f17 1e82-1e84 3331-3333 3343-3347 3366
# 3367 x6 3368-336a 1e85-1e88): as 8, the body off its sized list (10 : 7)
# (1f0d's multiway row 1e37), filled, then the header off (10 : 3) (here
# empty: the sized refill).  INFERENCE (one case).  Injection 'nv_class7_off'
NV_CLASS_RUN.add(7)
# F4 thirty-third milestone (OBSERVED ipl:boot/0 199877624, new_vector 10,
# HELD 51 words .. 1f07-1f0a 1e3c 334d-334f ..): off R1b as 9.  Injection
# 'nv_class10_off'
NV_CLASS_RUN.add(10)
# (twenty-fifth: 93 at 1115801, 9f at 1405728, off (10 : d))        # new_vector off a size class with a header (F4 twenty-second: 8 at 69631; twenty-third: 16 at 555665, off R1b; 64 at 629570, off (10 : b))
VECT0 = 0x10


# new_vector's heap-top sizes run that are not multiples of 400 (F4
# twenty-third milestone, ipl:boot/0 555047: ceb)
NV_TOP_RUN = {0xceb,
              0x58f,    # F4 twenty-fifth: ipl:boot/0 1028753, HELD 1481 words
              0x464,    # F4 twenty-fifth: ipl:boot/0 1330314, HELD 1182 words
              0x10f}    # F4 twenty-fifth: ipl:boot/0 1480620, HELD 315 words (1eeb -> 1eec-1ef3:
                        # a size past the classes' 256 off the heap top too, as 400's)
NV_TOP_INJ = {0x58f: 'nv_top_58f_off', 0x464: 'nv_top_464_off', 0x10f: 'nv_top_10f_off'}


@routine('new_vector')
def new_vector_1e7a(m):
    """new_vector(Size, ^V): a header of three cells off f3p, {VDESC,
    body}, {INT, n}, {INT, n}; the body n cells {INT, 0} at R1f, R1f + n,
    the cell past the body {ATOMo, n} (nv_top, its reader undecided);
    A[y] := {VECT, header} (1e7a-1f1x; u3e ninth step; HELD 165, 336).
    Run only for n a multiple of 400 below (10 : 42)."""
    w = m.A(m.x)
    if w[0] & ~1 in (6, 8) and 'nv_operand_off' not in pimf.INJECTED:
        # F4 twentieth milestone: 1e7a 'call 0d87', the operand subroutine
        # (vector.body_operand): an unbound Size through one REFo suspends
        # (owner decision 25, bodies.bb_suspend; OBSERVED ipl:boot/0 5128);
        # a bound one is NOT run past it (raised below unless an INT).
        # Injection 'nv_operand_off' (the old raise)
        from vector import body_operand
        w = body_operand(m, m.x, 1)
    if w[0] != INT:
        raise Unreached('new_vector of %s' % fmt(w))
    n = w[1]
    if n == 0 and 'nv_small0_off' not in pimf.INJECTED:
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 61320735, HELD 23
        # words 1e7a 0d87 0d8e 0d91 1e7b-1e80 1ee8-1eea 1f0b-1f0d 1e30 1e81
        # 1f0e 1f0f 1e82 1e83 1e89): 1f0d's multiway goes to 1e30 (no cell
        # taken; 1e31 is size 1's R19 pop, 1e32 size 2's), 1f0e R03 := n
        # and 1f0f returns before the fill loop's decrement, so R03 := 0
        # (not n - 1 as for 1-3); A[y] := {VECT0o, 0}, an empty vector.
        # INFERENCE (one case).  Injection 'nv_small0_off' (the old raise)
        m.setR(3, (INT, 0))
        m.setA(m.y, (VECT0, 0))
        return
    if n in NV_SMALL_RUN and 'nv_small_off' not in pimf.INJECTED \
            and not (n == 6 and 'nv_small6_off' in pimf.INJECTED) \
            and not (n == 4 and 'nv_small4_off' in pimf.INJECTED) \
            and not (n == 5 and 'nv_small5_off' in pimf.INJECTED) \
            and not (n == 1 and 'nv_small1_off' in pimf.INJECTED):
        # (1: F4 twenty-eighth milestone, OBSERVED ipl:boot/0 15170797, HELD
        # 28 words 1e7a .. 1eea 1f0b-1f0d 1e31 3326-3328 1e81 1f0e-1f10 1f15
        # 1e82 1e83 1e89: one cell off R19, {VECT1o, cell}, R03 := 0, the
        # fill loop skipped as for 2 and 3.  Injection 'nv_small1_off')
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 5209, new_vector
        # 2 after the woken b_add, HELD 32 words 1e7b-1eea -> 1f0b-1f0d ->
        # 1e32 -> 332d-332f, 1f0e-1f16, 1e82-1e89): no header; the body of
        # n cells off the size class of new_string's table (2: R1a, as
        # vector._new_string_cell), each {INTo, 0}; A[y] := {VECTno, body}
        # (the arity in the tag, 1e83 / 1e89); R03 := n - 1 (1f0e / the
        # fill loop's lc).  Only n = 2 run; 1 and 3 .. 7 NOT run.
        # Injection 'nv_small_off' (the old raise)
        from vector import _new_string_cell
        body = _new_string_cell(m, n)
        for i in range(n):
            m.setM(body + i, (INT, 0))
        # (6: F4 twenty-fifth milestone, HELD 1f0e-1f11 1f12 x3 1f13 1f14
        # 1f17: the fill loop 1f12 ('-- lc') runs and leaves lc = R03 run
        # out, ffffffff; 2 and 3 skip it at 1f10 with R03 := n - 1 from
        # 1f0e.  Which sizes take the loop is read from these three only:
        # 4, 5, 7 NOT run.  Injection 'nv_small6_r03' (n - 1 for 6 too))
        lc = n - 1 if n in (1, 2, 3) or 'nv_small6_r03' in pimf.INJECTED else M32
        m.setR(3, (INT, lc))
        m.setA(m.y, (VECT0 + 2 * n, body))
        return
    by_rule = 17 <= n <= 256 and n not in NV_CLASS_RUN and 'nv_class_rule_off' not in pimf.INJECTED
    if (n in NV_CLASS_RUN or by_rule) and 'nv_class8_off' not in pimf.INJECTED \
            and not (n == 9 and 'nv_class9_off' in pimf.INJECTED) \
            and not (n == 10 and 'nv_class10_off' in pimf.INJECTED) \
            and not (n == 7 and 'nv_class7_off' in pimf.INJECTED):
        # F4 twenty-second milestone (OBSERVED ipl:boot/0 69631, new_vector
        # 8, HELD 53 words 1e7a-1e80 1ee8-1eeb 1f07-1f0a 1e3d 3340-3346 1e81
        # 1f0e-1f17 1e82-1e88): the body of n cells off the size class
        # (10 : 8) (1f07-1f0a, as new_string's), each {INTo, 0}; then the
        # header off (10 : 3) (3331), {VDESC, body}, {INT, n}, {INT, n};
        # A[y] := {VECT, header}; R03 := 5 (the sized pop).  No cell past
        # the body (the 400-multiple arm's nv_top).  Only n = 8 run; 4 .. 7
        # and 9 .. 16 NOT run.  Injection 'nv_class8_off' (the old raise)
        if n in (8, 7):
            body = m.popn(n)
        elif n in (32, 17):
            # F4 twenty-fourth milestone (OBSERVED ipl:boot/0 697697, HELD
            # 77 words 1e7a 0d87 .. 1f07-1f0a 1e3b 3356-3363 1e81 1f0e-1f17
            # 1e82-1e84 3331-3346 1e86-1e88): 17-32 cells off (10 : a), as
            # new_string's (vector._pop_big).  Injection 'nv_class_a_off'
            # (17 at 1416399, HELD 62 words: the class's lower edge;
            # injection 'nv_class_a17_off')
            if 'nv_class_a_off' in pimf.INJECTED and n == 32 \
                    or 'nv_class_a17_off' in pimf.INJECTED and n == 17:
                raise Unreached('new_vector size %x: (10 : a) (injection)' % n)
            from vector import _pop_big
            body = _pop_big(m, 0xa)
        elif n in (64, 128):
            # F4 twenty-third milestone (OBSERVED ipl:boot/0 629570): 33-64
            # cells off (10 : b) (vector._pop_big).  Injection 'nv_class_b_off'
            if 'nv_class_b_off' in pimf.INJECTED:
                raise Unreached('new_vector size 40: (10 : b) (injection)')
            from vector import _pop_big
            body = _pop_big(m, 0xb if n == 64 else 0xc)    # (128 at 657841: (10 : c))
        elif by_rule:
            # F4 twenty-fifth milestone: a size in 17 .. 256 not run by
            # itself takes the class rule the run sizes follow (17 / 32 ->
            # (10 : a), 64 -> b, 128 -> c, 93 / 9f -> d: VPIM's power-of-two
            # classes, 32 << (k - a)).  INFERENCE for each size first met
            # by the rule (listed in f4.md); injection 'nv_class_rule_off'
            # (only the listed sizes)
            from vector import _pop_big
            k = 0xa
            while n > 32 << (k - 0xa):
                k += 1
            body = _pop_big(m, k)
        elif n in (0x93, 0x9f):
            # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 1115801, HELD
            # 192 words 1e7a 0d87 .. 1f07-1f0a 1e38 335d-3363 1e81 1f0e-1f17
            # 1e82-1e84 3331-3346 1e85-1e88): 129-256 cells off (10 : d),
            # as new_string's (vector._pop_big).  Injection 'nv_class_d_off'
            # (9f at 1405728, HELD 204 words; injection 'nv_class_d_9f_off').
            # Since the thirtieth milestone the strings of 256 or more no
            # longer feed (10 : d), so 1115801 meets it empty and takes the
            # one-block refill (vector.BIG_REFILL1_RUN, 'big_refill_d_off')
            if 'nv_class_d_off' in pimf.INJECTED and n == 0x93 \
                    or 'nv_class_d_9f_off' in pimf.INJECTED and n == 0x9f:
                raise Unreached('new_vector size %x: (10 : d) (injection)' % n)
            from vector import _pop_big
            body = _pop_big(m, 0xd)
        elif 'nv_r1b_off' in pimf.INJECTED:
            raise Unreached('new_vector size %x: R1b (injection)' % n)
        else:
            # F4 twenty-third milestone (OBSERVED ipl:boot/0 555665, n 16,
            # HELD 57 words): the body off new_string's class table, 9-16
            # cells off R1b (vector._new_string_cell).  Injection
            # 'nv_r1b_off'
            from vector import _new_string_cell
            body = _new_string_cell(m, n)
        for i in range(n):
            m.setM(body + i, (INT, 0))
        h = m.popn(3)
        m.setM(h, (VDESC, body))
        m.setM(h + 1, (INT, n))
        m.setM(h + 2, (INT, n))
        m.setA(m.y, (VECT, h))
        return
    lim = m.M(VECTOR_LIMIT_CELL)
    top = n in NV_TOP_RUN and 'nv_top_ceb_off' not in pimf.INJECTED \
        and NV_TOP_INJ.get(n) not in pimf.INJECTED
    if n not in NV_TOP_RUN and n > 256 and 'nv_top_rule_off' not in pimf.INJECTED:
        # F4 twenty-fifth milestone: a size past 256 not run by itself takes
        # the heap-top arm the run sizes (10f, 464, 58f, ceb, and the
        # 400-multiples) follow; INFERENCE for each size first met by the
        # rule (listed in f4.md).  Injection 'nv_top_rule_off'
        top = True
    if not (0x400 <= n or top) or not n < lim[1] or n % 0x400 and not top:
        raise Unreached('new_vector size %x: the arm not run' % n)
    # (the body first, then the header's pop, whose refill takes R1f past the
    # body: F4 thirty-third milestone, OBSERVED ipl:boot/0 199323745, HELD
    # 1eed .. 1f12 .. 3331 .. 3366.  Injection 'nv_top_header_first')
    h = m.popn(3) if 'nv_top_header_first' in pimf.INJECTED else None
    hp = m.R(0x1f)
    body = hp[1]
    if h is None:
        if n % 0x400 == 0 or 'nv_top_past_cell' in pimf.INJECTED:
            m.setM(body + n, (ATOM, n))     # (1ef1; below)
        m.setR(0x1f, (hp[0], body + n))
        h = m.popn(3)
        hp = None
    m.setM(h, (VDESC, body))
    m.setM(h + 1, (INT, n))
    m.setM(h + 2, (INT, n))
    for i in range(n):
        m.setM(body + i, (INT, 0))
    if hp is not None and (n % 0x400 == 0 or 'nv_top_past_cell' in pimf.INJECTED):
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 555047, n ceb,
        # HELD 3379 words): no cell past the body is written when n is not
        # a multiple of 400 (INFERENCE: the cell past is one of the held
        # words' touches at body + 400h k, as new_string's, which the fill
        # overwrites below it).  Injection 'nv_top_past_cell' (written)
        m.setM(body + n, (ATOM, n))
    if hp is not None:
        m.setR(0x1f, (hp[0], body + n))
    m.setA(m.y, (VECT, h))


def code_module(m, a):
    """the module of the code at a: back to the predicate head {PREDH,
    arity << 24 | offset}, the module's {CDESC, ..} that offset before
    (3e59's walk back; as pimm.Machine.code_module)"""
    h = a
    while m.s.mem.get(h, (0, 0))[0] != PREDH:
        h -= 1
        if h < a - 0x100000:
            raise Unreached('code_module: no predicate head')
    mod = h - (m.M(h)[1] & 0xffffff)
    if m.M(mod)[0] != CDESC:
        raise Unreached('code_module: no module descriptor')
    return mod


@routine('merge')
def merge_3e54(m):
    """merge(Out, ^In): a 5-cell record off f5p {Out, {GOAL, 1}, R13,
    {MOD, m}, {INT, pc - m}} and the input cell off R19 (3325, R03 := d)
    {MGHOK, record}; A[y] := {REFo, input}; R16 + 1 (3e54-3e64; u3e tenth
    step: layout as Multi-PSI TR-466 Fig. 2, role INFERENCE; HELD 167)"""
    out = m.A(m.x)
    # (a REFx output: MC-F4 2027-01-01, MODEL-STARTED census 201180753 and
    # 44 more segments, HELD 114 words 3e54-3e64: the record's cell 0 :=
    # the REFx as it stands, the rest as for a REFo.  INFERENCE.  Injection
    # 'merge_out_refx_off')
    if out[0] != REF and not (out[0] == REF | 1 and 'merge_out_refx_off' not in pimf.INJECTED):
        raise Unreached('merge: output %s' % fmt(out))
    mod = code_module(m, m.pc)
    rec = m.popn(5)
    refill = m.M(m.R(0x19)[1])[0] == pimf.ATOM
    c = m.pop1()
    if not refill or 'merge_refill_r03' in pimf.INJECTED:
        m.setR(3, (INT, 0xd))
    # (F4 fourteenth milestone, OBSERVED on the segment from goal start 74
    # at +1610: R19's last cell taken, the refill (3378) leaves its loop's
    # R03 = -1 after 3325's d; injection 'merge_refill_r03': d)
    m.setM(c, (MGHOK, rec))
    m.setM(rec, out)
    if 'merger_layout' in pimf.INJECTED:
        m.setM(rec + 1, m.R(0x13))
        m.setM(rec + 2, (GOAL, 1))
    else:
        m.setM(rec + 1, (GOAL, 1))
        m.setM(rec + 2, m.R(0x13))
    m.setM(rec + 3, (MOD, mod))
    m.setM(rec + 4, (INT, m.pc - mod))
    m.setA(m.y, (REF, c))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    if 'merge_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 3e5b 'W10 <- MAR1 - YR' (mekbn rtl),
        # in the module walk: {COD, module - 3}; OBSERVED once (ipl:boot/0
        # 13386133: e00031f1, the module e00031f4).  INFERENCE,
        # word-scoped.  Injection 'merge_w10_off'
        m.w10 = (COD, (mod - 3) & 0xffffffff)


def suspend(m, arity, label):
    """the goal suspends on the noted variable (1c08-1c2c; u3_goals
    cmp_suspend; HELD 178): R10's record takes {GOAL, arity}, A0.. in
    cells 1.., {COD, label} in 12, nil in 15; the variable's cell :=
    {HOOKo, record}; SUSPF reset; R1b retagged HOOKo; then the next goal
    off R14 as proceed takes it"""
    if 'susp_w10_off' not in pimf.INJECTED:
        # F4 thirty-first milestone: 1c08 W10 := {COD, MDR1}, the label
        # (mekbn rtl; on 35000000-52734477 117447 suspend and 102276
        # otherwise steps changed the held W10, all to {COD, label} but the
        # multi-noting arm's, below).  INFERENCE, word-scoped.  Injection
        # 'susp_w10_off'
        m.w10 = (COD, label)
    if not m.s.flags.get('SUSPF') and not isinstance(m.R(0x18), tuple):
        # F4 fourth milestone: reached with nothing noted (switch_on_constant's
        # else label on a REF, 2700): not run
        raise Unreached('suspend with no variable noted (SUSPF clear, R18 %s), not run'
                        % fmt(m.R(0x18)))
    g = m.R(0x10)
    a = g[1]
    m.setM(a, (GOAL, arity))
    if arity > 11 and 'goal_ext_off' not in pimf.INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 64887, arity 13;
        # 1c35-1c3e -> 1c41 -> 3331-3333, the multiway f4_count
        # 'otw_ext_multiway'): A0-A9 in cells 1-10, the rest in a record
        # off its size list ((10 : arity - 10), pimf.popn), cell 11 :=
        # {VECT(arity - 10)o, it} (pimf.dispatch reads it back).  Only
        # arity 13 run.  Injection 'goal_ext_off'
        # F4 twenty-seventh milestone (OBSERVED ipl:boot/0 13475689, arity
        # 12: 1c40 -> 332c, the VECT2o pop; the copy's end by 1c3d's
        # lc_one, f4_count 'otw_ext_lc_j1'): j = 2 as 3.  Injection
        # 'goal_ext12_off'
        j = arity - 10
        long_ = j > 6 and 'susp_ext_long_off' not in pimf.INJECTED
        # (17 and more: a long vector: its header off (10 : 3) (1c47 -> 3331),
        # then the body off its size class (1c54's rows), {VDESC, body}, n,
        # n; F4 thirty-third milestone, OBSERVED ipl:boot/0 200188963 (18),
        # 200236018 (17).  Injection 'susp_ext_long_off')
        # (14, 15: F4 thirty-third milestone, OBSERVED 199333907, 1c43 ->
        # 3337; injection 'goal_ext5_off'; 16: 199456004, 333a-3346;
        # injection 'goal_ext6_off')
        if not long_ and j not in (2, 3, 4, 5, 6) or j > 8 or j == 6 and 'goal_ext6_off' in pimf.INJECTED or j == 2 and 'goal_ext12_off' in pimf.INJECTED \
                or j > 3 and 'goal_ext5_off' in pimf.INJECTED:
            raise Unreached('suspend: arity %d, the extension not run' % arity)
        for i in range(10):
            m.setM(a + 1 + i, m.A(i))
        h = m.popn(3) if long_ else None
        b = m.pop2() if j == 2 else m.popn(j)      # (j 2: R1a, 332c-332f)
        for i in range(j):
            m.setM(b + i, m.A(10 + i))
        if long_:
            for i, w in enumerate(((VDESC, b), (INT, j), (INT, j))):
                m.setM(h + i, w)
        m.setM(a + 11, (VECT, h) if long_ else (pimf.VECT0 + 2 * j, b))
    else:
        for i in range(arity):
            m.setM(a + 1 + i, m.A(i))
    m.setM(a + 12, (COD, label))
    if 'suspend_13_14_off' not in pimf.INJECTED:
        # 1c0d / 1c0e: cell 13 := R12 (the goal's priority), cell 14 := R13
        # (HELD, F4 second milestone, boot0 instruction 102: a record fresh
        # off R1b's refill holds {INT, 0} there; u3e's records already held
        # them)
        m.setM(a + 13, m.R(0x12))
        m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, NIL)
    var = m.R(0x18)
    if m.R(0x17) != (INT, (m.M(0xb4)[1] - 1) & 0xffffffff):
        if 'suspend_stack_off' in pimf.INJECTED:
            # (the fifth milestone's reading: 1d20 not run)
            raise Unreached('suspend with %s on the suspension stack (more than one noting), not run'
                            % fmt(m.R(0x17)))
        if 'susp_multi_w10_off' not in pimf.INJECTED:
            # F4 thirty-third milestone: 1d26 W10 := [b4], 1d27 'W10 <-
            # as1_2 + MDR1' per entry (mekbn rtl): past the last entry,
            # {INT, R17 + 1}; OBSERVED on 49 multi-noting suspends (a0000401
            # and a0000402).  INFERENCE, word-scoped.  Injection
            # 'susp_multi_w10_off' ({COD, label} left)
            m.w10 = (INT, (m.R(0x17)[1] + 1) & 0xffffffff)
        suspend_multi(m, a, var)
        return suspend_end(m)
    old = m.M(var[1]) if var[0] & ~1 == REF else None
    if old is not None and old[0] == MHOOK and 'mhook_single_off' not in pimf.INJECTED:
        # F4 sixth milestone (SYNTHETIC probes on the held words, boot0 71,
        # f4_arms one_mhook_*: 1c60-1c66 -> .. 1c88 / 1c89): one noting on a
        # variable that heads an MHOOK chain: the record goes in after the
        # head block, the block's cell 1 := {HOOK, record} (its MRB the
        # noting REF's), the record's cell 15 := the cell 1 as it was; the
        # variable keeps its {MHOOK, block}
        # variable keeps its {MHOOK, block}.  An older block (cell 1 an
        # MHOOK b'): b' cell 0 := the same {HOOK, record} (1c8a -> 1c8d,
        # f4_arms one_mh_older_mh*; injection 'mhook_single_back_off')
        b = old[1]
        c1_ = m.M(b + 1)
        m.setM(a + 15, c1_)
        m.setM(b + 1, (HOOK | (var[0] & 1), a))
        if c1_[0] == MHOOK and 'mhook_single_back_off' not in pimf.INJECTED:
            m.setM(c1_[1], (HOOK | (var[0] & 1), a))
        return suspend_end(m)
    if var[0] == REF | 1 and old is not None and old[0] & ~1 == HOOK \
            and 'suspend_hooked_off' not in pimf.INJECTED:
        # F4 fifth milestone (SYNTHETIC probe on the held words, boot0 71,
        # f4_arms suspend_hooked_*: 1c60-1c66 -> 1c73 -> 1c82-1c83 -> 1c86
        # -> 1c81): noted through a REFx on a variable other goals already
        # wait on: the record's cell 15 := the variable's word as it was,
        # the variable := {HOOKx, the record} (the multi-goal chain).  A
        # REFo to a hooked variable takes 1c84 -> 1d09 (another form):
        # NOT run
        m.setM(a + 15, old)
        m.setM(var[1], (HOOK | 1, a))
    else:
        if var[0] & ~1 != REF or old[0] != 8:
            raise Unreached('suspend: the noted variable %s' % fmt(var))
        if var[0] != REF and 'suspend_refx_off' in pimf.INJECTED:
            raise Unreached('suspend on a REFx variable')
        # F4 fourth milestone (OBSERVED MODEL-STARTED: 65967, 200657491, 6
        # segments; 1c2c-1c2f write {HOOKo, record} then {HOOKx, record}): noted
        # through a REFx, the shared variable's hook takes the MRB on
        m.setM(var[1], (HOOK | (var[0] & 1 if 'suspend_refx_hooko' not in pimf.INJECTED else 0), a))
    return suspend_end(m)


def suspend_multi(m, a, var):
    """F4 sixth milestone: the suspend with more than one variable noted
    (1c65 -> 1d20-1d39, 1d3a-1d64; SYNTHETIC probes on the held words at
    boot0 71, f4_arms st_*: 1, 2, 3 stacked; each variable unbound,
    {HOOKo/x, g}, {MHOOK, b}; the 4-cell block a sized pop of (10 : 4),
    3334-3346).  The variables in order: R18, then the suspension stack
    from its base [b4] up to R17 (R17 left as it is).  For each, a block
      {DREF, the variable}, the older chain, {HOOKo, the record}, the ring
    where the older chain is: unbound: nil (1d50 -> 1d5f; 'R06' there is
    not the register: laid 5, still nil); a hook {HOOKo/x, g}: {HOOKx, g}
    (1d53 / 1d62, either tag); an MHOOK {MHOOK, b'}: {MHOOK, b'}, and b'
    cell 0 := {MHOOK, the new block} (1d56 / 1d63-1d64: cell 0 of a block
    not at a chain's head points back at the newer block); the variable
    := {MHOOK, block}.  The blocks are a ring through cell 3 in that
    order, the last's back to the first (1d2f, 1d39).  Other tags (the
    EUNDF / EHOOK / RHOOK rows of 1d50-1d5e) raise.  The record's cell
    15 stays nil.  A stack entry naming R18's cell gets no block, its
    slot := nil (1d32-1d34).  Injections 'suspend_stack_off' (the old
    raise), 'mhook_ring_reverse', 'mhook_older_nil', 'mhook_r18_dup_keep'"""
    vs = [var]
    lo = m.M(0xb4)[1] & M32
    hi = m.R(0x17)[1] & M32
    if not lo <= hi < lo + 0x1000:
        raise Unreached('suspend: the suspension stack %x .. %x, not run' % (lo, hi))
    for i in range(lo, hi + 1):
        e = m.M(i)
        if e[0] & ~1 == REF and e[1] == var[1] and 'mhook_r18_dup_keep' not in pimf.INJECTED:
            # a stack entry naming R18's own cell (either MRB): no block,
            # the slot := nil (1d32-1d34; f4_arms st_dup_*: entries equal to
            # each other each get a block)
            m.setM(i, NIL)
            continue
        vs.append(e)
    blocks = []
    for v in vs:
        if v[0] & ~1 != REF:
            raise Unreached('suspend: a noted %s, not run' % fmt(v))
        old = m.M(v[1])
        b = m.popn(4)
        if old[0] == UNDF:
            older = NIL
        elif old[0] & ~1 == HOOK:
            older = (HOOK | 1, old[1])
        elif old[0] == MHOOK:
            older = old
            m.setM(old[1], (MHOOK, b))
        else:
            raise Unreached('suspend: a noted variable holding %s (1d40 row), not run' % fmt(old))
        if 'mhook_older_nil' in pimf.INJECTED:
            older = NIL
        m.setM(b, (DREF, v[1]))
        m.setM(b + 1, older)
        m.setM(b + 2, (HOOK, a))
        m.setM(v[1], (MHOOK, b))
        blocks.append(b)
    order = blocks[::-1] if 'mhook_ring_reverse' in pimf.INJECTED else blocks
    for i, b in enumerate(order):
        m.setM(b + 3, (MHOOK, order[(i + 1) % len(order)]))


def suspend_end(m):
    """SUSPF reset, the record pushed back as R1b's head, the next goal
    off R14 (1c1d's pop, proceed's 2209 -> 339f / 33a0)"""
    m.s.flags['SUSPF'] = False
    head = m.R(0x1b)[1]
    if m.M(head)[0] == pimf.ATOM and 'suspend_refill_off' not in pimf.INJECTED:
        # F4 sixteenth milestone (OBSERVED, ipl:boot/0 2861, HELD 1c1d 3349
        # 334e-3350 336b-3375 .. 2209 339f-33a0): R1b's head the last record
        # (its link nil): 1c1d's pop refills (3350 -> 336b-3375,
        # pimf.refill_records), and the push back links the record to the
        # new first: [head] := {VECT0x, it}.  Injection 'suspend_refill_off'
        pimf.refill_records(m)
        m.setM(head, (pimf.VECT0x, m.R(0x1b)[1]))
    elif 'suspend_link_off' not in pimf.INJECTED:
        # 1c1d's pop (3349) and proceed's 2209 -> 339f / 33a0 push the same
        # record back: [head] := {VECT0x, its link} (HELD, F4 second
        # milestone, boot0 instruction 102: a later refill record's link
        # is a REFo; u3e's first record's already was VECT0x)
        m.setM(head, (pimf.VECT0x, m.M(head)[1]))
    top = m.R(0x14)
    if m.s.flags.get('slit_check') and m.s.w1f[1] == shoen.PSTR_PACKET \
            and 'suspend_arm_off' not in pimf.INJECTED:
        # F4 owner decision 18 run (OBSERVED, boot/0 2007, an otherwise
        # that suspends with the packet event left pending by the arm's
        # budget exit): 2209 -> 339f / 33a0 push the record, 220a-220d R10
        # := R14, and the slit event goes to 21d5: R10 := the record
        # popped back off R1b (3349, 334e), then the packet arm from 21d7
        # (shoen._arm_body; no crr / R16 step, as 216c-2172 are not on
        # this path).  Injection 'suspend_arm_off' (the plain dispatch)
        if top == NIL and 'suspend_empty_arm_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 170548717, a
            # suspend with the packet event pending and R14 empty): 220b ->
            # 21b2-21ca unlink the empty entry first (pimf.empty_arm's
            # words), then 220c / 220d 21d5 the packet arm with the lower
            # entry's top.  INFERENCE (one case).  Injection
            # 'suspend_empty_arm_off' (the old raise)
            top = pimf.empty_unlink(m)
            m.setR(0x14, top)
        # 21d6 -> 3349: the record popped off R1b for the arm, so a packet
        # handler's scratch cells (_return_wtc) are the next free record's;
        # the arm's exit puts it back (F4 thirty-third milestone, 170548717)
        m.setR(0x1b, m.M(head))
        shoen.arm_check(m)
        return shoen._arm_body(m, (HOOK, head), top, m.R(0x13))
    m.setR(0x1b, (HOOK, head))
    if top[0] == ATOM:
        return pimf.empty_arm(m)        # F3 (C) continued: the lower entry (HELD 1150.4)
    m.setR(0x10, top)
    dispatch(m, top[1])


import shoen  # noqa: E402


@routine('suspend')
def suspend_1c08(m):
    if m.s.flags.get('slit_check') and (m.s.w1f[1] != shoen.PSTR_PACKET
                                        or 'susp_slit_arm_off' in pimf.INJECTED):
        # F4 thirty-first milestone (OBSERVED ipl:boot/0 54112429, HELD 538
        # words 1c08 .. 1c80 2209 339f 33a0 220a-220d 21d5 21d6 3349 ..
        # 21d7-21f7 4820-4848 (two packets) .. 21f8-2215 2250 ..): with
        # the slit event pending and only the packet bit in pstr, suspend
        # takes the same arm as otherwise's suspension (suspend_end, owner
        # decision 18's run, boot/0 2007).  Other pstr bits NOT run.
        # Injection 'susp_slit_arm_off' (the old stop)
        raise Unreached('suspend: a slit event pending, its event arm not run')
    suspend(m, m.x, m.label())


@routine('otherwise')
def otherwise_1c00(m):
    """SUSPF clear: on (1c00-1c01, HELD 391); set: the goal suspends, as
    suspend with the instruction's own operands (1c02 -> 1c08, HELD 931)"""
    if not m.s.flags.get('SUSPF'):
        if 'xr_otherwise_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (read at ipl:boot/0 199956869,
            # wait_value 3547, seven instructions on): the held XR after
            # 1c00 1c01 is as before.  INFERENCE, compared with the held XR
            # at every boundary.  Injection 'xr_otherwise_off'
            pimf.xr_carry(m)
        return
    suspend(m, m.x, m.label())
