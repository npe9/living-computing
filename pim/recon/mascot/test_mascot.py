#!/usr/bin/env python3
"""test_mascot.py (OURS): the reconstructed MASCOT on PIMOS (ref/native).
About 90 s; needs the checkpoint of MULTICORE.md.

    python3 recon/mascot/test_mascot.py [--inject NAME] [--quick]
    python3 recon/mascot/test_mascot.py --write      mascot_fig4.kl1 from FIG4

Checks:
  fig2       TR-728 Fig. 2 (p. 11): from the printed Step 0, Step 1's marks
             and the Result, exactly
  fig3       Fig. 3 (p. 12): the three clusters, each one's core, fourth core
             sequence and attachments in order, 2 and 3 combined first
             (gap 2 1 1); with ICOT's default 4 1 0, the same but for BLV
  tri        the 3-way DP: Fig. 2's upper triple as printed
  held       ICOT's own 3-way DP (IFS 55, on a grid of processes over 4 PEs)
             run on Fig. 2's two triples: the upper as printed, and the same
             least costs as `tri`
  run        the whole system on Fig. 4's 16 sequences: residues kept, every
             score the one a scorer written apart in Python gives, no
             cluster worse than the printed one, the conserved residues
  refine     annealing: the printed cluster 1 does not change (p. 9: it did
             not in an hour); the printed cluster 3 with two gaps a row misplaced
             gets back at least half of what that cost; scores right
  one        cluster analysis on 1 PE and on 4 the same
--quick: fig2, fig3, tri only.

Injections (a private copy of mascot.kl1), OBSERVED:
2026-12-27 (--quick, 8 checks; drop: all):
  ways     fig2 (only the ways iii and iv tried)
  fence    fig2
  rule2    fig3: cores and order, fig3: BLV the fourth
  inner    fig3: cores and order, members, BLV; default gap
  open3    tri: Fig. 2 upper, tri: scores
  drop     run: residues kept
"""
import itertools
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import pimos_run            # noqa: E402

