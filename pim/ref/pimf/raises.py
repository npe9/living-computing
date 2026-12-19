"""pimf raises: raise and the %exception packet (F4 thirty-third milestone).

The contract: PIMOS manual e-shoen.tex 738-777 and pimm.py i_raise (an
exception 16 'raised' with Tag, Info {Pe, Info, Data}, reported to the
shoen whose mask accepts it; the goal apply(NewCode, NewArgv) takes the
place of the raise).  VPIM f_Raise_Sub, f_Send_IntClMsg_Exception_Sub and
f_ShoenReceiveException_Sub (HELD-SOURCE for the algorithm).  The cells are
the held words' (OBSERVED ipl:boot/0 191749820 on; ref/pu/readme/
f4_ahead.md sections 1 and 2, the scouting probe of the fourteenth
milestone, gives the same path)."""
import pimf
from pimf import routine, Unreached, fmt, M32, INT, ATOM, REF, UNDF, HOOK, VECT0
import shoen

EHOOK, EUNDF, EXREF, EXVAL = 0x2c, 0x2a, 0x32, 0x34     # exported hook / variable; the packet's reference / value words
WETB_C = 0xb0               # [b0] wetb (PIMM.PARAM), the export entries of terms
WET_FREE = 0xa000001d       # (10 : 1d): their free list, linked by INT words
EX_REF_FLAG = 0x200000      # 4617's flag in an EXREFo's id
NW_EXCEPTION = 0x0a         # the packet type (1a62 W1b)
RAISED = 16                 # VPIM _RAISED_EXCP (1a65)
EXCEPTION_REPORT = 2        # VPIM _EXCEPTION_REP, the report's first element
EXCEPTION_CELLS = 33       # 16, three terms of 5 (decode), 0, 180
RAISE_R03 = 0x7fdf          # 4745's ALU word left in R03 (OBSERVED, as the probe's)


def export_word(m, w):
    """1f38-1f40: an entry off (10 : 1d) takes the word; -> its index"""
    head = m.M(WET_FREE)
    if head[0] != INT:
        raise Unreached('raise: the term export free list %s, not run' % fmt(head))
    link = m.M(head[1])
    m.setM(head[1], w)
    m.setM(WET_FREE, link)
    return (head[1] - m.M(WETB_C)[1]) & M32


def encode(m, w):
    """4473-4477, 44c0 | tag: a packet's term: its tag word and the four id
    bytes, all stamped with the tag"""
    if w[0] == REF:
        v = m.M(w[1])
        if v[0] == HOOK:            # 4502 -> 4616
            m.setM(w[1], (EHOOK, v[1]))
        elif v[0] == UNDF:          # 4508 -> 4616
            m.setM(w[1], (EUNDF, 0))
        else:
            raise Unreached('raise: a term %s -> %s, not run' % (fmt(w), fmt(v)))
        t, ident = EXREF, EX_REF_FLAG | export_word(m, w)
    elif w[0] in (VECT0 + 4, VECT0 + 6):    # VECT2o / 3o: 44d4 / 44d6 -> 4556
        t, ident = EXVAL, export_word(m, w)
    else:
        raise Unreached('raise: a term %s, not run' % fmt(w))
    ident |= m.M(shoen.PENO)[1] << 24
    return [(t, t)] + [(t, ident >> k & 255) for k in (24, 16, 8, 0)]


