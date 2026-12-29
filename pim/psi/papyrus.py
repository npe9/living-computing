#!/usr/bin/env python3
"""PAPYRUS, the program generation system (IFS No.23, `solver-prover/simpos/
papyrus.tar.Z`, ICOT 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/papyrus.py run [--upto STAGE] [--png DIR] [--report]
        manual 3.1: "PAPYRUS" clicked in the system menu, then the
        session (SESSION below); prints where it stopped (--report: one
        JSON line, for psi/test_papyrus.py; --png DIR: a screen per stage)
    python3 -I psi/papyrus.py packages
        the ten held package files and their classes

The code run is ICOT's own compiled objects, not our compilation (psi/
utter.py's way): INSTALL 5 "Load package files in the directory
"PACKAGE" using the librarian window" (HELD); here the ten held
demo/PACKAGE/*.pak.1 (papyrus 176 classes, lemma_library, system_ext,
system_filter, system_macro, system_pr_ref, system_type, cap_ext,
cap_proof, cap_type) are loaded by psi/librarian.py before login (OURS
time, as psi/utter.py loads its .ptf).  The eleven classes the source
census counts missing as app classes (match, proof_tree, eval_top,
type_parse, goal_menu, subgoals_menu, variable_menu, assumption_menu,
goal_number_window, my_pmacs, string_utility) are all in the held
papyrus.pak.1 (MEASURED 2026-12-10, asm/ptfdump.parse_bytes): nothing of
the application is lost.

The installation (INSTALL, HELD):
  1-3  source.tar's files under me:demo, the directories kept (here the
       text files; the .pak, .font and .sav files are binary and are
       loaded or placed instead, OURS choice);
  5-6  the packages loaded (above);
  7    login.com: `define :- "demo" := [ "me:demo" ].` after the held
       last define, `package :- papyrus.` for the held `package :- user.`
       and the item {"PAPYRUS", papyrus} at the end of the system menu's
       second column (HELD lines, OURS places);
  8    demo/FONT's fonts in >sys>font: cap_11, cap_7, cap_7b, test_11b,
       kanji_16b (HELD files, each converted to the device's f822 layout
       by psi/fuzclust.f822_of, OURS: the records and dots the held
       file's); kanji_16 stays psi/kanji_font.py's (the held file is the
       same size class; OURS choice, as every app run uses that one).

Third-party files: the archive (docs/nonlocal/ifs/solver-prover/simpos/
papyrus.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import io
import os
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'solver-prover/simpos/papyrus.tar.Z'
DEMO = '>sys>user>pmpsi>demo'                       # "demo" := [ "me:demo" ] (HELD), me: as simpos_fs.ME
DEFINE = '"demo"  := [ "me:demo" ]'                 # INSTALL 7 (HELD)
MENU_ITEM = '{"PAPYRUS", papyrus}'                  # INSTALL 7 (HELD)
# INSTALL 5's packages, papyrus first (the order OURS; each class names its
# own package's classes qualified or in its own package)
PACKAGES = ('papyrus', 'lemma_library', 'system_type', 'system_ext', 'system_macro',
            'system_pr_ref', 'system_filter', 'cap_type', 'cap_ext', 'cap_proof')
FONTS = ('cap_11', 'cap_7', 'cap_7b', 'test_11b', 'kanji_16b')
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{path under demo/: bytes} of the held source.tar (nested in the
    archive), read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        outer = dict(X.archive(ARCHIVE))
        t = tarfile.open(fileobj=io.BytesIO(outer['source.tar']))
        _FILES = {}
        for mem in t.getmembers():
            if mem.isreg() and mem.name.startswith('./demo/'):
                _FILES[mem.name[len('./demo/'):]] = t.extractfile(mem).read()
    return _FILES


def text(data):
    import espc
    return espc.esplex.decode(data)[0].replace('\x00', '')


def text_files():
    """[(directory, name, text)]: INSTALL 3's files that are text (the
    version suffix `.1` dropped from the name: the file's version 1)"""
    out = []
    for n in sorted(archive()):
        d, name = n.rsplit('/', 1)
        if d in ('PACKAGE', 'FONT', 'P_TERM/KL1_SAV'):
            continue
        assert name.endswith('.1'), n
        out.append((DEMO + '>' + d.replace('/', '>'), name[:-2], text(archive()[n])))
    return out


