#!/usr/bin/env python3
"""Kappa-II (IFS No.12, ICOT 1992): the nested relational database
management system, an ESP application for SIMPOS alone (docs/apps_plan.md
§4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/kappa2.py compile
        the files the held CATALOG.COMs name, compiled by psi/espc.py into
        the package `kappa`; what is taken from the held templates instead
    python3 -I psi/kappa2.py run [--upto STAGE] [--png DIR]
        the manual's session (kappa2.doc.ps), from SIMPOS's login
    python3 -I psi/kappa2.py report [--upto STAGE]
        the same, the text of every window at each stage, as JSON

psi/readme/kappa2.md has the route, the verdict and the labels.

Third-party files: the archive (docs/nonlocal/ifs/kbms-clp/simpos/
kappa2.tar.Z, IFS_MANIFEST.md) is read in memory only.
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

PACKAGE = 'kappa'
HOME = '>sys>user>kappa'                # INSTALL 2.1 (1) (HELD)
SYS_KAPPA = '>sys>kappa'                # INSTALL 2.1 (1) (HELD)
ESP = os.path.join(HERE, 'kappa2_esp')  # the Kappa-local stand-ins
MAX_STEPS = int(os.environ.get('KAPPA2_STEPS', 2000000000))
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of kappa2.tar.Z, read in memory"""
    global _FILES
    if _FILES is None:
        import held
        _FILES = held.src_files('kappa2')
    return _FILES


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0]


# -------------------------------------------------------------- the catalogue

# The archive has no utility/CATALOG1.COM nor CATALOG2.COM, which the top
# CATALOG.COM runs before and after the kernel's: utility/tool/ holds two
# files of those names, and each other utility directory its own CATALOG.COM.
# INFERENCE: the tool ones are the first (LOADER) and, with the utilities'
# own, the second.
CATALOG2 = ['bck', 'dbc', 'dbi', 'fmp', 'ivt', 'luu', 'lvm', 'mdu', 'mop', 'rcopy', 'rep', 'tgt']


def catalogue():
    """-> (files in catalogue order, names the archive does not hold): what
    kappa2/CATALOG.COM (INSTALL 2.1 (3)) names, through login.com's logical
    names (HELD)"""
    files = archive()
    low = {k.lower(): k for k in files}

    def plain(member):
        return re.sub(r'%.*', '', text(member))
    names = dict(re.findall(r'"([^"]+)"\s*:=\s*\[\s*"user:kappa>([^"]+)"', plain('kappa2/login.com')))
    order, missing = [], []

    def find(d, f):
        p = 'kappa2/%s/%s' % (names[d].replace('>', '/'), f.replace('>', '/'))
        # KAPPA_PURGE.ESP is held as KAPPA_PURGE.ES (a truncated name)
        return low.get(p.lower()) or low.get(p.lower()[:-1])

    def run(member):
        for d, f in re.findall(r'"([^":]+):([^"]+)"', plain(member)):
            if d == 'utility':
                if f == 'CATALOG2.COM':
                    for u in CATALOG2:
                        run('kappa2/utility/%s/CATALOG.COM' % u)
                run('kappa2/utility/tool/' + f)
                continue
            p = find(d, f)
            if p is None:
                missing.append('%s:%s' % (d, f))
            elif p.upper().endswith('.COM'):
                run(p)
            elif p not in order:
                order.append(p)
    run('kappa2/CATALOG.COM')
    return order, missing


_COMPILED = None