@routine('raise')
def raise_1adc(m):
    """raise(Tag, Info, Data): 1adc-1ae3.  Only Tag is dereferenced for its
    type (VPIM); Info and Data held directly run"""
    tag, info, data = m.A(m.x), m.A(m.y), m.A(m.z)
    if tag[0] != INT or 'raise_off' in pimf.INJECTED:
        shoen.classify(m, [(m.x, shoen.is_int, 0)])
    # (Data a REFo to an unbound or hooked variable: as held; F4
    # thirty-third milestone, OBSERVED ipl:boot/0 199298296, HELD .. 0d80-0d83
    # 0df0 0df6 0e12 1ae1.  Injection 'raise_data_ref_off')
    open_ref = data[0] == REF and m.M(data[1])[0] in (UNDF, HOOK, HOOK | 1, 0x0c) \
        and 'raise_data_ref_off' not in pimf.INJECTED
    ref_v = False
    if data[0] == REF and not open_ref and 'raise_data_value_off' not in pimf.INJECTED:
        # (a value through one REFo: the value sent, the cell freed, 0dfb;
        # 200156957.  Injection 'raise_data_value_off' (the old raise))
        from vector import body_operand
        data, ref_v = body_operand(m, m.z, 3), True
    if info[0] & ~1 == REF or data[0] & ~1 == REF and not open_ref:
        unb = any(w[0] & ~1 == pimf.REF and m.M(w[1])[0] == pimf.UNDF for w in (info, data))
        raise Unreached('raise: %s (not modelled): Info %s, Data %s (the dereference)'
                        % ('suspend' if unb else 'accepted', fmt(info), fmt(data)))
    fp = m.R(0x13)
    kid = m.M(m.M(fp[1])[1]) if m.M(fp[1])[0] == pimf.ATOMx else None
    if kid is None:
        raise Unreached('raise: accepted (not modelled): the foster parent %s (the root: 1a5a)' % fmt(m.M(fp[1])))
    pe = kid[1] >> 24
    if pe != m.M(shoen.PENO)[1]:
        raise Unreached('raise: %exception to another PE (469e), not run')
    # 1958-19f4: {Pe, Info, Data}, NewCode, NewArgv and the goal
    # apply(NewCode, NewArgv) hooked on NewCode
    v = m.popn(3)
    m.setM(v, m.M(shoen.PENO))
    m.setM(v + 1, info)
    m.setM(v + 2, data)
    code, argv = m.pop1(), m.pop1()
    g = shoen._r1b_pop(m)
    dcode = m.M(shoen.DCODE_APPLY_CELL)
    if dcode[0] != pimf.COD:
        raise Unreached('raise: [3f1] %s not a COD word (4ef5) not run' % fmt(dcode))
    for i, w in ((0, (pimf.GOAL, 2)), (1, (REF, code)), (2, (REF, argv)), (12, dcode),
                 (13, m.R(0x12)), (14, fp), (15, pimf.NIL)):
        m.setM(g + i, w)
    m.setM(code, (HOOK, g))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    # 1a5e-1a6c: %exception to the shoen's PE, here the own ring
    wp = m.M(shoen.RPKBWP)
    cells = [(INT, 0x100), shoen.packet_cell1(m, (kid[0], pe), kid), (INT, NW_EXCEPTION)]
    cells += [(kid[0], kid[1] >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, 0)] * 4 + [(INT, RAISED)]
    cells += [(INT, tag[1] >> k & 255) for k in (24, 16, 8, 0)]
    vect3 = (VECT0 + 6, v)
    for w in (vect3, (REF, code), (REF, argv)):
        cells += encode(m, w)
    cells += [(INT, 0), (INT, shoen.PACKET_END)]
    for i, w in enumerate(cells):
        m.setM(wp[1] + i, w)
    m.setM(shoen.RPKBWP, (wp[0], wp[1] + len(cells)))
    m.setM(shoen.SEND_TARGET, (kid[0], pe))
    # W10 as the instructions before left it (F4 thirty-third milestone,
    # OBSERVED ipl:boot/0 199425993; at the first raises it was Info's word
    # too).  Injection 'raise_w10_info'
    if 'raise_w10_info' in pimf.INJECTED:
        m.w10 = info
    m.setM(shoen.SEND_W10, m.w10)
    m.setM(shoen.SEND_PAIR, (INT, shoen.RPKBWP))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | shoen.PSTR_PACKET)
    m.s.flags['slit_check'] = True
    m.setR(3, (kid[0], RAISE_R03))
    if (open_ref or ref_v) and 'raise_r06_off' not in pimf.INJECTED:
        m.setR(6, (INT, 2))     # 0d80 / 0d83: R06 := R01 on the reference's walk (199298296)


