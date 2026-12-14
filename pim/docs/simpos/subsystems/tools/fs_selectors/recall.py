"""Recall check (OURS): every file-family SIMPOS_MODELS key (incl.
simpos_files.LABELS) should appear in selectors.tsv as a typed row, an
untyped row, or a retrieved(directory) row; prints the ones absent.
    python3 -I recall.py OUTDIR
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'psi'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
from fsclasses import is_fs_class  # noqa: E402
import simpos_files  # noqa: E402
import kl0  # noqa: E402

D = sys.argv[1]
rows = list(csv.DictReader(open(os.path.join(D, 'selectors.tsv')), delimiter='\t'))
typed = {(r['class'], r['kind'], r['selector/arity']) for r in rows}
unt = {r['selector/arity'] for r in rows if r['kind'] == 'untyped'}
n = absent = 0
for (cid, sec, sel, ar) in kl0.SIMPOS_MODELS:
    name = cid.split('##')[1]
    if not is_fs_class(name):
        continue
    n += 1
    s = '%s/%d' % (sel, ar)
    if (name, sec, s) in typed or s in unt or ('retrieved(directory)', sec, s) in typed:
        continue
    absent += 1
    lab = simpos_files.LABELS.get((cid, sec, sel, ar), '')
    print('ABSENT', cid, sec, s, '|', lab[:110])
print('file-family model keys', n, 'absent', absent)
