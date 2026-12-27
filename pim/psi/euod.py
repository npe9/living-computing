#!/usr/bin/env python3
"""EUODHILOS, the reasoning assistant system (IFS No.28, `solver-prover/
simpos/euod.tar.Z`, ICOT/Fujitsu IIAS 1992): an ESP application for SIMPOS
alone (docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/euod.py compile
        the 12 held .esp files, in INSTALL 3's catalogue order, compiled
        by psi/espc.py into the package `euodhilos`; the dropped, failed
        and refused items listed
    python3 -I psi/euod.py run [--upto STAGE] [--png DIR] [--report]
        "EUODHILOS" from the system menu, then the session (SESSION
        below); prints where it stopped (--report: one JSON line, for
        psi/test_euod.py; --png DIR: a screen per stage, euod_N_STAGE.png)

Third-party files: the archive (docs/nonlocal/ifs/solver-prover/simpos/
euod.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'solver-prover/simpos/euod.tar.Z'
PACKAGE = 'euodhilos'                       # INSTALL 1 (HELD)
# INSTALL 3's catalogue input, in its order (HELD)
CATALOGUE = ('BUP', 'CALC', 'DB', 'DEF', 'PROOF', 'RULED', 'WFFED')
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
    """the member's text, with REPAIRS applied (each asserted to apply once)"""
    import espc
    t = espc.esplex.decode(archive()[member])[0].replace('\x00', '')
    for (m, line, old, new) in REPAIRS:
        if m == member:
            lines = t.split('\n')
            assert lines[line - 1] == old, (member, line, lines[line - 1])
            lines[line - 1] = new
            t = '\n'.join(lines)
    for m, old, new in ADDITIONS:
        if m == member:
            assert t.count(old) == 1, (member, old)
            t = t.replace(old, old + new)
    return t


# Held-source defects a compiler cannot read past, each repaired here (OURS,
# FINDING: the 1992 compiler's output of these classes is not held, so it
# is not known how they were built; the defects are in the archive's text):
#   - DEF/def.esp:97 `end` with no period before `class
#     ras_with_font_key_assignment`: without it espc drops ras_axiom_editor
#     and ras_with_font_key_assignment (the census's "missing" class);
#   - DEF/def.esp:887 and WFFED/wffed2.esp:1652 `!` followed by a goal with
#     no comma (as_special_pr get_print_lines2/4, kk_undo kmelt1/3).
REPAIRS = (
    ('DEF/def.esp', 97, 'end', 'end.'),
    ('DEF/def.esp', 887, '            ( R = 0,!', '            ( R = 0,!,'),
    ('WFFED/wffed2.esp', 1652, '            ; vector_element(L,0,E1),string(E1,L1,8)),!',
     '            ; vector_element(L,0,E1),string(E1,L1,8)),!,'),
)
# The ten-key pad (2026-12-27).  The held window has its keys' command,
# `:command(Window,Code,insert_tenkey,1)` (DEF/def.esp:434-448: the code the
# theory's key assignment gives the key), and the held editor the method,
# insert_tenkey/1 (:463-470).  What asked the window is SIMPOS's, not held;
# the stand-in's getl/2 runs an editor command for a key only when
# set_key_assign/4 bound it (pmacs_window.esp line_key/5).  So the window
# binds the ten-key's keys when it is given its assignment, and the editor's
# tenkey/1 asks the window, then inserts.  INFERENCE from the held pair; the
# wiring OURS, in this package only
ADDITIONS = (
    ('DEF/def.esp', ':set_key_assign(Window,Key_assign):-\n    Window!key_assign:=Key_assign, !;\n\nend.\n\n'
     'class ras_pmacs_editor has\n\nnature  standard_editor;\n\ninstance\n',
     '\n:tenkey(Editor):-\n    Window = Editor!window,\n'
     '    :command(Window,Window!insert_code,insert_tenkey,1),\n    :insert_tenkey(Editor), !;\n'),
    # the sheet of thought binds the middle button itself (mouse#m the
    # discharge click, mouse#mm a menu: PROOF/proof1.esp:1121-1122, HELD), so
    # its window owns it, as KWIC's output window does (OURS place)
    ('PROOF/proof1.esp', '    Obj!window:=Swindow,\n    :move_to_activate(#ras_window_utility,Swindow),\n',
     '    :own_middle(#coordinator,Swindow,m), :own_middle(#coordinator,Swindow,mm),\n'),
    # the calculator's icon is read with read/2 (read_icon/2, :58-63, HELD) and
    # its natures (with_margin, with_border, as_output, as_mouse_input,
    # inferior_window) have none here: as as_input's (INFERENCE; body OURS, in
    # this class: a second primary in the shared mixin would read twice)
    ('CALC/calc.esp', 'attribute   icon_list,\n            icon_image;\n',
     '\n:read(Obj,Code):-\n    :get(Obj!buffer,{_,Code,_,_,_}), !;\n'),
    ('DEF/def.esp', 'class ras_pmacs_window has\n\nnature  pmacs_window;\n\ninstance\n',
     '\nafter:set_key_assign(Window,_):-\n    ' + ',\n    '.join(
         ':set_key_assign(Window,keypad#"%s",tenkey,[])' % k for k in '0123456789') + ', !;\n'),
)
# The classes the archive lacks, RECONSTRUCTED (labelled in each file's
# head), compiled into the package with the held ones, after them
RECONSTRUCTED = os.path.join(HERE, 'euod_esp')


def sources():
    """the .esp members INSTALL 3 catalogues (`BUP>*.esp, CALC>*.esp, ...`),
    directory by directory in its order, each directory's files by name"""
    a = archive()
    return [n for d in CATALOGUE for n in sorted(a) if n.startswith(d + '/') and n.endswith('.esp')]


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        for f in sorted(os.listdir(RECONSTRUCTED)):
            if f.endswith('.esp'):
                with open(os.path.join(RECONSTRUCTED, f), 'rb') as fh:
                    d, nerr = espc.parse_text(espc.esplex.decode(fh.read())[0], f)
                assert not nerr and not espc.source_refusals(d, f), f
                defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


HOME = '>sys>user>pmpsi>euod'                      # the "ras" directory (OURS place, under me:)
DEFINE = '"ras"   := [ "me:euod" ]'                 # INSTALL 2 (HELD name, OURS place)
MENU_ITEM = '{"EUODHILOS", euodhilos}'              # INSTALL 2 (HELD item and class name)
FONTS = ('font.font', 'icon.font', 'ifr_icon.font', 'key_font.font')


