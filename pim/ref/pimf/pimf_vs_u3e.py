#!/usr/bin/env python3
"""F1's check (docs/pu_fast_plan.md): pimf (the firmware-level model) runs
u3e's instruction stream (ipl_loader:load/4 from the CSP-built start) on
its own, and at every instruction boundary its state equals ref/pu's
(the held microcode's) with no projection and no masked field.

    python3 ref/pimf/pimf_vs_u3e.py [-v] [--strict] [--inject NAME] [--injections]

The liveness of the state left out (state.py NOT STATE) is checked by
live_u3e.py.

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

# Injections (one model rule broken each) -> the boundary k it must
# first fail at.  OBSERVED 2026-12-05 (pimf_vs_u3e.py --inject NAME, and
# --injections runs all three and asserts each k):
#   single_ref     free_refo does nothing (no REFo cell back on R19)
#   merger_layout  merge's record cells 1 and 2 swapped ({GOAL, 1} / R13)
#   r19_refill     R19's refill (3378) not run: R19 left the empty atom
INJECT = {
    'single_ref': 163,
    'merger_layout': 167,
    'r19_refill': 543,
}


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
                    diffs.append('%s %s pimf %s, ref/pu %s' % (part, '%08x' % key if part == 'mem' else '%x' % key,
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


# --strict (no harness input): the boundaries equal before the first
# unequal one, and where (OBSERVED 2026-12-05): pimf takes the merger's
# reuse arm on the unaligned A0 (its writes those of u3e_merger.py's
# held 'reuse' probe), ref/pu the copying arm on the aligned one
STRICT_PIN = (337, 339)


def model_speed(min_seconds=0.5):
    """instructions/s of pimf alone (no compare, no recording): the
    u3e stream from the boot state, the named harness input applied"""
    rec = RU.load(quiet=True)
    boot = ref_state(rec['boot'])
    inputs = {rs['k']: [(p, kk, v) for p in ('an',) for kk, v in rs['pre'][p].items()]
              for rs in rec['steps'] if rs['k'] in HARNESS_INPUTS}
    ks = [rs['k'] for rs in rec['steps']]
    n, dt = 0, 0.0
    while dt < min_seconds:
        st = boot.copy()
        m = pimf.Machine(st, rec['steps'][0]['pc'])
        t0 = time.perf_counter()
        for k in ks:
            for part, key, val in inputs.get(k, ()):
                getattr(st, part)[key] = val
            m.step()
        dt += time.perf_counter() - t0
        n += len(ks)
    return n / dt


def main(argv):
    if '--injections' in argv:
        bad = 0
        for name, want in INJECT.items():
            pimf.INJECTED.clear()
            pimf.INJECTED.add(name)
            out = run()
            got = out['fail'] and out['fail'][0]
            print('%-4s %-14s first unequal boundary %s, pinned %s%s'
                  % ('ok' if got == want else 'FAIL', name, got, want,
                     ': ' + out['fail'][2][0] if out['fail'] else ''))
            bad += got != want
        pimf.INJECTED.clear()
        print('pimf_vs_u3e injections: %d of %d at the pinned boundary: %s'
              % (len(INJECT) - bad, len(INJECT), 'PASS' if not bad else 'FAIL'))
        return 1 if bad else 0
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        if name not in INJECT:
            raise SystemExit('no injection %s (%s)' % (name, ', '.join(INJECT)))
        pimf.INJECTED.add(name)
        print('injected: %s' % name)
    out = run('-v' in argv, '--strict' in argv)
    if out['fail']:
        k, name, d = out['fail']
        print('FAIL %d %s: %s%s' % (k, name, '; '.join(d[:12]), ' ...' if len(d) > 12 else ''))
    if out['end_diff']:
        print('FAIL end state: %s' % '; '.join('%s %s pimf %s ref %s' % (p, kk, ST.fmt(a), ST.fmt(b))
                                               for p, kk, a, b in out['end_diff']))
    good = not out['fail'] and not out['end_diff'] and out['ok'] == out['total']
    if '--strict' in argv or pimf.INJECTED:
        print('pimf vs u3e%s: %d/%d boundaries equal, %d harness input(s): %s'
              % (' (strict)' if '--strict' in argv else '', out['ok'], out['total'],
                 len(out['inputs']), 'PASS' if good else 'FAIL'))
        return 0 if good else 1
    strict = run(strict=True)
    got = (strict['ok'], strict['fail'] and strict['fail'][0])
    if got != STRICT_PIN:
        print('FAIL --strict: %d equal, first unequal %s; pinned %d, %d' % (got + STRICT_PIN))
        good = False
    print('pimf vs u3e: %d/%d boundaries equal (R, A, memory, W1f, istr, the flags; no masked field) '
          'with %d named harness input (%s, OURS in ref/pu\'s own trajectory); %d/%d with none '
          '(unequal from %s, pinned); pimf alone %.0f instructions/s: %s'
          % (out['ok'], out['total'], len(out['inputs']),
             ', '.join('%d A%x' % (k, kk) for k, p, kk in out['inputs']) or 'none',
             strict['ok'], strict['total'], got[1], model_speed(), 'PASS' if good else 'FAIL'))
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
