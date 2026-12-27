#!/usr/bin/env python3
"""FLIB v1.0, the KL1 utility library of TR-529 (ICOT/INRIA, 1989),
RECONSTRUCTED-FROM-MANUAL (gaps row RCN-flib).  OURS code: the manual gives
no source but its two examples (section 9).  The KL1 is ref/flib/src/, the
page ref/flib/README.md.

    python3 -I ref/flib/flib.py build [PDSSROOT]
        the seven modules compiled by PDSS's own compiler
    python3 -I ref/flib/flib.py goal 'list:reverse([1,2,3],R)' R ...
        one goal on PDSS, the value of the variables named
    python3 -I ref/flib/flib.py pimos SNAP 'GOAL' VAR ...
        the same on PIMOS 3.6 (ref/native; SNAP: export_image.py's output)

PDSSROOT is ref/pdss/build-native (ref/pdss/modern.sh native), or
$FLIB_PDSS.  A goal runs in a generated module, flib_case, whose clause
case(N) calls it and hands {N, Vars} to a printer once every part has a
value: ICOT's own window or standard-output device writes it, not FLIB's
p_console.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
MODULES = ('fel', 'list', 'matrix', 'par', 'string', 'util', 'vect')
PDSS = os.environ.get('FLIB_PDSS') or os.path.join(HERE, '..', 'pdss', 'build-native')

OUT = {
    'pdss': 'out(S) :- true | window:create(W, "flib"), print(S, W).\n'
            'print(S, W) :- true | W = [show, print_length(100000), print_depth(1000)|W1], lines(S, W1).\n',
    'pimos': 'out(S) :- true | shoen:raise(pimos_tag#shell, get_std_out, W), print(S, W).\n'
             'print(S, W) :- true | operator:empty_pool(P),\n'
             '    W = [change_op_pool(P), print_length(100000), print_depth(1000),\n'
             '         print_string_length(100000), print_atom_length(1000)|W1], lines(S, W1).\n',
}
HARNESS = '''
lines([X|S], W) :- true | W = [puttq(X), nl, flush(_)|W1], lines(S, W1).
lines([], W) :- true | W = [].
ready(X, S) :- true | known(X, D), send(D, X, S).
send(done, X, S) :- true | S = [X].
known([X|L], D) :- true | known(X, D1), known(L, D2), both(D1, D2, D).
known(X, D) :- vector(X, N) | knownv(0, N, X, D).
otherwise.
known(X, D) :- wait(X) | D = done.
knownv(I, N, X, D) :- I < N, vector_element(X, I, E) |
    known(E, D1), I1 := I + 1, knownv(I1, N, X, D2), both(D1, D2, D).
knownv(N, N, _, D) :- true | D = done.
both(done, done, D) :- true | D = done.
'''


def cases_module(cases, host, extra=''):
    """[(goal text, value text)] -> the KL1 module flib_case: go/0 runs
    every case, each printed as flib_result(N, Value) when it is known"""
    out = [':- module flib_case.\n:- public go/0%s.\n' % ''.join(', ' + p for p in re.findall(r'^%% public (\S+)', extra, re.M))]
    n = len(cases)
    out.append('go :- true | merge(M, S), out(S), all(0, M).\n')
    out.append('all(N, M) :- N < %d | M = {M1,M2}, case(N, M1), N1 := N + 1, all(N1, M2).\n' % n)
    out.append('all(%d, M) :- true | M = [].\n' % n)
    for i, (goal, value) in enumerate(cases):
        out.append('case(%d, Flib_S) :- true | %s, ready(flib_result(%d,%s), Flib_S).\n' % (i, goal, i, value))
    return ''.join(out) + OUT[host] + HARNESS + extra


# a line of its own, but for the prompt of PDSS or of PIMOS's listener: a deadlock report names goals with the same term in them
RESULT = re.compile(r'^(?:\| \?- |\[\d+\] )?flib_result\((\d+),(.*)\)\s*$')


def results(text):
    """{N: value text} of what a run printed"""
    out = {}
    for ln in text.replace('\r', '').split('\n'):
        m = RESULT.search(ln)
        if m:
            out[int(m.group(1))] = m.group(2).replace(' ', '') if '"' not in m.group(2) else m.group(2)
    return out


def built(root=PDSS):
    """the library compiled in ROOT/flib, made when a source is newer"""
    root = os.path.abspath(root)
    srcs = [os.path.join(SRC, f) for f in os.listdir(SRC)]
    savs = [os.path.join(root, 'flib', m + '.sav') for m in MODULES]
    if all(map(os.path.exists, savs)) and min(map(os.path.getmtime, savs)) > max(map(os.path.getmtime, srcs)):
        return root
    p = subprocess.run(['sh', os.path.join(HERE, 'build.sh'), root], capture_output=True, text=True)
    if not p.stdout.rstrip().endswith('flib: 7 of 7 modules saved'):
        raise SystemExit('flib: build failed\n' + p.stdout)
    return root


def run_pdss(modules, goals, root=PDSS, timeout=25):
    """{file name: KL1 text} compiled beside the library, GOALS typed at
    PDSS's command interpreter -> its transcript"""
    root = built(root)
    w = os.path.join(root, 'flib')
    lines = ["load('../flib/%s.sav')." % m for m in MODULES]
    for name, text in modules.items():
        with open(os.path.join(w, name + '.kl1'), 'w') as f:
            f.write(text)
        lines.append("compile('../flib/%s')." % name)
    lines += goals + ['halt.']
    env = dict(os.environ, HOME=os.path.join(w, 'home'))
    try:
        p = subprocess.run(['./pdss', '-h4000000'], input=('\n'.join(lines) + '\n').encode(), stderr=subprocess.STDOUT,
                           cwd=os.path.join(root, 'emulator'), stdout=subprocess.PIPE, env=env, timeout=timeout)
        return p.stdout.decode('latin-1')
    except subprocess.TimeoutExpired as e:
        return (e.stdout or b'').decode('latin-1') + '\nflib.py: stopped after %d s\n' % timeout


