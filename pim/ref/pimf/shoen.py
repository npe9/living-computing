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
               the CSP's table; u3_goals.PARAM_A0, {INT, 1}).  The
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
TIMER_HIGH = 0x10000003a     # main memory's cell 3a (pu.TIMER_HIGH)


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
    sh = m.A(m.x)
    if is_shrec(sh) and (m.s.mem.get(sh[1] + 1) == (INT, SH_WAIT_RES)
                         # (a running one: 199931673; 'allow_running_off')
                         or m.s.mem.get(sh[1] + 1) == (INT, 0) and 'allow_running_off' not in pimf.INJECTED) \
            and 'allow_arm_off' not in pimf.INJECTED:
        # F4 fifteenth milestone: the arm for a shoen in the resource_low
        # wait (S + 1 = 200), peeked without a read, as add_shoen_resource's
        return allow_report_arm(m, sh[1])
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
        if hook is not None and hook[0] == REF and 'start_shoen_chain2_off' not in pimf.INJECTED:
            v0 = hook[1]        # (the Report two REFo from its variable: 199512191)
            hook = m.M(v0)
        # (an unbound tail the same, nobody woken: F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199342864; injection 'start_shoen_unbound_off')
        if hook is None or hook[0] != pimf.HOOK and (
                hook[0] != UNDF or 'start_shoen_unbound_off' in pimf.INJECTED):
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
    ^New is the same register there (x = y): not written.  Raised: a shoen
    not dormant, a Report not hooked by one goal, another bitmap, a ring
    not empty, W10 unknown (the previous instruction not one pimf follows
    for W10: Machine.w10), each through classify as before (suspend,
    exception, or "accepted (not modelled)").  Injections 'start_shoen_off' (the old raise),
    'start_shoen_weight_off', 'start_shoen_w10_off', 'start_shoen_w10_nil'"""
    sh = m.A(m.x)
    if sh[0] == REF and is_shrec(m.M(sh[1])) and 'start_shoen_ref_off' not in pimf.INJECTED:
        # (the shoen through one REFo, nothing freed, 0dd3: F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199512191; injection 'start_shoen_ref_off')
        sh = m.M(sh[1])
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
    rep = m.M(s + 7)
    if rep[1] != v0:
        # (0e3d-0e40: the first cell freed; injection 'start_shoen_chain2_off')
        free_refo(m, rep, pimf.VECT0 + 2)
    m.setM(s + 7, (REF, v1))
    m.setM(v0, (pimf.LIST, c))
    if hook[0] == pimf.HOOK:
        g = hook[1]
        m.setM(g + 15, m.R(0x14))
        m.setR(0x14, (pimf.HOOK, g))
    m.setM(s + 1, (INT, 0))
    # the message to PE 0 (its own): the receive ring
    a = wp[1]
    for i, w in enumerate(START_PACKET):
        if i == 1:
            # F4 fourteenth milestone (OBSERVED, boot0 1797, the second
            # start_shoen, ident 4): cell 1 is pstr as it stood (46e5 MDR1
            # := W1f, 46e6 the write, then bit 20 set), cells 3-6 the
            # ident's four bytes tagged ATOM (467c-4682).  The first
            # instance (ident 0, pstr 0) could not tell them apart.
            # Injection 'ss_packet_ident_old' (the old reading: cell 1 the
            # ident, cells 3-6 nil)
            w = packet_cell1(m, (INT, m.M(PENO)[1]), (INT, ident[1]))
        elif 3 <= i <= 6 and 'ss_packet_ident_old' not in pimf.INJECTED:
            w = (pimf.ATOM, ident[1] >> (8 * (6 - i)) & 255)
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
    if m.y != m.x and 'start_shoen_y_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 191749175, x 1, y
        # 3): ^New := the shoen as given.  Injection 'start_shoen_y_off'
        m.setA(m.y, sh)
    m.setR(2, (INT, blk[1] + 9))       # past the eighth bitmap word
    m.setR(3, (INT, 0x1f))
    m.setR(0xe, (INT, 0))


@routine('add_shoen_resource')
def add_shoen_resource_131c(m):
    """add_shoen_resource(Shoen, High, Low, ^New)"""
    checks = [(m.x, is_shrec, 0), (m.y, is_int, 1), (m.z, is_int, 2)]
    if 'asr_low_first' in pimf.INJECTED:
        checks = [checks[0], checks[2], checks[1]]
    sh = m.A(m.x)
    if is_shrec(sh) and m.A(m.y)[0] == INT and m.A(m.z)[0] == INT \
            and m.s.mem.get(sh[1] + 1) == (INT, SH_WAIT_RES) \
            and 'asr_arm_off' not in pimf.INJECTED:
        # the arm only for a shoen in the resource_low wait (S + 1 = 200,
        # peeked without a read); the rest classify as before (synth_shoen)
        return add_shoen_resource_arm(m, sh[1])
    if sh[0] == REF and is_shrec(m.M(sh[1])):
        sh = m.M(sh[1])
    if is_shrec(sh) and m.A(m.y)[0] == INT and m.A(m.z)[0] == INT \
            and (m.s.mem.get(sh[1] + 1) == (INT, 1)
                 # (running, no PE waiting: 199931304; 'asr_running_off')
                 or m.s.mem.get(sh[1] + 1) == (INT, 0) and 'asr_running_off' not in pimf.INJECTED) and 'asr_dormant_off' not in pimf.INJECTED:
        return add_shoen_resource_dormant(m, sh[1])
    classify(m, checks)


@routine('system_timer')
def system_timer_2152(m):
    """system_timer(^X1, ^X2) (23:78 x y; F4 thirty-third milestone, OBSERVED
    ipl:boot/0 199287402, HELD 2152-2157 215a-215d 215f 2160): X1 := the
    upper half in main memory's cell 3a, X2 := 0 - the timer register [3a].
    The register's value is OURS
    (f4_count.ECR3A_VALUE); where no state lays it, not modelled.
    Injection 'system_timer_off'"""
    t = m.s.mem.get(TIMER_CELLS[1])
    if t is None or 'system_timer_off' in pimf.INJECTED:
        raise Unreached('system_timer: the hardware timer registers (plain cells %s) not modelled'
                        % ' / '.join('%x' % c for c in TIMER_CELLS))
    m.setA(m.x, (INT, m.s.mem[TIMER_HIGH][1]))      # (past 32 bits: not m.M, which masks)
    m.setA(m.y, (INT, -t[1] & pimf.M32))
    if 'system_timer_r0e_off' not in pimf.INJECTED:
        # 2154 / 215f write R0e := {INT, 0} (it was 0 already on ipl:boot/0;
        # seen by synth_shoen's cases.  Injection 'system_timer_r0e_off')
        m.setR(0xe, (INT, 0))


ALARM_VAR = 0xa0000047      # the alarm's Wakeup variable (2a0f-2a12; VPIM's AlarmTimerVar)
ALARM_COUNT, ALARM_CTL, ECR_CTL = 0x3e, 0x3c, 0x10


@routine('modname_to_module')
def set_timer_2a0e(m):
    """set_timer(Time, ^Wakeup) (22:FF x y; the held table's name for 2a0e
    is modname_to_module, PIMOS's assembler gives 22:FF to both; F4 thirty-
    third milestone, OBSERVED ipl:boot/0 199287404, HELD 53 words 2a0e-2a28;
    the contract: VPIM kblt_b_set_timer, HELD-SOURCE): no alarm armed
    ((10 : 47) []), Time not before now (the timer 0 - [3a], Time - now's
    sign, 2a1a-2a1b) arms one:
      the alarm counter stopped ([3c] := -1) and flag 12 of cell 10
        cleared ([10] := 1000);
      a fresh variable v1 = (10 : 47)'s, a fresh v2 = A[y], joined by the
        goal {COD, 210}(v1, v2) (decision 11's) hooked on v1;
      [3e] := Time - now + 1, the count; [3c] := 3c1, the counter started.
    Nothing here counts the alarm down: the interrupt that binds v1 is NOT
    modelled.  An alarm already armed (2a2d), a Time before now (2a1c), PMPF
    set (2a11), Time not an integer held directly, are NOT run (raised).
    Injection 'set_timer_off'"""
    t = m.A(m.x)
    if 'set_timer_off' in pimf.INJECTED or t is None or t[0] != INT:
        raise Unreached('set_timer: Time %s, not run' % fmt(t))
    if m.M(ALARM_VAR) != pimf.NIL:
        raise Unreached('set_timer: an alarm armed already %s, not run' % fmt(m.M(ALARM_VAR)))
    now = -m.M(TIMER_CELLS[1])[1] & pimf.M32
    d = (t[1] - now) & pimf.M32
    if d & 0x80000000:
        raise Unreached('set_timer: a Time before now, not run')
    m.setM(ALARM_VAR, pimf.NIL)
    m.setM(ECR_CTL, (INT, 0x1000))
    v1, v2 = m.pop1(), m.pop1()
    g = _r1b_pop(m)
    m.setM(v2, (pimf.UNDF, 0))           # (3321: R07's value, 0)
    for i, w in ((0, (pimf.GOAL, 2)), (1, (pimf.REF, v1)), (2, (pimf.REF, v2)), (12, (pimf.COD, 0x210)),
                 (13, m.R(0x12)), (14, m.R(0x13)), (15, pimf.NIL)):
        m.setM(g + i, w)
    m.setM(v1, (pimf.HOOK, g))
    m.setM(ALARM_VAR, (pimf.REF, v1))
    m.setM(ALARM_COUNT, (INT, (d + 1) & pimf.M32))
    m.setM(ALARM_CTL, (INT, 0x3c1))
    m.setA(m.y, (pimf.REF, v2))
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & pimf.M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.setR(3, (INT, 13))
    m.w10 = (INT, ALARM_VAR)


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


SHOEN_REFILL_BLOCKS = 4    # OBSERVED (one instance)


def _shoen_refill(m):
    """(10 : a) emptied by the pop (3362 wrote the last block's nil link):
    3364 (MAR1 := W1d, the list head saved; LONG_EM1_FREE_W_WORDS, owner
    decision 18's reading, INFERENCE) and 336c-3375 carve four 32-cell
    blocks from R1f, as R1b's refill carves eight 16-cell records
    (pimf.refill_records): (10 : a) := {REF, the first}, the first's cell 0
    {VECT0x, the next}, the others' {REF, the next}, the last's nil, cells
    1-31 {INT, 0}; R1f past them; R03 := 0 (the loop's count at its end).
    F4 sixteenth step (owner decision 18), OBSERVED at boot/0 1985, the
    third create_shoen after 2d2 (415 held words).  The block count and
    R03 are one instance's.  Injection 'shoen_refill_off' (the old raise)"""
    if 'shoen_refill_off' in pimf.INJECTED:
        raise Unreached('create_shoen: the shoen free list (10 : a) empty, its refill (3364) not run')
    hp = m.R(0x1f)
    base = hp[1]
    for k in range(SHOEN_REFILL_BLOCKS):
        a = base + 32 * k
        if k == SHOEN_REFILL_BLOCKS - 1:
            link = pimf.NIL
        else:
            link = (pimf.VECT0x if k == 0 else REF, a + 32)
        m.setM(a, link)
        for i in range(1, 32):
            m.setM(a + i, (INT, 0))
    m.setM(SHOEN_FREE, (REF, base))
    m.setR(0x1f, (hp[0], base + 32 * SHOEN_REFILL_BLOCKS))
    m.setR(3, (INT, 0))


def import_hash(key):
    """the import table's index of a key: 1f5f 'MDR1 <- MDR1 shift_right_32m
    1e' (EM1 1e: >> 2; the key an export entry's offset, a multiple of 4),
    then & [bihmsk] (1fc1-1fc5).  F4 fourteenth milestone (OBSERVED at boot0
    1781, the second create_shoen, id 4 -> bucket + 1; every key before was
    0).  Injection 'import_hash_noshift' (key & mask, the old rule)"""
    return key if 'import_hash_noshift' in pimf.INJECTED else (key & M32) >> 2


def _bucket(m, table, mask, key, what):
    if table == BIHTB:
        key = import_hash(key)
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
    two = None
    if lo is not None and hi is not None and (lo[0] & ~1, hi[0] & ~1) == (pimf.VECT0 + 4, pimf.VECT0 + 4) \
            and 'create_shoen_two_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199992950, 16a9-
        # 16e4; kernel shoen.kl1's execute/9, HELD-SOURCE for the form):
        # {MinPrio, MaxPrio}, {MinNode, NumNode} in place of the two
        # priorities.  Every element held directly only.  Injection
        # 'create_shoen_two_off' (the old raise)
        two = [m.M(w[1] + i) for w in (lo, hi) for i in (0, 1)]
        if any(w[0] != INT for w in two):
            raise Unreached('create_shoen: the two-vector form with %s, not run' % [fmt(w) for w in two])
    if mask is not None and mask[0] & ~1 == REF and 'create_shoen_susp_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199342536, ExcepMask
        # one REFo from an unbound variable, HELD .. 0d89 0d8e-0d90 0dd2
        # 0de0-0de2 0ddb 0de4 0de5 4d80 ..): the shared suspension (decision
        # 25's cells for create_shoen, f4_count.BB_SUSPEND).  Injection
        # 'create_shoen_susp_off' (the old raise)
        from vector import body_operand
        mask = body_operand(m, m.z, 3, (lo, hi))
    node = None
    if two:
        # 16bd-16bf MaxPrio - MinPrio (as 1699); 16cb-16e1: the parent's node
        # range [R13 + f] = {INT, base << 16 | count}: MinNode + NumNode <=
        # count, the child's (base + MinNode) << 16 | NumNode (W14), its cell
        # f.  (16df -> 16e6, the parent's range as it is; 1736, the
        # exceptions: not run)
        lo, hi = two[:2]
        pr = m.M(m.R(0x13)[1] + 0xf)
        mn, nn = two[2][1], two[3][1]
        if nn == 0 or mn + nn > pr[1] & 0xffff or mn + nn > m.M(0xa0)[1]:
            raise Unreached('create_shoen: the nodes %d + %d of %s, not run' % (mn, nn, fmt(pr)))
        node = (INT, ((pr[1] >> 16) + mn << 16 | nn) & M32)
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
    # (F4 fourteenth milestone, boot0 1781: MaxPrio = R12, the same-entry
    # arm only; an entry already holding goals is not admitted here)
    nonempty = e == cur and 'push_prio_same_off' not in pimf.INJECTED
    if not nonempty and (m.s.w1f[1] & pimf.PSTR_HIGH_PRIO or e == cur or m.M(e) != pimf.NIL
                         or ('push_prio_lower_off' in pimf.INJECTED
                             and (hi[1] >> sh) < (m.R(0x12)[1] & M32) >> sh)) \
            and not (e != cur and m.M(e) == pimf.NIL and pimf.entry_links_ok(m, e, cur)
                     and 'push_prio_lower_off' not in pimf.INJECTED):
        raise Unreached('create_shoen: the goal stack not in the run arm (4d1a-4d2c)')
    dcode = m.M(DCODE_APPLY_CELL)
    if dcode[0] != pimf.COD:
        raise Unreached('create_shoen: [3f1] %s not a COD word (4ef5) not run' % fmt(dcode))
    wn = lo if two else (pimf.ATOM, lo[1])      # (held as read: W1a := MDR1, 16b1)  W1a {VECT4x, MinPrio}: tag 2 OBSERVED
    w10 = pimf.NIL                      # W10 {VECT4x, 0}
    if 'create_shoen_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: left in W10 at the end too (169e /
        # 16aa, mekbn rtl); OBSERVED at ipl:boot/0 27.  INFERENCE,
        # word-scoped.  Injection 'create_shoen_w10_off'
        m.w10 = w10
    # 16a0-16a3, 16ec-16ef: the operands; 3354-3363 the shoen block
    s = _free_pop(m, SHOEN_FREE, 'the shoen')
    m.setR(0x1f, (REF, m.R(0x1f)[1]))   # 3363 R1f := {VECT6o, R1f}: tag 6 OBSERVED
    if m.M(SHOEN_FREE) == pimf.NIL:
        _shoen_refill(m)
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
    # (a child there already: it becomes the new one's right brother and its
    # left link, S + 5, the new one (1772-1776); F4 thirty-third milestone,
    # OBSERVED ipl:boot/0 199297444.  Injection 'create_shoen_ring_off')
    ring = old[0] == SHREC and 'create_shoen_ring_off' not in pimf.INJECTED
    if old != (pimf.FPREC, parent[1]) and not ring:
        raise Unreached('create_shoen: the parent\'s child ring %s not empty, not run' % fmt(old))
    m.setM(parent[1] + 5, sref)
    m.setM(s + 6, old)
    m.setM(old[1] + 5 if ring else parent[1] + 4, sref)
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
    # cell f: the parent's own cell f (16a0-16a2 [R13 + f], 16ec W11, 175a),
    # the node range {INT, base << 16 | count} that enqueue_goal_to_processor
    # reads (4c69-4c75); MinPrio until F4's thirty-third milestone (0 in
    # both at the instances seen), OBSERVED apart ipl:boot/0 191749157
    # (MinPrio fff, the cell 0).  Injection 'create_shoen_range_lo'
    rng = lo if 'create_shoen_range_lo' in pimf.INJECTED else node or m.M(parent[1] + 0xf)
    for i, w in enumerate(((ATOMX, e2), (INT, 0x104), pimf.NIL, (INT, 1),
                           (pimf.FPREC, c), (pimf.FPREC, c), (INT, M32), w10,
                           (INT, 0), hi, wn, pimf.NIL, (INT, 0), (INT, 0), w10, rng)):
        m.setM(c + i, w)
    # 175c-176c, 4eef-4ef4, 4d1a-4d2c: the goal apply(Code, Argv)
    g = _r1b_pop(m)
    m.setM(g, (pimf.GOAL, 2))
    m.setM(g + 1, code)
    m.setM(g + 2, argv)
    m.setM(g + 12, dcode)
    m.setM(g + 13, hi)
    m.setM(g + 14, (pimf.FPREC, c))
    # 4d1a-4d2c: the run arm, or (F4 fourteenth milestone, boot0 1781, the
    # second create_shoen) MaxPrio the current priority: pushed on R14
    # (_push_prio's same-entry arm)
    _push_prio(m, g)
    m.setA(regs[2], (REF, var))
    m.setA(regs[3], sref)
    m.setR(4, (pimf.COD, m.pc + 2))      # OBSERVED: R04 = the next instruction (two cells)
    m.npc = m.pc + 2


# -- the packet event arm (F4 twelfth milestone, 2026-12-10; ref/pu/readme/
# f4.md "twelfth milestone").  proceed at cell 201 with pstr bit 20 alone
# (start_shoen's own-PE %start in the receive ring).  OBSERVED on the held
# words at ONE instance, ipl:boot/0 47 and boot0 1592 (515 words, with
# f4_count's 'pk_*' readings and (10 : 9) laid): every other pstr, packet
# type, ring state, foster-parent state, bitmap or Report shape raises
# Unreached.  Type numbers are VPIM's _NW_ codes (str_int_cl_packet.psl.c:
# 3 %start, 17 %request_resource; HELD-SOURCE for the protocol), the
# handlers VPIM's f_Recv_IntClMsg_Start_Sub / f_FPReceiveStart and
# f_ShoenReceiveRequestResource (HELD-SOURCE for the algorithm); the cell
# layout is the held words' (OBSERVED), and the names of the state values
# below are INFERENCE.
CELL9 = 0xa0000009          # (10 : 9): 4837 adds one per packet (OURS seed, boot_assumptions)
RPKBB_C = 0xba              # [ba] rpkbb, the receive ring's base (u3e_packet)
QUOTA_C = 0xc3              # [c3]: the reduction quota a foster parent hands crr (12ee, 10d2)
RES_PEND = 0xa0000035       # (10 : 35): the shoen waiting for resource (1387)
NW_START, NW_REQUEST_RESOURCE = 3, 0x11
NW_RETURN_WTC = 0x10         # VPIM _NW_RETURN_WTC 16 (HELD-SOURCE)
FP_STOPPED, FP_STARTED_REQ = 0x104, 0x20100     # [C + 1] before / after %start (10d7, 1058)
SH_WAIT_RES = 0x200         # [S + 1] after the request (1385)
REPORT_RESOURCE_LOW = 6     # asm/pimm_layout.py REPORT_RESOURCE_LOW (VPIM's resource_low)
PACKET_END = 0x180


def _pk_word(m, a):
    """four byte cells into one word (41fa-4200: 41fb / 41fc / 41fe shifts)"""
    v = 0
    for i in range(4):
        v = (v << 8) | (m.M(a + i)[1] & 255)
    return v


def fp_save(m, fp):
    """130b-130f, 12e3-12ea: the counters into the foster parent record:
    [fp + 3] := R16, [fp + 6] += crr"""
    m.setM(fp + 3, (INT, m.R(0x16)[1]))
    m.setM(fp + 6, (INT, (m.M(fp + 6)[1] + m.R(0x15)[1]) & M32))


def fp_load(m, fp):
    """1310-1314, 12ed-12f6: crr := [fp + 6] - [c3], [fp + 6] := [c3]"""
    q = m.M(QUOTA_C)[1]
    t = m.M(fp + 6)[1]
    # F4 thirtieth milestone (OBSERVED ipl:boot/0 26525548, the run-out's
    # dispatch 2250-2282 -> 1312 12ed-12f3: [fp + 6] = [c3] = 10000h): fp +
    # 6 EQUAL to the quota takes the same arm (12f1's jump 12f5 not taken),
    # crr := all of it.  Injection 'fp_load_eq_off' (equal: the other arm)
    low = sx32(t) < sx32(q) or t == q and 'fp_load_eq_off' not in pimf.INJECTED
    if low and 'fp_load_low_off' not in pimf.INJECTED:
        # F4 fourteenth milestone (OBSERVED, boot0 1875, 12f0-12f3): fp + 6
        # below the quota: crr := all of it, fp + 6 := 0.  Injection
        # 'fp_load_low_off'
        m.setM(fp + 6, (INT, 0))
        m.setR(0x15, (INT, t))
        return
    if 'pk_load_off' not in pimf.INJECTED:
        m.setM(fp + 6, (INT, q))
    m.setR(0x15, (INT, (t - q) & M32))


RP_TAG = 2                  # 42ec writes rp := {02, end - 1} (OBSERVED, F4 fifteenth milestone)


def _ring_done(m, end):
    """42e3-42f3: the packet read to `end`: rp := {02, end - 1} (42ec);
    the ring empty (42ed), so wp := rpkbb, rp := rpkbb - 1, pstr bit 20
    cleared, R01 := 0 (42ee-42f2).  F4 fifteenth milestone (OBSERVED,
    boot0 1878 / boot/0 1805, the seven packets): with packets left
    (42ed -> 42f3) only rp moves, and pstr bit 20 stays set, so the arm's
    loop takes the next packet.  Injection 'pk_ring_more_off' (the old
    raise)"""
    if m.M(RPKBWP)[1] != end:
        if 'pk_ring_more_off' in pimf.INJECTED:
            raise Unreached('the packet arm: the ring not empty after a packet (42ed), not run')
        m.setM(RPKBRP, (RP_TAG, (end - 1) & M32))
        return
    b = m.M(RPKBB_C)[1]
    m.setM(RPKBWP, (INT, b))
    m.setM(RPKBRP, (INT, (b - 1) & M32))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] & ~PSTR_PACKET)
    m.setR(1, (INT, 0))


def _import_entry(m, a, what):
    """1f5e-1f6f: the import entry of the packet's key (cells 3-6) gets the
    weight sent (cells 7-a) and one child (1f6d / 1f6f) -> e (its address)"""
    key, wtc = _pk_word(m, a + 3), _pk_word(m, a + 7)
    b = (m.M(BIHTB)[1] + (import_hash(key) & m.M(BIHMSK)[1])) & M32
    ent = m.M(b)
    if ent[0] != REF or m.M(ent[1])[1] != key:
        raise Unreached('%s: the import chain at %08x (%s) not run' % (what, b, fmt(ent)))
    e = ent[1]
    m.setM(e + 2, (INT, m.M(e + 2)[1] + 1))
    if 'pk_wtc_off' not in pimf.INJECTED:
        old = m.M(e + 1)[1]
        if old + wtc > M32 and 'import_weight_carry_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 170548717, a
            # %supply_resource whose weight 01000000 on the entry's ff000001
            # carries out of 1f6d): 1f70 in place of 1f6f (the sum is not
            # written), then 4256 / 4257 -> 4272-4282: the entry keeps the
            # packet's weight and the old one goes back to the key's owner,
            # %return_WTC.  INFERENCE (one case).  Injection
            # 'import_weight_carry_off' (the sum modulo 2^32)
            _return_wtc(m, e, key, old, what)
            m.setM(e + 1, (INT, wtc))
        else:
            m.setM(e + 1, (INT, (old + wtc) & M32))
    return e


def _return_wtc(m, e, key, weight, what):
    """%return_WTC (type 10h, VPIM _NW_RETURN_WTC 16, HELD-SOURCE for the
    name; 4272-4282): 13 cells 100, the PE, 10, the key's four bytes, the
    weight's four, 0, 180, to the key's PE, here the own ring.  4272 / 4282
    leave the entry's address in cells 1 and 2 of the free goal record on
    R1b's head (a scratch save, OBSERVED).  Another PE is not run"""
    pe = key >> 24
    if pe != m.M(PENO)[1]:
        raise Unreached('%s: %%return_WTC to another PE, not run' % what)
    rec = m.R(0x1b)[1]
    m.setM(rec + 1, (REF, e))
    m.setM(rec + 2, (REF, e))
    wp = m.M(RPKBWP)
    cells = [(INT, 0x100), (INT, pe), (INT, NW_RETURN_WTC)]
    cells += [(INT, key >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, weight >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, 0), (INT, PACKET_END)]
    for i, w in enumerate(cells):
        m.setM(wp[1] + i, w)
    m.setM(RPKBWP, (wp[0], wp[1] + len(cells)))
    m.setM(SEND_TARGET, (INT, pe))
    m.setM(SEND_W10, m.w10)
    m.setM(SEND_PAIR, (INT, RPKBWP))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_PACKET)


def _pk_return_wtc(m, a):
    """%return_WTC (4810 -> 485a): the export entry of the id (betb + id)
    gets the weight back, a 64-bit pair (4241 the low word, 4242 the carry
    into the high one); then 485c -> 14d8-14e0, the shoen's own export
    weight tested: not zero, return (zero, 14e2 -> 14a1, the termination:
    raised).  OBSERVED at ipl:boot/0 170548717.  Injection
    'pk_return_wtc_off' (the packet type not run)"""
    if 'pk_return_wtc_off' in pimf.INJECTED:
        raise Unreached('the packet arm: type 10 (4810), not run')
    sid = _pk_word(m, a + 3)
    if sid >> 24 != m.M(PENO)[1]:
        raise Unreached('%return_WTC: an id of another PE, not run')
    x = (m.M(BETB_C)[1] + (sid & 0xffffff)) & M32
    if m.M(x)[0] != SHREC or m.M(m.M(x)[1]) != (INT, sid):
        raise Unreached('%%return_WTC: the export entry %s, not run' % fmt(m.M(x)))
    lo = m.M(x + 1)[1] + _pk_word(m, a + 7)
    m.setM(x + 1, (INT, lo & M32))
    if lo > M32:
        m.setM(x + 2, (INT, (m.M(x + 2)[1] + 1) & M32))
    if not lo & M32:
        raise Unreached('%return_WTC: the low weight zero (14e0), not run')
    _ring_done(m, a + PK_LEN[NW_RETURN_WTC])


def packet_cell1(m, target, ident):
    """a sent packet's cell 1 (4693's send, 46e6): the target PE word, as
    written to (10 : 2c) at 469b.  OBSERVED equal at four sends; why
    (46e6 writing MDR2 as 46bd left it, 46e5's MDR2 load landing after the
    write) is INFERENCE.  F4 fourteenth milestone (the four sends: start_shoen boot0 1797 {0, 0}, the packet arm's reply 1800
    {1, 0}, add_shoen_resource 1875's %supply_resource {0, 0} and its
    parent request {1, 0}); every send before had ident 0, where the old
    reading (the ident) agreed.  Injection 'ss_packet_ident_old' (cell 1 :=
    the ident, cells 3-6 nil)"""
    if 'ss_packet_ident_old' in pimf.INJECTED:
        return ident
    return target


def _send_request(m, kid, ty=None, w10=None):
    """%request_resource (type 11, 13 cells) to the shoen kid's PE, here the
    own ring (4693-4745: 100, kid, 11, kid's four bytes, the weight 0, 0,
    180; the send cells (10 : 2c / 2e / 2f); pstr bit 20)"""
    if kid[1] >> 24 != m.M(PENO)[1]:
        raise Unreached('%%request_resource to another PE (469e), not run')
    wp = m.M(RPKBWP)
    p = wp[1]
    cells = [(INT, 0x100), packet_cell1(m, (kid[0], kid[1] >> 24), kid),
             (INT, NW_REQUEST_RESOURCE if ty is None else ty)]
    cells += [(kid[0], kid[1] >> s & 255) for s in (24, 16, 8, 0)]
    cells += [(INT, 0)] * 4 + [(INT, 0), (INT, PACKET_END)]
    for i, w in enumerate(cells):
        m.setM(p + i, w)
    m.setM(RPKBWP, (wp[0], p + len(cells)))
    m.setM(SEND_TARGET, (kid[0], kid[1] >> 24))
    m.setM(SEND_W10, m.w10 if w10 is None else w10)
    m.setM(SEND_PAIR, (INT, RPKBWP))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_PACKET)


