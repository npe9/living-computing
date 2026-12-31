#!/usr/bin/env python3
"""CIL Version 4.0, "Complex Indeterminates based Language" (IFS No.40,
`natural-lang/simpos/cil.tar.gz`, ICOT 1992), on its SPEC programming
environment: an ESP application for SIMPOS alone (docs/apps_plan.md §4),
run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/cil.py compile
        the ESP files the held INSTALL.esp catalogues (ms_*, es_*, ds_*,
        cil_kl0, cil_esp, cil_mta; and INSTALL.esp itself) compiled by
        psi/espc.py, each class into the package its file's use_package/1
        names; the dropped, failed and refused items listed
    python3 -I psi/cil.py run [--route R] [--upto STAGE] [--png DIR] [--report]
        man/coordinator.tex §2.1 and man/workspace.tex §2.5 (HELD): "spec"
        from the system menu, the coordinator, then the route's stages;
        prints where it stopped (--report: one JSON line, for
        psi/test_cil.py; --png DIR: a screen per stage, cil_N_STAGE.png)

Held compiled code: none.  The archive's 200 members are man/ (the
manual's TeX and its screen bitmaps, *.ps), src/ (46 ESP and SPEC files:
the SPEC environment's three packages spec_ms, spec_es, spec_ds in ESP;
the capsules kl0, meta, esp_call in ESP; the CIL capsules in SPEC, *.spec)
and the READMEs (MEASURED 2026-12-15, its tar listing).  So this is espc
over the held source, as psi/cal_esp.py and psi/kwic_esp.py.

The installation (INSTALL, HELD; src/INSTALL.esp cil_install, HELD):
  2.1  the source files in me:cil>src (text, as psi/txtstrct.py puts them);
  2.2  the Librarian catalogues INSTALL.esp; `call cil_install` in the
       shell makes the packages spec_ms, spec_es, spec_ds and catalogues
       their files (ms_install, es_install, ds_install): here every class
       compiled into its package and put in the machine's library before
       login (OURS time, as psi/cal_esp.py); the rest of cil_install (the
       SPEC compiler over the .spec files) is psi/readme/cil.md "The
       install";
  2.3  login.com: the item {"spec", spec_ms##coordinator} (HELD line; OURS
       place: the end of the system menu's second column, as CAL's).

Third-party files: the archive is read in memory only; nothing from it is
written to the repository.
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

ARCHIVE = 'natural-lang/simpos/cil.tar.gz'
SRC_DIR = 'src/'
ME = '>sys>user>pmpsi'                          # simpos_fs.ME
HOME = ME + '>cil>src'                          # INSTALL 2.1 "me:cil>src" (HELD)
MENU_ITEM = '{"spec", spec_ms##coordinator}'    # INSTALL 2.3 (HELD)
# INSTALL.esp cil_install (HELD): the files each step catalogues, in its order
MS = ['ms_cdn', 'ms_cfm', 'ms_dic', 'ms_etl', 'ms_idm', 'ms_idx', 'ms_ist', 'ms_mdm',
      'ms_msm', 'ms_obm', 'ms_spm', 'ms_stm', 'ms_utl']
ES = ['es_dic', 'es_gin', 'es_ins', 'es_int', 'es_mdm', 'es_trc', 'es_utl', 'es_wks']
DS = ['ds_bep', 'ds_brs', 'ds_cmp', 'ds_dic', 'ds_edt', 'ds_fep', 'ds_mdm']
CAPSULES = ['cil_kl0', 'cil_esp', 'cil_mta']
FILES = [n + '.esp' for n in MS + ES + DS + CAPSULES] + ['INSTALL.esp']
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


# Source rewrites of this session (OURS, kwic_esp.py REWRITES' way):
# {member: [(held text, compiled text, why)]}, each held text found exactly
# once; the file placed in me:cil>src is the held text.
#
# INSTALL.esp catalog/2: ms_install, es_install and ds_install (and
# cil_install's capsule step) catalogue the ESP files with the library
# utility and save them.  Here those classes were compiled and put in the
# machine's library before login (OURS time, as psi/cal_esp.py, the
# module head), so catalog/2 does not catalogue them again; it sends the
# OURS cil_catalogue catalogued/2 (SIMPOS_SRC, model catalogued), which
# counts the classes of those files as loaded for check_class_id/3 (Info
# 8; INFERENCE: cataloguing makes the class, as the SPEC code's own
# "loading module" check, ms_mdm.esp :1940-1948, assumes a catalogued
# class needs no loading).  Without it every get of the message dictionary
# spec_ms##message after INSTALL showed its own loading message, which got
# the dictionary again, without end (OBSERVED 2026-12-15).  The rest of
# cil_install (the packages made, the messages, the SPEC directories, the
# SPEC compiler over the .spec files) runs as held.
REWRITES = {
    SRC_DIR + 'INSTALL.esp': [
        ('catalog(Install, Source_list):-\n'
         '    L = Install!library_utility,\n'
         '    :catalogue(L, Source_list, Class_id_list),\n'
         '    :save(L, Class_id_list);',
         'catalog(_, Source_list):-\n    :catalogued(#cil_catalogue, Source_list);',
         'the ESP files catalogued before login'),
        # create_compiler/1 sets confirm, esp_file, auto_save and warning on
        # a compiler_state S it makes and then drops: S is not given to the
        # compiler, whose own state (ds_cmp.esp compiler_state
        # create_table/1, :240-251) has confirm(on) and warning(on).  With
        # those the SPEC syntax checker stops the install at its first
        # warning with a confirm menu (OBSERVED 2026-12-15, cil_dcg.spec).
        # The install guide (INSTALL 2.2 (2), HELD) lists only the
        # "!!... end!!" messages for the 22 minutes, so the settings
        # reached the compiler.  OURS: S given to it with the compiler's
        # own set_state/2 (ds_cmp.esp :44-45, `:set_state(CMP, State)`).
        # Open for the owner: SIMPOS may instead have shared one state
        # table among the compiler_state instances (initiation_table is
        # not printed)
        ('    :set_state(S,warning,off);',
         '    :set_state(S,warning,off),\n    :set_state(Spec_compiler,S);',
         'the compiler state set on the compiler'),
    ],
    # SPEC KL0's method_call/3 (:509, "First argument specifies an object,
    # second a predicate name, third a stack vector of argument(s)"): espc has
    # no opcode for its built-in '$$call_method'/3, so the predicate was
    # refused and a CIL goal that sends a method, print/1 among them, stopped
    # (OBSERVED 2026-12-28 on TM-756's examples).  The held line under it,
    # commented out, says what it is: `:refute(Obj,Method,Args)`.  OURS: the
    # dynamic call itself (call_method4), not a send of refute/3, as in
    # process_catch_for_specified_throw below
    SRC_DIR + 'cil_kl0.esp': [
        ("    '$$call_method'(Obj,Method,Args);\n%    :refute(Obj,Method,Args);",
         "    :call_method(#simpos##cil_catalogue, Obj, Method, Args);",
         'the built-in $$call_method/3'),
        # a method head under `` (deep macro suppression, PRINTED
        # program-e.tex:7770-7779: the macros in the term are not expanded)
        # is the method inside; espc took it as a method named ``.  OURS
        (':(``(method_call(Builtin, _0,_1,_2))):-!,', ':method_call(Builtin, _0,_1,_2):-!,', 'a suppressed method head'),
        (':(``(code(_, _0,_1))):-!,', ':code(_, _0,_1):-!,', 'a suppressed method head'),
    ],
    # (bind_hook/2: until 2026-12-16 four bind_hook goals were rewritten
    # here, list_size/2 and min_in_list/2 to run the goal after the call
    # and the interpreters' demon hooks to a loud refusal; kl0 now has
    # blt 8a, so the held text is compiled: kl0.py op_bind_hook)
    # operator_tool clear/1 (ms_etl.esp:533-540) empties a SIMPOS operator
    # pool through its slots current_cell, current_op and op_table; its
    # comment says "This clearance depends on implementation of simpos
    # operator pool.  If implemantation changes, this procedure must be
    # rewrited."  The operator_pool stand-in (psi/standin/operator_pool.esp,
    # OURS) keeps the operators added to a pool in `operators`; OURS: that
    # is emptied (the system's operators stay, as in every stand-in pool,
    # and the SPEC set added next replaces their entries of the same type)
    SRC_DIR + 'ms_etl.esp': [
        ('clear(Operator_pool):-\n'
         '    Operator_pool!current_cell := 0,\n'
         '    Operator_pool!current_op   := 0,\n'
         '    :clear(Operator_pool!op_table);',
         'clear(Operator_pool):-\n'
         '    Operator_pool!operators := [];',
         'the operator pool emptied, the stand-in\'s way'),
    ],
    # (ds_fep.esp check_token/2, :1864-1867, `Code < key#enter` "white
    # character skipping": until 2026-12-30 rewritten here to `Code < 32`,
    # OURS, because espc's key#enter was then 16#8007, above every JIS
    # code.  Since 2026-12-30 key#enter is PRINTED, FF (TM-388 App. E
    # p.162), so the held text is compiled as it is: every control (00-1F)
    # and meta (80-FE) code is below FF and every character's JIS code
    # (16#2121..) above, which is the comment's reading and es_trc.esp
    # pmacs_command/1's ("allows control_code and meta_code").  NOT RUN:
    # ds_fep's lex/7 needs move_to_nonblank/1 and see/2 on a text buffer,
    # which no stand-in has, so test_cil passes without the rewrite and
    # also with the old 16#8007 bound planted here (both observed
    # 2026-12-30, docs/deep_sweep_phase2_followup_2026-12-30.md).  es_trc's pmacs_command/1 changes meaning with the
    # value: at 16#8007 every JIS character passed it, at FF none does.)
}
def compiled_text(member):
    """the held file's text as compiled here (REWRITES applied)"""
    t = text(member)
    for held, new, why in REWRITES.get(member, []):
        assert t.count(held) == 1, (member, why)
        t = t.replace(held, new + '\n' * max(0, held.count('\n') - new.count('\n')))
    return t


USE_PACKAGE = re.compile(r'^[ \t]*use_package\((\w+)\)[ \t]*\.', re.M)


def parts(member):
    """[(package, text)] of the held file MEMBER, cut at its use_package/1
    lines: each class goes into the package its file names before it (the
    Librarian's special_term use_package, HELD COPY ds_bep.esp:2808).
    Every CIL ESP file but INSTALL.esp names one before its first class;
    the text before is comments.  INSTALL.esp names none: the Librarian
    puts it in the user's package (INSTALL 2.2 (1), the process's package,
    librarian_simpos.USER_PACKAGE).  Lines are kept: each part is the
    whole file with the other parts blanked, so line numbers stay the
    file's."""
    import librarian_simpos
    t = compiled_text(member)
    marks = [(mo.start(), mo.end(), mo.group(1)) for mo in USE_PACKAGE.finditer(t)]
    if not marks:
        return [(librarian_simpos.USER_PACKAGE, t)]
    out = []
    for i, (s, e, pkg) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(t)
        body = t[e:end]
        pre = re.sub(r'[^\n]', ' ', t[:e])
        post = re.sub(r'[^\n]', ' ', t[end:])
        out.append((pkg, pre + body + post))
    return out


# the three classes the Librarian already holds from this file: the
# Librarian program compiles cil's copy of them (ds_bep.esp:1777-3518,
# psi/librarian_simpos.py held_templates), the same text into the same
# package; they are taken from there, not compiled twice
LIBRARIAN_HELD = ('librarian_class_generator', 'librarian_read_term', 'library_utility')


_COMPILED = None


