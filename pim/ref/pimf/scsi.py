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
    only (see the header)"""
    c = command_class(m)
    raise Unreached('scsi_command: %s (not modelled)' % ' '.join(str(x) for x in c))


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
