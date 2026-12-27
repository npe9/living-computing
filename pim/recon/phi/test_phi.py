#!/usr/bin/env python3
"""test_phi.py (OURS): the reconstructed PHI on PIMOS (ref/native).  About
50 s; needs the checkpoint of MULTICORE.md.

    python3 recon/phi/test_phi.py [--inject NAME] [--quick]

Checks:
  hctp hcts hanako sg pq   TR-716 4.2-4.4 (pp. 5-7): the transformed queries
             as printed, rule for rule (variables renamed; the order of the
             rules not compared)
  mayumi     TM-255 Fig. 4 (p. 8): the four rules PHI/K2 printed
  scc        TM-255 Fig. 6: the components d, e, {a,b,c}, goal, each after
             those it uses
  answers    every example query, plain and transformed: the answers a small
             evaluator written apart in Python gives
  counts     TM-255 p. 8: over k = 3 generations the closure has
             (k-1)2^(k+1)+2 = 34 tuples, the selected one 2^(k+1)-2 = 14
  shape      TR-716 Fig. 2 (p. 8) on 512 tuples, 4 PEs, in reductions for
             the response time: the orders the text states
  one        the same rows on 1 PE: the same answers and tuple counts
--quick: 1 PE, no experiment.

Injections (a private copy of phi.kl1, --quick unless said), OBSERVED
2026-12-27:
  connect   sg
  stable    hanako (on this data the answers stay the same)
  twice     answers (the query `loop`, OURS, is there for it)
  delta     answers
  order     scc, answers
  dup       the session does not end
"""
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import pimos_run            # noqa: E402

# as printed; r(P,Ad) is written P*Ad; the sg example's X, A, Y, B kept
PRINTED = {
    'hctp': 'p(X,Y):-p1(X,Y). p(X,Y):-p(X,Z),p2(Z,Y).',
    'hcts': 'commonAncestor(A,taro,jiro):-ancestor(A,taro),ancestor(A,jiro). '
            'ancestor(A,taro):-parent(A,taro). ancestor(A,taro):-parent(A,C),ancestor(C,taro). '
            'ancestor(A,jiro):-parent(A,jiro). ancestor(A,jiro):-parent(A,C),ancestor(C,jiro).',
    # the text: hanako goes into commonAncestor and not into ancestor
    'hanako': 'commonAncestor(hanako,taro,jiro):-ancestor(hanako,taro),ancestor(hanako,jiro). '
              'ancestor(A,taro):-parent(A,taro). ancestor(A,taro):-parent(A,C),ancestor(C,taro). '
              'ancestor(A,jiro):-parent(A,jiro). ancestor(A,jiro):-parent(A,C),ancestor(C,jiro).',
    'sg': 'sg*bf(c). sg*bf(B):-sg*fb(Y),p(Y,B). sg*fb(A):-sg*bf(X),p(X,A). sg(X,X):-sg*bf(X). sg(X,X):-sg*fb(X). '
          'sg(X,Y):-sg*bf(X),p(X,A),p(Y,B),sg(B,A). sg(X,Y):-sg*fb(Y),p(X,A),p(Y,B),sg(B,A).',
    'pq': 'p*bf(c). p(X,Y):-p*bf(X),a(X,Y). p(X,Y):-p*bf(X),a(X,A),p(A,B),q(B,Y). p*bf(A):-p*bf(X),a(X,A). '
          'q*bf(B):-p*bf(X),a(X,A),p(A,B). q(X,Y):-q*bf(X),b(X,Y). q(X,Y):-q*bf(X),p(X,A),c(A,B),q(B,Y). '
          'p*bf(X):-q*bf(X). q*bf(B):-q*bf(X),p(X,A),c(A,B).',
    'mayumi': 'ancestor(X,mayumi):-mother(X,Z),ancestor(Z,mayumi). ancestor(X,mayumi):-father(X,Z),ancestor(Z,mayumi). '
              'ancestor(X,mayumi):-mother(X,mayumi). ancestor(X,mayumi):-father(X,mayumi).',
}
STRAT = {'hctp': 'p', 'hcts': 's', 'hanako': 's', 'sg': 'r', 'pq': 'r', 'mayumi': 'p,s'}
EDB = {'hctp': 'small', 'hcts': 'tree', 'hanako': 'tree', 'sg': 'gen', 'pq': 'small', 'mayumi': 'kin', 'loop': 'gen', 'scc': 'small'}
INJECT = {
    'connect': ('next1(n, A, _, _, B, Bv, Pre, N) :- true | next(B, Bv, [A|Pre], N).',
                'next1(n, A, Ad, Bs, B, _, Pre, N) :- true | rev(Pre, B, Rest), N = {A,Ad,Bs,Rest}.'),
    'stable': ('kept([_|Xs], [_|Hs], [_|As], R) :- true | R = [free|R1],',
               'kept([_|Xs], [_|Hs], [A|As], R) :- true | R = [A|R1],'),
    'twice': ("binds1(_, _, _, _, _, _, R) :- true | R = fail.", "binds1(_, N, K, A, T, E, R) :- true | binds(A, T, [{N,K}|E], R)."),
    'delta': ('news(X, Ts), R = [{A,Ts}|R1], rev(Pre, R2, R1), inputs1(B, Db, R2).',
              'news(X, Ts), R = [{A,Ts}|R1], rev(Pre, R2, R1), inputs1(B, [], R2).'),
    'order': ('app(Cs1, [{Cc,K,Rc}|Cs2], Cs).', 'app([{Cc,K,Rc}|Cs1], Cs2, Cs).'),
    'dup': ('union2(y, _, Ts, B, B1, S, V, R1, New, K, K1) :- true | B1 = B, union(Ts, {S,V}, R1, New, K, K1).',
            'union2(y, T, Ts, B, B1, S, V, R1, New, K, K1) :- true | B1 = B, New = [T|New1], union(Ts, {[T|S],V}, R1, New1, K, K1).'),
}


