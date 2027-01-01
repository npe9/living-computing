#!/usr/bin/env python3
"""E5 of docs/apps_plan.md: the ESP class census, one row per held ESP
application archive.  OURS (tooling); nothing from an archive is executed,
written to disk or committed: each archive is read in memory
(ref/pimm/ifs_sweep.archive, plus one level of nested tar), and only
counts and class or built-in NAMES go into the generated docs.

    python3 -I psi/esp_census.py --markdown     the table block of apps_plan.md §1 E5
    python3 -I psi/esp_census.py --detail       docs/esp_census.md (names per row)
    python3 -I psi/esp_census.py --check        both committed copies equal a fresh run
    python3 -I psi/esp_census.py --write        rewrite both committed copies
    python3 -I psi/esp_census.py --row NAME     one row's lists on stdout

THE ROWS (41): the 25 PIMOS archives under nonlocal/ifs/*/pimos/ whose
members include `.esp` files (docs/environment_audit.md §F table), pax
(No.39: no `.esp` by name, but 8 ESP files by content, its DCG
translator), and the
15 SIMPOS-only ESP applications of apps_plan.md §4 (19 archives:
Kappa-II's kappa2d1..3 hold only `.luu` data and are folded into its row;
KWIC is counted from kwic-esp-002, its second release, as
docs/simpos/required/NOTES.md does, with the first release's overlap
recorded in the row).  The other 17 PIMOS archives with no `.esp` by name
are sniffed for ESP by content too (NO_ESP_BY_NAME, reported below the
table).

WHICH FILES ARE ESP: by content, as docs/simpos/required/NOTES.md:
a non-binary member with a line-initial `class|macro_bank NAME
has|with_macro`; plus every member named `.esp` or `.es` (the tar cut
some names short).  sum and fuzclust have no `.esp` file at all.  A
member of a nested tar identical to a top-level member is counted once.

WHAT IS MEASURED, per row:
- the compile, MENDELS's way (psi/mendels.py compile_package): every ESP
  file through espc.parse_text (no include files given), the defs
  compiled as one unit by espc.compile_classes.  `dropped` counts items
  the parser did not parse (espc.source_refusals plus syntax errors),
  `failed` whole classes espc refuses, `refused` refused predicates.
- what the source CALLS, from the parsed source, not the compiled
  templates (a refused predicate stops at its first refusal, so the
  templates undercount exactly where espc does worst): every class named
  as a nature, by `#C` / `#p##C`, or by a `slot is C`; every goal f/n
  that is not control, a send, a unification, a comparison or a local
  predicate of its class.
- each named class resolved in this order: defined in the archive (any
  package); a class of the six held packages kl0.load_six reads (by
  qualified id, or by name); a SIMPOS stand-in (psi/standin/) or a
  kl0.SIMPOS_MODELS class ("provided"); defined in another census
  archive, unless classes.tsv confirms the name as SIMPOS (tier A, B, M
  or C: `error`, `sash`, ... are also application class names);
  otherwise MISSING.  "Held by name" (a bare name) is only the link
  class and classes.tsv's tier P names.  A missing class is tagged with its tier in
  docs/simpos/required/classes.tsv (A: simpos## in a compiled package,
  certain; D: one program, unconfirmed, perhaps an application class not
  in its archive; '-': not in that census, which covered the SIMPOS-only
  programs).
- each goal f/n: one espc compiles (COMPILED: espc.BUILTINS, or a
  built-in goal() compiles by a rule of its own) or one it lacks.
- class-method sends `:m(#C, ...)` to a PROVIDED class that finds no
  method (Librarian.send over the stand-ins and the held six, and the
  SIMPOS_MODELS keys).  Instance sends are untyped and not counted.

THE COST used to order rows: missing SIMPOS classes not also named by
MENDELS (whose ESP half is the one being stood in), then the built-ins
espc lacks that MENDELS does not call.  A provided class is not a
complete one: a stand-in has the methods some program needed so far
(e.g. standard_io_window), so `provided` is an upper bound.
"""
import argparse
import collections
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'ref', 'pimm'))
import espc  # noqa: E402
from espc import esplex, espscan  # noqa: E402
import kl0 as K  # noqa: E402

PLAN = os.path.join(ROOT, 'docs', 'apps_plan.md')
DETAIL = os.path.join(ROOT, 'docs', 'esp_census.md')
CLASSES_TSV = os.path.join(ROOT, 'docs', 'simpos', 'required', 'classes.tsv')
BUILTINS_TSV = os.path.join(ROOT, 'docs', 'simpos', 'required', 'builtins.tsv')


