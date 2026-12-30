#!/usr/bin/env python3
"""Summarizing Support System COGITO (IFS No.45, `natural-lang/simpos/
sum.tar.Z`, ICOT 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/sum.py compile
        the archive's *.v32 then *.wkm files compiled by psi/espc.py into
        the package cogito_v32 (INSTALL 2 (2), (3)); the dropped, failed,
        refused and replaced items listed
    python3 -I psi/sum.py run [--session S] [--route R] [--upto STAGE]
                              [--png DIR] [--report]
        one of MAN.j's sessions (SESSIONS below), each started from the
        debugger with the line MAN.j gives for it: `extract` and `analyse`
        the Summarizing Program's two sittings (MAN.j 1 (2) example of
        operation), `edit` the Man-machine Interface (MAN.j 2), `wkm` the
        World Knowledge Editor (MAN.j 3); prints where it stopped
        (--report: one JSON line, for psi/test_sum.py; --png DIR: a screen
        per stage).  --route con: the .con files (ROUTES, open decision 1).
        Page psi/readme/sum.md.

The installation (INSTALL 2, HELD):
  (2) "Set package to cogito_v32. Catalogue *.V32. If error message is
      displayed, skip that class." and (3) the same for *.wkm: here espc
      compiles them into cogito_v32 and the classes are put in the
      machine's library before login (OURS, as psi/knov.py).  Catalogue
      order: *.v32 in directory (name) order, then *.wkm (INSTALL's order;
      within a step, name order is OURS).  A class defined twice keeps the
      later catalogued (INFERENCE, as psi/disc.py): inherit (inherit.v32,
      run.v32: run.v32's as_program `inherit`), dummy (dummy.v32,
      dummy.wkm), neither on a route run here; focus_pro is kept from
      focus_pro.v32 (KEEP below).
  The programs are started as MAN.j says, "デバッガから次のように入力する"
      (MAN 1 (1), 2 (1), 3 (1)): the system menu's debugger, the line
      typed (COMMANDS below).  INSTALL's Remark (the classes
      #run_text_analyzer, #run_you_edit, #run_wkm put in the system menu)
      is the other way; not used (run_text_analyzer's goal/1 is the first
      send of MAN's line alone, without :eval).
  The sample texts (src/*.mea, *.org: "text name".mea and .org, MAN
      Appendix 1) are put in me: (OURS place: inp.v32 opens the text name
      with no directory).

Fonts: >sys>font>kanji_16.font as psi/knov.py has it; kanji_28.font, not
held, entered for kanji_16.font's file (as psi/gog_esp.py, OURS).

Third-party files: the archive (docs/nonlocal/ifs/natural-lang/simpos/
sum.tar.Z) is read in memory only; nothing from it is written to the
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

ARCHIVE = 'natural-lang/simpos/sum.tar.Z'
PACKAGE = 'cogito_v32'                          # INSTALL 2 (2)(a) (HELD)
# the lines MAN.j types in the debugger (HELD), each ended by `.` (the
# debugger's; MAN 2 (1)'s ends `!;`, typed `.`: OURS)
COMMANDS = {
    'analyzer': ':text_analyzer(#cogito_v32##text_analyzer),:eval(#cogito_v32##eval).',   # MAN 1 (1)
    'editor': (':you_window_make(#cogito_v32##youyaku_edit),:you_edit(#cogito_v32##youyaku_edit),'
               ':you_end(#cogito_v32##youyaku_edit).'),                                    # MAN 2 (1)
    'wkm': ':new(#main,Obj),:summary(Obj,wk,100,0),:kill_window(Obj),:backup(#backup_wk).',  # MAN 3 (1)
}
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


def sources():
    """[member] in catalogue order: *.v32, then *.wkm (INSTALL 2 (2), (3))"""
    names = sorted(archive())
    return [n for n in names if n.endswith('.v32')] + [n for n in names if n.endswith('.wkm')]


# A class defined in several files that is kept from a named file, not
# the last catalogued: focus_pro (OURS choice, INFERENCE).  comp_pro.v32
# and if_pro.v32 are focus_pro.v32 with #wk replaced by #hitachi_wk and
# #if1000_wk (diff: those names and the version line only), the world
# knowledge of the COMPUTER and IF1000 samples, which the archive does not
# hold; wk.v32 holds the GOLF sample's (is_a(root,ゴルフ大会), :269).  So
# the variants are per text and focus_pro.v32's is the one for GOLF.
KEEP = {'focus_pro': 'src/focus_pro.v32'}

_COMPILED = None


# classes the archive does not hold, rebuilt (sum_esp/*.esp, each labelled;
# 2026-12-27): the windows of the Man-machine Interface, MAN.j 2
REBUILT = os.path.join(HERE, 'sum_esp')


def rebuilt():
    """[(file, its definitions)]"""
    import espc
    out = []
    for f in sorted(os.listdir(REBUILT)):
        if f.endswith('.esp'):
            with open(os.path.join(REBUILT, f), 'rb') as fh:
                d, nerr = espc.parse_text(espc.esplex.decode(fh.read())[0], f)
            assert not nerr and not espc.source_refusals(d, f), f
            out.append((f, d))
    return out


def compile_package():
    """-> (templates, report): the package's classes; a class defined twice
    keeps its later file's definition (see the head)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[])
        defs, files = [], []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            files += [name] * len(d)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        for f, d in rebuilt():
            files += [f] * len(d)
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append(d['name'])
                if KEEP.get(d['name'], files[i]) == files[i]:
                    last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'] = {c: str(e) for c, e in failed.items()}
        rep['refused'] = [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


SAMPLES = ('COMPUTER', 'CRAY', 'GOLF', 'IF1000')     # src/*.mea, *.org (HELD)
TEXT = 'GOLF'                                       # the sample run (OURS choice)
# The `con` route (open decision 1, psi/readme/sum.md): inp.v32 init/3
# opens "text name".con beside the .mea (`:create(#standard_input_file,
# F2, FileName2)`, then read_clause/1 asserts its clauses); MAN.j 1 (2)
# step (i) has the user save #dynamic's asserted predicates there after an
# analysis, and the archive holds none.  With no .con, init/3 fails inside
# its repeat and asks "TextName>" again (the default route's stop).  The
# con route puts "text name".con beside each sample holding the one clause
# `textname("NAME").` (OURS: the predicate init/3 itself asserts for the
# text, so a save right after the load would hold it; read_clause/1 needs
# a clause: on an empty file gett/2 fails, `:error(#error,"input file
# error")` is shown and the repeat reads again, for ever -- observed with
# an empty .con, 2026-12-10)
ROUTES = ('held', 'con')


def con_text(name):
    """the con route's NAME.con (ROUTES above; OURS)"""
    return 'textname("%s").' % name


# INSTALL's Remark (HELD): "If run.sum is already catalogued and the user
# registers following classes to system menu, user can start programs by
# system menu. #run_text_analyzer: Summarizing Program".  The item
# `{"Summarizing",cogito_v32##run_text_analyzer}` (label OURS) at the end of
# the menu's second column (OURS place, as psi/knov.py), in this session's
# login.com only; the `show` session starts the program so (no debugger
# window on the screen: see SESSIONS).
MENU_ITEM = '{"Summarizing",cogito_v32##run_text_analyzer}'


def login_com_text(held):
    """this session's login.com: MENU_ITEM after the second column's last"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m, route='held'):
    """INSTALL 2 on machine M (the head); ROUTE 'con' adds the .con files
    (ROUTES above)"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if rep['failed']:
        raise SystemExit('sum: classes fail to compile: %r' % (rep['failed'],))
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    import espc
    import kl0 as K
    st = K.dynamic_store(m.lib)
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
        # 2026-12-26 (the World Knowledge Editor): a class's dynamic
        # predicates start with their source clauses, as a catalogued
        # class's do (librarian_simpos reset_dynamic, espc DYNAMIC_SOURCE;
        # INFERENCE there).  Without it class wk (wk.v32:28-35 `:- dynamic`,
        # its 260 rel/is_a/... facts from :38) answered no is_a(root, X),
        # and main.wkm root_surch/1 asserted is_a(root,icot) in their place
        for p in t.locals:
            if p.name.endswith(espc.DYNAMIC_SOURCE):
                st[(t.id, p.name[:-len(espc.DYNAMIC_SOURCE)], p.arity)] = [('code', p.offset)]
    for name in SAMPLES:
        for ext in ('mea', 'org'):
            txtstrct.put_file(m, FS.ME, '%s.%s' % (name, ext),
                              text('src/%s.%s' % (name, ext)).rstrip('\x00'))
        if route == 'con':
            txtstrct.put_file(m, FS.ME, '%s.con' % name, con_text(name))
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    mendels.substitute_font(m, 'kanji_28.font', 'kanji_16.font')


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'debugger': (730, 589),     # the system menu's debugger (psi/tutorial.py's)
    'summarizing': (976, 636),  # MENU_ITEM
    # top_menu.v32 make_menu/1's items, at (100,100) (the drawn menu)
    'load': (200, 150), 'analysis': (200, 168), 'unknown': (200, 186), 'unregistered': (200, 204),
    'end': (170, 258),
    'show_meaning': (510, 150), 'show_anaphora': (510, 168), 'show_frames': (510, 186),
    'show_coherence': (510, 204),
    # the World Knowledge Editor's command window (main_win.wkm:44-58, its
    # last item 終, the drawn sum_wkm_3_wkm.png)
    'wkm_end': (418, 174),
}
# the display windows' prompt (windows.v32 menu/1: "リターン:終了,l:一覧,
# 番号:表示 >"): l lists, a number shows one, RETURN alone ends
TYPED = {'list': 'l', 'one': '0', 'leave': ''}


