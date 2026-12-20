#!/usr/bin/env python3
"""pimf: a firmware-level model of the PIM/m processor (docs/pu_fast_plan.md,
F1).  One KL1-B instruction at a time, in the firmware's own state
(state.py), one function per micro-routine entry (the decode table's
entry, named by its rassy label and start address), not per microword.

Sources, in order of authority (labels as pim/tools/agent_rules.md):
  HELD          what ref/pu's run of the held KL1 microcode (pimm.MEkbn
                image 2) does at u3e's boundaries (ref/pu/u3e_ipl.py,
                1144 instructions; the u3_goals / setup decisions named
                in each routine)
  HELD-SOURCE   VPIM (docs/nonlocal/MANIFEST.md, vpim.tar.Z) PSL source,
                file:line
  INFERENCE     where the held words did not run the arm (the arm raises
                Unreached instead, never guessed)
  OURS          the bench's own inputs (the goal, the seeded free lists)

Arms the u3e run never reached raise Unreached: pimf is loud where the
held words have not decided it.  A routine's operand roles come from its
S-stage form (ref/pu/setup.py FORMS), which carries its own label (many
are INFERENCE with support); a HELD routine here is "HELD on that form".

u3_goals' projections (ref/pu against pimm.py) and what pimf does in
their place, all compared with ref/pu at every boundary (HELD on u3e):
  col_free, PMV refo free, the REFo walk    free_refo (guards.py): the
        REFo's cell onto R19, the tag the REFo's or R19's per routine
  PMV_DEREF, SMV_REFX_ROW, marked_carried   heap.marked: REFo followed
        and freed, REFx followed with the MRB dropped, nothing freed
  READ_DEREF / READ_DEREF_KEPT, read_single structs.read_variable's arms
  merger, merger_mrb (layout), wake_merger  heap.merge's 5-cell record,
        unify.merger_bind / merger_message / merger_output / wake
  refill, R19_REFILL, sized_pop             Machine.refill_cells,
        refill_records, popn (the sized free-list heads)
  new_vector, nv_top                        heap.new_vector
  atom_supply                               bodies.new_atom
  bind_mrb, gv_atom_mrb, atom_mrb           unify.bind (MRB on through a
        REFx in get_value; get_bound_value writes the value as is)
  sve_old_deref                             structs.set_vector_element
  collect_list                              bodies.collect_list
  guard_alt, deref_reg, susp_push           guards' fail exits and
        note_suspension (R17 / R18 / SUSPF)
  console                                   bodies.display_console
  prio formula (already off)                calculate_priority_from_minimum
The one projection that stays is merger_mrb's A0 at 339 (ref/pu's
trajectory itself, applied as a named harness input, pimf_vs_u3e.py).

    from pimf import Machine
    m = Machine(state.State(...), npc)
    m.step()                -> the routine name run
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
from state import (State, STALE, INT, ATOM, ATOMx, LIST, LISTx, REF, REFx, UNDF, HOOK,  # noqa: E402,F401
                   STRG, STRGx, VDESC, VECT0, VECT, COD, MOD, CDESC, PREDH, MGHOK, FPREC, DREF,
                   NIL, M32, fmt, a_stage_r04)

VECT0x = 0x11
GOAL = 0x3c          # the goal record's word 0 tag (u2_append GOAL, 4c01 TGIF 3 EM2 3c)


# fault injections (pimf_vs_u3e.py --inject): names of model rules turned
# off or broken; empty in every real run
INJECTED = set()
# FINDINGs the counted run follows (docs/pu_fast_plan.md F4, second
# milestone; ref/pu/readme/f4.md "FINDINGs"): where the held words differ
# from the contract pimf is written from (VPIM), a named reading that
# follows the words, turned on only by ref/pu/f4_count.py and listed there
# as a FINDING.  Empty here, so the F3 runners keep comparing with the
# contract (their KNOWN_UNEQUAL pins).
FOLLOW_WORDS = set()


# the routines whose held words test the slit flag (CNDF 7 EM1 19, image 2
# scan 2026-12-05: create_shoen, apply*, suspend, proceed, the enqueues,
# execute*, scsi_where, and the merger's unify-time 3c47 / 3c4d); with the
# flag set pimf stops at them (their event arms are not run).  The merger's
# arm is reached through unify (get_value etc.), not guarded here: no run
# reaches a merger with the flag set (u3e stops at 1150)
SLIT_TESTERS = {'create_shoen', 'create_profiling_shoen', 'apply', 'apply_spying', 'apply_tracing',
                'suspend', 'proceed', 'enqueue_goal', 'enqueue_goal_external',
                'enqueue_goal_with_priority', 'enqueue_goal_to_processor', 'execute',
                'execute_external', 'increment_resource_by_one', 'scsi_where'}
# F3 family (C) continued (2026-12-05): the event arms run on the held words
# (u3e 1150 execute, 1150.1 proceed at cell 201): these routines take the
# flag themselves (execute_slit, proceed_slit)
SLIT_ARMS = {'execute', 'proceed', 'enqueue_goal', 'execute_external',
             # (thirty-third: OBSERVED ipl:boot/0 199292911, HELD 415 words
             # .. 4c10 4c11 4c18 4c19 4c12 ..: the event leaves it as it is)
             'enqueue_goal_external',
             # (its own test, on pstr: the packet bit the same words,
             # thirty-third, OBSERVED ipl:boot/0 199342872)
             'apply',
             # (its suspension with the event pending: 199294507; the direct
             # arm still raises on pstr, f4.py)
             'enqueue_goal_to_processor',
             'suspend',     # (F4 thirty-first milestone: suspend_1c08's own test)
             'enqueue_goal_with_priority'}  # (thirty-third: its own test, pstr bit 18)


class Unreached(Exception):
    """An arm of a routine the held words have not run (or a state the
    model does not decide): pimf stops here, loud."""


class InstrEnd(Exception):
    """A routine's arm that ends the instruction from inside a shared
    subroutine (F4 eighteenth milestone: a body built-in's suspension,
    bodies.body_builtin_suspend, from the operand subroutine 0d87)."""


def sx16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


def sx24(v):
    v &= 0xffffff
    return v - 0x1000000 if v & 0x800000 else v


_DECODE = {}


def decode_table():
    """{(tag, op): (name, base, family index)} from the held decode table
    (mekbn.Firmware.kl1_entries, image 2's KL1 classes 2 / 3)."""
    if not _DECODE:
        import mekbn
        fw = mekbn.Firmware()
        for name, e in fw.kl1_entries().items():
            idx = e[0]
            tag = {2: 0x22, 3: 0x23}[idx >> 8]
            base, fam = name, None
            if '[' in name:
                base, fam = name.split('[')[0], int(name.split('[')[1][:2], 16)
            _DECODE[(tag, idx & 255)] = (name, base, fam)
    return _DECODE


class Machine:
    def __init__(self, st, npc=None):
        self.s = st
        if npc is not None:
            st.npc = npc        # the next instruction's address (the A stage's fetch)
        self.log = {'r': set(), 'an': set(), 'mem': set()}
        self.n = 0
        self.dec = decode_table()
        self.console = []       # display_console's requests (wcs0-2, mcr)
        self.sreg = {}
        # the XR shadow (F4 twenty-sixth milestone, owner decision 34,
        # 2026-12-13, the recommended reading of f4.md twenty-fifth section
        # 5): XR as the last instruction left it, None when unknown.  A
        # routine whose last XR write is a known function of its own state
        # sets self.xr; every other routine leaves it unknown (step() clears
        # it before the routine).  A routine that reads XR as it stands
        # calls xr_in(), which raises when the shadow is unknown.  Not
        # state (state.py: XR is dead at u3e's boundaries); f4_count
        # compares a known shadow with the held words' XR at each boundary
        self.xr = None
        self.xr_prev = None

    def xr_in(self, where):
        """XR as the previous instruction left it (the shadow), or loud"""
        if self.xr_prev is None or 'xr_shadow_off' in INJECTED:
            raise Unreached('%s: reads XR as an earlier instruction left it, the XR shadow'
                            ' unknown' % where)
        return self.xr_prev

    @property
    def npc(self):
        return self.s.npc

    @npc.setter
    def npc(self, a):
        self.s.npc = a & M32

    # -- state access, logged (the compare reads the log)
    def R(self, n):
        return self.s.r.get(n)

    def setR(self, n, v):
        self.s.r[n] = v
        self.log['r'].add(n)

    def A(self, n):
        return self.s.an.get(n)

    def setA(self, n, v):
        self.s.an[n] = v
        self.log['an'].add(n)

    def M(self, a):
        a &= M32
        if a not in self.s.mem:
            raise Unreached('read of cell %08x, never written' % a)
        return self.s.mem[a]

    def setM(self, a, v):
        a &= M32
        self.s.mem[a] = (v[0], v[1] & M32)
        self.log['mem'].add(a)

    # -- one instruction
    def step(self):
        pc = self.npc
        cell = self.s.mem.get(pc)
        if cell is None or (cell[0], cell[1] >> 24 & 255) not in self.dec:
            raise Unreached('no instruction at %08x: %s' % (pc, fmt(cell)))
        name, base, fam = self.dec[(cell[0], cell[1] >> 24 & 255)]
        v = cell[1]
        self.pc, self.cell, self.name, self.fam = pc, cell, name, fam
        self.x, self.y, self.z = v >> 16 & 255, v >> 8 & 255, v & 255
        self.c16, self.c24 = v & 0xffff, v & 0xffffff
        for p in self.log.values():
            p.clear()
        # W10, a scratch register the held words leave behind (start_shoen's
        # 46bc writes it into (10 : 2e)): the value the last routine that
        # names it left (hash_on_constant), carried over the routines that
        # do not (OURS: a routine between that writes W10 unnamed shows as
        # a DIFF at that cell, never silently); not compared itself
        self.w10_prev = getattr(self, 'w10', None)
        self.xr_prev, self.xr = self.xr, None
        # the A stage: R04 := the next cell (HELD: every boundary's harness
        # write is {COD, pc + 1}, and the straight-line routines leave it;
        # state.A_STAGE_NEXT the OURS exception, decision 17's 2f1)
        r04 = a_stage_r04(pc)
        self.setR(4, r04)
        self.npc = r04[1]
        fn = ROUTINES.get(base)
        if fn is None:
            raise Unreached('%s: no routine' % name)
        if self.s.flags.get('slit_check') and base in SLIT_TESTERS and base not in SLIT_ARMS:
            # the slit event (enqueue_goal_with_priority's 4d25): these
            # routines' held words test it (CNDF 7 EM1 19), their event arms
            # are not run (u3e 1150: execute 4cc5)
            raise Unreached('%s: a slit event pending, its event arm not run' % name)
        try:
            fn(self)
        except InstrEnd:
            pass
        self.n += 1
        return name

    # -- shared micro-routines -------------------------------------------
    def label(self, off=None):
        """the address pc + 2 + c16 (try_me_else, execute, enqueue_goal's
        code: HELD at 38, 37, 28)"""
        return (self.pc + 2 + sx16(self.c16 if off is None else off)) & M32

    def jump(self, a, tag=COD):
        self.setR(4, (tag, a))
        self.npc = a

    def pop1(self):
        """a cell off R19 (fvp): R19 := the cell's word, the cell := UNDF
        (HELD: set_variable 24, write_variable 8)"""
        h = self.R(0x19)
        c = h[1]
        nxt = self.M(c)
        if nxt[0] == ATOM and 'r19_refill' not in INJECTED:
            self.refill_cells()
            self.last_pop_refilled = True
        else:
            self.setR(0x19, nxt)
            self.last_pop_refilled = False
        self.setM(c, (UNDF, 0))
        return c

    R19_REFILL_CELLS = 16       # u3_goals.R19_REFILL_CELLS (observed)

    def refill_cells(self):
        """R19's refill (3378 -> 3365-336a, HELD 543): 16 cells carved from
        R1f, each {VECT0x, the next}, the last nil; the cell after them
        {ATOMo, 0}; R19 := {REFo, the first}, R1f := {VECT0x, past them},
        R03 := -1 (the loop's lc)"""
        base = self.R(0x1f)[1]
        n = self.R19_REFILL_CELLS
        for i in range(n):
            self.setM(base + i, (VECT0x, base + i + 1) if i < n - 1 else NIL)
        self.setM(base + n, NIL)
        self.setR(0x19, (REF, base))
        self.setR(0x1f, (VECT0x, base + n))
        self.setR(3, (INT, M32))

    def pop2(self):
        """a two-cell (list) record off R1a (HELD: put_list 6)"""
        h = self.R(0x1a)
        c = h[1]
        nxt = self.M(c)
        self.last_pop2_refilled = nxt[0] == ATOM
        if nxt[0] == ATOM:
            if 'r1a_refill_off' in INJECTED:
                raise Unreached('R1a empty: the refill not modelled')
            # F4 twenty-first milestone (OBSERVED ipl:boot/0 5863,
            # new_string of 2 cells, HELD 1e32 332d-3330 3365-336a): R1a's
            # last record popped as it stands, then eight 2-cell records
            # carved from R1f, as the sized refill (sized_refill's words
            # 3365-336a): R1a := {REFo, the first}.  Injection
            # 'r1a_refill_off' (the old raise)
            self.sized_refill_r(0x1a, 2)
            return c
        self.setR(0x1a, nxt)
        return c

    def sized_refill_r(self, reg, n):
        """sized_refill with the list head in a register (R1a)"""
        base = self.R(0x1f)[1]
        k_n = self.SIZED_REFILL_BLOCKS
        for k in range(k_n):
            self.setM(base + n * k, (VECT0x, base + n * (k + 1)) if k < k_n - 1 else NIL)
        self.setM(base + n * k_n, NIL)
        self.setR(reg, (REF, base))
        self.setR(0x1f, (VECT0x, base + n * k_n))
        self.setR(3, (INT, M32))

    def popn(self, n):
        """an n-cell record off the sized list head at (10 : n)
        (a0000000 + n; HELD: put_vector_N 1)"""
        head = 0xa0000000 + n
        h = self.M(head)
        c = h[1]
        nxt = self.M(c)
        if nxt[0] == ATOM:
            if n not in self.SIZED_REFILL_RUN or 'sized_refill_off' in INJECTED \
                    or n == 5 and 'sized_refill5_off' in INJECTED \
                    or n == 4 and 'sized_refill4_off' in INJECTED \
                    or n == 6 and 'sized_refill6_off' in INJECTED \
                    or n == 8 and 'sized_refill8_off' in INJECTED \
                    or n == 7 and 'sized_refill7_off' in INJECTED:
                raise Unreached('f%dp empty: the sized refill not modelled' % n)
            self.sized_refill(head, n)
            return c
        self.setM(head, nxt)
        # the sized pop's subroutine 3337-3346 leaves R03 := 5 and R1f
        # retagged REFo (HELD 1, 165, 167)
        self.setR(3, (INT, 5))
        self.setR(0x1f, (REF, self.R(0x1f)[1]))
        return c

    # OBSERVED sizes: 3 (F4 eleventh milestone), 5 and 4 (F4 sixteenth:
    # merge's record and put_vector_N[04] past 202 on ipl:boot/0;
    # injections 'sized_refill5_off', 'sized_refill4_off')
    # 6, 8, 7: F4 twenty-third milestone (OBSERVED ipl:boot/0 458506 /
    # 465227 / 489828, new_string of 6 / 8 / 7 cells, the woken D-code 2d4;
    # injections 'sized_refill6_off', 'sized_refill8_off', 'sized_refill7_off')
    SIZED_REFILL_RUN = (3, 4, 5, 6, 8, 7)
    SIZED_REFILL_BLOCKS = 8

    def sized_refill(self, head, n):
        """F4 eleventh milestone: the sized list's refill (3346 -> 3347 ->
        3366-336a, HELD 21 words at boot0's 1051, put_vector_N[03] after
        new_atom's deferred goals took (10 : 3)'s blocks): the last block
        is popped as it stands (its cell 0 nil), then eight n-cell blocks
        carved from R1f, each cell 0 {VECT0x, the next}, the last's nil,
        the cell after them nil; (10 : n) := {REFo, the first}, R1f :=
        {VECT0x, past them}, R03 := -1 (the loop's lc).  Only n 3 run
        (SIZED_REFILL_RUN); the count 8 seen at n 3 only.  Injection
        'sized_refill_off' (the old raise), 'sized_refill_seven' (7 blocks)"""
        base = self.R(0x1f)[1]
        k_n = self.SIZED_REFILL_BLOCKS - ('sized_refill_seven' in INJECTED)
        for k in range(k_n):
            self.setM(base + n * k, (VECT0x, base + n * (k + 1)) if k < k_n - 1 else NIL)
        self.setM(base + n * k_n, NIL)
        self.setM(head, (REF, base))
        self.setR(0x1f, (VECT0x, base + n * k_n))
        self.setR(3, (INT, M32))


ROUTINES = {}


def routine(*names):
    def deco(fn):
        for n in names:
            ROUTINES[n] = fn
        return fn
    return deco


# ---------------------------------------------------------------- moves
@routine('put_value')
def put_value_31da(m):
    """A[x] := A[y] (HELD 171)"""
    m.setA(m.x, m.A(m.y))


@routine('put_integer')
def put_integer_31cd(m):
    """A[x] := {INT, the 16-bit constant sign-extended} (HELD 62; the
    sign: F4, ipl:boot/0 instruction 25, -1 -> ffffffff, HELD 31cd, as
    pimm.py's i_put_integer sx16)"""
    if m.c16 & 0x8000 and 'put_int_no_sign' in INJECTED:
        raise Unreached('put_integer: a negative constant (sign extension not run)')
    m.setA(m.x, (INT, sx16(m.c16) & M32))


@routine('put_atom')
def put_atom_31ce(m):
    """A[family] := {ATOM, the 24-bit constant} (HELD 439); the decode
    entry with no family (opcode 40) is register 0, the opcode's low five
    bits as for the others (F4 fourth milestone: it was keyed None, the
    harness gap of 10 sweep segments)"""
    reg = m.fam
    if reg is None:
        if 'put_atom_none' in INJECTED:
            raise Unreached('put_atom: no family (injection put_atom_none)')
        reg = m.cell[1] >> 24 & 31
    m.setA(reg, (ATOM, m.c24))


@routine('put_structured_constant')
def put_structured_constant_31db(m):
    """A[x] := the cell at pc + 2 + c16 (HELD 0, 9, 33): 31db x :=
    mrb_on(MDR1), then (COND false, state.py "COND INTO
    put_structured_constant") 31dc writes it back to the label cell; every
    constant met is MRB on already (STRGx), so both are the cell as it
    stands.  An MRB-off constant NOT run (the COND's source not decided)"""
    w = m.M(m.label())
    if w[0] < 0x20 and not w[0] & 1:
        if (w[0] in (LIST, 0x0e) or 0x12 <= w[0] <= 0x1e) and 'psc_mrb_off_off' not in INJECTED:
            # F4 fifth milestone (OBSERVED MODEL-STARTED 193123218, 2 words
            # 31db 31dc; f4_arms psc_listo, psc_vect3o): an MRB-off
            # structure: 31db's mrb_on, A[x] and the label cell := it
            # marked (31dc writes the cell back; its COND not decided, the
            # write seen on the held words)
            w = (w[0] | 1, w[1])
            m.setM(m.label(), w)
        elif w[0] == REF and 'psc_refo_off' not in INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 191744620, HELD
            # 31db 31dc): a REFo (the module's constant not yet bound): as
            # the structure above.  Injection 'psc_refo_off'
            w = (REF | 1, w[1])
            m.setM(m.label(), w)
        else:
            raise Unreached('put_structured_constant of %s: the MRB-off arm not run' % fmt(w))
    m.setA(m.x, w)
    if 'xr_proceed_off' not in INJECTED:
        xr_carry(m)                 # (31db / 31dc write no XR)


@routine('put_vector_N')
def put_vector_N(m):
    """put_vector_N[n] x: n = 0: A[x] := {VECT0, 0} (31f8, HELD 447);
    else an n-cell record off f<n>p, A[x] and R02 := {VECTn, it},
    (the pop's R03 := 5, R1f retagged) (3201 / 3203, HELD 1, 449)"""
    n = m.fam
    if n == 0:
        m.setA(m.x, (VECT0, 0))
        return
    if n not in (3, 4):
        raise Unreached('put_vector_N[%02x]: not run' % n)
    c = m.popn(n)
    w = (VECT0 + 2 * n, c)
    m.setA(m.x, w)
    m.setR(2, w)


@routine('put_nil')
def put_nil_31cf(m):
    """A[x] := nil (31cf, 1 word; F4 fourth milestone, OBSERVED
    MODEL-STARTED: 13 segments, every prior A[x] tag; PDSS emulate.c
    KL1B_PUT_NIL, pimm.py i_put_nil: the same)"""
    m.setA(m.x, NIL)


@routine('read_eagerly')
def read_eagerly_1ce2(m):
    """no suspension noted (SUSPF clear): nothing (1ce2 COND := SUSPF,
    1ce3 the end; setup FORMS 'read_eagerly', OURS); PDSS ignores the
    instruction (instr.c ASSM_IGNORE), pimm.py the same.  With SUSPF set
    (a guard noted a variable and took this alternative) the held words
    walk the suspension stack (1ce4..): NOT run"""
    if m.s.flags.get('SUSPF'):
        # F4 fifth milestone (OBSERVED MODEL-STARTED: 942, 1053, 193102595,
        # 12 words 1ce2-1ce5 1cf1-1cf2 1ce6-1ceb; f4_arms read_eagerly_noted):
        # the noted variable's cell read (1ce4), an UNDF passes 1ce5's call;
        # the suspension stack R17 .. [b4] - 1 is empty (one noting): the
        # end at 1ceb, nothing changed, SUSPF kept.  An external or hooked
        # variable, a stack of more: NOT run
        #
        # F4 sixth milestone (SYNTHETIC probes on the held words at boot0 71,
        # f4_arms re_*): the walk goes on over the suspension stack, [b4]
        # .. R17 (1cec-1cf0 -> 1ceb per entry: the cell read, 1ce5 / 1cee's
        # call 1cf1), and writes nothing whatever the cells hold (UNDF,
        # HOOKo/x, MHOOK, INT, ATOM, LIST, REF, EUNDF, EHOOK, MGHOK run;
        # 1, 2, 3 entries); only an EXREF takes 1cf1's branch to 1cf3-1cf5
        # (work registers only; not modelled: raised).  SUSPF kept.
        # Injection 'read_eagerly_walk_off' (the fifth milestone's limit:
        # an UNDF R18, an empty stack)
        var = m.R(0x18)
        ok = isinstance(var, tuple) and var[0] & ~1 == REF
        lo, hi = m.M(0xb4)[1] & M32, m.R(0x17)
        if not ok or not isinstance(hi, tuple) or not lo - 1 <= hi[1] < lo + 0x1000:
            raise Unreached('read_eagerly with a suspension noted: R18 %s, R17 %s, not run'
                            % (fmt(var), fmt(hi)))
        ws = [var] + [m.M(i) for i in range(lo, hi[1] + 1)]
        if 'read_eagerly_walk_off' in INJECTED and (len(ws) > 1 or m.M(var[1])[0] != UNDF):
            raise Unreached('read_eagerly with a suspension noted: the stack walk 1ce4.. not run')
        for w in ws:
            if w[0] & ~1 != REF or m.M(w[1])[0] & ~1 == 0x32:
                raise Unreached('read_eagerly: a noted %s holding %s (1cf3, an EXREF), not run'
                                % (fmt(w), fmt(m.M(w[1])) if w[0] & ~1 == REF else '-'))
        if 'read_eagerly_w10_off' not in INJECTED:
            # F4 thirty-third milestone: 1ce8 W10 := R17 + 1, 1cec W10 :=
            # W10 - 1 per stack entry down to [b4] (mekbn rtl), so W10 ends
            # {INT, [b4]}; OBSERVED on 97 walks (0 and 1 entries).
            # INFERENCE, word-scoped.  Injection 'read_eagerly_w10_off'
            m.w10 = (INT, lo)


@routine('put_list')
def put_list_31d0(m):
    """a cons off R1a: A[x] := {LIST, c}, R02 := {REFo, c} (HELD 6)"""
    c = m.pop2()
    m.setA(m.x, (LIST, c))
    m.setR(2, (REF, c))


# --------------------------------------------------- writes at R02 (sp)
def sp_write(m, w):
    sp = m.R(2)
    m.setM(sp[1], w)
    m.setR(2, (sp[0], sp[1] + 1))


@routine('write_value')
def write_value_31c9(m):
    sp_write(m, m.A(m.x))


@routine('write_atom')
def write_atom_31c8(m):
    sp_write(m, (ATOM, m.c24))


@routine('write_integer')
def write_integer_31c7(m):
    if m.c24 & 0x800000 and 'write_int_no_sign' not in INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199288572, HELD
        # 31c7): the 24-bit constant sign-extended, as put_integer's 16-bit
        # one.  Injection 'write_int_no_sign' (the old raise)
        sp_write(m, (INT, m.c24 | 0xff000000))
        return
    if m.c24 & 0x800000:
        raise Unreached('write_integer: a negative constant')
    sp_write(m, (INT, m.c24))


@routine('write_nil')
def write_nil_3193(m):
    sp_write(m, NIL)


@routine('write_variable', 'write_marked_variable')
def write_variable_3195(m):
    """a fresh variable off R19 at sp and in A[x]: REFo (write_variable
    3195) or REFx (write_marked_variable 3197) (HELD 8, 4)"""
    c = m.pop1()
    w = (REFx if m.name == 'write_marked_variable' else REF, c)
    m.setA(m.x, w)
    sp_write(m, w)


# ------------------------------------------------- writes at R10 (argv)
def argv_write(m, n, w):
    m.setM(m.R(0x10)[1] + n, w)


@routine('set_value')
def set_value_3187(m):
    """argv[x] := A[y] (HELD 19, 20)"""
    argv_write(m, m.x, m.A(m.y))


@routine('set_atom')
def set_atom_3188(m):
    argv_write(m, m.fam, (ATOM, m.c24))


@routine('set_integer')
def set_integer(m):
    """argv[x] := {INT, the 16-bit constant} (F4, 2026-12-08: the contract,
    pimm.py i_set_integer; setup.FORMS ('c16', 'arg_x'); HELD on the
    counted run, ref/pu/f4_count.py); its sign arm: F4 twenty-fifth
    milestone, ipl:boot/0 1029441, -1 -> ffffffff (HELD 3182, the set-up's
    c16 sign-extended, as put_integer's; pimm.py's i_set_integer sx16).
    Injection 'si_no_sign' (the old raise)"""
    if m.c16 & 0x8000:
        if 'si_no_sign' in INJECTED:
            raise Unreached('set_integer: a negative constant (sign extension not run)')
        argv_write(m, m.x, (INT, (m.c16 - 0x10000) & 0xffffffff))
        return
    argv_write(m, m.x, (INT, m.c16))


@routine('set_nil')
def set_nil_3189(m):
    argv_write(m, m.x, NIL)


@routine('set_variable')
def set_variable_318b(m):
    """a fresh variable off R19: argv[x] and A[y] := {REFo, c} (HELD 24)"""
    c = m.pop1()
    m.setA(m.y, (REF, c))
    argv_write(m, m.x, (REF, c))


@routine('set_marked_variable')
def set_marked_variable_318d(m):
    """as set_variable, both words {REFx, c} (318d-318f; F4 sixth
    milestone, SYNTHETIC on the held words at boot0 71, f4_arms smvar*;
    PDSS KL1B_SET_MARKED_VARIABLE, pimm.py the same).  Injection
    'smvar_refo' (REFo, set_variable's)"""
    c = m.pop1()
    w = (REF if 'smvar_refo' in INJECTED else REFx, c)
    m.setA(m.y, w)
    argv_write(m, m.x, w)


# ---------------------------------------------------------------- goals
@routine('try_me_else')
def try_me_else_216a(m):
    """R11 := {REFo, the alternative} (HELD 38)"""
    m.setR(0x11, (REF, m.label()))
    xr_carry(m)


def xr_carry(m):
    """decision 34's shadow carried: the arm writes no XR.  F4 thirty-third
    milestone (read at ipl:boot/0 192088215, wait_value 3544: the execute's
    4cc2 'XR <- {.., R04}', then try_me_else 216a, wait_vector_N 39e0 39e5
    39e1 and read_variable_without_deref 345a-345c, none of which writes
    XR).  INFERENCE (mekbn), compared with the held XR at every boundary.
    Injection 'xr_carry_exec_off'"""
    if 'xr_carry_exec_off' not in INJECTED:
        m.xr = m.xr_prev


def reduction_end(m):
    """F4 fifth milestone: a reduction's end resets SUSPF (MCF 07 under
    pu.SUSP_FLAG_OPS 'usage': execute 4cc1, execute_external 4ce0 / 4ced /
    4cf3, proceed 2170 / 217a / 2212; INFERENCE, word-scoped): a goal
    that noted a variable in a guard and then committed to another
    clause leaves no noting behind (OBSERVED MODEL-STARTED 17429 +12,
    201597230; f4_arms exec_suspf, eex_cached_suspf, proceed_suspf).
    R17 / R18 are left as they are.  Injection 'reduction_end_suspf_off'"""
    if 'reduction_end_suspf_off' not in INJECTED:
        m.s.flags['SUSPF'] = False


@routine('execute')
def execute_4cc0(m):
    """crr - 2, R04 := the label (HELD 37: 4 words); the slit event
    pending: execute_slit"""
    reduction_end(m)
    if m.s.flags.get('slit_check'):
        return execute_slit(m)
    crr = m.R(0x15)
    # (crr negative, -1: F4 twenty-eighth milestone, OBSERVED ipl:boot/0
    # 17676636, HELD 33 words, the same path: 4cc1 takes the sign of crr - 2,
    # so a negative crr is a run-out too, R15 := crr - 1.  Injection
    # 'exec_runout_neg_off' (crr compared unsigned, the old reading))
    neg = crr[1] & 0x80000000 and 'exec_runout_neg_off' not in INJECTED
    if (crr[1] < 2 or neg or crr[1] == 2 and 'exec_runout2_off' not in INJECTED) \
            and 'exec_runout_off' not in INJECTED:
        # F4 twenty-third milestone (OBSERVED ipl:boot/0 660894, crr 1,
        # HELD 34 words 4cc0-4cc2 4cc4 4cd3 4cf4-4cf7 1c2c-1c32 4d02 4d00
        # 4d01 4cd4 4c11 .. 4c15): crr's run-out (4cc1's sign of crr - 2,
        # 4cc2's goto 4cc4): the goal requeued as with the slit event
        # pending (execute_slit's writes: the record on R14, crr - 2 + 1,
        # R16 + 1, R04 := 201).  Only crr 1 run.  Injection
        # 'exec_runout_off' (crr - 2, the label)
        # (crr 2: F4 twenty-fifth milestone, OBSERVED ipl:boot/0 1274352,
        # HELD 37 words, the same path: crr - 2 = 0 is a run-out too, R15
        # := 1.  Injection 'exec_runout2_off' (crr - 2, the label))
        # (crr 0: F4 thirty-second milestone, OBSERVED ipl:boot/0 61718260,
        # HELD 41 words 4cc0-4cc2 4cc4 4cd3 4cf4 4cf5 1c2c-1c2f 1c30 x11
        # 1c31 1c32 4cf6 4cf7 4d02 4d00 4d01 4cd4 4c11 4c12 4c25-4c28 4c2d
        # 4c2e 4c13-4c15, the same path: crr - 2 negative, R15 := ffffffff.
        # Injection 'exec_runout0_off')
        # (any negative crr, the sign 4cc1 takes: -4 OBSERVED ipl:boot/0
        # 30492138, F4 thirty-third milestone, HELD 33 words.  Injection
        # 'exec_runout_neg4_off')
        if crr[1] not in (1, 2, M32) and not (neg and 'exec_runout_neg4_off' not in INJECTED) and not (crr[1] == 0 and 'exec_runout0_off' not in INJECTED):
            raise Unreached('execute: crr %d at the run-out, not run' % crr[1])
        return execute_slit(m, runout=True)
    m.setR(0x15, (crr[0], (crr[1] - 2) & M32))
    if 'xr_carry_exec_off' not in INJECTED:
        m.xr = (COD, (m.pc + 1) & M32)      # 4cc2 (xr_carry)
    m.jump(m.label())


def enqueue(m, arity, code):
    """enqueue_goal's record writes (4c00-4c15, HELD 28): R10's record
    takes {GOAL, arity}, the code, R13, the old R14; it becomes R14 (the
    ready stack's top); R10 := the next record off R1b; crr - 1; ccc + 1"""
    g = m.R(0x10)
    a = g[1]
    m.setM(a, (GOAL, arity))
    m.setM(a + 12, (COD, code))
    # cell 13 := R12, the priority (F4 fourteenth milestone: OBSERVED at
    # ipl:boot/0 140, the first enqueue under a goal whose R12 is not the
    # refill's {INT, 0}; enqueue_goal_to_processor's 4c6x writes the same
    # cell).  Injection 'enq_cell13_off'
    if 'enq_cell13_off' not in INJECTED:
        m.setM(a + 13, m.R(0x12))
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, m.R(0x14))
    # R14 / R10 := {HOOKo, ...} (4c05 / 4c06 write the tag; F4 twenty-first
    # milestone, OBSERVED ipl:boot/0 64626 with R10 a VECT0x after
    # enqueue_goal_with_priority's R1b pop).  Injection 'enq_tag_r10' (R10's
    # own tag, the old reading)
    t = g[0] if 'enq_tag_r10' in INJECTED else HOOK
    m.setR(0x14, (t, a))
    nxt = m.R(0x1b)
    m.setR(0x10, (t, nxt[1]))
    link = m.M(nxt[1])
    if link[0] == ATOM:
        refill_records(m)               # 4c0b -> 3380
    else:
        m.setR(0x1b, link)
    crr = m.R(0x15)
    keep = m.name == 'enqueue_goal_external' and 'crr_tag_goal' not in INJECTED
    m.setR(0x15, (crr[0] if keep else GOAL, (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))


REFILL_RECORDS = 8      # u3_goals.REFILL_RECORDS (observed)


def refill_records(m):
    """R1b's refill (3380 -> 336b-3375, HELD 199): eight 16-cell records
    carved from R1f, cells 1-15 {INT, 0}, cell 0 the link to the next
    ({VECT0x, ..} in the first, {REFo, ..} after, nil in the last); R1b
    := {REFo, the first}, R1f past them, R03 := -1 (the loop's lc)"""
    hp = m.R(0x1f)
    base = hp[1]
    for k in range(REFILL_RECORDS):
        a = base + 16 * k
        if k == REFILL_RECORDS - 1:
            link = NIL
        else:
            link = (VECT0x if k == 0 else REF, a + 16)
        m.setM(a, link)
        for i in range(1, 16):
            m.setM(a + i, (INT, 0))
    m.setR(0x1b, (REF, base))
    m.setR(0x1f, (hp[0], base + 16 * REFILL_RECORDS))
    m.setR(3, (INT, M32))


@routine('enqueue_goal')
def enqueue_goal_4c00(m):
    """the slit event pending (F4 seventh milestone, boot0 instruction
    266; HELD 9 words 4c00 4c01 4c08 4c09 4c03-4c07): 4c08 tests pstr bit
    18 (the form of execute's 4cc5); clear, 4c09 goes back to the plain
    enqueue and the event stays pending (pstr, slit_check) for the next
    proceed / execute.  Bit 18 set (4c0a -> 4c1a -> 4d3f) is not run.
    Injection 'enq_slit_bit18' (the arm taken as if bit 18 were set)"""
    if m.s.flags.get('slit_check'):
        if m.s.w1f[1] & (1 << 18) or 'enq_slit_bit18' in INJECTED:
            raise Unreached('enqueue_goal: pstr %08x, the bit 18 arm (4c0a -> 4d3f) not run'
                            % m.s.w1f[1])
    enqueue(m, m.x, m.label())
    if 'enq_w10_off' not in INJECTED:
        # F4 thirty-first milestone (OBSERVED ipl:boot/0 52734466, the last
        # W10 writer before the run-out's send at 52734477): 4c00 W10 :=
        # MDR1, the label as an INT (4c03 writes {COD, W10} into cell 12;
        # mekbn rtl).  Every enqueue_goal that changed the held W10 on
        # 35000000-52734477 (136094) left {INT, label}.  INFERENCE,
        # word-scoped (the arms past 4c08 that rewrite it, 4c0f 4c12 4c1a,
        # NOT run).  Injection 'enq_w10_off'
        m.w10 = (INT, m.label())


def module_entry(m, a, key):
    """the code address of the predicate key in the module whose
    descriptor cell is a (TM-662 fig. 2, as pimm.Machine.entry; the
    firmware's walk 4c4c-4c5b, HELD 32): -> (code, R03 after the walk)"""
    table = a + 2 + m.M(a + 1)[1]
    slot = table + 1 + (key[1] & m.M(table)[1])
    st, sv = m.M(slot)
    if st != INT:
        raise Unreached('module slot %08x: %s' % (slot, fmt((st, sv))))
    cnt = sv >> 16
    for k in range(cnt):
        p = slot + sx16(sv) + 2 * k
        if m.M(p) == key:
            # R03, the walk's count (4c52 := cnt; 4c55 and each 4c57 one
            # less, MCF 1): the first entry of one leaves 4c56 for 4c59
            # (HELD 32); the second of three goes 4c57 4c56 4c57 4c58 (F4,
            # ipl:boot/0 instruction 12: R03 0, HELD).
            #
            # F4 sixth milestone (the held words decided: R03 = 0 in all
            # three walks seen, cnt 1 / entry 0, cnt 2 / entry 0 (193122483:
            # 4c52 4c55 4c56 4c57 4c58), cnt 3 / entry 1; f4_arms eex_walk_*
            # on the held words: cnt 1-3, every entry): 4c56's branch to 4c59
            # is the walk's count run out (MCF 1's counter at 0), not the
            # key; 4c57 loops back while the key differs.  So a match at
            # entry k before the last leaves R03 = cnt - 2 - k (4c58); the
            # last entry's compare is tested at 4c59 (a return on a
            # mismatch), R03 = 0.
            # INFERENCE (word-scoped: 4c56 / 4c57).  Injections
            # 'walk_r03_plain' (cnt - k - 1), 'walk_r03_fifth' (the fifth
            # milestone's: entry 0 cnt - 1, entry 1 cnt - 3)
            if 'walk_r03_plain' in INJECTED:
                r03 = cnt - k - 1
            elif 'walk_r03_fifth' in INJECTED:
                r03 = cnt - 1 if k == 0 else cnt - 3
            else:
                r03 = 0 if k == cnt - 1 else cnt - 2 - k
            return (p + 1 + sx16(m.M(p + 1)[1])) & M32, r03
    # (a key in no entry: 4c56 -> 4c59 at the last, 4c59 returns on the
    # compare, 4c38 -> 4c3b .. the undefined-predicate path, ref/pu stops
    # at 4d12; f4_arms eex_walk_c*_absent, held-stop)
    raise Unreached('module walk: no such predicate %s' % fmt(key))


def deref_plain(m, w):
    """follow REF words to the end of the chain (no freeing)"""
    n = 0
    while w[0] & ~1 == REF:
        c = m.M(w[1])
        if c[0] == UNDF:
            return w
        w = c
        n += 1
        if n > DEREF_PLAIN_MAX:
            raise Unreached('deref: a cycle')
    return w


# F4 fifth milestone (OBSERVED MODEL-STARTED 193122483: execute_external's
# module field a chain of REFx well past 64, 293 held words 0e35 0e36 0e21
# per hop): the chain is followed to its end (OURS bound: a real cycle
# loops on the held words too).  Injection 'deref_plain_64' (the old 64).
DEREF_PLAIN_MAX = 1 << 20


def external(m, cached=False):
    """the descriptor at the label: cache {DREF, code}, the module
    dereferenced to {MOD, a}, then the walk (4c2f-4c3a, HELD 32, 34)"""
    e = m.label()
    if 'deref_plain_64' in INJECTED:
        globals()['DEREF_PLAIN_MAX'] = 64
    c = m.M(e)
    if cached and c[0] == DREF and 'external_cached_off' not in INJECTED:
        # F4 fifth milestone (OBSERVED MODEL-STARTED 617: 4cdc 4c2f 4c30
        # 4cdd-4ce1, 8 words; f4_arms eex_cached): the cache field filled
        # by an earlier call: 4c30 returns at once, the code is the
        # cache's, R03 unchanged
        return c[1]
    if c != (INT, 0):
        raise Unreached('external: a filled cache field')
    mod = deref_plain(m, m.M(e + 1))
    if mod[0] != MOD:
        raise Unreached('external: module field %s' % fmt(mod))
    code, r03 = module_entry(m, mod[1], m.M(e + 2))
    m.setM(e, (DREF, code))
    m.setM(e + 1, mod)
    m.setR(3, (INT, r03))
    return code


@routine('enqueue_goal_external')
def enqueue_goal_external_4c0d(m):
    # F4 fourteenth milestone (OBSERVED, ipl:boot0 1700: 4c0d 4c2f 4c30,
    # 17 words): a filled cache field is taken as execute_external's is.
    # Injection 'egx_cached_off'
    if m.s.flags.get('slit_check') and 'egx_slit_off' in INJECTED:
        raise Unreached('enqueue_goal_external: a slit event pending, its event arm not run')
    code = external(m, cached='egx_cached_off' not in INJECTED)
    enqueue(m, m.x, code)
    if 'egx_w10_off' not in INJECTED:
        # F4 thirty-third milestone: 4c12 'W10 <- MAR1' (mekbn rtl), the
        # code address {COD, code} 4c26 writes into cell 12; OBSERVED on 33
        # steps.  INFERENCE, word-scoped.  Injection 'egx_w10_off'
        m.w10 = (COD, code)


HPR = 0xa0000014           # (10 : 14), the CSP's 'hpr' (csp_system_address_table)
GSEB_CELL, GSESH_CELL = 0xb6, 0xb7     # PIMM.PARAM gseb / gsesh (u3_goals PARAM_PLAIN)
PSTR_HIGH_PRIO = 0x10000   # W1f ('pstr') bit 16, VPIM's _HIGH_PRIO_GOAL_EVENT (INFERENCE)


def prio_entry(m, prio):
    """the goal stack entry of a priority: gseb + (prio >> gsesh) * 4
    (4d38-4d3e, HELD 1142; VPIM s_GetEntryPosition, 4-cell entries)"""
    return (m.M(GSEB_CELL)[1] + ((prio & M32) >> m.M(GSESH_CELL)[1] << 2)) & M32


def entry_links_ok(m, e, c):
    """link_entry below runs for the empty entry E, the current entry C"""
    if e < c and 'entry_below_event' not in INJECTED:
        return True
    return not m.s.w1f[1] & PSTR_HIGH_PRIO


def link_entry(m, e, c):
    """4d21-4d37, a goal just pushed on the empty entry E (not C, the
    current goal's), VPIM f_PushGoalToStackWithPriority_Sub's cases
    (HELD-SOURCE for the algorithm):
      E above C (4d22 goes to 4d24), no higher entry yet (2.a): pstr |=
        bit 16 and slit_check (the event: 4d25), hpr := {REFo, E}, [E + 1]
        := {REFo, C}, [C + 2] := {REFo, E} (4d2a-4d2c);
      E below C (4d23 -> 4d2d, F4 thirty-third milestone, (1.c)): no event;
        E goes into the list below C in order: down the lower links (cell
        1) while the next entry is above E (4d2f-4d31), then [E + 1] := the
        next lower one, [E + 2] := the one above, and their links to E
        (4d32-4d37).
    4d22 is 'goto 4d24 if' 4d21's own condition, C - E negative (CNDF 3 on
    4d1c's YR).  Until the thirty-third milestone ref/pu did not form that
    condition (4d21 is a JMPF 1 word: pu.J1_CNDF_WORDS) and 4d22 tested the
    'E empty' of 4d20, so an entry below C took the event arm and ran
    before the goals above it: wrong against VPIM, found at ipl:boot/0
    191749261.  Injection 'entry_below_event' (the old reading)"""
    if e < c and 'entry_below_event' not in INJECTED:
        hi, lo = c, m.M(c + 1)
        while lo[0] == REF and lo[1] > e:
            hi, lo = lo[1], m.M(lo[1] + 1)
        m.setM(e + 1, lo)
        m.setM(e + 2, (REF, hi))
        m.setM(hi + 1, (REF, e))
        if lo[0] == REF:
            m.setM(lo[1] + 2, (REF, e))
        return
    if m.s.w1f[1] & PSTR_HIGH_PRIO:
        raise Unreached('a goal enqueued on entry %08x with a higher entry waiting (4d26), not run' % e)
    m.setM(HPR, (REF, e))
    m.setM(e + 1, (REF, c))
    m.setM(c + 2, (REF, e))
    m.s.w1f = (m.s.w1f[0], m.s.w1f[1] | PSTR_HIGH_PRIO)
    m.s.flags['slit_check'] = True


@routine('enqueue_goal_with_priority')
def enqueue_goal_with_priority_4c5c(m):
    """x the priority, the label, the arity in the next cell's top byte
    (HELD 1142, 45 words; VPIM f_PushGoalToStackWithPriority_Sub,
    functions/f_reduce_goal_queue.psl.c 194-310, HELD-SOURCE for the
    algorithm).  R10's record takes {GOAL, arity}, {COD, label}, the
    priority (cell 13), R13, and the link; R10 := the next off R1b; crr -
    1, ccc + 1.  Not on R14: onto the stack of the priority's own entry E
    ([E] := {HOOKo, record}, cell 15 E's old top).  Run arm only (VPIM
    (2.a)): E empty, above the current goal's entry C (R12), no higher
    entry yet (pstr bit 16 clear): pstr |= bit 16 and slit_check set (the
    event: 4d25), hpr := {REFo, E}, [E + 1] := {REFo, C}, [C + 2] :=
    {REFo, E}.  Every other arm raises."""
    prio = m.A(m.x)
    if prio is None or prio[0] != INT:
        raise Unreached('enqueue_goal_with_priority: priority %s, the dereference call 4caa not run'
                        % fmt(prio))
    if m.s.flags.get('slit_check') and (m.s.w1f[1] & 1 << 18 or 'egp_slit_off' in INJECTED):
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 13395143): 4c92
        # tests pstr bit 18 and returns on it clear.  Injection 'egp_slit_off'
        raise Unreached('enqueue_goal_with_priority: a slit event at 4c60 (4c92) not run')
    arity = m.M(m.pc + 1)[1] >> 24
    g = m.R(0x10)
    a = g[1]
    e, c = prio_entry(m, prio[1]), prio_entry(m, m.R(0x12)[1])
    same = e == c
    if same and 'egp_same_off' in INJECTED:
        raise Unreached('enqueue_goal_with_priority: the current entry (4d1e) not run')
    # F4 twenty-second milestone (OBSERVED ipl:boot/0 67987, HELD 37 words
    # 4c5c-4c61 4c25-4c2e 4c62 3349 334e 334f 4c63-4c65 4d1a 4d38-4d3e 4d1b
    # 4d3a-4d3e 4d1c-4d1e 4c66): the priority's entry is the current
    # goal's (4d1c equal): the record as the other arm's, but onto R14,
    # the ready chain, as enqueue_goal (4d1e [rec + 15] := R14; R14 :=
    # {HOOKo, rec}); no pstr / hpr / entry links.  Injection 'egp_same_off'
    # (the old raise)
    old = m.R(0x14) if same else m.M(e)
    # F4 twenty-sixth milestone (OBSERVED ipl:boot/0 13390285, HELD 39
    # words): another entry E that already holds goals: the record onto
    # E's stack ([E] := {HOOKo, record}, cell 15 := E's old top) and 4d21
    # returns: no pstr, hpr or entry links, as wake's and _push_prio's
    # non-empty arms (4d1f-4d21).  Injection 'egp_nonempty_off' (the old
    # raise)
    nonempty = old != NIL and not same
    if nonempty and 'egp_nonempty_off' in INJECTED:
        raise Unreached('enqueue_goal_with_priority: a non-empty entry %08x not run' % e)
    # F4 twenty-first milestone, corrected in the thirty-third (ipl:boot/0
    # 61258, E below C): the goal goes into the list below C, no event
    # (link_entry).  Injection 'egp_below_raise' (the raise before both)
    if (prio[1] & M32) >> m.M(GSESH_CELL)[1] < (m.R(0x12)[1] & M32) >> m.M(GSESH_CELL)[1] \
            and 'egp_below_raise' in INJECTED:
        raise Unreached('enqueue_goal_with_priority: an entry below the current (4d23) not run')
    if 'egp_w10_off' not in INJECTED:
        # F4 thirty-third milestone: W10 := the label as an INT, as
        # enqueue_goal's 4c00 (4c26 writes {COD, W10} into cell 12);
        # OBSERVED on 4 steps (ipl:boot/0 13382322 .., 155065002: {INT,
        # e00027b2}).  INFERENCE, word-scoped.  Injection 'egp_w10_off'
        m.w10 = (INT, m.label())
    w1f = m.s.w1f
    if not same and not nonempty and not entry_links_ok(m, e, c):
        raise Unreached('enqueue_goal_with_priority: an existing higher entry (4d26) not run')
    m.setM(a, (GOAL, arity))
    m.setM(a + 12, (COD, m.label()))
    m.setM(a + 13, prio)
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, old)
    nxt = m.R(0x1b)
    link = m.M(nxt[1])
    if link[0] == ATOM and link != NIL:
        raise Unreached('enqueue_goal_with_priority: an R1b link %s not run' % fmt(link))
    m.setR(0x10, nxt)                    # 4c2e MAR1 := R1b, 4c62 R10 := MAR1: the tag as R1b holds it (u3_goals prio: REFo)
    if link == NIL:
        refill_records(m)                # 3350, as elsewhere (INFERENCE here until a run takes it)
    else:
        m.setR(0x1b, link)
    if same:
        m.setR(0x14, (HOOK, a))
        crr = m.R(0x15)
        m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
        m.setR(0x16, (INT, m.R(0x16)[1] + 1))
        m.setR(4, (COD, m.pc + 3))
        m.npc = m.pc + 2
        return
    m.setM(e, (HOOK, a))
    if nonempty:
        crr = m.R(0x15)
        m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
        m.setR(0x16, (INT, m.R(0x16)[1] + 1))
        m.setR(4, (COD, m.pc + 3))
        m.npc = m.pc + 2
        return
    if 'egp_no_links' not in INJECTED:
        link_entry(m, e, c)
    else:
        m.s.w1f = (w1f[0], w1f[1] | PSTR_HIGH_PRIO)
        m.s.flags['slit_check'] = True
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.setR(4, (COD, m.pc + 3))           # the END_WORD_R04 form, next + 1 (4c66)
    m.npc = m.pc + 2


