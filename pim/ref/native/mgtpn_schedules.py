#!/usr/bin/env python3
"""mgtp_n (IFS No. 91) under randomized schedules: which of its printed
values are the schedule's (2026-12-31).  OURS; a long runner, NOT in
run_tests.sh (each seed is a PIMOS boot and compile on 6 PEs, ~10 s on
ref/native).

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 -I ref/native/mgtpn_schedules.py \\
        --run OUTDIR [SEED ...]        (default seeds 2..21; 4 at a time)
    python3 -I ref/native/mgtpn_schedules.py OUTDIR [SEED ...]    the table only

Each seed is `ifs_native.py --pes OUTDIR/dSEED --det SEED mgtp_n`: the
sweep's row (ifs_rows.py: INSTALL.j's query, master on PE 0, workers 1-5)
on the one-thread round-robin, its schedule randomized by SEED
(pe_native.put).  For each run the table gives Ncalc, the Listener's
reductions, and the printed Delta (INSTALL.j, read from the held tgz at
run time) against the run's: how many of its 18 first terms the run's
Delta holds, and how many (node, number, term) entries are the same.

OBSERVED 2026-12-31, seeds 2..21: Result = unsat in all 20; Ncalc 18 (the
print's) in 6 (seeds 3, 8, 11, 15, 17, 18), 21 in 4, 23 in 3, 26 in 1,
28 in 5, 33 in 1; seed 18's 18 at 385,326 reductions, the print's
385,832 (0.13 % fewer).  No seed gives the print's Delta entry for
entry (at most 16 of 18; at Ncalc 18, 8 to 11): which worker numbers
which candidate first is the schedule's too.  So Ncalc and Delta are
outcomes of the schedule (as m6_mgtpn.py's header derives from
mgtpv0.kl1's master/9 `alternatively` and merge/2's arrival order), and
INSTALL.j's run is one of the outcomes the model reaches.

2026-12-31, owner decision (schedule-dependent values): seed 18's run is
the sweep's evidence for mgtp_n's Ncalc = 18 ("schedule-dependent,
matched under seed 18"), committed by
    python3 -I ref/pimm/ifs_sweep.py --seeded mgtp_n 18 OUTDIR/d18/mgtp_n.json
into docs/ifs_seeded_results.json.  Re-run that day: Ncalc 18 at 385,326
reductions again, the window's tail byte-identical to the first run.
entries() read every term as `p` until then (`terms 1 of 18`); mended,
seed 18 has 16 of 18 terms and 10 of 18 entries.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
ARCH = 'solver-prover/pimos/MGTP-N/MGTP-N-KL1.tgz'


def entries(text):
    """Delta's entries ((Node,N,Dummy),p(T),...): (node, n, the first p(T))"""
    out = []
    for m in re.finditer(r'\(\((\d+),(\d+),(\w+)\),p\(', text):
        # from the `(` after p: until 2026-12-31 this began at the `p`
        # itself, so every term read as `p` and `entries` compared (node,
        # number) alone (the table's `terms 1 of 18`)
        i, depth = m.end() - 1, 0
        for j in range(i, len(text)):
            depth += {'(': 1, ')': -1}.get(text[j], 0)
            if depth == 0:
                break
        out.append((m.group(1), m.group(2), 'p' + text[i:j + 1]))
    return out


def printed():
    import ifs_sweep as sw
    a = sw.archive(ARCH)
    t = a[next(m for m in a if m.endswith('INSTALL.j'))].decode('euc-jp', 'replace')
    return entries(t.split('Delta=')[1])


def table(out, seeds):
    want = printed()
    assert len(want) == 18, len(want)
    for s in seeds:
        p = os.path.join(out, 'd%d' % s, 'mgtp_n.json')
        if not os.path.exists(p):
            print('%3d  not run' % s)
            continue
        with open(p) as f:
            w = json.load(f)['window']
        nc = re.search(r'Ncalc = (\d+)', w)
        if not nc or 'Delta =' not in w:
            print('%3d  no answer' % s)
            continue
        got = entries(w[w.index('Delta ='):w.index('Ncalc')].replace('\n', '').replace(' ', ''))
        red = re.findall(r'(\d+) reductions', w)[-1]
        print('%3d  Result %s  Ncalc %2s  %9s reductions  terms %2d of 18  entries %2d of 18' % (
            s, 'unsat' if 'Result = unsat' in w else '?', nc.group(1), red,
            len({x[2] for x in want} & {x[2] for x in got}), sum(1 for x in want if x in got)))


def run(out, seeds):
    procs = []
    for s in seeds:
        log = open(os.path.join(out, 'd%d.log' % s), 'w')
        procs.append(subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'ifs_native.py'), '--pes',
                                       os.path.join(out, 'd%d' % s), '--det', str(s), 'mgtp_n'],
                                      stdout=log, stderr=subprocess.STDOUT))
        if len(procs) == 4:
            procs.pop(0).wait()
    for p in procs:
        p.wait()


def main():
    a = sys.argv[1:]
    go = a[:1] == ['--run']
    a = a[1:] if go else a
    out, seeds = a[0], [int(x) for x in a[1:]] or list(range(2, 22))
    os.makedirs(out, exist_ok=True)
    if go:
        run(out, seeds)
    table(out, seeds)


if __name__ == '__main__':
    main()
