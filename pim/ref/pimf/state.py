"""pimf's state: the PIM/m processor as the KL1 firmware keeps it, at a
KL1-B instruction boundary (docs/pu_fast_plan.md, "The approach", F1).

This module is the layout only (F2 and later import it); the routines
that change it are in pimf.py.  Every name below is the role the held
words give a register or cell, with its source label.

THE COMPARED STATE (pimf_vs_u3e.py compares all of it at each boundary)
  r     the register file R01..R1f by number, {n: (tag, value)}.  Roles
        (u3_goals / u2_append / setup decisions on the held words):
          R02 sp        structure pointer (put_*/set_*/write_* fill at it)
          R03           scratch result (compares, b_*)
          R04 pc        the KL1-B program counter, {COD, a} (pimf.fetch
                        writes a + 1, the A stage, as the harness does)
          R06           scratch
          R10 cgp       the current goal record (rassy 'cgp', U1)
          R11           the clause's alternative label (try_me_else)
          R12 cpr       the current priority (rassy 'cpr')
          R13           the foster parent {FPREC, a} (the shoen record)
          R14 gsp       the goal stack, the ready goals (rassy 'gsp')
          R15 crr       the reduction count (rassy 'crr')
          R16 ccc       the children count (rassy 'ccc'; MERGERS_IN_R16)
          R17 ssp, R18 sst   the suspension stack and its cache
          R19 fvp       the one-cell free list (rassy 'fvp'), each free
                        cell {VECT0x, next}, the last {ATOMo, 0}
          R1a           the two-cell free list (same chaining, step 2)
          R1b fgp       the free goal records (16 cells, rassy 'fgp')
          R1f hp        the heap top (rassy 'hp')
        A register (STALE) is a value the harness does not know: pimf
        holds the same marker, ST.STALE, and compares it as itself.
  an    the argument registers A0..A31, {n: (tag, value)} (pimm.py reg[])
  mem   the memory, {address: (tag, value)}: the image (code, atoms,
        modules), the goal's cells, the parameter block at a0000000
        ((10 : N), PU.param_base), the sized free list heads at 1a0 + N
        (f3p .. f256p, the CSP's names), the heap from ihp up
  w1f   W1f, the only work register live across a boundary (the boot's
        crr arm writes it, 20a8; the page loop of new_vector reads it):
        record_u3e / pimf_vs_u3e's poison probe shows every other W and
        MAR1/2, MDR1/2, XR, YR dead at every boundary.  It is rassy's
        'pstr'; bit 16 (10000) is set by enqueue_goal_with_priority's
        4d25 with slit_check, VPIM's _HIGH_PRIO_GOAL_EVENT (INFERENCE)
  istr  the special register istr (SREG_OURS: 0, OURS), read by the
        merger's 3c44
  flags SUSPF, the suspension flag (rassy 'cond' 20 / MCF set_ reset_;
        pu.FLAG_CONDS 14): the guards' noting rows set it, otherwise /
        proceed test it.  Also carried, constant: the harness's hardware
        flags (OURS, u3_goals.SUSP_FLAGS / u2_append.EXECUTE_FLAGS:
        slit_check, interrupt_all, interrupt, csbrk, trcmd) and PMPF (the
        boot's, reset)

  npc   the next instruction's address (the A stage's fetch).  Not R04:
        an end word leaves R04 = next + 1 (END_WORD_R04), a guard's
        fail exit R11's word (tag REFo); so it is kept apart

NOT STATE (dead at every boundary, proved by the poison probe
live_u3e.py: each poisoned or deleted before every instruction, u3e
still 1144): W00-W1e, MAR1, MAR2, MDR1, MDR2, XR, YR, the special
registers but istr (jr, wcs0-2, mcr: display_console's request, which
pimf keeps as its console output instead), the flags CGCF, sw00, sw01.
MRP and COL are the S stage's chain reports, made new by every
instruction's set-up (setup.setup pops them).  TDAR and the alf latch
never outlive a word; COND does not either (live_u3e.py poisons it before
every instruction), except into put_structured_constant.
XR past u3e (F4 twenty-sixth milestone, decision 34): ipl:boot/0's
wait_value 3544 / 3547 'W03 <- XR' reads XR as the previous instruction
left it.  pimf keeps it as a shadow on the Machine (pimf.Machine.xr,
not here): set by the routines whose last XR write is known
(read_variable's push 3498, wait_value's fail exits), unknown otherwise,
and a read of an unknown shadow raises.

COND INTO put_structured_constant (F2's finding, ref/pu/routine_check.py
--fields; recorded at F1's close, 2026-12-05): the entry word 31db's JMPF 1
'end?' tests a COND no word of the instruction forms; COND true would end
the instruction there, skipping 31dc's write-back of the marked constant
into the label cell ([MAR1] := MDR1).  ref/pu's continuous run carries
the previous instruction's last COND into it (False at all 5 u3e
occurrences).  Its source is NOT decided by the held words: 'carried'
(the previous word's COND) or the S stage's ODPF 4 tag test of the label
cell against the entry's immediate 05 (LISTx, MRB-blind; INFERENCE, the
reading the entry's own nano-code suggests) both give False on u3e,
whose constants are all STRGx (MRB on).  pimf keeps no COND: its
put_structured_constant takes the cell as it stands (31db's mrb_on and
31dc's write-back leave an MRB-on constant as it was), and raises
Unreached on an MRB-off one; a LIST constant would tell the readings
apart.  live_u3e.py leaves COND unpoisoned into this one instruction
(--cond-all poisons it there too: STOP at k 0, 31db).  The set-up forms (setup.FORMS) load
MDR1 / MAR1 from An at the S stage; pimf reads An directly.

HEAP RECORD LAYOUTS (the cells the firmware writes; offsets from the
record's address)
  goal record (16 cells, off R1b; u2_append's notes on proceed, held
      216c-2224 / 4c00-4c15): 0 {GOAL, arity}, 1.. the arguments,
      12 {COD, code}, 13 the priority (R12), 14 the foster parent
      (R13), 15 the link (the ready stack R14 is chained through it;
      a suspended goal's 15 is nil); a free record's 0 links the free
      list (R1b)
  foster parent {FPREC, a} (R13): the shoen record; priority range in
      its cells (ref_prio_min.py, VPIM klb_body_blt_cont.psl.c)
  merger: input cell {MGHOK, R} + 5-cell record {output, {GOAL, n},
      {FPREC, R13}, {MOD, m}, {INTo, pc - m}} (u3e tenth step;
      Multi-PSI TR-466 Fig. 2 order, INFERENCE)
  vector: header {VDESC, body}, n, n off f3p, the body at R1f
      (kbnheap.kl1; u3e ninth step)
  suspension: the variable cell becomes {HOOKo, rec} (u3_goals
      cmp_suspend)
  goal stack entry (F3 (C), held 4d1a-4d3e at u3e 1142): 4 cells at
      gseb (cell b6) + (priority >> gsesh (cell b7)) x 4: 0 the top goal
      {HOOKo, rec} (its records chained through cell 15), 1 the lower
      entry {REFo, ..}, 2 the higher entry {REFo, ..}; hpr (a0000014,
      the CSP's csp_system_address_table) the highest entry.  The
      current goal's entry is the one of R12.  VPIM's entry
      (str_pr_goal_stack.psl.c) orders them 2, 0, 3 (1 its priority).
"""