PSTR_EVENTS = 0xdf0000         # 4ccc's opda (SC2F a: df ror 16), tested by 4cd1
CELL_201 = 0x201               # 4d00-4d01: R04 := 200 + 1 (u3_goals.SLICE_R04)


def execute_slit(m, code=None, runout=False):
    """execute with the slit event pending (HELD 1150, 44 words; u3_goals
    cmp_execute_slit): 4cc1 calls 4cc5; pstr bits 18 (4cc5) and 21 (4cc6)
    clear, pstr & df0000 non-zero (4cd1: no return); the goal requeued on
    R14 as crr's run-out requeues it: R10's record {GOAL, n}, A0..An-1
    (1c2c, R03 := -1, R06 := n), {COD, label}, R12, R13, the old R14;
    R14 := {HOOKo, record}; R10 := {HOOKo, the next off R1b}; crr - 2 + 1
    (4cc0, 4cd4); R16 + 1 (4c11); R04 := {INT, 201} (4d00-4d01).  The event
    stays pending (pstr, slit_check) for the code at 201.

    execute_external's twin (F4 seventh milestone, boot0 instruction 273,
    HELD 79 words): the walk 4cdc-4c3a gives the code, 4cdf XR := pstr and
    calls 4ce4 / 4ce5 (4cc5 / 4cc6's twins), 4ceb-4cf3 then the same requeue
    (4cf4, 4d00-4d01, 4c0f-4c15) with code the walk's (code given)."""
    pstr = m.s.w1f[1]
    if runout:
        pass
    elif pstr & (1 << 18) or pstr & (1 << 21):
        raise Unreached('execute: pstr %08x, the bit 18 / 21 arms (4cc7, 4ccd) not run' % pstr)
    elif not pstr & PSTR_EVENTS:
        raise Unreached('execute: pstr %08x, no event of df0000: 4cd2\'s return to 4cc2 not run' % pstr)
    n = m.x
    g = m.R(0x10)
    a = g[1]
    m.setM(a, (GOAL, n))
    if n > 11 and 'exec_slit_long_off' not in INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 192547596, arity
        # 12, HELD 56 words .. 1c35 x10 1c36 1c37 1c38-1c3e 1c40 332c 332d
        # 1c3b 1c3c 1c30-1c32): A0..A9 into the cells, the arguments from
        # A10 into a vector record off f(n - 10)p, cell 11 := it, as
        # suspend's.  Only 12 run.  Injection 'exec_slit_long_off'
        # (14: 199332944, 1c42 -> 3334; 13 and 15 by the same multiway,
        # INFERENCE.  Injection 'exec_slit_long14_off')
        if n != 12 and (not 13 <= n <= 15 or 'exec_slit_long14_off' in INJECTED):
            raise Unreached('execute: %d arguments at the run-out, not run' % n)
        for i in range(10):
            m.setM(a + 1 + i, m.A(i))
        v = m.pop2() if n == 12 else m.popn(n - 10)
        m.setM(a + 11, (VECT0 + 2 * (n - 10), v))
        for i in range(10, n):
            m.setM(v + i - 10, m.A(i))
    else:
        for i in range(n):
            m.setM(a + 1 + i, m.A(i))
    if n == 0 and 'exec_slit_zero_off' not in INJECTED:
        # F4 sixteenth milestone (decision 19's idle goal, execute 0 to 202,
        # with the wake set; HELD 31 words): 1c2d's test leaves the copy loop
        # out (1c2c -> 1c31): R03 := {GOAL, 0} (1c2c), R06 not written.
        # Injection 'exec_slit_zero_off' (the n > 0 rule: R03 -1, R06 := 0)
        m.setR(3, (GOAL, 0))
    else:
        m.setR(3, (GOAL, M32))
        m.setR(6, (INT, n))
    if code is None:
        # F4 twenty-fourth milestone: execute's slow path 4cd3 leaves W10 :=
        # {COD, the label} (HELD word; read by proceed 201's run-out send,
        # 46bc -> (10 : 2e), OBSERVED at ipl:boot/0 660895).  Not on
        # execute_external's walk (4ce3 / 4cec write W10 there, not read)
        m.w10 = (COD, m.label())
    if code is None or 'eex_slit_label' in INJECTED:
        code = m.label()
    m.setM(a + 12, (COD, code))
    m.setM(a + 13, m.R(0x12))
    m.setM(a + 14, m.R(0x13))
    m.setM(a + 15, m.R(0x14))
    if 'slit_no_requeue' not in INJECTED:
        m.setR(0x14, (HOOK, a))
    nxt = m.R(0x1b)
    link = m.M(nxt[1])
    m.setR(0x10, (HOOK, nxt[1]))
    if link[0] == ATOM:
        # F4 eleventh milestone (boot0 1577, HELD 171 words): 4c16 -> 3380,
        # R1b's refill as enqueue's (injection 'slit_refill_off')
        if 'slit_refill_off' in INJECTED:
            raise Unreached('execute: the R1b refill 3380 (4c16) not run')
        refill_records(m)
    else:
        m.setR(0x1b, link)
    crr = m.R(0x15)
    m.setR(0x15, (crr[0], (crr[1] - 2 + 1) & M32))   # the tag kept (F4 twelfth: an INT crr, boot/0 124)
    m.setR(0x16, (INT, m.R(0x16)[1] + 1))
    m.jump(CELL_201, INT)


