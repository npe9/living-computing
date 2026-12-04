#!/usr/bin/env python3
"""Lockstep from a saved machine: PIMOS on the Bluespec core, from the
end of the IPL's link or from the shell's prompt, through the lines
typed, compared line by line with the reference model.

    python3 ref/pimm/lockstep_shell.py make PKL DIR [--type LINE ...] [--heap-limit CELLS]
        DIR/heap.hex     the saved machine's heap, for the bench's memory
        DIR/script.hex   the RESTORE operations, then RUN and POLL as
                         longrun_ipl.py go() runs, then the device tape
        DIR/trace        the reference model's trace of that script
        DIR/want.json    its counts, the console, the stop
    sim_pimm_shell | python3 ref/pimm/lockstep_shell.py compare DIR
    python3 ref/pimm/lockstep_shell.py splices PKL [--type LINE ...]
        the reference alone: the merger's splices onto a non-empty list
    python3 ref/pimm/lockstep_shell.py apps PKL DIR [NAME ...]
        the commands past the shell (APPS below, or those named): PKL
        loaded once, DIR/heap.hex written once, then each command
        played from the prompt in a forked process of its own into
        DIR/NAME/checkpoint (run by bsv/run_pimm_apps.sh)

Run by bsv/run_pimm_shell.sh.  NOT part of run_tests.sh: the saved
machines are ~1.1 GB pickles that the IPL's link makes in 15-50 min
(longrun_ipl.py --reference --save), not kept in git.

PKL is either
  - the machine after the link (longrun_ipl.py --save FILE): the script
    then begins as go() does, a new variable BootInfo, the goals
    top:go_pimos1(Loaded, BootInfo) and ipl:make_boot_info(BootInfo)
    spawned (ARGC, SPAWN), and the device fep.py attached as go()
    attaches it; or
  - the machine at the shell's prompt (longrun_ipl.py --load FILE --go
    --fep --save-prompt FILE2): run dry after the login, the window's
    getl held by the device, one RECEIVE waiting in the SCSI box.

What of the saved machine is not in its memory is given to the core by
RESTORE operations, silently (driver.py): the heap pointer, new_atom's
counter, the clock (pimm.py steps, as ticks and the instructions since
the last one), the SCSI commands so far and the waiting commands (all
four of the box's state a saved machine can hold: the run queue, the
merger's lists and the current shoen are empty between runs, asserted
here).  The heap goes into the bench's memory as a file (PimmMem.bsv);
cells below the heap are the image's, unchanged (checked here).  The
argument and working registers are not given: a goal loads what it
reads, so their contents between runs are never read (if one were, the
traces would part).

The reference runs with Machine.ahead off (what only it has is
refused), unlike longrun_ipl.py's go(): the run is then what the core
must do too.  Its counts are the same as go()'s.

The device on the core is the tape (driver.py): the answers the
reference's fep.py gave, in order.  Fep.idle(), the scripted login and
the lines typed, is the reference's alone and is not an operation: it
changes only what the next POLL's answer is.

Pinned (PINNED below, measured on both models, bsv/run_pimm_shell.sh):
see bsv/README.md "The lockstep from a saved machine".

Observed injections (2026-11-24, from the prompt checkpoint made with
the login ID 1, before P-f3, shutdown / yes; each
RESTORE word of the script replaced by a silent SLOT 15):
  0 (heap pointer)  FAIL at line 4, instruction 0: M 77959241 / M 32768
  1, 2, 3 (new_atom's counter, the clock)  PASS: not caught.  The
    window runs no new_atom and nothing that reads the clock (each
    would write a register the trace shows: inferred, not counted)
  4 (SCSI command count)  FAIL at line 6231, instruction 718:
    R 11 0000000080 / R 11 0000000000
  31 (the waiting RECEIVE)  FAIL at line 1, instruction 0:
    B 7 1 0820004000 2 16384 / Q
The splice-order injection into PimmGBox (lockstep_merge.py's header)
fails the same run at line 8429.

Observed injections on the commands past the shell (2026-11-24, the
prompt checkpoint with the login ID 0, run_pimm_apps.sh KEEP=1; the
same SLOT 15 in place of the RESTORE word):
  echo_new_atom, 1  FAIL at line 25012, instruction 8124:
    R 8 0200012731 / R 8 0200010000
  echo_new_atom, 2 and 3  PASS (no clock read)
  compile_exit, 1  PASS (no new_atom)
  compile_exit, 2  FAIL at line 828137, instruction 234242:
    R 9 000007611f / R 9 000000022a
  compile_exit, 3  FAIL at the same line: R 9 000007611f / R 9 000007611e
  compile_missing, 2  FAIL at line 1484817, instruction 288608:
    R 9 000007619f / R 9 00000002aa
  compile_missing, 3  PASS, as predicted: the checkpoint is 236
    instructions past a tick, and the one system_timer read falls 357
    after a tick, so the core's late tick has come by then
Re-observed 2026-11-25 from R7L's prompt checkpoint (from instruction
8,595,408; 112 instructions past a tick, not 236), DROPPED re-pinned:
  echo_new_atom, 1  FAIL at line 27640, instruction 8124:
    R 8 0200012731 / R 8 0200010000
  echo_new_atom, 2 and 3; compile_exit, 1  PASS
  compile_exit, 2  FAIL at line 902215, instruction 235341:
    R 9 0000076135 / R 9 000000022c
  compile_exit, 3  PASS, as predicted: the read falls 264 after a tick,
    past the 112, so the core's late tick has come by then
  compile_missing, 2  FAIL at line 1568167, instruction 289707:
    R 9 00000761b6 / R 9 00000002ad
  compile_missing, 3  FAIL at the same line, as predicted (63 after a
    tick): R 9 00000761b6 / R 9 00000761b5, one tick short
  pwd, 16-26  as before (lines 1, 1, 1, 1, 1, 1, 12, 4, 4101-4103)
(bsv/README.md, "Which RESTOREs the commands check"; pinned in DROPPED
below, run by run_pimm_apps.sh INJECT=1 or --inject WORK.)
"""
import json
import os
import re
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import driver  # noqa: E402
import fep as fepm  # noqa: E402
import pimm  # noqa: E402
import longrun_ipl as longrun  # noqa: E402
import lockstep_cons as cons  # noqa: E402

# R7, the Listener's pools: the primer's session of section "Pools"
# (primer25.tex:2110-2190, the PIMOS 2.5 primer), typed into the Listener
# as printed but each goal on one line, after print_length(2).
LISTENER_POOLS = (
    'listener', 'print_length(2).',
    'pool:bag(S), S=[empty(A), put("str"), put(atom), put({vect}), get(B), get_all(C), '
    'get_if_any(D)].',
    'pool:keyed_bag(S), S=[empty(A), put("atom",atom), put(str,"str1"), put(str,"str2"), '
    'put({vect},v(1)), empty(str,B), get(str,C), get_if_any("atom",D), '
    'get_and_put({vect},E,v(100)), get_all(F) ].',
    'pool:keyed_set(S), S=[put(key,"str",A), put(key,atom,B), get(key,C)].')
# (the saved machine, the lines typed) -> (trace lines, instructions),
# measured on both models 2026-11-24 (bsv/run_pimm_shell.sh), with the
# login ID 0 (fep.py LOGIN, P-f3; the link row was 20107047, 8766339
# with the ID 1, the prompt rows the same)
# R9's rows (APPS mgtp_*, below): the lines typed, MGTP/G's manual's
# procedure (mgtp/manualE.tex 86-178)
MGTP_STAT = ('listener', 'default_package(work).', 'statistics.', 'print_depth(10).',
             'print_length(100).')


def mgtp_names(pf):
    """the preprocessor's file, the prover's file, their modules"""
    return (('prerotter', 'rotter', 'clause_trans_r', 'hyper_r') if pf else
            ('preotter', 'otter', 'clause_trans_o', 'hyper_o'))


def mgtp_typed(pf, axioms):
    pre, main, trans, hyper = mgtp_names(pf)
    return (('compile', '!package work', pre, main, '!attach clause ' + trans, axioms, '!exit',
             'relink(%s)' % hyper, 'relink(work::%s)' % hyper) + MGTP_STAT
            + ('%s:do(20,M).' % hyper,))


