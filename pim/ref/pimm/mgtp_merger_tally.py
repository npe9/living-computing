#!/usr/bin/env python3
"""The merger's work in the sweep row mgtp (IFS No. 22, MGTP/G/MERC on
6-Queens), counted by the shoen each merger belongs to (2026-12-31).
OURS; a long runner, NOT in run_tests.sh: it needs the prompt checkpoint
(~/pim-checkpoints/PROMPT.pkl, ~1.2 GB, not in git); ~3 min under pypy3.

    pypy3 ref/pimm/mgtp_merger_tally.py [PROMPT.pkl]

The row is run as ifs_sweep.run_row runs it (ref/pimm, pimm.py), with
pimm.Machine's merger arms wrapped to count, per merger record's foster
parent ([rec + 2], the shoen the merger belongs to):
  vector   merger_vector: a vector bound to an input (its elements too)
  cons     merger_message: one list cell passed to the output
  nil      merger_close_input: an input closed ([] or {})
  unifier  the goals of $merger_unify made (one per vector element),
           counted by the shoen current when made; each runs as one
           reduction of that shoen.
It prints the counts for the query's shoen (the one whose record holds
the Listener's ` N reductions`, SH_REDUCTIONS) and what each
charging rule would make of the query's reductions:
  model    KL1 + unifier goals (this model; the printed count)
  VPIM     KL1 + vectors + cons + nils: the resource each MGHOK
           unification takes in VPIM (HELD-SOURCE, vpim.tar.Z
           functions/f_reduce_merger_unify.psl.c: f_Unify_MGHOK_VECT
           1532, f_Unify_MGHOK_LIST 1099 "one reduction a cons cell",
           f_Unify_MGHOK_NIL 326; an element that is a variable takes
           nothing, f_Unify_MGHOK_UNDF)
  merge/3  KL1 + vectors + cons + one nil a two-input merger (the user's
           merge/2 and merge/3 the same header names: merge({X,Y},Z),
           taken here as one two-input merger a vector:
           one reduction a cons, the first [] one, the second free)
  none     KL1 alone
where KL1 = the printed count less the unifier goals.

OBSERVED 2026-12-31 (master 9cae7b7c1 + this branch; the query's shoen):
vectors 745 (1,490 elements), cons 80, nils 1,490, unifier goals 1,490;
printed 19,186, so KL1 17,696 (R9's figure, 2026-11-26, the same).
model 19,186; VPIM 20,011; merge/3 19,266; none 17,696; the manual
(manualE.tex 235) 18,759, i.e. 1,063 over KL1.  No rule over this run's
merger work gives 18,759: the difference is not in what the merger is
charged.
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'asm')]
import ifs_sweep as sw  # noqa: E402
import lockstep_shell as ls  # noqa: E402
import pimm  # noqa: E402

MANUAL = 18759      # manualE.tex 235, MGTP/G/MERC N = 6 (the row's printed value)


def install(counts):
    M = pimm.Machine
    arms = {'merger_vector': ('vector', 0), 'merger_message': ('cons', 1), 'merger_close_input': ('nil', 0)}
    for name, (kind, at) in arms.items():
        orig = getattr(M, name)

        def wrap(self, *a, _o=orig, _k=kind, _at=at):
            sh = self.mem[a[_at] + 2][1]
            counts[sh][_k] += 1
            if _k == 'vector':
                counts[sh]['elements'] += a[2]
            return _o(self, *a)
        setattr(M, name, wrap)
    record = M.record

    def rec(self, status, code, args, *a, **k):
        if code == self.stubs.get('$merger_unify', {}).get('addr'):
            counts[self.shoen]['unifier'] += 1
        return record(self, status, code, args, *a, **k)
    M.record = rec


def main():
    pkl = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/pim-checkpoints/PROMPT.pkl')
    counts = collections.defaultdict(collections.Counter)
    install(counts)
    m, loaded, _info, kind = ls.load(pkl)
    m.ahead = False
    res = sw.run_row(m, loaded, kind, dict(sw.ROWS['mgtp']))
    printed = int(re.findall(r'(\d+) reductions', res['window'])[-1])
    from pimm_layout import SH_REDUCTIONS
    # the query's shoen: the one whose reduction count is the printed one
    # (its record still holds it after the Listener reported it)
    same = [x for x in counts if x and m.mem.get(x + SH_REDUCTIONS, (0, None))[1] == printed]
    assert len(same) == 1, ['%x' % x for x in same]
    sh = same[0]
    c = counts[sh]
    kl1 = printed - c['unifier']
    print('stop: %s' % res['stop'])
    print('the query\'s shoen %x: vectors %d (%d elements), cons %d, nils %d, unifier goals %d'
          % (sh, c['vector'], c['elements'], c['cons'], c['nil'], c['unifier']))
    print('printed %d reductions; KL1 %d' % (printed, kl1))
    for what, n in (('model', kl1 + c['unifier']), ('VPIM', kl1 + c['vector'] + c['cons'] + c['nil']),
                    ('merge/3', kl1 + c['vector'] + c['cons'] + c['vector']), ('none', kl1)):
        print('  %-8s %7d  (%+d against the manual\'s %d)' % (what, n, n - MANUAL, MANUAL))


if __name__ == '__main__':
    main()
