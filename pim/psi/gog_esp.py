#!/usr/bin/env python3
"""GOG, the Go playing game system (sequential version; IFS No.52,
`exper-apps/simpos/gog-esp.tar.Z`, ICOT 1992-93): an ESP application for
SIMPOS alone (docs/apps_plan.md §4), run on kl0 with the SIMPOS
stand-ins.  OURS.

    python3 -I psi/gog_esp.py compile
        the 208 files cgscmp.com names (fxds/1, in its order) compiled by
        psi/espc.py into the package `cgs`; the dropped, failed and
        refused items listed
    python3 -I psi/gog_esp.py run [--route NAME] [--upto STAGE] [--png DIR] [--report]
        OPERATION.e: [CGS] from the system menu, then the GOG menu
        (ROUTES below: `end` a game to [end] [yes], the default; `score`
        both players passing); prints where it stopped (--report: one JSON
        line, for psi/test_gog_esp.py; --png DIR: a screen per stage,
        gog_esp_N_STAGE.png)

The installation (INSTALL.e, HELD):
  1-4  the user cgs: here the session's login.com is the held login.com's
       menu item {"CGS",cgs_start} (added at the end of the menu's second
       column, OURS place, as psi/fuzclust.py) and its define "cgs" :=
       ["user:cgs"] (after the held last define, OURS place);
  5-6  the files copied to >sys>user>cgs and compiled with
       fxd("cgscmp.com"): here espc compiles cgscmp.com's fxds/1 list in
       its order, every class into the package `cgs` (make_package(cgs,
       ..)), and the classes are put in the machine's library before
       login (OURS, as psi/disc.py).  The macro banks (cgs.macro,
       location.macro, moji.macro, swatch.macro) are among them, in the
       list's order;
  7    `:init_start(#cgs_main).` from the debugger: not done as a step;
       cgs_start's goal/1 (CGS_START.ESP:21-32) runs init_start/2 itself
       when cgs_dummy is not loaded (its first-time branch; INFERENCE that
       a fresh install is that case).
Fonts (CGS_MAIN.ESP create_font/1): test_11 (psdpim's FONT.DIR,
simpos_fs.py); font_13, the window's default font, is not held: its name
is entered for test_11.font's file (OURS substitution, as psi/windev.py's
default font); kanji_16 (psi/kanji_font.py, as psi/knov.py);
kanji_28 is not held: its name is entered for kanji_16.font's file
(OURS substitution, as psi/icotext.py); suuji.font and suuji2.font, the
archive's (HELD files), placed in >sys>user>cgs (FONT_FILES).

Third-party files: the archive (docs/nonlocal/ifs/exper-apps/simpos/
gog-esp.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'exper-apps/simpos/gog-esp.tar.Z'
PACKAGE = 'cgs'                                   # cgscmp.com make_package(cgs, ..) (HELD)
HOME = '>sys>user>cgs'                            # INSTALL.e 5 (HELD)
DEFINE = '"cgs"       := [ "user:cgs" ]'          # the held login.com's
MENU_ITEM = '{"CGS",cgs_start}'                   # the held login.com's
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


def sources():
    """the members cgscmp.com's fxds/1 names, in its order (its paths
    under >sys>user>cgs>source; the archive is flat: each by its base
    name)"""
    t = text('cgscmp.com')
    names = re.findall(r'">sys>user>cgs>source>[^"]*>([^">]+)"', t)
    a = archive()
    return [n for n in names if n in a]


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[], missing=[])
        a = archive()
        listed = re.findall(r'">sys>user>cgs>source>[^"]*>([^">]+)"', text('cgscmp.com'))
        rep['missing'] = [n for n in listed if n not in a]
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held, items=None):
    """this session's login.com: the held GOG login.com's define after the
    held last one, its CGS item after the second column's last (OURS
    places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + (items or MENU_ITEM))


