#!/usr/bin/env python3
"""Is docs/tutorial.md still true?  (OURS)

    python3 tools/tutorial_check.py            every session (1 min 45 s on 4 cores)
    python3 tools/tutorial_check.py --quick    those that need no checkpoint
                                               (in quick_checks.sh, 6 s)
    python3 tools/tutorial_check.py [--quick] [--inject NAME] [SESSION ...]

For each session: its command is run as the page prints it, the key lines the
page quotes are looked for in its output, in order, and the pictures it draws
are compared with those in docs/simpos/screens, byte for byte.  A session
whose checkpoint is not there is SKIPped and said so; --quick skips by design.

The page itself is checked too (`page`): every command in it that runs
something is one of COMMANDS below, and the reverse; every key line is on the
page; every local link and picture is there.

--inject NAME plants a fault, to show the check sees it.  OBSERVED
2026-12-27, each the only failure:
  bug      session 2's fix typed as X-X, not X*X: `2` FAIL at 'U = 14;'
  kl1      session 3's supplied file already corrected: `3` FAIL at ' S = 14'
  page     a key line of session 8 changed on the page: `page` FAIL
  screen   one byte of session 7's picture changed: `7-euodhilos` FAIL
"""
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)
PAGE = os.path.join(PIM, 'docs', 'tutorial.md')
SCREENS = os.path.join(PIM, 'docs', 'simpos', 'screens')
CK = os.path.expanduser(os.environ.get('PIM_CHECKPOINTS', '~/pim-checkpoints'))
SLIM = os.environ.get('M5_CACHE') or os.path.join(CK, 'slim.pkl')
SNAP = os.path.join(CK, 'SNAP')

# session: (what it needs, the command as on the page, the key lines quoted on
# the page, {picture the command draws: the committed one})
SESSIONS = {
    '1': (None, 'python3 psi/tutorial.py --me',
          ['Registering hypocycloid_drawer ...', 'Registered hypocycloid_drawer.',
           'Compiling hypocycloid_drawer ...', 'Compiled hypocycloid_drawer.'], {}),
    '1-screens': (None, 'python3 psi/tutorial.py --png {out}', [],
                  {n: n for n in ('tutorial_t5_moved.png', 'tutorial_compile_hypocycloid_drawer.png',
                                  'tutorial_pmacs_typed_trigonometric_function.png')}),
    '2': (None, 'python3 tools/tutorial_play.py docs/tutorial/session2.script',
          [':- trace.', ':- :total(#squares,1,T).', '(1)1 CALL> :total(#squares,1,A) ? step',
           '(2)2 CALL> :total(#squares,0,A) ? step', '(2)2 EXIT> :total(#squares,0,0) ? step',
           '(3)2 CALL> :square(#squares,1,A) ? step', '(3)2 EXIT> :square(#squares,1,2) ? step',
           '(1)1 EXIT> :total(#squares,1,2) ? step', 'S = 12', 'U = 14;'], {}),
    '3': ('slim', 'python3 ref/native/demo.py none --shell --n 4 --heap 8000000 --file docs/tutorial/squares.kl1',
          ['Compile Succeeded : squares', ' S = 14', 'squares: numbers(2,3,C)', 'C =[2|G]', 'H := 2+ 1',
           'numbers(H,3,G)?', 'squares: numbers(3,3,G)', 'G =[]?'], {}),
    '3-fixed': ('slim', None, ['S = 30', 'R =[0,1,2,3]', '?? Interruption (', '*** Deadlock detected during GC.',
                               'Goal> squares: sum(B,5,C)'], {}),
    '4': ('slim', 'python3 ref/native/demo.py none --n 4 --heap 10000000 --goals nq13', ['answer 73712'], {}),
    '4-paragraph': ('slim', 'python3 psi/paragraph.py live node 4 --shots {out}/pg', [], {}),
    '4-replay': (None, 'python3 psi/paragraph.py replay node', [], {}),
    '5': ('slim', 'python3 ref/psinative/both.py drive --n 4 --heap 8000000',
          ['[2] sample1:sieve([1,2,3],E,O).', 'E =[2]', 'O =[1,3]', '[3] sample1:sieve([1,2,3],E,O).',
           'E =[1,3]', 'O =[2]', 'both drive: PASS'], {}),
    '6': ('snap', 'python3 ref/psinative/mendels_both.py {snap} execute --png {out}/mendels.png',
          ["execute: 324 exchanges, identical to the tape's"], {'mendels.png': 'mendels_sim_run.png'}),
    '7-euodhilos': (None, 'python3 psi/euod.py run --png {out}', [],
                    {'euod_25_apply_rule.png': 'euod_25_apply_rule.png'}),
    '7-helic2': (None, 'python3 psi/helic2.py replay psi/app_tapes/helic2.json --shots {out}/helic2', [],
                 {'helic2_4_model.png': 'helic2_1_models.png', 'helic2_6_tree.png': 'helic2_3_tree.png',
                  'helic2_8_statute.png': 'helic2_4_statute.png'}),
    '7-mgtp': ('slim', 'python3 ref/native/demo.py none --n 6 --heap 8000000 --goals mgtp', ['answer unsat'], {}),
    '7-gog': (None, 'python3 psi/gog_kl1.py replay psi/gog_kl1_tapes/score.json --shots {out}/gog', [],
              {'gog_6_pass2.png': 'gog_kl1_6_score.png'}),
    '8-mail': (None, 'python3 psi/tcpip_demos.py mail --png {out}',
               ['New mail from hiroyuki@icpsi123', '1  hiroyuki@icpsi123  the demo', 'Can we show talk'], {}),
    '8-print': (None, 'SIMPOS_PRINTER={out} python3 psi/euod.py run --route print', [], {'printer.1.p1.png': None}),
}
# on the page, not run here, and why
NOT_RUN = {
    'python3 ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl ~/pim-checkpoints/SNAP': 'makes SNAP, 55 s',
    'python3 tools/tutorial_check.py': 'this', 'python3 tools/tutorial_check.py --quick': 'this',
    'ref/psinative/simpos.sh': 'a window (psi/test_live.py)',
    'cargo build --release --manifest-path ref/native/Cargo.toml': 'set-up',
    'cargo build --release --manifest-path ref/psinative/Cargo.toml': 'set-up',
}