def login_com_text(held, calculator=False):
    """this session's login.com (INSTALL 2): the define after the held last
    one, `package :- euodhilos.` for the held `package :- user.`, the item
    after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    pkg = 'package :- user .'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    assert held.count(pkg) == 1, 'login.com: the package line moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    held = held.replace(pkg, 'package :- %s .' % PACKAGE)
    items = MENU_ITEM + (',\n           ' + CALC_ITEM if calculator else '')
    return held.replace(anchor, anchor + ',\n           ' + items)


def place_file(m, path, name, data):
    """the bytes DATA placed as PATH>NAME version 1 (a binary file, as
    fuzclust.place_font places a font; OURS)"""
    import kl0 as K
    import simpos_fs as FS
    import txtstrct
    d = txtstrct.directory(m, path)
    FS.PLACED[path + '>' + name] = data
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s>%s.1' % (path, name)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def f822_of(data):
    """The held .font DATA (the archive's Font/*.font, "in PSI-II font file
    format", INSTALL 4, HELD) as an f822 font for the device model
    (winfb.Font).  The layout, MEASURED on the four held files (each
    accounts for its size exactly, icon.font with 206 bytes over): 16
    32-bit header words, w2 records in strip A (w3 dots wide), then w5 in
    strip B (w6 wide), both w4 rows; 8-word records (code, x, y, w, h,
    bias, 0, 0), x counted in the record's own strip; then strip A's rows,
    strip B's, each row a whole number of 16-bit words.  This is not
    GRAPE's layout (fuzclust.f822_of: w0 rows).  OURS: a conversion of the
    layout only (the strips stacked, as fuzclust.f822_of stacks them);
    the records and every dot are the held file's."""
    import struct
    w = struct.unpack('>16I', data[:64])
    na, wa, rows, nb, wb = w[2], w[3], w[4], w[5], w[6]
    rec = struct.unpack('>%dI' % (8 * (na + nb)), data[64:64 + 32 * (na + nb)])
    recs = [list(rec[8 * i:8 * i + 8]) for i in range(na + nb)]
    off = 64 + 32 * (na + nb)
    strips = []
    for wid in (wa, wb):
        stride = (wid + 15) // 16 * 2
        strips.append((wid, off, stride))
        off += rows * stride if wid else 0
    assert off <= len(data), 'f822_of: the strips run past the file'
    width = max(1, wa, wb)
    wpr = (width + 15) // 16
    bitmap, out = [], []
    for k, (wid, o, stride) in enumerate(strips):
        for j in range(rows if wid else 0):
            v = int.from_bytes(data[o + j * stride:o + (j + 1) * stride], 'big')
            v <<= wpr * 16 - stride * 8
            bitmap += [(v >> (16 * (wpr - 1 - i))) & 0xffff for i in range(wpr)]
    nstrip = 2 if wb else 1
    for i, (code, x, y, gw, gh, bias, _a, _b) in enumerate(recs):
        band = 0 if i < na else rows
        out.append([code & 0xffff, x, y + band, gw, gh, bias, 0, 0])
    tall = max([r[4] for r in out] or [1])
    wide = max([r[3] for r in out] or [1])
    head = [0xf822, tall, tall, tall, len(out), width, rows * nstrip] + [0] * 6 + \
        [wide, tall, 0, wide] + [0] * 4
    words = head + [x for r in out for x in r] + bitmap
    return struct.pack('>%dH' % len(words), *words)


def install(m, calculator=False):
    """INSTALL 1-4 on machine M; CALCULATOR: with its menu item"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:                                    # 1, 3: the package, catalogued and saved
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    f = chal.file_entry(m, 'login.com')             # 2
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes()), calculator))
    mendels.install_fonts(m)
    for name in FONTS:                              # README: the Font directory
        place_file(m, HOME + '>Font', name, f822_of(archive()['Font/' + name]))
    txtstrct.directory(m, HOME + '>THEORY')         # README: THEORY (no theory data held)
    import kl0 as K
    # `THEORY>...` with no `ras:` (`print`'s saved_syntax, DEF/def.esp:792;
    # PROOF/proof2.esp:2952) is read in the user's home directory: the held
    # code takes it for the `ras` directory (INFERENCE), here me:euod by our
    # own choice, so home has the same THEORY entered (2026-12-27, OURS)
    import simpos_tools as ST
    me, theory = (ST.directory(m, d) for d in (FS.ME, HOME + '>THEORY'))
    m.set_slot(me, 'entries', K.Cons(K.Vec([K.Str('THEORY'), theory]), m.get_slot(me, 'entries')))
    # `:disable_abort_key(W)`, `:disable_help_key(W)` (ras_with_soft_keyboard_
    # input process/2, DEF/def.esp:2253-2255 "added by kyoko", HELD USAGE):
    # the two keys come as codes, not as SIMPOS's abort and help.  INFERENCE;
    # nothing here takes them away from a program, so no body (OURS)
    for n in ('disable_abort_key', 'disable_help_key'):
        m.models[('simpos##superior_window', 'instance', n, 1)] = lambda m: m.proceed()
    dotted_names(m)
    # the inside unit default of EUODHILOS's SIMPOS: the font's cell
    # (basic_window.esp font_cell_units, INFERENCE from the held code)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'font_cell_units', K.Atom('on'))
    # SIMPOS two_three_tree (psi/two_three_tree.py, shared with KWIC and CIL):
    # the sheet's rule index, PROOF/proof2.esp:1203-1209, :1448
    import two_three_tree
    two_three_tree.install(m)
    # the right button is a window's input, mouse#r (basic_window.esp
    # right_button): the rule editor's and the sheet's from-click
    m.set_slot(K.ClassRef('simpos##basic_window'), 'right_button', K.Atom('on'))
    # symbolizer get_atom/3, the rule editor's window names (ruled1.esp:967-969
    # get_window_name/2: `:name(W,Name0), :get_atom(#symbolizer,Name,Name0)`).
    # PRINTED (ESPtex.tar.Z program-e.tex:6748-6753): get_atom gives the
    # atom of the string and fails if there is none, enter_atom makes one.
    # Modelled as kl0's enter_atom/3 (INFERENCE): the names the editor reads
    # (rule_window, name_window, icon_window, condition_window) are atoms of
    # its own code, so they exist; the failing branch is not modelled.
    K.SIMPOS_MODELS.setdefault(('simpos##symbolizer', 'class', 'get_atom', 3), K.Machine.symbolizer_enter_atom)
    # the process's default package: login.com's `package :- euodhilos .`
    # (INSTALL 2; login_com_text above).  The theory's generated parser,
    # unparser and fb classes (BUP/bup.esp:1100-1123 write `nature
    # unparser_algorithm, ...` unqualified) are catalogued into it, so they
    # find the held euodhilos## classes (bup.esp:1994 unparser_algorithm,
    # :12 kk_fb_parser).  The stand-in login does not read that line and
    # process.esp's get_package/2 answers `user`; here it answers the
    # login.com package (INFERENCE: a logged-in process's default package
    # is login.com's, the 5.0 Librarian title `librarian 49 ( default:
    # user )` with the held login.com's `package :- user .`, librarian.md
    # §2.4).
    K.SIMPOS_MODELS[('simpos##process', 'instance', 'get_package', 2)] = default_package
    K.SIMPOS_MODELS[(PACKAGE + '##kk_qsort', 'class', 'quick_sort', 3)] = quick_sort
    # 2026-12-27, `print` in SYNTAX's menu (DEF/def.esp:800-918)
    paper = PACKAGE + '##hardcopy_use'
    K.SIMPOS_MODELS[(paper, 'instance', 'get_inside_size', 3)] = paper_size
    K.SIMPOS_MODELS[(paper, 'instance', 'write_lines', 2)] = paper_write_lines
    K.SIMPOS_MODELS[(paper, 'instance', 'write_line', 2)] = paper_write_line
    K.SIMPOS_MODELS[(PACKAGE + '##euodhilos_theory', 'class', 'directory', 2)] = theory_names
    K.SIMPOS_MODELS[(PACKAGE + '##euodhilos_theory', 'class', 'make_theory_directory', 2)] = \
        make_theory_directory


def default_package(m):
    """process get_package(P, ^Package): login.com's package (install())"""
    import kl0 as K
    return m.proceed() if m.unify(m.x[0], K.Atom(PACKAGE)) else m.fail()


def dotted_names(m):
    """`syntax..` read as `syntax` on machine M: the held generator reads
    the theory's syntax as "ras:THEORY>Name>syntax.." (BUP/bup.esp:376,
    DEF/def.esp:792) after save_syntax/1 has written "ras:THEORY>Name>
    syntax" (DB/db1.esp:1180).  A file name is an identifier, an extension
    and a version (TR-524 PDF p9, PRINTED), "If only an identifier and an
    extension are specified in opening a file, its latest version is
    retrieved"; so `syntax..` is the identifier syntax with the extension
    and the version empty, the latest version (INFERENCE).  kl0's fs_walk
    reads `x..` as a name of its own.  For this session only (OURS, M
    flagged): a path component ending `..` is walked as the identifier.
    It belongs in kl0.py fs_walk, another agent's file while this is
    written (2026-12-10); an open item of psi/readme/euod.md."""
    import kl0 as K
    if not getattr(K.Machine.fs_walk, 'euod_dotted', False):
        plain = K.Machine.fs_walk

        def fs_walk(self, node, rest):
            if rest and getattr(self, 'euod_dotted', False):
                rest = '>'.join(c[:-2] if c.endswith('..') and len(c) > 2 and not c.endswith('...')
                                else c for c in rest.split('>'))
            return plain(self, node, rest)
        fs_walk.euod_dotted = True
        K.Machine.fs_walk = fs_walk
    m.euod_dotted = True


def _theory_dir(m):
    import kl0 as K
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    d = m.fs_lookup(root, 'ras:THEORY', 0)
    if d is None:
        raise K.Refusal('simpos', 'euodhilos: ras:THEORY not found')
    return d


def theory_names(m):
    """:directory(#euodhilos_theory, ^Names) -- the names of the
    directories in ras:THEORY, as strings (OURS, euod_esp/euodhilos.esp)"""
    import kl0 as K
    out = []
    t = K.deref(m.get_slot(_theory_dir(m), 'entries'))
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        if K.deref(e.args[1]).cid == 'simpos##directory':
            out.append(K.Str(K.deref(e.args[0]).text))
        t = K.deref(t.args[1])
    lst = K.NIL
    for x in reversed(sorted(out, key=lambda x: x.text)):
        lst = K.Cons(x, lst)
    return m.proceed() if m.unify(m.x[0], lst) else m.fail()


def quick_sort(m):
    """:quick_sort(#kk_qsort, List, ^Sorted) -- the lost app class
    (euod_esp/kk_qsort.esp, its callers and labels): Sorted is List in
    ascending order, a string by its character codes, an atom by its name
    (INFERENCE from the name and DEF/def.esp:2397; the order OURS), a
    duplicate kept.  Anything else in the list refuses."""
    import kl0 as K
    out = []
    t = K.deref(m.x[0])
    while isinstance(t, K.Cons):
        x = K.deref(t.args[0])
        if isinstance(x, K.Str):
            key = tuple(x.codes())
        elif isinstance(x, K.Atom):
            key = tuple(ord(c) for c in x.name)
        else:
            raise K.Refusal('simpos', 'kk_qsort quick_sort/3 of %r (not a string or atom)' % (x,))
        out.append((key, x))
        t = K.deref(t.args[1])
    if t is not K.NIL:
        raise K.Refusal('simpos', 'kk_qsort quick_sort/3: not a list')
    lst = K.NIL
    for _k, x in reversed(sorted(out, key=lambda kx: kx[0])):
        lst = K.Cons(x, lst)
    return m.proceed() if m.unify(m.x[1], lst) else m.fail()


def make_theory_directory(m):
    """:make_theory_directory(#euodhilos_theory, Name) -- ras:THEORY>Name
    made (OURS, euod_esp/euodhilos.esp)"""
    import kl0 as K
    name = K.deref(m.x[0])
    if not isinstance(name, K.Str):
        raise K.Refusal('simpos', 'make_theory_directory/2 of %r' % (name,))
    d = _theory_dir(m)
    if m.fs_walk(d, name.text) is None:
        full = K.deref(m.get_slot(d, 'full_name')).text
        sub = K.new_instance(m.lib, 'simpos##directory', m)    # at run time: no m.reset
        m.set_slot(sub, 'name', K.Str(name.text))
        m.set_slot(sub, 'full_name', K.Str(full + '>' + name.text))
        m.set_slot(sub, 'entries', K.NIL)
        m.set_slot(sub, 'parent', d)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name.text), sub]), m.get_slot(d, 'entries')))
    return m.proceed()