def pdss_cases(cases, extra='', name='flib_case'):
    text = run_pdss({name: cases_module(cases, 'pdss', extra)}, ['flib_case:go.'])
    return results(text), text


def run_pimos(snap, modules, goals, budget=2000000000):
    """the same on PIMOS 3.6: the library with mpsi_fel and MODULES compiled
    by ICOT's compiler into package work, GOALS typed at its listener, the
    machine ref/native's pimnative -> its window"""
    ref = os.path.join(HERE, '..')
    sys.path[:0] = [os.path.join(ref, 'pimm'), os.path.join(ref, 'native')]
    import fep_bridge
    import longrun_ipl
    import oracle_suite
    names = []
    for m in MODULES:
        with open(os.path.join(SRC, 'mpsi_fel.kl1' if m == 'fel' else m + '.kl1'), 'rb') as f:
            longrun_ipl.add_home_file(m + '.kl1', f.read())
        names.append(m)
    for name, text in modules.items():
        longrun_ipl.add_home_file(name + '.kl1', text.encode('latin-1'))
        names.append(name)
    oracle_suite.PROGRAMS['flib'] = dict(name='flib', budget=budget)
    oracle_suite.served = lambda p, inject=None: []
    oracle_suite.typed = lambda p: (['compile', '!package work'] + names
                                    + ['!exit', 'listener', 'default_package(work).'] + goals)
    r = fep_bridge.run_one(snap, 'flib')
    return r['window'] + '\nflib.py: %s, %d instructions, %.1f s\n' % (r['stop'], r['instructions'], r['wall'])


def main(argv):
    if argv[:1] == ['build']:
        print('built in', os.path.join(built(*argv[1:2]), 'flib'))
        return 0
    if argv[:1] == ['goal'] and argv[2:]:
        got, text = pdss_cases([(argv[1], '{%s}' % ','.join(argv[2:]))])
        print(got.get(0) or text[-1500:])
        return 0 if got else 1
    if argv[:1] == ['pimos'] and argv[3:]:
        text = run_pimos(argv[1], {'flib_case': cases_module([(argv[2], '{%s}' % ','.join(argv[3:]))], 'pimos')},
                         ['flib_case:go.'])
        got = results(text)
        print(got.get(0) or text[-3000:])
        return 0 if got else 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
