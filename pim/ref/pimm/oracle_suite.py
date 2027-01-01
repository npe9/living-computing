#!/usr/bin/env python3
"""B3 (docs/run_everything_plan.md section 4 item 1): the small-program
oracle runner for PIMOS.  Each program is served as a home file, compiled
by the held compiler at the shell, run at the Listener, and its output
compared with the program's own oracle.

    python3 -I ref/pimm/oracle_suite.py --list
        every program of every set: its source, its oracle, its port edits
    pypy3 -I ref/pimm/oracle_suite.py --run PROMPT.pkl DIR [--jobs N] [--budget N] [NAME ...]
        each program (default: every one of every set), from the shell's
        prompt, in a forked process of its own; the result in
        DIR/NAME.json; then --report DIR.  A NAME of the form NAME@INJ
        runs the port with the injection INJ (PORT_INJECTIONS) made
    python3 -I ref/pimm/oracle_suite.py --report [DIR]
        each program's outcome, from DIR or the committed results
    python3 -I ref/pimm/oracle_suite.py --summary DIR
        writes docs/oracle_suite_results.json (the pin) from a run
    python3 -I ref/pimm/oracle_suite.py --check
        IN run_tests.sh, no checkpoint, under a second: each held source
        and oracle by its sha256 in the archive, each port edit against
        the held line it changes, each pinned outcome re-derived from its
        pinned output against the held oracle and equal to EXPECTED, and
        the compare's injections (compare_injections) each caught
    python3 -I ref/pimm/oracle_suite.py --port NAME
        the port's text as served (header and all)

A DOCUMENTED LONG RUNNER (--run), NOT part of run_tests.sh: PROMPT.pkl is
the machine saved at the shell's prompt (lockstep_shell.py's header),
~1.1 GB, not in git.  Reference model only (pimm.py).  The route is R8's
(lockstep_shell._pkl1b): `compile`, `!package work`, the files, `!exit`,
`listener`, `default_package(work).`, then the program's goal.  The
runner adds, each OURS: R7G's collector with ifs_sweep's 50M-cell heap
limit and its FEP services (ifs_sweep.install_listing,
install_write_files), serve_written (a file the run wrote served back
for reading), `statistics.` typed before the goal (the Listener's own
reduction count, task_mon.kl1 display_statistics), an instruction
budget per program.  Measured 2026-12-04: the 21 in 74-76 s with PyPy at
4 jobs (11 s of it loading PROMPT.pkl); two runs identical on every
field but the wall time.

PROGRAM SETS.  A set is a list of programs; each program names where its
source and its oracle are held, how it is ported (if at all), what is
typed, and how its output is compared.  The first set (2026-12-04) is
KLIC_TEST: the 21 programs of KLIC 2.002's test/ that have a held
.out.cmp (owner, 2026-12-03, decision 8: port only those, as OURS ports
inside this runner).  client.kl1 and server.kl1 have no .out.cmp and are
not in the set (they are a socket pair; KLIC's own test/Makefile does not
run them either).  Since 2026-12-04 the PDSS V2.52.20 sets pdss_test (the
80 test/ programs, B3a) and pdss_sample (37 jobs of sample/, B3b) are in
SETS too: oracle_pdss.py defines them, their port rules, the OURS shim
oracle_pdss_shim.kl1, and their oracles (outcome_pdss below adds
MATCHES-PDSS and SUSPENDS); the console of a test/ program is the trace
of display_console kept by the Console sink.  Measured 2026-12-04: all
138 in 291 s with PyPy at 6 jobs.

THE KLIC PORTS (OURS).  KLIC 2.002 is ICOT Free Software
(klic-2.002/COPYRIGHT, NO WARRANTY); the held tarball
docs/nonlocal/klic-2.002.tgz is in git, and each source is read from it
at run time and never copied.  A port is the held text with the edits of
its program's `edits` (adapted(): ('after', N, TEXT), ('drop', A, B),
('sub', N, OLD, NEW)), each checked against the held line (--check), and
a header comment, made from the edits, that lists every change.  Every
port gets one edit, `:- public main/0.` after `:- module main.` (the
held compiler aborts a module with no public declaration, R8).  KLIC's
I/O and generic objects are not edited in the programs: the OURS module
file ref/pimm/oracle_klic_shim.kl1 (modules io, klicio, generic, mapped
from KLIC 2.002's own runtime/io.kl1 and termio.kl1; see its header) is
served as HOME>klicshim.kl1 and compiled into work first, so a program's
io:outstream/1 etc. reach it.  The edits beyond the public line are the
KLIC-only syntax the held compiler refuses, and are listed per program
in KLIC_TEST.  A program that reads its own source (iotest, parsetest)
is served as NAME_b3.kl1, and the held file as NAME.kl1, byte for byte.

THE COMPARE.  The program's output is the window's text after the goal's
prompt `[N] ` up to the Listener's statistics ` R reductions\\n M msec\\n\\n`
and its next prompt (the goal's prompt is `[3] `: goal_prompt()).  It
is compared with the held .out.cmp exactly, byte for byte.  Three
programs also have a NORMALIZE entry, each listed there with its reason:
deriv and turtles (the space PIMOS's unparser writes before a
symbol-character functor) and iotest (a TAB, which the FEP stand-in logs
as <0009>).  Outcomes:
  MATCHES   compiled and loaded, the goal ended with no failure, the
            output equal to the oracle (also when the oracle is empty:
            then the compile, the load and the ending are what is tested)
  MATCHES-NORMALIZED   the same, equal only after the program's NORMALIZE
            entry; the exact compare's first difference is kept (`exact`)
  DIFFERS   the same but the output not equal: the first differing line
            (1-based) with both sides
  STOPS     the compile refused it (`!ERROR!`), the module not loaded,
            the Listener reported a failure or error, the model refused
            something, or the budget was spent: the first such
Wall time is recorded and never compared.  `instructions` is the whole
run (compile included) and is pinned; `goal_instructions` those from the
goal's line on; `reductions` is the Listener's count for the goal alone
(its task, the shim's goals included).

THE OUTCOMES are in EXPECTED with their cause class (model / port /
KLIC-only / runner), and docs/oracle_suite.md says why for each that is
not MATCHES.
"""
import hashlib
import json
import os
import re
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PIM = os.path.join(HERE, '..', '..')
KLIC_TGZ = os.path.join(PIM, 'docs', 'nonlocal', 'klic-2.002.tgz')
SHIM = os.path.join(HERE, 'oracle_klic_shim.kl1')
RESULTS = os.path.join(PIM, 'docs', 'oracle_suite_results.json')
BUDGET = 2_000_000_000

# ---- held sources -----------------------------------------------------

_tars = {}


def klic_member(path):
    """the bytes of klic-2.002/PATH in the held tarball"""
    if 'klic' not in _tars:
        with tarfile.open(KLIC_TGZ) as t:
            _tars['klic'] = {m.name: t.extractfile(m).read() for m in t.getmembers()
                             if m.isfile() and m.name.startswith('klic-2.002/test/')}
    return _tars['klic']['klic-2.002/' + path]


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---- the KLIC 2.002 test/ set -----------------------------------------

PUBLIC = ':- public main/0.'
LOWER = ('@lower_priority', '@priority($,-1)')
LOWER_WHY = ('KLIC @lower_priority (klic.tex "Priority": the parent\'s priority less 1) '
             'as PIMOS @priority($,-1) (e-syntax.tex "Self-relative specification": '
             'the held compiler takes priority($,R), newnorm.kl1:834)')


def klic(name, module_line, edits=(), serve_held=False, budget=BUDGET,
         note=''):
    """a program of KLIC_TEST: test/NAME.kl1 with its .out.cmp; EDITS
    besides the public line, each (kind, line, ..., why)"""
    return dict(name=name, set='klic', src='test/%s.kl1' % name, oracle='test/%s.out.cmp' % name,
                edits=[('after', module_line, PUBLIC,
                        'the held compiler aborts a module with no public declaration '
                        '(R8, isblt.kl1:100-103)')] + list(edits),
                serve_held=serve_held, budget=budget, note=note,
                port_name=name + '_b3', files=['klicshim', name + '_b3'], goals=['main:main.'],
                modules=['main'], row='test/' + name)


