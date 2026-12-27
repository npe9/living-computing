#!/usr/bin/env python3
"""The IFS sweep's rows on the native emulator (OURS, 2026-12-27).

    python3 -I ref/native/ifs_native.py --run SNAPDIR DIR [--jobs J] [--budget N] [NAME ...]
        each run row (default: every row that is run and is not
        NEEDS-SIMPOS) on ONE PE, from the shell's prompt, as
        ref/pimm/ifs_sweep.py --run plays it: the same files, services,
        typed lines and collector limit (ifs_sweep.setup_row), the
        machine in Rust (`pimnative run --pipe`), the FEP here
        (fep_bridge.serve).  SNAPDIR is export_image.py's of the sweep's
        PROMPT.pkl, so a run is the model's instruction for instruction.
        DIR/NAME.json is ifs_sweep's result dict and `native` (seconds,
        collections), so ifs_sweep --report/--summary/--markdown read it
        A row's `pes` (ifs_rows.py: the PEs its documentation or its query
        asks for) is not used here
    python3 -I ref/native/ifs_native.py --pes DIR [--n N] [--timeout S] [--heap CELLS] [--det SEED] [NAME ...]
        rows on N PE threads (default: each row that names `pes`, on those),
        PIMOS booted on them as demo.py does (M5_CACHE names slim.pkl),
        then the row's lines; one row at a time (memory).  The result has
        `pes` (reductions and collections a PE, the messages).  --det 1:
        the deterministic round-robin on one thread; above 1, a schedule
        randomized by that seed
    python3 -I ref/native/ifs_native.py --compare DIR [NAME ...]
        DIR's one-PE runs against the committed summary
        (docs/ifs_sweep_results.json, ref/pimm's runs): instructions,
        stop, window end, written files.  Exit 1 if a row differs whose
        committed run was made with the same budget
"""
import json
import os
import pickle
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
for p in (os.path.join(HERE, '..', '..', 'asm'), PIMM, HERE):
    sys.path.insert(0, p)

PES_HEAP = 24 * 2 ** 20     # a PE's collector limit, cells (m6_mgtpn's), where a row names none