def _pk_start(m, a):
    """%start (4803 -> 10cc): the import entry of the key (cells 3-6) gets
    the weight sent (cells 7-a) and one child (1f6d / 1f6f); its foster
    parent C, stopped (C + 1 = 104), is started with a resource request
    pending (20100), and %request_resource goes to the shoen's PE (here
    this one: the own ring, 4693-4745)"""
    e = _import_entry(m, a, '%start')
    c = m.M(e + 3)
    if c[0] != pimf.FPREC or m.M(c[1] + 1) != (INT, FP_STOPPED):
        raise Unreached('%%start: the foster parent %s state %s, not run' % (fmt(c), fmt(m.M(c[1] + 1))))
    c = c[1]
    _ring_done(m, a + len(START_PACKET))
    m.setM(c + 1, (INT, FP_STARTED_REQ))
    if m.M(c + 5) != (pimf.FPREC, c):
        raise Unreached('%%start: stopped goals at C + 5 (%s) to resume, not run' % fmt(m.M(c + 5)))
    kid = m.M(e)
    if kid[1] >> 24 != m.M(PENO)[1]:
        raise Unreached('%%start: %%request_resource to another PE (469e), not run')
    _send_request(m, kid, NW_REQUEST_RESOURCE if 'pk_req_type' not in pimf.INJECTED else NW_START)


