#!/usr/bin/env python3
"""The Librarian program's kl0 side (recreation plan L1-L2, 2026-12-02).

SIMPOS's Librarian is lost, except cil's copy of three of its SIMPOS 6.1
classes (HELD COPY, cil src/ds_bep.esp:1777-3518: librarian_class_generator,
librarian_read_term, library_utility; docs/simpos/subsystems/librarian.md
§0.4).  This module:

  - compiles that copy, unedited, with psi/espc.py into the package
    `spec_ds`, the package cil catalogued it into (`#spec_ds##library_utility`,
    ds_bep.esp:68): held_templates();
  - adds the kl0 models (OURS, each labelled at its function) for the
    library methods the copy sends that no held or printed body gives:
    install(), imported at the end of psi/kl0.py as the other model
    modules are.

The program itself is psi/standin/librarian.esp (RECONSTRUCTED-FROM-MANUAL,
TM-134 PDF p66, p71); the eleven natures the copy names and cil does not
hold are psi/standin/<nature>.esp, one file each (librarian_catalogue.esp,
as_class_maker.esp, ...).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# the held copy's three classes: ds_bep.esp lines 1777-3518 (1-based,
# the GEN.esp stamp line 1776 and before left out: lines 1-1775 are cil's
# own back end)
FIRST, LAST = 1776, 3518
PACKAGE = 'spec_ds'
# the user's default package (process.esp's default, INFERENCE there)
USER_PACKAGE = 'user'
HELD_CLASSES = ('spec_ds##librarian_class_generator', 'spec_ds##librarian_read_term',
                'spec_ds##library_utility')

_TEMPLATES = None


def held_text():
    """The copy's text, lines FIRST..LAST of cil src/ds_bep.esp, read in
    memory from the ICOT IFS archive (psi/held.py MEMBERS['cil_ds_bep'])."""
    import held
    lines = held.member_text('cil_ds_bep').split('\n')
    return '\n'.join(lines[FIRST - 1:LAST])


def held_templates():
    """The three held classes compiled by espc into `spec_ds`, unedited.
    Refused or dropped predicates fail loud (the copy compiles whole since
    blt 0c list/1 and area_top_pointer/3 joined espc, 2026-12-02)."""
    global _TEMPLATES
    if _TEMPLATES is None:
        import espc
        defs, nerr = espc.parse_text(held_text(), 'cil/src/ds_bep.esp')
        dropped = espc.source_refusals(defs, 'cil/src/ds_bep.esp')
        if nerr or dropped:
            raise espc.CompileRefusal('librarian', 'ds_bep.esp: %d not parsed, dropped %r' % (nerr, dropped))
        ts, failed = espc.compile_classes(defs, PACKAGE)
        if failed:
            raise espc.CompileRefusal('librarian', 'ds_bep.esp: %r' % (failed,))
        bad = [(t.id, k, why) for t in ts for k, why, _d in t.refusals]
        if bad:
            raise espc.CompileRefusal('librarian', 'ds_bep.esp refuses %r' % (bad,))
        _TEMPLATES = ts
    return _TEMPLATES


def install(models, K):
    """Add the Librarian's models to kl0's SIMPOS_MODELS."""

    def load_held(m):
        """:load_held(#librarian) -- OURS: the held copy's classes put in
        the machine's library the first time the Librarian starts (SIMPOS
        had them in its system image; this repository loads them on
        demand so no other session changes)."""
        for t in held_templates():
            if t.id not in m.lib.templates:
                m.lib.add(t)
        return m.proceed()

    models[('simpos##librarian', 'class', 'load_held', 1)] = load_held

    def atom_arg(m, i, what):
        a = K.deref(m.x[i])
        if not isinstance(a, K.Atom):
            raise K.Refusal('unbound argument' if isinstance(a, K.Var) else 'simpos',
                            'library %s on %r' % (what, a))
        return a.name

    def packages(m):
        """The packages the library knows: the loaded ones and USER_PACKAGE
        (OURS: the user's default package exists from the start)."""
        return set(m.lib.packages) | {USER_PACKAGE}

    def check_package2(m):
        """:check_package(#library, Package) -- INTERPOLATED (selector HELD
        COPY ds_bep.esp:3151 create/2, which falls back to `simpos` when it
        fails; body OURS): the package is known."""
        return m.proceed() if atom_arg(m, 0, 'check_package/2') in packages(m) else m.fail()

    def check_package3(m):
        """:check_package(#library, Package, ^Checked) -- INTERPOLATED
        (selector HELD COPY ds_bep.esp:3072 set_package_and_macro_info/2,
        :2808 use_package, :3109 make_class_id/3; body OURS): a known
        package is its own checked name (the 4.0 package resolution,
        librarian.md §0.5, is not modelled); an unknown one fails."""
        p = atom_arg(m, 0, 'check_package/3')
        if p not in packages(m):
            return m.fail()
        return m.proceed() if m.unify(m.x[1], K.Atom(p)) else m.fail()

    L = 'simpos##library'
    models[(L, 'class', 'check_package', 2)] = check_package2
    models[(L, 'class', 'check_package', 3)] = check_package3

    # -- the catalogue: the library's side of a source file catalogued ----
    #
    # OURS throughout (the library, SIMPOS's class pool, is lost): the
    # machine keeps m.catalogue, {class id: entry}, an entry a dict with
    # `text` (the definition's source, the template here), `file`,
    # `version` (a date_time) and `object` (True once a class object was
    # made from it by register/2 below).

    def state(m):
        if not hasattr(m, 'catalogue'):
            m.catalogue = {}
        return m.catalogue

    def class_id(m, i, what):
        """A class id argument: 'pkg##name' as an atom, or the term
        '##'(Pkg, Name) the copy builds (ds_bep.esp:2732, :3104-3112)."""
        t = K.deref(m.x[i])
        if isinstance(t, K.Atom):
            return t.name
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom('##'):
            p, n = K.deref(t.args[1]), K.deref(t.args[2])
            if isinstance(p, K.Atom) and isinstance(n, K.Atom):
                return '%s##%s' % (p.name, n.name)
        raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                        'library %s on %r' % (what, t))

    def get_class_id_in_package(m):
        """:get_class_id_in_package(#library, Name, Package, _, ^Id, _) --
        INTERPOLATED (selector and the argument places HELD COPY
        ds_bep.esp:2731, `( :get_class_id_in_package(Library,Class_name,
        Package_name,_,ID,_),! ; ... :catalogue_class(...) )`: it fails
        for a class not yet catalogued); body OURS: the id 'Package##Name'
        when that class is catalogued or loaded; the other two places are
        left unbound (their meaning is not known)."""
        t = K.deref(m.x[0])
        if K.CLASS_TERM_NAME and isinstance(t, K.Vec) and K.class_atom_name(t) and '##' in K.class_atom_name(t):
            # F6 tenth milestone (KWIC's question 2, 2026-12-12): the name
            # the term '##'(Package, Name), the package place to be bound
            # to its Package.  HELD USAGE: kwic-esp fncFunction
            # get_class_object/3 (functions.esp:150-155) sends it so, with
            # the package place unbound; INFERENCE: the term names both
            pkg, name = K.class_atom_name(t).split('##', 1)
            if not m.unify(m.x[1], K.Atom(pkg)):
                return m.fail()
        else:
            name = atom_arg(m, 0, 'get_class_id_in_package/6')
            pkg = atom_arg(m, 1, 'get_class_id_in_package/6')
        cid = '%s##%s' % (pkg, name)
        if cid not in state(m) and cid not in m.lib.templates:
            return m.fail()
        m.catalogue_current = cid
        if cid not in state(m):
            # utter (2026-12-09): a class loaded from a held package
            # template (tour##tt_belief_system, tour.ptf) catalogued again
            # by the program (tour_bsm.esp:30 `:catalogue(Lib,
            # ["tour:tour_bel.esp"],_)`).  INFERENCE: a loaded class is in
            # the library with its class object, so the copy's
            # check_info(object) then abolishes it before the new template
            state(m)[cid] = dict(text=None, file=None, version=None, object=True)
        return m.proceed() if m.unify(m.x[3], K.Atom(cid)) else m.fail()

    def catalogue_class(m):
        """:catalogue_class(#library, Id) -- INTERPOLATED (selector HELD
        COPY ds_bep.esp:2734, `:catalogue_class(Library,'##'(Package_name,
        Class_name))`); body OURS: an empty entry for the class."""
        cid = class_id(m, 0, 'catalogue_class/2')
        state(m).setdefault(cid, dict(text=None, file=None, version=None, object=False))
        m.catalogue_current = cid
        return m.proceed()

    def entry_named(m, name):
        """The catalogue entry a class name (bare or 'pkg##name') names: a
        bare name is the user package's class of that name, else the one
        class of that name (OURS, as kl0 lib_class_named)."""
        cat = state(m)
        if '##' in name:
            return name if name in cat else None
        hits = [c for c in cat if c.split('##', 1)[1] == name]
        if len(hits) > 1:
            own = [c for c in hits if c.startswith(USER_PACKAGE + '##')]
            if len(own) == 1:
                return own[0]
            # PAPYRUS (2026-12-10): the class the held copy has just named
            # with its package (get_class_id_in_package/6 or
            # catalogue_class/2, ds_bep.esp:2720-2723) before it sends
            # check_info/3 and make_class_template_from_internal_format/4
            # with the bare name (:2727, :2867).  INFERENCE: SIMPOS's
            # library resolved that bare name in the package being
            # catalogued (cap_type##implication and cap_ext##implication
            # are both catalogued in one PAPYRUS session)
            cur = getattr(m, 'catalogue_current', None)
            if cur in hits:
                return cur
            # 2026-12-26: else the default package's (psi/librarian50.py)
            import librarian50
            cur = '%s##%s' % (librarian50.process_package(m, K), name)
            if cur in hits:
                return cur
            raise K.Refusal('simpos', 'library: %s names %s' % (name, ' '.join(hits)))
        return hits[0] if hits else None

    def make_class_template_from_internal_format(m):
        """:make_class_template_from_internal_format(#library, Name,
        Expanded, Version) -- INTERPOLATED (selector and arguments HELD
        COPY ds_bep.esp:2879, librarian.md §5.4 step 4.5); body OURS: the
        template is the definition's source text (Expanded is the reader's
        {class, {has, Name, Text}}, passed on unchanged by the expander
        stand-in, standin/esp_macro_expander.esp), checked to parse with
        psi/espc.py (a text that does not parse fails, as a template that
        cannot be made); SIMPOS's internal format and interpretive code
        are not modelled.  The class object is made by register/2."""
        import espc
        name = atom_arg(m, 0, 'make_class_template_from_internal_format/4')
        cid = entry_named(m, name)
        if cid is None:
            raise K.Refusal('simpos', 'make_class_template_from_internal_format/4: %s not catalogued' % name)
        d = K.deref(m.x[1])
        text = has = None
        if isinstance(d, K.Vec) and len(d.args) == 2:
            has = K.deref(d.args[1])
            if isinstance(has, K.Vec) and len(has.args) == 3:
                text = K.deref(has.args[2])
        if isinstance(text, K.Str):
            src = source_text(text)
        elif text is not None and isinstance(K.deref(has.args[1]), K.Atom):
            # PAPYRUS (IFS No.23, 2026-12-10, owner decision 1): a class
            # made at run time as a TERM (papyrus_library
            # create_data_class/4, demo/DATA_BASE/library.esp.1:135-163,
            # `:catalogue(UT,[use_package(P),Term],_)`).  The term is
            # written back as ESP source text (class_term_text, OURS) and
            # then goes the way a catalogued file's text goes
            src = cells_as_chars(class_term_text(K, K.deref(has.args[1]).name, text))
            text = K.Str('')
            text.set_codes([ord(c) for c in src])
        else:
            raise K.Refusal('simpos', 'make_class_template_from_internal_format/4 on %r' % (d,))
        defs, nerr = espc.parse_text(src, cid)
        if nerr or len(defs) != 1:
            return m.fail()
        e = state(m)[cid]
        e['text'], e['version'] = src, K.deref(m.x[2])
        e['source'] = text.codes()      # Print's text (source/3, OURS)
        return m.proceed()

    def abolish_class_object(m):
        """:abolish_class_object(#library, Name) -- INTERPOLATED (selector
        HELD COPY ds_bep.esp:2741, sent when check_info/3 says the class has
        an object); body OURS: the entry's object is gone (the loaded class
        stays in the machine until register/2 replaces it)."""
        cid = entry_named(m, atom_arg(m, 0, 'abolish_class_object/2'))
        if cid is not None:
            state(m)[cid]['object'] = False
        return m.proceed()

    def update_class_source_file(m):
        """:update_class_source_file(#library, Name, File, Version) --
        INTERPOLATED (selector HELD COPY ds_bep.esp:3005); body OURS: the
        file is noted in the entry."""
        cid = entry_named(m, atom_arg(m, 0, 'update_class_source_file/4'))
        if cid is None:
            return m.fail()
        f = K.deref(m.x[1])
        state(m)[cid]['file'] = simpos_text(f) if isinstance(f, K.Str) else str(f)
        return m.proceed()

    def register(m):
        """:register(#library, [Id]) -- INTERPOLATED (selector HELD COPY
        ds_bep.esp:2127 register_class/2, `:register(#library,[Id]),!`,
        then `   <Id> end.`; else `   <Id> fail.`); body OURS, the
        recreation plan's L3 hook: the catalogued template (its source
        text) is compiled by psi/espc.py into the class's package and the
        class object made from it (kl0's library, psi/librarian.py), in
        place of an older one.  A class espc cannot compile at all fails;
        a predicate espc refuses is left out of the object and listed in
        the entry's `refused` (as standins() does; a send to it refuses
        loud at run time): TM-134's with_user_window and
        hypocycloid_drawer have such predicates (an arithmetic immediate
        over 255, set_substring/4; psi/readme/librarian_program.md)."""
        lst = K.deref(m.x[0])
        ids = []
        while isinstance(lst, K.Cons):
            t = K.deref(lst.args[0])
            if not isinstance(t, K.Atom):
                raise K.Refusal('simpos', 'library register/2 on %r' % (t,))
            ids.append(t.name)
            lst = K.deref(lst.args[1])
        for name in ids:
            cid = entry_named(m, name)
            if cid is None or state(m)[cid]['text'] is None:
                return m.fail()
            if not made(m, cid):
                return m.fail()
        return m.proceed()

    def catalogued(m):
        """:catalogued(#library, Name) -- OURS (selector and body; the
        Librarian program's check after Catalogue, standin/librarian.esp):
        succeeds when the class Name (bare or 'pkg##name') is catalogued
        and its class object made."""
        cid = entry_named(m, atom_arg(m, 0, 'catalogued/2'))
        if cid is None or not state(m)[cid]['object']:
            return m.fail()
        return m.proceed()

    def compile_(m):
        """:compile(#library, Name) -- INTERPOLATED (a library compile is
        sent in ds_bep.esp:2735, commented out there; cil's own
        library_utility compile/2, :3469, is an empty stub); body OURS,
        the recreation plan's L3 hook: the catalogued class compiled again
        by psi/espc.py and its object replaced (register/2's work), and
        the entry marked `compiled`.  SIMPOS compiled a catalogued
        (interpreted) class into native KL0 code; here Catalogue already
        made the object with espc, so Compile is the same compile done
        again.  A class not catalogued fails."""
        cid = entry_named(m, atom_arg(m, 0, 'compile/2'))
        if cid is None or state(m)[cid]['text'] is None:
            return m.fail()
        if not made(m, cid):
            return m.fail()
        state(m)[cid]['compiled'] = True
        return m.proceed()

    def source(m):
        """:source(#library, Name, ^Text) -- OURS (selector and body; the
        Librarian program's Print, standin/librarian.esp, 2026-12-03): the
        catalogued source text of the class Name (the class's text as the
        held reader split it from its file, kept by
        make_class_template_from_internal_format/4) as a new string; a
        class not catalogued fails."""
        cid = entry_named(m, atom_arg(m, 0, 'source/3'))
        if cid is None or state(m)[cid].get('source') is None:
            return m.fail()
        out = K.Str('')
        out.set_codes(state(m)[cid]['source'])
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    def made(m, cid):
        """The class object of cid made from its catalogued text by
        psi/espc.py (OURS; see register/2): False when espc cannot compile
        the class at all."""
        import espc
        e = state(m)[cid]
        pkg = cid.split('##', 1)[0]
        # T5 (2026-12-03): a name of another class catalogued in the same
        # package means that class (hypocycloid_drawer's `nature
        # with_user_window`, its `#trigonometric_function`, TM-134 folios
        # 60-61); until then every unqualified name not in the text was
        # taken as simpos's.  INFERENCE (ESP's lookup finds the user's own
        # package first; the Librarian's package rule, librarian.md §0.5,
        # is not modelled)
        # CHAL (IFS No.15, 2026-12-08): and a class of that package already
        # in the machine's library (CHAL's generated class `meeting` names
        # #bool and #chal, classes of the package chal put there whole,
        # psi/chal.py prepare), the same INFERENCE
        known = {c.split('##', 1)[1]: c for c in list(m.lib.templates) + list(state(m))
                 if c != cid and c.split('##', 1)[0] == pkg}
        # 2026-12-26: then the public classes the package's environment
        # inherits (psi/librarian50.py; none until one is made public)
        import librarian50
        known = dict(librarian50.public_names(m, pkg), **known)
        # a class named in two-byte characters (cbcdss function.esp
        # creClass/3, 2026-12-27) is compiled under its atom's cells
        # (espc.atom_text), the name a send to it has
        text, name = e['text'], cid.split('##', 1)[1]
        mt = re.match(r'(\s*class\s+)([^\s\'!-~]\S*)(?=\s+has\b)', text)
        if mt and espc.atom_text(mt.group(2)) == name:
            text = "%s'%s'%s" % (mt.group(1), name, text[mt.end():])
        ts, failed = espc.compile_text(text, pkg, known=known, path=e['file'] or cid)
        e['refused'] = [(t.id, k, why) for t in ts for k, why, _d in t.refusals]
        e['failed'] = failed
        if failed or [t.id for t in ts] != [cid]:
            return False
        replace(m, ts[0])
        e['object'] = True
        reset_dynamic(m, ts[0])
        return True

    def reset_dynamic(m, t):
        """The clause store of T's dynamic predicates (kl0.dynamic_store)
        set from its source: each predicate's source clauses, compiled by
        espc as the local `P$source` (espc DYNAMIC), are its first and only
        entry; the clauses asserted into the class before are gone.  OURS
        (utter, 2026-12-09): the catalogue makes the class again from its
        file, so what was asserted into the old class is not in the new
        one (INFERENCE)."""
        import espc
        st = K.dynamic_store(m.lib)
        for key in [k for k in st if k[0] == t.id]:
            del st[key]
        for p in t.locals:
            if p.name.endswith(espc.DYNAMIC_SOURCE):
                st[(t.id, p.name[:-len(espc.DYNAMIC_SOURCE)], p.arity)] = [('code', p.offset)]

    def replace(m, t):
        """T put in the machine's library, an older template of its id
        taken out first (OURS)."""
        lib = m.lib
        if t.id in lib.templates:
            del lib.templates[t.id]
            info = lib.packages.get(t.package)
            if info and t.id in info['classes']:
                info['classes'].remove(t.id)
            if hasattr(m, 'codes'):
                m.codes.pop(t.id, None)
        lib.add(t)

    def check_class_id(m):
        """:check_class_id(#library, Id, ^Info) -- GOG (IFS No.52,
        2026-12-10).  INTERPOLATED (selector and arguments USAGE
        librarian.md "check_class_id/3": `(#library, Name, ^Info)`, Info 0
        not loaded, cal-esp purs.esp:420-422; cil ms_cdn.esp:69-74 "8 =<
        Info means loaded"; GOG CGS_START.ESP:26-32 `and(I,8,O), O\\==0`
        then start, else load the class with library_utility load/2 and
        init_start); body OURS: Info is 8 for a class load/2 has loaded in
        this session (m.loaded_ids, set by mendels_simpos loading_lines),
        else 0.  A class catalogued at install (the classes put in the
        library before login) is not counted as loaded: INFERENCE that a
        fresh install has run nothing yet (GOG's INSTALL.e 7 then runs
        init_start itself)."""
        cid = class_id(m, 0, 'check_class_id/3')
        info = 8 if cid in getattr(m, 'loaded_ids', ()) else 0
        return m.proceed() if m.unify(m.x[1], info) else m.fail()

    models[(L, 'class', 'check_class_id', 3)] = check_class_id

    get_class_object_atom = models[(L, 'class', 'get_class_object', 3)]

    def get_class_object(m):
        """:get_class_object(#library, Id, ^Class) with the id the term
        '##'(Package, Name) -- PAPYRUS (IFS No.23, 2026-12-10).
        INTERPOLATED (USAGE: the held papyrus##papyrus_library
        copy_data_class/5, demo/DATA_BASE/library.esp.1:208,
        `:get_class_object(#library,Package##Class,Origin)`, and
        papyrus##editor_cc, which sends it with the class it has just
        made from a term, the read `Package##Class` a '##' term, not an
        atom); body OURS: the term is the class id 'Package##Name' and
        goes on as kl0's atom form (kl0 library_get_class_object, which
        is another agent's file; this model wraps it)."""
        t = K.deref(m.x[0])
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom('##'):
            m.x[0] = K.Atom(class_id(m, 0, 'get_class_object/3'))
        return get_class_object_atom(m)

    get_class_object.__wrapped__ = get_class_object_atom
    models[(L, 'class', 'get_class_object', 3)] = get_class_object

    check_info_atom = models[(L, 'class', 'check_info', 3)]

    def check_info(m):
        """:check_info(#library, Name, Kind) with a bare Name that the
        class being catalogued has -- PAPYRUS (IFS No.23, 2026-12-10):
        the held copy sends it with the bare class name right after
        catalogue_class/2 named the class with its package (ds_bep.esp:
        2720-2727), and PAPYRUS's definition window makes one name in
        three packages (system_macro, system_type, system_ext
        ##implication_logic, manual 3.9 1(a)).  INFERENCE (as entry_named):
        the name is that class; else kl0's check_info/3 as before (kl0
        library_check_info, another agent's file; this model wraps it)."""
        t = K.deref(m.x[0])
        cur = getattr(m, 'catalogue_current', None)
        if isinstance(t, K.Atom) and '##' not in t.name and cur and cur.split('##', 1)[1] == t.name:
            m.x[0] = K.Atom(cur)
        return check_info_atom(m)

    check_info.__wrapped__ = check_info_atom
    models[(L, 'class', 'check_info', 3)] = check_info

    def check3(m):
        """:check(UT, [ClassId, ...], ^[InfoList, ...]) -- PAPYRUS (IFS
        No.23, 2026-12-10).  INTERPOLATED (selector and arguments USAGE
        docs/simpos/subsystems/librarian.md §3.2 and the table row
        "check/3": the held papyrus##papyrus_library exist_class_object/2
        and exist_template_file/2 look for `{"object   ", S}` and
        `{"  file   ", S}` with `S =\\= none`, demo/DATA_BASE/
        library.esp.1:84-104; the labels are the Librarian's Check screen,
        TM-181 p4, SCREENSHOT, librarian.md §5.5).  Body OURS: per class,
        [{"source   ", S}, {"template ", S}, {"  file   ", S},
        {"object   ", S}]; source `none`, file `none` (no template file is
        kept apart from the library here) but `present` for a class the
        session's installation saved (Machine.saved_classes: PAPYRUS's
        INSTALL 6, "Save all classes using the librarian window", HELD,
        2026-12-27), template `present` for
        a class catalogued in this session, object `present` for a class
        loaded (the screen prints a date there: the atom `present` is OURS)."""
        ids, t = [], K.deref(m.x[0])
        while isinstance(t, K.Cons):
            v = K.deref(t.args[0])
            t = K.deref(t.args[1])
            if isinstance(v, K.Atom):
                ids.append(v.name)
            elif isinstance(v, K.Vec) and len(v.args) == 3 and K.deref(v.args[0]) == K.Atom('##'):
                p, n = K.deref(v.args[1]), K.deref(v.args[2])
                if not (isinstance(p, K.Atom) and isinstance(n, K.Atom)):
                    raise K.Refusal('unbound argument', 'library_utility check/3 on %r' % (v,))
                ids.append('%s##%s' % (p.name, n.name))
            else:
                raise K.Refusal('unbound argument' if isinstance(v, K.Var) else 'simpos',
                                'library_utility check/3 on %r' % (v,))
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'library_utility check/3: the class list %r' % (t,))
        none, present = K.Atom('none'), K.Atom('present')
        saved = getattr(m, 'saved_classes', ())

        def label(text):
            s_ = K.Str('')
            s_.text = text
            return s_

        out = K.NIL
        for cid in reversed(ids):
            rows = [('source   ', none), ('template ', present if cid in state(m) else none),
                    ('  file   ', present if cid in saved else none), ('object   ', present if cid in m.lib.templates else none)]
            info = K.NIL
            for text, st in reversed(rows):
                info = K.Cons(K.Vec([label(text), st]), info)
            out = K.Cons(info, out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    models[('simpos##library_utility', 'instance', 'check', 3)] = check3

    def make_package3(m):
        """:make_package(UT, Package, Environment) -- PAPYRUS (IFS No.23,
        2026-12-10).  INTERPOLATED (selector and arguments USAGE
        librarian.md table row "make_package/3": `(UT, Package, Env)`, e.g.
        `simpos`, the held papyrus##papyrus_library create_data_class/4
        `:make_package(Object,Package,simpos)` before cataloguing the class
        it makes, demo/DATA_BASE/library.esp.1:135-145); body OURS: the
        package entered in the library's table (psi/librarian.py
        Library.packages, as a loaded package's), with its environment
        kept; an existing package is left as it is (INFERENCE: the held
        caller makes it before every class it puts there)."""
        pkg = atom_arg(m, 0, 'make_package/3')
        env = K.deref(m.x[1])
        info = m.lib.packages.setdefault(pkg, dict(file=None, attrs={}, classes=[]))
        if isinstance(env, K.Atom):
            info['attrs'].setdefault('environment', env.name)
        return m.proceed()

    models[('simpos##library_utility', 'instance', 'make_package', 3)] = make_package3

    def get_a_code(m):
        """:get_a_code(#library, Class, Kind, Sort, Name, Arity, ^Code) --
        GOG (IFS No.52, 2026-12-10).  INTERPOLATED (selector and argument
        places USAGE librarian.md get_a_code/7: `(#library, ##(Pkg,Class),
        l, [], Functor, Arity, ^Code)`, "the code of one local (`l`)
        predicate", cal-esp purs.esp:153; GOG DISPB2.ESP:13-18
        has_sound/1 `:get_a_code(#library, sound_generator, i, m, play, 2,
        _)` after check_info(object), "does class sound_generator have
        the instance method play/2"); body OURS: Kind `i` (instance) or
        `c` (class) with Sort `m` (method, INFERENCE from the comment)
        succeeds when the loaded class answers Name/Arity in that
        section, else fails; Code is left as it is (the code object is
        not modelled; GOG's one caller passes `_`).  Any other Kind or
        Sort is refused."""
        cid = m.lib_class_named(class_id(m, 0, 'get_a_code/7').split('##')[-1]) \
            if '##' not in class_id(m, 0, 'get_a_code/7') else class_id(m, 0, 'get_a_code/7')
        kind, sort = K.deref(m.x[1]), K.deref(m.x[2])
        name, arity = K.deref(m.x[3]), K.deref(m.x[4])
        if kind not in (K.Atom('i'), K.Atom('c')) or sort != K.Atom('m') or \
                not isinstance(name, K.Atom) or not isinstance(arity, int):
            raise K.Refusal('simpos', 'library get_a_code/7 on %r %r %r %r' % (kind, sort, name, arity))
        if not cid or cid not in m.lib.templates:
            return m.fail()
        section = 'instance' if kind == K.Atom('i') else 'class'
        found = m.lib.send(m.lib.build(cid), section, name.name, arity)
        return m.proceed() if found is not None and found.primaries else m.fail()

    models[(L, 'class', 'get_a_code', 7)] = get_a_code

    def expand_goals(m):
        """:expand_goals(Expander, Goals0, ^Goals) -- GOG (IFS No.52,
        2026-12-10).  INTERPOLATED (selector and arguments USAGE
        librarian.md's esp_macro_expander row, PRINTED-INTERFACE TM-388
        p102-105; the held callers read a data file with gett/2 and expand
        it, GOG TEJYUNGI.ESP:17-22, PLAYSLOT.ESP:52-56, PBM_CMD.ESP:40-44);
        body OURS: a term with no macro form in it is its own expansion
        (INFERENCE: the system macros are the operator forms, program-e.tex
        §7 table, and `#`).  A term holding an operator-functor structure
        (`X+Y`, `A:=B`, `#C`, `X mod Y`, ...) is refused: the expansion of
        a macro is not stood in.  GOG's joseki.dat, joseki13ro.dat,
        joseki9ro.dat hold none (checked: their only symbol is a number's
        sign)."""
        seen = []

        def macro_form(t, depth=0):
            t = K.deref(t)
            if depth > 100000:
                return 'over 100000 deep'
            while isinstance(t, K.Cons):
                r = macro_form(t.args[0], depth + 1)
                if r:
                    return r
                t = K.deref(t.args[1])
            if isinstance(t, K.Vec) and t.args:
                f = K.deref(t.args[0])
                if isinstance(f, K.Atom) and (f.name in ('mod', 'div') or
                                              not any(c.isalnum() or c == '_' for c in f.name)):
                    return f.name
                for a in t.args[1:]:
                    r = macro_form(a, depth + 1)
                    if r:
                        return r
            return None
        del seen
        why = macro_form(m.x[0])
        if why:
            raise K.Refusal('simpos', 'esp_macro_expander expand_goals/3: a macro form %s/.. '
                            '(the expansion not stood in)' % why)
        return m.proceed() if m.unify(m.x[1], m.x[0]) else m.fail()

    models[('simpos##esp_macro_expander', 'instance', 'expand_goals', 3)] = expand_goals
    models[(L, 'class', 'get_class_id_in_package', 6)] = get_class_id_in_package
    models[(L, 'class', 'catalogue_class', 2)] = catalogue_class
    models[(L, 'class', 'make_class_template_from_internal_format', 4)] = \
        make_class_template_from_internal_format
    models[(L, 'class', 'abolish_class_object', 2)] = abolish_class_object
    models[(L, 'class', 'update_class_source_file', 4)] = update_class_source_file
    models[(L, 'class', 'register', 2)] = register
    models[(L, 'class', 'catalogued', 2)] = catalogued
    models[(L, 'class', 'compile', 2)] = compile_
    models[(L, 'class', 'source', 3)] = source


# the section words of a class definition read as infix operators between
# its parts (`... ; local :- dynamic(data/2); end`, read as
# {local, Before, After}); OURS from the term the held reader gives
SECTIONS = ('instance', 'local')


def class_term_text(K, name, body):
    """The ESP source text of the class NAME whose definition, read as a
    term, is BODY (the third argument of {class, {has, Name, Body}}).
    PAPYRUS (IFS No.23, 2026-12-10, owner decision 1).  OURS throughout:
    SIMPOS's library made its internal format from the term directly
    (lost); here the term is written back as text, a part per line and
    `;` after each (the held layout, library.esp.1:148-154), a section word
    (`instance`, `local`) on a line of its own, the atom `end` last as
    `end.`; each part written by psi/simpos_files.unparse (the ESP system
    operators at priority 1200; every variable named A, B, ..., as putt/2
    names them, once for the whole class: a clause's variables are its
    own either way)."""
    import simpos_files

    parts = []

    def walk(t):
        t = K.deref(t)
        if isinstance(t, K.Vec) and len(t.args) == 2 and K.deref(t.args[0]) == K.Atom(';'):
            # `X ;` right before a section word reads as a one-argument `;`
            # (the term given: `{;, {:-, ...}}` before `local`)
            walk(t.args[1])
            return
        if isinstance(t, K.Vec) and len(t.args) == 3 and isinstance(K.deref(t.args[0]), K.Atom):
            f = K.deref(t.args[0]).name
            if f == ';':
                walk(t.args[1])
                walk(t.args[2])
                return
            if f in SECTIONS:
                walk(t.args[1])
                parts.append(f)
                walk(t.args[2])
                return
        if isinstance(t, K.Vec) and len(t.args) == 2 and K.deref(t.args[0]) in [K.Atom(w) for w in SECTIONS]:
            # KWIC (IFS No.47, 2026-12-12): a section word right after a
            # `;` reads as a prefix operator, `... ; local Local`, the
            # term {local, Local} (dbD_Maker's index classes, kwic-esp
            # dbDM.esp:1452 `:collect(...) :- {...}; local Local`).  The
            # same section; an addition (before, refused as no `end`)
            parts.append(K.deref(t.args[0]).name)
            walk(t.args[1])
            return
        parts.append(t)

    walk(body)
    if not parts or not (isinstance(parts[-1], K.Atom) and parts[-1].name == 'end'):
        raise K.Refusal('simpos', 'library: class term %s does not end with `end`' % name)
    names = simpos_files.putt_names(K, body, [])
    lines = ['class %s has' % name]
    for p in parts[:-1]:
        if isinstance(p, str):
            lines.append(p)
        else:
            lines.append('    %s;' % simpos_files.unparse(K, p, 1200, 'library', names))
    lines.append('end.')
    return '\n'.join(lines) + '\n'


def simpos_text(s):
    """The ASCII text of a kl0 string of SIMPOS text codes (newline 0x000a)."""
    import simpos_fs
    return simpos_fs.text_of(s.codes())


def source_text(s):
    """simpos_text, with each two-byte JIS code (written <hhhh> there) as
    its character, for psi/espc.py's reader, which reads a source's kanji
    as characters and encodes them back by espc.jis_code (a code that does
    not come back the same stays <hhhh>).  txtstrct (IFS No.49,
    2026-12-08): the .mor file make_wmdata catalogues is a class whose
    facts hold kanji atoms (`[[ジョギング,meisi,_], ...]`); OURS"""
    import espc

    def one(mt):
        w = int(mt.group(1), 16)
        try:
            c = bytes([(w >> 8) | 0x80, (w & 255) | 0x80]).decode('euc_jp')
            if len(c) == 1 and espc.jis_code(c) == w:
                return c
        except (UnicodeDecodeError, espc.CompileRefusal):
            pass
        return mt.group(0)
    return re.sub(r'<([0-9a-f]{4})>', one, simpos_text(s))


def cells_as_chars(text):
    """TEXT (simpos_fs.text_of's form) with each two-byte cell <hhhh> as
    its character, as source_text does.  KWIC (IFS No.47, 2026-12-12): a
    class made as a TERM whose atoms are kanji (dtCompiler's declaration
    table, `features([品詞, ...])`) is written by class_term_text with
    the cells; espc reads the characters.  OURS"""
    import espc

    def one(mt):
        w = int(mt.group(1), 16)
        try:
            c = bytes([(w >> 8) | 0x80, (w & 255) | 0x80]).decode('euc_jp')
            if len(c) == 1 and espc.jis_code(c) == w:
                return c
        except (UnicodeDecodeError, espc.CompileRefusal):
            pass
        return mt.group(0)
    return re.sub(r'<([0-9a-f]{4})>', one, text)