def run_one(snap, dest, name, budget):
    import fep_bridge as fb
    import ifs_sweep as sw
    import longrun_ipl as L
    import pimm
    row = dict(sw.ROWS[name])
    if budget:
        row['budget'] = budget
    with open(os.path.join(snap, 'fep.pkl'), 'rb') as fh:
        dev, _loaded, _info = pickle.load(fh)
    t0 = time.time()
    served, typed = sw.setup_row(dev, row)
    log0 = len(dev.log)
    # lockstep_shell.play's prompt branch
    dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
    dev.script = [('getl', line) for line in typed]
    proc = subprocess.Popen([fb.BINARY, 'run', snap, '--pipe', '--budget', str(row.get('budget', 50_000_000)),
                             '--heap-limit', str(row.get('heap_limit', sw.ROW_HEAP_LIMIT)),
                             '--heap-insurance', str(row.get('heap_insurance', pimm.HEAP_INSURANCE))],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    done = fb.serve(proc, dev)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit('ifs_native: the binary exited %d' % proc.returncode)
    res = sw.row_result(row, served, typed, done['instructions'], done['stop'], dev, log0)
    res['native'] = dict(run_s=done['run_s'], wall=round(time.time() - t0, 1), gc=len(done['gc']),
                         reductions=done['reductions_machine'], budget=row.get('budget', 50_000_000))
    save(dest, res)


def run_pes(dest, name, n, timeout, heap, det):
    if det:
        # one thread, the round-robin; its schedule randomized by the seed
        # DET when that is above 1 (pe_native.put)
        os.environ.pop('PE_NATIVE_THREADS', None)
        if det > 1:
            os.environ['PE_NATIVE_SEED'] = str(det)
    else:
        os.environ['PE_NATIVE_THREADS'] = '1'
    import gc
    import threading
    import demo
    import ifs_sweep as sw
    import m5_boot as m5
    import pe_native
    import pimm
    pe_native.install()
    blob, loaded, _info = m5.slim('none')
    row = sw.ROWS[name]
    # the collection asked for a quarter of the limit before it: a compile's
    # goal can copy more than VPIM's 4,096 cells (rodin_run on 8 PEs, `past
    # the heap limit` with no collection made, OBSERVED; ifs_sweep.run_row)
    pimm.Machine.heap_insurance = row.get('heap_insurance', heap // 4)     # as heap_limit, demo.Demo
    t0 = time.time()
    d = demo.Demo(blob, loaded, n, 1000000, heap)
    # the machines are the server's now (demo.py: nothing here reads the
    # Python ones after the put): 0.19 GB a PE given back
    for pe in d.s.pes:
        pe.mem.clear()
    gc.collect()
    text, _r = d.go([])
    assert text.endswith('Shell>> '), text[-200:]
    base = d.last
    # setup_row wraps longrun_ipl's functions; the Fep holds the old ones
    import longrun_ipl as L
    served, typed = sw.setup_row(d.dev, row)
    d.dev.open_file, d.dev.list_dir = L.kernel_file, L.home_listing
    log0 = len(d.dev.log)
    timer = threading.Timer(timeout, d.srv.proc.kill)
    timer.daemon = True
    timer.start()
    r = None
    try:
        _text, r = d.go(typed)
        stop = r['stop'] if r['exc'] is None else {'Unimplemented': 'refused: %s', 'Fail': 'Fail %s'}.get(
            r['exc'][0], r['exc'][0] + ': %s') % r['exc'][1]
    except (RuntimeError, BrokenPipeError) as e:
        stop = 'BUDGET: %d s of wall time spent' % timeout if time.time() - t0 >= timeout \
            else 'RuntimeError: %s' % e
    timer.cancel()
    res = sw.row_result(row, served, typed, sum(r['d_instructions']) if r else 0, stop, d.dev, log0)
    res['pes'] = dict(n=n, heap=heap, det=det, wall=round(time.time() - t0, 1))
    if r:
        res['pes'].update(secs=r['secs'], reductions=r['d_reductions'], collections=r['d_collections'],
                          waiting=sum(r['nsusp']), waiting_boot=sum(base['nsusp']), sent=r['d_sent'],
                          anomalies=r['d_anomalies'], anomalies_first=r['anomalies_first'])
    save(dest, res)


def save(dest, res):
    with open(dest + '.tmp', 'w') as fh:
        json.dump(res, fh)
    os.rename(dest + '.tmp', dest)


def drive(cmds, jobs):
    """[(name, argv)] run, `jobs` at a time, each in its own process"""
    running, bad, t0 = {}, [], time.time()
    cmds = list(cmds)
    while cmds or running:
        while cmds and len(running) < jobs:
            name, argv = cmds.pop(0)
            running[name] = subprocess.Popen([sys.executable, '-I', os.path.abspath(__file__)] + argv)
        time.sleep(0.5)
        for name, p in list(running.items()):
            if p.poll() is not None:
                del running[name]
                if p.returncode:
                    bad.append(name)
                print('%6.0fs %s %s' % (time.time() - t0, name, 'ok' if not p.returncode else
                                        'FAILED %d' % p.returncode), flush=True)
    return bad


def compare(outdir, names):
    import ifs_sweep as sw
    pinned = sw.load_results(sw.SUMMARY)
    mine = sw.load_results(outdir)
    bad = same = 0
    for name in names or mine:
        a, b = mine[name], pinned.get(name)
        if b is None:
            print('%-18s not in the summary' % name)
            continue
        diff = [k for k in ('instructions', 'stop', 'window', 'written', 'errors') if a[k] != b[k]]
        # a budget changed since: only a run that ends inside both is comparable
        cut = 'BUDGET' in a['stop'] or 'BUDGET' in b['stop']
        label = 'IDENTICAL' if not diff else 'other budget' if cut else 'DIFFERS'
        same += not diff
        bad += label == 'DIFFERS'
        print('%-18s %-13s %s' % (name, label, '' if not diff else '%s: %d %r, was %d %r' % (
            ','.join(diff), a['instructions'], a['stop'][:80], b['instructions'], b['stop'][:80])))
    print('ifs_native compare: %d identical, %d differ' % (same, bad))
    return 1 if bad else 0


def main(a):
    def opt(flag, default):
        if flag in a:
            i = a.index(flag)
            v = a[i + 1]
            del a[i:i + 2]
            return type(default)(v)
        return default
    if a[:1] == ['--one']:
        run_one(a[1], a[2], a[3], int(a[4]))
        return 0
    if a[:1] == ['--one-pes']:
        run_pes(a[1], a[2], int(a[3]), int(a[4]), int(a[5]), int(a[6]))
        return 0
    if a[:1] == ['--compare']:
        return compare(a[1], a[2:])
    if a[:1] not in (['--run'], ['--pes']):
        print(__doc__)
        return 2
    import ifs_sweep as sw
    jobs, budget = opt('--jobs', 2), opt('--budget', 0)
    n, timeout, heap, det = opt('--n', 0), opt('--timeout', 1800), opt('--heap', 0), opt('--det', 0)
    if a[0] == '--run':
        snap, outdir, names = a[1], a[2], a[3:]
        names = names or [x for x, r in sw.ROWS.items() if 'static' not in r and r.get('needs') != 'simpos']
        cmds = [(x, ['--one', snap, os.path.join(outdir, x + '.json'), x, str(budget)]) for x in names]
    else:
        outdir, names, jobs = a[1], a[2:] or [x for x, r in sw.ROWS.items() if 'pes' in r], 1
        cmds = [(x, ['--one-pes', os.path.join(outdir, x + '.json'), x, str(n or sw.ROWS[x]['pes']),
                     str(timeout), str(heap or sw.ROWS[x].get('pes_heap', PES_HEAP)), str(det)]) for x in names]
    unknown = [x for x in names if x not in sw.ROWS]
    if unknown:
        raise SystemExit('ifs_native: no such row: %s' % ', '.join(unknown))
    os.makedirs(outdir, exist_ok=True)
    return 1 if drive(cmds, jobs) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
