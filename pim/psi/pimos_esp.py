#!/usr/bin/env python3
"""The PIMOS applications with one or two ESP files (docs/apps_plan.md
§3 kind (a): aligndp, alignsa, colodex, lsirout, dulcinea), each on PIMOS
and SIMPOS together, on MENDELS's machinery (psi/mendels.py).  The shared
part of their runners; each application is a small module of its own
(psi/aligndp.py ...) giving an App.  OURS.

    python3 -I psi/APP.py install PROMPT.pkl OUT.json [--budget N] [--heap N]
        the application's INSTALL: its KL1 files compiled by PIMOS's own
        compiler on ref/pimm/pimm.py from the shell's prompt and unloaded,
        as INSTALL types it; the files PIMOS wrote (the .exe) and the
        window kept in OUT.json (not in git: it quotes the held sources)
    python3 -I psi/APP.py compile [-v]
        the ESP half "catalogued" (psi/espc.py); what it drops or refuses
    python3 -I psi/APP.py live PROMPT.pkl OUT.json [--record TAPE] [--shots PREFIX]
                               [--budget N]
        the documented session: PIMOS from the prompt with the installed
        .exe served, the ESP half and PIMOS's windows on the PSI
    python3 -I psi/APP.py replay TAPE [--shots PREFIX]
        the PSI side alone, fed PIMOS's packets from TAPE

PyPy runs all of it (about 10 times CPython on the PIMOS half).

The user (OURS input).  The lines typed at PIMOS's shell, whose window is
older than the checkpoint, go to fep.py's window as in every sweep row.
A window PIMOS makes afterwards (104) is the PSI's, so what the
documentation types there is an ACTION: [gate, event, label].  The gate
['getl', TITLE] holds while the newest window PIMOS titled TITLE has a
line or character request (110, 109) not yet answered, ['sweep'] while a
window waits to be swept with the mouse (126), ['sent', CODE, N] once PIMOS
has sent the string I/O device N io(CODE, _), ['code', CLASS, ...] while a
PSI process waits inside those classes, ['and', ...]; the event is given
at the first moment both sides are idle while the gate holds, on the
coordinator's stream, as MENDELS's picks are.  A PNG of the screen is
taken before each action and at the end.
"""
import base64
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


class App:
    """One application.  archive: under docs/nonlocal/ifs; esp: a regex of
    its ESP members; package: the SIMPOS package its KL1 half names;
    serve: [(regex, PIMOS directory or path)]; install: the lines typed to
    compile and unload; session: the lines typed at the shell; actions:
    [gate, event, label]; psi_files: {PSI path: codes} besides"""

    def __init__(self, name, archive, esp, package, serve, install, session, actions,
                 psi_files=None, setup=None, heap_limit=40_000_000,
                 adapters=(), rewrite=None, served=None):
        self.name, self.archive, self.esp, self.package = name, archive, esp, package
        self.serve, self.install, self.session, self.actions = serve, install, session, actions
        self.psi_files, self.setup, self.heap_limit = psi_files, setup, heap_limit
        # [(member's regex, held text, ours)]: each held text is found once
        self.adapters = adapters
        self.served = served or {}          # {member: (held bytes, ours)}, KL1 side
        self.rewrite = rewrite              # text -> text, a macro expanded by hand

    def members(self):
        import ifs_sweep as X
        return X.archive(self.archive)

    def esp_sources(self):
        """{member: text} of the ESP files, read in memory"""
        from espc import esplex
        out = {n: esplex.decode(raw)[0] for n, raw in sorted(self.members().items())
               if re.search(self.esp, n)}
        for pat, held, ours in self.adapters:
            (n,) = [n for n in out if re.search(pat, n)]
            if out[n].count(held) != 1:
                raise ValueError('%s: the held text %r is not found once' % (n, held))
            out[n] = out[n].replace(held, ours)
        return {n: self.rewrite(t) for n, t in out.items()} if self.rewrite else out

    def compile_esp(self):
        """the ESP files compiled as one unit into the package -> (templates,
        report), nothing dropped silently (mendels.compile_package's way)"""
        import espc
        defs, dropped = [], []
        for name, text in self.esp_sources().items():
            d, nerr = espc.parse_text(text, name)
            for line in espc.source_refusals(d, name):
                dropped.append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in dropped):
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, self.package)
        refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
        return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                        refused=refused)


