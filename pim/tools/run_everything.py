#!/usr/bin/env python3
"""The "run everything" table: one row per runnable item held under
docs/nonlocal/ (docs/run_everything_plan.md §1, §2).  OURS; reading only.

    python3 -I tools/run_everything.py --markdown   print the generated blocks
    python3 -I tools/run_everything.py --write      rewrite them in the doc
    python3 -I tools/run_everything.py --check      exit 1 if the doc differs,
                                                    or a tracked archive is
                                                    claimed by no row

Inputs, all tracked in git (nothing gitignored, so --check works in any
worktree): `git ls-files docs/nonlocal` and the archives it lists (member
names and sizes only; nothing is extracted or run); docs/ifs_apps.md §3
(the sweep's generated table: outcome, first stop, printed result);
docs/ifs_sweep_results.json (instructions spent); the esp_census block of
docs/apps_plan.md (SIMPOS classes and built-ins beyond MENDELS's);
docs/icot_software_survey.md §3 (catalogue: environment, files);
ref/pimm/lockstep_shell.py (APPS names); ref/pdss/headers_expected.txt.

THE ROW UNIT.  One row per archive or catalogue entry; one row per
program where a held suite carries its own oracle (PDSS test/ and
sample/, KLIC 2.002 test/, pkl1 samples, the primer's samples).  A
catalogue entry that the IFS sweep or the ESP census already has as a
row is not repeated; a sweep variant (+alt, h907_nogc, ...) is folded
into its row.  Every tracked archive must be claimed by a row or by a
named exclusion (EXCLUDE: documents, slides, images, data folded into a
row); --check fails on an unclaimed one, so a new archive forces a row.

COLUMNS.  env: PIMOS, SIMPOS, both (a KL1 half and an ESP half), UNIX-KLIC
(KL1 written for KLIC; runnable here only as an OURS port), other (C,
Prolog, Java, CESP: no target on the recreation; kept as host oracles),
SYSTEM.  class: the status class counted in §2 of the doc.  new: "NEW"
when none of the row's keys occurs in apps_plan.md, ifs_apps.md,
esp_census.md, icot_software_survey.md or environment_audit.md.
bar: RUNS-MATCHES where a printed/recorded result exists to compare,
RUNS-NO-ORACLE otherwise, n/a for rows that are not a target.

The compile-cost estimate (block e1) is INFERENCE from one completed
compile (kl1graph's 12 files, 203,692 bytes of KL1, 294,020,498
instructions, OBSERVED 2026-12-02 by the kl1graph agent, unpinned) and
mgtp's whole row (82,469 bytes, 26.6M instructions with its query) as
the low end: 320 to 1,440 instructions per byte of held KL1.
"""
import gzip, io, json, os, re, subprocess, sys, tarfile

PIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NL = 'docs/nonlocal/'
DOC = 'docs/run_everything_plan.md'
OLD_DOCS = ['docs/apps_plan.md', 'docs/ifs_apps.md', 'docs/esp_census.md',
            'docs/icot_software_survey.md', 'docs/environment_audit.md']
ARCH = ('.Z', '.gz', '.tgz', '.tar', '.zip', '.lzh')

# The rate, MEASURED 2026-12-04 (docs/speed_e1.md "Long runs"): ifs_sweep
# --run under PyPy after E1, from the prompt checkpoint, 2-3 jobs at once,
# load average 15-24; the 18 long rows went at 1.59-6.09M instr/s, about
# 2.5M typical.  (Before E1, 2026-12-02, CPython: 84k-247k, 120k typical.)
RATE_LOW, RATE_MID, RATE_HIGH = 1_600_000, 2_500_000, 6_100_000
PER_BYTE_LOW, PER_BYTE_HIGH = 320, 1440

# Archives that are not programs: documents, slides, pictures, data folded
# into a row.  (pattern, reason)
EXCLUDE = [
    (r'ifs/manuals/', 'manuals (documents)'),
    (r'ifs/INFO\.tar\.Z$', 'IFS information files'),
    (r'ifs/symbolic-proc/pim-psi/pimosman\.ps\.Z$', 'PIMOS manual (PostScript)'),
    (r'pimosman\.tar\.Z$', 'PIMOS manual (LaTeX); its primer samples are rows P*'),
    (r'icot-other/Museum/FinalEval/GIF/tm1216\.tgz$', 'TM-1216 document'),
    (r'icot-other/Museum/SOFTWARE/MGTP/lecture/html\.tar\.gz$', 'MGTP lecture slides (HTML)'),
    (r'icot-other/Museum/FGCS94/', 'FGCS94 papers'),
    (r'icot-other/pub/contest/1997/OHP/', 'contest slides'),
    (r'_report/', 'contract-research reports (documents)'),
    (r'ifs/natural-lang/unix/lug-man\.tar\.Z$', 'LUG manual'),
    (r'ifs/kbms-clp/unix/cuprolog/cupdoc\.tar\.gz$', 'cu-Prolog manual'),
    (r'ifs/kbms-clp/klic/bigqxt/qxtdoc\.tgz$', 'Quixote manual'),
    (r'ifs/exper-apps/klic/alignga/image\.tgz$', 'alignga figures'),
    (r'^klic\.org/', 'KLIC 3.003 from klic.org (reference runtime; KLIC 2.002 is the oracle in use; klic.org/README.md)'),
]

# Held archives a row stands for that the survey's file lists do not name:
# the eight top-level archives (survey §3 "HELD" entries 1-4, 72), the
# sweep's unlinked mgtp copy (row mgtp_tarZ), Quixote's original server
# (entry 79's directory), the PIMOS objects (row Y7).
# pkl1 samples run through klic_oracle's main.kl1 (its README "Goals");
# the others count only when a main_<name>.kl1 is there.
PKL1_KLIC = {'fact', 'nrev', 'qsort', 'kkqueen'}

EXTRA_CLAIMS = ['pdss.tar.Z', 'vpim.tar.Z', 'psdpim.tar.Z', 'pimos.tar.Z', 'pkl1.tar.Z',
                'pimosobj.tar.Z', 'ifs/solver-prover/pimos/mgtp.tar.Z',
                'ifs/kbms-clp/klic/bigqxt/server-org.tgz']

# The PIMOS applications whose two halves run together (psi/pimos_esp.py,
# IFS kind (a)): name -> its state, the numbers from its tape
LINKED = {
    'lsirout': ('RUNS-NO-ORACLE, both halves, INSTALL 2(4) to its end ({exchanges} exchanges, '
                '{instructions:,} instr.): the held net routed, `A ={{1.606250E-2,1,0,1000}}` '
                '(psi/readme/lsirout.md)'),
    'aligndp': ('RUNS-NO-ORACLE, both halves, DEMO to `q` at END> ({exchanges} exchanges, '
                '{instructions:,} instr.): the six triples aligned (psi/readme/aligndp.md)'),
    'alignsa': ('RUNS-NO-ORACLE, both halves, DEMO to its CTRL-C and `a` ({exchanges} exchanges, '
                '{instructions:,} instr.); with short loops (OURS input) to `exit(y)>`; `sa.` to '
                'its own end not run, about 10^12 instr. (psi/readme/alignsa.md)'),
    'colodex': ('RUNS-NO-ORACLE, both halves, `adder8:go.` to `q` ({exchanges} exchanges, '
                '{instructions:,} instr.): a design of 1436 basic cells, 21 ns '
                '(psi/readme/colodex.md)'),
    'dulcinea': ('RUNS-DIFFERS, both halves, `gen(1).` with the good and the bad parameters to '
                 '`quit` ({exchanges} exchanges, {instructions:,} instr.): the two texts '
                 'nlc2.tex prints, sentence by sentence, and one paragraph more '
                 '(psi/readme/dulcinea.md)'),
}


def linked_facts(name):
    """the exchanges and PIMOS instructions of NAME's session tape"""
    with open(os.path.join(PIM, 'psi', 'pimos_esp_tapes', name + '.json')) as f:
        return json.load(f)['result']


def sh(*a):
    return subprocess.run(a, capture_output=True, cwd=PIM).stdout

def tracked():
    return sorted(l for l in sh('git', 'ls-files', NL).decode().split('\n') if l)

_members = {}
def members(path):
    """[(lower-case name, size)] of an archive, nested .tgz one level."""
    if path in _members:
        return _members[path]
    full = os.path.join(PIM, path)
    data = open(full, 'rb').read()
    try:
        if data[:2] == b'\x1f\x9d':
            data = subprocess.run(['uncompress', '-c', full], capture_output=True).stdout
        elif data[:2] == b'\x1f\x8b':
            data = gzip.decompress(data)
    except Exception:
        data = b''
    out = []
    def walk(b, depth):
        try:
            t = tarfile.open(fileobj=io.BytesIO(b))
            ms = t.getmembers()
        except Exception:
            return
        for m in ms:
            if not m.isfile():
                continue
            n = m.name.lower()
            out.append((n, m.size))
            if n.endswith(('.tgz', '.tar.gz')) and depth < 1:
                try:
                    walk(gzip.decompress(t.extractfile(m).read()), depth + 1)
                except Exception:
                    pass
    walk(data, 0)
    _members[path] = out
    return out

def kl1_bytes(paths):
    return sum(s for p in paths for n, s in members(p) if n.endswith('.kl1'))

def count_ext(paths, ext):
    return sum(1 for p in paths for n, s in members(p) if n.endswith(ext))

def read(p):
    return open(os.path.join(PIM, p), encoding='utf-8', errors='replace').read()

def cell(s):
    return s.replace('|', '/').replace('\n', ' ').strip()

# ---------------------------------------------------------------- sources

def sweep_table():
    rows = []
    for line in read('docs/ifs_apps.md').split('\n'):
        m = re.match(r'\| (\S+) \| ([^|]*) \| `([^`]+)` \| (\S+) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|', line)
        if m:
            rows.append(dict(row=m[1], no=m[2].strip(), arch=m[3], out=m[4],
                             stop=m[5].strip(), second=m[6].strip(), printed=m[8].strip()))
    return rows

def uncovered_table():
    """docs/ifs_uncovered.md (generated by ref/native/ifs_uncovered.py,
    its own --check): the PIMOS catalogue entries the sweep never had,
    run on ref/native (2026-12-27).  -> ({no: [row dict]}, {no: the
    'No PIMOS half held' text})"""
    s = read('docs/ifs_uncovered.md')
    runs, none = {}, {}
    for line in s.split('\n'):
        c = [x.strip() for x in line.split('|')[1:-1]]
        if len(c) == 9 and (c[1].isdigit() or c[1] in ('P', 'U', 'R')):
            runs.setdefault(int(c[1]) if c[1].isdigit() else c[1], []).append(
                dict(row=c[0], text=c[2], pes=c[3], out=c[4], printed=c[5], red=c[7]))
    sec = s.split('## No PIMOS half held')[1] if '## No PIMOS half held' in s else ''
    for m in re.finditer(r'^- \*\*(\d+) ([^*]+)\.\*\* (.+)$', sec, re.M):
        none[int(m[1])] = m[3]
    return runs, none


# Which uncovered row stands for the catalogue entry: the documented goal
# on the held (or ported) text.  no -> (row, what it is).  An entry whose
# documented goal did not run is PARTIAL, with the row that did.
UNCOVERED_MAIN = {
    92: ('cmgtp_qg5_13', "INSTALL.j's PIM/m run, do(13,..), the manual's printed counts"),
    95: ('rnasa', "INSTALL 2-3's route and src/sample.goal whole, on 4 PEs (INSTALL: PIM/p 64)"),
    94: ('alignga', "INSTALL 2-3, gav/PIM/demo.com's goal (255 individuals on nodes 1..255)"),
    100: ('helic2_drs', "INSTALL 4's example on DRS, and CUI's debate of operation 7 (helic2_cui_manual)"),
}


