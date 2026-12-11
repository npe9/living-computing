#!/usr/bin/env python3
"""kl1graph (IFS No.7, "PP", ICOT 1992): the graphical KL1 programming
environment, on PIMOS and SIMPOS together, the second application after
MENDELS (psi/mendels.py) on the same machinery.  OURS.

    python3 -I psi/kl1graph.py install PROMPT.pkl OUT.pkl [--budget N]
        README:21-24 / INSTALL:6-8 / ppuserman.tex:19-27 step 1: the
        twelve .kl1 compiled by PIMOS's own compiler on ref/pimm/pimm.py,
        from the shell's prompt (the IFS sweep's route, ifs_sweep.py
        run_row: the files served as home files, `setenv
        task:package=work` then `compile([...])` typed); the machine
        saved back at the prompt to OUT.pkl (about 1.1 GB, not in git),
        with the compiler's window in OUT.pkl.json
    python3 -I psi/kl1graph.py compile
        step 2: the eight .esp "catalogued" (espc.py compiles them as one
        unit into the package `user`, the package window.kl1:16 names);
        the dropped and refused items listed
    python3 -I psi/kl1graph.py live COMPILED.pkl [--record TAPE] [--png FILE] [--budget N]
        ppuserman.tex:29-32: the goal `pp:pp` typed to PIMOS (from
        COMPILED.pkl, the install's machine), the ESP half on the PSI
        (psi/kl0.py), linked by the FEP's string I/O as MENDELS is
        (mendels.PimSide's bridge, by import); then the manual's
        procedures as scripted clicks (ACTIONS below): the clause of
        §5-6, `run`, Figure 7.1-1's goal drawn in the queue window, the
        held demo_app goal, and two presses of the step button
    python3 -I psi/kl1graph.py replay TAPE [--png FILE] [--shots DIR]
        the PSI side alone, fed PIMOS's packets from TAPE

Third-party files: the archive (docs/nonlocal/ifs/symbolic-proc/pimos/
kl1graph.tar.Z, IFS_MANIFEST.md) is read in memory only
(ifs_sweep.archive); nothing from it is written to the repository.
"""
import json
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

ARCHIVE = 'symbolic-proc/pimos/kl1graph.tar.Z'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# -- step 1: the KL1 half compiled by PIMOS ------------------------------------

# The package: README and ppuserman.tex name none.  PIMOS refuses a
# compile into the login's package pimos (`module registration error`,
# the IFS sweep's WORK, ifs_rows.py), so the sweep's `work` (OURS).
PACKAGE_LINE = 'setenv task:package=work'
KL1_FILES = ['exec', 'file', 'map', 'model', 'position', 'pp', 'program', 'q_map',
             'q_model', 'q_position', 'q_program', 'window']


def install_lines():
    """the lines typed at the shell (README:22 "Compile all files with
    suffix 'kl1' to KL1 code": one compile/1 of all twelve, the sweep's
    {KL1})"""
    return [PACKAGE_LINE, 'compile([%s])' % ','.join('"%s"' % n for n in KL1_FILES)]


def install(pkl, out, budget=2_000_000_000, lines=None):
    """PROMPT.pkl -> the machine after the compile, at the shell's
    prompt again, saved to OUT (longrun_ipl.save_prompt's form, so
    lockstep_shell.load and mendels.PimSide take it)"""
    import ifs_sweep as X
    import lockstep_shell as ls
    import longrun_ipl as L
    m, loaded, info, kind = ls.load(pkl)
    assert kind == 'prompt'
    m.ahead = False
    m.heap_limit = X.HEAP_LIMIT
    m.gc_paths = None
    row = X.ROWS['kl1graph']
    served = X.serve(row)
    assert sorted(n[:-4] for n in served if n.endswith('.kl1')) == KL1_FILES, served
    X.install_listing()
    log0 = len(m.fep.log)
    sink = X.Capped(budget)
    t = time.time()
    try:
        _o, _e, stop, dev = ls.play(m, loaded, kind, lines or install_lines(), sink)
    except X.Budget as e:
        stop, dev = 'BUDGET: %s' % e, m.fep
    win = ''.join(x for _d, x in dev.log[log0:])
    res = dict(stop=str(stop), instructions=sink.instructions, seconds=round(time.time() - t),
               window=win, typed=install_lines())
    say('install: %s, %d instructions, %d s' % (stop, sink.instructions, res['seconds']))
    with open(out + '.json', 'w') as f:
        json.dump(res, f, indent=1)
    if not str(stop).startswith('nothing left to run'):
        return res
    # saved as longrun_ipl.save_prompt saves (the device's file server,
    # lister and script are not pickled; mendels.PimSide gives them back)
    tr, m.tr = m.tr, None
    of, dev.open_file = dev.open_file, None
    ld, dev.list_dir = getattr(dev, 'list_dir', None), None
    dev.script = []
    extra = {k: v for k, v in list(vars(dev).items()) if callable(v) and not isinstance(v, type)}
    for k in extra:
        delattr(dev, k)
    info = dict(info, prompt=dict(instructions=tr.instructions, steps=m.steps,
                                  kl1graph_install=dict(instructions=sink.instructions)))
    with open(out, 'wb') as f:
        L._pickler(f).dump((m, loaded, info))
    say('saved %s' % out)
    return res