PSTR_PROCEED_TESTED = (1 << 19) | (1 << 17) | (1 << 22) | (1 << 23) | (1 << 20)   # 21d8 .. 21ed


def proceed_slit(m):
    """proceed (the KL1 code at cell 201, u3_goals.CELL_201, INFERENCE)
    with the slit event pending (HELD 1150.1, 74 words; u3_goals
    cmp_slit_switch): R10's record back on R1b, crr - 1, R16 - 1 (216c-
    2172), 21d5 R10 off R1b again; pstr bits 19, 17, 22, 23, 20 clear, bit
    16 set (21fb): the current entry C := R14 (22de-22e1), R14 := the
    higher entry E's (hpr) top (22e2-22e3), pstr bit 16 and slit_check
    cleared (2200-2208), R1b := {HOOKo, R10's record} (339f), and E's top
    goal dispatched (220f-2224).  E's own cell is left as it was (the
    current entry's cell is written only when it is left).  VPIM
    f_HigherPriorityGoal + i_DequeueNewGoal (HELD-SOURCE for the algorithm)."""
    pstr = m.s.w1f[1]
    # (bit 16 too, a goal above waiting: the packets first, then the switch:
    # 199930397; injection 'pk_high_off')
    if pstr == 1 << 20 or pstr == 1 << 20 | PSTR_HIGH_PRIO and 'pk_high_off' not in INJECTED:
        # F4 twelfth milestone: the packet event arm (shoen.packet_event_arm)
        return shoen.packet_event_arm(m)
    if pstr == 1 << 19:
        # F4 sixteenth milestone: the network receive, then the packet arm
        # (shoen.network_event_arm; decision 20's OURS wake sets bit 19)
        return shoen.network_event_arm(m)
    if pstr == shoen.PSTR_ALARM:
        return shoen.alarm_event_arm(m)
    if pstr & PSTR_PROCEED_TESTED:
        raise Unreached('proceed: pstr %08x, an event arm of 21d8-21ed not run' % pstr)
    if not pstr & PSTR_HIGH_PRIO:
        raise Unreached('proceed: pstr %08x, bit 16 clear: the arm past 21fb not run' % pstr)
    g = m.R(0x10)
    m.setM(g[1], (VECT0x, m.R(0x1b)[1]))
    crr = m.R(0x15)
    # F4 twenty-second milestone (OBSERVED ipl:boot/0 68481, an INTo crr
    # since the proceed at 212): 216c-2172's crr - 1 keeps the tag, as the
    # proceed's (line 'proceed_crr_goal').  Injection 'slit_crr_goal'
    m.setR(0x15, (GOAL if 'slit_crr_goal' in INJECTED else crr[0], (crr[1] - 1) & M32))
    m.setR(0x16, (INT, m.R(0x16)[1] - 1))
    c = prio_entry(m, m.R(0x12)[1])
    if 'switch_no_save' not in INJECTED:
        m.setM(c, m.R(0x14))
    low = m.M(c + 1) if m.R(0x14)[0] & ~1 == ATOM else NIL
    if low[0] == REF and 'slit_unlink_off' not in INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199532832, HELD ..
        # 22e0 22e4 21cb-21d3 22e5 ..): the entry left is empty (R14 nil) and
        # has a lower one: it is taken out of the middle of the links
        # ([E + 1] := the lower, [the lower + 2] := E), its cells := nil.
        # Injection 'slit_unlink_off'
        up = m.M(c + 2)
        m.setM(c, NIL)
        m.setM(c + 1, NIL)
        m.setM(c + 2, NIL)
        if up[0] == REF:
            m.setM(up[1] + 1, low)
        m.setM(low[1] + 2, up)
    h = m.M(HPR)
    if h[0] != REF:
        raise Unreached('proceed: hpr %s' % fmt(h))
    top = m.M(h[1])
    if top[0] != HOOK:
        raise Unreached('proceed: the higher entry %08x holds %s' % (h[1], fmt(top)))
    m.s.w1f = (m.s.w1f[0], pstr & ~PSTR_HIGH_PRIO)
    m.s.flags['slit_check'] = False
    m.setR(0x1b, (HOOK, g[1]))
    m.setR(0x10, top)
    dispatch(m, top[1])


