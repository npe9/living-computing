"""Stage 4 (OURS): selectors.tsv from esp_sends.jsonl + ptf_sends.jsonl,
each (class, kind, selector/arity) checked against what we implement:
psi/kl0.py SIMPOS_MODELS (incl. psi/simpos_files.py LABELS and the other
installers), psi/standin/*.esp (esp_census.Provided: lib.send through the
stand-in's natures), else MISSING.
    python3 -I aggregate.py OUTDIR
Writes OUTDIR/selectors.tsv, OUTDIR/selectors_cesp.tsv (CESP archives,
a different system's library, kept apart), OUTDIR/summary.txt.
"""
import collections
import json
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'psi'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
from fsclasses import is_fs_class, strip  # noqa: E402
import esp_census as E  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_files  # noqa: E402

OUT = sys.argv[1]
CESP = re.compile(r'/cesp/|jpnsgen')
BASIC = {'open', 'close', 'getl', 'putl', 'getb', 'putb', 'read', 'write', 'end_of_file', 'end_of_input',
         'gett', 'putt', 'getc', 'putc', 'puts', 'gets', 'putf', 'flush', 'nl', 'tab', 'retrieve', 'delete',
         'rename', 'expunge', 'file_name', 'pathname', 'full_pathname', 'eof', 'skip', 'seek', 'position',
         'set_position', 'go_to_end', 'close_input', 'close_output', 'ungetb', 'ungetc', 'accessor',
         'directory', 'file', 'make', 'make_only', 'find', 'find_with_wildcard', 'new_version', 'read_open',
         'write_open', 'append_open', 'getwl', 'putwl', 'getw', 'putw', 'putq', 'getq', 'puttq',
         'creation_date', 'modification_date', 'owner_name', 'size', 'file_size', 'version', 'volume'}
GENERIC = {'create', 'new', 'initiate', 'self', 'class_name', 'name', 'set_name'}
RECV = re.compile(r'(?i)^_?(.*file.*|.*dir.*|in|out|inp|input|output|.*stream.*|.*path.*|f|fp|fd|fi|fo|'
                  r'.*vol.*|.*fdd.*|i|o|is|os|ofile|ifile|src|dst|dest)\d*$')

esp = pickle.load(open(os.path.join(OUT, 'esp.pkl'), 'rb'))['esp']


def call_text(sha, line, sel):
    """(receiver text, abridged call) of `:sel(` at LINE of the member"""
    if not sha or sha not in esp:
        return None, ''
    lines = esp[sha].split('\n')
    lo = max(0, line - 1)
    chunk = '\n'.join(lines[lo:lo + 12])
    m = re.search(r':\s*' + re.escape(sel) + r'\s*\(', chunk)
    if not m:
        return None, ''
    i, depth, out = m.end(), 1, []
    while i < len(chunk) and depth:
        ch = chunk[i]
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch in '"\'':
            j = chunk.find(ch, i + 1)
            if j < 0:
                break
            out.append(chunk[i:j + 1])
            i = j + 1
            continue
        if depth:
            out.append(ch)
        i += 1
    args = re.sub(r'\s+', ' ', ''.join(out)).strip()
    depth, first = 0, ''
    for ch in args:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch == ',' and depth == 0:
            break
        first += ch
    shape = ':%s(%s)' % (sel, args)
    if len(shape) > 90:
        shape = shape[:87] + '...'
    return first.strip(), shape


# -- what we implement ---------------------------------------------------------
P = E.Provided()
TEMPL = P.lib.templates
MODEL_SRC = {}
for key, fn in K.SIMPOS_MODELS.items():
    mod = getattr(fn, '__module__', '?') or '?'
    if key in simpos_files.LABELS:
        mod = 'simpos_files'
    MODEL_SRC[key] = mod
BUILT = {}


def own(tid, sec, sel, ar):
    t = TEMPL[tid]
    preds = t.class_preds if sec == 'class' else t.instance_preds
    return any(p.name == sel and p.arity == ar for p in preds)


