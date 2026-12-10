#!/usr/bin/env python3
"""S4's answer-level checks (OURS, docs/multicore_plan.md S4): the native
System under seeded random schedules and on OS threads, judged by what
KL1 fixes (the answers), not by the pins (instructions, reductions per
PE, Ncalc: those depend on the schedule).

    pypy3 ref/native/pe_threads.py LINK.pkl [--what nq8,nq12,nq13,m5,m6]
          [--n 1,2,4,8,16] [--seeds K] [--threads K] [--budget 16]
          [--json OUT] [--inject NAME]
    pypy3 ref/native/pe_threads.py LINK.pkl --speed [--prog nq13] [--n 1,2,4,8,16] [--reps R]

Each run is a forked process in its own process group (so that a
timeout kills it and its `pimnative serve`, nothing else), with a
timeout per kind; a run that times out is reported with its seed.

The runs, for each program and N:
  seed   PE_NATIVE_SEED=k: the deterministic engine's randomized schedule
         (src/pe.rs System::run), quota 10, 1000 or 100000 by k
  thread PE_NATIVE_THREADS=1: one OS thread a PE (src/threads.rs); odd k
         with PE_NATIVE_JITTER=k (a seeded yield at sends and before idling)
--seeds K and --threads K runs of each are spread over the Ns in turn.

The judges:
  nq8/12/13  s0_nq.judge with no pin: the oracle's answer (92 DERIVED,
         14200, 73712 from KLIC's cmpdir), the stop "nothing left to
         run", no anomalies, pimm_pe.shoen_accounting empty, the shoen
         tables as before the goal, no goal left waiting, the DERIVED
         placement in order, every PE reducing (N > 1), at least the
         DERIVED reductions
  m5     PIMOS booted to "Shell>> ", the stop, no anomalies, accounting
  m6     MGTP/N (6, 1, 5): Result unsat, the stop, no anomalies,
         accounting, tables as before, disperse_node placed once on each
         worker, every worker reducing, goals left = reads unanswered,
         Delta begins with the five axioms as typed, Ncalc = |Delta|,
         the derived keys in order and range (m6_mgtpn.main's checks
         but the pins)
and on every run: WEC conserved at the end (m3_gc.wec_check's rule with
the shoen's WTC, wec_all below), and at every quiescence on the native
side (src/threads.rs wec_check; the seeded drive too) -- the count of
quiescences checked is printed.

--speed: nq13 (or --prog) once per N on threads, one run at a time, the
goal's DRIVE seconds measured by the server (put/get excluded) and the
wall seconds of the whole drive, with the load average before each.

Env: M5_CACHE (the slim machine, as m5_boot); PE_NATIVE_TMP (scratch).
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
sys.path.insert(0, HERE)
sys.path.insert(0, PIMM)

TIMEOUT = {'nq8': 180, 'nq12': 400, 'nq13': 1200, 'nq14': 3600, 'm5': 400, 'm6': 900}
if os.environ.get('S4_TIMEOUT'):
    TIMEOUT = {k: int(os.environ['S4_TIMEOUT']) for k in TIMEOUT}
SEED_QUOTAS = (10, 1000, 100000)
STALE = 'a stale hook of a parked goal wakes nothing'      # src/machine.rs bind_base (S4's fix)
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), flush=True)


def load():
    return os.getloadavg()[0]


# ---- WEC at the end ---------------------------------------------------------
def wec_all(s):
    """m3_gc.wec_check's rule with the shoen's WTC (pimm_pe.shoen_accounting):
    an entry's WEC and what the black imports and foster parents of its
    ID hold sum to 0; an entry not a shoen's home is negative"""
    import pimm_pe
    held = {}
    bad = []
    for pe in s.pes:
        for ent in pe.imports.values():
            if ent['black']:
                held[ent['id']] = held.get(ent['id'], 0) + ent['wec']
                if ent['wec'] <= 0:
                    bad.append(('an import with no WEC', pe.pe, ent['id'], ent['wec']))
        for sid, fp in pe.fps.items():
            held[sid] = held.get(sid, 0) + pe.fpi[fp]['wtc']
    for pe in s.pes:
        homes = {h['e'] for h in pe.homes.values()}
        for e, w in pe.wec.items():
            i = pimm_pe.ext_id(pe.pe, e)
            if w + held.get(i, 0) != 0 or w > 0 or (w == 0 and e not in homes):
                bad.append(('WEC of entry %d of PE %d' % (e, pe.pe), w, held.get(i, 0)))
    return [repr(b) for b in bad[:5]]


