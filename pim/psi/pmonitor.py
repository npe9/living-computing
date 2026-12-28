#!/usr/bin/env python3
"""pmonitor, the KL1 Performance Monitor (IFS, ICOT 1992), on PIMOS and
SIMPOS together.  OURS; the harness is psi/app_link.py, its commands there
(compile, live SNAP, replay TAPE):

    python3 psi/pmonitor.py live SNAP [--drive manual|figure] [--record TAPE] [--shots PREFIX]
    python3 psi/pmonitor.py replay psi/app_tapes/pmonitor_manual.json [--drive manual]

Archive: docs/nonlocal/ifs/exper-apps/pimos/pmonitor.tar.Z, read in memory
only.  Its Doc/pm.tex (Japanese) is the manual, with seven screens as
PostScript rasters.  One PE.

The drives:
  manual    pm.tex from its installation to its end: the monitor compiled
            (`take`, figure take), the user's program `primes` compiled
            through the preprocessor (figure compile), `pm:do(primes,
            primes(10,_),1)` (figure PM_init); in the Method window an item,
            then `Ref(G*G,Time)`; in the Select window (figure select) an
            item turned off and on, `[do it]`, the chart; the scroll bar's
            buttons and its menu ("actually click the buttons in the window
            and see how it moves"); `[quit]`
  figure    the chart of figure `graph`

THE FIGURE'S RUN.  The manual does not say what Doc/graph.ps shows.  Its
chart fixes it: a time axis 0..190 by 10, a legend 0 3 6 .. 29, a pattern
for each of 140 boxes.  test_pmonitor.py has the archive's simulator
(sim.kl1: every node one goal a step) written again in Python; of all
primes(N,_), N < 170, on 1..64 nodes, period 1..7, only primes(50,_), period
1, on 14 nodes or more gives it.  The
nodes are the PIMOS nodes the user's program ran on.  This drive runs on
one PE, so SIXTEEN below writes in the trace the node each goal has on 16;
the monitor itself is unchanged.
"""
import sys

import app_link as A
import esp_c_standins as E

# chart.esp gives its ten levels the colours 2..11, five pairs of
# set_color_pair/3; the manual's figure (Doc/graph.ps) is a monochrome
# display's, its ten levels five patterns, each twice: a colour pair is
# drawn as the figure's pattern of the same two levels.
# The sixth argument, 1, is the box's outline there and the bar's, one dot
# wide.
# LABEL: HELD-DERIVED (the five patterns, dot for dot from the figure);
# INFERENCE (the pair N, N + 1 is the figure's pattern N / 2)
MONO = [("\n:draw_filled_rectangle(W, X, Y, Wd, Ht, _, fix, Op) :- !,\n", """
% LABEL: OURS (body; the patterns HELD-DERIVED pmonitor Doc/graph.ps)
:set_color_pair(_, N, {{_, _, _}, {_, _, _}}) :- integer(N), N >= 0;
:draw_filled_rectangle(W, X, Y, Wd, Ht, L, fix, C) :- integer(C), C >= 2, C < 12, !,
        level(C / 2, Pt), :draw_filled_rectangle(W, X, Y, Wd, Ht, L, Pt, set);
:draw_filled_rectangle(W, X, Y, Wd, Ht, _, fix, Op) :- !,
"""), ("        pane_of(W, P), :pattern_in(P, X, Y, Wd, Ht, Pt, Op);\n:draw_filled_rectangle(W, _,", """
        pane_of(W, P), :pattern_in(P, X, Y, Wd, Ht, Pt, Op),
        rectangle(W, X, Y, Wd, Ht, L, solid, Op);
:draw_filled_rectangle(W, _,"""),
        ("\n:draw_filled_rectangle(W, X, Y, Wd, Ht, _, Pt, Op) :- :pattern(", """
:draw_filled_rectangle(W, X, Y, Wd, Ht, L, Pt, Op) :- :pattern("""), ("\nfill_pattern(fix) :- !;\n", """
level(1, sparse_dotted) :- !;
level(2, rough_dotted) :- !;
level(3, right_hatch) :- !;
level(4, dense_dotted) :- !;
level(5, fix);

fill_pattern(fix) :- !;
""")]
# the names of the two patterns that no held program names are OURS; the
# fourth is light_paint's (window_pane.esp named/3) one row on
SHADES = [("\nnamed(light_paint, 0,", """
named(sparse_dotted, 0, 16#"8888") :- !;
named(sparse_dotted, _, 0) :- !;
named(dense_dotted, 0, 16#"DDDD") :- !;
named(dense_dotted, 2, 16#"DDDD") :- !;
named(dense_dotted, _, 16#"7777") :- !;
named(light_paint, 0,""")]


