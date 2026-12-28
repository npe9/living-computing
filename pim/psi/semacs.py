#!/usr/bin/env python3
"""SEMACS (Syntax-directed Extension of pMACS), ICOT's structure editor on
Pmacs (1988-89), RECONSTRUCTED-FROM-MANUAL (TM-784, TM-639; gaps row
RCN-semacs).  OURS code: neither report prints any source.  The ESP is
psi/semacs/*.esp, the page psi/readme/semacs.md.

    python3 -I psi/semacs.py run [--png DIR] [--upto STAGE]
        installed by the Librarian, the grammar made by :pre_parse in the
        debugger (p18), SEMACS chosen from the system menu, and a session:
        both modes, the grammar guide, the tree window, files, buffers
    python3 -I psi/semacs.py keys GRAMMAR TEXT KEY ...
        TEXT parsed, then each KEY (C-n, M-n, /) and the area after it

INSTALL (TM-784's first four pages): the grammars under the logical name
`grm:`, the item SEMACS in login.com.  There the program comes as a
package template file from a floppy, which is lost; here the source is
catalogued by the Librarian's Execute (MAKESEMACS.COM, OURS).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm'),
                os.path.join(HERE, '..', 'ref', 'pimm')]
SRC = os.path.join(HERE, 'semacs')
LIMIT = 20
PACKAGE = 'user'
HOME = '>sys>user>pmpsi'
GRM = HOME + '>grm'
FILES = ('util', 'generator', 'parser', 'printer', 'tree', 'buffer', 'guide', 'treewin', 'editor', 'window', 'program')
GRAMMARS = ('example', 'test')
MENU_ANCHOR = '{"pattern editor",simpos##pattern_editor}'
MENU_ITEM = '{"SEMACS",  user##semacs}'
LOGICAL = '"me"    := [ "user:pmpsi" ] ,'
SEMACS_ITEM = (730, 701)                # the system menu's eighth row (as fghc.py)


def source(name):
    with open(os.path.join(SRC, name), encoding='utf-8') as f:
        return f.read()


def command_file():
    """every file twice: the stand-in Librarian resolves a class name when
    the class naming it is catalogued, and these name each other"""
    names = ['%s.esp' % f for f in FILES] * 2 + ['grm>%s.ppi' % g for g in GRAMMARS]
    return '[%s].\n' % ',\n '.join('fxd("%s")' % n for n in names)


def place(m):
    import chal
    import simpos_fs as FS
    import txtstrct
    f = chal.file_entry(m, 'login.com')
    held = FS.text_of(m.get_slot(f, 'contents').codes())
    if MENU_ITEM not in held:
        assert held.count(MENU_ANCHOR) == 1 and held.count(LOGICAL) == 1, 'login.com changed'
        held = held.replace(MENU_ANCHOR, MENU_ANCHOR + ',\n           ' + MENU_ITEM)
        chal.set_text(m, f, held.replace(LOGICAL, LOGICAL + '\n        "grm"   := [ ">sys>user>pmpsi>grm" ] ,'))
    txtstrct.put_file(m, HOME, 'MAKESEMACS.COM', command_file())
    for n in FILES:
        txtstrct.put_file(m, HOME, n + '.esp', source(n + '.esp'))
    for n in sorted(os.listdir(os.path.join(SRC, 'tests'))):
        txtstrct.put_file(m, GRM, n, source('tests/' + n))


def term(x):
    """a Python value as the machine's: list, tuple = vector, str = atom, int"""
    import kl0 as K
    if isinstance(x, list):
        out = K.Atom('[]')
        for e in reversed(x):
            out = K.Cons(term(e), out)
        return out
    if isinstance(x, tuple):
        return K.Vec([term(e) for e in x])
    return K.Atom(x) if isinstance(x, str) else x


def value(x):
    """and back"""
    import kl0 as K
    x = K.deref(x)
    if isinstance(x, K.Cons):
        out = []
        while isinstance(x, K.Cons):
            out.append(value(x.args[0]))
            x = K.deref(x.args[1])
        return out
    if isinstance(x, K.Vec):
        return tuple(value(e) for e in x.args)
    if isinstance(x, K.Atom):
        return [] if x.name == '[]' else x.name
    return x


def codes(text):
    import esp_reader
    import kl0 as K
    return esp_reader.text_codes(K, text)


def text(cs):
    import simpos_fs as FS
    return ''.join('\n' if c == 10 else FS.text_of([c]) for c in cs)


