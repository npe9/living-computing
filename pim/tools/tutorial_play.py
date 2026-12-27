#!/usr/bin/env python3
"""Play a SIMPOS session of docs/tutorial.md without a window (OURS).

    python3 tools/tutorial_play.py SCRIPT [--png FILE]

SCRIPT holds the keys and mouse a person would use at `tools/simpos.sh`
(tools/simpos_live.py's script form).  Prints what the Librarian and the
debugger wrote, whole (a window shows only its last lines); --png writes
the screen at the end.  Uses ref/psinative when it is built (cargo build
--release), else psi/kl0.py, which is slower and does the same.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)
if 'PSI_ENGINE' not in os.environ and glob.glob(os.path.join(PIM, 'ref/psinative/target/release/libpsinative.*')):
    os.environ['PSI_ENGINE'] = 'native'
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'psi'))

import simpos_live as L  # noqa: E402
import kl0 as K  # noqa: E402
import fep_bridge as FB  # noqa: E402
import windev  # noqa: E402


def play(path):
    """-> (session, stop)"""
    with open(path) as f:
        events, _t, _p = L.compile_script(f.read().splitlines())
    sess, stop, _inp = L.replay(events)
    return sess, stop


def lines(m, w):
    """all that was written in window W and typed at it, by line: a window's
    `history` slot, newest first (psi/test_boot_route.py history)"""
    out = ''
    for e in reversed(FB.walk(m.get_slot(w, 'history'))):
        if isinstance(e, K.Str):
            # a prompt ends in a blank, anything else is a whole line
            # (simpos_shell.py window_texts; the history does not say)
            out += e.text if e.text.endswith((' ', '\n')) else e.text + '\n'
        elif isinstance(e, int):
            s = K.Str('')
            s.set_codes([e])
            out += '\n' if e == 13 else s.text
    return out.rstrip('\n').split('\n')


def windows(m):
    """{title: window}, the top one when two share a title"""
    out = {}
    for w in FB.walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows')):
        t = K.deref(m.get_slot(w, 'title'))
        out.setdefault(t.text if isinstance(t, K.Str) else str(t), w)
    return out


def main(argv):
    png = argv[argv.index('--png') + 1] if '--png' in argv else None
    sess, stop = play(argv[0])
    print('SIMPOS waits for its user' if stop and stop.cause == 'would suspend' else 'STOPPED: %s' % stop)
    ws = windows(sess.m)
    for title in ('<< Librarian Text >>', 'debugger_1'):
        if title in ws:
            print('---- %s' % title)
            print('\n'.join(lines(sess.m, ws[title])))
    if 'Variable Window' in ws:
        print('---- Variable Window')
        for t in reversed(FB.walk(sess.m.get_slot(ws['Variable Window'], 'transcript'))):
            print(t.text)
    if png:
        with open(png, 'wb') as f:
            f.write(windev.png_bytes(sess.dev.frame))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else __doc__)