# The window the held `print` writes a page into (hardcopy_use, DEF/def.esp:
# 781-787), for that class only.  INFERENCE from the held caller, as_special_
# pr (:860-918): it calls the inside size `Colums, Lines`, counts a line of
# Length codes as Length / Colums lines, writes `:write_lines(W,Line),
# :write_line(W,"")` for each and prints the window when Lines are full.  So
# the size is in characters, a line too long goes on on the next, and
# write_line/2 ends the line.  The shared stand-ins answer dots and end no
# line (psi/readme/sum.md, open decision 2: not changed for every program).
def paper_cells(m, w):
    """(columns, lines) of the window W"""
    import kl0 as K
    import windev
    f = K.deref(m.get_slot(w, 'window_font'))
    cw, ch = [K.deref(m.get_slot(f, k)) for k in ('width', 'height')] if isinstance(f, K.Instance) else \
        windev.cell_of(windev.winfb.test_11())
    return K.deref(m.get_slot(w, 'w')) // cw, K.deref(m.get_slot(w, 'h')) // ch


def paper_size(m):
    """:get_inside_size(W, ^Colums, ^Lines) of hardcopy_use -- above"""
    import kl0 as K
    c, n = paper_cells(m, K.deref(m.x[2]))
    return m.proceed() if m.unify(m.x[0], c) and m.unify(m.x[1], n) else m.fail()


def paper_put(m, ends):
    """the string at the window's cursor, a line too long gone on on the
    next; ENDS: the cursor then at the start of the next line"""
    import kl0 as K
    codes, w = K.deref(m.x[0]).codes(), K.deref(m.x[1])
    cols, _n = paper_cells(m, w)
    rows, t = {}, K.deref(m.get_slot(w, 'text_rows'))
    while isinstance(t, K.Cons):
        row = K.deref(t.args[0])
        cs, u = [], K.deref(K.deref(row.args[1]).args[0])
        while isinstance(u, K.Cons):
            cs.append(K.deref(u.args[0]))
            u = K.deref(u.args[1])
        rows[K.deref(row.args[0])] = cs
        t = K.deref(t.args[1])
    col, r = K.deref(m.get_slot(w, 'col')), K.deref(m.get_slot(w, 'row'))
    for c in codes:
        if c == 10 or col == cols:
            col, r = 0, r + 1
        if c != 10:
            row = rows.setdefault(r, [])
            row += [0x2121] * (col - len(row))
            row[col:col + 1] = [c]
            col += 1
    if ends:
        col, r = 0, r + 1

    def lst(xs):
        out = K.NIL
        for x in reversed(xs):
            out = K.Cons(x, out)
        return out
    m.set_slot(w, 'text_rows', lst([lst([k, lst(v)]) for k, v in rows.items()]))
    m.set_slot(w, 'col', col)
    m.set_slot(w, 'row', r)
    return m.proceed()


def paper_write_lines(m):
    """:write_lines(W, S) of hardcopy_use -- above"""
    return paper_put(m, False)


