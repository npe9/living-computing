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
kind with no set-up form: not run) / FINDING (the held words differ from
psi/kl0.py where kl0.py's answer is out of the machine's range: a 32-bit
overflow) / REFUSED (SYNTHETIC only: kl0.py refuses the operands; the
held words' answer is printed).  A run that reaches the fail word or
the exception entry (kl0_pu.LEAVE) stops there and is judged against
whether the model went on to the next cell (run_sample).  The suite
pins the counts.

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
    if form in ('x', 'x_c8', 'x_c16_tag'):
        return (shape_of(pre[a]) if a in pre else 'unset',)
    if form == 'xy_imm':
        return tuple(shape_of(pre[r]) if r in pre else 'unset' for r in (a, b))
    return ()


def workload():
    """Run the held workload; yield (code id, offset, cell tag, value, pre,
    post, went_on): went_on is True when the model's next instruction is
    the next cell of the same code (the instruction succeeded and did not
    jump), False when it is elsewhere (it failed, jumped or called)."""
    out = []
    orig = kl0.Machine.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        pending = []

        def tr(code, c):
            if pending:
                p = pending.pop()
                out.append(p + (dict(self.x), (code.id, c[0]) == (p[0], p[1] + 1)))
            if c[1] in (0x20, 0x21) and isinstance(c[3], int):
                pending.append((code.id, c[0], c[1], c[3], dict(self.x)))
        self.trace = tr
    kl0.Machine.__init__ = init
    try:
        kl0.census()
    finally:
        kl0.Machine.__init__ = orig
    return out


def run_sample(cell_tag, v, pre, post, went_on=True):
    """-> ('equal' | 'DIFFER' | 'STOP' | 'FINDING', detail, words)

    A run that reaches kl0_pu.LEAVE stops there: 'fail' is equal when the
    model did not go on to the next cell (it failed), DIFFER when it did;
    'exception' is a FINDING when the model's result is beyond 32 bits
    (the held words trap where psi/kl0.py computes an unbounded integer),
    else DIFFER.  A run that ends normally while the model failed is
    DIFFER."""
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
    words = ' '.join('%04x' % c['micro_pc'] for c in pu.cycles)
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
        return 'DIFFER', 'held words take the exception (%04x)' % at, n
    if not went_on and post is not None:
        return 'DIFFER', 'held words end, the model did not go on (failed)', n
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
    return 'equal', 'words %s' % words, n


def fmtw(w):
    return '-' if w is None else '%02x:%x' % w


def census(samples=None):
    """-> {(idx, shape): row}; row: dict(n, run, equal, DIFFER, STOP, first, detail)"""
    samples = samples if samples is not None else workload()
    rows = collections.OrderedDict()
    for cid, off, ct, v, pre, post, went_on in samples:
        idx = sysidat.index('pmi' if ct == 0x20 else 'blt', v >> 24)
        key = (idx, shape(idx, v, pre))
        r = rows.setdefault(key, dict(n=0, run=0, equal=0, DIFFER=0, STOP=0, FINDING=0, first='%s@%x' % (cid, off),
                                      details=collections.Counter(), words=collections.Counter()))
        r['n'] += 1
        if idx not in kl0_pu.FORMS0 or r['run'] >= SAMPLES_PER_SHAPE:
            continue
        r['run'] += 1
        res, det, n = run_sample(ct, v, pre, post, went_on)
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
    for cid, off, ct, v, pre, post, went_on in stretch:
        try:
            kl0_pu.run(pu, ct, v)
        except (S.SStageUnknown, PU.Unmodelled) as e:
            return matched, 'STOP @%x: %s' % (off, e)
        if pu.reached:
            return matched, 'STOP @%x: the held words leave by %s %04x' % ((off,) + pu.reached)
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


# ---- the SYNTHETIC sweep (--synth; second milestone)
# The held instruction cells of the arithmetic kinds and get_integer, each
# run again with SYNTHETIC integer operands in place of the held ones: the
# first held cell of the kind (its register bytes and constant as the held
# code has them) is kept, A[x] (and A[y]) take every value of SYNTH_VALUES
# (pairs from SYNTH_PAIRS), and the held words' result is compared with
# psi/kl0.py's own op_ method run on the same registers (a bare Machine:
# x, nxt and fail only; kl0.py is not changed).  Labels as the census,
# and REFUSED: kl0.py refuses the operands (the held words' answer is
# printed, an input for the PSI side, not a FINDING).
SYNTH_VALUES = (0, 1, -1, 2, -2, 3, -3, 7, -7, 10, -10, 100, -100, 0x7fff, -0x8000, 46340, 46341,
                65536, -65536, 123456789, -123456789, 0x3fffffff, 0x40000000, 0x7fffffff,
                -0x7fffffff, -0x80000000)
SYNTH_PAIRS = (0, 1, -1, 7, -7, 0x7fffffff, -0x80000000, 0x40000000, -0x40000001, 123456789)
SYNTH_KINDS = (0x140, 0x141, 0x145, 0x146, 0x148, 0x149, 0x027)


def model_op(ct, v, pre):
    """psi/kl0.py's op for the cell on registers pre -> (went_on, post) or
    ('REFUSED', the refusal's text)."""
    rows = {(r['class'], r['opcode']): r for r in kl0.load_table() if r['witness'].strip()}
    r = rows[('pmi' if ct == 0x20 else 'blt', '%02x' % (v >> 24))]
    m = kl0.Machine.__new__(kl0.Machine)
    m.x = dict(pre)
    went = []
    m.nxt = lambda code, off, k=1: went.append(k == 1)
    m.fail = lambda: went.append(False)
    a, b, c = (v >> 16) & 255, (v >> 8) & 255, v & 255
    try:
        getattr(m, 'op_' + r['mnemonic'])(None, 0, a, b, c, v)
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
               (0x142, 0x42010201, 'SYNTHETIC cell', 0x140),
               (0x143, 0x43010201, 'SYNTHETIC cell', 0x140))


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