PINNED = {
    ('prompt', ('shutdown', 'yes')): (912901, 180147),
    ('prompt', ('cat <= file("pimos:pimos.groups")',)): (778956, 174057),
    ('link', ('shutdown', 'yes')): (20435590, 8775555),
    # the commands past the shell, APPS (bsv/run_pimm_apps.sh)
    ('prompt', ('pwd',)): (238706, 29867),
    ('prompt', ('echo("a b c")',)): (517878, 119086),
    ('prompt', ('echo([a,b,c])',)): (549572, 128432),
    ('prompt', ('echo(zorkqx)',)): (525706, 122214),
    ('prompt', ('usage(echo)',)): (559339, 134283),
    ('prompt', ('help',)): (340013, 36685),
    ('prompt', ('who',)): (594630, 148036),
    ('prompt', ('set hl=20', 'history')): (460085, 56133),
    ('prompt', ('rs', '')): (866760, 191871),
    ('prompt', ('versions',)): (640392, 114507),
    ('prompt', ('compile', '!exit')): (1108374, 256137),
    # 2026-11-25: compile_missing types sample2 (the old sample1 row's
    # counts, the same run but for the name); compile_sample1, the
    # primer's file served from the home directory
    ('prompt', ('compile', 'sample2', '!exit')): (1859522, 319530),
    ('prompt', ('compile', 'sample1', '!exit')): (4546925, 974813),
    # compile_work: the same file into the package work, loaded
    ('prompt', ('compile', '!package work', 'sample1', '!exit')): (4865583, 1009886),
    # R7L (2026-11-25), measured on both models from a prompt checkpoint
    # made with R7L's resource model (shoen records of 11 cells; every row
    # of APPS re-measured so, bsv/run_pimm_apps.sh): ts past set_timer's
    # alarm to its table; the Listener's sieve
    ('prompt', ('ts', '')): (705103, 160945),
    ('prompt', ('compile', '!package work', 'sample1', '!exit', 'listener',
                'default_package(work).', 'sample1:sieve([1,2,3],E,O).')): (7144906, 1575086),
    # R7P (2026-11-25), the pipe: measured on the reference
    # (docs/binary_reverse_engineering.md 1.4, "R7P, the pipe"), then on
    # both models by bsv/run_pimm_apps.sh
    ('prompt', ('echo("a b c") | lc',)): (1325831, 311242),
    ('prompt', ('echo("a b c") | cat | lc',)): (2123497, 501560),
    ('prompt', ('grep(":-") <= file("sample1.kl1") | lc => window("out")',)): (2038170, 465694),
    ('prompt', ('grep(":-") <= file("sample1.kl1") | lc',)): (957748, 286597),
    # R7 ls (2026-11-25): the home directory through 204 and 237, the
    # listing's form INFERENCE (fep.listing), on both models
    # (R8: re-pinned below for the pkl1 home files)
    # R7G (2026-11-25): gc, and r7g_gc.py's session, on both models
    # (the core's collector, bsv/PimmGcBox.bsv), the K lines included
    ('prompt', ('gc',)): (368543, 89179),
    ('prompt', ('gc', 'compile', '!package work', 'sample1', '!exit', 'gc', 'listener',
                'default_package(work).', 'sample1:sieve([1,2,3],E,O).')): (7880429, 1752873),
    # R7G stage 5 (2026-11-25), a collection when memory runs out: keyed
    # (kind, typed, the heap limit), LIMITS
    ('prompt', ('compile', '!package work', 'sample1', '!exit', 'listener',
                'default_package(work).', 'sample1:sieve([1,2,3],E,O).'), 2952727): (7144911, 1575086),
    ('prompt', ('echo("a b c") | cat | lc',), 2000000): (2123508, 501560),
    ('prompt', ('ts', ''), 2050000): (705106, 160945),
    ('prompt', ('ts', ''), 1900000): (431779, 135590),
    ('prompt', ('ts', ''), 2000000): (445203, 135785),
    # R7, the Listener's pools (2026-11-25): the primer's three examples
    # (primer25.tex:2120-2190), APPS listener_pools
    ('prompt', LISTENER_POOLS): (3847621, 967660),
    # R8 (2026-11-25): the pkl1 samples (APPS pkl1_*), measured on the
    # reference, then on both models by bsv/run_pimm_apps.sh; ls
    # re-measured for the eight new home files (was 768488, 164287), and
    # again for R8's second half's eight (2026-11-26; was 804300, 174299)
    # R9 (2026-11-26): twenty-three home files (was 877733, 186304 with
    # seventeen, measured on the reference and on both models)
    ('prompt', ('ls',)): (909279, 194035),
    ('prompt', ('compile', '!package work', 'nrev', '!exit')): (6138452, 1275047),
    ('prompt', ('compile', '!package work', 'fact_r8', '!exit', 'listener',
                'default_package(work).', 'fact:fact(10,R).')): (6328026, 1335291),
    ('prompt', ('compile', '!package work', 'nrev_r8', '!exit', 'listener',
                'default_package(work).', 'nrev:nrev([1,2,3,4,5,6,7,8],R).')): (6820828, 1466386),
    ('prompt', ('compile', '!package work', 'qsort_r8', '!exit', 'listener',
                'default_package(work).',
                'qsort:qsort([27,74,17,33,94,18,46,83,65,2],R).')): (8142420, 1852929),
    ('prompt', ('compile', '!package work', 'kkqueen_r8', '!exit', 'listener',
                'default_package(work).', 'top:go(9,M).')): (17463720, 5419133),
    # R8's second half (2026-11-26): measured on the reference from a
    # prompt checkpoint made afresh (8,595,408 instructions; pkl1_fact
    # re-run from it gave its pin above), then on both models
    ('prompt', ('compile', '!package work', 'tak_r8', '!exit', 'listener',
                'default_package(work).', 'tak:tak(18,12,6,A).')): (10733760, 2443822),
    ('prompt', ('compile', '!package work', 'cd_r8', '!exit', 'listener',
                'default_package(work).', 'count_down:count_down(1000).')): (6064443, 1266723),
    ('prompt', ('compile', '!package work', 'lips_r8', '!exit', 'listener',
                'default_package(work).', 'print_length(40).',
                'top:make_list(30,L), top:repeat(3,L), nrev:nrev(L,R).')): (9323920, 2110069),
    ('prompt', ('compile', '!package work', 'life_r8', '!exit', 'listener',
                'default_package(work).',
                'top:life(5,6,6,2,2,L), top:count_1(L,N).')): (26192690, 7106868),
    ('prompt', ('compile', '!package work', 'nrev_r8', '!exit', 'listener',
                'default_package(work).', 'print_length(40).',
                'nrev:nrev([30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,'
                '6,5,4,3,2,1],R).')): (7294046, 1559564),
    ('prompt', ('compile', '!package work', 'qsort_r8', '!exit', 'listener',
                'default_package(work).', 'print_length(60).',
                'qsort:qsort([27,74,17,33,94,18,46,83,65,2,32,53,28,85,99,47,28,82,6,11,55,29,39,'
                '81,90,37,10,0,66,51,7,21,85,27,31,63,75,4,95,99,11,28,61,74,18,92,40,53,59,8],'
                'R).')): (8733588, 1975036),
    # R9 (2026-11-26): MGTP/G by its manual's procedure (APPS mgtp_*),
    # measured on the reference from the prompt checkpoint (8,595,408
    # instructions), then on both models
    ('prompt', mgtp_typed(False, 'q6.clause')): (94329837, 26598077),
    ('prompt', mgtp_typed(False, 'q8.clause')): (127552240, 36549912),
    ('prompt', mgtp_typed(True, 'q6.clause')): (234936778, 67790829),
    # floating point (2026-11-26, docs/float.md): APPS float_klic,
    # measured on the reference from the prompt checkpoint, then on both
    # models
    ('prompt', ('compile', '!package work', 'flt', '!exit', 'listener',
                'default_package(work).', 'flt:go(R).', 'flt:show(A).')): (11596312, 2829790),
}
# R7 ls: the home directory's listing (longrun_ipl.HOME_FILES, name order)
_LS = ''.join(' >sys>user>pmpsi>%s.1\n' % n for n in (
    'cd.kl1', 'cd_r8.kl1', 'fact.kl1', 'fact_r8.kl1', 'kkqueen.kl1', 'kkqueen_r8.kl1',
    'life.kl1', 'life_r8.kl1', 'lips.kl1', 'lips_r8.kl1', 'nrev.kl1', 'nrev_r8.kl1',
    # R9 (2026-11-26): MGTP/G's four files and the two axioms files
    'otter.kl1', 'preotter.kl1', 'prerotter.kl1', 'q6.clause', 'q8.clause',
    'qsort.kl1', 'qsort_r8.kl1', 'rotter.kl1', 'sample1.kl1', 'tak.kl1', 'tak_r8.kl1'))
