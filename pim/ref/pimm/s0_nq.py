#!/usr/bin/env python3
"""S0 of the multicore sidequest (docs/multicore_plan.md 6): KLIC 2.002's
placed N-queens, disttest/nq13.kl1, ported into PIMOS and run from the
shell's prompt on N PEs of the reference model (pimm_pe.py), pinned.

    python3 -I ref/pimm/s0_nq.py --check
        IN run_tests.sh, no checkpoint, under a second: each held source
        and oracle by its sha256 in the archive, each port edit against
        the held line it changes, and every pinned run (S0_PINS below)
        judged again by judge(): the answer the oracle's, the placement
        the DERIVED one, every PE reducing, the pins self-consistent
    python3 -I ref/pimm/s0_nq.py --check -v
        the same, and each of the judge's own injections with its FAIL lines
    python3 -I ref/pimm/s0_nq.py --pin RUN.json ...
        the records of --run --json merged into docs/s0_nq_results.json
    python3 -I ref/pimm/s0_nq.py --port NAME
        the port as served (header and all)
    pypy3 ref/pimm/s0_nq.py --run LINK.pkl [--prog NAME ...] [--n N ...]
            [--quota Q ...] [--jobs J] [--json OUT]
        A LONG RUNNER, NOT in run_tests.sh (opt-in): each (N, quota) in a
        forked process of its own (J at once, default 6): PIMOS booted on
        N PEs from M5's slim machine (m5_boot.slim; M5_CACHE keeps it),
        the port compiled at the prompt (quota 1,000,000), then the goal
        typed and run under the quota; each run judged and compared with
        its pin.  Defaults: --prog nq13, --n 1 2 4, --quota 1 1000000.
        S0_INJECT=local|zero|answer makes one fault in every run (below).

THE PROGRAMS (held: docs/nonlocal/klic-2.002.tgz, in git; ICOT Free
Software, klic-2.002/COPYRIGHT, NO WARRANTY; read from the tarball at run
time, never copied).
  nq13    disttest/nq13.kl1, 61 lines: 13-queens, the first two rows
          searched in parallel, each of the (13-1)(13-2) = 132 two-row
          prefixes numbered Num = 0, 1, .. in tree order and its subtree
          searched as one goal queen_dist/4 placed @node(Num mod NNodes)
          (NNodes from current_node/2), node 0's @lower_priority.  Oracle
          disttest/cmpdir/nqueen13.out, `73712` (the count of solutions).
  nq12    disttest/nqueen.kl1 (the program KLIC's disttest/Makefile runs
          as nqueen12/13/14 with the board size as argv), 12: Num starts
          at 1.  Oracle cmpdir/nqueen12.out, `14200`.  110 goals.
  nq8     nqueen.kl1 with 8: a run of seconds; oracle 92 DERIVED (no
          held print).
  nq14    nqueen.kl1 with 14, oracle cmpdir/nqueen14.out, 365596: about
          969M reductions (DERIVED), about 40 minutes a run under PyPy;
          run once, N=4 quota 1,000,000 (`--prog nq14 --n 4 --quota
          1000000`), not by default: 365596, 968,818,695 Listener
          reductions, 2,981 s (OBSERVED 2026-12-10), pinned; re-run
          2026-12-24 with pimm_pe.py's scheduler: 365596, 968,818,695,
          1,804 s, re-pinned (PE 0's counts moved).

THE RESOURCE PATH.  nq13 spends the Listener's grant of 100M resource
(debugger/listener/man_env.kl1:78, 50M reductions) and asks again; nq12
and nq8 never do, so only nq13 tests it.  Two OURS rules in
pimm_pe.PE.i_allow_shoen_resource_report (multi_pe.md, the S0
paragraph) were needed; since pimm_pe.py's scheduler (2026-12-24, rows
9, 20, 21: the Listener's monitor runs first by its priority) the first
applies only under PE_NATIVE_INJECT=no_prio, and nq13 no longer takes
its path.  The observations below are of 2026-12-10, before it.  OBSERVED 2026-12-10, nq13: with neither, 3 FAIL
lines on 1 PE under each quota (answer, goals left, reductions) and 5 on
2 and 4 PEs at quota 1 (also the placement and the tables); with the
first only, 4 on 2 and 4 PEs at quota 1.

THE PORTS (OURS, made by adapted() as oracle_suite.py's KLIC ports are):
  - `:- public main/0.` (nq13) or `main/1` (nqueen) after `:- module
    main.`: the held compiler aborts a module with no public declaration
    (R8);
  - `@lower_priority` -> `@priority($,-1)` (oracle_suite.py LOWER: the
    held compiler takes priority($,R), newnorm.kl1:834);
  - nqueen.kl1 line 3: `main :- unix:argv(ISL), rlib:isltoi(ISL,N),` ->
    `main(N) :-` (the board size as the goal's argument, not argv), and
    line 9: `klicio:klicio([stdout(normal([putt(N),nl]))])` ->
    `io:outstream([print(N),nl])` (nq13's own output form; the integer
    printed the same way);
  - io:outstream/1 is ref/pimm/oracle_klic_shim.kl1 (OURS: PIMOS's
    standard output of the task, shoen:raise(pimos_tag#shell,
    get_std_out,..)), served as HOME>klicshim.kl1 and compiled first.
  Placement is PIMOS's own @node(K) (the compiler's
  enqueue_goal_to_processor, multi_pe.md 1.2) and current_node/2
  (k, N): unchanged from the held text.

THE ROUTE (m6_mgtpn.py's): the System booted on N PEs and driven through
`compile`, `!package work`, `klicshim`, the port, `!exit`, `listener`,
`default_package(work).`, `statistics.` under quota 1,000,000; then the
goal typed and the System driven under the run's quota.  Every PE has
heap_limit = HEAP_LIMIT cells (OURS; PECollector at a goal switch).
The trace is a TERSE sink (pimm.TERSE, docs/speed_e1.md: the same
counts, the text of an instruction line not formatted).

JUDGED (judge(), the same on a live run and on a pin):
  - the answer: the window's output between the goal's prompt and the
    Listener's statistics is the oracle's text, byte for byte;
  - stop `nothing left to run`, no anomaly, every shoen accounted for
    (pimm_pe.shoen_accounting), the shoen tables and foster parents per
    PE after the goal as before it, no goal left waiting;
  - placement: the nodes of the queen_dist/4 goals sent @node, in order,
    are the DERIVED ones: Num mod N for Num = first..first+J-1, the 0s
    left out (those run here at the lower priority);
  - on N > 1 every PE reduces, and the reductions summed over the PEs are
    at least the DERIVED count (pimm.py counts PIMOS's own goals too);
  - the PINS (OBSERVED; the model is deterministic): the Listener's
    reductions, the query's instructions, and reductions per PE.
DERIVED counts (derived(): the clause commitments of the held program,
one a reduction, counted by a Python walk of its search; checked on the
answers: 92, 724, 14200, 73712, 365596 for 8, 10, 12, 13, 14): nq13
153,116,107 reductions, 132 goals; nq12 (from 1) 25,752,050, 110.
A lower bound: the Listener's count adds merge/2, sumNR/3, main and the
shim (INFERENCE: 1,141 more for nq13, not counted one by one).

S0_INJECT (in each forked run only; not re-run since the scheduler of
2026-12-24, whose pins moved the figures quoted), OBSERVED 2026-12-10 on nq12, N=4,
quotas 1 and 1,000,000 (`--prog nq12 --n 4 --quota 1 --quota 1000000`),
5, 5 and 1 FAIL lines a run:
  local   every Goal@node(K) made on its own PE (m6_mgtpn's `local`;
          fired 636 times): placement, a PE did not reduce, and the
          pins (Listener 25,753,119, the 1-PE figure; instructions,
          reductions per PE).  The answer stays 14200, as KL1 says
  zero    current_node gives node count 1 on every PE (fired 563 times):
          the same five (0 goals sent @node; instructions 425,010,809,
          the 1-PE run's exactly)
  answer  the port's count/3 starts at 1 (each goal's answer one high):
          the answer only ('14310', 14200 + 110 goals); every pin holds
  On nq13, N=4, quota 1,000,000, `local` (fired 652 times): the same
  five FAIL lines; the answer still 73712, the Listener's 153,117,248
  reductions the 1-PE figure.
The judge's own injections (mutations of the pins) are in check().
"""
import hashlib
import json
import os
import re
import resource
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PIM = os.path.join(HERE, '..', '..')
KLIC_TGZ = os.path.join(PIM, 'docs', 'nonlocal', 'klic-2.002.tgz')
SHIM = os.path.join(HERE, 'oracle_klic_shim.kl1')
HEAP_LIMIT = int(os.environ.get('S0_HEAP', 8 * 2 ** 20))     # S0_HEAP: a calibration knob
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text))
    sys.stdout.flush()


