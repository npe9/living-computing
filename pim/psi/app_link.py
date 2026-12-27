#!/usr/bin/env python3
"""The harness shared by the PIMOS applications with an ESP front end of
their own (docs/apps_plan.md section 3 item 3, kind (b)): the KL1 half on
PIMOS (the native emulator, psi/native_pim.py), the ESP half compiled by
psi/espc.py on psi/kl0.py, linked by the FEP's string I/O (601/620) as
psi/mendels.py and psi/kl1graph.py link theirs.  OURS.

An application is a module with one App (psi/argus_v.py is the first).
Every one takes the same commands (App.main):

    python3 psi/<app>.py compile [-v]           the ESP half's report
    python3 psi/<app>.py live SNAP [--record TAPE] [--shots PREFIX]
    python3 psi/<app>.py replay TAPE [--shots PREFIX] [--lenient] [--seen]
            [--write-screens]       App.screens written to docs/simpos/screens

SNAP is ref/native/export_image.py's snapshot of PROMPT.pkl (native_pim).
A live run types the documented lines in PIMOS and on the PSI, in the
order of App.actions; a replay runs the PSI side alone against the
recorded packets, each packet the PSI sends compared.

An action whose event is ['busy', N, EVENT] is given after N exchanges
since the action before it, also while PIMOS and the PSI go on sending each
other packets (seqanal's search never waits); its gate is not used.

An action is (event, gate, label, citation).  It is given at the first
moment neither side has anything to do and its GATE holds: a function of
the PsiSide, or None for "at once".  EVENT:
  ['pimos', LINE, ...]    lines typed in the PIMOS window that asks for one
  ['listener', LINE, ...] the same, in the newest window whose text ends at a
                          Listener's prompt, `[N] ` (the user's click on that
                          window: fep.py Fep.focus)
  ['prompt', REGEX, LINE, ...]  the same, in the newest window whose text ends
                          at REGEX (an application's own prompt)
  ['keys', TEXT]          TEXT and RETURN typed on the PSI
  ['raw', TEXT]           TEXT alone typed on the PSI
  ['mouse', B, X, Y], ['select', LABEL], ['move', X, Y]   fep_bridge.event
  ['click', B, X, Y]      the button B at (X, Y) of the window there, after a
                          left click that selects it when another window is
                          the selected one (TM-115 p111: the first click on a
                          window only selects it)
  ['type', X, Y, TEXT]    TEXT and RETURN typed in the window at (X, Y),
                          selected first in the same way
  ['batch', EVENT, ...]   several of these at one moment
  ['check']               nothing: a gate that must come true (a wait)
An action whose gate never holds ends the run, and result['left'] names it:
a drive that did not reach its end is never silent."""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SCREENS = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')
T0 = time.time()


def say(text):
    if os.environ.get('APP_LINK_VERBOSE'):
        print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


def listener_window(dev, log0, prompt=r'\[\d+\]\s*$'):
    """the newest PIMOS window whose text ends at a Listener's prompt (or
    at PROMPT, a regex)"""
    text = {}
    for d, t in dev.log[log0:]:
        text[d] = text.get(d, '') + t
    at = [d for d in sorted(text) if re.search(prompt, text[d])]
    if not at:
        raise ValueError('no window waits at %s: %r' % (prompt, {d: t[-40:] for d, t in text.items()}))
    return at[-1]


# the system menu opened and its first item, `debugger`, chosen
# (fep_bridge.MENU_AT; test_boot_route.py DEBUGGER_ITEM_AT): the SIMPOS
# debugger every one of these INSTALLs types its first goal in
DEBUGGER = ['batch', ['mouse', 'rr', 640, 560], ['mouse', 'l', 700, 589]]


# -- gates ----------------------------------------------------------------------

def waits_in(*ids):
    """some waiting process's chain of calls holds every code id of IDS"""
    def gate(psi):
        import mendels as M
        return any(all(i in c for i in ids) for c in M.waiting_chains(psi.m))
    return gate


def pimos_shows(text, after=0):
    """TEXT is in PIMOS's windows (beyond the first AFTER characters)"""
    return lambda psi: text in psi.pimos_window()[after:]


def pimos_sent(code, text):
    """PIMOS has sent a string I/O device io(CODE, TEXT)"""
    return lambda psi: (code, text) in psi.sent


def both(*gates):
    return lambda psi: all(g(psi) for g in gates)


def place_file(m, path, data, codes=None):
    """a file of bytes DATA (a binary file) or of 16-bit codes CODES (a
    text file) in the PSI's tree at PATH, its directories made (OURS
    placement, as kanji_font.install and mendels.install_row_files)"""
    import kl0 as K
    import kanji_font as KF
    import simpos_fs as FS
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    parts = path.strip('>').split('>')
    for i, part in enumerate(parts[:-1]):
        have = dict(KF._entries(m, d))
        if part not in have:
            raise ValueError('%s: no directory %s (App.psi_dirs)' % (path, '>'.join(parts[:i + 1])))
        d = have[part]
    name = parts[-1]
    f = K.make_instance(m, 'simpos##binary_file')
    FS.PLACED[path] = data
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))
    return f