def install(m, items=None):
    """INSTALL.e on machine M; ITEMS: login.com's menu items in place of
    MENU_ITEM's CGS alone"""
    import chal
    import fuzclust
    import mendels
    import simpos_fs as FS
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), items))
    mendels.install_fonts(m)
    mendels.substitute_font(m, 'kanji_28.font', 'kanji_16.font')
    mendels.substitute_font(m, 'font_13.font', 'test_11.font')
    for name in FONT_FILES:
        place_home_file(m, name, archive()[name])
    for name in DATA_FILES:
        place_home_file(m, name, archive()[name], text=True)
    del fuzclust


# The archive's data files, in >sys>user>cgs (INSTALL.e 5 "copy all files
# to >sys>user>cgs", HELD placement): the joseki (standard opening) trees
# create_joseki/1 reads at start-up (JOSEKI_BOARD.ESP load_tejyungi, the
# names HELD).  Text, ASCII (checked), made 16-bit JIS words as the PSI's
# text files are (mendels.text_codes; OURS: the archive is a Unix copy)
DATA_FILES = ('joseki.dat', 'joseki13ro.dat', 'joseki9ro.dat')
# The archive's two digit fonts (HELD files, already f822, the PSI's font
# file form: magic f8 22), in >sys>user>cgs: suuji.font
# (CGS_MAIN.ESP:190-193) and suuji2.font (the demo's clock, DISPCLOCK.ESP)
FONT_FILES = ('suuji.font', 'suuji2.font')


def place_home_file(m, name, data, text=False):
    """NAME placed in HOME (>sys>user>cgs) with the bytes DATA (INSTALL.e
    5, HELD placement; fuzclust.place_font's way)"""
    import kl0 as K
    import simpos_fs as FS
    import kanji_font as KF
    path = HOME + '>' + name
    if not text:
        FS.PLACED[path] = data
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in HOME.strip('>').split('>'):
        es = dict(KF._entries(m, d))
        if part not in es:
            sub = K.make_instance(m, 'simpos##directory')
            m.set_slot(sub, 'name', K.Str(part))
            m.set_slot(sub, 'entries', K.NIL)
            m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(part), sub]), m.get_slot(d, 'entries')))
            es[part] = sub
        d = es[part]
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    if text:
        import mendels
        c = K.Str('')
        c.set_codes(mendels.text_codes(data))
        m.set_slot(f, 'contents', c)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'cgs_item': (977, 637),
    'sound_item': (977, 653),       # the menu's Sound, below CGS (gog_esp_22_sound.png)
    's_note': (173, 394),           # the sound editor's channel A: note A
    's_oct': (223, 505),            #   octave 5
    's_level': (273, 370),          #   level, one step under env
    's_length': (698, 519),         #   length 5
    's_noise': (222, 287),          #   noise
    's_free': (900, 690),           # a bare part of it, the right button
    's_store': (948, 520),          # store
    's_file': (995, 335),           # its speaker's picture (gog_esp_22_sound.png)
    'demo': (65, 84),               # the GOG menu's DEMO (gog_esp_2_cgs.png)
    'start': (970, 616),            # the demo's Menu window, start (gog_esp_3_demo.png)
    'tengen': (385, 478),           # the board's centre point (gog_esp_3_demo.png)
    'hoshi': (589, 274),            # the upper right star point (gog_esp_3_demo.png)
    'lower_left': (181, 682),       # the lower left star point (gog_esp_3_demo.png)
    'pass': (965, 616),             # the Menu window's pass (gog_esp_4_start.png)
    'end': (959, 648),              # the Menu window's end (gog_esp_4_start.png)
    'yes': (827, 605),              # Really?'s yes (gog_esp_9_end.png)
    'etc': (959, 664),              # the Menu window's etc (gog_esp_4_start.png)
    'undo': (995, 724),             # etc's menu: undo (gog_esp_11_etc.png)
    'setup': (970, 648),            # the setup Menu's setup (gog_esp_3_demo.png)
    'quit': (65, 120),              # the GOG menu's QUIT (gog_esp_2_cgs.png)
    'exit': (965, 680),             # the setup Menu's exit (gog_esp_13_yes2.png)
    'white_gog': (592, 474),        # the setup sheet's white: GOG (gog_esp_15_setup.png)
    'white_line': (636, 474),       # the setup sheet's white: IGO3, over RS-232C (gog_esp_14_setup.png)
    'do_it': (405, 558),            # the setup sheet's do_it (gog_esp_15_setup.png)
}
# OPERATION.e 3, 5, 6.1, 6.3, 6.4 (HELD): [DEMO] from the GOG menu; [start]
# (the setup left as it is: black man, white man, 19, no handicap); a
# stone placed by a click on a point (black on the centre, white on the
# upper right star point: OURS choices); [pass] (black); [end], "The
# confirmation window will be displayed. Select [yes]." 
SESSION = [('demo', ['click l %d %d' % POS['demo'], 'quiet']),
           ('start', ['click l %d %d' % POS['start'], 'quiet']),
           ('move', ['click l %d %d' % POS['tengen'], 'quiet']),
           ('white', ['click l %d %d' % POS['hoshi'], 'quiet']),
           ('pass', ['click l %d %d' % POS['pass'], 'quiet']),
           ('end', ['click l %d %d' % POS['end'], 'quiet']),
           ('yes', ['click l %d %d' % POS['yes'], 'quiet'])]
