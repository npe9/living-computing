#!/usr/bin/env python3
"""ASTRON, the ESP hypothetical-reasoning system of TM-587 (ICOT, 1988),
RECONSTRUCTED-FROM-MANUAL (gaps row RCN-astron).  OURS code: the report
prints no source.  The ESP is psi/astron/*.esp, one file for each file
§8.1 (p34) lists; the page is psi/readme/astron.md.

    python3 -I psi/astron.py run [--png DIR] [--upto STAGE]
        the documented start (§8.2, p34): the Librarian's Execute runs
        atms_load.com and atre_load.com; the debugger types
        `:init(#init),:tre_init(#tre_init).`; then Figs. 9-11's examples
        and the output interface of §8.3 (3); prints the ASTRON window
    python3 -I psi/astron.py example NAME ...
        one example file on the classes alone (no screens), its listing

INSTALL (OURS): the ESP files and examples are placed in me:astron>, and
the two command files made from ATMS and SOLVER below; atre_load.com
catalogues the files a second time, because the stand-in Librarian
(psi/librarian_simpos.py) resolves a class name when the class naming it
is catalogued, and the classes name each other in circles.  The classes go into the
login's default package `user` (the report names no package), so `#init`
typed in the debugger finds them.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'asm'),
                os.path.join(HERE, '..', 'ref', 'pimm')]

SRC = os.path.join(HERE, 'astron')
PACKAGE = 'user'
DIR = '>sys>user>pmpsi>astron'
# §8.1 (p34): (1) the ATMS, (2) the problem solver, in its order.  basic
# and win first in their lists only as natures need (tms_label is in
# node.esp, before assumption.esp here too); win.esp is loaded with the
# ATMS because init opens the window (OURS)
ATMS = ('user', 'print', 'node', 'justification', 'assumption', 'environment', 'nogood',
        'interface', 'solver', 'basic', 'init')
SOLVER = ('util', 'win', 'tre_init', 'translator', 'inference', 'assertion', 'interface_atre')
TESTS = ('test1', 'test2', 'test3', 'atre_test1', 'atre_test2', 'atre_test3', 'atre_test4',
         'atre_test5')


def source(name):
    with open(os.path.join(SRC, name + '.esp'), encoding='utf-8') as f:
        return f.read()


def example(name):
    with open(os.path.join(SRC, 'tests', name), encoding='utf-8') as f:
        return f.read()


def command_file(names):
    """a Librarian command file: one list term (librarian.md §3.4)"""
    return '[%s].\n' % ',\n '.join('fxd("me:astron>%s.esp")' % n for n in names)


def place(m):
    import txtstrct
    for n in ATMS + SOLVER:
        txtstrct.put_file(m, DIR, n + '.esp', source(n))
    for n in TESTS:
        txtstrct.put_file(m, DIR, n, example(n))
    txtstrct.put_file(m, DIR, 'atms_load.com', command_file(ATMS))
    txtstrct.put_file(m, DIR, 'atre_load.com', command_file(SOLVER + ATMS + SOLVER))


def pmacs_text(m, w):
    """the text of pmacs window W's buffer (psi/knov.py message_texts's way)"""
    import kl0 as K
    import simpos_fs
    b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
    m.reset()
    v = K.Var()
    for _ in m.solve_send(b, 'contents', [v, b]):
        return simpos_fs.text_of(K.resolve(v).codes()).replace('\r', '\n')
    return ''


def window_lines(m):
    """what the ASTRON window holds, a line each (after :pmac, the pmacs
    window's buffer)"""
    import kl0 as K
    import simpos_tools as ST
    w = K.deref(m.get_slot(K.ClassRef(PACKAGE + '##print'), 'print_obj'))
    if w.cid == 'simpos##pmacs_window':
        return pmacs_text(m, w).rstrip('\n').split('\n')
    return ST.pane_history(m, w)


# ------------------------------------------------- the classes alone

class Alone:
    """ASTRON's classes in a session, no program started (tests)"""

    def __init__(self):
        import espc
        import simpos_live as SL
        self.m = SL.Session(SL.Screen(None)).m
        defs = []
        for n in ATMS + SOLVER:
            d, bad = espc.parse_text(source(n), n)
            assert not bad and not espc.source_refusals(d, n), n
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        self.refusals = [(t.id, r) for t in ts for r in t.refusals]
        self.failed = failed
        for t in ts:
            self.m.lib.add(t)
        place(self.m)
        self.shown = 0

    def call(self, cls, name, *args):
        """:name(#cls, args...); -> the solution or None"""
        import kl0 as K
        r = K.call_class_method(self.m, '%s##%s' % (PACKAGE, cls), name, list(args))
        return r[0] if r else None

    def start(self):
        assert self.call('init', 'init') is not None
        assert self.call('tre_init', 'tre_init') is not None

    def consult(self, name):
        import kl0 as K
        return self.call('user', 'consult', K.Str('%s>%s' % (DIR, name)))

    def text(self, name, text):
        """an example given as text"""
        import txtstrct
        txtstrct.put_file(self.m, DIR, name, text)
        self.start()
        assert self.consult(name) is not None

    def listing(self, what):
        """the lines `:WHAT(#print)` writes, split at the two blanks"""
        n = len(window_lines(self.m))
        assert self.call('print', what) is not None
        return [ln.split('  ') for ln in window_lines(self.m)[n:]]


# ---------------------------------------------------------- the drive

DEBUG_AT = (900, 150)            # inside debugger_1


def librarian(command):
    import tutorial
    return ['click l %d %d' % tutorial.COMMAND_TITLE, 'quiet',
            'click l %d %d' % tutorial.menu_item('Execute'), 'quiet',
            ('text', command), 'key enter', 'quiet']


def goal(text):
    return [('text', text), 'key enter', 'quiet']


def plan():
    import simpos_tools as ST
    return [
        ('1_librarian', ST.menu('librarian')),
        ('2_atms_load', librarian('fxd("me:astron>atms_load.com").')),
        ('3_atre_load', librarian('fxd("me:astron>atre_load.com").')),
        ('4_debugger', ST.menu('debugger')),
        ('5_init', goal(':init(#init),:tre_init(#tre_init).')),
        ('6_tweety', goal(':consult(#user##user,"me:astron>atre_test1").') + goal(':nodes(#print).')
         + goal(':justifications(#print).')),
        ('7_finn', goal(':init(#init),:tre_init(#tre_init).')
         + goal(':consult(#user##user,"me:astron>atre_test2").') + goal(':nodes(#print).')
         + goal(':justifications(#print).') + goal(':environments(#print).')),
        ('8_check', goal(':check_node(#node,node6).') + goal(':check_assertion(#assertion,assertion7).')
         + goal(':check_justification(#justification,just6).')
         + goal(':check_assumption(#assumption,ass1).')
         + goal(':check_environment(#environment,env2).') + goal(':assertion(#print,assertion1).')),
        ('9_direct', goal(':assertion(#interface_atre,familiar(fin,becky)).')
         + goal(':run(#interface_atre).') + goal(':assertions(#print).')),
        ('10_logic', goal(':init(#init),:tre_init(#tre_init).')
         + goal(':consult(#user##user,"me:astron>atre_test3").') + goal(':nodes(#print).')
         + goal(':justifications(#print).')),
        ('11_pmac', goal(':pmac(#print).') + goal(':assertions(#print).')),
    ]


SHOTS = ('2_atms_load', '3_atre_load', '6_tweety', '7_finn', '10_logic', '11_pmac')


def run(upto=None):
    import simpos_tools as ST
    return ST.run(plan(), prepare=place, stages=upto)


def main(argv):
    if argv[:1] == ['example'] and argv[1:]:
        a = Alone()
        for n in argv[1:]:
            a.start()
            a.consult(n)
            for what in ('nodes', 'justifications', 'assumptions', 'environments', 'nogoods'):
                print('\n'.join('  '.join(r) for r in a.listing(what)))
        return 0
    if argv[:1] == ['run']:
        import tutorial
        out = argv[argv.index('--png') + 1] if '--png' in argv else None
        sess, stop, frames = run(argv[argv.index('--upto') + 1] if '--upto' in argv else None)
        print('stop:', stop)
        import simpos_tools as ST
        for ln in ST.librarian_history(sess.m):
            print('L|', ln)
        print('\n'.join('A| ' + ln for ln in window_lines(sess.m)))
        if out:
            os.makedirs(out, exist_ok=True)
            for k, rows in frames.items():
                if k in SHOTS:
                    tutorial.png(rows, os.path.join(out, 'astron_%s.png' % k))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