class Alone:
    def __init__(self):
        import espc
        import kl0 as K
        import simpos_live as SL
        self.m = SL.Session(SL.Screen(None)).m
        defs = []
        for n in [f + '.esp' for f in FILES] + ['tests/%s.ppi' % g for g in GRAMMARS]:
            d, bad = espc.parse_text(source(n), n)
            assert not bad and not espc.source_refusals(d, n), (n, bad, espc.source_refusals(d, n))
            defs += d
        ts, self.failed = espc.compile_classes(defs, PACKAGE)
        self.refusals = [(t.id, r) for t in ts for r in t.refusals]
        for t in ts:
            self.m.lib.add(t)
        place(self.m)
        self.m.set_slot(K.ClassRef(PACKAGE + '##parser_generator'), 'directory', K.Str(GRM + '>'))

    def call(self, cls, name, *args):
        import signal

        import kl0 as K

        def over(_sig, _frame):
            raise RuntimeError('%s: still running after %d s' % (name, LIMIT))
        old = signal.signal(signal.SIGALRM, over)
        signal.alarm(LIMIT)
        try:
            self.m.reset()
            r = K.call_class_method(self.m, '%s##%s' % (PACKAGE, cls), name, list(args), limit=1)
            return r[0] if r else None
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)

    def generate(self, name):
        import kl0 as K
        import simpos_fs as FS
        r = self.call('parser_generator', 'generate', K.Str(name), K.Var())
        return FS.text_of(K.deref(r[1]).codes())

    def grammar(self, name):
        import kl0 as K
        r = self.call('semacs_grammar', 'get', K.Str(name), K.Var())
        return r and K.deref(r[1])

    def parse(self, name, symbol, txt):
        import kl0 as K
        r = self.call('semacs_parser', 'parse', self.grammar(name), term(symbol), term(codes(txt)), K.Var())
        return r and value(r[3])

    def show(self, name, tree):
        """(the text a tree is printed as, its extents)"""
        import kl0 as K
        r = self.call('semacs_printer', 'print', self.grammar(name), term(tree), K.Var(), K.Var())
        return r and (text(value(r[2])), value(r[3]))


KEYS = {'ESC': 0x1b, 'RET': 13, 'BS': 8}


class Editor(Alone):
    """a SEMACS window on the screen, its commands given one at a time"""

    def __init__(self, grammars=GRAMMARS):
        import kl0 as K
        super().__init__()
        for g in grammars:
            self.generate(g)
        r = self.call('semacs', 'goal', K.Var())
        assert r, 'no window'
        self.w = K.deref(r[0])
        self.i = K.deref(self.m.get_slot(self.w, 'interpreter'))

    def send(self, obj, name, *args):
        self.m.reset()
        return next(iter(self.m.solve_send(obj, name, list(args) + [obj])), None)

    def code(self, key):
        """`C-x`, `ESC`, `mouse#mm`, or a character"""
        import kl0 as K
        if key in KEYS:
            return KEYS[key]
        if key.startswith('C-'):
            return ord(key[2]) & 0x1f
        return K.Atom(key) if key.startswith('mouse#') else codes(key)[0]

    def do(self, keys, typed=''):
        """KEYS (`C-x C-p`, `M-n` for ESC n) with TYPED, `\r` ended lines or
        a list of keys, waiting for the prompts -> the screen's state"""
        ks = [k for w in keys.split() for k in (['ESC', w[2:]] if w.startswith('M-') else [w])]
        ts = typed if isinstance(typed, list) else ['RET' if c == '\r' else c for c in typed]
        for t in ts:
            self.send(self.i, 'input', self.code(t))
        for k in ks:
            self.send(self.i, 'dispatch', self.code(k))
        self.send(self.w, 'refresh')
        return self.state()

    def buffer(self):
        import kl0 as K
        v = K.Var()
        self.send(self.w, 'current_buffer', v)
        return K.deref(v)

    def slot(self, obj, name):
        import kl0 as K
        return K.deref(self.m.get_slot(obj, name))

    def echo(self):
        import simpos_fs as FS
        return FS.text_of(self.slot(self.w, 'echo').codes())

    def state(self):
        """(mode, text, the area's or box's text or None, the echo line)"""
        import kl0 as K
        b = self.buffer()
        v = K.Var()
        self.send(b, 'text', v)
        t = text(value(v))
        f, e = value(self.slot(b, 'box_from')), value(self.slot(b, 'box_to'))
        return value(self.slot(b, 'kind')), t, None if f == 'none' else t[f:e], self.echo()

    def type(self, txt):
        for c in codes(txt):
            self.send(self.i, 'dispatch', 13 if c == 10 else c)


# ---------------------------------------------------------- the drive

DEBUGGER_AT = (900, 150)
IN_WINDOW = (300, 200)                  # inside semacs_1
TREE = (240, 420, 900, 700)             # where the tree window is swept
EXIT = (TREE[0] + 4 + 11 * 24, TREE[3] - 12)


def typed(txt, end='key enter'):
    return [('text', txt), end, 'quiet']


def ctrl(*ks):
    return ['ctrlkey %s' % k for k in ks] + ['quiet']


