#!/usr/bin/env python3
"""The native emulator's FEP, and its oracle runner (OURS, multicore_plan.md
S2 / A1).

The machine runs in Rust (ref/native, `pimnative run SNAP --pipe`); the
FEP stays ref/pimm/fep.py, here, on the other end of the binary's
stdin/stdout.  One request a line from the binary, one answer back
(README "The FEP bridge"):

    MAXBUF                                  -> N            fep.MAX_BUFFER
    CMD unit lun cdbhex length dir ticks outhex|-
                                            -> NONE | OK result datahex|-
                                               | FEPERROR text
    IDLE                                    -> 1 | 0        fep.idle()
    DONE {json}                             the run's end (no answer)

Before the run this does what oracle_suite.run_one does to the FEP of a
loaded checkpoint (the program's files served, ifs_sweep's listing and
write files, serve_written) and lockstep_shell.play's prompt branch (the
open_file / list_dir hooks, the typed lines as the script).  After it,
it builds run_one's result dict from the binary's DONE line and the
FEP's log, and judges it with oracle_suite.judge.

    python3 ref/native/fep_bridge.py SNAPDIR OUTDIR [--jobs N] [--budget N]
            [--trace] [--pimm DIR] [--no-run] [NAME ...]

runs the programs (default: the 21 KLIC ones), writes OUTDIR/NAME.json
(run_one's dict, plus `native`: the binary's own numbers) and prints one
line a program: IDENTICAL, or DIFF with the fields that differ from the
pin (docs/oracle_suite_results.json, every judged field but `wall`).
IDENTICAL* is identical but for a STALE text below.  With --pimm DIR (the
output of `oracle_suite.py --run PKL DIR NAME ...`, today's pimm.py), a
program that differs from the pin but not from DIR's run is IDENTICAL+.
--no-run judges OUTDIR as it is.  Exit status 0 only if none is DIFF.
"""
import json
import os
import pickle
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
sys.path.insert(0, PIMM)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import fep as fepm  # noqa: E402
import oracle_suite as OS  # noqa: E402

BINARY = os.environ.get('PIMNATIVE_BIN') or os.path.join(HERE, 'target', 'release', 'pimnative')
SKIP = ('wall', 'cause')  # cause: the pin's, from oracle_suite.EXPECTED, not judged
# A pinned text that today's pimm.py no longer gives: (old, new) in the
# pin's stop and detail.  prio's refusal names a heap address.  The pin
# (64b4b6d9, 2026-12-05) is older than pimm.py 87ec38d5 (2026-12-07) and
# than the PROMPT.pkl in ~/pim-checkpoints (2026-12-09); which of them
# moved the address was not established.  pimm.py at blob 9643c2a9 from
# that PROMPT.pkl gives the new address, and its whole trace and the
# binary's are IDENTICAL (tracediff.py prio, 2026-12-10, 629,446,638
# bytes).  Shown as IDENTICAL*.
STALE = {'prio': ('(6, 3844652127)', '(6, 3848773323)')}


def serve(proc, dev):
    """Answer the binary's requests until DONE; returns its dict."""
    inp, out = proc.stdout, proc.stdin
    while True:
        line = inp.readline()
        if not line:
            raise SystemExit('fep_bridge: the binary ended without DONE (status %s)' % proc.wait())
        line = line.rstrip('\n')
        if line.startswith('DONE '):
            return json.loads(line[5:])
        f = line.split(' ')
        try:
            if f[0] == 'MAXBUF':
                ans = str(dev.MAX_BUFFER)
            elif f[0] == 'IDLE':
                ans = '1' if dev.idle() else '0'
            elif f[0] == 'CMD':
                unit, lun, length, d, ticks = int(f[1]), int(f[2]), int(f[4]), int(f[5]), int(f[6])
                cdb = bytes.fromhex(f[3])
                data = b'' if f[7] == '-' else bytes.fromhex(f[7])
                dev.ticks = ticks
                got = dev.command(unit, lun, cdb, length, d, data)
                if got is None:
                    ans = 'NONE'
                else:
                    ans = 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')
            else:
                raise SystemExit('fep_bridge: request %r' % line[:80])
        except fepm.FepError as e:
            ans = 'FEPERROR %s' % str(e).replace('\n', ' ')
        except SystemExit:
            raise
        except Exception as e:  # what would end pimm.py with a traceback
            ans = 'EXC %s: %s' % (e.__class__.__name__, str(e).replace('\n', ' '))
        out.write(ans + '\n')
        out.flush()


