#!/usr/bin/env python3
"""The POOL system (RCN-pool), rebuilt from TM-803 (OURS runner; the KL1 is
pool/*.kl1, its page readme/pool.md).

    python3 ref/rcn/pool.py translate FILE.odl ...     NAME.ghc on stdout
    python3 ref/rcn/pool.py run 'CLASS@top_new(NAME,[GOAL])' FILE.odl ...
    either with --pimos SNAP before the command: on PIMOS, not PDSS

A run is two sessions, as TM-803 2.6 and 2.7 have it: the translator, then
the compiler on what it made and the goal.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl1host                                                  # noqa: E402
from kl1host import Line                                        # noqa: E402

DIR = os.path.join(HERE, 'pool')
LIMIT = 5                         # seconds, a session on PDSS
SYSTEM = ('pool_util', 'host', 'odl_translator_top', 'odl_runtime', 'test_out')


def read(name):
    with open(os.path.join(DIR, name), encoding='ascii') as f:
        return f.read()


def system(host):
    names = [n if n != 'host' else 'host_' + host for n in SYSTEM]
    return [(n, read(n + '.kl1')) for n in names]


def digest(host, *more):
    text = ''.join(t for _, t in system(host)) + ''.join(more)
    return hashlib.sha256(text.encode()).hexdigest()


def session(snap, files, goals, **kw):
    if snap:
        return kl1host.pimos(snap, files, goals, **kw)
    # a faulty program waits for ever: a session takes well under a second
    return kl1host.pdss(files, goals, args=('-h2000000',), timeout=LIMIT, **kw)


def translate(odl, snap=None, typed=None):
    """odl: {name: text}; the translator's window and {name.ghc: text}.
    `typed`: the lines answered to ODL-FileName (default: each name, end)."""
    lines = [Line(x) for x in (typed or list(odl) + ['end'])]
    r = session(snap, system('pimos' if snap else 'pdss'),
                ['odl_translator_top:go(R)'] + lines,
                data={n + '.odl': t for n, t in odl.items()})
    return window(r.window), r.files


def window(text):
    """from the first ODL-FileName on, to the interpreter's next prompt"""
    i = text.find('ODL-FileName:')
    j = re.compile(r'\nyes\.\n|\n\[\d+\] |\n\[stop\]').search(text, max(i, 0))
    return text[i:j.start() if j else None] if i >= 0 else text


def run(goals, ghc, snap=None, more=()):
    """goals: CLASS@top_new(..) as TM-803 types them, or a host's own"""
    files = system('pimos' if snap else 'pdss') + list(more)
    files += [(n.replace('.ghc', '_ghc'), t) for n, t in ghc.items()]
    return session(snap, files, [g.replace('@', ':', 1) for g in goals])


def errors(text):
    """the messages of appendix 4 in a run's window"""
    return re.findall(r'^(.*)\n>>ODLSYSERROR:', text, re.M)


def main(argv):
    snap = None
    if argv[:1] == ['--pimos']:
        snap, argv = argv[1], argv[2:]
    if len(argv) < 2 or argv[0] not in ('translate', 'run'):
        print(__doc__)
        return 2
    names = argv[1:] if argv[0] == 'translate' else argv[2:]
    odl = {}
    for n in names:
        with open(n, encoding='latin-1') as f:
            odl[os.path.basename(n).removesuffix('.odl')] = f.read()
    win, ghc = translate(odl, snap)
    if argv[0] == 'translate' or 'ERROR' in win:
        print(win)
        for n, t in ghc.items():
            print('=== %s\n%s' % (n, t))
        return 0
    r = run([argv[1]], ghc, snap)
    i = r.window.rfind('Module name :')
    print(r.window[i:] if i > 0 else r.window)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
