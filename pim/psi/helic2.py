#!/usr/bin/env python3
"""HELIC-II (IFS No.54), ICOT's legal reasoning system: a case-based and a
rule-based engine in KL1 on the native PIMOS, its displays in ESP on the PSI.
OURS, the drive; readme/helic2.md.  psi/app_link.py has the shared commands.

    python3 psi/helic2.py install SNAP DIR [N ..]   the build products the
        archive lost, made again by its own LEGAL>COM command files -> DIR
        (1 minute; sessions N alone)
    python3 psi/helic2.py reason SNAP DIR [WINDOW.txt]   the engines alone on
        accident1 (Mary's case), the models printed whole (50 s)
    python3 psi/helic2.py live SNAP --sav DIR [--record TAPE] ...
    python3 psi/helic2.py replay TAPE           the PSI side alone"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import app_link as A  # noqa: E402
import helic2_simpos  # noqa: E402

DEMO = '>sys>user>demo>'                    # INSTALL 2.3: the tree goes there as it is
LEGAL = DEMO + 'LEGAL>'
PLIB = '>sys>user>plib>'
PIMOS = os.path.join(HERE, '..', 'docs', 'nonlocal', 'pimos.tar.Z')
MEMORY, HEAP = 420_000_000, 130_000_000
START = ['package:define(legal,user)', 'setenv task:package=legal']
ACCIDENT = LEGAL + 'ACCIDENT>accident1>accident.dat'

# What README lists and the archive lacks, that the English system loads
# (COM>load_all_eng.com): file -> its place.  RECONSTRUCTED, each from the
# archive's own source by the command file named in SESSIONS
BUILT = {
    'plib.sav': 'RBR>PROGRAM>plib.sav', 'rbr.unload': 'RBR>UNLOAD>rbr.unload',
    'eks.unload': 'RBR>UNLOAD>eks.unload', 'if.unload': 'IF>UNLOAD>if.unload',
    'lib.exe': 'CBR>BG>lib.exe', 'cbr_eng.exe': 'CBR>REASON>bin>cbr_eng.exe',
    'case.exe': 'CBR>KS>ENGLISH>case.exe', 'bg_eng.exe': 'CBR>BG>bg_eng.exe',
    'legal_eng.exe': 'CBR>BG>legal_eng.exe'}
# make_cbre.com unloads the English engine as cbr.exe, and load_all_eng.com
# loads cbr_eng.exe, which make_cbr.com makes after the Japanese one: the one
# module that differs is dict (dict_eng.kl1), the English one's in both
RENAMED = {'cbr.exe': 'cbr_eng.exe'}


def compiles(names):
    return 'compile([%s]).' % ','.join('"%s.kl1"' % n for n in names)


ENGINE = 'CBR>BG>KL1>ENGINE>'
POOLS = compiles([LEGAL + 'IF>PROGRAM>LEGAL>KL1>' + n for n in ('cbrInfoPool', 'crimeDataPool', 'rbrInfoPool')])
# PIMOS sessions, each starting where the one before left its files.  The
# lines that are no command file's are OURS:
#  - POOLS, three modules of IF, compiled first: make_rbr.com unloads one of
#    them, crimeDataPool, and make_if.com's first modules name the others and
#    are not loaded without them (OBSERVED both; as QUIXOTE's TOGETHER);
#  - make_bg.com's English half: with it as it stands nothing is linked, `dict`
#    being in cbr_eng.exe, which it does not load;
#  - lib.exe and legal_eng.exe: no command file makes them.  INFERENCE:
#    lib.exe is loaded just before cbr_eng.exe, which does not load without
#    `io` (OBSERVED) and unloads no `io` of its own; legal_eng.exe is the
#    module top_eng.kl1 defines, `legal`, the program README starts
SESSIONS = [
    ['cd("%s").' % PLIB[:-1], 'take("make.com").'],
    [POOLS, 'take("%sCOM>make_rbr.com").' % LEGAL],
    [POOLS, 'take("%sCOM>make_if.com").' % LEGAL],
    ['take("%sCOM>make_cbre.com").' % LEGAL, 'take("%sCOM>make_case.com").' % LEGAL],
    ['load("%s").' % (LEGAL + BUILT[n]) for n in ('plib.sav', 'rbr.unload', 'if.unload', 'eks.unload')]
    + ['cd("%s").' % LEGAL[:-1], compiles([ENGINE + 'io', ENGINE + 'library']), 'relink:package.',
       'unload([io,library],"CBR>BG>lib.exe").']
    + ['load("%s").' % (LEGAL + BUILT[n]) for n in ('cbr_eng.exe', 'case.exe')]
    + [compiles([ENGINE + n for n in ('backgrde', 'henkane', 'io', 'library', 'time', 'mllb', 'top_eng')]),
       'relink:package.', 'unload([background,henkan,io,library,time,load_balancer],"CBR>BG>bg_eng.exe").',
       'unload([legal],"CBR>BG>legal_eng.exe").']]
# the ESP half's only refusal: hash/2 of cbrtrans.esp hasH/2, which picks one
# of two English wordings by the low bit of two hashes.  The PSI's hash
# function is lost (docs/simpos/source_check_2026-11-24.md).  OURS: the bit on
MEND = [(b'hash(O1,X1)', b'X1 = 1'), (b'hash(O2,X2)', b'X2 = 1')]


# a menu of the displays waits to be read
MENU = A.waits_in('simpos##stream', 'legal##legal_stringIo:io/4')


class Helic2(A.App):
    name = 'helic2'
    archive = 'exper-apps/pimos/helic2.tar.Z'
    esp = r'IF/PROGRAM/(EXPLAIN|LEGAL/ESP|CBR/ESP)/.*\.esp$'
    package = 'legal'                       # COM/make_esp.com make_package(legal,simpos)
    memory, heap_limit = MEMORY, HEAP
    options = ('--set-in-place',)
    sav = None
    mends = {'helic2/IF/PROGRAM/EXPLAIN/cbrtrans.esp': MEND}
    screens = dict(model='helic2_1_models.png', object='helic2_2_conclusions.png', tree='helic2_3_tree.png',
                   statute='helic2_4_statute.png', case='helic2_5_case.png')
    lines = START + ['load("%s")' % (LEGAL + BUILT['plib.sav']), 'listener',
                     'take("%sCOM>load_all_eng.com").' % LEGAL]

    def compile_esp(self):
        import espc
        ts, rep = super().compile_esp()
        ours, failed = espc.compile_text(helic2_simpos.STANDIN, 'simpos')
        assert not failed, failed
        return ts + ours, rep

    def install(self, m):
        m.models.update(helic2_simpos.MODELS)
        m.method_cut = True                 # kl0.Machine: its classes count on it (Ltrnode.esp)

    def actions(self):
        """legal:go/0 and the answers top_eng.kl1 asks in the User Window:
        START? `legal`, the displays of the inference trees; TYPE, JIKEN and
        EXECUTE? by RETURN (English, accident1, do), PE 1 for the 64 it offers"""
        return [(['listener', 'legal:go.'], None, 'go', 'README'),
                (['pimos', 'legal', '', '', '1', '', '', ''], None, 'answers',
                 'top_eng.kl1 sh, type, com, com1, exec2, show_time, sh1'),
                (['mouse', 'l', 55, 29], MENU, 'mode', 'LMan.esp, " RBR "'),
                (['mouse', 'l', 128, 77], MENU, 'crime', 'LModelMenu.esp, the models by their crimes'),
                (['mouse', 'l', 440, 181], MENU, 'model', 'the fifth model: both causations of death3'),
                (['mouse', 'l', 440, 137], MENU, 'object', "Mary's aggravatedAbandonmentResultingInDeath"),
                # each second click stops the scrolling the first starts (scawin.esp smooth_scroll)
                (['batch'] + [['mouse', 'l', 15, 684]] * 70, MENU, 'tree', 'scawin.esp, ">" to the leaves'),
                (['mouse', 'l', 450, 291], MENU, 'scrolled', 'LTSMenu.esp, a rule of the statutes: abandonment'),
                (['type', 520, 590, ''], MENU, 'statute', 'LOutputWin.esp, a line ends the explanation'),
                (['click', 'l', 100, 507], MENU, 'back', 'LTSMenu.esp, a conclusion from a case: causation_3'),
                (['mouse', 'l', 200, 537], MENU, 'node', 'LWindows.esp cbrDisplayMode, "objectInfo"'),
                (['type', 520, 590, ''], MENU, 'case', 'LOutputWin.esp, as above'),
                (['click', 'l', 110, 684], MENU, 'back2', 'scawin.esp, "exit"'),
                (['mouse', 'l', 130, 126], MENU, 'objects', '"[EXIT]"'),
                (['mouse', 'l', 130, 126], MENU, 'models', '"[EXIT]"'),
                (['mouse', 'l', 1200, 900], MENU, 'crime2', 'the mouse off the menu: abort'),
                (['mouse', 'l', 60, 65], MENU, 'mode2', '"[EXIT]"'),
                (['pimos', '', 'terminate'], None, 'end_displays', 'top_eng.kl1 ifClose, sh2')]

    def serve_tree(self, dev, built):
        """the archive under >sys>user>demo as INSTALL 2.3 copies it, PIMOS's
        own plib under >sys>user, and the build products in BUILT's places"""
        import fep as F
        import ifs_sweep as X
        import longrun_ipl as L
        import tarfile
        for name, raw in self.members().items():
            path = name.split('/', 1)[1]
            path = 'LEGAL/' + path if path.startswith('IF/') else path      # COM>*.com's names
            if path.startswith('LEGAL/') and not path.endswith(('.esp', '.sav', '.exe')):
                X.serve_abs(DEMO + path.replace('/', '>'), X.jis_to_euc(raw))
        with os.popen('gzip -dc %s' % PIMOS) as f:
            with tarfile.open(fileobj=f.buffer, mode='r|') as t:
                for e in t:
                    if e.isfile() and '/src_util/plib/' in '/' + e.name:
                        X.serve_abs(PLIB + e.name.split('/')[-1], t.extractfile(e).read())
        for name, raw in built.items():
            X.serve_abs(LEGAL + BUILT[name], raw)
        # a name with its node, and a file this run wrote read back
        node = F.jis('PSI::')

        def plain(b):
            b = b[len(node):] if b.startswith(node) else b
            wrote = dev.written.get(F.unjis(b))
            if wrote:
                X.serve_abs(F.unjis(b), bytes(wrote))
            return b
        X.install_listing()                 # over the files above
        opened, listed, asked = L.kernel_file, L.home_listing, dev.request
        L.kernel_file = lambda b: opened(plain(b))
        L.home_listing = lambda b: listed(plain(b))
        dev.request = lambda d, m: asked(d, list(m[:4]) + [plain(m[4])]
                                         if m[0] == X.WRITE_OPEN and len(m) == 5 else m)

    def built(self, where):
        out = {}
        for n in BUILT:
            if os.path.exists(os.path.join(where, n)):
                with open(os.path.join(where, n), 'rb') as f:
                    out[n] = f.read()
        return out

    def prepare_fep(self, dev):
        self.serve_tree(dev, self.built(self.sav))


