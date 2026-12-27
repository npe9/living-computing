#!/usr/bin/env python3
"""SIMPOS's shell and debugger rebuilt from the held manuals
(docs/simpos/subsystems/shell.md §5.3, §5.4, §6.1; owner 2026-11-27:
"It's okay to reverse engineer the apps from the manuals that we have").
SIMPOS's own shell and debugger are lost.  This module is the Python side:
the kl0 models the stand-ins psi/standin/shell*.esp, debugger.esp,
inspector.esp and error_window.esp send to, the error hook that turns an
uncaught error in a debugger's or shell's process into the error window,
and the two scripted sessions with their screens.  Installed by kl0.py
through psi/apps_simpos.py's install (one additive line there).

    python3 -I psi/simpos_shell.py run shell|debugger [--png DIR] [--report]

Each model carries its grade in LABELS: RECONSTRUCTED-FROM-MANUAL (the
manual page it follows), INFERENCE (interpolated), OURS (invented to fill
a gap).  The sessions are OURS drives of the screens the manuals print.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'ref', 'pimm'),
           os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

LABELS = {
    ('simpos##shell', 'class', 'parse_line', 3):
        'RECONSTRUCTED-FROM-MANUAL (the command line: TM-786 p5 `$ call simshow##simshow`, PRINTED; '
        'cil INSTALL:18 `call cil_install`; kwic-esp INSTALL:91-99 `$ alias dtc yourei_v2##'
        'dbDeclTableCompiler.` / `$ dtc +s { ltbroot:source>kwic>standard.decl.`; the words as '
        'get_arguments/2 delivers them, USAGE kappa2 LDTPR.SHELL:80-88 and kwic v2_tool.mac:82-89, '
        'shell.md §3.3: an option `+s` / `-t` two strings, sign then name, `&name` two strings, '
        '`{ file` the standard input; the last `.` ends the line and is optional, INFERENCE: TM-786 '
        'and cil print none, kwic one); the command vector and `help` OURS',
    ('simpos##shell', 'class', 'class_object', 3):
        'INFERENCE (a command names its class as Pkg##Class or a bare class, TM-786 p5, cil '
        'INSTALL:18, shell.md §3.2; the bare name resolved by the library\'s rule, kl0 '
        'lib_class_named, as the debugger\'s `#c`); fails for a class not loaded (OURS)',
    ('simpos##shell', 'class', 'atom_text', 3):
        'OURS (an atom\'s or a string\'s text for the shell\'s messages)',
    ('simpos##debugger', 'class', 'super_command', 3):
        'INFERENCE (the debugger\'s settings typed as goals: `trace.`, `notrace.`, `spy(Sel).`, '
        '`nospy(Sel).`, `inspect(Var).`; the 2.x debugger set them from its menus, TM-181 p4 '
        '(Method Step Skip Leap Fail Retry No trace), TM-126 p6 (state window, Spy Points), '
        '`simpos.wmv@129-137` (Set Spy, Inspector), and the CAL copy types its super-commands in '
        'goal form, cal-esp deb2.12/purs.esp:975-1021: the typed form OURS); `X := W.` read as the '
        'macro expander\'s error RECONSTRUCTED-FROM-MANUAL TM-181 p5 (`Error found by '
        'esp_macro_expander:` / blank / `illegal slot assignment: A := A`; every variable printed '
        '`A`, INFERENCE from that one printed case)',
    ('simpos##debugger', 'class', 'goal_text', 3):
        'RECONSTRUCTED-FROM-MANUAL (the goal in a trace line: TM-181 p4 `:test($my_window)`, '
        '`:putl($standard_io_window,"Pmacs ...")`: an object `$class`, a long string its first '
        'five characters and ` ...` (INFERENCE from that one case), no spaces after commas; an '
        'unbound variable `A`, `B`, ... in order, INFERENCE from Giho 8609 p16 '
        '`location_element(loc@1:25C066,A)`)',
    ('simpos##debugger', 'class', 'trace_answer', 3):
        'RECONSTRUCTED-FROM-MANUAL (the leash answers typed after ` ? `: TM-181 p4-5 `step`, '
        '`skip_predicate`, `no_trace`; `leap`, `fail` from the 2.x command menu TM-181 p4 and the CAL '
        'manual debug.tex:153-172; `skip`, `notrace` and an empty line (step) OURS)',
    ('simpos##debugger', 'class', 'goal_text', 5):
        'RECONSTRUCTED-FROM-MANUAL (goal_text/3\'s form, with the state window\'s print depth and length, '
        'DERIVED cal-esp debug.tex:233-239 "the trace display limited by depth (the structure\'s depth) and '
        'length (the number of elements)", the holophrasting of the SIMPOS programming manual, not held: a term '
        'deeper than Depth written `...`, a list or vector past Length elements ending `...` (INFERENCE); '
        'Depth 0 and Length 0: no limit and the strings in full, the `print` answer, OURS)',
    ('simpos##debugger', 'class', 'measure', 2):
        'OURS (the heap counter\'s and timer\'s start: the objects made and KL0 steps run so far; the '
        'settings DERIVED debug.tex:258-268, the units OURS: no PSI heap or clock is modelled)',
    ('simpos##debugger', 'class', 'measured', 4):
        'OURS (the objects made and the KL0 steps run since measure/2: see measure/2)',
    ('simpos##debugger', 'class', 'redo_answer', 3):
        'INFERENCE (the top-level redo\'s answer: `;` asks for the next solution, Prolog\'s top level; '
        'anything else takes this one; the setting DERIVED debug.tex:271, create.esp:1462)',
    ('simpos##debugger', 'class', 'spy_selector', 3):
        'OURS (the spy window\'s `PREDICATE>` text read as a selector atom, as spy(Sel). is: a name '
        'starting with a small letter; else fails)',
    ('simpos##debugger', 'class', 'number_text', 3):
        'OURS (the state window\'s depth and length fields read as a non-negative integer; else fails)',
    ('simpos##debugger', 'class', 'macro_class', 2):
        'OURS (the state window\'s macro class field: succeeds when it names a loaded class; the manual asks '
        'that it inherit as_macro, debug.tex:244-246, not checked)',
    ('simpos##error_window', 'class', 'closed', 2):
        'OURS (the error hook\'s guard: an error while a process\'s error window is up stops the run)',
    ('simpos##debugger', 'class', 'tracer', 2):
        'OURS (the tracer below a typed goal, on for a debugger or off for 0: see TRACER below)',
    ('simpos##debugger', 'class', 'mark', 2):
        'OURS (the choice points now, a number, for cut_to/2)',
    ('simpos##debugger', 'class', 'cut_to', 2):
        'OURS (the choice points made since mark/2 dropped, so `retry` at the EXIT of a box below the typed goal '
        'runs the box again and not the send\'s next solution)',
    ('simpos##debugger', 'class', 'settings', 2):
        'DERIVED (the settings file, cal-esp deb_jman debug.tex:356-387: one term a line in any order, '
        'debugger_size(X,Y), cal_sw, display, leash, print_depth, print_length, font, package, macro, '
        'control_menu, and a leash level defined `full([target(M,L,P[,B]),gate(CALL,EXIT,REDO,FAIL)])`); the '
        'file `me:debugger.ini` where CAL\'s is me:cal_debugger.ini OURS; a line that is none of these is '
        'passed over (OURS)',
    ('simpos##debugger', 'class', 'spy_entry', 3):
        'DERIVED (the spy window\'s fields, debug.tex:294-339) as one spy point: a selector atom when only '
        'PREDICATE> is given with both sides `yes`, else a vector; the readings of empty fields INFERENCE '
        '(standin/debugger.esp); fails when nothing is named or a class is not loaded',
    ('simpos##debugger', 'class', 'not_spied', 4):
        'INFERENCE (a send matches a spy point by its selector and its receiver\'s class: the class itself or '
        'one that inherits it)',
    ('simpos##debugger', 'class', 'same_spy', 3):
        'OURS (two spy points alike)',
    ('simpos##debugger', 'class', 'spy_text', 3):
        'DERIVED (`predicate(class)`, debug.tex:330; a selector alone is itself)',
    ('simpos##inspector', 'class', 'slot_items', 5):
        'as slot_items/3, the values within a print depth and length (0: no limit), the inspector\'s '
        '`parameters`: INFERENCE',
    ('simpos##inspector', 'class', 'slot_name', 4):
        'OURS (the slot\'s name in a slot line `name = value`)',
    ('simpos##inspector', 'class', 'set_slot', 4):
        'RECONSTRUCTED-FROM-MANUAL (the inspector changes slot values, IPSJ 36239 p6 and TM-229 p7, PROSE); '
        'body OURS',
    ('simpos##inspector', 'class', 'slot_items', 3):
        'RECONSTRUCTED-FROM-MANUAL (the inspector\'s slot list, name and value, an object '
        '`$class`: IPSJ 36239 p6 screen, TM-229 p7 "structured data\'s elements are shown as a '
        'menu; selecting one descends"); the slots in the class object\'s order (OURS)',
}

# ------------------------------------------------------------------ parsing


def parse_command(text):
    """The shell line TEXT -> (kind, fields) (LABELS parse_line/3):
    ('empty',), ('help',), ('alias',), ('alias', name, class),
    ('call', class, args, stdin), ('command', name, args, stdin),
    ('error', message).  stdin None or the path after `{`."""
    t = text.strip()
    if t.endswith('.') and not t.endswith('..'):
        t = t[:-1].rstrip()
    if not t:
        return ('empty',)
    words = t.split()
    head, rest = words[0], words[1:]
    if head == 'help' and not rest:
        return ('help',)
    if head == 'alias':
        if not rest:
            return ('alias',)
        if len(rest) != 2:
            return ('error', 'alias: give a name and a class')
        return ('alias', rest[0], rest[1])
    args, stdin, i = [], None, 0
    while i < len(rest):
        w = rest[i]
        if w == '{':
            if i + 1 >= len(rest):
                return ('error', '{: give a file')
            stdin = rest[i + 1]
            i += 2
            continue
        if w.startswith('{') and len(w) > 1:
            stdin = w[1:]
        elif w[0] in '+-&' and len(w) > 1:
            args += [w[0], w[1:]]
        else:
            args.append(w)
        i += 1
    if head == 'call':
        if not args:
            return ('error', 'call: give a class')
        return ('call', args[0], args[1:], stdin)
    return ('command', head, args, stdin)


SUPER = [
    (re.compile(r'^\s*(trace|notrace)\s*\.\s*$'), lambda m: (m.group(1),)),
    (re.compile(r'^\s*(spy|nospy)\s*\(\s*([a-z][A-Za-z0-9_]*)\s*\)\s*\.\s*$'),
     lambda m: (m.group(1), m.group(2))),
    (re.compile(r'^\s*nospy\s*\.\s*$'), lambda m: ('nospy_all',)),
    (re.compile(r'^\s*inspect\s*\(\s*([A-Z_][A-Za-z0-9_]*)\s*\)\s*\.\s*$'),
     lambda m: ('inspect', m.group(1))),
]
SLOT_ASSIGN = re.compile(r'^\s*([A-Z_][A-Za-z0-9_]*)\s*:=\s*(.+?)\s*\.\s*$')
VAR = re.compile(r'(?<![A-Za-z0-9_#$"])([A-Z_][A-Za-z0-9_]*)')


def super_command(text):
    """A debugger line that is a setting, or the macro error of TM-181 p5
    (LABELS super_command/3), else None"""
    for rx, f in SUPER:
        m = rx.match(text)
        if m:
            return f(m)
    m = SLOT_ASSIGN.match(text)
    if m:
        expr = '%s := %s' % (m.group(1), m.group(2))
        return ('macro_error', ['Error found by esp_macro_expander:', '',
                                'illegal slot assignment: ' + VAR.sub('A', expr)])
    return None


LEVELS = ('full', 'tight', 'half', 'loose', 'no')
CHOICES = {'cal_sw': ('cal', 'all'), 'display': ('restrict', 'full', 'all'), 'leash': LEVELS,
           'control_menu': ('on', 'off')}

ANSWERS = {'step': 'step', '': 'step', 'skip_predicate': 'skip', 'skip': 'skip', 'leap': 'leap',
           'no_trace': 'no_trace', 'notrace': 'no_trace', 'fail': 'fail',
           # 2026-12-13: TM-181 p4's command menu `Retry`; CAL's `print`
           # (debug.tex:166-169)
           'retry': 'retry', 'print': 'print', 'break': 'break'}


# ------------------------------------------------------------------ models


def jis_codes(K, text):
    """TEXT as SIMPOS string codes: ASCII as kl0 codes it, any other
    character its JIS code (EUC-JP less the high bits; the inverse of
    psi/knov.py jis_text, OURS)"""
    out = []
    for c in text:
        if ord(c) < 128:
            out += K._decode(c)
            continue
        try:
            b = c.encode('euc_jp')
        except UnicodeEncodeError:
            b = b''
        out.append(((b[0] & 0x7f) << 8) | (b[1] & 0x7f) if len(b) == 2 else 0x2129)
    return out


def install(models, K):
    """Add the models to kl0's SIMPOS_MODELS (receiver last in m.x)."""
    import simpos_fs

    def text_of(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Str):
            raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos',
                            '%s of %r' % (what, s))
        return simpos_fs.text_of(s.codes())

    def mkstr(text):
        s = K.Str('')
        if all(ord(c) < 128 for c in text):
            s.text = text
        else:
            s.set_codes(jis_codes(K, text))
        return s

    def plist(items):
        out = K.NIL
        for x in reversed(items):
            out = K.Cons(x, out)
        return out

    def parse_line(m):
        """:parse_line(#shell, Line, ^Command) -- LABELS"""
        c = parse_command(text_of(m, 0, 'shell parse_line/3'))
        kind = c[0]
        if kind in ('empty', 'help', 'alias') and len(c) == 1:
            t = K.Vec([K.Atom(kind)])
        elif kind == 'alias':
            t = K.Vec([K.Atom('alias'), K.Atom(c[1]), K.Atom(c[2])])
        elif kind == 'error':
            t = K.Vec([K.Atom('error'), mkstr(c[1])])
        else:
            t = K.Vec([K.Atom(kind), K.Atom(c[1]), plist([mkstr(a) for a in c[2]]),
                       0 if c[3] is None else mkstr(c[3])])
        return m.proceed() if m.unify(m.x[1], t) else m.fail()

    def class_object(m):
        """:class_object(#shell, Name, ^Class) -- LABELS"""
        a = K.deref(m.x[0])
        if not isinstance(a, K.Atom):
            return m.fail()
        try:
            cid = m.lib_class_named(a.name)
        except K.Refusal:
            return m.fail()
        if cid is None:
            return m.fail()
        return m.proceed() if m.unify(m.x[1], K.ClassRef(cid)) else m.fail()

    def atom_text(m):
        """:atom_text(#shell, Atom, ^String) -- LABELS"""
        a = K.deref(m.x[0])
        t = a.name if isinstance(a, K.Atom) else (simpos_fs.text_of(a.codes()) if isinstance(a, K.Str)
                                                    else str(a))
        return m.proceed() if m.unify(m.x[1], mkstr(t)) else m.fail()

    def super_command3(m):
        """:super_command(#debugger, Line, ^Command) -- LABELS"""
        c = super_command(text_of(m, 0, 'debugger super_command/3'))
        if c is None:
            return m.fail()
        if c[0] == 'macro_error':
            t = K.Vec([K.Atom('macro_error'), plist([mkstr(x) for x in c[1]])])
        else:
            t = K.Vec([K.Atom(c[0])] + [K.Atom(x) for x in c[1:]])
        return m.proceed() if m.unify(m.x[1], t) else m.fail()

    def term_text(t, names, depth=0, limit=(8, 0, 5)):
        # limit (max depth, max length, string length): (8, 0, 5) is the
        # form before 2026-12-13 (0: no limit); goal_text/5 sets them
        t = K.deref(t)
        md, ml, sl = limit
        if md and depth >= md:
            return '...'
        if isinstance(t, K.Instance):
            return '$' + t.cid.split('##', 1)[-1]
        if isinstance(t, K.ClassRef):
            return '#' + t.cid.split('##', 1)[-1]
        if isinstance(t, K.Var):
            for v, n in names:
                if v is t:
                    return n
            n = chr(ord('A') + len(names)) if len(names) < 26 else '_%d' % len(names)
            names.append((t, n))
            return n
        if isinstance(t, K.SlotConstant):
            return str(int(t))
        if isinstance(t, K.Str):
            import knov
            s = knov.jis_text(t.codes())
            return '"%s"' % (s if not sl or len(s) <= sl else s[:sl] + ' ...')
        if isinstance(t, K.Atom):
            return '[]' if t == K.NIL else t.name
        if isinstance(t, K.Vec):
            xs = [term_text(a, names, depth + 1, limit) for a in t.args]
            if ml and len(xs) > ml:
                xs = xs[:ml] + ['...']
            return '{%s}' % ','.join(xs)
        if isinstance(t, K.Cons):
            items = []
            while isinstance(t, K.Cons):
                if ml and len(items) == ml:
                    return '[%s|...]' % ','.join(items)
                items.append(term_text(t.args[0], names, depth + 1, limit))
                t = K.deref(t.args[1])
            return '[%s%s]' % (','.join(items), '' if t == K.NIL else '|' + term_text(t, names, depth + 1, limit))
        return str(t)

    def goal_string(g, limit=(8, 0, 5)):
        g = K.deref(g)
        names = []
        if isinstance(g, K.Vec) and len(g.args) == 4:
            sel, recv, args = (K.deref(a) for a in g.args[1:])
            parts = [term_text(recv, names, 0, limit)] + [term_text(a, names, 0, limit) for a in
                                                           (args.args if isinstance(args, K.Vec) else [])]
            return ':%s(%s)' % (sel.name, ','.join(parts))
        return term_text(g, names, 0, limit)

    def goal_text(m):
        """:goal_text(#debugger, Goal, ^String) -- LABELS; Goal
        {send, Selector, Receiver, {Args}}"""
        return m.proceed() if m.unify(m.x[1], mkstr(goal_string(m.x[0]))) else m.fail()

    def goal_text5(m):
        """:goal_text(#debugger, Goal, Depth, Length, ^String) -- LABELS"""
        d, n = K.deref(m.x[1]), K.deref(m.x[2])
        if not (isinstance(d, int) and isinstance(n, int)):
            raise K.Refusal('simpos', 'debugger goal_text/5 depth %r length %r' % (d, n))
        # the arguments sit one below the goal: depth counts from them
        limit = (0, 0, 0) if d == 0 and n == 0 else (d + 1, n, 5)
        return m.proceed() if m.unify(m.x[3], mkstr(goal_string(m.x[0], limit))) else m.fail()

    def measure(m):
        """:measure(#debugger, ^M) -- LABELS"""
        return m.proceed() if m.unify(m.x[0], K.Vec([K.Instance._next[0], m.steps])) else m.fail()

    def measured(m):
        """:measured(#debugger, M, ^Objects, ^Steps) -- LABELS"""
        v = K.deref(m.x[0])
        o0, s0 = (K.deref(a) for a in v.args)
        # the objects and steps of measured/4's own send left out (OURS)
        ok = m.unify(m.x[1], K.Instance._next[0] - o0) and m.unify(m.x[2], m.steps - s0)
        return m.proceed() if ok else m.fail()

    def redo_answer(m):
        """:redo_answer(#debugger, Line, ^Answer) -- LABELS"""
        a = text_of(m, 0, 'debugger redo_answer/3').strip()
        return m.proceed() if m.unify(m.x[1], K.Atom('redo' if a in (';', '\uff1b') else 'take')) else m.fail()

    def spy_selector(m):
        """:spy_selector(#debugger, Text, ^Selector) -- LABELS"""
        t = text_of(m, 0, 'debugger spy_selector/3').strip()
        if not re.match(r'^[a-z][A-Za-z0-9_]*$', t):
            return m.fail()
        return m.proceed() if m.unify(m.x[1], K.Atom(t)) else m.fail()

    def number_text(m):
        """:number_text(#debugger, Text, ^N) -- LABELS"""
        t = text_of(m, 0, 'debugger number_text/3').strip()
        if not t.isdigit():
            return m.fail()
        return m.proceed() if m.unify(m.x[1], int(t)) else m.fail()

    def macro_class(m):
        """:macro_class(#debugger, Text) -- LABELS"""
        t = text_of(m, 0, 'debugger macro_class/2').strip()
        try:
            cid = m.lib_class_named(t) if t else None
        except K.Refusal:
            cid = None
        return m.proceed() if cid else m.fail()

    def trace_answer(m):
        """:trace_answer(#debugger, Line, ^Answer) -- LABELS"""
        a = ANSWERS.get(text_of(m, 0, 'debugger trace_answer/3').strip().rstrip('.').strip(), 'step')
        return m.proceed() if m.unify(m.x[1], K.Atom(a)) else m.fail()

    # -- TRACER (2026-12-26): the sends below a typed goal ------------------
    #
    # RECONSTRUCTED-FROM-MANUAL: TM-181 PDF p4 traces the `:putl` inside
    # my_window's `:test` at depth 2 and says that trace works only in
    # interpretive code; the Librarian's Check prints which code a class has
    # (TM-181 p4) and Compile and Uncompile switch it.  So a send is handed
    # to the debugger when the class whose code makes it is interpretive: a
    # class catalogued from its source and not Compiled since.  OURS: kl0
    # runs both alike, and the machine's dispatch is wrapped while a
    # debugger traces; the debugger's own sends are passed.
    def interpretive(m, cid):
        e = getattr(m, 'catalogue', {}).get(cid)
        return bool(e and e.get('text') is not None and not e.get('compiled'))

    def hooked(m):
        # ref/psinative looks for a changed dispatch when a run starts; this
        # one changes within a run
        getattr(m, 'hooks_changed', lambda: None)()

    def tracer(m):
        """:tracer(#debugger, D) -- LABELS"""
        d = K.deref(m.x[0])
        if not isinstance(d, K.Instance):
            m.traced_by = None
            m.__dict__.pop('dispatch', None)
            hooked(m)
            return m.proceed()
        m.traced_by = (d, K.deref(m.running_process()))
        if 'dispatch' not in m.__dict__:
            plain = m.dispatch

            def dispatch(recv, name, arity, named=None):
                by = m.traced_by
                if by is None or named is not None or not interpretive(m, m.sender) \
                        or not isinstance(recv, (K.Instance, K.ClassRef)) \
                        or K.deref(m.running_process()) is not by[1]:
                    return plain(recv, name, arity, named)
                goal = K.Vec([K.Atom('send'), K.Atom(name), recv, K.Vec([m.x[i] for i in range(arity - 1)])]
                             if arity > 1 else [K.Atom('send'), K.Atom(name), recv, K.Vec([])])
                m.x[0], m.x[1] = goal, by[0]
                m.sender = by[0].cid
                return plain(by[0], 'nested', 2)
            m.dispatch = dispatch
            hooked(m)
        return m.proceed()

    def mark(m):
        """:mark(#debugger, ^M) -- LABELS"""
        return m.proceed() if m.unify(m.x[0], len(m.stack)) else m.fail()

    def cut_to(m):
        """:cut_to(#debugger, M) -- LABELS"""
        del m.stack[K.deref(m.x[0]):]
        return m.proceed()

    SETTING = re.compile(r'^\s*(\w+)\((.*)\)\s*\.\s*(?:%.*)?$')
    LEVEL = re.compile(r'^\[\s*target\(([\w,\s]*)\)\s*,\s*gate\(([\w,\s]*)\)\s*\]$')

    def settings(m):
        """:settings(#debugger, ^Settings) -- LABELS"""
        import simpos_fs as FS
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        d = m.fs_lookup(root, FS.ME, 0) if isinstance(K.deref(root), K.Instance) else None
        newest, t = None, K.deref(m.get_slot(d, 'entries')) if d is not None else K.NIL
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            f = K.deref(e.args[1])
            if FS.text_of(K.deref(e.args[0]).codes()) == 'debugger.ini' and f.cid == 'simpos##binary_file' and \
                    (newest is None or m.get_slot(f, 'version') > m.get_slot(newest, 'version')):
                newest = f
            t = K.deref(t.args[1])
        out = []
        for line in FS.text_of(K.deref(m.get_slot(newest, 'contents')).codes()).split('\n') if newest else []:
            mt = SETTING.match(line)
            if not mt:
                continue
            name, arg = mt.group(1), mt.group(2).strip()
            lv = LEVEL.match(arg)
            words = [w.strip() for w in arg.split(',')]
            if name in LEVELS and lv:
                tg = [w.strip() for w in lv.group(1).split(',')]
                gt = [w.strip() for w in lv.group(2).split(',')]
                if len(tg) in (3, 4) and len(gt) == 4 and set(tg) <= {'on', 'off'} and \
                        set(gt) <= {'leash', 'trace', 'off'}:
                    # debugger.esp's order {Builtin, Method, Predicate}
                    # (init.esp:704-708); the manual's three-place targets
                    # are the code's
                    tv = tg if len(tg) == 3 else [tg[3], tg[0], tg[2]]
                    out.append(K.Vec([K.Atom('level'), K.Atom(name), K.Vec([K.Atom(w) for w in tv]),
                                      K.Vec([K.Atom(w) for w in gt])]))
            elif name == 'debugger_size' and len(words) == 2 and all(w.isdigit() for w in words):
                out.append(K.Vec([K.Atom(name)] + [int(w) for w in words]))
            elif name in ('print_depth', 'print_length') and arg.isdigit():
                out.append(K.Vec([K.Atom(name), int(arg)]))
            elif name in ('font', 'macro'):
                out.append(K.Vec([K.Atom(name), K.Str(arg.strip('"'))]))
            elif arg in CHOICES.get(name, ()) or name == 'package' and re.match(r'^[a-z]\w*$', arg):
                out.append(K.Vec([K.Atom(name), K.Atom(arg)]))
        return m.proceed() if m.unify(m.x[0], plist(out)) else m.fail()

    # a spy point past a bare selector: {spy, Package, Class, Classes,
    # Predicate, Own, ClassSide, InstanceSide}, atoms, '' for an empty field
    def spy_entry(m):
        """:spy_entry(#debugger, {Package, Class, Classes, Predicate, Scope,
        ClassSide, InstanceSide}, ^Spy) -- LABELS"""
        f = [K.deref(a) for a in K.deref(m.x[0]).args]
        w = [FS_text(a) if isinstance(a, K.Str) else a.name for a in f]
        pkg, cls, classes, pred, scope, cside, iside = w
        if any(x and not re.match(r'^[a-z]\w*$', x) for x in (pkg, cls, pred)) or not (pkg or cls or pred):
            return m.fail()
        if pred and not pkg and not cls and classes == 'all' and cside == iside == 'yes':
            return m.proceed() if m.unify(m.x[1], K.Atom(pred)) else m.fail()
        if cls:
            hits = [c for c in m.lib.templates if c.split('##', 1)[-1] == cls and (not pkg or c.startswith(pkg + '##'))]
            if len(hits) != 1:
                hits = [c for c in hits if c.startswith('user##')]
            if not hits:
                return m.fail()
            pkg = hits[0].split('##', 1)[0]
        v = K.Vec([K.Atom(x) for x in ('spy', pkg, cls, classes, pred, scope, cside, iside)])
        return m.proceed() if m.unify(m.x[1], v) else m.fail()

    def FS_text(s):
        import knov
        return knov.jis_text(s.codes()).strip()

    def spy_words(t):
        t = K.deref(t)
        return [K.deref(a).name for a in t.args][1:] if isinstance(t, K.Vec) else [t.name]

    def not_spied(m):
        """:not_spied(#debugger, Spy, Selector, Receiver) -- LABELS"""
        pkg, cls, classes, pred, scope, cside, iside = spy_words(m.x[0])
        sel, recv = K.deref(m.x[1]).name, K.deref(m.x[2])
        if not isinstance(recv, (K.Instance, K.ClassRef)):
            return m.proceed()
        order = m.lib.build(recv.cid).order if recv.cid in m.lib.templates else [recv.cid]
        side = cside if isinstance(recv, K.ClassRef) else iside
        hit = side == 'yes' and (not pred or pred == sel)
        if hit and cls:
            cid = '%s##%s' % (pkg, cls)
            hit = cid in order
            if hit and not pred and scope == 'own':
                t = m.lib.templates[cid]
                hit = any(p.name == sel for p in (t.class_preds if isinstance(recv, K.ClassRef) else t.instance_preds))
        elif hit:
            public = getattr(m, 'public_classes', ())
            hit = (not pkg or recv.cid.startswith(pkg + '##')) and \
                (classes == 'all' or (recv.cid in public) == (classes == 'public'))
        return m.fail() if hit else m.proceed()

    def same_spy(m):
        """:same_spy(#debugger, A, B) -- LABELS"""
        return m.proceed() if spy_words(m.x[0]) == spy_words(m.x[1]) else m.fail()

    def spy_text(m):
        """:spy_text(#debugger, Spy, ^String) -- LABELS"""
        w = spy_words(m.x[0])
        if len(w) > 1:
            w = ['%s(%s)' % (w[3] or w[4], w[1] and '%s##%s' % (w[0], w[1]) or
                             ('%s ' % w[0] if w[0] else '') + w[2] + ' classes')]
        return m.proceed() if m.unify(m.x[1], mkstr(w[0])) else m.fail()

    def slot_name(m):
        """:slot_name(#inspector, Line, ^Name, ^String) -- LABELS"""
        n = FS_text(K.deref(m.x[0])).split(' = ', 1)[0]
        return m.proceed() if m.unify(m.x[1], K.Atom(n)) and m.unify(m.x[2], mkstr(n)) else m.fail()

    def set_slot(m):
        """:set_slot(#inspector, Object, Name, Value) -- LABELS"""
        o, n, v = K.deref(m.x[0]), K.deref(m.x[1]).name, K.deref(m.x[2])
        if isinstance(v, (K.Var, K.Cons)) or not isinstance(o, K.Instance):
            return m.fail()         # a slot may not hold a variable or a list
        m.set_slot(o, n, v)
        return m.proceed()

    for key, f in (('tracer', tracer), ('mark', mark), ('cut_to', cut_to),
                   ('settings', settings), ('spy_entry', spy_entry), ('not_spied', not_spied),
                   ('same_spy', same_spy), ('spy_text', spy_text)):
        n = [k for k in LABELS if k[0] == 'simpos##debugger' and k[2] == key][0]
        models[n] = f
    models[('simpos##inspector', 'class', 'slot_name', 4)] = slot_name
    models[('simpos##inspector', 'class', 'set_slot', 4)] = set_slot

    def slot_items5(m):
        """:slot_items(#inspector, Object, Depth, Length, ^Items) -- LABELS"""
        d, n = K.deref(m.x[1]), K.deref(m.x[2])
        m.x[1], m.x[2] = m.x[3], m.x[4]
        return slot_items(m, (d, n, 5 if d or n else 0))
    models[('simpos##inspector', 'class', 'slot_items', 5)] = slot_items5

    def slot_items(m, limit=(8, 0, 5)):
        """:slot_items(#inspector, Object, ^Items) -- LABELS: [[Line,
        Value, Kind], ...], Line `name = value`, Kind object or data"""
        o = K.deref(m.x[0])
        out = []
        if isinstance(o, K.Instance):
            co = m.lib.build(o.cid)
            for e in co.instance_slots:
                name = e.slot.name
                try:
                    v = m.get_slot(o, name)
                except K.Refusal:
                    continue
                kind = K.Atom('object' if isinstance(v, K.Instance) else 'data')
                out.append(plist([mkstr('%s = %s' % (name, term_text(v, [], 0, limit))), v, kind]))
        return m.proceed() if m.unify(m.x[1], plist(out)) else m.fail()

    models[('simpos##shell', 'class', 'parse_line', 3)] = parse_line
    models[('simpos##shell', 'class', 'class_object', 3)] = class_object
    models[('simpos##shell', 'class', 'atom_text', 3)] = atom_text
    models[('simpos##debugger', 'class', 'super_command', 3)] = super_command3
    models[('simpos##debugger', 'class', 'goal_text', 3)] = goal_text
    models[('simpos##debugger', 'class', 'trace_answer', 3)] = trace_answer
    models[('simpos##debugger', 'class', 'goal_text', 5)] = goal_text5
    models[('simpos##debugger', 'class', 'measure', 2)] = measure
    models[('simpos##debugger', 'class', 'measured', 4)] = measured
    models[('simpos##debugger', 'class', 'redo_answer', 3)] = redo_answer
    models[('simpos##debugger', 'class', 'spy_selector', 3)] = spy_selector
    models[('simpos##debugger', 'class', 'number_text', 3)] = number_text
    models[('simpos##debugger', 'class', 'macro_class', 2)] = macro_class
    models[('simpos##inspector', 'class', 'slot_items', 3)] = slot_items

    def error_closed(m):
        """:closed(#error_window, Process) -- LABELS: the error hook may
        take Process's next error"""
        p = K.deref(m.x[0])
        m.error_busy = getattr(m, 'error_busy', set()) - {id(p)}
        return m.proceed()
    models[('simpos##error_window', 'class', 'closed', 2)] = error_closed


