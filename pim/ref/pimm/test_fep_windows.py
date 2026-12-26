#!/usr/bin/env python3
"""Checks of the FEP stand-in's windows (fep.py Fep.window_request, rows
10 and 33 of docs/native_full_support.md) and of how demo.py --shell
shows them (ref/native/windows.py), on the requests alone: no PIMOS, no
machine, under a second.  The live runs are ref/native/shell_check.py's
cases windows and winmsg, whose header has the injections.

Of the 16 injections in that header (OBSERVED 2026-12-25) this file
catches 14: all but mouse0 and noclose, which the live cases catch;
noclear is caught here only.

    python3 ref/pimm/test_fep_windows.py   prints one line per failure, then PASS/FAIL
"""
import os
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


def shown(w, final=False):
    return ''.join(t for _p, t in w.new(final))


def main():
    f = fepm.Fep(lambda p: None)
    v = windows.Windows(f)
    q = f.request
    new = [104, b'', J('pmpsi'), b'']
    # the console, as PIMOS makes it (fep_services.md 7.3 row 7)
    check('console made', [q(16, new), q(16, [127, 200, 200, 47, 14]), q(16, [130, J('PIMOS CONSOLE')]),
                           q(16, [132, J('font:test_11.font')]), q(16, [143])] == [[1]] * 5)
    q(16, [111, J('Shell>> ')])
    check('the console is printed as it is', shown(v) == 'Shell>> ')
    check('getl held', q(16, [110]) is None and shown(v, True) == '')
    # a second window
    check('a new window: size (READ), no title, not shown',
          q(20, new) == [1] and q(20, [122]) == [1, 6, 7] and q(20, [131]) == [1, b'']
          and q(20, [125]) == [1, 0, 0])
    check('set and ask', [q(20, m) for m in (
        [130, J('out')], [121, 40, 9], [124, 12, 34], [132, J('font:kanji_16.font')], [140, J('notes')])]
        == [[1]] * 5 and [q(20, [c]) for c in (131, 122, 125, 133, 146)] == [
            [1, J('out')], [1, 40, 9], [1, 12, 34], [1, J('font:kanji_16.font')], [1, J('notes')]])
    check('the console keeps its own',
          f.window(16)['title'] == J('PIMOS CONSOLE') and f.window(16)['size'] == (47, 14))
    check('a size under 1 x 1 refused, the size kept',
          q(20, [121, 0, 9]) == [5] and q(20, [122]) == [1, 40, 9])
    shown(v)
    q(20, [111, J('ab\ncd')])
    check('its lines are labelled, the unfinished one waits', shown(v) == '[2 out] ab\n')
    check('beep, clear, hide', [q(20, [c]) for c in (113, 145, 144)] == [[1]] * 3
          and shown(v) == '[2 out: beep]\n[2 out] cd\n[2 out: cleared]\n[2 out: under the other windows]\n')
    check('clear empties the buffer', f.buffer(J('notes')) == [''])
    # one buffer for every window of its name
    q(21, new)
    q(21, [140, J('notes')])
    q(20, [111, J('x')])
    check('a buffer is shared by name', f.buffer(f.window(21)['buffer']) == ['x'])
    check('create with a buffer', q(22, [102, b'', b'', b'', J('notes')]) == [1]
          and q(22, [146]) == [1, J('notes')])
    check('the most a window can be', q(30, [103, b'', 0, 0, J('f')]) == [1, 116, 67]
          and q(30, [103, b'', b'', b'', 1280, 0, J('f')]) == [5] and 30 not in f.windows)
    # who gets a typed line
    q(20, [110])
    f.script = [('getl', 'one')]
    check('the first that waits gets the line', f.idle() and 16 not in f.held and 20 in f.held)
    q(16, [110])
    v.command('%window 2')
    f.script = [('getl', 'two')]
    check('the chosen window gets the line', f.idle() and 16 in f.held and 20 not in f.held
          and f.messages[-1] == ('<', 20, [1, J('two')]))
    check('the attention key goes to it too', f.attention() and f.messages[-1] == ('<', 20, [3]))
    check('a chosen window that does not wait: refused', 'does not wait' in (v.refuses() or ''))
    f.script = [('getl', 'three')]
    check('and no other window gets the line', not f.idle())
    v.command('%window 0')
    check('no choice: the first again', v.refuses() is None and f.idle())
    check('closed', q(20, [60]) == [1] and 20 not in f.windows and 20 not in f.win
          and '[2 out: closed]' in shown(v))
    q(20, new)
    check('an id used again is a new window', f.window(20)['num'] == 5 and q(20, [131]) == [1, b''])
    # a Fep saved before there were window records
    for k in ('win', 'window_notes', 'nwindows', 'buffers', 'focus'):
        f.__dict__.pop(k, None)
    check('an old Fep', q(20, [122]) == [1, 6, 7])
    check('a pane', windows.pane(dict(num=3, title=J('t'), size=(4, 2)), 'one\nabcdef\n')
          == '+- 3 +\n|abcd|\n|ef  |\n+----+')
    print('test_fep_windows: %s (%d failed)' % ('FAIL' if bad else 'PASS', len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
