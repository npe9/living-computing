#!/usr/bin/env python3
"""examds (IFS No.67, the Experimental Adaptive Model-based Diagnostic
System, "DILEX2", ICOT 1992) on PIMOS and SIMPOS together.  OURS.

    pypy3 psi/examds.py live SNAP [--session packet|simulator] [--record TAPE] [--shots PREFIX]
        PIMOS on the native emulator from SNAP (ref/native/export_image.py's
        directory of PROMPT.pkl): INSTALL's compile and `kl1_main:start(S).`;
        the ESP half on the PSI, its clicks PACKET or SIMULATOR below
    pypy3 psi/examds.py replay TAPE [--session ..] [--shots PREFIX]
        the PSI side alone, fed PIMOS's packets from TAPE
    python3 psi/examds.py learn SNAP [--record PIN]
        the learning module (KL1 alone), against the archive's results
    M5_CACHE=SLIM pypy3 psi/examds.py learn-pes LINK.pkl
        its ReadMe.doc's command on four PE threads
    python3 psi/examds.py install SNAP | compile
        the KL1 half's, the ESP half's compile alone

The archive (docs/nonlocal/ifs/exper-apps/pimos/examds.tar.Z) is read in
memory only.  Page: psi/readme/examds.md; tests psi/test_examds.py."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ARCHIVE = 'exper-apps/pimos/examds.tar.Z'
ESP_PACKAGE = 'dilex2'
# compiled into dilex2 with its classes (examds_standin/): the class the archive
# lost, and examds's own standard_io_window
LOST = ('learn_control.esp', 'standard_io_window.esp')

# demo_comp.esp compile_files/2 (HELD-SOURCE): the wildcards of each module
CATALOGUE = [
    ('utility', ['Utility/demo_comp.esp']),      # INSTALL step 6, before the others
    ('base', ['main/class_def.espX', 'main/font_def.espX', 'wb_lib/*', 'wb/wb_def.*']),
    ('work', ['WORK/*.es', 'WORK/*.e']),
    ('editor', ['editor/*']),
    ('data', ['func_data/*.func']),
    ('simulator', ['simulator/*.esp']),
    ('diag', ['diag/*']),
    ('main', ['main/*.esp']),
    ('diag2', ['diag2/*.esp']),
    ('simulator2', ['simulator2/*']),
    ('editor2', ['editor2/*.esp']),
    ('simulator_kl1', ['simulator_kl1/*.esp']),
    ('editor_kl1', ['editor_kl1/*.esp']),
    ('diag_kl1', ['diag_kl1/*.esp']),
    ('data_base', ['data_base/*.esp']),
    ('mdl_demo', ['mdl_win/*.esp', 'mdl_win/*.es', 'mdl_win/*.e']),
]


def members():
    import ifs_sweep as X
    out = {}
    for n, raw in X.archive(ARCHIVE).items():
        if n.startswith('examds/'):
            out[n[len('examds/'):]] = raw
    return out


def catalogue():
    import fnmatch
    files, order = members(), []
    for module, pats in CATALOGUE:
        for pat in pats:
            hits = sorted(n for n in files if fnmatch.fnmatchcase(n, pat))
            assert hits, (module, pat)
            order += [(module, n) for n in hits if n not in [x for _m, x in order]]
    return order


# Two attribute names of examds's window classes are also private slot names
# of our basic_window stand-in, so one slot would serve both (SIMPOS's own
# names are not known): edit_window_method's `buffer` (a standard_io_buffer)
# and the pin windows' `number`.  Renamed here through the whole package, in
# the declarations, `X!Slot` and get_slot/3, set_slot/3 (OURS: the names of
# slots only this package reads)
SLOT_NAMES = {'buffer': 'examds_buffer', 'number': 'examds_number'}


def renamed_slots(cd):
    def term(t):
        if not isinstance(t, list) or not t:
            return
        if t[0] == 'cmp':
            slot = (t[2][1] if t[1] == '!' and len(t[2]) == 2 or
                    t[1] in ('get_slot', 'set_slot') and len(t[2]) == 3 else None)
            if slot is not None and slot[0] == 'atom' and slot[1] in SLOT_NAMES:
                slot[1] = SLOT_NAMES[slot[1]]
        for a in t:
            term(a)         # an argument list has no kind of its own
    for sl in cd['slots'].values():
        for sd in sl:
            sd['name'] = SLOT_NAMES.get(sd['name'], sd['name'])
            term(sd['init'])
            term(sd['body'])
    for c in cd['clauses']:
        term(c['head'])
        term(c['body'])


def compile_esp():
    import espc
    from espc import esplex
    files = members()
    dropped, last, replaced = [], {}, []
    for module, n in catalogue():
        text, _e = esplex.decode(files[n])
        d, nerr = espc.parse_text(text, n)
        for line in espc.source_refusals(d, n):
            dropped.append('%s: %s' % (n, line))
        if nerr and not any(x.startswith(n) for x in dropped):
            dropped.append('%s: %d items not parsed' % (n, nerr))
        for cd in d:
            if cd['name'] in last:
                replaced.append((cd['name'], last[cd['name']][0], n))
                del last[cd['name']]
            last[cd['name']] = (n, cd)
    defs = [cd for _n, cd in last.values()]
    for cd in defs:
        renamed_slots(cd)
    for f in LOST:
        with open(os.path.join(HERE, 'examds_standin', f), encoding='utf-8') as fh:
            d, nerr = espc.parse_text(fh.read(), f)
        assert nerr == 0 and not any(cd['name'] in last for cd in d), f
        defs += d
    ts, failed = espc.compile_classes(defs, ESP_PACKAGE)
    refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
    return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                    refused=refused, replaced=replaced, files={c: n for c, (n, _d) in last.items()})



# -- step 8 (INSTALL): the KL1 half -------------------------------------------

DILEX = '>sys>user>DILEX2'
# comp0.com names the PSI's files; the archive carries some under 14-character
# or shortened names.  Each is found by its module (`:- module`, HELD-SOURCE)
RENAMED = {
    'editor_kl1>bldmng_rtpg2': 'editor_kl1/bldmngrtpg.kl1',
    'editor_kl1>bldmng_stpg2': 'editor_kl1/bldmngstpg.kl1',
    'editor_kl1>diag_control': 'editor_kl1/diag_ctrl.kl1',
    'editor_kl1>tpg_control': 'editor_kl1/tpg_ctrl.kl1',
    'simulator_kl1>packet_util.KL1': 'simulator_kl1/packet_u.KL1',
    'simulator_kl1>k_sim_demo2': 'simulator_kl1/k_simdemo2.kl1',
    'simulator_kl1>sj_xbldgmng': 'simulator_kl1/sj_xbldmng.kl1',
}
# packet_u.KL1 check_state3/7 builds a structure in its guard (`DEV =
# {Dev,N,X}`) and uses it in the body; PIMOS 3.6's compiler refuses it
# ("uninstanciated variable", OBSERVED; the program is for PIMOS 3.0).
# OURS mend, one clause: the same unification moved to the body
MEND = {'simulator_kl1/packet_u.KL1': (
    b"    DEV = {Dev,N,X},\n    H = [A|_],    \n    atom(A) |   \n",
    b"    H = [A|_],    \n    atom(A) |   \n    DEV = {Dev,N,X},\n")}
PACKAGE_LINE = 'setenv task:package=work'


def com_text(name):
    """the one command of Utility/NAME, its %-comment lines dropped"""
    t = members()['Utility/' + name].decode('latin-1')
    return ''.join(ln for ln in t.split('\n') if not ln.startswith('%')).strip()


def serve_kl1():
    """the files comp0.com names, served to PIMOS at the paths it names"""
    import re
    import ifs_sweep as X
    files = members()
    names = re.findall(r'">sys>user>DILEX2>([^"]+)"', com_text('comp0.com'))
    for n in names:
        member = RENAMED.get(n, n.replace('>', '/') + '.kl1')
        raw = files[member]
        if member in MEND:
            old, new = MEND[member]
            assert raw.count(old) == 1, member
            raw = raw.replace(old, new)
        X.serve_abs('%s>%s%s' % (DILEX, n, '' if n.endswith('.KL1') else '.kl1'), raw)
    return names


HEAP_LIMIT = 40_000_000     # ifs_sweep.run_row: 50M lets a collection run past the memory's end
# unload0.com (HELD) is not typed: with these 38 modules it ends in `heap full:
# past the heap limit` at 32M-40M cells, one file or four (OBSERVED), and
# INSTALL does not name it.  The install is short on the native emulator (22 s),
# so each live run makes it.


def install_lines():
    """INSTALL step 8: `take comp.` (comp0.com), `take relink.`, the commands
    typed at the shell"""
    return [PACKAGE_LINE, com_text('comp0.com'), com_text('relink.com')]


def install(snap, budget=20_000_000_000):
    """the install alone.  -> the result"""
    import examds_native as N
    import ifs_sweep as X
    names = serve_kl1()
    X.install_listing()
    pim = N.NativePim(snap, install_lines(), budget, HEAP_LIMIT)
    while pim.run():
        pass
    pim.finish()
    win = pim.window()
    return dict(files=len(names), stop=pim.stop(), instructions=pim.done['instructions'],
                succeeded=win.count('Compile Succeeded'), errors=win.count('!ERROR!'),
                relinked='Relink Succeeded' in win, window=win)


# -- the learning module (KL1 alone) -------------------------------------------

# cmpMDL5gc.inf names, by module, the members the archive carries under
# shortened names
MDL_RENAMED = {'mdl_demo>m_gct_df51_p.kl1': 'mdl_demo/m_gct_df51_p.k',
               'mdl_demo>m_gct_df52_p.kl1': 'mdl_demo/m_gct_df52_p.k',
               'mdl_demo>a_mdl_util_1.kl1': 'mdl_demo/a_mdl_util_1.k',
               'mdl_demo>b_STB_util_1.kl1': 'mdl_demo/b_STB_util_1.k'}


def serve_learning():
    """cmpMDL5gc.inf's files under the account's home, and mdl_DB's data files
    at the `me:` paths the goals name; -> INSTALL step 9's command"""
    import re
    import ifs_sweep as X
    import longrun_ipl as L
    # the archive's text files end in NUL padding
    files = {n: raw.rstrip(b'\0') for n, raw in members().items()}
    text = files['mdl_demo/cmpMDL5gc.inf'].decode('latin-1')
    cmd = ''.join(ln for ln in text.split('\n') if not ln.startswith('%')).strip()
    for n in re.findall(r'"(mdl_[^"]+)"', cmd):
        n = n if n.endswith('.kl1') else n + '.kl1'
        L.add_home_file(n, X.jis_to_euc(files[MDL_RENAMED.get(n, n.replace('>', '/'))]))
    for n, raw in files.items():
        if n.startswith('mdl_DB/') and n.endswith('.dat'):
            X.serve_abs('me:' + n.replace('/', '>'), raw)
            L.add_home_file(n.replace('/', '>'), X.jis_to_euc(uncommented(raw)))
    return cmd


