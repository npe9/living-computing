#!/usr/bin/env python3
"""kl1graph (IFS No.7, "PP", ICOT 1992): the graphical KL1 programming
environment, on PIMOS and SIMPOS together, the second application after
MENDELS (psi/mendels.py) on the same machinery.  OURS.

    python3 -I psi/kl1graph.py install PROMPT.pkl OUT.pkl [--budget N]
        README:21-24 / INSTALL:6-8 / ppuserman.tex:19-27 step 1: the
        twelve .kl1 compiled by PIMOS's own compiler on ref/pimm/pimm.py,
        from the shell's prompt (the IFS sweep's route, ifs_sweep.py
        run_row: the files served as home files, `setenv
        task:package=work` then `compile([...])` typed); the machine
        saved back at the prompt to OUT.pkl (about 1.1 GB, not in git),
        with the compiler's window in OUT.pkl.json
    python3 -I psi/kl1graph.py compile
        step 2: the eight .esp "catalogued" (espc.py compiles them as one
        unit into the package `user`, the package window.kl1:16 names);
        the dropped and refused items listed
    python3 -I psi/kl1graph.py live COMPILED.pkl [--record TAPE] [--png FILE] [--budget N]
        ppuserman.tex:29-32: the goal `pp:pp` typed to PIMOS (from
        COMPILED.pkl, the install's machine), the ESP half on the PSI
        (psi/kl0.py), linked by the FEP's string I/O as MENDELS is
        (mendels.PimSide's bridge, by import); then the manual's
        procedures as scripted clicks (PICKS below)
    python3 -I psi/kl1graph.py replay TAPE [--png FILE] [--shots DIR]
        the PSI side alone, fed PIMOS's packets from TAPE

Third-party files: the archive (docs/nonlocal/ifs/symbolic-proc/pimos/
kl1graph.tar.Z, IFS_MANIFEST.md) is read in memory only
(ifs_sweep.archive); nothing from it is written to the repository.
"""
import json
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

ARCHIVE = 'symbolic-proc/pimos/kl1graph.tar.Z'
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


# -- step 1: the KL1 half compiled by PIMOS ------------------------------------

# The package: README and ppuserman.tex name none.  PIMOS refuses a
# compile into the login's package pimos (`module registration error`,
# the IFS sweep's WORK, ifs_rows.py), so the sweep's `work` (OURS).
PACKAGE_LINE = 'setenv task:package=work'
KL1_FILES = ['exec', 'file', 'map', 'model', 'position', 'pp', 'program', 'q_map',
             'q_model', 'q_position', 'q_program', 'window']


def install_lines():
    """the lines typed at the shell (README:22 "Compile all files with
    suffix 'kl1' to KL1 code": one compile/1 of all twelve, the sweep's
    {KL1})"""
    return [PACKAGE_LINE, 'compile([%s])' % ','.join('"%s"' % n for n in KL1_FILES)]


