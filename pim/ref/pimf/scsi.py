"""pimf: family (D) of docs/pu_fast_plan.md F3, the SCSI built-ins
(scsi_init, scsi_where; scsi_command's checks and, since the third
milestone, simple_outputs: VPIM's PIM/s output values, for synth_scsi's
OUTPUTS compare, not a step routine).  See pimf.py for the labels;
ref/pu/readme/family_d.md for the write-up.

Written from the built-ins' contracts, NOT from the held words (so the
compare with ref/pu is not circular):
  HELD-SOURCE  VPIM src/interpreter/klb_body_blt_simple_io.psl.c
               kblt_b_simple_scsi_init (694-745, the PIM/s firmware's):
               Obj := CL << 16 | PE << 8 | D_DeviceNumberOnScsi (0);
               Info := a new 4-vector {_SIMP_SCSI_COMM_REC_BUF_SIZE
               16'4000, _SIMP_SCSI_TRANS_REC_BUF_SIZE 16'1000, 1, V},
               V a new variable that is also kept in the global
               D_ScsiInterruptStr; and klb_body_blt_io.psl.c
               kblt_b_scsi_init (2219-2275, the full one): the report
               vector is a new variable kept in D_ScsiSelectVect (PIM/s
               gives {0,0,0} instead).  The register order (Obj, then the
               report variable, then Info) is VPIM's.  The allocation
               order here (the report variable, Info's variable, then the
               vector) is the held words' (VPIM allocates the vector
               before Info's variable); NOT discriminated, the variables
               and the vector come off different free lists (R19, f4p).
  HELD-SOURCE  PIMOS src/bios/boot/scsi_conf.kl1 (scsi_where's stand-in
               and its grammar: [{Cluster, Processor, SCSI_PORT,
               MY_UNIT}]; the default and the one-FEP clauses give
               [{0,0,0,6}]); VPIM kblt_b_simple_scsi_where builds the
               list cell first, then the 4-vector.
  HELD-SOURCE  pimmcsp##csp_system_address_table mreg/2: (10 : 0) is
               peno, plain cell a4 pecx, a5 pecy; csp_sys_init puts peno
               (@3ae-3bd, one_of_pe's pe_number) and pecx / pecy
               (@139-150, the parameters of the same names).
  INFERENCE    the cells the firmware keeps VPIM's two globals in:
               D_ScsiSelectVect at (10 : 63), D_ScsiInterruptStr at
               (10 : 61) (16'63, 16'61: not among the 61 '(10 : N)' names
               of the CSP's table, which stop at dmfp 16'4f; PIMM.PARAM's
               area-5 map leaves A:000040-00006F unnamed).
  INFERENCE    peno in VPIM's cluster field (PE and device 0): PIM/m has
               no clusters; the shift is 16 as VPIM's _SHIFT_LEN_16.
  INFERENCE    PMPF (the Pseudo-Multi-PSI flag, pu.FLAG_CONDS 1a) set:
               the pseudo machine's one FEP, scsi_conf.kl1's default
               clause [{0,0,0,6}], whatever pecx / pecy hold.
  NOT MODELLED scsi_where on a machine of more than one PE with PMPF
               clear (the mesh's SCSI layout: no held source gives it;
               the held words' lists are OBSERVED in synth_scsi.py).

Second milestone (2026-12-06; ref/pu/readme/family_d.md "second
milestone"): scsi_command, scsi_abort, scsi_reset, scsi_bus_reset.
  HELD-SOURCE  VPIM klb_body_blt_io.psl.c: kblt_b_scsi_command (69-...,
               i_ScsiCommandExceptionCheck 401-700: Unit 0..7, LUN
               0..2047, the CDB an 8-bit string of 5, 9 or 11 bytes
               (f_scsi_ope.psl.c f_IfScsiInvalidPhysicalCommandLength),
               Length 0.._MAX_LEN_OF_TRANS_DATA_IN_COMMAND and at most the
               data string's length (less DataPos unless Direction 0),
               Direction 0..2, Data an 8-bit string, DataPos 0..its
               length; an unbound operand or element suspends, the
               D-code goal); kblt_b_scsi_abort (1859, its check 1996: SCSI
               and ID integers; NewSCSI := SCSI); kblt_b_scsi_reset (2045,
               its check 2130: Unit 0..7, LUN 0..2047; NewSCSI := SCSI);
               kblt_b_scsi_bus_reset (2428, its check 2541: a 4-vector
               {Node, PE, Port, ID}).
  INFERENCE    the length limit is 16'4000 (scsi_init's
               _SIMP_SCSI_COMM_REC_BUF_SIZE), not the full VPIM's 16000:
               the PIM/s value, as scsi_init's Info.
  NOT MODELLED scsi_command's accepted path (the command record and its
               queues: no contract gives the PIM/m layout; the held
               record is OBSERVED in synth_scsi.py), every exception
               (the firmware's 1924 is not run anywhere) and every
               suspension.  pimf classifies each case (command_class) and
               raises Unreached naming the class; synth_scsi.py compares
               the class with the held words' exit.  scsi_abort / _reset
               model only a machine with no command pending (the held
               pool init's empty queues); scsi_bus_reset only the arm that
               changes nothing (four stub calls 6660 on the held words).

Every arm here is SYNTHETIC (ref/pu/synth_scsi.py: a pimf pre-state with
the instruction and the parameter cells replaced, labelled SYNTHETIC and
MODEL-STARTED); the boot meets these kinds only at instruction 195,117,227
and later (tools/boot_census/full_kinds.tsv), past u3e.
"""
import pimf
from pimf import routine, Unreached, M32, INT, REF, LIST, NIL, fmt