# TR-728 Fig. 4, p. 13, both halves, read on the page image: name, cluster
FIG4 = [x.split() for x in """
HIV-2 1 AHKGIGG--NQEVDH-L-VSQGI-RQVLF-L-----EK-IE-PAQEEHEKYHS---NVKELSHK------F---GIPNLVARQ---IVNSCAQCQQ---------KG-EA-I-HGQVNAELGT-WQ---MDCTH-LEG
SIVmad 1 AHKGIGG--NQEIDH-L-VSQGI-RQVLF-L-----EK-IE-PAQEEHSKYHS---NIKELVFK------F---GLPRLVAKQ---IVDTCDKCHQ---------KG-EA-I-HGQVNSDLGT-WQ---MDCTH-LEG
SIVagm 1 AHKGIGG--NEEIDK-L-VSKGI-RRVLF-L-----EK-IE-EAQEKHERYHN---NWKNLADT------Y---GLPQIVAKE---IVAMCPKCQI---------KG-EP-V-HGQVDASPGT-WQ---MDCTH-LEK
HIV-1 1 AHKGIGG--NEQVDK-L-VSAGI-RKILF-L-----DG-ID-KAQDEHEKYHS---NWRAMASD------F---NLPPVVAKE---IVASCDKCQL---------KG-EA-M-HGQVDCSPGI-WQ---LDCTH-LEG
EIAV 1 ENK-I----SQRGDKGF-GSTGV-----FWV-----EN-IQ-EAQDEHENWHT---SPKILARN------Y---KIPLTVAKQ---ITQECPHCTK---------QG-SG-P-AGCVMRSPNH-WQ---ADCTH-LDN
SRV-1 2 AHSGLPG-PIAHGNQ-K-A-D-LATK--T-VASNINTN-LE-SAQNAHTLHHL---NAQTLKLM------F---NIPREQARQ---IVRQCPICATYLPVPH-L--G-VN-P-RGLL--PNMI-WQ---MDVTH-YSE
MPMV 2 AHSGLPG-PIAQGNQ-R-A-D-LATK--I-VASNINTN-LE-SAQNAHTLHHL---NAQTLRLM------F---NIPREQARQ---IVKQCPICVTYLPVPH-L--G-VN-P-RGLF--PNMI-WQ---MDVTH-YSE
MMTV 2 GHTGLPG-PLAQGNA-Y-A-DSL-TR--I-L-----TA-LE-SAQESHALHHQ---NAAALRFQ------F---HITREQARE---IVKLCPNCPDWGHAPQ-L--G-VN-P-RGLK--PRVL-WQ---MDVTH-VSE
IAPH18 2 AHSGLPG-PMSLGND-L-A-D-KATK--L-VATALSTH-AQ-AAKEFHKRFHV---TAETLRRR------F---ALSRKEARE---IVTQCQNCCEFLPTPH-M--G-IN-P-RGIR--PLQM-WQ---MDVTH-IPS
HTLV-2 2 SHTNLPD-PISTFNE-Y-T-DSL-----I-LAP-L-VP-L--TPQGLHGLTHC---NQRAL-VS------F---GATPREAKS---LVQTCHTCQTINSQHH-MPRG-YI-R-RGLL--PNHI-WQ---GDVTH-Y-K
HTLV-1 2 SHTNLPD-PISRLNA-L-T-DAL-----L-I-----TPVLQLSPAELHSFTHC---GQTALTLQ----------GATTTEASN---ILRSCHACRGGNPQHQ-MPRG-HI-R-RGLL--PNHI-WQ---GDITH-FK-
AKV 3 GYWVFQGKPVMP-DQ-F-VFE-------L-L-----DS-L-------HRLTHLGYQKMKAL-LDRGESPYY---MLNRD--KTLQYVADSCTVCAQVNASKAKIGAG-VR-V-RGHR--PGSH-WE---IDFTE-VKP
RadMLV 3 GYWVFQGKPVMP-DQ-F-VFE-------L-L-----DS-L-------HRLTHLGYQKMKAL-LDRGESPYY---MLNRD--KTLQYVADSCTVCAQVNASKAKIGAG-VR-V-RGHR--PGTH-WE---IDFTE-VKP
M-MULV 3 KYWVYQGKPVMP-DQ-F-TFE-------L-L-----DF-L-------HQLTHLSFSKMKAL-LERSHSPYY---MLNRD--RTLKNITETCKACAQVNASKSAVKQG-TR-V-RGHR--PGTH-WE---IDFTE-IKP
BLV 3 SHSS-ASHPIASLNN-Y-VDQ-------L-L------P-LE-TPEQWHKLTH--CNS-RAL-SRWPNPR-----ISAWD-PRS---PATLCETCQKLNPT----GGGKMRTIQRG-W--APNHIWQ---ADITH-YK-
FoamyV 3 VSRP-EGVKIIP-PQ-S-DRQKI-----V-L-----QA---------HNLAHTG--REATL-LKIAN--LYWWPNMRKDVVKQL----GRCQQCLITNASNK--ASG-PI-L-RPDR--PQKP-FDKFFIDYIGPLPP
""".strip().split('\n')]
NAME = [x[0] for x in FIG4]
E76 = 'exper-apps/pimos/editalign.tar.Z'
E55 = 'exper-apps/pimos/aligndp.tar.Z'
E56 = 'exper-apps/pimos/alignsa.tar.Z'
# in this order: another one stopped PIMOS's compiler on 4 PEs ("heap full")
M76 = ['DayHoff', 'DP_2D_New', 'V_G_C_A_1', 'V_G_C_B_1', 'V_P_C_4_1', 'V_P_C_f_1', 'chk_outg', 'cp1',
       'dayhoff3', 'outgap_1', 'dp_aligned', 'energy', 'rechk_outg']
M55 = ['Dayhoff', 'P1_SUB', 'P1', 'P2_SUB', 'P2', 'makeGrid']
FIG2 = '{["LLQAIAHL-GK-PSY-INT","VLQAISLL-GK-PLH-INT","LLEAIVHL-GR-PKK-LNT","FL--L-KLAGRWPVKTIHT"],' \
       '[1,1,1,1,1,0,0,0,0,1,1,1,1,1,1,1,1,1,1]}'
FIG3 = [('core', {'AKV', 'RadMLV', 'M-MULV'}), ('core', {'HIV-2', 'SIVmad', 'SIVagm'}), ('core4', 'HIV-1'),
        ('core', {'SRV-1', 'MPMV', 'MMTV'}), ('core4', 'IAPH18'), ('attach', 'HTLV-2'), ('attach', 'HTLV-1')]
INNER = {'1': {'AKV', 'RadMLV', 'M-MULV', 'BLV', 'FoamyV'}, '2': {'HIV-2', 'SIVmad', 'SIVagm', 'HIV-1', 'EIAV'},
         '3': {'SRV-1', 'MPMV', 'MMTV', 'IAPH18', 'HTLV-2', 'HTLV-1'}}
