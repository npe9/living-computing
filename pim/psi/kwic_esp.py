#!/usr/bin/env python3
"""KWIC on ESP, "A Sentence Retrieval Tool: KWIC-ESP" version 2
(kwic-esp-002; IFS No.47, `natural-lang/simpos/kwic-esp-002.tar.Z`, ICOT
1992): an ESP application for SIMPOS alone (docs/apps_plan.md §4), run on
kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/kwic_esp.py compile
        the INSTALL's catalogued files (src/*.mac, then src/*.esp) compiled
        by psi/espc.py into the package yourei_v2; the dropped, failed and
        refused items listed
    python3 -I psi/kwic_esp.py run [--upto STAGE] [--png DIR] [--report]
        doc/kwman.tex §2.1 (HELD; kwic.toc p.9-10): "KWIC" from the system
        menu, the top menu `KWIC system`, then the route's stages; prints
        where it stopped (--report: one JSON line, for psi/test_kwic_esp.py;
        --png DIR: a screen per stage, kwic_esp_N_STAGE.png)

Held compiled code: none.  The archive's 93 members are doc/ (the manual's
TeX, the class specifications, INSTALL, README), src/ (31 ESP files: 28
.esp, 3 .mac macro-bank files; plus standard.decl, idiom.def, keyword.def,
keyMacro.def, yourei.constant) and db/ (the 16 .cil texts, 11 MB, and
idiom): MEASURED 2026-12-12, its tar listing.  So this is espc over the
held source, as psi/cal_esp.py.

The installation (doc/INSTALL, HELD):
  (1)  the logical name "ltbroot:" (here a system alias for ME>ltbroot,
       OURS place) and its subdirectories source>kwic;
  (2)  the source program and the text database copied into
       ltbroot:source>kwic (text, as psi/txtstrct.py puts them; the .cil
       texts are not placed: see the README page, "the database");
  (3)  the librarian catalogues *.mac and *.esp in the package yourei_v2:
       here every class compiled into yourei_v2 and put in the machine's
       library before login (OURS time, as psi/cal_esp.py);
  (4)-(5) dtc and dbm (the declaration and the text database translated):
       not on the route of this page's first stages (the README page);
  (6)  me:kwic_files with yourei.constant and the keyword macro file
       (INSTALL names "keyword_macro.def"; the code opens
       "me:kwic_files>keyMacro.def", sysInfo.esp:57, so the held code's name
       is used, HELD code over the README, as CAL), and the login.com item
       {"KWIC", yourei_v2##sysLoader} at the end of the system menu's second
       column (HELD line, OURS place).

Third-party files: the archive is read in memory only; nothing from it is
written to the repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'natural-lang/simpos/kwic-esp-002.tar.Z'
PACKAGE = 'yourei_v2'                           # INSTALL (3) (HELD)
DECL_PACKAGE = 'db29s'                          # yourei.constant (HELD)
SRC_DIR = 'kwic-esp/src/'
ME = '>sys>user>pmpsi'                          # simpos_fs.ME
LTBROOT = ME + '>ltbroot'                       # INSTALL (1) "ltbroot:" (OURS place)
SOURCE = LTBROOT + '>source>kwic'               # INSTALL (1), (2) (HELD)
FILES = ME + '>kwic_files'                      # INSTALL (6)(a) "me:kwic_files" (HELD)
DBS_ALIAS, DBS = 'DBS', ME + '>dbs'             # yourei.constant "DBS:DB29S>DB_FILE" (HELD); OURS place
MENU_ITEM = '{"KWIC", yourei_v2##sysLoader}'    # INSTALL (6)(b) (HELD)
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
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


# Source rewrites of this session (OURS, cal_esp.py NAMED_CALL's way):
# {member: [(held text, compiled text, why)]}, each held text found exactly
# once.
#
# winWithIcon (windows.esp:444-469) reads with_icon's slot `display`, the
# icon's own window: after:create prepares it, put_icon_title/2,
# set_icon_font/2 and set_icon_position/3 send put_title/2, set_font/2,
# set_position/3 to it (HELD USAGE).  The with_icon stand-in has no such
# slot, and adding one there (with an object that answers those) would be
# inherited by the pimmcsp windows (test_csp's rows, as cal_esp.md "Pins
# moved").  So winWithIcon gets an OURS nature, kwic_icon_display_slot
# (ICON_SRC), whose `display` is an object that takes those sends and draws
# nothing: the icon a closed window shows is still the stand-in's
# window_icon (with_icon.esp close/1).
REWRITES = {
    SRC_DIR + 'windows.esp': [
        ('class winWithIcon has\n\n% with_kwic_icon %\n\n    nature\n        with_icon ;',
         'class winWithIcon has\n\n% with_kwic_icon %\n\n    nature\n        with_icon , kwic_icon_display_slot ;',
         'with_icon display slot'),
        # outDev.esp:499-501 blinks the message, `:background(Mw,black), :beep(Mw)`, as
        # scrolls.esp's marker below (2026-12-27)
        ('class winMessage has\n\n% kwic_message %\n\n    nature\n        with_border ,',
         'class winMessage has\n\n% kwic_message %\n\n    nature\n        with_border , as_graphics , with_bell ,',
         'winMessage background and beep'),
    ],
    # the middle button in the output window is its command menu (kwod.tex
    # "ファイル，プリンタ，テキスト・バッファ出力": 用例表示部をマウス中1回クリック,
    # HELD; displays.esp:417-418 command(mouse#m, _, output_menu), mouse#mm):
    # the coordinator stand-in gives it to its window manipulator unless a
    # window owns it (coordinator.esp own_middle/3; 2026-12-27, OURS place)
    SRC_DIR + 'displays.esp': [
        ('    Prog!output_window := Window,\n',
         '    Prog!output_window := Window,\n'
         '    :own_middle( #coordinator , Window , m ), :own_middle( #coordinator , Window , mm ),\n',
         'the output window owns the middle button'),
    ],
    # the output window's black marker (`:background(Obj,black)`, :919): a
    # window class with no as_graphics among its natures, where the
    # stand-ins have background/2 (2026-12-27; INFERENCE that SIMPOS has it
    # for every window)
    SRC_DIR + 'scrolls.esp': [
        ('class srlH_marker has\n\n% kwic_horizontal_scroll_marker %\n\n    nature\n        with_border ,',
         'class srlH_marker has\n\n% kwic_horizontal_scroll_marker %\n\n    nature\n        with_border , as_graphics ,',
         'srlH_marker background'),
    ],
    SRC_DIR + 'dtCompiler.esp': [
        (':set_package( LibUtil , DeclPackage ),\n    :catalogue( LibUtil , [ DeclSource ] , DeclId );',
         ':catalogue( LibUtil , [ use_package( DeclPackage ) , DeclSource ] , DeclId );',
         'the declaration table catalogued in its package'),
    ],
    # the same for INSTALL (5): dbD_Maker check_catalogue_Dic/4
    # (dbDM.esp:197-202) sets the library utility's package to the
    # dictionary's (db29s) and catalogue_DictionarySource/4 (:1139)
    # catalogues the made dictionary classes (dic, dic1, dic_SBB, ...) with
    # it; the held Librarian copy would put them in the process's package
    # (as dtCompiler's above), and the keyword sheet then finds no
    # db29s##dic.  OURS: the package named by use_package/1 before them,
    # read back from the utility (the stand-in's get_package/2)
    SRC_DIR + 'dbDM.esp': [
        ('    :catalogue( LiU_C , DicSource , DicIds ),!,',
         '    :get_package( LiU_C , DicPackage ),\n'
         '    :catalogue( LiU_C , [ use_package( DicPackage ) | DicSource ] , DicIds ),!,',
         'the dictionary catalogued in its package'),
    ],
    # inEditor_Operator's operator table (inEditor1.esp:784) names the
    # atom `<+`; the shared lexer (asm/simpos_census/esplex.py) splits the
    # run into `<` and the prefix `+` (its rule for `X<+1`), and the class
    # was dropped (`expected ')' got '+'`).  DEC-10 Prolog reads the run
    # as one atom; quoted here, the same atom (OURS; the lexer is shared
    # with the census, whose other rows the change would move)
    SRC_DIR + 'inEditor1.esp': [
        ('op( <+       , [ fx ]', "op( '<+'     , [ fx ]", 'the atom <+ quoted'),
        ('    nature\n        esp_operator_pool ;',
         '    nature\n        esp_operator_pool , kwic_op_table_slot ;',
         'esp_operator_pool op_table slot'),
    ],
}
# dtCompiler catalogue_DeclSource/5 (dtCompiler.esp:856-859) sets the
# library utility's package and catalogues the made class term in it.  The
# held Librarian copy that catalogues (cil ds_bep.esp:3023-3040
# set_package_and_macro_info/2) takes the PROCESS's package; its library
# utility's set_package/2 is commented out (:3151, `% 90/ 1/30`), and the
# library_utility stand-in keeps the package only for get_package/2.  The
# copy's way to name a term's package is a use_package/1 term before it
# (special_term; PAPYRUS's create_data_class/4 does so).  INFERENCE: the
# 1990 library utility catalogued in the package set; the rewrite gives
# the same with the copy's own use_package/1.  Not a change to the shared
# stand-in, whose catalogue/3 PAPYRUS uses.
# The machine built-ins new_atom/1 and value/2 (owner decision, 2026-12-12,
# "do recommended": psi/readme/kwic_esp.md "Open decisions" 1 (b)).  espc
# has no witnessed opcode for either (docs/esp_census.md), so INSTALL (5)'s
# dbD_Maker is refused at compile.  Until F6 settles their opcodes, each
# CALL SITE the route reaches is rewritten to a send to the OURS class
# kwic_builtin (KWIC_BUILTIN_SRC), whose methods are Python models
# (builtin_new_atom, builtin_value).  ONE flag turns the whole of it off:
# with OURS_BUILTINS False the held calls are compiled as held (and
# refused), the round-one refusals come back (test_kwic_esp
# test_builtins_off).  The meanings:
#   new_atom(Atom): "Generate a new atom, and unify it with Atom." PRINTED,
#     the ESP manual's Overview (ESPtex overview-e.tex:2724-2725, "KL0
#     Built-In Predicates" (1) Data handling, type 2).  OURS: the atom's
#     name, kwic_new_atom_N (N counted per machine), plain so that a class
#     source made from it reads back.  Also listed, `new_atom(^X)`, in
#     TR-044 (KL0 reference, 1984) Appendix A PDF p39 (folio A-2), A.3
#     Object Creation.
#   value(X, V): the ESP manual does not describe it (its TeX has the word
#     only in a compiled-code figure, program-e.tex:8730; the cil KL0
#     table, cil_kl0.esp:277, wraps it without a comment).  The signature
#     is PRINTED in TR-044 Appendix A PDF p39 (folio A-2), A.2 "Data Type
#     and Attributes", `value(?X, ^Value)` beside `type(?X, ^Type)`, with
#     no prose.  The meaning is INFERENCE from
#     its held uses, the value part of X's tagged word as an integer:
#     kappa2 KP_BFMOM.ESP:207-208 `value(STR,ADR), word(ADR,Tag,Value0)`
#     (a string's address), cal-esp deb2.12 kernel.esp:392 `value(PH,PV),
#     PV /\ 16#"800000"` (a predicate header's value bits).  OURS body: an
#     integer is itself, an atom its interning number (kl0 Atom.numbers);
#     anything else (an address) is refused, not invented.
OURS_BUILTINS = True
# The call sites, as (pattern, replacement, why).  value/2 has one call in
# KWIC (dbDM.esp:575, dbD_Maker set_out_of_tags_to_key_string/3);
# new_atom/1 has 15 (dbDM.esp:1619, the owner's two named sites with
# value/2; then, as the route reached them, every other: the slot inits
# `null` of dbDM_jukugo_search and dbSearch_TaglessSearch, `eol`,
# `select_all`/`all_but_selected`, the scrolling areas' NONE, the macro
# bank rsx_trie_macro's EOD, ...).  One pattern covers them all, so the
# set is the held text's, not a list kept by hand (test_builtin_sites pins
# the count per file).
BUILTIN_REWRITES = [
    (r'(?<![\w:#])new_atom\(\s*([A-Z_]\w*)\s*\)', r':new_atom( #kwic_builtin , \1 )',
     'new_atom/1 (OURS builtin)'),
    (r'(?<![\w:#])value\(\s*Value\s*,\s*ValueCode\s*\)', r':value( #kwic_builtin , Value , ValueCode )',
     'value/2 (OURS builtin)'),
    (r'(?<![\w:#])apply\(\s*Code\s*,', r':apply( #kwic_builtin , Code ,',
     'apply/2 (OURS builtin)'),
]
KWIC_BUILTIN_SRC = """class kwic_builtin has
:new_atom(C, A) :- true;
:value(C, X, V) :- true;
:apply(C, D, A) :- true;
end.
"""
# apply/2 (an extension of the owner's decision: the route reached it in
# fncSort, sorting the syutten table at the end of dbm's reading,
# dbDM.esp:399-400).  PRINTED: TR-044 (KL0 reference, 1984) Appendix A
# PDF p42 (folio A-5), A.11 Program Control: `apply(Definition,
# Arguments)` (OCR vis+tes+ndl agree); its use, fncSort quick/4 and thru/7
# (functions.esp:631, :652, :656) and fncListIndex (:1079, :1126):
# `apply(Code, {A, B, C})`, Code a slot made by `:get_a_code(#library,
# fncSort, l, [], compare_vector_ascending, 3, Code)` (:590-601), "the code
# of one local (l) predicate" (psi/readme/librarian.md get_a_code/7).
# INFERENCE: apply calls the predicate Definition with the elements of
# the vector Arguments as its arguments.  OURS: the code is the term
# kwic_code(ClassId, Name, Arity) that get_a_code/7 gives for Kind l here
# (the library model refuses Kind l: wrapped in the driver,
# get_a_code_local), and builtin_apply enters that local predicate.


def builtin_sites(t):
    """[(why, count)] of BUILTIN_REWRITES in the text T"""
    import re
    return [(why, len(re.findall(pat, t))) for pat, _r, why in BUILTIN_REWRITES]


def builtin_new_atom(m):
    """kwic_builtin new_atom/2 (above): a fresh atom"""
    import kl0 as K
    n = getattr(m, 'kwic_new_atoms', 0)
    while True:
        n += 1
        name = 'kwic_new_atom_%d' % n
        if name not in K.Atom.table:
            break
    m.kwic_new_atoms = n
    return m.proceed() if m.unify(m.x[0], K.Atom(name)) else m.fail()


def builtin_apply(m):
    """kwic_builtin apply/3 (above): enter the local predicate the code
    names, its arguments the vector's elements (the caller's continuation
    kept, as a call)"""
    import kl0 as K
    c, a = K.deref(m.x[0]), K.deref(m.x[1])
    if not (isinstance(c, K.Vec) and len(c.args) == 4 and K.deref(c.args[0]) == K.Atom('kwic_code')
            and isinstance(a, K.Vec)):
        raise K.Refusal('simpos', 'apply/2 of %r, %r (OURS model: a kwic_code and a vector)' % (c, a))
    cid, name, n = K.deref(c.args[1]).name, K.deref(c.args[2]).name, K.deref(c.args[3])
    if len(a.args) != n:
        raise K.Refusal('simpos', 'apply/2: %s/%d given %d arguments' % (name, n, len(a.args)))
    p = [q for q in m.lib.templates[cid].locals if (q.name, q.arity) == (name, n)][0]
    for i, v in enumerate(a.args):
        m.x[i] = v
    m.enter_pred(p)
    m.pc = (m.code(cid), p.offset)


def get_a_code_local(inner):
    """library get_a_code/7 with Kind l and Sort [] (above): the code of
    the local predicate Name/Arity of the class, kwic_code(ClassId, Name,
    Arity) (OURS); fails when the class has no such local.  Any other
    Kind goes to the library model"""
    def model(m):
        import kl0 as K
        kind, sort = K.deref(m.x[1]), K.deref(m.x[2])
        if kind != K.Atom('l') or sort != K.NIL:
            return inner(m)
        c, name, n = K.deref(m.x[0]), K.deref(m.x[3]), K.deref(m.x[4])
        if not (isinstance(c, K.Atom) and isinstance(name, K.Atom) and isinstance(n, int)):
            raise K.Refusal('simpos', 'library get_a_code/7 on %r %r %r' % (c, name, n))
        cid = c.name if '##' in c.name else PACKAGE + '##' + c.name
        t = m.lib.templates.get(cid)
        if t is None or not any((q.name, q.arity) == (name.name, n) for q in t.locals):
            return m.fail()
        code = K.Vec([K.Atom('kwic_code'), K.Atom(cid), name, n])
        return m.proceed() if m.unify(m.x[5], code) else m.fail()
    return model


def builtin_value(m):
    """kwic_builtin value/3 (above): the value part of an integer or an atom"""
    import kl0 as K
    x = K.deref(m.x[0])
    if isinstance(x, bool) or not isinstance(x, (int, K.Atom)):
        raise K.Refusal('simpos', 'value/2 of %r (OURS model: integers and atoms only)' % (x,))
    v = x if isinstance(x, int) else K.Atom.numbers[x.name]
    return m.proceed() if m.unify(m.x[1], v) else m.fail()


# inEditor_Operator set_operators/1 (inEditor1.esp:749-753, HELD) sends
# `:clear(OpPool!op_table)` before adding KWIC's keyword operators: the
# SIMPOS esp_operator_pool had a slot op_table (HELD USAGE; the class body
# is lost, standin/esp_operator_pool.esp).  The stand-in keeps its
# operators in `operators`, and a slot added there would be inherited by
# PAPYRUS's, EUODHILOS's and SUM's pools.  So inEditor_Operator gets an
# OURS nature, kwic_op_table_slot, whose op_table answers clear/1 and does
# nothing.  INFERENCE: clear empties the pool's table so that only KWIC's
# operators are left; OURS: not modelled (the stand-in's empty pool means
# ESP's operators, and those stay)
ICON_SRC = """class kwic_op_table_slot has
instance
attribute op_table is kwic_op_table;
end.
class kwic_op_table has
instance
:clear(T);
end.
class kwic_icon_display_slot has
instance
attribute display is kwic_icon_display;
end.
class kwic_icon_display has
instance
:prepare(D);
:put_title(D, T);
:set_font(D, F);
:set_position(D, X, Y);
end.
"""


def held_text(member):
    """the held file's text as compiled here (REWRITES applied)"""
    import re
    t = text(member)
    for old, new, why in REWRITES.get(member, ()):
        assert t.count(old) == 1, '%s: the text of rewrite %r moved' % (member, why)
        t = t.replace(old, new)
    if OURS_BUILTINS:
        for pat, rep, _why in BUILTIN_REWRITES:
            t = re.sub(pat, rep, t)
    return t