def install_italic(m):
    """font:italic.font, which SIMPOS had and no archive holds (argus_v
    names it): the held test_11.font slanted, each row moved right by a
    quarter of its height above the baseline's row, in the same 11 x 14
    cell, a dot that would leave the cell kept in its last column.  OURS
    (agent_rules "Fonts": a held font's glyphs, transformed)"""
    import font_files
    import simpos_fs as FS
    font = font_files.decode_f822(FS.raw_of(FS.FONT + '>test_11.font'))
    for g in font.glyphs.values():
        for r in range(g.h):
            by = (g.h - 1 - r) // 4 - 1
            row, out = g.rows[r], 0
            for x in range(g.w):
                if row >> (g.w - 1 - x) & 1:
                    out |= 1 << (g.w - 1 - min(max(x + by, 0), g.w - 1))
            g.rows[r] = out
    place_file(m, FS.FONT + '>italic.font', font_files.encode_f822(font))


# -- the seed fill's search, on the host --

SEEDS = """        dot_at(Pane, Rows, X, Y, V),
        found_region(Pane, Rows, Spans, V, X, Y),
"""
REGION = """        :paint_region(#bitmap_display, Pane!left, Pane!top, Pane!iw, H, X, Y, Spans),
"""

# the same for text (DESQ, 2026-12-27: its trace writes some 10^6 characters
# in pieces): window_pane.esp's put_list/2 and editor_text_buffer.esp's
# loops over a piece's codes, each asked of the host in one send
PUT_LIST = """put_list(_, []);
put_list(Pane, [C | Cs]) :- put_char(Pane, C), put_list(Pane, Cs);
"""
PUT_CELLS = """put_list(Pane, Cs) :-
        text_op(Pane, Op), blank_op(Pane, Blank),
        :put_cells(#bitmap_display, Pane, Cs, Op, Blank);
"""
BUFFER_LOOPS = [
    ("""codes(_, I, N, []) :- I >= N, !;
codes(S, I, N, [C | Cs]) :- string_element(S, I, C), codes(S, I + 1, N, Cs);
""", 'codes(S, I, N, Cs) :- :codes_of(#bitmap_display, S, I, N, Cs);\n'),
    ("""put_codes([], _, I, I) :- !;
put_codes([C | Cs], S, I, I2) :-
        set_string_element(S, I, C), value(I + 1, I1), put_codes(Cs, S, I1, I2);
""", 'put_codes(Cs, S, I, I2) :- :codes_in(#bitmap_display, Cs, S, I, I2);\n'),
    ("""lines([], N, N) :- !;
lines([10 | R], N0, N) :- !, lines(R, N0 + 1, N);
lines([_ | R], N0, N) :- lines(R, N0, N);
""", 'lines(Cs, N0, N) :- :lines_in(#bitmap_display, Cs, N0, N);\n'),
    ("""copied(_, _, _, _, 0) :- !;
copied(S, F, S2, T, K) :-
        string_element(S, F, C), set_string_element(S2, T, C),
        value(F + 1, F1), value(T + 1, T1), value(K - 1, K1),
        copied(S, F1, S2, T1, K1);
""", 'copied(S, F, S2, T, K) :- :codes_moved(#bitmap_display, S, F, S2, T, K);\n')]


def standin_edited(name, edits):
    """the stand-in NAME compiled with EDITS [(old, new)], each found once"""
    import espc
    with open(os.path.join(espc.STANDIN, name + '.esp'), 'rb') as f:
        text, _e = espc.esplex.decode(f.read())
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError('app_link: %s.esp has changed: %.60r' % (name, old))
        text = text.replace(old, new)
    (t,), failed = espc.compile_text(text, 'simpos')
    assert not failed and not t.refusals, (failed, t.refusals)
    t.standin = True
    return t


