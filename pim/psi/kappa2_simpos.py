"""The SIMPOS methods Kappa-II needs as kl0 models, installed on a machine
of psi/kappa2.py only.  OURS; one label a method in LABELS.
The methods written in ESP are in kappa2_esp/ext_*.esp, each with its source."""
import os
import struct

LABELS = {
    'wildcard rename/5, name/4': 'INFERENCE (USAGE BCKTSAV.ESP:206, BCKDSAV.ESP:175, BCKFIF.ESP:828; the matcher OURS, as string/4\'s)',
    'binary_file make_only/3': 'INFERENCE (a logical name in the pathname, BCKFIF.ESP:1501; the shared model otherwise)',
    'pcb word 3 of the system processes': 'OURS (0: they take no time here)',
    'disk_unit transfer/5': 'OURS (the pages of a logical volume, kept on the machine; a page never written is zero)',
    'library check_info/3': 'INFERENCE (the kind `template\' answered as `object\'; what is loaded OURS)',
    'standard_io_buffer begun_with/2': 'OURS (create/3 with a string, USAGE MDUCONV.ESP:406)',
    'standard_io_buffer gett/2': 'INFERENCE (a line feed is layout; the shared model otherwise)',
    'standard_io_buffer getl/2': 'INFERENCE (fails at the end, with_kappaREP_database write_window/2)',
    'gip_macro_expander expand_goals/3': 'HELD (LDTPR.SHELL:6-12, the macro `"" => nil\'; the walk OURS)',
    'two_three_tree put_contents/4': 'INFERENCE (USAGE PCPUNNEST.ESP:249-257)',
    'symbolizer get_atom_token/3, get_number_token/3, enter_atom/3, in/2, get_atom/3':
        'INFERENCE (tokens as code lists, USAGE pool.esp:140-147; an atom entered is itself, KP_ARO.ESP:81)',
}
# kappaBCK_timer and kappaLUU_timer (BCKTIME.ESP, LUUTIME.ESP) read word 3
# of the process control blocks of four system processes (memory manager,
# timer handler, overseer of I/O time-outs, calendar clock: the slots
# s_*_no) at the start and the end of the work and print the differences as
# time.  OURS: those processes take no time on this machine, so the word
# stays 0.  The numbers: LUUTIME.ESP's and BCKTIME.ESP's slots (HELD).
SYSTEM_PROCESSES = (2, 8, 17, 36)
PAGE = 2048             # 16-bit elements (manual 7: 4,096 bytes)


def as_words(s):
    """the elements of string S as 16-bit words"""
    cl = s.code_list()
    if s.type == 16:
        return list(cl)
    if s.type == 32:
        return [y for x in cl for y in (x >> 16 & 0xffff, x & 0xffff)]
    return [cl[i] << 8 | cl[i + 1] for i in range(0, len(cl) - 1, 2)]


def of_words(ws, size):
    if size == 16:
        return list(ws)
    if size == 32:
        return [ws[i] << 16 | ws[i + 1] for i in range(0, len(ws) - 1, 2)]
    return [y for w in ws for y in (w >> 8, w & 255)]


# 2026-12-27 (OURS): the image file of the raw disk the units are areas of,
# ($KAPPA2_DISK) or None: the pages stay in memory, as before.  With one, a unit is there
# again in the next session (restore_units)
DISK_IMAGE = os.environ.get('KAPPA2_DISK') or None


