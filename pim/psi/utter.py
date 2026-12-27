#!/usr/bin/env python3
"""Utter, the Experimental Dialogue System with Pragmatics-based
Utterance Selection Mechanism (IFS No.48, `natural-lang/simpos/
utter.tar.Z`, ICOT 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/utter.py run [--route ROUTE] [--upto STAGE] [--png DIR] [--report]
        USAGE's session: the debugger from the system menu,
        `:start(#tt_top_level).`, the situation file sit_go.txt, the
        initial utterance current_goal_and_plan (USAGE 1-4.2); prints
        where it stopped and the text of Utter's windows and of the
        debugger's (--report: as one JSON line, for psi/test_utter.py;
        --png DIR: a screen per stage; on --route repair only the
        turn's screen, utter_5_repair_turn.png)
        ROUTE (ROUTES below): held (the default: the held templates as
        held), repair (OURS, owner decision (b) 2026-12-10: the held
        slip repaired, Eval passed on; see repair_source()), control
        (the held source of knowledge_evaluater compiled by espc with
        no change: the check that espc's class behaves as the held one
        on this session, psi/test_utter.py)

Where it stops (psi/readme/utter.md): the first turn runs through
analysis, plan recognition, belief revision, planning and utterance
selection (`utterances=` `[inform(system,user,$node)]` in the dialogue
window); then :utter(#generator,..) runs the surface generator.  The
held tour##knowledge_evaluater evaluate_node_internal/2 @6f compares the
threshold 4 with an unbound variable (the held slip: source/Tour/
soc_IF.esp evaluate_node/3 does not pass its Eval on); blt 66 takes the
variable as the less (TM-388 pp.67-68, PRINTED; kl0.Machine.
_unbound_least), so the generator's input is empty, and it stops in the
held fts##estimate @274: sort_est_vector/2 reads element 0 of the empty
estimate vector (`vector_element index 0 of 0`).

The opt-in route `--route repair` (owner decision (b), 2026-12-10,
psi/readme/utter.md "Decision (b): the repair route"): the class
tour##knowledge_evaluater is compiled by psi/espc.py from its held
source (soc_IF.esp) with evaluate_node/3 passing Eval on to
evaluate_node_internal/3 (OURS repair; that the authors meant it is
INFERENCE), and replaces the held template.  So on that route the whole
class is espc's code, not ICOT's (OURS); every other class is still the
held one.  It runs past fts##estimate, writes fts's sentence structures
for four nodes, passes KL0 row blt e5 (fts##cts @4da, CTS.esp:196
`list(Value)`; a row since the F6 sixth milestone), runs fts's traces to
set_connect_mode 11, and stops in fts##estimate @359: blt f4
if_less_than on a float 5 (kl0.py's if_less_than takes integers only).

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

Fonts: >sys>font>kanji_16.font is psi/kanji_font.py's 16-dot JIS font
(held grape_16 glyphs, Shinonome for level 2; 2026-12-09), installed by
mendels.install_fonts, as psi/knov.py; kanji_28.font, not held, entered
for kanji_16.font's file (OURS-SUBSTITUTE, 2026-12-11, as psi/gog_esp.py).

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


def install(m, route='held'):
    """INSTALL 2-3 on machine M; on ROUTE repair or control, the class
    knowledge_evaluater recompiled (recompile_evaluater)"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    m.lib.load_held(list(PACKAGES))
    if route in ('repair', 'control'):
        recompile_evaluater(m.lib, route == 'repair')
    for d, name, txt in source_files():
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    # kanji_28 (tour s_drive.esp:27-28, sancho_driver's response window) is
    # not held: the kanji_16 file entered under its name (OURS-SUBSTITUTE,
    # owner 2026-12-11 "do recommended", as psi/gog_esp.py, icotext.py, sum.py)
    mendels.substitute_font(m, 'kanji_28.font', 'kanji_16.font')


# ------------------------------------------------- the repair route (decision b)
ROUTES = ('held', 'repair', 'control')
EVALUATER = 'tour##knowledge_evaluater'
# soc_IF.esp:113, 115 and 122 (HELD): evaluate_node/3's call and the two
# clause heads of evaluate_node_internal/2.  The repair (OURS) adds Eval
# to all three, so the call passes evaluate_knowledge/2's result on and
# clause 1's `Eval > #fts_generator!threshold` compares it (the held
# code compares a new variable: psi/readme/utter.md FINDING).
SLIP = 'evaluate_node_internal(Node,AvoidConn)'
REPAIRED = 'evaluate_node_internal(Node,AvoidConn,Eval)'


def evaluater_source():
    """the held text of class knowledge_evaluater (soc_IF.esp:103-..,
    up to its `end.`), read in memory"""
    t = text('source/Tour/soc_IF.esp')
    a = t.index('class knowledge_evaluater has')
    return t[a:t.index('\nend.', a) + len('\nend.')]


