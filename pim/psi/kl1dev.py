#!/usr/bin/env python3
r"""KL1 development inside SIMPOS, the Pseudo PIM/m way (2026-12-14).  OURS.

The PIMOS 2.5 primer's session (docs/nonlocal/ifs/manuals/pimos/
primer25.tex.Z) done on the PSI's screen, as a user of a Pseudo Multi-PSI
did it: PIMOS logged in from SIMPOS's system menu, the program typed in
Pmacs and saved in the home directory, compiled from PIMOS's shell, run
in PIMOS's Listener.

    python3 -I psi/kl1dev.py drive LINK.pkl [--png DIR] [--record TAPE]
        the primer's session headless (DRIVE below), PIMOS from the IPL's
        link checkpoint (~/pim-checkpoints/LINK.pkl, ~1.1 GB; about 70 s,
        16 GB resident); DIR/kl1dev_<n>_<stage>.png at each stage;
        TAPE: the user's events and every exchange (psi/kl1dev_tapes/)
    python3 -I psi/kl1dev.py replay TAPE [--png DIR]
        the PSI side alone, fed PIMOS's packets from TAPE, each exchange
        checked against what the live run's PSI side sent (no checkpoint)
    tools/simpos.sh --pimos LINK.pkl
        the same by hand, live (tools/simpos_live.py, Kl1DevSession)

THE ROUTE (HELD where it can be).
  0. The boot (STOOD IN).  The primer boots PIMOS first: the system menu's
     "Pseudo Multi-PSI" starts the Multi-PSI CSP (Monitor Panel, CSP
     Command Window, primer25.tex:250-290), and `boot` typed there boots
     PIMOS (:412-418), whose console then shows "DC> TCPIP LOGIN STARTED"
     (:423-427).  Here PIMOS's boot is run from the IPL's link checkpoint
     when the session starts (OURS stand-in for those two steps: the held
     pimmcsp route is the CSP-boot milestone's, not this file's), so the
     user's first step is the primer's "Logging In" (:420).  LINK.pkl is
     the state just before that step; PROMPT.pkl (MENDELS's) is after a
     login fep.py made, and is refused.
  1. The system menu's `Login PIMOS` (HELD: psdpim INSTALL.DIR/login.com,
     `{"Login PIMOS", pimfep##pimos_login_requester}`; the primer's
     "PIMOS LOGIN", primer25.tex:420-450), the requester's three answers
     `local` (the primer: "local(pseudo Multi-PSI)"), `pimos` (the held
     pimos.logins' one user) and an empty password.  PIMOS's login.kl1
     answers, and the initial program, PIMOS's shell, opens the window
     PIMOS CONSOLE on the PSI (fep_bridge's window M4, 104 bridged):
     psi/fep_bridge.py's route, run from the link checkpoint (PIMOS boots
     from it, about 45 s, before the menu is used).
  2. Pmacs (the system menu's `pmacs`, standin/pmacs.esp): sample1.kl1
     (primer25.tex:592-605) typed, C-x C-w `sample1.kl1`: saved in the
     SIMPOS home directory >sys>user>pmpsi (`me:`).
  3. In PIMOS CONSOLE: `compile` (the primer's :1234-1247, `** KL1
     Compiler **`, `COMPILE>`), `!package work`, `sample1`, `!exit`.
     `!package work` is NOT the primer's: the login user `pimos` has no
     package of its own, and the held compiler answers `module
     registration error` for the package `pimos` (docs/pimos_roadmap.md
     R7); the primer's own run printed `"nak::sample1" Loaded`, its
     writer's package.  So `"work:: sample1" Loaded` (OURS input, as R7's
     APPS compile_work).
  4. `listener &` (:1327-1330, and :1852-1853 "a Listener in the
     background": in the foreground the shell waits for it and reads no
     more lines, OBSERVED): PIMOS's 126, reshape_by_mouse, and the
     window is swept with the mouse (two corners, the primer's "set the
     position and size of the window ... after clicking the mouse
     button"; standin/pmacs_window.esp reshape/5 `manipulator`,
     coordinator sweep_window/2: RECONSTRUCTED-FROM-MANUAL, the mechanism
     OURS).  In the window ` KL1 Listener`: `default_package(work).` (not
     the primer's, for the reason in 3), then the primer's goal
     `sample1:sieve([1,2,3],E,O).` (:1340-1345): ` E =[2]`, ` O =[1,3]`
     (the held unparser's spacing; the primer typesets `E = [2]`).
  5. The development loop (OURS input): in Pmacs, sample1's two guards
     edited (`N mod 2 =:= 0` -> `=:= 1`, `=\= 0` -> `=\= 1`: even and odd
     swapped), C-x C-s (`sample1.kl1.2`); in PIMOS CONSOLE `setenv
     task:package = work .` and the primer's batch form `compile(["sample1"])`
     (:1314-1316): `Compile File : ...>sample1.kl1.2`, `"work:: sample1"
     Updated`; the Listener still open answers the same goal from the new
     code: ` E =[1,3]`, ` O =[2]`.  OBSERVED in a probe run (2026-12-14,
     not in the drive): `compile sample1` typed at `Shell>>` is `*** Syntax
     Error ***` (the shell's commands are KL1 terms); `compile(["sample1"])`
     with task:package `pimos` compiles and then answers `module
     registration error : pimos:: sample1`.

THE FILES (new here: PIMOS's files are SIMPOS's).  PIMOS's file and
directory devices (201-205) are the PSI's: the held pimfep##pimos_file and
pimos_directory answer them from the PSI's tree (psi/simpos_fs.py,
psi/simpos_files.py), so the compiler reads the file Pmacs saved.
psi/mendels.py bridges 201-205 by command code alone, from a checkpoint
taken at the shell's prompt, where PIMOS's own files were already open on
fep.py.  From the link checkpoint PIMOS opens those during its boot, and
the PSI's tree does not hold PIMOS's object files (simpos_fs.py: >sys>
csp>PIMOS.DIR is made empty).  THE PATH RULE (OURS): a 201 or 203 whose
path names the logical directory `pimos:` stays fep.py's (longrun_ipl.
kernel_file serves it); every other 201-205 device is the PSI's.  OBSERVED
on the drive: pimos:pimos.syslog (203), pimos:autoload.tbl, pimos.conf,
pimos.logins, pimos.groups stay fep.py's; me:pimos.init, the home's
shell.com, pimos.com, compile.param, listener.com and sample1's six
suffixes (sample1, .aya, .mac, .kl1, .pkl1, .sav) go to the PSI, which
answers 5 for all but sample1.kl1.

THE ORDER (OURS, as fep_bridge's): the PSI runs until every process waits;
its packets go to PIMOS, which runs until it has nothing to run; PIMOS's
packets go to the PSI.  When neither has anything for the other, the
user's next batch of events is given (the coordinator's event stream, as
tools/simpos_live.py Session gives it).
"""
import json
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402

