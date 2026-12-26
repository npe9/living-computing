"""The SIMPOS methods Kappa-II needs as kl0 models, installed on a machine
of psi/kappa2.py only.  OURS; one label a method in LABELS."""

LABELS = {
    'disk_unit transfer/5': 'OURS (the pages of a logical volume, kept on the machine; a page never written is zero)',
}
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


def install(m):
    import kl0 as K
    import two_three_tree
    m.models = dict(m.models)
    m.kappa_disk = {}           # {volume name: {page: [2048 words]}}
    m.kappa_io = {'read': 0, 'write': 0}
    two_three_tree.install(m)
    import cil
    m.models[('simpos##library', 'class', 'make_package', 2)] = cil.library_make_package

    def transfer(m):
        """:transfer(Unit, Command, Buffer, Page, ^Error), the body of
        disk_unit's execute/2 (kappa2_esp/disk.esp): one page a 2,048-word
        part of the buffer"""
        u, cmd, buf, page = (K.deref(m.x[i]) for i in range(4))
        name, pages = K.deref(m.get_slot(u, 'name')).text, m.get_slot(u, 'pages')
        disk = m.kappa_disk.setdefault(name, {})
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
        return m.proceed() if m.unify(m.x[4], K.Atom(err)) else m.fail()
    m.models[('simpos##disk_unit', 'instance', 'transfer', 5)] = transfer
    loaded = m.models[('simpos##library', 'class', 'check_info', 3)]

    def check_info(m):
        # SVINI.ESP:1097 asks for `template` first; every class here is
        # loaded, so it is answered as `object` (OURS)
        if m.x[1] == K.Atom('template') or K.deref(m.x[1]) == K.Atom('template'):
            m.x[1] = K.Atom('object')
        return loaded(m)
    m.models[('simpos##library', 'class', 'check_info', 3)] = check_info
    extensions(m)


# methods a class of psi/standin/ has that Kappa-II sends to a sister class
# (INFERENCE: the same behaviour): (to, name, arity): from
BORROWED = {
}


def extensions(m):
    """The methods of each class x_NAME (kappa2_esp/ext_*.esp) as models of
    simpos##NAME: kl0 takes a model where the class itself (or one nearer
    the receiver) does not define the method, and it runs with the receiver
    as sent."""
    for cid, t in list(m.lib.templates.items()):
        if not cid.startswith('simpos##x_'):
            continue
        for sec, preds in (('class', t.class_preds), ('instance', t.instance_preds)):
            for p in preds:
                m.models[('simpos##' + cid[len('simpos##x_'):], sec, p.name, p.arity)] = \
                    as_method_of(cid, sec, p.name, p.arity)
    for (to, name, n), frm in BORROWED.items():
        m.models[('simpos##' + to, 'instance', name, n)] = as_method_of('simpos##' + frm, 'instance', name, n)


def as_method_of(cid, sec, name, n):
    def run(m):
        co = m.lib.build(cid)
        return m.run_combined(co, m.lib.send(co, sec, name, n), None)
    return run