# The commands past the shell (2026-11-24; docs/binary_reverse_engineering.md
# 1.4, "Commands past the shell", has each against what the primers and
# the manual print): name -> (the lines typed at the prompt, the window's
# text after them as the reference model writes it: every putb of a
# window or string-I/O window, in order).  bsv/run_pimm_apps.sh runs
# them all on both models (measured 2026-11-24; the counts in PINNED)
APPS = {
    'pwd': (('pwd',),
        (' The value of task: directory is ">sys>user>pmpsi" . \n', 'Shell>> ')),
    'echo_string': (('echo("a b c")',),
        ('"a b c"\n', 'Shell>> ')),
    'echo_list': (('echo([a,b,c])',),
        ('[a,b,c]\n', 'Shell>> ')),
    'echo_new_atom': (('echo(zorkqx)',),
        ('zorkqx\n', 'Shell>> ')),
    'usage_echo': (('usage(echo)',),
        ('Usage : echo(Data)\n', 'Shell>> ')),
    'help': (('help',),
        (' stop | stop JobNo\n kill , kill JobNo , kill all ,\n fore , fore JobNo ,\n back , back JobNo ,\n status  ,  exit  ,  help ,\n history [ N ] ,\n  ( N must be a positive integer. ) ,\n last_error , inspect ,\n alias Key [ = Value ] , unalias Key , alias ,\n  ( Key must be a atom. ) ,\n  ( Value must be a string. ) ,\n cd Directory , popd , dirs ,\n pushd [ Directory | Number ] ,\n take FileName ,\n do [ CmdLine1, CmdLine2, ... ] ,\n  ( Each CmdLine must be a string. ) ,\n\n getenv , getenv Key ,\n unsete', 'nv Key ,\n setenv Key = Value ,\n\n get , get Key ,\n unset Key ,\n  ( Key = rscinc | rscinc(JobNo) | prompt | echo\n          | node | minprio | maxprio | hl\n          | pl | pd | pal | psl | dir )\n set Key = Value ,\n    rscinc = Inc | rscinc(JobNo) = Inc\n      ( Inc = N | {High, Low} | infinite )\n      ( 1000000000 >= N, High, Low > 0 )\n  | prompt = Prompt\n  | echo = on | off\n  | node = NodeNo      ( NodeNo > 0 )\n  | minprio = Min | maxprio = Max\n      ( 4000 >= Min, Max > 0 )\n  | hl = Len', 'gth\n      ( Length >= 0  |  Length = infinite )\n  | pl = Length      | pd = Depth\n  | pal = Length     | psl = Length\n      ( Length >= 0  ,  Depth >= 0 )\n', 'Shell>> ')),
    'who': (('who',),
        ('pimos:  0  20-May-1993  00:00:30  0  0  pmpsi  local  \n', 'Shell>> ')),
    'history': (('set hl=20', 'history'),
        (' The value of hl is 20 .\n', 'Shell>> ', '  4 : history \n', 'Shell>> ')),
    # R7L (2026-11-25): from the checkpoint made with R7L's resource model
    # the shell's task is resource 10 (was 9) and its first atom 7 (was
    # 5): the IDs are given in the order the resources are registered,
    # and the boot to the prompt now registers two more before them (the
    # same 10 in ts's table); the tree is otherwise the same
    'rs': (('rs', ''),
        ('+-----+-------+-------+\n|RscID|RscType|RscName|\n+-----+-------+-------+\n10 , task , "shell:shell" \n   1 , std_switch , "inOutInter" \n   2 , in_out_inter , "inOutInter" \n   7 , atom , "atom" \n   26 , atom , "atom" \n   28 , task , "Job_1" \n      1 , std_switch , "inOutInter" \n      6 , atom , "atom" \n      9 , task , "rs:go" \n         1 , std_switch , "inOutInter" \n         3 , in_out_inter , "inOutInter" \n         7 , atom , "atom" \n         11 , atom , "atom" \n      10 , in_out_inter ,', ' "inOutInter" \n', 'OK? ', 'Shell>> ')),
    'versions': (('versions',),
        (' Module not found !! ( versions:go ) \n  [ Job#1, Node#0, PE#0 ]\n', 'Shell>> ', ' Job 1 was aborted . \n')),
    'compile_exit': (('compile', '!exit'),
        ('** KL1 Compiler **\n', 'COMPILE> ', 'Shell>> ')),
    # (2026-11-25: sample1 is now a home file, longrun_ipl.HOME_FILES, so
    # the missing file is the primer's sample2, which the home lacks)
    'compile_missing': (('compile', 'sample2', '!exit'),
        ('** KL1 Compiler **\n', 'COMPILE> ', '!ERROR! unable to open file : sample2\n', 'Total Number of Error : 1\n', 'COMPILE> ', 'Shell>> ')),
    # the primer's sample1 (primer25.tex:592-605) from the home
    # directory (longrun_ipl.home_file), R7; the whole compile since
    # 2026-11-25 (docs/binary_reverse_engineering.md 1.4, "R7, the
    # compile against the primer": the registration error is PIMOS's
    # protection for the login user pimos)
    'compile_sample1': (('compile', 'sample1', '!exit'),
        ('** KL1 Compiler **\n', 'COMPILE> ',
         'Compile File : PSI::>sys>user>pmpsi>sample1.kl1.1\n',
         "!WARNING! no with_macro declaraion. assumed `pimos'.\n[sample1.kl1@0] Compile Module : sample1\n",
         '=>  :- module sample1 .\n',
         'Compile Succeeded : sample1\n\n',
         '!ERROR! module registration error : pimos:: sample1\n',
         'Total Number of Warning : 1\nTotal Number of Error : 1\n',
         'COMPILE> ', 'Shell>> ')),
    # the same into the package `work` (the compiler's `!package`,
    # pimosman e-compiler.tex:437-440): the module is loaded, as the
    # primer's `"nak::sample1" Loaded` (primer25.tex:1297); r7_sieve.py
    # runs it
    'compile_work': (('compile', '!package work', 'sample1', '!exit'),
        ('** KL1 Compiler **\n', 'COMPILE> ',
         'Package : work\n!WARNING! not included in the working packages : work\n',
         'COMPILE> ',
         'Compile File : PSI::>sys>user>pmpsi>sample1.kl1.1\n',
         "!WARNING! no with_macro declaraion. assumed `pimos'.\n[sample1.kl1@0] Compile Module : sample1\n",
         '=>  :- module sample1 .\n',
         'Compile Succeeded : sample1\n\n',
         '"work:: sample1" Loaded\n',
         'Total Number of Warning : 1\n',
         'COMPILE> ', 'Shell>> ')),
    # `ts` (2026-11-25): past add_bignum, then (R7L) past set_timer to a
    # time still to come, the alarm (pimm.py i_set_timer, fire_alarm;
    # bsv/PimmTBox.bsv): the task table after on_after(10000)
    # (kernel/task/int_hdl.kl1:39-88), then its `OK? `, answered by
    # the empty line typed
    'ts': (('ts', ''),
        ('+------+--------+------+--------+-----------+\n|TaskID|TaskName|Status|RscLimit|ConsumedRsc|\n+------+--------+------+--------+-----------+\n10 , "shell:shell" , running,2000000000,14668\n   28 , "Job_1" , running,1000000000,1720\n      9 , "ts:go" , running,2000000000,2324\n',
         'OK? ', 'Shell>> ')),
    # R7L (2026-11-25): the Listener, and in it the primer's goal
    # sample1:sieve([1,2,3],E,O) (primer25.tex:1343-1349), compiled into
    # work as compile_work, the Listener told so by its own
    # default_package(work). (pimosman e-listener.tex:2508-2522).  The
    # answer is ` E =[2]` where the primer prints `E = [2]`: the held
    # unparser puts a space between a variable and a special atom and
    # none after `=` before `[` (utility/ioutls/uparse.kl1:573-604,
    # checkQuote), and the Listener prints the vector {=, variable(K),
    # WT} with it (debugger/listener/buffer.kl1:97-106): the held
    # source's text, not a slip of the model
    'listener_sieve': (('compile', '!package work', 'sample1', '!exit', 'listener',
                        'default_package(work).', 'sample1:sieve([1,2,3],E,O).'),
        ('** KL1 Compiler **\n', 'COMPILE> ',
         'Package : work\n!WARNING! not included in the working packages : work\n',
         'COMPILE> ',
         'Compile File : PSI::>sys>user>pmpsi>sample1.kl1.1\n',
         "!WARNING! no with_macro declaraion. assumed `pimos'.\n[sample1.kl1@0] Compile Module : sample1\n",
         '=>  :- module sample1 .\n',
         'Compile Succeeded : sample1\n\n',
         '"work:: sample1" Loaded\n',
         'Total Number of Warning : 1\n',
         'COMPILE> ', 'Shell>> ',
         '*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\nCURRENT DIRECTORY : >sys>user>pmpsi\n\n',
         '[1] ', '\n', '[2] ', ' E =[2]\n O =[1,3]\n\n', '[3] ')),
    # R7P (2026-11-25), the pipe (pimosman e-shell.tex:140-227, the
    # grammar and its examples; docs/binary_reverse_engineering.md 1.4,
    # "R7P, the pipe").  The manual's Example 1 form `a | b`: lc
    # (shell/utils/lc.kl1) counts the one line echo writes
    'pipe_echo': (('echo("a b c") | lc',),
        ('$$$ Line = 1 $$$\n', 'Shell>> ')),
    # three stages, so tos.kl1's createMed (55-68) is run: cat passes
    # the line on
    'pipe_three': (('echo("a b c") | cat | lc',),
        ('$$$ Line = 1 $$$\n', 'Shell>> ')),
    # the primer's pipe (primer25.tex:1879) in the manual's job form
    # `a <= in | b => out` (e-shell.tex:227): grep(":-") reads the
    # primer's sample1.kl1 (the home file, longrun_ipl.HOME_FILES) and
    # lc counts its lines with ":-": 5, the count of the primer's text
    # (primer25.tex:592-605: the module and public declarations and
    # the three clause heads).  lc's output goes to the window "out"
    # (fep.py's window device; the text is its putb)
    'pipe_grep': (('grep(":-") <= file("sample1.kl1") | lc => window("out")',),
        ('$$$ Line = 5 $$$\n', 'Shell>> ')),
    # the primer's line as printed: the held PIMOS fails it.  The job
    # has `<=` and no `=>`, so its stdio is {in, out_inter}, served by
    # task_std_handler:in_outInter, whose make_branch(out_inter) answers
    # `out` (kernel/stdio/stdhdl.kl1:299-305; the linked binary agrees,
    # task_std_handler cell 1567 write_atom out); lc's vector is then
    # {in, out, *} and task_stdio:invoke_std_handler/3 has no clause for
    # it (kernel/stdio/std.kl1:281-296): a reduction failure, then the
    # run dry, lc's get_std raises unanswered.  Nothing written.
    # ref/pimm/r7p_pipe.py changes that one atom on the reference and
    # the same line counts 5
    'pipe_primer': (('grep(":-") <= file("sample1.kl1") | lc',),
        ()),
    # R7 ls (2026-11-25): ls.kl1 opens the directory (204), lists "*.*"
    # (237) and prints each entry with its directory in front (shell/
    # utils/pathname.kl1 loop/5), one a line.  The FEP's answer is
    # INFERENCE from that reader (fep.listing: entries LF-ended, a file
    # with its version), so the line is ours too: the primer prints no
    # ls.  The home had the one file, sample1.kl1; since R8 (2026-11-25)
    # also the four pkl1 samples and their adaptations (OURS,
    # longrun_ipl.PKL1_ADAPT), nine files in the name order; since R8's
    # second half (2026-11-26) all eight samples and their adaptations,
    # seventeen files; since R9 (2026-11-26) MGTP/G's four files and
    # the two axioms files too, twenty-three (687 characters, still two
    # parts).  Injection
    # (OBSERVED 2026-11-25, before R8, the one file): home_listing
    # without the version (".1") gives ' >sys>user>pmpsi>sample1.kl1>'
    # (taken for a directory) and the counts (768817, 164311): FAIL
    # against this row and PINNED.  Re-observed with the nine (R8) and
    # the seventeen (R8's second half): see the pkl1 rows' headers below.
    # With seventeen the text is written in two parts, the first 490
    # characters long, as help's is (the window's text in pieces of the
    # writer's buffer, observed on the reference)
    'ls': (('ls',), (_LS[:490], _LS[490:], 'Shell>> ')),
    # R7G (2026-11-25): the shell's gc (shell/utils/gc.kl1 go/0:
    # collect_garbage on each processor; nothing written), then the
    # collection at the next goal switch on both models, INFERENCE/OURS
    # (ref/pimm/pimm_gc.py, bsv/PimmGcBox.bsv): one line
    # `K gc 32768 77892213 77892213 79768684 a8652141`.  gc_listener is
    # ref/pimm/r7g_gc.py's session: a second K line, `K gc 77892213
    # 82173730 32768 2452104 638807af`, back to the heap's base.
    # Injections in PimmGcBox.bsv, OBSERVED on gc (each FAIL at the line
    # given, every line before it identical): the links pass clearing
    # every link: line 198,832, the K line's checksum 0e81de44; a mixed
    # block's unbound variable not moved in: the same line, `... 79768686
    # 763810b1`; a waiting SCSI command's first variable not moved: line
    # 254,630, the core's `E error: scsi: a waiting command's variable
    # was not free` where the reference writes it
    'gc': (('gc',),
        ('Shell>> ',)),
    'gc_listener': (('gc', 'compile', '!package work', 'sample1', '!exit', 'gc', 'listener',
                     'default_package(work).', 'sample1:sieve([1,2,3],E,O).'),
        ('Shell>> ', '** KL1 Compiler **\n', 'COMPILE> ', 'Package : work\n!WARNING! not included in the working packages : work\n', 'COMPILE> ', 'Compile File : PSI::>sys>user>pmpsi>sample1.kl1.1\n', "!WARNING! no with_macro declaraion. assumed `pimos'.\n[sample1.kl1@0] Compile Module : sample1\n", '=>  :- module sample1 .\n', 'Compile Succeeded : sample1\n\n', '"work:: sample1" Loaded\n', 'Total Number of Warning : 1\n', 'COMPILE> ', 'Shell>> ', 'Shell>> ', '*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\nCURRENT DIRECTORY : >sys>user>pmpsi\n\n', '[1] ', '\n', '[2] ', ' E =[2]\n O =[1,3]\n\n', '[3] ')),
}
# R7, the Listener's pools (2026-11-25): the primer's three examples, in
# its order, as the held Listener answers them.  Against the primer's
# text (docs/binary_reverse_engineering.md 1.4, "The Listener's pools"):
# every value the same but keyed_bag's F, whose two entries come in the
# other order (get_all walks the hash table from its top bucket,
# utility/pool/k_bag.kl1:298-301, and the bucket is hasher:hash of the
# key: of an atom, builtin hash, the firmware's function (ref/pu/
# check_hash.py, 2026-12-03; the value itself for an atom) on an atom number of OURS); the spacing the held unparser's (as
# listener_sieve's); print_length(2) is typed first because the primer's
# answers are cut after two elements (`put("str"), ... ]`,
# `put(key,"str", ...)`), where the held Listener's own default is 10
# (debugger/listener/buffer.kl1:35-36): INFERENCE, the primer does not
# say it was set
APPS_POOLS = ('listener_pools', (LISTENER_POOLS,
    ('*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\nCURRENT DIRECTORY : >sys>user>pmpsi\n\n',
     '[1] ', '\n', '[2] ',
     ' A = yes\n B ={vect}\n C =[atom,"str"]\n D ={}\n S =[empty(yes),put("str"), ... ]\n\n', '[3] ',
     ' A = yes\n B = no\n C ="str2"\n D ={atom}\n E = v(1)\n F =[str("str1"),{{vect},v(100)}]\n'
     ' S =[empty(yes),put("atom",atom), ... ]\n\n', '[4] ',
     ' A ={}\n B ={"str"}\n C = atom\n S =[put(key,"str", ... ),put(key,atom, ... ), ... ]\n\n', '[5] ')))