def _pk_request_resource(m, a):
    """%request_resource (4811 -> 13bf): the shoen S of the export entry
    (betb + id); the sender's bit set in S + 8's PE bitmap (1568); then
    for the bit (134c-1389, prior): S + 9 := 0, S's resource (S + 12h /
    13h) exhausted, so S + 1 := 200, (10 : 35) := S, and resource_low (6)
    on the Report stream (1577-1593, 2c00: the tail variable unhooked),
    between a load and a save of the foster parent's counters"""
    sid = _pk_word(m, a + 3)
    if sid >> 24 != m.M(PENO)[1]:
        raise Unreached('%request_resource: an id of another PE, not run')
    x = m.M((m.M(BETB_C)[1] + (sid & 0xffffff)) & M32)
    if x[0] != SHREC or m.M(x[1]) != (INT, sid):
        raise Unreached('%%request_resource: the export entry %s, not run' % fmt(x))
    s = x[1]
    _ring_done(m, a + len(START_PACKET))
    pe = m.M(a + 1)[1] >> 24
    blk = m.M(s + 8)
    w = blk[1] + 1 + (pe >> 5)
    if 'pk_bitmap_off' not in pimf.INJECTED:
        m.setM(w, (INT, m.M(w)[1] | 1 << (pe & 31)))
    bits = [m.M(blk[1] + 1 + i)[1] for i in range(8)]
    if bits != [1] + [0] * 7:
        raise Unreached('%%request_resource: the PE bitmap %s, not run' % bits)
    fp = m.M(s + 4)
    if (m.M(s + 0x12)[1] or m.M(s + 0x13)[1]) and fp[0] == pimf.FPREC:
        # F4 thirteenth milestone (boot0 1679's second packet, C's
        # re-request after %supply_resource): S was given resource by
        # add_shoen_resource, so its limit is not exhausted (15af): the
        # supply 134c-13a9 (_supply_pe), no resource_low.  OBSERVED with
        # S + 1 = 200 (the state the first request left)
        # Owner decision 18 run (OBSERVED, boot/0 2082): S + 1 = 0 takes
        # the same held path (134c-13a9; S + 1 is not read on it).
        # Injection 'rr_supply_s1_off' (only 200, the old check)
        s1_ok = (INT, SH_WAIT_RES) if 'rr_supply_s1_off' in pimf.INJECTED else None
        if m.M(s + 1) not in ((INT, SH_WAIT_RES), s1_ok or (INT, 0)) \
                or 'rr_supply_off' in pimf.INJECTED:
            raise Unreached('%%request_resource: S + 1 %s with resource left, not run'
                            % fmt(m.M(s + 1)))
        return _supply_pe(m, s, fp[1], m.w10, '%request_resource')
    if m.M(s + 1) != (INT, 0) or m.M(s + 0x12)[1] or m.M(s + 0x13)[1] or fp[0] != pimf.FPREC:
        raise Unreached('%request_resource: the shoen state / resource, not run')
    m.setM(s + 9, (INT, 0))
    m.setM(s + 1, (INT, SH_WAIT_RES))
    m.setM(RES_PEND, (SHREC, s))
    rep = m.M(s + 7)
    if rep[0] != REF or m.M(rep[1]) != (UNDF, 0):
        raise Unreached('%%request_resource: the Report tail %s, not run' % fmt(rep))
    v1 = m.pop1()
    c = m.pop2()
    m.setM(c, (INT, REPORT_RESOURCE_LOW if 'pk_report_started' not in pimf.INJECTED
               else REPORT_STARTED))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    fp_load(m, fp[1])
    m.setM(rep[1], (pimf.LIST, c))
    fp_save(m, fp[1])
    m.setR(2, (blk[0], blk[1] + 2))     # 136b: W02 := MAR2, the scan's next word (OBSERVED)


# -- the FEP's SCSI reply (F4 sixteenth milestone, 2026-12-11; ref/pu/
# readme/f4.md "sixteenth milestone").  OBSERVED on the held words at ONE
# instance (ipl:boot/0 2216's idle, decision 19's execute-self at 202,
# decision 20's OURS wake, the TEST UNIT READY reply of decision 13: OURS
# bytes in the frame [100, PE 00, 1d, phase, byte, 00, 180]; the phase
# numbers HELD-SOURCE pimscsi##pseudo_scsi_macro, status 3, message_in 7):
# one proceed of 590 words, the network receive 46eb-4706 then the packet
# arm with type 1d (4800 + 1d -> 6400) twice.  Every other phase, byte,
# record state or queue raises Unreached.
NW_SCSI = 0x1d
SCSI_STATUS, SCSI_MESSAGE_IN = 3, 7
SCSI_DATA_IN = 1           # 6409 -> 6410 (F4 twentieth milestone)
SCSI_BUF = 0x1c            # [rec + 1ch ..]: the data words (644d; scsi.DATA_AT)
DATA_IN_RUN = (16, 1700, 7956)    # the data_in lengths run on the held words (bytes; 1700: F4 twenty-first, getb; 7956: twenty-second, boot/0 66893)
SCSI_RP_TAG = 3             # the byte reader's '++ sr' leaves rp {03, end - 1} (42ec, OBSERVED)
SCSI_DONE = 0xa000005c      # (10 : 5c) the commands sent (pimf scsi.DONE_LIST)
SCSI_FREE = 0xa000005d      # (10 : 5d) the command-record pool (scsi.CMD_LIST)
SCSI_GONE = 0xa0000058      # (10 : 58 / 59) the commands disconnected
SCSI_QUIET = (0xa0000050, 0xa0000056, 0xa0000057)   # read by 622c-6234 / 62b9-62c4: {ATOMo, 0} only run
NET_NCAB = 0xa1             # [a1] pmp_ncab: the network entries, PE n's at [a1] + 4n (46f3-46f6)


def network_receive(m):
    """46eb-4706 (proceed 201's 21d7-21dc with pstr bit 19): the network
    entry E ([a1] + 4: start, limit, wp, rp at E .. E + 3) copied cell by
    cell from rp to wp into the receive ring at rpkbwp (46fd-46fe); rpkbwp
    := past the copy (4700); E's wp and rp := E's start (4701-4704); pstr
    bit 19 cleared and bit 20 set (4704-4706); R03 := 0 (46fa's count, run
    down).  OBSERVED with the ring empty (rp = rpkbb - 1, wp = rpkbb) and
    room (46fa -> 4707-470a); every other ring state raises.  The names
    (rpkbl, rpkbb, rpkbwp, pmp_ncab) HELD (u3e_packet); 46eb-4706's
    readings are u3e_packet's PACKET_* (INFERENCE, word-scoped)"""
    if 'net_receive_off' in pimf.INJECTED:
        raise Unreached('proceed: pstr %08x, an event arm of 21d8-21ed not run' % m.s.w1f[1])
    e = (m.M(NET_NCAB)[1] + 4 * m.M(PENO)[1]) & M32       # 46f3-46f6
    start, wp, rp = m.M(e)[1], m.M(e + 2)[1], m.M(e + 3)[1]
    b = m.M(RPKBB_C)[1]
    if m.M(RPKBWP) != (INT, b) or m.M(RPKBRP) != (INT, (b - 1) & M32) or not rp < wp \
            or wp - rp > 0x7fff:
        raise Unreached('the network receive: ring wp %s rp %s, entry rp %08x wp %08x, not run'
                        % (fmt(m.M(RPKBWP)), fmt(m.M(RPKBRP)), rp, wp))
    n = wp - rp
    for i in range(n):
        m.setM(b + i, m.M(rp + i))
    m.setM(RPKBWP, (INT, b + n))
    m.setM(e + 2, (INT, start))
    m.setM(e + 3, (INT, start))
    m.s.w1f = (m.s.w1f[0], (m.s.w1f[1] & ~(1 << 19)) | PSTR_PACKET)
    m.setR(3, (INT, 0))


def network_event_arm(m):
    """proceed (cell 201) with pstr = bit 19 alone and the slit event: the
    packet arm's entry (216c-2172, 21d4-21d6), the receive (21d7-21dc,
    46eb-4706), then the arm's body as with bit 20 (21dd-21f7 on)"""
    g = m.R(0x10)
    r1b = m.R(0x1b)
    top = m.R(0x14)
    fp = m.R(0x13)
    if top[0] != pimf.HOOK or fp[0] != pimf.FPREC or m.M(top[1] + 14) != fp:
        raise Unreached('proceed: the network arm with R14 %s, R13 %s, not run' % (fmt(top), fmt(fp)))
    network_receive(m)
    arm_check(m)
    m.setM(g[1], (pimf.VECT0x, r1b[1]))
    crr = m.R(0x15)
    m.setR(0x15, (pimf.GOAL, (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] - 1))
    if 'w10_arm_top12' in pimf.INJECTED:
        # F4 twenty-sixth milestone: the old reading 'W10 := [R14 + 12]
        # (2172)' is contradicted at ipl:boot/0 9501581 (2172 'R16 <- XR -
        # YR; MDR1 <- [MAR1++]' (mekbn) writes MDR1, not W10; the held
        # send's (10 : 2e) is W10 as switch_on_non_list left it).  W10 is
        # carried (Machine.w10).  Injection 'w10_arm_top12' (the old one)
        m.w10 = m.M(top[1] + 12)
    return _arm_body(m, g, top, fp)


PSTR_ALARM = 1 << 23


def alarm_event_arm(m):
    """proceed (cell 201) with pstr = bit 23 alone and the slit event (F4
    thirty-third milestone, OBSERVED ipl:boot/0 199288014, HELD 144 words
    216c-2172 21d4-21d9 21e0 21e6 21ed-21f0 2a29-2a32 4d1a .. 21f1-21fe ..;
    the contract: VPIM f_WakeupGoalByAlarmClock, HELD-SOURCE): the alarm
    went off.  Entry as network_event_arm's; bit 23 cleared; (10 : 47)'s
    variable taken ((10 : 47) := []) and bound to the timer now, 0 - [3a],
    its one hooked goal pushed at its priority; then the arm's body and
    exit.  The bit and the slit event are the harness's (f4_count.
    fire_alarm, OURS).  No alarm variable (2a33), one not hooked, or more
    than one goal on it are NOT run.  Injection 'alarm_arm_off'"""
    if 'alarm_arm_off' in pimf.INJECTED:
        raise Unreached('proceed: pstr %08x, an event arm of 21d8-21ed not run' % m.s.w1f[1])
    g, r1b, top, fp = m.R(0x10), m.R(0x1b), m.R(0x14), m.R(0x13)
    if top[0] != pimf.HOOK or fp[0] != pimf.FPREC or m.M(top[1] + 14) != fp:
        raise Unreached('proceed: the alarm arm with R14 %s, R13 %s, not run' % (fmt(top), fmt(fp)))
    v = m.M(ALARM_VAR)
    w = m.M(v[1]) if v[0] == REF else None
    if w is None or w[0] != pimf.HOOK or m.M(w[1] + 15) != pimf.NIL:
        raise Unreached('proceed: the alarm arm with (10 : 47) %s holding %s, not run' % (fmt(v), fmt(w)))
    m.setM(g[1], (pimf.VECT0x, r1b[1]))
    crr = m.R(0x15)
    m.setR(0x15, (pimf.GOAL, (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] - 1))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] & ~PSTR_ALARM)
    m.setM(ALARM_VAR, pimf.NIL)
    m.setM(v[1], (INT, -m.M(TIMER_CELLS[1])[1] & M32))
    m.w10 = (INT, ALARM_VAR)
    m.setR(0xe, m.M(v[1]))               # 2a30's R0e, the time (HELD-derived scratch)
    _push_prio(m, w[1])
    return _arm_body(m, g, top, fp)


def _scsi_ring_done(m, a, n=7):
    """42e2-42f3 for an n-cell SCSI packet (seven but a data_in): the end
    mark at a + n - 1 (42e7-42e8: R0c = 180), then _ring_done with rp's
    tag 03"""
    if m.M(a + n - 1) != (INT, PACKET_END):
        raise Unreached('the SCSI reply: no end mark at %08x (42e8), not run' % (a + n - 1))
    end = a + n
    if m.M(RPKBWP)[1] != end:
        m.setM(RPKBRP, (SCSI_RP_TAG, (end - 1) & M32))
        return
    _ring_done(m, end)


