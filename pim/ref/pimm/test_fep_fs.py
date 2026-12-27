#!/usr/bin/env python3
"""Checks of the FEP stand-in's window ungetb (fep.py UNGETB) and of the
user's files on the host (fep_fs.py), on the requests alone: no PIMOS,
no machine, a few seconds.  The live runs that use them are
ref/native/demo.py's goals hist and files and the sessions in
docs/shell_probe_2026-12-23_rows5-6/.

    python3 ref/pimm/test_fep_fs.py        prints one line per failure, then PASS/FAIL

Injections, OBSERVED 2026-12-23 (each patched into a private copy of
ref/pimm and ref/native, restored by copying the file back and cmp;
this file and `demo.py none --n 4 --goals cn,hist,files` run there;
the failing checks, then demo.py's FAIL lines):
  D1  fep.py: ungetb's string not kept      getl after ungetb: the string; ..., then
                                            what is typed | hist, histlis
  D2  fep_fs: a directory's 221 without     pathname of a directory; a node name and ..
      the node name                         in a path | filescmp !ls
  D3  fep_fs: every wildcard matches all    *.kl1; nq*; note.txt.*; no match: abnormal;
                                            then a TypeError (the run fails) | files
                                            ls("dt*"), filescmp !ls, fileslis listing
  D4  fep_fs: putb's bytes dropped          read newest; read version 1; on the host as
                                            text; append | files cat, files host
  D5  fep_fs: delete moves nothing          delete nothing: abnormal; deleted; after
                                            expunge the versions start again at 1; kill
                                            an empty directory; delete a served file |
                                            fileslis deleted., listing, rmdir
  D6  fep_fs: kill refuses directories      kill an empty directory | fileslis rmdir
  D7  fep_fs: make_directory refused        mkdir and the 12 checks after it that use
                                            sub | files cat, host, ls("*.txt"),
                                            ls("dt*"), filescmp !ls, fileslis deleted.,
                                            listing
  D8  fep_fs: purge keeps every version     purge keeps the newest; after expunge ...;
                                            kill an empty directory | (none)
  D9  fep_fs: write_open always version 1   read version 1, then a FileNotFoundError
                                            (the run fails) | (none)
  D10 fep_fs: undelete moves nothing        undelete; undelete a served file |
                                            fileslis listing
  D11 fep_fs: fep_time drops the days       dated with the days in the clock |
      (OBSERVED 2026-12-24, unit test only) (not run)
  D12 fep_fs: pimos.logins's write passed   logins: written; the copy on the host; an
      on (OBSERVED 2026-12-27, D12-D14)     unfinished write is not read; written again
                                            | shell_check passwd
  D13 fep_fs: login files never read back   logins: written; an unfinished write is not
                                            read; written again; devices closed |
                                            shell_check passnew
  D14 fep_fs: login file always version 2   logins: every version kept | (none)
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fep as fepm      # noqa: E402
import fep_fs           # noqa: E402

J = fepm.jis
HOME = '>sys>user>pmpsi'
BASE = {'klicshim.kl1': 'module io.\n', 'nq13_s0.kl1': ':- module main.\n', 'q8.clause': '(q(1,1);\n'}
bad = []


def check(name, ok):
    if not ok:
        bad.append(name)
        print('FAIL', name)


def base_file(name):
    if name not in BASE:
        return None
    data = fep_fs.text_to_jis(BASE[name].encode())
    return fepm.FileData(data, 'PSI::%s>%s.1' % (HOME, name),
                         fepm.attribute_string('pmpsi', 'pmpsi', '20-May-93', '00:00:00', '20-May-93',
                                               '00:00:00', 1, len(data), 0))


def new(root):
    fs = fep_fs.FepFs(root, HOME, base_file, lambda: sorted(BASE))
    return fs, fepm.Fep(lambda p: J('held\n') if p == J('pimos:pimos.logins') else None, getb_unit=2, fs=fs)


def req(f, dev, *msg):
    return f.request(dev, list(msg))


def names(reply):
    return fepm.unjis(reply[1]).split('\n')[:-1] if reply[0] == 1 else None


def read(f, dev, path):
    st = req(f, dev, 201, b'', 0, 0, J(path))
    if st != [1]:
        return None
    out = b''
    while True:
        r = req(f, dev, 210, 100)
        if r[0] != 1:
            break
        out += r[1]
    req(f, dev, 60)
    return fepm.unjis(out)


def write(f, dev, path, text, code=202):
    if req(f, dev, code, b'', 0, 0, J(path)) != [1]:
        return False
    req(f, dev, 111, J(text))
    req(f, dev, 112)
    return req(f, dev, 60) == [1]


def dir_do(f, dev, path, *msg):
    if req(f, dev, 204, b'', 0, 0, J(path)) != [1]:
        return 'no dir'
    r = req(f, dev, *msg)
    req(f, dev, 60)
    return r


def main():
    # -- the text on the host: JIS <-> text, lossless
    for text in (b'a\tb c\n', b'x := [1,2] % "q"\n', b'\xa4\xa2\xb4\xc1\n', b''):
        j = fep_fs.text_to_jis(text)
        check('round trip %r' % text, fep_fs.jis_to_text(j) == text)
    odd = bytes([0x00, 0x41, 0x23, 0x41])
    check('raw JIS kept behind ESC $ B', fep_fs.jis_to_text(odd) == fep_fs.JIS_MARK + odd
          and fep_fs.text_to_jis(fep_fs.jis_to_text(odd)) == odd)

    # -- ungetb on a window (row 5)
    f = fepm.Fep(lambda p: None)
    f.script.clear()        # no login: only the typed lines
    check('window made', req(f, 28, 104, b'', 0, 0) == [1])
    check('ungetb answered [1]', req(f, 28, 114, J('cn')) == [1])
    check('ungetb shown', f.log[-1] == (28, 'cn'))
    check('getl held', req(f, 28, 110) is None)
    f.script.append(('getl', ''))
    f.idle()
    check('getl after ungetb: the string', f.messages[-1] == ('<', 28, [1, J('cn')]))
    req(f, 28, 114, J('ab'))
    req(f, 28, 110)
    f.script.append(('getl', 'cd'))
    f.idle()
    check('getl after ungetb: the string, then what is typed', f.messages[-1] == ('<', 28, [1, J('abcd')]))
    req(f, 28, 110)
    f.script.append(('getl', 'ef'))
    f.idle()
    check('ungetb used once', f.messages[-1] == ('<', 28, [1, J('ef')]))

    # -- without a file system: as before
    f = fepm.Fep(lambda p: None)
    try:
        req(f, 34, 202, b'', 0, 0, J(HOME + '>x.txt'))
        check('no fs: write_open raises', False)
    except fepm.FepError:
        pass

    root = tempfile.mkdtemp(prefix='fepfs_')
    try:
        fs, f = new(root)
        # the home as before while nothing is written
        r = dir_do(f, 40, HOME, 237, J('*.*'))
        check('home listing unchanged', r == [1, fepm.listing([n + '.1' for n in sorted(BASE)])])
        check('nothing on the host', os.listdir(root) == [])
        check('read a served file', read(f, 41, HOME + '>klicshim.kl1') == 'module io.\n')
        # write, read back, versions
        check('write_open', write(f, 42, HOME + '>note.txt', 'one\n'))
        check('write again', write(f, 42, HOME + '>note.txt', 'two\n'))
        check('read newest', read(f, 43, HOME + '>note.txt') == 'two\n')
        check('read version 1', read(f, 43, HOME + '>note.txt.1') == 'one\n')
        f.ticks = 16 * (3600 * 1000 + 2000)     # the FEP's clock: 01:00:02
        write(f, 42, HOME + '>dated.txt', 'x\n')
        req(f, 43, 201, b'', 0, 0, J(HOME + '>dated.txt'))
        check('dated by the FEP clock', fepm.unjis(req(f, 43, 222)[1]).split('\n')[2:4] == ['20-May-93', '01:00:02'])
        req(f, 43, 60)
        f.ticks = 16 * ((33 * 86400 + 3600) * 1000)   # 33 days on, 01:00:00 (as 304 answers)
        write(f, 42, HOME + '>later.txt', 'x\n')
        req(f, 43, 201, b'', 0, 0, J(HOME + '>later.txt'))
        check('dated with the days in the clock', fepm.unjis(req(f, 43, 222)[1]).split('\n')[2:4] == ['22-Jun-93', '01:00:00'])
        req(f, 43, 60)
        check('on the host as text', open(os.path.join(root, 'sys/user/pmpsi/note.txt.2'), 'rb').read() == b'two\n')
        check('append', write(f, 44, HOME + '>note.txt', 'more\n', code=203)
              and read(f, 43, HOME + '>note.txt') == 'two\nmore\n')
        req(f, 45, 202, b'', 0, 0, J(HOME + '>p.kl1'))
        check('pathname of a written file', req(f, 45, 221) == [1, J('PSI::%s>p.kl1.1' % HOME)])
        req(f, 45, 60)
        # wildcards
        L = lambda d, w: names(dir_do(f, 46, d, 237, J(w)))  # noqa: E731
        check('*.kl1', L(HOME, '*.kl1') == ['klicshim.kl1.1', 'nq13_s0.kl1.1', 'p.kl1.1'])
        check('nq*', L(HOME, 'nq*') == ['nq13_s0.kl1.1'])
        check('note.txt.*', L(HOME, 'note.txt.*') == ['note.txt.1', 'note.txt.2'])
        check('no match: abnormal', dir_do(f, 46, HOME, 237, J('zz*')) == [5])
        # directories: make, list, change to, pathname
        check('mkdir', req(f, 47, 205, b'', 0, 0, J(HOME + '>sub')) == [1] and req(f, 47, 60) == [1])
        check('mkdir again: abnormal', req(f, 48, 205, b'', 0, 0, J(HOME + '>sub')) == [5])
        check('*.* lists the directory', 'sub' in L(HOME, '*.*'))
        check('pathname of a directory', dir_do(f, 49, HOME + '>sub', 221) == [1, J('PSI::%s>sub' % HOME)])
        check('a node name and .. in a path', dir_do(f, 49, 'PSI::' + HOME + '>sub>..', 221)
              == [1, J('PSI::' + HOME)])
        check('the base directories', L('>', '*') == ['sys'] and L('>sys>user', '*.*') == ['pmpsi'])
        check('no such directory', req(f, 50, 204, b'', 0, 0, J('>usr')) == [5])
        check('write in sub', write(f, 51, HOME + '>sub>a.txt', 'a\n'))
        # rmdir is kill in the parent: not while it holds a file
        check('kill a full directory: abnormal', dir_do(f, 52, HOME, 239, J('sub')) == [5])
        # delete, deleted, undelete, purge, expunge
        D = lambda *m: dir_do(f, 53, HOME + '>sub', *m)  # noqa: E731
        check('delete', D(231, J('a.txt')) == [1])
        check('delete nothing: abnormal', D(231, J('a.txt')) == [5])
        check('deleted', names(D(238, J('*.*'))) == ['a.txt.1'])
        check('undelete', D(232, J('a.txt')) == [1] and names(D(237, J('*.*'))) == ['a.txt.1'])
        check('undelete nothing: normal', D(232, J('zz')) == [1])
        write(f, 51, HOME + '>sub>a.txt', 'b\n')
        write(f, 51, HOME + '>sub>a.txt', 'c\n')
        check('purge keeps the newest', D(233, J('*.*')) == [1] and names(D(237, J('*.*.*'))) == ['a.txt.3'])
        D(231, J('*.*'))
        check('expunge', D(235) == [1] and D(238, J('*.*')) == [5])
        check('after expunge the versions start again at 1',
              write(f, 51, HOME + '>sub>a.txt', 'd\n') and names(D(237, J('*.*.*'))) == ['a.txt.1'])
        D(231, J('*.*'))
        D(235)
        check('kill an empty directory', dir_do(f, 52, HOME, 239, J('sub')) == [1]
              and not os.path.exists(os.path.join(root, 'sys/user/pmpsi/sub')))
        # a served file deleted: copied to the host first, then hidden
        check('delete a served file', dir_do(f, 54, HOME, 231, J('q8.clause')) == [1]
              and 'q8.clause.1' not in L(HOME, '*.*')
              and names(dir_do(f, 54, HOME, 238, J('*.*'))) == ['q8.clause.1'])
        check('undelete a served file', dir_do(f, 54, HOME, 232, J('q8.clause')) == [1]
              and read(f, 55, HOME + '>q8.clause') == '(q(1,1);\n')
        # PIMOS's login files (row 50): the held file until one is written,
        # then the copy under ROOT/.pimos; any other pimos: name refused
        P = 'pimos:pimos.logins'
        copy = os.path.join(root, '.pimos', 'pimos.logins.2')
        check('logins: the held file first', read(f, 56, P) == 'held\n')
        check('logins: written', write(f, 57, P, '{"pimos","abc"}.\n') and read(f, 56, P) == '{"pimos","abc"}.\n')
        check('logins: the copy on the host', os.path.exists(copy) and open(copy).read() == '{"pimos","abc"}.\n')
        check('logins: an unfinished write is not read', req(f, 58, 202, b'', 0, 0, J(P)) == [1]
              and read(f, 56, P) == '{"pimos","abc"}.\n' and req(f, 58, 60) == [1])
        check('logins: written again', write(f, 57, P, 'x\n') and read(f, 56, P) == 'x\n')
        check('logins: every version kept', os.path.exists(copy) and os.path.exists(copy[:-1] + '3'))
        check('logins: another pimos: name refused', req(f, 59, 202, b'', 0, 0, J('pimos:pimos.conf')) == [5])
        check('logins: not a user path', req(f, 59, 201, b'', 0, 0, J('>.pimos>pimos.logins')) == [5])
        check('devices closed', not fs.dirs and not fs.writing and not f.files)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print('test_fep_fs: %s (%d failed)' % ('FAIL' if bad else 'PASS', len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