def cids(name, pkg=None):
    out = []
    if pkg:
        out.append('%s##%s' % (pkg, name))
    out.append('simpos##' + name)
    out += [t for t in TEMPL if t.split('##', 1)[1] == name and t not in out]
    return [c for c in out if c in TEMPL or any(k[0] == c for k in K.SIMPOS_MODELS)]


def implemented(name, sec, sel, ar, pkg=None):
    for cid in cids(name, pkg) or ['simpos##' + name]:
        k = (cid, sec, sel, ar)
        if k in MODEL_SRC:
            return 'model:%s' % MODEL_SRC[k]
        if cid in TEMPL:
            t = TEMPL[cid]
            for nat in t.natures:
                if nat in TEMPL and own(nat, sec, sel, ar):
                    if nat in P.held and not getattr(TEMPL[nat], 'standin', False):
                        return 'held:%s' % nat + ('' if nat == cid else ' (via %s)' % strip(nat))
                    src = getattr(TEMPL[nat], 'source', None)
                    where = os.path.basename(src[0]) if isinstance(src, tuple) else str(src)
                    return 'standin:%s' % where + ('' if nat == cid else ' (via %s)' % strip(nat))
            # model on a nature
            for nat in t.natures:
                if (nat, sec, sel, ar) in MODEL_SRC:
                    return 'model:%s (via %s)' % (MODEL_SRC[(nat, sec, sel, ar)], strip(nat))
    provided = cids(name, pkg)
    if provided:
        for g in GENERIC_KL0:
            if g[1:] == (sel, ar) and g[0] in (sec, 'any'):
                return 'kl0:generic (class `class` protocol in kl0.py send)'
        return 'MISSING (class provided)'
    return 'MISSING (class not provided)'


GENERIC_KL0 = {('class', 'new', 2), ('instance', 'class_object', 2), ('any', 'get_slot', 3),
               ('any', 'set_slot', 3), ('class', 'is_class', 1), ('any', 'method', 3), ('any', 'refute', 3)}


def implemented_any(sel, ar, only=None):
    """untyped: the provided file-family classes that have sel/ar (either section)"""
    hits = set()
    for cid in TEMPL:
        if cid.startswith('simpos##') and is_fs_class(cid):
            for sec in ((only,) if only else ('class', 'instance')):
                if own(cid, sec, sel, ar):
                    hits.add('%s:%s' % (strip(cid), sec[0]))
    for (cid, sec, s, a) in MODEL_SRC:
        if s == sel and a == ar and cid.startswith('simpos##') and is_fs_class(cid) and (only is None or sec == only):
            hits.add('%s:%s(model)' % (strip(cid), sec[0]))
    return ('any-of ' + ','.join(sorted(hits))) if hits else 'MISSING'


# -- collect -------------------------------------------------------------------
rows = {False: collections.defaultdict(lambda: dict(sites=set(), archives=set(), ex=None, shape='', pkg=None)),
        True: collections.defaultdict(lambda: dict(sites=set(), archives=set(), ex=None, shape='', pkg=None))}
datetime_dropped = 0
untyped_selector_only = collections.Counter()


def add(cesp, key, site, arch, ex, shape, pkg=None, multi=None):
    r = rows[cesp][key]
    if r['ex'] is None or (r['ex'].startswith('cmu/') and not str(ex).startswith('cmu/')):
        r['ex'], r['shape'], r['pkg'] = ex, shape, pkg
    r['archives'].add(arch)
    if site in r['sites']:
        return
    r['sites'].add(site)
    r.setdefault('single', 0)
    r.setdefault('multi', set())
    if multi:
        r['multi'].add(multi)
    else:
        r['single'] += 1


STRONG = re.compile(r'(?i)(file|dir|vol|fdd)')
MEDIUM = re.compile(r'(?i)(tap|path|stream)')
NOT_FILE = re.compile(r'(?i)(menu|window|win\b|_win|pane|sash|font|bitmap|table|list)|(?-i:W\d*$)')
NARROW_SENDER = re.compile(r'(?i)(file|directory|volume|fdd)')
# the file-family vocabulary: BASIC, every selector sent to a typed file
# class in the held ESP or compiled cells, every stand-in/model selector of
# a file class
VOCAB = set(BASIC)
for ln in open(os.path.join(OUT, 'esp_sends.jsonl')):
    s = json.loads(ln)
    if s.get('kind') == 'send' and any(is_fs_class(n) for n in s['cls'].strip('{}').split('|')):
        VOCAB.add(s['m'])