def synth(samples):
    """-> {'kind cell': Counter of labels}, [(kind cell, operands, label, detail)]"""
    out, rows = {}, []
    for idx, smp, v in synth_cells(samples):
        if idx not in kl0_pu.FORMS0:
            continue            # under an injection: the kind is not run (its pin moves)
        cid, off, ct, _v, pre, post, went_on = smp
        a, b = (v >> 16) & 255, (v >> 8) & 255
        form = kl0_pu.FORMS0[idx][0]
        cases = [(x,) for x in SYNTH_VALUES] if form != 'xy_imm' else \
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
            res, det, _ = run_sample(ct, v, pre2, m[1], m[0])
            cnt[res] += 1
            if res != 'equal':
                rows.append((key, ops, res, det))
    return out, rows


# ---- pins
# (run, equal, differ, FINDING, stop, shapes, shapes all equal, held word paths)
MUL_WORDS = '11ad 11ae 1412 1413 1414 141a 141b 141c 141d'
PINNED = {
    'pmi 21 GVART': (70, 28, 0, 0, 42, 5, 1, '0454 0455'),
    'pmi a3 PVALT': (196, 196, 0, 0, 0, 6, 6, '0c02'),
    'pmi a7 PINT': (42, 42, 0, 0, 0, 2, 2, '0806'),
    'blt 40 ADD': (61, 40, 0, 0, 21, 2, 1, '1120 1121'),
    'blt 41 SUB': (11, 1, 0, 0, 10, 2, 1, '1130 1131'),
    'blt 45 ADDcnst': (48, 40, 0, 0, 8, 2, 1, '11a1 11a2'),
    'blt 46 SUBcnst': (45, 40, 0, 0, 5, 2, 1, '11a7 11a8'),
    # second milestone
    'blt 48 MULcnst': (16, 16, 0, 0, 0, 1, 1, MUL_WORDS + ' 141e / ' + MUL_WORDS +
                       ' 141f 1420 1426 1427 1428 1402 1424 1425 142b 142c 142d 142e 142f 1430'),
    'blt 49 DIVcnst': (23, 22, 0, 0, 1, 2, 1, '7 paths, sha1 b9344429b89a'),
    'pmi 27 GINT': (47, 7, 0, 0, 40, 2, 1, '0026 0018 / 0026 0018 0019 -> fail'),
}
# the SYNTHETIC sweep (--synth): {'kind cell': {label: count}} and the held
# words' answers where psi/kl0.py refuses ({'cell dividend': quotient}:
# divide_constant of a negative dividend; divisors 2 and 4 held, 3 and 10
# SYNTHETIC cells)
SYNTH_PINNED = {'blt 40 ADD 40010302': {'FINDING': 18, 'equal': 82},
 'blt 41 SUB 41000400': {'FINDING': 18, 'equal': 82},
 'blt 42 MUL 42010201': {'FINDING': 43, 'equal': 57},
 'blt 43 DIVIDE 43010201': {'REFUSED': 70, 'equal': 30},
 'blt 45 ADDcnst 45030103': {'FINDING': 1, 'equal': 25},
 'blt 46 SUBcnst 46020107': {'FINDING': 1, 'equal': 25},
 'blt 48 MULcnst 48000700': {'FINDING': 5, 'equal': 21},
 'blt 48 MULcnst 48030404': {'FINDING': 5, 'equal': 21},
 'blt 48 MULcnst 48031404': {'FINDING': 7, 'equal': 19},
 'blt 49 DIVcnst 49000300': {'REFUSED': 11, 'equal': 15},
 'blt 49 DIVcnst 49000a00': {'REFUSED': 11, 'equal': 15},
 'blt 49 DIVcnst 49030203': {'REFUSED': 11, 'equal': 15},
 'blt 49 DIVcnst 49030403': {'REFUSED': 11, 'equal': 15},
 'pmi 27 GINT 2700ffff': {'equal': 26},
 'pmi 27 GINT 27010005': {'equal': 26}}