def _pk_scsi(m, a):
    """type 1d (4800 + 1d -> 6400): the FEP's reply to the command at the
    head of (10 : 5c) (65e4-65e7).  The phase (a + 3) by 6402-6404's
    dispatch (6408-640f: 1 data_in, 3 status, 7 message_in; the rest trap):
      status (659c-65a3): [rec + 12h] := the byte; [rec + 14h] bit 2
        (state 'status awaited', INFERENCE) cleared (65a0-65a3);
      message_in 0, COMMAND COMPLETE (65a4-65b0 -> 65c7): the record off
        (10 : 5c) (65ee-65f4); [rec + 14h] bit 3 cleared (65c9-65cd); with
        [rec + 0bh] 0 (6611-6618) the three goals the command made
        (scsi.fep_command: [rec + 4 .. 6], code 210) get their A0 and are
        resumed at their priority (6380-639d, 4d1a): rec + 4 := [rec + 7],
        rec + 6 := {INTo, [rec + 12h] | [rec + 13h] << 16 | [rec + 14h] <<
        8}, rec + 5 := [rec + 10h], in that order; the record cleared (33
        cells, 6625-6627) and pushed on the pool (10 : 5d) (6214-621d);
        (10 : 50), (10 : 56), (10 : 57) read ({ATOMo, 0}: nothing waits).
    Only status GOOD... checked for the shapes run: [rec + 0eh] 0, [rec +
    0bh] 0, the goals' priority = [rec + 8]."""
    phase, byte = m.M(a + 3)[1], m.M(a + 4)[1]
    if m.M(a + 1)[1] == 0xff:
        raise Unreached('the SCSI reply: destination ff (41f1 -> 6c20, the trap), not run')
    if phase == SCSI_MESSAGE_IN and byte & 0x80 and 'scsi_identify_off' not in pimf.INJECTED:
        return _scsi_identify(m, a, byte)
    head = m.M(SCSI_DONE)
    if head[0] & ~1 != pimf.ATOM or not head[1]:
        raise Unreached('the SCSI reply: (10 : 5c) %s, no command sent' % fmt(head))
    rec = head[1]
    st = m.M(rec + 0x14)
    if phase == SCSI_DATA_IN and 'scsi_data_in_off' not in pimf.INJECTED:
        return _scsi_data_in(m, a, rec)
    if phase == SCSI_STATUS:
        if not st[1] & 4 or 'scsi_status_off' in pimf.INJECTED:
            raise Unreached('the SCSI reply: status with [rec + 14] %s, not run' % fmt(st))
        _scsi_ring_done(m, a)
        m.setM(rec + 0x12, (INT, byte))
        m.setM(rec + 0x14, (st[0], st[1] ^ 4))
        return
    if phase == SCSI_MESSAGE_IN and byte == 4 and 'scsi_disconnect_off' not in pimf.INJECTED:
        return _scsi_disconnect(m, a)
    if phase != SCSI_MESSAGE_IN or byte != 0 or 'scsi_complete_off' in pimf.INJECTED:
        raise Unreached('the SCSI reply: phase %d byte %02x (6408-640f, 65b0), not run' % (phase, byte))
    # [rec + 0eh], the Direction: 0 (TUR) and, since the nineteenth
    # milestone, 1 (the WRITE: its data sent with the command, [rec + 10h]
    # the bytes) run; 2 (data in) NOT.  Injection 'scsi_complete_dir1_off'
    dirs = ((INT, 0),) if 'scsi_complete_dir1_off' in pimf.INJECTED else ((INT, 0), (INT, 1))
    if 'scsi_complete_dir2_off' not in pimf.INJECTED:
        dirs += ((INT, 2),)
    if not st[1] & 8 or st[1] & 4 or m.M(rec + 0xb) != (INT, 0) or m.M(rec + 0xe) not in dirs:
        raise Unreached('the SCSI reply: COMMAND COMPLETE with [rec + 14] %s, [rec + b] %s,'
                        ' [rec + e] %s, not run' % (fmt(st), fmt(m.M(rec + 0xb)), fmt(m.M(rec + 0xe))))
    goals = [m.M(rec + k) for k in (4, 6, 5)]
    for gw in goals:
        if gw[0] != pimf.HOOK or m.M(gw[1] + 13) != m.M(rec + 8):
            raise Unreached('the SCSI reply: a goal %s at the record, not run' % fmt(gw))
    waiting = _scsi_waiting(m)
    if m.M(SCSI_QUIET[0]) != (pimf.ATOM, 0):
        raise Unreached('the SCSI reply: (10 : 50) %s, not run' % fmt(m.M(SCSI_QUIET[0])))
    if m.M(rec + 0xe) == (INT, 2):
        _data_in_check(m, rec)
    _scsi_ring_done(m, a)
    m.setM(SCSI_DONE, m.M(rec))
    m.setM(rec + 0x14, (st[0], st[1] ^ 8))
    if m.M(rec + 0xe) == (INT, 2) and 'scsi_complete_copy_off' not in pimf.INJECTED:
        # F4 twentieth milestone (OBSERVED, the READ's completion, 6380-
        # 6384 -> 639e-63aa (f4_count 'di_jr' 63a7, 'di_dispatch' 63aa: the
        # Data's byte position & 3, 0) -> 63ac -> 63b0 -> the loop 63d6 /
        # 63d7 ('di_s2imm': YR := EM3 = 3; CNDF 7 EM1 0d lc_zero, lc =
        # words - 1) -> 63d8 / 63d9 ('di_rem_jr' / 'di_rem_dispatch': the
        # bytes & 3, 0) -> 63dc -> 6385): the words received copied from
        # the record's buffer [rec + 1ch ..] into the Data string's body
        # [Data + 1 ..], before the goals get their values.  Injection
        # 'scsi_complete_copy_off'
        data, nb = m.M(rec + 7), m.M(rec + 0x10)[1]
        for k in range(nb >> 2):
            m.setM(data[1] + 1 + k, m.M(rec + SCSI_BUF + k))
        if nb & 3:          # 63dd-63ee, the tail's bytes over the cell's top
            c, low = data[1] + 1 + (nb >> 2), M32 >> 8 * (nb & 3)
            m.setM(c, (INT, m.M(rec + SCSI_BUF + (nb >> 2))[1] & ~low | m.M(c)[1] & low))
    r12, r13, r14 = (m.M(rec + k)[1] for k in (0x12, 0x13, 0x14))
    vals = [m.M(rec + 7), (INT, (r12 | r13 << 16 | r14 << 8) & M32), m.M(rec + 0x10)]
    if 'scsi_goal_order' in pimf.INJECTED:
        vals = [vals[0], vals[2], vals[1]]
    for gw, v in zip(goals, vals):
        m.setM(gw[1] + 1, v)
        _push_prio(m, gw[1])
    for i in range(0x21):       # 6625-6627: W03 from 20 down to 0, 33 cells
        m.setM(rec + i, (INT, 0))
    if 'scsi_pool_off' not in pimf.INJECTED:
        m.setM(rec, m.M(SCSI_FREE))
        m.setM(SCSI_FREE, (INT, rec))
    if waiting is not None:
        _scsi_send_next(m, waiting)


def _scsi_waiting(m):
    """the one record waiting on (10 : 56), or None (62b9-62c4)"""
    waiting = None
    if m.M(SCSI_QUIET[1])[0] == pimf.ATOMx and 'scsi_next_off' not in pimf.INJECTED:
        # F4 nineteenth milestone (OBSERVED, ipl:boot/0's second reply, the
        # WRITE completed with the READ waiting, HELD 598 words: 6620 ->
        # 62b9-62c8, 6621-6623 (f4_count 'fep_next_cnd') -> 60b6 ..
        # 6017): one record waiting on (10 : 56), its [rec] {ATOM, 0} (the
        # last): taken off ((10 : 56) := [rec], (10 : 57) := [rec + 1], the
        # queue's head cell) and sent (scsi.fep_send).  Longer queues NOT
        # run.  Injection 'scsi_next_off' (the old raise)
        waiting = m.M(SCSI_QUIET[1])[1]
        if m.M(waiting) != (pimf.ATOM, 0) or m.M(SCSI_QUIET[2]) != (pimf.ATOMx, waiting):
            raise Unreached('the SCSI reply: more than one command waiting on (10 : 56), not run')
    elif any(m.M(c) != (pimf.ATOM, 0) for c in SCSI_QUIET[1:]):
        raise Unreached('the SCSI reply: a command waiting (10 : 56 / 57), not run')
    return waiting


def _scsi_send_next(m, waiting):
    """(10 : 56)'s record taken off and sent (6621-6623 / 65d6-65d8, 60b6 ..)"""
    import scsi
    m.setM(SCSI_QUIET[1], m.M(waiting))
    if 'scsi_deq_last_off' in pimf.INJECTED:
        m.setM(SCSI_QUIET[2], m.M(waiting + 1))
    else:
        # F4 twentieth milestone, a FINDING on the nineteenth: the
        # record was the only one (tail = head), so 62c4's own CNDF 5
        # (f4_count 'fep_deq_cnd', J1_CNDF_WORDS) forms COND for 62c5's
        # 'goto 62c9 if cond', and 62c9-62cb empty the queue: (10 : 57)
        # := {ATOM, 0} too, not [rec + 1] (the head cell, {INT, 56}),
        # which the next empty test 6621 / 6622 took for a record and
        # trapped at 665f.  OBSERVED on the held words (the READ's
        # completion).  Injection 'scsi_deq_last_off' (the old write)
        m.setM(SCSI_QUIET[2], (pimf.ATOM, 0))
    scsi.fep_send(m, waiting)
    # F4 thirty-second milestone (OBSERVED ipl:boot/0 90964564, the
    # first such send after new_module left R0e = R1a: HELD .. 6621-6623
    # 60b6 65f5 .. 65fe 65ff 60b7 .. 6606-660d 60b9 ..): 65ff and 660d
    # (DSTF e, no source) write R0e := {INT, 0}, as scsi_command's own
    # send does (scsi.py).  INFERENCE (mekbn, one case).  Injection
    # 'scsi_wait_r0e_off'
    if 'scsi_wait_r0e_off' not in pimf.INJECTED:
        m.setR(0xe, (INT, 0))


def _scsi_disconnect(m, a):
    """message_in 04, DISCONNECT (F4 thirty-third milestone, OBSERVED ipl:boot/0
    199289583, HELD 65a4-65aa 65b4 65d2-65d8 ..; the contract: VPIM
    f_scsi_intr_*'s disconnect, HELD-SOURCE): the connected record off (10 :
    5c) (65ee-65f4) onto the list of the disconnected (10 : 58 / 59) (6245-
    624e: [rec] := {ATOM, 0}, [rec + 1] := the list's head cell), then the
    command waiting on (10 : 56), if any, sent (62b9-62c8, 65d8 -> 60b6).
    Run: the list empty before.  Injection 'scsi_disconnect_off'"""
    rec = m.M(SCSI_DONE)[1]
    if m.M(SCSI_GONE) != (pimf.ATOM, 0) or m.M(rec) != (pimf.ATOM, 0):
        raise Unreached('the SCSI reply: DISCONNECT with (10 : 58) %s, not run' % fmt(m.M(SCSI_GONE)))
    waiting = _scsi_waiting(m)
    if waiting is None:
        raise Unreached('the SCSI reply: DISCONNECT with no command waiting (65d9), not run')
    _scsi_ring_done(m, a)
    m.setM(SCSI_DONE, (pimf.ATOM, 0))
    m.setM(SCSI_GONE, (pimf.ATOMx, rec))
    m.setM(rec + 1, (INT, SCSI_GONE))
    m.setM(SCSI_GONE + 1, (pimf.ATOMx, rec))
    _scsi_send_next(m, waiting)


def _scsi_identify(m, a, byte):
    """message_in 80 or more, IDENTIFY (the same milestone, OBSERVED
    199289696, HELD 65a7 65bd-65c6 6272-6283 ..): the record of the target
    (bits 5-3) and LUN (the low bits; 65c1 keeps two, INFERENCE) found on
    the disconnected list (its [rec + 9], [rec + 0ah]), taken off and
    connected again on (10 : 5c).  Run: the list's only record.  Injection
    'scsi_identify_off'"""
    gone = m.M(SCSI_GONE)
    if gone[0] != pimf.ATOMx or m.M(gone[1]) != (pimf.ATOM, 0) \
            or m.M(gone[1] + 9) != (INT, byte >> 3 & 7) or m.M(gone[1] + 10) != (INT, byte & 3) \
            or m.M(SCSI_DONE) != (pimf.ATOM, 0):
        raise Unreached('the SCSI reply: IDENTIFY %02x with (10 : 58) %s, not run' % (byte, fmt(gone)))
    _scsi_ring_done(m, a)
    m.setM(SCSI_GONE, (pimf.ATOM, 0))
    m.setM(SCSI_GONE + 1, (pimf.ATOM, 0))
    m.setM(SCSI_DONE, (pimf.ATOMx, gone[1]))


def _data_in_check(m, rec):
    """the Direction 2 completion's shapes the held words ran (639e-63dc):
    DataPos 0, a whole number of words received, Data an 8-bit string
    holding them; else not run"""
    from vector import string_parts
    data, nb = m.M(rec + 7), m.M(rec + 0x10)
    if m.M(rec + 0xf) != (INT, 0) or nb[0] != INT or nb[1] & 3 and 'di_tail_off' in pimf.INJECTED or \
            data[0] != pimf.STRG or string_parts(m, data)[0] != 8 or \
            string_parts(m, data)[1] < nb[1]:
        raise Unreached('the SCSI reply: COMMAND COMPLETE on data in, Data %s, DataPos %s, '
                        '%s bytes received: the alignment arms 63ac-63af / 63dc-63df other than'
                        ' the first, not run' % (fmt(data), fmt(m.M(rec + 0xf)), fmt(nb)))