def paper_write_line(m):
    """:write_line(W, S) of hardcopy_use -- above"""
    return paper_put(m, True)


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'euod_item': (977, 637),
    'new': (60, 28),                # the LOGIC menu's ** new ** (euod_2_euod.png)
    'syntax': (45, 309),
    'inference_rule': (80, 325),
    'sheet': (100, 389),
    'rule_imp_e': (240, 746),       # >E in the rule menu (euod_24_forward.png)
    'sheet_a': (145, 715),          # [A] on the sheet (euod_23_assume_ab.png)
    'sheet_ab': (210, 715),         # [A>B]
    # the COMMAND menu opens at the mouse, its first item 28 dots down
    'input_assumption2': (415, 743),
    'sheet_right': (300, 715),      # the first proof line, right of [A] (euod_22_assume_a.png)
    'input_assumption': (415, 528), # the sheet's COMMAND menu (euod_22_assume_a.png)
    'sheet_text': (300, 500),       # inside the sheet of thought (euod_21_sheet_new.png)
    'proof_new': (150, 128),        # the proof name menu's ** new ** (euod_20_sheet.png)            # the function menu's SHEET_OF_THOUGHT (euod_4_name.png)
    # the rule name menu's first item (position(250,100), ruled2.esp:307)
    'rule_new': (310, 128),
    'rule_name': (600, 570),
    'rule_premise': (600, 625),
    'rule_premise2': (620, 625),    # right of the first premise: after_node
    'rule_conclusion': (600, 648),  # the row under the line (text row 4)
    'rule_save': (703, 541),        # the icon window's save (cylinder)
    'input_text': (550, 650),       # the INPUT window ask_what_with_default opens            # the function menu's SYNTAX (euod_4_name.png)
    'syntax_text': (600, 200),      # inside SYNTAX's text pane (euod_5_syntax.png)
    'save': (288, 31),              # SYNTAX's menu: save, make, test (euod_5_syntax.png)
    'make': (354, 31),
    'test': (420, 31),
    # inside the Syntax_Test window (size(600,350), position(250,0),
    # def.esp:624; the click brings the keys to it, OURS as for the name)
    'test_text': (550, 300),
}
# The syntax typed: the 1989 slides' example (89jSLD11.pdf p105, 構文記述,
# PRINTED), line for line, with two changes (OURS): the implication sign
# "⊃" is typed ">" (the printed sign is not on the keyboard; EUODHILOS
# makes such symbols with its font editor and software keyboard, README),
# and the rows the slide elides (its "⋮" after `formula3 --> basic_formula;`)
# are two rules for basic_formula, the letters A and B of the slide's own
# example string "A&(A⊃B)" (p105, 文字列表現); and the last rule and the
# operator line end in "." where the slide has ";": the generator reads the
# file as two terms with gett/2, the rules (joined by ";") and then the
# `operator` declaration (read_initiate/3 BUP/bup.esp:332-353,
# gen_struct/2 :529-541, gen_symdat/2 :899; INFERENCE that a term ends
# with "." as the held key_as file is written, putt/2 then ".",
# DB/db3.esp:388-389).
SYNTAX = ['formula --> formula, ">", formula1;',
          'formula --> formula1;',
          'formula1 --> formula1, "|", formula2;',
          'formula1 --> formula2;',
          'formula2 --> formula2, "&", formula3;',
          'formula2 --> formula3;',
          'formula3 --> "(", formula, ")";',
          'formula3 --> "~", formula3;',
          'formula3 --> basic_formula;',
          'basic_formula --> "A";',
          'basic_formula --> "B".',
          'operator ">", "|", "&", "~".']
def _write_at(pos, text):
    """script lines: point at POS in the rule window and write TEXT there
    (ruled1.esp:975-985 rule_point_to on mouse#l, then key#cr
    execute_command/1 :1089-1099, "expression>" and the text).  The first
    click selects the window again after the INPUT window (OURS, as
    observed), the second points; the click on INPUT brings it the keys."""
    return ['click l %d %d' % pos, 'quiet', 'click l %d %d' % pos, 'quiet', 'key enter', 'quiet',
            'click l %d %d' % POS['input_text'], 'quiet', 'type ' + text, 'key enter', 'quiet']


SESSION = [('new', ['click l %d %d' % POS['new'], 'quiet']),
           ('name', ['click l 400 260', 'quiet', 'type pred', 'key enter', 'quiet']),
           ('syntax', ['click l %d %d' % POS['syntax'], 'quiet']),
           ('type_syntax', ['click l %d %d' % POS['syntax_text'], 'quiet'] +
            [x for ln in SYNTAX for x in ('type ' + ln, 'key enter')] + ['quiet']),
           ('save', ['click l %d %d' % POS['save'], 'quiet']),
           ('make', ['click l %d %d' % POS['make'], 'quiet']),
           # test (DEF/def.esp:717-722 test_parser/1 -> ras_syntax_test,
           # :609-675): "Input an expression", the p105 example string
           # (⊃ typed as ">", as in the syntax); "Input its syntax", an
           # empty line: every nonterminal it parses as (test_it/3 :655-657)
           ('test', ['click l %d %d' % POS['test'], 'quiet']),
           ('expression', ['click l %d %d' % POS['test_text'], 'quiet', 'type A&(A>B)', 'key enter', 'quiet']),
           ('all_syntax', ['key enter', 'quiet']),
           # "exit" ends the test loop (test_loop/2 :646), then the next
           # function of the p106 menu
           ('test_exit', ['type exit', 'key enter', 'quiet']),
           # the first click selects the function menu's window (it was
           # not the selected one), the second chooses the item (OURS, as
           # observed: one click reaches has_been_selected/1 only)
           ('inference_rule', ['click l %d %d' % POS['inference_rule'], 'quiet',
                               'click l %d %d' % POS['inference_rule'], 'quiet']),
           ('rule_new', ['click l %d %d' % POS['rule_new'], 'quiet']),
           ('rule_name', ['click l %d %d' % POS['rule_name'], 'quiet', 'click l %d %d' % POS['input_text'], 'quiet', 'type >E', 'key enter', 'quiet']),
           ('premise1', _write_at(POS['rule_premise'], 'A')),
           ('premise2', _write_at(POS['rule_premise2'], 'A>B')),
           ('conclusion', _write_at(POS['rule_conclusion'], 'B')),
           ('rule_save', ['click l %d %d' % POS['rule_save'], 'quiet', 'click l %d %d' % POS['rule_save'], 'quiet']),
           ('sheet', ['click l %d %d' % POS['sheet'], 'quiet', 'click l %d %d' % POS['sheet'], 'quiet']),
           ('sheet_new', ['click l %d %d' % POS['proof_new'], 'quiet']),
           ('assume_a', ['click l %d %d' % POS['sheet_text'], 'quiet', 'key enter', 'quiet',
                         'click l %d %d' % POS['input_assumption'], 'quiet',
                         'click l %d %d' % POS['input_text'], 'quiet', 'type A', 'key enter', 'quiet']),
           # the first click selects the sheet again after the INPUT window
           ('assume_ab', ['click l %d %d' % POS['sheet_right'], 'quiet', 'click l %d %d' % POS['sheet_right'], 'quiet',
                          'key enter', 'quiet',
                          'click l %d %d' % POS['input_assumption2'], 'quiet',
                          'click l %d %d' % POS['input_text'], 'quiet', 'type A>B', 'key enter', 'quiet']),
           # 前向き導出 (p107): the left click only selects the sheet again after
           # the INPUT window; the right button marks each premise (from-click,
           # proof1.esp:1120); RETURN derives (deduce_forward, proof2.esp:3088)
           ('forward', ['click l %d %d' % POS['sheet_text'], 'quiet',
                        'click r %d %d' % POS['sheet_a'], 'quiet',
                        'click r %d %d' % POS['sheet_ab'], 'quiet', 'key enter', 'quiet']),
           # 規則を指定 (⊃E) (p107): the rule menu's INFERENCE_RULE column
           ('apply_rule', ['click l %d %d' % POS['rule_imp_e'], 'quiet'])]
# 2026-12-27: `print` in SYNTAX's menu (held syntax_print, DEF/def.esp:800-
# 918): the menu WHICH?, current_buffer, then saved_syntax; a page each,
# through the printer's spooler (psi/readme/spooler.md)
PRINT = [('print', ['click l 612 31', 'quiet']),
         ('print_buffer', ['click l 700 59', 'quiet', 'quiet']),
         ('print_menu2', ['click l 612 31', 'quiet']),
         ('print_saved', ['click l 700 75', 'quiet', 'quiet', 'quiet'])]