def empty_arm(m):
    """R14 nil at a pick (proceed's 2170 / suspend's tail -> 21b2, HELD
    1150.4, the higher goal's suspension): pstr bit 16 clear (21b3); the
    current entry C (R12's, 21bb) emptied: C := nil, C + 1 (its lower
    link) := nil, and the lower entry L's higher link L + 2 := nil (21c6-
    21ca); L's top goal dispatched (R14 := L's stack).  hpr is left as it
    was.  The lowest entry (no lower link) is not run."""
    top = empty_unlink(m)
    m.setR(0x10, top)
    dispatch(m, top[1])


def empty_unlink(m):
    """21b2-21ca, the unlinking part of empty_arm -> the lower entry's top"""
    if m.s.w1f[1] & PSTR_HIGH_PRIO:
        raise Unreached('the empty arm with pstr bit 16 set (21b4) not run')
    c = prio_entry(m, m.R(0x12)[1])
    low = m.M(c + 1)
    if low[0] != REF:
        raise Unreached('the empty arm at entry %08x: no lower entry (%s), not run' % (c, fmt(low)))
    m.setM(c, NIL)
    if 'empty_no_unlink' not in INJECTED:
        m.setM(c + 1, NIL)
        m.setM(low[1] + 2, NIL)
    top = m.M(low[1])
    if top[0] != HOOK:
        raise Unreached('the empty arm: the lower entry %08x holds %s' % (low[1], fmt(top)))
    return top