fepm = FB.fepm
T0 = time.time()
FILE_CODES = (201, 202, 203, 204, 205)
RESHAPE_BY_MOUSE = 126
PIMOS_PREFIX = 'pimos:'
TAPES = os.path.join(HERE, 'kl1dev_tapes')
PRIMER_TAPE = os.path.join(TAPES, 'primer.json')
LINK_PKL = os.path.expanduser('~/pim-checkpoints/LINK.pkl')


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


def path_text(raw):
    import longrun_ipl as L
    if not isinstance(raw, bytes) or len(raw) % 2:
        return None
    return L.text_of(struct.unpack('>%dH' % (len(raw) // 2), raw))


# -- the PIM/m side -------------------------------------------------------------

class Kl1DevFep(FB.BridgeFep):
    """BridgeFep with PIMOS's files the PSI's, but pimos: (THE PATH RULE)."""

    BRIDGED = (fepm.CREATE_STRING_IO, fepm.CREATE_WINDOW) + FILE_CODES

    def to_the_psi(self, dev, msg):
        if dev in self.bridged:
            return True
        if msg[0] not in self.BRIDGED or self.known(dev):
            return False
        if msg[0] in FILE_CODES:
            p = path_text(msg[4]) if len(msg) == 5 else None
            self.paths.append((msg[0], p))
            if p is not None and p.startswith(PIMOS_PREFIX):
                return False
        return True

    def packet(self, data):
        # BridgeFep.packet, the routing by to_the_psi
        if len(data) < 8:
            raise fepm.FepError('a packet of %d bytes' % len(data))
        dev, flag = struct.unpack('>ii', data[:8])
        self.partial.setdefault(dev, []).append(data[8:])
        if flag == 1:
            return
        if flag != 0:
            raise fepm.FepError('packet flag %d' % flag)
        body = b''.join(self.partial.pop(dev))
        msg = fepm.unpack_message(body)
        self.messages.append(('>', dev, msg))
        if self.to_the_psi(dev, msg):
            self.bridged.add(dev)
            self.to_psi.append(struct.pack('>ii', dev, 0) + body)
            return
        reply = self.request(dev, msg)
        if reply is not None:
            self.answer(dev, reply)


class PimSide(FB.PimSide):
    """PIMOS from the link checkpoint PKL (fep_bridge.PimSide's start:
    top:go_pimos1 and the IPL's make_boot_info), its device a Kl1DevFep.
    A checkpoint saved at the shell's prompt (longrun_ipl --save-prompt,
    PROMPT.pkl) is refused: its login and console are fep.py's"""

    def __init__(self, pkl):
        import pickle
        import pimm
        import longrun_ipl as longrun
        self.pimm, self.longrun = pimm, longrun
        with open(pkl, 'rb') as f:
            m, loaded, info = pickle.load(f)
        if isinstance(info, dict) and 'prompt' in info:
            raise SystemExit('kl1dev: %s was saved at the shell\'s prompt (PROMPT.pkl); '
                             'give the link checkpoint, LINK.pkl' % pkl)
        say('loaded %s' % pkl)
        m.ahead = True
        boot_info = m.new_var()
        m.argv[1], m.argv[2] = pimm.marked(loaded), pimm.marked(boot_info)
        m.record(pimm.READY, pimm.predicate(m.im, 'top', 'go_pimos1/2'), m.argv[1:3])
        m.spawn(pimm.predicate(m.im, 'ipl', 'make_boot_info/1'), [boot_info])
        m.tr = longrun.GoTrace()
        self.dev = m.fep = Kl1DevFep(longrun.kernel_file, getb_unit=2, lines=(),
                                     list_dir=longrun.home_listing)
        self.dev.paths = []
        self.m = m


def pim_side(pkl):
    return PimSide(pkl)


# -- the session -------------------------------------------------------------

def gc_quiet():
    """tools/simpos_live.py's (gc.freeze at a quiet moment: a full
    collection over PIMOS's machine would stop every key)"""
    import simpos_live as SL
    SL.gc_quiet()


class Kl1DevSession:
    """The stand-in SIMPOS with its front end (fep_bridge.PsiSide, BOOT),
    its screen teed to SCREEN, and PIMOS behind it: PIMOS itself (PIMOS, a
    link checkpoint) or the packets of a TAPE (strict: each exchange's
    PSI packets must be the tape's; LENIENT: past the tape PIMOS sends
    nothing).  NEXT() gives the user's batches at quiet moments
    (tools/simpos_live.py Session's protocol: [json event] or None)."""

    def __init__(self, screen, pimos=None, tape=None, lenient=False):
        import windev
        # the step budget of a live session (simpos_live.MAX_STEPS), not
        # fep_bridge's 20,000,000: a long hand session edits a lot
        self.psi = psi = FB.PsiSide(max_steps=10 ** 12)
        psi.user, psi.shell = [], []
        self.m = psi.m
        self.screen = screen
        self.dev = windev.device(self.m)
        self.dev.tees.append(screen.tee)
        screen.frame.fonts = self.dev.frame.fonts
        self.batches = []
        self.lat = []               # [(keys in the batch, seconds to the next quiet moment)]
        self.t_given = None
        self.exchanges = []         # [{from_psi, to_psi}] hex, as the tapes
        self.pim = None
        self.left = None
        self.lenient = lenient
        self.diverged = None
        self.ready = None           # the exchange at which PIMOS first idled
        self.title = 'SIMPOS (kl0 stand-ins) with PIMOS'
        if pimos:
            say('loading PIMOS from %s' % pimos)
            self.pim = pim_side(pimos)
        elif tape is not None:
            self.left = list(tape)

    def pim_exchange(self, out):
        if self.pim is not None:
            for raw in out:
                self.pim.dev.from_psi(raw)
            got = self.pim.run()
        elif self.left:
            e = self.left[0]
            if [r.hex() for r in out] != e['from_psi']:
                if not self.lenient:
                    raise AssertionError('exchange %d: the PSI sent %r, the live run %r'
                                         % (len(self.exchanges) + 1, [FB.show(r) for r in out],
                                            [FB.show(bytes.fromhex(r)) for r in e['from_psi']]))
                self.diverged = len(self.exchanges)
                self.left = []
                got = []
            else:
                self.left.pop(0)
                got = [bytes.fromhex(r) for r in e['to_psi']]
        else:
            if out and not self.lenient:
                raise AssertionError('exchange %d: the PSI sent %r past the tape'
                                     % (len(self.exchanges) + 1, [FB.show(r) for r in out]))
            got = []
        self.exchanges.append(dict(from_psi=[r.hex() for r in out], to_psi=[r.hex() for r in got]))
        return got

    def run(self, next_batch):
        psi = self.psi

        def exchange(out):
            got = self.pim_exchange(out)
            for raw in got:
                if FB.show(raw)[2] == RESHAPE_BY_MOUSE:
                    # the cue (OURS): the next two left clicks are the
                    # window's corners (coordinator sweep_window/2)
                    self.title = ('PIMOS asks for a window: sweep it, a left click at one '
                                  'corner, then at the other')
                    self.screen.set_title(self.title)
            if got:
                return got
            if self.ready is None:
                self.ready = len(self.exchanges)
                if self.pim is not None:
                    say('PIMOS is up (%d instructions): the system menu, Login PIMOS'
                        % self.pim.m.tr.instructions)
                    self.title = ('PIMOS is up: the system menu (right button twice), '
                                  'Login PIMOS; local, pimos, RETURN')
                    self.screen.set_title(self.title)
            self.screen.flush()
            gc_quiet()
            if self.t_given is not None:
                self.lat.append((sum(1 for e in self.batches[-1] if e[0] == 'key'),
                                 time.time() - self.t_given))
                self.t_given = None
            while not psi.shell:
                b = next_batch()
                if b is None:
                    return []
                if isinstance(b, tuple):
                    raise SystemExit('kl1dev: no program starts in a PIMOS session (%r)' % (b,))
                if not b:
                    continue
                self.batches.append(b)
                psi.shell, psi.getl = [FB.event(e) for e in b], True
                self.t_given = time.time()
            return []
        stop = psi.run(exchange)
        self.screen.flush()
        return stop


# -- the drive -----------------------------------------------------------------

# the screen places (OURS: where the stand-ins draw them)
MENU_AT = FB.MENU_AT                    # the right button twice opens the menu here
LOGIN_ITEM = FB.LOGIN_ITEM_AT           # its `Login PIMOS`
PMACS_ITEM = (730, 605)                 # its `pmacs` (psi/tutorial.py PMACS_ITEM)
CONSOLE_AT = (300, 300)                 # inside PIMOS CONSOLE (200, 200; 47 x 14)
# Pmacs swept below the console, left of the login window: 15 lines of
# sample1 and the echo line fit (OURS)
PMACS_SWEEP = ((20, 430), (740, 930))
PMACS_AT = (300, 600)
# the Listener swept right of the console, above the login window (OURS)
LISTENER_SWEEP = ((760, 40), (1260, 400))
LISTENER_AT = (1000, 200)
# the edit (the development loop): a click on sample1's line 8 (clause
# (1-4)'s guard `N mod 2 =:= 0`) and line 12 ((1-5)'s `N mod 2 =\= 0`) in
# Pmacs (cursor_with_mouse; a first click selects the window and does not
# move the cursor, OBSERVED, so the drive clicks the window first), C-a, 28 C-f to the 0, C-d, `1`: even and odd
# swapped, so the goal's answer changes (OURS: an edit whose effect shows)
PMACS_LINE = lambda n: (300, 456 + 14 * (n - 1))     # MEASURED on the drawn window
EDIT_COL = 28
KEY_MS = 90                             # a key every 90 ms: hand-like (OURS)


def primer_text():
    """sample1.kl1 as primer25.tex:592-605 prints it (longrun_ipl.HOME_FILES'
    cut of the primer: the verbatim block's lines (1-1) to (1-6))."""
    import longrun_ipl as L
    data = bytes(L.home_file('sample1.kl1'))
    codes = struct.unpack('>%dH' % (len(data) // 2), data)
    text = L.text_of(codes).replace('<000a>', '\n')
    assert text.endswith('\n') and '<' not in text, text
    return text[:-1]


def typed(text):
    """script lines typing TEXT, RETURN at each line's end"""
    out = []
    for ln in text.split('\n'):
        if ln:
            out.append(('text', ln))
        out.append('key enter')
    return out


def line(text):
    return [('text', text), 'key enter', 'quiet']


def sweep(corners, mid):
    (x1, y1), (x2, y2) = corners
    return ['click l %d %d' % (x1, y1), 'quiet', 'moveto %d %d' % mid, 'quiet',
            'click l %d %d' % (x2, y2), 'quiet']


def script(dev=True, extra=()):
    """[(stage, [script lines])]: the primer's session (module doc)"""
    out = [
        ('login_menu', ['click r %d %d' % MENU_AT, 'click r %d %d' % MENU_AT, 'quiet']),
        ('login_requester', ['click l %d %d' % LOGIN_ITEM, 'quiet']),
        ('login_local', line('local')),
        ('login_user', line('pimos')),
        ('shell', ['key enter', 'quiet']),
        ('pmacs_menu', ['click r %d %d' % MENU_AT, 'click r %d %d' % MENU_AT, 'quiet']),
        ('pmacs_window', ['click l %d %d' % PMACS_ITEM, 'quiet']
         + sweep(PMACS_SWEEP, PMACS_AT)),
        ('pmacs_typed', typed(primer_text()) + ['quiet']),
        ('pmacs_write_prompt', ['ctrlkey x', 'ctrlkey w', ('text', 'sample1.kl1'), 'quiet']),
        ('pmacs_saved', ['key enter', 'quiet']),
        ('console_selected', ['click l %d %d' % CONSOLE_AT, 'quiet']),
        ('compiler', line('compile')),
        ('compiler_package', line('!package work')),
        ('compiled', line('sample1')),
        ('compiler_exit', line('!exit')),
        ('listener', line('listener &')),
        ('listener_window', sweep(LISTENER_SWEEP, LISTENER_AT)),
        ('listener_package', ['click l %d %d' % LISTENER_AT, 'quiet'] + line('default_package(work).')),
        ('listener_answer', line('sample1:sieve([1,2,3],E,O).')),
    ]
    if dev:
        out += [
            ('edit_1', ['click l %d %d' % PMACS_AT, 'quiet'] + edit(8)),
            ('edit_2', edit(12)),
            ('edit_saved', ['ctrlkey x', 'ctrlkey s', 'quiet']),
            ('recompile_selected', ['click l %d %d' % CONSOLE_AT, 'quiet']),
            ('package_set', line('setenv task:package = work .')),
            ('recompiled', line('compile(["sample1"])')),
            ('listener_again', ['click l %d %d' % LISTENER_AT, 'quiet']
             + line('sample1:sieve([1,2,3],E,O).')),
        ]
    for i, ln in enumerate(extra):
        out.append(('extra_%d' % (i + 1), (['click l %d %d' % CONSOLE_AT, 'quiet'] if i == 0 else [])
                    + line(ln)))
    return out


def edit(n):
    """the 0 on line N made a 1 (PMACS_LINE, EDIT_COL)"""
    return (['click l %d %d' % PMACS_LINE(n), 'quiet', 'ctrlkey a']
            + ['ctrlkey f', 'quiet'] * EDIT_COL + ['ctrlkey d', ('text', '1'), 'quiet'])


def compile_lines(lines, t, pos):
    """script lines -> (events, t, pos): simpos_live.compile_script's, and
    a ('text', LINE) typed a key every KEY_MS (psi/tutorial.py's, slower)"""
    import simpos_live as SL
    W = SL.W
    out = []
    for ln in lines:
        if isinstance(ln, tuple):
            for ch in ln[1]:
                u, sh = W.char_usage(ch)
                keys = [(1, u), (0, u)]
                if sh:
                    keys = [(1, W.LSHIFT)] + keys + [(0, W.LSHIFT)]
                t += KEY_MS
                for d, k in keys:
                    t += 1
                    out.append((t, 'K', [d, k]))
            continue
        ev, t, pos = SL.compile_script([ln], t, *((pos,) if pos else ()))
        out += ev
    return out, t, pos


def events(dev=True, extra=()):
    """-> ([event lines], [(index after the stage's last event, stage)])"""
    evs, t, pos, marks = [], 0, None, []
    for name, lines in script(dev, extra):
        ev, t, pos = compile_lines(lines, t, pos)
        evs += ev
        marks.append((len(evs), name))
    return evs, marks


def run(pimos=None, tape=None, evs=None, marks=None, lenient=False):
    """The drive.  -> (session, stop, {stage: frame rows})"""
    import simpos_live as SL
    if evs is None:
        evs, marks = events()
    inp = SL.Input()
    sess = Kl1DevSession(SL.Screen(None), pimos=pimos, tape=tape, lenient=lenient)
    frames = {}
    pending = list(marks or [])
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        while state['i'] < len(evs):
            ev = evs[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    return sess, stop, frames


# -- reading the screen ---------------------------------------------------------

def windows(m):
    """[(title, pane)] of the coordinator's windows, top first"""
    C = K.ClassRef('simpos##coordinator')
    out = []
    for w in FB.walk(m.get_slot(C, 'windows')):
        t = K.deref(m.get_slot(w, 'title'))
        out.append((t.text if isinstance(t, K.Str) else str(t), m.get_slot(w, 'pane')))
    return out


def window_text(m, frame, title):
    """the text cells of the window titled TITLE, read from FRAME"""
    import windev
    for t, p in windows(m):
        if t.strip() == title.strip() and p != 0:
            g = [K.deref(m.get_slot(p, k)) for k in ('left', 'top', 'cols', 'rows')]
            return windev.read_cells(frame, g[0], g[1], g[2], g[3])
    return None


def saved_codes(m, name='sample1.kl1'):
    """[(version, codes)] of me:NAME (psi/tutorial.py saved_files)"""
    import tutorial
    return tutorial.saved_files(m, name)


def png(rows, path):
    import tutorial
    tutorial.png(rows, path)


def record(path, sess, evs, marks, pim=None):
    import simpos_live as SL
    res = dict(instructions=pim.m.tr.instructions if pim else None,
               paths=pim.dev.paths if pim else None)
    with open(path, 'w') as f:
        json.dump(dict(route='primer', events=[SL.fmt(e) for e in evs], marks=marks,
                       exchanges=sess.exchanges, result=res), f, indent=0)


def load_tape(path=PRIMER_TAPE):
    import simpos_live as SL
    with open(path) as f:
        t = json.load(f)
    evs = [SL.parse_line(ln) for ln in t['events']]
    return t, evs, [tuple(x) for x in t['marks']]


def main(argv):
    if len(argv) > 2 and argv[1] in ('drive', 'replay'):
        pngdir = argv[argv.index('--png') + 1] if '--png' in argv else None
        if argv[1] == 'drive':
            extra = [argv[i + 1] for i, a in enumerate(argv) if a == '--extra']
            evs, marks = events(extra=extra)
            sess, stop, frames = run(pimos=argv[2], evs=evs, marks=marks)
        else:
            t, evs, marks = load_tape(argv[2])
            sess, stop, frames = run(tape=t['exchanges'], evs=evs, marks=marks)
        say('stop: %s; %d exchanges, %d batches, %d PSI steps' % (
            stop, len(sess.exchanges), len(sess.batches), sess.m.steps))
        one = [s for k, s in sess.lat if k == 1]
        if one:
            say('a one-key batch to the next quiet moment: median %.3f s, max %.3f s (%d)'
                % (sorted(one)[len(one) // 2], max(one), len(one)))
        m = sess.m
        for title in ('PIMOS CONSOLE', 'KL1 Listener'):
            print('%s:' % title)
            for ln in window_text(m, sess.dev.frame, title) or ['(none)']:
                print('  |%s' % ln)
        print('saved: %r' % ([(v, len(c)) for v, c in saved_codes(m)],))
        if sess.pim is not None:
            print('paths: %r' % (sess.pim.dev.paths,))
            print('instructions: %d' % sess.pim.m.tr.instructions)
        if pngdir:
            for i, (_n, name) in enumerate(marks):
                if name in frames:
                    png(frames[name], os.path.join(pngdir, 'kl1dev_%d_%s.png' % (i + 1, name)))
        if '--record' in argv:
            record(argv[argv.index('--record') + 1], sess, evs, marks, sess.pim)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
