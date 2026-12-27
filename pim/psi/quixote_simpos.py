"""SIMPOS methods QUIXOTE's persistent-object manager calls (IFS No.11,
src/QS/pm/pm_simIF.esp, its macro bank's "aliases for methods") that the
stand-ins lacked.  App-local: installed by quixote.Quixote.install only.

make/4 and remove/4 of a file are cil.py's.  Here, remove/4 of a directory,
both `_with_wildcard` methods of class directory, and the output file's
operator pool (getOutputFile/2 there).
HELD USAGE gives their argument places; no held text prints them.  The bodies
are OURS."""
import fnmatch

import cil
import kl0 as K
import simpos_files

DIRECTORY = 'simpos##directory'
OUTPUT = 'simpos##standard_output_file'


def items(lst):
    out, lst = [], K.deref(lst)
    while isinstance(lst, K.Cons):
        out.append(K.deref(lst.args[0]))
        lst = K.deref(lst.args[1])
    return out


def as_list(xs):
    out = K.NIL
    for x in reversed(xs):
        out = K.Cons(x, out)
    return out


def text(m, i, what):
    s = K.deref(m.x[i])
    if not isinstance(s, K.Str):
        raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos', 'directory %s on %r' % (what, s))
    return s.text


def keep_but(m, d, gone):
    """directory D without the files (or directories) GONE"""
    m.set_slot(d, 'entries', as_list([e for e in items(m.get_slot(d, 'entries'))
                                      if not any(K.deref(e.args[1]) is x for x in gone)]))


def matching(m, pattern):
    """(the directory a pattern names, its entries matching the last part)"""
    where, _, last = pattern.rpartition('>')
    root = m.get_slot(K.ClassRef(DIRECTORY), 'root')
    d = m.fs_lookup(root, where or '>', 0)
    if not isinstance(d, K.Instance) or d.cid != DIRECTORY:
        return None, []
    return d, [e for e in items(m.get_slot(d, 'entries')) if fnmatch.fnmatchcase(K.deref(e.args[0]).text, last)]


def remove_with_wildcard4(m):
    """:remove_with_wildcard(#directory, ^Files, Pattern, _).  HELD USAGE:
    pm_simIF.esp:31-32, the list first as in retrieve_with_wildcard/4 beside
    it.  INFERENCE: every version of the files that match leaves its
    directory, and Files is the list of {Name, File}; a pattern no file
    matches gives [] and succeeds (rename_db's caller, :506-509, removes four
    kinds of file in one conjunction whether or not each kind is there).
    A directory that matches is left (OURS)."""
    d, hit = matching(m, text(m, 1, 'remove_with_wildcard/4'))
    if d is None:
        return m.fail()
    hit = [e for e in hit if K.deref(e.args[1]).cid != DIRECTORY]
    keep_but(m, d, [K.deref(e.args[1]) for e in hit])
    return m.proceed() if m.unify(m.x[0], as_list(hit)) else m.fail()


def rename_with_wildcard6(m):
    """:rename_with_wildcard(#directory, From, To, _, _, _).  HELD USAGE:
    pm_simIF.esp:34-35 and its eight calls, :501-514.  INFERENCE from those
    calls: `*` in To is the file's whole name before its last `.`: they
    rename `1.ctrl` and `1_*.src` to `*.<backup type>` and these back to
    `*.ctrl`, `*.src`, which keeps the version and node numbers under no
    other reading.  No match succeeds, as above; the last three arguments
    are never used and stay unbound (OURS)."""
    old, new = text(m, 0, 'rename_with_wildcard/6'), text(m, 1, 'rename_with_wildcard/6').rpartition('>')
    d, hit = matching(m, old)
    if d is None:
        return m.fail()
    if new[0] != old.rpartition('>')[0]:
        raise K.Refusal('simpos', 'directory rename_with_wildcard/6 to another directory: %r' % '>'.join(new[::2]))
    full, new_entry = m.get_slot(d, 'full_name').text, {}
    for e in hit:
        name = new[2].replace('*', K.deref(e.args[0]).text.rpartition('.')[0])
        node = K.deref(e.args[1])
        m.set_slot(node, 'name', K.Str(name))
        m.set_slot(node, 'full_name', K.Str('%s>%s.%d' % (full, name, m.get_slot(node, 'version'))))
        new_entry[id(node)] = K.Vec([K.Str(name), node])
    m.set_slot(d, 'entries', as_list([new_entry.get(id(K.deref(e.args[1])), e) for e in items(m.get_slot(d, 'entries'))]))
    return m.proceed()


