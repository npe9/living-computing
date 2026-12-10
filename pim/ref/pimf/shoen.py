"""pimf: family (H) of docs/pu_fast_plan.md F3, the shoen, processor and
timer built-ins (save, restore, current_processor, current_node,
calculate_priority_from_current; ref/pu/readme/family_h.md).  See pimf.py
for the labels.

Written from the built-ins' contracts, NOT from the held words (so the
compare with ref/pu is not circular), except where marked PLACEMENT (an
address only the held words give):
  HELD-SOURCE  VPIM src/interpreter/klb_argument.psl.c klb_save (1031-1073)
               and klb_restore (1076-...), structures/
               str_klbreg_save_area.psl.c (s_SaveKlbReg / s_RestoreKlbReg:
               the register's word written to / read from the KL1-B
               register save area at the offset, no dereference, no tag
               change; the area 256 words, _MAX_SAVE_AREA_OFFSET 255).
  PLACEMENT    the save area at (10 : 1100) (SAVE_AREA): the held 3212 /
               3216 immediate (rassy SC2F b) + (10 : 0).  No held source
               names the cell: PIMM.PARAM's area-5 map has A:001000
               "Original Network Path Table" (onptb) and next A:001800;
               the CSP's csp_system_address_table names no (10 : N) past
               (10 : c0).  VPIM's own place (bsc_mem_map.psl.c 131,
               local 51a0) is VPIM's.  INFERENCE; a model injection on
               this constant is NOT a discriminating test.
  HELD-SOURCE  current_processor(^Current, ^X, ^Y): PIMOS's use
               (pimos.vmac:381, shell/main/comexe.kl1:220, as in
               pimm.py's i_current_processor): Current this PE, X * Y the
               PEs.  The cells are the CSP's: (10 : 0) peno, plain a4
               pecx, a5 pecy (pimmcsp##csp_system_address_table mreg/2;
               csp_sys_init @139-150, @3ae-3bd).  VPIM's PIM/s form
               kblt_b_current_processor (klb_body_blt_cont.psl.c
               1441-1488) gives two (PENum, NumOfPE) and stamps INT on
               each (p_SetImmediateType(INT)).  The values are read as
               the cells hold them, tags stamped INT (VPIM).
  HELD-SOURCE  current_node(^Node, ^Total): VPIM kblt_b_current_node
               (klb_body_blt_cont.psl.c 1803-1820): Node := CL_Number -
               the foster parent's min node, Total := its node count, each
               stamped INT.  The foster parent is R13 (u3_goals: the boot's
               2102 / 20e7, F1); this PE's number is (10 : 0) peno.
  INFERENCE    the foster parent's cell 15 holds VPIM's _FP_MIN_NODE_NUMBER
               (24) and _FP_NODE_COUNT (25) packed, min << 16 | count
               (str_fp_record.psl.c 284-285 keep them in two words).  The
               cell is the one the held boot fills from [a0] (pmp_pes in
               the CSP's table; u3_goals.PARAM_A0, OURS {INT, 0}).  The
               packing is read off the held 1dbb / 1dbd (circular for the
               packing only; the subtract, its order and the count are
               VPIM's).
  HELD-DERIVED (calculate_priority_from_current) R03 after the multiply
               (arith.mul_lc), R03 := 1 on the illegal-input exit, and a
               REFo operand's cell freed onto R19 with the tag VECT1o
               (the 0d87 detour, as arith.int_operand_y): the held
               routines' scratch, compared because compare masks nothing.
  HELD-SOURCE  calculate_priority_from_current(X, ^P): VPIM
               kblt_b_calculate_priority_from_current (klb_body_blt_cont.
               psl.c 1253-1338): X an INT (dereferenced; unbound suspends;
               otherwise illegal input, argument 0), -4096 <= X <= 4096
               (else range overflow); X >= 0: P := cur + ((high - cur) >>
               12) * X; X < 0: P := cur + ((cur - low) >> 12) * X, with
               high / low the foster parent's (R13) cells 9 / 10 (as
               calculate_priority_from_minimum, structs.py) and cur the
               current priority, R12 (cpr: u3_goals, the boot's 2102;
               pimf.py's prio_entry).  The shift is logical on 32 bits.

Every arm here is SYNTHETIC (ref/pu/synth_shoen.py: a pimf pre-state with
the instruction and the cells replaced, labelled SYNTHETIC and
MODEL-STARTED).  The boot meets these kinds only past u3e
(tools/boot_census/full_kinds.tsv: save at instruction 195,130,542).
"""
import pimf
from pimf import routine, Unreached, M32, INT, REF, REFx, UNDF, fmt
from guards import sderef, free_refo
from arith import raise_exception, ILLEGAL, RANGE, bound_other, mul_lc, VECT1