class RawDisk:
    """disk_unit's disk in a file.  OURS: page 0 a table of the units, 32
    bytes each: the name (16 bytes, ASCII), the first page, the pages; then
    the disk's pages of 4,096 bytes in order, 16-bit words high byte first.
    (Kappa-II's own format is inside the units, HELD: FLM.MAC.)"""
    ENTRY = struct.Struct('>16sII8x')

    def __init__(self, path):
        self.f = open(path, 'r+b' if os.path.exists(path) else 'w+b')
        self.units = {}
        table = self.f.read(2 * PAGE)
        for k in range(0, len(table) - 31, 32):
            name, start, pages = self.ENTRY.unpack(table[k:k + 32])
            if name[0]:
                self.units[name.rstrip(b'\0').decode('ascii')] = start, pages

    def unit(self, name, start, pages):
        """the pages of a unit, as the dictionary of kappa_disk"""
        if self.units.get(name) != (start, pages):
            self.units[name] = start, pages
            self.f.seek(0)
            self.f.write(b''.join(self.ENTRY.pack(n.encode('ascii'), s, p) for n, (s, p) in self.units.items())
                         .ljust(2 * PAGE, b'\0'))
        return Area(self.f, start)


class Area:
    def __init__(self, f, start):
        self.f, self.at = f, 1 + start

    def get(self, page):
        self.f.seek((self.at + page) * 2 * PAGE)
        return list(struct.unpack('>%dH' % PAGE, self.f.read(2 * PAGE).ljust(2 * PAGE, b'\0')))

    def __setitem__(self, page, words):
        self.f.seek((self.at + page) * 2 * PAGE)
        self.f.write(struct.pack('>%dH' % PAGE, *words))
        self.f.flush()


def restore_units(m):
    """the units of the raw disk's table, made by disk_unit's own create/5"""
    import kl0 as K
    U = K.ClassRef('simpos##disk_unit')
    for name, (start, pages) in m.kappa_raw.units.items() if m.kappa_raw else ():
        if next(m.solve_send(U, 'create', [K.Var(), K.Str(name), start, pages, U]), False) is not True:
            raise RuntimeError('the raw disk image: the unit %s does not fit' % name)


def install(m):
    import kl0 as K
    import two_three_tree
    m.models = dict(m.models)
    m.kappa_disk = {}           # {volume name: {page: [2048 words]}}
    raw = m.kappa_raw = RawDisk(DISK_IMAGE) if DISK_IMAGE else None
    m.kappa_io = {'read': 0, 'write': 0}
    for n in SYSTEM_PROCESSES:
        m.pcb[(n, 3)] = 0
    m.short_source = True               # kl0 op_copy_string_elements
    two_three_tree.install(m)
    m.models[('simpos##two_three_tree', 'class', 'put_contents', 4)] = put_contents
    import cil
    m.models[('simpos##library', 'class', 'make_package', 2)] = cil.library_make_package

    def transfer(m):
        """:transfer(Unit, Command, Buffer, Page, ^Error), the body of
        disk_unit's execute/2 (kappa2_esp/disk.esp): one page a 2,048-word
        part of the buffer"""
        cmd, buf, page, _e, u = (K.deref(m.x[i]) for i in range(5))
        name, pages = K.deref(m.get_slot(u, 'name')).text, m.get_slot(u, 'pages')
        disk = m.kappa_disk.setdefault(name, {}) if raw is None else \
            raw.unit(name, K.deref(m.get_slot(u, 'start')), pages)
        err = 'normal'
        n = len(as_words(buf)) // PAGE
        if not n or not 0 <= page <= pages - n:
            err = 'illegal_page'
        elif cmd.name == 'read':
            ws = [w for k in range(n) for w in disk.get(page + k) or [0] * PAGE]
            buf.set_slice(0, of_words(ws, buf.type))
        elif cmd.name == 'write':
            ws = as_words(buf)
            for k in range(n):
                disk[page + k] = ws[k * PAGE:(k + 1) * PAGE]
        else:
            raise K.Refusal('simpos', 'disk_io_request command %r' % cmd)
        if err == 'normal':
            m.kappa_io[cmd.name] += n
        return m.proceed() if m.unify(m.x[3], K.Atom(err)) else m.fail()
    m.models[('simpos##disk_unit', 'instance', 'transfer', 5)] = transfer
    M = ('simpos##binary_file', 'class', 'make_only', 3)
    m.models[M] = with_logical_name(m.models[M])
    W = 'simpos##wildcard'
    m.models[(W, 'class', 'rename', 5)] = wildcard_rename
    m.models[(W, 'class', 'name', 4)] = m.models[(W, 'class', 'string', 4)]
    symbolizer(m)
    P = ('simpos##process', 'instance')
    m.models[P + ('exterminate_core', 1)] = m.models[P + ('exterminate', 1)]
    m.models[P + ('die_core', 1)] = K.Machine.process_die
    loaded = m.models[('simpos##library', 'class', 'check_info', 3)]

    def check_info(m):
        # SVINI.ESP:1097 asks for `template` first; every class here is
        # loaded, so it is answered as `object` (OURS)
        if m.x[1] == K.Atom('template') or K.deref(m.x[1]) == K.Atom('template'):
            m.x[1] = K.Atom('object')
        return loaded(m)
    m.models[('simpos##library', 'class', 'check_info', 3)] = check_info
    m.models[('simpos##standard_io_buffer', 'instance', 'begun_with', 2)] = begun_with
    B = ('simpos##standard_io_buffer', 'instance', 'gett', 2)
    m.models[B] = with_layout(m.models[B])
    B = ('simpos##standard_io_buffer', 'instance', 'getl', 2)
    m.models[B] = failing_at_end(m.models[B])
    m.models[('simpos##gip_macro_expander', 'instance', 'expand_goals', 3)] = gip_expand
    extensions(m)


