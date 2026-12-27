#!/usr/bin/env python3
"""The demonstrations of SIMPOS's TCP/IP (docs/simpos/tcpip.md), each on PSIs
of their own in one host process, over real sockets on 127.0.0.1.  OURS: the
scripts and the texts typed; the programs' labels are in the document.

    python3 -I psi/tcpip_demos.py [NAME ...] [--png DIR]

  menu     the network menu, and FTP's window working a second PSI's server
  cgs      gog-esp's held installer copying files from a second PSI by FTP
  cgsnet   the same when the second PSI has no FTP: by pathnames with a node
  talk     GRAPE's held talk between two PSIs
  telnet   the telnet window on pimfep's held control server of a second PSI
  mail     mail between two users, one unknown, and the bulletin board
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
for _d in ('ref/pimm', 'asm', 'tools'):
    sys.path.append(os.path.join(HERE, '..', _d))
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_tools  # noqa: E402
import tcpip as T  # noqa: E402

A, B = 'icpsi123', 'icpsi248'       # B HELD (CGS_INSTALLER.esp's default node)
keys = FB.key_script


def click(x, y):
    return ['mouse', 'l', x, y]


def listens(node, port, kind='tcp'):
    """when NODE's PORT is open"""
    return lambda psi: psi.net.lookup(kind, T.HOSTS[node], port)


def said(text, times=1):
    """when the PSI's programs have written TEXT that often"""
    return lambda psi: psi.wrote.count(text) >= times


def file_text(psi, path):
    """the text of a file, or None"""
    f = psi.m.fs_lookup(psi.m.get_slot(K.ClassRef('simpos##directory'), 'root'), path, 0)
    c = f and K.deref(psi.m.get_slot(f, 'contents'))
    return T.text8(c).decode('iso2022_jp') if isinstance(c, K.Str) else None


def names(psi, path):
    d = psi.m.fs_lookup(psi.m.get_slot(K.ClassRef('simpos##directory'), 'root'), path, 0)
    return sorted({K.deref(K.deref(e).args[0]).text for e in FB.walk(psi.m.get_slot(d, 'entries'))}) if d else None


class Pair:
    """two PSIs: the second runs until the first has ended"""

    def __init__(self, first, second):
        self.a, self.b = first, second
        until = second.until
        second.until = lambda p: first.over and (until is None or until(p))

    def run(self):
        T.run(self.b, self.a)
        return self


CGS = '>sys>user>cgs'
# OURS: the list the installer reads (`["name", version, ...].`, the form
# HELD: update/3); no cgs.ptf, which no archive holds, so nothing is loaded
CGS_FILES = {'install.init': '["read.me", 1, "board.dat", 2].\n', 'read.me': 'CGS, from icpsi248\n',
             'board.dat': '19 19\nkuro\n'}


def cgs(ftp=True, net=None):
    import gog_esp
    import mendels
    net = net or tempfile.mkdtemp()
    ts, _dropped = T.held_classes(gog_esp.text('CGS_INSTALLER.esp'), 'user', 'CGS_INSTALLER.esp')

    def place(m):
        for name, text in CGS_FILES.items():
            simpos_tools.place(m, CGS, name, text)
    conf = T.config()
    if not ftp:
        line = '        simpos##ftp_spawn_server,5;     % ftp_server\n'
        assert conf.count(line) == 1
        conf = conf.replace(line, '')
    b = T.Psi(B, net, setup=place, conf=conf, coordinator=False)
    end = 'CGS のインストール/バージョンアップを終了します'
    a = T.Psi(A, net, setup=mendels.install_fonts, compiled=ts, programs=['user##auto_install'], batches=[
        (listens(B, 2000), T.shot('cgs_1_form')), (0.2, T.shot('cgs_1_form')), (0, [click(60, 62)]),
        (said(end), T.shot('cgs_2_done')), (0, keys(''))], until=lambda p: not names_open(p))
    return Pair(a, b)


def names_open(psi):
    """whether a socket of one's own calls is still open"""
    return [n for n in psi.net.socks if n not in psi.net.bound and n not in [w[0] for w in psi.net.waits]]


def talk(net=None):
    """each user types once the held program has written its prompt `>`: before that the keys go to another window"""
    import fuzclust
    net = net or tempfile.mkdtemp()

    def grape(m):
        fuzclust.install(m)
        for x in ('getl_shows', 'early_text'):          # standard_io_window.esp's switches for this program
            m.set_slot(K.ClassRef('simpos##standard_io_window'), x, K.Atom('on'))
    a = T.Psi(A, net, setup=grape, programs=['user##two_psi_talk'], batches=[
        (listens(B, 2000), T.shot('talk_1_node')), (0.2, T.shot('talk_1_node')), (0, keys(B)),
        (said('>'), keys('hello from 123')), (said('this is 248'), T.shot('talk_2_a')),
        (0.2, T.shot('talk_2_a')), (0, keys('exit'))], until=lambda p: 'exit' in b.wrote)
    b = T.Psi(B, net, setup=grape, batches=[
        (lambda p: said('hello from 123')(p) and said('>')(p), keys('this is 248')), (0.2, T.shot('talk_3_b'))])
    return Pair(a, b)


