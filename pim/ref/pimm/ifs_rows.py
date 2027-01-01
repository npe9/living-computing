"""The rows of ref/pimm/ifs_sweep.py: one per held IFS PIMOS archive
(43, plus Distributed Pool's PIMOS archive and AITEC's H9-07, which hold
PIMOS objects), how its documentation says to run it, what it printed,
and PINNED, the outcome observed.  The evidence for each row (file:line
in the archive) is docs/ifs_apps.md.

A row's keys: no (the catalogue number, icot_software_survey.md 3),
archive (under docs/nonlocal/ifs), doc (where the procedure is), serve
(regex over member names, and where to serve: None flat in HOME, 'DIR/'
the tree below DIR as HOME>A>B, '>sys>user>X>' flat in that directory),
typed (the lines, at the shell's prompt; `listener` first where the
documentation types at the Listener), printed (value, citation), needs
('simpos' / 'other': the outcome rule of ifs_sweep.CLASSIFY), budget
(instructions), static (outcome, first stop) for a row not run, and
note.  `{KL1}` in a typed line is the served .kl1 files' names, sorted,
quoted and comma-separated (OURS: for a package whose documentation
says only "compile all the .kl1 files").
"""

SIMPOS_BUDGET = 60_000_000   # the KL1 half tried: enough to see its compile through or stop

# The prompt checkpoint's login task package is pimos (the Listener:
# "DEFAULT PACKAGE : pimos"), and PIMOS refuses to register a user's
# module there: loading pia_s2.exe as is gave `module registration error
# : pimos:: ...` for every module and `Load Failed` (OBSERVED 2026-11-26).
# A user's login would have had its own package; rows that load objects
# first set the task package to work, R8's and R9's package (OURS).
WORK = 'setenv task:package=work'

# name -> (outcome, the first stop's beginning): OBSERVED, see ifs_apps.md
PINNED = {
    # E1 (docs/speed_e1.md, 2026-12-04): the rows that were BUDGET, run
    # under PyPy with --budget 1G or 3G to their ends (each row's budget
    # comment says where); none of them spends its budget now
    'mgtp': ('RUNS-DIFFERS', '-'),
    'mgtp_tarZ': ('RUNS-DIFFERS', '- (code identical to mgtp.tgz: row mgtp)'),
    # mgtp_n (2026-12-31, owner decision: schedule-dependent values): the
    # committed run prints Ncalc = 23; seed 18 prints the manual's 18; no
    # seed prints its Delta (ifs_sweep CLASSIFY `schedule`)
    'mgtp_n': ('RUNS-DIFFERS', '- (Result = unsat: matched; Ncalc = 18: schedule-dependent, '
                               'matched under seed 18; Delta: differs)'),
    'h907_nseq': ('RUNS-MATCHES', '-'),
    'h907_nseq+alt': ('STOPS', 'compile: Shell>> *** Syntax Error ***'),
    'h907_nogc': ('RUNS-MATCHES', '-'),
    'h907_shell': ('RUNS-MATCHES', '-'),
    'aya': ('STOPS', 'missing: !ERROR! unable to open file : ayaparse'),
    'aya+alt': ('RUNS-MATCHES', '-'),
    'gdcc': ('RUNS-DIFFERS', '-'),
    'laputa': ('RUNS-NO-ORACLE', '-'),
    'multialign': ('RUNS-NO-ORACLE', '-'),
    'multialign+alt': ('RUNS-NO-ORACLE', '-'),
    'multialign_run': ('RUNS-MATCHES', '-'),
    'dpool': ('RUNS-NO-ORACLE', '-'),
    'ldlib': ('STOPS', 'compile: !ERROR![misc.kl1@0] *** Syntax Error ***'),
    'ldlib+alt': ('STOPS', 'compile: !ERROR![misc.kl1@0] *** Syntax Error ***'),
    # ldlib_mended: since 2026-12-30 two samples' with_macro order turned
    # round too (the row's comment): compile_all ends `Compilation(s)
    # Succeeded` (ref/native, 208,714,427 instructions)
    'ldlib_mended': ('RUNS-NO-ORACLE', '-'),
    # ppss: past the merger's refusal (2026-12-27, ref_merger_wait.py) the
    # application's own: ioutil.kl1 73 ends a wrapped list in a plain [],
    # where this PIMOS wants atom([]) (inptfilter.kl1 153-156)
    'ppss': ('STOPS', 'failure: Error> buffer: output_filter Info> illegal wrapped term in putwt'),
    # ppss_mended (2026-12-30): the list tail wrapped; README's three steps
    # run, the two programs' every world printed (compute: 2, 20, 90;
    # cycle: five worlds), each checked by hand against the .ar2 text
    'ppss_mended': ('RUNS-NO-ORACLE', '-'),
    'colodex': ('RUNS-NO-ORACLE', '-'),
    'colodex+alt': ('RUNS-NO-ORACLE', '-'),
    # mmi, mssd: since the float stubs (2026-11-30) b_floating_point_multiply
    # waits on its unbound input (asm/pimm_stubs.py FLOAT_FORMS) and the
    # runs spend their budgets; before, both stopped there (no stub).
    # mmi ran to its end under E1 (120,697,672 instructions); since the
    # Listener's ` Error>` rule (ifs_sweep.LISTENER_ERROR, 2026-12-04,
    # owner) its `Error> multiply_keyed_bag` report is the stop, no
    # longer RUNS-NO-ORACLE
    'mmi': ('RUNS-NO-ORACLE', '-'),
    'rodin': ('RUNS-NO-ORACLE', '-'),
    'rodin+alt': ('RUNS-NO-ORACLE', '-'),
    'rodin_run': ('RUNS-NO-ORACLE', '-'),
    'dulcinea': ('STOPS', 'missing: !ERROR! undefined module : soc2:: f '),
    # waiting for input at its own prompt (owner decision 2026-12-31)
    'dulcinea+alt': ('RUNS-NO-ORACLE', '- (waits at its own prompt dul:[49]%)'),
    'aligndp': ('NEEDS-SIMPOS', '-'),
    'alignsa': ('NEEDS-SIMPOS', '-'),
    'cbcdss': ('NEEDS-SIMPOS', 'budget'),
    'celplace': ('NEEDS-SIMPOS', 'budget'),
    'cohlex': ('NEEDS-SIMPOS', 'budget'),
    'consort': ('NEEDS-SIMPOS', 'budget'),
    'consort+alt': ('NEEDS-SIMPOS', 'budget'),
    'desq': ('NEEDS-SIMPOS', 'budget'),
    'desq+alt': ('NEEDS-SIMPOS', 'budget'),
    'examds': ('NEEDS-SIMPOS', 'budget'),
    'gog_kl1': ('NEEDS-SIMPOS', 'budget'),
    'gog_kl1+alt': ('NEEDS-SIMPOS', 'budget'),
    'gpsstap': ('NEEDS-SIMPOS', 'budget'),
    'logisim': ('NEEDS-SIMPOS', 'budget'),
    'logisim+alt': ('NEEDS-SIMPOS', 'budget'),
    'lsirout': ('NEEDS-SIMPOS', '-'),
    'mendels': ('NEEDS-SIMPOS', '-'),
    'pmonitor': ('NEEDS-SIMPOS', 'missing: !ERROR! unable to open file : chart_ctl'),
    'pmonitor+alt': ('NEEDS-SIMPOS', 'budget'),
    'seqanal': ('NEEDS-SIMPOS', 'budget'),
    'seqanal+alt': ('NEEDS-SIMPOS', 'budget'),
    'sme': ('NEEDS-SIMPOS', 'budget'),
    'exreps': ('NEEDS-SIMPOS', 'budget'),
    'kl1graph': ('NEEDS-SIMPOS', 'budget'),
    'strtgysh': ('NEEDS-SIMPOS', 'budget'),
    'argus_v': ('NEEDS-SIMPOS', 'budget'),
    'voronoi': ('NEEDS-SIMPOS', 'budget'),
    'kappa_p': ('NEEDS-SIMPOS', 'budget'),
    'objects': ('RUNS-NO-ORACLE', '-'),
    'editalign': ('NEEDS-OTHER', 'fep: FepError: device N: request [801]'),
    'editalign+alt': ('NEEDS-OTHER', 'fep: FepError: device N: request [801]'),
    'mssd': ('NEEDS-OTHER', '-'),
    'quixote': ('RUNS-DIFFERS', '- (psi/readme/quixote.md: with its ESP h'),
    'qxt_motif': ('NEEDS-OTHER', 'other: Quixote Ver.III '),
    'robot': ('RUNS-NO-ORACLE', '-'),
    'p_chal': ('STOPS', "failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package'"),
    'p_chal_normon': ('STOPS', "failure: Raised> GDCC Shell internal errors Data> 'Nonexistent package'"),
    'p_chal_gdcc3': ('RUNS-MATCHES', '-'),
    'pax': ('NEEDS-SIMPOS', 'simpos: the DCG-to-KL1 translator is ESP '),
    'helic2': ('RUNS-DIFFERS', '- (psi/readme/helic2.md: with its ESP ha'),
}


