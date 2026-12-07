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
    python3 ref/psi3/kl0_check.py --inject NAME [--suite]
    python3 ref/psi3/kl0_check.py --injections [--check]

THE WORKLOAD (held code, HELD-SOURCE)
kl0.census(): every method of the classes of the six held packages
(pimfep, pimscsi, pimmcsp, pimmutil, mpsicspR, paragraph; loaded by
kl0.load_six from the held .ptf files) that need no SIMPOS class, each
called once on a fresh machine.  These are compiled ESP programs that ran
under SIMPOS (SIMPOS's own classes are not held, docs/simpos/README.md);
the instruction cells executed are the held ones.  kl0.py is not changed:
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
raises).

COMPARED, per sample
- every A register (0..31) the model holds after the instruction, as
  projected, against the PU's; and every register the PU wrote;
- no memory written (KL0 put_value / put_integer / add / subtract write
  none in the model);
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
kind with no set-up form: not run).  The suite pins the counts.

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
        tag = ATOM_TAG if isinstance(t, kl0.Atom) else OPAQUE
        k = self.ids.setdefault(id(t), (len(self.ids) + 1, t))[0]
        return (tag, k)


def shape_of(t):
    if isinstance(t, bool):
        return 'other'
    if isinstance(t, int):
        return 'int' if -(1 << 31) <= t < (1 << 31) else 'bigint'
    if isinstance(t, kl0.Atom):
        return 'atom'
    if isinstance(t, kl0.Var):
        return 'var-bound' if t.ref is not None else 'var'
    return type(t).__name__.lower()


def shape(idx, v, pre):
    a, b = (v >> 16) & 255, (v >> 8) & 255
    form = kl0_pu.FORMS0.get(idx, (None,))[0]
    if form == 'y':
        return (shape_of(pre[b]) if b in pre else 'unset',)
    if form == 'c16':
        return ('imm<0' if v & 0x8000 else 'imm>=0',)
    if form in ('x', 'x_c8'):
        return (shape_of(pre[a]) if a in pre else 'unset',)
    if form == 'xy_imm':
        return tuple(shape_of(pre[r]) if r in pre else 'unset' for r in (a, b))
    return ()


def workload():
    """Run the held workload; yield (code id, offset, cell tag, value, pre, post)."""
    out = []
    orig = kl0.Machine.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        pending = []

        def tr(code, c):
            if pending:
                out.append(pending.pop() + (dict(self.x),))
            if c[1] in (0x20, 0x21) and isinstance(c[3], int):
                pending.append((code.id, c[0], c[1], c[3], dict(self.x)))
        self.trace = tr
    kl0.Machine.__init__ = init
    try:
        kl0.census()
    finally:
        kl0.Machine.__init__ = orig
    return out


def run_sample(cell_tag, v, pre, post):
    """-> ('equal' | 'DIFFER' | 'STOP', detail, words)"""
    proj = Proj()
    pu = kl0_pu.KL0PU()
    for r in range(32):
        pu.an[r] = PU.STALE
    for r, t in pre.items():
        w = proj(t)
        if w is None:
            return 'STOP', 'A%02x not projectable (%s)' % (r, shape_of(t)), 0
        pu.an[r] = w
    try:
        idx, start, n = kl0_pu.run(pu, cell_tag, v)
    except S.SStageUnknown as e:
        return 'STOP', 'S stage: %s' % e.args[0], 0
    except PU.Unmodelled as e:
        return 'STOP', 'held word %s' % e, getattr(e, 'words', 0)
    diffs = []
    for r in sorted(set(post) | {r for r in range(32) if not PU.is_stale(pu.an.get(r))}):
        want = proj(post[r]) if r in post else None
        got = pu.an.get(r)
        if PU.is_stale(got):
            got = None
        if want != got:
            diffs.append('A%02x model %s PU %s' % (r, fmtw(want), fmtw(got)))
    if pu.writes or pu.mem:
        diffs.append('memory written %r' % (pu.writes[:2],))
    if diffs:
        return 'DIFFER', '; '.join(diffs[:3]), n
    return 'equal', 'words %s' % ' '.join('%04x' % c['micro_pc'] for c in pu.cycles), n


def fmtw(w):
    return '-' if w is None else '%02x:%x' % w


def census(samples=None):
    """-> {(idx, shape): row}; row: dict(n, run, equal, DIFFER, STOP, first, detail)"""
    samples = samples if samples is not None else workload()
    rows = collections.OrderedDict()
    for cid, off, ct, v, pre, post in samples:
        idx = sysidat.index('pmi' if ct == 0x20 else 'blt', v >> 24)
        key = (idx, shape(idx, v, pre))
        r = rows.setdefault(key, dict(n=0, run=0, equal=0, DIFFER=0, STOP=0, first='%s@%x' % (cid, off),
                                      details=collections.Counter(), words=collections.Counter()))
        r['n'] += 1
        if idx not in kl0_pu.FORMS0 or r['run'] >= SAMPLES_PER_SHAPE:
            continue
        r['run'] += 1
        res, det, n = run_sample(ct, v, pre, post)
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
            for k in ('run', 'equal', 'DIFFER', 'STOP'):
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
    for cid, off, ct, v, pre, post in stretch:
        try:
            kl0_pu.run(pu, ct, v)
        except (S.SStageUnknown, PU.Unmodelled) as e:
            return matched, 'STOP @%x: %s' % (off, e)
        for r in range(32):
            want = proj(post[r]) if r in post else None
            got = pu.an.get(r)
            got = None if PU.is_stale(got) else got
            if want != got:
                return matched, 'DIFFER @%x: A%02x model %s PU %s' % (off, r, fmtw(want), fmtw(got))
        matched += 1
    return matched, None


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
        if stop is None:
            stop = 'STOP @%x: %s, no set-up form' % (nxt[1], name(kind(nxt))) if nxt else 'end'
        out.append((st[0][0], st[0][1], len(st), m, stop))
        if len(out) >= top:
            break
    return out