@routine('execute_external')
def execute_external_4cdc(m):
    reduction_end(m)
    cached = m.M(m.label())[0] == DREF
    if m.s.flags.get('slit_check') and cached and 'eex_slit_cached_off' in INJECTED:
        raise Unreached('execute_external: the slit event pending with the cache filled'
                        ' (4c30\'s return, then 4cdf) not run')
    code = external(m, cached=True)
    if m.s.flags.get('slit_check'):
        if cached and 'eex_slit_cached_w10_off' not in INJECTED:
            # F4 thirty-third milestone (OBSERVED ipl:boot/0 195463547, HELD
            # 44 words 4cdc 4c2f 4c30 4cdd-4cdf 4ce4 4ce5 ..): the cached
            # code, then the same requeue; W10 := {COD, code}.  Injections
            # 'eex_slit_cached_off' (the old raise), 'eex_slit_cached_w10_off'
            m.w10 = (COD, code)
        return execute_slit(m, code)
    crr = m.R(0x15)
    if (crr[1] <= 2 or crr[1] & 0x80000000) and 'eex_runout_off' not in INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 62354854, crr 1,
        # HELD 43 words 4cdc 4c2f 4c30 4cdd-4ce3 4cf2 4cf4 ..): 4cde takes
        # the sign as execute's 4cc1: the run-out, the goal requeued, W10
        # := {COD, code} (4ce3).  Injection 'eex_runout_off' (crr - 2, the
        # code)
        m.w10 = (COD, code)
        return execute_slit(m, code, runout=True)
    # F4 twenty-second milestone (OBSERVED MODEL-STARTED, f4_segments 1282
    # +3105 and 2023 +2365: an INTo crr, held 00:..): crr - 2 keeps the
    # tag, as proceed's.  Injection 'eex_crr_goal' (GOAL always)
    m.setR(0x15, (GOAL if 'eex_crr_goal' in INJECTED else crr[0], (crr[1] - 2) & M32))
    m.jump(code)