# ---- Datalog in Python, knowing nothing of phi.kl1 (naive, tuple at a time)
def solve(goal, rules, edb):
    db = {p: set(map(tuple, ts)) for p, ts in edb.items()}
    while True:
        new = 0
        for (hp, ha), body in rules:
            envs = [{}]
            for p, a in body:
                envs = [e2 for e in envs for t in db.get(p, ()) for e2 in [match(a, t, e)] if e2 is not None]
            for e in envs:
                if any(isinstance(x, int) and x < 0 and x not in e for x in ha):
                    raise ValueError('a head variable not bound')
                t = tuple(e.get(x, x) for x in ha)
                if t not in db.setdefault(hp, set()):
                    db[hp].add(t)
                    new += 1
        if not new:
            return {t for t in db.get(goal[0], ()) if match(goal[1], t, {}) is not None}


def match(args, t, env):
    env = dict(env)
    for a, v in zip(args, t):
        if isinstance(a, int) and a < 0:            # a variable
            if env.setdefault(a, v) != v:
                return None
        elif a != v:
            return None
    return env


# ---- reading terms: KL1's {f,[..]} printed as f([..]) or {r(p,[b]),[..]}
def term(s):
    toks = re.findall(r'[\w]+|[\[\]{}(),-]', s)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else ''

    def eat():
        pos[0] += 1
        return toks[pos[0] - 1]

    def one():
        x = eat()
        if x in '[{':
            end = {'[': ']', '{': '}'}[x]
            out = []
            while peek() != end:
                out.append(one())
                if peek() == ',':
                    eat()
            eat()
            return out if x == '[' else tuple(out)
        if peek() == '(':
            eat()
            out = [x]
            while peek() != ')':
                out.append(one())
                if peek() == ',':
                    eat()
            eat()
            return tuple(out)
        return int(x) if x.isdigit() else x
    return one()


def atom(x):
    p, args = x
    if isinstance(p, tuple):                        # ('r', p, [ad])
        p = '%s*%s' % (p[1], ''.join(p[2]))
    return p, tuple(-1 - a[1] if isinstance(a, tuple) else a for a in args)


def rules_of(x):
    return [(atom(h), tuple(atom(b) for b in body)) for h, body in x]


def printed(text):
    out = []
    for c in filter(None, (c.strip() for c in text.split('. '))):
        ats = [(p, tuple(-1 - ord(a) if a.isupper() and len(a) == 1 else a for a in args.split(',')))
               for p, args in re.findall(r'([\w*]+)\(([^)]*)\)', c)]
        out.append((ats[0], tuple(ats[1:])))
    return out


def canon(rule):
    """variables numbered in the order they come"""
    n = {}
    (hp, ha), body = rule
    return tuple((p, tuple(n.setdefault(a, len(n)) if isinstance(a, int) and a < 0 else a for a in args))
                 for p, args in ((hp, ha),) + tuple(body))


