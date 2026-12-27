#!/usr/bin/env python3
"""ARGUS/V, the Argus Verification System 0.6 (IFS No.31, ICOT 1994), on
PIMOS and SIMPOS together, driven through its MANUAL.  OURS; the harness
is psi/app_link.py, its commands there (compile, live SNAP, replay TAPE).

    python3 psi/argus_v.py live SNAP --record psi/app_tapes/argus_v.json --shots OUT
    python3 psi/argus_v.py replay psi/app_tapes/argus_v.json

Archive: docs/nonlocal/ifs/solver-prover/pimos/argus-v.tar.Z (INSTALL,
MANUAL), read in memory only.

The KL1 half: INSTALL section 2 (4) typed at PIMOS's shell (`listener &`,
`compile`, `!take "compile.com"`): 70 modules, compiled by PIMOS's own
compiler into the package `work` (OURS: the login's own package refuses
them, ifs_rows.WORK).  The ESP half: the five files of INSTALL 2 (3) in the
package `user`, the one MPX/mpx.kl1:41-43 names ("user##window_protocol_
translator" and two more string I/O devices).

The drive is MANUAL sections 1 to 11, in order; each action below cites its
section.  How a click finds its button is HELD-SOURCE: the places in
if_window.esp's buttons_list/2 and create/1, plus ORIGIN, the inside's
top-left in the stand-in window (OBSERVED).  The program and theorem are
the MANUAL's own (section 3: reverse, revrev; an empty lemma name).

What the MANUAL prints and this run shows (MATCHES, test_argus_v.py):
`automatic mode`, `1/1`, `scratch`, `initial` (sections 1, 4), the
prompts, `initial goal proved` with every tree node marked + or t, and
`terminated` (section 7), `proof saved` (section 10), `2/2` and back
(section 9), `interactive mode` (section 7), the Listener's prompt back
and the window gone (section 11).  It differs where the held ESP does:
`programs loaded` for the printed `test.pr loaded` (if_manipu.esp:101).

Stand-in inputs, OURS: italic.font (app_link.install_italic); the
directories >sys>user>ArgusV and Examples on the PSI, where section 10's
file is written; PIMOS reads the same example files from ref/pimm/fep.py."""
import sys

import app_link as A

ORIGIN = (3, 20)        # a standard_io_window's inside from its outer corner
EXAMPLES = '>sys>user>ArgusV>Examples>'
# if_window.esp mode_buttons_area buttons_list/2: X 15, 21 x 21 dots; the
# area at (940, 280) of the interface window (create/1)
MODE_Y = dict(load=20, select=45, initialize=70, start=95, trace=120, apply_rule=120, assume=145,
              current=170, save=195, abort=220, previous=260, new=285, other_mode=310, quit=350)
# load_select_buttons_area, X 40, the area at (20, 20) of the window at (960, 300)
LOAD_Y = dict(program=20, theorem=50, lemma=80, exit=120)
# apply_rule_buttons_area, X 20, the area at (20, 10) of the window at (960, 280)
RULE_Y = dict(unfold_body=20, exit=330)
MESSAGE_AT = (300, 860)         # in the message area
TREE_LINE_2_AT = (760, 108)     # the tree window's second line
COURSE_1_AT = (90, 456)         # the courses window's first line
INTERRUPT_EDGE_AT = (1262, 800)     # what the interface window leaves of the interrupt window
INTERRUPT_QUIT_AT = (940 + 72, 650 + 130)
MANIPULATE_AT = (100, 500)      # the WINDOW MANIPULATOR over the interface window; HIDE its 2nd line
HIDE_AT = (140, 545)
DEBUGGER_AT = (900, 150)


def mode_button(name, b='l'):
    return ['click', b, 940 + 15 + 10 + ORIGIN[0], 280 + MODE_Y[name] + 10 + ORIGIN[1]]


def load_button(name):
    return ['click', 'l', 960 + 20 + 40 + 10 + ORIGIN[0], 300 + 20 + LOAD_Y[name] + 10 + ORIGIN[1]]


