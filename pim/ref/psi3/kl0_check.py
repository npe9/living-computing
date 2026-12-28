#!/usr/bin/env python3
"""F6 / U5 first milestone: held KL0 instructions of held compiled ESP
code, executed on the held PSI-III firmware (syspsi, decoded through
sysidat), compared at instruction boundaries with psi/kl0.py's KL0
machine.  The method is ref/pu/routine_check.py's (F2): the higher-level
model (here psi/kl0.py, OURS) runs a held workload and drives itself; at
each executed instruction of a kind with a set-up form, its state goes
into a FRESH PU (MODEL-STARTED), the held words run, and the post-state
is compared with the model's own step.

    python3 ref/psi3/kl0_check.py             the census table
    python3 ref/psi3/kl0_check.py --suite     the pins, one PASS line (in run_tests.sh)
    python3 ref/psi3/kl0_check.py --seq       the longest held stretch, in lockstep
    python3 ref/psi3/kl0_check.py --synth     the SYNTHETIC sweep (second milestone)
    python3 ref/psi3/kl0_check.py --inject NAME [--suite]
    python3 ref/psi3/kl0_check.py --injections [--check]

THE WORKLOAD (held code, HELD-SOURCE)
kl0.census(): every method of the classes of the six held packages
(pimfep, pimscsi, pimmcsp, pimmutil, mpsicspR, paragraph; loaded by
kl0.load_six from the held .ptf files) that need no SIMPOS class, each
called once on a fresh machine.  These are compiled ESP programs that ran
under SIMPOS (SIMPOS's own classes are not held, docs/simpos/README.md);
the instruction cells executed are the held ones.  kl0.py is not patched by the harness:
it is driven through Machine.trace.

THE SAMPLE
Every executed instruction (cell tag 0x20 pmi / 0x21 blt) is censused by
decode index (sysidat.index) and operand shape.  For a kind in
kl0_pu.FORMS0, the model's register file before it (the trace call of
the instruction) and after it (the trace call of the next instruction)
is the pre / post state; up to SAMPLES_PER_SHAPE samples per shape are
run.

PROJECTION (OURS)
An integer in -2^31..2^31-1 -> (0, value mod 2^32): KL0 tag 0 = int
(layers/KL0.md 2, an anchor of the tag-table pairing; also what PINT's
nano immediate EMO2 stamps, so a held field agrees).  An atom -> (1, a
serial) (tag 1 = atom, an anchor; the number OURS).  Any other term
(variable, list, vector, string, object, ...) -> (0x3f, a serial): an
opaque word with no KL0 meaning, the same object the same word.  A
register the model never set is STALE in the PU (any decisive use
raises).  Fourth milestone: nil -> (1, 0) (get_nil's words, INFERENCE);
a variable's register word stays opaque, and what its chain reaches when
the instruction ran (Sample.vars) is given to the S-stage dereference
stand-in (kl0_pu.sderef): a bound variable its value's word, an unbound
one a cell at VAR_AREA + its serial, tagged gundf 4 or lundf 5 (ARMS).

COMPARED, per sample
- every A register (0..31) the model holds after the instruction, as
  projected, against the PU's; and every register the PU wrote;
- memory: none written (KL0 put_value / put_integer / add / subtract
  write none in the model), except, since the fourth milestone, the
  binding of an unbound variable (get_integer, get_nil) at its cell and,
  on an arm below the boundary, the trail push (run_sample's ARMS);
- the held routine reached its end word with no micro return pending.
Agreement by construction: the operand ROUTING into MDR1 / MDR2 is the
stand-in's (kl0_pu.FORMS0, OURS); what the held words decide is the
destination register (DSTF 9 / b = A[x] / A[z]), the value passed
through or computed by the ALU (ADD / SUB: AS1F 4 + AS2F 3, ALF), the
result tag (TGIF 2 stamp, EM1), and where the routine ends (the start
address, sysidat; the conditional end at 1121 / 1131).

RESULT LABELS
equal / DIFFER (a compared field differs; printed with the field) / STOP
(the stand-in or the PU refuses; printed with the reason) / NO FORM (a
kind with no set-up form: not run) / FINDING (the held words differ from
psi/kl0.py where kl0.py's answer is out of the machine's range: a 32-bit
overflow; since the fourth milestone also where kl0.py refuses, e.g. an
unbound operand of add, and the held words take the exception with a
code in W16) / REFUSED (SYNTHETIC only: kl0.py refuses the operands; the
held words' answer is printed).  A run that reaches the fail word or
the exception entry (kl0_pu.LEAVE) stops there and is judged against
whether the model went on to the next cell, failed, or trapped
(kl0.Trapped, compared by the code in W16; run_sample).  The suite
pins the counts.  Since decision 6 (third milestone, 2026-12-08)
kl0.py traps where the held words do, so FINDING and REFUSED have no
case left; both labels stay, for an injection or a regression.

Injections, OBSERVED: INJ_OBSERVED below (the pin keys each moves);
--injections --check re-runs every one in its own process and fails
where the set moved differs.  README.md "Injections" explains each.
"""
import collections
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'psi'))
import kl0_pu        # noqa: E402
import sysidat       # noqa: E402
import pu as PU      # noqa: E402  (ref/pu, via kl0_pu's path)
import setup as S    # noqa: E402
import kl0           # noqa: E402

M32 = 0xffffffff
OPAQUE = 0x3f
INT_TAG, ATOM_TAG = 0, 1
SAMPLES_PER_SHAPE = 40
SHAPE_CAP = {0x029: 44, 0x041: 1911, 0x0a2: 403}    # thirteenth milestone: every unify_variable_t and put_value_p sample run    # eighth milestone: get_short_constant's 44 held samples, every one run
NIL_ZERO = True        # injection 'nil_serial': nil projected as any other atom
MODEL_TRAP = True      # injection 'model_trap_off': a held sample's model trap not looked for


class Proj(object):
    """Model term -> PU word, one intern table per sample (OURS)."""

    def __init__(self):
        self.ids = {}

    def __call__(self, t):
        if isinstance(t, bool):
            return None
        if isinstance(t, int):
            if not -(1 << 31) <= t < (1 << 31):
                return None
            return (INT_TAG, t & M32)
        if t is kl0.NIL and NIL_ZERO:
            # fourth milestone: nil is atom 0 (INFERENCE from get_nil's held
            # words, kl0_pu 'x_tag0': 0020 tests the value for zero, 0024
            # binds {atom, 0}); every other atom's serial is 1 or more
            return (ATOM_TAG, 0)
        tag = ATOM_TAG if isinstance(t, kl0.Atom) else OPAQUE
        k = self.ids.setdefault(id(t), (len(self.ids) + 1, t))[0]
        return (tag, k)


ATOM_CELLS = True       # injection 'atom_cells_off': the workload without the atom cells


def atom_word(v, atom, proj):
    """An atom cell's instruction word: the atom's number in its low 24 bits."""
    return v if atom is None else v | proj(atom)[1]


def canon(idx):
    """The 32 get-atom entries are one entry repeated, the 32 puts too
    (kl0_pu, eighteenth milestone): one kind each."""
    return idx & 0xe0 if idx < 0x20 or 0x80 <= idx < 0xa0 else idx


def shape_of(t, state=None):
    """STATE: the variable's state when the instruction ran (Sample.vars);
    without it a variable's binding is read now, after the whole workload
    (the first three milestones' shapes: 'var-bound' then meant bound by
    the end, which for get_integer was the instruction's own bind)."""
    if isinstance(t, bool):
        return 'other'
    if isinstance(t, int):
        return 'int' if -(1 << 31) <= t < (1 << 31) else 'bigint'
    if isinstance(t, kl0.Atom):
        return 'atom'
    if isinstance(t, kl0.Var):
        if state is not None:
            return 'var' if state[0] is None else 'var-bound'
        return 'var-bound' if t.ref is not None else 'var'
    return type(t).__name__.lower()


def shape(idx, v, pre, vars=None):
    a, b = (v >> 16) & 255, (v >> 8) & 255
    form = kl0_pu.FORMS0.get(idx, (None,))[0]
    vars = vars or {}

    def sh(r):
        return shape_of(pre[r], vars[r][0] if r in vars else None) if r in pre else 'unset'
    if form == 'y':
        return (sh(b),)
    if form == 'c16':
        return ('imm<0' if v & 0x8000 else 'imm>=0',)
    if form == 'op_atom':
        return (sh(v >> 24 & 31),)
    if form in ('uval', 'vec_n', 'list_rr', 'x', 'x_reg', 'x_c8', 'x_c16_tag', 'x_tag0', 'x_env', 'x_pool'):
        return (sh(a),)
    if form in ('xy_imm', 'xy_br'):
        return tuple(sh(r) for r in (a, b))
    if form == 'alloc':
        return ('n=%d' % a,)
    return ()


class Sample(tuple):
    """A workload sample (code id, offset, cell tag, value, pre, post,
    went_on) with .vars: {register: (state at the instruction, state at
    the next)} for each register whose pre-state term is a kl0.Var; a
    state is (None,) unbound or ('bound', the term the chain reaches,
    chain length).  Taken when the trace calls, since the workload goes on
    to bind and unbind the same Var objects (fourth milestone)."""
    vars = {}
    env = (False, None, None)     # sixth milestone: (one frame, Y before, Y after)
    pool = None     # eighth milestone: get_short_constant's pool constant (repr, kind), as loaded
    smode = None    # thirteenth milestone: the unify mode at the instruction ('write' | 'read' | None)
    atom = None     # eighteenth milestone: an atom cell's atom (its word's low 24 bits: atom_word)
    built = None    # eighteenth milestone: at a clause's end, {first register: (its variable, the term built)}
    post_vars = {}  # thirteenth milestone: var_state of each register holding a Var after the instruction


def var_state(t):
    n = 0
    while isinstance(t, kl0.Var) and t.ref is not None:
        t, n = t.ref, n + 1
    return (None,) if isinstance(t, kl0.Var) else ('bound', t, n)


def var_states(x, regs=None):
    return {r: var_state(t) for r, t in x.items()
            if isinstance(t, kl0.Var) and (regs is None or r in regs)}


def workload():
    """Run the held workload; yield (code id, offset, cell tag, value, pre,
    post, went_on): went_on is True when the model's next instruction is
    the next cell of the same code (the instruction succeeded and did not
    jump), False when it is elsewhere (it failed, jumped or called)."""
    out = []
    orig = kl0.Machine.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        pending, atom_of = [], []
        run = [None, None, None]        # the consecutive run: code, offset, its first registers

        def tr(code, c):
            if (code.id, c[0]) != (run[0], run[1]):
                run[2] = dict(self.x)
            run[0], run[1] = code.id, c[0] + 1
            if pending:
                p, s0, (e0, y0), pool, smode = pending.pop()
                s = Sample(p + (dict(self.x), (code.id, c[0]) == (p[0], p[1] + 1)))
                s1 = var_states(p[4], s0)
                s.vars = {r: (s0[r], s1[r]) for r in s0}
                # sixth milestone: Y traced (the environment's permanent
                # variables before and after, and whether it is one frame)
                s.env = (e0 is not None and e0 is self.env, y0,
                         list(self.env.y) if self.env is not None else None)
                s.pool = pool[0] if pool else None
                s.smode = smode
                s.post_vars = var_states(self.x)
                if s.pool:
                    # the binding as it stands now (a string is mutable: the
                    # workload may set its elements later)
                    b = var_state(p[4].get((p[3] >> 16) & 255))
                    s.pool += (repr(b[1]) if b[0] == 'bound' else None,)
                s.atom = atom_of.pop()
                if c[1] == 0x20 and c[3] >> 24 == 0xf0:
                    # eighteenth milestone: the clause returns: what the
                    # variables its first registers held are bound to now
                    # (copied: the workload goes on to unbind them)
                    s.built = {r: (t, kl0.resolve(t)) for r, t in run[2].items()
                               if isinstance(t, kl0.Var) and t.ref is not None}
                out.append(s)
            if c[1] == 0x20 and isinstance(c[3], int) and c[3] >> 24 == 0x29:
                # eighth milestone: the pool constant get_short_constant loads
                # (kl0.py's own op_get_constant reads it so)
                k = code.pool_term(c[0] + kl0.s16(c[3]))
                pool = [(repr(k), type(k).__name__.lower())]
            else:
                pool = []
            atom, cell = None, (c[1], c[3])
            if c[1] == 0x60 and ATOM_CELLS:
                # eighteenth milestone: an atom cell is the instruction word
                # {20, operation << 24 | the atom's number}; the number is
                # the sample's own (Proj), added where the sample runs
                atom, cell = kl0.Atom(code.sym(c[3])), (0x20, c[2] << 24)
            if cell[0] in (0x20, 0x21) and isinstance(cell[1], int):
                atom_of.append(atom)
                pending.append(((code.id, c[0]) + cell + (dict(self.x),), var_states(self.x),
                                (self.env, list(self.env.y) if self.env is not None else None),
                                pool, None if self.S is None else 'write' if len(self.S) > 2 else 'read'))
        self.trace = tr
    kl0.Machine.__init__ = init
    # seventeenth milestone: the workload is the held code, so class
    # `class`'s new/2 runs as before (kl0.class_new), not the kernel's new
    # (KERNEL_NEW, now kl0.py's default): its make/4 and fill/3 are OURS
    # ESP, compiled by espc, and their cells would join the held census
    # (the counted run, kl0_count, checks the kernel's new; OURS choice)
    knew, kl0.KERNEL_NEW[0] = kl0.KERNEL_NEW[0], False
    try:
        kl0.census()
    finally:
        kl0.Machine.__init__ = orig
        kl0.KERNEL_NEW[0] = knew
    return out


# Fourth milestone: variables.  A variable's register word stays opaque
# (Proj); the S-stage dereference stand-in (kl0_pu.sderef) is told what
# its chain reaches when the instruction runs (Sample.vars): a bound
# variable gives its value's word, an unbound one a cell at VAR_AREA + the
# opaque serial (OURS addresses).  An instruction that binds an unbound
# variable (get_integer) is run in four ARMS: the cell's tag gundf (4) or
# lundf (5), and the cell above or below the boundary register 0012 / 0014
# compare it with (R12 / R13; kl0.Var has no address, no local / global
# and no choice-point boundary, so neither is the model's: OURS, and every
# arm must agree).  Compared besides the registers: memory.  The model's
# binding (the variable bound by the next instruction, Sample.vars) must
# be written at the cell, and nothing else, except on a 'below' arm the
# trail push the held words make: [TRAIL_TOP] := the cell's own word,
# R1f := TRAIL_TOP + 1.  psi/kl0.py trails every binding (Machine.bind),
# the held words only below the boundary: a declared difference with no
# effect on an answer (a binding above the boundary is newer than the
# choice point and is undone with its cells).
VAR_AREA = 0x40000000
LIST_AREA = 0x44000000     # eighteenth milestone: a structure already there (OURS)
TRAIL_TOP = 0x60000000
VECN_TAG, VSIZE_TAG = 0x17, 0x0e     # eighteenth: GVCT's EMO2 (entry 037), and the size word's tag (MEASURED, 0044)
VEC2_TAG = 0x12            # seventeenth milestone: GVCT2's EMO2 (sysidat entry 032)
HEAP_TOP = 0x50000000     # fifth milestone: R02, where get_list builds its cell (OURS)
ENV_BASE = 0x48000000     # sixth milestone: R10, the environment get_variable_p writes in (OURS)
BOUNDARY = {'above': 0, 'below': M32}     # the cell is above / below the boundary
# Sixth milestone: each unbound tag's boundary register, read from the held
# compares (0012 lundf: MAR1 - YR, YR := R12 at 0026; 0014 gundf: MAR1 - XR,
# XR := R13; get_list's 0034 gundf: MAR1 - YR, YR := R13 at 002c; 002c's
# lundf COND: MAR1 - MDR2, MDR2 := R12 by the S stage, kl0_pu.GLIST_MDR2).
# The other register is set to the other side (until the fifth milestone
# R12 = R13, which could not tell them apart).  Injection 'boundary_same'.
ARM_BOUNDARY = {kl0_pu.GUNDF: 0x13, kl0_pu.LUNDF: 0x12}
SPLIT_BOUNDARY = True
SEQ_BOUND = True        # injection 'seq_bound_off': the lockstep without the bound variables' words
SEQ_ARM = (kl0_pu.LUNDF, 'above')   # lockstep's seeds (injection 'seq_seed_off': None)
ARMS = [(t, b) for t in (kl0_pu.GUNDF, kl0_pu.LUNDF) for b in ('above', 'below')]
# an unbound variable the instruction does not bind (an arithmetic
# operand): the two tags only, no boundary
TAG_ARMS = [(kl0_pu.GUNDF, None), (kl0_pu.LUNDF, None)]
DEREF_FORMS = ('xy_imm', 'x_c8', 'x_c16_tag', 'x_tag0', 'x_pool', 'vec_w', 'op_atom', 'vec_n', 'uval', 'list_rr')     # the forms that use kl0_pu.sderef
# seventh milestone: blt f4 / f5 ('xy_br') run on two integers only; their
# other shapes are counted, not run (the non-integer arm, LESST's words, is
# read: kl0_pu 'xy_br').  Injection 'br_all_shapes' runs them (STOP)
BR_INT_ONLY = True