VECT4 = 0x18                    # VECT4o (asm/kbn.py TAGS)
PENO = 0xa0000000               # (10 : 0), peno
SELECT_VECT = 0xa0000063        # (10 : 63), VPIM's D_ScsiSelectVect (INFERENCE)
INTERRUPT_STR = 0xa0000061      # (10 : 61), VPIM's D_ScsiInterruptStr (INFERENCE)
PECX, PECY = 0xa4, 0xa5         # plain cells (csp_system_address_table)
COMM_REC_BUF = 0x4000           # VPIM _SIMP_SCSI_COMM_REC_BUF_SIZE
TRANS_REC_BUF = 0x1000          # VPIM _SIMP_SCSI_TRANS_REC_BUF_SIZE
EXT_IDENTIFY = 1                # VPIM: the extended Identify message usable
SCSI_UNIT = 6                   # scsi_conf.kl1: MY_UNIT 6
SHIFT_CL = 16                   # VPIM _SHIFT_LEN_16 (the cluster field)


def vector4(m):
    """a 4-cell record off (10 : 4), f4p (pimf's popn, HELD at put_vector_N);
    an empty list's refill not modelled"""
    if m.M(0xa0000004)[0] == pimf.ATOM:
        raise Unreached('%s: f4p empty, the sized refill not modelled' % m.name)
    return m.popn(4)


def new_variable(m):
    """a variable cell off R19, {REFo, cell} (VPIM s_AllocVariable; pimf's
    pop1, HELD at set_variable)"""
    return (REF, m.pop1())


@routine('scsi_init')
def scsi_init_6153(m):
    """scsi_init(^Obj, ^TargetInterruptVector, ^Info): A[x], A[y], A[z]"""
    peno = m.M(PENO)
    shift = 8 if 'scsi_obj_shift8' in pimf.INJECTED else SHIFT_CL
    tag = INT if 'scsi_obj_int_tag' in pimf.INJECTED else peno[0]     # (10 : 0)'s own tag
    m.setA(m.x, (tag, (peno[1] << shift) & M32))
    rep = new_variable(m)
    m.setA(m.y, rep)
    sel, intr = SELECT_VECT, INTERRUPT_STR
    if 'scsi_mailbox_swap' in pimf.INJECTED:
        sel, intr = intr, sel
    m.setM(sel, rep)
    var = new_variable(m)
    m.setM(intr, var)
    v = vector4(m)
    sizes = (16000, 4000) if 'scsi_info_vpim' in pimf.INJECTED else (COMM_REC_BUF, TRANS_REC_BUF)
    for i, e in enumerate(((INT, sizes[0]), (INT, sizes[1]), (INT, EXT_IDENTIFY), var)):
        m.setM(v + i, e)
    m.setA(m.z, (VECT4, v))


@routine('scsi_where')
def scsi_where_61b2(m):
    """scsi_where(^Info): A[x] := [{0, 0, 0, 6}] on the pseudo machine
    (PMPF set) or a machine of one PE; otherwise not modelled"""
    if not m.s.flags.get('PMPF'):
        pecx, pecy = m.M(PECX), m.M(PECY)
        if (pecx[1], pecy[1]) != (1, 1):
            raise Unreached('scsi_where: a mesh of %d x %d PEs (the SCSI layout: no held source)'
                            % (pecx[1], pecy[1]))
    c = m.pop2()
    v = vector4(m)
    unit = 0 if 'scsi_where_unit0' in pimf.INJECTED else SCSI_UNIT
    for i, e in enumerate((0, 0, 0, unit)):
        m.setM(v + i, (INT, e))
    m.setM(c, (VECT4, v))
    m.setM(c + 1, NIL)
    m.setA(m.x, (LIST, c))
    if 'scsi_where_w10_off' not in pimf.INJECTED:
        # F4 thirty-third milestone: 61b5 MAR1 := a4, 61b6 MDR2 := [a4],
        # 61c4 W10 := it (mekbn rtl): pecx (OBSERVED {INT, 1}, ipl:boot/0
        # 191744716).  Injection 'scsi_where_w10_off'
        m.w10 = m.M(PECX)


# -- second milestone: scsi_command, scsi_abort, scsi_reset, scsi_bus_reset --
MAX_UNIT, MAX_LUN = 7, 2047             # VPIM _SCSI_MAX_UNIT_NUMBER / _SCSI_MAX_LUN
CDB_LENGTHS = (5, 9, 11)                # VPIM f_IfScsiInvalidPhysicalCommandLength
MAX_LENGTH = COMM_REC_BUF               # INFERENCE: the PIM/s size (VPIM's full 16000)
STRG8 = 8


def _sderef(m, w):
    from guards import sderef
    return sderef(m, w)[0]


def _string8(m, w):
    """the byte length of an 8-bit string word, else None"""
    from vector import string_parts
    if w is None or w[0] & ~1 != pimf.STRG:
        return None
    size, n = string_parts(m, w)
    return n if size == STRG8 else None


def _int(w, lo, hi):
    """'ref' / 'illegal' / 'range' / None (fine) for an element"""
    if w is None:
        return 'ref'
    if w[0] != INT:
        return 'illegal'
    v = w[1] - (1 << 32) if w[1] & 0x80000000 else w[1]
    return 'range' if not lo <= v <= hi else None