# ------------------------------------------------------------------ the error hook
#
# OURS mechanism, RECONSTRUCTED-FROM-MANUAL behaviour.  kl0 stops the whole
# machine at an error it does not model (a Refusal) or at an exception no
# handler takes (Raised: no situation stack is modelled, TR-285 p10).  On
# SIMPOS an error in a process puts up the error window, whose menu
# offers the recoveries (TM-181 p5: "the applicable recovery methods are
# shown as a menu, so the user recovers by menu selection only"; shell.md
# §6.1).  With the hook on (enable(m)), an error in a process whose root
# program is a debugger, a shell or a shell command abandons that
# process's computation and runs, in the same process,
# :error_occurred(#error_window, Process, Root, Lines)
# (standin/error_window.esp), which never returns; any other process's
# error stops the run as before.  Off by default: the other sessions'
# pinned stops are unchanged.

HOOKED = ('simpos##debugger', 'simpos##shell', 'simpos##shell_command')


def error_lines(e, width=58):
    import kl0 as K
    if isinstance(e, K.Refusal):
        text = '%s: %s' % (e.cause, e.detail)
    else:
        text = 'exception: %s' % (getattr(e, 'info', e),)
    out = []
    for word in text.split(' '):
        if out and len(out[-1]) + 1 + len(word) <= width:
            out[-1] += ' ' + word
        else:
            while len(word) > width:
                out.append(word[:width])
                word = word[width:]
            out.append(word)
    return out


