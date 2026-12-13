#!/usr/bin/env python3
"""Window M11's live view (2026-11-26, OURS): the stand-in SIMPOS driving
tools/winview, run headless (tools/simpos_live.py).

    python3 -I psi/test_live.py          (~40 s; the winview leg needs sdl2)

The recorded mode: a session's events (psi/live_sessions/*.script, a
user's keys and mouse at the viewer, compiled to the viewer's raw events
and written to an event file and read back) run through simpos_live's
Session, the live launcher's own path: the viewer's events -> wininput.py's
tables -> the adapter -> the coordinator's events, given at quiet moments
as the scripted tests' are; the device's commands teed to simpos_live's
frame and sent as the protocol's H, F and R messages.  The frame checked is
the one REBUILT FROM THOSE MESSAGES (simpos_live.Peer, as winview.c blits
them), and it must equal the scripted tests' pins:

  - test_live_pins:
      debugger_dialogue  test_boot_route.py SCREEN_SHA (shifted punctuation,
                         RETURN, the system menu by mouse#rr)
      debugger_rubout    the same dots, typed with mistakes taken back by
                         Backspace and Delete (getl/2's rubout, window M11,
                         OURS), across the debugger's wrapped line and in
                         the unechoed password
      system_menu        test_espc.py Window MENU_PINS['boxed']
      pmacs_editor       Window M10_PINS['pmacs'] (Ctrl letters as control
                         codes: C-n, C-x C-s; the M10 harness's `start`)
      manipulator_reshape  Window SHOT_PINS['reshaped'] (the middle button,
                         left clicks 500 ms apart, a move between batches)
      manipulator_hide   Window SHOT_PINS['hidden'] (HIDE: the save area
                         restored)
      editor_menu        Window M10_PINS['editor_menu'] (one right click,
                         mouse#r after the double-click time, not rr)
    and the frame the viewer was sent = the device's frame.
  - test_live_keys: the viewer's raw events -> the coordinator's events, by
    the tables: the named keys (espc.KEY_CODES), pf#, Ctrl, Shift,
    Option+left = middle (OURS), double clicks within 400 ms, and two
    clicks 500 ms apart staying single.
  - test_live_takeback: the live loop (simpos_live.sessions) on a stand-in
    viewer: a click on the system menu's `pmacs` (no stand-in class: a
    refusal) is taken back by running the session again without its
    batch; the line typed next reaches the debugger, and the events kept
    replay to the frame the viewer was last sent.
  - test_live_winview: (only if pkg-config finds sdl2) the real viewer,
    built from tools/winview, headless (SDL_VIDEODRIVER=dummy): its
    --events pushes debugger_dialogue's events into SDL's own queue, so
    they leave through winview's event code with its time stamps; the live
    launcher (`live --start none`) takes them as a user's; the viewer's own
    --dump of its last frame = SCREEN_SHA, and the launcher's --record of
    the session replays to it.

Injections, OBSERVED (2026-11-26, each into the file itself, restored with
cp and checked with cmp; this file run; the subtests named by session):
  I1 tools/wininput.py key_event: Shift lost on digits and punctuation (a
     wrong key mapping; the script compiler, which uses only the tables, is
     unaffected): test_live_keys FAIL, test_live_pins FAIL
     (debugger_dialogue, debugger_rubout), test_live_winview FAIL.
  I2 psi/windev.py Device.run: the tee skips the glyph command (a dropped
     tee command): test_live_pins FAIL (all five sessions: the viewer's
     frame differs from the pin), test_live_winview FAIL; _keys OK.
  I3 tools/simpos_live.py LiveAdapter: Ctrl with a letter sends the JIS
     code (win_kl0_host's Adapter's way): test_live_keys FAIL,
     test_live_pins FAIL (pmacs_editor); _winview OK.
  I4 psi/standin/standard_io_window.esp: BS and DEL kept in the line (no
     rubout): test_live_pins FAIL (debugger_rubout) only.
  I5 tools/simpos_live.py Screen.flush: the changed band sent one row
     short: test_live_pins FAIL (all five), test_live_winview FAIL; _keys
     OK.
  I6 tools/simpos_live.py sessions: the take-back drops one event more
     (the quiet mark before the refused batch): test_live_takeback FAIL
     only.
(I1-I5 were run before test_live_takeback existed, I6 after it; all six
before manipulator_hide and editor_menu joined test_live_pins.)
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'tools')
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)

import espc  # noqa: E402
import simpos_live as L  # noqa: E402
import test_boot_route as BR  # noqa: E402
import test_espc as T  # noqa: E402

SESSIONS = os.path.join(HERE, 'live_sessions')


def pins():
    W = T.Window
    return {'debugger_dialogue': (BR.SCREEN_SHA, None),
            'debugger_rubout': (BR.SCREEN_SHA, None),
            'system_menu': W.MENU_PINS['boxed'],
            'pmacs_editor': W.M10_PINS['pmacs'],
            'manipulator_reshape': W.SHOT_PINS['reshaped'],
            'manipulator_hide': W.SHOT_PINS['hidden'],
            'editor_menu': W.M10_PINS['editor_menu'],
            'pmacs_edit': W.M10_PINS['pmacs_edit']}


def compiled(name, path):
    with open(os.path.join(SESSIONS, name + '.script')) as f:
        evs, _t, _p = L.compile_script(f.read().splitlines())
    L.write_events(path, evs)
    return L.read_events(path)


def K_codes(text):
    import kl0
    return kl0.Str(text).codes()


def dots(rows):
    return sum(bin(r).count('1') for r in rows)


class Live(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='test_live')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_live_pins(self):
        for name, (sha, n) in sorted(pins().items()):
            with self.subTest(session=name):
                self.pinned(name, sha, n)

    def pinned(self, name, sha, n):
        events = compiled(name, os.path.join(self.tmp, name + '.events'))
        peer = L.Peer()
        sess, stop, inp = L.replay(events, peer)
        self.assertEqual(stop.cause, 'would suspend', name)
        self.assertEqual(inp.errors, 0, name)
        got = peer.pbm()
        self.assertEqual(hashlib.sha256(got).hexdigest(), sha, name)
        if n is not None:
            self.assertEqual(dots(peer.rows), n, name)
        self.assertEqual(got, sess.dev.frame.pbm(), name)
        self.assertGreater(peer.counts.get('R', 0), 0, name)

    def keys(self, lines):
        evs, t, _p = L.compile_script(lines + ['quiet'])
        inp = L.Input()
        out = []
        nb = L.file_source(evs, inp)
        while True:
            b = nb()
            if b is None:
                return out
            out += b

    def test_live_keys(self):
        K = espc.KEY_CODES
        J = L.W.jis
        self.assertEqual(self.keys(['type a:Z)']), [['key', J(c)] for c in 'a:Z)'])
        self.assertEqual(self.keys(['key enter', 'key kpenter', 'key bs', 'key del', 'key tab', 'key esc',
                                    'key up', 'key down', 'key left', 'key right', 'key insert',
                                    'key pause']),
                         [['key', K[n]] for n in ('cr', 'enter', 'bs', 'del', 'tab', 'esc', 'up', 'down',
                                                  'left', 'right', 'help', 'abort')])
        self.assertEqual(self.keys(['key f1', 'key f12', 'shiftkey f1', 'shiftkey f7', 'shiftkey f8']),
                         [['key', espc.PF_BASE + n] for n in (0, 11, 12, 18, 7)])
        self.assertEqual(self.keys(['ctrlkey x', 'ctrlkey s', 'ctrlkey n', 'ctrlkey a', 'ctrlkey j',
                                    'ctrlkey g', 'ctrlkey 1', 'altkey q']),
                         [['key', c] for c in (24, 19, 14, 1, 10, 7, J('1'), J('q'))])
        # Ctrl-Space and Ctrl-2: control#"@", 0 (the Pmacs
        # reconstruction's mark key, OURS); Ctrl with another digit is the digit
        self.assertEqual(self.keys(['ctrlkey 2', 'down ctrl', 'type x y', 'up ctrl', 'ctrlkey 3']),
                         [['key', c] for c in (0, 24, 0, 25, J('3'))])
        self.assertEqual(self.keys(['click r 640 560', 'click r 640 560', 'click l 10 20', 'wait 500',
                                    'click l 30 40', 'down alt', 'click l 50 60', 'up alt', 'wait 500', 'click m 1 2',
                                    'click m 1 2', 'moveto 7 8']),
                         [['mouse', 'rr', 640, 560], ['mouse', 'l', 10, 20], ['mouse', 'l', 30, 40],
                          ['mouse', 'm', 50, 60], ['mouse', 'mm', 1, 2], ['move', 7, 8]])
        # a move is held until the quiet moment, or dropped by a click
        self.assertEqual(self.keys(['moveto 5 5', 'moveto 6 6', 'click l 9 9']), [['mouse', 'l', 9, 9]])

    def test_live_takeback(self):
        # the live loop (simpos_live.sessions) on a stand-in viewer: the
        # system menu's `spooler` (its class not stood in: a refusal; until
        # P1, 2026-12-03, the item was `pmacs`, now a program) is
        # taken back, the session runs again without that batch, and the
        # line typed next reaches the debugger; the events kept replay to
        # the frame the viewer was last sent
        class FakeViewer:
            def __init__(self, groups):
                self.groups, self.closed, self.t = list(groups), False, 10 ** 6
                self.peer = L.Peer()

            def send(self, data):
                self.peer(data)

            def now(self):
                return self.t + 1000

            def poll(self, timeout):
                if not self.groups:
                    self.closed = True
                    return [(self.now(), 'X', [])]
                g = self.groups.pop(0)
                self.t = g[-1][0]
                return g

        def group(lines, t):
            evs, t, _p = L.compile_script(lines, t)
            return evs, t + 1000
        pre, t, _p = L.compile_script(L.STARTS['debugger'])
        menu, t = group(['click r 640 560', 'click r 640 560', 'click l 700 669'], t + 1000)
        line, t = group(['type :create(#process,P).', 'key enter'], t)
        v = FakeViewer([menu, line])
        taken = list(pre)
        self.assertEqual(L.sessions(v, taken, []), 1)
        self.assertEqual([e for e in taken if e[1] != 'Q'], pre[:-1] + line)
        peer = L.Peer()
        sess, stop, inp = L.replay(taken, peer)
        self.assertEqual(peer.pbm(), v.peer.pbm())
        self.assertEqual([b for b in sess.batches if any(e[0] == 'key' for e in b)],
                         [[['key', c] for c in K_codes(':create(#process,P).') + [13]]])

    def test_live_mendels(self):
        # MENDELS in the live view (`--program mendels`): the session
        # mendels_top_menu (start mendels, then the person's left click on
        # the Top Menu's `bind`) through the live path (the viewer's raw
        # events, the adapter, the coordinator's event stream at the idle
        # moment after the scripted RETURN); the frame rebuilt from the
        # protocol's messages is the scripted pick's (psi/test_mendels.py
        # test_replay: BIND_FRAME, docs/simpos/screens/mendels_bind.png),
        # PIMOS's packets the tape's to its end
        import test_mendels as TM
        import windev
        events = compiled('mendels_top_menu', os.path.join(self.tmp, 'm.events'))
        peer = L.Peer()
        sess, stop, inp = L.replay(events, peer)
        self.assertIsInstance(sess, L.MendelsSession)
        self.assertEqual('%s: %s' % (stop.cause, stop.detail), TM.STOP)
        self.assertEqual(inp.errors, 0)
        self.assertEqual(sess.batches, [[['mouse', 'l', 491, 29]]])
        # the scripted run's last exchange (the create step's, empty both
        # ways) left, and the tape's drive after it (since the compile
        # step, 2026-12-01: test_mendels.SCRIPTED): this session stops
        # before the create click
        self.assertEqual(sess.psi.diverged, None)
        self.assertEqual(sess.left[0], dict(from_psi=[], to_psi=[]))
        self.assertEqual(len(sess.left), TM.EXCHANGES - TM.SCRIPTED + 1)
        self.assertEqual(sess.psi.pick_at, [])
        got = peer.pbm()
        self.assertEqual(got, sess.dev.frame.pbm())
        self.assertEqual((hashlib.sha256(got).hexdigest(), dots(peer.rows)), TM.BIND_FRAME)
        with open(TM.BIND, 'rb') as f:
            self.assertEqual(windev.png_bytes(sess.dev.frame), f.read())
        self.assertGreater(peer.counts.get('R', 0), 0)

    def test_live_mendels_winview(self):
        # the same click through the real viewer (headless, as
        # test_live_winview): `live --program mendels`, the click pushed
        # by winview's --events; its own --dump of the last frame is the
        # pin, and the launcher's --record replays to it
        if subprocess.run(['pkg-config', '--exists', 'sdl2']).returncode != 0:
            self.skipTest('pkg-config finds no sdl2: the winview leg is not run')
        import test_mendels as TM
        viewer = os.path.join(self.tmp, 'winview')
        r = subprocess.run([os.path.join(TOOLS, 'winview', 'build.sh'), viewer],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        evs, _t, _p = L.compile_script(['click l 491 29', 'quiet'], 10)
        events = os.path.join(self.tmp, 'm.events')
        L.write_events(events, evs)
        dump, rec = os.path.join(self.tmp, 'dump.pbm'), os.path.join(self.tmp, 'm.rec')
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', WINVIEW=viewer)
        r = subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'simpos_live.py'), 'live',
                            '--program', 'mendels', '--viewer-arg', '--events', '--viewer-arg', events,
                            '--viewer-arg', '--dump', '--viewer-arg', dump, '--viewer-arg', '--linger',
                            '--viewer-arg', '20000', '--record', rec],
                           env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertNotIn('refused', r.stderr)
        with open(dump, 'rb') as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), TM.BIND_FRAME[0])
        peer = L.Peer()
        sess, stop, inp = L.replay(L.read_events(rec), peer)
        self.assertEqual(hashlib.sha256(peer.pbm()).hexdigest(), TM.BIND_FRAME[0])

    def test_live_mendels_create(self):
        # the session mendels_create (start mendels, the person's left
        # clicks on the Top Menu's `bind` and on the graphic editor's
        # `create`) through the live path: the frame rebuilt from the
        # protocol's messages is the scripted picks' (psi/test_mendels.py
        # test_replay: CREATE_FRAME, docs/simpos/screens/mendels_create.png,
        # the `create` menu open for the owner's net), PIMOS's packets the
        # tape's to its end
        import test_mendels as TM
        import windev
        events = compiled('mendels_create', os.path.join(self.tmp, 'c.events'))
        peer = L.Peer()
        sess, stop, inp = L.replay(events, peer)
        self.assertIsInstance(sess, L.MendelsSession)
        self.assertEqual('%s: %s' % (stop.cause, stop.detail), TM.STOP)
        self.assertEqual(inp.errors, 0)
        self.assertEqual(sess.batches, [[['mouse', 'l', 491, 29]], [['mouse', 'l', 569, 50]]])
        # the scripted run's exchanges used up; the tape's drive left (since
        # the compile step, 2026-12-01: test_mendels.SCRIPTED)
        self.assertEqual((sess.psi.diverged, len(sess.left)), (None, TM.EXCHANGES - TM.SCRIPTED))
        self.assertTrue(sess.mendels.bind_menu_waits(sess.m))
        got = peer.pbm()
        self.assertEqual(got, sess.dev.frame.pbm())
        self.assertEqual((hashlib.sha256(got).hexdigest(), dots(peer.rows)), TM.CREATE_FRAME)
        with open(TM.CREATE, 'rb') as f:
            self.assertEqual(windev.png_bytes(sess.dev.frame), f.read())

    def test_live_mendels_create_winview(self):
        # the owner's command (psi/readme/mendels_title.md "The graphic editor's
        # create"): `live --program mendels --pre
        # psi/live_sessions/mendels_create.script` through the real viewer
        # (headless): the session's events replayed before the viewer's,
        # and the viewer's own --dump is the create step's frame; the
        # launcher's --record replays to it
        if subprocess.run(['pkg-config', '--exists', 'sdl2']).returncode != 0:
            self.skipTest('pkg-config finds no sdl2: the winview leg is not run')
        import test_mendels as TM
        viewer = os.path.join(self.tmp, 'winview')
        r = subprocess.run([os.path.join(TOOLS, 'winview', 'build.sh'), viewer],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        # the viewer's own events: one quiet moment (winview's --linger
        # counts from the end of its --events; with none it stays open)
        evs, _t, _p = L.compile_script(['quiet'], 10)
        events = os.path.join(self.tmp, 'q.events')
        L.write_events(events, evs)
        dump, rec = os.path.join(self.tmp, 'cdump.pbm'), os.path.join(self.tmp, 'c.rec')
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', WINVIEW=viewer)
        r = subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'simpos_live.py'), 'live',
                            '--program', 'mendels', '--pre',
                            os.path.join(HERE, 'live_sessions', 'mendels_create.script'),
                            '--viewer-arg', '--events', '--viewer-arg', events,
                            '--viewer-arg', '--dump', '--viewer-arg', dump, '--viewer-arg', '--linger',
                            '--viewer-arg', '20000', '--record', rec],
                           env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertNotIn('refused', r.stderr)
        with open(dump, 'rb') as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), TM.CREATE_FRAME[0])
        peer = L.Peer()
        sess, stop, inp = L.replay(L.read_events(rec), peer)
        self.assertEqual(hashlib.sha256(peer.pbm()).hexdigest(), TM.CREATE_FRAME[0])

    def test_live_winview(self):
        if subprocess.run(['pkg-config', '--exists', 'sdl2']).returncode != 0:
            self.skipTest('pkg-config finds no sdl2: the winview leg is not run')
        viewer = os.path.join(self.tmp, 'winview')
        r = subprocess.run([os.path.join(TOOLS, 'winview', 'build.sh'), viewer],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        events = os.path.join(self.tmp, 'd.events')
        compiled('debugger_dialogue', events)
        dump, rec = os.path.join(self.tmp, 'dump.pbm'), os.path.join(self.tmp, 'd.rec')
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', WINVIEW=viewer)
        r = subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'simpos_live.py'), 'live',
                            '--start', 'none', '--viewer-arg', '--events', '--viewer-arg', events,
                            '--viewer-arg', '--dump', '--viewer-arg', dump, '--viewer-arg', '--linger',
                            '--viewer-arg', '10000', '--record', rec],
                           env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertNotIn('refused', r.stderr)
        with open(dump, 'rb') as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), BR.SCREEN_SHA)
        peer = L.Peer()
        sess, stop, inp = L.replay(L.read_events(rec), peer)
        self.assertEqual(hashlib.sha256(peer.pbm()).hexdigest(), BR.SCREEN_SHA)


# ------------------------------------------------- long sessions (2026-12-08)
def long_edit(reps=1):
    """The long Pmacs edit (OURS, psi/readme/live_speed.md): the tutorial's
    Pmacs window, then per rep 40 lines typed (the window scrolls), C-p x12
    and an edit in the middle of the text (insert, RETURN splitting a line,
    Backspace joining it again, C-k and C-y, C-d, DEL), C-v and ESC v
    (paging), C-x 2 (two views: typing in each, C-x o between them), C-x 1,
    C-x C-f to a new file (another buffer, five lines), C-x b back to main
    and typing there.  Script lines for tutorial.compile_lines."""
    import tutorial as TU
    out = []
    for _name, lines in TU.pmacs_script()[:3]:
        out += lines
    for r in range(reps):
        for i in range(40):
            out += [('text', 'line %d.%d abcdefghij' % (r, i)), 'key enter']
        out += ['ctrlkey p'] * 12 + ['ctrlkey a', ('text', 'XY'), 'key enter', 'key bs', 'key bs',
                                     'ctrlkey e', ('text', ' tail'), 'ctrlkey a', 'ctrlkey k', 'ctrlkey y',
                                     'ctrlkey n', 'ctrlkey d', 'ctrlkey d', 'key del']
        out += ['ctrlkey v', 'key esc', ('text', 'v'), 'key esc', ('text', 'v'), ('text', 'after paging')]
        out += ['ctrlkey x', ('text', '2'), ('text', 'in the upper view'), 'key enter',
                'ctrlkey x', ('text', 'o'), 'ctrlkey n', ('text', 'lower'), 'ctrlkey x', ('text', 'o'),
                ('text', 'upper again'), 'ctrlkey x', ('text', '1')]
        out += ['ctrlkey x', 'ctrlkey f', ('text', 'other%d.esp' % r), 'key enter']
        for i in range(5):
            out += [('text', 'other %d' % i), 'key enter']
        out += ['ctrlkey x', ('text', 'b'), ('text', 'main'), 'key enter', 'ctrlkey e',
                ('text', 'back in main'), 'key enter']
    return out


def one_key_a_batch(lines):
    """Script lines -> events with a quiet moment after every key's release
    (slow typing, as the live loop takes it)."""
    import tutorial as TU
    evs, _t, _pos = TU.compile_lines(lines, 0, None)
    out = []
    for e in evs:
        out.append(e)
        if e[1] == 'K' and e[2][0] == 0:
            out.append((e[0], 'Q', []))
    return out


def pmacs_registers(m):
    """(choice points, trail length) of the Pmacs program's process (its
    third choice point is its goal's), wherever its registers are."""
    import kl0 as K

    def mine(stack):
        return len(stack) > 2 and isinstance(stack[2].alt[0], K.Syn) and 'pmacs:goal' in str(stack[2].alt[0].id)
    for _k, (_p, regs) in m.saved.items():
        if mine(regs[5]):
            return len(regs[5]), len(regs[6])
    if mine(m.stack):
        return len(m.stack), len(m.trail)
    return None


