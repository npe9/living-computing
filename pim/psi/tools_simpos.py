"""kl0 models (Python) for the SIMPOS tools rebuilt 2026-12-10: the file
manipulator (psi/standin/file_manipulator.esp) and the Librarian's
further commands (psi/standin/librarian_commands.esp).  Stand-ins, NOT
SIMPOS: the
programs are lost.  Each model's grade is in LABELS; the class bodies
they serve label themselves.  Installed from the end of
psi/apps_simpos.py install() (one line; psi/kl0.py is not edited).
psi/readme/simpos_tools.md describes the programs.

The file tree is psi/simpos_fs.py's (OURS): a directory's `entries` are
{Name, Node} (psi/simpos_files.py's representation), a file a
simpos##binary_file with `name`, `version`, `size`, `contents` (SIMPOS
text codes, newline 0x000a), `full_name`, `directory`.
"""
import re

LABELS = {
    ('simpos##library', 'class', 'get_class_descriptor', 6):
        'INTERPOLATED (selector and argument places HELD COPY ds_bep.esp save_one/2, load_one1/3 '
        '`:get_class_descriptor(#library,Class,_,_,Class_id,CD)`, failing for a class not catalogued (the copy\'s '
        'next clause prints "not catalogued"); body OURS: the id \'pkg##name\' of a catalogued or loaded class and '
        'a new simpos##class_descriptor holding it; the two unnamed places left unbound)',
    ('simpos##class_descriptor', 'instance', 'check_info', 2):
        'INTERPOLATED (selector HELD COPY ds_bep.esp save_one_sub/3 `:check_info(CD,template)`; kinds as '
        'library check_info/3, librarian.md §3.2; body OURS: template = the class catalogued with its text '
        '(psi/librarian_simpos.py\'s catalogue), object = loaded, template_file = a file Save wrote)',
    ('simpos##class_descriptor', 'instance', 'write_class_template', 1):
        'INTERPOLATED (selector HELD COPY ds_bep.esp write_class_template/3, sent to CD under catch/5; the '
        'file >sys>library>Pkg>template>Class.template COPY ds_bep.esp:2364-2378, librarian.md §3.8; a new '
        'version each save INFERENCE, TR-524 PDF p9; body OURS: the file holds the class\'s catalogued text, '
        'as the template model holds it, psi/librarian_simpos.py make_class_template_from_internal_format)',
    ('simpos##library', 'class', 'check_info', 3):
        'INTERPOLATED (kl0\'s library_check_info, psi/kl0.py, wrapped: kind template_file now succeeds for a '
        'class whose template file Save wrote, HELD COPY ds_bep.esp load_one_sub/4 `:check_info(#library,'
        'Class_id,template_file)` before `Loading <id>...`; every other answer kl0\'s; OURS wrapper, put in the '
        'machine\'s own model table when Save first writes a template file there, templates_seen/1)',
    ('simpos##library', 'class', 'abolish', 2):
        'INTERPOLATED (selector HELD COPY ds_bep.esp load_one_sub/4 `(:abolish(#library,Class_id),!;true)` '
        'before a load, and abolish/1\'s loop; body OURS: the class taken out of the machine\'s library, its '
        'catalogue entry left without an object)',
    ('simpos##library', 'class', 'make_class_template', 2):
        'INTERPOLATED (selector HELD COPY ds_bep.esp make_class_template/3 `:catch(UT!process,"Skip this '
        'class",#library,make_class_template,{Class_id})`; body OURS: the class\'s newest template file read '
        'back into its catalogue entry (the text the template is), its object made after by the copy\'s '
        'make_class_objects/2, i.e. as_class_maker make_all_classes/2 and library register/2; no file: fails, '
        'and the copy prints "Load <id> failed.")',
    ('spec_ds##library_utility', 'instance', 'remove_discordant_class', 2):
        'INTERPOLATED (selector HELD COPY ds_bep.esp save_one_sub/3; "discordant" a class catalogued from a '
        'remote or FDD copy, librarian.md §3.8; body OURS: no such class here, so nothing to remove)',
    ('simpos##process', 'instance', 'catch', 5):
        'INTERPOLATED (selector and arguments HELD COPY ds_bep.esp `:catch(UT!process,string#"Skip this '
        'class",Obj,Method,{Args})`, write_class_template/3 and make_class_template/3; the form of process '
        'catch/8 (standin/process.esp) without its abort goal; body OURS: as catch/8, the goal run, no throw '
        'modelled)',
    ('spec_ds##library_utility', 'instance', 'make_package', 3):
        'INTERPOLATED (selector and arguments USAGE gog-esp cgscmp.com:4 `make_package(Pkg,Env)`, a command '
        'list item the held command/2 sends to the library_utility, librarian.md §5.2; body PAPYRUS\'s model '
        'of the stand-in library_utility\'s make_package/3, psi/librarian_simpos.py, OURS)',
    ('spec_ds##library_utility', 'instance', 'use_package', 2):
        'INTERPOLATED (selector USAGE gog-esp cgscmp.com:6 `use_package(Pkg)`, a command-list item, '
        'librarian.md §5.2 "= set_package/2, INFERENCE"; the held reader\'s own use_package special term sets '
        'the package the same way, ds_bep.esp:1033-1035; body OURS: the Librarian process\'s package set '
        '(process set_package/2), so the files catalogued next go there; an unknown package fails)',
    ('spec_ds##library_utility', 'instance', 'mumble', 3):
        'INTERPOLATED (selector and arguments HELD COPY ds_bep.esp, ten sends `:mumble(UT,string#"illegal '
        'definition :\\n\\q",[Term])` and the like, beside the copy\'s own putf/3 of the same form; which '
        'nature defines it is not held; body OURS: the message written as the copy\'s putf/3 writes)',
    ('simpos##librarian_commands', 'class', 'type_is', 3):
        'OURS (selector and body: the last `.` part of a file name, a version number aside, equals the '
        'type given; librarian.md §5.1 "a file of type com")',
    ('simpos##librarian_commands', 'class', 'class_lines', 2):
        'OURS (selector and body: the Classes command\'s lines, `Package: <name>` then one indented '
        'class name a line, for each package a class was catalogued into this session (the user\'s, '
        'not the boot-loaded ones), in name order)',
    ('simpos##librarian_commands', 'class', 'package_lines', 2):
        'OURS (selector and body: the Info command\'s lines, `Package: <name> (<n> classes)` per package, '
        'name order, the system\'s own packages simpos and spec_ds left out)',
    # the Librarian's Check, Uncompile, Delete and Predicates (2026-12-13,
    # standin/librarian_commands.esp and librarian_delete.esp)
    ('simpos##library', 'class', 'compiled', 2):
        'OURS (selector and body: the class\'s object runs compiled code, i.e. the catalogue entry is marked '
        '`compiled` by Compile, psi/librarian_simpos.py compile_, and not unmarked by Uncompile since; the '
        'Check screen\'s line under `object` SCREENSHOT TM-181 p4 `   compiled`)',
    ('simpos##library', 'class', 'uncompile', 2):
        'INTERPOLATED (the library side of the Librarian\'s Uncompile: "Compile and Uncompile switch a class '
        'between interpretive and compiled code" PROSE TM-181 p4, librarian.md §2.2; the held library_utility '
        'uncompile/2 is an empty stub in the copy, ds_bep.esp:3359; selector OURS, as compile/2\'s; body OURS: '
        'the catalogue entry\'s `compiled` mark cleared, the object left as it is (kl0 runs every class '
        'compiled: no interpreter of class code is modelled, psi/readme/simpos_shell.md open decision 2); a '
        'class not catalogued fails)',
    ('simpos##librarian_version', 'instance', 'check', 3):
        'INTERPOLATED (the held library_utility in spec_ds answers check/3 through one of its unheld natures; '
        'librarian_version, "version and timestamp handling", librarian.md §2.3, INFERENCE; selector, argument '
        'places and the four nine-character labels as PAPYRUS\'s model of library_utility check/3, '
        'psi/librarian_simpos.py check3: USAGE papyrus library.esp.1:84-104, labels SCREENSHOT TM-181 p4; body '
        'OURS: per class [{"source   ", S}, {"template ", S}, {"  file   ", S}, {"object   ", S}], each `present` '
        'or `none`: source present when the class was catalogued from a file, template when it is catalogued, '
        'file when Save wrote its template file (>sys>library>Pkg>template), object when it is loaded; TM-181 '
        'prints dates there, no clock date is kept here)',
    ('simpos##library', 'class', 'forget', 2):
        'INTERPOLATED (selector INFERENCE from the 5.0 Librarian\'s Delete submenu item `Forget`, IPSJ 118681 '
        'Fig.2, librarian.md §4.3; body OURS: the class\'s catalogue entry (its template here) dropped, so the '
        'library no longer lists it; the object is abolish/2\'s)',
    ('simpos##library', 'class', 'get_predicates_with_information', 4):
        'INTERPOLATED (selector and argument places USAGE examds wb_lib/astret.esp:34-44 `:get_predicates_with_'
        'information(#library,Id,l,^List)`, elements `{Name, Arity, Category, Code}`, librarian.md §2.2 "A second, '
        'class-id form"; category `l` local INFERENCE there, `c` class and `i` instance INFERENCE here; body OURS: '
        'the loaded class\'s own predicates of that kind from its template (psi/librarian.py), in name order, '
        'Category the kind given, Code 0 (no code object is modelled); a class not loaded fails)',
    # CIL (2026-12-15): the SPEC module manager makes an "esp module" of
    # an ESP class from the library (cil ms_mdm.esp make_esp_module/2,
    # :2121-2137, HELD USAGE)
    ('simpos##library', 'class', 'get_all_predicates_with_information', 4):
        'INTERPOLATED (selector and argument places USAGE cil ms_mdm.esp:2131 `:get_all_predicates_with_'
        'information(#library,Class_id,i,All_methods)`; each element of the answer a two-element list whose '
        'second is a list of `{Predicate,Arity,_,_}` (set_esp_views/2 :2139-2143, set_esp_view/2 :2145-2157); '
        'INFERENCE: one element per class of the class\'s order (itself first, then what it inherits), the first '
        'the class id `pkg##name`, the second that class\'s own predicates as get_predicates_with_information/4 '
        'gives them; body OURS)',
    ('simpos##library', 'class', 'get_direct_superclasses', 3):
        'INTERPOLATED (selector and argument places USAGE cil ms_mdm.esp:2136 `:get_direct_superclasses('
        '#library,Class_id,Class_ids)`, each element then given to get_class_id/5 (:2138-2140); INFERENCE: the '
        'natures the class names, in their order, each the atom `pkg##name`; body OURS: the template\'s natures '
        'after itself)',
    ('simpos##library', 'class', 'get_class_id', 5):
        'INTERPOLATED (selector and argument places USAGE cil ms_mdm.esp:2165 `:get_class_id(#library,'
        'Capsule_name,Module_name,Class_id,_)` on an element of get_direct_superclasses/3, then compared with '
        '`Capsule_name##Module_name`; INFERENCE: the package and the name of the class id (an atom `pkg##name`, '
        'a bare name resolved as class_id_of does, or a \'##\'(P,N) term); the fifth argument is not bound (its '
        'meaning UNKNOWN); body OURS)',
    # the file manipulator (psi/standin/file_manipulator.esp; its head
    # gives the sources)
    ('simpos##pattern_editor', 'class', 'load_editor', 1):
        'OURS (selector and body: the reconstructed font editor, psi/font_editor.py, put on the machine the first '
        'time, as :load_held(#librarian) does the held Librarian)',
    ('simpos##file_manipulator', 'class', 'home', 2):
        'OURS (selector and body: the directory the manipulator lists first, the user\'s home '
        '>sys>user>pmpsi, psi/simpos_fs.py ME)',
    ('simpos##file_manipulator', 'class', 'listing', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7 SCREENSHOT: one file a line as NAME.TYPE.VERSION in '
        'character-code order) + INFERENCE (a directory as `NAME>`, no held page shows one); the rows '
        '{Label, FullName, file|directory} OURS',
    ('simpos##file_manipulator', 'class', 'parent_path', 3):
        'INFERENCE (TM-134 p71 names `parent`; the directory above, `>` at the top); body OURS',
    ('simpos##file_manipulator', 'class', 'renamed', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114016 rename "change the file name"); body OURS: the name '
        'changed in the same directory, the version kept unless a file of that name has it, a name '
        'holding > * ? : or a space refused',
    ('simpos##file_manipulator', 'class', 'copied', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114016 copy; TM-229 p8); body OURS: a new version of the '
        'destination, a name in the same directory or a full path, with the source\'s codes',
    ('simpos##file_manipulator', 'class', 'appended', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114016 append "merge files"); body OURS: a new version of the '
        'destination holding its newest version\'s codes then the source\'s',
    ('simpos##file_manipulator', 'class', 'made_directory', 3):
        'INFERENCE (TM-134 p71 names `make`); body OURS: a directory of that name in the listed one',
    ('simpos##file_manipulator', 'class', 'word_count', 5):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7, TM-229 p8 name word count); the counts OURS: '
        'newline-ended lines, blank-separated words, characters (codes)',
    ('simpos##file_manipulator', 'class', 'dump_lines', 3):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 114016 dump "output in hexadecimal"); form OURS: the first 64 '
        '16-bit codes, eight a line after the byte offset',
    ('simpos##file_manipulator', 'class', 'found_lines', 5):
        'RECONSTRUCTED-FROM-MANUAL (IPSJ 36239 p7, TM-229 p8 name pattern search); a string, `*` any characters '
        'within a line INFERENCE; the lines `<number> : <line>` and an empty pattern failing OURS',
    ('simpos##file_manipulator', 'class', 'yes', 2):
        'INFERENCE (kappa2 KFILMP.ESP read_yes_with_message, :915-925, a Y or y); OURS: y or yes, any case',
}