def _scsi_data_in(m, a, rec):
    """type 1d phase 1, data_in (6409 -> 6410 .. 6596, OBSERVED on the
    READ's reply, F4 twentieth milestone; owner decision 30's layout
    [offset, length, one word a cell], OURS): 6410 -> 65da the record at
    the head of (10 : 5c); 6411-641f the offset (a + 4) and length (a +
    5); 6427-6429 ('di_jr' / 'di_dispatch') the record's byte position
    [rec + 10h] & 3 -> 6440; 6444-6446 the packet's offset & 3 -> 6448;
    the word loop 644c / 644d copies the words to [rec + 1ch + position /
    4 ..]; 6506-6528 ('di_jr' 6524 / 'di_dispatch' 6526) -> 6596-659b:
    [rec + 10h] += length; the ring done (42e2-42f3).  Only the shape run
    is taken: offset 0, position 0, 16 bytes (DATA_IN_RUN); longer or
    other lengths (the getb replies) are NOT run: lengths 17-19 take
    6529-652b, and other offsets 6449-644b, which stop at the shift_left
    words 6450 / 6457 / 645e (SYNTHETIC, f4_count --data-in-offsets).
    (The record's 33 cells cleared at 6625-6627 are not its size: the
    WRITE's 18 Data words sat at rec + 1ch.)"""
    if m.M(rec + 0xe) != (INT, 2) or not m.M(rec + 0x14)[1] & 8:
        raise Unreached('the SCSI reply: data_in for a command of Direction %s, [rec + 14] %s,'
                        ' not run' % (fmt(m.M(rec + 0xe)), fmt(m.M(rec + 0x14))))
    off, ln = m.M(a + 4)[1], m.M(a + 5)[1]
    pos = m.M(rec + 0x10)[1]
    nw = (off + ln + 3) >> 2
    # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 13183004, length
    # 3768): a length not run by itself whose low two bits are 0 takes the
    # arm the run lengths (16, 1700, 7956, all whole words) take: 6528's
    # dispatch on length & 3 = 0.  INFERENCE (a rule, checked on 3768,
    # which it was not fitted on).  Injection 'di_len_rule_off' (only the
    # listed lengths)
    # (F4 thirty-third milestone, OBSERVED ipl:boot/0 199279706, length 5:
    # the last partial word's bytes over the top of the record's cell,
    # 6529-6530, 6531-6535, 6536-653a by length & 3.  Injection
    # 'di_tail_off' (the old raise))
    whole = (ln & 3 == 0 or 'di_tail_off' not in pimf.INJECTED) \
        and 'di_len_rule_off' not in pimf.INJECTED
    if off or pos or not (ln in DATA_IN_RUN or whole) or ln > m.M(rec + 0xd)[1]:
        raise Unreached('the SCSI reply: data_in offset %d length %d at position %d (the'
                        ' arms past 6440 / 6448 / 6528 other than the first), not run'
                        % (off, ln, pos))
    for k in range(nw):
        w = m.M(a + 6 + k)[1]
        if k == nw - 1 and ln & 3:
            low = M32 >> 8 * (ln & 3)
            w = w & ~low | m.M(rec + SCSI_BUF + k)[1] & low
        m.setM(rec + SCSI_BUF + k, (INT, w))
    if 'scsi_data_in_count_off' not in pimf.INJECTED:
        m.setM(rec + 0x10, (INT, pos + ln))
    _scsi_ring_done(m, a, 8 + nw)


PK_HANDLERS = {NW_START: _pk_start, NW_REQUEST_RESOURCE: _pk_request_resource, NW_SCSI: _pk_scsi}
PK_LEN = {NW_START: 13, NW_REQUEST_RESOURCE: 13, NW_SCSI: 7}     # cells, 100 .. 180 (OBSERVED)


def pk_len(m, a, ty, default=13):
    """the cells of the packet at a, 100 .. 180: PK_LEN by type, except a
    SCSI data_in (type 1d, phase 1): [100, PE, 1d, 1, offset, length, the
    words, tail, 180], 8 + ((offset + length + 3) >> 2) cells (decision
    30's layout, OURS; the send side's data packet's frame)"""
    if ty == NW_SCSI and m.M(a + 3) == (INT, SCSI_DATA_IN):
        off, ln = m.M(a + 4), m.M(a + 5)
        if off is None or ln is None:
            return 0
        return 8 + ((off[1] + ln[1] + 3) >> 2)
    return PK_LEN.get(ty, default)


def packet_event_arm(m):
    """proceed (cell 201) with pstr = bit 20 alone and the slit event
    (21d7-21f7, 4820-4848, 21f8-2224): R10's record back on R1b, crr - 1,
    R16 - 1 (216c-2172; W10 := the next goal's code, 2172); the counters
    saved into R13's record (21f4 -> 130b); each packet of the ring through
    the type dispatch 4848 ((10 : 9) + 1 each, 4837); then the slit event
    cleared and R14's top dispatched under R13 again, its counters loaded
    (2250-2279 -> 1312)"""
    if 'pk_arm_off' in pimf.INJECTED:
        raise Unreached('proceed: pstr %08x, an event arm of 21d8-21ed not run' % m.s.w1f[1])
    g = m.R(0x10)
    r1b = m.R(0x1b)
    top = m.R(0x14)
    fp = m.R(0x13)
    arm_check(m)
    m.setM(g[1], (pimf.VECT0x, r1b[1]))
    crr = m.R(0x15)
    m.setR(0x15, (pimf.GOAL, (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] - 1))
    if 'w10_arm_top12' in pimf.INJECTED:
        # F4 twenty-sixth milestone: the old reading 'W10 := [R14 + 12]
        # (2172)' is contradicted at ipl:boot/0 9501581 (2172 'R16 <- XR -
        # YR; MDR1 <- [MAR1++]' (mekbn) writes MDR1, not W10; the held
        # send's (10 : 2e) is W10 as switch_on_non_list left it).  W10 is
        # carried (Machine.w10).  Injection 'w10_arm_top12' (the old one)
        m.w10 = m.M(top[1] + 12)
    return _arm_body(m, g, top, fp)


ECR_10 = 0x10              # the Extended Control Register cell 10 (219d-219e; f4_count ECR10_VALUE)
FP_REQ_BIT = 0x20000       # [C + 1] bit 17: a resource request sent (104d-104e, 1058)
SHOEN_LOCAL_TAG = 3        # [C]'s tag on 1051 / 1052's arm 1058 (OBSERVED; the other, 1053-1057 -> 1599, NOT run)


def runout_fp(m, c2):
    """the run-out dispatch's foster parent from the goal's cell 14 (F4
    thirty-first milestone, OBSERVED ipl:boot/0 35408447, HELD .. 2213-2215
    2250 2251 2252-2256 2257 2258 2263 2264 2268-2279 1312 .. 2216-2224):
    a goal a body built-in suspended from heap code holds {VECT3o, b} in
    cell 14, b = {the foster parent then, MOD, pc - m} (HELD 4e8b-4ede,
    bodies.body_builtin_suspend; here set_vector_element at e000196f,
    boot/0 35408367).  2251's tag branch reads the foster parent from [b]
    (2252-2256), as other_foster_parent does on the plain dispatch
    (fifteenth milestone).  Only R13 0 (the run-out's) and [b] an FPREC
    run.  Injection 'runout_fp_vect3o_off' (the cell taken as it is)"""
    if c2 is not None and c2[0] == pimf.VECT3o_TAG and 'runout_fp_vect3o_off' not in pimf.INJECTED:
        return m.M(c2[1])
    return c2


def runout_precheck(m):
    """called by proceed before 216c's push when crr runs out"""
    # F4 thirtieth milestone (ipl:boot/0 35408447): R14's goal (e001ba30,
    # its code {COD, 2d0}) holds in cell 14 not a foster parent but {VECT3o,
    # e012297c} (cells {FPREC, e00047f0}, {27, e0001457}, {INT, 518}
    # repeated), already on entry; the dispatch 2250-2279 reads it after
    # the packets.  F4 thirty-first milestone: the record is a
    # set_vector_element goal suspended from heap code (bodies.
    # body_builtin_suspend, HELD 4e8b-4ede, boot/0 35408367), and the held
    # dispatch reads its foster parent through the VECT3o (runout_fp).  A
    # cell 14 that is still no FPREC is refused here, before any write, so
    # such a stop leaves memory as the held words found it.  Injection
    # 'runout_fp_precheck_off' (refused at the dispatch, after the packets'
    # writes)
    top = m.R(0x14)
    if top[0] != pimf.HOOK:
        return
    c2 = runout_fp(m, m.M(top[1] + 14))
    if c2 is not None and (c2[0] != pimf.FPREC or (m.M(c2[1] + 1) or (None,))[0] != INT) \
            and 'runout_fp_precheck_off' not in pimf.INJECTED:
        raise Unreached('the run-out: the goal\'s foster parent %s (state %s), not run'
                        % (fmt(c2), fmt(m.M(c2[1] + 1))))


def crr_runout(m, g):
    """proceed (cell 201) with crr run out (F4 twenty-fourth milestone,
    owner decision 33; OBSERVED on the held words at ipl:boot/0 660895,
    620 words; INFERENCE, scoped to the shape run): 216c's push is done
    by the caller (R1b := {INTo, g}).  Then, in the held words' order:
      216d-216e  crr - 1 (its tag kept); R10 := R14 (to 217a);
      217a-217d  R14 not nil (217b), PMPF reset (217c), so 217d calls
                 219b: ECR cell 10's bit 0 (219e-219f) clear, 21a0
                 returns (set, 21a1 would set pstr bit 19: NOT run);
      2180-12ea  the charge (12e0): [R13 + 6] += crr, crr := 0;
      2182-2187  [R13 + 6] > 0 (2182 / 2184's arm 2191 NOT run), and if
                 it is at most [c3] (2186's sign clear) 104a: the
                 request bit 17 of [R13 + 1] set and %request_resource
                 sent to the shoen [[R13]] (1058 -> 1315, 4693-4745),
                 unless the bit was already set (104e's return, NOT run);
      2188-2190  R10 := R1b's top off it (3349); [R13 + 3] := R16 - 1;
                 R13 := 0; to 2209;
      2209-21d6  R10 back on R1b and off again (339f, 3349);
      21d7-21f7  the packet arm (pstr bit 20 from the send), 21f4's save
                 skipped (R13 0); the packets through 4848;
      21f8-2224  pstr clear, R10 onto R1b (2204, 339f), slit_check reset
                 (2208), and R14's top dispatched: its foster parent C is
                 not R13 (0), so 2250-2279 without a save: R13 := C, R16
                 := [C + 3] (1313), C's counters loaded (12ed-12f6, crr
                 refilled from [C + 6] against [c3]).
    The decision's dispatch and refill are the held proceed's own run-out
    arm: cell 201 stays the proceed (u3_goals.CELL_201).  Every other
    shape raises Unreached before any write past 216c.  Injections
    'runout_off' (the old stop), 'runout_no_request' (104a skipped),
    'runout_no_charge' (12e0 skipped), 'runout_r06' (decision 33's
    rival 2: R06 := the ECR value)"""
    if 'runout_off' in pimf.INJECTED:
        raise Unreached('proceed: crr ran out (217a)')
    top = m.R(0x14)
    fp = m.R(0x13)
    crr = m.R(0x15)
    if top[0] != pimf.HOOK:
        raise Unreached('proceed: crr ran out with R14 %s (217b\'s empty arm), not run' % fmt(top))
    if m.s.flags.get('PMPF'):
        raise Unreached('proceed: crr ran out with PMPF set (217c-217f, 21a2), not run')
    ecr = m.M(ECR_10)
    if ecr is None:
        raise Unreached('proceed: crr ran out, ECR cell 10 never written (219e)')
    if ecr[1] & 1:
        raise Unreached('proceed: crr ran out, ECR cell 10 bit 0 set (21a1: pstr bit 19), not run')
    if fp[0] != pimf.FPREC:
        raise Unreached('proceed: crr ran out under R13 %s, not run' % fmt(fp))
    c = fp[1]
    t = (m.M(c + 6)[1] + crr[1] - 1) & M32
    if 'runout_no_charge' in pimf.INJECTED:
        t = m.M(c + 6)[1]
    if sx32(t) <= 0:
        raise Unreached('proceed: crr ran out, [R13 + 6] %d after the charge (2184 -> 2191), not run'
                        % sx32(t))
    q = m.M(QUOTA_C)[1]
    req = sx32(q) - sx32(t) >= 0 and 'runout_no_request' not in pimf.INJECTED
    st = m.M(c + 1)
    if req:
        if st[1] & FP_REQ_BIT:
            raise Unreached('proceed: crr ran out, [R13 + 1] %s: a request already sent (104e), not run'
                            % fmt(st))
        sh = m.M(c)
        if sh is None or sh[0] != SHOEN_LOCAL_TAG:
            raise Unreached('proceed: crr ran out, [R13] %s (1052 -> 1053), not run' % fmt(sh))
        kid = m.M(sh[1])
        if kid is None or kid[1] >> 24 != m.M(PENO)[1]:
            raise Unreached('proceed: crr ran out, the shoen %s on another PE (469e), not run' % fmt(kid))
    if 'runout_no_charge' not in pimf.INJECTED:
        m.setM(c + 6, (INT, t))
    m.setR(0x15, (INT, 0))
    if 'runout_r0e_off' not in pimf.INJECTED:
        # F4 twenty-fifth milestone (OBSERVED ipl:boot/0 1274353, the first
        # run-out after new_module left R0e non-zero): 219d / 219f write
        # R0e, {INT, 0} on cell 10 = 1800 (the cell read at 219e); how the
        # value depends on the cell is NOT decided (one value run; R0e was
        # already 0 at 660895).  Injection 'runout_r0e_off'
        m.setR(0x0e, (INT, 0))
    if 'runout_r06' in pimf.INJECTED:
        # owner decision 33's rival (2): the run-out also sets R06 (f4.md
        # section 5 read 219b / 219d as 'R05 / R06'; they are EM immediates)
        m.setR(6, ecr)
    m.setR(0x10, top)
    if req:
        m.setM(c + 1, (st[0], st[1] | FP_REQ_BIT))
        _send_request(m, kid)
    m.setM(c + 3, (INT, (m.R(0x16)[1] - 1) & M32))
    m.setR(0x13, (INT, 0))
    m.setR(0x10, (INT, g))
    budget = False
    if m.s.w1f[1] & PSTR_PACKET:
        # the packets (21d7-21f7, 4820-4848), as _arm_body without its save
        n = 0
        while m.s.w1f[1] & PSTR_PACKET:
            a = (m.M(RPKBRP)[1] + 1) & M32
            ty = m.M(a + 2)[1]
            if m.M(a) != (INT, 0x100) or m.M(a + pk_len(m, a, ty) - 1) != (INT, PACKET_END):
                raise Unreached('the run-out\'s packet arm: a packet at %08x not framed, not run' % a)
            if (m.M(CELL9)[1] + 1) & 0xf == 0:
                if 'runout_budget_off' in pimf.INJECTED:
                    raise Unreached('the run-out\'s packet arm: the budget exit (4838), not run')
                # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 9501572):
                # the budget exit as in _arm_body (4833-4839: (10 : 9) + 1,
                # R01 := {ATOMo, rp + 1}, the packet left in the ring, pstr
                # and the slit event left set), then the run-out's own exit
                # below without 21f8's clear.  INFERENCE (_arm_body's
                # reading on the run-out's path).  Injections
                # 'runout_budget_off' (the old stop), 'runout_budget_clear'
                # (slit_check cleared as on the plain exit, not set)
                c9 = m.M(CELL9)
                m.setM(CELL9, (c9[0], c9[1] + 1))
                m.setR(1, (pimf.ATOM, a))
                budget = True
                break
            h = PK_HANDLERS.get(ty)
            if h is None or n > 15:
                raise Unreached('the run-out\'s packet arm: type %x (4800 + %x), not run' % (ty, ty))
            c9 = m.M(CELL9)
            m.setM(CELL9, (c9[0], c9[1] + 1))
            h(m, a)
            n += 1
    if m.s.w1f[1] == pimf.PSTR_HIGH_PRIO and not budget and 'runout_exit_high_off' not in pimf.INJECTED:
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 114192942, the
        # run-out with the slit event pending: its packets, %request_
        # resource 4811 -> 13bf and %supply_resource 4812 -> 1000 -> 1060-
        # 1064, woke a goal above the current priority; HELD .. 4822-4825
        # 21f8-21ff 22de 21bb-21c1 22df-22e1 21c2-21c5 22e2 22e3 2200-2204
        # 339f 33a0 2205-2208 220f-2215 2250-2279 1312 .. 2216-2224): the
        # packet arm's high exit (_arm_exit_high) with R13 already 0
        # (2190), so the new top's foster parent is loaded.  INFERENCE (one
        # case).  Injection 'runout_exit_high_off' (the old raise)
        return _arm_exit_high(m, (pimf.HOOK, g), top, m.R(0x13), runout=True)
    if budget and m.s.w1f[1] & pimf.PSTR_HIGH_PRIO and 'runout_budget_high_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 170548702, the
        # run-out whose sixteenth packet count stops the packets (4838 ->
        # 4839) with a goal above the current priority waiting (pstr bit
        # 16): 21f8-21ff 22de 21bb-21c1 22df-22e1 21c2-21c5 22e2 22e3
        # 2200-2207 220f ..): the high exit, the packet event left pending
        # (bit 20 and slit_check; 2208's reset skipped, as the plain budget
        # exit).  INFERENCE (one case).  Injection 'runout_budget_high_off'
        return _arm_exit_high(m, (pimf.HOOK, g), top, m.R(0x13), runout=True, budget=True)
    if m.s.w1f[1] and not budget:
        raise Unreached('the run-out: pstr %08x left, not run' % m.s.w1f[1])
    if not budget or 'runout_budget_clear' in pimf.INJECTED:
        m.s.flags['slit_check'] = False
    else:
        # the event left pending: the held words leave the slit event set
        # (OBSERVED 9501572: the run-out entered with it clear, the packets
        # found through pstr; which word sets it is not read, INFERENCE:
        # 2205-2207 test pstr, 2208's reset skipped)
        m.s.flags['slit_check'] = True
    m.setR(0x1b, (pimf.HOOK, g))
    m.setR(0x10, top)
    a = top[1]
    c2 = runout_fp(m, m.M(a + 14))
    # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 9501572, HELD 238
    # words .. 2268 2269 226a-2271 1312 ..): the dispatch tests the foster
    # parent's state at 2269 'alu <- (MDR1)/16', its low 16 bits, so a
    # state {INT, 20000} (FP_REQ_BIT: the request this run-out sent at
    # 104a-105f, C the same foster parent) is running, as 0 is.  INFERENCE
    # (the field width from mekbn's form; only 0 and 20000 run).
    # Injection 'runout_fp_state_low16_off' (the state must be 0)
    st2 = c2 and m.M(c2[1] + 1)
    running = st2 is not None and st2[0] == INT and (
        st2[1] == 0 if 'runout_fp_state_low16_off' in pimf.INJECTED else st2[1] & 0xffff == 0)
    if c2 is None or c2[0] != pimf.FPREC or not running \
            or m.M(c2[1] + 7) != pimf.NIL:
        raise Unreached('the run-out: the goal\'s foster parent %s (state %s), not run'
                        % (fmt(c2), fmt(c2 and m.M(c2[1] + 1))))
    m.setR(0x13, c2)
    m.setR(0x16, m.M(c2[1] + 3))
    fp_load(m, c2[1])
    # 2279 -> 2216: on past the foster-parent test (a VECT3o cell 14 is not
    # R13, so the test must not be made again)
    pimf.dispatch(m, a, fp_done=True)