_held = {}


def held(path):
    """the bytes of klic-2.002/PATH (disttest/) in the held tarball"""
    if not _held:
        with tarfile.open(KLIC_TGZ) as t:
            _held.update({m.name: t.extractfile(m).read() for m in t.getmembers()
                          if m.isfile() and m.name.startswith('klic-2.002/disttest/')})
    return _held['klic-2.002/' + path]


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


PUBLIC0 = ':- public main/0.'
PUBLIC1 = ':- public main/1.'
PUBLIC_WHY = 'the held compiler aborts a module with no public declaration (R8, isblt.kl1:100-103)'
LOWER = ('@lower_priority', '@priority($,-1)',
         'KLIC @lower_priority (klic.tex "Priority") as PIMOS @priority($,-1) '
         '(e-syntax.tex "Self-relative specification"; newnorm.kl1:834), as oracle_suite.py LOWER')

PROGRAMS = {
    'nq13': dict(
        src='disttest/nq13.kl1', oracle='disttest/cmpdir/nqueen13.out', size=13, first=0,
        port='nq13_s0', goal='main:main.',
        edits=[('after', 1, PUBLIC0, PUBLIC_WHY),
               ('sub', 43, LOWER[0], LOWER[1], LOWER[2])]),
    'nq12': dict(
        src='disttest/nqueen.kl1', oracle='disttest/cmpdir/nqueen12.out', size=12, first=1,
        port='nqueen_s0', goal='main:main(12).',
        edits=[('after', 1, PUBLIC1, PUBLIC_WHY),
               ('sub', 3, 'main :- unix:argv(ISL), rlib:isltoi(ISL,N),', 'main(N) :-',
                'the board size as the goal\'s argument (KLIC: argv, disttest/Makefile '
                '`nqueen12 -pP 12`); unix:argv and rlib are KLIC\'s'),
               ('sub', 9, 'klicio:klicio([stdout(normal([putt(NumberOfResults),nl]))])',
                'io:outstream([print(NumberOfResults),nl])',
                'nq13.kl1\'s output form (io:outstream, the klicshim); an integer is '
                'written the same by putt and print'),
               ('sub', 43, LOWER[0], LOWER[1], LOWER[2])]),
}
# nq8: the nq12 port with 8, a fast run (seconds) of the same code; its
# oracle 92 is DERIVED (no held print; derived() below)
PROGRAMS['nq8'] = dict(PROGRAMS['nq12'], oracle=None, size=8, goal='main:main(8).')
# nq14: the nq12 port with 14, oracle cmpdir/nqueen14.out; about 40 min a
# run under PyPy, so run once (N=4, quota 1,000,000), not by default
PROGRAMS['nq14'] = dict(PROGRAMS['nq12'], oracle='disttest/cmpdir/nqueen14.out', size=14,
                        goal='main:main(14).')