def compile_report(res):
    """the compiler's window -> {module: 'ok' | first error line}"""
    out, cur = {}, None
    for ln in res['window'].splitlines():
        if ln.startswith('Compile File :'):
            cur = ln.rsplit('>', 1)[1].split('.kl1')[0]
            out[cur] = None
        elif cur and ln.startswith('Compile Succeeded'):
            out[cur] = 'ok'
        elif cur and out[cur] is None and ('!ERROR!' in ln or 'Failed' in ln):
            out[cur] = ln.strip()
    return out


# -- step 2: the ESP half ("catalogued") ---------------------------------------

# The package of the ESP classes: window.kl1:16 asks PIMOS's string_io for
# `create(string#"user##pp_window_mnger", ..)`, so the PSI's
# pimos_string_io_invoker looks the class up in the package `user`
# (HELD-SOURCE); README:23 "Catalogue all files with suffix 'esp' to SIMPOS
# Librarian" names none.
ESP_PACKAGE = 'user'


def esp_sources():
    """{base name: text} of the archive's eight .esp files, in memory"""
    import ifs_sweep as X
    from espc import esplex
    out = {}
    for n, raw in sorted(X.archive(ARCHIVE).items()):
        if n.endswith('.esp'):
            out[os.path.basename(n)], _e = esplex.decode(raw)
    return out


def compile_esp():
    """The eight files compiled as one unit into ESP_PACKAGE (mendels.
    compile_package's way: nothing dropped silently).  -> (templates,
    report)"""
    import espc
    defs, dropped = [], []
    for name, text in esp_sources().items():
        d, nerr = espc.parse_text(text, name)
        for line in espc.source_refusals(d, name):
            dropped.append('%s: %s' % (name, line))
        if nerr and not any(x.startswith(name) for x in dropped):
            dropped.append('%s: %d items not parsed' % (name, nerr))
        defs += d
    ts, failed = espc.compile_classes(defs, ESP_PACKAGE)
    refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
    return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                    refused=refused)


# The SIMPOS methods kl1graph sends that no stand-in has are kl0 models,
# psi/kl1graph_simpos.py (installed by kl0.py).


# -- the run: PIMOS (the install's machine) and the PSI -------------------------

# ppuserman.tex:29-30 "To use PP, input the goal 'pp:pp' to PIMOS": typed
# at the shell's prompt, where the install left PIMOS (the package work
# still the task's)
GOAL_LINES = ['pp:pp']


def waits_in(m, *ids):
    """some waiting process's chain (mendels.waiting_chains) holds every
    code id in IDS"""
    import mendels as M
    return any(all(i in c for i in ids) for c in M.waiting_chains(m))


def system_window_waits(m):
    """the gate of a click in the system window (OURS): pp_window_mnger's
    io(1) waits in read/3's read_click_with_position (screen.esp:60-64)"""
    return waits_in(m, 'simpos##as_mouse_input', 'user##pp_window_mnger')


def system_menu_waits(m):
    """the gate of a pick in the system menu (OURS): input_process1/5's
    :read(Obj!main_menu, Code) waits (screen.esp:427-430)"""
    return waits_in(m, 'simpos##as_on_off_menu', 'user##pp_window_mnger')


