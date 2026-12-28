#!/usr/bin/env python3
"""The batch collector of ref/pimm (pimm_gc.py, pimm_pe.py) against
ref/native's (gc.rs), on PIMOS: OURS, 2026-12-27.

    M5_CACHE=SLIM pypy3 docs/shell_probe_2026-12-27_leftovers/gc_crosscheck.py N OUTDIR [GOAL ...]

Both boot PIMOS on N PEs from the slim machine and are typed the same
lines: gcx.kl1 compiled, then its goals at the Listener, each asking for
a collection while goals or mergers nobody can wake are waiting.
Compared: every PE's whole trace (instructions, register and memory
writes, the K line of each collection with its checksum of the new
heap), and what the Listener shows, which must also hold WANT's lines.
The clock is the deterministic one (pe_tracediff.py).

Observed 2026-12-27: N = 1, 12,198,636 instructions, 8 collections;
N = 2, 12,199,188 instructions, 8 collections; identical.  About 70 s each.
Injections into ref/pimm alone, each in a private copy, N = 1, OBSERVED
FAIL: the collector as it was before the reports; a taken goal's record
keeping its arguments; every lost goal reported, not only the maximal
ones; lost mergers not looked for; no built-in's site for a goal a
built-in made (`add'); a merger input's unifier reported too (`uni')."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(os.path.dirname(HERE))
for d in ('ref/native', 'ref/pimm', 'asm'):
    sys.path.insert(0, os.path.join(PIM, d))

# goal: (the lines typed, what the Listener then shows, in order)
DEADLOCK = ' *** Deadlock detected during GC.'
WANT = {
    'pair': (['gcx:pair.', 'a'], [DEADLOCK, ' Goal> gcx: b(A,B)']),
    'blt': (['gcx:blt.', 'a'], [DEADLOCK, ' Goal> gcx: a(A,B)']),
    'chain': (['gcx:chain.', 'a'], [DEADLOCK, ' Goal> gcx: last(A,B)']),
    'uni': (['gcx:uni(R).', 'a'], []),
    # the manual's three built-ins (e-listener.tex 1522-1530), of which it
    # reports the first alone
    'add': (['add(_,_,Y), divide(Y,_,Z), modulo(Z,_,_), gcx:later(200).', 'a'],
            [DEADLOCK, ' Builtin> C := D  + E', 'Caller> pimos:: listener_cmd_builtin: do_command/ 1']),
    # the manual's merger (e-listener.tex 1533-1547), its outputs never read
    'mrg': (['merge({_,[koichi],_,[nakao],_},OUT), gcx:later(200).', 'a'],
            [' *** Merger deadlock detected during GC.', ' *** 3 merger inputs were abandoned.']),
    'taken': (['gcx:taken(R).'], ['R = done']),
    'none': (['gcx:none(R).'], ['R = done']),
}


def side(which, n, out, goals):
    import fep as fepm
    import longrun_ipl as lr
    import m5_boot as m5
    import pe_tracediff
    with open(os.path.join(HERE, 'gcx.kl1'), 'rb') as f:
        lr.add_home_file('gcx.kl1', f.read())
    m5.APPS['gcx'] = ['compile', '!package work', 'gcx', '!exit', 'listener', 'default_package(work).'] \
        + [x for g in goals for x in WANT[g][0]]
    kept = []
    init0 = fepm.Fep.__init__

    def init(self, *a, **k):
        init0(self, *a, **k)
        kept.append(self)
    fepm.Fep.__init__ = init
    pe_tracediff.boot(which, 'none', n, 'gcx', 1000000, os.path.join(out, which + '.trace'))
    with open(os.path.join(out, which + '.txt'), 'w') as f:
        f.write(''.join(t for _d, t in kept[-1].log))


def main(argv):
    if argv[1] == '--side':
        side(argv[2], int(argv[3]), argv[4], argv[5:])
        return 0
    import pe_tracediff
    n, out = argv[1], argv[2]
    goals = [a for a in argv[3:] if a != '--keep'] or list(WANT)
    os.makedirs(out, exist_ok=True)
    paths = [os.path.join(out, s + '.trace') for s in ('py', 'rs')]
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), '--side', s, n, out] + goals)
          for s in ('py', 'rs')]
    if any([p.wait() for p in ps]):
        print('gc_crosscheck: a side failed')
        return 1
    k, back, x, y, count = pe_tracediff.first_difference(paths[0], paths[1], 5)
    ks = sum(' K gc ' in line for line in open(paths[0]))
    bad = []
    if k is None:
        print('gc_crosscheck: N=%s: traces IDENTICAL, %d instructions, %d collections' % (n, sum(count.values()), ks))
    else:
        bad.append('trace')
        print('gc_crosscheck: N=%s: first difference at line %d, instructions %r' % (n, k, count))
        for line in back + ['py: ' + x, 'rs: ' + y]:
            print('   ', line.rstrip('\n')[:200])
    texts = [open(os.path.join(out, s + '.txt')).read() for s in ('py', 'rs')]
    if texts[0] != texts[1]:
        bad.append('window')
    at = texts[0].find('KL1 LISTENER')
    for g in goals:
        for w in WANT[g][1]:
            i = texts[0].find(w, at)
            if i < 0:
                bad.append('%s: no %r' % (g, w))
            else:
                at = i + len(w)
    if not bad and '--keep' not in argv:
        for p in paths:
            os.remove(p)
    print('gc_crosscheck: %s' % ('FAIL %s' % '; '.join(bad) if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