# the held files' sha256, first 16 hex digits (--check)
SHAS = {'disttest/nq13.kl1': '52a589df5ff18565', 'disttest/nqueen.kl1': 'fe430d3039c3612b',
        'disttest/cmpdir/nqueen13.out': 'eae643511b97dc0b', 'disttest/cmpdir/nqueen12.out': '724ca8c89275edef',
        'disttest/cmpdir/nqueen14.out': '4b33a1332172ead1'}

# the port's injection `answer` (S0_INJECT): count/3 started at 1
INJECT_EDITS = {'nq13': ('sub', 47, 'count(Rs,0,NR)', 'count(Rs,1,NR)', 'INJECTION'),
                'nq12': ('sub', 47, 'count(Rs,0,NR)', 'count(Rs,1,NR)', 'INJECTION'),
                'nq8': ('sub', 47, 'count(Rs,0,NR)', 'count(Rs,1,NR)', 'INJECTION'),
                'nq14': ('sub', 47, 'count(Rs,0,NR)', 'count(Rs,1,NR)', 'INJECTION')}


def adapted(lines, edits):
    import oracle_suite
    return oracle_suite.adapted(lines, edits)


def header(p):
    h = ['%% OURS port (S0, ref/pimm/s0_nq.py; docs/multicore_plan.md 6) of KLIC 2.002',
         '%%%% %s (ICOT Free Software, klic-2.002/COPYRIGHT, NO WARRANTY), held in' % p['src'],
         '%% docs/nonlocal/klic-2.002.tgz; held lines are numbered as there.',
         '%% io:outstream/1: ref/pimm/oracle_klic_shim.kl1 (OURS).',
         '%% Every change from the held text:']
    for e in p['edits']:
        if e[0] == 'sub':
            h.append('%%%%   line %d: %s -> %s' % (e[1], e[2], e[3]))
        else:
            h.append('%%%%   after line %d: added %s' % (e[1], e[2]))
        h.append('%%%%     (%s)' % e[-1])
    return h