T1 = ('LLQAIAHLGKPSYINT', 'VLQAISLLGKPLHINT', 'LLEAIVHLGRPKKLNT')
T2 = T1[1:] + ('FLLKLAGRWPVKTIHT',)
GGO = """:- module ggo.
:- public go/3.
:- with_macro pimos.
%% the held grid without its colour display (dp_color.kl1 main_2, inputLoop)
go(L, N, R) :- true | In0 = [(1,"a",1,"a",1,"a")|In], feed(L, In),
    makeGrid:makeGrid(2,2,1,N,N,N,In0,[_|Out],(4,1,0,8,0,0)), R = Out.
feed([], S) :- true | S = [].
feed([{A,B,C}|L], S) :- string(A,X,_), string(B,Y,_), string(C,Z,_) | S = [(X,A,Y,B,Z,C)|S1], feed(L, S1).
"""
INJECT = {
    'ways': ('bet(A, B, X), bet(X, C, Y)', 'bet(C, C, X), bet(X, C, Y)'),
    'fence': ('spill1(0, N, S, T, [#"A"]), str_of([#"A"|T], F)', 'spill1(0, N, S, T, []), str_of(T, F)'),
    'rule2': ("how(3, Z, X, P, Q, R, H, H1) :- Z > 0 |", "how(99, Z, X, P, Q, R, H, H1) :- Z > 0 |"),
    'inner': ('two(F, F, Z) :- true | Z = F.', 'two(F, F, Z) :- F < 0 | Z = F.'),
    'open3': ('gap(St, Sh, W, 0, {U,V,_}, R) :- (St >> Sh) /\\ 3 =\\= W, X := U + V | R = X.',
              'gap(St, Sh, W, 0, {_,V,_}, R) :- (St >> Sh) /\\ 3 =\\= W | R = V.'),
    'drop': ('app(A, B, As1), app(Ids, [X], Ids1)', 'app(B, A, As1), app(Ids, [X], Ids1)'),
}


def table(src):
    t = []
    for ln in open(src, encoding='latin-1'):
        m = re.match(r'[\s{]*\{([-x\d, ]+)\}.*%[A-Z]', ln)
        if m:
            t.append([None if x == 'x' else int(x) for x in re.findall(r'x|-?\d+', m.group(1))])
    assert len(t) == 26
    return t


def pairs_score(rows, gap, t):
    """the sum of all pairs' scores: Dayhoff, U to open and V a residue, S
    an outer residue"""
    u, v, s = gap
    tot = 0
    for x, y in itertools.combinations(rows, 2):
        p = [(a, b) for a, b in zip(x, y) if a + b != '--']
        fst = [min(k for k, c in enumerate(p) if c[i] != '-') for i in (0, 1)]
        lst = [max(k for k, c in enumerate(p) if c[i] != '-') for i in (0, 1)]
        st = 0
        for k, (a, b) in enumerate(p):
            if '-' not in (a, b):
                i, j = sorted((ord(a) - 65, ord(b) - 65))
                tot += t[j][i]
                st = 0
            elif k < max(fst) or k > min(lst):
                tot += s
            else:
                w = 1 if b == '-' else 2
                tot += v + (u if st != w else 0)
                st = w
    return tot


def alignments(text):
    """[(ids, rows, energy before, after)] of a term's {[ids],[strings]}"""
    return [([int(i) for i in a.split(',')], re.findall(r'"([^"]*)"', b), c and int(c), d and int(d))
            for a, b, c, d in re.findall(r'\{\[([\d,]+)\],\[((?:"[^"]*",?)+)\]\}(?:,(-?\d+),(-?\d+))?', text)]


def history(text):
    out = []
    for k, a in re.findall(r'(core4|core|attach|combine)\(([-\d,]+)\)', text):
        a = [int(x) for x in a.split(',')]
        out.append((k, str(a[0]), {NAME[i] for i in a[1:4]} if k == 'core' else
                    str(a[1]) if k == 'combine' else NAME[a[1]]))
    return out


