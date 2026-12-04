#!/usr/bin/env python3
"""Re-record the MENDELS tape live and diff it against the committed pin,
in one line.

    python3 tools/mendels_retape.py PROMPT.pkl [--pin TAPE] [--keep FILE] [--write]
    python3 tools/mendels_retape.py --rec FILE [--pin TAPE]

PROMPT.pkl: the PIMOS machine at the shell's prompt (ref/pimm/ifs_sweep.py's
header); it is only read (lockstep_shell.load), so no copy is needed.
Runs `python3 -I psi/mendels.py live PROMPT.pkl --record TMP` (the pin's route and budget,
the committed tape's; since 2026-12-01 with `--actions`, the pin's drive,
when the pin has `actions`), then compares TMP with the pin, by
default psi/mendels_tapes/doc.json: byte for byte first, then by field
(route, answers, the exchanges, the first differing exchange, each
differing `result` field).  --keep FILE keeps the recording; --rec FILE
compares an existing recording instead of running PIMOS.  --write
replaces the pin with the recording when they differ (only when asked:
then move EXCHANGES and the other pins in psi/test_mendels.py and run
tools/state.py --write).  Exit 0 when the recording equals the pin.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

PIM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PIN = os.path.join(PIM, 'psi', 'mendels_tapes', 'doc.json')


def compare(rec_path, pin_path):
    rel = os.path.abspath(pin_path)
    if rel.startswith(PIM + os.sep):
        rel = os.path.relpath(rel, PIM)
    a, b = open(rec_path, 'rb').read(), open(pin_path, 'rb').read()
    new, old = json.loads(a), json.loads(b)
    n = len(new['exchanges'])
    if a == b:
        return True, 'retape: %d exchanges, stop %r: identical to %s (byte for byte)' % (
            n, new['result']['stop'][:40], rel)
    diffs = []
    for k in ('route', 'answers', 'actions'):
        if new.get(k) != old.get(k):
            diffs.append('%s %r -> %r' % (k, old.get(k), new.get(k)))
    ex0, ex1 = old['exchanges'], new['exchanges']
    if ex0 != ex1:
        first = next((i for i in range(min(len(ex0), len(ex1))) if ex0[i] != ex1[i]),
                     min(len(ex0), len(ex1)))
        diffs.append('exchanges %d -> %d (the first %d identical)' % (len(ex0), len(ex1), first))
    r0, r1 = old.get('result', {}), new.get('result', {})
    fields = sorted(k for k in set(r0) | set(r1) if r0.get(k) != r1.get(k))
    if fields:
        diffs.append('result fields differ: %s' % ', '.join(fields))
    if not diffs:
        diffs.append('same content, different bytes (formatting)')
    return False, 'retape: DIFFERS from %s: %s' % (rel, '; '.join(diffs))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('pkl', nargs='?')
    ap.add_argument('--pin', default=PIN)
    ap.add_argument('--keep')
    ap.add_argument('--rec')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args(argv[1:])
    tmp = None
    if a.rec:
        rec = a.rec
    elif a.pkl:
        tmp = tempfile.mkdtemp(prefix='mendels_retape.')
        rec = os.path.join(tmp, 'doc.json')
        log = os.path.join(tmp, 'live.log')
        cmd = [sys.executable, '-I', os.path.join(PIM, 'psi', 'mendels.py'),
               'live', os.path.abspath(a.pkl), '--record', rec]
        with open(a.pin) as f:
            pinned = json.load(f)
        if 'actions' in pinned:
            # the pin's drive (2026-12-01): the same actions given live
            acts = os.path.join(tmp, 'actions.json')
            with open(acts, 'w') as f:
                json.dump(pinned['actions'], f)
            cmd += ['--actions', acts]
        # the pin's route and budget (2026-12-03: execute.json, route
        # execute, a budget, as the simulation never ends by itself)
        cmd += ['--route', pinned.get('route', 'doc')]
        if 'budget' in pinned:
            cmd += ['--budget', str(pinned['budget'])]
        with open(log, 'w') as f:
            r = subprocess.run(cmd, cwd=PIM, stdout=f, stderr=subprocess.STDOUT)
        if r.returncode != 0 or not os.path.exists(rec):
            print('retape: the live run failed (exit %d); log %s' % (r.returncode, log))
            return 1
    else:
        ap.print_help()
        return 2
    try:
        same, line = compare(rec, a.pin)
        print(line)
        if a.keep:
            shutil.copyfile(rec, a.keep)
        if a.write and not same:
            shutil.copyfile(rec, a.pin)
            print('retape: wrote %s; now move psi/test_mendels.py\'s pins and run'
                  ' tools/state.py --write' % os.path.relpath(a.pin, PIM))
        return 0 if same else 1
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
