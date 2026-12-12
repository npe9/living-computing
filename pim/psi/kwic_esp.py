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


def layout_tabs(t):
    """db/idiom has 12 tabs, each at a line's start before a `{` (layout).
    txtstrct.file_codes keeps a tab as 0x0009, and the shared reader's
    text (simpos_fs.text_of, which kl0 input_terms reads) renders it as the
    cell `<0009>`, so the 133rd jukugo/2 term does not read; gett/2 then
    fails at it and the held read_keyword_loop/3 (dbDM_Tsearch.esp:78-88)
    retries forever (its third clause).  INFERENCE: SIMPOS's reader took a
    tab as layout.  OURS: each tab placed as a space, for KWIC's database
    files only (the shared text_of is a kl0/reader question, readme)"""
    return t.replace('\t', ' ')


def add_alias(m, name, path):
    """a system logical name NAME: -> PATH (INSTALL (1)(a) "define logical
    name"; simpos_fs's system alias list, OURS form)"""
    import kl0 as K
    W = K.ClassRef('simpos##world')
    m.set_slot(W, 'system', K.Cons(K.Cons(K.Str(name), K.Cons(K.Str(path), K.NIL)),
                                   m.get_slot(W, 'system')))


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
        txtstrct.put_file(m, SOURCE, n, layout_tabs(text(DB_DIR + n)))
    for n in DATA_FILES:
        txtstrct.put_file(m, SOURCE, n, text(SRC_DIR + n))
    for n in ('yourei.constant', 'keyMacro.def'):
        txtstrct.put_file(m, FILES, n, text(SRC_DIR + n))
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
    ( :get_contents_at(Tap!index, L, Key), !, Tap!rest := L ; Tap!rest := [] );
:at_end(Tap) :- Tap!rest == [];
:get(Tap, X) :- next(Tap!rest, X, R), Tap!rest := R;
local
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
# standard_temporary_scrolling_menu (missing from the stand-ins; window.md
# §2 lists it with the scrolling menus, census row c:create/3): KWIC makes
# its sheet command window (inSheet1.esp:362, fiKwInSheetCom) and its
# feature-value windows (:418) with it.  INFERENCE: drawn as the
# standard_temporary_menu stand-in (nature temporary_menu), with no
# scrolling; here for this session only, as as_menu_input above.
# LABEL: OURS (class name HELD USAGE)
SIMPOS_SRC = """class standard_temporary_scrolling_menu has
nature
temporary_menu;
end.
class as_menu_input has
instance
:read(W, Code) :- :get(W!buffer, {_, Code, _, _, _});
end.
class date has
:present(C, D) :- D = #date_time!date;
:now(C, D) :- :new(C, D), D!day := #date_time!date;
instance
attribute day := 0;
end.
class table_file has
instance
attribute name := 0, full_name := 0, directory := 0, record_size := 0, data := 0, position := 0;
:full_pathname(F, Name) :- Name = F!full_name;
:open(F);
:open(F, Mode);
:close(F);
:file_marker(F, F);
:number(F, N) :- N = F!position;
:move(F, N) :- F!position := N;
:get_data(F, F!data);
end.
"""
# table_file (a SIMPOS class: "a table file is an ordered collection of
# fixed-length records ... When a file is created, the record size must be
# specified", TR-059 PDF p16 (folio 12) (2), PRINTED, OCR ndl; TR-055 PDF
# p16 "a table file which stores fixed-length records").  KWIC's dbFile
# (dbFile.esp:13-233, HELD USAGE) is its one user: make_only/4 with the
# record size in bytes, get_data/2 the file's buffer (a heap vector of
# record_size/4 words: dbFile divides its length by RecordSize/4), move/2
# and read/1, write/1 at the record position, file_marker/2 and number/2,
# read_data/2 and write_data/2 (the header record 0), open/1,2, close/1,
# full_pathname/2, and :retrieve(#directory, ...) finding it again by its
# path (get_table_file/2, :158-164).  INFERENCE from those uses: read/1
# copies the record at the position into the buffer and FAILS past the
# last record (make_only/5's `(:read(TableFile), !; set_first(Buffer,
# 1))` on a new file); write/1 copies the buffer to the record at the
# position (one past the last adds a record); neither moves the position
# (dbFile moves first, :180-181, :204-207); read_data/2 gives the record
# at the position as a new vector and write_data/2 writes a vector there
# (sync/3, :214-222); the marker is the file, its number the position
# (as dbFile's own file_marker/2, :142).  OURS: the records held on the
# Python side (m.kwic_tables), the file placed in its directory as a
# binary_file is; open and close do nothing.  For this session only, in
# the package simpos (as as_menu_input above)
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


