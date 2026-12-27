#!/usr/bin/env python3
"""The Strategy Management Shell, SMS (IFS No.8, ICOT 1992), on PIMOS and
SIMPOS together, on the 64 processors it was written for: the shell and its
virtual machine of 8 x 7 processors, KL1, on PIMOS; its panels, the ESP
classes taskmix##control_panel and ##display_panel, on the PSI, linked by
the FEP's string I/O.  OURS; the harness is psi/app_link.py (its commands
there), PIMOS on 64 PEs of the native emulator psi/many_pim.py (needs
~/pim-checkpoints/LINK.pkl; SNAP below is not read).

    python3 psi/strtgysh.py live SNAP --record psi/app_tapes/strtgysh.json
    python3 psi/strtgysh.py replay psi/app_tapes/strtgysh.json

Archive: docs/nonlocal/ifs/symbolic-proc/pimos/strtgysh.tar.Z, in memory
only.  INSTALL, step by step: gcompile.pl on "a conventional PROLOG system"
(SWI-Prolog in its traditional mode) makes main.kl1 and clauses.dat of
main.ghc; `key:make_clause_key` makes clauses.kl1 of clauses.dat on PIMOS;
every KL1 file compiled; display.esp and display2.esp catalogued in the
package `taskmix`; `os:boot.`.  Then the session of doc/usage.tex.

THE ORACLE: usage.tex's six screens, the PSI's own of 6 April 1992, dot for
dot (doc/images/shot0, 2, 3, 4, 10, 11).  test_strtgysh.py compares.

The mends (OURS, each a fault of the release):
- os.kl1 asks for the package `uhauha`, INSTALL says `taskmix` (its own
  commented line above has it).
- vtrans.kl1 writes `clause_db(prime,5,No,Idx,Pat) :- true | ...`, but
  vintf.kl1 make_pmode/3 calls clause_db with the arity unbound, so a task
  with any strategy but [] waits for ever, in any KL1.  The screens show
  such tasks ending.  Here `clause_db(prime,Arity,...) :- true | Arity = 5,
  ...`: the same table.

The tasks' order of ending is the machine's timing: which of them ends
first differs between runs, here and on the PSI."""
import os
import re
import subprocess
import sys
import tempfile

import app_link as A

KL1 = ['iexam', 'makenet', 'os', 'os1', 'os2', 'os3', 'os4', 'os4m', 'spec56', 'timer2', 'vcall', 'vguard', 'vintf',
       'vload', 'vmeta', 'vnoop', 'vshoen', 'vtrial', 'vunify']