def census_rows():
    s = read('docs/apps_plan.md')
    blk = s.split('<!-- BEGIN esp_census.py')[1].split('<!-- END esp_census.py')[0]
    out = {}
    for line in blk.split('\n'):
        c = [x.strip() for x in line.split('|')[1:-1]]
        if len(c) > 15 and c[2] in ('PIMOS', 'SIMPOS'):
            out[c[0]] = dict(no=c[1], side=c[2], missing=c[10], beyond=c[11],
                             bi_beyond=c[14])
    return out

def catalogue():
    s = read('docs/icot_software_survey.md')
    sec = s.split('## 3. The ICOT Free Software catalogue')[1].split('## 4.')[0]
    out = {}
    for line in sec.split('\n'):
        m = re.match(r'\| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| [^|]* \| (.*) \|$', line)
        if m:
            files = ['docs/nonlocal/ifs/' + f for f in re.findall(r'`([^`]+)`', m[5])]
            out[int(m[1])] = dict(name=m[2].strip(), env=m[3].strip(),
                                  lang=m[4].strip(), files=files)
    return out

def env_of_catalogue(e):
    x = e['env'] + ' ' + e['lang']
    if 'PIMOS' in e['env'] and 'SIMPOS' in e['env']:
        return 'both'
    if 'PIMOS' in e['env']:
        return 'PIMOS'
    if 'SIMPOS' in e['env']:
        return 'SIMPOS'
    if 'CESP' in x:
        return 'other'
    if 'KLIC' in x or 'KL1' in e['lang']:
        return 'UNIX-KLIC'
    return 'other'

# ---------------------------------------------------------------- rows

# The PIMOS applications run whole, their KL1 half on PIMOS and their ESP
# half on the PSI (psi/app_link.py, 2026-12-26 and -27; psi/readme/NAME.md,
# psi/test_NAME.py).  ifs_apps.md section 3 has the KL1 half alone
APP_LINKED = {
    'argus_v': 'RUNS-MATCHES: the whole of its MANUAL',
    'pax': 'RUNS-MATCHES: the parses its documentation prints',
    'logisim': "RUNS-NO-ORACLE: its README's session to its end",
    'desq': "RUNS-NO-ORACLE: its manual's session; the circuit found checked by itself",
    'consort': "RUNS-NO-ORACLE: its session to its end, with desq's ESP",
    'strtgysh': "RUNS-MATCHES: three of usage.tex's printed maps dot for dot, on 64 PEs",
    'voronoi': "RUNS-MATCHES: the manual's figure, its 16 lines",
    'cohlex': "RUNS-NO-ORACLE: its README's session to `finished co-HLEX`",
}

# A sweep row whose plain run (the archive served as held) stops at the
# archive's own text, the cause recorded from held source, and whose OURS
# variant (a file served under the name the release's command file uses,
# a mended line, GDCC v3.0 installed) runs to the row's bar: the row is
# DONE, its status naming both (2026-12-30).  name -> (variant, the
# cause, where it is written).  The variant's outcome is read from
# ifs_apps.md: its section 3 row, or for an `+alt` row (not in that
# table) the bold `**`NAME`: OUTCOME**` line of section 2; build() raises
# if neither is found, and the fold applies only when that outcome meets
# the row's bar (RUNS-MATCHES where a printed result exists).
MENDED = {
    'aya': ('aya+alt', 'the release misnames its parser `ayaparse.k1l` (README:26), which '
            'ayainst.com:4 compiles as `ayaparse`; +alt serves it as `.kl1`', 'ifs_apps.md §4'),
    'p_chal': ('p_chal_gdcc3', "written for GDCC v2.5; the held GDCC is v3.0, whose expander wants a "
               "simplex package p_chal's shell.com never loads; the variant installs v3.0 as row gdcc does",
               'ifs_apps.md §2'),
    'ppss': ('ppss_mended', "written for PIMOS 2.502 (README): melt_list ends a wrapped list in [], "
             "3.6's printer wants atom([]) (uparse.kl1 249-258); the variant wraps the tail",
             'ifs_apps.md §2'),
    'ldlib': ('ldlib_mended', "misc.kl1:10's stray `1w` (a syntax error) and two samples naming "
              "`with_macro loop, klib`, an order PIMOS 3.6's macro driver cannot expand "
              "(driver.kl1 1148-1154); the variant mends both", 'ifs_apps.md §2, §4'),
}


def variant_outcome(v, by_all, ifs_doc):
    if v in by_all:
        return by_all[v]['out']
    m = re.search(r'\*\*`%s`: (RUNS-MATCHES|RUNS-NO-ORACLE|RUNS-DIFFERS|STOPS)' % re.escape(v), ifs_doc)
    if not m:
        raise ValueError('run_everything: MENDED variant %s has no outcome in ifs_apps.md' % v)
    return m[1]


class Row:
    def __init__(s, rid, item, held, env, cls, status, nxt, bar, keys, claims=()):
        s.rid, s.item, s.held, s.env, s.cls = rid, item, held, env, cls
        s.status, s.nxt, s.bar, s.keys, s.claims = status, nxt, bar, keys, list(claims)
        s.new = ''
        s.group = None
        s.e1, s.spent = False, 0

SYSTEM = [
    # (id, item, held, status class, status, next, bar)
    ('Y1', 'SIMPOS Librarian (user-facing: catalogue, load, list a package)',
     'loader OURS `psi/librarian.py` over the 11 held .ptf; the Librarian program is lost',
     'PARTIAL', 'loader runs all 1,455 classes of 11 packages (`psi/README.md`); the Librarian program from the system menu (2026-12-02, `psi/readme/librarian_program.md`): Catalogue (held 6.1 library_utility), Compile (espc, OURS hook), Print; Execute, Save, Load, Classes, Info since 2026-12-10 (`psi/readme/simpos_tools.md`)',
     'Check, Uncompile, Delete, Predicates (answer `not stood in.`); the held librarian_class_generator in place of espc\'s class object (`docs/recreation_plan.md` S1, L3)', 'RUNS-NO-ORACLE'),
    ('Y2', 'PMACS editor', 'lost; `pmacs_window` stand-in for MENDELS',
     'PARTIAL', 'the Pmacs program from the system menu (P1, 2026-12-03, `psi/readme/pmacs_program.md`): the window swept by mouse, the EDITOR MENU, Find File / Write File / save; TM-134\'s three classes typed and saved key by key equal the printed source (`psi/test_tutorial.py`)',
     'the documented feature set, 21 of 21 (`docs/simpos/subsystems/pmacs.md` section 9, `psi/test_pmacs.py`, `psi/test_pmacs_kanji.py`: kana-kanji conversion with SKK-JISYO, the mark drawn, 2026-12-12); left: the rest of the "over 100 commands" (not printed), the 「 cursor kept as the block (`docs/recreation_plan.md` S3)', 'RUNS-MATCHES'),
    ('Y3', 'Compile, catalogue and run an ESP program inside SIMPOS', 'espc OURS (`psi/espc.py`), offline only',
     'PARTIAL', 'espc compiles held ESP offline into templates kl0 runs (MENDELS 121 classes); at run time the held Librarian copy catalogues a generated class through espc (CHAL\'s meeting.cal, 2026-12-08, psi/readme/chal.md); the Librarian program\'s Catalogue and Compile from the system menu compile TM-134\'s classes typed in Pmacs (2026-12-03, `psi/test_tutorial.py`)',
     'the held librarian_class_generator in place of espc\'s class object (recreation_plan.md L3); the ESP compiler itself is lost (E1)', 'RUNS-MATCHES'),
    ('Y4', 'SIMPOS shell, login.com Top Menu, command level', 'held `login.com` (psdpim); shell lost',
     'PARTIAL', 'login.com menu items start stand-ins; the shell (2026-12-10, `psi/readme/simpos_shell.md`) runs TM-786 p5\'s `call`, kwic\'s `alias`, kappa2\'s `shell_transient` on the held kappaLDT_process (its held usage line); the debugger gives the listener, TM-181 p4-5\'s trace and error window word for word, spy points and the inspector',
     'the open decisions of `psi/readme/simpos_shell.md` (built-ins beyond the held ones, an interpretive trace mode, the error hook in the live view)', 'RUNS-MATCHES'),
    ('Y5', 'PIMOS boot from the held CSP (P5b)', '`pimmcsp.ptf`, `pimm.MEkbn`, `pimm_ipl.kbn` (psdpim, pimosobj)',
     'IN-FLIGHT', 'P5b agent in flight: `docs/pimos_roadmap.md` §9',
     'P5b agent: boot to the prompt with the CSP replacing our loader', 'RUNS-NO-ORACLE'),
    ('Y6', 'Held PIM/m microcode on ref/pu and the Bluespec PU (U3e)', '`pimm.MEkbn` (psdpim)',
     'PARTIAL', 'runs in part: matched counts and stops in `ref/pu/STATE.md`',
     'microcode batches (§4 B2)', 'RUNS-MATCHES'),
    ('Y7', 'PIMOS 3.6 boot objects', '`pimosobj.tar.Z` (35 members: .sav, .kbn, .com)',
     'DONE', 'boot to the shell prompt on pimm.py and in lockstep on the core (`docs/pimos_roadmap.md`)',
     'none (P5b replaces our loader)', 'RUNS-NO-ORACLE'),
]