KLIC_TEST = [
    klic('atomfunc', 5, (
        ('sub', 990, 'atom_table:get_atom_string(A,C)', 'atom_table:get_atom_name(A,normal(C))',
         'KLIC\'s atom_table:get_atom_string/2 is PIMOS\'s get_atom_name/2, its answer '
         'wrapped in normal/1 (server/atom/atom_tbl.kl1:27-33)'),
        ('sub', 993, 'functor(A,C,E) | comp(B,D,F).',
         'vector(A,N), vector_element(A,0,C0) | C=C0, E := N-1, comp(B,D,F).',
         'KLIC\'s guard functor/3 has no PIMOS built-in; a PIMOS structure is a vector '
         'whose element 0 is the functor (e-kl1.tex)'),
    )),
    klic('deriv', 1, (
        ('sub', 20, '(x^2+2)*(x^3+3)', "('^'(x,2)+2)*('^'(x,3)+3)",
         'the held reader refuses KLIC\'s infix ^ (OBSERVED: *** Syntax Error ***); '
         'the same term in prefix form'),
        ('sub', 25, '/V^2', "/'^'(V,2)", 'as line 20'),
        ('sub', 26, 'd(U^N,X,D)', "d('^'(U,N),X,D)", 'as line 20'),
        ('sub', 26, 'DU*N*U^N1', "DU*N*'^'(U,N1)", 'as line 20'),
    )),
    klic('fact', 1),
    klic('hanoi', 19),
    klic('iotest', 1, (
        ('sub', 2, ')@lower_priority,', '),',
         'the held compiler refuses a pragma on another module\'s goal '
         '(newnorm.kl1:633 "not implemented"); the priority only orders the reading'),
    ), serve_held=True),
    klic('kkqueen', 20),
    klic('life', 50, (
        ('sub', 174, LOWER[0], LOWER[1], LOWER_WHY),
    )),
    klic('mastermind', 16),
    klic('merge', 1),
    klic('parsetest', 1, serve_held=True),
    klic('pascal', 12),
    klic('pp', 1),
    klic('primes', 1),
    klic('primesp', 1, (
        ('sub', 8, LOWER[0], LOWER[1], LOWER_WHY),
    )),
    klic('prio', 1, (
        ('sub', 6, 'builtin:print(N)@priority(N)', 'print1(N)@priority(*,N)',
         'KLIC\'s builtin:print cannot be stood in for (`builtin:` is the compiler\'s own, '
         'R8) and a pragma on another module\'s goal is refused (newnorm.kl1:633): a '
         'local print1/1 (below) at KLIC\'s absolute priority N as PIMOS\'s rate N '
         '(e-syntax.tex "Rate specification", priority(*,R), newnorm.kl1:829)'),
        ('after', 6, 'print1(N) :- true | io:outstream([print(N),nl]).',
         'print1/1: KLIC builtin:print(X) writes X and a newline (klic.tex, the debugger '
         'example; prio.out.cmp one number a line)'),
    )),
    klic('puzzle', 29),
    klic('qlay', 5),
    klic('qsort', 1),
    klic('turtles', 12),
    klic('vecstr', 1),
    klic('wave', 21),
]

# the held sources' and oracles' sha256 (klic-2.002.tgz, test/), the
# first 16 hex digits, pinned so a changed archive is noticed (--check).
# e3b0c442... is the empty file: five oracles are empty (the program
# prints nothing; MATCHES then needs the compile, load and ending)
SHAS = {
    'atomfunc': ('c26035fa53caa3fa', 'e3b0c44298fc1c14'),
    'deriv': ('5a07700d2e3ca350', 'de4f372fa8e2b8d9'),
    'fact': ('a2f9b0abfcf52907', '29094e2e2045d299'),
    'hanoi': ('cf4e0f04aa708e7d', '93acd367386ad3b4'),
    'iotest': ('97dc593a141d237d', '97dc593a141d237d'),
    'kkqueen': ('c7e72b4f92146625', '816869656b553b0a'),
    'life': ('cf245a53a716cb3e', '7231b43564614442'),
    'mastermind': ('6d0230946dfb27f1', 'e58c15bbbfaa1686'),
    'merge': ('5f9a40da52dc2ed0', 'e3b0c44298fc1c14'),
    'parsetest': ('2aa9c0c55c8c2f2a', 'e3b0c44298fc1c14'),
    'pascal': ('743d8bc87fd62f28', '2c30b2c20535df64'),
    'pp': ('7e6e2e4c09286f0f', 'e3b0c44298fc1c14'),
    'primes': ('e5d4ad061eb690c6', '5e92818aed32b4c3'),
    'primesp': ('6019d605e3ffd11e', 'c02efad74c4db35b'),
    'prio': ('bc8bf8b81b5ab64d', '2f5e590c4d96b7c7'),
    'puzzle': ('a06ad9f60c8f7c45', '979b894f2d91bf19'),
    'qlay': ('45064a2e4aaddae0', '13c1dc569ae4a0d7'),
    'qsort': ('7e614d913aae9e88', '9e3a321170d91a91'),
    'turtles': ('68b4e23eae3ae326', '6906807e00eaf748'),
    'vecstr': ('1920d0981c9dddfa', 'd14e30787d6c660b'),
    'wave': ('84a30ef775234c13', 'e3b0c44298fc1c14'),
}

import oracle_pdss as PD  # noqa: E402

SETS = {'klic': KLIC_TEST, 'pdss_test': PD.PDSS_TEST, 'pdss_sample': PD.PDSS_SAMPLE}
PROGRAMS = {p['name']: p for s in SETS.values() for p in s}
NOT_IN_SET = {'client': 'no .out.cmp held (a socket client; test/Makefile does not run it)',
              'server': 'no .out.cmp held (a socket server; test/Makefile does not run it)'}
# name -> (function, why).  The held unparser writes a space before a
# symbol-character atom whose token follows a `(`, `,` or `[`
# (utility/ioutls/uparse.kl1 checkQuote, 577-581: Cur=specialAtom after
# Pre=normal), so that the two cannot run together on reading; KLIC's
# writer does not.  The space is dropped where a run of symbol
# characters opens a structure (`-(`, `*(`), nothing else: a layout of
# PIMOS's printer, not of the program.  Only the two programs that print
# structures with a symbol-character functor (KLIC writes them in
# canonical form, `*(x,x)`)
SYMBOL_SPACE = re.compile(r' (?=[-+*/\\^<>=~:.?@#&$]+\()')


def drop_symbol_space(text):
    return SYMBOL_SPACE.sub('', text)


SYMBOL_WHY = ('the space the held unparser writes before a symbol-character functor '
              '(uparse.kl1:577-581) dropped')
NORMALIZE = {'deriv': (drop_symbol_space, SYMBOL_WHY),
             'turtles': (drop_symbol_space, SYMBOL_WHY),
             'iotest': (lambda t: decode(t),
                        'a control character the FEP stand-in logs as <00hh> read as that byte '
                        '(fep.unjis; the TABs of the source, element 9, INFERENCE)')}


# ---- ports ------------------------------------------------------------

def adapted(lines, edits):
    """lines with the edits made: ('after', N, TEXT, why) puts TEXT after
    held line N; ('drop', A, B, why) drops held lines A..B; ('sub', N,
    OLD, NEW, why) replaces OLD (which must be in held line N) by NEW"""
    out = []
    for i, x in enumerate(lines, 1):
        for e in edits:
            if e[0] == 'sub' and e[1] == i:
                if e[2] not in x:
                    raise ValueError('edit %r: %r not in held line %d %r' % (e[:4], e[2], i, x))
                x = x.replace(e[2], e[3], 1)
        if not any(e[0] == 'drop' and e[1] <= i <= e[2] for e in edits):
            out.append(x)
        out += [e[2] for e in edits if e[0] == 'after' and e[1] == i]
    return out


def header(p):
    """the port's header comment: OURS, its source, every change"""
    h = ['%%%% OURS port (B3, ref/pimm/oracle_suite.py) of KLIC 2.002 %s' % p['src'],
         '%% (ICOT Free Software, klic-2.002/COPYRIGHT, NO WARRANTY), held in',
         '%% docs/nonlocal/klic-2.002.tgz; held lines are numbered as there.',
         '%% KLIC I/O and generic objects: ref/pimm/oracle_klic_shim.kl1 (OURS).',
         '%% Every change from the held text:']
    for e in p['edits']:
        if e[0] == 'sub':
            h.append('%%%%   line %d: %s -> %s' % (e[1], e[2], e[3]))
            why = e[4]
        elif e[0] == 'after':
            h.append('%%%%   after line %d: added %s' % (e[1], e[2]))
            why = e[3]
        else:
            h.append('%%%%   lines %d-%d dropped' % (e[1], e[2]))
            why = e[3]
        h.append('%%%%     (%s)' % why)
    return h


