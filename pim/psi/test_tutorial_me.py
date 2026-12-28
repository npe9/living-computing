#!/usr/bin/env python3
"""Tests of the TM-134 tutorial's ends (recreation plan §1.2 T1 and T6,
§3 S12, S24, §6 C1, C7, C8; 2026-12-10).  OURS.

    python3 -I psi/test_tutorial_me.py        (about 20 s)

1. TestMeSession: the whole tutorial from SIMPOS's login to its shut
   down, once (psi/tutorial.py --me): the login prompt (`user     > `,
   `password > `, the password not echoed), `me`/`me` typed, the screen
   blank and the footer `USER : me` (TM-134 folio 62, PRINTED; PDF p68
   SCREENSHOT); then the P1/L1-L3/T5 stages as test_tutorial.py drives
   them (the files saved in >sys>user>pmpsi: login.com's define makes me:
   that, HELD); then TM-134 folio 63 §6.5 (6) (PRINTED): the system menu's
   debugger and `kill` (the debugger's and its objects' windows vanish:
   the screen is again the one before the debugger started), then `shut
   down` (every window vanishes: the screen is again the one right after
   login).  Each stage's frame pinned.
2. TestLoginDialogue: short sessions on the typed login: a wrong password
   answers `Login incorrect.` and asks again; the registered pmpsi logs in
   typed too (`USER : pmpsi`); the system menu's `garbage collection`
   (C7) collects (S13, psi/psigc.py) and shows the figures until a click;
   after shut down the coordinator takes no event (the menu does not open).
3. TestStopWatch, TestCallCounter: S24 / C1, the ESP manual's
   "Evaluation method" (program-e.tex:9993-10290): Example 1's sequence
   on stop_watch with the time stand-in's clock set; call_counter's
   PRINTED defaults, its settings read back, count_stop failing when not
   started (the held caller purs.esp:375), the counting refusing loudly.

The default boot (fep_bridge.BOOT, pmpsi logged in by the boot program)
is untouched: test_tutorial.py's frames and every other pin stay.

Discriminating (2026-12-10, the pim-inject-run skill; OBSERVED): see
tools/injections/tutorial_me.json and psi/readme/pmacs_program.md "T1
and T6".
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

import kl0 as K  # noqa: E402
import tutorial as T  # noqa: E402

C = K.ClassRef('simpos##coordinator')

# each T1/T6 stage's frame (sha256 of the 1280x1024 rows, first 16 hex
# digits), MEASURED 2026-12-10; docs/simpos/screens/tutorial_me_*.png are
# these frames
FRAMES_ME = {
    'login_prompt': 'f86e4eecff714ec5',
    'login_typed': '2f5272d94deb13bd',
    'login': 'a868565022e78a17',
    # re-measured 2026-12-14: the menu opens over Fig. 6-3's moved window
    'kill_menu': 'cec8d362155d603d',
    'kill': 'da01a60e8c22981d',
    # re-measured 2026-12-27: the process tools' and the whiteboard's items
    'shut_down_menu': 'e2679c3f5b44a83e',
    'shut_down': 'a868565022e78a17',
}
BAND_Y = 944               # the status band's first row (status_band.esp)
LOGIN_AT = (523, 490)       # the login window's first text cell (OURS place)


def band(rows):
    """The status band's first row, read back (white on black)."""
    import windev
    import winfb
    g = winfb.Frame()
    g.rows = [r ^ ((1 << 1280) - 1) for r in rows]
    return windev.read_cells(g, 8, 952, 30, 1)[0]


def cells(rows, x, y, cols, nrows):
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(rows)
    return windev.read_cells(fr, x, y, cols, nrows)