SYNTH_REFUSED_PINNED = {'43010201 -1': 0,
 '43010201 -1073741825': -8,
 '43010201 -2147483648': -17,
 '43010201 -7': 0,
 '43010201 0': 'STOP 1482: CNDF 7 EM1 11: flag sw01, value not given',
 '43010201 1': 0,
 '43010201 1073741824': 0,
 '43010201 123456789': 0,
 '43010201 2147483647': -1,
 '43010201 7': 0,
 '49000300 -1': 0,
 '49000300 -10': -3,
 '49000300 -100': -33,
 '49000300 -123456789': -41152263,
 '49000300 -2': 0,
 '49000300 -2147483647': -715827882,
 '49000300 -2147483648': -715827882,
 '49000300 -3': -1,
 '49000300 -32768': -10922,
 '49000300 -65536': -21845,
 '49000300 -7': -2,
 '49000a00 -1': 0,
 '49000a00 -10': -1,
 '49000a00 -100': -10,
 '49000a00 -123456789': -12345678,
 '49000a00 -2': 0,
 '49000a00 -2147483647': -214748364,
 '49000a00 -2147483648': -214748364,
 '49000a00 -3': 0,
 '49000a00 -32768': -3276,
 '49000a00 -65536': -6553,
 '49000a00 -7': 0,
 '49030203 -1': 0,
 '49030203 -10': -5,
 '49030203 -100': -50,
 '49030203 -123456789': -61728394,
 '49030203 -2': -1,
 '49030203 -2147483647': -1073741823,
 '49030203 -2147483648': -1073741824,
 '49030203 -3': -1,
 '49030203 -32768': -16384,
 '49030203 -65536': -32768,
 '49030203 -7': -3,
 '49030403 -1': 0,
 '49030403 -10': -2,
 '49030403 -100': -25,
 '49030403 -123456789': -30864197,
 '49030403 -2': 0,
 '49030403 -2147483647': -536870911,
 '49030403 -2147483648': -536870912,
 '49030403 -3': 0,
 '49030403 -32768': -8192,
 '49030403 -65536': -16384,
 '49030403 -7': -1}
PINNED_TOTAL = (24718, 98, 1489)     # executed, kinds executed, executed with a form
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
}


