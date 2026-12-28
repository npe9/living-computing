"""kl0 models (Python) for the Librarian's packages and environments and
its 5.0 menus (2026-12-26; psi/standin/librarian_menus.esp,
librarian_package.esp, librarian_delete.esp).  Stand-ins, NOT SIMPOS.
Each model's grade is in LABELS.  Installed from the end of
psi/tools_simpos.py install().  psi/readme/simpos_tools.md §2b.

The machine keeps, OURS:
  m.environments    {name: [package or environment names]}, `simpos` and
                    `with_simpos` given (ESP manual program-e.tex:
                    5250-5934, librarian.md §1.4)
  m.public_classes  the ids made public (librarian.md §1.4)
A package's environment is its lib.packages entry's attrs['environment']
(psi/librarian_simpos.py make_package3).
"""
import fnmatch
import re

LABELS = {
    ('simpos##library', 'class', 'make_environment', 3):
        'INTERPOLATED (selector and arguments as the command item USAGE gog-esp cgscmp.com:2; an environment '
        'inherits packages and environments in order, PROSE program-e.tex:5250-5934; body OURS; an existing '
        'environment gets the new list; an unknown name in the list fails)',
    ('simpos##library', 'class', 'check_environment', 2):
        'OURS (selector and body, as check_package/2: the environment is known)',
    ('simpos##library', 'class', 'save_environment', 2):
        'OURS (selector and body: `>sys>library>ENV.env`, a new version, holding `environment(ENV,[...]).`; '
        'the type env USAGE CGS_INSTALLER.esp:379-381, its format not held)',
    ('simpos##library', 'class', 'delete_environment', 2):
        'INTERPOLATED (selector after USAGE CGS_INSTALLER.esp:376 delete_environment_forcedly/2; that the plain '
        'form fails while a package uses the environment INFERENCE; body OURS)',
    ('simpos##library', 'class', 'delete_environment_forcedly', 2):
        'INTERPOLATED (selector USAGE CGS_INSTALLER.esp:376; body OURS: the environment forgotten)',
    ('simpos##library', 'class', 'delete_package', 2):
        'INTERPOLATED (selector USAGE cil ms_ist.esp:858; that it fails for a package with classes INFERENCE '
        'from delete_package_forcedly/2 beside it, librarian.md §2.1; body OURS)',
    ('simpos##library', 'class', 'delete_package_forcedly', 2):
        'INTERPOLATED (selector USAGE CGS_INSTALLER.esp:374, "delete even if not empty" INFERENCE librarian.md '
        '§2.1; body OURS: the package\'s classes taken out of the library and the catalogue, then the package)',
    ('simpos##library', 'class', 'save_package_template', 3):
        'INTERPOLATED (selector, arguments and "the package\'s templates as one file" USAGE cil ms_ist.esp:388; '
        'body OURS: a new version of the file, a first term package_template(Package,Environment,Public) '
        'and then the catalogued classes\' texts; a real .ptf holds compiled code; fails for a package with no '
        'catalogued class)',
    ('simpos##library', 'class', 'load_package_template', 3):
        'INTERPOLATED (selector and arguments USAGE cil ms_ist.esp:859; body OURS: the file save_package_template '
        'wrote read back, the package and its environment made, its classes catalogued and their objects made by '
        'register/2, psi/librarian_simpos.py; another file fails, a compiled .ptf among them)',
    ('simpos##library', 'class', 'define_public_classes', 2):
        'INTERPOLATED (selector and arguments HELD COPY ds_bep.esp:1945-1962; what public means PROSE TM-388 p95, '
        'librarian.md §1.4; body OURS: the ids marked; a class not catalogued or loaded fails)',
    ('simpos##library', 'class', 'get_changed_classes', 2):
        'INTERPOLATED (selector HELD COPY ds_bep.esp:1853 save_changed_classes/1; body OURS: the catalogued '
        'classes whose newest template file is missing or is not their text)',
    ('simpos##library', 'class', 'catalogued_classes', 2):
        'OURS (selector and body: the ids of the classes catalogued with a text, in the order catalogued)',
    ('simpos##library', 'class', 'package_classes', 3):
        'OURS (selector and body: the ids of the package\'s classes, catalogued or loaded, in name order)',
    ('simpos##library', 'class', 'delete_template_files', 2):
        'OURS (selector and body: every version of the class\'s template file, librarian.md §3.8, taken out of '
        'its directory; none: fails)',
    ('simpos##library', 'class', 'get_direct_referred_classes', 3):
        'INTERPOLATED (selector and arguments USAGE cal-esp deb2.12/pmod.esp:410, "classes the class references"; '
        'body OURS: the names after `#` in the catalogued text, comments and strings left out, once each)',
    ('simpos##librarian_menus', 'class', 'names', 3):
        'OURS (selector and body: names typed with commas between them as atoms; pkg##class kept whole)',
    ('simpos##librarian_menus', 'class', 'files', 3):
        'OURS (selector and body: file names typed with commas between them, quotes taken off, `.esp` added to a '
        'name with no type (librarian.md §5.4, SCREENSHOT IPSJ 36239 p5 `demo` -> `demo.esp`), a wildcard `*` '
        'replaced by the names it matches (PROSE euod INSTALL:43-50, kwic-esp INSTALL.j:108); a name with no '
        'directory is in the user\'s own)',
    ('simpos##librarian_menus', 'class', 'package_lines', 3):
        'OURS (selector and body: the packages a wildcard matches, `NAME ( environment: ENV ) N classes`, and the '
        'environments, `NAME = P Q ...`; what Retrieve and Info print is not held)',
    ('simpos##librarian_menus', 'class', 'relation_lines', 4):
        'RECONSTRUCTED-FROM-MANUAL that the Librarian shows inheritance and reference relations (IPSJ 118681 p1 '
        '§2, PROSE); form OURS: the superclasses as an indented tree, the referred classes a line each',
    ('simpos##librarian_menus', 'class', 'templates', 3):
        'OURS (selector and body: the newest version of each .ptf file of a directory, {Name, FullName})',
    ('simpos##librarian_menus', 'class', 'template_package', 4):
        'OURS (selector and body: the package a .ptf file save_package_template wrote is of, and its full name)',
    ('simpos##librarian_menus', 'class', 'write_state', 3):
        'INFERENCE (the 5.0 Set up submenu\'s `Save state`, IPSJ 118681 Figs. 1-2; what the state is is not held: '
        'here the default package) OURS: a new version of the initialization file, its text with '
        '`default_package := P.` put after the menu)',
    ('simpos##librarian_menus', 'class', 'is_command', 2):
        'OURS (selector and body: the command names librarian_menus.esp runs)',
}

