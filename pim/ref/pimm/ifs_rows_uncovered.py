"""The rows of ref/native/ifs_uncovered.py: the PIMOS entries that
ifs_rows.py never had (docs/apps_plan.md 5), and the FGCS'92 benchmark
programs (docs/fgcs92_benchmarks.md).  Kept apart from ifs_rows.py: they
run on ref/native, most on 4 PEs, and none ran on ref/pimm.

A row's keys are ifs_rows.py's (no, archive, doc, serve, typed, printed,
note, mend, alt_of), and the runner's own: n (PEs, default 4), heap
(cells a PE), timeout (seconds), ours {home name: path under pim/},
port (a module whose files(archive) are served), binary, socket, unix.
fidelity: HELD (the archive's text as held), MENDED, PORT, or
RECONSTRUCTED.  An `ours` oracle is (value, how it was computed).
"""
import re

WORK = 'setenv task:package=work'       # ifs_rows.WORK


def _arch(path, member):
    import ifs_sweep
    return ifs_sweep.archive(path)[member]


def _goal(path, member):
    """a goal printed in an archive's file, on one line"""
    return ' '.join(_arch(path, member).decode('latin-1').split())


ROWS = {}

# ---- 92 CMGTP ---------------------------------------------------------
CM = 'solver-prover/klic/CMGTP/CMGTP.tar.gz'
MAN = 'mgtp-manual-E.ps.gz'


def _cmgtp(prob, eng, goal, **kw):
    return dict(no=92, archive=CM, doc='mgtp-manual-E.ps 6.5.2 (pp. 86-88)', fidelity='HELD',
                serve=[(r'KL1/%s_index\.kl1$' % prob, None), (r'KL1/%s\.kl1$' % eng, None)],
                typed=[WORK, 'listener', 'compile(["%s_index","%s"]).' % (prob, eng), 'statistics.', goal], **kw)


ROWS['cmgtp_qg5_7'] = _cmgtp(
    'QG5-7', 'cmgtpLimit5', 'mgtp: do(7,4).',
    printed=[('Number of Failed Branches = 2', MAN + ' p. 82, "Failed Branches : 2"'),
             ('Number of Models = 3', MAN + ' p. 82, "Number of Models : 3"')],
    note='the manual prints this problem run by the Prolog engine; the KL1 engine finds the same')
ROWS['cmgtp_qg5_8'] = _cmgtp(
    'QG5-8', 'cmgtpLimit5', 'mgtp: do(8,4).',
    note='the file as held lacks the public and with_macro lines and calls arg/3: the KLIC translator\'s '
         'output, which the manual says needs correcting by hand for KL1 (6.5.1)')
ROWS['cmgtp_qg5_8_mended'] = dict(
    ROWS['cmgtp_qg5_8'], alt_of='cmgtp_qg5_8', fidelity='MENDED',
    mend=[('CMGTP/KL1/QG5-8_index.kl1', b':- module problem.',
           b':- module problem.\n:- public tm_new/1, tm_member/3, tm_put/4, tm_instances/3,\n'
           b'\tnegative/2,horn/2,nonhorn/2,positive_horn/1,positive_nonhorn/1,c/5.\n:- with_macro pimos.'),
          ('CMGTP/KL1/QG5-8_index.kl1', b'J<Last| \n    arg(J,X,ArgJ),', b'J<Last,vector_element(X,J,ArgJ)| '),
          ('CMGTP/KL1/QG5-8_index.kl1', b'tm_inst_args(Last,Last,X,Lev,Node,Hd,Tl):-\n    arg(Last,X,ArgLast),',
           b'tm_inst_args(Last,Last,X,Lev,Node,Hd,Tl):- vector_element(X,Last,ArgLast) | ')],
    printed=[('Number of Models = 1', MAN + ' p. 85, "No. of Models = 1"'),
             ('Number of Failed Branches = 10', MAN + ' p. 85, "No. of Failed Branches = 10"')],
    note='mended as QG5-7\'s file is by ICOT (its `% arg(J,X,ArgJ)` lines). The printed 10 is the KLIC '
         'engine\'s (KLIC/cmgtp.kl1), another program: this one fails 9 branches')
ROWS['cmgtp_qg5_13'] = _cmgtp(
    'QG5-13', 'cmgtpLimit5', 'mgtp: do(13,4).', heap=40_000_000, timeout=5400,
    printed=[('Number of Failed Branches = 15173', MAN + ' p. 88'), ('Number of Models = 0', MAN + ' p. 88')],
    note='the manual\'s own PIM/m run, do(13,256): 5,498,685,340 reductions, 229 s on 256 PEs')