def root_program(m, p):
    """the last element of P's invocation stack (the program the process
    was activated with)"""
    import kl0 as K
    try:
        stack = K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements'))
    except Exception:
        return None
    last = None
    while isinstance(stack, K.Cons):
        last = K.deref(stack.args[0])
        stack = K.deref(stack.args[1])
    return last


def error_hook(m, e):
    """-> True when the error window was put up in the faulting process
    (the machine's registers then run it), else False"""
    import kl0 as K
    if not getattr(m, 'error_windows', False):
        return False
    if isinstance(e, K.Refusal) and e.cause == 'would suspend':
        # every process waits and no input comes: the end of a run, not
        # an error in a process
        return False
    p = K.deref(m.running_process())
    if not isinstance(p, K.Instance):
        return False
    root = root_program(m, p)
    if not isinstance(root, K.Instance) or root.cid not in HOOKED:
        return False
    busy = getattr(m, 'error_busy', set())
    if id(p) in busy:
        # an error while that process's error window is up: stop as
        # before (OURS: no error window for the error window)
        return False
    m.error_busy = busy | {id(p)}
    lines = K.NIL
    for ln in reversed(error_lines(e)):
        s = K.Str('')
        s.text = ln
        lines = K.Cons(s, lines)
    m.errors_shown = getattr(m, 'errors_shown', []) + [(root.cid, error_lines(e))]
    m.reset()
    recv = K.ClassRef('simpos##error_window')
    for i, a in enumerate([p, root, lines, recv]):
        m.x[i] = a
    m.cont = ('halt',)
    m.b0 = 0
    m.pc = None
    m.dispatch(recv, 'error_occurred', 4)
    return True


