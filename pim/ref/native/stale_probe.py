"""A read-only probe of pimm.py's park (OURS, S4; ref/pimm is not edited,
only patched in this process): count the binds in pimm.Machine that wake
a SUSPENDED goal still on a parked list of its shoen chain (the case
src/machine.rs bind_base skips, multicore_plan.md section 7 item 7), and,
as the positive control, every park taken_check makes and how many of
them parked() below recognises.  Nothing the script prints changes.

    python3 ref/native/stale_probe.py ref/pimm ref/pimm/lockstep_shoen3.py --reference

OBSERVED 2026-12-10 (stderr's STALE_PROBE line):
  lockstep_shoen.py   stale 0, hooked binds 74, parks 16 of 16 recognised
  lockstep_shoen2.py  stale 0, hooked binds 90, parks 11 of 11 recognised
  lockstep_shoen3.py  stale 0, hooked binds 230, parks 36 of 36 recognised
"""
import atexit
import runpy
import sys
pimm_dir = sys.argv[1]
sys.path.insert(0, pimm_dir)
import pimm  # noqa: E402
from pimm_layout import S_GOAL, S_NEXT, G_STATUS, G_LINK, SH_GOAL, SH_PARENT  # noqa: E402
N = {'stale': 0, 'hooked_binds': 0}
orig = pimm.Machine.bind


def parked(m, g, st):
    if st >> 2 == 0:
        return False
    sh = m.load + (st >> 2)
    while sh:
        p = m.mem[sh + SH_GOAL][1]
        n = 0
        while p and n < 1 << 24:
            if p == g:
                return True
            p = m.mem[p + G_LINK][1]
            n += 1
        sh = m.mem[sh + SH_PARENT][1]
    return False


def bind(self, ref, w):
    old = self.mem[ref[1]]
    if old[0] & ~1 == pimm.HOOK:
        N['hooked_binds'] += 1
        s = old[1]
        while s:
            g = self.mem[s + S_GOAL][1]
            st = self.mem[g + G_STATUS][1]
            if st & 3 == pimm.SUSPENDED and parked(self, g, st):
                N['stale'] += 1
            s = self.mem[s + S_NEXT][1]
    return orig(self, ref, w)


pimm.Machine.bind = bind
N['parks'] = 0
N['parks_recognised'] = 0
orig_tc = pimm.Machine.taken_check


def taken_check(self, g):
    """the positive control: every park, then parked() must find the goal"""
    r = orig_tc(self, g)
    if r == 'park':
        N['parks'] += 1
        st = self.mem[g + G_STATUS][1]
        if st & 3 == pimm.SUSPENDED and parked(self, g, st):
            N['parks_recognised'] += 1
    return r


pimm.Machine.taken_check = taken_check
atexit.register(lambda: print('STALE_PROBE %s: %r' % (sys.argv[0], N), file=sys.stderr))
script = sys.argv[2]
sys.argv = [script] + sys.argv[3:]
runpy.run_path(script, run_name='__main__')
