#!/usr/bin/env python3
"""alignsa (IFS No.56, ICOT 1992): multiple sequence alignment by parallel
simulated annealing, on PIMOS with its colour display (dna1c.esp) on the
PSI.
Usage: psi/pimos_esp.py's docstring.  OURS."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimos_esp as P  # noqa: E402

HOME = '>sys>user>demo>SA'           # INSTALL 2(1) names no directory (OURS)
MODULES = 'energy_table,dayhoff,energy,exp_new,move,cp,io,input,sa'     # INSTALL 2(3)
PACKAGE = ["package:define('sa3.1',user)", "setenv task:package='sa3.1'"]   # setup.com
APP = P.App(
    'alignsa', 'exper-apps/pimos/alignsa.tar.Z', r'/dna1c\.esp$', 'user',
    serve=[(r'\.kl1$', HOME + '>'), (r'/setup\.com$', HOME + '>')],
    install=PACKAGE + ['cd "%s"' % HOME,
                       'compile(["cp1","dayhoff3","energy3","etable3","exp1","input3","io3",'
                       '"move_io3","sa3_1"])',
                       'relink([%s])' % MODULES, 'unload([%s],"sa3_1.exe")' % MODULES],
    session=['cd "%s"' % HOME, 'listener'],
    actions=[P.swept(680, 655, 1270, 930), P.typed('', 'take("setup.com").', 'setup'),
             P.typed('', 'sa.', 'sa'), P.typed('ENERGY', '', 'start', at=(20, 240)),
             # DEMO 3): "interruption can be done by, input "CTRL-C" and 'a'
             # [RETURN] on Listener", once the first computed alignment is
             # on the display
             [['sent', 2, 2], [['mouse', 'l', 1000, 900], ['key', 3]], 'interrupt'],
             P.typed('KL1 Listener', 'a', 'abort')])


# The same session with short runs (OURS input): DEMO's `sa.` is go/0, which
# reads LOOP = 200 and ExNum = 1000 from input.kl1 for 63 temperatures and
# calls the public goal param/5; here param/4 is called with LOOP and ExNum
# given (input.kl1's values are the user's to change, DEMO "Notes" 1-2)
SHORT = P.App(**dict(vars(APP), name='alignsa_short', actions=APP.actions[:2] + [
    P.typed('', 'sa:param({random,721},10,2,20).', 'sa_param'),
    P.typed('ENERGY', '', 'start', at=(20, 240)),
    P.typed('MONITOR', 'q.', 'monitor_quit', at=(1010, 240)),
    P.typed('ENERGY', 'y.', 'exit', at=(20, 240)),
    P.typed('Annealing Result', 'y.', 'result_exit', at=(20, 810))]))

if __name__ == '__main__':
    app = SHORT if '--short' in sys.argv else APP
    sys.exit(P.main(app, [a for a in sys.argv if a != '--short'], __doc__))