# the held file printer kk_print (WFFED/wffed2.esp:1046-1125; no held code
# sends to it), from the debugger: the saved syntax with its header
LISTING = [('debugger', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet',
                         'click l 730 589', 'quiet']),
           ('listing', [('text', ':print(#euodhilos##kk_print,"ras:THEORY>pred>syntax",full).'), 'key enter',
                        'quiet', 'quiet', 'quiet'])]


# ---- the route p107: the rest of the slides' p107 (思考シート上の操作)
# The syntax has p107's letters C, D and E too (OURS: basic_formula rows
# more), so that its last figure is run letter for letter.  p107 prints no
# name for the rules [B]/C and C [D]/E: `r1` and `r2` are OURS.  The
# letters are the rules' own constants, as in >E (a metasymbol is a
# nonterminal named meta_*, DB/db1.esp:816-818, which the slides' syntax
# does not show).
SYNTAX_P107 = SYNTAX[:-2] + ['basic_formula --> "%s";' % c for c in 'BCD'] + \
    ['basic_formula --> "E".', SYNTAX[-1]]


def _l(pos, n=1):
    return ['click l %d %d' % pos, 'quiet'] * n


def _r(pos):
    return ['click r %d %d' % pos, 'quiet']


def _rule(tag, name, premises, conclusion):
    """the stage: a rule written and saved (as rule_new to rule_save); the
    clicks before the name only select the name menu and the new window"""
    out = _l(POS['rule_new'], 2) + _l(POS['rule_name'], 2) + _l(POS['input_text']) + \
        ['type ' + name, 'key enter', 'quiet']
    for pos, x in zip((POS['rule_premise'], POS['rule_premise2']), premises):
        out += _write_at(pos, x)
    return 'rule_' + tag, out + _write_at(POS['rule_conclusion'], conclusion) + _l(POS['rule_save'], 2)


def _assume(x, text, y=715, select=1):
    """[TEXT] written on the sheet at (X, Y): the to-click, RETURN,
    `assumption` in the COMMAND menu at the mouse, the text in INPUT"""
    return _l((x, y), 1 + select) + ['key enter', 'quiet'] + _l((x + 115, y + 28)) + \
        _l(POS['input_text']) + ['type ' + text, 'key enter', 'quiet']


def _pick(x, row, y=715):
    """the ROWth rule of the INFERENCE_RULE column, the rule menu opened
    with the mouse at (X, Y)"""
    return _l((x + 30, y + 31 + 16 * row - 5))


def _search_input(x, y=715):
    """search_rule(input) of the COMMAND column, as _pick"""
    return _l((x + 822, y + 62))


RULE_ROWS = ('>E', '&I', 'r1', 'r2')       # the menu's order: kk_qsort's, by JIS code
MODE_ICON, COPY_ICON = (300, 402), (340, 402)       # the sheet's 6th and 7th icons
P107 = [(n, x) for n, x in SESSION if n in ('new', 'name', 'syntax')] + [
    ('type_syntax', _l(POS['syntax_text']) +
     [x for ln in SYNTAX_P107 for x in ('type ' + ln, 'key enter')] + ['quiet']),
    ('make', _l(POS['make'])),
    ('inference_rule', _l(POS['inference_rule'], 2)),
    _rule('imp_e', '>E', ('A', 'A>B'), 'B'),
    _rule('and_i', '&I', ('A', 'B'), 'A&B'),
    _rule('r1', 'r1', ('B',), 'C'),
    _rule('r2', 'r2', ('C', 'D'), 'E'),
    ('sheet', _l(POS['sheet'], 2)),
    # 後ろ向き導出: A&B, the backward arrow, the from-click, RETURN, &I
    ('back_sheet', _l(POS['proof_new'])),
    ('back_goal', _assume(300, 'A&B', y=500, select=0)),
    ('back_menu', _l(MODE_ICON, 2) + _r((148, 715)) + ['key enter', 'quiet']),
    ('backward', _pick(148, RULE_ROWS.index('&I'))),
    # 補間導出: the goal A&B, still the backward arrow, RETURN, 規則を探索
    # search_rule(input), "Input expressions to be deduced>" A and B: the
    # held search finds &I
    ('inter_goal', _l(POS['proof_new'], 2) + _assume(300, 'A&B', y=500, select=0)),
    ('inter_ask', _l(POS['sheet_text']) + _r((148, 715)) + ['key enter', 'quiet'] + _search_input(148)),
    ('inter_back', _l(POS['input_text']) + ['type A', 'key enter', 'type B', 'key enter', 'key enter',
                                            'quiet']),
    # and from the other side (the forward arrow again): A and B
    # from-clicked, search_rule(input), "conclusion expression>" A&B
    ('inter_premises', _l(POS['proof_new'], 2) + _assume(300, 'A', y=500, select=0) + _assume(300, 'B')),
    ('inter_ask2', _l(MODE_ICON, 2) + _r((145, 715)) + _r((200, 715)) + ['key enter', 'quiet'] +
     _search_input(200)),
    ('interpolated', _l(POS['input_text']) + ['type A&B', 'key enter', 'quiet']),
    # 証明断片の結合・分離: the two fragments
    ('join_sheet', _l(POS['proof_new'], 2)),
    ('join_left', _assume(300, 'A', y=500, select=0) + _assume(300, 'A>B') + _l(POS['sheet_text']) +
     _r(POS['sheet_a']) + _r(POS['sheet_ab']) + ['key enter', 'quiet'] +
     _pick(210, RULE_ROWS.index('>E'))),
    ('join_c', _assume(450, 'B') + _l(POS['sheet_text']) + _r((276, 715)) + ['key enter', 'quiet'] +
     _pick(276, RULE_ROWS.index('r1'))),
    ('join_d', _assume(450, 'D')),
    ('join_right', _l(POS['sheet_text']) + _r((265, 715)) + _r((386, 715)) + ['key enter', 'quiet'] +
     _pick(386, RULE_ROWS.index('r2'))),
    # Bで結合: the to-click on [B], the from-click on B, copy -> move, RETURN
    # (execute_move, PROOF/proof2.esp:3200-3216: connect/4)
    ('join_marks', _l(POS['sheet_text']) + _l((276, 659)) + _r((189, 715)) + _l(COPY_ICON)),
    ('joined', ['key enter', 'quiet']),
    # Bで分離: the from-click on B in the tree, the to-click left of it,
    # still move, RETURN (execute_move: delete_tree/4 leaves [B], insert/5)
    ('separate_marks', _l((112, 715), 1) + _r((189, 659))),
    ('separated', ['key enter', 'quiet']),
]
# ---- FGCS'88 demonstration 6A (2026-12-27): the finished desktops, PRINTED in
# docs/nonlocal/lit/fgcs/1988/FGCS88jp-demo/88jDEMO06a.pdf, folios 6A-3 and
# 6A-4.  The symbols are the held font's own (Font/font.font, codes 0x100
# on, read off its glyphs); a file or a string of a theory holds the codes.
from fgcs88_demo6a import (  # noqa: E402
    SYMBOLS, KEYPAD, KEYPAD_DYNAMIC, INTU_TYPE_PRINTED, INTU_TYPE_REST, INTU_TYPE_RULES,
    INTU_TYPE_REWRITING, HOARE_PRINTED, HOARE_REST, HOARE_RULES, HOARE_REWRITING, HOARE_AXIOMS,
    HOARE_SCHEMA, HOARE_PROOF, DYNAMIC_PROOF, INTU_TYPE_PROOF, DYNAMIC_PRINTED, DYNAMIC_REST, DYNAMIC_AXIOMS, DYNAMIC_LEAF, DYNAMIC_RULES,
    DYNAMIC_REWRITING, CALC_PRINTED, INTU_TYPE_TREE)


def keypad_code(key):
    import espc
    return espc.MODIFIED_BASE['keypad'] + ord(key)