def swept(x0, y0, x1, y1):
    """the action that places the Listener's window: PIMOS asks for a sweep
    (126), two left clicks, its corners (the place OURS)"""
    return [['sweep'], [['mouse', 'l', x0, y0], ['mouse', 'l', x1, y1]], 'listener_place']


def typed(title, line, label, at=None):
    """LINE and RETURN typed in the PIMOS window titled TITLE, selected
    first by a left click at AT (a dot of it that shows), or already
    selected (a window PIMOS shows is)"""
    return [['getl', title], ([['mouse', 'l', *at]] if at else []) + [['keys', line]], label]


# -- PIMOS --------------------------------------------------------------------

# The cells kept back for what one goal allocates after the collection has
# been asked for and before the next goal switch, where pimm.py makes it
# (OURS, this runner's; pimm.HEAP_INSURANCE is 4,096): dulcinea's
# compiler copies a 1,001-cell string per set_string_element in one goal
# and passed the limit first (docs/ifs_apps.md §9).  The collection comes
# earlier; nothing PIMOS computes depends on when
INSURANCE = 4_000_000


# The frames wait_value's unify stack holds (OURS, this runner's):
# pimm.PASSIVE_FRAMES, 512, is VPIM's local memory's, not PIM/m's
# (pimm.py), and the compiler passes it on colodex's Sample/exAdder8.kl1
FRAMES = 1 << 16


def serve_files(app, extra=()):
    """the application's files where its INSTALL puts them, EXTRA
    ([(path, bytes)], an install's .exe) besides"""
    import ifs_sweep as X
    files = app.members()
    for pat, to in app.serve:
        for n in sorted(n for n in files if re.search(pat, n)):
            raw = files[n]
            if n in app.served:
                held, ours = app.served[n]
                if raw.count(held) != 1:
                    raise ValueError('%s: the held text is not found once' % n)
                raw = raw.replace(held, ours)
            X.serve_abs(to + os.path.basename(n) if to.endswith('>') else to, raw)
    for path, raw in extra:
        X.serve_abs(path, raw)
    X.install_listing()


def install(app, pkl, out, budget=2_000_000_000, heap=None):
    """PIMOS alone (no window or string I/O bridged), INSTALL's lines typed
    at the shell; pkl the prompt's machine, also after a collection"""
    pim, t = PimSide(app, pkl, budget=budget, heap=heap, lines=app.install, bridged=()), time.time()
    import ifs_sweep as X
    try:
        pim.run()
        stop = 'nothing left to run, %d lines not typed' % len(pim.dev.script)
    except X.Budget as e:
        stop = 'BUDGET: %s' % e
    except Exception as e:      # the model's or the FEP's refusal, kept with the window
        stop = '%s: %s' % (type(e).__name__, e)
    res = dict(app=app.name, typed=list(app.install), stop=stop, in_place=pim.m.in_place,
               instructions=pim.m.tr.instructions, seconds=round(time.time() - t),
               window=pim.window(),
               written={p: base64.b64encode(b).decode() for p, b in pim.dev.written.items()})
    with open(out, 'w') as f:
        json.dump(res, f, indent=1)
    return res


def installed_files(path):
    with open(path) as f:
        res = json.load(f)
    return [(p, base64.b64decode(b)) for p, b in res['written'].items()]


def set_element_in_place(m):
    """set_string_element on a string reached with its MRB off written in
    place (OURS, this runner's; pimm.py's set_element always copies).  M92
    p. 430, "providing the path to the vector is single", the rule pimm.py's
    set_vector_element follows.  pimm.py's new strings carry the MRB, so the
    first write copies, and its copy, which nothing else holds, is answered
    with the MRB off.  Without it an unload, which writes an object file's
    string element by element, copies the string for each: 15 minutes in one
    goal, not ended, for colodex's 152 modules.  m.in_place counts the
    writes in place.  OBSERVED 2026-12-26: lsirout's install with it (142,430
    writes in place) and without gives the same object file, window and
    instruction count (227,168,907)"""
    import pimm
    copied, m.in_place = m.set_element, 0

    def set_element(s, i, e):
        size, n = m.string_length(s)
        if s[0] & 1 or not 0 <= i < n:
            t = copied(s, i, e)
            return (t[0] & ~1, t[1])
        per = 32 // size
        a, sh, mask = s[1] + 1 + i // per, size * (per - 1 - i % per), (1 << size) - 1
        m.mem[a] = (pimm.INT, m.mem[a][1] & ~(mask << sh) & 0xffffffff | (e & mask) << sh)
        m.in_place += 1
        return s
    m.set_element = set_element