def port_text(p, inject=False):
    text = held(p['src']).decode('latin-1')
    assert text.endswith('\n'), p['src']
    edits = list(p['edits']) + ([INJECT_EDITS[p['name']]] if inject else [])
    return '\n'.join(header(p) + adapted(text[:-1].split('\n'), edits)) + '\n'


for _k, _p in PROGRAMS.items():
    _p['name'] = _k


def oracle(p):
    if p['oracle'] is None:
        return '%d\n' % DERIVED[p['name']][0]
    return held(p['oracle']).decode('latin-1')


# ---- DERIVED: the held program's search, counted ------------------------
def derived(size, first):
    """(solutions, goals J, reductions, the nodes of goal 0..J-1 as
    Num mod 1 placeholder) of the held program on a SIZE board: one
    reduction per clause committed, as the held clauses are written
    (generate, the parallel queen/8 and c1/10 of the first two rows,
    queen_dist/5 and /4, queen/5, c1/7, append/3, count/3); merge/2 and
    sumNR/3 (a builtin and J+1) and main are left out"""
    red = [size + 1]                    # generate/3

    def append(x):
        red[0] += len(x) + 1

    def queen5(pu, c, b):
        red[0] += 1
        if not pu:
            return 0 if c else 1
        p, u = pu[0], pu[1:]
        append(u)
        return c17(p, 1, u + c, b, b) + queen5(u, [p] + c, b)

    def c17(t, d, n, ll, b):
        while True:
            red[0] += 1
            if not ll:
                return queen5(n, [], [t] + b)
            if t == ll[0] + d or t == ll[0] - d:
                return 0
            d, ll = d + 1, ll[1:]

    sols = [0, 0]

    def queen8(cl, pu, c, b):
        red[0] += 1
        if pu:
            p, u = pu[0], pu[1:]
            append(u)
            c110(cl, p, 1, u + c, b, b)
            queen8(cl, u, [p] + c, b)

    def c110(cl, t, d, n, ll, b):
        while True:
            red[0] += 1
            if ll:
                if t == ll[0] + d or t == ll[0] - d:
                    return
                d, ll = d + 1, ll[1:]
                continue
            if cl != 2:
                return queen8(cl + 1, n, [], [t] + b)
            red[0] += 2                         # queen_dist/5, queen_dist/4
            s = queen5(n, [], [t] + b)
            red[0] += s + 1                     # count/3
            sols[0] += s
            sols[1] += 1
            return
    queen8(1, list(range(1, size + 1)), [], [])
    return sols[0], sols[1], red[0]


DERIVED = {'nq13': (73712, 132, 153116107), 'nq12': (14200, 110, 25752050), 'nq8': (92, 42, 39104),
           'nq14': (365596, 156, 968817475)}


def placement(p, n):
    """the DERIVED nodes of the queen_dist/4 goals sent @node, in order"""
    j = DERIVED[p['name']][1]
    return [k % n for k in range(p['first'], p['first'] + j) if k % n]


