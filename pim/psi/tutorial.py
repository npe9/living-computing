#!/usr/bin/env python3
"""The TM-134 tutorial, scripted (recreation plan TA-L3, 2026-12-02).

TM-134 (ICOT, 1985) §6.5 walks a new user through one program: type the
three classes of Example 16 in the editor, save each in its file (§6.5
(3)), choose the Librarian on the system menu and Catalogue and Compile
each class (§6.5 (4), PDF p66), then run it from the debugger (§6.5 (5),
Fig. 6-3) or as a process (§6.6, Fig. 6-4).  This drive runs, from the
system after login, the steps up to Compile:

  files     the three files put in `me:` (the user's directory,
            >sys>user>pmpsi), as the editor would have saved them.  OURS
            stand-in for §6.5 (3): Pmacs, recreation plan T3/P1, is not
            made.  Each file's text is psi/tutorial/<class>.esp from its
            `class` line on (the lines above it are this project's notes);
  system_menu  the system menu (the right button twice);
  librarian the menu's `librarian` item: the Librarian's two windows;
  catalogue Catalogue: the class name and the file name typed in the
            `<< Librarian Text >>` pane, for each class in TM-134's order;
  compile   Compile: the class name, for each class.

The Librarian is psi/standin/librarian.esp (its labels there); the held
SIMPOS 6.1 library_utility it runs and the library's kl0 models are
psi/librarian_simpos.py.  psi/readme/librarian_program.md tells the
whole step; psi/test_tutorial.py pins it.

Use:
    python3 -I psi/tutorial.py [--png DIR]   # run it, print each stage,
                                             # write DIR/tutorial_*.png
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
LIBRARIAN_ITEM = (730, 637)        # its `librarian` item (login.com's order)


def file_text(name):
    """The text of psi/tutorial/NAME.esp from its `class` line on."""
    with open(os.path.join(TUTORIAL, name + '.esp'), encoding='utf-8') as f:
        lines = f.read().split('\n')
    i = next(k for k, ln in enumerate(lines) if ln.startswith('class '))
    return '\n'.join(lines[i:])


def place(m, name, text):
    """TEXT saved as me:NAME version 1, a binary_file of SIMPOS text codes
    (newline 0x000a), as the file system stand-in keeps files (OURS)."""
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, FS.ME, 0)
    f = K.make_instance(m, 'simpos##binary_file')
    codes = []
    for ln in text.split('\n'):
        codes += K._decode(ln) + [0x0a]
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', 2 * len(codes))
    m.set_slot(f, 'full_name', K.Str('%s>%s.1' % (FS.ME, name)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(codes)
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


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


def script():
    """[(stage name, [script lines])] in order."""
    out = [('system_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('librarian', ['click l %d %d' % LIBRARIAN_ITEM, 'quiet'])]
    for c in CLASSES:
        out.append(('catalogue_' + c, ['click l %d %d' % menu_item('Catalogue'), 'quiet',
                                       'type ' + c, 'key enter', 'quiet',
                                       'type ' + c + '.esp', 'key enter', 'quiet']))
        out.append(('compile_' + c, ['click l %d %d' % menu_item('Compile'), 'quiet',
                                     'type ' + c, 'key enter', 'quiet']))
    return out


def run(stages=None):
    """Run the drive.  -> (session, stop, {stage: frame rows}).  STAGES
    (default all) stops after the named stage's last batch."""
    import simpos_live as SL
    plan = script()
    events, t, pos = [], 0, None
    marks = []
    for name, lines in plan:
        ev, t, pos = SL.compile_script(lines, t, *((pos,) if pos else ()))
        events += ev
        marks.append((len(events), name))
        if stages and name == stages:
            break
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    for c in CLASSES:
        place(sess.m, c + '.esp', file_text(c))
    frames = {}
    it = iter(range(len(events)))
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            tt, typ, a = ev
            if typ == 'Q':
                return inp.quiet(tt)
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    del it
    stop = sess.run(next_batch)
    return sess, stop, frames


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
    sess, stop, frames = run()
    print('stop', stop and (stop.cause, str(stop.detail)[:300]))
    for name, rows in frames.items():
        print(name, frame_sha(rows)[:16])
        if out:
            png(rows, os.path.join(out, 'tutorial_%s.png' % name))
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
