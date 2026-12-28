#!/usr/bin/env python3
"""cbcdss (IFS No.69, ICOT 1992): "An Experimental Circuit Design Support
System", CAR, a case-based designer of digital circuits: its KL1 half on
PIMOS and its ESP half on SIMPOS, linked by the FEP's string I/O as MENDELS
and kl1graph are.  OURS.

    python3 -I psi/cbcdss.py compile [-v]
        INSTALL:48-50 "catalogue files in the 'car>source>esp' by SIMPOS
        librarian": the 73 .esp compiled by espc.py, each file into the
        package its use_package/1 names (car, retriever, psc, sax:
        INSTALL:43-46)
    python3 -I psi/cbcdss.py live PROMPT.pkl [--snap DIR] [--session NAME]
            [--record TAPE] [--shots PREFIX] [--waits]
        INSTALL:48-49 "First, please compile files in the 'car>source>kl1'
        by PIMOS shell": the 60 .kl1 compiled by PIMOS's own compiler, then
        car.doc 2.(6)[2]: `car:top` typed at the shell, on the NATIVE
        emulator (ref/native; about 40 s for the compile); the ESP half on
        the PSI (psi/kl0.py), the manual's commands as scripted picks
        (SESSIONS below).  --snap: the emulator's snapshot of PROMPT.pkl,
        made there by ref/native/export_image.py if it is not there yet
    python3 -I psi/cbcdss.py replay TAPE [--session NAME] [--shots PREFIX]
        the PSI side alone, fed PIMOS's packets from TAPE

car.doc is the archive's own manual (Shift-JIS, 1,606 lines); a line of it is
cited as car.doc:N.  Third-party files: the archive (docs/nonlocal/ifs/
exper-apps/pimos/cbcdss.tar.Z, IFS_MANIFEST.md) is read in memory only.
"""
import gzip
import json
import os
import pickle
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, '..', 'ref', 'native')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

ARCHIVE = 'exper-apps/pimos/cbcdss.tar.Z'
SRC = 'cbsdss/'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# -- the archive ---------------------------------------------------------------

# The damaged line.  specif.esp:481 and :531 and material.the:5 hold the same
# broken name: `プラズマデ`, a NUL and eight bytes that are no Shift-JIS text
# (a conversion's damage: the bytes b8..d7 of the rest shifted), which leaves
# the clause unreadable.  st_s_menu.esp holds the same list of words whole
# (`"ジョセフソン素子素子","プラズマディスプレイ","lcd","電荷転送素子"`, HELD),
# so the name is KNOWN from there.  OURS repair, in memory only.
DAMAGED = b'\x83v\x83\x89\x83Y\x83}\x83f\x00\x89\xa3\x8dD\x9cD\xe6\xa3\xa4'
WHOLE = 'プラズマディスプレイ'.encode('shift_jis')
DAMAGED_IN = {'specif.esp': 2, 'material.the': 1}


def archive():
    """{base name: bytes} of the archive, the damaged name repaired"""
    import ifs_sweep as X
    out = {}
    for n, raw in X.archive(ARCHIVE).items():
        base = n[len(SRC):] if n.startswith(SRC) else n
        k = DAMAGED_IN.get(base, 0)
        assert raw.count(DAMAGED) == k, (base, raw.count(DAMAGED))
        out[base] = raw.replace(DAMAGED, WHOLE)
    return out


def text(base):
    """a member as text (the archive is Shift-JIS, esplex.decode)"""
    from espc import esplex
    return esplex.decode(archive()[base])[0]


# -- the ESP half ("catalogued") -------------------------------------------------

USE_PACKAGE = re.compile(r'^[ \t]*use_package\((\w+)\)[ \t]*\.', re.M)
PACKAGES = ('car', 'retriever', 'psc', 'sax')       # INSTALL:43-46

_COMPILED = None


def package_of(t):
    """the package a file's use_package/1 names (the Librarian's
    special_term, psi/cil.py parts()); a file names at most one.  The one
    file with none (connect-block and the four cgm ones have it commented
    out) goes to `car`, which its users name (INFERENCE)"""
    names = set(USE_PACKAGE.findall(t))
    assert len(names) <= 1, names
    return names.pop() if names else 'car'


def compile_esp():
    """-> (templates, report): every class, in its package; nothing dropped
    silently"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], packages={}, twice=[])
        by_pkg = {}
        for f in sorted(archive()):
            if not f.endswith('.esp'):
                continue
            t = text(f)
            d, nerr = espc.parse_text(t, f)
            bad = ['%s: %s' % (f, x) for x in espc.source_refusals(d, f)]
            rep['dropped'] += bad or ['%s: %d items not parsed' % (f, nerr)] * bool(nerr)
            by_pkg.setdefault(package_of(t), []).extend(d)
        assert sorted(by_pkg) == sorted(PACKAGES), sorted(by_pkg)
        ts = []
        for pkg, defs in sorted(by_pkg.items()):
            names = [d['name'] for d in defs if d['kw'] == 'class']
            rep['twice'] += sorted('%s##%s' % (pkg, n) for n in set(names) if names.count(n) > 1)
            t, failed = espc.compile_classes(defs, pkg)
            rep['packages'][pkg] = len(t)
            rep['failed'].update({'%s##%s' % (pkg, c): str(e) for c, e in failed.items()})
            ts += t
        rep['refused'] = [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


# The stand-ins only cbcdss loads: another application has its own of the same
# name (their heads name it)
LOCAL_STANDINS = os.path.join(HERE, 'cbcdss_standin')


def local_standins():
    import espc
    out = []
    for f in sorted(os.listdir(LOCAL_STANDINS)):
        with open(os.path.join(LOCAL_STANDINS, f), encoding='utf-8') as fh:
            ts, failed = espc.compile_text(fh.read(), 'simpos', path=f)
        assert not failed and not any(t.refusals for t in ts), (f, failed)
        out += ts
    return out


# -- the KL1 half ----------------------------------------------------------------

# PIMOS refuses a compile into the login's package pimos, so the sweep's
# `work` (OURS, ref/pimm/ifs_rows.py WORK); INSTALL names no KL1 package
PACKAGE_LINE = 'setenv task:package=work'
GOAL = 'car:top'                                    # car.doc 2.(6)[2]


def kl1_files():
    return sorted(n[:-4] for n in archive() if n.endswith('.kl1'))


def install_lines():
    return [PACKAGE_LINE, 'compile([%s])' % ','.join('"%s"' % n for n in kl1_files())]


def compile_report(window):
    """the compiler's window -> (modules `Compile Succeeded`, error lines)"""
    ok = window.count('Compile Succeeded')
    bad = [ln for ln in window.splitlines() if '!ERROR!' in ln or 'Compile Failed' in ln]
    return ok, bad