def command_class(m):
    """VPIM's classification of scsi_command(SCSI, InVect, ...):
    ('exception', 'illegal' | 'range', position) / ('suspend',) /
    ('accepted',).  The positions are VPIM's: 0 SCSI, 1 InVect (and its
    elements)."""
    from vector import vector_parts
    scsi = _sderef(m, m.A(m.x))
    if scsi is None:
        return ('suspend',)
    if scsi[0] != INT:
        return ('exception', 'illegal', 0)
    v = _sderef(m, m.A(m.y))
    if v is None:
        return ('suspend',)
    parts = vector_parts(m, v)
    if parts is None or parts[1] != 7:
        return ('exception', 'illegal', 1)
    base = parts[0]
    e = [_sderef(m, m.M(base + i)) for i in range(7)]
    for i, (lo, hi) in ((0, (0, MAX_UNIT)), (1, (0, MAX_LUN))):
        r = _int(e[i], lo, hi)
        if r:
            return ('suspend',) if r == 'ref' else ('exception', r, 1)
    if e[2] is None:
        return ('suspend',)
    n = _string8(m, e[2])
    if n is None:
        return ('exception', 'illegal', 1)
    if n not in CDB_LENGTHS and 'scsi_cmd_no_cdb_check' not in pimf.INJECTED:
        return ('exception', 'range', 1)
    r = _int(e[3], 0, MAX_LENGTH)
    if r:
        return ('suspend',) if r == 'ref' else ('exception', r, 1)
    r = _int(e[4], 0, 2)
    if r:
        return ('suspend',) if r == 'ref' else ('exception', r, 1)
    if e[5] is None:
        return ('suspend',)
    dl = _string8(m, e[5])
    if dl is None:
        return ('exception', 'illegal', 1)
    if e[3][1] > dl:
        return ('exception', 'range', 1)
    # VPIM 638-656: DataPos < 0, or b_IfRangeOver (>=) the data length
    # unless DataPos is 0 (a 0-length string at position 0 is no exception)
    r = _int(e[6], 0, 0x7fffffff)
    if not r and e[6][1] >= dl and e[6][1] != 0:
        r = 'range'
    if r:
        return ('suspend',) if r == 'ref' else ('exception', r, 1)
    if e[4][1] != 0 and e[3][1] > dl - e[6][1]:
        return ('exception', 'range', 1)
    return ('accepted',)


# Third milestone (2026-12-06): the accepted command's outputs as VPIM's
# PIM/s firmware gives them (kblt_b_simple_scsi_command,
# klb_body_blt_simple_io.psl.c 29-320, HELD-SOURCE): the simple SCSI
# completes INQUIRY (CDB byte 12h) and TEST UNIT READY (00h) at once, the
# FEP being unit 7 LUN 0 (_SIMPLE_SCSI_FEP_UNIT_NUM / _LUN_NUM): to the FEP,
# INQUIRY gives TransferredLength 6 ("due to PIMOS 3.2 bug") and Result 0,
# TEST UNIT READY Result 0; to another unit both give TransferredLength 0
# and Result _SIMPLE_SCSI_TIME_OUT 0x00020d00 (detail 2, completion 0d).
# Any other command with Direction 2 (data in) leaves its outputs to
# unifiers the FEP's reply binds later ('deferred'); with Direction 0 / 1
# it sends the data to the FEP (send_data_to_fep, whatever the unit) and
# gives TransferredLength := Length, Result 0.  ID is 0 and NewSCSI the
# SCSI operand throughout.  synth_scsi.py compares these values with the
# held words' outputs (the {COD, 210} goals' values); pimf's step still
# raises Unreached for the accepted class (the held words' record, goals
# and queues have no contract).
SIMPLE_TIME_OUT = 0x00020d00
SIMPLE_FEP_UNIT, SIMPLE_FEP_LUN = 7, 0
INQUIRY, TEST_UNIT_READY = 0x12, 0x00
DIR_DATA_IN = 2


def _cdb0(m, w):
    """the CDB string's first byte"""
    return m.M(w[1] + 1)[1] >> 24 & 255


def simple_outputs(m):
    """VPIM's PIM/s outputs of an accepted scsi_command: a dict over
    NewData / TransferredLength / ID / Result / NewSCSI, each a word or
    the strings 'data' (the Data string itself), 'data+inquiry' (the Data
    string with VPIM's five Inquiry bytes written in) or 'deferred'."""
    from vector import vector_parts
    scsi = _sderef(m, m.A(m.x))
    base = vector_parts(m, _sderef(m, m.A(m.y)))[0]
    unit, lun, cdb, length, direction = (_sderef(m, m.M(base + i)) for i in range(5))
    fep = unit[1] == SIMPLE_FEP_UNIT and lun[1] == SIMPLE_FEP_LUN
    time_out = (INT, SIMPLE_TIME_OUT) if 'scsi_simple_time_out_0c' not in pimf.INJECTED \
        else (INT, 0x00020c00)
    out = {'ID': (INT, 0), 'NewSCSI': scsi}
    op = _cdb0(m, cdb)
    if op == INQUIRY:
        out.update(NewData='data+inquiry' if fep else 'data', TransferredLength=(INT, 6 if fep else 0),
                   Result=(INT, 0) if fep else time_out)
    elif op == TEST_UNIT_READY:
        out.update(NewData='data', TransferredLength=(INT, 0), Result=(INT, 0) if fep else time_out)
    elif direction[1] == DIR_DATA_IN:
        out.update(NewData='deferred', TransferredLength='deferred', ID='deferred', Result='deferred')
    else:
        out.update(NewData='data', TransferredLength=length, Result=(INT, 0))
    return out


@routine('scsi_command')
def scsi_command_6030(m):
    """scsi_command(SCSI, {Unit, LUN, CDB, Length, Dir, Data, DataPos},
    ^NewData, ^TransferredLength, ^ID, ^Result, ^NewSCSI): classified
    (see the header); the accepted TEST UNIT READY to the FEP runs
    fep_command (F4 ninth milestone) when the network table is laid"""
    c = command_class(m)
    if c == ('accepted',) and 0xa1 in m.s.mem and 'scsi_fep_off' not in pimf.INJECTED:
        return fep_command(m)
    raise Unreached('scsi_command: %s (not modelled)' % ' '.join(str(x) for x in c))