def build():
    rows = []
    sweep = sweep_table()
    census = census_rows()
    cat = catalogue()
    js = json.loads(read('docs/ifs_sweep_results.json'))
    shell_src = read('ref/pimm/lockstep_shell.py')
    apps = set(re.findall(r"APPS\['([a-z0-9_]+)'\]", shell_src)) | \
        set(re.findall(r"^    '([a-z0-9_]+)': \(\(", shell_src, re.M))
    all_tracked = tracked()
    tset = set(all_tracked)

    # S: the IFS sweep rows (variants folded in)
    base = [r for r in sweep if not re.search(r'\+alt$', r['row'])]
    variants = {'h907_nogc': 'h907_nseq', 'h907_shell': 'h907_nseq',
                'multialign_run': 'multialign', 'ldlib_mended': 'ldlib',
                'p_chal_normon': 'p_chal', 'p_chal_gdcc3': 'p_chal',
                'mgtp_tarZ': 'mgtp', 'rodin_run': 'rodin', 'ppss_mended': 'ppss'}
    by = {r['row']: r for r in base}
    by_all = {r['row']: r for r in sweep}
    ifs_doc = read('docs/ifs_apps.md')
    covered_no = set()
    for r in base:
        if r['row'] in variants:
            continue
        name = r['row']
        vs = [v for v, b in variants.items() if b == name]
        for n in re.findall(r'\d+', r['no'].split('/')[0])[:1]:
            covered_no.add(int(n))
        cen = census.get(name)
        env = 'both' if (r['out'] == 'NEEDS-SIMPOS' or cen) else 'PIMOS'
        instr = js.get(name, {}).get('instructions')
        st = r['out'] + (': ' + r['stop'] if r['stop'] not in ('-', '') else '')
        if instr:
            st += f' ({instr:,} instr.)'
        for v in vs:
            st += f'; {v}: {by[v]["out"]}'
            if by[v]['stop'].startswith('- (waits at its own prompt'):
                st += ' ' + by[v]['stop'][2:]   # the application waiting for input (owner 2026-12-31)
        st += ' (ifs_apps.md §3)'
        out = r['out']
        cls = {'RUNS-MATCHES': 'DONE', 'RUNS-NO-ORACLE': 'DONE'}.get(out, out)
        printed = r['printed'] if r['printed'] not in ('none', '') else ''
        pv = ''
        for v in vs:
            if by[v]['printed'] not in ('none', '') and not printed:
                printed, pv = by[v]['printed'], v
        # E1: the row, its +alt (second stop) or a variant ends at its budget
        at_budget = [x for x in [name] + vs if by[x]['stop'] == 'budget' or by[x]['second'] == 'budget']
        if r['second'] not in ('', '-'):
            st += f'; +alt: {r["second"]}'
        if out == 'RUNS-NO-ORACLE' and pv and by[pv]['out'] == 'BUDGET':
            cls = 'BUDGET'
            nxt = f'E1 speed: {pv} (the documented query) spends its budget'
        elif out == 'RUNS-NO-ORACLE' and pv and by[pv]['out'] not in ('RUNS-MATCHES', 'RUNS-NO-ORACLE'):
            # the variant that carries the printed result (the documented
            # query) has not printed it: the row takes its class (since
            # E1, 2026-12-04, multialign_run stops at memory)
            cls = by[pv]['out']
            nxt = f'{pv} (the documented query): {by[pv]["stop"][:90]}'
        elif out == 'RUNS-NO-ORACLE' and name + '_run' in vs \
                and by[name + '_run']['out'] not in ('RUNS-MATCHES', 'RUNS-NO-ORACLE'):
            # the documented execution after the compile (rodin_run,
            # 2026-12-15): the row is done when that runs, not the compile
            v = name + '_run'
            cls = by[v]['out'] if by[v]['out'] != 'BUDGET' else 'BUDGET'
            nxt = (f'E1 speed: {v} (the documented run) spends its budget' if by[v]['out'] == 'BUDGET'
                   else f'{v} (the documented run): {by[v]["stop"][:90]}')
        elif out == 'RUNS-DIFFERS':
            nxt = 'the difference (ifs_apps.md §4)'
        elif out == 'RUNS-NO-ORACLE':
            nxt = 'none (done bar met)'
        elif r['stop'] == 'budget':
            nxt = 'E1 speed: spends its budget'
        else:
            nxt = r['stop'][:90]
            if at_budget:
                nxt += '; ' + ', '.join(x if x != name else '+alt' for x in at_budget) + ' spends its budget (E1)'
        # schedule-dependent values (owner decision 2026-12-31, ifs_sweep
        # CLASSIFY `schedule`): a value some seeded schedule prints counts
        # as matched; the row's next step names only what still differs
        sched = re.findall(r'(?:\(|; )([^;()]+): schedule-dependent, matched under seed (\d+)', r['stop'])
        if sched and out in ('RUNS-DIFFERS', 'RUNS-MATCHES'):
            note = '; '.join(f'{f} schedule-dependent, matched under seed {n}' for f, n in sched)
            diff = re.findall(r'(?:\(|; )([^;()]+): differs', r['stop'])
            nxt = (f'the difference in {", ".join(diff)} (ifs_apps.md §4); {note}' if out == 'RUNS-DIFFERS'
                   else f'none (done bar met; {note})')
        if cen:
            nxt += f'; ESP half: B1 + {cen["beyond"]} SIMPOS classes / {cen["bi_beyond"]} built-ins beyond MENDELS (census)'
            if cls == 'DONE' and (cen['beyond'] or cen['bi_beyond']):
                # the KL1 half runs to its end, the ESP half does not yet
                # (colodex, 2026-12-15): the row stays open on its ESP half
                cls = 'NEEDS-SIMPOS'
                nxt = nxt.replace('none (done bar met)', 'the KL1 half done')
        if name in MENDED and out in ('STOPS', 'NEEDS-OTHER'):
            v, cause, where = MENDED[name]
            vout = variant_outcome(v, by_all, ifs_doc)
            if vout == 'RUNS-MATCHES' or (vout == 'RUNS-NO-ORACLE' and not printed):
                cls, nxt = 'DONE', 'none (done bar met by the OURS variant)'
                st = (f'{vout} by the OURS variant {v}; as shipped {out}: '
                      f'{r["stop"]}, {cause} ({where})')
        if name in LINKED:
            # both halves run (psi/pimos_esp.py, 2026-12-26): the tape's facts
            cls, st, nxt = 'DONE', LINKED[name].format(**linked_facts(name)), 'none (done bar met)'
            if st.startswith('RUNS-DIFFERS'):
                cls, nxt = 'RUNS-DIFFERS', 'the difference (psi/readme/%s.md)' % name
        if name in ('mendels', 'kl1graph'):
            cls = 'IN-FLIGHT'
            nxt = ('MENDELS agent in flight: `psi/MENDELS_STATE.md`' if name == 'mendels' else
                   'kl1graph agent in flight (bring-up from its compiled checkpoint)')
        if name == 'gog_kl1':
            # 2026-12-27 (psi/readme/gog_kl1.md, psi/test_gog_kl1.py)
            cls = 'DONE'
            st = ('INSTALL.e\'s make.com compiles the 48 modules on ref/native; 228 ESP classes compile '
                  '(none refused); OPERATION.e\'s session runs to its end, every '
                  'step, GOG playing white on 4 PEs (RUNS-NO-ORACLE), 6.3\'s judgement as it says')
            nxt = 'none (done bar met); the open items: psi/readme/gog_kl1.md'
        if name in APP_LINKED:
            cls, nxt = 'DONE', 'none (done bar met)'
            st = APP_LINKED[name] + f'; psi/{name}.py on psi/app_link.py; the KL1 half alone: ' + st
        if name == 'cbcdss':
            # both halves linked, outside the sweep (2026-12-27)
            cls = 'DONE'
            st = 'both halves run (psi/cbcdss.py); three outputs equal to the held files'
            nxt = 'none (done bar met: `psi/readme/cbcdss.md`)'
        bar = 'RUNS-MATCHES' if printed else 'RUNS-NO-ORACLE'
        if name in APP_LINKED:
            bar = APP_LINKED[name].split(':')[0]
        if name == 'examds':
            # 2026-12-27 (psi/readme/examds.md, psi/test_examds.py)
            cls, bar = 'DONE', 'RUNS-MATCHES'
            st = ('both halves linked, to the main menu\'s exit: the packet switch\'s broken part named, its '
                  'seven outputs the authors\' recorded sequence; the learning writes the archive\'s '
                  'mdl_tree3 and mdl_tree4 (RUNS-MATCHES); the simulator RUNS-NO-ORACLE')
            nxt = 'full_adder.mdl not held; the editor and the learning\'s windows not driven: psi/readme/examds.md'
        if name == 'objects':
            bar = 'RUNS-NO-ORACLE'
        e1 = bool(at_budget) and name not in ('mendels',) and name not in LINKED and name not in APP_LINKED
        spent = max(js.get(x, {}).get('instructions', 0) or 0 for x in [name] + vs)
        arch = NL + 'ifs/' + r['arch']
        rows.append(Row('S:' + name, f'{name} (No. {r["no"]})', '`ifs/' + r['arch'] + '`',
                        env, cls, st, nxt, bar, [name], [arch]))
        rows[-1].e1, rows[-1].spent = e1, spent

    # E: SIMPOS-only ESP applications (census)
    simpos_files = {}
    for no, e in cat.items():
        simpos_files[no] = e['files']
    for name, c in census.items():
        if c['side'] != 'SIMPOS':
            continue
        no = int(c['no'])
        covered_no.add(no)
        files = [f for f in cat[no]['files'] if f.endswith(ARCH)]
        note = ''
        if name == 'utter':
            note = '; held ICOT objects fts/qxt/sancho2/tour.ptf run on kl0 before espc output'
        if name == 'kappa2':
            note = '; held ICOT object kappa.ptf'
        cls, st, nxt = 'NOT-RUN', f'census only: {c["missing"]} SIMPOS classes missing, {c["beyond"]} beyond MENDELS, {c["bi_beyond"]} built-ins beyond (apps_plan.md §1 E5){note}', 'B1 (SIMPOS basics), then its census gap'
        if name == 'chal':
            # 2026-12-08 (psi/readme/chal.md, psi/test_chal.py)
            cls = 'DONE'
            st = ('the README\'s session runs to halt on kl0 with the stand-ins; both meetings\' solutions '
                  'match the README as sets (RUNS-MATCHES; differences listed in psi/readme/chal.md)')
            nxt = 'none (the clock, the atom order: psi/readme/chal.md)'
        if name == 'txtstrct':
            # 2026-12-08, 2026-12-27 (psi/readme/txtstrct.md, psi/test_txtstrct.py)
            cls = 'DONE'
            st = ('in CTX\'s window make_txt and make_wmdata run from the held example; from the held .txt '
                  'the .init is the held one line for line (RUNS-MATCHES on that intermediate oracle); '
                  'rule_interpreter\'s five phases end (no held result); the structure display draws the whole '
                  'example and ends at its EXIT (RUNS-NO-ORACLE); compile turns txt_struct.rule into 420 of '
                  'the held out_ph*.esp\'s 422 rules, none different (RUNS-MATCHES; all 423 as one class are too '
                  'large for KL0, the held ones are five)')
            nxt = 'none: every command of the menu runs (psi/readme/txtstrct.md)'
        if name == 'knov':
            # 2026-12-09 (psi/readme/knov.md, psi/test_knov.py)
            cls = 'DONE'
            st = ('the manual\'s session runs from the system menu to its end on kl0 with the stand-ins; '
                  'Figs. 4-5, 4-13 and 4-15 match line for line (RUNS-MATCHES; differences listed in '
                  'psi/readme/knov.md); inference, contradiction detection and the database Modify run '
                  'once each (the manual prints XX: no oracle)')
            nxt = 'hypothesis Save and the debug inference mode not driven: psi/readme/knov.md'
        if name == 'kappa2':
            # 2026-12-26 (psi/readme/kappa2.md, psi/test_kappa2.py)
            cls = 'DONE'
            st = ('compiled from the held source (770 classes, 11 of them from kappa.ptf); the manual\'s session '
                  'runs from login to TERMINATE on kl0 with the stand-ins: volume, files, database, RUNNING, the '
                  'schema gene, the loading utility, the commands of section 6, BACKUP, LOAD/UNLOAD, INDEX '
                  'MAINTENANCE, DATABASE CHECKER, an NF2 card sheet, a user, a report, SHUTDOWN; Table A\'s Case 1 and Case 2 '
                  '(6.2.1) and the records of 5.3.2 read back match (RUNS-MATCHES; differences listed in '
                  'psi/readme/kappa2.md)')
            nxt = ('NF2 beyond a card sheet, the backup of a whole database, and the sample databases '
                   'kappa2d1-d3 not driven: psi/readme/kappa2.md')
        if name == 'utter':
            # 2026-12-09 (psi/readme/utter.md, psi/test_utter.py); re-run 2026-12-10; done bar 2026-12-26
            cls = 'DONE'
            st = ('the held fts/qxt/sancho2/tour.ptf run USAGE 1-4.4 on kl0 with the stand-ins. Held route '
                  '(default): the first turn to its utterances, then the held fts##estimate @274 '
                  'vector_element index 0 of 0 (the held knowledge_evaluater\'s slip; the held program\'s '
                  'own exception). OURS --route repair (owner decision (b), 2026-12-10: knowledge_evaluater '
                  'recompiled from its held source with Eval passed on): the generator writes the first '
                  'turn\'s three sentences (F6 rows e5, f4, 39, 2d, 6a; kanji_28 OURS-SUBSTITUTE), the second '
                  'turn (USAGE 4.3) gives an empty utterance list, and USAGE 4.4\'s halt (2026-12-26) writes '
                  '`halt system !!` / `return debugger`; the debugger prints `> Success !!` (RUNS-NO-ORACLE: '
                  'USAGE prints no dialogue)')
            nxt = ('USAGE 2\'s Package menu and 3\'s trace menu not driven (the debugger stand-in has no '
                   'menu); F6-11\'s sign from the held schSTdf words run (psi/readme/utter.md)')
        if name == 'disc':
            # 2026-12-09 (psi/readme/disc.md, psi/test_disc.py); done bar and route 1, 2026-12-26
            cls = 'DONE'
            st = ('compiles whole; INSTALL 3\'s second route runs from the system menu and writes '
                  'display1.data, display2.data and bunmyaku.view as the held ones (RUNS-MATCHES); with the owner\'s decisions of 2026-12-09 (create/3 with an unbound '
                  'pathname an OURS scratch file; a scrolling menu\'s inside in characters, INFERENCE) '
                  'on to the display, its chapter and paragraph, waiting for input (INSTALL 3\'s end); '
                  'INSTALL 3\'s first route (2026-12-26): ex_bunkaiseki on the held Data:test.doc stops in '
                  'the held sentence.esp (an unbound key stored, then `is` on an unbound operand, after two '
                  'empty lines, where the code needs three: FINDING, not our reader, gap G2 2026-12-27); OURS '
                  '--route syntax_repair (a third empty line) parses all 12 sentences with unilingua '
                  '(builtin class INFERENCE) and runs through to the display (RUNS-NO-ORACLE)')
            nxt = ('the display\'s other commands not driven; owner question: keep syntax_repair past the '
                   'held stop: psi/readme/disc.md')
        if name == 'icotext':
            # 2026-12-09, -10, -26 (psi/readme/icotext.md, psi/test_icotext.py, test_icotext_lax.py)
            cls = 'PARTIAL'
            st = ('runs from the system menu (OURS item) to its own exit: a sentence typed or picked from the '
                  'file goes through LAX (the held IFS 37 interpreter on the held source.lax) and SAX (OURS '
                  'starter and grammar on the printed RDG tables) to the drawn semantic structure and the '
                  'generated sentence; morpheme, dependency and semantic windows, correction and 再解析, '
                  'division, settings; all 17 sample sentences analysed; LAX matches the held sample '
                  '(dummy_ki.esp), SAX the printed output format')
            nxt = ('再解析 from the dependency window fails (FINDING: held ict_gen overwrites its data); the '
                   'grammar is OURS (rdg_v26_4 not held); the owner questions in psi/readme/icotext.md')
        if name == 'fuzclust':
            # 2026-12-09 (psi/readme/fuzclust.md, psi/test_fuzclust.py)
            cls = 'RUNS-NO-ORACLE'
            st = ('compiles whole (held fonts converted to f822); from "GRAPE system" the coordinator, '
                  'problem and participant menus run (RUNS-NO-ORACLE); with the owner\'s OURS datagram '
                  'loopback (2026-12-10) the one-PSI party (this node chosen) starts its participant, which '
                  'is told the problem through the loopback and opens its window, the knowledge tree and '
                  'the input window (owner decision 2, a drawn window given a superior, OURS); objects '
                  'typed are drawn as nodes, and the participant reports fuzzy_clustering(20); with owner '
                  'decision 4 (get_atom_string/3 fails on a structure, INFERENCE) the data manager makes '
                  'the average tree (class average_tree, GRAPE-local, INTERPOLATED, 2026-12-12); three '
                  'objects open the similarity matrix, a similarity entered with its meter is drawn and '
                  'sent, the fuzzy clustering (class fuzzy_clustering, GRAPE-local, RECONSTRUCTED-FROM-'
                  'MANUAL, owner decision 5, 2026-12-12: the alpha-cuts of the max-min transitive '
                  'similarity relation) gives the tree drawn; a second value, the matrix\'s end and the '
                  'next state make the average tree; since 2026-12-26 (owner decision 11 (a): its later '
                  'messages and class ahp INTERPOLATED, GRAPE-local) every phase of README 1 runs: similar '
                  'attributes, attributes, the Extended ISM, AHP and the objective decision tree with its '
                  'weights, then 終了, which ends every GRAPE process; '
                  '単数 gives an empty party (held), refused at its first send')
            nxt = ('the side routes not driven: del and undel, その他 (another phase), 更新, the range '
                   'menu\'s はい, 木 / 枝 / 葉 of the tree window, talk and message; a party of two PSIs '
                   'needs a network (psi/readme/fuzclust.md "Not driven")')
        if name == 'papyrus':
            # 2026-12-10 (psi/readme/papyrus.md, psi/test_papyrus.py)
            cls = 'PARTIAL'
            st = ('ICOT\'s own compiled packages (the ten held .pak files) run on kl0; from "PAPYRUS" '
                  '(OURS item) the PROOF EDITOR (manual Fig. 4), Load, the theorem name and a=>(a=>b)=>b, '
                  'drawn as goal 1 as manual 3.9 prints it (RUNS-NO-ORACLE); second milestone (2026-12-10, '
                  'owner decisions 1-2): classes made at run time from a class term are catalogued; manual '
                  '3.9 step 1 (deFinition compiles implication_logic, seT up makes it the default), Load, '
                  'structure mode, Prover, DO IT, "Proving start ..."; the prover passes nj_prover big/2\'s '
                  'pmi c6 on an integer (F6 ninth milestone, decision F6-6: an integer takes the constant '
                  'target, syspsi SWT) and nj_prover @15c\'s pmi ce on a vector whose element 0 is a vector (F6 '
                  'tenth milestone, decision F6-10: the key is the length N); the prover prints "Proving '
                  'success !!"; with the held asserted clauses read (F6 eleventh milestone, decisions '
                  'F6-16/17: the macro and type classes\' clauses, HELD, tried in the source\'s order) '
                  'both routes ask the types of a and b, prove a=>(a=>b)=>b and press the proof '
                  '(`*1.` in the proof buffer); the main pane keeps goal 1 (window clean-up, 2026-12-13); '
                  'manual 3.9 step 3 (filter-class milestone, 2026-12-14): Extract writes "Extracting start '
                  '..." and "end." (manual 3.5) through the filter classes system_filter##nj and '
                  '##implication_logic, RECONSTRUCTED-FROM-MANUAL (p16, p26-27; the body the held mu '
                  'filter\'s evaluator, INFERENCE; not held: system_filter.pak holds only mu), the program '
                  'lambda(X,lambda(Y,app(X,Y))); with the P_TERM execution system on PIMOS (psi/papyrus_link.py, '
                  '2026-12-27) execute shows it in the EXECUTION WINDOW and C-x C-z ends PAPYRUS (manual 3.7); '
                  'ICOT\'s saved proof imp_test gives the program saved with it (RUNS-MATCHES), and primes, the '
                  'logic mu\'s, runs: 2 3 4 5 9 7 0 typed, 2357 and OK written (RUNS-NO-ORACLE); Save writes what '
                  'ICOT\'s wrote for imp_test, press and Delete too (test_papyrus_edit.py)')
            nxt = ('inside the Utility, lemmA and tRee menus (manual 3.3-3.4), not tried; owner decision: the blank '
                   'SIMPOS writes before a bracketed operand (psi/readme/papyrus.md)')
        if name == 'cal_esp':
            # 2026-12-10 (psi/readme/cal_esp.md, psi/test_cal_esp.py)
            cls = 'PARTIAL'
            st = ('cal2.12 (the CAL processor) compiles whole (45 classes, no refusal since espc new_atom/1, F6 tenth); '
                  'from "CAL" (OURS place) the CAL window, context tree and current context windows; '
                  'Fig. 1\'s alg goal and the manual\'s linear-solver session answered as printed '
                  '(max = 7 at x = 3, y = 2; +inf; -inf; max = 5), then halt. (RUNS-MATCHES); the '
                  'manual\'s smplx:clear is not in the held solver; --route contexts runs 4.4.1\'s '
                  'commands (retrieve answers no on the held code, F6-18; context true; save; all_clear; '
                  'load yes, F6-19; RUNS-NO-ORACLE); --route fgcs88 the five goals of FGCS\'88 demonstration 5B, '
                  'answered as printed (RUNS-MATCHES, 2026-12-27); deb2.12 (the CAL debugger) not run')
            nxt = ('the CAL debugger (deb2.12) and the context tree\'s node names (initial_set/2 '
                   'protocol): psi/readme/cal_esp.md')
        if name == 'kwic_esp':
            # 2026-12-12 (psi/readme/kwic_esp.md, psi/test_kwic_esp.py)
            cls = 'PARTIAL'
            st = ('espc over the held kwic-esp-002 source: 109 classes, 107 compiled (+5 OURS), 0 dropped, '
                  '5 predicates refused (14 with the OURS built-ins off: espc compiles new_atom/1 and value/2 since F6-15); from "KWIC" (OURS place) the '
                  'top menu "KWIC system_N" with the five items of kwman.tex Fig. fiKwSysRoot, and its exit; '
                  'INSTALL (4) dtc and INSTALL (5) dbm in the shell to their ends on the held subset 5G.cil '
                  '+ db/idiom (db29s##declaration_table, dic and its indexes catalogued and saved; '
                  'RUNS-NO-ORACLE), through OURS built-ins new_atom/1, value/2, apply/2 behind one flag '
                  '(owner decision 1, until F6 settles their opcodes); the keyword sheet (kwman.tex 2.2.1.1) '
                  'with its items, its command window and its end (2.2.1.2) (RUNS-MATCHES the text; the '
                  'figures are blank); a search to its 837 cases, and kwod.tex\'s プリンタ出力 of them, 53 pages through the '
                  'printer\'s spooler (2026-12-27, psi/readme/spooler.md; RUNS-NO-ORACLE); the keyword editor (2.2.2, 2026-12-26) opens with the manual\'s '
                  'placement click, saves a keyword (キーワードを保存する) and searches with it (検索を行う, 2026-12-27): '
                  '132 matches in 20 sentences, 131 counted from the held text and one idiom compound; '
                  'the results window shows them centred and reversed, scrolls and ends (kwod.tex; RUNS-MATCHES)')
            nxt = ('the results window\'s other commands (kwod.tex), then the other '
                   'top-menu items (psi/readme/kwic_esp.md)')
        if name == 'cil':
            # 2026-12-15, follow-ups 2026-12-16 (psi/readme/cil.md, psi/test_cil.py)
            cls = 'PARTIAL'
            st = ('espc over the held source: 150 ESP classes compile (0 dropped, 0 failed, 103 predicates '
                  'refused, the kl0 capsule\'s machine built-in wrappers); '
                  '`call cil_install` in the shell runs the held SPEC compiler over every .spec file to '
                  '"!!install end !!" (186 classes catalogued and loaded, none refusing: bind_hook/2 is '
                  'blt 8a since 2026-12-16); from "spec" (OURS login.com item) the coordinator, spec_es, '
                  'the workspace, the command menu clicks 「モジュール」 then 環境設定をする (do_menu/1 '
                  'writes `environment.`), the capsule cil and the manual\'s goal `A = {a/1},  B= A!a.` '
                  'answered A => {a/1}, B => 1, 成功 (RUNS-MATCHES workspace.tex §2.5; the manual\'s '
                  'English `yes`); the tracer, the inspector, the graphic inspector and the editor open '
                  'from the coordinator, and the tracer, the inspector and the editor end on 「終了」 '
                  '「はい」 (the tracer\'s and inspector\'s windows killed); the manual\'s a(X) typed and compiled in the '
                  'editor and traced (2026-12-27): every line of tracer.tex\'s printed trace, in order')
            nxt = ('inspecting a variable, the browser (psi/readme/cil.md Open)')
        if name == 'sum':
            # 2026-12-10 (psi/readme/sum.md, psi/test_sum.py)
            cls = 'PARTIAL'
            st = ('109 classes compile (title.v32 skipped, as INSTALL allows); from the debugger with '
                  'MAN.j\'s line the Summarizing Program loads GOLF, analyses its 16 simple sentences and '
                  ':eval weighs them, to > Success !!, on the OURS .con route (no .con held; the held route '
                  'asks TextName> again); RUNS-NO-ORACLE; 世界知識未登録語の抽出 stops on a held slip '
                  '(sub.v32 append_string/3); the Man-machine Interface, its twelve window classes rebuilt (not held; '
                  'RECONSTRUCTED-FROM-MANUAL), runs MAN.j 2 (2)\'s example whole, both 印刷 printed (2026-12-27); the '
                  'World Knowledge Editor (2026-12-26) runs from MAN 3\'s line to 終 and > Success !!, '
                  'its backup writing wk.v32\'s 260 facts; MAN 3 (3)\'s save window not drawn')
            nxt = 'the .con route (open decision 1), MAN 3 (3)\'s save window (psi/readme/sum.md)'
        if name == 'gog_esp':
            # 2026-12-10 (psi/readme/gog_esp.md, psi/test_gog_esp.py)
            cls = 'PARTIAL'
            st = ('227 classes compile (cgscmp.com\'s list, HELD; 17 predicates refused, 2026-12-10, the '
                  'joseki learning tool among them); from "CGS" in the system '
                  'menu a game runs (OPERATION.e 3, 5, 6.1, 6.3, 6.4): DEMO, start, a black move, a white '
                  'move, black\'s pass, [end], [yes], the clocks on a virtual clock (owner decision 1, '
                  'OURS), RUNS-NO-ORACLE; [yes] brings back the setup Menu '
                  'and the route waits for a click; --route score runs the strength analysis '
                  '(blt 6c on a float, F6 tenth milestone, decision F6-12) and stops at the judgement '
                  'display, which shows the territories, komi and "white 5.5 ahead" as OPERATION.e 6.3 '
                  'describes (putf\'s \\N.Md and ~ modifier, F6 eleventh milestone, INFERENCE from kwic-esp '
                  'fncSPutf.esp), then waits for the 5th move')
            st += ('; --route operation runs 6.2\'s undo, 7\'s [exit] and 8\'s [QUIT], --route setup 4\'s '
                   'setup sheet and a game against GOG, on the default route since 2026-12-27 (a cut in a '
                   'primary goes back to the send, kl0.METHOD_CUT, INFERENCE from the held cuts); the analysis mode '
                   '(2026-12-27) on FGCS\'88 demonstration 18: the 40-move ladder and the four captures as '
                   'printed (RUNS-MATCHES), the candidate values version 8.1\'s, not the page\'s 3.0 (FINDING)')
            nxt = ('owner question 8b: accept the cut of a primary for every program (recommended; '
                   'psi/readme/gog_esp.md)')
        if name == 'euod':
            # 2026-12-10; the documented session's end 2026-12-26 (psi/readme/euod.md, psi/test_euod.py)
            cls = 'DONE'
            st = ('compiles whole but one held defect (3 items of wffed1.esp), held fonts converted to '
                  'f822; its manual TR-886 (read 2026-12-28) gives the RECONSTRUCTED top level, and its sessions '
                  'match (routes guide, mylogic, types): from "EUODHILOS" (OURS item) the LOGIC menu, ** new ** pred, SYNTAX, the slide p105 syntax typed, save, '
                  'make: the held generator writes the parser, unparser and fb classes and the held '
                  'Librarian copy catalogues them (" Generated "); test parses A&(A>B) as formula, '
                  'formula1, formula2 ... success. (p105); INFERENCE_RULE, ** new **: the rule >E '
                  '(A, A>B / B, p105) written and saved; SHEET_OF_THOUGHT, ** new **: [A] and [A>B] '
                  'assumed, both from-clicked, RETURN, >E chosen: B derived under them, (>E{1,2}) '
                  '(RUNS-MATCHES p107\'s printed forward derivation); the route p107 (2026-12-27): the '
                  'backward derivation (&I), the interpolated one (search_rule) and the two proof '
                  'fragments joined and separated at B, each the tree p107 prints; '
                  'FGCS\'88 demonstration 6A (2026-12-27): the type theory and Hoare proofs whole, the dynamic logic '
                  'proof\'s visible half and the three input tools as printed (RUNS-MATCHES); '
                  '`print` and the file listing print through the spooler (2026-12-27, psi/readme/spooler.md)')
            nxt = 'none (done bar met)'
        rows.append(Row('E:' + name, f'{cat[no]["name"][:60]} (No. {no})',
                        ', '.join('`' + f[len(NL):] + '`' for f in files), 'SIMPOS', cls, st, nxt,
                        'RUNS-MATCHES' if name in ('chal', 'txtstrct', 'knov', 'disc', 'cal_esp', 'kappa2', 'euod') else 'RUNS-NO-ORACLE',
                        [name], files))

    # C: catalogue entries with no sweep or census row
    unc_runs, unc_none = uncovered_table()
    for no, e in sorted(cat.items()):
        files = e['files']
        claims = [f for f in files if f.endswith(ARCH)]
        if no in covered_no:
            # still claim every file of the entry
            if claims:
                rows[-1].claims += []  # (claimed below via catalogue_claims)
            continue
        env = env_of_catalogue(e)
        lang = e['lang']
        if not files:
            cls, st, nxt, bar = 'LOST', 'catalogue page links no file (IFS_MANIFEST.md §1)', 'see `docs/recreation_plan.md`', 'n/a'
            env = 'SIMPOS' if 'SIMPOS' in e['env'] else 'other'
        elif no in (1, 2, 3, 4, 72, 78, 85):
            cls, st, nxt, bar = 'ORACLE', 'system / oracle already in use (apps_plan.md §5, §7)', 'none', 'n/a'
            env = 'SYSTEM' if no in (2, 3, 4) else 'UNIX-KLIC'
            claims = [c if c in tset else NL + os.path.basename(c) for c in claims]
        elif env in ('PIMOS', 'both') and no in unc_none:
            # docs/ifs_uncovered.md "No PIMOS half held" (2026-12-27)
            see = re.search(r"IFS (\d+), the sweep's row (\w+)", unc_none[no])
            if see:
                cls, nxt = 'SEE-ROW', f'see S:{see[2]}'
            else:
                cls, nxt = 'LOST', 'the PIMOS half (not held)'
            st, bar = 'no PIMOS half held (ifs_uncovered.md): ' + unc_none[no][len('No PIMOS half is held. '):][:150], 'n/a'
        elif env in ('PIMOS', 'both') and no in UNCOVERED_MAIN:
            main, what = UNCOVERED_MAIN[no]
            urs = {u['row']: u for u in unc_runs.get(no, [])}
            u = urs[main]
            others = '; '.join(f"{x['row']} {x['out']}" for x in unc_runs[no] if x['row'] != main)
            st = f"{main} ({u['text']}, {u['pes']} PEs): {u['out']}, {what}; {others} (ifs_uncovered.md)"
            printed = u['printed'] not in ('', 'none')
            bar = 'RUNS-MATCHES' if printed else 'RUNS-NO-ORACLE'
            if u['out'] == bar or (u['out'] == 'RUNS-MATCHES'):
                cls, nxt = 'DONE', 'none (done bar met)'
            else:
                ok_rows = [x['row'] for x in unc_runs[no] if x['out'] in ('RUNS-MATCHES', 'RUNS-NO-ORACLE')]
                cls = 'PARTIAL' if ok_rows else u['out']
                nxt = f"{main} (the documented goal): {u['out'][:90]}"
        elif env in ('PIMOS', 'both'):
            cls, st = 'NOT-RUN', 'no sweep row; a PIMOS half to find (apps_plan.md §5)'
            nxt, bar = 'read the archive: add a sweep row or record the absence', 'RUNS-NO-ORACLE'
        elif env == 'SIMPOS':
            cls, st, nxt, bar = 'NOT-RUN', 'SIMPOS entry held under unix/ (apps_plan.md §4)', 'B1, then an ESP census row', 'RUNS-NO-ORACLE'
        elif env == 'UNIX-KLIC':
            k = kl1_bytes(claims)
            cls, st = 'NOT-TARGET', f'KLIC; {k:,} bytes of KL1 (apps_plan.md §7)' + ('; not a target (owner decision 8, 2026-12-03: only the 21 KLIC 2.002 test/ programs are ported)' if k else '')
            nxt, bar = 'none', 'n/a'
        else:
            cls, st, nxt, bar = 'NOT-TARGET', f'{lang[:40]}: not KL1/ESP (apps_plan.md §7)', 'none (host oracle at most)', 'n/a'
        rows.append(Row(f'C:{no}', f'{e["name"][:60]} (No. {no})',
                        ', '.join('`' + f[len(NL):] + '`' for f in claims[:3]) + (' ...' if len(claims) > 3 else '') or '(none)',
                        env, cls, st, nxt, bar, [], claims))
    cat_claims = [f for e in cat.values() for f in e['files'] if f.endswith(ARCH)]
    cat_claims += [NL + x for x in EXTRA_CLAIMS]

    # R: contract research, one row per project
    R_READ = {
        ('95', 'DH7-16'): ('NEEDS-OTHER',
            'read 2026-12-30: DeepForest 0.71\'s PIMOS half (pimos/contour.kl1, traverse.kl1, Readme 6, 8) reads its '
            'data through file:open/4, a module neither the archive nor PIMOS 3.6\'s source defines; nucleotide data only '
            '(Readme 6), and the held sample.pl is the UNIX half\'s',
            'a file module (OURS stand-in) and a nucleotide data set'),
        ('95', 'DH7-6'): ('NEEDS-OTHER',
            'read 2026-12-30: the PIMOS engines (pim/MGTPst.kl1, DLGst.kl1; documents/manual.tex 310-330: '
            'compile(["DLGst.kl1","foo.kl1"]), dlg:do(128,10,Ans,N)) run a problem made by mg2kl1, which is KLIC '
            '(src/mg2kl1.kl1, unix/klicio I/O); KLIC is not a target (owner decision 8)',
            'mg2kl1 output for hase2.mg (a KLIC run) or an OURS port of mg2kl1'),
        # 2026-12-31: the manual's queries [4] and [5] (lrparser_rd) run to
        # their end; [2] and [3] (lrparser, the demand-driven balancer) never
        # return, the program's own deadlock (ifs_uncovered.md notes)
        ('96', 'DH8-12'): ('UNCOVERED', 'rlrpar',
                           'the demand-driven balancer of queries [2] and [3] waits for a processor number '
                           'held by goals that wait in turn (INFERENCE from parser_main.kl1 129-133, gram21.kl1 '
                           '103-111 and five traced runs; the random balancer runs, more numbers run further)'),
        ('96', 'DH8-16'): ('NEEDS-OTHER',
            'read 2026-12-30: DeepForest 0.72 (Readme 3-6) is KLIC (src/unix, test.com); its src/pimos holds the same '
            'contour/traverse as 95/DH7-16, with file:open/4 undefined on PIMOS',
            'as 95/DH7-16'),
        ('98', 'DH10-18'): ('NOT-TARGET',
            'read 2026-12-30: DeepForest 1.0 as a web service (Readme: httpd, cgi-bin, make in version1_0), '
            'KLIC and C on UNIX (version1_0/Makefile: KLIC = klic); no PIMOS half',
            'none (UNIX-KLIC, owner decision 8)'),
    }
    cr = NL + 'ifs/contract-research/'
    projs = sorted({tuple(p[len(cr):].split('/')[:2]) for p in all_tracked
                    if p.startswith(cr) and p.count('/') >= cr.count('/') + 2
                    and not p[len(cr):].split('/')[0].endswith('_report')})
    for yr, d in projs:
        pdir = cr + yr + '/' + d + '/'
        files = [p for p in all_tracked if p.startswith(pdir)]
        archs = [p for p in files if p.endswith(ARCH)]
        txt = ''
        for p in files:
            if os.path.basename(p).lower().startswith(('readme', 'install')):
                txt += read(p).lower()
        tags = [k for k in ('pimos', 'pim/m', 'klic', 'simpos', 'java', 'prolog', 'sicstus') if re.search(r'\b' + re.escape(k) + r'\b', txt)]
        nk = count_ext(archs, '.kl1'); ns = count_ext(archs, '.sav'); ne = count_ext(archs, '.esp')
        nj = count_ext(archs, '.java'); nc = count_ext(archs, '.c')
        if d == 'DH9-07':
            rows.append(Row(f'R:{yr}/{d}', f'contract research {yr}/{d} (H9-07)', f'`ifs/contract-research/{yr}/{d}/`', 'PIMOS', 'SEE-ROW',
                            'swept: rows S:h907_nseq and S:objects (ifs_apps.md §3)', 'see S:h907_nseq', 'n/a', ['DH9-07'], files))
            continue
        if nk and ('pimos' in tags or 'pim/m' in tags or ns):
            env, cls = 'PIMOS', 'NOT-RUN'
            nxt = 'read README; add a sweep row (apps_plan.md §7 candidate)'
            bar = 'RUNS-NO-ORACLE'
        elif nk:
            env, cls, nxt, bar = 'UNIX-KLIC', 'NOT-TARGET', 'none (not a target (owner decision 8, 2026-12-03: only the 21 KLIC 2.002 test/ programs are ported))', 'n/a'
        elif ne:
            env, cls, nxt, bar = 'SIMPOS', 'NOT-RUN', 'B1, then an ESP census row', 'RUNS-NO-ORACLE'
        else:
            env, cls, nxt, bar = 'other', 'NOT-TARGET', 'none (not KL1/ESP)', 'n/a'
        counts = ' '.join(f'{x}:{n}' for x, n in (('kl1', nk), ('sav', ns), ('esp', ne), ('c', nc), ('java', nj)) if n)
        if (yr, d) in R_READ:
            # 2026-12-30: README and code read, the run recorded or the reason none applies
            cls, why, nxt = R_READ[(yr, d)]
            if cls == 'UNCOVERED':
                us = {x['row']: x for x in unc_runs.get('R', [])}
                r0 = us.get(why)
                alts = [x for k, x in sorted(us.items()) if k.startswith(why + '_')]
                ok = [x for x in [r0] + alts if x and x['out'] in ('RUNS-MATCHES', 'RUNS-NO-ORACLE')]
                if ok:
                    cls, nxt0, nxt = 'DONE', nxt, 'none (done bar met)'
                    st = f"{ok[0]['row']} ({ok[0]['pes']} PEs): {ok[0]['out']} (ifs_uncovered.md)"
                    if r0 and r0 not in ok:
                        # the documented query that does not run, and why (kept)
                        st += f"; as shipped {r0['row']} ({r0['pes']} PEs): {re.sub(r'(no return): .*', r'\1', r0['out'])[:60]}: {nxt0}"
                else:
                    cls = 'PARTIAL'
                    st = '; '.join(f"{x['row']} ({x['pes']} PEs): {x['out'][:100]}" for x in [r0] + alts if x) + ' (ifs_uncovered.md)'
            else:
                st = why
            if cls == 'NOT-TARGET':
                env, bar = 'UNIX-KLIC', 'n/a'
            rows.append(Row(f'R:{yr}/{d}', f'contract research {yr}/{d}', f'`ifs/contract-research/{yr}/{d}/`', env, cls,
                            f'{st}; members {counts or "-"}', nxt, bar, [d], files))
            continue
        rows.append(Row(f'R:{yr}/{d}', f'contract research {yr}/{d}', f'`ifs/contract-research/{yr}/{d}/`', env, cls,
                        f'not run; README names {",".join(tags) or "-"}; members {counts or "-"} (cr_scan.py)', nxt, bar, [d], files))

    # K: icot-other pub/ (contest, KLIC 3, cu-Prolog)
    for p in all_tracked:
        if not p.startswith(NL + 'icot-other/pub/') or not p.endswith(ARCH):
            continue
        rel = p[len(NL):]
        if any(re.search(x, rel) for x, _ in EXCLUDE):
            continue
        if '/contest/' in rel:
            nk = count_ext([p], '.kl1')
            sub = rel.split('contest/')[1]
            key = '/'.join(sub.split('/')[:-1]) or sub
            rows.append(Row('K:' + sub, f'KL1 contest {sub}', f'`{rel}`', 'UNIX-KLIC', 'NOT-TARGET',
                            f'not run; {nk} .kl1 (KLIC era, apps_plan.md §7 "oracle only")',
                            'none (not a target (owner decision 8, 2026-12-03: only the 21 KLIC 2.002 test/ programs are ported))' if nk else 'none (no KL1)', 'n/a',
                            [key], [p]))
        elif '/klic/' in rel:
            rows.append(Row('K:' + os.path.basename(rel), 'KLIC 3.002 system', f'`{rel}`', 'UNIX-KLIC', 'ORACLE',
                            'not built (KLIC 2.002 is the oracle in use)', 'none', 'n/a', ['klic-3.002', 'klic3.002', 'v3.0'], [p]))
        else:
            rows.append(Row('K:' + os.path.basename(rel), f'cu-Prolog {os.path.basename(rel)}', f'`{rel}`', 'other', 'NOT-TARGET',
                            'cu-Prolog (C/Prolog), not KL1/ESP', 'none', 'n/a', ['cup380d', 'cuprolog/demo', 'djcup380'], [p]))

    # M: CMU-only and different versions
    cmu_note = {
        'klic1000': 'KLIC 1.000 (CMU-only)', 'klic1100': 'KLIC 1.100 (CMU-only)',
        'klic1210': 'KLIC 1.210 (CMU-only)', 'klic1410': 'KLIC 1.410 (CMU-only)',
        'quixote': 'Quixote, earlier release than ifs/ (variant of S:quixote)',
        'kl1graph': 'kl1graph, another 1992 packing (variant of S:kl1graph)',
        'cuprolog': 'cu-Prolog 3.1 (variant of C:9)', 'proview': 'Protein-View, earlier (variant of C:77)'}
    for p in all_tracked:
        if p.startswith(NL + 'cmu/') and p.endswith(ARCH):
            b = os.path.basename(p).split('.')[0]
            env = 'UNIX-KLIC' if b.startswith('klic') else ('PIMOS' if b in ('quixote', 'kl1graph') else 'other')
            cls = 'ORACLE' if b.startswith('klic') else 'VARIANT'
            rows.append(Row('M:' + b, cmu_note.get(b, b), f'`{p[len(NL):]}`', env, cls,
                            'held, not run (CMU_MANIFEST.md §3)', 'none unless the ifs/ copy fails' if cls == 'VARIANT' else 'none',
                            'n/a', [os.path.basename(p)], [p]))

    # P: the primer's sample programs (pimosman.tar.Z is excluded as a document)
    prim = read_member_text(NL + 'ifs/manuals/pimos/primer25.tex.Z')
    mods = []
    for m in re.findall(r':- module ([a-z_0-9]+)\.', prim):
        if m not in mods:
            mods.append(m)
    # since 2026-12-30 each runs on ref/native (ifs_uncovered.md rows
    # primer_NAME, ref/native/primer_port.py serving the printed text)
    prim_runs = {u['row']: u for u in unc_runs.get('P', [])}
    for m in mods:
        u = prim_runs.get('primer_' + m)
        if u is None:
            st, cls, nxt, bar = 'not run', 'NOT-RUN', 'a primer_%s row in ref/pimm/ifs_rows_uncovered.py' % m, 'RUNS-MATCHES'
        else:
            bar = 'RUNS-MATCHES' if u['printed'] not in ('', 'none') else 'RUNS-NO-ORACLE'
            st = f"primer_{m} ({u['text']}, {u['pes']} PE{'s' if u['pes'] != '1' else ''}): {u['out']} (ifs_uncovered.md)"
            cls, nxt = ('DONE', 'none (done bar met)') if u['out'] in (bar, 'RUNS-MATCHES') else (u['out'], u['out'][:90])
            v = prim_runs.get('primer_%s_mended' % m)
            if cls != 'DONE' and v and v['out'] in ('RUNS-MATCHES', 'RUNS-NO-ORACLE'):
                # the printed text's own slip mended (OURS), as MENDED does for the sweep
                bar = 'RUNS-MATCHES' if v['printed'] not in ('', 'none') else bar
                cls, nxt = 'DONE', 'none (done bar met by the OURS variant)'
                st = f"{v['out']} by the OURS variant primer_{m}_mended; as printed " + st
            elif u['out'] == 'RUNS-DIFFERS':
                nxt = 'the difference (ifs_uncovered.md note)'
        rows.append(Row('P:' + m, f'primer sample module {m}', '`ifs/manuals/pimos/primer25.tex.Z`', 'PIMOS', cls, st,
                        nxt, bar, [m], []))

    # A1: pkl1 samples
    for n, s in members(NL + 'pkl1.tar.Z'):
        if n.startswith('./samples/') and n.endswith('.kl1'):
            b = os.path.basename(n)[:-4]
            ok = 'pkl1_' + b in apps
            orc = b in PKL1_KLIC or os.path.exists(os.path.join(PIM, f'docs/pkl1/klic_oracle/main_{b}.kl1'))
            rows.append(Row('A:pkl1/' + b, f'pkl1 sample {b}', '`pkl1.tar.Z` samples/', 'PIMOS',
                            'DONE' if ok else 'NOT-RUN',
                            (f'runs: APPS pkl1_{b}; ' + ('answer checked against KLIC 2.002 (`docs/pkl1/klic_oracle/`)' if orc
                             else 'answer pinned, no KLIC run in `docs/pkl1/klic_oracle/`') if ok else 'not run'),
                            'none' if ok else 'add an APPS row', 'RUNS-MATCHES', ['pkl1_' + b], []))
    # A2: PDSS sample/ and test/
    pdss_src = pdss_sources()
    mism = set()
    for line in read('ref/pdss/headers_expected.txt').split('\n'):
        if line and not line.startswith('#'):
            mism.add(line.split()[0])
    # B3a/B3b (2026-12-04): run by B3's runner (ref/pimm/oracle_suite.py,
    # oracle_pdss.py); a row's status is the pin's, the worst of its jobs
    # (a sample may have several, ref/pdss/jobs.txt)
    b3all = json.loads(read('docs/oracle_suite_results.json'))['programs']
    worst = ['STOPS', 'DIFFERS', 'DEADLOCK-DIFFERS', 'SUSPENDS', 'NO-ORACLE', 'MATCHES-PDSS',
             'DEADLOCK', 'MATCHES']
    for n, s in sorted(members(NL + 'pdss.tar.Z')):
        mm = re.match(r'(sample|test)/([a-z_0-9]+)\.kl1$', n)
        if not mm:
            continue
        kind, b = mm.groups()
        orc = ('its header comment (PDSS: ' + ('differs, headers_expected.txt' if b in mism else 'matches') + ')') if kind == 'test' else 'PDSS golden transcript'
        jobs = sorted((k, r) for k, r in b3all.items() if r.get('row') == f'{kind}/{b}')
        if not jobs:
            if kind == 'sample' and b == 'kl1cmp2':
                st, cls, nxt = 'run with kl1cmp1 as one program (B3 job s_kl1cmp), which see', 'SEE-ROW', 'D:sample/kl1cmp1'
            else:
                st, cls, nxt = f'runs on PDSS (`ref/pdss/conformance.sh`, {orc}); not run on the recreation', 'NOT-RUN', \
                    'serve as a home file, run at the Listener (B3)'
        else:
            o = min((r['outcome'] for _k, r in jobs), key=worst.index)
            ins = sum(r['instructions'] for _k, r in jobs)
            how = f'B3 (`ref/pimm/oracle_suite.py`, {len(jobs)} job{"s" if len(jobs) > 1 else ""}, {ins:,} instructions)'
            bad = [(k, r) for k, r in jobs if r['outcome'] == o]
            det = '; '.join(f'{k}: {r["detail"][:110]}' for k, r in bad[:2]) + ('; ...' if len(bad) > 2 else '')
            if o == 'MATCHES':
                st, cls, nxt = f'runs: output equal to {orc if kind == "test" else "the PDSS golden"}; {how}', 'DONE', 'none'
            elif o == 'MATCHES-PDSS':
                st, cls, nxt = f'runs: output equal to PDSS\'s console, not to the stale header; {how}', 'DONE', 'none'
            elif o == 'DEADLOCK':
                # 2026-12-04: PIMOS's deadlock exception, the same kind and
                # goal as PDSS's detector report (oracle_suite.py
                # deadlock_outcome; no byte compare)
                st, cls, nxt = f'runs: a deadlock reported, the same kind and goal as PDSS\'s; {how}', 'DONE', 'none'
            elif o in ('SUSPENDS', 'NO-ORACLE'):
                st, cls, nxt = f'runs, no comparable oracle ({o}): {det}; {how}', 'PARTIAL', \
                    'an oracle PIMOS can be compared with (`docs/oracle_suite.md`)'
            elif o in ('DIFFERS', 'DEADLOCK-DIFFERS'):
                st, cls, nxt = f'runs, differs: {det}; {how}', 'RUNS-DIFFERS', 'the cause (`docs/oracle_suite.md`)'
            else:
                st, cls, nxt = f'stops: {det}; {how}', 'STOPS', \
                    f'cause: {bad[0][1].get("cause") or "?"} (`docs/oracle_suite.md`)'
        bar = 'RUNS-MATCHES'
        nt = PDSS_NOT_TARGET.get(f'{kind}/{b}')
        if nt:
            feat, line, tok = nt
            src = pdss_src.get(f'{kind}/{b}.kl1', '').split('\n')
            if not (0 < line <= len(src) and tok in src[line - 1].split('%')[0]):
                raise SystemExit(f'run_everything: PDSS_NOT_TARGET {kind}/{b}: {tok!r} not at '
                                 f'{kind}/{b}.kl1:{line} in pdss.tar.Z')
            # owner decision 2026-12-31: the goal is PIMOS on PIM/m; a
            # program built on a PDSS feature PIMOS lacks is not a target
            # (docs/pdss_not_target.md); the B3 outcome is kept after it
            st = (f'PDSS-only: {feat} (`{kind}/{b}.kl1:{line}`), which PIMOS lacks; not a target '
                  f'(owner decision 2026-12-31: the goal is PIMOS on PIM/m; `docs/pdss_not_target.md`); '
                  f'B3 was {cls}: ' + st)
            cls, nxt, bar = 'NOT-TARGET', 'none (PDSS-only)', 'n/a'
        rows.append(Row(f'D:{kind}/{b}', f'PDSS {kind} {b}', f'`pdss.tar.Z` {kind}/', 'PIMOS', cls,
                        st.replace('|', '\\|'), nxt, bar, [kind + '/' + b + '.kl1', b + '.kl1'], []))
    # A3: KLIC 2.002 test/.  The 21 with a held .out.cmp are OURS ports
    # run by B3's runner (ref/pimm/oracle_suite.py; owner decision 8,
    # 2026-12-03): their status is the pinned docs/oracle_suite_results.json
    km = members(NL + 'klic-2.002.tgz')
    names = {n for n, s in km}
    b3 = json.loads(read('docs/oracle_suite_results.json'))['programs']
    for n, s in sorted(km):
        mm = re.match(r'klic-2\.002/test/([a-z_0-9]+)\.kl1$', n)
        if not mm:
            continue
        b = mm[1]
        cmp_ = f'klic-2.002/test/{b}.out.cmp' in names
        if not cmp_:
            rows.append(Row('L:' + b, f'KLIC 2.002 test {b}', '`klic-2.002.tgz` test/', 'UNIX-KLIC', 'NOT-TARGET',
                            'no .out.cmp held: not one of the 21 the owner chose to port (decision 8, 2026-12-03)',
                            'none', 'n/a', ['test/' + b], []))
            continue
        r = b3.get(b)
        if r is None:
            st, cls, nxt = 'not run on the recreation; expected output .out.cmp held', 'KLIC-PORT', \
                'port to PIMOS (OURS) and run at the Listener (B3)'
        else:
            red = f', {r["reductions"]:,} reductions' if r.get('reductions') is not None else ''
            how = f'OURS port run by B3 (`ref/pimm/oracle_suite.py`, {r["instructions"]:,} instructions{red})'
            if r['outcome'] == 'MATCHES':
                st, cls, nxt = f'runs: output equal to .out.cmp; {how}', 'DONE', 'none'
            elif r['outcome'] == 'MATCHES-NORMALIZED':
                st, cls, nxt = f'runs: output equal to .out.cmp after a listed normalization ({r["detail"]}); {how}', \
                    'DONE', 'none'
            elif r['outcome'] == 'DIFFERS':
                st, cls, nxt = f'runs, differs from .out.cmp: {r["detail"]}; {how}', 'RUNS-DIFFERS', \
                    'the cause (`docs/oracle_suite.md`)'
            else:
                st, cls, nxt = f'stops: {r["detail"]}; {how}', 'STOPS', \
                    f'cause: {r.get("cause") or "?"} (`docs/oracle_suite.md`)'
        rows.append(Row('L:' + b, f'KLIC 2.002 test {b}', '`klic-2.002.tgz` test/', 'UNIX-KLIC', cls,
                        st.replace('|', '\\|'), nxt, 'RUNS-MATCHES', ['test/' + b], []))
    for grp in ('disttest', 'shmtest'):
        rows.append(Row('L:' + grp, f'KLIC 2.002 {grp}/ (parallel tests)', f'`klic-2.002.tgz` {grp}/', 'UNIX-KLIC', 'NOT-TARGET',
                        'KLIC distributed/shared-memory runtime tests', 'none (multi-PE deferred)', 'n/a', [grp], []))
    # A4: PIMOS src_util tools
    util = {}
    for n, s in members(NL + 'pimos.tar.Z'):
        mm = re.match(r'pimos/src_util/([a-z_]+)/', n)
        if mm:
            util.setdefault(mm[1], []).append(n)
    for g, ns in sorted(util.items()):
        esp = sum(1 for n in ns if n.endswith('.esp')); kl = sum(1 for n in ns if n.endswith('.kl1')); c = sum(1 for n in ns if n.endswith(('.c', '.h')))
        env = 'both' if esp and kl else ('SIMPOS' if esp else ('PIMOS' if kl else 'other'))
        st = 'not run'
        cls = 'NOT-RUN' if env != 'other' else 'NOT-TARGET'
        nxt = {'SIMPOS': 'B1, then run on kl0', 'PIMOS': 'serve as home files, compile and load (B3)', 'both': 'B1 and B3'}.get(env, 'none (C, UNIX side)')
        if g == 'paragraph':
            # 2026-12-27 (psi/readme/paragraph.md)
            cls = 'DONE'
            st = ('the held viewer (paragraph.ptf) on kl0 linked to PIMOS on ref/native: six views, What and History '
                  'manipulators, real load (psi/paragraph.py, test_paragraph.py)')
            nxt = 'the colour screen; new_win, scroll and scale not driven'
        if g == 'pmeter':
            # 2026-12-18 (psi/readme/pmeter.md)
            cls = 'PARTIAL'
            st = ('rmonitor, pmeter and amonitor draw from the held paragraph.ptf classes on kl0, '
                  'reached by 601/620 through the held pimfep front end (psi/pmeter.py, test_pmeter.py)')
            nxt = 'over 64 PEs: blt 57 move_string_elements; idle time measured on ref/native only (paragraph.md)'
        u = {x['row']: x for x in unc_runs.get('U', [])}
        if 'util_' + g in u:
            # 2026-12-30: compiled and loaded on ref/native (ifs_uncovered.md rows util_NAME)
            r0, rm = u['util_' + g], u.get('util_%s_mended' % g)
            if r0['out'] in ('RUNS-MATCHES', 'RUNS-NO-ORACLE'):
                cls, st, nxt = 'DONE', f"util_{g}: {r0['out']} (ifs_uncovered.md)", 'none (done bar met)'
            elif rm and rm['out'] in ('RUNS-MATCHES', 'RUNS-NO-ORACLE'):
                cls, nxt = 'DONE', 'none (done bar met by the OURS variant)'
                st = f"{rm['out']} by the OURS variant util_{g}_mended; as held util_{g} {r0['out'][:110]} (ifs_uncovered.md)"
            else:
                cls, st, nxt = r0['out'].split(':')[0], f"util_{g}: {r0['out'][:120]}", r0['out'][:90]
        rows.append(Row('U:' + g, f'PIMOS src_util/{g}', '`pimos.tar.Z` src_util/', env, cls,
                        f'{st}; esp {esp}, kl1 {kl}, c/h {c}', nxt,
                        'RUNS-NO-ORACLE' if env != 'other' else 'n/a', ['src_util/' + g, g], []))
    # O: the executors and system archives
    for rid, item, arch, keys in (('O:klic2', 'KLIC 2.002 system (top-level copy)', 'klic-2.002.tgz', ['KLIC 2.002']),):
        rows.append(Row(rid, item, f'`{arch}`', 'SYSTEM', 'ORACLE',
                        'oracle / system already in use (environment_audit.md §8)', 'none', 'n/a', keys, [NL + arch]))
    for f in all_tracked:
        rel = f[len(NL):]
        if f.endswith(ARCH) and rel.startswith('ifs/symbolic-proc/') and 'klic' in rel.lower() and 'klic-apps' not in rel:
            if f in cat_claims:
                continue
            rows.append(Row('O:' + rel[len('ifs/symbolic-proc/'):], f'KLIC system {os.path.basename(rel)}', f'`{rel}`', 'UNIX-KLIC', 'ORACLE',
                            'held KLIC release, not built', 'none', 'n/a', [os.path.basename(rel)], [f]))
    shell_apps = sorted(a for a in apps if not a.startswith(('pkl1_', 'mgtp_')))
    rows.append(Row('Y8', 'PIMOS shell commands and the Listener (lockstep_shell APPS)', 'PIMOS objects (pimosobj)', 'SYSTEM', 'DONE',
                    f'{len(shell_apps)} APPS rows pinned on pimm.py, in lockstep on the core (`ref/pimm/lockstep_shell.py`, `bsv/run_pimm_apps.sh`)',
                    'none', 'RUNS-NO-ORACLE', [], []))
    for rid, item, held, cls, st, nxt, bar in SYSTEM:
        rows.append(Row(rid, item, held, 'SYSTEM' if rid != 'Y1' else 'SIMPOS', cls, st, nxt, bar, [], []))
        if rid in ('Y1', 'Y2', 'Y3', 'Y4'):
            rows[-1].env = 'SIMPOS'

    # claims and the never-listed mark
    claimed = set(cat_claims)
    for r in rows:
        claimed |= set(r.claims)
    unclaimed = [p for p in all_tracked if p.endswith(ARCH) and p not in claimed
                 and not any(re.search(x, p[len(NL):]) for x, _ in EXCLUDE)]
    GROUP = {'R:': 'contract-research', 'K:': 'pub/contest', 'P:': 'primer25',
             'A:': 'pkl1', 'U:': 'src_util'}
    for r in rows:
        r.group = GROUP.get(r.rid[:2])
    old = '\n'.join(read(p) for p in OLD_DOCS).lower()
    def named(k):
        return re.search(r'(?<![\w-])' + re.escape(k.lower()) + r'(?![\w-])', old)
    for r in rows:
        if r.keys and not any(named(k) for k in r.keys):
            r.new = 'unnamed' if r.group and named(r.group) else 'NEW'
    return rows, unclaimed

