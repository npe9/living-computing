#!/usr/bin/env python3
"""CHAL (IFS No.15, ICOT 1992): the hierarchical constraint logic
programming language, an ESP application for SIMPOS alone
(docs/apps_plan.md §4 item 2), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/chal.py compile
        the fourteen files cont_inc.esp includes compiled by psi/espc.py
        into the package `chal` (INSTALL (2): "Load cont_inc.esp ...
        set_package ... chal ... catalogue_and_save"); the dropped and
        refused items listed (none since 2026-12-08)
    python3 -I psi/chal.py run [--png DIR]
        the README's session typed: the system menu's CHAL item (INSTALL
        (3)), then `['meeting.cal'].`, `meeting:meeting1.`,
        `meeting:meeting2.` and `halt.` in CHAL's window; prints the
        window's text and the comparison with the README's session

The route (all on the live path's stand-in SIMPOS, tools/simpos_live.py,
as psi/tutorial.py drives it):
  - INSTALL (2) catalogues cont_inc.esp into the package `chal`: here
    espc compiles the files it includes, in its order, unedited, and the
    classes are put in the machine's library before login (OURS: the
    Librarian's catalogue of a whole file is the tutorial's route, not
    re-run here);
  - INSTALL (3) adds `{"CHAL",chal##cal_sgtart}` to login.com's menu.
    `cal_sgtart` is a slip for `cal_start` (no class of that name is held;
    cal_start.esp defines `cal_start`, whose goal/1 starts `cal` in a
    process of the package chal): INFERENCE.  The item goes at the end of
    the menu's second column (OURS place; INSTALL names none) in this
    session's copy of login.com only;
  - meeting.cal (held) is put in me: as version 1 (psi/tutorial.py place,
    OURS); cal.init is not held, so load_init_file/1 finds none and the
    file menu's directory is the current one (file.esp create_menu/3).

Third-party files: the archive (docs/nonlocal/ifs/kbms-clp/simpos/
chal.tar.Z, IFS_MANIFEST.md) is read in memory only; nothing from it is
written to the repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

ARCHIVE = 'kbms-clp/simpos/chal.tar.Z'
PACKAGE = 'chal'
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
    import simpos_fs
    if simpos_fs.DISK is not None:
        # 2026-12-14 (psi/simpos_disk.py): the user's edit of the member
        # (me:src>chal>MEMBER saved in SIMPOS) over the held text
        import simpos_disk
        t = simpos_disk.edited_member_text('chal', member)
        if t is not None:
            return t
    return espc.esplex.decode(archive()[member])[0]


def include_order():
    """the files cont_inc.esp includes, in its order (HELD: cont_inc.esp
    `include("cal_start.esp"). ... include("menu.esp").`)"""
    return re.findall(r'^include\("([^"]+)"\)', text('cont_inc.esp'), re.M)


_COMPILED = None
_COMPILED_KEY = None     # the user's edits it was compiled from (simpos_disk.edits_key)


def compile_package():
    """The package `chal`: the included files compiled as one unit by
    espc.  -> (templates, report) with every item dropped by the parser
    and every predicate espc refuses (none expected)"""
    global _COMPILED, _COMPILED_KEY
    import simpos_disk
    key = simpos_disk.edits_key(PACKAGE)
    if _COMPILED is None or key != _COMPILED_KEY:
        import espc
        _COMPILED_KEY = key
        defs, dropped = [], []
        for name in include_order():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                dropped.append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in dropped):
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        refused = [(t.id, k, why, str(det)) for t in ts for k, why, det in t.refusals]
        _COMPILED = ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                             refused=refused)
    return _COMPILED


# -- the session -----------------------------------------------------------------

MENU_ITEM = ('{"CHAL",', 'chal##cal_start}')


def login_com_text(held):
    """this session's login.com: the held one with the CHAL item at the
    end of the menu's second column (module doc; OURS place)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + ' '.join(MENU_ITEM))


def file_entry(m, name):
    """the binary_file object of me:NAME (the first entry of that name)"""
    import kl0 as K
    import simpos_fs as FS
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, FS.ME, 0)
    t = K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        if K.deref(e.args[0]).text == name:
            return K.deref(e.args[1])
        t = K.deref(t.args[1])
    raise KeyError(name)


def set_text(m, f, txt):
    """the file F's contents replaced by TXT (SIMPOS text codes, newline
    0x000a, as psi/tutorial.py file_codes)"""
    import kl0 as K
    import tutorial
    codes = tutorial.file_codes(txt)
    s = K.Str('')
    s.set_codes(codes)
    m.set_slot(f, 'contents', s)
    m.set_slot(f, 'size', 2 * len(codes))


def prepare(m):
    """the CHAL classes in the library, the CHAL item in login.com,
    meeting.cal in me: (module doc)"""
    import simpos_fs as FS
    import tutorial
    ts, rep = compile_package()
    if rep['dropped'] or rep['failed'] or rep['refused']:
        raise SystemExit('chal: the package does not compile whole: %r' % (rep,))
    for t in ts:
        m.lib.add(t)
    f = file_entry(m, 'login.com')
    set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    tutorial.place(m, 'meeting.cal', text('meeting.cal').rstrip('\n'))


SYSTEM_MENU = (640, 560)
CHAL_ITEM = (976, 637)             # MEASURED on the drawn menu (--png)
CHAL_WINDOW = (270, 200)           # inside CHAL's window (--png), to select it (OURS)
SESSION = ["['meeting.cal'].", 'meeting:meeting1.', 'meeting:meeting2.', 'halt.']


def script():
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('chal', ['click l %d %d' % CHAL_ITEM, 'quiet', 'click l %d %d' % CHAL_WINDOW, 'quiet'])]
    for i, ln in enumerate(SESSION):
        out.append(('typed_%d' % i, [('text', ln), 'key enter', 'quiet']))
    return out


def run(stages=None):
    """Run the session (tutorial.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    plan = script()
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


def window_text(m):
    """the whole text of CHAL's window (its editor buffer's contents/2,
    standin/editor_text_buffer.esp), or None when there is no such window.
    Sends to the machine after the session (m.reset first)."""
    import kl0 as K
    import simpos_fs
    ws, t = [], K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while isinstance(t, K.Cons):
        w = K.deref(t.args[0])
        if isinstance(w, K.Instance) and w.cid == PACKAGE + '##cal_window':
            ws.append(w)
        t = K.deref(t.args[1])
    if not ws:
        return None
    b = K.deref(m.get_slot(K.deref(m.get_slot(ws[0], 'interpreter')), 'original_buffer'))
    m.reset()
    v = K.Var()
    for _ in m.solve_send(b, 'contents', [v, b]):
        return simpos_fs.text_of(K.resolve(v).codes())
    return None


def main(argv):
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        for x in rep['dropped']:
            print('dropped', x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    if argv and argv[0] == 'run':
        import tutorial
        stages = argv[argv.index('--stage') + 1] if '--stage' in argv else None
        sess, stop, frames = run(stages)
        print('stop:', stop)
        print(window_text(sess.m))
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for name, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'chal_%s.png' % name))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
