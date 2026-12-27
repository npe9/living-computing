#!/usr/bin/env python3
"""Text Structure Analysis System (IFS No.49, `natural-lang/simpos/
txtstrct.tar.Z`, ICOT 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4 item 3), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/txtstrct.py compile
        the seventeen .esp and two .tmp files of INSTALL (7)-(8) compiled
        by psi/espc.py into the package `user` (login.com's `package :-
        user`); the dropped and refused items listed
    python3 -I psi/txtstrct.py stage NAME
        one command's work run headless (no window): make_txt,
        make_wmdata, rule_interpreter, compile (of txt_struct.rule; the
        compiled rules compared with the held out_ph*.esp); prints what it
        wrote (rule_interpreter: `--wm FILE` keeps the working memory)
    python3 -I psi/txtstrct.py run [--full | --wm FILE] [--rules N]
            [--upto STAGE] [--png DIR]
        the session (script below).  Without --full, rule_interpreter is
        not clicked, and 表示 shows the working memory of FILE (--wm:
        what a rule_interpreter run left, reduced; default none)

The installation (INSTALL, HELD):
  (1) `"ctx" := [">sys>ctx"]` in login.com's define;
  (2) `{"CTX system",ctx_system}` in login.com's menu (the item goes at the
      end of the second column: OURS place);
  (3) the directories init, org, morph, rule, source, text, tmp in ctx:;
  (4)-(6) the files put in them.  INSTALL (4) says "ctx:txt>" and
      "ctx:mor>", but its own (3) and the code (ctx_system.esp
      get_txt_file/2 "ctx:text>", get_mor_file/2 "ctx:morph>") say text
      and morph: the directories of (3) are used (INFERENCE: a slip in
      (4));
  (7)-(8) the .tmp and .esp files catalogued: here espc compiles them and
      the classes are put in the machine's library before login (OURS, as
      psi/chal.py).

Third-party files: the archive (docs/nonlocal/ifs/natural-lang/simpos/
txtstrct.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'natural-lang/simpos/txtstrct.tar.Z'
PACKAGE = 'user'
CTX = '>sys>ctx'
DIRS = ('init', 'org', 'morph', 'rule', 'source', 'text', 'tmp')
EXAMPLE = '1002_2'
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
    return espc.esplex.decode(archive()[member])[0]


def sources():
    """INSTALL (7)-(8): the .tmp files, then the .esp files (README [4]
    lists them by name; their order here: OURS, by name)"""
    names = sorted(archive())
    return [n for n in names if n.endswith('.tmp')] + [n for n in names if n.endswith('.esp')]


def placement():
    """[(directory under ctx:, member)] of INSTALL (4)-(6)"""
    out = []
    for n in sorted(archive()):
        ext = n.rsplit('.', 1)[-1] if '.' in n else ''
        if ext == 'org':
            out.append(('org', n))
        elif ext == 'txt':
            out.append(('text', n))
        elif ext == 'mor':
            out.append(('morph', n))
        elif ext == 'init':
            out.append(('init', n))
        elif n in ('txt_struct.rule', 'code.1'):
            out.append(('rule', n))
        elif ext in ('esp', 'tmp'):
            out.append(('source', n))
    return out


_COMPILED = None


def compile_package():
    """-> (templates, report) as psi/chal.py compile_package"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        defs, dropped = [], []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                dropped.append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in dropped):
                dropped.append('%s: %d items not parsed' % (name, nerr))
            defs += d
        ts, failed = espc.compile_classes(defs, PACKAGE)
        refused = [(t.id, k, why, str(det)) for t in ts for k, why, det in t.refusals]
        _COMPILED = ts, dict(dropped=dropped, failed={c: str(e) for c, e in failed.items()},
                             refused=refused)
    return _COMPILED


# -- the file system ------------------------------------------------------------