# ---- the pins (OBSERVED) -------------------------------------------------
# (prog, N, quota) -> the run's record as judge() reads it (answer,
# reductions per PE, the Listener's reductions, instructions, placed,
# ...); filled from a --run --json by hand, the wall time kept for the
# plan's table and never compared
S0_PINS_FILE = os.path.join(PIM, 'docs', 's0_nq_results.json')
PIN_FIELDS = ('listener_reductions', 'instructions', 'reductions')


def load_pins():
    if not os.path.exists(S0_PINS_FILE):
        return {}
    with open(S0_PINS_FILE) as f:
        return {tuple(json.loads(k)): v for k, v in json.load(f)['runs'].items()}


STATS = re.compile(r' (\d+) reductions\n (\d+) msec\n')


def output(r, p):
    """(the goal's output text, the Listener's reductions) from the
    window text after the goal was typed, or (None, None)"""
    w = r['window']
    m = STATS.search(w)
    if not m:
        return None, None
    # the goal's prompt `[3] ` was the last text before the goal was typed
    return w[:m.start()], int(m.group(1))


def judge(r, p, n, pin=None):
    """the FAIL lines of a run's record r (prog p, N PEs)"""
    bad = []
    if 'error' in r:
        return ['raised: %s' % r['error']]
    out, red = output(r, p)
    if out != oracle(p):
        bad.append('answer %r, the oracle %r' % (out, oracle(p)))
    if not r['stop'].startswith('nothing left to run'):
        bad.append('stop %s' % r['stop'])
    for k in ('anomalies', 'accounting'):
        if r[k]:
            bad.append('%s %r' % (k, r[k]))
    if r['tables'] != r['tables_before']:
        bad.append('left: homes/foster parents per PE %r, before %r' % (r['tables'], r['tables_before']))
    if r['waiting']:
        bad.append('%d goals left waiting' % r['waiting'])
    want = placement(p, n)
    if r['placed'] != want:
        bad.append('placement: %d goals sent @node, %d DERIVED; first difference at %r' % (
            len(r['placed']), len(want),
            next((i for i, (a, b) in enumerate(zip(r['placed'], want)) if a != b),
                 min(len(r['placed']), len(want)))))
    if n > 1 and not all(r['reductions']):
        bad.append('a PE did not reduce: %r' % r['reductions'])
    if sum(r['reductions']) < DERIVED[p['name']][2] or (red or 0) < DERIVED[p['name']][2]:
        bad.append('fewer reductions than DERIVED: per PE sum %d, Listener %r, DERIVED %d' % (
            sum(r['reductions']), red, DERIVED[p['name']][2]))
    if red != r.get('listener_reductions', red):
        bad.append('the record\'s Listener reductions %r are not the window\'s %r' % (
            r.get('listener_reductions'), red))
    if pin is not None:
        for k in PIN_FIELDS:
            if r.get(k) != pin.get(k):
                bad.append('pin %s: %r, pinned %r' % (k, r.get(k), pin.get(k)))
    return bad


# ---- the run ------------------------------------------------------------
INJECTED = [0]      # how often the injection fired (in the fork)


def inject(kind):
    import pimm
    import pimm_pe
    if kind == 'local':
        def node_number(self, w):
            INJECTED[0] += 1
            return self.pe
        pimm_pe.PE.node_number = node_number
    elif kind == 'zero':
        cn = pimm_pe.PE.i_current_node

        def i_current_node(self, pc, x, y, z, c16):
            nxt = cn(self, pc, x, y, z, c16)
            self.reg[y] = (pimm.INT, 1)
            INJECTED[0] += 1
            return nxt
        pimm_pe.PE.i_current_node = i_current_node
    elif kind and kind != 'answer':
        raise SystemExit('S0_INJECT: local, zero or answer')


