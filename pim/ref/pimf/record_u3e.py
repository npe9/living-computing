#!/usr/bin/env python3
"""Record ref/pu's state at every instruction boundary of the u3e run
(ref/pu/u3e_ipl.py, ipl_loader:load/4 on the held microcode), once, to a
file, so that pimf_vs_u3e.py compares against it without re-running the
held words per check.

    python3 ref/pimf/record_u3e.py [OUT]     default: ref/pimf/u3e_boundaries.pkl (gitignored)

Read-only with respect to ref/pu and u3_goals: it runs u3e_ipl's own run
(U3.run, prog 'ipl', the pinned 1136/1157) and only wraps PU.run and
setup.setup to take copies.  The recorded run must still give u3e_ipl's
pin; the recorder checks that and refuses otherwise.

The record (a dict, pickled):
  boot   the state after the boot (the first instruction's pre-state,
         before the harness's per-instruction writes), full
  steps  one entry per instruction ref/pu RAN: dict(k, pc, cell, name,
         pre (the state after the harness's per-instruction writes and
         the set-up form, a diff against the previous post), post (a
         diff against pre), words, stop)
  ok     u3e's matched (k, base) list (out['ok_steps'])
State = dict(r, w, an, wr, sreg, flags, mem); a diff = same keys, each
{key: value or DEL}.
"""
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pu'))
import u3e_ipl  # noqa: E402
import u3_goals as U3  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402

DEL = 'DEL'
PARTS = ('r', 'w', 'an', 'wr', 'sreg', 'flags', 'mem')


def snap(p):
    return {k: dict(getattr(p, k)) for k in PARTS}


def diff(a, b):
    """b relative to a."""
    out = {}
    for k in PARTS:
        x, y = a[k], b[k]
        d = {}
        for key, v in y.items():
            if key not in x or x[key] is not v and x[key] != v:
                d[key] = v
        for key in x:
            if key not in y:
                d[key] = DEL
        out[k] = d
    return out


def apply(s, d):
    for k in PARTS:
        t = s[k]
        for key, v in d[k].items():
            if v == DEL:
                t.pop(key, None)
            else:
                t[key] = v


def apply_state(st, d):
    """a recorded diff applied to a state.State (r, an, mem; W1f, istr)"""
    for part in ('r', 'an', 'mem'):
        t = getattr(st, part)
        for key, v in d[part].items():
            if v == DEL:
                t.pop(key, None)
            else:
                t[key] = v
    for key, v in d['flags'].items():
        if v == DEL:
            st.flags.pop(key, None)
        else:
            st.flags[key] = v
    if 0x1f in d['w']:
        st.w1f = d['w'][0x1f]
    if 'istr' in d['sreg']:
        st.istr = d['sreg']['istr']


def plain(v):
    """Poison values (STALE, UNKNOWN) as their names, for pickling."""
    if isinstance(v, PU._Poison):
        return 'POISON:%s' % v
    return v


def plaind(d):
    return {k: {kk: plain(v) for kk, v in d[k].items()} for k in PARTS}