def fast_text():
    """the models of PUT_CELLS and BUFFER_LOOPS: the stand-ins' own loops
    (put_char/2, newline/1; the gap buffer's), step for step on the same
    slots and device (test_app_link.py test_text_same compares).  OURS, for
    app_link runs only."""
    import kl0 as K
    import windev
    import winfb
    OP = windev.OPS

    def listed(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        assert t is K.NIL or t.name == '[]'
        return out

    def ok(m, reg, value):
        return m.proceed() if m.unify(m.x[reg], value) else m.fail()

    def put_cells(m):
        pane, cs = K.deref(m.x[0]), listed(m.x[1])
        op, blank = OP[K.deref(m.x[2]).name], OP[K.deref(m.x[3]).name]
        get = {s: K.deref(m.get_slot(pane, s)) for s in
               ('col', 'row', 'cols', 'rows', 'cx', 'cy', 'left', 'top', 'iw', 'ih', 'cw', 'ch', 'font')}
        d, g = windev.device(m), type('S', (), get)
        winfb.CONTEXT = lambda: windev.callers(m)

        def run(*a):
            status = d.run(*a)
            if status not in (winfb.OK, winfb.MISSING):
                raise K.Refusal('simpos', 'app_link put_cells: winfb status %r' % (status,))

        def newline():
            g.col, g.cx = 0, g.left
            if g.row + 1 < g.rows:
                g.row, g.cy = g.row + 1, g.cy + g.ch
                return
            run(winfb.COPY, OP['copy'], [g.left, g.top + g.ch, g.iw, g.ih - g.ch, g.left, g.top])
            run(winfb.FILL, blank, [g.left, g.top + g.ih - g.ch, g.iw, g.ch])
        for c in cs:
            if c == 10:
                newline()
            elif c == 13:
                g.col, g.cx = 0, g.left
            else:
                if g.col >= g.cols:
                    newline()
                run(winfb.GLYPH, op, [d.partner(g.font, c), c, g.cx, g.cy])
                g.col, g.cx = g.col + 1, g.cx + g.cw
        winfb.CONTEXT = None
        for s in ('col', 'row', 'cx', 'cy'):
            m.set_slot(pane, s, getattr(g, s))
        return m.proceed()

    def codes_of(m):
        s, i, n = K.deref(m.x[0]), K.deref(m.x[1]), K.deref(m.x[2])
        out = K.NIL
        for c in reversed(s.code_list()[i:n] if n > i else []):
            out = K.Cons(c, out)
        return ok(m, 3, out)

    def codes_in(m):
        cs, s, i = listed(m.x[0]), K.deref(m.x[1]), K.deref(m.x[2])
        put(s, i, cs)
        return ok(m, 3, i + len(cs))

    def put(s, i, cs):
        assert 0 <= i and i + len(cs) <= len(s.code_list())
        s.set_slice(i, cs)

    def lines_in(m):
        return ok(m, 2, K.deref(m.x[1]) + listed(m.x[0]).count(10))

    def codes_moved(m):
        s, f, s2, to, k = [K.deref(m.x[i]) for i in range(5)]
        put(s2, to, s.code_list()[f:f + k])
        return m.proceed()
    D = 'simpos##bitmap_display'
    return {(D, 'class', 'put_cells', 5): put_cells, (D, 'class', 'codes_of', 5): codes_of,
            (D, 'class', 'codes_in', 5): codes_in, (D, 'class', 'lines_in', 4): lines_in,
            (D, 'class', 'codes_moved', 6): codes_moved}


def tape_file(path, mode='r'):
    """a tape's file; one named .gz is gzip's, without a time in it (a
    tape of a database's pages, psi/kappa_p.py)"""
    import gzip
    import io
    if not path.endswith('.gz'):
        return open(path, mode)
    if mode == 'r':
        return gzip.open(path, 'rt')
    return io.TextIOWrapper(gzip.GzipFile(path, 'wb', mtime=0))


CLAUSE = re.compile(r'(?m)^(:[a-z]\w*)\(')


def clause_arity(text, at):
    """the arguments of the clause head whose `(` is at AT"""
    depth, n, quote = 0, 1, None
    for c in text[at:]:
        if quote:
            quote = None if c == quote else quote
        elif c in '"\'':
            quote = c
        elif c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if not depth:
                return n
        elif c == ',' and depth == 1:
            n += 1


def without_methods(text, methods):
    """TEXT without the instance methods METHODS defines: an application's
    standin_adds take the place of the shared stand-in's of the same name and
    arity (which came later, with other applications: two would answer twice;
    2026-12-27, the integration).  TEXT is up to the class's `local`; a
    clause starts at the margin and ends at a `;` with the margin after it"""
    given = {(m[1], clause_arity(methods, m.end() - 1)) for m in CLAUSE.finditer(methods)}
    at = text.find('\ninstance\n')
    out, done = [], 0
    for m in CLAUSE.finditer(text, max(at, 0)):
        if m.start() >= done and (m[1], clause_arity(text, m.end() - 1)) in given:
            end = re.compile(r';[ \t]*(%[^\n]*)?\n(?=\S|\n|\Z)').search(text + '\n', m.start()).end()
            out.append(text[done:m.start()])
            done = end
    return ''.join(out) + text[done:]


def edited(name, text, edits):
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError('app_link: %s.esp: %r is there %d times' % (name, old, text.count(old)))
        text = text.replace(old, new)
    return text


def fast_paint(edits=()):
    """standin/window_pane.esp with paint_in/5's search (its local seeds/5,
    a KL0 step or more a dot) asked of the device in one send, and the
    device's method: argus_v paints a 1,245 x 938 window, some 10^8 steps.
    The region is the same one (the dots 4-connected to the seed with its
    value, inside the pane) and the drawing (painted/5) is unchanged:
    test_app_link.py Paint compares the two.  OURS, for app_link runs only;
    the stand-in itself is not changed.  fast_text() joins it.  EDITS: an
    application's standin_edits of window_pane.  -> (templates, models)"""
    import kl0 as K
    import windev
    templates = [standin_edited('window_pane', [(SEEDS, REGION), (PUT_LIST, PUT_CELLS)] + list(edits)),
                 standin_edited('editor_text_buffer', BUFFER_LOOPS)]

    def paint_region(m):
        left, top, iw, ih, x, y = [K.deref(m.x[i]) for i in range(6)]
        spans = K.deref(m.x[6])
        fr = windev.device(m).frame
        # each row as an int, bit iw-1 the leftmost dot; `same` the dots of
        # the seed's value (get_rect: the surface the device reads from)
        rows = fr.get_rect(fr.src, left, top, iw, ih)
        full = (1 << iw) - 1
        if not rows[y] >> (iw - 1 - x) & 1:
            rows = [~r & full for r in rows]
        found = [[] for _ in range(ih)]
        done, stack = [0] * ih, [(x, y)]
        while stack:
            x, y = stack.pop()
            b = iw - 1 - x
            if done[y] >> b & 1:
                continue
            row = rows[y]
            # the maximal run of ones about bit b: up to the next zero
            up = ~(row >> b)
            hi = b + ((up & -up).bit_length() - 1) - 1
            low = ~row & ((1 << b) - 1)
            lo = low.bit_length()
            run = ((1 << (hi - lo + 1)) - 1) << lo
            done[y] |= run
            found[y].append((iw - 1 - hi, iw - 1 - lo))
            for y1 in (y - 1, y + 1):
                if 0 <= y1 < ih:
                    left_in = rows[y1] & run & ~done[y1]
                    while left_in:
                        top_bit = left_in.bit_length() - 1
                        stack.append((iw - 1 - top_bit, y1))
                        gap = ~left_in & ((1 << top_bit) - 1)
                        left_in &= (1 << gap.bit_length()) - 1
        for y, row in enumerate(found):
            if row:
                lst = K.NIL
                for a, b in row:
                    lst = K.Cons(K.Vec([a, b]), lst)
                spans.args[y] = K.frozen_copy(lst)
        return m.proceed()
    return templates, {**fast_text(), ('simpos##bitmap_display', 'class', 'paint_region', 8): paint_region}


# -- the application -------------------------------------------------------------

class App:
    """name: the module's; archive: under docs/nonlocal/ifs; esp: a regex
    of its ESP members; package: the PSI package they are catalogued into;
    serve: ifs_sweep serve entries, the KL1 half's files; serve_raw:
    (member, home name) of files PIMOS reads byte for byte (INSTALL's
    "transferred by Image mode"); psi_files: (path,
    archive member, or the bytes of an OURS file) placed in the PSI's tree; psi_dirs: directories made
    in it first; lines: typed in PIMOS before
    anything else; actions(): the drive; codes: the FEP codes whose devices
    are the PSI's (fep_bridge.BridgeFep.BRIDGED)"""
    name = archive = esp = None
    package = 'user'
    # [(member's regex, package)] of the members catalogued into another one
    packages = ()
    serve = ()
    serve_raw = ()
    # {home name: bytes} of KL1 files the archive names and does not hold
    # (each reconstruction, its label and reason in the application's module)
    served_ours = {}
    lines = ()
    psi_files = ()
    psi_dirs = ()
    codes = (601,)
    memory = None               # cells, where the snapshot's do not do
    options = ()                # more options of the native binary
    mixins = ()                 # classes put before BridgeFep (ref/pimm/fep_socket.py)
    eager = False               # an action is taken once its gate opens, PIMOS idle or not
    pes = 1                     # above 1: PIMOS booted on so many PEs (many_pim.py)
    insurance = None            # cells kept free for one reduction, where 4096 do not do (native_pim, many_pim)
    vectors_single = False      # a new vector is singly referenced (many_pim.py)
    bind_marks = False          # a bind keeps the reference's MRB (native_pim.py; one PE)
    # a program with a timer always armed: the alarms in a row with nothing
    # else to do after which its user acts (ref/native play.rs ALARMS)
    alarms = None
    # a program whose goals never all wait (native_pim, ref/native play.rs):
    # the FEP looked at every `poll` goal switches; `prio`: PIM/m's priorities
    poll, prio, waits, settle = None, False, 2000, 50
    # string I/O codes with an empty text by which PIMOS only asks whether
    # there is input (a menu's read_sense/2), again and again: after QUIET
    # turns of nothing else the application waits for its user, and the last
    # ones are answered after the next action (or never, the drive over)
    senses, quiet = (), 4
    # classes put before fep_bridge.BridgeFep in the FEP's: requests the
    # stand-in FEP refuses and this application's PIMOS half sends
    fep = ()
    # PEs: PIMOS on ref/native's N-PE System, SNAP then slim.pkl
    # (native_pim.NativePimN)
    nodes = None
    # classes SIMPOS had and psi/standin lacks, for this application's runs:
    # files of psi/app_standin, and {stand-in file: methods} put before that
    # stand-in's first `local` (each labelled where it is written)
    standin_files = ()
    # classes of the application itself that its archive names and lacks:
    # files of psi/app_standin compiled with its ESP half, into its package
    esp_ours = ()
    standin_adds = {}
    # {stand-in file: [(old, new)]}, each `old` found once, made after the adds
    standin_edits = {}
    heap_limit = 40_000_000
    budget = 3 * 10 ** 10
    max_steps = 400_000_000
    # OURS source changes to an ESP or KL1 member: {member: [(old, new)]},
    # each `old` found exactly once, each reason in the application's module
    mends = {}
    string_set = 'copy'
    # as_output.esp's: move_cursor/3 in dots where the units are 1 dot
    dot_cursor = 'on'
    # {class: its id}: the classes named before they are in the library (made
    # and catalogued in the run)
    known = {}
    # as_graphics.esp's: a window copied from off the screen keeps its dots
    canvas = 'on'
    # {label: file name}: the shots committed to docs/simpos/screens (the
    # shot taken just before that action, or `end`)
    screens = {}

    def actions(self):
        return []

    def members(self):
        import ifs_sweep as X
        files = X.archive(self.archive)
        out = {}
        for n, raw in files.items():
            for old, new in self.mends.get(n, ()):
                if raw.count(old) != 1:
                    raise ValueError('%s: %s: %r is there %d times' % (self.name, n, old, raw.count(old)))
                raw = raw.replace(old, new)
            out[n] = raw
        return out

    def made_files(self):
        """{home name: ASCII bytes}: text files PIMOS reads that are made by
        a step of the INSTALL outside PIMOS and SIMPOS, for live()"""
        return {}

    def esp_sources(self):
        """{member: text} of the ESP half, read in memory"""
        from espc import esplex
        out = {n: esplex.decode(raw)[0] for n, raw in sorted(self.members().items())
               if re.search(self.esp, n)}
        for name in self.esp_ours:
            with open(os.path.join(HERE, 'app_standin', name + '.esp'), 'rb') as f:
                out[name + '.esp'] = esplex.decode(f.read())[0]
        return out

    def compile_esp(self):
        """the ESP half as one unit of self.package, nothing dropped
        silently (mendels.compile_package's report)"""
        import espc
        defs, dropped = [], []
        for name, text in self.esp_sources().items():
            d, nerr = espc.parse_text(text, name)
            for line in espc.source_refusals(d, name):
                dropped.append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in dropped):
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
            for d1 in d:
                d1['package'] = next((p for rx, p in self.packages if re.search(rx, name)), self.package)
        ts, failed = [], {}
        for p in dict.fromkeys(d['package'] for d in defs):
            a, b = espc.compile_classes([d for d in defs if d['package'] == p], p, known=self.known)
            ts, failed = ts + a, dict(failed, **b)
        refused = [(t.id, k, why, str(detail)) for t in ts for k, why, detail in t.refusals]
        return ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                        refused=refused)

    def standins(self):
        """standin_files and the stand-ins of standin_adds, compiled"""
        import espc
        texts = []
        for name in self.standin_files:
            with open(os.path.join(HERE, 'app_standin', name + '.esp'), 'rb') as f:
                texts.append((name, espc.esplex.decode(f.read())[0]))
        for name in sorted((set(self.standin_adds) | set(self.standin_edits)) - {'window_pane'}):
            methods = self.standin_adds.get(name, '')
            with open(os.path.join(espc.STANDIN, name + '.esp'), 'rb') as f:
                text = espc.esplex.decode(f.read())[0]
            head, local, tail = text.partition('\nlocal\n')
            if not local:
                head, local, tail = text.rpartition('\nend.')
            text = without_methods(head, methods) + '\n' + methods + local + tail
            texts.append((name, edited(name, text, self.standin_edits.get(name, ()))))
        out = []
        for name, text in texts:
            ts, failed = espc.compile_text(text, 'simpos')
            bad = [r for t in ts for r in t.refusals]
            if failed or bad:
                raise ValueError('app_link: %s: %r %r' % (name, failed, bad))
            for t in ts:
                t.standin = True
            out += ts
        return out

    def row(self):
        return dict(name=self.name, archive=self.archive, serve=list(self.serve))

    def placed_files(self):
        """psi_files as mendels.install_row_files takes them"""
        import ifs_sweep as X
        import longrun_ipl as L
        import simpos_fs as FS
        files = self.members() if self.psi_files else {}
        out = []
        for path, member in self.psi_files:
            raw = member if isinstance(member, bytes) else files[member]
            data = L.home_bytes(X.jis_to_euc(raw))
            out.append((path, FS.codes_of(data)))
        return out

    def answer(self, psi):
        """a line PIMOS now waits for that is not a step of the drive (the
        Listener's question at an exception), or None: typed before the next
        action, and kept in psi.answers"""
        return None

    def watch(self, psi):
        """what the application shows now, as text: kept in psi.seen under
        each action's label (taken just before it) and `end`"""
        return None

    # -- hooks (seqanal, 2026-12-27; OURS): an application's own stand-ins and
    # device, for its runs only --

    # PIMOS on this many PEs, in slices (psi/native_system.py; SNAP is not
    # read); None: native_pim's one PE from SNAP
    system_pes = None

    # fep_bridge.BOOT, or that with the line INSTALL types to the SIMPOS
    # debugger added
    boot = None

    def models(self, K):
        """{(class, kind, method, arity): model} besides kl0's"""
        return {}

    def png(self, m):
        """the screen as a PNG"""
        import windev
        return windev.png_bytes(windev.device(m).frame)

    def install(self, m):
        """the application's own preparation of the PSI (default: none)"""

    def prepare_fep(self, dev):
        """the application's own preparation of PIMOS's FEP, live runs only
        (default: none)"""

    def screens_differ(self, psi):
        """the committed screens the run's own shots do not equal"""
        shots = dict(psi.shots)
        out = []
        for label, name in self.screens.items():
            with open(os.path.join(SCREENS, name), 'rb') as f:
                if shots.get(label) != f.read():
                    out.append(name)
        return out

    # -- the runs --

    def live(self, snap, record=None, actions=None):
        import ifs_sweep as X
        import fep_bridge as FB
        import longrun_ipl as L
        import native_pim as N
        mend = X.mend

        def mended(row, n, raw):
            return self.members()[n] if n in self.mends else mend(row, n, raw)
        X.mend = mended
        cls = type('AppFep', tuple(self.mixins) + tuple(self.fep) + (FB.BridgeFep,), dict(BRIDGED=tuple(self.codes)))
        row_files = N.row_prepare(self.row())

        def prepare(dev):
            row_files(dev)
            for member, home in self.serve_raw:
                X.serve_binary(home, self.members()[member])
            made = self.made_files()
            for home, text in made.items():
                X.L.add_home_file(home, text)
            if made:
                import oracle_suite
                oracle_suite.serve_written(dev)     # a file PIMOS writes, read again
            self.prepare_fep(dev)
            for home, raw in self.served_ours.items():
                L.add_home_file(home, raw)
        if self.nodes:
            pim = N.NativePimN(snap, self.nodes, lines=self.lines, cls=cls, prepare=prepare, poll=self.poll or 0)
        elif self.pes > 1:
            import many_pim
            pim = many_pim.ManyPim(self.pes, lines=self.lines, cls=cls, prepare=prepare, budget=self.budget,
                                   insurance=self.insurance, vectors_single=self.vectors_single)
        elif self.system_pes:
            import native_system
            pim = native_system.NativeSystem(self.system_pes, lines=self.lines, cls=cls, prepare=prepare)
        else:
            pim = N.NativePim(snap, lines=self.lines, cls=cls, prepare=prepare,
                              budget=self.budget, heap_limit=self.heap_limit, size=self.memory,
                              options=self.options, poll=self.poll, prio=self.prio, insurance=self.insurance,
                              bind_marks=self.bind_marks, alarms=self.alarms)
        X.mend = mend
        psi, tape = PsiSide(self, actions), []

        def ask(from_psi, typed=(), listener=False):
            for raw in from_psi:
                say('psi > pim %.300r' % (FB.show(raw),))
                pim.dev.from_psi(raw)
            if typed:
                pim.dev.focus = (None if not listener else listener_window(pim.dev, pim.log0) if listener is True
                                 else listener_window(pim.dev, pim.log0, listener))
            pim.type(*typed)
            at = len(pim.dev.log)
            to_psi = pim.run()
            for raw in to_psi:
                say('pim > psi %.300r' % (FB.show(raw),))
            shown = ''.join(t for _d, t in pim.dev.log[at:])
            tape.append(dict(from_psi=[r.hex() for r in from_psi], to_psi=[r.hex() for r in to_psi],
                             typed=list(typed), shown=shown))
            psi.busy = pim.asked_poll
            if psi.busy:
                tape[-1]['busy'] = True
            return to_psi, shown
        psi.ask = ask
        end = psi.run()
        done = None
        try:
            done = pim.finish()
        except Exception as e:      # the stop below already says why
            say('finish: %r' % e)
        result = dict(end, pimos=(done or {}).get('stop'),
                      instructions=(done or {}).get('instructions'), exchanges=len(tape),
                      not_typed=[ln for _k, ln in pim.dev.script])
        if record:
            with tape_file(record, 'w') as f:
                json.dump(dict(app=self.name, exchanges=tape, result=result), f, indent=0)
        return result, psi, pim

    def replay(self, path, lenient=False, actions=None):
        """the PSI side alone.  LENIENT: once the PSI's packets leave the
        tape's, PIMOS is silent (psi.diverged: the exchange)"""
        with tape_file(path) as f:
            t = json.load(f)
        psi, left = PsiSide(self, actions), list(t['exchanges'])
        psi.diverged = None

        def ask(from_psi, typed=(), listener=False):
            import fep_bridge as FB
            got = [r.hex() for r in from_psi]
            if psi.diverged is None and left and got == left[0]['from_psi'] and list(typed) == left[0]['typed']:
                e = left.pop(0)
                psi.busy = e.get('busy', False)
                return [bytes.fromhex(r) for r in e['to_psi']], e['shown']
            if not lenient:
                raise AssertionError('exchange %d: the PSI sent %.400r, typed %r; the live run %.400r, typed %r' % (
                    len(t['exchanges']) - len(left), [FB.show(r) for r in from_psi], list(typed),
                    [FB.show(bytes.fromhex(r)) for r in left[0]['from_psi']] if left else None,
                    left[0]['typed'] if left else None))
            if psi.diverged is None:
                psi.diverged = len(t['exchanges']) - len(left)
            psi.busy = False
            return [], ''
        psi.ask = ask
        return psi.run(), psi, left, t

    def main(self, argv):
        def opt(name):
            return argv[argv.index(name) + 1] if name in argv else None
        if len(argv) > 1 and argv[1] == 'compile':
            ts, rep = self.compile_esp()
            print('classes compiled: %d; failed: %d; dropped: %d; predicates refused: %d' % (
                len(ts), len(rep['failed']), len(rep['dropped']), len(rep['refused'])))
            if '-v' in argv:
                for x in list(rep['failed'].items()) + rep['dropped'] + rep['refused']:
                    print('  %.200s' % (x,))
            return 0
        if len(argv) > 2 and argv[1] in ('live', 'replay'):
            left = None
            if argv[1] == 'live':
                res, psi, pim = self.live(argv[2], record=opt('--record'))
                if opt('--window'):
                    with open(opt('--window'), 'w') as f:
                        f.write(pim.window())
            else:
                res, psi, left, _t = self.replay(argv[2], lenient='--lenient' in argv)
            for k, v in res.items():
                print('%s: %.1500r' % (k, v))
            if left is not None:
                print('exchanges left: %d; diverged: %r' % (len(left), psi.diverged))
            if '--waits' in argv:
                import mendels as M
                for c in M.waiting_chains(psi.m):
                    print('waits: ' + ' < '.join(map(str, c[:14])))
            if '--seen' in argv:
                for k, v in psi.seen.items():
                    print('seen %s: %r' % (k, v))
            if '--write-screens' in argv:
                shots = dict(psi.shots)
                for label, name in self.screens.items():
                    with open(os.path.join(SCREENS, name), 'wb') as f:
                        f.write(shots[label])
            if opt('--shots'):
                for p in psi.write_shots(opt('--shots')):
                    print('shot: ' + p)
            return 0
        print(sys.modules[type(self).__module__].__doc__)
        return 2


