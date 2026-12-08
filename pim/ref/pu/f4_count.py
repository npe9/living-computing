#!/usr/bin/env python3
"""F4 of docs/pu_fast_plan.md: the counted run.  The held KL1 microcode
(ref/pu) runs the IPL from the held boot onward on the real ipl:boot0
route (owner decision 5, 2026-12-08), its state CARRIED from one
instruction to the next (never re-seeded: not MODEL-STARTED), and is
compared at every routine boundary with the firmware-level model pimf,
which drives the order (decision 4).

    python3 ref/pu/f4_count.py [-v] [N]     the run, pinned (F4_PINNED); N = an instruction limit
    python3 ref/pu/f4_count.py --inject NAME
    python3 ref/pu/f4_count.py --injections
    python3 ref/pu/f4_count.py --boot              from stadr's ipl:boot/0 (F4_BOOT_PINNED)
    python3 ref/pu/f4_count.py --census [N]        the kinds in pimm.py's first N on this route
                                                   without a set-up form or a pimf routine
    python3 ref/pu/f4_count.py --stop-form-none    the held words at the stop with FORMS
                                                   (None, None) (an OURS probe, not pinned)
    python3 ref/pu/f4_count.py --bench [N]         u3e_ipl's two runs: CPU, instructions/s,
                                                   the engine's words/s (best of N)

THE START (labels as pim/tools/agent_rules.md).
  HELD          the CSP-built start and START, exactly u3e's ("Follow
                firmware", START 209f-20c0 whole): u3_goals.run(prog='ipl')
                up to its first S-stage set-up, the PU taken there whole
                (COND, W, MAR/MDR, the flags, the free lists), not a copy
                of the recorded parts.
  OURS          the bench goal removed: pimm.py's cells of load/4's goal
                (e0100000.., u3e_ipl.PIMM_HEAP) dropped, A0-A15 := {INT, 0}
                (pimm.py's unused registers), and the first instruction
                ipl:boot0/0's code (cell 7833).  The held stadr names
                ipl:boot/0 (e0001e81), whose body makes a shoen executing
                boot0; who turns stadr into pc (cell 200,
                execute_first_predicate) is not held (u3e.md "cell 202").
                boot/0 is BOOT0_ENTRY's alternative (--boot): it stops at
                its 4th instruction (predicate_to_code on module#ipl, a
                REFx to the image's cell e0004779 -> e0001824, a chain of
                two the model does not take; F4_BOOT_PINNED).  ref_scsi.boot
                and u3e_atom.order start boot0's body the same way.
THE STEP.  For each instruction at pimf's next pc:
  1. pimf (ref/pimf) steps from its own state;
  2. ref/pu runs the same cell: R04 := {COD, pc + 1} (the A stage, as
     every harness), setup.decode / setup.setup (the S stage), the held
     words from the decode entry to the end;
  3. COMPARED: the R file and the A file whole, the cells either side
     wrote this step (pimf's log, ref/pu's commit writes) - the
     written-cells compare, cheap at any heap size - W1f, istr, the
     state.FLAGS, and the next pc (routine_check.held_npc's rule).  The
     whole memory is compared once more at the end (pu.changed_cells).
  No harness write between instructions, no projection, no masked field.
ORDER ORACLE.  pimf is the order (plan decision 4).  pimm.py runs the
same held ipl:boot0/0 with the device attached (u3e_atom.order's
set-up); its cell sequence is compared with pimf's, and the first
difference is reported (not a stop: pimm.py drops priority and its
suspension order is its own).  This keeps pimf's order from being only
what pimf decided (the routines added for F4 are checked by the held
words, and their order by pimm.py).
WHAT IT DOES NOT DO.  The device: a SCSI command that waits on the FEP
is past the stop (scsi_command's answer arrives through the 1a0 mailbox,
not modelled).  The atom supply past u3e 475 (decision 5): the held
boot0 order runs the first new_atom at pimm.py's 61255
(u3e_atom.ORDER_PINNED); this run stops long before it (F4_PINNED).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimf'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'asm'))
import u3e_ipl  # noqa: E402  (the pinned u3e configuration)
import u3_goals as U3  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import routine_check as RC  # noqa: E402
import record_u3e as RU  # noqa: E402
import pimf  # noqa: E402
import state as ST  # noqa: E402
import pimm  # noqa: E402

BENCH_HEAP = (0xe0000000 + u3e_ipl.PIMM_HEAP[0], 0xe0000000 + 2 * u3e_ipl.PIMM_HEAP[0])
BOOT0_ENTRY = ('ipl', 'boot0/0')          # OURS (see THE START)
BOOT_ENTRY = ('ipl', 'boot/0')            # stadr's predicate (--boot)
LIMIT = 200000                            # instructions (the pinned run stops well before)
ORDER_N = 62000                           # pimm.py's instructions for the order compare

# The pinned run (2026-12-08): instructions matched, held words, distinct
# routines (kind names) matched, the stop (who, instruction index, pc,
# kind), the first order difference with pimm.py (index or None).
F4_PINNED = {'matched': 71, 'words': 756, 'kinds': 22, 'order_diff': None, 'end_diff': 0,
             'stop': ('pimf', 71, 'e0002372', 'string_operation')}
F4_BOOT_PINNED = {'matched': 3, 'words': 4, 'kinds': 3, 'order_diff': None, 'end_diff': 0,
                  'stop': ('pimf', 3, 'e0001e84', 'predicate_to_code')}
# --injections: each run in its own process; the summary fields it must
# show (OBSERVED 2026-12-08)
INJECT = {
    # the F4 readings (apply_f4): each left out stops the held words at 51
    'f4_shift_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string')},
    'f4_prior_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string')},
    'f4_jr_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string')},
    'f4_multiway_off': {'matched': 51, 'stop': ('ref/pu', 51, 'e0002358', 'new_string')},
    # a WRONG VALUE: jr + 1 takes R1b's 16-cell record
    'f4_jr_plus1': {'matched': 51, 'stop': ('DIFF', 51, 'e0002358', 'new_string')},
    # pimf's side of it
    'pimf_big_off': {'matched': 51, 'stop': ('pimf', 51, 'e0002358', 'new_string')},
    'pimf_big_r1f': {'matched': 51, 'stop': ('DIFF', 51, 'e0002358', 'new_string')},
    # the harness: the written-cells compare, the end compare, the order
    'set_integer_plus1': {'matched': 23, 'stop': ('DIFF', 23, 'e0001eb0', 'set_integer'),
                          'end_diff': 1},
    'no_written_cells': {'matched': 71, 'end_diff': 6},
    'order_skip': {'matched': 71, 'order_diff': 0},
}


class _Got(Exception):
    pass


FAMILIES = [True]       # --no-families: pu.py's pinned decisions only


def apply_families():
    """the F3 families' set-up forms and word-scoped readings (SYNTHETIC
    in their own runs, ref/pu/readme/family_*.md), applied as each
    family's runner applies them.  On this run they are met at REACHED
    shapes, and each instruction they carry is still compared with pimf.
    Order: synth_data's set-up wrapper captured SU.setup at import, so it
    is re-pointed at the chain the others built before apply_famg."""
    import synth_check as SC
    import synth_shoen as SH
    import synth_scsi as SS
    import synth_code as SCo
    import synth_float as SF
    import synth_data as SD
    SC.apply_famb2()
    SC.apply_fama3()
    keep = SC.apply_fama3       # apply_famh re-applies fama3, which chains
    SC.apply_fama3 = lambda: None   # set-up wrappers: a second call loops
    try:
        SH.apply_famh()
    finally:
        SC.apply_fama3 = keep
    SS.apply_famd2()
    SS.apply_famd3()
    SCo.apply_fame()
    SF.apply_famf()
    SD._SETUP = SU.setup
    SD.apply_famg()
    apply_f4()


# F4's own readings (word-scoped, INFERENCE, each the reading family (B)
# made of the twin word at 1f0c / 1f0d / 1ea0 / 2525; ref/pu/readme/f4.md
# "new_string past 7 cells"), met on the run's own new_string of 17 cells
# (instruction 51, ipl's make_boot_info0):
#   1f07 'XR <- as1_3 shift_left YR'   shift_left (GSET_SHIFT_WORDS, rassy
#        name HELD-SOURCE), the cell count into the size-class key;
#   1f08 'alu <- prior(XR)'            prior = the leading zeros
#        (PRIOR_WORDS, the Am29332 PRIORITIZE, as 2525);
#   1f09 'R0e <- 0' (DSTF e, EM1 10)   jr := the previous word's ALU result
#        (SPECIAL_DST_WORDS, as 1f0c);
#   1f0a 'jump 1e38' (JMPF 1, EM3 d)  base(goto(jr), 1e38) = 1e38 | jr
#        (MULTIWAY_JR_WORDS, as 1f0d).
# The 17-cell record goes 1e3b -> 3356-3363: the head (10 : 0a), popped.
F4_SHIFT_WORDS = {0x1f07}
F4_PRIOR_WORDS = {0x1f08}
F4_JR_WORDS = {0x1f09}
F4_MULTIWAY_WORDS = {0x1f0a}
F4_OFF = set()          # injections: the reading left out


def apply_f4():
    for name, words, tgt in (('shift', F4_SHIFT_WORDS, PU.GSET_SHIFT_WORDS),
                             ('prior', F4_PRIOR_WORDS, PU.PRIOR_WORDS),
                             ('jr', F4_JR_WORDS, PU.SPECIAL_DST_WORDS),
                             ('multiway', F4_MULTIWAY_WORDS, PU.MULTIWAY_JR_WORDS)):
        if name not in F4_OFF:
            tgt.update(words)


def start_pu():
    """ref/pu's PU after the held boot, as u3e_ipl's pinned run makes it"""
    got = {}
    orig = SU.setup

    def grab(pu, name):
        got['p'] = pu
        raise _Got()
    import contextlib
    import io
    SU.setup = grab
    U3.PARAM_OURS[u3e_ipl.VECTOR_LIMIT_N] = u3e_ipl.VECTOR_LIMIT[0]
    for k, v in zip(u3e_ipl.ATOM_SUPPLY_N, u3e_ipl.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            U3.run(False, prog='ipl')
    except _Got:
        pass
    finally:
        SU.setup = orig
        U3.PARAM_OURS.pop(u3e_ipl.VECTOR_LIMIT_N, None)
        for k in u3e_ipl.ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
    if 'p' not in got:
        raise SystemExit('f4_count: u3e\'s boot did not reach its first set-up')
    return got['p']


def entry_address(pred):
    im = pimm.kbndis.Image()
    return 0xe0000000 + pimm.predicate(im, *pred)


def start(pred):
    """-> (p, m): ref/pu's PU and pimf's Machine, the same state, at pred's code"""
    p = start_pu()          # the boot on pu.py's own decisions, as u3e's
    if FAMILIES[0]:
        apply_families()
    for a in [a for a in p.mem if BENCH_HEAP[0] <= a < BENCH_HEAP[1]]:
        del p.mem[a]
    for k in list(p.an):
        p.an[k] = (pimm.INT, 0)
    del p.trace[:]
    del p.cycles[:]
    del p.writes[:]
    pc = entry_address(pred)
    st = ST.State(r={k: RU.plain(v) for k, v in p.r.items()}, an=dict(p.an), mem=dict(p.mem),
                  w1f=RU.plain(p.w.get(0x1f)), istr=RU.plain(p.sreg.get('istr')),
                  flags=dict(p.flags))
    return p, pimf.Machine(st, pc)


