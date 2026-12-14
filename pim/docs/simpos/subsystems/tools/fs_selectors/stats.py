"""Report numbers from selectors.tsv (OURS).  python3 -I stats.py OUTDIR"""
import collections
import csv
import os
import sys

D = sys.argv[1]
for fn in ('selectors.tsv', 'selectors_cesp.tsv'):
    rows = list(csv.DictReader(open(os.path.join(D, fn)), delimiter='\t'))
    print('==', fn)
    by = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        k = r['kind'] if r['kind'] == 'untyped' else 'typed'
        m = r['implemented_by'].startswith('MISSING')
        a = r['implemented_by'].startswith('AMBIGUOUS')
        by[k][0] += 1
        by[k][1] += int(r['call_sites'])
        by[k][2] += m
        by[k][3] += int(r['call_sites']) if m else 0
        by[k + '_ambiguous'][0] += a
    print(dict(by))
    pc = collections.Counter()
    pcs = collections.Counter()
    tot = collections.Counter()
    for r in rows:
        if r['kind'] == 'untyped':
            continue
        tot[r['class']] += 1
        if r['implemented_by'].startswith('MISSING'):
            pc[r['class']] += 1
            pcs[r['class']] += int(r['call_sites'])
    print('MISSING per class (rows/sites of total rows):',
          ', '.join('%s %d/%d (%d sites)' % (c, pc[c], tot[c], pcs[c]) for c in sorted(tot, key=lambda c: (-pc[c], c))))
    if fn == 'selectors.tsv':
        print('-- top typed MISSING')
        ms = sorted([r for r in rows if r['kind'] != 'untyped' and r['implemented_by'].startswith('MISSING')],
                    key=lambda r: -int(r['call_sites']))
        for r in ms[:16]:
            print(' | '.join((r['class'], r['kind'], r['selector/arity'], r['call_sites'], r['archives'],
                              r['example_site'], r['argument_shape'], r['implemented_by'][:30])))
        print('-- top untyped MISSING')
        ms = sorted([r for r in rows if r['kind'] == 'untyped' and r['implemented_by'].startswith('MISSING')],
                    key=lambda r: -int(r['call_sites']))
        for r in ms[:14]:
            print(' | '.join((r['selector/arity'], r['call_sites'], r['archives'], r['example_site'],
                              r['argument_shape'])))