def main(argv):
    bad, ran = [], []

    def ok(name, cond, why=''):
        ran.append(name)
        if not cond:
            bad.append(name)
        print('%s %s %s' % ('ok  ' if cond else 'FAIL', name, '' if cond else str(why)[:500]), flush=True)
    quick = '--quick' in argv
    src = os.path.join(HERE, 'phi.kl1')
    tmp = tempfile.TemporaryDirectory()
    if '--inject' in argv:
        a, b = INJECT[argv[argv.index('--inject') + 1]]
        with open(src) as f:
            s = f.read()
        assert s.count(a) == 1, a
        src = os.path.join(tmp.name, 'phi.kl1')
        with open(src, 'w') as f:
            f.write(s.replace(a, b))
    files = [src, os.path.join(HERE, 'phi_ex.kl1')]
    goals = ['phi_ex:q(%s,G,I), out:term("g_%s",{G,I}).' % (q, q) for q in EDB]
    goals += ['phi_ex:edb(%s,E), out:term("e_%s",E).' % (e, e) for e in ('kin', 'tree', 'gen', 'small')]
    goals += ['phi_ex:q(%s,G,I), phi:rewrite(G,I,[%s],_,R), out:term("w_%s",R).' % (q, s, q) for q, s in STRAT.items()]
    goals += ['phi_ex:q(scc,G,I), phi:comps(G,I,C), out:term("scc",C).']
    # sg(X,X) has no safe order without its restrictor: the engine refuses it
    runs = {(q, s) for q in EDB for s in ('', 'p', 's', 'r', 'p,s', 'p,r') if q != 'sg' or 'r' in s}
    goals += ['phi_ex:q(%s,G,I), phi_ex:edb(%s,E), phi:query(G,I,E,[%s],Z), Z={_,_,A,S}, out:term("a_%s_%s",{A,S}).' % (
        q, EDB[q], s, q, s.replace(',', '')) for q, s in sorted(runs)]
    kinds = ('d', 'l', 'nl')
    ss = ('', 'p', 's', 'p,s', 'r', 'p,r')
    ev = ['phi:evaluate(%s,[%s],512,R), out:term("v_%s_%s",R).' % (k, s, k, s.replace(',', '')) for k in kinds for s in ss]

    def go(what, n):
        try:
            return pimos_run.session(files, what, n, timeout=100)
        except Exception as e:
            return dict(error=(re.findall(r'(?:Failure>|Goal>|Exception|stop:|!ERROR!).*', str(e)) or [str(e)[-300:]])[:3], files={}, err='')
    with ThreadPoolExecutor(1) as ex:
        one = ex.submit(go, goals, 1).result()
    if 'error' in one:
        ok('session', False, one['error'])
        print('test_phi: FAIL (session)')
        return 1
    f = one['files']
    for q, text in PRINTED.items():
        got = sorted(map(canon, rules_of(term(f['w_' + q]))), key=repr)
        want = sorted(map(canon, printed(text)), key=repr)
        if q == 'sg':                               # a fact with variables: no safe order to compare
            got, want = set(got), set(want)
        ok(q, got == want, 'got %s\n      want %s' % (got, want))
    cs = [sorted(c[0]) for c in term(f['scc'])]
    pos = {p: i for i, c in enumerate(cs) for p in c}
    ok('scc', sorted(cs) == [['a', 'b', 'c'], ['d'], ['e'], ['goal']] and pos['d'] < pos['a'] and cs[-1] == ['goal'], cs)
    edb = {e: {p: [tuple(t) for t in ts] for p, ts in term(f['e_' + e])} for e in ('kin', 'tree', 'gen', 'small')}
    wrong = []
    for q, s in sorted(runs):
        g, idb = term(f['g_' + q])
        g, idb = atom(g), rules_of(idb)
        ans = term(f.get('a_%s_%s' % (q, s.replace(',', '')), '{[],none}'))
        if q == 'sg':
            idb = printed(PRINTED['sg'])
        want = solve(g, idb, edb[EDB[q]])
        if {tuple(t) for t in ans[0]} != want or len(ans[0]) != len(want) or not want:
            wrong.append((q, s, ans[0], sorted(want, key=repr)))
    ok('answers', not wrong, wrong[:2])
    kept = {s: term(f['a_mayumi_' + s])[1][2] for s in ('p', 'ps')}
    ok('counts', kept == {'p': 34, 'ps': 14}, kept)
    if not quick:
        r = {n: go(ev, n) for n in (4, 1)}
        for n in r:
            if 'error' in r[n]:
                ok('experiment on %d' % n, False, r[n]['error'])
                print('test_phi: FAIL (experiment)')
                return 1
        red = [int(x) for x in re.findall(r'PE threads, (\d+) reductions', r[4]['err'])[-1 - len(ev):-1]]
        cost = dict(zip([(k, s.replace(',', '')) for k in kinds for s in ss], red))
        near = lambda a, b: max(a, b) < 1.5 * min(a, b)     # noqa: E731
        ok('shape: P, S, PS do not help d and nl', all(near(cost[k, ''], cost[k, s]) for k in ('d', 'nl')
                                                      for s in ('p', 's', 'ps')), cost)
        ok('shape: P does not help l', near(cost['l', ''], cost['l', 'p']), cost)
        ok('shape: S helps l, PS more', cost['l', 'ps'] < cost['l', 's'] < cost['l', ''] / 2, cost)
        ok('shape: R helps all three, PR more', all(cost[k, 'pr'] < cost[k, 'r'] < cost[k, ''] / 1.5 for k in kinds), cost)
        ok('shape: PR on l little above PS', cost['l', 'ps'] < cost['l', 'pr'] < 2 * cost['l', 'ps'], cost)
        v = {n: {k: x for k, x in r[n]['files'].items() if k.startswith('v_')} for n in r}
        it = {k: term(v[4]['v_%s_pr' % k])[1][0] for k in ('d', 'nl')}
        ok('shape: nl-PR takes fewer rounds than d-PR', it['nl'] < it['d'], it)
        ok('one: 1 PE and 4 the same', v[1] == v[4] and len(v[4]) == len(ev), v)
        for k in kinds:
            print('      %-2s ' % k + ' '.join('%s %d' % (s.replace(',', '').upper() or 'N', cost[k, s.replace(',', '')])
                                               for s in ss))
    print('test_phi: %s (%d checks%s)' % ('FAIL' if bad else 'PASS', len(ran),
                                          ', failed: ' + ', '.join(bad) if bad else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