def run_sample(cell_tag, v, pre, post, went_on=True, flags=None, vars=None, env=None, pool=None,
               post_vars=None, atom=None):
    """-> ('equal' | 'DIFFER' | 'STOP' | 'FINDING', detail, words); VARS
    (Sample.vars): with an unbound variable that the model binds, the
    instruction runs in every arm of ARMS and is equal only if each is;
    with one it does not bind, in each arm of TAG_ARMS."""
    vars = vars or {}
    idx = sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24)
    form = kl0_pu.FORMS0.get(idx, (None,))[0]
    if went_on is False and cell_tag == 0x21 and 0x40 <= v >> 24 <= 0x49 and MODEL_TRAP:
        # fifth milestone (owner decision 2026-12-10): did the model trap?
        # (kl0.Trapped 'illegal_input', W16 2: a non-number operand)
        m = model_op(cell_tag, v, model_pre(pre, vars))
        if m[0] == 'TRAP':
            went_on = m
    ops = ((v >> 16) & 255, (v >> 8) & 255) if form in ('xy_imm', 'xy_br') else \
        (v >> 24 & 31,) if form == 'op_atom' else ((v >> 16) & 255,)
    unbound = [r for r, (s0, s1) in vars.items() if s0[0] is None and r in ops]
    binds = [r for r in unbound if vars[r][1][0] == 'bound']
    if not unbound or not kl0_pu.S_DEREF or form not in DEREF_FORMS:
        return run_one(cell_tag, v, pre, post, went_on, flags, vars, env=env, pool=pool,
                       post_vars=post_vars, atom=atom)
    # (eighteenth: unify_value_t on an unbound local cell binds that cell to
    # the new heap cell, the held words' globalising: the boundary matters)
    arms = ARMS if (binds or form == 'uval') and kl0_pu.S_BIND else TAG_ARMS
    res = [(arm, run_one(cell_tag, v, pre, post, went_on, flags, vars, arm, pool=pool, atom=atom, post_vars=post_vars)) for arm in arms]
    for lab in ('STOP', 'DIFFER', 'FINDING'):
        bad = [(a, r) for a, r in res if r[0] == lab]
        if bad:
            (t, b), r = bad[0]
            return lab, 'arm %s: %s' % (arm_name((t, b)), r[1]), r[2]
    return 'equal', 'arms ' + ' | '.join('%s %s' % (arm_name(a), r[1][len('words '):])
                                         for a, r in res), res[0][1][2]


def arm_name(arm):
    return '%d/%s' % arm if arm[1] else '%d' % arm[0]


def model_pre(pre, vars):
    """The registers as they were at the instruction: each variable the
    sample's state says was unbound is a fresh kl0.Var, a bound one its
    value (the workload's Var objects have moved on since)."""
    out = dict(pre)
    for r, (s0, _s1) in (vars or {}).items():
        out[r] = kl0.Var() if s0[0] is None else s0[1]
    return out


def run_one(cell_tag, v, pre, post, went_on=True, flags=None, vars=None, arm=None, env=None,
            pool=None, post_vars=None, atom=None):
    """-> ('equal' | 'DIFFER' | 'STOP' | 'FINDING', detail, words)

    A run that reaches kl0_pu.LEAVE stops there: 'fail' is equal when the
    model did not go on to the next cell (it failed), DIFFER when it did;
    'exception' is a FINDING when the model's result is beyond 32 bits
    (the held words trap where psi/kl0.py computes an unbounded integer),
    else DIFFER.  A run that ends normally while the model failed is
    DIFFER.  WENT_ON ('trap', kind): the model took kl0.Trapped (decision
    6); equal when the held words reach the exception entry with W16 =
    kl0.Trapped.CODES[kind] (6 overflow, 9 zero divisor), DIFFER
    otherwise.  FLAGS: hardware flags given to the PU (the flag arms of
    synth's either_flag)."""
    proj = Proj()
    pu = kl0_pu.KL0PU()
    pu.flags.update(flags or {})
    for r in range(32):
        pu.an[r] = PU.STALE
    for r, t in pre.items():
        w = proj(t)
        if w is None:
            return 'STOP', 'A%02x not projectable (%s)' % (r, shape_of(t)), 0
        pu.an[r] = w
    v = atom_word(v, atom, proj)
    want_mem, twice = {}, 0
    for r, (s0, s1) in (vars or {}).items():
        w = pu.an[r]
        if w[0] != OPAQUE:
            continue
        if s0[0] is None:
            pu.vars[w] = ('unbound', VAR_AREA + w[1])
            if s1[0] == 'bound':
                want_mem[VAR_AREA + w[1]] = proj(s1[1])
                if cell_tag == 0x20 and v >> 24 == 0x2a and isinstance(s1[1], kl0.Cons):
                    # fifth milestone: get_list in write mode binds the
                    # variable to a new list cell at the heap top (R02, OURS)
                    want_mem[VAR_AREA + w[1]] = (kl0_pu.LIST_TAG, HEAP_TOP)
                if cell_tag == 0x20 and v >> 24 == 0x32 and isinstance(s1[1], kl0.Vec) \
                        and len(s1[1].args) == 2:
                    # seventeenth milestone: get_vector_2 in write mode binds
                    # the variable to {vector 12, the heap top} (VEC2_TAG:
                    # GVCT2's EMO2, the tag the S stage tests; the cell at
                    # R02 = HEAP_TOP, OURS, as get_list)
                    want_mem[VAR_AREA + w[1]] = (VEC2_TAG, HEAP_TOP)
                if cell_tag == 0x20 and v >> 24 == 0x29:
                    # eighth milestone: get_short_constant binds A to the pool
                    # constant: the model's binding must be the constant
                    # kl0.py's own op_get_constant loads (Sample.pool), and
                    # the held words write {ref, the pool cell} (kl0_pu
                    # 'x_pool'; CODE_PC + s16, OURS) at A's cell
                    if pool is None or pool[2] != pool[0]:
                        return 'DIFFER', "the model's binding is not the pool constant", 0
                    want_mem[VAR_AREA + w[1]] = (kl0_pu.KL0_REF, (kl0_pu.CODE_PC + kl0.s16(v)) & M32)
                    if kl0_pu.GSC_TDAR:
                        # decision F6-5 (ninth milestone): the pool word itself
                        pu.pool_word = kl0_pu.GSC_POOL_WORD.get(pool[1])
                        want_mem[VAR_AREA + w[1]] = pu.pool_word
        else:
            # sixth milestone: a bound variable keeps its cell too (the
            # register word {ref, cell} of x_reg / x_env)
            pu.vars[w] = ('bound', proj(s0[1]), VAR_AREA + w[1])
    if kl0_pu.FORMS0.get(sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24),
                         (None,))[0] == 'x_env':
        # sixth milestone: get_variable_p Y, A.  Y traced: the model's Y
        # after the instruction (Sample.env) must be A's term, and the
        # held words must write A's register word at Y's cell (kl0_pu
        # ENV_REG + Y_OFFSET + y; R10 := ENV_BASE, OURS) and nothing else
        a, b = (v >> 16) & 255, (v >> 8) & 255
        one, _y0, y1 = env or (False, None, None)
        if not one or y1 is None or b >= len(y1):
            return 'STOP', 'Y%d not traced (no one frame across the instruction)' % b, 0
        if y1[b] is not pre.get(a):
            return 'DIFFER', "the model's Y%d after the instruction is not A%02x" % (b, a), 0
        w = proj(y1[b])
        u = pu.vars.get(w)
        if u is not None:
            w = (kl0_pu.REGVAR_TAG, u[1] if u[0] == 'unbound' else u[2])
        if ALLOC_FRAME:
            # seventh milestone: the frame is the held allocate's (alloc_frame:
            # R10, R1d and the Y cells its loop laid), so Y's cell is
            # MEASURED, not ENV_BASE + Y_OFFSET + y
            fr = alloc_frame(len(y1))
            if isinstance(fr, str):
                return 'STOP', 'allocate %d: %s' % (len(y1), fr), 0
            pu.r[0x10], pu.r[0x1d] = fr[0], fr[1]
            want_mem[fr[2][b]] = w
        else:
            pu.r[kl0_pu.ENV_REG] = (0, ENV_BASE)
            want_mem[(ENV_BASE + kl0_pu.Y_OFFSET + b) & M32] = w
    if kl0_pu.FORMS0.get(sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24),
                         (None,))[0] == 'alloc':
        return run_alloc(v, env)
    if kl0_pu.FORMS0.get(sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24),
                         (None,))[0] == 'y_env':
        # thirteenth milestone: put_value_p A, Y.  Y traced: the model's Y
        # before (Sample.env) is the term A holds after; the cell is the held
        # allocate's (alloc_frame), seeded with that term's word
        b = (v >> 8) & 255
        one, y0, _y1 = env or (False, None, None)
        if not one or y0 is None or b >= len(y0):
            return 'STOP', 'Y%d not traced (no one frame across the instruction)' % b, 0
        fr = alloc_frame(len(y0))
        if isinstance(fr, str):
            return 'STOP', 'allocate %d: %s' % (len(y0), fr), 0
        w = proj(y0[b])
        if w is None:
            return 'STOP', 'Y%d not projectable (%s)' % (b, shape_of(y0[b])), 0
        pu.r[0x10], pu.r[0x1d] = fr[0], fr[1]
        pu.mem[fr[2][b]] = w
    uvar = kl0_pu.FORMS0.get(sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24),
                             (None,))[0] == 'uvar'
    if uvar:
        # thirteenth milestone: unify_variable_t A in write mode (kl0_pu
        # 'uvar').  The model's A after is the new structure's element, a
        # fresh unbound variable; the held words must write the new cell
        # {gundf, HEAP_TOP} at R02 = HEAP_TOP (OURS), give A the register
        # word {ref, that cell} and step R02 by one
        a = (v >> 16) & 255
        t = post.get(a) if post else None
        if not isinstance(t, kl0.Var) or (post_vars or {}).get(a) != (None,):
            return 'STOP', "the model's A%02x after is not a fresh variable" % a, 0
        pu.r[0x02] = (0, HEAP_TOP)
        pu.regvar[(kl0_pu.KL0_REF, HEAP_TOP)] = proj(t)
        want_mem[HEAP_TOP] = (kl0_pu.GUNDF, HEAP_TOP)
    heap = None         # eighteenth milestone: how far R02 must have moved
    wform = kl0_pu.FORMS0.get(sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24), (None,))[0]
    if wform in ('uatom', 'uint', 'uval', 'vec_n', 'list_rr'):
        # eighteenth milestone, write mode: R02 = HEAP_TOP (OURS)
        pu.r[0x02] = (0, HEAP_TOP)
        heap = 1
        a = (v >> 16) & 255
        if wform == 'uatom':
            want_mem[HEAP_TOP] = proj(atom)         # the element is the atom's own word
        elif wform == 'uint':
            want_mem[HEAP_TOP] = proj(kl0.u16('unify_integer', v))
        elif wform == 'uval':
            # the element is A's word dereferenced; an unbound A: a reference
            # to its cell
            u = pu.vars.get(pu.an.get(a))
            want_mem[HEAP_TOP] = pu.an.get(a) if u is None else u[1] if u[0] == 'bound' \
                else (kl0_pu.KL0_REF, u[1])
            if u is not None and u[0] == 'unbound' and (arm or (0,))[0] == kl0_pu.LUNDF:
                # an unbound LOCAL cell is globalised: the element is a new
                # heap variable and the local cell a reference to it (kl0.py
                # has no local stack: the same variable); R02's cell is
                # written twice (01b9, then 01bd)
                want_mem = {HEAP_TOP: (kl0_pu.GUNDF, HEAP_TOP), u[1]: (kl0_pu.KL0_REF, HEAP_TOP)}
                twice = 1
        elif wform == 'list_rr' and isinstance(kl0.deref(model_pre(pre, vars)[a]), kl0.Cons):
            # read mode (a list there): A[B], A[C] take references to its two
            # cells (at LIST_AREA, OURS), nothing is written, R02 stays
            heap = 0
            t = kl0.deref(model_pre(pre, vars)[a])
            opq = proj(t)
            pu.structs[opq] = (kl0_pu.LIST_TAG, LIST_AREA)
            for i, r in enumerate(((v >> 8) & 255, v & 255)):
                if post is None or kl0.deref(post.get(r)) is not kl0.deref(t.args[i]):
                    return 'DIFFER', "the model's A%02x after is not the list's element %d" % (r, i), 0
                pu.regvar[(kl0_pu.KL0_REF, LIST_AREA + i)] = proj(post[r])
        else:
            u = pu.vars.get(pu.an.get(a))
            if u is None or u[0] != 'unbound' or VAR_AREA + pu.an[a][1] not in want_mem:
                return 'STOP', 'A%02x is not an unbound variable this instruction binds (write mode only)' % a, 0
            if wform == 'vec_n':
                # {17, R02} at A's cell; the vector's size word {0e, n} at R02
                want_mem[u[1]] = (VECN_TAG, HEAP_TOP)
                want_mem[HEAP_TOP] = (VSIZE_TAG, v & 0xffff)
            else:
                heap = 2
                want_mem[u[1]] = (kl0_pu.LIST_TAG, HEAP_TOP)
                for i, r in enumerate(((v >> 8) & 255, v & 255)):
                    t = post.get(r) if post else None
                    if not isinstance(t, kl0.Var) or (post_vars or {}).get(r) != (None,):
                        return 'STOP', "the model's A%02x after is not a fresh variable" % r, 0
                    want_mem[HEAP_TOP + i] = (kl0_pu.GUNDF, HEAP_TOP + i)
                    pu.regvar[(kl0_pu.KL0_REF, HEAP_TOP + i)] = proj(t)
    if wform == 'op_atom':
        # a stack vector or a list has a KL0 tag the bind rows showed: {12,
        # .} of 2 elements (GVCT2), {17, .} counted (GVCT), {02, .} a list;
        # the others up to 6 as {10 | n, .} (kl0_count.Lock.encode's reading)
        t = kl0.deref(model_pre(pre, vars).get(v >> 24 & 31))
        tag = kl0_pu.LIST_TAG if isinstance(t, kl0.Cons) else None
        if isinstance(t, kl0.Vec) and not t.heap:
            tag = 0x10 | len(t.args) if len(t.args) <= 6 else VECN_TAG
        if tag is not None:
            pu.structs[proj(t)] = (tag, LIST_AREA)
    if arm is not None:
        pu.undf_tag = arm[0]
    if arm is not None and arm[1]:
        seed_arm(pu, arm)
        if arm[1] == 'below':
            want_mem.update({TRAIL_TOP + i: (arm[0], a) for i, a in enumerate(sorted(want_mem))
                             if a < HEAP_TOP})      # a new heap cell is never trailed
    try:
        idx, start, n = kl0_pu.run(pu, cell_tag, v)
    except S.SStageUnknown as e:
        return 'STOP', 'S stage: %s' % e.args[0], 0
    except PU.Unmodelled as e:
        return 'STOP', 'held word %s' % e, getattr(e, 'words', 0)
    words = ' '.join('%04x' % c['micro_pc'] for c in pu.cycles)
    if isinstance(went_on, tuple):
        want = kl0.Trapped.CODES[went_on[1]]
        if not pu.reached or pu.reached[0] != 'exception':
            return 'DIFFER', 'the model traps %s; the held words %s' % (
                went_on[1], 'fail (%04x)' % pu.reached[1] if pu.reached else 'end normally'), n
        code = pu.w.get(16)
        code = code[1] if isinstance(code, tuple) and len(code) == 2 else code
        if code != want:
            return 'DIFFER', 'both trap; held W16 %r, the model %s (%d)' % (code, went_on[1], want), n
        return 'equal', 'words %s -> exception, W16 %d' % (words, code), n
    if pu.reached:
        kind, at = pu.reached
        if kind == 'fail':
            if went_on:
                return 'DIFFER', 'held words fail (%04x), the model went on' % at, n
            return 'equal', 'words %s -> fail' % words, n
        big = [r for r, t in post.items() if isinstance(t, int) and not isinstance(t, bool)
               and proj(t) is None]
        if big:
            return 'FINDING', 'held words take the exception (%04x); the model computes' \
                ' %d, beyond 32 bits' % (at, post[big[0]]), n
        if not went_on:
            # fourth milestone: did the model refuse?  (kl0.Refusal, e.g. an
            # unbound operand of add: kl0.py has no answer, the held words
            # raise an exception with a code in W16)
            m = model_op(cell_tag, v, model_pre(pre, vars))
            if m[0] == 'REFUSED':
                code = pu.w.get(16)
                code = code[1] if isinstance(code, tuple) and len(code) == 2 else code
                return 'FINDING', 'kl0.py refuses (%s); the held words take the exception' \
                    ' (%04x), W16 %r' % (m[1].split(':')[0], at, code), n
        return 'DIFFER', 'held words take the exception (%04x)' % at, n
    if kl0_pu.FORMS0.get(idx, (None,))[0] == 'xy_br':
        # seventh milestone: a test-and-branch (blt f4 / f5).  The model
        # goes on (WENT_ON) or jumps to cell + 2 + c; the held words end
        # with R04 as seeded (pc + 1, kl0_pu.BR_PC) or R04 + R01 + 1
        got = pu.r.get(kl0_pu.BR_PC_REG)
        want = (kl0_pu.BR_PC or 0) + (0 if went_on else 1 + (v & 255))
        if not isinstance(got, tuple) or PU.is_stale(got) or got[1] != want:
            return 'DIFFER', 'R04 %r, the model %s (%x)' % (
                got, 'goes on' if went_on else 'jumps', want), n
        words += ' -> ' + ('go on' if went_on else 'jump')
        went_on = True
    if not went_on and post is not None:
        return 'DIFFER', 'held words end, the model did not go on (failed)', n
    diffs = []
    for r in sorted(set(post) | {r for r in range(32) if not PU.is_stale(pu.an.get(r))}):
        want = proj(post[r]) if r in post else None
        got = pu.an.get(r)
        if PU.is_stale(got):
            got = None
        if isinstance(got, tuple):
            # fifth milestone: a variable's register word as the S stage
            # presented it ({ref, its cell}, kl0_pu 'x_reg') is that variable
            got = pu.regvar.get(got, got)
        if want != got:
            diffs.append('A%02x model %s PU %s' % (r, fmtw(want), fmtw(got)))
    got_mem = {a: d for _, a, d in pu.writes}
    if got_mem != want_mem or len(pu.writes) != len(got_mem) + twice:
        diffs.append('memory: held words write %s, the model %s' % (
            ' '.join('[%x] %s' % (a, fmtw(d)) for _, a, d in pu.writes[:3]) or 'nothing',
            ' '.join('[%x] %s' % (a, fmtw(d)) for a, d in sorted(want_mem.items())) or 'nothing'))
    if (uvar or heap is not None) and pu.r.get(0x02) != (0, HEAP_TOP + (1 if uvar else heap)):
        diffs.append('heap top R02 %r' % (pu.r.get(0x02),))
    # (eighteenth: unify_value_t on a gundf cell binds nothing, so no push)
    if arm is not None and arm[1] == 'below' and pu.r.get(0x1f) != (0, TRAIL_TOP + (TRAIL_TOP in want_mem)):
        diffs.append('trail top R1f %r' % (pu.r.get(0x1f),))
    if not diffs and want_mem and env is not None and kl0_pu.FORMS0.get(
            sysidat.index('pmi' if cell_tag == 0x20 else 'blt', v >> 24), (None,))[0] == 'x_env':
        words += ' -> Y written'
    elif not diffs and want_mem:
        words += ' -> ' + ('bind + trail' if arm and arm[1] == 'below' and TRAIL_TOP in want_mem else 'bind')
    if diffs:
        return 'DIFFER', '; '.join(diffs[:3]), n
    return 'equal', 'words %s' % words, n