SAVE_AREA = 0xa0001100          # (10 : 1100): PLACEMENT (above)
SAVE_SIZE = 256                 # VPIM _SIZE_OF_KLBREG_SAVE_AREA
PENO = 0xa0000000               # (10 : 0), peno
PECX, PECY = 0xa4, 0xa5         # plain cells, pecx / pecy
FP_NODES = 15                   # the foster parent's cell: min << 16 | count (INFERENCE)
FP_HIGH, FP_LOW = 9, 10         # the foster parent's priority bounds (structs.py)
PRIO_SHIFT = 12                 # VPIM _PRIO_SHIFT_AMOUNT
MAX_REL_PRIO = 4096             # VPIM _MAX_RELATIVE_PRIO / _MIN_RELATIVE_PRIO


def sx32(v):
    v &= M32
    return v - (1 << 32) if v & 0x80000000 else v


def slot(m):
    off = m.c16
    if off >= SAVE_SIZE:
        raise Unreached('%s: offset %x past the save area (VPIM: out of spec)' % (m.name, off))
    if 'save_offset_z' in pimf.INJECTED:
        off = m.z
    return SAVE_AREA + off


@routine('save')
def save_3211(m):
    """save(Reg, Offset): the save area's cell Offset := A[x], the word as
    it is"""
    m.setM(slot(m), m.A(m.x))


@routine('restore')
def restore_3215(m):
    """restore(Reg, Offset): A[x] := the save area's cell Offset"""
    m.setA(m.x, m.M(slot(m)))


def as_int(w):
    return w if 'prc_keep_tag' in pimf.INJECTED else (INT, w[1])


@routine('current_processor')
def current_processor_1db0(m):
    """current_processor(^Current, ^X, ^Y): A[x], A[y], A[z] := peno, pecx,
    pecy, each an INT"""
    cells = (PENO, PECX, PECY)
    if 'prc_xy_swap' in pimf.INJECTED:
        cells = (PENO, PECY, PECX)
    for r, c in zip((m.x, m.y, m.z), cells):
        m.setA(r, as_int(m.M(c)))


@routine('current_node')
def current_node_1db7(m):
    """current_node(^Node, ^Total): A[x] := peno - the foster parent's min
    node, A[y] := its node count"""
    peno = m.M(PENO)
    cell = m.M(m.R(0x13)[1] + FP_NODES)
    lo, hi = cell[1] >> 16, cell[1] & 0xffff
    if 'node_halves_swap' in pimf.INJECTED:
        lo, hi = hi, lo
    m.setA(m.x, as_int((peno[0], (peno[1] - lo) & M32)))
    m.setA(m.y, as_int((cell[0], hi)))


def prio_operand(m):
    """X dereferenced (VPIM f_ActiveDeref): an INT held directly or through
    REFs; an unbound one suspends (not modelled); else illegal input"""
    w = m.A(m.x)
    if w[0] == INT:
        return w
    if bound_other(w):
        illegal(m)
    v, refs = sderef(m, w)
    if v is None:
        raise Unreached('%s: X unbound (the suspension not modelled)' % m.name)
    if len(refs) != 1 or refs[0][0] not in (REF, REFx):
        raise Unreached('%s: operand %s' % (m.name, fmt(w)))
    if refs[0][0] == REF:
        free_refo(m, refs[0], VECT1)
    if v[0] != INT:
        illegal(m, v)       # VPIM's f_ActiveDeref writes the value into A1
    return v