def session(snap, where, lines):
    """LINES typed in the Listener of a new PIMOS with the products in WHERE;
    (its window, the files it wrote, the native run's record)"""
    import native_pim as N

    def prepare(dev):
        import ifs_sweep as X
        X.install_write_files(dev)
        X.install_window(dev)
        APP.serve_tree(dev, APP.built(where))
    pim = N.NativePim(snap, prepare=prepare, budget=10 ** 10, heap_limit=HEAP, size=MEMORY, options=APP.options)
    pim.type(*START, 'listener', *lines)
    try:
        pim.run()
    except N.Stopped as e:
        print('stopped: %s' % e)
    return pim.window(), pim.dev.written, pim.finish()


def install(snap, where, only=None):
    import fep as F
    os.makedirs(where, exist_ok=True)
    total, t = 0, time.time()
    for n, lines in enumerate(SESSIONS, 1):
        if only and str(n) not in only:
            continue
        window, written, done = session(snap, where, lines)
        with open(os.path.join(where, 'install%d.txt' % n), 'w') as f:
            f.write(window)
        total += done['instructions']
        print('session %d: %d modules compiled; %s' % (n, window.count('Compile Succeeded'), done['stop']))
        for path, data in written.items():
            path = path if isinstance(path, str) else F.unjis(path)
            name = path.split('>')[-1]
            name = RENAMED.get(name, name)
            with open(os.path.join(where, name), 'wb') as f:
                f.write(data)
            print('  %s: %d bytes' % (name, len(data)))
    lost = [n for n in BUILT if not os.path.exists(os.path.join(where, n))]
    print('%d instructions, %.0f s; not made: %s' % (total, time.time() - t, lost or 'none'))
    return 1 if lost else 0