# -- F4 ninth milestone (2026-12-09, decision 13 "Held path"): the accepted
# command handed to the FEP (unit 7), OBSERVED on the held words at boot0's
# instruction 377 (f4_count, 576 words: 6030-6073 the checks, 61f4-6201 the
# pool's pop, 6074-608d the record, 608e-609e the three goals (3320, 3d6a,
# the third with R1b's refill 3380), 60a3-60a9 the vector freed (626e,
# 6281: 33b7 / 33b8), 60b6 -> 65f5 -> 6662 / 666a -> 468d (the packet
# builder: the first packet) -> 6671 -> 65fd (the record onto (10 : 5c)),
# 60b7 -> 6000 -> 60b8 -> 6605 -> 667d / 668f -> 468d (the second packet),
# 60b9 -> 6017 -> 60aa / 60b5 (the end)).  The layout has no contract:
# every cell below is what the held words write (OBSERVED, one case: TEST
# UNIT READY, unit 7, LUN 0, CDB of 5 zero bytes, Length 0, Direction 0,
# DataPos 0, the 7-vector long and MRB off); any other command raises.
#   the record (off (10 : 5d), 61f4-6201; W19 := {ATOMx, rec}):
#     c00 {ATOM, 0} (6074's {ATOMo, R06}), c01 {ATOM, 0}, c02 {INT, 5}
#     (EM1 5), c03 R13, c04 / c05 / c06 the three goals {HOOK, goal}
#     (6096 / 609a / 609e), c07 Data, c08 R12, c09 Unit, c0a LUN, c0b {INT, 0}, c0c the
#     CDB's byte count + 1 (607e after 60fe's count 5: the + 1 NOT
#     discriminated, one CDB length run), c0d Length, c0e Direction, c0f
#     DataPos, c10 {INT, 0} (EM1 0), c11 {INT, 0} (6083 'as1_2 and YR':
#     NOT discriminated), c12 / c13 {INT, 0}, c14 {INT, c} (EM1 c), c15
#     {INT, 0}, c17.. the CDB string's body words (608c-608d); c16 not
#     written.  The vector's elements are written back dereferenced (6039-
#     606b).
#   the goals (3d6a-3d78, as merger_vector's): each a new variable off R19
#     and a record off R1b, {GOAL, 2}, a1 {ATOM, 0}, a2 {REFo, var},
#     {COD, 210}, {INT, ffffffff}, R13, a15 {ATOM, 0}; crr - 1, R16 + 1
#     each; NOT enqueued (they wait in the record for the reply).  NewData,
#     TransferredLength and Result are the three variables, ID {INT, rec},
#     NewSCSI the SCSI operand.
#   the vector freed (MRB off): its body (7 cells) onto (10 : 7), then its
#     header onto (10 : 3), each pushed with the list head's tag.
#   the two packets to the host (PE -1's entry, [a1] - 4: f4_count's
#     F4_STROP 'fep_pkt_*'): 00 ff 1d 06 c0 00 00 (c0: the IDENTIFY message
#     of LUN 0, INFERENCE) and 00 ff 1d 02 00 07 00 00 00 00, one byte a
#     word at the entry's write pointer, the first | 100, the last | 180
#     (the held CSP's write_packet layout; its read_receive_buffer reads
#     them back at the entry, the marks not tested there: psi/csp_to_fep.py); (10 : 2c) := ff, (10 : 2e) := 7, (10 :
#     2f) := the write pointer's cell; R03 := the second packet's start -
#     8 (the byte loop's lc, 4764 / 66a4 / 66a7).  The bytes are OBSERVED
#     constants of this one command, not a CDB encoding (NOT modelled).
#   the record onto (10 : 5c) (65e8-65ed: {ATOMx, rec}, its c00 := the old
#     head); R0e := {INT, 0}; R04 := pc + 3, the next instruction pc + 2.
# F4 nineteenth milestone (2026-12-11): the general command, OBSERVED on a
# second case (ipl:boot/0's scsi_command at e0003a82: WRITE(6), unit 7,
# LUN 0, the CDB string 0a 00 00 00 48 (5 bytes), Length 48, Direction 1,
# Data an 8-bit string of 16384 bytes, DataPos 0; 610 held words) and read
# off the held words (mekbn --rtl, the cycles' register writes), so the
# packets are built from the record, not taken as constants:
#   the record: c0c := the CDB length + 1 (607e; 5 + 1 on both cases run,
#     the + 1 NOT discriminated: VPIM's CDB is 5, 9 or 11 bytes); c17..
#     the CDB string's body words, as many as its descriptor counts
#     (608b-608d).  Direction 1 (608e-6090 -> 60ec): Length bytes of Data
#     from word DataPos >> 2 copied into c1c.. (60ee-60f5: ((Length +
#     (DataPos & 3) - 1) >> 2) + 1 words).
#   every packet (468d-46ce, 4755-4765, 473b-4745): [00 | 100, ff (the
#     host, PE -1), 1d (the SCSI type, R05 at 6672), phase] + body +
#     [[(10 : 0)] (473d: peno, read, not a constant), 00 | 180 (R0c)].
#   1. identify (65f5: unit 7 -> 6662: (10 : 5c) empty -> 666a): phase 06,
#     body [c0 + LUN] (666c-666f; LUN < 4, only LUN 0 run).
#   2. command (6605 -> 667d): phase 02, body [W1b 0, W1a [c0c] + 1] +
#     W1c words from c17, W1c = ([c0c] + 1 >> 2) + ([c0c] & 3 != 0)
#     (6685-668c; only [c0c] 6 run: the rule NOT discriminated).
#   3. data out, only for Direction 1 (6606-660a: [c0e] - 1 zero -> the
#     dispatch 6011 -> 660e -> 668f): phase 00, body [W1b [c11] & 3, W1a
#     Length] + W1c words from c1c, W1c = (Length + W1b + 3) >> 2 (6692-
#     6698); then c10 := Length (66a1-66a3, the bytes sent).
#   each packet's room test (46c4-46c7) compares the entry's limit - wp with
#     W1d: 8, [c0c] + 7, W1c + 7 (the no-room arm 469e NOT run; the
#     ninth milestone's floor of 50 dropped at the thirtieth, _host_packet).
#   R03 := the last packet's start - (its length - 2) (the byte loop's lc).
# A third case (instruction 4556: READ(6) 08 20 00 40 00, LUN 1, Length
# 4000, Direction 2, 455 held words): identify c1; Direction 2 sends no
# data packet (6606's other arm, as Direction 0); the WRITE's record still
# on (10 : 5c), so 6662-6668 also queue the record on (10 : 56) (6242).
# Not run, so raised: LUN > 1, DataPos != 0, a Length not a multiple of 4
# or 0 with Direction 1, a CDB of other than 5 bytes, a Data string not
# 8-bit, the queue (10 : 56) not empty when it is needed, a unit other
# than 7 (65f8's other arm 6602).
FEP_UNIT = 7
HOST_FIRST, HOST_LAST = 0x100, 0x180
SCSI_TYPE, HOST_PE = 0x1d, 0xff
PH_DATA_OUT, PH_COMMAND, PH_IDENTIFY = 0x00, 0x02, 0x06
IDENTIFY = 0xc0
CDB_AT, DATA_AT = 0x17, 0x1c
CMD_LIST, DONE_LIST = 0xa000005d, 0xa000005c
BUSY_HEAD = 0xa0000056
NCAB = 0xa1
ROOM_FLOOR = 0x50
# The TEST UNIT READY instance of the general frames above (identify c0,
# then the command packet [0, c0c + 1 = 7] and the all-zero CDB), the
# packets' bytes without the tail, as the ninth milestone OBSERVED them.
# fep_send builds them from the record now; this copy is the pin
# psi/test_csp_to_fep.py compares with what the held CSP's send_to_FEP
# reads (the boot0 run checks fep_send against the held words at 377).
FEP_PACKETS = ((0x00, 0xff, 0x1d, 0x06, 0xc0, 0x00, 0x00),
               (0x00, 0xff, 0x1d, 0x02, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00))


