#!/usr/bin/env python3
"""SAM, "A Symbolic and Algebraic Manipulation System on PSI" (IFS No.27),
RECONSTRUCTED: the program is lost (docs/recreation_plan.md A3); this one is
written here in ESP (psi/sam_esp/) from ICOT's reports, and runs on kl0
with the SIMPOS stand-ins.  psi/readme/sam.md has the source-to-code table
and the labels.  This file (the driver) is OURS.

    python3 -I psi/sam.py compile
        the classes of psi/sam_esp/*.esp compiled by psi/espc.py into the
        package `sam`; the dropped, failed and refused items listed
    python3 -I psi/sam.py run [--png DIR]
        SAM from the system menu, then the session (SESSION below) typed in
        its window; prints the window's text
    python3 -I psi/sam.py do 'COMMAND.' ...
        the commands given to SAM without SIMPOS's window (class
        sam_recorder); prints what it answers
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

PACKAGE = 'sam'
SOURCES = os.path.join(HERE, 'sam_esp')
EXAMPLES = 'tm698.sam'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


def text(name):
    with open(os.path.join(SOURCES, name), encoding='utf-8') as f:
        return f.read()


_COMPILED = None


def compile_package():
    """-> (templates, report): every item dropped by the parser and every
    predicate espc refuses (none expected)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        defs, dropped = [], []
        for name in sorted(os.listdir(SOURCES)):
            if not name.endswith('.esp'):
                continue
            d, nerr = espc.parse_text(text(name), name)
            lines = list(espc.source_refusals(d, name))
            dropped += ['%s: %s' % (name, x) for x in lines]
            if nerr and not lines:
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        refused = [(t.id, k, why, str(det)) for t in ts for k, why, det in t.refusals]
        _COMPILED = ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                             refused=refused)
    return _COMPILED


def templates():
    ts, rep = compile_package()
    if rep['dropped'] or rep['failed'] or rep['refused']:
        raise SystemExit('sam: the package does not compile whole: %r' % (rep,))
    return ts


# -- without the window ----------------------------------------------------------

def machine(max_steps=10 ** 9):
    """a kl0 machine with SAM's classes and the stand-ins (no SIMPOS session)"""
    import espc
    import kl0 as K
    return K.Machine(espc.library(templates() + espc.standins()), max_steps=max_steps)


def commands(m, lines):
    """the lines SAM writes for LINES, one session (sam_recorder)"""
    import kl0 as K
    v, cs = K.Var(), K.NIL
    for c in reversed(lines):
        cs = K.Cons(K.Str(c), cs)
    m.steps = 0
    sols = K.call_class_method(m, PACKAGE + '##sam_recorder', 'session', [cs, v])
    if not sols:
        raise RuntimeError('sam_recorder session/3 failed')
    out, t = [], K.deref(sols[0][1])
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]).text)
        t = K.deref(t.args[1])
    return out


def examples():
    """the commands of tm698.sam, one string each"""
    lines = [ln.split('%')[0].strip() for ln in text(EXAMPLES).split('\n')]
    return [c.strip() + '.' for c in ' '.join(ln for ln in lines if ln).split('.') if c.strip()]


def example(name):
    """the command of tm698.sam that defines NAME"""
    return next(c for c in examples() if c.startswith(name + ' :=') or c.startswith(name + '('))


# -- the session on SIMPOS ---------------------------------------------------------

MENU_ITEM = '{"SAM", sam##sam}'
SYSTEM_MENU = (640, 560)
SAM_ITEM = (976, 637)              # as CHAL's: the item after the second column's last
SAM_WINDOW = (500, 700)            # inside SAM's window, to select it (OURS)
SESSION = ['load("tm698.sam").',
           'G.', 'H.', 'test(G+H).',
           'factor(G).', 'factor_c(x^5-y^5).',
           'primitive_element(x^2-2, x^2-3).',
           'integral(1/(x^3+x), x).',
           'halt.']


def login_com_text(held):
    """this session's login.com: the held one with the SAM item at the end
    of the menu's second column (OURS place, as psi/chal.py)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m):
    """the package catalogued, the menu item, tm698.sam in me: (OURS)"""
    import chal
    import simpos_fs as FS
    import tutorial
    for t in templates():
        m.lib.add(t)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    # F1, F2 and F4 are left out: the session factors none of them
    short = '\n'.join(c for c in examples() if c.split()[0] not in ('F1', 'F2', 'F', 'F4'))
    tutorial.place(m, EXAMPLES, short)


def script():
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('sam', ['click l %d %d' % SAM_ITEM, 'quiet', 'click l %d %d' % SAM_WINDOW, 'quiet'])]
    for i, ln in enumerate(SESSION):
        out.append(('typed_%d' % i, [('text', ln), 'key enter', 'quiet']))
    return out


def run():
    """-> (session, stop, {stage: frame rows}), as psi/chal.py run"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script():
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m)
    frames, pending, state = {}, list(marks), {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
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


def window_text(m):
    """the whole text of SAM's window, or None when there is none"""
    import kl0 as K
    import simpos_fs
    t = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while isinstance(t, K.Cons):
        w = K.deref(t.args[0])
        if isinstance(w, K.Instance) and w.cid == PACKAGE + '##sam_window':
            b = K.deref(m.get_slot(K.deref(m.get_slot(w, 'interpreter')), 'original_buffer'))
            m.reset()
            v = K.Var()
            for _ in m.solve_send(b, 'contents', [v, b]):
                return simpos_fs.text_of(K.resolve(v).codes())
        t = K.deref(t.args[1])
    return None


def main(argv):
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        for x in rep['dropped']:
            print('dropped', x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    if argv and argv[0] == 'do':
        for ln in commands(machine(), argv[1:]):
            print(ln)
        return 0
    if argv and argv[0] == 'run':
        import tutorial
        sess, stop, frames = run()
        print('stop:', stop)
        print(window_text(sess.m))
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'sam_%d_%s.png' % (1 + i, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