def main(argv):
    if argv == ['--write']:
        with open(os.path.join(HERE, 'mascot_fig4.kl1'), 'w') as f:
            f.write('%% mascot_fig4.kl1: the 16 retro-viral endonuclease portions printed in\n'
                    '%% TR-728 Fig. 4 (p. 13), read on the page image, the gaps taken out.\n'
                    '%% Written by test_mascot.py --write; do not edit.\n'
                    ':- module mascot_fig4.\n:- public seqs/1.\n:- with_macro pimos.\n'
                    'seqs(X) :- true | X = [\n %s].\n' % ',\n '.join(
                        '{"%s","%s"}' % (n, a.replace('-', '')) for n, _c, a in FIG4))
        return 0
    bad, ran = [], []

    def ok(name, cond, why=''):
        ran.append(name)
        if not cond:
            bad.append(name)
        print('%s %s %s' % ('ok  ' if cond else 'FAIL', name, '' if cond else str(why)[:400]), flush=True)
    quick = '--quick' in argv
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(HERE, 'mascot.kl1')
        if '--inject' in argv:
            a, b = INJECT[argv[argv.index('--inject') + 1]]
            with open(src) as f:
                s = f.read()
            assert s.count(a) == 1, a
            src = os.path.join(tmp, 'mascot.kl1')
            with open(src, 'w') as f:
                f.write(s.replace(a, b))
        files = pimos_run.held(E76, M76, tmp) + pimos_run.held(E56, ['exp1'], tmp) + [
            src, os.path.join(HERE, 'mascot_fig4.kl1')]
        grid = pimos_run.held(E55, M55, tmp)
        t = table(grid[0])

        def triple(x):
            return '{"%s","%s","%s"}' % x
        cl = 'mascot_fig4:seqs(Q), mascot:clusters(Q,{%s},H,_), out:term("%s",H).'
        hurt = {k: [(i, a) for i, (_n, c, a) in enumerate(FIG4) if c == k] for k in '13'}
        hurt['3'] = [(i, misplace(a, 11 * n)) for n, (i, a) in enumerate(hurt['3'])]
        goals = ['mascot:fig2(R), out:term("fig2",R).', cl % ('2,1,1', 'c211'), cl % ('4,1,0', 'c410')] + [
            'mascot:tri_goal(%s,{4,1,0},A,E), out:term("%s",{A,E}).' % (triple(x), n) for x, n in ((T1, 't1'), (T2, 't2'))]
        if not quick:
            goals += ['mascot_fig4:seqs(Q), mascot:run(Q,{2,1,1},{4,12},R), out:term("run",R).',
                      ] + ['mascot:refine([{%s,{[%s],[%s]}}],1,{2,1,1},{%s},R), out:term("ref%s",R).' % (
                          k, ','.join(str(i) for i, _a in v), ','.join('"%s"' % a for _i, a in v), n, k)
                          for (k, v), n in zip(hurt.items(), ('4,12', '30,40'))]
        try:
            f = pimos_run.session(files, goals, 4, timeout=100 if quick else 170)['files']
            one = {} if quick else pimos_run.session(files, [cl % ('2,1,1', 'c211')], 1)['files']
            held = {} if quick else pimos_run.session(grid + [write(tmp, 'ggo', GGO)], [
                'ggo:go([%s,%s],18,R), out:term("grid",R).' % (triple(tuple(x.lower() for x in T1)), triple(
                    tuple(x.lower() for x in T2)))], 4)['files']
        except pimos_run.RunError as e:
            ok('session', False, (re.findall(r'(?:Failure>|Goal>|Exception|stop:|!ERROR!).*', str(e)) or [str(e)[-300:]])[:3])
            print('test_mascot: FAIL (session)')
            return 1
        ok('fig2', f['fig2'].strip() == FIG2, f['fig2'])
        h = history(f['c211'])
        flat = [(k, x) for k, _c, x in h if (k, x) not in (('attach', 'EIAV'),)]
        ok('fig3: cores and order', [x for x in flat if x in FIG3] == FIG3, flat)
        inner = {}
        for k, c, x in h:
            if k != 'combine':
                inner.setdefault(c, set()).update(x if k == 'core' else {x})
        ok('fig3: members', inner == INNER, inner)
        ok('fig3: 2 and 3, then 1', [(c, x) for k, c, x in h if k == 'combine'] == [('1', '3'), ('1', '2')], h)
        ok('fig3: BLV the fourth, then FoamyV',
           [x for x in h if x[2] in ('BLV', 'FoamyV')] == [('core4', '1', 'BLV'), ('attach', '1', 'FoamyV')], h)
        inner = {}
        for k, c, x in history(f['c410']):
            if k != 'combine':
                inner.setdefault(c, set()).update(x if k == 'core' else {x})
        ok('default gap: Fig. 3 but for BLV', inner == {'1': INNER['1'] - {'BLV'}, '2': INNER['2'],
                                                        '3': INNER['3'] | {'BLV'}}, inner)
        tri = {n: ((re.findall(r'"([^"]*)"', f[n])), int(re.search(r'(-?\d+)\}', f[n]).group(1))) for n in ('t1', 't2')}
        ok('tri: Fig. 2 upper', tri['t1'][0] == list(T1), tri['t1'])
        ok('tri: scores', all(pairs_score(r, (4, 1, 0), t) == e for r, e in tri.values()), tri)
        if not quick:
            whole(ok, f, one, held, tri, t, h)
    print('test_mascot: %s (%d checks%s)' % ('FAIL' if bad else 'PASS', len(ran),
                                             ', failed: ' + ', '.join(bad) if bad else ''))
    return 1 if bad else 0