def illegal(m, x=None):
    """VPIM's illegal input, argument 0.  The held detour 1dd6 -> 0d87 loads
    R03 := 1 (arith.body_x's reading: the argument position, INFERENCE)"""
    m.setR(3, (INT, 1))
    raise_exception(m, ILLEGAL, 0, x=x)


@routine('calculate_priority_from_current')
def calculate_priority_from_current_1dbe(m):
    """calculate_priority_from_current(X, ^P): A[y] := P (VPIM, above)"""
    x = sx32(prio_operand(m)[1])
    lim = MAX_REL_PRIO + (1 if 'cpc_limit_4097' in pimf.INJECTED else 0)
    if not -lim <= x <= lim:
        raise_exception(m, RANGE, 0)
    cur = m.R(0x12)[1] & M32
    fp = m.R(0x13)[1]
    if x >= 0:
        wp = ((m.M(fp + FP_HIGH)[1] - cur) & M32) >> PRIO_SHIFT
    else:
        low = FP_HIGH if 'cpc_low_is_high' in pimf.INJECTED else FP_LOW
        wp = ((cur - m.M(fp + low)[1]) & M32) >> PRIO_SHIFT
    m.setA(m.y, (INT, (cur + wp * x) & M32))
    # R03, the multiply's loop counter: the held 1d92-1da9 is read as
    # 24d2's (arith.mul_lc, HELD-derived scratch: no contract names it)
    m.setR(3, (INT, mul_lc(x, wp)))


# system_timer(^X1, ^X2) (PIMOS manual e-builtin.tex 1537-1549: the time
# since boot in 1/16 msec, X1 its upper 16 bits, X2 its lower 32): the held
# 2152-2160 read the plain cells 10 and 3a, in PIMM.PARAM's "Extended
# Control Registers (constant area)" A:000000-00003F, a hardware timer
# (3a read until two reads agree, 215a-215d).  No held source gives those
# registers' values or meaning, so pimf does not model it: the held words'
# result on OURS cell values is pinned in synth_shoen.py (OBSERVED, held
# only).
TIMER_CELLS = (0x10, 0x3a)


# -- the shoen built-ins and raise: classified, not modelled (second
# milestone).  No held source gives PIM/m's shoen record, so the accepted
# arms are not modelled (an 'equal' there would be circular); pimf names
# the class VPIM's checks give and raises Unreached with it, and
# synth_shoen.py compares the class with the held words' exit (family
# (D)'s class-equal).  Exception since the F4 ninth milestone: create_shoen
# (below, at the end) is modelled from the held words' layout at ONE
# instance (OBSERVED, its circularity stated there), because the counted
# boot/0 run needs it to go on.
#   HELD-SOURCE  VPIM klb_body_blt_shoen.psl.c: kblt_b_start_shoen
#                (751-...), kblt_b_add_shoen_resource (1143-...),
#                kblt_b_allow_shoen_resource_report (1260-...): the
#                shoen operand dereferenced, SHREC accepted, unbound
#                suspends (the D-code goal), anything else illegal input
#                at argument 0; add_shoen_resource then High (argument 1)
#                and Low (argument 2), each an INT, unbound suspends;
#                kblt_b_raise (1574-...): Tag dereferenced, an INT
#                accepted, unbound suspends, else illegal input at 0.
#   HELD         SHREC is tag 38 (asm/kbn.py TAGS, the image's names).
SHREC = 0x38