# OPERATION.e 6.3's other half: both players pass in turn, and the game is
# over (`--route score`): the stages to the first pass, then white's pass
SCORE = SESSION[:5] + [('pass2', ['click l %d %d' % POS['pass'], 'quiet'])]
# 2026-12-26: the rest of OPERATION.e.  `--route operation`: 6.2 (a white
# move undone by [etc] then [undo], and played again: two clicks, the
# first selects the board's window after the etc menu, OBSERVED), then the session
# above to [end] [yes], and [end] [yes] once more (each [end] given two
# clicks: the first selects the board's window again after Really? is
# killed, OBSERVED), which brings back the setup Menu (start, restart,
# setup, exit); then 7's [exit], two clicks.  The exit is NOT read: see
# psi/readme/gog_esp.md "OPERATION.e 4, 7 and 8 under decision 8"
# (select_input's second primary reads the hidden standard board).
# `--route setup`: OPERATION.e 4, [setup], white: GOG, do_it, then 5's
# [start] (two clicks), which is not read either, for the same reason.
OPERATION = (SESSION[:4]
             + [('etc', ['click l %d %d' % POS['etc'], 'quiet']),
                ('undo', ['click l %d %d' % POS['undo'], 'quiet']),
                ('white_again', ['click l %d %d' % POS['hoshi'], 'quiet',
                                 'click l %d %d' % POS['hoshi'], 'quiet'])]
             + SESSION[4:]
             + [('end2', ['click l %d %d' % POS['end'], 'quiet', 'click l %d %d' % POS['end'], 'quiet']),
                ('yes2', ['click l %d %d' % POS['yes'], 'quiet']),
                ('exit', ['click l %d %d' % POS['exit'], 'quiet', 'click l %d %d' % POS['exit'], 'quiet'])])
SETUP = SESSION[:1] + [('setup', ['click l %d %d' % POS['setup'], 'quiet']),
                       ('white_gog', ['click l %d %d' % POS['white_gog'], 'quiet']),
                       ('do_it', ['click l %d %d' % POS['do_it'], 'quiet']),
                       ('start', ['click l %d %d' % POS['start'], 'quiet',
                                  'click l %d %d' % POS['start'], 'quiet'])]
