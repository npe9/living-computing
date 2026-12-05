#!/usr/bin/env python3
"""F1's check (docs/pu_fast_plan.md): pimf (the firmware-level model) runs
u3e's instruction stream (ipl_loader:load/4 from the CSP-built start) on
its own, and at every instruction boundary its state equals ref/pu's
(the held microcode's) with no projection and no masked field.

    python3 ref/pimf/pimf_vs_u3e.py [-v] [--inject NAME] [--strict] [--liveness]

ref/pu's state at each boundary comes from record_u3e.py (one run of
u3e_ipl's own U3.run, cached by source hash).

Compared at each boundary: the R file, the A file and the memory, all of
them (a cell either model wrote this step is compared; both start equal,
so that is full equality, and the end state is compared whole as well),
W1f and istr (state.py), and the next instruction's address against the
one ref/pu's harness gives next.

Harness inputs: ref/pu's harness writes the firmware's state between
instructions in two ways (record_u3e's 'pre' diffs):
  - R04 := {COD, pc + 1} at every instruction: pimf's own A stage writes
    the same (pimf.Machine.step), so nothing is shared;
  - A0 at 339 (u3_goals.align_merger_mrb, OURS: the firmware given
    pimm.py's MRB on a put_list's LIST before the merger's get_value).
    This is a projection in ref/pu's own trajectory: a model that runs
    on its own cannot produce it.  It is applied to pimf as a NAMED
    harness input (HARNESS_INPUTS) and counted in the verdict line;
    --strict leaves it out and shows where the trajectories part.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import record_u3e as RU  # noqa: E402
import state as ST  # noqa: E402
import pimf  # noqa: E402

# the step index k (u3e's numbering) -> [(part, key, why)]
HARNESS_INPUTS = {
    339: [('an', 0, 'u3_goals.align_merger_mrb (merger_mrb, OURS): the LIST\'s MRB set before the'
                    ' merger\'s get_value')],
}

INJECT = {}


def ref_state(boot):
    r = {k: v for k, v in boot['r'].items()}
    s = ST.State(r=r, an=boot['an'], mem=boot['mem'],
                 w1f=boot['w'].get(0x1f), istr=boot['sreg'].get('istr'), flags=boot['flags'])
    return s


def run(verbose=False, strict=False):
    rec = RU.load(quiet=not verbose)
    ref = ref_state(rec['boot'])
    st = ref.copy()
    m = pimf.Machine(st, rec['steps'][0]['pc'])
    steps = rec['steps']
    ok = 0
    fail = None
    inputs_used = []
    t0 = time.time()
    for i, rs in enumerate(steps):
        k = rs['k']
        # the harness's inputs before this instruction
        for part, key, val in [(p, kk, v) for p in ('r', 'an', 'mem') for kk, v in rs['pre'][p].items()]:
            if part == 'r' and key == 4:
                continue                    # pimf's own A stage writes it (checked below)
            named = [h for h in HARNESS_INPUTS.get(k, []) if h[:2] == (part, key)]
            if not named:
                fail = (k, rs['name'], ['harness write %s %s not named' % (part, key)])
                break
            if not strict:
                getattr(st, part)[key] = val
                inputs_used.append((k, part, key))
        if fail:
            break
        if m.npc != rs['pc']:
            fail = (k, rs['name'], ['pimf goes to %08x, ref/pu runs %08x (%s)'
                                    % (m.npc, rs['pc'], rs['name'])])
            break
        try:
            name = m.step()
        except pimf.Unreached as e:
            fail = (k, rs['name'], ['pimf STOP: %s' % e])
            break
        if name != rs['name']:
            fail = (k, rs['name'], ['pimf ran %s' % name])
            break
        # ref/pu's state after the instruction
        RU.apply_state(ref, rs['pre'])
        RU.apply_state(ref, rs['post'])
        diffs = []
        for part in ('r', 'an', 'mem'):
            keys = set(m.log[part]) | set(rs['post'][part]) | set(rs['pre'][part])
            a, b = getattr(st, part), getattr(ref, part)
            for key in sorted(keys, key=str):
                if a.get(key) != b.get(key):
                    diffs.append('%s %s pimf %s, ref/pu %s' % (part, key if part != 'mem' else '%08x' % key,
                                                             ST.fmt(a.get(key)), ST.fmt(b.get(key))))
        if st.w1f != ref.w1f or st.istr != ref.istr:
            diffs.append('w1f / istr pimf %s %s, ref/pu %s %s' % (st.w1f, st.istr, ref.w1f, ref.istr))
        rf = {f: ref.flags.get(f) for f in ST.FLAGS}
        if st.flags != rf:
            diffs.append('flags pimf %s, ref/pu %s' % (st.flags, rf))
        if diffs:
            fail = (k, rs['name'], diffs)
            break
        ok += 1
        if verbose:
            print('ok   %4d %08x %s' % (k, rs['pc'], name))
    dt = time.time() - t0
    end_diff = None
    if not fail:
        end_diff = st.diff(ref, limit=20)
    return dict(ok=ok, total=len(steps), fail=fail, end_diff=end_diff, inputs=inputs_used,
                seconds=dt, n=m.n)


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    out = run('-v' in argv, '--strict' in argv)
    if out['fail']:
        k, name, d = out['fail']
        print('FAIL %d %s: %s%s' % (k, name, '; '.join(d[:12]), ' ...' if len(d) > 12 else ''))
    if out['end_diff']:
        print('FAIL end state: %s' % '; '.join('%s %s pimf %s ref %s' % (p, kk, ST.fmt(a), ST.fmt(b))
                                               for p, kk, a, b in out['end_diff']))
    good = not out['fail'] and not out['end_diff'] and out['ok'] == out['total']
    print('pimf vs u3e: %d/%d boundaries equal (R, A, memory, W1f, istr, SUSPF; no projection), '
          '%d harness input(s) named (%s), %d instructions in %.2f s (%.0f/s): %s'
          % (out['ok'], out['total'], len(out['inputs']),
             ', '.join('%d %s%s' % i for i in out['inputs']) or 'none',
             out['n'], out['seconds'], out['n'] / max(out['seconds'], 1e-9),
             'PASS' if good else 'FAIL'))
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