def item(name):
    return ['click l %d %d' % POS[name], 'quiet']


# MAN.j 1 (2)'s example of operation is two sittings of the program with
# the registration between them (HELD): (a)-(d) start, 中間言語のロード with
# the text name, 未知語の抽出 and 世界知識未登録語の抽出, end; (e) register
# the words (dict1, dict2 as ESP; the world knowledge by the World
# Knowledge Management Program); (f)-(j) start again, 中間言語のロード,
# テキスト解析 (the analysis and the importance evaluation), save #dynamic's
# predicates to "text name".con, end.  `extract` and `analyse` are the two
# sittings; (e) is not needed for the held samples (their dictionaries are
# in the archive: golf_dict1.v32, ...) and (i) is not a menu item.  After
# 7.終了 the debugger line goes on to :eval(#cogito_v32##eval), the
# importance evaluation.  `show` is the analysis again, started from the
# system menu (INSTALL's Remark, MENU_ITEM), then 3.フレームの表示 (MAN 1 (2)
# "フレームの表示 格フレームを表示する"): the frames listed, frame 0 shown
# (OURS choice of item and frame).  It is not run from the debugger: the
# frame window (1600 x 1120 at (0,0), text_anal.v32 make_windows/0) over
# the debugger's windows and the status band needs a save area larger than
# winfb's 65,536 words (bitmap_display save/7: winfb status 4, BADSAVE;
# observed 2026-12-10).  `edit` and `wkm`: MAN 2 and 3 started.
SESSIONS = {
    'extract': ['menu', 'debugger', 'analyzer', 'load', 'textname', 'unknown', 'unregistered', 'end'],
    'analyse': ['menu', 'debugger', 'analyzer', 'load', 'textname', 'analysis', 'end'],
    # 2026-12-28: the load, then :eval with no new analysis, for the samples
    # whose .mea holds an analysis and its evaluation already (saved_eval)
    'evaluate': ['menu', 'debugger', 'analyzer', 'load', 'textname', 'end'],
    'show': ['menu', 'summarizing', 'load', 'textname', 'analysis',
             'show_frames', 'frames_list', 'frames_one', 'frames_leave', 'end'],
    # MAN 2 (2)'s example of operation (操作例), whole, 2026-12-27: the text
    # named; 解析 and 評価 (they run the Summarizing Program from here);
    # 要約箇所表示, `enter` in the text window; the borderline raised to 4;
    # 印刷; 切り替え, the extract printed; 切り替え and 終了.  (In the
    # extract's menu 終了 works as its first command only: end_youyaku2/1,
    # you_edit.v32:1485-1488, keeps its later answers to itself, a slip of
    # the held code.  MAN's example goes back first.)
    'edit': ['menu', 'debugger', 'editor', 'edit_name', 'edit_analysis', 'edit_eval', 'edit_mark', 'edit_enter',
             'edit_border', 'edit_four', 'edit_enter2', 'edit_print', 'edit_swap', 'edit_print2', 'edit_back',
             'edit_end'],
    # MAN 3 (3) "Select "End"": 終 (MAN.j 「終」を選ぶ); MAN 3 (2) names no
    # particular item to operate, so none is chosen before it
    'wkm': ['menu', 'debugger', 'wkm', 'wkm_end'],
}