def install(pkl, out, budget=2_000_000_000, lines=None):
    """PROMPT.pkl -> the machine after the compile, at the shell's
    prompt again, saved to OUT (longrun_ipl.save_prompt's form, so
    lockstep_shell.load and mendels.PimSide take it)"""
    import ifs_sweep as X
    import lockstep_shell as ls
    import longrun_ipl as L
    m, loaded, info, kind = ls.load(pkl)
    assert kind == 'prompt'
    m.ahead = False
    m.heap_limit = X.HEAP_LIMIT
    m.gc_paths = None
    row = X.ROWS['kl1graph']
    served = X.serve(row)
    assert sorted(n[:-4] for n in served if n.endswith('.kl1')) == KL1_FILES, served
    X.install_listing()
    log0 = len(m.fep.log)
    sink = X.Capped(budget)
    t = time.time()
    try:
        _o, _e, stop, dev = ls.play(m, loaded, kind, lines or install_lines(), sink)
    except X.Budget as e:
        stop, dev = 'BUDGET: %s' % e, m.fep
    win = ''.join(x for _d, x in dev.log[log0:])
    res = dict(stop=str(stop), instructions=sink.instructions, seconds=round(time.time() - t),
               window=win, typed=install_lines())
    say('install: %s, %d instructions, %d s' % (stop, sink.instructions, res['seconds']))
    with open(out + '.json', 'w') as f:
        json.dump(res, f, indent=1)
    if not str(stop).startswith('nothing left to run'):
        return res
    # saved as longrun_ipl.save_prompt saves (the device's file server,
    # lister and script are not pickled; mendels.PimSide gives them back)
    tr, m.tr = m.tr, None
    of, dev.open_file = dev.open_file, None
    ld, dev.list_dir = getattr(dev, 'list_dir', None), None
    dev.script = []
    extra = {k: v for k, v in list(vars(dev).items()) if callable(v) and not isinstance(v, type)}
    for k in extra:
        delattr(dev, k)
    info = dict(info, prompt=dict(instructions=tr.instructions, steps=m.steps,
                                  kl1graph_install=dict(instructions=sink.instructions)))
    with open(out, 'wb') as f:
        L._pickler(f).dump((m, loaded, info))
    say('saved %s' % out)
    return res


def compile_report(res):
    """the compiler's window -> {module: 'ok' | first error line}"""
    out, cur = {}, None
    for ln in res['window'].splitlines():
        if ln.startswith('Compile File :'):
            cur = ln.rsplit('>', 1)[1].split('.kl1')[0]
            out[cur] = None
        elif cur and ln.startswith('Compile Succeeded'):
            out[cur] = 'ok'
        elif cur and out[cur] is None and ('!ERROR!' in ln or 'Failed' in ln):
            out[cur] = ln.strip()
    return out


# -- step 2: the ESP half ("catalogued") ---------------------------------------

# The package of the ESP classes: window.kl1:16 asks PIMOS's string_io for
# `create(string#"user##pp_window_mnger", ..)`, so the PSI's
# pimos_string_io_invoker looks the class up in the package `user`
# (HELD-SOURCE); README:23 "Catalogue all files with suffix 'esp' to SIMPOS
# Librarian" names none.
ESP_PACKAGE = 'user'


def esp_sources():
    """{base name: text} of the archive's eight .esp files, in memory"""
    import ifs_sweep as X
    from espc import esplex
    out = {}
    for n, raw in sorted(X.archive(ARCHIVE).items()):
        if n.endswith('.esp'):
            out[os.path.basename(n)], _e = esplex.decode(raw)
    return out


def compile_esp():
    """The eight files compiled as one unit into ESP_PACKAGE (mendels.
    compile_package's way: nothing dropped silently).  -> (templates,
    report)"""
    import espc
    defs, dropped = [], []
    for name, text in esp_sources().items():
        d, nerr = espc.parse_text(text, name)
        for line in espc.source_refusals(d, name):
            dropped.append('%s: %s' % (name, line))
        if nerr and not any(x.startswith(name) for x in dropped):
            dropped.append('%s: %d items not parsed' % (name, nerr))
        defs += d
    ts, failed = espc.compile_classes(defs, ESP_PACKAGE)
    refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
    return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                    refused=refused)


# The SIMPOS methods kl1graph sends that no stand-in has are kl0 models,
# psi/kl1graph_simpos.py (installed by kl0.py).


# -- the run: PIMOS (the install's machine) and the PSI -------------------------

# ppuserman.tex:29-30 "To use PP, input the goal 'pp:pp' to PIMOS": typed
# at the shell's prompt, where the install left PIMOS (the package work
# still the task's)
GOAL_LINES = ['pp:pp']


def waits_in(m, *ids):
    """some waiting process's chain (mendels.waiting_chains) holds every
    code id in IDS"""
    import mendels as M
    return any(all(i in c for i in ids) for c in M.waiting_chains(m))


def system_window_waits(m):
    """the gate of a click in the system window (OURS): pp_window_mnger's
    io(1) waits in read/3's read_click_with_position (screen.esp:60-64)"""
    return waits_in(m, 'simpos##as_mouse_input', 'user##pp_window_mnger')


