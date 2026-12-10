#!/usr/bin/env python3
"""Lockstep of the native N-PE System against pimm_pe.py: the first line
where their traces differ (OURS, multicore_plan.md S3).

    pypy3 ref/native/pe_tracediff.py LINK.pkl N OUTDIR [--app sample9|qsort] [--quota Q]
                                     [--context K] [--keep]
    pypy3 ref/native/pe_tracediff.py --check NAME OUTDIR [--context K] [--keep]

boots PIMOS on N PEs as m5_boot.boot does (M5_CACHE: the slim machine),
with APP's lines typed if given, twice: on pimm_pe.py (each PE's trace
sink writing every line, docs/pimm_semantics.md "Trace") and on the
native System (pimnative serve's TRACE).  Each line is written as
"k LINE", k the PE that made it, in the order the System made them: the
round-robin is one thread, so the two files are comparable line for
line.  Both go to OUTDIR (py.trace, rs.trace); the first differing line
is printed with K lines before it and every PE's instruction count
there.  Identical traces are deleted unless --keep (some 75 bytes an
instruction: 320 MB for N=2 to today's stop at 7.5M instructions).

--check NAME runs ref/pimm/NAME.py (m1_gc, m2_read, m3_gc, m4_shoen)
both ways instead, every PE of every System it makes traced, a line
after "S.k " (S the System's number in the run); the Python side's
writes between runs (a bench's pokes, its collections) are in both
files, in order: the file is flushed before each native run.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))


class PeSink:
    """every line of one PE, after its number"""

    def __init__(self, f, k):
        self.f, self.prefix = f, '%s ' % k
        self.instructions = 0

    def append(self, line):
        self.f.write(self.prefix)
        self.f.write(line)
        self.f.write('\n')
        if line[0] == 'I':
            self.instructions += 1

    def many(self, letter, n):
        raise AssertionError('a full sink is not terse')

    def native(self, pj):     # pe_native: the native side counts
        self.instructions += pj['instructions']


def boot(side, link, n, app, quota, path):
    import m5_boot as m5
    import pimm
    import pimm_pe
    import fep as fepm
    import longrun_ipl as lr
    if side == 'rs':
        import pe_native
        pe_native.install()
    blob, loaded, _info = m5.slim(link)
    lines = m5.APPS[app] if app else []
    f = open(path, 'w', buffering=1 << 22)
    s = pimm_pe.System(blob, n)
    for pe in s.pes:
        pe.ahead = True
        pe.tr = PeSink(f, pe.pe)     # the events made before the first run, on either side
    b = s.pes[m5.BOOT]
    im = b.im
    boot_info = b.new_var()
    b.argv[1], b.argv[2] = pimm.marked(loaded), pimm.marked(boot_info)
    b.record(pimm.READY, pimm.predicate(im, 'top', 'go_pimos1/2'), b.argv[1:3])
    b.spawn(pimm.predicate(im, 'ipl', 'make_boot_info/1'), [boot_info])
    dev = b.fep = fepm.Fep(lr.kernel_file, getb_unit=2, lines=list(lines), list_dir=lr.home_listing)
    t0 = time.time()
    if side == 'rs':
        f.close()
        pe_native.trace(s, path)
        stop = pe_native.drive(s, dev, quota)
    else:
        import m6_mgtpn as m6
        stop = m6.drive(s, dev, quota)       # m5_boot.boot's loop
        f.close()
    print('%s: %.1f s, instructions %r, stop %s' % (side, time.time() - t0, [pe.tr.instructions for pe in s.pes],
                                                   stop[:120]))


def first_difference(a, b, context):
    count = {}
    back = []
    with open(a) as fa, open(b) as fb:
        k = 0
        while True:
            x, y = fa.readline(), fb.readline()
            k += 1
            if x != y:
                return k, back, x, y, count
            if not x:
                return None, back, x, y, count
            pe, _, rest = x.partition(' ')
            if rest.startswith('I'):
                count[pe] = count.get(pe, 0) + 1
            back.append(x)
            if len(back) > context:
                back.pop(0)


def check(side, name, path):
    """ref/pimm/NAME.py run with every PE of every System it makes
    traced; a System's lines after 'S.k ' (S its number in the run)"""
    import pimm_pe
    if side == 'rs':
        import pe_native
        pe_native.install()
    f = open(path, 'a', buffering=1 << 22)
    init0 = pimm_pe.System.__init__
    count = [0]

    def init(self, machine, n):
        init0(self, machine, n)
        k = count[0]
        count[0] += 1
        for pe in self.pes:
            pe.tr = PeSink(f, '%d.%d' % (k, pe.pe))
        if side == 'rs':
            f.flush()
            pe_native.trace(self, path, '%d.' % k)
    pimm_pe.System.__init__ = init
    if side == 'rs':
        pe_native.BEFORE_RUN.append(f.flush)
    mod = __import__(name)
    out = sys.stdout
    sys.stdout = open(os.devnull, 'w')
    try:
        code = mod.main([name + '.py'])
    finally:
        sys.stdout = out
    f.close()
    print('%s: %s exit %s, %d Systems' % (side, name, code, count[0]))


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    if argv[1] == '--side':
        boot(argv[2], argv[3], int(argv[4]), argv[5] if argv[5] != '-' else None, int(argv[6]), argv[7])
        return 0
    if argv[1] == '--check-side':
        check(argv[2], argv[3], argv[4])
        return 0

    def opt(flag, default):
        return argv[argv.index(flag) + 1] if flag in argv else default
    context = int(opt('--context', 5))
    if argv[1] == '--check':
        name, out = argv[2], argv[3]
        what = name
        sides = [[sys.executable, __file__, '--check-side', side, name] for side in ('py', 'rs')]
    else:
        link, n, out = argv[1], int(argv[2]), argv[3]
        app, quota = opt('--app', '-'), int(opt('--quota', 1000000))
        what = 'N=%d app %s' % (n, app)
        sides = [[sys.executable, __file__, '--side', side, link, str(n), app, str(quota)] for side in ('py', 'rs')]
    os.makedirs(out, exist_ok=True)
    py, rs = os.path.join(out, 'py.trace'), os.path.join(out, 'rs.trace')
    for p in (py, rs):
        if os.path.exists(p):
            os.remove(p)
    procs = [subprocess.Popen(cmd + [p]) for cmd, p in zip(sides, (py, rs))]
    if any(p.wait() for p in procs):
        print('pe_tracediff: a side failed')
        return 1
    k, back, x, y, count = first_difference(py, rs, context)
    if k is None:
        print('pe_tracediff: %s: IDENTICAL, %d instructions; per PE %r' % (what, sum(count.values()), count))
        if '--keep' not in argv:
            os.remove(py)
            os.remove(rs)
        return 0
    print('pe_tracediff: %s: first difference at line %d, instructions per PE so far %r' % (what, k, count))
    for line in back:
        print('   ', line.rstrip('\n')[:200])
    print('  py:', x.rstrip('\n')[:300])
    print('  rs:', y.rstrip('\n')[:300])
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