for ln in open(os.path.join(OUT, 'ptf_sends.jsonl')):
    s = json.loads(ln)
    if not s.get('classdef') and s['recv_class'] and is_fs_class(s['recv_class']):
        VOCAB.add(s['sel'])
for cid, t in TEMPL.items():
    if cid.startswith('simpos##') and is_fs_class(cid):
        VOCAB.update(p.name for p in list(t.class_preds) + list(t.instance_preds))
VOCAB.update(k[2] for k in MODEL_SRC if is_fs_class(k[0]))
VOCAB -= GENERIC

for ln in open(os.path.join(OUT, 'esp_sends.jsonl')):
    s = json.loads(ln)
    if s.get('kind') != 'send' or s['how'] == 'dynamic-selector':
        continue
    arch, cesp = s['archive'], bool(CESP.search(s['archive']))
    t = s['cls']
    names = t.strip('{}').split('|') if t.startswith('{') else [t]
    fsn = [n for n in names if is_fs_class(n)]
    if t == '?':
        if s['m'] in GENERIC:
            continue
        recv, shape = call_text(s['sha'], s['line'], s['m'])
        if not recv or NOT_FILE.search(recv):
            if s['m'] in BASIC:
                untyped_selector_only['%s/%d' % (s['m'], s['ar'])] += 1
            continue
        plain = bool(re.match(r'^[A-Z_][A-Za-z0-9_]*$', recv))
        strong = plain and bool(STRONG.search(recv))
        medium = plain and bool(MEDIUM.search(recv)) and s['m'] in VOCAB
        weak = bool(RECV.match(recv)) and s['m'] in BASIC
        if not (strong or medium or weak):
            if s['m'] in BASIC:
                untyped_selector_only['%s/%d' % (s['m'], s['ar'])] += 1
            continue
        key = ('(file-ish)', 'untyped', '%s/%d' % (s['m'], s['ar']))
        add(cesp, key, (s['sha'], s['line'], s['m']), arch,
            '%s:%s:%d' % (arch, s['file'], s['line']), shape)
        continue
    if not fsn and strip(t) != 'date_time':
        continue
    sha = s['sha']
    if strip(t) == 'date_time':
        txt = esp.get(sha, '').split('\n')
        win = '\n'.join(txt[max(0, s['line'] - 12): s['line'] + 10])
        if not re.search(r'_date\s*\(|date\s*\(\s*(File|Dir|F\b)', win):
            datetime_dropped += 1
            continue
        fsn = ['date_time']
    recv, shape = call_text(sha, s['line'], s['m'])
    kind = s['sec'] if s['sec'] in ('class', 'instance') else 'untyped'
    tag = '' if s['how'] in ('class', 'self') else ' [%s]' % s['how']
    multi = '|'.join(strip(n) for n in names) if len(names) > 1 else None
    for n in fsn:
        key = (strip(n), kind, '%s/%d' % (s['m'], s['ar']))
        add(cesp, key, (sha, s['line'], s['m']), arch,
            '%s:%s:%d%s' % (arch, s['file'], s['line'], tag), shape, multi=multi)

# compiled packages: counted only where no source of the package is held
# (the source sends are already counted above): kappa (kappa2 source),
# paragraph (pimos.tar.Z src_util/paragraph), fts/qxt/sancho2/tour (utter
# source), papyrus (source.tar) are skipped
PTF_COUNT = {'pimfep', 'pimscsi', 'pimmcsp', 'pimmutil', 'mpsicspR'}
ptf_untyped_skipped = collections.Counter()
ptf_rows = [json.loads(ln) for ln in open(os.path.join(OUT, 'ptf_sends.jsonl'))]
OWN = {r['cls']: set(r['preds']) for r in ptf_rows if r.get('classdef')}
PRED_FS = collections.defaultdict(bool)   # (pkg, cls, pred) references a simpos file class
for r in ptf_rows:
    if not r.get('classdef') and any(x.startswith('simpos##') and is_fs_class(x) for x in r['refs']):
        PRED_FS[(r['pkg'], r['cls'], r['pred'])] = True
