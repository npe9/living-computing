#!/usr/bin/env python3
"""The TM-134 tutorial, scripted (recreation plan TA-L3, 2026-12-02; P1,
the Pmacs program, 2026-12-03).

TM-134 (ICOT, 1985) §6.5 walks a new user through one program: type the
three classes of Example 16 in the editor, save each in its file (§6.5
(3)), choose the Librarian on the system menu and Catalogue and Compile
each class (§6.5 (4), PDF p66), then run it from the debugger (§6.5 (5),
Fig. 6-3) or as a process (§6.6, Fig. 6-4).  This drive runs, from the
system after login, the steps up to Compile, then (T5) the debugger:

  pmacs_menu   the system menu (the right button twice);
  pmacs_sweep  its `pmacs` item (simpos##pmacs, standin/pmacs.esp), then
               the window swept with the mouse: a left click, a move
               (the outline follows the mouse), ...
  pmacs_window ... a left click: the window `pmacs_1` at the swept place
               and size (§6.5 (3) "left click, move, left click");
  pmacs_editor_menu  a right click in it: the EDITOR MENU;
  pmacs_list_buffers its `List Buffers`: the echo line;
  for each class C in TM-134's order (§6.5 (3): "for each class write the
  program by keyboard, then send it to a disk file by keyboard"):
    trigonometric_function, typed in the first buffer, then C-x C-w:
      pmacs_typed_C, pmacs_write_prompt_C (`Write File:` and the name),
      pmacs_saved_C (RETURN: `C.esp > write end`);
    with_user_window and hypocycloid_drawer, C-x C-f first (a new file),
    typed, then C-x C-s:
      pmacs_find_prompt_C (`Find File:` and the name), pmacs_typed_C,
      pmacs_saved_C;
  system_menu  the system menu again;
  librarian    its `librarian` item: the Librarian's two windows;
  catalogue_C  Catalogue: the class name and the file name typed in the
               `<< Librarian Text >>` pane, for each class;
  compile_C    Compile: the class name, for each class;
  t5_debugger  (T5, 2026-12-03) the system menu's `debugger`;
  t5_new       `:new(#hypocycloid_drawer,Object1).` typed after `:- `;
  t5_initiate  `:initiate(Object1).`: the window `< Hypocycloid >` with
               its circle and the prompt `Ratio(2,3,..<199)= `;
  t5_ratio     a click in that window, `3` and RETURN: the curve, three
               cusps (TM-134 Fig. 6-3's first window).
Since 2026-12-03 T5 is Fig. 6-3 as printed: `:initiate(Object1,351).` and
ratio 3, then `:new(#hypocycloid_drawer,Object2).`, `:initiate(Object2).`
and ratio 4 (t5_new2, t5_initiate2, t5_ratio2); both windows at the
screen's top-left corner (folio 64's caption).  T7 (`--t7`, t7_script) is
TM-134 §6.6 and Fig. 6-4 in a second session: the process form edited in
Pmacs, catalogued and compiled again, run as a process from the
debugger.

Each file's text is psi/tutorial/<class>.esp from its `class` line on (the
lines above it are this project's notes), typed key by key, RETURN at
each line's end; the files are saved as version 1 in `me:` (the user's
directory, >sys>user>pmpsi).  `run(typed=False)` is the drive before P1:
the three files put on the disk directly (place(), OURS) and the Pmacs
stages left out; test_tutorial.py checks that the typed files are
code-for-code the placed ones.

The Pmacs program is psi/standin/pmacs.esp (its labels there;
psi/readme/pmacs_program.md); the Librarian is psi/standin/librarian.esp;
the held SIMPOS 6.1 library_utility it runs and the library's kl0 models
are psi/librarian_simpos.py.  psi/readme/librarian_program.md tells the
Librarian step; psi/test_tutorial.py pins both.

Use:
    python3 -I psi/tutorial.py [--placed] [--png DIR]
        # run it, print each stage, write DIR/tutorial_*.png
        # (the Pmacs stages as tutorial_pmacs_*.png, T5's as
        # tutorial_t5_*.png)
    python3 -I psi/tutorial.py --t7 [--png DIR]
        # T7, the second session (t7_script): DIR/tutorial_t7_*.png and
        # tutorial_*_t7_process.png
    python3 -I psi/tutorial.py --me [--png DIR]
        # T1/T6 (2026-12-10): the whole session from the typed login as
        # `me`/`me` to shut down: DIR/tutorial_me_{login*,kill*,shut_down*}.png
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

TUTORIAL = os.path.join(HERE, 'tutorial')
# TM-134 PDF p66 (folio 62) §6.5 (4): the order of the three classes
CLASSES = ('trigonometric_function', 'with_user_window', 'hypocycloid_drawer')


# the screen places (OURS: where the stand-ins draw them)
SYSTEM_MENU = (640, 560)           # the right button twice opens it here
PMACS_ITEM = (730, 605)            # its `pmacs` item (login.com's order)
LIBRARIAN_ITEM = (730, 637)        # its `librarian` item
# the Pmacs window's sweep: the two corners (OURS: TM-134 says "a window
# of any size"); the left half of the screen, as Fig. 6-4's Pmacs window
SWEEP = ((40, 60), (620, 520))
SWEEP_MID = (300, 300)             # where the mouse is between the corners
EDITOR_MENU_AT = (300, 300)        # the right click in the window
# the EDITOR MENU's `List Buffers`: its top-left at the mouse, the item
# one row below the title (MEASURED on docs/simpos/screens/editor_menu.png:
# menu at (300, 200), the item's centre at (395, 243))
LIST_BUFFERS = (EDITOR_MENU_AT[0] + 95, EDITOR_MENU_AT[1] + 43)


def file_text(name):
    """The text of psi/tutorial/NAME.esp from its `class` line on."""
    with open(os.path.join(TUTORIAL, name + '.esp'), encoding='utf-8') as f:
        lines = f.read().split('\n')
    i = next(k for k, ln in enumerate(lines) if ln.startswith('class '))
    return '\n'.join(lines[i:])


def file_codes(text):
    """TEXT as the file system stand-in keeps a text file: SIMPOS text
    codes, each line ended by 0x000a (OURS)."""
    codes = []
    for ln in text.split('\n'):
        codes += K._decode(ln) + [0x0a]
    return codes


def place(m, name, text):
    """TEXT saved as me:NAME version 1, a binary_file of SIMPOS text codes
    (newline 0x000a), as the file system stand-in keeps files (OURS: the
    drive before P1, `run(typed=False)`; the typed drive saves the same
    codes through Pmacs, test_tutorial.py test_typed_equals_placed)."""
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, FS.ME, 0)
    f = K.make_instance(m, 'simpos##binary_file')
    codes = file_codes(text)
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', 2 * len(codes))
    m.set_slot(f, 'full_name', K.Str('%s>%s.1' % (FS.ME, name)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(codes)
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def saved_files(m, name):
    """[(version, codes)] of the files me:NAME, as the directory stand-in
    keeps them (its entries, a list of {name, file})."""
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, FS.ME, 0)
    e = K.deref(m.get_slot(d, 'entries'))
    out = []
    want = K.Str(name).codes()
    while isinstance(e, K.Cons):
        v = K.deref(e.args[0])
        if K.deref(v.args[0]).codes() == want:
            f = K.deref(v.args[1])
            out.append((K.deref(m.get_slot(f, 'version')),
                        list(K.deref(m.get_slot(f, 'contents')).codes())))
        e = K.deref(e.args[1])
    return sorted(out)


def menu_item(command):
    """The device point of a Command item (the twelve of TM-143 p3, in
    standin/librarian.esp's order): the menu's inside starts at its
    position plus the frame; one font line plus 2 dots a row
    (as_menu.esp).  Measured on the drawn menu (MENU_ITEM0, ROW)."""
    i = COMMANDS.index(command)
    return MENU_ITEM0[0], MENU_ITEM0[1] + i * ROW


COMMANDS = ('Check', 'Catalogue', 'Compile', 'Uncompile', 'Save', 'Load', 'Delete',
            'Print', 'Info', 'Classes', 'Predicates', 'Execute')
MENU_ITEM0 = (350, 147)            # the first item's centre (MEASURED)
ROW = 16                           # one font line plus 2 dots (MEASURED)
COMMAND_TITLE = (330, 127)         # the Command pane's title strip


def typed(text):
    """Script lines that type TEXT key by key, RETURN at each line's end.
    A line is `('text', LINE)`: compile_lines() types it whole, its
    leading spaces too (the script grammar's `type` drops them)."""
    out = []
    for ln in text.split('\n'):
        if ln:
            out.append(('text', ln))
        out.append('key enter')
    return out


def pmacs_script():
    """The Pmacs stages: [(stage name, [script lines])]."""
    (x1, y1), (x2, y2) = SWEEP
    out = [('pmacs_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           # the corners a quiet moment apart: two left clicks within the
           # double-click time are one `ll` (simpos_live, OURS)
           ('pmacs_sweep', ['click l %d %d' % PMACS_ITEM, 'quiet',
                            'click l %d %d' % (x1, y1), 'quiet',
                            'moveto %d %d' % SWEEP_MID, 'quiet']),
           ('pmacs_window', ['click l %d %d' % (x2, y2), 'quiet']),
           ('pmacs_editor_menu', ['click r %d %d' % EDITOR_MENU_AT, 'quiet']),
           ('pmacs_list_buffers', ['click l %d %d' % LIST_BUFFERS, 'quiet'])]
    first, rest = CLASSES[0], CLASSES[1:]
    out += [('pmacs_typed_' + first, typed(file_text(first)) + ['quiet']),
            ('pmacs_write_prompt_' + first, ['ctrlkey x', 'ctrlkey w', 'type %s.esp' % first, 'quiet']),
            ('pmacs_saved_' + first, ['key enter', 'quiet'])]
    for c in rest:
        out += [('pmacs_find_prompt_' + c, ['ctrlkey x', 'ctrlkey f', 'type %s.esp' % c, 'quiet']),
                ('pmacs_typed_' + c, ['key enter'] + typed(file_text(c)) + ['quiet']),
                ('pmacs_saved_' + c, ['ctrlkey x', 'ctrlkey s', 'quiet'])]
    return out


# T5 (2026-12-03): the debugger's item; a point inside each Hypocycloid
# window not covered by another (the windows at the top-left corner, as
# TM-134 folio 64 prints: 743 x 807 dots for radius 351, 446 x 513 for
# the default 200, MEASURED on the drawn frames), and one inside the
# debugger's window beside them (at (720, 40): OURS places)
DEBUGGER_ITEM = (730, 589)
OBJECT1_AT = (300, 600)
OBJECT2_AT = (200, 200)
DEBUGGER_AT = (1000, 200)
# Fig. 6-3's move (2026-12-14): MOVE in the window manipulator opened at
# OBJECT2_AT (MEASURED on the drawn menu, tutorial_t5_manipulator.png);
# the second window's top-left after the move, MEASURED on TM-134 PDF p68
# (folio 64) at 300 dpi: its left border 507 px and its top 10 px from the
# first window's (the screen's 0, 0), 1,888 px to the screen's 1,280 dots
# (1.475 px a dot): (344, 7), +-2 dots
MOVE_ITEM = (311, 275)
FIG63_PLACE = (344, 7)


def t5_script():
    """TM-134 §6.5 (5), Fig. 6-3 (folio 64) as printed: the debugger,
    `:new(#hypocycloid_drawer,Object1).`, `:initiate(Object1,351).`, a
    click in its window (it takes the keyboard), the ratio 3; a click in
    the debugger (it takes the keyboard back), `:new(#hypocycloid_drawer,
    Object2).`, `:initiate(Object2).` (the default radius 200), a click in
    the second window, the ratio 4.  Fig. 6-3's second window was then
    moved to the centre with the window manipulator (folio 64's caption):
    driven since 2026-12-14, to the place MEASURED on the figure
    (FIG63_PLACE; psi/readme/pmacs_program.md "Fig. 6-3's move")."""
    return [('t5_debugger', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                             'click l %d %d' % DEBUGGER_ITEM, 'quiet']),
            ('t5_new', ['type :new(#hypocycloid_drawer,Object1).', 'key enter', 'quiet']),
            ('t5_initiate', ['type :initiate(Object1,351).', 'key enter', 'quiet']),
            ('t5_ratio', ['click l %d %d' % OBJECT1_AT, 'quiet', 'type 3', 'key enter', 'quiet']),
            ('t5_new2', ['click l %d %d' % DEBUGGER_AT, 'quiet',
                         'type :new(#hypocycloid_drawer,Object2).', 'key enter', 'quiet']),
            ('t5_initiate2', ['type :initiate(Object2).', 'key enter', 'quiet']),
            ('t5_ratio2', ['click l %d %d' % OBJECT2_AT, 'quiet', 'type 4', 'key enter', 'quiet']),
            # the caption's move (2026-12-14): the middle button over the
            # second window opens the window manipulator (coordinator.esp,
            # OURS menu with TM-125 p8's items), MOVE, the outline follows
            # the mouse, a left click puts the window's top-left there
            ('t5_manipulator', ['click m %d %d' % OBJECT2_AT, 'quiet']),
            ('t5_move', ['click l %d %d' % MOVE_ITEM, 'quiet', 'moveto %d %d' % FIG63_PLACE, 'quiet']),
            ('t5_moved', ['click l %d %d' % FIG63_PLACE, 'quiet'])]


# T1 and T6 (2026-12-10), `--me`: the session from SIMPOS's login to its
# shut down.  TM-134 folio 62 §6.5 (1) (PRINTED): SIMPOS waits for a user
# name, then a password; an unregistered user types `me` for both
# (standin/login_program.esp, standin/user.esp).  Folio 63 §6.5 (6)
# (PRINTED): the system menu's debugger item, then `kill`: the debugger's
# window and its objects' windows vanish; then the system menu's `shut
# down`: every window vanishes and SIMPOS ends (coordinator.esp).
# The places (OURS, MEASURED on the drawn menus): the create/kill pop-up
# opens at the click on `debugger`, its `kill` the second row (rows 16
# dots from 21 below the top, as the system menu's); `shut down` is the
# last item of the system menu's second column (row 8 since the process
# tools and the whiteboard item, 2026-12-27).
KILL_ITEM = (DEBUGGER_ITEM[0] + 30, DEBUGGER_ITEM[1] + 45)
SHUT_DOWN_ITEM = (978, 700)


def login_script(name='me', password='me'):
    """T1: the login prompt, the name and the password typed (the
    password not echoed), then RETURN: the screen blank, `USER : me`."""
    return [('login_prompt', ['quiet']),
            ('login_typed', [('text', name), 'key enter', 'quiet', ('text', password), 'quiet']),
            ('login', ['key enter', 'quiet'])]


def end_script():
    """T6: kill the debugger from the system menu, then shut down."""
    menu = ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']
    return [('kill_menu', menu + ['click l %d %d' % DEBUGGER_ITEM, 'quiet']),
            ('kill', ['click l %d %d' % KILL_ITEM, 'quiet']),
            ('shut_down_menu', menu),
            ('shut_down', ['click l %d %d' % SHUT_DOWN_ITEM, 'quiet'])]


# T7 (2026-12-03), TM-134 §6.6, Fig. 6-4 (folio 67): a second session.
# The Pmacs window swept at the lower left, clear of the Librarian's
# windows (OURS; Fig. 6-4 has Pmacs's echo line at the lower left, under
# the Hypocycloid window); a point inside the Hypocycloid window (radius
# 300, at the top-left corner).
SWEEP7 = ((10, 560), (430, 930))
SWEEP7_MID = (200, 700)
PROCESS = 'hypocycloid_drawer_process'
CYCLOID_AT = (300, 300)


def edit_keys(old, new):
    """Pmacs keys that turn the buffer OLD (the point at its start) into
    NEW, line by line (difflib's opcodes, top down): C-n to the first line
    that changes, C-a, C-k for each old line's text and its newline, the
    new lines typed with RETURN after each.  OURS (how the tutorial's
    reader edited is not printed; TM-134 §6.6 (2) prints only what
    changes)."""
    import difflib
    a, b = (old + '\n').split('\n'), (new + '\n').split('\n')
    out, cur = [], 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        out += ['ctrlkey n'] * (j1 - cur) + ['ctrlkey a']
        for ln in a[i1:i2]:
            out += (['ctrlkey k'] if ln else []) + ['ctrlkey k']
        for ln in b[j1:j2]:
            out += ([('text', ln)] if ln else []) + ['key enter']
        cur = j2
    return out


def catalogue_compile(c, suffix=''):
    """The Librarian's Catalogue and Compile of class C (§6.5 (4))."""
    return [('catalogue_' + c + suffix, ['click l %d %d' % menu_item('Catalogue'), 'quiet',
                                         'type ' + c, 'key enter', 'quiet',
                                         'type ' + c + '.esp', 'key enter', 'quiet']),
            ('compile_' + c + suffix, ['click l %d %d' % menu_item('Compile'), 'quiet',
                                       'type ' + c, 'key enter', 'quiet'])]


def t7_script():
    """T7 (TM-134 §6.6, Fig. 6-4), on the three files of the first
    session put on the disk (place()): the Librarian catalogues and
    compiles trigonometric_function and with_user_window, prints
    with_user_window (`Printed.`, Fig. 6-4's first line; which class is
    printed is OURS), catalogues and compiles hypocycloid_drawer; Pmacs
    visits hypocycloid_drawer.esp (C-x C-f), edits it into the process
    form of folio 66 (edit_keys) and saves it (C-x C-s, version 2); the
    Librarian catalogues and compiles hypocycloid_drawer again (so its
    text pane ends as Fig. 6-4's: `Printed.`, then the class catalogued
    and compiled twice); the debugger runs Fig. 6-4's three goals
    `:create(#hypocycloid_drawer,300,Cyc).`, `:create(#process,Proc).`,
    `:activate(Proc,Cyc).`; a click in the Hypocycloid window, the ratio
    6: the curve and `Any key(End=^Z)?` (Fig. 6-4); then control-Z: the
    window killed (operate/2's first clause, folio 66)."""
    (x1, y1), (x2, y2) = SWEEP7
    old, new = file_text('hypocycloid_drawer'), file_text(PROCESS)
    out = [('t7_system_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('t7_librarian', ['click l %d %d' % LIBRARIAN_ITEM, 'quiet'])]
    out += catalogue_compile(CLASSES[0], '_t7') + catalogue_compile(CLASSES[1], '_t7')
    out += [('t7_print', ['click l %d %d' % menu_item('Print'), 'quiet',
                          'type ' + CLASSES[1], 'key enter', 'quiet'])]
    out += catalogue_compile(CLASSES[2], '_t7')
    out += [('t7_pmacs', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                          'click l %d %d' % PMACS_ITEM, 'quiet',
                          'click l %d %d' % (x1, y1), 'quiet',
                          'moveto %d %d' % SWEEP7_MID, 'quiet',
                          'click l %d %d' % (x2, y2), 'quiet']),
            ('t7_find', ['ctrlkey x', 'ctrlkey f', 'type hypocycloid_drawer.esp', 'key enter', 'quiet']),
            ('t7_edited', edit_keys(old, new) + ['quiet']),
            ('t7_saved', ['ctrlkey x', 'ctrlkey s', 'quiet'])]
    # the Command pane selected again (a click on its title, OURS place:
    # Pmacs had the keyboard), then Catalogue and Compile
    cc = catalogue_compile(CLASSES[2], '_t7_process')
    cc[0] = (cc[0][0], ['click l %d %d' % COMMAND_TITLE, 'quiet'] + cc[0][1])
    out += cc
    out += [('t7_debugger', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                             'click l %d %d' % DEBUGGER_ITEM, 'quiet']),
            ('t7_create', ['type :create(#hypocycloid_drawer,300,Cyc).', 'key enter', 'quiet']),
            ('t7_process', ['type :create(#process,Proc).', 'key enter', 'quiet']),
            ('t7_activate', ['type :activate(Proc,Cyc).', 'key enter', 'quiet']),
            ('t7_ratio', ['click l %d %d' % CYCLOID_AT, 'quiet', 'type 6', 'key enter', 'quiet']),
            ('t7_end', ['ctrlkey z', 'quiet'])]
    return out


def script(typed=True, t5=True, me=False):
    """[(stage name, [script lines])] in order.  ME (T1/T6): from the
    typed login to shut down."""
    out = login_script() if me else []
    out += pmacs_script() if typed else []
    out += [('system_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
            ('librarian', ['click l %d %d' % LIBRARIAN_ITEM, 'quiet'])]
    for c in CLASSES:
        out += catalogue_compile(c)
    if t5:
        out += t5_script()
    if me:
        out += end_script()
    return out


def compile_lines(lines, t, pos):
    """Script lines -> (events, t, pos): simpos_live.compile_script's, and
    a `('text', LINE)` typed character by character as its `type` does
    (wininput.char_usage; shift down and up around a shifted key)."""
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
                for d, k in keys:
                    t += 1
                    out.append((t, 'K', [d, k]))
            continue
        ev, t, pos = SL.compile_script([ln], t, *((pos,) if pos else ()))
        out += ev
    return out, t, pos


def run(stages=None, typed=True, t5=True, t7=False, me=False):
    """Run the drive.  -> (session, stop, {stage: frame rows}).  STAGES
    (default all) stops after the named stage's last batch.  TYPED (the
    default) types the three files in Pmacs; False puts them on the disk
    (place(), the drive before P1).  T7: the second session instead
    (t7_script(), the files placed).  ME (T1/T6, 2026-12-10): booted to
    SIMPOS's login prompt, logged in as `me`, and ended by shut down."""
    import simpos_live as SL
    if t7:
        typed = False
    plan = t7_script() if t7 else script(typed, t5, me)
    events, t, pos = [], 0, None
    marks = []
    for name, lines in plan:
        ev, t, pos = compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
        if stages and name == stages:
            break
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None), typed_login=me)
    if not typed:
        for c in CLASSES:
            place(sess.m, c + '.esp', file_text(c))
    frames = {}
    pending = list(marks)
    state = {'i': 0}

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


def pmacs_echo(m):
    """The newest Pmacs window's echo line (pmacs_window's `echo`)."""
    w = m.get_slot(K.ClassRef('simpos##pmacs'), 'last')
    e = K.deref(m.get_slot(w, 'echo'))
    return FS.text_of(e.codes()) if isinstance(e, K.Str) else repr(e)


def history(m, pane):
    """The strings put in (and read from) the newest Librarian's PANE
    ('text': `<< Librarian Text >>`; 'sink': the held library_utility's
    output window, never shown), oldest first: a window's `history`
    (standard_io_window.esp), a `@ ` prompt and the line typed after it
    each one string."""
    L = m.get_slot(K.ClassRef('simpos##librarian'), 'last')
    w = m.get_slot(L, pane)
    items = []
    h = K.deref(m.get_slot(w, 'history'))
    while isinstance(h, K.Cons):
        items.append(K.deref(h.args[0]))
        h = K.deref(h.args[1])
    out, typed = [], []

    def flush():
        if typed:
            s = FS.text_of(typed)
            if out and out[-1].endswith('@ '):
                out[-1] += s
            else:
                out.append(s)
            del typed[:]
    for s in reversed(items):
        if isinstance(s, int):          # a key echoed by getl/2, RETURN ends it
            if s == 13:
                flush()
            else:
                typed.append(s)
            continue
        flush()
        out.append(FS.text_of(s.codes()) if isinstance(s, K.Str) else repr(s))
    flush()
    return out


def frame_sha(rows):
    return hashlib.sha256(b''.join(r.to_bytes(160, 'big') for r in rows)).hexdigest()


def png(rows, path):
    import windev
    import winfb
    fr = winfb.Frame()
    fr.rows = list(rows)
    with open(path, 'wb') as f:
        f.write(windev.png_bytes(fr))


def main(argv):
    out = argv[argv.index('--png') + 1] if '--png' in argv else None
    sess, stop, frames = run(typed='--placed' not in argv, t7='--t7' in argv, me='--me' in argv)
    print('stop', stop and (stop.cause, str(stop.detail)[:300]))
    for name, rows in frames.items():
        print(name, frame_sha(rows)[:16])
        # T7: the second session's own stages only (its Librarian steps
        # before the edit repeat the first session's)
        if out and '--me' in argv:
            # T1/T6: the new stages only (the rest are the first session's)
            if name.startswith(('login', 'kill', 'shut_down')):
                png(rows, os.path.join(out, 'tutorial_me_%s.png' % name))
        elif out and ('--t7' not in argv or name.startswith('t7_') or name.endswith('_t7_process')):
            png(rows, os.path.join(out, 'tutorial_%s.png' % name))
    for c in CLASSES:
        got = saved_files(sess.m, c + '.esp')
        same = [v for v, codes in got if codes == file_codes(file_text(c))]
        proc = [v for v, codes in got if codes == file_codes(file_text(PROCESS))]
        print('file', c, 'versions', [v for v, _c in got], 'equal to the text:', same,
              'to the process form:', proc)
    for pane in ('text', 'sink'):
        print('--', pane)
        for s in history(sess.m, pane):
            print('  ', s)
    cat = getattr(sess.m, 'catalogue', {})
    for cid, e in cat.items():
        print(cid, 'object' if e.get('object') else '-', 'compiled' if e.get('compiled') else '-',
              'refused %d' % len(e.get('refused') or ()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
