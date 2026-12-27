"""The performance meter's packets decoded (OURS; the layouts HELD:
pimos.tar.Z debugger/paragraph/processor/rmonitor.kl1 p_meter0/7, filter/6
and counter2/7).  io 3: the type (0 rmonitor, 1 pmeter, 2 amonitor).
io 1: PEx, PEy, interval (msec), item, colour.  io 2, a sample: for each
PE idle high, idle low, run high, run low, GC seen (rmonitor, pmeter); or
the per cent of calculation, transmission, receipt and GC over all PEs
(amonitor).  16-bit elements."""
import ast
import re

TYPES = {0: 'rmonitor', 1: 'pmeter', 2: 'amonitor'}


def packets(messages):
    """[(io command, elements)] of the meter's 620 packets among the
    FEP's messages (direction, device, [code, command, hex data]): its
    device is the one sent the first io 3"""
    out = []
    dev = next((v for d, v, m in messages if d == '>' and m[:2] == [620, 3]), None)
    for d, v, m in messages:
        if d == '>' and v == dev and m[0] == 620:
            b = bytes.fromhex(m[2])
            out.append((m[1], [int.from_bytes(b[i:i + 2], 'big') for i in range(0, len(b), 2)]))
    return out


def from_log(text):
    """the same from demo.py's stderr under PIMNATIVE_FEPLOG=1 (40 bytes
    of a packet are kept there: 4 PEs, whole)"""
    ms = []
    for d, dev, m in re.findall(r'\[fep (\S+) (\d+) (\[620, .*\])\]\n', text):
        ms.append((d, int(dev), [x if isinstance(x, int) else x.hex() for x in ast.literal_eval(m)]))
    return packets(ms)


def samples(ps):
    """(type, setup, samples): a sample is [(idle, run, gc)] per PE, or
    amonitor's four per cents"""
    kind = next((e[0] for c, e in ps if c == 3), None)
    setup = next((e for c, e in ps if c == 1), None)
    out = []
    for c, e in ps:
        if c == 2:
            out.append(e if kind == 2 else [(e[i] << 16 | e[i + 1], e[i + 2] << 16 | e[i + 3], e[i + 4])
                                            for i in range(0, len(e) - 4, 5)])
    return kind, setup, out


def show(ps):
    kind, setup, ss = samples(ps)
    lines = ['%s, PEs %s x %s, interval %s msec, item %s, colour %s' % ((TYPES.get(kind),) + tuple(setup or ['?'] * 5))]
    for s in ss:
        if kind == 2:
            lines.append('calculation %d%% transmission %d%% receipt %d%% GC %d%%' % tuple(s))
        else:
            lines.append('  '.join('PE%d run %d idle %d gc %d' % ((k, r, i, g)) for k, (i, r, g) in enumerate(s)))
    return lines


