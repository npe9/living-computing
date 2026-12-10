#!/usr/bin/env python3
"""ICOTEXT, a support system for generating controlled Japanese text and
semantic structures (IFS No.46, `natural-lang/simpos/icotext.tar.Z`, ICOT
1992): an ESP application for SIMPOS alone (docs/apps_plan.md §4), run on
kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/icotext.py compile
        the .esp files INSTALL (4) catalogues, compiled by psi/espc.py,
        each into the package its use_package/1 names (else ict4); the
        dropped, failed and refused items listed
    python3 -I psi/icotext.py run [--upto STAGE] [--png DIR] [--report]
        the session (SESSION below): the system menu's ICOTEXT item, the
        division window's CLOSE, the main command menu's 文入力 and `y`
        for the dictionary, to the first send to LAX (not held); prints
        where it stopped (--report: one JSON line, for psi/test_icotext.py;
        --png DIR: a screen per stage)

The installation (INSTALL 2, HELD):
  (1) the source copied: the archive's src/ (read in memory);
  (2), (3) the LAX dictionary source.lax and the SAX grammar rdg_v23.dcg
     translated by the LAX and SAX systems.  NOT DONE: LAX and SAX are
     separate ICOT systems, not in this archive (rdg_v23.dcg is not in it
     either), and the archive's own BUGS (1994-01-11) says ICOTEXT cannot
     run on PSI-II from IFS alone, because IFS registers LAX as its CESP
     version and SAX as its Prolog version.  Their classes (lax##laxinf,
     sax##lax_sax, sax##sax_starter, saxobj##rdg_v26_4, ...) stay missing:
     a send to one refuses loudly.  The open owner decision is in
     psi/readme/icotext.md.
  (4) the .esp files listed catalogued: here espc compiles them and the
     classes are put in the machine's library before login (OURS, as
     psi/disc.py).  A file's package: its use_package/1 (saxobj, laxobj),
     else ict4 (INFERENCE: the held code names its own classes ict4##ki_2,
     ict4##sax_data_change, ict4##frame; INSTALL names no package).  Two
     files that define the same class: the later catalogued (INSTALL's
     order) is kept (INFERENCE, as psi/disc.py: a class catalogued again
     replaces the old one), so ki_main_test.esp's ki, ki_2 and init (the
     "test" program of 1991-07-05) over ki_h3.esp's.
The entry: INSTALL names no menu item and no program.  The class `ki`
(ki_main_test.esp:443-460, as_program, its goal starts ki_2's ki/1, the
morphological analysis / semantic construction tool) is the only program
whose goal opens ICOTEXT's whole window set (window_ctrl make_window/2);
it is put on the system menu as `{"ICOTEXT", ict4##ki}` at the end of the
second column (OURS: item, label and place).

Fonts: as psi/knov.py has them (mendels.install_fonts); kanji_28.font, not
held, is kanji_16.font entered under that name (OURS).

Third-party files: the archive (docs/nonlocal/ifs/natural-lang/simpos/
icotext.tar.Z) is read in memory only; nothing from it is written to the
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

ARCHIVE = 'natural-lang/simpos/icotext.tar.Z'
DEFAULT_PACKAGE = 'ict4'                        # INFERENCE (see the head)
MENU_ITEM = '{"ICOTEXT", ict4##ki}'             # OURS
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


USE_PACKAGE = re.compile(r'^\s*use_package\(\s*(\w+)\s*\)\s*\.', re.M)


def catalogue():
    """the .esp files INSTALL (4) lists, in its order (HELD)"""
    t = text('INSTALL')
    part = t[t.index('(4)'):]
    return ['src/' + n for n in re.findall(r'^\s+(\w+\.esp)\s*$', part, re.M)]


def sources():
    """{package: [member]} in catalogue order"""
    out = {}
    for n in catalogue():
        m = USE_PACKAGE.search(text(n))
        out.setdefault(m.group(1) if m else DEFAULT_PACKAGE, []).append(n)
    return out


_COMPILED = None


def compile_packages():
    """-> (templates, report): every package's classes; a class defined
    twice in a package keeps its later file's definition (see the head)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        ts, rep = [], dict(dropped=[], failed={}, refused=[], replaced=[])
        for pkg, names in sorted(sources().items()):
            defs = []
            for name in names:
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
                        rep['replaced'].append('%s##%s' % (pkg, d['name']))
                    last[d['name']] = i
            defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
            t, failed = espc.compile_classes(defs, pkg)
            ts += t
            rep['failed'].update({'%s##%s' % (pkg, c): str(e) for c, e in failed.items()})
            rep['refused'] += [(x.id, k, why, str(det)) for x in t for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


# The worlds the held code names (INFERENCE): "user:ict4>KI>BUNKATU>
# bunkatu.icon" and "me:KI>TEXT>*.*" (the file menu's pattern) put me at
# user:ict4; "ki:TEXT" and "ki:init_typ.dat" beside initialize.esp's
# ">sys>user>ict4>KI>BUNKATU>bunkatu.cond" put ki at me:KI.
HOME = '>sys>user>ict4'
DEFINE = ('"me" := [ "user:ict4" ],\n'
          '        "ki" := [ "user:ict4>KI" ]')
# The data files (INFERENCE, see psi/readme/icotext.md): src/init_typ.esp
# is no ESP but the file ki_2 reads first, `init_typ("source",
# "ki_h3.dat.1")` (init's get_init_value/1 gett/2s {_, Dict, File} from
# "ki:init_typ.dat"; save_file/1 putt/2s init_typ(Dict, File) back);
# src/ki_dat.esp is no ESP either but a list of sentences, one per line,
# put as the text file init_typ names (ki:TEXT>ki_h3.dat, version 1).
DATA = (('src/init_typ.esp', HOME + '>KI', 'init_typ.dat'),
        ('src/ki_dat.esp', HOME + '>KI>TEXT', 'ki_h3.dat'))


def data_files():
    """[(directory, name, text)] (DATA above), the archive's header
    comment kept, the carriage returns dropped (OURS)"""
    return [(d, n, text(m).replace('\r', '')) for m, d, n in DATA]


def login_com_text(held):
    """this session's login.com: the defines after the held last one, the
    ICOTEXT item after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def install(m):
    """INSTALL 2 (4) on machine M, and the OURS menu item"""
    import chal
    import mendels
    import simpos_fs as FS
    ts, rep = compile_packages()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    import txtstrct
    for d, name, txt in data_files():
        txtstrct.put_file(m, d, name, txt)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    # kanji_28 (ki_window.esp:19, imi_main.esp:235) is not held: the
    # kanji_16 file entered under its name (OURS, as kl1graph's fonts)
    mendels.substitute_font(m, 'kanji_28.font', 'kanji_16.font')


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'icotext_item': (955, 637),
}


def script(upto=None):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('icotext', ['click l %d %d' % POS['icotext_item'], 'quiet'])] + SESSION
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


SESSION = [('close', ['click l 1075 106', 'quiet']),     # the bunkatu menu's CLOSE (OURS)
           ('bun', ['click l 110 223', 'quiet', 'click l 110 223', 'quiet']),  # 文入力 (bun): select, then pick (coordinator.esp clicked/4)
           ('dict', [('text', 'y'), 'key enter', 'quiet'])]  # the dictionary: yes


def run(upto=None):
    """Run the session (disc.run's form).  -> (session, stop, {stage:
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
        sess, stop, frames = run(upto)
        print('stop:', stop)
        if '--report' in argv:
            import json
            r = dict(stages=list(frames), where=where(sess))
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'icotext_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_packages()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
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