# ---- 95 RNASA ---------------------------------------------------------
RNA = 'exper-apps/klic/RNASA.tar.Z'
ROWS['rnasa'] = dict(
    no=95, archive=RNA, doc='INSTALL 2-3, src/sample.goal', fidelity='HELD',
    serve=[(r'src/[^/]+\.(kl1|com|goal)$', None)],
    typed=[WORK, 'listener', 'statistics.', '{TAKE compile.com}', '{TAKE relink.com}', 'print_length(100).',
           'print_string_length(1000).', 'print_depth(10).', _goal(RNA, 'RNASA/src/sample.goal')], timeout=9000,
    note='PIM/p\'s program ("Machine: PIM/p 64PEs", INSTALL 1), compiled here from its KL1')
ROWS['rnasa_short'] = dict(
    ROWS['rnasa'], alt_of='rnasa', typed=ROWS['rnasa']['typed'][:-1] + [
        re.sub(r'7843,20,30,\[[0-9,]*\]', '7843,3,5,[300,100,32,10,1]', ROWS['rnasa']['typed'][-1])],
    timeout=600, note='the sample goal with 5 temperatures, 3 cycles of 5 moves in place of 23, 20 of 30 (OURS)')
ROWS['rnasa_obj'] = dict(
    no=95, archive=RNA, doc='INSTALL 2', fidelity='HELD', binary=[r'\.unload$'],
    serve=[(r'src/[^/]+\.(kl1|com|goal)$', None)],
    typed=[WORK, 'listener', '{TAKE setup.com}'],
    note='sa_RNA.unload is PIM/p\'s object format (it begins `rkpatom`), refused by PIM/m\'s loader')

# ---- 94 alignga -------------------------------------------------------
GAV = 'exper-apps/klic/alignga/software.tgz'


def _ga(tail):
    """demo.com's gav:ga goal with its sequences and names, the
    parameters after them ours"""
    t = _goal(GAV, 'software/gav/PIM/demo.com')
    return t[:t.index('[{63,0}')].replace('( [', '([') + tail


ROWS['alignga'] = dict(
    no=94, archive=GAV, doc='INSTALL 2-3, gav/PIM/demo.com', fidelity='HELD', socket=True,
    serve=[(r'gav/PIM/[^/]+$', None)],
    typed=[WORK, 'listener', '{TAKE compile.com}', '{TAKE relink.com}', '{TAKE demo.com}'], timeout=900,
    note='the documented goal places 255 individuals on nodes 1..255 ("Machine: PIM/m 256PEs")')
ROWS['alignga_4pe'] = dict(
    ROWS['alignga'], alt_of='alignga', heap=30_000_000, timeout=1200, wallclock=True,
    typed=[WORK, 'listener', '{TAKE compile.com}', '{TAKE relink.com}', 'print_length(100).',
           _ga('[{3,0}],50,4,97,{7,1,0},20,3135,{{192,26,9,203},10000},Output).')],
    note='demo.com\'s sequences, one group of 3 on nodes 1..3, 4 s a generation, 20 s in all (OURS), '
         'by the real clock: a node computes until its system timer says so, and counted in instructions '
         'those seconds had not passed after 40 minutes of its long string copies. '
         'With groups of one a group empties and to_gav.kl1 to_gav_1/3 then names an unbound GRPID: '
         'a deadlock the Listener reports, the archive\'s own (OBSERVED)')

# ---- 100 new HELIC-II -------------------------------------------------
DRS = 'exper-apps/klic/helic2/drs/drs.tgz'
_TREE = '''Goal : canWithdraw(agent=father,objec
0 :  p >:0!:3<:0
ArgJudge : plausible
0  :             r11:canWithdraw(agent=father,objec
1  :              r1:contract(agent=tarou[age=>{19}
2  :               act4:buy(agent=tarou[age=>{19}],imp
3  :               act5:loan(agent=tarou[age=>{19}],ob
4  :               act6:causality(source=buy(agent=tar
5  :    !J (2)    r6:-valid(a_object=contract(agent
6  :               act5:loan(agent=tarou[age=>{19}],ob
7  :               r1:contract(agent=tarou[age=>{19}
8  :                act4:buy(agent=tarou[age=>{19}],imp
9  :                act5:loan(agent=tarou[age=>{19}],ob
10 :                act6:causality(source=buy(agent=tar
11 :    !J (1)     r2:needAllow(agent=father,a_objec
12 :                r1:contract(agent=tarou[age=>{19}
13 :                 act4:buy(agent=tarou[age=>{19}],imp
14 :                 act5:loan(agent=tarou[age=>{19}],ob
15 :                 act6:causality(source=buy(agent=tar
16 :                act0:isFather(a_object=father,basis
17 :               act10:-allow(agent=father,object=loa
18 :               act0:isFather(a_object=father,basis
19 :              act0:isFather(a_object=father,basis'''.split('\n')
ROWS['helic2_drs'] = dict(
    no=100, archive=DRS, doc='INSTALL 4 (simple example)', fidelity='PORT', n=1, port='helic2_port',
    serve=[(r'data/cntrct\.', None)],
    unix=dict(command='dtransrg', dir='drs/src/TRANS/', sources=['nc.c', 'vect.c', 'y_tab.c', 'lex_yyF.c']),
    typed=[WORK, 'listener', 'compile([{KL1}]).', 'main: main.', 'run cntrct.c', 'ab', '0', 'end', 'quit'],
    printed=[(ln, 'INSTALL 4') for ln in _TREE], timeout=1200,
    app_read=5,     # DRS's own commands after `main: main.` (ifs_sweep.no_return)
    note='DRS, the reasoning system of HELIC-II, the archive\'s KLIC text ported (ref/native/helic2_port.py). '
         'INSTALL\'s `{r11,nil}` shows as `r11(nil)`: PIMOS writes a vector with an atom first as a term')

