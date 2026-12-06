#!/usr/bin/env python3
"""F3 family (D) of docs/pu_fast_plan.md: the SCSI built-ins run on the held
words from SYNTHETIC pre-states (ref/pu/readme/family_d.md).

    python3 ref/pu/synth_scsi.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_scsi.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_scsi.py --inject NAME [KIND ...]

The method is ref/pu/synth_check.py's (family (A)): each case takes the
model's (ref/pimf) state at u3e's step 455 (b_add, INTo,INTo; a boundary it
reaches, so the free lists, R19, R1a and R1f are as the boot leaves them)
and replaces
  - the instruction cell at the next pc: the kind's opcode (decode table
    tag 22, the opcode byte) and the case's x, y, z;
  - the parameter cells the routine reads: (10 : 0) peno, the plain cells
    a4 pecx and a5 pecy (OURS values: the CSP puts them from its own
    parameters, csp_sys_init @139-150 / @3ae-3bd; the tag INTo is OURS,
    as u3_goals' PARAMS);
  - the flag PMPF where the case says so.
Nothing else is touched.  The held words run through routine_check.held_run
(a fresh PU, the dead parts poisoned, the S stage from setup.FORMS), pimf
(ref/pimf/scsi.py, written from VPIM's kblt_b_simple_scsi_init /
kblt_b_scsi_init and PIMOS's scsi_conf.kl1, NOT from the held words) steps
the same state, and routine_check.compare compares R, A, all memory, W1f,
istr, the flags and the next pc, no field masked.

THE BOARD BOUNDARY.  Neither routine touches a device: scsi_init reads
(10 : 0) and writes the two globals VPIM keeps the report and interrupt
variables in, at (10 : 63) / (10 : 61) (INFERENCE, scsi.py); scsi_where
reads pecx / pecy.  The device side of the plan's "1a0 mailbox" is these
cells' values (OURS here); 1a0 was the 6-bit reading of the SC2F b
immediate a0000000 (ref/pu/readme/rassy.md).  scsi_command is NOT run:
its 6129 calls 6c06, the micro-trap table's class-2 entry (6c06 -> 6c34:
MDR1 := 2 -> 6c40), so its board side is a trap to the console processor.

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is done
until it is re-run at a shape the boot reaches (the first scsi_where is
boot instruction 195,117,227).  Cases pimf does not model (a mesh of more
than one PE with PMPF clear) are pinned as UNREACHED, with the held words'
own list pinned in OBSERVED_WHERE (held only: no contract).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import routine_check as RC  # noqa: E402
import synth_check as SC  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import pimf  # noqa: E402
import scsi  # noqa: E402
import state as ST  # noqa: E402

INT = ST.INT
BASE = 'body'           # u3e k 455, b_add (synth_check.BASES)


def I(n):
    return (INT, n & 0xffffffff)


def C(kind, xyz=(7, 8, 9), peno=0, pecx=1, pecy=1, pmpf=False, tweak=None):
    return (kind, xyz, peno, pecx, pecy, pmpf, tweak)


INIT = [C('scsi_init'), C('scsi_init', peno=1), C('scsi_init', peno=5), C('scsi_init', peno=0x7f),
        C('scsi_init', peno=0x12345), C('scsi_init', peno=5, pmpf=True),
        C('scsi_init', (7, 7, 7), peno=3), C('scsi_init', (0xb, 0xc, 0xc), peno=3),
        C('scsi_init', (0xb, 0xc, 0xb), peno=3), C('scsi_init', (2, 2, 9), peno=3),
        C('scsi_init', (0, 1, 2), peno=0x40), C('scsi_init', peno=2, tweak='r19_last'),
        C('scsi_init', peno=2, tweak='f4p_empty')]
WHERE = [C('scsi_where'), C('scsi_where', (0xb, 0, 0)), C('scsi_where', pmpf=True),
         C('scsi_where', pecx=4, pecy=4, pmpf=True), C('scsi_where', pecx=16, pecy=16, pmpf=True),
         C('scsi_where', pecx=2, pecy=1), C('scsi_where', pecx=1, pecy=2),
         C('scsi_where', pecx=2, pecy=2), C('scsi_where', pecx=4, pecy=2),
         C('scsi_where', pecx=8, pecy=1), C('scsi_where', pecx=1, pecy=4),
         C('scsi_where', pecx=1, pecy=8), C('scsi_where', pecx=16, pecy=16),
         C('scsi_where', tweak='r1a_last'), C('scsi_where', tweak='f4p_empty')]
CASES = {'scsi_init': INIT, 'scsi_where': WHERE}

# OBSERVED (2026-12-06): kind -> (cases, equal, distinct held words run)
PIN = {
    'scsi_init': (13, 12, 42),
    'scsi_where': (15, 5, 58),
}
# OBSERVED (2026-12-06), held only, no contract: the list the held words
# give where pimf does not model the mesh (case index -> the 4-vectors, or
# the STOP)
S61E0 = 'ref/pu STOP 61e0: ALU operation shift_left'
S61CE = 'ref/pu STOP 61ce: ALU operation shift_left'
S3345 = 'ref/pu STOP 3345: ALU input from a read of memory never written (AS1F 4, AS2F 0)'
ONE = [(0, 0, 0, 6)]
OBSERVED_WHERE = {5: ONE, 6: ONE, 7: ONE, 8: [(0, 0, 0, 6), (2, 0, 0, 6)],
                  9: [(0, 0, 0, 6), (2, 0, 0, 6), (4, 0, 0, 6), (6, 0, 0, 6)], 10: ONE,
                  11: S61E0, 12: S61CE, 13: ONE, 14: S3345}

_PRE = {}


def base_pre():
    if 'pre' not in _PRE:
        _PRE['pre'] = SC.base_pre(BASE)[0]
    return _PRE['pre']


def make(case):
    kind, (x, y, z), peno, pecx, pecy, pmpf, tweak = case
    pre = base_pre()
    st = pre.copy()
    st.npc = pre.npc
    tag, op = SC.opcode(kind)
    st.mem[pre.npc] = (tag, op << 24 | x << 16 | y << 8 | z)
    st.mem[scsi.PENO] = I(peno)
    st.mem[scsi.PECX] = I(pecx)
    st.mem[scsi.PECY] = I(pecy)
    st.flags['PMPF'] = pmpf
    if tweak == 'r19_last':         # R19's list ends at its head: the cell holds nil
        st.mem[st.r[0x19][1]] = ST.NIL
    elif tweak == 'r1a_last':       # R1a's two-cell list ends at its head
        st.mem[st.r[0x1a][1]] = ST.NIL
    elif tweak == 'f4p_empty':      # the 4-cell free list (10 : 4) empty
        st.mem[0xa0000004] = ST.NIL
    return st


def held_list(p, w):
    """the held words' scsi_where result read off p's memory"""
    out = []
    for _ in range(64):
        if w[0] != ST.LIST:
            return out if w == ST.NIL else out + ['tail %s' % ST.fmt(w)]
        car = RC.plain(p.mem.get(w[1]))
        if car is None or car[0] != scsi.VECT4:
            out.append('car %s' % ST.fmt(car))
        else:
            out.append(tuple(RC.plain(p.mem.get(car[1] + i))[1] for i in range(4)))
        w = RC.plain(p.mem.get(w[1] + 1))
    return out + ['...']


def run_case(case):
    """-> (result, words, detail, observed)"""
    st = make(case)
    kind = case[0]
    p, pc, n, stop = RC.held_run(st, kind)
    words = {u for u, _ in p.trace}
    obs = stop or (held_list(p, RC.plain(p.an.get(case[1][0]))) if kind == 'scsi_where' else None)
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else ''), obs
    if stop:
        return 'STOP', words, stop, obs
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3]), obs


def fmt_case(c):
    kind, xyz, peno, pecx, pecy, pmpf, tweak = c
    return '%s x,y,z %s peno %x pecx %d pecy %d%s%s' % (kind, ','.join('%x' % v for v in xyz), peno,
                                                         pecx, pecy, ' PMPF' if pmpf else '',
                                                         ' ' + tweak if tweak else '')


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for c in CASES[kind]:
        r, w, det, obs = run_case(c)
        words |= w
        res.append((c, r, det, obs))
        if verbose or (r != 'equal' and not quiet):
            print('   %-50s %s%s%s' % (fmt_case(c), r, ': ' + det if det else '',
                                      '  held %s' % (obs,) if r != 'equal' and obs else ''))
    eq = sum(1 for x in res if x[1] == 'equal')
    return len(res), eq, len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, nw, _ = run_kind(k, verbose and not quiet, quiet)
        out[k] = (n, eq, nw)
        if not quiet:
            print('%-11s %2d SYNTHETIC cases, %2d equal, %3d held words' % (k, n, eq, nw))
    return out


def held_words():
    w = set()
    for k in CASES:
        for c in CASES[k]:
            w |= run_case(c)[1]
    return w


# -- injections (each a decision of this step; OBSERVED in INJECT) -----------
def _inj_shl_off():
    PU.GSET_SHIFT_WORDS.difference_update(PU.SCSI_SHIFT_WORDS)


def _inj_3346_stamped():
    PU.TGIF3_S1_PLAIN_WORDS.clear()


def _inj_form_off():
    for k in ('scsi_init', 'scsi_where'):
        SU.FORMS.pop(k, None)


def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_scsi_shl_off': _inj_shl_off,
    'synth_scsi_3346_stamped': _inj_3346_stamped,
    'synth_scsi_form_off': _inj_form_off,
    'model_scsi_obj_shift8': _inj_model('scsi_obj_shift8'),
    'model_scsi_info_vpim': _inj_model('scsi_info_vpim'),
    'model_scsi_mailbox_swap': _inj_model('scsi_mailbox_swap'),
    'model_scsi_where_unit0': _inj_model('scsi_where_unit0'),
}
INJECT = {      # OBSERVED 2026-12-06: (cases whose result changed, the kinds)
    'synth_scsi_shl_off': (12, ['scsi_init']),
    'synth_scsi_3346_stamped': (17, ['scsi_init', 'scsi_where']),
    'synth_scsi_form_off': (17, ['scsi_init', 'scsi_where']),
    'model_scsi_obj_shift8': (8, ['scsi_init']),
    'model_scsi_info_vpim': (12, ['scsi_init']),
    'model_scsi_mailbox_swap': (12, ['scsi_init']),
    'model_scsi_where_unit0': (5, ['scsi_where']),
}

_SAVE = {}


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['gset'] = set(PU.GSET_SHIFT_WORDS)
    _SAVE['tgif3'] = set(PU.TGIF3_S1_PLAIN_WORDS)


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    PU.GSET_SHIFT_WORDS.clear()
    PU.GSET_SHIFT_WORDS.update(_SAVE['gset'])
    PU.TGIF3_S1_PLAIN_WORDS.clear()
    PU.TGIF3_S1_PLAIN_WORDS.update(_SAVE['tgif3'])
    pimf.INJECTED.clear()


def all_cases():
    return {(k, i): run_case(c)[0] for k in CASES for i, c in enumerate(CASES[k])}


def suite():
    t0 = time.time()
    good = True
    out = report(list(CASES), quiet=True)
    ok = out == PIN
    good &= ok
    print('%-4s synth_scsi: %d kinds, %d SYNTHETIC cases, %d equal (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), '' if ok else '; got %s' % out))
    base = all_cases()
    obs = {i: run_case(c)[3] for i, c in enumerate(WHERE) if base[('scsi_where', i)] == 'UNREACHED'}
    ok = obs == OBSERVED_WHERE
    good &= ok
    print('%-4s synth_scsi: the held scsi_where lists pimf does not model (%d, OBSERVED, held only)%s'
          % ('ok' if ok else 'FAIL', len(obs), '' if ok else '; got %s' % obs))
    for name in INJECTIONS:
        clear_injections()
        INJECTIONS[name]()
        try:
            got = all_cases()
        finally:
            clear_injections()
        new = sorted(kc for kc in got if got[kc] != base[kc])
        kinds = sorted({k for k, _ in new})
        res = (len(new), kinds)
        ok = INJECT is not None and INJECT.get(name) == res
        good &= ok
        print('%-4s injection %-26s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, len(new), ' '.join(kinds) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_scsi suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def main(argv):
    save()
    if '--suite' in argv:
        return suite()
    verbose = '-v' in argv
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        INJECTIONS[name]()
    if '--words' in argv:
        print(' '.join('%04x' % u for u in sorted(held_words())))
        return 0
    kinds = args or list(CASES)
    t0 = time.time()
    out = report(kinds, verbose)
    print('synth_scsi: %d kinds, %d SYNTHETIC cases, %d equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()),
             time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
