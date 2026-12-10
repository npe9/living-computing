#!/usr/bin/env python3
"""The native N-PE System's speed against pimm_pe.py (OURS,
multicore_plan.md S3).

    pypy3 ref/native/pe_speed.py LINK.pkl [--case N,APP ...]

Each case boots PIMOS on N PEs as m5_boot.boot does (M5_CACHE: the slim
machine) and types APP's lines (APP '-' for none: to the prompt), on
pimm_pe.py and on the native System, each in its own process; the
drive loop alone is timed (not the slim machine's load).  A row: the
instructions of every PE together, pimm_pe.py's seconds and rate, the
native wall seconds (the state put and got included) and the native
run's own, and the ratio of the walls.  Both sides must reach the same
instructions and stop, or the row says so.
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))

CASES = ['1,-', '2,-', '4,-', '1,sample9', '1,qsort', '2,qsort', '4,qsort']


def side(which, link, cases):
    import m5_boot as m5
    import m6_mgtpn as m6
    import pimm
    import pimm_pe
    import fep as fepm
    import longrun_ipl as lr
    if which == 'rs':
        import pe_native
        pe_native.install()
    blob, loaded, _info = m5.slim(link)
    rows = []
    for case in cases:
        n, app = case.split(',')
        n = int(n)
        s = pimm_pe.System(blob, n)
        for pe in s.pes:
            pe.ahead = True
            pe.tr = lr.GoTrace()
        b = s.pes[m5.BOOT]
        im = b.im
        boot_info = b.new_var()
        b.argv[1], b.argv[2] = pimm.marked(loaded), pimm.marked(boot_info)
        b.record(pimm.READY, pimm.predicate(im, 'top', 'go_pimos1/2'), b.argv[1:3])
        b.spawn(pimm.predicate(im, 'ipl', 'make_boot_info/1'), [boot_info])
        lines = m5.APPS[app] if app != '-' else []
        dev = b.fep = fepm.Fep(lr.kernel_file, getb_unit=2, lines=list(lines), list_dir=lr.home_listing)
        native0 = pe_native.STATS['native_s'] if which == 'rs' else 0
        t0 = time.time()
        stop = pe_native.drive(s, dev, 1000000) if which == 'rs' else m6.drive(s, dev, 1000000)
        wall = time.time() - t0
        rows.append(dict(case=case, instructions=[pe.tr.instructions for pe in s.pes], stop=stop, wall=wall,
                         native=(pe_native.STATS['native_s'] - native0) if which == 'rs' else None))
        del s
    print(json.dumps(rows))


def main(argv):
    if argv[1] == '--side':
        side(argv[2], argv[3], argv[4:])
        return 0
    link = argv[1]
    cases = [argv[i + 1] for i, a in enumerate(argv) if a == '--case'] or CASES
    got = {}
    for which in ('py', 'rs'):     # one after the other: the timings not shared
        out = subprocess.run([sys.executable, __file__, '--side', which, link] + cases, capture_output=True,
                             text=True)
        if out.returncode:
            print(out.stderr[-3000:])
            return 1
        got[which] = json.loads(out.stdout.strip().split('\n')[-1])
    print('| PEs | app | instructions | pimm_pe.py s | M instr/s | native wall s | native run s | M instr/s (wall) | wall ratio |')
    print('|---|---|---|---|---|---|---|---|---|')
    bad = 0
    for p, r in zip(got['py'], got['rs']):
        n, app = p['case'].split(',')
        i = sum(p['instructions'])
        same = p['instructions'] == r['instructions'] and p['stop'] == r['stop']
        bad += not same
        print('| %s | %s | %d | %.2f | %.2f | %.2f | %.2f | %.1f | %.1fx |%s' % (
            n, app if app != '-' else 'prompt', i, p['wall'], i / p['wall'] / 1e6, r['wall'], r['native'],
            i / r['wall'] / 1e6, p['wall'] / r['wall'], '' if same else ' DIFFERENT: %r / %r' % (
                (p['instructions'], p['stop'][:60]), (r['instructions'], r['stop'][:60]))))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
