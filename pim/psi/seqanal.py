#!/usr/bin/env python3
"""seqanal, the Experimental Sequence Analysis System (IFS No.68, ICOT
1992): protein motifs found by a genetic algorithm with the MDL principle,
on PIMOS and SIMPOS together: the search, KL1, on PIMOS; its menus and
windows, 27 ESP classes of the package dna, on the PSI, linked by the FEP's
string I/O to dna##communicator.  OURS; the harness is psi/app_link.py, its
commands there.

    python3 psi/seqanal.py live SNAP --record psi/app_tapes/seqanal.json
    python3 psi/seqanal.py replay psi/app_tapes/seqanal.json

Archive: docs/nonlocal/ifs/exper-apps/pimos/seqanal.tar.Z, in memory only.
"""
import os
import re
import sys

import app_link as A
import fep_bridge as FB

HERE = os.path.dirname(os.path.abspath(__file__))
OWN = os.path.join(HERE, 'seqanal_standin')
DATA = '>sys>user>demo>DNA>data'        # INSTALL 2 2)'s path, as the sources have it


class Seqanal(A.App):
    name = 'seqanal'
    package = 'dna'             # INSTALL 2 3), 4) "Set package name to 'dna'"
    archive = 'exper-apps/pimos/seqanal.tar.Z'
    esp = r'^seqanal/esp/.*\.esp$'
    # INSTALL 2 4).  The package is defined first, using user (OURS, the form
    # of MENDELS's shell.com1): without it the shell does not find the
    # listener ("Module not found !! ( listener:go )", OBSERVED)
    lines = ['package:define(dna,user) .', 'setenv task:package = dna .', 'listener', 'take(cmpfiles).']
    psi_dirs = ['>sys>user>demo', '>sys>user>demo>DNA', DATA]
    psi_files = [('%s>%s' % (DATA, n), 'seqanal/data/' + n)
                 for n in ('ccdata', 'ccpatt', 'dat1.pdb', 'seq.pir')]
    # the KL1 half in PIMOS's home directory of the same tree (OURS place;
    # INSTALL 2 4) "under the 'kl1' directory")
    psi_files += [('>sys>user>pmpsi>' + n, 'seqanal/kl1/' + n) for n in (
        'cmpfiles', 'dl.kl1', 'eval.kl1', 'exchan.kl1', 'ga.kl1', 'library.kl1', 'log.kl1', 'main.kl1',
        'operate.kl1', 'peserv.kl1', 'print.kl1', 'protoc.kl1', 'random.kl1', 'report.kl1', 'select.kl1',
        'sga.kl1', 'statist.kl1', 'table.kl1')]
    # nodes 0 to 3: the search runs on the nodes 1 to PE (main.kl1 fork/9,
    # peserv.kl1), so PE is 3 here; the program's default, 63, is a 64-PE
    # machine's
    system_pes = 4
    screens = dict(crossover_do='seqanal_1_parameters.png', rule='seqanal_2_searching.png',
                   rotate='seqanal_3_operations.png', exit='seqanal_4_stopped.png')
    codes = (601, 201, 202, 203, 204, 205)
    # OPERATE 2 "Execute the following command in the simpos debugger":
    # `:demo(#demo).`, a goal of the boot program (OURS: no debugger window
    # stands on the screen; the command makes a process of its own,
    # gademo.esp:18-23)
    boot = FB.BOOT.replace('    :create(#stream, Idle)', '    :demo(#dna##demo),\n    :create(#stream, Idle)')
    assert boot != FB.BOOT

    def standins(self):
        """seqanal_standin/colour_drawing.esp, and the shared
        inferior_io_form with it in as_graphics' place"""
        import espc
        with open(os.path.join(espc.STANDIN, 'inferior_io_form.esp'), encoding='utf-8') as f:
            form = f.read()
        for old, new in (('nature\n        labeled_sash,', 'nature\n        colour_drawing,\n        labeled_sash,'),
                         ('        as_graphics,\n', '')):
            if form.count(old) != 1:
                raise ValueError('seqanal: inferior_io_form.esp has changed: %r' % old)
            form = form.replace(old, new)
        # its own rows are counted in dots (colour_drawing.esp's
        # get_inside_size/3 answers cells)
        form = form.replace(':get_inside_size(W', ':get_inside_dots(W')
        with open(os.path.join(OWN, 'colour_drawing.esp'), encoding='utf-8') as f:
            own = f.read()
        out = []
        for text in (own, form):
            ts, failed = espc.compile_text(text, 'simpos')
            if failed or any(t.refusals for t in ts):
                raise ValueError('seqanal: a stand-in: %r %r' % (failed, [t.refusals for t in ts]))
            for t in ts:
                t.standin = True
            out += ts
        return out

    def models(self, K):
        import pimos_esp_simpos as CD
        models = {}
        CD.install(models, K)
        # the held gademo.esp operation(end) ends in `:self(#process, P),
        # :die(P)`: the running process gives up the processor (kl0.py
        # process_die, the model CIL's editor takes; INFERENCE there)
        models[('simpos##process', 'instance', 'die', 1)] = K.Machine.process_die
        return models

    def png(self, m):
        import pimos_esp_simpos as CD
        return CD.png_bytes(m)

    def install(self, m):
        import kl0 as K
        # two OURS scope switches of the shared stand-ins, for this run: the
        # create option font(F) is the window's font, and a choice window
        # made with superior(S) stands inside S
        m.set_slot(K.ClassRef('simpos##standard_io_window'), 'font_options', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##standard_choice_window'), 'inferior_forms', K.Atom('on'))

    def actions(self):
        def main(row, label, why):
            return at(MAIN_X, MAIN_Y + 18 * row), MENU, label, why

        def sheet(row, label, why, x=950):
            return at(x, SHEET_Y + 16 * row), MENU, label, why

        def side(row, label, why):
            return sheet(row, label, why, x=1160)

        def keys(text, label, why):
            return ['keys', text], MENU, label, why

        def shown(row, label, why):
            return at(870, 60 + 16 * row), MENU, label, why
        one, three, four, five = ['OPERATE 3 %s' % n for n in ('1)', '3)', '4)', '5)')]
        return [
            (['listener', 'ga:go.'], MENU, 'go', 'OPERATE 2'),
            main(0, 'protein', one),
            sheet(0, 'cytochrome', three),
            main(1, 'parameter', one),
            sheet(0, 'pe', four), keys('3', 'pe_3', four),
            side(0, 'crossover_each', four),
            sheet(0, 'crossover_pe', four), keys('2', 'crossover_pe_2', four),
            sheet(1, 'crossover_rate', four), keys('0.9', 'crossover_09', four),
            sheet(2, 'crossover_do', four, x=890),
            side(3, 'show', four), side(4, 'hide', four), side(5, 'exit_parameter', four),
            main(2, 'display', one),
            shown(2, 'interval', five), keys('4', 'interval_4', five),
            shown(5, 'display_do', five),
            main(4, 'execute', one),
        ] + self.while_it_runs() + [
            main(6, 'exit', one),
            (at(*YES), MENU, 'exit_yes', one),
        ]

    def while_it_runs(self):
        """the control menu and the structure operation menu; the search
        goes on meanwhile, so each pick comes a number of exchanges (OURS)
        after the one before"""
        def pick(label, x, y, why, after=20):
            return ['busy', after, at(x, y)], None, label, why

        def control(row, label, after=20):
            return pick(label, MAIN_X, MAIN_Y + 18 * row, 'OPERATE 3 2)', after)

        def structure(row, label, x=560, after=8, y=STRUCTURE_Y):
            return pick(label, x, y + 16 * row, 'OPERATE 3 6)', after)

        def switch(row, label, x):
            return structure(row, label, x, y=STRUCTURE_Y + 200)
        return [
            control(0, 'graph', 60), control(1, 'dlgraph'), control(2, 'structure'), control(4, 'sequence'),
            control(3, 'rule'), control(6, 'pause'),
            control(2, 'structure_paused'), pick('operate_menu', 960, 161, 'OPERATE 3 2) 3D Protein'),
            structure(0, 'rotate'), structure(1, 'viewpoint'), structure(2, 'rotate_viewpoint'),
            structure(2, 'coordinate_y', x=860), structure(3, 'direction_minus', x=880),
            structure(3, 'translation'), structure(4, 'extension'),
            switch(1, 'axes_yes', 910), switch(0, 'three_yes', 910), switch(3, 'switches_do', 720),
            structure(6, 'clear'), structure(8, 'close'),
            control(6, 'pause_off'), control(7, 'stop', 40), pick('stop_yes', *YES, why='OPERATE 3 2) Stop')]

MAIN_X, MAIN_Y = 1120, 20       # the main menu's first row (mn_main.esp:55, 18 dots a row)
SHEET_Y = 22                    # the first row of the menu or sheet at (859, 10), 16 dots a row
STRUCTURE_Y = 122               # the first row of the structure operation menu's sheets
YES = (1190, 189)               # the yes of the menu at (1142, 178), mn_main.esp:270-274
MENU = A.waits_in('dna##menu_main')


def at(x, y):
    return ['click', 'l', x, y]

APP = Seqanal()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
