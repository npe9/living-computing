#!/usr/bin/env python3
"""shell_check.py: rows 3, 4, 23, 45, 8 and 22 of docs/native_full_support.md, checked
at PIMOS's console (demo.py --shell) on ref/native.

Usage (from pim/):
    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/shell_check.py \
        [--n N] [--case NAME ...] [--out DIR]

Each case is one demo.py --shell session, driven as a person at the
console would drive it: a line typed, '<^C>' the attention key (SIGINT
to the session's process group, as a terminal sends it), '<sleep S>' a
pause, '<wait TEXT S>' a wait (at most S seconds) until TEXT shows in
the session's output.  The checks are TEXTs that must appear in the
output in order; a check '!TEXT' means TEXT must not show between the
checks either side of it.  '<kill-stopped>' types `kill N`, N the job
`status` last listed as stopped.  --out DIR keeps each session's script, output and
stderr (DIR/script_NAME.txt, out_NAME.txt, err_NAME.txt).  Prints one
line per case and exits non-zero if any failed.

Cases:
  lis   at the Listener: X := 1/0 and X := a+1 report Exception>
        (row 4), where:bad_node(P) reports the @node(99) throw (row 4),
        where:loop. is stopped by Control-C, ' ?? Interruption' asks,
        `a` aborts it and the Listener answers again (row 3); then the
        Listener-pool deadlock where:w(X). is found by Control-C and `g`
        (the interrupter's batch GC, row 3/15).
  undef at the Listener, umtest.kl1 compiled with `!link_error warning`:
        a call to a module that does not exist reports `Undefined
        module>`, one to a predicate the module lacks `Undefined
        predicate>` (row 23, e-listener.tex 6433-6450), a merger input
        bound to an atom `Illegal merger input>` (row 45); then each
        inside a shoen of the program's own (umsh:t/2) comes on its
        report stream as exception(undefined_module | undefined_predicate
        | illegal_merger_input, Info) and the shoen goes on to
        terminated.
  shell at Shell>>: exception(5) reports "Integer zero division
        occurred !!" and aborts the job (row 4); work::where:lp runs as
        a job, Control-C stops it (moved to the background, stopped,
        e-shell.tex 320-322), `status` shows it, `kill N` ends it (a
        second `status` lists no stopped job), and the shell answers
        `cn` (row 3).
  prof  profiling (rows 8, 22), proftest.kl1 of
        docs/shell_probe_2026-12-23_rows8-22, --heap 4000000: at Shell>>
        prof:go of cnt(1000,_) (c/ 3 ranked first, 1001 reductions;
        1005 in all), gc2 (consumer/ 2 101 reductions, 1 suspension),
        fanat(7,2) (fan/ 1 255 on Node 2: a foster parent's type-0
        data), bw (a waiting built-in: unknown <= firm::D-Code) and
        junk(30000,_) (collections during the profile; mk/ 2 1950000),
        p3 (an ordinary shoen inside: c/ 3 at Depth 1);
        at the Listener shoen:profile/7 (p1: type-0 data before
        terminated, then profile rejected; p2: profiling_started, type 1,
        profiling_completed; p3: profile on an ordinary shoen rejected;
        p4: node 1 answers a profile, type 1 Node {1,0}; p5: a second
        profile while node 1 has not answered is rejected) and
        profile(proftest:cnt(1000,X)) (1005 reductions).

Injections, OBSERVED (2026-12-23, N = 4; each planted, the check run,
the patch reversed and the file compared with its copy):
  noattn  fep.py Fep.attention queues no {Id, 3} packet: lis FAIL at the
          first ' ?? Interruption' (and every check after it); shell
          FAIL at 'stopped work:: where: lp' and after.
  noslit  machine.rs interrupt_check never sets slit (a busy PE never
          yields): the same failures as noattn, in both cases.
  norot   machine.rs yield_goal never moves the goal to the tail of the
          ready queue: the same failures as noattn, in both cases.
  div     instr.rs b_divide's zero divisor back to a refusal: the run
          stops; lis FAIL from 'Exception> integer_zero_division' on,
          shell FAIL from 'Integer zero division occurred !!' on.
  node    pe.rs to_processor's bad node back to a refusal (no
          node_exception): the run stops at where:bad_node(P); lis FAIL
          from 'Cannot throw the goal to node "99"' on; shell PASS.
  (noattn, noslit, norot, div and node were run before the undef case
  was added.)
  undef   instr.rs external's undefined module/predicate back to a
          refusal: the run stops at um:a.; undef FAIL from 'Undefined
          module>' on; lis, shell PASS.
  merger  instr.rs illegal_merger_input back to a refusal: the run
          stops at um:d.; undef FAIL from 'Illegal merger input> bad' on
          (the two undefined reports pass); lis, shell PASS.

  (prof, 2026-12-23, 25 checks; each patched into the source file, cargo
  build, the case run, the file restored from a backup copy and compared,
  all 6 caught, the other cases not run:)
  noexec  instr.rs execute counts nothing: 11 FAIL, every count of a
          tail call (c/ 3 1001, cnt/ 2, consumer/ 2, gen/ 3, fan/ 1 255,
          the D-code line, p3's c/ 3 at Depth 1, mk/ drop/ junk/, p1's
          info).
  noflush pe.rs pe_terminate drops the home's type-0 data: 12 FAIL (the
          prof:go rankings but fan/ 1 on node 2, '1 suspensions', p1's
          info, p2's 'profiling_completed,info({0,0},0,0,').
  swap    prof.rs counts a dequeue as a suspension and back: 14 FAIL
          (every ranking line, '1 suspensions', p1's info, p4's and p5's
          node-1 infos).
  noask   pe.rs a foster parent ignores %ask_profile: p4 never gets
          profiling_completed (its Listener goal waits): 7 FAIL, from
          p4's node-1 info on.
  noflag  pe.rs receive_goal ignores the throw's profiling flag: 3 FAIL
          (fan/ 1 on node 2, p4's two node-1 infos).
  nogc    gc.rs leaves the profiling codes where they were: the run
          stops ('KeyError ... a memory cell never written') in the
          junk/2 profile: 15 FAIL, from mk/ 2 on.

--script FILE NAME drives one more session from a script file (same
syntax, no checks), writing out_NAME.txt and err_NAME.txt in --out:
docs/shell_probe_2026-12-23_rows3-4/run.sh uses it.
"""
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(os.path.dirname(HERE))
WHERE = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23', 'where.kl1')

