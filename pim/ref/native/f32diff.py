#!/usr/bin/env python3
"""The native float rounding against pimm.py's (OURS, multicore_plan.md S2):
random and edge cases of pimm.f32_op (add, subtract, multiply, divide)
and pimm.int_to_f32, written as lines `fn a b want` and checked by the
binary (`pimnative f32diff FILE`), which prints the lines it rounds
otherwise.  Exit status the binary's: 0 when none differ.

    python3 -I ref/native/f32diff.py [N] [--seed S]

N cases of f32_op (default 200000) and N/4 of int_to_f32; measured
2026-12-10: 250,000 cases, 0 differ.  No checkpoint needed.
"""
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402

BINARY = os.environ.get('PIMNATIVE_BIN') or os.path.join(HERE, 'target', 'release', 'pimnative')
EDGE = [0, 0x80000000, 1, 0x80000001, 0x7fffff, 0x800000, 0x7f7fffff, 0xff7fffff, 0x7f800000, 0xff800000,
        0x7fc00000, 0x7f800001, 0x3f800000, 0xbf800000, 0x40000000, 0x3f000000, 0x33800000, 0x4b800000,
        0x00400000]


def single(r):
    x = r.random()
    if x < 0.2:
        return r.choice(EDGE)
    if x < 0.5:
        return r.getrandbits(32)
    # exponents near one another, where the rounding is all in play
    return r.choice([0, 0x80000000]) | r.randint(100, 150) << 23 | r.getrandbits(23)


def cases(n, seed):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        fn = r.randint(0, 3)
        a, b = single(r), single(r)
        if r.random() < 0.3:
            b = (a & 0xff800000) | r.getrandbits(23) if r.random() < 0.5 else a ^ r.getrandbits(3)
        got = pimm.f32_op(fn, a, b)
        out.append('%d %x %x %s' % (fn, a, b, '-' if got is None else '%x' % got))
    for _ in range(n // 4):
        i = r.choice([r.getrandbits(32), r.getrandbits(25), r.randint(-70000000, 70000000) & 0xffffffff])
        s = i - (1 << 32) if i >= 1 << 31 else i
        out.append('4 %x 0 %x' % (i, pimm.int_to_f32(s)))
    return out


def main(argv):
    n = int(argv[0]) if argv and argv[0].isdigit() else 200000
    seed = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 7
    with tempfile.NamedTemporaryFile('w', suffix='.f32', delete=False) as f:
        f.write('\n'.join(cases(n, seed)) + '\n')
    try:
        return subprocess.run([BINARY, 'f32diff', f.name]).returncode
    finally:
        os.remove(f.name)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