def compiled_builtins():
    """The built-in goals espc compiles (2026-12-31): espc.BUILTINS, and
    those goal() compiles by a rule of its own, each labelled at its rule
    in psi/espc.py: the generated predicates of the comparison and
    arithmetic macros by name (COMPARE_BUILTINS, ARITH_BUILTINS,
    ARITH3_BUILTINS: equal/2, less_than/2, increment/2, decrement/2,
    add/3, subtract/3, multiply/3), the level cuts (LEVEL_CUTS:
    relative_cut/1, absolute_cut/1, absolute_cut_and_fail/1),
    cut_and_fail/0 (`!, fail`), unify/2 (`=`, TM-388 4.4 p.105: "completely
    the same function as ordinary unification") and the LOWERED locals
    (or_string_elements/5, xor_string_elements/5: OURS loops of witnessed
    instructions); since the kl0 rows of the census built-ins (2026-12-31,
    later), the calls by a pmi instruction (PMI_CALLS, predicate_call/N) and
    succeed/1 (LEVEL_CUTS).  Until 2026-12-31 only espc.BUILTINS counted, and 13 of
    these stood in docs/gaps.md as built-ins espc lacks (all but
    absolute_cut_and_fail/1, which only KNOV calls) (OURS, tooling)."""
    lowered, _n = espc.parse_text(espc.LOWERED_TEXT, '<espc LOWERED>')
    return (set(espc.BUILTINS) | set(espc.COMPARE_BUILTINS) | set(espc.ARITH_BUILTINS)
            | set(espc.ARITH3_BUILTINS) | {(n, 1) for n in espc.LEVEL_CUTS}
            | {('cut_and_fail', 0), ('unify', 2)}
            | {(c['name'], len(c['head'])) for c in lowered[0]['clauses']}
            | set(espc.PMI_CALLS) | {('predicate_call', n) for n in range(1, 32) if espc.pmi_call('predicate_call', n)})


BEGIN = '<!-- BEGIN esp_census.py --markdown (generated; edit psi/esp_census.py) -->'
END = '<!-- END esp_census.py --markdown -->'

# (row name, IFS No., side, [archives under nonlocal/ifs/]); the first
# archive is the one compiled, the others are recorded
ROWS = [
    ('aligndp', None, 'PIMOS', ['exper-apps/pimos/aligndp.tar.Z']),
    ('alignsa', None, 'PIMOS', ['exper-apps/pimos/alignsa.tar.Z']),
    ('cbcdss', None, 'PIMOS', ['exper-apps/pimos/cbcdss.tar.Z']),
    ('celplace', None, 'PIMOS', ['exper-apps/pimos/celplace.tar.Z']),
    ('cohlex', None, 'PIMOS', ['exper-apps/pimos/cohlex.tar.Z']),
    ('colodex', None, 'PIMOS', ['exper-apps/pimos/colodex.tar.Z']),
    ('desq', None, 'PIMOS', ['exper-apps/pimos/desq.tar.Z']),
    ('examds', None, 'PIMOS', ['exper-apps/pimos/examds.tar.Z']),
    ('gog_kl1', None, 'PIMOS', ['exper-apps/pimos/gog-kl1.tar.Z']),
    ('gpsstap', None, 'PIMOS', ['exper-apps/pimos/gpsstap.tar.Z']),
    ('helic2', None, 'PIMOS', ['exper-apps/pimos/helic2.tar.Z']),
    ('logisim', None, 'PIMOS', ['exper-apps/pimos/logisim.tar.Z']),
    ('lsirout', None, 'PIMOS', ['exper-apps/pimos/lsirout.tar.Z']),
    ('mendels', 61, 'PIMOS', ['exper-apps/pimos/mendels.tar.Z']),
    ('pmonitor', None, 'PIMOS', ['exper-apps/pimos/pmonitor.tar.Z']),
    ('seqanal', None, 'PIMOS', ['exper-apps/pimos/seqanal.tar.Z']),
    ('pax', 39, 'PIMOS', ['natural-lang/pimos/pax.tar.Z']),
    ('kappa_p', 13, 'PIMOS', ['kbms-clp/pimos/kappa-p.tar.Z']),
    ('quixote', None, 'PIMOS', ['kbms-clp/pimos/quixote.tar.gz']),
    ('voronoi', None, 'PIMOS', ['kbms-clp/pimos/voronoi.tar.Z']),
    ('dulcinea', None, 'PIMOS', ['natural-lang/pimos/dulcinea.tar.Z']),
    ('argus_v', None, 'PIMOS', ['solver-prover/pimos/argus-v.tar.Z']),
    ('sme', None, 'PIMOS', ['solver-prover/pimos/sme.tar.Z']),
    ('exreps', None, 'PIMOS', ['symbolic-proc/pimos/exreps.tar.Z']),
    ('kl1graph', None, 'PIMOS', ['symbolic-proc/pimos/kl1graph.tar.Z']),
    ('strtgysh', None, 'PIMOS', ['symbolic-proc/pimos/strtgysh.tar.Z']),
    ('kappa2', 12, 'SIMPOS', ['kbms-clp/simpos/kappa2.tar.Z', 'kbms-clp/simpos/kappa2d1.tar.Z',
                              'kbms-clp/simpos/kappa2d2.tar.Z', 'kbms-clp/simpos/kappa2d3.tar.Z']),
    ('chal', 15, 'SIMPOS', ['kbms-clp/simpos/chal.tar.Z']),
    ('cal_esp', 19, 'SIMPOS', ['kbms-clp/simpos/cal-esp.tar.Z']),
    ('knov', 21, 'SIMPOS', ['kbms-clp/simpos/knov.tar.Z']),
    ('papyrus', 23, 'SIMPOS', ['solver-prover/simpos/papyrus.tar.Z']),
    ('euod', 28, 'SIMPOS', ['solver-prover/simpos/euod.tar.Z']),
    ('fuzclust', 29, 'SIMPOS', ['solver-prover/simpos/fuzclust.tar.Z']),
    ('cil', 40, 'SIMPOS', ['natural-lang/simpos/cil.tar.gz']),
    ('sum', 45, 'SIMPOS', ['natural-lang/simpos/sum.tar.Z']),
    ('icotext', 46, 'SIMPOS', ['natural-lang/simpos/icotext.tar.Z']),
    ('kwic_esp', 47, 'SIMPOS', ['natural-lang/simpos/kwic-esp-002.tar.Z',
                                'natural-lang/simpos/kwic-esp.tar.Z']),
    ('utter', 48, 'SIMPOS', ['natural-lang/simpos/utter.tar.Z']),
    ('txtstrct', 49, 'SIMPOS', ['natural-lang/simpos/txtstrct.tar.Z']),
    ('disc', 50, 'SIMPOS', ['natural-lang/simpos/disc.tar.Z']),
    ('gog_esp', 52, 'SIMPOS', ['exper-apps/simpos/gog-esp.tar.Z']),
]
# rows compiled from one directory of their archive (psi/mendels.py
# esp_sources: MENDELS is mendels/; the archive's metis/ is another
# program, counted in the row's notes, not compiled)
ONLY = {'mendels': 'mendels/'}
# the other 17 PIMOS archives with no `.esp` by name (environment_audit.md §F;
# pax has ESP by content, so it is a row)
NO_ESP_BY_NAME = [
    'exper-apps/pimos/consort.tar.Z', 'exper-apps/pimos/editalign.tar.Z',
    'exper-apps/pimos/mssd.tar.Z', 'exper-apps/pimos/multialign.tar.Z',
    'exper-apps/pimos/qxt_motif.tar.Z', 'exper-apps/pimos/rodin.tar.Z',
    'exper-apps/pimos/mmi.tar.Z', 'kbms-clp/pimos/gdcc.tar.gz', 'kbms-clp/pimos/p-chal.tar.Z',
    'kbms-clp/pimos/robot.tar.Z', 'natural-lang/pimos/laputa.tar.Z',
    'solver-prover/pimos/MGTP/mgtp.tgz', 'solver-prover/pimos/mgtp.tar.Z',
    'solver-prover/pimos/MGTP-N/MGTP-N-KL1.tgz', 'solver-prover/pimos/ppss.tar.Z',
    'symbolic-proc/pimos/aya.tar.Z', 'symbolic-proc/pimos/ldlib.tar.Z',
]
# §3's kinds as written in apps_plan.md before this census (to confirm)
PLAN_KIND_A = {'aligndp', 'alignsa', 'logisim', 'colodex', 'dulcinea', 'lsirout'}