def run_one(snap, name, budget=None, trace=None, inject=None):
    """oracle_suite.run_one with the machine in the binary"""
    import ifs_sweep as sw
    import longrun_ipl as L
    p = OS.PROGRAMS[name]
    with open(os.path.join(snap, 'fep.pkl'), 'rb') as fh:
        dev, _loaded, _info = pickle.load(fh)
    t0 = time.time()
    for fn, data in OS.served(p, inject):
        L.add_home_file(fn, data)
    sw.install_listing()
    sw.install_write_files(dev)
    OS.serve_written(dev)
    log0 = len(dev.log)
    lines = OS.typed(p)
    dev.open_file = L.kernel_file
    dev.list_dir = L.home_listing
    dev.script = [('getl', line) for line in lines]
    cmd = [BINARY, 'run', snap, '--pipe', '--budget', str(budget or p['budget']),
           '--heap-limit', str(sw.HEAP_LIMIT)]     # run_one: m.heap_limit = sw.HEAP_LIMIT
    if trace:
        cmd += ['--trace', trace]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    done = serve(proc, dev)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit('fep_bridge: the binary exited %d' % proc.returncode)
    events = done['events']
    win = ''.join(t for _d, t in dev.log[log0:])
    return dict(name=p['name'], typed=lines, instructions=done['instructions'],
                goal_from=events[-1] if len(events) >= len(lines) else None,
                line_at=events, csp=done['csp'], deadlocks=done['deadlocks'],
                stop=str(done['stop'])[:400], window=win[-300000:], wall=round(time.time() - t0, 1),
                native=dict(run_s=done['run_s'], load_s=done['load_s'], steps=done['steps'],
                            machine_reductions=done['reductions_machine'], gc=done['gc']))


def compare(name, res, pin):
    """the judged fields of res that differ from the pin's"""
    got = OS.judge(res)
    want = dict(pin[name])
    if name in STALE:
        old, new = STALE[name]
        for k in ('stop', 'detail'):
            want[k] = want[k].replace(old, new)
    return [k for k in sorted(set(got) | set(want)) if k not in SKIP and got.get(k) != want.get(k)], got


def main(argv):
    snap, outdir = argv[0], argv[1]
    jobs, budget, trace, names, pimm_dir, run = 2, None, False, [], None, True
    rest = argv[2:]
    while rest:
        a = rest.pop(0)
        if a == '--jobs':
            jobs = int(rest.pop(0))
        elif a == '--budget':
            budget = int(rest.pop(0))
        elif a == '--trace':
            trace = True
        elif a == '--pimm':
            pimm_dir = rest.pop(0)
        elif a == '--no-run':
            run = False
        else:
            names.append(a)
    names = names or [p['name'] for p in OS.SETS['klic']]
    os.makedirs(outdir, exist_ok=True)
    todo, running = list(names) if run else [], {}
    t0 = time.time()
    while todo or running:
        while todo and len(running) < jobs:
            name = todo.pop(0)
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    dest = os.path.join(outdir, name + '.json')
                    res = run_one(snap, name, budget, os.path.join(outdir, name + '.trace') if trace else None)
                    with open(dest + '.tmp', 'w') as fh:
                        json.dump(res, fh)
                    os.rename(dest + '.tmp', dest)
                    code = 0
                except BaseException:
                    import traceback
                    traceback.print_exc()
                finally:
                    sys.stderr.flush()
                    os._exit(code)
            running[pid] = name
        pid, st = os.wait()
        name = running.pop(pid)
        if st != 0:
            print('%-12s FAILED (status %d)' % (name, st), flush=True)
    pin = OS.load_pin()
    bad = fresh = 0
    for name in names:
        path = os.path.join(outdir, name + '.json')
        if not os.path.exists(path):
            bad += 1
            continue
        with open(path) as fh:
            res = json.load(fh)
        diff, got = compare(name, res, pin)
        label = ('IDENTICAL*' if name in STALE else 'IDENTICAL') if not diff else 'DIFF'
        mine = os.path.join(pimm_dir, name + '.json') if pimm_dir else None
        if diff and mine and os.path.exists(mine):
            # not the pin's, but today's pimm.py's (oracle_suite --run DIR)
            with open(mine) as fh:
                want = OS.judge(json.load(fh))
            if not [k for k in want if k not in SKIP and want[k] != got.get(k)]:
                label, diff = 'IDENTICAL+', []
                fresh += 1
        nat = res['native']
        print('%-12s %-10s %-20s %11d instr %9s red  %6.1f s  %s' % (
            name, label, got['outcome'], got['instructions'],
            got['reductions'], nat['run_s'],
            '' if not diff else 'fields %s; stop %r (pin %r)' % (','.join(diff), res['stop'][:120],
                                                               pin[name]['stop'][:120])), flush=True)
        bad += bool(diff)
    print('fep_bridge: %d of %d IDENTICAL (%d of them to pimm.py today, not the pin) in %.0f s, %d at a time'
          % (len(names) - bad, len(names), fresh, time.time() - t0, jobs))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
