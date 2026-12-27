#!/usr/bin/env python3
"""MENDELS's linked route through both Rust emulators (OURS): PIMOS on
ref/native, SIMPOS on ref/psinative, the FEP between them psi/fep_bridge.py's
and ref/pimm/fep.py's, unchanged; the exchanges compared with the pinned
tape, as tools/mendels_retape.py does for the two Python models.

    python3 ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl SNAP     # once
    python3 ref/psinative/mendels_both.py SNAP [TAPE ...] [--png FILE] [--keep DIR]
                                         [--kl0] [--inject]

TAPE: names in psi/mendels_tapes (doc, tsl, tsl_save, port, execute;
default doc).  --keep DIR: the recordings kept.  --kl0: SIMPOS on
psi/kl0.py instead, to tell a difference of the engine's from a tape
older than today's kl0.py.  --inject: PIMOS's 20th packet for the PSI has its last byte
changed, to show the comparison sees it.  Exit 0 when every exchange is
the tape's; a difference elsewhere in the recording (the final screen, where
each process waits) is printed."""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
TAPES = os.path.join(PIM, 'psi', 'mendels_tapes')


def one(snap, name, png, inject, keep):
    """a child process's work: one route live, recorded, compared"""
    sys.path.insert(0, HERE)
    import pimos
    import mendels as M
    import windev
    sys.path.insert(0, os.path.join(PIM, 'tools'))
    import mendels_retape as R
    engine = 'ref/psinative' if 'psinative' in sys.modules else 'psi/kl0.py'
    pin = os.path.join(TAPES, name + '.json')
    with open(pin) as f:
        tape = json.load(f)
    made = []

    def side(*a, **k):
        made.append(pimos.PimSide(*a, **k))
        return made[-1]
    M.PimSide = side
    if inject:
        take, seen = pimos.PimSide.run, [0]

        def run(self):
            out = take(self)
            for i, raw in enumerate(out):
                seen[0] += 1
                if seen[0] == 20:
                    out[i] = raw[:-1] + bytes([raw[-1] ^ 1])
            return out
        pimos.PimSide.run = run
    M.say = lambda text: None
    rec = tempfile.mktemp(suffix='.json')
    t = time.perf_counter()
    result, psi, pim = M.live(snap, tape.get('route', 'doc'), tape.get('answers', ()), rec, tape.get('actions'),
                              tape.get('budget', 200_000_000))
    wall = time.perf_counter() - t
    same, text = R.compare(rec, pin)
    with open(rec) as f:
        got = json.load(f)
    ok = got['exchanges'] == tape['exchanges']
    if keep:
        os.replace(rec, os.path.join(keep, name + '.json'))
    else:
        os.unlink(rec)
    if png:
        with open(png, 'wb') as f:
            f.write(windev.png_bytes(windev.device(psi.m).frame))
    print('%s: %d exchanges, %s the tape\'s' % (name, len(got['exchanges']), 'identical to' if ok else 'NOT'))
    if not same:
        print('%s: %s' % (name, text))
    print('%s: %.1f s in all, PIMOS %.1f s (%d instructions, ref/native), SIMPOS %d steps (%s)' % (
        name, wall, pim.wall, result['instructions'], psi.m.steps, engine))
    return 0 if ok else 1


def main(argv):
    png = inject = None
    if '--png' in argv:
        i = argv.index('--png')
        png = argv[i + 1]
        del argv[i:i + 2]
    keep, psi = None, 'native'
    if '--keep' in argv:
        i = argv.index('--keep')
        keep = argv[i + 1]
        del argv[i:i + 2]
    if '--kl0' in argv:
        psi = ''
        argv.remove('--kl0')
    if '--inject' in argv:
        inject = True
        argv.remove('--inject')
    if not argv:
        print(__doc__)
        return 2
    if os.environ.get('MENDELS_BOTH') == 'child':
        return one(argv[0], argv[1], png, inject, keep)
    bad = 0
    for name in argv[1:] or ['doc']:
        cmd = [sys.executable, os.path.abspath(__file__), argv[0], name]
        cmd += ['--png', png] if png else []
        cmd += ['--inject'] if inject else []
        cmd += ['--keep', keep] if keep else []
        bad |= subprocess.run(cmd, env=dict(os.environ, PSI_ENGINE=psi, MENDELS_BOTH='child')).returncode
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
