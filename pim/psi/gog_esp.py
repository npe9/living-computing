#!/usr/bin/env python3
"""GOG, the Go playing game system (sequential version; IFS No.52,
`exper-apps/simpos/gog-esp.tar.Z`, ICOT 1992-93): an ESP application for
SIMPOS alone (docs/apps_plan.md §4), run on kl0 with the SIMPOS
stand-ins.  OURS.

    python3 -I psi/gog_esp.py compile
        the 208 files cgscmp.com names (fxds/1, in its order) compiled by
        psi/espc.py into the package `cgs`; the dropped, failed and
        refused items listed
    python3 -I psi/gog_esp.py run [--route NAME] [--upto STAGE] [--png DIR] [--report]
        OPERATION.e: [CGS] from the system menu, then the GOG menu
        (ROUTES below: `end` a game to [end] [yes], the default; `score`
        both players passing); prints where it stopped (--report: one JSON
        line, for psi/test_gog_esp.py; --png DIR: a screen per stage,
        gog_esp_N_STAGE.png)

The installation (INSTALL.e, HELD):
  1-4  the user cgs: here the session's login.com is the held login.com's
       menu item {"CGS",cgs_start} (added at the end of the menu's second
       column, OURS place, as psi/fuzclust.py) and its define "cgs" :=
       ["user:cgs"] (after the held last define, OURS place);
  5-6  the files copied to >sys>user>cgs and compiled with
       fxd("cgscmp.com"): here espc compiles cgscmp.com's fxds/1 list in
       its order, every class into the package `cgs` (make_package(cgs,
       ..)), and the classes are put in the machine's library before
       login (OURS, as psi/disc.py).  The macro banks (cgs.macro,
       location.macro, moji.macro, swatch.macro) are among them, in the
       list's order;
  7    `:init_start(#cgs_main).` from the debugger: not done as a step;
       cgs_start's goal/1 (CGS_START.ESP:21-32) runs init_start/2 itself
       when cgs_dummy is not loaded (its first-time branch; INFERENCE that
       a fresh install is that case).
Fonts (CGS_MAIN.ESP create_font/1): test_11 (psdpim's FONT.DIR,
simpos_fs.py); font_13, the window's default font, is not held: its name
is entered for test_11.font's file (OURS substitution, as psi/windev.py's
default font); kanji_16 (psi/kanji_font.py, as psi/knov.py);
kanji_28 is not held: its name is entered for kanji_16.font's file
(OURS substitution, as psi/icotext.py); suuji.font and suuji2.font, the
archive's (HELD files), placed in >sys>user>cgs (FONT_FILES).

Third-party files: the archive (docs/nonlocal/ifs/exper-apps/simpos/
gog-esp.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'exper-apps/simpos/gog-esp.tar.Z'
PACKAGE = 'cgs'                                   # cgscmp.com make_package(cgs, ..) (HELD)
HOME = '>sys>user>cgs'                            # INSTALL.e 5 (HELD)
DEFINE = '"cgs"       := [ "user:cgs" ]'          # the held login.com's
MENU_ITEM = '{"CGS",cgs_start}'                   # the held login.com's
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


# The analysis mode's expert menu, a cgs_temporary_menu_with_click, is read by
# DISPEXP.ESP read_expert_analysis/3 with read/2 (HELD USAGE); none of its natures
# here has one.  As as_input's (INFERENCE; body OURS).  In this class: in the
# shared with_click_information it shadowed the read/2 of Kappa-II's menus,
# which have the mixin too (2026-12-27).
MENU_READ = ('TMPMENU.ESP', re.compile(r'(class cgs_temporary_menu_with_click has.*?temporary_window;)', re.S),
             '\ninstance\n:read(W, Code) :- :get(W!buffer, {_, Code, _, _, _});\n')


def text(member):
    import espc
    t = espc.esplex.decode(archive()[member])[0].replace('\x00', '')
    if member == MENU_READ[0]:
        t, n = MENU_READ[1].subn(lambda x: x[1] + MENU_READ[2], t)
        assert n == 1, 'TMPMENU.ESP: the class moved'
    return t


def sources():
    """the members cgscmp.com's fxds/1 names, in its order (its paths
    under >sys>user>cgs>source; the archive is flat: each by its base
    name)"""
    t = text('cgscmp.com')
    names = re.findall(r'">sys>user>cgs>source>[^"]*>([^">]+)"', t)
    a = archive()
    return [n for n in names if n in a]


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[], missing=[])
        a = archive()
        listed = re.findall(r'">sys>user>cgs>source>[^"]*>([^">]+)"', text('cgscmp.com'))
        rep['missing'] = [n for n in listed if n not in a]
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held, items=None):
    """this session's login.com: the held GOG login.com's define after the
    held last one, its CGS item after the second column's last (OURS
    places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + (items or MENU_ITEM))


