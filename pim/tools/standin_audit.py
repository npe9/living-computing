#!/usr/bin/env python3
"""The per-method stand-in audit (docs/gaps.md "SIMPOS stand-ins"; owner,
2026-12-09, "Do recommended").  OURS (tooling).

For every method of every class in psi/standin/*.esp and
psi/standin/*/*.esp, and every Python
model in kl0.SIMPOS_MODELS (psi/kl0.py and the *_simpos.py, windev.py,
simpos_files.py modules it installs), the label it carries:

- an ESP method: the first label word in the comment block directly above
  its first clause (blank lines skipped); with no block, an overload
  stacked directly under a labelled method of the same selector takes
  that label (counted apart, as "group"); else the file
  header's "Every method is X" / "HELD-SOURCE: below" statement
  (counted apart, as "header"); with neither, UNLABELLED.
- a Python model: its module's LABELS entry for its key, else the first
  label word of its docstring (a lambda: the Machine method it calls),
  else of its module docstring's first line ("module"), else UNLABELLED.

The label words (an explicit `LABEL: X` line wins; otherwise the first
word in the block):RECONSTRUCTED-FROM-MANUAL, HELD-SOURCE
and HELD (both counted HELD), PRINTED, DERIVED, INTERPOLATED, INFERENCE,
KNOWN-PLAINTEXT, READ, UNKNOWN, OURS.

The spot check: docs/simpos/standin_spotcheck_2026-12-09.tsv records, for
a sample of the methods whose label cites a manual page (TM-/TR-/manual
p.N), whether the page cited supports it.  Each row carries the sha1 of
the label block it checked; a row whose method or block has changed since
is reported STALE, not as a pass.

    python3 tools/standin_audit.py              summary on stdout
    python3 tools/standin_audit.py --methods    one TSV line per method
    python3 tools/standin_audit.py --sample N   the N-method spot-check sample (deterministic)
"""
import glob
import hashlib
import os
import re
import sys

PIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(PIM, 'psi'))

WORDS = ['RECONSTRUCTED-FROM-MANUAL', 'HELD-SOURCE', 'HELD', 'PRINTED',
         'DERIVED', 'INTERPOLATED', 'INFERENCE', 'KNOWN-PLAINTEXT', 'READ',
         'UNKNOWN', 'OURS']
WORD_RE = re.compile(r'(?<![A-Za-z-])(' + '|'.join(re.escape(w) for w in WORDS) + r')(?![A-Za-z])')
CANON = {'HELD-SOURCE': 'HELD'}
ORDER = ['PRINTED', 'HELD', 'DERIVED', 'RECONSTRUCTED-FROM-MANUAL', 'INTERPOLATED',
         'INFERENCE', 'KNOWN-PLAINTEXT', 'READ', 'UNKNOWN', 'OURS', 'UNLABELLED']
# a manual page citation: TM-125 p17, TR-056 PDF p14, TM-112 p.16, manual p 3
CITE_RE = re.compile(r'\b(T[MR]-\d+|manual)\b[^%\n;)]{0,40}?\bp\.?\s?\d+', re.I)
SPOTCHECK = os.path.join(PIM, 'docs', 'simpos', 'standin_spotcheck_2026-12-09.tsv')


def first_label(text):
    m = re.search(r'LABEL:\s*' + WORD_RE.pattern, text) or WORD_RE.search(text)
    return CANON.get(m.group(1), m.group(1)) if m else None


def header_label(lines):
    head = []
    for ln in lines:
        if re.match(r'\s*class\s', ln):
            break
        head.append(ln)
    h = ' '.join(x.lstrip('% ').rstrip() for x in head)
    m = re.search(r'[Ee]very (?:other )?method(?: below| here| of it)? is (?:\w+ )?\(?(' +
                  '|'.join(WORDS) + r')', h)
    if m:
        return CANON.get(m.group(1), m.group(1))
    if re.search(r'HELD-SOURCE: below', h):
        return 'HELD'
    return None


def head_line(x):
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], str) and isinstance(x[2], int):
            return x[2]
        for y in x:
            n = head_line(y)
            if n:
                return n
    return None


def comment_block(lines, i):
    """the comment lines directly above line index i (0-based)"""
    j = i - 1
    while j >= 0 and not lines[j].strip():
        j -= 1
    out = []
    while j >= 0 and lines[j].lstrip().startswith('%'):
        out.append(lines[j])
        j -= 1
    return list(reversed(out))


def esp_methods():
    import espc
    out = []
    # psi/standin/icotext/ (2026-12-26): one application's stand-ins, in
    # other packages than simpos (psi/icotext_lax.py)
    for path in sorted(glob.glob(os.path.join(PIM, 'psi', 'standin', '*.esp'))
                       + glob.glob(os.path.join(PIM, 'psi', 'standin', '*', '*.esp'))):
        text = open(path, encoding='utf-8').read()
        lines = text.split('\n')
        hdr = header_label(lines)
        defs, _ = espc.parse_text(text, os.path.basename(path))
        for d in defs:
            if d['kw'] != 'class':
                continue
            seen, named = set(), {}
            for c in d['clauses']:
                if c['kind'] != 'method':
                    continue
                key = (c['section'], c['name'], len(c['head']), c['role'])
                if key in seen:
                    continue
                seen.add(key)
                ln = head_line(c['head'])
                if ln is None:
                    pat = re.compile(r'^\s*(?:before|after)?:' + re.escape(c['name']) + r'\s*(;|:-)')
                    ln = next((k + 1 for k in range(d['line'] - 1, len(lines)) if pat.match(lines[k])), None)
                # the head line: the line at or above ln that starts the clause
                k = (ln or 1) - 1
                while k > 0 and not re.match(r'^\s*(?:before|after)?:' + re.escape(c['name']) + r'\b', lines[k]):
                    k -= 1
                block = comment_block(lines, k)
                btxt = '\n'.join(block)
                lab = first_label(btxt)
                src = 'block'
                if lab is None and not block and c['name'] in named:
                    # an overload stacked under the same selector's block
                    lab, src = named[c['name']], 'group'
                    btxt = '(as %s above)' % c['name']
                if lab is None and hdr:
                    lab, src = hdr, 'header'
                if lab is None:
                    lab, src = 'UNLABELLED', '-'
                else:
                    named.setdefault(c['name'], lab)
                name = '%s:%s/%d' % (d['name'], c['name'], len(c['head']))
                if c['section'] == 'class':
                    name = '%s:class %s/%d' % (d['name'], c['name'], len(c['head']))
                if c['role'] != 'primary':
                    name += ' (%s)' % c['role']
                out.append({'kind': 'esp', 'id': name, 'file': os.path.relpath(path, PIM),
                            'line': k + 1, 'label': lab, 'from': src, 'block': btxt,
                            'cites': bool(CITE_RE.search(btxt)),
                            'sha': hashlib.sha1(btxt.encode()).hexdigest()[:12]})
    return out