def resume(m):
    """kl0's solve loop (kl0 _solve_send) from the registers as they are"""
    import kl0 as K
    if hasattr(m, 'solutions'):         # ref/psinative's (PSI_ENGINE=native)
        yield from m.solutions()
        return
    dec = m.dec
    while True:
        pc = m.pc
        if pc is None:
            return
        if m.wake and m.wake_hooks():       # bind_hook/2 (kl0 wake_hooks)
            continue
        if pc == ('halt',):
            yield True
            m.fail()
            continue
        m.steps += 1
        if m.steps > m.max_steps:
            raise K.StepLimit(m.steps)
        d = dec.get(pc) if m.trace is None else None
        if d is not None:
            d()
        else:
            m.exec1()


def enable(m):
    """turn the error window on for machine M (fep_bridge.PsiSide.run asks
    m.error_hook)"""
    m.error_windows = True
    m.error_hook = error_hook
    m.error_resume = resume


# ------------------------------------------------------------------ the sessions
#
# OURS drives.  Each puts its programs on the machine, then runs a script
# of simpos_live lines (psi/utter.py's form) and keeps the screen after
# each stage.

KAPPA = 'kbms-clp/simpos/kappa2.tar.Z'
LDTPR = 'kappa2/utility/tool/LDTPR.SHELL'
# the held kappa2 login.com:96 line, the one command this session needs
# (kappa2/login.com:87-101's form; the other eleven name classes not built)
TRANSIENT = "shell_transient :-\n    [\n     {loading,              'kappa##kappaLDT_process'}\n    ].\n"

