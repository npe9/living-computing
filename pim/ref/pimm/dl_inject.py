#!/usr/bin/env python3
"""Deadlock detection's injections (pimm.py Machine.dl_*, docs/
pimm_semantics.md "Deadlock detection"): each a change to the detector,
made in this process only (the class's methods replaced before the
checkpoint is loaded and the programs forked), then oracle_suite's live
run of the named programs into DIR.  The files are not touched.

    pypy3 -I ref/pimm/dl_inject.py INJ[,INJ...] PROMPT.pkl DIR [--jobs N] [NAME ...]
        then python3 -I ref/pimm/oracle_suite.py --report DIR

The injections (OBSERVED 2026-12-04, the full table in docs/oracle_suite.md
"Injections"; t10-collect on the 25 dead/check jobs, the rest on all 138):
  t10 -> 4 SUSPENDS; t11 -> 2 SUSPENDS, 6 STOPS; t12 -> 2 DEADLOCK-DIFFERS,
  5 STOPS; t13 -> 3 SUSPENDS, 1 DEADLOCK-DIFFERS; t14 -> 3 SUSPENDS,
  1 DEADLOCK-DIFFERS; void -> 7 SUSPENDS, 1 DEADLOCK-DIFFERS; collect -> not
  caught; mrb, held -> 138 STOPS (false deadlock in PIMOS at 5,866);
  alone -> 138 STOPS (at 5,653); gcdrop -> not caught.

  t10 .. t14  that type not detected (Machine.dl_off)
  void        no variable made VOID by register 31 (dl_void a no-op)
  collect     collect_value makes no variable VOID (type 10 kept)
  mrb         the MRB not looked at (dl_kind, dl_held_once, dl_builtin
              take a marked reference as an unmarked one)
  held        a goal's holding of the variable not checked
              (dl_held_once always true)
  alone       "waits on it alone" not checked (dl_waiter ignores the
              table)
  gcdrop      the tables kept across a collection (pimm_gc.collect
              does not drop them)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pimm  # noqa: E402
import pimm_gc  # noqa: E402
import oracle_suite  # noqa: E402

M = pimm.Machine


def unmarked(w):
    return (w[0] & ~1, w[1]) if w[0] & ~1 == pimm.REF else w


def inject(name):
    if name in ('t10', 't11', 't12', 't13', 't14'):
        M.dl_off = (int(name[1:]),)
    elif name == 'void':
        M.dl_void = lambda self, w: None
    elif name == 'collect':
        real = M.dl_collect

        def dl_collect(self, w):
            if self.unbound(w) and self.mem[w[1]][0] == pimm.UNDF:
                return
            return real(self, w)
        M.dl_collect = dl_collect
    elif name == 'mrb':
        kind, blt = M.dl_kind, M.dl_builtin

        def held(self, args, var):
            ds = [self.deref(a) for a in args if a[0] & ~1 == pimm.REF]
            return sum(1 for d in ds if self.unbound(d) and d[1] == var) == 1
        M.dl_kind = lambda self, w: kind(self, unmarked(w))
        M.dl_held_once = held
        M.dl_builtin = lambda self, ops, dirs, vals, var: blt(self, ops, dirs, [unmarked(v) for v in vals], var)
    elif name == 'held':
        M.dl_held_once = lambda self, args, var: True
    elif name == 'alone':
        waiter = M.dl_waiter

        def dl_waiter(self, var):
            al = self.dl_tables()[1]
            s = self.mem[var][1]
            while s:
                g = self.mem[s + pimm.S_GOAL][1]
                if self.mem[g + pimm.G_STATUS][1] & 3 == pimm.SUSPENDED:
                    al.setdefault(g, var)
                s = self.mem[s + pimm.S_NEXT][1]
            return waiter(self, var)
        M.dl_waiter = dl_waiter
    elif name == 'gcdrop':
        def collect(m):
            keep = {k: m.__dict__[k] for k in ('_dl_void', '_dl_alone') if k in m.__dict__}
            r = getattr(m, 'Collector', pimm_gc.Collector)(m).run()
            m.__dict__.update(keep)
            return r
        pimm_gc.collect = collect
    else:
        raise SystemExit('dl_inject: no injection %r' % name)


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        return 2
    for name in a[0].split(','):
        inject(name)
    oracle_suite.run(a[1:])
    return oracle_suite.report([a[2]])


if __name__ == '__main__':
    sys.exit(main())