def compile_package():
    """The package `kappa` -> (templates, report).  A class with an item
    espc does not read or a predicate it refuses (slips in the held source)
    is taken whole from the held package template file, kappa.ptf, ICOT's
    own compiled code (HELD-COMPILED); report['held'] lists them with the
    causes."""
    global _COMPILED
    if _COMPILED is None:
        import espc
        import librarian as LB
        import plaintext
        order, missing = catalogue()
        by = dict(plaintext.parse_program('kappa2', {n: archive()[n] for n in archive()
                                                     if n in order or n.lower().endswith('.inc')})[0])
        defs, why = [], {}
        for name in order:
            for d in espc.class_defs(by.get(name, []), name):
                bad = espc.source_refusals([d], name)
                if bad:
                    why.setdefault(d['name'], []).extend(bad[:1])
                defs.append(d)
        # a class catalogued again replaces the one before (INFERENCE; ten
        # names; compile_classes keeps the first of a name)
        last = {(d['kw'], d['name']): i for i, d in enumerate(defs)}
        again = sorted({d['name'] for i, d in enumerate(defs) if last[d['kw'], d['name']] != i})
        defs = [d for i, d in enumerate(defs) if last[d['kw'], d['name']] == i]
        # a class whose head the ESP reader misses (a comment between its
        # name and `has', PCPNEST.ESP:18): the held template too
        have = {d['name'] for d in defs}
        unread = {c: name for name in order
                  for c in re.findall(r'^class\s+(\w+)', text(name), re.M) if c not in have}
        known = {c: '%s##%s' % (PACKAGE, c) for c in unread}
        ts, failed = espc.compile_classes(defs, PACKAGE, known)
        for t in ts:
            why.setdefault(t.name, []).extend('%s: %s %s' % ('%s/%d' % k[:2], w, det)
                                              for k, w, det in t.refusals if 'refused local' not in w)
        for c, e in failed.items():
            why.setdefault(c, []).append(str(e))
        why = {c: w for c, w in why.items() if w}
        held_lib = LB.Librarian()
        held_lib.load_held(pkgs=[PACKAGE])
        out, taken, lost = [], {}, {}
        for t in ts:
            if t.name not in why:
                out.append(t)
            elif t.id in held_lib.templates:
                out.append(held_lib.templates[t.id])
                taken[t.name] = why[t.name]
            else:
                out.append(t)
                lost[t.name] = why[t.name]
        for c, name in sorted(unread.items()):
            t = held_lib.templates.get('%s##%s' % (PACKAGE, c))
            (taken if t else lost)[c] = ['its head is not read (%s)' % name]
            if t:
                out.append(t)
        _COMPILED = out, dict(files=order, missing=missing, held=taken, lost=lost, again=again)
    return _COMPILED


# ---------------------------------------------------------------- the machine

COORDINATOR = [
    ('        type_ahead(Class, W),\n        :has_been_selected(W),\n',
     '        type_ahead(Class, W),\n        :put(Class!events, {has_been_selected, W}),\n'),
    (':event(Class, Event) :- Class!shut == yes, !;\n',
     ':event(Class, Event) :- Class!shut == yes, !;\n:event(Class, {has_been_selected, W}) :- !, :has_been_selected(W);\n'),
]


def standins():
    """the Kappa-local stand-ins (psi/kappa2_esp/*.esp), compiled into
    simpos; a refusal is loud"""
    import espc
    out = []
    for f in sorted(os.listdir(ESP)):
        with open(os.path.join(ESP, f), encoding='utf-8') as h:
            ts, failed = espc.compile_text(h.read(), 'simpos', path=f)
        refused = [r for t in ts for r in t.refusals]
        assert not failed and not refused, (f, failed, refused)
        out += ts
    # NF2 TABLE USER I/F: its window's select notice, which reads the slot
    # pbm (pbwin.esp:72), must come after the program has set that slot, its
    # last act in making the window (pbm.esp:1550-1569).  INFERENCE: SIMPOS
    # sends the notice from the window system's own process; so here the
    # coordinator's process sends it, when it takes the event.  The shared
    # stand-in sends it inside select_window/2; a copy with this one line
    # changed is Kappa-II's coordinator only
    with open(os.path.join(HERE, 'standin', 'coordinator.esp'), encoding='utf-8') as h:
        esp = h.read()
    for old, new in COORDINATOR:
        assert esp.count(old) == 1, ('coordinator.esp', old, esp.count(old))
        esp = esp.replace(old, new)
    ts, failed = espc.compile_text(esp, 'simpos', path='coordinator.esp')
    assert not failed and not [r for t in ts for r in t.refusals], failed
    out += ts
    return out


