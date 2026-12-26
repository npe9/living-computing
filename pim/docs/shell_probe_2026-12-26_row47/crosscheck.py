#!/usr/bin/env python3
"""Row 47's cross-check (OURS): a meter typed at PIMOS's Shell>> on
ref/pimm/pimm_pe.py and on ref/native, the same session, compared.

    M5_CACHE=SLIM python3 docs/shell_probe_2026-12-26_row47/crosscheck.py N OUTDIR METER [--samples K] [--quota Q]

Both sides boot PIMOS on N PEs from the slim machine (pe_tracediff.py's
boot), are typed `setenv pmeter:interval = 100` and METER (rmonitor,
pmeter or amonitor), and stop at the meter's K-th sample (default 6).
The clock is the deterministic one (instructions executed; an alarm is
reached by moving the clock).  Compared: every PE's whole trace (each
instruction, register and memory write, so processor_profile's records
and Current word for word), and the packets the FEP got.  The samples
are printed decoded (ref/native/meter.py)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(os.path.dirname(HERE))
for d in ('ref/native', 'ref/pimm', 'asm'):
    sys.path.insert(0, os.path.join(PIM, d))


class Enough(Exception):
    pass


def side(which, n, meter, samples, quota, out):
    import fep as fepm
    import m5_boot as m5
    import pe_tracediff
    m5.APPS['meter'] = ('setenv pmeter:interval = 100', meter)
    kept = []
    init0, command0 = fepm.Fep.__init__, fepm.Fep.command

    def init(self, *a, **k):
        init0(self, *a, **k)
        kept.append(self)

    def command(self, *a, **k):
        # the K-th sample received: the FEP answers nothing more, and the
        # run ends at the 100th alarm in a row, both sides alike
        if getattr(self, 'meter_draws', 0) >= samples:
            return None
        return command0(self, *a, **k)
    fepm.Fep.__init__, fepm.Fep.command = init, command
    pe_tracediff.boot(which, 'none', n, 'meter', quota, os.path.join(out, which + '.trace'))
    msgs = [[m[0], m[1], [x if isinstance(x, int) else x.hex() for x in m[2]]] for m in kept[-1].messages]
    with open(os.path.join(out, which + '.json'), 'w') as f:
        json.dump(msgs, f)


def main(argv):
    if argv[1] == '--side':
        side(argv[2], int(argv[3]), argv[4], int(argv[5]), int(argv[6]), argv[7])
        return 0
    import meter as mt
    import pe_tracediff

    def opt(flag, default):
        return argv[argv.index(flag) + 1] if flag in argv else default
    n, out, what = argv[1], argv[2], argv[3]
    os.makedirs(out, exist_ok=True)
    traces = [os.path.join(out, s + '.trace') for s in ('py', 'rs')]
    for p in traces:
        if os.path.exists(p):
            os.remove(p)
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), '--side', s, n, what,
                            opt('--samples', '6'), opt('--quota', '1000000'), out]) for s in ('py', 'rs')]
    if any([p.wait() for p in ps]):
        print('crosscheck: a side failed')
        return 1
    bad = 0
    k, back, x, y, count = pe_tracediff.first_difference(traces[0], traces[1], 5)
    if k is None:
        print('crosscheck: %s N=%s: traces IDENTICAL, %d instructions; per PE %r' % (
            what, n, sum(count.values()), count))
    else:
        bad = 1
        print('crosscheck: %s N=%s: first difference at line %d, instructions %r' % (what, n, k, count))
        for line in back + ['py: ' + x, 'rs: ' + y]:
            print('   ', line.rstrip('\n')[:200])
    msgs = [json.load(open(os.path.join(out, s + '.json'))) for s in ('py', 'rs')]
    same = msgs[0] == msgs[1]
    bad += not same
    print('crosscheck: %d and %d FEP packets, %s' % (len(msgs[0]), len(msgs[1]), 'IDENTICAL' if same else 'DIFFERENT'))
    for s, m in zip(('pimm_pe.py', 'ref/native'), msgs):
        print(s)
        for line in mt.show(mt.packets(m)):
            print('   ', line)
    if not bad and '--keep' not in argv:
        for p in traces:
            os.remove(p)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
