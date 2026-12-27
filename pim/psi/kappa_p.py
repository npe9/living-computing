#!/usr/bin/env python3
"""Kappa-P, ICOT's parallel database management system (IFS No.13): its KL1
half on PIMOS, its files on SIMPOS through its own ESP class
kappaP##kappa_file_io.

    python3 psi/kappa_p.py live SNAP [--record TAPE] [--shots PREFIX] [--window FILE]
    python3 psi/kappa_p.py replay psi/app_tapes/kappa_p.json.gz
    python3 psi/kappa_p.py compare FILE    FILE (a run's --window) against the
                          reports the archive's doc/reporting.doc prints

Archive: docs/nonlocal/ifs/kbms-clp/pimos/kappa-p.tar.Z, read in memory only
(its COPYRIGHT; nothing of it is written to the repository).

INSTALL's session (1)-(7), then the reporting examples of
doc/reporting.doc section 3 on tables made as they show, then records read
back, a shutdown, and the database running again with its records
(readme/kappa_p.md: what is printed, what is OURS, each stop)."""
import re
import struct
import sys

import app_link as A
import esp_c_standins as E

LDBMS = 'LDBMS000'
SHELL, MOP, YES_NO = r'Shell>> *$', r'mop> *$', r'<y/n> *$'
SU_AT = (400, 400)              # in the window `su` opens

# SIMPOS binary_file as the archive's io.esp uses it.  Bodies OURS, app-local.
def _file(m, reg):
    import kl0 as K
    f = K.deref(m.x[reg])
    if not hasattr(m, 'kappa_files'):
        m.kappa_files = {}
    return f, m.kappa_files.setdefault(f.serial, dict(bytes=bytearray(), at=0, n=None, data=None))


def _string(m, codes):
    import kl0 as K
    s = K.Str('')
    s.set_codes(codes)
    return s


def file_open(m):
    import kl0 as K
    import simpos_fs
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    f = m.fs_lookup(root, simpos_fs.text_of(K.deref(m.x[1]).codes()), 0)
    if not isinstance(f, K.Instance) or f.cid != 'simpos##binary_file':
        return m.fail()
    return m.proceed() if m.unify(m.x[0], f) else m.fail()


def file_new_buffer(m):
    import kl0 as K
    _f, b = _file(m, 2)
    if K.deref(m.x[1]) != 16:
        raise K.Refusal('simpos', 'binary_file new_buffer/3: elements of 16 bits only')
    b['n'], b['data'] = K.deref(m.x[0]), None
    return m.proceed()


def file_move(m):
    import kl0 as K
    _file(m, 1)[1]['at'] = K.deref(m.x[0])
    return m.proceed()


def file_put_data(m):
    import kl0 as K
    b = _file(m, 1)[1]
    d = K.deref(m.x[0])
    if isinstance(d, K.Vec):
        # `double_bytes:{0}` (io.esp:172), the older form of the constant
        # double_bytes#{..}, which espc leaves the term it reads
        colon, kind, codes = [K.deref(x) for x in d.args]
        if (colon, kind) != (K.Atom(':'), K.Atom('double_bytes')):
            raise K.Refusal('simpos', 'binary_file put_data/2 of %r' % (d,))
        b['data'] = [K.deref(x) for x in codes.args]
    else:
        b['data'] = list(d.codes())
    return m.proceed()


def file_write(m):
    f, b = _file(m, 0)
    raw = struct.pack('>%dH' % len(b['data']), *b['data'])
    b['bytes'].extend(bytes(max(0, b['at'] + len(raw) - len(b['bytes']))))
    b['bytes'][b['at']:b['at'] + len(raw)] = raw
    b['at'] += len(raw)
    m.set_slot(f, 'size', len(b['bytes']))
    return m.proceed()


