#!/usr/bin/env python3
"""GOG, the Go playing game system (parallel version; IFS No.53,
`exper-apps/pimos/gog-kl1.tar.Z`, ICOT 1992-93) on PIMOS and SIMPOS
together: the thinking module (48 KL1 modules) on PIMOS, run by the
native emulator (ref/native) on N PEs, and the I/O modules (the board,
the windows, 228 ESP classes) on the PSI (psi/kl0.py, compiled by
psi/espc.py), linked by the FEP's string I/O as MENDELS is.  OURS.

    python3 -I psi/gog_kl1.py compile [-v]
        INSTALL.e (1) 7: the 207 files allcmp.com names, compiled into
        the package `cgs`
    python3 psi/gog_kl1.py install [--n N]
        INSTALL.e (2): `take("make.com")` typed at the Listener: PIMOS's
        own compiler compiles the 48 modules and unload:package writes
        >sys>user>cgs>gog_y.exe, kept in WORK (not in git)
    python3 psi/gog_kl1.py live [--route NAME] [--n N] [--record TAPE] [--shots PREFIX]
        OPERATION.e: `take("setup.com")` at the Listener, then the GOG
        menu's DEMO and a game (ROUTES: game, score, self)
    python3 -I psi/gog_kl1.py replay TAPE [--shots PREFIX] [--report]
        the PSI side alone, fed PIMOS's packets from TAPE

install and live need slim.pkl (MULTICORE.md "Quick path"; $M5_CACHE,
default ~/pim-checkpoints/slim.pkl) and the built ref/native.
The link and the choices: psi/readme/gog_kl1.md.

Third-party files: the archive is read in memory; gog_y.exe, PIMOS's
output from it, and the source files PIMOS reads are written only under
WORK ($GOG_KL1_WORK, default ~/pim-checkpoints/gog_kl1), never in the
repository.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..')
for _p in ('asm', 'ref/pimm', 'ref/native', 'tools', 'psi'):
    sys.path.insert(0, os.path.join(PIM, _p))

ARCHIVE = 'exper-apps/pimos/gog-kl1.tar.Z'
PACKAGE = 'cgs'                         # login.com `package :- cgs`, commu.kl1 "cgs##cgs_fep" (HELD)
WORK = os.environ.get('GOG_KL1_WORK') or os.path.expanduser('~/pim-checkpoints/gog_kl1')
CGS_DIR = 'sys/user/cgs'                # >sys>user>cgs, make.com's and setup.com's (HELD)
HOME_DIR = 'sys/user/pmpsi'             # the PIMOS user's home (longrun_ipl.HOME)
HEAP = 40_000_000                       # cells a PE (OURS)
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{base name: bytes} of the held archive, read in memory (the ESP
    directory's README, INSTALL and OPERATION are the top ones' copies
    for the I/O half; the top ones are kept)"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = {}
        for n, raw in sorted(X.archive(ARCHIVE).items(), key=lambda e: -e[0].count('/')):
            _FILES[os.path.basename(n)] = raw
    return _FILES


# ---------------------------------------------------------------- the ESP half
def sources():
    """the members allcmp.com's fxds/1 names, in its order (HELD); names
    there and in the archive differ in case only"""
    import espc
    t = espc.esplex.decode(archive()['allcmp.com'])[0]
    have = {n.upper(): n for n in archive()}
    return [have[n.upper()] for n in re.findall(r'">sys>user>cgs>([^">]+)"', t)]


def f822(raw):
    """The release's suuji.font and suuji2.font as the PSI's font file (f822,
    psi/winfb.py Font).  MEASURED: the release holds the same font with a
    32-bit word a field: a 16-word header (height, width, glyphs, the strip's
    bits and rows, ...; no magic), 8 words a glyph, the strip's rows, zeros
    to a multiple of 512 bytes.  DERIVED: the f822 file made here is byte
    for byte the one gog-esp.tar.Z holds under the same name
    (test_gog_kl1.py test_fonts)."""
    import struct
    w = struct.unpack('>%dI' % (len(raw) // 4), raw)
    n, bits, rows = w[2], w[3], w[4]
    head = [0xf822, w[0], w[1], w[1], n, bits, rows] + [0] * 6 + list(w[9:13]) + [0] * 4
    recs = w[16:16 + 8 * n]
    step32, step16 = (bits + 31) // 32 * 4, (bits + 15) // 16 * 2
    at = 4 * (16 + 8 * n)
    strip = b''.join(raw[at + i * step32:at + i * step32 + step16] for i in range(rows))
    return struct.pack('>%dH' % (21 + 8 * n), *head, *recs) + strip


def joseki_text(raw):
    """A joseki file as ASCII text: the release holds the PSI's own 16-bit
    JIS words (MEASURED; gog-esp's copies are ASCII)"""
    import struct
    import espc
    back = {espc.jis_code(chr(c)): chr(c) for c in range(0x20, 0x7f)}
    back[0x0a] = '\n'
    return ''.join(back[c] for c in struct.unpack('>%dH' % (len(raw) // 2), raw)).encode('ascii')


_COMPILED = None


def compile_package():
    """-> (templates, report): nothing dropped silently"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        defs, dropped = [], []
        for name in sources():
            text = espc.esplex.decode(archive()[name])[0].replace('\x00', '')
            d, nerr = espc.parse_text(text, name)
            for line in espc.source_refusals(d, name):
                dropped.append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in dropped):
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        _COMPILED = ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                             refused=[(t.id, k, why, str(det)) for t in ts for k, why, det in t.refusals])
    return _COMPILED


# ------------------------------------------------------------ the session
# A click's place is MEASURED on the drawn screens (--shots), as
# gog_esp.POS.  Each action is given when both machines are idle.
import gog_esp  # noqa: E402
POS = dict(gog_esp.POS)
POS.update(setup=(970, 648), white_gog=(591, 475), black_gog=(591, 461), do_it=(405, 559),
           m1=(589, 274), m2=(181, 682), m3=(181, 478), m4=(385, 682), etc=(957, 664), undo=(993, 724),
           pass2=(965, 616), select=(965, 760), exit=(965, 680), menu_end=(65, 120))


def route(*names):
    """[(name, events)]: NAME is one click at its POS; NAME+ the same
    place again after another window took the selection (a first click
    only selects a window: TM-112 p10, the coordinator's rule)"""
    return [(n, [['mouse', 'l'] + list(POS[n.rstrip('+')])]) for n in names]


ROUTES = {
    # OPERATION.e's session, every step: DEMO (3); setup, white "GOG" (4);
    # start (5); moves, each answered by GOG on PIMOS (6.1); undo (6.2),
    # which takes back GOG's stone and the man's; [end], [yes] (6.4);
    # [exit] (7); the GOG menu's bottom left item (8)
    'game': route('demo', 'setup', 'white_gog', 'do_it', 'start', 'm1', 'm2', 'etc', 'undo',
                  'm3', 'm3+', 'm4', 'end', 'yes', 'select', 'exit', 'menu_end'),
    # 6.3: both players pass, and GOG shows who has won
    'score': route('demo', 'start', 'm1', 'm2', 'pass', 'pass2'),
    # GOG against GOG (setup allows it): no input after start
    'self': route('demo', 'setup', 'black_gog', 'white_gog', 'do_it', 'start'),
}


class PsiSide:
    """fep_bridge's PSI side (the boot program, the held front end, the
    coordinator) with GOG's classes in the package `cgs` and its files in
    >sys>user>cgs; the user pmpsi registered with the password PIMOS's
    login gives (mendels.CHECKPOINT_PASSWORD: fep.py's scripted login)."""

    def __init__(self, actions, max_steps=2_000_000_000):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        self.esp, self.report = compile_package()
        lib = K.load_six()
        for t in espc.standins() + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        # a method's cut goes back to the send (kl0.py syn 'call', PRINTED:
        # the ESP manual); GOG's [setup] and [end] rely on it
        m.cut_to_send = True
        FS.mount(m)
        M.install_fonts(m)
        # the two fonts not held, as gog_esp.install (OURS-SUBSTITUTE)
        M.substitute_font(m, 'kanji_28.font', 'kanji_16.font')
        M.substitute_font(m, 'font_13.font', 'test_11.font')
        for name in gog_esp.FONT_FILES:
            gog_esp.place_home_file(m, name, f822(archive()[name]))
        for name in gog_esp.DATA_FILES:
            gog_esp.place_home_file(m, name, joseki_text(archive()[name]), text=True)
        # the classes are in the library (INSTALL.e (1) 7 (5), `Save`), so
        # as in gog_esp's session the first start runs init_start/2
        if not hasattr(m, 'catalogue'):
            m.catalogue = {}
        for t in self.esp:
            m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        s = self.inner = FB.PsiSide.__new__(FB.PsiSide)
        s.fe_in, s.fe_out, s.m, s.prog = fi[0], fo[0], m, prog
        m.set_slot(prog, 'fe_in', s.fe_in)
        m.set_slot(prog, 'fe_out', s.fe_out)
        s.script = dict(login=[], shell=[])
        s.user, s.shell, s.user_at, s.shell_at = [], [], None, None
        s.windows, s.getl, s.exchanges = set(), False, 0
        # the demo's clocks go one second on for each batch of the user's
        # input (gog_esp.clock_model), not for PIMOS's packets
        gog_esp.clock_model(m, lambda puts: puts[0][0] is not s.fe_in)
        self.m, self.actions = m, list(actions)
        self.given, self.shots, self.dots = [], [], {}

    def shot(self, label):
        import windev
        fr = windev.device(self.m).frame
        self.dots[label] = fr.count()
        self.shots.append((label, windev.png_bytes(fr)))

    def run(self, exchange):
        import fep_bridge as FB
        s = self.inner
        last = ['link']

        def wrapped(from_psi):
            out = exchange(from_psi)
            # GOG has asked PIMOS nothing it still waits for (get_fep's
            # port), so the PSI waits for the user
            if not out and not s.user and s.exchanges and self.actions and self.started():
                self.shot(last[0])
                last[0], evs = self.actions.pop(0)
                s.user = [FB.event(j) for j in evs]
                self.given.append((s.exchanges + 1, last[0]))
                say('PSI: %s' % last[0])
            return out
        stop = s.run(wrapped)
        self.shot(last[0])
        return stop

    def started(self):
        """PIMOS has made the device cgs##cgs_fep"""
        return self.made

    made = False

    def where(self):
        return self.inner.where()


# ------------------------------------------------------------- the KL1 half
def host_files(work):
    """the archive's KL1 files and command files under WORK/home, the
    PIMOS side's file tree (fep_fs.py): make.com's >sys>user>cgs
    (HELD placement) and the user's home directory for the two .com"""
    import ifs_sweep as X
    home = os.path.join(work, 'home')
    for d in (CGS_DIR, HOME_DIR):
        os.makedirs(os.path.join(home, d), exist_ok=True)
    for n, raw in archive().items():
        if n.endswith('.kl1'):
            p = os.path.join(home, CGS_DIR, n + '.1')
        elif n in ('make.com', 'setup.com'):
            p = os.path.join(home, HOME_DIR, n + '.1')
        else:
            continue
        with open(p, 'wb') as f:
            f.write(X.jis_to_euc(raw))
    return home


class PimSide:
    """PIMOS booted on N PEs of the native emulator (demo.Demo), its FEP
    a bridge: a device made by 601 is the PSI's (fep_bridge.BridgeFep);
    the files, the windows and the timer stay fep.py's"""

    def __init__(self, n, work=WORK):
        os.environ.setdefault('M5_CACHE', os.path.expanduser('~/pim-checkpoints/slim.pkl'))
        os.environ['PE_NATIVE_THREADS'] = '1'
        os.environ.setdefault('PE_NATIVE_TMP', os.path.join(work, 'tmp'))
        os.makedirs(os.environ['PE_NATIVE_TMP'], exist_ok=True)
        # psi/fep_bridge.py before demo.py, whose directory (ref/native) it
        # puts first on the path and which has a fep_bridge.py of its own
        import fep_bridge as FB
        import demo
        import m5_boot as m5
        import pe_native
        pe_native.install()
        blob, loaded, _info = m5.slim('none')
        self.demo, self.stop_of = demo.Demo(blob, loaded, n, 1_000_000, HEAP, home=host_files(work)), demo.stop_of
        self.dev, self.FB = self.demo.dev, FB
        self.text, self.instructions, self.secs = '', 0, 0.0

    def bridge(self):
        """from now on a 601 is the PSI's.  Not from the boot: PIMOS's
        login service makes its own string I/O device by 601, which
        fep.py's scripted login answers (OBSERVED)"""
        FB, dev = self.FB, self.dev
        dev.__class__ = type('GogFep', (FB.BridgeFep,), dict(BRIDGED=(FB.fepm.CREATE_STRING_IO,)))
        dev.bridged, dev.to_psi = set(), []

    def go(self, *lines):
        text, r = self.demo.go(list(lines))
        self.text += text
        self.instructions += sum(r['d_instructions'])
        self.secs += r['secs']
        stop = self.stop_of(r)
        if not stop.startswith('nothing left'):
            raise RuntimeError('PIMOS: ' + stop)
        return text, r

    def take(self):
        out, self.dev.to_psi = self.dev.to_psi, []
        return out


def install(n=1):
    """INSTALL.e (2) 3 -> the window's text"""
    p = PimSide(n)
    p.go()
    p.go('listener')
    text, _r = p.go('take("make.com").')
    say('install: %d instructions, %.1f s' % (p.instructions, p.secs))
    return text


def exe():
    d = os.path.join(WORK, 'home', CGS_DIR)
    names = [f for f in os.listdir(d) if re.fullmatch(r'gog_y\.exe\.\d+', f)] if os.path.isdir(d) else []
    names = [f for f in names if os.path.getsize(os.path.join(d, f))]
    return os.path.join(d, max(names, key=lambda f: int(f.rsplit('.', 1)[1]))) if names else None


def live(route='game', n=4, record=None):
    """-> (result, psi, pim)"""
    if exe() is None:
        raise SystemExit('gog_kl1: no gog_y.exe in %s: run install first' % WORK)
    pim = PimSide(n)
    pim.go()
    pim.go('listener')
    pim.bridge()
    pim.go('take("setup.com").')
    psi = PsiSide(ROUTES[route])
    psi.made = True
    tape, log, moves = [], [], []

    def exchange(from_psi):
        for raw in from_psi:
            pim.dev.from_psi(raw)
        if from_psi:
            i0, s0 = pim.instructions, pim.secs
            pim.go()
            log.append((pim.instructions - i0, round(pim.secs - s0, 2)))
        to_psi = pim.take()
        for raw in to_psi:
            m = message(raw)
            if isinstance(m, tuple) and m[:1] == ('move',):
                moves.append(list(m[1:3]))
                say('GOG: %s' % (m,))
        tape.append(dict(from_psi=[r.hex() for r in from_psi], to_psi=[r.hex() for r in to_psi]))
        return to_psi
    try:
        stop = psi.run(exchange)
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except RuntimeError as e:
        stop = str(e)
        psi.shot('stop')
    result = dict(stop=stop, moves=moves, where=psi.where(), n=n, exchanges=len(tape), given=psi.given, dots=psi.dots,
                  instructions=pim.instructions, pim_seconds=round(pim.secs, 1), window=pim.text[-3000:])
    if record:
        with open(record, 'w') as f:
            json.dump(dict(route=route, n=n, exchanges=tape, result=result), f, indent=1)
            f.write('\n')
    return result, psi, pim


def info_text(psi):
    """The information window's text (its editor buffer: the moves, the
    thinking times PIMOS reports, the judgement): the longest of the
    process's information_disp_window instances (OURS)"""
    import gc
    import kl0 as K
    import knov
    m, texts = psi.m, ['']
    for w in [o for o in gc.get_objects() if isinstance(o, K.Instance)
              and o.cid == 'cgs##information_disp_window']:
        i = K.deref(m.get_slot(w, 'interpreter'))
        if isinstance(i, K.Instance):
            b, v = K.deref(m.get_slot(i, 'original_buffer')), K.Var()
            m.reset()
            for _ in m.solve_send(b, 'contents', [v, b]):
                texts.append(knov.jis_text(K.resolve(v).codes()))
                break
    return max(texts, key=len)


def message(raw):
    """The term in a string I/O packet (commu.kl1:180-, FCOMMU.ESP: 16-bit
    words, a type then its value: 0 and 1 an integer, 2 an atom, 3 a
    string, 4 a vector, 5 a list), or None for a packet with none.  For
    reading a run only: the two machines use the held encoders."""
    import struct
    import fep_bridge as FB
    strings = [x for x in FB.show(raw)[3:] if isinstance(x, bytes) and len(x) > 4]
    if len(strings) != 1:
        return None
    b = strings[0]
    w = struct.unpack('>%dH' % (len(b) // 2), b)

    def term(i):
        kind, n = w[i], w[i + 1]
        if kind in (0, 1):
            v = n * 65536 + w[i + 2]
            return (-v if kind else v), i + 3
        if kind in (2, 3):
            return FB.fepm.unjis(b[2 * i + 4:2 * (i + 2 + n)]), i + 2 + n
        out, i = [], i + 2
        for _ in range(n):
            x, i = term(i)
            out.append(x)
        return (tuple(out) if kind == 4 else out), i
    return term(0)[0]


def replay(path):
    """the PSI side alone, each packet it sends checked against the live
    run's (mendels.tape_exchange).  -> (stop, psi, exchanges left, tape)"""
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    psi = PsiSide(ROUTES[tape['route']])
    psi.made = True
    left = list(tape['exchanges'])
    stop = psi.run(M.tape_exchange(psi.inner, left, False))
    return stop, psi, left, tape


def main(argv):
    def opt(name, default=None, conv=str):
        return conv(argv[argv.index(name) + 1]) if name in argv else default
    if argv[:1] == ['compile']:
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        if '-v' in argv:
            for k in ('dropped', 'refused'):
                for x in rep[k]:
                    print(k, x)
        return 0
    if argv[:1] == ['install']:
        text = install(opt('--n', 1, int))
        print('%d modules loaded; %s' % (text.count('Loaded\n'), 'Unload Succeeded' in text))
        print('exe:', exe(), exe() and os.path.getsize(exe()))
        return 0 if exe() else 1
    if argv[:1] in (['live'], ['replay']):
        if argv[0] == 'live':
            r, psi, _pim = live(opt('--route', 'game'), opt('--n', 4, int), opt('--record'))
            for k, v in r.items():
                print('%s: %s' % (k, v))
        else:
            stop, psi, left, _t = replay(argv[1])
            print('stop: %s' % ('%s: %s' % (stop.cause, stop.detail) if stop else None))
            r = dict(where=psi.where(), left=len(left), given=psi.given, dots=psi.dots,
                     info=info_text(psi))
            print('report: ' + json.dumps(r, ensure_ascii=False))
        if '--shots' in argv:
            for i, (label, data) in enumerate(psi.shots):
                with open('%s_%d_%s.png' % (opt('--shots'), i, label), 'wb') as f:
                    f.write(data)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
