#!/usr/bin/env python3
"""The PIMOS performance meter's PSI half (pimos.tar.Z src_util/pmeter,
ICOT 1991-92): rmonitor, pmeter and amonitor, run from the HELD object
code in paragraph.ptf on kl0, reached the way PIMOS reached it: a FEP
packet 601 (create_string_io) naming `paragraph##performance_meter`, then
620s (io) to the device, through the HELD pimfep front end.  OURS (the
harness).

    python3 -I psi/pmeter.py run [--type rmonitor|pmeter|amonitor] [--pes X Y]
                                [--item 111] [--samples idle|test] [--count N]
                                [--png DIR] [--report]
        a fresh PSI (psi/fep_bridge.py PsiSide: the stand-in SIMPOS
        booted, the held front end on its two streams; no login typed)
        given PIMOS's packets in r_monitor:p_meter0/7's order
        (debugger/paragraph/processor/rmonitor.kl1 25-45, 264-268):
        601, io 3 (the meter's type), io 1 (PEx, PEy, Interval, Info,
        Color), then io 2 per sample; prints each reply; --png DIR
        writes pmeter_1_created.png and pmeter_2_samples.png; --report
        one JSON line
    python3 -I psi/pmeter.py screens DIR
        screenshots 1-6 of docs/simpos/screens/pmeter_*.png (SCREENS)
    python3 psi/pmeter.py live LINK.pkl [--count 8] [--png FILE]
        PIMOS itself (ref/pimm/pimm.py from the link checkpoint, ~15 GB,
        about 1 min): the login, then `rmonitor &` typed in its shell;
        PIMOS's own 601, 620s and samples reach the held meter.  Each
        sample is printed; stops after COUNT.  NOT A MEASUREMENT: see
        THE SAMPLES, live

THE ROUTE.  psi/fep_bridge.py's BridgeFep (ref/pimm/fep.py's Fep) hands a
device made by 601 to the PSI, so in a bridged run (psi/kl1dev.py, PIMOS
from the link checkpoint) `rmonitor &` typed in PIMOS's shell reaches the
same held code (observed 2026-12-18 by `live`, whose PIMOS side delivers
waiting packets before the next alarm: LiveSide).  This harness gives the PSI the packets PIMOS would send
(the 601's form, node "" and integers 0 for user and password, as the
bridge tape login_pwd.json's 601s; the 620s {Id, 620, Command, String},
fep_services.md 6.4) and takes its replies off the front end's output
stream, as the bridge does.  fep.py alone (no PSI: ref_scsi.py, the IFS
sweep) still answers the device itself, [1, ""], drawing nothing.

THE SAMPLES.  Command 2's string is 5 16-bit words per PE (rmonitor.kl1
filter/6, 105-123: idle time high and low, run time high and low, then 1
when the PE had a GC in the interval), which runtime_monitor draw/2 reads
(rmon.esp make_com/11: the ratio run * 100 / (run + idle), cal_ratio/3).
The samples are labelled:
  idle  every PE idle for the interval (run 0): the ratio 0, as PIMOS's
        own make_data/5 would give for a PE whose profile shows no run
        time.  OURS input, no utilisation invented.
  test  an OURS TEST PATTERN, not a measurement: PE k at sample c runs
        ((c + k) mod 10) * 10 + 5 per cent, and PE 0 marks a GC every
        fourth sample, so the tests can see every decile, the axes, the
        fill order and the GC triangle.
  live  what PIMOS sends on the model: run 2000, idle 0 for every
        interval, so a full black bar though PIMOS waits for input.  That
        is NOT utilisation: pimm.py processor_profile logs no idle time
        (its header, "nothing is measured while the profile is on"), so
        the whole interval counts as run time.

What is held and what is not: the meter's classes (performance_meter,
runtime_monitor, runtime_window, overall_runtime_monitor, p_meter,
c_p_meter, ...) are paragraph.ptf's, HELD object code; the window system
under them is the stand-in SIMPOS (psi/standin/, SCAFFOLDING), whose
as_graphics.esp gained execute_graphics_command/2, draw_filled_polygon/5,
save_ and restore_full_color_image/6 and with_character.esp for this
program (each labelled there).  The screen is the stand-in's 1-plane
frame, so `:get_plane_count(#bitmap, N)` is 1 and rmonitor.esp execute/4
takes the mono display whatever Color says: the manual's "For monochrome
displays, the display will be in monochrome mode regardless of the value
of the environmental variable" (pimosman.tar.Z Eman/e-tuning.tex:68).

The manual (e-tuning.tex §"Performance Meter", 9-111) prints two figures,
rmonitor.ps and amonitor.ps; neither file is in pimosman.tar.Z (no .ps
member at all), so the screen's oracle is the manual's text and rmon.esp's
geometry (psi/readme/pmeter.md).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

PMETER = 'paragraph##performance_meter'      # rmonitorio.kl1 275 (HELD)
DEVICE = 52                                  # the device id: OURS (ref_scsi.py's)
# command 3's type (rmonitor.esp execute/4: 0 rmonitor, 1 pmeter, 2 amonitor)
TYPES = {'rmonitor': 0, 'pmeter': 1, 'amonitor': 2}
INTERVAL = 2000             # pmeter:interval unset (manual e-tuning.tex:64; rmonitorio.kl1 check_interval/4)
ITEM = 111                  # pmeter:item unset: all states (e-tuning.tex:96)
COLOR = 1                   # pmeter:display unset: colour asked (e-tuning.tex:68)


def packet(msg, dev=DEVICE):
    import fep as fepm
    return struct.pack('>ii', dev, 0) + fepm.pack_message(msg)


def words(codes):
    """a 16-bit string's codes as the FEP's bytes, high byte first"""
    return b''.join((c & 0xffff).to_bytes(2, 'big') for c in codes)


def sample(per_pe):
    """command 2's string for one sample: per PE (idle, run, gc) as
    rmonitor.kl1 filter/6 packs it (idle hi, idle lo, run hi, run lo, gc)"""
    out = []
    for idle, run, gc in per_pe:
        out += [idle >> 16, idle & 0xffff, run >> 16, run & 0xffff, 1 if gc else 0]
    return out


def idle_samples(n, count):
    """COUNT samples of N idle PEs (run 0): OURS, no utilisation"""
    return [sample([(INTERVAL, 0, 0)] * n) for _ in range(count)]


def test_ratio(c, k):
    """the OURS test pattern's per cent for PE K at sample C (module doc)"""
    return ((c + k) % 10) * 10 + 5


