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
STEP = [0]          # the loop's instruction count (0-based), set at each step
FIRSTQ = {}         # name -> the first step asking about it (QueryLog)
ALL = '*'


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
        assert not set.__len__(pimf.INJECTED), 'a recording run with an injection'
        # made BEFORE start(): a name asked during the start (apply_families,
        # the u3e boot) is recorded at 0, so no checkpoint is used for it
        STEP[0] = 0
        pimf.INJECTED = QueryLog()
        self.digs = None

    def loaded(self):
        """after start(): the code as this run loaded it (a file edited
        during the run, checked again at the end, leaves no set)"""
        self.digs = digests(module_paths())

    def save(self, n, p, m, out, events):
        with gzip.open(os.path.join(self.tmp, _name(n)), 'wb', compresslevel=1) as f:
            pickle.dump(dict(n=n, out=dict(matched=out['matched'], words=out['words'],
                                           kinds=dict(out['kinds'])),
                             p=p, m=m, events=events), f, protocol=pickle.HIGHEST_PROTOCOL)
        self.saved.append(n)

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
        man = dict(pred=list(self.pred), flags=self.flags, every=EVERY, saved=self.saved,
                   summary=summary, firstq={k: v for k, v in FIRSTQ.items() if isinstance(k, str)},
                   digests=now, fingerprint=fingerprint(now, self.flags))
        with open(os.path.join(self.tmp, 'manifest.json'), 'w') as f:
            json.dump(man, f, indent=0, sort_keys=True)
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
            or not all(k in man for k in ('digests', 'fingerprint', 'saved', 'firstq', 'summary')):
        return None
    if check and not fresh(man):
        return None
    return man


def fresh(man):
    """the manifest's code is this tree's (every file it names, unchanged)"""
    return fingerprint(digests(man['digests']), man['flags']) == man['fingerprint']


def choose(man, name):
    """the latest checkpoint count C <= the first question about name
    (or '*'), or None"""
    first = min(man['firstq'].get(name, float('inf')), man['firstq'].get(ALL, float('inf')))
    ok = [n for n in man['saved'] if n <= first]
    return max(ok) if ok else None


def load(pred, n):
    with gzip.open(os.path.join(DIR, _tag(pred), _name(n)), 'rb') as f:
        return pickle.load(f)