def typed(text):
    """script lines that type TEXT: a symbol by its ten-key"""
    out = []
    for ch in text:
        if ch in KEYPAD or ch in KEYPAD_DYNAMIC:
            out.append(('pad', KEYPAD.get(ch) or KEYPAD_DYNAMIC[ch]))
        elif out and out[-1][0] != 'pad':
            out[-1] = ('text', out[-1][1] + ch)
        else:
            out.append(('text', ch))
    return out


def symbol_codes(text):
    """TEXT's codes, a symbol the held font's, a line's end 0x000a"""
    import espc
    return [SYMBOLS[c] if c in SYMBOLS else 0x0a if c == '\n' else espc.jis_code(c) for c in text]


def symbol_text(codes):
    """the codes back as text"""
    import knov
    back = {v: k for k, v in SYMBOLS.items()}
    return ''.join(back[c] if c in back else knov.jis_text([c]) for c in codes)


def theory_texts(rules, rewriting, axioms=(), keypad=None, **files):
    """{file name: text} of a theory, in the held programs' file formats
    (DB/db1.esp read_data/4 :452, :1520; read_side_condition/2,
    DB/db3.esp:980, an empty line for none)"""
    # save_key_assign/1, DB/db3.esp:382: [{code, key}..] by putt/2, then `.`
    # The page's pad has `-`, `,`, `.` and Π (its enter) too; the backquote's
    # key, which the font has no glyph for, the font's own left quote (OURS)
    import espc
    keys = [(symbol_codes(c)[0], keypad_code(k)) for c, k in (keypad or KEYPAD).items()] + \
        [(espc.jis_code(c), keypad_code(c)) for c in '-,.'] + \
        [(0x20a, espc.KEY_CODES['enter']), (0x2146, espc.jis_code('`'))]
    files['key_as'] = '[%s].' % ','.join('{%d,%d}' % k for k in keys)
    if rules:
        files['inference_rule'] = ''.join(
            '%s\n%s\n\n%s***\n' % (n, c, ''.join('%s\n%s\n' % p for p in ps)) for n, (c, ps) in rules.items())
    if rewriting:
        files['rewriting_rule'] = ''.join('%s\n%s\n%s\n' % (n, c, p) for n, (c, p) in rewriting.items())
    # put_axiom/2 (DB/db1.esp:68): a name (empty: the axiom itself), the axiom
    if axioms:
        files['axiom'] = ''.join('\n%s\n' % a for a in axioms)
    return files

# the page's sheet of thought is as wide as the screen: the held
# parameters file (DB/db1.esp read_customize/2; the numbers OURS)
WIDE_SHEET = '[{sheet_width,"1270"},{sheet_height,"440"},{sheet_x_position,"2"},{sheet_y_position,"480"}].\n'

HOARE_FILES = dict(customize=WIDE_SHEET, syntax=HOARE_PRINTED + HOARE_REST)
THEORIES = {'intu_type': theory_texts(INTU_TYPE_RULES, INTU_TYPE_REWRITING,
                                      syntax=INTU_TYPE_PRINTED + INTU_TYPE_REST),
            'hoare': theory_texts(HOARE_RULES, HOARE_REWRITING, HOARE_AXIOMS[:3] + (HOARE_SCHEMA,), **HOARE_FILES),
            # the fourth axiom as printed, which the held matcher refuses
            'hoare_printed': theory_texts(HOARE_RULES, HOARE_REWRITING, HOARE_AXIOMS, **HOARE_FILES),
            'dynamic': theory_texts(DYNAMIC_RULES, DYNAMIC_REWRITING, DYNAMIC_AXIOMS + (DYNAMIC_LEAF,),
                                    KEYPAD_DYNAMIC, customize=WIDE_SHEET, syntax=DYNAMIC_PRINTED + DYNAMIC_REST)}


def install_theories(m, names):
    """the theories NAMES entered in ras:THEORY as saved ones"""
    import kl0 as K
    import txtstrct
    for n in names:
        d = txtstrct.directory(m, HOME + '>THEORY>' + n)
        for name, text in THEORIES[n].items():
            txtstrct.put_file(m, HOME + '>THEORY>' + n, name, '')
            f = K.deref(K.deref(K.deref(m.get_slot(d, 'entries')).args[0]).args[1])
            c = K.Str('')
            c.set_codes(symbol_codes(text))
            m.set_slot(f, 'contents', c)
            m.set_slot(f, 'size', 2 * len(symbol_codes(text)))


def _assume6a(x, y, text, select=1):
    """_assume with TEXT's symbols"""
    return _l((x, y), 1 + select) + ['key enter', 'quiet'] + _l((x + 115, y + 28)) + \
        _l(POS['input_text']) + typed(text) + ['key enter', 'quiet']


INTU_ROWS = ('⊃E', 'λI', 'inlI', 'inrI')       # the rule menu's order, by code
THEORY_OF = {'intu_type': ('intu_type',), 'keyboard': ('intu_type',), 'hoare': ('hoare',), 'hoare_printed': ('hoare_printed',), 'dynamic': ('dynamic',)}         # {route: the theories it finds}
INTU_TYPE = [('intu_type', ['click l 60 28', 'quiet']),
             ('activate', ['click l 120 55', 'quiet', 'quiet']),
             ('syntax', _l(POS['syntax'], 2)),
             ('make', _l(POS['make'], 2)),
             ('sheet', _l(POS['sheet'], 2)),
             ('sheet_new', _l(POS['proof_new'])),
             ('assume_x', _assume6a(300, 500, 'x∈P', select=0)),
             ('assume_f', _assume6a(112, 715, 'f∈(P∨(P⊃⊥))⊃⊥')),
             ('inlI', _l(POS['sheet_text']) + _r((342, 715)) + ['key enter', 'quiet'] +
              _pick(342, INTU_ROWS.index('inlI')) + _l(POS['input_text']) + typed('P⊃⊥') + ['key enter', 'quiet']),
             ('imp_e', _l(POS['sheet_text']) + _r((200, 715)) + _r((400, 715)) + ['key enter', 'quiet'] +
              _pick(400, INTU_ROWS.index('⊃E'))),
             ('lam_x_marks', _l(POS['sheet_text']) + ['click m 342 658', 'quiet'] + _r((293, 715))),
             ('lam_x', ['key enter', 'quiet'] + _pick(293, INTU_ROWS.index('λI')) + _l((385, 816))),
             ('inrI', _l(POS['sheet_text']) + _r((293, 715)) + ['key enter', 'quiet'] +
              _pick(293, INTU_ROWS.index('inrI')) + _l(POS['input_text']) + typed('P') + ['key enter', 'quiet']),
             # the page's second [f..] has the first one's number: a copy of it
             # (the to-click, the from-click, RETURN: execute_copy)
             ('copy_f', _l((560, 715), 2) + _r((200, 631)) + ['key enter', 'quiet']),
             ('imp_e2', _l(POS['sheet_text']) + _r((560, 715)) + _r((280, 715)) + ['key enter', 'quiet'] +
              _pick(280, INTU_ROWS.index('⊃E'))),
             # both [f..]2 discharged
             ('lam_f_marks', _l(POS['sheet_text']) + ['click m 200 603', 'quiet', 'click m 560 687', 'quiet'] +
              _r((330, 715))),
             ('lam_f', ['key enter', 'quiet'] + _pick(330, INTU_ROWS.index('λI')) + _l((485, 816))),
             ('def1', _l(POS['sheet_text']) + _r((330, 715)) + ['key enter', 'quiet'] + _l((600, 741)) + _l((700, 801))),
             ('def2', _l(POS['sheet_text']) + _r((330, 715)) + ['key enter', 'quiet'] + _l((600, 741)) + _l((700, 817))),
             ('def3', _l(POS['sheet_text']) + _r((330, 715)) + ['key enter', 'quiet'] + _l((600, 741))),
             # the to-click on the last judgement, RETURN: the COMMAND menu
             ('command', _l(POS['sheet_text']) + _l((330, 715)) + ['key enter', 'quiet']),
             ('structure', _l((495, 791)))]
