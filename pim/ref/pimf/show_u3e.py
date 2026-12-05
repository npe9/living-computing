#!/usr/bin/env python3
"""Show what ref/pu's held words did at u3e boundaries (from the record,
record_u3e.py): the instruction, its operands, the registers and cells
it read (the pre-state's values of those it wrote) and wrote.

    python3 ref/pimf/show_u3e.py K [K2]          steps K..K2 (u3e's k)
    python3 ref/pimf/show_u3e.py --kind NAME [N] the first N steps of a kind
    python3 ref/pimf/show_u3e.py --paths         kinds by distinct microword paths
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


def show(rec, idx, full):
    st = rec['steps'][idx]
    s = full[idx]
    t, v = st['cell']
    print('== k %d  pc %x  %s  op %02x x %d y %d z %d  (%d words, entry %04x)'
          % (st['k'], st['pc'], st['name'], v >> 24 & 255, v >> 16 & 255, v >> 8 & 255, v & 255,
             st['words'], st['path'][0] if st['path'] else -1))
    for part in ('r', 'an', 'w', 'mem', 'sreg'):
        for key, val in sorted(st['post'][part].items()):
            old = s[part].get(key)
            kk = ('%x' % key) if isinstance(key, int) else key
            print('   %-4s %-9s %s -> %s' % (part, kk, f(old), f(val)))


def states(rec):
    """the pre-state (after the harness) of each step, as full dicts"""
    cur = {k: dict(v) for k, v in rec['boot'].items()}
    out = []
    for st in rec['steps']:
        RU.apply(cur, st['pre'])
        out.append({k: dict(v) for k, v in cur.items() if k != 'mem'})
        out[-1]['mem'] = {a: cur['mem'].get(a) for a in st['post']['mem']}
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
