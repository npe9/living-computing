#!/usr/bin/env python3
"""The reference models alone, one PE (pimm.py) and the multi-PE model
(pimm_pe.py, a System of one PE): calculate_priority_from_minimum's
value against the held firmware's.

    python3 ref/pimm/ref_prio_min.py      ends `ref prio min: PASS ...`

calculate_priority_from_minimum(X, ^Y), 22:ED r_r, X in 0..4096 (PIMOS
manual e-builtin.tex).  The formula is VPIM's (HELD-SOURCE, vpim.tar.Z,
docs/nonlocal/MANIFEST.md; src/interpreter/klb_body_blt_cont.psl.c
1137-1142, 1191-1201): Y = low + ((high - low) >> 12) * X, the shift
logical, 32 bits, high / low the current foster parent's cells 9 / 10.
The held firmware runs the same (ref/pu/readme/u3e.md "U3e, twentieth
step": 1dda-1de8 and the radix-16 multiply 1d92-1da9 on the held words),
on the boot's foster parent, cells 9 / 10 = ffffffff / 0 (20f5-20f7).
pimm.py has no shoen ranges (create_shoen drops them), so it takes the
boot's range for every goal (PRIO_HIGH / PRIO_LOW): Y = X * fffff.

The code, three cells in the heap of a bare machine of each model:
  p(X, Y) :- true | calculate_priority_from_minimum(X, Z), Y = Z.
      calculate_priority_from_minimum r0, r2; get_value r2, r1; proceed
The parts:
  X = 3800    ed7ff128   the firmware's own value (u3e_ipl 1131, PRINTED
                         in the twentieth step's "Values")
  X = 100     063fff9c   the firmware's own value (u3_goals prio, 2)
  X = 0, 1, 4096         0, fffff, fffff000 (the formula's ends)
  X = 4097, -1           refused: pimm_pe.py the built-in, pimm.py (since
                         2027-01-01) its range_overflow, no shoen to take it
  X unbound              waits; X = 3800 bound later: ed7ff128

Observed fault injections (each into a private copy of ref/pimm, this
script run on it, 2026-12-05; the failures listed are all of them):
  Y = X (the old OURS range 0..4096)     X = 3800, 100, 1, 4096 and the
                                         late X, each model (10 lines)
  shift by 11 (not VPIM's 12)            X = 3800, 100, 1 and the late X,
                                         each model (8 lines; 4096 gives
                                         fffff000 either way, 32 bits)
  the range high - low taken as high     none: low is 0 (NOT caught, as
    (low not subtracted)                 on the firmware's run: the boot's
                                         low is 0)
The Bluespec core (bsv/PimmStages.bsv) is checked against pimm.py by
the pimm lockstep (file, load: the image's two sites, X 3800 and 3900).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import pimm_pe  # noqa: E402

I = lambda v: (pimm.INT, v & 0xffffffff)           # noqa: E731
PCODE = [(0x22, 0xed << 24 | 0 << 16 | 2 << 8),    # calculate_priority_from_minimum r0, r2
         (0x23, 0xbc << 24 | 2 << 16 | 1 << 8),     # get_value r2, r1
         (0x23, 0x60 << 24)]                        # proceed
PNAMES = ['calculate_priority_from_minimum', 'get_value', 'proceed']
CASES = ((3800, 0xed7ff128), (100, 0x063fff9c), (0, 0), (1, 0xfffff), (4096, 0xfffff000),
         (4097, None), (-1, None))


def pe():
    return pimm_pe.System(pimm.Machine(), 1).pes[0]


def place(m, code, names):
    a = m.alloc(len(code))
    for i, c in enumerate(code):
        m.mem[a + i] = c
    pc = a - m.load
    got = [m.opname(pc + i) for i in range(len(names))]
    assert got == names, got
    return pc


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


def value(m, w):
    w = m.deref(w)
    return None if m.unbound(w) else w


def check(name, make):
    bad = []
    m = make()
    pc = place(m, PCODE, PNAMES)
    for x, want in CASES:
        y = m.new_var()
        out = go(m, pc, [I(x), y])
        if want is None:
            # pimm.py since 2027-01-01 raises range_overflow (tag bit
            # 16+1, 20000h), which no shoen of a bare machine accepts;
            # pimm_pe.py still refuses the built-in itself
            if not (out or '').startswith(('refused: calculate_priority_from_minimum of %d' % x,
                                           'refused: an exception (tag 20000) no shoen accepts')):
                bad.append((name, 'X = %d' % x, value(m, y), out))
        elif value(m, y) != I(want) or out is not None:
            bad.append((name, 'X = %d' % x, value(m, y), out))
    x, y = m.new_var(), m.new_var()
    out = go(m, pc, [x, y])
    if value(m, y) is not None:
        bad.append((name, 'X unbound, waiting', value(m, y), out))
    m.unify(x, I(3800))
    out = go(m, None, [])
    if value(m, y) != I(0xed7ff128) or out is not None:
        bad.append((name, 'X bound late to 3800', value(m, y), out))
    return bad, len(CASES) + 1


def main():
    bad, n = [], 0
    for name, make in (('pimm.py', pimm.Machine), ('pimm_pe.py', pe)):
        b, k = check(name, make)
        bad += b
        n += k
    for b in bad:
        print('FAIL', *b)
    print('ref prio min: %s (calculate_priority_from_minimum = low + ((high - low) >> 12) * X on '
          'the boot\'s range ffffffff / 0, VPIM\'s formula and the held firmware\'s values '
          'ed7ff128 for 3800, 063fff9c for 100; %d parts on each of pimm.py and pimm_pe.py)'
          % ('FAIL' if bad else 'PASS', n // 2))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
