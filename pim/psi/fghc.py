#!/usr/bin/env python3
"""The FGHC system v1.33 of TM-177 (宮崎敏彦, ICOT, June 1986), an FGHC
interpreter in ESP on SIMPOS, RECONSTRUCTED-FROM-MANUAL (gaps row
RCN-fghc_system).  OURS code: the guide prints no source.  The ESP is
psi/fghc/*.esp, the page psi/readme/fghc.md.

    python3 -I psi/fghc.py run [--png DIR] [--upto STAGE]
        the guide's own way in (p6 §5-1): the Librarian's Execute runs
        MAKEFGHC.COM, `FGHC` is chosen from the system menu, then
        appendix 3's session (Consult test2; element, nrev, the deadlock)
        and the State, Spy, trace and `@` steps; prints both windows
    python3 -I psi/fghc.py solve FILE GOAL ...
        FILE.ghc of psi/fghc/tests consulted, each GOAL run, no screens

INSTALL (p6 §5-1 (a)-(e)): the source files placed in the user's
directory, MAKEFGHC.COM beside them, and the class registered in
login.com (its item's text and place OURS).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm'),
                os.path.join(HERE, '..', 'ref', 'pimm')]

SRC = os.path.join(HERE, 'fghc')
LIMIT = 10                              # s; the slowest test goal takes under 1
PACKAGE = 'user'                        # the login's default; the guide names none
HOME = '>sys>user>pmpsi'
FILES = ('util', 'fghcopr', 'state', 'output', 'kb', 'trans', 'builtin', 'inter', 'debug',
         'io_control', 'scheduler', 'aldeb', 'window', 'compiler', 'spycre', 'top')
MENU_ANCHOR = '{"pattern editor",simpos##pattern_editor}'
MENU_ITEM = '{"FGHC",    user##fghc_system}'


def source(name):
    with open(os.path.join(SRC, name + '.esp'), encoding='utf-8') as f:
        return f.read()


def example(name):
    with open(os.path.join(SRC, 'tests', name), encoding='utf-8') as f:
        return f.read()


def command_file():
    """MAKEFGHC.COM.  Every file is catalogued twice: the stand-in
    Librarian resolves a class name when the class naming it is
    catalogued, and these name each other (as psi/astron.py)"""
    return '[%s].\n' % ',\n '.join('fxd("%s.esp")' % n for n in FILES + FILES)


def place(m):
    """p6 §5-1 (a), (b), (d)"""
    import chal
    import simpos_fs as FS
    import txtstrct
    for n in FILES:
        txtstrct.put_file(m, HOME, n + '.esp', source(n))
    for n in sorted(os.listdir(os.path.join(SRC, 'tests'))):
        txtstrct.put_file(m, HOME, n, example(n))
    txtstrct.put_file(m, HOME, 'MAKEFGHC.COM', command_file())
    f = chal.file_entry(m, 'login.com')
    held = FS.text_of(m.get_slot(f, 'contents').codes())
    assert held.count(MENU_ANCHOR) == 1, "login.com: the first column's last item moved"
    chal.set_text(m, f, held.replace(MENU_ANCHOR, MENU_ANCHOR + ',\n           ' + MENU_ITEM))


def slot(m, cls, name):
    import kl0 as K
    return K.deref(m.get_slot(K.ClassRef('%s##%s' % (PACKAGE, cls)), name))


def lines(m, cls='fghc_output'):
    """a window's text as it was written, a line each: standard-I/O, or
    the compiler's (cls fghc_compiler)"""
    import kl0 as K
    import simpos_fs as FS
    w, items = slot(m, cls, 'window'), []
    if not isinstance(w, K.Instance):
        return []
    h = K.deref(m.get_slot(w, 'history'))
    while isinstance(h, K.Cons):
        items.append(K.deref(h.args[0]))
        h = K.deref(h.args[1])
    text = ''
    for s in reversed(items):
        if isinstance(s, int):
            text = text[:-1] if s in (8, 127) else text + ('\n' if s in (10, 13) else FS.text_of([s]))
        elif isinstance(s, K.Str):
            text += FS.text_of(s.codes()) if s.codes() else ''
    return text.split('\n')