def program_window_waits(m):
    """the gate of the clause typed (OURS): command_pro/7's gett/4 on the
    program window waits for a key (screen.esp:340; pmacs_window.esp
    getl/2's superior_key)"""
    return waits_in(m, 'simpos##pmacs_window', 'user##pp_window_mnger')


def graph_menu_waits(m):
    """the gate of a pick in the graph menu (OURS): queue.esp
    ask_change/3's :read(MN, Answer) on pp_system_menu's on-off menu
    waits (queue.esp:745-751)"""
    return waits_in(m, 'simpos##as_on_off_menu', 'user##queue_window')


def name_window_waits(m):
    """the gate of a name typed (OURS): queue.esp read_name/4's
    :getl(NW, Answer) on the name window waits (queue.esp:570-639)"""
    return waits_in(m, 'simpos##standard_io_window', 'user##queue_window')


GATES = dict(system_window=system_window_waits, system_menu=system_menu_waits,
             program_window=program_window_waits, graph_menu=graph_menu_waits,
             name_window=name_window_waits)

# The manual's procedures as clicks (OURS input, as mendels.TOP_PICKS):
# (event, gate, what it is, the manual line).  Each is given at the next
# moment both sides are idle while its gate's read waits; a PNG of the
# screen is taken just before it.
#
# 1. ppuserman.tex:38-46 §4 "A system menu appears as the result of one
#    click of the left mouse button on the system button" (the button
#    "in the upper right hand corner", :35-36, Figure 4-1).  The button is
#    the circle screen.esp:26-28 draws at (1280-30, 25), radius 25, in the
#    system window's inside, and input_process1/5 takes a click at X >=
#    1280-30-25, Y =< 50 there (:425-426): HELD-SOURCE.  The click is at
#    the circle's centre; the inside's origin on the screen, (2, 20), is
#    the stand-in sash's (border 2 dots, label strip one test_11 line + 4,
#    OBSERVED on the first screen): device (1252, 45)
SYSTEM_BUTTON_AT = (1250 + 2, 25 + 20)
# 2. ppuserman.tex:65-67 §5 "When define clause is selected from the
#    system menu a clause window appears".  The menu (cmdmn, screen.esp
#    :460-478: items run, halt, define_clause, load, put at (1280 - its
#    width, 0)) as the stand-in lays it out (as_menu.esp: one test_11 line
#    plus 2 per item under the label strip): `define_clause` is the third
#    row, y 52-67, x 1111-1277 (OBSERVED on the menu's screen); its centre
#    (1194, 60)
DEFINE_CLAUSE_AT = (1194, 60)
# 3. ppuserman.tex:313-318 §6.1 "Textual representation input is
#    obtained by one click of the left mouse button in the textual input
#    button of the clause window" (Figure 6.1-1).  The button is the `W`
#    box ghc_clause_window create/8 draws at (475, 5), 30 x 40, in the
#    clause window's inside (screen.esp:647-648), and command_pro/7 takes
#    a click with Y 5-45 there as `write` (:330-344): HELD-SOURCE.  The
#    clause window is at (0, 0) of the system window's inside
#    (position(manipulator) is not swept here: basic_window.esp ignores it,
#    OURS), its inside at device (4, 22) (OBSERVED: the clause window's
#    border 2 dots inside the system window's inside at (2, 20)); the
#    button's centre (490, 25) is device (494, 47)
WRITE_BUTTON_AT = (490 + 4, 25 + 22)
# 4. ppuserman.tex:316-318 "the program window waits for the input of a
#    textual representation, which must end with newline".  The clause is
#    the manual's own textual representation (code2.ps, PRINTED, Figure
#    "the form" of §6, :300-303: the clause picture of Figure 5.1-2 in the
#    form with `:`), as one line, then RETURN.  Typed while the system
#    window is selected: its keys reach the program window's read
#    (pmacs_window.esp superior_key/2, OURS)
CLAUSE_TEXT = ('head(A, B, C, :, D):- guard(A, B, :)| body1(B, :, E), body2(C, :, F), '
               'body3(E, F, :, D).')