def login_com_text(held):
    """this session's login.com: INSTALL 7's define after the held last one,
    its package for the held one, its item after the second column's last
    (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    pkg = 'package :- user .'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    assert held.count(pkg) == 1, 'login.com: the package line moved'
    held = held.replace(pkg, 'package :- papyrus .')
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


HELD_READ = {}          # class id -> kl0.load_held_clauses' answer (the last install)


def install(m, rule=False, standins=True):
    """INSTALL 1-8 on machine M; RULE: manual 3.9 1(b)'s expansion rule
    class too (rule_class); STANDINS: STANDIN_ADDS too (a machine that has
    them already: False)"""
    import chal
    import fuzclust
    import mendels
    import simpos_fs as FS
    import txtstrct
    import kl0 as K
    import ptfdump as P
    if standins:
        import drawing
        for t in standin_templates():
            drawing.replace(m, t)
    # INSTALL 6 (HELD), "Save all classes using the librarian window": each
    # has its template file, so Load finds a held proof (manual 3.3.1)
    m.saved_classes = set()
    for p in PACKAGES:
        data = archive()['PACKAGE/%s.pak.1' % p]
        m.lib.load_ptf(data, p)
        # kl0 reads a held class's constant pool from its ptfdump record,
        # found through held.PTF (kl0._record); these files are not in that
        # table (they are nested in source.tar), so their records are
        # entered here (OURS)
        for r in P.parse_bytes(data)[2]:
            K._RECORDS[r['id']] = r
            m.saved_classes.add(r['id'])
            K.SIMPOS_MODELS[(r['id'], 'class', 'package_name', 2)] = package_name
            K.SIMPOS_MODELS[(r['id'], 'class', 'class_id', 2)] = class_id
            # the clauses asserted into the class before it was saved (the
            # logics' type / ext / macro data, the held proofs and lemmas):
            # kl0.load_held_clauses (F6 eleventh milestone; open decision 2)
            HELD_READ[r['id']] = K.load_held_clauses(m, r)

    # a class made in the session (the classes PAPYRUS makes from terms,
    # librarian_simpos make_class_template_from_internal_format/4, and the
    # rule class) answers class_id/2 and package_name/2 too, whatever its
    # natures (OURS: these two are every class's, see package_name)
    add = m.lib.add

    def added(t, *a, **kw):
        r = add(t, *a, **kw)
        K.SIMPOS_MODELS[(t.id, 'class', 'package_name', 2)] = package_name
        K.SIMPOS_MODELS[(t.id, 'class', 'class_id', 2)] = class_id
        return r
    m.lib.add = added

    for d, name, txt in text_files():
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    if rule:
        rule_class(m)
    filter_classes(m)
    for name in FONTS:
        fuzclust.place_font(m, name + '.font', fuzclust.f822_of(archive()['FONT/%s.font.1' % name]))


RULE_NAME = 'implication_logic'                  # manual 3.9 1(a)iii E (PRINTED)


def rule_class(m):
    """Manual 3.9 1(b): "Define the expansion rule class of the
    intuitionism implication logic", the class system_pr_ref##
    implication_logic (PRINTED, manual p28-29: `use_package(system_pr_ref).
    class implication_logic has ... end.`).  The text is the held
    demo/RULE/implication_i.esp.1, the same definition under the name
    implication_i (HELD; the manual's printed copy differs only in the
    name, read from the page image, and in OCR noise), with the manual's
    class name.  The manual does not say how the class is defined (the
    Librarian's Catalogue would do it); here it is compiled by psi/espc.py
    into system_pr_ref and put in the library before login, as the .pak
    files are (OURS time and route)."""
    import espc
    txt = text(archive()['RULE/implication_i.esp.1'])
    assert txt.count('class implication_i has') == 1, 'RULE/implication_i.esp: the class line moved'
    txt = txt.replace('class implication_i has', 'class %s has' % RULE_NAME)
    ts, failed = espc.compile_text(txt, 'system_pr_ref', path='RULE/implication_i.esp')
    if failed or len(ts) != 1 or ts[0].refusals:
        raise espc.CompileRefusal('papyrus', 'the rule class: %r %r' % (failed, [t.refusals for t in ts]))
    m.lib.add(ts[0])


FILTER_ESP = os.path.join(HERE, 'papyrus_esp', 'system_filter.esp')
FILTERS = ('nj', 'implication_logic')           # setup window p16: the logic's name


def filter_classes(m):
    """The filter classes system_filter##nj and system_filter##
    implication_logic, RECONSTRUCTED (psi/papyrus_esp/system_filter.esp:
    manual p16 "filter class", p26-27 3.8.2 `:evaluate(Class,Program,
    Out)`; the body hands the program to the held system_filter##mu,
    INFERENCE).  Not held: system_filter.pak holds only `mu`.  Compiled by
    psi/espc.py into system_filter and put in the library before login, as
    the .pak files are (OURS time and route); Extract (manual 3.5, 3.9
    step 3) finds them through my_extract.esp current_filter/2."""
    import espc
    with open(FILTER_ESP, encoding='utf-8') as f:
        txt = f.read()
    ts, failed = espc.compile_text(txt, 'system_filter', path='papyrus_esp/system_filter.esp')
    if failed or sorted(x.id for x in ts) != sorted('system_filter##' + n for n in FILTERS) or \
            any(x.refusals for x in ts):
        raise espc.CompileRefusal('papyrus', 'the filter classes: %r %r' % (failed, [x.refusals for x in ts]))
    for x in ts:
        m.lib.add(x)


# Methods SIMPOS's window classes had and psi/standin lacks, for PAPYRUS's
# sessions only (app_link.App standin_adds' form; psi/papyrus_link.py gives
# them to its machine).  Each INTERPOLATED: the selector USAGE of the held
# member named, the body OURS
STANDIN_ADDS = {
    # refresh (STRUCTURE menu): my_pdl_print.esp:76 `:message(Window,"pretty
    # printing ...")`, my_reader.esp:41; as standard_editor's message/2
    'pmacs_window': ''':message(Window, S) :- :echo(Window, S);
''',
    # Help: text_window.esp:187-189 `:read_file(Editor,FileName,_)`, then
    # current_buffer/2 made read-only: the file's buffer visited
    'standard_editor': ''':read_file(Editor, Path, B) :-
        :find_file(Editor, Path), :current_buffer(Editor, B);
''',
}


def standin_templates():
    """the stand-ins of STANDIN_ADDS, compiled (app_link.App.standins)"""
    import app_link

    class Adds(app_link.App):
        standin_adds = STANDIN_ADDS
    return Adds().standins()


def package_name(m):
    """:package_name(Class, ^Package) -- the package of a class, as an atom.
    For this session only (OURS, installed by install() on the held
    papyrus classes): the held papyrus##editor_library's after-demon of
    create/2 sends it to its own class and keeps the answer, which it
    later joins to a class name as `Package##Class` (demo/EDITOR/
    editor_lib.esp.1:9-13, 119-130).  A method of every class (class
    `class`, as class_name/2, kl0.py step 3m); it belongs in kl0.py, which
    is another agent's file while this is written (2026-12-10).  LABEL:
    INFERENCE (selector USAGE; the answer an atom, as class_name/2's)"""
    import kl0 as K
    c = K.deref(m.x[1])
    if not isinstance(c, K.ClassRef):
        raise K.Refusal('simpos', 'package_name/2 of %r' % (c,))
    return m.proceed() if m.unify(m.x[0], K.Atom(c.cid.split('##', 1)[0])) else m.fail()


def class_id(m):
    """:class_id(Class, ^Id) -- the id of a class, the atom
    'Package##Name'.  For this session only (OURS, installed by install()
    on the held papyrus classes, so a class made at run time with one of
    them as its nature inherits it): the held papyrus##editor_cc
    assert_data/6 sends it to the theorem's type definition class it has
    just made and passes the answer to papyrus_library assert_data/4 as
    the class (demo/EDITOR/editor_cc.esp.1:245-248), which sends it on as
    library_utility assert/3's class (demo/DATA_BASE/library.esp.1:
    190-191).  A method of every class, as package_name/2; it belongs in
    kl0.py, another agent's file while this is written (2026-12-10).
    LABEL: INFERENCE (selector USAGE; the answer an atom with its
    package, as library_utility's class names are given elsewhere,
    `'system_type##mu'`, library.esp.1:69)"""
    import kl0 as K
    c = K.deref(m.x[1])
    if not isinstance(c, K.ClassRef):
        raise K.Refusal('simpos', 'class_id/2 of %r' % (c,))
    return m.proceed() if m.unify(m.x[0], K.Atom(c.cid)) else m.fail()


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'papyrus_item': (977, 637),
}
SESSION = [('load', ['click l 45 298', 'quiet']),
           ('name', ['click l 400 820', 'quiet', 'type implication', 'key enter', 'quiet']),
           ('theorem', ['type a=>(a=>b)=>b', 'key enter', 'quiet']),
           ('type_class', ['key enter', 'quiet']),
           ('ext_class', ['key enter', 'quiet'])]
# the logic implication_logic (manual 3.9 1(c)): a then b (manual 2(a))
AB = [('type_a', ['type prop', 'key enter', 'quiet']),
      ('type_b', ['type prop', 'key enter', 'quiet'])]
STEP1 = [('definition', ['click l 80 375', 'quiet']),
         ('macro_mode', ['click l 40 62', 'quiet']),
         ('macro_compile', ['click l 50 94', 'quiet']),
         ('macro_file', ['click l 250 200', 'quiet', 'type me:demo>MACRO>implication_i.mac', 'key enter', 'quiet']),
         ('macro_user', ['type system', 'key enter', 'quiet']),
         ('macro_class', ['type implication_logic', 'key enter', 'quiet']),
         ('macro_nature', ['key enter', 'quiet']),
         ('macro_done', ['key enter', 'quiet']),
         ('type_mode', ['click l 40 30', 'quiet', 'click l 50 94', 'quiet']),
         ('type_file', ['click l 250 200', 'quiet', 'type me:demo>TYPE>implication_i.def', 'key enter', 'quiet',
                        'type system', 'key enter', 'quiet', 'type implication_logic', 'key enter', 'quiet',
                        'key enter', 'quiet']),
         ('type_macro', ['type implication_logic', 'key enter', 'quiet']),
         ('type_done', ['key enter', 'quiet']),
         ('ext_mode', ['click l 40 46', 'quiet', 'click l 50 94', 'quiet']),
         ('ext_file', ['click l 250 200', 'quiet', 'type me:demo>EXT>implication_i.ext', 'key enter', 'quiet',
                       'type system', 'key enter', 'quiet', 'type implication_logic', 'key enter', 'quiet',
                       'key enter', 'quiet']),
         ('ext_done', ['key enter', 'quiet']),
         ('definition_exit', ['click l 40 206', 'quiet']),
         ('setup', ['click l 60 327', 'quiet', 'click l 60 327', 'quiet']),
         ('setup_default', ['click l 110 371', 'quiet']),
         ('setup_logic', ['click l 240 40', 'quiet', 'type implication_logic', 'key enter', 'quiet']),
         ('setup_do_it', ['click l 40 194', 'quiet'])]
PROVE = [('goal_select', ['click r 300 54', 'quiet']),
         ('prover', ['click l 58 478', 'quiet']),
         ('prover_do_it', ['click l 205 567', 'quiet']),
         # manual 3.9 step 3(a) (3.5): Extract from the STRUCTURE menu (y
         # 509 on the drawn screens, MEASURED): "Extracting start ...",
         # the logic's filter class (RECONSTRUCTED, filter_classes), "end."
         ('extract', ['click l 63 509', 'quiet']),
         # 3(b) (3.6): execute (y 525, MEASURED): "Put program to executor
         # ..." and "fail!": p_term_execute put/2 needs the P_TERM execution
         # system's string-io device open ("if the execution system is
         # created", manual p30), which psi/papyrus_link.py runs on PIMOS
         ('execute', ['click l 63 525', 'quiet'])]
# the logic system(nj) (papyrus.init): since the F6 eleventh milestone its
# held type and macro data are read (kl0.load_held_clauses), so Load asks
# the types of a and b as the manual route does, and the nj prover proves
# the theorem (before: one prompt, for `true`, then "Error : apply(true,
# a=>(a=>b)=>b)": the data was not read)
ROUTES = {'start': SESSION + AB + PROVE, 'manual': STEP1 + SESSION + AB + PROVE}
# a proof the archive holds, loaded by name (manual 3.3.1): the package
# cap_proof, the logic, macro and execution class its own.  With PIMOS:
# psi/papyrus_link.py
for _name in ('imp_test', 'primes'):
    ROUTES[_name] = [('load', SESSION[0][1]),
                     ('name', ['click l 400 820', 'quiet', 'type ' + _name, 'key enter', 'quiet']),
                     # "type definition (...) object exist.Over load (Y/N) ?",
                     # then ext's: the installed ones kept
                     ('type_kept', ['type n', 'quiet']), ('ext_kept', ['type n', 'quiet']),
                     ] + PROVE[-2:]
# the held proof imp_test changed and saved (manual 3.3.4, 3.3.5; psi/
# test_papyrus_edit.py): the right click selects a goal, press closes or
# opens its reason, Delete asks (yes, its place MEASURED)
_LOADED = ROUTES['imp_test'][:4]
_SAVE = [('save', ['click l 60 310', 'quiet'])]


def _press(x, y, *names):
    return [(n, ['click r %d %d' % (x, y), 'quiet', 'click l 60 541', 'quiet']) for n in names]


_ROOT, _INNER = (260, 54), (300, 138)
ROUTES.update(
    save=_LOADED + _SAVE,
    press=_LOADED + _press(*_INNER, 'pressed') + _SAVE,
    press_open=_LOADED + _press(*_INNER, 'pressed', 'opened') + _SAVE,
    press_all=_LOADED + _press(*_ROOT, 'pressed', 'opened') + _SAVE,
    delete=_LOADED + [('delete', ['click r %d %d' % _INNER, 'quiet', 'click l 60 446', 'quiet']),
                      ('delete_yes', ['click l 150 475', 'quiet'])] + _SAVE)
# 2026-12-28: manual 3.9's proof as the prover makes it, opened and saved
# (TR-809 Fig. 11 prints it)
ROUTES['proved'] = STEP1 + SESSION + AB + PROVE[:3] + _press(300, 54, 'opened') + _SAVE
RULE_ROUTES = ('manual', 'proved')


def script(upto=None, route='start'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('papyrus', ['click l %d %d' % POS['papyrus_item'], 'quiet'])] + ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='start'):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, rule=route in RULE_ROUTES)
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
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'start'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'papyrus_%d_%s.png' % (1 + i, name)))
        return 0
    if argv and argv[0] == 'packages':
        import ptfdump as P
        for p in PACKAGES:
            name, _a, recs = P.parse_bytes(archive()['PACKAGE/%s.pak.1' % p])
            print(name, len(recs), ' '.join(r['id'].split('##')[1] for r in recs))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
