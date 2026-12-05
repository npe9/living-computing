#!/usr/bin/env python3
"""The liveness probe behind state.py's NOT-STATE list: the parts of the
held firmware's state pimf does not keep are dead across instruction
boundaries on u3e's run.

    python3 ref/pimf/live_u3e.py [-v]

ref/pu's u3e run (record_u3e.record, u3e_ipl's own U3.run) is recorded a
second time with, before every instruction's set-up:
  - every W register but W1f poisoned (STALE),
  - every working register (MAR, MDR, XR, YR, ...; pu.wr) poisoned,
  - every special register but istr poisoned,
  - the flags CGCF, sw00 and sw01 deleted.
The poisoned run must still give u3e_ipl's pin (record_u3e refuses
otherwise) AND, at every boundary, the same compared state (state.PARTS:
R, A, memory, W1f, istr, the FLAGS) as the clean run: each step's
recorded set-up and run diffs equal on those parts.  So no poisoned value
reaches pimf's compared state, and the state left out is dead.

The live ones (OBSERVED 2026-12-05, scratch probes, each alone): SUSPF
deleted stops u3e at 176 (3a33); W1f poisoned stops at 165; istr is read
at 339.  They are in state.py.

Read-only on ref/pu: it wraps setup.setup only (as record_u3e does).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import record_u3e as RU  # noqa: E402
import state as ST  # noqa: E402

SU, PU = RU.SU, RU.PU
DEAD_FLAGS = ('CGCF', 'sw00', 'sw01')


def poisoned(orig):
    def setup(pu, name):
        for k in list(pu.w):
            if k != 0x1f:
                pu.w[k] = PU.STALE
        for k in list(pu.wr):
            pu.wr[k] = PU.STALE
        for k in list(pu.sreg):
            if k != 'istr':
                pu.sreg[k] = PU.STALE
        for f in DEAD_FLAGS:
            pu.flags.pop(f, None)
        return orig(pu, name)
    return setup


def compared(d):
    """a recorded diff restricted to the compared state"""
    return (d['r'], d['an'], d['mem'], d['w'].get(0x1f), d['sreg'].get('istr'),
            {f: v for f, v in d['flags'].items() if f in ST.FLAGS})


def main(argv):
    clean = RU.load(quiet=True)
    orig = SU.setup
    SU.setup = poisoned(orig)
    try:
        bad = RU.record()
    finally:
        SU.setup = orig
    n = 0
    fail = None
    if len(bad['steps']) != len(clean['steps']):
        fail = 'the poisoned run ran %d instructions, the clean %d' % (len(bad['steps']), len(clean['steps']))
    for a, b in zip(clean['steps'], bad['steps']):
        if fail:
            break
        for which in ('pre', 'post'):
            if compared(a[which]) != compared(b[which]):
                fail = 'k %d %s: the %s diff differs' % (a['k'], a['name'], which)
                break
        else:
            n += 1
    print('live_u3e: W (but W1f), MAR/MDR/XR/YR, sreg (but istr), CGCF/sw00/sw01 poisoned before every'
          ' instruction: u3e matched %d, %d/%d boundaries with the compared state equal to the clean run: %s'
          % (bad['matched'], n, len(clean['steps']), 'FAIL ' + fail if fail else 'PASS'))
    return 1 if fail else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
