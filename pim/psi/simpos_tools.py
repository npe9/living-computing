#!/usr/bin/env python3
"""Drives of SIMPOS's tools rebuilt 2026-12-10 (OURS): the file
manipulator and the Librarian's user side (Execute, Save, Load, Classes,
Info), each started from the system menu on the live path's stand-in
SIMPOS (tools/simpos_live.py, as psi/tutorial.py and psi/chal.py drive
it).  The programs are psi/standin/file_manipulator.esp (+ file_type.esp)
and librarian.esp + librarian_commands.esp; their models
psi/tools_simpos.py; the page psi/readme/simpos_tools.md; the test
psi/test_simpos_files.py.  The spooler is not built.

    python3 -I psi/simpos_tools.py files [--png DIR]
    python3 -I psi/simpos_tools.py librarian [--png DIR]

The held package the Librarian drive catalogues and loads is CHAL (IFS
No.15, kbms-clp/simpos/chal.tar.Z, read in memory only; nothing from the
archive is written to the repository): its files are put in
`me:chal>` (OURS place) as the user would have copied them.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# -- the system menu (login.com's first column, rows MEASURED on the drawn
# menu: psi/tutorial.py's DEBUGGER_ITEM, PMACS_ITEM, LIBRARIAN_ITEM; one
# row 16 dots)
SYSTEM_MENU = (640, 560)
ITEM = {'debugger': (730, 589), 'pmacs': (730, 605), 'file': (730, 621),
        'librarian': (730, 637), 'shell': (730, 653), 'spooler': (730, 669),
        'pattern editor': (730, 685)}


def _library_without(name, then):
    from unittest import mock
    key = ('simpos##library', 'class', 'get_class_object', 3)
    model = K.SIMPOS_MODELS[key]

    def get_class_object(m):
        if (K.class_atom_name(K.deref(m.x[0])) or '').split('##')[-1] == name:
            return then(m)
        return model(m)
    return mock.patch.dict(K.SIMPOS_MODELS, {key: get_class_object})


def class_not_loaded(name):
    """a context in which #library knows no class simpos##NAME: get_class_
    object/3 fails (owner 2026-12-27), so the system-menu item that names it
    starts nothing.  For the tests, now that every item of the held
    login.com's first column has a program (2026-12-26; OURS)"""
    return _library_without(name, lambda m: m.fail())


def class_refused(name):
    """a context in which the item that names simpos##NAME is refused, as a
    program is that sends what is not stood in: for the tests of what the
    session does with a refusal (a class not loaded was one until
    2026-12-27; OURS)"""
    def then(m):
        raise K.Refusal('simpos', 'simpos##%s: refused for the test' % name)
    return _library_without(name, then)


def menu(item):
    return ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
            'click l %d %d' % ITEM[item], 'quiet']


# -- files put on the disk (OURS: tutorial.place's form, in any directory)

def directory(m, path, make=True):
    """the directory object at PATH, made (with its parents) when MAKE"""
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, path, 0)
    if d is not None or not make:
        return d
    parent, name = path.rsplit('>', 1)
    p = directory(m, parent)
    d = K.make_instance(m, 'simpos##directory')
    m.set_slot(d, 'name', K.Str(name))
    m.set_slot(d, 'full_name', K.Str(path))
    m.set_slot(d, 'entries', K.NIL)
    m.set_slot(d, 'parent', p)
    m.set_slot(p, 'entries', K.Cons(K.Vec([K.Str(name), d]), m.get_slot(p, 'entries')))
    return d