# -- the PSI side ----------------------------------------------------------------

class PsiSide:
    """fep_bridge's PSI side (the boot program, the held front end, the
    coordinator) with the application's ESP classes; no login typed: the
    checkpoint's PIMOS is logged in, and pmpsi is registered with its
    password (mendels.CHECKPOINT_PASSWORD)"""

    def __init__(self, app, actions=None):
        import espc
        import fep_bridge as FB
        import kl0 as K
        import mendels as M
        import simpos_fs as FS
        ts, failed = espc.compile_text(app.boot or FB.BOOT, 'simpos')
        assert not failed
        self.app = app
        self.esp, self.report = app.compile_esp()
        lib = K.load_six()
        fast, models = fast_paint(app.standin_edits.get('window_pane', ()))
        mine = fast + app.standins()
        ids = {t.id for t in mine}
        for t in [t for t in espc.standins() if t.id not in ids] + mine + ts + self.esp:
            lib.add(t)
        m = K.Machine(lib, max_steps=app.max_steps)
        m.models = dict(m.models)
        m.models.update(models)
        import linked_simpos
        m.models.update(linked_simpos.linked_models(K))
        m.models.update(app.models(K))
        saved = FS.EMPTY_DIRS
        FS.EMPTY_DIRS = list(saved) + list(app.psi_dirs)
        try:
            FS.mount(m)
        finally:
            FS.EMPTY_DIRS = saved
        M.install_fonts(m)
        M.install_row_files(m, app.placed_files())
        m.reset()
        U = K.ClassRef('simpos##user')
        for _ in m.solve_send(U, 'register', [K.Str(FS.USER), K.Str(M.CHECKPOINT_PASSWORD),
                                              K.Atom('general'), U]):
            break
        # the stand-in's OURS scope switch: `set` draws a string's whole cells
        # (standard_io_window.esp string_set; the evidence is argus_v's)
        m.set_slot(K.ClassRef('simpos##standard_io_window'), 'string_set', K.Atom(app.string_set))
        m.set_slot(K.ClassRef('simpos##standard_io_window'), 'keep_dots', K.Atom('on'))
        m.set_slot(K.ClassRef('simpos##as_output'), 'dot_cursor', K.Atom(app.dot_cursor))
        m.set_slot(K.ClassRef('simpos##as_graphics'), 'keep_canvas', K.Atom(app.canvas))
        app.install(m)
        (prog,) = K.call_class_method(m, 'simpos##b3n_boot', 'create', [K.Var()])[0]
        (fi,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        (fo,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        inner = self.inner = FB.PsiSide.__new__(FB.PsiSide)
        inner.fe_in, inner.fe_out, inner.m, inner.prog = fi[0], fo[0], m, prog
        m.set_slot(prog, 'fe_in', fi[0])
        m.set_slot(prog, 'fe_out', fo[0])
        inner.script = dict(login=[], shell=[])
        inner.user, inner.shell, inner.user_at, inner.shell_at = [], [], None, None
        inner.windows, inner.getl, inner.exchanges = set(), False, 0
        inner.eager = app.eager
        self.actions = list(app.actions() if actions is None else actions)
        self.given, self.shots, self.shown, self.seen = [], [], [], {}
        self.got, self.drawn = [], 0    # the packets PIMOS sent; how many the PSI has acted on
        self.m, self.prog, self.ask = m, prog, None
        self.answers = []       # (exchange, line) of App.answer
        self.sent = []          # (code, text) of every io(code, text) from PIMOS
        self.busy = False       # PIMOS has more to do by itself (App.poll)

    def slot(self, obj, *names):
        """the slot NAMES[0] of OBJ, its slot NAMES[1], ... (OBJ an
        instance or a class id); a string as its text"""
        import kl0 as K
        import simpos_fs as FS
        x = K.ClassRef(obj) if isinstance(obj, str) else K.deref(obj)
        for n in names:
            if not isinstance(x, (K.Instance, K.ClassRef)):
                return None
            x = K.deref(self.m.get_slot(x, n))
        return FS.text_of(x.codes()) if isinstance(x, K.Str) else x

    def text(self, s):
        import kl0 as K
        import simpos_fs as FS
        return FS.text_of(K.deref(s).codes())

    def file_text(self, path):
        """the text of the file at PATH of the PSI's tree, or None"""
        import kanji_font as KF
        import kl0 as K
        import simpos_fs as FS
        d = self.m.get_slot(K.ClassRef('simpos##directory'), 'root')
        for part in path.strip('>').split('>'):
            d = dict(KF._entries(self.m, d)).get(part)
            if d is None:
                return None
        return FS.text_of(K.deref(self.m.get_slot(d, 'contents')).codes())

    def pimos_window(self):
        """what PIMOS's own windows have shown so far"""
        return ''.join(self.shown)

    def events(self, j):
        import fep_bridge as FB
        import kl0 as K
        if j[0] == 'batch':
            return [e for x in j[1:] for e in self.events(x)]
        if j[0] == 'keys':
            return [FB.event(e) for e in FB.key_script(j[1])]
        if j[0] == 'raw':
            return [FB.event(['key', c]) for c in K.Str(j[1]).codes()]
        if j[0] in ('click', 'type'):
            x, y = j[-2:] if j[0] == 'click' else j[1:3]
            ev = [] if self.selected_at(x, y) else [FB.event(['mouse', 'l', x, y])]
            if j[0] == 'click':
                return ev + [FB.event(['mouse', j[1], x, y])]
            return ev + [FB.event(e) for e in FB.key_script(j[3])]
        return [FB.event(j)]

    def selected_at(self, x, y):
        """the top window at (X, Y) is the coordinator's selected one"""
        import kl0 as K
        m, C = self.m, K.ClassRef('simpos##coordinator')
        selected = K.deref(m.get_slot(C, 'selected'))
        ws = K.deref(m.get_slot(C, 'windows'))
        while isinstance(ws, K.Cons):
            w, ws = K.deref(ws.args[0]), K.deref(ws.args[1])
            p = K.deref(m.get_slot(w, 'pane'))
            if isinstance(p, K.Instance):
                px, py, pw, ph = [K.deref(m.get_slot(p, n)) for n in ('x', 'y', 'w', 'h')]
                if px <= x < px + pw and py <= y < py + ph:
                    return w is selected
        return False

    def shot(self, label):
        self.shots.append((label, self.app.png(self.m)))
        self.seen[label] = self.app.watch(self)

    def write_shots(self, prefix):
        out = []
        for i, (label, data) in enumerate(self.shots):
            p = '%s_%d_%s.png' % (prefix, i, label)
            with open(p, 'wb') as f:
                f.write(data)
            out.append(p)
        return out

    def run(self):
        """-> dict(stop, where, given, left, screen)"""
        import struct
        import fep as fepm
        import fep_bridge as FB
        import native_pim as N
        import simpos_fs as FS
        ended, held, asked, denied = [], [], [0], [0]
        parked, late, since = [], [], [0]       # the `busy` actions'

        def sensed(out):
            for raw in out:
                p = FB.show(raw)
                if p[2] != fepm.IO or len(p) != 5 or p[3] not in self.app.senses or p[4]:
                    return False
            return bool(out)

        def ask(from_psi, typed=(), listener=False):
            got, shown = self.ask(from_psi, list(typed), listener)
            for raw in got:
                p = FB.show(raw)
                if p[2] == fepm.IO and len(p) == 5:
                    self.sent.append((p[3], FS.text_of(struct.unpack('>%dH' % (len(p[4]) // 2), p[4]))))
            self.shown.append(shown)
            self.drawn = len(self.got)      # what the PSI had acted on when it sent FROM_PSI
            self.got += got
            return got

        def exchange(from_psi):
            if ended:
                return []
            try:
                since[0] += 1
                if parked:
                    # PIMOS may wait for the answers to these: they go to the
                    # PSI before PIMOS runs on (what the PSI sent waits too)
                    out = parked[:]
                    del parked[:]
                    late.extend(from_psi)
                    return out
                out, waits = ask(late + from_psi), 0
                del late[:]
                if self.actions and self.actions[0][0][0] == 'busy' and not self.inner.user:
                    (_b, n, j), _g, what = self.actions[0][:3]
                    if since[0] < n and out:
                        return out
                    # the packets wait for the next exchange: the user's
                    # events are taken only when none come (fep_bridge.run)
                    parked.extend(out)
                    self.actions.pop(0)
                    self.given.append((self.inner.exchanges + 1, what))
                    say('action %s' % what)
                    self.shot(what)
                    since[0] = 0
                    self.inner.user = self.events(j)
                    return []
                out, held[:] = held + out, []
                asked[0] = asked[0] + 1 if sensed(out) else 0
                if asked[0] >= self.app.quiet:
                    held[:], out, asked[0] = out, [], 0
                while (not out or self.app.eager and self.actions) and not self.inner.user:
                    line = self.app.answer(self) if not out else None
                    if line is not None:
                        self.answers.append((self.inner.exchanges + 1, line))
                        say('answer %r' % line)
                        out = ask([], [line])
                        continue
                    if not self.actions:
                        # the drive is over: what a PIMOS that runs on by
                        # itself still sends, `settle` quiet turns at most
                        if self.busy and waits < self.app.settle:
                            waits += 1
                            out = ask([])
                            continue
                        break
                    j, gate, what = self.actions[0][:3]
                    if j[0] == 'busy':
                        break
                    if gate is not None and not gate(self):
                        # PIMOS asks again and again and may be working too
                        if held and denied[0] < self.app.waits:
                            denied[0] += 1
                            out, held[:] = list(held), []
                            continue
                        # a PIMOS that runs on by itself (App.poll) may make
                        # the gate hold later: more of it, WAITS turns at most
                        if self.busy and waits < self.app.waits:
                            waits += 1
                            out = ask([])
                            continue
                        break
                    since[0] = 0
                    self.actions.pop(0)
                    denied[0] = 0
                    self.given.append((self.inner.exchanges + 1, what))
                    say('action %s' % what)
                    self.shot(what)
                    if j[0] in ('pimos', 'listener'):
                        out = ask([], j[1:], j[0] == 'listener')
                    elif j[0] == 'prompt':
                        out = ask([], j[2:], j[1])
                    elif j[0] != 'check':
                        self.inner.user = self.events(j)
                if self.app.eager and not self.actions and not self.inner.user:
                    # PIMOS may go on for ever; the session does not
                    ended.append('the session\'s last action was taken')
                    return []
            except (N.Stopped, RuntimeError) as e:
                ended.append('%s: %s' % (type(e).__name__, e))
                return []
            return out
        try:
            stop = self.inner.run(exchange)
            stop = '%s: %s' % (stop.cause, stop.detail) if stop else None
        except AssertionError:
            raise
        except Exception as e:
            stop = '%s: %s' % (type(e).__name__, e)
        self.shot('end')
        return dict(stop=stop, ended=ended[0] if ended else None, where=self.inner.where(),
                    given=self.given, answers=self.answers, left=[a[2] for a in self.actions],
                    screen=FB.screen(self.inner))