def write(d, name, text):
    p = os.path.join(d, name + '.kl1')
    with open(p, 'w') as f:
        f.write(text)
    return p


def whole(ok, f, one, held, tri, t, h):
    got = []
    for cost, path in re.findall(r'\((-?\d+),\[(.*?)\]\)', held.get('grid', '')):
        cols = [[abs(int(v)) for v in x.split(',')] for x in re.findall(r'\(([-\d,]+)\)', path)][::-1]
        got.append((int(cost), [''.join('-' if c[k] == 8541 else chr(c[k] - 9025 + 65 - 32) for c in cols)
                                for k in range(3)]))
    ok('held grid: Fig. 2 upper', len(got) == 2 and got[0][1] == list(T1), got)
    ok('held grid: the costs of tri', [g[0] for g in got] == [tri['t1'][1], tri['t2'][1]], (got, tri))
    ok('one PE: the same clusters', history(one.get('c211', '')) == h, one)
    gap = (2, 1, 1)
    als = alignments(f['run'])
    inner, after, last = als[:3], als[3:6], als[6:]
    ok('run: 3 clusters, 1 whole', len(als) == 7 and len(last[0][0]) == 16, [a[0] for a in als])
    for ids, rows, _e, _e2 in als:
        if [r.replace('-', '') for r in rows] != [FIG4[i][2].replace('-', '') for i in ids]:
            ok('run: residues kept', False, ids)
            break
    else:
        ok('run: residues kept', True)
    ok('run: scores', all(pairs_score(r, gap, t) == e2 for _i, r, _e, e2 in after), [a[3] for a in after])
    worse = [(ids, e) for ids, _r, e, _e2 in after if e > pairs_score([FIG4[i][2] for i in ids], gap, t)]
    ok('run: no cluster worse than printed', not worse, worse)
    cons = ''.join(c[0] for c in zip(*last[0][1]) if len(set(c)) == 1 and c[0] != '-')
    ev = re.search(r'ev\("([^"]*)",zinc_finger\((.)\)\)', f['run'])
    motif = 'y' if re.search('H.*H.*C.*C', cons) else 'n'
    ok('run: evaluation', ev and ev.groups() == (cons, motif), (ev and ev.groups(), cons))
    ref = {k: alignments(f['ref' + k])[0] for k in '13'}
    ok('refine: cluster 1 as it was', ref['1'][2] == ref['1'][3] == pairs_score([FIG4[i][2] for i in ref['1'][0]], gap, t),
       ref['1'])
    ids, rows, e, e2 = ref['3']
    best = pairs_score([FIG4[i][2] for i in ids], gap, t)
    ok('refine: cluster 3 mended', e > best and e - e2 >= (e - best) / 2 and e2 == pairs_score(rows, gap, t)
       and [x.replace('-', '') for x in rows] == [FIG4[i][2].replace('-', '') for i in ids], (e, e2, best, rows))
    print('      cluster scores %s; cluster 3 misplaced %s, annealed %s, as printed %s; conserved %s' % (
        [a[3] for a in after], e, e2, best, cons))


def misplace(a, k):
    """two gaps of a row taken out and put in elsewhere"""
    for n in (0, 1):
        g = [i for i, c in enumerate(a) if c == '-']
        x = g[(k + 7 * n) % len(g)]
        a = a[:x] + a[x + 1:]
        y = (k * 5 + 31 + 40 * n) % len(a)
        a = a[:y] + '-' + a[y:]
    return a


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
