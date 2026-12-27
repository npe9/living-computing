#!/usr/bin/env python3
"""ifs_uncovered.py: the rows of ref/pimm/ifs_rows_uncovered.py (the PIMOS
entries ref/pimm/ifs_sweep.py never had, docs/apps_plan.md 5, and the
FGCS'92 benchmark programs) run on the native emulator, several PEs.
OURS, the runner; the archives' files are served as held.

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/ifs_uncovered.py \\
        --run OUTDIR [--n N] ROW ...      one process per row, one after another
    python3 -I ref/native/ifs_uncovered.py --check       (no checkpoint; ~2 s)
    python3 -I ref/native/ifs_uncovered.py --summary OUTDIR   merge into the summary
    python3 -I ref/native/ifs_uncovered.py --markdown    write docs/ifs_uncovered.md
    python3 -I ref/native/ifs_uncovered.py --list

A row is run as ifs_sweep.run_row runs one: its files served by
ifs_sweep.serve, its lines typed at `Shell>> ` (each line one GO, the
System driven until nothing is left to run and the FEP idle), its window
classified by ifs_sweep.classify (the same outcome vocabulary).  A row's
extra keys: n (PEs, default 4), heap (cells a PE), timeout (seconds of
the whole run; past it the stop is `BUDGET`), ours (files of our own
served beside the archive's: {home name: path under pim/}), fidelity.

--check: every printed oracle found in the document its citation names,
the committed summary (docs/ifs_uncovered_results.json) classified as
PINNED, docs/ifs_uncovered.md as --markdown writes it, and injections
into the summary that must be caught (OBSERVED: see `injections`).
"""
import copy
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))

import ifs_sweep as sw                              # noqa: E402
from ifs_rows_uncovered import ROWS, PINNED, ABSENT  # noqa: E402

SUMMARY = os.path.join(PIM, 'docs', 'ifs_uncovered_results.json')
PAGE = os.path.join(PIM, 'docs', 'ifs_uncovered.md')
HEAP = 24_000_000           # cells a PE, m6_mgtpn.HEAP_LIMIT's


CREATE_SOCKET, CONNECT = 801, 805       # pimos.vmac:106, 111


def install_socket(f):
    """A TCP server that takes a connection and what is sent, for a row
    that names one (`socket`): fep#create_socket (801), connect (805),
    then the socket's putb {String, Size}, flush, close, abort and free,
    each answered {Id, 1} (bios/fep_module/soc_dvc.kl1 24, 283, 327, 345;
    docs/fep_services.md 2.7).  What is sent is returned as
    written['socket ADDRESS'].  Nothing is ever received.  OURS, this
    runner's only: gavtool (IFS 94) itself is a Motif program for a Sun"""
    import fep as fepm
    orig, socks = f.request, {}
    f.sent = {}

    def request(dev, msg):
        cmd = msg[0]
        if cmd == CREATE_SOCKET and len(msg) == 4 and not f.known(dev):
            socks[dev] = None
            return [fepm.NORMAL]
        if dev in socks:
            if cmd == CONNECT and len(msg) == 2:
                socks[dev] = 'socket %r' % (msg[1],)
                f.sent[socks[dev]] = b''
                return [fepm.NORMAL]
            if cmd == fepm.PUTB and len(msg) == 3 and socks[dev]:
                f.sent[socks[dev]] += msg[1][:msg[2]]
                return [fepm.NORMAL]
            if cmd in (fepm.FLUSH, fepm.CLOSE) and len(msg) == 1:
                return [fepm.NORMAL]
            if cmd == fepm.ABORT and len(msg) == 1:
                return None         # no reply to an idle device's 70 (fep_services.md 6.7)
            raise fepm.FepError('socket %d: request %r' % (dev, msg))
        return orig(dev, msg)
    f.request = request


DEADLOCK = re.compile(r'\*\*\* Deadlock occurred.*')


def classify(row, res):
    """ifs_sweep.classify, and the Listener's report of a deadlocked goal
    (debugger/listener/exception.kl1; the batch collection finds it,
    ref/native/README.md "The batch GC's deadlock reports") a stop: the
    sweep's rule reads ref/pimm runs, which never had one"""
    o, first = sw.classify(row, res)
    m = DEADLOCK.search(res['window'])
    if m and first in ('-', 'budget'):
        goal = re.search(r'Goal> .*', res['window'][m.start():])
        return 'STOPS', 'failure: %s %s' % (m.group(0), goal.group(0) if goal else '')
    return o, first


def sweep_stop(r):
    """the server's stop in the words ifs_sweep.classify reads: a model
    refusal `refused: ..`, a FEP refusal `FepError: ..`"""
    import demo
    exc = r.get('exc')
    if exc:
        kind, what = (list(exc) + [''])[:2]
        return ('refused: %s' if kind == 'Unimplemented' else kind + ': %s') % what
    return demo.stop_of(r)


