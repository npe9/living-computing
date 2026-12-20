#!/usr/bin/env python3
"""F5, third batch: the Bluespec PU in lockstep with ref/pu on SEGMENTS of the
counted boot, started from f4_ckpt's checkpoints (docs/pu_fast_plan.md F5).

u4_lockstep's f4_boot run covers the first 10000 instructions of ipl:boot/0;
the boot to `Shell>> ` is 200,226,415.  Here a segment is WINDOW instructions
from a checkpoint (or from an instruction the checkpoint before it is run on
to, unrecorded): the checkpoint's whole PU state and memory are the bench's
initial state, then ref/pu's counted loop (f4_count.loop, pimf and the
device events with it) is recorded exactly as u4_lockstep records a run (the
pokes are the S stage's set-up and the devices' writes), and every
microcycle record is compared as text.

The default set: one segment at every checkpoint (1M apart, 100000 in the
millions 0, 191, 199, 200), and one at the first execution of every held
word the boot runs (f4_ckpt's firstq) that those segments did not execute,
so that at the end every one of the boot's 5049 distinct held words has run
on the Bluespec PU against ref/pu.

  pypy3 ref/pu/f5_segments.py [--jobs N] [--window W] [START ...]

needs the checkpoint set (pypy3 ref/pu/f4_count.py --boot) and a built bench
(bsv/run_pu_lockstep.sh, or PU_LOCKSTEP_OBJ); about 20 minutes with 4 jobs.
Work files go to build/f5_seg/ (gitignored) and are removed as it goes.
"""
import array
import copy
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import u4_lockstep as U4  # noqa: E402
import pu as PU  # noqa: E402

OBJ = os.path.abspath(os.environ.get('PU_LOCKSTEP_OBJ') or os.path.join(PIM, 'build', 'pu', 'obj'))
WORK = os.path.join(PIM, 'build', 'f5_seg')
WINDOW = 2000
_F = [None]


def counted():
    """f4_count with its start made (the families applied) and the recorder
    installed over it"""
    if _F[0] is None:
        import f4_count as F
        U4.LABEL[0] = '-'               # the start's own PUs are not played
        F.start(F.BOOT_ENTRY)
        U4.install()
        U4.FRESH[0] = None
        PU.PU()                         # (a fresh PU's snapshot: the bench's RESET state)
        del U4.RECS[:]
        _F[0] = F
    return _F[0]


def write_mem(path, mem):
    """the memory as PimKl1PuMem.c's pu_mem_load reads it"""
    out = array.array('Q')
    for a, v in mem.items():
        k, t, x = U4.kind(v)
        out.append(U4.bench_addr(a))
        out.append(k << 40 | t << 32 | x)
    with open(path, 'wb') as f:
        out.tofile(f)


def attach(p, label):
    """a recorder on an unpickled PU (no __init__, no __deepcopy__): its whole
    state is the run's initial state, the memory through mem.bin"""
    p.mem = U4.JDict(p.mem)
    r = U4.Rec(p, label)
    r.base = copy.deepcopy(U4.FRESH[0])
    p._ls = r
    return r


def record(start, window):
    """-> (Rec, checkpoint used, words fast-forwarded, loop's out)"""
    F = counted()
    import f4_ckpt as CK
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY), check=False)
    frm = max([n for n in man['saved'] if n <= start] or [0])
    if frm:
        ck = CK.load(F.BOOT_ENTRY, frm)
        p, m = ck['p'], ck['m']
        F.events_restore(ck['events'])
        out0 = ck['out']
        p._ls = U4.Rec(p, '-')          # unrecorded (cut) while it fast-forwards
        p._ls.cut = ('-', '-')
        p.mem = U4.JDict(p.mem)
    else:
        p, m = F.start(F.BOOT_ENTRY)
        out0 = None
        p._ls.cut = ('-', '-')
    ff = 0
    if start > frm:
        o = F.loop(p, m, start, idle=F.BOOT_ENTRY, out0=out0, pcs=False)
        assert o['matched'] == start, (start, o['stop'])
        ff = o['words'] - (out0 or {'words': 0})['words']
        out0 = o
    r = attach(p, 'seg%09d' % start)
    d = os.path.join(WORK, r.label, 'build', 'pu')
    shutil.rmtree(os.path.join(WORK, r.label), ignore_errors=True)
    os.makedirs(d)
    write_mem(os.path.join(d, 'mem.bin'), p.mem)
    o = F.loop(p, m, start + window, idle=F.BOOT_ENTRY, out0=out0, pcs=False)
    U4.finish(r)
    return r, d, frm, ff, o


