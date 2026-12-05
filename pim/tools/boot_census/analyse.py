#!/usr/bin/env python3
"""analyse.py STATS.pkl PHASE[,PHASE] OUTPREFIX: the kind table, forms, missing list, shapes, entry reach."""
import os, sys, pickle
PIM = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
for d in ('ref/pu', 'ref/pimm', 'asm'): sys.path.insert(0, os.path.join(PIM, d))
import mekbn, kbn
import setup as SU
fw = mekbn.Firmware()
ent = fw.kl1_entries()
by_idx = {}
for n, e in ent.items():
    by_idx.setdefault(e[0], []).append(n)
TAG = lambda t: '-' if t is None else kbn.TAGS.get(t, '%02x' % t)
img = fw.img2

def reach(start, limit=6000):
    """BFS in image 2 from start: words seen, the upper-store targets (>= 6800) in BFS order
    with their source and distance (6c21 = pu.TRAP_ILLEGAL), empty words, jmpf2 words."""
    from collections import deque
    seen, q, hi, empty, unres = {start: 0}, deque([start]), {}, [], []
    while q and len(seen) < limit:
        a = q.popleft(); d = seen[a]
        if a >= len(img):
            continue
        x = img[a]
        if not x: empty.append(a); continue
        kind, t, falls = mekbn.flow(a, x)
        if kind == 'jmpf2': unres.append(a)
        nxt = []
        if t is not None: nxt.append(t)
        if falls or kind == 'call': nxt.append(a + 1)
        for b in nxt:
            if b >= len(img):
                hi.setdefault(b, (a, d + 1))
            if b not in seen:
                seen[b] = d + 1; q.append(b)
    return len(seen), hi, empty, unres

def main(path, phases, out):
    S = pickle.load(open(path, 'rb'))
    rows, base = {}, 0
    for p in phases.split(','):
        s = S[p]
        for (name, t, op), (cnt, first, pc) in s['kinds'].items():
            cls = {0x22: 2, 0x23: 3}.get(t)
            dn = by_idx.get(cls << 8 | op, ['?'])[0] if cls else '?'
            key = (name, dn)
            r = rows.get(key)
            if r is None:
                rows[key] = [cnt, base + first, pc, t, op]
            else:
                r[0] += cnt
                if base + first < r[1]: r[1], r[2], r[3], r[4] = base + first, pc, t, op
        base += s['n']
    # collapse to pimm kind (method name); decode names listed
    kinds = {}
    for (name, dn), (cnt, first, pc, t, op) in rows.items():
        k = kinds.setdefault(name, dict(count=0, first=10**18, dnames={}, form=False))
        k['count'] += cnt
        if first < k['first']: k['first'], k['pc'], k['word'] = first, pc, (t, op)
        k['dnames'][dn] = k['dnames'].get(dn, 0) + cnt
    for name, k in kinds.items():
        k['formed'] = {dn: SU.FORMS.get(SU.base(dn)) is not None for dn in k['dnames']}
        k['form'] = all(k['formed'].values())
    order = sorted(kinds.items(), key=lambda kv: kv[1]['first'])
    with open(out + '_kinds.tsv', 'w') as f:
        f.write('first\tcount\tkind\tform\tdecode names (count, form?)\tentry\tfirst pc\n')
        for name, k in order:
            dns = ' '.join('%s:%d%s' % (dn, c, '' if k['formed'][dn] else '!') for dn, c in sorted(k['dnames'].items(), key=lambda kv: -kv[1]))
            e = ent.get(max(k['dnames'], key=k['dnames'].get))
            f.write('%d\t%d\t%s\t%s\t%s\t%s\t%d\n' % (k['first'], k['count'], name, 'Y' if k['form'] else 'N', dns,
                    '%03x->%04x' % (e[0], e[1]) if e else '?', k['pc']))
    with open(out + '_missing.tsv', 'w') as f:
        f.write('first\tcount\tkind\tdecode names without a form\tentry\treach(words, >=6800, empty, jmpf2)\n')
        for name, k in order:
            if k['form']: continue
            miss = [dn for dn, ok in k['formed'].items() if not ok]
            e = ent.get(miss[0])
            rc = reach(e[1]) if e else None
            f.write('%d\t%d\t%s\t%s\t%s\t%s\n' % (k['first'], k['count'], name, ','.join(miss),
                    '%03x->%04x' % (e[0], e[1]) if e else '?',
                    '%d words; upper: %s; empty %s; jmpf2 %d' % (rc[0], ' '.join('%04x<-%04x@%d' % (b, a, d) for b, (a, d) in list(rc[1].items())[:4]), ['%04x' % a for a in rc[2][:2]], len(rc[3])) if rc else '?'))
    # shapes
    sh, base = {}, 0
    for p in phases.split(','):
        s = S[p]
        for key, (cnt, first) in s['shapes'].items():
            if len(key) == 4: key = (key[0], key[1], None, key[2], key[3])
            r = sh.setdefault(key, [0, 10**18])
            r[0] += cnt; r[1] = min(r[1], base + first)
        base += s['n']
    with open(out + '_shapes.tsv', 'w') as f:
        f.write('kind\tA[x] tag (op register for wait/get/put_atom)\tA[x] deref tag\tA[y] tag\tA[y] deref tag\tcount\tfirst\n')
        for (name, tx, dtx, ty, dty), (cnt, first) in sorted(sh.items(), key=lambda kv: (kinds[kv[0][0]]['first'], kv[1][1])):
            f.write('%s\t%s\t%s\t%s\t%s\t%d\t%d\n' % (name, TAG(tx), TAG(dtx), TAG(ty), TAG(dty), cnt, first))
    nform = sum(1 for k in kinds.values() if k['form'])
    print('%s: %d instructions, %d kinds, %d with forms, %d without' % (phases, base, len(kinds), nform, len(kinds) - nform))

main(*sys.argv[1:])
