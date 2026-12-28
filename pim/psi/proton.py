#!/usr/bin/env python3
"""PROTON (RCN-proton), ICOT's expert-system tool on the PSI,
reconstructed from TR-226, TR-281, TR-227 and TM-189: install, the few
data models, the drive.  OURS code; the page with every label and page
number is psi/readme/proton.md; the tool is ESP, psi/proton/*.esp (package
`proton`); the knowledge files psi/proton/kb/*.kb.

    python3 -I psi/proton.py run [--png DIR]      the session of test_proton.py on the screen
    python3 -I psi/proton.py infer FILE.kb        load a knowledge file and infer, no windows;
                                                  prints what the rules wrote and the statistics
    python3 -I psi/proton.py esp FILE.kb          the ESP a knowledge file is translated into

INSTALL (OURS, as psi/font_editor.py): the package compiled and put in the
machine's library, the item {"PROTON", proton##proton} added at the end of
this session's login.com's second column, the knowledge files in me:.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

PACKAGE = 'proton'
SRC = os.path.join(HERE, 'proton')
KB = os.path.join(SRC, 'kb')
FILES = ('kernel.esp', 'translator.esp', 'interface.esp')
MENU_ITEM = '{"PROTON", proton##proton}'
MENU_ANCHOR = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'

LABELS = {
    (PACKAGE + '##proton_user', 'class', 'source', 3):
        'OURS (a knowledge file\'s text: SIMPOS\'s own file on the disk, by name in the home directory or full path)',
    (PACKAGE + '##proton_user', 'class', 'compiled', 3):
        'RECONSTRUCTED-FROM-MANUAL (TR-226 PDF p8 "Rules are compiled into ESP code when executed"; TR-281 PDF p11 '
        '"The meta-KS and KSs are translated into ESP classes"); by psi/espc.py, as the Librarian\'s Compile here',
}


def kb_text(name):
    with open(os.path.join(KB, name)) as fh:
        return fh.read()


_COMPILED = None


def compile_package():
    global _COMPILED
    if _COMPILED is None:
        import espc
        text = ''
        for f in FILES:             # one text, so each file knows the others' classes
            with open(os.path.join(SRC, f)) as fh:
                text += fh.read() + '\n'
        ts, failed = espc.compile_text(text, PACKAGE, path=SRC)
        refused = [(t.id, k, w, str(d)) for t in ts for k, w, d in t.refusals]
        if failed or refused:
            raise SystemExit('proton: does not compile: %r %r' % (failed, refused))
        _COMPILED = ts
    return _COMPILED


def replace(m, t):
    """T in the machine's library, an older template of its id taken out
    first (librarian_simpos.py replace)"""
    if t.id in m.lib.templates:
        del m.lib.templates[t.id]
        info = m.lib.packages.get(t.package)
        if info and t.id in info['classes']:
            info['classes'].remove(t.id)
        if hasattr(m, 'codes'):
            m.codes.pop(t.id, None)
    m.lib.add(t)


def models(K):
    import simpos_fs as FS

    def source(m):
        """:source(#proton_user, File, ^Text) -- LABELS"""
        name = FS.text_of(K.deref(m.x[0]).codes())
        path = name if name.startswith('>') else FS.ME + '>' + name.replace('me:', '')
        d, _, base = path.rpartition('>')
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        t = m.fs_lookup(root, d, 0)
        t = K.deref(m.get_slot(t, 'entries')) if t is not None else K.NIL
        found = None
        while isinstance(t, K.Cons):
            n, f = K.deref(t.args[0]).args
            if FS.text_of(K.deref(n).codes()) == base:
                v = K.deref(m.get_slot(K.deref(f), 'version'))
                if found is None or v > found[0]:
                    found = v, K.deref(f)
            t = K.deref(t.args[1])
        if found is None:
            return m.fail()
        out = K.Str('')
        out.set_codes(list(K.deref(m.get_slot(found[1], 'contents')).codes()))
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    def compiled(m):
        """:compiled(#proton_user, Esp, ^Names) -- LABELS"""
        import espc
        esp = FS.text_of(K.deref(m.x[0]).codes())
        m.proton_esp = esp
        known = {t.id.split('##')[1]: t.id for t in compile_package()}
        try:
            ts, failed = espc.compile_text(esp, PACKAGE, known=known, path='<knowledge file>')
            bad = ['%s: %s' % x for x in failed.items()] + \
                  ['%s %s: %s' % (t.id, k, why) for t in ts for k, why, _d in t.refusals]
        except espc.CompileRefusal as e:
            ts, bad = [], [str(e)]
        clash = [t.id for t in ts if t.id.split('##')[1] in known]
        if bad or clash:
            m.set_slot(K.ClassRef(PACKAGE + '##proton_user'), 'message',
                       K.Str('; '.join(bad + ['%s is a class of PROTON itself' % c for c in clash])))
            return m.fail()
        out = K.NIL
        for t in reversed(ts):
            replace(m, t)
            out = K.Cons(K.Str(t.id.split('##')[1]), out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    fns = {'source': source, 'compiled': compiled}
    return {k: fns[k[2]] for k in LABELS}


def install(m, menu=True):
    import kl0 as K
    import simpos_fs as FS
    for t in compile_package():
        m.lib.add(t)
    if m.models is K.SIMPOS_MODELS:
        m.models = dict(m.models)
    m.models.update(models(K))
    if menu:
        import chal
        import tutorial
        f = chal.file_entry(m, 'login.com')
        held = FS.text_of(m.get_slot(f, 'contents').codes())
        assert held.count(MENU_ANCHOR) == 1, "login.com: the second column's last item moved"
        chal.set_text(m, f, held.replace(MENU_ANCHOR, MENU_ANCHOR + ',\n           ' + MENU_ITEM))
        for name in sorted(os.listdir(KB)):
            if name.endswith('.kb'):
                tutorial.place(m, name, kb_text(name))


# -- without windows --------------------------------------------------------

class Tool:
    """PROTON on a machine with no window: load, infer, read the state"""

    def __init__(self):
        import kl0 as K
        import simpos_live as SL
        self.K = K
        self.m = SL.Session(SL.Screen(None)).m
        install(self.m)

    def call(self, cls, sel, *args, limit=1):
        self.m.reset()
        return self.K.call_class_method(self.m, PACKAGE + '##' + cls, sel, list(args), limit)

    def slot(self, cls, name):
        return self.py(self.m.get_slot(self.K.ClassRef(PACKAGE + '##' + cls), name))

    def py(self, t):
        """a term as Python: lists, tuples (vectors), str"""
        import simpos_fs as FS
        K, t = self.K, self.K.deref(t)
        if isinstance(t, K.Cons) or t == K.NIL:
            out = []
            while isinstance(t, K.Cons):
                out.append(self.py(t.args[0]))
                t = K.deref(t.args[1])
            return out
        if isinstance(t, K.Vec):
            return tuple(self.py(a) for a in t.args)
        if isinstance(t, K.Str):
            return FS.text_of(t.codes())
        return t.name if isinstance(t, K.Atom) else t

    def load(self, text):
        """TEXT loaded -> the names of the classes made, or None"""
        import tutorial
        tutorial.place(self.m, 'test.kb', text)
        r = self.call('proton_user', 'load', self.K.Str('test.kb'), self.K.Var())
        return self.py(r[0][1]) if r else None

    def message(self):
        return self.slot('proton_user', 'message')

    def esp(self):
        return self.m.proton_esp

    def infer(self, answers=()):
        K, lst = self.K, self.K.NIL
        for a in reversed(answers):
            lst = K.Cons(K.Str(a), lst)
        self.m.set_slot(K.ClassRef(PACKAGE + '##proton_user'), 'answers', lst)
        return bool(self.call('top_level', 'infer'))

    def output(self):
        out = list(reversed(self.slot('proton_user', 'output'))) + [self.slot('proton_user', 'line')]
        return [x for x in out if x]

    def report(self, which):
        return self.py(self.call('report', which + '_lines', self.K.Var())[0][0])


# -- the session on the screen ------------------------------------------------
# the coordinates MEASURED on the drawn windows (--png)

SYSTEM_ITEM = (976, 637)            # below the second column's last item
MAIN = {'browser': 0, 'inference': 1, 'load': 2, 'exit': 3}
ORDERS = ['Next rule', 'Next ks', 'Next goal', 'Next any', 'Skip', 'Terminate', 'No interrupt', ' ', 'WM',
          'Change WM', 'Trace', 'History', 'How', 'Statistics', 'Select rule']


class Script:
    """script lines, with the mouse's place kept: a pop-up opens there"""

    def __init__(self):
        self.lines, self.at = [], (0, 0)

    def click(self, x, y):
        self.lines += ['click l %d %d' % (x, y), 'quiet']
        self.at = (x, y)
        return self

    def main(self, name):
        return self.click(1010, 100 + 16 * MAIN[name])

    def order(self, *names):
        for n in names:
            self.click(810, 68 + 16 * ORDERS.index(n))
        return self

    def pop(self, k):
        """line K of the pop-up at the mouse, the first 28 dots below it"""
        return self.click(self.at[0] + 8, self.at[1] + 28 + 16 * k)

    def away(self, n=1):
        """N pop-ups left: a click outside each (two places in turn, as the
        next one opens at the mouse)"""
        for _ in range(n):
            self.click(900, 780 if self.at == (900, 330) else 330)
        return self

    def typed(self, text):
        self.lines += [('text', text), 'key enter', 'quiet']
        return self

    def load(self, name):
        return self.main('load').typed(name)


def session():
    """[(stage, script lines)]: the farmer; the WM of TM-189 Fig. 1 probed;
    the diagnosis with its queries; the browser; exit"""
    S = Script
    menu = ['click r 640 560', 'click r 640 560', 'quiet', 'click l %d %d' % SYSTEM_ITEM, 'quiet']
    # TM-189 PDF p9 Fig. 1's path: king, king_2, relation, hori, the first;
    # back; slot_value; then from the top hori, hori(king_1,queen_2)
    probe = S().order('Next any', 'WM')
    p1 = probe.lines[:]
    probe.lines = []
    probe.pop(0).pop(1)                 # king: 6 -> king_2
    p2 = probe.lines[:]
    probe.lines = []
    probe.pop(1)                        # relation
    p3 = probe.lines[:]
    probe.lines = []
    probe.pop(0)                        # hori: 3
    p4 = probe.lines[:]
    probe.lines = []
    probe.pop(0)                        # hori(king_2,queen_3)
    p5 = probe.lines[:]
    probe.lines = []
    probe.away(2).pop(0)                # back to slot_value / relation
    p6 = probe.lines[:]
    probe.lines = []
    probe.away(3).pop(4)                # back to the top; hori: 15
    p7 = probe.lines[:]
    probe.lines = []
    probe.pop(0)                        # hori(king_1,queen_2)
    p8 = probe.lines[:]
    probe.lines = []
    probe.away(3).order('No interrupt')
    return [
        ('1_open', menu),
        ('2_load', S().load('farmer.kb').lines),
        ('3_next_rule', S().main('inference').order('Next any', 'Next rule', 'Next rule').lines),
        ('4_solution', S().order('No interrupt').lines),
        ('5_wm', S().load('chess.kb').main('inference').lines + p1),
        ('6_element', p2), ('7_relation', p3), ('8_hori', p4), ('9_detail', p5),
        ('10_slot_value', p6), ('11_hori15', p7), ('12_detail', p8),
        ('13_query', probe.lines + S().load('diagnosis.kb').main('inference')
         .order('Next ks', 'Next ks', 'Next goal', 'No interrupt').lines),
        ('14_why', S().typed('why').typed('999').lines),
        ('15_report', S().typed('100').typed('no').lines),
        ('16_browser', S().main('browser').pop(0).main('browser').pop(3).lines),
        ('17_exit', S().main('exit').lines),
    ]


def run(plan=None, stages=None):
    import simpos_tools as ST
    return ST.run(plan or session(), prepare=install, stages=stages)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        sess, stop, frames = run()
        print('stop:', stop)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for name, rows in frames.items():
                tutorial.png(rows, os.path.join(out, 'proton_%s.png' % name))
        return 0
    if len(argv) == 2 and argv[0] in ('infer', 'esp'):
        t = Tool()
        with open(argv[1]) as fh:
            names = t.load(fh.read())
        if names is None:
            print('not loaded:', t.message())
            return 1
        if argv[0] == 'esp':
            print(t.esp())
            return 0
        print('inferred' if t.infer() else 'failed')
        for ln in t.output() + t.report('statistics'):
            print('|', ln)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