ESP_HEADER = re.compile(r'(^|\n)[ \t]*(class|macro_bank)[ \t\n]+\S+[ \t\n]+(has|with_macro)')
# a class defined in another census archive counts as that archive's
# only when classes.tsv does not confirm it as SIMPOS (tier X: defined in
# another IFS app; D: one program, unconfirmed; '-': not in that census);
# a tier A/B/M/C name (e.g. `error`, `sash`) defined by some application
# too is still a missing SIMPOS class
OTHER_TIERS = ('X', 'D', '-')
KNOWN_KINDS = ('builtin', 'control', 'meta-call (variable goal)')
NESTED = ('.tar', '.tar.z', '.tar.gz', '.tgz')
LINK = 'as_pimos_string_io_device'
WINDOWISH = re.compile(r'window|menu|sash|pane|bitmap|font|mouse|icon|cursor|button|graphic|display')


# -- reading ----------------------------------------------------------------

def _untar(raw):
    t = tarfile.open(fileobj=io.BytesIO(raw))
    return {e.name.lstrip('./'): t.extractfile(e).read() for e in t.getmembers() if e.isfile()}


def read_archive(rel):
    """{member: bytes}: the archive (ifs_sweep.archive) plus one level of
    nested tar (`outer!inner`), a nested member identical to a top-level
    member counted once.  -> (files, notes)"""
    import ifs_sweep as X
    files = dict(X.archive(rel))
    X._tars.pop(rel, None)
    notes = []
    top = {hashlib.sha256(v).hexdigest() for v in files.values()}
    for n in sorted(files):
        if not n.lower().endswith(NESTED):
            continue
        raw = files[n]
        try:
            if n.lower().endswith('.tar.z'):
                raw = subprocess.run(['uncompress', '-c'], input=raw, capture_output=True,
                                     check=True).stdout
            inner = _untar(raw)
        except (subprocess.CalledProcessError, tarfile.TarError) as e:
            notes.append('nested %s not read (%s)' % (n, type(e).__name__))
            continue
        dup = 0
        for m, v in inner.items():
            if hashlib.sha256(v).hexdigest() in top:
                dup += 1
                continue
            files['%s!%s' % (n, m)] = v
        notes.append('nested %s: %d members, %d identical to top-level ones' % (n, len(inner), dup))
    return files, notes