LAST = {}


def wrap_drive(m6):
    """m6.drive (native) with the goal's measurements kept"""
    d0 = m6.drive

    def drive(s, dev, quota, limit=10 ** 12):
        t = time.time()
        stop = d0(s, dev, quota, limit)
        LAST.update(wall=time.time() - t, secs=s._nat.get('drive_secs'), quiescences=s._nat.get('quiescences', 0),
                    wec_checks=s._nat.get('wec_checks', 0), wec=wec_all(s))
        return stop
    m6.drive = drive


# ---- the runs (each in its own fork) -----------------------------------------
def job_nq(blob, loaded, prog, n, quota):
    import pe_native
    import s0_nq as s0
    import m6_mgtpn as m6
    pe_native.install()
    pe_native.patch_s0(s0)
    wrap_drive(m6)
    p = s0.PROGRAMS[prog]
    r = s0.one_run(blob, loaded, p, n, quota)
    if 'error' in r:            # PIMOS's boot or the port's compile failed (s0_nq.one_run)
        return dict(bad=['setup failed: %s' % r['error'][:400]])
    bad = s0.judge(r, p, n, None)
    out, red = s0.output(r, p)
    return dict(bad=bad + ['WEC %s' % x for x in LAST.get('wec', [])], answer=out, listener=red,
                stale=r.get('paths', {}).get(STALE, 0),
                reductions=r.get('reductions'), seconds=r.get('seconds'), **{k: LAST.get(k) for k in (
                    'secs', 'wall', 'quiescences', 'wec_checks')})


def job_m5(blob, loaded, n, quota):
    import pe_native
    import pimm_pe
    import m5_boot as m5
    pe_native.install()
    pe_native.patch_m5(m5)
    t = time.time()
    s, dev, stop = m5.boot(blob, loaded, n, quota, [])
    win = m5.window(dev)
    bad = []
    if win[-1:] != ['Shell>> ']:
        bad.append('window ends %r' % win[-1:])
    if not stop.startswith('nothing left'):
        bad.append('stop %s' % stop)
    if s.anomalies:
        bad.append('anomalies %r' % s.anomalies[:3])
    acc = pimm_pe.shoen_accounting(s)
    if acc:
        bad.append('accounting %r' % acc[:3])
    bad += ['WEC %s' % x for x in wec_all(s)]
    return dict(bad=bad, answer=win[-1:], seconds=round(time.time() - t), secs=s._nat.get('drive_secs'),
                quiescences=s._nat.get('quiescences', 0), wec_checks=s._nat.get('wec_checks', 0),
                instructions=[pe.tr.instructions for pe in s.pes])