def play(r, d):
    """the bench on one recorded segment -> (words matched, stops, the first
    difference or None, the distinct words)"""
    for n in ('wcs.hex', 'tgt.hex'):
        os.symlink(os.path.join(PIM, 'build', 'pu', n), os.path.join(d, n))
    with open(os.path.join(d, 'script.hex'), 'w') as f:
        for w in [U4.word('RESET', 0), U4.word('LOADMEM')] + r.words + [U4.word('END')]:
            f.write('%016x\n' % w)
    cwd = os.path.dirname(os.path.dirname(d))
    got, k, why, stops, words = None, 0, None, 0, set()
    with open(os.path.join(cwd, 'err'), 'w') as err:
        q = subprocess.Popen([os.path.join(OBJ, 'sim_pu')], cwd=cwd, stdout=subprocess.PIPE, stderr=err,
                             universal_newlines=True)
        for got in q.stdout:
            if got[:2] not in ('W ', 'X '):
                continue
            got = got.rstrip('\n')
            e = r.expect[k] if k < len(r.expect) else '(end of ref)'
            if e[:2] == 'X ' and U4.stop_match(e, got):
                stops += 1
            elif e != got:
                why = (k, e, got)
                q.kill()
                break
            else:
                words.add(int(e.split(None, 3)[2], 16))
            k += 1
        q.stdout.close()
        q.wait()
    if why is None and k != len(r.expect):
        why = (k, r.expect[k], '(nothing)')
    return k, stops, why, words


def one(job):
    start, window = job
    t = time.time()
    try:
        r, d, frm, ff, o = record(start, window)
        k, stops, why, words = play(r, d)
        done = o['matched'] - start
        stop = o['stop'] and tuple(str(x) for x in o['stop'][:2])
        shutil.rmtree(os.path.dirname(os.path.dirname(d)), ignore_errors=True)
        return dict(start=start, frm=frm, ff=ff, instrs=done, words=k, stops=stops, why=why, stop=stop,
                    upcs=sorted(words), pokes=r.pokes, s=time.time() - t)
    except Exception as e:
        import traceback
        return dict(start=start, error='%s: %s' % (type(e).__name__, e), tb=traceback.format_exc())


def play_set(jobs, n, ex):
    bad = words = 0
    ctx = multiprocessing.get_context('spawn')
    with ctx.Pool(n, maxtasksperchild=40) as pool:
        for x in pool.imap_unordered(one, jobs, 1):
            if 'error' in x:
                bad += 1
                print('FAIL segment %d: %s\n%s' % (x['start'], x['error'], x['tb']))
                continue
            words += x['words']
            ex.update(x['upcs'])
            if x['why']:
                bad += 1
                print('FAIL segment %d: line %d (word %s)\n  ref %s\n  bsv %s' % (
                    x['start'], x['why'][0] + 1, x['why'][1].split()[2] if x['why'][1][:2] == 'W ' else '-',
                    x['why'][1][:420], x['why'][2][:420]))
            else:
                print('segment %9d: %4d instructions, %6d words, %d pokes matched%s (%.0f s)' % (
                    x['start'], x['instrs'], x['words'], x['pokes'],
                    ', %d words fast-forwarded' % x['ff'] if x['ff'] else '', x['s'])
                    + (', run stop %s' % (x['stop'],) if x['stop'] else ''))
            sys.stdout.flush()
    return bad, words


def main(argv):
    n, window = 4, WINDOW
    if '--jobs' in argv:
        k = argv.index('--jobs')
        n = int(argv[k + 1])
        del argv[k:k + 2]
    if '--window' in argv:
        k = argv.index('--window')
        window = int(argv[k + 1])
        del argv[k:k + 2]
    F = counted()
    import f4_ckpt as CK
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY))
    if man is None:
        print('no fresh checkpoint set: pypy3 ref/pu/f4_count.py --boot')
        return 2
    ex = set()
    if len(argv) > 1:
        bad, words = play_set([(int(a), window) for a in argv[1:]], n, ex)
        print('segments: %s, %d words' % ('PASS' if not bad else 'FAIL (%d)' % bad, words))
        return bad
    starts = [0] + man['saved']
    bad, words = play_set([(s, window) for s in starts], n, ex)
    first = {int(k[2:], 16): v for k, v in man['firstq'].items() if k.startswith('w:')}
    at = sorted({first[u] for u in first if u not in ex})
    print('%d segments at the checkpoints: %d of the boot\'s %d held words; %d more segments at first uses'
          % (len(starts), len(ex & set(first)), len(first), len(at)))
    b, w = play_set([(max(0, s - 2), 4) for s in at], n, ex)
    bad, words = bad + b, words + w
    miss = sorted(u for u in first if u not in ex)
    print('f5 segments: %s: %d segments, %d words; %d of the boot\'s %d distinct held words executed%s' % (
        'PASS' if not bad and not miss else 'FAIL (%d)' % bad, len(starts) + len(at), words,
        len(ex & set(first)), len(first), '; missing %s' % ' '.join('%04x@%d' % (u, first[u]) for u in miss[:20])
        if miss else ''))
    return bad or len(miss)


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv) else 0)