def directory(m, path):
    """the directory PATH (absolute), made with its parents when missing
    (as simpos_fs.mount makes its directories; OURS)"""
    import kl0 as K
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    node = root
    full = ''
    for comp in path.strip('>').split('>'):
        full += '>' + comp
        nxt = m.fs_walk(node, comp)
        if nxt is None:
            nxt = K.make_instance(m, 'simpos##directory')
            m.set_slot(nxt, 'name', K.Str(comp))
            m.set_slot(nxt, 'full_name', K.Str(full))
            m.set_slot(nxt, 'entries', K.NIL)
            m.set_slot(nxt, 'parent', node)
            m.set_slot(node, 'entries', K.Cons(K.Vec([K.Str(comp), nxt]), m.get_slot(node, 'entries')))
        node = nxt
    return node


def file_codes(txt):
    """TXT as the file system stand-in keeps a text file (tutorial.
    file_codes): each character its 16-bit JIS code (espc.jis_code, as a
    source string is held: an ASCII letter or number and its full-width
    form are one code, 0x23xx), each line ended by 0x000a.  OURS: the
    archive's EUC text is a conversion of the PSI's files; a tab is 0x0009
    (OURS: no source gives a SIMPOS file's tab code; the tabs are in
    comments and layout)"""
    import espc
    codes = []
    for ln in txt.split('\n'):
        codes += [9 if c == '\t' else espc.jis_code(c) for c in ln] + [0x0a]
    return codes