APPS[APPS_POOLS[0]] = APPS_POOLS[1]
# R8 (2026-11-25): pkl1's samples (docs/pkl1/, ICOT Free Software from
# pkl1.tar.Z) compiled by PIMOS's own compiler into the package work,
# then run through the Listener as listener_sieve runs sample1's sieve.
# The answers are KLIC 2.002's on the same modules (our build of the
# held klic-2.002.tgz, OURS: fact(10) 3628800, nrev of [1..8] reversed,
# qsort's ten sorted, go(9) 352; docs/binary_reverse_engineering.md
# 1.4, "R8, the pkl1 samples"), and go(9)'s 352 is also the number
# kkqueen.kl1's own header prints ("for N = 9, should print M = 352").
# pkl1_held: the sample as distributed, refused by the held compiler:
# each module `Compile Aborted ... public declaration not found`
# (library/compiler/isblt.kl1:100-103 check_public_declarations: no
# `:- public`), and top/0's builtin:print `undefined predicate found`
# (newnorm.kl1:735-748: `builtin:` is the compiler's own built-ins).
# The other rows compile NAME_r8.kl1, the sample with the least change
# the held compiler takes (OURS, longrun_ipl.PKL1_ADAPT: a `:- public`
# line, the `top` module dropped)
# Observed injections (2026-11-25, private copies): on the reference
# alone, pimm.py i_b_multiply giving 3628801 for 3628800: pkl1_fact's
# counts equal its pin (6328026, 1335291) and the window check FAILs on
# ' R = 3628801' (the answer, not the pin, catches a fault both models
# would share); on the core, from pkl1_fact's kept checkpoint,
# PimmMBox.bsv's multiplier stopped after 3 of 32 steps: FAIL at line
# 1434053, instruction 288310 (R 3 0000000064 / R 3 0000000014, in the
# compile), and the product 3628800 given as 3628801: FAIL at line
# 6149926, instruction 1315168 (R 3 0000375f00 / R 3 0000375f01, fact's
# last multiply).  ls re-observed with the nine home files, home_listing
# without the version: FAIL, (807269, 174515) against the pin
APPS['pkl1_held'] = (('compile', '!package work', 'nrev', '!exit'),
    ('** KL1 Compiler **\n', 'COMPILE> ',
     'Package : work\n!WARNING! not included in the working packages : work\n', 'COMPILE> ',
     'Compile File : PSI::>sys>user>pmpsi>nrev.kl1.1\n',
     "!WARNING! no with_macro declaraion. assumed `pimos'.\n[nrev.kl1@0] Compile Module : top\n",
     '=>  :- module top .\n',
     'Compile Aborted : []\n\n!ERROR! public declaration not found\n'
     '!ERROR![nrev.kl1@1] in top/ 0 : undefined predicate found : print/ 1\n',
     '=> top :-\n      make_list(30,L) ,\n      builtin: print(L) ,\n      nrev: nrev(L,R) ,\n'
     '      builtin: print(R) .\n',
     '!WARNING![nrev.kl1@1] unused predicate found : top/ 0\n',
     '=> top :-\n      make_list(30,L) ,\n      builtin: print(L) ,\n      nrev: nrev(L,R) ,\n'
     '      builtin: print(R) .\n',
     '[nrev.kl1@5] Compile Module : nrev\n', '=>  :- module nrev .\n',
     'Compile Aborted : []\n\n!ERROR! public declaration not found\n',
     'Total Number of Warning : 2\nTotal Number of Error : 3\n', 'COMPILE> ', 'Shell>> '))


def _pkl1(file, module, goal, answer):
    """an R8 row: FILE compiled into work (MODULE loaded), then GOAL
    in the Listener, answered ANSWER"""
    return (('compile', '!package work', file, '!exit', 'listener', 'default_package(work).', goal),
            ('** KL1 Compiler **\n', 'COMPILE> ',
             'Package : work\n!WARNING! not included in the working packages : work\n',
             'COMPILE> ', 'Compile File : PSI::>sys>user>pmpsi>%s.kl1.1\n' % file,
             "!WARNING! no with_macro declaraion. assumed `pimos'.\n[%s.kl1@0] Compile Module : %s\n"
             % (file, module),
             '=>  :- module %s .\n' % module, 'Compile Succeeded : %s\n\n' % module,
             '"work:: %s" Loaded\n' % module, 'Total Number of Warning : 1\n', 'COMPILE> ',
             'Shell>> ',
             '*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\n'
             'CURRENT DIRECTORY : >sys>user>pmpsi\n\n',
             '[1] ', '\n', '[2] ', answer, '[3] '))


APPS['pkl1_fact'] = _pkl1('fact_r8', 'fact', 'fact:fact(10,R).', ' R = 3628800\n\n')
APPS['pkl1_nrev'] = _pkl1('nrev_r8', 'nrev', 'nrev:nrev([1,2,3,4,5,6,7,8],R).',
                          ' R =[8,7,6,5,4,3,2,1]\n\n')
APPS['pkl1_qsort'] = _pkl1('qsort_r8', 'qsort', 'qsort:qsort([27,74,17,33,94,18,46,83,65,2],R).',
                           ' R =[2,17,18,27,33,46,65,74,83,94]\n\n')
