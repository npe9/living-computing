#!/usr/bin/env python3
"""Show what ref/pu's held words did at u3e boundaries (from the record,
record_u3e.py): the instruction, its operands, the registers and cells
it read (the pre-state's values of those it wrote) and wrote.

    python3 ref/pimf/show_u3e.py K [K2]          steps K..K2 (u3e's k)
    python3 ref/pimf/show_u3e.py --kind NAME [N] the first N steps of a kind
    python3 ref/pimf/show_u3e.py --paths         kinds by distinct microword paths
    python3 ref/pimf/show_u3e.py --trace K       step K's held words (mekbn.rtl)
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import record_u3e as RU  # noqa: E402
import state as ST  # noqa: E402


def f(w):
    return ST.fmt(w)


def show(rec, idx, full, w=True):
    st = rec['steps'][idx]
    s = full[idx]
    t, v = st['cell']
    print('== k %s  pc %x  %s  op %02x x %d y %d z %d  (%d words, entry %04x)'
          % (st['k'], st['pc'], st['name'], v >> 24 & 255, v >> 16 & 255, v >> 8 & 255, v & 255,
             st['words'], st['path'][0] if st['path'] else -1))
    print('   pre: %s  R11 %s' % (s['ops'], s['r11']))
    for part in ('r', 'an', 'w', 'mem', 'sreg') if w else ('r', 'an', 'mem', 'sreg'):
        items = sorted(st['post'][part].items())
        if len(items) > 24:
            print('   %-4s %d entries; the first 12 and the last 4:' % (part, len(items)))
            items = items[:12] + items[-4:]
        for key, val in items:
            old = s[part].get(key)
            kk = ('%x' % key) if isinstance(key, int) else key
            print('   %-4s %-9s %s -> %s' % (part, kk, f(old), f(val)))


def chain(mem, w):
    out = []
    while isinstance(w, tuple) and w[0] & ~1 == 6 and len(out) < 6:
        w = mem.get(w[1])
        out.append(f(w))
    return ' -> '.join(out)


def states(rec):
    """the pre-state (after the harness) of each step, as full dicts"""
    cur = {k: dict(v) for k, v in rec['boot'].items()}
    out = []
    for st in rec['steps']:
        RU.apply(cur, st['pre'])
        out.append({k: dict(v) for k, v in cur.items() if k != 'mem'})
        out[-1]['mem'] = {a: cur['mem'].get(a) for a in st['post']['mem']}
        v = st['cell'][1]
        out[-1]['ops'] = '  '.join('A%d %s%s' % (n, f(cur['an'].get(n)),
                                               (' -> ' + chain(cur['mem'], cur['an'].get(n)))
                                               if chain(cur['mem'], cur['an'].get(n)) else '')
                                   for n in sorted({v >> 16 & 255, v >> 8 & 255, v & 255}) if n < 32)
        out[-1]['r11'] = f(cur['r'].get(0x11))
        RU.apply(cur, st['post'])
    return out


def main(argv):
    rec = RU.load()
    full = states(rec)
    if argv[1:2] == ['--paths']:
        g = collections.defaultdict(collections.Counter)
        for st in rec['steps']:
            g[st['name']][st['path']] += 1
        for name, c in sorted(g.items(), key=lambda x: -sum(x[1].values())):
            print('%-28s %4d  %d paths  entry %s' % (name, sum(c.values()), len(c),
                                                    ' '.join(sorted({'%04x' % p[0] for p in c if p}))))
        return 0
    if argv[1:2] == ['--trace']:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
        import mekbn
        import pu_store
        img = pu_store.stores().kl1_wcs
        k = int(argv[2])
        idx = [i for i, st in enumerate(rec['steps']) if st['k'] == k]
        show(rec, idx[0], full)
        for u in rec['steps'][idx[0]]['path']:
            print('   ' + mekbn.fmt(u, img[u]))
        return 0
    if argv[1:2] == ['--group']:
        # one or two examples of each (entry, words, written-keys shape)
        n = int(argv[3]) if len(argv) > 3 else 2
        groups = collections.OrderedDict()
        for i, st in enumerate(rec['steps']):
            if st['name'].split('[')[0] not in argv[2].split(','):
                continue
            shape = tuple((p, k if p != 'mem' else '.') for p in ('r', 'an', 'mem')
                          for k in sorted(st['post'][p], key=str))
            sig = (st['name'], st['words'], st['path'][:1], shape)
            groups.setdefault(sig, []).append(i)
        for sig, idx in groups.items():
            print('### %d x' % len(idx))
            for i in idx[:n]:
                show(rec, i, full, w=False)
        return 0
    if argv[1:2] == ['--kind']:
        n = int(argv[3]) if len(argv) > 3 else 3
        idx = [i for i, st in enumerate(rec['steps']) if st['name'] == argv[2]][:n]
    else:
        k1 = int(argv[1])
        k2 = int(argv[2]) if len(argv) > 2 else k1
        idx = [i for i, st in enumerate(rec['steps']) if k1 <= st['k'] <= k2]
    for i in idx:
        show(rec, i, full)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