UMTEST = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23_rows3-4', 'umtest.kl1')
PROFTEST = os.path.join(PIM, 'docs', 'shell_probe_2026-12-23_rows8-22', 'proftest.kl1')
CASE_FILE = {'undef': UMTEST, 'prof': PROFTEST}
# a heap limit low enough for junk/2 to make the PEs collect (prof)
CASE_ARGS = {'prof': ['--heap', '4000000']}

COMPILE_WHERE = ['compile', '!package work', 'klicshim', 'where', '!exit',
                 '<wait COMPILE> 300>']

CASES = {
    'lis': (COMPILE_WHERE + [
        'listener', '<wait [1] 120>',
        'default_package(work).', '<wait [2] 60>',
        # the Listener asks ' !! Exception (N msec)? ' after each
        # report: an empty line goes on (e-listener.tex 658-690)
        'X := 1 / 0.', '<wait Exception ( 60>', '', '<wait [3] 60>',
        'X = ok1.', '<wait ok1 60>',
        'X := a + 1.', '<wait Exception ( 60>', '', '<sleep 2>',
        'X = ok2.', '<wait ok2 60>',
        'where:bad_node(P).', '<wait node 60>', '<sleep 3>', '', '<sleep 2>',
        'X = ok3.', '<wait ok3 60>',
        'where:loop.', '<sleep 6>',
        '<^C>', '<wait Interruption 120>',
        'a', '<sleep 3>',
        'X = ok4.', '<wait ok4 120>',
        'where:w(X).', '<sleep 6>',
        '<^C>', '<wait Interruption 120>',
        # g: gc:go, then the goal goes on (interrupt.kl1 40-42); X is
        # the Listener's, so w(X) is no garbage and waits on: the key
        # again and `a` end it
        'g', '<sleep 8>',
        '<^C>', '<wait Interruption 120>',
        'a', '<sleep 3>',
        'X = ok5.', '<wait ok5 120>',
        'exit.', '<wait Shell>> 60>',
        'cn', '<wait Number 60>',
        'quit'],
        ['Exception> integer_zero_division',
         'Builtin> X := 1/ 0',
         'X = ok1',
         'Exception> illegal_input_at_arg1',
         'X = ok2',
         'Cannot throw the goal to node "99"',
         'X = ok3',
         '?? Interruption',
         'X = ok4',
         '?? Interruption',
         '?? Interruption',
         'X = ok5',
         'Number of node']),
    'shell': (['<wait Shell>> 120>',
               'exception(5)', '<wait aborted 120>',
               'cn', '<wait Number 60>'] + COMPILE_WHERE + [
        'work::where:lp', '<sleep 6>',
        '<^C>', '<wait Shell>> 60>', '<sleep 2>',
        'status', '<wait stopped 60>',
        # kill N first starts the job again, then aborts it (HELD,
        # comexe.kl1 74-78: startJob, then killJob); the restarted loop
        # holds PE 0 and the shell's goals behind it wait, as ref/native
        # has no priorities yet (row 9): the key once more lets them run
        '<kill-stopped>', '<sleep 5>',
        '<^C>', '<sleep 8>',
        'status', '<sleep 3>',
        'cn', '<wait Number 60>',
        'quit'],
        ['Integer zero division occurred !!',
         'divide(1,0,A)',
         'Job 1 was aborted',
         'Number of node',
         'Loaded',
         'stopped work:: where: lp',
         'was aborted',
         '!stopped',
         'Number of node']),
    'undef': (['compile', '!package work', '!link_error warning', 'umtest', '!exit',
               '<wait COMPILE> 300>',
               'listener', '<wait [1] 60>',
               'default_package(work).', '<wait [2] 60>',
               'print_depth(10).', 'print_length(60).',
               'um:a.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok1.', '<wait ok1 60>',
               'um:b.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok2.', '<wait ok2 60>',
               'um:d.', '<wait Exception ( 60>', '', '<sleep 2>',
               'X = ok3.', '<wait ok3 60>',
               'umsh:t(a, R).', '<wait statistics( 60>',
               'umsh:t(b, R).', '<wait statistics( 60>',
               'umsh:t(d, R).', '<wait statistics( 60>',
               'X = ok4.', '<wait ok4 60>',
               'exit.', '<wait Shell>> 60>', 'quit'],
              ['Undefined module> shtest_no_such_module: p/ 1',
               'Caller> um: a/ 0',
               'X = ok1',
               'Undefined predicate> um2: nope/ 2',
               'Caller> um: b/ 0',
               'X = ok2',
               'Illegal merger input> bad',
               'X = ok3',
               'exception(undefined_module,', 'terminated',
               'exception(undefined_predicate,', 'terminated',
               'exception(illegal_merger_input,', 'terminated',
               'X = ok4']),
    'prof': (['compile', '!package work', 'proftest', '!exit', '<wait COMPILE> 300>',
              # interval infinite: the data comes once, at the end (type 0)
              'prof:go(work::proftest:cnt(1000,_), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:gc2(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:fanat(7,2), infinite, all, call)', '<wait msec\nShell>> 120>',
              'prof:go(work::proftest:bw(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              # an ordinary shoen inside the profiled goal: Depth 1
              'prof:go(work::proftest:p3(_), infinite, all, call)', '<wait msec\nShell>> 120>',
              # collections during the profile (--heap): the codes move
              'prof:go(work::proftest:junk(30000,_), infinite, all, call)', '<wait msec\nShell>> 300>',
              'listener', '<wait [1] 60>',
              'default_package(work).', '<wait [2] 60>',
              'print_depth(10).', 'print_length(60).',
              'proftest:p1(R).', '<wait statistics( 60>',
              'proftest:p2(R).', '<wait statistics( 60>',
              'proftest:p3(R).', '<wait statistics( 60>',
              'proftest:p4(R).', '<wait statistics( 60>',
              'proftest:p5(R).', '<wait statistics( 60>',
              'profile(proftest:cnt(1000,X)).', '<wait X = 1000 60>',
              'exit.', '<wait Shell>> 60>', 'quit'],
             ['Ranking/Red/Susp/Node/Type/Depth',
              ':  1001  0  0  0  0  work:: proftest: c/ 3',
              ':     1  0  0  0  0  work:: proftest: cnt/ 2',
              '1005 reductions',
              ':  101  1  0  0  0  work:: proftest: consumer/ 2',
              ':  101  0  0  0  0  work:: proftest: gen/ 3',
              '1 suspensions',
              ':  255  0  2  0  0  work:: proftest: fan/ 1',
              ':   1  1  0  0  0  unknown <= firm::D-Code',
              ':  11  0  0  0  1  work:: proftest: c/ 3',
              ':  1950000  0  0  0  0  work:: proftest: mk/ 2',
              ':  1950000  0  0  0  0  work:: proftest: drop/ 1',
              ':    30001  0  0  0  0  work:: proftest: junk/ 2',
              'info({0,0},0,0,[{cnt/ 2,1,0},{c/ 3,1001,0}]),terminated,profiling_rejected',
              'started,profiling_started,info({0,0},1,0,', 'profiling_completed,info({0,0},0,0,',
              ',terminated,',
              'resource_added,profiling_rejected,started,terminated',
              'info({1,0},1,0,[{fw/ 2,1,0}', 'profiling_completed,info({1,0},0,0,[{fanw/ 2,',
              ',terminated,',
              'info({0,0},1,0,[{w4/ 2,1,0}]),profiling_rejected,info({1,0},1,0,',
              '1: proftest: cnt(1000,X)', '1005 reductions', 'X = 1000']),
}