def uncommented(raw):
    """a data file without its %-comments (OURS mend, for mdl:run alone):
    m_file.kl1 read_string/5 takes every line feed out of a term before it
    reads it, so the banner the distribution put on each file in October 1992
    makes the whole file one comment (OBSERVED); the results of July 1992
    beside them (mdl_DB/mdl_tree..mdl_tree4) are from before it"""
    return b'\n'.join(ln.split(b'%')[0] for ln in raw.split(b'\n'))


# model_main:run/7 with the example its source gives and prints the answer of
# (m_dmain5_g.kl1:29-41, HELD-SOURCE; its data is obs_DB3.dat, found by the
# attributes and the 32 observations it prints), and mdl:run/7 (mdl_demo.kl1),
# whose mdl_tree3 and mdl_tree4 the archive holds.  PEs [0]: one PE here
LEARN_GOALS = ['model_main:run([[2,2.0,5],[0]],{{set,set,set,set,set,"me:mdl_DB>obs_DB3.dat"},T},A,P,To,TT,Tot).',
               'mdl:run(3,[0],"obs_DB2.dat",set,set,R,S).',
               'mdl:run(4,[0],"packet.dat",ignore,set,R,S).']


def learned(result):
    """[(file, the same as the archive's mdl_DB/FILE), ...]"""
    files = members()
    out = []
    for n in ('mdl_tree3', 'mdl_tree4'):
        got = result['written'].get('%s>mdl_DB>%s' % (HOME, n), '')
        # the archive pads its last block with NUL (or LF)
        out.append((n, got.rstrip('\n') == files['mdl_DB/' + n].decode('latin-1').rstrip('\0\n')))
    return out