def system_menu_waits(m):
    """the gate of a pick in the system menu (OURS): input_process1/5's
    :read(Obj!main_menu, Code) waits (screen.esp:427-430)"""
    return waits_in(m, 'simpos##as_on_off_menu', 'user##pp_window_mnger')


def program_window_waits(m):
    """the gate of the clause typed (OURS): command_pro/7's gett/4 on the
    program window waits for a key (screen.esp:340; pmacs_window.esp
    getl/2's superior_key)"""
    return waits_in(m, 'simpos##pmacs_window', 'user##pp_window_mnger')


GATES = dict(system_window=system_window_waits, system_menu=system_menu_waits,
             program_window=program_window_waits)

# The manual's procedures as clicks (OURS input, as mendels.TOP_PICKS):
# (event, gate, what it is, the manual line).  Each is given at the next
# moment both sides are idle while its gate's read waits; a PNG of the
# screen is taken just before it.
#
# 1. ppuserman.tex:38-46 §4 "A system menu appears as the result of one
#    click of the left mouse button on the system button" (the button
#    "in the upper right hand corner", :35-36, Figure 4-1).  The button is
#    the circle screen.esp:26-28 draws at (1280-30, 25), radius 25, in the
#    system window's inside, and input_process1/5 takes a click at X >=
#    1280-30-25, Y =< 50 there (:425-426): HELD-SOURCE.  The click is at
#    the circle's centre; the inside's origin on the screen, (2, 20), is
#    the stand-in sash's (border 2 dots, label strip one test_11 line + 4,
#    OBSERVED on the first screen): device (1252, 45)
SYSTEM_BUTTON_AT = (1250 + 2, 25 + 20)
# 2. ppuserman.tex:65-67 §5 "When define clause is selected from the
#    system menu a clause window appears".  The menu (cmdmn, screen.esp
#    :460-478: items run, halt, define_clause, load, put at (1280 - its
#    width, 0)) as the stand-in lays it out (as_menu.esp: one test_11 line
#    plus 2 per item under the label strip): `define_clause` is the third
#    row, y 52-67, x 1111-1277 (OBSERVED on the menu's screen); its centre
#    (1194, 60)
DEFINE_CLAUSE_AT = (1194, 60)
# 3. ppuserman.tex:313-318 §6.1 "Textual representation input is
#    obtained by one click of the left mouse button in the textual input
#    button of the clause window" (Figure 6.1-1).  The button is the `W`
#    box ghc_clause_window create/8 draws at (475, 5), 30 x 40, in the
#    clause window's inside (screen.esp:647-648), and command_pro/7 takes
#    a click with Y 5-45 there as `write` (:330-344): HELD-SOURCE.  The
#    clause window is at (0, 0) of the system window's inside
#    (position(manipulator) is not swept here: basic_window.esp ignores it,
#    OURS), its inside at device (4, 22) (OBSERVED: the clause window's
#    border 2 dots inside the system window's inside at (2, 20)); the
#    button's centre (490, 25) is device (494, 47)
WRITE_BUTTON_AT = (490 + 4, 25 + 22)
# 4. ppuserman.tex:316-318 "the program window waits for the input of a
#    textual representation, which must end with newline".  The clause is
#    the manual's own textual representation (code2.ps, PRINTED, Figure
#    "the form" of §6, :300-303: the clause picture of Figure 5.1-2 in the
#    form with `:`), as one line, then RETURN.  Typed while the system
#    window is selected: its keys reach the program window's read
#    (pmacs_window.esp superior_key/2, OURS)
CLAUSE_TEXT = ('head(A, B, C, :, D):- guard(A, B, :)| body1(B, :, E), body2(C, :, F), '
               'body3(E, F, :, D).')
