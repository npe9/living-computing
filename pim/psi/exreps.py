#!/usr/bin/env python3
"""ExReps, the Experimental Reflective Programming System (IFS No.6, ICOT
1992), on PIMOS and SIMPOS together.  OURS; the harness is psi/app_link.py,
its commands there (compile, live SNAP, replay TAPE), and one more:

    python3 psi/exreps.py live SLIM [--drive ring|goodpath|mesh] [--record TAPE] [--shots PREFIX]
    python3 psi/exreps.py replay psi/app_tapes/exreps_ring.json [--drive ring]

SLIM is slim.pkl (MULTICORE.md "Quick path").  Archive: docs/nonlocal/ifs/
symbolic-proc/pimos/exreps.tar.Z, read in memory only.  Its README and
INSTALL say how to install it and nothing of how to run it (EXREPSUM.tex is
empty), so the session is read from the source: ntt92.kl1 test/3 is the one
entry (`network:test(Form,N,L)`, L a list of seven), check_halt/3 its end,
and ps.kl1 clauses/2 holds the example programs.  The published description
(Tanaka, Ohta, Matono, FUJITSU Sci. Tech. J. 26, 1, 1990, p. 86) is not
held here.

TWO PEs: ntt92.kl1:79-81 throws each abstract PE's network manager and
GHC machine to node 1 and keeps its window goal on node 0, and all of them
poll in one ring.  On one PE the ring starves the goals below it in the
goal stack (OBSERVED; VPIM's stack is a LIFO too), so this runs on
ref/native's 2-PE System (native_pim.NativePimN).

The drives, each action citing the source it is read from:
  ring      test(ring,4,_): d4queen thrown right round the ring; the PS
            window (goal `ps`), fourQueen(A) entered there, its state asked,
            the process, the PS and the abstract machine halted
  goodpath  test(ring,2,_): goodpath(a,d,X) in the PS window: five objects
            made by reflection (one `y` each), twelve channels, the paths
  mesh      test(mesh,(4,4),_): dfourQueen, thrown right and forward

THE RESULTS (no oracle is held; checked against the problem itself):
fourQueen([[3,1,4,2],[2,4,1,3]]), the two solutions of four queens; the
goodpath tree, whose paths are the simple paths from a to d in ps.kl1's
graph (test_exreps.py works both out).

What the archive names and lacks, and what stands for it:
  uni (KL1)     solve_sys.kl1:978-983 runs uni:unify_1/2 in a shoen that
                catches unification_failure; UNI below, INTERPOLATED from
                the commented-out unify/3 above it (`A=B, Result=success`)
  link (ESP)    app_standin/exreps_link.esp, RECONSTRUCTED from its use
"""
import sys

import app_link as A
import esp_c_standins as E

UNI = b""":-module uni.
:-with_macro pimos.
:-public unify_1/2.
unify_1(A,B):- true | A=B.
"""
VM_AT = (100, 100)              # the VM window (ntdp92.esp io(0,..): 400 x 200 at (0, 0))
PS_OUT_AT = (150, 350)          # the PS window's lower pane (pscl92.esp create_obj)
# pscl92.esp objmn, the PS window's menu, and mn, the process window's: the
# items' places in the stand-in's menus, OBSERVED on the screens
ENTER_AT, PS_HALT_AT = (45, 232), (115, 232)
STATE_AT, GOAL_HALT_AT, YES_AT = (427, 63), (510, 47), (625, 32)
DEBUGGER_AT = (900, 150)

VM = A.waits_in('martin##the_display')
PS_MENU = A.waits_in('martin##com')
PS_TEXT = A.waits_in('martin##com', 'simpos##pmacs_window')
GOAL_MENU = A.waits_in('martin##cwi')
ENDED = A.pimos_sent(2, 'end')


def test(form, n):
    return (['listener', 'network:test(%s,%s,[A,B,C,D,E,F,G]).' % (form, n)], A.pimos_shows('[2]'), 'test',
            'ntt92.kl1:12')


def click(at):
    return ['click', 'l'] + list(at)