def esp_files(files):
    """[(member, text)] of the ESP members (module docstring), sorted"""
    out = []
    for n in sorted(files):
        raw = files[n]
        named = n.lower().endswith(('.esp', '.es'))
        if b'\x00' in raw[:4000] and not named:
            continue
        text, _enc = esplex.decode(raw)
        if named or ESP_HEADER.search(text):
            out.append((n, text))
    return out


# -- the provided set ---------------------------------------------------------

class Provided:
    """What kl0 + psi/standin/ give: the six held packages, the stand-ins
    and the SIMPOS_MODELS classes.  STANDINS: the stand-in file names to
    use (None: all) -- the discriminating test removes one."""

    def __init__(self, standins=None):
        self.lib = K.load_six()
        self.held = set(self.lib.templates)
        self.held_by_name = collections.defaultdict(set)
        for cid in self.held:
            self.held_by_name[cid.split('##', 1)[1]].add(cid)
        ts = espc.standins(standins)
        for t in ts:
            self.lib.add(t)
        self.standin = {t.id for t in ts}
        self.models = collections.defaultdict(set)
        for (cid, sec, sel, n) in K.SIMPOS_MODELS:
            self.models[cid].add((sec, sel, n))
        self.simpos = self.standin | set(self.models)
        self._built = {}

    def class_method(self, cid, sel, n):
        """Is :sel/n a class method of the provided class CID?"""
        if ('class', sel, n) in self.models.get(cid, ()):
            return True
        if cid not in self._built:
            try:
                self._built[cid] = self.lib.build(cid)
            except Exception:              # a nature not provided
                self._built[cid] = None
        co = self._built[cid]
        return co is not None and self.lib.send(co, 'class', sel, n) is not None


# -- the source walk ----------------------------------------------------------

CONTROL_ATOMS = {'!', 'true', 'fail', 'repeat', 'otherwise', 'false'}
CONTROL = {(',', 2), (';', 2), ('->', 2), ('|', 2), ('not', 1), ('\\+', 1), ('=', 2), ('is', 2),
           (':=', 2), ('relative_cut_and_fail', 1), ('$repeat', 1)}
NOT_BUILTIN_HEADS = set(espc.COMPARE) | espc.UNWITNESSED_GOALS


def class_names(t, acc):
    """Every class named in term T: #C, #p##C, and the `#is` slot form"""
    if not isinstance(t, list) or not t:
        return acc
    if t[0] == 'cmp':
        if t[1] in ('#', '#is') and len(t[2]) == 1:
            nm = espscan.name_of(t[2][0])
            if nm and (t[1] == '#is' or t[2][0][0] != 'str'):
                acc.add((nm[0], nm[1]))
                return acc
        for a in t[2]:
            class_names(a, acc)
    elif t[0] in ('list',):
        for a in t[1]:
            class_names(a, acc)
        class_names(t[2], acc)
    elif t[0] == 'brace':
        class_names(t[1], acc)
    return acc


def goals(t, locals_, out_calls, out_sends):
    """The goals of body T: non-control, non-local ones into OUT_CALLS
    (f, n); class sends :m(#C, ...) into OUT_SENDS ((pkg, C), m, n)."""
    if t is None:
        return
    k = t[0]
    if k in ('atom', 'qatom'):
        if t[1] not in CONTROL_ATOMS and (t[1], 0) not in locals_:
            out_calls.add((t[1], 0))
        return
    if k != 'cmp':
        return
    f, args = t[1], t[2]
    if (f, len(args)) in CONTROL:
        if f in (',', ';', '->', '|', 'not', '\\+', '$repeat'):
            for a in args:
                goals(a, locals_, out_calls, out_sends)
        return
    if f == ':':
        m = args[-1]
        if len(args) == 1 and m[0] == 'cmp' and m[2]:
            r = m[2][0]
            if r[0] == 'cmp' and r[1] == '#' and len(r[2]) == 1:
                nm = espscan.name_of(r[2][0])
                if nm:
                    out_sends.add(((nm[0], nm[1]), m[1], len(m[2])))
        return
    if f in NOT_BUILTIN_HEADS and len(args) == 2:
        return
    if (f, len(args)) in locals_:
        return
    out_calls.add((f, len(args)))