@routine('proceed')
def proceed_216c(m):
    """the scheduler (216c-2224, u2_append's notes, HELD 49): R10's record
    onto R1b, R10 := R14, R14 := its link, R04 := its code, the
    arguments into A0.. (cells 1.., at least two), R03 := arity - 3"""
    reduction_end(m)
    if m.s.flags.get('slit_check'):
        # F4 thirty-second milestone (OBSERVED ipl:boot/0 114192942, HELD
        # 644 words 216c-216f 217a-217d 219b-21a0 217e-2187 104a-105f
        # 2188-2190 2209 .. 21d7-21f7 4820-4848 (4811 -> 13bf, 4812 -> 1000)
        # 4822-4825 21f8-2224): with the slit event pending AND crr run
        # out, 216e's sign test of crr - 1 goes to the run-out arm 217a
        # first; its own packet loop then takes the pending packets.  Seen
        # apart before: the event alone (216f-2172 21d4, 90964564) and the
        # run-out alone.  INFERENCE (one case).  Injection
        # 'runout_before_slit_off' (the event arm first, the old order)
        c = m.R(0x15)
        if not ((c[1] - 1 <= 0 or c[1] & 0x80000000 and 'proceed_runout_neg_off' not in INJECTED)
                and 'runout_before_slit_off' not in INJECTED):
            return proceed_slit(m)
    g = m.R(0x10)
    crr0 = m.R(0x15)
    if crr0[1] - 1 <= 0 or crr0[1] & 0x80000000 and 'proceed_runout_neg_off' not in INJECTED:
        # F4 thirtieth milestone: the run-out's refusal of a goal with no
        # foster parent in cell 14 comes before 216c's push (shoen)
        import shoen
        shoen.runout_precheck(m)
    m.setM(g[1], (VECT0x, m.R(0x1b)[1]))
    m.setR(0x1b, (INT, g[1]))
    crr = m.R(0x15)
    # (a negative crr, F4 twenty-eighth milestone, OBSERVED ipl:boot/0
    # 17676637 after execute's run-out on crr -1: 216e's sign test, so the
    # run-out arm too.  Injection 'proceed_runout_neg_off' (unsigned))
    if crr[1] - 1 <= 0 or crr[1] & 0x80000000 and 'proceed_runout_neg_off' not in INJECTED:
        # F4 twenty-fourth milestone (owner decision 33): the held run-out
        # arm 216d-2224 (shoen.crr_runout)
        import shoen
        return shoen.crr_runout(m, g[1])
    # 216d's subtract keeps crr's tag (F4 fourteenth milestone, OBSERVED at
    # the proceed at 212 after apply, whose R15 carried {INTo, ..} from the
    # foster parent's quota: every proceed before met a {GOAL, ..} crr).
    # Injection 'proceed_crr_goal' (the old rule, the tag GOAL)
    m.setR(0x15, (GOAL if 'proceed_crr_goal' in INJECTED else crr[0], (crr[1] - 1) & M32))
    top = m.R(0x14)
    if top[0] == ATOM:
        # F4 seventh milestone (boot0 instruction 276, the proceed at 211
        # after the merger goal at 210; HELD 40 words 216c-2170 21b2-21ba
        # 2171-2173 2213-2224): 2170 goes to the empty arm 21b2 (the lower
        # entry's top, as from suspend, HELD 1150.4), which returns to 2171:
        # R16 - 1 and the dispatch.  Injection 'proceed_empty_off'
        if 'proceed_empty_off' in INJECTED:
            raise Unreached('proceed: the ready stack is empty (21b2), not run')
        m.setR(0x16, (INT, m.R(0x16)[1] - 1))
        return empty_arm(m)
    a = top[1]
    m.setR(0x10, top)
    m.setR(0x16, (INT, m.R(0x16)[1] - 1))
    if m.M(a + 14) == m.R(0x13) and m.M(a)[1] <= 11 and 'xr_proceed_off' not in INJECTED:
        # F4 thirty-third milestone (read at ipl:boot/0 199794791, wait_value
        # 3544 after proceed, try_me_else and put_structured_constant): 2224
        # 'XR <- W1f', the pstr word.  INFERENCE (mekbn), compared with the
        # held XR at every boundary.  Injection 'xr_proceed_off'
        m.xr = m.s.w1f
    dispatch(m, a)