# TM-181 p4's my_window (docs/simpos/printed/listings/TM-181_p04_screenshot.esp,
# LOW CONFIDENCE: the right half of each line is hidden by another window).
# RECONSTRUCTED-FROM-MANUAL: the class name, create/2 making a
# standard_io_window titled with the kanji for "kanji window" and
# activating it, the slot `window`, test/1 writing to it the line TM-181
# p4 shows in that window (Pmacs ... kana-kanji conversion ...).
# INFERENCE: the hidden argument parts (size, position, title, putl as
# the write).  OURS: the listing's two fonts as test_11 and the
# substitute kanji_16 (psi/mendels.py install_fonts), the window's place.
MY_WINDOW = '''class my_window has
:create(Class, Obj) :- !,
    :new(Class, Obj),
    :create(#font, "font:test_11.font", Font),
    :create(#font, "font:kanji_16.font", Font2),
    :create(#standard_io_window,
       [{size, {ch, 30}, {ch, 3}},
        {position, 40, 560}],
     Window),
    :set_font(Window, Font2), :set_label_font(Window, Font2),
    :set_title(Window, "漢字ウインドウ"),
    :activate(Window),
    Obj!window := Window;
instance
  attribute window;
  :test(Obj) :- !,
    :putl(Obj!window,
      "Pmacsのカナ漢字変換で入力した。");
end.
'''
# 2026-12-13, the `menus` session (the leash, the Debugger Menu and the
# state window): a class with two solutions and a failing method, so the
# leash's ports, `retry` and the top-level redo have something to show
# (OURS: no held page prints such a class for the debugger)
LEASH_DEMO = '''class leash_demo has
:item(_, 1);
:item(_, 2);
:items(_, [1,2,3,4,5,6,7,8,9]);
:none(_) :- fail;
end.
'''