# Under kl0.COMMIT_PRIMARIES (routes *_commit, OURS): [yes] goes back to
# the setup Menu at once (no replay), so 7's [exit] follows it and 8's
# [QUIT] the GOG menu; and 4's setup with white: GOG, then 5's [start]
# (one click) and a black move, which GOG (the computer) answers
OPERATION_COMMIT = (OPERATION[:-3] + OPERATION[-1:]
                    + [('quit', ['click l %d %d' % POS['quit'], 'quiet'])])
SETUP_COMMIT = SETUP[:-1] + [('start', ['click l %d %d' % POS['start'], 'quiet']),
                             ('move', ['click l %d %d' % POS['tengen'], 'quiet'])]
# `--route line` (2026-12-27; COMMIT_PRIMARIES, as setup_commit): 4's setup
# with white: IGO3 (the sheet's third choice, `r`, a player over RS-232C;
# DISPSET.ESP, HELD), then black's move on the centre, which GOG sends over the
# RS-232C line (REMOTE_MANAGER.ESP, RS232C.ESP, HELD), and the far end's
# answer (psi/serial_line.py GogFar, OURS: LINE_MOVES) put on the board
LINE_MOVES = [(16, 4), 'pass']
# then a second black move, which the far end answers with a pass
LINE = (SETUP[:2] + [('white_line', ['click l %d %d' % POS['white_line'], 'quiet'])] + SETUP[3:4]
        + [('start', ['click l %d %d' % POS['start'], 'quiet']),
           ('move', ['click l %d %d' % POS['tengen'], 'quiet']),
           ('move2', ['click l %d %d' % POS['lower_left'], 'quiet'])])
# `--route sound` (2026-12-27): the held login.com of the user cgs also has
# {"Sound",se_main} (KOUKAON.ESP, KE_SOUND.ESP, KE_WINDOW.ESP): GOG's sound
# editor.  It plays its default sound (silent) at the start.  s_set: channel
# A's faders put on note A, octave 5 of its note_data/4, the loudest level
# without an envelope and length 5, and its noise off (OURS choices; the
# first click selects the window, as on the demo's board);
# s_play: the right button plays it; s_store: `store`; s_file: the
# speaker's picture plays the array, the stored sound first
SOUND_ITEMS = MENU_ITEM + ',\n           {"Sound",se_main}'
SOUND = [('sound', ['click l %d %d' % POS['sound_item'], 'quiet']),
         ('s_set', [x for k in ('s_free', 's_note', 's_oct', 's_level', 's_length', 's_noise')
                    for x in ('click l %d %d' % POS[k], 'quiet')]),
         ('s_play', ['click r %d %d' % POS['s_free'], 'quiet']),
         ('s_store', ['click l %d %d' % POS['s_store'], 'quiet']),
         ('s_file', ['click l %d %d' % POS['s_file'], 'quiet'])]
COMMITTED = ('operation_commit', 'setup_commit', 'line')
ROUTES = {'end': SESSION, 'score': SCORE, 'operation': OPERATION, 'setup': SETUP,
          # the same two under kl0.COMMIT_PRIMARIES (OURS, opt-in): a combined
          # method's primary that succeeds commits to it (not TM-388 p.43's
          # printed OR; owner question, psi/readme/gog_esp.md)
          'operation_commit': OPERATION_COMMIT, 'setup_commit': SETUP_COMMIT, 'line': LINE, 'sound': SOUND}


