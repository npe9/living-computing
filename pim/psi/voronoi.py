#!/usr/bin/env python3
"""The Voronoi Diagram Construction Program (IFS No.20, ICOT 1992), on
PIMOS and SIMPOS together: the program, KL1 and GDCC (ICOT's constraint
logic language, itself IFS No.18), on PIMOS; its menus and its drawing, the
ESP class voronoi##voronoi_fep, on the PSI, linked by the FEP's string I/O.
OURS; the harness is psi/app_link.py, its commands there.

    python3 psi/voronoi.py live SNAP --record psi/app_tapes/voronoi.json
    python3 psi/voronoi.py replay psi/app_tapes/voronoi.json

Archives: docs/nonlocal/ifs/kbms-clp/pimos/{voronoi.tar.Z,gdcc.tar.gz}, in
memory only.  INSTALL, step by step: GDCC started (`take("gdcc.init")`, its
own held objects); `take "make_voronoi.com"`, which translates the three
.gdcc files with GDCC's parser and compiles them with the ten .kl1; in
GDCC's window `take "voronoi.com"`.  The `cd "voronoi"` is not typed: the
files are served in the home directory (OURS).  Then each item of the Menu
(man/manual.tex 3.2) once, in its order where one needs another's data.

THE ORACLE: man/Voro-E.eps, the manual's "Voronoi diagram", whose tgif
source has the ten points and the lines as numbers.  The program is given
those points, three dots a unit; the figure is a hand drawing, so its
positions are close and its cells the same (test_voronoi.py).  The
archive's own sample, src/rnd10, is not in the form the manual gives for a
data file and lies outside its bounds; it is not used."""
import re
import sys

import app_link as A

GDCC = 'kbms-clp/pimos/gdcc.tar.gz'
# doc/manual.tex's figure of a Voronoi diagram, man/Voro-E.eps: its points
# (the filled dots) at three dots a unit from the frame's corner (8, 8)
FIGURE = [(64, 193), (326, 161), (219, 217), (313, 61), (89, 99), (153, 175), (373, 171), (120, 257), (218, 31),
          (169, 74)]
POINTS = [(3 * (x - 8), 3 * (y - 8)) for x, y in FIGURE]


class Voronoi(A.App):
    name = 'voronoi'
    package = 'voronoi'
    heap_limit, memory = 100_000_000, 400_000_000
    archive = 'kbms-clp/pimos/voronoi.tar.Z'
    esp = r'^src/.*\.esp$'
    serve = [(r'^[a-z_]+\.sav$', None, GDCC), (r'^gdcc\.(init|com)$', None, GDCC),
             (r'^src/.*\.(kl1|gdcc|com|param)$', None)]
    lines = ['take("gdcc.init")', 'take("make_voronoi.com")']

    psi_files = [('>sys>user>pmpsi>fig1', (b'[' + b','.join(b'[%d,%d]' % p for p in POINTS) + b'].\n'))]

    screens = {'point': 'voronoi_1_diagram.png', 'found': 'voronoi_2_search.png',
               'backets': 'voronoi_3_backets.png'}

    def actions(self):
        def item(n):
            """the Menu's item N"""
            return ['click', 'l', 60, 31 + 18 * n]
        menu = A.waits_in('voronoi##voronoi_fep')
        return [(['listener', 'take("voronoi.com").'], None, 'go', ''),
                (item(0), menu, 'load', ''),
                (['type', 100, 100, 'fig1'], None, 'file_name', ''),
                (['type', 100, 100, ''], None, 'option', ''),
                (item(1), menu, 'calculate', ''),
                (['click', 'l', 60, 206], None, 'do_it', ''),
                (item(3), menu, 'search', ''),
                (['click', 'l', 600, 470], None, 'point', ''),
                (['click', 'r', 600, 470], None, 'found', ''),
                (item(4), menu, 'display_backet', ''),
                (['click', 'r', 600, 470], None, 'backets', ''),
                (item(5), menu, 'clear', ''),
                (item(2), menu, 'add_point', ''),
                (['click', 'l', 300, 300], None, 'point_1', ''),
                (['click', 'l', 700, 700], None, 'point_2', ''),
                (['click', 'r', 700, 700], None, 'points_done', ''),
                (item(6), menu, 'finish', '')]


def polygons(packets):
    """{point: [(end, end), ...]}, the polygons PIMOS had drawn
    (voronoi_fig.kl1 display/4: `{X,Y,[[{X1,Y1},{X2,Y2}], ...]}`)"""
    import fep
    import fep_bridge as FB
    out = {}
    for raw in packets:
        p = FB.show(raw)
        t = fep.unjis(p[4]) if len(p) > 4 and p[2:4] == [620, 3] else ''
        if t.startswith('{'):
            n = [int(x) for x in re.findall(r'-?\d+', t)]
            out[n[0], n[1]] = [((n[i], n[i + 1]), (n[i + 2], n[i + 3])) for i in range(2, len(n), 4)]
    return out


APP = Voronoi()
if __name__ == '__main__':
    sys.exit(APP.main(sys.argv))
