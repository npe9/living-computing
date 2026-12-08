#!/usr/bin/env python3
"""F1's check (docs/pu_fast_plan.md): pimf (the firmware-level model) runs
u3e's instruction stream (ipl_loader:load/4 from the CSP-built start) on
its own, and at every instruction boundary its state equals ref/pu's
(the held microcode's) with no projection and no masked field.

    python3 ref/pimf/pimf_vs_u3e.py [-v] [--inject NAME] [--injections]

The liveness of the state left out (state.py NOT STATE) is checked by
live_u3e.py.

ref/pu's state at each boundary comes from record_u3e.py (one run of
u3e_ipl's own U3.run, cached by source hash).

Compared at each boundary: the R file, the A file and the memory, all of
them (a cell either model wrote this step is compared; both start equal,
so that is full equality, and the end state is compared whole as well),
W1f and istr (state.py), and the next instruction's address against the
one ref/pu's harness gives next.

Harness inputs: none.  ref/pu's harness writes the firmware's state
between instructions only as R04 := {COD, pc + 1} at every instruction,
which pimf's own A stage writes the same (pimf.Machine.step); any other
harness write between instructions ('pre' diffs) fails the check.  Until
F1's close (2026-12-05) there was one, A0 at 339 (u3_goals.
align_merger_mrb, OURS: pimm.py's put_list MRB given to the firmware);
pimm.py's put_list now gives the held MRB (off), the projection is gone,
and the --strict mode that left it out is the only mode.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import record_u3e as RU  # noqa: E402
import state as ST  # noqa: E402
import pimf  # noqa: E402

# Injections (one model rule broken each) -> the boundary k it must
# first fail at.  OBSERVED 2026-12-05, re-pinned at F1's close (pimf_vs_u3e.py --inject NAME, and
# --injections runs them all and asserts each k):
#   single_ref     free_refo does nothing (no REFo cell back on R19)
#   merger_layout  merge's record cells 1 and 2 swapped ({GOAL, 1} / R13)
#   r19_refill     R19's refill (3378) not run: R19 left the empty atom
#   egp_no_links   enqueue_goal_with_priority writes no hpr / entry links (F3 (C))
#   slit_no_requeue, switch_no_save, empty_no_unlink   F3 (C) continued: the
#                  slit arm, the switch at cell 201, the empty arm (k 'K.J' is
#                  the J-th firmware-order instruction after u3e K)
INJECT = {
    'single_ref': 163,
    'merger_layout': 167,
    'r19_refill': 1132,         # 543 before F1's close: the reuse arm takes fewer cells, the one refill is 1132's
    'egp_no_links': 1142,       # F3 (C): enqueue_goal_with_priority without hpr and the entry links
    # F3 (C) continued: the slit arm, the switch, the empty arm (firmware-order k 'K.J')
    'slit_no_requeue': 1150,    # execute_slit leaves R14 (the goal not on the stack)
    'switch_no_save': '1150.1', # proceed_slit does not save R14 into the current entry
    'empty_no_unlink': '1150.4',  # empty_arm leaves the emptied entry's links
    # F3 (C) continued past 1152: switch_on_non_vector on a REF to an unbound
    # variable takes the label without noting it (pimm.py's branch)
    'sonv_ref_label': 1152,
}
# Owner, 2026-12-07, "Follow firmware": u3e's pinned run stops at 475, so the
# injections (all but two past it) and a second pinned compare run on the
# old boot (START's network set-up skipped, OURS order, labelled;
# record_u3e.record(old_order=True), u3e_ipl.IPL_OLD_ORDER_PINNED)


def ref_state(boot):
    r = {k: v for k, v in boot['r'].items()}
    s = ST.State(r=r, an=boot['an'], mem=boot['mem'],
                 w1f=boot['w'].get(0x1f), istr=boot['sreg'].get('istr'), flags=boot['flags'])
    return s


def run(verbose=False, old_order=False):
    rec = RU.load(quiet=not verbose, old_order=old_order)
    ref = ref_state(rec['boot'])
    st = ref.copy()
    m = pimf.Machine(st, rec['steps'][0]['pc'])
    steps = rec['steps']
    ok = 0
    fail = None
    t0 = time.time()
    for i, rs in enumerate(steps):
        k = rs['k']
        # the harness's inputs before this instruction
        for part, key, val in [(p, kk, v) for p in ('r', 'an', 'mem') for kk, v in rs['pre'][p].items()]:
            if part == 'r' and key == 4:
                continue                    # pimf's own A stage writes it (checked below)
            fail = (k, rs['name'], ['harness write %s %s %s: no harness input is allowed'
                                    % (part, key, ST.fmt(val))])
            break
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
            print('ok   %6s %08x %s' % (k, rs['pc'], name))
    dt = time.time() - t0
    end_diff = None
    if not fail:
        end_diff = st.diff(ref, limit=20)
    return dict(ok=ok, total=len(steps), fail=fail, end_diff=end_diff, seconds=dt, n=m.n)


def model_speed(min_seconds=0.5):
    """instructions/s of pimf alone (no compare, no recording): the
    u3e stream from the boot state"""
    rec = RU.load(quiet=True)
    boot = ref_state(rec['boot'])
    ks = [rs['k'] for rs in rec['steps']]
    n, dt = 0, 0.0
    while dt < min_seconds:
        st = boot.copy()
        m = pimf.Machine(st, rec['steps'][0]['pc'])
        t0 = time.perf_counter()
        for k in ks:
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
            out = run(old_order=True)
            got = out['fail'] and out['fail'][0]
            print('%-4s %-14s first unequal boundary %s, pinned %s%s'
                  % ('ok' if got == want else 'FAIL', name, got, want,
                     ': ' + out['fail'][2][0] if out['fail'] else ''))
            bad += got != want
        pimf.INJECTED.clear()
        print('pimf_vs_u3e injections (old boot, OURS order): %d of %d at the pinned boundary: %s'
              % (len(INJECT) - bad, len(INJECT), 'PASS' if not bad else 'FAIL'))
        return 1 if bad else 0
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        if name not in INJECT:
            raise SystemExit('no injection %s (%s)' % (name, ', '.join(INJECT)))
        pimf.INJECTED.add(name)
        print('injected: %s' % name)
    old = '--old-order' in argv
    out = run('-v' in argv, old_order=old)
    if out['fail']:
        k, name, d = out['fail']
        print('FAIL %s %s: %s%s' % (k, name, '; '.join(d[:12]), ' ...' if len(d) > 12 else ''))
    if out['end_diff']:
        print('FAIL end state: %s' % '; '.join('%s %s pimf %s ref %s' % (p, kk, ST.fmt(a), ST.fmt(b))
                                               for p, kk, a, b in out['end_diff']))
    good = not out['fail'] and not out['end_diff'] and out['ok'] == out['total']
    if pimf.INJECTED:
        print('pimf vs u3e: %d/%d boundaries equal: %s' % (out['ok'], out['total'],
                                                         'PASS' if good else 'FAIL'))
        return 0 if good else 1
    rc = 0 if good else 1
    if not old:
        o = run(old_order=True)
        ogood = not o['fail'] and not o['end_diff'] and o['ok'] == o['total']
        print('%s  the old boot (START 20a8-20c0 skipped, OURS order): %d/%d boundaries equal%s'
              % ('ok  ' if ogood else 'FAIL', o['ok'], o['total'],
                 '' if ogood else ': %s' % (o['fail'] and o['fail'][:2],)))
        rc |= 0 if ogood else 1
    print('pimf vs u3e%s: %d/%d boundaries equal (R, A, memory, W1f, istr, the flags; no masked field; '
          'no harness input, no projection; the start holds cell 201, u3_goals.CELL_201, an OURS'
          ' placement, INFERENCE); pimf alone %.0f instructions/s: %s'
          % (' (old boot, OURS order)' if old else '', out['ok'], out['total'], model_speed(),
             'PASS' if not rc else 'FAIL'))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