def dispatch(m, a, fp_done=False):
    """take the goal record a as the current goal (proceed's 2171-2224,
    suspend's tail): R04 := its code, R12 := its priority (cell 13), its
    foster parent (cell 14) R13's, R14 := its link (cell 15), R03 := lc
    = arity - 3, the arguments into A0.. (at least two), R06 := their
    count (HELD 49, 178, 470, 1113)"""
    code = m.M(a + 12)
    m.setR(0x12, m.M(a + 13))
    if m.M(a + 14) != m.R(0x13) and not fp_done:
        return other_foster_parent(m, a)
    m.setR(0x14, m.M(a + 15))
    n = m.M(a)[1]
    m.setR(3, (GOAL, (min(n - 3, -1)) & M32))       # lc after 2218-2222 (HELD 420)
    k = max(n, 2)
    m.setR(6, (INT, k))
    ext = m.M(a + 11) if n > 11 else None
    if ext is not None and 'goal_ext_off' not in INJECTED:
        # F4 twenty-first milestone (OBSERVED ipl:boot/0 64884, arity 13,
        # HELD 2213-2222 2228-2230 30b4 3095 3096 308b 3094 30a7 3097 3098
        # 2231 2232): past ten arguments cell 11 holds {VECT(n - 10)o, b},
        # the rest: A10.. := b's cells, then b back on its size list
        # ((10 : n - 10) := {VECT0x, b}, [b] := the old head).  Only n 13
        # (VECT3o) run.  Injection 'goal_ext_off'
        # F4 twenty-fourth milestone (OBSERVED ipl:boot/0 754204, arity 12,
        # HELD 2228-222f 2230 30b4 3095 3096 308a 2231): a VECT2o extension
        # goes back on R1a (the two-cell list, 308a: [b] := {VECT0x, R1a},
        # R1a := {VECT0x, b}), not on a (10 : k) list.  Injection
        # 'goal_ext2_off'
        j = n - 10
        if ext[0] == VECT and 'goal_ext_long_off' not in INJECTED:
            # (17 and more: a long vector, its body the rest; both collected,
            # 30bc-30c4; F4 thirty-third milestone, OBSERVED ipl:boot/0
            # 200188885 (17), 200188960 (18).  Injection 'goal_ext_long_off')
            from bodies import collect_long_vector
            body = m.M(ext[1])[1]
            for i in range(10):
                m.setA(i, m.M(a + 1 + i))
            for i in range(j):
                m.setA(10 + i, m.M(body + i))
            collect_long_vector(m, ext)
            m.jump(code[1], code[0])
            return
        # (arity 14, a VECT4o, on (10 : 4): F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199296942; injection 'goal_ext4_off')
        # (15, a VECT5o: 199333899; injection 'goal_ext5_off'; 16, a VECT6o:
        # 199455996, HELD .. 308e 3094 30a7 3097 3098; injection 'goal_ext6_off')
        if ext[0] != VECT0 + 2 * j or j not in (2, 3, 4, 5, 6) \
                or j == 6 and 'goal_ext6_off' in INJECTED \
                or j == 4 and 'goal_ext4_off' in INJECTED \
                or j == 5 and 'goal_ext5_off' in INJECTED \
                or j == 2 and 'goal_ext2_off' in INJECTED:
            raise Unreached('dispatch: arity %d, the extension %s not run' % (n, fmt(ext)))
        for i in range(10):
            m.setA(i, m.M(a + 1 + i))
        for i in range(j):
            m.setA(10 + i, m.M(ext[1] + i))
        if j == 2:
            old = m.R(0x1a)
            m.setM(ext[1], (VECT0x, old[1]))
            m.setR(0x1a, (VECT0x, ext[1]))
        else:
            head = 0xa0000000 + j
            old = m.M(head)
            m.setM(head, (VECT0x, ext[1]))
            m.setM(ext[1], old)
        m.jump(code[1], code[0])
        return
    for i in range(k):
        m.setA(i, m.M(a + 1 + i))
    m.jump(code[1], code[0])