# ------------------------------------------------- the classes alone

class Alone:
    """the classes in a session with no program started; standard-I/O and
    the compiler's lines kept in a transcript (tests)"""
    SINK = """class fghc_sink has
instance
attribute history := [];
:putt(W, S) :- melt(W!history, H), freeze([S | H], F), W!history := F;
:putl(W, S) :- :putt(W, S), melt(W!history, H), freeze([10 | H], F), W!history := F;
:getl(_, _) :- fail;
end.
"""

    def __init__(self):
        import espc
        import kl0 as K
        import simpos_live as SL
        self.m = SL.Session(SL.Screen(None)).m
        defs = []
        for n in FILES + ('*sink*',):
            text = self.SINK if n == '*sink*' else source(n)
            d, bad = espc.parse_text(text, n)
            assert not bad and not espc.source_refusals(d, n), (n, espc.source_refusals(d, n))
            defs += d
        ts, self.failed = espc.compile_classes(defs, PACKAGE)
        self.refusals = [(t.id, r) for t in ts for r in t.refusals]
        for t in ts:
            self.m.lib.add(t)
        place(self.m)
        for cls in ('fghc_output', 'fghc_compiler'):
            w = K.make_instance(self.m, PACKAGE + '##fghc_sink')
            self.m.set_slot(K.ClassRef('%s##%s' % (PACKAGE, cls)), 'window', w)
        self.system = K.make_instance(self.m, PACKAGE + '##fghc_system')

    def call(self, cls, name, *args):
        import kl0 as K
        r = K.call_class_method(self.m, '%s##%s' % (PACKAGE, cls), name, list(args), limit=1)
        return r[0] if r else None

    def text(self, name, text):
        """the module text TEXT consulted as the file NAME"""
        import txtstrct
        txtstrct.put_file(self.m, HOME, name, text)
        return self.load(name)

    def load(self, name, how='consult'):
        import kl0 as K
        n = len(lines(self.m, 'fghc_compiler')) - 1
        assert self.call('fghc_compiler', 'load', K.Str('%s>%s' % (HOME, name)), K.Atom(how)) is not None
        return lines(self.m, 'fghc_compiler')[n:-1]

    def goal(self, text):
        """the lines a goal typed after `:- ` gives, without the time; a
        goal that runs over LIMIT seconds is an error, not a wait"""
        import signal

        def over(_sig, _frame):
            raise RuntimeError('%s: still running after %d s' % (text, LIMIT))
        old = signal.signal(signal.SIGALRM, over)
        signal.alarm(LIMIT)
        try:
            return self._goal(text)
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)

    def _goal(self, text):
        import kl0 as K
        n = len(lines(self.m)) - 1
        self.m.reset()
        s = K.Str('')
        import esp_reader
        s.set_codes(esp_reader.text_codes(K, text))
        done = list(self.m.solve_send(self.system, 'typed_line', [s, self.system]))
        assert done, 'illegal goal: %s' % text
        return [ln for ln in lines(self.m)[n:-1] if ln and not ln.endswith(' msec')]


# ---------------------------------------------------------- the drive

FGHC_ITEM = (730, 701)                  # the system menu's eighth row (font_editor.py)
IN_WINDOW = (400, 300)                  # inside standard-I/O
MENU = ('State', 'Set Spy', 'Consult', 'Compile', 'Style Check', '(Developer)')


def typed(text, end='key enter'):
    return [('text', text), end, 'quiet']


def choose(item):
    """one click in standard-I/O, then the FGHC Menu's item (its first row
    43 dots below the click, a row 16: MEASURED)"""
    x, y = IN_WINDOW
    return ['click l %d %d' % (x, y), 'quiet',
            'click l %d %d' % (x + 40, y + ROW0 + 16 * MENU.index(item)), 'quiet']