def repair_source(src):
    """SRC with the slip repaired (OURS): Eval added at the three sites"""
    assert src.count(SLIP) == 3, 'soc_IF.esp: the slip moved (%d sites)' % src.count(SLIP)
    return src.replace(SLIP, REPAIRED)


def recompile_evaluater(lib, repair=True):
    """Replace the held template of knowledge_evaluater by espc's
    compilation of its held source, repaired (REPAIR, the repair route:
    OURS) or as held (the control route).  The other packages' classes
    it names (#fts_generator, #inf_graph) are resolved to the loaded
    tour classes."""
    import espc
    src = evaluater_source()
    if repair:
        src = repair_source(src)
    known = {cid.split('##', 1)[1]: cid for cid in lib.templates if cid.startswith('tour##')}
    ts, failed = espc.compile_text(src, 'tour', known, path='soc_IF.esp knowledge_evaluater')
    assert not failed and len(ts) == 1 and not ts[0].refusals, (failed, [t.refusals for t in ts])
    assert ts[0].id == EVALUATER, ts[0].id
    del lib.templates[EVALUATER]
    lib.packages['tour']['classes'].remove(EVALUATER)
    lib.add(ts[0])
    return ts[0]


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'debugger_item': (730, 589),    # the system menu's debugger
    'sit_go': (880, 381),           # tour_sit.esp's situation menu: sit_go.txt
    'dialogue': (500, 120),         # inside the dialogue window
    'goal_and_plan': (628, 261),    # the editor's menu: current_goal_and_plan
    'sorede': (686, 241),           # the same menu, opened at (500, 120): それで
    'halt': (686, 277),             # the same menu, its eighth row: halt (USAGE 4.4)
}
# 2026-12-12 (the font sweep): the menus drawn in the fonts Utter gives
# them (MAN.esp:320-321 #tt_window_manager!font, kanji_16; tour_sit.esp:41
# the label font only): the editor's menu's rows 18 dots from 144, so
# current_goal_and_plan is the seventh, 252-270 (was 244, 16-dot rows);
# sit_go.txt still at 381 (the situation menu's items stay test_11).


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
           ('turn', ['key enter', 'quiet']),
           # USAGE 4.3, the next turn: "Click twice the left button of the
           # mouse and select an appropreate item from the menu" (the
           # double click; the item is the step after, F6 eleventh)
           ('menu_2', ['click l %d %d' % POS['dialogue'], 'click l %d %d' % POS['dialogue'], 'quiet']),
           # the window clean-up milestone (2026-12-13): menu_2's first
           # click selected (raised) the dialogue window, so its double
           # click is the one that opens the editor's menu, as select and
           # menu_ll did for the first turn
           ('menu_ll_2', ['click l %d %d' % POS['dialogue'], 'click l %d %d' % POS['dialogue'], 'quiet']),
           # USAGE 4.3: "それで" after a statement (the system's turn was
           # a statement), then RETURN as for the first turn
           ('item_2', ['click l %d %d' % POS['sorede'], 'quiet']),
           ('turn_2', ['key enter', 'quiet']),
           # USAGE 4.4, "Quiting the System": "Click twice the left button
           # of the mouse and select "halt" from the menu", then RETURN as
           # for the turns before (OURS key)
           ('menu_3', ['click l %d %d' % POS['dialogue'], 'click l %d %d' % POS['dialogue'], 'quiet']),
           ('halt', ['click l %d %d' % POS['halt'], 'quiet']),
           ('turn_3', ['key enter', 'quiet'])]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='held'):
    """Run the session (knov.run's form) on ROUTE (ROUTES).  -> (session,
    stop, {stage: frame rows})"""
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
    install(sess.m, route)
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
        elif cid in ('simpos##debugger_window', 'simpos##debugger_listener_window'):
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
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'held'
        if route not in ROUTES:
            print('route: one of %s' % ', '.join(ROUTES))
            return 2
        sess, stop, frames = run(upto, route)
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
            if route == 'repair':
                # the turn's screen only (the stages before it are the
                # held route's, utter_1..4)
                tutorial.png(frames['turn'], os.path.join(out, 'utter_5_repair_turn.png'))
                # the next turn's menu (USAGE 4.3), since the window clean-up
                # milestone (2026-12-13): the save-under rule let it open
                for i, name in enumerate(('menu_2', 'menu_ll_2', 'item_2', 'turn_2',
                                                   'menu_3', 'halt', 'turn_3'), 6):
                    if name in frames:
                        tutorial.png(frames[name], os.path.join(out, 'utter_%d_%s.png' % (i, name)))
            else:
                for i, (name, rows) in enumerate(frames.items()):
                    tutorial.png(rows, os.path.join(out, 'utter_%d_%s.png' % (i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