# PDSS-only rows (owner decision 2026-12-31, relayed by the lead: "mark
# the PDSS-only D: rows NOT-TARGET ... the goal is PIMOS on PIM/m").  Each
# of the 50 D: rows not DONE on 2026-12-31 was read; these 21 use one of
# the PDSS features PIMOS lacks, and the rest use none and stay as they
# are (docs/pdss_not_target.md, which lists both).  row -> (the feature,
# the first line in the held pdss.tar.Z member that uses it, a token that
# must be on that line: build() re-reads the member and refuses a row
# whose cited line lacks it).  PIMOS's expressions are e-syntax.tex
# 676-708's table (+ - * / mod << >> \/ /\ xor \( ) int float), so
# min, max, abs, sin and the like in `:=` / `$:=` are PDSS's; intern_atom/2
# and unbound/4 are not PIMOS built-ins (PIMOS's unbound is /2); a
# float(X) guard is refused by the held compiler (`invalid guard goal`)
_FN1 = 'abs, floor, sqrt, ln, log, exp in `$:=`'
_FNT = 'sin, cos, tan, asin, acos, atan, sinh, cosh, tanh in `$:=`'
PDSS_NOT_TARGET = {
    'test/b_atom': ('intern_atom/2', 25, 'intern_atom('),
    'test/b_atom_e': ('intern_atom/2', 138, 'intern_atom('),
    'test/b_atom_s': ('intern_atom/2', 13, 'intern_atom('),
    'test/b_type': ('unbound/4 (PIMOS has unbound/2)', 53, 'unbound(X,A,B,C)'),
    'test/is_type': ('float(X) in a guard', 173, 'float(X), put_console'),
    'test/b_f_func1': (_FN1, 19, '$:=abs('),
    'test/b_f_func1_e': (_FN1, 368, '$:=abs('),
    'test/b_f_func1_s': (_FN1, 18, '$:=abs('),
    'test/b_f_func2': ('min, max (and `**`) in `$:=`', 14, '$:=min('),
    'test/b_f_func2_e': ('min, max in `$:=`', 205, '$:=min('),
    'test/b_f_func2_s': ('min, max (and `**`) in `$:=`', 13, '$:=min('),
    'test/b_f_tfunc': (_FNT, 21, '$:=sin('),
    'test/b_f_tfunc_e': (_FNT, 450, '$:=sin('),
    'test/b_f_tfunc_s': (_FNT, 20, '$:=sin('),
    'test/b_func': ('min, max, abs in `:=`', 14, ':=min('),
    'test/b_func_e': ('min, max, abs in `:=`', 197, ':=min('),
    'test/b_func_s': ('min, max, abs in `:=`', 13, ':=min('),
    'test/g_f_func1': (_FN1 + ' (guards)', 19, '$:=abs('),
    'test/g_f_func2': ('min, max (and `**`) in `$:=` (guards)', 14, '$:=min('),
    'test/g_f_tfunc': (_FNT + ' (guards)', 21, '$:=sin('),
    'test/g_func': ('min, max, abs in `:=` (guards)', 14, ':=min('),
}

