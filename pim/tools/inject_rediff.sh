#!/bin/sh
# Re-run every ref/pu --inject (check_pu, u2_append, u3_goals, u3e_ipl, u3e_merger, check_hash, u3e_packet, u3e_atom, u3e_blttbl, f4_count) on this
# tree and on a clean checkout of REF (default master), and print only the
# injections whose outcome changed, then one summary line.  This is the
# "N existing injections re-run vs <sha>, none lost" claim, automated.
#
#   tools/inject_rediff.sh [REF] [-j N]       (from anywhere; ~3 min at -j 8)
#
# REF is checked out with `git worktree add --detach` into a mktemp dir;
# that worktree (and only it) is removed on exit, interrupt included.  The
# runs are this script's own child processes; on an interrupt only those
# are killed.  Nothing in this tree is written but __pycache__.
#
# The outcome of one run, `python3 SCRIPT --inject NAME`, is judged against
# the same tree's uninjected run (the baseline, which must exit 0 in both
# trees, else the script stops):
#   caught   exit status non-zero, or its output (less the `injected:` line
#            and u3_goals' `injection NAME:` summary) is not a prefix of
#            the baseline's (u3_goals stops early under --inject;
#            u2_append's exit status ignores a moved stop, its STOP line
#            does not)
#   delta    the exit status plus the output lines not in the baseline's
#            output, so a pin that moved in both baseline and injection
#            (a new stop) cancels out
# Kinds printed: LOST (caught on REF, not here), GAINED (the reverse),
# CHANGED (caught in both, delta differs), ADDED / REMOVED (names only on
# one side), SUPERSEDED (caught on REF, not here, and named in this
# tree's runner's SUPERSEDED dict {name: the rule / injection that now
# covers its words}: documented, not counted as lost).  Exit 0 when
# nothing is LOST and nothing is REMOVED.
set -u
PIM=$(cd "$(dirname "$0")/.." && pwd)
REPO=$(git -C "$PIM" rev-parse --show-toplevel) || exit 2
REF=master
JOBS=8
while [ $# -gt 0 ]; do
    case $1 in
        -j) JOBS=$2; shift 2 ;;
        -*) echo "usage: $0 [REF] [-j N]"; exit 2 ;;
        *) REF=$1; shift ;;
    esac
