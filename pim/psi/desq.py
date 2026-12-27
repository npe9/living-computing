#!/usr/bin/env python3
"""DESQ, a design support system by qualitative reasoning (IFS No.64, ICOT
1992), on PIMOS and SIMPOS together, and with it CONSORT (IFS No.63), its
constraint solver.  OURS; the harness is psi/app_link.py, its commands
there.

    pypy3 psi/desq.py live SNAP --record psi/app_tapes/desq.json     # 4 min
    pypy3 psi/desq.py replay psi/app_tapes/desq.json                 # 4 min

Archives: docs/nonlocal/ifs/exper-apps/pimos/desq.tar.Z and consort.tar.Z,
in memory only; consort's KL1 files are desq's, byte for byte.  The Reasoner
and the translator qucomp are ESP on the PSI; the solver is KL1 on PIMOS;
they talk in terms written as strings, through the FEP's string I/O
(user##esp_io_kl1).  INSTALL's session:

2.2 the Reasoner and Display unit compiled by esp/cmnd.comp's list into the
    package `user`, the translator by qucomp/cmnd.comp's into `qucomp` (its
    rule.esp is not in the archive: it is what the translator writes); the
    solver by comp_4p.com's compile lines, its last group comp_1p.com's
    (consort_1pe: this machine has one PE).  The unloads into `kl1>` are
    left out (the modules stay loaded).
2.3 `:new(#qucomp,Q),:qucompile(Q,"File_name",L).` on the held example,
    esp/example/dtl.exm (a diode-transistor gate whose resistor RB is the
    design parameter); it writes me:dtl.qu, the class `rule`, which is then
    compiled ((4) "Compile the translated data file", here by the library
    utility's catalogue/3).
2.4 `:make(#debug,W),:make(#exp_disp,WW).`, `:create(#create_esp_main).`, and
    in the Listener `kl1_start:start(_).`.

"Set package of Debugger to ..." has no command in the stand-in debugger:
the translator's class is typed with its package.

The memory: INSTALL asks for 32 M words on each of 4 PEs; here one PE with a
heap of 100 M cells (App.heap_limit, App.memory; OURS).

No printed result.  results() are DESQ's ranges for the circuit's states;
psi/desq_circuit.py solves the same circuit without DESQ."""
import re
import sys

import app_link as A
import fep_bridge as FB

SOURCE = 'desq/src/'


class Half(A.App):
    """the archive's files by a cmnd.comp's list"""
    archive = 'exper-apps/pimos/desq.tar.Z'
    comp = None

    def esp_members(self):
        """the files COMP names, in its order; a commented line is not one,
        nor a file the archive lacks (qucomp's rule.esp, above)"""
        m = self.members()
        text = re.sub(rb'%[^\n]*', b'', m[SOURCE + self.comp]).decode('ascii')
        names = [SOURCE + n.rstrip('.').replace('>', '/') for n in re.findall(r'"user:desq>([^"]+)"', text)]
        return [n for n in names if n in m]

    def esp_sources(self):
        out = {}
        for n in self.esp_members():
            type(self).esp = '^%s$' % re.escape(n)
            out.update(A.App.esp_sources(self))
        return out


class Qucomp(Half):
    name, package, comp = 'desq (qucomp)', 'qucomp', 'qucomp/cmnd.comp'


class Desq(Half):
    name, package, comp = 'desq', 'user', 'esp/cmnd.comp'
    # the class the translator makes, named by the Reasoner before it is there
    known = {'rule': 'user##rule'}
    heap_limit, memory = 100_000_000, 400_000_000
    serve = [(r'^desq/src/kl1_source/', SOURCE)]
    psi_files = [('>sys>user>pmpsi>dtl.exm', SOURCE + 'esp/example/dtl.exm')]
    screens = dict(end='desq_1_end.png')

    @property
    def lines(self):
        m = self.members()

        def compiles(f):
            t = re.sub(rb'%[^\n]*', b'', m[SOURCE + 'kl1_source/' + f]).decode('ascii')
            return [re.sub(r'\s+', '', x) for x in re.findall(r'compile\s*\[.*?\]\.', t, re.S)]
        interv, = compiles('interv/all_compile.com')
        return ['setenv task:package=work', 'listener'] + compiles('comp_4p.com')[:-1] + [
            interv.replace('["', '["kl1_source>interv>').replace(',"', ',"kl1_source>interv>')
        ] + compiles('comp_1p.com')

    def compile_esp(self):
        ts, rep = A.App.compile_esp(self)
        ts2, rep2 = Qucomp().compile_esp()
        rep = dict(dropped=rep['dropped'] + rep2['dropped'], refused=rep['refused'] + rep2['refused'],
                   failed={**rep['failed'], **rep2['failed']})
        return ts + ts2, rep

    def actions(self):
        def key(text, label, why):
            return (['keys', text], None, label, why)
        return [
            (A.DEBUGGER, None, 'debugger', 'INSTALL 2.3'),
            key(':new(#qucomp##qucomp,Q),:qucompile(Q,"me:dtl.exm",L).', 'qucompile', 'INSTALL 2.3 (2)'),
            key(':create(#library_utility,U),:catalogue(U,["me:dtl.qu"],I).', 'catalogue', 'INSTALL 2.3 (4)'),
            key(':make(#debug,W),:make(#exp_disp,WW).', 'displays', 'INSTALL 2.4 (2)'),
            key(':create(#create_esp_main).', 'reasoner', 'INSTALL 2.4 (3)'),
            (['listener', 'kl1_start:start(_).'], None, 'solver', 'INSTALL 2.4 (4)')]


def talk(tape):
    """[(question, answer)]: the texts the Reasoner put to the solver and
    what it answered"""
    from espc import P

    def text(b):
        return ''.join(P.ch(b[k] << 8 | b[k + 1]) for k in range(0, len(b) - 1, 2))
    asked, out = None, []
    for e in tape['exchanges']:
        for raw in e['from_psi']:
            p = FB.show(bytes.fromhex(raw))
            asked = text(p[3]) if len(p) > 3 and isinstance(p[3], bytes) else None
        for raw in e['to_psi']:
            p = FB.show(bytes.fromhex(raw))
            if list(p[2:4]) == [620, 1] and asked is not None:
                out.append((asked, text(p[4])))
    return out


BOUND = r'\s*((?:une|lne)\([^()]*\)|[^(),]+?)\s*'


def results(tape):
    """[{variable: (least, most)}], one for each state the Reasoner found,
    in its order: the solver's get_alldics answers.  A bound the value may
    come near but not have (une, lne) is given as the number; inf is None"""
    def number(s):
        s = re.sub(r'^[ul]ne\((.*)\)$', r'\1', s).strip()
        return None if s in ('inf', 'minusinf') else float(s)
    out = []
    for q, a in talk(tape):
        if q == 'get_alldics':
            out.append({v: (number(lo), number(hi)) for v, lo, _x, hi in re.findall(
                r'\((\w+),%s,%s,%s\)' % (BOUND, BOUND, BOUND), a)})
    return out


APP = Desq()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
