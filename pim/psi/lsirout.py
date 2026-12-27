#!/usr/bin/env python3
"""lsirout (IFS No.58, ICOT 1992): LSI routing on the concurrent objects
model, on PIMOS with its routing display (GRAPHIC.esp) on the PSI.
Usage: psi/pimos_esp.py's docstring.  OURS."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimos_esp as P  # noqa: E402

HOME = '>sys>user>haisen'            # INSTALL 2(0)
PACKAGE = ['package:define(haisen,user)', 'setenv task:package=haisen']     # INSTALL 2(2)
# canvas's command_loop/3 reads its window (`:read(Win,Cmd)`)
READS = ['code', 'haisen##canvas', 'simpos##stream']
DATA = ['gridsize', 'blocklist', 'netlist', 'pointlist']


def psi_files():
    """INSTALL 2(0): the four data files on the PSI, where GRAPHIC.esp reads
    them (its choice window's paths)"""
    return [('%s>DATA>%s' % (HOME, n), P.esp_file_codes(APP, 'lsirout/DATA/' + n)) for n in DATA]


def make_block_bin(psi):
    """INSTALL 2(3): `:go(#block_f_conv, ">sys>user>haisen>DATA>blocklist",
    ">sys>user>haisen>DATA>block.bin")`, the held class run on the PSI"""
    import kl0 as K
    got = K.call_class_method(psi.m, 'haisen##block_f_conv', 'go',
                              [K.Str(HOME + '>DATA>blocklist'), K.Str(HOME + '>DATA>block.bin')])
    assert len(got) == 1, got


# GRAPHIC.esp create_window/5 asks the display for its planes through its
# window's superior, the screen: `:get_save_area(Win!superior,Display),
# :size(Display,_,_,Plane_count,_,_)`.  A top window's superior is 0 in the
# stand-ins, so the question goes to the colour device (OURS adapter, one
# text), which answers 4 (its palette_size(4) pairs, INFERENCE); a screen of
# one plane would make the program draw in its monochrome patterns
PLANES = (r'/GRAPHIC\.esp$', '    :get_save_area(Win!superior,Display),',
          '    :get_save_area(#colour_device,Display),')
APP = P.App(
    'lsirout', 'exper-apps/pimos/lsirout.tar.Z', r'/ESP/.*\.esp$', 'haisen',
    serve=[(r'/KL1/', HOME + '>KL1>'), (r'/DATA/', HOME + '>DATA>')],
    # INSTALL 2(2)'s four commands (its unload list lacks a comma after
    # part3: put in, OURS)
    install=PACKAGE + ['cd "%s>KL1"' % HOME,
                       'compile(["top_l","part1","part2","part3","top_p","dists","masters",'
                       '"lines","terminals","utilities"])',
                       'unload([top_level,part1,part2,part3,top_process,distributors,'
                       'master_lines,lines,terminals,utilities],"router")'],
    session=PACKAGE + ['cd "%s>KL1"' % HOME, 'load("router")', 'listener'],
    actions=[P.swept(640, 600, 1270, 930), P.typed('', 'top_level:router(A).', 'router'),
             # INSTALL 2(4) 2)-6): "do it"; "Push a middle button of mouse
             # twice quickly at the window area", to start and to end (the
             # left click before selects the window from under the message)
             [['code', 'haisen##canvas', 'simpos##standard_choice_window'],
              [['mouse', 'l', 40, 97]], 'do_it'],
             [['and', ['sent', 11, 1], READS], [['mouse', 'l', 640, 700]], 'select_1'],
             [READS, [['mouse', 'mm', 640, 700]], 'start_routing'],
             [['and', ['sent', 10, 1], READS], [['mouse', 'l', 640, 700]], 'select_2'],
             [READS, [['mouse', 'mm', 640, 700]], 'end_routing']],
    psi_files=psi_files, setup=make_block_bin, adapters=[PLANES])


if __name__ == '__main__':
    sys.exit(P.main(APP, sys.argv, __doc__))