# 6A-3's other two input tools: SOFT_KEYBOARD, and logic_desk_calculator,
# a program of its own (CALC/calc.esp lc_logic_calculator, HELD) that no held
# menu starts: a system menu item below EUODHILOS (OURS)
KEYBOARD = INTU_TYPE[:2] + [('keyboard', _l((80, 293), 2))]
CALC_ITEM = '{"logic_desk_calculator", lc_logic_calculator}'


# The calculator's keys as its key window draws them (CALC/calc.esp's code
# table), read off the screen
CALC_KEYS = ('abcdefg', 'hijklmn', 'opqrstu', 'vwxyz', '¬∧∨⊃≡', '~•+⇒=', '()[].')


def calc_click(ch):
    for r, row in enumerate(CALC_KEYS):
        if ch in row:
            return _l((31 + 26 * row.index(ch), 149 + 27 * r))
    raise ValueError(ch)


CALC_OURS = ('~(p∨~p).', 'invalid')
CALCULATOR = [
    ('calc', ['click l 977 653', 'quiet', 'quiet']),
    ('calc_open', _l((345, 40))),
    ('calc_printed', [x for c in CALC_PRINTED[0] for x in calc_click(c)] + ['quiet']),
    ('calc_ours', [x for c in CALC_OURS[0] for x in calc_click(c)] + ['quiet']),
]


def _is_axiom(x, y=875):
    """is_axiom/theorem of the COMMAND menu on the assumption at (X, Y), a
    leaf of the wide sheet's bottom row"""
    return _l(TITLE) + _l((x, y)) + ['key enter', 'quiet'] + _l((x + 111, 867))


TITLE = (700, 489)              # the wide sheet's title bar: a click there only selects it


def _leaf(x, text):
    """TEXT assumed at X of the wide sheet's bottom row"""
    return _l(TITLE) + _assume6a(x, 870, text, select=0)


HOARE_ROWS = ('comp', 'conseq1', 'conseq2', 'repeti')
DYNAMIC_ROWS = ('comp2', 'invar')      # the rule menu's columns, by code


def _apply(xs, rule, y=875):
    """the from-clicks on the judgements at XS of the bottom row, RETURN,
    and RULE of the rule menu, which opens at the last one, moved left to
    stay on the screen (940 dots wide)"""
    x = min(xs[-1], 340)
    column, rows = [t for t in ((30, HOARE_ROWS), (30, DYNAMIC_ROWS), (250, ('arith', 'dn'))) if rule in t[1]][0]
    return _l(TITLE) + [e for x0 in xs for e in _r((x0, y))] + ['key enter', 'quiet'] + \
        _l((x + column, 787 + 16 * rows.index(rule)))


HOARE = [('hoare', INTU_TYPE[0][1])] + INTU_TYPE[1:6] + [
    ('h1', _leaf(300, HOARE_AXIOMS[1])),
    ('h1a', _is_axiom(150)),
    ('arith_menu', _apply((150,), 'arith')),
    ('arith', _l((500, 863))),
    ('h2', _leaf(420, 'z*(y+1)=(y+1)!{y:=y+1}z*y=y!')),
    ('h2a', _is_axiom(500)),
    ('h2t', _l((675, 884))),
    ('conseq_y', _apply((500, 150), 'conseq1')),
    ('h3', _leaf(620, 'z*y=y!{z:=z*y}z=y!')),
    ('h3a', _is_axiom(700)),
    ('h3t', _l((850, 916))),
    ('comp_body', _apply((700, 330), 'comp')),
    ('repeti', _apply((500,), 'repeti')),
    ('dn', _apply((500,), 'dn')),
    ('h4', _leaf(100, HOARE_AXIOMS[0])),
    ('h4a', _is_axiom(80)),
    ('h5', _leaf(190, '1=0!{z:=1}z=0!')),
    ('h5a', _is_axiom(260)),
    ('h5t', _l((410, 916))),
    ('conseq_z', _apply((260, 80), 'conseq1')),
    ('h6', _leaf(320, 'z=0!{y:=0}z=y!')),
    ('h6a', _is_axiom(400)),
    ('h6t', _l((550, 916))),
    ('comp_init', _apply((400, 150), 'comp')),
    ('comp_all', _apply((1000, 250), 'comp')),
    # the last premise is past the window's edge, as the page's: four times
    # the sheet's right arrow, and four times the left one at the end
    ('scrolled', _l(TITLE) + _l((99, 521), 4)),
    ('h7', _leaf(960, HOARE_AXIOMS[2])),
    ('h7a', _is_axiom(960)),
    ('conseq_x', _apply((960, 420), 'conseq2')),
    ('hoare_proof', _l(TITLE) + _l((133, 521), 4)),
]
DYNAMIC = [('dynamic', INTU_TYPE[0][1])] + INTU_TYPE[1:6] + [
    ('d1', _leaf(300, DYNAMIC_LEAF)),
    ('d1a', _is_axiom(150)),
    ('d2', _leaf(520, DYNAMIC_AXIOMS[10])),
    ('d2a', _is_axiom(600)),
    ('comp_1', _apply((600, 150), 'comp2')),
    ('d3', _leaf(760, DYNAMIC_AXIOMS[11])),
    ('d3a', _is_axiom(860)),
    ('comp_2', _apply((860, 400), 'comp2')),
    ('invar', _apply((600,), 'invar')),
    ('d4', _leaf(1100, DYNAMIC_AXIOMS[12])),
    ('d4a', _is_axiom(1150)),
    ('comp_3', _apply((1150, 600), 'comp2')),
    ('d_scrolled', _l(TITLE) + _l((99, 521), 4)),
    ('d5', _leaf(1000, DYNAMIC_AXIOMS[13])),
    ('d5a', _is_axiom(1060)),
    ('comp_4', _apply((1000, 400), 'comp2')),
    ('dynamic_proof', _l(TITLE) + _l((133, 521), 4)),
]
ROUTES = {'start': SESSION, 'print': SESSION[:5] + PRINT + LISTING, 'p107': P107,
          'intu_type': INTU_TYPE, 'hoare': HOARE,
          'hoare_printed': [x for x in HOARE if x[0] in ('hoare', 'activate', 'syntax', 'make', 'sheet', 'sheet_new', 'h1', 'h1a',
                                                         'arith_menu', 'arith', 'h2', 'h2a', 'h2t')],
          'dynamic': DYNAMIC, 'keyboard': KEYBOARD, 'calculator': CALCULATOR}