VECT3o_TAG = 0x16


def other_foster_parent(m, a):
    """the goal a's foster parent C (cell 14) is not R13 (2214 / 2215's
    call 2250; F4 tenth milestone, OBSERVED at ipl:boot/0's 33, the new
    shoen's apply goal, 116 held words with the dispatch after it): R06 :=
    0 (2215); C's state cell C + 1 tested (2269) and its queue C + 2 made
    the goal's ([C + 2] := {HOOKo, a}, [a + 15] := C's old queue, 229c-
    229f), R14 := a's old link, R10 := R14 (22a3-22a4), and the dispatch
    goes on (220e -> 2210: R14 nil -> 21b5, the empty arm; else 2211).
    Only C + 1 = {INT, 104} (create_shoen's, the child not yet started) is
    run; the 2251 / 2258 / 2264 / 2296 / 2298 / 22a0 arms are NOT"""
    fp = m.M(a + 14)
    if fp is not None and fp[0] == VECT3o_TAG and 'fp_vect3o_off' not in INJECTED:
        # F4 fifteenth milestone (OBSERVED, boot/0 1972 / boot0 1946: the
        # goal new_atom deferred, woken by supply_atom_number, its cell 14
        # {VECT3o, b} with b = {R13 then, MOD, pc - m}, bodies.new_atom_defer):
        # 2251's tag branch, 2252-2256: W17 := [b] (the foster parent then),
        # then 2257 on as for an FPREC.  The offset into b (as1_2 at 2252 /
        # 2253) NOT discriminated: 0 here.  Only [b] an FPREC other than R13
        # is run.  Injection 'fp_vect3o_off' (the old stop)
        # Owner decision 18 (2d2 laid): the next deferred new_atom goal's
        # [b] IS R13 (OBSERVED, boot0 1948 / boot/0 at the proceed 213): the
        # held words take the same 2257-2279 path, saving R13's counters
        # (130d) and loading them back (1312), 59 words.  Run as the switch
        # with C = R13.  Injection 'fp_vect3o_same_off' (the old raise)
        fp = m.M(fp[1])
        if fp is not None and fp == m.R(0x13) and 'fp_vect3o_same_off' in INJECTED:
            raise Unreached('another foster parent (2250): the VECT3o names R13 %s, not run'
                            % fmt(fp))
        if fp is None or fp[0] != FPREC:
            raise Unreached('another foster parent (2250): the VECT3o\'s cell 0 %s, R13 %s, not run'
                            % (fmt(fp), fmt(m.R(0x13))))
    if 'fp_park_off' in INJECTED or fp[0] != FPREC:
        raise Unreached('another foster parent (2250): %s' % fmt(fp))
    c = fp[1]
    if m.M(c + 1) == (INT, 0) and m.M(c + 7) == NIL and not m.s.flags.get('slit_check') \
            and m.R(0x13)[0] == FPREC and 'fp_switch_off' not in INJECTED:
        return fp_switch(m, a, c)
    if m.M(a + 14)[0] != FPREC:
        raise Unreached('another foster parent (2250): through a VECT3o to %s, state %s, not run'
                        % (fmt(fp), fmt(m.M(c + 1))))
    if m.M(c + 1) != (INT, 0x104) or m.s.flags.get('slit_check'):
        raise Unreached('another foster parent (2250): the state %s, not run' % fmt(m.M(c + 1)))
    m.setR(6, (INT, 0))
    old = m.M(c + 2)
    link = m.M(a + 15)
    m.setM(c + 2, (HOOK, a))
    m.setM(a + 15, old)     # NOT discriminated at 33: C's queue and a's link both nil
    m.setR(0x14, link)
    m.setR(0x10, link)
    if link == NIL:
        return empty_arm(m)
    if link[0] != HOOK:
        raise Unreached('another foster parent: the next goal %s, not run' % fmt(link))
    dispatch(m, link[1])


def fp_switch(m, a, c):
    """F4 fifteenth milestone (OBSERVED, boot/0 1877 / boot0 1941, the
    suspend's tail and otherwise's: the next goal a runs under the child's
    foster parent C, running (C + 1 = 0, nothing at C + 7)): 2257-2258 /
    2263-2264 / 2268-226b (C's state 0), 226c-226d R13 non-zero -> 130d
    (R13's counters saved: [R13 + 3] := R16, [R13 + 6] += crr), 226e-226f
    R13 := C, 2270-2271 -> 1312 (R16 := [C + 3], C's counters loaded),
    2272-2279 (C + 7 nil), then the dispatch goes on at 2216 under C.
    The same switch as the packet arm's high exit (shoen._arm_exit_high),
    there without the save because 21f7 left R13 0.  No VPIM routine is
    cited for it (none found by name); the shape is the held words'.
    Injection
    'fp_switch_off' (the old stop), 'fp_switch_nosave' (R13's counters
    not saved)"""
    import shoen
    old = m.R(0x13)[1]
    if 'fp_switch_nosave' not in INJECTED:
        shoen.fp_save(m, old)
    m.setR(0x13, (FPREC, c))
    m.setR(0x16, m.M(c + 3))
    shoen.fp_load(m, c)
    dispatch(m, a, fp_done=True)


import guards  # noqa: E402,F401  (registers its routines)
import unify  # noqa: E402,F401
import bodies  # noqa: E402,F401
import heap  # noqa: E402,F401
import structs  # noqa: E402,F401
import arith  # noqa: E402,F401  (F3 family (A): the integer built-ins)
import vector  # noqa: E402,F401  (F3 family (B): the vector and string built-ins)
import scsi  # noqa: E402,F401  (F3 family (D): the SCSI built-ins)
import shoen  # noqa: E402,F401  (F3 family (H): shoen, processor and timer built-ins)
import raises  # noqa: E402,F401  (F4 thirty-third milestone: raise and %exception)
import data  # noqa: E402,F401  (F3 family (G): data, unify and wait)
import f4  # noqa: E402,F401  (F4: the routines the counted run adds)


def _load_code():
    """F3 family (E): the code and module built-ins, ref/pimf/code.py,
    loaded by path (the name is the standard library's `code` too).  When
    ref/pimf is first on sys.path, `import code` anywhere (pdb does) loads
    this file instead of the library's, which then imports pimf: that
    half-loaded module is returned here and registers its routines when it
    finishes (pdb imports; its `interact` command would not work)"""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'code.py')
    mod = sys.modules.get('code')
    if mod is not None and os.path.abspath(getattr(mod, '__file__', '') or '') == path:
        return mod
    spec = importlib.util.spec_from_file_location('pimf_code', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['pimf_code'] = mod
    spec.loader.exec_module(mod)
    return mod


code = _load_code()
import float as float_family  # noqa: E402,F401  (F3 family (F): the floating-point built-ins; after bodies)