# classes whose own sends of a method keep the shared stand-in's:
# inferior_io_form breaks its lines itself around write_line/2
SENDERS_OWN = {('simpos##as_output', 'write_line', 2): ('simpos##inferior_io_form',)}
# methods a class of psi/standin/ has that Kappa-II sends to a sister class
# (INFERENCE: the same behaviour): (to, name, arity): from
BORROWED = {
}



def put_contents(m):
    """:put_contents(#two_three_tree, Tree1, [{Key, Object}, ...], ^Tree2)
    (USAGE PCPUNNEST.ESP:249-257, Tree1 [], the keys attribute numbers):
    the pairs get_contents/3 gives, put in Tree1, each as put_at/5
    (INFERENCE)"""
    import kl0 as K
    import two_three_tree as T
    new = T._items(m.x[1])
    old = [x for x in T._items(m.x[0]) if not any(T._same(x[0], y[0]) for y in new)]
    return m.proceed() if m.unify(m.x[2], T._term(old + new)) else m.fail()


def with_logical_name(make_only):
    """make_only/3 of `me:gene.bck' (BCKFIF.ESP create_file/4: DIRECTORY
    me: and the name): the logical name's directory first, as kl0's
    retrieve finds it (INFERENCE)."""
    import kl0 as K

    def model(m):
        path = K.deref(m.x[1])
        if isinstance(path, K.Str) and ':' in path.text:
            name, rest = path.text.split(':', 1)
            d = m.fs_lookup(m.get_slot(K.ClassRef('simpos##directory'), 'root'), name + ':', 0)
            if d is None:
                return m.fail()
            m.x[1] = K.Str('%s>%s' % (K.deref(m.get_slot(d, 'full_name')).text.rstrip('>'), rest))
        return make_only(m)
    return model


def wildcard_rename(m):
    """:rename(#wildcard, From, To, Names, ^[{Name, New}, ...]): each name
    of the list that From matches, with what its asterisks stand for put at
    To's, in order: "*" to "*.bck" (BCKTSAV.ESP:206), "*.*" to "*.bck"
    (BCKDSAV.ESP:175, a file's type changed).  INFERENCE"""
    import re
    import kl0 as K
    pat, to = K.deref(m.x[0]).text, K.deref(m.x[1]).text
    rx = re.compile('^' + '(.*)'.join(re.escape(p) for p in pat.split('*')) + '$', re.S)
    out, t = [], K.deref(m.x[2])
    while isinstance(t, K.Cons):
        name = K.deref(t.args[0])
        hit = rx.match(name.text)
        if hit:
            parts = to.split('*')
            stars = list(hit.groups()) + [''] * len(parts)
            out.append(K.Vec([name, K.Str(''.join(a + b for a, b in zip(parts, stars[:len(parts) - 1] + [''])))]))
        t = K.deref(t.args[1])
    return m.proceed() if m.unify(m.x[3], codes_list(K, out)) else m.fail()