def install_paths(dev):
    """The paths PIMOS asks its FEP for, made this runner's (OURS): this
    FEP's own node name taken off (`PSI::>sys>user>dulcinea>rosi>Compile`,
    the Listener after a cd: the name is the FEP's answer to 221), `..`
    resolved (`..>save>metalib`), and a file PIMOS wrote in this run served
    when it is read again (load after unload)"""
    import fep as fepm
    import ifs_sweep as X
    node, opened, listed, asked = fepm.jis('PSI::'), dev.open_file, dev.list_dir, dev.request

    def plain(path):
        path = path[len(node):] if path.startswith(node) else path
        return fepm.jis(X.resolve_parent(fepm.unjis(path))) if fepm.jis('>..') in path else path

    def open_file(path):
        path = plain(path)
        name = fepm.unjis(path)
        if dev.written.get(name):
            X.serve_abs(name, dev.written[name])
        return opened(path)

    def request(d, msg):
        if msg[0] == X.WRITE_OPEN and len(msg) == 5 and isinstance(msg[4], bytes):
            msg = list(msg[:4]) + [plain(msg[4])]
        return asked(d, msg)
    dev.open_file, dev.list_dir, dev.request = open_file, lambda p: listed(plain(p)), request


class PimSide:
    """mendels.PimSide's machine with the application's files on fep.py's
    side (as the sweep serves them) and its string I/O (601) and windows
    (104) the PSI's"""

    def __init__(self, app, pkl, extra=(), budget=200_000_000, heap=None, lines=None,
                 bridged=None):
        import fep_bridge as FB
        import ifs_sweep as X
        import lockstep_shell as ls
        import longrun_ipl as L
        import mendels as M
        import pimm
        pimm.HEAP_INSURANCE = INSURANCE
        m, _loaded, _i, kind = ls.load(pkl)
        assert kind == 'prompt'
        m.ahead, m.heap_limit, m.gc_paths = False, heap or app.heap_limit, None
        m.PASSIVE_FRAMES = FRAMES
        set_element_in_place(m)
        serve_files(app, extra)
        dev = m.fep
        dev.__class__ = type('AppFep', (FB.BridgeFep,), {} if bridged is None
                             else dict(BRIDGED=bridged))
        dev.bridged, dev.to_psi = set(), []
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        X.install_write_files(dev)
        install_paths(dev)
        dev.script = [('getl', ln) for ln in (lines or app.session)]
        m.tr = X.Capped(budget)
        self.m, self.dev, self.log0 = m, dev, len(dev.log)
        self._window = M.PimSide.window

    # PIMOS runs on while the PSI draws (OURS): the packets for the PSI are
    # given it after at most SLICE instructions, not only when PIMOS has
    # nothing left to run (alignsa computes for hours between two waits),
    # and the device is asked for its answers every POLL instructions, both
    # at the next goal switch
    SLICE, POLL = 1_000_000, 100_000
    said, ages = 0, (0, {})
    attention = None        # the device whose CTRL-C PIMOS was sent

    def oldest_first(self):
        """The ready queue in the order its goals were first found waiting
        (OURS): on PIM/m PIMOS's own goals run at a higher priority than a
        user's; this model drops priorities, and its queue is a stack, so a
        program that never waits keeps PIMOS's FEP receiver from running,
        and with it CTRL-C (OBSERVED, alignsa: no RECEIVE outstanding for
        200M instructions).  KL1 promises no order.  Only from an attention on
        (the abort that the Listener's question leads to waits for its turn
        in the same way)"""
        import pimm
        m, queue = self.m, []
        g = m.rq
        while g:
            queue.append(g)
            g = m.mem[g + pimm.G_LINK][1]
        if getattr(m, 'gc_count', 0) != self.ages[0]:       # the records have moved
            self.ages = (getattr(m, 'gc_count', 0), {})
        old, now = self.ages[1], len(self.ages[1])
        age = {g: old.get(g, now + i) for i, g in enumerate(reversed(queue))}
        queue.sort(key=age.get)
        self.ages = (self.ages[0], {g: i for i, g in enumerate(queue)})
        for g, nxt in zip(queue, queue[1:] + [0]):
            m.mem[g + pimm.G_LINK] = (pimm.INT, nxt)
        m.rq = queue[0] if queue else 0

    def run(self):
        """mendels.PimSide.run, sliced"""
        import pimm
        m, dev, tr = self.m, self.dev, self.m.tr
        skips, start, polled = 0, tr.instructions, tr.instructions
        while True:
            while m.goal_switch(1 << 60):
                n = tr.instructions
                if n - polled < (self.POLL if not self.attention else self.POLL // 10):
                    continue
                polled = n
                m.shoen = 0             # what is bound between goals is the root's
                m.scsi_poll()
                if self.attention:
                    self.oldest_first()
                if n - self.said > 100_000_000:
                    self.said = n
                    say('pim: %d instructions, %d cells' % (n, len(m.mem)))
                if n - start >= self.SLICE and dev.to_psi:
                    out, dev.to_psi = dev.to_psi, []
                    return out
            m.shoen = 0
            if m.scsi_poll():
                skips = 0
                continue
            if m.alarm_var is not None:
                skips += 1
                if skips > 100:
                    raise pimm.Unimplemented('100 alarms in a row with nothing else to do')
                m.alarm_skip()
                continue
            skips = 0
            if dev.to_psi or not dev.idle():
                break
            say('pim: a typed line at %d instructions' % m.tr.instructions)
        out, dev.to_psi = dev.to_psi, []
        return out

    def window(self):
        return self._window(self)


# -- the PSI ------------------------------------------------------------------

# standard_io_window as a superior, and its colour pairs, kept as basic_window.esp keeps them
# (:424): dna3d.esp and dna1c.esp set them on a window that inherits
# as_superior and standard_io_window, and its inferiors take them
# (color_pairs_list(superior)).  Added to this package's copy of the
# stand-in only (OURS), before its first `local`
SIO_PAIRS = r"""
attribute color_pairs := [];
% INTERPOLATED (selector PRINTED TM-785 p31; body as basic_window.esp's, OURS)
% LABEL: INFERENCE (PSI-II colour, window.md section 3.7)
:set_color_pair(W, N, P) :- melt(W!color_pairs, Ps), other_pairs(Ps, N, Qs),
        freeze([[N, P] | Qs], F), W!color_pairs := F;
% what basic_window.esp's inferiors ask of their superior (its methods of
% these names), for a shown top window
% INTERPOLATED (selectors and bodies OURS)
% LABEL: OURS
:get_inside_dots(W, Iw, Ih) :- P = W!pane, P \== 0, Iw = P!iw, Ih = P!ih;
:inside_rectangle(W, X, Y, Iw, Ih) :- P = W!pane, P \== 0,
        X = P!left, Y = P!top, Iw = P!iw, Ih = P!ih;
:clip_inside(W, X0, Y0, X1, Y1) :- P = W!pane, P \== 0,
        X0 = P!left, Y0 = P!top, X1 = X0 + P!iw, Y1 = Y0 + P!ih;

local

% a size in dots and no position: at (0, 0) (INFERENCE: the 548-dot window
% of dna3d.esp and the 228-dot one of dna1c.esp end just above the windows
% their KL1 halves place at y = 550 and y = 230); the shared stand-in
% centres it on the mouse
placed(Os, Os) :- unbound(Os), !;
placed(Os, Os) :- has_position(Os), !;
placed(Os, [{position, 0, 0} | Os]) :- dots_size(Os), !;
placed(Os, Os);
has_position([{position, _, _} | _]) :- !;
has_position([_ | Os]) :- has_position(Os);
dots_size([{size, W, H} | _]) :- integer(W), integer(H), !;
dots_size([_ | Os]) :- dots_size(Os);

other_pairs([], _, []) :- !;
other_pairs([[N, _] | R], N, R) :- !;
other_pairs([X | R], N, [X | S]) :- other_pairs(R, N, S);
"""


# binary_file as GRAPHIC.esp get_termX/2 uses it: `:open(#binary_file,File,
# Path), :size(File,Size), :new_buffer(File,Size/2,16), :read(File),
# :get_data(File,Data), :close(File)`.  The shared stand-in names open/3 as
# not stood in; here (this package's copy only)
FILE_CLASS = """
% LABEL: INTERPOLATED (selector USAGE GRAPHIC.esp, cal-esp init.esp; body OURS)
:open(_, File, Path) :- :retrieve(#directory, File, Path);

instance
"""
FILE_INSTANCE = """
attribute read_words := 0;
% LABEL: INTERPOLATED (selectors USAGE GRAPHIC.esp; bodies OURS: the file's
% contents are 16-bit words already, read whole)
:new_buffer(File, N, 16) :- File!read_words := N;
:read(File);
:get_data(File, S) :- string(File!contents, N, _), N == File!read_words, S = File!contents;

end.
"""


# standard_choice_window as GRAPHIC.esp make_path_menu/1 and get_file_path/4
# use it: the option title(T), show/1 and beep/1 (this package's copy only)
CHOICE_TITLED = ("        font_option(Options, W);\n\ninstance\n",
                 "        font_option(Options, W), title_given(Options, W);\n\ninstance\n")
CHOICE_INSTANCE = """
% LABEL: INTERPOLATED (selectors USAGE GRAPHIC.esp; as activate/1, OURS)
:show(W) :- :activate(W);
% LABEL: INTERPOLATED (selector USAGE; no sound, OURS)
:beep(_);

local

title_given([{title, T} | _], W) :- !, W!title := T;
title_given([_ | Os], W) :- !, title_given(Os, W);
title_given(_, _);
"""


# standard_io_buffer as GRAPHIC.esp set_info_title/1 uses it: putf/3,
# size/2, then `:getb(Buff,Title,Lng)` of the whole text
BUFFER_INSTANCE = """
% LABEL: INTERPOLATED (selector USAGE GRAPHIC.esp, the arguments
% standard_io_window's putb/3; body OURS: the first N characters taken)
:getb(B, S, N) :- T = B!text, string(T, L, _), N =< L,
        copy_string_elements(S, 0, N, T, 0), substring(T, N, L - N, R), B!text := R;
% LABEL: INTERPOLATED (selectors USAGE dul_if.esp :io/4, 65535 for each; no
% limit is applied when a term is written here, OURS)
:set_max_depth(_, _);
:set_max_length(_, _);

end.
"""


# mouse#mm, the middle button pressed twice (INSTALL 2(4) 4): GRAPHIC.esp
# command_loop/3 `Obj!cmd==mouse#mm`): given to the selected window as the
# coordinator gives mouse#ll, else the window is selected
MIDDLE_TWICE = ("""click(_, _, _, _);
""", """click(Class, mm, X, Y) :- Class!menu_pane == 0, Class!dialogue == [], !,
        melt(Class!windows, Windows), under_mouse(Windows, X, Y, W), !,
        middle_twice(Class, W, X, Y);
click(_, _, _, _);

middle_twice(Class, W, X, Y) :- S = Class!selected, S == W, !,
        :inside_rectangle(W, AX, AY, _, _),
        :delivered(W, 'mouse#mm', 'mouse#mm', X - AX, Y - AY);
middle_twice(Class, W, _, _) :- :select_window(Class, W);
""")

# A process's windows leave the screen when it ends.  PRINTED: aligndp's
# DEMO 3), "END> q [RETURN] then, disappear DEMO windows"; those are
# PIMOS's two windows, which the held pimfep does not take down when PIMOS
# closes them, and the ESP half's own, which no held code kills
# (psi/readme/mendels_drives.md "The closed PIMOS windows").  INFERENCE:
# one rule for all three, SIMPOS's end of a process; the shared stand-ins
# keep the windows (an owner question).  PsiSide.run puts the event
PROCESS_ENDED = ("""handle(Class, {move, X, Y}) :- !,
""", """handle(Class, process_ended) :- !,
        melt(Class!owners, Owners), gone_with_it(Owners);
handle(Class, {move, X, Y}) :- !,
""")
PROCESS_ENDED_LOCAL = ("""click(_, _, _, _);
""", """click(_, _, _, _);

gone_with_it([]) :- !;
gone_with_it([[W, P] | R]) :- P!status == nil, !, :deactivate(W), gone_with_it(R);
gone_with_it([_ | R]) :- gone_with_it(R);
""")


# pmacs_window as dul_if.esp uses it (this package's copy only)
PMACS_INSTANCE = '''
% LABEL: INTERPOLATED (selectors USAGE dul_if.esp create_windows/3, 65535
% for each; no limit is applied when a term is written here, OURS)
:set_max_depth(_, _);
:set_max_length(_, _);
'''


# getc/2 gives RETURN as key#lf, the code a Pmacs buffer's line ends with
# (INFERENCE: co-LODEX's demo.esp next/3 reads its answer by `:getc(W_main,
# C), :getc(W_main, CR), CR == key#lf`; read/2 gives key#cr, do/6)
GETC_LINE = (''':getc(Window, C) :- :refresh(Window), key_code(Window, C);
''', ''':getc(Window, C) :- :refresh(Window), key_code(Window, X), line_end(X, C);
''')
GETC_LOCAL = '''
line_end(13, 10) :- !;
line_end(C, C);
'''


def patched(name, swaps=(), end=None):
    """the shared stand-in NAME with each (held, new) of SWAPS replaced once
    and its final `end.` replaced by END"""
    with open(os.path.join(HERE, 'standin', name), encoding='utf-8') as fh:
        text = fh.read()
    for held, new in swaps:
        if text.count(held) < 1:
            raise ValueError('pimos_esp: %s is not as it was: %r' % (name, held))
        text = text.replace(held, new, 1)
    if end:
        text = text.rsplit('\nend.', 1)[0] + end
    return name, text


def local_standins():
    """psi/pimos_esp_standin/ and the copy of standard_io_window above,
    compiled into `simpos` in place of the shared ones of their names"""
    import espc
    d, texts = os.path.join(HERE, 'pimos_esp_standin'), []
    for f in sorted(os.listdir(d)):
        if f.endswith('.esp'):
            with open(os.path.join(d, f)) as fh:
                texts.append((f, fh.read()))
    held = "        to_slot(Options, OptionsF), W!options := OptionsF,\n"
    texts += [
        patched('standard_io_window.esp', [
            (held, "        placed(Options, Options1),\n"
             + held.replace('to_slot(Options,', 'to_slot(Options1,')),
            ('\nlocal\n', '\n' + SIO_PAIRS)]),
        patched('coordinator.esp', [MIDDLE_TWICE, PROCESS_ENDED, PROCESS_ENDED_LOCAL]),
        patched('pmacs_window.esp', [('\ninstance\n', '\ninstance\n' + PMACS_INSTANCE),
                                     GETC_LINE, ('\nlocal\n', '\nlocal\n' + GETC_LOCAL)]),
        patched('standard_io_buffer.esp', (), BUFFER_INSTANCE),
        patched('binary_file.esp', [('\ninstance\n', FILE_CLASS)], FILE_INSTANCE),
        patched('standard_choice_window.esp', [
            CHOICE_TITLED, ('\nlocal\n', '\n' + CHOICE_INSTANCE)])]
    out = []
    for f, text in texts:
        ts, failed = espc.compile_text(text, 'simpos')
        refused = [r for t in ts for r in t.refusals]
        if failed or (refused and f != 'standard_io_window.esp'):
            raise ValueError('pimos_esp: %s: %r %r' % (f, failed, refused))
        for t in ts:
            t.standin = True
            out.append(t)
    return out


def live_exchange(pim, tape):
    """mendels.pim_exchange, PIMOS told of an attention (a packet of status
    3, fep#control_c)"""
    import fep_bridge as FB
    import mendels as M
    inner = M.pim_exchange(pim, tape)

    def exchange(from_psi):
        for raw in from_psi:
            p = FB.show(raw)
            if p[2:] == [3]:
                pim.attention = p[0]
        return inner(from_psi)
    return exchange


class Windows:
    """What the packets say of PIMOS's windows: each device's newest title
    and whether a read is outstanding (OURS bookkeeping, for the gates)"""

    READS = (109, 110)

    def __init__(self):
        self.title, self.reads, self.order, self.sweeps = {}, {}, [], 0
        self.sent = {}          # string I/O packets by their io code

    def to_psi(self, p):
        import fep_bridge as FB
        dev, cmd = p[0], p[2]
        if cmd == 620:
            self.sent[p[3]] = self.sent.get(p[3], 0) + 1
        if cmd == FB.fepm.CREATE_WINDOW:
            self.order.append(dev)
        if dev in self.order:
            if cmd == 130 and isinstance(p[-1], bytes):
                self.title[dev] = FB.fepm.unjis(p[-1])
            if cmd == 126:              # reshape_by_mouse: the user sweeps the window
                self.sweeps += 1
            if cmd in self.READS:
                self.reads[dev] = self.reads.get(dev, 0) + 1

    def waiting(self, title):
        devs = [d for d in self.order if title in self.title.get(d, '')]
        return bool(devs) and self.reads.get(devs[-1], 0) > 0


class PsiSide:
    """fep_bridge's PSI side with the application's ESP classes in their
    package; the boot as mendels.PsiSide's (no login typed)"""

    def __init__(self, app, actions=None, max_steps=2_000_000_000):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import pimos_esp_simpos as CD
        import simpos_fs as FS
        self.app = app
        ts, failed = espc.compile_text(FB.BOOT, 'simpos')
        assert not failed
        self.esp, self.report = app.compile_esp()
        lib = K.load_six()
        mine = local_standins()
        ids = {t.id for t in mine}
        for t in [t for t in espc.standins() if t.id not in ids] + mine + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        m.models = dict(m.models)
        CD.install(m.models, K)
        files = app.psi_files() if app.psi_files else []
        saved = FS.EMPTY_DIRS
        need = []
        for path, _c in files:
            parts = path.strip('>').split('>')[:-1]
            need += ['>' + '>'.join(parts[:k]) for k in range(3, len(parts) + 1)]
        FS.EMPTY_DIRS = list(saved) + sorted(set(need))
        try:
            FS.mount(m)
        finally:
            FS.EMPTY_DIRS = saved
        M.install_fonts(m)
        M.install_row_files(m, files)
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        m.set_slot(prog, 'fe_in', fi[0])
        m.set_slot(prog, 'fe_out', fo[0])
        inner = self.inner = FB.PsiSide.__new__(FB.PsiSide)
        inner.fe_in, inner.fe_out, inner.m, inner.prog = fi[0], fo[0], m, prog
        inner.script, inner.user, inner.shell = dict(login=[], shell=[]), [], []
        inner.user_at = inner.shell_at = None
        inner.windows, inner.getl, inner.exchanges = set(), False, 0
        self.actions = [list(a) for a in (app.actions if actions is None else actions)]
        self.given, self.shots, self.pim, self.held, self.late = [], [], Windows(), [], []
        self.m, self.prog = m, prog
        if app.setup:
            app.setup(self)

    def gate(self, g):
        if g[0] == 'getl':
            return self.pim.waiting(g[1])
        if g[0] == 'sent':
            return self.pim.sent.get(g[1], 0) >= g[2]
        if g[0] == 'sweep':
            return self.pim.sweeps > 0
        if g[0] == 'code':           # a process waits inside these classes
            import mendels as M
            return any(all(i in c for i in g[1:]) for c in M.waiting_chains(self.m))
        if g[0] == 'and':
            return all(self.gate(x) for x in g[1:])
        raise ValueError(g)

    def events(self, js):
        import fep_bridge as FB
        out = []
        for j in js:
            out += FB.key_script(j[1]) if j[0] == 'keys' else [j]
        return [FB.event(j) for j in out]

    def frame_png(self):
        import pimos_esp_simpos as CD
        return CD.png_bytes(self.m)

    def shot(self, label):
        self.shots.append((label, self.frame_png()))

    def ended(self):
        """whether a window on the screen is one of a process that has ended
        (its status nil; PROCESS_ENDED above)"""
        import kl0 as K
        m = self.m
        t = m.get_slot(K.ClassRef('simpos##coordinator'), 'owners')
        t = K.deref(getattr(t, 'term', t))
        while isinstance(t, K.Cons):
            p = K.deref(K.deref(K.deref(K.deref(t.args[0]).args[1])).args[0])
            if getattr(K.deref(m.get_slot(p, 'status')), 'name', None) == 'nil':
                return True
            t = K.deref(t.args[1])
        return False

    def run(self, exchange):
        import fep_bridge as FB
        inner = self.inner

        def wrapped(from_psi):
            for raw in from_psi:
                p = FB.show(raw)
                if self.pim.reads.get(p[0]):
                    self.pim.reads[p[0]] -= 1 if len(p) > 3 else 0
            if self.held:
                # the packets held back while the user acted, given to the
                # PSI now; what the PSI sent goes with the next exchange
                out, self.held = self.held, []
                self.late += from_psi
                return out
            late, self.late = self.late, []
            out = exchange(late + from_psi)
            for raw in out:
                self.pim.to_psi(FB.show(raw))
            now = self.actions and self.actions[0][0][0] == 'sent'
            if (now or not out) and not inner.user and self.actions \
                    and self.gate(self.actions[0][0]):
                # ['sent', ...]: the user does not wait for PIMOS to be idle;
                # its packets are held for the next exchange
                self.held, out = out, []
                _g, js, label = self.actions.pop(0)
                self.shot(label)
                self.pim.sweeps = 0
                inner.user = self.events(js)
                self.given.append([inner.exchanges + 1, label])
            elif not out and not inner.user and self.ended():
                import kl0 as K
                inner.user = [K.Atom('process_ended')]
            return out
        stop = inner.run(wrapped)
        self.shot('stop')
        return stop

    def where(self):
        return self.inner.where()


def esp_file_codes(app, member):
    """a held text member as the PSI's 16-bit JIS words (mendels.row_files'
    codes)"""
    import ifs_sweep as X
    import longrun_ipl as L
    import simpos_fs as FS
    return FS.codes_of(L.home_bytes(X.jis_to_euc(app.members()[member])))


def live(app, pkl, installed, record=None, budget=2_000_000_000, actions=None, heap=None):
    import mendels as M
    psi = PsiSide(app, actions)
    pim = PimSide(app, pkl, installed_files(installed), budget, heap)
    tape = []
    try:
        stop = psi.run(live_exchange(pim, tape))
        stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
    except Exception as e:      # the PIM/m side's stop (a FepError, the budget)
        stop = '%s: %s' % (type(e).__name__, e)
        psi.shot('stop')
    result = dict(stop=stop, where=str(psi.where()), window=pim.window()[-4000:],
                  instructions=pim.m.tr.instructions, exchanges=len(tape), given=psi.given,
                  left=[a[2] for a in psi.actions],
                  written={p: b.hex() for p, b in pim.dev.written.items()})
    if record:
        with open(record, 'w') as f:
            json.dump(dict(app=app.name, typed=list(app.session), exchanges=tape,
                           result=result), f, indent=1)
    return result, psi, pim


def replay(app, path, actions=None, lenient=False):
    import mendels as M
    with open(path) as f:
        tape = json.load(f)
    psi = PsiSide(app, actions)
    left = list(tape['exchanges'])
    stop = psi.run(M.tape_exchange(psi.inner, left, lenient))
    return stop, psi, left


def write_shots(psi, prefix):
    out = []
    for i, (label, data) in enumerate(psi.shots):
        p = '%s_%d_%s.png' % (prefix, i, label)
        with open(p, 'wb') as f:
            f.write(data)
        out.append(p)
    return out


def main(app, argv, doc):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    budget, heap = int(opt('--budget', 2_000_000_000)), opt('--heap')
    heap = int(heap) if heap else None
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd == 'install' and len(argv) > 3:
        res = install(app, argv[2], argv[3], budget, heap)
        print('stop: %s; %d instructions; %d s' % (res['stop'], res['instructions'], res['seconds']))
        print('written: %s' % {p: len(b) * 3 // 4 for p, b in res['written'].items()})
        return 0
    if cmd == 'compile':
        ts, rep = app.compile_esp()
        print('classes compiled: %d; failed: %r' % (len(ts), rep['failed']))
        print('items dropped by the parser: %d' % len(rep['dropped']))
        for d in rep['dropped']:
            print('  ' + d[:200])
        print('predicates refused: %d' % len(rep['refused']))
        if '-v' in argv:
            for r in rep['refused']:
                print('  %s %s/%d: %s (%s)' % (r[0], r[1][0], r[1][1], r[2], r[3][:100]))
        return 0
    if cmd in ('live', 'replay') and len(argv) > 2:
        if cmd == 'live':
            result, psi, _pim = live(app, argv[2], argv[3], opt('--record'), budget, heap=heap)
            for k, v in result.items():
                print('%s: %s' % (k, repr(v)[:4500]))
        else:
            stop, psi, left = replay(app, argv[2], lenient='--lenient' in argv)
            print('stop: %s' % ('%s: %s' % (stop.cause, stop.detail) if stop else None))
            print('where: %r' % (psi.where(),))
            print('exchanges left: %d; given %r' % (len(left), psi.given))
        if '--shots' in argv:
            for p in write_shots(psi, opt('--shots')):
                print('shot: ' + p)
        return 0
    print(doc)
    return 2