def _make_goal(m, var):
    """a {COD, 210} goal off R1b holding the variable (3d6a-3d78)"""
    head = m.R(0x1b)
    a = head[1]
    link = m.M(a)
    if link[0] == pimf.ATOM:
        pimf.refill_records(m)          # 3d74 -> 3380
    else:
        m.setR(0x1b, link)
    m.setM(a, (pimf.GOAL, 2))
    m.setM(a + 1, (pimf.ATOM, 0))
    m.setM(a + 2, (REF, var))
    m.setM(a + 12, (pimf.COD, 0x210))
    m.setM(a + 13, (INT, M32))
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, (pimf.ATOM, 0))
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    return head


def _push(m, head, cell):
    h = m.M(head)
    m.setM(cell, h)
    m.setM(head, (h[0], cell))


def _host_packet(m, phase, body, w1d):
    """one packet into the host's entry (468d-46ce, 4755-4765, 473b-4745):
    the header, the body cells as given, the tail -> (its start, its length)"""
    entry = (m.M(NCAB)[1] - 4) & M32
    start, limit, wp = m.M(entry)[1], m.M(entry + 1)[1], m.M(entry + 2)[1]
    # F4 thirtieth milestone (OBSERVED ipl:boot/0 28153517, limit - wp =
    # 44h, W1d 8: the held words take 46c9 on, not 469e): the room test
    # 46c4-46c7 compares limit - wp with W1d alone.  46c4 tests exsw01
    # (CNDF 7 EM1 16), which this path's own 4690 sets (MCF 1 EM1 0a sub
    # 16, as start_shoen's 4697), so 46c5's 'call 46d5 if not cond' (W1d
    # := 50) is not taken on the host path: the ninth milestone's floor of
    # 50 was OURS.  HELD path; the floor's other arm NOT run.  Injection
    # 'host_room_floor' (the floor kept)
    need = max(w1d, ROOM_FLOOR) if 'host_room_floor' in pimf.INJECTED else w1d
    if limit - wp < need or not start <= wp:
        raise Unreached('scsi_command: the host entry has no room (469e arm, not run)')
    tail = 0 if 'scsi_fep_tail_const' in pimf.INJECTED else m.M(PENO)[1]
    cells = [0x00, HOST_PE, SCSI_TYPE, phase] + list(body) + [tail, 0x00]
    m.setM(0xa000002c, (INT, HOST_PE))
    m.setM(0xa000002f, (INT, entry + 2))
    for i, b in enumerate(cells):
        mark = HOST_FIRST if i == 0 else HOST_LAST if i == len(cells) - 1 else 0
        m.setM(wp + i, (INT, b | mark))
    # 46cd / 46ce: (10 : 2e) := W10 as the caller left it (scsi_command's
    # 603a: the unit; the reply arm's: the next goal's code, 2172); 4742 /
    # 4743 then W10 := [(10 : 2e)] (OBSERVED: the WRITE's three packets, the
    # READ sent from COMMAND COMPLETE).  Injection 'scsi_fep_w10_7' (the
    # ninth milestone's constant 7)
    w10 = (INT, 7) if 'scsi_fep_w10_7' in pimf.INJECTED else m.w10
    m.setM(0xa000002e, w10)
    m.setM(entry + 2, (INT, wp + len(cells)))
    return wp, len(cells)


