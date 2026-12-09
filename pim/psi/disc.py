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
        for psi/test_disc.py; --png DIR: a screen per stage)
    python3 -I psi/disc.py run --ours [...]
        the same, with the OURS display stage (OURS_THROUGH below) in
        place of through: the display drawn, chapter 1 typed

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
              '{"through", tjbunmyaku##demo_through_tmp}')  # the held login.com's
TITLE_AS = ('DATA/title1.data', 'title.data')     # see data_files()

# The OURS display stage (run(ours=True)).  The held "through"
# (demo_through_tmp.esp:22-66) ends at :execute(#preio_for_display, in):
# that clause (demo_disp.esp:157-164) opens "BUNMYAKU:display2.data", then
# calls create_file/2 a second time with Display2data, a variable nothing
# binds (the :append/2 that built it is commented out, :160), and the
# Obj it already holds.  What SIMPOS's create/3 does with an unbound
# pathname is not known; here (standin/standard_input_file.esp, OURS) it
# fails, the clause fails, and the process backtracks into convert's
# repeat (convert.esp:19-28), which closes its output a second time: the
# stop of the held route.  INSTALL 3 (3) says the route goes on to "Input
# a chapter number and paragraph number for display".  So, to reach the
# display, this OURS class does what demo_through_tmp does, the held
# classes in the held order, with the one step replaced: the pool read
# from display2.data as preio_for_display's set_bunmyaku/1 and
# set_bunmyaku_data/2 do (demo_disp.esp:166-180, copied), without the
# second create_file/2.  LABEL: OURS (DERIVED from the held clauses named)
OURS_THROUGH = '''
class disc_ours_through has
    nature as_program;
instance
:goal(_) :-
        :create(#standard_io_window, [position(20,20), size(500,500),
                title(string#"demo_through (OURS)")], Window),
        :show(Window),
        :exec_bun_cut(#bun_cut), :exec_reduce(#reduce),
        :exec_conjbun(#conjbun), :exec_kankei(#kankei),
        :exec_bun_type(#bun_type), :exec_bun_zokusei(#bun_zokusei),
        :execute(#bunpu), :execute(#daimeisi), :execute(#setuzoku),
        :execute(#segment), :execute(#struct, 30),
        :execute(#struct_io, view), :execute(#wadai),
        :execute(#preio_for_display, out), :execute(#convert),
        :create(#standard_input_file, Obj, "BUNMYAKU:display2.data"),
        set_bunmyaku(Obj),
        :close_input(Obj), !,
        :create(#library_utility, Lib_obj),
        :deactivate(Window),
        :load(Lib_obj, [tjbunmyaku##display_window]),
        :main_disp(#context_disp),
        :activate(Window),
        :putl(Window, "end."),
        :kill(Window), !;
local
set_bunmyaku(Obj) :-
        repeat,
        ( :end_of_input(Obj), !;
          :gett(Obj, Term), set_bunmyaku_data(Obj, Term), fail );
set_bunmyaku_data(_, {chap,CN,_,Display,_}) :- !,
        :init_paragraph_pool(#new_data_pool, display, CN),
        :init_paragraph_pool(#new_data_pool, rule, CN),
        :set_data_pool(#new_data_pool, display, [CN,display], Display);
set_bunmyaku_data(_, {para,CN,PN,Display,_}) :- !,
        :set_data_pool(#new_data_pool, display, [CN,PN], Display);
end.
'''
OURS_ITEM = '{"through (OURS)", tjbunmyaku##disc_ours_through}'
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


def login_com_text(held, ours=False):
    """this session's login.com: INSTALL (4)'s define after the held last
    one, the two menu items after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    items = MENU_ITEMS + ((OURS_ITEM,) if ours else ())
    return held.replace(anchor, anchor + ''.join(',\n           ' + i for i in items))


def ours_classes():
    """the OURS display stage's class (see OURS_THROUGH)"""
    import espc
    d, nerr = espc.parse_text(OURS_THROUGH, 'disc_ours_through')
    ts, _ = compile_packages()
    known = {x.id.split('##')[1]: x.id for x in ts if x.id.startswith(DEFAULT_PACKAGE + '##')}
    t, failed = espc.compile_classes(d, DEFAULT_PACKAGE, known)
    if nerr or failed or any(x.refusals for x in t):
        raise SystemExit('disc: the OURS class does not compile: %r' % (failed,))
    return t


def install(m, ours=False):
    """INSTALL 2 on machine M (OURS: the display stage's class and item)"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_packages()
    if rep['failed'] or rep['refused'] or rep['dropped']:
        raise SystemExit('disc: the packages do not compile whole: %r' % (rep,))
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts + (ours_classes() if ours else []):
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    for d, name, txt in data_files():
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), ours))
    for name, held_font in getattr(mendels, 'SUBSTITUTE_FONTS', ()):
        mendels.substitute_font(m, name, held_font)


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'bun_cut_item': (955, 637), 'through_item': (977, 653), 'ours_item': (977, 669),
    # demo_bun_cut's standard_menu (demo_bun_cut.esp goal/1)
    'to_pool': (98, 79), 'bun_cut_exit': (54, 159),
}


def script(upto=None, ours=False):
    """[(stage, lines)] of the session (simpos_live script lines); OURS:
    the OURS display stage's item in place of through"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('bun_cut', ['click l %d %d' % POS['bun_cut_item'], 'quiet']),
           ('to_pool', ['click l %d %d' % POS['to_pool'], 'quiet']),
           ('bun_cut_exit', ['click l %d %d' % POS['bun_cut_exit'], 'quiet']),
           ('through_menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('through', ['click l %d %d' % POS['through_item'], 'quiet'])]
    if ours:
        out[-1] = ('through_ours', ['click l %d %d' % POS['ours_item'], 'quiet'])
        out += OURS_STAGES
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


# INSTALL 3 (3), HELD: "Input a chapter number and paragraph number for
# display": chapter 1 typed into the menu window's chap field (a click on
# its row, MEASURED on the drawn screen; then 1 and RETURN)
OURS_STAGES = [('chapter', ['click l 280 26', 'quiet', ('text', '1'), 'key enter', 'quiet'])]


def run(upto=None, ours=False):
    """Run the session (knov.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    import kl0 as K
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, ours):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, ours)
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
    made, orig = [], K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##standard_io_window':
            made.append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    sess.disc_windows = made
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
    """{transcripts, files}: the text of each standard_io_window run()
    recorded (its transcript, oldest first; ASCII lines only, the archive's
    text is not in the repository); and, for each file the held route
    writes again (ORACLE_FILES, the archive holds the copy the 1992 run
    wrote), the sizes of the held and the new version and whether they
    are the same text but for the held copy's final newline"""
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
    files = {}
    for name in ORACLE_FILES:
        vs = dict(txtstrct.file_versions(m, HOME, name))
        held, ours = vs.get(1), vs.get(2)
        files[name] = dict(held=len(held or ''), ours=None if ours is None else len(ours),
                           same=ours is not None and held is not None and held == ours + '\n')
    return dict(transcripts=tr, files=files)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(upto, '--ours' in argv)
        print('stop:', stop)
        if '--report' in argv:
            import json
            r = report(sess)
            r.update(stages=list(frames), where=where(sess))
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