def example():
    """The manual's class access_kappa (6.6, typed as typeset pages 19-20
    print it) and kappa2_example.esp's -> templates of the package kappa,
    which is the login file's `package :- kappa .'"""
    import espc
    import plaintext
    import kappa2_manual as M
    lines = M.lines(19) + M.lines(20)
    at = next(i for i, ln in enumerate(lines) if ln.startswith('include('))
    with open(os.path.join(HERE, 'kappa2_example.esp'), encoding='utf-8') as h:
        ours = h.read()
    files = {'manual_6_6.esp': '\n'.join(lines[at:]).encode(), 'table_a.esp': ours.encode(),
             'KP_ADDOPE.INC': archive()['kappa2/init/KP_ADDOPE.INC']}
    defs = []
    for name, segs in plaintext.parse_program('kappa2_example', files)[0]:
        defs += espc.class_defs(segs, name)
    ts, failed = espc.compile_classes(defs, PACKAGE)
    refused = [r for t in ts for r in t.refusals]
    assert len(ts) == 4 and not failed and not refused, (len(ts), failed, refused)
    return ts


def install(m):
    """INSTALL 2.1 on machine M: the user kappa (manual 8.2: a super user),
    the files, the classes"""
    import kl0 as K
    import mendels
    import txtstrct
    import kappa2_simpos
    ts, _rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    mine = standins()
    for t in mine:      # in place of the shared ones of their names
        m.lib.templates.pop(t.id, None)
    for t in mine + ts + example():
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    kappa2_simpos.install(m)
    kappa2_simpos.restore_units(m)
    # a menu made for a dummy item takes the size of those added after
    # (MOPWINDOW.ESP get_main_menu/3; basic_window.esp's switch)
    m.set_slot(K.ClassRef('simpos##basic_window'), 'menu_regrow', K.Atom('on'))
    m.reset()
    U = K.ClassRef('simpos##user')
    for name in ('gip', 'kappa'):       # gip: manual 8.8 (c), a super user
        for _ in m.solve_send(U, 'register', [K.Str(name), K.Str(name), K.Atom('super'), U]):
            break
    txtstrct.put_file(m, HOME, 'login.com', text('kappa2/login.com'))
    for n in ('KP_ADDOPE.INC', 'KP_REMOPE.INC', 'ipl.com', 'start_up.kappa'):
        txtstrct.put_file(m, SYS_KAPPA, n, text('kappa2/init/' + n))
    place_examples(m)
    mendels.install_fonts(m)
    # the fonts of the archive's font directory (manual 8.3 (c)); opicon,
    # pb_mk, pb_op, pb_rs, demo_font, fgcs_demo_font and kanji_28 are not held
    import euod
    import simpos_fs as FS
    for n in ('opicon2.font', 'scroll.font', 'tiny_7.font', 'ui1.icon'):
        data = archive()['kappa2/font/' + n]
        # the .font files are in the PSI-II font file format, EUODHILOS's
        # (euod.f822_of converts the layout only)
        euod.place_file(m, FS.FONT, n, euod.f822_of(data) if n.endswith('.font') else data)


# ---------------------------------------------------------------- the session