def put_file(m, path, name, txt):
    """TXT saved as PATH>NAME version 1 (tutorial.place's form, OURS)"""
    import kl0 as K
    d = directory(m, path)
    f = K.make_instance(m, 'simpos##binary_file')
    codes = file_codes(txt)
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', 2 * len(codes))
    m.set_slot(f, 'full_name', K.Str('%s>%s.1' % (path, name)))
    m.set_slot(f, 'directory', d)
    s = K.Str('')
    s.set_codes(codes)
    m.set_slot(f, 'contents', s)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def file_versions(m, path, name):
    """[(version, text)] of the files PATH>NAME, newest first"""
    import kl0 as K
    import simpos_fs
    d = directory(m, path)
    out = []
    t = K.deref(m.get_slot(d, 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        t = K.deref(t.args[1])
        if K.deref(e.args[0]).text != name:
            continue
        f = K.deref(e.args[1])
        c = K.deref(m.get_slot(f, 'contents'))
        out.append((m.get_slot(f, 'version'), simpos_fs.text_of(c.codes()) if isinstance(c, K.Str) else None))
    return sorted(out, key=lambda x: -x[0])


def install(m, skip=()):
    """INSTALL (3)-(8) on machine M: the directories, the files (but those
    in SKIP), the classes in the library"""
    ts, rep = compile_package()
    if rep['dropped'] or rep['failed'] or rep['refused']:
        raise SystemExit('txtstrct: the package does not compile whole: %r' % (rep,))
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        # catalogued by INSTALL (7)-(8): the library's entry
        # (librarian_simpos's m.catalogue form, OURS), so a later
        # catalogue of the class (make_wmdata's of the .mor file, a
        # morph_tmp) is a new version of a known class
        m.catalogue[t.id] = dict(text=None, file=CTX + '>source', version=None, object=True)
    for d in DIRS:
        directory(m, CTX + '>' + d)
    for d, n in placement():
        if n not in skip:
            put_file(m, CTX + '>' + d, n, example_text(n))
    # font:kanji_16.font, which every txtstrct window opens
    # (ctx_system.esp goal/1, str_dsp.esp, str_dsp_ch.esp), is held
    # nowhere: MENDELS's OURS-SUBSTITUTE (psi/kanji_font.py, a 16-dot JIS
    # font since 2026-12-09; as psi/csp_impl.py substitute_fonts)
    import mendels
    mendels.install_fonts(m)


def example_text(member):
    """the file as placed: the held text, but an example file (1002_2.*)
    without the blank lines between its leading comment block and its
    data.  INFERENCE: the comment block (the Asahi Shimbun notice) and
    those blank lines were added for distribution: the .txt carries the
    same block, which make_txt.esp never writes, and every example file
    has it; make_txt's text_check/3 reads the first line that is not a
    comment and expects `文書名` there, which the blank lines would hide"""
    lines = text(member).rstrip('\n').split('\n')
    if not member.startswith(EXAMPLE + '.'):
        return '\n'.join(lines)
    i = 0
    while i < len(lines) and lines[i].startswith('%'):
        i += 1
    j = i
    while j < len(lines) and not lines[j].strip():
        j += 1
    return '\n'.join(lines[:i] + lines[j:])


def data_lines(txt):
    """TXT's lines after its leading comment block and blank lines"""
    lines = txt.split('\n')
    i = 0
    while i < len(lines) and (lines[i].startswith('%') or not lines[i].strip()):
        i += 1
    return lines[i:]


def headless_machine(skip=()):
    """a stand-in SIMPOS machine (simpos_live's Session, not run) with the
    installation and `ctx` a system alias (OURS: headless only; the
    session's ctx comes from login.com's define)"""
    import kl0 as K
    import simpos_live as SL
    sess = SL.Session(SL.Screen(None))
    m = sess.m
    install(m, skip)
    W = K.ClassRef('simpos##world')
    m.set_slot(W, 'system', K.Cons(K.Cons(K.Str('ctx'), K.Cons(K.Str(CTX), K.NIL)), m.get_slot(W, 'system')))
    # the calling process: one of the registered user's (the session's
    # login makes it; here a process instance set current, OURS)
    P = K.make_instance(m, 'simpos##process')
    m.set_slot(P, 'user', K.deref(K.deref(m.get_slot(K.ClassRef('simpos##user'), 'users')).args[0]))
    m.set_slot(K.ClassRef('simpos##process'), 'current', P)
    return sess, m


def send(m, cls, sel, args):
    """the solutions of :SEL(#CLS, ARGS...) on M (first only)"""
    import kl0 as K
    m.reset()
    cid = PACKAGE + '##' + cls
    for _ in m.solve_send(K.ClassRef(cid), sel, list(args) + [K.ClassRef(cid)]):
        return [[K.resolve(a) for a in args]]
    return []


def S(t):
    import kl0 as K
    return K.Str(t)


def held_codes(member):
    """[codes of each line] of the held example file's data lines"""
    import espc
    return [[9 if c == '\t' else espc.jis_code(c) for c in ln] for ln in data_lines(text(member))]


def our_codes(txt):
    """[codes of each line] of a text the machine wrote (simpos_fs.text_of
    form), its data lines"""
    import kl0 as K
    return [K._decode(ln) for ln in data_lines(txt)]


def compare(ours, held):
    """-> (equal lines, [(i, ours, held)] the differing lines)"""
    same = sum(1 for a, b in zip(ours, held) if a == b)
    diff = [(i, a, b) for i, (a, b) in enumerate(zip(ours, held)) if a != b]
    if len(ours) != len(held):
        diff.append(('length', len(ours), len(held)))
    return same, diff


def stage(name, progress=None):
    """one command's work, headless.  -> (ok, {path: newest text}).
    PROGRESS(str), when given, is told each step as it ends"""
    say = progress or (lambda _s: None)
    import kl0 as K
    if name == 'make_txt':
        sess, m = headless_machine(skip={EXAMPLE + '.txt'})
        ok = send(m, 'make_txt', 'make_txt', [S('ctx:org>%s.org' % EXAMPLE), S('ctx:text>%s.txt' % EXAMPLE)])
        return bool(ok), {'text': file_versions(m, CTX + '>text', EXAMPLE + '.txt')}
    if name == 'make_wmdata':
        sess, m = headless_machine(skip={EXAMPLE + '.init'})
        ok = send(m, 'make_wmdata', 'make_wmdata', [
            S('ctx:text>%s.txt' % EXAMPLE), S('ctx:morph>%s.mor' % EXAMPLE),
            S('ctx:parse>%s.prs' % EXAMPLE), S('ctx:init>%s.init' % EXAMPLE)])
        return bool(ok), {'init': file_versions(m, CTX + '>init', EXAMPLE + '.init')}
    if name == 'rule_interpreter':
        # ctx_system.esp ctx_system_commands rule_interpreter/1's goals,
        # in its order, from the held .init (headless: no struct_display)
        sess, m = headless_machine()
        V = K.Var
        (r,) = send(m, 'initial_wm', 'initial_wm', [S('ctx:init>%s.init' % EXAMPLE), V(), V()]) or [None]
        if r is None:
            return False, {'phase': 'initial_wm'}
        wm, stbl = r[1], r[2]
        out = {'wm_initial': wm}
        say('initial_wm')
        send(m, 'phase12', 'init_all_slot', [])
        prev = None
        for ph in PHASES:
            if prev is not None:
                (g,) = send(m, prev, 'get_all_slot', [V(), V(), V()])
                send(m, ph, 'set_all_slot', g)
            t0 = time.time()
            got = send(m, ph, 'rule_interpreter', [stbl, wm, V()])
            out['time_' + ph] = time.time() - t0
            if not got:
                out['phase'] = ph
                return False, out
            wm = got[0][2]
            out['wm_' + ph] = wm
            say('%s %.1f s' % (ph, out['time_' + ph]))
            prev = ph
        return True, out
    if name == 'compile':
        # ctx_system.esp compile/1's goals in its order, on txt_struct.rule
        # (headless: no menu, no messages, no catalogue/3)
        sess, m = headless_machine()
        V = K.Var
        rule = 'ctx:rule>txt_struct.rule'
        (lx,) = send(m, 'lexical_analizer', 'lex', [S(rule), V(), V()]) or [None]
        if lx is None:
            return False, {}
        say('lex')
        send(m, 'parser', 'open_err_file', [S('ctx:tmp>err.prs')])
        (pr,) = send(m, 'parser', 'parse', [lx[1], lx[2], V()]) or [None]
        send(m, 'parser', 'close_err_file', [])
        if pr is None:
            return False, {}
        say('parse')
        send(m, 'gencode', 'open_code_file', [S('ctx:rule>txt_struct.out')])
        send(m, 'gencode', 'open_err_file', [S('ctx:tmp>err.gen')])
        ok = send(m, 'gencode', 'gencode', [pr[2], V()])
        send(m, 'gencode', 'close_code_file', [])
        send(m, 'gencode', 'close_err_file', [])
        say('gencode')
        return bool(ok), {'out': file_versions(m, CTX + '>rule', 'txt_struct.out'),
                          'err.prs': file_versions(m, CTX + '>tmp', 'err.prs'),
                          'err.gen': file_versions(m, CTX + '>tmp', 'err.gen')}
    raise SystemExit('stage: %s?' % name)


def printed(txt):
    """TXT with each `<hhhh>` (a JIS cell as an atom's text and
    simpos_fs.text_of keep it) as its character"""
    import re
    return re.sub('<([2-7][0-9a-f])([2-7][0-9a-f])>', lambda g: bytes(
        [int(g[1], 16) | 128, int(g[2], 16) | 128]).decode('euc_jp'), txt)


PHASES = ('phase12', 'phase13', 'phase14', 'phase5', 'phase6')


# -- the working memory kept between runs (OURS) ---------------------------------

def wm_reduced(wm):
    """what str_dsp.esp reads of a working memory (get_data/6, :130-375),
    as JSON: [[[node, attributes, children], ..], [[arc, attributes,
    from, to], ..]], names as printed (kanji decoded).  Of the
    attributes the five it asks for: stype0, name, grp_type, end, text (an
    arc's direction and name); a list value of another attribute is left
    out"""
    import kl0 as K

    def items(t):
        t = K.deref(t)
        while isinstance(t, K.Cons):
            yield K.deref(t.args[0])
            t = K.deref(t.args[1])

    def nm(a):
        a = K.deref(a)
        return a if isinstance(a, int) else printed(a.name) if isinstance(a, K.Atom) else None

    def attrs(t, keep):
        out = []
        for a in items(t):
            kv = [nm(x) for x in items(a)]
            if len(kv) == 2 and kv[0] in keep and kv[1] is not None:
                out.append(kv)
        return out
    parts = list(items(wm))
    nodes = []
    for n in items(parts[0]):
        f = list(items(n))
        nodes.append([nm(f[0]), attrs(f[1], ('stype0', 'name', 'grp_type', 'end', 'text')),
                      [nm(c) for c in items(f[-1])]])
    arcs = []
    for a in items(parts[2]):
        f = list(items(a))
        arcs.append([nm(f[0]), attrs(f[1], ('direction', 'name')), nm(f[2]), nm(f[3])])
    return [nodes, arcs]


def wm_term(reduced):
    """the working memory term of wm_reduced's JSON, its unread parts empty"""
    import espc
    import kl0 as K

    def lst(xs):
        t = K.NIL
        for x in reversed(xs):
            t = K.Cons(x, t)
        return t

    def A(x):
        return x if isinstance(x, int) else K.Atom(espc.atom_text(x))

    def attrs(kvs):
        return lst([lst([A(k), A(v)]) for k, v in kvs])
    nodes, arcs = reduced
    return lst([lst([lst([A(n), attrs(at), K.NIL, K.NIL, lst([A(c) for c in ch])]) for n, at, ch in nodes]),
                K.NIL, lst([lst([A(n), attrs(at), A(x), A(y)]) for n, at, x, y in arcs]), K.NIL])


# -- the compiled rules against the held ones ------------------------------------

def compiled_rules(txt, cls):
    """{(rule, group): [clause, ..]} of a rule compiler output file's text
    TXT, class CLS: each rule/5 clause without white space and comments,
    the class's own name written CLASS (the held out_ph*.esp are the
    output with the class renamed, a phase each)"""
    import re
    out, cur = {}, None
    # one form for both: full-width ASCII as ASCII
    txt = ''.join(chr(ord(c) - 0xfee0) if 0xff01 <= ord(c) <= 0xff5e else c for c in txt)
    txt = printed(txt)
    for ln in txt.split('\n'):
        g = re.match(r'\s*rule\((\S+?),(\S+?), ?STBL, ?WMi, ?WMo\) ?:-', ln)
        if g and g[1] not in ('RULE_NAME', 'NAME'):
            cur = out.setdefault((g[1], g[2]), [])
            cur.append('')
        if cur is not None:
            x = re.sub(r'\s', '', re.sub(r'%.*', '', ln)).replace('#' + cls, '#CLASS')
            cur[-1] += x
            if x.endswith(';'):
                cur = None
    return out


def compare_rules(txt):
    """the rules of our compiler output TXT against the held out_ph*.esp:
    dict(rules, equal, absent: not in any held file, differ), names"""
    ours = compiled_rules(txt, 'context_rule')
    held = [compiled_rules(text('out_ph%s.esp' % p), 'phase' + p) for p in ('12', '13', '14', '5', '6')]
    got = dict(rules=len(ours), equal=0, absent=[], differ=[])
    for k, v in ours.items():
        hs = [h[k] for h in held if k in h]
        if not hs:
            got['absent'].append(' '.join(k))
        elif v in hs:
            got['equal'] += 1
        else:
            got['differ'].append(' '.join(k))
    names = set(k for h in held for k in h)
    got['held_only'] = sorted(' '.join(k) for k in names - set(ours))
    return got


def rule_part(n):
    """the first N rules of txt_struct.rule, unedited (a rule ends at a
    line that starts with `}`): a short file for the compile command"""
    out = []
    for ln in text('txt_struct.rule').split('\n'):
        out.append(ln)
        if ln.startswith('}'):
            n -= 1
            if n == 0:
                break
    return '\n'.join(out)


# -- the session -----------------------------------------------------------------

MENU_ITEM = '{"CTX system",ctx_system}'       # INSTALL (2), HELD
DEFINE = '"ctx" := [">sys>ctx"]'               # INSTALL (1), HELD


def login_com_text(held):
    """this session's login.com: INSTALL (1)'s define after the last one,
    INSTALL (2)'s item at the end of the menu's second column (OURS place)"""
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    assert held.count(last) == 1, 'login.com: the last define moved'
    held = held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)
    return held.replace(last, last + ',\n        ' + DEFINE)


def prepare(m):
    """INSTALL (1)-(8) on the session's machine M"""
    import chal
    import simpos_fs as FS
    install(m)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))