def sources():
    """INSTALL (3): "catalogue ltbroot:source>kwic>*.mac and *.esp", in that
    order, each in name order (OURS order within a pattern).  dbOutput_o.esp
    defines dbOutput.esp's two classes again; the first definition is kept
    (espc.compile_classes), so the name order chooses dbOutput.esp"""
    names = sorted(n for n in archive() if n.startswith(SRC_DIR))
    return [n for n in names if n.endswith('.mac')] + [n for n in names if n.endswith('.esp')]


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], classes=0, dups=0)
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(held_text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        names = [d['name'] for d in defs if d['kw'] == 'class']
        rep['classes'], rep['dups'] = len(names), len(names) - len(set(names))
        ours, _n = espc.parse_text(ICON_SRC + (KWIC_BUILTIN_SRC if OURS_BUILTINS else ''),
                                   '<kwic_esp.py ICON_SRC>')
        rep['ours'] = [d['name'] for d in ours]
        ts, failed = espc.compile_classes(defs + ours, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held):
    """this session's login.com: the KWIC item after the second column's
    last (OURS place)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


# INSTALL (2): the files copied into ltbroot:source>kwic.  Here only the
# data files the code reads (sysInfo.esp:57-63 keyword files, the
# declaration, the idiom definitions, the constants); the ESP sources are
# catalogued (compiled above), not read from the directory on this route,
# and dbFile.esp holds a form feed that txtstrct.put_file's JIS text has no
# code for (OURS subset)
DB_DIR = 'kwic-esp/db/'
DB_FILES = ('5G.cil', 'idiom')
DATA_FILES = ('idiom.def', 'keyMacro.def', 'keyword.def', 'standard.decl', 'yourei.constant')


def add_alias(m, name, path):
    """a system logical name NAME: -> PATH (INSTALL (1)(a) "define logical
    name"; simpos_fs's system alias list, OURS form)"""
    import kl0 as K
    W = K.ClassRef('simpos##world')
    m.set_slot(W, 'system', K.Cons(K.Cons(K.Str(name), K.Cons(K.Str(path), K.NIL)),
                                   m.get_slot(W, 'system')))


# The output window's size (2026-12-27).  The user draws the window with the
# mouse (displays.esp:125-131 `size(manipulator)`), which is not stood in:
# the window comes out one example high.  The held yourei.constant has the
# setting that gives the size instead, written out but commented out,
# `%display_window_size(1100,500).`; True takes the `%` off (OURS: the
# numbers are the file's own), as the `search` route does
DRAWN_WINDOW = [False]


def constants(name):
    t = text(SRC_DIR + name)
    if name == 'yourei.constant' and DRAWN_WINDOW[0]:
        assert t.count('\n%display_window_size(1100,500).') == 1
        t = t.replace('\n%display_window_size(', '\ndisplay_window_size(')
    return t


def install(m):
    """INSTALL on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    import windev
    # the owner's fonts rule (2026-12-12): a code the default font lacks is
    # drawn from kanji_16 scaled, not as a box (windev.fallback; opt-in per
    # device, psi/fonts/README.md): dtc's and dbm's `“`, the band's kanji
    windev.device(m).fallback = True
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    # the package of the declaration table (yourei.constant declaration_
    # class(db29s##declaration_table), HELD).  INSTALL makes no package
    # but yourei_v2 (step (3)) and dtc catalogues the table in db29s (step
    # (4)); the library's check_package/3 model fails on a package it does
    # not know (librarian_simpos.py).  INFERENCE: SIMPOS's library made the
    # package on its first use, or it existed; OURS: made here, empty
    m.lib.packages.setdefault(DECL_PACKAGE, dict(file=None, attrs={}, classes=[]))
    add_alias(m, 'ltbroot', LTBROOT)
    # the dictionary files' directory: yourei.constant (HELD)
    # database_dictionary_file_path("DBS:DB29S>DB_FILE"); INSTALL defines
    # no logical name DBS: (the commented-out entry above it names
    # "me:kwic_files>TableFiles", the other choice).  INFERENCE: the
    # installing site had DBS: with DB29S under it; OURS place ME>dbs.
    # dbm makes DB_FILE itself (dbDM.esp:183-186, directory make/3)
    add_alias(m, DBS_ALIAS, DBS)
    txtstrct.directory(m, DBS + '>DB29S')
    # INSTALL (2) the text database: a HELD SUBSET, the smallest text
    # 5G.cil (94,332 bytes of the 16 .cil, 11 MB; MEASURED, the tar
    # listing) and the idiom file (db/idiom) that (5) names
    for n in DB_FILES:
        # db/idiom's 12 tabs go in as they are: kl0.file_text gives the
        # reader a tab as layout (F6-20; until F6's eleventh milestone the
        # driver placed each as a space, layout_tabs)
        txtstrct.put_file(m, SOURCE, n, text(DB_DIR + n))
    for n in DATA_FILES:
        txtstrct.put_file(m, SOURCE, n, text(SRC_DIR + n))
    for n in ('yourei.constant', 'keyMacro.def'):
        txtstrct.put_file(m, FILES, n, constants(n))
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    install_models(m)


# OURS classes of this session, compiled into PACKAGE at install, whose
# class methods model sends KWIC makes to SIMPOS classes that the shared
# stand-ins do not answer (cal_esp.py's way: a method added to a shared
# stand-in is inherited by the pimmcsp classes and moves test_csp's rows).
#
# hash_index stick_index_tap/2 and the index tap's set_key/2, at_end/1,
# get/2 (sysConstant get_index_tap/2 and get_constant_with_lock/4,
# systems.esp:335-412, HELD USAGE; TR-056 p8 names index taps, no body
# printed).  INFERENCE from that use: set_key/2 positions the tap at the
# objects stored under Key, get/2 gives the next of them, at_end/1 is true
# when none is left.  Body OURS, over the stand-in's get_contents_at/3.
MODELS_SRC = """class kwic_index_tap has
:stick_index_tap(C, Index, Tap) :- :new(C, Tap), Tap!index := Index;
instance
attribute index := 0, rest := [];
:set_key(Tap, Key) :-
    ( :get_contents_at(Tap!index, L, Key), !, kept(L, F), Tap!rest := F ; Tap!rest := [] );
:at_end(Tap) :- Tap!rest == [];
:get(Tap, X) :- melt(Tap!rest, L), next(L, X, R), kept(R, F), Tap!rest := F;
local
kept(X, F) :- list(X), !, freeze(X, F);
kept(X, X);
next([X | R], X, R);
end.
class kwic_arguments has
:parse_arguments(C, Program, {Positional, Named}) :-
    :get_arguments(Program, Args),
    parsed(Args, Positional, Named);
local
parsed([], [], []) :- !;
parsed([S, Name | R], P, N) :- sign(S), !,
    string(Name, L, _), chars(0, L, Name, S, N, N1), parsed(R, P, N1);
parsed([S, Name, V | R], P, [{A, V} | N]) :- equal_string(S, "&"), !,
    :enter_atom(#symbolizer, A, Name), parsed(R, P, N);
parsed([S | R], [A | P], N) :- :enter_atom(#symbolizer, A, S), parsed(R, P, N);
sign(S) :- equal_string(S, "+"), !;
sign(S) :- equal_string(S, "-");
chars(L, L, _, _, N, N) :- !;
chars(I, L, Name, S, [{C, S} | N], N1) :-
    string_element(Name, I, Ch), new_string(C, 1, 16), set_string_element(C, 0, Ch),
    chars(I + 1, L, Name, S, N, N1);
end.
class kwic_mouse has
:get_mouse(C, Display, M) :- :new(C, M);
instance
:get_position(M, X, Y) :- :mouse_position(#coordinator, X, Y);
end.
"""
# as_menu_input (tier A, missing: docs/esp_census.md; window.md §1 "a menu
# whose input is read through the superior or the program", INFERENCE from
# use).  KWIC's mnuStandard (menus.esp:13-32: winWithIcon, labeled_sash,
# as_menu, as_single_select, as_menu_input, as_mouse_input,
# inferior_window, winEssence) is read with :read(Menu, Code) and the
# item's code comes back (sysRoot goal/1, systems.esp:68-71).  For this
# session only, compiled into the package simpos: read/2 as the
# standard_menu stand-in's (TM-125 p18 5.6: on a menu the code is the
# selected item's item_id; the menu's own buffer, where as_menu.esp puts a
# clicked item).  Not a shared stand-in: pimmcsp's menus name as_menu_input
# too (window.md, ptf rows), and a new stand-in class moves test_csp.
# LABEL: INTERPOLATED (as standard_menu.esp read/2)
#
# date (the class, missing from the stand-ins): dtCompiler gen_declaration
# (dtCompiler.esp:674-675, HELD USAGE) takes `:present(#date, Date)` with
# `:present(#time, Time)` into the made table's creation_date_time/2 clause;
# nothing in KWIC reads the value back (grep: no caller of
# creation_date_time).  INFERENCE: today's date; body OURS, the day count
# the date_time stand-in holds (standin/date_time.esp, its class slot date).
# LABEL: OURS (selector HELD USAGE)
#
# standard_temporary_scrolling_menu: KWIC makes its sheet command window
# (inSheet1.esp:362, fiKwInSheetCom) and its feature-value windows (:418)
# with it.  Defined here for this session until 2026-12-26, when
# EUODHILOS's sheet of thought needed it too: now the shared stand-in
# psi/standin/standard_temporary_scrolling_menu.esp, the same nature list
# (temporary_menu, no scrolling; INFERENCE).
SIMPOS_SRC = """class as_menu_input has
instance
:read(W, Code) :- :get(W!buffer, {_, Code, _, _, _});
end.
class date has
:present(C, D) :- D = #date_time!date;
:now(C, D) :- :new(C, D), D!day := #date_time!date;
instance
attribute day := 0;
end.
"""
# table_file: psi/table_file.py (moved there 2026-12-15, shared with CIL;
# KWIC's dbFile is one of its users, its head)
# date now/2 and the date's get_string/2: dbD_Maker make_dictionary/12
# (dbDM.esp:215-217, HELD USAGE) prints `% <the date>` at the start of its
# report.  INFERENCE: a date object of today, its string the date half of
# date_time get_string/3's DD-Mon-YY (psi/simpos_files.py
# date_get_string, itself INFERENCE); bodies OURS (date_get_string2)
# bitmap_display get_mouse/2 and the mouse's get_position/3: winEssence
# get_mouse_position_on_superior/2 (windows.esp:109-111, HELD USAGE) places
# a window centred at the mouse.  INFERENCE: the mouse cursor's place on the
# screen; body OURS, the coordinator stand-in's mouse_position/3 (the place
# of the last click).
#
# (receiver class, section, selector, arity) -> the OURS class answering it
# as its class method of one more argument, the receiver first
DELEGATED = {
    ('simpos##hash_index', 'instance', 'stick_index_tap', 2): PACKAGE + '##kwic_index_tap',
    ('simpos##bitmap_display', 'class', 'get_mouse', 2): PACKAGE + '##kwic_mouse',
    ('simpos##as_program', 'instance', 'parse_arguments', 2): PACKAGE + '##kwic_arguments',
}
# as_program parse_arguments/2 (kwic_arguments above): `:parse_arguments(
# Program, {Positional, Named})` (shell.md §2.1, USAGE dbDM.esp:40-42,
# dtCompiler.esp:42).  From the held uses (INFERENCE): a positional word is
# an atom (`member(overwrite, Positional)`, dbDM.esp:164; `help`, :51); an
# option `+s` or `-c` gives {"s", "+"} per option character (CHECK_OPTIONS
# reads the first character of the name and the sign, v2_tool.mac:91-102;
# the help text's `+OpChar {+OpChar}`, dbDM.esp:66-77, puts several
# characters after one sign: one entry each, OURS split); a named value
# `&source P` gives the structure source(P), {source, P} (`member(source(
# SourPath), OtherOptions)`, dbDM.esp:130).  The words are the shell's
# get_arguments/2 (standin/as_program.esp).  Body OURS.


def delegate(cid, name, n):
    """a model of NAME/N: the class method NAME/(N+1) of CID, with the
    receiver as its first argument (kl0's registers: the arguments first,
    the receiver last).  OURS"""
    def model(m):
        import kl0 as K
        args = [m.x[i] for i in range(n)]
        regs = [args[-1]] + args[:-1] + [K.ClassRef(cid)]
        for i, v in enumerate(regs):
            m.x[i] = v
        co = m.lib.build(cid)
        return m.run_combined(co, m.lib.send(co, 'class', name, n + 1), None)
    return model


def class_id_qualified(inner):
    """:get_class_id_in_package(#library, Package##Name, _, _, ^Id, _) on a
    class not catalogued: OURS, a loud stop where the held library model
    fails (which ends the KWIC process with no word): the class is made by
    an INSTALL step not run here (the word dictionary db29s##dic by (5)
    dbm, dbDM.esp check_DicClass/2).  The term itself is the shared
    model's since the F6 tenth milestone (librarian_simpos
    get_class_id_in_package, kl0 class_atom_name; KWIC's question 2)."""
    def model(m):
        import kl0 as K
        t = K.deref(m.x[0])
        cid = K.class_atom_name(t) if isinstance(t, K.Vec) else None
        if cid and '##' in cid:
            if cid not in getattr(m, 'catalogue', {}) and cid not in m.lib.templates:
                raise K.Refusal('simpos', 'library: class %s is not catalogued' % cid)
        return inner(m)
    return model


# The symbolizer's token methods: KWIC's own putf (fncPutfToString,
# fncSPutf.esp:185-290, HELD USAGE) appends each token to the codes of the
# string it builds: `:get_number_token(#symbolizer, N, Radix, Token)`, then
# for a radix other than 10 `without_macro(Token, ...)` takes the part
# after `#` with the `"` removed (fncSPutf.esp:211-214), so the token of
# 255 in radix 16 is the codes of 16#"FF", the form get_number_string/4
# prints (PRINTED, program-e.tex:6758-6762); get_atom_token/3 and
# get_quoted_atom_token/3 are `append(List, Tail, Token)`-ed (:241-249).
# INFERENCE from those uses: a token is the list of the 16-bit codes of the
# term as written (unquoted, or quoted when the atom needs quotes).  CAL's
# driver models get_atom_token/3 as an integer (cal_esp.py, from CAL's
# ordering use); the two readings differ: an open decision
# (psi/readme/kwic_esp.md).  Bodies OURS.
def _codes(text):
    """TEXT's codes; an atom's name has a kanji as the cell `<hhhh>`, which
    is that one code (2026-12-27: 出典:5G概要1 came out as its cells)"""
    import re
    import espc
    return [int(c[1:5], 16) if len(c) == 6 else espc.jis_code(c) for c in re.findall(r'<[0-9a-f]{4}>|.', text, re.S)]


def _codes_list(m, codes):
    import kl0 as K
    t = K.NIL
    for c in reversed(codes):
        t = K.Cons(c, t)
    return t


def _radix(n, r):
    digits, x = '', abs(n)
    while True:
        x, d = divmod(x, r)
        digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[d] + digits
        if x == 0:
            break
    return ('-' if n < 0 else '') + digits


def number_token(n):
    """get_number_token/3 (#symbolizer, Integer, ^Token) and /4 with a
    radix (above)"""
    def model(m):
        import kl0 as K
        v = K.deref(m.x[0])
        r = K.deref(m.x[1]) if n == 4 else 10
        if not isinstance(v, int) or not isinstance(r, int):
            raise K.Refusal('simpos', 'get_number_token/%d of %r, %r' % (n, v, r))
        s = str(v) if r == 10 else '%d#"%s"' % (r, _radix(v, r))
        return m.proceed() if m.unify(m.x[n - 2], _codes_list(m, _codes(s))) else m.fail()
    return model


def atom_token(quoted):
    """get_atom_token/3, get_quoted_atom_token/3 (#symbolizer, Atom,
    ^Token) (above; the quotes as program-e.tex's quoted atom, OURS rule:
    quoted unless a lower-case letter then letters, digits and _)"""
    def model(m):
        import re
        import kl0 as K
        a = K.deref(m.x[0])
        if not isinstance(a, K.Atom):
            raise K.Refusal('simpos', 'get_atom_token/3 of %r' % (a,))
        s = a.name
        if quoted and not re.fullmatch(r'[a-z][A-Za-z0-9_]*', s):
            s = "'%s'" % s.replace("'", "''")
        return m.proceed() if m.unify(m.x[1], _codes_list(m, _codes(s))) else m.fail()
    return model


def floating_number_string(m):
    """get_floating_number_string/4 (#symbolizer, Float, Digits, ^String).
    USAGE (HELD): sysRoot get_window/2 (systems.esp:108-110) writes the
    version, data(version(3.3)) (sysInfo.esp:28), with 2 for an icon title
    "V\\s".  INFERENCE: Digits places after the point (OURS: Python's
    fixed form of the single-precision value)."""
    import kl0 as K
    v, d = K.deref(m.x[0]), K.deref(m.x[1])
    if not isinstance(d, int) or not isinstance(v, (K.Flt, int)):
        raise K.Refusal('simpos', 'get_floating_number_string/4 of %r, %r' % (v, d))
    x = v.value if isinstance(v, K.Flt) else float(v)
    s = K.Str('')
    s.set_codes(_codes('%.*f' % (d, x)))
    return m.proceed() if m.unify(m.x[2], s) else m.fail()


SYMBOLIZER_MODELS = {
    ('get_floating_number_string', 4): floating_number_string,
    ('get_number_token', 3): number_token(3),
    ('get_number_token', 4): number_token(4),
    ('get_atom_token', 3): atom_token(False),
    ('get_quoted_atom_token', 3): atom_token(True),
}


# The search's abort menu (schAbortMenu, searchMan.esp:261-340, HELD USAGE:
# `:get_instance(#coordinator, COORD), :abort(COORD, AbortHandler),
# :window(AbortHandler, OrgMenu)`, then AbortHandler!size_w, size_h,
# position_w, position_h read for its own menu's place and
# `AbortHandler!window := MyMenu`, put back by recover/1 when the search
# ends).  INFERENCE from that use: the coordinator keeps an abort handler
# whose window is the menu the abort key shows.  OURS bodies: an object of
# this session with those slots (the size and place OURS); no abort key is
# modelled, so the menu is made, never shown.
SEARCH_SRC = """class kwic_coordinator has
:get_instance(C, I) :- C!the == 0, !, :new(C, I), :new(#kwic_abort_handler, H), I!handler := H, C!the := I;
:get_instance(C, C!the);
attribute the := 0;
instance
attribute handler := 0;
:abort(I, I!handler);
end.
class kwic_abort_handler has
instance
attribute window := nil, size_w := 300, size_h := 100, position_w := 0, position_h := 0;
:window(H, H!window);
end.
"""


def install_search(m):
    """SEARCH_SRC's classes, for this session"""
    import espc
    import kl0 as K
    ts, failed = espc.compile_text(SEARCH_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals, t.refusals
        t.standin = True
        m.lib.add(t)

    def get_instance(m):
        c = K.ClassRef('simpos##kwic_coordinator')
        m.x[1] = c
        co = m.lib.build(c.cid)
        return m.run_combined(co, m.lib.send(co, 'class', 'get_instance', 2), None)
    m.models[('simpos##coordinator', 'class', 'get_instance', 2)] = get_instance
    m.models[('simpos##with_lock', 'instance', 'locked', 2)] = locked_by


def locked_by(m):
    """:locked(Object, ^Process): HELD USAGE functions.esp:819-823 (fncRightOf
    lock/3 `:locked(Ri, LockedProcess), ( :self(#process, LockedProcess)
    ...already ; ...wait`).  INFERENCE: succeeds while the object is locked,
    with the process that locked it.  OURS: the stand-in's lock keeps a count
    only; the holder is this process when it has assigned the object more
    than once (take/3 assigns before it asks); a lock held by another
    process, which would wait, is refused loudly"""
    import kl0 as K
    o = K.deref(m.x[1])
    if not m.get_slot(o, 'lock_count'):
        return m.fail()
    p = K.deref(m.get_slot(K.ClassRef('simpos##process'), 'current'))
    if sum(1 for x in _held_by(m, p)[1] if x is o) < 2:
        raise K.Refusal('would suspend', 'locked/2: the object is locked by another process')
    return m.proceed() if m.unify(m.x[0], p) else m.fail()


def install_simpos(m):
    """SIMPOS_SRC's classes into the package simpos, for this session"""
    import espc
    ts, failed = espc.compile_text(SIMPOS_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals, t.id
        # KWIC's own form stands in for the shared one of the same name
        # (standin/standard_temporary_scrolling_menu.esp, sme, 2026-12-27)
        m.lib.templates.pop(t.id, None)
        t.standin = True
        m.lib.add(t)


def standard_message(m):
    """process standard_message/2: KWIC's tools take the three standard
    devices of their process ('STANDARD_DEVICES', v2_tool.mac:25-29, HELD)
    and write their comments to the message device (dtCompiler.esp
    execute_goal/5).  The process stand-in has standard_input/2 and
    standard_output/2, both the stream the shell gives a command
    (standin/shell.esp started/5).  INFERENCE: the message device is that
    stream too (the shell's window); body OURS: process standard_output/2.
    Not in the shared process stand-in (pimmcsp's processes inherit it)."""
    import kl0 as K
    p = K.deref(m.x[1])
    s = K.deref(m.get_slot(p, 'standard_output'))
    if s == 0:
        raise K.Refusal('simpos', 'standard_message/2 of a process with no standard output')
    return m.proceed() if m.unify(m.x[0], s) else m.fail()


def time_present(m):
    """time present/2 (#time, ^Count): dtCompiler make/2 (dtCompiler.esp
    :153, :182-186, HELD USAGE) takes it before and after, sets a time's
    count to the difference and prints it as the making time.  INFERENCE:
    the present count in milliseconds, as now/2's (standin/time.esp); body
    OURS, the time stand-in's clock slot (0: there is no clock)."""
    import kl0 as K
    return m.proceed() if m.unify(m.x[0], K.deref(m.get_slot(K.ClassRef('simpos##time'), 'clock'))) else m.fail()


def kwic_input_terms(m):
    """KWIC's files read with gett/2 (FILES, LTBROOT only): a wrapper of the
    machine's input_terms that caches each file's terms when an operator
    pool is asked for (the shared input_terms reads the whole file again at
    each gett/2).  Until F6's tenth milestone it was qualified_terms/1 and
    also turned an atom 'pkg##name' into the term '##'(pkg, name); the
    shared reader gives that term now (decision F6-13).  Until the window
    clean-up milestone (2026-12-13) it also read a file with no pool with
    the system operators; kl0 does that now (F6-19), so that branch is
    gone and a no-pool read is kl0's own."""
    import kl0 as K
    import simpos_fs
    orig = m.input_terms
    if getattr(orig, '_kwic', False):
        return
    cache = {}

    def wrapped(inp, var_names=None):
        f = m.get_slot(inp, 'file')
        name = m.get_slot(f, 'full_name') if isinstance(f, K.Instance) else None
        name = simpos_fs.text_of(name.codes()) if isinstance(name, K.Str) else ''
        if not (name.startswith(FILES) or name.startswith(LTBROOT)):
            return orig(inp, var_names=var_names)
        pool = m.input_pool(inp)
        text = m.get_slot(f, 'contents')
        if var_names is not None or not isinstance(text, K.Str) or pool is None:
            return orig(inp, var_names=var_names)
        key = (id(text), len(text.codes()), tuple(pool))
        if key not in cache:
            terms, _pos, err = orig(inp)
            cache[key] = (terms, err)
        terms, err = cache[key]
        return terms, m.get_slot(inp, 'position'), err
    wrapped._kwic = True
    m.input_terms = wrapped


def retrieve_with_wildcard3(m):
    """:retrieve_with_wildcard(#directory, ^ObjList, Pattern): HELD USAGE
    dbDM.esp:131 (`&source` of INSTALL (5), each element `{_, Obj}`,
    :full_pathname(Obj, Name) of it, :137-138), :694, dbUtil.esp:680-683,
    :1388.  INTERPOLATED: the /4 form without its fourth argument (the
    directory's path), as psi/apps_simpos.py models /4 (its label there).
    OURS: kept in the driver, the fresh fourth argument dropped."""
    import kl0 as K
    m.x[3] = m.x[2]
    m.x[2] = K.Var()
    return m.models[('simpos##directory', 'class', 'retrieve_with_wildcard', 4)](m)


def directory_find(m):
    """:find(Directory, Name, ^Object): PRINTED interface, TR-283 PDF p18 and
    TR-524 (docs/simpos/subsystems/file_system.md, `:find/i2`).  HELD USAGE
    search_F.esp:894 (the dictionary directory, a sentence table's name).
    INFERENCE: the object of that name in the directory, its latest version;
    fails when there is none.  Body OURS (kl0 fs_walk), kept in the driver
    as directory_make"""
    import kl0 as K
    import simpos_fs
    name, d = K.deref(m.x[0]), K.deref(m.x[2])
    if not isinstance(name, K.Str) or not isinstance(d, K.Instance):
        raise K.Refusal('simpos', 'directory find/3 of %r in %r' % (name, d))
    f = m.fs_walk(d, simpos_fs.text_of(name.codes()))
    return m.fail() if f is None or not m.unify(m.x[1], f) else m.proceed()


def directory_make(m):
    """:make(#directory, ^Directory, Pathname): PRINTED interface, TR-524
    PDF p36 (folio 35) Table 3, `:make/c` of class directory (no argument
    list printed).  HELD USAGE dbDM.esp:183-186 check_ManagerFileDirectory/1
    (`:retrieve(#directory, _, P)`, else `:make(#directory, _, P)`: the
    argument places as retrieve/3's).  INFERENCE: makes the last directory
    of Pathname under the existing directory the rest names (a missing
    parent is refused, loud: OURS); body OURS, as txtstrct.directory makes
    one.  Kept in the driver (the shared directory stand-in is inherited by
    the pimmcsp classes)."""
    import kl0 as K
    import simpos_fs
    p = K.deref(m.x[1])
    if not isinstance(p, K.Str):
        raise K.Refusal('simpos', 'directory make/3 on %r' % (p,))
    t = simpos_fs.text_of(p.codes())
    cut = max(t.rfind('>'), t.rfind(':'))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    parent = m.fs_lookup(root, t[:cut] if t[cut] == '>' else t[:cut + 1], 0)
    if not isinstance(parent, K.Instance) or parent.cid != 'simpos##directory':
        raise K.Refusal('simpos', 'directory make/3: no directory %r' % t[:cut + 1])
    if m.fs_walk(parent, t[cut + 1:]) is not None:
        return m.fail()
    full = simpos_fs.text_of(K.deref(m.get_slot(parent, 'full_name')).codes())
    name = t[cut + 1:]
    d = K.new_instance(m.lib, 'simpos##directory', m)     # as txtstrct.directory, inside a run
    m.set_slot(d, 'name', K.Str(name))
    m.set_slot(d, 'full_name', K.Str(full + '>' + name))
    m.set_slot(d, 'entries', K.NIL)
    m.set_slot(d, 'parent', parent)
    m.set_slot(parent, 'entries', K.Cons(K.Vec([K.Str(name), d]), m.get_slot(parent, 'entries')))
    return m.proceed() if m.unify(m.x[0], d) else m.fail()


def date_get_string2(m):
    """date get_string/2 (above)"""
    import datetime
    import kl0 as K
    d = K.deref(m.x[1])
    if not isinstance(d, K.Instance) or d.cid != 'simpos##date':
        raise K.Refusal('simpos', 'date get_string/2: receiver %r' % (d,))
    day = datetime.date(1901, 1, 1) + datetime.timedelta(m.get_slot(d, 'day'))
    ds = '%02d-%s-%02d' % (day.day, 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month - 1],
                           day.year % 100)
    return m.proceed() if m.unify(m.x[0], K.Str(ds)) else m.fail()


# two_three_tree (a SIMPOS class, missing from the stand-ins: docs/gaps.md
# row CLS-two_three_tree): psi/two_three_tree.py (moved there 2026-12-15,
# shared with CIL; KWIC's dbDM.esp uses are cited there)


# as_esp_unparser (a SIMPOS nature, missing from the stand-ins; named in
# TM-161 and TM-364, OCR, docs/simpos/required/classes.tsv).  KWIC's
# fncSputt (functions.esp:476-583, HELD) takes it as its nature and gives
# it putc/2 and putb/3 that append to its slot `string`; fncSputt's own
# methods send it putt/2,3,4 (`:putt(Obj, Term)` with Obj!string := ""
# before, String = Obj!string after: putt_to_string/3, :560-563),
# quote_atom/1 and unquote_atom/1 (fncSPutf.esp:228-233, by the putf
# state's atom mode).  INFERENCE from that use: the nature writes the
# term's text through the object's putc/putb (an unparser over any
# output), quoting atoms after quote_atom/1 and not after unquote_atom/1.
# OURS: the text psi/simpos_files.unparse's (standard_output_file putt/2,
# KNOWN-PLAINTEXT there), appended to the object's `string` as putb/3
# would (the receiver's own putc/putb are not sent); the quote mode kept
# on the Python side.  Only putt/2 and the two modes are modelled
def unparser_mode(quote):
    def model(m):
        import kl0 as K
        o = K.deref(m.x[0])
        if not hasattr(m, 'kwic_quote'):
            m.kwic_quote = {}
        m.kwic_quote[o.serial] = quote
        return m.proceed()
    return model


def unparser_putt(m):
    import kl0 as K
    import simpos_files
    o = K.deref(m.x[1])
    if not isinstance(o, K.Instance) or not any(n.endswith('$string') for n in _slot_names(m, o)):
        raise K.Refusal('simpos', 'as_esp_unparser putt/2 on %r (OURS model: an object with a string slot)' % (o,))
    q = getattr(m, 'kwic_quote', {}).get(o.serial, True)
    text = simpos_files.unparse(K, m.x[0], quote=q)
    old = K.deref(m.get_slot(o, 'string'))
    new = K.Str('')
    # the text's `<xxxx>` tokens (a code ptfdump.ch has no letter for, a
    # kanji among them) read back as their codes (2026-12-26: the keyword
    # editor's macro pane showed `<494a>` for a kanji; esp_reader.text_codes
    # is Str.codes line by line)
    import esp_reader
    new.set_codes(list(old.codes()) + esp_reader.text_codes(K, text))
    m.set_slot(o, 'string', new)
    return m.proceed()


def _slot_names(m, o):
    co = m.lib.build(o.cid)
    return [e.name for e in co.instance_slots]


# set_unparsing_operator/2, get_unparsing_operator/2 (2026-12-26, the
# keyword editor): inEditor2.esp:382-383 `:create(#fncSputt,SPT),
# :set_unparsing_operator(SPT,OpPool)` (HELD USAGE; the pair as
# standard_output_file's, window.md §2.4, and fncSputt's own class methods
# functions.esp:503-509).  INFERENCE: the operator pool putt/2 writes with.
# OURS: kept and answered; putt/2 above does not consult it (it writes
# with psi/simpos_files.unparse's operators)
def unparser_set_pool(m):
    import kl0 as K
    o = K.deref(m.x[1])
    if not hasattr(m, 'kwic_unparse_pool'):
        m.kwic_unparse_pool = {}
    m.kwic_unparse_pool[o.serial] = K.deref(m.x[0])
    return m.proceed()


def unparser_get_pool(m):
    import kl0 as K
    o = K.deref(m.x[1])
    p = getattr(m, 'kwic_unparse_pool', {}).get(o.serial)
    if p is None:
        return m.fail()
    return m.proceed() if m.unify(m.x[0], p) else m.fail()


# as_esp_parser gett/2 (a SIMPOS nature, missing from the stand-ins): KWIC's
# fncSgett (functions.esp:476 on, HELD) keeps a string in its slot `string`,
# gives it to the parser through end_of_input/1 and getb/3 and sends gett/2;
# the keyword editor reads the keyword typed so (inEditor1.esp:378-382
# parse/3).  Its comment there (HELD): "String中に文法エラーがあると、fail
# する", through a syntax_error handler that proceeds with `fail`.
# INFERENCE: one term read with the operators of the pool given by
# set_parsing_operator/2 (the system's when none was), ended by `.` or the
# string's end (kwike.tex's keywords have no `.`), the rest left in the
# string; no term or a syntax error fails.  Body OURS (mendels_simpos
# read_term, the buffers' gett/2)
def parser_gett(m):
    import kl0 as K
    import mendels_simpos
    o = K.deref(m.x[1])
    if not isinstance(o, K.Instance) or not any(n.endswith('$string') for n in _slot_names(m, o)):
        raise K.Refusal('simpos', 'as_esp_parser gett/2 on %r (OURS model: an object with a string slot)' % (o,))
    p = getattr(m, 'kwic_unparse_pool', {}).get(o.serial)
    pool = [] if p is None else pool_operators(m, p)
    try:
        r = mendels_simpos.read_term(K, K.file_text(K.deref(m.get_slot(o, 'string')).codes()), pool)
    except ValueError:
        r = None
    rest = K.Str('')
    if r is not None and r[1].strip():
        import esp_reader
        rest.set_codes(esp_reader.text_codes(K, r[1]))
    m.set_slot(o, 'string', rest)
    if r is None:
        return m.fail()
    return m.proceed() if m.unify(m.x[0], r[0]) else m.fail()


def pool_operators(m, pool):
    """[(Op, Type, Priority)] newest first of an operator pool object
    (kl0 Machine.input_pool's reading)"""
    import kl0 as K
    out, t = [], K.deref(m.get_slot(pool, 'operators'))
    while isinstance(t, K.Cons):
        e, t = K.deref(t.args[0]), K.deref(t.args[1])
        d = K.deref(e.args[1])
        out.append((K.deref(e.args[0]).name, K.deref(d.args[0]).name, K.deref(K.deref(d.args[1]).args[0])))
    return out


UNPARSER_MODELS = {('quote_atom', 1): unparser_mode(True), ('unquote_atom', 1): unparser_mode(False),
                   ('putt', 2): unparser_putt, ('set_unparsing_operator', 2): unparser_set_pool,
                   ('get_unparsing_operator', 2): unparser_get_pool}


def utility_delete(m):
    """library_utility delete/2 (UT, ClassIds): "Delete classes from the
    library" (docs/simpos/subsystems/librarian.md, the library_utility
    table, row delete/2: USAGE dbDM.esp:1132, the Librarian's Fig.2
    command `delete`; owner librarian_delete INFERENCE).  dbD_Maker sends
    it in overwrite mode with the classes get_classes_with_wildcard/5 found
    for `dic*` (delete_ClassObjects/3, :1125-1132).  OURS body: each id
    taken out of the machine's library and catalogue; kept in the driver
    (the shared library_utility stand-in is PAPYRUS's and the Librarian's)"""
    import kl0 as K
    t, ids = K.deref(m.x[0]), []
    while isinstance(t, K.Cons):
        a = K.deref(t.args[0])
        if not isinstance(a, K.Atom) or '##' not in a.name:
            raise K.Refusal('simpos', 'library_utility delete/2: class id %r' % (a,))
        ids.append(a.name)
        t = K.deref(t.args[1])
    if t != K.NIL:
        raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                        'library_utility delete/2: ids %r' % (t,))
    for cid in ids:
        m.lib.templates.pop(cid, None)
        getattr(m, 'catalogue', {}).pop(cid, None)
        getattr(m, 'codes', {}).pop(cid, None)
    m.kwic_deleted = getattr(m, 'kwic_deleted', []) + ids
    return m.proceed()


def window_set_mode(m):
    """:set_mode(Window, exposed): KWIC sends it to its windows once they
    are made (inSheet1.esp:61 the keyword sheet, inEditor1.esp:58,
    inEditor2.esp:377, kwMan.esp:294, outDev.esp:540; HELD USAGE, the mode
    always `exposed`), as_inferior's in their ancestors (a SIMPOS nature
    the stand-ins lack).  INFERENCE: the window is shown on the screen
    (basic_window expose/1, TM-115's term); another mode is refused.
    Body OURS: the receiver's expose/1 run in its place"""
    import kl0 as K
    mode, w = K.deref(m.x[0]), K.deref(m.x[1])
    if mode != K.Atom('exposed') or not isinstance(w, K.Instance):
        raise K.Refusal('simpos', 'set_mode/2 %r on %r (OURS model: exposed only)' % (mode, w))
    co = m.lib.build(w.cid)
    meth = m.lib.send(co, 'instance', 'expose', 1)
    if meth is None or not meth.primaries:
        raise K.Refusal('simpos', 'set_mode/2: %s has no expose/1' % w.cid)
    m.x[0] = w
    return m.run_combined(co, meth, None)


def process_parent(m):
    """:parent(Process, ^Parent): HELD USAGE windows.esp:550-552 (pmcGetString
    create_object/3, the window that asks a keyword's name: `:self(#process,
    Myself), :parent(Myself,Parent_process), :assign(Feature_input,
    Parent_process)`, so that the window outlives this process).  INFERENCE:
    the process that created it, TM-100 Fig. 3.1's slot parent_process.
    Body OURS; here, not in the shared stand-in (test_csp's rows)"""
    import kl0 as K
    p = K.deref(m.x[1])
    return m.proceed() if m.unify(m.x[0], K.deref(m.get_slot(p, 'parent_process'))) else m.fail()


def login_user(m):
    """:login_user(#coordinator, ^User): HELD USAGE kwMan.esp:505 (the user
    kept with a saved keyword beside its date and time).  INFERENCE: the
    logged-in user's name, a string, as the band's `USER : ...` and the
    files' owner (simpos_fs.USER); body OURS"""
    import kl0 as K
    import simpos_fs
    return m.proceed() if m.unify(m.x[0], K.Str(simpos_fs.USER)) else m.fail()


def _held_by(m, p):
    """(the list object, its elements) of process P's resources"""
    import kl0 as K
    lst = K.deref(m.get_slot(p, 'resources'))
    items, t = [], K.deref(m.get_slot(lst, 'elements'))
    while isinstance(t, K.Cons):
        items.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return lst, items


def _hold(m, lst, items):
    import kl0 as K
    out = K.NIL
    for x in reversed(items):
        out = K.Cons(x, out)
    m.set_slot(lst, 'elements', out)


def resource_assign_to(m):
    """:assign(Resource, Process), as above: as_resource assign/1 for the
    process named.  INFERENCE (USAGE; body OURS): the resource joins its
    list; a parent that is no process (the first one's) keeps none"""
    import kl0 as K
    p, r = K.deref(m.x[0]), K.deref(m.x[1])
    if isinstance(p, K.Instance):
        lst, items = _held_by(m, p)
        _hold(m, lst, items + [r])
    return m.proceed()


# the SIMPOS window classes KWIC assigns: its own windows' nature, and the
# keyword manipulator's panes (kwMan.esp:728-737)
RESOURCE_WINDOWS = ('as_inferior', 'pmacs_window')


def window_resource(what):
    """assigned/1, assign/1 and resign/1 on a KWIC window: HELD USAGE
    kwMan.esp:174-206 (the keyword manipulator and its panes, `(
    :assigned( Man ),!,... ; :assign( Man ),...` and `:resign( Man )`),
    outDev.esp:469, :486.  INFERENCE: a SIMPOS window is a resource of the
    process that uses it (window.md: assign_window, resign_window), so these
    are as_resource's (standin/as_resource.esp) and come with the window
    natures; kept here for KWIC's as_inferior windows (as window_set_mode;
    in the shared stand-ins the rows of test_csp would move).  Body OURS"""
    def model(m):
        import kl0 as K
        p = K.deref(m.get_slot(K.ClassRef('simpos##process'), 'current'))
        w = K.deref(m.x[0])
        lst, items = _held_by(m, p)
        held = [i for i, x in enumerate(items) if x is w]
        if what == 'assign':
            _hold(m, lst, items + [w])
        elif not held:
            return m.fail()
        elif what == 'resign':
            _hold(m, lst, items[:held[0]] + items[held[0] + 1:])
        return m.proceed()
    return model


# The output window (displays.esp, 2026-12-27) counts a window's inside in
# characters, with get_inside_units/3 the character's dots: create_output_
# window/6 (:125-169) takes get_inside_size/3's Width for `size(ch(Width),..)`
# and `(Win - 2) * Wun` for dots, and shows two rows a sentence.  The shared
# stand-ins answer dots, 1 x 1 a unit (basic_window.esp, TM-125 Table 1).
# So the classes that window is made of answer in characters of their font,
# in this run alone.  INFERENCE from that held use (EUODHILOS's hardcopy
# window is counted so too, euod.py paper_size); OURS: kept in the driver.
OUTPUT_WINDOWS = ('simpos##standard_window', PACKAGE + '##dspWindow', PACKAGE + '##dspScrollWindow')


def _cell(m, w):
    import kl0 as K
    f = K.deref(m.get_slot(w, 'window_font'))
    return [K.deref(m.get_slot(f, k)) for k in ('width', 'height')] if isinstance(f, K.Instance) else [11, 14]


def inside_units(m):
    """:get_inside_units(W, ^Wd, ^Ht) in OUTPUT_WINDOWS -- above"""
    import kl0 as K
    cw, ch = _cell(m, K.deref(m.x[2]))
    return m.proceed() if m.unify(m.x[0], cw) and m.unify(m.x[1], ch) else m.fail()


def _inside(m, w, ch):
    """W's inside in dots: less the border, the label (a row of CH and 4)
    and the margins"""
    import kl0 as K
    on = {k: K.deref(m.get_slot(w, k)) == K.Atom('on') for k in ('border_flag', 'margin_flag')}
    b = K.deref(m.get_slot(w, 'border_width')) if on['border_flag'] else 0
    ms = K.deref(m.get_slot(w, 'margins'))
    sides = [1 if on['margin_flag'] else 0] * 4
    if isinstance(ms, K.Cons):
        sides, t = [], ms
        while isinstance(t, K.Cons):
            sides.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
    wd, ht = (K.deref(m.get_slot(w, k)) for k in ('w', 'h'))
    label = ch + 4 if K.deref(m.get_slot(w, 'label_flag')) == K.Atom('on') else 0
    return wd - 2 * b - sides[0] - sides[1], ht - 2 * b - sides[2] - sides[3] - label


def inside_size(m):
    """:get_inside_size(W, ^Columns, ^Rows) in OUTPUT_WINDOWS -- above"""
    import kl0 as K
    w = K.deref(m.x[2])
    cw, ch = _cell(m, w)
    wd, ht = _inside(m, w, ch)
    return m.proceed() if m.unify(m.x[0], wd // cw) and m.unify(m.x[1], ht // ch) else m.fail()


def inside_dots(m):
    """:get_inside_dots(W, ^Width, ^Height) in OUTPUT_WINDOWS (2026-12-27):
    basic_window.esp takes the dots from get_inside_size/3, which is in
    characters here, and clipped every inferior to them: the scroll bars'
    borders, the arrows and the centring mark were cut away.  OURS"""
    import kl0 as K
    w = K.deref(m.x[2])
    wd, ht = _inside(m, w, _cell(m, w)[1])
    return m.proceed() if m.unify(m.x[0], wd) and m.unify(m.x[1], ht) else m.fail()


def set_size_cells(m):
    """:set_size(W, ch(C), ch(R)) on the output window's base: C by R of the
    same cells get_inside_size/3 counts it in (above).  INFERENCE from the
    held use: create_output_window/6 makes R even (get_output_window_height_
    sub/3 takes off the remainder of 2) and reads the size back; the shared
    set_size/3 adds two dots a line (basic_window.esp, menus' rows), so 28
    rows came back as 31 and an example's two lines came apart (OBSERVED
    2026-12-27).  Body OURS"""
    import kl0 as K
    w, ns = K.deref(m.x[2]), []
    for x in (m.x[0], m.x[1]):
        x = K.deref(x)
        if isinstance(x, K.Vec) and len(x.args) == 2 and K.deref(x.args[0]) == K.Atom('ch'):
            ns.append(K.deref(x.args[1]))
    if len(ns) == 2:
        cw, ch = _cell(m, w)
        b = 2 * K.deref(m.get_slot(w, 'border_width')) + 2      # the border, the margin's dots
        m.x[0], m.x[1] = ns[0] * cw + b, ns[1] * ch + b + ch + 4
    co = m.lib.build(w.cid)
    return m.run_combined(co, m.lib.send(co, 'instance', 'set_size', 3), None)


def install_models(m):
    install_simpos(m)
    install_search(m)
    kwic_input_terms(m)
    m.models[('simpos##time', 'class', 'present', 2)] = time_present
    m.models[('simpos##directory', 'class', 'retrieve_with_wildcard', 3)] = retrieve_with_wildcard3
    m.models[('simpos##directory', 'class', 'make', 3)] = directory_make
    m.models[('simpos##directory', 'instance', 'find', 3)] = directory_find
    m.models[('simpos##date', 'instance', 'get_string', 2)] = date_get_string2
    import two_three_tree
    two_three_tree.install(m)
    import table_file
    table_file.install(m)
    m.models[('simpos##library_utility', 'instance', 'delete', 2)] = utility_delete
    m.models[('simpos##as_inferior', 'instance', 'set_mode', 2)] = window_set_mode
    m.models[(OUTPUT_WINDOWS[0], 'instance', 'set_size', 3)] = set_size_cells
    for c in OUTPUT_WINDOWS:
        m.models[(c, 'instance', 'get_inside_size', 3)] = inside_size
        m.models[(c, 'instance', 'get_inside_units', 3)] = inside_units
        m.models[(c, 'instance', 'get_inside_dots', 3)] = inside_dots
    for (name, n), f in UNPARSER_MODELS.items():
        m.models[('simpos##as_esp_unparser', 'instance', name, n)] = f
    # as_esp_parser's operator pool (fncSgett, functions.esp:383-416; the
    # keyword editor's macro manager, inEditor2.esp:385-386): the pair as
    # the unparser's above (INFERENCE; kept and answered, OURS)
    m.models[('simpos##as_esp_parser', 'instance', 'set_parsing_operator', 2)] = unparser_set_pool
    m.models[('simpos##as_esp_parser', 'instance', 'get_parsing_operator', 2)] = unparser_get_pool
    m.models[('simpos##as_esp_parser', 'instance', 'gett', 2)] = parser_gett
    m.models[('simpos##process', 'instance', 'standard_message', 2)] = standard_message
    m.models[('simpos##process', 'instance', 'parent', 2)] = process_parent
    m.models[('simpos##coordinator', 'class', 'login_user', 2)] = login_user
    m.models[('simpos##as_lasting_resource', 'instance', 'assign', 2)] = resource_assign_to
    for w in ('assigned', 'assign', 'resign'):
        for c in RESOURCE_WINDOWS:
            m.models[('simpos##' + c, 'instance', w, 1)] = window_resource(w)
    for (name, n), f in SYMBOLIZER_MODELS.items():
        m.models[('simpos##symbolizer', 'class', name, n)] = f
    # m.models is the machine's shared model table: wrap once
    L = 'simpos##library'
    for key, wrap in (((L, 'class', 'get_class_id_in_package', 6), class_id_qualified),):
        if not getattr(m.models[key], '_kwic', False):
            m.models[key] = wrap(m.models[key])
            m.models[key]._kwic = True
    import espc
    ts, failed = espc.compile_text(MODELS_SRC, PACKAGE)
    assert not failed, failed
    for t in ts:
        assert not t.refusals, t.refusals
        m.lib.add(t)
    for (cid, sec, name, n), ours in DELEGATED.items():
        m.models[(cid, sec, name, n)] = delegate(ours, name, n)
    if OURS_BUILTINS:
        B = PACKAGE + '##kwic_builtin'
        m.models[(B, 'class', 'new_atom', 2)] = builtin_new_atom
        m.models[(B, 'class', 'value', 3)] = builtin_value
        m.models[(B, 'class', 'apply', 3)] = builtin_apply
        key = ('simpos##library', 'class', 'get_a_code', 7)
        if not getattr(m.models[key], '_kwic', False):
            m.models[key] = get_a_code_local(m.models[key])
            m.models[key]._kwic = True


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'kwic_item': (977, 637),
    'shell_text': (300, 200),       # inside shell_1's text (kwic_esp_6_dtc.png)
    'top_exit': (920, 680),         # 終了 in the top menu (kwic_esp_2_top.png)
    'top_sheet': (960, 608),        # キーワードシート
    'sheet_command': (187, 212),    # コマンド in the sheet (kwic_esp_11_sheet.png)
    'editor_end': (912, 91),        # 編集を終了する in the editor's コマンド (kwic_esp_14_editor_place.png)
    'command_end': (304, 351),      # キーワード入力・検索を終了する (kwic_esp_12_command.png; 18-dot kanji_16 menu rows since the font sweep)
    'top_editor': (960, 626),       # キーワードエディタ in the top menu
    'search_start': (304, 315),     # 検索開始 in the sheet's command window
    'search_do': (466, 363),        # 検索を行う
    'result_name': (450, 400),      # the name asked for the result
    'output_window': (300, 40),     # inside KWIC output(1), clear of its text
    'output_elsewhere': (420, 144), # ウインドウ以外へ出力する (kwic_esp_*_output_menu.png)
    'to_printer': (418, 163),       # プリンタ出力 in 出力先指定
}
# kwman.tex §2.1.2 (p.10): 終了 in the top menu ends KWIC, the top menu and
# the windows made from it go away
EXIT = [('exit', ['click l %d %d' % POS['top_exit'], 'quiet'])]
# kwman.tex §2.2.1.1 (kwiks.tex, p.11): キーワードシート in the top menu
SHEET = [('sheet', ['click l %d %d' % POS['top_sheet'], 'quiet'])]
# kwman.tex §2.2.1.2 (kwiks.tex, p.11): the sheet's コマンド (fiKwInSheet ⑥)
# shows the keyword sheet command window (fiKwInSheetCom)
# kwike.tex §キーワードエディタによる入力 「起動する」 (HELD): キーワードエディタ
# in the top menu, then "マウスで動かして位置を決めクリックすると" the keyword editor
# window appears (the 2026-12-12 FINDING, no window, was this second click
# missing); the place clicked is the item's own (OURS: the stand-in places
# the window at its default place).  「終了する」: the command menu's
# 編集を終了する (OURS position, read off kwic_esp_14_editor_place.png)
EDITOR = [('editor', ['click l %d %d' % POS['top_editor'], 'quiet']),
          ('editor_place', ['click l %d %d' % POS['top_editor'], 'quiet'])]
EDITOR_END = [('editor_end', ['click l %d %d' % POS['editor_end'], 'quiet'])]
COMMAND = [('command', ['click l %d %d' % POS['sheet_command'], 'quiet']),
           ('sheet_end', ['click l %d %d' % POS['command_end'], 'quiet'])]
def typed(text):
    return ['type ' + text, 'key enter', 'quiet']


# the keyword editor's 「キーワードを保存する」 and 「検索を行う」 (kwike.tex,
# HELD; 2026-12-27): a keyword of the manual's kind, a noun or pronoun
# followed by a case particle (kwike.tex example 5), built from the macro
# pane's 体言 and 格助詞 with `+` typed between; saved under the name taigen
# (OURS), which the editor asks for in a window; then the search, whose
# result an output process shows.  The first click on 「検索を行う」 selects
# the editor again (the naming window had the input), the second runs it.
# MEASURED on the drawn screens (--png)
KEYWORD = [('macro_taigen', ['click l 795 399', 'quiet']),
           ('macro_kaku', ['click l 400 53', 'quiet', 'type +', 'quiet', 'click l 800 435', 'quiet']),
           ('save', ['click l 935 73', 'quiet']),
           ('named', ['click l 900 110', 'quiet'] + typed('taigen')),
           ('search', ['click l 895 55', 'quiet', 'click l 895 55', 'quiet'])]
# the results window (kwod.tex §スクロール操作, HELD): ctrl-N one example
# down, ctrl-V a page down, ctrl-H a page right; C-x C-z ends it (the
# window's own help, displays.esp:398-411), asked 「Exit ?」, Yes.  The click
# on the examples first gives them the keys (kwod.tex: 用例表示部をマウスで
# クリックする)
RESULTS = [('next_line', ['click l 300 100', 'quiet', 'ctrlkey n', 'quiet']),
           ('next_page', ['ctrlkey v', 'quiet']),
           ('page_right', ['ctrlkey h', 'quiet']),
           ('exit_asked', ['ctrlkey x', 'ctrlkey z', 'quiet']),
           ('results_end', ['click l 364 149', 'quiet'])]


# INSTALL (4) (HELD): "SIMPOS shell: $ alias dtc yourei_v2##
# dbDeclTableCompiler.  $ dtc +s { ltbroot:source>kwic>standard.decl."  The
# shell is the held login.com's system-menu item `shell`
# (psi/simpos_shell.py, RECONSTRUCTED-FROM-MANUAL; its POS)
DTC = [('shell', ['click l %d %d' % (730, 652), 'quiet']),
       ('alias_dtc', typed('alias dtc yourei_v2##dbDeclTableCompiler.')),
       ('dtc', typed('dtc +s { ltbroot:source>kwic>standard.decl.'))]
# INSTALL (5) (HELD): "$ alias dbm yourei_v2##dbD_Maker.  $ dbm overwrite +s
# &source ltbroot:source>kwic>*.cil &def_jukugo ltbroot:source>kwic>idiom."
# The wildcard finds the held subset placed (DB_FILES)
DBM = [('alias_dbm', ['click l %d %d' % POS['shell_text'], 'quiet'] + typed('alias dbm yourei_v2##dbD_Maker.')),
       ('dbm', typed('dbm overwrite +s &source ltbroot:source>kwic>*.cil '
                     '&def_jukugo ltbroot:source>kwic>idiom.'))]
MENU = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
TOP = [('top', ['click l %d %d' % POS['kwic_item'], 'quiet'])]
# printing a search's result (2026-12-27; kwod.tex, "ファイル，プリンタ，
# テキスト・バッファ出力", HELD): the sheet left as it opens (any two words
# together) and searched, 検索開始, 検索を行う; the result named "all"; in
# the output window one middle click (its menu 出力操作), ウインドウ以外へ
# 出力する, and プリンタ出力 in 出力先指定.  53 pages, one a quiet moment
SEARCH = [COMMAND[0], ('search', ['click l %d %d' % POS['search_start'], 'quiet']),
          ('do_search', ['click l %d %d' % POS['search_do'], 'quiet']),
          ('result', ['click l %d %d' % POS['result_name']] + ['quiet'] + typed('all') + ['quiet'])]
PRINT = [('output_menu', ['click m %d %d' % POS['output_window'], 'quiet']),
         ('output_to', ['click l %d %d' % POS['output_elsewhere'], 'quiet', 'quiet']),
         ('printing', ['click l %d %d' % POS['to_printer']] + ['quiet'] * 4),
         ('printed', ['quiet'] * 60)]
# the routes: 'start' the top menu and its exit (§2.1); 'dtc' INSTALL (4);
# 'sheet' INSTALL (4), then KWIC and the keyword sheet (§2.2.1.1)
ROUTES = {'start': MENU + TOP + EXIT,
          'dtc': MENU + DTC,
          'dbm': MENU + DTC + DBM,
          'sheet': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET,
          'sheet_exit': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET + COMMAND,
          'search': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + EDITOR + KEYWORD + RESULTS,
          'editor': (MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET + COMMAND + EDITOR
                     + EDITOR_END),
          'print': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET + SEARCH + PRINT}


def script(upto=None, route='start'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = list(ROUTES[route])
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='start'):
    """Run the session (cal_esp.run's form).  -> (session, stop, {stage:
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
    DRAWN_WINDOW[0] = route == 'search'
    install(sess.m)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    sess.pages = {}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            if route == 'search':
                sess.pages[name] = results_page(sess)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
        return None
    # the shell's windows recorded for their texts (simpos_shell.run's way)
    import kl0 as K
    made, orig = {}, K.new_instance
    kwic = sess.kwic = []

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##shell_window':
            made.setdefault(cid.split('##')[1], []).append(inst)
        if route == 'search' and cid in (
                'yourei_v2##dspProcess', 'yourei_v2##dspScrollWindow', 'simpos##standard_scrolling_menu'):
            kwic.append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    while pending:
        name = pending.pop(0)[1]
        frames[name] = list(sess.dev.frame.rows)
    sess.made = made
    return sess, stop, frames


def results_page(sess):
    """the results window's rows as text, a reversed part between [ and ]
    (the character image the held code keeps: dspSW_scroll cwi_object, one
    string a row, bit 16 of an element its reverse, displays.esp:859-868);
    None when there is no window or it is gone.  OURS"""
    import kl0 as K
    import librarian_simpos as LS
    m = sess.m
    ws = [i for i in getattr(sess, 'kwic', []) if i.cid.endswith('##dspScrollWindow')]
    try:
        if not ws or K.deref(m.get_slot(ws[-1], 'active')) != 1 or \
                K.deref(m.get_slot(K.deref(m.get_slot(ws[-1], 'superior')), 'active')) != 1:
            return None
        rows = K.deref(m.get_slot(ws[-1], 'cwi_object')).args
    except Exception:
        return None
    out = []
    for row in rows:
        t, on = '', False
        for c in K.deref(row).codes():
            if bool(c & 0x10000) != on:
                on = not on
                t += '[' if on else ']'
            k = K.Str('')
            k.set_codes([c & 0xffff])
            t += LS.cells_as_chars(k.text)
        out.append((t + ']' * on).rstrip())
    return out


def keyword_report(sess, name='taigen'):
    """what the keyword editor left (the `search` route), read from KWIC's
    own objects (OURS): `saved`, the lists with an item called NAME (the
    held code pads it, `         taigen `); and
    `found`, for each output process the search started, its window's title
    and the matches of its result pool, {sentence: [[first, last word]]}"""
    import kl0 as K
    import librarian_simpos as LS
    m = sess.m
    saved, found = [], []

    def nodes(t):
        t, stack = None, [t]
        while stack:
            x = K.deref(stack.pop())
            yield x
            if isinstance(x, (K.Vec, K.Cons)):
                stack.extend(reversed(x.args))

    def slot(i, n):
        try:
            return K.deref(m.get_slot(i, n))
        except Exception:
            return None
    for i in getattr(sess, 'kwic', []):
        items = slot(i, 'items')
        if any(isinstance(x, K.Str) and x.text.strip() == name for x in nodes(items) if items is not None):
            saved.append(i.cid.split('##')[1])
        if i.cid == 'yourei_v2##dspProcess':
            title, pool, hits = slot(i, 'title_string'), slot(i, 'original_output_list'), {}
            for x in nodes(pool.slots[1]) if isinstance(pool, K.Instance) else ():
                # {sentence, {match, {match, ...}}, count, left, right}
                if isinstance(x, K.Vec) and len(x.args) == 5 and isinstance(K.deref(x.args[0]), int):
                    ws = [y.codes() for y in nodes(x.args[1]) if isinstance(y, K.Str)]
                    if ws:
                        hits[K.deref(x.args[0])] = [list(w) for w in ws]
            found.append(dict(title=LS.cells_as_chars(title.text), hits=hits))
    return dict(saved=saved, found=found)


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
            import simpos_shell
            import spooler
            r = dict(printed=[[n, spooler.printed_text(cs)] for n, cs in spooler.printed(sess.m)],
                     stages=list(frames), where=where(sess), dots=dots,
                     texts=simpos_shell.window_texts(sess), catalogue=sorted(
                         c for c in getattr(sess.m, 'catalogue', {}) if c.startswith(DECL_PACKAGE + '##')))
            if route == 'search':
                r['keyword'] = keyword_report(sess)
                r['pages'] = sess.pages
            print('report: ' + json.dumps(r, ensure_ascii=False))
        else:
            for w in where(sess)[:8]:
                print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'kwic_esp_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes (%d defined twice), %d compiled, %d dropped, %d failed, %d refused' % (
            rep['classes'], rep['dups'], len(ts) - len(rep['ours']), len(rep['dropped']), len(rep['failed']),
            len(rep['refused'])))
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