def port_text(p, inject=None):
    """the port as served: header then the held text with the edits"""
    held = klic_member(p['src']).decode('latin-1')
    assert held.endswith('\n'), p['src']
    edits = list(p['edits']) + (list(inject) if inject else [])
    return '\n'.join(header(p) + adapted(held[:-1].split('\n'), edits)) + '\n'


# The live injections into a port (--run NAME@INJ): extra edits, made
# after the port's own.  OBSERVED results in docs/oracle_suite.md
PORT_INJECTIONS = {
    'fact@mul': ('fact', [('sub', 7, 'R := R1 * N', 'R := R1 + N', 'INJECTION')]),
    'pp@fail': ('pp', [('sub', 12, 'M=[N1|M1], r(L1,M1)', 'M=[N1|M1], r(L1,M1), N1 = -1',
                        'INJECTION')]),
    # the PDSS sets: f(file, text) on each file as served (oracle_pdss.serve)
    't_b_arith@ans': ('t_b_arith', lambda f, t: t if f == 'pdssshim' else
                      _once(t, 'add00(2468):-', 'add00(2469):-')),
    't_b_arith@put': ('t_b_arith', lambda f, t: t if f == 'pdssshim' else
                      _once(t, 'display_console(c#"a") | add01.', 'put_console(c#"a") | add01.')),
    # the shim (oracle_pdss_shim.kl1): its window and file stubs left out;
    # its answer to resource_low left out
    's_check_10@nostub': ('s_check_10', lambda f, t: t if f != 'pdssshim' else
                          t[:t.index(':- module window.')]),
    't_b_raise_e@low': ('t_b_raise_e', lambda f, t: t if f != 'pdssshim' else
                        _once(t, '''one(resource_low, C1, C2, O, O1, {A, W}, S1) :- true |
    W1 := W + 1, S1 = {A, W1}, C1 = [add_resource(0, A)|C2], O = O1.
''', '')),
    # the shim's old wait (before 2026-12-05): a closed PDSS control
    # stream closes PIMOS's only when PIMOS's report stream ends, which
    # PIMOS ends only after its control stream is closed
    't_b_func_e@wait': ('t_b_func_e', lambda f, t: _old_wait(t) if f == 'pdssshim' else t),
    't_b_f_func2_e@wait': ('t_b_f_func2_e', lambda f, t: _old_wait(t) if f == 'pdssshim' else t),
    't_b_f_tfunc_e@wait': ('t_b_f_tfunc_e', lambda f, t: _old_wait(t) if f == 'pdssshim' else t),
    # the shim's mends of 2027-01-01 (its header): PDSS's NewCode = []
    # passed to PIMOS as it is; the exception mask passed on unmapped;
    # PDSS's incorrect_priority (16) not made of a priority range_overflow
    't_b_arith_e@newcode': ('t_b_arith_e', lambda f, t: t if f != 'pdssshim' else _once(
        t, "newcode([], _, NC, NA) :- true |\n    predicate_to_code(module#'Sho-en', dummy, 0, NC), "
           "NA = {}.\notherwise.\n", '')),
    't_b_raise_e@mask': ('t_b_raise_e', lambda f, t: t if f != 'pdssshim' else _once(
        t, 'mask(-1, M) :- true | M = -1.\notherwise.\nmask(P, M) :- true |',
        'mask(P, M) :- true | M = P.\nmask0(P, M) :- true |')),
    't_b_pri_e@code16': ('t_b_pri_e', lambda f, t: t if f != 'pdssshim' else _once(
        t, 'code(range_overflow, {calculate_priority_from_minimum, _}, C) :- true | C = 16.\n'
           'code(range_overflow, {calculate_priority_from_current, _}, C) :- true | C = 16.\n'
           'otherwise.\n', '')),
}


def _old_wait(text):
    text = _once(text, 'serve([], R, C1, O, S, K) :- true | C1 = [abort], removed(R, O, S, K).',
                 'serve([], R, C1, O, S, _) :- true | report(R, C1, O, S).')
    return _once(text, 'drain([_|R]) :- true | drain(R).',
                 'report([X|R], C1, O, S) :- true | one(X, C1, C2, O, O1, S, S1), report(R, C2, O1, S1).\n'
                 'report([], C1, O, _) :- true | C1 = [], O = [].\n\n'
                 'drain([_|R]) :- true | drain(R).')


def _once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


# ---- the run ----------------------------------------------------------

def typed(p):
    return (['compile', '!package work'] + p['files'] + ['!exit', 'listener', 'default_package(work).',
                                                         'statistics.'] + p['goals'])


def served(p, inject=None):
    """[(home file name, bytes)] the program needs"""
    if p['set'] != 'klic':
        return PD.serve(p, inject)
    with open(SHIM, 'rb') as f:
        out = [('klicshim.kl1', f.read())]
    out.append((p['port_name'] + '.kl1', port_text(p, inject).encode('latin-1')))
    if p['serve_held']:
        out.append((os.path.basename(p['src']), klic_member(p['src'])))
    return out


def serve_written(f):
    """A file this run wrote (ifs_sweep.install_write_files keeps it in
    f.written, path -> 16-bit JIS bytes) is served back for reading as
    the home file of its last path component, once written: parsetest
    writes a file and reads it again (KLIC write_open, then read_open of
    the same name).  fep.py serves only the home files it was given.
    OURS, this runner's only, in its own process (longrun_ipl.home_file
    wrapped)"""
    import fep as fepm
    import longrun_ipl as L
    orig = L.home_file

    def home_file(name):
        for path, data in getattr(f, 'written', {}).items():
            if path.split('>')[-1] == name:
                L.add_home_file(name, fepm.unjis(data).encode('latin-1'))
        return orig(name)
    L.home_file = home_file


def Console(cap):
    """ifs_sweep's Capped sink (the instructions counted, stopped at the
    budget) that also keeps the console's events, C and S (pimm.py
    i_display_console), each with the instruction count it came at: the
    PDSS test/ programs' output (oracle_pdss.py).  OURS, terse as Capped"""
    import ifs_sweep as sw
    import pimm
    global _Console
    if _Console is None:
        class _C(sw.Capped):
            def __init__(self, cap):
                sw.Capped.__init__(self, cap)
                self.csp = []
                self.dl = []

            def append(self, line):
                self.lines += 1
                c = line[0]
                if c == 'I':
                    self.instructions += 1
                    if self.instructions > self.cap:
                        raise sw.Budget('budget of %d instructions spent' % self.cap)
                elif c == 'C' or c == 'S':
                    self.csp.append([self.instructions, line])
                elif c == 'E' and line.startswith('E deadlock'):
                    # pimm.py Machine.dl_raise: a deadlock reported
                    self.dl.append([self.instructions, line])
        pimm.TERSE.add(_C)
        _Console = _C
    return _Console(cap)


_Console = None


def run_one(m, loaded, kind, p, inject=None, budget=None):
    import ifs_sweep as sw
    import lockstep_shell as ls
    import longrun_ipl as L
    t0 = time.time()
    m.heap_limit = sw.HEAP_LIMIT
    m.gc_paths = None
    for fn, data in served(p, inject):
        L.add_home_file(fn, data)
    sw.install_listing()
    sw.install_write_files(m.fep)
    serve_written(m.fep)
    log0 = len(m.fep.log)
    sink = Console(budget or p['budget'])
    lines = typed(p)
    events = []
    try:
        _o, events, stop, dev = ls.play(m, loaded, kind, lines, sink)
    except sw.Budget as e:
        stop, dev = 'BUDGET: %s' % e, m.fep
    win = ''.join(t for _d, t in dev.log[log0:])
    return dict(name=p['name'], typed=lines, instructions=sink.instructions,
                goal_from=events[-1] if len(events) >= len(lines) else None,
                line_at=events, csp=sink.csp, deadlocks=sink.dl,
                stop=str(stop)[:400], window=win[-300000:], wall=round(time.time() - t0, 1))