CUI = 'exper-apps/klic/helic2/cui/cui.tgz'


def _debate():
    """the debate the operation manual prints (man/operation 7): (what the
    user types, the lines the program prints).  A typed line follows a
    prompt and is underlined with `+`; a `%` line is the manual's comment.
    Left out of the second list: the three kinds of line that show a
    vector in braces (RuleInfo, AidInfo, the viewpoints), which PIMOS
    writes as a term, `r11(nil)`"""
    lines = _arch(CUI, 'cui/man/operation').decode('latin-1').split('\n')
    a = next(i for i, x in enumerate(lines) if x.startswith('HELIC-II>compile p type'))
    b = next(i for i, x in enumerate(lines) if x.startswith('HELIC-II>quit'))
    typed, shown = [], []
    for i in range(a, b + 1):
        x = lines[i].rstrip()
        m = re.match(r'(HELIC-II>|[PD]>|Please input number > )(.*)', x)
        if m:
            typed.append(' '.join(m.group(2).split()) if 'set goal' not in x else m.group(2))
        elif x and re.sub(r'%.*', '', x).strip() not in ('', 'ok') and not re.match(r'[ \t]*\+', x):
            if not re.match(r'(RuleInfo|AidInfo|0 : \{)', x) and x not in shown:
                shown.append(x)
    return typed, shown


_SAID, _SHOWN = _debate()
ROWS['helic2_cui'] = dict(
    ROWS['helic2_drs'], archive=CUI, doc='man/operation 7',
    unix=dict(ROWS['helic2_drs']['unix'], dir='cui/src/TRANS/', command='ctransrg'),
    typed=[WORK, 'listener', 'compile([{KL1}]).', 'main: main.'] + _SAID,
    app_read=len(_SAID),    # the debate's lines, read by HELIC-II's prompts (ifs_sweep.no_return)
    printed=[(ln.replace("'show claim'", 'show claim'), 'operation 7' + (' "%s"' % ln if "'show" in ln else '')) for ln in _SHOWN],
    heap=38_000_000, timeout=2400,      # past 24M cells live in the second type table's compilation
    note='CUI, the debate system of HELIC-II, ported the same way: the debate its operation manual prints, '
         'both sides played by the user. It runs to its end; what differs is the prosecutor\'s viewpoint, psp in '
         'the held cntrct.pom, importance_of_civil_code in the manual, whose file is not held. (PIMOS writes '
         '`show claim` without KLIC\'s quotes; compared so)')
ROWS['helic2_cui_manual'] = dict(
    ROWS['helic2_cui'], alt_of='helic2_cui', fidelity='PORT, MENDED',
    mend=[('cui/data/cntrct.pom',
           b'psp := {{r8,r7}<r6,r3<r2,r4<r5,r9<r10,act7a<act7b,act8a<act8b,act9a<act9b}.',
           b'importance_of_civil_code := {r3<r2}.'),
          ('cui/data/cntrct.pom', b'prosecutor0:={ psp }.', b'prosecutor0:={ importance_of_civil_code }.')],
    note='the same with the viewpoint the manual names. INFERENCE: it orders r3 below r2 and nothing else, as '
         'justifying by it turns issue 11 (r2 against r3) to `>` and leaves issue 5 (r6) a `!`')

# ---- the FGCS'92 PIM/m benchmarks -------------------------------------
F92 = 'ref/native/fgcs92/'
PENT = dict(no='FGCS92', archive=None, fidelity='RECONSTRUCTED', doc='TR-531 3.2.1; FGCS\'92 pp. 432-433',
            ours={'pentomino.kl1': F92 + 'pentomino.kl1'})
ROWS['pentomino_8x5'] = dict(
    PENT, typed=[WORK, 'listener', 'compile("pentomino").', 'statistics.', 'pentomino: go(b8x5,2,2,4,Count).'],
    ours_printed=[('Count = 3106', 'fgcs92_oracle.py: a bit-mask search')],
    note='TR-531 Table 2 prints 8,317 K reductions for ICOT\'s program on 4 PEs')
ROWS['pentomino_10x6'] = dict(
    PENT, typed=[WORK, 'listener', 'compile("pentomino").', 'statistics.', 'pentomino: go(b10x6,2,2,4,Count).'],
    ours_printed=[('Count = 9356', 'fgcs92_oracle.py: a bit-mask search; 4 x the 2339 known packings')], timeout=2400)