def file_read(m):
    _f, b = _file(m, 0)
    raw = bytes(b['bytes'][b['at']:b['at'] + 2 * b['n']])
    b['data'] = list(struct.unpack('>%dH' % (len(raw) // 2), raw))
    b['at'] += len(raw)
    return m.proceed()


def file_get_data(m):
    return m.proceed() if m.unify(m.x[0], _string(m, _file(m, 1)[1]['data'])) else m.fail()


def file_volume(m):
    """the volume a file is on: here the file stands for it, sync/1 is
    all that is asked of it and the model writes at once"""
    return m.proceed() if m.unify(m.x[0], m.x[1]) else m.fail()


def _yes(m):
    return m.proceed()


MODELS = {('simpos##binary_file', 'class', 'open', 4): file_open}
for _n, _a, _f in (('new_buffer', 3, file_new_buffer), ('move', 2, file_move), ('put_data', 2, file_put_data),
                   ('write', 1, file_write), ('read', 1, file_read), ('get_data', 2, file_get_data),
                   ('volume', 2, file_volume), ('sync', 1, _yes), ('close', 1, _yes)):
    MODELS[('simpos##binary_file', 'instance', _n, _a)] = _f


class AppendFiles:
    """a file opened by 203, append (the manipulator's log): 111 puts its
    bytes at the file's end, 112 is answered (fep_services.md 2.2; the
    base class serves only the open and the close)"""

    def request(self, dev, msg):
        import fep as F
        if dev in self.appending and msg[0] == F.PUTB and len(msg) == 2:
            self.appended[self.appending[dev]] += msg[1]
            return [F.NORMAL]
        if dev in self.appending and msg == [F.FLUSH]:
            return [F.NORMAL]
        return super().request(dev, msg)


# -- the files and lines a user writes -------------------------------------------

def startup(sample):
    """INSTALL (5)'s start-up file: the sample src/mop/startup. cut to its
    first LDBMS (one PE; the second is on node 1), the names those of
    doc/reporting.doc's examples.  OURS"""
    text = sample[:sample.index(b'ldbms("LDBMS001")')] + b'end.\n'
    for old, new in ((b"'CLM_Table'", b"'CommandLog'"), (b'(srv_tbl)', b'(srv_tbl1)'), (b'>LG000', b'>RL000')):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


def database_init(sample):
    """INSTALL (6.2)'s file: the sample src/dbi/database.init cut the same
    way, each file of 1000 pages as doc/reporting.doc's example.  OURS"""
    text = sample[:sample.index(b'ldbms("LDBMS001")')]
    text, n = re.subn(rb'(control|index|record|overflow)\(\d+\)', rb'\1(1000)', text)
    assert n == 4
    return text


def records():
    """300 records for test3, doc/reporting.doc's count; what they hold is
    not printed.  OURS: a key and six strings, sized so that the record
    area takes two extents' worth of pages as the example's"""
    return ''.join('{"a%03d",[%s]}.\n' % (i, ','.join('"value%03d-%d"' % (i, k) for k in range(1, 7)))
                   for i in range(1, 301)).encode()


def table(name):
    """a table as doc/reporting.doc's test3: the schema its last line
    prints, ten pages an extent (metadata.doc 2 (1) (b))"""
    return ('metadata:create_table(%s(primitive,{attr1(single,[type(string),access(indexed)]),'
            'attr2(set,[type(string)])},[attr2],nil),'
            '[record_area(10,10),index_area(10,10),location("%s")],sdb)' % (name, LDBMS))


# INSTALL (1)'s group `kappa` registered at run time through PIMOS's group
# device (e-user.tex, "Group device": set_up, get_all_info; the super user's
# only) with super_pimos and pmpsi, the checkpoint's user, as its members.
# INSTALL edits PIMOS's file pimos.groups, read at PIMOS's start.  OURS
GROUP = ('shoen:raise(pimos_tag#task,general_request,[user(normal([create(group(normal('
         '[get_all_info(normal(G)),set_up([{"kappa",2,[0,102],[]}|G],S)],_,_)))],_,_))]).')


def prompts(n):
    """the manipulator has prompted N times"""
    return lambda psi: psi.pimos_window().count('mop>') >= n


class KappaP(A.App):
    name = 'kappa_p'
    archive = 'kbms-clp/pimos/kappa-p.tar.Z'
    esp = r'^src/(flm/io|emu/kappaPITR)\.esp$'      # ESPcatalog.com's
    package = 'kappaP'
    # one PE: the priorities of the DBMS's processes, unload's buffer
    # (native_pim), the watch over the LDBMS (two alarms, then the user)
    prio, insurance, alarms = True, 2_000_000, 2
    heap_limit, memory = 150_000_000, 530_000_000
    budget = 10 ** 12
    # tbpds_fmt.kl1 is an older version (get_format_vector/5; its caller
    # sends 6): the archive's tbpds_fmt.kl1.1 in its place.  INFERENCE
    serve = [(r'^src/.*\.(kl1|mac|com|init)$', 'src/'), (r'^src/lib/option\.$', 'lib>option'),
             (r'^src/tbp/datasearch/tbpds_fmt\.kl1\.1$', 'tbp>datasearch>tbpds_fmt.kl1')]
    # tbp.kl1's put_cmd_log1/9 gives the command log normal(Name), the
    # atom table's whole answer, where its reader takes a name
    # (clm.kl1 make_table_string/6: an atom or a string): the log fails at
    # the first table command.  sri_tbl.kl1:130 takes the answer apart, as
    # done here.  OURS
    mends = {'src/tbp/main/tbp.kl1': [(b'get_atom_name(CmdName,CmdNameStr)',
                                       b'get_atom_name(CmdName,normal(CmdNameStr))')]}
    fep = (AppendFiles,)
    # the `su` window is the held pimfep##pimos_standard_io_window: it types
    # back what it reads itself (put_code/3 @d0: putc/2), and its read of a
    # password (getl_without_echo/2 @272) turns no echo off, so read/2 does
    # not echo there.  INFERENCE from the held code; the shared stand-in
    # echoes, as the login's window needs
    standin_adds = {'standard_io_window': E.SIO_OPERATORS}
    standin_edits = {'standard_io_window': E.SIO_LINE + [('pending := [], echo := on,', 'pending := [], echo := off,')]}
    psi_dirs = ['>sys>kappaP']                      # INSTALL (5)
    lines = ['setenv task:package=work', 'take("KL1comp.com")', 'unload:package(work,"kappaP")', 'su']
    screens = {'password': 'kappa_p_1_su.png'}

    @property
    def served_ours(self):
        files = self.members()
        return {'cmp>update.com': b'compile(["tbp>update>tbprep.kl1"])\n',   # KL1comp.com takes it; not held
                'startup.': startup(files['src/mop/startup.']),
                'src>dbi>database.init': database_init(files['src/dbi/database.init']),
                'test3.data': records()}

    def install(self, m):
        m.models.update(MODELS)

    def actions(self):
        def mop(line, n, cite):
            return (['prompt', MOP, line], prompts(n), line, cite)

        def shell(line, what, cite):
            return (['prompt', SHELL, line], None, what, cite)
        return [
            (['type'] + list(SU_AT) + ['super_pimos'], None, 'user', 'INSTALL (6.1); su_body.kl1'),
            (['type'] + list(SU_AT) + [''], None, 'password', 'e-sysman.tex, the logins at release'),
            (['pimos', 'setenv task:package=work', 'setenv kappa:startup_file="startup."', 'shell &', 'listener &'],
             None, 'windows', 'manipulator.doc 8.1'),
            (['listener', GROUP], None, 'group', 'INSTALL (1)'),
            (['pimos', 'manipulator'], A.pimos_shows('S = normal'), 'manipulator', 'INSTALL (6.1)'),
            (['listener', 'database_initialize:initialize("src>dbi>database.init").'], prompts(1), 'initialize',
             'INSTALL (6.2)'),
            # the manipulator opened the files before they had a page and
            # keeps their size, 0: `running` is refused until it starts again
            (['prompt', MOP, 'running'], A.pimos_shows('[3]'), 'running', 'INSTALL (6.3)'),
            (['prompt', YES_NO, 'y'], None, 'detail', 'manipulator.doc 6.2'),
            mop('exit', 2, 'INSTALL (7)'),
            shell('manipulator', 'manipulator again', 'INSTALL (6.1)'),
            mop('running', 3, 'INSTALL (6.3)'),
            (['prompt', SHELL, table('test1')], prompts(4), 'test1', 'reporting.doc 3 (2)'),
            shell(table('test2'), 'test2', 'reporting.doc 3 (2)'),
            shell(table('test3'), 'test3', 'reporting.doc 3 (3)'),
            shell('add_records:go(test3) <= file("test3.data")', 'records', 'src/tools/add_record.kl1'),
            shell('reporting:database', 'report database', 'reporting.doc 3 (1)'),
            shell('reporting:table_list', 'report list', 'reporting.doc 3 (2)'),
            shell('reporting:table(test3)', 'report table', 'reporting.doc 3 (3)'),
            shell('search_records:go(test3,attr1="a007")', 'search', 'src/tools/search_record.kl1'),
            shell('read_records:go(test3,*,3)', 'read', 'src/tools/read_record.kl1'),
            mop('?', 4, 'manipulator.doc 3.1'),
            mop('state', 5, 'manipulator.doc 3.2'),
            mop('state("%s")' % LDBMS, 6, 'manipulator.doc 3.3'),
            mop('shutdown', 7, 'manipulator.doc 4.1'),
            mop('?', 8, 'manipulator.doc 3.1'),
            mop('running', 9, 'manipulator.doc 2.1'),
            (['prompt', SHELL, 'search_records:go(test3,attr1="a300")'], prompts(10), 'search again',
             'src/tools/search_record.kl1'),
            mop('shutdown', 10, 'manipulator.doc 4.1'),
            mop('exit', 11, 'INSTALL (7)'),
            (['check'], None, 'over', '')]


# -- the reports doc/reporting.doc prints ----------------------------------------

def held_doc(name):
    from espc import esplex
    return esplex.decode(APP.members()['doc/' + name])[0]


def fields(text):
    """a report's text -> [(field, value)] in its order: `Name : value`, a
    table's row under its first cell, words alone; white space and the
    capitals of a name do not count (the two versions differ in them)"""
    out, part = [], ''
    for line in text.split('\n'):
        line = ' '.join(line.split('%')[0].split())
        m = re.match(r'(.*?) ?: (.*)$', line)
        if re.match(r'[A-Z]{3} informatio', line):
            part = line[:4]
        if not line or set(line) == {'-'}:
            continue
        if m:
            out.append((part + m[1].lower(), m[2]))
        elif re.match(r'(Control|Index|Record|Overflow) File', line):
            w = line.split()
            out.append((' '.join(w[:2]).lower(), ' '.join(w[2:])))
        elif re.match(r'\d+ ', line):
            w = line.split()
            out.append(('%srow %s' % (part, w[1] if not w[1].isdigit() else w[0]), ' '.join(w)))
        else:
            out.append((line.lower(), ''))
    return out


def report(text, name):
    """the report the shell command NAME wrote, its first after
    `reporting:NAME` in reporting.doc or in a run's window (which does
    not show what was typed: found by its first line)"""
    first = {'database': 'Database name', 'table_list': 'DATABASE NAME', 'table': 'Table name'}[name]
    body = text[text.index('\n ' + first if '\n ' + first in text else '\t ' + first):]
    ends = [body.find(e, 1) for e in ('Shell>>', '\n (')]
    return fields(body[:min([e for e in ends if e > 0] + [len(body)])])


def compare(window):
    """{report: (same, differ, printed only, ours only)}: field names, a
    differing one with (printed, ours)"""
    doc, out = held_doc('reporting.doc'), {}
    doc = doc[doc.index('Shell>> reporting:database'):]
    for name in ('database', 'table_list', 'table'):
        p, q = report(doc, name), report(window, name)
        dp, dq = dict(p), dict(q)
        out[name] = ([k for k, v in p if dq.get(k) == v],
                     {k: (v, dq[k]) for k, v in p if k in dq and dq[k] != v},
                     [k for k, _v in p if k not in dq], [k for k, _v in q if k not in dp])
    return out


APP = KappaP()
if __name__ == '__main__':
    if sys.argv[1:2] == ['compare']:
        for _name, (_same, _differ, _p, _q) in compare(open(sys.argv[2]).read()).items():
            print('%s: %d fields as printed: %s' % (_name, len(_same), '; '.join(_same)))
            for _k, _v in _differ.items():
                print('  %s: printed %r, ours %r' % ((_k,) + _v))
            print('  only printed: %s; only ours: %s' % (_p, _q))
        sys.exit(0)
    sys.exit(APP.main(sys.argv))
