#!/usr/bin/env python3
"""APRICOT/0, the hypothetical reasoning system of ICOT's fifth laboratory
(ESP on SIMPOS, PSI-II, 1989), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/apricot.py compile
    python3 -I psi/apricot.py testp | example1 | meeting [--debug] [--png DIR]

HELD: the program, inside KNOV (IFS No.21, kbms-clp/simpos/knov.tar.Z,
src/system/).  Its manual is TM-676 (Ota and Inoue, January 1989).  The 22
files the manual says to catalogue (PDF p20, section 4) are all there, and its
two ATMS example programs too (testp.esp, example1.esp).  KNOV itself
catalogues 14 of the 22 (psi/knov.py).

THE ORACLES (PRINTED, TM-676):
  - testp, the pairing problem (PDF p8): two solutions;
  - example1 (PDF p7): the environments of five nodes, printed as a program
    only; the format of the display is Fig. 5 (PDF p6);
  - the meeting plan, Fig. 9's rule set (PDF p12): added, run, and
    browsed as Fig. 14 and Fig. 15 (PDF p19), from the menus of PDF p16-17.
Third-party files are read in memory only.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import knov             # noqa: E402  (the archive, its texts)

# TM-676 PDF p20, in its order; then the examples of PDF p7-8
FILES = ('ana ap atms con env ie in int int_s matms net node print ratms renv union rete_print trans rin sol runion '
         'sch').split()
EXAMPLES = ['example1', 'testp']
PACKAGE = 'user'

# TM-676 PDF p12, Fig. 9 (PRINTED), in the file m.rule (PDF p18)
RULES = """矛盾1::
        出席可能(X,P,W),
        出席不可能(X,P,W)
->
        [].

矛盾2::
        空き会議室(No,W),
        予約済み(No,W)
->
        [].

出席可能::
        出席候補(X,P),
        日(W)
->
        assume(出席可能(X,P,W)).

空き会議室::
        会議室(No),
        日(W)
->
        assume(空き会議室(No,W)).

会議開催::
        出席可能(a,Ia,W),
        出席可能(b,Ib,W),
        空き会議室(No,W)
->
        開催(W,No,a(Ia),b(Ib)).

出席候補(a,本人).
出席候補(a,代理人).
出席候補(b,本人).
出席候補(b,代理人).
会議室(212).
会議室(213).
日(月曜日).
日(火曜日).
出席不可能(a,代理人,月曜日).
出席不可能(b,本人,火曜日).
月曜日予約済み::空き会議室(No,月曜日)->[].
予約済み(213,火曜日).
"""


def compile_package(texts=None):
    """-> (templates, {class: refusal}, [refused methods])"""
    import espc
    defs = []
    for n in FILES + EXAMPLES:
        d, nerr = espc.parse_text((texts or {}).get(n) or knov.text('src/system/%s.esp' % n), n)
        if nerr or espc.source_refusals(d, n):
            raise SystemExit('%s.esp: not read whole' % n)
        defs += d
    ts, failed = espc.compile_classes(defs, PACKAGE)
    return ts, {c: str(e) for c, e in failed.items()}, [(t.id, k, w, str(x)) for t in ts for k, w, x in t.refusals]


def prepare(texts=None, rules=RULES, debug=0):
    def install(m):
        import drawing as D
        import kl0 as K
        import mendels
        import txtstrct
        ts, failed, refused = compile_package(texts)
        assert not failed and not refused, (failed, refused)
        if not hasattr(m, 'catalogue'):
            m.catalogue = {}
        for t in ts:
            m.lib.add(t)
            m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
        # `+#apricot0!debug:=1`, the trace of Fig. 14 (PDF p16)
        m.set_slot(K.ClassRef(PACKAGE + '##apricot0'), 'debug', debug)
        txtstrct.put_file(m, knov.me_path(m), 'm.rule', rules)
        D.add_items(m, ['{"APRICOT/0", user##apricot0}'])       # PDF p20: the login file's item
        mendels.install_fonts(m)
        # putl/2 begins a line, it does not end one (pmacs_window.esp THE LINE
        # BEGUN, a switch): Fig. 5, 14 and 15 print `<Node>:a`, `<Label>:[1]`,
        # `?-Pattern:...` and `*...` on one line, and the program writes each
        # with putl/2 and then putt/2 or gett/2 (int.esp, print.esp, ap.esp)
        m.set_slot(K.ClassRef('simpos##pmacs_window'), 'line_first', K.Atom('on'))
        # the window keeps its size in dots when it is given its font: ap.esp
        # makes it size(620,900), position(620,20), which fits the screen
        m.set_slot(K.ClassRef('simpos##pmacs_window'), 'font_refit', K.Atom('on'))
    return install


def listener(goal):
    import simpos_tools as TT
    return [('goal', TT.menu('debugger') + [('text', goal), 'key enter', 'quiet'])]


def windows(m):
    """the pmacs_windows made, first first: their buffers' texts"""
    import kl0 as K
    out = []
    for w in m.apricot_windows:
        b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
        m.reset()
        v = K.Var()
        for _ in m.solve_send(b, 'contents', [v, b]):
            out.append(knov.jis_text(K.resolve(v).codes()))
    return out


