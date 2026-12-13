#!/usr/bin/env python3
"""KNOV, the Knowledge Verification System with assumption-based
reasoning (IFS No.21, `kbms-clp/simpos/knov.tar.Z`, ICOT 1992): an ESP
application for SIMPOS alone (docs/apps_plan.md §4), run on kl0 with the
SIMPOS stand-ins.  OURS.

    python3 -I psi/knov.py compile
        the 39 .esp files of INSTALL 3.1 (KNOV's 25 and APRICOT/0's 14)
        and example A's primitive class prim.esp compiled by psi/espc.py
        into the package `user`; the dropped and refused items listed
    python3 -I psi/knov.py run [--upto STAGE] [--png DIR] [--report]
        the manual's session (manual.j §4.2.2, Appendix A): the system
        menu's KNOV item, 初期設定 with example A's files, データベース
        set up with db.db, 検証 with tc4.tst, 仮説 表示 (Fig. 4-13) and
        ATMS (Fig. 4-15), 推論 and 矛盾検出 once each, データベース
        Modify (Fig. 4-9's dialogue), then 終了; prints where it stopped
        and the text of KNOV's message windows (--report: as one JSON
        line, for psi/test_knov.py)

The installation (INSTALL 2, manual.j §4.1.3, HELD):
  1) the source files catalogued: here espc compiles them and the classes
     are put in the machine's library before login (OURS, as
     psi/chal.py).  Example A's primitive class `prim` (src/example_A/
     prim.esp; manual.j §4.2.2.2 5) "プリミティブクラス: 基本概念のクラス名",
     A.2 "基本概念（プリミティブ） prim.esp") is catalogued with them
     (OURS: the manual has the user catalogue it before the session);
  2) "save all the generated class and object": nothing to do here;
  3) the class name `#knov` added to login.com's menu: the item
     `{"KNOV",knov}` (the label the manual clicks, §4.2.2.1 "KNOV"をクリッ
     ク; the item's form as login.com's other items: INFERENCE) at the end
     of the menu's second column (OURS place), in this session's
     login.com only;
  4) KNOV started from the system menu.
Example A's knowledge and data files (manual.j A.2) are put in the
working directory `kdb` under me: (§4.2.2.2's default directory name,
Fig. 4-4; its place under me: OURS).

The one item espc drops, by design: kb_m.esp:135-136 `search_one(Tap,_,_)
:-!; :at_end(Tap);`, a method clause in the local part (a slip: `!;`
ends the clause, so `:at_end(Tap)` stands alone; INFERENCE).  No class
sends at_end/1 to a kb_m, so it is never called.

Third-party files: the archive (docs/nonlocal/ifs/kbms-clp/simpos/
knov.tar.Z) is read in memory only; nothing from it is written to the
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

ARCHIVE = 'kbms-clp/simpos/knov.tar.Z'
PACKAGE = 'user'
WORK = 'kdb'                     # Fig. 4-4's default directory (HELD)
EXAMPLE = 'src/example_A/'
EXPECTED_DROPS = ('src/system/kb_m.esp: kb_m line 7: method head in the local part',)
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
    """INSTALL 3.1's files (both columns, by name: the order OURS), then
    example A's prim.esp"""
    names = sorted(set(re.findall(r'(\w+\.esp)', text('INSTALL'))))
    return ['src/system/' + n for n in names] + [EXAMPLE + 'prim.esp']


_COMPILED = None


def compile_package():
    """-> (templates, report) as psi/txtstrct.py compile_package"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        defs, dropped = [], []
        for name in sources():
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


def example_files():
    """[(name, text)] of example A's knowledge and data files (A.2), all
    but the .esp (catalogued, above)"""
    return [(n[len(EXAMPLE):], text(n)) for n in sorted(archive())
            if n.startswith(EXAMPLE) and not n.endswith('.esp')]


# -- the session -----------------------------------------------------------------

MENU_ITEM = '{"KNOV",knov}'


def login_com_text(held):
    """this session's login.com: INSTALL 3)'s item at the end of the
    menu's second column (OURS place)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def me_path(m):
    """the full name of me: (the login world's default directory)"""
    import kl0 as K
    import simpos_fs as FS
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, FS.ME, 0)
    return K.deref(m.get_slot(d, 'full_name')).text