class Strtgysh(A.App):
    name = 'strtgysh'
    package = 'taskmix'
    pes, insurance, vectors_single = 64, 300_000, True
    archive = 'symbolic-proc/pimos/strtgysh.tar.Z'
    esp = r'^src/ESP/.*\.esp$'
    serve = [(r'^src/KL1/', 'src/KL1/')]
    screens = {'start': 'strtgysh_1_start.png', 'three_tasks': 'strtgysh_2_three_tasks.png',
               'one_ended': 'strtgysh_3_one_ended.png', 'all_ended': 'strtgysh_4_all_ended.png',
               'six_tasks': 'strtgysh_5_six_tasks.png', 'one_of_six': 'strtgysh_6_one_of_six.png'}
    lines = ['setenv task:package=work', 'listener', 'compile["vtrans"].',
             'key:make_clause_key("clauses.dat","clauses.kl1").',
             'compile[%s].' % ','.join('"%s"' % n for n in KL1 + ['main', 'clauses'])]
    mends = {'src/KL1/vtrans.kl1': [
        (b'puttq(PName),putb(","),puttq(Arity),', b'puttq(PName),putb(",Arity"),'),
        (b'putb("No = "),', b'putb("Arity = "),puttq(Arity),putb(", "),putb("No = "),')],
        'src/KL1/os.kl1': [
        (b'            create(string#"uhauha##display_panel",SO)],', b'            create(string#"taskmix##display_panel",SO)],'),
        (b'        SD=[create(string#"uhauha##control_panel",SI),', b'        SD=[create(string#"taskmix##control_panel",SI),')]}

    def made_files(self):
        return prolog_step(self.members())

    def install(self, m):
        """the font's printed cell and the create option margin/4, as the
        1992 screens show both (basic_window.esp)"""
        import kl0 as K
        m.set_slot(K.ClassRef('simpos##basic_window'), 'font_13_cells', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##basic_window'), 'keep_margins', K.Atom('on'))

    eager = True

    def actions(self):
        """doc/usage.tex, its six screens: the start; the queens' automatic
        run, a main task and two experiments; one task ended; all ended;
        queens and primes at once, six tasks; one of them ended"""
        def b(x, row, label, gate):
            return ['click', 'l', x, row], gate, label, ''
        PRIME, QUEEN, ADD, ON, SWITCH = 712, 738, 1090, 356, 662

        def sums(want):
            """the last maps' totals of tasks x 12 PEs, WANT last"""
            return lambda psi: [sum(x) for x in maps(psi.got[:psi.drawn])][-len(want):] == want

        def said(psi, n=5):
            return psi.drawn >= n
        check = ['check']
        return [(['listener', 'os:boot.'], None, 'boot', ''),
                (check, said, 'start', ''),
                b(ADD, QUEEN, 'add_queen', said),
                b(ON, SWITCH, 'on', said),
                (check, sums([36]), 'three_tasks', ''),
                (check, sums([24]), 'one_ended', ''),
                (check, sums([12, 0]), 'all_ended', ''),
                b(ADD, PRIME, 'add_prime', None),
                (check, sums([72]), 'six_tasks', ''),
                (check, sums([60]), 'one_of_six', '')]


def text(raw):
    """the string of PIMOS's io packet RAW, '' for none"""
    import fep
    import fep_bridge as FB
    p = FB.show(raw)
    return fep.unjis(p[4]) if len(p) > 4 and isinstance(p[4], bytes) else ''


def maps(got):
    """the vmdump packets of GOT, PIMOS's to the PSI: [56 counts] each"""
    return [[int(c) for c in re.findall(r'\d+', t)] for t in map(text, got) if t.startswith('vmdump')]


# the strategies of each job by number (iexam.kl1 progs/2): the predicates
# whose goals are sent to other processors
def _strategies(a, b, c):
    return ['', a, b, c, a + ',' + b, a + ',' + c, b + ',' + c, ','.join((a, b, c))]


STRATEGIES = [_strategies('gen', 'sift', 'filter'), _strategies('queen', 'q', 'qfilter'),
              _strategies('qsort', 'partition', 'append')]


def leading(raw):
    """a pgdump packet's [(number, names)] of primes, queens and sorting;
    None for another packet"""
    t = text(raw)
    if t.startswith('pgdump'):
        return [(int(n), names) for n, names in re.findall(r'\{(\d+),\[([^]]*)\]\}', t)][:3]


def prolog_step(members):
    """INSTALL's preparation: gcompile(TargetGHCFile, OutputFile,
    ClauseDataBaseFile) in Prolog; -> the two files"""
    with tempfile.TemporaryDirectory() as d:
        for n in ('GHC/main.ghc', 'PROLOG/gcompile.pl'):
            with open(os.path.join(d, os.path.basename(n)), 'wb') as f:
                f.write(members['src/' + n])
        subprocess.run(['swipl', '--traditional', '-q', '-g',
                        "consult('gcompile.pl'),gcompile('main.ghc','main.kl1','clauses.dat'),halt"],
                       cwd=d, check=True, capture_output=True, timeout=120)
        made = {}
        for n in ('main.kl1', 'clauses.dat'):
            with open(os.path.join(d, n), 'rb') as f:
                made[n] = f.read()
        return made


APP = Strtgysh()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