done
SHA=$(git -C "$REPO" rev-parse --short "$REF^{commit}") || exit 2
TMP=$(mktemp -d "${TMPDIR:-/tmp}/pim_rediff.XXXXXX") || exit 2
WT=$TMP/ref
PY_PID=
cleanup() {
    [ -n "$PY_PID" ] && kill "$PY_PID" 2>/dev/null
    if [ -d "$WT" ]; then
        git -C "$REPO" worktree remove --force "$WT" >/dev/null 2>&1 \
            || echo "inject_rediff: could not remove the worktree $WT; remove it by hand"
    fi
    rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
git -C "$REPO" worktree add --detach --quiet "$WT" "$SHA" || exit 2

python3 - "$PIM" "$WT/pim" "$SHA" "$JOBS" "$TMP" <<'EOF' &
import os, signal, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
here, ref, sha, jobs, tmp = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
SCRIPTS = ('check_pu', 'u2_append', 'u3_goals', 'u3e_ipl', 'u3e_merger', 'check_hash', 'u3e_packet',
           'u3e_atom', 'u3e_blttbl', 'f4_count')

def has(tree, s):
    # a runner REF does not have yet (u3e_ipl before U3e): its injections
    # are ADDED, nothing of it is run there
    return os.path.exists(os.path.join(tree, 'ref', 'pu', s + '.py'))
live = set()

def terminate(*_a):
    for p in list(live):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    os._exit(130)
signal.signal(signal.SIGTERM, terminate)
signal.signal(signal.SIGINT, terminate)

def names(tree, s):
    if not has(tree, s):
        return []
    code = ('import sys; sys.path[:0] = ["ref/pu", "ref/pimm", "asm"]; import %s as M; '
            'print("\\n".join(sorted(M.INJECT)))' % s)
    return subprocess.run([sys.executable, '-c', code], cwd=tree, capture_output=True,
                          text=True, check=True).stdout.split()

def run(tree, s, name):
    cmd = [sys.executable, 'ref/pu/%s.py' % s] + (['--inject', name] if name else [])
    p = subprocess.Popen(cmd, cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    live.add(p)
    try:
        out, _ = p.communicate(timeout=600)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        out, p.returncode = 'TIMEOUT', -9
    finally:
        live.discard(p)
    lines = [l for l in out.splitlines() if not l.startswith('injected: ')
             and not (name and l.startswith('injection %s:' % name))]
    return p.returncode, lines, out.splitlines()

def superseded(tree, s):
    if not has(tree, s):
        return set()
    code = ('import sys; sys.path[:0] = ["ref/pu", "ref/pimm", "asm"]; import %s as M; '
            'print("\\n".join(sorted(getattr(M, "SUPERSEDED", {}))))' % s)
    return set(subprocess.run([sys.executable, '-c', code], cwd=tree, capture_output=True,
                              text=True, check=True).stdout.split())

trees = {'ref': ref, 'here': here}
sup = {s: superseded(here, s) for s in SCRIPTS}
jobs_list = []
inj = {}
for t, tree in trees.items():
    for s in SCRIPTS:
        inj[t, s] = names(tree, s)
        if not has(tree, s):
            continue
        jobs_list.append((t, s, None))
        jobs_list += [(t, s, n) for n in inj[t, s]]
with ThreadPoolExecutor(max_workers=jobs) as ex:
    res = dict(zip(jobs_list, ex.map(lambda j: run(trees[j[0]], j[1], j[2]), jobs_list)))
for t in trees:
    for s in SCRIPTS:
        if (t, s, None) not in res:
            continue
        rc = res[t, s, None][0]
        if rc != 0:
            print('inject_rediff: the uninjected %s run exits %d in %s; nothing compared'
                  % (s, rc, 'REF %s' % sha if t == 'ref' else 'this tree'))
            sys.exit(1)

def outcome(t, s, n):
    rc, lines, full = res[t, s, n]
    base = res[t, s, None][1]
    caught = rc != 0 or lines != base[:len(lines)]
    bset = set(base)
    return caught, (rc, [l for l in full if l not in bset and not l.startswith('injected: ')])

counts = dict(both=0, neither=[], lost=0, gained=0, changed=0, superseded=0)
total = 0
for s in SCRIPTS:
    a, b = set(inj['ref', s]), set(inj['here', s])
    for n in sorted(a - b):
        print('REMOVED %s %s (on %s only)' % (s, n, sha))
    for n in sorted(b - a):
        c, (rc, d) = outcome('here', s, n)
        print('ADDED   %s %s: %s' % (s, n, 'caught' if c else 'NOT caught'))
    for n in sorted(a & b):
        total += 1
        c0, d0 = outcome('ref', s, n)
        c1, d1 = outcome('here', s, n)
        if c0 and not c1 and n in sup[s]:
            counts['superseded'] += 1
            print('SUPERSEDED %s %s: caught on %s, not here (documented)' % (s, n, sha))
        elif c0 and not c1:
            counts['lost'] += 1
            print('LOST    %s %s: caught on %s, not here' % (s, n, sha))
        elif c1 and not c0:
            counts['gained'] += 1
            print('GAINED  %s %s: caught here, not on %s' % (s, n, sha))
        elif d0 != d1:
            counts['changed'] += 1
            old = [l for l in d0[1] if l not in d1[1]]
            new = [l for l in d1[1] if l not in d0[1]]
            print('CHANGED %s %s: exit %d -> %d; - %s | + %s' % (
                s, n, d0[0], d1[0], (old[0][:90] if old else '-'), (new[0][:90] if new else '-')))
        if c0 and c1:
            counts['both'] += 1
        elif not c0 and not c1:
            counts['neither'].append('%s %s' % (s, n))
removed = sum(len(set(inj['ref', s]) - set(inj['here', s])) for s in SCRIPTS)
added = sum(len(set(inj['here', s]) - set(inj['ref', s])) for s in SCRIPTS)
moved = (counts['lost'] + counts['gained'] + counts['changed'] + removed + added
         + counts['superseded'])
print('inject_rediff: %d injections re-run vs %s: %s (caught in both %d; uncaught in both %d%s)'
      % (total, sha, 'none changed' if not moved else
         '%d lost, %d superseded, %d gained, %d changed, %d added, %d removed'
         % (counts['lost'], counts['superseded'], counts['gained'], counts['changed'],
            added, removed),
         counts['both'], len(counts['neither']),
         ': ' + ', '.join(counts['neither']) if counts['neither'] else ''))
sys.exit(1 if counts['lost'] or removed else 0)
EOF
PY_PID=$!
wait "$PY_PID"
rc=$?
PY_PID=
exit $rc