def find_text(dev, label, nth=0, below=0, right=0):
    """The place (x, y of its middle) where LABEL is drawn on the frame, in
    any font loaded: its glyphs' dots looked for row by row (OURS).  NTH of
    several, from the top; BELOW, RIGHT: only at
    y >= BELOW, x >= RIGHT.  None if not drawn."""
    import winfb
    import espc
    rows = [format(r, '0%db' % winfb.W) for r in dev.frame.rows]
    found = set()
    codes = [espc.jis_code(c) for c in label]
    for font in dev.fonts or [winfb.test_11()]:
        if any(c not in font.records for c in codes):
            continue
        for stride in range(6, 21):         # the window's cell, dots a character
            f = winfb.Frame(font)
            for i, c in enumerate(codes):
                f.glyph(0, c, i * stride, 0, 0)
            w = len(codes) * stride
            pat = [format(r, '0%db' % winfb.W)[:w] for r in f.rows[:40]]
            pat = [(i, p) for i, p in enumerate(pat) if '1' in p]
            if not pat:
                continue
            i0, p0 = max(pat, key=lambda q: q[1].count('1'))
            for y, row in enumerate(rows):
                k = row.find(p0)
                while k >= 0:
                    if all(0 <= y + i - i0 < len(rows) and rows[y + i - i0][k:k + w] == p for i, p in pat):
                        found.add((y - i0 + (pat[0][0] + pat[-1][0]) // 2, k + w // 2))
                    k = row.find(p0, k + 1)
    found = sorted(p for p in found if p[0] >= below and p[1] >= right)
    return (found[nth][1], found[nth][0]) if len(found) > nth else None


# A stage is (name, [step, ...]); a step is a tools/simpos_live.py script
# line, ('text', LINE) typed, or ('pick', LABEL[, nth]): the left button
# clicked where LABEL is drawn.  Every step but typing ends in a quiet.
MENU = ['click r 640 560', 'click r 640 560', 'quiet']


def typed(line):
    return [('text', line), 'key enter', 'quiet']


# the Kappa Message Window selected with a click, then its `Hit RETURN Key'
RETURN = ['click l 640 600', 'quiet', 'key enter', 'quiet']


def from_menu(item):
    return MENU + [('pick', item)]


VOLUME = [                              # manual 8.4
    ('volume', from_menu('VOLUME MANIPULATOR')),
    ('volume_create', [('pick', 'CREATE VOLUME')]),
    ('volume_dk0', [('pick', 'DK0')]),
    ('volume_pages', [('pick', 'Start page')] + typed('0') + [('pick', 'Make pages')] + typed('20000')),
    ('volume_do_it', [('pick', 'do_it')]),
    ('volume_yes', typed('yes')),
    ('volume_ok', ['key enter', 'quiet']),
    ('volume_exit', [('pick', 'EXIT')]),
]
# manual 7.2: the log files' normal sizes; the database's (OURS) the sum of
# DB_SIZES below
DB_SIZES = [('control', 200), ('index', 600), ('record', 1000), ('temporary', 200)]
KAPPA_FILES = [('database.kappa', sum(n for _, n in DB_SIZES)), ('recovery_log.kappa', 1000),
               ('buffer_swap.kappa', 200), ('command_log.kappa', 200)]
FILES = [                               # manual 8.5, 8.6
    ('fmp', from_menu('FILE MANIPULATOR')),
    ('fmp_key', ['key enter', 'quiet']),        # "Hit any key !"
    ('volume_init', [('pick', 'VOLUME INIT')]),
    ('volume_init_yes', typed('yes')),
    ('volume_init_all', [('pick', 'ALL')]),
    ('volume_init_done', ['key enter', 'quiet']),
] + [stage for name, size in KAPPA_FILES for stage in [
    ('create_' + name.split('.')[0],
     # VOLUME FREE EXTENT comes up over it: the window selected again
     [('pick', 'CREATE FILE')] + typed(name) + ['click l 500 500', 'quiet'] + typed(str(size)) + typed('yes')),
    ('created_' + name.split('.')[0], ['key enter', 'quiet'])]] + [
    ('fmp_exit', [('pick', 'EXIT')]),
]
START = [                               # manual 3.2, with no volume yet: 3.3
    ('mop', from_menu('MANIPULATOR')),
    ('mop_return', RETURN),
]
DATABASE = [                            # manual 8.7
    ('dbi', from_menu('DATABASE INIT')),
    ('dbi_initialize', [('pick', 'INITIALIZE')]),
    ('dbi_sizes', typed('kappadb') + typed('kappa') + [s for _, n in DB_SIZES for s in typed(str(n))]),
    ('dbi_yes', typed('yes')),
    ('dbi_done', ['key enter', 'quiet']),
    ('dbi_exit', [('pick', 'EXIT')]),
    # the first click selects the MANIPULATOR's window
    ('running', ['click l 300 200', 'quiet', ('pick', 'RUNNING')]),
    ('running_success', ['key enter', 'quiet']),
]


# Appendix B.1 and B.2: the schema and the data of the Loading Utility's
# example, `user:gip>schema>gene.schema', `user:gip>data>bct_gene.vl'.
# Neither file is held; what the manual prints of them is (5.1.3 "Example
# of Schema" gene(primitive, ...), 5.3.2 "Example of Value List", two
# records of gene), so the files hold that, each record ended with the
# full stop of 5.4.2 (OURS: that the examples are these files' text)
SCHEMA_FILE = 'user:gip>schema>gene.schema'
DATA_FILE = 'user:gip>data>bct_gene.vl'
# Table A (6.2.1 (b)): Attr1, Attr2(R) = Attr21, Attr22(R), R a repeating
# attribute; list, the types and the index on Attr21 OURS (the manual's
# conditions search Attr21 by index)
TABLE_A_FILE = 'user:gip>schema>table_a.schema'
TABLE_A = """'Table A'(primitive,
    'Attr1'( type(atom) ),
    'Attr2'( list,
        'Attr21'( type(atom), access(index) ),
        'Attr22'( list, type(atom) ) ))"""


def place_examples(m):
    import kappa2_manual as M
    import txtstrct
    data = [s + ' .' if s.strip() == '}' else s for s in M.records()]
    txtstrct.put_file(m, '>sys>user>gip>schema', 'gene.schema', '\n'.join(M.schema()))
    # the sample's max_size(10000) is more than this database holds (Kappa-II
    # refuses it: max_user_area_size_over_than_db_size, db_size(2000))
    user = '\n'.join(M.user_definition()).replace('max_size(10000)', 'max_size(1000)')
    txtstrct.put_file(m, HOME, 'user.def', user)
    txtstrct.put_file(m, '>sys>user>gip>schema', 'table_a.schema', TABLE_A)
    txtstrct.put_file(m, '>sys>user>gip>data', 'bct_gene.vl', '\n'.join(data))


METADATA = [                            # manual 5.2
    ('mdu', from_menu('META DATA')),
    ('schema_read', ['click l 300 300', 'quiet', 'ctrlkey x', 'ctrlkey f', 'quiet'] + typed(SCHEMA_FILE)),
    ('table_menu', [('pick', 'TABLE')]),
    ('entry_schema', [('pick', 'ENTRY SCHEMA')]),
    ('entry_do_it', [('pick', 'do_it')]),
    ('table_list', [('pick', 'TABLE', 0, 0, 820), ('pick', 'GET LIST')]),
    ('get_schema', [('pick', 'TABLE', 0, 0, 820), ('pick', 'GET SCHEMA')]),
    ('schema_shown', [('pick', 'gene', 0, 60, 820)]),
    # Table A of 6.2.1 (b), for TABLE_A below
    ('table_a_read', ['click l 300 300', 'quiet', 'ctrlkey x', 'ctrlkey f', 'quiet'] + typed(TABLE_A_FILE)),
    ('table_a_do_it', [('pick', 'TABLE', 0, 0, 820), ('pick', 'ENTRY SCHEMA'), ('pick', 'do_it')]),
    # 8.8 (e), (f): the sample file, then M-x entry_user_def
    ('user_def_read', ['ctrlkey x', 'ctrlkey f', 'quiet'] + typed('user:kappa>user.def')),
    ('user_def', ['key esc', 'type x', 'quiet'] + typed('entry_user_def')),
    ('mdu_exit', [('pick', 'EXIT', 0, 0, 820)]),
    ('mdu_end', [('pick', 'YES')]),
]
LOADING = [                             # manual 5.4.3, Appendix A and B
    ('shell', from_menu('shell')),
    ('loading', typed('loading gene { ' + DATA_FILE)),
    # the loading utility's window took the keyboard: the shell again
    ('unloading', ['click l 300 250', 'quiet'] + typed('unloading gene')),
]
EXAMPLE = [                             # manual 6.2.1 (b), 6.6
    ('table_a', ['click l 300 250', 'quiet'] + typed('call kappa##table_a_example')),
]
BACKUP = from_menu('BACKUP')
SAVE = [                                # manual 9.1.1: "easy to operate according to menus"
    ('backup', BACKUP),
    ('backup_tables', [('pick', 'TABLE'), ('pick', 'SAVE')]),
    ('backup_set_up', [('pick', 'Table A')]),
    ('backup_saved', typed('yes')),
    ('backup_end', ['key enter', 'quiet', ('pick', 'EXIT')]),
]
PRIMITIVES = [                          # manual 6.1-6.5, kappa2_example.esp: Table A changed
    ('primitives', ['click l 300 250', 'quiet'] + typed('call kappa##primitive_example')),
]
RESTORE = [                             # manual 9.1.1: Table A as it was saved
    ('restore', BACKUP + [('pick', 'TABLE'), ('pick', 'RESTORE')]),
    ('restore_file', typed('yes')),
    ('restore_asked', [('pick', 'Table A.bck')]),
    ('restored', typed('yes')),
    ('restore_end', ['key enter', 'quiet', ('pick', 'EXIT')]),
]
INDEX = [                               # manual 9: "Creation .. of index"
    ('index', from_menu('INDEX MAINTENANCE') + [('pick', 'CREATE INDEX')]),
    ('index_attributes', [('pick', 'gene', 1)]),        # gene2, Table A, gene
    ('index_rate', [('pick', 'length'), ('pick', 'DO IT')]),
    ('index_asked', typed('60')),
    ('index_made', typed('yes')),
    ('index_end', ['key enter', 'quiet', ('pick', 'EXIT')]),
]
# UNLOAD comes before CREATE INDEX: V4.2 unloads the indexes in the order of
# their numbers, an index made later last (LUUUNLD1.ESP unload_index_loop),
# and LOAD numbers them as they come (LUULOAD1.ESP regist_xrt), while the
# new table's are numbered in the schema's order; so a table with an index
# made later comes back with indexes under one another's names (OBSERVED:
# DATABASE CHECKER's `Index & record matching check ERROR').  HELD code only
UNLOAD = [                              # manual 9: Load/Unload utility, by way of a file
    ('luu', from_menu('LOAD/UNLOAD') + [('pick', 'UNLOAD', 0, 40)]),
    ('luu_tables', typed('yes')),
    ('luu_unload', [('pick', 'gene'), ('pick', 'DO IT')]),
    ('luu_unloaded', typed('do')),
    ('luu_load', ['key enter', 'quiet', ('pick', 'LOAD', 1, 40)]),
    ('luu_files', typed('yes')),
    ('luu_file', [('pick', 'gene.luu'), ('pick', 'DO IT')]),
    ('luu_name', typed('do')),
    ('luu_loaded', typed('gene2')),
    ('luu_end', ['key enter', 'quiet', ('pick', 'EXIT')]),
]
MAINTAINED = [
    ('maintained', ['click l 300 250', 'quiet'] + typed('call kappa##maintained_example')),
    ('unloading_gene2', typed('unloading gene2')),
]
CHECKER = [                             # manual 9: "Diagnosis of database structure"
    # `check' takes two words but `a' (all of it) only one, for all that its
    # guide says [a|c|t|m] [al|..] (DBCMIN.ESP exec_command/3)
    ('checker', from_menu('DATABASE CHCKER')),
    ('checked_control', typed('check c al')),
    ('checked_index', typed('check m gene length')),
    ('checked_gene2', typed('check m gene2 name')),
    ('checker_exit', typed('exit') + typed('yes')),
]
NF2 = [                                 # user_if/pb: no page of the manual
    ('nf2', from_menu('NF2 TABLE USER I/F')),
    ('nf2_ready', ['key enter', 'quiet']),      # `FONT NO RELEASE', kanji_28
    ('nf2_tables', ['click l 32 62', 'quiet']),         # the icon mAKE SHEET
    ('nf2_display', [('pick', 'Table A(b)')]),
    ('nf2_sheet', [('pick', 'CARD'), ('pick', 'do_it')]),
    ('nf2_next', [('pick', 'NEXT', 0, 90, 810)]),
    ('nf2_exit', ['click l 715 58', 'quiet', ('pick', 'YES')]),         # the icon eXIT
]
REPORT = [                              # manual 9
    ('report', from_menu('REPORTING') + [('pick', 'DATABASE'), ('pick', 'PHYSICAL')]),
    # PRINT in the report's menu (REPPROCESS.ESP:337-365): the printer's
    # format asked (standin/format_printer.esp), then the text printed
    ('report_print', [('pick', 'PRINT')]),
    ('report_format', [('pick', 'do_it'), 'quiet', 'quiet']),
    ('report_abort', [('pick', '[ABORT]')]),
    ('report_exit', [('pick', 'EXIT')]),
    ('report_end', [('pick', 'YES')]),
]
CLOSE = [                               # manual 3.4
    ('shutdown', ['click l 640 350', 'quiet', ('pick', 'SHUTDOWN')]),
    ('shutdown_ok', [('pick', 'OK')]),
    ('shutdown_success', RETURN),
    ('terminate', ['click l 640 350', 'quiet', ('pick', 'TERMINATE')]),
    ('terminate_ok', [('pick', 'OK')]),
]
SESSION = START + VOLUME + FILES + DATABASE + METADATA + LOADING + EXAMPLE + SAVE + PRIMITIVES + RESTORE + UNLOAD + INDEX + MAINTAINED + CHECKER + NF2 + REPORT + CLOSE


def script():
    import tutorial
    return list(tutorial.login_script('kappa', 'kappa')) + SESSION


class NotDrawn(Exception):
    pass


def run(upto=None, stages=None, each=None):
    """Run the session -> (session, stop, {stage: frame rows}).  EACH(sess,
    name) is called at each stage's end."""
    import simpos_live as SL
    import tutorial
    steps = []
    for name, lines in stages or script():
        steps += [(None, ln) for ln in lines] + [(name, None)]
        if name == upto:
            break
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None), max_steps=MAX_STEPS, typed_login=True)
    install(sess.m)
    say('installed')
    frames, state = {}, {'t': 0, 'pos': None}
    todo = []

    def next_batch():
        while todo or steps:
            while todo:
                ev = todo.pop(0)
                if ev[1] == 'Q':
                    return inp.quiet(ev[0])
                inp.take(ev)
            if not steps:
                break
            name, ln = steps.pop(0)
            if name:
                frames[name] = list(sess.dev.frame.rows)
                say('stage %s' % name)
                if each:
                    each(sess, name)
                continue
            lines = [ln]
            if isinstance(ln, tuple) and ln[0] == 'pick':
                at = find_text(sess.dev, *ln[1:])
                if at is None:
                    frames['not_drawn'] = list(sess.dev.frame.rows)
                    raise NotDrawn('%r is not on the screen' % (ln[1],))
                lines = ['click l %d %d' % at, 'quiet']
            ev, state['t'], state['pos'] = tutorial.compile_lines(lines, state['t'], state['pos'])
            todo.extend(ev)
        return None
    try:
        stop = sess.run(next_batch)
    except NotDrawn as e:
        stop = str(e)
    frames['end'] = list(sess.dev.frame.rows)
    return sess, stop, frames