def script(upto=None, route='end'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
    if route != 'sound':
        out.append(('cgs', ['click l %d %d' % POS['cgs_item'], 'quiet']))
    out += ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='end'):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, SOUND_ITEMS if route == 'sound' else None)
    if route == 'sound':
        # the editor's array of sounds (KE_WINDOW.ESP): psi/celplace.py's
        # stand-in, which this run shares
        import celplace
        import espc
        with open(os.path.join(celplace.OWN, 'expandable_array.esp'), encoding='utf-8') as f:
            ts, failed = espc.compile_text(f.read(), 'simpos')
        assert not failed and not any(t.refusals for t in ts), failed
        for t in ts:
            t.standin = True
            sess.m.lib.add(t)
    clock_model(sess.m)
    import kl0 as K
    if route == 'line' and not os.environ.get('SIMPOS_RS232C'):
        import serial_line
        sess.m.serial, sess.far = serial_line.gog_line(LINE_MOVES)
    if route in COMMITTED:
        # OURS, opt-in: the resign/1 that DISPB1's close_board sends
        # (DISPB1.ESP:69-75, HELD: `:resign(Buf)` before the buffer's kill,
        # unguarded) succeeds on a buffer this process does not hold
        # (INFERENCE: OPERATION.e 7 [exit] closes the board, so it cannot
        # fail there; the as_resource stand-in fails then, and is left
        # alone; psi/cil.py stands in the same resign/1 as success)
        sess.m.models[('simpos##editor_text_buffer', 'instance', 'resign', 1)] = resign_unheld
        # and the class's kill/2 by name that follows it (DISPB1.ESP:74,
        # HELD selector; not in the stand-in): success, the buffer left in
        # the pool (OURS; nothing on the route creates that name again)
        sess.m.models[('simpos##editor_text_buffer', 'class', 'kill', 2)] = resign_unheld
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    K.COMMIT_PRIMARIES[0] = route in COMMITTED
    try:
        stop = sess.run(next_batch)
    finally:
        K.COMMIT_PRIMARIES[0] = False
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


def resign_unheld(m):
    """editor_text_buffer resign/1 on the *_commit routes (see run):
    success, the buffer left as it is (psi/cil.py's model).  OURS body."""
    return m.proceed()


# The demo's chess clock (CH_CLOCK.ESP:32-62, HELD) is a process looping
# `wait(Obj)` (its time one second on, an alarm_watch on_at/2 at it, then
# the watch's wait/1) and a redraw of both clock faces (TSKCLOCK.ESP:57-61
# reads the present time, `:now(#time,..)`).  The alarm_watch stand-in has
# no clock (its wait/1 returns at once), so the loop never yields.
# THE VIRTUAL CLOCK (OURS, owner decision 1, 2026-12-10: "a virtual clock
# that the driver advances one tick per input"):
#   - the present time is time's class slot `clock` (time.esp now/2), in
#     milliseconds, 0 at the start;
#   - each input batch the driver gives (an idle moment: every process
#     waits, and the bridge's idle hook gives the session's next events)
#     is one tick: the clock goes TICK_MS on, and every watch whose
#     process waits is woken with the printed stream put/2 on a stream of
#     its own (TM-100 Fig. 3.6), put by the same idle interrupt as the
#     input;
#   - an alarm_watch's wait/1 returns at once when the time it was set at
#     (on_at/2) has come; else its process gets on the watch's stream (the
#     printed get/2, which suspends it) until the next tick.
# A tick is never queued for a watch that is not waiting: a later wait/1
# reads the time, so a loop that fell behind catches up at once.  Nor for
# a watch whose process is no longer suspended (chess_clock close/1
# terminates its process, CH_CLOCK.ESP:52-54: the printed resume/2 then
# fails, and so would the put).
TICK_MS = 1000
STREAMS = 4                     # watch streams, made before the run