def box(depth, half_row):
    """the middle of a box of the tree window (treewin.esp corner/3)"""
    return TREE[0] + 6 + 76 * depth + 30, TREE[1] + 20 + 14 * half_row + 11


def double(x, y, button='m'):
    return ['click %s %d %d' % (button, x, y)] * 2 + ['quiet']


def item(k, at, head=0):
    """the double click of the middle button on a menu's Kth item, the menu
    opened at AT (a row 16 dots, the first 28 below: MEASURED)"""
    return double(at[0] + 100, at[1] + 28 + 16 * (k - 1 + head))


def plan():
    import astron
    import simpos_tools as ST
    return [
        ('1_librarian', ST.menu('librarian')),
        ('2_make', astron.librarian('fxd("MAKESEMACS.COM").')),
        ('3_debugger', ST.menu('debugger')),
        ('4_pre_parse', typed(':pre_parse(#parser_generator).') + typed('test.')      # p18
         + ['click l %d %d' % DEBUGGER_AT, 'quiet'] + typed(':pre_parse(#parser_generator).') + typed('example.')),
        ('5_start', ['click r %d %d' % ST.SYSTEM_MENU, 'click r %d %d' % ST.SYSTEM_MENU, 'quiet',
                     'click l %d %d' % SEMACS_ITEM, 'quiet',
                     'click l 40 40', 'quiet', 'click l 560 380', 'quiet']),           # p19
        ('6_string', typed('a(b(c(d(e))))', 'quiet') + ctrl('x') + typed('h', 'quiet')),
        ('7_structure', ctrl('x', 'p') + typed('test') + typed('')),                   # Fig. 4-2 A
        ('8_string', ctrl('x', 't')),                                                  # Fig. 4-2 C
        ('9_file', ctrl('x', 'f') + typed('me:TEST3') + typed('a(a1,a2)', 'quiet')
         + ctrl('x', 'p') + typed('test') + typed('')),
        ('10_tree', ['key esc'] + typed('t', 'quiet')
         + ['click l %d %d' % TREE[:2], 'quiet', 'click l %d %d' % TREE[2:], 'quiet']),  # Fig. 5-1
        ('11_tree_guide', double(*box(3, 4))),                                         # Fig. 5-7 (ii)
        ('12_tree_expanded', item(1, box(3, 4), head=1)),                              # (iii)
        ('13_tree_exit', ['click l %d %d' % EXIT, 'quiet']),                           # Fig. 5-2
        ('14_reflected', ['click l %d %d' % (EXIT[0] + 90, EXIT[1] + 28), 'quiet']),
        ('15_guide', ctrl('x', 'f') + typed('me:PROG') + typed('if n>1 then $statement', 'quiet')
         + ctrl('x', 'p') + typed('example') + typed('')
         + ['key esc'] + typed('n', 'quiet') + ['moveto %d %d' % IN_WINDOW] + ctrl('x') + typed('g', 'quiet')),  # Fig. 4-6
        ('16_detail', ['click l %d %d' % (IN_WINDOW[0] + 100, IN_WINDOW[1] + 28), 'quiet']),  # Fig. 4-7: < expr >
        ('17_expanded', ['click l 900 800', 'quiet'] + ['moveto %d %d' % IN_WINDOW] + ctrl('x') + typed('g', 'quiet')
         + item(3, IN_WINDOW)),                                                        # TM-639 Fig. 2.2-2
        ('18_saved', ctrl('x', 'w') + typed('me:PROG')),
        ('19_string', ctrl('x', 't') + double(*IN_WINDOW)),                            # Fig. 4-8
        ('20_buffer', ['click l %d %d' % (IN_WINDOW[0] + 100, IN_WINDOW[1] + 28 + 32), 'quiet']),
        ('21_visited', ctrl('x', 'v') + typed('me:PROG')),                             # p36: structure mode
    ]


def run(upto=None, stages=None):
    import simpos_tools as ST
    return ST.run(stages or plan(), prepare=place, stages=upto)


def main(argv):
    if argv[:1] == ['keys'] and argv[2:]:
        e = Editor()
        e.type(argv[2])
        for k, t in [('C-x C-p', argv[1] + '\r\r')] + [(k, '') for k in argv[3:]]:
            mode, _text, area, echo = e.do(k, t)
            print('%-8s %-9s %s' % (k, mode, (area or '').replace('\n', '\n' + ' ' * 19)))
        return 0
    if argv[:1] == ['run']:
        import tutorial
        out = argv[argv.index('--png') + 1] if '--png' in argv else None
        _sess, stop, frames = run(argv[argv.index('--upto') + 1] if '--upto' in argv else None)
        print('stop:', stop)
        if out:
            os.makedirs(out, exist_ok=True)
            for k, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'semacs_%s.png' % k))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