SYSTEM_MENU = (640, 560)
POS = {                          # MEASURED on the drawn screens (--png)
    'ctx_item': (976, 637),
    # (kanji_16's 16-dot cell: items 18 dots apart from y 46, re-measured
    # 2026-12-09 on the glyph commands; test_11's were 16 apart)
    'make_txt': (45, 54), 'make_wmdata': (30, 90), 'rule_interpreter': (45, 108),
    'display': (25, 126), 'compile': (45, 162), 'exit': (35, 198),
    # the structure display's EXIT (its menu above the text), and a blank
    # place of CTX's window: a click there selects it again when the display's
    # window is gone
    'display_exit': (974, 34), 'blank': (250, 300),
    # the file menu pops up at the mouse (popup_choice_window.esp), so its
    # text field and do_it are offsets from the menu item clicked
    'field': (30, 24), 'do_it': (40, 40),
}


def at(base, off):
    return (base[0] + off[0], base[1] + off[1])


PART = 'part.rule'      # --rules N's file (OURS name)


def script(upto=None, full=False, rules=0):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('window', ['click l %d %d' % POS['ctx_item'], 'quiet'])]

    def filed(name, typed):
        out.append((name + '_menu', ['click l %d %d' % POS[name], 'quiet']))
        out.append((name + '_typed', ['click l %d %d' % at(POS[name], POS['field']), 'quiet',
                                      ('text', typed), 'key enter', 'quiet']))
        out.append((name, ['click l %d %d' % at(POS[name], POS['do_it']), 'quiet']))

    def left(name):
        out.append((name, ['click l %d %d' % POS['display_exit'], 'quiet',
                           'click l %d %d' % POS['blank'], 'quiet']))
    filed('make_txt', EXAMPLE)
    filed('make_wmdata', EXAMPLE)
    if full:
        filed('rule_interpreter', EXAMPLE)
        left('rule_interpreter_exit')
    out.append(('display', ['click l %d %d' % POS['display'], 'quiet']))
    left('display_exit')
    filed('compile', PART if rules else 'txt_struct.rule')
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def shown_text(m):
    """(the text of the structure display's window, struct_display_window!
    pmacs_window's buffer, codes decoded; the first row of it shown);
    None: it is not the selected window"""
    import kl0 as K
    w = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'selected'))
    if not isinstance(w, K.Instance) or not w.cid.endswith('##struct_display_window'):
        return None
    pw = K.deref(m.get_slot(w, 'pmacs_window'))
    b = K.deref(m.get_slot(K.deref(m.get_slot(pw, 'interpreter')), 'original_buffer'))
    s, g, e = (K.deref(m.get_slot(b, x)) for x in ('buf', 'gap', 'gap_end'))
    codes = s.codes()
    codes = codes[:g] + codes[e:]
    return ''.join('\n' if c == 10 else bytes([c >> 8 | 128, c & 255 | 128]).decode('euc_jp') for c in codes), K.deref(
        m.get_slot(K.deref(m.get_slot(pw, 'inner')), 'first_row'))


