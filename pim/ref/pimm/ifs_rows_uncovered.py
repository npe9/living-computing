"""stub"""
import re

WORK = 'setenv task:package=work'
CM = 'solver-prover/klic/CMGTP/CMGTP.tar.gz'
ROWS = {}
PINNED = {}
ABSENT = {}


def cmgtp(prob, eng, goal, **kw):
    return dict(no=92, archive=CM, serve=[(r'KL1/%s_index\.kl1$' % prob, None), (r'KL1/%s\.kl1$' % eng, None)],
                typed=[WORK, 'listener', 'compile(["%s_index","%s"]).' % (prob, eng), 'statistics.', goal], **kw)


ROWS['cmgtp_qg5_7'] = cmgtp('QG5-7', 'cmgtpLimit5', 'mgtp: do(7,4).')
ROWS['cmgtp_qg5_8'] = cmgtp('QG5-8', 'cmgtpLimit5', 'mgtp: do(8,4).')
ROWS['cmgtp_qg5_8_mended'] = dict(
    ROWS['cmgtp_qg5_8'], alt_of='cmgtp_qg5_8',
    mend=[('CMGTP/KL1/QG5-8_index.kl1', b':- module problem.',
           b':- module problem.\n:- public tm_new/1, tm_member/3, tm_put/4, tm_instances/3,\n'
           b'\tnegative/2,horn/2,nonhorn/2,positive_horn/1,positive_nonhorn/1,c/5.\n:- with_macro pimos.'),
          ('CMGTP/KL1/QG5-8_index.kl1', b'J<Last| \n    arg(J,X,ArgJ),', b'J<Last,vector_element(X,J,ArgJ)| '),
          ('CMGTP/KL1/QG5-8_index.kl1', b'tm_inst_args(Last,Last,X,Lev,Node,Hd,Tl):-\n    arg(Last,X,ArgLast),',
           b'tm_inst_args(Last,Last,X,Lev,Node,Hd,Tl):- vector_element(X,Last,ArgLast) | ')])
ROWS['cmgtp_qg5_13'] = cmgtp('QG5-13', 'cmgtpLimit5', 'mgtp: do(13,4).', heap=40_000_000, timeout=5400)


def _arch(path, member):
    import ifs_sweep
    return ifs_sweep.archive(path)[member]


RNA = 'exper-apps/klic/RNASA.tar.Z'
GAV = 'exper-apps/klic/alignga/software.tgz'


def _ga(module, tail):
    """demo.com's gav:ga goal with its sequences and names, the
    parameters after them ours"""
    t = _goal(GAV, 'software/gav/PIM/demo.com')
    cut = t.index('[{63,0}')
    return t[:cut].replace('gav:ga(', module + ':ga(').replace('( [', '([') + tail


def _goal(path, member):
    """a goal printed in an archive's file, on one line"""
    return ' '.join(_arch(path, member).decode('latin-1').split())


ROWS['rnasa'] = dict(
    no=95, archive=RNA, serve=[(r'src/[^/]+\.(kl1|com|goal)$', None)],
    typed=[WORK, 'listener', 'statistics.', '{TAKE compile.com}', '{TAKE relink.com}', 'print_length(100).',
           'print_string_length(1000).', 'print_depth(10).', _goal(RNA, 'RNASA/src/sample.goal')], timeout=9000)
ROWS['rnasa_short'] = dict(ROWS['rnasa'], typed=ROWS['rnasa']['typed'][:-1] + [
    re.sub(r'7843,20,30,\[[0-9,]*\]', '7843,3,5,[300,100,32,10,1]', ROWS['rnasa']['typed'][-1])], timeout=600)
ROWS['rnasa_obj'] = dict(
    no=95, archive=RNA, serve=[(r'src/[^/]+\.(kl1|com|goal)$', None)], binary=[r'\.unload$'],
    typed=[WORK, 'listener', '{TAKE setup.com}', _goal(RNA, 'RNASA/src/sample.goal')], timeout=900)
ROWS['alignga'] = dict(
    no=94, archive=GAV, serve=[(r'gav/PIM/[^/]+$', None)], socket=True,
    typed=[WORK, 'listener', '{TAKE compile.com}', '{TAKE relink.com}', '{TAKE demo.com}'], timeout=900)
GTOOL = '{TAKE compile.com}', '{TAKE relink.com}', 'print_length(100).'
ROWS['alignga_4pe'] = dict(
    alt_of='alignga',
    no=94, archive=GAV, serve=[(r'gav/PIM/[^/]+$', None)], socket=True, heap=30_000_000,
    typed=[WORK, 'listener', *GTOOL,
           _ga('gav', '[{3,0}],50,4,97,{7,1,0},20,3135,{{192,26,9,203},10000},Output).')], timeout=600)

F92 = 'ref/native/fgcs92/'
ROWS['pentomino_8x5'] = dict(
    no='FGCS92', archive=None, ours={'pentomino.kl1': F92 + 'pentomino.kl1'},
    typed=[WORK, 'listener', 'compile("pentomino").', 'statistics.', 'pentomino: go(b8x5,2,2,4,Count).'])
ROWS['pentomino_10x6'] = dict(
    no='FGCS92', archive=None, ours={'pentomino.kl1': F92 + 'pentomino.kl1'},
    typed=[WORK, 'listener', 'compile("pentomino").', 'statistics.', 'pentomino: go(b10x6,2,2,4,Count).'], timeout=900)


def _bp(goal, **kw):
    return dict(no='FGCS92', archive=None, ours={'bp.kl1': F92 + 'bp.kl1', 'fgcs92.kl1': F92 + 'fgcs92.kl1'},
                typed=[WORK, 'listener', 'compile(["bp","fgcs92"]).', 'statistics.', goal], **kw)


ROWS['bestpath_6x6'] = _bp('fgcs92: bestpath(2,2,3,1,T,P).')
ROWS['bestpath_160x160'] = _bp('fgcs92: bestpath(8,8,20,1,T,P).')
ROWS['bestpath_90k'] = _bp('fgcs92: bestpath(15,15,20,1,T,P).', timeout=900)
ROWS['pdss_bestpath'] = dict(
    no='FGCS92', archive='../pdss.tar.Z', serve=[(r'^sample/bestpath\.kl1$', None)],
    ours={'bp.kl1': F92 + 'bp.kl1'},
    typed=[WORK, 'listener', 'compile(["bp","bestpath"]).', 'statistics.', 'bestpath: test.', 'bestpath: test1.',
           'bestpath: test2.', 'bestpath: go(8,8,20).'])

DRS = 'exper-apps/klic/helic2/drs/drs.tgz'
ROWS['helic2_drs'] = dict(
    no=100, archive=DRS, port='helic2_port', typed=[WORK, 'listener', 'compile([{KL1}]).'], timeout=900)