def walk(defs):
    """-> (classes defined {name: [pkg]}, names {(pkg, C)}, calls {(f, n)},
    sends {((pkg, C), m, n)}, natures {(pkg, C)})"""
    defined = collections.defaultdict(set)
    names, calls, sends, natures = set(), set(), set(), set()
    banks = espc.banks_of(defs)
    for d in defs:
        defined[d['name']].add(d['pkg'] or '')
    for d in defs:
        for n in d['natures'] or []:
            if n[1] != '*':
                q = (n[0] or None, n[1])
                names.add(q)
                natures.add(q)
        clauses = d['clauses']
        if d['kw'] == 'class' and d.get('macro_bank'):
            # the bank's inserted clauses (espc.INSERT_SECTION; KWIC,
            # 2026-12-12) are the class's own: member/2 inserted by
            # rsx_macro is a local, not a built-in lacking
            try:
                first, last = espc.inserted_clauses(espc.MacroBank(d['macro_bank'][1], banks))
            except espc.CompileRefusal:
                first, last = [], []
            clauses = first + clauses + last
        locals_ = {(c['name'], len(c['head'])) for c in clauses if c['kind'] == 'local'}
        for sec in ('class', 'instance'):
            for s in d['slots'][sec]:
                class_names(s['init'], names)
                class_names(s['body'], names)
                goals(s['body'], locals_, calls, sends)
        for c in clauses:
            for h in c['head']:
                class_names(h, names)
            class_names(c['body'], names)
            goals(c['body'], locals_, calls, sends)
    return defined, names, calls, sends, natures


def window_classes(defs, res):
    """The archive's own classes that inherit a window-family SIMPOS class,
    directly or through the archive's own classes (natures closed)"""
    nat = collections.defaultdict(set)
    for d in defs:
        if d['kw'] == 'class':
            for n in d['natures'] or []:
                if n[1] != '*':
                    nat[d['name']].add(n[1])
    memo = {}

    def win(c, stack=()):
        if c in memo:
            return memo[c]
        if c in stack:
            return False
        memo[c] = any((res.get(n) in ('provided', 'missing') and WINDOWISH.search(n))
                      or (n in nat and win(n, stack + (c,))) for n in nat.get(c, ()))
        return memo[c]
    return sorted(c for c in nat if win(c))


def compile_classes(defs, package):
    """espc.compile_classes, except that an internal error of espc (not a
    CompileRefusal) fails its class with the exception's name instead of
    stopping the census: the census reports, it does not fix espc"""
    unit = espc.Unit(package, None, espc.banks_of(defs))
    for d in defs:
        if d['kw'] == 'class':
            unit.local_classes.add(d['name'])
    out, failed, seen = [], {}, set()
    for d in defs:
        if d['kw'] != 'class' or d['name'] in seen:
            continue
        seen.add(d['name'])
        try:
            out.append(espc.ClassCompiler(unit, d).compile())
        except espc.CompileRefusal as e:
            failed[d['name']] = e
        except Exception as e:              # noqa: BLE001 -- an espc crash, reported
            failed[d['name']] = 'espc internal error %s' % type(e).__name__
    return out, failed


def compile_row(texts, package):
    """MENDELS's compile (psi/mendels.py compile_package) over TEXTS."""
    defs, dropped = [], []
    for name, text in texts:
        d, nerr = espc.parse_text(text, name)
        for line in espc.source_refusals(d, name):
            dropped.append('%s: %s' % (name, line))
        if nerr and not any(x.startswith(name) for x in dropped):
            dropped.append('%s: %d items not parsed' % (name, nerr))
        defs += d
    ts, failed = compile_classes(defs, package)
    refused = [(t.id, k, why) for t in ts for k, why, _detail in t.refusals]
    return defs, ts, dropped, failed, refused


def tiers():
    out = {}
    with open(CLASSES_TSV, encoding='utf-8') as f:
        next(f)
        for line in f:
            c = line.rstrip('\n').split('\t')
            out[c[0]] = c[12].split(':')[0]
    return out


def builtin_kinds():
    out = {}
    with open(BUILTINS_TSV, encoding='utf-8') as f:
        next(f)
        for line in f:
            c = line.rstrip('\n').split('\t')
            if c[1].isdigit():
                out[(c[0], int(c[1]))] = c[2]
    out.update({k: kind for k, (kind, _why) in NOT_BUILTINS.items()})
    return out


# names builtins.tsv (a scan: a goal no local of its class defines is a
# built-in) records as built-ins that a reading of their sites shows are
# not, with the kind given instead and the reason (2026-12-31)
NOT_BUILTINS = {
    # kappa2: length(String, Pos, Length) is a local predicate of four
    # kappa2 classes (net/REMUITR.ESP:1141, utility/bck/BCKCMN.ESP:262,
    # dbi/DBDDEF.ESP:664, rep/UTLTBD.ESP:546; HELD-SOURCE), each called as
    # `length(Buffer,Position,Pos)` after `substring(Buffer,Position,...)`;
    # the one call no local answers, net/SRVNODE2.ESP:66 in class
    # kappa_server_info's copy/4, is that same line with the local not
    # copied (INFERENCE: an application predicate missing from that class,
    # not a KL0 built-in; no compiled kappa_server_info is held).  TR-044
    # App. A, TM-388 ch. 4 and the ESP manual TeX (ESPtex, ESPtex-j: the
    # word only, in prose and \setlength) print no length/3
    ('length', 3): ('app-local', 'kappa2: a local of four other classes'),
}


# -- the census ---------------------------------------------------------------