# the editor's menus (sum_esp/windows_of_the_editor.esp), a stage each.  A
# menu that is not the selected window takes a click to be selected first.
# `enter` is the PSI's key#enter, the keypad's (you_edit.v32:2412)
EDIT = {
    'edit_name': [('text', TEXT), 'key enter', 'quiet'],
    'edit_analysis': ['click l 963 135', 'quiet'] * 2,
    'edit_eval': ['click l 1054 135', 'quiet'] * 2,
    'edit_mark': ['click l 840 89', 'quiet'] * 2,
    'edit_enter': ['click l 400 500', 'quiet', 'key kpenter', 'quiet'],
    'edit_border': ['click l 876 200', 'quiet'] * 2,
    'edit_four': [('text', '4'), 'key enter', 'quiet'],
    'edit_enter2': ['click l 400 500', 'quiet', 'key kpenter', 'quiet'],
    'edit_print': ['click l 963 89', 'quiet'] * 2 + ['quiet', 'quiet'],
    'edit_swap': ['click l 1054 89', 'quiet'],
    'edit_print2': ['click l 560 112', 'quiet', 'quiet', 'quiet'],
    'edit_back': ['click l 695 112', 'quiet'],
    'edit_end': ['click l 1142 89', 'quiet'],
}


def stage_lines(name, sample=None):
    if name in EDIT:
        return EDIT[name]
    if '_' in name and name.split('_', 1)[1] in TYPED:
        return [('text', TYPED[name.split('_', 1)[1]]), 'key enter', 'quiet']
    if name == 'menu':
        return ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']
    if name in COMMANDS:
        return [('text', COMMANDS[name]), 'key enter', 'quiet']
    if name == 'textname':
        return [('text', sample or TEXT), 'key enter', 'quiet']
    return item(name)


