#!/usr/bin/env python3
"""U3e sixteenth step: the held hash routine (entry 26e1) on ref/pu
against pimm.py's i_hash, arm by arm and on seeded random strings.

    python3 ref/pu/check_hash.py [-v] [--inject NAME]

hash(X, ^Value, ^NewX) is GMI 22:f6; its decode entry is 26e1 (nano-code
DFF 3, ODPF 0: no set-up, setup.FORMS['hash']).  26e1 loads A[x] itself,
26e3 sets up a case on its tag and 26e4 branches.  Owner decision
2026-12-03 ("Do recommended"): pimm.py takes the firmware's function.
This check is the evidence that it does: every case runs `hash 0, 1, 2`
from the same registers and memory in both models and compares A1 (the
code) and A2 (NewX).

  arms      one case per tag (00-3f but the REFs) and the shapes behind
            them: vectors of 0-6, long vectors (7, 9, lengths 9/8),
            strings of 0-3 words and four descriptor top bytes.  Each
            tag is either 'same' (pimm.py gives the firmware's value) or
            'loud' (pimm.py refuses; the firmware's value is printed and
            pinned, ARMS_LOUD).
  REF       A[x] a reference to an atom: the firmware takes 26c0 -> 0d87,
            the dereference (0dc2's cancel keeping MAR2, 0d95's ADF 3:
            pu.CANCEL_KEEP_MAR2_WORDS, ADF3_WORDS, U3e eighteenth step),
            then 26e3 / 26e4 / 26c2; compared with pimm.py's, which
            dereferences (until 2026-12-04 pinned as the stop at 0d95).
  random    RANDOM_N strings, seed RANDOM_SEED: word counts 0 .. 4095,
            random words, random descriptor top byte, MRB on or off.

Pinned (2026-12-03): 62 tags: 29 same, 33 loud; 13 shapes same; the REF
stop; 1000 random strings, all the same.  2026-12-04: the REF case the
same (A1 {INT, 99}, A2 {ATOM, 99}).

Injections (--inject NAME), OBSERVED 2026-12-03:
  pimm_b_shl2     pimm.py's b << 1 made b << 2: FAIL tags 0e, 0f, the three
                  string shapes, and 898 of the 1000 random strings (the
                  102 others are strings of no word)
  hash_shl_off    26f1 (shift_left) not modelled (pu.GSET_SHIFT_WORDS):
                  STOP 26f1 in the same five cases and the same 898 strings
  lvec_second     pimm.py's long vector reads the second length cell:
                  FAIL 'lvect 9/8' only
  code_value      pimm.py gives a code its value, not 0: FAIL tag 26 only
  cancel_keep_mar2_off  (2026-12-04) 0dc2's cancel leaves MAR2 STALE: the
                  REF case STOPs at 26e3 (case_tag_setup on MDR1: STALE)
The firmware is read from docs/nonlocal/psdpim.tar.Z (not in git).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402
import setup as SU  # noqa: E402
import pimm  # noqa: E402
import check_pu as C  # noqa: E402

A0 = 0xe0010000
STR = A0 + 0x40
VEC = A0 + 0x31
LVEC = A0 + 0x60
RANDOM_SEED, RANDOM_N = 16, 1000
# pimm.py refuses these tags (i_hash's comment); the firmware's value on the
# arms' memory, as observed: 26da (the value) directly or through 26df
# (its CNDF a on S1 select 0, not decided), 26d8 (EXFLT, 3)
ARMS_LOUD = {0x08: 'e0010031', 0x09: 'e0010031', 0x0a: 'e0010031', 0x0b: 'e0010031',
             0x0c: 'e0010031', 0x0d: 'e0010031', 0x20: 'e0010031', 0x21: 'e0010031',
             0x22: 'e0010031', 0x23: 'e0010031', 0x24: 'e0010031', 0x25: 'e0010031',
             0x28: 'e0010031', 0x29: 'e0010031', 0x2a: 'e0010031', 0x2b: 'e0010031',
             0x2c: 'e0010031', 0x2d: 'e0010031', 0x2e: 'e0010031', 0x2f: 'e0010031',
             0x32: 'e0010031', 0x33: 'e0010031', 0x34: 'e0010031', 0x35: 'e0010031',
             0x36: 'e0010031', 0x37: 'e0010031', 0x39: 'e0010031', 0x3a: 'e0010031',
             0x3b: 'e0010031', 0x3c: 'e0010031', 0x3d: 'e0010031',
             0x3e: '00000003', 0x3f: '00000003'}
PINNED = dict(same=29 + 13, loud=33, ref='same', random=RANDOM_N, differ=0)
CTX = {}


def run(val, mem):
    """hash 0, 1, 2 with A0 = val on both models; (pimm.py's (A1, A2) or
    its refusal, the firmware's (A1, A2) or its stop, the words run)."""
    m = CTX['m']
    ir = C.make_cell('hash', (0, 1, 2))
    for i in range(8):
        m.reg[i] = (pimm.INT, 100 + i)
    m.reg[0] = val
    for a, w in mem.items():
        m.mem[a] = w
    m.tr = []
    pc = len(m.cells) + 64
    dict.__setitem__(m.mem, m.load + pc, ir)
    try:
        m.i_hash(pc, 0, 1, 2, 0x0102)
        pr = (m.deref(m.reg[1]), m.deref(m.reg[2]))
    except pimm.Unimplemented as e:
        pr = 'refused (%s)' % e
    for a in mem:
        dict.pop(m.mem, a, None)
    p = PU.PU(CTX['fw'])
    for i in range(8):
        p.an[i] = (pimm.INT, 100 + i)
    p.an[0] = val
    for a, w in mem.items():
        p.mem[a] = w
    p.ir = ir
    p.r[SU.R_REC] = (0, C.REC)
    p.r[SU.R_SP] = (0, A0 + 0x100)
    C.seed_lists(p)
    try:
        n = p.run(SU.dispatch(p)[1])
        fr = (p.an.get(1), p.an.get(2))
    except PU.Unmodelled as e:
        fr, n = 'stop %04x' % e.upc, e.words
    return pr, fr, n


def strg(words, top=0, tag=pimm.STRG):
    mem = {STR: (pimm.CDESC, top << 24 | len(words))}
    for i, x in enumerate(words):
        mem[STR + 1 + i] = (pimm.INT, x)
    return (tag, STR), mem


def vect(n):
    mem = {VEC - 1: (pimm.VDESC, n)}
    for i in range(n):
        mem[VEC + i] = (pimm.INT, 1000 + i)
    return (pimm.VECT0 + 2 * n, VEC), mem


def lvect(n, n2=None):
    mem = {LVEC: (pimm.VDESC, LVEC + 3), LVEC + 1: (pimm.INT, n),
           LVEC + 2: (pimm.INT, n if n2 is None else n2)}
    for i in range(n):
        mem[LVEC + 3 + i] = (pimm.INT, 1000 + i)
    return (pimm.VECT0 + 14, LVEC), mem


def fmt(r):
    return r if isinstance(r, str) else ' '.join('%02x:%08x' % w for w in r)


def main(argv):
    import kbndis
    import mekbn
    verbose = '-v' in argv
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    CTX['fw'] = C.CTX['fw'] = mekbn.Firmware()
    CTX['m'] = pimm.Machine(kbndis.Image())
    bad = 0
    got = dict(same=0, loud=0, ref=None, random=0, differ=0)
    # the arms: one case per tag
    cases = []
    for t in range(64):
        if t & ~1 == pimm.REF:
            continue
        mem = {VEC - 1: (pimm.VDESC, 2), VEC: (pimm.INT, 1), VEC + 1: (pimm.INT, 2),
               STR: (pimm.CDESC, 2), STR + 1: (pimm.INT, 5), STR + 2: (pimm.INT, 7)}
        if t & ~1 == pimm.VECT0 + 14:
            v, mem = lvect(7)
            v = (t, v[1])
        else:
            v = (t, STR if t & ~1 == pimm.STRG else VEC)
        cases.append(('tag %02x' % t, v, mem, ARMS_LOUD.get(t)))
    # the shapes behind the arms
    for n in range(7):
        cases.append(('vect%d' % n,) + vect(n) + (None,))
    for n, n2 in ((7, None), (9, None), (9, 8)):
        cases.append(('lvect %d/%d' % (n, n2 or n),) + lvect(n, n2) + (None,))
    for k, top in ((1, 0), (2, 0x0b), (3, 0x25)):
        ws = [0x41424344, 0x45464748, 0x81828384][:k]
        cases.append(('strg %d words, top %02x' % (k, top),) + strg(ws, top) + (None,))
    for name, v, mem, loud in cases:
        pr, fr, n = run(v, mem)
        if loud is not None:
            ok = isinstance(pr, str) and not isinstance(fr, str) and \
                fr[0] == (pimm.INT, int(loud, 16)) and fr[1] == v
            got['loud'] += ok
        else:
            ok = pr == fr
            got['same'] += ok
        bad += not ok
        if verbose or not ok:
            print('%s %-22s pimm.py %-30s firmware %s (%d words)'
                  % ('ok  ' if ok else 'FAIL', name, fmt(pr), fmt(fr), n))
    # A[x] a reference
    pr, fr, n = run((pimm.REF, A0 + 0x50), {A0 + 0x50: (pimm.ATOM, 99)})
    got['ref'] = 'same' if pr == fr else 'got ' + fmt(fr)
    if verbose or got['ref'] != 'same':
        print('%s REF operand: pimm.py %s, firmware %s' % (
            'ok  ' if got['ref'] == 'same' else 'FAIL', fmt(pr), fmt(fr)))
    # seeded random strings
    rnd = random.Random(RANDOM_SEED)
    for _ in range(RANDOM_N):
        k = rnd.choice([0, 1, 2, 3, 4, 7, 15, 64, 255, rnd.randrange(4096)])
        top = rnd.choice([0, 0x0b, 0x25, rnd.randrange(256)])
        v, mem = strg([rnd.getrandbits(32) for _ in range(k)], top,
                      pimm.STRG | rnd.randrange(2))
        pr, fr, n = run(v, mem)
        got['random'] += 1
        if pr != fr:
            got['differ'] += 1
            if got['differ'] <= 3:
                print('FAIL random string of %d words, top %02x: pimm.py %s, firmware %s'
                      % (k, top, fmt(pr), fmt(fr)))
    if got['differ']:
        print('FAIL %d of %d random strings differ' % (got['differ'], RANDOM_N))
    ok = got == PINNED and not bad
    print('check_hash: %d tags and shapes the same, %d loud in pimm.py as pinned, REF %s, '
          '%d random strings (%d differ): %s'
          % (got['same'], got['loud'], got['ref'], got['random'], got['differ'],
             'PASS' if ok else 'FAIL (pinned %s; got %s)' % (PINNED, got)))
    return 0 if ok else 1


def _b_shl2(self, w):
    if w[0] & ~1 == pimm.STRG:
        h = self.mem[w[1]][1] & 0xffffff
        if h:
            a, b = self.mem[w[1] + 1][1], self.mem[w[1] + h][1]
            h += a + (a >> 16) + (a >> 24) + (b << 2) + (b >> 15) + (b >> 23)
        return [(pimm.INT, h & 0xffffffff), w]


def _pimm_patch(rule):
    src = pimm.Machine.i_hash

    def i_hash(self, pc, x, y, z, c16):
        b = self.builtin

        def wrap(name, ops, g, *a, **k):
            return b(name, ops, lambda w: rule(self, w) or g(w), *a, **k)
        self.builtin = wrap
        try:
            src(self, pc, x, y, z, c16)
        finally:
            del self.builtin
    pimm.Machine.i_hash = i_hash


def _lvec_second(self, w):
    if w[0] & ~1 == pimm.VECT0 + 14:
        return [(pimm.INT, self.mem[w[1] + 2][1]), w]


def _code_value(self, w):
    if w[0] == pimm.COD:
        return [(pimm.INT, w[1]), w]


INJECT = {
    'pimm_b_shl2': lambda: _pimm_patch(_b_shl2),
    'hash_shl_off': lambda: PU.GSET_SHIFT_WORDS.discard(0x26f1),
    'lvec_second': lambda: _pimm_patch(_lvec_second),
    'code_value': lambda: _pimm_patch(_code_value),
    'cancel_keep_mar2_off': lambda: PU.CANCEL_KEEP_MAR2_WORDS.discard(0x0dc2),
}


if __name__ == '__main__':
    sys.exit(main(sys.argv))