def goal_fp(m, t):
    """the foster parent of the goal t: its cell 14, through {VECT3o, b} to
    [b] (2251-2256, pimf.other_foster_parent; at the packet arm's exit F4
    thirty-third milestone, OBSERVED ipl:boot/0 95253075, a deferred goal
    next).  Injection 'arm_vect3o_off' (cell 14 as it stands)"""
    c = m.M(t[1] + 14)
    if c is not None and c[0] == pimf.VECT3o_TAG and 'arm_vect3o_off' not in pimf.INJECTED:
        c = m.M(c[1])
    return c


def arm_check(m):
    """the shapes the arm runs, checked before any write (a stop leaves
    the state as it was)"""
    top = m.R(0x14)
    fp = m.R(0x13)
    if top[0] != pimf.HOOK or fp[0] != pimf.FPREC or goal_fp(m, top) != fp:
        raise Unreached('proceed: the packet arm with R14 %s, R13 %s, not run' % (fmt(top), fmt(fp)))
    ty0 = m.M((m.M(RPKBRP)[1] + 3) & M32)
    if ty0 is None or ty0[1] not in PK_HANDLERS:
        # checked before any write: the stop leaves the state as it was
        raise Unreached('the packet arm: type %s (4800 + it), not run' % fmt(ty0))
    a0 = (m.M(RPKBRP)[1] + 1) & M32
    if m.M(RPKBWP)[1] != a0 + pk_len(m, a0, ty0[1]) and 'pk_multi_off' in pimf.INJECTED:
        # F4 fourteenth milestone's stop (boot0 1878, boot/0 1804-1805)
        raise Unreached('the packet arm: %d cells in the ring (more than one packet), not run'
                        % ((m.M(RPKBWP)[1] - a0) & M32))
    # F4 fifteenth milestone: several packets in the ring (boot0 1878,
    # boot/0 1805: two on entry, five more sent into the own ring while
    # they run, the resource exchange).  Every packet on entry is checked
    # (framed 100 .. 180, a known type) before any write, so a stop
    # leaves the state as it was
    a1 = a0
    while a1 != m.M(RPKBWP)[1]:
        t = m.M(a1 + 2)
        n1 = pk_len(m, a1, t[1], 0) if t else 0
        if not n1 or m.M(a1) != (INT, 0x100) or m.M(a1 + n1 - 1) != (INT, PACKET_END) \
                or a1 + n1 > m.M(RPKBWP)[1]:
            raise Unreached('the packet arm: a packet at %08x (type %s) in the ring, not run'
                            % (a1, fmt(t)))
        a1 = (a1 + n1) & M32


def fp_runs(m, c):
    """the foster parent C goes on: nothing at C + 7, and C + 1 = 0.  F4
    thirty-third milestone (OBSERVED ipl:boot/0 191749261): the arm's exit
    tests C + 1's low 16 bits alone, as the run-out's dispatch
    (runout_fp_state_low16): a request still open (bit 17, 20000) goes on.
    Injection 'fp_runs_whole' (the whole word)"""
    st = m.M(c + 1)
    if 'fp_runs_whole' not in pimf.INJECTED and st is not None and st[0] == INT:
        st = (INT, st[1] & 0xffff)
    return st == (INT, 0) and m.M(c + 7) == pimf.NIL


def _arm_body(m, g, top, fp):
    """the arm from 21d7 on (the counters saved, the packets, the exit);
    g the record pushed back on R1b at the exit"""
    fp_save(m, fp[1])
    n = 0
    budget = False
    while m.s.w1f[1] & PSTR_PACKET:
        a = (m.M(RPKBRP)[1] + 1) & M32
        if (m.M(CELL9)[1] + 1) & 0xf == 0 and 'pk_budget_off' not in pimf.INJECTED:
            # F4 owner decision 18 run (OBSERVED, boot/0 2004: the sixteenth
            # packet counted since the seed): 4833 puts (10 : 9) + 1, 4837
            # stores it and its ALU gives (new & f); zero, 4838 goes to 4839
            # (the arm returns) with the packet left in the ring, pstr bit
            # 20 and the slit event still set: the arm takes at most one
            # packet per count of 16.  Held words' cycles, one instance;
            # the mask f is 4837's.  Injection 'pk_budget_off'
            c9 = m.M(CELL9)
            m.setM(CELL9, (c9[0], c9[1] + 1))
            m.setR(1, (pimf.ATOM, a))     # 482a: R01 := {ATOMo, rp + 1}
            budget = True
            break
        ty = m.M(a + 2)[1]
        if m.M(a) != (INT, 0x100) or m.M(a + pk_len(m, a, ty) - 1) != (INT, PACKET_END):
            raise Unreached('the packet arm: a packet at %08x not framed 100 .. 180, not run' % a)
        h = PK_HANDLERS.get(ty)
        if h is None or n > 15:
            raise Unreached('the packet arm: type %x (4800 + %x), not run' % (ty, ty))
        c9 = m.M(CELL9)
        m.setM(CELL9, (c9[0], c9[1] + 1))
        h(m, a)
        n += 1
    if budget and m.s.w1f[1] & pimf.PSTR_HIGH_PRIO and 'pk_budget_high_off' not in pimf.INJECTED:
        # (a goal above too: the switch, the packet event still pending; F4
        # thirty-third milestone, OBSERVED ipl:boot/0 200083463, 16 packets,
        # HELD .. 4839 21f8-21ff 22de ..  Injection 'pk_budget_high_off')
        return _arm_exit_high(m, g, top, fp, budget=True)
    if budget:
        # the exit as below, the event left pending (21f8-21fe, 2204,
        # 339f-33a0, 2205-2215, 2250-2282 -> 1312, 2216-2226)
        m.setR(0x1b, g)
        t2 = m.R(0x14)
        if t2 != top and 'arm_budget_top_old' not in pimf.INJECTED:
            # (a goal woken before the budget ran out runs next, as below:
            # F4 thirty-third milestone, OBSERVED ipl:boot/0 199342871, 15
            # packets.  Injection 'arm_budget_top_old')
            top, c2 = t2, goal_fp(m, t2)
            if c2 != fp:
                fp = c2
                m.setR(0x13, c2)
                m.setR(0x16, m.M(c2[1] + 3))
        if not fp_runs(m, fp[1]):
            raise Unreached('the packet arm: R13\'s state %s, not run' % fmt(m.M(fp[1] + 1)))
        m.setR(0x10, top)
        fp_load(m, fp[1])
        return pimf.dispatch(m, top[1])
    if m.s.w1f[1] == pimf.PSTR_HIGH_PRIO:
        # F4 thirteenth milestone: a goal resumed above the current
        # priority while the packets ran (%supply_resource, 4d25)
        return _arm_exit_high(m, g, top, fp)
    if m.s.w1f[1]:
        raise Unreached('the packet arm: pstr %08x left, not run' % m.s.w1f[1])
    m.s.flags['slit_check'] = False
    m.setR(0x1b, g)
    t2 = m.R(0x14)
    if t2 != top and 'arm_top_old' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199294183, HELD 434
        # words .. 2204 339f 33a0 2205-2215 2250-2279 -> 1312 ..): a packet
        # woke a goal at the current priority (R14 := it): it runs next,
        # under its own foster parent (2257: R13 := it, R16 and the counters
        # loaded; the old one's stay saved).  Injection 'arm_top_old' (the
        # goal that was on top before the packets)
        top = t2
        c2 = goal_fp(m, t2)
        if c2 != fp:
            fp = c2
            m.setR(0x13, c2)
            m.setR(0x16, m.M(c2[1] + 3))
    if not fp_runs(m, fp[1]):
        raise Unreached('the packet arm: R13\'s state %s, not run' % fmt(m.M(fp[1] + 1)))
    m.setR(0x10, top)
    fp_load(m, fp[1])
    pimf.dispatch(m, top[1])


def _arm_exit_high(m, g, top, fp, runout=False, budget=False):
    """the packet arm's exit with pstr bit 16 set (4825 -> 21f8-21fb, then
    proceed_slit's switch, 22de-22e3, 2200-2208, 339f-33a0): the current
    entry (R12's) := R14's top, R14 := the higher entry's (hpr) top, pstr
    and slit_check cleared, R1b := {HOOKo, R10's record}, R10 := that top,
    and its dispatch.  21f7 left R13 0, so a goal under another foster
    parent C takes 2250-2279 without a save (2257 / 226d: R13 zero): R13 :=
    C, R16 := [C + 3] (1313), C's counters loaded (1312 -> 12ed); C running
    (C + 1 = 0) and nothing at C + 7 (2269, 2277) only.  OBSERVED at boot0
    1679 / boot/0 125 (the goal %supply_resource resumed under the child's
    C); VPIM f_HigherPriorityGoal (HELD-SOURCE for the switch)"""
    if 'pk_exit_high_off' in pimf.INJECTED:
        raise Unreached('the packet arm: pstr %08x left, not run' % m.s.w1f[1])
    c = pimf.prio_entry(m, m.R(0x12)[1])
    # (R14 as it is now, 22df: a goal woken at the current priority on top;
    # 200083463.  Injection 'arm_high_top_old')
    m.setM(c, top if 'arm_high_top_old' in pimf.INJECTED else m.R(0x14))
    h = m.M(pimf.HPR)
    t2 = m.M(h[1]) if h and h[0] == REF else None
    if t2 is None or t2[0] != pimf.HOOK:
        raise Unreached('the packet arm: hpr %s, its top %s, not run' % (fmt(h), fmt(t2)))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] & ~pimf.PSTR_HIGH_PRIO if budget else 0)
    m.s.flags['slit_check'] = budget    # (budget: the packet event still pending)
    m.setR(0x1b, (pimf.HOOK, g[1]))
    m.setR(0x14, t2)
    m.setR(0x10, t2)
    a = t2[1]
    c2 = m.M(a + 14)
    st_ok = (INT, 0)
    if runout:
        # from crr_runout (thirty-second milestone): the foster parent read
        # as the run-out's dispatch reads it (runout_fp; its state's low 16
        # bits, runout_fp_state_low16)
        c2 = runout_fp(m, c2)
        st2 = c2 and m.M(c2[1] + 1)
        if st2 is not None and st2[0] == INT and st2[1] & 0xffff == 0:
            st_ok = st2
    elif 'arm_high_req_off' not in pimf.INJECTED:
        # (a resource request sent (bit 17) does not stop it: the state's low
        # 16 bits, as the run-out's: 200083463.  Injection 'arm_high_req_off')
        st2 = c2 and c2[0] == pimf.FPREC and m.M(c2[1] + 1)
        if st2 and st2[0] == INT and st2[1] & 0xffff == 0:
            st_ok = st2
    if c2 == fp:
        if not fp_runs(m, fp[1]):
            raise Unreached('the packet arm: R13\'s state %s, not run' % fmt(m.M(fp[1] + 1)))
        fp_load(m, fp[1])
        return pimf.dispatch(m, a)
    if c2 is None or c2[0] != pimf.FPREC or m.M(c2[1] + 1) != st_ok \
            or m.M(c2[1] + 7) != pimf.NIL:
        raise Unreached('the packet arm: the goal\'s foster parent %s (state %s), not run'
                        % (fmt(c2), fmt(c2 and m.M(c2[1] + 1))))
    m.setR(0x13, c2)
    m.setR(0x16, m.M(c2[1] + 3))
    fp_load(m, c2[1])
    pimf.dispatch(m, a)