def learn(snap, goals, budget=20_000_000_000):
    """INSTALL step 9, then GOALS typed in the listener.  -> the result"""
    import examds_native as N
    import ifs_sweep as X
    cmd = serve_learning()
    X.install_listing()
    pim = N.NativePim(snap, [PACKAGE_LINE, cmd, 'listener'] + goals, budget, HEAP_LIMIT)
    try:
        while pim.run():
            pass
        pim.finish()
    finally:
        pim.close()
    win = pim.window()
    return dict(stop=pim.stop(), instructions=pim.done and pim.done['instructions'],
                succeeded=win.count('Compile Succeeded'), errors=win.count('!ERROR!'), window=win,
                written={n: N.text(raw) for n, raw in pim.dev.written.items()})


# mdl_demo/ReadMe.doc 2 (1)'s command, verbatim: it gives its work to PEs 1..9
# (those the machine has: m_dmain5_g.kl1 check_pe_list/3), none on one PE
README_GOAL = ('model_main:run([[2,2.0,5],[1,2,3,4,5,6,7,8,9]],'
               '{{set,set,set,set,set,"me:mdl_DB>obs_DB.dat"},Trace}).')


def learn_pes(link, goals, n=4, timeout=600, heap=24 * 2 ** 20):
    """learn() on N PE threads (ref/native/demo.py's machine, PIMOS booted on
    them from LINK.pkl, or the slim one M5_CACHE names).  -> the result"""
    import gc
    import threading
    sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'native'))
    os.environ['PE_NATIVE_THREADS'] = '1'
    import demo
    import ifs_sweep as X
    import longrun_ipl as L
    import m5_boot as m5
    import pe_native
    pe_native.install()
    blob, loaded, _info = m5.slim(link)
    d = demo.Demo(blob, loaded, n, 1000000, heap)
    for pe in d.s.pes:          # the machines are the server's now
        pe.mem.clear()
    gc.collect()
    d.go([])
    cmd = serve_learning()
    X.install_listing()
    d.dev.open_file, d.dev.list_dir = L.kernel_file, L.home_listing
    log0 = len(d.dev.log)
    timer = threading.Timer(timeout, d.srv.proc.kill)
    timer.daemon = True
    timer.start()
    r = None
    try:
        _text, r = d.go([PACKAGE_LINE, cmd, 'listener'] + goals)
        stop = r['stop'] if r['exc'] is None else repr(r['exc'])
    except (RuntimeError, BrokenPipeError) as e:
        stop = '%s: %s' % (type(e).__name__, e)
    timer.cancel()
    win = ''.join(t for _d, t in d.dev.log[log0:])
    return dict(stop=stop, pes=n, instructions=r and sum(r['d_instructions']), reductions=r and r['d_reductions'],
                succeeded=win.count('Compile Succeeded'), errors=win.count('!ERROR!'), window=win)


# -- the run -------------------------------------------------------------------

# INSTALL, the diagnosis module: "listener 上で kl1_main:start(S)." (the shell
# itself refuses a goal with a variable, OBSERVED)
GOAL_LINES = ['listener', 'kl1_main:start(S).']


def boot_text():
    """fep_bridge's BOOT, and in the boot process, logged in, INSTALL's
    diagnosis start `:set_up_editor(#editor_main),:reset(#sub)` (the
    `:run(#main)` that INSTALL then aborts is not run: OURS)"""
    import fep_bridge as FB
    old = '    :start(#coordinator),\n'
    assert FB.BOOT.count(old) == 1
    return FB.BOOT.replace(old, old + '    :set_up_editor(#dilex2##editor_main),\n'
                                      '    :reset(#dilex2##sub),\n')