def _median(xs):
    return sorted(xs)[len(xs) // 2]


def near_interval(run, idle, interval):
    return 0.9 * interval <= run + idle <= 1.5 * interval


def setup_bad(meter, kind, setup, n, interval):
    bad = []
    if TYPES.get(kind) != meter:
        bad.append('%s: type %r' % (meter, kind))
    if not setup or len(setup) != 5 or setup[0] * setup[1] != n or setup[2:] != [interval, 111, 1]:
        bad.append('%s: setup %r' % (meter, setup))
    return bad


def check_meter(meter, interval, least):
    """a shell_check.py check of a meter's session with nothing else to do:
    at least `least` samples; of each PE the run and idle times together
    the interval (their median within 0.9 to 1.5 of it), and the PE idle
    for most of it (median); amonitor's calculation below half (median).
    Until 2026-12-27 every sample was run = interval, idle 0 (nothing was
    measured); the figures come from src/load.rs"""
    def f(_out, err, n):
        kind, setup, ss = samples(from_log(err))
        bad = setup_bad(meter, kind, setup, n, interval)
        if len(ss) < least:
            bad.append('%s: %d samples, not %d' % (meter, len(ss), least))
        if not ss:
            return bad
        if meter == 'amonitor':
            if any(not 0 <= x <= 100 for s in ss for x in s) or _median([s[0] for s in ss]) >= 50:
                bad.append('%s: idle PEs show calculation %r' % (meter, [s[0] for s in ss]))
            return bad
        for k in range(n):
            pe = [s[k] for s in ss if len(s) > k]
            if len(pe) != len(ss):
                bad.append('PE%d: in %d of %d samples' % (k, len(pe), len(ss)))
                continue
            whole = _median([r + i for i, r, _g in pe])
            if not near_interval(whole, 0, interval):
                bad.append('PE%d: run and idle %d msec (median) in %d' % (k, whole, interval))
            if _median([i for i, _r, _g in pe]) <= interval / 2:
                bad.append('PE%d: an idle machine, idle %d msec (median)' % (k, _median([i for i, _r, _g in pe])))
        return bad
    return f


def check_load(interval):
    """a shell_check.py check of rmonitor beside nq13 (row 47's open item,
    2026-12-27): every PE idle in most of the first samples and in the last
    ones, busy (run at least half the interval) in at least 5 between,
    and collecting garbage in some samples and not in all"""
    def f(_out, err, n):
        kind, setup, ss = samples(from_log(err))
        bad = setup_bad('rmonitor', kind, setup, n, interval)
        if len(ss) < 20:
            return bad + ['load: %d samples' % len(ss)]
        for k in range(n):
            pe = [s[k] for s in ss]
            idle = [i for i, _r, _g in pe]
            busy = sum(r >= interval / 2 for _i, r, _g in pe)
            if _median(idle[:7]) <= interval / 2 or _median(idle[-7:]) <= interval / 2:
                bad.append('PE%d: not idle before and after: %r, %r' % (k, idle[:7], idle[-7:]))
            if busy < 5:
                bad.append('PE%d: busy in %d samples' % (k, busy))
            if not near_interval(_median([r + i for i, r, _g in pe]), 0, interval):
                bad.append('PE%d: run and idle are not the interval' % k)
        flags = [g for s in ss for _i, _r, g in s]
        if not 0 < sum(flags) < len(flags) / 2:
            bad.append('load: %d GC flags in %d' % (sum(flags), len(flags)))
        return bad
    return f


NUM = r'(-?\d+)'


def check_device(samples_, interval):
    """a shell_check.py check of pptest:gc's answer: samples_ samples and
    the stop's, n nodes each, every record in the converter's form
    (server/profiler/converter.kl1, HELD): idling_time {_, Run, Idle, Start,
    Stop}, local_gc {_, Count, Time, MaxHeap, Start, Heap, Stop, Heap}, message
    frequencies 32 counts and Start, Stop, message_handling_time {Encode,
    Decode, Start, Stop}, log_event {0, Start, Stop}.  Run + Idle = Stop -
    Start; each node's next sample starts, and its heap top is, where the
    last stopped; the collection asked for before each later sample is
    counted, its time within Run and the heap top fallen; encoding and
    decoding within Run; the messages agree (4 at most on
    their way when it stops).  Times in msec, each cut from 1/16 msec:
    within 2; a 32-bit clock's wrap allowed for.  Until 2026-12-27 the
    measured fields were all 0"""
    def near(a, b):
        return ((a - b + 2) & 0xfffffff) <= 4

    def records(pattern, count, text):
        return [[int(x) for x in t] for t in re.findall(pattern % ((NUM,) * count), text)]

    def f(out, _err, n):
        bad = []
        i = out.find('R =[[{0,')
        text = out[i:out.find('end_of_data', i)] if i >= 0 else ''
        idle = records(r'32#\{%s,%s,%s,%s,%s\}', 5, text)
        gc = records(r'32#\{%s,%s,%s,%s,%s,%s,%s,%s\}', 8, text)
        mes = records(r'\{32#\{%s,%s,%s,%s\}\}', 4, text)
        log = records(r'\{\{0,%s,%s\}\}', 2, text)
        freq = records(r'32#\{' + ','.join(['%s'] * 34) + r'\}', 34, text)
        want = (samples_ + 1) * n
        for what, got, w in (('idling_time', idle, want), ('local_gc', gc, want), ('message_handling_time', mes, want),
                             ('log_event', log, want), ('message frequencies', freq, 2 * want)):
            if len(got) != w:
                bad.append('%s: %d records, not %d' % (what, len(got), w))
        if bad:
            return bad
        for k in range(n):
            a, b, m = idle[k::n], gc[k::n], mes[k::n]
            if not all(near(stop - start, run + idl) for _i, run, idl, start, stop in a):
                bad.append('node %d: run + idle not Stop - Start: %r' % (k, a))
            if not all(near(y[3], x[4]) for x, y in zip(a, a[1:])):
                bad.append('node %d: a sample does not start where the last stopped: %r' % (k, a))
            if not 0.9 * interval <= _median([r[1] + r[2] for r in a[:-1]]) <= 1.5 * interval:
                bad.append('node %d: intervals %r' % (k, a))
            if a[0][2] < interval / 2:
                bad.append('node %d: not idle before the first collection: %r' % (k, a[0]))
            if not all(near(y[4], x[6]) and y[5] == x[7] for x, y in zip(b, b[1:])):
                bad.append('node %d: local_gc not continued: %r' % (k, b))
            if sum(r[1] for r in b) != samples_ - 1:
                bad.append('node %d: %d collections, not %d' % (k, sum(r[1] for r in b), samples_ - 1))
            if not any(r[7] < r[5] for r in b):
                bad.append('node %d: no heap top fell' % k)
            if not all((r[1] > 0) == (r[2] > 0) and r[2] <= q[1] + 2 for r, q in zip(b, a)):
                bad.append('node %d: GC time without a count, or beyond the run time: %r %r' % (k, b, a))
            if not all(r[0] + r[1] <= q[1] + 2 for r, q in zip(m, a)):
                bad.append('node %d: message time beyond the run time: %r %r' % (k, m, a))
        # sent, received: 6 %read, 7 %answer_value, 8 %release (VPIM's
        # numbers).  The nodes start and stop at slightly different moments
        # and each reads its new record from node 0 before it counts, so
        # those three are compared inside a node: a read in, an answer out
        pairs = list(zip(freq[0::2], freq[1::2]))
        for k in range(n):
            sent, got = [[sum(p[w][j] for p in pairs[k::n]) for j in range(32)] for w in (0, 1)]
            if not got[6] or abs(got[6] - sent[7]) > 4 or abs(sent[6] - got[7]) > 4:
                bad.append('node %d: reads in %d, answers out %d; reads out %d, answers in %d' % (
                    k, got[6], sent[7], sent[6], got[7]))
        sent, got = [[sum(p[w][j] for p in pairs) for j in range(32)] for w in (0, 1)]
        if not sent[0] or any(abs(x - y) > 4 for j, (x, y) in enumerate(zip(sent, got)) if j not in (6, 7, 8)):
            bad.append('messages sent %r, received %r' % (sent, got))
        return bad
    return f


if __name__ == '__main__':
    import sys
    print('\n'.join(show(from_log(open(sys.argv[1]).read()))))