def place(m, dirpath, name, text, version=1):
    """TEXT saved as DIRPATH>NAME.VERSION (tutorial.place's form)"""
    import tutorial
    d = directory(m, dirpath)
    f = K.make_instance(m, 'simpos##binary_file')
    codes = tutorial.file_codes(text)
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', version)
    m.set_slot(f, 'size', 2 * len(codes))
    m.set_slot(f, 'full_name', K.Str('%s>%s.%d' % (dirpath, name, version)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(codes)
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
    return f


# -- the held package: CHAL

CHAL_DIR = FS.ME + '>chal'


def chal_files():
    """{name: text} of CHAL's ESP files (cont_inc.esp among them) and
    meeting.cal, read in memory (chal.text, espc's decoding); the control
    characters other than tab and newline (the NUL bytes padding the ends
    of file.esp, long.esp and pre.esp in the Unix copy, form feeds) are
    left out (OURS: a SIMPOS text file has no code for them here)"""
    import re
    import chal
    return {n: re.sub(r'[\x00-\x08\x0b-\x1f]', '', chal.text(n)).rstrip('\n')
            for n in chal.archive() if n.endswith(('.esp', '.slv')) or n == 'meeting.cal'}


# -- the run (tutorial.run's form)

def run(plan, prepare=None, stages=None, typed_login=False):
    """PLAN [(stage, [script lines])] run from boot; PREPARE(m) before;
    TYPED_LOGIN: from SIMPOS's login prompt (tutorial.login_script).
    -> (session, stop, {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos = [], 0, None
    marks = []
    for name, lines in plan:
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
        if stages and name == stages:
            break
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None), typed_login=typed_login)
    if prepare:
        prepare(sess.m)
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
    stop = sess.run(next_batch)
    return sess, stop, frames


def librarian_history(m):
    import tutorial
    return tutorial.history(m, 'text')


def pane_history(m, w):
    """the strings put in window W (a standard_io_window's `history`),
    oldest first, a line typed after a question (`... > `, `@ `) joined
    to it (tutorial.history's form)"""
    items = []
    h = K.deref(m.get_slot(w, 'history'))
    while isinstance(h, K.Cons):
        items.append(K.deref(h.args[0]))
        h = K.deref(h.args[1])
    out, typed = [], []

    def flush():
        if typed:
            s = FS.text_of(typed)
            if out and out[-1].endswith(('> ', '@ ')):
                out[-1] += s
            else:
                out.append(s)
            del typed[:]
    for s in reversed(items):
        if isinstance(s, int):
            if s == 13:
                flush()
            else:
                typed.append(s)
            continue
        flush()
        out.append(FS.text_of(s.codes()) if isinstance(s, K.Str) else repr(s))
    flush()
    return out


# a file in the home directory whose name is in capitals (OURS), as the
# printed listing's INSTLCGS.COM.1 (IPSJ 36239 p7): it sorts before the
# small letters
NOTE = ('NOTES.TXT', 'Files put here by psi/simpos_tools.py.')
HOME_ROWS = ['NOTES.TXT.1', 'boot.init.1', 'chal>', 'login.com.1', 'usercom.init.1']


def chal_placed(m):
    for n, t in chal_files().items():
        place(m, CHAL_DIR, n, t)
    place(m, FS.ME, *NOTE)


# -- the file manipulator drive (coordinates MEASURED on the drawn
# window: the first listing row, the path, at y 108, one row 16 dots;
# the pop-up opens at the mouse, its first item 28 dots below it)

ROW0 = 108
COMMANDS_X = {'home': 298, 'chal': 352}
COMMAND_ROW = {'abort': 0, 'parent': 1, 'refresh': 2, 'make': 3, 'purge': 4}
POPUP = ['delete', 'rename', 'copy', 'copy to fdd', 'append', 'describe', 'type',
         'dump', 'word count', 'pattern search', 'to whiteboard']


def chal_rows(extra=()):
    """the CHAL directory's rows, as listing/3 orders them"""
    names = ['%s.1' % n for n in list(chal_files()) + list(extra)]
    return sorted(names, key=lambda s: [ord(c) for c in s])


def row_click(label, rows, x=180):
    return 'click l %d %d' % (x, ROW0 + 16 * (1 + rows.index(label)))


def popup(label, rows, item, typed=None, x=180):
    y = ROW0 + 16 * (1 + rows.index(label))
    out = ['click l %d %d' % (x, y), 'quiet', 'click l 270 %d' % (y + 28 + 16 * POPUP.index(item)), 'quiet']
    if typed is not None:
        out += [('text', typed), 'key enter', 'quiet']
    return out


def command(word, where='chal', typed=None):
    out = ['click l %d %d' % (COMMANDS_X[where], ROW0 + 16 * COMMAND_ROW[word]), 'quiet']
    if typed is not None:
        out += [('text', typed), 'key enter', 'quiet']
    return out


def files_plan():
    """[(stage, script lines)] of the file manipulator drive"""
    rows = chal_rows()
    with2 = chal_rows(['meet2.cal'])
    with3 = chal_rows(['meet3.cal'])
    return [
        ('1_open', menu('file')),
        ('2_chal', [row_click('chal>', HOME_ROWS, 155), 'quiet']),
        ('3_popup', [row_click('meeting.cal.1', rows), 'quiet']),
        ('4_describe', ['click l 270 %d' % (ROW0 + 16 * (1 + rows.index('meeting.cal.1')) + 28 + 16 * 5), 'quiet']),
        ('5_word_count', popup('meeting.cal.1', rows, 'word count')),
        ('6_copy', popup('meeting.cal.1', rows, 'copy', 'meet2.cal')),
        ('7_rename', popup('meet2.cal.1', with2, 'rename', 'meet3.cal')),
        ('8_delete', popup('meet3.cal.1', with3, 'delete', 'yes')),
        ('9_dump', popup('meeting.cal.1', rows, 'dump')),
        # 2026-12-14: the file's pathname written to the whiteboard
        ('9w_to_whiteboard', popup('meeting.cal.1', rows, 'to whiteboard')),
        ('10_parent', command('parent')),
        # type shows our own NOTES.TXT (not a held file: the screenshot
        # is committed)
        ('11_type', popup('NOTES.TXT.1', HOME_ROWS, 'type', x=155)),
        ('12_make', ['click l 150 88', 'quiet'] + command('make', 'home', 'work')),
        ('13_abort', command('abort', 'home')),
    ]


def files_drive(stages=None):
    """the file manipulator drive -> (session, stop, frames)"""
    return run(files_plan(), chal_placed, stages)


# -- the Librarian drive: CHAL catalogued, saved and loaded through the
# Command pane (librarian.md §5)

EXECUTE_LINE = '[make_package(chal,simpos),use_package(chal),fxd("me:chal>cont_inc.esp")].'


def librarian_plan():
    import tutorial

    def cmd(name, typed=None):
        out = ['click l %d %d' % tutorial.COMMAND_TITLE, 'quiet',
               'click l %d %d' % tutorial.menu_item(name), 'quiet']
        if typed is not None:
            out += [('text', typed), 'key enter', 'quiet']
        return out
    return [
        ('1_open', menu('librarian')),
        ('2_execute', cmd('Execute', EXECUTE_LINE)),
        ('3_save', cmd('Save', 'chal##cal_start')),
        ('4_load', cmd('Load', 'chal##cal_start')),
        ('5_classes', cmd('Classes')),
        ('6_info', cmd('Info')),
        # 2026-12-13: Check, Uncompile, Delete and Predicates (librarian.md
        # §5.5; standin/librarian_commands.esp)
        ('7_compile', cmd('Compile', 'chal##cal_start')),
        ('8_check', cmd('Check', 'chal##cal_start')),
        ('9_uncompile', cmd('Uncompile', 'chal##cal_start')),
        ('10_check', cmd('Check', 'chal##cal_start')),
        ('11_predicates', cmd('Predicates', 'chal##cal_start')),
        ('12_delete', cmd('Delete', 'chal##solver_menu')),
        ('13_check', cmd('Check', 'chal##solver_menu')),
        ('14_classes', cmd('Classes')),
    ]


def librarian_drive(stages=None):
    return run(librarian_plan(), chal_placed, stages)


def main(argv):
    import tutorial
    if not argv or argv[0] not in ('files', 'librarian'):
        print(__doc__)
        return 2
    out = argv[argv.index('--png') + 1] if '--png' in argv else None
    sess, stop, frames = (files_drive if argv[0] == 'files' else librarian_drive)()
    print('stop:', stop)
    m = sess.m
    if argv[0] == 'files':
        lines = pane_history(m, m.get_slot(m.get_slot(K.ClassRef('simpos##file_manipulator'), 'last'), 'text'))
    else:
        lines = librarian_history(m)
    for line in lines:
        print('|', line)
    if out:
        os.makedirs(out, exist_ok=True)
        app = 'simpos_files' if argv[0] == 'files' else 'simpos_librarian'
        for k, rows in frames.items():
            tutorial.png(rows, os.path.join(out, '%s_%s.png' % (app, k)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