def uvar_flags(idx, smp):
    """Thirteenth milestone: the unify mode the model was in (Sample.smode)
    as the PU's write-mode flag, for the unify_* forms only (OURS: the
    flag is the S stage's input, as kl0_count.sstage reads it)."""
    if kl0_pu.FORMS0.get(idx, (None,))[0] not in ('uvar', 'uatom', 'uint', 'uval'):
        return None
    return {'WMODE': getattr(smp, 'smode', None) == 'write'}


# Seventh milestone: allocate n on the held words (kl0_pu 'alloc').  OURS
# seeds: R1d (the stack top) STACK_TOP, the old R10 ENV_BASE, and R11, R12,
# R14 (the registers the header saves) ALLOC_SEEDS.  The flag 0460 tests
# (CNDF 7 EM1 14, ref/pu's SUSPF; open on KL0) is run both ways and both
# must agree.  Compared: the model's new frame has n Y variables, each a
# fresh unbound one; the held words write a 4-cell header at STACK_TOP
# (contents not compared) and n cells {lundf 5, itself} after it, R10 :=
# {REFo, the first} and R1d := {REFo, the cell after the last}.
STACK_TOP = 0x47000000
ALLOC_SEEDS = {0x11: 0x11000000, 0x12: 0x12000000, 0x14: 0x14000000}
ALLOC_HEADER = 4
ALLOC_FRAME = True      # injection 'gvarp_env_ours': GVARP back on ENV_BASE + Y_OFFSET + y
_FRAMES = {}


def alloc_pu(n, flag):
    pu = kl0_pu.KL0PU()
    for r in range(32):
        pu.an[r] = PU.STALE
    pu.r[0x1d], pu.r[0x10] = (0, STACK_TOP), (0, ENV_BASE)
    for r, x in ALLOC_SEEDS.items():
        pu.r[r] = (0, x)
    pu.flags['SUSPF'] = flag
    kl0_pu.run(pu, 0x20, 0x5f000000 | (n & 255) << 16)
    return pu


def alloc_check(pu, n):
    """-> None, or what differs from the frame described above"""
    got = [(a, d) for _, a, d in pu.writes]
    want_addr = [STACK_TOP + i for i in range(ALLOC_HEADER + n)]
    if [a for a, _ in got] != want_addr:
        return 'writes at %s, not a %d-cell header and %d Y cells at %x' % (
            ' '.join('%x' % a for a, _ in got[:6]), ALLOC_HEADER, n, STACK_TOP)
    ys = got[ALLOC_HEADER:]
    bad = [(a, d) for a, d in ys if d != (kl0_pu.LUNDF, a)]
    if bad:
        return 'Y cell [%x] %r, not {lundf, itself}' % bad[0]
    y0 = STACK_TOP + ALLOC_HEADER
    if pu.r.get(0x10) != (kl0_pu.KL0_REF, y0) or pu.r.get(0x1d) != (kl0_pu.KL0_REF, y0 + n):
        return 'R10 %r, R1d %r' % (pu.r.get(0x10), pu.r.get(0x1d))
    return None


def alloc_frame(n):
    """-> (R10, R1d, [Y cell addresses]) of the held allocate n, or the
    reason it does not give one"""
    if n not in _FRAMES:
        try:
            pu = alloc_pu(n, False)
            why = alloc_check(pu, n)
            _FRAMES[n] = why or (pu.r[0x10], pu.r[0x1d],
                                 [a for _, a, _d in pu.writes[ALLOC_HEADER:]])
        except (S.SStageUnknown, PU.Unmodelled) as e:
            _FRAMES[n] = str(e)
    return _FRAMES[n]


def run_alloc(v, env):
    n = (v >> 16) & 255
    _one, _y0, y1 = env or (False, None, None)
    if y1 is None or len(y1) != n:
        return 'DIFFER', "the model's new frame has %s Y variables, the cell says %d" % (
            None if y1 is None else len(y1), n), 0
    if not all(isinstance(t, kl0.Var) and t.ref is None for t in y1):
        return 'DIFFER', "the model's new Y variables are not all unbound", 0
    det = []
    for flag in (False, True):
        try:
            pu = alloc_pu(n, flag)
        except S.SStageUnknown as e:
            return 'STOP', 'S stage: %s' % e.args[0], 0
        except PU.Unmodelled as e:
            return 'STOP', 'held word %s' % e, getattr(e, 'words', 0)
        why = alloc_check(pu, n)
        if why:
            return 'DIFFER', 'flag %s: %s' % (flag, why), len(pu.cycles)
        det.append(' '.join('%04x' % c['micro_pc'] for c in pu.cycles))
    return 'equal', 'words %s -> frame' % det[0], len(pu.cycles)


def seed_arm(pu, arm):
    """The OURS registers of an arm: the boundaries, the trail top, the heap top."""
    # sixth milestone: the arm's own boundary register (R12 for lundf, R13
    # for gundf: ARM_BOUNDARY) on the arm's side of the cell, the other one
    # on the other side, so a word that compares with the wrong one takes
    # the other arm
    other = {'above': 'below', 'below': 'above'}[arm[1]]
    own = ARM_BOUNDARY.get(arm[0]) if SPLIT_BOUNDARY else None
    for r in (0x12, 0x13):
        pu.r[r] = (0, BOUNDARY[arm[1] if own in (None, r) else other])
    pu.r[0x1f] = (0, TRAIL_TOP)
    pu.r[0x02] = (0, HEAP_TOP)      # fifth milestone: R02 'gr', get_list's heap top (OURS)


def fmtw(w):
    return '-' if w is None else '%02x:%x' % w


def census(samples=None):
    """-> {(idx, shape): row}; row: dict(n, run, equal, DIFFER, STOP, first, detail)"""
    samples = samples if samples is not None else workload()
    rows = collections.OrderedDict()
    for smp in samples:
        cid, off, ct, v, pre, post, went_on = smp
        smp_vars = getattr(smp, 'vars', {})
        idx = sysidat.index('pmi' if ct == 0x20 else 'blt', v >> 24)
        key = (canon(idx), shape(idx, v, pre, smp_vars))
        r = rows.setdefault(key, dict(n=0, run=0, equal=0, DIFFER=0, STOP=0, FINDING=0, first='%s@%x' % (cid, off),
                                      details=collections.Counter(), words=collections.Counter()))
        r['n'] += 1
        if idx not in kl0_pu.FORMS0 or r['run'] >= SHAPE_CAP.get(idx, SAMPLES_PER_SHAPE):
            continue
        if BR_INT_ONLY and kl0_pu.FORMS0[idx][0] == 'xy_br' and key[1] != ('int', 'int'):
            r['notrun'] = r.get('notrun', 0) + 1
            continue        # seventh milestone: the non-integer arm is read, not run
        r['run'] += 1
        res, det, n = run_sample(ct, v, pre, post, went_on, vars=smp_vars, flags=uvar_flags(idx, smp),
                                 post_vars=getattr(smp, 'post_vars', None),
                                 env=getattr(smp, 'env', None), pool=getattr(smp, 'pool', None),
                                 atom=getattr(smp, 'atom', None))
        r[res] += 1
        if res != 'equal':
            r['details'][res + ' ' + det] += 1
        else:
            r['words'][det] += 1
    return rows


def name(idx):
    st = kl0_pu.pu_store.stores()
    return '%s %02x %s' % ('pmi' if idx < 0x100 else 'blt', idx & 255, st.mnemonic(idx))


def summary(rows):
    s = collections.Counter()
    kinds = collections.defaultdict(collections.Counter)
    for (idx, sh), r in rows.items():
        s['executed'] += r['n']
        if idx in kl0_pu.FORMS0:
            s['formed'] += r['n']
            for k in ('run', 'equal', 'DIFFER', 'FINDING', 'STOP'):
                s[k] += r[k]
                kinds[idx][k] += r[k]
            kinds[idx]['shapes'] += 1
            kinds[idx]['shapes_equal'] += r['run'] > 0 and r['equal'] == r['run']
    s['kinds_executed'] = len({i for i, _ in rows})
    return s, kinds


def table(rows):
    s, kinds = summary(rows)
    for (idx, sh), r in rows.items():
        if idx not in kl0_pu.FORMS0:
            continue
        print('%-18s %-22s n %5d run %3d equal %3d differ %2d stop %2d  first %s' % (
            name(idx), ','.join(sh), r['n'], r['run'], r['equal'], r['DIFFER'], r['STOP'], r['first']))
        for d, k in r['details'].most_common(3):
            print('      %3d  %s' % (k, d[:150]))
        for d, k in r['words'].most_common(2):
            print('      %3d  equal, %s' % (k, d))
    nf = collections.Counter()
    for (idx, sh), r in rows.items():
        if idx not in kl0_pu.FORMS0:
            nf[idx] += r['n']
    print('NO FORM (not run), most executed: ' + ', '.join(
        '%s %d' % (name(i), k) for i, k in nf.most_common(8)))
    print('executed %d instructions of %d kinds; %d of kinds with a form; run %d: equal %d, '
          'differ %d, stop %d' % (s['executed'], s['kinds_executed'], s['formed'], s['run'],
                                  s['equal'], s['DIFFER'], s['STOP']))


# ---- the longest held stretch in lockstep (--seq)
def kind(s):
    return sysidat.index('pmi' if s[2] == 0x20 else 'blt', s[3] >> 24)


def stretches(samples):
    """Maximal runs of consecutive executed instructions (one class, offsets
    k, k+1, ..., each one's post-state the next one's pre-state) whose kinds
    all have a form.  -> [(stretch, the instruction after it or None)]"""
    out, cur = [], []
    for i, s in enumerate(samples):
        ok = kind(s) in kl0_pu.FORMS0
        if ok and cur and cur[-1][0] == s[0] and cur[-1][1] + 1 == s[1] and cur[-1][5] == s[4]:
            cur.append(s)
            continue
        if len(cur) > 1:
            out.append((cur, s))
        cur = [s] if ok else []
    if len(cur) > 1:
        out.append((cur, None))
    return out


BUILT = [0]             # words of built terms the last lockstep compared at its clause's end
BUILT_CHECK = True


