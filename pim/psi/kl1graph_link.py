#!/usr/bin/env python3
"""kl1graph ("PP", IFS No.7) on psi/app_link.py: a KL1 program stepped to its
termination, ppuserman.tex §7 to §7.4, and PP halted.  OURS.

    python3 psi/kl1graph_link.py live SNAP [--record TAPE] [--shots PREFIX]
    python3 psi/kl1graph_link.py replay psi/app_tapes/kl1graph_append.json

psi/kl1graph.py is the first runner (the clause editor, Figure 7.1-1's
goal, one step; the compile alone 20 minutes on ref/pimm); this one takes
its places, gates and clicks by import and runs the whole on ref/native in
20 s, the compile included.

THE GOAL.  The manual's queue (Figure 7.1-1) holds one goal, `pred`, a list
of 1 2 3 4 and the datum 100 on its two input arguments, one output argument.
PP's executor takes its clauses from the held class `clauses` (run.esp) and
has none for `pred`.  It has `append` with exactly those arguments: so the
figure's picture is drawn with the goal named `append` (OURS, the only
change), `append([1,2,3,4],100,:,C)`, which terminates.
"""
import sys

import app_link as A
import kl1graph as G

# the system menu's second row (screen.esp:460-478: run, halt, ..), as
# kl1graph.py's RUN_AT and DEFINE_CLAUSE_AT, the rows 16 dots apart
HALT_AT = (G.RUN_AT[0], G.RUN_AT[1] + 16)


def gate(name):
    return lambda psi: G.GATES[name](psi.m)


class Append(A.App):
    name = 'kl1graph'
    archive = G.ARCHIVE
    esp = r'^kl1graph/[^/]+\.esp$'
    package = G.ESP_PACKAGE
    serve = [(r'^kl1graph/[^/]+\.kl1$', None)]
    lines = G.install_lines() + G.GOAL_LINES
    screens = dict(step_1='kl1graph_14_append.png', step_3='kl1graph_15_append_step_2.png',
                   system_button_2='kl1graph_16_append_end.png')
    STEPS = 5                   # four elements, then `append([],100,:,C)`

    def actions(self):
        button = (['mouse', 'l'] + list(G.SYSTEM_BUTTON_AT), 'system_window')
        acts = [button + ('system_button', 'ppuserman.tex:38-39'),
                (['mouse', 'l'] + list(G.RUN_AT), 'system_menu', 'run', 'ppuserman.tex:320-321')]
        for j, g, what, line in G.figure_7_1_actions():
            acts.append((['keys', 'append'] if j == ['keys', 'pred'] else j, g, what, line))
        acts += [(['qmouse', 'l'] + list(G.STEP_AT), 'system_window', 'step_%d' % (i + 1), 'ppuserman.tex:337-348')
                 for i in range(self.STEPS)]
        acts += [button + ('system_button_2', 'ppuserman.tex:38-39'),
                 (['mouse', 'l'] + list(HALT_AT), 'system_menu', 'halt', 'ppuserman.tex §4')]
        return [(['click'] + j[1:] if j[0] == 'qmouse' else j, gate(g), what, line) for j, g, what, line in acts]


APP = Append()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