def classify(m, checks):
    """checks: [(register, accept(word), argument position)] in VPIM's order"""
    for n, ok, pos in checks:
        w = m.A(n)
        v, _ = sderef(m, w) if w[0] & ~1 == REF else (w, [])
        if v is None or v[0] == UNDF:
            raise Unreached('%s: suspend (not modelled)' % m.name)
        if v[0] in (0x0a, 0x0b, 0x0c, 0x28):
            raise Unreached('%s: suspend (not modelled)' % m.name)
        if not ok(v):
            raise Unreached('%s: exception illegal_input %d (not modelled)' % (m.name, pos))
    raise Unreached('%s: accepted (not modelled)' % m.name)


def is_shrec(v):
    return v[0] == SHREC or ('shrec_any_record' in pimf.INJECTED and v[0] in (SHREC, 0x39))


def is_int(v):
    return v[0] == INT


@routine('allow_shoen_resource_report')
def allow_shoen_resource_report(m):
    """allow_shoen_resource_report(Shoen, ^New)"""
    classify(m, [(m.x, is_shrec, 0)])


RPKBWP, RPKBRP = 0xa000001a, 0xa000001b     # (10 : 1a / 1b), the receive ring's pointers (u3e_packet)
SEND_TARGET, SEND_W10, SEND_PAIR = 0xa000002c, 0xa000002e, 0xa000002f
BETB_C = 0xaa                   # [aa] betb (PIMM.PARAM), as BETB below
PSTR_PACKET = 1 << 20           # pstr bit 20: a packet in the receive ring (u3e_packet 4704-4706)
START_PACKET = ((INT, 0x100), None, (INT, 3)) + (pimf.NIL,) * 4 + ((INT, 0),) * 3 \
    + (None, (INT, 0), (INT, 0x180))
REPORT_STARTED = 8              # the Report message (pimm.py REPORT_STARTED; VPIM f_shoen_control)


def _start_shoen_shape(m, s):
    """the one shape start_shoen_1400 runs, or None (a cell read never
    written counts as another shape)"""
    try:
        if m.M(s + 1) != (INT, 1):
            return None
        rep = m.M(s + 7)
        if rep is None or rep[0] != REF:
            return None
        v0 = rep[1]
        hook = m.M(v0)
        if hook is None or hook[0] != pimf.HOOK:
            return None
        blk = m.M(s + 2)
        if [m.M(blk[1] + 1 + i) for i in range(8)] != [(INT, 1)] + [(INT, 0)] * 7:
            return None
        wp, rp = m.M(RPKBWP), m.M(RPKBRP)
        if (rp[1] + 1) & M32 != wp[1]:
            return None
        w10 = getattr(m, 'w10_prev', None)
        if w10 is None or 'start_shoen_w10_off' in pimf.INJECTED:
            return None
        ident = m.M(s)
        if ident[0] != INT or ident[1] >> 24 != m.M(PENO)[1]:
            return None
    except (Unreached, TypeError, IndexError):
        return None
    return s, v0, hook, blk, wp, w10, ident