ROW0 = 28


def field(window, row, col):
    """a click on a State or Spy window's cell: the window at (360, Y0), its
    font 11 x 14 (simpos_shell._cell's way, MEASURED on the drawn screens)"""
    y0 = {'state': 200, 'spy': 280}[window]
    return ['click l %d %d' % (360 + 2 + 11 * col + 5, y0 + 18 + 14 * row + 7), 'quiet']


def plan():
    import astron
    import simpos_tools as ST
    return [
        ('1_librarian', ST.menu('librarian')),
        ('2_make', astron.librarian('fxd("MAKEFGHC.COM").')),               # p6 (c)
        ('3_start', ['click r %d %d' % ST.SYSTEM_MENU, 'click r %d %d' % ST.SYSTEM_MENU, 'quiet',
                     'click l %d %d' % FGHC_ITEM, 'quiet']),                # p6 (f)
        ('4_menu', ['click l %d %d' % IN_WINDOW, 'quiet']),
        ('5_consult', choose('Consult')[2:] + typed('test2')),              # p12
        ('6_session', typed('n') + typed('element({1,2,3}, 1, E).')
         + typed('test2@nrev([1,2,3], X).') + typed('test2@nrev(X, Y).')),  # p12
        ('7_aldeb', typed('@') + typed('n')),                               # p9 §5-6
        ('8_state', choose('State')),                                       # p8 §5-4
        ('9_trace', field('state', 0, 7) + field('state', 19, 3)            # mode: trace, do_it
         + typed('test2@nrev([1,2], X).')),                                 # p8 (a)
        ('10_spy', choose('Set Spy')),                                      # p12
        ('11_leash', field('spy', 0, 8) + typed('test2') + field('spy', 1, 11) + typed('concat/3')
         + field('spy', 3, 3)                                               # Spy them, do_it
         + choose('State') + field('state', 13, 13) + field('state', 19, 3)  # [Leash] CALL on
         + typed('test2@nrev([1,2], X).')                                   # stops at the first CALL
         + [('text', 'h'), 'quiet', ('text', 'p'), 'quiet']                 # help, next procedure
         + [('text', 'n'), 'quiet']),                                       # no trace
        ('12_reuse', choose('State') + field('state', 0, 14) + field('state', 19, 3)
         + ['ctrlkey x', 'quiet', 'ctrlkey p', 'quiet', 'ctrlkey n', 'quiet', 'ctrlkey w', 'quiet']
         + typed('Z).')),                                                   # p7 §5-3
        ('13_compile', choose('Compile') + typed('[guide]') + typed('y') + typed('nofile') + typed('n')
         + typed('guide@m(X).') + typed('reduce(guide@t(X),Y).')),
        ('14_style', choose('Style Check') + typed('test2') + typed('n')),
    ]


def run(upto=None, stages=None):
    import simpos_tools as ST
    return ST.run(stages or plan(), prepare=place, stages=upto)


def main(argv):
    if argv[:1] == ['solve'] and argv[2:]:
        a = Alone()
        print('\n'.join(a.load(argv[1] + '.ghc')))
        for g in argv[2:]:
            print(':- ' + g)
            print('\n'.join(a.goal(g)))
        return 0
    if argv[:1] == ['run']:
        import tutorial
        out = argv[argv.index('--png') + 1] if '--png' in argv else None
        sess, stop, frames = run(argv[argv.index('--upto') + 1] if '--upto' in argv else None)
        print('stop:', stop)
        for tag, cls in (('C', 'fghc_compiler'), ('F', 'fghc_output')):
            print('\n'.join('%s| %s' % (tag, ln) for ln in lines(sess.m, cls)))
        if out:
            os.makedirs(out, exist_ok=True)
            for k, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'fghc_%s.png' % k))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