def pools(m):
    if not hasattr(m, 'quixote_pools'):
        m.quixote_pools = []                # (output file, its operator pool)
    return m.quixote_pools


def pool_of(m, out):
    return next((p for f, p in pools(m) if f is out), None)


def get_unparsing_operator(m):
    """:get_unparsing_operator(Out, ^Pool) on a standard_output_file.  HELD
    USAGE: pm_simIF.esp:752-756 getOutputFile/2, which takes `local` out of
    the pool and gives it back.  INFERENCE: as standin/standard_io_buffer.esp's:
    the file's pool, a new operator_pool the first time.  Body OURS."""
    out = K.deref(m.x[1])
    pool = pool_of(m, out)
    if pool is None:
        pool = K.new_instance(m.lib, 'simpos##operator_pool', m)
        pools(m).append((out, pool))
    return m.proceed() if m.unify(m.x[0], pool) else m.fail()


def set_unparsing_operator(m):
    """:set_unparsing_operator(Out, Pool): the pool kept (as above)"""
    out, pool = K.deref(m.x[1]), K.deref(m.x[0])
    pools(m)[:] = [(f, p) for f, p in pools(m) if f is not out] + [(out, pool)]
    return m.proceed()


def putt2(plain):
    """putt/2 (simpos_files output_putt) for a file given a pool: the names
    remove_operator/2 took out are written as plain atoms (OURS, as
    apps_simpos writes a window with its unparsing pool)"""
    def model(m):
        pool = pool_of(m, K.deref(m.x[1]))
        gone = [K.deref(a).name for a in items(m.get_slot(pool, 'removed'))] if pool is not None else []
        if not gone:
            return plain(m)
        keep = simpos_files._WRITE_OPS
        simpos_files._WRITE_OPS = {k: v for k, v in simpos_files.write_ops().items() if k not in gone}
        try:
            return plain(m)
        finally:
            simpos_files._WRITE_OPS = keep
    return model


def install(m):
    m.models.update(MODELS)
    key = (OUTPUT, 'instance', 'putt', 2)
    m.models[key] = putt2(m.models[key])


def remove4(m):
    """:remove(#directory, ^File, Pathname, _): cil.directory_remove4, and for
    a directory as pm_simIF.esp uses it: `remove the database itself`
    (:457-458 rm_all/6, whose directory still holds the versions' files) and
    :427 rmdir/6, which asks for an empty one itself.  INFERENCE: the directory
    leaves its parent, files and all.  Body OURS."""
    path = text(m, 1, 'remove/4')
    root = m.get_slot(K.ClassRef(DIRECTORY), 'root')
    d = m.fs_lookup(root, path, 0)
    if not isinstance(d, K.Instance) or d.cid != DIRECTORY:
        return cil.directory_remove4(m)
    parent = m.fs_lookup(root, path.rpartition('>')[0] or '>', 0)
    if not isinstance(parent, K.Instance):
        return m.fail()
    keep_but(m, parent, [d])
    return m.proceed() if m.unify(m.x[0], d) else m.fail()


MODELS = {
    (OUTPUT, 'instance', 'get_unparsing_operator', 2): get_unparsing_operator,
    (OUTPUT, 'instance', 'set_unparsing_operator', 2): set_unparsing_operator,
    (DIRECTORY, 'class', 'make', 4): cil.directory_make4,
    (DIRECTORY, 'class', 'remove', 4): remove4,
    (DIRECTORY, 'class', 'remove_with_wildcard', 4): remove_with_wildcard4,
    (DIRECTORY, 'class', 'rename_with_wildcard', 6): rename_with_wildcard6,
}