def rule_button(name):
    return ['click', 'l', 960 + 20 + 20 + 10 + ORIGIN[0], 280 + 10 + RULE_Y[name] + 10 + ORIGIN[1]]


def message(text):
    return ['type'] + list(MESSAGE_AT) + [text]


MANIPULATOR, IO_LINE, SMALL = ('user##interface_window_manipulator', 'user##io_line',
                               'user##window_with_area')


def _reads(psi):
    """the chains of the interface's own process that wait in a window"""
    import mendels as M
    return [c for c in M.waiting_chains(psi.m)
            if MANIPULATOR in c and 'simpos##standard_io_window' in c]


def main_read(psi):
    """gate: the interface window waits for a click"""
    return any(IO_LINE not in c and SMALL not in c for c in _reads(psi))


def small_read(psi):
    """gate: the load, select or rule window waits for a click"""
    return any(SMALL in c for c in _reads(psi))


def typing(psi):
    """gate: the message area waits for a line"""
    return any(IO_LINE in c for c in _reads(psi))


def quitted(psi):
    """gate: PIMOS has closed the application's string I/O devices"""
    return not A.waits_in('user##input_protocol_translator')(psi)


class ArgusV(A.App):
    name = 'argus_v'
    archive = 'solver-prover/pimos/argus-v.tar.Z'
    esp = r'^ESP/.*\.esp$'
    serve = [(r'^(?!Examples)[A-Za-z]+/[^/]+\.kl1$', '/'), (r'^compile\.com$', None),
             (r'^Examples/test\.(pr|th|lm)$', EXAMPLES)]
    lines = ['setenv task:package=work', 'listener &', 'compile', '!take "compile.com"', '!exit']
    screens = dict(select_theorem='argus_v_1_selected.png', coarse_trace='argus_v_2_fine_trace.png',
                   save='argus_v_3_proved.png', unfold_body='argus_v_4_apply_rule.png',
                   abort='argus_v_5_interactive.png', interrupt_quit='argus_v_6_quit.png',
                   end='argus_v_7_end.png')
    psi_dirs = ['>sys>user>ArgusV', EXAMPLES[:-1]]

    def install(self, m):
        A.install_italic(m)

    def watch(self, psi):
        """{mode, message, prompt: the lines at the foot of the interface
        window; tree: the proof tree window's lines}"""
        import kl0 as K
        w = psi.slot('user##interface_window', 'window')
        if not isinstance(w, K.Instance):
            return None

        def line(*names):
            return ' '.join((psi.slot(w, *names) or '').split())
        out = dict(mode=line('mode_area', 'mode_line', 'buffer'),
                   message=line('message_area', 'output_line', 'buffer'),
                   prompt=line('message_area', 'input_line', 'buffer'), tree=[])
        items = psi.slot(w, 'tree_window', 'display', 'itemsvec')
        if isinstance(items, K.Vec):
            out['tree'] = [' '.join(psi.text(K.deref(i).args[0]).split()) for i in items.args]
        return out

    def actions(self):
        a = [
            (A.DEBUGGER, None, 'debugger', 'INSTALL 2 (5)'),
            (['keys', ':create(#interface_window).'], None, 'create', 'MANUAL 1'),
            (['listener', 'argusV:go.'], None, 'go', 'MANUAL 1'),
            (mode_button('load'), main_read, 'load', 'MANUAL 2')]
        for what, ext in (('program', 'pr'), ('theorem', 'th'), ('lemma', 'lm')):
            a += [(load_button(what), small_read, 'load_' + what, 'MANUAL 2'),
                  (message(EXAMPLES + 'test.' + ext), typing, 'file_' + ext, 'MANUAL 2')]
        a += [(load_button('exit'), small_read, 'load_exit', 'MANUAL 2'),
              (mode_button('select'), main_read, 'select', 'MANUAL 3')]
        for what, name in (('program', 'reverse'), ('theorem', 'revrev'), ('lemma', '')):
            a += [(load_button(what), small_read, 'select_' + what, 'MANUAL 3'),
                  (message(name), typing, 'name_' + what, 'MANUAL 3')]
        a += [
            (load_button('exit'), small_read, 'select_exit', 'MANUAL 3'),
            (mode_button('initialize'), main_read, 'initialize', 'MANUAL 4'),
            (mode_button('start'), main_read, 'start', 'MANUAL 5'),
            (message(''), typing, 'depth', 'MANUAL 5'),
            (mode_button('trace'), main_read, 'fine_trace', 'MANUAL 5'),
            (mode_button('trace', 'm'), main_read, 'coarse_trace', 'MANUAL 6'),
            (mode_button('trace', 'r'), main_read, 'no_trace', 'MANUAL 7'),
            # "it is recommended to click the fine/coarse/no trace button once
            # more to confirm": the first click is answered by the trace mode,
            # the second by the end of the search (OBSERVED)
            (mode_button('trace'), main_read, 'terminated', 'MANUAL 7'),
            (mode_button('trace'), main_read, 'confirm', 'MANUAL 7'),
            (mode_button('save'), main_read, 'save', 'MANUAL 10'),
            (message(EXAMPLES + 'test.pf'), typing, 'file_pf', 'MANUAL 10'),
            (mode_button('new'), main_read, 'new_proof', 'MANUAL 9'),
            (mode_button('previous'), main_read, 'previous_proof', 'MANUAL 9'),
            (mode_button('previous', 'r'), main_read, 'next_proof', 'MANUAL 9'),
            # back to the proof with an environment: 401 (next_proof) clears a
            # `scratch` one (if_manipu.esp:506-508, HELD), and the interactive
            # proof takes over what the windows show (MANUAL 7, last paragraph)
            (mode_button('previous'), main_read, 'previous_proof_2', 'MANUAL 9'),
            (mode_button('other_mode'), main_read, 'interactive', 'MANUAL 7'),
            (mode_button('initialize'), main_read, 'initialize_2', 'MANUAL 8'),
            (mode_button('start'), main_read, 'start_2', 'MANUAL 8'),
            (mode_button('apply_rule'), main_read, 'apply_rule', 'MANUAL 8'),
            (rule_button('unfold_body'), small_read, 'unfold_body', 'MANUAL 8'),
            (['click', 'l'] + list(COURSE_1_AT), main_read, 'course', 'MANUAL 8'),
            (['click', 'm'] + list(COURSE_1_AT), main_read, 'courses_done', 'MANUAL 8'),
            (mode_button('apply_rule'), main_read, 'apply_rule_2', 'MANUAL 8'),
            (rule_button('exit'), small_read, 'rule_exit', 'MANUAL 8'),
            (['click', 'l'] + list(TREE_LINE_2_AT), main_read, 'node_g1', 'MANUAL 5'),
            (mode_button('current'), main_read, 'current_proof', 'MANUAL 8'),
            (mode_button('abort'), main_read, 'abort', 'MANUAL 8'),
            (message('y'), typing, 'abort_yes', 'MANUAL 5'),
            (mode_button('quit'), main_read, 'quit', 'MANUAL 11'),
            (message('y'), typing, 'quit_yes', 'MANUAL 11'),
            (['mouse', 'l'] + list(INTERRUPT_EDGE_AT), None, 'raise', 'MANUAL 11'),
            (['click', 'l'] + list(INTERRUPT_QUIT_AT), None, 'interrupt_quit', 'MANUAL 11'),
            # the debugger lies under the interface window: TM-125 p8's HIDE
            (['mouse', 'm'] + list(MANIPULATE_AT), quitted, 'manipulator', 'TM-125 p8'),
            (['mouse', 'l'] + list(HIDE_AT), None, 'hide', 'TM-125 p8'),
            (['type'] + list(DEBUGGER_AT)
             + [':get_instance(#interface_window,Instance), :kill(Instance).'], None, 'kill', 'MANUAL 11'),
        ]
        return a


APP = ArgusV()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