@routine('start_shoen')
def start_shoen_1400(m):
    """start_shoen(Shoen, ^New) (22:E1).  F4 eleventh milestone (owner
    decision 14 item 3): OBSERVED on the held words at ONE instance,
    ipl:boot/0 44 and boot0 1589 (228 words, with f4_count's 'ss_*'
    readings), a dormant shoen S (S+1 {INT, 1}) made by create_shoen, its
    Report variable hooked by one goal, one PE (bit 0 of the bitmap block):
      1577-1593: the Report stream: a cons c off R1a {INT, 8 (started)},
        {REFo, v'}, v' a fresh variable off R19; the old variable := {LIST,
        c}, S+7 := {REFo, v'}; the hooked goal woken onto R14 (2c00-2c46,
        b20-b24, 4d1a-4d1e: its cell 15 := R14, R14 := {HOOKo, g});
      1404-140f: S+1 := {INT, 0} (started);
      1461-146d: for each bit set in the bitmap words S+2's block + 1 .. + 8
        (1464 'ss_bitmap_const': the word past the descriptor), a message to
        that PE (147b-1484, 1485 -> 4693): the own PE's arm 46bb-46e6 writes
        the packet into its own receive ring at rpkbwp (13 words: 100, the
        shoen's ident, 3, four nils, 0, 0, 0, the weight 1, 0, 180; field
        roles NOT decided), rpkbwp += 13, (10 : 2c) := the target PE,
        (10 : 2e) := W10 as the previous instruction left it (46bc MDR2 :=
        W10: a scratch register no caller here sets), (10 : 2f) := (10 : 1a);
        440e-441c: the export entry's weight [betb + ident + 1] - 1;
        pstr bit 20 set and the slit event raised (46e5-46e6);
      R02 := {INT, block + 9}, R03 := {INT, 1f} (the bitmap loop's ends),
      R0e := 0.
    ^New is the same register here (x = y): not written.  Raised: a shoen
    not dormant, a Report not hooked by one goal, another bitmap, a ring
    not empty, W10 unknown (the previous instruction not one pimf follows
    for W10: Machine.w10), each through classify as before (suspend,
    exception, or "accepted (not modelled)").  Injections 'start_shoen_off' (the old raise),
    'start_shoen_weight_off', 'start_shoen_w10_off', 'start_shoen_w10_nil'"""
    sh = m.A(m.x)
    if not is_shrec(sh) or 'start_shoen_off' in pimf.INJECTED:
        classify(m, [(m.x, is_shrec, 0)])
    shape = _start_shoen_shape(m, sh[1])
    if shape is None:
        classify(m, [(m.x, is_shrec, 0)])   # another shape: as before (accepted, not modelled)
    s, v0, hook, blk, wp, w10, ident = shape
    # the Report stream
    v1 = m.pop1()
    c = m.pop2()
    m.setM(c, (INT, REPORT_STARTED))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    m.setM(v0, (pimf.LIST, c))
    g = hook[1]
    m.setM(g + 15, m.R(0x14))
    m.setR(0x14, (pimf.HOOK, g))
    m.setM(s + 1, (INT, 0))
    # the message to PE 0 (its own): the receive ring
    a = wp[1]
    for i, w in enumerate(START_PACKET):
        if i == 1:
            w = (INT, ident[1])
        elif w is None:
            w = (INT, 1)                # the weight sent (W1d)
        m.setM(a + i, w)
    m.setM(RPKBWP, (wp[0], a + len(START_PACKET)))
    m.setM(SEND_TARGET, (INT, m.M(PENO)[1]))
    m.setM(SEND_W10, pimf.NIL if 'start_shoen_w10_nil' in pimf.INJECTED else w10)
    m.setM(SEND_PAIR, (INT, RPKBWP))
    if 'start_shoen_weight_off' not in pimf.INJECTED:
        e = m.M(BETB_C)[1] + (ident[1] & 0xffffff) + 1
        m.setM(e, (INT, (m.M(e)[1] - 1) & M32))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_PACKET)
    m.s.flags['slit_check'] = True
    m.setR(2, (INT, blk[1] + 9))       # past the eighth bitmap word
    m.setR(3, (INT, 0x1f))
    m.setR(0xe, (INT, 0))


@routine('add_shoen_resource')
def add_shoen_resource_131c(m):
    """add_shoen_resource(Shoen, High, Low, ^New)"""
    checks = [(m.x, is_shrec, 0), (m.y, is_int, 1), (m.z, is_int, 2)]
    if 'asr_low_first' in pimf.INJECTED:
        checks = [checks[0], checks[2], checks[1]]
    classify(m, checks)


@routine('raise')
def raise_1adc(m):
    """raise(Tag, Info, Data): Tag dereferenced (VPIM: Tag only)"""
    classify(m, [(m.x, is_int, 0)])


@routine('system_timer')
def system_timer_2152(m):
    raise Unreached('system_timer: the hardware timer registers (plain cells %s) not modelled'
                    % ' / '.join('%x' % c for c in TIMER_CELLS))


