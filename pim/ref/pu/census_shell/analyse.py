#!/usr/bin/env python3
"""Scratch: classify boot0_shell.py's pickle the way f4_count.census does.

    python3 analyse.py IN.pkl OUTPREFIX [N]   (N: only instructions < N)
"""
import collections
import contextlib
import io
import os
import pickle
import sys

PIM = '/Users/npe/src/living-computing/pim'
sys.path.insert(0, os.path.join(PIM, 'ref', 'pu'))
import f4_count as F  # noqa: E402

r = pickle.load(open(sys.argv[1], 'rb'))
pre = sys.argv[2]
LIM = int(sys.argv[3]) if len(sys.argv) > 3 else None
with contextlib.redirect_stdout(io.StringIO()):
    F.apply_families()
dec = F.pimf.decode_table()
SU, pimf = F.SU, F.pimf

if LIM is not None:
    # recount from first index only is impossible per instruction; the
    # trial pickle must itself be run to LIM
    assert r['n'] <= LIM, 'run the driver to N'


def kind_of(t, v, name, where):
    if where == 'stub':
        return 'pimm.py stub %s' % name, '?'
    n, base, _ = dec.get((t, v >> 24 & 255), ('?', '?', None))
    return n, base


rows = {}
pnames = collections.defaultdict(set)
for key, (t, v, name, where) in r['cell'].items():
    k, base = kind_of(t, v, name, where)
    c, f = r['cnt'][key], r['first'][key]
    row = rows.setdefault(k, [f, 0, base, (t & 3) << 8 | (v >> 24 & 255)])
    row[0] = min(row[0], f)
    row[1] += c
    pnames[k].add(name)
# shapes per kind
shp = collections.defaultdict(set)
for (kk, tx, ty), (c, f) in r['shape'].items():
    if isinstance(kk, tuple):
        k = dec.get((kk[0], kk[1]), ('?',))[0]
    else:
        k = 'pimm.py stub %s' % r['cell'][kk][2]
    shp[k].add((tx, ty))
out = []
for k, (first, cnt, base, idx) in sorted(rows.items(), key=lambda kv: kv[1][0]):
    form = SU.base(k) in SU.FORMS
    rt = base in pimf.ROUTINES
    out.append((first, cnt, k, form, rt, idx, len(shp[k]), sorted(pnames[k])))
stub = [o for o in out if o[2].startswith('pimm.py stub')]
fw = [o for o in out if o not in stub]
miss = [o for o in fw if not (o[3] and o[4])]
with open(pre + '_kinds.tsv', 'w') as f:
    f.write('first\tcount\tkind\tform\tpimf\tdecode_index\tshapes\tpimm_names\n')
    for o in out:
        f.write('%d\t%d\t%s\t%s\t%s\t%03x\t%d\t%s\n' % (o[0], o[1], o[2], 'Y' if o[3] else 'N',
                                                       'Y' if o[4] else 'N', o[5], o[6],
                                                       ','.join(o[7])))
print('instructions %d reductions %d stop %s' % (r['n'], r['reductions'], r['stop'][:300]))
print('firmware kinds %d; lacking form or pimf %d (%d instr), first at %d; form missing %d; '
      'pimf missing %d; stubs %d kinds %d instr first %d'
      % (len(fw), len(miss), sum(o[1] for o in miss), miss[0][0] if miss else -1,
         sum(not o[3] for o in fw), sum(not o[4] for o in fw), len(stub),
         sum(o[1] for o in stub), stub[0][0] if stub else -1))
print('shapes (kind x raw tag pair): all %d; in kinds lacking %d; in kinds with both %d'
      % (sum(o[6] for o in fw), sum(o[6] for o in miss), sum(o[6] for o in fw if o[3] and o[4])))
with open(pre + '_missing.tsv', 'w') as f:
    f.write('first\tcount\tkind\tform\tpimf\tdecode_index\tshapes\n')
    for o in miss:
        f.write('%d\t%d\t%s\t%s\t%s\t%03x\t%d\n' % (o[0], o[1], o[2], 'Y' if o[3] else 'N',
                                                  'Y' if o[4] else 'N', o[5], o[6]))
print('marks', r['mark'])
print('marks reductions', r.get('markred'))