def install(m, items=None):
    """INSTALL.e on machine M; ITEMS: login.com's menu items in place of
    MENU_ITEM's CGS alone"""
    import chal
    import fuzclust
    import mendels
    import simpos_fs as FS
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), items))
    mendels.install_fonts(m)
    mendels.substitute_font(m, 'kanji_28.font', 'kanji_16.font')
    mendels.substitute_font(m, 'font_13.font', 'test_11.font')
    for name in FONT_FILES:
        place_home_file(m, name, archive()[name])
    for name in DATA_FILES:
        place_home_file(m, name, archive()[name], text=True)
    del fuzclust


# The archive's data files, in >sys>user>cgs (INSTALL.e 5 "copy all files
# to >sys>user>cgs", HELD placement): the joseki (standard opening) trees
# create_joseki/1 reads at start-up (JOSEKI_BOARD.ESP load_tejyungi, the
# names HELD).  Text, ASCII (checked), made 16-bit JIS words as the PSI's
# text files are (mendels.text_codes; OURS: the archive is a Unix copy)
DATA_FILES = ('joseki.dat', 'joseki13ro.dat', 'joseki9ro.dat')
# The archive's two digit fonts (HELD files, already f822, the PSI's font
# file form: magic f8 22), in >sys>user>cgs: suuji.font
# (CGS_MAIN.ESP:190-193) and suuji2.font (the demo's clock, DISPCLOCK.ESP)
FONT_FILES = ('suuji.font', 'suuji2.font')