STALE = 'POISON:STALE'      # the recorder's name for PU.STALE

PARTS = ('r', 'an', 'mem', 'w1f', 'istr', 'flags')
FLAGS = ('SUSPF', 'slit_check', 'interrupt_all', 'interrupt', 'csbrk', 'trcmd', 'PMPF')

# tags (asm/kbn.py TAGS)
INT, INTx, ATOM, ATOMx, LIST, LISTx, REF, REFx, UNDF = 0, 1, 2, 3, 4, 5, 6, 7, 8
HOOK, HOOKx, MHOOK, VDESC, STRG, STRGx = 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f
VECT0 = 0x10
VECT = 0x1e
COD, MOD, PREDH, CDESC, MGHOK = 0x26, 0x27, 0x24, 0x25, 0x28
FLT = 0x30
FPREC, DREF = 0x39, 0x3b
NIL = (ATOM, 0)

# register roles
R_SP, R_PC = 0x02, 0x04
R_ARGV, R_LABEL, R_FP, R_GOAL, R_CRR, R_MERGERS = 0x10, 0x11, 0x13, 0x14, 0x15, 0x16
R_QHEAD, R_QTAIL, R_FREE, R_FREE2, R_REC, R_HP = 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1f

M32 = 0xffffffff

# The A stage's R04 (the next instruction cell).  HELD: every harness
# writes {COD, pc + 1}.  A_STAGE_NEXT {pc: cell} is an OURS exception,
# empty (inert) except where ref/pu/f4_count.py lays owner decision 17's
# cells: the apply D-code at 2f1 goes on to the proceed laid at 212, not
# to 2f2 (raise's D-code cell), because the held apply (1aa6-1ad4) ends
# with R04 left as the A stage set it.  pimf (Machine.step), f4_count's
# loop and routine_check's held PU all take it from here.
A_STAGE_NEXT = {}


def a_stage_r04(pc):
    """the A stage's R04 for the instruction at pc"""
    return (COD, A_STAGE_NEXT.get(pc, (pc + 1) & M32))


def fmt(w):
    if w is None or isinstance(w, bool):
        return str(w)
        return '-'
    if isinstance(w, str):
        return w[7:] if w.startswith('POISON:') else w
    if not isinstance(w[1], int):
        return '%02x:%s' % w        # (an address part ref/pu holds as STALE)
    return '%02x:%08x' % (w[0], w[1] & M32)


class State:
    """One boundary's state.  mem is shared by reference with the
    runner; copy() takes a deep copy for checkpoints."""
    __slots__ = ('r', 'an', 'mem', 'w1f', 'istr', 'flags', 'npc')

    def __init__(self, r=None, an=None, mem=None, w1f=(0, 0), istr=(0, 0), flags=None, npc=None):
        self.npc = npc
        self.r = dict(r or {})
        self.an = dict(an or {})
        self.mem = dict(mem or {})
        self.w1f = w1f
        self.istr = istr
        self.flags = {k: v for k, v in (flags or {}).items() if k in FLAGS}

    def copy(self):
        return State(self.r, self.an, self.mem, self.w1f, self.istr, self.flags, self.npc)

    def diff(self, other, limit=None):
        """[(part, key, mine, other's)] where self and other differ."""
        out = []
        for part in ('r', 'an', 'mem'):
            a, b = getattr(self, part), getattr(other, part)
            for k in sorted(set(a) | set(b), key=lambda x: (str(type(x)), x)):
                if a.get(k) != b.get(k):
                    out.append((part, k, a.get(k), b.get(k)))
                    if limit and len(out) >= limit:
                        return out
        for part in ('w1f', 'istr'):
            if getattr(self, part) != getattr(other, part):
                out.append((part, None, getattr(self, part), getattr(other, part)))
        for f in FLAGS:
            if self.flags.get(f) != other.flags.get(f):
                out.append(('flags', f, self.flags.get(f), other.flags.get(f)))
        return out