class ExReps(A.App):
    name = 'exreps'
    archive = 'symbolic-proc/pimos/exreps.tar.Z'
    esp = r'^exreps/[^/]+\.esp$'
    package = 'martin'          # pssio92.kl1:17 "martin##cwi" and the rest
    nodes, poll = 2, 50
    serve = [(r'^exreps/[^/]+\.kl1$', None)]
    served_ours = {'uni.kl1': UNI}
    standin_files = ('as_scroll',)
    esp_ours = ('exreps_link',)
    standin_adds = {'standard_io_window': E.SIO_OPERATORS, 'standard_io_buffer': E.SIOB_PUTF,
                    'as_standard_io_window': E.ASIO_OPERATORS}
    standin_edits = {'as_standard_io_window': E.ASIO_PUTT, 'standard_io_window': E.SIO_LINE}
    KL1 = ['ghcm92', 'locsver', 'nm92', 'ntt92', 'order92', 'pe_pos92', 'ps', 'psio92', 'pslio92',
           'pssio92', 'pswio92', 'scrio92', 'server', 'solve_sys', 'uni']
    lines = ['setenv task:package=work', 'compile([%s])' % ','.join('"%s"' % n for n in KL1),
             'listener', 'default_package(work).']
    screens = dict(ps='exreps_1_ring.png', state='exreps_2_four_queens.png', halt_vm='exreps_3_halted.png')
    drive = 'ring'

    def install(self, m):
        E.class_objects_read(m, self.package)

    def answer(self, psi):
        """the Listener's `!! Exception (N msec)?` at a deadlock (pslio92.kl1
        io/4 leaves its last answer's stream unread, HELD-SOURCE): c, "executes
        the true goal ... and continues execution" (e-listener.tex, the
        commands at an error), once each, until the goal has ended"""
        if ENDED(psi):
            return None
        return 'c' if psi.pimos_window().count('msec)?') > len(psi.answers) else None

    def watch(self, psi):
        """the texts PIMOS sent the process windows' output panes so far"""
        return [t for c, t in psi.sent if c == 6 and t.startswith('output')]

    def actions(self):
        return [
            test('ring', 4),
            (['type'] + list(VM_AT) + ['d4queen(A).'], VM, 'd4queen', 'ps.kl1:216'),
            (['type'] + list(VM_AT) + ['ps.'], VM, 'ps', 'ps.kl1:12'),
            (click(ENTER_AT), PS_MENU, 'enter', 'coio.esp io(2, ..)'),
            (['type'] + list(PS_OUT_AT) + ['fourQueen(A).'], PS_TEXT, 'goal', 'ps.kl1:224'),
            (click(STATE_AT), A.both(GOAL_MENU, ENDED), 'state', 'pscl92.esp mn'),
            (click(GOAL_HALT_AT), GOAL_MENU, 'halt_goal', 'pscl92.esp mn'),
            (click(PS_HALT_AT), PS_MENU, 'halt_ps', 'pscl92.esp objmn'),
            (['type'] + list(VM_AT) + ['halt.'], VM, 'halt_vm', 'ntt92.kl1 check_halt/3')]


class Goodpath(ExReps):
    name = 'exreps_goodpath'
    screens = dict(yes0='exreps_4_reflect.png', end='exreps_5_goodpath.png')
    drive = 'goodpath'

    def actions(self):
        return [
            (A.DEBUGGER, None, 'debugger', 'OURS'),
            test('ring', 2),
            (['type'] + list(VM_AT) + ['ps.'], VM, 'ps', 'ps.kl1:12'),
            (click(ENTER_AT), PS_MENU, 'enter', 'coio.esp io(2, ..)'),
            (['type'] + list(PS_OUT_AT) + ['goodpath(a,d,X).'], PS_TEXT, 'goal', 'ps.kl1:312'),
        ] + [
            (click(YES_AT), A.waits_in('martin##cwo'), 'yes%d' % k, 'server.kl1 run_reflect/13') for k in range(5)
        ] + [
            # the canvas the objects are on is made hidden (pscl92.esp background
            # create/1); shown by the user, in the debugger (OURS)
            (['type'] + list(DEBUGGER_AT) + [':get_slot(#martin##background,pscanvas,W), :show(W).'], ENDED,
             'show', 'pscl92.esp background')]


class Mesh(ExReps):
    name = 'exreps_mesh'
    screens = dict(end='exreps_6_mesh.png')
    drive = 'mesh'

    def actions(self):
        return [test('mesh', '(4,4)'),
                (['type'] + list(VM_AT) + ['dfourQueen(A).'], VM, 'dfourQueen', 'ps.kl1:409')]


APP = ExReps()
DRIVES = {a.drive: a for a in (APP, Goodpath(), Mesh())}
if __name__ == '__main__':
    sys.exit(DRIVES[sys.argv[sys.argv.index('--drive') + 1] if '--drive' in sys.argv else 'ring'].main(sys.argv))