def lockstep(stretch):
    """Run a stretch in one PU, state carried across instructions (the PU's
    registers are never re-seeded after the first); compare every
    register at every boundary.  -> (matched, stop detail or None)"""
    proj = Proj()
    pu = kl0_pu.KL0PU()
    for r in range(32):
        pu.an[r] = PU.STALE
    for r, t in stretch[0][4].items():
        w = proj(t)
        if w is not None:
            pu.an[r] = w
    matched = 0
    if SEQ_ARM:
        # sixth milestone: the OURS registers run_one gives an arm (the
        # boundaries, trail and heap tops), seeded once, for the PU's
        # default arm (lundf, the cell above the boundary)
        seed_arm(pu, SEQ_ARM)
    for smp in stretch:
        cid, off, ct, v, pre, post, went_on = smp
        # fifth milestone: the variables unbound at the instruction
        # (Sample.vars), as run_one gives them (the PU's default arm, lundf)
        for r, (s0, _s1) in getattr(smp, 'vars', {}).items():
            w = pu.an.get(r)
            if s0[0] is None and isinstance(w, tuple) and w[0] == OPAQUE:
                pu.vars[w] = ('unbound', VAR_AREA + w[1])
            elif s0[0] is not None and isinstance(w, tuple) and w[0] == OPAQUE and SEQ_BOUND:
                # eighteenth milestone: a bound variable too, as run_one; one
                # bound in this stretch has the word the held words wrote
                cell = VAR_AREA + w[1]
                pu.vars[w] = ('bound', pu.mem[cell] if cell in pu.mem else proj(s0[1]), cell)
        fl = uvar_flags(kind(smp), smp)
        gr = pu.r.get(0x02)
        if fl:
            # thirteenth milestone: unify_variable_t's mode, as run_one
            pu.flags.update(fl)
        try:
            kl0_pu.run(pu, ct, atom_word(v, getattr(smp, 'atom', None), proj))
        except (S.SStageUnknown, PU.Unmodelled) as e:
            return matched, 'STOP @%x: %s' % (off, e)
        new = {'uvar': ((v >> 16) & 255,), 'list_rr': ((v >> 8) & 255, v & 255)}.get(
            kl0_pu.FORMS0[kind(smp)][0], ())
        for i, r in enumerate(new if isinstance(gr, tuple) else ()):
            if r in post:
                # the register word {ref, the new cell} is the model's new element
                pu.regvar[(kl0_pu.KL0_REF, gr[1] + i)] = proj(post[r])
        if pu.reached:
            return matched, 'STOP @%x: the held words leave by %s %04x' % ((off,) + pu.reached)
        for r in range(32):
            want = proj(post[r]) if r in post else None
            got = pu.an.get(r)
            got = None if PU.is_stale(got) else pu.regvar.get(got, got)
            if want != got:
                return matched, 'DIFFER @%x: A%02x model %s PU %s' % (off, r, fmtw(want), fmtw(got))
        matched += 1
    n = [0]
    for r, (var, t) in sorted((getattr(stretch[-1], 'built', None) or {}).items()):
        w = proj(var)
        cell = VAR_AREA + w[1]
        if BUILT_CHECK and w in pu.vars and (cell in pu.mem or pu.vars[w][0] == 'unbound'):
            bad = built_differ(pu, pu.mem.get(cell, (kl0_pu.LUNDF, cell)), t, proj, n)
            if bad:
                return matched, 'DIFFER at the clause\'s end, A%02x\'s term: %s' % (r, bad)
    BUILT[0] = n[0]
    return matched, None


def built_differ(pu, w, t, proj, n):
    """The word W the held words left in memory against the model's term T
    (eighteenth milestone).  -> None or what differs; N[0] counts the words
    compared.  An opaque word (a term from before the clause) is not opened."""
    while w[0] == kl0_pu.KL0_REF and w[1] in pu.mem and pu.mem[w[1]] != w:
        w = pu.mem[w[1]]
    n[0] += 1
    t = kl0.deref(t)
    if w[0] == OPAQUE:
        return None
    if isinstance(t, kl0.Var):
        return None if w[0] in (kl0_pu.GUNDF, kl0_pu.LUNDF) else 'a variable is %s' % fmtw(w)
    if isinstance(t, kl0.Cons):
        tag, at, size = kl0_pu.LIST_TAG, w[1], None
    elif isinstance(t, kl0.Vec) and len(t.args) == 2:
        tag, at, size = VEC2_TAG, w[1], None
    elif isinstance(t, kl0.Vec) and len(t.args) > 6:
        tag, at, size = VECN_TAG, w[1] + 1, (VSIZE_TAG, len(t.args))
    else:
        return None if w == proj(t) else 'the model has %s, memory %s' % (fmtw(proj(t)), fmtw(w))
    if w[0] != tag or size and pu.mem.get(w[1]) != size:
        return 'the model has a %s, memory %s' % (shape_of(t), fmtw(w))
    for i, e in enumerate(t.args):
        if at + i not in pu.mem:
            return 'element %d of a %s never written' % (i, shape_of(t))
        bad = built_differ(pu, pu.mem[at + i], e, proj, n)
        if bad:
            return bad
    return None


def seq_report(samples, top=3):
    """The longest distinct stretches: (class, first offset, length,
    matched, stop or the next instruction's kind)."""
    seen, out = set(), []
    for st, nxt in sorted(stretches(samples), key=lambda p: -len(p[0])):
        key = (st[0][0], st[0][1], len(st))
        if key in seen:
            continue
        seen.add(key)
        m, stop = lockstep(st)
        if stop is None and st[-1][6] is True and not (nxt and nxt[1] == st[-1][1] + 1):
            # seventeenth milestone: the model's next cell was the next one
            # (went_on: the trace sees every cell), but it is not a sample:
            # a cell that is not pmi / blt (kl0.py: an atom cell, tag 60, or
            # a hash table, tag a0; @5d is atom 60 4c, unify draw_line)
            stop = 'STOP @%x: a cell that is not pmi / blt (not sampled)' % (st[-1][1] + 1)
        if stop is None and BUILT[0]:
            stop = 'the clause returns (@%x, %s), its term in memory the model\'s, %d words' % (
                nxt[1], name(kind(nxt)), BUILT[0])
        elif stop is None:
            stop = 'STOP @%x: %s, no set-up form' % (nxt[1], name(kind(nxt))) if nxt else 'end'
        out.append((st[0][0], st[0][1], len(st), m, stop))
        if len(out) >= top:
            break
    return out


# ---- the SYNTHETIC sweep (--synth; second milestone)
# The held instruction cells of the arithmetic kinds and get_integer, each
# run again with SYNTHETIC integer operands in place of the held ones: the
# first held cell of the kind (its register bytes and constant as the held
# code has them) is kept, A[x] (and A[y]) take every value of SYNTH_VALUES
# (pairs from SYNTH_PAIRS), and the held words' result is compared with
# psi/kl0.py's own op_ method run on the same registers (a bare Machine:
# x, nxt and fail only; kl0.py is not patched).  Labels as the census,
# and REFUSED: kl0.py refuses the operands (the held words' answer is
# printed, an input for the PSI side, not a FINDING; none since decision 6).
SYNTH_VALUES = (0, 1, -1, 2, -2, 3, -3, 7, -7, 10, -10, 100, -100, 0x7fff, -0x8000, 46340, 46341,
                65536, -65536, 123456789, -123456789, 0x3fffffff, 0x40000000, 0x7fffffff,
                -0x7fffffff, -0x80000000)
SYNTH_PAIRS = (0, 1, -1, 7, -7, 0x7fffffff, -0x80000000, 0x40000000, -0x40000001, 123456789)
SYNTH_KINDS = (0x140, 0x141, 0x145, 0x146, 0x148, 0x149, 0x027, 0x1f4, 0x1f5)


def model_op(ct, v, pre):
    """psi/kl0.py's op for the cell on registers pre -> (went_on, post) or
    ('REFUSED', the refusal's text) or ('TRAP', kind): kl0.Trapped, the
    firmware's exception (decision 6)."""
    rows = {(r['class'], r['opcode']): r for r in kl0.load_table() if r['witness'].strip()}
    r = rows[('pmi' if ct == 0x20 else 'blt', '%02x' % (v >> 24))]
    m = kl0.Machine.__new__(kl0.Machine)
    m.x = dict(pre)
    went = []
    m.nxt = lambda code, off, k=1: went.append(k == 1)
    m.fail = lambda: went.append(False)
    m.pc = None
    a, b, c = (v >> 16) & 255, (v >> 8) & 255, v & 255
    try:
        getattr(m, 'op_' + r['mnemonic'])(None, 0, a, b, c, v)
        if not went and m.pc == (None, 2 + c):
            went.append(False)      # seventh milestone: a test-and-branch jumped
    except kl0.Trapped as e:
        return 'TRAP', e.kind
    except kl0.Refusal as e:
        return 'REFUSED', str(e)
    except (KeyError, AttributeError, TypeError) as e:     # a bare Machine lacks it
        return 'REFUSED', 'the model raised %r' % e
    return went[0], m.x


def refused_answers(srows):
    """{'cell dividend': the held words' quotient} of the REFUSED rows."""
    out = {}
    for k, ops, lab, det in srows:
        if lab == 'REFUSED':
            out['%s %d' % (k.split()[-1], ops[0])] = int(det.rsplit(' = ', 1)[1]) \
                if ' = ' in det else det
    return out


# Cells swept beside each kind's first held cell: every other held
# constant of multiply_constant / divide_constant (HELD cells), the held
# get_integer cell `27 00 ffff` that the census does not reach
# (fep_message_assembler take_argument/5 @17d, psi/kl0.py op_get_integer's
# witness of the sign extension; KNOWN-PLAINTEXT there), and SYNTHETIC
# cells for constants no held cell has (multiplier 7, divisors 3 and 10)
# and for multiply / divide (blt 42 / 43: no executed held cell; held
# uses are on floats, kl0_opcodes.tsv), run from add's registers.
SYNTH_HELD_CONST = (0x148, 0x149)
SYNTH_EXTRA = ((0x027, 0x2700ffff, 'held, not reached', 0x027),
               (0x148, 0x48000700, 'SYNTHETIC cell', 0x148),
               (0x149, 0x49000300, 'SYNTHETIC cell', 0x149),
               (0x149, 0x49000a00, 'SYNTHETIC cell', 0x149),
               (0x149, 0x49000000, 'SYNTHETIC cell', 0x149),
               (0x142, 0x42010201, 'SYNTHETIC cell', 0x140),
               (0x143, 0x43010201, 'SYNTHETIC cell', 0x140),
               # seventh milestone: an else byte and a middle byte not zero
               # (the held f4 / f5 cells' sweep has c = 0 or 1)
               (0x1f4, 0xf4000205, 'SYNTHETIC cell', 0x1f4),
               (0x1f5, 0xf5000209, 'SYNTHETIC cell', 0x1f5))


def synth_cells(samples):
    """[(kind index, the first held sample of the kind, cell value)]"""
    first, cells, seen = {}, [], set()
    for smp in samples:
        idx = kind(smp)
        if idx not in SYNTH_KINDS:
            continue
        if idx not in first:
            first[idx] = smp
            cells.append((idx, smp, smp[3]))
            seen.add((idx, smp[3] >> 8 & 255))
        elif idx in SYNTH_HELD_CONST and (idx, smp[3] >> 8 & 255) not in seen:
            seen.add((idx, smp[3] >> 8 & 255))
            # the constant of this held cell, the registers of the first
            cells.append((idx, first[idx], first[idx][3] & ~0xff00 | smp[3] & 0xff00))
    for idx, v, _why, base in SYNTH_EXTRA:
        if base in first:
            cells.append((idx, first[base], v))
    return sorted(cells, key=lambda c: (c[0], c[2]))


# A SYNTHETIC case that STOPs on a hardware flag the routine reads but never
# writes on its path is run once with each value of the flag: the flag is
# the state the instruction found (OURS: the sweep has no caller).  Both
# arms equal -> equal ('either'); otherwise the STOP stands with both
# arms' outcomes.  The case it is for: divide 0 / a negative, where the
# divide subroutine returns at 14a9 (zero dividend) before 1491's
# reset_sw01 or 14a4's set_sw01, and 1482 branches on sw01 (third
# milestone).  Injection 'either_flag_off' turns it off.
EITHER_FLAG = True


def either_flag(ct, v, pre, post, went_on, det):
    flag = det.split(' flag ')[1].split(',')[0]
    arms = [run_sample(ct, v, pre, post, went_on, flags={flag: f})[:2] for f in (False, True)]
    if all(a[0] == 'equal' for a in arms):
        return 'equal', 'either %s: %s' % (flag, ' | '.join(a[1] for a in arms))
    return 'STOP', '%s; %s false: %s %s, true: %s %s' % (det, flag, arms[0][0], arms[0][1],
                                                        arms[1][0], arms[1][1])


def synth(samples):
    """-> {'kind cell': Counter of labels}, [(kind cell, operands, label, detail)]"""
    out, rows = {}, []
    for idx, smp, v in synth_cells(samples):
        if idx not in kl0_pu.FORMS0:
            continue            # under an injection: the kind is not run (its pin moves)
        cid, off, ct, _v, pre, post, went_on = smp
        a, b = (v >> 16) & 255, (v >> 8) & 255
        form = kl0_pu.FORMS0[idx][0]
        cases = [(x,) for x in SYNTH_VALUES] if form not in ('xy_imm', 'xy_br') else \
            [(x, y) for x in SYNTH_PAIRS for y in SYNTH_PAIRS]
        key = '%s %08x' % (name(idx), v)
        cnt = out.setdefault(key, collections.Counter())
        for ops in cases:
            pre2 = {r: t for r, t in pre.items() if isinstance(t, int) and not isinstance(t, bool)}
            pre2[a] = ops[0]
            if len(ops) > 1:
                pre2[b] = ops[1]
            m = model_op(ct, v, pre2)
            if m[0] == 'REFUSED':
                proj = Proj()
                lab = 'REFUSED'
                pu = kl0_pu.KL0PU()
                for r in range(32):
                    pu.an[r] = PU.STALE
                for r, t in pre2.items():
                    pu.an[r] = proj(t)
                try:
                    kl0_pu.run(pu, ct, v)
                    c = v & 255
                    w = pu.an.get(c)
                    held = 'the held words %s' % (
                        'leave by %s %04x' % pu.reached if pu.reached else
                        'write no integer to A%02x (%r)' % (c, w)
                        if not (isinstance(w, tuple) and isinstance(w[1], int)) else
                        'give A%02x = %d' % (c, w[1] - (1 << 32) if w[1] >> 31 else w[1]))
                except (S.SStageUnknown, PU.Unmodelled) as e:
                    held = 'STOP %s' % e
                rows.append((key, ops, lab, held))
                cnt[lab] += 1
                continue
            if m[0] == 'TRAP':
                res, det, _ = run_sample(ct, v, pre2, {}, ('trap', m[1]))
            else:
                res, det, _ = run_sample(ct, v, pre2, m[1], m[0])
                if res == 'STOP' and EITHER_FLAG and det.endswith('value not given') \
                        and ' flag ' in det:
                    res, det = either_flag(ct, v, pre2, m[1], m[0], det)
            cnt[res] += 1
            # sub-counts of the equal cases (not labels: not summed)
            if res == 'equal' and ', W16 ' in det:
                cnt['of which trap W16 %s' % det.rsplit(' ', 1)[1]] += 1
            elif res == 'equal' and det.startswith('either '):
                cnt['of which either flag'] += 1
            if res != 'equal':
                rows.append((key, ops, res, det))
    return out, rows


# ---- int -> single float (third milestone): NtoSFL (blt 6c) on the held
# words, cell `6c 07 01 00` (c_bar_v.esp:250's: A7 the integer, A1 the
# float), against psi/kl0.py's op_integer_to_floating_point (Flt.of_int:
# IEEE single, a tie half away from zero since decision 7, 2026-12-08;
# Flt.of's half to even before, which gave the 3 FINDING cases).  The
# cases are SYNTHETIC; the ties
# (an integer exactly half-way between two singles) are 2**24 + 1, its
# negative, 2**25 + 2, 2**24 + 3 (half-way, odd: both rules round up) and
# 2**31 - 64.  Labels: equal, FINDING (both are singles and differ: the
# tie rule), DIFFER, STOP.
FLOAT_CASES = (0, 1, -1, 3, 7, -100, 0xffffff, 0x1000000, 0x1000001, -0x1000001, 0x1000002,
               0x1000003, 0x2000002, 0x2000006, 0x2000003, 123456789, -123456789, 0x7fffffc0,
               0x7fffffbf, 0x7fffffff, -0x7fffffff, -0x80000000)