def run_row(name, out, n=None):
    """one row in this process, its result written to OUT/NAME.json"""
    import demo
    import longrun_ipl as lr
    import m5_boot as m5
    import pe_native
    row = dict(ROWS[name], name=name)
    n = n or row.get('n', 4)
    os.environ['PE_NATIVE_THREADS'] = '1'
    pe_native.install()
    blob, loaded, _info = m5.slim(os.path.expanduser('~/pim-checkpoints/LINK.pkl'))
    served = sw.serve(row) if row.get('serve') else []
    for home, path in sorted(row.get('ours', {}).items()):
        with open(os.path.join(PIM, path), 'rb') as f:
            lr.add_home_file(home, f.read())
        served.append(home)
    if row.get('port'):         # a port of ours: the archive's files edited (its module says how)
        import importlib
        for home, raw in sorted(importlib.import_module(row['port']).files(sw.archive(row['archive'])).items()):
            lr.add_home_file(home, sw.jis_to_euc(raw))
            served.append(home)
    for pat in row.get('binary', ()):       # an object of another machine's format, byte for byte
        for m, raw in sorted(sw.archive(row['archive']).items()):
            if re.search(pat, m):
                sw.serve_binary(os.path.basename(m), raw)
                served.append(os.path.basename(m))
    sw.install_listing()
    d = demo.Demo(blob, loaded, n, 1000000, row.get('heap', HEAP),
                  home=os.path.join(os.environ['PE_NATIVE_TMP'], 'home'))
    if row.get('socket'):
        install_socket(d.dev)
    kl1 = ','.join('"%s"' % x[:-4] for x in sorted(served) if x.endswith('.kl1'))
    typed = []
    for t in row['typed']:
        m = re.match(r'^\{TAKE (.+)\}$', t)
        typed += sw.expand_take(m.group(1)) if m else [t.replace('{KL1}', kl1)]
    win, stop, steps = '', '', []
    instr = red = 0
    result = {}

    def save(stop):
        result.update(name=name, n=n, served=served, typed=typed, stop=stop[:400], window=win[-200000:],
                      instructions=instr, reductions=red, steps=steps,
                      written={k: v.decode('latin-1')[-200000:] for k, v in getattr(d.dev, 'sent', {}).items()})
        with open(os.path.join(out, name + '.json'), 'w') as f:
            json.dump(result, f)
    for line in [None] + typed:
        t0 = time.time()
        text, r = d.go([] if line is None else [line])
        stop = sweep_stop(r)
        con = demo.console_lines(r, d.s.pes[0].im)
        win += text + ''.join('\n' + c for c in con)
        instr += sum(r['d_instructions'])
        red += sum(r['d_reductions'])
        steps.append(dict(line=line or '(boot)', secs=round(time.time() - t0, 3), reductions=r['d_reductions']))
        if r['d_anomalies']:
            stop = 'anomaly: %r' % (r['anomalies_first'],)
        print('%8.2fs %12d  %s' % (time.time() - t0, sum(r['d_reductions']), line or '(boot)'), flush=True)
        save('BUDGET: the runner timeout, typed %r' % line)     # what stands if we are killed in the next line
        if not stop.startswith('nothing left'):
            break
    save(stop)


def run(argv):
    def term(_sig, _frm):
        raise SystemExit(143)
    signal.signal(signal.SIGTERM, term)
    out, n, names = argv[0], None, []
    rest = argv[1:]
    while rest:
        a = rest.pop(0)
        if a == '--n':
            n = int(rest.pop(0))
        else:
            names.append(a)
    os.makedirs(out, exist_ok=True)
    for name in names or list(ROWS):
        with tempfile.TemporaryDirectory(prefix='pim_unc_') as root:
            env = dict(os.environ, PE_NATIVE_TMP=root)
            cmd = [sys.executable, os.path.abspath(__file__), '--one', name, out] + ([str(n)] if n else [])
            p = subprocess.Popen(cmd, env=env, start_new_session=True)
            try:
                p.wait(ROWS[name].get('timeout', 600))
            except subprocess.TimeoutExpired:
                pass
            finally:                    # a SIGTERM to the runner too (main)
                if p.poll() is None:
                    os.killpg(p.pid, 9)     # the group this runner made: the row and its server
                    p.wait()
        with open(os.path.join(out, name + '.json')) as f:
            print('%-16s %s' % (name, classify(ROWS[name], json.load(f))), flush=True)
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--one']:
        run_row(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else None)
        import pe_native
        pe_native._close()
        sys.exit(0)
    if sys.argv[1:2] == ['--run']:
        sys.exit(run(sys.argv[2:]))
    print(__doc__)
    sys.exit(2)
