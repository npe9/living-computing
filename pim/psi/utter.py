#!/usr/bin/env python3
"""Utter, the Experimental Dialogue System with Pragmatics-based
Utterance Selection Mechanism (IFS No.48, `natural-lang/simpos/
utter.tar.Z`, ICOT 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/utter.py run [--upto STAGE] [--png DIR] [--report]
        USAGE's session: the debugger from the system menu,
        `:start(#tt_top_level).`, the situation file sit_go.txt, the
        initial utterance current_goal_and_plan (USAGE 1-4.2); prints
        where it stopped and the text of Utter's windows and of the
        debugger's (--report: as one JSON line, for psi/test_utter.py;
        --png DIR: a screen per stage)

Where it stops (psi/readme/utter.md): the first turn runs through
analysis, plan recognition, belief revision, planning and utterance
selection (`utterances=` `[inform(system,user,$node)]` in the dialogue
window); then :utter(#generator,..) stops in the held
tour##knowledge_evaluater evaluate_node_internal/2 @6f: blt 66
less_than on the threshold 4 and an unbound variable.  The cause is in
the held code: source/Tour/soc_IF.esp evaluate_node/3 does not pass its
Eval to evaluate_node_internal/2, whose `Eval > #fts_generator!
threshold` compares a fresh variable (the held template does the same,
@69-6f).  What the PSI's less_than does with an unbound operand is not
known here (TM-388 p.68's order of types puts an undefined variable
least, but for the comparison built-ins, PRINTED; for blt 66 that is
INFERENCE): an owner decision, psi/readme/utter.md.

The code run is ICOT's own compiled objects, not our compilation: the
four package template files PTF/qxt.ptf, fts.ptf, sancho2.ptf and
tour.ptf (HELD), loaded by psi/librarian.py as the Librarian's "Load
package template" / "LOAD ALL" loads them (INSTALL 2.3; here before
login, OURS, as psi/chal.py puts its classes in the library).  One
source file is compiled by psi/espc.py at run time, as on the PSI: the
held tour##tt_belief_manager catalogues source/Tour/tour_bel.esp (its
`:- dynamic` belief predicates) at every initialize, through the held
copy of SIMPOS's library_utility (psi/librarian_simpos.py).

The installation (INSTALL, HELD):
  2.1) the files under >sys>user>utter, the directory structure kept:
       here the text files under source/ (the .ptf files are loaded
       instead of copied);
  2.3) the package templates loaded (above);
  3)   the worlds "tour" and "sit" defined in login.com's define (the
       held INSTALL's example, after the held login.com's last define:
       OURS place), in this session's login.com only.
USAGE 1-3: the debugger from the system menu; its default package is set
to "tour" from its menu.  The debugger stand-in has no menu: the class
name `#tt_top_level` is found as the one loaded class of that name
(kl0.py lib_class_named; OURS).

Fonts: >sys>font>kanji_16.font is held nowhere; MENDELS's OURS substitute
(owner decision 2026-12-03), as psi/knov.py.

Third-party files: the archive (docs/nonlocal/ifs/natural-lang/simpos/
utter.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'natural-lang/simpos/utter.tar.Z'
PACKAGES = ('qxt', 'fts', 'sancho2', 'tour')     # PTF/package.dir's order (HELD)
UTTER = '>sys>user>utter'                       # INSTALL 2.1 (HELD)
DEFINE = ('"tour" := [">sys>user>utter>source>Tour"],\n'
          '        "sit" := [">sys>user>utter>source>sit"]')   # INSTALL 3 (HELD)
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
    return espc.esplex.decode(archive()[member])[0]


def source_files():
    """[(directory, name, text)] of INSTALL 2.1's text files in the two
    directories INSTALL 3's worlds name, source/Tour and source/sit (the
    other directories' files are source, which the loaded .ptf files
    stand for; OURS choice)"""
    out = []
    for n in sorted(archive()):
        if n.startswith(('source/Tour/', 'source/sit/')):
            d, name = n.rsplit('/', 1)
            # trailing NUL bytes are dropped (MEASURED: sit_1.txt is 28
            # bytes of text and 100 NULs, 128 in all; not every file is so
            # padded).  INFERENCE: padding added on the way off the PSI,
            # not file text: no reader in the code skips them
            out.append((UTTER + '>' + d.replace('/', '>'), name, text(n).rstrip('\x00')))
    return out


def login_com_text(held):
    """this session's login.com: INSTALL 3's define after the held last
    one (OURS place)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    assert held.count(last) == 1, 'login.com: the last define moved'
    return held.replace(last, last + ',\n        ' + DEFINE)