for s in ptf_rows:
    if s.get('classdef') or s['pkg'] not in PTF_COUNT:
        continue
    sel = '%s/%d' % (s['sel'], s['ar'])
    site = ('ptf', s['pkg'], s['cls'], s['addr'])
    ex = 'ptf %s %s %s @%s' % (s['pkg'], strip(s['cls']), s['pred'], s['addr'])
    rc = s['recv_class']
    sender_fs = is_fs_class(s['cls']) or any(is_fs_class(n) for n in s['natures'] if n != s['cls'])
    pred_fs = PRED_FS[(s['pkg'], s['cls'], s['pred'])] or sender_fs
    if rc and rc.startswith('simpos##') and (is_fs_class(rc) or (strip(rc) == 'date_time' and sender_fs)) \
            and s['sel'] != 'class_object':
        key = (strip(rc), 'class', sel)
        add(False, key, site, 'ptf:' + s['pkg'], ex, '(compiled)', rc.split('##')[0])
        continue
    owned = OWN.get(s["cls"], set())
    if s['sel'] in GENERIC or sel in owned or (s['sel'].startswith('set_') and
                                            '%s/%d' % (s['sel'][4:], s["ar"]) in owned):
        continue
    # every selector from the two cells the brief names (pimfep pimos_file,
    # pimos_directory, which run on SIMPOS); elsewhere only the file vocabulary
    if s['cls'] in ('pimfep##pimos_file', 'pimfep##pimos_directory') or \
            ((NARROW_SENDER.search(strip(s['cls'])) or pred_fs) and s['sel'] in VOCAB):
        key = ('(file-ish)', 'untyped', sel)
        add(False, key, site, 'ptf:' + s['pkg'], ex, '(compiled, in %s)' % strip(s['cls']))
    elif s['sel'] in BASIC:
        ptf_untyped_skipped[sel] += 1


def write(path, table):
    out = []
    for (cls, kind, sel), r in table.items():
        name, ar = sel.rsplit('/', 1)
        if kind == 'untyped' or cls.startswith('retrieved'):
            impl = implemented_any(name, int(ar), None if kind == 'untyped' else kind)
        else:
            impl = implemented(cls, kind, name, int(ar), r['pkg'] if r['pkg'] not in (None, 'simpos') else None)
        if impl.startswith('MISSING') and r.get('multi') and not r.get('single'):
            impl = 'AMBIGUOUS (inherited via several natures: %s; MISSING among the file ones)' % sorted(r['multi'])[0]
        out.append((cls, kind, sel, len(r['sites']), len(r['archives']), r['ex'], r['shape'], impl))
    out.sort(key=lambda x: (x[0], x[1], -x[3], x[2]))
    with open(path, 'w') as f:
        f.write('class\tkind\tselector/arity\tcall_sites\tarchives\texample_site\targument_shape\timplemented_by\n')
        for r in out:
            f.write('\t'.join(map(str, r)) + '\n')
    return out


main = write(os.path.join(OUT, 'selectors.tsv'), rows[False])
cesp = write(os.path.join(OUT, 'selectors_cesp.tsv'), rows[True])
with open(os.path.join(OUT, 'summary.txt'), 'w') as f:
    f.write('date_time sends dropped (no file date nearby): %d\n' % datetime_dropped)
    f.write('untyped file-ish selectors on non-file-ish receivers (ESP, not in table): %d sites\n'
            % sum(untyped_selector_only.values()))
    f.write('  top: %s\n' % untyped_selector_only.most_common(15))
    f.write('ptf untyped BASIC selectors in non-file classes (not in table): %d\n' % sum(ptf_untyped_skipped.values()))
print('rows', len(main), 'cesp rows', len(cesp))