def _fep_shape(m, v, e):
    """None, or why this accepted command is not one the held words ran"""
    from vector import vector_parts, string_parts
    unit, lun, cdb, length, direction, data, datapos = e
    # (a VECTx too: F4 twenty-third milestone, OBSERVED MODEL-STARTED
    # f4_segments 1282 / 2023, the vector read through 34a1's shared walk;
    # injection 'scsi_cmd_vectx_off')
    if not (v[0] == pimf.VECT or v[0] == pimf.VECT | 1 and 'scsi_cmd_vectx_off' not in pimf.INJECTED) \
            or vector_parts(m, v)[1] != 7:
        return 'the command vector'
    if unit[0] == INT and unit[1] != FEP_UNIT and 'scsi_absent_off' not in pimf.INJECTED:
        if any(m.M(a)[0] != pimf.ATOM for a in (DONE_LIST, 0xa0000054, BUSY_HEAD, 0xa0000058)):
            return 'a unit other than 7 with a command queued (6311)'
    elif unit != (INT, FEP_UNIT):
        return 'a unit other than 7 (65f8 -> 6602)'
    if lun[0] != INT or not 0 <= lun[1] <= 1:
        return 'LUN %s (only LUN 0 and 1 run: identify c0 + LUN; 666d LUN - 4)' % fmt(lun)
    if m.M(DONE_LIST)[0] != pimf.ATOM and m.M(BUSY_HEAD)[0] != pimf.ATOM:
        return '(10 : 5c) and the queue (10 : 56) both not empty (624c-624d not run)'
    if cdb[0] & ~1 != pimf.STRG or string_parts(m, cdb) != (8, 5):
        return 'a CDB of other than 5 bytes'
    if direction not in ((INT, 0), (INT, 1), (INT, 2)):
        return 'Direction %s' % fmt(direction)
    if datapos != (INT, 0):
        return 'DataPos %s' % fmt(datapos)
    if length[0] != INT:
        return 'Length %s' % fmt(length)
    if direction == (INT, 1):
        if length[1] == 0 or length[1] & 3:
            return 'Length %d with Direction 1' % length[1]
        if data[0] & ~1 != pimf.STRG or string_parts(m, data)[0] != 8 or \
                string_parts(m, data)[1] < length[1]:
            return 'Data not an 8-bit string of Length bytes'
    return None