def place_home_file(m, name, data, text=False):
    """NAME placed in HOME (>sys>user>cgs) with the bytes DATA (INSTALL.e
    5, HELD placement; fuzclust.place_font's way)"""
    import kl0 as K
    import simpos_fs as FS
    import kanji_font as KF
    path = HOME + '>' + name
    if not text:
        FS.PLACED[path] = data
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in HOME.strip('>').split('>'):
        es = dict(KF._entries(m, d))
        if part not in es:
            sub = K.make_instance(m, 'simpos##directory')
            m.set_slot(sub, 'name', K.Str(part))
            m.set_slot(sub, 'entries', K.NIL)
            m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(part), sub]), m.get_slot(d, 'entries')))
            es[part] = sub
        d = es[part]
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    if text:
        import mendels
        c = K.Str('')
        c.set_codes(mendels.text_codes(data))
        m.set_slot(f, 'contents', c)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'cgs_item': (977, 637),
    'sound_item': (977, 653),       # the menu's Sound, below CGS (gog_esp_22_sound.png)
    's_note': (173, 394),           # the sound editor's channel A: note A
    's_oct': (223, 505),            #   octave 5
    's_level': (273, 370),          #   level, one step under env
    's_length': (698, 519),         #   length 5
    's_noise': (222, 287),          #   noise
    's_free': (900, 690),           # a bare part of it, the right button
    's_store': (948, 520),          # store
    's_file': (995, 335),           # its speaker's picture (gog_esp_22_sound.png)
    'demo': (65, 84),               # the GOG menu's DEMO (gog_esp_2_cgs.png)
    'start': (970, 616),            # the demo's Menu window, start (gog_esp_3_demo.png)
    'tengen': (385, 478),           # the board's centre point (gog_esp_3_demo.png)
    'hoshi': (589, 274),            # the upper right star point (gog_esp_3_demo.png)
    'lower_left': (181, 682),       # the lower left star point (gog_esp_3_demo.png)
    'pass': (965, 616),             # the Menu window's pass (gog_esp_4_start.png)
    'end': (959, 648),              # the Menu window's end (gog_esp_4_start.png)
    'yes': (827, 605),              # Really?'s yes (gog_esp_9_end.png)
    'etc': (959, 664),              # the Menu window's etc (gog_esp_4_start.png)
    'undo': (995, 724),             # etc's menu: undo (gog_esp_11_etc.png)
    'analyze': (995, 692),          # etc's menu: analyze
    'a_data': (570, 554),           # the analysis window's menu: data
    'a_candidate': (597, 570),      #   candidate
    'a_kessen': (620, 678),         # data's menu: linkage (gog_esp_25_data.png)
    'a_shicho': (616, 552),         # expert's menu: shicho (gog_esp_27_expert.png)
    'a_hokaku': (616, 568),         #   hokaku
    'a_expert': (570, 634),         #   expert
    'setup': (970, 648),            # the setup Menu's setup (gog_esp_3_demo.png)
    'quit': (65, 120),              # the GOG menu's QUIT (gog_esp_2_cgs.png)
    'exit': (965, 680),             # the setup Menu's exit (gog_esp_9_yes.png)
    'white_gog': (592, 474),        # the setup sheet's white: GOG (gog_esp_14_setup.png)
    'white_line': (636, 474),       # the setup sheet's white: IGO3, over RS-232C (gog_esp_14_setup.png)
    'do_it': (405, 558),            # the setup sheet's do_it (gog_esp_14_setup.png)
}
# OPERATION.e 3, 5, 6.1, 6.3, 6.4 (HELD): [DEMO] from the GOG menu; [start]
# (the setup left as it is: black man, white man, 19, no handicap); a
# stone placed by a click on a point (black on the centre, white on the
# upper right star point: OURS choices); [pass] (black); [end], "The
# confirmation window will be displayed. Select [yes]." 
SESSION = [('demo', ['click l %d %d' % POS['demo'], 'quiet']),
           ('start', ['click l %d %d' % POS['start'], 'quiet']),
           ('move', ['click l %d %d' % POS['tengen'], 'quiet']),
           ('white', ['click l %d %d' % POS['hoshi'], 'quiet']),
           ('pass', ['click l %d %d' % POS['pass'], 'quiet']),
           ('end', ['click l %d %d' % POS['end'], 'quiet']),
           ('yes', ['click l %d %d' % POS['yes'], 'quiet'])]
# OPERATION.e 6.3's other half: both players pass in turn, and the game is
# over (`--route score`): the stages to the first pass, then white's pass
SCORE = SESSION[:5] + [('pass2', ['click l %d %d' % POS['pass'], 'quiet'])]
# 2026-12-26: the rest of OPERATION.e.  `--route operation`: 6.2 (a white
# move undone by [etc] then [undo], and played again: two clicks, the
# first selects the board's window after the etc menu, OBSERVED), then the
# session above to [end] [yes], which brings back the setup Menu; 7's
# [exit] (two clicks: the first selects the board's window again after
# Really? is killed), the GOG menu, and 8's [QUIT].
# `--route setup`: OPERATION.e 4, [setup], white: GOG, do_it, then 5's
# [start] and a black move, which GOG (the computer) answers.
# Until 2026-12-27 [exit] and [start] were not read, a cut in a primary
# being its own (kl0.METHOD_CUT; psi/readme/gog_esp.md "The cut of a primary")
OPERATION = (SESSION[:4]
             + [('etc', ['click l %d %d' % POS['etc'], 'quiet']),
                ('undo', ['click l %d %d' % POS['undo'], 'quiet']),
                ('white_again', ['click l %d %d' % POS['hoshi'], 'quiet',
                                 'click l %d %d' % POS['hoshi'], 'quiet'])]
             + SESSION[4:]
             + [('exit', ['click l %d %d' % POS['exit'], 'quiet', 'click l %d %d' % POS['exit'], 'quiet']),
                ('quit', ['click l %d %d' % POS['quit'], 'quiet'])])