def check_info_qualified(inner):
    """:check_info(#library, Package##Name, Kind) -- the id a '##' term, as
    librarian_simpos's get_class_object/3 takes it (PAPYRUS).  USAGE:
    fncFunction get_class_object/3 (functions.esp:150-166, HELD) sends
    check_info then get_class_object with the same Class, and sysLoader
    passes `Package##sysRoot` (systems.esp:284).  INFERENCE: the term names
    the class id 'Package##Name' and goes on as the atom form (kl0
    library_check_info, F6's file: wrapped here, not edited; a kl0
    question in psi/readme/kwic_esp.md)."""
    def model(m):
        import kl0 as K
        t = K.deref(m.x[0])
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom('##'):
            p, n = K.deref(t.args[1]), K.deref(t.args[2])
            if isinstance(p, K.Atom) and isinstance(n, K.Atom):
                m.x[0] = K.Atom('%s##%s' % (p.name, n.name))
        return inner(m)
    return model


def class_id_qualified(inner):
    """:get_class_id_in_package(#library, Package##Name, _, _, ^Id, _) --
    fncFunction get_class_object/3 (functions.esp:150-155, HELD) sends it
    with the '##' term and the package place unbound, when check_info/3
    says the class has no object, to load it.  INFERENCE: the term names
    the class and its package (the library model, librarian_simpos.py,
    takes the name and the package apart, as the held Librarian copy
    sends it, ds_bep.esp:2731).  OURS: split here; a kl0/library question
    (psi/readme/kwic_esp.md)."""
    def model(m):
        import kl0 as K
        t = K.deref(m.x[0])
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom('##'):
            p, n = K.deref(t.args[1]), K.deref(t.args[2])
            if isinstance(p, K.Atom) and isinstance(n, K.Atom):
                if not m.unify(m.x[1], p):
                    return m.fail()
                m.x[0] = n
                cid = '%s##%s' % (p.name, n.name)
                if cid not in getattr(m, 'catalogue', {}) and cid not in m.lib.templates:
                    # OURS: loud, not the held failure (which ends the
                    # KWIC process with no word): the class is made by an
                    # INSTALL step not run here (the word dictionary
                    # db29s##dic by (5) dbm, dbDM.esp check_DicClass/2)
                    raise K.Refusal('simpos', 'library: class %s is not catalogued' % cid)
        return inner(m)
    return model


def class_name(m):
    """:class_name(Class, ^Name) on a class of yourei_v2: its name without
    the package.  kl0 answers it for simpos## classes only (step 3m: "for
    a class of another package whether the package is part of the name is
    not witnessed").  USAGE (HELD): winIcon change_icon_id_key/2
    (windows.esp:369-372) looks the name up among the class names of an
    icon file's {Filename, Classname, Type} entries and of
    default_icon_pattern/3, and dbFile get_table_file/2 (dbFile.esp:158-161)
    compares it with the bare `table_file`.  INFERENCE from those uses: the
    bare name, as kl0's simpos## answer.  A kl0 question
    (psi/readme/kwic_esp.md)."""
    import kl0 as K
    r = K.deref(m.x[1])
    if not isinstance(r, K.ClassRef):
        raise K.Refusal('simpos', 'class_name/2 of %r' % (r,))
    return m.proceed() if m.unify(m.x[0], K.Atom(r.cid.split('##', 1)[1])) else m.fail()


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
    import espc
    return [espc.jis_code(c) for c in text]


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


