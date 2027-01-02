#!/usr/bin/env python3
"""Tests of tools/run_everything.py (docs/run_everything_plan.md).  OURS.

    python3 -I tools/test_run_everything.py      (~10 s; in tools/quick_checks.sh)

1. --check passes on the committed doc, and no tracked archive is unclaimed.
2. Injections, OBSERVED 2026-12-02 (each on a private copy, nothing in the
   tree changes):
   - a status cell of the doc changed (mssd's NEEDS-OTHER -> BUDGET since
     2026-12-30, when aya, the row used before, became DONE by its OURS
     variant (run_everything.MENDED); aya's STOPS -> BUDGET from
     2026-12-15, when laputa became BUDGET at the runner's 40M limit;
     laputa's BUDGET -> STOPS until E1 moved it, 2026-12-04):
     --check FAILS "differs from the generator";
   - an exclusion dropped (the manuals): --check FAILS with
     "unclaimed archive docs/nonlocal/ifs/manuals/...";
   - a row's claim dropped (EXTRA_CLAIMS without Quixote's server-org.tgz):
     --check FAILS "unclaimed archive docs/nonlocal/ifs/kbms-clp/klic/
     bigqxt/server-org.tgz".
   - (2026-12-30) MENDED's ppss pointed at the plain row (STOPS): the
     row stays STOPS; at a variant with no outcome line: build() raises.
3. Pinned facts: the row count and a few rows' classes, so a generator
   change that silently drops a set of rows fails here (since 2026-12-04
   also the L: rows' B3 outcomes: 19 DONE (atomfunc since 2027-01-01,
   two strings unified by contents), vecstr RUNS-DIFFERS, client and
   server NOT-TARGET).
"""
import contextlib, io, os, re, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_everything as R

def check(doc=None):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = R.main(['--check'] + ([doc] if doc else []))
    return rc, out.getvalue()

fails = 0
def ok(cond, what):
    global fails
    if not cond:
        fails += 1
        print('FAIL', what)

rc, out = check()
ok(rc == 0 and 'PASS' in out, f'committed doc passes --check: {out.strip()}')

doc = os.path.join(R.PIM, R.DOC)
tmp = tempfile.mkdtemp()
try:
    cp = os.path.join(tmp, 'doc.md')
    s = open(doc, encoding='utf-8').read()
    m = re.search(r'(\| S:mssd \|[^\n]*?\| )NEEDS-OTHER( \|)', s)
    ok(m is not None, 'mssd row found')
    open(cp, 'w', encoding='utf-8').write(s[:m.start()] + m[1] + 'BUDGET' + m[2] + s[m.end():])
    rc, out = check(cp)
    ok(rc == 1 and 'differs from the generator' in out, 'injection: status edited is caught')

    saved = list(R.EXCLUDE)
    R.EXCLUDE[:] = [e for e in saved if e[0] != r'ifs/manuals/']
    rc, out = check()
    R.EXCLUDE[:] = saved
    ok(rc == 1 and 'unclaimed archive docs/nonlocal/ifs/manuals/' in out, 'injection: exclusion dropped is caught')

    saved = list(R.EXTRA_CLAIMS)
    R.EXTRA_CLAIMS[:] = [e for e in saved if e != 'ifs/kbms-clp/klic/bigqxt/server-org.tgz']
    rc, out = check()
    R.EXTRA_CLAIMS[:] = saved
    ok(rc == 1 and 'unclaimed archive docs/nonlocal/ifs/kbms-clp/klic/bigqxt/server-org.tgz' in out, 'injection: claim dropped is caught')
finally:
    shutil.rmtree(tmp)

rows, unclaimed = R.build()
by = {r.rid: r for r in rows}
ok(len(rows) == 411, f'411 rows (got {len(rows)})')
ok(sum(1 for r in rows if r.rid.startswith('D:')) == 95, 'PDSS: 95 programs')
ok(sum(1 for r in rows if r.rid.startswith('R:')) == 88, 'contract research: 88 projects')
ok(by['A:pkl1/fact'].cls == 'DONE', 'pkl1 fact runs (APPS pkl1_fact)')
ok(by['E:chal'].env == 'SIMPOS' and by['E:chal'].bar == 'RUNS-MATCHES', 'CHAL: SIMPOS, printed session')
ok(by['C:26'].cls == 'LOST', 'QUTE lost')
# B3 (2026-12-04): the KLIC test/ rows from docs/oracle_suite_results.json
ok(by['L:fact'].cls == 'DONE' and by['L:atomfunc'].cls == 'DONE' and by['L:vecstr'].cls == 'RUNS-DIFFERS', 'KLIC test rows carry B3\'s outcome')
ok(by['L:client'].cls == 'NOT-TARGET' and by['L:server'].cls == 'NOT-TARGET', 'KLIC client/server: no .out.cmp, not targets')
ok(sum(1 for r in rows if r.rid.startswith('L:') and r.cls == 'DONE') == 19, 'KLIC test: 19 DONE')
# MENDED (2026-12-30): the four rows done by their OURS variants; the fold
# holds only while the variant meets the bar (pointed at the plain row
# itself, STOPS, the row stays STOPS; at an +alt with no outcome line,
# build() raises)
ok(all(by['S:' + n].cls == 'DONE' for n in ('aya', 'p_chal', 'ppss', 'ldlib')), 'MENDED: four rows DONE')
saved = dict(R.MENDED)
R.MENDED['ppss'] = ('ppss',) + saved['ppss'][1:]
ok({r.rid: r for r in R.build()[0]}['S:ppss'].cls == 'STOPS', 'injection: a MENDED variant that stops keeps the row open')
R.MENDED['ppss'] = ('ppss+nothing',) + saved['ppss'][1:]
try:
    R.build()
    ok(False, 'injection: a MENDED variant with no outcome raises')
except ValueError:
    pass
R.MENDED.clear(); R.MENDED.update(saved)
# ifs_uncovered.md folded in (2026-12-30): the catalogue, primer and
# src_util rows take its outcomes
ok(by['C:92'].cls == 'DONE' and by['C:92'].bar == 'RUNS-MATCHES', 'C:92 CMGTP done by cmgtp_qg5_13')
ok(by['C:10'].cls == 'LOST' and by['C:90'].cls == 'SEE-ROW', 'C:10 no PIMOS half; C:90 is S:mgtp')
ok(by['C:94'].cls == 'PARTIAL', 'C:94 alignga: the documented goal needs 256 PEs')
ok(by['P:sample1'].cls == 'DONE' and by['P:sample2'].cls == 'DONE' and by['P:sample3'].cls == 'RUNS-DIFFERS',
   'primer rows: sample1 matches, sample2 by its mended variant, sample3 differs')
ok(by['U:parallel'].cls == 'DONE' and by['U:plib'].cls == 'DONE', 'src_util parallel and plib compile and load')
print('test_run_everything: ' + ('PASS' if not fails else f'FAIL ({fails})'))
sys.exit(1 if fails else 0)