def _bp(goal, want, **kw):
    return dict(no='FGCS92', archive=None, fidelity='RECONSTRUCTED', doc='TR-531 3.2.1; FGCS\'92 pp. 432-433',
                ours={'bp.kl1': F92 + 'bp.kl1', 'fgcs92.kl1': F92 + 'fgcs92.kl1'},
                typed=[WORK, 'listener', 'compile(["bp","fgcs92"]).', 'statistics.', goal],
                ours_printed=[(want, 'fgcs92_oracle.py: Dijkstra on the same edge costs')], **kw)


ROWS['bestpath_6x6'] = _bp('fgcs92: bestpath(2,2,3,1,T,P).', 'T = {36,4827,293}')
ROWS['bestpath_160x160'] = _bp('fgcs92: bestpath(8,8,20,1,T,P).', 'T = {25600,98776845,6997}',
                               note='TR-531\'s size, whose second phase it prints as 987.7 K reductions on 4 PEs')
ROWS['bestpath_90k'] = _bp('fgcs92: bestpath(15,15,20,1,T,P).', 'T = {90000,795015713,16849}', timeout=900,
                           note='the FGCS\'92 paper\'s size, 90,000 nodes')
ROWS['pdss_bestpath'] = dict(
    no='FGCS92', archive='../pdss.tar.Z', fidelity='RECONSTRUCTED', doc='sample/bestpath.kl1',
    serve=[(r'^sample/bestpath\.kl1$', None)], ours={'bp.kl1': F92 + 'bp.kl1'},
    typed=[WORK, 'listener', 'compile(["bp","bestpath"]).', 'statistics.', 'bestpath: test.', 'bestpath: test1.',
           'bestpath: test2.', 'bestpath: go(8,8,20).'],
    note='ICOT\'s own driver, as held, on the rebuilt module it calls; it prints nothing')

# ---- contract research 96/DH8-12, R-LRPar (2026-12-30) -----------------
# doc/Manual.pimos (4): compile parser_main, gram_main, gram1..gram35 (the
# interactive `compile >` prompt typed as one list here), then its query [2]
# on the sentence it prints. The tables (gram260kl1) are generated by its
# Prolog tools and held already made; the tagger (C) is not needed for the
# printed, already tagged sentence.
RLR = 'contract-research/96/DH8-12/H8-12.tgz'
_RLR_SENT = ('[[prp,i],[md,would],[vb,like],[to,to],[vb,ask],[nn,something],[in,about],'
             '[nn,registration],[to,to],[dt,the],[nn,conference],[null,null]]')
ROWS['rlrpar'] = dict(
    no='R', archive=RLR, doc='doc/Manual.pimos (4) [1]-[2]', fidelity='HELD', n=4,
    serve=[(r'LR_kl1/parser/(parser_main|gram260kl1/gram[_a-z0-9]+)\.kl1$', None)],
    typed=[WORK, 'listener',
           'compile(["parser_main","gram_main",' + ','.join('"gram%d"' % i for i in range(1, 36)) + ']).',
           'parser_main:lrparser(%s,OCTREE).' % _RLR_SENT], timeout=3000,
    note='R-LRPar 1.0 PIMOS version (JAIST, May 1997), gram260 (260 rules, 35 files); the manual prints '
         'no OCTREE. The goal never returns (STOPS, no return), before the main pass ends: lrparser/2\'s '
         'demand-driven balancer (distributing_process, parser_main.kl1 129-133) pairs each get(PE) with a '
         'processor number from a pool of PEs-3 (build_lst_num(2,PEs-1), 38-46: one on 4 PEs), each number '
         'given back only when the goal that took it ends (gram_main.kl1 542-545), and the goals that hold '
         'one wait for results of goals it placed on numbers of their own (gram21.kl1 prp0 sh/re, 103-111: '
         'the parent keeps its number and reads NStk1 from the child at PE1). The program\'s, not the '
         'machine\'s (INFERENCE): numbers do come back across PEs (rlrpar_20_trace), the stop is the '
         'balancer waiting for a number with all of them held (rlrpar_20_want), at the same point under OS '
         'threads and the round-robin with two seeds, the random balancer, which never waits for a number, '
         'runs the same parse to its end (rlrpar_rd, rlrpar_rd_20), and more numbers run further '
         '(rlrpar_64, rlrpar_20_pool) (OBSERVED 2026-12-31)')
ROWS['rlrpar_20'] = dict(
    ROWS['rlrpar'], alt_of='rlrpar', doc='doc/Manual.pimos (4) [1], [3]',
    typed=ROWS['rlrpar']['typed'][:-1] + ['parser_main:lrparser(%s,OCTREE,20).' % _RLR_SENT],
    n=20, note='the manual\'s query [3]: 20 processors, numbers 0 to 19 (build_lst_num(0,PEs), 59-66). It '
               'prints `EPos = 10`, `Length = 11` (illformed_process, 148-161: the main pass found no tree, '
               'the repair begins at word 10) and never returns: the repair\'s parses (addword, delword, '
               'subword, addcagy, delcagy at each position, 166-190) take numbers faster than they give them '
               'back, the balancer\'s deadlock as in rlrpar (INFERENCE; 52,215 and 53,763 reductions in two runs; '
               'the random balancer, query [5], runs to its end)')