SYSTEM_PACKAGES = ('simpos', 'spec_ds')


def install(models, K):
    """Add this module's models to kl0's SIMPOS_MODELS (every key new)."""
    import simpos_fs as FS

    new = {}

    def text(t):
        t = K.deref(t)
        return FS.text_of(t.codes()) if isinstance(t, K.Str) else None

    def string_list(m, lines):
        out = K.NIL
        for s in reversed(lines):
            out = K.Cons(K.Str(s), out)
        return out

    def type_is(m):
        """:type_is(#librarian_commands, File, Type) -- LABELS"""
        f, t = text(m.x[0]), text(m.x[1])
        if f is None or t is None:
            return m.fail()
        base = re.sub(r'\.\d+$', '', f.rsplit('>', 1)[-1].rsplit(':', 1)[-1])
        typ = base.rsplit('.', 1)[1] if '.' in base else ''
        return m.proceed() if typ.lower() == t.lower() else m.fail()

    def by_package(m):
        """{package: [class name]} of the classes the library holds,
        loaded (m.lib) or catalogued (librarian_simpos m.catalogue)"""
        out = {}
        ids = set(m.lib.templates) | set(getattr(m, 'catalogue', {}))
        for cid in ids:
            if '##' not in cid:
                continue
            p, c = cid.split('##', 1)
            out.setdefault(p, set()).add(c)
        for p in m.lib.packages:
            out.setdefault(p, set())
        return {p: sorted(cs) for p, cs in out.items()}

    def class_lines(m):
        """:class_lines(#librarian_commands, ^Lines) -- LABELS"""
        user = {c.split('##', 1)[0] for c in getattr(m, 'catalogue', {}) if '##' in c}
        lines = []
        for p, cs in sorted(by_package(m).items()):
            if p in SYSTEM_PACKAGES or p not in user:
                continue
            lines.append('Package: %s' % p)
            lines.extend('    %s' % c for c in cs)
        return m.proceed() if m.unify(m.x[0], string_list(m, lines)) else m.fail()

    def package_lines(m):
        """:package_lines(#librarian_commands, ^Lines) -- LABELS"""
        lines = []
        for p, cs in sorted(by_package(m).items()):
            if p in SYSTEM_PACKAGES:
                continue
            lines.append('Package: %s (%d classes)' % (p, len(cs)))
        return m.proceed() if m.unify(m.x[0], string_list(m, lines)) else m.fail()

    def mumble(m):
        """:mumble(UT, Format, Args) -- LABELS"""
        return m.dispatch(K.deref(m.x[2]), 'putf', 3)

    new[('spec_ds##library_utility', 'instance', 'mumble', 3)] = mumble

    # make_package/3 as the stand-in library_utility's (PAPYRUS's model,
    # psi/librarian_simpos.py), for the held library_utility the Librarian
    # runs: a command list's make_package(Pkg, Env) (gog-esp cgscmp.com:4)
    new[('spec_ds##library_utility', 'instance', 'make_package', 3)] = \
        models[('simpos##library_utility', 'instance', 'make_package', 3)]

    def use_package(m):
        """:use_package(UT, Package) -- LABELS"""
        pkg = K.deref(m.x[0])
        if not isinstance(pkg, K.Atom) or pkg.name not in set(m.lib.packages) | {'user'}:
            return m.fail()
        proc = K.deref(m.get_slot(K.deref(m.x[1]), 'process'))
        m.x[0], m.x[1] = pkg, proc
        return m.dispatch(proc, 'set_package', 2)

    new[('spec_ds##library_utility', 'instance', 'use_package', 2)] = use_package

    # -- Save and Load: the template file (librarian.md §3.8) ----------------

    def catalogue(m):
        if not hasattr(m, 'catalogue'):
            m.catalogue = {}
        return m.catalogue

    def class_id_of(m, t):
        """'pkg##name' for an atom (bare or qualified) or a '##'(P, N)
        term; a bare name the one catalogued or loaded class of that name,
        the user package's first (librarian_simpos entry_named's rule)"""
        t = K.deref(t)
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom('##'):
            p, n = K.deref(t.args[1]), K.deref(t.args[2])
            if isinstance(p, K.Atom) and isinstance(n, K.Atom):
                t = K.Atom('%s##%s' % (p.name, n.name))
        if not isinstance(t, K.Atom):
            return None
        known = set(catalogue(m)) | set(m.lib.templates)
        if '##' in t.name:
            return t.name if t.name in known else None
        hits = sorted(c for c in known if c.split('##', 1)[-1] == t.name)
        if len(hits) > 1:       # 2026-12-26: the default package's first
            import librarian50
            cur = '%s##%s' % (librarian50.process_package(m, K), t.name)
            if cur in hits:
                return cur
        own = [c for c in hits if c.startswith('user##')]
        return own[0] if own else (hits[0] if len(hits) == 1 else None)

    def template_dir(cid):
        return '>sys>library>%s>template' % cid.split('##', 1)[0]

    def lookup(m, path):
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        return m.fs_lookup(root, path, 0)

    def made_dir(m, path):
        d = lookup(m, path)
        if d is not None:
            return d
        parent, name = path.rsplit('>', 1)
        p = made_dir(m, parent)
        d = K.new_instance(m.lib, 'simpos##directory', m)
        m.set_slot(d, 'name', K.Str(name))
        m.set_slot(d, 'full_name', K.Str(path))
        m.set_slot(d, 'entries', K.NIL)
        m.set_slot(d, 'parent', p)
        m.set_slot(p, 'entries', K.Cons(K.Vec([K.Str(name), d]), m.get_slot(p, 'entries')))
        return d

    def files_named(m, d, name):
        """[(version, file)] of the entries NAME of directory D"""
        out, t = [], K.deref(m.get_slot(d, 'entries'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            t = K.deref(t.args[1])
            if text(e.args[0]) == name:
                f = K.deref(e.args[1])
                if isinstance(f, K.Instance) and f.cid == 'simpos##binary_file':
                    out.append((K.deref(m.get_slot(f, 'version')), f))
        return sorted(out, key=lambda vf: vf[0])

    def template_file(m, cid):
        """the newest template file of CID, or None"""
        d = lookup(m, template_dir(cid))
        if d is None:
            return None
        fs = files_named(m, d, cid.split('##', 1)[1] + '.template')
        return fs[-1][1] if fs else None

    def get_class_descriptor(m):
        """:get_class_descriptor(#library, Class, _, _, ^Id, ^CD) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        if cid is None:
            return m.fail()
        cd = K.new_instance(m.lib, 'simpos##class_descriptor', m)
        m.set_slot(cd, 'id', K.Atom(cid))
        return m.proceed() if m.unify(m.x[3], K.Atom(cid)) and m.unify(m.x[4], cd) else m.fail()

    def cd_id(m, i):
        return K.deref(m.get_slot(K.deref(m.x[i]), 'id')).name

    def cd_check_info(m):
        """:check_info(CD, Kind) -- LABELS"""
        kind = K.deref(m.x[0])
        cid = cd_id(m, 1)
        if kind == K.Atom('template'):
            e = catalogue(m).get(cid)
            ok = (e is not None and e.get('text') is not None)
        elif kind == K.Atom('object'):
            ok = cid in m.lib.templates
        elif kind == K.Atom('template_file'):
            ok = template_file(m, cid) is not None
        else:
            raise K.Refusal('simpos', 'class_descriptor check_info/2 kind %r' % (kind,))
        return m.proceed() if ok else m.fail()

    def write_class_template(m):
        """:write_class_template(CD) -- LABELS"""
        import tutorial
        cid = cd_id(m, 0)
        e = catalogue(m).get(cid)
        if e is None or e.get('text') is None:
            return m.fail()
        d = made_dir(m, template_dir(cid))
        name = cid.split('##', 1)[1] + '.template'
        old = files_named(m, d, name)
        v = old[-1][0] + 1 if old else 1
        f = K.new_instance(m.lib, 'simpos##binary_file', m)
        codes = tutorial.file_codes(e['text'])
        m.set_slot(f, 'name', K.Str(name))
        m.set_slot(f, 'version', v)
        m.set_slot(f, 'size', 2 * len(codes))
        m.set_slot(f, 'full_name', K.Str('%s>%s.%d' % (template_dir(cid), name, v)))
        m.set_slot(f, 'directory', d)
        s = K.Str('')
        s.set_codes(codes)
        m.set_slot(f, 'contents', s)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
        e['saved'] = v
        templates_seen(m)
        return m.proceed()

    def templates_seen(m):
        """from the first template file Save writes on, this machine's
        library check_info/3 is library_check_info below (a copy of the
        model table for this machine only: kl0's table, and every other
        session's, keep kl0's own check_info)"""
        key = ('simpos##library', 'class', 'check_info', 3)
        if m.models.get(key) is not library_check_info:
            m.models = dict(m.models)
            m.models[key] = library_check_info

    old_check_info = models[('simpos##library', 'class', 'check_info', 3)]

    def library_check_info(m):
        """:check_info(#library, Id, template_file) -- LABELS; every other
        case kl0's own library_check_info (psi/kl0.py), unchanged"""
        name, kind = K.deref(m.x[0]), K.deref(m.x[1])
        if kind == K.Atom('template_file') and isinstance(name, K.Atom):
            cid = class_id_of(m, name)
            if cid is not None and template_file(m, cid) is not None:
                return m.proceed()
        return old_check_info(m)

    def abolish(m):
        """:abolish(#library, Id) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        if cid is None:
            return m.fail()
        lib = m.lib
        if cid in lib.templates:
            t = lib.templates.pop(cid)
            info = lib.packages.get(t.package)
            if info and cid in info['classes']:
                info['classes'].remove(cid)
            if hasattr(m, 'codes'):
                m.codes.pop(cid, None)
        e = catalogue(m).get(cid)
        if e is not None:
            e['object'] = False
        return m.proceed()

    def make_class_template(m):
        """:make_class_template(#library, Id) -- LABELS"""
        import librarian_simpos
        cid = class_id_of(m, m.x[0])
        f = template_file(m, cid) if cid is not None else None
        if f is None:
            return m.fail()
        src = FS.text_of(K.deref(m.get_slot(f, 'contents')).codes())
        e = catalogue(m).setdefault(cid, dict(text=None, file=None, version=None, object=False))
        e['text'] = src
        e['source'] = K.deref(m.get_slot(f, 'contents')).codes()
        e['loaded_from'] = FS.text_of(K.deref(m.get_slot(f, 'full_name')).codes())
        e['object'] = False
        return m.proceed()

    def remove_discordant_class(m):
        """:remove_discordant_class(UT, Id) -- LABELS"""
        return m.proceed()

    def process_catch5(m):
        """:catch(Process, Name, Object, Method, Args) -- LABELS"""
        name, obj, meth, args = m.x[0], m.x[1], m.x[2], m.x[3]
        m.x[0], m.x[1], m.x[2] = meth, args, obj
        return m.refute()

    L = 'simpos##library'
    new[(L, 'class', 'get_class_descriptor', 6)] = get_class_descriptor
    new[(L, 'class', 'abolish', 2)] = abolish
    new[(L, 'class', 'make_class_template', 2)] = make_class_template
    new[('simpos##class_descriptor', 'instance', 'check_info', 2)] = cd_check_info
    new[('simpos##class_descriptor', 'instance', 'write_class_template', 1)] = write_class_template
    new[('spec_ds##library_utility', 'instance', 'remove_discordant_class', 2)] = remove_discordant_class
    new[('simpos##process', 'instance', 'catch', 5)] = process_catch5

    # -- the file manipulator's file operations -----------------------------

    def str_arg(m, i):
        s = text(m.x[i])
        if s is None:
            raise K.Refusal('unbound argument' if isinstance(K.deref(m.x[i]), K.Var) else 'simpos',
                            'file_manipulator: argument %d %r' % (i, K.deref(m.x[i])))
        return s

    def entries(m, d):
        out, t = [], K.deref(m.get_slot(d, 'entries'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            out.append((text(e.args[0]), K.deref(e.args[1])))
            t = K.deref(t.args[1])
        return out

    def is_dir(node):
        return isinstance(node, K.Instance) and node.cid == 'simpos##directory'

    def home(m):
        """:home(#file_manipulator, ^Path) -- LABELS"""
        return m.proceed() if m.unify(m.x[0], K.Str(FS.ME)) else m.fail()

    def listing(m):
        """:listing(#file_manipulator, Path, ^Rows) -- LABELS"""
        path = str_arg(m, 0)
        d = lookup(m, path)
        if not is_dir(d):
            return m.fail()
        rows = []
        for name, node in entries(m, d):
            if is_dir(node):
                rows.append(('%s>' % name, '%s>%s' % (path.rstrip('>'), name), 'directory'))
            elif isinstance(node, K.Instance):
                v = K.deref(m.get_slot(node, 'version'))
                rows.append(('%s.%d' % (name, v), text(m.get_slot(node, 'full_name')), 'file'))
        rows.sort(key=lambda r: [ord(c) for c in r[0]])
        out = K.NIL
        for lab, full, kind in reversed(rows):
            out = K.Cons(K.Vec([K.Str(lab), K.Str(full), K.Atom(kind)]), out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    def parent_path(m):
        """:parent_path(#file_manipulator, Path, ^Parent) -- LABELS"""
        path = str_arg(m, 0).rstrip('>')
        parent = path.rsplit('>', 1)[0] if '>' in path else ''
        return m.proceed() if m.unify(m.x[1], K.Str(parent or '>')) else m.fail()

    def file_at(m, full):
        """(directory, file) of a full name `...>NAME.V`; None when none"""
        base = full.rsplit('>', 1)
        if len(base) != 2:
            return None
        d = lookup(m, base[0] or '>')
        mt = re.match(r'(.*)\.(\d+)$', base[1])
        if not is_dir(d) or not mt:
            return None
        for v, f in files_named(m, d, mt.group(1)):
            if v == int(mt.group(2)):
                return d, f
        return None

    def destination(m, d, to):
        """(directory, name) a copy or rename goes to: a full path, or a
        name in directory D"""
        if '>' in to:
            dd = lookup(m, to.rsplit('>', 1)[0] or '>')
            return (dd, to.rsplit('>', 1)[1]) if is_dir(dd) else None
        return d, to

    def new_file(m, d, name, codes):
        dpath = text(m.get_slot(d, 'full_name'))
        old = files_named(m, d, name)
        v = old[-1][0] + 1 if old else 1
        f = K.new_instance(m.lib, 'simpos##binary_file', m)
        m.set_slot(f, 'name', K.Str(name))
        m.set_slot(f, 'version', v)
        m.set_slot(f, 'size', 2 * len(codes))
        m.set_slot(f, 'full_name', K.Str('%s>%s.%d' % (dpath.rstrip('>'), name, v)))
        m.set_slot(f, 'directory', d)
        s = K.Str('')
        s.set_codes(list(codes))
        m.set_slot(f, 'contents', s)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
        return f

    def codes_of(m, f):
        c = K.deref(m.get_slot(f, 'contents'))
        return list(c.codes()) if isinstance(c, K.Str) else None

    def renamed(m):
        """:renamed(#file_manipulator, Full, NewName) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        new = str_arg(m, 1).strip()
        if hit is None or not new or any(c in new for c in '>*?: '):
            return m.fail()
        d, f = hit
        dest = destination(m, d, new)
        if dest is None or dest[0] is not d:
            return m.fail()
        name = re.sub(r'\.\d+$', '', dest[1])
        keep = []
        for e in [K.deref(x) for x in _items(m.get_slot(d, 'entries'))]:
            keep.append(K.Vec([K.Str(name), f]) if K.deref(e.args[1]) is f else e)
        v = K.deref(m.get_slot(f, 'version'))
        old = files_named(m, d, name)
        if any(ov == v for ov, _f in old):
            v = old[-1][0] + 1
        out = K.NIL
        for e in reversed(keep):
            out = K.Cons(e, out)
        m.set_slot(d, 'entries', out)
        m.set_slot(f, 'name', K.Str(name))
        m.set_slot(f, 'version', v)
        m.set_slot(f, 'full_name', K.Str('%s>%s.%d' % (text(m.get_slot(d, 'full_name')).rstrip('>'), name, v)))
        return m.proceed()

    def _items(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(t.args[0])
            t = K.deref(t.args[1])
        return out

    def copied(m):
        """:copied(#file_manipulator, Full, To) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        to = str_arg(m, 1).strip()
        if hit is None or not to:
            return m.fail()
        codes = codes_of(m, hit[1])
        dest = destination(m, hit[0], to)
        if codes is None or dest is None:
            return m.fail()
        new_file(m, dest[0], re.sub(r'\.\d+$', '', dest[1]), codes)
        return m.proceed()

    def appended(m):
        """:appended(#file_manipulator, Full, To) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        to = str_arg(m, 1).strip()
        if hit is None or not to:
            return m.fail()
        dest = destination(m, hit[0], to)
        if dest is None:
            return m.fail()
        name = re.sub(r'\.\d+$', '', dest[1])
        old = files_named(m, dest[0], name)
        a, b = (codes_of(m, old[-1][1]) if old else []), codes_of(m, hit[1])
        if a is None or b is None:
            return m.fail()
        new_file(m, dest[0], name, a + b)
        return m.proceed()

    def made_directory(m):
        """:made_directory(#file_manipulator, Path, Name) -- LABELS"""
        path, name = str_arg(m, 0).rstrip('>'), str_arg(m, 1).strip()
        if not name or any(c in name for c in '>*?:. ') or lookup(m, path + '>' + name) is not None:
            return m.fail()
        made_dir(m, path + '>' + name)
        return m.proceed()

    def word_count(m):
        """:word_count(#file_manipulator, Full, ^Lines, ^Words, ^Chars) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        codes = codes_of(m, hit[1]) if hit else None
        if codes is None:
            return m.fail()
        s = FS.text_of(codes)
        lines = s.count('\n') + (0 if s.endswith('\n') or not s else 1)
        ok = (m.unify(m.x[1], lines) and m.unify(m.x[2], len(s.split()))
              and m.unify(m.x[3], len(codes)))
        return m.proceed() if ok else m.fail()

    def dump_lines(m):
        """:dump_lines(#file_manipulator, Full, ^Lines) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        codes = codes_of(m, hit[1]) if hit else None
        if codes is None:
            return m.fail()
        words = codes[:64]
        lines = ['%04x: %s' % (2 * i, ' '.join('%04x' % w for w in words[i:i + 8]))
                 for i in range(0, len(words), 8)]
        return m.proceed() if m.unify(m.x[1], string_list(m, lines)) else m.fail()

    def yes(m):
        """:yes(#file_manipulator, Answer) -- LABELS"""
        a = (text(m.x[0]) or '').strip().lower()
        return m.proceed() if a in ('y', 'yes') else m.fail()

    def found_lines(m):
        """:found_lines(#file_manipulator, Full, Pattern, ^Lines, ^N) -- LABELS"""
        hit = file_at(m, str_arg(m, 0))
        codes = codes_of(m, hit[1]) if hit else None
        pat = str_arg(m, 1)
        if codes is None or not pat.strip('*'):
            return m.fail()
        rx = re.compile('.*?'.join(re.escape(p) for p in pat.split('*')))
        lines = ['%d : %s' % (i, ln) for i, ln in enumerate(FS.text_of(codes).split('\n'), 1) if rx.search(ln)]
        return m.proceed() if m.unify(m.x[2], string_list(m, lines)) and m.unify(m.x[3], len(lines)) else m.fail()

    def load_editor(m):
        """:load_editor(#pattern_editor) -- LABELS"""
        if getattr(m, 'font_editor', None) is None:
            import font_editor
            made_dir(m, font_editor.FONT_DIR)       # (made here without running the machine)
            font_editor.install_program(m)
        return m.proceed()
    new[('simpos##pattern_editor', 'class', 'load_editor', 1)] = load_editor

    F = 'simpos##file_manipulator'
    new[(F, 'class', 'found_lines', 5)] = found_lines
    new[(F, 'class', 'home', 2)] = home
    new[(F, 'class', 'listing', 3)] = listing
    new[(F, 'class', 'parent_path', 3)] = parent_path
    new[(F, 'class', 'renamed', 3)] = renamed
    new[(F, 'class', 'copied', 3)] = copied
    new[(F, 'class', 'appended', 3)] = appended
    new[(F, 'class', 'made_directory', 3)] = made_directory
    new[(F, 'class', 'word_count', 5)] = word_count
    new[(F, 'class', 'dump_lines', 3)] = dump_lines
    new[(F, 'class', 'yes', 2)] = yes

    def lib_compiled(m):
        """:compiled(#library, Id) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        e = catalogue(m).get(cid) if cid else None
        return m.proceed() if e is not None and e.get('compiled') else m.fail()

    def lib_uncompile(m):
        """:uncompile(#library, Id) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        e = catalogue(m).get(cid) if cid else None
        if e is None or e.get('text') is None:
            return m.fail()
        e['compiled'] = False
        return m.proceed()

    def lib_forget(m):
        """:forget(#library, Id) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        if cid is None or cid not in catalogue(m):
            return m.fail()
        del catalogue(m)[cid]
        return m.proceed()

    def lib_predicates(m):
        """:get_predicates_with_information(#library, Id, Category, ^List) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        cat = K.deref(m.x[1])
        kinds = {'c': 'class_preds', 'i': 'instance_preds', 'l': 'locals'}
        if not isinstance(cat, K.Atom) or cat.name not in kinds:
            raise K.Refusal('unbound argument' if isinstance(cat, K.Var) else 'simpos',
                            'library get_predicates_with_information/4 category %r' % (cat,))
        if cid is None or cid not in m.lib.templates:
            return m.fail()
        t = m.lib.templates[cid]
        sels = sorted({(p.name, p.arity) for p in getattr(t, kinds[cat.name])})
        out = K.NIL
        for name, arity in reversed(sels):
            out = K.Cons(K.Vec([K.Atom(name), arity, cat, 0]), out)
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def own_predicates(m, cid, cat):
        """[{Name, Arity, Category, 0}] of class CID's own predicates of
        category CAT ('c', 'i', 'l'), in name order (lib_predicates)"""
        kinds = {'c': 'class_preds', 'i': 'instance_preds', 'l': 'locals'}
        t = m.lib.templates[cid]
        sels = sorted({(p.name, p.arity) for p in getattr(t, kinds[cat.name])})
        out = K.NIL
        for name, arity in reversed(sels):
            out = K.Cons(K.Vec([K.Atom(name), arity, cat, 0]), out)
        return out

    def lib_all_predicates(m):
        """:get_all_predicates_with_information(#library, Id, Category,
        ^[[Class, List], ...]) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        cat = K.deref(m.x[1])
        if not isinstance(cat, K.Atom) or cat.name not in ('c', 'i', 'l'):
            raise K.Refusal('unbound argument' if isinstance(cat, K.Var) else 'simpos',
                            'library get_all_predicates_with_information/4 category %r' % (cat,))
        if cid is None or cid not in m.lib.templates:
            return m.fail()
        out = K.NIL
        for c in reversed([c for c in m.lib.build(cid).order if c in m.lib.templates]):
            out = K.Cons(K.Cons(K.Atom(c), K.Cons(own_predicates(m, c, cat), K.NIL)), out)
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def lib_direct_superclasses(m):
        """:get_direct_superclasses(#library, Id, ^Ids) -- LABELS"""
        cid = class_id_of(m, m.x[0])
        if cid is None or cid not in m.lib.templates:
            return m.fail()
        out = K.NIL
        for c in reversed([c for c in m.lib.templates[cid].natures if c != cid]):
            out = K.Cons(K.Atom(c), out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    def lib_class_id(m):
        """:get_class_id(#library, ^Package, ^Name, Id, _) -- LABELS"""
        t = K.deref(m.x[2])
        if isinstance(t, K.Var):
            raise K.Refusal('unbound argument', 'library get_class_id/5 on an unbound class id')
        cid = class_id_of(m, t)
        if cid is None and isinstance(t, K.Atom) and '##' in t.name:
            cid = t.name
        if cid is None:
            return m.fail()
        p, n = cid.split('##', 1)
        return m.proceed() if m.unify(m.x[0], K.Atom(p)) and m.unify(m.x[1], K.Atom(n)) else m.fail()

    def version_check(m):
        """:check(UT, [Id], ^[Info]) of the held library_utility -- LABELS"""
        none, present = K.Atom('none'), K.Atom('present')
        out, t = [], K.deref(m.x[0])
        while isinstance(t, K.Cons):
            cid = class_id_of(m, t.args[0])
            if cid is None:
                return m.fail()
            e = catalogue(m).get(cid, {})
            rows = [('source   ', bool(e.get('file') or e.get('loaded_from'))),
                    ('template ', e.get('text') is not None),
                    ('  file   ', template_file(m, cid) is not None),
                    ('object   ', cid in m.lib.templates)]
            info = K.NIL
            for label, on in reversed(rows):
                info = K.Cons(K.Vec([K.Str(label), present if on else none]), info)
            out.append(info)
            t = K.deref(t.args[1])
        lst = K.NIL
        for info in reversed(out):
            lst = K.Cons(info, lst)
        return m.proceed() if m.unify(m.x[1], lst) else m.fail()

    new[('simpos##librarian_version', 'instance', 'check', 3)] = version_check
    new[(L, 'class', 'compiled', 2)] = lib_compiled
    new[(L, 'class', 'uncompile', 2)] = lib_uncompile
    new[(L, 'class', 'forget', 2)] = lib_forget
    new[(L, 'class', 'get_predicates_with_information', 4)] = lib_predicates
    new[(L, 'class', 'get_all_predicates_with_information', 4)] = lib_all_predicates
    new[(L, 'class', 'get_direct_superclasses', 3)] = lib_direct_superclasses
    new[(L, 'class', 'get_class_id', 5)] = lib_class_id

    C = 'simpos##librarian_commands'
    new[(C, 'class', 'type_is', 3)] = type_is
    new[(C, 'class', 'class_lines', 2)] = class_lines
    new[(C, 'class', 'package_lines', 2)] = package_lines

    for k, f in new.items():
        assert k not in models, 'tools_simpos: %r is modelled already' % (k,)
        assert k in LABELS, 'tools_simpos: %r has no label' % (k,)
        models[k] = f
    # the printer spooler (2026-12-26)
    import spooler
    spooler.install(models, K, dict(lookup=lookup, made_dir=made_dir, files_named=files_named,
                                    new_file=new_file, codes_of=codes_of))
    # hardcopy and remote print (2026-12-27)
    import printing
    printing.install(models, K, dict(lookup=lookup, made_dir=made_dir, files_named=files_named,
                                      new_file=new_file, codes_of=codes_of))
    # the magnetic tape system (2026-12-27)
    import magtape
    magtape.install(models, K, dict(lookup=lookup, made_dir=made_dir, files_named=files_named,
                                    new_file=new_file, codes_of=codes_of))
    # the system tracer, for KL0 (2026-12-27)
    import system_tracer
    system_tracer.install(models, K)
    # packages, environments and the 5.0 menus (2026-12-26)
    import librarian50
    librarian50.install(models, K, dict(
        class_id_of=class_id_of, lookup=lookup, made_dir=made_dir, files_named=files_named,
        new_file=new_file, codes_of=codes_of, template_file=template_file))
    # the one model this module wraps rather than adds (LABELS), kl0's
    # library check_info/3, is put in a machine's own model table by
    # templates_seen/1 when Save writes a template file there, not here
