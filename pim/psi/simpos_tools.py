#!/usr/bin/env python3
"""Drives of SIMPOS's tools rebuilt 2026-12-10 (OURS): the file
manipulator, the Librarian's user side (Execute, Load, Save, Classes,
Info) and the spooler manipulator, each started from the system menu on
the live path's stand-in SIMPOS (tools/simpos_live.py, as psi/tutorial.py
and psi/chal.py drive it).  The programs are psi/standin/
file_manipulator.esp, librarian.esp + librarian_commands.esp,
spooler_manipulator.esp; their models psi/tools_simpos.py; the page
psi/readme/simpos_tools.md.

    python3 -I psi/simpos_tools.py files [--png DIR]
    python3 -I psi/simpos_tools.py librarian [--png DIR]
    python3 -I psi/simpos_tools.py spooler [--png DIR]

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
        'librarian': (730, 637), 'shell': (730, 653), 'spooler': (730, 669)}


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

def run(plan, prepare=None, stages=None):
    """PLAN [(stage, [script lines])] run from boot; PREPARE(m) before.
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
    sess = SL.Session(SL.Screen(None))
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


def main(argv):
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
