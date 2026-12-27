#!/usr/bin/env python3
"""The Coordinator of TR-061 (RCN-coordinator): the experts and the
meta-commands, on SIMPOS's coordinator stand-in: install and the drive.
OURS code; the page is psi/readme/coordinator.md; the classes are ESP,
psi/coordinator/experts.esp (with TR-061 Fig. 2's printed table) and
sample.esp, two sample experts.

    python3 -I psi/coordinator.py run [--png DIR]

INSTALL (OURS, as psi/font_editor.py): the package `experts` compiled and
put in the machine's library; the user's experts on the system menu
(TR-061 PDF p8 "the system_menu displays that user's list of experts") as
two items at the end of this session's login.com's second column.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

PACKAGE = 'experts'
SRC = os.path.join(HERE, 'coordinator')
FILES = ('experts.esp', 'sample.esp')
MENU_ANCHOR = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
MENU_ITEMS = ('{"interpreter", experts##start_interpreter}', '{"editor", experts##start_editor}')

_COMPILED = None


def compile_package():
    global _COMPILED
    if _COMPILED is None:
        import espc
        text = ''
        for f in FILES:
            with open(os.path.join(SRC, f)) as fh:
                text += fh.read() + '\n'
        ts, failed = espc.compile_text(text, PACKAGE, path=SRC)
        refused = [(t.id, k, w, str(d)) for t in ts for k, w, d in t.refusals]
        if failed or refused:
            raise SystemExit('coordinator: does not compile: %r %r' % (failed, refused))
        _COMPILED = ts
    return _COMPILED


def install(m):
    import chal
    import simpos_fs as FS
    for t in compile_package():
        m.lib.add(t)
    f = chal.file_entry(m, 'login.com')
    held = FS.text_of(m.get_slot(f, 'contents').codes())
    assert held.count(MENU_ANCHOR) == 1, "login.com: the second column's last item moved"
    chal.set_text(m, f, held.replace(MENU_ANCHOR, ',\n           '.join((MENU_ANCHOR,) + MENU_ITEMS)))


# -- the drive: TR-061 PDF p7's example, then every meta-command -------------
# the coordinates MEASURED on the drawn windows (--png)

ITEMS = {'interpreter': (976, 637), 'editor': (976, 653)}


def start(name):
    return ['click r 640 560', 'click r 640 560', 'quiet', 'click l %d %d' % ITEMS[name], 'quiet']


def window(k):
    """a click on the Kth expert's window (e_process place/3)"""
    j = k - 1
    return ['click l %d %d' % (40 + 600 * (j % 2) + 300, 60 + 190 * (j // 2) + 100), 'quiet']


def line(s):
    return [('text', s), 'key enter', 'quiet']


def key(c):
    return ['ctrlkey %s' % c, 'quiet']


def session():
    return [
        ('1_experts', start('interpreter') + line('12+30') + start('editor')),
        # the example: the program to the whiteboard, edited, executed
        ('2_written', window(1) + key('w')),
        ('3_edited', window(2) + key('r') + line('30/40') + key('w')),
        ('4_executed', window(1) + key('r') + line('run')),
        # a message broadcast to the lulled expert waits in its port; then
        # arouse, the mouse on the lulled expert's window
        ('5_lulled', key('l') + key('s') + window(2) + line('a second text') + key('b') + line('interpreter') +
         line('wake') + window(1) + key('s')),
        ('6_aroused', key('a') + window(1) + line('1+1') + key('s')),
        ('7_remember', key('n') + window(2) + key('n') + key('v') + line('5-7') + key('v')),
        ('8_broadcast', start('editor') + line('another text') + key('b') + line('editor') + line('second')),
        ('9_help', key('o')),
        ('10_killed', key('k') + window(2) + line('exit') + key('k')),
    ]


def run(stages=None):
    import simpos_tools as ST
    return ST.run(session(), prepare=install, stages=stages)


def main(argv):
    if not argv or argv[0] != 'run':
        print(__doc__)
        return 2
    import tutorial
    sess, stop, frames = run()
    print('stop:', stop)
    if '--png' in argv:
        out = argv[argv.index('--png') + 1]
        os.makedirs(out, exist_ok=True)
        for name, rows in frames.items():
            tutorial.png(rows, os.path.join(out, 'coordinator_%s.png' % name))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