def pimm_order(n=ORDER_N):
    """pimm.py on held ipl:boot0/0, the device attached as u3e_atom.order
    attaches it -> the first n instruction addresses (firmware form)"""
    import u3e_atom
    holder = {}
    base = pimm.Machine

    class M(base):
        def __init__(self, *a, **k):
            base.__init__(self, *a, **k)
            holder['m'] = self
    keep = u3e_atom.ORDER_LIMIT
    pimm.Machine = M
    u3e_atom.ORDER_LIMIT = n
    try:
        u3e_atom.order()
    finally:
        pimm.Machine = base
        u3e_atom.ORDER_LIMIT = keep
    m = holder['m']
    _LAST_PIMM[0] = m
    return [0xe0000000 + pc for pc in list(m.tr)[:n]]


_LAST_PIMM = [None]


def compare_step(m, p, pc):
    """pimf's post-state against ref/pu's, on the written cells"""
    st = m.s
    plain = RU.plain
    diffs = []
    for part in ('r', 'an'):
        a, b = getattr(st, part), getattr(p, part)
        for key in sorted(set(a) | set(b)):
            if a.get(key) != plain(b.get(key)):
                diffs.append('%s %x pimf %s, held %s' % (part, key, ST.fmt(a.get(key)),
                                                         ST.fmt(plain(b.get(key)))))
    cells = set(m.log['mem']) | {a for _u, a, _d in p.writes}
    for key in sorted(cells):
        if st.mem.get(key) != plain(p.mem.get(key)):
            diffs.append('mem %08x pimf %s, held %s' % (key, ST.fmt(st.mem.get(key)),
                                                        ST.fmt(plain(p.mem.get(key)))))
    for what, a, b in (('w1f', st.w1f, plain(p.w.get(0x1f))),
                       ('istr', st.istr, plain(p.sreg.get('istr')))):
        if a != b:
            diffs.append('%s pimf %s, held %s' % (what, ST.fmt(a), ST.fmt(b)))
    for f in ST.FLAGS:
        if st.flags.get(f) != p.flags.get(f):
            diffs.append('flag %s pimf %s, held %s' % (f, st.flags.get(f), p.flags.get(f)))
    hn = RC.held_npc(p, pc)
    if hn != st.npc:
        diffs.append('next pc pimf %08x, held %s' % (st.npc, '%08x' % hn if isinstance(hn, int)
                                                       else ST.fmt(plain(hn))))
    return diffs