# 2026-12-26, the `deep` session: an interpretive class (catalogued from
# its text, not Compiled) whose method calls others, one with three
# solutions (OURS), and its settings file
DEEP_DEMO = '''class deep_demo has
:run(_, X) :- :pick(#deep_demo, X), :big(#deep_demo, X);
:pick(_, 1);
:pick(_, 2);
:pick(_, 3);
:big(_, X) :- X > 1;
end.
'''
SETTINGS = '''% the debugger's settings (debug.tex:361-371's form)
print_length(4).
leash(full).
half([target(on,on,on),gate(leash,trace,trace,leash)]).
no_such_setting(1).
'''

SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'debugger_item': (730, 589),
    'shell_item': (730, 652),
    'debugger_window': (960, 240),
    'shell_window': (300, 200),
}
ERR_ITEM = {'cancel': (852, 633), 'cancel2': (1107, 900), 'kill': (852, 680)}           # MEASURED on the drawn screens (--png)
INSPECT_ITEM = {'window': (1112, 284), 'exit2': (985, 856)}      # argus_v's two window slots, 2026-12-26; sme's at_mouse, 12-27


def kappa_templates():
    """kappa##kappaLDT_process compiled from the held LDTPR.SHELL"""
    import espc
    import ifs_sweep as X
    f = dict(X.archive(KAPPA))
    d, nerr = espc.parse_text(espc.esplex.decode(f[LDTPR])[0], LDTPR)
    ts, failed = espc.compile_classes(d, 'kappa')
    assert not nerr and not failed, (nerr, failed)
    return ts


def install_session(m, which):
    """the session's programs on machine M"""
    import chal
    import espc
    import mendels
    import simpos_fs as FS
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    if which == 'shell':
        ts = kappa_templates()
        f = chal.file_entry(m, 'login.com')
        chal.set_text(m, f, FS.text_of(m.get_slot(f, 'contents').codes()) + '\n' + TRANSIENT)
    else:
        ts, failed = espc.compile_text(MY_WINDOW + (LEASH_DEMO if which == 'menus' else ''), 'user')
        assert not failed, failed
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    if which == 'deep':
        import simpos_tools
        ts, failed = espc.compile_text(DEEP_DEMO, 'user')
        assert not failed, failed
        m.lib.add(ts[0])
        m.catalogue['user##deep_demo'] = dict(text=DEEP_DEMO, file=None, version=None, object=True)
        m.catalogue['user##my_window']['text'] = MY_WINDOW
        simpos_tools.place(m, FS.ME, 'debugger.ini', SETTINGS.rstrip('\n'))
    mendels.install_fonts(m)
    enable(m)


def typed(text):
    return ['type ' + text, 'key enter', 'quiet']


def script(which):
    """[(stage, lines)]"""
    if which == 'menus':
        return menus_script()
    if which == 'deep':
        return deep_script()
    menu = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet'])]
    if which == 'shell':
        return menu + [
            ('shell', ['click l %d %d' % POS['shell_item'], 'quiet']),
            ('help', typed('help')),
            # TM-786 p5's form, on a held command class
            ('call', typed('call kappa##kappaLDT_process')),
            # the login file's shell_transient (kappa2 login.com:96)
            ('transient', typed('loading')),
            # kwic-esp INSTALL:91-92's form
            ('alias', typed('alias ld kappa##kappaLDT_process.') + typed('ld -t 16.') + typed('alias')),
            # TM-786 p5's own line (simshow is not held) and kwic's dtc
            # line with no alias made
            ('missing', typed('call simshow##simshow') + typed('dtc +s { ltbroot:source>kwic>standard.decl.')),
            # the arguments read and a file as the standard input: the held
            # program gets as far as kappa's database class, which is not
            # built, and the error window comes up for the command
            ('command_error', typed('loading -s 0 -t 8 employee { me:login.com')),
            ('kill', ['click l %d %d' % ERR_ITEM['kill'], 'quiet']),
            # the shell's window selected again: the shell goes on
            ('after', ['click l %d %d' % POS['shell_window'], 'quiet'] + typed('loading')),
        ]
    return menu + [
        ('debugger', ['click l %d %d' % POS['debugger_item'], 'quiet']),
        # TM-181 p4's dialogue
        ('create', typed(':create(#my_window,W).')),
        ('trace', typed('trace.')),
        ('call_port', typed(':test(W).')),
        ('exit_port', typed('step')),
        ('no_trace', typed('no_trace')),
        # TM-181 p5's error window
        ('macro_error', typed('X := W.')),
        ('cancel', ['click l %d %d' % ERR_ITEM['cancel'], 'quiet']),
        # the inspector (IPSJ 36239 p6)
        # the debugger's window selected again (a left click in it)
        ('inspect', ['click l %d %d' % POS['debugger_window'], 'quiet'] + typed('inspect(W).')),
        ('descend', ['click l %d %d' % INSPECT_ITEM['window'], 'quiet']),
        ('inspect_exit', ['click l %d %d' % INSPECT_ITEM['exit2'], 'quiet']),
        # a spy point (TM-229 p7)
        ('spy', typed('spy(test).') + typed(':test(W).')),
        ('leap', typed('leap')),
        # an error the goal meets: the error window by the hook
        ('run_error', typed(':no_such_method(W).')),
        ('run_cancel', ['click l %d %d' % ERR_ITEM['cancel2'], 'quiet']),
        ('after', ['click l %d %d' % POS['debugger_window'], 'quiet'] + typed(':test(W).')),
    ]


