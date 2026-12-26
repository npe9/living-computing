#!/usr/bin/env python3
"""ARGUS/V draft"""
import sys
import app_link as A

ORIGIN = (2, 20)
EX = '>sys>user>ArgusV>Examples>'
BUTTONS = ['load', 'select', 'initialize', 'start', 'trace', 'assume', 'current', 'save', 'abort',
           'previous', 'new', 'other_mode', 'quit']
BUTTON_Y = [20, 45, 70, 95, 120, 145, 170, 195, 220, 260, 285, 310, 350]
LOAD_Y = dict(program=20, theorem=50, lemma=80, exit=120)
RULE_Y = dict(unfold_body=20, fold_body=50, unfold_head=80, fold_head=110, cancel=140, standardize=170,
              assume_lemma=200, make_plan=230, rewrite_body=260, rewrite_head=290, exit=330)
INTERRUPT_Y = dict(trace=20, abort=50, quit=80)
DEBUGGER_AT = (1262, 100)


def button(name, b='l'):
    y = BUTTON_Y[BUTTONS.index(name)]
    return ['click', b, 940 + 15 + 10 + ORIGIN[0], 280 + y + 10 + ORIGIN[1]]


def load_button(name):
    return ['click', 'l', 960 + 20 + 40 + 10 + ORIGIN[0], 300 + 20 + LOAD_Y[name] + 10 + ORIGIN[1]]


def rule_button(name):
    return ['click', 'l', 960 + 20 + 20 + 10 + ORIGIN[0], 280 + 10 + RULE_Y[name] + 10 + ORIGIN[1]]


def message(text):
    return ['type', 300, 840, text]


MANIP = 'user##interface_window_manipulator'
AREA = 'user##window_with_area'
typing = A.waits_in('user##io_line', MANIP)


def menu(psi):
    return A.waits_in(AREA, MANIP)(psi)


def main_read(psi):
    import mendels as M
    return any(MANIP in c and AREA not in c and 'user##io_line' not in c and 'simpos##standard_io_window' in c
               for c in M.waiting_chains(psi.m))


class ArgusV(A.App):
    name = 'argus_v'
    archive = 'solver-prover/pimos/argus-v.tar.Z'
    esp = r'^ESP/.*\.esp$'
    serve = [(r'^(?!Examples)[A-Za-z]+/[^/]+\.kl1$', '/'), (r'^compile\.com$', None),
             (r'^Examples/test\.(pr|th|lm)$', EX)]
    lines = ['setenv task:package=work', 'listener &', 'compile', '!take "compile.com"', '!exit']

    def install(self, m):
        A.install_italic(m)

    def actions(self):
        import fep_bridge as FB
        a = [
            (['batch', ['mouse', 'rr'] + list(FB.MENU_AT), ['mouse', 'l', 700, 589]], None, 'debugger', ''),
            (['keys', ':create(#interface_window).'], None, 'create', 'MANUAL section 1'),
            (['pimos', 'argusV:go.'], None, 'go', 'MANUAL section 1'),
            (button('load'), main_read, 'load', 'MANUAL section 2')]
        for what, ext in (('program', 'pr'), ('theorem', 'th'), ('lemma', 'lm')):
            a += [(load_button(what), menu, 'load_' + what, ''),
                  (message(EX + 'test.' + ext), typing, 'file_' + ext, '')]
        a += [(load_button('exit'), menu, 'load_exit', ''),
              (button('select'), main_read, 'select', 'MANUAL section 3')]
        for what, name in (('program', 'reverse'), ('theorem', 'revrev'), ('lemma', '')):
            a += [(load_button(what), menu, 'select_' + what, ''), (message(name), typing, 'name_' + what, '')]
        a += [(load_button('exit'), menu, 'select_exit', ''),
              (button('initialize'), main_read, 'initialize', 'section 4'),
              (button('start'), main_read, 'start', 'section 5'),
              (message(''), typing, 'depth', ''),
              (button('trace'), main_read, 'fine', ''),
              (button('trace', 'm'), main_read, 'coarse', 'section 6'),
              (button('trace', 'r'), main_read, 'notrace', 'section 7'),
              (button('trace'), main_read, 'after', '')]
        return a


APP = ArgusV()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