SETUP = SESSION[:1] + [('setup', ['click l %d %d' % POS['setup'], 'quiet']),
                       ('white_gog', ['click l %d %d' % POS['white_gog'], 'quiet']),
                       ('do_it', ['click l %d %d' % POS['do_it'], 'quiet']),
                       ('start', ['click l %d %d' % POS['start'], 'quiet']),
                       ('move', ['click l %d %d' % POS['tengen'], 'quiet'])]
# `--route line` (2026-12-27): 4's setup
# with white: IGO3 (the sheet's third choice, `r`, a player over RS-232C;
# DISPSET.ESP, HELD), then black's move on the centre, which GOG sends over the
# RS-232C line (REMOTE_MANAGER.ESP, RS232C.ESP, HELD), and the far end's
# answer (psi/serial_line.py GogFar, OURS: LINE_MOVES) put on the board
LINE_MOVES = [(16, 4), 'pass']
# then a second black move, which the far end answers with a pass
LINE = (SETUP[:2] + [('white_line', ['click l %d %d' % POS['white_line'], 'quiet'])] + SETUP[3:4]
        + [('start', ['click l %d %d' % POS['start'], 'quiet']),
           ('move', ['click l %d %d' % POS['tengen'], 'quiet']),
           ('move2', ['click l %d %d' % POS['lower_left'], 'quiet'])])
# `--route sound` (2026-12-27): the held login.com of the user cgs also has
# {"Sound",se_main} (KOUKAON.ESP, KE_SOUND.ESP, KE_WINDOW.ESP): GOG's sound
# editor.  It plays its default sound (silent) at the start.  s_set: channel
# A's faders put on note A, octave 5 of its note_data/4, the loudest level
# without an envelope and length 5, and its noise off (OURS choices; the
# first click selects the window, as on the demo's board);
# s_play: the right button plays it; s_store: `store`; s_file: the
# speaker's picture plays the array, the stored sound first
SOUND_ITEMS = MENU_ITEM + ',\n           {"Sound",se_main}'
SOUND = [('sound', ['click l %d %d' % POS['sound_item'], 'quiet']),
         ('s_set', [x for k in ('s_free', 's_note', 's_oct', 's_level', 's_length', 's_noise')
                    for x in ('click l %d %d' % POS[k], 'quiet')]),
         ('s_play', ['click r %d %d' % POS['s_free'], 'quiet']),
         ('s_store', ['click l %d %d' % POS['s_store'], 'quiet']),
         ('s_file', ['click l %d %d' % POS['s_file'], 'quiet'])]
# FGCS'88 demonstration 18 (2026-12-27): the analysis window 解析(3.0).
# PRINTED: docs/nonlocal/lit/fgcs/1988/FGCS88jp-demo/88jDEMO18.pdf, folios
# 18-2 (the data structure's lines), 18-3 (a ladder read, the next move of
# five captures) and 18-4 (every candidate with its value).  Each position
# is (black, white), read off the page image.
FGCS88_POSITIONS = {
    'links': ('P18 Q18 H17 Q17 R16 S16 C15 D15 G15 J15 Q15 F14 K14 O14 K13 C12 S9 H7 O7 P7 S7 B6 C6 Q6 R6 T6 '
              'D5 H5 S5 C4 D4 R4 D3 H3 R3',
              'O18 D17 F17 K17 M17 P17 C16 P16 F15 K15 S15 L14 P13 R13 D10 R10 C8 D6 E6 N6 O6 P6 B5 C5 E5 K5 '
              'Q5 R5 Q4 S4 K3 Q3 S3'),
    'capture': ('E17 F17 G17 P17 D16 L16 D15 G15 Q15 D14 Q14 E13 P13 D8 E8 C7 F7 C6 L6 C5 M5 N5 Q5 C4 M4 O4 O3 O2',
                'N19 Q19 R19 T19 J18 O18 C17 D17 T17 E16 F16 T16 B15 E15 H15 E14 G14 P14 H13 S13 D10 C9 C8 D7 '
                'E7 R6 R5 O5 D5 E4 L4 N4 R4 E3 H3 L3 N3 Q3 C2 N2'),
    'values': ('B18 C17 C16 D16 F16 R16 C15 E15 F15 H15 J15 K14 B13 G13 G11 E10 C4 E4',
               'C18 D17 E17 F17 H17 P17 E16 K16 D15 K15 D14 J14 J13 D12 C10 C7 R3')}