def job_m6(blob, loaded, n, c, t, quota):
    import pe_native
    import pimm
    import m6_mgtpn as m6
    pe_native.install()
    pe_native.patch_m6(m6)
    wrap_drive(m6)
    goal, want = m6.printed()
    m6.serve()
    pimm.Machine.heap_limit = m6.HEAP_LIMIT
    s, dev, stop = m6.start(blob, loaded, n, m6.SETUP)
    win = ''.join(x for _d, x in dev.log)
    if not stop.startswith('nothing left') or '"work:: mgtpv0" Loaded' not in win or not win.endswith('[5] '):
        return dict(bad=['setup %s %r' % (stop, win[-200:])])
    r = m6.query(s, dev, m6.goal_for(goal, c, t), c, t, quota)
    g = r['got']
    bad = []
    if g['Result'] != 'unsat':
        bad.append('Result %r: %r' % (g['Result'], r['tail']))
    if not r['stop'].startswith('nothing left'):
        bad.append('stop %s' % r['stop'])
    for k in ('anomalies', 'accounting'):
        if r[k]:
            bad.append('%s %r' % (k, r[k]))
    if r['tables'] != r['tables_before']:
        bad.append('left: %r, before %r' % (r['tables'], r['tables_before']))
    if list(range(c, t + 1)) not in r['placed']:
        bad.append('disperse_node not placed on %d..%d once each: %r' % (c, t, r['placed']))
    if n > 1 and any(r['reductions'][k] == 0 for k in range(max(c, 1), t + 1)):
        bad.append('a worker PE did not reduce %r' % r['reductions'])
    unanswered = r['messages'].get('read', 0) - r['messages'].get('answer_value', 0)
    if r['waiting'] != unanswered:
        bad.append('goals left %d, reads unanswered %d' % (r['waiting'], unanswered))
    axioms = m6.typed_axioms(m6.goal_for(goal, c, t))
    delta = g['Delta'] or []
    if delta[:len(axioms)] != axioms:
        bad.append('Delta does not begin with the axioms')
    if g['Ncalc'] != len(delta):
        bad.append('Ncalc %r, |Delta| %d' % (g['Ncalc'], len(delta)))
    last = {}
    for k, _t1, _t2 in delta[len(axioms):]:
        if k[2] != 'dummy' or not c <= k[0] <= t or k[1] <= last.get(k[0], 0):
            bad.append('a derived key out of order or range %r' % (k,))
            break
        last[k[0]] = k[1]
    bad += ['WEC %s' % x for x in LAST.get('wec', [])]
    return dict(bad=bad, answer=g['Result'], ncalc=g['Ncalc'], listener=g['reductions'],
                stale=sum(pe.paths.get(STALE, 0) for pe in s.pes),
                reductions=r['reductions'], seconds=r['seconds'],
                **{k: LAST.get(k) for k in ('secs', 'wall', 'quiescences', 'wec_checks')})


# ---- forks, timeouts, a budget of busy threads ---------------------------------
def spawn(fn, args, env, tmp):
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.setpgid(0, 0)
            os.close(r)
            os.environ.update(env)
            os.environ['PE_NATIVE_TMP'] = tmp
            try:
                out = json.dumps(fn(*args))
            except BaseException as e:      # noqa: B902
                out = json.dumps(dict(bad=['raised %s: %s' % (type(e).__name__, str(e)[:600])]))
            with os.fdopen(w, 'w') as f:
                f.write(out)
        finally:
            os._exit(0)
    os.close(w)
    try:
        os.setpgid(pid, pid)
    except OSError:
        pass
    os.set_blocking(r, False)
    return pid, r