# 5. ppuserman.tex:320-321 §7 "When run is selected form the system menu a
#    queue window is appears" (Figure 7-1): the system button again (1.),
#    then `run`, the menu's first row, y 20-35 (as 2.); its centre (1194,
#    28).  Figure 7.1-1 on (the goals drawn in the queue window "by the
#    graphic editor", :354-356) is driven below (figure_7_1_actions):
#    the manual gives the editor's click areas by figure only (fig4a.ps,
#    §5.3), so those clicks are INFERENCE, each with its source
RUN_AT = (1194, 28)
CLAUSE_ACTIONS = [
    (['mouse', 'l', SYSTEM_BUTTON_AT[0], SYSTEM_BUTTON_AT[1]], 'system_window', 'system_button',
     'ppuserman.tex:38-39'),
    (['mouse', 'l', DEFINE_CLAUSE_AT[0], DEFINE_CLAUSE_AT[1]], 'system_menu', 'define_clause',
     'ppuserman.tex:65-66'),
    # the system window is not the selected window after the menu (the
    # menu was, while shown), so a first click only selects it: TM-115
    # p111, the stand-in's rule (basic_window.esp left_click/3, OBSERVED:
    # the status band names basic_window/1 after it and the read still
    # waits).  So the button is clicked once to select, then once as the
    # manual says (OURS: the manual counts the clicks on a selected window)
    (['mouse', 'l', WRITE_BUTTON_AT[0], WRITE_BUTTON_AT[1]], 'system_window', 'select',
     'TM-115 p111'),
    (['mouse', 'l', WRITE_BUTTON_AT[0], WRITE_BUTTON_AT[1]], 'system_window', 'write_button',
     'ppuserman.tex:313-315'),
    (['keys', CLAUSE_TEXT], 'program_window', 'clause_typed', 'ppuserman.tex:316-318'),
    (['mouse', 'l', SYSTEM_BUTTON_AT[0], SYSTEM_BUTTON_AT[1]], 'system_window', 'system_button_2',
     'ppuserman.tex:38-39'),
    (['mouse', 'l', RUN_AT[0], RUN_AT[1]], 'system_menu', 'run', 'ppuserman.tex:320-321'),
]


# -- §5.3-5.5 and §7.1-7.2: the graphic editor in the queue window, then step
#
# Owner decision (2026-12-03, in-session "Do your recommendation on
# blockers"): the editor's clicks scripted from the manual's figures.  How
# a click is taken is HELD-SOURCE: a click in the queue window's graphic
# window (screen.esp input_process/7, "$ptestw") reaches KL1 as
# cls(N, g(Click, (X, Y))) (pp.kl1 queue_mnger/8, graphic_controller/8),
# where queue_map:search_position1/4 (q_map.kl1:400-) finds what is there
# by map.kl1's areas (get_compo_area/4: a goal X+-30, Y+-15 and its
# "near" area X+-50, Y+-35, `up` above its centre and `down` below; an
# atomic or list datum X+-30, Y+-10, a list's near area Y+-40; a body
# argument X+-8 and 10 dots above (in) or below (out) its point), and
# pp.kl1's command tables decide (get_command_type1/2/3): mouse#l in an
# empty place writes a goal there; mouse#l on a goal asks the graph menu
# (change_other_graph; queue.esp ask_change/3); mouse#ll on a goal or a
# datum asks its name (read_name/4); mouse#l near a goal or a list writes
# an argument at the click; mouse#l on a datum, then on an argument, draws
# the linkline.  WHERE each icon goes is INFERENCE from Figure 7.1-1
# (fig13.ps, PRINTED): the figure's graphic window, 422 x 235 points from
# its top-left, scaled to ours, 1026 x 761 dots (x 2.44, y 3.26), each
# centre rounded.  An argument's point is put on its icon's edge (the
# triangle's tip on the ellipse, 40 x 25, or on the datum's rectangle,
# 60 x 30: queue.esp draw/4, draw_data/4), inside the near area and
# outside the icon's own area, as the held search needs.
#
# The graphic window's inside on the device is (29, 77): OBSERVED, a click
# at device (404, 663) reached PIMOS as (375, 586).
QUEUE_INSIDE = (29, 77)
# Figure 7.1-1's icons (INFERENCE: the figure's centres, scaled)
FIG_DATA = [(1, (146, 134)), (2, (376, 134)), (3, (610, 134)), (4, (874, 134))]
FIG_LIST = (281, 381)
FIG_HUNDRED = (878, 365)
FIG_PRED = (376, 587)
# the list's four input arguments, 16 dots apart on its top edge (the
# rectangle's top is Y - 15): INFERENCE, the figure's four black triangles
LIST_ARGS = [(FIG_LIST[0] - 24 + 16 * i, FIG_LIST[1] - 15) for i in range(4)]
# pred's arguments: two in on the ellipse's top (Y - 25), one out on its
# bottom (Y + 25): the figure's two black and one white triangles
PRED_IN = [(FIG_PRED[0] - 20, FIG_PRED[1] - 25), (FIG_PRED[0] + 20, FIG_PRED[1] - 25)]
PRED_OUT = (FIG_PRED[0], FIG_PRED[1] + 25)
# The graph menu (pp_system_menu, screen.esp:1793-1806: [|]=, =[|],
# atomic, [...], {...}, system, exit) is put at the mouse (queue.esp:746-
# 748, :activate(MN,mouse)); the stand-in draws it with its top-left
# there, a label strip and 16-dot rows (as_menu.esp, test_11): `atomic`,
# the third row, has its centre 40 right and 58 down of the corner,
# `[...]`, the fourth, 74 down (OBSERVED on the menu's screen)
MENU_ITEM = dict(atomic=(40, 58), list=(40, 74))
# The step button: pp.kl1 queue_controller/4 takes a click in the queue
# window (not in its graphic window) at X >= 1060, Y 50-80 as do_exec:
# the `S` box queue.esp:78-79 draws at (1060, 50), 30 x 30 (HELD-SOURCE;
# the manual's "button 3", ppuserman.tex:337-348).  Its centre (1075, 65)
# in the qcwindow's inside, at device (7, 25) (QUEUE_INSIDE less ptestw's
# place (20, 50) and border 2)
STEP_AT = (1075 + 7, 65 + 25)