# 18-4: the values drawn on the board; Q15's, explained: 包囲点評価値 16.30,
# 地模様評価値 15.00, 合計 31.30; 局面進行度 0
FGCS88_VALUES = dict(B19=9, C19=10, D18=36, R18=20, G17=25, L17=2, N17=2, G16=13, J16=8, N16=12, L15=5, M15=5,
                     P15=7, Q15=31, C14=44, E14=9, H14=8, L14=40, M14=7, K13=20, M13=2, L12=2, B11=15, C11=15,
                     J11=5, D10=53, E7=15, B5=6, Q5=18, P4=18)
# 18-3's second figure 捕獲/逃亡: the target's chain (△), the next move (1)
FGCS88_CAPTURES = dict(E14='F14', P14='O14', D7='E5', O5='P6')
# 18-3's first figure シチョウ: the ladder read from black O14, {point:
# number}, odd black, even white.  M18 is printed black with no number, and
# 13, 23 and 29 are nowhere on the page (23 and 29 are stones the read takes
# off again, their points printed 26 and 32)
FGCS88_LADDER = dict(O14=1, P15=2, P16=3, O15=4, N15=5, O16=6, O17=7, N16=8, N17=9, M16=10, M15=11, M17=12,
                     L17=14, K17=15, L18=16, K18=17, L19=18, K19=19, M19=20, N18=21, O19=22, P18=24, Q18=25,
                     P19=26, R18=27, S19=28, S18=30, S17=31, T18=32, S16=33, T15=34, T14=35, S15=36, S14=37,
                     R15=38, R16=39, R14=40)
# 18-2's データ構造結線: the links of stones and edges, `-` a full line
# (strong), `~` a dashed one (weak; DATA_S_A.ESP display_kessen/2)
FGCS88_LINKS = '''D17~D19 F17-F19 D17-F17 C16-D17 D17-F15 F15-F17 C16~A16 C16~F15 C15~A15 C15-D15 D15-F14 F14-G15
G15-H17 H17-H19 H17-J15 G15-J15 J15-K14 C15-C12 C12-A12 D10~A10 C8-D10 C8-A8 C8-D6 D6-E6 E5-E6 B6-A6 B6-C6 C6-D5
D5-D4 D4-D3 C4-D4 C4-A4 D3-D1 H7-H5 H5-H3 H3-H1 B5-C5 K17-K19 K15-K17 K17-M17 M17-M19 M17-L14 K15~L14 K14-K13
M17-O18 O18~O19 O18-P17 P18~P19 P18-Q18 Q18-Q19 Q17-Q18 Q17-R16 Q15-Q17 Q15-R16 R16-S16 S16~T16 O14~Q15 P17-P16
P16~P13 P13-R13 R13-T13 R13~S15 S15~T15 R13-R10 R10~T10 S9-T9 S9-S7 S7-R6 S7-T6 S5-R6 S5-T6 O7-P7 P7-Q6 Q6-R6
N6-O6 O6-P6 P6-Q5 Q5-R5 R5-S4 S4~T4 S4-S3 S3-T3 R4-R3 K5-N6 K5-K3 K3-K1 Q5-Q4 Q4-Q3 Q3-Q1'''
COLUMNS = 'ABCDEFGHJKLMNOPQRST'


def point(name):
    """the board's dot of a point `Q15` (the pitch from POS tengen, hoshi)"""
    return (385 + 34 * (COLUMNS.index(name[0]) - 9), 478 - 34 * (int(name[1:]) - 10))


