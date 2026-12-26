#!/usr/bin/env python3
"""Checks of the FEP stand-in's string I/O device (fep.py's 601 and
Fep.example_io, row 27 of docs/native_full_support.md) on the requests
alone: no PIMOS, no machine, under a second.  The live run is
ref/native/shell_check.py's case strio, whose header has the injections.

    python3 ref/pimm/test_fep_strio.py   prints one line per failure, then PASS/FAIL
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'native'))
import fep as fepm      # noqa: E402
import windows          # noqa: E402

J = fepm.jis
bad = []


def check(name, ok):
    if not ok:
        bad.append(name)
        print('FAIL', name)


def main():
    f = fepm.Fep(lambda p: None)
    v = windows.Windows(f)
    q = f.request
    shown = lambda: ''.join(t for _p, t in v.new())     # noqa: E731
    make = lambda d, name: q(d, [601, b'', J('pmpsi'), b'', J(name)])   # noqa: E731
    size = struct.pack('>4H', 400, 190, 180, 0)
    # PIMOS's console, waiting for a line (the shell's getl)
    q(16, [104, b'', J('pmpsi'), b''])
    q(16, [110])
    del f.held[16]
    check('no such class: abnormal, no device',
          make(20, 'paragraph##receiver') == [5] and not f.known(20))
    check("the manual's class, on the same id", make(20, fepm.EXAMPLE) == [1] and f.known(20))
    check('nothing before the initialization',
          [q(20, [620, c, J('x')]) for c in (1, 2, 9)] == [[5]] * 3 and not f.held)
    check('too short an initialization', q(20, [620, 0, size[:6]]) == [5])
    check('a line, still no echo window', q(20, [620, 2, J('x')]) == [5])
    q(20, [60])
    shown()
    make(20, fepm.EXAMPLE)
    check('the initialization answers ""', q(20, [620, 0, size]) == [1, b''])
    check('its windows', '] test\n' in shown() and sorted(
        (fepm.unjis(w['title']), w['size'], w['at']) for d, w in f.win.items() if d >= fepm.OWN_WINDOW)
        == [('ECHO WINDOW', (36, 13), (180, 0)), ('MENU', (10, 5), (248, 248))])     # the third window made
    check('a line to the echo window', q(20, [620, 2, J('hello')]) == [1, b'']
          and 'ECHO WINDOW] hello\n' in shown())
    for item, value in (('test', 0), ('analysis', 1), ('manipulate', 2), ('check', 3), ('exit', 4)):
        n = len(f.replies)
        check('read_from_menu is held', q(20, [620, 1, J('pick')]) is None and f.held[20] == 'menu')
        f.script = [('getl', 'nothing'), ('getl', item)]
        check('%s answers %d, the wrong word before it nothing' % (item, value),
              f.idle() and f.messages[-1] == ('<', 20, [1, bytes([0, value])])
              and len(f.replies) == n + 1 and not f.held and not f.script)
    q(20, [620, 1, J('pick')])
    f.script = [('getl', 'nothing')]
    check('a wrong word alone: no reply, the menu waits', not f.idle() and f.held[20] == 'menu')
    f.focus = f.example[20]['menu']
    check('the attention key is the console\'s, not the menu\'s',
          f.attention() and f.messages[-1] == ('<', 16, [3]))
    check('abort answers the held io 6, the menu waits no more',
          q(20, [70]) == [6] and not f.held)
    shown()
    check('close: pimos_user_exit, the windows gone', q(20, [60]) == [1]
          and 'ECHO WINDOW] Terminate Device\n' in shown()
          and f.windows == {16} and list(f.win) == [16] and not f.known(20))
    print('test_fep_strio: %s (%d failed)' % ('FAIL' if bad else 'PASS', len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