# -- create_shoen (F4 ninth milestone, 2026-12-09; ref/pu/readme/f4.md
# "ninth milestone").  The layout is OBSERVED on the held words at ONE
# instance: ipl:boot/0's instruction 27 (e0003cc1, 22:e0040506 00:00010001,
# 423 held words, f4_count --boot), MinPrio 0, MaxPrio ffffffff, ExcepMask
# ffffffff, peno 0, every bucket and the parent's child ring empty.  So an
# 'equal' on that instance is the held words read back (circular for the
# values where two inputs coincide: MinPrio / peno / 0, MaxPrio /
# ExcepMask).  The cell NAMES are PIMM.PARAM's (HELD: behtb / behmsk the
# export hash table, betb the export entries, bihtb / bihmsk the import
# hash table, wtcsu the weight; u3_goals.PARAM_PLAIN); the reading of the
# two tables as an export / import pair with weights is INFERENCE.  Every
# arm the instance did not take raises Unreached.
BEHTB, BEHMSK, BETB, BIHTB, BIHMSK, WTCSU = 0xa8, 0xa9, 0xaa, 0xac, 0xad, 0xc1
SHOEN_FREE = 0xa000000a     # (10 : a): 32-cell blocks, the shoen record (3354-3363)
BE_FREE = 0xa000001c        # (10 : 1c): the export entries' free list (1f46-1f4d)
BI_FREE = 0xa000001e        # (10 : 1e): the import entries' free list (1f48-1f4d)
DCODE_APPLY_CELL = 0x3f1    # [300 + f1] (decision 12; 4eef-4ef4)
INTX, ATOMX, STRGX = 0x01, 0x03, 0x0f       # OBSERVED tags (pu: INTx, ATOMx, STRGx)
CDESC = 0x25
SHOEN_CELLS = 24            # S+0 .. S+17 written
BLOCK_DESC = 0x05000008     # 1720 'MDR2 <- R0c' (SC2F c, an immediate: u3_goals' rassy note): OBSERVED value


def _r1b_pop(m):
    """a record off R1b (334a-334f): R1b := its link; a link of nil
    refills (3350 -> 336b-3375, pimf.refill_records) at once"""
    a = m.R(0x1b)[1]
    link = m.M(a)
    if link == pimf.NIL:
        pimf.refill_records(m)
    elif link[0] == pimf.ATOM:
        raise Unreached('create_shoen: an R1b link %s not run' % fmt(link))
    else:
        m.setR(0x1b, link)
    return a


def _free_pop(m, cell, what):
    head = m.M(cell)
    # F4 eleventh milestone (boot0 1572): a head carrying the links' VECT0x
    # tag (the sized refill's) pops as a REFo head does (injection
    # 'free_pop_vect0x_off')
    if head[0] != REF and not (head[0] == pimf.VECT0x and 'free_pop_vect0x_off' not in pimf.INJECTED):
        raise Unreached('create_shoen: %s free list %s (its refill) not run' % (what, fmt(head)))
    m.setM(cell, m.M(head[1]))
    return head[1]


def _bucket(m, table, mask, key, what):
    b = (m.M(table)[1] + (key & m.M(mask)[1])) & M32
    if m.M(b) != pimf.NIL:
        raise Unreached('create_shoen: %s bucket %08x not empty (the chain walk) not run' % (what, b))
    return b