def install(m):
    """INSTALL 2-3 on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    m.lib.load_held(list(PACKAGES))
    for d, name, txt in source_files():
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    for name, held_font in mendels.SUBSTITUTE_FONTS:
        mendels.substitute_font(m, name, held_font)


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'debugger_item': (730, 589),    # the system menu's debugger
    'sit_go': (880, 381),           # tour_sit.esp's situation menu: sit_go.txt
    'dialogue': (500, 120),         # inside the dialogue window
    'goal_and_plan': (628, 244),    # the editor's menu: current_goal_and_plan
}


def script(upto=None):
    """[(stage, lines)] of the session (simpos_live script lines): USAGE
    1-3 (the debugger, `:start(#tt_top_level).`), 4.1 (sit_go.txt from
    the situation menu), 4.2 (a double click of the left button in the
    dialogue window, then current_goal_and_plan from the menu: USAGE "If
    you have specified sit_go.txt ... you might want to select
    current_goal_and_plan"), and RETURN to send it (OURS key: MAN.esp
    read/3 reads it with gett/2)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('debugger', ['click l %d %d' % POS['debugger_item'], 'quiet']),
           ('start', ['type :start(#tt_top_level).', 'key enter', 'quiet']),
           ('situation', ['click l %d %d' % POS['sit_go'], 'quiet']),
           # the first click selects the dialogue window (coordinator.esp:
           # a double click goes to the window already selected)
           ('select', ['click l %d %d' % POS['dialogue'], 'quiet']),
           ('menu_ll', ['click l %d %d' % POS['dialogue'], 'click l %d %d' % POS['dialogue'], 'quiet']),
           ('goal', ['click l %d %d' % POS['goal_and_plan'], 'quiet']),
           ('turn', ['key enter', 'quiet'])]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None):
    """Run the session (knov.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    import kl0 as K
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m)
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
    # the windows, held as they are made (OURS: nothing on the machine
    # lists a program's instances; knov.run's way)
    made, orig = {'pmacs': [], 'debugger': []}, K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##pmacs_window':
            made['pmacs'].append(inst)
        elif cid == 'simpos##debugger_window':
            made['debugger'].append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    # a stage the stop cut short: the screen as the session left it
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    sess.utter_windows = made
    return sess, stop, frames


def window_texts(sess):
    """(pmacs, debugger): the text of each pmacs_window run() recorded
    (its buffer, as knov.message_texts reads one), and of each
    debugger_window (its history, oldest first)"""
    import kl0 as K
    import knov
    m = sess.m
    made = getattr(sess, 'utter_windows', {'pmacs': [], 'debugger': []})
    pm = []
    for w in made['pmacs']:
        try:
            b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
        except Exception:
            continue
        if not isinstance(b, K.Instance):
            continue
        m.reset()
        v = K.Var()
        for _ in m.solve_send(b, 'contents', [v, b]):
            pm.append(knov.jis_text(K.resolve(v).codes()))
    db = []
    for w in made['debugger']:
        h, parts = K.deref(m.get_slot(w, 'history')), []
        while isinstance(h, K.Cons):
            e = K.deref(h.args[0])
            if isinstance(e, K.Str):
                parts.append(knov.jis_text(e.codes()))
            elif isinstance(e, int) and not isinstance(e, bool):
                parts.append(knov.jis_text([e]))     # a key echoed
            h = K.deref(h.args[1])
        db.append(''.join(reversed(parts)))
    return pm, db


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(upto)
        print('stop:', stop)
        where = sess.psi.where(12)
        pm, db = window_texts(sess)
        if '--report' in argv:
            # one line for psi/test_utter.py
            import json
            print('report: ' + json.dumps({'pmacs': pm, 'debugger': db, 'stages': list(frames),
                                           'where': where}, ensure_ascii=False))
            return 0
        for i, t in enumerate(pm):
            if t.strip():
                print('-- pmacs window %d --' % i)
                print(t)
        for i, t in enumerate(db):
            print('-- debugger window %d --' % i)
            print(t)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'utter_%d_%s.png' % (i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
