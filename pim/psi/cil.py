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
# module head), so catalog/2 succeeds without cataloguing them again; the
# rest of cil_install (the packages made, the messages, the SPEC
# directories, the SPEC compiler over the .spec files) runs as held.
REWRITES = {
    SRC_DIR + 'INSTALL.esp': [
        ('catalog(Install, Source_list):-\n'
         '    L = Install!library_utility,\n'
         '    :catalogue(L, Source_list, Class_id_list),\n'
         '    :save(L, Class_id_list);',
         'catalog(_, _);',
         'the ESP files catalogued before login'),
    ],
    # bind_hook(V, Goal) (PRINTED, ESPtex: Goal is run when V is bound;
    # census row BLT-bind_hook_2): kl0 has no binding hooks (the held
    # microcode names blt 8a BIND_HK, asm/pu_sysinit.py --mnemonics; no
    # held cell, and a hook would change kl0's unify).  Its two uses in the
    # SPEC environment's own code are a count and a minimum, each hook's
    # variable bound by the recursive call just after it: list_size/2 (the
    # core interpreter's level count, es_int.esp:400-405) and the tracer's
    # min_in_list/2.  OURS: the hooked goal is run after that call, which
    # gives the same answer (the hook would have run when the call bound
    # the variable, and nothing between reads the result)
    SRC_DIR + 'ms_utl.esp': [
        ('list_size([H|T], S):-\n'
         '    bind_hook(TS,add(TS,1,S)),!,\n'
         '    list_size(T, TS);',
         'list_size([H|T], S):- !,\n'
         '    list_size(T, TS),\n'
         '    add(TS,1,S);',
         'bind_hook: the count after the call'),
    ],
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
    SRC_DIR + 'es_trc.esp': [
        ('min_in_list([H|T],N):-\n'
         '    bind_hook(N1,lower(N1,H,N)),!,\n'
         '    min_in_list(T,N1);',
         'min_in_list([H|T],N):- !,\n'
         '    min_in_list(T,N1),\n'
         '    lower(N1,H,N);',
         'bind_hook: the minimum after the call'),
    ],
    # and the interpreters' own bind_hook/2 goal (the workspace's
    # interpret_goal/4, es_wks.esp:1004-1014; the core interpreter's
    # interpret_real/5, es_int.esp:408-421): a user goal bind_hook(V, G)
    # with V bound runs G at once (the held first clause, kept); with V
    # unbound the held code hooks interpret_demon(...) on V, or `true` when
    # G is unbound.  OURS: hooking `true` does nothing, so it is left out;
    # the demon hook is a send to the OURS class cil_bind_hook (HOOK_SRC),
    # which refuses loud: kl0 has no binding hooks (row BLT-bind_hook_2
    # open).  Without this the whole predicate is refused at compile and the
    # workspace runs no goal at all
    SRC_DIR + 'es_wks.esp': [
        ('      bind_hook(V,interpret_demon(G,Info,Command))\n'
         '    ; bind_hook(V,true));',
         '      :bind_hook(#cil_bind_hook,V,interpret_demon(G,Info,Command))\n'
         '    ; true);',
         'bind_hook: a demon refused loud'),
    ],
    SRC_DIR + 'es_int.esp': [
        ('      bind_hook(V,interpret_demon(G,Dgen_info,Info,Core))\n'
         '    ; bind_hook(V,true));',
         '      :bind_hook(#cil_bind_hook,V,interpret_demon(G,Dgen_info,Info,Core))\n'
         '    ; true);',
         'bind_hook: a demon refused loud'),
    ],
}
# the OURS class the bind_hook rewrites send to, compiled into spec_es
# (where both rewritten files are); its one method is modelled
# (bind_hook_refused)
HOOK_SRC = """class cil_bind_hook has
:bind_hook(C, V, G);
end.
"""