def install(m):
    """INSTALL 1)-3) on machine M, and example A's files in me:kdb"""
    import chal
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if tuple(rep['dropped']) != EXPECTED_DROPS or rep['failed'] or rep['refused']:
        raise SystemExit('knov: the package does not compile whole: %r' % (rep,))
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    work = me_path(m) + '>' + WORK
    for name, txt in example_files():
        txtstrct.put_file(m, work, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    # font:kanji_16.font (kvs_win.esp, kvs_menu.esp) is held nowhere:
    # MENDELS's stand-in, a 16-dot JIS font since 2026-12-09
    # (psi/kanji_font.py; before, test_11's file under its name)
    import mendels
    mendels.install_fonts(m)


SYSTEM_MENU = (640, 560)
POS = {                          # MEASURED on the drawn screens (--png)
    'knov_item': (976, 637),
    # the main menu (standard_menu, kvs_menu.esp create_menu1/3)
    # (kanji_16's 16-dot cell: items 18 dots apart from y 26, re-measured
    # 2026-12-09 on the glyph commands; test_11's were 16 apart)
    'setup': (35, 34), 'dbase': (40, 52), 'verif': (27, 70), 'infer': (27, 88),
    'cont': (35, 106), 'ass': (27, 124), 'exit': (50, 160),
    # a choice sheet pops up at the mouse (popup_choice_window.esp): its
    # rows and do_it are offsets from the menu item clicked; rows 16 apart
    # since the sheet is made in the font kvs_menu gives it (kanji_16,
    # set_font/2; the window clean-up milestone, 2026-12-13; test_11's
    # were 14 apart)
    'row0': (120, 25), 'row_h': (0, 16), 'do_it_x': 30,
    # データベース's pop-up menu (Fig. 4-6)
    'db_setup': (100, 80), 'db_modify': (100, 96),
    # the Modify menu in the main menu's place (Fig. 4-8)
    'mod_add': (32, 47), 'mod_refer2': (50, 111), 'mod_exit': (37, 143),
    # 仮説's pop-up menu (Fig. 4-12)
    'ass_display': (94, 152), 'ass_save': (94, 168), 'ass_atms': (94, 184),
    # the ATMS sheet's (Fig. 4-14) third option, 無矛盾・矛盾 (in kanji_16
    # since the window clean-up milestone; was (262, 238) in test_11)
    'atms_both': (335, 245),
    # 終了's "really ? yes no" (kvs.esp, temporary_choice_window_with_no_execute)
    'exit_yes': (179, 186),
}

# 初期設定 (manual.j §4.2.2.2, Fig. 4-4; example A's files, A.2): the
# sheet's defaults but the rule frame, rf4.frm (A.2 診断知識フレーム)
SETUP = [(2, 'rf4.frm')]
# データベース set up (§4.2.2.3 (1), Fig. 4-7): example A's db.db (A.2)
DB = [(0, 'db.db')]
# 検証 (§4.2.2.4, Fig. 4-10): example A's test cases tc4.tst (A.2); the
# search 全探査 and trace off as the sheet gives them (Fig. 4-11's)
VERIFY = [(0, 'tc4.tst')]
# 仮説 Display (§4.2.2.5 (1), Fig. 4-13): the answers the figure prints
DISPLAY = [('display_id', 'id.'), ('display_succeeded', '4.'), ('display_id_end', 'e.'),
           ('display_ad', 'ad.'), ('display_105', '105.'), ('display_end', 'e.'),
           ('display_quit', 'e.')]
# データベース Modify (Fig. 4-9; OURS: Refer 2's key a, the added row's)
MODIFY = [('modify_add', 'mod_add', ['[a,b,c,d].', 'end.']),
          ('modify_refer2', 'mod_refer2', ['a.', 'end.'])]
# 矛盾検出's inputs (OURS values, ASCII: the script types no kanji)
CONT = [('cont_ry', 'r64.'), ('cont_area', '[s6].'), ('cont_kind', 'x.'), ('cont_end', 'e.')]


def row(base, n):
    return (base[0] + POS['row0'][0], base[1] + POS['row0'][1] + n * POS['row_h'][1])


def do_it(base, rows):
    """the do_it button of a sheet of ROWS rows popped up at BASE"""
    return (base[0] + POS['do_it_x'], base[1] + POS['row0'][1] + rows * POS['row_h'][1])


def sheet(base, rows, values):
    """script lines: each (row, text) of VALUES typed into its field, then
    do_it"""
    lines = []
    for n, value in values:
        lines += ['click l %d %d' % row(base, n), 'quiet', ('text', value), 'key enter', 'quiet']
    return lines, ['click l %d %d' % do_it(base, rows), 'quiet']


def script(upto=None):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('window', ['click l %d %d' % POS['knov_item'], 'quiet'])]
    out.append(('setup_menu', ['click l %d %d' % POS['setup'], 'quiet']))
    typed, done = sheet(POS['setup'], 5, SETUP)
    out.append(('setup_typed', typed))
    out.append(('setup', done))
    out.append(('db_menu', ['click l %d %d' % POS['dbase'], 'quiet']))
    out.append(('db_sheet', ['click l %d %d' % POS['db_setup'], 'quiet']))
    typed, done = sheet(POS['db_setup'], 2, DB)
    out.append(('db_typed', typed))
    out.append(('db', done))
    out.append(('verify_sheet', ['click l %d %d' % POS['verif'], 'quiet']))
    typed, done = sheet(POS['verif'], 3, VERIFY)
    out.append(('verify_typed', typed))
    out.append(('verify', done))
    # "仮説生成を行いますか (y./n.) ?-" (Fig. 4-11): "y." (§4.2.2.4)
    out.append(('hypotheses', [('text', 'y.'), 'key enter', 'quiet']))
    # "*** 検証終了 ***" waits for a key (kvs.esp:150 getc): RETURN (OURS key)
    out.append(('verified', ['key enter', 'quiet']))
    out.append(('ass_menu', ['click l %d %d' % POS['ass'], 'quiet']))
    out.append(('display', ['click l %d %d' % POS['ass_display'], 'quiet']))
    # Fig. 4-13's dialogue, as printed: id. 4. e. ad. 105. then e.
    for name, answer in DISPLAY:
        out.append((name, [('text', answer), 'key enter', 'quiet']))
    out.append(('atms_menu', ['click l %d %d' % POS['ass'], 'quiet']))
    out.append(('atms_sheet', ['click l %d %d' % POS['ass_atms'], 'quiet']))
    # Fig. 4-14: rule1 (the sheet's default), 選択 無矛盾・矛盾 (Fig. 4-15
    # shows both ○ and ⊥ nodes), do_it
    out.append(('atms_both', ['click l %d %d' % POS['atms_both'], 'quiet']))
    out.append(('atms', ['click l %d %d' % do_it(POS['ass_atms'], 3), 'quiet']))
    # "*** 表示終了 ***" waits for a key (getc, as after 検証)
    out.append(('atms_seen', ['key enter', 'quiet']))
    # 推論 (§4.2.2.7, Fig. 4-16): the sheet's defaults (rule1, 全探査,
    # 単独), do_it; then RY ?- r24. (test data 1's relay, A.1.5)
    out.append(('infer_sheet', ['click l %d %d' % POS['infer'], 'quiet']))
    out.append(('infer', ['click l %d %d' % do_it(POS['infer'], 5), 'quiet']))
    out.append(('infer_r24', [('text', 'r24.'), 'key enter', 'quiet']))
    out.append(('infer_end', [('text', 'e.'), 'key enter', 'quiet']))
    # 矛盾検出 (§4.2.2.8, Fig. 4-19): the sheet's defaults (error1, debug
    # no), do_it
    out.append(('cont_sheet', ['click l %d %d' % POS['cont'], 'quiet']))
    out.append(('cont', ['click l %d %d' % do_it(POS['cont'], 3), 'quiet']))
    # its three inputs (cframe.frm's error1 frame), ASCII values (OURS):
    # relay r64, an area [s6], a kind x; then e.
    for name, answer in CONT:
        out.append((name, [('text', answer), 'key enter', 'quiet']))
    # データベース Modify (§4.2.2.3 (2), Figs. 4-8, 4-9)
    out.append(('modify_menu', ['click l %d %d' % POS['dbase'], 'quiet']))
    out.append(('modify', ['click l %d %d' % POS['db_modify'], 'quiet']))
    # Fig. 4-9's dialogue: 追加>[a,b,c,d]. 追加>end. then 参照2>a. (its
    # [a,b,c,d] is the one added), end., Exit
    for name, item, answers in MODIFY:
        out.append((name, ['click l %d %d' % POS[item], 'quiet']))
        for i, answer in enumerate(answers):
            out.append(('%s_%d' % (name, i), [('text', answer), 'key enter', 'quiet']))
    out.append(('modify_exit', ['click l %d %d' % POS['mod_exit'], 'quiet']))
    # FINDING (OBSERVED): the first Modify needs Exit twice.  run/4's
    # cut_and_fail (kvs.esp:109) is inside the repeat's $or$ and cuts only
    # it (TM-388 p.111, kl0.py "Cut"); get_mobj/2's second clause
    # (kvs.esp:413), a choice point left before the repeat, then answers
    # the db_mm the first clause made, and the loop runs once more
    out.append(('modify_exit2', ['click l %d %d' % POS['mod_exit'], 'quiet']))
    # 終了 (§4.2.2.6): "[終了]", then the sub-menu's yes
    out.append(('exit_menu', ['click l %d %d' % POS['exit'], 'quiet']))
    out.append(('exit', ['click l %d %d' % POS['exit_yes'], 'quiet']))
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None):
    """Run the session (txtstrct.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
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
    # KNOV's message-window object, held as it is made (OURS: nothing on
    # the machine lists a program's instances); kl0.new_instance wrapped
    # for this run only
    import kl0 as K
    made, orig = [], K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == PACKAGE + '##kvs_win':
            made.append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    sess.knov_windows = made
    return sess, stop, frames


def message_texts(sess):
    """{index: text} of KNOV's five message windows (kvs_win.esp:24-63:
    the pmacs_windows in its array `subw`, 0 the first shown), or {} when
    no kvs_win was made: the last one run() recorded.  Sends to the
    machine after the session (m.reset first)."""
    import kl0 as K
    kw = getattr(sess, 'knov_windows', None)
    if not kw:
        return {}
    m = sess.m
    a = K.deref(m.get_slot(kw[-1], 'subw'))
    out = {}
    for i in range(5):
        m.reset()
        w = K.Var()
        if not list(m.solve_send(a, 'get_at', [w, i, a])):
            continue
        w = K.deref(w)
        if not isinstance(w, K.Instance):
            continue
        b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
        m.reset()
        v = K.Var()
        for _ in m.solve_send(b, 'contents', [v, b]):
            out[i] = jis_text(K.resolve(v).codes())
    return out


def jis_text(codes):
    """CODES as text: ASCII and the JIS punctuation as simpos_fs.text_of,
    any other two-byte code as its character (EUC-JP, OURS)"""
    import simpos_fs
    out = []
    for c in codes:
        t = simpos_fs.text_of([c])
        if t.startswith('<') and len(t) == 6:
            try:
                t = bytes([(c >> 8) | 0x80, (c & 0xff) | 0x80]).decode('euc_jp')
            except UnicodeDecodeError:
                pass
        out.append(t)
    return ''.join(out)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(upto)
        print('stop:', stop)
        texts = message_texts(sess)
        if '--report' in argv:
            # one line for psi/test_knov.py: the message windows' text
            import json
            # KNOV's window title read back from the dots of the window
            # stage's frame against kanji_16.font's glyphs (psi/kanji_font.py)
            import kanji_font
            title = kanji_font.read_text(frames['window'], 3, 3, 11) if 'window' in frames else None
            print('report: ' + json.dumps({'windows': {str(i): t for i, t in texts.items()},
                                           'stages': list(frames), 'title': title},
                                          ensure_ascii=False))
            return 0
        for i, t in sorted(texts.items()):
            if t.strip():
                print('-- message window %d --' % i)
                print(t)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'knov_%d_%s.png' % (i + 1, name)))
        return 0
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
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