def play(which):
    """a printed position played by the two men in turn, the shorter side
    passing when it has no more (OURS: the page does not say how the
    position was entered; no stone of a part of a position lacks a
    liberty, so none is taken).  Black begins"""
    b, w = (x.split() for x in FGCS88_POSITIONS[which])
    out = []
    for i in range(max(len(b), len(w))):
        for side in (b, w):
            if i < len(side):
                out += ['click l %d %d' % point(side[i]), 'quiet']
            elif i < max(len(b), len(w)) - 1 or side is b:
                out += ['click l %d %d' % POS['pass'], 'quiet']
    return out


def analysis(which, *stages):
    return (SESSION[:2] + [('play', play(which)), ('etc', ['click l %d %d' % POS['etc'], 'quiet']),
                           ('analyze', ['click l %d %d' % POS['analyze'], 'quiet'])] + list(stages))


def apoint(name):
    """a point's dot on the analysis window's board (gog_esp_24_analyze.png)"""
    return (586 + 23 * COLUMNS.index(name[0]), 458 - 23 * (int(name[1:]) - 1))


def _at(stage, *dots):
    return (stage, [x for d in dots for x in ('click l %d %d' % d, 'quiet')])


VALUES = analysis('values', _at('candidate', POS['a_candidate']), _at('q15', apoint('Q15')))
LINKS = analysis('links', _at('data', POS['a_data']), _at('kessen', POS['a_kessen']))


def expert(item, target, tag='', show=0):
    """expert, its menu's ITEM, the target chain's dot on the analysis board,
    then the two questions' answers: the side to move (black :1 / white :2)
    and `show the search? (Yes:1/No:0)`"""
    return [_at('expert' + tag, POS['a_expert']), _at('item' + tag, POS[item]), _at('target' + tag, apoint(target), apoint(target)),   # the first click selects the window
            ('teban' + tag, ['type 1', 'key enter', 'quiet']),
            ('result' + tag, ['type %d' % show, 'key enter', 'quiet', 'quiet'])]


SHICHO = analysis('capture', *expert('a_shicho', 'P14', show=1))
HOKAKU = analysis('capture', *[x for i, t in enumerate(FGCS88_CAPTURES, 1) for x in expert('a_hokaku', t, str(i))])
ROUTES = {'end': SESSION, 'score': SCORE, 'operation': OPERATION, 'setup': SETUP,
          'line': LINE, 'sound': SOUND, 'values': VALUES, 'links': LINKS, 'shicho': SHICHO, 'hokaku': HOKAKU}


