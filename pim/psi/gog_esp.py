#!/usr/bin/env python3
"""GOG, the Go playing game system (sequential version; IFS No.52,
`exper-apps/simpos/gog-esp.tar.Z`, ICOT 1992-93): an ESP application for
SIMPOS alone (docs/apps_plan.md §4), run on kl0 with the SIMPOS
stand-ins.  OURS.

    python3 -I psi/gog_esp.py compile
        the 208 files cgscmp.com names (fxds/1, in its order) compiled by
        psi/espc.py into the package `cgs`; the dropped, failed and
        refused items listed
    python3 -I psi/gog_esp.py run [--upto STAGE] [--png DIR] [--report]
        OPERATION.e: [CGS] from the system menu, then the GOG menu
        (SESSION below); prints where it stopped (--report: one JSON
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


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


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


def login_com_text(held):
    """this session's login.com: the held GOG login.com's define after the
    held last one, its CGS item after the second column's last (OURS
    places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m):
    """INSTALL.e on machine M"""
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
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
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
    'demo': (65, 84),               # the GOG menu's DEMO (gog_esp_2_cgs.png)
    'start': (970, 616),            # the demo's Menu window, start (gog_esp_3_demo.png)
    'tengen': (385, 478),           # the board's centre point (gog_esp_3_demo.png)
}
# OPERATION.e 3, 5, 6.1 (HELD): [DEMO] from the GOG menu; [start] (the
# setup left as it is: black man, white man, 19, no handicap); a stone
# placed by a click on a point (the centre, OURS choice)
SESSION = [('demo', ['click l %d %d' % POS['demo'], 'quiet']),
           ('start', ['click l %d %d' % POS['start'], 'quiet']),
           ('move', ['click l %d %d' % POS['tengen'], 'quiet'])]


def script(upto=None):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('cgs', ['click l %d %d' % POS['cgs_item'], 'quiet'])] + SESSION
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m)
    clock_model(sess.m)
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


# The demo's chess clock (CH_CLOCK.ESP:32-47, HELD) is a process looping
# `wait(Obj)` (an alarm_watch on_at/2 one second on, then wait/1) and a
# redraw of both clock faces.  The alarm_watch stand-in has no clock: its
# wait/1 returns at once, so the loop never yields and the session never
# reaches its next input.  OURS, for this session only: an alarm_watch
# fires CLOCK_TICKS times (the faces drawn that often, the seconds hands
# moved), then its wait/1 is process wait/1 on the calling process with no
# post to come: the clock stops, and the session goes on to its input.
# No real time is modelled (open decision: a virtual clock the driver
# advances per stage).
CLOCK_TICKS = 2


def clock_model(m):
    import kl0 as K
    ticks = {}

    def wait(m):
        w = K.deref(m.x[0])
        n = ticks.get(id(w), 0)
        if n < CLOCK_TICKS:
            ticks[id(w)] = n + 1
            return m.proceed()
        p = m.get_slot(K.ClassRef('simpos##process'), 'current')
        m.x[0] = p
        return m.dispatch(p, 'wait', 1)
    m.models[('simpos##alarm_watch', 'instance', 'wait', 1)] = wait


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(upto)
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