def run_all(jobs, budget, blob, loaded):
    """jobs: (key, fn, args, env, cost, timeout); results by key"""
    todo = list(jobs)
    running = {}
    res = {}
    used = 0
    while todo or running:
        while todo and (used + todo[0][4] <= budget or not running):
            key, fn, args, env, cost, tmo = todo.pop(0)
            tmp = tempfile.mkdtemp(prefix='s4_', dir=os.environ.get('PE_NATIVE_TMP'))
            pid, fd = spawn(fn, (blob, loaded) + args, env, tmp)
            running[pid] = dict(key=key, fd=fd, buf=b'', t=time.time(), tmo=tmo, cost=cost, tmp=tmp, env=env)
            used += cost
        time.sleep(0.2)
        for pid, j in list(running.items()):
            try:
                while True:
                    b = os.read(j['fd'], 1 << 16)
                    if not b:
                        break
                    j['buf'] += b
            except BlockingIOError:
                pass
            done, _st = os.waitpid(pid, os.WNOHANG)
            timed_out = not done and time.time() - j['t'] > j['tmo']
            if timed_out:
                os.killpg(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            if not done and not timed_out:
                continue
            try:
                while True:
                    b = os.read(j['fd'], 1 << 16)
                    if not b:
                        break
                    j['buf'] += b
            except BlockingIOError:
                pass
            os.close(j['fd'])
            try:
                os.killpg(pid, signal.SIGKILL)      # what the run left (its server), its own group only
            except OSError:
                pass
            del running[pid]
            used -= j['cost']
            shutil.rmtree(j['tmp'], ignore_errors=True)
            if timed_out:
                r = dict(bad=['HANG: timed out after %d s (env %r)' % (j['tmo'], j['env'])])
            else:
                try:
                    r = json.loads(j['buf'] or b'{}')
                except ValueError:
                    r = {}
                if 'bad' not in r:
                    r = dict(bad=['no record (env %r)' % (j['env'],)])
            r['wall_job'] = round(time.time() - j['t'], 1)
            r['load'] = round(load(), 1)
            res[j['key']] = r
            say('%-44s %s  answer %r  %ss (drive %s s), quiescences %s/%s WEC-checked, load %.1f%s' % (
                repr(j['key']), 'FAIL' if r['bad'] else 'ok', r.get('answer'), r.get('seconds'),
                None if r.get('secs') is None else round(r['secs'], 2), r.get('wec_checks'),
                r.get('quiescences'), r['load'], ', stale hooks of parked goals %d' % r['stale'] if r.get('stale') else ''))
            for b in r['bad'][:3]:
                say('    %s' % b[:400])
    return res


# ---- the S4 injections (--injections WORK) ---------------------------------------
# name: (flag | (file, old, new), workload, OBSERVED) -- a flag is a
# PE_NATIVE_INJECT name (src/quiet.rs Q_*), a patch is made in a private
# copy of the crate under WORK (never in ref/native/src).  The workload:
# (what, N, runs), every run on threads.  OBSERVED is written after the
# run (AGENTS.md): how many of the runs the checks caught, and how.
# OBSERVED 2026-12-10 (load 11-17, a budget of 16 busy threads):
#   none            0 of 6
#   lost_wake       6 of 6, each the watchdog's stall (every PE asleep,
#                   the count at 7), during PIMOS's boot
#   racy_count      6 of 6: 5 the stall, 1 a run that ended early (the
#                   count reached 0 with 32 goals waiting, in the boot)
#   no_quiet_wait   6 of 6, the answer wrong or missing
#   wec_not_halved  0 of 6 on nq12, and 0 of 6 on M6 (6 PEs): NOT CAUGHT.
#                   The fault conserves WEC (sends wec - 1, keeps 1), so
#                   no conservation check or answer can see it; whether
#                   threads reach its path ('black ID passed on, half its
#                   WEC') was not measured (it is in none of S0's pinned
#                   runs).  S3's M3 catches it by byte-identical stdout
#   wec_read_kept   6 of 6: 'more WEC returned than given' anomalies, then
#                   a %read refused at a released export, no answer (the
#                   quiescence WEC check itself caught no injection)
#   stale_wake      2 of 24 (runs 1 and 19), each the spin report (one PE,
#                   50M goal switches with no reduction, its ready queue
#                   one goal in a cycle), Result missing; 2 of 16 before
#                   the fix (b7728874).  Probabilistic: a goal suspended on
#                   two or more variables must be parked, and one of them
#                   bound, before the shoen's release
INJECTIONS = {
    'none': ('', ('nq12', 8, 6), '0 of 6'),
    'lost_wake': ('lost_wake', ('nq12', 8, 6), '6 of 6, stall'),
    'racy_count': ('racy_count', ('nq12', 8, 6), '6 of 6: 5 stall, 1 ended early'),
    'no_quiet_wait': ('no_quiet_wait', ('nq12', 8, 6), '6 of 6, answer'),
    # a black ID passed on with all but one of its WEC (pe_inject.py's)
    'wec_not_halved': (('src/pe.rs',
                        '            let half = wec >> 1;\n            self.imp_mut(cell.v)?.wec = Some(wec - half);',
                        '            let half = wec - 1;\n            self.imp_mut(cell.v)?.wec = Some(wec - half);'),
                       ('nq12', 8, 6), '0 of 6, NOT CAUGHT: conserves WEC (M6: 0 of 6 too)'),
    # a %read of a black import sends half its WEC but keeps all of it
    'wec_read_kept': (('src/pe.rs',
                       '                let half = wec >> 1;\n                ent.wec = Some(wec - half);',
                       '                let half = wec >> 1;\n                ent.wec = Some(wec);'),
                      ('nq12', 8, 6), '6 of 6, WEC anomalies'),
    # S4's fix to the park undone: a stale hook wakes a parked goal
    'stale_wake': (('src/machine.rs',
                    'if st & 3 == SUSPENDED && self.parked(g, st) {',
                    'if st & 3 == SUSPENDED && false && self.parked(g, st) {'),
                   ('m6', 6, 24), '2 of 24, spin'),
}


def build(work, name):
    f = INJECTIONS[name][0]
    if not isinstance(f, tuple):
        return None, f
    path, old, new = f
    d = os.path.join(work, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    shutil.copytree(os.path.join(HERE, 'src'), os.path.join(d, 'src'))
    for x in ('Cargo.toml', 'Cargo.lock'):
        shutil.copy(os.path.join(HERE, x), d)
    p = os.path.join(d, path)
    with open(p) as fh:
        text = fh.read()
    if text.count(old) != 1:
        raise SystemExit('injection %s: the text to replace is in %s %d times' % (name, path, text.count(old)))
    with open(p, 'w') as fh:
        fh.write(text.replace(old, new))
    tgt = os.path.join(work, 'target-' + name)
    b = subprocess.run(['cargo', 'build', '--release', '--quiet', '--manifest-path', os.path.join(d, 'Cargo.toml'),
                        '--target-dir', tgt], capture_output=True, text=True)
    if b.returncode:
        raise SystemExit('injection %s: the build failed\n%s' % (name, b.stderr[-2000:]))
    return os.path.join(tgt, 'release', 'pimnative'), ''


def injections(argv, blob, loaded):
    i = argv.index('--injections')
    work = argv[i + 1]
    names = []
    for a in argv[i + 2:]:
        if a.startswith('--'):
            break
        names.append(a)
    names = names or list(INJECTIONS)
    out = []
    for name in names:
        binary, flag = build(work, name)
        what, n, runs = INJECTIONS[name][1]
        jobs = []
        for k in range(1, runs + 1):
            env = {'PE_NATIVE_THREADS': '1'}
            if flag:
                env['PE_NATIVE_INJECT'] = flag
            if binary:
                env['PIMNATIVE_BIN'] = binary
            if k % 2:
                env['PE_NATIVE_JITTER'] = str(k)
            if what == 'm6':
                fn, args = job_m6, (6, 1, 5, 1000000)
            elif what == 'm5':
                fn, args = job_m5, (n, 1000000)
            else:
                fn, args = job_nq, (what, n, 1000000)
            jobs.append(((name, what, n, k), fn, args, env, n, min(TIMEOUT[what], 300)))
        say('injection %s: %d runs of %s on %d threads' % (name, runs, what, n))
        res = run_all(jobs, opt(argv, '--budget', 16, int), blob, loaded)
        caught = [k for k, r in sorted(res.items()) if r['bad']]
        how = {}
        for k in caught:
            b = ' | '.join(res[k]['bad'])       # the cause may be on any line (a spin after 'Result None')
            key = 'HANG' if b.startswith('HANG') else 'stall' if 'stalled' in b else 'spin' if 'no reduction' in b \
                else 'WEC' if 'WEC' in b else 'answer' if b.startswith('answer') else b[:60]
            how[key] = how.get(key, 0) + 1
        out.append('%-15s %d of %d caught %s (OBSERVED: %s)' % (name, len(caught), runs, how, INJECTIONS[name][2]))
        shutil.rmtree(os.path.join(work, name), ignore_errors=True)
    for x in out:
        print(x)
    return 0


def opt(argv, flag, default, conv=str):
    v = [argv[i + 1] for i, a in enumerate(argv) if a == flag]
    return conv(v[-1]) if v else default


def ints(x):
    return [int(v) for v in x.split(',')]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    import m5_boot as m5
    link = argv[1]
    blob, loaded, _info = m5.slim(link)
    inject = opt(argv, '--inject', '')
    base_env = {'PE_NATIVE_INJECT': inject} if inject else {}
    if '--speed' in argv:
        return speed(argv, blob, loaded)
    if '--injections' in argv:
        return injections(argv, blob, loaded)
    what = opt(argv, '--what', 'nq8,nq12,nq13,m5,m6').split(',')
    ns = opt(argv, '--n', [1, 2, 4, 8, 16], ints)
    seeds = opt(argv, '--seeds', 20, int)
    nthreads = opt(argv, '--threads', 20, int)
    budget = opt(argv, '--budget', 16, int)
    first = opt(argv, '--first', 1, int)
    jobs = []
    for w in what:
        for mode, count in (('seed', seeds), ('thread', nthreads)):
            for i in range(count):
                k = first + i
                if w == 'm6':
                    n, c, t = 6, 1, 5
                else:
                    n = ns[i % len(ns)]
                if mode == 'seed':
                    env = dict(base_env, PE_NATIVE_SEED=str(k))
                    quota = SEED_QUOTAS[k % len(SEED_QUOTAS)]
                    cost = 1
                else:
                    env = dict(base_env, PE_NATIVE_THREADS='1')
                    if k % 2:
                        env['PE_NATIVE_JITTER'] = str(k)
                    quota = 1000000
                    cost = n
                if w.startswith('nq'):
                    fn, args = job_nq, (w, n, quota)
                elif w == 'm5':
                    fn, args = job_m5, (n, quota)
                else:
                    fn, args = job_m6, (n, c, t, quota)
                jobs.append(((w, n, mode, k), fn, args, env, cost, TIMEOUT[w]))
    say('%d runs, a budget of %d busy threads; load %.1f; inject %r' % (len(jobs), budget, load(), inject))
    res = run_all(jobs, budget, blob, loaded)
    out = opt(argv, '--json', None)
    if out:
        with open(out, 'w') as f:
            json.dump({json.dumps(list(k)): v for k, v in res.items()}, f, indent=0, sort_keys=True)
    # the tally
    tally = {}
    for (w, n, mode, k), r in res.items():
        t = tally.setdefault((w, mode), [0, 0, set(), 0, 0])
        t[0] += 1
        t[1] += 0 if r['bad'] else 1
        t[2].add(n)
        t[3] += r.get('quiescences') or 0
        t[4] += sum(1 for b in r['bad'] if b.startswith('HANG'))
    for (w, mode), t in sorted(tally.items()):
        say('%-5s %-6s %d/%d PASS on N %s; %d quiescences WEC-checked; %d hangs' % (
            w, mode, t[1], t[0], sorted(t[2]), t[3], t[4]))
    bad = [(k, r['bad']) for k, r in sorted(res.items()) if r['bad']]
    for k, b in bad:
        print('FAIL %r %s' % (k, b[0][:300]))
    print('pe threads: %s (%d runs, %d failed)' % ('FAIL' if bad else 'PASS', len(res), len(bad)))
    return 1 if bad else 0


def speed(argv, blob, loaded):
    prog = opt(argv, '--prog', 'nq13')
    ns = opt(argv, '--n', [1, 2, 4, 8, 16], ints)
    reps = opt(argv, '--reps', 1, int)
    rows = []
    for rep in range(reps):
        for n in ns:
            l0 = load()
            res = run_all([((prog, n, 'thread', rep), job_nq, (prog, n, 1000000), {'PE_NATIVE_THREADS': '1'}, n,
                            TIMEOUT[prog])], 64, blob, loaded)
            r = res[(prog, n, 'thread', rep)]
            rows.append(dict(n=n, rep=rep, load_before=round(l0, 1), load_after=r['load'], secs=r.get('secs'),
                             wall=r.get('wall'), answer=r.get('answer'), listener=r.get('listener'),
                             reductions=r.get('reductions'), bad=r['bad']))
    say('%s on threads: N, drive s (server), drive s (wall, with put/get), Listener reductions, load before/after' % prog)
    for x in rows:
        say('  %2d  %8s  %8s  %s  %s/%s  %s' % (x['n'], None if x['secs'] is None else round(x['secs'], 2),
                                              None if x['wall'] is None else round(x['wall'], 2), x['listener'],
                                              x['load_before'], x['load_after'], 'ok' if not x['bad'] else x['bad'][0]))
    out = opt(argv, '--json', None)
    if out:
        with open(out, 'w') as f:
            json.dump(rows, f, indent=0)
    return 1 if any(x['bad'] for x in rows) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