def script(upto=None, route='end'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
    if route != 'sound':
        out.append(('cgs', ['click l %d %d' % POS['cgs_item'], 'quiet']))
    out += ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


# what the held display draws on a board (DISPB2.ESP), kept as it is sent
DRAWN = {'draw_number': 4, 'draw_number_stone': 5, 'put_stone': 4, 'draw_line': 7}


def draw_log(m):
    """-> the list of the board drawings of machine M, [selector, args..]
    in order.  OURS, an observer: each held method runs as it is"""
    import kl0 as K
    log, c = [], 'cgs##display_board2'

    def value(x):
        x = K.deref(x)
        return x if isinstance(x, (int, str)) else x.value if isinstance(x, K.Flt) else getattr(x, 'name', None)

    def watched(name, n):
        def model(m):
            log.append([name] + [value(m.x[i]) for i in range(n - 1)])
            co = m.lib.build(K.deref(m.x[n - 1]).cid)
            meth = m.lib.send(co, 'instance', name, n)
            return m.run_combined(co, meth, None)
        return model
    for name, n in DRAWN.items():
        m.models[(c, 'instance', name, n)] = watched(name, n)
    return log


def board_name(x, y):
    """the held board's (x, y), y from the top, as the page's `Q15`"""
    return COLUMNS[x - 1] + str(20 - y)


def drawn_values(rep):
    """{point: value} of the candidate display (`candidate`)"""
    a, b = rep['marks']['analyze'], rep['marks']['candidate']
    return {board_name(x, y): v for k, x, y, v in (e for e in rep['drawn'][a:b] if e[0] == 'draw_number')}


def drawn_links(rep):
    """{{point, point}: '-' or '~'} of the linkage display"""
    a, b = rep['marks']['data'], rep['marks']['kessen']
    return {frozenset((board_name(*e[1:3]), board_name(*e[3:5]))): '-' if e[6] == 'solid' else '~'
            for e in rep['drawn'][a:b] if e[0] == 'draw_line'}


def printed_links():
    out = {}
    for x in FGCS88_LINKS.split():
        k = '~' if '~' in x else '-'
        out[frozenset(x.split(k))] = k
    return out


def drawn_reads(rep, tag=''):
    """the stones a search draws, [(number, point, colour)] in order"""
    a, b = rep['marks']['teban' + tag], rep['marks']['result' + tag]
    return [(e[4], board_name(*e[1:3]), e[3]) for e in rep['drawn'][a:b] if e[0] == 'draw_number_stone']


def deepest_read(rep):
    """the longest line of the search: [(number, point, colour)]"""
    line, best = [], []
    for r in drawn_reads(rep):
        line = line[:r[0] - 1] + [r]
        best = list(line) if len(line) >= len(best) else best
    return best


def run(upto=None, route='end'):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m, SOUND_ITEMS if route == 'sound' else None)
    if route == 'sound':
        # the editor's array of sounds (KE_WINDOW.ESP): psi/celplace.py's
        # stand-in, which this run shares
        import celplace
        import espc
        with open(os.path.join(celplace.OWN, 'expandable_array.esp'), encoding='utf-8') as f:
            ts, failed = espc.compile_text(f.read(), 'simpos')
        assert not failed and not any(t.refusals for t in ts), failed
        for t in ts:
            t.standin = True
            sess.m.lib.add(t)
    clock_model(sess.m)
    if route in ('values', 'links', 'shicho', 'hokaku'):
        sess.drawn, sess.drawn_at = draw_log(sess.m), {}
    if route == 'line' and not os.environ.get('SIMPOS_RS232C'):
        import serial_line
        sess.m.serial, sess.far = serial_line.gog_line(LINE_MOVES)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            if hasattr(sess, 'drawn'):
                sess.drawn_at[name] = len(sess.drawn)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


# The demo's chess clock (CH_CLOCK.ESP:32-62, HELD) is a process looping
# `wait(Obj)` (its time one second on, an alarm_watch on_at/2 at it, then
# the watch's wait/1) and a redraw of both clock faces (TSKCLOCK.ESP:57-61
# reads the present time, `:now(#time,..)`).  The alarm_watch stand-in has
# no clock (its wait/1 returns at once), so the loop never yields.
# THE VIRTUAL CLOCK (OURS, owner decision 1, 2026-12-10: "a virtual clock
# that the driver advances one tick per input"):
#   - the present time is time's class slot `clock` (time.esp now/2), in
#     milliseconds, 0 at the start;
#   - each input batch the driver gives (an idle moment: every process
#     waits, and the bridge's idle hook gives the session's next events)
#     is one tick: the clock goes TICK_MS on, and every watch whose
#     process waits is woken with the printed stream put/2 on a stream of
#     its own (TM-100 Fig. 3.6), put by the same idle interrupt as the
#     input;
#   - an alarm_watch's wait/1 returns at once when the time it was set at
#     (on_at/2) has come; else its process gets on the watch's stream (the
#     printed get/2, which suspends it) until the next tick.
# A tick is never queued for a watch that is not waiting: a later wait/1
# reads the time, so a loop that fell behind catches up at once.  Nor for
# a watch whose process is no longer suspended (chess_clock close/1
# terminates its process, CH_CLOCK.ESP:52-54: the printed resume/2 then
# fails, and so would the put).
TICK_MS = 1000
STREAMS = 4                     # watch streams, made before the run


