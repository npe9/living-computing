#!/usr/bin/env python3
"""Co-HLEX, the Experimental Parallel Hierarchical Recursive Layout System
(IFS No.65, Hitachi and ICOT 1992), on PIMOS and SIMPOS together: the layout
of a bipolar analogue circuit, KL1, on PIMOS; its dialogs and drawings, the
ESP class cohlex##kio_main, on the PSI, linked by the FEP's string I/O.
OURS; the harness is psi/app_link.py, its commands there.

    python3 psi/cohlex.py live SNAP --record psi/app_tapes/cohlex.json
    python3 psi/cohlex.py replay psi/app_tapes/cohlex.json

Archive: docs/nonlocal/ifs/exper-apps/pimos/cohlex.tar.Z, in memory only.
INSTALL's Makefile, then README 3, the documented session:
`problem:go12(cir1,16)`; "A dialog window will appear three times ... For
each dialog, select one of the color_mode (if color="on" or if grey="off")
and choose "do_it"".  Grey is chosen, and `end` in the menu each drawing
waits with.

ONE PE (OURS): the argument stays 16, and the goals thrown to the other
PEs run on PE 0, as PIMOS does on a machine that has no other.  So the
Makefile's `setenv compile:distribution=[1,..,15]` is not typed.

bind_marks: this program needs the MRB kept when a marked reference is
bound, as ICOT's own PDSS keeps it (ref/native/src/machine.rs bind_marks;
psi/readme/cohlex.md)."""
import re
import sys

import app_link as A


class Cohlex(A.App):
    name = 'cohlex'
    package = 'cohlex'
    heap_limit, memory = 100_000_000, 400_000_000
    bind_marks = True
    archive = 'exper-apps/pimos/cohlex.tar.Z'
    esp = r'^cohlex/.*\.esp$'
    serve = [(r'^cohlex/', None)]
    # OURS.  disp_tr_m.kl1: `Deep` is tested in the guard before the vector
    # that gives it is taken apart; ref/pimm waits for ever there, so the
    # two guards are exchanged (their conjunction is the same).  filer.kl1:
    # the directory given is a blank, for the current one; the blank would
    # be part of the file's name here.
    mends = {'cohlex/disp_tr_m.kl1': [
        (b'Cnt =:= 0, H1 > Deep, H2 = {Name,Deep,Sons} |', b'Cnt =:= 0, H2 = {Name,Deep,Sons}, H1 > Deep |'),
        (b'Cnt =\\= 0, H1 > Deep, H2 = { Name, Deep, Sons } |', b'Cnt =\\= 0, H2 = { Name, Deep, Sons }, H1 > Deep |')],
        'cohlex/filer.kl1': [(b'"Meta",  " ")', b'"Meta",  "")'), (b'"Node",  " ")', b'"Node",  "")'),
                             (b'"Constr"," ")', b'"Constr","")'), (b'Sons," ")', b'Sons,"")')]}

    screens = {'dialog_1': 'cohlex_1_dialog.png', 'tree': 'cohlex_2_tree.png',
               'placement': 'cohlex_3_placement.png', 'layout': 'cohlex_4_layout.png'}

    @property
    def lines(self):
        # each file by name: `*.kl1` would also match the harness's own files
        kl1 = sorted(n.split('/')[1] for n in self.members() if n.endswith('.kl1'))
        return ['setenv task:package=work', 'compile(["layout1.mac"])',
                'compile([%s])' % ','.join('"%s"' % n for n in kl1), 'listener']

    def actions(self):
        """an action's shot is taken before it: `dialog_1` the first dialog,
        `tree` the first drawing"""
        menu = A.waits_in('cohlex##kio_main')
        out = [(['listener', 'problem:go12(cir1,16).'], None, 'go', '')]
        for n, drawing in enumerate(('tree', 'placement', 'layout'), 1):
            out += [(['click', 'l', 173, 41], menu, 'dialog_%d' % n, ''),       # color_mode off
                    (['click', 'l', 40, 139], menu, 'do_it_%d' % n, ''),        # do_it
                    (['click', 'l', 1175, 825], menu, drawing, '')]             # end
        return out


def drawings(packets):
    """[[(NO, ELEMENTS), ...], ...]: each drawing PIMOS sent (kio_main's
    io/4 777: a string of 16 bit elements, the count, each part's first and
    last, then the parts, their io number first).  Strings' bytes stay as
    elements"""
    import fep_bridge as FB
    out = []
    for raw in packets:
        p = FB.show(raw)
        if p[2:3] != [620]:
            continue
        if p[3] == 0:
            out.append([])
        if p[3] != 777:
            continue
        e = [p[4][i] << 8 | p[4][i + 1] for i in range(0, len(p[4]) - 1, 2)]
        for c in range(1, e[0], 2):
            a, n = e[c], e[c + 1]
            out[-1].append((e[a], e[a + 1:a + 1 + n]) if a < len(e) else (None, []))
    return out


def wires(window):
    """(nets, routed, not routed) as the program prints them at its end"""
    m = re.search(r'wire\((\d+),ok\((\d+)\),ng\((\d+)\)\)', window)
    return tuple(int(x) for x in m.groups()) if m else None


APP = Cohlex()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
