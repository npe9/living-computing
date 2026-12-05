#!/usr/bin/env python3
"""KL1-B instruction census of pimm.py's boot (read-only wrapper).

    python3 census.py OUT.pkl -- <longrun_ipl.py argv...>

Wraps every Machine.i_* method (depth-guarded: an i_ called from another
i_ is not counted) and counts, per phase (script / link / go), per
(pimm name, tag, opcode byte): count, first index; per (name, tx, ty,
deref ty): count, first index.  Phase 'script' is the script-making run
of --reference (not counted, a re-run of the link); 'link' is s.play
(ipl_loader:load/4, the same start as u3e_ipl); 'go' go_pimos1 on.
"""
import os
import pickle
import sys
import time

PIM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
sys.path.insert(0, os.path.join(PIM, 'asm'))
import pimm  # noqa: E402
import longrun_ipl as lr  # noqa: E402

OUT = sys.argv[1]
ARGV = sys.argv[sys.argv.index('--') + 1:]

OPREG = ('wait_atom', 'get_atom', 'put_atom')  # register in the opcode's low 5 bits
ST = {'phase': 'script', 'depth': 0}
STATS = {}          # phase -> dict(n=, kinds={key: [count, first]}, shapes={key: [count, first]})


def phase_stats(p):
    s = STATS.get(p)
    if s is None:
        s = STATS[p] = dict(n=0, kinds={}, shapes={}, t0=time.time())
    return s


def wrap(name, fn):
    def w(self, pc, x, y, z, c16):
        if ST['depth'] or ST['phase'] == 'script':
            ST['depth'] += 1
            try:
                return fn(self, pc, x, y, z, c16)
            finally:
                ST['depth'] -= 1
        s = phase_stats(ST['phase'])
        i = s['n']
        s['n'] = i + 1
        try:
            t, v = self.cells[pc]
            key = (name, t, (v >> 24) & 255)
        except Exception:
            key = (name, None, None)
        k = s['kinds'].get(key)
        if k is None:
            s['kinds'][key] = [1, i, pc]
        else:
            k[0] += 1
        reg = self.reg
        rx = (self.cells[pc][1] >> 24) & 31 if name in OPREG else x
        try:
            wx = reg[rx]
            tx = wx[0]
            dtx = self.deref(wx)[0] if tx & ~1 == pimm.REF else None
        except Exception:
            tx = dtx = None
        try:
            wy = reg[y]
            ty = wy[0]
            dty = self.deref(wy)[0] if ty & ~1 == pimm.REF else None
        except Exception:
            ty = dty = None
        sk = (name, tx, dtx, ty, dty)
        k = s['shapes'].get(sk)
        if k is None:
            s['shapes'][sk] = [1, i]
        else:
            k[0] += 1
        ST['depth'] += 1
        try:
            return fn(self, pc, x, y, z, c16)
        finally:
            ST['depth'] -= 1
    w.__name__ = fn.__name__
    return w


for attr in list(vars(pimm.Machine)):
    if attr.startswith('i_') and callable(getattr(pimm.Machine, attr)):
        setattr(pimm.Machine, attr, wrap(attr[2:], getattr(pimm.Machine, attr)))

oscript, ogo = lr.script, lr.go


def script(files):
    ST['phase'] = 'script'
    r = oscript(files)
    ST['phase'] = 'link'
    return r


def go(*a, **k):
    ST['phase'] = 'go'
    return ogo(*a, **k)


lr.script, lr.go = script, go


def dump():
    with open(OUT, 'wb') as f:
        pickle.dump(STATS, f)


T0 = time.time()
rc = 1
try:
    if '--load' in ARGV:
        ST['phase'] = 'go'
    rc = lr.main(['longrun_ipl.py'] + ARGV)
finally:
    for p, s in STATS.items():
        s['secs'] = time.time() - s['t0']
    dump()
    print('census: %s, %.0fs' % ({p: s['n'] for p, s in STATS.items()}, time.time() - T0),
          file=sys.stderr)
sys.exit(rc)