def as_printed(cmd):
    """the command as the page prints it: its own places for the output"""
    return cmd.replace('{snap}', '~/pim-checkpoints/SNAP').replace('{out}', '/tmp')


def page_faults(text):
    """what is wrong with the page itself"""
    bad = []
    said = {re.sub(r'\s+#.*', '', m).strip() for m in
            re.findall(r'^    ((?:\w+=\S+ )?(?:python3|cargo|ref/)\S* .*|ref/psinative/simpos\.sh)$', text, re.M)}
    known = {as_printed(s[1]) for s in SESSIONS.values() if s[1]} | set(NOT_RUN)
    unprinted = {as_printed(SESSIONS['1-screens'][1])}
    inline = set(re.findall(r'`(python3 [^`]*)`', text))
    bad += ['a command not checked: %s' % c for c in sorted(said - known)]
    bad += ['not on the page: %s' % c for c in sorted(known - said - unprinted - inline)]
    for name, (_need, _cmd, keys, shots) in SESSIONS.items():
        bad += ['session %s: not on the page: %r' % (name, k) for k in keys if k.strip() not in text]
    for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
        if not re.match(r'https?:', target) and not os.path.exists(os.path.join(PIM, 'docs', target)):
            bad.append('no such file: %s' % target)
    heads = {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in re.findall(r'^#+ (.*)$', text, re.M)}
    bad += ['no such heading: #%s' % a for a in re.findall(r'\]\(#([^)]*)\)', text) if a not in heads]
    return bad


def kl1(name, out, inject):
    """sessions 3 and 3-fixed, typed at the shell as shell_check.py types"""
    sys.path.insert(0, os.path.join(PIM, 'ref', 'native'))
    import shell_check as S
    with open(os.path.join(PIM, 'docs/tutorial/squares.kl1')) as f:
        src = f.read()
    fixed = src.replace('numbers(N,N,L) :- true  | L=[].', 'numbers(N,N,L) :- true  | L=[N].')
    if fixed == src:
        return 'squares.kl1 has no bug one to correct'
    path = os.path.join(out, 'squares.kl1')
    with open(path, 'w') as f:
        f.write(fixed if name == '3-fixed' or inject == 'kl1' else src)
    start = ['<wait Shell>> 60>']
    if name == '3':
        with open(os.path.join(PIM, 'docs/tutorial/session3.txt')) as f:
            script = start + f.read().split('\n')[:-1]
    else:
        script = start + ['compile', '!package work', 'squares', '!exit', 'listener', '<wait [1] 60>',
                          'default_package(work).', '<wait [2] 30>', 'squares:total(4,S).', '<wait [3] 30>',
                          'squares:spread(1000000,R).', '<wait [4] 60>', 'squares:stuck(U).', '<sleep 1>', '<^C>',
                          '<wait Interruption 30>', 'g', '<wait Exception 30>', '', '<wait [5] 30>', 'exit.', 'quit']
    S.CASES[name] = (script, [k for k in SESSIONS[name][2]])
    S.CASE_ARGS[name] = ['--heap', '8000000']
    ok, line = S.drive1(name, 4, out, False, path, os.path.join(out, 'home'))
    return None if ok else line