def q(button, x, y):
    """a click at (X, Y) in the queue window's graphic window"""
    return ['qmouse', button, x + QUEUE_INSIDE[0], y + QUEUE_INSIDE[1]]


def datum(n, at, what):
    """§5.3 "Data icons are drawn by changing an goal icon into a data
    icon" (ppuserman.tex:212-221): a goal drawn, selected (the graph menu
    appears), atomic picked; then §5.4 its name (:240-247: a double
    click, the name and a new line)"""
    x, y = at
    dx, dy = MENU_ITEM['atomic']
    return [
        (q('l', x, y), 'system_window', 'goal_%s' % what, 'ppuserman.tex:214-215'),
        (q('l', x, y), 'system_window', 'menu_%s' % what, 'ppuserman.tex:216-218'),
        (['mouse', 'l', x + QUEUE_INSIDE[0] + dx, y + QUEUE_INSIDE[1] + dy], 'graph_menu',
         'atomic_%s' % what, 'ppuserman.tex:219-220'),
        (q('ll', x, y), 'system_window', 'name_%s' % what, 'ppuserman.tex:244-245'),
        (['keys', str(n)], 'name_window', 'named_%s' % what, 'ppuserman.tex:246-247'),
    ]


def figure_7_1_actions():
    """Figure 7.1-1 (fig13.ps): the goal pred, its first argument a list
    of the data 1 2 3 4, its second the datum 100, drawn with the graphic
    editor in the queue window (ppuserman.tex:352-363, "by the graphic
    editor in the same way as in the clause window")"""
    acts = []
    for n, at in FIG_DATA:
        acts += datum(n, at, 'd%d' % n)
    acts += datum(100, FIG_HUNDRED, 'd100')
    x, y = FIG_LIST
    dx, dy = MENU_ITEM['list']
    acts += [
        (q('l', x, y), 'system_window', 'goal_list', 'ppuserman.tex:214-215'),
        (q('l', x, y), 'system_window', 'menu_list', 'ppuserman.tex:216-218'),
        (['mouse', 'l', x + QUEUE_INSIDE[0] + dx, y + QUEUE_INSIDE[1] + dy], 'graph_menu',
         'list', 'ppuserman.tex:219-220'),
    ]
    # "Arguments are drawn by one click of the left mouse button on the
    # area for creating structure arguments" (:223-226)
    for i, (ax, ay) in enumerate(LIST_ARGS):
        acts.append((q('l', ax, ay), 'system_window', 'list_arg%d' % (i + 1),
                     'ppuserman.tex:223-226'))
    x, y = FIG_PRED
    acts += [
        (q('l', x, y), 'system_window', 'goal_pred', 'ppuserman.tex:187-190'),
        (q('ll', x, y), 'system_window', 'name_pred', 'ppuserman.tex:244-245'),
        (['keys', 'pred'], 'name_window', 'named_pred', 'ppuserman.tex:246-247'),
    ]
    # "One click of the left mouse button in the area for creating input
    # arguments of the goal draws an input argument, below this in the
    # area for output arguments draws an output argument" (:205-207)
    for i, (ax, ay) in enumerate(PRED_IN):
        acts.append((q('l', ax, ay), 'system_window', 'pred_in%d' % (i + 1),
                     'ppuserman.tex:205-206'))
    acts.append((q('l', PRED_OUT[0], PRED_OUT[1]), 'system_window', 'pred_out',
                 'ppuserman.tex:206-207'))
    # "Linklines are obtained by a sequence of two clicks, one on each of
    # the icons to be unified" (:228-229): a datum, then the argument,
    # clicked 5 dots inside its 10-dot area
    pairs = [('d%d' % n, at, arg) for (n, at), arg in zip(FIG_DATA, LIST_ARGS)]
    pairs += [('list', FIG_LIST, PRED_IN[0]), ('d100', FIG_HUNDRED, PRED_IN[1])]
    for what, at, (ax, ay) in pairs:
        acts += [(q('l', at[0], at[1]), 'system_window', 'link_%s' % what, 'ppuserman.tex:228-229'),
                 (q('l', ax, ay - 5), 'system_window', 'linked_%s' % what, 'ppuserman.tex:228-229')]
    return acts