def run(upto=None, full=False, wm=None, rules=0):
    """Run the session (chal.run's form).  -> (session, stop, {stage:
    frame rows}).  WM (wm_reduced's form): kept in #ctx_system!wmo before
    表示 is clicked, as rule_interpreter's put_wmo/1 keeps its own.  The
    session's `displays` are the structure displays' texts, and the first
    row shown of each, by stage"""
    import kl0 as K
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, full, rules):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    prepare(sess.m)
    if rules:
        put_file(sess.m, CTX + '>rule', PART, rule_part(rules))
    frames, sess.displays = {}, {}
    pending = list(marks)
    state = {'i': 0}

    def ended():
        name = pending.pop(0)[1]
        frames[name] = list(sess.dev.frame.rows)
        txt = shown_text(sess.m)
        if txt is not None:
            sess.displays[name] = txt
        if name == 'make_wmdata' and wm is not None:
            sess.m.set_slot(K.ClassRef(PACKAGE + '##ctx_system'), 'wmo', wm_term(wm))
        say('stage %s' % name)

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            ended()
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            ended()
        return None
    stop = sess.run(next_batch)
    return sess, stop, frames


def report(m):
    """what the session left (a JSON-able dict): each file the commands
    wrote compared with the held one (versions; data lines equal, and the
    differing lines' indexes), and the working memory rule_interpreter
    kept (#ctx_system!wmo, put_wmo/1: its element count and the group and
    arc names in it).  Sends nothing (slots and files read)"""
    import re
    import kl0 as K
    out = {}
    for key, d, name, held in (('txt', 'text', EXAMPLE + '.txt', EXAMPLE + '.txt'),
                               ('init', 'init', EXAMPLE + '.init', EXAMPLE + '.init')):
        vs = file_versions(m, CTX + '>' + d, name)
        ours = our_codes(vs[0][1]) if vs and vs[0][1] is not None else []
        same, diff = compare(ours, held_codes(held))
        out[key] = dict(versions=[v for v, _ in vs], lines=len(ours), same=same,
                        diff=[x[0] for x in diff])
    wmo = K.deref(m.get_slot(K.ClassRef(PACKAGE + '##ctx_system'), 'wmo'))
    text = repr(K.resolve(wmo)) if not isinstance(wmo, K.Var) else ''
    out['wmo'] = dict(chars=len(text),
                      groups=sorted(set(re.findall(r'\bgr\d+\b', text)), key=lambda s: int(s[2:])),
                      arcs=len(set(re.findall(r'\barc\d+\b', text))))
    # the compile command: its output against the held out_ph*.esp, its
    # two error files, and whether the class it catalogued is in the library
    for name in (PART, 'txt_struct.rule'):
        vs = file_versions(m, CTX + '>rule', name.split('.')[0] + '.out')
        if vs and vs[0][1]:
            out['compiled'] = compare_rules(vs[0][1])
            out['errors'] = [(f, (file_versions(m, CTX + '>tmp', f) or [(0, None)])[0][1])
                             for f in ('err.prs', 'err.gen')]
            out['catalogued'] = PACKAGE + '##context_rule' in m.lib.templates
            break
    return out


