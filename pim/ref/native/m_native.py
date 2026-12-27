#!/usr/bin/env python3
"""A pimm_pe.py rung check run with the native System (OURS, S3).

    python3 ref/native/m_native.py NAME [ARGS ...]     NAME: m1_gc, m2_read, m3_gc, m4_shoen, m5_boot, m6_mgtpn, s0_nq
    python3 ref/native/m_native.py --diff NAME OUTDIR  both ways, stdout compared byte for byte

The check is ref/pimm/NAME.py itself, unchanged (for m5_boot and
m6_mgtpn, their drive loop is run natively: pe_native.patch_m5/m6): pe_native.install()
puts the native System behind pimm_pe.System.run, and NAME.main runs.
Its stdout is the check's; the run's counts (native runs, cells sent
each way, native seconds) go to stderr.  --diff runs NAME on pimm_pe.py
and on the native System (two processes) and compares their stdout:
`IDENTICAL` or the first differing line.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(name, args):
    """NAME.main on the native System, in a run-scoped PE_NATIVE_TMP (a
    directory of its own under the one given or the system's) removed at
    the end, so that what a killed fork left goes too (S5)"""
    import shutil
    import signal
    import tempfile
    root = tempfile.mkdtemp(prefix='m_native_', dir=os.environ.get('PE_NATIVE_TMP') or None)
    os.environ['PE_NATIVE_TMP'] = root
    pid = os.getpid()

    def term(_sig, _frm):
        raise SystemExit(143)
    signal.signal(signal.SIGTERM, term)
    try:
        return run1(name, args)
    finally:
        if os.getpid() == pid:
            import pe_native
            pe_native._close()
            shutil.rmtree(root, ignore_errors=True)


def run1(name, args):
    import pe_native
    pe_native.install()
    sys.path.insert(0, pe_native.PIMM)
    mod = __import__(name)
    if name == 'm5_boot':
        pe_native.patch_m5(mod)
    elif name == 'm6_mgtpn':
        pe_native.patch_m6(mod)
    elif name == 's0_nq':
        pe_native.patch_s0(mod)
    t0 = time.time()
    code = mod.main([name + '.py'] + args)
    sys.stdout.flush()
    s = pe_native.STATS
    print('m_native: %s: %d native runs (%.1f s native), %d puts, cells put %d, got %d; %.1f s wall' % (
        name, s['runs'], s['native_s'], s['puts'], s['put_cells'], s['get_cells'], time.time() - t0),
        file=sys.stderr)
    return code


def diff(name, out, py='python3'):
    os.makedirs(out, exist_ok=True)
    pimm = os.path.join(HERE, '..', 'pimm', name + '.py')
    t0 = time.time()
    a = subprocess.Popen([py, pimm], stdout=open(os.path.join(out, name + '.py.out'), 'w'),
                         stderr=open(os.path.join(out, name + '.py.err'), 'w'))
    b = subprocess.Popen([py, __file__, name], stdout=open(os.path.join(out, name + '.rs.out'), 'w'),
                         stderr=open(os.path.join(out, name + '.rs.err'), 'w'))
    ra, rb = a.wait(), b.wait()
    if ra < 0 or rb < 0:        # killed (memory: m4_shoen's two sides want 12 GB): nothing was compared
        print('m_native: %s NOT COMPARED, a side was killed (exit %d / %d)' % (name, ra, rb))
        return 1
    with open(os.path.join(out, name + '.py.out')) as f:
        la = f.read().split('\n')
    with open(os.path.join(out, name + '.rs.out')) as f:
        lb = f.read().split('\n')
    if la == lb and ra == rb:
        print('m_native: %s IDENTICAL (%d lines, exit %d; %.0f s)' % (name, len(la) - 1, ra, time.time() - t0))
        return 0
    for k, (x, y) in enumerate(zip(la + [None] * len(lb), lb + [None] * len(la))):
        if x != y:
            print('m_native: %s DIFFERS at line %d (exit %d / %d)\n  pimm_pe: %r\n  native:  %r' % (
                name, k + 1, ra, rb, (x or '')[:300], (y or '')[:300]))
            return 1
    print('m_native: %s DIFFERS in exit status only (%d / %d)' % (name, ra, rb))
    return 1


if __name__ == '__main__':
    if sys.argv[1] == '--diff':
        sys.exit(diff(sys.argv[2], sys.argv[3]))
    sys.exit(run(sys.argv[1], sys.argv[2:]))
