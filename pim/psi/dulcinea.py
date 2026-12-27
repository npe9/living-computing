#!/usr/bin/env python3
"""dulcinea (IFS No.42, ICOT 1992): argument text generation, on PIMOS with
its SIMPOS window interface (dul/dul_if.esp) on the PSI.
Usage: psi/pimos_esp.py's docstring.  OURS."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimos_esp as P  # noqa: E402

HOME = '>sys>user>dulcinea'          # INSTALL names no directory (OURS)
SUBS = ['Bel', 'dul', 'rosi', 'rosi/meta', 'rosi/meta/Macro', 'rosi/meta/Copy',
        'rosi/meta/Share', 'rosi/meta/Common', 'sancho', 'soc1', 'soc2']
# install.com's `take"Compile" ; dfp(soc2).` then `cd"..".`: this Listener
# (V 3.600) runs a taken file's lines after the rest of the line that takes
# it, and rosi>Compile ends in the package bel, so soc2's modules would be
# compiled into bel (OBSERVED 2026-12-26).  The two commands put in the order
# the file means (OURS)
INSTALL_COM = (b'take"Compile" ; dfp(soc2).\ncd"..".', b'take"Compile".\ndfp(soc2) ; cd"..".')
# dul_if's :gett/3 waits for a line in the Dulcinea window
WAITS = ['code', 'dul_if##dul_if', 'simpos##stream']


def command(line, label):
    return [WAITS, [['keys', line]], label]


APP = P.App(
    'dulcinea', 'natural-lang/pimos/dulcinea.tar.Z', r'dul/dul_if\.esp$', 'dul_if',
    serve=[(r'^%s/[^/]+$' % d, HOME + '>' + d.replace('/', '>') + '>') for d in SUBS]
    + [(r'^(install\.com|dulcinea\.com|aliases|dul\.init|para0|para1)$', HOME + '>')],
    # INSTALL: "Take 'install.com' from KL1 listener"
    install=['cd "%s"' % HOME, 'listener', 'take"install.com".'],
    session=['cd "%s"' % HOME, 'listener'],
    # doc/manual-e 2 (take dulcinea.com), the SIMPOS window's goal (aliases:
    # demo is dul::dul:demo), then the example of the archive's FGCS'92 paper
    # (doc/fgcs92/fgcs.tex "Example"): the domain traffic, its first goal
    # must(cont=enforce(obj=two_way_lane)), the text generated; quit
    actions=[P.swept(640, 480, 1270, 930), P.typed('', 'take"dulcinea.com".', 'load'),
             P.typed('', 'dul::dul:demo.', 'demo'),
             command('dom(traffic).', 'dom_traffic'), command('gl.', 'goals'),
             command('gen(1).', 'gen_1'),
             command('take("para1").', 'para1'), command('gen(1).', 'gen_1_para1'),
             command('quit.', 'quit')],
    served={'install.com': INSTALL_COM})


if __name__ == '__main__':
    sys.exit(P.main(APP, sys.argv, __doc__))
