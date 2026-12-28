#!/usr/bin/env python3
"""test_twr.py (OURS): the reconstructed Time Warp router on PIMOS
(ref/native).  About 45 s; needs the checkpoint of MULTICORE.md.

    python3 recon/timewarp_router/test_twr.py [--inject NAME] [--quick]

Checks:
  fig2     the chain of TR-805 Fig. 2 (p. 4): wires in tiles A, F, D
  fig8     TR-830 Fig. 8 (case A): S(10,100) gives TM and TR(10,100); then
           S(10,50) their antimessages, TM and TR(10,50)
  fig9     Fig. 9 (case B): TR(10,100) goes on; TR(5,200) takes it back
  fig10    Fig. 10, left: other sub-rectangle, nothing taken back
  small (tw, seq), data1 (win(16), seq): on 1, 2 and 4 PEs: every net checked against a
           cell-by-cell Dijkstra search (twr_data.check), and
  same     the routes the same, wire for wire, in every run
  spec     more than one PE: work was rolled back (else nothing was tested)
--quick: 4 PEs, no data1.

Injections (a private copy of twr.kl1).  OBSERVED 2026-12-27 (--quick, 9
checks):
  norollback  fig8 fig9, small tw, small seq, same: small seq, spec
  nocut       fig9 only: on the small data the net's own search is undone
              with it, so the routes stay right
  circuit     small tw, small seq, same: small seq (the end seen too early)
  overest     the session never ends (f falls along a path, so a message
              can be earlier than its cause)
  noanti      fig8 fig9, small tw, small seq
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import pimos_run            # noqa: E402
import twr_data             # noqa: E402

INJECT = {
    # the localized check says "nothing changed" to every later event
    'norollback': ('dep(Ch, E, F), sweep1(F,', 'sweep1(n,'),
    # a wire does not disturb the searches that crossed its rectangle
    'nocut': ("wire(_,Sg), _, _, Ch, C1) :- true | Ch = [seg(Sg)|C1].",
              "wire(_,_), _, _, Ch, C1) :- true | Ch = C1."),
    # the end circuit joined as one stretch, the author's first version
    'circuit': ('pe(In, Q1, [{A,B}|H], Os, Outs, Me, P, Se, Tm, St).',
                '(H = [{L,R}|_] -> B = L, H1 = [{A,R}]; H = [] -> H1 = [{A,B}]),\n'
                '    pe(In, Q1, H1, Os, Outs, Me, P, Se, Tm, St).'),
    # h twice too large: not an under-estimate, so not A*
    'overest': ('bends(L, TL, Jl, Jh, B, W, Pen, Q), add(D, Q, H).',
                'bends(L, TL, Jl, Jh, B, W, Pen, Q), add(D, Q, H0), add(H0, D, H).'),
    # antimessages not sent for a rolled-back event
    'noanti': ('effect(del, Res, M, Net, Ch1, Ch), app(Sent, O2, O)',
               'effect(del, Res, M, Net, Ch1, Ch), O = O2'),
}
# data1 all at once (tw) is measured in README.md, not here: on a busy host
# the speculation can run away
MODES = {'small': ('tw', 'seq'), 'data1': ('win(16)', 'seq')}
FIG2 = [('h', 6, 10, 9, 9), ('v', 6, 6, 2, 9), ('h', 6, 10, 2, 2)]
CASES = {
    'fig8': [['tm 10 100', 'tr 10 100'], ['anti 10 100', 'anti_tm 10 100', 'tm 10 50', 'tr 10 50']],
    'fig9': [[], [], ['tr 10 100 8'], ['anti 10 100 8', 'tr 5 200 7']],
    'fig10': [[], ['tr 1 1 6'], [], [], ['tr 10 100 8'], ['tr 5 200 7']],
}


def trace(text, places):
    out = []
    for part in text.strip()[1:-1].split('],['):
        ms = sorted({' '.join(m.split(',')[:4 if places else 3])
                     for m in part.replace('[', '').replace(']', '').replace('m(', '').split('),')
                     for m in [m.strip(')')] if m})
        out.append(ms)
    return out


def main(argv):
    src = os.path.join(HERE, 'twr.kl1')
    bad, ran = [], []

    def ok(name, cond, why=''):
        ran.append(name)
        if not cond:
            bad.append(name)
        print('%s %s %s' % ('ok  ' if cond else 'FAIL', name, '' if cond else str(why)[:300]), flush=True)
    tmp = None
    if '--inject' in argv:
        a, b = INJECT[argv[argv.index('--inject') + 1]]
        with open(src) as f:
            s = f.read()
        assert s.count(a) == 1, a
        tmp = tempfile.TemporaryDirectory()
        src = os.path.join(tmp.name, 'twr.kl1')
        with open(src, 'w') as f:
            f.write(s.replace(a, b))
    quick = '--quick' in argv
    probs = ['small'] if quick else ['small', 'data1']
    figs = ['twr:case_a(R), out:term("fig8",R).', 'twr:case_b(R), out:term("fig9",R).',
            'twr:case_l(R), out:term("fig10",R).',
            'twr_fig2:prob(P), twr:route(P,2,tw,R), out:open("fig2",S), twr:show(R,S,[]).']

    def one(n):
        goals = ['twr_%s:prob(P), twr:route(P,%d,%s,R), out:open("%s_%s",S), twr:show(R,S,[]), Q=0.' % (
            p, n, m, p, m[:3]) for p in probs for m in MODES[p]]
        files = [src] + [os.path.join(HERE, 'twr_%s.kl1' % p) for p in probs + ['fig2']]
        try:
            return pimos_run.session(files, (figs if n > 1 else []) + goals, n, timeout=40 if quick else 170)['files']
        except Exception as e:                       # a stop or a time-out is a failed run
            return dict(error=str(e)[-400:])
    # 1 and 2 PEs beside each other (3 threads), then 4 PEs alone
    runs = {}
    with ThreadPoolExecutor(2) as ex:
        for n, r in zip([1, 2], ex.map(one, [] if quick else [1, 2])):
            runs[n] = r
    runs[4] = one(4)
    for n, r in runs.items():
        if 'error' in r:
            ok('session on %d' % n, False, r['error'][-160:])
    if bad:
        print('test_twr: FAIL (%s)' % ', '.join(bad))
        return 1
    f = runs[4]
    ok('fig2', [w[:1] + w[2:] for w in (twr_data.parse(f.get('fig2', ''))[0].get(1) or (0, []))[1]] == FIG2,
       f.get('fig2', f))
    for c, want in CASES.items():
        got = trace(f.get(c, ''), c != 'fig8')
        ok(c, got == want, got)
    for p in probs:
        prob = twr_data.prob(p)
        first = None
        rolled = 0
        for n, r in runs.items():
            for m in MODES[p]:
                k = '%s %s on %d' % (p, m, n)
                res, st = twr_data.parse(r.get('%s_%s' % (p, m[:3]), ''))
                why = twr_data.check(prob, res) if res else [r.get('error', 'no answer')]
                ok(k, not why, why[:3])
                first = first or res
                ok('same: ' + k, res and res == first, 'other routes')
                rolled += n > 1 and sum(x['rolled'] for x in st.values())
                if st:
                    print('     ', ' '.join('%s %d' % (q, sum(x[q] for x in st.values()))
                                            for q in ('search', 'anti', 'rolled', 'sent')),
                          'unrouted %d' % sum(v is None for v in res.values()))
        ok('spec: %s' % p, rolled > 0)
    print('test_twr: %s (%d checks%s)' % ('FAIL' if bad else 'PASS', len(ran),
                                          ', failed: ' + ', '.join(bad) if bad else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