def census(provided=None, rows=ROWS):
    """-> {row name: dict} for ROWS, with PROVIDED (a Provided)"""
    P = provided or Provided()
    TI, BK = tiers(), builtin_kinds()
    raw = {}
    for name, no, side, archives in rows:
        files, notes = read_archive(archives[0])
        texts = esp_files(files)
        extra = []
        if name in ONLY:
            left = collections.Counter(n.split('/')[0] for n, _t in texts if not n.startswith(ONLY[name]))
            texts = [(n, t) for n, t in texts if n.startswith(ONLY[name])]
            extra += ['%s/: %d ESP files, another program, not compiled' % kv for kv in sorted(left.items())]
        for a in archives[1:]:
            f2, _n = read_archive(a)
            t2 = esp_files(f2)
            same = {hashlib.sha256(t.encode('utf-8')).hexdigest() for _n_, t in texts}
            ov = sum(1 for _n_, t in t2 if hashlib.sha256(t.encode('utf-8')).hexdigest() in same)
            extra.append('%s: %d members, %d ESP files (%d identical to the compiled archive\'s)%s' % (
                os.path.basename(a), len(f2), len(t2), ov, '; not compiled' if t2 else ''))
        defs, ts, dropped, failed, refused = compile_row(texts, name)
        raw[name] = dict(no=no, side=side, archives=archives, members=len(files), notes=notes + extra,
                         texts=texts, defs=defs, ts=ts, dropped=dropped, failed=failed,
                         refused=refused, walk=walk(defs))
    elsewhere = collections.defaultdict(set)
    for name, r in raw.items():
        for c in r['walk'][0]:
            elsewhere[c].add(name)
    COMPILED = compiled_builtins()
    out = {}
    for name, r in raw.items():
        defined, names, calls, sends, natures = r['walk']
        res = {}
        for pkg, c in sorted(names, key=lambda x: (x[0] or '', x[1])):
            q = '%s##%s' % (pkg, c) if pkg not in (None, 'simpos') else c
            if pkg not in (None, 'simpos') and q in P.held:
                how = 'held'
            elif c in defined and (pkg is None or pkg in defined[c] or '' in defined[c]):
                how = 'local'
            elif pkg is None and P.held_by_name.get(c) and (c == LINK or TI.get(c) == 'P'):
                how = 'held'
            elif pkg in (None, 'simpos') and 'simpos##' + c in P.simpos:
                how = 'provided'
            elif elsewhere.get(c, set()) - {name} and TI.get(q, '-') in OTHER_TIERS:
                how = 'other:' + ','.join(sorted(elsewhere[c] - {name}))
            else:
                how = 'missing'
            res[q] = how
        missing = sorted(q for q, h in res.items() if h == 'missing')
        simpos_named = sorted(q for q, h in res.items() if h in ('provided', 'missing'))
        lacks = sorted(c for c in calls if c not in COMPILED and BK.get(c) in KNOWN_KINDS)
        unknown = sorted(c for c in calls if c not in COMPILED and BK.get(c) not in KNOWN_KINDS)
        own_windows = window_classes(r['defs'], res)
        no_method = sorted('%s:%s/%d' % (c[1], m, n) for c, m, n in sends
                           if c[0] in (None, 'simpos') and res.get(c[1]) == 'provided'
                           and not P.class_method('simpos##' + c[1], m, n))
        link = sorted(set('%s##%s' % n if n[0] else n[1] for n in natures if n[1] == LINK))
        nlines = sum(t.count('\n') + (0 if t.endswith('\n') else 1) for _n, t in r['texts'])
        nclass = sum(1 for d in r['defs'] if d['kw'] == 'class')
        dups = nclass - len({d['name'] for d in r['defs'] if d['kw'] == 'class'})
        out[name] = dict(
            no=r['no'], side=r['side'], archives=r['archives'], members=r['members'],
            notes=r['notes'], files=len(r['texts']), lines=nlines, classes=nclass, dups=dups,
            compiled=len(r['ts']), failed=sorted('%s (%s)' % (k, getattr(v, 'construct', v)) for k, v in r['failed'].items()), dropped=len(r['dropped']),
            refused=len(r['refused']),
            refused_by=collections.Counter(why for _c, _k, why in r['refused']),
            resolved=res, missing=missing, simpos=simpos_named,
            provided=sorted(q for q, h in res.items() if h == 'provided'),
            held=sorted(q for q, h in res.items() if h == 'held'),
            other=sorted('%s (%s)' % (q, h[6:]) for q, h in res.items() if h.startswith('other:')),
            tier={q: TI.get(q, '-') for q in missing},
            lacks=lacks, unknown=unknown, unknown_kind={c: BK.get(c, '-') for c in unknown},
            own_windows=sorted(set(own_windows)),
            compiles=sorted(c for c in calls if c in COMPILED),
            no_method=no_method, link=link,
            windowish=sorted(q for q in simpos_named if WINDOWISH.search(q)),
            nature_simpos=sorted(set('%s' % c for p, c in natures if res.get(c) in ('provided', 'missing')
                                     and p in (None, 'simpos'))))
    m = out.get('mendels')
    if m:
        ms, ml = set(m['simpos']), set(m['lacks'])
        for r in out.values():
            r['shared'] = sorted(set(r['simpos']) & ms)
            r['beyond'] = sorted(set(r['missing']) - ms)
            r['lacks_beyond'] = sorted(set(r['lacks']) - ml)
            r['kind'] = kind_of(r)
    return out