def clock_model(m, ticks=None):
    """TICKS(puts): whether an idle batch is a tick (default: every one;
    gog_kl1.py's batches are also PIMOS's packets, which are not)"""
    import kl0 as K
    T = K.ClassRef('simpos##time')
    m.set_slot(T, 'clock', 0)
    free = [K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])[0][0]
            for _ in range(STREAMS)]
    streams, waiting = {}, []
    state = {'hooked': None, 'ticks': 0}

    def hook(mm):
        puts = state['hooked'](mm)
        if puts and (ticks is None or ticks(puts)):
            state['ticks'] += 1
            mm.set_slot(T, 'clock', K.deref(mm.get_slot(T, 'clock')) + TICK_MS)
            puts = list(puts) + [(s, K.Atom("tick")) for s, p in waiting
                                 if K.deref(mm.get_slot(p, "status")) == K.Atom("suspended")]
            del waiting[:]
        return puts

    def wait(mm):
        if mm.idle_hook is not hook:
            state['hooked'], mm.idle_hook = mm.idle_hook, hook
        w = K.deref(mm.x[0])
        a = K.deref(mm.get_slot(w, 'alarm'))
        due = K.deref(mm.get_slot(a, 'count')) if isinstance(a, K.Instance) else 0
        if due <= K.deref(mm.get_slot(T, 'clock')):
            return mm.proceed()
        if id(w) not in streams:
            if not free:
                raise K.Refusal('not stood in', 'gog_esp clock: more than %d alarm_watches wait'
                                % STREAMS)
            streams[id(w)] = (w, free.pop(0))
        s = streams[id(w)][1]
        waiting.append((s, mm.running_process()))
        mm.x[0], mm.x[1] = K.Var(), s          # :get(S, Tick), the receiver last
        return mm.dispatch(s, 'get', 2)
    m.models[('simpos##alarm_watch', 'instance', 'wait', 1)] = wait
    m.clock_state = state


def info_text(psi):
    """The information window's text (its editor buffer: the moves, the
    thinking times PIMOS reports, the judgement): the longest of the
    process's information_disp_window instances (OURS), shown or not: with
    the big board up they are on the standard board, which is hidden"""
    import gc
    import kl0 as K
    import knov
    m, texts = psi.m, ['']
    gc.unfreeze()           # tools/simpos_live.py freezes at quiet moments
    for w in [o for o in gc.get_objects() if isinstance(o, K.Instance)
              and o.cid == 'cgs##information_disp_window']:
        i = K.deref(m.get_slot(w, 'interpreter'))
        if isinstance(i, K.Instance):
            b, v = K.deref(m.get_slot(i, 'original_buffer')), K.Var()
            m.reset()
            for _ in m.solve_send(b, 'contents', [v, b]):
                texts.append(knov.jis_text(K.resolve(v).codes()))
                break
    return max(texts, key=len)


def where(sess):
    import disc
    return disc.where(sess)


def waits(sess):
    """where each process not running waits: for every process the
    dispatcher holds (Machine.saved), its first three cgs## frames, the
    processes with none left out; sorted (OURS, the report's view)"""
    m = sess.m
    out = []
    for _p, regs in m.saved.values():
        frames, k = [], regs[3]
        if regs[0] and regs[0] != ('halt',):
            frames.append(regs[0])
        while k and k != ('halt',) and len(frames) < 25:
            frames.append(k)
            e = k[2]
            k = e.cont if e is not None else None
        names = []
        for f in frames:
            try:
                names.append('%s @%x' % (f[0].id, f[1]))
            except Exception:
                pass
        cgs = [n for n in names if n.startswith('cgs##')][:3]
        if cgs:
            out.append(cgs)
    return sorted(out)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'end'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            cs = sess.m.clock_state
            r = dict(stages=list(frames), where=where(sess), dots=dots, ticks=cs['ticks'],
                     clock=sess.m.get_slot(__import__('kl0').ClassRef('simpos##time'), 'clock'),
                     info=info_text(sess), waits=waits(sess),
                     sounds=[p['data'].hex() for p in sess.m.sound.plays] if hasattr(sess.m, 'sound') else [])
            if hasattr(sess, 'drawn'):
                r['drawn'], r['marks'] = sess.drawn, sess.drawn_at
            if hasattr(sess, 'far'):
                r['line'] = dict(sent=sess.m.serial.log, got=sess.far.got, bad=sess.far.bad,
                                 mode=sess.m.serial.mode, open=sess.m.serial.is_open)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'gog_esp_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced, %d missing' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced']), len(rep['missing'])))
        for k in ('dropped', 'replaced', 'missing'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