def script(upto=None, session='analyse', sample=None):
    """[(stage, lines)] of SESSION (simpos_live script lines)"""
    out = [(n, stage_lines(n, sample)) for n in SESSIONS[session]]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


# ACKS: error.v32 error/2 (and warning/2, unless 6.未知語・世界知識未登録語の
# 無視 asserted no_warning) writes its message in the <<エラー> window, then
# ">" and waits for a line (`:getl(W,_)`); MAN.j 1 (2)'s 5./6. items show
# or hide these at execution.  The run types RETURN to each (OURS: the
# operator's answer; MAN names none) and keeps the messages, at most
# MAX_ACKS.
MAX_ACKS = 200


def waiting_in_error(sess):
    """the process waits in error.v32's getl (its window's input)"""
    return any(w.startswith(PACKAGE + '##error ') for w in where(sess)[:8])


def window_rows(m, cls):
    """the text rows of CLS's window (windows.v32's class slot `window`;
    as_output.esp text_rows), top first, as text"""
    import kl0 as K
    import knov
    w = K.deref(m.get_slot(K.ClassRef('%s##%s' % (PACKAGE, cls)), 'window'))
    if not isinstance(w, K.Instance):
        return []
    rows, t = [], K.deref(m.get_slot(w, 'text_rows'))
    while isinstance(t, K.Cons):
        x = K.deref(t.args[0])
        items = []
        while isinstance(x, K.Cons):
            items.append(K.deref(x.args[0]))
            x = K.deref(x.args[1])
        if len(items) == 2:
            row, codes = items
            cl = []
            while isinstance(codes, K.Cons):
                cl.append(K.deref(codes.args[0]))
                codes = K.deref(codes.args[1])
            rows.append((row, knov.jis_text([c for c in cl if isinstance(c, int)])))
        t = K.deref(t.args[1])
    return [s for _r, s in sorted(rows)]


def error_text(sess):
    rows = window_rows(sess.m, 'error')
    return rows[-1] if rows else ''