def run(plan, texts=None, rules=RULES, stages=None, debug=0):
    """-> (session, stop, frames, the windows' texts)"""
    import kl0 as K
    import simpos_tools as TT
    made, orig = [], K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid == 'simpos##pmacs_window':
            made.append(inst)
        return inst
    K.new_instance = recording
    try:
        sess, stop, frames = TT.run(plan, prepare(texts, rules, debug), stages)
    finally:
        K.new_instance = orig
    sess.m.apricot_windows = made
    return sess, stop, frames, windows(sess.m)


# the top menu's rows (MEASURED on the drawn screen)
TOP = ['add', 'remove', 'run', 'browse', 'scroll', 'exit']


def top(item):
    return ['click l 45 %d' % (27 + 16 * TOP.index(item)), 'quiet']


def answer(text):
    """typed in the APRICOT/0 window"""
    return ['click l 900 700', 'quiet', ('text', text), 'key enter', 'quiet']


BROWSE = ['network', 'in datum', 'out datum', 'environments', 'NG', 'do_it']


def browse(*items):
    out = []
    for i in items + ('do_it',):
        out += ['click l 125 %d' % (103 + 16 * BROWSE.index(i)), 'quiet']
    return out


WHICH_ALL = ['click l 176 228', 'quiet']        # the WHICH menu opens at the click on do_it


def meeting(schedule=False):
    """TM-676 PDF p18-19: Fig. 9's rules added, the network, the inference, its
    results.  Fig. 15 asks for the pattern 開催(_,_,_,_); the drive types no
    kanji, so it asks for all and the reader picks those (OURS)"""
    import drawing as D
    return [('1_menu', D.menu_item(8)), ('2_add', top('add') + answer('m.')),
            ('3_network', top('browse') + browse('network')),
            ('4_run', top('run') + ['click l 120 %d' % (86 + 16 * schedule), 'quiet']),
            ('5_browse', top('browse')),
            ('6_in', browse('in datum') + WHICH_ALL),
            ('7_out', top('browse') + browse('out datum') + WHICH_ALL)]


def sections(text):
    """{title: [lines]} of what BROWSE wrote, by its `***  TITLE  ***` lines"""
    out, cur = {}, None
    for ln in text.split('\n'):
        t = ln.strip()
        if t.startswith('***') and t.endswith('***') and not t.startswith('*** Env'):
            cur = out.setdefault(' '.join(t.strip('* ').split()), [])
        elif cur is not None:
            cur.append(t.replace(' ', ''))
    return out


PLANS = {'testp': lambda: listener(':goal(#user##testp,N,S).'),
         'meeting': meeting, 'schedule': lambda: meeting(True),
         'example1': lambda: listener(':goal(#user##example1).') + [('second', ['key enter', 'quiet'])]}


def main(argv):
    if argv[:1] == ['compile']:
        ts, failed, refused = compile_package()
        print('%d classes, %d refused, %d methods refused' % (len(ts), len(failed), len(refused)))
        return 0
    if not argv or argv[0] not in PLANS:
        print(__doc__)
        return 2
    import tutorial
    _sess, stop, frames, texts = run(PLANS[argv[0]](), debug=int('--debug' in argv))
    print('stop:', stop)
    for i, t in enumerate(texts):
        print('--- window %d\n%s' % (i, t))
    if '--png' in argv:
        out = argv[argv.index('--png') + 1]
        os.makedirs(out, exist_ok=True)
        for k, rows in frames.items():
            tutorial.png(rows, os.path.join(out, 'apricot_%s_%s.png' % (argv[0], k)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