def gip_expand(m):
    """expand_goals/3 with LDTPR.SHELL's macro bank, `"" => nil`: each
    empty string of the record read is the atom nil (manual 5.3.1: the null
    string of an indexed attribute is written `nil'); then
    esp_macro_expander's own (which refuses the macro forms it lacks)."""
    import kl0 as K

    def ex(t):
        t = K.deref(t)
        if isinstance(t, K.Str):
            if '\n' in t.text:     # a line end inside a string: code 10,
                s = K.Str('')       # as the file has it (kl0 _decode)
                s.text = t.text.replace('\n', '<000a>')
                t = s
            return K.Atom('nil') if not t.code_list() else t
        if isinstance(t, K.Vec):
            return K.Vec([ex(a) for a in t.args], t.heap)
        cells = []
        while isinstance(t, K.Cons):
            cells.append(ex(t.args[0]))
            t = K.deref(t.args[1])
        for c in reversed(cells):
            t = K.Cons(c, t)
        return t
    m.x[0] = ex(m.x[0])
    return m.models[('simpos##esp_macro_expander', 'instance', 'expand_goals', 3)](m)


def begun_with(m):
    """:begun_with(Buffer, String) (OURS, ext_system.esp create/3): the
    string as the buffer's text."""
    import kl0 as K
    t = K.Str('')
    t.text = K.deref(m.x[0]).text
    m.set_slot(K.deref(m.x[1]), 'text', t)
    return m.proceed()


def failing_at_end(getl):
    """getl/2 on a buffer read to its end FAILS: with_kappaREP_database
    copies the report's lines into the editor in a loop that ends only so
    (INFERENCE from that held loop; the shared model gives empty lines)."""
    import kl0 as K

    def model(m):
        b = K.deref(m.x[1])
        if K.deref(m.get_slot(b, 'position')) >= len(K.deref(m.get_slot(b, 'text')).text):
            return m.fail()
        return getl(m)
    return model


def with_layout(gett):
    """gett/2 on a buffer whose text came from the editor (MDUCONV.ESP:406,
    :710): a string of 16-bit codes writes a line feed `<000a>` (kl0
    _letter), which the reader does not take as layout; it is given the
    character."""
    import re
    import kl0 as K

    def plain(t):
        return re.sub('<00(09|0a|0d)>', lambda g: chr(int(g.group(1), 16)), t)

    def model(m):
        b = K.deref(m.x[1])
        text, pos = K.deref(m.get_slot(b, 'text')).text, K.deref(m.get_slot(b, 'position'))
        if '<00' in text:
            t = K.Str('')
            t.text = plain(text[:pos]) + plain(text[pos:])
            m.set_slot(b, 'text', t)
            m.set_slot(b, 'position', len(plain(text[:pos])))
        return gett(m)
    return model


def codes_list(K, codes):
    out = K.NIL
    for c in reversed(codes):
        out = K.Cons(c, out)
    return out