def test_samples(n, count):
    """COUNT samples of the OURS TEST PATTERN (module doc): run + idle =
    1000 per PE"""
    out = []
    for c in range(count):
        out.append(sample([(1000 - test_ratio(c, k) * 10, test_ratio(c, k) * 10,
                            k == 0 and c % 4 == 3) for k in range(n)]))
    return out


class MeterRun:
    """A PSI (fep_bridge.PsiSide, nothing typed) and the packets PIMOS
    sends a meter, one at a time: each is given at an idle moment and the
    next only once the reply to it has come (OURS order)."""

    def __init__(self, kind='rmonitor', pes=(2, 2), item=ITEM, color=COLOR,
                 samples=(), interval=INTERVAL, marks=()):
        import fep as fepm
        import fep_bridge as FB
        import windev
        self.FB, self.fepm = FB, fepm
        self.psi = FB.PsiSide(script={'login': [], 'shell': []})
        self.m = self.psi.m
        self.dev = windev.device(self.m)
        x, y = pes
        self.sent = [('create', packet([fepm.CREATE_STRING_IO, b'', 0, 0, fepm.jis(PMETER)])),
                     ('type', packet([fepm.IO, 3, words([TYPES[kind]])])),
                     ('init', packet([fepm.IO, 1, words([x, y, interval, item, color])]))]
        self.sent += [('sample', packet([fepm.IO, 2, words(s)])) for s in samples]
        self.todo = list(self.sent)
        self.replies = []           # (what, [status, ...]) in order
        self.frames = {}            # after the reply to the Nth packet: frame rows
        self.marks = set(marks)
        self.waiting = None

    def exchange(self, out):
        FB = self.FB
        for raw in out:
            p = FB.show(raw)
            if p[0] != DEVICE:
                continue
            self.replies.append((self.waiting, p[2:]))
            self.waiting = None
            if len(self.replies) in self.marks:
                self.frames[len(self.replies)] = list(self.dev.frame.rows)
        if self.waiting is not None or not self.todo:
            return []
        self.waiting, raw = self.todo.pop(0)
        return [raw]

    def run(self):
        self.stop = self.psi.run(self.exchange)
        return self