def window_texts(m):
    """[[class, text], ...] of the windows on the screen and those inside
    them, as they hold it: an editor's buffer, a text window's rows, else
    the lines written to it (a top standard_io_window's history)"""
    import kl0 as K
    import knov

    def elements(t):
        t = K.deref(t)
        while isinstance(t, K.Cons):
            yield K.deref(t.args[0])
            t = K.deref(t.args[1])

    def slot(o, name):
        try:
            return K.deref(m.get_slot(K.deref(o), name))
        except (K.Refusal, AttributeError):
            return None

    def text(w):
        buf = slot(slot(w, 'interpreter'), 'original_buffer')
        if isinstance(buf, K.Instance):
            c, g, e, n = [slot(buf, k) for k in ('buf', 'gap', 'gap_end', 'length')]
            c = c.codes() if isinstance(c, K.Str) else []
            return knov.jis_text((c[:g] + c[e:])[:n])
        rows = [(r.args[0], [c for c in elements(r.args[1].args[0])]) for r in elements(slot(w, 'text_rows'))]
        if rows:
            return '\n'.join(knov.jis_text(c) for _i, c in sorted(rows, key=lambda r: K.deref(r[0])))
        out = ''
        for e in reversed(list(elements(slot(w, 'history')))):
            t = knov.jis_text(e.codes()) if isinstance(e, K.Str) else ''
            out += t if t.endswith((' ', '\n')) else t + '\n'
        return out
    out, todo = [], list(elements(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows')))
    while todo:
        w = todo.pop(0)
        if isinstance(w, K.Instance):
            out.append([w.cid, text(w)])
            todo += elements(slot(w, 'inferiors'))
    return out


# what only the screen shows (find_text): the last lines of a report longer
# than its window; the cells of NF2's sheet
DRAWN = {'checked_gene2': ['check m gene2 name', 'check c al'],
         'nf2_sheet': ['Value1-1', 'Value21-11', 'Value22-11'],
         'nf2_next': ['Value1-2', 'Value21-21', 'Value22-21', 'Value1-1']}


def report(upto=None):
    """The session run to UPTO -> {stop, stages, texts: {stage: windows},
    drawn: {stage: labels of DRAWN on the screen}, io, printed} (psi/test_kappa2.py)"""
    import spooler
    texts, drawn = {}, {}

    def each(sess, name):
        texts[name] = window_texts(sess.m)
        if name in DRAWN:
            drawn[name] = [t for t in DRAWN[name] if find_text(sess.dev, t)]
    sess, stop, frames = run(upto, each=each)
    return dict(stop=str(stop), stages=[n for n in frames if n != 'end'], texts=texts, drawn=drawn,
                io=sess.m.kappa_io, printed=[[n, spooler.printed_text(cs)] for n, cs in spooler.printed(sess.m)])


def main(argv):
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d files, %d classes, %d from the held templates' % (len(rep['files']), len(ts), len(rep['held'])))
        print('not in the archive:', rep['missing'])
        print('defined twice:', rep['again'])
        for k in ('held', 'lost'):
            for c, w in rep[k].items():
                print(k, c, '; '.join(w)[:200])
        return 0
    if argv and argv[0] == 'report':
        import json
        print(json.dumps(report(argv[argv.index('--upto') + 1] if '--upto' in argv else None)))
        return 0
    if argv and argv[0] == 'run':
        import disc
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        sess, stop, frames = run(upto)
        print('stop:', stop)
        for w in disc.where(sess)[:12]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            for i, name in enumerate(frames):
                tutorial.png(frames[name], os.path.join(out, 'kappa2_%d_%s.png' % (i + 1, name)))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
