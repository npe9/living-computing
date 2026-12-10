#!/usr/bin/env python3
"""OURS. Run KLIC 3.002's own parallel test programs on a build made by
build.sh, and check them against the archive's printed answers (cmpdir/).

  check.py KLICDIR [--suite dist|shm] [--workers 1,2,4,8,16]
           [--reps 3] [--test-reps 1] [--nq13-reps 1] [--timeout 300]
           [--json OUT] [--no-nq14] [--no-build]

KLICDIR is the built klic-3.002 directory. --suite dist uses disttest/
(the distributed runtime, libklicd, over the shm transport); --suite shm
uses shmtest/ (the shared-memory runtime, libklics).

What it does:
  1. builds the suite's programs with the archive's own Makefile
     (all-test-src all-measure-src: its flags, -g, no -O);
  2. builds nqueen.kl1 + rlib.kl1 and nq13.kl1 again with -O, in opt/,
     for the timings;
  3. runs the 14 protocol tests and slife at each worker count,
     --test-reps times, and compares stdout with cmpdir/<test>.out;
  4. runs nqueen 12, 13, 14 (-O build) --reps times per worker count,
     compares stdout with cmpdir/nqueen<N>.out (14200, 73712, 365596)
     and records the wall time and the program's own "Response time";
  5. runs the 61-line nq13.kl1 (prints 73712) once per worker count.

-pN starts N reduction processes plus the parent "shoen" process, each a
fork()ed process (runtime/config/shm/distproc.c). Every run is started
in its own session; when it ends (or times out, 300 s), its whole
process group is killed, so no forked worker survives. A run that left
processes behind is reported as such.

Exit status 0 only if every run matched its answer and none timed out.

Status (2026-12-10): --suite dist PASSES (2,430 of 2,430 runs with
--test-reps 30, load 7-60). --suite shm FAILS a few runs of
vector_built / vector_built_2 (hang, "out of range", "perpetual
suspending goals"), about 1 in 5 at 2-8 workers: the shared-memory
runtime is unsound on arm64 (README.md).

Injections, OBSERVED (private copies; --workers 2,8 --test-reps 1
--nq13-reps 5 --reps 1 --no-nq14 --timeout 20, 50 runs each):
  dist s_lock returns at once    47 FAIL (all but unify 1000/2000, t0thr2 -p2)
  dist store_barrier empty        0 FAIL (not caught; see README.md)
  shm  s_lock empty              17 FAIL (every -p8 run hangs; -p2 passes)
  shm  klic_barrier empty         1 FAIL (vector_built -p8, "out of range");
                                 NOT discriminating: the un-injected build
                                 fails that test the same way ~1 in 5
"""
import argparse, json, os, re, signal, subprocess, sys, time

TESTS = ["forward_goal", "general_unify_1", "general_unify_2",
         "multiple_wait", "t0thr1", "t0thr2", "t0thr3", "unify_exrefs",
         "vector_built", "vector_built_2", "wec_exhaust_1",
         "wec_exhaust_2", "wec_exhaust_3", "wec_indirect", "slife"]
TIMEOUT = 300.0


def live_in_group(pgid, settle=2.0):
    """PIDs still in process group pgid and not zombies, after waiting up
    to `settle` seconds for exiting workers to go."""
    t_end = time.monotonic() + settle
    while True:
        ps = subprocess.run(["ps", "-A", "-o", "pid=,pgid=,stat="],
                            capture_output=True, text=True).stdout
        live = [int(f[0]) for f in (l.split() for l in ps.splitlines())
                if len(f) >= 3 and f[1] == str(pgid) and not f[2].startswith("Z")]
        if not live or time.monotonic() > t_end:
            return live
        time.sleep(0.05)


def run(cmd, cwd, timeout=None):
    timeout = timeout or TIMEOUT
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        out, err = p.communicate()
        rc = "TIMEOUT"
    wall = time.monotonic() - t0
    left = bool(live_in_group(p.pid))
    if left:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
    return dict(rc=rc, wall=wall, out=out.decode("latin-1"),
                err=err.decode("latin-1"), leftovers=left)


