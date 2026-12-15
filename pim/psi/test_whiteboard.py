#!/usr/bin/env python3
"""The SIMPOS whiteboard and the host clipboard bridge (2026-12-14).

    python3 -I psi/test_whiteboard.py          (~10 s; the viewer leg needs sdl2)
    python3 -I psi/test_whiteboard.py --png DIR   the screens (docs/simpos/screens/whiteboard_*.png)

The whiteboard (psi/standin/whiteboard.esp, the coordinator's
`whiteboard/2`; sources and labels there and in docs/simpos/subsystems/
shell.md §2.5) carries a term from one tool to another: Pmacs's EDITOR
MENU To Whiteboard / From Whiteboard, the line readers' control#"r" /
control#"w" (TR-046 p28), the Debugger Menu, the inspector's from_WB, the
file manipulator's `to whiteboard`.  The bridge (OURS, tools/simpos_live.py
ClipBridge, tools/winview V and P messages, psi/clipboard.py) keeps the
host's clipboard and the whiteboard in step.

Every session here runs the live launcher's own path headless
(simpos_live.replay: the viewer's raw events -> wininput's tables -> the
adapter -> the coordinator), with HAND-LIKE TIMING (as test_live.py
LiveFaults: the mouse moves every 10 ms, a quiet moment every 20 ms,
clicks held 90 ms, keys held 60 ms and 120 ms apart), and checks the frame
the viewer was sent (simpos_live.Peer) and the P messages it got.

  - test_pmacs_to_debugger: a goal typed in Pmacs between the mark and the
    point, the EDITOR MENU's To Whiteboard, a click on the debugger,
    control#"r" and RETURN: the debugger runs the goal (`> Success !!`,
    S = "7"); the host's clipboard got the text (one P); the read took
    it off the whiteboard (read_takes yes).
  - test_debugger_to_pmacs: a line typed in the debugger, control#"w"
    (the line written; the control code not echoed), then Pmacs's EDITOR
    MENU From Whiteboard puts it in the buffer; the host got it.
  - test_host_round_trip: the host's clipboard (Japanese and ASCII) put on
    the whiteboard (a V event), no P back (no echo), Pmacs's From
    Whiteboard puts it in with no glyph box (winfb.MISSING_DRAWS), two
    letters (x2) typed after it, To Whiteboard: the host gets the edited text,
    the Japanese intact.
  - test_host_to_debugger: the host's text pasted into the debugger's line
    by control#"r", its line break as a space (a paste does not end the
    line); no P back (no echo); an empty whiteboard's control#"r" beeps
    and pastes nothing.
  - test_typed_and_pasted (2026-12-15): winview --text's typed characters
    (C events) and a Mac paste (V) in one debugger line: typed, pasted by
    control#"r", typed again; the goal runs.
  - test_event_file: a V event (and a --text C) survives the event file (write_events /
    read_events: UTF-8 hex), so --record and a take-back's replay keep it.
  - test_viewer_clipboard: (only if pkg-config finds sdl2) the real viewer,
    headless (SDL_VIDEODRIVER=dummy, SDL's own clipboard, not the Mac's):
    with --text, an event file's C lines go out as C (typed) and its V
    line as a V message with the text, in order; a P
    message sets the viewer's clipboard and does not come back as a V.

Injections, OBSERVED 2026-12-15 (tools/inject_run.py
tools/injections/whiteboard.json on the tree merged with master 98d2f3a6,
16 of 16 caught; debugger_to_wb .. file_to_wb run test_simpos_shell.py /
test_simpos_files.py, the rest this file):
  read_leaves_object              test_pmacs_to_debugger, test_typed_and_pasted
  paste_ignored                   test_host_to_debugger, test_pmacs_to_debugger, test_typed_and_pasted
  line_not_written                test_debugger_to_pmacs
  pmacs_keeps_its_own             test_host_round_trip, test_pmacs_to_debugger
  line_break_ends_paste           test_host_to_debugger
  echo_not_suppressed             test_host_round_trip, test_host_to_debugger, test_typed_and_pasted
  bridge_never_sends              test_debugger_to_pmacs, test_host_round_trip, test_pmacs_to_debugger
  kanji_lost                      test_host_round_trip
  event_file_drops_clipboard      test_event_file
  viewer_events_clipboard_unsent  test_viewer_clipboard
  debugger_to_wb_writes_nothing   test_from_whiteboard, test_inspector_from_wb
  debugger_from_wb_name_ignored   test_from_whiteboard
  inspector_from_wb_same_object   test_inspector_from_wb
  file_to_wb_writes_label         test_to_whiteboard
  viewer_clipboard_sent_as_typed  test_viewer_clipboard
  paste_dropped_with_typing       test_host_round_trip, test_host_to_debugger, test_typed_and_pasted
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import simpos_live as L  # noqa: E402
import clipboard  # noqa: E402
import tutorial as TU  # noqa: E402
import winfb  # noqa: E402
import windev  # noqa: E402
import kl0 as K  # noqa: E402

DEBUGGER = (960, 150)                       # inside the debugger's window
EDITOR_MENU = TU.EDITOR_MENU_AT             # the right click in Pmacs
# the EDITOR MENU's items, MEASURED on the drawn screen (the menu's
# top-left at the mouse, 16 dots a row: From Whiteboard the 7th item)
FROM_WB = (EDITOR_MENU[0] + 95, EDITOR_MENU[1] + 123)
TO_WB = (EDITOR_MENU[0] + 95, EDITOR_MENU[1] + 139)
PMACS_TEXT = (43, 80)                       # the Pmacs window's first cell
DEBUGGER_TEXT = (723, 60)                   # the debugger's first cell
VARIABLES_TEXT = (723, 320)                 # the Variable Window's first cell


class Hand:
    """A hand-like event list (test_live.py LiveFaults.human, plus keys)."""

    def __init__(self, start='debugger'):
        pre, t, _p = L.compile_script(L.STARTS[start])
        self.ev, self.t, self.x, self.y = list(pre), t + 1000, 640, 480

    def tick(self, ms):
        for _ in range(ms // 20):
            self.t += 20
            self.ev.append((self.t, 'Q', []))

    def glide(self, x, y, ms=300):
        n = ms // 10
        for i in range(1, n + 1):
            self.t += 10
            self.ev.append((self.t, 'M', [self.x + (x - self.x) * i // n, self.y + (y - self.y) * i // n]))
            if i % 2 == 0:
                self.ev.append((self.t, 'Q', []))
        self.x, self.y = x, y

    def click(self, b=0, hold=90):
        self.t += 5
        self.ev += [(self.t, 'B', [b, 1, self.x, self.y]), (self.t, 'Q', [])]
        self.t += hold
        self.ev += [(self.t, 'B', [b, 0, self.x, self.y]), (self.t, 'Q', [])]

    def at(self, xy, b=0):
        self.glide(*xy)
        self.click(b)
        self.tick(600)

    def keys(self, line):
        """a script key line (wininput's: type, key, ctrlkey, ...), each
        key down 60 ms, the next 120 ms after"""
        downs = 0
        for p in L.W.expand(line):
            if p[0] == 'w':
                continue
            if p[0] == 'kd':
                if downs:
                    self.tick(60)
                downs += 1
                self.t += 1
                self.ev.append((self.t, 'K', [1, p[1]]))
            else:
                self.t += 1
                self.ev.append((self.t, 'K', [0, p[1]]))
        self.tick(100)

    def typed(self, text):
        """characters typed with winview --text (its C message, one event a
        character), 120 ms apart"""
        for ch in text:
            self.t += 120
            self.ev.append((self.t, 'C', [ord(ch)]))
            self.ev.append((self.t, 'Q', []))
        self.tick(100)

    def host(self, text):
        self.t += 1
        self.ev.append((self.t, 'V', [text]))
        self.tick(100)

    def pmacs(self):
        """the system menu's pmacs, the window swept at TU.SWEEP"""
        self.glide(*TU.SYSTEM_MENU)
        self.click(2)
        self.tick(100)
        self.click(2)
        self.tick(1500)
        self.at(TU.PMACS_ITEM)
        (x1, y1), (x2, y2) = TU.SWEEP
        self.at((x1, y1))
        self.glide((x1 + x2) // 2, (y1 + y2) // 2)
        self.tick(200)
        self.at((x2, y2))

    def run(self):
        self.tick(1500)
        peer = L.Peer()
        sess, stop, _inp = L.replay(self.ev, peer)
        return sess, stop, peer


def whiteboard(sess):
    wb = K.deref(sess.m.get_slot(K.ClassRef('simpos##coordinator'), 'whiteboard'))
    return wb, str(K.deref(sess.m.get_slot(wb, 'full')))


def cells(peer, xy, cols=44, rows=1):
    fr = winfb.Frame()
    fr.rows = list(peer.rows)
    return windev.read_cells(fr, xy[0], xy[1], cols, rows)


GOAL = ':get_number_string(#symbolizer,7,S).'


class Whiteboard(unittest.TestCase):

    def test_pmacs_to_debugger(self):
        h = Hand()
        h.pmacs()
        h.keys('ctrlkey @')
        h.keys('type ' + GOAL)
        h.at(EDITOR_MENU, 2)
        h.at(TO_WB)
        h.at(DEBUGGER)
        h.keys('ctrlkey r')
        h.keys('key enter')
        sess, stop, peer = h.run()
        self.assertEqual(stop.cause, 'would suspend', stop.detail)
        self.assertEqual(peer.clip, [GOAL])
        self.assertEqual(whiteboard(sess)[1], 'no')
        self.assertEqual(cells(peer, DEBUGGER_TEXT, 44, 2), [':- ' + GOAL, '> Success !!'])
        self.assertEqual(cells(peer, VARIABLES_TEXT, 20, 1), ['S = "7";'])
        self.assertEqual(cells(peer, PMACS_TEXT, 40, 1), [GOAL])

    def test_debugger_to_pmacs(self):
        h = Hand()
        h.at(DEBUGGER)
        h.keys('type hello whiteboard')
        h.keys('ctrlkey w')
        h.keys('key enter')
        h.pmacs()
        h.at(EDITOR_MENU, 2)
        h.at(FROM_WB)
        sess, stop, peer = h.run()
        self.assertEqual(stop.cause, 'would suspend', stop.detail)
        self.assertEqual(peer.clip, ['hello whiteboard'])
        self.assertEqual(cells(peer, DEBUGGER_TEXT, 44, 2), [':- hello whiteboard', '> Syntax error !!'])
        # the mark's cell and the cursor read as `[h]` and `#` (read_cells)
        self.assertEqual(cells(peer, PMACS_TEXT, 40, 1), ['[h]ello whiteboard#'])

    TEXT = 'ねこと日本語 cat'

    def test_host_round_trip(self):
        h = Hand()
        h.pmacs()
        h.host(self.TEXT)
        h.at(EDITOR_MENU, 2)
        h.at(FROM_WB)
        h.keys('type x2')
        h.at(EDITOR_MENU, 2)
        h.at(TO_WB)
        winfb.MISSING_DRAWS.clear()
        sess, stop, peer = h.run()
        self.assertEqual(stop.cause, 'would suspend', stop.detail)
        self.assertEqual(winfb.MISSING_DRAWS, {})
        self.assertEqual(peer.clip, [self.TEXT + 'x2'])
        wb, full = whiteboard(sess)
        self.assertEqual(full, 'yes')
        self.assertEqual(K.deref(sess.m.get_slot(wb, 'term')).codes(), clipboard.to_codes(self.TEXT + 'x2'))

    def test_host_to_debugger(self):
        h = Hand()
        h.at(DEBUGGER)
        h.keys('ctrlkey r')             # the whiteboard empty: a beep
        h.host(GOAL.replace(',S', ',\nS'))     # a line break: a space in the line
        h.keys('ctrlkey r')
        h.keys('key enter')
        sess, stop, peer = h.run()
        self.assertEqual(stop.cause, 'would suspend', stop.detail)
        self.assertEqual(peer.clip, [])          # the host's own text: no echo
        self.assertEqual(cells(peer, DEBUGGER_TEXT, 44, 2), [':- ' + GOAL.replace(',S', ', S'), '> Success !!'])
        beeps = [K.deref(sess.m.get_slot(w, 'beeps')) for w in windows(sess, 'debugger_listener_window')]
        self.assertEqual(beeps, [1])

    def test_typed_and_pasted(self):
        # winview --text's typed characters (C) and a Mac paste (V) in one
        # session: the goal's head typed, its tail pasted by control#"r",
        # then more typed after the paste
        h = Hand()
        h.at(DEBUGGER)
        h.typed(':get_number_string(')
        h.host('#symbolizer,7,')
        h.keys('ctrlkey r')
        h.typed('S).')
        h.keys('key enter')
        sess, stop, peer = h.run()
        self.assertEqual(stop.cause, 'would suspend', stop.detail)
        self.assertEqual(peer.clip, [])
        self.assertEqual(cells(peer, DEBUGGER_TEXT, 44, 2), [':- ' + GOAL, '> Success !!'])
        self.assertEqual(whiteboard(sess)[1], 'no')

    def test_event_file(self):
        d = tempfile.mkdtemp(prefix='wb_events')
        try:
            p = os.path.join(d, 'e.events')
            evs = [(4, 'C', [ord('ね')]), (5, 'V', [self.TEXT + '\nline # 2']), (6, 'Q', [])]
            L.write_events(p, evs)
            self.assertEqual(L.read_events(p), evs)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_viewer_clipboard(self):
        if subprocess.run(['pkg-config', '--exists', 'sdl2']).returncode:
            self.skipTest('no sdl2')
        d = tempfile.mkdtemp(prefix='wbv')
        try:
            viewer = os.path.join(d, 'winview')
            b = subprocess.run([os.path.join(HERE, '..', 'tools', 'winview', 'build.sh'), viewer],
                               capture_output=True, text=True)
            self.assertEqual(b.returncode, 0, b.stderr)
            with open(os.path.join(d, 'ev.events'), 'w') as f:
                f.write('100 M 10 10\n150 C 61\n200 V %s\n250 C 306d\n400 M 20 20\n'
                        % self.TEXT.encode().hex())
            vp = subprocess.Popen([viewer, 'v.sock', '--events', 'ev.events', '--linger', '1500', '--text'],
                                  cwd=d,
                                  env=dict(os.environ, SDL_VIDEODRIVER='dummy'),
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cwd = os.getcwd()
            os.chdir(d)
            try:
                v = L.Viewer('v.sock')
            finally:
                os.chdir(cwd)
            v.send(L.message('H', struct.pack('>HH', 64, 8) + b't'))
            v.send(L.message('P', 'from SIMPOS 日本'.encode()))
            v.send(L.message('F', struct.pack('>HH', 64, 8) + bytes(64)))
            got, t0 = [], time.time()
            while not v.closed and time.time() - t0 < 20:
                got += v.poll(0.1)
            vp.wait(timeout=20)
            self.assertEqual([g[2] for g in got if g[1] == 'V'], [[self.TEXT]])
            # --text's typed characters arrive too, as C, around the paste
            self.assertEqual([g[2] for g in got if g[1] in ('C', 'V')],
                             [[ord('a')], [self.TEXT], [ord('ね')]])
        finally:
            shutil.rmtree(d, ignore_errors=True)


def windows(sess, cls):
    out = []
    ws = K.deref(sess.m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while isinstance(ws, K.Cons):
        w = K.deref(ws.args[0])
        if cls in str(w):
            out.append(w)
        ws = K.deref(ws.args[1])
    return out


def shots(out):
    """the screens of a whiteboard paste (docs/simpos/screens/whiteboard_*.png),
    each the frame the viewer was sent at that point of the sessions above"""
    def png(h, name):
        _sess, _stop, peer = h.run()
        fr = winfb.Frame()
        fr.rows = list(peer.rows)
        path = os.path.join(out, 'whiteboard_%s.png' % name)
        with open(path, 'wb') as f:
            f.write(windev.png_bytes(fr))
        print(path)
    h = Hand()
    h.pmacs()
    h.keys('ctrlkey @')
    h.keys('type ' + GOAL)
    h.at(EDITOR_MENU, 2)
    png(h, '1_to_whiteboard_menu')
    h.at(TO_WB)
    h.at(DEBUGGER)
    h.keys('ctrlkey r')
    png(h, '2_debugger_control_r')
    h.keys('key enter')
    png(h, '3_debugger_ran_it')
    h = Hand()
    h.pmacs()
    h.host(Whiteboard.TEXT + '\nfrom the Mac clipboard')
    h.at(EDITOR_MENU, 2)
    h.glide(*FROM_WB)
    png(h, '4_from_whiteboard_menu')
    h.click()
    h.tick(600)
    png(h, '5_mac_text_in_pmacs')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--png']:
        shots(sys.argv[2])
        sys.exit(0)
    unittest.main()