def fep_command(m):
    from vector import vector_parts
    v = _sderef(m, m.A(m.y))
    base, n = vector_parts(m, v)
    e = [_sderef(m, m.M(base + i)) for i in range(7)]
    unit, lun, cdb, length, direction, data, datapos = e
    why = _fep_shape(m, v, e)
    if why:
        raise Unreached('scsi_command: accepted %s: %s (not run)'
                        % (' '.join(fmt(w) for w in e), why))
    clen = 5
    cdesc = m.M(cdb[1])
    words = [m.M(cdb[1] + 1 + k) for k in range(cdesc[1] & 0xffffff)]
    for i in range(7):
        m.setM(base + i, e[i])
    rec_w = m.M(CMD_LIST)
    rec = rec_w[1]
    if rec_w[0] & ~1 == pimf.ATOM:
        raise Unreached('scsi_command: the command-record pool (10 : 5d) empty')
    m.setM(CMD_LIST, m.M(rec))
    # (only a data-in command copies, direction 2, the buffer the FEP
    # writes; a data-out one (direction 1, 72 bytes) keeps the shared
    # string: F4 twenty-third milestone, OBSERVED MODEL-STARTED
    # f4_segments 1282, INFERENCE; injection 'scsi_copy_out_too')
    if data[0] == pimf.STRG | 1 and 'scsi_copy_off' not in pimf.INJECTED \
            and (direction != (INT, 1) or 'scsi_copy_out_too' in pimf.INJECTED):
        # F4 twenty-first milestone, item 1 (OBSERVED f4_segments 1282 /
        # 2000, the 4001-cell buffer string with its MRB on; HELD 6104-6110,
        # 610b f4_count 'scsi_copy_jmpf8' / 'scsi_copy_cnd1', INFERENCE): a
        # shared Data string is copied first, header and body, L + 1 cells
        # off the heap top R1f (1ee7), and the record holds the copy
        # {STRGo, it} (VPIM's MRB-on copy before a destructive use).
        # Only the heap-top copy run.  Injection 'scsi_copy_off'
        nc = (m.M(data[1])[1] & 0xffffff) + 1
        hp = m.R(0x1f)
        new = hp[1]
        for k in range(nc):
            m.setM(new + k, m.M(data[1] + k))
        m.setR(0x1f, (hp[0], new + nc))
        data = (pimf.STRG, new)
        e[5] = data
    c0c = clen + 1
    fields = {0: (pimf.ATOM, 0), 1: (pimf.ATOM, 0), 2: (INT, 5), 3: m.R(0x13), 7: data,
              8: m.R(0x12), 9: unit, 0xa: lun, 0xb: (INT, 0), 0xc: (INT, c0c),
              0xd: length, 0xe: direction, 0xf: datapos, 0x10: (INT, 0), 0x11: (INT, 0),
              0x12: (INT, 0), 0x13: (INT, 0), 0x14: (INT, 0xc), 0x15: (INT, 0)}
    for k, w in fields.items():
        m.setM(rec + k, w)
    for k, w in enumerate(words):
        m.setM(rec + CDB_AT + k, w)
    data_out = direction == (INT, 1) and 'scsi_fep_data_off' not in pimf.INJECTED
    if data_out:
        nw = ((length[1] - 1) >> 2) + 1          # 60f2-60f3, DataPos 0
        for k in range(nw):
            m.setM(rec + DATA_AT + k, m.M(data[1] + 1 + k))
    outs = []
    for k in range(3):
        var = m.pop1()
        tag = REF if 'scsi_fep_goal_ref' in pimf.INJECTED else pimf.HOOK
        m.setM(rec + 4 + k, (tag, _make_goal(m, var)[1]))
        outs.append((REF, var))
    w4 = m.M(m.pc + 1)[1]
    tl, ident, result, newobj = w4 >> 24 & 255, w4 >> 16 & 255, w4 >> 8 & 255, w4 & 255
    obj = m.A(m.x)
    m.setA(m.z, outs[0])
    m.setA(tl, outs[1])
    m.setA(ident, (INT, rec))
    m.setA(result, outs[2])
    m.setA(newobj, obj)
    m.w10 = unit                        # 603a W10 := Unit (read at 46cd)
    if v[0] & 1 == 0:
        # 33a9 / 33a1 -> 33b6: the new head is {VECT0x, cell} whatever the
        # old head's tag (OBSERVED here: (10 : 3) held a 06-tagged head; the
        # TUR case's heads were VECT0x already)
        h = m.M(v[1])
        for head, cell in ((0xa0000000 + n, h[1]), (0xa0000003, v[1])):
            m.setM(cell, m.M(head))
            m.setM(head, (pimf.VECT0x if 'scsi_fep_free_tag_old' not in pimf.INJECTED
                          else m.M(head)[0], cell))
    elif 'scsi_cmd_vectx_off' in pimf.INJECTED:
        raise Unreached('scsi_command: the vector MRB on (not freed), not run')
    # (a VECTx, shared: not freed; F4 twenty-third milestone, OBSERVED
    # MODEL-STARTED f4_segments 1282 / 2023)
    if unit != (INT, FEP_UNIT):
        absent_unit(m, rec)
        return
    # (10 : 5c) / (10 : 56) empty = {ATOM, 0}; a record held = {ATOMx, rec}
    if m.M(DONE_LIST)[0] != pimf.ATOM and 'scsi_fep_queue_off' not in pimf.INJECTED:
        # 6662-6668 -> 6242-624b, 624e: (10 : 5c) holds a command already
        # (the bus is the FEP's), so the record waits on the queue (10 : 56)
        # / (10 : 57) (head / tail; only the empty queue's arm run): [56] :=
        # [57] := {ATOMx, rec}, [rec] := {ATOM, 0}, [rec + 1] := {INT, 56's
        # cell}; 6669 (f4_count 'fep_busy_cnd') -> 65fb -> 6600: nothing
        # sent (60b7 -> 6007); R03 is the last one-cell pop's lc (3321's
        # 13), R0e := 0
        m.setM(BUSY_HEAD, (pimf.ATOMx, rec))
        m.setM(rec, (pimf.ATOM, 0))
        m.setM(rec + 1, (INT, BUSY_HEAD))
        m.setM(BUSY_HEAD + 1, (pimf.ATOMx, rec))
        # (F4 twenty-first milestone, OBSERVED ipl:boot/0 20355: when the
        # last pop took R19's refill, 3324 -> 3365-336a, R03 is the refill's
        # lc, -1; injection 'scsi_queue_r03_13')
        refilled = getattr(m, 'last_pop_refilled', False) \
            and 'scsi_queue_r03_13' not in pimf.INJECTED
        m.setR(3, (INT, pimf.M32 if refilled else 0xd))
        # R0e is left (F4 thirty-third milestone, OBSERVED ipl:boot/0
        # 199289480 with the timer's word in it: this arm's words do not
        # reach 65ff / 660d).  Injection 'scsi_queue_r0e' (:= 0, the old rule)
        if 'scsi_queue_r0e' in pimf.INJECTED:
            m.setR(0xe, (INT, 0))
        m.setR(4, (pimf.COD, m.pc + 3))
        m.npc = m.pc + 2
        return
    fep_send(m, rec)
    m.setR(0xe, (INT, 0))
    m.setR(4, (pimf.COD, m.pc + 3))
    m.npc = m.pc + 2


def absent_unit(m, rec):
    """F4 thirty-third milestone (OBSERVED ipl:boot/0 191747837, TEST UNIT
    READY to unit 0, HELD 65f5-65f9 6602-6604, 60c4 60c6 6660 60c7-60c9
    6380-639d, 60ca 630b 6214-621d 622c-6234 60cb 6311 ..; GMI clear, OURS:
    f4_count): a unit that is not the FEP's has no path to a device in the
    held words: c13 := 2 (6603) and the record completes at once (6380):
    the three goals get their first arguments, Data (c07), the Result c13 <<
    16 | c14 << 8 | c12 (20c00: completion code c, the select time-out of
    VPIM's _SCSI table as synth_scsi's OUTPUTS) and the transferred count c10,
    and are pushed in that order (4d1a); the record goes back on (10 : 5d)
    (621c / 621d).  Injections 'scsi_absent_off' (the old raise),
    'scsi_absent_result' (VPIM's PIM/s 20d00)"""
    import shoen
    m.setM(rec + 0x13, (INT, 2))
    code = (2 << 16 | m.M(rec + 0x14)[1] << 8 | m.M(rec + 0x12)[1])
    if 'scsi_absent_result' in pimf.INJECTED:
        code = SIMPLE_TIME_OUT
    for k, w in ((4, m.M(rec + 7)), (6, (INT, code)), (5, m.M(rec + 0x10))):
        g = m.M(rec + k)[1]
        m.setM(g + 1, w)
        shoen._push_prio(m, g)
    _push(m, CMD_LIST, rec)
    m.setM(CMD_LIST, (INT, rec))
    refilled = getattr(m, 'last_pop_refilled', False)
    m.setR(3, (INT, pimf.M32 if refilled else 0xd))
    m.setR(0xe, (INT, 0))
    m.setR(4, (pimf.COD, m.pc + 3))
    m.npc = m.pc + 2