def install_simpos(m):
    """SIMPOS_SRC's classes into the package simpos, for this session"""
    import espc
    ts, failed = espc.compile_text(SIMPOS_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals and t.id not in m.lib.templates, t.id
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


def qualified_terms(m):
    """KWIC's files read with gett/2: an atom 'pkg##name' becomes the term
    '##'(pkg, name).  HELD: dtCompiler get_ClassName/2 (dtCompiler.esp:
    100-104) unifies the yourei.constant entry `declaration_class(db29s##
    declaration_table)` with `DefaultPackage ## DefaultClass`, falling back
    to use_package/1 for a bare class name; so SIMPOS's reader gave the
    term (the held Librarian copy builds '##'(P, N) too, ds_bep.esp:2732).
    The shared reader (psi/esp_reader.py) reads ONE atom, which kl0's class
    lookups take (the login files' menu items); changing it is a kl0 and
    reader question (readme).  For this session, and only for the files
    under the KWIC directories (FILES, LTBROOT), OURS: the terms rewritten
    after reading.  A wrapper of the machine's input_terms."""
    import kl0 as K
    import simpos_fs
    orig = m.input_terms
    if getattr(orig, '_kwic', False):
        return

    def conv(t):
        t = K.deref(t)
        if isinstance(t, K.Atom) and '##' in t.name:
            p, n = t.name.split('##', 1)
            return K.Vec([K.Atom('##'), K.Atom(p), K.Atom(n)])
        if isinstance(t, K.Vec):
            return K.Vec([conv(a) for a in t.args])
        if isinstance(t, K.Cons):
            return K.Cons(conv(t.args[0]), conv(t.args[1]))
        return t

    cache = {}

    def wrapped(inp, var_names=None):
        f = m.get_slot(inp, 'file')
        name = m.get_slot(f, 'full_name') if isinstance(f, K.Instance) else None
        name = simpos_fs.text_of(name.codes()) if isinstance(name, K.Str) else ''
        if not (name.startswith(FILES) or name.startswith(LTBROOT)):
            return orig(inp, var_names=var_names)
        pool = m.input_pool(inp)
        text = m.get_slot(f, 'contents')
        if var_names is not None or not isinstance(text, K.Str):
            terms, pos, err = orig(inp, var_names=var_names)
            return [conv(t) for t in terms], pos, err
        if pool is not None:
            key = (id(text), len(text.codes()), tuple(pool))
            if key not in cache:
                terms, _pos, err = orig(inp)
                cache[key] = ([conv(t) for t in terms], err)
            terms, err = cache[key]
            return terms, m.get_slot(inp, 'position'), err
        # no operator pool asked for: dbD_Maker reads the .cil texts so
        # (dbDM.esp:442-450, `:create(#standard_input_file, ...)` then
        # gett/2), and the shared reader's no-pool form (the login files')
        # has no operators, so `{品詞/名詞, ...}` does not read.
        # INFERENCE: SIMPOS's standard_input_file read with the system's
        # operators when none was set; OURS: esp_reader with an empty pool
        # (op_table: the system operators), for KWIC's files only (a kl0
        # question, readme).  The terms are cached per text (the shared
        # input_terms reads the whole file again at each gett/2)
        key = (id(text), len(text.codes()))
        if key not in cache:
            import esp_reader
            terms, err = esp_reader.read_terms(K, simpos_fs.text_of(text.codes()), [], upto_error=True)
            cache[key] = ([conv(t) for t in terms], err)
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
# row CLS-two_three_tree).  PRINTED: TM-146 PDF p40 (folio 36, OCR
# ndl+tes agree): "SIMPOS supports the 2-3 tree (class two_three_tree),
# with which one searches, adds and deletes by key; it is made of stack
# vectors and reaches any datum in order log n" (in Japanese).  The
# argument places are HELD USAGE, class methods with the tree as a value:
#   :get_at(#two_three_tree, Tree, Object, Key)  dbDM.esp:461, :498
#   :add_at(#two_three_tree, Tree1, Object, Key, Tree2)  :465, :473
#   :put_at(#two_three_tree, Tree1, Object, Key, Tree2)  :502-503, :764
#   :get_contents(#two_three_tree, Tree, [{Key, Object}, ...])  :714-718
# (the object before the key, as the pool classes' add_at/3, :600; the
# empty tree is [] (:499, :752); get_contents's {Key, Object} from
# put_ManagerFiles_loop's `{SyuttenCode, BPool}`).  INFERENCE from those
# uses: get_at fails on a missing key; put_at replaces or adds; add_at
# adds a key not there (every held add_at follows a failed get_at; a key
# already there is refused, loud: OURS); get_contents in key order (a
# search tree; the order of atoms OURS: their names).  OURS
# representation: the list [{Key, Object}, ...] in key order (not a
# balanced tree; log n not modelled).  Kept in the driver: a new stand-in
# class in simpos moves test_csp (cal_esp.md "Pins moved")
def _ttt_key(k):
    import kl0 as K
    k = K.deref(k)
    if isinstance(k, bool) or not isinstance(k, (int, K.Atom)):
        raise K.Refusal('simpos', 'two_three_tree: key %r (OURS model: integers and atoms)' % (k,))
    return (0, k, '') if isinstance(k, int) else (1, 0, k.name)


def _ttt_items(t):
    import kl0 as K
    out = []
    t = K.deref(t)
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        out.append((_ttt_key(e.args[0]), K.deref(e.args[0]), e.args[1]))
        t = K.deref(t.args[1])
    if t != K.NIL:
        raise K.Refusal('simpos', 'two_three_tree: not a tree %r' % (t,))
    return out


def _ttt_term(items):
    import kl0 as K
    t = K.NIL
    for _s, k, v in sorted(items, key=lambda x: x[0], reverse=True):
        t = K.Cons(K.Vec([k, v]), t)
    return t


def ttt_get_at(m):
    key = _ttt_key(m.x[2])
    for s, _k, v in _ttt_items(m.x[0]):
        if s == key:
            return m.proceed() if m.unify(m.x[1], v) else m.fail()
    return m.fail()


def ttt_put(add):
    def model(m):
        import kl0 as K
        key = _ttt_key(m.x[2])
        items = _ttt_items(m.x[0])
        if add and any(s == key for s, _k, _v in items):
            raise K.Refusal('simpos', 'two_three_tree add_at/5: key %r is there (OURS: not modelled)'
                            % (K.deref(m.x[2]),))
        items = [x for x in items if x[0] != key] + [(key, K.deref(m.x[2]), m.x[1])]
        return m.proceed() if m.unify(m.x[3], _ttt_term(items)) else m.fail()
    return model


def ttt_get_contents(m):
    items = sorted(_ttt_items(m.x[0]), key=lambda x: x[0])
    return m.proceed() if m.unify(m.x[1], _ttt_term(items)) else m.fail()


def table_make_only(m):
    """table_file make_only/4 (#table_file, ^File, Pathname, RecordSize)
    (above): a new, empty table file in the directory the path names
    (the same name replaced: OURS)"""
    import kl0 as K
    import simpos_fs
    p, size = K.deref(m.x[1]), K.deref(m.x[2])
    if not isinstance(p, K.Str) or not isinstance(size, int) or size % 4:
        raise K.Refusal('simpos', 'table_file make_only/4 on %r, %r' % (p, size))
    t = simpos_fs.text_of(p.codes())
    cut = max(t.rfind('>'), t.rfind(':'))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, t[:cut] if t[cut] == '>' else t[:cut + 1], 0)
    if not isinstance(d, K.Instance) or d.cid != 'simpos##directory':
        raise K.Refusal('simpos', 'table_file make_only/4: no directory %r' % t[:cut + 1])
    name = t[cut + 1:]
    f = K.new_instance(m.lib, 'simpos##table_file', m)
    full = simpos_fs.text_of(K.deref(m.get_slot(d, 'full_name')).codes()) + '>' + name
    for slot, v in (('name', K.Str(name)), ('full_name', K.Str(full)), ('directory', d), ('record_size', size),
                    ('data', K.Vec([0] * (size // 4), heap=True)), ('position', 0)):
        m.set_slot(f, slot, v)
    ents, t2 = [], K.deref(m.get_slot(d, 'entries'))
    while isinstance(t2, K.Cons):
        e = K.deref(t2.args[0])
        if K.deref(e.args[0]).text != name:
            ents.append(e)
        t2 = K.deref(t2.args[1])
    new = K.NIL
    for e in reversed(ents):
        new = K.Cons(e, new)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), new))
    if not hasattr(m, 'kwic_tables'):
        m.kwic_tables = {}
    m.kwic_tables[f.serial] = (f, [])
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


def _table(m, reg, what):
    import kl0 as K
    f = K.deref(m.x[reg])
    if not isinstance(f, K.Instance) or f.serial not in getattr(m, 'kwic_tables', {}):
        raise K.Refusal('simpos', 'table_file %s on %r' % (what, f))
    return f, m.kwic_tables[f.serial][1], K.deref(m.get_slot(f, 'position'))


def _words(v):
    import kl0 as K
    return [K.deref(a) for a in K.deref(v).args]


def table_read(m):
    """table_file read/1 (above)"""
    import kl0 as K
    f, recs, pos = _table(m, 0, 'read/1')
    if not 0 <= pos < len(recs):
        return m.fail()
    data = K.deref(m.get_slot(f, 'data'))
    data.args[:] = list(recs[pos])
    return m.proceed()


def table_write(m):
    """table_file write/1 (above)"""
    import kl0 as K
    f, recs, pos = _table(m, 0, 'write/1')
    if not 0 <= pos <= len(recs):
        raise K.Refusal('simpos', 'table_file write/1 at %r of %d records' % (pos, len(recs)))
    w = _words(m.get_slot(f, 'data'))
    if pos == len(recs):
        recs.append(w)
    else:
        recs[pos] = w
    return m.proceed()


def table_read_data(m):
    """table_file read_data/2 (above): (^Vector, File), the receiver last"""
    import kl0 as K
    f, recs, pos = _table(m, 1, 'read_data/2')
    if not 0 <= pos < len(recs):
        return m.fail()
    return m.proceed() if m.unify(m.x[0], K.Vec(list(recs[pos]), heap=True)) else m.fail()


def table_write_data(m):
    """table_file write_data/2 (above)"""
    import kl0 as K
    f, recs, pos = _table(m, 1, 'write_data/2')
    if not 0 <= pos <= len(recs):
        raise K.Refusal('simpos', 'table_file write_data/2 at %r of %d records' % (pos, len(recs)))
    w = _words(m.x[0])
    if pos == len(recs):
        recs.append(w)
    else:
        recs[pos] = w
    return m.proceed()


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
    new.set_codes(list(old.codes()) + _codes(text))
    m.set_slot(o, 'string', new)
    return m.proceed()


def _slot_names(m, o):
    co = m.lib.build(o.cid)
    return [e.name for e in co.instance_slots]


UNPARSER_MODELS = {('quote_atom', 1): unparser_mode(True), ('unquote_atom', 1): unparser_mode(False),
                   ('putt', 2): unparser_putt}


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


TABLE_MODELS = {('class', 'make_only', 4): table_make_only, ('instance', 'read', 1): table_read,
                ('instance', 'write', 1): table_write, ('instance', 'read_data', 2): table_read_data,
                ('instance', 'write_data', 2): table_write_data}


TTT_MODELS = {('get_at', 4): ttt_get_at, ('add_at', 5): ttt_put(True), ('put_at', 5): ttt_put(False),
              ('get_contents', 3): ttt_get_contents}


def install_models(m):
    install_simpos(m)
    qualified_terms(m)
    m.models[('simpos##time', 'class', 'present', 2)] = time_present
    m.models[('simpos##directory', 'class', 'retrieve_with_wildcard', 3)] = retrieve_with_wildcard3
    m.models[('simpos##directory', 'class', 'make', 3)] = directory_make
    m.models[('simpos##date', 'instance', 'get_string', 2)] = date_get_string2
    for (name, n), f in TTT_MODELS.items():
        m.models[('simpos##two_three_tree', 'class', name, n)] = f
    for (sec, name, n), f in TABLE_MODELS.items():
        m.models[('simpos##table_file', sec, name, n)] = f
    m.models[('simpos##library_utility', 'instance', 'delete', 2)] = utility_delete
    m.models[('simpos##as_inferior', 'instance', 'set_mode', 2)] = window_set_mode
    for (name, n), f in UNPARSER_MODELS.items():
        m.models[('simpos##as_esp_unparser', 'instance', name, n)] = f
    m.models[('simpos##process', 'instance', 'standard_message', 2)] = standard_message
    for (name, n), f in SYMBOLIZER_MODELS.items():
        m.models[('simpos##symbolizer', 'class', name, n)] = f
    for cid in list(m.lib.templates):
        if cid.startswith(PACKAGE + '##'):
            m.models[(cid, 'class', 'class_name', 2)] = class_name
    # m.models is the machine's shared model table: wrap once
    L = 'simpos##library'
    for key, wrap in (((L, 'class', 'check_info', 3), check_info_qualified),
                      ((L, 'class', 'get_class_id_in_package', 6), class_id_qualified)):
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
    'command_end': (304, 351),      # キーワード入力・検索を終了する (kwic_esp_12_command.png; 18-dot kanji_16 menu rows since the font sweep)
    'top_editor': (960, 626),       # キーワードエディタ in the top menu
}
# kwman.tex §2.1.2 (p.10): 終了 in the top menu ends KWIC, the top menu and
# the windows made from it go away
EXIT = [('exit', ['click l %d %d' % POS['top_exit'], 'quiet'])]
# kwman.tex §2.2.1.1 (kwiks.tex, p.11): キーワードシート in the top menu
SHEET = [('sheet', ['click l %d %d' % POS['top_sheet'], 'quiet'])]
# kwman.tex §2.2.1.2 (kwiks.tex, p.11): the sheet's コマンド (fiKwInSheet ⑥)
# shows the keyword sheet command window (fiKwInSheetCom)
# kwman.tex §2.2.2 (kwiks.tex): キーワードエディタ in the top menu.  FINDING
# (2026-12-12): after the sheet's end, this click shows no editor window
# and every process waits (not on a route; psi/readme/kwic_esp.md)
EDITOR = [('editor', ['click l %d %d' % POS['top_editor'], 'quiet'])]
COMMAND = [('command', ['click l %d %d' % POS['sheet_command'], 'quiet']),
           ('sheet_end', ['click l %d %d' % POS['command_end'], 'quiet'])]
def typed(text):
    return ['type ' + text, 'key enter', 'quiet']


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
# the routes: 'start' the top menu and its exit (§2.1); 'dtc' INSTALL (4);
# 'sheet' INSTALL (4), then KWIC and the keyword sheet (§2.2.1.1)
ROUTES = {'start': MENU + TOP + EXIT,
          'dtc': MENU + DTC,
          'dbm': MENU + DTC + DBM,
          'sheet': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET,
          'sheet_exit': MENU + DTC + DBM + [('menu2', MENU[0][1])] + TOP + SHEET + COMMAND}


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
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
        return None
    # the shell's windows recorded for their texts (simpos_shell.run's way)
    import kl0 as K
    made, orig = {}, K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##shell_window':
            made.setdefault(cid.split('##')[1], []).append(inst)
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
            r = dict(stages=list(frames), where=where(sess), dots=dots,
                     texts=simpos_shell.window_texts(sess), catalogue=sorted(
                         c for c in getattr(sess.m, 'catalogue', {}) if c.startswith(DECL_PACKAGE + '##')))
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
