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


# T5 (2026-12-03): the debugger's item, and a point inside the
# Hypocycloid window not covered by another (its window, made with no
# options, at (508, 335), 444 x 509 dots for the default radius 200: OURS
# places, MEASURED on the drawn frame)
DEBUGGER_ITEM = (730, 589)
HYPOCYCLOID_AT = (700, 800)


def t5_script():
    """TM-134 §6.5 (5), Fig. 6-3: the debugger, then the dialogue
    `:new(#hypocycloid_drawer,Object1).` and `:initiate(Object1).`
    (Fig. 6-3's form for the default radius 200: its Object2 lines), a
    click in the object's window (it takes the keyboard), the ratio 3."""
    return [('t5_debugger', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                             'click l %d %d' % DEBUGGER_ITEM, 'quiet']),
            ('t5_new', ['type :new(#hypocycloid_drawer,Object1).', 'key enter', 'quiet']),
            ('t5_initiate', ['type :initiate(Object1).', 'key enter', 'quiet']),
            ('t5_ratio', ['click l %d %d' % HYPOCYCLOID_AT, 'quiet', 'type 3', 'key enter', 'quiet'])]


def script(typed=True, t5=True):
    """[(stage name, [script lines])] in order."""
    out = pmacs_script() if typed else []
    out += [('system_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
            ('librarian', ['click l %d %d' % LIBRARIAN_ITEM, 'quiet'])]
    for c in CLASSES:
        out.append(('catalogue_' + c, ['click l %d %d' % menu_item('Catalogue'), 'quiet',
                                       'type ' + c, 'key enter', 'quiet',
                                       'type ' + c + '.esp', 'key enter', 'quiet']))
        out.append(('compile_' + c, ['click l %d %d' % menu_item('Compile'), 'quiet',
                                     'type ' + c, 'key enter', 'quiet']))
    if t5:
        out += t5_script()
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


def run(stages=None, typed=True, t5=True):
    """Run the drive.  -> (session, stop, {stage: frame rows}).  STAGES
    (default all) stops after the named stage's last batch.  TYPED (the
    default) types the three files in Pmacs; False puts them on the disk
    (place(), the drive before P1)."""
    import simpos_live as SL
    plan = script(typed, t5)
    events, t, pos = [], 0, None
    marks = []
    for name, lines in plan:
        ev, t, pos = compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
        if stages and name == stages:
            break
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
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
    sess, stop, frames = run(typed='--placed' not in argv)
    print('stop', stop and (stop.cause, str(stop.detail)[:300]))
    for name, rows in frames.items():
        print(name, frame_sha(rows)[:16])
        if out:
            png(rows, os.path.join(out, 'tutorial_%s.png' % name))
    for c in CLASSES:
        got = saved_files(sess.m, c + '.esp')
        same = [v for v, codes in got if codes == file_codes(file_text(c))]
        print('file', c, 'versions', [v for v, _c in got], 'equal to the text:', same)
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