def session(name, inject):
    """-> (name, None or what is wrong, seconds)"""
    _need, cmd, keys, shots = SESSIONS[name]
    out = tempfile.mkdtemp(prefix='tutorial_%s_' % name)
    t0 = time.time()
    try:
        if name in ('3', '3-fixed'):
            return name, kl1(name, out, inject), time.time() - t0
        cmd = cmd.replace('{out}', out).replace('{snap}', SNAP)
        if name == '2' and inject == 'bug':
            with open(os.path.join(PIM, 'docs/tutorial/session2.script')) as f:
                bad = f.read().replace('type *X;', 'type -X;')
            with open(os.path.join(out, 's'), 'w') as f:
                f.write(bad)
            cmd = cmd.replace('docs/tutorial/session2.script', os.path.join(out, 's'))
        env = dict(os.environ, M5_CACHE=SLIM)
        if glob.glob(os.path.join(PIM, 'ref/psinative/target/release/libpsinative.*')):
            env.setdefault('PSI_ENGINE', 'native')
        try:
            p = subprocess.run(cmd, shell=True, cwd=PIM, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=300)
        except subprocess.TimeoutExpired:
            return name, 'not done in 300 s', time.time() - t0
        text = re.sub(r'(?m)^ *\|', '', p.stdout.decode('utf-8', 'replace'))      # both.py's margin
        bad = ['exit status %d' % p.returncode] if p.returncode else []
        at = 0
        for k in keys:
            i = text.find(k, at)
            if i < 0:
                bad.append('no %r%s' % (k, ' in its place' if k in text else ''))
                break
            at = i + len(k)
        for got, want in shots.items():
            got = os.path.join(out, got)
            if not os.path.exists(got):
                bad.append('no picture %s' % os.path.basename(got))
            elif want:
                with open(got, 'rb') as f, open(os.path.join(SCREENS, want), 'rb') as g:
                    a, b = f.read(), g.read()
                if inject == 'screen' and name == '7-euodhilos':
                    a = a[:-20] + bytes([a[-20] ^ 1]) + a[-19:]
                if a != b:
                    bad.append('the picture is not %s' % want)
        return name, '; '.join(bad) or None, time.time() - t0
    finally:
        shutil.rmtree(out, ignore_errors=True)


def main(argv):
    quick = '--quick' in argv
    inject = argv[argv.index('--inject') + 1] if '--inject' in argv else None
    names = [a for i, a in enumerate(argv) if not a.startswith('--') and argv[i - 1:i] != ['--inject']]
    if inject not in (None, 'bug', 'kl1', 'page', 'screen') or set(names) - set(SESSIONS) - {'page'}:
        print(__doc__)
        return 2
    t0 = time.time()
    fails = 0

    def tell(name, why, secs):
        print('%-12s %s' % (name, 'PASS (%.0f s)' % secs if why is None else 'FAIL: %s' % why), flush=True)
        return why is not None
    if not names or 'page' in names:
        with open(PAGE, encoding='utf-8') as f:
            text = f.read()
        if inject == 'page':
            text = text.replace('New mail from', 'No mail from')
        fails += tell('page', '; '.join(page_faults(text)) or None, 0)
    have = {None: True, 'slim': os.path.exists(SLIM), 'snap': os.path.isdir(SNAP)}
    run = []
    for n in names or SESSIONS:
        if n == 'page':
            continue
        need = SESSIONS[n][0]
        if quick and need:
            continue
        if not have[need]:
            print('%-12s SKIP: %s is not there' % (n, SLIM if need == 'slim' else SNAP))
            continue
        run.append(n)
    # PIMOS sessions one at a time (each takes 4 threads and some GB)
    pim = [n for n in run if SESSIONS[n][0]]
    psi = [n for n in run if not SESSIONS[n][0]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as ex:
        for r in ex.map(lambda n: session(n, inject), psi):
            fails += tell(*r)
    for n in pim:
        fails += tell(*session(n, inject))
    print('tutorial_check: %s (%d sessions%s, %.0f s)' % (
        'PASS' if not fails else 'FAIL, %d' % fails, len(run), ', the quick ones' if quick else '', time.time() - t0))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
