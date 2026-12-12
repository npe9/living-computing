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
ICON_SRC = """class kwic_icon_display_slot has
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
    t = text(member)
    for old, new, why in REWRITES.get(member, ()):
        assert t.count(old) == 1, '%s: the text of rewrite %r moved' % (member, why)
        t = t.replace(old, new)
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
        ours, _n = espc.parse_text(ICON_SRC, '<kwic_esp.py ICON_SRC>')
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


def install(m):
    """INSTALL on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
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
    # INSTALL (2) the text database: a HELD SUBSET, the smallest text
    # 5G.cil (94,332 bytes of the 16 .cil, 11 MB; MEASURED, the tar
    # listing) and the idiom file (db/idiom) that (5) names
    for n in DB_FILES:
        txtstrct.put_file(m, SOURCE, n, text(DB_DIR + n))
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
SIMPOS_SRC = """class as_menu_input has
instance
:read(W, Code) :- :get(W!buffer, {_, Code, _, _, _});
end.
class date has
:present(C, D) :- D = #date_time!date;
end.
"""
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

    def wrapped(inp, var_names=None):
        terms, pos, err = orig(inp, var_names=var_names)
        f = m.get_slot(inp, 'file')
        name = m.get_slot(f, 'full_name') if isinstance(f, K.Instance) else None
        name = simpos_fs.text_of(name.codes()) if isinstance(name, K.Str) else ''
        if name.startswith(FILES) or name.startswith(LTBROOT):
            terms = [conv(t) for t in terms]
        return terms, pos, err
    wrapped._kwic = True
    m.input_terms = wrapped


def install_models(m):
    install_simpos(m)
    qualified_terms(m)
    m.models[('simpos##time', 'class', 'present', 2)] = time_present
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


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'kwic_item': (977, 637),
    'shell_text': (300, 200),       # inside shell_1's text (kwic_esp_4_dtc.png)
    'top_exit': (920, 680),         # 終了 in the top menu (kwic_esp_2_top.png)
    'top_sheet': (960, 608),        # キーワードシート
}
# kwman.tex §2.1.2 (p.10): 終了 in the top menu ends KWIC, the top menu and
# the windows made from it go away
EXIT = [('exit', ['click l %d %d' % POS['top_exit'], 'quiet'])]
# kwman.tex §2.2.1.1 (kwiks.tex, p.11): キーワードシート in the top menu
SHEET = [('sheet', ['click l %d %d' % POS['top_sheet'], 'quiet'])]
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
          'sheet': MENU + DTC + [('menu2', MENU[0][1])] + TOP + SHEET}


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