CONTROL = 2011
CONTROL_LINE = '%d,pimos_scsi_fep_control;' % CONTROL       # the name HELD (remote_pimfep_executor); the number OURS
# OURS: the FEP's own program in place of pimfep##pimscsi_fep, whose SCSI board
# is not here; the rest of the control server is held code
FEP = '''class pimscsi_fep has nature simpos##as_program;
:create(Class, F, S) :- :new(Class, F), F!report := S;
instance attribute report := 0;
:goal(F) :- :new(#pimfep##pimos_scsi_front_end, X), S = F!report, :put(S, X); end.'''
GO = '''class fep_control has nature as_program; instance
:goal(_) :- :go(#pimfep##remote_pimfep_executor); end.'''


def fep(m):
    ts, failed = espc.compile_text(FEP, 'pimfep')
    assert not failed, failed
    for t in ts:
        T.add_class(m, t)


def telnet(net=None):
    net = net or tempfile.mkdtemp()
    conf = T.config(CONTROL_LINE)
    b = T.Psi(B, net, conf=conf, texts=[GO], programs=['fep_control'], setup=fep)
    a = T.Psi(A, net, conf=conf, programs=['telnet'], batches=[
        (listens(B, CONTROL), keys('%s %d' % (B, CONTROL))), (said('900: Welcome to PIMFEP(icpsi248)'), keys('help')),
        (said('kill: Kill PIMFEP executor'), keys('status')), (said('PIMFEP is running!!'), keys('bye')),
        (said('Connection closed.'), T.shot('telnet_1')), (0, [['key', 27]])], until=lambda p: not names_open(p))
    return Pair(a, b)


def mail(net=None):
    net = net or tempfile.mkdtemp()

    def box(user, n):
        return lambda p: file_text(p, '>sys>tcpip>mail>%s>m%d' % (user, n))
    a = T.Psi(A, net, user='hiroyuki', programs=['tcpip_mail'], batches=[
        (listens(B, 25), keys('send reiko@icpsi248 bboard@icpsi248 tanaka@icpsi248', 'the demo', 'Can we show talk',
                              '.at three', '.')),
        (box('hiroyuki', 1), keys('show 1')), (said('tanaka@icpsi248 does not take it.'), T.shot('mail_1_sent')),
        (0, keys('quit'))])
    b = T.Psi(B, net, user='reiko', programs=['tcpip_mail'], batches=[
        (box('reiko', 1), T.shot('mail_2_notice')), (box('bboard', 1), keys('list', 'show 1', 'board')),
        (0.2, T.shot('mail_3_read')), (0, keys('mine', 'delete 1', 'list', 'quit'))])
    return Pair(a, b)


def menu(net=None):
    net = net or tempfile.mkdtemp()
    b = T.Psi(B, net, setup=lambda m: simpos_tools.place(m, CGS, 'read.me', CGS_FILES['read.me']))
    a = T.Psi(A, net, programs=['network_menu'], batches=[
        (listens(B, 21), T.shot('menu_1')), (0.2, T.shot('menu_1')), (0, [click(*MENU_FTP)]),
        (said('FTP> '), keys('connect ' + B, 'user me', 'pass me', 'cwd ' + CGS, 'lcwd >sys>tcpip', 'dir', 'get read.me',
                             'put host.dat there', 'dir', 'get nothing', 'delete there')),
        (said('250 Deleted.'), T.shot('ftp_1')), (0, keys('quit'))], until=lambda p: not names_open(p))
    return Pair(a, b)


MENU_FTP = (690, 500)       # MEASURED on the drawn screen

DEMOS = dict(menu=menu, cgs=cgs, cgsnet=lambda net=None: cgs(False, net), talk=talk, telnet=telnet, mail=mail)


def main(argv):
    out = argv[argv.index('--png') + 1] if '--png' in argv else None
    chosen = [a for a in argv[1:] if a in DEMOS] or list(DEMOS)
    for name in chosen:
        pair = DEMOS[name]().run()
        for p in (pair.a, pair.b):
            print('%s on %s wrote:' % (name, p.node))
            print('\n'.join('    ' + x for x in p.wrote.split('\n') if x.strip()))
            for s, png in p.shots.items():
                if out and name != 'cgsnet':
                    path = os.path.join(out, 'tcpip_%s.png' % s)
                    with open(path, 'wb') as f:
                        f.write(png)
                    print(path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
