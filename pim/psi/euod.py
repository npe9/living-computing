#!/usr/bin/env python3
"""EUODHILOS, the reasoning assistant system (IFS No.28, `solver-prover/
simpos/euod.tar.Z`, ICOT/Fujitsu IIAS 1992): an ESP application for SIMPOS
alone (docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/euod.py compile
        the 12 held .esp files, in INSTALL 3's catalogue order, compiled
        by psi/espc.py into the package `euodhilos`; the dropped, failed
        and refused items listed
    python3 -I psi/euod.py run [--upto STAGE] [--png DIR] [--report]
        "EUODHILOS" from the system menu, then the session (SESSION
        below); prints where it stopped (--report: one JSON line, for
        psi/test_euod.py; --png DIR: a screen per stage, euod_N_STAGE.png)

Third-party files: the archive (docs/nonlocal/ifs/solver-prover/simpos/
euod.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'solver-prover/simpos/euod.tar.Z'
PACKAGE = 'euodhilos'                       # INSTALL 1 (HELD)
# INSTALL 3's catalogue input, in its order (HELD)
CATALOGUE = ('BUP', 'CALC', 'DB', 'DEF', 'PROOF', 'RULED', 'WFFED')
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


def sources():
    """the .esp members INSTALL 3 catalogues (`BUP>*.esp, CALC>*.esp, ...`),
    directory by directory in its order, each directory's files by name"""
    a = archive()
    return [n for d in CATALOGUE for n in sorted(a) if n.startswith(d + '/') and n.endswith('.esp')]


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def main(argv):
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
