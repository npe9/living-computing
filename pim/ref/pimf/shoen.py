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
# (D)'s class-equal).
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


@routine('start_shoen', 'allow_shoen_resource_report')
def start_shoen_1400(m):
    """start_shoen(Shoen, ^New) / allow_shoen_resource_report(Shoen, ^New)"""
    classify(m, [(m.x, is_shrec, 0)])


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