def walk(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def text(s):
    import simpos_fs as FS
    s = K.resolve(s)
    return FS.text_of(s.codes()) if isinstance(s, K.Str) else repr(s)


def session(stages):
    """A typed-login session driven by STAGES [(name, [script lines])].
    -> (session, stop, {name: frame rows})."""
    import simpos_live as SL
    events, t, pos, marks = [], 0, None, []
    for name, lines in stages:
        ev, t, pos = T.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None), typed_login=True)
    frames, pending, state = {}, list(marks), {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    return sess, stop, frames


def typed_login(name, password):
    return [('text', name), 'key enter', 'quiet', ('text', password), 'key enter', 'quiet']


MENU = ['click r %d %d' % T.SYSTEM_MENU, 'click r %d %d' % T.SYSTEM_MENU, 'quiet']
GC_ITEM = (T.SHUT_DOWN_ITEM[0], T.SHUT_DOWN_ITEM[1] - 16)   # the row above


class TestMeSession(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sess, cls.stop, cls.frames = T.run(me=True)
        cls.m = cls.sess.m

    def test_stop(self):
        self.assertEqual(self.stop.cause, 'would suspend')

    def test_frames(self):
        got = {k: T.frame_sha(v)[:16] for k, v in self.frames.items() if k in FRAMES_ME}
        self.assertEqual(got, FRAMES_ME)

    def test_login_prompt(self):
        # T1: the prompts (gog-esp INSTALL.e's, PRINTED for 7.x), the name
        # echoed, the password not
        x, y = LOGIN_AT
        self.assertEqual(cells(self.frames['login_prompt'], x, y, 20, 2), ['user     > #', ''])
        self.assertEqual(cells(self.frames['login_typed'], x, y, 20, 2), ['user     > me', 'password > #'])

    def test_footer(self):
        # T1: before login the band names no user; after, `USER : me`
        # (TM-134 PDF p68, SCREENSHOT)
        self.assertEqual(band(self.frames['login_prompt']), 'USER :')
        for stage in ('login', 'pmacs_saved_hypocycloid_drawer', 't5_ratio2', 'shut_down'):
            self.assertEqual(band(self.frames[stage]), 'USER : me', stage)

    def test_user(self):
        # the coordinator's process carries the user `me`, rank general
        U = K.deref(self.m.get_slot(K.deref(self.m.get_slot(C, 'process')), 'user'))
        self.assertEqual(text(self.m.get_slot(U, 'name')), 'me')
        self.assertEqual(K.deref(self.m.get_slot(U, 'initial_mode')), K.Atom('general'))

    def test_files_saved_in_pmpsi(self):
        # login.com's define (HELD) makes me: >sys>user>pmpsi again
        for c in T.CLASSES:
            self.assertEqual(T.saved_files(self.m, c + '.esp'),
                             [(1, T.file_codes(T.file_text(c)))], c)

    def test_kill_restores(self):
        # T6 kill (folio 63): the debugger's window and its objects'
        # vanish; what is left is the screen before the debugger started,
        # above the status band (whose box named the selected window then;
        # none is selected after the kill)
        self.assertEqual(self.frames['kill'][:BAND_Y], self.frames['compile_hypocycloid_drawer'][:BAND_Y])
        self.assertNotEqual(self.frames['t5_ratio2'][:BAND_Y], self.frames['kill'][:BAND_Y])

    def test_shut_down(self):
        # T6 shut down (folio 63): every window vanishes; the screen is the
        # one right after login, and the coordinator holds no window
        self.assertEqual(self.frames['shut_down'], self.frames['login'])
        self.assertEqual(walk(self.m.get_slot(C, 'windows')), [])
        self.assertEqual(K.deref(self.m.get_slot(C, 'shut')), K.Atom('yes'))
        # every program started from the menu (pmacs, librarian, the
        # debugger killed before) is exterminated: status nil (process.esp)
        progs = walk(self.m.get_slot(C, 'programs'))
        self.assertEqual(len(progs), 3)
        for pair in progs:
            p = K.deref(walk(pair)[1])
            self.assertEqual(K.deref(self.m.get_slot(p, 'status')), K.Atom('nil'), text(walk(pair)[0]))


class TestLoginDialogue(unittest.TestCase):

    def test_wrong_password_asks_again(self):
        sess, stop, frames = session([('wrong', typed_login('me', 'xx')),
                                      ('right', typed_login('me', 'me'))])
        # the window's three rows, scrolled up by one: the name's line is
        # gone, the cursor ('#') after the new prompt
        self.assertEqual(cells(frames['wrong'], *LOGIN_AT, 20, 3),
                         ['password >', 'Login incorrect.', 'user     > #'])
        self.assertEqual(band(frames['right']), 'USER : me')

    def test_registered_user_typed(self):
        sess, stop, frames = session([('login', typed_login('pmpsi', 'pmpsi'))])
        self.assertEqual(band(frames['login']), 'USER : pmpsi')

    def test_garbage_collection_and_after_shut_down(self):
        import psigc
        n = len(psigc.HEAP[0].stats) if psigc.HEAP[0] else 0
        sess, stop, frames = session([
            ('login', typed_login('me', 'me')),
            ('gc', MENU + ['click l %d %d' % GC_ITEM, 'quiet']),
            ('gc_closed', ['click l 300 700', 'quiet']),
            ('shut', MENU + ['click l %d %d' % T.SHUT_DOWN_ITEM, 'quiet']),
            ('after', MENU)])
        m = sess.m
        # C7: one request counted; since S13 (2026-12-27) it collects the
        # whole heap (TM-1021 mode 1) and shows the figures until a click
        self.assertEqual(K.deref(m.get_slot(C, 'collections')), 1)
        if psigc.HEAP[0] is None:           # PSI_GC=off, or ref/psinative: nothing is collected or shown
            return self.assertEqual(frames['gc'], frames['login'])
        # (with collections forced, PSI_GC_EVERY, others stand round it)
        asked = [s for s in psigc.HEAP[0].stats[n:] if s['mode'] == 1]
        self.assertTrue(asked)
        self.assertGreater(asked[0]['freed'], 0)
        self.assertNotEqual(frames['gc'], frames['login'])
        self.assertEqual(frames['gc_closed'], frames['login'])
        # T6: after shut down the system menu no longer opens
        self.assertEqual(frames['shut'], frames['login'])
        self.assertEqual(frames['after'], frames['login'])


class Machine:
    m = None

    @classmethod
    def get(cls):
        if cls.m is None:
            import espc
            lib = K.load_six()
            for t in espc.standins():
                lib.add(t)
            cls.m = K.Machine(lib)
        return cls.m


def ccall(m, cls, name, *args):
    """The class method's first solution's arguments, or None (failed)."""
    m.reset()
    r = K.call_class_method(m, 'simpos##' + cls, name, list(args))
    return r[0] if r else None


def isend(m, recv, name, *args):
    """The instance method's first solution's arguments (the receiver
    not among them), or None (failed)."""
    m.reset()
    for _ in m.solve_send(recv, name, list(args) + [recv]):
        return [K.resolve(a) for a in args]
    return None


class TestStopWatch(unittest.TestCase):

    def test_example_1(self):
        # program-e.tex:10050-10068 Example 1: create, reset, start, ...,
        # stop, show, get_value; the time stand-in's clock set by hand
        # (no clock: standin/time.esp)
        m = Machine.get()
        TM = K.ClassRef('simpos##time')
        m.set_slot(TM, 'clock', 1000)
        (w,) = ccall(m, 'stop_watch', 'create', K.Var())
        self.assertIsNotNone(isend(m, w, 'reset'))
        self.assertIsNotNone(isend(m, w, 'start'))
        m.set_slot(TM, 'clock', 4723)
        self.assertIsNotNone(isend(m, w, 'stop'))
        # stop when not running fails (INFERENCE, shell.md §2.8)
        self.assertIsNone(isend(m, w, 'stop'))
        (t,) = isend(m, w, 'show', K.Var())
        self.assertEqual(isend(m, t, 'get_value', *[K.Var() for _ in range(4)]), [0, 0, 3, 723])
        # reset clears the result
        isend(m, w, 'reset')
        (t,) = isend(m, w, 'show', K.Var())
        self.assertEqual(isend(m, t, 'get_count', K.Var())[0], 0)


class TestCallCounter(unittest.TestCase):

    def test_defaults_printed(self):
        m = Machine.get()
        ccall(m, 'call_counter', 'initial')
        self.assertEqual(text(ccall(m, 'call_counter', 'get_package', K.Var())[0]), '*')
        self.assertEqual(ccall(m, 'call_counter', 'get_threshold', K.Var()), [1000])
        self.assertEqual(ccall(m, 'call_counter', 'get_best', K.Var()), [1000])
        names, states = ccall(m, 'call_counter', 'show_classes', K.Var(), K.Var())
        self.assertEqual(([text(n) for n in walk(names)], walk(states)), (['*'], [1]))

    def test_settings_read_back(self):
        m = Machine.get()
        ccall(m, 'call_counter', 'initial')
        ccall(m, 'call_counter', 'set_package', K.Str('user'))
        ccall(m, 'call_counter', 'set_threshold', 1)
        ccall(m, 'call_counter', 'set_best', 100)
        ccall(m, 'call_counter', 'set_filename', K.Str('call_counter.txt'))
        ccall(m, 'call_counter', 'set_class', K.Str('quicksort'))
        ccall(m, 'call_counter', 'set_process_number', 10, K.Cons(K.Atom('builtin'), K.NIL))
        self.assertEqual(text(ccall(m, 'call_counter', 'get_package', K.Var())[0]), 'user')
        self.assertEqual(ccall(m, 'call_counter', 'get_threshold', K.Var()), [1])
        self.assertEqual(ccall(m, 'call_counter', 'get_best', K.Var()), [100])
        self.assertEqual(text(ccall(m, 'call_counter', 'get_filename', K.Var())[0]), 'call_counter.txt')
        names, states = ccall(m, 'call_counter', 'show_classes', K.Var(), K.Var())
        self.assertEqual(([text(n) for n in walk(names)], walk(states)), (['quicksort'], [1]))
        (n, types) = ccall(m, 'call_counter', 'get_process_number_state', 10, K.Var())
        self.assertEqual(walk(types), [K.Atom('builtin')])
        ccall(m, 'call_counter', 'reset_class')
        names, _ = ccall(m, 'call_counter', 'show_classes', K.Var(), K.Var())
        self.assertEqual([text(n) for n in walk(names)], ['*'])

    def test_start_stop(self):
        m = Machine.get()
        ccall(m, 'call_counter', 'initial')
        # purs.esp:375: count_stop fails when the counter was not started
        self.assertIsNone(ccall(m, 'call_counter', 'count_stop'))
        self.assertIsNotNone(ccall(m, 'call_counter', 'count_start'))
        self.assertIsNotNone(ccall(m, 'call_counter', 'count_stop'))
        self.assertIsNone(ccall(m, 'call_counter', 'count_stop'))

    def test_counting_refuses(self):
        m = Machine.get()
        with self.assertRaises(K.Refusal) as e:
            ccall(m, 'call_counter', 'get_predicate_list', K.Var(), K.Var())
        self.assertIn('not_stood_in', str(e.exception))


if __name__ == '__main__':
    unittest.main(verbosity=1)