def ntosfl(n):
    """-> (label, held (tag, bits) or the stop, the model's bits)"""
    import struct
    m = model_op(0x21, 0x6c070100, {7: n})
    want = deref_bits(m[1].get(1)) if m[0] is True else None
    pu = kl0_pu.KL0PU()
    for r in range(32):
        pu.an[r] = PU.STALE
    pu.an[7] = (INT_TAG, n & M32)
    try:
        kl0_pu.run(pu, 0x21, 0x6c070100, limit=2000)
    except (S.SStageUnknown, PU.Unmodelled) as e:
        return 'STOP', str(e), want
    got = pu.an.get(1)
    if pu.reached or not isinstance(got, tuple):
        return 'DIFFER', 'held words %r, A01 %r' % (pu.reached, got), want
    if got == (FLOAT_TAG, want):
        return 'equal', got, want
    if got[0] == FLOAT_TAG:
        # a FINDING only where the held word is the other neighbour of a tie
        f = abs(n)
        sh = max(f.bit_length() - 24, 0)
        tie = sh > 0 and f & ((1 << sh) - 1) == 1 << (sh - 1)
        if tie:
            return 'FINDING', got, want
    return 'DIFFER', got, want


def deref_bits(t):
    t = kl0.deref(t)
    return t.bits if isinstance(t, kl0.Flt) else None


FLOAT_TAG = 0x0a      # the float pool cell's tag (asm/ptfdump.py), 1e82's stamp


def floats():
    return [(n,) + ntosfl(n) for n in FLOAT_CASES]


# the pin: label counts and the FINDING cases (the held words round a tie
# half away from zero: 1e8f-1e90 add 80 below the kept 24 bits and keep
# the carry; nothing on the path tests the kept bit's parity).  Before
# decision 7 psi/kl0.py rounded half to even: {'equal': 19, 'FINDING': 3},
# FINDING -16777217, 16777217, 33554434.  Since decision 7 (2026-12-08)
# kl0.py's Flt.of_int rounds half away from zero: all 22 equal
FLOAT_PINNED = ({'equal': 22}, [])


EDR_PINNED = 0        # syspsi words that access the EDR (kl0_pu.edr_words)


def float_state(rows):
    return dict(collections.Counter(r[1] for r in rows)), sorted(r[0] for r in rows if r[1] == 'FINDING')


# ---- seventh milestone: the test-and-branch arms against LESST's (--cmp)
# Each pair of syspsi words (f4 / f5's, blt 66 / 67's) is 'equal', 'target'
# (they differ in EM 15..0 only: a branch target or a multiway base) or
# 'other' (any other field).  jmpULET's non-integer arm 1834-1839 against
# LESST's 102c-1031, jmpILET's 1844-1849 against noLESST's 103c-1041, and
# the shared subroutine 184a-1853 against 1046-104f (MEASURED, held words).
CMP_PAIRS = (('jmpULET/LESST', 0x1834, 0x102c, 6), ('jmpILET/noLESST', 0x1844, 0x103c, 6),
             ('subroutine', 0x184a, 0x1046, 10))


def cmp_arms():
    """-> {pair name: {label: count}}, [(a, b, label)] for the 'other' words"""
    st = kl0_pu.pu_store.stores()
    out, other = {}, []
    for nm, a, b, n in CMP_PAIRS:
        c = collections.Counter()
        for i in range(n):
            d = st.psi[a + i] ^ st.psi[b + i]
            lab = 'equal' if not d else 'target' if not d >> 16 else 'other'
            c[lab] += 1
            if lab == 'other':
                other.append((a + i, b + i, '%016x' % d))
        out[nm] = dict(c)
    return out, other


# 1838 / 1848 differ from 1030 / 1040 outside EM too: bits 49 and 39 (SC1F 4
# with SD1F set: XR := R04, the jump's set-up)
CMP_PINNED = ({'jmpULET/LESST': {'equal': 1, 'target': 4, 'other': 1},
               'jmpILET/noLESST': {'equal': 2, 'target': 3, 'other': 1},
               'subroutine': {'equal': 7, 'target': 3}},
              [(0x1838, 0x1030, '000200800000007d'), (0x1848, 0x1040, '000200800000006f')])


# ---- pins
# (run, equal, differ, FINDING, stop, shapes, shapes all equal, held word paths)
MUL_WORDS = '11ad 11ae 1412 1413 1414 141a 141b 141c 141d'
UVAL_PATHS = ('01bf -> bind / 4/above 01bb 01b9 -> bind | 4/below 01bb 01b9 -> bind'
              ' | 5/above 01bb 01b9 01ba 01bd -> bind | 5/below 01bb 01b9 01ba 01bd 01be -> bind + trail')
PINNED = {
    # Utter's less_than with an unbound operand (2026-12-09): 70 -> 71
    # run, 28 -> 29 equal (the census rows that run on, below).  Fourth
    # milestone: shapes from each variable's state at the instruction
    # (Sample.vars): 'var' and 'var-bound' (bound by the workload's end)
    # are one shape, 5 -> 4; the 42 STOPs are unchanged (opaque words)
    # fifth milestone: 42 STOP -> equal.  A variable is its register word
    # {ref 6, its cell} (kl0_pu 'x_reg', read from put_variable's 0811 /
    # 0812 / 0c00 / 0c14): 24; a vector / instance is no variable tag at
    # 0454 (NONVAR_TEST_WORDS): 1 + 17.  All four shapes 0454 0455
    'pmi 21 GVART': (71, 71, 0, 0, 0, 4, 4, '0454 0455'),
    # fourth milestone: 196 -> 159 run, the same shape correction: the 88
    # 'var' and 79 'var-bound' samples are 164 unbound when put_value_t ran
    # (one shape 'var', capped at 40) and 3 bound ('var-bound')
    'pmi a3 PVALT': (158, 158, 0, 0, 0, 6, 6, '0c02'),
    'pmi a7 PINT': (42, 42, 0, 0, 0, 2, 2, '0806'),
    # fourth milestone (the S-stage dereference stand-in, kl0_pu.sderef):
    # a variable bound to an integer when the instruction ran dereferences
    # to it: ADD 40 -> 61 equal (21 'var-bound,int'), ADDcnst 40 -> 48 (8)
    'blt 40 ADD': (61, 61, 0, 0, 0, 2, 2, '1120 1121'),
    # fourth milestone: an UNBOUND operand: kl0.py refuses ('unbound
    # argument'); the held words take 1134-1138 (tag tests for flt 0a and
    # bflt 1a fail) and the exception 682c with W16 2: FINDING (10, SUB;
    # 5, SUBcnst via 11a7 11ab 11ac 1143; 1, DIVcnst via 11b1 11b3 11b4).
    # Owner decision listed in README.md "Fourth milestone"
    # Fifth milestone (owner decision 2026-12-10, "recommended option"):
    # kl0.py traps 'illegal_input' (kl0.Trapped, code 2): the 16 FINDING
    # are equal, both taking the exception with W16 2, in either tag arm
    'blt 41 SUB': (11, 11, 0, 0, 0, 2, 2, '1130 1131 / 4 1134 1135 1136 1137 1138 -> exception,'
                   ' W16 2 | 5 1134 1135 1136 1137 1138 -> exception, W16 2'),
    'blt 45 ADDcnst': (48, 48, 0, 0, 0, 2, 2, '11a1 11a2'),
    # F6-47 (2026-12-20): 45 -> 40; the five paragraph icons' draw/6 that
    # trapped here stop at a store before it (an unbound argument)
    'blt 46 SUBcnst': (40, 40, 0, 0, 0, 1, 1, '11a7 11a8'),
    # second milestone.  Utter (2026-12-09): 16 -> 18 run, all equal;
    # MEASURED against 2ab4c87a, the 2 new samples are pimmcsp##state_pe
    # @260 and @265 (one more each), the class whose stop/3 and run/3 run
    # past blt 63 since it is a row (psi/test_kl0.py test_census)
    'blt 48 MULcnst': (18, 18, 0, 0, 0, 1, 1, MUL_WORDS + ' 141e / ' + MUL_WORDS +
                       ' 141f 1420 1426 1427 1428 1402 1424 1425 142b 142c 142d 142e 142f 1430'),
    'blt 49 DIVcnst': (23, 23, 0, 0, 0, 2, 2, '8 paths, sha1 d2c32208d741'),
    # fourth milestone: the 40 unbound samples bind (UNIFY_WRITE_WORDS),
    # equal in all four arms: 0026 0014 (gundf) / 0012 (lundf) 002d, and
    # 002e's trail push below the boundary.  7/47 -> 47/47.  The three
    # paths: '0026 0018', '0026 0018 0019 -> fail', and the arms line
    'pmi 27 GINT': (47, 47, 0, 0, 0, 2, 2, '3 paths, sha1 b6d04b185079'),
    # fourth milestone, new kind: get_nil ('x_tag0'): 3 nil and 3 bound to
    # nil (0020 0021), 19 unbound bound to nil through 0024 and GINT's rows
    # fifth milestone, new kind: get_list in write mode (all 1835 samples
    # unbound; 40 run).  Every sample STOPs on its lundf arms at 0032
    # (002c's COND from the old MDR2, not decided); the gundf arms are
    # equal (GLIST_ARMS_PINNED).  Sixth milestone: the lundf arms are
    # equal too (002c's COND on the MDR2 the S stage loads, R12: kl0_pu
    # GLIST_MDR2), 0/40 -> 40/40
    'pmi 2a GLIST': (40, 40, 0, 0, 0, 1, 1, '4/above 002c 0034 002a -> bind | 4/below 002c 0034'
                     ' 002a 002b -> bind + trail | 5/above 002c 0032 -> bind | 5/below 002c 0032'
                     ' 0033 -> bind + trail'),
    # sixth milestone, new kind: get_variable_p ('x_env'): 146 run of 2,289
    # executed (8 shapes), all equal: 0450 0451 write A's register word at
    # Y's cell (R10 + y, OURS) and end; Y traced from the model's frame
    'pmi 20 GVARP': (146, 146, 0, 0, 0, 8, 8, '0450 0451 -> Y written'),
    'pmi 26 GNIL': (25, 25, 0, 0, 0, 3, 3, '0020 0021 / ' + ' | '.join(
        '%d/%s 0024 %s 002d%s' % (t, b, '0014' if t == 4 else '0012',
                                  ' -> bind' if b == 'above' else ' 002e -> bind + trail')
        for t in (4, 5) for b in ('above', 'below'))),
    # seventh milestone, new kinds: the test-and-branch less_than /
    # not_less_than ('xy_br').  f4: the 4 held samples on two integers go
    # on (1830 1831); its 4 'var,var' samples (two unbound: kl0.py refuses)
    # are not run (BR_INT_ONLY).  f5's one held sample is 'int,var' (not
    # run).  The jump is run in the SYNTHETIC sweep (100 cases each)
    'blt f4 jmpULET': (4, 4, 0, 0, 0, 2, 1, '1830 1831 -> go on'),
    # seventh milestone, new kind: allocate ('alloc', run_alloc): 215 run of
    # 2,095 executed, 11 shapes (n = 1 .. 11 and more), all equal: a 4-cell
    # header, n cells {lundf, itself}, R10 the first, R1d past the last,
    # with the flag 0460 tests either way.  One path per n (0460 0461 0462
    # 0464 0466, 0467 n - 1 times, 0468)
    'pmi 5f ALLOC': (215, 215, 0, 0, 0, 11, 11, '11 paths, sha1 83c2858b39c7'),
    'blt f5 jmpILET': (0, 0, 0, 0, 0, 1, 0, ''),
    # thirteenth milestone, new kind: unify_variable_t ('uvar'): all 1,911
    # held samples, every one in write mode (kl0.census() calls with
    # unbound arguments), equal: the one word 0144 writes {gundf, R02} at
    # R02, A := {ref, that cell} (the model's new element), R02 + 1
    'pmi 41 UVART': (1907, 1907, 0, 0, 0, 1, 1, '0144 -> bind'),
    # thirteenth milestone, new kind: put_value_p ('y_env'): all 403 held
    # samples equal, the one word 0c01 (A := the Y cell's word)
    'pmi a2 PVALP': (324, 324, 0, 0, 0, 1, 1, '0c01'),
    # seventeenth milestone, new kind: get_vector_2 ('vec_w'): all 39 held
    # samples, an unbound A bound to a new 2-vector (write mode), equal in
    # the four arms: 0055 (entry | 4) takes TDAR into get_integer's bind
    # rows, which write {12, R02} at A's cell (12 = GVCT2's EMO2) and push
    # the trail below the boundary, as get_list's
    # eighteenth milestone, new kinds (README "Eighteenth milestone").  The
    # atom cells: get atom, its 32 operations one kind: 98 run of 1,399 in
    # four shapes (unbound: get_integer's bind rows; an atom: 3 of 40 go on,
    # 37 fail; an integer; a vector, 001a 001b), unify atom and put atom
    'pmi 00 GATOM': (98, 98, 0, 0, 0, 4, 4, '4 paths, sha1 02eb834f4c4c'),
    'pmi 80 PATOM': (40, 40, 0, 0, 0, 1, 1, '0805'),
    'pmi 4c UATOM': (40, 40, 0, 0, 0, 1, 1, '016c -> bind'),
    'pmi 47 UINT': (40, 40, 0, 0, 0, 1, 1, '016d -> bind'),
    # get_vector n: the size word {0e, n} at R02 (0044), then {17, R02} at
    # A's cell by get_integer's rows
    'pmi 37 GVCT': (40, 40, 0, 0, 0, 1, 1, '4/above 0044 0045 0014 002d -> bind'
                    ' | 4/below 0044 0045 0014 002d 002e -> bind + trail'
                    ' | 5/above 0044 0045 0012 002d -> bind'
                    ' | 5/below 0044 0045 0012 002d 002e -> bind + trail'),
    # get_list of two variables: on an unbound A the list at R02, two new
    # cells; on a list (3 samples, read mode) 0070 0071, references to its cells
    'pmi 2b GRTRTL': (33, 33, 0, 0, 0, 3, 3, '0070 0071 / 4/above 0074 0064 0073 0075 0076 -> bind'
                      ' | 4/below 0074 0064 0073 0075 0076 0077 -> bind + trail'
                      ' | 5/above 0074 0062 0073 0075 0076 -> bind'
                      ' | 5/below 0074 0062 0073 0075 0076 0077 -> bind + trail'),
    # unify_value_t / unify_local_value_t: a bound A's word (01bf); an
    # unbound heap cell: a reference to it (01b9, nothing bound); an unbound
    # LOCAL cell: a new heap variable, the local cell bound to it (01ba 01bd)
    'pmi 43 UVALT': (59, 59, 0, 0, 0, 4, 4, UVAL_PATHS),
    'pmi 45 ULVALT': (23, 23, 0, 0, 0, 5, 5, UVAL_PATHS),
    'pmi 32 GVCT2': (39, 39, 0, 0, 0, 1, 1, '4/above 0055 0014 002d -> bind'
                     ' | 4/below 0055 0014 002d 002e -> bind + trail'
                     ' | 5/above 0055 0012 002d -> bind'
                     ' | 5/below 0055 0012 002d 002e -> bind + trail'),
    # eighth milestone, new kind: get_short_constant ('x_pool'): all 44 held
    # samples (an unbound A bound to a pool string, 42, or list, 2), equal
    # in all four arms: A's cell := {ref, the pool cell} (0316 / 031e, CCF
    # 18 at 0317 / 031f), the trail pushed below the boundary (0318 / 0320,
    # on sw00).  The code area below the cells: owner, 2026-12-11
    # Ninth milestone (decision F6-5): 0202 / 0204 / 02e8 form a TDAR, so
    # the constant's tag picks the bind row (025a / 024a a list, 025c /
    # 024c a string; the dereference 02e7-02e8 between) and A gets the
    # pool word itself.  Two shapes now (list, string pool words)
    'pmi 29 GSCNST': (44, 44, 0, 0, 0, 1, 1, '4/above 0165 0204 0205 0250 02e7 02e8 0251 025a -> bind'
                      ' | 4/below 0165 0204 0205 0250 02e7 02e8 0251 025a 025b -> bind + trail'
                      ' | 5/above 0165 0202 0203 0240 02e7 02e8 0241 024a -> bind'
                      ' | 5/below 0165 0202 0203 0240 02e7 02e8 0241 024a 024b -> bind + trail'
                      ' / 4/above 0165 0204 0205 0250 02e7 02e8 0251 025c -> bind'
                      ' | 4/below 0165 0204 0205 0250 02e7 02e8 0251 025c 025d -> bind + trail'
                      ' | 5/above 0165 0202 0203 0240 02e7 02e8 0241 024c -> bind'
                      ' | 5/below 0165 0202 0203 0240 02e7 02e8 0241 024c 024d -> bind + trail'),
}
# the SYNTHETIC sweep (--synth): {'kind cell': {label: count}}, with the
# equal cases' sub-counts (not labels): 'of which trap W16 n' (the model
# took kl0.Trapped and the held words reached 682c with W16 n: 6 overflow,
# 9 zero divisor) and 'of which either flag' (either_flag).  Third
# milestone (decision 6): the second milestone's 98 FINDING and 114
# REFUSED cases are all equal; the 49000000 cell (divide_constant by 0,
# SYNTHETIC) is new.  SYNTH_REFUSED_PINNED (the held quotients where kl0.py
# refused; the second milestone pinned 44 of them) is now empty: kl0.py
# refuses none, and the same quotients are now compared, equal.
SYNTH_PINNED = {'blt 40 ADD 40010302': {'equal': 100, 'of which trap W16 6': 18},
 'blt 41 SUB 41000400': {'equal': 100, 'of which trap W16 6': 18},
 'blt 42 MUL 42010201': {'equal': 100, 'of which trap W16 6': 43},
 'blt 43 DIVIDE 43010201': {'equal': 100, 'of which either flag': 4, 'of which trap W16 6': 1,
                            'of which trap W16 9': 10},
 'blt 45 ADDcnst 45030103': {'equal': 26, 'of which trap W16 6': 1},
 'blt 46 SUBcnst 46020107': {'equal': 26, 'of which trap W16 6': 1},
 'blt 48 MULcnst 48000700': {'equal': 26, 'of which trap W16 6': 5},
 'blt 48 MULcnst 48030404': {'equal': 26, 'of which trap W16 6': 5},
 'blt 48 MULcnst 48031404': {'equal': 26, 'of which trap W16 6': 7},
 'blt 49 DIVcnst 49000000': {'equal': 26, 'of which trap W16 9': 26},
 'blt 49 DIVcnst 49000300': {'equal': 26},
 'blt 49 DIVcnst 49000a00': {'equal': 26},
 'blt 49 DIVcnst 49030203': {'equal': 26},
 'blt 49 DIVcnst 49030403': {'equal': 26},
 'pmi 27 GINT 2700ffff': {'equal': 26},
 'pmi 27 GINT 27010005': {'equal': 26},
 # seventh milestone: a, b over SYNTH_PAIRS (both jump and go-on arms; the
 # pairs 0x7fffffff / -0x80000000 tell a signed lt from an unsigned one)
 'blt f4 jmpULET f4000205': {'equal': 100},
 'blt f4 jmpULET f4010000': {'equal': 100},
 'blt f5 jmpILET f5000101': {'equal': 100},
 'blt f5 jmpILET f5000209': {'equal': 100}}