def kind_of(r):
    """§3's split read from the source.  (a): the held link class
    (pimfep##as_pimos_string_io_device as a nature), at most two ESP
    files, and at most two classes of its own that inherit a
    window-family SIMPOS class; (b): anything bigger; (b) with no link:
    no class inherits the link class."""
    if r['side'] != 'PIMOS':
        return 'SIMPOS'
    if not r['link']:
        return '(b) no link'
    if r['files'] <= 2 and len(r['own_windows']) <= 2:
        return '(a)'
    return '(b)'


# -- output -----------------------------------------------------------------

def plan_kind(name, r):
    if r['side'] != 'PIMOS':
        return ''
    return '(a)' if name in PLAN_KIND_A else '(b)'


def cost(r):
    return (len(r['beyond']), len(r['lacks_beyond']), len(r['missing']), r['lines'])


def fmt_builtin(c):
    return '%s/%d' % c


def markdown(C):
    L = [BEGIN, '',
         'Generated by `python3 -I psi/esp_census.py --markdown` (the per-row names: '
         '`docs/esp_census.md`, `--detail`). One row per application; how files are chosen, '
         'how names resolve and what each column means are in the script\'s docstring. '
         'Columns: ESP files and lines; classes defined (duplicates kept first); parser items '
         'dropped; classes espc fails; predicates espc refuses; SIMPOS classes named that kl0 + '
         '`psi/standin/` provide / do not; of the missing, those MENDELS does not also name '
         '("beyond"); SIMPOS classes shared with MENDELS; goals espc has no built-in for (all / '
         'beyond MENDELS\'s); class sends to a provided class with no such method; the FEP '
         'string I/O link class (held `pimfep`) inherited; own classes inheriting a window-family '
         'SIMPOS class; §3\'s kind as written before the census, and read from the source '
         '(`kind_of`).', '',
         '| row | No. | side | files | lines | classes | dropped | failed | refused | SIMPOS provided | '
         'missing | beyond | shared | built-ins lacking | beyond | other goals | no method | link | '
         'own windows | §3 kind | kind |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    tot = collections.Counter()
    for name, _no, _s, _a in ROWS:
        r = C[name]
        L.append('| %s | %s | %s | %d | %d | %d%s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %s | %d | %s | %s |' % (
            name, r['no'] or '', r['side'], r['files'], r['lines'], r['classes'],
            ' (%d dup)' % r['dups'] if r['dups'] else '', r['dropped'], len(r['failed']),
            r['refused'], len(r['provided']), len(r['missing']), len(r['beyond']), len(r['shared']),
            len(r['lacks']), len(r['lacks_beyond']), len(r['unknown']), len(r['no_method']),
            'yes' if r['link'] else '', len(r['own_windows']), plan_kind(name, r), r['kind']))
        for k in ('files', 'lines', 'classes', 'dropped', 'refused'):
            tot[k] += r[k]
        tot['failed'] += len(r['failed'])
    allmiss = set().union(*(set(C[n]['missing']) for n, *_ in ROWS))
    allprov = set().union(*(set(C[n]['provided']) for n, *_ in ROWS))
    alllack = set().union(*(set(C[n]['lacks']) for n, *_ in ROWS))
    L.append('| **total** | | | %d | %d | %d | %d | %d | %d | %d distinct | %d distinct | | | %d distinct | | | | | | | |' % (
        tot['files'], tot['lines'], tot['classes'], tot['dropped'], tot['failed'], tot['refused'],
        len(allprov), len(allmiss), len(alllack)))
    L.append('')
    for label, sel in (('§3 kind (b), by cost', lambda r: r['side'] == 'PIMOS' and r['kind'].startswith('(b)')),
                       ('§3 kind (a), by cost', lambda r: r['side'] == 'PIMOS' and r['kind'] == '(a)'),
                       ('§4 SIMPOS-only, by cost', lambda r: r['side'] == 'SIMPOS')):
        rs = sorted((n for n, *_ in ROWS if sel(C[n]) and n != 'mendels'), key=lambda n: (cost(C[n]), n))
        L.append('- %s (missing classes beyond MENDELS, built-ins beyond): %s.' % (
            label, ', '.join('%s %d/%d' % (n, len(C[n]['beyond']), len(C[n]['lacks_beyond'])) for n in rs)))
    sn = sniff_no_esp()
    L.append('- The other %d PIMOS archives (no `.esp` by name; pax, which has ESP by content, is a '
             'row), sniffed by content: %s.' % (len(sn), '; '.join(
                 '%s %d' % (os.path.basename(a), n) for a, n in sn if n) or 'none holds ESP'))
    L += ['', END]
    return '\n'.join(L) + '\n'


def sniff_no_esp():
    out = []
    for a in NO_ESP_BY_NAME:
        files, _n = read_archive(a)
        out.append((a, len(esp_files(files))))
    return out


def detail(C):
    L = ['# ESP class census per archive: the names (generated)', '',
         'Generated by `python3 -I psi/esp_census.py --detail`; do not edit. The counts are in',
         '`apps_plan.md` §1 E5; the method is the script\'s docstring. Class and built-in names',
         'only (the archives stay on disk, `LIT_MANIFEST.md`). A missing class carries its tier',
         'in `simpos/required/classes.tsv` (A certain SIMPOS, B/M named in a report or the',
         'manual, C two or more programs, D one program unconfirmed, `-` not in that census); a',
         'lacking built-in its kind in `simpos/required/builtins.tsv` (`-` not there).', '']
    for name, *_ in ROWS:
        r = C[name]
        L.append('## %s' % name)
        L.append('')
        L.append('- archive%s: %s; %d members' % ('s' if len(r['archives']) > 1 else '',
                                                 ', '.join('`%s`' % a for a in r['archives']), r['members']))
        for n in r['notes']:
            L.append('- %s' % n)
        if r['failed']:
            L.append('- classes espc fails: %s' % ', '.join(r['failed']))
        if r['refused_by']:
            L.append('- refusals by construct: %s' % ', '.join(
                '%s %d' % kv for kv in sorted(r['refused_by'].items(), key=lambda kv: (-kv[1], kv[0]))))
        L.append('- missing (%d): %s' % (len(r['missing']), ', '.join(
            '%s%s%s' % (q, '' if r['tier'][q] == '-' else ' ' + r['tier'][q],
                        '' if q in r['beyond'] else '*') for q in r['missing']) or '-'))
        L.append('- provided (%d): %s' % (len(r['provided']), ', '.join(r['provided']) or '-'))
        if r['held']:
            L.append('- held packages: %s' % ', '.join(r['held']))
        if r['other']:
            L.append('- defined in another archive: %s' % ', '.join(r['other']))
        L.append('- built-ins espc lacks (%d): %s' % (len(r['lacks']), ', '.join(
            '%s%s' % (fmt_builtin(c), '' if c in r['lacks_beyond'] else '*') for c in r['lacks']) or '-'))
        L.append('- other goals, neither a local of their class nor a built-in of `builtins.tsv` '
                 '(%d): %s' % (len(r['unknown']), ', '.join(
                     '%s%s' % (fmt_builtin(c), '' if r['unknown_kind'][c] == '-' else ' (%s)' % r['unknown_kind'][c])
                     for c in r['unknown']) or '-'))
        if r['own_windows']:
            L.append('- own classes inheriting a window-family class (%d): %s' % (
                len(r['own_windows']), ', '.join(r['own_windows'])))
        if r['no_method']:
            L.append('- class sends to a provided class with no such method (%d): %s' % (
                len(r['no_method']), ', '.join(r['no_method'])))
        L.append('')
    L.append('`*`: MENDELS names it too.')
    return '\n'.join(L) + '\n'


def plan_block(text):
    i, j = text.find(BEGIN), text.find(END)
    if i < 0 or j < 0:
        return None
    return text[i:j + len(END)] + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--markdown', action='store_true')
    g.add_argument('--detail', action='store_true')
    g.add_argument('--check', action='store_true')
    g.add_argument('--write', action='store_true')
    g.add_argument('--row')
    a = ap.parse_args(argv)
    if a.row:
        rows = [r for r in ROWS if r[0] in (a.row, 'mendels')]
        C = census(rows=rows)
        r = C[a.row]
        for k in sorted(r):
            print('%s: %s' % (k, r[k]))
        return 0
    C = census()
    md, dt = markdown(C), detail(C)
    if a.markdown:
        sys.stdout.write(md)
        return 0
    if a.detail:
        sys.stdout.write(dt)
        return 0
    with open(PLAN, encoding='utf-8') as f:
        plan = f.read()
    if a.write:
        i, j = plan.find(BEGIN), plan.find(END)
        if i < 0 or j < 0:
            raise SystemExit('esp_census: no BEGIN/END markers in %s' % PLAN)
        plan = plan[:i] + md.rstrip('\n') + plan[j + len(END):]
        with open(PLAN, 'w', encoding='utf-8') as f:
            f.write(plan)
        with open(DETAIL, 'w', encoding='utf-8') as f:
            f.write(dt)
        print('esp_census: wrote apps_plan.md §1 E5 and docs/esp_census.md')
        return 0
    bad = []
    if plan_block(plan) != md:
        bad.append('docs/apps_plan.md E5 block')
    try:
        with open(DETAIL, encoding='utf-8') as f:
            if f.read() != dt:
                bad.append('docs/esp_census.md')
    except FileNotFoundError:
        bad.append('docs/esp_census.md (absent)')
    if bad:
        print('esp_census --check: FAIL, differs from a fresh run: %s' % ', '.join(bad))
        return 1
    print('esp_census --check: PASS (%d rows)' % len(ROWS))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