def run(argv):
    import lockstep_shell as ls
    pkl, outdir = argv[0], argv[1]
    jobs, names, budget = 3, [], None
    rest = argv[2:]
    while rest:
        a = rest.pop(0)
        if a == '--jobs':
            jobs = int(rest.pop(0))
        elif a == '--budget':
            budget = int(rest.pop(0))
        else:
            names.append(a)
    names = names or list(PROGRAMS)
    for n in names:
        if n not in PROGRAMS and n not in PORT_INJECTIONS:
            raise SystemExit('oracle_suite: no program %r' % n)
    os.makedirs(outdir, exist_ok=True)
    m, loaded, _info, kind = ls.load(pkl)
    assert kind == 'prompt', 'oracle_suite runs from a prompt checkpoint'
    m.ahead = False
    t0 = time.time()
    todo, running = list(names), {}
    while todo or running:
        while todo and len(running) < jobs:
            name = todo.pop(0)
            dest = os.path.join(outdir, name + '.json')
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    if name in PORT_INJECTIONS:
                        base, inj = PORT_INJECTIONS[name]
                        res = run_one(m, loaded, kind, PROGRAMS[base], inj, budget)
                        res['name'] = name
                    else:
                        res = run_one(m, loaded, kind, PROGRAMS[name], None, budget)
                    with open(dest + '.tmp', 'w') as fh:
                        json.dump(res, fh)
                    os.rename(dest + '.tmp', dest)
                    code = 0
                except BaseException:
                    import traceback
                    traceback.print_exc()
                finally:
                    sys.stderr.flush()
                    os._exit(code)
            running[pid] = name
            ls.say('running %s (pid %d)' % (name, pid))
        pid, st = os.wait()
        name = running.pop(pid)
        ls.say('done %s: %s' % (name, 'ok' if st == 0 else 'FAILED %d' % st))
    ls.say('all done: %d programs in %.0f s, %d at a time' % (len(names), time.time() - t0, jobs))
    return 0


# ---- the compare ------------------------------------------------------

STATS = re.compile(r' (\d+) reductions\n (\d+) msec\n\n\[(\d+)\] $')
LISTENER = '*** KL1 LISTENER'
CONTROL = re.compile(r'<00([01][0-9a-f])>')


def decode(text):
    """iotest's normalization (NORMALIZE): fep.unjis writes a 16-bit
    character it has no letter for as <hhll>; a control character (00hh,
    hh < 20h) is read as that byte.  iotest prints its own source, whose
    TABs longrun_ipl.home_bytes serves as element 9 (INFERENCE, its
    comment: the PSI's control characters as one-byte elements), and
    putc gives them back to the window as 0009"""
    return CONTROL.sub(lambda mm: chr(int(mm.group(1), 16)), text)


def goal_prompt(res):
    """the Listener's prompt before the goal: `[N] `, N the goal's place
    among the lines typed after `listener` (default_package [1],
    statistics [2], the goal [3])"""
    t = res['typed']
    return '[%d] ' % (len(t) - t.index('listener') - 1)


def outcome(res, oracle):
    """(outcome, detail, fields) of a run's result against the oracle
    text.  MATCHES: the output equal to the oracle byte for byte;
    MATCHES-NORMALIZED: equal only after the program's NORMALIZE entry
    (the exact first difference is then in fields['exact']); DIFFERS;
    STOPS"""
    win, stop = res['window'], res['stop']
    fields = {}
    k = win.find(LISTENER)
    comp = win if k < 0 else win[:k]
    err = [ln for ln in comp.split('\n') if '!ERROR!' in ln]
    if err:
        return 'STOPS', 'compile: ' + err[0][:200], fields
    if '"work:: main" Loaded' not in comp:
        return 'STOPS', 'compile: work::main not loaded' + ('' if k >= 0 else ' (%s)' % stop[:120]), fields
    if not stop.startswith('nothing left to run'):
        return 'STOPS', 'run: ' + stop[:200], fields
    gp = goal_prompt(res)
    g = win.rfind(gp)
    m = STATS.search(win)
    if g < k or m is None or m.start() < g:
        tail = win[g + len(gp):] if g >= k else win[k:]
        first = next((ln for ln in tail.split('\n') if ln.strip()), '(nothing)')
        return 'STOPS', 'listener: ' + first.strip()[:200], fields
    out = win[g + len(gp):m.start()]
    fields.update(reductions=int(m.group(1)), msec=int(m.group(2)), output=out)
    for bad in ('Failure>', 'Raised>', ' Error>', '!! Exception', 'Nonexistent module'):
        if bad in out:
            return 'STOPS', 'listener: ' + next(ln for ln in out.split('\n') if bad in ln).strip()[:200], fields
    if out == oracle:
        return 'MATCHES', '', fields
    exact = first_difference(out, oracle)
    norm = NORMALIZE.get(res['name'].split('@')[0])
    if norm and norm[0](out) == oracle:
        fields['exact'] = exact
        return 'MATCHES-NORMALIZED', norm[1], fields
    if norm:
        return 'DIFFERS', first_difference(norm[0](out), oracle) + ' (normalized)', fields
    return 'DIFFERS', exact, fields


def first_difference(got, want):
    a, b = got.split('\n'), want.split('\n')
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else '(no line)'
        y = b[i] if i < len(b) else '(no line)'
        if x != y:
            return 'line %d: got %r, oracle %r' % (i + 1, x[:120], y[:120])
    return 'equal lines, different bytes'


def oracle_text(p):
    return klic_member(p['oracle']).decode('latin-1')


# ---- the compare of the PDSS sets (oracle_pdss.py) ---------------------

STATS1 = re.compile(r' (\d+) reductions\n (\d+) msec\n\n\[(\d+)\] ')
FAILED = ('Failure>', 'Raised>', ' Error>', '!! Exception', 'Nonexistent module')


def goal_index(res, j, p):
    """the typed line's index of the program's goal j"""
    return len(res['typed']) - len(p['goals']) + j


def listener_goals(res, p):
    """(goals, stop): each goal's dict(output, reductions, msec) as the
    Listener showed it, or the first STOPS detail (compile, run, listener)"""
    win, stop = res['window'], res['stop']
    k = win.find(LISTENER)
    comp = win if k < 0 else win[:k]
    err = [ln for ln in comp.split('\n') if '!ERROR!' in ln]
    if err:
        return None, 'compile: ' + err[0][:200]
    for mod in p['modules']:
        # `Updated` when the name is inherited from pimos (OBSERVED: the
        # sample check.kl1's module `module`)
        if '"work:: %s" Loaded' % mod not in comp and '"work:: %s" Updated' % mod not in comp:
            return None, 'compile: work::%s not loaded' % mod + ('' if k >= 0 else ' (%s)' % stop[:120])
    t = res['typed']
    li = t.index('listener')
    goals, pos = [], k
    for j in range(len(p['goals'])):
        n = goal_index(res, j, p) - li
        gp = '[%d] ' % n
        g = win.find(gp, pos)
        mm = STATS1.search(win, g) if g >= 0 else None
        if g < 0 or mm is None or int(mm.group(3)) != n + 1:
            tail = win[g + len(gp):] if g >= 0 else win[k:]
            first = next((ln for ln in tail.split('\n') if ln.strip()), '(nothing)')
            run = '' if stop.startswith('nothing left to run') else ' (run: %s)' % stop[:120]
            return goals, 'listener: goal %d: %s%s' % (j + 1, first.strip()[:200], run)
        out = win[g + len(gp):mm.start()]
        for bad in FAILED:
            if bad in out:
                return goals, 'listener: goal %d: %s' % (j + 1, next(ln for ln in out.split('\n') if bad in ln).strip()[:200])
        goals.append(dict(output=out, reductions=int(mm.group(1)), msec=int(mm.group(2))))
        pos = mm.start() + 1
    if not stop.startswith('nothing left to run'):
        return goals, 'run: ' + stop[:200]
    return goals, None