# kkqueen's go/2 is in its module top: work::top, found before pimos::top
# by the Listener's default package (e-proginfo.tex:397, the package
# search)
APPS['pkl1_kkqueen'] = _pkl1('kkqueen_r8', 'top', 'top:go(9,M).', ' M = 352\n\n')
# R8's second half (2026-11-26): the other four samples, tak, cd, lips
# and life (longrun_ipl.PKL1_ADAPT, OURS), and the samples' own larger
# inputs, nrev.kl1's make_list(30) and qsort.kl1's list50, with the
# Listener's print_length raised first (INFERENCE: the samples print
# with KLIC's builtin:print, which has no such limit; the held
# Listener's default is 10, debugger/listener/buffer.kl1:35-36, and
# print_length(N) is the Listener's own command, as listener_pools
# types print_length(2)).  Every answer is KLIC 2.002's on the same
# NAME_r8.kl1 text (docs/pkl1/klic_oracle/oracle_r8b.out: tak(18,12,6)
# 7, life's L and N = 19, lips's L and R, qsort's fifty sorted, nrev's
# thirty reversed).  cd binds nothing: its oracle is that the goal ends
# without a failure (KLIC exits 0; the Listener answers an empty line
# and the next prompt), and the count pin.  lips is two modules (top
# and nrev, loaded nrev first); life's display/1 stays and is the
# compile's second warning (unused).  Observed injections: see
# docs/binary_reverse_engineering.md 1.4, "R8, the other four"


def _pkl1b(file, compiled, goals):
    """an R8 row of the second half: FILE compiled into work, COMPILED
    the compiler's window parts between the file's line and the
    warning total, then each (GOAL, ANSWER) in the Listener"""
    head = ('** KL1 Compiler **\n', 'COMPILE> ',
            'Package : work\n!WARNING! not included in the working packages : work\n',
            'COMPILE> ', 'Compile File : PSI::>sys>user>pmpsi>%s.kl1.1\n' % file)
    listener = ('*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\n'
                'CURRENT DIRECTORY : >sys>user>pmpsi\n\n', '[1] ', '\n')
    win = head + compiled + ('COMPILE> ', 'Shell>> ') + listener
    for i, (_g, a) in enumerate(goals):
        win += ('[%d] ' % (i + 2), a)
    win += ('[%d] ' % (len(goals) + 2),)
    return (('compile', '!package work', file, '!exit', 'listener', 'default_package(work).')
            + tuple(g for g, _a in goals), win)


def _one(file, module, warnings=1, extra=()):
    """the compiler's window parts for FILE's one MODULE"""
    return ("!WARNING! no with_macro declaraion. assumed `pimos'.\n[%s.kl1@0] Compile Module : %s\n"
            % (file, module), '=>  :- module %s .\n' % module,
            'Compile Succeeded : %s\n\n' % module + ''.join(extra[:1])) + tuple(extra[1:]) + (
            '"work:: %s" Loaded\n' % module, 'Total Number of Warning : %d\n' % warnings)


LIST30 = '[' + ','.join(str(i) for i in range(30, 0, -1)) + ']'
UP30 = '[' + ','.join(str(i) for i in range(1, 31)) + ']'
LIST50 = ('[27,74,17,33,94,18,46,83,65,2,32,53,28,85,99,47,28,82,6,11,55,29,39,81,90,37,10,0,'
          '66,51,7,21,85,27,31,63,75,4,95,99,11,28,61,74,18,92,40,53,59,8]')
SORTED50 = ('[0,2,4,6,7,8,10,11,11,17,18,18,21,27,27,28,28,28,29,31,32,33,37,39,40,46,47,51,53,'
            '53,55,59,61,63,65,66,74,74,75,81,82,83,85,85,90,92,94,95,99,99]')
APPS['pkl1_tak'] = _pkl1b('tak_r8', _one('tak_r8', 'tak'), (('tak:tak(18,12,6,A).', ' A = 7\n\n'),))
APPS['pkl1_cd'] = _pkl1b('cd_r8', _one('cd_r8', 'count_down'),
                         (('count_down:count_down(1000).', '\n'),))
APPS['pkl1_lips'] = _pkl1b('lips_r8', (
    "!WARNING! no with_macro declaraion. assumed `pimos'.\n[lips_r8.kl1@0] Compile Module : top\n",
    '=>  :- module top .\n', 'Compile Succeeded : top\n\n[lips_r8.kl1@7] Compile Module : nrev\n',
    '=>  :- module nrev .\n', 'Compile Succeeded : nrev\n\n',
    '"work:: nrev" Loaded\n"work:: top" Loaded\n', 'Total Number of Warning : 1\n'),
    (('print_length(40).', '\n'),
     ('top:make_list(30,L), top:repeat(3,L), nrev:nrev(L,R).',
      ' L =%s\n R =%s\n\n' % (LIST30, UP30))))
APPS['pkl1_life'] = _pkl1b('life_r8', _one('life_r8', 'top', 2, (
    '!WARNING![life_r8.kl1@3] unused predicate found : display/ 1\n',
    '=> display(A) :-\n    display_console(A) |\n      true .\n')),
    (('top:life(5,6,6,2,2,L), top:count_1(L,N).',
      ' L =[[1,1,0,0,0,1],[1,0,1,1,1,0],[1,0,0,0,0,0],[1,1,0,1,0,1],[1,1,1,0,1,1],[1,0,0,1,0,0]]\n'
      ' N = 19\n\n'),))
APPS['pkl1_nrev30'] = _pkl1b('nrev_r8', _one('nrev_r8', 'nrev'),
                             (('print_length(40).', '\n'),
                              ('nrev:nrev(%s,R).' % LIST30, ' R =%s\n\n' % UP30)))
APPS['pkl1_qsort50'] = _pkl1b('qsort_r8', _one('qsort_r8', 'qsort'),
                              (('print_length(60).', '\n'),
                               ('qsort:qsort(%s,R).' % LIST50, ' R =%s\n\n' % SORTED50)))
# Floating point (2026-11-26, docs/float.md): docs/float/flt.kl1 (OURS)
# compiled into work by the held compiler and run in the Listener.  It
# is served as HOME>flt.kl1 for this row alone (APP_FILES, through
# longrun_ipl.add_home_file in the row's own process), so ls's listing
# and its pin stay as they are.  The answers of go/1 are KLIC 2.002's
# on the same text (docs/float/oracle_flt.out, docs/float.md "The KLIC
# comparison"); show/1's float is printed by PIMOS's own printer (held
# code), as 3.750000E+0 (OBSERVED 2026-11-26), KLIC printing 3.750000
APP_FILES = {'float_klic': {'flt.kl1': os.path.join(HERE, '..', '..', 'docs', 'float',
                                                    'flt.kl1')}}
APPS['float_klic'] = _pkl1b('flt', _one('flt', 'flt'),
                            (('flt:go(R).', ' R =[3,-8,125,15,lt,eq,gt,10]\n\n'),
                             ('flt:show(A).', ' A = 3.750000E+0\n\n')))
