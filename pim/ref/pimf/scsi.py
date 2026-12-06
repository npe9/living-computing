"""pimf: family (D) of docs/pu_fast_plan.md F3, the SCSI built-ins
(scsi_init, scsi_where; scsi_command NOT modelled).  See pimf.py for the
labels; ref/pu/readme/family_d.md for the write-up.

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
               the held words' lists are OBSERVED in synth_scsi.py),
               scsi_command / scsi_abort / scsi_reset / scsi_bus_reset.

Every arm here is SYNTHETIC (ref/pu/synth_scsi.py: a pimf pre-state with
the instruction and the parameter cells replaced, labelled SYNTHETIC and
MODEL-STARTED); the boot meets these kinds only at instruction 195,117,227
and later (tools/boot_census/full_kinds.tsv), past u3e.
"""
import pimf
from pimf import routine, Unreached, M32, INT, REF, LIST, NIL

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
    m.setA(m.x, (peno[0], (peno[1] << shift) & M32))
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