SYSTEM_ENVIRONMENTS = {'simpos': ['simpos'], 'with_simpos': ['simpos']}
COMMANDS = ('set_up save_state check_menu_item catalogue save load delete abolish forget delete_resource '
            'define_public_class save_changed_classes execute check predicates uncompile compile print classes '
            'superclasses referred_classes info retrieve set_default_package define_package define_environment '
            'delete_package delete_environment load_package_template load_one_package save_package_template '
            'save_environment close').split()
INIT_FILE = 'librarian.init'


def environments(m):
    if not hasattr(m, 'environments'):
        m.environments = dict(SYSTEM_ENVIRONMENTS)
    return m.environments


def inherited(m, env, seen=()):
    """the packages ENV inherits, in order"""
    out = []
    for n in environments(m).get(env, []):
        if n in environments(m) and n not in m.lib.packages and n not in seen:
            out += inherited(m, n, seen + (env,))
        else:
            out.append(n)
    return out


def public_names(m, pkg):
    """{name: id} of the public classes of the packages PKG's environment
    inherits, an earlier package's first (librarian.md §1.4 "Lookup of a
    bare class name", rule 2); {} until a class was made public"""
    public = getattr(m, 'public_classes', None)
    if not public:
        return {}
    info = m.lib.packages.get(pkg) or {}
    out = {}
    for p in inherited(m, info.get('attrs', {}).get('environment', 'simpos')):
        ids = [c for c in m.lib.templates if c.startswith('simpos##')] if p == 'simpos' else \
              [c for c in public if c.startswith(p + '##')]
        for c in ids:
            out.setdefault(c.split('##', 1)[1], c)
    return {n: c for n, c in out.items() if not c.startswith('simpos##')}