# -- add_shoen_resource's body (F4 twelfth milestone, item 2; ref/pu/
# readme/f4.md "twelfth milestone").  OBSERVED on the held words at ONE
# instance, ipl:boot/0 122 and boot0 1676 (290 words, with f4_count's
# 'asr_*' readings): PIMOS's answer to the resource_low report the packet
# arm made.  VPIM f_ShoenReceiveRequestResource / f_AddShoenResource
# (HELD-SOURCE for the algorithm); the layout OBSERVED; every other shape
# raises Unreached.
REPORT_RESOURCE_ADDED = 5   # asm/pimm_layout.py REPORT_RESOURCE_ADDED
NW_SUPPLY_RESOURCE = 0x12   # VPIM _NW_SUPPLY_RESOURCE (18)
WTCSU_C = 0xc1              # [c1] wtcsu: the weight a message carries (13b0)


def _sub64(m, lo_cell, amount):
    """15a3-15a8: (lo, lo + 1) -= amount, the high word only on a borrow
    (15a4's CNDF 1 for 15a5: f4_count 'asr_borrow')"""
    lo = m.M(lo_cell)[1]
    m.setM(lo_cell, (INT, (lo - amount) & M32))
    if lo < amount or 'asr_borrow_off' in pimf.INJECTED:
        m.setM(lo_cell + 1, (INT, (m.M(lo_cell + 1)[1] - 1) & M32))


def _supply_pe(m, s, fp, w10, what):
    """134c-13a9 for the one PE bit of S + 8's bitmap (bit 0 of word 1: PE
    0, this one), S's foster parent fp: S + 9 := 0; S's resource on hand
    (S + b) below the quota [c3] (137b), its limit left (S + 12h / 13h, a
    64-bit pair) not (15af), fp's (fp + 6) not either (1391): the quota
    taken from the limit and from fp + c / d (15a3-15a8), %supply_resource
    (type 12, 17 cells: the weight [c1] and the quota) to the PE (here the
    own ring, 4693-4745), the export entry's weight - the weight sent
    (4419), fp + 6 - quota (13a7; still not below the quota: 13a8's
    request to fp's parent, 104a, not run), the bit cleared (1369).
    OBSERVED at add_shoen_resource (boot0 1676) and at %request_resource
    on a shoen given resource (boot0 1679's second packet); other shapes
    raise"""
    blk = m.M(s + 8)
    pe = 0
    if what == '%supply_resource' and not m.M(blk[1] + 1)[1] and not m.M(blk[1] + 2)[1] \
            and 'supply_no_pe_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199297977, the second
        # child of the walk): no PE of this shoen waits: the bitmap's words
        # written back as they are (1369), nothing sent.  Injection
        # 'supply_no_pe_off'
        m.setR(2, (blk[0], blk[1] + 2))
        m.setR(3, (INT, 0x3f))
        return
    if pe != m.M(PENO)[1]:
        raise Unreached('%s: %%supply_resource to another PE, not run' % what)
    q = m.M(QUOTA_C)[1]
    lim = m.M(s + 0x12)[1] | m.M(s + 0x13)[1] << 32
    if sx32(m.M(s + 0xb)[1]) >= sx32(q) or lim >> 63 or lim < q:
        raise Unreached('%s: S + b %s, the limit %x, fp + 6 %s against the quota %x: not run'
                        % (what, fmt(m.M(s + 0xb)), lim, fmt(m.M(fp + 6)), q))
    if sx32(m.M(fp + 6)[1]) < sx32(q):
        return _supply_short(m, s, fp, blk, q, what)
    m.setM(s + 9, (INT, 0))
    _sub64(m, s + 0x12, q)
    _sub64(m, fp + 0xc, q)
    wp, rp = m.M(RPKBWP), m.M(RPKBRP)
    if (rp[1] + 1) & M32 != wp[1] and 'pk_append_off' in pimf.INJECTED:
        # F4 fifteenth milestone (OBSERVED, the seven packets): a send into
        # a ring that still holds packets appends at wp (4693-4745), as
        # _send_request's.  Injection 'pk_append_off' (the old raise)
        raise Unreached('%s: the receive ring not empty, not run' % what)
    sid = m.M(s)
    wt = m.M(WTCSU_C)[1]
    cells = [(INT, 0x100), packet_cell1(m, (INT, pe), sid), (INT, NW_SUPPLY_RESOURCE)]
    # the key's four bytes, tagged ATOM (OBSERVED boot0 1875, sid 4)
    cells += [pimf.NIL] * 4 if 'ss_packet_ident_old' in pimf.INJECTED \
        else [(pimf.ATOM, sid[1] >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, wt >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, q >> k & 255) for k in (24, 16, 8, 0)]
    cells += [(INT, 0), (INT, PACKET_END)]
    a = wp[1]
    for i, w in enumerate(cells):
        m.setM(a + i, w)
    m.setM(RPKBWP, (wp[0], a + len(cells)))
    m.setM(SEND_TARGET, (INT, pe))
    m.setM(SEND_W10, w10)
    m.setM(SEND_PAIR, (INT, RPKBWP))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_PACKET)
    m.s.flags['slit_check'] = True      # 46e5-46e6, as start_shoen's send
    e = m.M(BETB_C)[1] + (sid[1] & 0xffffff) + 1
    if 'asr_weight_off' not in pimf.INJECTED:
        if m.M(e)[1] < wt and 'export_borrow_off' not in pimf.INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 170548717): the
            # low word below the weight sent borrows from the high one
            # (4418 / 4419 -> 441c), the pair _pk_return_wtc adds to.
            # INFERENCE (one case).  Injection 'export_borrow_off'
            m.setM(e + 1, (INT, (m.M(e + 1)[1] - 1) & M32))
        m.setM(e, (INT, (m.M(e)[1] - wt) & M32))
    f6 = (m.M(fp + 6)[1] - q) & M32
    if sx32(f6) < sx32(q) and 'asr_parent_req_off' in pimf.INJECTED:
        raise Unreached('%s: fp + 6 below the quota after the supply (13a8 -> 104a), not run' % what)
    m.setM(fp + 6, (INT, f6))
    if sx32(f6) < sx32(q):
        _request_parent(m, fp, w10, what)
    m.setM(blk[1] + 1, (INT, 0))
    m.setR(2, (blk[0], blk[1] + 2))     # 136b (OBSERVED, as the packet arm's)
    m.setR(3, (INT, 0x3f))              # OBSERVED: the scan's end (not decoded)


FP_REQ_PENDING = 0x20000    # [fp + 1] |= 20000 (1058): a resource request outstanding
FP_CHILD_REQ = 0x2000000    # [fp + 1] bit 25: set at 1392-1396 (fp short while a child
                            # waits), tested and cleared at 1063-1065; read as VPIM's
                            # _FP_CHILD_RSC_REQ_FLAG (INFERENCE from the behaviour)


def _supply_short(m, s, fp, blk, q, what):
    """F4 fifteenth milestone (OBSERVED, the seven packets' third, a
    %request_resource with S given resource): 134c-1391 as _supply_pe's,
    but fp + 6 below the quota at 1391 -> 1392-1397: S + 9 := 0, fp + 1
    |= bit 25 (the child request flag, VPIM f_DistributeFPResource_Sub's
    _FP_CHILD_RSC_REQ_FLAG: set when the foster parent runs short while
    a child shoen waits), then 104a-104e: fp's own request already
    pending (fp + 1 bit 17) -> return, no send; S's PE bit stays set (1369
    writes it back), so the PE is supplied later, by %supply_resource's
    distribution (1060-106c).  VPIM f_DistributeShoenResource (HELD-SOURCE
    for the algorithm).  The not-pending arm (104f, a send) is NOT run
    here: it raises.  Injection 'pk_short_off' (the old raise),
    'pk_short_flag_off' (bit 25 not set)"""
    st = m.M(fp + 1)
    if 'pk_short_off' in pimf.INJECTED or not st[1] & FP_REQ_PENDING:
        raise Unreached('%s: fp + 6 %s below the quota %x with fp + 1 %s (1391 -> 1392), not run'
                        % (what, fmt(m.M(fp + 6)), q, fmt(st)))
    m.setM(s + 9, (INT, 0))
    if 'pk_short_flag_off' not in pimf.INJECTED:
        m.setM(fp + 1, (st[0], st[1] | FP_CHILD_REQ))
    m.setR(2, (blk[0], blk[1] + 2))     # 136b, as _supply_pe's
    m.setR(3, (INT, 0x3f))


def _request_parent(m, fp, w10, what):
    """F4 fourteenth milestone (OBSERVED, ipl:boot0 1875, the second
    add_shoen_resource, 379 held words): fp + 6 still below the quota
    after the supply (13a7 / 13a8) -> 104a-105f: fp asks its own parent
    for resource (VPIM f_FPRequestResource, HELD-SOURCE for the
    algorithm): fp + 1 |= 20000 (104c-1058; the bit already set raises),
    fp's import entry e = [fp] (1050, tag 3), and %request_resource (type
    11, 13 cells, as _send_request) to e's key [e] (1315-1318; here {1,
    0}, this PE's own ring); 4423-442c rewrite e + 1 less W1d, the weight
    sent (0 here: not written by pimf, the value unchanged); fp + 7 nil
    (4426) is required.  Injection 'asr_parent_req_off' (the old raise),
    'asr_parent_pending_off' (fp + 1 not marked)"""
    st = m.M(fp + 1)
    if st[1] & FP_REQ_PENDING or m.M(fp + 7) != pimf.NIL:
        raise Unreached('%s: fp + 1 %s / fp + 7 %s at the parent request, not run'
                        % (what, fmt(st), fmt(m.M(fp + 7))))
    e = m.M(fp)
    if e[0] != 3:
        raise Unreached('%s: fp\'s import entry %s, not run' % (what, fmt(e)))
    if 'asr_parent_pending_off' not in pimf.INJECTED:
        m.setM(fp + 1, (st[0], st[1] | FP_REQ_PENDING))
    _send_request(m, m.M(e[1]), w10=w10)


def add_shoen_resource_dormant(m, s):
    """F4 thirty-third milestone (OBSERVED ipl:boot/0 199342853, a shoen not
    started (S + 1 = 1) reached through a REFo, HELD 149 words 131c .. 1369
    1356 1332-1334 1312-1336): as add_shoen_resource_arm's, with no PE bit
    set in S + 8's bitmap: the resource added, resource_added on the Report
    stream (its tail two REFo away: the first cell freed, 0e3d), R13's
    counters saved and loaded, the scan's word 1 := 0; nothing sent.
    Injection 'asr_dormant_off' (classify's old stop)"""
    fp = m.M(s + 4)
    hi, lo = m.A(m.y)[1], m.A(m.z)[1]
    blk = m.M(s + 8)
    tail, refs = m.M(s + 7), []
    while tail[0] == REF:
        refs.append(tail)
        tail = m.M(tail[1])
    if fp != m.R(0x13) or tail[0] not in (pimf.HOOK, UNDF) or not 1 <= len(refs) <= 2 \
            or any(m.M(blk[1] + 1 + i)[1] for i in range(8)):
        raise Unreached('add_shoen_resource: a dormant shoen, S + 4 %s, the Report tail %s: not run'
                        % (fmt(fp), fmt(tail)))
    rl, rh = m.M(s + 0x12)[1], m.M(s + 0x13)[1]
    nl = rl + lo
    nh = rh + hi + (nl > M32)
    if nh > 0x7fffffff:
        raise Unreached('add_shoen_resource: the resource overflows (1329), not run')
    m.setM(s + 0x12, (INT, nl & M32))
    m.setM(s + 0x13, (INT, nh & M32))
    v1 = m.pop1()
    c = m.pop2()
    m.setM(c, (INT, REPORT_RESOURCE_ADDED))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    if len(refs) == 2:
        free_refo(m, refs[0], VECT1)
    m.setM(refs[-1][1], (pimf.LIST, c))
    if tail[0] == pimf.HOOK:
        from unify import wake
        wake(m, tail[1])
    fp_save(m, fp[1])
    m.setM(blk[1] + 1, (INT, 0))
    fp_load(m, fp[1])
    m.setR(2, (blk[0], blk[1] + 1))
    m.setR(3, (INT, 0x1f))
    m.setA(m.M(m.pc + 1)[1] >> 24, (SHREC, s))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


def add_shoen_resource_arm(m, s):
    """add_shoen_resource(Shoen, High, Low, ^New) on a waiting shoen S
    (S + 1 = 200, the resource_low state the packet arm left): S's
    resource (S + 12h low, S + 13h high) += (High, Low) (15d2-15d8; the
    carry 15d3, the overflow 1329: raises); resource_added (5) on the
    Report stream, its hooked goal woken onto R14 (1577-1593, 2c00-2c46,
    b20-b24, 4d1a-4d1e); R13's counters saved (130d); for the one PE bit
    of S + 8's bitmap: S + 9 := 0, the quota [c3] taken from S's resource
    and R13's (S + 12h / 13h, R13 + c / d, 15a3-15a8), %supply_resource to
    the PE (here this one: the own ring), the export entry's weight - the
    weight sent, R13 + 6 - quota, the bit cleared (134c-13a9); R13's
    counters loaded (1332-1334); ^New := S (1336)"""
    fp = m.M(s + 4)
    hi, lo = m.A(m.y)[1], m.A(m.z)[1]
    shape = (m.M(s + 1) == (INT, SH_WAIT_RES) and fp == m.R(0x13) and fp[0] == pimf.FPREC
             and m.M(fp[1] + 1) == (INT, 0))
    blk = m.M(s + 8)
    rep = m.M(s + 7)
    if not shape or rep[0] != REF or m.M(rep[1])[0] != pimf.HOOK:
        raise Unreached('add_shoen_resource: S + 1 %s, R13 %s, the Report tail %s: not run'
                        % (fmt(m.M(s + 1)), fmt(m.R(0x13)), fmt(rep)))
    bits = [m.M(blk[1] + 1 + i)[1] for i in range(8)]
    if bits != [1] + [0] * 7:
        raise Unreached('add_shoen_resource: the PE bitmap %s, not run' % bits)
    rl, rh = m.M(s + 0x12)[1], m.M(s + 0x13)[1]
    nl = rl + lo
    nh = rh + hi + (nl > M32)
    if nh > 0x7fffffff:
        raise Unreached('add_shoen_resource: the resource overflows (1329), not run')
    m.setM(s + 0x12, (INT, nl & M32))
    m.setM(s + 0x13, (INT, nh & M32))
    # the Report stream (1577-1593): R13 is S's foster parent, so no load / save
    v1 = m.pop1()
    c = m.pop2()
    m.setM(c, (INT, REPORT_RESOURCE_ADDED))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    g = m.M(rep[1])[1]
    m.setM(rep[1], (pimf.LIST, c))
    m.setM(g + 15, m.R(0x14))
    m.setR(0x14, (pimf.HOOK, g))
    fp = fp[1]
    fp_save(m, fp)
    _supply_pe(m, s, fp, m.w10_prev, 'add_shoen_resource')
    fp_load(m, fp)
    # ^New is the second cell's register (its top byte; F4 thirty-third
    # milestone, f4_count 'asr_pull'; it was read as the first cell's y).
    # Injection 'asr_new_y' (the old reading)
    m.setA(m.y if 'asr_new_y' in pimf.INJECTED else m.M(m.pc + 1)[1] >> 24, (SHREC, s))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


