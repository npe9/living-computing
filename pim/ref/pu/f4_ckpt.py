"""Checkpoints of the counted --boot run (F4 twenty-ninth milestone, OURS
tooling: speed only, no result changes).

The counted run (f4_count.py --boot) carries one state, (p, m) = (ref/pu's
PU, pimf's Machine), from ipl:boot/0 onward; nothing outside that state
and f4_count.EVENTS changes during the loop (OBSERVED 2026-12-15: every
module global under pim/ hashed before and after 300,000 steps; the only
others that change are pu._FIELD_CACHE, a cache keyed by the word's
value, pu._UPC and synth_check.FAMA7_CUR, each set before it is read, and
ref_scsi's constants, imported lazily).  So a pickle of (p, m, EVENTS,
the counts so far) taken at the top of the loop (a routine boundary, all
committed, the per-step logs empty) resumes the run exactly.

A plain `--boot` run (no injection, the default LIMIT, F4_CKPT not 0)
saves one every EVERY instructions into DIR/<pred>.tmp, and at its end
writes a manifest and renames the set to DIR/<pred>: the run's summary,
the instruction counts saved, the FINGERPRINT (the content of every
module file under pim/ the run loaded, the held archives and
kl1_encoding.md, the interpreter) and FIRSTQ.  One set per tree: a new
run replaces the old one.

FIRSTQ: during that run pimf.INJECTED is a QueryLog, a set that records,
for every name it is asked about, the first instruction (0-based) at
whose step the question was asked.  A pimf injection (`pimf.INJECTED.add
(name)` and nothing else) changes the run only where `name in INJECTED`
is evaluated; before FIRSTQ[name] every question gets the same answer as
in the uninjected run, so the injected run's state at any count C <=
FIRSTQ[name] is the uninjected run's.  f4_count --inject NAME --boot
then resumes from the latest checkpoint C <= FIRSTQ[name] (the last one
when the name was never asked); any other injection, a stale fingerprint
or no manifest runs from the start as before.  A question that is not a
membership test (len, iteration, ...) is recorded as '*': every name's
first question.

Other injections (F4 thirty-third milestone: with the stop at 200M a run
from the start takes hours) resume in the same way, on other questions
kept in FIRSTQ (f4_count.ckpt_questions names each injection's):
  'w:hhhh'      the held word's first execution (note): a word-scoped
                reading (F4_STROP, 'off_*') is asked only there (the word
                before it is taken too);
  'k:SET:key'   the first time the S stage's set SET held key when asked
                (KeyLog; F4_SETUP's entries, and pu.py's frames set
                END_PENDING_FRAMES, asked at an end with a call pending);
  's:kind'      kind's first suspension (4e84 executed: decision 25's
                cells are read there first).
An injection that lays other cells at the start (or none) is resumed on
the checkpoint with those cells put as its own start has them
(start_cells, patch).

Verified (f4_count --ckpt-verify): each checkpoint resumed to the end
gives the full run's summary exactly."""
import glob
import gzip
import hashlib
import json
import os
import pickle
import platform
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
DIR = os.environ.get('F4_CKPT_DIR') or os.path.join(HERE, 'build', 'f4_ckpt')
EVERY = int(os.environ.get('F4_CKPT_EVERY', '1000000'))
# the millions where most injections decide (f4_count.INJECT's pins): saved
# ten times as often, so that their runs are short
DENSE, DENSE_EVERY = (0, 191, 199, 200), 100000