def py_models():
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        import kl0
    out = []
    items = []
    for key, f in sorted(kl0.SIMPOS_MODELS.items(), key=lambda kv: tuple(map(str, kv[0]))):
        # a model that wraps another (its __wrapped__, PAPYRUS 2026-12-10:
        # librarian_simpos's check_info/3 and get_class_object/3 wrap
        # kl0's) is listed with the one it wraps, each in its own file
        while f is not None:
            items.append((key, f))
            f = getattr(f, '__wrapped__', None)
    for key, f in items:
        modname = getattr(f, '__module__', None) or 'kl0'
        mod = sys.modules.get(modname)
        labels = getattr(mod, 'LABELS', {}) if mod else {}
        txt = labels.get(key) if isinstance(labels, dict) else None
        src = 'LABELS'
        if txt is None:
            txt, src = (getattr(f, '__doc__', None) or ''), 'docstring'
        if not txt and getattr(f, '__name__', '') == '<lambda>':
            # a lambda wrapping a Machine method: that method's docstring
            for nm in f.__code__.co_names:
                if getattr(getattr(kl0.Machine, nm, None), '__doc__', None):
                    txt = getattr(kl0.Machine, nm).__doc__
                    break
        lab = first_label(txt)
        if lab is None and mod is not None and first_label((mod.__doc__ or '').split('\n')[0]):
            # the module's first docstring line grades every model in it
            txt, src = mod.__doc__.split('\n')[0], 'module'
            lab = first_label(txt)
        if lab is None:
            lab, src = 'UNLABELLED', '-'
        cls = key[0].split('##')[-1]
        name = '%s:%s%s/%d' % (cls, 'class ' if key[1] == 'class' else '', key[2], key[3])
        out.append({'kind': 'py', 'id': name, 'file': 'psi/%s.py' % modname, 'line': 0,
                    'label': lab, 'from': src, 'block': txt, 'cites': bool(CITE_RE.search(txt)),
                    'sha': hashlib.sha1(txt.encode()).hexdigest()[:12]})
    return out


def all_methods():
    return esp_methods() + py_models()


def sample(ms, n):
    """the deterministic spot-check sample: methods whose label block cites a
    manual page and whose label is PRINTED, RECONSTRUCTED-FROM-MANUAL or
    INTERPOLATED, ordered by the sha1 of their id"""
    pool = [m for m in ms if m['cites'] and m['label'] in
            ('PRINTED', 'RECONSTRUCTED-FROM-MANUAL', 'INTERPOLATED')]
    pool.sort(key=lambda m: hashlib.sha1(m['id'].encode()).hexdigest())
    return pool[:n]


def spotcheck(ms):
    """-> rows of the spot-check TSV, each with 'status' PASS / FAIL /
    STALE (method gone or its label block changed since the check)"""
    if not os.path.exists(SPOTCHECK):
        return []
    by = {(m['file'], m['id']): m for m in ms}
    rows = []
    with open(SPOTCHECK, encoding='utf-8') as fh:
        hdr = fh.readline().rstrip('\n').split('\t')
        for ln in fh:
            if not ln.strip():
                continue
            r = dict(zip(hdr, ln.rstrip('\n').split('\t')))
            m = by.get((r['file'], r['method']))
            if m is None or m['sha'] != r['block_sha1']:
                r['status'] = 'STALE'
            else:
                r['status'] = r['verdict']
            rows.append(r)
    return rows


def main(argv):
    ms = all_methods()
    if '--methods' in argv:
        for m in ms:
            print('\t'.join([m['file'], str(m['line']), m['id'], m['label'], m['from'],
                             'cites' if m['cites'] else '-']))
        return 0
    if '--sample' in argv:
        n = int(argv[argv.index('--sample') + 1])
        print('file\tline\tmethod\tlabel\tblock_sha1\tlabel_block')
        for m in sample(ms, n):
            print('\t'.join([m['file'], str(m['line']), m['id'], m['label'], m['sha'],
                             ' / '.join(x.strip('% ').strip() for x in m['block'].split('\n'))]))
        return 0
    import collections
    for kind in ('esp', 'py'):
        c = collections.Counter(m['label'] for m in ms if m['kind'] == kind)
        f = collections.Counter(m['from'] for m in ms if m['kind'] == kind)
        print(kind, sum(c.values()), dict(sorted(c.items(), key=lambda kv: ORDER.index(kv[0]))),
              dict(f))
    sc = spotcheck(ms)
    if sc:
        c = collections.Counter(r['status'] for r in sc)
        print('spot check', dict(c))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