STOP_FORM_NONE = [False]    # --stop-form-none: the probe below with FORMS (None, None) (OURS)


def held_alone(p, pc):
    """the held words on the instruction the model stops at (not compared):
    -> 'N words' or 'STOP reason'"""
    p.ir, p.pc = p.mem.get(pc), pc
    if STOP_FORM_NONE[0]:
        try:
            SU.FORMS.setdefault(SU.base(SU.decode(p)), (None, None))
        except KeyError:
            pass
    p.r[ST.R_PC] = (ST.COD, (pc + 1) & ST.M32)
    try:
        dname = SU.decode(p)
        return '%d words' % p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 2000))
    except (PU.Unmodelled, KeyError) as e:
        return 'STOP %s' % e


def run(pred=BOOT0_ENTRY, limit=LIMIT, verbose=False, order=True):
    t0 = time.time()
    p, m = start(pred)
    out = dict(matched=0, words=0, kinds={}, stop=None, order_diff=None, pcs=[])
    while out['matched'] < limit:
        pc = m.npc
        n = out['matched']
        cell = m.s.mem.get(pc)
        try:
            name = m.step()
        except pimf.Unreached as e:
            out['stop'] = ('pimf', n, pc, m.dec.get((cell[0], cell[1] >> 24 & 255), ('?',))[0]
                           if cell else '?', str(e))
            out['stop_pc'] = pc
            break
        p.ir, p.pc = p.mem.get(pc), pc
        p.r[ST.R_PC] = (ST.COD, (pc + 1) & ST.M32)
        try:
            dname = SU.decode(p)
            w = p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 2000))
        except (PU.Unmodelled, KeyError) as e:
            out['stop'] = ('ref/pu', n, pc, name, str(e))
            break
        diffs = compare_step(m, p, pc)
        if diffs:
            out['stop'] = ('DIFF', n, pc, name, '; '.join(diffs[:6]))
            break
        out['matched'] += 1
        out['words'] += w
        out['kinds'][name] = out['kinds'].get(name, 0) + 1
        out['pcs'].append(pc)
        if verbose:
            print('ok   %6d %08x %-28s %4d words' % (n, pc, name, w))
        # the run's logs grow without bound: only this step's are read
        del p.trace[:]
        del p.cycles[:]
        del p.writes[:]
        del p.sreg_log[:]
        del p.mcf_log[:]
    end = PU.changed_cells({a: RU.plain(v) for a, v in p.mem.items()}, m.s.mem)
    out['end_diff'] = len(end)
    out['end_first'] = end[:3]
    if out.get('stop_pc') is not None:
        out['held_at_stop'] = held_alone(p, out['stop_pc'])     # after the end compare
    out['seconds'] = time.time() - t0
    if order and pred == BOOT0_ENTRY:
        ref = pimm_order(max(ORDER_N, len(out['pcs'])))
        for i, (a, b) in enumerate(zip(out['pcs'], ref)):
            if a != b:
                out['order_diff'] = (i, a, b)
                break
        out['order_n'] = min(len(out['pcs']), len(ref))
    return out