def outcome_pdss(res, p):
    """(outcome, detail, fields) of a PDSS program's run: oracle_pdss.py's
    header says what is compared"""
    goals, stopped = listener_goals(res, p)
    fields = {}
    if goals:
        fields['reductions'] = sum(g['reductions'] for g in goals)
        fields['goal_reductions'] = [g['reductions'] for g in goals]
    if p['set'] == 'pdss_test':
        at = res.get('line_at') or []
        gi = goal_index(res, 0, p)
        lo = at[gi] if len(at) > gi else None
        if lo is not None:
            fields['output'] = PD.console_text(res['csp'], lo, None)
        if stopped:
            return 'STOPS', stopped, fields
        if goals[0]['output']:
            return 'STOPS', 'listener: goal 1 printed %r' % goals[0]['output'][:100], fields
        out, want, pdss = fields['output'], PD.header_text(p), PD.golden_console(p)
        fields['pdss'] = 'same' if out == pdss else 'differs'
        if out == want:
            return 'MATCHES', '', fields
        why = PD.mismatch_reasons().get(p['name'])
        if out == pdss and why:
            # only where PDSS itself differs from the header, for the reason
            # ref/pdss/headers_expected.txt records: the golden never stands
            # in for a header otherwise
            return 'MATCHES-PDSS', 'equal to PDSS\'s console, not to the header: ' + why, fields
        return 'DIFFERS', first_difference(out, want) + ('' if want == pdss else ' (PDSS\'s console differs too)'), fields
    fields['output'] = ''.join(g['output'] for g in goals or [])
    if stopped and p['oracle_kind'] == 'deadlock' and stopped.startswith('listener: goal 1: ') \
            and res['stop'].startswith('nothing left to run'):
        # the Listener reported a deadlock exception for the goal and
        # waits for a command (exception.kl1 exception/15 read_command):
        # nothing left to run
        dl = deadlock_outcome(res, p)
        if dl:
            return dl + (fields,)
    if stopped and p['oracle_kind'] == 'deadlock' and stopped.startswith('listener: goal %d: (nothing)' % (len(goals or []) + 1)) \
            and res['stop'].startswith('nothing left to run'):
        # the goal never ended and nothing was left to run: a perpetual
        # suspension, where PDSS's detector reports its deadlock.  PIMOS
        # reports these at the instruction too (e-shoen.tex `deadlock`,
        # types 10-15: collect_value, suspend, unify on HOOK/VOID
        # variables), which pimm.py does not model
        return 'SUSPENDS', 'the goal never ended (%s); PDSS reports a deadlock here, ' \
            'PIMOS a deadlock exception (none reported)' % res['stop'], fields
    if stopped:
        return 'STOPS', stopped, fields
    if p['oracle_kind'] != 'golden':
        return 'NO-ORACLE', PD.SAMPLE_WHY[p['oracle_kind']], fields
    gold = PD.golden_goals(p)
    fields['pdss_reductions'] = [r for _o, r in gold]
    if len(gold) != len(goals):
        return 'DIFFERS', 'the golden has %d goals, the run %d' % (len(gold), len(goals)), fields
    for j, (g, (o, _r)) in enumerate(zip(goals, gold)):
        if g['output'] != o:
            return 'DIFFERS', 'goal %d: %s' % (j + 1, first_difference(g['output'], o)), fields
    return 'MATCHES', '', fields


# ---- deadlock reports (the dead and check samples, 2026-12-04) ---------
# PIMOS's side: the Listener's first report after the goal's prompt, in
# the held Listener's words (debugger/listener/exception.kl1
# deadlock_type_msg 523-545, merger_deadlock_type_msg 551-575, the
# report's lines 268-410).  PDSS's side: its emulator's line in the
# golden, `*** Deadlock occurred. [suspend(UNDEFoo)]` and the like, and
# its `Goals : ` line.  The two are compared as (operation, the kinds of
# variable) and the predicate (OURS, a correspondence read off the two
# tables' words):
#   operation: suspend, unify, collect (PIMOS collect_value)
#   kinds: PDSS UNDEF = PIMOS VOID, HOOK = HOOK, MGHOK = MGHOK, the MRB
#   suffixes (o, oo) dropped; PIMOS's merger report [suspend(HOOKo)]
#   names the goal's side: the variable waited on is the merger's
#   input, MGHOK
#   predicate: the one PDSS's `Goals :` names (for a built-in,
#   `$$$SYSTEM:add/3`, its `Suspended in :` predicate, as the
#   Listener's `Caller>`; for a merger, `merge/2(in M:P/N)`, M:P/N) is
#   among those the PIMOS report names (Goal>, Caller>, With>).
# DEADLOCK: both agree; DEADLOCK-DIFFERS: a deadlock was reported but
# one of them differs (the detail says which).
DL_PIMOS = re.compile(r' \*\*\* (Merger deadlock|Deadlock) occurred\. '
                      r'\[(suspend|unify|collect_value)\((\w+)(?:,(\w+))?\)\]')
DL_PDSS = re.compile(r'\*\*\* Deadlock (?:occurred|will occur)\. \[(suspend|unify|collect)\((\w+)(?:,(\w+))?\)\]')
DL_KIND = {'UNDEF': 'VOID', 'VOID': 'VOID', 'HOOK': 'HOOK', 'MGHOK': 'MGHOK'}


def _dl_kinds(*names):
    return tuple(sorted(DL_KIND[n.rstrip('ox')] for n in names if n))


def _arity(args):
    depth, n = 0, 1
    for ch in args:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch == ',' and depth == 0:
            n += 1
    return n


def pimos_deadlock(text):
    """(merger, op, kinds, type, names) of the first deadlock report in
    the Listener's text, or None.  type: the exception's Type as the
    Listener's table words it (10 collect_value, 11 suspend, 12 unify,
    13 and 14 with VOID); names: M:P/N of each Goal>, Caller>, With>"""
    mm = DL_PIMOS.search(text)
    if mm is None:
        return None
    merger = mm.group(1) == 'Merger deadlock'
    op = 'collect' if mm.group(2) == 'collect_value' else mm.group(2)
    kinds = _dl_kinds(mm.group(3), mm.group(4))
    typ = {'collect': 10, 'suspend': 11, 'unify': 12}[op] + (2 if 'VOID' in kinds else 0)
    if merger and op == 'suspend' and kinds == ('HOOK',):
        kinds = ('MGHOK',)
    end = text.find(' !! Exception', mm.end())
    names = set()
    for ln in text[mm.end():end if end >= 0 else None].split('\n'):
        g = re.match(r'\s*(Goal|Caller|With|Library)> (\S+): (\w+)(\(.*\)|/ (\d+))?', ln)
        if g:
            n = g.group(5) if g.group(5) is not None else \
                (_arity(g.group(4)[1:-1]) if g.group(4) else 0)
            names.add('%s:%s/%s' % (g.group(2), g.group(3), n))
    return merger, op, kinds, typ, names


def pdss_deadlock(p):
    """(op, kinds, predicate) of PDSS's report in the golden"""
    g = PD.golden(p)
    mm = DL_PDSS.search(g)
    goals = re.search(r'^Goals : (.+?) *$', g, re.M).group(1)
    inm = re.match(r'merge/2\(in (\S+)\)$', goals)
    if inm:
        pred = inm.group(1)
    elif goals.startswith('$$$SYSTEM:'):
        pred = re.search(r'^Suspended in : (\S+)$', g, re.M).group(1)
    else:
        pred = goals
    return mm.group(1), _dl_kinds(mm.group(2), mm.group(3)), pred


def deadlock_outcome(res, p):
    """(outcome, detail) when the Listener reported a deadlock for the
    goal, else None"""
    win = res['window']
    k = win.find(LISTENER)
    gp = '[%d] ' % (goal_index(res, 0, p) - res['typed'].index('listener'))
    g = win.find(gp, k)
    if k < 0 or g < 0:
        return None
    mine = pimos_deadlock(win[g + len(gp):])
    if mine is None:
        return None
    merger, op, kinds, _t, names = mine
    pop, pkinds, pred = pdss_deadlock(p)
    ours = '%s %s(%s) at %s' % ('merger_deadlock' if merger else 'deadlock', op, ','.join(kinds),
                               ' '.join(sorted(names)))
    theirs = 'PDSS %s(%s) at %s' % (pop, ','.join(pkinds), pred)
    if (op, kinds) != (pop, pkinds):
        return 'DEADLOCK-DIFFERS', 'kind: %s; %s' % (ours, theirs)
    if pred not in names:
        return 'DEADLOCK-DIFFERS', 'predicate: %s; %s' % (ours, theirs)
    return 'DEADLOCK', '%s; %s' % (ours, theirs)


def derive(r, p):
    """(outcome, detail, fields) of a result r of program p, any set"""
    if p['set'] == 'klic':
        return outcome(r, oracle_text(p))
    return outcome_pdss(r, p)


