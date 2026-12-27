#!/usr/bin/env python3
"""The SIMPOS class table_file, for the sessions that use it (KWIC, CIL).
OURS module: the class and its models, moved here from psi/kwic_esp.py
(2026-12-15) so the census row CLS-table_file has one body shared by the
applications that need it.  Not a stand-in in psi/standin/: a new stand-in
class there is inherited by the pimmcsp classes and moves test_csp's rows
(psi/readme/kwic_esp.md "Kept in the driver"), so each session installs it.

What the class is (PRINTED): "a table file is an ordered collection of
fixed-length records ... When a file is created, the record size must be
specified", TR-059 PDF p16 (folio 12) (2), OCR ndl; TR-055 PDF p16 "a
table file which stores fixed-length records".  No held source or
interface list.

Its users (HELD USAGE):
  - KWIC's dbFile (kwic-esp-002 dbFile.esp:13-233): make_only/4 with the
    record size in bytes, get_data/2 the file's buffer (a heap vector of
    record_size/4 words: dbFile divides its length by RecordSize/4),
    move/2 and read/1, write/1 at the record position, file_marker/2 and
    number/2, read_data/2 and write_data/2 (the header record 0), open/1,2,
    close/1, full_pathname/2, and :retrieve(#directory, ...) finding it
    again by its path (get_table_file/2, :158-164).
  - CIL's index_file and key_file (cil ms_idx.esp:381-1600, a B-tree of
    records): make/4 and make_only/4 (#table_file, ^File, Path, RecordSize),
    open/4 (#table_file, ^File, Path, IO_mode) on a file made before,
    record_size/2, data_buffer/2 (the buffer, as get_data/2: data_file
    :1470, :1493), set_data_buffer/2 (the caller's vector as the buffer:
    read_one_record/4 :1304-1308 makes a vector, sets it, moves and reads,
    then uses the vector), move/2, read/1, write/1, go_to_end/1 then
    write/1 to add a record and file_marker/2, number/2 for its place
    (add_one_record/3 :1322-1327), remove/1 at the position (:1057, :1394).

INFERENCE from those uses: read/1 copies the record at the position into
the buffer and FAILS past the last record (dbFile make_only/5's
`(:read(TableFile), !; set_first(Buffer, 1))` on a new file); write/1
copies the buffer to the record at the position (one past the last adds a
record); neither moves the position (dbFile moves first, :180-181,
:204-207); read_data/2 gives the record at the position as a new vector
and write_data/2 writes a vector there (sync/3, :214-222); the marker is
the file, its number the position (as dbFile's own file_marker/2, :142);
go_to_end/1 moves to one past the last record; remove/1 makes the record
at the position free (OURS: its words zeroed; the B-tree never reads a
removed node again); make/4 is make_only/4 (open/1,2 do nothing here);
open/4 finds the table file the path names, and fails on a path with no
table file.  OURS: the records held on the Python side (m.kwic_tables, the
name kept from KWIC), the file placed in its directory as a binary_file
is; open and close do nothing.  Since F6 eighteenth (2026-12-27) directory
retrieve/3 runs as ESP (standin/directory.esp), which asks each node it
meets is_directory/1 and `version`: a table file is no directory (as
binary_file answers) and has no version (-1), OURS.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SRC = """class table_file has
instance
attribute name := 0, full_name := 0, directory := 0, record_size := 0, data := 0, position := 0, version := -1;
:full_pathname(F, Name) :- Name = F!full_name;
:open(F);
:open(F, Mode);
:close(F);
:file_marker(F, F);
:number(F, N) :- N = F!position;
:move(F, N) :- F!position := N;
:get_data(F, F!data);
:set_data_buffer(F, V) :- F!data := V;
:data_buffer(F, F!data);
:record_size(F, F!record_size);
:is_directory(F) :- fail;
:not_directory(F);
end.
"""


def tables(m):
    if not hasattr(m, 'kwic_tables'):
        m.kwic_tables = {}
    return m.kwic_tables


def make_only(m):
    """table_file make_only/4 (#table_file, ^File, Pathname, RecordSize):
    a new, empty table file in the directory the path names (the same
    name replaced: OURS)"""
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
    tables(m)[f.serial] = (f, [])
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


def open4(m):
    """table_file open/4 (#table_file, ^File, Pathname, IO_mode): the table
    file the path names (module head), or fail"""
    import kl0 as K
    import simpos_fs
    p = K.deref(m.x[1])
    if not isinstance(p, K.Str):
        raise K.Refusal('simpos', 'table_file open/4 on %r' % (p,))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    f = m.fs_lookup(root, simpos_fs.text_of(p.codes()), 0)
    if not isinstance(f, K.Instance) or f.cid != 'simpos##table_file' or f.serial not in tables(m):
        return m.fail()
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


def _table(m, reg, what):
    import kl0 as K
    f = K.deref(m.x[reg])
    if not isinstance(f, K.Instance) or f.serial not in tables(m):
        raise K.Refusal('simpos', 'table_file %s on %r' % (what, f))
    return f, tables(m)[f.serial][1], K.deref(m.get_slot(f, 'position'))


def _words(v):
    import kl0 as K
    return [K.deref(a) for a in K.deref(v).args]


def read(m):
    """table_file read/1 (module head)"""
    import kl0 as K
    f, recs, pos = _table(m, 0, 'read/1')
    if not 0 <= pos < len(recs):
        return m.fail()
    data = K.deref(m.get_slot(f, 'data'))
    data.args[:] = list(recs[pos])
    return m.proceed()


def write(m):
    """table_file write/1 (module head)"""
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


def read_data(m):
    """table_file read_data/2 (module head): (^Vector, File), the receiver
    last"""
    import kl0 as K
    f, recs, pos = _table(m, 1, 'read_data/2')
    if not 0 <= pos < len(recs):
        return m.fail()
    return m.proceed() if m.unify(m.x[0], K.Vec(list(recs[pos]), heap=True)) else m.fail()


def write_data(m):
    """table_file write_data/2 (module head)"""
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


def go_to_end(m):
    """table_file go_to_end/1 (module head): one past the last record"""
    f, recs, _pos = _table(m, 0, 'go_to_end/1')
    m.set_slot(f, 'position', len(recs))
    return m.proceed()


def remove(m):
    """table_file remove/1 (module head): the record at the position freed
    (its words zeroed, OURS)"""
    import kl0 as K
    f, recs, pos = _table(m, 0, 'remove/1')
    if not 0 <= pos < len(recs):
        raise K.Refusal('simpos', 'table_file remove/1 at %r of %d records' % (pos, len(recs)))
    recs[pos] = [0] * len(recs[pos])
    return m.proceed()


MODELS = {('class', 'make_only', 4): make_only, ('class', 'make', 4): make_only,
          ('class', 'open', 4): open4,
          ('instance', 'read', 1): read, ('instance', 'write', 1): write,
          ('instance', 'read_data', 2): read_data, ('instance', 'write_data', 2): write_data,
          ('instance', 'go_to_end', 1): go_to_end, ('instance', 'remove', 1): remove}


def install(m):
    """the class into the package simpos, and its models, for this
    session"""
    import espc
    ts, failed = espc.compile_text(SRC, 'simpos')
    assert not failed, failed
    for t in ts:
        assert not t.refusals and t.id not in m.lib.templates, t.id
        t.standin = True
        m.lib.add(t)
    for (sec, name, n), f in MODELS.items():
        m.models[('simpos##table_file', sec, name, n)] = f