def pdss_sources():
    """{member name: text} of pdss.tar.Z's sample/ and test/ sources"""
    full = os.path.join(PIM, NL + 'pdss.tar.Z')
    data = subprocess.run(['uncompress', '-c', full], capture_output=True).stdout
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if m.isfile() and re.match(r'(\./)?(sample|test)/[a-z_0-9]+\.kl1$', m.name):
                out[re.sub(r'^\./', '', m.name)] = t.extractfile(m).read().decode('latin-1')
    return out

def read_member_text(path):
    full = os.path.join(PIM, path)
    return subprocess.run(['uncompress', '-c', full], capture_output=True).stdout.decode('latin-1')

# ---------------------------------------------------------------- output

def table(rows):
    out = ['| id | item | held | env | class | status (source) | next blocker | done bar | new |',
           '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        out.append('| ' + ' | '.join(cell(x) for x in (r.rid, r.item, r.held, r.env, r.cls, r.status, r.nxt, r.bar, r.new)) + ' |')
    return '\n'.join(out)

def counts(rows):
    envs = ['PIMOS', 'both', 'SIMPOS', 'UNIX-KLIC', 'other', 'SYSTEM']
    classes = ['DONE', 'IN-FLIGHT', 'PARTIAL', 'RUNS-DIFFERS', 'STOPS', 'BUDGET', 'NEEDS-SIMPOS', 'NEEDS-OTHER',
               'NOT-RUN', 'KLIC-PORT', 'ORACLE', 'VARIANT', 'SEE-ROW', 'NOT-TARGET', 'LOST']
    seen = {r.cls for r in rows} - set(classes)
    classes += sorted(seen)
    out = ['| class | ' + ' | '.join(envs) + ' | total | NEW | unnamed |', '|---' * (len(envs) + 4) + '|']
    for c in classes:
        n = [sum(1 for r in rows if r.cls == c and r.env == e) for e in envs]
        nn = sum(1 for r in rows if r.cls == c and r.new == 'NEW')
        nu = sum(1 for r in rows if r.cls == c and r.new == 'unnamed')
        out.append(f'| {c} | ' + ' | '.join(str(x) for x in n) + f' | {sum(n)} | {nn} | {nu} |')
    tot = [sum(1 for r in rows if r.env == e) for e in envs]
    out.append('| **total** | ' + ' | '.join(str(x) for x in tot) + f' | {len(rows)} | {sum(1 for r in rows if r.new == "NEW")} | {sum(1 for r in rows if r.new == "unnamed")} |')
    return '\n'.join(out)

def rate_k(r):
    return '%gM' % (r / 1e6) if r >= 1e6 else '%dk' % (r // 1000)


def e1_table(rows):
    """Compile-bound rows: estimated instructions to finish the compile."""
    sweep = {r['row']: r for r in sweep_table()}
    js = json.loads(read('docs/ifs_sweep_results.json'))
    run_bound = {'mmi', 'mgtp_n', 'multialign', 'robot'}  # past their compile (ifs_apps.md §3 windows)
    out = ['| row | class | KL1 bytes held | spent (instr.) | est. compile (M instr., 320-1,440/B, at least the spent budget) | minutes at ' + rate_k(RATE_MID) + '/s (' + rate_k(RATE_LOW) + '-' + rate_k(RATE_HIGH) + ', PyPy) | bound |',
           '|---|---|---|---|---|---|---|']
    tot_lo = tot_hi = 0
    for r in rows:
        if not r.rid.startswith('S:') or not r.e1:
            continue
        name = r.rid[2:]
        k = kl1_bytes(r.claims)
        spent = r.spent
        lo, hi = max(k * PER_BYTE_LOW, spent), max(k * PER_BYTE_HIGH, spent)
        if not k:
            out.append(f'| {name} | {r.cls} | 0 (.gdcc sources) | {spent:,} | - | - | run (cost unknown) |')
            continue
        bound = 'run (cost unknown)' if name in run_bound or name.startswith('h907') else 'compile'
        if bound == 'compile':
            tot_lo += lo; tot_hi += hi
        h = lambda x, rate: x / rate / 60
        out.append(f'| {name} | {r.cls} | {k:,} | {spent:,} | {lo/1e6:,.0f}-{hi/1e6:,.0f} | '
                   f'{h(lo, RATE_MID):.0f}-{h(hi, RATE_MID):.0f} ({h(lo, RATE_HIGH):.0f}-{h(hi, RATE_LOW):.0f}) | {bound} |')
    out.append(f'| **compile-bound total** | | | | {tot_lo/1e6:,.0f}-{tot_hi/1e6:,.0f} | '
               f'{tot_lo/RATE_MID/60:.0f}-{tot_hi/RATE_MID/60:.0f} ({tot_lo/RATE_HIGH/60:.0f}-{tot_hi/RATE_LOW/60:.0f}) | |')
    return '\n'.join(out)

def blocks():
    rows, unclaimed = build()
    return {'counts': counts(rows), 'table': table(rows), 'e1': e1_table(rows)}, rows, unclaimed

def splice(doc, name, body):
    b, e = f'<!-- BEGIN run_everything.py {name} (generated; edit tools/run_everything.py) -->', f'<!-- END run_everything.py {name} -->'
    if b not in doc or e not in doc:
        raise SystemExit(f'run_everything: markers for {name} missing in {DOC}')
    pre, rest = doc.split(b, 1)
    post = rest.split(e, 1)[1]
    return pre + b + '\n\n' + body + '\n\n' + e + post

def main(argv):
    if not argv or argv[0] not in ('--markdown', '--write', '--check'):
        print(__doc__)
        return 2
    bl, rows, unclaimed = blocks()
    if argv[0] == '--markdown':
        for k, v in bl.items():
            print(f'## {k}\n\n{v}\n')
        for u in unclaimed:
            print('UNCLAIMED', u)
        return 0
    doc_path = argv[1] if len(argv) > 1 else os.path.join(PIM, DOC)
    doc = open(doc_path, encoding='utf-8').read()
    new = doc
    for k, v in bl.items():
        new = splice(new, k, v)
    if argv[0] == '--write':
        open(doc_path, 'w', encoding='utf-8').write(new)
        print(f'run_everything: wrote {len(rows)} rows; unclaimed {len(unclaimed)}')
        return 1 if unclaimed else 0
    bad = []
    if new != doc:
        bad.append(f'{DOC} differs from the generator (run --write)')
    for u in unclaimed:
        bad.append(f'unclaimed archive {u}: add a row or an EXCLUDE')
    for b in bad:
        print('run_everything: FAIL:', b)
    if not bad:
        print(f'run_everything: PASS ({len(rows)} rows)')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