# A goal the executor can reduce.  ghc_exec takes its clauses from the
# held class `clauses` (exec.esp clauses/2 -> run.esp:7-19, HELD-SOURCE),
# which defines filter/4, sift/3, sift2/4, generator/5, append/4,
# result/2, test/0 and demo_app/0 only: neither the manual's pred nor
# Figure 7.2-1's a, b, c.  So a second goal, the held demo_app
# (run.esp:18: `demo_app :- true | append([1,2],[3,4],:,C), result(C,:)`),
# is drawn left of pred, so it is the queue's head ("The order that the
# goals are putted in the queue is from left to right", ppuserman.tex
# :357-358; §7.3 "The user can add new goals to the queue", :391-394).
# Its place INFERENCE (OURS: pred's height, the list's column less 135).
DEMO_AT = (146, 587)
DEMO_ACTIONS = [
    (q('l', DEMO_AT[0], DEMO_AT[1]), 'system_window', 'goal_demo', 'ppuserman.tex:391-394'),
    (q('ll', DEMO_AT[0], DEMO_AT[1]), 'system_window', 'name_demo', 'ppuserman.tex:244-245'),
    (['keys', 'demo_app'], 'name_window', 'named_demo', 'ppuserman.tex:246-247'),
]

# Figure 7.2-1 (fig14-16): "When the step button is clicked, the head goal
# of the queue is removed from the queue and reduced" (ppuserman.tex
# :365-373).  Step 1 reduces demo_app (the queue's leftmost goal) to
# append and result; the held layout then draws result leftmost, so step
# 2's queue (left to right) is result, first(pred), append: result is
# reduced, and the redraw marks first(first(pred)), the stop (readme
# kl1graph.md "The stop", OBSERVED from the decoded packets)
STEP_ACTIONS = [(['qmouse', 'l', STEP_AT[0], STEP_AT[1]], 'system_window', 'step_%d' % i,
                 'ppuserman.tex:337-348') for i in (1, 2)]

ACTIONS = CLAUSE_ACTIONS + figure_7_1_actions() + DEMO_ACTIONS + STEP_ACTIONS


# PP's small font, pp_font's `small` (screen.esp:1689, `font:tiny_7.font`,
# the arguments' names and a list's "[...]", queue.esp draw_data/4), is
# held (psdpim FONT.DIR), but the display device draws font 0, test_11,
# only (psi/windev.py "Fonts": any other font's glyphs refuse), so its name
# is entered in >sys>font for test_11.font's file, as MENDELS's kanji_16
# is (mendels.SUBSTITUTE_FONTS; OURS substitution, 2026-12-03): the small
# strings are drawn at test_11's size
SUBSTITUTE_FONTS = [('tiny_7.font', 'test_11.font')]