def reason(snap, where, out=None):
    """legal:go/3, the program's entry without its windows, on one PE"""
    window, _w, done = session(snap, where, APP.lines[-1:] + ['pd(100).', 'pl(1000).', 'legal:go(1,"%s",R).' % ACCIDENT])
    if out:
        with open(out, 'w') as f:
            f.write(window)
    ms = models(window)
    trees = crime_trees(ms)
    print('%d instructions; %d models, %d crime trees' % (done['instructions'], len(ms), len(trees)))
    for (who, act, crime), n in sorted(crimes(ms).items()):
        print('  %-6s %-9s %-42s in %d models' % (who, act, crime, n))
    return 0


# -- the engines' answer ---------------------------------------------------------

def split(t):
    """the elements of a printed list or vector"""
    out, depth, start, quote = [], 0, 1, None
    t = t.strip()
    if t == '[]':
        return []
    for k, c in enumerate(t):
        if quote:
            quote = None if c == quote else quote
            continue
        if c in '"\'':
            quote = c
        elif c in '[{(':
            depth += 1
        elif c in ']})':
            depth -= 1
        if (c == ',' and depth == 1) or not depth:
            out.append(t[start:k].strip())
            start = k + 1
            if not depth:
                return out
    raise ValueError('split: %r' % t[:80])