def install_esp_files(m):
    """INSTALL step 1: the archive's files copied under the account's home,
    `me:` (here pmpsi's, the checkpoint's user: OURS), in the 16-bit words
    of the PSI's text files; the fonts in binary, and in `font:` too (step 3)"""
    import euod
    import kl0 as K
    import mendels as M
    import simpos_fs as FS
    from espc import esplex
    import espc
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')

    def directory(path):
        d, at = root, ''
        for part in path.strip('>').split('>'):
            at += '>' + part
            ent = dict(M._entries(m, d))
            if part not in ent:
                raise KeyError(at)
            d = ent[part]
        return d
    def code(c):
        # a control character (newline, tab) is its own word, as simpos_fs.
        # codes_of measured for 0x000a (the tab: INFERENCE)
        return ord(c) if ord(c) < 0x20 or ord(c) == 0x7f else espc.jis_code(c)
    out = []
    for name, raw in sorted(members().items()):
        if '/' not in name or name.endswith('.font'):
            continue
        sub, base = name.rsplit('/', 1)
        text, _e = esplex.decode(raw)
        out.append(('%s>%s>%s' % (HOME, sub, base),
                    [code(c) for c in text]))
    M.install_row_files(m, out)
    # the four held fonts (INSTALL step 1 "binary mode", step 3 copies them to
    # `font:` as well; >sys>font holds the PSI's own tiny_7 and test_11 already)
    for name, raw in sorted(members().items()):
        if name.startswith('font/') and name.endswith('.font'):
            for where in ('%s>font' % HOME, FS.FONT):
                # in the older 32-bit .font form, given to the display device
                # as f822 (psi/euod.py f822_of: the same dots)
                place_binary(m, directory(where), where, name[len('font/'):], euod.f822_of(raw))
    # kanji_28 (font_def.espX:26, the title's font) is not held: its name is
    # entered for kanji_16.font's file, as psi/gog_esp.py does (OURS-SUBSTITUTE)
    M.substitute_font(m, 'kanji_28.font', 'kanji_16.font')


def place_binary(m, d, where, base, raw):
    """a binary file BASE of bytes RAW in the directory D (path WHERE), if it
    holds none of that name; the display device reads its bytes from
    simpos_fs.PLACED"""
    import kl0 as K
    import mendels as M
    import simpos_fs as FS
    if base in dict(M._entries(m, d)):
        return
    path = '%s>%s' % (where, base)
    FS.PLACED[path] = raw
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(base))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(raw))
    m.set_slot(f, 'full_name', K.Str('%s.1' % path))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))


HOME = '>sys>user>pmpsi'
DIRS = ['Utility', 'WORK', 'cmp_data', 'data_base', 'def_data2', 'diag', 'diag2', 'diag_kl1',
        'editor', 'editor2', 'editor_kl1', 'exp_data', 'font', 'func_data', 'main', 'mdl_DB',
        'mdl_data', 'mdl_demo', 'mdl_win', 'simulator', 'simulator2', 'simulator_kl1', 'tr_data',
        'wb', 'wb_lib']


def standins():
    """psi/examds_standin/*.esp: SIMPOS classes only examds needs so far, in
    the package `simpos`, and the lost learn_control in dilex2"""
    import espc
    out = []
    d = os.path.join(HERE, 'examds_standin')
    for f in sorted(os.listdir(d)):
        if f in LOST:
            continue
        with open(os.path.join(d, f), encoding='utf-8') as fh:
            ts, failed = espc.compile_text(fh.read(), 'simpos')
        assert not failed, (f, failed)
        espc.check_standin_refusals(ts, f)
        out += ts
    return out


# the shared stand-ins' switches this program's machine turns on (OURS)
SWITCHES = [('basic_window', 'hide_keeps_active'), ('window_pane', 'host_flood'), ('coordinator', 'lift_once')]