# PIMOS's heap limit (cells).  The sweep's 50M asks for a collection only past
# the memory's end once the heap sits in its third to-space (100M + 50M > 134M:
# `heap full`, OBSERVED at 256,885,051 instructions); 40M asks before it.  OURS
HEAP_LIMIT = 40_000_000
# ... and how far below it a collection is asked for (pimnative's own is 4,096
# cells: `unload` of the 163 rule modules allocates more than that at once and
# ran past the limit, OBSERVED at 1,906,231,004 instructions)
HEAP_INSURANCE = 6_000_000
BUDGET = 60_000_000_000
CHECKPOINT_PASSWORD = ''        # mendels.CHECKPOINT_PASSWORD, OURS there


def native_bridge():
    """ref/native/fep_bridge.py as a module (its name is also psi's)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('native_fep_bridge',
                                                  os.path.join(NATIVE, 'fep_bridge.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class NativePim:
    """PIMOS on the native emulator from PROMPT.pkl's snapshot; its FEP is
    ref/pimm/fep.py here, at the other end of the binary's pipe.  The compile
    runs with every device fep.py's; from `car:top` on the FEP is a bridge
    (fep_bridge.BridgeFep) whose string I/O (601), files (201-205) and
    windows (104) are the PSI's, as on MENDELS's execute route.

    The binary asks IDLE when PIMOS has nothing to run; run() leaves that
    question open while the PSI works, and answers it at the next run().
    So it does with a SCSI command once BATCH packets wait for the PSI: on
    the real machine the PSI answered while the PIM ran.  With the PSI heard
    at PIMOS's idle moments only, the translator's 163 output files
    (trans.kl1 translate_p_loop) were all asked for before the first was
    answered, each a process of the PSI, and the 64th was refused (TR-055
    p5: 63 at the same time; OBSERVED 2026-12-27).  BATCH is OURS."""

    BATCH = 8

    def __init__(self, snap, budget=BUDGET):
        import ifs_sweep as X
        import longrun_ipl as L
        NB = native_bridge()
        with open(os.path.join(snap, 'fep.pkl'), 'rb') as f:
            dev, _loaded, _info = pickle.load(f)
        for n in kl1_files():
            L.add_home_file(n + '.kl1', text(n + '.kl1').encode('euc_jp'))
        X.install_listing()
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        dev.script = [('getl', ln) for ln in install_lines()]
        self.dev, self.log0, self.done, self.asked = dev, len(dev.log), None, False
        self.owed = None            # a command's answer not given to the binary yet
        self.proc = subprocess.Popen(
            [NB.BINARY, 'run', snap, '--pipe', '--budget', str(budget),
             '--heap-limit', str(HEAP_LIMIT), '--heap-insurance', str(HEAP_INSURANCE), '--priorities'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.serve_one = NB
        self.run()
        self.compiled = compile_report(self.window())
        say('compile: %d modules, errors %r' % (self.compiled[0], self.compiled[1]))
        self.compile_end = len(self.window())
        self.bridge()

    def bridge(self):
        import fep_bridge as FB
        dev = self.dev
        dev.__class__ = type('CbcdssFep', (FB.BridgeFep,),
                             dict(BRIDGED=(601, 201, 202, 203, 204, 205, FB.fepm.CREATE_WINDOW)))
        dev.bridged, dev.to_psi = set(), []
        dev.script = [('getl', GOAL)]

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])

    def reply(self, s):
        self.proc.stdin.write(s + '\n')
        self.proc.stdin.flush()

    def run(self):
        """PIMOS run until it has nothing to do; -> its packets for the PSI"""
        dev = self.dev
        if self.done is not None:
            return []
        if self.asked:
            if not (dev.replies or dev.idle()):
                return []
            self.asked = False
            self.reply('1')
        elif self.owed is not None:
            self.reply(self.owed)
            self.owed = None
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError('pimnative ended (status %s)' % self.proc.wait())
            f = line.rstrip('\n').split(' ')
            if f[0] == 'DONE':
                self.done = json.loads(line[5:])
                say('PIMOS ended: %s' % self.done['stop'])
                break
            if f[0] == 'IDLE':
                if not getattr(dev, 'to_psi', None) and dev.idle():
                    self.reply('1')
                    continue
                self.asked = True
                break
            if f[0] == 'MAXBUF':
                self.reply(str(dev.MAX_BUFFER))
                continue
            assert f[0] == 'CMD', line[:80]
            data = b'' if f[7] == '-' else bytes.fromhex(f[7])
            dev.ticks = int(f[6])
            got = dev.command(int(f[1]), int(f[2]), bytes.fromhex(f[3]), int(f[4]), int(f[5]), data)
            ans = 'NONE' if got is None else 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')
            if len(getattr(dev, 'to_psi', ())) >= self.BATCH:
                self.owed = ans
                break
            self.reply(ans)
        out = getattr(dev, 'to_psi', [])
        dev.to_psi = []
        return out

    def end(self):
        """the binary told there is nothing more; -> its DONE numbers"""
        if self.done is None:
            self.reply('0')
            line = self.proc.stdout.readline()
            assert line.startswith('DONE '), line[:80]
            self.done = json.loads(line[5:])
        self.proc.stdin.close()
        self.proc.wait()
        return self.done


def snapshot(pkl, snap):
    """the native snapshot of PKL at SNAP (made if absent)"""
    if not os.path.exists(os.path.join(snap, 'fep.pkl')):
        os.makedirs(snap, exist_ok=True)
        subprocess.run([sys.executable, '-I', os.path.join(NATIVE, 'export_image.py'), pkl, snap],
                       check=True)
    return snap


# -- the PSI side ----------------------------------------------------------------

# car.doc 2.(5) and INSTALL:21-41: the directories under the user's home and
# what goes where, by extension (HELD placement).  The home is pmpsi's
HOME = '>sys>user>pmpsi'
DATA = HOME + '>car>data'
DATA_DIRS = ['application', 'graphic', 'output', 'save', 'system']
PLACE = {'case': 'application', 'anal': 'output', 'a_save': 'save', 'dat': 'system',
         'the': 'system', 'rule': 'system', 'exe': 'system', 'exeF': 'system'}


def data_files():
    """[(directory, name, 16-bit words)] of the archive's data files, as
    INSTALL "2.2 Files Store" places them: text as its JIS words, a tab 9,
    a line end 10 (txtstrct.file_codes).  failN.exe is a PIMOS object file
    (its first word 5502h) that a kanji-code conversion on the way to the
    archive filled with ESC $ B and ESC ( B (MEASURED): those are taken out
    again; what is left ends inside its first module (asm/unlsav.py), so it
    is placed as it is and cannot be loaded"""
    import txtstrct
    out = []
    for n, raw in sorted(archive().items()):
        ext = n.rsplit('.', 1)[-1]
        if ext not in PLACE:
            continue
        if n == 'failN.exe':
            raw = re.sub(rb'\x1b(\$B|\(B)', b'', raw)
            assert raw[:2] == b'\x55\x02' and len(raw) % 2 == 0
            words = [raw[i] << 8 | raw[i + 1] for i in range(0, len(raw), 2)]
        else:
            t = text(n)             # file_codes ends every line, the last too
            words = txtstrct.file_codes(t[:-1] if t.endswith('\n') else t)
        out.append((PLACE[ext], n, words))
    return out


# the rule network the translate session made from circuit.rule (translation,
# then unload): the held failN.exe, which car.doc has the user load, does not
# load (its bytes are damaged and cut short).  Our compiler's output, not
# ICOT's file; without it here the combine session has nothing to load.
NETWORK = os.path.join(HERE, 'cbcdss_tapes')


def network_files():
    """[(directory of data>, name, 16-bit words)] of the network files"""
    out = []
    for n in ('circuit.exe', 'circuit.exeF'):
        f = os.path.join(NETWORK, n + '.gz')
        if os.path.exists(f):
            with gzip.open(f) as g:
                raw = g.read()
            out.append(('system', n, [raw[i] << 8 | raw[i + 1] for i in range(0, len(raw), 2)]))
    return out


def diagram_files():
    """the same of the block diagram files the session `named` made: the
    seven cases' (create) and solution 1's (combination, DO_IT)"""
    out = []
    d = os.path.join(NETWORK, 'diagrams')
    for n in sorted(os.listdir(d)):
        with gzip.open(os.path.join(d, n)) as g:
            raw = g.read()
        out.append(('graphic', n[:-3], [raw[i] << 8 | raw[i + 1] for i in range(0, len(raw), 2)]))
    return out


# OURS input for the session `named`, loaded with the coordinator's own
# addstate (car.doc 3.4.3.12): the starting fact, and REF10.case's three
# pieces of modification knowledge under the names the candidates use.  The
# held program files each under its sub-circuit alone (car.kl1:340 puts the
# case's list as it is, pre_trans.kl1 copy_adaptR/4 makes one fact a name)
# while every goal names a case `device(sub-circuit)`, and rule
# 修正オペレータ生成 joins the two on `case`, so as released none is ever
# found (psi/readme/cbcdss.md).
def named_facts():
    fixes = [
        ('自動点滅機能付き照明装置(センサー回路)', 'センサー交換', '光センサー', 'データ',
         'データ(温度)', '置換(測温体)'),
        ('ドットマトリクスled表示器(フォーマット変換回路)', 'rom交換', 'コード変換ROM', 'データ',
         'データ(バイナリコード)', '置換(バイナリコード変換ROM)'),
        ('録音用リモコン装置(開始曲番設定回路)', '入力インターフェース交換', '入力インターフェース1', '情報量',
         '情報量(20)', '置換(ディジタルロータリースイッチ)')]
    out = ['{1,開始,[]}.']
    for i, (case, name, part, attr, cond, act) in enumerate(fixes, 2):
        out.append('{%d,修正方法,[^(case),%s,^(name),%s,^(修正対象),[%s],^(修正属性),%s,^(修正タイプ),置換,'
                   '^(条件),[%s],^(制約),[],^(結論部),[%s],^(修正事例),%s]}.'
                   % (i, case, name, part, attr, cond, act, part))
    return '\n'.join(out) + '\n'


def facts_files(facts):
    import txtstrct
    return [('save', 'named.wme', txtstrct.file_codes(named_facts()[:-1]))] if facts else []


class PsiSide:
    """fep_bridge's PSI side (the boot program, the held front end, the
    coordinator) with cbcdss's classes in their packages and its data files
    in the home; no login typed (PIMOS's checkpoint is logged in), pmpsi
    registered with the checkpoint's password as MENDELS registers it.  The
    boot lines are kl1graph.PsiSide's."""

    def __init__(self, actions=(), max_steps=4_000_000_000, network=False, facts=False,
                 diagrams=False):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        import windev
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        self.esp, self.report = compile_esp()
        lib = K.load_six()
        for t in espc.standins() + local_standins() + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        # more than the 1985 PSI's 63 processes (standin/context.esp, limit)
        m.set_slot(K.ClassRef('simpos##context'), 'limit', 255)
        saved = FS.EMPTY_DIRS
        FS.EMPTY_DIRS = list(saved) + ['%s>%s' % (DATA, d) for d in DATA_DIRS]
        try:
            FS.mount(m)
        finally:
            FS.EMPTY_DIRS = saved
        M.install_fonts(m)
        # kanji_28 (window.esp:16, adviser.esp:1373) is not held: its name is
        # entered for kanji_16.font's file, as ICOTEXT, sum and GOG have it
        # (OURS-SUBSTITUTE, psi/fonts/README.md)
        M.substitute_font(m, 'kanji_28.font', 'kanji_16.font')
        windev.device(m).fallback = True
        M.install_row_files(m, [('%s>%s>%s' % (DATA, d, n), w)
                                 for d, n, w in data_files() + (network_files() if network else [])
                                 + facts_files(facts) + (diagram_files() if diagrams else [])])
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        m.set_slot(prog, 'fe_in', fi[0])
        m.set_slot(prog, 'fe_out', fo[0])
        inner = self.inner = FB.PsiSide.__new__(FB.PsiSide)
        inner.fe_in, inner.fe_out, inner.m, inner.prog = fi[0], fo[0], m, prog
        inner.script = dict(login=[], shell=[])
        inner.user, inner.shell = [], []
        inner.user_at = inner.shell_at = None
        inner.windows, inner.getl, inner.exchanges = set(), False, 0
        self.m = m
        self.actions = list(actions)
        self.given = []         # (exchange, what) of each action given
        self.shots = []         # (label, png bytes): before each action, and the end
        self.asking = False     # PIMOS waits for a line typed (110)
        self.ended = None       # why the script stopped early: the pick not found

    @property
    def exchanges(self):
        return self.inner.exchanges

    def shot(self, label):
        import windev
        self.shots.append((label, windev.png_bytes(windev.device(self.m).frame)))

    def next_action(self):
        """the next action's coordinator events, or [] (none left, or its
        item is not on the screen: `ended` says so)"""
        import fep_bridge as FB
        act = self.actions[0]
        if act[0] == 'answer':
            # ['answer', TEXT]: TEXT typed for each line PIMOS asks for (its
            # 110), until it asks for something else (the coordinator asks as
            # many questions as its case has failure rules)
            if self.asking:
                self.asking = False
                act = ['keys', act[1]]
                self.actions.insert(0, act)
            else:
                self.actions.pop(0)
                if not self.actions:
                    return []
                act = self.actions[0]
        if act[0] == 'each':
            # ['each', MARK, DONE]: every item whose label begins with MARK
            # picked, then DONE, until neither is on the screen (data_flow's
            # select component menu comes once for each shared function)
            labels = [i['label'] for i in menu_items(self.m)]
            it = next((x for x in labels if x.startswith(act[1])), None) or (
                act[2] if act[2] in labels else None)
            if it is not None:
                act = ['pick', it]
                self.actions.insert(0, act)
            else:
                self.actions.pop(0)
                if not self.actions:
                    return []
                act = self.actions[0]
        kind = act[0]
        what = ' '.join(str(x) for x in act)
        if kind == 'pick':
            found = [i for i in menu_items(self.m) if i['label'] == act[1]]
            if not found:
                self.ended = 'no item %r on the screen; its items: %r' % (
                    act[1], [i['label'] for i in menu_items(self.m)][:60])
                return []
            it = found[0]
            ev = [['move', it['x'], it['y']]] + [['mouse', 'l', it['x'], it['y']]] * (
                1 if it['selected'] else 2)
        elif kind == 'keys':
            ev = FB.key_script(act[1])
        elif kind == 'select':
            # a click on the window's label selects it, so the keys go to it
            at = label_of(self.m, act[1])
            if at is None:
                self.ended = 'no window %r on the screen' % act[1]
                return []
            ev = [['move'] + list(at), ['mouse', 'l'] + list(at)]
        elif kind == 'leave':
            # the mouse taken off a temporary window ("マウスをはずすまで",
            # message_w.esp wait/1): to the first screen corner clear of it
            ev = [['move'] + list(next(c for c in ((1270, 940), (4, 940), (4, 4), (1270, 4))
                                       if not on_temporary(self.m, *c)))]
        else:
            ev = [act]
        self.actions.pop(0)
        self.shot(re.sub(r'\W+', '_', what).strip('_').lower() or 'action')
        self.given.append((self.exchanges + 1, what))
        say('action: %s' % what)
        return [FB.event(e) for e in ev]

    def run(self, exchange):
        inner = self.inner

        def wrapped(from_psi):
            out = exchange(from_psi)
            for raw in out:
                if len(raw) >= 12:
                    op = int.from_bytes(raw[8:12], 'big')
                    self.asking = op == 110 or self.asking and op != 620
            if not out and not inner.user and self.actions and self.ended is None:
                inner.user = self.next_action()
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where()


def on_temporary(m, x, y):
    """the dot (X, Y) is on a temporary window the coordinator watches"""
    import kl0 as K
    for w in items_of(m.get_slot(K.ClassRef('simpos##coordinator'), 'temporaries')):
        p = K.deref(m.get_slot(w, 'pane'))
        if isinstance(p, K.Instance):
            a, b, c, d = (K.deref(m.get_slot(p, n)) for n in ('x', 'y', 'w', 'h'))
            if a <= x < a + c and b <= y < b + d:
                return True
    return False


def label_of(m, title):
    """a dot of the label strip of the window titled TITLE, or None"""
    import kl0 as K
    for w in items_of(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows')):
        try:
            p, t = K.deref(m.get_slot(w, 'pane')), K.deref(m.get_slot(w, 'title'))
        except K.Refusal:
            continue                    # a pop-up, no title
        if isinstance(p, K.Instance) and isinstance(t, K.Str) and label_text(t) == title:
            return K.deref(m.get_slot(p, 'x')) + 8, K.deref(m.get_slot(p, 'y')) + 8
    return None


def items_of(t):
    """a kl0 list (frozen or not) as a Python list"""
    import kl0 as K
    t, out = K.deref(t), []
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


# kanji_16.font's arrows, row 0x2B (esplex.PUA_2B; cir_w_man.esp's menu)
ARROWS = {0x2b21: '\u2192', 0x2b22: '\u2190', 0x2b23: '\u2191', 0x2b24: '\u2193'}


def label_text(s):
    """a string's JIS cells as text, the full-width letters, digits and
    signs as ASCII (unicodedata NFKC; the PSI has one code for both)"""
    import kanji_font
    import unicodedata
    return ''.join(unicodedata.normalize('NFKC', ARROWS.get(c) or kanji_font.char(c) or '?')
                   for c in s.codes()).replace('\u2212', '-').strip()


def menu_items(m):
    """Every item that can be chosen on the screen: [{label, x, y, selected}],
    (x, y) the item's middle on the device, `selected` whether a click there
    counts at once (a pop-up, or a menu in the selected window; elsewhere the
    first click only selects the window, TM-115 p111).  Read from the
    stand-ins' own slots (menu_pane.esp, basic_window.esp, as_menu.esp), with
    their layout rules; the click itself goes through them."""
    import kl0 as K
    C = K.ClassRef('simpos##coordinator')

    def slot(o, n):
        return K.deref(m.get_slot(o, n))
    out = []
    pane = slot(C, 'menu_pane')
    if isinstance(pane, K.Instance):
        x = slot(pane, 'x') + 2
        for col, w in zip(items_of(slot(pane, 'columns')), items_of(slot(pane, 'widths'))):
            for r, it in enumerate(items_of(col)):
                if K.deref(it.args[1]) != K.Atom('no_select'):
                    y = slot(pane, 'items_top') + r * (slot(pane, 'ch') + 2) + slot(pane, 'ch') // 2
                    out.append(dict(label=label_text(K.deref(it.args[0])), x=x + w // 2, y=y,
                                    selected=True, on='pop-up'))
            x += w
    sel = slot(C, 'selected')

    def cell(w):
        f = slot(w, 'window_font')
        if isinstance(f, K.Instance):
            return slot(f, 'width'), slot(f, 'height')
        return 11, 14

    def insets(w):
        b = slot(w, 'border_width') if slot(w, 'border_flag') == K.Atom('on') else 0
        g = 1 if slot(w, 'margin_flag') == K.Atom('on') else 0
        lh = 0
        if slot(w, 'label_flag') == K.Atom('on'):
            f = slot(w, 'label_font')
            lh = (slot(f, 'height') if isinstance(f, K.Instance) else 14) + 4
            if slot(w, 'label_position') == K.Atom('bottom'):
                lh = 0
        return b + g, b + lh + g

    def walk(w, ox, oy, top):
        """W's outer corner at (OX, OY)"""
        try:
            menu = slot(w, 'menu')
        except (KeyError, K.Refusal):
            return
        l, t = insets(w)
        ix, iy = ox + l, oy + t
        if w is top:            # drawn where its pane is (clamped to the screen)
            pane = slot(w, 'pane')
            if not isinstance(pane, K.Instance):
                return
            ix, iy = slot(pane, 'left'), slot(pane, 'top')
        if menu == K.Atom('yes'):
            cw, ch = cell(w)
            iw, ih = slot(w, 'w') - 2 * l, slot(w, 'h') - t - l
            cols = items_of(slot(w, 'items'))
            if not (cols and (isinstance(cols[0], K.Cons) or cols[0] == K.NIL)):
                cols = [cols]
            x = ix
            for col in cols:
                its = items_of(col) if not isinstance(col, list) else col
                wd = max([len(K.deref(i.args[0]).codes()) for i in its] + [0]) + 2
                wd = iw if len(cols) == 1 else wd * cw
                for r, it in enumerate(its):
                    y = iy + r * (ch + 2)
                    if y + ch + 2 > iy + ih or x >= ix + iw:
                        break
                    if K.deref(it.args[1]) != K.Atom('no_select'):
                        out.append(dict(label=label_text(K.deref(it.args[0])),
                                        x=min(x + wd // 2, ix + iw - 2), y=y + ch // 2,
                                        selected=sel is top, on=w.cid))
                x += wd
        try:
            inferiors = items_of(slot(w, 'shown_inferiors'))
        except (KeyError, K.Refusal):
            inferiors = []
        for i in inferiors:
            walk(i, ix + slot(i, 'x'), iy + slot(i, 'y'), top)
    for w in items_of(slot(C, 'windows')):
        try:
            walk(w, slot(w, 'x'), slot(w, 'y'), w)
        except (KeyError, K.Refusal):
            continue
    return out


# -- the sessions ------------------------------------------------------------------

# car.doc 2.(6)[2]: "initialize, analyze, retrieve, combine, graphic, store",
# initialize first; "using data already saved, a design may be started from
# the middle": the archive's own saved problem Aircon6.anal is retrieve's
# input and REF10.case the case base.  The picks are the menus' own labels
INITIALIZE = [['pick', 'initialize'], ['pick', 'REF10'], ['leave']]
# car.doc 3.3.3 (retrieve reads the problem file under data>output); a RETURN
# answers the I/O window (retriever.kl1:59 getl), the mouse taken off each
# `success` window
RETRIEVE = [['pick', 'retrieve'], ['pick', 'Aircon6'], ['pick', 'case_mapping'], ['keys', ''],
            ['leave'], ['pick', 'exit'], ['leave']]
EXIT = [['pick', 'EXIT'], ['pick', 'yes']]


def candidate(n):
    """car.doc 3.4.3: candidate N selected and confirmed, its own rules added
    (demo_trans), the working memory cleared and the starting fact made (car.doc's own
    watchstate example has it: `1:開始`), then combination, not traced"""
    return [['pick', 'select'], ['pick', '解候補%d' % n], ['keys', 'y'], ['pick', 'demo_trans'],
            ['pick', 'clearstate'], ['pick', 'make'], ['pick', '開始'], ['pick', 'combination'],
            ['select', 'I/O WINDOW'], ['answer', 'n']]


# car.doc 3.5.3.2 monitor of solution 1's diagram file, 3.5.3.4 the source
# case of one of its blocks (時計回路) beside it, the reduced view shown and
# hidden, both windows left
REFER = [['pick', 'graphic'], ['pick', 'monitor'], ['pick', 'yes'], ['pick', 'load'],
         ['pick', 'result'], ['pick', 'first'], ['mouse', 'r', 60, 600], ['pick', 'yes'],
         ['pick', 'show'], ['pick', 'auto'], ['pick', 'hide'], ['pick', 'exit'],
         ['pick', 'exit'], ['pick', 'yes'], ['leave']]


# car.doc 3.2.3, each command of the analyzer on the held saved problem:
# save (nothing changed yet: the ORACLE is the held file), specification
# (modify; its table of every specification), function (the hierarchy tree
# in its editor), data_flow (the flow table, the analysis, the shared
# components chosen, the target browser declined), control (its five
# special functions given up, the latest data flow), constraint (one
# medium's fact looked at)
EDIT = [['pick', 'save'], ['keys', 'saved'],
        ['pick', 'specification'], ['pick', 'modify'], ['keys', ''], ['pick', '全仕様'], ['leave'],
        ['pick', 'exit'], ['pick', 'yes'], ['pick', 'no'],
        ['pick', 'function'], ['pick', 'modify'], ['pick', '→'], ['pick', 'exit'], ['pick', 'yes'],
        ['pick', 'no'],
        ['pick', 'constraint'], ['pick', 'input'], ['pick', 'f10同期信号パルス'],
        ['pick', 'f10同期信号パルスの同期信号パルス'], ['pick', 'exit'], ['pick', 'exit'],
        ['pick', 'EXIT'],
        ['pick', 'control'], ['pick', 'input'], ['pick', 'exit'], ['pick', 'yes']] + \
    5 * [['pick', 'abort']] + [['pick', 'exit'], ['pick', 'yes'], ['pick', 'no'],
                               ['pick', '-EXIT-'], ['pick', 'yes']]


SESSIONS = {
    # start, then EXIT (ioDevice.esp exit_check/1 asks `exit?`)
    'start': EXIT,
    # car.doc 3.1
    'initialize': INITIALIZE + EXIT,
    # car.doc 3.2: the analyzer entered
    'analyze': INITIALIZE + [['pick', 'analyze'], ['pick', 'load'], ['pick', 'Aircon6'], ['leave'],
                             ['pick', 'create'], ['keys', 'ours'], ['pick', '-EXIT-'],
                             ['pick', 'yes']] + EXIT,
    # car.doc 3.2.3.3 [2] (2)-(9), data_flow to its end: the analysis made
    # again from the table, the shared components chosen, the second partial
    # flow's target structure browsed and scrolled.  2 minutes
    'flow': INITIALIZE + [['pick', 'analyze'], ['pick', 'load'], ['pick', 'Aircon6'], ['leave'],
                          ['pick', 'data_flow'], ['pick', 'modify'], ['pick', 'create'],
                          ['pick', 'next'], ['pick', 'do_it'], ['pick', 'yes'],
                          ['each', '?', 'DO IT'], ['pick', 'yes'], ['pick', 'next'],
                          ['pick', 'browse'], ['pick', 'スクロール'], ['pick', '→'],
                          ['pick', '終了'],
                          # the browser lies on the Components window: HIDE,
                          # by the middle button's window manipulator
                          ['mouse', 'm', 640, 300], ['pick', 'HIDE'], ['pick', 'EXIT'],
                          ['pick', 'no'], ['pick', '-EXIT-'], ['pick', 'yes']] + EXIT,
    'edit': INITIALIZE + [['pick', 'analyze'], ['pick', 'load'], ['pick', 'Aircon6'], ['leave']] +
            EDIT + EXIT,
    # car.doc 3.3
    'retrieve': INITIALIZE + RETRIEVE + EXIT,
    # car.doc 3.4: the coordinator's set_up is left at its start values; the
    # solution candidate selected and confirmed, then combination
    # car.doc 3.5: a block diagram made from the case base (create, case) and
    # shown (monitor, load)
    'graphic': [['pick', 'graphic'], ['pick', 'create'], ['pick', 'case'], ['pick', 'REF10'],
                ['select', 'I/O WINDOW'], ['keys', 'REF10a'], ['keys', 'REF10b']] + 5 * [['keys', '']] +
               [['pick', 'ABORT'], ['pick', 'EXIT'], ['pick', 'monitor'], ['pick', 'yes'],
                ['pick', 'load'], ['pick', 'case'], ['pick', 'REF10a'], ['pick', 'offset'],
                ['pick', '10%'], ['pick', '\u2192'], ['pick', '\u2193'],
                ['mouse', 'l', 420, 131], ['pick', '障害登録'], ['pick', 'advise'],
                ['pick', '失敗因果関係獲得'],
                ['mouse', 'l', 200, 131], ['pick', '大小比較回路1'],
                ['pick', '大小比較回路1の何<が>どうした'], ['select', '障害原因の入力'],
                ['keys', 'delay'], ['keys', 'long'], ['keys', 'y'],
                ['mouse', 'l', 200, 131], ['mouse', 'l', 200, 131], ['pick', '結果入力'], ['pick', '大小比較回路1'],
                ['pick', '大小比較回路1<が>どうなる'], ['select', '結果の入力'],
                ['keys', 'stop'], ['keys', 'y'], ['pick', 'EXIT'],
                ['pick', '失敗予測質問D/B生成'], ['pick', 'save'], ['leave'], ['pick', 'ABORT'],
                ['pick', 'exit'], ['pick', 'yes'], ['leave']] + EXIT,
    # car.doc 3.4.3.4 translation of circuit.rule (its 163 rules to KL1 modules,
    # each compiled by PIMOS), then 3.4.3.7 unload: the network saved as
    # data>system>circuit.exe and .exeF.  About 10 minutes
    'translate': INITIALIZE + RETRIEVE + [['pick', 'combine'], ['pick', 'translation'],
                                          ['pick', 'circuit.rule'], ['pick', 'unload'],
                                          ['select', 'I/O WINDOW'],
                                          ['keys', 'circuit.exe'], ['pick', '[EXIT]'],
                                          ['leave']] + EXIT,
    # car.doc 3.4.3.6 load of that network, 3.4.3.2 select, 3.4.3.5
    # demo_trans (the candidate's own rules added), 3.4.3.3 combination
    # car.doc 3.6.3.10: the case files merged into one, here REF10 alone (its
    # first click selects the menu), so the file written is REF10 again
    'build': [['pick', 'build'], ['pick', 'merge_case'], ['pick', 'MERGE ALL'],
              ['pick', 'MERGE ALL'], ['pick', 'yes'], ['keys', 'ALL'],
              ['pick', '-EXIT-'], ['pick', 'yes']] + EXIT,
    'combine': INITIALIZE + RETRIEVE + [['pick', 'combine'], ['pick', 'load'],
                                        ['pick', 'circuit.exe']] + candidate(1) +
               [['pick', '[EXIT]'], ['leave']] + EXIT,
    # the whole route with named_facts() in place of the `make` (OURS input):
    # the case base's diagram files first, so that a solution's block can show
    # its case; then the network, the facts, combination; solution 1's
    # diagram file made (car.doc 3.4.3.3) and shown (3.5.3.2), one of its
    # blocks' cases beside it with the reduced view (3.5.3.4)
    'named': [['pick', 'graphic'], ['pick', 'create'], ['pick', 'case'], ['pick', 'REF10'],
              ['select', 'I/O WINDOW']] + [['keys', 'C%d' % k] for k in range(1, 8)] +
             [['pick', 'ABORT'], ['pick', 'EXIT'], ['leave']] + INITIALIZE + RETRIEVE +
             [['pick', 'combine'], ['pick', 'load'], ['pick', 'circuit.exe'],
              ['pick', 'select'], ['pick', '解候補1'], ['keys', 'y'], ['pick', 'demo_trans'],
              ['pick', 'addstate'], ['pick', 'named.wme'], ['pick', 'combination'],
              ['select', 'I/O WINDOW'], ['answer', 'n'], ['pick', '解1'], ['pick', 'DO_IT'],
              ['keys', 'first'], ['pick', '[EXIT]'], ['leave']] + REFER + EXIT,
    # its last part alone, on the diagram files it made (diagram_files())
    'refer': REFER + EXIT,
}


NEEDS_NETWORK = {'combine', 'named'}         # sessions that load network_files()
NEEDS_FACTS = {'named'}
NEEDS_DIAGRAMS = {'refer'}


def live(pkl, snap, session='start', record=None):
    import fep_bridge as FB
    import mendels as M
    from concurrent.futures import ThreadPoolExecutor
    snapshot(pkl, snap)
    with ThreadPoolExecutor(1) as ex:       # the compile runs in the binary meanwhile
        started = ex.submit(NativePim, snap)
        psi = PsiSide(SESSIONS[session], network=session in NEEDS_NETWORK,
                      facts=session in NEEDS_FACTS,
                      diagrams=session in NEEDS_DIAGRAMS)
        pim = started.result()
    tape = []
    try:
        stop = psi.run(M.pim_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except Exception as e:      # noqa: BLE001 -- a stop, reported
        import traceback
        traceback.print_exc()
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    done = pim.end()
    result = dict(stop=stop, ended=psi.ended, left=len(psi.actions), where=psi.where(),
                  window=pim.window()[pim.compile_end:][-40000:], compiled=pim.compiled[0],
                  instructions=done['instructions'], pim_stop=str(done['stop'])[:200],
                  exchanges=len(tape), given=psi.given)
    if record:
        with gzip.GzipFile(record, 'wb', mtime=0) as f:
            f.write(json.dumps(dict(session=session, exchanges=tape, result=result)).encode())
    return result, psi, pim


def load_tape(path):
    with gzip.open(path) as f:
        return json.loads(f.read())


def replay(path, session=None, lenient=False):
    """the PSI side alone, fed the tape's packets.  -> (stop, psi, left)"""
    import mendels as M
    tape = load_tape(path)
    name = session or tape['session']
    psi = PsiSide(SESSIONS[name], network=name in NEEDS_NETWORK,
                  facts=name in NEEDS_FACTS,
                  diagrams=name in NEEDS_DIAGRAMS)
    left = list(tape['exchanges'])
    stop = psi.run(M.tape_exchange(psi.inner, left, lenient))
    return stop, psi, left


def written(m, directory, name):
    """[(version, text)] of the files DATA>DIRECTORY>NAME on the PSI, newest
    first"""
    import txtstrct
    return txtstrct.file_versions(m, '%s>%s' % (DATA, directory), name)


def names_in(m, directory):
    """the names of the files of DATA>DIRECTORY on the PSI"""
    import kl0 as K
    import txtstrct
    d = txtstrct.directory(m, '%s>%s' % (DATA, directory))
    return sorted({K.deref(e.args[0]).text for e in items_of(m.get_slot(d, 'entries'))})


def written_words(m, directory, name):
    """the 16-bit words of the newest DATA>DIRECTORY>NAME on the PSI"""
    import kl0 as K
    import txtstrct
    d = txtstrct.directory(m, '%s>%s' % (DATA, directory))
    fs = [K.deref(e.args[1]) for e in items_of(m.get_slot(d, 'entries'))
          if K.deref(e.args[0]).text == name]
    f = max(fs, key=lambda x: m.get_slot(x, 'version'))
    return list(K.deref(m.get_slot(f, 'contents')).codes())


def packet_text(raw):
    """a packet's ASCII, its JIS letters and spaces read as ASCII"""
    out = ''.join(chr(raw[i + 1]) if raw[i] == 0x23 else ' ' if raw[i:i + 2] == b'!!' else ''
                  for i in range(0, len(raw) - 1, 2))
    odd = ''.join(chr(raw[i + 1]) if raw[i] == 0x23 else ' ' if raw[i:i + 2] == b'!!' else ''
                  for i in range(1, len(raw) - 1, 2))
    return out + '\n' + odd


def write_shots(psi, prefix):
    out = []
    for n, (label, data) in enumerate(psi.shots, 1):
        out.append('%s_%d_%s.png' % (prefix, n, label))
        with open(out[-1], 'wb') as f:
            f.write(data)
    return out


def option(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def main(argv):
    if len(argv) > 2 and argv[1] in ('live', 'replay'):
        if argv[1] == 'live':
            snap = option(argv, '--snap', os.path.join(os.path.dirname(os.path.abspath(argv[2])),
                                                       'native-prompt'))
            result, psi, _pim = live(argv[2], snap, option(argv, '--session', 'start'),
                                     option(argv, '--record'))
            for k, v in result.items():
                print('%s: %s' % (k, v))
        else:
            stop, psi, left = replay(argv[2], option(argv, '--session'), '--lenient' in argv)
            print('stop: %s: %s' % (stop.cause, stop.detail) if stop else 'stop: none')
            print('ended: %s' % psi.ended)
            print('where: %r' % (psi.where(),))
            print('exchanges left: %d; given %r' % (len(left), psi.given))
        if '--keep' in argv:            # DIRECTORY of data>, its new files' words to OUT/NAME.gz
            d, out = option(argv, '--keep').split('=')
            for n in names_in(psi.m, d):
                if n not in {x for e, x, _ in data_files() if e == d}:
                    ws = written_words(psi.m, d, n)
                    with gzip.GzipFile(os.path.join(out, n + '.gz'), 'wb', mtime=0) as f:
                        f.write(b''.join(w.to_bytes(2, 'big') for w in ws))
                    print('kept: %s, %d words' % (n, len(ws)))
        if '--file' in argv:            # DIRECTORY/NAME of data>, to stdout
            d, n = option(argv, '--file').split('/')
            for v, t in written(psi.m, d, n):
                print('==== %s version %s' % (n, v))
                print(t)
        if '--waits' in argv:
            import mendels as M
            for c in M.waiting_chains(psi.m):
                if any(isinstance(x, str) and x.split('##')[0] in PACKAGES for x in c):
                    print('waits: ' + ' < '.join(map(str, c[:14])))
        if '--shots' in argv:
            for p in write_shots(psi, option(argv, '--shots')):
                print('shot: ' + p)
        return 0
    if len(argv) > 1 and argv[1] == 'compile':
        ts, rep = compile_esp()
        print('classes compiled: %d (%s); failed: %d; twice: %r' % (
            len(ts), ', '.join('%s %d' % kv for kv in sorted(rep['packages'].items())),
            len(rep['failed']), rep['twice']))
        print('items dropped by the parser: %d' % len(rep['dropped']))
        print('predicates refused: %d' % len(rep['refused']))
        if '-v' in argv:
            for r in rep['dropped'] + sorted(rep['failed'].items()) + rep['refused']:
                print('  %s' % (r,))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