def main(argv):
    if argv and argv[0] == 'run':
        import json
        import tutorial

        def opt(name):
            return argv[argv.index(name) + 1] if name in argv else None
        wm = None
        if opt('--wm'):
            with open(opt('--wm'), encoding='utf-8') as f:
                wm = json.load(f)['wm']
        sess, stop, frames = run(opt('--upto'), '--full' in argv, wm, int(opt('--rules') or 0))
        print('stop:', stop)
        print('report:', json.dumps(dict(report(sess.m), displays=sess.displays)))
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, (name, rows) in enumerate(frames.items()):
                tutorial.png(rows, os.path.join(out, 'txtstrct_%d_%s.png' % (i + 1, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused'])))
        for x in rep['dropped']:
            print('dropped', x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    if argv and argv[0] == 'stage':
        ok, files = stage(argv[1], say)
        print('ok:', ok)
        if argv[1] == 'rule_interpreter':
            if '--wm' in argv and ok:
                import json
                with open(argv[argv.index('--wm') + 1], 'w', encoding='utf-8') as f:
                    json.dump(dict(about='TXTSTRCT working memory after phase 6, reduced to what str_dsp.esp reads; '
                                         'psi/txtstrct.py stage rule_interpreter --wm (DERIVED)',
                                   wm=wm_reduced(files['wm_phase6'])), f, ensure_ascii=False, indent=0)
            return 0 if ok else 1
        if argv[1] == 'compile':
            print('against out_ph*.esp:', compare_rules(files['out'][0][1]) if ok else None)
            files.pop('out', None)
        for k, vs in files.items():
            for v, t in vs:
                print('== %s version %s' % (k, v))
                print(t)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
