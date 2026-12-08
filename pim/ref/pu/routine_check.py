#!/usr/bin/env python3
"""F2 of docs/pu_fast_plan.md: the routine harness.  The held words in
ref/pu run ONE KL1-B instruction from a pre-state the firmware-level
model (ref/pimf, F1) generated mid-run, and the post-state is compared
with the model's own step.

    python3 ref/pu/routine_check.py KIND [SHAPE] [N] [-v]
            KIND: a census kind (pimm.py's name, e.g. write_value) or 'all' (the
            80 kinds with a setup.FORMS entry); SHAPE: 'all' (default) or the
            census shape 'TX,TY,DTY' (A[x] tag, A[y] tag, A[y] deref tag, MRB-blind,
            e.g. REFo,REFo,LISTo; the census's four-field form is accepted);
            N: samples per shape (default 3)
    python3 ref/pu/routine_check.py --table [N]   = all all N
    python3 ref/pu/routine_check.py --calibrate   every boundary the model reaches
    python3 ref/pu/routine_check.py --strict      the same, the model with no harness input
    python3 ref/pu/routine_check.py --fields      put_structured_constant's open COND (31db)
    python3 ref/pu/routine_check.py --p1142       enqueue_goal_with_priority at k 1142
    python3 ref/pu/routine_check.py --suite       run_tests.sh's fixed sample, the injections, pins
    python3 ref/pu/routine_check.py --inject NAME KIND ...

THE PRE-STATE (labels as pim/tools/agent_rules.md).  The model pimf runs
from the CSP-built start u3e uses (the state after the held boot,
ref/pimf/record_u3e.py's 'boot') and drives itself: its own next pc, its
own routines, no pimm.py state.  At a sample point its state
(ref/pimf/state.py: R, A, memory, W1f, istr, the FLAGS) is copied into a
FRESH ref/pu PU; everything state.py calls dead is poisoned (W00-W1e,
MAR/MDR/XR/YR, the special registers but istr) or unset (CGCF, COND,
TDAR, the alf latch, the previous ALU result); R04 := {COD, pc + 1} (the
A stage, A_STAGE_R04); the held words run from the decode entry through
the S-stage set-up.  Nothing carries over from an earlier ref/pu step:
these pre-states are MODEL-STARTED (owner decision 1 of the plan).

The S stage: setup.FORMS is the instruction's S-stage pipeline (MDR1 /
MAR1 from An, the tag test's entry row), not a pre-state writer, so it is
used as decided; u3_goals' per-instruction harness writes (pimm.py's state
carried, the projections) are NOT used.  Until F1's close (2026-12-05)
the one value the model took that it did not generate was F1's named
harness input, A0 at k 339 (u3_goals.align_merger_mrb, OURS); --strict
ran the model without it (to 356 instructions, the held words at k 339
equal to the model on the reuse arm).  Since F1's close there is no
input: pimf runs u3e on its own, and --strict and the default agree.

COMPARED after the instruction: the R file (R04 included), the A file,
the whole memory, W1f, istr, state.FLAGS, and the next pc (ref/pu's from
R04 by u2_append.compare_next_pc's rule, END_WORD_R04; against pimf's
npc).  No field is masked.

THE SAMPLES.  The census (tools/boot_census/, pimm.py's whole boot,
203,673,974 instructions) gives each kind and operand shape a count and
its FIRST index; its link-phase index is u3e's step k (checked: every
form kind's census first index below 1142 is the model's first k of
that kind, but wait_nil's 177, a step u3e skips as declared).  The census
shape is taken on pimm.py's registers (census.py; its run kept no A[x]
deref tag), the model's on the firmware's: they differ where pimm.py
holds a reference the firmware has already dereferenced (READ_DEREF,
PMV_DEREF), where pimm.py marks a pointer (VECT4x / VECT4o), and where
the model's A file lacks a register pimm.py holds as {INT, 0}.  So a
census row is sampled AT its census index (the model's pre-state at u3e's
step k = first) and at N - 1 more of the model's occurrences of the model
shape found there; both shapes are printed.  Model shapes no census row
lands on are sampled N times (MODEL-ONLY).  tools/boot_census/
form_shapes.tsv holds the 80 form kinds' census shapes first seen before
1157 and one row per kind for the rest.

HOW FAR THE MODEL REACHES.  pimf runs 1152 instructions, u3e's k 0..1153
with the firmware-order segment 1150.1-1150.4 between 1150 and 1151 (the
slit switch: proceed at cell 201, the higher goal's try_me_else,
wait_atom, otherwise; F3 family (C) continued, 2026-12-05), ~265k
instructions/s; 1153's otherwise picks the boot goal, and the model stops
at its code, cell 202, which no held source gives (REACH_STOP 1157,
pimm.py's end: its 1154-1156 are the segment's steps; F3 (C), past 1152,
2026-12-06: before, it stopped at k 1152, switch_on_non_vector on an
unbound REFo).  PLAN DECISION 4 (owner,
2026-12-05): past u3e 1150 the firmware's order is not pimm.py's, so a
census index at or after ORDER_SPLIT (1151) names pimm.py's instruction:
such a row is sampled BY KIND + SHAPE in the model's own run (the model
occurrences of the same kind and MRB-blind key; 'by kind + shape' in the
row), never at its index, and is UNREACHED when the model has none.  A
step k of the form 'K.J' is the J-th firmware-order instruction after
u3e's K.

MEASURED 2026-12-05, F3 family (C) continued (--table 3; predates F3 (C),
past 1152, which re-pinned only --suite and --strict, see SUITE_PIN): 66 of 80 form
kinds run, 64 with every sample equal (put_structured_constant differs at
31db; switch_on_non_vector's model-only REFo,REFo,REFo sample is k 1152,
the reach stop, where both stop); 271 census shapes run (268 equal; two by
kind + shape past 1151: wait_atom REFo,REFo,REFo census 1155 and otherwise
STRGo,INTo,- census 1156, both equal), 1 not run (wait_nil, skipped), 13
model-only shapes (12 equal: + proceed REFo,REFo,REFo, the proceed at cell
201); 572 samples, 566 equal; 8056 shapes UNREACHED (91 form kinds since F3 family (A); 8019 of 80).  --calibrate: 1151
boundaries, 1145 equal (the 5 put_structured_constant and k 1152).  (At
F3 (C): 1145 / 1139, stop k 1150, execute's third REFo,REFo,REFo sample
was the stop; it is now equal.)  (At F1's close: 65 of
79, 267 shapes, 565 samples / 560, 1137 / 1131, stop k 1142.)  The two
named fields:
  put_structured_constant, 31db: its entry word's JMPF 1 'end?' tests a
    COND no word of the instruction formed (pu: 'JMPF 1 end? with no
    condition formed').  ref/pu's continuous run passes the previous
    instruction's COND across the boundary (False at all 5 u3e
    occurrences), a live latch state.py / live_u3e.py do not list.
    Readings (--fields): 'carried', the previous instruction's last COND
    (its held words run cold one step earlier): 4/5 equal, k 0 has no
    previous instruction in the model; 's_tag', the S stage's ODPF 4 tag
    test of the fetched cell against the entry's immediate 05 (LISTx),
    MRB-blind (INFERENCE): 5/5 equal.  Both False on every sample (the
    constants met are STRGx), so NOT discriminated.
  enqueue_goal_with_priority, k 1142 (--p1142, P1142_* below): DECIDED in
    F3 family (C): of the S-stage MDR1 readings (the label, A[x]) and
    4c5f's YR (the immediate EM3, F2's R19 and W0d) only the label + EM3
    equal pimf's step.

INJECTIONS (--inject NAME; OBSERVED 2026-12-05, --suite asserts each: the
first sample, by k, that differs on the suite sample and not without it):
  model_single_ref   pimf.INJECTED single_ref (the model's free_refo does
                     nothing): 163 wait, R19 (the model's free list one
                     cell short of the held words')
  held_label_odsf    setup.LABEL_ODSF_MAR {1: MAR2} (the held S stage puts
                     enqueue_goal_external's label in MAR2): 32
                     enqueue_goal_external, ref/pu STOP 4c0d (MAR1 STALE)
  npc_fallthrough    ref/pu's next pc always pc + 1 (the R04 rule dropped):
                     34 execute_external, the first branch on the sample
  poison_live        W1f poisoned in the PU (restored after the run, so only
                     a READ shows): 165 new_vector, STOP 1ee9 (its page
                     loop), as live_u3e.py's poison probe
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimf'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'asm'))
import u3e_ipl  # noqa: E402,F401  (its module-level decisions: the pinned u3e configuration)
import u3_goals as U3  # noqa: E402
import u2_append as U2  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import record_u3e as RU  # noqa: E402
import pimf_vs_u3e as V  # noqa: E402
# F1's named harness input (A0 at k 339) is gone since F1's close
# (2026-12-05): pimf runs u3e with none, so --strict and the default agree
HARNESS_INPUTS = getattr(V, 'HARNESS_INPUTS', {})
import pimf  # noqa: E402
import state as ST  # noqa: E402
import kbn  # noqa: E402

CENSUS_KINDS = os.path.join(PIM, 'tools', 'boot_census', 'full_kinds.tsv')
FORM_SHAPES = os.path.join(PIM, 'tools', 'boot_census', 'form_shapes.tsv')
REACH_STOP = 1157           # u3e's k of the model's first stop: 1157, pimm.py's end, where the
                            # firmware's boot goal (code at cell 202, not given) is next (F3 (C)
                            # continued past 1152; 1152 switch_on_non_vector before, 1150 in F3 (C),
                            # 1142 before)
# Plan decision 4 (owner, 2026-12-05): past u3e 1150 the firmware's order is
# not pimm.py's (the slit switch runs the higher goal first), so a census
# index past 1150 (at or after ORDER_SPLIT) names pimm.py's instruction, not
# the model's (1150 itself, the execute that requeues, is the same in both).
# Those census rows are sampled by kind + shape in the model's own run
# (RUN-BY-SHAPE: the model occurrences with the same kind and MRB-blind
# key), never at their index; with no such occurrence they are UNREACHED.
ORDER_SPLIT = 1151
OPREG = ('wait_atom', 'get_atom', 'put_atom')     # census.py OPREG

CUR_J = [None]              # the sample being run (run_samples), for HELD_HOOKS


def TAG(t):
    return '-' if t is None else kbn.TAGS.get(t, '%02x' % t)


# -- the census --------------------------------------------------------------

def census_kinds():
    """{decode name: census kind}, [(kind, first, count, form?)]"""
    dk, rows = {}, []
    with open(CENSUS_KINDS) as f:
        for ln in f.read().splitlines()[1:]:
            c = ln.split('\t')
            rows.append((c[2], int(c[0]), int(c[1]), c[3] == 'Y'))
            for item in c[4].split():
                dk.setdefault(item.split(':')[0], c[2])
    return dk, rows


def form_shapes():
    """[(kind, shape or None for the later-shapes row, count, first, nshapes)]"""
    out = []
    with open(FORM_SHAPES) as f:
        for ln in f.read().splitlines():
            if ln.startswith('#') or ln.startswith('kind\t'):
                continue
            c = ln.split('\t')
            if c[1] == '(later)':
                out.append((c[0], None, int(c[5]), int(c[6]), int(c[7])))
            else:
                out.append((c[0], tuple(c[1:5]), int(c[5]), int(c[6]), 1))
    return out


# -- the model's run -----------------------------------------------------------

def deref_census(mem, w):
    """pimm.py's Machine.deref on the model's memory (census.py's shape)"""
    on = False
    n = 0
    while w[0] & ~1 == ST.REF:
        on = on or bool(w[0] & 1)
        c = mem.get(w[1])
        if c is None or c[0] == ST.UNDF or c[0] & ~1 == ST.HOOK or c[0] == ST.MGHOK:
            break
        w = c
        n += 1
        if n > 64:
            break
    return (w[0] | 1, w[1]) if on else w


def shape(st, name, cell):
    v = cell[1]
    x, y = v >> 16 & 255, v >> 8 & 255
    rx = (v >> 24) & 31 if name in OPREG else x
    out = []
    for r in (rx, y):
        w = st.an.get(r)
        if w is None or isinstance(w, str):
            out += [None, None]
            continue
        out += [w[0], deref_census(st.mem, w)[0] if w[0] & ~1 == ST.REF else None]
    return tuple(TAG(t) for t in out)


TAGNUM = {v: k for k, v in kbn.TAGS.items()}


def blind(name):
    """a census tag name, MRB-blind ('-' kept)"""
    if name == '-':
        return name
    t = TAGNUM.get(name)
    if t is None or t >= 0x20:
        return name
    return TAG(t & ~1)


def census_key(sh, model=False):
    """the census's view of a shape: (A[x] tag, A[y] tag, A[y] deref tag),
    MRB-blind.  The census run kept no A[x] deref tag (analyse.py: its
    shape keys had four fields), so that one is dropped.  The model's A
    file holds only the registers the run wrote; pimm.py's starts all
    {INT, 0}, so an unwritten one (model '-') reads INTo.  The MRB is
    compared blind: pimm.py marks pointers where the firmware does not
    (the census's VECT4x / LISTx against the model's VECT4o / LISTo at the
    same index), which is pimm.py's state, not the instruction's shape."""
    tx, _dtx, ty, dty = sh
    if model:
        tx = 'INTo' if tx == '-' else tx
        ty = 'INTo' if ty == '-' else ty
    return (blind(tx), blind(ty), blind(dty))


class ModelRun:
    """pimf from the u3e start, driving itself; yields each boundary"""

    def __init__(self, strict=False):
        # the old boot's record (START's network set-up skipped, OURS order,
        # labelled): since the owner's "Follow firmware" (2026-12-07) u3e's
        # pinned run stops at 475, and the census samples run to k 1152
        self.rec = RU.load(quiet=True, old_order=True)
        self.strict = strict
        self.ks = [rs['k'] for rs in self.rec['steps']]
        self.inputs = {rs['k']: rs['pre'] for rs in self.rec['steps'] if rs['k'] in HARNESS_INPUTS}
        self.dk, _ = census_kinds()

    def apply_inputs(self, k, st):
        """F1's named harness input before step k (the caller applies it
        after comparing the previous step's post-state)"""
        if k in self.inputs:
            for part, key in [(p, kk) for p, kk, _ in HARNESS_INPUTS[k]]:
                getattr(st, part)[key] = self.inputs[k][part][key]

    def boundaries(self):
        """(j, k, name, kind, shape, st, machine) before each instruction;
        the caller may copy st; stepping is done here after the yield"""
        st = V.ref_state(self.rec['boot'])
        m = pimf.Machine(st, self.rec['steps'][0]['pc'])
        j = 0
        self.stop = None
        while True:
            # u3e's step k (the census index) of the model's j-th instruction,
            # as recorded (pimf_vs_u3e checks the model's pc and routine
            # equal to ref/pu's at each); --strict: the model's own count
            k = (self.ks[j] if j < len(self.ks) else REACH_STOP) if not self.strict else None
            cell = st.mem.get(st.npc)
            if cell is None:
                # F3 (C) continued past 1152: the boot goal's code (cell 202)
                # after the boot pick at u3e 1153; no held source gives it
                self.stop = (j, k, '?', 'no instruction cell at %08x' % st.npc)
                return
            try:
                name = m.dec[(cell[0], cell[1] >> 24 & 255)][0]
            except (KeyError, TypeError):
                name = '?'
            kind = self.dk.get(name, name)
            yield j, k, name, kind, shape(st, kind, cell) if cell else None, st, m
            try:
                m.step()
            except pimf.Unreached as e:
                self.stop = (j, k, name, str(e))
                return
            j += 1


# -- the held words from a model pre-state ------------------------------------

FW = [None]


def unpoison(v):
    if isinstance(v, str) and v.startswith('POISON:'):
        return PU.STALE if v == ST.STALE else PU._Poison(v[7:])
    return v


POISON_W1F = [False]        # injection 'poison_live'
NPC_RULE = [True]           # injection 'npc_fallthrough'


def held_pu(st, pc):
    """a fresh PU holding the model's state, dead parts poisoned"""
    if FW[0] is None:
        FW[0] = PU.PU().fw
    p = PU.PU(fw=FW[0])
    p.mem = dict(st.mem)
    p.r = {k: unpoison(v) for k, v in st.r.items()}
    p.an = {k: unpoison(v) for k, v in st.an.items()}
    p.w = {k: PU.STALE for k in range(0x1f)}
    p.w[0x1f] = PU.STALE if POISON_W1F[0] else unpoison(st.w1f)
    for k in list(p.wr):
        p.wr[k] = PU.STALE
    p.sreg = {'istr': unpoison(st.istr)}
    p.flags = dict(st.flags)
    p.ir, p.pc = st.mem[pc], pc
    p.r[ST.R_PC] = (ST.COD, (pc + 1) & ST.M32)
    return p


def held_npc(p, pc):
    r04 = p.r.get(ST.R_PC)
    if not NPC_RULE[0] or r04 == (ST.COD, (pc + 1) & ST.M32):
        return (pc + 1) & ST.M32
    if PU.is_stale(r04):
        return r04
    if U2.END_WORD_R04 is not None and U2.end_word_wrote_r04(p):
        return (r04[1] - U2.END_WORD_R04) & ST.M32
    return r04[1]


def plain(v):
    return RU.plain(v)


# {base name: fn(p, st)} run after the S-stage set-up, before the held
# words: the candidate readings of an open field (--fields), never set in
# a plain run
HELD_HOOKS = {}


def held_run(st, name):
    """run the held words from st (pimf's pre-state, before its step):
    -> (p, words, stop)"""
    pc = st.npc
    p = held_pu(st, pc)
    stop = None
    words = 0
    base = SU.base(name)
    try:
        dname = SU.decode(p)
        start = SU.setup(p, dname)
        if base in HELD_HOOKS:
            HELD_HOOKS[base](p, st)
        words = p.run(start, limit=U3.STEP_LIMIT.get(base, 2000))
        if POISON_W1F[0] and PU.is_stale(p.w.get(0x1f)):
            p.w[0x1f] = unpoison(st.w1f)    # the injection: only a READ of W1f shows
    except (PU.Unmodelled, KeyError) as e:
        stop = 'ref/pu STOP %s' % e
    return p, pc, words, stop


def compare(st, p, pc):
    """pimf's post-state st against the held words' PU p"""
    diffs = []
    for part in ('r', 'an'):
        a, b = getattr(st, part), getattr(p, part)
        for key in sorted(set(a) | set(b)):
            if a.get(key) != plain(b.get(key)):
                diffs.append('%s %x pimf %s, held %s' % (part, key, ST.fmt(a.get(key)),
                                                         ST.fmt(plain(b.get(key)))))
    if st.mem != p.mem:
        # the cells whose raw values differ (pu.changed_cells' candidates);
        # plain() changes only a ref/pu poison object, which pimf's state
        # never holds (state.py keeps 'POISON:' strings), so a cell whose
        # raw values agree agrees after plain() too (F4's profile)
        for key in PU.changed_cells(st.mem, p.mem):
            if st.mem.get(key) != plain(p.mem.get(key)):
                diffs.append('mem %08x pimf %s, held %s' % (key, ST.fmt(st.mem.get(key)),
                                                            ST.fmt(plain(p.mem.get(key)))))
    for what, a, b in (('w1f', st.w1f, plain(p.w.get(0x1f))), ('istr', st.istr, plain(p.sreg.get('istr')))):
        if a != b:
            diffs.append('%s pimf %s, held %s' % (what, ST.fmt(a), ST.fmt(b)))
    for f in ST.FLAGS:
        if st.flags.get(f) != p.flags.get(f):
            diffs.append('flag %s pimf %s, held %s' % (f, st.flags.get(f), p.flags.get(f)))
    hn = held_npc(p, pc)
    if hn != st.npc:
        diffs.append('next pc pimf %08x, held %s' % (st.npc, '%08x' % hn if isinstance(hn, int)
                                                       else ST.fmt(plain(hn))))
    return diffs


# -- the drivers -----------------------------------------------------------------

def spread(lst, n):
    if n >= len(lst):
        return list(lst)
    if n == 1:
        return [lst[0]]
    return sorted({lst[round(i * (len(lst) - 1) / (n - 1))] for i in range(n)})


def occurrences(strict=False):
    """one model run, no checks -> (occ {(kind, model key): [j]}, j2key [(kind,
    model key)], k2j {k: j}, the run)"""
    mr = ModelRun(strict)
    occ, j2key, k2j = {}, [], {}
    for j, k, name, kind, sh, st, m in mr.boundaries():
        mr.apply_inputs(k, st)
        if k in mr.inputs:
            sh = shape(st, kind, st.mem[st.npc])
        key = (kind, census_key(sh, True))
        occ.setdefault(key, []).append(j)
        j2key.append(key)
        k2j[k] = j
    return occ, j2key, k2j, mr


def run_samples(picks, strict=False, verbose=False):
    """picks: set of j; -> [(j, k, name, kind, shape, diffs, words)], the run.
    The held words run at the pick's yield (the model's pre-state); the
    model then steps, and the next yield's state is its post-state."""
    mr = ModelRun(strict)
    out = []
    last = max(picks) if picks else -1
    pend = None

    def close(pend, st):
        j, k, name, kind, sh, p, pc, words, stop = pend
        diffs = [stop] if stop else compare(st, p, pc)
        out.append((j, k, name, kind, sh, diffs, words))
        if verbose:
            print('%-4s %4s %-26s %-34s %4d words%s' % ('ok' if not diffs else 'DIFF', k, name,
                                                         ','.join(sh), words,
                                                         ': ' + '; '.join(diffs[:4]) if diffs else ''))

    st_last = None
    for j, k, name, kind, sh, st, m in mr.boundaries():
        st_last = st
        if pend:
            close(pend, st)
            pend = None
        if j > last:
            break
        mr.apply_inputs(k, st)
        if k in mr.inputs:
            sh = shape(st, kind, st.mem[st.npc])
        if j in picks:
            CUR_J[0] = j
            pend = (j, k, name, kind, sh) + held_run(st, name)
    if pend and mr.stop and mr.stop[0] > pend[0]:
        # the model stepped the pick and stopped before the next boundary
        # (no instruction cell there): its state, stepped in place, is the
        # post-state
        close(pend, st_last)
    elif pend:                  # the model stopped on the pick itself
        j, k, name, kind, sh, p, pc, words, stop = pend
        out.append((j, k, name, kind, sh, ['pimf STOP %s' % mr.stop[3]] + ([stop] if stop else []), words))
    return out, mr


def want_key(shp):
    """a SHAPE argument: 'TX,TY,DTY' (census_key's fields) or the census's
    four 'TX,DTX,TY,DTY'"""
    f = tuple(shp.split(','))
    return census_key(f) if len(f) == 4 else tuple(blind(t) for t in f)


def plan(kind, shp, n, fk, occ, j2key, k2j, skipped):
    """The sample rows.  A census row (kind, shape, first index f < REACH_STOP)
    is sampled AT f (the census sample point: the model's pre-state at u3e's
    step f) and at N - 1 more of the model's occurrences of the shape the
    model has there.  The census shape is pimm.py's registers', the model's
    the firmware's (they differ where pimm.py keeps a reference the firmware
    has dereferenced, the READ_DEREF / PMV_DEREF projections of u3_goals);
    both are printed.  Model shapes no census row lands on are sampled N
    times as MODEL-ONLY rows.  Census rows at or after REACH_STOP are
    UNREACHED."""
    rows, used = [], set()
    merged = {}
    for kd, sh, count, first, nsh in form_shapes():
        if kind != 'all' and kd != kind or kind == 'all' and kd not in fk:
            continue
        if sh is not None and shp != 'all' and census_key(sh) != want_key(shp):
            continue
        if sh is not None and first >= ORDER_SPLIT:
            ck = (kd, census_key(sh))
            if ck in merged:        # the key sampled already (an earlier census row): counts summed
                merged[ck]['count'] += count
                continue
            if ck in occ:
                # plan decision 4: by kind + shape in the model's own run
                row = dict(kind=kd, census=ck[1], first=first, count=count, nsh=1, model=ck[1],
                           status='RUN', by_shape=True, js=spread(occ[ck], n), nocc=len(occ[ck]))
                merged[ck] = row
                used.add(ck)
                rows.append(row)
                continue
        if sh is None or first >= ORDER_SPLIT:
            rows.append(dict(kind=kd, census=None if sh is None else census_key(sh), first=first,
                             count=count, nsh=nsh, status='UNREACHED', js=[]))
            continue
        ck = (kd, census_key(sh))
        if ck in merged:        # MRB-blind: one row per key, the counts summed
            merged[ck]['count'] += count
            continue
        row = dict(kind=kd, census=ck[1], first=first, count=count, nsh=1, js=[], model=None)
        merged[ck] = row
        rows.append(row)
        j0 = k2j.get(first)
        if j0 is None:
            row['status'] = 'NOT-RUN'
            row['why'] = ('u3e skips it (pimm.py only: the firmware failed the guard to the alternative,'
                          ' guard_to_alt, declared)' if first in skipped else 'the model never runs k %d' % first)
            continue
        mk = j2key[j0]
        if mk[0] != kd:
            row['status'] = 'NOT-RUN'
            row['why'] = 'the model runs %s at k %d' % (mk[0], first)
            continue
        used.add(mk)
        row['status'] = 'RUN'
        row['model'] = mk[1]
        rest = [j for j in occ[mk] if j != j0]
        row['js'] = [j0] + spread(rest, n - 1) if n > 1 else [j0]
        row['nocc'] = len(occ[mk])
    for mk, js in sorted(occ.items(), key=lambda kv: kv[1][0]):
        if mk in used or (kind != 'all' and mk[0] != kind) or (kind == 'all' and mk[0] not in fk):
            continue
        if shp != 'all' and mk[1] != want_key(shp):
            continue
        rows.append(dict(kind=mk[0], census=None, first=None, count=None, nsh=0, status='MODEL-ONLY',
                         model=mk[1], js=spread(js, n), nocc=len(js)))
    return rows


def check_rows(rows, verbose=False):
    picks = set(j for r in rows for j in r['js'])
    out, mr = run_samples(picks, verbose=verbose)
    byj = {o[0]: o for o in out}
    for r in rows:
        r['ok'] = sum(1 for j in r['js'] if j in byj and not byj[j][5])
        bad = [byj[j] for j in r['js'] if j in byj and byj[j][5]]
        r['bad'] = bad and (bad[0][1], bad[0][5][0])
    return out, mr


def row_line(r):
    c = ','.join(r['census']) if r.get('census') else '(%d later shapes)' % r['nsh'] \
        if r['status'] == 'UNREACHED' else '-'
    if r['status'] == 'UNREACHED':
        return 'UNREACHED  %-28s census %-22s %11d instructions, census first %d' \
            % (r['kind'], c, r['count'], r['first'])
    if r['status'] == 'NOT-RUN':
        return 'NOT-RUN    %-28s census %-22s at k %d: %s' % (r['kind'], c, r['first'], r['why'])
    tag = 'ok' if not r['bad'] else 'DIFF'
    where = 'census first %d (count %d)%s' % (r['first'], r['count'], ', by kind + shape (past %d)'
                                             % ORDER_SPLIT if r.get('by_shape') else '') \
        if r['first'] is not None else 'MODEL-ONLY'
    return '%-10s %-28s census %-22s model %-22s %d/%d equal, %s, model occurrences %d%s' \
        % (tag, r['kind'], c, ','.join(r['model']), r['ok'], len(r['js']), where, r['nocc'],
           '; first at k %s: %s' % r['bad'] if r['bad'] else '')


def form_kind_set():
    _, rows = census_kinds()
    return {k for k, first, cnt, form in rows if form}


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        apply_injection(name)
    if '--calibrate' in argv:
        return calibrate('--strict' in argv)
    if '--p1142' in argv:
        return 0 if p1142()[0] else 1
    if '--fields' in argv:
        psc_fields()
        return 0
    if '--table' in argv:
        cnt = table(int(args[0]) if args else 3)
        return 1 if cnt['kinds_bad'] else 0
    if '--suite' in argv:
        return suite()
    if '--strict' in argv:
        return calibrate(True)
    if not args:
        print(__doc__)
        return 2
    kind = args[0]
    shp = args[1] if len(args) > 1 else 'all'
    n = int(args[2]) if len(args) > 2 else 3
    cnt = table(n, kind=kind, shp=shp, verbose='-v' in argv)
    return 1 if cnt['kinds_bad'] else 0


def calibrate(strict):
    t0 = time.time()
    occ, j2key, k2j, mr = occurrences(strict)
    picks = set(range(len(j2key)))
    out, mr = run_samples(picks, strict)
    bad = [o for o in out if o[5]]
    for o in bad[:10]:
        print('DIFF j %d k %s %s %s: %s' % (o[0], o[1], o[2], ','.join(o[4]), '; '.join(o[5][:4])))
    print('routine_check calibrate%s: %d boundaries, %d equal, %d differ; the model stops at %s; %.1f s'
          % (' (strict)' if strict else '', len(out), len(out) - len(bad), len(bad),
             mr.stop and '%d (k %s) %s' % (mr.stop[0], mr.stop[1], mr.stop[2]), time.time() - t0))
    return 1 if bad else 0


def table(n, kind='all', shp='all', quiet=False, verbose=False):
    """kind x shape x N (see plan); -> dict of the counts"""
    t0 = time.time()
    fk = form_kind_set()
    occ, j2key, k2j, mr = occurrences()
    skipped = {k for k, _ in mr.rec['skipped']}
    rows = plan(kind, shp, n, fk, occ, j2key, k2j, skipped)
    out, mr = check_rows(rows, verbose)
    st = {s: [r for r in rows if r['status'] == s] for s in ('RUN', 'MODEL-ONLY', 'NOT-RUN', 'UNREACHED')}
    ran = st['RUN'] + st['MODEL-ONLY']
    cnt = dict(kinds=set(r['kind'] for r in ran), kinds_bad={}, samples=len(out),
               samples_ok=sum(1 for o in out if not o[5]), rows=st, seconds=time.time() - t0)
    for r in ran:
        if r['bad']:
            cnt['kinds_bad'].setdefault(r['kind'], r['bad'])
    cnt['kinds_ok'] = cnt['kinds'] - set(cnt['kinds_bad'])
    _, krows = census_kinds()
    cnt['unreached_kinds'] = [(k, first) for k, first, c, form in krows
                              if (k in fk if kind == 'all' else k == kind) and k not in cnt['kinds']]
    if not quiet:
        for r in rows:
            print(row_line(r))
        nk = len(fk) if kind == 'all' else 1
        print('routine_check %s %s N=%d: %d of %d kind(s) run, %d with every sample equal, %d with a'
              ' difference (%s); %d not reached (%s); census shapes before k %d: %d run (at their census'
              ' index, or by kind + shape past ORDER_SPLIT; %d all equal), %d not run; %d model-only shapes (%d all equal); %d census shapes'
              ' UNREACHED; %d samples (MODEL-STARTED), %d equal; %.1f s'
              % (kind, shp, n, len(cnt['kinds']), nk, len(cnt['kinds_ok']), len(cnt['kinds_bad']),
                 ', '.join('%s at k %s' % (k, v[0]) for k, v in sorted(cnt['kinds_bad'].items())) or 'none',
                 len(cnt['unreached_kinds']),
                 ', '.join('%s %d' % kf for kf in cnt['unreached_kinds']) or 'none',
                 REACH_STOP, len(st['RUN']), sum(1 for r in st['RUN'] if not r['bad']), len(st['NOT-RUN']),
                 len(st['MODEL-ONLY']), sum(1 for r in st['MODEL-ONLY'] if not r['bad']),
                 sum(r['nsh'] for r in st['UNREACHED']), cnt['samples'], cnt['samples_ok'],
                 cnt['seconds']))
    return cnt


def pre_state_at(k_want):
    """the model's pre-state (a copy) at u3e's step k_want"""
    mr = ModelRun()
    for j, k, name, kind, sh, st, m in mr.boundaries():
        mr.apply_inputs(k, st)
        if k == k_want:
            c = st.copy()
            c.npc = st.npc
            return c, name
    raise SystemExit('routine_check: the model does not reach k %d (stops at %s)' % (k_want, mr.stop))


def run_held(pre, name, limit=4000):
    """the held words from a copy of pre -> (stop or None, words, path, p)"""
    p = held_pu(pre, pre.npc)
    try:
        w = p.run(SU.setup(p, SU.decode(p)), limit=limit)
        stop = None
    except (PU.Unmodelled, KeyError) as e:
        stop, w = str(e), getattr(e, 'words', len(p.trace))
    return stop, w, [u for u, _ in p.trace], p


# enqueue_goal_with_priority, k 1142 (F3 family (C), 2026-12-05; F2 named it
# as an open field).  The two questions F2 left open, each run on the held
# words from the model's pre-state at k 1142 and compared with pimf's own
# step (ref/pu/readme/routine_check.md "enqueue_goal_with_priority"):
#   the S-stage MDR1 (entry 4c5c; nano-code OS1F 2, ODSF 0, EMO1 5):
#     'label' = setup FORMS 'label_mdr1' (the label in MDR1, R15 in MDR2);
#     'x'     = MDR1 := A[x], the priority (setup.LABEL_MDR1_X)
#   4c5f's YR := S2 select d, WRBF set, EM1 19 / EM3 1:
#     'EM3'   = the immediate EM3 (pu.RULES['s2_imm_wrbf'], rassy sc2f/8 arm d)
#     'R19'   = R(10 | EM1) read past f (F2's first candidate)
#     'W0d'   = the select's number (F2's second candidate; W0d is dead, STALE)
# OBSERVED: see P1142_PIN and ref/pu/readme/routine_check.md.
P1142_K = 1142
P1142_MDR1 = [('label', False), ('x', True)]
P1142_YR = [('EM3', None), ('R19', ('R', 0x19)), ('W0d', ('W', 0x0d))]
P1142_PIN = {('label', 'EM3'): 'equal'}     # every other pair: unequal (diffs or a stop)


def p1142(verbose=False, quiet=False):
    import pimf as PF
    pre, name = pre_state_at(P1142_K)
    x = pre.mem[pre.npc][1] >> 16 & 255
    st = pre.copy()
    st.npc = pre.npc
    PF.Machine(st, pre.npc).step()
    lines = ['p1142 %s at k %d (MODEL-STARTED; pc %08x, x %02x, A[x] %s, R12 %s): the held words'
             ' against pimf\'s step' % (name, P1142_K, pre.npc, x, ST.fmt(pre.an.get(x)),
                                          ST.fmt(pre.r.get(0x12)))]
    res = {}
    orig, ox = PU.PU.sel_name, SU.LABEL_MDR1_X
    save = PU.RULES['s2_imm_wrbf']
    try:
        for mn, mx in P1142_MDR1:
            for yn, reg in P1142_YR:
                SU.LABEL_MDR1_X = mx

                def sel_name(self, xw, sel, _reg=reg):
                    if _reg and self._upc == 0x4c5f and sel == 0xd and PU.bit(xw, PU.mekbn.WRB_BIT):
                        return _reg
                    return orig(self, xw, sel)
                PU.PU.sel_name = sel_name
                PU.RULES['s2_imm_wrbf'] = reg is None
                p, pc, words, stop = held_run(pre, name)
                d = [] if stop else compare(st, p, pc)
                res[(mn, yn)] = 'equal' if not stop and not d else 'unequal'
                lines.append('  MDR1 %-5s YR %-3s: %d words, %s' % (
                    mn, yn, words, stop or ('equal' if not d else '%d differences: %s'
                                            % (len(d), '; '.join(d[:3])))))
    finally:
        PU.PU.sel_name, SU.LABEL_MDR1_X = orig, ox
        PU.RULES['s2_imm_wrbf'] = save
    pinned = len(res) == 6 and all(v == P1142_PIN.get(k, 'unequal') for k, v in res.items())
    lines.append('p1142 enqueue_goal_with_priority: of the S-stage MDR1 readings (label, A[x]) and 4c5f\'s'
                 ' YR (EM3, R19, W0d) only %s equal to pimf: %s'
                 % (', '.join('%s + %s' % k for k, v in sorted(res.items()) if v == 'equal') or 'none',
                    'pinned' if pinned else 'NOT AS PINNED'))
    if not quiet:
        print('\n'.join(lines))
    return pinned, lines


# put_structured_constant's open field (31db): its entry word's JMPF 1
# 'end?' tests a COND no word of the instruction formed and setup.FORMS
# 'label_cell' does not give.  ref/pu's continuous u3e run passes the
# previous instruction's COND across the boundary (False at all 5 u3e
# occurrences: scratch probe on U3.run, the conds formed 2-5 cycles before
# 31db by the previous instruction's words), which state.py's NOT STATE
# list (COND never outlives a word) and live_u3e.py's poison probe (COND
# not poisoned) both miss.  The candidate readings, run in-process on every
# model occurrence by --fields:
#   carried  the previous instruction's last COND (its held words run cold
#            from the model's pre-state one step earlier)
#   s_tag    the S stage's ODPF 4 tag test: COND := the fetched cell's tag
#            (MDR1, the label cell) == the entry's immediate 05 (LISTx),
#            MRB-blind (INFERENCE: ODPF 4 and the immediate are in the
#            nano-code, setup.py's comment at 'put_structured_constant')
PSC = 'put_structured_constant'


def psc_fields(quiet=False):
    import mekbn
    occ, j2key, k2j, mr0 = occurrences()
    psc = [j for j, (kd, _) in enumerate(j2key) if kd == PSC]
    prev = {j - 1 for j in psc}
    carry = {}
    mr = ModelRun()
    for j, k, name, kind, sh, st, m in mr.boundaries():
        mr.apply_inputs(k, st)
        if j in prev:
            p, pc, w, stop = held_run(st, name)
            carry[j + 1] = None if stop else p.cond
        if j >= max(psc):
            break
    imm = [e[2] for nm, e in FW_entries().items() if SU.base(nm) == PSC][0]

    def carried(p, st):
        c = carry.get(CUR_J[0])
        if c is not None:
            p.cond, p.cond_cycle = c, 'S'

    def s_tag(p, st):
        d = p.wr.get(mekbn.MDR1)
        if d is not None and not PU.is_stale(d) and not PU.is_poison(d):
            p.cond, p.cond_cycle = (d[0] & ~1) == (imm & ~1), 'S'
    res = {}
    for reading, fn in (('carried', carried), ('s_tag', s_tag)):
        HELD_HOOKS[PSC] = fn
        try:
            out, _ = run_samples(set(psc))
        finally:
            HELD_HOOKS.pop(PSC, None)
        res[reading] = (sum(1 for o in out if not o[5]), len(out),
                        [(o[1], o[5][0]) for o in out if o[5]][:2])
    lines = ['%s 31db (immediate %02x): %d model occurrences (k %s); carried CONDs %s (the first has no'
             ' previous instruction in the model: the held boot\'s last COND is not model state)'
             % (PSC, imm, len(psc), ', '.join(str(mr0.ks[j]) for j in psc),
                ', '.join(str(carry.get(j)) for j in psc))]
    for r, (ok, n, bad) in res.items():
        lines.append('  reading %-7s %d/%d equal%s' % (r, ok, n, '; differ at %s' % bad if bad else ''))
    if not quiet:
        print('\n'.join(lines))
    return res, lines


def FW_entries():
    if FW[0] is None:
        FW[0] = PU.PU().fw
    return FW[0].kl1_entries()


# -- injections and the suite ----------------------------------------------------

def _inj_single_ref():
    pimf.INJECTED.add('single_ref')


def _inj_label_odsf():
    SU.LABEL_ODSF_MAR = {1: 'MAR2', 3: 'MAR1'}


def _inj_npc():
    NPC_RULE[0] = False


def _inj_poison():
    POISON_W1F[0] = True


INJECTIONS = {
    'model_single_ref': _inj_single_ref,
    'held_label_odsf': _inj_label_odsf,
    'npc_fallthrough': _inj_npc,
    'poison_live': _inj_poison,
}
# OBSERVED 2026-12-05 (--suite runs each on the suite sample, a fresh
# process state per injection, and asserts the first differing sample's
# kind and k):
INJECT = {
    'model_single_ref': (163, 'wait'),                  # R19: the model's free list one cell short
    'held_label_odsf': (32, 'enqueue_goal_external'),   # STOP 4c0d, MAR1 STALE
    'npc_fallthrough': (34, 'execute_external'),        # next pc: the first branch run
    'poison_live': (165, 'new_vector'),                # STOP 1ee9: the page loop reads W1f
}


def apply_injection(name):
    if name not in INJECTIONS:
        raise SystemExit('no injection %s (%s)' % (name, ', '.join(INJECTIONS)))
    INJECTIONS[name]()


def clear_injections():
    pimf.INJECTED.clear()
    SU.LABEL_ODSF_MAR = dict(_LABEL_ODSF_MAR)
    NPC_RULE[0] = True
    POISON_W1F[0] = False


_LABEL_ODSF_MAR = dict(SU.LABEL_ODSF_MAR)

# the suite sample: every reached form kind's census shapes at their census
# index (N = 1) and the model-only shapes once; pinned counts
SUITE_N = 1
PSC_PIN = {'carried': (4, 5), 's_tag': (5, 5)}
STRICT_PIN = (1152, 1147, 1152, True)   # F3 (C) continued past 1152: to the boot pick, the model's j 1151 = u3e's 1153 equal, stop at cell 202; (1151, 1145, 1150) at F3 (C) continued: through the slit switch, the model's j 1150 = u3e's 1152; (1145, 1139, 1144) at F3 (C), (1137, 1131, 1136) at F1 close, (357, 351, 356) before
STRICT_MERGER_J = 337        # u3e's k 339 (k 177 and 181 are skipped steps)
# F1 close (2026-12-05): 11 model-only shapes, 278 samples, 275 equal (12, 279, 276 on the
# old trajectory: the merger's copying arm after 339)
# F3 (C) (2026-12-05): enqueue_goal_with_priority reached and equal (66 kinds, 65 equal),
# census shapes run 269 (267: +1142 and one more below 1150), 280 samples, 277 equal
# F3 (C) continued (2026-12-05): past the slit switch, wait_atom REFo,REFo,REFo (census 1155)
# and otherwise STRGo,INTo,- (census 1156) sampled by kind + shape (ORDER_SPLIT), both equal;
# model-only + 2: proceed REFo,REFo,REFo (the proceed at cell 201, equal) and
# switch_on_non_vector at u3e 1152, the reach stop (pimf and ref/pu both stop: open)
# F3 (C) continued past 1152 (2026-12-06): switch_on_non_vector's REFo sample (u3e 1152) equal
# (setup.X_TDAR_DEREF; pimf notes the variable): 65 kinds equal, 281 samples equal
SUITE_PIN = (66, 65, ['put_structured_constant'], 271, 1, 13, 284, 281)


def first_bad(cnt):
    rows = cnt['rows']['RUN'] + cnt['rows']['MODEL-ONLY']
    # k is u3e's step: an int, or 'K.J' for a firmware-order step (F3 (C) continued)
    bad = sorted(((r['bad'][0], r['kind'], r['bad'][1]) for r in rows if r['bad']),
                 key=lambda b: (-1.0 if b[0] is None else float(b[0]), b[1]))
    return bad


def suite():
    t0 = time.time()
    good = True
    cnt = table(SUITE_N, quiet=True)
    got = (len(cnt['kinds']), len(cnt['kinds_ok']), sorted(cnt['kinds_bad']),
           len(cnt['rows']['RUN']), len(cnt['rows']['NOT-RUN']), len(cnt['rows']['MODEL-ONLY']),
           cnt['samples'], cnt['samples_ok'])
    ok = SUITE_PIN is not None and got == SUITE_PIN
    good &= ok
    print('%-4s routine_check sample N=%d: %d form kinds run, %d all equal, open: %s; census shapes run %d,'
          ' not run %d, model-only %d; %d samples, %d equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', SUITE_N, got[0], got[1], ', '.join(got[2]) or 'none', got[3], got[4],
             got[5], got[6], got[7], '' if ok else '; pinned %s' % (SUITE_PIN,)))
    base_bad = first_bad(cnt)
    for name in INJECTIONS:
        clear_injections()
        apply_injection(name)
        try:
            c = table(SUITE_N, quiet=True)
        finally:
            clear_injections()
        new = [b for b in first_bad(c) if b not in base_bad]
        got_i = new[0][:2] if new else None
        ok = INJECT.get(name) is not None and got_i == INJECT[name]
        good &= ok
        print('%-4s injection %-17s first new difference %s (pinned %s)%s'
              % ('ok' if ok else 'FAIL', name, got_i, INJECT.get(name), ': ' + new[0][2] if new else ''))
    res, lines = psc_fields(quiet=True)
    got = {r: v[:2] for r, v in res.items()}
    ok = got == PSC_PIN
    good &= ok
    print('%-4s put_structured_constant 31db, the open COND: reading carried %d/%d equal, s_tag %d/%d'
          ' (pinned %s)' % (('ok' if ok else 'FAIL',) + got['carried'] + got['s_tag'] + (PSC_PIN,)))
    occ, j2key, k2j, mr = occurrences(True)
    out, mr = run_samples(set(range(len(j2key))), True)
    bad = [(o[1] if o[1] is not None else o[0], o[2]) for o in out if o[5]]
    got = (len(out), len(out) - len(bad), mr.stop and mr.stop[0],
           out[STRICT_MERGER_J][2] == 'get_value' and out[STRICT_MERGER_J][5] == [])
    ok = got == STRICT_PIN
    good &= ok
    print('%-4s --strict (the model with no harness input): %d boundaries, %d equal, the model stops at %s;'
          ' u3e\'s 339 get_value (the merger; the model\'s j 337) equal from the model\'s own pre-state:'
          ' %s (pinned %s)'
          % (('ok' if ok else 'FAIL',) + got + (STRICT_PIN,)))
    pinned, lines = p1142(quiet=True)
    good &= pinned
    print('%-4s %s' % ('ok' if pinned else 'FAIL', lines[-1]))
    print('routine_check suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