class PsiSide:
    """fep_bridge's PSI side (the boot program, the held front end, the
    coordinator) with kl1graph's ESP classes in the package `user`; no
    login typed (PIMOS's checkpoint is logged in), the user pmpsi
    registered with the checkpoint's password as MENDELS registers it
    (mendels.CHECKPOINT_PASSWORD).  The boot lines are mendels.PsiSide's
    (OURS, the same steps)."""

    def __init__(self, actions=None, max_steps=50_000_000):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        self.esp, self.report = compile_esp()
        lib = K.load_six()
        for t in espc.standins() + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        FS.mount(m)
        for name, held_font in SUBSTITUTE_FONTS:
            M.substitute_font(m, name, held_font)
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        self.fe_in, self.fe_out = fi[0], fo[0]
        m.set_slot(prog, 'fe_in', self.fe_in)
        m.set_slot(prog, 'fe_out', self.fe_out)
        self.inner = FB.PsiSide.__new__(FB.PsiSide)
        self.inner.fe_in, self.inner.fe_out, self.inner.m, self.inner.prog = self.fe_in, self.fe_out, m, prog
        self.inner.script = dict(login=[], shell=[])
        self.inner.user, self.inner.shell = [], []
        self.inner.user_at = self.inner.shell_at = None
        self.inner.windows, self.inner.getl, self.inner.exchanges = set(), False, 0
        # an action's event, or ['keys', TEXT]: the keys of TEXT and RETURN
        # (fep_bridge.key_script), given as one batch
        self.actions = [(j, gate, what) for j, gate, what, _line in
                        (ACTIONS if actions is None else actions)]
        self.given = []         # (exchange, what) of each action given
        self.shots = []         # (label, png bytes): before each action, and the end
        self.m, self.prog = m, prog

    def events(self, j):
        """an action's events: ['keys', TEXT] the keys of TEXT and RETURN
        (fep_bridge.key_script), given as one batch; ['qmouse', B, X, Y] a
        click in PP's windows, after a click that selects the system window
        when another is selected (TM-115 p111: the first click on a window
        only selects it; the graph menu and the name window take the
        selection: OURS)"""
        import fep_bridge as FB
        import kl0 as K
        if j[0] == 'keys':
            return [FB.event(e) for e in FB.key_script(j[1])]
        if j[0] == 'qmouse':
            w = K.deref(self.m.get_slot(K.ClassRef('simpos##coordinator'), 'selected'))
            ev = [FB.event(['mouse', j[1], j[2], j[3]])]
            if getattr(w, 'cid', None) != 'user##swindow':
                ev = [FB.event(['mouse', 'l', j[2], j[3]])] + ev
            return ev
        return [FB.event(j)]

    def shot(self, label):
        import windev
        self.shots.append((label, windev.png_bytes(windev.device(self.m).frame)))

    def run(self, exchange):
        inner, m = self.inner, self.m

        def wrapped(from_psi):
            out = exchange(from_psi)
            if not out and not inner.user and self.actions and GATES[self.actions[0][1]](m):
                j, _gate, what = self.actions.pop(0)
                self.shot(what)
                inner.user = self.events(j)
                self.given.append((inner.exchanges + 1, what))
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where()

    @property
    def exchanges(self):
        return self.inner.exchanges


# PIMOS's heap limit for the run (cells; OURS, 2026-12-03).  The install's
# machine (COMPILED.pkl) has its heap from heap_lo = load + 100,024,655
# (where the install's last collection put it) in a memory of 134,217,728
# cells: 34.2M cells above heap_lo, less than the sweep's limit
# (ifs_sweep.HEAP_LIMIT, 50M), so with that limit no collection was asked
# for before the memory's end (`heap full`, OBSERVED at the first linkline
# click with hp 17.5K cells short of the end).  30M asks for one first.
# 2026-12-10 (the tape re-recorded for kl0's get_atom_string/3 on a
# structure): COMPILED.pkl remade on master 56089251 (the same 294,020,498
# install instructions) arrives after 4 collections with 33,536,189 cells
# in use (hp - heap_lo, MEASURED), past 30M, so the run ended at once
# (`heap full: past the heap limit`; 40M: the memory's end first).  The
# limit must lie between that plus HEAP_INSURANCE (4096) and the 34.19M
# cells left: 34.15M (OURS).  The first 169 exchanges recorded with it
# are byte for byte the 2026-12-03 tape's.  Why the install's end grew
# (2026-12-10, psi/readme/kl1graph.md "The install's heap drift,
# explained"): pimm.py 03abbd3a, write_variable in the firmware's layout
# (one more heap cell a new variable), makes the same run fill the 50M
# limit sooner; the tree of 3fd230d9 on today's PROMPT.pkl ends with
# 29,919,998 in use.  Not a bug.
HEAP_LIMIT = 34_150_000