def clock_model(m, ticks=None):
    """TICKS(puts): whether an idle batch is a tick (default: every one;
    gog_kl1.py's batches are also PIMOS's packets, which are not)"""
    import kl0 as K
    T = K.ClassRef('simpos##time')
    m.set_slot(T, 'clock', 0)
    free = [K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])[0][0]
            for _ in range(STREAMS)]
    streams, waiting = {}, []
    state = {'hooked': None, 'ticks': 0}

    def hook(mm):
        puts = state['hooked'](mm)
        if puts and (ticks is None or ticks(puts)):
            state['ticks'] += 1
            mm.set_slot(T, 'clock', K.deref(mm.get_slot(T, 'clock')) + TICK_MS)
            puts = list(puts) + [(s, K.Atom("tick")) for s, p in waiting
                                 if K.deref(mm.get_slot(p, "status")) == K.Atom("suspended")]
            del waiting[:]
        return puts

    def wait(mm):
        if mm.idle_hook is not hook:
            state['hooked'], mm.idle_hook = mm.idle_hook, hook
        w = K.deref(mm.x[0])
        a = K.deref(mm.get_slot(w, 'alarm'))
        due = K.deref(mm.get_slot(a, 'count')) if isinstance(a, K.Instance) else 0
        if due <= K.deref(mm.get_slot(T, 'clock')):
            return mm.proceed()
        if id(w) not in streams:
            if not free:
                raise K.Refusal('not stood in', 'gog_esp clock: more than %d alarm_watches wait'
                                % STREAMS)
            streams[id(w)] = (w, free.pop(0))
        s = streams[id(w)][1]
        waiting.append((s, mm.running_process()))
        mm.x[0], mm.x[1] = K.Var(), s          # :get(S, Tick), the receiver last
        return mm.dispatch(s, 'get', 2)
    m.models[('simpos##alarm_watch', 'instance', 'wait', 1)] = wait
    m.clock_state = state


def info_text(sess):
    """the text of the demo's information window (the move list: an
    information_disp_window inside the board's base), read from its text
    buffer; None when there is none.  The window is found as the outer
    window of an inferior form below the coordinator's windows (OURS)."""
    import kl0 as K
    import knov
    m = sess.m
    seen, todo = set(), _items(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while todo:
        w = todo.pop()
        if not isinstance(w, K.Instance) or id(w) in seen:
            continue
        seen.add(id(w))
        for name in ('inferiors', 'outer'):
            try:
                v = K.deref(m.get_slot(w, name))
            except Exception:
                continue
            todo += [K.deref(x) for x in _items(v)] if name == 'inferiors' else [v]
        if w.cid == 'cgs##information_disp_window':
            b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
            m.reset()
            v = K.Var()
            for _ in m.solve_send(b, 'contents', [v, b]):
                return knov.jis_text(K.resolve(v).codes())
    return None


def _items(t):
    import kl0 as K
    out = []
    t = K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    if isinstance(t, K.Instance):
        out.append(t)
    return out


def where(sess):
    import disc
    return disc.where(sess)


def waits(sess):
    """where each process not running waits: for every process the
    dispatcher holds (Machine.saved), its first three cgs## frames, the
    processes with none left out; sorted (OURS, the report's view)"""
    m = sess.m
    out = []
    for _p, regs in m.saved.values():
        frames, k = [], regs[3]
        if regs[0] and regs[0] != ('halt',):
            frames.append(regs[0])
        while k and k != ('halt',) and len(frames) < 25:
            frames.append(k)
            e = k[2]
            k = e.cont if e is not None else None
        names = []
        for f in frames:
            try:
                names.append('%s @%x' % (f[0].id, f[1]))
            except Exception:
                pass
        cgs = [n for n in names if n.startswith('cgs##')][:3]
        if cgs:
            out.append(cgs)
    return sorted(out)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'end'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            cs = sess.m.clock_state
            r = dict(stages=list(frames), where=where(sess), dots=dots, ticks=cs['ticks'],
                     clock=sess.m.get_slot(__import__('kl0').ClassRef('simpos##time'), 'clock'),
                     info=info_text(sess), waits=waits(sess),
                     sounds=[p['data'].hex() for p in sess.m.sound.plays] if hasattr(sess.m, 'sound') else [])
            if hasattr(sess, 'far'):
                r['line'] = dict(sent=sess.m.serial.log, got=sess.far.got, bad=sess.far.bad,
                                 mode=sess.m.serial.mode, open=sess.m.serial.is_open)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'gog_esp_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced, %d missing' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced']), len(rep['missing'])))
        for k in ('dropped', 'replaced', 'missing'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