def bind_hook_refused(m):
    """cil_bind_hook bind_hook/3 (REWRITES above): refused loud"""
    import kl0 as K
    raise K.Refusal('built-in', 'bind_hook(%r, %r): a hook on an unbound variable; kl0 has no binding hooks '
                    '(census row BLT-bind_hook_2)' % (K.deref(m.x[0]), K.deref(m.x[1])))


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
        d, nerr = espc.parse_text(HOOK_SRC, "cil.py HOOK_SRC")
        assert not nerr
        by_pkg["spec_es"].extend(d)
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
    not there gives [] (OURS).  Body OURS, as apps_simpos
    retrieve_with_wildcard/4."""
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
        names, full = [], ''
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
SIMPOS_SRC = """class code_conversion_utility has
end.
class with_key_select has
instance
:read(W, Code) :- :input_buffer(W, B), !, :get(B, {_, Code, _, _, _});
end.
class initiation_table has
:create(C, T) :- :new(C, T);
instance
attribute pairs := [];
:put_at(T, V, K) :- put(T!pairs, K, V, L), T!pairs := L;
:get_at(T, V, K) :- get(T!pairs, K, V);
:get_all(T, T!pairs);
:put_all(T, []) :- !;
:put_all(T, [X | L]) :- vector_element(X, 0, K), vector_element(X, 1, V), :put_at(T, V, K), :put_all(T, L);
local
put([], K, V, [{K, V}]) :- !;
put([{K1, _} | L], K, V, [{K, V} | L]) :- K1 == K, !;
put([P | L], K, V, [P | L1]) :- put(L, K, V, L1);
get([{K1, V1} | _], K, V) :- K1 == K, !, V = V1;
get([_ | L], K, V) :- get(L, K, V);
end.
"""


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


def buffer_size(m):
    """size/2 (ds_fep.esp open_source_file/3 :891-893, `:size(Buffer, N),
    :see_position(Buffer, 0, N, String)`, the whole text): the stand-in's
    slot `length`, the codes in the buffer (INFERENCE)"""
    import kl0 as K
    return m.proceed() if m.unify(m.x[0], K.deref(m.get_slot(K.deref(m.x[1]), 'length'))) else m.fail()


def buffer_file_name(m):
    import kl0 as K
    p = K.deref(m.get_slot(K.deref(m.x[1]), 'path'))
    if p == 0:
        return m.fail()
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


# search_table copy/2 and set/2: the SPEC front end's position parser
# (HELD USAGE: cil ds_fep.esp make_search_table/1, :1710-1725: a table
# made, copied, given the stopper characters `)` `:` `.` (heads) and `)`
# `,` `;` `.` (goals) with set/2, and read with get_table/3 into the
# parser's slots; the stand-in search_table.esp names both as cil's, not
# stood in).  INFERENCE: copy/2 a new table holding what the first holds,
# set/2 a character added to the table's stoppers.  OURS: the stand-in's
# tables hold nothing (its head: "what it holds is not printed"), so
# copy/2 is a new table and set/2 succeeds; the position parser is used
# only to place an error in the source (set_error_position/3), which this
# session does not reach
def search_table_copy(m):
    import kl0 as K
    t = K.new_instance(m.lib, 'simpos##search_table', m)
    return m.proceed() if m.unify(m.x[0], t) else m.fail()


MODELS[('simpos##search_table', 'instance', 'copy', 2)] = search_table_copy
MODELS[('simpos##search_table', 'instance', 'set', 2)] = lambda m: m.proceed()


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
MODELS[('spec_es##cil_bind_hook', 'class', 'bind_hook', 3)] = bind_hook_refused
MODELS[('simpos##process', 'instance', 'context', 2)] = process_context
MODELS[('simpos##context', 'instance', 'set_area_limit_execution', 7)] = succeed
MODELS[('simpos##process', 'instance', 'set_library_environment', 3)] = succeed
MODELS[('simpos##library', 'class', 'write_class_template', 2)] = library_write_class_template
MODELS[('simpos##code_conversion_utility', 'class', 'string_to_vector', 3)] = cc_string_to_vector
MODELS[('simpos##code_conversion_utility', 'class', 'vector_to_string', 3)] = cc_vector_to_string


def install_models(m):
    import espc
    import table_file
    table_file.install(m)
    ts, failed = espc.compile_text(SIMPOS_SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals and t.id not in m.lib.templates, t.id
        t.standin = True
        m.lib.add(t)
    for key, f in MODELS.items():
        m.models[key] = f


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'spec_item': (977, 637),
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
ROUTES = {'start': MENU + COORDINATOR,
          'install': MENU + INSTALL}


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
    stop = sess.run(next_batch)
    while pending:
        name = pending.pop(0)[1]
        frames[name] = list(sess.dev.frame.rows)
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