# 5. ppuserman.tex:320-321 §7 "When run is selected form the system menu a
#    queue window is appears" (Figure 7-1): the system button again (1.),
#    then `run`, the menu's first row, y 20-35 (as 2.); its centre (1194,
#    28).  Figure 7.1-1 on (the goals drawn in the queue window "by the
#    graphic editor", :354-356) is not driven: the manual gives the
#    editor's click areas by figure only (fig4a.ps, §5.3)
RUN_AT = (1194, 28)
ACTIONS = [
    (['mouse', 'l', SYSTEM_BUTTON_AT[0], SYSTEM_BUTTON_AT[1]], 'system_window', 'system_button',
     'ppuserman.tex:38-39'),
    (['mouse', 'l', DEFINE_CLAUSE_AT[0], DEFINE_CLAUSE_AT[1]], 'system_menu', 'define_clause',
     'ppuserman.tex:65-66'),
    # the system window is not the selected window after the menu (the
    # menu was, while shown), so a first click only selects it: TM-115
    # p111, the stand-in's rule (basic_window.esp left_click/3, OBSERVED:
    # the status band names basic_window/1 after it and the read still
    # waits).  So the button is clicked once to select, then once as the
    # manual says (OURS: the manual counts the clicks on a selected window)
    (['mouse', 'l', WRITE_BUTTON_AT[0], WRITE_BUTTON_AT[1]], 'system_window', 'select',
     'TM-115 p111'),
    (['mouse', 'l', WRITE_BUTTON_AT[0], WRITE_BUTTON_AT[1]], 'system_window', 'write_button',
     'ppuserman.tex:313-315'),
    (['keys', CLAUSE_TEXT], 'program_window', 'clause_typed', 'ppuserman.tex:316-318'),
    (['mouse', 'l', SYSTEM_BUTTON_AT[0], SYSTEM_BUTTON_AT[1]], 'system_window', 'system_button_2',
     'ppuserman.tex:38-39'),
    (['mouse', 'l', RUN_AT[0], RUN_AT[1]], 'system_menu', 'run', 'ppuserman.tex:320-321'),
]


class PsiSide:
    """fep_bridge's PSI side (the boot program, the held front end, the
    coordinator) with kl1graph's ESP classes in the package `user`; no
    login typed (PIMOS's checkpoint is logged in), the user pmpsi
    registered with the checkpoint's password as MENDELS registers it
    (mendels.CHECKPOINT_PASSWORD).  The boot lines are mendels.PsiSide's
    (OURS, the same steps)."""

    def __init__(self, actions=None, max_steps=50_000_000):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        self.esp, self.report = compile_esp()
        lib = K.load_six()
        for t in espc.standins() + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        FS.mount(m)
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        self.fe_in, self.fe_out = fi[0], fo[0]
        m.set_slot(prog, 'fe_in', self.fe_in)
        m.set_slot(prog, 'fe_out', self.fe_out)
        self.inner = FB.PsiSide.__new__(FB.PsiSide)
        self.inner.fe_in, self.inner.fe_out, self.inner.m, self.inner.prog = self.fe_in, self.fe_out, m, prog
        self.inner.script = dict(login=[], shell=[])
        self.inner.user, self.inner.shell = [], []
        self.inner.user_at = self.inner.shell_at = None
        self.inner.windows, self.inner.getl, self.inner.exchanges = set(), False, 0
        # an action's event, or ['keys', TEXT]: the keys of TEXT and RETURN
        # (fep_bridge.key_script), given as one batch
        self.actions = [([FB.event(e) for e in FB.key_script(j[1])] if j[0] == 'keys'
                         else [FB.event(j)], gate, what) for j, gate, what, _line in
                        (ACTIONS if actions is None else actions)]
        self.given = []         # (exchange, what) of each action given
        self.shots = []         # (label, png bytes): before each action, and the end
        self.m, self.prog = m, prog

    def shot(self, label):
        import windev
        self.shots.append((label, windev.png_bytes(windev.device(self.m).frame)))

    def run(self, exchange):
        inner, m = self.inner, self.m

        def wrapped(from_psi):
            out = exchange(from_psi)
            if not out and not inner.user and self.actions and GATES[self.actions[0][1]](m):
                ev, _gate, what = self.actions.pop(0)
                self.shot(what)
                inner.user = list(ev)
                self.given.append((inner.exchanges + 1, what))
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where()

    @property
    def exchanges(self):
        return self.inner.exchanges