def sh(cmd, cwd, log):
    r = subprocess.run(cmd, cwd=cwd, shell=True, stdout=log,
                       stderr=subprocess.STDOUT)
    if r.returncode != 0:
        sys.exit(f"build step failed: {cmd} (in {cwd}); see {log.name}")


def main():
    global TIMEOUT
    ap = argparse.ArgumentParser()
    ap.add_argument("klic")
    ap.add_argument("--suite", choices=["dist", "shm"], default="dist")
    ap.add_argument("--workers", default="1,2,4,8,16")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--test-reps", type=int, default=1)
    ap.add_argument("--nq13-reps", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=TIMEOUT,
                    help="seconds per run before its process group is killed")
    ap.add_argument("--json")
    ap.add_argument("--no-nq14", action="store_true")
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    TIMEOUT = a.timeout
    sys.stdout.reconfigure(line_buffering=True)
    K = os.path.abspath(a.klic)
    tdir = os.path.join(K, "disttest" if a.suite == "dist" else "shmtest")
    mode = "-dp" if a.suite == "dist" else "-shm"
    runopt = ["-I10000"] if a.suite == "dist" else []
    workers = [int(w) for w in a.workers.split(",")]
    cmpdir = os.path.join(tdir, "cmpdir")

    with open(os.path.join(K, f"check_{a.suite}_build.log"), "w") as log:
        if not a.no_build:
            sh("make klicdb.init libklic.db sysupdate.time", tdir, log)
            sh("make NODES=16 PARALLEL=8 all-test-src all-measure-src",
               tdir, log)
            opt = os.path.join(tdir, "opt")
            os.makedirs(opt, exist_ok=True)
            klic = (f"{K}/compiler/klic -K{K}/compiler/kl1cmp "
                    f"-D{K}/compiler/klicdb -X. -I{K}/include -L{K}/runtime")
            for f in ("nqueen.kl1", "rlib.kl1", "nq13.kl1",
                      "klicdb.init", "libklic.db"):
                sh(f"cp ../{f} .", opt, log)
            sh(f"{klic} {mode} -O -o nqueen nqueen.kl1 rlib.kl1", opt, log)
            sh(f"{klic} {mode} -O -o nq13 nq13.kl1", opt, log)
    opt = os.path.join(tdir, "opt")

    results = dict(suite=a.suite, workers=workers, tests=[], nqueen=[],
                   nq13=[], host=os.uname().machine,
                   ncpu=os.cpu_count())
    bad = 0

    def expect(name):
        with open(os.path.join(cmpdir, name), encoding="latin-1") as f:
            return f.read()

    for t in TESTS:
        want = expect(t + ".out")
        for p in workers:
            for i in range(a.test_reps):
                r = run([f"./{t}", f"-p{p}"] + runopt, tdir)
                ok = (r["rc"] == 0 and r["out"] == want
                      and not r["leftovers"])
                bad += not ok
                results["tests"].append(dict(test=t, p=p, rep=i, ok=ok,
                                             rc=r["rc"],
                                             wall=round(r["wall"], 3),
                                             leftovers=r["leftovers"]))
                if not ok:
                    print(f"FAIL {t} -p{p} rep {i}: rc={r['rc']} "
                          f"leftovers={r['leftovers']} out={r['out'][:200]!r}"
                          f" err={r['err'][-300:]!r}")
    # read, throw, unify: two-node tests; the Makefile runs them only at
    # -p2 with 1000 and 2000 (throw, unify with "-e -S"), and their
    # cmpdir answers are empty (they print only to stderr).
    if a.suite == "dist":
        extra = [("read", ["-I10000"]), ("throw", ["-e", "-S", "-I10000"]),
                 ("unify", ["-e", "-S", "-I10000"])]
    else:
        extra = [("read", []), ("throw", []), ("unify", [])]
    for t, opts in extra:
        want = expect(t + ".out")
        for arg in ("1000", "2000"):
            for i in range(a.test_reps):
                r = run([f"./{t}", "-p2"] + opts + [arg], tdir)
                ok = (r["rc"] == 0 and r["out"] == want
                      and not r["leftovers"])
                bad += not ok
                results["tests"].append(dict(test=f"{t} {arg}", p=2, rep=i,
                                             ok=ok, rc=r["rc"],
                                             wall=round(r["wall"], 3),
                                             leftovers=r["leftovers"]))
                if not ok:
                    print(f"FAIL {t} -p2 {arg} rep {i}: rc={r['rc']} "
                          f"out={r['out'][:200]!r} err={r['err'][-300:]!r}")
    ok_t = sum(x["ok"] for x in results["tests"])
    print(f"protocol tests + slife: {ok_t}/{len(results['tests'])} "
          f"match cmpdir ({len(TESTS)} programs x {len(workers)} worker "
          f"counts x {a.test_reps}, plus read/throw/unify at -p2 with "
          f"1000 and 2000 x {a.test_reps})")

    sizes = [12, 13] + ([] if a.no_nq14 else [14])
    for n in sizes:
        want = expect(f"nqueen{n}.out")
        for p in workers:
            for i in range(a.reps):
                load = os.getloadavg()[0]
                r = run(["./nqueen", f"-p{p}"] + runopt + [str(n)], opt)
                ok = (r["rc"] == 0 and r["out"] == want
                      and not r["leftovers"])
                bad += not ok
                m = re.search(r"Response time is (\d+) msec", r["err"])
                results["nqueen"].append(dict(
                    n=n, p=p, rep=i, ok=ok, answer=r["out"].strip(),
                    wall=round(r["wall"], 3),
                    response_ms=int(m.group(1)) if m else None,
                    load1=round(load, 2), leftovers=r["leftovers"]))
                if not ok:
                    print(f"FAIL nqueen {n} -p{p} rep {i}: rc={r['rc']} "
                          f"out={r['out'][:100]!r} err={r['err'][-300:]!r}")
    for p in workers:
        for i in range(a.nq13_reps):
            r = run(["./nq13", f"-p{p}"] + runopt, opt)
            ok = (r["rc"] == 0 and r["out"] == "73712\n"
                  and not r["leftovers"])
            bad += not ok
            results["nq13"].append(dict(p=p, rep=i, ok=ok,
                                        wall=round(r["wall"], 3),
                                        answer=r["out"].strip()))
            if not ok:
                print(f"FAIL nq13.kl1 -p{p} rep {i}: rc={r['rc']} "
                      f"out={r['out'][:100]!r}")

    # table: median wall per (n, p), speedup against p=1
    print(f"\nnqueen (-O), {a.suite}: median wall s over {a.reps} runs "
          f"[min-max], speedup vs -p{workers[0]}; load1 = 1-min load "
          f"average before the runs")
    print(f"{'N':>3} {'-p':>3} {'answer':>8} {'ok':>5} {'median':>8} "
          f"{'range':>15} {'speedup':>8} {'load1':>6}")
    for n in sizes:
        base = None
        for p in workers:
            rs = [x for x in results["nqueen"] if x["n"] == n and x["p"] == p]
            ws = sorted(x["wall"] for x in rs)
            med = ws[len(ws) // 2]
            if base is None:
                base = med
            okc = sum(x["ok"] for x in rs)
            loads = [x["load1"] for x in rs]
            print(f"{n:>3} {p:>3} {rs[0]['answer']:>8} {okc:>2}/{len(rs):<2} "
                  f"{med:8.3f} {ws[0]:7.3f}-{ws[-1]:<7.3f} "
                  f"{base / med:8.2f} {sum(loads) / len(loads):6.1f}")
    for p in workers:
        rs = [x for x in results["nq13"] if x["p"] == p]
        ws = sorted(x["wall"] for x in rs)
        print(f"nq13.kl1 -p{p}: {sum(x['ok'] for x in rs)}/{len(rs)} "
              f"print 73712, median {ws[len(ws) // 2]:.3f}s "
              f"[{ws[0]:.3f}-{ws[-1]:.3f}]")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(results, f, indent=1)
    print("VERDICT", "PASS" if bad == 0 else f"FAIL ({bad} runs)")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