def _pia_query(archive):
    """DOC.pia:27-60, the query as printed, `%` comments dropped, joined"""
    import re

    lines = archive('exper-apps/pimos/multialign.tar.Z')['DOC.pia'].decode('latin-1').split('\n')
    q = lines[26:60]
    assert q[0].startswith('[8] pia_s2:top(') and q[-1] == ').', (q[0], q[-1])
    q[0] = q[0][len('[8] '):]
    return ''.join(re.sub(r'%.*', '', x).strip() for x in q)


def _mgtp_typed():
    import lockstep_shell as ls
    return list(ls.APPS['mgtp_q6'][0])


# The second try, past the Listener's take (every take typed at the
# Listener stopped at set_constant, OBSERVED 2026-11-26; since the
# float merge added it, each +alt row meets its plain row's stop or the
# budget, but rodin+alt the heap limit and h907_nseq+alt its own,
# OBSERVED 2026-11-27): the command
# file's commands typed at the Listener one by one ({TAKE NAME},
# ifs_sweep.expand_take; a take inside expanded too), then the goals.
# OURS: the documentation has the Listener take the file.  (A first
# version took the files at the shell instead: the shell reads a
# command file line by line, so every command spread over lines is a
# `*** Syntax Error ***`, OBSERVED for ldlib, consort, rodin.)
# h907_nseq's file is shell syntax and runs at the shell; multialign's
# load.pia likewise (`Load Succeeded`, OBSERVED).
ALTS = {
    'h907_nseq': ['take("Nseq")', 'listener', 'compile("SYN002-1-020dom_merc.kl1").',
                  'load("mgtpNS7").', 'main:main(50,ns,A).'],
    'consort': ['listener', '{TAKE kl1_source>comp_4p.com}'],
    'desq': ['listener', '{TAKE kl1_source>comp_4p.com}'],
    'gog_kl1': ['listener', '{TAKE make.com}'],
    'logisim': ['listener', '{TAKE compile.com}'],
    'pmonitor': ['listener', '{TAKE pm_kl1.com}'],
    'seqanal': ['listener', '{TAKE cmpfiles}'],
    'ldlib': ['listener', '{TAKE Make.com}', 'compile_all.'],
    'colodex': ['listener', '{TAKE s.com}', 'test_ex:t.'],
    'multialign': [WORK, 'take"load.pia"'],
    'dulcinea': ['listener', '{TAKE install.com}'],
    'editalign': [WORK, 'listener', '{TAKE load.com}', 'dp_new:go.'],
}


