#!/usr/bin/env python3
"""CAL in ESP, the constraint logic programming language CAL ("Contrainte
Avec Logique", version 2.12; IFS No.19, `kbms-clp/simpos/cal-esp.tar.Z`,
ICOT 1992): an ESP application for SIMPOS alone (docs/apps_plan.md §4),
run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/cal_esp.py compile
        cal2.12's 40 ESP files (.esp and .slv) compiled by psi/espc.py into
        the package `contrainte`; the dropped, failed and refused items
        listed
    python3 -I psi/cal_esp.py run [--upto STAGE] [--png DIR] [--report]
        cal_man/users_manual.tex ch. 3 (HELD): "CAL" from the system menu,
        the windows placed, then the goals of SESSION; prints where it
        stopped (--report: one JSON line, for psi/test_cal_esp.py; --png
        DIR: a screen per stage, cal_esp_N_STAGE.png)

Held compiled code: none.  The archive's 110 members are the sources
(cal2.12/, deb2.12/), the manuals (cal_man/, cal_jman/, deb_jman/) and the
READMEs (MEASURED 2026-12-10, its tar listing): so this is espc over the
held source, as psi/gog_esp.py.

What is compiled: cal2.12/ only, the CAL processor (40 .esp/.slv files, 45
classes, no class twice).  deb2.12/ is the CAL debugger, a second system
menu item (INSTALL 12, 15: {"CAL debugger", contrainte##cal_debugger}); it
is not on the route of users_manual ch. 3 and is not compiled here (OURS
choice; the census row, psi/esp_census.py, still counts the whole archive).

The installation (INSTALL, HELD):
  1-4  the files of cal2.12/ in me:cal>cal_src (text, as psi/txtstrct.py
       puts them; deb2.12/ not placed, above);
  5-10 the packages: here every class compiled into the package
       `contrainte` and put in the machine's library before login (OURS
       time, as psi/gog_esp.py); `cal_user` (an empty package whose
       environment inherits contrainte, INSTALL 7) is not made: login.com's
       package is contrainte (OURS simplification);
  11   the public classes: every compiled class is reachable (OURS);
  14   cal.init in the home directory: INSTALL 14 says "me:cal_init", the
       held code opens "cal.init" or "me:cal.init" (control.esp
       load_init_file/2); the code's name is used (HELD code over the
       README);
  15   login.com: the item {"CAL", contrainte##cal} at the end of the
       system menu's second column (HELD line, OURS place).
Fonts: cal_op_menu opens "font:kanji_cal.font" (control.esp), not held:
its name is entered for kanji_16.font's file (OURS substitution, as
psi/gog_esp.py's kanji_28).

Third-party files: the archive is read in memory only; nothing from it is
written to the repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'kbms-clp/simpos/cal-esp.tar.Z'
PACKAGE = 'contrainte'                          # INSTALL 5 (HELD)
SRC_DIR = 'cal2.12/'
ME = '>sys>user>pmpsi'                          # simpos_fs.ME
HOME = ME + '>cal>cal_src'                      # INSTALL 3 "me:cal>cal_src" (HELD)
MENU_ITEM = '{"CAL", contrainte##cal}'          # INSTALL 15 (HELD)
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


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


# The one named-class call of cal2.12 (ccmenu.esp:37, context_control_menu's
# create/3, overriding its nature's): `standard_popup_menu:create(Class,
# [items_list(Items)], Menu)`.  PRINTED (ESPtex program-e.tex:1489-1504,
# "Class method call with class name specified"): the named class's method
# is run with the receiver given, here the class object of
# context_control_menu, so the inherited create/3 makes the menu.  espc
# compiles that form only when the receiver is `#C` itself (it refuses
# `Class:m()` otherwise) and kl0 has no send to a named class's method, so
# this run rewrites the call to a selector of its own,
# NAMED_CALL[1], and models it (named_call below) as that send.  OURS: a
# source rewrite of this session, not ICOT's text; the proper rule is a
# kl0.py/espc.py owner question (psi/readme/cal_esp.md).
NAMED_CALL = ('standard_popup_menu:create(Class, [items_list(Items)], Menu)',
              ':cal_named_standard_popup_menu_create(Class, [items_list(Items)], Menu)')


def held_text(member):
    """the held file's text as compiled here: NAMED_CALL rewritten in
    ccmenu.esp (above), every other file as held"""
    t = text(member)
    if member == SRC_DIR + 'ccmenu.esp':
        assert t.count(NAMED_CALL[0]) == 1, 'ccmenu.esp: the named-class call moved'
        t = t.replace(NAMED_CALL[0], NAMED_CALL[1])
    return t


def named_call(m):
    """:cal_named_standard_popup_menu_create(Class, Init, Menu): the class
    method create/3 that standard_popup_menu answers, run with the receiver
    Class (NAMED_CALL; kl0.run_combined over the named class's combined
    method, as dispatch runs a found one).  OURS"""
    co = m.lib.build('simpos##standard_popup_menu')
    meth = m.lib.send(co, 'class', 'create', 3)
    if meth is None:
        import kl0 as K
        raise K.Refusal('simpos', 'standard_popup_menu has no class method create/3')
    return m.run_combined(co, meth, None)


def sources():
    """cal2.12's ESP files (.esp, .slv), in name order (OURS order: the
    INSTALL catalogues *.esp then *.slv, step 9, and no class is defined
    twice, so the order does not choose between definitions)"""
    return sorted(n for n in archive() if n.startswith(SRC_DIR) and n.endswith(('.esp', '.slv')))


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(held_text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held):
    """this session's login.com: the CAL item after the second column's
    last, the package contrainte for the held user (OURS places)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    pkg = 'package :- user .'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    assert held.count(pkg) == 1, 'login.com: the package line moved'
    held = held.replace(pkg, 'package :- %s .' % PACKAGE)
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m):
    """INSTALL on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    for n in sorted(archive()):
        if n.startswith(SRC_DIR) and not n.endswith('/'):
            txtstrct.put_file(m, HOME, n[len(SRC_DIR):], text(n))
    txtstrct.put_file(m, ME, 'cal.init', text(SRC_DIR + 'cal.init'))
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    mendels.substitute_font(m, 'kanji_cal.font', 'kanji_16.font')
    m.models[(PACKAGE + '##context_control_menu', 'class',
              NAMED_CALL[1][1:NAMED_CALL[1].index('(')], 3)] = named_call


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'cal_item': (977, 637),
    'cal_window': (270, 220),       # inside the CAL window (cal_esp_2_cal.png)
}
SESSION = [('select', ['click l %d %d' % POS['cal_window'], 'quiet']),
           ('fig1', ['type alg:x^2+y^2 = 2.', 'key enter', 'quiet']),
           ('more', ['key enter', 'quiet'])]
ROUTES = {'start': SESSION}


def script(upto=None, route='start'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('cal', ['click l %d %d' % POS['cal_item'], 'quiet'])] + ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='start'):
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
    install(sess.m)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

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


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'start'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots)
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'cal_esp_%d_%s.png' % (i + 1, name)))
        return 0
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
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
