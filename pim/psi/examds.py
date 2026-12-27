#!/usr/bin/env python3
"""examds (IFS No.67, the Experimental Adaptive Model-based Diagnostic
System, "DILEX2", ICOT 1992) on PIMOS and SIMPOS together.  OURS."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ARCHIVE = 'exper-apps/pimos/examds.tar.Z'
ESP_PACKAGE = 'dilex2'
# the application's own classes the archive lost, reconstructed (examds_standin/)
LOST = ('learn_control.esp',)

# demo_comp.esp compile_files/2 (HELD-SOURCE): the wildcards of each module
CATALOGUE = [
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
    win = pim.window()
    return dict(files=len(names), stop=pim.stop(), instructions=pim.done['instructions'],
                succeeded=win.count('Compile Succeeded'), errors=win.count('!ERROR!'),
                relinked='Relink Succeeded' in win, window=win)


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


class PsiSide:
    """kl1graph.PsiSide's shape for examds: fep_bridge's PSI side with the
    package dilex2, the archive's files under `me:`, and scripted actions"""

    def __init__(self, actions=(), max_steps=50_000_000):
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
        for t in espc.standins() + standins() + ts + self.esp:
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
        inner = FB.PsiSide.__new__(FB.PsiSide)
        inner.fe_in, inner.fe_out, inner.m, inner.prog = fi[0], fo[0], m, prog
        m.set_slot(prog, 'fe_in', fi[0])
        m.set_slot(prog, 'fe_out', fo[0])
        inner.script = dict(login=[], shell=[])
        inner.user, inner.shell = [], []
        inner.user_at = inner.shell_at = None
        inner.windows, inner.getl, inner.exchanges = set(), False, 0
        self.inner, self.m = inner, m
        self.actions = list(actions)
        self.given, self.shots = [], []

    def shot(self, label):
        import windev
        self.shots.append((label, windev.png_bytes(windev.device(self.m).frame)))

    def run(self, exchange):
        import fep_bridge as FB
        inner = self.inner

        def wrapped(from_psi):
            out = exchange(from_psi)
            if not out and not inner.user and self.actions:
                ev, gate, what = self.actions[0][:3]
                if gate is None or gate(self.m):
                    self.actions.pop(0)
                    self.shot(what)
                    inner.user = [FB.event(e) for e in (FB.key_script(ev[1]) if ev[0] == 'keys' else [ev])]
                    self.given.append((inner.exchanges + 1, what))
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where(24)


def live(snap, actions=(), record=None, budget=20_000_000_000):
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
    psi = PsiSide(actions=actions)
    tape = []
    try:
        stop = psi.run(M.pim_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except (fepm.FepError, RuntimeError) as e:
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    finally:
        pim.close()
    result = dict(stop=stop, where=psi.where(), window=pim.window()[-3000:], pimos=pim.stop(),
                  exchanges=len(tape), given=psi.given, screen=FB.screen(psi.inner))
    if record:
        with open(record, 'w') as f:
            json.dump(dict(typed=typed, exchanges=tape, result=result), f, indent=1)
    return result, psi, pim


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
        r, psi, _pim = live(argv[2], record=argv[argv.index('--record') + 1] if '--record' in argv else None)
        for k, v in r.items():
            print('%s: %s' % (k, v if isinstance(v, str) else repr(v)))
        if '--shots' in argv:
            print(write_shots(psi, argv[argv.index('--shots') + 1]))
        return 0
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
