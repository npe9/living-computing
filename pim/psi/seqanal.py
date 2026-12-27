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
        return [(['listener', 'ga:go.'], None, 'go', 'OPERATE 2')]


APP = Seqanal()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
