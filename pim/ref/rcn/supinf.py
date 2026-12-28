#!/usr/bin/env python3
"""The parallel SUP-INF solver (RCN-supinf), rebuilt from TM-882 (OURS
runner; the KL1 program is supinf/*.kl1, its page readme/supinf.md).

    python3 ref/rcn/supinf.py EXAMPLE [PEs] [off|on]     on PDSS
    python3 ref/rcn/supinf.py --pimos SNAP EXAMPLE ...   on PIMOS

fourier_motzkin() is the independent oracle (DERIVED): the exact bounds of
each variable by eliminating the others over fractions.  It shares nothing
with the KL1 program.
"""
import hashlib
import os
import re
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl1host                                                  # noqa: E402

MODULES = ('s_util', 'formula_proc', 'put_in_dic', 'assign_value', 'supinf',
           'supgo')


def files(host):
    out = []
    for n in ('host_' + host,) + MODULES:
        with open(os.path.join(HERE, 'supinf', n + '.kl1'),
                  encoding='ascii') as f:
            out.append((n, f.read()))
    return out


def digest(host):
    return hashlib.sha256(''.join(t for _, t in files(host)).encode()).hexdigest()


def bounds(text):
    """(result, {var: (lower, upper)}) of a result file; None = infinite."""
    text = ''.join(text.split())
    num = r'(-?[0-9.]+(?:[eE][-+]?[0-9]+)?|infinite|minus_infinite)'
    got = {}
    for v, up, lo in re.findall(r"\[([a-z][a-z0-9_]*),[^,\[\]]*,%s,%s,\[" % (num, num), text):
        got[v] = tuple(None if 'inf' in x else float(x) for x in (lo, up))
    return re.search(r'Result:(\w+?)Dic:', text).group(1), got


def linear(e):
    """'2.0*x-y+3' -> ({var: Fraction}, constant); enough for the tests"""
    co, c = {}, Fraction(0)
    for sign, num, var in re.findall(
            r'([+-]?)\s*(?:([0-9.]+)(?:\s*\*\s*)?)?([a-z]\w*)?', e.replace(' ', '')):
        if not num and not var:
            continue
        k = Fraction(num or 1) * (-1 if sign == '-' else 1)
        if var:
            co[var] = co.get(var, Fraction(0)) + k
        else:
            c += k
    return co, c


def rows(exps):
    """each inequality as (coefficients, b): sum a*x =< b"""
    out = []
    for e in exps:
        a, op, b = re.match(r'(.*?)(=<|>=|<|>|=)(.*)', e.replace(' ', '')).groups()
        (ca, ka), (cb, kb) = linear(a), linear(b)
        d = {v: ca.get(v, 0) - cb.get(v, 0) for v in {**ca, **cb}}
        for s in ((1,), (-1,), (1, -1))[('>' in op) + 2 * (op == '=')]:
            out.append(({v: s * k for v, k in d.items() if k}, s * (kb - ka)))
    return out


def eliminate(rs, x):
    keep = [r for r in rs if x not in r[0]]
    up = [r for r in rs if r[0].get(x, 0) > 0]
    lo = [r for r in rs if r[0].get(x, 0) < 0]
    for a, b in up:
        for c, d in lo:
            p, q = -c[x], a[x]
            e = {v: p * a.get(v, 0) + q * c.get(v, 0) for v in {**a, **c}}
            keep.append(({v: k for v, k in e.items() if k}, p * b + q * d))
    seen = {}
    for a, b in keep:             # the tighter of two parallel rows
        m = max([abs(k) for k in a.values()] or [Fraction(1)])
        key = tuple(sorted((v, k / m) for v, k in a.items()))
        seen[key] = min(b / m, seen.get(key, b / m))
    return [(dict(k), b) for k, b in seen.items()]


def fourier_motzkin(exps, variables):
    """(feasible, {var: (lower, upper)}), exact"""
    rs = rows(exps)
    names = sorted({v for a, _ in rs for v in a} | set(variables))
    ok, out = True, {}
    for x in variables:
        r = rs
        for y in names:
            if y != x:
                r = eliminate(r, y)
        ups = [b / a[x] for a, b in r if a.get(x, 0) > 0]
        los = [b / a[x] for a, b in r if a.get(x, 0) < 0]
        ok = ok and all(a or b >= 0 for a, b in r)
        out[x] = (max(los) if los else None, min(ups) if ups else None)
        ok = ok and (None in out[x] or out[x][0] <= out[x][1])
    return ok, out


def examples():
    """{number: (inequalities, variables)} read from supgo.kl1"""
    with open(os.path.join(HERE, 'supinf', 'supgo.kl1')) as f:
        t = f.read()
    return {int(n): ([x.strip() for x in e.split(',')], v.split(','))
            for n, e, v in re.findall(
                r'^example\((\d+),Exps,Vars\) :- true \|\s*Exps=\[(.*?)\],'
                r'\s*Vars=\[(.*?)\]', t, re.M | re.S)}


def main(argv):
    snap = None
    if argv[:1] == ['--pimos']:
        snap, argv = argv[1], argv[2:]
    n = argv[0] if argv else '21'
    pes = argv[1] if len(argv) > 1 else '8'
    sw = argv[2] if len(argv) > 2 else 'off'
    goal = 'supgo:supgo(%s,%s,result_file,%s)' % (n, pes, sw)
    if snap:
        r = kl1host.pimos(snap, files('pimos'), [goal])
    else:
        r = kl1host.pdss(files('pdss'), [goal])
    if 'result_file' not in r.files:
        print(r.window)
        return 1
    print(r.files['result_file'].strip())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