def one_run(blob, loaded, p, n, quota):
    """in a fork: boot, compile, the goal; the record"""
    import fep as fepm  # noqa: F401
    import longrun_ipl as lr
    import m5_boot as m5
    import m6_mgtpn as m6
    import pimm
    import pimm_pe

    class Terse(lr.GoTrace):
        def many(self, c, n):
            pass
    pimm.TERSE.add(Terse)
    lr.GoTrace = Terse
    kind = os.environ.get('S0_INJECT', '')
    inject(kind)
    # the @node goals of a module compiled at the prompt (the port: its
    # queen_dist/4 is the only goal it places), told from PIMOS's own by
    # the placing code's module (pimm_pe.PE.module_base) not being one of
    # the loaded ones (PE.mods' first len(System.mods))
    prog = []
    enq = pimm_pe.PE.i_enqueue_goal_to_processor

    def i_enqueue_goal_to_processor(self, pc, x, y, z, c16):
        n0 = len(self.system.placed)
        nxt = enq(self, pc, x, y, z, c16)
        if len(self.system.placed) > n0:
            _src, k, code = self.system.placed[-1]
            if self.module_base(pimm.COD, self.load + code) not in self.mods[:len(self.system.mods)]:
                prog.append(k)
        return nxt
    pimm_pe.PE.i_enqueue_goal_to_processor = i_enqueue_goal_to_processor
    pimm.Machine.heap_limit = HEAP_LIMIT
    with open(SHIM, 'rb') as f:
        lr.add_home_file('klicshim.kl1', f.read())
    lr.add_home_file(p['port'] + '.kl1', port_text(p, kind == 'answer').encode('latin-1'))
    setup = ('compile', '!package work', 'klicshim', p['port'], '!exit', 'listener',
             'default_package(work).', 'statistics.')
    t0 = time.time()
    s, dev, stop = m6.start(blob, loaded, n, setup)
    win = ''.join(x for _d, x in dev.log)
    setup_s = time.time() - t0
    if not stop.startswith('nothing left') or '"work:: main" Loaded' not in win or not win.endswith('[3] '):
        return dict(error='setup: %s; %r' % (stop, win[-400:]))
    log0, placed0 = len(dev.log), len(s.placed)
    del prog[:]
    susp0 = sum(pe.nsusp for pe in s.pes)
    red0 = [pe.reductions for pe in s.pes]
    ins0 = [pe.tr.instructions for pe in s.pes]
    gc0 = [pe.collections for pe in s.pes]
    sent0 = dict(s.sent)
    tab0 = m5.tables(s)
    dev.script.append(('getl', p['goal']))
    t1 = time.time()
    stop = m6.drive(s, dev, quota)
    wall = time.time() - t1
    text = ''.join(x for _d, x in dev.log[log0:])
    by = {}
    for _src, k, c in s.placed[placed0:]:
        by.setdefault(c, []).append(k)
    placed = list(prog)
    r = dict(
        stop=stop, window=text[-2000:], setup_seconds=round(setup_s), seconds=round(wall),
        reductions=[pe.reductions - x for pe, x in zip(s.pes, red0)],
        instructions=[pe.tr.instructions - x for pe, x in zip(s.pes, ins0)],
        collections=[pe.collections - x for pe, x in zip(s.pes, gc0)],
        messages={pimm_pe.KIND_NAMES.get(k, k): v - sent0.get(k, 0) for k, v in sorted(s.sent.items())
                  if v != sent0.get(k, 0)},
        placed=placed, placed_codes=len(by),
        anomalies=[repr(a) for a in s.anomalies[:5]],
        accounting=[repr(a) for a in pimm_pe.shoen_accounting(s)[:5]],
        tables=m5.tables(s), tables_before=tab0,
        waiting=sum(pe.nsusp for pe in s.pes) - susp0,
        heap_limit=HEAP_LIMIT, rss_gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2),
        paths={}, injected=INJECTED[0] if kind != 'answer' else int('count(Rs,1,NR)' in port_text(p, True)))
    for pe in s.pes:
        for k, v in pe.paths.items():
            r['paths'][k] = r['paths'].get(k, 0) + v
    # goals per node: queen_dist/4 sent @node to each, node 0 the rest
    # (run there at the lower priority)
    j = DERIVED[p['name']][1]
    r['goals_per_node'] = [j - sum(1 for k in placed if k)] + [placed.count(k) for k in range(1, n)]
    _out, r['listener_reductions'] = output(r, p)
    return r


