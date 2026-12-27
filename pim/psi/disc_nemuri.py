#!/usr/bin/env python3
"""DISC's own demonstration text, `nemuri`, against the analysis printed at
FGCS'92 (docs/literature_review_2026-12-27.md section 2.1).  OURS.

    python3 -I psi/disc_nemuri.py trees          (about 10 s)
        the held tjbunmyaku##struct process/4 run on each paragraph's
        relation sequence: every candidate tree with the held score, and
        where the printed tree stands
    python3 -I psi/disc_nemuri.py display [--png DIR]   (about 10 s)
        the held demo_disp's "display" on nemuri, chapter 2

The printed analysis: docs/nonlocal/lit/fgcs/1992/FGCS92jp-demo/
92jDEMO22.pdf pp. 117-120 (the text, the relation sequence, the constrained
sequence, the final tree).  The text is chapter 2 of the archive's
DATA/nemuri_a.data, 14 sentences in 4 paragraphs (HELD), and
DATA/nemuri_d.data holds the final tree cut by paragraph (HELD).

Two OURS steps make the display read nemuri's trees:
- BUNMYAKU:display2.data is given DATA/nemuri_d.data's text.  The held
  preio_for_display (demo_disp.esp:159-166) always opens display2.data;
  the line that named "<file>_d.data" is commented out at :163.
- a system-menu item for tjbunmyaku##demo_disp, the class the held
  demo_menu.esp's "display" item starts (exec_display/1).
The archive is read in memory only; nothing from it is written here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

E = '\u03b5'                    # the relation "none stated" (HELD symbol)
# Each paragraph of chapter 2: its relation sequence and its tree, from the
# printed final structure (PRINTED p.120), sentences numbered 1-14, relation
# names as nemuri_d.data's.  `chapter` is the tree over the 4 paragraphs.
PRINTED = {
    'chapter': ([1, 'douretsu', 2, 'heiretsu', 3, 'junsetsu', 4],
                [1, 'douretsu', [[2, 'heiretsu', 3], 'junsetsu', 4]]),
    '1': ([1, E, 2, 'hosoku', 3], [1, E, [2, 'hosoku', 3]]),
    '2': ([4, 'hosoku', 5, E, 6, 'junsetsu', 7],
          [4, 'hosoku', [[5, E, 6], 'junsetsu', 7]]),
    '3': ([8, 'taihi', 9, 'append', 10], [[8, 'taihi', 9], 'append', 10]),
    '4': ([11, 'douretsu', 12, E, 13, E, 14],
          [11, 'douretsu', [12, E, [13, E, 14]]]),
}
# the same with the marks of the printed constrained sequence (p.119) that
# fall inside one paragraph: `2 @`, and `[ 5 .. 7 ]`
MARKED = {
    '1': [1, E, 2, '@', 'hosoku', 3],
    '2': [4, 'hosoku', '[', 5, E, 6, 'junsetsu', 7, ']'],
}


def held_trees():
    """{chapter or paragraph: tree} of nemuri_d.data's first candidate
    (HELD), a run of equal relations nested to the right as the booklet
    prints it"""
    import re
    import disc
    text = disc.text('DATA/nemuri_d.data').replace('\n', ' ')
    out = {}
    for m in re.finditer(r'(chap|para)\(2,(\w+), *(?=\[)', text):
        trees = _read(text, m.end())[0]         # [[[Tree,Tree,Display],Score]..]
        out['chapter' if m[1] == 'chap' else m[2]] = nest(trees[0][0][0])
    return out


def _read(s, i=0):
    """a term of numbers, names and lists -> (value, end)"""
    while s[i] == ' ':
        i += 1
    if s[i] == '[':
        out, i = [], i + 1
        while True:
            v, i = _read(s, i)
            out.append(v)
            while s[i] == ' ':
                i += 1
            i += 1
            if s[i - 1] == ']':
                return out, i
    j = i
    while j < len(s) and s[j] not in ',[] ':
        j += 1
    w = s[i:j]
    return (int(w) if w.isdigit() else w), j


def nest(t):
    if not isinstance(t, list):
        return t
    if len(t) > 3:
        t = [t[0], t[1], t[2:]]
    return [nest(t[0]), t[1], nest(t[2])]


def candidates(m, seq, limit=30):
    """[(tree, score)] of the held struct process/4, best first; LIMIT as
    the held through passes to struct execute/2 (30)"""
    import kl0 as K

    def term(x):
        if isinstance(x, list):
            t = K.Atom('[]')
            for y in reversed(x):
                t = K.Cons(term(y), t)
            return t
        return x if isinstance(x, int) else K.Atom(x)

    def back(t):
        t = K.deref(t)
        if isinstance(t, K.Cons):
            out = []
            while isinstance(t, K.Cons):
                out.append(back(t.args[0]))
                t = K.deref(t.args[1])
            return out
        if isinstance(t, K.Atom):
            return [] if t.name == '[]' else t.name
        return t
    m.reset()
    sols = K.call_class_method(m, 'tjbunmyaku##struct', 'process',
                               [limit, term(seq), K.Var()], 1)
    return [(nest(t), s) for t, s in back(sols[0][2])] if sols else []


def machine():
    import disc
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    disc.install(sess.m)
    return sess.m


# ------------------------------------------------------------ the display
DISPLAY_ITEM = '{"display", tjbunmyaku##demo_disp}'
STAGES = [                      # positions MEASURED on the drawn screens
    ('menu', ['click r 640 560', 'click r 640 560', 'quiet']),
    ('demo_display', ['click l 977 685', 'quiet']),
    ('display', ['click l 70 95', 'quiet']),
    # the first click after "display" is answered "set the chapter number
    # again" (context.esp chap_select/3's second clause); the message
    # window waits for a click
    ('message', ['click l 280 26', 'quiet']),
    ('dismissed', ['click l 400 37', 'quiet']),
    ('chapter', ['click l 280 26', 'quiet', ('text', '2'), 'key enter', 'quiet']),
]


def display():
    """-> disc.run()'s (session, stop, frames) on nemuri, chapter 2"""
    import disc
    saved = disc.MENU_ITEMS, disc.data_files, disc.script

    def data_files():
        files = saved[1]()
        trees = next(t for _, n, t in files if n == 'nemuri_d.data')
        return [(d, n, trees if n == 'display2.data' else t) for d, n, t in files]
    disc.MENU_ITEMS = saved[0] + (DISPLAY_ITEM,)
    disc.data_files = data_files
    disc.script = lambda upto=None, route='pool': STAGES
    try:
        return disc.run()
    finally:
        disc.MENU_ITEMS, disc.data_files, disc.script = saved


def main(argv):
    if argv[:1] == ['trees']:
        m = machine()
        for key, (seq, tree) in PRINTED.items():
            c = candidates(m, seq)
            at = [i + 1 for i, (t, _) in enumerate(c) if t == tree]
            print('%-8s %d candidates, the printed tree is no. %s' % (key, len(c), at))
            for t, s in c:
                print('   %4d %s%s' % (s, t, '  <- printed' if t == tree else ''))
        return 0
    if argv[:1] == ['display']:
        sess, stop, frames = display()
        print('stop:', stop)
        if '--png' in argv:
            import tutorial
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'disc_nemuri_%d_%s.png' % (i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