def summary(out):
    s = out['stop']
    return dict(matched=out['matched'], words=out['words'], kinds=len(out['kinds']),
                stop=s and (s[0], s[1], '%08x' % s[2], s[3]),
                order_diff=out['order_diff'] and out['order_diff'][0],
                end_diff=out['end_diff'])


# -- injections: each breaks one thing the compare must see ----------------
INJECT_FNS = {}


def injection(name):
    def deco(fn):
        INJECT_FNS[name] = fn
        return fn
    return deco


@injection('set_integer_plus1')
def _inj_set_integer():
    """pimf's set_integer writes c16 + 1 (the written-cells compare: mem)"""
    orig = pimf.ROUTINES['set_integer']

    def bad(m):
        orig(m)
        a = m.R(0x10)[1] + m.x
        m.setM(a, (pimf.INT, m.c16 + 1))
    pimf.ROUTINES['set_integer'] = bad


@injection('no_written_cells')
def _inj_no_written():
    """the compare reads no written cell, and pimf's set_integer is off by
    one: only the end-of-run memory compare can see it"""
    _inj_set_integer()
    global compare_step
    orig = compare_step

    def blind(m, p, pc):
        m.log['mem'].clear()
        del p.writes[:]
        return orig(m, p, pc)
    compare_step = blind


