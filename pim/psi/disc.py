#!/usr/bin/env python3
"""DISC, the experimental system analysing the discourse structure of
Japanese text (IFS No.50, `natural-lang/simpos/disc.tar.Z`, ICOT 1992):
an ESP application for SIMPOS alone (docs/apps_plan.md §4), run on kl0
with the SIMPOS stand-ins.  OURS.

    python3 -I psi/disc.py compile
        the archive's .esp files compiled by psi/espc.py, each into the
        package its use_package/1 names (else tjbunmyaku); the dropped,
        failed and refused items listed
    python3 -I psi/disc.py run [--upto STAGE] [--png DIR] [--report]
        INSTALL 3's second route ("In case of execution from the next step
        of syntactic analysis"): bun_cut from the system menu, "file ->
        pool", exit; then through from the system menu; prints where it
        stopped and the text of DISC's windows (--report: one JSON line,
        for psi/test_disc.py; --png DIR: a screen per stage).  Through
        goes on to the display (preio_for_display's second create_file/2
        with an unbound name succeeds: the owner's decision of 2026-12-09,
        OURS, standin/standard_input_file.esp create/3), and INSTALL 3 (3)'s
        chapter and paragraph are typed (CHAPTER_STAGES below)
    python3 -I psi/disc.py run --route syntax|syntax_repair [...]
        INSTALL 3's first route (2026-12-26): ex_bunkaiseki from the
        system menu reads Data:test.doc and parses it, then through and
        the chapter and paragraph.  syntax stops in the held
        sentence.esp (an unbound key stored, then an `is` on an unbound operand, from the held
        test.doc's two empty lines before a title); syntax_repair (OURS)
        gives test.doc a third (repaired_test_doc) and runs to the display

The installation (INSTALL 2, HELD):
  (1)-(3) the packages jo_exk, tjbunmyaku and unilingua defined, the
     default package tjbunmyaku, and every .esp catalogued: here espc
     compiles them and the classes are put in the machine's library
     before login (OURS, as psi/knov.py).  A file's package: its
     use_package/1 if it has one (the held librarian copy reads it per
     file, ds_bep.esp:2808; that it sets the file's package is
     INFERENCE), else the default package (INSTALL (2)).  demo_menu.esp
     names jo_v10, a package INSTALL does not define (the JO_SYSTEM and
     CONTROL items of the held login.com): compiled into it all the same
     (OURS), nothing on the route uses it.
     bounded_sorted_set is defined twice, in bsset.esp and new_bsset.esp,
     and unilingua's bobj_TOSSFTB50 in both TOSSFTB99.esp and
     TOSSFTB50.esp: the later catalogued is kept (INFERENCE: a class
     catalogued again replaces the old one; the librarian catalogues
     `*.esp` in directory order, so new_bsset.esp's, and INSTALL (5)
     catalogues TOSSFTB99.esp then TOSSFTB50.esp, so TOSSFTB50.esp's, the
     one with bobj_TOSSFTB50_main16 among its natures).
  (4) the worlds BUNMYAKU (>sys>user>bunmyaku) and Data
     (>sys>user>bunmyaku>DATA) added to this session's login.com's define
     (after the held last define, OURS place, as psi/utter.py);
  the files under >sys>user>bunmyaku as the archive has them (the text
  files only: the .esp are catalogued instead; OURS choice), DATA/ under
  >sys>user>bunmyaku>DATA.
The system menu items INSTALL 3 clicks ("bun_cut", "through") are the
held login.com's items for them, `{"3:bun_cut    ",
tjbunmyaku##demo_bun_cut}` and `{"through", tjbunmyaku##demo_through_tmp}`
(HELD), added at the end of the menu's second column (OURS place, as
psi/knov.py).

Fonts: >sys>font>kanji_16.font as psi/knov.py has it.

Third-party files: the archive (docs/nonlocal/ifs/natural-lang/simpos/
disc.tar.Z) is read in memory only; nothing from it is written to the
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

ARCHIVE = 'natural-lang/simpos/disc.tar.Z'
DEFAULT_PACKAGE = 'tjbunmyaku'                  # INSTALL (2) (HELD)
HOME = '>sys>user>bunmyaku'                     # INSTALL (3), (4) (HELD)
DEFINE = ('"BUNMYAKU" := [">sys>user>bunmyaku"],\n'
          '        "Data" := [">sys>user>bunmyaku>DATA"],\n'   # INSTALL (4) (HELD)
          '        "me" := [ "user:bunmyaku" ]')                # the held login.com's
MENU_ITEMS = ('{"3:bun_cut    ", tjbunmyaku##demo_bun_cut}',
              '{"through", tjbunmyaku##demo_through_tmp}',  # the held login.com's
              '{"ex_bunkaiseki", jo_exk##exec_bunkaiseki}')  # (2026-12-26, route syntax)
TITLE_AS = ('DATA/title1.data', 'title.data')     # see data_files()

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


USE_PACKAGE = re.compile(r'^\s*use_package\(\s*(\w+)\s*\)\s*\.', re.M)


def sources():
    """{package: [member]} of the archive's .esp files, in catalogue order:
    directory order, but INSTALL (5)'s two files last, in its order
    (DATA>TOSSFTB99.esp, then DATA>TOSSFTB50.esp: HELD)"""
    out = {}
    late = ['DATA/' + n for n in re.findall(r'DATA>(\w+\.esp)', text('INSTALL'))]
    for n in sorted(archive(), key=lambda n: (n in late, late.index(n) if n in late else 0, n)):
        if n.endswith('.esp'):
            m = USE_PACKAGE.search(text(n))
            out.setdefault(m.group(1) if m else DEFAULT_PACKAGE, []).append(n)
    return out


_COMPILED = None


def compile_packages():
    """-> (templates, report): every package's classes; a class defined
    twice in a package keeps its later file's definition (see the head)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        ts, rep = [], dict(dropped=[], failed={}, refused=[], replaced=[])
        for pkg, names in sorted(sources().items()):
            defs = []
            for name in names:
                d, nerr = espc.parse_text(text(name), name)
                for line in espc.source_refusals(d, name):
                    rep['dropped'].append('%s: %s' % (name, line))
                if nerr and not any(x.startswith(name) for x in rep['dropped']):
                    rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
                defs += d
            last = {}
            for i, d in enumerate(defs):
                if d['kw'] == 'class':
                    if d['name'] in last:
                        rep['replaced'].append('%s##%s' % (pkg, d['name']))
                    last[d['name']] = i
            defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
            t, failed = espc.compile_classes(defs, pkg)
            ts += t
            rep['failed'].update({'%s##%s' % (pkg, c): str(e) for c, e in failed.items()})
            rep['refused'] += [(x.id, k, why, str(det)) for x in t for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def data_files():
    """[(directory, name, text)] of the archive's text files: everything
    but the .esp, the editor backups (`~`) and the archive's own papers
    (COPYRIGHT, README, INSTALL, their .j forms, lll); OURS choice"""
    skip = ('COPYRIGHT', 'README', 'INSTALL', 'lll', 'login.com')
    out = []
    for n in sorted(archive()):
        base = n.rsplit('/', 1)[-1]
        if n.endswith(('.esp', '~')) or base.split('.')[0] in skip or n.endswith('/'):
            continue
        d = HOME + ('>' + n.rsplit('/', 1)[0].replace('/', '>') if '/' in n else '')
        out.append((d, base, text(n).rstrip('\x00')))
    # title.data, which "file -> pool" reads beside analysis.data
    # (general_io.esp select_pp/4, demo_bun_cut.esp to_pool), is not in
    # the archive: DATA/title1.data is put there too (INFERENCE: MEASURED,
    # DATA/analysis1.data is byte for byte analysis.data, and title1.data's
    # 5 titles are analysis.data's 5 chapters; so the DATA/ pair is a copy
    # of the pair the route reads)
    out.append((HOME, TITLE_AS[1], text(TITLE_AS[0]).rstrip('\x00')))
    return out


def login_com_text(held):
    """this session's login.com: INSTALL (4)'s define after the held last
    one, the two menu items after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ''.join(',\n           ' + i for i in MENU_ITEMS))


def repaired_test_doc(text):
    """Data:test.doc for route syntax_repair (OURS): a third empty line
    where the held file has two before a title line.  sentence.esp
    sen_set/10 (HELD) reads the empty lines after a paragraph as states
    sen -> para -> para2 -> chap, and only `chap` ends a chapter
    (para_set/7's second clause); after two empty lines (state para2) the
    title line ●... falls to the last clause, whose `BN2 is BN + 1` meets
    the BN the para2 clause left unbound (the held route's stop).  Three
    empty lines, no fewer and no more, are what the code reads as a
    chapter's end (OBSERVED on the held clauses, psi/test_disc.py
    test_chapter_end_is_three_empty_lines; DATA/test1.doc ends with three).
    Still needed after gap G2 (2026-12-27): the two empty lines reach
    sen_set as the file has them, so the stop is the held text against the
    held code, not the reader (psi/readme/disc.md "Gap G2")"""
    return text.replace('\n\n\n\u25cf', '\n\n\n\n\u25cf')


def install(m, route='pool'):
    """INSTALL 2 on machine M (ROUTE syntax_repair: Data:test.doc as
    repaired_test_doc gives it)"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_packages()
    if rep['failed'] or rep['refused'] or rep['dropped']:
        raise SystemExit('disc: the packages do not compile whole: %r' % (rep,))
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    for d, name, txt in data_files():
        if route == 'syntax_repair' and name == 'test.doc':
            txt = repaired_test_doc(txt)
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    install_builtin(m)


# builtin (SIMPOS's class of the built-in predicates; not printed or held;
# the census row names it for cal-esp and disc).  HELD USAGE: the
# grammar object unilingua##bobj_TOSSFTB50_main15 (DATA/TOSSFTB99.esp:
# 7122-7124, the same class in TOSSFTB50's compiled form) ends cond/2 with
# `:is_builtin(#builtin, B), :execute_builtin(#builtin, B)`; conv.esp:342-
# 344 runs a rule body's goal the same way before `:refute/3`.  The
# dictionary entries' conditions reaching it are `SYN = [...]`,
# `REL = [...]`, `F = (...)` (and B, D, E): unifications.  INFERENCE:
# is_builtin/2 succeeds for a goal whose name and arity is a built-in
# espc compiles (espc.BUILTINS, ARITH_BUILTINS, COMPARE_BUILTINS, the
# level cuts) or `=`/2, the unification ESP compiles inline (TM-388
# p.21); execute_builtin/2 runs `=`/2 as unification and refuses any other
# goal loudly (none met).  A `X = Y` written as data is `unify(X, Y)`
# once compiled (PRINTED, program-e.tex:7739-7755; espc.GENERATED,
# 2026-12-27), so that name is the same goal; a condition `X == Y` or
# `X \== Y` is equal/2 or not_equal/2 the same way, run as their blt.  For this session only (2026-12-26, route
# syntax); bodies OURS (Python).
BUILTIN_SRC = """class builtin has
:is_builtin(C, X);
:execute_builtin(C, X);
end.
"""


def _builtin_key(x):
    import kl0 as K
    x = K.deref(x)
    if isinstance(x, K.Atom):
        return (x.name, 0)
    if isinstance(x, K.Vec) and x.args and isinstance(K.deref(x.args[0]), K.Atom):
        return (K.deref(x.args[0]).name, len(x.args) - 1)
    return None


def _builtin_names():
    import espc
    out = set(espc.BUILTINS) | set(espc.ARITH_BUILTINS) | set(espc.COMPARE_BUILTINS)
    return out | {(n, 1) for n in espc.LEVEL_CUTS} | {('=', 2)} | {('unify', 2)}


def builtin_is_builtin(m):
    return m.proceed() if _builtin_key(m.x[0]) in _builtin_names() else m.fail()


def builtin_execute_builtin(m):
    import kl0 as K
    x = K.deref(m.x[0])
    if _builtin_key(x) in (('=', 2), ('unify', 2)):
        return m.proceed() if m.unify(x.args[1], x.args[2]) else m.fail()
    if _builtin_key(x) in (('equal', 2), ('not_equal', 2)):
        same = K.same_term(x.args[1], x.args[2])
        return m.proceed() if same == (_builtin_key(x)[0] == 'equal') else m.fail()
    raise K.Refusal('not stood in', 'builtin execute_builtin/2 on %r (only =/2, ==/2 and \\==/2 are)'
                    % (_builtin_key(x),))


def install_builtin(m):
    import espc
    ts, failed = espc.compile_text(BUILTIN_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        if t.id in m.lib.templates:
            continue
        t.standin = True
        m.lib.add(t)
    m.models[('simpos##builtin', 'class', 'is_builtin', 2)] = builtin_is_builtin
    m.models[('simpos##builtin', 'class', 'execute_builtin', 2)] = builtin_execute_builtin


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'bun_cut_item': (955, 637), 'through_item': (977, 653),
    'ex_bunkaiseki_item': (977, 669),
    # demo_bun_cut's standard_menu (demo_bun_cut.esp goal/1)
    'to_pool': (98, 79), 'bun_cut_exit': (54, 159),
}


ROUTES = ('pool', 'syntax', 'syntax_repair')
GETL = ('simpos##standard_input_file', 'instance', 'getl', 2)


def script(upto=None, route='pool'):
    """[(stage, lines)] of the session (simpos_live script lines) on
    ROUTE: 'pool' INSTALL 3's second route (bun_cut, file -> pool, exit),
    'syntax' its first ("In case of execution from syntactic anlysis":
    ex_bunkaiseki from the system menu, which reads Data:test.doc and
    parses it, exec_tmp.esp / exbunseki.esp); then both run through and
    type the chapter and paragraph"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
    if route in ('syntax', 'syntax_repair'):
        out += [('ex_bunkaiseki', ['click l %d %d' % POS['ex_bunkaiseki_item'], 'quiet'])]
    else:
        out += [('bun_cut', ['click l %d %d' % POS['bun_cut_item'], 'quiet']),
                ('to_pool', ['click l %d %d' % POS['to_pool'], 'quiet']),
                ('bun_cut_exit', ['click l %d %d' % POS['bun_cut_exit'], 'quiet'])]
    out += [('through_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('through', ['click l %d %d' % POS['through_item'], 'quiet'])]
    out += CHAPTER_STAGES
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


# INSTALL 3 (3), HELD: "Input a chapter number and paragraph number for
# display": chapter 1 typed into the menu window's chap field (a click on
# its row, MEASURED on the drawn screen; then 1 and RETURN)
CHAPTER_STAGES = [('chapter', ['click l 280 26', 'quiet', ('text', '1'), 'key enter', 'quiet']),
                  ('paragraph', ['click l 280 40', 'quiet', ('text', '1'), 'key enter', 'quiet'])]


def run(upto=None, route='pool'):
    """Run the session (knov.run's form) on ROUTE.  -> (session, stop,
    {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    import kl0 as K
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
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
    # the windows, held as they are made (OURS; knov.run's way)
    made, menus, orig = [], [], K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##standard_io_window':
            made.append(inst)
        if cid == 'simpos##essential_scrolling_menu_with_superior_input_buffer':
            menus.append(inst)
        return inst
    # each line getl/2 gives sentence.esp, as its length (OURS, a record
    # only: the first route's stop is read against the printed lines)
    lines, getl = [], sess.m.models[GETL]

    def recording_getl(m):
        x = m.x[0]
        r = getl(m)
        s = K.deref(x)
        lines.append(len(s.codes()) if isinstance(s, K.Str) else None)
        return r
    K.new_instance = recording
    sess.m.models[GETL] = recording_getl
    try:
        stop = sess.run(next_batch)
    except K.Raised as e:
        # an exception nothing catches (kl0.Raised / Trapped: no SIMPOS
        # handler is modelled for a program's process) is the stop
        # (route syntax: sentence.esp's unbound key, then its `is` on an unbound operand)
        stop = 'exception: %r' % (e.info,)
    finally:
        K.new_instance = orig
        sess.m.models[GETL] = getl
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    sess.disc_windows = made
    sess.disc_menus = menus
    sess.disc_lines = lines
    return sess, stop, frames


def where(sess):
    """the code the machine stopped in, then its continuations (as
    psi/utter.py reports it)"""
    m = sess.m
    out = []
    for p in [m.pc] + [None]:
        if p is not None:
            out.append(p)
    e = m.env
    while e is not None and len(out) < 25:
        out.append(e.cont)
        e = e.prev
    res = []
    for p in out:
        try:
            res.append('%s @%x' % (p[0].id, p[1]))
        except Exception:
            pass
    return res


ORACLE_FILES = ('display1.data', 'display2.data', 'bunmyaku.view')


def report(sess):
    """{transcripts, menus, files}: the text of each standard_io_window
    run() recorded (its transcript, oldest first; ASCII lines only, the
    archive's text is not in the repository); the item strings of each
    scrolling menu (disp_win.esp's candidate and text menus, in the order
    made; an item with a character outside ASCII as its length only); and,
    for each file the held route
    writes again (ORACLE_FILES, the archive holds the copy the 1992 run
    wrote), the sizes of the held and the new version and whether they
    are the same text (the held one read back without the line end
    txtstrct.file_codes puts after a file's last line, OURS); and the
    length of each line getl/2 gave"""
    import kl0 as K
    import knov
    import txtstrct
    m = sess.m
    tr = []
    for w in getattr(sess, 'disc_windows', []):
        t, lines = K.deref(m.get_slot(w, 'transcript')), []
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if isinstance(e, K.Str):
                lines.append(knov.jis_text(e.codes()))
            t = K.deref(t.args[1])
        tr.append(list(reversed(lines)))
    menus = []
    for w in getattr(sess, 'disc_menus', []):
        t, items = K.deref(m.get_slot(w, 'items')), []
        while isinstance(t, K.Cons):
            v = K.deref(t.args[0])
            s = K.deref(v.args[0]) if isinstance(v, K.Vec) else v
            if isinstance(s, K.Str):
                x = knov.jis_text(s.codes())
                items.append(x if x.isascii() else len(s.codes()))
            t = K.deref(t.args[1])
        menus.append(items)
    files = {}
    for name in ORACLE_FILES:
        vs = dict(txtstrct.file_versions(m, HOME, name))
        held, ours = vs.get(1), vs.get(2)
        held = held[:-1] if held and held.endswith('\n') else held
        files[name] = dict(held=len(held or ''), ours=None if ours is None else len(ours),
                           same=ours is not None and held is not None and held == ours)
    return dict(transcripts=tr, menus=menus, files=files, parsed=parsed(sess),
                lines=getattr(sess, 'disc_lines', []))


def parsed(sess):
    """[sentences, parsed]: the analysis pool's entries (analy.esp
    analy2/3 sets one per sentence, `[[Chap,Para,PN,BN],Sentence,Result]`)
    and how many have a Result other than [] (the grammar object's goal
    succeeded), over the chapters get_chap_num/1 gives; None when the pool
    holds no chapter"""
    import kl0 as K
    m = sess.m
    try:
        m.reset()
        n = K.Var()
        if not any(True for _ in K.call_class_method(m, 'tjbunmyaku##new_data_pool',
                                                      'get_chap_num', [n])):
            return None
        chaps = K.deref(n)
        total = ok = 0
        for c in range(1, chaps + 1):
            m.reset()
            v = K.Var()
            key = K.Cons(c, K.Atom('[]'))
            if not any(True for _ in K.call_class_method(m, 'tjbunmyaku##new_data_pool',
                                                          'get_data_pool',
                                                          [K.Atom('analysis'), key, v])):
                continue
            t = K.deref(v)
            while isinstance(t, K.Cons):
                e = K.deref(t.args[0])
                total += 1
                # [Head, Sentence, Result]: the third element
                r = K.deref(K.deref(K.deref(e.args[1]).args[1]).args[0])
                ok += 0 if r == K.Atom('[]') else 1
                t = K.deref(t.args[1])
        return [total, ok]
    except (K.Refusal, K.Raised):
        return None


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'pool'
        if route not in ROUTES:
            print('route: one of %s' % ', '.join(ROUTES))
            return 2
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            w = where(sess)         # before report(): parsed() runs the machine
            r = report(sess)
            r.update(stages=list(frames), where=w)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'disc_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_packages()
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
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