def run(argv):
    import m5_boot as m5
    link = argv[0]

    def opts(flag, conv, default):
        v = [conv(argv[i + 1]) for i, a in enumerate(argv) if a == flag]
        return v or default
    progs = opts('--prog', str, ['nq13'])
    ns = opts('--n', int, [1, 2, 4])
    quotas = opts('--quota', int, [1, 1000000])
    jobs = opts('--jobs', int, [6])[0]
    out_json = opts('--json', str, [None])[0]
    blob, loaded, _info = m5.slim(link)
    say('slim machine: %d bytes pickled; S0_INJECT=%r' % (len(blob), os.environ.get('S0_INJECT', '')))
    todo = [(pn, n, q) for pn in progs for n in ns for q in quotas]
    running, res = {}, {}
    while todo or running:
        while todo and len(running) < jobs:
            key = todo.pop(0)
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                try:
                    data = json.dumps(one_run(blob, loaded, PROGRAMS[key[0]], key[1], key[2]))
                except BaseException as e:      # noqa: B902
                    data = json.dumps(dict(error='%s: %s' % (type(e).__name__, e)))
                with os.fdopen(wfd, 'w') as f:
                    f.write(data)
                os._exit(0)
            os.close(wfd)
            running[pid] = (key, os.fdopen(rfd))
            say('started %r' % (key,))
        pid, _st = os.wait()
        if pid not in running:
            continue
        key, f = running.pop(pid)
        res[key] = json.loads(f.read() or '{"error": "no record"}')
        f.close()
        r = res[key]
        say('%r: %s' % (key, r.get('error') or 'answer %r, Listener %s reductions, %ds (setup %ds)' % (
            output(r, PROGRAMS[key[0]])[0], r['listener_reductions'], r['seconds'], r['setup_seconds'])))
    pins = load_pins()
    bad = []
    for key in sorted(res):
        r = res[key]
        p = PROGRAMS[key[0]]
        if 'error' not in r:
            say('%r: reductions per PE %r (sum %d), instructions %r (sum %d), collections %r' % (
                key, r['reductions'], sum(r['reductions']), r['instructions'], sum(r['instructions']),
                r['collections']))
            say('    messages %r; goals per node %r; injection fired %r' % (
                r['messages'], r['goals_per_node'], r.get('injected')))
        bad += ['%r %s' % (key, b) for b in judge(r, p, key[1], pins.get(key))]
        if key not in pins:
            say('%r: no pin' % (key,))
    if out_json:
        with open(out_json, 'w') as f:
            json.dump({json.dumps(list(k)): v for k, v in res.items()}, f, indent=0, sort_keys=True)
    for b in bad:
        print('FAIL', b)
    print('s0 nq: %s (%d runs)' % ('FAIL' if bad else 'PASS', len(res)))
    return 1 if bad else 0


# ---- the suite's check ---------------------------------------------------
def _answer(m):
    m['window'] = m['window'].replace('\n', ' \n', 1)       # the answer's line changed


JUDGE_INJECTIONS = (
    ('a wrong answer', _answer),
    ('a dropped answer', lambda m: m.update(window=m['window'][m['window'].index('\n') + 1:])),
    ('every goal placed on node 0', lambda m: m.update(placed=[0] * len(m['placed']))),
    ('one goal placed on the wrong node', lambda m: m['placed'].__setitem__(0, (m['placed'][0] + 1) % 4 or 1)),
    ('a PE that did not reduce', lambda m: m['reductions'].__setitem__(3, 0)),
    ('a goal left waiting', lambda m: m.update(waiting=1)),
    ('a foster parent left', lambda m: m['tables'][1].__setitem__(1, m['tables'][1][1] + 1)),
    ('the Listener reductions off by one', lambda m: m.update(listener_reductions=m['listener_reductions'] + 1)),
    ('instructions off by one', lambda m: m['instructions'].__setitem__(0, m['instructions'][0] + 1)),
    ('a stop', lambda m: m.update(stop='refused: injected')),
)


VERBOSE = False


def pin(paths):
    """merge the --run --json records in PATHS into the pins file"""
    runs = {}
    if os.path.exists(S0_PINS_FILE):
        with open(S0_PINS_FILE) as f:
            runs = json.load(f)['runs']
    for path in paths:
        with open(path) as f:
            for k, v in json.load(f).items():
                if 'error' in v:
                    raise SystemExit('%s %s: %s' % (path, k, v['error']))
                runs[k] = v
    with open(S0_PINS_FILE, 'w') as f:
        json.dump({'about': PINS_ABOUT, 'runs': runs}, f, indent=1, sort_keys=True)
        f.write('\n')
    print('pinned %d runs in %s' % (len(runs), S0_PINS_FILE))
    return 0