ROWS['rlrpar_64'] = dict(
    ROWS['rlrpar'], alt_of='rlrpar', fidelity='HELD, OURS PEs', n=64,
    note='the manual\'s query [2] (all processors) on 64 PEs, OURS: lrparser/2 then hands out 2 to 62 '
         '(61 numbers). The main pass ends (`EPos = 10`, `Length = 11`, as on 20 PEs) and the repair stops '
         'as rlrpar_20\'s, at 106,882 reductions (OBSERVED)')
ROWS['rlrpar_20_pool'] = dict(
    ROWS['rlrpar_20'], fidelity='MENDED', alt_of='rlrpar_20',
    mend=[('H8-12/R-LRPar/LR_kl1/parser/parser_main.kl1',
           b'\tbuild_lst_num(0,LastProc,Resources3),\n\tRequests  = {Requests1,Requests2},\n'
           b'\tResources = {Resources1,Resources2,Resources3},\n'
           b'\tdistributing_process(MergedRequests,MergedResources),',
           b'\tbuild_lst_num(0,LastProc,R0), append(R0,R0,R1), append(R1,R1,R2), append(R2,R2,R3),\n'
           b'\tappend(R3,R3,R4), append(R4,R4,R5), append(R5,R5,Resources3),\n'
           b'\tRequests  = {Requests1,Requests2},\n'
           b'\tResources = {Resources1,Resources2,Resources3},\n'
           b'\tdistributing_process(MergedRequests,MergedResources),')],
    note='query [3] with lrparser/3\'s pool of processor numbers given 64 times over (0..19, 64 '
         'times: 1,280; OURS mend, parser_main.kl1 62): the same 20 PEs. It runs further than rlrpar_20 '
         '(1,901,055 reductions, 36,925 goals waiting; 83,080 with the pool given 8 times over) and stops '
         'the same way: the pool\'s size moves the stop, so the stop is the balancer\'s (OBSERVED 2026-12-31)')
ROWS['rlrpar_20_trace'] = dict(
    ROWS['rlrpar_20'], fidelity='MENDED', alt_of='rlrpar_20',
    mend=[('H8-12/R-LRPar/LR_kl1/parser/parser_main.kl1',
           b'distributing_process([get(R)|Requests],[S|Resources]) :-\n\ttrue |\n\tR = S,\n',
           b'distributing_process([get(R)|Requests],[S|Resources]) :-\n\ttrue |\n\tR = S,\n'
           b'\tshoen:raise(pimos_tag#shell,get_std(out),[putt(give(S),20,20,20),nl,flush(_)]),\n')],
    note='query [3] with each processor number the demand-driven balancer hands out written, '
         '`give(N)` (OURS mend, parser_main.kl1 130-133, the program\'s own write): 201 hand-outs of the '
         '20 numbers, 142 before `EPos`, so numbers come back across PEs; under the one-thread round-robin '
         '(IFS_DET=2, 3) 194 each, 143 before `EPos` (OBSERVED 2026-12-31)')
ROWS['rlrpar_20_want'] = dict(
    ROWS['rlrpar_20'], fidelity='MENDED', alt_of='rlrpar_20',
    mend=[('H8-12/R-LRPar/LR_kl1/parser/parser_main.kl1',
           b'distributing_process([get(R)|Requests],[S|Resources]) :-\n\ttrue |\n\tR = S,\n'
           b'\tdistributing_process(Requests,Resources).\n',
           b'distributing_process([get(R)|Requests],Resources) :-\n\ttrue |\n'
           b'\tshoen:raise(pimos_tag#shell,get_std(out),[putt(want,20,20,20),nl,flush(_)]),\n'
           b'\tdistributing_process1(R,Requests,Resources).\n'
           b'distributing_process1(R,Requests,[S|Resources]) :-\n\ttrue |\n\tR = S,\n'
           b'\tshoen:raise(pimos_tag#shell,get_std(out),[putt(give(S),20,20,20),nl,flush(_)]),\n'
           b'\tdistributing_process(Requests,Resources).\n')],
    note='query [3] with each request the demand-driven balancer takes written, `want`, and each number '
         'it hands out, `give(N)` (OURS mend, parser_main.kl1 130-133): it ends at a `want` with no '
         '`give` after it (217 wants, 216 gives; 195 and 194 under IFS_DET=2): the stop is the balancer '
         'waiting for a number while all 20 are held (OBSERVED 2026-12-31)')