class LiveMemory(unittest.TestCase):
    """Long SIMPOS live sessions (2026-12-08, OURS; owner decision
    2026-12-08 "Yes, in OURS code only"; psi/readme/live_speed.md):

      - test_leaf_cuts: the stand-ins' base clauses that left a choice point
        behind (their `[]` clause first, no cut), each now cut, called
        directly: no choice point is left.  The ones a measurement found
        (one key a batch through the tutorial's first file, the choice
        points left on the Pmacs process's stack by predicate):
        pmacs_display append/3 (12,216), count_lines/3 (since removed),
        drawn_rows/5, cached/3, cache/3 (1,018 each), coordinator
        unpeel/1 (1,933), part_of/3 and lifted_in/2 (1,900 each),
        editor_text_buffer append/3 (1,015) and put_codes/4 (994),
        waiting_queue append/3 (1,023), post_queue reverse/3 (1,018);
        and editor_text_buffer lines/3 (now counts put/4's codes).
      - test_pmacs_fails_back: the Pmacs program's command loop fails back
        after each input (editor_command_interpreter.esp THE LOOP FAILS
        BACK): over 60 keys typed one a batch its process's choice points
        and trail stay flat (before: about 25 choice points and 3,200
        trailed bindings more per key); C-x C-z then still ends the loop
        (the process gone, the session waiting for input).
      - test_long_edit: the long Pmacs edit (long_edit()) one key a batch,
        1,032 batches: every batch's frame is the one master 8f84e17e's
        whole-text redisplay drew (the digest of the 1,032 frame shas and
        the last frame, OBSERVED on 8f84e17e), and at every batch each
        pooled buffer's kept line count (`lines`) is its text's count of
        codes 10.  The incremental redisplay (pmacs_display.esp REDISPLAY
        FROM WHAT CHANGED) is the other side of the digest.

    Injections, OBSERVED (2026-12-08, tools/inject_run.py
    tools/injections/live_memory.json: each into the file itself, restored
    by reversing the patch; these three tests run):
      J1 editor_command_interpreter: the Pmacs loop recursive again
         (fails_back never taken): test_pmacs_fails_back FAIL only.
      J2 pmacs_display append/3's `[]` clause uncut: test_leaf_cuts FAIL
         only.
      J3 coordinator unpeel/1's `[]` clause uncut: test_leaf_cuts FAIL only.
      J4 editor_text_buffer cut/3 does not count the codes 10 it cuts out:
         test_long_edit FAIL only.
      J5 pmacs_display: the rows above the point's line kept whenever the
         change is below the first shown line (not below the point's
         line's start): test_long_edit FAIL only.
      J6 pmacs_display: the point line's kept start used even when the
         text below it changed: test_long_edit FAIL only.
      J7 pmacs_display: the mode line's codes kept when only the line
         count changed: test_long_edit FAIL only.
      J8 editor_command_interpreter: the failing loop never ends (C-x C-z's
         done not seen): test_pmacs_fails_back FAIL only.

    Also (2026-12-08, the same tool, psi/test_live.py, test_tutorial.py,
    test_espc.py run): editor_text_buffer :load_file setting `lines` to 0
    (not the file's count of codes 10): test_win_m10_scroll and
    test_win_pmacs_page_and_input FAIL (test_espc.py)."""

    # OBSERVED on master 8f84e17e (the whole-text redisplay, the recursive
    # loop): 1,032 batches.  Re-pinned 2026-12-12 for the mark drawn in
    # reverse video (pmacs.md §4.2, owner decision 2): with mark_at/2 and
    # input_at/2 in pmacs_display made to fail, the old pin
    # (1032, '7fac8d26ff77e84d', '2272c8bd31c1a92f') still held, every
    # batch's frame alike, so only the mark cells moved
    LONG_EDIT = (1032, 'f1063ac4c8cdc517', 'c4ef26161b08922b')

    def test_leaf_cuts(self):
        import kl0 as K
        sess = L.Session(L.Screen(None))
        m = sess.m
        d = K.make_instance(m, 'simpos##pmacs_display')
        cases = [
            ('simpos##pmacs_display', 'append', [K.NIL, K.Cons(1, K.NIL), K.Var()]),
            ('simpos##pmacs_display', 'drawn_rows', [0, K.NIL, K.Atom('none'), 0, K.Var()]),
            ('simpos##pmacs_display', 'cached', [d, K.Atom('mode'), K.Var()]),
            ('simpos##pmacs_display', 'cache', [d, K.Atom('mode'), K.NIL]),
            ('simpos##editor_text_buffer', 'append', [K.NIL, K.NIL, K.Var()]),
            ('simpos##editor_text_buffer', 'put_codes', [K.NIL, 0, 3, K.Var()]),
            ('simpos##editor_text_buffer', 'lines', [K.NIL, 1, K.Var()]),
            ('simpos##coordinator', 'lifted_in', [K.NIL, 0]),
            ('simpos##coordinator', 'part_of', [K.NIL, 0, K.Var()]),
            ('simpos##coordinator', 'unpeel', [K.NIL]),
            ('simpos##waiting_queue', 'append', [K.NIL, K.NIL, K.Var()]),
            ('simpos##post_queue', 'reverse', [K.NIL, K.NIL, K.Var()]),
        ]
        for cid, name, args in cases:
            with self.subTest(pred='%s %s/%d' % (cid, name, len(args))):
                (p,) = [p for p in m.lib.templates[cid].locals if (p.name, p.arity) == (name, len(args))]
                left = None
                for _ in m.solve((m.code(cid), p.offset), list(args)):
                    left = len(m.stack)
                    break
                self.assertEqual(left, 0)

    def test_pmacs_fails_back(self):
        import tutorial as TU
        lines = []
        for _name, ls in TU.pmacs_script()[:3]:
            lines += ls
        lines += [('text', 'abcdefghijklmnopqrstuvwxyz'), 'key enter', ('text', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
                  'key enter', ('text', '0123456'), 'ctrlkey x', 'ctrlkey z']
        evs = one_key_a_batch(lines)
        sess = L.Session(L.Screen(None))
        src = L.file_source(evs, L.Input())
        regs = []

        def nb():
            regs.append(pmacs_registers(sess.m))
            return src()
        stop = sess.run(nb)
        # C-x C-z still ends the failing loop: the program's process is
        # gone (its window killed) and the session waits for input
        self.assertEqual(stop.cause, 'would suspend')
        self.assertIsNone(regs[-1], regs[-3:])
        regs = [r for r in regs if r]
        self.assertGreater(len(regs), 60)
        last = regs[-50:]
        self.assertEqual({c for c, _t in last}, {last[0][0]}, last)
        trails = [t for _c, t in last]
        self.assertLess(max(trails) - min(trails), 50, trails)

    def test_long_edit(self):
        import kl0 as K
        import windev
        evs = one_key_a_batch(long_edit())
        sess = L.Session(L.Screen(None))
        m = sess.m
        src = L.file_source(evs, L.Input())
        shas, bad, first = [], [], []
        pool = K.ClassRef('simpos##editor_text_buffer')

        def nb():
            # the frame after each batch (not before the first)
            if first:
                shas.append(windev.pbm_sha256(sess.dev.frame)[:16])
            first.append(1)
            p = K.deref(m.get_slot(pool, 'pool'))
            while isinstance(p, K.Cons):
                b = K.deref(p.args[0])
                text = K.deref(m.get_slot(b, 'text'))
                buf = K.deref(m.get_slot(b, 'buf'))
                if isinstance(buf, K.Str):
                    cs = buf.code_list()
                    g, e = K.deref(m.get_slot(b, 'gap')), K.deref(m.get_slot(b, 'gap_end'))
                    n = cs[:g].count(10) + cs[e:].count(10)
                else:
                    n = 0
                    while isinstance(text, K.Cons):
                        n += K.deref(text.args[0]) == 10
                        text = K.deref(text.args[1])
                if K.deref(m.get_slot(b, 'lines')) != n:
                    bad.append((len(shas), n, K.deref(m.get_slot(b, 'lines'))))
                p = K.deref(p.args[1])
            return src()
        sess.run(nb)
        digest = hashlib.sha256(''.join(shas).encode()).hexdigest()[:16]
        self.assertEqual((len(shas), digest, windev.pbm_sha256(sess.dev.frame)[:16]), self.LONG_EDIT)
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