def drive(name, n, out_dir, verbose, where=None):
    script, checks = CASES[name]
    out = os.path.join(out_dir, 'out_%s.txt' % name)
    err = os.path.join(out_dir, 'err_%s.txt' % name)
    with open(os.path.join(out_dir, 'script_%s.txt' % name), 'w') as f:
        f.write('\n'.join(script) + '\n')
    env = dict(os.environ)
    env.setdefault('M5_CACHE', os.path.expanduser('~/pim-checkpoints/slim.pkl'))
    cmd = [sys.executable, '-u', os.path.join(HERE, 'demo.py'), 'none', '--shell',
           '--n', str(n), '--file', where or CASE_FILE.get(name, WHERE)] + CASE_ARGS.get(name, [])
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=PIM, stdin=subprocess.PIPE, stdout=open(out, 'w'),
                         stderr=open(err, 'w'), start_new_session=True, text=True, env=env)
    pos = 0
    why = None
    try:
        for line in script:
            if line == '<^C>':
                os.killpg(p.pid, signal.SIGINT)
                continue
            if line == '<kill-stopped>':
                # `kill N`, N the job `status` last listed as stopped
                js = re.findall(r'(\d+) --> stopped', open(out).read())
                line = 'kill %s' % (js[-1] if js else '0')
            m = re.match(r'<sleep (\S+)>$', line)
            if m:
                time.sleep(float(m.group(1)))
                continue
            m = re.match(r'<wait (.+) (\S+)>$', line)
            if m:
                text, limit = m.group(1), float(m.group(2))
                end = time.time() + limit
                while True:
                    got = open(out).read()
                    i = got.find(text, pos)
                    if i >= 0:
                        pos = i + len(text)
                        break
                    if p.poll() is not None or time.time() > end:
                        why = 'no %r within %gs' % (text, limit)
                        break
                    time.sleep(0.5)
                if why:
                    break
                continue
            if verbose:
                sys.stderr.write('  %s> %s\n' % (name, line))
            p.stdin.write(line + '\n')
            p.stdin.flush()
        if why is None:
            p.stdin.close()
            p.stdin = None
            try:
                p.wait(timeout=120)
            except subprocess.TimeoutExpired:
                why = 'the session did not end after quit'
    except (BrokenPipeError, OSError) as e:
        why = 'the session ended early (%s)' % e
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
    text = open(out).read()
    k = 0
    missing = []
    for j, c in enumerate(checks):
        if c.startswith('!'):
            # not between the text before and the text after
            nxt = text.find(checks[j + 1], k) if j + 1 < len(checks) else len(text)
            if text.find(c[1:], k, nxt if nxt >= 0 else len(text)) >= 0:
                missing.append(c)
            continue
        i = text.find(c, k)
        if i < 0:
            missing.append(c)
        else:
            k = i + len(c)
    secs = time.time() - t0
    if why or missing:
        return False, '%s FAIL (%.0fs): %s%s' % (
            name, secs, why + '; ' if why else '',
            'missing in order: ' + ', '.join(repr(x) for x in missing) if missing else '')
    return True, '%s PASS (%.0fs, %d checks)' % (name, secs, len(checks))


def main(argv):
    n = 4
    names = []
    out_dir = None
    verbose = '-v' in argv
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--n':
            n = int(argv[i + 1]); i += 1
        elif a == '--case':
            names.append(argv[i + 1]); i += 1
        elif a == '--script':
            CASES[argv[i + 2]] = ([x for x in open(argv[i + 1]).read().split('\n') if x != '' or True][:-1], [])
            names.append(argv[i + 2]); i += 2
        elif a == '--where':
            os.environ['SHELL_CHECK_WHERE'] = argv[i + 1]; i += 1
        elif a == '--out':
            out_dir = argv[i + 1]; i += 1
        elif a == '-v':
            pass
        else:
            raise SystemExit(__doc__)
        i += 1
    names = names or list(CASES)
    if out_dir is None:
        out_dir = tempfile.mkdtemp(prefix='shell_check_')
    os.makedirs(out_dir, exist_ok=True)
    bad = 0
    for name in names:
        ok, line = drive(name, n, out_dir, verbose, os.environ.get('SHELL_CHECK_WHERE'))
        print(line, flush=True)
        bad += not ok
    print('shell_check: %d of %d cases pass (outputs in %s)' % (len(names) - bad, len(names), out_dir))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