# R9 (2026-11-26): MGTP/G, IFS No.22 (longrun_ipl MGTP_TGZ, served whole
# as home files), by its manual's own procedure (mgtp/manualE.tex
# 86-128 for MGTP/G/MERC, 132-178 for MGTP/G/MERC/PF): compile the
# preprocessor and the prover in the shell's compiler (into the package
# work, as R8), `!attach clause clause_trans_o` (the preprocessor for
# the .clause suffix), compile the axioms (the module mgtp), back to the
# shell, relink(hyper_o), then hyper_o:do(N,^M) in the Listener.  The
# axioms are the manual's 8-Queens (q8.clause, manualE.tex 214-224 as
# printed) and the same cut to 6 (q6.clause, OURS); their models are
# the N-Queens solutions, 4 for 6 and 92 for 8, each a list of N
# q(Row,Column) with the second argument [] ("all components ...
# nil", manualE.tex 120).  The Listener's statistics are on
# (`statistics.`, debugger/listener/task_mon.kl1 display_statistics,
# " N reductions" after the answer) for the manual's reduction counts
# (manualE.tex 228-240: 18,759 for N = 6 on MERC, 384,567 for 8, 10,949
# for 6 on PF); print_depth and print_length raised so the models print
# whole (INFERENCE: the manual does not say how it printed them).
# The held PIMOS refuses both relinks typed at the shell, for causes in
# its source, and is not patched: `relink(hyper_o)`, the manual's text,
# is ` non existent module : hyper_o` (library/utility/relink.kl1
# get_module/6 looks an atom up in the shell's default package, pimos;
# the module is work::hyper_o), and `relink(work::hyper_o)` finds it but
# resolves its references from pimos (` undefined module : pimos::
# mgtp`).  Neither is needed: loading mgtp already linked hyper_o to it
# (the compiler's `"work:: hyper_o" Loaded` before `"work:: mgtp"
# Loaded`, the loader relinking the module that referred to the missing
# one).  MGTP/G/MERC/PF's models print a variable for the second
# argument: rotter.kl1:23-25 builds mdl(HBGL,TBGL) with TBGL a variable
# of that clause alone (its head names tbgl(Max,TBGLV)), the held
# program's own text.  Observed on both models: see
# docs/binary_reverse_engineering.md 1.4, "R9, MGTP/G".
def _mgtp(pf, axioms, models, red, msec):
    """an R9 row: MGTP/G/MERC (pf False) or MGTP/G/MERC/PF on AXIOMS,
    the Listener's answer MODELS (the text after ' M ='), RED
    reductions in MSEC msec, and the statistics of the three commands
    before it (MSEC[1:])"""
    pre, main, trans, hyper = mgtp_names(pf)
    typed = mgtp_typed(pf, axioms)
    f = lambda n: 'Compile File : PSI::>sys>user>pmpsi>%s.1\n' % n       # noqa: E731
    pre_done = (('Compile Succeeded : clause_trans_r\n\n!WARNING! register shortage in the guard '
                 '1 time(s) : clause2kl1_a_sntnc/ 15\n', '"work:: clause_trans_r" Loaded\n',
                 'Total Number of Warning : 1\n') if pf else
                ('Compile Succeeded : clause_trans_o\n\n', '"work:: clause_trans_o" Loaded\n',
                 'Compilation(s) Succeeded\n'))
    d, c = ('df1', 'cf1') if pf else ('d', 'c')
    win = (('** KL1 Compiler **\n', 'COMPILE> ',
            'Package : work\n!WARNING! not included in the working packages : work\n',
            'COMPILE> ', f(pre + '.kl1'), '[%s.kl1@0] Compile Module : %s\n' % (pre, trans),
            '=>  :- module %s .\n' % trans) + pre_done
           + ('COMPILE> ', f(main + '.kl1'), '[%s.kl1@0] Compile Module : %s\n' % (main, hyper),
              '=>  :- module %s .\n' % hyper, 'Compile Succeeded : %s\n\n' % hyper,
              '!ERROR! undefined module : work:: mgtp (referred from : work:: %s)\n' % hyper,
              'Total Number of Error : 1\n', 'COMPILE> ',
              'Preprocess : clause => pkl1 : %s\n' % trans, 'COMPILE> ', f(axioms),
              '[%s] Compile Module : mgtp\n' % axioms,
              'Compile Succeeded : mgtp\n\n!WARNING! register shortage in the guard 1 time(s) : '
              '%s/ 4\n!WARNING! register shortage in the guard 2 time(s) : %s/ 4\n' % (d, c),
              '"work:: %s" Loaded\n"work:: mgtp" Loaded\n' % hyper,
              'Total Number of Warning : 2\n', 'COMPILE> ', 'Shell>> ',
              '!ERROR! non existent module : %s\n' % hyper, 'Total Number of Error : 1\n',
              'Shell>> ',
              '!ERROR! undefined module : pimos:: mgtp (referred from : pimos:: %s)\n' % hyper,
              'Total Number of Error : 1\n', 'Shell>> ',
              '*** KL1 LISTENER (V 3.600 20-May-93) ***\nDEFAULT PACKAGE   : pimos\n'
              'CURRENT DIRECTORY : >sys>user>pmpsi\n\n', '[1] ', '\n'))
    for i, (r, t) in enumerate(zip((20, 15, 15), msec[1:])):
        win += ('[%d] ' % (i + 2), ' %d reductions\n %d msec\n\n' % (r, t))
    # the answer, in the window's pieces of 490 characters (as ls's)
    ans = ' M =%s\n %d reductions\n %d msec\n\n' % (models, red, msec[0])
    return typed, win + ('[5] ',) + tuple(ans[i:i + 490] for i in range(0, len(ans), 490)) + (
        '[6] ',)




def queens(n):
    """the N-Queens solutions, each as the columns of rows n..1, by brute
    force: the oracle for the models (independent of both models)"""
    import itertools
    return {''.join(str(p[r]) for r in range(n - 1, -1, -1))
            for p in itertools.permutations(range(1, n + 1))
            if len({p[i] - i for i in range(n)}) == n and len({p[i] + i for i in range(n)}) == n}


def merc_models(cols):
    """MGTP/G/MERC's answer: the models in the order the Listener printed
    them (observed), each the columns of rows N..1; they must be every
    solution, once (queens)"""
    sols = cols.split()
    n = len(sols[0])
    assert len(sols) == len(set(sols)) and set(sols) == queens(n), 'not the %d-Queens' % n
    return '[' + ','.join('mdl([%s],[])' % ','.join('q(%d,%s)' % (n - i, ch) for i, ch in
                                                    enumerate(c)) for c in sols) + ']'


Q6_MODELS = '531642 415263 362514 246135'
Q8_MODELS = ('42736851 52473861 35286471 36428571 57138642 46831752 36814752 53847162 57413862 '
             '41586372 36418572 47531682 64285713 64718253 17468253 68241753 62714853 47185263 '
             '58417263 48157263 27581463 17582463 25741863 42751863 57142863 64158273 51468273 '
             '52617483 63728514 27368514 73168524 51863724 15863724 36815724 63175824 75316824 '
             '73825164 53172864 25713864 36258174 61528374 83162574 28613574 57263184 36275184 '
             '62713584 37286415 63724815 42736815 71386425 16837425 38471625 63741825 74286135 '
             '46827135 26174835 24683175 36824175 63184275 84136275 48136275 26831475 72631485 '
             '36271485 47382516 48531726 35841726 42857136 57248136 74258136 82417536 72418536 '
             '51842736 41582736 52814736 37285146 31758246 82531746 35281746 35714286 52468317 '
             '63581427 58413627 42586137 46152837 63185247 53168247 42861357 63571428 64713528 '
             '47526138 57263148')
# MGTP/G/MERC/PF's answer for 6, as printed: the same four solutions
# (checked below), each list in its own order, and the second argument
# a variable (rotter.kl1:23-25, above)
PF6_MODELS = ('[mdl([q(5,3),q(4,1),q(6,5),q(3,6),q(2,4),q(1,2)],B),'
              'mdl([q(6,4),q(5,1),q(4,5),q(3,2),q(2,6),q(1,3)],C),'
              'mdl([q(6,3),q(5,6),q(4,2),q(3,5),q(2,1),q(1,4)],D),'
              'mdl([q(5,4),q(4,6),q(6,2),q(3,1),q(2,3),q(1,5)],E)]')
assert sorted(''.join(c for _r, c in sorted(re.findall(r'q\((\d),(\d)\)', m), reverse=True))
              for m in PF6_MODELS.split('mdl(')[1:]) == sorted(queens(6))
APPS['mgtp_q6'] = _mgtp(False, 'q6.clause', merc_models(Q6_MODELS), 21497, (61, 0, 1, 2))
APPS['mgtp_q8'] = _mgtp(False, 'q8.clause', merc_models(Q8_MODELS), 438279, (1258, 1, 2, 2))
APPS['mgtp_pf6'] = _mgtp(True, 'q6.clause', PF6_MODELS, 11048, (34, 1, 2, 2))
# R7G stage 5 (2026-11-25), a collection when memory runs out: the APPS
# run with a heap limit (pimm.Machine.heap_limit, RESTORE 5; pimm_gc.py
# "When memory runs out"), name -> cells.  Their windows are APPS's; the
# pins are keyed (kind, typed, limit)
LIMITS = {'listener_sieve_limit': 2952727, 'pipe_three_limit': 2000000, 'ts_limit': 2050000,
          'ts_short': 1900000, 'ts_heap_full': 2000000}
# ... and the collector's paths (pimm_gc.Collector.counts, summed over
# the run's collections) each such run must take on the reference: the
# core takes the same, its trace being identical, K lines included.
# Observed injections (2026-11-25, each a copy of bsv/ with one line
# changed, run against a kept work directory; bsv/README.md "R7G stage
# 5" and "R7G stage 6"):
#   GBox low <= True dropped          ts_limit FAIL line 4107 (no K gc)
#   GBox heapLo <= nlo dropped        ts_limit FAIL line 4220 (heap full)
#   GBox insurance 0                  ts_limit FAIL line 514442 (no 2nd K)
#   GBox hard-limit fatal dropped     ts_heap_full FAIL, the trace goes on
#   GcBox shortage fatal dropped      ts_short FAIL, the trace goes on
#   RESTORE 5 dropped (DROPPED)       ts_limit FAIL line 4107
#   GcBox parked SH_GOAL not moved    pipe_three_limit FAIL line 675002
#   GcBox to_processor code not moved ts_short FAIL line 150833
#   GcBox alarm setWakeup dropped     ts_limit FAIL line 523673
#   GcBox nMq <= gbox.mqOf            listener_sieve_limit FAIL line 2388104
#   GcBox nMwH <= gbox.mwHOf          pipe_three_limit FAIL line 675004
GC_PATHS = {'listener_sieve_limit': ('mq', 'to_processor'), 'pipe_three_limit': ('parked', 'mwh'),
            'ts_limit': ('alarm',), 'ts_short': ('alarm', 'to_processor')}
