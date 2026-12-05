"""pimf: built-ins and collects (b_*, integer, and, hash, new_atom,
integer_to_floating_point, display_console, collect_*, put_variable,
put_constant).  See pimf.py for the labels."""
from pimf import routine, Unreached, fmt, M32, INT, ATOM, LIST, REF, UNDF, STRG, CDESC, VECT0, COD
from guards import sderef, free_refo, fail_alt


def int_operand(m, n):
    """an INT operand held directly, or through one REFo (dereferenced
    into A[n], the REFo's cell freed onto R19 with the REFo's own tag;
    b_add 2928, 12 words, HELD 636)"""
    w = m.A(n)
    if w[0] == INT:
        return w
    v, refs = sderef(m, w)
    if v is None or v[0] != INT or len(refs) != 1 or refs[0][0] != REF:
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    free_refo(m, refs[0])
    return v


def arith(m, f):
    a = int_operand(m, m.x)
    b = int_operand(m, m.y)
    m.setA(m.z, (INT, f(a[1], b[1]) & M32))


@routine('b_add')
def b_add_2928(m):
    """A[z] := A[x] + A[y] (HELD 455, 636)"""
    arith(m, lambda a, b: a + b)


@routine('b_subtract')
def b_subtract_2938(m):
    """A[z] := A[x] - A[y] (HELD 170)"""
    arith(m, lambda a, b: a - b)


@routine('b_shift_left')
def b_shift_left_2980(m):
    """A[z] := A[x] << A[y] (HELD 79; 2981's carry test, the overflow arm
    NOT run)"""
    a, b = m.A(m.x), m.A(m.y)
    if a[0] != INT or b[0] != INT or b[1] > 31 or (a[1] << b[1]) > 0x7fffffff:
        raise Unreached('b_shift_left on %s, %s' % (fmt(a), fmt(b)))
    m.setA(m.z, (INT, a[1] << b[1]))


@routine('and')
def and_3b08(m):
    """A[z] := A[x] & A[y] (HELD 425)"""
    a, b = m.A(m.x), m.A(m.y)
    if a[0] != INT or b[0] != INT:
        raise Unreached('and on %s, %s' % (fmt(a), fmt(b)))
    m.setA(m.z, (INT, a[1] & b[1]))


@routine('integer')
def integer_3ac1(m):
    """A[x] an INT: on (HELD 424); the fail arm NOT run"""
    if m.A(m.x)[0] != INT:
        raise Unreached('integer: the fail arm')


@routine('integer_to_floating_point')
def integer_to_floating_point_35e8(m):
    """integer_to_floating_point x y z, the form f_r_r (setup.FORMS,
    INFERENCE): MDR1 := A[y], the function F in x.  A[y] not an INT: the
    guard fails, R04 := R11 (HELD 390, 571, 965: each a string held
    directly in A[y]); the conversion and a REF operand NOT run (the S
    stage's dereference of A[y] is not discriminated, setup.py)"""
    w = m.A(m.y)
    if w[0] & ~1 in (INT, REF, UNDF):
        raise Unreached('integer_to_floating_point on %s' % fmt(w))
    fail_alt(m)


@routine('hash')
def hash_26e1(m):
    """A[y] := the hash of A[x], A[z] := A[x]: a string's descriptor word
    count plus the mix of its first and last words (the firmware's 26e9-
    26f6 = pimm.Machine.i_hash, ref/pu/check_hash.py; HELD 417)"""
    w = m.A(m.x)
    if w[0] & ~1 != STRG:
        raise Unreached('hash of %s' % fmt(w))
    d = m.M(w[1])
    if d[0] != CDESC:
        raise Unreached('hash: no descriptor')
    h = d[1] & 0xffffff
    if h:
        a, b = m.M(w[1] + 1)[1], m.M(w[1] + h)[1]
        h += a + (a >> 16) + (a >> 24) + (b << 1) + (b >> 15) + (b >> 23)
    m.setA(m.y, (INT, h & M32))
    m.setA(m.z, w)