def dclick(xy):
    """a double left click: two clicks with no quiet moment between
    (tutorial.pmacs_script: within the double-click time they are one
    `ll`, simpos_live)"""
    return ['click l %d %d' % xy, 'click l %d %d' % xy, 'quiet']


def click(xy):
    return ['click l %d %d' % xy, 'quiet']


# the Debugger Menu pops up at the double click (POS['debugger_window']);
# its items and the choice windows' rows MEASURED on the drawn screens
# (--png), 2026-12-13; To whiteboard and From whiteboard (2026-12-14) push
# the last three down a row (16 dots)
DMENU = {'Mode_Leash': (1044, 268), 'State': (1044, 284), 'Set Spy': (1044, 300),
         'From last input': (1044, 316), 'Input string': (1044, 332),      # 2026-12-26
         'Inspector': (1044, 348), 'To whiteboard': (1044, 364), 'From whiteboard': (1044, 380),
         'Re-display': (1044, 396), 'Abort': (1044, 412), '[EXIT]': (1044, 428)}

# the choice windows at (360, 280) (debugger.esp shown_choice/1): rows 14
# dots apart from 305, cells 11 dots wide from 362
def _cell(col, row):
    return (362 + 11 * col + 5, 305 + 14 * row)


STATE = {'length': (450, 319), 'redo_on': _cell(17, 3), 'vars_new': _cell(27, 4),
         'heap_on': _cell(17, 6), 'timer_on': _cell(17, 7), 'do_it': _cell(3, 8)}
LEASH = {'full': _cell(8, 2), 'tight': _cell(14, 2), 'half': _cell(19, 2), 'do_it': _cell(3, 7)}
SPY = {'package': _cell(4, 0), 'class': _cell(4, 1), 'predicate': _cell(4, 3), 'do_it': _cell(3, 9)}
# the variable pop-up at the Inspector item, the inspector at its W
INSPECTOR = {'W': (1105, 375), 'exit': (1150, 434), 'window': (1150, 419), 'from_WB': (985, 901),
             'wb_exit': (1112, 853)}
ENTER = ['key enter', 'quiet']
# the To whiteboard pop-up at its item (2026-12-14), its first row W
TO_WB = {'W': (1105, 391)}