def models(window):
    """legal:go/3's third argument as the Listener printed it: a list of
    {times, justifications, rules, choices, objects, rest} (dataTrans.kl1)"""
    return [split(m) for m in split(window[window.index(' R =[') + 4:])]


def crimes(ms):
    """{(agent, action, crime): in how many models}"""
    out = {}
    for m in ms:
        for o in split(m[4]):
            o = split(o)
            if len(o) == 3 and o[1] == '[constituteCrime]':     # not `-{..}`, a denied one
                a = dict(re.match(r'(\w+)\((\w+)\)$', x).groups() for x in split(o[2]))
                k = a['agent'], a['action'], a['crimeName']
                out[k] = out.get(k, 0) + 1
    return out


def crime_trees(ms):
    """the inference trees whose root is a crime, each once: (the node
    without its number, its rule, its children)"""
    out = set()
    for m in ms:
        why = {a: split(b) for a, b in map(split, split(m[1]))}
        rule = {a: b.split('(')[0] for a, b in map(split, split(m[2]))}

        def tree(n):
            label = re.sub(r'\(\d+,r\(\d+\)\)$', '', n)
            return (label, rule.get(n, ''), tuple(sorted(map(tree, why[n])))) if n in why else (label,)
        out |= {tree(n) for n in why if n.startswith('constituteCrime(')}
    return out


APP = Helic2()


def main(argv):
    if len(argv) > 3 and argv[1] == 'install':
        return install(argv[2], argv[3], argv[4:])
    if len(argv) > 3 and argv[1] == 'reason':
        return reason(argv[2], argv[3], argv[4] if len(argv) > 4 else None)
    if '--sav' in argv:
        APP.sav = argv[argv.index('--sav') + 1]
    return APP.main(argv)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