class PsiSide:
    """kl1graph.PsiSide's shape for examds: fep_bridge's PSI side with the
    package dilex2, the archive's files under `me:`, and scripted actions"""

    def __init__(self, actions=(), answers=(), max_steps=4_000_000_000):
        import espc
        import examds_simpos
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        ts, failed = espc.compile_text(boot_text(), 'simpos')
        assert not failed, failed
        self.esp, self.report = compile_esp()
        lib = K.load_six()
        mine = standins()       # in place of the shared ones of their names
        ids = {t.id for t in mine}
        for t in [t for t in espc.standins() if t.id not in ids] + mine + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        examds_simpos.install(m)
        saved = FS.EMPTY_DIRS
        FS.EMPTY_DIRS = list(saved) + ['%s>%s' % (HOME, d) for d in DIRS]
        try:
            FS.mount(m)
        finally:
            FS.EMPTY_DIRS = saved
        M.install_fonts(m)
        install_esp_files(m)
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        for c, slot in SWITCHES:
            m.set_slot(K.ClassRef('simpos##' + c), slot, K.Atom('on'))
        import windev
        # each shown window saves the dots under it in a slot of the display
        # device; the packet switch's 28 pin windows need more than its 16
        # (OURS: the software model's number, winfb.py Frame)
        windev.device(m).frame.slots += [None] * (256 - len(windev.device(m).frame.slots))
        inner = FB.PsiSide.__new__(FB.PsiSide)
        inner.fe_in, inner.fe_out, inner.m, inner.prog = fi[0], fo[0], m, prog
        m.set_slot(prog, 'fe_in', fi[0])
        m.set_slot(prog, 'fe_out', fo[0])
        inner.script = dict(login=[], shell=[])
        inner.user, inner.shell = [], []
        inner.user_at = inner.shell_at = None
        inner.windows, inner.getl, inner.exchanges = set(), False, 0
        self.inner, self.m = inner, m
        self.actions, self.answers = list(actions), list(answers)
        self.given, self.shots = [], []

    def shot(self, label):
        import windev
        self.shots.append((label, windev.png_bytes(windev.device(self.m).frame)))

    def run(self, exchange):
        import fep_bridge as FB
        inner = self.inner

        def wrapped(from_psi):
            out = exchange(from_psi)
            if not out and not inner.user:
                asked = [a for a in self.answers if a[1](self.m)]
                now = asked[:1] or [a for a in self.actions[:1] if a[1](self.m)]
                for ev, _gate, what in now:
                    if not asked:
                        self.actions.pop(0)
                    self.shot(what)
                    ev = ev(self.m) if callable(ev) else ev
                    # a click with the mouse's way there first (a temporary menu
                    # goes when the mouse leaves it, TM-125 p7)
                    evs = (FB.key_script(ev[1]) if ev[0] == 'keys' else
                           [['move'] + ev[2:]] + [['mouse'] + ev[1:]] * (2 if ev[0] == 'mouse2' else 1)
                           if ev[0] in ('mouse', 'mouse2') else [ev])
                    inner.user = [FB.event(e) for e in evs]
                    self.given.append((inner.exchanges + 1, what))
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where(24)


def waits_in(m, *ids):
    """some waiting process's chain (mendels.waiting_chains) holds every
    code id in IDS"""
    import mendels as M
    return any(all(any(str(c).startswith(i) for c in ch) for i in ids) for ch in M.waiting_chains(m))


def at_menu(cls):
    """the gate of a pick in the menu of the class CLS (OURS)"""
    return lambda m: waits_in(m, 'dilex2##' + cls)


def pick(cls, item):
    """the click on the item whose id is ITEM of the shown window of the class
    CLS: its row's centre, from as_menu.esp's layout (OURS: the program is
    asked nothing, the stand-in's geometry is read)"""
    def ev(m):
        for w in reversed(shown_windows(m, cls)):
            try:
                at = item_place(m, w, item)
            except LookupError:
                continue
            return click(m, w, *at)
        raise LookupError('no item %r in a %s on the screen' % (item, cls))
    return ev


def click(m, w, x, y):
    """a left click in the window W: twice when its top window is not the
    selected one, whose first click only selects it (TM-115 p111;
    basic_window.esp)"""
    import kl0 as K
    while isinstance(K.deref(m.get_slot(w, 'superior')), K.Instance):
        w = K.deref(m.get_slot(w, 'superior'))
    here = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'selected')) is w
    return ['mouse' if here else 'mouse2', 'l', x, y]


def matches(k, item):
    """the id K is ITEM, or ends with it when ITEM is written '*TEXT'"""
    import kl0 as K
    k = K.deref(k)
    k = k.name if isinstance(k, K.Atom) else k.text if isinstance(k, K.Str) else k
    return k == item or item[0] == '*' and isinstance(k, str) and k.endswith(item[1:])