def judge(res):
    p = PROGRAMS[res['name'].split('@')[0]]
    o, d, f = derive(res, p)
    out = dict(outcome=o, detail=d, instructions=res['instructions'],
               goal_instructions=(res['instructions'] - res['goal_from']) if res.get('goal_from') is not None else None,
               reductions=f.get('reductions'), msec=f.get('msec'), wall=res.get('wall'),
               output=f.get('output'), exact=f.get('exact'), stop=res['stop'], name=res['name'],
               typed=res['typed'], deadlocks=res.get('deadlocks', []),
               window=res['window'][-WINDOW_KEPT:])
    if p['set'] != 'klic':
        at = res.get('line_at') or []
        lo = at[goal_index(res, 0, p)] if len(at) > goal_index(res, 0, p) else 0
        out.update(set=p['set'], row=p['row'], line_at=at, goal_reductions=f.get('goal_reductions'),
                   pdss=f.get('pdss'), pdss_reductions=f.get('pdss_reductions'),
                   csp=[c for c in res.get('csp', []) if c[0] >= lo])
    return out


WINDOW_KEPT = 40000     # the window's end kept in the pin, for --check's re-derivation


def load_dir(d):
    out = {}
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.json'):
            with open(os.path.join(d, fn)) as f:
                r = json.load(f)
            out[r['name']] = judge(r)
    return out


def load_pin():
    with open(RESULTS) as f:
        return json.load(f)['programs']


def report(argv):
    res = load_dir(argv[0]) if argv else load_pin()
    for n, r in res.items():
        print('%-14s %-18s %12s %10s %7s  %s' % (n, r['outcome'], r['instructions'],
                                               r['reductions'], r['wall'], r['detail'][:100]))
    counts = {}
    for n, r in res.items():
        if '@' not in n:
            counts[r['outcome']] = counts.get(r['outcome'], 0) + 1
    print('oracle suite: ' + ', '.join('%s %d' % kv for kv in sorted(counts.items())))
    return 0


def summary(argv):
    res = load_dir(argv[0])
    missing = [n for n in PROGRAMS if n not in res]
    if missing:
        raise SystemExit('oracle_suite: no result for %s' % missing)
    progs = {n: dict(res[n], cause=EXPECTED.get(n, ('', '?'))[1]) for n in PROGRAMS}
    inj = {n: res[n] for n in PORT_INJECTIONS if n in res}
    with open(RESULTS, 'w') as f:
        sets = {'set_' + k: sorted(p['name'] for p in v) for k, v in SETS.items()}
        json.dump(dict(programs=progs, port_injections=inj, **sets), f, indent=1, sort_keys=True)
        f.write('\n')
    print('oracle_suite: wrote %s (%d programs, %d injections)' % (RESULTS, len(progs), len(inj)))
    return 0


# ---- the checkpoint-free check ----------------------------------------

# name -> (outcome, cause class): model (the model lacks or differs),
# (and for the PDSS sets PDSS-only, PIMOS, held: below)
# port (our port or shim), KLIC-only (a KLIC feature with no PIMOS
# equivalent), runner (this runner or its FEP services), '' (MATCHES).
# OBSERVED; docs/oracle_suite.md says why for each
EXPECTED = {
    'atomfunc': ('STOPS', 'model'),
    'deriv': ('MATCHES-NORMALIZED', ''),
    'fact': ('MATCHES', ''),
    'hanoi': ('MATCHES', ''),
    'iotest': ('MATCHES-NORMALIZED', ''),
    'kkqueen': ('MATCHES', ''),
    'life': ('MATCHES', ''),
    'mastermind': ('MATCHES', ''),
    'merge': ('MATCHES', ''),
    'parsetest': ('MATCHES', ''),
    'pascal': ('MATCHES', ''),
    'pp': ('MATCHES', ''),
    'primes': ('MATCHES', ''),
    'primesp': ('MATCHES', ''),
    'prio': ('STOPS', 'model'),
    'puzzle': ('MATCHES', ''),
    'qlay': ('MATCHES', ''),
    'qsort': ('MATCHES', ''),
    'turtles': ('MATCHES-NORMALIZED', ''),
    'vecstr': ('STOPS', 'model'),
    'wave': ('MATCHES', ''),
    # the PDSS sets (B3a, B3b, 2026-12-04).  Further cause classes:
    # PDSS-only (a PDSS built-in, expression or listener feature PIMOS
    # does not have, or an oracle that is PDSS's own deadlock report),
    # PIMOS (PIMOS's documented behaviour differs from PDSS's), held (the
    # sample is incomplete as held), unsettled (two candidate causes,
    # docs/oracle_suite.md).  DEADLOCK (2026-12-04): the deadlock PDSS
    # reports, reported by PIMOS's exception (deadlock_outcome)
    's_append': ('MATCHES', ''),
    's_bestpath': ('STOPS', 'held'),
    's_bup': ('MATCHES', ''),
    's_check_0': ('DEADLOCK', ''),
    's_check_10': ('DEADLOCK', ''),
    's_check_11': ('DEADLOCK', ''),
    's_check_12': ('DEADLOCK', ''),
    's_check_13': ('DEADLOCK', ''),
    's_check_15': ('DEADLOCK', ''),
    's_check_20': ('DEADLOCK', ''),
    's_check_21': ('DEADLOCK', ''),
    's_check_22': ('DEADLOCK', ''),
    's_check_23': ('DEADLOCK', ''),
    's_check_24': ('DEADLOCK', ''),
    's_check_30': ('DEADLOCK', ''),
    's_check_31': ('DEADLOCK', ''),
    's_check_go': ('DEADLOCK', ''),
    's_dead_0': ('DEADLOCK', ''),
    's_dead_10': ('DEADLOCK', ''),
    's_dead_11': ('DEADLOCK', ''),
    's_dead_12': ('DEADLOCK', ''),
    's_dead_20': ('DEADLOCK', ''),
    's_dead_21': ('DEADLOCK', ''),
    's_dead_22': ('DEADLOCK', ''),
    's_dead_23': ('DEADLOCK', ''),
    's_dead_24': ('DEADLOCK', ''),
    's_dead_30': ('DEADLOCK', ''),
    's_dead_31': ('DEADLOCK', ''),
    's_espascal': ('MATCHES', ''),
    's_etsmall': ('MATCHES', ''),
    's_kl1cmp': ('STOPS', 'model'),
    's_prime': ('MATCHES', ''),
    's_prime_dd': ('MATCHES', ''),
    's_qlay': ('MATCHES', ''),
    's_queen': ('MATCHES', ''),
    's_semi': ('MATCHES', ''),
    's_tri': ('MATCHES', ''),
    't_b_arith': ('MATCHES', ''),
    't_b_arith_e': ('STOPS', 'model'),
    't_b_arith_s': ('MATCHES', ''),
    't_b_atom': ('STOPS', 'PDSS-only'),
    't_b_atom_e': ('STOPS', 'PDSS-only'),
    't_b_atom_s': ('STOPS', 'PDSS-only'),
    't_b_code': ('STOPS', 'model'),
    't_b_code_e': ('STOPS', 'model'),
    't_b_code_s': ('STOPS', 'model'),
    't_b_f_arith': ('MATCHES', ''),
    't_b_f_arith_e': ('STOPS', 'model'),
    't_b_f_arith_s': ('MATCHES', ''),
    't_b_f_func1': ('DIFFERS', 'PDSS-only'),
    't_b_f_func1_e': ('STOPS', 'model'),
    't_b_f_func1_s': ('DIFFERS', 'PDSS-only'),
    't_b_f_func2': ('DIFFERS', 'PDSS-only'),
    't_b_f_func2_e': ('DIFFERS', 'PDSS-only'),
    't_b_f_func2_s': ('DIFFERS', 'PDSS-only'),
    't_b_f_tfunc': ('DIFFERS', 'PDSS-only'),
    't_b_f_tfunc_e': ('DIFFERS', 'PDSS-only'),
    't_b_f_tfunc_s': ('DIFFERS', 'PDSS-only'),
    't_b_func': ('DIFFERS', 'PDSS-only'),
    't_b_func_e': ('DIFFERS', 'PDSS-only'),
    't_b_func_s': ('DIFFERS', 'PDSS-only'),
    't_b_logic': ('MATCHES', ''),
    't_b_logic_e': ('STOPS', 'model'),
    't_b_logic_s': ('MATCHES', ''),
    't_b_merge': ('MATCHES', ''),
    't_b_pri_e': ('STOPS', 'model'),
    't_b_pri_pro': ('STOPS', 'model'),
    't_b_pri_s': ('STOPS', 'model'),
    't_b_raise_e': ('STOPS', 'unsettled'),
    't_b_raise_s': ('STOPS', 'unsettled'),
    't_b_string': ('MATCHES', ''),
    't_b_string_e': ('STOPS', 'model'),
    't_b_string_s': ('MATCHES', ''),
    't_b_type': ('STOPS', 'PDSS-only'),
    't_b_type_s': ('DIFFERS', 'unsettled'),
    't_b_vector': ('MATCHES', ''),
    't_b_vector_e': ('STOPS', 'model'),
    't_b_vector_s': ('MATCHES', ''),
    't_br_cnst': ('MATCHES', ''),
    't_check_cnst': ('STOPS', 'model'),
    't_g_arith': ('DIFFERS', 'model'),
    't_g_comp': ('MATCHES', ''),
    't_g_diff': ('STOPS', 'model'),
    't_g_f_arith': ('DIFFERS', 'PIMOS'),
    't_g_f_comp': ('MATCHES', ''),
    't_g_f_func1': ('STOPS', 'PDSS-only'),
    't_g_f_func2': ('STOPS', 'PDSS-only'),
    't_g_f_tfunc': ('STOPS', 'PDSS-only'),
    't_g_func': ('STOPS', 'PDSS-only'),
    't_g_logic': ('STOPS', 'model'),
    't_g_vec_str': ('STOPS', 'PDSS-only'),
    't_get_cnst': ('MATCHES', ''),
    't_get_cnst_e': ('STOPS', 'model'),
    't_get_val': ('MATCHES', ''),
    't_get_val_e': ('STOPS', 'model'),
    't_is_type': ('STOPS', 'PDSS-only'),
    't_jnon_type': ('STOPS', 'model'),
    't_jnon_type_s': ('STOPS', 'model'),
    't_put_cnst': ('MATCHES', ''),
    't_put_val': ('MATCHES', ''),
    't_put_var': ('MATCHES', ''),
    't_read_var': ('MATCHES', ''),
    't_reuse': ('MATCHES', ''),
    't_set_cnst': ('MATCHES', ''),
    't_set_val': ('MATCHES', ''),
    't_set_var': ('MATCHES', ''),
    't_sw_type': ('MATCHES', ''),
    't_test_cnst': ('STOPS', 'model'),
    't_type': ('MATCHES', ''),
    't_type_s': ('MATCHES', ''),
    't_wait_cnst': ('STOPS', 'model'),
    't_wait_cnst_s': ('STOPS', 'model'),
    't_wait_val': ('MATCHES', ''),
    't_wait_val_s': ('MATCHES', ''),
    't_write_cnst': ('MATCHES', ''),
    't_write_val': ('MATCHES', ''),
    't_write_var': ('MATCHES', ''),
}
# what the first parsetest run's Listener printed when the program's
# read_open answered abnormal (2026-12-04, before serve_written): a real
# failure report, used by compare_injections
FAILURE_TAIL = (' Unification failure> abnormal\n                With> normal([getwt(A), ... ])\n'
                '                Node> 0\n                  Pe> 0\n !! Exception (56 msec)?')


