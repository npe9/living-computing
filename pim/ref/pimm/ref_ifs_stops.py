#!/usr/bin/env python3
"""The reference models alone, one PE (pimm.py) and the multi-PE model
(pimm_pe.py, a System of one PE): the IFS sweep's one-row model stops
of 2026-11-28 (docs/ifs_apps.md 4), after ref_prio_list.py's.

    python3 ref/pimm/ref_ifs_stops.py      ends `ref ifs stops: PASS ...`

1. `clause_info` (dpool: `clause_info at ..`), 23:1B c24, one cell
   (library/assembler/inst_tab.kl1 29, klb_opr.kl1 50-54; the
   firmware's decode table has an entry, asm/psdpim.py --table 3; in
   dpool.sav the next instruction one cell on).  The compiler writes it with
   compile:profile on, before a clause's execute or proceed
   (library/compiler/com3.kl1 315-331): the committed clause's number,
   reported only in a trace exception's DebugInfo (PIMOS manual
   e-shoen.tex 691-693).  No goal is traced here: it does nothing
   (INFERENCE).

The code, cells in the heap of a bare machine of each model:
  c(R, S) :- true | R = 1, S = 2, with clause_info before each unify:
      clause_info 3; get_integer r0, 1; clause_info 4; get_integer r1, 2;
      proceed
The parts, worked by hand:
  c(R, S)                      R = 1, S = 2, one reduction

Observed fault injections (each into a private copy of ref/pimm/pimm.py,
this script run on it, the copy restored from a backup and cmp'd,
2026-11-28; the failures listed are all of them):
  clause_info not there (the sweep's    c(R, S) refused, `clause_info at
    stop)                               ..`, each model (2 lines)
  clause_info two cells long            c(R, S): R and S unbound (each
                                        get_integer after it skipped),
                                        each model (2 lines)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import pimm_pe  # noqa: E402

I = lambda v: (pimm.INT, v & 0xffffffff)           # noqa: E731
KLB = 0x23


def klb(op, x=0, y=0, c16=0):
    return (KLB, op << 24 | x << 16 | (y << 8 if y else c16 & 0xffff))


CCODE = [(KLB, 0x1b << 24 | 3),              # clause_info 3
         klb(0xb9, 0, c16=1),                # get_integer r0, 1
         (KLB, 0x1b << 24 | 4),              # clause_info 4
         klb(0xb9, 1, c16=2),                # get_integer r1, 2
         klb(0x60)]                          # proceed
CNAMES = ['clause_info', 'get_integer', 'clause_info', 'get_integer', 'proceed']



def pe():
    return pimm_pe.System(pimm.Machine(), 1).pes[0]


def place(m, code, names):
    a = m.alloc(len(code))
    for i, c in enumerate(code):
        m.mem[a + i] = c
    pc = a - m.load
    got = [m.opname(pc + i) for i, n in enumerate(names) if n]
    assert got == [n for n in names if n], got
    return pc


def term(m, w):
    w = m.deref(w)
    return None if m.unbound(w) else m.term(w)


def go(m, pc, args):
    """run to the end; the refusal's or the failure's text, or None"""
    try:
        m.run(pc, args)
    except pimm.Unimplemented as e:
        return 'refused: %s' % e
    except pimm.Fail as e:
        return 'failed: %s' % e
    except Exception as e:      # Suspend: goals left waiting
        return '%s: %s' % (type(e).__name__, e)
    return None


def vector(m, cells):
    w, a = m.vnew(len(cells))
    for i, c in enumerate(cells):
        m.mem[a + i] = c
    return w


def check(name, make):
    bad = []
    m = make()
    c = place(m, CCODE, CNAMES)
    r, s = m.new_var(), m.new_var()
    red = m.reductions
    out = go(m, c, [r, s])
    if out is not None or term(m, r) != 1 or term(m, s) != 2 or m.reductions - red != 1:
        bad.append((name, 'c(R, S)', term(m, r), term(m, s), m.reductions - red, out))

    return bad


def main():
    bad = []
    for name, make in (('pimm', pimm.Machine), ('pimm_pe', pe)):
        bad += check(name, make)
    if bad:
        print('ref ifs stops: FAIL %d: %r' % (len(bad), bad))
        return 1
    print('ref ifs stops: PASS (clause_info does nothing and is one cell; on pimm.py and '
          'pimm_pe.py, 2 parts)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