def pop(item):
    """the click on the item ITEM of the pop-up menu shown (a temporary menu,
    menu_pane.esp: one column of rows of the font's height plus 2)"""
    def ev(m):
        import kl0 as K
        p = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane'))
        x, w, top, ch = (K.deref(m.get_slot(p, s)) for s in ('x', 'w', 'items_top', 'ch'))
        for i, c in enumerate(items(items(m.get_slot(p, 'columns'))[0])):
            v = K.deref(c.args[1])              # {item, Id}
            if isinstance(v, K.Vec) and matches(v.args[1], item):
                return ['mouse', 'l', x + w // 2, top + i * (ch + 2) + ch // 2]
        raise LookupError('no item %r in the pop-up %r' % (item, m.get_slot(p, 'columns')))
    return ev


def part(name):
    """the click on the node NAME of the circuit in the edit window: the
    middle of its box, from the node's own grid place and size"""
    def ev(m):
        import kl0 as K
        C = K.ClassRef('dilex2##node_index')
        w = shown_window(m, 'edit_window')

        def g(o, s):
            return K.deref(m.get_slot(o, s))
        for v in g(g(C, 'node_index'), 'vector').args:
            e = g(K.deref(v), 'first')
            while isinstance(e, K.Vec):
                if matches(e.args[2], name):
                    n = K.deref(e.args[1])
                    gx, gy = g(w, 'grid_xsize'), g(w, 'grid_ysize')
                    x, y = inside_origin(m, w)
                    return click(m, w, x + g(n, 'x_point') * gx + g(n, 'node_width') * gx // 2 - g(w, 'current_x'),
                            y + g(n, 'y_point') * gy + g(n, 'node_height') * gy // 2 - g(w, 'current_y'))
                e = K.deref(e.args[0])
        raise LookupError('no node %r' % (name,))
    return ev


def sheet(m, cls, slot='window'):
    """the choice window kept in the class CLS's slot SLOT, its pane, or
    (None, None) when it is not on the screen; SLOT None: the one shown"""
    import kl0 as K
    if slot is None:
        w = [w for w in items(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
             if isinstance(w, K.Instance) and w.cid == 'dilex2##' + cls][-1:]
        w = w[0] if w else None
    else:
        w = K.deref(m.get_slot(K.ClassRef('dilex2##' + cls), slot))
    p = K.deref(m.get_slot(w, 'pane')) if isinstance(w, K.Instance) else None
    return (w, p) if isinstance(p, K.Instance) else (None, None)


def at_sheet(cls, slot='window'):
    """the gate of a click in that sheet: it is shown and being read"""
    return lambda m: sheet(m, cls, slot)[0] and waits_in(m, 'simpos##standard_choice_window')


def sheet_click(m, w, p, row, cell):
    import kl0 as K
    left, top, cw, ch = (K.deref(m.get_slot(p, s)) for s in ('left', 'top', 'cw', 'ch'))
    return ['mouse', 'l', left + cell * cw + cw // 2, top + row * ch + ch // 2]


def do_it(cls, slot='window'):
    """the click on `do_it` of that sheet (standard_choice_window.esp: the
    bottom row, from cell 0)"""
    def ev(m):
        import kl0 as K
        w, p = sheet(m, cls, slot)
        return sheet_click(m, w, p, K.deref(m.get_slot(w, 'rows')) - 1, 3)
    return ev


def option(cls, slot, key, value):
    """the click on the text of the value VALUE of that sheet's field KEY"""
    def ev(m):
        import kl0 as K
        w, p = sheet(m, cls, slot)
        for row, it in enumerate(items(m.get_slot(w, 'items'))):
            if K.deref(it.args[1]) == K.Atom('choose') and matches(it.args[2], key):
                x = len(K.deref(it.args[0]).codes())
                for o in items(it.args[3]):
                    if matches(o.args[1], value):
                        return sheet_click(m, w, p, row, x + 1)
                    x += len(K.deref(o.args[0]).codes()) + 1
        raise LookupError('no %s: %s in the sheet' % (key, value))
    return ev


def items(t):
    import kl0 as K
    t, out = K.deref(t), []
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def shown_window(m, cls):
    return shown_windows(m, cls)[-1]


def shown_windows(m, cls):
    """the activated instances of dilex2##CLS, in the coordinator's windows
    and their inferiors"""
    import kl0 as K
    seen, todo = [], items(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
    while todo:
        w = K.deref(todo.pop(0))
        if isinstance(w, K.Instance) and not any(w is s for s in seen):
            seen.append(w)
            try:
                todo += items(m.get_slot(w, 'inferiors'))
            except (KeyError, LookupError, K.Refusal):
                pass
    hits = [w for w in seen if w.cid == 'dilex2##' + cls and K.deref(m.get_slot(w, 'active')) == 1]
    if not hits:
        raise LookupError('no %s on the screen: %r' % (cls, [w.cid for w in seen]))
    return hits


def inside_origin(m, w):
    """basic_window.esp's inside_origin/3, read from the slots"""
    import kl0 as K

    def g(o, s):
        return K.deref(m.get_slot(o, s))
    s = g(w, 'superior')
    if not isinstance(s, K.Instance):
        p = g(w, 'pane')
        return g(p, 'left'), g(p, 'top')
    x, y = inside_origin(m, s)
    on = K.Atom('on')
    bo = g(w, 'border_width') if g(w, 'border_flag') == on else 0
    mg = 1 if g(w, 'margin_flag') == on else 0
    f = g(w, 'label_font')
    lh = 0 if g(w, 'label_flag') != on else (g(f, 'height') if isinstance(f, K.Instance) else 14) + 4
    return x + g(w, 'x') + bo + mg, y + g(w, 'y') + bo + lh + mg


def item_place(m, w, item):
    import kl0 as K
    f = K.deref(m.get_slot(w, 'window_font'))
    cw, ch = (K.deref(m.get_slot(f, s)) for s in ('width', 'height')) if isinstance(f, K.Instance) else (11, 14)
    x, y = inside_origin(m, w)
    its = items(m.get_slot(w, 'items'))
    for col in (its if its and isinstance(its[0], K.Cons) else [its]):
        col = col if isinstance(col, list) else items(col)
        for i, it in enumerate(col):
            if matches(it.args[2], item):
                return [x + 2 * cw, y + i * (ch + 2) + ch // 2]
        x += (max([len(K.deref(it.args[0]).codes()) for it in col] or [0]) + 2) * cw
    raise LookupError('no item %r' % (item,))


# The session (OURS input; no document scripts the clicks): the main menu
# (main/demo_menu.esp), its items' ids edit, sim, diag, exit
MAIN = (pick('demo_menu', 'diag'), at_menu('demo_menu'), 'main_menu')
# 終了 of the diagnosis menu, then of the main menu, `Yes` to each `EXIT ?`:
# kl1_main ends
ENDING = [
    (pick('diag_demo', 'exit'), at_menu('diag_demo'), 'learned_diagnosed'),
    (pop('yes'), at_menu('exit_check'), 'diag_exit'),
    (pick('demo_menu', 'exit'), at_menu('demo_menu'), 'main_menu_again'),
    (pop('yes'), at_menu('exit_check'), 'main_exit'),
]
# The full adder (cmp_data>full_adder.cmp): drawn, then its input values.
# That pick fails in the program: load_mdl_data/3 (editor2/mdl_intf.esp) opens
# mdl_data>full_adder.mdl, and the archive holds packet.mdl only (HELD
# absence), so 通常診断 stays `no_select`
FULL_ADDER = [
    MAIN,
    (pick('diag_demo', 'taisho'), at_menu('diag_demo'), 'diag_menu'),
    (pop('*full_adder.cmp'), at_menu('select_file_window'), 'device_menu'),
    (pick('diag_demo', 'trouble'), at_menu('diag_demo'), 'full_adder'),
    (pop('*full_adder.pat'), at_menu('select_file_window'), 'input_menu'),
]
# The packet switch, the one device with the learning's result (packet.mdl):
# input values packet.p_11, the part llc(2,0) broken with llc_x1 (tr_data>
# packet.tr), a part to which packet.mdl gives 58.3
PACKET = [
    MAIN,
    (pick('diag_demo', 'taisho'), at_menu('diag_demo'), 'diag_menu'),
    (pop('*packet.cmp'), at_menu('select_file_window'), 'device_menu'),
    (pick('diag_demo', 'trouble'), at_menu('diag_demo'), 'packet_switch'),
    (pop('*packet.p_11'), at_menu('select_file_window'), 'input_menu'),
    (pick('diag_demo', 'dev_trouble'), at_menu('diag_demo'), 'inputs_loaded'),
    (part('llc(2,0)'), at_menu('init_load'), 'part_wanted'),
    (pop('llc_x1'), at_menu('init_load'), 'faults'),
    (pick('diag_demo', 'nomal_diag'), at_menu('diag_demo'), 'fault_set'),
    # the same fault again with the learning's result used (経験知識 使う,
    # 学習プログラム結果 利用する; 学習 しない)
    (pick('diag_demo', 'jikko_mode'), at_menu('diag_demo'), 'diagnosed'),
    (option('diag_mode', 'window', 'knowledge', 'yes'), at_sheet('diag_mode'), 'mode'),
    (option('diag_mode', 'window', 'learn', 'no'), at_sheet('diag_mode'), 'mode_knowledge'),
    (do_it('diag_mode'), at_sheet('diag_mode'), 'mode_no_learning'),
    (option('diag_mode', 'knowledge_window', 'know_mdl', 'yes'),
     at_sheet('diag_mode', 'knowledge_window'), 'knowledge'),
    (do_it('diag_mode', 'knowledge_window'), at_sheet('diag_mode', 'knowledge_window'), 'knowledge_learned'),
    (pick('know_menu_window', 'exit'), at_menu('draw_knowledge'), 'learned_knowledge'),
    (pick('diag_demo', 'nomal_diag'), at_menu('diag_demo'), 'mode_set'),
] + ENDING
# シミュレーター of the main menu (simulator_kl1/k_sim_intf.esp io/3)
SIMULATOR = [
    (pick('demo_menu', 'sim'), at_menu('demo_menu'), 'main_menu'),
    (pick('k_sim_ctrl_menu', 'sub'), at_menu('k_sim_ctrl_menu'), 'sim_menu'),
    (pop('*packet.cmp'), at_menu('select_file_window'), 'sim_device_menu'),
    (pick('k_sim_ctrl_menu', 'in'), at_menu('k_sim_ctrl_menu'), 'sim_packet_switch'),
    (option('k_sim_in_choice', None, '$$', 'file'), at_sheet('k_sim_in_choice', None), 'sim_input'),
    (pop('*packet.p_11'), at_menu('select_file_window'), 'sim_input_file'),
    (option('k_sim_in_choice', None, '$$', 'do_it'), at_sheet('k_sim_in_choice', None), 'sim_input_loaded'),
    # the parts' states, from the same file (state menu: ファイル, 終了)
    (pick('k_sim_ctrl_menu', 'st'), at_menu('k_sim_ctrl_menu'), 'sim_input_set'),
    (pick('k_sim_menu1', 'file'), at_menu('k_sim_state_menu'), 'sim_states'),
    (pick('k_sim_menu1', 'exit'), at_menu('k_sim_state_menu'), 'sim_states_loaded'),
    (pick('k_sim_ctrl_menu', 'exe'), at_menu('k_sim_ctrl_menu'), 'sim_states_set'),
    (pick('k_sim_menu1', 'yes'), at_menu('k_sim_subctrl_window'), 'sim_run'),
    (pick('k_sim_ctrl_menu', 'end'), at_menu('k_sim_ctrl_menu'), 'sim_done'),
    (pick('k_sim_menu1', 'yes'), at_menu('k_sim_subctrl_window'), 'sim_end'),
] + ENDING[2:]
SESSIONS = dict(packet=PACKET, simulator=SIMULATOR)
ACTIONS = PACKET
# what the diagnosis asks of its operator, as often as it asks: is this test
# pattern the one to run (diag_kl1/diag_demo.esp tp_user_check/3)?  `do_it`
ANSWERS = [
    (do_it('tpg_result_window'), at_sheet('tpg_result_window'), 'test_pattern'),
]


def live(snap, actions=ACTIONS, record=None, budget=20_000_000_000):
    import examds_native as N
    import fep_bridge as FB
    import fep as fepm
    import ifs_sweep as X
    import mendels as M
    serve_kl1()
    X.install_listing()
    typed = install_lines() + GOAL_LINES
    pim = N.NativePim(snap, typed, budget, HEAP_LIMIT)
    pim.start()                 # the install runs while the PSI side is made
    psi = PsiSide(actions=actions, answers=ANSWERS)
    tape = []
    try:
        stop = psi.run(M.pim_exchange(pim, tape))
        pim.finish()
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except (fepm.FepError, RuntimeError) as e:
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    finally:
        pim.close()
    result = dict(stop=stop, where=psi.where(), window=pim.window()[-3000:], pimos=pim.stop(),
                  exchanges=len(tape), continued=pim.continued, given=psi.given, shots=shot_pins(psi))
    if record:
        with open(record, 'w') as f:
            # INSTALL's commands are the archive's own files: only the goal kept
            json.dump(dict(typed=GOAL_LINES, exchanges=tape, result=result), f, indent=1)
    return result, psi, pim


def replay(path, actions=None, lenient=False, exchanges=None):
    """the PSI side alone, fed PIMOS's packets from the tape PATH, each
    packet it sends checked against the live run's (mendels.tape_exchange);
    EXCHANGES: the first that many only, then the PSI is left waiting.
    -> (stop, psi, left)"""
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    psi = PsiSide(actions=ACTIONS if actions is None else actions, answers=ANSWERS)
    left = list(tape['exchanges'])[:exchanges]
    from_tape = M.tape_exchange(psi.inner, left, lenient)
    stop = psi.run((lambda sent: from_tape(sent) if left else []) if exchanges else from_tape)
    return stop, psi, left


def diagnoses(path):
    """what a tape says of each diagnosis: [([observed output, ...], the part
    the program names), ...] (io 309 and io 20's text)"""
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    out, seen = [], []
    for e in M.strings_io(tape):
        if e[0] == '>' and e[2] == 309:
            seen.append(e[3])
        elif e[0] == '>' and e[2] == 20:
            out.append((seen, e[3]))
            seen = []
    return out


def recorded_outputs(name):
    """editor_kl1/super.esp's outputs recorded from the authors' own runs
    (HELD-SOURCE), get_output1/3 (`db`), get_output3/3 (`hyoka`) or
    get_output4/3 (`keiken`), in their order"""
    import re
    text = members()['editor_kl1/super.esp'].decode('latin-1')
    got = re.findall(r'^%s\((\d+),"([^"]*)"' % name, text, re.M)
    assert [int(n) for n, _t in got] == list(range(len(got))), name
    return [t for _n, t in got]


def shot_pins(psi):
    """[[label, sha256 of the screen's dots], ...]"""
    import hashlib
    import windev
    return [[label, hashlib.sha256(repr(windev.png_rows(png)).encode()).hexdigest()]
            for label, png in psi.shots]


def write_shots(psi, prefix):
    out = []
    for i, (label, data) in enumerate(psi.shots):
        out.append('%s_%d_%s.png' % (prefix, i, label))
        with open(out[-1], 'wb') as f:
            f.write(data)
    return out


def main(argv):
    if argv[1:2] == ['install']:
        r = install(argv[2])
        w = r.pop('window')
        print(r)
        print(w[-1500:] if r['errors'] else '')
        return 0
    if argv[1:2] == ['live']:
        r, psi, _pim = live(argv[2], SESSIONS[argv[argv.index('--session') + 1] if '--session' in argv else 'packet'],
                            record=argv[argv.index('--record') + 1] if '--record' in argv else None)
        for k, v in r.items():
            print('%s: %s' % (k, v if isinstance(v, str) else repr(v)))
        if '--shots' in argv:
            print(write_shots(psi, argv[argv.index('--shots') + 1]))
        return 0
    if argv[1:2] == ['replay']:
        stop, psi, left = replay(argv[2], SESSIONS[argv[argv.index('--session') + 1]
                                                  if '--session' in argv else 'packet'])
        print('%s; %d exchanges left' % (stop, len(left)))
        for w in psi.where():
            print('  ' + w)
        if '--shots' in argv:
            print(write_shots(psi, argv[argv.index('--shots') + 1]))
        return 1 if left else 0
    if argv[1:2] == ['learn']:
        r = learn(argv[2], LEARN_GOALS)
        if '--record' in argv:
            import hashlib
            win = r['window']
            pin = dict(succeeded=r['succeeded'], errors=r['errors'], instructions=r['instructions'],
                       answer=win[win.index('\n[1] ') + 1:win.index('\n[2] ')],
                       written={n.split('>')[-1]: hashlib.sha256(t.rstrip('\n').encode()).hexdigest()
                                for n, t in r['written'].items()})
            with open(argv[argv.index('--record') + 1], 'w') as f:
                json.dump(pin, f, indent=1)
        print(r['window'][r['window'].rfind('KL1 LISTENER'):])
        for n, ok in learned(r):
            print('%s: %s' % (n, 'as the archive\'s file' if ok else 'DIFFERS'))
        return 0 if all(ok for _n, ok in learned(r)) else 1
    if argv[1:2] == ['learn-pes']:
        r = learn_pes(argv[2], [README_GOAL])
        win = r.pop('window')
        print(r)
        print(win[win.rfind('KL1 LISTENER'):])
        return 0 if '\n[2] ' in win else 1
    if argv[1:2] == ['compile']:
        ts, rep = compile_esp()
        print('classes %d failed %r' % (len(ts), rep['failed']))
        for x in rep['dropped']:
            print('dropped', x)
        for r in rep['refused']:
            print('refused %s %s/%d: %s (%s)' % (r[0], r[1][0], r[1][1], r[2], r[3][:100]))
        for r in rep['replaced']:
            print('replaced', r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