def process_package(m, K):
    """the running process's default package, or None: of several classes
    of one name the one in it is meant (librarian.md §1.4 "Lookup of a
    bare class name", rule 1; PROSE TM-388 p95)"""
    try:
        p = K.deref(m.get_slot(K.ClassRef('simpos##process'), 'current'))
        a = K.deref(m.get_slot(p, 'package')) if isinstance(p, K.Instance) else None
    except (K.Refusal, KeyError):
        return None
    return a.name if isinstance(a, K.Atom) else None


def code_only(text):
    """TEXT with comments, strings and quoted atoms blanked"""
    return re.sub(r'%[^\n]*|"(?:[^"]|"")*"|\'(?:[^\']|\'\')*\'', ' ', text)


def install(models, K, tools):
    """TOOLS: tools_simpos's helpers (class_id_of, lookup, made_dir,
    files_named, new_file, codes_of, template_file, by_package)"""
    import simpos_fs as FS
    new = {}
    L, U = 'simpos##library', 'simpos##librarian_menus'

    def text(t):
        t = K.deref(t)
        return FS.text_of(t.codes()) if isinstance(t, K.Str) else None

    def atom(m, i, what):
        a = K.deref(m.x[i])
        if not isinstance(a, K.Atom):
            raise K.Refusal('unbound argument' if isinstance(a, K.Var) else 'simpos', '%s on %r' % (what, a))
        return a.name

    def listed(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        return out

    def to_list(xs):
        out = K.NIL
        for x in reversed(xs):
            out = K.Cons(x, out)
        return out

    def answer(m, *pairs):
        return m.proceed() if all(m.unify(a, b) for a, b in pairs) else m.fail()

    def catalogue(m):
        if not hasattr(m, 'catalogue'):
            m.catalogue = {}
        return m.catalogue

    def packages(m):
        return set(m.lib.packages) | {'user'}

    def class_ids(m, pkg):
        ids = {c for c, e in catalogue(m).items() if e.get('text') is not None} | set(m.lib.templates)
        return sorted(c for c in ids if c.split('##', 1)[0] == pkg)

    def env_of(m, pkg):
        return (m.lib.packages.get(pkg) or {}).get('attrs', {}).get('environment', 'simpos')

    def write(m, path, s):
        """a new version of the file PATH holding S -> its full name"""
        import tutorial
        d, name = path.rsplit('>', 1)
        f = tools['new_file'](m, tools['made_dir'](m, d), name, tutorial.file_codes(s))
        return text(m.get_slot(f, 'full_name'))

    def newest(m, path):
        """the newest version of the file PATH (a version number typed is
        that version), or None"""
        if path.startswith('me:'):
            path = FS.ME + '>' + path[3:]
        elif '>' not in path:
            path = FS.ME + '>' + path
        d, name = path.rsplit('>', 1)
        dd = tools['lookup'](m, d or '>')
        if not (isinstance(dd, K.Instance) and dd.cid == 'simpos##directory'):
            return None
        fs = tools['files_named'](m, dd, name)
        mt = re.match(r'(.*)\.(\d+)$', name)
        if not fs and mt:
            fs = [x for x in tools['files_named'](m, dd, mt.group(1)) if x[0] == int(mt.group(2))]
        return fs[-1][1] if fs else None

    def file_text(m, f):
        return FS.text_of(tools['codes_of'](m, f) or [])

    # -- environments
    def make_environment(m):
        name, want = atom(m, 0, 'library make_environment/3'), [x.name for x in listed(m.x[1])
                                                               if isinstance(x, K.Atom)]
        if name in SYSTEM_ENVIRONMENTS or any(p not in packages(m) and p not in environments(m) for p in want):
            return m.fail()
        environments(m)[name] = want
        return m.proceed()
    new[(L, 'class', 'make_environment', 3)] = make_environment

    def check_environment(m):
        return m.proceed() if atom(m, 0, 'library check_environment/2') in environments(m) else m.fail()
    new[(L, 'class', 'check_environment', 2)] = check_environment

    def save_environment(m):
        name = atom(m, 0, 'library save_environment/2')
        if name not in environments(m):
            return m.fail()
        write(m, '>sys>library>%s.env' % name, 'environment(%s,[%s]).\n' % (name, ','.join(environments(m)[name])))
        return m.proceed()
    new[(L, 'class', 'save_environment', 2)] = save_environment

    def delete_environment(m):
        name = atom(m, 0, 'library delete_environment/2')
        if any(env_of(m, p) == name for p in m.lib.packages):
            return m.fail()
        return delete_environment_forcedly(m)
    new[(L, 'class', 'delete_environment', 2)] = delete_environment

    def delete_environment_forcedly(m):
        name = atom(m, 0, 'library delete_environment_forcedly/2')
        if name in SYSTEM_ENVIRONMENTS or environments(m).pop(name, None) is None:
            return m.fail()
        return m.proceed()
    new[(L, 'class', 'delete_environment_forcedly', 2)] = delete_environment_forcedly

    # -- packages
    def delete_package(m):
        if class_ids(m, atom(m, 0, 'library delete_package/2')):
            return m.fail()
        return delete_package_forcedly(m)
    new[(L, 'class', 'delete_package', 2)] = delete_package

    def delete_package_forcedly(m):
        pkg = atom(m, 0, 'library delete_package_forcedly/2')
        if pkg in ('simpos', 'spec_ds', 'user') or pkg not in m.lib.packages:
            return m.fail()
        for c in class_ids(m, pkg):
            m.lib.templates.pop(c, None)
            catalogue(m).pop(c, None)
            getattr(m, 'public_classes', set()).discard(c)
            if hasattr(m, 'codes'):
                m.codes.pop(c, None)
        del m.lib.packages[pkg]
        return m.proceed()
    new[(L, 'class', 'delete_package_forcedly', 2)] = delete_package_forcedly

    def save_package_template(m):
        pkg, path = atom(m, 0, 'library save_package_template/3'), text(m.x[1])
        ids = [c for c, e in catalogue(m).items() if c.startswith(pkg + '##') and e.get('text') is not None]
        if not ids or path is None:
            return m.fail()
        public = [c.split('##', 1)[1] for c in ids if c in getattr(m, 'public_classes', ())]
        head = 'package_template(%s,%s,[%s]).\n' % (pkg, env_of(m, pkg), ','.join(public))
        write(m, path, head + '\n'.join(catalogue(m)[c]['text'].strip('\n') for c in ids) + '\n')
        return m.proceed()
    new[(L, 'class', 'save_package_template', 3)] = save_package_template

    HEAD = re.compile(r'package_template\((\w+),(\w+),\[([\w,]*)\]\)\.\n')

    def load_package_template(m):
        import esp_reader
        import tutorial
        pkg, path = atom(m, 0, 'library load_package_template/3'), text(m.x[1])
        f = newest(m, path) if path else None
        s = file_text(m, f) if f is not None else ''
        mt = HEAD.match(s)
        if not mt or mt.group(1) != pkg:
            return m.fail()
        info = m.lib.packages.setdefault(pkg, dict(file=None, attrs={}, classes=[]))
        info['attrs']['environment'] = mt.group(2)
        environments(m).setdefault(mt.group(2), ['simpos'])
        ids = []
        for seg in esp_reader.class_segments(s[mt.end():]):
            if seg[0] != 'class':
                continue
            cid = '%s##%s' % (pkg, seg[1])
            catalogue(m)[cid] = dict(text=seg[2], file=None, version=None, object=False, loaded_from=path,
                                     source=tutorial.file_codes(seg[2]))
            ids.append(cid)
        if not hasattr(m, 'public_classes'):
            m.public_classes = set()
        m.public_classes |= {'%s##%s' % (pkg, n) for n in mt.group(3).split(',') if n}
        m.x[0], m.x[1] = to_list([K.Atom(c) for c in ids]), m.x[2]
        return models[(L, 'class', 'register', 2)](m)
    new[(L, 'class', 'load_package_template', 3)] = load_package_template

    def define_public_classes(m):
        ids = [tools['class_id_of'](m, t) for t in listed(m.x[0])]
        if None in ids:
            return m.fail()
        if not hasattr(m, 'public_classes'):
            m.public_classes = set()
        m.public_classes |= set(ids)
        return m.proceed()
    new[(L, 'class', 'define_public_classes', 2)] = define_public_classes

    # -- classes
    def get_changed_classes(m):
        out = []
        for c, e in catalogue(m).items():
            f = tools['template_file'](m, c)
            if e.get('text') is not None and (f is None or file_text(m, f).rstrip('\n') != e['text'].rstrip('\n')):
                out.append(K.Atom(c))
        return answer(m, (m.x[0], to_list(out)))
    new[(L, 'class', 'get_changed_classes', 2)] = get_changed_classes

    def catalogued_classes(m):
        return answer(m, (m.x[0], to_list([K.Atom(c) for c, e in catalogue(m).items()
                                           if e.get('text') is not None])))
    new[(L, 'class', 'catalogued_classes', 2)] = catalogued_classes

    def package_classes(m):
        pkg = atom(m, 0, 'library package_classes/3')
        return answer(m, (m.x[1], to_list([K.Atom(c) for c in class_ids(m, pkg)])))
    new[(L, 'class', 'package_classes', 3)] = package_classes

    def delete_template_files(m):
        cid = tools['class_id_of'](m, m.x[0])
        if cid is None:
            return m.fail()
        pkg, name = cid.split('##', 1)
        d = tools['lookup'](m, '>sys>library>%s>template' % pkg)
        if d is None or not tools['files_named'](m, d, name + '.template'):
            return m.fail()
        m.set_slot(d, 'entries', to_list([e for e in listed(m.get_slot(d, 'entries'))
                                          if text(e.args[0]) != name + '.template']))
        return m.proceed()
    new[(L, 'class', 'delete_template_files', 2)] = delete_template_files

    def referred(m, cid):
        e = catalogue(m).get(cid) or {}
        if e.get('text') is None:
            return None
        out = []
        for n in re.findall(r"(?<!\w)#\s*([a-z]\w*(?:##\w+)?)", code_only(e['text'])):
            c = tools['class_id_of'](m, K.Atom(n if '##' in n else cid.split('##', 1)[0] + '##' + n)) \
                or public_names(m, cid.split('##', 1)[0]).get(n) or (n if '##' in n else 'simpos##' + n)
            if c not in out:
                out.append(c)
        return out

    def get_direct_referred_classes(m):
        cid = tools['class_id_of'](m, m.x[0])
        got = referred(m, cid) if cid else None
        return m.fail() if got is None else answer(m, (m.x[1], to_list([K.Atom(c) for c in got])))
    new[(L, 'class', 'get_direct_referred_classes', 3)] = get_direct_referred_classes

    # -- the menus' helpers
    def names(m):
        parts = [p.strip().strip('"\'').rstrip('.') for p in (text(m.x[0]) or '').split(',')]
        return answer(m, (m.x[1], to_list([K.Atom(p) for p in parts if p])))
    new[(U, 'class', 'names', 3)] = names

    def files(m):
        out = []
        for p in (text(m.x[0]) or '').split(','):
            p = p.strip().strip('"')
            if not p:
                continue
            last = re.split('[>:]', p)[-1]
            if '.' not in last:
                p += '.esp'
                last += '.esp'
            if '*' in last:
                at = p[:-len(last)]
                full = FS.ME + '>' + at[3:] if at.startswith('me:') else at if at.startswith('>') else \
                    FS.ME + '>' + at
                d = tools['lookup'](m, full.rstrip('>') or '>')
                found = sorted({text(e.args[0]) for e in listed(m.get_slot(d, 'entries'))}) if d is not None else []
                out += [at + n for n in found if fnmatch.fnmatchcase(n, last)] or [p]
            else:
                out.append(p)
        out = [p if '>' in p or ':' in p else 'me:' + p for p in out]
        return answer(m, (m.x[1], to_list([K.Str(p) for p in out])))
    new[(U, 'class', 'files', 3)] = files

    def package_lines(m):
        want = (text(m.x[0]) or '').strip() or '*'
        out = []
        for p in sorted(packages(m) - {'spec_ds'}):
            if fnmatch.fnmatchcase(p, want):
                out.append('%s ( environment: %s ) %d classes' % (p, env_of(m, p), len(class_ids(m, p))))
        for e, ps in sorted(environments(m).items()):
            if e not in SYSTEM_ENVIRONMENTS and fnmatch.fnmatchcase(e, want):
                out.append('%s = %s' % (e, ' '.join(ps)))
        return answer(m, (m.x[1], to_list([K.Str(s) for s in out or ['Not found.']])))
    new[(U, 'class', 'package_lines', 3)] = package_lines

    def relation_lines(m):
        how, cid = atom(m, 0, 'librarian_menus relation_lines/4'), tools['class_id_of'](m, m.x[1])
        if cid is None:
            return m.fail()
        out = [cid]
        if how == 'referred':
            out += ['    ' + c for c in referred(m, cid) or []]
        else:
            def supers(c, depth, path):
                t = m.lib.templates.get(c)
                for n in [n for n in (t.natures if t else []) if n != c and n not in path]:
                    out.append('    ' * depth + n)
                    supers(n, depth + 1, path + (n,))
            supers(cid, 1, (cid,))
        return answer(m, (m.x[2], to_list([K.Str(s) for s in out])))
    new[(U, 'class', 'relation_lines', 4)] = relation_lines

    def templates(m):
        p = (text(m.x[0]) or '').strip().rstrip('>')
        p = FS.ME + ('>' + p[3:] if p[3:] else '') if p.startswith('me:') else p if p.startswith('>') else \
            FS.ME + ('>' + p if p else '')
        d = tools['lookup'](m, p)
        if not (isinstance(d, K.Instance) and d.cid == 'simpos##directory'):
            return answer(m, (m.x[1], K.NIL))
        found = sorted({text(e.args[0]) for e in listed(m.get_slot(d, 'entries'))
                        if text(e.args[0]).endswith('.ptf')})
        rows = [K.Vec([K.Str(n), K.Str(text(m.get_slot(tools['files_named'](m, d, n)[-1][1], 'full_name')))])
                for n in found]
        return answer(m, (m.x[1], to_list(rows)))
    new[(U, 'class', 'templates', 3)] = templates

    def template_package(m):
        p = (text(m.x[0]) or '').strip().strip('"')
        f = newest(m, p) if p else None
        mt = HEAD.match(file_text(m, f)) if f is not None else None
        if not mt:
            return m.fail()
        return answer(m, (m.x[1], K.Atom(mt.group(1))), (m.x[2], K.Str(text(m.get_slot(f, 'full_name')))))
    new[(U, 'class', 'template_package', 4)] = template_package

    def write_state(m):
        pkg = atom(m, 0, 'librarian_menus write_state/3')
        f = newest(m, INIT_FILE)
        if f is None:
            return m.fail()
        s = re.sub(r'\n?default_package := \w+\.\n?', '\n', file_text(m, f)).rstrip('\n')
        full = write(m, '%s>%s' % (FS.ME, INIT_FILE), '%s\ndefault_package := %s.\n' % (s, pkg))
        return answer(m, (m.x[1], K.Str(full)))
    new[(U, 'class', 'write_state', 3)] = write_state

    def is_command(m):
        return m.proceed() if atom(m, 0, 'librarian_menus is_command/2') in COMMANDS else m.fail()
    new[(U, 'class', 'is_command', 2)] = is_command

    for k, f in new.items():
        assert k not in models, 'librarian50: %r is modelled already' % (k,)
        assert k in LABELS, 'librarian50: %r has no label' % (k,)
        models[k] = f
    assert set(LABELS) == set(new)
