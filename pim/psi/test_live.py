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

The host's layout (2026-12-14): LiveFaults test_host_text (winview's C
messages -> JIS codes: `@ : ^ yen _ [ ] \`, kana, kanji, Option as Meta,
Option-yen the backslash, an unmapped character dropped; the event file's
C lines; in the debugger, `@:^_` as text = the same typed by keys) and
Live test_live_winview_text (the real viewer, --text: --events C lines
pushed as SDL_TEXTINPUT leave as C, a pushed Return as K; the record
replays to the viewer's dump).  The real keys of a JIS layout are
checked on Linux by tools/linux_container_test.sh.  Injections, OBSERVED
(tools/injections/host_keyboard.json, run by tools/inject_run.py on
test_host_text, test_live_winview_text, test_live_winview,
test_us_layout, test_live_keys):
  yen_not_mapped (the yen sign left to euc_jp, which gives none):
     test_host_text only.
  ascii_by_codec (`~` left to euc_jp): test_host_text only.
  alt_not_meta (no ESC with Option held): test_host_text only.
  synthetic_keys_suppressed (winview --text holds back pushed keys too):
     test_live_winview only.
  text_not_sent (winview sends no C): test_live_winview_text only.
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
                         # Option (Alt) + q: ESC, q (Meta, since 2026-12-13)
                         [['key', c] for c in (24, 19, 14, 1, 10, 7, J('1'), 27, J('q'))])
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
        # system menu's `pattern editor` (its class hidden: a refusal;
        # `spooler` until the spooler manipulator, 2026-12-26; until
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
        menu, t = group(['click r 640 560', 'click r 640 560', 'click l 700 685'], t + 1000)
        line, t = group(['type :create(#process,P).', 'key enter'], t)
        v = FakeViewer([menu, line])
        taken = list(pre)
        import simpos_tools
        with simpos_tools.class_not_loaded('pattern_editor'):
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

    def test_live_winview_text(self):
        # (2026-12-14) the real viewer with --text (the live launcher's
        # default): --events pushes SDL_TEXTINPUT events (C lines) and
        # synthetic key events (K, always sent as K) into SDL's queue; they
        # leave as winview's C and K, the launcher records them (C lines)
        # and the viewer's own dump is the replay of the record
        if subprocess.run(['pkg-config', '--exists', 'sdl2']).returncode != 0:
            self.skipTest('pkg-config finds no sdl2: the winview leg is not run')
        viewer = os.path.join(self.tmp, 'winview')
        r = subprocess.run([os.path.join(TOOLS, 'winview', 'build.sh'), viewer],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = LiveFaults.JP
        events = os.path.join(self.tmp, 't.events')
        evs = [(i * 40, 'C', [ord(c)]) for i, c in enumerate(text)]
        n = len(evs) * 40
        evs += [(n, 'K', [1, 0x28]), (n + 40, 'K', [0, 0x28])]      # Return, as K
        L.write_events(events, evs)
        dump, rec = os.path.join(self.tmp, 'dump.pbm'), os.path.join(self.tmp, 't.rec')
        env = dict(os.environ, SDL_VIDEODRIVER='dummy', WINVIEW=viewer)
        r = subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'simpos_live.py'), 'live',
                            '--viewer-arg', '--events', '--viewer-arg', events,
                            '--viewer-arg', '--dump', '--viewer-arg', dump, '--viewer-arg', '--linger',
                            '--viewer-arg', '5000', '--record', rec],
                           env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertNotIn('refused', r.stderr)
        got = L.read_events(rec)
        self.assertEqual([a[0] for _t, typ, a in got if typ == 'C'], [ord(c) for c in text])
        self.assertEqual([a for _t, typ, a in got if typ == 'K'], [[1, 0x28], [0, 0x28]])
        peer = L.Peer()
        L.replay(got, peer)
        with open(dump, 'rb') as f:
            self.assertEqual(f.read(), peer.pbm())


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



# ---------------------------------------------------------------------------
# The owner's live-mode faults (2026-12-13, tools/simpos.sh; the brief's
# step 3), each reproduced headless with hand-like event timing through
# simpos_live's own Input -> Adapter -> Session path.
#   (a) the sweep's rubber band did not start after the first corner when
#       the mouse went from the `pmacs` item to the corner and clicked within
#       DCLICK_MS: the two left clicks were one double click (mouse#ll at
#       the item), so the corner click was swallowed.  Since 2026-12-13 a
#       double click also needs its second down within DCLICK_DOTS of the
#       first click (tools/win_kl0_host.py Adapter, OURS).
#   (b), (c), (d) old windows coming back after a `pmacs` click, an older
#       Pmacs window that would not come to the front, and Pmacs that would
#       not start: with several windows the save memory (65,536 words)
#       refused (bitmap_display save/7, winfb status 4), and the live loop
#       took the batch back and replayed the session from the boot, which
#       put the old screen back.  Since 2026-12-13 the software model's
#       bitmap memory is 1,310,720 words (window.md "Save memory size").
#   (c) also the manipulator: Option + left is the middle button, SHOW
#       raises the window under it.
#   (e) Option as Meta: Option + key is ESC + key (INFERENCE, the Emacs
#       convention; Pmacs's meta is the ESC prefix only).
#   (f) the keyboard: tools/wininput.py's tables read a key by its US
#       position (HID usage = SDL scancode), so a US Mac keyboard types what
#       is printed on its keys: every printable US character, typed, is the
#       JIS code of that character.
#   (g) (2026-12-14) every Pmacs window showed one text: pmacs.esp took
#       `main` from the system's buffer pool when it was taken, so a new
#       Pmacs typed into the old ones' buffer and an exited Pmacs's text
#       came back.  Owner decision 2026-12-14: ONE pool (IPSJ 114007 §3 /
#       Fig. 1), and each new Pmacs a fresh first buffer, `main`, then
#       `main_2`, `main_3`, ... (pmacs.esp first_buffer/1; names
#       INFERENCE; docs/simpos/subsystems/pmacs.md §4.1).  It replaced a
#       pool per Pmacs program, made earlier that day.
#   (h) (2026-12-14) "The rubber band still doesn't show up until I am
#       done dragging": the Adapter made a click only at the button's up,
#       so during a press-and-drag the coordinator had no first corner and
#       the moves drew nothing.  Since 2026-12-14 a left drag (a move more
#       than DCLICK_DOTS from the down while held) sends the down's click
#       at once and a click at the release (tools/win_kl0_host.py, OURS):
#       test_drag_sweep_band (the band on the viewer's raster before the
#       release, hand-like timing), test_adapter_drag, test_drag_manipulator
#       (RESHAPE by a drag; MOVE by a drag places at the press).
# Injections, OBSERVED 2026-12-13(tools/inject_run.py
# tools/injections/live_faults.json, the whole of psi/test_live.py run;
# each restored, cmp clean):
#   dclick_no_distance (the Adapter's DCLICK_DOTS test removed):
#     test_adapter_double_needs_one_place, test_fast_sweep_band FAIL
#   save_memory_board_sized (windev.SAVE_WORDS = 65,536):
#     test_four_windows_raise, test_manipulator_show FAIL
#   manipulator_show_does_nothing (coordinator manipulate show -> !):
#     test_manipulator_show FAIL
#   option_not_meta (no ESC before an Alt key): test_live_keys,
#     test_option_is_meta FAIL
#   quote_key_is_grave (wininput HOST: usage 0x34 -> the ` key):
#     test_us_layout FAIL
# and OBSERVED 2026-12-14 (fault (g) as the owner decided it, the same
# tool and table):
#   pmacs_main_shared (pmacs.esp first_buffer/1 visits the taken `main`
#     instead of a fresh buffer): test_pmacs_own_buffers FAIL
#   pmacs_exited_buffer_reused (fresh_main/2 visits a taken `main_<n>`,
#     so pmacs_3 shows the exited pmacs_2's `main_2`):
#     test_pmacs_own_buffers FAIL
# and OBSERVED 2026-12-14 (fault (h); the whole table re-run, 8 of 8
# caught as documented):
#   drag_click_at_up (the Adapter's self._drag call removed: the click at
#     the up again): test_adapter_drag, test_drag_manipulator,
#     test_drag_sweep_band FAIL
class LiveFaults(unittest.TestCase):

    START = 'debugger'

    @staticmethod
    def human(start='debugger'):
        """A hand-like event list: moves every 10 ms, a quiet moment every
        20 ms (the live loop's poll), clicks held 90 ms."""
        class H:
            def __init__(s):
                pre, t, _p = L.compile_script(L.STARTS[start])
                s.ev, s.t, s.x, s.y = list(pre), t + 1000, 640, 480

            def tick(s, ms):
                for _ in range(ms // 20):
                    s.t += 20
                    s.ev.append((s.t, 'Q', []))

            def glide(s, x, y, ms=300):
                n = ms // 10
                for i in range(1, n + 1):
                    s.t += 10
                    s.ev.append((s.t, 'M', [s.x + (x - s.x) * i // n, s.y + (y - s.y) * i // n]))
                    if i % 2 == 0:
                        s.ev.append((s.t, 'Q', []))
                s.x, s.y = x, y

            def click(s, b, hold=90):
                s.t += 5
                s.ev += [(s.t, 'B', [b, 1, s.x, s.y]), (s.t, 'Q', [])]
                s.t += hold
                s.ev += [(s.t, 'B', [b, 0, s.x, s.y]), (s.t, 'Q', [])]

            def drag(s, b, x, y, ms=500, step=12):
                """Press B here, move to (X, Y) a move every STEP ms over
                MS ms with a quiet moment every 20 ms (the poll), still
                held; release() lets go."""
                s.t += 5
                s.ev += [(s.t, 'B', [b, 1, s.x, s.y]), (s.t, 'Q', [])]
                n, q = ms // step, s.t
                for i in range(1, n + 1):
                    s.t += step
                    s.ev.append((s.t, 'M', [s.x + (x - s.x) * i // n, s.y + (y - s.y) * i // n]))
                    if s.t - q >= 20:
                        s.ev.append((s.t, 'Q', []))
                        q = s.t
                if s.ev[-1][1] != 'Q':
                    s.ev.append((s.t, 'Q', []))     # a poll at the last move
                s.x, s.y = x, y

            def release(s, b):
                s.t += 8
                s.ev += [(s.t, 'B', [b, 0, s.x, s.y]), (s.t, 'Q', [])]
        return H()

    def run_split(self, ev, ats):
        """Run EV through one Session; at each event index in ATS (its
        batch not yet run) a snapshot: the Peer's raster and the
        coordinator's dialogue and outline -> (session, stop, peer,
        [snapshot])."""
        peer = L.Peer()
        sess = L.Session(L.Screen(peer))
        inp = L.Input()
        cuts = [0] + list(ats) + [len(ev)]
        srcs = [L.file_source(ev[a:b], inp) for a, b in zip(cuts, cuts[1:])]
        snaps = []

        def nb():
            while True:
                b = srcs[len(snaps)]()
                if b is not None or len(snaps) == len(ats):
                    return b
                snaps.append(dict(rows=list(peer.rows), dialogue=str(self.coordinator(sess, 'dialogue')),
                                  outline=str(self.coordinator(sess, 'outline'))))
        stop = sess.run(nb)
        return sess, stop, peer, snaps

    def coordinator(self, sess, slot):
        import kl0
        return sess.m.get_slot(kl0.ClassRef('simpos##coordinator'), slot)

    def test_adapter_double_needs_one_place(self):
        # (a): two left clicks 150 ms apart are a double only at one place
        def clicks(x2, y2):
            a = L.LiveAdapter()
            a.record(4, 0, 100, 100, 1, 0)
            a.record(4, 0, 100, 100, 0, 90)
            a.record(4, 0, x2, y2, 1, 240)
            a.record(4, 0, x2, y2, 0, 330)
            a.quiet(2000)
            return [e for _t, e in a.out]
        self.assertEqual(clicks(102, 99), [['mouse', 'll', 100, 100]])
        self.assertEqual(clicks(400, 300), [['mouse', 'l', 100, 100], ['mouse', 'l', 400, 300]])

    def test_fast_sweep_band(self):
        # (a) in the session: the item, then the first corner 200 ms later
        # (the mouse glides there), then a move with no button held: the
        # band is drawn from the corner to the mouse (TM-134 §6.5 (3):
        # left click, move, left click)
        import tutorial as TU
        h = self.human()
        h.glide(*TU.SYSTEM_MENU)
        h.click(2)
        h.tick(100)
        h.click(2)
        h.tick(1500)
        h.glide(*TU.PMACS_ITEM)
        h.click(0)
        (x1, y1), _c2 = TU.SWEEP
        h.glide(x1, y1, 200)
        h.click(0)
        h.tick(100)
        h.glide(300, 300, 400)
        h.tick(1500)
        sess, stop, _inp = L.replay(h.ev)
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual(str(self.coordinator(sess, 'dialogue')), '[corner,{##,simpos,pmacs},40,60]')
        self.assertEqual(str(self.coordinator(sess, 'outline')), '[40,60,261,241]')

    def band_dots(self, a, b, x, y, w, h):
        """Of the outline [X, Y, W, H]'s top and bottom rows, the dots in
        X..X+W-1 that differ between rasters A and B (the band is drawn by
        exclusive or, so it shows as a difference)."""
        import winfb
        n = 0
        for r in (y, y + h - 1):
            d = a[r] ^ b[r]
            n += sum(1 for i in range(x, x + w) if d >> (winfb.W - 1 - i) & 1)
        return n

    def pmacs_drag(self, corner2, after=None):
        """The system menu, `pmacs`, then the sweep as a Mac drag from
        TU.SWEEP's first corner to CORNER2 (hand-like timing) -> (session,
        stop, peer, the snapshot just before the release, the one just
        before the press); AFTER(h) adds more events after it."""
        import tutorial as TU
        h = self.human()
        h.glide(*TU.SYSTEM_MENU)
        h.click(2)
        h.tick(100)
        h.click(2)
        h.tick(1500)
        h.glide(*TU.PMACS_ITEM)
        h.click(0)
        h.glide(*TU.SWEEP[0], 200)
        h.tick(100)
        press = len(h.ev)
        h.drag(0, *corner2)
        at = len(h.ev)
        h.release(0)
        h.tick(1500)
        if after:
            after(h)
        sess, stop, peer, (before, snap) = self.run_split(h.ev, [press, at])
        return sess, stop, peer, snap, before

    def test_drag_sweep_band(self):
        # (h) 2026-12-14, the owner: "The rubber band still doesn't show up
        # until I am done dragging".  A Mac drag (press at the first corner,
        # moves every 12 ms for 500 ms, held, release at the second): the
        # band must be on the viewer's raster BEFORE the release, and the
        # window ends at the release corner (TM-134 §6.5 (3): click, move,
        # click; the Adapter's drag rule, OURS)
        import tutorial as TU
        (x1, y1), (x2, y2) = TU.SWEEP
        sess, stop, _peer, snap, before = self.pmacs_drag((x2, y2))
        self.assertEqual(stop.cause, 'would suspend')
        # mid-drag: the first corner taken, the band from it to the mouse
        self.assertEqual(snap['dialogue'], '[corner,{##,simpos,pmacs},%d,%d]' % (x1, y1))
        self.assertEqual(snap['outline'], '[%d,%d,%d,%d]' % (x1, y1, x2 - x1 + 1, y2 - y1 + 1))
        # ... and on the raster sent to the viewer: its top and bottom rows
        # differ from the raster before the press along the whole width
        w, h = x2 - x1 + 1, y2 - y1 + 1
        self.assertEqual(before['outline'], '[]')
        self.assertEqual(self.band_dots(before['rows'], snap['rows'], x1, y1, w, h), 2 * w)
        # after the release: no dialogue, the Pmacs window at the swept place
        self.assertEqual(str(self.coordinator(sess, 'dialogue')), '[]')
        self.assertEqual(str(self.coordinator(sess, 'outline')), '[]')
        self.assertEqual(self.top_xy(sess), (x1, y1))

    def test_adapter_drag(self):
        # (h) the Adapter's drag rule (OURS): a left press moved more than
        # DCLICK_DOTS while held is a click at the down AT ONCE (before the
        # release), its moves streamed, and a click at the release; a press
        # that moves less is the plain click at the up; the middle (Option +
        # left) and right buttons keep the click at the up, so mouse#rr
        # and the manipulator are as before
        def run(b, dx, dy):
            a = L.LiveAdapter()
            a.record(4, b, 100, 100, 1, 0)
            seen = []
            for i in range(1, 5):
                a.record(5, 0, 100 + dx * i, 100 + dy * i, 0, 10 * i)
                a.quiet(10 * i + 5)
                seen.append([e for _t, e in a.out])
            a.record(4, b, 100 + 4 * dx, 100 + 4 * dy, 0, 60)
            a.quiet(2000)
            return seen, [e for _t, e in a.out]
        seen, out = run(0, 30, 20)
        self.assertEqual(seen[0], [['mouse', 'l', 100, 100], ['move', 130, 120]])
        self.assertEqual(out, [['mouse', 'l', 100, 100], ['move', 130, 120], ['move', 160, 140],
                               ['move', 190, 160], ['move', 220, 180], ['mouse', 'l', 220, 180]])
        # jitter within DCLICK_DOTS: one click, at the down, after the up
        seen, out = run(0, 2, 1)
        self.assertEqual(seen[-1][-1:], [['move', 108, 104]])
        self.assertEqual(out[-1], ['mouse', 'l', 100, 100])
        self.assertEqual(sum(1 for e in out if e[0] == 'mouse'), 1)
        for b, n in ((1, 'm'), (2, 'r')):
            seen, out = run(b, 30, 20)
            self.assertEqual([e for s in seen for e in s if e[0] == 'mouse'], [])
            self.assertEqual([e for e in out if e[0] == 'mouse'], [['mouse', n, 100, 100]])
        # a drag right after a click at the same place: the click stays a
        # single (no mouse#ll), then the drag's two
        a = L.LiveAdapter()
        a.record(4, 0, 100, 100, 1, 0)
        a.record(4, 0, 100, 100, 0, 90)
        a.record(4, 0, 100, 100, 1, 200)
        a.record(5, 0, 200, 200, 0, 220)
        a.record(4, 0, 300, 300, 0, 400)
        a.quiet(2000)
        self.assertEqual([e for _t, e in a.out], [['mouse', 'l', 100, 100], ['mouse', 'l', 100, 100],
                                                  ['mouse', 'l', 300, 300]])

    def test_drag_manipulator(self):
        # (h) the manipulator by drag: after the drag-swept Pmacs window,
        # the middle button (Option + left) on it, then RESHAPE (item 3)
        # and a drag from (100, 120) to (500, 400): reshaped to those
        # corners, the band on the raster mid-drag.  MOVE (item 4) by a
        # drag: the down's click places the window at the PRESS (TM-125
        # p8's MOVE is a click; the drag's release then only selects the
        # window under it): the documented cost of the OURS rule
        def manip(item_dy):
            def after(h):
                h.glide(300, 300)
                h.click(1)
                h.tick(500)
                h.glide(400, 300 + item_dy)
                h.click(0)
                h.tick(500)
                h.glide(100, 120)
                h.tick(100)
                h.drag(0, 500, 400)
                h.release(0)
                h.tick(1500)
            return after
        import kl0
        for dy, want in ((60, [100, 120, 391, 275]), (76, [100, 120, 578, 457])):
            sess, stop, _peer, _snap, _before = self.pmacs_drag((620, 520), manip(dy))
            self.assertEqual(stop.cause, 'would suspend')
            w = kl0.deref(kl0.deref(self.coordinator(sess, 'windows')).args[0])
            p = kl0.deref(sess.m.get_slot(w, 'pane'))
            self.assertEqual([kl0.deref(sess.m.get_slot(p, k)) for k in ('x', 'y', 'w', 'h')], want)
            self.assertEqual(str(self.coordinator(sess, 'dialogue')), '[]')
            self.assertEqual(str(self.coordinator(sess, 'menu_pane')), '0')

    FOUR = [((40, 60), (620, 520)), ((100, 300), (700, 800)), ((300, 100), (1000, 600)),
            ((500, 400), (1200, 900))]
    CREATE_AT = (775, 633)              # the `pmacs` pop-up's `create` (at the item)

    def four_pmacs(self, after=()):
        import tutorial as TU
        lines = list(L.STARTS[self.START])
        for i, ((x1, y1), (x2, y2)) in enumerate(self.FOUR):
            lines += ['click r %d %d' % TU.SYSTEM_MENU, 'click r %d %d' % TU.SYSTEM_MENU, 'quiet',
                      'click l %d %d' % TU.PMACS_ITEM, 'quiet']
            if i:
                lines += ['click l %d %d' % self.CREATE_AT, 'quiet']
            lines += ['click l %d %d' % (x1, y1), 'quiet',
                      'moveto %d %d' % ((x1 + x2) // 2, (y1 + y2) // 2), 'quiet',
                      'click l %d %d' % (x2, y2), 'quiet', 'type win', 'quiet']
        lines += list(after)
        evs, _t, _p = L.compile_script(lines)
        peer = L.Peer()
        sess, stop, inp = L.replay(evs, peer)
        return sess, stop, peer

    def pane_xy(self, sess, w):
        import kl0
        p = kl0.deref(sess.m.get_slot(w, 'pane'))
        return (kl0.deref(sess.m.get_slot(p, 'x')), kl0.deref(sess.m.get_slot(p, 'y')))

    def top_xy(self, sess):
        import kl0
        return self.pane_xy(sess, kl0.deref(kl0.deref(self.coordinator(sess, 'windows')).args[0]))

    def test_four_windows_raise(self):
        # (b), (c), (d): four Pmacs windows over the debugger's two, then a
        # left click on each of pmacs_1, pmacs_2, the debugger and pmacs_1
        # again raises it: no refusal (with 65,536 words the fourth click
        # was BADSAVE, winfb status 4, and the live loop took it back), the
        # save areas run past word 65,535 (the WIDE BASE), pmacs_1 is on
        # top with its text, and the viewer's frame is the device's
        import kl0
        import windev
        sess, stop, peer = self.four_pmacs(['click l 60 200', 'quiet', 'click l 120 700', 'quiet',
                                            'click l 1100 200', 'quiet', 'click l 60 200', 'quiet'])
        self.assertEqual(stop.cause, 'would suspend')
        areas = str(sess.m.get_slot(kl0.ClassRef('simpos##save_memory'), 'used'))
        self.assertEqual(areas, '[[3,0,2862],[1,7161,21956],[2,29117,12768],[4,41885,13761],[0,55646,18962]]')
        self.assertEqual(self.top_xy(sess), (40, 60))
        fr = windev.device(sess.m).frame
        self.assertEqual(peer.pbm(), fr.pbm())
        self.assertEqual(windev.read_cells(fr, 43, 80, 3, 1), ['win'])

    def test_manipulator_show(self):
        # (c): Option + left on pmacs_1's uncovered part is the middle
        # button (the WINDOW MANIPULATOR at the mouse, (60, 200)); its SHOW
        # (the first item, at (160, 228)) brings pmacs_1 to the front
        sess, stop, _peer = self.four_pmacs(['down alt', 'click l 60 200', 'up alt', 'quiet',
                                             'click l 160 228', 'quiet'])
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual(self.top_xy(sess), (40, 60))
        self.assertEqual(str(self.coordinator(sess, 'menu_pane')), '0')

    def test_option_is_meta(self):
        # (e): Option (Alt) + a key is ESC, then the key (INFERENCE, the
        # Emacs convention); Ctrl + Option + x is ESC, then C-x
        J = L.W.jis
        self.assertEqual(self.keys(['altkey x', 'altkey v', 'type v', 'down ctrl', 'altkey x', 'up ctrl']),
                         [['key', c] for c in (27, J('x'), 27, J('v'), J('v'), 27, 24)])
        # in Pmacs: Option-v after C-v pages back as ESC v does
        import tutorial as TU
        text = ['type line %d' % i for i in range(40)]
        body = []
        for ln in text:
            body += [ln, 'key enter']

        def frame(tail):
            lines = list(L.STARTS['debugger'])
            lines += ['click r %d %d' % TU.SYSTEM_MENU, 'click r %d %d' % TU.SYSTEM_MENU, 'quiet',
                      'click l %d %d' % TU.PMACS_ITEM, 'quiet', 'click l 40 60', 'quiet',
                      'moveto 600 400', 'quiet', 'click l 600 400', 'quiet'] + body + \
                ['ctrlkey v', 'quiet'] + tail + ['quiet']
            evs, _t, _p = L.compile_script(lines)
            sess, stop, _inp = L.replay(evs)
            self.assertEqual(stop.cause, 'would suspend')
            import windev
            return windev.device(sess.m).frame.pbm()
        paged = frame([])
        esc_v = frame(['key esc', 'type v'])
        self.assertNotEqual(esc_v, paged)
        self.assertEqual(frame(['altkey v']), esc_v)

    def keys(self, lines):
        evs, _t, _p = L.compile_script(lines)
        inp = L.Input()
        for e in evs:
            if e[1] != 'Q':
                inp.take(e)
        return inp.quiet(10 ** 7)

    US = "abc ABC 0123456789 !@#$%^&*()-_=+[]{}\\|;:'\",.<>/?`~"

    def test_us_layout(self):
        # (f): every printable US character typed by its US key position
        # (the HID usages wininput.expand gives a US keyboard) arrives as
        # the JIS code of that character, so a US Mac keyboard types what
        # is printed on its keys
        J = L.W.jis
        self.assertEqual(self.keys(['type ' + self.US]), [['key', J(c)] for c in self.US])

    # the host's layout (2026-12-14): winview --text's C messages, one
    # character each, by code point; a JIS keyboard's special keys, the
    # yen key, kana and kanji from an input method, Option as Meta
    JP = '@:^\u00a5_[]\\\u3042\u30a2\u6f22'
    JP_CODES = [0x2177, 0x2127, 0x2130, 0x216f, 0x2132, 0x214e, 0x214f, 0x2140,
                0x2422, 0x2522, 0x3441]

    def text_events(self, text, t=0):
        out = []
        for ch in text:
            t += 1
            out.append((t, 'C', [ord(ch)]))
        return out, t

    def test_host_text(self):
        # (h): each typed character arrives as its JIS X 0208 code: what
        # KEYS gives for the same printing ASCII character (so a US
        # keyboard types as before), the yen sign 16#216F for the JIS
        # keyboard's yen key, kana and kanji by euc_jp; Alt held is Meta
        # (ESC first), but Option-yen is the backslash (a Mac JIS
        # keyboard's); a character JIS X 0208 lacks is dropped and counted
        J = L.W.jis
        for c in self.US:
            self.assertEqual(L.text_code(c), J(c), c)
        evs, t = self.text_events(self.JP)
        evs += [(t + 1, 'K', [1, 0xe2]), (t + 2, 'C', [ord('x')]), (t + 3, 'C', [0xa5]),
                (t + 4, 'K', [0, 0xe2]), (t + 5, 'C', [0x20ac]), (t + 6, 'C', [ord('z')])]
        inp = L.Input()
        for e in evs:
            inp.take(e)
        self.assertEqual(inp.quiet(10 ** 7),
                         [['key', c] for c in self.JP_CODES + [27, J('x'), J('\\'), J('z')]])
        self.assertEqual(inp.dropped, 1)
        # half-width katakana as full-width, a voiced mark joined
        self.assertEqual(L.text_chars('\uff76\uff9e\uff77a'), '\u30ac\u30ada')
        # the event file keeps them (replay, --record)
        path = os.path.join(tempfile.mkdtemp(prefix='test_live'), 't.events')
        try:
            L.write_events(path, evs)
            self.assertEqual(L.read_events(path), evs)
        finally:
            shutil.rmtree(os.path.dirname(path), ignore_errors=True)
        # in the debugger: `@:^_` typed as text is the frame typed by keys
        # (the US positions), and the JIS line reaches the listener
        pre, t, _p = L.compile_script(L.STARTS['debugger'])
        by_keys, _t, _p = L.compile_script(['type @:^_', 'quiet'], t)
        typed, t2 = self.text_events('@:^_', t)
        peer_k, peer_c = L.Peer(), L.Peer()
        L.replay(pre + by_keys, peer_k)
        _s, stop, _i = L.replay(pre + typed + [(t2 + 1000, 'Q', [])], peer_c)
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual(peer_c.pbm(), peer_k.pbm())
        jp, t3 = self.text_events(self.JP, t)
        peer_j = L.Peer()
        _s, stop, inp = L.replay(pre + jp + [(t3 + 1000, 'Q', [])], peer_j)
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual((inp.errors, inp.dropped), (0, 0))
        self.assertNotEqual(peer_j.pbm(), peer_c.pbm())

    def start_pmacs(self, i, c1, c2):
        import tutorial as TU
        ls = ['click r %d %d' % TU.SYSTEM_MENU, 'click r %d %d' % TU.SYSTEM_MENU, 'quiet',
              'click l %d %d' % TU.PMACS_ITEM, 'quiet']
        if i:
            ls += ['click l %d %d' % self.CREATE_AT, 'quiet']
        return ls + ['click l %d %d' % c1, 'quiet', 'moveto %d %d' % c2, 'quiet',
                     'click l %d %d' % c2, 'quiet']

    @staticmethod
    def ascii(codes):
        back = {L.W.jis(chr(c)): chr(c) for c in range(32, 127)}
        return ''.join(back.get(c, '?') for c in codes)

    @staticmethod
    def buffer_text(m, b):
        import kl0 as K
        buf = K.deref(m.get_slot(b, 'buf'))
        if isinstance(buf, K.Str):
            cs = buf.code_list()
            g, e = K.deref(m.get_slot(b, 'gap')), K.deref(m.get_slot(b, 'gap_end'))
            cs = cs[:g] + cs[e:]
        else:
            cs, t = [], K.deref(m.get_slot(b, 'text'))
            while isinstance(t, K.Cons):
                cs.append(K.deref(t.args[0]))
                t = K.deref(t.args[1])
        return cs

    def test_pmacs_own_buffers(self):
        # (g): pmacs_1 typed `aaa`, pmacs_2 `bbb` then C-x C-z, pmacs_3
        # (`pmacs_2`'s place) `ccc`.  Owner decision 2026-12-14: one pool
        # (IPSJ 114007 §3 / Fig. 1), each new Pmacs a fresh first buffer:
        # pmacs_1 visits `main` (*-1*), pmacs_3 `main_3` (*-3*; pmacs_2's
        # `main_2` stays in the pool with `bbb`, not shown), each holding
        # only what was typed in it (before: one `main`, pmacs_3 showing
        # `aaabbbccc`)
        import kl0 as K
        import windev
        A, B = ((40, 60), (600, 400)), ((650, 450), (1200, 900))
        lines = list(L.STARTS[self.START])
        lines += self.start_pmacs(0, *A) + ['type aaa', 'quiet']
        lines += self.start_pmacs(1, *B) + ['type bbb', 'quiet', 'ctrlkey x', 'ctrlkey z', 'quiet']
        lines += self.start_pmacs(2, *B) + ['type ccc', 'quiet']
        evs, _t, _p = L.compile_script(lines)
        sess, stop, _inp = L.replay(evs)
        self.assertEqual(stop.cause, 'would suspend')
        m = sess.m
        got = {}
        ws = K.deref(self.coordinator(sess, 'windows'))
        while isinstance(ws, K.Cons):
            w = K.deref(ws.args[0])
            ws = K.deref(ws.args[1])
            if not str(w).startswith('<simpos##pmacs_window'):
                continue
            b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'buffer'))
            got[self.ascii(K.deref(m.get_slot(w, 'title')).code_list())] = (
                self.ascii(K.deref(m.get_slot(b, 'name')).code_list()), K.deref(m.get_slot(b, 'number')),
                self.ascii(self.buffer_text(m, b)))
        self.assertEqual(got, {'pmacs_1': ('main', 1, 'aaa'), 'pmacs_3': ('main_3', 3, 'ccc')})
        pool, p = [], K.deref(m.get_slot(K.ClassRef('simpos##editor_text_buffer'), 'pool'))
        while isinstance(p, K.Cons):
            b = K.deref(p.args[0])
            pool.append((self.ascii(K.deref(m.get_slot(b, 'name')).code_list()),
                         self.ascii(self.buffer_text(m, b))))
            p = K.deref(p.args[1])
        self.assertEqual(pool, [('main_3', 'ccc'), ('main_2', 'bbb'), ('main', 'aaa')])
        fr = windev.device(m).frame
        self.assertEqual(windev.read_cells(fr, 653, 470, 4, 1), ['ccc#'])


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
        waiting_queue append/3 (1,023), post_queue reverse/3 (1,018;
        kept/2 since F6-22's chain of cells);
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
    # batch's frame alike, so only the mark cells moved.  Re-pinned
    # 2026-12-26 for C-x b asking a buffer's name (owner decision): the
    # first 1,011 batches' frames alike, the last 21 the script's `C-x b main
    # RETURN` and what follows, typed into the text before; the old pin was
    # (1032, 'f1063ac4c8cdc517', 'c4ef26161b08922b')
    LONG_EDIT = (1032, 'ec4d17ba3318e1f0', 'c9c6ede466b985c4')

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
            ('simpos##post_queue', 'kept', [K.NIL, K.Var(), K.Var()]),
            ('simpos##post_queue', 'given', [K.Atom('ours'), K.NIL, K.Var()]),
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
        # the most it rises over any earlier value: it may fall, when a
        # garbage collection squeezes it (psi/psigc.py, 2026-12-27)
        rise = max(t - min(trails[:i + 1]) for i, t in enumerate(trails))
        self.assertLess(rise, 50, trails)

    def test_long_edit(self):
        import kl0 as K
        import windev
        evs = one_key_a_batch(long_edit())
        sess = L.Session(L.Screen(None))
        m = sess.m
        src = L.file_source(evs, L.Input())
        shas, bad, first, seen = [], [], [], []
        pool = K.ClassRef('simpos##editor_text_buffer')

        def nb():
            # the frame after each batch (not before the first)
            if first:
                shas.append(windev.pbm_sha256(sess.dev.frame)[:16])
            first.append(1)
            # the system's one pool (owner decision 2026-12-14); the batches
            # that found buffers in it are counted, so the check below is
            # known to have run over the tutorial's text
            p = K.deref(m.get_slot(pool, 'pool'))
            if isinstance(p, K.Cons):
                seen.append(1)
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
        self.assertGreater(len(seen), 1000)


if __name__ == '__main__':
    unittest.main()