def decode(m, a):
    """4040-4043, 4107-411a: a packet's EXVAL / EXREF term of this PE: the
    export entry's word, the entry back on its free list (1f2f-1f37)"""
    t = m.M(a)
    if t[0] not in (EXREF, EXVAL) or t[1] != t[0]:
        raise Unreached('%%exception: a term %s (4000 + it), not run' % fmt(t))
    m.setR(0x18, (INT, t[0]))       # 4107
    ident = shoen._pk_word(m, a + 1)
    if ident >> 24 != m.M(shoen.PENO)[1]:
        raise Unreached('%exception: a term of another PE (410e), not run')
    i = (ident << 14 & M32) >> 14           # 4113 / 4114
    cell = (m.M(WETB_C)[1] + i) & M32
    w = m.M(cell)
    m.setM(cell, m.M(WET_FREE))
    m.setM(WET_FREE, (INT, cell))
    return w


def _pk_exception(m, a):
    """%exception (480a -> 1a3f): the shoen's export entry (the key); the
    terms; S's mask [S + f] and the Tag (1a51; any common bit, as the held
    words have it); {INT 2, INT number, info, NewCode, NewArgv} on the
    Report stream (1577-1593), the waiter woken under S's foster parent"""
    if 'pk_exception_off' in pimf.INJECTED:
        raise Unreached('the packet arm: type a (480a), not run')
    sid = shoen._pk_word(m, a + 3)
    if sid >> 24 != m.M(shoen.PENO)[1] or shoen._pk_word(m, a + 7):
        raise Unreached('%exception: an id of another PE, or a weight: not run')
    sh = m.M((m.M(shoen.BETB_C)[1] + (sid & 0xffffff)) & M32)
    if sh[0] != shoen.SHREC:
        raise Unreached('%%exception: the export entry %s, not run' % fmt(sh))
    s = sh[1]
    num, tag = m.M(a + 11), shoen._pk_word(m, a + 12)
    if num != (INT, RAISED):
        raise Unreached('%%exception: number %s (1a50), not run' % fmt(num))
    mask, fp, rep = m.M(s + 15), m.M(s + 4), m.M(s + 7)
    if not mask[1] & tag:
        raise Unreached('%%exception: the mask %s without the tag %x (1a5e), not run' % (fmt(mask), tag))
    if fp[0] != pimf.FPREC or rep[0] != REF:
        raise Unreached('%%exception: S + 4 %s, the Report tail %s, not run' % (fmt(fp), fmt(rep)))
    tail = m.M(rep[1])
    if tail[0] != UNDF and (tail[0] != HOOK or m.M(tail[1] + 15) != pimf.NIL):
        raise Unreached('%%exception: the Report variable %s, not run' % fmt(tail))
    terms = [decode(m, a + 16 + 5 * i) for i in range(3)]
    shoen._ring_done(m, a + EXCEPTION_CELLS)
    r = m.popn(5)
    m.setM(r, (INT, EXCEPTION_REPORT))
    m.setM(r + 1, num)
    for i, w in enumerate(terms):
        m.setM(r + 2 + i, w)
    c, v1 = m.pop2(), m.pop1()
    m.setM(c, (VECT0 + 10, r))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    other, was = fp != m.R(0x13), (m.R(0x13), m.R(0x16))
    if other:                       # 158d: S's foster parent for the wake
        m.setR(0x13, fp)
        m.setR(0x16, m.M(fp[1] + 3))
        shoen.fp_load(m, fp[1])
    m.setM(rep[1], (pimf.LIST, c))
    if tail[0] == HOOK:
        shoen._push_prio(m, tail[1])
    if other:                       # 158f
        shoen.fp_save(m, fp[1])
        if 'pk_exception_fp_kept' not in pimf.INJECTED:
            # (the arm's exit loads the next goal's own foster parent, 2257
            # on, not S's: OBSERVED 199342922.  Injection
            # 'pk_exception_fp_kept')
            m.setR(0x13, was[0])
            m.setR(0x16, was[1])


shoen.PK_HANDLERS[NW_EXCEPTION] = _pk_exception
shoen.PK_LEN[NW_EXCEPTION] = EXCEPTION_CELLS