@routine('create_shoen')
def create_shoen_1694(m):
    """create_shoen(MinPrio, MaxPrio, ExcepMask, Code, Argv, ^Report,
    ^Shoen) (22:E0, the registers of the second cell; pimm.py
    i_create_shoen has the PIMOS sources).  OBSERVED at one instance
    (above): a 32-cell block S off (10 : a) (24 cells written); two
    16-cell blocks A, B off R1b ({CDESC, R0c}, eight 0s: A's bit peno set);
    the child's foster-parent record C off R1b; an export entry E1 at
    [behtb] + (S & [behmsk]) and an import entry E2 at [bihtb] +
    (id & [bihmsk]), id = peno << 24 | (E1 - [betb]); a variable off R19
    (Report); S linked into the parent R13's child ring; the goal
    apply(Code, Argv) G off R1b, code [3f1], priority MaxPrio, R13 := C,
    pushed on MaxPrio's goal-stack entry (enqueue_goal_with_priority's run
    arm).  Report := {REF, the variable}, Shoen := {REF, S}; R16 + 1."""
    r7 = m.M(m.pc + 1)[1]
    regs = [r7 >> 24, r7 >> 16 & 255, r7 >> 8 & 255, r7 & 255]
    lo, hi, mask = (m.A(r) for r in (m.x, m.y, m.z))
    for w, n in ((lo, 'MinPrio'), (hi, 'MaxPrio'), (mask, 'ExcepMask')):
        if w is None or w[0] != INT:
            raise Unreached('create_shoen: %s %s (the dereference / suspension arms) not run' % (n, fmt(w)))
    if lo[1] > hi[1]:
        raise Unreached('create_shoen: MinPrio above MaxPrio (1699) not run')
    if 'create_shoen_off' in pimf.INJECTED:
        raise Unreached('create_shoen: not modelled (injection)')
    code, argv = m.A(regs[0]), m.A(regs[1])
    peno = m.M(PENO)
    if peno != (INT, 0):
        raise Unreached('create_shoen: peno %s (the bitmap word / bit) not run' % fmt(peno))
    parent = m.R(0x13)
    e, cur = pimf.prio_entry(m, hi[1]), pimf.prio_entry(m, m.R(0x12)[1])
    sh = m.M(pimf.GSESH_CELL)[1]
    if m.s.w1f[1] & pimf.PSTR_HIGH_PRIO or e == cur or m.M(e) != pimf.NIL \
            or (hi[1] >> sh) < (m.R(0x12)[1] & M32) >> sh:
        raise Unreached('create_shoen: the goal stack not in the run arm (4d1a-4d2c)')
    dcode = m.M(DCODE_APPLY_CELL)
    if dcode[0] != pimf.COD:
        raise Unreached('create_shoen: [3f1] %s not a COD word (4ef5) not run' % fmt(dcode))
    wn = (pimf.ATOM, lo[1])             # W1a {VECT4x, MinPrio}: tag 2 OBSERVED
    w10 = pimf.NIL                      # W10 {VECT4x, 0}
    # 16a0-16a3, 16ec-16ef: the operands; 3354-3363 the shoen block
    s = _free_pop(m, SHOEN_FREE, 'the shoen')
    m.setR(0x1f, (REF, m.R(0x1f)[1]))   # 3363 R1f := {VECT6o, R1f}: tag 6 OBSERVED
    m.setM(s + 1, (INT, 1))
    m.setM(s + 2, (INT, 0))
    m.setM(s + 3, (INT, 0))
    blocks = []
    for _k in range(2):                 # 171f-1726: {CDESC, R0c}, eight {INT, 0}
        a = _r1b_pop(m)
        m.setM(a, (CDESC, BLOCK_DESC))
        for i in range(1, 9):
            m.setM(a + i, (INT, 0))
        blocks.append(a)
    a_blk, b_blk = blocks
    m.setM(s + 2, (STRGX, a_blk))
    m.setM(s + 4, (pimf.FPREC, parent[1]))
    var = m.pop1()                      # 3320-3323: Report
    # R03: 1723 / 3321 'R03 <- as1_3' leave {INT, 0} (OBSERVED: three
    # sweep segments where R1b needs no refill, 193102595 / 602 / 789; the
    # refill below then sets -1, as at boot/0's 27)
    if 'create_shoen_r03_off' not in pimf.INJECTED:
        m.setR(3, (INT, 0))
    m.setM(s + 7, (REF, var))
    m.setM(a_blk + 1, (INT, m.M(a_blk + 1)[1] | 1))     # 1568-156e: bit peno (0)
    m.setM(s + 8, (STRGX, b_blk))
    for i, w in enumerate(((INT, 0), w10, (INT, 0), (INT, 0), (INT, 0), (INT, 0),
                           mask, hi, wn) + ((INT, 0),) * 6):
        m.setM(s + 9 + i, w)
    # 1f53-1f78: the export entry
    b1 = _bucket(m, BEHTB, BEHMSK, s, 'the export')
    e1 = _free_pop(m, BE_FREE, 'the export entries\'')
    # F4 tenth milestone: the shoen word is {SHREC, S}, the 32-cell pop's
    # W1c as 3355 / 3360 form it (3363 leaves the S1 value unstamped,
    # f4_count 'pop32_plain', as 3346); it was {REF, S} (3363 read as
    # stamping EM2 06), which start_shoen dereferences to S's cell 0, an
    # INT: illegal_input (VPIM accepts a SHREC).  Injection 'shoen_ref'
    sref = (REF, s) if 'shoen_ref' in pimf.INJECTED else (SHREC, s)
    m.setM(e1, sref)
    m.setM(e1 + 1, (INT, 0))
    m.setM(e1 + 2, (INT, 0))
    m.setM(e1 + 3, m.M(b1))
    m.setM(b1, (REF, e1))
    ident = ((peno[1] << 24) + e1 - m.M(BETB)[1]) & M32     # 1717-171e
    m.setM(s, (INT, ident))
    wt = m.M(WTCSU)[1]
    if 'create_shoen_no_weight' not in pimf.INJECTED:
        m.setM(e1 + 1, (INT, (m.M(e1 + 1)[1] - wt) & M32))     # 15a3-15a8
    m.setM(e1 + 2, (INT, (m.M(e1 + 2)[1] - 1) & M32))
    # 176d-1776: S into the parent's child ring (empty: [R13 + 5] = R13)
    old = m.M(parent[1] + 5)
    if old != (pimf.FPREC, parent[1]):
        raise Unreached('create_shoen: the parent\'s child ring %s not empty, not run' % fmt(old))
    m.setM(parent[1] + 5, sref)
    m.setM(s + 6, old)
    m.setM(parent[1] + 4, sref)
    m.setM(s + 5, (pimf.FPREC, parent[1]))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))      # 1744-1745
    # 1f5e-1f78: the import entry
    b2 = _bucket(m, BIHTB, BIHMSK, ident, 'the import')
    e2 = _free_pop(m, BI_FREE, 'the import entries\'')
    m.setM(e2, (INTX, ident))
    m.setM(e2 + 1, (INT, wt))
    m.setM(e2 + 2, (INT, 1))
    m.setM(e2 + 4, m.M(b2))
    m.setM(b2, (REF, e2))
    # 1746-175b: the child's foster-parent record C
    c = _r1b_pop(m)
    m.setM(e2 + 3, (pimf.FPREC, c))
    for i, w in enumerate(((ATOMX, e2), (INT, 0x104), pimf.NIL, (INT, 1),
                           (pimf.FPREC, c), (pimf.FPREC, c), (INT, M32), w10,
                           (INT, 0), hi, wn, pimf.NIL, (INT, 0), (INT, 0), w10, lo)):
        m.setM(c + i, w)
    # 175c-176c, 4eef-4ef4, 4d1a-4d2c: the goal apply(Code, Argv)
    g = _r1b_pop(m)
    m.setM(g, (pimf.GOAL, 2))
    m.setM(g + 1, code)
    m.setM(g + 2, argv)
    m.setM(g + 12, dcode)
    m.setM(g + 13, hi)
    m.setM(g + 14, (pimf.FPREC, c))
    m.setM(g + 15, m.M(e))
    m.setM(e, (pimf.HOOK, g))
    m.setM(pimf.HPR, (REF, e))
    m.setM(e + 1, (REF, cur))
    m.setM(cur + 2, (REF, e))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | pimf.PSTR_HIGH_PRIO)
    m.s.flags['slit_check'] = True
    m.setA(regs[2], (REF, var))
    m.setA(regs[3], sref)
    m.setR(4, (pimf.COD, m.pc + 2))      # OBSERVED: R04 = the next instruction (two cells)
    m.npc = m.pc + 2