def fep_send(m, rec):
    """the packets of the command in record rec to the host (60b6-60bb:
    identify, the record onto (10 : 5c), the command, the data out), R03
    the last packet's lc (see the header)"""
    lun, length, direction = m.M(rec + 0xa), m.M(rec + 0xd), m.M(rec + 0xe)
    c0c = m.M(rec + 0xc)[1]
    data_out = direction == (INT, 1) and 'scsi_fep_data_off' not in pimf.INJECTED
    _host_packet(m, PH_IDENTIFY, [IDENTIFY + lun[1]], 8)
    _push(m, DONE_LIST, rec)
    m.setM(DONE_LIST, (pimf.ATOMx, rec))
    w1a = c0c + 1
    w1c = (w1a >> 2) + (1 if c0c & 3 else 0)
    if 'scsi_fep_cdb_const' in pimf.INJECTED:
        body = [0] * w1c                        # the ninth milestone's constants
    else:
        body = [m.M(rec + CDB_AT + k)[1] for k in range(w1c)]
    last = _host_packet(m, PH_COMMAND, [0, w1a] + body, c0c + 7)
    if data_out:
        off = m.M(rec + 0x11)[1] & 3
        nw = (length[1] + off + 3) >> 2
        last = _host_packet(m, PH_DATA_OUT, [off, length[1]]
                            + [m.M(rec + DATA_AT + k)[1] for k in range(nw)], nw + 7)
        if 'scsi_fep_sent_off' not in pimf.INJECTED:
            m.setM(rec + 0x10, length)
    m.setR(3, (INT, last[0] - (last[1] - 2)))


def _new_scsi(m, reg, last):
    """NewSCSI := SCSI; R03 := the position of the last operand the held
    words dereference (0d87 / 0d88 / 0d89 load R03 with 1 / 2 / 3,
    arith.int_operand_y's INFERENCE; these routines call them
    unconditionally: 612a / 612d, 6141 / 6144 / 6149, 6176)"""
    m.setA(reg, m.A(m.x))
    if 'scsi_no_r03' not in pimf.INJECTED:
        m.setR(3, (INT, last))


@routine('scsi_abort')
def scsi_abort_612a(m):
    """scsi_abort(SCSI, ID, ^NewSCSI): SCSI and ID integers (VPIM
    i_ScsiAbortExceptionCheck); with no command pending, NewSCSI := SCSI"""
    for w in (m.A(m.x), m.A(m.y)):
        d = _sderef(m, w)
        if d is None:
            raise Unreached('scsi_abort: suspend (not modelled)')
        if d[0] != INT:
            raise Unreached('scsi_abort: exception illegal (not modelled)')
    _new_scsi(m, m.z, 2)


@routine('scsi_reset')
def scsi_reset_6141(m):
    """scsi_reset(SCSI, Unit, LUN, ^NewSCSI), two cells (NewSCSI's
    register the second cell's top byte): VPIM i_ScsiResetExceptionCheck;
    with no command pending, NewSCSI := SCSI"""
    scsi = _sderef(m, m.A(m.x))
    if scsi is None or scsi[0] != INT:
        raise Unreached('scsi_reset: %s (not modelled)'
                        % ('suspend' if scsi is None else 'exception illegal'))
    for reg, hi in ((m.y, MAX_UNIT), (m.z, MAX_LUN)):
        r = _int(_sderef(m, m.A(reg)), 0, hi)
        if r:
            raise Unreached('scsi_reset: %s (not modelled)' % ('suspend' if r == 'ref' else
                                                               'exception ' + r))
    w4 = m.M(m.pc + 1)[1] >> (0 if 'scsi_reset_w4_low' in pimf.INJECTED else 24) & 255
    _new_scsi(m, w4, 3)
    # R04 := next (6150-6151: XR := R04, R04 := XR + 1 from the A stage's
    # pc + 1; HELD), not the END_WORD_R04 form
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


@routine('scsi_bus_reset')
def scsi_bus_reset_6176(m):
    """scsi_bus_reset({Node, PE, Port, ID}): VPIM
    i_ScsiBusResetExceptionCheck (a 4-vector; Node this cluster, ID 0..7);
    only the arm that changes nothing is modelled (PE, Port 0 and ID 6:
    the four stub calls of the held words)"""
    from vector import vector_parts
    v = _sderef(m, m.A(m.x))
    if v is None:
        raise Unreached('scsi_bus_reset: suspend (not modelled)')
    parts = vector_parts(m, v)
    if parts is None or parts[1] != 4:
        raise Unreached('scsi_bus_reset: exception illegal (not modelled)')
    e = [_sderef(m, m.M(parts[0] + i)) for i in range(4)]
    if any(w is None for w in e):
        raise Unreached('scsi_bus_reset: suspend (not modelled)')
    if any(w[0] != INT for w in e):
        raise Unreached('scsi_bus_reset: exception illegal (not modelled)')
    if not 0 <= e[3][1] <= MAX_UNIT:
        raise Unreached('scsi_bus_reset: exception range (not modelled)')
    if e[0][1] != m.M(PENO)[1]:
        # VPIM: Node in 0.._MAX_CLUSTER but not D_CL_Number (this cluster;
        # PIM/m's is peno, INFERENCE) -> illegal input
        raise Unreached('scsi_bus_reset: exception illegal (not modelled)')
    if e[1:] != [(INT, 0), (INT, 0), (INT, SCSI_UNIT)]:
        raise Unreached('scsi_bus_reset on %s: not modelled' % ', '.join(fmt(w) for w in e))
    m.setR(3, (INT, 1))                 # _new_scsi's R03 (6176 calls 0d87)
