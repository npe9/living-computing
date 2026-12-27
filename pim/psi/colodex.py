#!/usr/bin/env python3
"""colodex (IFS No.66, ICOT 1992): co-LODEX, the cooperative logic design
expert system, on PIMOS with its dialogue windows (FEP/demo.esp) on the
PSI.
Usage: psi/pimos_esp.py's docstring.  OURS."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimos_esp as P  # noqa: E402



def expanded(text):
    """demo.esp with its macro `fade_edaf(Goal)` expanded: the held bank
    demoMar1991_developerApr1991, its component purpose `development`,
    gives `true` for every Goal (expand/3's first clause), so the EDAF
    plot windows are not in this program.  By hand, since espc refuses the
    bank's rule (it tests a slot); comment lines are left"""
    head, bank_end, body = text.partition('class demoMar1991 with_macro demoMar1991_developerApr1991 has')
    assert bank_end and 'component purpose := development;' in head
    out, i, n = [], 0, 0
    while True:
        k = body.find('fade_edaf(', i)
        if k < 0:
            break
        j, depth = k + len('fade_edaf('), 1
        while depth:
            depth += {'(': 1, ')': -1}.get(body[j], 0)
            j += 1
        out += [body[i:k], 'true']
        i, n = j, n + 1
    assert n == 23, n
    return 'class demoMar1991 has' + ''.join(out) + body[i:]


HOME = '>sys>user>colodex'           # install names no directory (OURS)
WAITS = ['code', 'user##demoMar1991', 'simpos##stream']      # a read of its windows
DIRS = ['Agent', 'Delay', 'NJ', 'Rules', 'Sample', 'StdCells', 'Utilities']
APP = P.App(
    'colodex', 'exper-apps/pimos/colodex.tar.Z', r'/FEP/demo\.esp$', 'user',
    serve=[(r'/co-LODEX/%s/' % d, '%s>co-LODEX>%s>' % (HOME, d)) for d in DIRS],
    # install: "you can type "Directory>*.kl1" after prompt "compile>"", "(1)
    # co-LODEX -- co-LODEX/*/*.kl1": the seven directories as one compile,
    # since the modules name each other across them and the loader loads
    # nothing of a compile with an undefined module (OBSERVED: compiled one
    # directory at a time, 47 of 152 were loaded)
    install=['package:define(colodex,user)', 'setenv task:package=colodex', 'cd "%s"' % HOME]
    + ['compile([%s])' % ','.join('"co-LODEX>%s>*.kl1"' % d for d in DIRS)]
    + ['relink:package', 'unload:package(colodex,"colodex.exe")'],
    session=['package:define(colodex,user)', 'setenv task:package=colodex', 'cd "%s"' % HOME,
             'load("colodex.exe")', 'listener'],
    # readme 5(1): a sample's public goal with string_io, here exAdder8.kl1's
    # go/0; then its windows' own questions: "area := " and "time := ",
    # RETURN for the maximum each (demo.esp do/6), in the "constraint" window,
    # and q RETURN for "[detail(d)/continue(c)/quit(q)]" in "co-LODEX"
    actions=[P.swept(760, 480, 1275, 930), P.typed('', 'adder8:go.', 'go'),
             [WAITS, [['mouse', 'l', 640, 400], ['key', 13]], 'area_max'],
             [WAITS, [['key', 13]], 'time_max'],
             [WAITS, [['mouse', 'l', 200, 400], ['keys', 'q']], 'quit']],
    rewrite=expanded)


if __name__ == '__main__':
    sys.exit(P.main(APP, sys.argv, __doc__))