def define_rows(row0, archive):
    def row(name, **kw):
        if name in ALTS:
            kw['alt'] = ALTS[name]
        if name == 'pmonitor':
            # pm_kl1.com:24 compiles "chart_ctl" (and pm_esp.com:12 names
            # "pm:chart_ctl.esp"); the release holds chart_ctrl.kl1 and
            # chart_ctrl.esp (README:23-24 lists them so, the inner
            # pmonitor.tar.Z the same), module pm_chart_ctrl (pm.kl1:30
            # calls pm_chart_ctrl:do; the file name is not the module's).
            # pm_esp.com:18
            # slips the other way, "pm:select_ctrl.esp" for the shipped
            # select_ctl.esp.  The second try serves chart_ctrl.kl1 as
            # chart_ctl.kl1 too (OURS, as aya+alt's ayaparse)
            kw['serve_alt'] = [(r'^pmonitor/chart_ctrl\.kl1$', 'chart_ctl.kl1')]
        if name in ('consort', 'desq'):
            # comp_4p.com:1 cd ">sys>user>desq": the files are served
            # below the home, so the cd is not typed (OURS)
            kw['drop'] = [r'^cd ']
        row0(name, **kw)
    S = SIMPOS_BUDGET
    # ================= KL1 alone, with a documented example ===========
    row('mgtp', no=22, archive='solver-prover/pimos/MGTP/mgtp.tgz',
        doc='mgtp/manualE.tex:86-128, 214-240',
        serve=[],       # R9's home files (longrun_ipl.HOME_FILES: mgtp.tgz, q6.clause)
        typed=_mgtp_typed(),
        printed=[(' 18759 reductions', 'manualE.tex:235 (MGTP/G/MERC, N=6)',
                  '\\mbox{MGTP/G/MERC} &      18759&')],
        note='R9 (lockstep_shell.APPS mgtp_q6): the 4 models of 6-Queens, all and only the '
             'solutions (brute force, not printed); the printed value is the reduction count',
        ignore=[r'undefined module : (work|pimos):: mgtp', r'non existent module : hyper_o'],
        budget=60_000_000)
    row('mgtp_tarZ', no='22 (unlinked copy)', archive='solver-prover/pimos/mgtp.tar.Z',
        static=('RUNS-DIFFERS', '- (code identical to mgtp.tgz: row mgtp)'),
        note='diff -r against MGTP/mgtp.tgz: only README and README.j differ')
    row('mgtp_n', no=91, archive='solver-prover/pimos/MGTP-N/MGTP-N-KL1.tgz',
        pes=6,      # INSTALL.j's main(1,5,..): the master on 0, workers 1..5
        doc='INSTALL.j:25-130',
        serve=[(r'\.kl1$', None)],
        # INSTALL.j:25-31's st., pl., pd. are the site's aliases (a
        # timer, print length 10 => 100, depth 4 => 20, as the
        # transcript shows): typed as the Listener's own commands, and
        # the package work first (a compile into pimos is refused,
        # `module registration error : pimos:: mgtpv0`, OBSERVED
        # 2026-11-26).  OURS
        typed=[WORK, 'listener', 'compile(["mgtpv0","util"]).', 'statistics.',
               'print_length(100).', 'print_depth(20).',
               'mgtpv0: main(1,5,3,'
               '[((0,0,0),p(i({4},i(n({4}),{6}))),p(i({5},i(n({5}),{7})))),'
               '((0,0,0),p(i({4},i({6},{4}))),p(i({5},i({7},{5})))),'
               '((0,0,0),p(i(i({4},i({6},{8})),i({6},i({4},{8})))),'
               'p(i(i({5},i({7},{9})),i({7},i({5},{9}))))),'
               '((0,0,0),p(i(i({4},{6}),i(i({8},{4}),i({8},{6})))),'
               'p(i(i({5},{7}),i(i({9},{5}),i({9},{7}))))),'
               '((0,0,0),p(i(i({4},{6}),i(i(n({4}),{6}),{6}))),'
               'p(i(i({5},{7}),i(i(n({5}),{7}),{7}))))],'
               '[gen(p({1}),p(i({1},{3})),p({3}))],'
               '[tst(p(i(i(a,i(a,b)),i(a,b))))],'
               '(1,1,2,YYNN),Result,Ncalc,Delta) .'],
        # Delta as INSTALL.j prints it: each entry's first term, its
        # second left out (INSTALL.j:111's note), so elided (`…`,
        # ifs_sweep.printed_in)
        printed=[('Result = unsat', 'INSTALL.j:106'), ('Ncalc = 18', 'INSTALL.j:107'),
                 ('Delta =…'
                  '((0,0,0),p(i({4},i(n({4}),{6})))…'
                  '((0,0,0),p(i({4},i({6},{4})))…'
                  '((0,0,0),p(i(i({4},i({6},{8})),i({6},i({4},{8}))))…'
                  '((0,0,0),p(i(i({4},{6}),i(i({8},{4}),i({8},{6}))))…'
                  '((0,0,0),p(i(i({4},{6}),i(i(n({4}),{6}),{6})))…'
                  '((1,3,dummy),p(i(n(i({4},i({6},{4}))),{8}))…'
                  '((2,4,dummy),p(i({4},i(i({6},i({8},{10})),i({8},i({6},{10})))))…'
                  '((3,5,dummy),p(i(i({4},{6}),i(i({6},{8}),i({4},{8}))))…'
                  '((4,1,dummy),p(i(n(i({4},i(n({4}),{6}))),{8}))…'
                  '((5,3,dummy),p(i({4},i(i({6},i({4},{8})),i({6},{8}))))…'
                  '((1,4,dummy),p(i({4},i({6},i(n({6}),{8}))))…'
                  '((2,5,dummy),p(i({4},i({6},{6})))…'
                  '((3,6,dummy),p(i(i({4},i({6},i({8},{10}))),i({4},i({8},i({6},{10})))))…'
                  '((4,2,dummy),p(i({4},i({6},i({8},{6}))))…'
                  '((5,6,dummy),p(i(i(n(n(i({4},i({6},{4})))),{8}),{8}))…'
                  '((1,6,dummy),p(i(n({4}),i({4},{6})))…'
                  '((2,6,dummy),p(i(i({4},{6}),i({4},i({8},{6}))))…'
                  '((3,8,dummy),p(i(i(n({4}),{6}),i(i({4},{6}),{6})))',
                  'INSTALL.j:110-129')],
        # schedule-dependent (owner decision 2026-12-31, ifs_sweep CLASSIFY
        # `schedule`): Ncalc 18 is printed under seed 18 (385,326
        # reductions, the print's 385,832; ref/native/mgtpn_schedules.py,
        # docs/ifs_seeded_results.json).  Delta is not declared: no seed of
        # 2..21 prints it entry for entry (at most 16 of 18; seed 18 10)
        seeded={'Ncalc = 18': 18},
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 1G under PyPy,
        # it ends at 156,224,303 instructions (nothing left to run): the budget is above that
        budget=200_000_000)
    row('h907_nseq', no='97/H9-07', archive='contract-research/97/DH9-07/H9-07.tgz',
        pes=51, pes_heap=8_000_000,     # ns(50): nodes 1..50 (mgtpNS7.kl1 5-10)
        doc='nseq/pim/Nseq.com; documents/manual.tex:834; aitec19980402.log:1-33',
        serve=[(r'nseq/pim/[^/]+\.(sav|com|kl1)$', None)],
        typed=['listener', 'take("Nseq").', 'compile("SYN002-1-020dom_merc.kl1").',
               'load("mgtpNS7").', 'ns(50).'],
        printed=[('Number of Failed Branches = 43782', 'aitec19980402.log:26'),
                 ('unsat', 'aitec19980402.log:29')],
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 1G under PyPy,
        # it ends at 774,599,913 instructions (nothing left to run; the +alt row keeps 150M and its pinned stop): the budget is above that
        # natively (2026-12-27) it ends inside this
        budget_alt=1_000_000_000,
        budget=800_000_000)
    row('h907_nogc', alt_of='h907_nseq', no='97/H9-07', archive='contract-research/97/DH9-07/H9-07.tgz',
        pes=51, pes_heap=8_000_000,
        doc='aitec19980402.log:1-33 (the session as logged, Nseq.com\'s gc step left out)',
        serve=[(r'nseq/pim/[^/]+\.(sav|com|kl1)$', None)],
        typed=['listener', 'compile("SYN002-1-020dom_merc.kl1").', 'load("mgtpNS7").',
               'main:main(50,ns,A).'],
        printed=[('Number of Failed Branches = 43782', 'aitec19980402.log:26'),
                 ('Number of Models = 0', 'aitec19980402.log:27'),
                 ('unsat', 'aitec19980402.log:29')],
        note='second stop: past h907_nseq\'s first (Nseq.com\'s gc.sav step); aliases.com '
             'ns(N) is main:main(N,ns,A) (aliases.com:37)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 447,467,555 instructions (heap full): the budget is above that
        budget=500_000_000)
    row('h907_shell', alt_of='h907_nseq', no='97/H9-07', archive='contract-research/97/DH9-07/H9-07.tgz',
        pes=51, pes_heap=8_000_000,
        doc='aitec19980402.log:1-33 with the held objects: the problem\'s compile stops '
            'at the shell as at the Listener (wait_value of a variable with itself, '
            'OBSERVED 2026-11-26), so the held SYN002-1-020dom_merc.sav is loaded instead '
            '(aliases.com l_syn2), then mgtpNS7.sav, relink(main,problem) (aliases.com r), '
            'and the query at the Listener',
        serve=[(r'nseq/pim/[^/]+\.(sav|com|kl1)$', None)],
        typed=['package:define(mgtp,pimos)', 'setenv task:package=mgtp',
               'load("SYN002-1-020dom_merc")', 'load("mgtpNS7")', 'relink(main,problem)',
               'listener', 'default_package(mgtp).', 'main:main(50,ns,A).'],
        printed=[('Number of Failed Branches = 43782', 'aitec19980402.log:26'),
                 ('Number of Models = 0', 'aitec19980402.log:27'),
                 ('unsat', 'aitec19980402.log:29')],
        note='the package mgtp is the log\'s ("mgtp:: problem" Updated, line 9)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 767,034,124 instructions (nothing left to run): the budget is above that
        budget=800_000_000)
    row('aya', no=73, archive='symbolic-proc/pimos/aya.tar.Z',
        doc='doc/INSTALL:18-63',
        serve=[(r'^src/[^/]+$', None)],
        typed=['take("ayainst.com")', 'compile', 'prime.aya', '!exit', 'listener',
               'prime:top(20).'],
        # the archive names the parser src/ayaparse.k1l (a one for the
        # ell): `!ERROR! unable to open file : ayaparse`, OBSERVED.  The
        # second try serves it as ayaparse.kl1 too (OURS)
        alt=['take("ayainst.com")', 'compile', 'prime.aya', '!exit', 'listener',
             'prime:top(20).'],
        serve_alt=[(r'^src/ayaparse\.k1l$', 'ayaparse.kl1')],
        # the second try's compile of the 21 files (14,441 lines) runs
        # past 150M instructions; it stops at 371,289,179 (OBSERVED
        # 2026-11-26, with --budget 1200000000): the row's budget, for
        # the alt row only (ifs_sweep.row: budget_alt)
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 529,911,012 for the alt row instructions (past the heap limit): the budget is above that
        heap_insurance=20_000_000,
        # natively (2026-12-27) it ends inside this
        budget_alt=1_000_000_000,
        printed=[('\n2\n3\n5\n7\n11\n13\n17\n19\n', 'doc/INSTALL:55-63')],
        budget=1_000_000_000)
    row('gdcc', no=18, archive='kbms-clp/pimos/gdcc.tar.gz',
        doc='README:37-56',
        serve=[(r'^[a-z_]+\.sav$', None), (r'^gdcc\.(init|com)$', None),
               (r'^compile\.param$', None)],
        # the query into GDCC's own window, where README:41-50 types it
        # (ifs_sweep.install_window, OURS; typed to the shell's window
        # it was the shell's syntax error, OBSERVED 2026-11-28)
        typed=['take("gdcc.init")',
               '{WINDOW}alloc(0,X,Y), alg#X**2 + Y**2 = 1, alg#(X-1)**2 + (Y-1)**2 = 1.'],
        printed=[('Y = -X + 1', 'README:55'), ('X**2 = X', 'README:56')],
        budget=150_000_000)
    row('laputa', no=51, archive='natural-lang/pimos/laputa.tar.Z',
        doc='INSTALL:23; jikken.data:5-60',
        serve=[(r'\.kl1$', None)],
        typed=['compile([{KL1}])'],
        note='"compile every file" (INSTALL:23); the example needs all 55 (60,483 lines)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ended at 301,160,852 instructions (heap full, the runner's 50M
        # limit).  With 40M (2026-12-15) it is past that and still compiling
        # at 2G (in m_dict170.kl1;
        # 37 collections, 11.6M cells live at the last): BUDGET, its end not
        # observed.  The budget is that run's; the runner's limit 40M
        heap_limit=40_000_000,
        # natively (2026-12-27) it compiles to its end, 3,285,387,504
        budget=4_000_000_000)
    row('multialign', no=75, archive='exper-apps/pimos/multialign.tar.Z',
        doc='INSTALL:32-34; DOC.pia:27-123',
        serve=[(r'^src/[^/]+$', None)],
        typed=[WORK, 'listener', 'take"load.pia".'],
        note='the prebuilt pia_s2.exe loaded; the printed run is 12,963,187,445 reductions '
             '(DOC.pia:122), so only the load is tried here; the run is multialign_run',
        budget=40_000_000)
    row('multialign_run', alt_of='multialign', no=75,
        archive='exper-apps/pimos/multialign.tar.Z',
        pes=16, pes_heap=20_000_000, heap_insurance=10_000_000,     # it takes the nodes it finds (README:142: 254)
        doc='DOC.pia:27-60 (the query as printed, its comments dropped, one line), after the '
            'load as in multialign+alt',
        serve=[(r'^src/[^/]+$', None)],
        typed=[WORK, 'take"load.pia"', 'listener', _pia_query(archive)],
        printed=[('Count = 33', 'DOC.pia:61'), ('Energy = -19749', 'DOC.pia:62')],
        note='the printed run is 12,963,187,445 reductions on PIM/m (DOC.pia:122); natively on 16 '
             'PEs 57 minutes on 4 cores (2026-12-27)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 1,346,945,136 instructions (heap full): the budget is above that
        budget=1_400_000_000)
    row('dpool', no=86, archive='symbolic-proc/klic-apps/d-pool/dpool_pimos.tgz',
        pes=3,      # test_pool(2,..): nodes 1 and 2
        doc='INSTALL:28-35; test/eval_access.com:14',
        serve=[(r'^dpool/obj/', 'dpool/'), (r'^dpool/test/dp_bench[^/]*\.kl1$', None)],
        typed=[WORK, 'listener', 'load("obj>owner-migration>dpool.sav").',
               'compile(["dp_bench","dp_bench_main_int"]).',
               'dp_bench:test_pool(2,int,put_cc,10,0,1000).'],
        note='INSTALL types load("./obj/owner-migration/dpool.sav") (a UNIX-style path); '
             'typed with PIMOS\'s ">" instead',
        budget=80_000_000)
    row('ldlib', no=74, archive='symbolic-proc/pimos/ldlib.tar.Z',
        doc='INSTALL:11-24',
        serve=[(r'^src/[^/]+/[^/]+$', None)],
        typed=['listener', 'take("Make.com").', 'compile_all.'],
        note='Make.com names files bare: src/ served flat (INSTALL:11-24 copies them so)',
        # natively (2026-12-27) it ends inside this
        budget=300_000_000)
    # The plain row's first stop is the archive's own text: misc.kl1:10
    # is `1w%----...`, two stray characters before a comment line (an
    # editor's keystrokes, INFERENCE), which the compiler reads as
    # `1w :- with_macro pimos` (`**** Here ****`, OBSERVED), so the
    # batch has one error and none of its 13 modules is loaded (the
    # loader flushes only a batch whose status is normal, PIMOS
    # library/loader/dstrbt.kl1 677-687): klib.mac's
    # `inherit_macro pimosx` then fails, `This module can't be accessed
    # :pimosx` (OBSERVED 2026-11-27, gone with the mend, 2026-11-28).
    # The variant serves misc.kl1 with the two characters removed (OURS)
    row('ldlib_mended', alt_of='ldlib', no=74, archive='symbolic-proc/pimos/ldlib.tar.Z',
        doc='INSTALL:11-24, with src/util/misc.kl1:10 mended and tsrtc_8p/15p:6 turned round',
        serve=[(r'^src/[^/]+/[^/]+$', None)],
        # and (2026-12-30) the two samples that name `loop, klib` in that
        # order given `klib, loop`, as the other samples using both have
        # them (tpm_torus.kl1:6, tpm_mesh.kl1:5): PIMOS 3.6 applies a
        # with_macro list's macro modules one after another in the order
        # named, each followed by its supers (HELD-SOURCE, pimos.tar.Z
        # library/compiler/driver.kl1 getAllCodes 1694-1700,
        # callExpandMacro 1148-1154; `end` in the reverse order,
        # epilogue 1646-1651), and in that order loop's `&res0` reaches
        # pimos's implicit macro undeclared (`invalid macro argument`,
        # macro/pimos/pimos/implicit.mac 556-558, OBSERVED)
        mend=[('src/util/misc.kl1', b'\n1w%-----', b'\n%-----'),
              ('src/sample/tsrtc_8p.kl1', b':- with_macro loop, klib.', b':- with_macro klib, loop.'),
              ('src/sample/tsrtc_15p.kl1', b':- with_macro loop, klib.', b':- with_macro klib, loop.')],
        typed=['listener', 'take("Make.com").', 'compile_all.'],
        note='the plain row with misc.kl1:10\'s stray `1w` removed and two samples\' '
             'with_macro order turned round (OURS)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 207,991,594 instructions (nothing left to run): the budget is above that
        budget=250_000_000)
    row('ppss', no=30, archive='solver-prover/pimos/ppss.tar.Z',
        doc='INSTALL:45-47; README:53-66',
        serve=[(r'^ppss/src/', None)],
        typed=['compile(["a_builtin","andTran2","andor_io","apool","atpimos","ioutil",'
               '"mode_analyzer","orTran","ppri","rand1024","spcc","tandor","top","utandor"])',
               'listener', 'andor_top:go(["compute.ar2","cycle.ar2"]).'],
        note='one rand*.kl1 by world count (INSTALL:45-47): rand1024 (OURS, the smallest)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 1G under PyPy,
        # it ended at 195,974,854 instructions (a model stop), since 2026-12-27
        # at 197,489,660 (the Listener's ` Error>`): the budget is above that
        budget=250_000_000)
    # The plain row's stop is the archive's text against PIMOS 3.6: its
    # melt_list (src/ioutil.kl1 75-80) builds a wrapped list as a list of
    # wrapped terms ending in a plain [], where 3.6's printer takes the
    # tail of a wrapped list as list(Cdr) or atom([]) (HELD-SOURCE,
    # pimos.tar.Z utility/ioutls/uparse.kl1 249-258, unparse_list1).  The
    # variant wraps the tail with the file's own melt_and_wrap (OURS, one
    # call renamed): [] becomes atom([]) (ioutil.kl1 66), a list
    # list(...) (64-65), so every tail is in 3.6's form.  The read side
    # needs no mend: unwrap_list's otherwise clause (44-45) hands a
    # list(..) or atom([]) tail to unwrap_and_freeze.  Then README:56-66's
    # steps (2) and (3): the written -TEMP-.KL1 compiled, and a goal of
    # the compiled ANDOR-II program (README names none: OURS)
    row('ppss_mended', alt_of='ppss', no=30, archive='solver-prover/pimos/ppss.tar.Z',
        doc='INSTALL:45-47; README:53-66, with src/ioutil.kl1:78 mended',
        serve=[(r'^ppss/src/', None)],
        mend=[('ppss/src/ioutil.kl1', b'    melt_list( Ls, Ys ),', b'    melt_and_wrap( Ls, Ys ),')],
        typed=['compile(["a_builtin","andTran2","andor_io","apool","atpimos","ioutil",'
               '"mode_analyzer","orTran","ppri","rand1024","spcc","tandor","top","utandor"])',
               'listener', 'andor_top:go(["compute.ar2","cycle.ar2"]).',
               'compile("-TEMP-.KL1").', 'compute:compute([1,2,3],Z).', 'cycle:cycle(20,Z).'],
        note='the plain row with ioutil.kl1:78\'s list tail wrapped (OURS); the goals OURS',
        budget=400_000_000)
    row('colodex', no=66, archive='exper-apps/pimos/colodex.tar.Z',
        doc='install:23-25; Par-Par/test_ex.kl1:14',
        serve=[(r'^colodex/Par-Par/', None)],
        typed=['listener', 'take("s.com").', 'test_ex:t.'],
        note='the Par-Par part, the KL1-alone goal test_ex:t (readme:117-133)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ended at 217,345,765, the +alt row 217,233,847 instructions (a model
        # stop, the guard complement); since the guard (2026-12-15) it ends at
        # 217,433,807, the +alt row 217,321,889 (nothing left to run, the
        # Listener's 931 goals waiting, as mgtp_n's): the budget is above that
        budget=250_000_000)
    row('mmi', no=71, archive='exper-apps/pimos/mmi.tar.Z',
        pes=16, pes_heap=8_000_000,     # README:25-26, "Necessary number of PEs 16PEs"
        doc='README:120-176',
        serve=[(r'^system\.sav$', None), (r'^(DIS|MMI|TOTAL)/', '/')],
        typed=[WORK, 'listener', 'load("system.sav").', 'main:go.', '0.', '10.'],
        app_read=2,     # `0.` and `10.` answer mmi's own `"> "` prompt (ifs_sweep.no_return)
        note='the held system.sav loaded (README:120-121 puts it in the current directory), '
             'then main:go, demand generation (0.), quit (10.) (README:159-176)',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 1G under PyPy,
        # it ends at 120,697,672 instructions (nothing left to run): the budget is above that
        budget=150_000_000)
    row('rodin', no=70, archive='exper-apps/pimos/rodin.tar.Z',
        doc='INSTALL:122-135; USAGE:31-64',
        serve=[(r'^rodin/(prog|data)/.*(?<!\.sav)$', 'rodin/')],
        typed=['listener', 'take("prog>compile>rodin").'],
        note='rodin.sav is damaged (a JIS text conversion put ESC $ B before the magic): '
             'rebuilt from source as INSTALL:122-130 says',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ended at 250,178,389 instructions (heap full, the runner's 50M
        # limit); with 40M (2026-12-15, ifs_sweep.run_row) the take compiles
        # every file to the end of rodin.com at 847,808,363, the +alt row
        # 846,183,039 (nothing left to run): the budget is above that.  The
        # runner's limit for it is 40M (ifs_sweep.run_row's comment)
        heap_limit=40_000_000,
        budget=1_000_000_000,
        alt=['listener', '{TAKE prog>compile>rodin}'])
    row('rodin_run', alt_of='rodin', no=70, archive='exper-apps/pimos/rodin.tar.Z',
        pes=8, pes_heap=40_000_000,     # USAGE:58, eight masters
        doc='USAGE:58-59 (the eight-processor example, after the compile as in rodin)',
        serve=[(r'^rodin/(prog|data)/.*(?<!\.sav)$', 'rodin/')],
        typed=['listener', 'take("prog>compile>rodin").',
               'rodin:go("ell", "ex1", "ex1", 8, 1, cancel).'],
        note='the sample files (USAGE:34-44: data>spec>ell_spec.dat, data>lib>ex1_cost.dat, '
             'ex1_delay.dat); the Verilog file it writes is data>verilog>ell_vrg.dat (USAGE:62-64). '
             'Not the first example (USAGE:53): its processor count is current_node\'s, 1 here, '
             'and gcls then makes no master (cls_init.kl1 go: NumPE - 1 masters) and fails '
             '(`Failure> cls_list: get_min_cost/ 3`, OBSERVED 2026-12-15).  The eight '
             'masters\' goals @node(1..7) are made on the one PE, as for mgtp_n',
        # 2026-12-15, at 40M under PyPy: RODIN's four phases announced,
        # data>verilog>ell_vrg.dat written (18,377 bytes), the Listener's
        # next prompt, nothing left to run at 1,426,534,850 instructions.
        # The archive's own ell_vrg.dat (20,707 bytes; its run's seed, cost
        # and processor count not stated) differs (mi_size 126 against our
        # 117): not an oracle, RUNS-NO-ORACLE
        heap_limit=40_000_000,
        budget=2_000_000_000)
    row('dulcinea', no=42, archive='natural-lang/pimos/dulcinea.tar.Z',
        doc='INSTALL:6-9; install.com:1-23; doc/manual-e:11-37',
        serve=[(r'^(rosi|Bel|soc1|soc2|sancho|dul)/', '/'), (r'^(install\.com|aliases)$', None)],
        typed=['listener', 'take "install.com".'],
        # the application's own prompt, set by install.com:1
        # `prompt("\\p:[\\!]% ")`: the run ends there waiting for input,
        # not a stop (owner decision 2026-12-31; ifs_sweep CLASSIFY `own
        # prompt`)
        own_prompt=r'^dul:\[\d+\]%$',
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 105,039,404 (105,053,615 in a run at 40M, 2026-12-15, the same stop), the +alt row 407,135,418 instructions (heap full): the budget is above that
        heap_insurance=20_000_000,
        # natively (2026-12-27), PSI:: names and written files served, it ends
        # inside this
        budget=1_500_000_000)
    # ================= KL1 half of an application with an ESP half ===
    for name, no, arc, serve, typed, doc in [
        ('aligndp', 55, 'exper-apps/pimos/aligndp.tar.Z', [(r'\.kl1$', None)],
         ['compile([{KL1}])'], 'INSTALL:21-25; dp_color.kl1:57 string_io'),
        ('alignsa', 56, 'exper-apps/pimos/alignsa.tar.Z', [(r'\.kl1$', None)],
         ['compile([{KL1}])'], 'INSTALL:22-27; io3.kl1:31-34 string_io'),
        ('cbcdss', 69, 'exper-apps/pimos/cbcdss.tar.Z', [(r'\.kl1$', None)],
         ['compile([{KL1}])'], 'INSTALL:48-50; car.kl1:20-65 string_io car##car_top'),
        ('celplace', 57, 'exper-apps/pimos/celplace.tar.Z', [(r'\.kl1$', None)],
         ['compile(["top","main","an1mat1","an_module1","init","util","overlap","rn"])'],
         'INSTALL:128-137; top.kl1:43 string_io'),
        # INSTALL:17-27: the files in ME>cohlex, take("cohlex>Makefile")
        # at the shell.  The archive's name is `Makefile.` (an empty
        # extension); served also as cohlex>Makefile, the name INSTALL
        # types (OURS).  Its cd("cohlex") asks fep#pathname of the
        # directory (FepError 221 before ifs_sweep.install_write_files
        # served it, OBSERVED 2026-11-26)
        ('cohlex', 65, 'exper-apps/pimos/cohlex.tar.Z',
         [(r'^cohlex/[^/]+$', '/'), (r'^cohlex/Makefile\.$', 'cohlex>Makefile')],
         ['take("cohlex>Makefile")'], 'INSTALL:17-27; alien3.kl1:14 string_io'),
        ('consort', 63, 'exper-apps/pimos/consort.tar.Z',
         [(r'^consort/src/kl1_source/', 'consort/src/')],
         ['listener', 'take("kl1_source>comp_4p.com").'],
         'INSTALL:12-20; main.kl1:23,44 string_io user##esp_io_kl1 (desq\'s ESP)'),
        ('desq', 64, 'exper-apps/pimos/desq.tar.Z', [(r'^desq/src/kl1_source/', 'desq/src/')],
         ['listener', 'take("kl1_source>comp_4p.com").'], 'INSTALL:13-49'),
        # INSTALL:507-511: step 8, the shell's take of me:mdl_demo>
        # cmpMDL5gc.inf (me: the home), the files in their directories
        # (step 7's Utility>comp names >sys>user>DILEX2, not run: OURS)
        ('examds', 67, 'exper-apps/pimos/examds.tar.Z', [(r'^examds/(mdl_demo|mdl_DB)/', 'examds/')],
         ['take("mdl_demo>cmpMDL5gc.inf")'],
         'INSTALL:481-535; mdl_demo/ReadMe.doc:10-30 (model_main:run, the KL1-alone learning part)'),
        ('gog_kl1', 53, 'exper-apps/pimos/gog-kl1.tar.Z',
         [(r'^gog-kl1/kl1/[^/]+\.kl1$', '>sys>user>cgs>'), (r'^gog-kl1/make\.com$', None)],
         ['listener', 'take("make.com").'], 'INSTALL.e:104-107; commu.kl1:34-35 string_io'),
        ('gpsstap', 60, 'exper-apps/pimos/gpsstap.tar.Z', [(r'^gpsstap/async/', None)],
         ['take("async.com")'], 'INSTALL:207-223; planTop.kl1:183 string_io'),
        ('logisim', 59, 'exper-apps/pimos/logisim.tar.Z', [(r'^logisim/[^/]+\.(kl1|com)$', None)],
         ['listener', 'take("compile.com").'], 'README:34-51; interface.kl1:335-341 string_io'),
        ('lsirout', 58, 'exper-apps/pimos/lsirout.tar.Z', [(r'^lsirout/KL1/', None)],
         ['compile(["top_l","part1","part2","part3","top_p","dists","masters","lines",'
          '"terminals","utilities"])'], 'INSTALL:53-67; part1.kl1:37 string_io'),
        ('mendels', 61, 'exper-apps/pimos/mendels.tar.Z',
         [(r'^mendels/m[a-z]+\.exe$', '>sys>user>MENDEL>')],
         ['package:define(mendel,user) .', 'setenv task:package = mendel .',
          'load(">sys>user>MENDEL>mendel.exe") .',
          'relink([mendel,tableau_main,execute_main,mdl_compiler,mendel_package,esp_utility,'
          'graph,decomp,net,scc,prim])', 'mendel .'],
         'readme.e:33-39; shell.com1:20-21, 39-44 typed (the system ships prebuilt as '
         'mendel.exe)'),
        ('pmonitor', 62, 'exper-apps/pimos/pmonitor.tar.Z',
         [(r'^pmonitor/[^/]+\.(kl1|com)$', None)],
         ['listener', 'take("pm_kl1.com").'], 'INSTALL:11-13; pm.tex:65-78'),
        ('seqanal', 68, 'exper-apps/pimos/seqanal.tar.Z', [(r'^seqanal/kl1/', None)],
         ['listener', 'take(cmpfiles).'], 'INSTALL:11-44; ga.kl1:14-19 string_io'),
        ('sme', 32, 'solver-prover/pimos/sme.tar.Z', [(r'\.kl1$', None)],
         ['compile([{KL1}])'], 'INSTALL:20-79; sme.doc:21; sm_dev_mg.esp:4-5'),
        ('exreps', 6, 'symbolic-proc/pimos/exreps.tar.Z', [(r'^exreps/[^/]+\.kl1$', None)],
         ['compile([{KL1}])'], 'README:29-31; scrio92.kl1:20-22 string_io'),
        ('kl1graph', 7, 'symbolic-proc/pimos/kl1graph.tar.Z', [(r'\.kl1$', None)],
         ['compile([{KL1}])'], 'README:22-24; DOC/ppuserman.tex:30'),
        ('strtgysh', 8, 'symbolic-proc/pimos/strtgysh.tar.Z', [(r'^src/KL1/', None)],
         ['compile([{KL1}])'], 'INSTALL:7-50 (also a UNIX Prolog step first)'),
        ('argus_v', 31, 'solver-prover/pimos/argus-v.tar.Z',
         [(r'^[A-Za-z]+/[^/]+\.kl1$', '/'), (r'^compile\.com$', None)],
         ['listener &', 'compile', '!take "compile.com"', '!exit'],
         'INSTALL:137-150; MPX/mpx.kl1:82 string_io'),
        ('voronoi', 20, 'kbms-clp/pimos/voronoi.tar.Z', [(r'^src/[^/]+\.kl1$', None)],
         ['compile([{KL1}])'],
         'INSTALL:18-41; demo3.gdcc:38-70 string_io (the .gdcc files need GDCC\'s shell)'),
        ('kappa_p', 13, 'kbms-clp/pimos/kappa-p.tar.Z', [(r'^src/', 'src/')],
         ['take("KL1comp.com")'], 'INSTALL:18-66; 7 .esp catalogued as a required step'),
    ]:
        # aligndp, alignsa, lsirout: the compile runs to its end (2026-12-26;
        # both halves run in psi/aligndp.py, alignsa.py, lsirout.py)
        long = {'aligndp': 450_000_000, 'alignsa': 350_000_000, 'lsirout': 300_000_000}
        row(name, no=no, archive=arc, serve=serve, typed=typed, doc=doc, needs='simpos',
            budget=long.get(name, S), **({'heap_limit': 40_000_000} if name in long else {}))
    # ================= the held PIMOS objects, each loaded ============
    H9 = 'contract-research/97/DH9-07/H9-07.tgz'
    DP = 'symbolic-proc/klic-apps/d-pool/dpool_pimos.tgz'
    objs = [('gc', H9), ('mgtpNS7', H9), ('mgtp-NS-pim7-noRT', H9),
            ('SYN002-1-020dom_merc', H9), ('SYN009-1dom_merc', H9), ('SYN036-4dom_merc', H9),
            ('test2_445', H9)]
    row('objects', no='-', archive=H9,
        doc='the object files of the IFS tree whose magic is 5502h/5602h (asm/unlsav.py '
            'decodes each): load(...) at the Listener, one after another',
        serve=[(r'nseq/pim/[^/]+\.sav$', None, H9),
               (r'^dpool/obj/', 'dpool/', DP),
               (r'^system\.sav$', 'mmi_system.sav', 'exper-apps/pimos/mmi.tar.Z'),
               (r'^src/pimos/rf\.exe$', None, 'exper-apps/pimos/editalign.tar.Z'),
               (r'^src/t?pia_s2\.exe$', None, 'exper-apps/pimos/multialign.tar.Z'),
               (r'^mendels/m[a-z]+\.exe$', None, 'exper-apps/pimos/mendels.tar.Z')],
        # the problems before the provers: mgtpNS7 and mgtp-NS-pim7-noRT
        # call work::problem, and loaded first they are `Load Failed`
        # (`undefined module : work:: problem`, OBSERVED 2026-11-26)
        typed=([WORK, 'listener']
               + ['load("%s").' % n for n, _a in sorted(objs, key=lambda o: o[0].startswith('mgtp'))]
               + ['load("obj>%s>dpool.sav").' % v
                  for v in ('owner-migration', 'owner-fixed', 'access-info')]
               + ['load("mmi_system.sav").', 'load("rf.exe").', 'load("pia_s2.exe").',
                  'load("tpia_s2.exe").', 'load("mdllibrary.exe").', 'load("mendel.exe").']),
        note='gdcc\'s five are loaded by row gdcc (gdcc.init)', budget=80_000_000)
    # ================= needs another host, or damaged =================
    row('editalign', no=76, archive='exper-apps/pimos/editalign.tar.Z',
        doc='INSTALL:50-79; socket.kl1:10-46',
        serve=[(r'^src/pimos/[^/]+$', None)],
        typed=[WORK, 'listener', 'take"load.com".', 'dp_new:go.'],
        needs='other', note='the front end is a UNIX X/Motif program over a TCP socket '
        '(go/0 connects to 192.50.194.198:1192)', budget=S)
    row('mssd', no=84, archive='exper-apps/pimos/mssd.tar.Z',
        doc='parallel/compile.me:5; test.me:5; socket5.kl1:186-224',
        serve=[(r'^ProteinStruct/parallel/[^/]+\.kl1$', None)],
        typed=['compile', 'cp1,wavelet,geometric1,data,calcH5,main5_p,socket5', '!exit'],
        needs='other', note='results go to a remote TCP peer not in the archive; the rest '
        'of the package is C++ for SGI IRIX', budget=200_000_000)
    row('quixote', no=11, archive='kbms-clp/pimos/quixote.tar.gz',
        static=('RUNS-DIFFERS', '- (psi/readme/quixote.md: with its ESP half and a client over a '
                'loopback socket; six printed answers of seven, the seventh with an extra one)'),
        note='the KL1 server is 129 files (83,939 lines); qxtv3.com builds it (INSTALL:13-19)')
    row('qxt_motif', no=83, archive='exper-apps/pimos/qxt_motif.tar.Z',
        static=('NEEDS-OTHER', 'other: Quixote Ver.III (quixote.sav, not held) and its UNIX '
                'client (INSTALL:33-64)'))
    # The GDCC programs (2026-11-30): GDCC itself is row gdcc's archive,
    # its held objects and command files served beside the program's
    # files (a serve entry's third element, the archive).  The held GDCC
    # is v3.0 (gdcc README:19-22, "Apr 30, 1993: GDCC v3.0 release.
    # Revision of Shell, Compiler and Algebraic constraint solvers").
    # robot: INSTALL:3-6 "set up GDCC ... compile three source files";
    # typed in GDCC's window as row gdcc opens it, the three in one
    # compile (OURS); no query is documented
    row('robot', no=16, archive='kbms-clp/pimos/robot.tar.Z',
        doc='INSTALL:3-6',
        serve=[(r'^[a-z_]+\.sav$', None, 'kbms-clp/pimos/gdcc.tar.gz'),
               (r'^gdcc\.(init|com)$', None, 'kbms-clp/pimos/gdcc.tar.gz'),
               (r'^compile\.param$', None, 'kbms-clp/pimos/gdcc.tar.gz'),
               (r'^[a-z]+\.gdcc$', None)],
        typed=['take("gdcc.init")',
               '{WINDOW}compile(["kinematics.gdcc","statics.gdcc","det.gdcc"]).'],
        # E1 (docs/speed_e1.md, 2026-12-04): run with --budget 3G under PyPy,
        # it ends at 197,106,352 instructions (nothing left to run): the budget is above that
        budget=250_000_000)
    # p_chal: INSTALL:5-6, GDCC invoked with its shell.com, which loads
    # GDCC from >sys>user>ksatoh>gdcc (shell.com:12-22: shell, alg and
    # parser, the held ones served there with p_chal's copy.kl1) and
    # opens GDCC's window with p_chal's gdcc.com (it compiles pchal.gdcc,
    # gdcc.com:17); then README:69-118's gear session in that window.
    # Its shell.com ends `rmonitor &` (:26)
    _pchal_q = ['{WINDOW}compile("gear.gdcc").', '{WINDOW}# use(alg).']
    _pchal_v = 'R1,R2,R3,R4,R5,R6,R7,R8,X1,X2'
    _pchal_p = [('R1 = 3', 'README:98'), ('R6 = (16/5)', 'README:103'), ('X2 = 4', 'README:107')]
    row('p_chal', no=17, archive='kbms-clp/pimos/p-chal.tar.Z',
        doc='INSTALL:5-6; README:26-118',
        serve=[(r'^(pchal|gear|meeting)\.gdcc$', None), (r'^(gdcc|shell)\.com$', None),
               (r'^compile\.param$', None),
               (r'^copy\.kl1$', '>sys>user>ksatoh>gdcc>'),
               (r'^(shell|alg|parser|bool)\.sav$', '>sys>user>ksatoh>gdcc>', 'kbms-clp/pimos/gdcc.tar.gz')],
        typed=['take("shell.com")'] + _pchal_q +
              ['{WINDOW}alg# alloc(100,%s).' % _pchal_v,
               '{WINDOW}gear: gear(16,%s).' % _pchal_v],
        printed=_pchal_p,
        budget=150_000_000)
    # p_chal without its performance meter (OURS, a second try,
    # 2026-11-30): shell.com's lines 7-24 typed one by one at the shell,
    # its last, `rmonitor &` (:26), left off.  As shipped, rmonitor's
    # meter is a PSI program (601 "paragraph##performance_meter",
    # debugger/paragraph/processor/rmonitorio.kl1 262), which the FEP
    # stand-in serves since 2026-11-30 (OURS, fep.py PMETER, after the
    # held rmonitor.esp); the meter displays the processor profile, it
    # is not the application.  GDCC's window, placed at (0,0) and sized by
    # the mouse (FEP 124, 120: fep.py), then the gear session as p_chal's
    _pchal_shell = ['package:define(gdcc,pimos)', 'package:define(alg,gdcc)',
                    'package:define(parser,gdcc)',
                    'setenv task:package=gdcc', 'load(">sys>user>ksatoh>gdcc>shell.sav").',
                    'relink:package',
                    'setenv task:package=alg', 'load(">sys>user>ksatoh>gdcc>alg.sav").',
                    'setenv task:package=parser', 'load(">sys>user>ksatoh>gdcc>parser.sav").',
                    'setenv task:package=gdcc', 'compile(">sys>user>ksatoh>gdcc>copy.kl1").',
                    'gdcc:go(at(0,0),mouse,"font:kanji_28.font") &', 'status']
    row('p_chal_normon', alt_of='p_chal', no=17, archive='kbms-clp/pimos/p-chal.tar.Z',
        doc='INSTALL:5-6; README:26-118; shell.com:7-24 typed, rmonitor (:26) left off',
        serve=[(r'^(pchal|gear|meeting)\.gdcc$', None), (r'^gdcc\.com$', None),
               (r'^compile\.param$', None),
               (r'^copy\.kl1$', '>sys>user>ksatoh>gdcc>'),
               (r'^(shell|alg|parser|bool)\.sav$', '>sys>user>ksatoh>gdcc>', 'kbms-clp/pimos/gdcc.tar.gz')],
        typed=_pchal_shell + _pchal_q +
              ['{WINDOW}alg# alloc(100,%s).' % _pchal_v,
               '{WINDOW}gear: gear(16,%s).' % _pchal_v],
        printed=_pchal_p,
        note='shell.com typed without rmonitor (OURS)',
        budget=150_000_000)
    # p_chal on the held GDCC v3.0 (OURS, a second try): README's
    # session is GDCC v2.5's (its package list, gdcc.com's register of
    # bool, `alg# alloc(..)`).  Installed as row gdcc installs it
    # (gdcc.init: simplex and bool loaded too; its compile.param, whose
    # $USER_POOL$ names solver_bool: p_chal's names alg and simplex only,
    # and pchal.gdcc then fails `No solver registered for bool`,
    # OBSERVED 2026-11-30), p_chal's gdcc.com taken in GDCC's window, and
    # the query in v3.0's form, alloc a goal of the query (gdcc
    # Manual.tex 571-574, 721-722; `alg# alloc(..)` fails in the alg
    # solver's std_con/4, OBSERVED).  On one PE it ends in
    # set_vector_element's out_of_bounds (index 15 of a 1-node vector:
    # the 16-PE query on one PE, INFERENCE); a deferred multi-PE row, as
    # dpool, its pin the one-PE stop (owner's decision 2026-11-30: no
    # gear(1,..) variant)
    row('p_chal_gdcc3', alt_of='p_chal', no=17, archive='kbms-clp/pimos/p-chal.tar.Z',
        pes=16, pes_heap=8_000_000,     # gear(16,..)
        doc='README:69-118 (the query README:93-97), on GDCC v3.0 (gdcc README:19-22)',
        serve=[(r'^(pchal|gear|meeting)\.gdcc$', None), (r'^gdcc\.com$', None),
               (r'^[a-z_]+\.sav$', None, 'kbms-clp/pimos/gdcc.tar.gz'),
               (r'^(gdcc\.init|compile\.param)$', None, 'kbms-clp/pimos/gdcc.tar.gz')],
        typed=['take("gdcc.init")'] + _pchal_q +
              ['{WINDOW}alloc(100,%s), gear:gear(16,%s).' % (_pchal_v, _pchal_v)],
        printed=_pchal_p,
        note='GDCC v3.0 as row gdcc installs it, p_chal\'s gdcc.com in its window (OURS); '
             'a deferred multi-PE row, as dpool (gear(16,..): 16 PEs; owner, 2026-11-30)',
        budget=600_000_000)
    row('pax', no=39, archive='natural-lang/pimos/pax.tar.Z',
        static=('NEEDS-SIMPOS', 'simpos: the DCG-to-KL1 translator is ESP (TRANS/*.esp), '
                'run in the SIMPOS debugger (README:23-25); no translated grammar is shipped'))
    row('helic2', no=54, archive='exper-apps/pimos/helic2.tar.Z',
        static=('RUNS-DIFFERS', '- (psi/readme/helic2.md: with its ESP half, the lost build products made '
                'again from its own source; 13 crime trees, its paper prints 12; 390 of 590 files missing)'))