# pm.kl1 do/3 with its trace's nodes written as 16 PEs would have them:
# primes.kl1 throws the k-th sift to the k-1-th answer of slb:do/1, 0, 1,
# .. round and round, and every goal but a thrown one stays with its parent;
# the trace is in the goals' order, a goal before its children.
# LABEL: OURS (the drive `figure` only)
SIXTEEN = [(b"    sim:freeze(RS, TG, TV),\n    sim:reform(TG, TV, RS, RT),",
            b"    sim:freeze(RS, TG, TV),\n    sixteen(RS, 0, RS16),\n    sim:reform(TG, TV, RS16, RT),"),
           (b"\nxterm(Term, Func, Arit, Args) :-\n    atom(Term) |", b"""
sixteen([], _, Out) :- true | Out = [].
sixteen([r(_, sift/3, GI, AG, RV, SV) | In], K, Out) :- true |
    Out = [r(CN/16, sift/3, GI, AG, RV, SV) | Out2],
    thrown(K, CN),
    sixteen(In, ~(K + 1), Out2).
otherwise.
sixteen([r(_, FA, GI, AG, RV, SV) | In], K, Out) :- true |
    Out = [r(CN/16, FA, GI, AG, RV, SV) | Out2],
    ( K > 0 -> thrown(~(K - 1), CN) ; K = 0 -> CN = 0 ),
    sixteen(In, K, Out2).

thrown(K, CN) :- K = 0 | CN = 0.
thrown(K, CN) :- K > 0 | CN := (K - 1) mod 16.

xterm(Term, Func, Arit, Args) :-
    atom(Term) |""")]

# the windows' places: method.esp, selectpm.esp, scrollpm.esp create/2 (0,
# 0), (0, 220) and (262, 0); the items' lines and the bar's switches
# (scroll_bar.esp action/5, 50 dots each) inside them
def method(line):
    return ['mouse', 'l', 90, 28 + 16 * line]


def select(line):
    return ['mouse', 'l', 60, 248 + 16 * line]


def bar(x):
    return ['click', 'l', 265 + x, 45]


LEFT, RIGHT, LARGER, SMALLER = 25, 75, 525, 575
NEXT_PAGE = ['mouse', 'r', 90, 80]


def charts(n):
    """gate: PIMOS has sent the N-th chart"""
    return lambda psi: sum(c == 5 for c, _t in psi.sent) >= n


def items(text):
    """gate: a menu has TEXT among its items"""
    return lambda psi: any(c == 2 and text in t for c, t in psi.sent)


class PMonitor(A.App):
    name = 'pmonitor'
    archive = 'exper-apps/pimos/pmonitor.tar.Z'
    esp = r'^pmonitor/[^/]+\.esp$'
    package = 'pm_device'       # chart.kl1 "pm_device##pm_chart_ctrl"
    # pm_kl1.com names chart_ctl.kl1; the archive has chart_ctrl.kl1
    serve = [(r'^pmonitor/[^/]+\.(kl1|com)$', None), (r'^pmonitor/chart_ctrl\.kl1$', 'chart_ctl.kl1')]
    standin_adds = {'standard_io_window': E.SIO_SENSE + E.SIO_FONT}
    standin_edits = {'standard_io_window': E.SIO_CREATE + E.SIO_ARC + E.SIO_TURN + E.SIO_UNITS + MONO,
                     'window_pane': SHADES + E.PANE_TURN, 'as_menu': E.MENU_SCROLL}
    # the loops of read_sense/2: Method and Select io(3), the bar io(2)
    senses = (2, 3)
    lines = ['setenv task:package=work', 'listener', 'default_package(work).', 'take("pm_kl1.com").',
             'compile("slb").', 'compile.', '!preprocess kl1 pkl1 trans,kl1_macro_expander', 'primes.kl1', '!exit']
    screens = dict(red_goal='pmonitor_1_start.png', do_it='pmonitor_2_select.png', smaller='pmonitor_3_chart.png',
                   quit='pmonitor_4_scrolled.png')
    drive = 'manual'

    def install(self, m):
        E.wrong_type_fails(m)
        m.models.update(E.QUARTER_TURN)

    def start(self, goal):
        return (['listener', 'pm:do(primes,%s,1).' % goal], None, 'do', 'pm.tex, starting the program')

    def actions(self):
        def on_bar(at, n, label):
            return (bar(at), charts(n), label, 'pm.tex, the Scroll window; scroll_bar.esp')
        info, pick = 'pm.tex, choosing the information', 'pm.tex, selecting the information'
        end = [(['check'], charts(5), 'zoomed', '')]
        return [
            self.start('primes(10,_)'),
            (method(3), items('Ref(G*G,Time)'), 'red_goal', info),
            (NEXT_PAGE, items('sift/3'), 'next_page', 'OURS (esp_c_standins.py MENU_SCROLL)'),
            (method(3), None, 'ref_g_g', info),
            (select(4), items('->'), 'item_off', pick),
            (select(0), None, 'do_it', pick),
            on_bar(SMALLER, 1, 'smaller'), on_bar(RIGHT, 2, 'right'), on_bar(LEFT, 3, 'left'),
            on_bar(LARGER, 4, 'larger'),
        ] + end + [
            (NEXT_PAGE, None, 'first_page', 'OURS'),
            (method(0), None, 'quit', 'pm.tex, the end'),
        ]


class Figure(PMonitor):
    name = 'pmonitor_figure'
    mends = {'pmonitor/pm.kl1': SIXTEEN}
    screens = dict(end='pmonitor_5_figure.png')
    drive = 'figure'

    def actions(self):
        return [
            self.start('primes(50,_)'),
            (NEXT_PAGE, items('Ref(G*G,Time)'), 'next_page', 'OURS'),
            (method(3), None, 'ref_g_g', 'figure select'),
            (select(0), items('->'), 'do_it', 'figure select'),
            (['check'], charts(1), 'chart', 'figure graph')]


APP = PMonitor()
DRIVES = {a.drive: a for a in (APP, Figure())}
if __name__ == '__main__':
    sys.exit(DRIVES[sys.argv[sys.argv.index('--drive') + 1] if '--drive' in sys.argv else 'manual'].main(sys.argv))
