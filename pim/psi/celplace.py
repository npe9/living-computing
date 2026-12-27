#!/usr/bin/env python3
"""celplace, the Parallel Cell Placement Experimental System (IFS No.57,
ICOT 1992): standard cells placed by parallel simulated annealing, on PIMOS
and SIMPOS together: the annealing, KL1, on PIMOS; its menus, its parser of
VPNR circuit data and its displays, ESP of the package placement, on the PSI,
linked by the FEP's string I/O to placement##std_cell_placement_program.
OURS; the harness is psi/app_link.py, its commands there.

    python3 psi/celplace.py live SNAP --record psi/app_tapes/celplace.json
    python3 psi/celplace.py replay psi/app_tapes/celplace.json

Archive: exper-apps/pimos/celplace.tar.Z, in memory only.
"""
import os
import sys

import app_link as A

OWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'celplace_standin')
HOME = '>sys>user>placement'            # INSTALL 1-1
WORK = '>sys>user>pmpsi'
KL1 = ('top', 'main', 'an1mat1', 'an_module1', 'init', 'util', 'overlap', 'rn')     # INSTALL 2-2


class Celplace(A.App):
    name = 'celplace'
    package = 'placement'       # INSTALL 2-1
    archive = 'exper-apps/pimos/celplace.tar.Z'
    esp = r'^celplace/.*\.esp$'
    lines = ['package:define(placement,user) .', 'setenv task:package = placement .',
             'compile([%s]).' % ','.join('"%s"' % n for n in KL1), 'listener']
    psi_dirs = [HOME, HOME + '>VPNR']
    psi_files = [('%s>VPNR>%s.vpnr' % (HOME, n), 'celplace/%s.vpnr' % n)
                 for n in ('GRID36io', 'fract', 'db100')] \
        + [('%s>%s' % (HOME, n), 'celplace/' + n) for n in ('std_cell.init', 'GRID36io.param')] \
        + [('%s>%s.kl1' % (WORK, n), 'celplace/%s.kl1' % n) for n in KL1]
    codes = (601, 201, 202, 203, 204, 205)

    def models(self, K):
        def get_size(m):
            """:get_size(Font, Code, ^W, ^H, ^Bias): HELD USAGE annealing.esp:
            434 `:get_size(C_font,#"1",_,Font_h,_)`, main.esp:521 (does the
            font have the title's glyph); INFERENCE: a glyph's record,
            failing when the font has none"""
            import windev
            font = windev.device(m).fonts[m.get_slot(K.deref(m.x[4]), 'id')]
            rec = font.records.get(K.deref(m.x[0]))
            ok = rec is not None and all(m.unify(m.x[i], v) for i, v in zip((1, 2, 3), rec[2:5]))
            return m.proceed() if ok else m.fail()
        import cil                  # vpnr_parser.esp parse_data/4 reads its file so
        out = {k: cil.MODELS[k] for k in (('simpos##binary_file', 'instance', n, a) for n, a in (
            ('new_buffer', 3), ('read', 1), ('get_data', 2)))}
        out[('simpos##font', 'instance', 'get_size', 5)] = get_size
        return out

    def standins(self):
        import espc
        out = []
        for n in ('expandable_array', 'font_13', 'with_default_mouse'):
            with open(os.path.join(OWN, n + '.esp'), encoding='utf-8') as f:
                ts, failed = espc.compile_text(f.read(), 'simpos')
            if failed or any(t.refusals for t in ts):
                raise ValueError('celplace: stand-in %s: %r %r' % (n, failed, [t.refusals for t in ts]))
            for t in ts:
                t.standin = True
            out += ts
        return out

    def install(self, m):
        import font_files
        import kl0 as K
        import two_three_tree
        two_three_tree.install(m)
        m.poll_once = 100       # main.esp looks (read_sense/2) and goes on
        # OURS scope switches of the shared stand-ins (their heads), for this run
        for c, slot in (('standard_io_window', 'font_options'), ('standard_io_window', 'early_text'),
                        ('standard_choice_window', 'inferior_forms'), ('coordinator', 'leaving')):
            m.set_slot(K.ClassRef('simpos##' + c), slot, K.Atom('on'))
        for n in ('title.font', 'arrow.font', 'GRID36io.font'):
            # the held file, in the form the display device loads (f822)
            font = font_files.decode_f32(self.members()['celplace/' + n], n)
            A.place_file(m, '%s>%s' % (HOME, n), font_files.encode_f822(font))

    def actions(self):
        def top(row, label, why, gate=MENU):
            return at(800, 92 + 16 * row), gate, label, 'manipulate.man ' + why
        return [(['listener', 'placement:go.'], None, 'go', 'manipulate.man'),
                top(0, 'read', '(1) READ'),
                (['keys', ''], MENU, 'read_default', 'manipulate.man (1) READ'),
                (['keys', ''], MENU, 'read_end', 'manipulate.man (1) READ'),
                top(4, 'init', '(4) INITIAL PLACE')]


MENU = A.waits_in('placement##std_cell_placement_program', 'simpos##stream')


def at(x, y, button='l'):
    return ['click', button, x, y]

APP = Celplace()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