ROWS['rlrpar_20_pool_trace'] = dict(
    ROWS['rlrpar_20_pool'], alt_of='rlrpar_20',
    mend=ROWS['rlrpar_20_pool']['mend'] + ROWS['rlrpar_20_trace']['mend'],
    note='rlrpar_20_pool with rlrpar_20_trace\'s write (OURS mends): more than 23,513 hand-outs (the '
         'window\'s last 200,000 characters) at 40,833,898 reductions before the stop; 3,702 and 3,700 at '
         '5.6M under the round-robin (IFS_DET=2, 3) (OBSERVED 2026-12-31)')
ROWS['rlrpar_rd'] = dict(
    ROWS['rlrpar'], alt_of='rlrpar', doc='doc/Manual.pimos (4) [1], [4]',
    typed=ROWS['rlrpar']['typed'][:-1] + ['parser_main:lrparser_rd(%s,OCTREE).' % _RLR_SENT],
    note='the manual\'s query [4]: random dynamic load balancing (distributing_process_rd, parser_main.kl1 '
         '135-142): the processor numbers 0 to PEs-1 handed out round and round, never waited for. It runs '
         'to its end: OCTREE, 4,053 trees, each written (write_list), with the repair\'s scores (the window '
         'kept, its last 200,000 characters, has lost the EPos line) (15,706,721 reductions, OBSERVED '
         '2026-12-31); the manual prints none to compare')
ROWS['rlrpar_rd_20'] = dict(
    ROWS['rlrpar_rd'], doc='doc/Manual.pimos (4) [1], [5]', n=20,
    typed=ROWS['rlrpar']['typed'][:-1] + ['parser_main:lrparser_rd(%s,OCTREE,20).' % _RLR_SENT],
    note='the manual\'s query [5]: query [4] with 20 processors; the same 4,053 trees (16,218,386 '
         'reductions, OBSERVED 2026-12-31)')

# ---- PIMOS's own src_util KL1 utilities (2026-12-30) -------------------
# pimos.tar.Z src_util/parallel (README 4: compile MLB.kl1; STB.kl1 and
# STB_SOL.kl1) and src_util/plib (its make.com: the plib macro library,
# compiled, unloaded to "plib", made the macro), then plib's own test.kl1
UTIL = '../pimos.tar.Z'
ROWS['util_parallel'] = dict(
    no='U', archive=UTIL, doc='src_util/parallel/README 4', fidelity='HELD',
    serve=[(r'^pimos/src_util/parallel/[^/]+\.kl1$', None)],
    typed=[WORK, 'listener', 'compile(["MLB","STB","STB_SOL"]).', 'relink([stb,stb_solver]).'],
    note='README 4\'s install; the load balancers themselves need a user\'s stb_solver (STB_SOL.kl1 is a '
         'dummy) and are not run')
ROWS['util_parallel_mended'] = dict(
    ROWS['util_parallel'], alt_of='util_parallel', fidelity='MENDED',
    mend=[('pimos/src_util/parallel/MLB.kl1', b'        current_processor(_,XY),', b'        current_node(_,XY),')],
    note='MLB.kl1:197 calls current_processor/2, which its own revision history renames (24-25, '
         '"1992/07/10 current_processor -> current_node") and PIMOS 3.6 does not define (its source names it '
         'only in comments, shell/utils/gc.kl1 27-34): the rename made there too (OURS)')
ROWS['util_plib'] = dict(
    no='U', archive=UTIL, doc='src_util/plib/make.com', fidelity='HELD', n=1,
    serve=[(r'^pimos/src_util/plib/[^/]+\.(kl1|mac|com)$', None)],
    typed=[WORK, 'listener', '{TAKE make.com}', 'compile("test").', 'test:go(W), W=[putl("plib"), getl(L)].', ''],
    note='make.com whole, then its test.kl1 (plib#windowt) with a line and its return typed (OURS)')

# ---- the PIMOS primer's sample programs (2026-12-30) ------------------
# manuals/pimos/primer25.tex.Z ("A Primer for PIMOS", PIMOS 2.5): each
# module the primer prints, served as NAME.kl1 by ref/native/primer_port.py
# (the verbatim block as printed), compiled with the modules it calls, and
# run with the primer's own query where it prints one; where it prints
# none the query is OURS and the row RUNS-NO-ORACLE.  One PE unless the
# sample places goals on nodes.
PRIMER = 'manuals/pimos/primer25.tex.Z'
PR = 'primer25.tex'


def _primer(mods, goals, **kw):
    kw.setdefault('n', 1)
    return dict(no='P', archive=PRIMER, fidelity='HELD', port='primer_port',
                typed=[WORK, 'listener', 'compile([%s]).' % ','.join('"%s"' % m for m in mods)] + goals, **kw)


ROWS['primer_sample1'] = _primer(
    ['sample1'], ['sample1:sieve([2,5,6,8,0,9],Even,Odd).', 'sample1:sieve([1,2,3],E,O).'],
    doc='primer25.tex 590-664, 1343-1345',
    printed=[('Even = [2,6,8,0]', PR + ' 663, "Even=[2,6,8,0]"'), ('Odd = [5,9]', PR + ' 663, "Odd=[5,9]"'),
             ('E = [2]', PR + ' 1344'), ('O = [1,3]', PR + ' 1345')])