SYNTH_REFUSED_PINNED = {}
# Utter (2026-12-09): 24,718 / 1,489 -> 24,860 / 1,534, kinds unchanged;
# the census rows that run further (6c into c7, a6 A != Y, blt 63;
# psi/test_kl0.py test_census); only blt 48's samples traced (above)
# Utter's less_than with an unbound operand (2026-12-09): 24,860 / 1,534
# -> 24,883 / 1,538, kinds unchanged: the 4 census rows that run on
# (psi/test_kl0.py test_census: up_down_icon code/4, scsi_common_if
# create/3, /4, list_index_buffer get_partial_contents/4); of the 4 new
# samples with a form, one pmi 21 GVART (equal)
# Seventh milestone: 24,883 -> 24,884 executed: kl0.py's f5 compares as blt
# 67 (an unbound operand is the less), so the census row scroll_bar_icon
# code/4 runs past @27e (refused -> success, psi/test_kl0.py); formed 5687 ->
# 7791: + f4 8, + f5 1, + ALLOC 2,095
# Eighteenth milestone: the atom cells are sampled: 24,884 -> 28,941 executed
# (+4,057: get 1,399, put 699, unify 1,959), 98 -> 101 kinds; with a form 10,188 ->
# 14,530 (+ those, GVCT 40, UVALT 146, ULVALT 23, UINT 43, GRTRTL 33)
# gap G1 (2026-12-27, kl0.METHOD_CUT): pseudo_csp_address_table csp_mm_reg/3
# ends at its first clause's cut and fail: 11 executed fewer, one of them a2
# F6-47 (a7a0's change, on cloud/integrate-3 2026-12-27): 28,929 -> 28,462, formed
# 14,525 -> 14,324: the 89 census rows that stop at the store of an unbound
# variable (psi/test_kl0.py test_census) run fewer instructions (PVALP 402 -> 324,
# UVART 1,911 -> 1,907, PVALT 159 -> 158, SUBcnst 45 -> 40, and their atom
# cells); every sample that runs is equal
PINNED_TOTAL = (28462, 101, 14324)     # executed, kinds executed, executed with a form (fourth milestone: + GNIL 25; fifth: + GLIST 1835; sixth: + GVARP 2289; seventh: + f4 8, f5 1, ALLOC 2095; eighth: + GSCNST 44; thirteenth: + UVART 1911, PVALP 403; seventeenth: + GVCT2 39)
# fifth milestone: get_list @59 now has a form; its A5 is unbound (write
# mode; lockstep now gives the PU the sample's unbound variables, as
# run_one).  In the carried state MDR2 holds the previous instruction's
# value, so 002c's own carry(MAR1 - MDR2) is decisive and not decided
# Sixth milestone: lockstep seeds run_one's OURS arm registers once
# (SEQ_ARM: lundf, above), so get_list @59 runs to its end (32 -> 33 of 33
# matched); the stretch's next instruction, pmi 41 unify_variable_t, has no
# form
# Thirteenth milestone: unify_variable_t @5a and @5b run (write mode, the
# heap top carried from get_list's R02); the next, pmi 32 get_vector_2,
# has no form
# Seventeenth milestone: get_vector_2 @5c runs (write mode: A5 is
# unify_variable_t's new element, {ref, its cell}, followed to {gundf,
# cell}; the vector at the carried heap top); the next cell, @5d, is an
# atom cell (unify draw_line), which the workload does not sample
# Eighteenth milestone: the atom cells are sampled and the clause's other
# kinds have forms: the whole rest of the clause runs, @39 to @a4 (108 of 108),
# and at its return the list the held words built in memory is the model's
# (draw_box/7 of the four icon classes; time_*'s operands are bound variables:
# their words are given as run_one gives them, SEQ_BOUND)
PINNED_SEQ = [('paragraph##' + c, a, 108, 108, "the clause returns (@%x, pmi f0 PROC), its term in memory"
               " the model's, 67 words" % (a + 108))
              for c, a in (('predicate_bottom_icon', 0x39), ('predicate_top_icon', 0x39),
                           ('time_bottom_icon', 0x3f), ('time_top_icon', 0x42))]
# fifth milestone: get_list's arms one at a time ({arm: (run, equal, STOP)});
# sixth: the lundf arms equal
GLIST_ARMS_PINNED = {'4/above': (40, 40, 0), '4/below': (40, 40, 0),
                     '5/above': (40, 40, 0), '5/below': (40, 40, 0)}
# fifth milestone: an unbound operand of every arithmetic kind with a
# form, in each position (SYNTHETIC cells, not the sweep): kl0.py traps
# 'illegal_input' and the held words take 682c with W16 2, both tag arms
UNBOUND_CELLS = (0x40000102, 0x40010002, 0x41000102, 0x41010002, 0x42000102, 0x42010002,
                 0x43000102, 0x43010002, 0x45000300, 0x46000300, 0x48000300, 0x49000300)
UNBOUND_PINNED = {'equal': 12}

def _br_lt_unsigned():
    """injection: CNDF 7 EM1 0a (lt) at 1830 / 1840 read unsigned"""
    orig = PU.COND_RULES[7]

    def rule(pu, upc, x, a):
        if upc in (0x1830, 0x1840):
            a1, b1, _v = pu.alu_seen
            return a1[1] & M32 < b1[1] & M32
        return orig(pu, upc, x, a)
    PU.COND_RULES[7] = rule