def inside_origin(m, win):
    """the screen position of WIN's inside (0, 0), from the stand-in's
    inside_rectangle/5 (basic_window.esp)"""
    import kl0 as K
    m.reset()
    x, y, w, h = K.Var(), K.Var(), K.Var(), K.Var()
    for _ in m.solve_send(win, 'inside_rectangle', [x, y, w, h, win]):
        return K.resolve(x), K.resolve(y)
    raise AssertionError('inside_rectangle/5 failed')


def block(rows, x, y, w, h):
    """the dots of the screen rectangle (x, y, w, h): a tuple of row bit
    strings, 1 black"""
    out = []
    for j in range(h):
        r = rows[y + j]
        out.append(tuple((r >> (1279 - x - i)) & 1 for i in range(w)))
    return tuple(out)


def amonitor_samples(count):
    """COUNT idle samples in amonitor's form (rmonitor.kl1 counter2/7, 163-
    181: 4 words, the per cent of computation, encoding, decoding and GC
    over all PEs; idle PEs give 0 for each, cal_ratio/3).  OURS input"""
    return [[0, 0, 0, 0] for _ in range(count)]


def run(kind='rmonitor', pes=(2, 2), item=ITEM, color=COLOR, samples='idle', count=8,
        marks=()):
    n = pes[0] * pes[1]
    if kind == 'amonitor':
        if samples != 'idle':
            raise SystemExit('pmeter: amonitor takes --samples idle only')
        ss = amonitor_samples(count)
    else:
        ss = test_samples(n, count) if samples == 'test' else idle_samples(n, count)
    return MeterRun(kind, pes, item, color, ss, marks=marks).run()


# The screenshots (docs/simpos/screens/pmeter_N_STEP.png, `screens DIR`):
# (step, type, PEs, samples, count, the reply after which the frame is
# taken).  Replies: 1 the 601, 2 io 3, 3 io 1, then one per sample.
SCREENS = [('rmonitor_created', 'rmonitor', (2, 2), 'idle', 0, 3),
           ('rmonitor_idle', 'rmonitor', (2, 2), 'idle', 8, 11),
           ('rmonitor_test_pattern', 'rmonitor', (2, 2), 'test', 8, 11),
           ('rmonitor_test_pattern_scrolled', 'rmonitor', (1, 2), 'test', 31, 34),
           ('amonitor_idle', 'amonitor', (2, 2), 'idle', 4, 7),
           ('pmeter_idle', 'pmeter', (2, 2), 'idle', 2, 5)]


def screens(out):
    import tutorial
    os.makedirs(out, exist_ok=True)
    for i, (step, kind, pes, samples, count, at) in enumerate(SCREENS):
        r = run(kind, pes, ITEM, COLOR, samples, count, marks=(at,))
        if at not in r.frames:
            raise SystemExit('pmeter: %s: no frame after reply %d (stop %s)' % (step, at, r.stop))
        path = os.path.join(out, 'pmeter_%d_%s.png' % (i + 1, step))
        tutorial.png(r.frames[at], path)
        print(path)


class _Enough(Exception):
    pass