def run(upto=None, route='held', session='analyse', sample=None):
    """Run SESSION (disc.run's form) on ROUTE (ROUTES).  -> (session,
    stop, {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, session, sample):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, route)
    frames = {}
    pending = list(marks)
    state = {'i': 0, 'acks': 0}
    sess.sum_warnings = []

    def next_batch():
        if waiting_in_error(sess) and state['acks'] < MAX_ACKS:
            # error.v32 error/2 waits for a line after ">": RETURN typed
            # (ACKS below), the message kept
            state['acks'] += 1
            sess.sum_warnings.append(error_text(sess))
            t0 = events[state['i'] - 1][0] if state['i'] else 0
            ev, _t, _p = tutorial.compile_lines(['key enter', 'quiet'], t0, None)
            for e in ev[:-1]:
                inp.take(e)
            return inp.quiet(ev[-1][0])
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
    # the debugger's windows, held as they are made (psi/utter.py's way)
    import kl0 as K
    made, orig = {'pmacs': [], 'debugger': []}, K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid in ('simpos##debugger_window', 'simpos##debugger_listener_window'):
            made['debugger'].append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    sess.utter_windows = made
    sess.sum_stages = [n for _i, n in marks]
    return sess, stop, frames


def where(sess):
    """the code the machine stopped in, then its continuations (disc.where)"""
    import disc
    return disc.where(sess)


def report(sess, stop):
    """{stop, where, stages, warnings, counts, eval, awindow, fwindow,
    debugger}:
    the stop and where; the error window's messages, in order (the ACKS);
    the number of #dynamic's asserted clauses per predicate; eval/3's
    clauses (evaltest.v32 eval_tanbun/1: eval(tanbun, No, Val)); the
    analysis and frame windows' text; the debugger's text"""
    import kl0 as K
    import utter
    m = sess.m
    counts = {'%s/%d' % (k[1], k[2]): len([e for e in v if e[0] == 'fact'])
              for k, v in K.dynamic_store(m.lib).items() if k[0] == PACKAGE + '##dynamic'}
    ev = []
    for e in K.dynamic_store(m.lib).get((PACKAGE + '##dynamic', 'eval', 3), []):
        t = K.resolve(e[1])
        if isinstance(t, K.Vec):
            ev.append([str(K.deref(t.args[1])), K.deref(t.args[2]), K.deref(t.args[3])])
    rows = {}
    for cls in ('awindow', 'fwindow'):
        try:
            rows[cls] = window_rows(m, cls)
        except Exception:
            rows[cls] = []
    _pm, db = utter.window_texts(sess)
    return dict(stop=str(stop), where=where(sess)[:6], stages=getattr(sess, 'sum_stages', []),
                warnings=sess.sum_warnings, counts=counts, eval=ev, coherence=coherences(m), awindow=rows['awindow'],
                fwindow=rows['fwindow'], debugger=db, wk_bak=wk_bak(m), printed=printed(m))


def coherences(m):
    """[[from, to, direction, relation, type]] of #dynamic's coherence/5"""
    import kl0 as K
    out = []
    for e in K.dynamic_store(m.lib).get((PACKAGE + '##dynamic', 'coherence', 5), []):
        t = K.resolve(e[1])
        if isinstance(t, K.Vec):
            a = [K.deref(x) for x in t.args[1:]]
            out.append([x if isinstance(x, int) else plain(getattr(x, 'name', x)) for x in a])
    return out


def plain(name):
    """an atom's name, its two-byte characters (<hhhh>) as text"""
    import re
    import knov
    return re.sub('<([0-9a-f]{4})>', lambda c: knov.jis_text([int(c.group(1), 16)]), str(name))


def saved(name):
    """(eval, coherence) as the sample NAME's .mea holds them: {sentence:
    value} and [[from, to, direction, relation, type]].  HELD, the 1989 PSI's own
    results: `putt` clauses of #dynamic saved after an analysis (MAN.j 1 (2)
    (i)) left in the archive's CRAY.mea and COMPUTER.mea (IF1000.mea: eval)"""
    import re
    t = text('src/%s.mea' % name)
    return ({int(a): int(b) for a, b in re.findall(r'^eval\(tanbun,(\d+),(\d+)\)', t, re.M)},
            [[int(a), int(b), c, d, e] for a, b, c, d, e in
             re.findall(r"^coherence\((\d+),(\d+),'(.)',([^,]*),(\w+)\)", t, re.M)])


def wk_bak(m):
    """[line count, first line] of me:wk.bak, the held backup_wk's output
    (backup.v32: the wk predicates written with putt/2), or None"""
    import chal
    import simpos_fs as FS
    try:
        f = chal.file_entry(m, 'wk.bak')
    except KeyError:
        return None
    lines = FS.text_of(m.get_slot(f, 'contents').codes()).rstrip('\n').split('\n')
    return [len(lines), lines[0]]


def printed(m):
    """[[name, [the lines of each page]]] printed (psi/spooler.py), a part
    underlined in [ ]"""
    import spooler
    return [[n, spooler.printed_text(cs)] for n, cs in spooler.printed(m)]


def main(argv):
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'held'
        assert route in ROUTES, route
        session = argv[argv.index('--session') + 1] if '--session' in argv else 'analyse'
        sample = argv[argv.index('--text') + 1] if '--text' in argv else None
        sess, stop, frames = run(upto, route, session, sample)
        print('stop:', stop)
        if '--report' in argv:
            import json
            print('report: ' + json.dumps(report(sess, stop), ensure_ascii=False))
            return 0
        for w in where(sess)[:10]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'sum_%s_%d_%s.png' % (session, i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