def pin_state(rows):
    """{kind: (run, equal, differ, stop, shapes, shapes all equal, the held
    word paths of the equal samples)}, (executed, kinds executed, with a form)"""
    s, kinds = summary(rows)
    paths = collections.defaultdict(set)
    for (idx, sh), r in rows.items():
        for d in r['words']:
            paths[idx].add(d[len('words '):])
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
# after the sweep was widened to 15 cells and 4 rival readings were added):
# the pin keys each injection moves ('' = none).
INJ_OBSERVED = {
    'kl1_store': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, pmi 21 GVART, pmi 27 GINT, pmi a3 PVALT, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, synth refused',
    'start_low15': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'blt_class0': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, pmi 21 GVART, pmi 27 GINT, seq, total, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, synth pmi 27 GINT 27010201, synth refused',
    'opd_xy_swap': 'pmi 21 GVART, pmi a3 PVALT, pmi a7 PINT',
    'c16_unsigned': 'pmi a7 PINT, synth pmi 27 GINT 2700ffff',
    'int_tag1': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, pmi 27 GINT, pmi a7 PINT, seq, synth blt 40 ADD 40010302, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, synth refused',
    'twin_off_put_value_as_integer': 'pmi a3 PVALT',
    'opd_b_is_x': 'blt 40 ADD, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, seq, synth blt 40 ADD 40010302, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    's_cond_false': 'blt 40 ADD, blt 41 SUB, blt 45 ADDcnst, blt 46 SUBcnst, blt 48 MULcnst, blt 49 DIVcnst, seq, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 43 DIVIDE 43010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'c8_in_mdr1': 'blt 45 ADDcnst, blt 46 SUBcnst, seq, synth blt 46 SUBcnst 46020107',
    'no_scope_guard': '',
    'opaque_guard_off': 'pmi 21 GVART',
    'tgt_52c0': 'pmi 27 GINT, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'tgt_col_tdpf': 'pmi 27 GINT, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'tgt_none': 'pmi 27 GINT, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'cnd5_ne': 'pmi 27 GINT, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'leave_off': 'pmi 27 GINT, synth blt 40 ADD 40010302, synth blt 41 SUB 41000400, synth blt 42 MUL 42010201, synth blt 45 ADDcnst 45030103, synth blt 46 SUBcnst 46020107, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'seed_stale_off': 'blt 49 DIVcnst, pmi 27 GINT, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005, synth refused',
    'mul_cnd1_off': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'mul_shift_off': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'mul_jr_off': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'div_prior_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'div_shift_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'div_alf_ovf_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'div_const_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'div_j1_off': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'gint_form_off': 'pmi 27 GINT, total, synth pmi 27 GINT 2700ffff, synth pmi 27 GINT 27010005',
    'mul_cnd1_borrow': 'blt 48 MULcnst, synth blt 42 MUL 42010201, synth blt 48 MULcnst 48000700, synth blt 48 MULcnst 48030404, synth blt 48 MULcnst 48031404',
    'div_prior_plus1': 'blt 49 DIVcnst, synth blt 43 DIVIDE 43010201, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
    'div_alf_ovf_false': '',
    'c8_in_mdr1_muldiv': 'blt 48 MULcnst, blt 49 DIVcnst, synth blt 49 DIVcnst 49000300, synth blt 49 DIVcnst 49000a00, synth blt 49 DIVcnst 49030203, synth blt 49 DIVcnst 49030403, synth refused',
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
        sy, srows = synth(samples)
        sy = {k: dict(v) for k, v in sy.items()}
        for k in sorted(set(sy) | set(SYNTH_PINNED)):
            if sy.get(k) != SYNTH_PINNED.get(k):
                bad.append('synth %s: got %r, pinned %r' % (k, sy.get(k), SYNTH_PINNED.get(k)))
        ref = refused_answers(srows)
        if ref != SYNTH_REFUSED_PINNED:
            bad.append('synth refused: got %r, pinned %r' % (ref, SYNTH_REFUSED_PINNED))
        for b in bad:
            print('FAIL kl0_check ' + b)
        if not bad:
            print('PASS kl0_check: %d samples run, %d equal, %d differ, %d FINDING, %d stop (%s);'
                  ' lockstep %s @%x %d/%d, %s; SYNTHETIC %d cases: %s' % (
                      sum(v[0] for v in got.values()), sum(v[1] for v in got.values()),
                      sum(v[2] for v in got.values()), sum(v[3] for v in got.values()),
                      sum(v[4] for v in got.values()),
                      ', '.join('%s %d/%d' % (k.split()[2], v[1], v[0]) for k, v in sorted(got.items())),
                      seq[0][0], seq[0][1], seq[0][3], seq[0][2], seq[0][4],
                      sum(sum(v.values()) for v in sy.values()),
                      ', '.join('%s %d' % (lab, sum(v.get(lab, 0) for v in sy.values()))
                                for lab in ('equal', 'FINDING', 'REFUSED', 'DIFFER', 'STOP'))))
        return 1 if bad else 0
    table(rows)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