def live(pkl, count=8, png=None):
    """PIMOS's own `rmonitor &` (module doc).  -> the samples, as words"""
    import fep_bridge as FB
    import windev

    class LiveSide(FB.PimSide):
        """fep_bridge.PimSide, but packets waiting for the PSI are
        delivered before the next alarm is skipped (OURS order): PIMOS's
        profiler sets an alarm every interval, so the base class's order
        skipped alarms for ever (its 100-alarm stop) with the 601 unsent"""

        def run(self):
            m, dev, pimm = self.m, self.dev, self.pimm
            skips = 0
            while True:
                try:
                    m.run(limit=10 ** 12)
                except pimm.Suspend:
                    pass
                if m.scsi_poll():
                    skips = 0
                    continue
                if dev.to_psi:
                    break
                if m.alarm_var is not None:
                    skips += 1
                    if skips > 100:
                        raise pimm.Unimplemented('100 alarms in a row with nothing else to do')
                    m.alarm_skip()
                    continue
                if not dev.idle():
                    break
            out, dev.to_psi = dev.to_psi, []
            return out

    pim = LiveSide(pkl)
    psi = FB.PsiSide(shell=['rmonitor &'])
    samples, meter = [], []

    def exchange(out):
        for raw in out:
            pim.dev.from_psi(raw)
        if len(samples) >= count:
            raise _Enough
        to_psi = pim.run()
        for raw in to_psi:
            p = FB.show(raw)
            if p[2] == pim_create and p[-1] == name:
                meter.append(p[0])
            elif meter and p[0] == meter[-1] and p[2] == pim_io and p[3] == 2:
                samples.append(struct.unpack('>%dH' % (len(p[4]) // 2), p[4]))
        return to_psi
    pim_create, pim_io, name = FB.fepm.CREATE_STRING_IO, FB.fepm.IO, FB.fepm.jis(PMETER)
    stop = None
    try:
        stop = psi.run(exchange)
    except _Enough:
        pass
    for i, w in enumerate(samples):
        print('sample %d %r' % (i + 1, w))
    print('stop: %s' % (stop or '%d samples drawn' % len(samples)))
    if png:
        import tutorial
        tutorial.png(list(windev.device(psi.m).frame.rows), png)
    return samples


def main(argv):
    if argv and argv[0] == 'screens' and len(argv) > 1:
        screens(argv[1])
        return 0
    if argv and argv[0] == 'live' and len(argv) > 1:
        live(argv[1], int(argv[argv.index('--count') + 1]) if '--count' in argv else 8,
             argv[argv.index('--png') + 1] if '--png' in argv else None)
        return 0
    if not argv or argv[0] != 'run':
        print(__doc__)
        return 2

    def opt(name, default, conv=str, n=1):
        if name not in argv:
            return default
        i = argv.index(name)
        vals = [conv(v) for v in argv[i + 1:i + 1 + n]]
        return vals[0] if n == 1 else tuple(vals)
    kind = opt('--type', 'rmonitor')
    pes = opt('--pes', (2, 2), int, 2)
    item = opt('--item', ITEM, int)
    samples = opt('--samples', 'idle')
    count = opt('--count', 8, int)
    r = run(kind, pes, item, COLOR, samples, count, marks=(3, 3 + count))
    for what, rep in r.replies:
        print('%-7s %r' % (what, rep))
    print('stop:', r.stop)
    if '--report' in argv:
        print('report: ' + json.dumps(dict(
            replies=[[w, [x if isinstance(x, int) else x.hex() for x in rep]] for w, rep in r.replies],
            sent=len(r.sent), stop=str(r.stop))))
    if '--png' in argv:
        import tutorial
        out = opt('--png', '.')
        os.makedirs(out, exist_ok=True)
        for i, (k, name) in enumerate(((3, 'created'), (3 + count, 'samples'))):
            if k in r.frames:
                tutorial.png(r.frames[k], os.path.join(out, 'pmeter_%d_%s.png' % (i + 1, name)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