def script(upto=None, route='start'):
    """[(stage, lines)] of the session ROUTE (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('euod', ['click l %d %d' % POS['euod_item'], 'quiet'])] + ROUTES[route]
    if route == 'calculator':
        del out[1]                  # EUODHILOS itself is not started
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='start'):
    """Run the session (fuzclust.run's form).  -> (session, stop, {stage:
    frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        for ln in lines:
            if ln[0] == 'pad':              # a ten-key's code, as the coordinator's key event
                t += 1
                events.append((t, 'pad', keypad_code(ln[1])))
                continue
            ev, t, pos = tutorial.compile_lines([ln], t, pos)
            events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    sess.trees = {}
    install(sess.m, route == 'calculator')
    install_theories(sess.m, THEORY_OF.get(route, ()))
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            if name in TREE_STAGES:
                sess.trees[name] = sheet_trees(sess.m)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            if ev[1] == 'pad':
                inp.ad.record(1, ev[2], 0, 0, 0, ev[0])
                continue
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


def theory_files(m, name='pred'):
    """[[file, version, first line]] of ras:THEORY>NAME, in its order"""
    import kl0 as K
    import simpos_fs as FS
    d = m.fs_walk(_theory_dir(m), name)
    out = []
    t = K.deref(m.get_slot(d, 'entries')) if d is not None else K.NIL
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        f = K.deref(e.args[1])
        if f.cid == 'simpos##binary_file':
            c = K.deref(m.get_slot(f, 'contents'))
            first = FS.text_of(c.codes()).split('\n')[0] if isinstance(c, K.Str) else ''
            out.append([K.deref(e.args[0]).text, int(m.get_slot(f, 'version')), first])
        t = K.deref(t.args[1])
    return out


# the sheet of thought's proof, as the session leaves it (OURS region, the
# device's dots: x0, y0, x1, y1 exclusive; docs/simpos/screens/euod_25):
# the premises [A] [A>B] row and the derived row below them
SHEET_PROOF = (104, 680, 400, 724)
SHEET_STAGES = ('sheet_new', 'assume_a', 'assume_ab', 'forward', 'apply_rule')


# the stages after which the newest sheet's proofs are read (sheet_trees)
TREE_STAGES = ('apply_rule', 'backward', 'inter_goal', 'inter_back', 'inter_premises', 'interpolated',
               'join_right', 'joined', 'separated', 'inlI', 'imp_e', 'lam_x', 'inrI', 'copy_f', 'imp_e2', 'lam_f',
               'def1', 'def2', 'def3', 'arith', 'h2t', 'conseq_y', 'comp_body', 'repeti', 'dn', 'conseq_z', 'comp_init',
               'comp_all', 'hoare_proof', 'comp_1', 'comp_2', 'invar', 'comp_3', 'dynamic_proof')


def _slots(m, obj):
    """{slot name without its class: value} of an instance"""
    import kl0 as K
    return {e.name.split('$')[-1]: K.deref(v)
            for e, v in zip(m.lib.build(obj.cid).instance_slots, obj.slots)}


def _elements(m, lst):
    import kl0 as K
    out, t = [], K.deref(m.get_slot(lst, 'elements'))
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    return out


def sheet_trees(m):
    """the proofs of the newest sheet of thought, left to right, read from
    the program's own objects (ras_proof_data, PROOF/proof1.esp:934-1040),
    not from the screen: `[A]9` an assumption and its number; `(X Y)
    /RULE{deps}/ C` the conclusion C under X and Y.  OURS (for the test)."""
    import gc
    import kl0 as K
    cid = PACKAGE + '##prf_window_process'
    gc.unfreeze()           # the session's start froze its heap (get_objects skips it)
    sheets = [o for o in gc.get_objects() if type(o) is K.Instance and o.cid == cid]
    gc.freeze()

    def tree(o):
        d = _slots(m, o)
        dep, kids = d['dependency'], d['children']
        wff = symbol_text(d['wff'].codes())
        if not isinstance(kids, K.Instance) or not _elements(m, kids):
            return '[%s]%s' % (wff, dep)
        deps = ','.join(map(str, _elements(m, dep))) if isinstance(dep, K.Instance) else str(dep)
        rule = symbol_text(d['rule_name'].codes()) if isinstance(d['rule_name'], K.Str) else str(d['rule_name'])
        return '(%s) /%s{%s}/ %s' % (' '.join(map(tree, _elements(m, kids))), rule, deps, wff)
    if not sheets:
        return None
    proof = _slots(m, max(sheets, key=lambda o: o.serial))['proof']
    return [tree(o) for o in _elements(m, proof)]


def region_dots(rows, x0, y0, x1, y1):
    """the dots set in the rectangle (rows: one 1280-bit int per row, dot
    x the bit 1279 - x, as tutorial.frame_sha writes them big-endian)"""
    mask = ((1 << (x1 - x0)) - 1) << (1280 - x1)
    return sum(bin(rows[y] & mask).count('1') for y in range(y0, y1))


def drawn(rows, text, box=(0, 0, 1280, 944), trim=True):
    """[x, y of its first row with ink] of TEXT drawn in the held font.font
    inside BOX, dot for dot, or None (the test's reader of the screen; OURS)"""
    import winfb
    font = winfb.Font(f822_of(archive()['Font/font.font']))
    glyphs = []
    for c in symbol_codes(text):
        x, y, w, h, _ = font.records[c]
        glyphs.append((w, [font.bits(x, y, w, j) for j in range(h)]))
    width, lines = sum(w for w, _ in glyphs), []
    for j in range(len(glyphs[0][1])):
        v = 0
        for w, g in glyphs:
            v = v << w | g[j]
        lines.append(v)
    # TRIM: the rows with ink only (a tree's branch touches its label's cell)
    while trim and lines and not lines[0]:
        del lines[0]
    while trim and lines and not lines[-1]:
        lines.pop()
    x0, y0, x1, y1 = box
    mask = (1 << width) - 1
    for y in range(y0, y1 - len(lines)):
        for x in range(x0, x1 - width):
            if all(rows[y + j] >> (1280 - x - width) & mask == v for j, v in enumerate(lines)):
                return [x, y]
    return None


def screen(route, frames):
    """what the 6A routes' last frames show, read with drawn/3 (OURS, for
    the test)"""
    if route == 'calculator':
        # the display's formula, and the result window's word
        return {k: [drawn(frames[k], wff, (0, 44, 222, 92)) is not None,
                    [w for w in ('invalid', 'valid') if drawn(frames[k], w, (126, 98, 214, 128))][:1]]
                for k, (wff, _) in (('calc_printed', CALC_PRINTED), ('calc_ours', CALC_OURS))}
    if route == 'keyboard':
        # the ten-key's titles as a grid: {title: [column, row]}
        at = {c: drawn(frames['keyboard'], c, (635, 545, 760, 675), False) for c in tuple(KEYPAD) + tuple('-,.')}
        return {c: p and [(p[0] - 646) // 32, (p[1] - 558) // 32] for c, p in at.items()}
    if route == 'intu_type':
        # {the tree's row: {label: its place in the text line below}}
        rows, wff = frames['structure'], INTU_TYPE_PROOF['def3'][2].replace('~(~(P∨~P))', '~~(P∨')
        x0 = drawn(rows, wff, (252, 460, 609, 500))
        out = {'text': x0 is not None}
        for i, labels in INTU_TYPE_TREE.items():
            for t in labels:
                p = x0 and drawn(rows, t, (252, 170 + 42 * i, 609, 200 + 42 * i))
                out['%d %s' % (i, t)] = p and (p[0] - x0[0]) / 11
        return out
    last = {'hoare': HOARE_PROOF, 'dynamic': DYNAMIC_PROOF}.get(route)
    if last:
        # where the finished sheet has each printed judgement (the held
        # unparser's `~~`: the finding of INTU_TYPE_PROOF's last step)
        return {k: drawn(frames[route + '_proof'], w.replace('~(~y=x)', '~~y=x'), (6, 560, 1268, 916))
                for k, (_, w) in last.items()}
    return None


def printed(m):
    """[[name, [what is on each page]]] printed (psi/spooler.py): the lines
    of a page of text, or [w, h, the rows of dots in hexadecimal]"""
    import printer_page as P
    import spooler
    out = []
    for name, codes in spooler.printed(m):
        pages = P.pages(codes)
        out.append([name, [[p.picture[0], p.picture[1], ['%x' % r for r in p.picture[2]]] if p.picture else t
                           for p, t in zip(pages, spooler.printed_text(codes))]])
    return out


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'start'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots, theory=theory_files(sess.m),
                     sheet={k: region_dots(rows, *SHEET_PROOF) for k, rows in frames.items()
                            if k in SHEET_STAGES},
                     printed=printed(sess.m), trees=sess.trees, screen=screen(route, frames))
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'euod_%d_%s.png' % (1 + i, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