INJECTIONS = {
    # F6-47 (2026-12-27): six (leave_off, sderef_off, undf_as_ref, model_trap_off,
    # model_refuses_unbound, illegal_input_code_6) no longer move blt 46 SUBcnst,
    # whose five trapping census samples are gone (PINNED); all six are still caught
    'kl1_store': lambda: setattr(kl0_pu, 'STORE', 'kl1'),
    # seventh milestone: the test-and-branch forms
    'br_form_off': lambda: [kl0_pu.FORMS0.pop(i) for i in (0x1f4, 0x1f5)],
    'alloc_form_off': lambda: kl0_pu.FORMS0.pop(0x05f),
    'gvarp_env_r1d': lambda: setattr(kl0_pu, 'ENV_REG', 0x1d),
    'gvarp_y_offset': lambda: setattr(kl0_pu, 'Y_OFFSET', 1),
    'alloc_header_3': lambda: globals().update(ALLOC_HEADER=3),
    'br_pc_off': lambda: setattr(kl0_pu, 'BR_PC', None),
    'br_ir_c16': lambda: PU.RULES.update(sc2f1_ir=True),
    'br_lt_unsigned': lambda: _br_lt_unsigned(),
    'br_all_shapes': lambda: globals().update(BR_INT_ONLY=False),
    # eighth milestone: get_short_constant (kl0_pu 'x_pool', README "Eighth milestone")
    'gsc_form_off': lambda: kl0_pu.FORMS0.pop(0x029),
    # thirteenth milestone: unify_variable_t (kl0_pu 'uvar', README "Thirteenth milestone")
    'uvar_form_off': lambda: kl0_pu.FORMS0.pop(0x041),
    'pvalp_form_off': lambda: kl0_pu.FORMS0.pop(0x0a2),
    'alloc_mdr1_ours': lambda: setattr(kl0_pu, 'ALLOC_MDR1', (0, 0x00c0de00)),
    'uvar_row_read': lambda: setattr(kl0_pu, 'UVAR_W_ROW', False),
    'uvar_lundf': lambda: setattr(kl0_pu, 'UVAR_NEW_TAG', kl0_pu.LUNDF),
    # seventeenth milestone: get_vector_2 (kl0_pu 'vec_w', README "Seventeenth milestone")
    'gvct2_form_off': lambda: kl0_pu.FORMS0.pop(0x032),
    'gvct2_mdr2_stale': lambda: setattr(kl0_pu, 'VEC_MDR2_HEAP', False),
    'gvct2_row_entry': lambda: setattr(kl0_pu, 'VEC_W_ROW', 0),
    'gvct2_no_ref_deref': lambda: setattr(kl0_pu, 'VEC_REF_DEREF', False),
    'gvct2_tag_list': lambda: globals().update(VEC2_TAG=kl0_pu.LIST_TAG),
    # eighteenth milestone: the atom cells and the rest of draw_box/7's clause
    # (kl0_pu 'op_atom', 'atom', 'uatom', 'vec_n', 'uval', 'uint', 'list_rr')
    'gatom_form_off': lambda: [kl0_pu.FORMS0.pop(i) for i in range(0x20)],
    'patom_form_off': lambda: [kl0_pu.FORMS0.pop(0x80 | i) for i in range(0x20)],
    'uatom_form_off': lambda: kl0_pu.FORMS0.pop(0x04c),
    'gvct_form_off': lambda: kl0_pu.FORMS0.pop(0x037),
    'uval_form_off': lambda: [kl0_pu.FORMS0.pop(i) for i in (0x043, 0x045)],
    'uint_form_off': lambda: kl0_pu.FORMS0.pop(0x047),
    'grtrtl_form_off': lambda: kl0_pu.FORMS0.pop(0x02b),
    'atom_cells_off': lambda: globals().update(ATOM_CELLS=False),
    'atom_tag_int': lambda: setattr(kl0_pu, 'ATOM_IMM_TAG', 0),
    'atom_reg_x': lambda: setattr(kl0_pu, 'ATOM_REG', 'x'),
    'uatom_row_read': lambda: setattr(kl0_pu, 'UATOM_W_ROW', 0),
    'uatom_mar_stale': lambda: setattr(kl0_pu, 'UATOM_HEAP', False),
    'gvct_size_plus1': lambda: setattr(kl0_pu, 'VEC_N_ADD', 1),
    'uval_row_unbound': lambda: setattr(kl0_pu, 'UVAL_BOUND_ROW', 0),
    'uval_mode_read': lambda: setattr(kl0_pu, 'UVAL_W_ROW', 0),
    'uint_tag_atom': lambda: setattr(kl0_pu, 'UINT_TAG', 1),
    'grtrtl_mar2_stale': lambda: setattr(kl0_pu, 'LIST_RR_HEAP', False),
    'e18_uw_off': lambda: kl0_pu.UNIFY_WRITE_WORDS.difference_update(kl0_pu.E18_WORDS),
    'e18_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].difference_update(kl0_pu.E18_WORDS),
    'e18_cnd1_borrow': lambda: PU.CND1_MODE.update({a: 'borrow' for a in kl0_pu.E18_WORDS}),
    'seq_bound_off': lambda: globals().update(SEQ_BOUND=False),
    'built_check_off': lambda: globals().update(BUILT_CHECK=False),
    'gsc_code_above': lambda: setattr(kl0_pu, 'CODE_PC', 0x7f000000),
    'gsc_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].difference_update({0x0203, 0x0205}),
    'gsc_j1_off': lambda: kl0_pu.KL0_WORDS['J1_CNDF_WORDS'].difference_update({0x0316, 0x031e}),
    'gsc_uw_off': lambda: kl0_pu.UNIFY_WRITE_WORDS.difference_update(kl0_pu.GSC_UW_WORDS),
    'gsc_uw_new_mar1': lambda: setattr(kl0_pu, 'GSC_UW_RULE', 'new_mar1'),
    'gsc_uw_new_mdr1': lambda: setattr(kl0_pu, 'GSC_UW_RULE', 'new_mdr1'),
    # ninth milestone: decision F6-5 made the TDAR reading the rule; the
    # eighth milestone's reading ({ref, pool} bound, no TDAR) is the rival
    'gsc_tdar_off': lambda: (setattr(kl0_pu, 'GSC_TDAR', False),
                             [kl0_pu.KL0_WORDS[k].difference_update(ws) for k, ws in kl0_pu.GSC_TDAR_WORDS.items()],
                             kl0_pu.UNIFY_WRITE_WORDS.difference_update(kl0_pu.GSC_TDAR_UW)),
    'start_low15': lambda: setattr(sysidat, 'START_PAGE', False),
    'blt_class0': lambda: setattr(sysidat, 'BLT_CLASS', 0),
    'opd_xy_swap': lambda: PU.RULES['opd_fields'].update({9: 'y', 0xa: 'x'}),
    'c16_unsigned': lambda: setattr(kl0_pu, 'C16_SIGNED', False),
    'int_tag1': lambda: globals().update(INT_TAG=1, ATOM_TAG=0),
    'twin_off_put_value_as_integer': lambda: kl0_pu.FORMS0.update({0x0a3: ('c16', 'put_value', ())}),
    'opd_b_is_x': lambda: PU.RULES['opd_fields'].update({0xb: 'x'}),
    's_cond_false': lambda: setattr(kl0_pu, 'S_COND', False),
    'c8_in_mdr1': lambda: kl0_pu.FORMS0.update({0x145: ('c8_mdr1', None, ()), 0x146: ('c8_mdr1', None, ())}),
    'no_scope_guard': lambda: setattr(kl0_pu, 'kl1_scoped', lambda: {-1}),
    'opaque_guard_off': lambda: setattr(kl0_pu, 'TAG_CNDF', ()),
    # second milestone
    'tgt_52c0': lambda: setattr(kl0_pu, 'KL0_TGT', 0x52c0),
    'tgt_col_tdpf': lambda: setattr(kl0_pu, 'TGT_COLUMN', lambda tdpf: tdpf),
    'tgt_none': lambda: setattr(kl0_pu, 'KL0_TGT', None),
    'cnd5_ne': lambda: PU.COND_RULES.update({5: lambda pu, upc, x, a: pu.alu_seen[2] & M32 != 0}),
    'leave_off': lambda: setattr(kl0_pu, 'LEAVE', {}),
    'seed_stale_off': lambda: setattr(kl0_pu, 'SEED_STALE', False),
    'mul_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].clear(),
    'mul_shift_off': lambda: kl0_pu.KL0_WORDS['GSET_SHIFT_WORDS'].difference_update(
        {0x141d, 0x1424, 0x1425, 0x1427, 0x142c, 0x142e}),
    'mul_jr_off': lambda: kl0_pu.KL0_WORDS['MULTIWAY_JR_WORDS'].clear(),
    'div_prior_off': lambda: kl0_pu.KL0_WORDS['PRIOR_WORDS'].clear(),
    'div_shift_off': lambda: kl0_pu.KL0_WORDS['GSET_SHIFT_WORDS'].difference_update(
        {0x148e, 0x1492, 0x1493, 0x1494, 0x1497, 0x1498, 0x149b, 0x149c, 0x1485, 0x1486,
         0x1441, 0x1442}),
    'div_alf_ovf_off': lambda: kl0_pu.KL0_WORDS['ALF_OVF_WORDS'].clear(),
    'div_const_off': lambda: kl0_pu.KL0_WORDS['MCF_EM1_CONST_WORDS'].clear(),
    'div_j1_off': lambda: kl0_pu.KL0_WORDS['J1_CNDF_WORDS'].clear(),
    'gint_form_off': lambda: kl0_pu.FORMS0.pop(0x027),
    # rival readings (a wrong reading, not a missing one)
    'mul_cnd1_borrow': lambda: PU.CND1_MODE.update({0x1414: 'borrow', 0x1418: 'borrow',
                                                    0x1419: 'borrow'}),
    'div_prior_plus1': lambda: PU.PRIOR_MODE.__setitem__(0, 'plus1'),
    'div_alf_ovf_false': lambda: PU.ALF_OVF_FALSE.__setitem__(0, True),
    'c8_in_mdr1_muldiv': lambda: kl0_pu.FORMS0.update({0x148: ('c8_mdr1', None, ()),
                                                       0x149: ('c8_mdr1', None, ())}),
    # third milestone (decision 6): the model's side (psi/kl0.py patched in
    # this process only) and the trap comparison
    'model_no_trap': lambda: setattr(kl0, 'int32', lambda r, what: r),
    'model_div_floor': lambda: setattr(kl0, 'trunc_div', (lambda t: lambda x, y, what:
                                       kl0.int32(x // y, what) if y else t(x, y, what))(kl0.trunc_div)),
    'trap_codes_swapped': lambda: kl0.Trapped.CODES.update(integer_overflow=9,
                                                           integer_zero_division=6),
    'either_flag_off': lambda: globals().update(EITHER_FLAG=False),
    # NtoSFL's carried readings (kl0_pu.NTOS_WORDS), each removed
    'ntos_prior_off': lambda: kl0_pu.KL0_WORDS['PRIOR_WORDS'].discard(0x1d5e),
    'ntos_shift_off': lambda: kl0_pu.KL0_WORDS['GSET_SHIFT_WORDS'].difference_update({0x1d60, 0x1e7f}),
    'ntos_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].discard(0x1e90),
    # rival: 1e90's carry read as a borrow
    'ntos_cnd1_borrow': lambda: PU.CND1_MODE.update({0x1e90: 'borrow'}),
    # the model rounding a tie half to even again (decision 7 undone):
    # the 3 ties with an even kept bit turn FINDING (the pin moves)
    'model_round_half_even': lambda: setattr(kl0.Flt, 'of_int', staticmethod(_half_even)),
    # the EDR count's probe: special registers 22 / 23 (istr, which syspsi
    # reads) in place of 30 / 31 must find words
    'edr_em1_shift': lambda: setattr(kl0_pu, 'EDR_EM1', (0x22, 0x23)),
    # fourth milestone: variables (kl0_pu.UNIFY_WRITE_WORDS, sderef, x_tag0)
    'uw_off': lambda: setattr(kl0_pu, 'UW_RULE', None),
    # rivals of the CCF 1a reading: the data MDR1 (the cell's own word),
    # the cell keeping its tag, the address the same word loads (R1f)
    'uw_mdr1': lambda: setattr(kl0_pu, 'UW_RULE', 'mdr1'),
    'uw_keep_tag': lambda: setattr(kl0_pu, 'UW_RULE', 'keep_tag'),
    'uw_new_mar1': lambda: setattr(kl0_pu, 'UW_RULE', 'new_mar1'),
    'gint_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].difference_update({0x0012, 0x0014}),
    # rival: 0012 / 0014's carry read as a borrow (the trail on the other
    # arm; caught against the WAM direction the arms expect, not kl0.py)
    'gint_cnd1_borrow': lambda: PU.CND1_MODE.update({0x0012: 'borrow', 0x0014: 'borrow'}),
    'sderef_off': lambda: setattr(kl0_pu, 'S_DEREF', False),
    'gint_bind_off': lambda: setattr(kl0_pu, 'S_BIND', False),
    'gnil_row_entry': lambda: setattr(kl0_pu, 'GNIL_OTHER_ROW', 0),
    'nil_serial': lambda: globals().update(NIL_ZERO=False),
    # rival of the unbound cell's word: tag 6 (ref) in place of gundf /
    # lundf, which column 6 sends to the trap 6c07
    # fifth milestone: the owner decision's model side (kl0.py patched in
    # this process only) and the harness's comparison
    'model_trap_off': lambda: globals().update(MODEL_TRAP=False),
    'model_refuses_unbound': lambda: setattr(kl0.Machine, '_num', kl0.Machine._int),
    'illegal_input_code_6': lambda: kl0.Trapped.CODES.update(illegal_input=6),
    # get_list (kl0_pu FORMS0[0x02a], UNIFY_WRITE_WORDS 002a / 0032, 0034's carry)
    'glist_form_off': lambda: kl0_pu.FORMS0.pop(0x02a),
    'glist_uw_off': lambda: kl0_pu.UNIFY_WRITE_WORDS.difference_update({0x002a, 0x0032}),
    'glist_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].discard(0x0034),
    'glist_cnd1_borrow': lambda: PU.CND1_MODE.update({0x0034: 'borrow'}),
    'glist_list_tag_atom': lambda: setattr(kl0_pu, 'LIST_TAG', 1),
    # sixth milestone: get_list's lundf COND (kl0_pu GLIST_MDR2, 002c in
    # CND1_WORDS, the ALU's old MDR2; kl0_check ARM_BOUNDARY, SEQ_ARM)
    'glist_mdr2_stale': lambda: setattr(kl0_pu, 'GLIST_MDR2', None),
    'glist_mdr2_r02': lambda: setattr(kl0_pu, 'GLIST_MDR2', lambda e: e),
    'glist_mdr2_r13': lambda: setattr(kl0_pu, 'GLIST_MDR2', lambda e: 0x13),
    'glist_alu_new': lambda: kl0_pu.ALU_NEW_WORDS.add(0x002c),
    'glist_002c_cnd1_off': lambda: kl0_pu.KL0_WORDS['CND1_WORDS'].discard(0x002c),
    'glist_002c_borrow': lambda: PU.CND1_MODE.update({0x002c: 'borrow'}),
    'seq_seed_off': lambda: globals().update(SEQ_ARM=None),
    # sixth milestone: get_variable_p (kl0_pu 'x_env', NONVAR_TEST_WORDS 0450,
    # REGVAR_BOUND)
    'gvarp_form_off': lambda: kl0_pu.FORMS0.pop(0x020),
    'gvarp_deref': lambda: setattr(kl0_pu, 'X_ENV_DEREF', True),
    'gvarp_nonvar_off': lambda: kl0_pu.NONVAR_TEST_WORDS.discard(0x0450),
    'regvar_bound_off': lambda: setattr(kl0_pu, 'REGVAR_BOUND', False),
    # sixth milestone: DBGF words run (kl0_pu.DBGF_RUN_WORDS)
    'dbgf_raise': lambda: kl0_pu.DBGF_RUN_WORDS.clear(),
    # fifth milestone: get_variable_t (kl0_pu 'x_reg', NONVAR_TEST_WORDS)
    'regvar_gundf': lambda: setattr(kl0_pu, 'REGVAR_TAG', kl0_pu.GUNDF),
    'regvar_lundf': lambda: setattr(kl0_pu, 'REGVAR_TAG', kl0_pu.LUNDF),
    'nonvar_test_off': lambda: kl0_pu.NONVAR_TEST_WORDS.clear(),
    'nonvar_as_gundf': lambda: setattr(kl0_pu, 'NONVAR_AS', kl0_pu.GUNDF),
    'gvart_form_x': lambda: kl0_pu.FORMS0.update({0x021: ('x', None, ())}),
    'undf_as_ref': lambda: setattr(kl0_pu, 'UNDF_TAGS_RUN', (kl0_pu.KL0_REF,)) or
    globals().update(ARMS=[(kl0_pu.KL0_REF, b) for b in ('above', 'below')],
                     TAG_ARMS=[(kl0_pu.KL0_REF, None)]),
}


def glist_arms(samples):
    """{arm name: (run, equal, STOP)} of get_list's samples, one arm at a time."""
    global ARMS
    keep, out = ARMS, {}
    gl = [smp for smp in samples if smp[2] == 0x20 and smp[3] >> 24 == 0x2a]
    try:
        for arm in keep:
            ARMS = [arm]
            k = summary(census(gl))[1].get(0x02a, {})
            out[arm_name(arm)] = (k.get('run', 0), k.get('equal', 0), k.get('STOP', 0))
    finally:
        ARMS = keep
    return out


def unbound_state():
    out = collections.Counter()
    for cell in UNBOUND_CELLS:
        pre = {0: kl0.Var(), 1: 5, 2: 7}
        out[run_sample(0x21, cell, pre, {}, False, vars={0: ((None,), (None,))})[0]] += 1
    return dict(out)


def _half_even(n):
    return kl0.Flt.of(float(n))


def pin_state(rows):
    """{kind: (run, equal, differ, stop, shapes, shapes all equal, the held
    word paths of the equal samples)}, (executed, kinds executed, with a form)"""
    s, kinds = summary(rows)
    paths = collections.defaultdict(set)
    for (idx, sh), r in rows.items():
        for d in r['words']:
            paths[idx].add(d.split(' ', 1)[1])     # 'words ...' or 'arms ...'
    return {name(i): (k['run'], k['equal'], k['DIFFER'], k['FINDING'], k['STOP'], k['shapes'],
                      k['shapes_equal'], fmt_paths(paths[i]))
            for i, k in sorted(kinds.items())}, (s['executed'], s['kinds_executed'], s['formed'])


def fmt_paths(ps):
    """Up to two held-word paths verbatim; more as a count and a digest."""
    import hashlib
    j = ' / '.join(sorted(ps))
    if len(ps) <= 2:
        return j
    return '%d paths, sha1 %s' % (len(ps), hashlib.sha1(j.encode()).hexdigest()[:12])


# OBSERVED (2026-12-06; second milestone 2026-12-07, every set re-observed
# after the sweep was widened to 15 cells and 4 rival readings were added;
# third milestone 2026-12-08, every set re-observed after decision 6: the
# sweep has 16 cells, no REFUSED case, and 4 new injections; the 'synth
# refused' key no longer moves, and div_alf_ovf_false is now caught by
# -2**31 / -1, which the held words trap at 1490 and kl0.py traps too;
# then NtoSFL's 'floats' pin and the 'edr' pin, with 6 more injections:
# ntos_cnd1_borrow, a rival reading of 1e90's carry, is NOT discriminated
# (no case's rounding add differs under it):
# the pin keys each injection moves ('' = none).
INJ_OBSERVED = {
    'kl1_store': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, blt f4 jmpULET, pmi 00 GATOM, pmi 20 GVARP, pmi 21 GVART, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 41 UVART, pmi 43 UVALT, pmi 45 ULVALT, pmi 47 UINT, pmi 4c UATOM, pmi 5f ALLOC, pmi 80 PATOM, pmi a2 PVALP, pmi a3 PVALT, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, glist arms, unbound, floats',
    'start_low15': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, blt f4 jmpULET, pmi 00 GATOM, pmi 26 GNIL, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 41 UVART, pmi 43 UVALT, pmi 45 ULVALT, pmi 4c UATOM, pmi 80 PATOM, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209, glist arms, unbound, floats',
    'blt_class0': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, blt f4 jmpULET, blt f5 jmpILET, pmi 00 GATOM, pmi 20 GVARP, pmi 21 GVART, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 41 UVART, pmi 45 ULVALT, seq, total, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, synth pmi 27 GINT 27010201, synth refused, unbound, floats',
    'opd_xy_swap': 'pmi 21 GVART, pmi 2b GRTRTL, pmi 41 UVART, pmi a2 PVALP, pmi a3 PVALT, pmi a7 PINT, seq, floats',
    'c16_unsigned': 'pmi a7 PINT, synth pmi 27 GINT 2700ffff',
    'int_tag1': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, blt f4 jmpULET, pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 47 UINT, pmi 4c UATOM, pmi 80 PATOM, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'twin_off_put_value_as_integer': 'pmi a3 PVALT',
    'opd_b_is_x': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, pmi 2b GRTRTL, seq, synth blt 40 ADD 40010302, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    's_cond_false': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, blt f4 jmpULET, pmi 41 UVART, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209, unbound',
    'c8_in_mdr1': 'blt 45 ADDcnst, blt 46 SUBcnst, seq, synth blt 46 SUBcnst 46020107, unbound',
    'no_scope_guard': '',
    'opaque_guard_off': '',
    'tgt_52c0': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, seq, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, glist arms',
    'tgt_col_tdpf': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, glist arms',
    'tgt_none': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, glist arms',
    'cnd5_ne': 'pmi 00 GATOM, pmi 27 GINT, pmi 29 GSCNST, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'leave_off': 'blt 41 SUB, blt 49 DIVcnst, pmi 00 GATOM, pmi 27 GINT, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, unbound',
    'seed_stale_off': 'blt 49 DIVcnst, pmi 00 GATOM, pmi 27 GINT, pmi 41 UVART, seq, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'mul_cnd1_off': 'blt 48 MULcnst, pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, glist arms, floats',
    'mul_shift_off': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'mul_jr_off': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'div_prior_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, floats',
    'div_shift_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403',
    'div_alf_ovf_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403',
    'div_const_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403',
    'div_j1_off': 'blt 49 DIVcnst, pmi 29 GSCNST, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403',
    'gint_form_off': 'pmi 27 GINT, total, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'mul_cnd1_borrow': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'div_prior_plus1': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, floats',
    'div_alf_ovf_false': 'synth blt 43 DIVIDE 43010201',
    'c8_in_mdr1_muldiv': 'blt 48 MULcnst, blt 49 DIVcnst, synth blt 49 DIVcnst 49000000, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, unbound',
    'model_no_trap': 'synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'model_div_floor': 'synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403',
    'trap_codes_swapped': 'synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000000',
    'either_flag_off': 'synth blt 43 DIVIDE 43010201',
    'ntos_prior_off': 'floats',
    'ntos_shift_off': 'floats',
    'ntos_cnd1_off': 'floats',
    'ntos_cnd1_borrow': '',
    'model_round_half_even': 'floats',
    'edr_em1_shift': 'edr',
    # fourth milestone (2026-12-10): every set re-observed; the new kind
    # GNIL joins the sets that move get_integer's rows, leave_off moves the
    # unbound-operand FINDINGs, and these are new
    'uw_off': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',
    'uw_mdr1': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',     # + GSCNST at the ninth milestone (F6-5: the bind rows 024a-025d are CCF 1a)
    'uw_keep_tag': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',     # + GSCNST at the ninth milestone (F6-5: the bind rows 024a-025d are CCF 1a)
    'uw_new_mar1': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',     # + GSCNST at the ninth milestone (F6-5: the bind rows 024a-025d are CCF 1a)
    'gint_cnd1_off': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 32 GVCT2, pmi 37 GVCT, seq',
    'gint_cnd1_borrow': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 32 GVCT2, pmi 37 GVCT',
    'sderef_off': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 49 DIVcnst, pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms, unbound',
    'gint_bind_off': 'pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',
    'gnil_row_entry': 'pmi 26 GNIL, pmi 2a GLIST, seq, glist arms',
    'nil_serial': 'pmi 26 GNIL',
    'undf_as_ref': 'blt 41 SUB, blt 49 DIVcnst, pmi 00 GATOM, pmi 26 GNIL, pmi 27 GINT, pmi 29 GSCNST, pmi 2a GLIST, pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, pmi 43 UVALT, pmi 45 ULVALT, seq, glist arms',
    # fifth milestone (2026-12-10): every set re-observed.  The new pin
    # keys 'glist arms' and 'unbound' join the sets of the injections that
    # move get_list's gundf arms and the unbound-operand cells; these are new
    'model_trap_off': 'blt 41 SUB, blt 49 DIVcnst, unbound',
    'model_refuses_unbound': 'blt 41 SUB, blt 49 DIVcnst, unbound',
    'illegal_input_code_6': 'blt 41 SUB, blt 49 DIVcnst, unbound',
    'glist_form_off': 'pmi 2a GLIST, seq, total, glist arms',
    'glist_uw_off': 'pmi 2a GLIST, seq, glist arms',
    'glist_cnd1_off': 'pmi 2a GLIST, seq, glist arms',
    'glist_cnd1_borrow': 'pmi 2a GLIST, glist arms',
    'glist_list_tag_atom': 'pmi 2a GLIST, pmi 2b GRTRTL, seq, glist arms',
    'regvar_gundf': 'pmi 20 GVARP, pmi 21 GVART',     # sixth milestone: DIFFER at 0456 (A[y] := {1, 2}), was STOP; GVARP's variables too
    'regvar_lundf': '',
    'nonvar_test_off': 'pmi 20 GVARP, pmi 21 GVART',
    'nonvar_as_gundf': 'pmi 20 GVARP, pmi 21 GVART',  # sixth milestone: DIFFER at 0456, was STOP; GVARP 0450 too
    'gvart_form_x': 'pmi 21 GVART',
    # sixth milestone (2026-12-10): 18 sets re-observed.  Every injection
    # that moves get_list's arms now also moves the GLIST row (it was all
    # STOP); seq moves where get_list @59 no longer runs to its end (it
    # did not run before: uw_off, glist_uw_off, mul_cnd1_off) and no longer
    # for seed_stale_off / gnil_row_entry (the lockstep seeds, SEQ_ARM).  New:
    'glist_mdr2_stale': 'pmi 2a GLIST, glist arms',
    'glist_mdr2_r02': 'pmi 2a GLIST, glist arms',
    'glist_mdr2_r13': 'pmi 2a GLIST, glist arms',
    'glist_alu_new': 'pmi 2a GLIST, glist arms',
    'glist_002c_cnd1_off': 'pmi 2a GLIST, seq, glist arms',
    'glist_002c_borrow': 'pmi 2a GLIST, glist arms',
    'seq_seed_off': 'seq',
    'dbgf_raise': '',       # no held sample reaches 0452 / 0456 (only the rivals below do)
    'gvarp_form_off': 'pmi 20 GVARP, total',
    'gvarp_deref': 'pmi 20 GVARP',
    'gvarp_nonvar_off': 'pmi 20 GVARP',
    'regvar_bound_off': 'pmi 20 GVARP',
    'br_form_off': 'blt f4 jmpULET, blt f5 jmpILET, total, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209',
    'alloc_form_off': 'pmi 20 GVARP, pmi 5f ALLOC, pmi a2 PVALP, total',
    'gvarp_env_r1d': 'pmi 20 GVARP, pmi a2 PVALP',
    'gvarp_y_offset': 'pmi 20 GVARP, pmi a2 PVALP',
    'alloc_header_3': 'pmi 20 GVARP, pmi 5f ALLOC, pmi a2 PVALP',
    'br_pc_off': 'blt f4 jmpULET, synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209',
    'br_ir_c16': 'pmi 20 GVARP, pmi 5f ALLOC, pmi a2 PVALP, synth blt f4 jmpULET f4000205, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209',
    'br_lt_unsigned': 'synth blt f4 jmpULET f4000205, synth blt f4 jmpULET f4010000, synth blt f5 jmpILET f5000101, synth blt f5 jmpILET f5000209',
    'br_all_shapes': 'blt f4 jmpULET, blt f5 jmpILET',
    # eighth milestone (2026-12-11): get_short_constant joined the sets of
    # kl1_store, blt_class0, the three tgt_*, cnd5_ne, mul_cnd1_off,
    # sderef_off, gint_bind_off, undf_as_ref and uw_off (the bind rows and
    # the S stage it shares), and of div_j1_off (which empties
    # J1_CNDF_WORDS, 0316 / 031e's too).  New (README "Eighth milestone"):
    'gsc_form_off': 'pmi 29 GSCNST, total',
    # ninth milestone (decision F6-5): a constant no longer reaches the sign
    # arm 0242 / 0254 -> 0315-0320, so the readings there (decision F6-2's
    # code area, 0316 / 031e's COND, CCF 18 / 1b) are read, not run, and
    # these five move nothing now (they moved GSCNST at the eighth)
    'gsc_code_above': '',
    'gsc_cnd1_off': 'pmi 29 GSCNST',
    'gsc_j1_off': '',
    'gsc_uw_off': '',
    'gsc_uw_new_mar1': '',
    'gsc_uw_new_mdr1': '',
    # ninth milestone (decision F6-5): the eighth milestone's reading is the
    # rival now; it moves only the pinned path (all 44 samples are equal
    # under it too: the census does not decide it)
    'gsc_tdar_off': 'pmi 29 GSCNST',
    # thirteenth milestone (README "Thirteenth milestone"); kl1_store, alloc_form_off,
    # gvarp_env_r1d, gvarp_y_offset, alloc_header_3, br_ir_c16, start_low15, blt_class0,
    # opd_xy_swap, s_cond_false and seed_stale_off now move UVART / PVALP / seq too
    'uvar_form_off': 'pmi 41 UVART, seq, total',
    'uvar_row_read': 'pmi 41 UVART, seq',
    'uvar_lundf': 'pmi 41 UVART',
    'pvalp_form_off': 'pmi a2 PVALP, total',
    'alloc_mdr1_ours': '',
    # seventeenth milestone (README "Seventeenth milestone", OBSERVED 2026-12-26)
    'gvct2_form_off': 'pmi 32 GVCT2, seq, total',
    'gvct2_mdr2_stale': 'pmi 32 GVCT2, seq',
    'gvct2_row_entry': 'pmi 2b GRTRTL, pmi 32 GVCT2, pmi 37 GVCT, seq',
    'gvct2_no_ref_deref': 'seq',
    'gvct2_tag_list': 'pmi 32 GVCT2, seq',
    # eighteenth milestone (README "Eighteenth milestone", OBSERVED 2026-12-27); the sets above
    # re-observed: the atom cells, GVCT, UVALT, ULVALT, UINT and GRTRTL join the shared stages'
    'gatom_form_off': 'pmi 00 GATOM, total',
    'patom_form_off': 'pmi 80 PATOM, total',
    'uatom_form_off': 'pmi 4c UATOM, seq, total',
    'gvct_form_off': 'pmi 37 GVCT, seq, total',
    'uval_form_off': 'pmi 43 UVALT, pmi 45 ULVALT, seq, total',
    'uint_form_off': 'pmi 47 UINT, seq, total',
    'grtrtl_form_off': 'pmi 2b GRTRTL, seq, total',
    'atom_cells_off': 'pmi 00 GATOM, pmi 4c UATOM, pmi 80 PATOM, seq, total',
    'atom_tag_int': 'pmi 00 GATOM, pmi 4c UATOM, pmi 80 PATOM, seq',
    'atom_reg_x': 'pmi 00 GATOM',
    'uatom_row_read': 'pmi 47 UINT, pmi 4c UATOM, seq',
    'uatom_mar_stale': 'pmi 47 UINT, pmi 4c UATOM, seq',
    'gvct_size_plus1': 'pmi 37 GVCT, seq',
    'uval_row_unbound': 'pmi 43 UVALT, pmi 45 ULVALT, seq',
    'uval_mode_read': 'pmi 43 UVALT, pmi 45 ULVALT, seq',
    'uint_tag_atom': 'pmi 47 UINT, seq',
    'grtrtl_mar2_stale': 'pmi 2b GRTRTL, seq',
    'e18_uw_off': 'pmi 2b GRTRTL, pmi 43 UVALT, pmi 45 ULVALT, seq',
    'e18_cnd1_off': 'pmi 2b GRTRTL, pmi 43 UVALT, pmi 45 ULVALT, seq',
    'e18_cnd1_borrow': 'pmi 2b GRTRTL, pmi 43 UVALT, pmi 45 ULVALT',
    'seq_bound_off': 'seq',
    'built_check_off': 'seq',
}


def injections(check=False):
    """Each injection in its own process (--inject NAME --suite): one line
    each, the pin keys that moved; with check, a FAIL line where that set
    is not INJ_OBSERVED's."""
    import concurrent.futures
    bad = 0

    def one(n):
        return n, subprocess.run([sys.executable, os.path.abspath(__file__), '--inject', n, '--suite'],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    with concurrent.futures.ThreadPoolExecutor(max(1, min(4, os.cpu_count() or 1))) as ex:
        done = list(ex.map(one, INJECTIONS))       # (eighteenth milestone: four at a time)
    for n, p in done:
        moved = [l.split(': got')[0][len('FAIL kl0_check '):] for l in p.stdout.splitlines()
                 if l.startswith('FAIL kl0_check ')]
        # a traceback also exits 1, as a FAIL does: look for it
        crash = (p.returncode not in (0, 1) or 'Traceback (most recent' in p.stdout) \
            and p.stdout.strip().splitlines()[-1:]
        got = ', '.join(moved) if moved else (crash or [''])[0]
        if check:
            if got != INJ_OBSERVED.get(n):
                bad += 1
                print('FAIL kl0_check --injections %s: moved %r, observed %r' % (n, got, INJ_OBSERVED.get(n)))
        else:
            print('%-34s %s %s' % (n, 'caught' if moved or crash else 'NOT caught', got))
    if check and not bad:
        print('PASS kl0_check --injections: %d injections, each moved the pins observed (%d caught)'
              % (len(INJECTIONS), sum(1 for v in INJ_OBSERVED.values() if v)))
    return 1 if bad else 0


def main(argv):
    if argv[:1] == ['--injections']:
        return injections(check='--check' in argv)
    if argv[:1] == ['--inject']:
        INJECTIONS[argv[1]]()
        argv = argv[2:]
    samples = workload()
    if argv[:1] == ['--synth']:
        sy, srows = synth(samples)
        for k, v in sy.items():
            print('%-16s %s' % (k, ', '.join('%s %d' % kv for kv in sorted(v.items()))))
        for k, ops, lab, det in srows:
            print('  %-16s %-26s %-8s %s' % (k, ops, lab, det))
        return 0
    if argv[:1] == ['--floats']:
        for n, lab, got, want in floats():
            print('%-12d %-8s held %-22s kl0.py %s' % (
                n, lab, '(%02x, %08x)' % got if isinstance(got, tuple) else got,
                '%08x' % want if want is not None else None))
        return 0
    if argv[:1] == ['--cmp']:
        cm, other = cmp_arms()
        for k, v in cm.items():
            print('%-16s %s' % (k, ', '.join('%s %d' % kv for kv in sorted(v.items()))))
        for a, b, d in other:
            print('  other: %04x / %04x differ in %s' % (a, b, d))
        return 0
    if argv[:1] == ['--seq']:
        for cid, off, n, m, stop in seq_report(samples):
            print('%s @%x: %d instructions, %d matched in lockstep; %s' % (cid, off, n, m, stop))
        return 0
    rows = census(samples)
    if argv[:1] == ['--suite']:
        got, tot = pin_state(rows)
        seq = seq_report(samples, len(PINNED_SEQ))
        bad = []
        for k in sorted(set(got) | set(PINNED)):
            if got.get(k) != PINNED.get(k):
                bad.append('%s: got %r, pinned %r' % (k, got.get(k), PINNED.get(k)))
        if seq != PINNED_SEQ:
            bad.append('seq: got %r, pinned %r' % (seq, PINNED_SEQ))
        if tot != PINNED_TOTAL:
            bad.append('total: got %r, pinned %r' % (tot, PINNED_TOTAL))
        sy, srows = synth(samples)
        sy = {k: dict(v) for k, v in sy.items()}
        for k in sorted(set(sy) | set(SYNTH_PINNED)):
            if sy.get(k) != SYNTH_PINNED.get(k):
                bad.append('synth %s: got %r, pinned %r' % (k, sy.get(k), SYNTH_PINNED.get(k)))
        ref = refused_answers(srows)
        if ref != SYNTH_REFUSED_PINNED:
            bad.append('synth refused: got %r, pinned %r' % (ref, SYNTH_REFUSED_PINNED))
        ga = glist_arms(samples)
        if ga != GLIST_ARMS_PINNED:
            bad.append('glist arms: got %r, pinned %r' % (ga, GLIST_ARMS_PINNED))
        ub = unbound_state()
        if ub != UNBOUND_PINNED:
            bad.append('unbound: got %r, pinned %r' % (ub, UNBOUND_PINNED))
        cm = cmp_arms()
        if cm != CMP_PINNED:
            bad.append('cmp: got %r, pinned %r' % (cm, CMP_PINNED))
        fl = float_state(floats())
        if fl != FLOAT_PINNED:
            bad.append('floats: got %r, pinned %r' % (fl, FLOAT_PINNED))
        # no syspsi word reads or writes the EDR, the FPP's bus interface
        # (third milestone, MEASURED; kl0_pu.edr_words); the reading is
        # checked by finding it in pimm.MEkbn's images too (also none) and
        # by the injection 'edr_em1_shift', which must find words
        st = kl0_pu.pu_store.stores()
        edr = len(kl0_pu.edr_words(st.psi)) + len(kl0_pu.edr_words(st.init))   # + sysinit
        if edr != EDR_PINNED:
            bad.append('edr: got %r, pinned %r' % (edr, EDR_PINNED))
        for b in bad:
            print('FAIL kl0_check ' + b)
        if not bad:
            print('PASS kl0_check: %d samples run, %d equal, %d differ, %d FINDING, %d stop (%s);'
                  ' lockstep %s @%x %d/%d, %s, and in %d more classes; SYNTHETIC %d cases: %s; NtoSFL %s' % (
                      sum(v[0] for v in got.values()), sum(v[1] for v in got.values()),
                      sum(v[2] for v in got.values()), sum(v[3] for v in got.values()),
                      sum(v[4] for v in got.values()),
                      ', '.join('%s %d/%d' % (k.split()[2], v[1], v[0]) for k, v in sorted(got.items())),
                      seq[0][0], seq[0][1], seq[0][3], seq[0][2], seq[0][4], len(seq) - 1,
                      sum(n for v in sy.values() for k, n in v.items() if not k.startswith('of which')),
                      ', '.join('%s %d' % (lab, sum(v.get(lab, 0) for v in sy.values()))
                                for lab in ('equal', 'FINDING', 'REFUSED', 'DIFFER', 'STOP')),
                      ', '.join('%s %d' % kv for kv in sorted(fl[0].items())) +
                      ' (ties half away from zero, decision 7)'))
        return 1 if bad else 0
    table(rows)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
