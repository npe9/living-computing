#!/usr/bin/env python3
"""Lockstep: the hash instruction, the held firmware's function.

    python3 ref/pimm/lockstep_hash.py --script FILE     write the script
    sim_pimm_driver | python3 ref/pimm/lockstep_hash.py compare

hash(X, ^Value, ^NewX), 22:F6, run through its stub (asm/pimm_stubs.py)
on each kind of X both models hash.  The function is the held
firmware's (pimm.MEkbn image 2, entry 26e1): ref/pu/check_hash.py runs
that routine against pimm.py's i_hash arm by arm (U3e sixteenth step,
2026-12-03).  This test carries the same arms to the Bluespec core
(bsv/PimmStages.bsv op_hash):

  short         an integer, an atom, a list, a vector of three, the
                string "abc" (8-bit): the arms PDSS's function also has
  long vector   new_vector(8, V), then hash(V): 8, the first length cell
                (firmware 26d4-26e8; the vector box's info)
  code, module, shoen record
                a code (ipl_pool:hash/3), a module object (ipl_pool) and
                a cell tagged as a shoen record (SHREC, OURS: only its
                tag is read): 0 (firmware 26dc-26de, 26e0)

Checked: each Value is the firmware's (the expected numbers in check(),
from check_hash.py's arms), and NewX is the long vector itself (its 8
elements unbound, shown as 0).

Observed fault injections into the Bluespec (2026-12-03), restored:
  bHashL writes 0 (the long vector's size lost)   long vector, line 49
                                                (R 3: 8 vs 0)
  COD / MOD / SHREC give their value, not 0      code, module, shoen
                                                record, line 18 (the code)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import driver  # noqa: E402
import pimm  # noqa: E402

PINNED = dict(parts=3, lines=297)
I = lambda v: (pimm.INT, v)                        # noqa: E731


def script():
    im = pimm.kbndis.Image()
    names = {name: n for n, name in im.sym.items()}
    stubs = pimm.Machine().stubs
    s = driver.Script()

    def h(x_slot, out):
        s.newvar(out)
        s.newvar(out + 1)
        s.arg(1, x_slot)
        s.arg(2, out)
        s.arg(3, out + 1)
        s.spawn(stubs['hash']['addr'], 3)
        s.run()
        s.out(out)

    s.label('short')
    s.normal = names['normal']
    s.setslot(0, I(12345))
    h(0, 10)
    s.setslot(0, (pimm.ATOM, names['normal']))
    h(0, 10)
    s.cons(1, 2, I(1), (pimm.ATOM, 0))
    h(1, 10)
    s.vector(1, 2, [I(1), I(2), I(3)])
    h(1, 10)
    s.string(1, 8, [ord(c) for c in 'abc'])
    h(1, 10)

    s.label('long vector')
    s.argc(1, I(8))
    s.newvar(1)
    s.arg(2, 1)
    s.spawn(stubs['new_vector']['addr'], 2)
    s.run()
    h(1, 10)
    s.out(11)

    s.label('code, module, shoen record')
    s.setslot(0, (pimm.COD, im.load + pimm.predicate(im, 'ipl_pool', 'hash/3')))
    h(0, 10)
    s.setslot(0, (pimm.MOD, im.load + [x for x in im.mods if x['name'] == 'ipl_pool'][0]['addr']
                  + 1))
    h(0, 10)
    s.setslot(0, (pimm.SHREC, im.load))
    h(0, 10)
    return s


def string_code(text):
    """The firmware's code for an 8-bit string (check_hash.py's arm):
    the word count plus a mix of the first and last words."""
    ws = [0] * ((len(text) + 3) // 4)
    for i, c in enumerate(text):
        ws[i // 4] |= ord(c) << (24 - 8 * (i % 4))
    h = len(ws)
    a, b = ws[0], ws[-1]
    h += a + (a >> 16) + (a >> 24) + (b << 1) + (b >> 15) + (b >> 23)
    return h & 0xffffffff


def check(s, m):
    outs = {}
    for label, w in s.outs:
        outs.setdefault(label, []).append(None if m.unbound(w) else m.term(w))
    abc = string_code('abc')
    abc = abc - (1 << 32) if abc >> 31 else abc
    exp = {'short': [12345, s.normal, -1, 3, abc],
           'long vector': [8, (0,) * 8],
           'code, module, shoen record': [0, 0, 0]}
    return [(k, outs.get(k), v) for k, v in exp.items() if outs.get(k) != v]


def main(argv):
    s = script()
    if '--script' in argv:
        s.write(argv[argv.index('--script') + 1])
        return 0
    if '--reference' in argv:
        parts = dict(s.play())
        print(check(s, s.machine), sum(len(v) for v in parts.values()))
        return 0
    ok, m = driver.compare(s, sys.stdin, 'pimm lockstep hash',
                           dict(parts=PINNED['parts'], lines=PINNED['lines']))
    if not ok:
        return 1
    bad = check(s, m)
    if bad:
        print('pimm lockstep hash: FAIL %r' % (bad[:3],))
        return 1
    print('pimm lockstep hash: PASS (the hash instruction on the Bluespec core, %d trace lines '
          'identical to the reference model: the short arms, a long vector of 8 (its length), '
          'a code, a module and a shoen record (0), as the held firmware gives them)'
          % s.counts['lines'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
