#!/usr/bin/env python3
"""Does the ALU read a register as it stood before the word, or the value
the same word's S1 bus (SD1F) loads into it?  (F6 sixth milestone, for
get_list's 002c: MDR2 := {2, R02} and COND := carry(MAR1 - MDR2) in one
word.)

ref/pu's PU evaluates the ALU on the registers as they were before the
word (pu.PU.evaluate: 'old'; psi_microword.md 3b, PRINTED, thesis p.126:
the E stage's phase 1 (register file -> MAR / MDR) and phase 2 (operations
on MAR / MDR) run concurrently).  This tool measures it on the KL1 control
store (image 2), where ref/pu's pinned runs (check_pu, u2_append,
u3_goals, u3e_ipl) are compared against pimm.py: it patches pu.PU.alu IN
MEMORY (ref/pu is not edited) so that, for one image-2 word at a time,
the ALU sees the S1 value the word loads (the rival 'new'), runs the four
pinned runs with --check, and records which of them move.

Scope: words where SD1F (or its pair, SD1F 2 / 3) loads a register the
ALU reads (AS1F / AS2F) in the same word; SD2F loads are not patched.
Image 2 has 1269 such words (any SD1F / SD2F register), 61 with an SD1F
load are executed by the pinned runs (MEASURED, --scan).

    alu_old.py --scan            the executed same-word SD1F words (~16 s)
    alu_old.py --words 1da1,...  the rival per word, a line each (~16 s a word, 6 at once)
    alu_old.py --check           the pinned words (PINNED below) against their OBSERVED outcome

Not in run_tests.sh (about a minute and a half); README.md "Sixth
milestone" has the table.
"""
import contextlib
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(PIM, 'asm'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pu'))
import mekbn      # noqa: E402

f = mekbn.field
RUNS = ('check_pu', 'u2_append', 'u3_goals', 'u3e_ipl')
AS1 = {1: mekbn.XR, 2: 'YR', 4: mekbn.MDR1, 5: mekbn.MDR2, 6: mekbn.MAR1, 7: mekbn.MAR2}
AS2 = {1: 'YR', 2: mekbn.MDR1, 3: mekbn.MDR2}
SD1 = {1: (mekbn.XR,), 2: (mekbn.MDR1, mekbn.MAR1), 3: (mekbn.MDR2, mekbn.MAR2),
       4: (mekbn.MDR1,), 5: (mekbn.MDR2,), 6: (mekbn.MAR1,), 7: (mekbn.MAR2,)}
NAME = {mekbn.XR: 'XR', mekbn.MDR1: 'MDR1', mekbn.MDR2: 'MDR2', mekbn.MAR1: 'MAR1',
        mekbn.MAR2: 'MAR2'}

# OBSERVED 2026-12-10 (F6 sixth milestone, master 220bcd2c + this branch):
# the runs whose --check fails with the rival on that word alone.  The six
# words that load MDR2 on the S1 bus and read it in the ALU, and three that
# do and move nothing.
PINNED = {
    0x1da1: ('u3_goals', 'u3e_ipl'),    # MDR2 := R07; MDR2 and YR, cond zero (002c's shape)
    0x1da2: ('u3_goals', 'u3e_ipl'),    # MDR2 := W15; MDR1 shift_left MDR2
    0x3322: ('check_pu',),              # MDR2 := {REF, R1f}; R19 := MDR2
    0x3324: ('check_pu',),              # MDR2 := R05; MDR1, R19 := MDR2
    0x334e: ('u3_goals', 'u3e_ipl'),    # MDR2 := R06; R1b := MDR2
    0x3390: ('u3_goals', 'u3e_ipl'),    # MDR2 := R06; MAR1 := MAR1 + MDR2
    0x3333: (),                         # MDR2 := R05; R03 := MDR2: not discriminated
    0x3339: (),                         # the same word: not discriminated
    0x3a41: (),                         # MDR2 := R18; MAR2 := YR + MDR2: not discriminated
}


def same_word_regs(x):
    """The registers SD1F loads that the ALU reads in the same word."""
    if not x or x >> 63 & 1:
        return []
    reads = {AS1.get(f(x, 'AS1F')), AS2.get(f(x, 'AS2F'))}
    return [r for r in SD1.get(f(x, 'SD1F'), ()) if r in reads]


def patch(words, rival):
    """Patch pu.PU.alu in memory; returns the counter of words met."""
    import pu
    seen = {}
    oalu = pu.PU.alu

    def alu(self, upc, x, old):
        regs = same_word_regs(x) if upc < 0x6800 else []
        if regs and (words is None or upc in words):
            seen[upc] = seen.get(upc, 0) + 1
            if rival:
                v = self.s1_seen
                if v is not None and f(x, 'TGIF') & 1 and not pu.is_stale(v):
                    v = (self.stamp_tag(x), v[1])
                old = dict(old)
                for r in regs:
                    old[r] = v
        return oalu(self, upc, x, old)
    pu.PU.alu = alu
    return seen


def run_all():
    """-> the runs whose --check failed."""
    moved = []
    for name in RUNS:
        m = __import__(name)
        rc = None
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = m.main([name, '--check'])
            except SystemExit as e:
                rc = e.code
            except Exception:       # noqa: BLE001 (a raise is a move too)
                rc = 'raised'
        if rc:
            moved.append(name)
    return moved


def one(word):
    patch({word}, True)
    return run_all()


def per_word(words):
    procs = []
    out = {}
    for i in range(0, len(words), 6):
        procs = [(w, subprocess.Popen([sys.executable, os.path.abspath(__file__), '--one', '%x' % w],
                                      stdout=subprocess.PIPE, universal_newlines=True))
                 for w in words[i:i + 6]]
        for w, p in procs:
            o, _ = p.communicate()
            out[w] = tuple(x for x in o.split() if x in RUNS)
    return out


def main(argv):
    if argv[1:2] == ['--one']:
        print(' '.join(one(int(argv[2], 16))) or 'none')
        return 0
    if argv[1:2] == ['--scan']:
        seen = patch(None, False)
        moved = run_all()
        import pu_store
        st = pu_store.stores()
        print('pinned runs moved (none expected): %s' % (' '.join(moved) or 'none'))
        print('%d image-2 words load a register on S1 that the ALU reads, executed:' % len(seen))
        for a in sorted(seen):
            x = st.kl1_wcs[a]
            print('  %04x x%-4d %-5s %s' % (a, seen[a], '/'.join(NAME[r] for r in same_word_regs(x)),
                                           mekbn.rtl(a, x)))
        return 1 if moved else 0
    if argv[1:2] == ['--words']:
        ws = [int(w, 16) for w in argv[2].split(',')]
        for w, m in sorted(per_word(ws).items()):
            print('%04x %s' % (w, ' '.join(m) or 'none'))
        return 0
    if argv[1:2] == ['--check']:
        got = per_word(sorted(PINNED))
        bad = ['%04x: got %s, OBSERVED %s' % (w, got[w], PINNED[w]) for w in sorted(PINNED)
               if got[w] != PINNED[w]]
        disc = sum(1 for w in PINNED if PINNED[w])
        print('%s alu_old: %d words, the rival "the ALU sees the S1 load" moves a pinned KL1 run'
              ' on %d of them (%s)%s' % ('FAIL' if bad else 'PASS', len(PINNED), disc,
                                         ' '.join('%04x' % w for w in sorted(PINNED) if PINNED[w]),
                                         '; ' + '; '.join(bad) if bad else ''))
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