PINS_ABOUT = ('S0 pins (docs/multicore_plan.md 6): ref/pimm/s0_nq.py --run on pimm_pe.py from '
              'LINK.pkl, OBSERVED (pypy3, heap_limit 8M cells a PE), written by s0_nq.py --pin and '
              'judged again by s0_nq.py --check; seconds, setup_seconds and rss_gb are wall-clock '
              'measurements, never compared. LINK.pkl sha256 0f15d680de0ad506 '
              '(~/pim-checkpoints/SHA256SUMS); runs of 2026-12-10: nq12 and nq8 on the tree of '
              'commit 5b9fed7f, nq13 again after the allow rule moved from pimm.py into pimm_pe.py '
              '(every pinned field identical). Re-pinned 2026-12-24 after pimm_pe.py\'s scheduler '
              '(rows 9, 20, 21 of docs/native_full_support.md: priorities and the slit check), every '
              'run again (nq8, nq12, nq13 on 1, 2, 4 PEs under quota 1 and 1,000,000; nq14 on 4 PEs '
              'quota 1,000,000); the counts moved, the answers did not.')


def check():
    bad = []
    for path, want in SHAS.items():
        if sha(held(path)) != want:
            bad.append('held %s: sha256 %s, pinned %s' % (path, sha(held(path)), want))
    for name, p in PROGRAMS.items():
        try:
            port_text(p)
            port_text(p, True)
        except (ValueError, AssertionError) as e:
            bad.append('%s: port: %s' % (name, e))
        sols, j, red = DERIVED[name]
        if oracle(p) != '%d\n' % sols:
            bad.append('%s: the oracle %r is not the DERIVED count %d' % (name, oracle(p), sols))
        if j != (p['size'] - 1) * (p['size'] - 2):
            bad.append('%s: %d goals, not (n-1)(n-2)' % (name, j))
    # derived() re-run on the small boards (the large ones are pinned in
    # DERIVED; 13 is about a minute in CPython)
    for size, sols in ((6, 4), (8, 92)):
        if derived(size, 0)[0] != sols:
            bad.append('derived(%d) gives %r, not %d solutions' % (size, derived(size, 0)[0], sols))
    pins = load_pins()
    if not pins:
        bad.append('no pins (%s)' % S0_PINS_FILE)
    for key, r in sorted(pins.items()):
        bad += ['pin %r: %s' % (key, b) for b in judge(r, PROGRAMS[key[0]], key[1])]
    # the judge's own injections: each mutation of a pinned 4-PE record
    # must give a FAIL line.  OBSERVED 2026-12-10 (--check -v), on each of
    # the 8 pinned 4-PE runs: 1 FAIL line each, but 3 for a PE that did
    # not reduce (that, the DERIVED floor, the per-PE pin) and 2 for the
    # Listener reductions (the window's, the pin)
    for key, r in sorted(pins.items()):
        if key[1] != 4:
            continue
        p = PROGRAMS[key[0]]
        for what, mut in JUDGE_INJECTIONS:
            m = json.loads(json.dumps(r))
            mut(m)
            got = judge(m, p, key[1], r)
            if VERBOSE:
                print('judge injection %r %s: %d FAIL lines: %s' % (key, what, len(got), '; '.join(got)[:300]))
            if not got:
                bad.append('pin %r: the judge misses %s' % (key, what))
    for b in bad:
        print('FAIL', b)
    print('s0 nq check: %s (%d pinned runs judged)' % ('FAIL' if bad else 'PASS', len(pins)))
    return 1 if bad else 0


def main(argv):
    if argv[1:2] == ['--check']:
        global VERBOSE
        VERBOSE = '-v' in argv
        return check()
    if argv[1:2] == ['--pin']:
        return pin(argv[2:])
    if argv[1:2] == ['--port']:
        sys.stdout.write(port_text(PROGRAMS[argv[2]]))
        return 0
    if argv[1:2] == ['--derive']:
        for size, first in ((8, 0), (10, 0), (12, 1), (13, 0), (14, 1)):
            print(size, first, derived(size, first))
        return 0
    if argv[1:2] == ['--run'] and len(argv) > 2:
        return run(argv[2:])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