def menus_script():
    """the `menus` session's stages (2026-12-13): the Debugger Menu, the
    state window, the leash, retry, print, the spy window, the inspector"""
    W = POS['debugger_window']
    return [
        ('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
        ('debugger', click(POS['debugger_item'])),
        ('create', typed(':create(#my_window,W).')),
        ('debugger_menu', dclick(W)),
        ('state_window', click(DMENU['State'])),
        ('state_set', click(STATE['redo_on']) + click(STATE['vars_new']) + click(STATE['heap_on'])
         + click(STATE['timer_on']) + click(STATE['length']) + typed('3')),
        ('state_done', click(STATE['do_it'])),
        ('redo', typed(':item(#leash_demo,X).') + typed(';') + ENTER),
        ('mode_leash', dclick(W) + click(DMENU['Mode_Leash'])),
        ('leash_tight', click(LEASH['tight']) + click(LEASH['do_it'])),
        ('trace_tight', typed('trace.') + typed(':items(#leash_demo,L).') + typed('step') + ENTER),
        ('leash_full', dclick(W) + click(DMENU['Mode_Leash']) + click(LEASH['full']) + click(LEASH['do_it'])),
        ('print', typed(':item(#leash_demo,Y).') + typed('print')),
        ('retry', typed('step') + typed('retry')),
        ('retried', typed('step') + typed('no_trace') + ENTER),
        ('spy_window', dclick(W) + click(DMENU['Set Spy'])),
        ('spy_set', click(SPY['predicate']) + typed('item') + click(SPY['do_it'])),
        ('spy_leap', typed(':item(#leash_demo,Z).') + typed('leap') + ENTER),
        ('inspector_menu', dclick(W) + click(DMENU['Inspector'])),
        ('inspector', click(INSPECTOR['W'])),
        ('leash_half', click(INSPECTOR['exit']) + dclick(W) + click(DMENU['Mode_Leash']) + click(LEASH['half'])
         + click(LEASH['do_it']) + typed('trace.') + typed(':test(W).') + ENTER),
        ('abort', dclick(W) + click(DMENU['Abort']) + typed(':none(#leash_demo).')),
        # the whiteboard (2026-12-14): W's value written by To whiteboard;
        # the inspector on W's window, then its from_WB on the whiteboard's
        # object (left there); read by From whiteboard into the new
        # variable V, used by a goal
        ('to_wb_menu', dclick(W) + click(DMENU['To whiteboard'])),
        ('to_wb', click(TO_WB['W'])),
        ('inspect_wb', dclick(W) + click(DMENU['Inspector']) + click(INSPECTOR['W'])
         + click(INSPECTOR['window']) + click(INSPECTOR['from_WB']) + click(INSPECTOR['wb_exit'])),
        ('from_wb', dclick(W) + click(DMENU['From whiteboard']) + typed('V')),
        ('from_wb_used', typed(':test(V).')),
    ]


def port(*answers):
    return [x for a in answers for x in (typed(a) if a else ENTER)]


# the choice window's cells and the pop-ups of the `deep` session, MEASURED
# on the drawn screens (--png)
DEEP = {'gate_exit_trace': _cell(15, 4), 'reset': _cell(7, 8), 'input_2': (1110, 377),
        'insp_parameters': (1150, 450), 'param_length': (450, 319), 'param_do_it': _cell(3, 2),
        # each pop-up opens at the click before it
        'break': (566, 425), 'memory': (640, 549), 'memory_1': (700, 577), 'change': (740, 717),
        'change_1': (780, 745), 'exit': (840, 805)}


def deep_script():
    """the `deep` session's stages (2026-12-26): the settings file, the
    trace below a typed goal, REDO and retry there, a gate by itself, a spy
    point on a class, the inputs, break, and the inspector's commands"""
    W, D = POS['debugger_window'], DMENU
    return [
        ('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
        ('debugger', click(POS['debugger_item'])),
        ('create', typed(':create(#my_window,W).')),
        # TM-181 p4-5's trace: test at depth 1, putl at depth 2 skipped
        ('tm181', typed('trace.') + typed(':test(W).') + port('step', 'skip_predicate', 'step', 'no_trace')),
        ('redo', typed('trace.') + typed(':run(#deep_demo,X).')
         + port('step', 'step', 'step', 'step', 'step', 'step', 'step', 'step', 'step', 'step')),
        ('retry', typed(':run(#deep_demo,Y).') + port('step', 'step', 'retry', 'step', 'no_trace')),
        ('gates', typed('trace.') + dclick(W) + click(D['Mode_Leash']) + click(DEEP['gate_exit_trace'])),
        ('gates_set', click(LEASH['do_it']) + typed(':run(#deep_demo,Z).') + port('step', 'step', 'no_trace')),
        ('spy_window', typed('notrace.') + dclick(W) + click(D['Set Spy']) + click(SPY['class'])
         + typed('deep_demo') + click(SPY['predicate']) + typed('big')),
        ('spy_leap', click(SPY['do_it']) + typed(':run(#deep_demo,V).') + port('leap', 'no_trace')),
        ('spy_again', dclick(W) + click(D['Set Spy'])),
        ('spy_reset', click(SPY['class']) + typed('deep_demo') + click(SPY['predicate']) + typed('big')
         + click(DEEP['reset']) + click((SPY['do_it'][0], SPY['do_it'][1] + 14))
         + typed(':run(#deep_demo,U).')),
        ('last_input', dclick(W) + click(D['From last input'])),
        ('last_input_run', ENTER),
        ('input_string', dclick(W) + click(D['Input string'])),
        ('input_string_run', click(DEEP['input_2']) + ENTER),
        ('break', typed('trace.') + typed(':run(#deep_demo,T).') + typed('break')),
        ('break_goal', typed(':big(#deep_demo,5).') + ['ctrlkey z', 'quiet'] + port('no_trace')),
        # skip: nothing below; a spy point on another class's predicate of
        # that name: no stop
        ('skip', typed('trace.') + typed(':run(#deep_demo,S).') + port('skip') + typed('notrace.')),
        ('spy_other', dclick(W) + click(D['Set Spy']) + click(SPY['class']) + typed('my_window')
         + click(SPY['predicate']) + typed('pick') + click(SPY['do_it']) + typed(':run(#deep_demo,R).')),
        ('inspector', dclick(W) + click(D['Inspector']) + click(INSPECTOR['W'])),
        ('parameters', click(DEEP['insp_parameters'])),
        ('parameters_set', click(DEEP['param_length']) + typed('2') + click(DEEP['param_do_it'])),
        ('inspector_break', click(DEEP['break']) + typed(':big(#deep_demo,1).')),
        ('memory', ['ctrlkey z', 'quiet'] + click(DEEP['memory'])),
        ('change', click(DEEP['memory_1']) + click(DEEP['change'])),
        ('changed', click(DEEP['change_1']) + typed('7')),
        ('changed_exit', click(DEEP['exit']) + typed('inspect(W).')),
    ]


def run(which, upto=None):
    """Run a session.  -> (session, stop, {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    import kl0 as K
    events, t, pos, marks = [], 0, None, []
    stages = script(which)
    if upto:
        names = [n for n, _ in stages]
        stages = stages[:names.index(upto) + 1]
    for name, lines in stages:
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install_session(sess.m, which)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    made, orig = {}, K.new_instance

    def recording(lib, cid, m=None):
        inst = orig(lib, cid, m)
        if cid in ('simpos##shell_window', 'simpos##debugger_window', 'simpos##error_window',
                   'simpos##standard_popup_menu', 'simpos##standard_io_window',
                   'simpos##debugger_listener_window', 'simpos##standard_temporary_choice_window',
                   'simpos##inspector', 'simpos##debugger'):
            # the debugger's own window (2026-12-13) is listed with the
            # debugger windows, as before
            name = cid.split('##')[1].replace('debugger_listener_window', 'debugger_window')
            made.setdefault(name, []).append(inst)
        return inst
    K.new_instance = recording
    try:
        stop = sess.run(next_batch)
    finally:
        K.new_instance = orig
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    sess.made = made
    return sess, stop, frames


def kept_settings(sess):
    """{debugger: {print_length, levels}, inspector_length} at the end"""
    import kl0 as K
    m, out = sess.m, {}
    for d in sess.made.get('debugger', [])[-1:]:
        n, t = 0, K.resolve(K.frozen_term(m.get_slot(d, 'levels')) if hasattr(K, 'frozen_term')
                            else m.get_slot(d, 'levels'))
        while isinstance(t, K.Cons):
            n, t = n + 1, K.deref(t.args[1])
        out['debugger'] = {'print_length': m.get_slot(d, 'print_length'), 'levels': n}
    for i in sess.made.get('inspector', [])[-1:]:
        out['inspector_length'] = m.get_slot(sess.made['inspector'][0], 'print_length')
    return out


def window_texts(sess):
    """{class: [[title, text], ...]} of the windows made, the text read
    from the window's history as the screen shows it; for the pop-up
    menus [title, item labels...]"""
    import kl0 as K
    import knov
    m = sess.m

    def jt(s):
        s = K.deref(s)
        return knov.jis_text(s.codes()) if isinstance(s, K.Str) else ''
    out = {}
    for cls, ws in getattr(sess, 'made', {}).items():
        for w in ws:
            if cls == 'standard_popup_menu':
                items = []
                t = K.deref(m.get_slot(w, 'items'))
                while isinstance(t, K.Cons):
                    items.append(jt(K.deref(t.args[0]).args[0]))
                    t = K.deref(t.args[1])
                out.setdefault(cls, []).append([jt(m.get_slot(w, 'title'))] + items)
                continue
            try:
                h = K.deref(m.get_slot(w, 'history'))
                title = jt(m.get_slot(w, 'title'))
            except K.Refusal:
                continue
            parts = []
            while isinstance(h, K.Cons):
                e = K.deref(h.args[0])
                if isinstance(e, K.Str):
                    t = knov.jis_text(e.codes())
                    # a write that does not end its line (a prompt, putt/2,
                    # putf/3 with its own \n) or a putl/2 (OURS reading:
                    # the history does not say which wrote it)
                    parts.append(t if t.endswith((' ', '\n')) else t + '\n')
                elif isinstance(e, int) and not isinstance(e, bool):
                    parts.append('\n' if e == 0x0d else knov.jis_text([e]))
                h = K.deref(h.args[1])
            out.setdefault(cls, []).append([title, ''.join(reversed(parts))])
    return out


def main(argv):
    if len(argv) >= 2 and argv[0] == 'run' and argv[1] in ('shell', 'debugger', 'menus', 'deep'):
        import json
        import tutorial
        which = argv[1]
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(which, upto)
        texts = window_texts(sess)
        if '--report' in argv:
            print('stop: %s' % (stop,))
            print('report: ' + json.dumps({'windows': texts, 'stages': list(frames),
                                           'errors': getattr(sess.m, 'errors_shown', []),
                                           **kept_settings(sess)},
                                          ensure_ascii=False))
            return 0
        print('stop:', stop)
        for cls, ws in texts.items():
            for i, w in enumerate(ws):
                print('-- %s %d --' % (cls, i))
                print(w if cls == 'standard_popup_menu' else '[%s]\n%s' % tuple(w))
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            prefix = {'shell': 'simpos_shell', 'debugger': 'simpos_debugger', 'deep': 'simpos_debugger_deep'}.get(which, 'simpos_debugger_menus')
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, '%s_%d_%s.png' % (prefix, i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