def compare_injections(pin):
    """each a change to a pinned result or to the oracle, in this
    process only, and the outcome predicted for it"""
    out = []

    def inj(label, name, predicted, window=None, oracle=None):
        r = dict(pin[name])
        if window is not None:
            r['window'] = window(r['window'])
        o, d, _f = outcome(r, oracle if oracle is not None else oracle_text(PROGRAMS[name]))
        ok = o == predicted[0] and d.startswith(predicted[1])
        out.append((ok, '%-44s %s: %s %s (%s)' % (label, name, o, d[:60],
                                                'as predicted' if ok else 'NOT as predicted')))
    out_of = lambda n: pin[n]['output']    # noqa: E731
    f = out_of('fact')
    inj('a digit of the output changed', 'fact', ('DIFFERS', 'line 1'),
        window=lambda w: w.replace(f, f.replace('9', '8', 1), 1))
    inj('the output\'s last newline dropped', 'fact', ('DIFFERS', 'line 2'),
        window=lambda w: w.replace(f, f[:-1], 1))
    inj('another program\'s oracle', 'fact', ('DIFFERS', 'line 1'),
        oracle=oracle_text(PROGRAMS['qsort']))
    inj('the oracle with a line more', 'fact', ('DIFFERS', 'line 2'),
        oracle=oracle_text(PROGRAMS['fact']) + 'x\n')
    inj('an empty oracle, the output a line', 'pp', ('DIFFERS', 'line 1'),
        window=lambda w: _before_stats(w, 'x\n'))
    inj('an empty oracle, the goal failed', 'pp', ('STOPS', 'listener: Unification failure'),
        window=lambda w: w[:w.rfind('[3] ') + 4] + FAILURE_TAIL)
    inj('an empty oracle, the module not loaded', 'pp', ('STOPS', 'compile'),
        window=lambda w: w.replace('"work:: main" Loaded', '', 1))
    inj('an empty oracle, a compile error', 'pp', ('STOPS', 'compile'),
        window=lambda w: w.replace('Compile Succeeded : main', '!ERROR! x\nCompile Succeeded : main', 1))
    inj('an empty oracle, no statistics line', 'pp', ('STOPS', 'listener'),
        window=lambda w: STATS.sub('[9] ', w))
    p = out_of('pascal')
    inj('a long line cut (print_length)', 'pascal', ('DIFFERS', 'line 1'),
        window=lambda w: w.replace(p, p[:200] + ', ... ]\n', 1))
    d = out_of('deriv')
    inj('normalized: a digit of the output changed', 'deriv', ('DIFFERS', 'line 7'),
        window=lambda w: w.replace(d, d.replace('3', '4', 1), 1))
    keep = NORMALIZE.pop('deriv')
    try:
        inj('normalized: the NORMALIZE entry removed', 'deriv', ('DIFFERS', 'line 1'))
    finally:
        NORMALIZE['deriv'] = keep
    t = out_of('iotest')
    inj('normalized: a TAB of the output a space', 'iotest', ('DIFFERS', 'line 3'),
        window=lambda w: w.replace(t, t.replace('<0009>', ' ', 1), 1))
    out += pdss_injections(pin)
    return out