def live(pkl, record=None, budget=200_000_000, actions=None):
    """PIMOS from PKL (the install's machine), `pp:pp` typed; the PSI
    side with ACTIONS.  -> (result, psi, pim)"""
    import fep_bridge as FB
    import mendels as M
    pim = M.PimSide(pkl, dict(typed=GOAL_LINES), budget=budget)
    psi = PsiSide(actions=actions)
    tape = []
    try:
        stop = psi.run(M.pim_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except Exception as e:      # the PIM/m side's stop (a FepError, the budget)
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    result = dict(stop=stop, where=psi.where(), window=pim.window()[-4000:],
                  instructions=pim.m.tr.instructions, exchanges=len(tape), given=psi.given,
                  screen=FB.screen(psi.inner))
    if record:
        with open(record, 'w') as f:
            json.dump(dict(typed=GOAL_LINES, exchanges=tape, result=result), f, indent=1)
    return result, psi, pim


def replay(path, actions=None, lenient=False):
    """the PSI side alone, fed the tape's packets from PIMOS (mendels.
    tape_exchange: each packet the PSI sends checked against the live
    run's).  -> (stop, psi, left)"""
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    psi = PsiSide(actions=actions)
    left = list(tape['exchanges'])
    stop = psi.run(M.tape_exchange(psi.inner, left, lenient))
    return stop, psi, left


def write_shots(psi, prefix):
    """each shot to PREFIX_<n>_<label>.png; -> the paths"""
    out = []
    for i, (label, data) in enumerate(psi.shots):
        p = '%s_%d_%s.png' % (prefix, i, label)
        with open(p, 'wb') as f:
            f.write(data)
        out.append(p)
    return out


def main(argv):
    if len(argv) > 2 and argv[1] in ('live', 'replay'):
        if argv[1] == 'live':
            rec = argv[argv.index('--record') + 1] if '--record' in argv else None
            budget = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 200_000_000
            result, psi, _pim = live(argv[2], rec, budget)
            for k, v in result.items():
                print('%s: %r' % (k, v))
        else:
            stop, psi, left = replay(argv[2], lenient='--lenient' in argv)
            print('stop: %s: %s' % (stop.cause, stop.detail) if stop else 'stop: none')
            print('where: %r' % (psi.where(),))
            print('exchanges left: %d; given %r' % (len(left), psi.given))
        if '--waits' in argv:
            import mendels as M
            for c in M.waiting_chains(psi.m):
                if any(isinstance(x, str) and x.startswith(ESP_PACKAGE + '##') for x in c):
                    print('waits: ' + ' < '.join(map(str, c[:12])))
        if '--shots' in argv:
            for p in write_shots(psi, argv[argv.index('--shots') + 1]):
                print('shot: ' + p)
        return 0
    if len(argv) > 1 and argv[1] == 'compile':
        ts, rep = compile_esp()
        print('classes compiled: %d; failed: %d' % (len(ts), len(rep['failed'])))
        print('items dropped by the parser: %d' % len(rep['dropped']))
        print('predicates refused: %d' % len(rep['refused']))
        if '-v' in argv:
            for r in rep['refused']:
                print('  %s %s/%d: %s (%s)' % (r[0], r[1][0], r[1][1], r[2], r[3][:100]))
        return 0
    if len(argv) > 3 and argv[1] == 'install':
        budget = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 2_000_000_000
        # --smoke: only the package line (the save path checked, OURS)
        res = install(argv[2], argv[3], budget, [PACKAGE_LINE] if '--smoke' in argv else None)
        for k, v in sorted(compile_report(res).items()):
            print('%-12s %s' % (k, v))
        print('stop: %s; %d instructions; %d s' % (res['stop'], res['instructions'], res['seconds']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