ROWS['primer_sample2'] = _primer(
    ['sample2'], ['sample2:check([1,a,"ds",23.5,{a,b}],X).'], doc='primer25.tex 678-705',
    note='as printed, the first clause has no full stop (683)')
ROWS['primer_sample2_mended'] = dict(
    ROWS['primer_sample2'], alt_of='primer_sample2', fidelity='MENDED',
    mend=[('sample2.kl1', b'check([], Out):- true | Out = []\n', b'check([], Out):- true | Out = [].\n')],
    printed=[('X = [integer,atom,string,vector]', PR + ' 702, "X = [integer, atom, string, vector]"')],
    note='the first clause\'s full stop added (OURS)')
ROWS['primer_sample3'] = _primer(
    ['sample1', 'sample3'], ['sample3:go(3,E,O).'], doc='primer25.tex 712-726, 1756-1758',
    printed=[('E = [2]', PR + ' 1757'), ('O = [1,3]', PR + ' 1758')],
    note='prints O = [3,1]: generate(3,..) counts down, so the list is [3,2,1] and sieve keeps its order '
         '(DERIVED from the printed program); the primer\'s own trace of this goal binds O=[3|D] (1476, '
         '1533), so its printed [1,3] (1487, 1758) is sample1\'s answer for [1,2,3] (1345) repeated')
ROWS['primer_sample4'] = _primer(
    ['sample4'], ['sample4:flatten([a,[b,c],[d,[e,f]]],X).'], doc='primer25.tex 792-815',
    note='the primer types sample3:flatten (810), the module is sample4, and prints X = [ c,a,f,e,d,b ], '
         'an order it says "cannot be determined" (816): no oracle')
ROWS['primer_sample5'] = _primer(
    ['sample5'], ['sample5:flatten([a,[b,c],[d,[e,f]]],X).'], doc='primer25.tex 836-850',
    note='no query printed: sample4\'s (OURS)')
ROWS['primer_std_io'] = _primer(
    ['std_io'], ['std_io:create(I,O,M), O=[putl("to standard output")], M=[putl("to message output")], I=[].'],
    doc='primer25.tex 874-890', note='the primer\'s `Input=[ ... ]` filled (OURS)')
ROWS['primer_window'] = _primer(
    ['window'], ['window:create(W), W=[putl("Hit return to exit."), getl(L)].', ''],
    doc='primer25.tex 906-933', note='the return typed (OURS)', app_read=1)
ROWS['primer_file'] = _primer(
    ['file'], ['file:open("sample1.kl1",r,F,S), F=[getl(L)].'], doc='primer25.tex 949-1000',
    note='a file of the run read (OURS)')
ROWS['primer_sample6'] = _primer(
    ['std_io', 'window', 'file', 'sample6'], ['sample6:demo.', 'sample1.kl1', ''], doc='primer25.tex 1012-1058',
    app_read=2,     # the file name and the return, read by sample6's getl (ifs_sweep.no_return)
    note='the file named sample1.kl1, the return typed (OURS)')
ROWS['primer_sample7'] = _primer(['sample7'], ['sample7:foo.'], n=4, doc='primer25.tex 1109-1118')
ROWS['primer_sample8'] = _primer(['sample8'], ['sample8:foo(1,2,3).'], n=4, doc='primer25.tex 1123-1133',
                                 note='nodes 1, 2, 3 (OURS)')
ROWS['primer_sample9'] = _primer(['sample9'], ['sample9:distribute(8).'], n=4, doc='primer25.tex 1136-1175')
ROWS['primer_echo'] = _primer(
    ['echo'], ['echo:go([a,b,c]).', 'echo:go("a b c").'], doc='primer25.tex 1921-1935',
    printed=[('[a,b,c]', PR + ' 1932'), ('"a b c"', PR + ' 1934')],
    note='called at the Listener: PIMOS 3.6\'s shell has an echo of its own, so the shell line would not '
         'show this module')
ROWS['primer_sample10'] = _primer(
    ['file', 'sample10'], ['sample10:go("sample10.kl1").', '5.', '7.', '1.', 'exit.'],
    doc='primer25.tex 2207-2265',
    app_read=4,     # the line numbers and exit., read at sample10's `> ` (ifs_sweep.no_return)
    printed=[('Number of Lines = 42', PR + ' 2256'), ('5 : go(Name):- true|', PR + ' 2258'),
             ('7 : std_inter(IO)@priority($,-100),', PR + ' 2260'), ('1 : :- module sample10.', PR + ' 2262')])
ROWS['primer_timer'] = _primer(['timer'], ['timer:create(T), T=[get_count(C)].'], doc='primer25.tex 2271-2283',
                               note='the primer\'s `Timer = [...]` filled (OURS)')
ROWS['primer_alarm'] = _primer(
    ['timer', 'alarm'], ['alarm:go(0,0,"### Time is up. ###").'], doc='primer25.tex 2322-2345',
    note='at the Listener, 0:00 in place of 17:30 (OURS)')