def pdss_injections(pin):
    """the PDSS sets' compare injections: each a change to a pinned
    result or to one of oracle_pdss.py's readers, in this process only"""
    out = []

    def inj(label, name, predicted, change=None, patch=None):
        r = json.loads(json.dumps(pin[name]))
        if change:
            change(r)
        saved = {}
        for k, v in (patch or {}).items():
            saved[k] = getattr(PD, k)
            setattr(PD, k, v)
        try:
            o, d, _f = outcome_pdss(r, PROGRAMS[name])
        finally:
            for k, v in saved.items():
                setattr(PD, k, v)
        ok = o == predicted[0] and d.startswith(predicted[1])
        out.append((ok, '%-44s %s: %s %s (%s)' % (label, name, o, d[:60],
                                                'as predicted' if ok else 'NOT as predicted')))

    def letter(r):          # the first `a` (61h) the console was given made `*`
        for c in r['csp']:
            if c[1] == 'C 0000000061':
                c[1] = 'C 000000002a'
                return
    inj('console: a check letter made *', 't_b_arith', ('DIFFERS', 'line 2'), change=letter)
    inj('console: its last call (an LF) dropped', 't_b_arith', ('DIFFERS', 'line 10'),
        change=lambda r: r['csp'].pop())
    inj('console: the events from the goal on, one late', 't_b_arith', ('DIFFERS', 'line 1'),
        change=lambda r: r['line_at'].__setitem__(goal_index(r, 0, PROGRAMS['t_b_arith']),
                                                  r['csp'][0][0] + 1))
    pieces = PD.console_pieces
    inj('console reader: an LF added per call', 't_b_arith', ('DIFFERS', 'line 2'),
        patch={'console_pieces': lambda csp, lo, hi: [x + '\n' for x in pieces(csp, lo, hi)]})
    inj('console reader: an integer read as its digits', 't_b_arith', ('DIFFERS', 'line 1'),
        patch={'console_pieces': lambda csp, lo, hi: [x if len(x) != 1 else str(ord(x))
                                                       for x in pieces(csp, lo, hi)]})
    raw = PD.check_headers.header

    def no_skip(path):      # check_headers.header without its /* skip
        out_ = []
        with open(path, encoding='latin-1') as f:
            for line in f:
                if not line.startswith('%'):
                    break
                out_.append(line.rstrip())
        return out_
    inj('header reader: the /* skip removed', 't_br_cnst', ('DIFFERS', 'line 1'),
        patch={'header_text': lambda p: '\n'.join(no_skip(os.path.join(PD.SRC, p['src']))) + '\n'})
    inj('header reader: a letter of the header changed', 't_b_arith', ('DIFFERS', 'line 2'),
        patch={'header_text': lambda p: '\n'.join(raw(os.path.join(PD.SRC, p['src']))).replace(
            'abcdefghi', 'abcdefgh*', 1) + '\n'})
    inj('the Listener printed a line (a test prints nothing there)', 't_b_arith', ('STOPS', 'listener: goal 1 printed'),
        change=lambda r: r.__setitem__('window', _before_stats(r['window'], 'x\n')))
    inj('sample: the golden output a line', 's_queen', ('DIFFERS', 'goal 1'),
        patch={'golden_goals': lambda p: [('x\n', 0), ('', 0)]})
    inj('sample: the golden with one goal fewer', 's_queen', ('DIFFERS', 'the golden has 1'),
        patch={'golden_goals': lambda p: [('', 0)]})
    inj('sample: the second goal\'s statistics lost', 's_queen', ('STOPS', 'listener: goal 2'),
        change=lambda r: r.__setitem__('window', _cut_second_stats(r['window'])))
    gold = PD.golden
    inj('deadlock: the golden\'s report another kind', 's_dead_11', ('DEADLOCK-DIFFERS', 'kind'),
        patch={'golden': lambda p: gold(p).replace('[suspend(HOOKoo)]', '[suspend(UNDEFoo)]')})
    inj('deadlock: the golden\'s goal another predicate', 's_dead_11', ('DEADLOCK-DIFFERS', 'predicate'),
        patch={'golden': lambda p: gold(p).replace('Goals : dead:hooked/1', 'Goals : dead:unfy/2')})
    inj('deadlock: the golden\'s merger goal another caller', 's_dead_24', ('DEADLOCK-DIFFERS', 'predicate'),
        patch={'golden': lambda p: gold(p).replace('(in dead:merge/1)', '(in dead:go/1)')})
    inj('deadlock: the Listener\'s report another kind', 's_dead_11', ('DEADLOCK-DIFFERS', 'kind'),
        change=lambda r: r.__setitem__('window', r['window'].replace(
            ' *** Deadlock occurred. [suspend(HOOKo)]', ' *** Deadlock occurred. [suspend(VOID)]', 1)))
    inj('deadlock: the Listener\'s report not there', 's_dead_11', ('SUSPENDS', 'the goal never ended'),
        change=lambda r: r.__setitem__('window', r['window'][:r['window'].rfind('[3] ') + 4]))
    return out


def _cut_second_stats(w):
    ms = list(STATS1.finditer(w))
    m = ms[-1]
    return w[:m.start()] + w[m.end():]


def _before_stats(w, text):
    m = STATS.search(w)
    return w[:m.start()] + text + w[m.start():]


def deadlock_events(n, r):
    """the model's own record of the deadlocks it reported (pimm.py
    dl_raise's `E deadlock NUM TYPE` events, kept by the Console sink
    with their instruction counts) against the outcome: none for a
    program whose outcome is not DEADLOCK*; for one that is, the first
    is the exception (11 deadlock, 12 merger_deadlock) and Type that
    the Listener's first report words"""
    ev = r.get('deadlocks')
    if ev is None:
        return ['%s: no deadlock events pinned' % n]
    if not r['outcome'].startswith('DEADLOCK'):
        return ['%s: %d deadlock(s) reported, outcome %s: %s' % (n, len(ev), r['outcome'], ev[0][1])] if ev else []
    win = r['window']
    p = PROGRAMS[n]
    k = win.find(LISTENER)
    g = win.find('[%d] ' % (goal_index(r, 0, p) - r['typed'].index('listener')), k)
    merger, _op, _k, typ, _n = pimos_deadlock(win[g:])
    want = 'E deadlock %d %d' % (12 if merger else 11, typ)
    if not ev or ev[0][1] != want:
        return ['%s: first deadlock event %s, the Listener\'s report %s' % (n, ev[0][1] if ev else None, want)]
    return []


def check(argv):
    bad = []
    for p in KLIC_TEST:
        s = (sha(klic_member(p['src']))[:16], sha(klic_member(p['oracle']))[:16])
        if s != SHAS[p['name']]:
            bad.append('%s: held sha256 %s, pinned %s' % (p['name'], s, SHAS[p['name']]))
        try:
            port_text(p)
        except ValueError as e:
            bad.append('%s: %s' % (p['name'], e))
    for p in PD.PDSS_TEST + PD.PDSS_SAMPLE:
        for f, why in PD.sha_ok(p):
            bad.append('%s: %s %s' % (p['name'], f, why))
    for p in PD.PDSS_TEST:
        n = PD.convert(PD.read(p['src']).decode('latin-1'))[1]
        if n != PD.PUT_CONSOLE.get(p['name']):
            bad.append('%s: %d put_console calls made display_console, pinned %s'
                       % (p['name'], n, PD.PUT_CONSOLE.get(p['name'])))
    for n, (base, inj) in PORT_INJECTIONS.items():
        try:
            served(PROGRAMS[base], inj)
        except (ValueError, AssertionError) as e:
            bad.append('%s: %s' % (n, e))
    with open(RESULTS) as f:
        doc = json.load(f)
    pin = doc['programs']
    if sorted(pin) != sorted(PROGRAMS) or sorted(EXPECTED) != sorted(PROGRAMS):
        bad.append('the pin, EXPECTED and the set name different programs')
    for n in sorted(pin):
        r = pin[n]
        o, d, f = derive(r, PROGRAMS[n])
        if (o, d) != (r['outcome'], r['detail']) or f.get('output') != r['output']:
            bad.append('%s: re-derived %s %r, pinned %s %r' % (n, o, d[:60], r['outcome'], r['detail'][:60]))
        if n in EXPECTED and (EXPECTED[n][0], EXPECTED[n][1]) != (r['outcome'], r.get('cause')):
            bad.append('%s: pinned %s (%s), EXPECTED %s' % (n, r['outcome'], r.get('cause'), EXPECTED[n]))
        bad += deadlock_events(n, r)
    for n, r in doc.get('port_injections', {}).items():
        o, d, _f = derive(r, PROGRAMS[n.split('@')[0]])
        if (o, d) != (r['outcome'], r['detail']) or o == 'MATCHES':
            bad.append('port injection %s: re-derived %s, pinned %s' % (n, o, r['outcome']))
    inj = compare_injections(pin) if not bad else []
    for ok, line in inj:
        print('injection ' + line)
        if not ok:
            bad.append('compare injection not as predicted')
    for b in bad:
        print('  ' + b)
    if bad:
        print('oracle suite check: FAIL')
        return 1
    counts = {}
    for r in pin.values():
        counts[r['outcome']] = counts.get(r['outcome'], 0) + 1
    print('oracle suite check: PASS (%d programs: %s; %d compare injections and %d port '
          'injections as predicted)' % (len(pin), ', '.join('%s %d' % kv for kv in sorted(counts.items())),
                                       len(inj), len(doc.get('port_injections', {}))))
    return 0


def main():
    a = sys.argv[1:]
    if not a or a[0] == '--list':
        for k, v in SETS.items():
            for p in v:
                n = PD.PUT_CONSOLE.get(p['name'], 0)
                ne = ('%d edits' % len(p['edits']) if k == 'klic' else
                      '%d put_console, %d builtin#' % (n % 1000, n // 1000) + (', shim' if p['shim'] else ''))
                print('%-12s %-14s %-24s %s%s  %s' % (k, p['name'], p['src'], ne,
                                                           ', held file served too' if p['serve_held'] else '',
                                                           ' '.join(p['goals'])))
        return 0
    if a[0] == '--run':
        run(a[1:])
        return report([a[2]])
    if a[0] == '--report':
        return report(a[1:])
    if a[0] == '--summary':
        return summary(a[1:])
    if a[0] == '--check':
        return check(a[1:])
    if a[0] == '--port':
        for fn, data in served(PROGRAMS[a[1]]):
            if fn != 'klicshim.kl1':
                sys.stdout.write(data.decode('latin-1'))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    sys.exit(main())