def symbolizer(m):
    """The symbolizer's tokens: lists of character codes.  HELD USAGE:
    kappa2 user_if/pb/pool.esp:140-147 `:get_atom_token(#symbolizer,Atom1,
    List), List = [#"s"|Tail], :enter_atom(#symbolizer,Atom2,Tail)`,
    KP_MDMTCR.ESP:5279-5296 (each token compared with an asterisk),
    HLCAPROUT.ESP:478-499 get_number_token/3, enter_atom/3 and in/2 (is
    there an atom of that token).  FINDING: the shared model
    (kl0 symbolizer_get_atom_token, decision F6-9) answers the atom's
    number, read from CAL's use; Kappa-II's cannot be a number.  So this
    reading is for Kappa-II's machine only."""
    import kl0 as K
    S = 'simpos##symbolizer'
    old_enter = m.models[(S, 'class', 'enter_atom', 3)]

    def codes_of(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        return out

    def name_of(t):
        s = K.Str('')
        s.set_codes(codes_of(t))
        return s

    def get_atom_token(m):
        a = K.deref(m.x[0])
        if not isinstance(a, K.Atom):
            raise K.Refusal('built-in', 'symbolizer get_atom_token/3 on %r' % (a,))
        return m.proceed() if m.unify(m.x[1], codes_list(K, K._decode(a.name))) else m.fail()

    def get_number_token(m):
        n = K.deref(m.x[0])
        if not isinstance(n, int) or isinstance(n, bool):
            raise K.Refusal('built-in', 'symbolizer get_number_token/3 on %r' % (n,))
        return m.proceed() if m.unify(m.x[1], codes_list(K, K._decode(str(n)))) else m.fail()

    def enter_atom(m):
        if isinstance(K.deref(m.x[1]), K.Cons):
            m.x[1] = name_of(m.x[1])
        elif isinstance(K.deref(m.x[1]), K.Atom):
            # an atom is its own atom: KP_ARO.ESP:81 enters the owner's
            # name, an atom when KP_MDMAR.ESP:724's list comes from
            # KP_MDMTCR (INFERENCE: ENTRY SCHEMA goes through there)
            return m.proceed() if m.unify(m.x[0], m.x[1]) else m.fail()
        return old_enter(m)

    def known(m):
        return m.proceed() if name_of(m.x[0]).text in K.Atom.numbers else m.fail()
    for (n, a), f in {('get_atom_token', 3): get_atom_token, ('get_number_token', 3): get_number_token,
                      ('enter_atom', 3): enter_atom, ('in', 2): known,
                      # DBCCOMW.ESP:446, IXMUPDTMN.ESP:742: the atom of a
                      # name, which SIMPOS answers only for one entered
                      # before (program-e.tex:6748); here for any (OURS)
                      ('get_atom', 3): enter_atom}.items():
        m.models[(S, 'class', n, a)] = f


def extensions(m):
    """The methods of each class x_NAME (kappa2_esp/ext_*.esp) as models of
    simpos##NAME: kl0 takes a model where the class itself (or one nearer
    the receiver) does not define the method, and it runs with the receiver
    as sent."""
    for cid, t in list(m.lib.templates.items()):
        if not cid.startswith(('simpos##x_', 'simpos##i_')):
            continue
        to = 'simpos##' + cid[len('simpos##x_'):]
        for sec, preds in (('class', t.class_preds), ('instance', t.instance_preds)):
            for p in preds:
                m.models[(to, sec, p.name, p.arity)] = as_method_of(
                    cid, sec, p.name, p.arity, cid.startswith('simpos##i_'),
                    SENDERS_OWN.get((to, p.name, p.arity), ()))
    for (to, name, n), frm in BORROWED.items():
        m.models[('simpos##' + to, 'instance', name, n)] = as_method_of('simpos##' + frm, 'instance', name, n)


def as_method_of(cid, sec, name, n, inferior=False, own=()):
    """The method NAME/N of class CID run on the receiver of the send.
    INFERIOR: only when its slot `inner' is set; OWN: not for a send from
    code of these classes.  Otherwise the receiver's class's own method"""
    import kl0 as K

    def run(m):
        c = cid
        recv = K.deref(m.x[n - 1])
        if (inferior and m.get_slot(recv, 'inner') == 0) or (
                own and m.pc is not None and m.pc[0].id in own):
            c = recv.cid
        co = m.lib.build(c)
        return m.run_combined(co, m.lib.send(co, sec, name, n), None)
    return run