def compile_package():
    """-> (templates, report): every class of FILES, in its package"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        import librarian_simpos
        rep = dict(dropped=[], failed={}, refused=[], packages={})
        by_pkg = {}
        for f in FILES:
            for pkg, t in parts(SRC_DIR + f):
                d, nerr = espc.parse_text(t, f)
                rep['dropped'] += ['%s: %s' % (f, x) for x in espc.source_refusals(d, f)]
                if nerr:
                    rep['dropped'].append('%s: %d items not parsed' % (f, nerr))
                if pkg == librarian_simpos.PACKAGE:
                    d = [x for x in d if not (x['kw'] == 'class' and x['name'] in LIBRARIAN_HELD)]
                by_pkg.setdefault(pkg, []).extend(d)
        ts = []
        for pkg, defs in by_pkg.items():
            names = [d['name'] for d in defs if d['kw'] == 'class']
            twice = sorted(n for n in set(names) if names.count(n) > 1)
            assert not twice, (pkg, twice)
            t, failed = espc.compile_classes(defs, pkg)
            rep['packages'][pkg] = len(t)
            rep['failed'].update({'%s##%s' % (pkg, c): str(e) for c, e in failed.items()})
            ts += t
        ts += [t for t in librarian_simpos.held_templates()]
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held):
    """this session's login.com: the spec item after the second column's
    last (OURS place)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m):
    """INSTALL on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    import windev
    windev.device(m).fallback = True
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for pkg in rep['packages']:
        m.lib.packages.setdefault(pkg, dict(file=None, attrs={}, classes=[]))
    for t in ts:
        if t.id in m.lib.templates:
            continue
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    # INSTALL 2.1 (3): the files copied by FTP "/jis".  46 of the 55 hold
    # a form feed (a page break, MEASURED); the placed text has none, the
    # line kept (OURS: there is no two-byte JIS code for it, espc.jis_code,
    # and the file reader takes only a tab as a control code, F6-20)
    for n in sorted(archive()):
        if n.startswith(SRC_DIR) and not n.endswith('/'):
            txtstrct.put_file(m, HOME, n[len(SRC_DIR):], text(n).replace('\x0c', ''))
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    install_models(m)


# ---------------------------------------------------------------- models
# Each kept in this driver (OURS, as psi/kwic_esp.py's): the shared
# stand-ins are inherited by the pimmcsp classes and other apps' pins, and
# the file-system stand-ins belong to another session (the brief).

def directory_make4(m):
    """:make(#directory, ^Directory, Pathname, ^FullPathname).  PRINTED
    interface: TR-524 PDF p36 (folio 35) Table 3, `:make/c` of class
    directory.  HELD USAGE: cil INSTALL.esp check_spec_dir/0 and its seven
    siblings (`:retrieve(#directory, _, ">sys>spec", _), !` else
    `:make(#directory, _, ">sys>spec", _)`), and ms_cdn.esp's coordinator
    the same: the argument places as retrieve/4's (kl0
    directory_retrieve).  INFERENCE: makes the last directory of Pathname
    under the existing directory the rest names, FullPathname its full
    name (a missing parent is refused, loud: OURS); body OURS, as
    kwic_esp.directory_make (make/3)."""
    import kl0 as K
    import simpos_fs
    p = K.deref(m.x[1])
    if not isinstance(p, K.Str):
        raise K.Refusal('simpos', 'directory make/4 on %r' % (p,))
    t = simpos_fs.text_of(p.codes())
    cut = max(t.rfind('>'), t.rfind(':'))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    parent = m.fs_lookup(root, (t[:cut] if t[cut] == '>' else t[:cut + 1]) or '>', 0) if cut > 0 else root
    if not isinstance(parent, K.Instance) or parent.cid != 'simpos##directory':
        raise K.Refusal('simpos', 'directory make/4: no directory %r' % t[:cut + 1])
    name = t[cut + 1:]
    if m.fs_walk(parent, name) is not None:
        return m.fail()
    full = simpos_fs.text_of(K.deref(m.get_slot(parent, 'full_name')).codes())
    d = K.new_instance(m.lib, 'simpos##directory', m)
    m.set_slot(d, 'name', K.Str(name))
    m.set_slot(d, 'full_name', K.Str(full + '>' + name))
    m.set_slot(d, 'entries', K.NIL)
    m.set_slot(d, 'parent', parent)
    m.set_slot(parent, 'entries', K.Cons(K.Vec([K.Str(name), d]), m.get_slot(parent, 'entries')))
    ok = m.unify(m.x[0], d) and m.unify(m.x[2], K.Str(full + '>' + name))
    return m.proceed() if ok else m.fail()


def directory_names(m, d, pattern):
    """the names in directory D (an instance) that match PATTERN (`*`
    any run), each once, in name order"""
    import fnmatch
    import kl0 as K
    seen = set()
    t = K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        name = K.deref(K.deref(t.args[0]).args[0]).text
        if fnmatch.fnmatchcase(name, pattern):
            seen.add(name)
        t = K.deref(t.args[1])
    return sorted(seen)


def directory_list(m, n):
    """:directory(#directory, Pattern, _, _, ^Names) and :directory(Dir,
    Pattern, _, _, ^Names); the /6 form adds ^ParentPathname.
    HELD USAGE: cil ms_mdm.esp:990 (`">sys>spec>capsule>"+C+">*.int"`, each
    element then `:ident(#name, Content, Ident)`), :1079 (`">sys>spec>
    capsule>*"`, each element entered as an atom), :1384 (a directory
    instance and `"*.key"`); ds_edt.esp:854 (/6, each element `{File_name,
    Full}` made with the parent's pathname).  INFERENCE: Names is the list
    of the entry names (strings) matching the pattern's last part, in name
    order, each once (a file's versions one name); the second and third
    arguments are not bound (their meaning UNKNOWN); a directory that is
    not there fails (INFERENCE from ms_mdm.esp get_capsule/3, :985-994,
    whose second clause sets a capsule up from its directory, and
    make_capsule/3, :961-972, which makes the capsule's package and
    directory only when get_capsule/3 fails: before, [] here, so a new
    capsule's package was never made, OBSERVED 2026-12-15 for dcg).  Body
    OURS, as apps_simpos retrieve_with_wildcard/4."""
    import kl0 as K
    import simpos_fs
    recv = K.deref(m.x[n - 1])
    pat = K.deref(m.x[0])
    if not isinstance(pat, K.Str):
        raise K.Refusal('simpos', 'directory directory/%d on %r' % (n, pat))
    t = simpos_fs.text_of(pat.codes())
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    if isinstance(recv, K.Instance):
        d, npart = recv, t
    else:
        cut = max(t.rfind('>'), t.rfind(':'))
        dpart, npart = t[:cut + 1], t[cut + 1:]
        d = m.fs_lookup(root, dpart.rstrip('>') if dpart.endswith('>') and len(dpart) > 1 else dpart, 0)
    if not isinstance(d, K.Instance) or d.cid != 'simpos##directory':
        return m.fail()
    else:
        names = directory_names(m, d, npart)
        full = simpos_fs.text_of(K.deref(m.get_slot(d, 'full_name')).codes())
    out = K.NIL
    for name in reversed(names):
        out = K.Cons(K.Str(name), out)
    if not m.unify(m.x[3], out):
        return m.fail()
    if n == 6 and not m.unify(m.x[4], K.Str(full)):
        return m.fail()
    return m.proceed()


def directory_remove4(m):
    """:remove(#directory, ^File, Pathname, _).  HELD USAGE: cil
    ms_mdm.esp:1793-1798 create_standard_output_file/2 (`:remove(#directory,
    Deleted_file, Pathname, _), !, :dispose(Deleted_file)`, else the file
    is made new), :2310-2313 and four more sites, each with a clause or an
    `; true` for a file not there.  INFERENCE: the file named (its latest
    version, as retrieve/4 finds it) is taken out of its directory and
    given as File; a name not there fails; the fourth argument is not bound
    (UNKNOWN).  Body OURS."""
    import kl0 as K
    import simpos_fs
    p = K.deref(m.x[1])
    if not isinstance(p, K.Str):
        raise K.Refusal('simpos', 'directory remove/4 on %r' % (p,))
    t = simpos_fs.text_of(p.codes())
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    f = m.fs_lookup(root, t, 0)
    if not isinstance(f, K.Instance) or f.cid == 'simpos##directory':
        return m.fail()
    parent = K.deref(m.get_slot(f, 'directory'))
    if not isinstance(parent, K.Instance):
        raise K.Refusal('simpos', 'directory remove/4: no parent directory of %r' % t)
    keep, e = [], K.deref(m.get_slot(parent, 'entries'))
    while isinstance(e, K.Cons):
        x = K.deref(e.args[0])
        if K.deref(x.args[1]) is not f:
            keep.append(x)
        e = K.deref(e.args[1])
    lst = K.NIL
    for x in reversed(keep):
        lst = K.Cons(x, lst)
    m.set_slot(parent, 'entries', lst)
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


MODELS = {
    ('simpos##directory', 'class', 'make', 4): directory_make4,
    ('simpos##directory', 'class', 'remove', 4): directory_remove4,
    ('simpos##directory', 'class', 'directory', 5): lambda m: directory_list(m, 5),
    ('simpos##directory', 'instance', 'directory', 5): lambda m: directory_list(m, 5),
    ('simpos##directory', 'class', 'directory', 6): lambda m: directory_list(m, 6),
}


# code_conversion_utility (census row CLS-code_conversion_utility; no held
# body or interface list).  HELD USAGE: cil ms_idx.esp put_string/3
# (:1264-1267) `:string_to_vector(#code_conversion_utility, String, V)`,
# then heap_vector(V, Size) and set_subvector into a record; get_key_string/
# 4 (:1192-1196) takes a subvector of max_key_size words (the key file's
# max_key characters, (K+1)/2 words, :496-499) and `:vector_to_string(
# #code_conversion_utility, V, String)`.  INFERENCE from that: a string's
# 16-bit character codes packed two to a 32-bit word, the first in the
# high half, an odd last code with 0 below it; back, the codes up to the
# first 0 (put_string_with_space/4 pads with a zero vector, :1270-1276).
# Body OURS (cc_string_to_vector, cc_vector_to_string)
#
# initiation_table (census row CLS-initiation_table; no held body or
# interface list).  HELD USAGE: cil ms_cdn.esp coordinator_state
# create_table/1 (:396-417) `:create(#initiation_table, T)`, `:put_all(T,
# [message_boy_width(400), ...])`, state_setting/2 `:put_at(T, Value,
# Key)` for each {Key, Value} read from me:coordinator.init; get_menu/2
# `:get_all(T, States)`, each State `{Key, Value}` (:446-456); every SPEC
# tool's state the same way (`:get_at(State_table, Value, Key)` 77 sites,
# `:put_at` 48, `:put_all` 9, MEASURED).  INFERENCE from that: a table of
# Key -> Value; put_at/3 replaces a key's value or adds the key at the
# end; put_all/2 puts each Key(Value) term; get_at/3 fails on a key not
# there; get_all/2 the {Key, Value} pairs in the order the keys were first
# put.  Body OURS (below, in ESP)
#
# with_key_select (census row CLS-with_key_select; window.md §2: a nature
# with a read/2 demon, "keyboard selection", INFERENCE there).  HELD USAGE:
# cil ms_utl.esp selector_menu (:498-507, natures as_superior, with_label,
# with_border, with_key_select, as_mouse_input, with_icon,
# reshape_notifier, inferior_window) is read with `:read(Selector, Code)`
# (ms_cdn.esp exec/2, ms_utl.esp read_code/2), its command and object menus
# made with the nature with_superior_input_buffer (create_command_menu/2,
# create_object_menu/3), so a clicked item reaches the selector's buffer.
# INFERENCE: read/2 the next input's item code from the window's input
# buffer, as the as_input stand-in's read/2 (TM-125 p18 5.6).  For this
# session only (a new stand-in class moves test_csp, kwic_esp.py's note).
# LABEL: INTERPOLATED (as as_input.esp read/2)
# see_buffer/2 (2026-12-27): HELD USAGE es_trc.esp:633-637 control_c/2,
# before every gate, `:see_buffer(Window,Code), :read(Window,Code), Code =
# control#"c"` on the tracer's window: the oldest input's data, left in the
# buffer, failing at once when there is none (as as_input_buffer.esp's,
# gog-esp).  tracer_window names as_input, not as_input_buffer, so SIMPOS's
# as_input most likely had it; kept here for this session only.
# LABEL: INTERPOLATED (selector HELD USAGE; body as as_input_buffer.esp's)
# SIMPOS methods the SPEC environment sends that the shared stand-ins lack,
# written in ESP for this session (OURS bodies) as class methods of
# cil_simpos, `:Name(Class, Receiver, Args...)`; the send to the stand-in
# class is forwarded to them by a model (forward/2, FORWARD).  Each one's
# HELD USAGE and meaning (INFERENCE) is at its entry in FORWARD.
FORWARD_SRC = """class cil_simpos has
:hash_add_contents_with_key(C, I, L) :- add_pairs(L, I);
:window_activate(C, W, How) :- :activate(W);
:list_add_contents(C, L, []) :- !;
:list_add_contents(C, L, [X | Xs]) :- :add(L, X), :list_add_contents(C, L, Xs);
:window_putt3(C, W, T, VI) :- :putt(W, T);
:window_putt4(C, W, T, VI, NVI) :- :putt(W, T), NVI = VI;
local
add_pairs([], _) :- !;
add_pairs([{O, K} | L], I) :- :put_at(I, O, K), add_pairs(L, I);
end.
"""
# {(class, kind, selector, arity): (cil_simpos method, why)}
FORWARD = {
    ('simpos##monogyny_hash_index', 'instance', 'add_contents_with_key', 2):
        ('hash_add_contents_with_key',
         'HELD USAGE cil ms_mdm.esp module_info (the compiled module\'s tables, '
         '`:add_contents_with_key(Index, Key_assign_list)`); INFERENCE: each {Object, Key} put, '
         'as put_contents_with_key/2 without the clear'),
    ('simpos##pmacs_window', 'instance', 'activate', 2):
        ('window_activate',
         'HELD USAGE cil ms_msm.esp message_boy create_window/2 (:503-516), `:activate(Window, mouse)` on '
         'the SPEC message window; INFERENCE: the window activated as activate/1, the second argument '
         '(mouse) how it is selected, not modelled'),
    ('simpos##pmacs_window', 'instance', 'putt', 3):
        ('window_putt3',
         'HELD USAGE cil ms_msm.esp message_boy putt/3 (:546-560), `:putt(Window, Term, VI)` with the '
         'variable-name table VI of the reader (gett/4); INFERENCE: Term written with those names.  OURS: '
         'written as putt/2 writes it (variables A, B, ...), the table not used'),
    ('simpos##list', 'instance', 'add_contents', 2):
        ('list_add_contents',
         'HELD USAGE cil ms_mdm.esp :2366 and :2401, `:add_contents(Use_pool, Use_list)` on a list '
         'made with :create(#list, Pool), the modules a module uses or is with; INFERENCE: each element '
         'added at the end, in order (as add/2, psi/standin/list.esp)'),
    ('simpos##pmacs_window', 'instance', 'putt', 4):
        ('window_putt4', 'as putt/3, the table passed on unchanged (OURS)'),
}


def forward(method, n):
    """a model sending the call (args, receiver last) on as cil_simpos's
    `:method(Class, Receiver, Args...)`"""
    def model(m):
        import kl0 as K
        regs = [m.x[n - 1]] + [m.x[i] for i in range(n - 1)]
        for i, a in enumerate(regs):
            m.x[i] = a
        c = K.ClassRef('simpos##cil_simpos')
        m.x[n] = c
        return m.dispatch(c, method, n + 1)
    return model


# builtin (SIMPOS's class of the built-in predicates; not printed or held;
# census class rows name it for cil).  HELD USAGE: cil ds_bep.esp
# check_kl0/2 (:457-471): the SPEC back end refuses a clause that calls a
# KL0 built-in directly, `:is_builtin(#builtin, X)` from the package
# spec_ds (environment simpos, INSTALL.esp make_package/1), error
# kl0_predicate; cil_esp.esp:400 `:is_builtin(#simpos##builtin, Predicate,
# Arity)`.  INFERENCE: is_builtin/2 succeeds for a goal whose name and
# arity is a built-in espc compiles (espc.BUILTINS, LEVEL_CUTS,
# ARITH_BUILTINS, COMPARE_BUILTINS: the built-ins with an opcode), /3 the
# same for a name and arity.  Body OURS (Python, builtin_is_builtin)
# hash_set (SIMPOS's set class; not printed or held).  HELD USAGE: cil
# cil_esp.esp put_slot/2, put_nature/2 (:326-346), `:create(#hash_set, S),
# :add(S, X)`, and add_attribute/2, add_nature/2 (:350-370) `:get_contents
# (S, List)`: the slots and natures a CIL class collects.  INFERENCE: a set
# (an element added twice is there once, compared with ==); the order of
# get_contents/2 UNKNOWN, OURS the order added.  Body OURS
# as_menu_input (2026-12-16): spec_ms##confirm_menu (ms_cfm.esp, natures
# labeled_sash, as_menu, as_single_select, as_menu_input, as_mouse_input,
# ...) is read with `:read(Menu, Answer)` (confirm_manager get_answer/3)
# and the item's id comes back (yes/no).  For this session only, as KWIC's
# (psi/kwic_esp.py SIMPOS_SRC, reasons there: a shared stand-in class moves
# test_csp): read/2 as the standard_menu stand-in's (TM-125 p18 5.6).
# LABEL: INTERPOLATED (as standard_menu.esp read/2)
# An on/off menu (spec_es##tracer_gate_menu, es_trc.esp:1877-1888, natures
# as_on_off_menu and as_menu_input) is read by as_on_off_menu's read/2 alone:
# inherited primaries are alternatives (TM-388 p.43), and the held gate
# reader fails back into them (:1612-1616 read_and_set/1, `repeat, :read(
# Gate!menu,Code), do_code(Code,Gate), Code = exit(on)`), so this read/2
# would take every second click, without its status (2026-12-27; evidence
# for gog_esp's owner decision 8, kl0.COMMIT_PRIMARIES).  The guard OURS
SIMPOS_SRC = """class as_menu_input has
instance
:read(W, _) :- :slot(W, on_off), !, fail;
:read(W, Code) :- :get(W!buffer, {_, Code, _, _, _});
end.
class code_conversion_utility has
end.
class builtin has
:is_builtin(C, X);
:is_builtin(C, P, A);
end.
class cil_catalogue has
:catalogued(C, L);
:call_method(C, Obj, Method, Args);
end.
class with_key_select has
instance
:read(W, Code) :- :input_buffer(W, B), !, :get(B, {_, Code, _, _, _});
:see_buffer(W, Code) :- :try_to_see(W!buffer, {_, Code, _, _, _});
end.
class initiation_table has
:create(C, T) :- :new(C, T);
instance
attribute pairs := [];
:put_at(T, V, K) :- melt(T!pairs, Ps), put(Ps, K, V, L), freeze(L, F), T!pairs := F;
:get_at(T, V, K) :- melt(T!pairs, Ps), get(Ps, K, V);
:get_all(T, Ps) :- melt(T!pairs, Ps);
:put_all(T, []) :- !;
:put_all(T, [X | L]) :- vector_element(X, 0, K), vector_element(X, 1, V), :put_at(T, V, K), :put_all(T, L);
local
put([], K, V, [{K, V}]) :- !;
put([{K1, _} | L], K, V, [{K, V} | L]) :- K1 == K, !;
put([P | L], K, V, [P | L1]) :- put(L, K, V, L1);
get([{K1, V1} | _], K, V) :- K1 == K, !, V = V1;
get([_ | L], K, V) :- get(L, K, V);
end.
class character has
:to_uppercase(C, X, Y);
end.
class hash_set has
:create(C, S) :- :new(C, S);
instance
attribute members := [];
:add(S, X) :- melt(S!members, Ms), in(Ms, X), !;
:add(S, X) :- melt(S!members, Ms), freeze([X | Ms], F), S!members := F;
:get_contents(S, L) :- melt(S!members, Ms), reverse(Ms, [], L);
local
in([Y | _], X) :- Y == X, !;
in([_ | L], X) :- in(L, X);
reverse([], L, L) :- !;
reverse([X | L], A, R) :- reverse(L, [X | A], R);
end.
""" + FORWARD_SRC


def cc_string_to_vector(m):
    import kl0 as K
    s = K.deref(m.x[0])
    if not isinstance(s, K.Str):
        raise K.Refusal('simpos', 'code_conversion_utility string_to_vector/3 on %r' % (s,))
    c = list(s.codes()) + ([0] if len(s.codes()) % 2 else [])
    v = K.Vec([(c[i] << 16) | c[i + 1] for i in range(0, len(c), 2)], heap=True)
    return m.proceed() if m.unify(m.x[1], v) else m.fail()


def cc_vector_to_string(m):
    import kl0 as K
    v = K.deref(m.x[0])
    if not isinstance(v, K.Vec):
        raise K.Refusal('simpos', 'code_conversion_utility vector_to_string/3 on %r' % (v,))
    codes = []
    for w in v.args:
        w = K.deref(w)
        if not isinstance(w, int):
            raise K.Refusal('simpos', 'code_conversion_utility vector_to_string/3: element %r' % (w,))
        codes += [(w >> 16) & 0xffff, w & 0xffff]
    if 0 in codes:
        codes = codes[:codes.index(0)]
    s = K.Str('')
    s.set_codes(codes)
    return m.proceed() if m.unify(m.x[1], s) else m.fail()


def library_write_class_template(m):
    """:write_class_template(#library, Class_id).  HELD USAGE: cil
    ms_mdm.esp:1951-1954 save(class(Module_id), _), the module's class
    saved with the module (Class_id the term Capsule##Module, mid_to_cid/2).
    INTERPOLATED: the class's template file written, as the class
    descriptor's write_class_template/1 (psi/tools_simpos.py, its label).
    OURS: every class here was catalogued before login (no text kept), so
    a loaded class succeeds and nothing is written; one not loaded is
    refused, loud"""
    import kl0 as K
    name = K.class_atom_name(m.x[0])
    if name is None or m.lib_class_named(name) is None:
        raise K.Refusal('simpos', 'library write_class_template/2 on %r' % (K.deref(m.x[0]),))
    return m.proceed()


def process_context(m):
    """:context(Process, ^Context).  HELD USAGE: cil INSTALL.esp
    initiate/0 (`:self(#process, Me), :context(Me, Context),
    :set_area_limit_execution(Context, free, free, free, free, _, _)`, the
    install's limit check turned off).  INFERENCE: the process's context,
    the slot `context` the process stand-in fills at create (process.esp
    :66-76, PRINTED there).  Body OURS"""
    import kl0 as K
    p = K.deref(m.x[1])
    if not isinstance(p, K.Instance):
        raise K.Refusal('simpos', 'process context/2 on %r' % (p,))
    return m.proceed() if m.unify(m.x[0], m.get_slot(p, 'context')) else m.fail()


# binary_file open/4, new_buffer/3, read/1, get_data/2: the SPEC module
# manager reads a source file into an editor text buffer (HELD USAGE: cil
# ms_mdm.esp make_text_buffer/3, :1661-1668: `:open(#binary_file, File,
# Pathname, shared), :size(File, Size), :new_buffer(File, Size/2, 16),
# :read(File), :get_data(File, String), :close(File)`, String then
# inserted in the buffer).  INTERPOLATED, as the CSP loader's open/5,
# new_buffer/3, read/1, get_data/2 (psi/csp_machine.py, its labels; there
# 8-bit, here 16-bit, the width given): open/4 is the file the path names
# in the mounted tree (the tree's binary_file itself, OURS), failing for a
# path with no file; new_buffer/3 a buffer of N elements of the width;
# read/1 the file's first N codes into it; get_data/2 a new string of them.
# Bodies OURS.  Kept in the driver (the file stand-ins are another
# session's)
def _bin(m, reg, what):
    import kl0 as K
    f = K.deref(m.x[reg])
    if not isinstance(f, K.Instance) or f.cid != 'simpos##binary_file':
        raise K.Refusal('simpos', 'binary_file %s on %r' % (what, f))
    if not hasattr(m, 'cil_buffers'):
        m.cil_buffers = {}
    return f, m.cil_buffers.setdefault(f.serial, {})


def binary_open4(m):
    import kl0 as K
    import simpos_fs
    p = K.deref(m.x[1])
    if not isinstance(p, K.Str):
        raise K.Refusal('simpos', 'binary_file open/4 on %r' % (p,))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    f = m.fs_lookup(root, simpos_fs.text_of(p.codes()), 0)
    if not isinstance(f, K.Instance) or f.cid != 'simpos##binary_file':
        return m.fail()
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


def binary_new_buffer3(m):
    import kl0 as K
    f, b = _bin(m, 2, 'new_buffer/3')
    n, w = K.deref(m.x[0]), K.deref(m.x[1])
    if w != 16 or not isinstance(n, int) or n < 0:
        raise K.Refusal('simpos', 'binary_file new_buffer/3 with %r, %r: only width 16 is used here' % (n, w))
    b['n'], b['data'] = n, None
    return m.proceed()


def binary_read1(m):
    import kl0 as K
    f, b = _bin(m, 0, 'read/1')
    if 'n' not in b:
        raise K.Refusal('simpos', 'binary_file read/1 before new_buffer/3')
    b['data'] = list(K.deref(m.get_slot(f, 'contents')).codes())[:b['n']]
    return m.proceed()


def binary_get_data2(m):
    import kl0 as K
    f, b = _bin(m, 1, 'get_data/2')
    if b.get('data') is None:
        raise K.Refusal('simpos', 'binary_file get_data/2 before read/1')
    s = K.Str('')
    s.set_codes(b['data'])
    return m.proceed() if m.unify(m.x[0], s) else m.fail()


# editor_text_buffer reset_modify_flag/1, set_file_name/2, get_file_name/2,
# assign/1, resign/1: the same make_text_buffer/3 (ms_mdm.esp:1669-1677,
# HELD USAGE: `:create(#editor_text_buffer, B, _, Size/2), :assign(B),
# :insert_string(B, String), :reset_modify_flag(B), :set_file_name(B,
# Pathname), :resign(B)`) and search_buffer/3 (:1651-1658,
# `:get_file_name(Buffer, Name)` compared with a pathname).  INTERPOLATED
# (selectors HELD USAGE; the buffer's file name and modified flag are
# Pmacs's, docs/simpos/subsystems/pmacs.md): reset_modify_flag/1 clears
# the stand-in's slot `modified`; set_file_name/2 and get_file_name/2 the
# stand-in's slot `path` (the pathname the buffer is saved to, its own
# comment); assign/1 and resign/1, the buffer taken by and given up by the
# process (INFERENCE from the names and their order), succeed.  Bodies
# OURS, kept in the driver (the stand-in is shared with Pmacs)
def buffer_slot_set(slot, value_reg):
    def model(m):
        import kl0 as K
        b = K.deref(m.x[value_reg + 1 if value_reg is not None else 0])
        m.set_slot(b, slot, 0 if value_reg is None else K.deref(m.x[value_reg]))
        return m.proceed()
    return model


def window_alive(m):
    """:alive(Window) (HELD USAGE cil ms_cfm.esp get_menu/2: the confirm
    manager makes its menu again unless the one kept is alive): INFERENCE,
    the window is not killed (basic_window's slot killed, OURS)"""
    import kl0 as K
    w = K.deref(m.x[0])
    try:
        killed = K.deref(m.get_slot(w, 'killed'))
    except Exception:
        return m.fail()
    return m.proceed() if killed == 0 else m.fail()


def show_once(m):
    """:show(Window) on the tracer's goal window (es_trc.esp
    tracer_goal_window; CIL, 2026-12-18): its combined method has two
    primaries, both OURS stand-ins (psi/standin/pmacs_window.esp, through
    with_pmacs_window, and basic_window.esp, through inferior_window), and
    a combined method ORs its primaries (TM-388 §3.4, PRINTED), so the
    second was left as an alternative.  The held tracer's exit
    (es_trc.esp:145-162, command_loop/1: `:yes(...), !, fail` in a
    disjunction, then the clause `command_loop(_) :- !;` and goal/1's
    `:kill(Tracer!tracer_window)`) fails back past get_tracer_command/2's
    :show and lands on that alternative, which shows the window again and
    reads the next command.  INFERENCE: SIMPOS's show/1 is one method, so
    the held loop finds no alternative there; modelled as the combination
    with its first primary only (the one that ran forward), for this
    session.  OURS"""
    import copy
    import kl0 as K
    cid = K.deref(m.x[0]).cid
    co = m.lib.build(cid)
    meth = copy.copy(m.lib.send(co, 'instance', 'show', 1))
    meth.primaries = meth.primaries[:1]
    return m.run_combined(co, meth, None)


def buffer_size(m):
    """size/2 (ds_fep.esp open_source_file/3 :891-893, `:size(Buffer, N),
    :see_position(Buffer, 0, N, String)`, the whole text): the stand-in's
    slot `length`, the codes in the buffer (INFERENCE)"""
    import kl0 as K
    return m.proceed() if m.unify(m.x[0], K.deref(m.get_slot(K.deref(m.x[1]), 'length'))) else m.fail()


def buffer_file_name(m):
    import kl0 as K
    b = K.deref(m.x[1])
    p = K.deref(m.get_slot(b, 'path'))
    if p == 0:
        # no name set: the file the buffer visits, else the atom nil (HELD
        # form, the SPEC editor's ds_edt.esp:750-753 get_compile_file_name(
        # nil, ...); it failed until 2026-12-27)
        f = K.deref(m.get_slot(b, 'file'))
        p = K.deref(m.get_slot(f, 'full_name')) if isinstance(f, K.Instance) else K.Atom('nil')
    return m.proceed() if m.unify(m.x[0], p) else m.fail()


MODELS[('simpos##editor_text_buffer', 'instance', 'reset_modify_flag', 1)] = buffer_slot_set('modified', None)
MODELS[('simpos##editor_text_buffer', 'instance', 'set_file_name', 2)] = buffer_slot_set('path', 0)
MODELS[('simpos##editor_text_buffer', 'instance', 'get_file_name', 2)] = buffer_file_name
MODELS[('simpos##editor_text_buffer', 'instance', 'assign', 1)] = lambda m: m.proceed()
MODELS[('simpos##editor_text_buffer', 'instance', 'size', 2)] = buffer_size
MODELS[('simpos##editor_text_buffer', 'instance', 'resign', 1)] = lambda m: m.proceed()
MODELS[('simpos##binary_file', 'class', 'open', 4)] = binary_open4
MODELS[('simpos##binary_file', 'instance', 'new_buffer', 3)] = binary_new_buffer3
MODELS[('simpos##binary_file', 'instance', 'read', 1)] = binary_read1
MODELS[('simpos##binary_file', 'instance', 'get_data', 2)] = binary_get_data2


# search_table copy/2 and set/2, and the text buffer's lexer methods: the
# SPEC front end's position parser, which finds where every clause and
# goal of a source file starts and ends (HELD: cil ds_fep.esp
# position_parser, :1688-1960; it is run on each file the compiler reads,
# parse/3, and on an error, set_error_position/3).
#   make_search_table/1 (:1710-1725): a table made, copied, given the
#   stopper characters `)` `:` `.` (heads) and `)` `,` `;` `.` (goals) with
#   set/2, read with get_table/3.  INFERENCE: set/2 adds a character to
#   the table's stoppers, copy/2 makes a new table holding what the first
#   holds.  The stand-in's table (psi/standin/search_table.esp) has no
#   slots; the characters are kept here by the instance (OURS).
#   lex/7 and its callers (:1833-1958) send, on the buffer: see/2 (the code
#   at the point), see/3 (the next N codes as a string), see_position/3
#   (the code at a position), move/2 (the point moved by N),
#   move_to_nonblank/1, move_to_backward_nonblank/3 (set_end/2: "backward
#   seach pointer is plus one"), search_with_kakko/5 (from a position to
#   the first stopper of the table outside brackets, "kakko").  The
#   selectors and arguments are HELD USAGE; the meanings INFERENCE from the
#   names and the callers; failing at the ends of the text OURS (the
#   parser ends a file when a token is not found, program/6's last clause).
#   Bodies OURS, kept in the driver (the buffer stand-in is shared).
def _tables(m):
    if not hasattr(m, 'cil_tables'):
        m.cil_tables = {}
    return m.cil_tables


def search_table_copy(m):
    import kl0 as K
    src = K.deref(m.x[1])
    t = K.new_instance(m.lib, 'simpos##search_table', m)
    _tables(m)[id(t)] = set(_tables(m).get(id(src), ()))
    return m.proceed() if m.unify(m.x[0], t) else m.fail()


def search_table_set(m):
    import kl0 as K
    c = K.deref(m.x[0])
    if not isinstance(c, int):
        raise K.Refusal('simpos', 'search_table set/2 with %r' % (c,))
    _tables(m).setdefault(id(K.deref(m.x[1])), set()).add(c)
    return m.proceed()


def _buffer(m, reg):
    """the buffer in register REG, its codes and its point"""
    import kl0 as K
    b = K.deref(m.x[reg])
    buf = K.deref(m.get_slot(b, 'buf'))
    if isinstance(buf, K.Str):
        c = buf.codes()
        codes = list(c[:m.get_slot(b, 'gap')]) + list(c[m.get_slot(b, 'gap_end'):])
    else:
        codes, t = [], K.deref(m.get_slot(b, 'text'))
        while isinstance(t, K.Cons):
            codes.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
    return b, codes, K.deref(m.get_slot(b, 'point'))


def _blank(c):
    import espc
    return c in (9, 0x20, espc.jis_code(' '))


def buffer_see2(m):
    b, codes, p = _buffer(m, 1)
    if p >= len(codes):
        return m.fail()
    return m.proceed() if m.unify(m.x[0], codes[p]) else m.fail()


def buffer_see3(m):
    import kl0 as K
    b, codes, p = _buffer(m, 2)
    n = K.deref(m.x[0])
    s = K.Str('')
    s.set_codes(codes[p:p + n])
    return m.proceed() if m.unify(m.x[1], s) else m.fail()


def buffer_see_position3(m):
    import kl0 as K
    b, codes, _ = _buffer(m, 2)
    q = K.deref(m.x[0])
    if not 0 <= q < len(codes):
        return m.fail()
    return m.proceed() if m.unify(m.x[1], codes[q]) else m.fail()


def buffer_move2(m):
    import kl0 as K
    b, codes, p = _buffer(m, 1)
    q = p + K.deref(m.x[0])
    if not 0 <= q <= len(codes):
        return m.fail()
    m.set_slot(b, 'point', q)
    return m.proceed()


def buffer_move_to_nonblank1(m):
    b, codes, p = _buffer(m, 0)
    while p < len(codes) and _blank(codes[p]):
        p += 1
    m.set_slot(b, 'point', p)
    return m.proceed()


def buffer_backward_nonblank3(m):
    import kl0 as K
    b, codes, _ = _buffer(m, 2)
    q = K.deref(m.x[0])
    while q > 0 and (_blank(codes[q - 1]) or codes[q - 1] == 10):
        q -= 1
    return m.proceed() if m.unify(m.x[1], q) else m.fail()


def buffer_search_with_kakko5(m):
    """from P1 to the first code of the table's stoppers at bracket depth
    0, outside "..." and '...' (INFERENCE: kakko, brackets; the quotes
    OURS); fails if there is none"""
    import kl0 as K
    import espc
    b, codes, _ = _buffer(m, 4)
    p, t = K.deref(m.x[0]), K.deref(m.x[1])
    stops = _tables(m).get(id(t), set())
    opens = {espc.jis_code(c): espc.jis_code(d) for c, d in ('()', '[]', '{}')}
    quotes = {espc.jis_code('"'), espc.jis_code("'")}
    want, quote = [], None
    while p < len(codes):
        c = codes[p]
        if quote is not None:
            quote = None if c == quote else quote
        elif c in quotes:
            quote = c
        elif not want and c in stops:
            return m.proceed() if m.unify(m.x[3], p) else m.fail()
        elif c in opens:
            want.append(opens[c])
        elif want and c == want[-1]:
            want.pop()
        p += 1
    return m.fail()


for _sel, _n, _fn in (('copy', 2, search_table_copy), ('set', 2, search_table_set)):
    MODELS[('simpos##search_table', 'instance', _sel, _n)] = _fn
for _sel, _n, _fn in (('see', 2, buffer_see2), ('see', 3, buffer_see3),
                      ('see_position', 3, buffer_see_position3), ('move', 2, buffer_move2),
                      ('move_to_nonblank', 1, buffer_move_to_nonblank1),
                      ('move_to_backward_nonblank', 3, buffer_backward_nonblank3),
                      ('search_with_kakko', 5, buffer_search_with_kakko5)):
    MODELS[('simpos##editor_text_buffer', 'instance', _sel, _n)] = _fn


def catalogued(m):
    """cil_catalogue catalogued/2 (OURS, the INSTALL.esp catalog/2
    rewrite): every class of the packages of the files in the list counted
    as loaded (m.loaded_ids, librarian_simpos check_class_id/3)"""
    import kl0 as K
    import simpos_fs
    t = K.deref(m.x[0])
    if not hasattr(m, 'loaded_ids'):
        m.loaded_ids = set()
    while isinstance(t, K.Cons):
        path = simpos_fs.text_of(K.deref(t.args[0]).codes())
        member = SRC_DIR + path.rsplit('>', 1)[-1]
        for pkg, _ in parts(member):
            m.loaded_ids.update(i for i, x in m.lib.templates.items() if getattr(x, 'package', None) == pkg)
        t = K.deref(t.args[1])
    return m.proceed()


MODELS[('simpos##cil_catalogue', 'class', 'catalogued', 2)] = catalogued


def call_method4(m):
    """cil_catalogue call_method/4 (OURS, REWRITES cil_kl0.esp): the method
    Method of Obj with the arguments of the vector Args, by the dynamic call
    (kl0 Machine.refute; TM-388 p.46).  `:m(Obj)` has the vector {}
    (cil_esp.esp:215-219), which comes here as the atom {}"""
    import kl0 as K
    obj, meth, args = m.x[0], m.x[1], K.deref(m.x[2])
    if isinstance(args, K.Atom) and args.name == '{}':
        args = K.Vec([])
    m.x[0], m.x[1], m.x[2] = meth, args, obj
    return m.refute()


MODELS[('simpos##cil_catalogue', 'class', 'call_method', 4)] = call_method4


# standard_io_buffer create/3 with a string: a buffer holding that text,
# read from its start.  HELD USAGE: cil ds_fep.esp open_source_file/3
# (:889-894) reads the source file's whole text from its editor buffer
# (`:see_position(Buffer, 0, Buffer_size, Buffer_string)`) and makes
# `:create(#standard_io_buffer, Buffer_string, File)`, then reads clauses
# from File with gett/4 (get_clause/2, :961-971).  The stand-in's create/3
# (psi/standin/standard_io_buffer.esp) takes kl1graph's Size there and
# makes an empty buffer, so the SPEC compiler read no clause and compiled
# no module (OBSERVED 2026-12-15: back_end/2 given [] for every .spec
# file).  INFERENCE: the second argument is the buffer's text when it is a
# string.  Body OURS, kept in the driver (the stand-in is shared); any
# other argument keeps the stand-in's empty buffer
def io_buffer_create3(m):
    import kl0 as K
    s = K.deref(m.x[0])
    b = K.new_instance(m.lib, 'simpos##standard_io_buffer', m)
    if isinstance(s, K.Str):
        # the text as the buffer's reader takes it (psi/mendels_simpos.py
        # gett/4): line ends 0x000a and tabs as '\n' and '\t' (Str.text
        # writes a control code as its <xxxx> token), the rest as Str.text
        v = K.Str('')
        v.text = ''.join('\n' if c == 10 else '\t' if c == 9 else K._letter(c) for c in s.codes())
        m.set_slot(b, 'text', v)
    else:
        m.set_slot(b, 'text', K.Str(''))
    m.set_slot(b, 'position', 0)
    return m.proceed() if m.unify(m.x[1], b) else m.fail()


MODELS[('simpos##standard_io_buffer', 'class', 'create', 3)] = io_buffer_create3


def _builtin_names():
    import espc
    out = set(espc.BUILTINS) | set(espc.ARITH_BUILTINS) | set(espc.COMPARE_BUILTINS)
    return out | {(n, 1) for n in espc.LEVEL_CUTS}


def builtin_is_builtin(m):
    import kl0 as K
    x = K.deref(m.x[0])
    if isinstance(x, K.Atom):
        key = (x.name, 0)
    elif isinstance(x, K.Vec) and x.args and isinstance(K.deref(x.args[0]), K.Atom):
        key = (K.deref(x.args[0]).name, len(x.args) - 1)
    else:
        return m.fail()
    return m.proceed() if key in _builtin_names() else m.fail()


def builtin_is_builtin3(m):
    import kl0 as K
    p, a = K.deref(m.x[0]), K.deref(m.x[1])
    if not isinstance(p, K.Atom) or not isinstance(a, int):
        return m.fail()
    return m.proceed() if (p.name, a) in _builtin_names() else m.fail()


MODELS[('simpos##builtin', 'class', 'is_builtin', 2)] = builtin_is_builtin
MODELS[('simpos##builtin', 'class', 'is_builtin', 3)] = builtin_is_builtin3


def succeed(m):
    """OURS: succeeds and changes nothing (each use: MODELS below)"""
    return m.proceed()


# context set_area_limit_execution/7 (INSTALL.esp initiate/0, above): the
# area limits of an execution (TM-100's limit check, SIMPOS) set free; kl0
# has no area limits, so it succeeds (OURS).  process
# set_library_environment/3 (initiate/0 `:set_library_environment(Me,
# error_mode, off)`, "librarian message hold"): the Librarian's error
# messages off for the process; the stand-in Librarian prints none on a
# catalogue (OURS: succeeds)
MODELS[('simpos##process', 'instance', 'context', 2)] = process_context
MODELS[('simpos##context', 'instance', 'set_area_limit_execution', 7)] = succeed
MODELS[('simpos##process', 'instance', 'set_library_environment', 3)] = succeed
# binary_file dispose/1: a file taken out of its directory (directory
# remove/4) freed (HELD USAGE: cil ms_mdm.esp create_standard_output_file/2,
# :1793-1795, `:remove(#directory, Deleted_file, Pathname, _),
# :dispose(Deleted_file)`, before a position file is written again;
# INFERENCE: its storage released).  OURS: the removed file is no longer in
# the tree; nothing else to do
MODELS[('simpos##binary_file', 'instance', 'dispose', 1)] = succeed
# editor_text_buffer clear_lock/2, clear_lock/1 and pmacs_window
# assign_window/1, resign_window/1: the SPEC message window's lock around
# each write (HELD USAGE: cil ms_msm.esp message_boy lock/2 and unlock/2,
# :663-673, `:clear_lock(Text_buffer, Process), :assign_window(Window)`
# ... `:clear_lock(Text_buffer), :resign_window(Window)`, inside the class
# lock message_resource).  INFERENCE: the buffer and window taken for the
# writing process and given back.  OURS: the session's processes run one
# at a time, so there is nothing to lock: they succeed
def library_make_package(m):
    """library make_package/2 (HELD USAGE: cil ms_mdm.esp make_package/1,
    :974-978, and INSTALL.esp :224-228, `:make_package(#library, Capsule),
    :change_environment_in_package(#library, Capsule, simpos)` when
    check_package/2 fails: each SPEC capsule is an ESP package).
    INFERENCE: an empty package of that name made.  Body OURS: the package
    entered in the machine's library (the librarian's check_package/2 then
    knows it)"""
    import kl0 as K
    p = K.deref(m.x[0])
    if not isinstance(p, K.Atom):
        raise K.Refusal('simpos', 'library make_package/2 on %r' % (p,))
    m.lib.packages.setdefault(p.name, dict(file=None, attrs={}, classes=[]))
    return m.proceed()


MODELS[('simpos##library', 'class', 'make_package', 2)] = library_make_package
# change_environment_in_package/3 (same uses): the package's environment
# set to simpos.  OURS: a package's unqualified class names already fall
# back to simpos's (psi/librarian_simpos.py made/2), so it succeeds
MODELS[('simpos##library', 'class', 'change_environment_in_package', 3)] = succeed


# The workspace's variable information VI.  HELD (cil es_wks.esp:924, the
# whiteboard's get_variable/2): `CVI = {0,b([],V_name,V,[]),b([],V,
# V_name,[])}`, a vector {0, VT, ST} of two two_three_trees, VT from each
# variable's name (a string) to the variable and ST back (es_wks.esp:
# 895-902 send_variable/4 builds the same pair with add_at/5), read with
# get_variable_tree({_,VT,_},VT) (:568) and show_variables/5's
# `:get_contents(#two_three_tree,VT,VL)` [{Str,Value}|R] (:526-534); the
# empty VI is [] (es_utl.esp get_new_info/1).  The workspace reads a goal
# with `:gett(Command_window,Goal,[],CVI)` (:356) and the SIMPOS gett/4 of
# the stand-in (psi/standin/pmacs_window.esp, INFERENCE) gives its table as
# a list [{Name, Var}, ...] (kl1graph's form): in the CIL session the
# workspace command window's gett/4 from [] gives {0, VT, ST} (OURS
# conversion; the 0 kept as the held literal has it, its meaning UNKNOWN)
def vi_term(pairs):
    """{0, VT, ST} of [(name Str, Var)] (two_three_tree's OURS lists)"""
    import kl0 as K
    import two_three_tree as T
    vt = T._term([(T._probe(n)[0], n, v) for n, v in pairs])
    st = T._term([(T._probe(v)[0], v, n) for n, v in pairs])
    return K.Vec([0, vt, st])


def vi_pairs(vi):
    """[(name, Var)] of a VI ([] or {_, VT, _})"""
    import kl0 as K
    import two_three_tree as T
    vi = K.deref(vi)
    if vi == K.NIL:
        return []
    if isinstance(vi, K.Vec) and len(vi.args) == 3:
        return [(k, v) for _s, k, v in T._items(vi.args[1])]
    raise K.Refusal('simpos', 'variable information %r' % (vi,))


def workspace_term_of_line(held):
    def model(m):
        import kl0 as K
        w = K.deref(m.x[0])
        if not (isinstance(w, K.Instance) and w.cid == 'spec_es##workspace_command_window'
                and K.deref(m.x[3]) == K.NIL):
            return held(m)
        vo, v = m.x[4], K.Var()
        m.x[4] = v
        held(m)
        lst = K.deref(v)
        if isinstance(lst, K.Var):          # the line did not read: failed
            return None
        pairs = []
        while isinstance(lst, K.Cons):
            e = K.deref(lst.args[0])
            pairs.append((K.deref(e.args[0]), e.args[1]))
            lst = K.deref(lst.args[1])
        if not m.unify(vo, vi_term(pairs)):
            return m.fail()
        return None
    return model


def merge_variable_tree(m):
    """:merge_variable_tree(#variable_symbolizer, OVI, CVI, ^NVI) (a class
    of SIMPOS's or the SPEC environment's, not held: census row
    CLS-variable_symbolizer).  HELD USAGE es_wks.esp:493-499 exec_goal/4:
    OVI the workspace's top-level variables, CVI the goal's, NVI set as the
    new top-level ones before the goal runs (manual workspace.tex §2.1
    "トップ・レベル変数の保持", the variable menu).  INFERENCE: a name in
    both is one variable (CVI's unified with OVI's: a goal that names a
    top-level variable gets its value); NVI has OVI's names and CVI's new
    ones.  Body OURS"""
    import kl0 as K
    old, cur = vi_pairs(m.x[0]), vi_pairs(m.x[1])
    seen = {n.text if isinstance(n, K.Str) else n: v for n, v in old}
    out = list(old)
    for n, v in cur:
        k = n.text if isinstance(n, K.Str) else n
        if k in seen:
            if not m.unify(seen[k], v):
                return m.fail()
        else:
            seen[k] = v
            out.append((n, v))
    return m.proceed() if m.unify(m.x[2], vi_term(out)) else m.fail()


def process_catch_for_specified_throw(m):
    """:catch_for_specified_throw(Process, Object, Method, Args, Tag).  HELD
    USAGE cil ms_etl.esp:61-73 (the syntax expanders, tag syntax_error) and
    es_wks.esp:426-428 (the workspace goal, tag abort); the stand-in's /6
    form (psi/standin/process.esp) without its Name.  As /6: no throw is
    modelled, the goal :Method(Object, Args...) is run -- by the dynamic
    call itself (kl0 Machine.refute, as tools_simpos process_catch5), not
    by a send of refute/3: the workspace_command class defines its own
    refute/3 (es_wks.esp:1105-1112, a goal interpreted in the workspace's
    environment), and a send of refute/3 reached it (OBSERVED 2026-12-15:
    `environment.` ran as the goal exec_goal_with_abort_situation/3 in the
    spec environment, and the workspace printed 実行が中止されました)"""
    obj, meth, args = m.x[0], m.x[1], m.x[2]
    m.x[0], m.x[1], m.x[2] = meth, args, obj
    return m.refute()


MODELS[('simpos##process', 'instance', 'catch_for_specified_throw', 5)] = process_catch_for_specified_throw


def character_to_uppercase(m):
    """character to_uppercase/3 (SIMPOS's class character; not printed or
    held).  HELD USAGE: cil ms_msm.esp prompt making (:236-246),
    `upper([H|T],[UH|UT],Character) :- :to_uppercase(Character,H,UH),!`,
    else the code kept: the capsule name made the workspace prompt (the
    manual's "CIL>", workspace.tex §ゴールの実行).  INFERENCE: a lower-case
    letter's upper case, and failure for any other code.  Body OURS: the
    JIS letters (0x2361-0x237a -> 0x2341-) and ASCII ones"""
    x = m.x[0]
    import kl0 as K
    x = K.deref(x)
    if isinstance(x, int) and (0x2361 <= x <= 0x237a or 0x61 <= x <= 0x7a):
        return m.proceed() if m.unify(m.x[1], x - 0x20) else m.fail()
    return m.fail()


MODELS[('simpos##character', 'class', 'to_uppercase', 3)] = character_to_uppercase


def process_get_name(m):
    """process get_name/2 (HELD USAGE: cil ms_msm.esp prompt/1, :539-543,
    `:self(#process, User), :get_name(User, Name), :putf(Window, "\\n\\s>",
    [Name])`, the writing process's name before each message).  INFERENCE:
    the process's name, a string.  OURS: the stand-in's processes have no
    name, so every one is "process\""""
    import kl0 as K
    return m.proceed() if m.unify(m.x[0], K.Str('process')) else m.fail()


MODELS[('simpos##process', 'instance', 'get_name', 2)] = process_get_name
for _key in (('simpos##editor_text_buffer', 'instance', 'clear_lock', 2),
             ('simpos##editor_text_buffer', 'instance', 'clear_lock', 1),
             ('simpos##pmacs_window', 'instance', 'assign_window', 1),
             ('simpos##pmacs_window', 'instance', 'resign_window', 1)):
    MODELS[_key] = succeed
MODELS[('simpos##library', 'class', 'write_class_template', 2)] = library_write_class_template
MODELS[('simpos##code_conversion_utility', 'class', 'string_to_vector', 3)] = cc_string_to_vector
MODELS[('simpos##code_conversion_utility', 'class', 'vector_to_string', 3)] = cc_vector_to_string


def macro_constant(K, t):
    """the value of a constant macro term (#"c", key#lf, control#"c",
    pf#N, mouse#B, meta#"c" ...) as espc compiles it, or None"""
    import espc
    t = K.deref(t)
    f = K.deref(t.args[0]) if isinstance(t, K.Vec) and t.args else None
    if not (isinstance(f, K.Atom) and f.name == '#'):
        return None
    args = [K.deref(a) for a in t.args[1:]]
    if len(args) == 1:
        a = args[0]
        if isinstance(a, K.Str) and len(a.codes()) == 1:
            return a.codes()[0]
        return None
    fam, b = args
    if not isinstance(fam, K.Atom):
        return None
    if fam.name == 'string' and isinstance(b, K.Str):
        # string#"..." the 16-bit string itself (espc classify/2, PRINTED
        # program-e.tex); the reader already made the string 16-bit
        return b
    if isinstance(b, K.Atom):
        bt = ('atom', b.name)
    elif isinstance(b, int):
        bt = ('num', str(b))
    elif isinstance(b, K.Str) and len(b.codes()) == 1:
        c = b.codes()[0]
        if c >> 8 not in (0x21, 0x23):
            return None
        ch = K._letter(c)
        if len(ch) != 1:
            return None
        bt = ('str', ch)
    else:
        return None
    try:
        r = espc.key_constant(fam.name, bt)
    except Exception:
        return None
    if r is None:
        return None
    return K.Atom(r[1]) if r[0] == 'atom' else r[1]


def strip_suppressor(t):
    """T with every ``(X) replaced by X (install_models: the library's
    class terms from the SPEC back end)"""
    import kl0 as K
    t = K.deref(t)
    while isinstance(t, K.Vec) and len(t.args) == 2 and K.deref(t.args[0]) == K.Atom('``'):
        t = K.deref(t.args[1])
    if isinstance(t, K.Vec):
        return K.Vec([strip_suppressor(a) for a in t.args])
    if isinstance(t, K.Cons):
        return K.Cons(strip_suppressor(t.args[0]), strip_suppressor(t.args[1]))
    return t


def unsuppress(t):
    """the class term T from the SPEC back end with each `` (deep macro
    suppression) at a method, head or goal written so espc reads the same
    term: ``(G) becomes G with each compound argument in `` (espc keeps a
    ``(Term) argument as written, espc.classify).  HELD COPY ds_bep.esp
    suppress_methods/2, suppress_local_clause/2, suppress_body/2 (:493-
    528): each method ``(M), each local head ``(H), each body goal ``(G),
    and `:refute(O, P, ``(A))` with only the argument suppressed.  PRINTED
    (ESP manual program-e.tex:7770-7779): `` suppresses every macro in its
    term, so a goal's `X/Y` is the structure, not a division (OBSERVED
    2026-12-15: with every `` removed, cil_pst.spec add_bq/3 `unify(X,
    `(L/V))` compiled as a division and was refused).  INFERENCE: the
    `` on a method, head or goal reaches the library's expander as written
    (the library is lost).  OURS: the term written back as text"""
    import kl0 as K
    STRUCT = (';', 'instance', 'local')

    def fn(x):
        x = K.deref(x)
        if isinstance(x, K.Vec) and x.args and isinstance(K.deref(x.args[0]), K.Atom):
            return K.deref(x.args[0]).name
        return None

    def sup(x):
        x = K.deref(x)
        return K.deref(x.args[1]) if fn(x) == '``' and len(x.args) == 2 else None

    def prot(a):
        a = K.deref(a)
        if sup(a) is not None or not (isinstance(a, K.Cons) or (isinstance(a, K.Vec) and a.args)):
            return a
        return K.Vec([K.Atom('``'), a])

    def goal(g):
        g = K.deref(g)
        f = fn(g)
        if f == ':' and len(g.args) == 2:
            return K.Vec([g.args[0], goal(g.args[1])])
        if isinstance(g, K.Vec) and g.args:
            return K.Vec([g.args[0]] + [prot(a) for a in g.args[1:]])
        return g

    def deep(x):
        x = K.deref(x)
        if sup(x) is not None:
            return deep(sup(x))
        if fn(x) in (':-', ',', ';', '->'):
            return K.Vec([x.args[0]] + [deep(a) for a in x.args[1:]])
        return goal(x)

    def head(h):
        return goal(sup(h)) if sup(h) is not None else h

    def body(b):
        b = K.deref(b)
        if sup(b) is not None:
            return deep(sup(b))
        f = fn(b)
        if f in (',', ';', '->'):
            return K.Vec([b.args[0]] + [body(a) for a in b.args[1:]])
        if f in ('not', 'bind_hook') and len(b.args) >= 2:
            return K.Vec(list(b.args[:-1]) + [body(b.args[-1])])
        return b

    def part(x):
        x = K.deref(x)
        if sup(x) is not None:
            return deep(sup(x))
        if fn(x) == ':-' and len(x.args) == 3:
            return K.Vec([x.args[0], head(x.args[1]), body(x.args[2])])
        return x

    def walk(x):
        x = K.deref(x)
        if fn(x) in STRUCT:
            return K.Vec([x.args[0]] + [walk(a) for a in x.args[1:]])
        if isinstance(x, K.Cons):
            return K.Cons(walk(x.args[0]), walk(x.args[1]))
        return part(x)

    t = K.deref(t)
    # {class, {has, Name, Body}}: Body walked
    if fn(t) == 'class' and fn(t.args[1]) == 'has':
        has = K.deref(t.args[1])
        return K.Vec([t.args[0], K.Vec([has.args[0], has.args[1], walk(has.args[2])])])
    return walk(t)


# The editor's compile (editor.tex §コンパイルする; 2026-12-27): the SPEC
# editor's 「コンパイル」 (HELD ds_edt.esp spec_compile_buffer/1 :726-762) asks
# the buffer its edit mode and its file's name, and with none proposes
# "program.spec" in the current directory.  HELD USAGE for each; bodies OURS,
# kept here (the shared editor_text_buffer is pinned by test_csp and test_espc):
#   edit_mode/2, set_edit_mode/2 (:730 `Mode == file`; :852 spec_dired):
#     the mode set, `file` until one is (INFERENCE);
#   directory current_directory/3 (:756-757, its third argument appended to
#     by pathname append/4, a string): the login user's directory, me:
#     (INFERENCE; no command here changes it).
def buffer_fact(m, kind, value=None):
    import kl0 as K
    d = m.__dict__.setdefault('cil_buffers', {}).setdefault(kind, {})
    b = K.deref(m.x[1])
    if value is not None:
        d[b.serial] = value
    return b, d.get(b.serial)


def edit_mode(m):
    import kl0 as K
    v = buffer_fact(m, 'mode')[1]
    return m.proceed() if m.unify(m.x[0], K.Atom('file') if v is None else v) else m.fail()


def set_edit_mode(m):
    import kl0 as K
    buffer_fact(m, 'mode', K.deref(m.x[0]))
    return m.proceed()


def current_directory(m):
    import kl0 as K
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, 'me:', 0)
    if d is None:
        raise K.Refusal('simpos', 'current_directory/3: me: not found')
    name = m.get_slot(d, 'full_name')
    return m.proceed() if m.unify(m.x[0], d) and m.unify(m.x[1], name) else m.fail()


def window_message(m):
    """:message(Window, String): HELD USAGE ds_edt.esp message/2 (:622-625,
    "compiling", "no file name"), on the editor's pmacs window.  INFERENCE:
    Pmacs's echo line, as standard_editor's message/2 (the window's echo/2
    run in its place, OURS)"""
    import kl0 as K
    w = K.deref(m.x[1])
    co = m.lib.build(w.cid)
    return m.run_combined(co, m.lib.send(co, 'instance', 'echo', 2), None)


def unbound_class_id(t):
    """'##'(Package, Name) with either part unbound"""
    import kl0 as K
    t = K.deref(t)
    return isinstance(t, K.Vec) and len(t.args) == 3 and any(isinstance(K.deref(a), K.Var) for a in t.args)


def nameless_class_id(m):
    """library check_class_id/3 fails on a class id with no name, as
    make_class_object/2 does (install_models; the shared models refuse it).
    HELD USAGE (2026-12-27): es_trc.esp trace/4's second clause (:580-585)
    asks module_manager for the module of a goal's box, with `notrace`,
    before the clause that takes a box not traced; for the body `true` of a
    fact the box says trace_off and has no module id (make_box_info(body),
    its last clause), so `:get(#module_manager, [module(Mod_id), ...])`
    comes to ms_mdm.esp get(class(Module_id)) (:1933-1948) with both parts
    unbound.  INFERENCE: it fails there, and the trace goes on to the
    clauses below (the manual's trace shows no box for that body)."""
    C = ('simpos##library', 'class', 'check_class_id', 3)
    shared = m.models[C]

    def check_class_id(m):
        return m.fail() if unbound_class_id(m.x[0]) else shared(m)
    m.models[C] = check_class_id


def unhook_reader(m):
    """waiting_queue unhook(Queue, ^Process) for the tracer (2026-12-27):
    the first process hooked that waits for nothing else, else the first.

    HELD USAGE: es_trc.esp get_tracer_command/4 (:754-761, change note (33)
    "suspend process before method :get1"): the traced program, stopped at a
    leash gate, suspends the tracer's own process (which waits in get1/2 on
    the same window, command_loop/1) before it reads the leash command, and
    resumes it after.  waiting_queue.esp's unhook/2 (INTERPOLATED, the first
    hooked) gives the key to the tracer's process, still suspended, and
    every other key was lost (OBSERVED).  INFERENCE from that note: the
    process a stream wakes is one that can run.  Kept in the driver (OURS):
    the shared stand-in runs in the counted boots.  LABEL: INFERENCE"""
    import kl0 as K
    q = K.deref(m.x[1])         # the receiver is last
    frames, t = [], m.get_slot(q, 'frames')
    while isinstance(t, K.Cons):
        frames.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    if not frames:
        return m.fail()
    free = [f for f in frames if m.get_slot(f, 'suspend_flag') == K.NIL
            or m.get_slot(f, 'suspend_flag') == K.Atom('nil')]
    p = (free or frames)[0]
    rest = K.NIL
    for f in reversed([f for f in frames if f is not p]):
        rest = K.Cons(f, rest)
    m.set_slot(q, 'frames', K.frozen_copy(rest))
    return m.proceed() if m.unify(m.x[0], p) else m.fail()


EDITOR_MODELS = {('simpos##waiting_queue', 'instance', 'unhook', 2): unhook_reader,
                 ('simpos##as_inferior', 'instance', 'message', 2): window_message,
                 ('simpos##editor_text_buffer', 'instance', 'edit_mode', 2): edit_mode,
                 ('simpos##editor_text_buffer', 'instance', 'set_edit_mode', 2): set_edit_mode,
                 ('simpos##directory', 'class', 'current_directory', 3): current_directory}


def install_models(m):
    m.models.update(EDITOR_MODELS)
    import espc
    import kl0 as K
    # the workspace's command submenu is a standard_menu made with
    # items_list([]) (es_wks.esp:1227-1230) whose items do_menu/1 adds
    # before showing it (select/4, :1600-1612): the menu grows to them
    # (basic_window.esp regrow_menu/1, GRAPE's OURS switch).  Off, it showed
    # one letter of its title and no item (OBSERVED 2026-12-16)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'menu_regrow', K.Atom('on'))
    import table_file
    table_file.install(m)
    import two_three_tree       # the workspace's variable trees (es_wks.esp)
    two_three_tree.install(m)
    ts, failed = espc.compile_text(SIMPOS_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        # character: a stand-in of its own since 2026-12-27 (standin/
        # character.esp); the model to_uppercase/3 below stays this run's
        if t.id == 'simpos##character' and t.id in m.lib.templates:
            continue
        assert not t.refusals and t.id not in m.lib.templates, t.id
        t.standin = True
        m.lib.add(t)
    for key, f in MODELS.items():
        m.models[key] = f
    # die/1 ends the running process as exterminate/1 does (kl0
    # Machine.process_die: the editor's 「終了」 then 「はい」, ds_edt.esp
    # spec_confirm_exit/1); for this session only
    m.models[('simpos##process', 'instance', 'die', 1)] = K.Machine.process_die
    # alive/1 on a window (window_alive above; the confirm menu, kept by
    # spec_ms##confirm_manager, is asked again at the second confirmation)
    m.models[('simpos##as_inferior', 'instance', 'alive', 1)] = window_alive
    # show/1 on the tracer's goal window: its first primary only (show_once)
    m.models[('spec_es##tracer_goal_window', 'instance', 'show', 1)] = show_once
    # as_inferior set_mode/2 `exposed`: KWIC's model (psi/kwic_esp.py
    # window_set_mode, INFERENCE: the window exposed); HELD USAGE in cil
    # es_wks.esp:1221 (workspace_window, `:set_mode(Window,exposed)`, "m-o
    # current window only select")
    import kwic_esp
    m.models[('simpos##as_inferior', 'instance', 'set_mode', 2)] = kwic_esp.window_set_mode
    # set_max_depth/2, set_max_length/2 on a pmacs window (HELD USAGE cil
    # es_wks.esp:1448-1450 "horophrasting depth/length", the workspace's
    # print_depth and print_length states; es_trc.esp:1273-1274 the
    # tracer's goal window): INFERENCE, the depth and length its putt/2
    # writes a term to.  OURS: terms are written whole (as putt/2 writes
    # them elsewhere), the limits not kept.  (set_key_assign/4 is the
    # pmacs_window stand-in's since 2026-12-16: the command menu's click runs
    # do_menu/1)
    # quote_atom/1, unquote_atom/1 on it (HELD USAGE cil_io.spec:85-89, print/1's
    # putt, and ms_msm.esp:464-468): whether an atom that needs quotes is
    # written with them.  OURS: the window writes terms one way
    for sel in ('quote_atom', 'unquote_atom'):
        m.models[('simpos##as_inferior', 'instance', sel, 1)] = succeed
    for sel, n in (('set_max_depth', 2), ('set_max_length', 2)):
        m.models[('simpos##as_inferior', 'instance', sel, n)] = succeed
        # and on a string buffer (HELD USAGE es_ins.esp initiate_inspector/1
        # :69-70, the inspector's inspector_string_buffer, a
        # standard_io_buffer: `:set_max_length(Buffer,20),
        # :set_max_depth(Buffer,3)`), the same INFERENCE and the same OURS
        m.models[('simpos##standard_io_buffer', 'instance', sel, n)] = succeed
    # put_back/2 (HELD USAGE es_wks.esp:1412-1413, workspace_command_window
    # `after:gett(Pmacs_window,_,_,_) :- :put_back(Pmacs_window,key#lf)`):
    # INFERENCE, the code given back to the window's input, read next.  OURS:
    # not given back (each line typed here is read whole by getl/2, so the
    # line feed after the term has no reader to reach)
    m.models[('spec_es##workspace_command_window', 'instance', 'put_back', 2)] = succeed
    # the workspace's variable information (VI)
    T6 = ('simpos##pmacs_window', 'class', 'term_of_line', 6)
    if T6 in m.models:
        m.models[T6] = workspace_term_of_line(m.models[T6])
    m.models[('simpos##variable_symbolizer', 'class', 'merge_variable_tree', 4)] = merge_variable_tree
    for key, (meth, _why) in FORWARD.items():
        m.models[key] = forward(meth, key[3])
    # The SPEC back end hands each module to the library as a class term
    # whose method clauses, local heads and some goals are wrapped in the
    # all-level suppressor ``(...) (HELD: cil ds_bep.esp
    # suppress_esp_macro/3, :480-530, and its log, :27 "ESP macro
    # suppression to avoid expansion in ESP catalog", :42).  INFERENCE: the
    # ESP catalogue takes ``(X) as X, not macro-expanded.  The library's
    # term model (psi/librarian_simpos.py class_term_text, OURS) writes the
    # term back as text for espc, which read '``'(...) as a clause of its
    # own ("local clause ``/1 outside the local part", OBSERVED
    # 2026-12-15), so the wrapper is taken off first (OURS, here: the
    # library model is shared; espc expands no macro inside these terms on
    # the session's route)
    L = ('simpos##library', 'class', 'make_class_template_from_internal_format', 4)
    held_mct = m.models[L]

    def unsuppressed(m):
        import kl0 as K
        m.x[1] = unsuppress(m.x[1])
        name = K.deref(m.x[0])
        r = held_mct(m)
        # the class's package: the name catalogue_class/2 was just given
        # (HELD COPY ds_bep.esp :2720-2734 sends it with '##'(P, C) before
        # this call with the bare name; librarian_simpos catalogue_current)
        cur = getattr(m, 'catalogue_current', None)
        if isinstance(name, K.Atom) and cur and cur.split('##', 1)[1] == name.name.split('##')[-1]:
            if not hasattr(m, 'cil_made'):
                m.cil_made = {}
            m.cil_made[cur.split('##', 1)[1]] = cur
        return r
    m.models[L] = unsuppressed
    # library register/2 with the bare class names the library utility's
    # catalogue gave (HELD COPY ds_bep.esp as_class_maker make_all_classes/2
    # via the stand-in, psi/standin/as_class_maker.esp): the SPEC capsules
    # each have classes named syntax, builtin, operator, so a bare name
    # names several (OBSERVED 2026-12-15: syntax in kl0, esp_call, meta,
    # dcg).  INFERENCE: the name is the class just made from its term in
    # the package being catalogued (the same rule the librarian model uses
    # for one class, librarian_simpos entry_named, catalogue_current); kept
    # here per name (OURS), the shared model unchanged
    # esp_macro_expander expand_goals/3 on a constant macro: CIL's syntax
    # module (HELD cil_esp.esp syntax/4, :157-196) hands the expander each
    # ``(#"c"), ``(key#Name), ``(control#"c"), ``(pf#N), ``(mouse#B) ...
    # it meets in a CIL program and puts the value in the clause.  The
    # shared model refuses every operator form (its expansion not stood
    # in).  INFERENCE: the value is the one espc gives the same macro in
    # an ESP program (psi/espc.py key_constant/2, jis_code/1: #"c" the
    # character's code; the key#/pf#/control# values OURS as there); kept
    # in the driver, the shared model unchanged; any other form still
    # goes to it (and is refused)
    E = ('simpos##esp_macro_expander', 'instance', 'expand_goals', 3)
    held_expand = m.models[E]

    def expand_goals(m):
        import kl0 as K
        v = macro_constant(K, strip_suppressor(m.x[0]))
        if v is None:
            return held_expand(m)
        return m.proceed() if m.unify(m.x[1], v) else m.fail()
    m.models[E] = expand_goals
    R = ('simpos##library', 'class', 'register', 2)
    held_reg = m.models[R]

    def register(m):
        import kl0 as K
        made = getattr(m, 'cil_made', {})
        ids, t = [], K.deref(m.x[0])
        while isinstance(t, K.Cons):
            a = K.deref(t.args[0])
            if isinstance(a, K.Atom) and '##' not in a.name and a.name in made:
                a = K.Atom(made[a.name])
            ids.append(a)
            t = K.deref(t.args[1])
        out = K.NIL
        for a in reversed(ids):
            out = K.Cons(a, out)
        m.x[0] = out
        return held_reg(m)
    m.models[R] = register
    # library make_class_object/2 on a class the library does not have
    # fails (the shared model refuses it).  HELD USAGE: cil ms_mdm.esp
    # setup_environment/3 (:2298-2302) tries `get(class(`(Environment_name/
    # Object_name)), _, Class_object)` (make_class_object/2 then
    # get_class_object/3, :1932-1938) for each of syntax, builtin, operator
    # and portray of an environment, and its last clause takes an
    # environment without one: the meta capsule has no portray module
    # (cil_mta.esp defines builtin, syntax, operator, solution_list), so
    # compiling cil_mes.spec (`:-with meta`) asked for meta##portray
    # (OBSERVED 2026-12-15).  INFERENCE: the library's make_class_object/2
    # fails for a class it has not.  Kept in the driver (OURS), the shared
    # model unchanged for the other applications' pins
    L = ('simpos##library', 'class', 'make_class_object', 2)
    held = m.models[L]

    def make_class_object(m):
        import kl0 as K
        if unbound_class_id(m.x[0]):
            return m.fail()
        name = K.class_atom_name(K.deref(m.x[0]))
        if name is not None and m.lib_class_named(name) is None:
            return m.fail()
        return held(m)
    m.models[L] = make_class_object
    nameless_class_id(m)


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'spec_item': (977, 637),
    'spec_es': (1053, 708),     # coordinator_2's capsule list (screen cil_5)
    'workspace': (1120, 604),   # the selection menu (screen cil_6)
    'cil': (575, 567),          # the capsule selection menu, drawn at the mouse (screen cil_9)
    'command_window': (760, 860),   # the workspace's command window (screen cil_9)
    'module': (490, 638),       # the command menu's 「モジュール」 (screen cil_7)
    'environment': (530, 686),  # the submenu's 「環境を設定する」 (screen cil_8)
    'idle': (300, 400),         # on no window (screens cil_7, cil_8)
    'spec_ds': (1053, 690),     # coordinator_2's capsule list, above spec_es
    'graphic_inspector': (1150, 550),   # the selection menu (screen cil_6)
    'inspector': (1120, 568),
    'tracer': (1100, 586),
    'coordinator_empty': (1075, 900),  # below the capsules (screen cil_7_inspector)
    'tracer_exit': (928, 620),  # the tracer's command menu 「終了」 (screen cil_7_tracer)
    'tracer_yes': (950, 650),   # the confirm menu's 「はい」, drawn at the mouse
    'inspector_exit': (466, 879),   # the inspector's command menu 「終了」 (screen cil_insp_7_inspector)
    'inspector_yes': (488, 909),    # the confirm menu's 「はい」, drawn at the mouse
    'editor_exit': (868, 377),  # the editor's command menu 「終了」 (screen cil_7_editor)
    'editor_yes': (890, 407),   # the confirm menu's 「はい」, drawn at the mouse
    'browser': (1105, 550),     # spec_ds's selection menu (screen cil_6_spec_ds)
    'editor': (1100, 568),
}
MENU = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
COORDINATOR = [('coordinator', ['click l %d %d' % POS['spec_item'], 'quiet'])]
def typed(text):
    return ['type ' + text, 'key enter', 'quiet']


# INSTALL 2.2 (2) (HELD): "invoke shell, and execute "call cil_install"".
# The shell is the held login.com's system-menu item `shell`
# (psi/simpos_shell.py, RECONSTRUCTED-FROM-MANUAL; kwic_esp.py's POS)
INSTALL = [('shell', ['click l %d %d' % (730, 652), 'quiet']),
           ('cil_install', typed('call cil_install'))]
# after the install, the coordinator again (its capsules now include those
# INSTALL catalogued), from the system menu
AFTER = [('menu_2', MENU[0][1]), ('coordinator_2', COORDINATOR[0][1])]
# the manual's session (HELD man/workspace.tex §2.5, PRINTED in the
# manual): "コーディネータ・メニューでspec_esを選択すると、選択メニューが
# 表示されます。その中のworkspaceを選択すると、ワークスペースが起動され
# ます"; then §環境の設定: the command menu's 「モジュール」, its
# 「環境を設定する」, the capsule cil, and the prompt becomes "CIL>"
def command(text):
    """a line typed in the workspace's command window.  After reading it
    the workspace polls its variable menu once (top_level_interpret/2,
    es_wks.esp:287-290, sense_variable/2 read_sense/2), which gives way
    (psi/standin/basic_window.esp read_sense/2, kl0 process_give_way); a
    mouse move then (OURS, a place on no window) is the input that lets
    it go on, as any input would"""
    return typed(text) + ['moveto %d %d' % POS['idle'], 'quiet']


WORKSPACE = [('spec_es', ['click l %d %d' % POS['spec_es'], 'quiet']),
             ('workspace', ['click l %d %d' % POS['workspace'], 'quiet']),
             # 「モジュール」 then 「環境を設定する」 (the held dictionary's
             # 環境設定をする): the menu's item_id reaches the command
             # window's line reader, whose key assign (set_key_assign/4,
             # es_wks.esp set_command/2) runs the held do_menu/1
             # (:1585-1626): the submenu, then the chosen command's name and
             # "." written and the line ended (put_window/3), so the
             # workspace reads the command `environment.` (exec_goal
             # environment, :437).  Typed until 2026-12-16; clicked since
             # (psi/standin/pmacs_window.esp line_key/5).  The mouse move
             # after: read_sense/2, command/1's comment
             ('module', ['click l %d %d' % POS['module'], 'quiet']),
             ('environment', ['click l %d %d' % POS['environment'], 'quiet',
                              'moveto %d %d' % POS['idle'], 'quiet']),
             # the capsule selection menu (「どれを?」, screen cil_8): cil;
             # the prompt becomes "CIL>" (workspace.tex §環境の設定)
             ('cil', ['click l %d %d' % POS['cil'], 'quiet']),
             # workspace.tex §ゴールの実行 (PRINTED): the goal and its answer
             # `A => {a/1}`, `B => 1`, `yes`
             # (a click on the command window first: the selection menu
             # had the keyboard, and the window it leaves is not selected
             # again here, OURS step)
             ('goal', ['click l %d %d' % POS['command_window'], 'quiet'] + command('A = {a/1},  B= A!a.'))]
# the other tools of the manual (CIL follow-ups, 2026-12-16): each one from
# the coordinator after the install, as its chapter says.  tracer.tex
# §トレーサの起動と終了, inspector.tex §インスペクタの起動と終了 and
# graphic.tex: spec_es, then the tool in the selection menu (screen
# cil_6); editor.tex §エディタの起動と終了: spec_ds, then editor
SPEC_ES = [('spec_es', ['click l %d %d' % POS['spec_es'], 'quiet'])]
SPEC_DS = [('spec_ds', ['click l %d %d' % POS['spec_ds'], 'quiet'])]
TOOLS = {
    # tracer.tex §トレーサの起動と終了: 「終了」 in the command menu, then
    # 「はい」 in the confirm menu, and the tracer ends
    'tracer': SPEC_ES + [('tracer', ['click l %d %d' % POS['tracer'], 'quiet']),
                         ('tracer_exit', ['click l %d %d' % POS['tracer_exit'], 'quiet']),
                         ('tracer_yes', ['click l %d %d' % POS['tracer_yes'], 'quiet'])],
    # inspector.tex §インスペクタの起動と終了: the three windows (display
    # menu, memory menu, command menu); 「終了」 in the command menu, then
    # 「はい」, and the windows go
    'inspector': SPEC_ES + [('inspector', ['click l %d %d' % POS['inspector'], 'quiet']),
                            ('inspector_exit', ['click l %d %d' % POS['inspector_exit'], 'quiet']),
                            ('inspector_yes', ['click l %d %d' % POS['inspector_yes'], 'quiet'])],
    'graphic_inspector': SPEC_ES + [('graphic_inspector', ['click l %d %d' % POS['graphic_inspector'], 'quiet'])],
    # editor.tex §エディタの起動と終了: a line typed in the PMACS window,
    # then 「終了」 and 「はい」, and the editor ends
    'editor': SPEC_DS + [('editor', ['click l %d %d' % POS['editor'], 'quiet']),
                         ('editor_text', typed('goal :- true.')),
                         ('editor_exit', ['click l %d %d' % POS['editor_exit'], 'quiet']),
                         ('editor_yes', ['click l %d %d' % POS['editor_yes'], 'quiet'])],
    'browser': SPEC_DS + [('browser', ['click l %d %d' % POS['browser'], 'quiet'])],
}
ROUTES = {'start': MENU + COORDINATOR,
          'install': MENU + INSTALL,
          'session': MENU + INSTALL + AFTER + WORKSPACE}
for _tool, _steps in TOOLS.items():
    ROUTES[_tool] = MENU + INSTALL + AFTER + _steps
# the tracer started and ended, the inspector started and ended, then the
# editor (one install; test_cil Tools).  Since 2026-12-18 the tracer's and
# the inspector's windows are killed at their 「はい」 (tracer.tex,
# inspector.tex 「ウインドウが消えて」).  OURS step before the next tool: a
# click on the coordinator's empty part, which selects it (the first click
# on a window not selected selects it, OBSERVED: a click on spec_es straight
# after the tracer's end only selected the coordinator).  Until 2026-12-18
# the step (then `raise`) also brought the coordinator to the front over the
# tracer's window left drawn
SELECT = ['click l %d %d' % POS['coordinator_empty'], 'quiet']
ROUTES['tools'] = (MENU + INSTALL + AFTER + TOOLS['tracer']
                   + [('select_1', SELECT), ('spec_es_2', SPEC_ES[0][1])] + TOOLS['inspector'][1:]
                   + [('select_2', SELECT)] + TOOLS['editor'])

# the manual's trace of a(X) (tracer.tex §トレース・コントロール・モデル, its
# program and its listing; 2026-12-27).  The program is typed in the editor,
# compiled and used; the tracer traces its module, the expand box's gates
# turned on (the listing prints ECALL and EEXIT; the manual's next paragraph:
# they are off by default); the goal is typed in the workspace and stepped
# with `c` (child) at every leash point.  OURS: the line `:-define test.`
# before the manual's `:-define test/a.` (the held compiler refuses a module
# whose capsule is not defined, 「モジュール名(test/a)が不正です」; the
# manual's listing takes the capsule as there), the program file accepted
# under the name the editor offers, and the clicks that only select a window
TRACE_PROGRAM = (':-define test.', ':-define test/a.', ':-view a/1.', ':-environment cil.',
                 'a(X):- integer(X?), one(X).', 'one(1).')
TRACE_STEPS = 16                # the leash points, MEASURED (the 16th `c` ends the goal)
TRACE_POS = {                   # MEASURED on the drawn screens (--png)
    'editor_text': (800, 600), 'compile': (540, 378), 'editor_icon': (788, 378),
    'tracer': (1093, 585), 'tracer_window': (600, 800), 'trace': (433, 619), 'gate': (520, 619),
    'capsule_test': (486, 820), 'module_a': (512, 568), 'module_do': (540, 527),
    'expand': (586, 860), 'gate_exit': (843, 932),
    'coordinator_title': (1075, 555), 'workspace_2': (1093, 604),
    'use': (545, 705), 'use_test': (590, 820), 'use_a': (619, 568), 'use_do': (640, 527),
    'tracer_edge': (395, 800), 'workspace_edge': (600, 903)}


def _clicks(*names):
    pos = dict(POS, **TRACE_POS)
    out = []
    for n in names:
        out += ['click l %d %d' % pos[n], 'quiet']
    return out


_IDLE = ['moveto %d %d' % POS['idle'], 'quiet']
TRACE = (SPEC_DS
         + [('editor', _clicks('editor')),
            ('program', _clicks('editor_text')
             + [x for t in TRACE_PROGRAM for x in ('type ' + t, 'key enter')] + ['quiet']),
            ('compile', _clicks('compile')),
            ('file', ['key enter', 'quiet'] + _IDLE),
            ('editor_icon', _clicks('editor_icon', 'editor_icon')),
            ('spec_es', _clicks('coordinator_empty', 'spec_es')),
            ('tracer', _clicks('tracer')),
            ('capsule', _clicks('tracer_window', 'trace')),
            ('modules', _clicks('capsule_test')),
            ('module_on', _clicks('module_a')),
            ('gate', _clicks('module_do', 'gate', 'gate')),
            ('expand_on', _clicks('expand')),
            ('spec_es_2', _clicks('gate_exit', 'coordinator_title', 'spec_es')),
            ('workspace', _clicks('workspace_2', 'command_window')),
            ('environment', _clicks('module', 'environment') + _IDLE),
            ('cil', _clicks('cil', 'command_window')),
            ('use', _clicks('module', 'use') + _IDLE),
            ('use_a', _clicks('use_test') + _IDLE + _clicks('use_a')),
            ('goal', _clicks('use_do') + _IDLE + _clicks('command_window') + command('a(X).')),
            ('hcall', _clicks('tracer_edge')),
            ('steps', ['type c', 'quiet'] * (TRACE_STEPS - 1)),
            ('answer', ['type c', 'quiet'] + _clicks('workspace_edge'))])
ROUTES['trace'] = MENU + INSTALL + AFTER + TRACE

# the examples of the LTB manual's CIL volume (TM-756, 1989, CIL 3.6; PRINTED:
# PDF p.55-57 folios 3-5, pp.115-120 folios 63-68), each typed at CIL> as one
# goal; test_cil.py Manual has the printed answers.  (2026-12-28)
MANUAL_GOALS = (
    'h(X) = h({x/a, y/b}).', '{f/p, a1/x, a2/y} = p(x,y).', '{a/{c/1}, b/X} = {b/2, a/Y}.',
    '{a/{b/X}} = {a/{b/2}}.', '{a/1} = {a/2}.', 'X = {a/1}, Y = {b/1}, X = Y.',
    'X = {x/1, y/1}, Y = {z/1, x/1}, X = Y.', '{a/1, b/X}!b = 3.', 'X = {a/1, b/2}, X!c = 3.',
    'X#{a/1, b/X!a} = Y.', '{a/P, b/2} = {b/Q, a/1}.',
    'same({a/1, b/2}, {b/2, a/1}).', 'same({a/X}, {a/1}).', 'X = Y, same(X, Y).',
    'dif(A,B), A = 1, B = 2.', 'dif(A,1), print(ok), A = 1.',
    'equal(X, Y, false, R, _), X = 1, Y = 4.', 't_equal(I,J,C,R,_), I = 1.',
    'fullCopy(X#{a/A}, Y), Y!a = 2.', 'partial({a/1, b/X}).', 'X = {a/1, b/2}, role(L, X, 3), L = c.',
    'locate({a/1, b/2}, b, V).', 'locate({a/1, b/2}, c, V).', 'getRole({a/1, b/2}, L, V).',
    'setOfKeys({a/1, b/2}, Set).', 'record({a/1, b/2}, Record).', 'buffer({a/1, b/3}, [X,Y,Z,W]).',
    'P1 = {a/1, b/2}, P2 = {a/X, c/3}, glue(P1, P2).', 'P1 = {a/1, b/X}, P2 = {b/2, c/3}, merge(P1, P2).',
    't_merge({b/1, a/{c/2, b/3}}, {a/{b/Y}}).', 'd_merge(P1#{a/1, b/2}, P2#{a/X, b/3}).',
    'delete(a, {a/1, b/2}, P).', 'masked_merge({a/1, b/1, c/1}, {a/_, b/_}, U#{a/2}).',
    'P1 = {b/1, c/X}, P2 = {a/2, b/Y, c/2, d/2}, subpat(P1, P2, D).',
    't_subpat({a/{b/Y}}, {b/1, a/{c/2, b/3}}).', 't_subpat({a/{b/Y, c/U}}, {b/1, a/{a/2, b/3}}).',
    'P1 = {a/1}, P2 = {b/2}, extend(P1, P2, D).', 'meet({a/1, b/2}, {b/3, c/4}, `(L-[])).',
    'frontier(f(a,g(b)), f(A,B), `(L-[])).', 'frontier(a, b, `(L-[])).', 'match(a, b, `(L-[])).',
    'freeze(X, print(ok)), print(1), X = f(M), print(2), M = 1.',
    'when(X, print(ok)), print(1), X = f(M), print(2), M = 1.',
    'constr(X=1, true, R).', 'constr(X=1, false, R).', 'constr(X=1, false, R), X = 2.',
    'constr(X=1, false, R), X = 1.', 'constr(X=1, C, R).',
    'assign(f(A), f(B), T).', 'assign(f(A), f(a), T).', 'assign(f(a), f(A), T).')


def manual_goal(i):
    """example I as typed: its variables numbered (X -> X7), as the
    workspace keeps a variable's value for the goals after it (OBSERVED;
    workspace.tex's variable menu).  OURS step"""
    import re
    return re.sub(r'\b([A-Z]\w*)\b', lambda m: '%s%d' % (m.group(1), i + 10), MANUAL_GOALS[i])


ROUTES['manual'] = (MENU + INSTALL + AFTER + WORKSPACE[:-1]
                    + [('window', ['click l %d %d' % POS['command_window'], 'quiet'])]
                    + [('goal_%d' % i, command(manual_goal(i))) for i in range(len(MANUAL_GOALS))]
                    # one more line, so that the last answer is written
                    + [('last', command('true.'))])


def script(upto=None, route='start'):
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
    # the shell's windows recorded for their texts (kwic_esp.run's way)
    import kl0 as K
    made, orig, workspace, tools = {}, K.new_instance, [], {}

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid in ('simpos##shell_window', 'simpos##standard_io_window'):  # the shell, MESSAGE
            made.setdefault(cid.split('##')[1], []).append(inst)
        if cid == 'spec_es##workspace_command_window':
            workspace.append(inst)
        if cid in TOOL_WINDOWS:
            tools.setdefault(cid, []).append(inst)
        return inst
    K.new_instance = recording
    # CIL_TIMEOUT=N (OURS, a probe): after N seconds the run stops with a
    # refusal where it is, so a tool that loops can be located (where/1)
    if os.environ.get('CIL_TIMEOUT'):
        import signal

        def timeout(_sig, _frame):
            raise K.Refusal('timeout', 'CIL_TIMEOUT %s s' % os.environ['CIL_TIMEOUT'])
        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(int(os.environ['CIL_TIMEOUT']))
    try:
        stop = sess.run(next_batch)
    except K.Trapped as e:
        # a trap no handler took (OURS: the stop, so --report says where)
        stop = 'trapped: %r' % (e.args,)
    finally:
        K.new_instance = orig
    while pending:
        name = pending.pop(0)[1]
        frames[name] = list(sess.dev.frame.rows)
    sess.made = made
    sess.workspace = workspace
    sess.tools = tools
    return sess, stop, frames


def where(sess):
    import disc
    return disc.where(sess)


def workspace_text(sess):
    """the text of the workspace's command window (a pmacs_window: its
    interpreter's original_buffer, a gap buffer, read from its slots as
    psi/cal_esp.py window_texts reads the CAL window's), or None.  OURS"""
    import kl0 as K
    import knov
    for w in getattr(sess, 'workspace', [])[-1:]:
        return pmacs_text(sess.m, w)
    return None


def pmacs_text(m, w):
    """a pmacs window's text (workspace_text's reading), or None.  OURS"""
    import kl0 as K
    import knov
    try:
        b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
        buf = K.deref(m.get_slot(b, 'buf'))
        gap, end = K.deref(m.get_slot(b, 'gap')), K.deref(m.get_slot(b, 'gap_end'))
        n = K.deref(m.get_slot(b, 'length'))
    except Exception:
        return None
    codes = buf.codes() if isinstance(buf, K.Str) else []
    return knov.jis_text((codes[:gap] + codes[end:])[:n])


# the tools' windows (the tools route, test_cil Tools): each one made, at the
# end of the run whether it is active or killed, and an edit window's text
TOOL_WINDOWS = ('spec_es##tracer_window', 'spec_ds##editor_frame_window',
                'spec_ds##editor_edit_window', 'spec_es##inspector_frame_window',
                'spec_es##inspector_message_window', 'spec_es##tracer_goal_window',
                'spec_es##tracer_gate_menu')


def tool_windows(sess):
    """{class: [{active, killed, text}]} for TOOL_WINDOWS.  OURS"""
    import kl0 as K
    m = sess.m
    out = {}
    for cid, ws in sorted(getattr(sess, 'tools', {}).items()):
        for w in ws:
            e = {}
            for k in ('active', 'killed'):
                try:
                    v = K.deref(m.get_slot(w, k))
                    e[k] = v if isinstance(v, int) else str(v)
                except Exception:
                    e[k] = None
            if cid.endswith(('edit_window', 'goal_window')):
                e['text'] = pmacs_text(m, w)
            out.setdefault(cid.split('##')[1], []).append(e)
    return out


def messenger_pane(sess):
    """the MESSAGE window's pane (psi/standin/messenger.esp, its last
    window): {cols, cw, width} or None.  OURS"""
    import kl0 as K
    m = sess.m
    try:
        w = K.deref(m.get_slot(K.ClassRef('simpos##messenger'), 'window'))
        p = K.deref(m.get_slot(w, 'pane'))
        return {k: K.deref(m.get_slot(p, k)) for k in ('cols', 'cw', 'w')}
    except Exception:
        return None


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
            # the classes the SPEC back end made and the library compiled
            # (librarian_simpos's catalogue): each one's refused
            # predicates, and the causes other than a refused local's
            cat = {}
            for cid, e in sorted(getattr(sess.m, 'catalogue', {}).items()):
                ref = e.get('refused') or []
                cat[cid] = dict(failed=bool(e.get('failed')), loaded=cid in sess.m.lib.templates,
                                refused=len(ref),
                                causes=sorted({r[2] for r in ref if r[2] != 'calls a refused local'}))
            r = dict(stages=list(frames), where=where(sess), dots=dots, texts=simpos_shell.window_texts(sess),
                     catalogue=cat, workspace=workspace_text(sess), messenger=messenger_pane(sess),
                     tools=tool_windows(sess))
            print('report: ' + json.dumps(r, ensure_ascii=False))
            if '--png' not in argv:
                return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'cil_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes (%s), %d dropped, %d failed, %d refused' % (
            len(ts), ', '.join('%s %d' % kv for kv in rep['packages'].items()),
            len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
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