def record(old_order=False):
    """old_order: u3e_ipl's second run, the old boot (START's network
    set-up 20a8-20c0 skipped, OURS order; u3e_ipl.IPL_OLD_ORDER_PINNED),
    the only one that reaches instructions 476-1157 since the owner's
    "Follow firmware" (2026-12-07)."""
    rec = {'boot': None, 'steps': []}
    pinned = u3e_ipl.IPL_OLD_ORDER_PINNED if old_order else u3e_ipl.IPL_PINNED
    full = 'ipl' in U3.START_FULL_PROGS
    if old_order:
        U3.START_FULL_PROGS.discard('ipl')
    cur = {}
    orig_setup, orig_run = SU.setup, PU.PU.run
    state = {'last': None, 'armed': None}

    def setup(pu, name):
        if rec['boot'] is None:
            rec['boot'] = None
        s = snap(pu)
        if state['last'] is None:
            state['last'] = s
            rec['boot'] = plaind({k: s[k] for k in PARTS})
            pre_d = {k: {} for k in PARTS}
        else:
            pre_d = None
        try:
            start = orig_setup(pu, name)
        except Exception:
            state['armed'] = None
            raise
        s2 = snap(pu)
        if pre_d is None:
            pre_d = diff(state['last'], s2)
        else:
            pre_d = diff(s, s2)
        state['armed'] = dict(name=name, ir=pu.ir, pc=pu.pc, pre=s2, pre_d=pre_d,
                              n0=len(pu.trace))
        return start

    def run(self, upc, limit=2000):
        a = state['armed']
        if a is None:
            return orig_run(self, upc, limit)
        state['armed'] = None
        stop = None
        try:
            return orig_run(self, upc, limit)
        except PU.Unmodelled as e:
            stop = str(e)
            raise
        finally:
            s3 = snap(self)
            rec['steps'].append(dict(pc=a['pc'], cell=a['ir'], name=a['name'],
                                     pre=plaind(a['pre_d']), post=plaind(diff(a['pre'], s3)),
                                     words=len(self.trace) - a['n0'], stop=stop,
                                     path=tuple(u for u, _ in self.trace[a['n0']:])))
            state['last'] = s3

    SU.setup = setup
    PU.PU.run = run
    import contextlib
    import io
    buf = io.StringIO()
    U3.PARAM_OURS[u3e_ipl.VECTOR_LIMIT_N] = u3e_ipl.VECTOR_LIMIT[0]
    for k, v in zip(u3e_ipl.ATOM_SUPPLY_N, u3e_ipl.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(buf):
            out, n = U3.run(False, prog='ipl')
    finally:
        SU.setup, PU.PU.run = orig_setup, orig_run
        if full:
            U3.START_FULL_PROGS.add('ipl')
    lines = buf.getvalue().splitlines()
    # the step index k of each ran instruction, from u3_goals' own lines
    # (F3 (C) continued: 'fw K.J' lines are the firmware-order instructions
    # after u3e 1150's slit requeue, u3_goals.fw_segment; their k is the
    # string 'K.J')
    def kof(tok):
        return int(tok) if tok.isdigit() else tok
    ks = [kof(ln.split()[1]) for ln in lines
          if ln.split()[:1] and ln.split()[0] in ('ok', 'FAIL', 'STOP', 'fw')
          and ln.split()[1].replace('.', '', 1).isdigit()]
    # PROBE 202 (u3_goals.probe_segment, 2026-12-06): the probe's steps run
    # after the last pinned point on a cell no held source gives; they are
    # set aside by their own count (out['probe']['runs'], each probe step
    # whose held words started, a stopped or failed one too), never
    # compared by pimf
    npr = (out.get('probe') or {}).get('runs', 0)
    rec['probe'] = npr
    if npr:
        del rec['steps'][len(rec['steps']) - npr:]
    if out['matched'] != pinned['matched']:
        raise SystemExit('record_u3e: u3e matched %d, pinned %d' % (out['matched'],
                                                                 pinned['matched']))
    if out['stop'] and len(ks) == len(rec['steps']) + 1:
        ks = ks[:-1]                # the stop's set-up raised: nothing ran
    if len(ks) != len(rec['steps']):
        raise SystemExit('record_u3e: %d step lines, %d recorded runs' % (len(ks), len(rec['steps'])))
    for k, st in zip(ks, rec['steps']):
        st['k'] = k
    if out['stop'] and rec['steps'] and (rec['steps'][-1]['k'] == out['stop'][0]
                                         or rec['steps'][-1]['stop']):
        # the stop's held words ran part way (F3 (C): 1150 execute, 4cc0-4cc5)
        # before raising: not a boundary, not compared
        rec['steps'].pop()
    rec['ok'] = list(out['ok_steps'])
    rec['skipped'] = list(out['skipped'])
    rec['matched'] = out['matched']
    rec['stop'] = out['stop'] and out['stop'][:3]
    return rec


def source_hash():
    """sha1 of the sources the record depends on (ref/pu, ref/pimm/pimm.py,
    asm/): a record with another hash is stale."""
    import hashlib
    h = hashlib.sha1()
    root = os.path.join(HERE, '..', '..')
    for d in ('ref/pu', 'ref/pimm', 'asm'):
        for f in sorted(os.listdir(os.path.join(root, d))):
            if f.endswith('.py'):
                with open(os.path.join(root, d, f), 'rb') as fh:
                    h.update(f.encode() + fh.read())
    with open(os.path.abspath(__file__), 'rb') as fh:      # this recorder itself
        h.update(fh.read())
    return h.hexdigest()


def load(path=None, quiet=False, old_order=False):
    """The record, re-recorded when missing or stale (source_hash);
    old_order: the old boot's (record's old_order), cached apart."""
    path = path or (DEFAULT_OLD if old_order else DEFAULT)
    want = source_hash()
    if os.path.exists(path):
        with open(path, 'rb') as f:
            rec = pickle.load(f)
        if rec.get('hash') == want:
            return rec
    rec = record(old_order)
    rec['hash'] = want
    # written to a private file, then renamed: parallel runners (the
    # families check) re-record at once after a source change, and one
    # used to read another's half-written file (F4 twenty-ninth)
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'wb') as f:
        pickle.dump(rec, f, protocol=4)
    os.replace(tmp, path)
    if not quiet:
        print('record_u3e: re-recorded %d instructions -> %s' % (len(rec['steps']), path))
    return rec


DEFAULT = os.path.join(HERE, 'u3e_boundaries.pkl')
DEFAULT_OLD = os.path.join(HERE, 'u3e_boundaries_old_order.pkl')


def main(argv):
    path = argv[1] if len(argv) > 1 else DEFAULT
    t = time.time()
    rec = record()
    rec['hash'] = source_hash()
    with open(path, 'wb') as f:
        pickle.dump(rec, f, protocol=4)
    print('record_u3e: %d instructions ran, %d matched, stop %s, %.1f s -> %s'
          % (len(rec['steps']), rec['matched'], rec['stop'], time.time() - t, path))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