# ---- pins
# (run, equal, differ, stop, shapes, shapes all equal, held words of the equal runs)
PINNED = {
    'pmi 21 GVART': (70, 28, 0, 42, 5, 1, '0454 0455'),
    'pmi a3 PVALT': (196, 196, 0, 0, 6, 6, '0c02'),
    'pmi a7 PINT': (42, 42, 0, 0, 2, 2, '0806'),
    'blt 40 ADD': (61, 40, 0, 21, 2, 1, '1120 1121'),
    'blt 41 SUB': (11, 1, 0, 10, 2, 1, '1130 1131'),
    'blt 45 ADDcnst': (48, 40, 0, 8, 2, 1, '11a1 11a2'),
    'blt 46 SUBcnst': (45, 40, 0, 5, 2, 1, '11a7 11a8'),
}
PINNED_TOTAL = (24718, 98, 819)     # executed, kinds executed, executed with a form
PINNED_SEQ = [('paragraph##predicate_bottom_icon', 0x39, 32, 32,
               'STOP @59: pmi 2a GLIST, no set-up form')]

INJECTIONS = {
    'kl1_store': lambda: setattr(kl0_pu, 'STORE', 'kl1'),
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
}


def pin_state(rows):
    """{kind: (run, equal, differ, stop, shapes, shapes all equal, the held
    word paths of the equal samples)}, (executed, kinds executed, with a form)"""
    s, kinds = summary(rows)
    paths = collections.defaultdict(set)
    for (idx, sh), r in rows.items():
        for d in r['words']:
            paths[idx].add(d[len('words '):])
    return {name(i): (k['run'], k['equal'], k['DIFFER'], k['STOP'], k['shapes'], k['shapes_equal'],
                      ' / '.join(sorted(paths[i])))
            for i, k in sorted(kinds.items())}, (s['executed'], s['kinds_executed'], s['formed'])


# OBSERVED (2026-12-06): the pin keys each injection moves ('' = none).
INJ_OBSERVED = {
    'kl1_store': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, pmi 21 GVART, pmi a3 PVALT, '
                 'pmi a7 PINT, seq',
    'start_low15': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, pmi a7 PINT, seq',
    'blt_class0': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, pmi 21 GVART, seq, total',
    'opd_xy_swap': 'pmi 21 GVART, pmi a3 PVALT, pmi a7 PINT',
    'c16_unsigned': 'pmi a7 PINT',
    'int_tag1': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, pmi a7 PINT, seq',
    'twin_off_put_value_as_integer': 'pmi a3 PVALT',
    'opd_b_is_x': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, seq',
    's_cond_false': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, seq',
    'c8_in_mdr1': 'blt 45 ADDcnst, blt 46 SUBcnst, seq',
    'no_scope_guard': '',
    'opaque_guard_off': 'pmi 21 GVART',
}


def injections(check=False):
    """Each injection in its own process (--inject NAME --suite): one line
    each, the pin keys that moved; with check, a FAIL line where that set
    is not INJ_OBSERVED's."""
    bad = 0
    for n in INJECTIONS:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), '--inject', n, '--suite'],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        moved = [l.split(': got')[0][len('FAIL kl0_check '):] for l in p.stdout.splitlines()
                 if l.startswith('FAIL kl0_check ')]
        crash = p.returncode not in (0, 1) and p.stdout.strip().splitlines()[-1:]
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
    if argv[:1] == ['--seq']:
        for cid, off, n, m, stop in seq_report(samples):
            print('%s @%x: %d instructions, %d matched in lockstep; %s' % (cid, off, n, m, stop))
        return 0
    rows = census(samples)
    if argv[:1] == ['--suite']:
        got, tot = pin_state(rows)
        seq = seq_report(samples)[:1]
        bad = []
        for k in sorted(set(got) | set(PINNED)):
            if got.get(k) != PINNED.get(k):
                bad.append('%s: got %r, pinned %r' % (k, got.get(k), PINNED.get(k)))
        if seq != PINNED_SEQ:
            bad.append('seq: got %r, pinned %r' % (seq, PINNED_SEQ))
        if tot != PINNED_TOTAL:
            bad.append('total: got %r, pinned %r' % (tot, PINNED_TOTAL))
        for b in bad:
            print('FAIL kl0_check ' + b)
        if not bad:
            print('PASS kl0_check: %d samples run, %d equal, 0 differ, %d stop (%s); lockstep '
                  '%s @%x %d/%d, %s' % (
                      sum(v[0] for v in got.values()), sum(v[1] for v in got.values()),
                      sum(v[3] for v in got.values()),
                      ', '.join('%s %d/%d' % (k.split()[2], v[1], v[0]) for k, v in sorted(got.items())),
                      seq[0][0], seq[0][1], seq[0][3], seq[0][2], seq[0][4]))
        return 1 if bad else 0
    table(rows)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