def due(n):
    """a recording run saves a checkpoint at instruction n"""
    return n > 0 and (n % EVERY == 0 or n % DENSE_EVERY == 0 and n // 1000000 in DENSE)
STEP = [0]          # the loop's instruction count (0-based), set at each step
FIRSTQ = {}         # name -> the first step asking about it (QueryLog)
ALL = '*'


def note(n, trace, kind):
    """instruction n ran the held words in trace (a recording run)"""
    for u, _x in trace:
        if u not in WORDS:
            WORDS[u] = n
        if u == 0x4e84 and kind not in SUSPENDED:
            SUSPENDED[kind] = n


WORDS, SUSPENDED = {}, {}       # upc / kind -> the first instruction


class KeyLog(set):
    """a setup.py set during a recording run: the first instruction at
    which each member was asked for and found"""
    name = None

    def __contains__(self, k):
        if not set.__contains__(self, k):
            return False
        q = 'k:%s:%r' % (self.name, k)
        if q not in FIRSTQ:
            FIRSTQ[q] = STEP[0]
        return True


def key_logs(mod, names):
    """mod's sets of those names made KeyLogs (after start())"""
    for n in names:
        s = getattr(mod, n)
        assert type(s) is set, n
        k = KeyLog(s)
        k.name = n
        setattr(mod, n, k)


LOW = 1 << 16           # the start's OURS cells are below it, or past 32 bits


def start_cells(p):
    """{address: word} of the start's low cells (and the timer's)"""
    return {a: tuple(w) for a, w in p.mem.items() if a < LOW or a > 0xffffffff}


def start_sig(p):
    """a digest of the rest of the start's state: an injection whose start
    differs there is not resumed"""
    h = hashlib.sha256()
    for a in sorted(p.mem):
        if not (a < LOW or a > 0xffffffff):
            h.update(('%x %r\n' % (a, tuple(p.mem[a]))).encode())
    for d in (p.r, p.w, p.an, p.flags):
        it = d.items() if hasattr(d, 'items') else enumerate(d)
        h.update(repr(sorted((k, repr(v)) for k, v in it if k != 'GMI')).encode())
    return h.hexdigest()


def patch(p, m, base, own):
    """the checkpoint (p, m) of the run whose start had the cells base, as
    the run whose start has the cells own -> the number of cells changed"""
    n = 0
    for a in sorted(set(base) | set(own)):
        if base.get(a) == own.get(a):
            continue
        n += 1
        for mem in (p.mem, m.s.mem):
            if mem.get(a) != base.get(a):
                raise ValueError('f4_ckpt: cell %x changed before the checkpoint' % a)
            if a in own:
                mem[a] = own[a]
            else:
                mem.pop(a, None)
    return n


class QueryLog(set):
    """pimf.INJECTED during a recording run (see the module doc)"""

    def _all(self):
        FIRSTQ.setdefault(ALL, STEP[0])

    def __contains__(self, k):
        if k not in FIRSTQ:
            FIRSTQ[k] = STEP[0]
        return set.__contains__(self, k)

    def __iter__(self):
        self._all()
        return set.__iter__(self)

    def __len__(self):
        self._all()
        return set.__len__(self)

    def __bool__(self):
        self._all()
        return set.__len__(self) > 0


def _data_files():
    return sorted(glob.glob(os.path.join(PIM, 'docs', 'nonlocal', '*.tar.Z'))) \
        + [os.path.join(PIM, 'docs', 'kl1_encoding.md')]


def module_paths():
    """the relative paths of every loaded module file under pim/, and the
    data files"""
    out = set()
    for mod in list(sys.modules.values()):
        f = getattr(mod, '__file__', None)
        if f and os.path.abspath(f).startswith(PIM + os.sep) and f.endswith('.py'):
            out.add(os.path.relpath(os.path.abspath(f), PIM))
    out.update(os.path.relpath(f, PIM) for f in _data_files() if os.path.exists(f))
    return sorted(out)


def digests(paths):
    """{relative path: sha256 of its content} under pim/"""
    out = {}
    for rel in paths:
        try:
            with open(os.path.join(PIM, rel), 'rb') as f:
                out[rel] = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            out[rel] = 'MISSING'
    return out


def fingerprint(digs, flags):
    h = hashlib.sha256()
    h.update(('%s %s %r\n' % (platform.python_implementation(), sys.version,
                               sorted(flags.items()))).encode())
    for rel in sorted(digs):
        h.update(('%s %s\n' % (rel, digs[rel])).encode())
    return h.hexdigest()


def _tag(pred):
    # one set per predicate and interpreter (a python3 --boot does not
    # replace the pypy3 set, which is stale for it anyway)
    return '_'.join(pred).replace('/', '_') + '.' + platform.python_implementation().lower()


def _name(n):
    return 'at%09d.pkl.gz' % n


class Recorder:
    """saves checkpoints during a plain --boot run"""

    def __init__(self, pred, flags):
        import pimf
        self.pred, self.flags = pred, flags
        self.tmp = os.path.join(DIR, _tag(pred) + '.tmp')
        shutil.rmtree(self.tmp, ignore_errors=True)
        os.makedirs(self.tmp)
        self.saved = []
        FIRSTQ.clear()
        WORDS.clear()
        SUSPENDED.clear()
        assert not set.__len__(pimf.INJECTED), 'a recording run with an injection'
        # made BEFORE start(): a name asked during the start (apply_families,
        # the u3e boot) is recorded at 0, so no checkpoint is used for it
        STEP[0] = 0
        pimf.INJECTED = QueryLog()
        self.digs = None

    def loaded(self, p=None):
        """after start(): the code as this run loaded it (a file edited
        during the run, checked again at the end, leaves no set)"""
        self.digs = digests(module_paths())
        self.cells = start_cells(p) if p is not None else {}
        self.sig = start_sig(p) if p is not None else ''

    def save(self, n, p, m, out, events):
        with gzip.open(os.path.join(self.tmp, _name(n)), 'wb', compresslevel=1) as f:
            pickle.dump(dict(n=n, out=dict(matched=out['matched'], words=out['words'],
                                           kinds=dict(out['kinds'])),
                             p=p, m=m, events=events), f, protocol=pickle.HIGHEST_PROTOCOL)
        self.saved.append(n)
        self.manifest(None, self.digs)      # the set so far (used while the run goes on)

    def manifest(self, summary, now):
        man = dict(pred=list(self.pred), flags=self.flags, every=EVERY, saved=self.saved,
                   summary=summary, firstq=dict({k: v for k, v in FIRSTQ.items() if isinstance(k, str)},
                               **{'w:%04x' % u: v for u, v in WORDS.items()},
                               **{'s:%s' % k: v for k, v in SUSPENDED.items()}),
                   start_sig=self.sig,
                   start_cells=sorted([a, list(w)] for a, w in self.cells.items()),
                   digests=now, fingerprint=fingerprint(now, self.flags))
        f = os.path.join(self.tmp, 'manifest.json')
        with open(f + '.new', 'w') as out:
            json.dump(man, out, indent=0, sort_keys=True)
        os.rename(f + '.new', f)

    def finish(self, summary):
        import pimf
        pimf.INJECTED = set(set.__iter__(pimf.INJECTED))
        paths = module_paths()
        now = digests(paths)
        moved = sorted(k for k in self.digs if now.get(k) != self.digs[k])
        if moved:
            shutil.rmtree(self.tmp, ignore_errors=True)
            print('f4_ckpt: %s changed during the run: no checkpoint set kept' % ', '.join(moved))
            return None
        self.manifest(summary, now)
        final = os.path.join(DIR, _tag(self.pred))
        old = final + '.old'
        shutil.rmtree(old, ignore_errors=True)
        if os.path.exists(final):
            os.rename(final, old)
        os.rename(self.tmp, final)
        shutil.rmtree(old, ignore_errors=True)
        return final


def manifest(pred, flags, check=True):
    """the manifest of pred's set, or None (none, or a stale fingerprint
    when check)"""
    path = os.path.join(DIR, _tag(pred), 'manifest.json')
    try:
        with open(path) as f:
            man = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(man, dict) or man.get('flags') != flags \
            or not all(k in man for k in ('digests', 'fingerprint', 'saved', 'firstq', 'summary', 'start_cells')):
        return None
    if check and not fresh(man):
        return None
    return man


def fresh(man):
    """the manifest's code is this tree's (every file it names, unchanged)"""
    return fingerprint(digests(man['digests']), man['flags']) == man['fingerprint']


def first(man, names):
    """the first instruction at which one of the questions names (or '*')
    was asked, or inf"""
    return min(man['firstq'].get(k, float('inf')) for k in tuple(names) + (ALL,))


def effects_path(pred):
    return os.path.join(DIR, _tag(pred), 'effects.json')


def effect_from(man, names):
    """the checkpoint up to which f4_effects.py (pimf alone) found the run
    with a pimf injection to be the recorded run, or None (no such file for
    this set, or a name asked in the start)"""
    try:
        with open(effects_path(man['pred'])) as f:
            eff = json.load(f)
    except (OSError, ValueError):
        return None
    if eff.get('fingerprint') != man['fingerprint'] or len(names) != 1 \
            or not man['firstq'].get(names[0], 1) or ALL in man['firstq']:
        return None
    e = eff['names'].get(names[0])
    if not e or e['first'] != man['firstq'].get(names[0]):
        return None         # (asked by the held side or the harness as well)
    return e['from']


def choose(man, names):
    """the latest checkpoint count C <= the first of the questions names
    (or '*'), or the later one f4_effects.py allows, or None"""
    first_ = first(man, names)
    far = effect_from(man, names)
    if far in man['saved']:
        return far
    ok = [n for n in man['saved'] if n <= first_]
    return max(ok) if ok else None


def load(pred, n):
    with gzip.open(os.path.join(DIR, _tag(pred), _name(n)), 'rb') as f:
        return pickle.load(f)