def live(pkl, record=None, budget=200_000_000, actions=None):
    """PIMOS from PKL (the install's machine), `pp:pp` typed; the PSI
    side with ACTIONS.  -> (result, psi, pim)"""
    import fep_bridge as FB
    import mendels as M
    pim = M.PimSide(pkl, dict(typed=GOAL_LINES), budget=budget)
    pim.m.heap_limit = HEAP_LIMIT
    psi = PsiSide(actions=actions)
    tape = []
    try:
        stop = psi.run(M.pim_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except Exception as e:      # the PIM/m side's stop (a FepError, the budget)
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    result = dict(stop=stop, where=psi.where(), window=pim.window()[-4000:],
                  instructions=pim.m.tr.instructions, exchanges=len(tape), given=psi.given,
                  screen=FB.screen(psi.inner))
    if record:
        with open(record, 'w') as f:
            json.dump(dict(typed=GOAL_LINES, exchanges=tape, result=result), f, indent=1)
    return result, psi, pim


def replay(path, actions=None, lenient=False):
    """the PSI side alone, fed the tape's packets from PIMOS (mendels.
    tape_exchange: each packet the PSI sends checked against the live
    run's).  -> (stop, psi, left)"""
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    psi = PsiSide(actions=actions)
    left = list(tape['exchanges'])
    stop = psi.run(M.tape_exchange(psi.inner, left, lenient))
    return stop, psi, left


def write_shots(psi, prefix):
    """each shot to PREFIX_<n>_<label>.png; -> the paths"""
    out = []
    for i, (label, data) in enumerate(psi.shots):
        p = '%s_%d_%s.png' % (prefix, i, label)
        with open(p, 'wb') as f:
            f.write(data)
        out.append(p)
    return out


def main(argv):
    if len(argv) > 2 and argv[1] in ('live', 'replay'):
        if argv[1] == 'live':
            rec = argv[argv.index('--record') + 1] if '--record' in argv else None
            budget = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 200_000_000
            result, psi, _pim = live(argv[2], rec, budget)
            for k, v in result.items():
                print('%s: %r' % (k, v))
        else:
            stop, psi, left = replay(argv[2], lenient='--lenient' in argv)
            print('stop: %s: %s' % (stop.cause, stop.detail) if stop else 'stop: none')
            print('where: %r' % (psi.where(),))
            print('exchanges left: %d; given %r' % (len(left), psi.given))
        if '--waits' in argv:
            import mendels as M
            for c in M.waiting_chains(psi.m):
                if any(isinstance(x, str) and x.startswith(ESP_PACKAGE + '##') for x in c):
                    print('waits: ' + ' < '.join(map(str, c[:12])))
        if '--shots' in argv:
            for p in write_shots(psi, argv[argv.index('--shots') + 1]):
                print('shot: ' + p)
        return 0
    if len(argv) > 1 and argv[1] == 'compile':
        ts, rep = compile_esp()
        print('classes compiled: %d; failed: %d' % (len(ts), len(rep['failed'])))
        print('items dropped by the parser: %d' % len(rep['dropped']))
        print('predicates refused: %d' % len(rep['refused']))
        if '-v' in argv:
            for r in rep['refused']:
                print('  %s %s/%d: %s (%s)' % (r[0], r[1][0], r[1][1], r[2], r[3][:100]))
        return 0
    if len(argv) > 3 and argv[1] == 'install':
        budget = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 2_000_000_000
        # --smoke: only the package line (the save path checked, OURS)
        res = install(argv[2], argv[3], budget, [PACKAGE_LINE] if '--smoke' in argv else None)
        for k, v in sorted(compile_report(res).items()):
            print('%-12s %s' % (k, v))
        print('stop: %s; %d instructions; %d s' % (res['stop'], res['instructions'], res['seconds']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