def _off(name):
    def fn():
        F4_OFF.add(name)
    fn.__doc__ = 'F4 reading %s left out' % name
    return fn


for _n in ('shift', 'prior', 'jr', 'multiway'):
    injection('f4_%s_off' % _n)(_off(_n))


@injection('f4_jr_plus1')
def _inj_jr_plus1():
    """1f09 writes jr + 1 (a WRONG VALUE: the next size-class entry)"""
    orig = PU.PU.commit

    def commit(self, c):
        if c['micro_pc'] == 0x1f09:
            c['sregw'] = [(n, (v[0], v[1] + 1) if n == 'jr' and isinstance(v, tuple) else v)
                          for n, v in c['sregw']]
        return orig(self, c)
    PU.PU.commit = commit


@injection('pimf_big_off')
def _inj_big():
    """pimf's new_string without the 17..32-cell class"""
    pimf.INJECTED.add('new_string_big_off')


@injection('pimf_big_r1f')
def _inj_big_r1f():
    """pimf's big pop leaves R1f's tag (3363's retag dropped)"""
    import vector
    orig = vector._pop_big

    def bad(m, k):
        r1f = m.R(0x1f)
        c = orig(m, k)
        m.setR(0x1f, r1f)
        return c
    vector._pop_big = bad


@injection('order_skip')
def _inj_order():
    """pimm.py's order compare sees pimf's pcs shifted by one"""
    global pimm_order
    orig = pimm_order

    def shifted(n=ORDER_N):
        return orig(n)[1:]
    pimm_order = shifted


def bench(n=3):
    """the F4 profile's throughput measure: u3e_ipl's two pinned runs, best
    of n by CPU; the engine's share is the time inside PU.run / PU.call"""
    import contextlib
    import io
    acc = {'t': 0.0, 'w': 0}

    def wrap(f):
        def g(self, upc, limit=2000):
            t = time.perf_counter()
            n0 = len(self.trace)
            try:
                return f(self, upc, limit)
            finally:
                acc['t'] += time.perf_counter() - t
                acc['w'] += len(self.trace) - n0
        return g
    run0, call0 = PU.PU.run, PU.PU.call
    PU.PU.run, PU.PU.call = wrap(run0), wrap(call0)
    best = None
    try:
        for _ in range(n):
            acc.update(t=0.0, w=0)
            c0 = time.process_time()
            with contextlib.redirect_stdout(io.StringIO()):
                u3e_ipl.main(['u3e_ipl.py'])
            r = (time.process_time() - c0, acc['t'], acc['w'])
            best = r if best is None or r[0] < best[0] else best
    finally:
        PU.PU.run, PU.PU.call = run0, call0
    cpu, et, w = best
    ins = u3e_ipl.IPL_PINNED['matched'] + u3e_ipl.IPL_OLD_ORDER_PINNED['matched']
    print('f4_count bench: u3e_ipl\'s two runs, best of %d: %.2f s CPU, %d matched instructions'
          ' (%.0f/s); engine %.2f s for %d words (%.0f words/s)'
          % (n, cpu, ins, ins / cpu, et, w, w / et))
    return 0


def census(n=ORDER_N):
    """what stands between the stop and pimm.py's instruction n on this
    route: pimm.py's first n instructions on held boot0, each cell named
    by the firmware's decode table (pimf.decode_table), with the
    families applied -> per kind (first index, count, set-up form?, pimf
    routine?)"""
    if FAMILIES[0]:
        apply_families()
    dec = pimf.decode_table()
    rows = {}
    pcs = pimm_order(n)
    m = _LAST_PIMM[0]
    nimg = len(m.im.cells)
    for i, a in enumerate(pcs):
        pc = a - 0xe0000000
        if pc >= nimg:          # pimm.py's own stub cells past the image
            name, base = 'pimm.py stub %s' % m.opname(pc), '?'
        else:
            cell = m.cells[pc]
            name, base, _fam = dec.get((cell[0], cell[1] >> 24 & 255), ('?', '?', None))
        r = rows.setdefault(name, [i, 0, base])
        r[1] += 1
    out = []
    for name, (first, cnt, base) in sorted(rows.items(), key=lambda kv: kv[1][0]):
        out.append((first, cnt, name, SU.base(name) in SU.FORMS, base in pimf.ROUTINES))
    return out