# name -> (outcome, the first stop's beginning): OBSERVED
PINNED = {
    'cmgtp_qg5_7': ('RUNS-MATCHES', '-'),
    'cmgtp_qg5_8': ('STOPS', 'missing: !ERROR! public declaration not found'),
    'cmgtp_qg5_8_mended': ('RUNS-DIFFERS', '-'),
    'cmgtp_qg5_13': ('RUNS-MATCHES', '-'),
    'rnasa': ('RUNS-NO-ORACLE', '-'),
    'rnasa_short': ('RUNS-NO-ORACLE', '-'),
    'rnasa_obj': ('STOPS', 'compile: !ERROR! illegal unloaded file (Checksum Error)'),
    'alignga': ('STOPS', 'failure: >> Cannot throw the goal to node "4". '),
    'alignga_4pe': ('RUNS-NO-ORACLE', '-'),
    'helic2_drs': ('RUNS-MATCHES', '-'),
    'helic2_cui': ('RUNS-DIFFERS', '-'),
    'helic2_cui_manual': ('RUNS-MATCHES', '-'),
    'pentomino_8x5': ('RUNS-NO-ORACLE', '-'),
    'pentomino_10x6': ('RUNS-NO-ORACLE', '-'),
    'bestpath_6x6': ('RUNS-NO-ORACLE', '-'),
    'bestpath_160x160': ('RUNS-NO-ORACLE', '-'),
    'bestpath_90k': ('RUNS-NO-ORACLE', '-'),
    'pdss_bestpath': ('RUNS-NO-ORACLE', '-'),
    # the primer's samples (2026-12-30, OBSERVED on ref/native)
    # a typed goal that never returns is a stop (owner, 2026-12-31): before
    # it RUNS-DIFFERS by the OURS check `OCTREE =`, now dropped
    'rlrpar': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_20': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_64': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_20_pool': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_20_trace': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_20_want': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_20_pool_trace': ('STOPS', 'no return: parser_main:lrparser('),
    'rlrpar_rd': ('RUNS-NO-ORACLE', '-'),
    'rlrpar_rd_20': ('RUNS-NO-ORACLE', '-'),
    'util_parallel': ('STOPS', 'compile: !ERROR![MLB.kl1@42] in pes_list_sub/ 2 : undefined predicate found : current_processor/ 2'),
    'util_parallel_mended': ('RUNS-NO-ORACLE', '-'),
    'util_plib': ('RUNS-NO-ORACLE', '-'),
    'primer_sample1': ('RUNS-MATCHES', '-'),
    'primer_sample2': ('STOPS', 'compile: !ERROR![sample2.kl1@2] *** Syntax Error ***'),
    'primer_sample2_mended': ('RUNS-MATCHES', '-'),
    'primer_sample3': ('RUNS-DIFFERS', '-'),
    'primer_sample4': ('RUNS-NO-ORACLE', '-'),
    'primer_sample5': ('RUNS-NO-ORACLE', '-'),
    'primer_std_io': ('RUNS-NO-ORACLE', '-'),
    'primer_window': ('RUNS-NO-ORACLE', '-'),
    'primer_file': ('RUNS-NO-ORACLE', '-'),
    'primer_sample6': ('RUNS-NO-ORACLE', '-'),
    'primer_sample7': ('RUNS-NO-ORACLE', '-'),
    'primer_sample8': ('RUNS-NO-ORACLE', '-'),
    'primer_sample9': ('RUNS-NO-ORACLE', '-'),
    'primer_echo': ('RUNS-MATCHES', '-'),
    'primer_sample10': ('RUNS-MATCHES', '-'),
    'primer_timer': ('RUNS-NO-ORACLE', '-'),
    'primer_alarm': ('RUNS-NO-ORACLE', '-'),
}

# the entries with no PIMOS half to run: no -> what was looked at
ABSENT = {
    10: ('DP', 'No PIMOS half is held. kbms-clp/unix/dp.tgz (75 files) is a C and X11 program, DCP-System; '
         'its README and INSTALL name UNIX alone, and no file of it has KL1. The catalogue\'s "Sparc, PIM / '
         'UNIX, PIMOS", "C, KL1" has no archive behind its second half.'),
    90: ('MGTP/G', 'No PIMOS half is held. MGTP-G.tgz calls itself "KL1 version", but its 12 engines count '
         'with KLIC\'s inline C (`:- inline:"#include <stdio.h>"`), so they are KLIC\'s. The PIMOS version '
         'the manual describes (4.2.3, Table 4.4: trans, preTrans, mgtpI-III, s1, termMemoryG .kl1, '
         'mgtpMac.mac, plib.sav, listlib.sav) is in no held archive (searched by member name, 2026-12-27; '
         'contract-research/96 H8-11 has a termMemoryG.kl1, of KLIC\'s). MGTP/G on PIMOS is IFS 22, the '
         'sweep\'s row mgtp.'),
}