# R7G stage 5: listener_sieve with a heap of 2,952,727 cells.  Every
# collection is the limit's (none is asked for): the first at the first
# goal switch with an allocation (the third), the boot's 77.86M cells
# being past the limit; then four more as the compile and the Listener
# run, the heap alternating above and at its first cell.  The run is
# listener_sieve's, instruction for instruction (compare checks it
# against that pin: the same instructions, its lines and one K line a
# collection).  The limit is chosen so that the second collection falls
# at a goal switch where the merger's list holds goals and a goal of
# to_processor waits (item 2 of R7G's "Not run").  How it was placed: a
# reference run without the limit, recording at each goal switch k the
# heap allocated so far A[k] and which of those roots are non-empty; the
# first collection falls at the first switch with A > 0 (c1), leaving
# live1 = 1,868,250 cells, and L = live1 + 4096 + (A[k-1] - A[c1]) + 1
# puts the second at switch k.  It is the first session in which those
# roots are moved.  The 3,000,000 of the
# first measurement gives four collections and neither path
# (measured 2026-11-25 on both models: 7,144,910 lines, PASS)
APPS['listener_sieve_limit'] = APPS['listener_sieve']
# pipe_three with 2,000,000: eleven collections, the second with a goal
# parked in a shoen (a shoen with no resource left, R7L) and goals made
# ready since the last pickup (the merger's mwh)
APPS['pipe_three_limit'] = APPS['pipe_three']
# ts with 2,050,000: three collections, the second while set_timer's
# alarm is armed (its variable a root)
APPS['ts_limit'] = APPS['ts']
# ts with 1,900,000: the live heap grows until a collection leaves no
# room under the limit, the machine's end after its K line (the eleventh,
# `gc: memory shortage`), the window empty; on the way the alarm's and a
# to_processor goal's paths
APPS['ts_short'] = (APPS['ts'][0], ())
# ts with 2,000,000: after the first collection one reduction takes the
# heap past the limit itself before the next goal switch (the warning is
# 4096 cells, VPIM's; one SCSI buffer is 4097): `heap full: past the
# heap limit`, the window empty
APPS['ts_heap_full'] = (APPS['ts'][0], ())
POISON = (0xff, 0xdeadbeef)     # a heap cell the saved machine never wrote
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


class Sink:
    """The reference's trace, to a file; the console's lines kept, the
    instructions counted."""

    def __init__(self, f):
        self.f = f
        self.lines = 0
        self.instructions = 0
        self.kept = []

    def append(self, line):
        self.f.write(line)
        self.f.write('\n')
        self.lines += 1
        c = line[0]
        if c == 'I':
            self.instructions += 1
        elif c in 'CS':
            self.kept.append(line)


def load(path):
    with open(path, 'rb') as f:
        m, loaded, info = pickle.load(f)
    say('loaded %s' % path)
    return m, loaded, info, ('prompt' if 'prompt' in info else 'link')


def typed(argv):
    return [argv[i + 1] for i, a in enumerate(argv) if a == '--type']


def write_heap(m, path):
    """The heap, heap's first cell to hp, as the bench's memory loads
    it: one addressed block, a cell never written given POISON."""
    base = m.load + pimm.HEAP
    mem = m.mem
    n = len(m.cells)
    for i in range(pimm.HEAP):
        assert (mem.get(m.load + i) == list.__getitem__(m.cells, i)) if i < n \
            else m.load + i not in mem, 'a cell below the heap is not the image\'s: %d' % i
    gaps = 0
    with open(path, 'w') as f:
        f.write('@%x\n' % pimm.HEAP)
        chunk = []
        for a in range(base, m.hp):
            c = mem.get(a)
            if c is None:
                c = POISON
                gaps += 1
            chunk.append('%02x%08x\n' % c)
            if len(chunk) >= 1 << 16:
                f.write(''.join(chunk))
                chunk = []
        f.write(''.join(chunk))
    say('heap written: %d cells, %d never written' % (m.hp - base, gaps))
    return gaps


