#!/usr/bin/env python3
"""aligndp (IFS No.55, ICOT 1992): multiple sequence alignment by
three-dimensional dynamic programming, on PIMOS with its colour display
(dna3d.esp) on the PSI.
Usage: psi/pimos_esp.py's docstring.  OURS."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimos_esp as P  # noqa: E402

HOME = '>sys>user>demo>DNA'          # INSTALL 2(1); dp_color.kl1's FNAME
MODULES = 'dp,makeGrid,p1,p2,p1_sub,p2_sub,cost,input'      # INSTALL 2(3)
APP = P.App(
    'aligndp', 'exper-apps/pimos/aligndp.tar.Z', r'/dna3d\.esp$', 'user',
    serve=[(r'\.kl1$', HOME + '>'), (r'/setup\.com$', HOME + '>')],
    install=['setenv task:package=work', 'cd "%s"' % HOME,
             'compile(["Dayhoff","P1","P1_SUB","P2","P2_SUB","dp_color","inputTDN","makeGrid"])',
             'relink([%s])' % MODULES, 'unload([%s],"DEMO_TDN.exe")' % MODULES],
    session=['setenv task:package=work', 'cd "%s"' % HOME, 'listener'],
    # DEMO 2)-3): take the setup file, gc, dp; the two RETURNs in the "New
    # Left-Under Window" (dp_color.kl1's INPUT WINDOW, at (4, 550)); q
    actions=[P.swept(640, 600, 1270, 930), P.typed('', 'take("setup.com").', 'setup'),
             P.typed('', 'gc.', 'gc'), P.typed('', 'dp.', 'dp'),
             P.typed('INPUT', '', 'start_program', at=(20, 560)),
             P.typed('INPUT', '', 'start_alignment', at=(20, 560)),
             P.typed('INPUT', 'q', 'end', at=(20, 560))])


if __name__ == '__main__':
    sys.exit(P.main(APP, sys.argv, __doc__))