def injections():
    import ast
    import subprocess
    bad = 0
    for name, want in INJECT.items():
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--inject', name],
                           capture_output=True, text=True)
        got = [ln for ln in r.stdout.splitlines() if ln.startswith('SUMMARY ')]
        got = ast.literal_eval(got[0][8:]) if got else {}
        ok = all(got.get(k) == v for k, v in want.items())
        bad += not ok
        print('%-4s %-18s %s' % ('ok' if ok else 'FAIL', name,
                                 ', '.join('%s %s' % (k, got.get(k)) for k in want)))
    print('f4_count injections: %d of %d as pinned: %s'
          % (len(INJECT) - bad, len(INJECT), 'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


def main(argv):
    if '--injections' in argv:
        return injections()
    if '--bench' in argv:
        return bench(int(argv[-1]) if argv[-1].isdigit() else 3)
    if '--stop-form-none' in argv:
        STOP_FORM_NONE[0] = True
    if '--census' in argv:
        n = int(argv[-1]) if argv[-1].isdigit() else ORDER_N
        rows = census(n)
        for first, cnt, name, form, rt in rows:
            if not (form and rt):
                print('%6d %7d %-34s form %-3s pimf %s' % (first, cnt, name, 'yes' if form else 'NO',
                                                          'yes' if rt else 'NO'))
        stub = [r for r in rows if r[2].startswith('pimm.py stub')]
        miss = [r for r in rows if not (r[3] and r[4]) and r not in stub]
        print('f4_count census: pimm.py\'s first %d instructions on held boot0, %d firmware kinds;'
              ' %d lack a set-up form or a pimf routine (%d instructions), the first at %d;'
              ' pimm.py\'s own stubs (its suspensions, not firmware cells) %d kinds, %d'
              ' instructions, the first at %d'
              % (n, len(rows) - len(stub), len(miss), sum(r[1] for r in miss),
                 miss[0][0] if miss else -1, len(stub), sum(r[1] for r in stub),
                 stub[0][0] if stub else -1))
        return 0
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT_FNS[name]()
        print('injected: %s' % name)
    limit = int(argv[-1]) if argv[-1].isdigit() else LIMIT
    if '--no-families' in argv:
        FAMILIES[0] = False
    pred = BOOT_ENTRY if '--boot' in argv else BOOT0_ENTRY
    out = run(pred, limit, '-v' in argv)
    got = summary(out)
    s = out['stop']
    if s:
        print('STOP %s at instruction %d, %08x %s: %s' % s)
        if out.get('held_at_stop'):
            print('     the held words alone on it (not compared): %s' % out['held_at_stop'])
    if out['order_diff']:
        i, a, b = out['order_diff']
        print('order: pimf and pimm.py differ first at instruction %d (pimf %08x, pimm.py %08x)'
              % (i, a, b))
    elif pred == BOOT0_ENTRY:
        print('order: pimf\'s %d instruction addresses = pimm.py\'s on held ipl:boot0/0'
              % out['order_n'])
    top = sorted(out['kinds'].items(), key=lambda kv: -kv[1])
    print('kinds matched (%d): %s' % (len(top), ', '.join('%s %d' % kv for kv in top)))
    print('SUMMARY %r' % (got,))
    # an injected run is judged against the same pin: PASS = NOT caught
    # (tools/inject_rediff.sh reads the exit code and the lines)
    pin = F4_BOOT_PINNED if pred == BOOT_ENTRY else F4_PINNED
    ok = pin is None or got == pin
    print('f4_count %s: %d instructions matched (pimf = held words at every boundary), %d held words,'
          ' %d kinds; stop %s; end memory %d cell(s) differ: %s'
          % ('/'.join(pred), got['matched'], got['words'], got['kinds'], got['stop'],
             got['end_diff'],
             ('PASS' if ok else 'FAIL (pinned %s, got %s)' % (pin, got)) if pin is not None
             else 'NOT PINNED %s' % (got,)))
    return 0 if ok and pin is not None else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