REPORT_RESOURCE_REPORT_ALLOWED = 7     # asm/pimm_layout.py (VPIM _RSC_REP_ALLOWED_REP)


def allow_report_arm(m, s):
    """F4 fifteenth milestone (OBSERVED, boot0 1886 / boot/0 1813, 70 held
    words 133e-1349): allow_shoen_resource_report(Shoen, ^New) on a shoen
    S in the resource_low wait (S + 1 = 200): resource_report_allowed (7)
    on the Report stream (1577-1593; the tail an unbound variable: bound,
    no goal woken, 2c00-2c38), S + 1's bit 200 cleared (1342-1347: MDR1
    and not YR; the same bit 1384-1385 sets when %request_resource
    reports resource_low), so S + 1 bit 200 (SH_WAIT_RES) reads as VPIM's
    report-disallowed flag (_RSC_REP_DISALLOWED, which VPIM's allow
    resets; FINDING, INFERENCE; clear-bit vs write-zero NOT discriminated:
    S + 1 was 200 exactly), then S + 8's PE bitmap scanned for PEs to
    supply (134c-1369, VPIM f_Send_IntClMsg_SupplyResource_
    ToResourceRequestFPs_Sub): none set here, word 1 written 0; A[y] :=
    S (^New).  VPIM f_AllowShoenResourceReport_Sub (HELD-SOURCE for the
    algorithm).  R13 is S's foster parent (no load / save, as
    add_shoen_resource's).  A set PE bit (a supply from here) is NOT run:
    it raises.  Injections 'allow_arm_off' (classify's old stop),
    'allow_state_off' (S + 1 left 200), 'allow_report_added' (message 5)"""
    fp = m.M(s + 4)
    blk = m.M(s + 8)
    rep = m.M(s + 7)
    hooked = m.M(rep[1]) if rep[0] == REF and m.M(rep[1])[0] == pimf.HOOK \
        and 'allow_hook_off' not in pimf.INJECTED else None
    if fp != m.R(0x13) or rep[0] != REF or m.M(rep[1]) != (UNDF, 0) and not hooked:
        raise Unreached('allow_shoen_resource_report: R13 %s, S + 4 %s, the Report tail %s: not run'
                        % (fmt(m.R(0x13)), fmt(fp), fmt(rep)))
    bits = [m.M(blk[1] + 1 + i)[1] for i in range(8)]
    if any(bits) and (bits != [1] + [0] * 7 or 'allow_supply_off' in pimf.INJECTED):
        raise Unreached('allow_shoen_resource_report: the PE bitmap %s (a supply), not run' % bits)
    v1 = m.pop1()
    c = m.pop2()
    m.setM(c, (INT, REPORT_RESOURCE_REPORT_ALLOWED if 'allow_report_added' not in pimf.INJECTED
               else REPORT_RESOURCE_ADDED))
    m.setM(c + 1, (REF, v1))
    m.setM(s + 7, (REF, v1))
    m.setM(rep[1], (pimf.LIST, c))
    if hooked:
        # (a goal waiting on the stream woken, 2c46 2c33 0a57 .. 0b24: F4
        # thirty-third milestone, OBSERVED ipl:boot/0 199930689.  Injection
        # 'allow_hook_off')
        from unify import wake
        wake(m, hooked[1])
    if 'allow_state_off' not in pimf.INJECTED:
        st = m.M(s + 1)
        m.setM(s + 1, (st[0], st[1] & ~SH_WAIT_RES))
    if any(bits):
        # (this PE waits: supplied, or the foster parent short, 134c-1397 as
        # %request_resource's; F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199361488, 199376122, HELD 117 words.  Injection
        # 'allow_supply_off')
        _supply_pe(m, s, fp[1], m.w10_prev, 'allow_shoen_resource_report')
        m.setA(m.y, (SHREC, s))
        return
    m.setM(blk[1] + 1, (INT, 0))
    m.setR(2, (blk[0], blk[1] + 1))     # the scan's word (OBSERVED, 1356 -> 1349)
    m.setR(3, (INT, 0x1f))              # OBSERVED (the scan's count, not decoded)
    m.setA(m.y, (SHREC, s))


# -- %supply_resource (F4 thirteenth milestone; ref/pu/readme/f4.md
# "thirteenth milestone").  OBSERVED on the held words at boot0 1679 and
# boot/0 125 (the proceed's 789 words, with f4_count's 'sr_*' readings):
# the packet add_shoen_resource sent, and the one C's re-request brings.
# VPIM f_Recv_IntClMsg_Supply_Resource_Sub / f_FPReceiveSupplyResource
# (HELD-SOURCE for the algorithm: the request flag reset, the resource
# added, the stopped goals resumed if the foster parent can run, a new
# request when still short); the cell layout the held words'; every other
# shape raises Unreached.
FP_REQ = 0x20000            # C + 1: a resource request outstanding (1006-1008, 104d-1058)
FP_RES_STOPPED = 0x100      # C + 1: stopped for resource (1024-1026)


def _push_prio(m, g):
    """4d1a-4d2c: the goal record g onto the stack of its priority's entry
    E ([g + 13]): [E] := {HOOKo, g}, [g + 15] := E's old top; E empty and
    not the current entry C (R12's): its links and the event
    (pimf.link_entry)"""
    prio = m.M(g + 13)
    e, cur = pimf.prio_entry(m, prio[1]), pimf.prio_entry(m, m.R(0x12)[1])
    sh = m.M(pimf.GSESH_CELL)[1]
    if e == cur and 'push_prio_same_off' not in pimf.INJECTED:
        # F4 fourteenth milestone (OBSERVED, boot0 1781, the second
        # create_shoen, MaxPrio = R12: 4d1c's compare equal, 4d1d-4d1e):
        # the current entry: the goal pushed on R14 ([g + 15] := R14, R14
        # := {HOOKo, g}), as apply's and the wakes'.  Injection
        # 'push_prio_same_off'
        m.setM(g + 15, m.R(0x14))
        m.setR(0x14, (pimf.HOOK, g))
        return
    if e != cur and m.M(e) != pimf.NIL and 'push_prio_nonempty_off' not in pimf.INJECTED:
        # F4 fourteenth milestone (OBSERVED, boot0 1733, supply_atom_number's
        # three wakes: 4d1a 4d1b 4d1c 4d1d 4d1f 4d20 4d21): another entry
        # that already holds goals: the goal pushed on it ([E] := {HOOKo,
        # g}, [g + 15] := E's old top) and 4d21 returns; hpr, pstr and the
        # entry links are left as they are.  Injection 'push_prio_nonempty_off'
        m.setM(g + 15, m.M(e))
        m.setM(e, (pimf.HOOK, g))
        return
    if e == cur or m.M(e) != pimf.NIL or not pimf.entry_links_ok(m, e, cur) \
            or ('push_prio_lower_off' in pimf.INJECTED
                and (prio[1] & M32) >> sh < (m.R(0x12)[1] & M32) >> sh):
        # (F4 thirty-third milestone: an entry below the current one runs
        # too, pimf.link_entry.  Injection 'push_prio_lower_off')
        raise Unreached('resume: the goal stack not in the run arm (4d1a-4d2c), not run')
    m.setM(g + 15, m.M(e))
    m.setM(e, (pimf.HOOK, g))
    pimf.link_entry(m, e, cur)


def _pk_supply_resource(m, a):
    """%supply_resource (4812 -> 1000): the import entry of the key (1f5e-
    1f6f, as %start's) names the foster parent C (its cell 3); the quota q
    (cells b-e).  C + 1's request flag 20000 cleared (1005-1008); C + c / d
    += q (159d-159f, 64-bit); C + 6 += q (101c-101f; 101f's overflow
    'sr_ovf' and 1020's alf_less_zero 'sr_lz' must be clear).  If C was
    stopped for resource alone (C + 1 = 100, 1022-1027) it runs again (C +
    1 := 0) and its stopped goals (the chain at C + 2, through cell 15)
    are resumed one by one by priority (1027-1029, 116c-1172, 4d1a), C +
    2 := nil (102c); with C + 1 0 already (1023) nothing is resumed.  Then
    C + 6 below the quota [c3] (1030): C + 1 |= 20000 and %request_resource
    to the shoen of C's import entry ([C], 1058-105f, 4693-4745); else
    1060-1064 return (C + 1 bit 25 clear).  1009-100a, 109a-109e (C + b
    nil: return)"""
    if 'sr_arm_off' in pimf.INJECTED:
        raise Unreached('the packet arm: type 12 (4812), not run')
    e = _import_entry(m, a, '%supply_resource')
    c = m.M(e + 3)
    q = _pk_word(m, a + 11)
    if c[0] != pimf.FPREC:
        raise Unreached('%%supply_resource: the import entry\'s cell 3 %s, not run' % fmt(c))
    c = c[1]
    st = m.M(c + 1)[1]
    if st & 0x30000 != FP_REQ or m.s.flags.get('sw00'):
        raise Unreached('%%supply_resource: C + 1 %08x (1004 / 1006), not run' % st)
    if m.M(c + 0xb) != pimf.NIL or (st & FP_CHILD_REQ and 'sr_distribute_off' in pimf.INJECTED):
        raise Unreached('%%supply_resource: C + b %s, C + 1 %08x, not run' % (fmt(m.M(c + 0xb)), st))
    _ring_done(m, a + PK_LEN[NW_SUPPLY_RESOURCE])
    if 'sr_flag_off' not in pimf.INJECTED:
        st ^= FP_REQ
    m.setM(c + 1, (INT, st))
    lo = m.M(c + 0xc)[1] + q
    if lo > M32:
        raise Unreached('%supply_resource: the carry into C + d (159e), not run')
    if 'sr_cc_off' not in pimf.INJECTED:
        m.setM(c + 0xc, (INT, lo))
    r6 = sx32(m.M(c + 6)[1]) + q
    if not -(1 << 31) <= r6 < 1 << 31 or r6 < 0:
        raise Unreached('%%supply_resource: C + 6 + q = %x: the overflow (1033) or below-zero'
                        ' (102d) arm, not run' % r6)
    m.setM(c + 6, (INT, r6 & M32))
    if st & 0xffff == FP_RES_STOPPED:
        m.setM(c + 1, (INT, st ^ FP_RES_STOPPED))
        h = m.M(c + 2) if 'sr_resume_off' not in pimf.INJECTED else pimf.NIL
        n = 0
        while h != pimf.NIL:
            if h[0] != pimf.HOOK or n > 8:
                raise Unreached('%%supply_resource: the stopped chain at %s, not run' % fmt(h))
            nxt = m.M(h[1] + 15)
            _push_prio(m, h[1])
            h = nxt
            n += 1
        m.setM(c + 2, pimf.NIL)
    elif st & 0xffff:
        raise Unreached('%%supply_resource: C + 1 %08x (1027 -> 102d), not run' % st)
    if r6 < m.M(QUOTA_C)[1]:
        st = m.M(c + 1)[1]
        up = m.M(c)
        if st & FP_REQ or up[0] != 3:
            raise Unreached('%%supply_resource: the request again with C + 1 %08x, [C] %s, not run'
                            % (st, fmt(up)))
        m.setM(c + 1, (INT, st | FP_REQ))
        if 'sr_rerequest_off' not in pimf.INJECTED:
            _send_request(m, m.M(up[1]))
    elif st & FP_CHILD_REQ:
        _distribute(m, c, st)


def _distribute(m, c, st):
    """F4 fifteenth milestone (OBSERVED, the seven packets' fourth): C + 6
    not below the quota after the supply (1032 -> 1060) and C + 1 bit 25
    set (1063-1064: a child shoen waits for resource, set by
    _supply_short): the bit cleared (1065), then C's child shoens walked
    from its right child link C + 5 (1065 -> 1069) through each shoen's
    right brother link S + 6 (1067-1069), each SHREC given the quota
    (1066 -> 134c, _supply_pe), until the link is C itself (106a-106c).
    VPIM f_DistributeFPResource_Sub (HELD-SOURCE for the algorithm:
    reset _FP_CHILD_RSC_REQ_FLAG, walk the right child / right brother
    links until the foster parent, f_DistributeShoenResource each).
    C + 5 / S + 6 (right) vs C + 4 / S + 5 (left) NOT discriminated (one
    child, both links equal: the immediates' fields read as 5 and 6,
    INFERENCE); VPIM's break when C runs short mid-walk is NOT run (one
    child).  Injections 'sr_distribute_off' (the old raise),
    'sr_dist_flag_off' (bit 25 left set)"""
    if 'sr_dist_flag_off' not in pimf.INJECTED:
        m.setM(c + 1, (INT, st & ~FP_CHILD_REQ))
    link = m.M(c + 5)
    n = 0
    while link != (pimf.FPREC, c):
        # (a second child: F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199297977; injection 'sr_second_child_off')
        if link is None or link[0] != SHREC or n and 'sr_second_child_off' in pimf.INJECTED:
            raise Unreached('%%supply_resource: the child link %s (1069) at child %d, not run'
                            % (fmt(link), n))
        _supply_pe(m, link[1], c, m.w10, '%supply_resource')
        link = m.M(link[1] + 6)
        n += 1


PK_HANDLERS[NW_SUPPLY_RESOURCE] = _pk_supply_resource
PK_LEN[NW_SUPPLY_RESOURCE] = 17
PK_HANDLERS[NW_RETURN_WTC] = _pk_return_wtc
PK_LEN[NW_RETURN_WTC] = 13
