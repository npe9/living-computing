#!/usr/bin/env python3
"""MENDELS's printed Robot set (TR-792 p.24 Fig. 8; the owner's decision
2026-12-29, "adopt"; psi/readme/mendels_drives.md "The Robot set").

    python3 -I psi/test_mendels_robot.py

The drive (psi/mendels_drive.py actions, after the scripted picks): the
Robot net drawn in the graphic editor (manual.j §4 (1) [2]), registered as
'Robot', expanded, then the TSL phase (§4 (3)) with the printed domain and
formulas typed, doit, and the TSL window's save to Robot.tsl.

LABELS
  PRINTED (TR-792 p.24 Fig. 8, MENDELS ZONE Ver. 5.0, read on the page image
  at 400 dpi 2026-12-29): the object name Robot (LIBRARY pane, the name field
  `>Robot`); the EXTERN pane's six names inport!, outport?, get_e, get_r,
  put_d, put_e, so get_r/put_e/get_e/put_d are external methods; the method
  names in, out, r_to_e, e_to_d; the place names sleep (a state with the
  one token), resist, arm, exposure, development; the domain line
  `domain([in, get_r, put_e, get_e, put_d, out])`; the three formulas
  `□ ◇ (get_r∨put_e∨get_e∨put_d)`, `□ (in⇒ ¬in∪out)`, `□ (out⇒ ¬out∪in)`;
  the file name Robot.tsl.
  INFERENCE (the net's topology): on the page resist, arm, exposure and
  development are SUBPROCESSES (large circles with their names inside, the
  LIBRARY's resist/arm/exposure/development, joined to Robot's external
  methods by dotted synchronous lines, TR-792 p.6); their bodies are not on
  the page (TR-741 p.10 Fig. 6 draws an earlier, Ver. 4.0 Robot's
  subprocesses).  Here they are drawn FLAT, as state elements: in takes
  sleep to resist, r_to_e resist to exposure, e_to_d exposure to development,
  out development to sleep; the arm's four methods move the one token
  resist -> arm -> exposure -> arm -> development (get_r, put_e, get_e,
  put_d); inport! feeds in, out feeds outport?.  The arcs and places on the
  screen are ours (positions follow the figure's layout).
  INFERENCE: the title `Robot system` (the LIBRARY row prints `Robot sy`, cut).
  INFERENCE: 'Robot' typed quoted: the held object-name check (bind_win.esp
  check_atom/1, after gett/2) refuses the variable Robot (OBSERVED:
  "ERR: 'Robot' not match").

FINDING (OBSERVED, robot.json): with formulas 2 and 3 as printed (no ○), the
held tableau on PIMOS returns an empty automaton (tab_to_main.std:
methods([]), omega_nodes([])), and MENDELS writes `WAR: TSL graph data not
exist`: at the instant `in` fires, `¬in∪out` needs `out` at that same
instant, which one firing per step never gives, so `in` can never fire and
`□◇(get_r ∨ ...)` cannot hold.  The printed screen (taken before doit)
shows the input only.
ROBOT_NEXT: formulas 2 and 3 in TR-500 p.10's printed form for "t1 and t2
fire alternately", `□(t1⊃○(¬t1Ut2))∧□(t2⊃○(¬t2Ut1))` (read on the page image
2026-12-29), with t1 = in, t2 = out: the tableau gives a 5-state automaton
(NEXT_AUTOMATON), graph draws it, mdl makes it part of the program
(the arbiter states $e1..$e5, or-methods for out and get_e).

Injections, OBSERVED 2026-12-29 (tools/injections/mendels_robot.json,
tools/inject_run.py), 1 of 1 caught:
  two_byte_operator_in_a_name (esp_reader.tokens_ops reads `¬in` as one
    atom): test_next_run, test_printed_run
  Tried and NOT caught, dropped: coordinator.esp's first click acting (the
  double save click; the tape replays leniently, the frame still matched).
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mendels_drive as D  # noqa: E402
import windev  # noqa: E402
from test_mendels_drive import SCREENS, written, pane_rows, jis_chars  # noqa: E402

ROBOT_TAPE = os.path.join(HERE, 'mendels_tapes', 'robot.json')
ROBOT_NEXT_TAPE = os.path.join(HERE, 'mendels_tapes', 'robot_next.json')

# the elements: (create-menu row, name, x, y); rows of bind_win.esp:15-23:
# 0 extern_port, 1 extern_method, 3 method, 5 state.  The places follow the
# printed figure's layout in our pane (OURS positions; `in` 120 dots below
# inport!, as a nearer place is refused: `ERR: error position`, OBSERVED)
ELEMENTS = [(0, 'inport!', 420, 130), (3, 'in', 420, 250), (5, 'sleep', 900, 160),
            (5, 'resist', 420, 380), (5, 'arm', 700, 280), (1, 'get_r', 560, 330),
            (1, 'put_d', 850, 330), (3, 'out', 1080, 280), (5, 'development', 1000, 460),
            (1, 'put_e', 560, 480), (1, 'get_e', 780, 470), (3, 'r_to_e', 420, 560),
            (5, 'exposure', 680, 630), (3, 'e_to_d', 880, 630), (0, 'outport?', 1150, 680)]
# the arcs, source -> target (INFERENCE, the flat reading in the head)
ARCS = [('inport!', 'in'), ('sleep', 'in'), ('in', 'resist'), ('resist', 'r_to_e'), ('r_to_e', 'exposure'),
        ('exposure', 'e_to_d'), ('e_to_d', 'development'), ('development', 'out'), ('out', 'sleep'),
        ('out', 'outport?'), ('resist', 'get_r'), ('get_r', 'arm'), ('arm', 'put_e'), ('put_e', 'exposure'),
        ('exposure', 'get_e'), ('get_e', 'arm'), ('arm', 'put_d'), ('put_d', 'development')]


def net_actions():
    """the drive's first part.  A link (graph_win.esp's element menu, row 1
    `link`) from a state asks whether the state is the method's input or
    output (graph_sel.esp read_link_io/4, a menu `input output exit`):
    `output` (row 1) when the state is the arc's source, `input` (row 0)
    when it is the target (OBSERVED on the arrowheads); a port or a method
    asks nothing.  Last, sleep's set_init (stat menu row 4) gives it the
    token (graph_win.esp set_data/1, reverse_state_data/2)"""
    at = {n: (k, x, y) for k, n, x, y in ELEMENTS}
    acts = []
    for i, (k, n, x, y) in enumerate(ELEMENTS):
        acts += ([] if i == 0 else [('bind', 'create')]) + [('popup', k), ('type', n), ('graphic', x, y)]
    for a, b in ARCS:
        ga, gb = ('graphic',) + at[a][1:], ('graphic',) + at[b][1:]
        if at[a][0] == 5:
            acts += [ga, ('popup', 1), ('popup', 1), gb]
        elif at[b][0] == 5:
            acts += [ga, ('popup', 1), gb, ('popup', 0)]
        else:
            acts += [ga, ('popup', 1), gb]
    return acts + [('graphic',) + at['sleep'][1:], ('popup', 4)]


ROBOT_NET = net_actions()
# registered as PORT_REGISTER is (test_mendels_drive): BIND exit, Top Menu
# bind, BIND utility's reduce; the object name, the title; two RETURNs (the
# recorded drive; PORT_REGISTER has one, and which reader takes the second
# is not traced: the replay gives every exchange either way, OBSERVED
# only with both); then the circle 'Robot' expanded (subobj menu row 3)
ROBOT_REGISTER = ROBOT_NET + [('bind', 'exit'), ('top', 'bind'), ('bind', 'utility'), ('popup', 0),
                              ('popup', 0), ('type', "'Robot'"), ('type', 'Robot system'), ('type', ''),
                              ('type', ''),
                              ('graphic', 808, 418), ('popup', 3), ('popup', 0)]
PRINTED_DOMAIN = 'domain([in,get_r,put_e,get_e,put_d,out])'
PRINTED_FORMULAS = ['□◇(get_r∨put_e∨get_e∨put_d)', '□(in⇒¬in∪out)', '□(out⇒¬out∪in)']
NEXT_FORMULAS = PRINTED_FORMULAS[:1] + ['□(in⇒○(¬in∪out))', '□(out⇒○(¬out∪in))']
SPC_APPEND = [('click', 60, 766), ('popup', 0), ('popup', 1)]


def tsl_actions(formulas):
    return ROBOT_REGISTER + [('top', 'tsl'), ('popup', 0), ('tsl', 0), ('popup', 0), ('popup', 1),
                             ('type', PRINTED_DOMAIN), ('type', '')] + SPC_APPEND + [
        ('type', f) for f in formulas] + [('type', ''), ('tsltitle', 'doit')]


ROBOT_DOIT = tsl_actions(PRINTED_FORMULAS)
# `ok.` at reduce.esp's `ok?` in the "MENDEL Program Adjustment" window
# (OURS, as CONSTRAIN); the automaton is empty, so no display menu; the
# TSL window's save given TWICE: that window is removed after `ok.`, so no
# window is selected and the first click only selects (the coordinator
# rule SAVE's double tsl click meets, test_mendels_drive SAVE; OBSERVED: one
# click, and `Robot.tsl` reached no prompt)
ROBOT = ROBOT_DOIT + [('type', 'ok.'), ('tsltitle', 'save'), ('tsltitle', 'save'), ('type', 'Robot.tsl')]
ROBOT_NEXT_DOIT = tsl_actions(NEXT_FORMULAS)
# `ok.` at reduce.esp's `ok?` (as CONSTRAIN), graph, mdl, exit; the Top
# Menu's tsl twice (SAVE's selecting click), save
ROBOT_NEXT = ROBOT_NEXT_DOIT + [('type', 'ok.'), ('popup', 0), ('popup', 1), ('popup', 2),
                                ('top', 'tsl'), ('top', 'tsl'), ('tsltitle', 'save'), ('type', 'Robot.tsl')]

# each step's stop and frame (OBSERVED 2026-12-29), and its screen
NET_STOP = 'waits: mendel##mendel_window < mendel##piping'
NET_FRAME = ('2d88da98fafd3f95938d8af417ec570cc327e907483a655affaafa026c6311ff', 183812)
NET_PNG = os.path.join(SCREENS, 'mendels_robot_net.png')
REGISTER_FRAME = ('646cbc116b6342d0c144454ea8434bdcc985ebe0ed0f622875aa997ffabc28da', 179010)
# after doit: reduce.esp's `ok?` in "MENDEL Program Adjustment" (the
# tableau's steps listed), every process waiting for the keys
DOIT_STOP = 'waits: no process is ready: <simpos##process> is suspended'
DOIT_FRAME = ('4e2076a30d3078f00db156e5bdc4ce98e43e45bcbd9518c8ba58330c4a431537', 172243)
DOIT_PNG = os.path.join(SCREENS, 'mendels_robot_adjust.png')
ROBOT_STOP = 'waits: mendel##mendel_window < mendel##tsl_input'
ROBOT_FRAME = ('6dde235ae963c7779c9bba415f862ea150d76638f40b614a31cc72bec547ec9c', 177015)
ROBOT_PNG = os.path.join(SCREENS, 'mendels_robot_tsl.png')
# the printed panes (TR-792 p.24): EXTERN's rows, and the TSL panes' text
# as the page prints it (the rows break where our narrower font_13
# stand-in's pane breaks them: psi/readme/mendels_drives.md "FINDING, the
# default font's width")
EXTERN_ROWS = ['inport!', 'outport?', 'get_e', 'get_r', 'put_d', 'put_e']
SPC_ROWS = ['□ ◇ (get_r∨put_e∨get_e∨put_d)', '□ (in⇒ ¬in∪out)', '□ (out⇒ ¬out∪in)']
DOMAIN_ROWS = ['domain([in,get_r,put_e,get_e,put_d,out])', '    ut_e,get_e,put', '    _d,out])']
LIBRARY_ROW0 = 'Robot      c Robot system'
ROBOT_WRITTEN = {
    'main_to_tab.tsl.1': ("ptl.<000a>atomic_propositions([in,get_r,put_e,get_e,put_d,out]).<000a>"
                          "formulas(['**'('<>'('###'(get_r,'###'(put_e,'###'(get_e,put_d))))),"
                          "'**'((in=>'$'('~~'(in),out))),'**'((out=>'$'('~~'(out),in)))]).<000a>"),
    # the FINDING: no automaton
    'tab_to_main.std.1': 'omega_automaton. <000a>methods([]). <000a>start_node(1). <000a>omega_nodes([]). <000a>',
    'fmnet.tsl.1': ('rules([<000a>       m(r_to_e,[0,1,0,0,0],<000a>                    [0,0,0,0,1]),<000a>'
                    '       m(e_to_d,[0,0,0,0,1],<000a>                    [0,0,0,1,0]),<000a>'
                    '       m(get_r,[0,1,0,0,0],<000a>                    [0,0,1,0,0]),<000a>'
                    '       m(put_d,[0,0,1,0,0],<000a>                    [0,0,0,1,0]),<000a>'
                    '       m(put_e,[0,0,1,0,0],<000a>                    [0,0,0,0,1]),<000a>'
                    '       m(get_e,[0,0,0,0,1],<000a>                    [0,0,1,0,0]),<000a>'
                    '       m(in,[1,0,0,0,0],<000a>                    [0,1,0,0,0]),<000a>'
                    '       m(out,[0,0,0,1,0],<000a>                    [1,0,0,0,0])<000a>   ]).<000a><000a>'
                    'initmarking([1,0,0,0,0]).'),
}
ROBOT_MDL_HEAD = ("object  'Robot'([get_r,put_d,put_e,get_e],[inport],[outport]);<000a><000a>dec<000a>"
                  "        fmethods([]);<000a>        states([sleep,resist,arm,development,exposure],[sleep]);")
ROBOT_TSL_FILE = ('domain([in,get_r,put_e,get_e,put_d,out])<000a><2222> <217e> (get_r<224b>put_e<224b>get_e'
                  '<224b>put_d)<000a><2222> (in<224d> <224c>in<2240>out)<000a><2222> (out<224d> <224c>out<2240>in)')
ROBOT_EXCHANGES = 384
ROBOT_INSTRUCTIONS = 11814161
LIVE_STOP = 'would suspend: no process is ready: <simpos##process> is suspended'

N_NEXT = len(ROBOT_NEXT_DOIT)
NEXT_STEPS = [
    (ROBOT_NEXT[:N_NEXT + 2], 'waits: mendel##tsl_interface',
     ('57cc4df41fecefc1c40aba56c972cc4d5490eebaaad953519421848c15c2add4', 181221),
     os.path.join(SCREENS, 'mendels_robot_graph.png')),
    (ROBOT_NEXT[:N_NEXT + 3], 'waits: mendel##tsl_interface',
     ('ac7274678bc46d1d6e15ce61541458da5c7f7974eb548fd186ba16e9c5095913', 189033),
     os.path.join(SCREENS, 'mendels_robot_mdl.png')),
    (ROBOT_NEXT, 'waits: mendel##mendel_window < mendel##tsl_input',
     ('a52c3e1bac4dfa5242139ad6039614b9bc86579954b680c828faeb22f203f201', 176988), None),
]
NEXT_AUTOMATON = ('omega_automaton. <000a>methods([put_e,get_e,get_r,in,out,put_d]). <000a>start_node(1). <000a>'
                  'omega_nodes([3,4,1,5,2]). <000a>e(3,1,out). <000a>e(3,2,get_e). <000a>e(2,3,put_e). <000a>'
                  'e(4,1,out). <000a>e(4,2,get_e). <000a>e(4,2,get_r). <000a>e(1,4,in). <000a>e(5,1,out). <000a>'
                  'e(2,5,put_d). <000a>')
NEXT_MDL = ["states([sleep,resist,arm,development,exposure,'$e1','$e2','$e3','$e4','$e5'],[sleep,'$e3']);",
            "method(in,[sleep,'$e3'],[resist,'$e2'],[],[],[inport(A)],[],nor):-",
            "ormethod(or1,['$out_1','$out_2','$out_3'],out);",
            "ormethod(or2,['$get_e_1','$get_e_2'],get_e);"]
NEXT_EXCHANGES = 391
NEXT_INSTRUCTIONS = 12320609


def files(m):
    return {n.split('>')[-1]: t for n, _sz, t in written(m)}


class Robot(unittest.TestCase):
    def frame_is(self, psi, frame, png):
        fr = windev.device(psi.m).frame
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), frame)
        if png:
            with open(png, 'rb') as f:
                self.assertEqual(windev.png_bytes(fr), f.read())

    def test_net(self):
        # the net drawn on doc.json (the PSI alone: PIMOS is not asked);
        # EXTERN lists the printed six names in the printed order
        sig, given, psi = D.run(ROBOT_NET)
        self.assertEqual((sig, given), (NET_STOP, len(ROBOT_NET)))
        self.frame_is(psi, NET_FRAME, NET_PNG)
        self.assertEqual([jis_chars(r).rstrip() for r in pane_rows(psi.m, 'port_window')], EXTERN_ROWS)

    def test_printed_run(self):
        # robot.json: registered and expanded; the printed domain and
        # formulas typed; doit; `ok.`; the FINDING; saved as Robot.tsl
        sig, given, psi = D.run(ROBOT_REGISTER, ROBOT_TAPE)
        self.assertEqual((sig, given), (NET_STOP, len(ROBOT_REGISTER)))
        self.frame_is(psi, REGISTER_FRAME, None)
        sig, given, psi = D.run(ROBOT_DOIT, ROBOT_TAPE)
        self.assertEqual((sig, given), (DOIT_STOP, len(ROBOT_DOIT)))
        self.frame_is(psi, DOIT_FRAME, DOIT_PNG)
        sig, given, psi = D.run(ROBOT, ROBOT_TAPE)
        self.assertEqual((sig, given), (ROBOT_STOP, len(ROBOT)))
        self.assertIsNone(psi.diverged)
        self.assertEqual(psi.unanswered, [])
        self.frame_is(psi, ROBOT_FRAME, ROBOT_PNG)
        rows = {w: [jis_chars(r).rstrip() for r in pane_rows(psi.m, w)]
                for w in ('port_window', 'spc_window', 'domain_window', 'parts_window')}
        self.assertEqual(rows['port_window'], EXTERN_ROWS)
        self.assertEqual(rows['spc_window'], SPC_ROWS)
        self.assertEqual(rows['domain_window'], DOMAIN_ROWS)
        self.assertEqual(rows['parts_window'][0], LIBRARY_ROW0)
        got = files(psi.m)
        for k, v in ROBOT_WRITTEN.items():
            self.assertEqual(got[k], v, k)
        self.assertTrue(got['Robot.mdl.1'].startswith(ROBOT_MDL_HEAD))
        self.assertEqual(got['Robot.tsl.1'], ROBOT_TSL_FILE)

    def test_printed_tape(self):
        # robot.json, PIMOS live from PROMPT.pkl with ROBOT: doc.json's
        # exchanges to the drive's first PIMOS packet (124, OBSERVED)
        with open(ROBOT_TAPE) as f:
            tape = json.load(f)
        with open(D.TAPE) as f:
            doc = json.load(f)
        self.assertEqual(tape['route'], 'doc')
        self.assertEqual([tuple(a) for a in tape['actions']], ROBOT)
        self.assertEqual(len(tape['exchanges']), ROBOT_EXCHANGES)
        self.assertEqual(tape['exchanges'][:124], doc['exchanges'][:124])
        r = tape['result']
        self.assertEqual((r['instructions'], r['stop']), (ROBOT_INSTRUCTIONS, LIVE_STOP))
        self.assertEqual((r['screen']['sha256'], r['screen']['dots']), ROBOT_FRAME)

    def test_next_run(self):
        # robot_next.json: formulas 2 and 3 in TR-500's alternation form;
        # the automaton drawn (graph), made part of the program (mdl)
        for acts, stop, frame, png in NEXT_STEPS:
            with self.subTest(n=len(acts)):
                sig, given, psi = D.run(acts, ROBOT_NEXT_TAPE)
                self.assertEqual((sig, given), (stop, len(acts)))
                self.assertIsNone(psi.diverged)
                self.frame_is(psi, frame, png)
        got = files(psi.m)
        self.assertEqual(got['tab_to_main.std.1'], NEXT_AUTOMATON)
        for line in NEXT_MDL:
            self.assertIn(line, got['$current.mdl.1'].replace('<000a>', '\n'))

    def test_next_tape(self):
        with open(ROBOT_NEXT_TAPE) as f:
            tape = json.load(f)
        with open(ROBOT_TAPE) as f:
            printed = json.load(f)
        self.assertEqual([tuple(a) for a in tape['actions']], ROBOT_NEXT)
        self.assertEqual(len(tape['exchanges']), NEXT_EXCHANGES)
        # the same exchanges as the printed run's to the formulas
        self.assertEqual(tape['exchanges'][:345], printed['exchanges'][:345])
        self.assertEqual(tape['result']['instructions'], NEXT_INSTRUCTIONS)


if __name__ == '__main__':
    unittest.main()