def restore_ops(m):
    """The RESTORE operations for what of m is not in its memory."""
    assert m.rq == 0 and m.mq == 0 and m.mwh == 0 and m.mwt == 0 and m.shoen == 0, \
        'the saved machine is not between runs'
    # R7L: no RESTORE carries an alarm (pimm.py alarm_var) or a moved
    # clock; until R7L set_timer to a time still to come was refused, so
    # no saved machine has one
    assert m.alarm_var is None and m.tick_skip == 0, 'the saved machine has an alarm armed'
    # R7G: no RESTORE carries the heap's moved start (pimm_gc.py heap_lo;
    # PimmGcBox's lo starts at the heap's first cell) or a request
    assert not getattr(m, 'heap_lo', None) and not m.gc_request, \
        'the saved machine was collected (R7G): not restorable'
    ops = []

    def R(which, cell):
        ops.append((driver.RESTORE, which, 0, cell))
    R(0, (0, m.hp & pimm.M32))
    R(1, (0, m.next_atom))
    R(2, (0, m.steps // pimm.INSTRUCTIONS_PER_TICK))
    R(3, (0, m.steps % pimm.INSTRUCTIONS_PER_TICK))
    R(4, (0, m.scsi_commands & pimm.M32))
    if m.heap_limit:
        R(5, (0, m.heap_limit))     # R7G stage 5: the heap limit (PimmCore.restore)
    for c in m.scsi_waiting:
        for which, cell in ((16, (pimm.INT, c['unit'] & pimm.M32)),
                            (17, (pimm.INT, c['lun'] & pimm.M32)),
                            (18, (pimm.INT, c['dir'] & pimm.M32)),
                            (19, (pimm.INT, c['length'] & pimm.M32)),
                            (20, c['cdbw']), (21, (0, len(c['cdb']))),
                            (22, c['word']), (23, (0, len(c['buf']))),
                            (24, c['outs'][0]), (25, c['outs'][1]), (26, c['outs'][2])):
            R(which, cell)
        R(31, (0, 0))
    return ops


def splice_counter(m, stats):
    """Count the merger's splices (pimm.py pick: the goals made ready
    since the last pickup put in front of the merger's list), and those
    onto a list that is not empty."""
    pick = m.pick

    def counted():
        if m.mwh:
            stats['splices'] += 1
            if m.mq:
                stats['onto_nonempty'] += 1
        return pick()
    m.pick = counted


def play(m, loaded, kind, lines, sink, stats=None):
    """The script, performed on the reference as it is made: go()'s
    loop, as bench operations.  Returns (ops, events, stop)."""
    ops = restore_ops(m)
    slot = [(0, 0)] * 16
    outs = []

    def op(o):
        ops.append(o)
        driver.Script._do(m, slot, o, outs, '')
    m.tr = sink
    if stats is not None:
        splice_counter(m, stats)
    im = m.im
    if kind == 'link':
        assert not m.scsi_waiting and m.fep is None
        op((driver.NEWVAR, 0, 0, (0, 0)))
        boot = slot[0]
        op((driver.ARGC, 1, 0, pimm.marked(loaded)))
        op((driver.ARGC, 2, 0, pimm.marked(boot)))
        op((driver.SPAWN, 2, 0, (0, pimm.predicate(im, 'top', 'go_pimos1/2'))))
        op((driver.ARGC, 1, 0, boot))
        op((driver.SPAWN, 1, 0, (0, pimm.predicate(im, 'ipl', 'make_boot_info/1'))))
        dev = m.fep = fepm.Fep(longrun.kernel_file, getb_unit=2, lines=lines,
                               list_dir=longrun.home_listing)
    else:
        dev = m.fep
        dev.open_file = longrun.kernel_file
        dev.list_dir = longrun.home_listing     # R7, ls (a machine saved before it has none)
        dev.script = [('getl', line) for line in lines]
    events = []
    stop = None
    skips = 0
    try:
        while True:
            ops.append((driver.RUN, 0, 0, (0, 0)))
            try:
                m.run(limit=10 ** 12)
            except pimm.Suspend:
                pass
            ops.append((driver.POLL, 0, 0, (0, 0)))
            if m.scsi_poll():
                skips = 0
                continue
            # R7L: an alarm armed, the clock moved on to it (driver
            # ALARM) before a typed line is given: the SCSI device
            # first, then time, then the keyboard.  An alarm armed again
            # and again with nothing else happening would starve the
            # keyboard: refused after 100
            if m.alarm_var is not None:
                skips += 1
                if skips > 100:
                    raise pimm.Unimplemented('100 alarms in a row with nothing else to do')
                ops.append((driver.ALARM, 0, 0, (0, 0)))
                m.alarm_skip()
                continue
            skips = 0
            if not dev.idle():
                break
            events.append(sink.instructions)
            say('fep: a scripted event at %d instructions' % sink.instructions)
        stop = 'nothing left to run, %d goals waiting' % m.nsusp
    except pimm.Unimplemented as e:
        stop = 'refused: %s' % e
    except pimm.Fail as e:
        stop = 'Fail %s' % e
    except fepm.FepError as e:
        stop = 'FepError: %s' % e
    except RuntimeError as e:
        # R7G stage 5: the heap past its limit, or a collection that left
        # no room under it (pimm.py alloc, pimm_gc.py), the machine's end
        stop = 'RuntimeError: %s' % e
    return ops, events, stop, dev


def record(m, loaded, kind, lines, out, before, gaps, limit=0):
    """Play the lines on m and write the window's files to out: the
    reference's trace, the script and want.json (heap.hex apart).
    limit: the heap limit (R7G stage 5, pimm.Machine.heap_limit), 0 none."""
    os.makedirs(out, exist_ok=True)
    m.heap_limit = limit
    m.gc_paths = None
    tape0 = len(m.scsi_tape)
    log0 = len(m.fep.log) if m.fep is not None else 0
    stats = dict(splices=0, onto_nonempty=0)
    with open(os.path.join(out, 'trace'), 'w', buffering=1 << 22) as f:
        sink = Sink(f)
        ops, events, stop, dev = play(m, loaded, kind, lines, sink, stats)
    s = driver.Script()
    s.ops = ops
    s.write(os.path.join(out, 'script.hex'), m.scsi_tape[tape0:])
    want = dict(kind=kind, typed=lines, lines=sink.lines, instructions=sink.instructions,
                from_instruction=before, to_instruction=before + sink.instructions,
                operations=len(ops), tape=len(m.scsi_tape) - tape0, events=events,
                console=cons.console(sink.kept), stop=stop, heap_gaps=gaps,
                fep_messages=len(dev.messages), held=dev.held,
                window=[t for _d, t in dev.log[log0:]], heap_limit=limit,
                gc_count=getattr(m, 'gc_count', 0), gc_paths=m.gc_paths, **stats)
    with open(os.path.join(out, 'want.json'), 'w') as f:
        json.dump(want, f, indent=1, default=str)
    say('made: %r' % (want,))
    return want


def make(argv):
    pkl, out = argv[2], argv[3]
    lines = typed(argv)
    os.makedirs(out, exist_ok=True)
    m, loaded, info, kind = load(pkl)
    m.ahead = '--ahead' in argv
    gaps = write_heap(m, os.path.join(out, 'heap.hex'))
    before = info.get('prompt', {}).get('instructions', 0)
    limit = int(argv[argv.index('--heap-limit') + 1]) if '--heap-limit' in argv else 0
    record(m, loaded, kind, lines, out, before, gaps, limit)
    return 0


def apps(argv):
    """apps PKL DIR [NAME ...]: the prompt checkpoint loaded once, its
    heap written once (DIR/heap.hex), then each command of APPS (or
    those named) played from it in a process of its own (fork), its
    files in DIR/NAME/checkpoint/ with heap.hex linked."""
    pkl, out = argv[2], argv[3]
    names = argv[4:] or list(APPS)
    for n in names:
        if n not in APPS:
            raise SystemExit('lockstep_shell: no command %r in APPS' % n)
    os.makedirs(out, exist_ok=True)
    m, loaded, info, kind = load(pkl)
    if kind != 'prompt':
        raise SystemExit('lockstep_shell: apps runs from a prompt checkpoint')
    m.ahead = False
    gaps = write_heap(m, os.path.join(out, 'heap.hex'))
    before = info['prompt']['instructions']
    bad = 0
    for n in names:
        d = os.path.join(out, n, 'checkpoint')
        pid = os.fork()
        if pid == 0:
            try:
                for fname, path in APP_FILES.get(n, {}).items():
                    with open(path, 'rb') as f:
                        longrun.add_home_file(fname, f.read())
                record(m, loaded, kind, list(APPS[n][0]), d, before, gaps, LIMITS.get(n, 0))
                os.symlink(os.path.join('..', '..', 'heap.hex'), os.path.join(d, 'heap.hex'))
            finally:
                os._exit(0 if os.path.exists(os.path.join(d, 'heap.hex')) else 1)
        _p, st = os.waitpid(pid, 0)
        bad += st != 0
    return 1 if bad else 0


def compare(argv):
    d = argv[2]
    with open(os.path.join(d, 'want.json')) as f:
        want = json.load(f)
    name = 'pimm lockstep shell (%s, %s)' % (want['kind'], ' / '.join(want['typed']) or 'nothing typed')
    got = sys.stdin
    first = got.readline()
    while first.startswith('Warning: file'):
        first = got.readline()
    n = ins = 0
    recent = []
    with open(os.path.join(d, 'trace')) as f:
        for w in f:
            g = first if n == 0 else got.readline()
            if g != w:
                print('%s: FAIL at line %d of the trace, instruction %d after the checkpoint'
                      % (name, n, ins))
                print('  reference: %s' % w.rstrip('\n'))
                print('  bluespec:  %s' % (g.rstrip('\n') or '(end of trace)'))
                for prev in recent:
                    print('  after:     %s' % prev)
                return 1
            if w[0] == 'I':
                ins += 1
            recent = (recent + [w.rstrip('\n')])[-6:]
            n += 1
    extra = got.readline() if n else first
    ended = extra.strip()
    if extra and not (ended == 'E unimp' and want['stop'].startswith('refused')
                      and not got.readline()) \
            and not (ended.startswith('E error: ') and want['stop'].startswith(
                'RuntimeError: ' + ended[len('E error: '):]) and not got.readline()):
        # (2026-11-25) a run the reference ends refusing (Unimplemented,
        # no trace line) passes only if the core ends there refusing
        # too, its one last line `E unimp`; R7G stage 5: one the
        # reference ends at the heap limit (RuntimeError) only if the
        # core ends there with the same words, `E error: heap full: past
        # the heap limit` or `E error: gc: memory shortage`
        print('%s: FAIL, the Bluespec trace goes on: %s' % (name, extra.strip()))
        return 1
    if n != want['lines'] or ins != want['instructions']:
        print('%s: FAIL, %d lines, %d instructions; the reference made %d, %d'
              % (name, n, ins, want['lines'], want['instructions']))
        return 1
    limit = want.get('heap_limit', 0)
    key = (want['kind'], tuple(want['typed'])) + ((limit,) if limit else ())
    pin = PINNED.get(key)
    if pin is not None and pin != (n, ins):
        print('%s: FAIL, %d lines, %d instructions, pinned %r' % (name, n, ins, pin))
        return 1
    free = PINNED.get(key[:2]) if limit and not want['stop'].startswith('RuntimeError') else None
    asked = list(want['typed']).count('gc')       # the shell's gc: a collection either way
    if free is not None and (free[1] != ins or free[0] - asked + want.get('gc_count', 0) != n):
        # R7G stage 5: a run with a heap limit is the run without one,
        # instruction for instruction, with one K line a collection
        print('%s: FAIL, %d lines, %d instructions with the limit %d; without it %r, and %d '
              'collections' % (name, n, ins, limit, free, want.get('gc_count', 0)))
        return 1
    app = [k for k, (t, _w) in APPS.items() if tuple(t) == tuple(want['typed'])
           and LIMITS.get(k, 0) == limit]
    if want['kind'] == 'prompt' and app and APPS[app[0]][1] is not None \
            and want.get('window') != list(APPS[app[0]][1]):
        print('%s: FAIL, the window %r; APPS %r has %r'
              % (name, want.get('window'), app[0], APPS[app[0]][1]))
        return 1
    if app and app[0] in GC_PATHS:
        paths = want.get('gc_paths') or {}
        missed = [k for k in GC_PATHS[app[0]] if not paths.get(k)]
        if missed:
            print('%s: FAIL, the collector did not take %r (its paths %r)' % (name, missed, paths))
            return 1
    print('%s: PASS (instructions %d to %d of go(), %d trace lines identical to the reference '
          'model; console %r; window %r; %s; %.0f s to the compare%s)'
          % (name, want['from_instruction'], want['to_instruction'], n, want['console'],
             want.get('window'), want['stop'], time.time() - T0, '' if pin else '; NOT PINNED'))
    return 0


def splices(argv):
    m, loaded, info, kind = load(argv[2])
    stats = dict(splices=0, onto_nonempty=0)

    class Count(Sink):
        def append(self, line):
            if line[0] == 'I':
                self.instructions += 1
    ops, events, stop, dev = play(m, loaded, kind, typed(argv), Count(None), stats)
    print(kind, stats, stop)
    return 0


# The RESTORE injections on the commands past the shell (bsv/README.md,
# "Which RESTOREs the commands check"): (APPS name, RESTORE number) ->
# the trace line the compare fails at with that RESTORE dropped, or
# None for a PASS (not caught; compile_exit's 3 is the control the
# clock's phase predicts, R7L checkpoint 2026-11-25).  run_pimm_apps.sh with INJECT=1 runs them
DROPPED = {
    ('echo_new_atom', 1): 27640, ('echo_new_atom', 2): None, ('echo_new_atom', 3): None,
    ('compile_exit', 1): None, ('compile_exit', 2): 902215, ('compile_exit', 3): None,
    ('compile_missing', 2): 1568167, ('compile_missing', 3): 1568167,
    # the waiting command's fields, 2026-11-25 (bsv/README.md)
    # (the one waiting: unit 7, lun 1, a 5-byte cdb, dir 2, 16384
    # bytes); every one caught, measured 2026-11-25
    ('pwd', 16): 1, ('pwd', 17): 1, ('pwd', 18): 1, ('pwd', 19): 1,
    ('pwd', 20): 1, ('pwd', 21): 1, ('pwd', 22): 12, ('pwd', 23): 4,
    ('pwd', 24): 4101, ('pwd', 25): 4102, ('pwd', 26): 4103,
    # R7G stage 5: the heap limit; without it the core makes no
    # collection where the reference's first K line is
    ('ts_limit', 5): 4107,
}


def drop(argv):
    """drop WHICH SRC DST: SRC's first RESTORE of register WHICH (the
    script word 10WW...) replaced by a silent SLOT 15 of the same
    length, so the tape's offset holds"""
    which, src, dst = int(argv[2]), argv[3], argv[4]
    with open(src) as f:
        lines = f.read().split('\n')
    hit = [i for i, w in enumerate(lines) if w.startswith('10%02x' % which)]
    if not hit:
        print('drop: no RESTORE %d in %s' % (which, src))
        return 1
    lines[hit[0]] = '0c0f000000000000'
    with open(dst, 'w') as f:
        f.write('\n'.join(lines))
    return 0


def dropped(argv):
    """dropped NAME WHICH: the start of what the compare must print"""
    want = DROPPED[(argv[2], int(argv[3]))]
    print('PASS' if want is None else 'FAIL at line %d of the trace' % want)
    return 0


def drops(argv):
    """drops [NAME ...]: the pairs of DROPPED, 'NAME WHICH' a line"""
    for (name, which) in DROPPED:
        if len(argv) <= 2 or name in argv[2:]:
            print(name, which)
    return 0


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'make':
        sys.exit(make(sys.argv))
    if cmd == 'compare':
        sys.exit(compare(sys.argv))
    if cmd == 'splices':
        sys.exit(splices(sys.argv))
    if cmd == 'apps':
        sys.exit(apps(sys.argv))
    if cmd in ('drop', 'dropped', 'drops'):
        sys.exit(globals()[cmd](sys.argv))
    print(__doc__)
    sys.exit(2)