@routine('new_atom')
def new_atom_1e40(m):
    """A[x] := the next atom, (10 : 68); (10 : 68) + 1, (10 : 69) - 1, the
    supply's count (1e40-1e47; u3e ATOM_SUPPLY, meaning INFERENCE; HELD
    475); the empty supply (supply_atom_number) NOT run"""
    a, n = m.M(0xa0000068), m.M(0xa0000069)
    if n[1] <= 1:
        raise Unreached('new_atom: the supply runs out')
    m.setA(m.x, a)
    m.setM(0xa0000068, (a[0], a[1] + 1))
    m.setM(0xa0000069, (n[0], n[1] - 1))


@routine('display_console')
def display_console_0e97(m):
    """the console request (0e97-0f33: wcs0 the string's length, wcs1-2 0,
    mcr 100, read by the CSP's register_halt): kept as the console line
    (HELD 56; u3_goals.cmp_console)"""
    w = m.A(m.x)
    if w[0] & ~1 != STRG:
        raise Unreached('display_console of %s' % fmt(w))
    d = m.M(w[1])
    n = d[1] >> 24 & 0xff
    data = b''.join(m.M(w[1] + 1 + i)[1].to_bytes(4, 'big') for i in range(d[1] & 0xffffff))
    m.console.append(data[:n].decode('latin-1'))


@routine('collect_value')
def collect_value_3000(m):
    """A[x] atomic or with its MRB on: nothing to collect (3000 / 3014,
    1 word; HELD 57, 416); the collecting arm NOT run"""
    w = m.A(m.x)
    if not (w[0] & 1 or w[0] in (INT, ATOM)):
        raise Unreached('collect_value of %s' % fmt(w))


@routine('collect_vector')
def collect_vector_3016(m):
    """A[x] a vector with its MRB on: nothing (3016, the copying arm's
    trajectory before F1's close); a VECT4o held directly, the one
    reference: row 4 (3012 -> 306c, 3078-307c) pushes it on the size-4
    list: (10 : 4) := {VECT0x, v}, [v] := the old head (MAR1 the vector,
    setup.S_MAR1_ODSF1, INFERENCE; HELD 358).  Sizes 1 / 2 (3069 / 306a,
    R19 / R1a) and 3, 5, 6 (306b-306e) read, NOT run"""
    w = m.A(m.x)
    if w[0] & 1 and VECT0 <= w[0] <= VECT0 + 15:
        return
    if w[0] != VECT0 + 8:
        raise Unreached('collect_vector of %s' % fmt(w))
    head = 0xa0000004
    old = m.M(head)
    m.setM(head, (VECT0 | 1, w[1]))
    m.setM(w[1], old)


@routine('collect_list')
def collect_list_30a8(m):
    """A[x] a LISTo: its two-cell record back on R1a: cell 0 := R1a's
    word, R1a := {R1a's tag, it} (ODSF 2 = MDR2, INFERENCE; HELD 357)"""
    w = m.A(m.x)
    if w[0] != LIST:
        raise Unreached('collect_list of %s' % fmt(w))
    h = m.R(0x1a)
    m.setM(w[1], h)
    m.setR(0x1a, (h[0], w[1]))


@routine('put_variable')
def put_variable_31d4(m):
    """a fresh variable off R19 in A[x] and A[y] (HELD 166)"""
    c = m.pop1()
    m.setA(m.x, (REF, c))
    m.setA(m.y, (REF, c))


@routine('put_constant')
def put_constant_31ca(m):
    """two cells: A[x] := the next cell; R04 := pc + 3 (the END_WORD_R04
    form, next + 1; HELD 389)"""
    m.setA(m.x, m.M(m.pc + 1))
    m.setR(4, (COD, m.pc + 3))
    m.npc = m.pc + 2
