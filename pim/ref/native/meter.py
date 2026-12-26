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


def check_meter(meter, interval, least):
    """a shell_check.py check of a meter's session on n PEs: at least
    `least` samples; each PE's run time the interval (the median within
    0.9 to 1.5 of it), its idle time and GC flag 0 and amonitor all
    calculation: what pimm.py's processor_profile gives too, which
    measures nothing between two calls (crosscheck.py)"""
    def f(_out, err, n):
        bad = []
        kind, setup, ss = samples(from_log(err))
        if TYPES.get(kind) != meter:
            bad.append('%s: type %r' % (meter, kind))
        if not setup or len(setup) != 5 or setup[0] * setup[1] != n or setup[2:] != [interval, 111, 1]:
            bad.append('%s: setup %r' % (meter, setup))
        if len(ss) < least:
            bad.append('%s: %d samples, not %d' % (meter, len(ss), least))
        if not ss:
            return bad
        if meter == 'amonitor':
            odd = [s for s in ss if s != [100, 0, 0, 0]]
            if odd:
                bad.append('%s: %d samples not 100%% calculation, the first %r' % (meter, len(odd), odd[0]))
            return bad
        for k in range(min(n, 4)):
            pe = [s[k] for s in ss if len(s) > k]
            if len(pe) != len(ss):
                bad.append('PE%d: in %d of %d samples' % (k, len(pe), len(ss)))
                continue
            run = _median([r for _i, r, _g in pe])
            if not 0.9 * interval <= run <= 1.5 * interval:
                bad.append('PE%d: run time %d msec (median) in %d' % (k, run, interval))
            if any(i or g for i, _r, g in pe):
                bad.append('PE%d: idle time or GC not 0' % k)
        return bad
    return f


NUM = r'(-?\d+)'


def check_device(samples_, interval):
    """a shell_check.py check of pptest:gc's answer: samples_ samples and
    the stop's, n nodes each.  In every one, idle's {0, Run, 0, Start,
    Stop}, message_handling_time's {0, 0, Start, Stop}, log_event's {0,
    Start, Stop} and local_gc's {0, 0, 0, 0, Start, Heap, Stop, Heap};
    Run = Stop - Start; and each node's next sample starts, and its heap
    top is, where the last stopped (a record installed starts when the
    one it replaces ends).  The heap top fell in some sample: a
    collection moved the installed records.  Times in msec, each cut from
    1/16 msec: within 1; a 32-bit clock's wrap allowed for"""
    def near(a, b):
        return ((a - b + 2) & 0xfffffff) <= 4

    def f(out, _err, n):
        bad = []
        i = out.find('R =[[{0,')
        text = out[i:out.find('end_of_data', i)] if i >= 0 else ''
        idle = [[int(x) for x in t] for t in re.findall(r'32#\{0,%s,0,%s,%s\}' % (NUM, NUM, NUM), text)]
        gc = [[int(x) for x in t] for t in re.findall(r'32#\{0,0,0,0,%s,%s,%s,%s\}' % ((NUM,) * 4), text)]
        mes = re.findall(r'\{32#\{0,0,%s,%s\}\}' % (NUM, NUM), text)
        log = re.findall(r'\{\{0,%s,%s\}\}' % (NUM, NUM), text)
        freq = re.findall(r'32#\{(?:0,){32}%s,%s\}' % (NUM, NUM), text)
        want = (samples_ + 1) * n
        for what, got, w in (('idling_time', idle, want), ('local_gc', gc, want), ('message_handling_time', mes, want),
                             ('log_event', log, want), ('message frequencies', freq, 2 * want)):
            if len(got) != w:
                bad.append('%s: %d records, not %d' % (what, len(got), w))
        if bad:
            return bad
        for k in range(n):
            a = idle[k::n]
            if not all(near(stop - start, run) for run, start, stop in a):
                bad.append('node %d: run time not Stop - Start: %r' % (k, a))
            if not all(near(y[1], x[2]) for x, y in zip(a, a[1:])):
                bad.append('node %d: a sample does not start where the last stopped: %r' % (k, a))
            if not 0.9 * interval <= _median([r[0] for r in a[:-1]]) <= 1.5 * interval:
                bad.append('node %d: run times %r' % (k, [r[0] for r in a]))
            b = gc[k::n]
            if not all(near(y[0], x[2]) and y[1] == x[3] for x, y in zip(b, b[1:])):
                bad.append('node %d: local_gc not continued: %r' % (k, b))
            if not any(r[3] < r[1] for r in b):
                bad.append('node %d: no collection' % k)
        return bad
    return f


if __name__ == '__main__':
    import sys
    print('\n'.join(show(from_log(open(sys.argv[1]).read()))))
