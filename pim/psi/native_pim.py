#!/usr/bin/env python3
"""PIMOS on the native KL1-B emulator (ref/native) as the PIM/m side of a
linked application run: mendels.PimSide's interface (dev, run(), window()),
the machine in the Rust binary instead of pimm.py.  OURS.

    python3 psi/native_pim.py sweep SNAP DIR NAME [--budget N] [--heap N]
        an IFS sweep row (ref/pimm/ifs_sweep.py) run whole on the native
        emulator, as run_row runs it on pimm.py; DIR/NAME.json

SNAP: ref/native/export_image.py's snapshot of PROMPT.pkl (650 MB, not in
git).  Why: the KL1 halves of the kind (b) applications (docs/apps_plan.md
section 3) need 10^8 to 10^10 instructions to compile, hours on pimm.py and
minutes here; ref/native/README.md has the evidence that the two machines
agree instruction for instruction.

How the control is turned round: the binary asks the FEP (ref/native/
README.md "The FEP bridge") and blocks on each answer.  When it has nothing
left to run it asks IDLE; run() leaves that question open and returns the
packets PIMOS sent for the PSI; the next run(), after the PSI's packets are
queued (BridgeFep.from_psi), answers it 1 and goes on serving."""
import json
import os
import pickle
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fep as fepm  # noqa: E402

BINARY = (os.environ.get('PIMNATIVE_BIN')
          or os.path.join(HERE, '..', 'ref', 'native', 'target', 'release', 'pimnative'))


class Stopped(Exception):
    """the machine's run ended: its stop string (play.rs)"""


class NativePim:
    """SNAP's machine; its Fep an object of the class CLS (default
    fep.Fep as pickled); LINES typed at the shell; PREPARE(dev) called
    once before the run (the files served); OPTIONS: more of the binary's
    options (ref/native/src/main.rs); BIND_MARKS: a bind keeps the
    reference's MRB as PDSS does (ref/native/src/machine.rs bind_marks)"""

    def __init__(self, snap, lines=(), cls=None, prepare=None, budget=10 ** 12, heap_limit=None, size=None,
                 options=(), poll=None, prio=False, insurance=None, bind_marks=False, alarms=None):
        import ifs_sweep as X
        import longrun_ipl as L
        with open(os.path.join(snap, 'fep.pkl'), 'rb') as f:
            dev, _loaded, _info = pickle.load(f)
        if cls is not None:
            dev.__class__ = cls
            dev.bridged, dev.to_psi = set(), []
        if prepare:
            prepare(dev)
        dev.open_file = L.kernel_file
        dev.list_dir = L.home_listing
        dev.script = [('getl', ln) for ln in lines]
        self.dev, self.log0 = dev, len(dev.log)
        self.proc = subprocess.Popen(
            [BINARY, 'run', snap, '--pipe', '--budget', str(budget),
             '--heap-limit', str(heap_limit or X.HEAP_LIMIT)] + (['--size', str(size)] if size else []) + list(options)
            + (['--insurance', str(insurance)] if insurance else [])
            + (['--prio'] if prio else []) + (['--poll', str(poll)] if poll else [])
            + (['--alarms', str(alarms)] if alarms else []),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            env=dict(os.environ, PIMNATIVE_BIND_MARKS='1') if bind_marks else None)
        self.asked_idle = False     # an IDLE question left open
        self.asked_poll = False     # a POLL left open (a run that goes on by itself)
        self.done = None            # the binary's DONE line

    PATIENCE = 40

    def answer(self, text):
        self.proc.stdin.write(text + '\n')
        self.proc.stdin.flush()

    def type(self, *lines):
        """lines typed in the PIMOS window that asks for one (fep.py's)"""
        self.dev.script += [('getl', ln) for ln in lines]

    def request(self, line):
        """one request but IDLE and DONE, answered as fep_bridge.serve"""
        dev, f = self.dev, line.split(' ')
        if f[0] == 'MAXBUF':
            return str(dev.MAX_BUFFER)
        if f[0] != 'CMD':
            raise RuntimeError('native_pim: request %r' % line[:80])
        dev.ticks = int(f[6])
        data = b'' if f[7] == '-' else bytes.fromhex(f[7])
        try:
            got = dev.command(int(f[1]), int(f[2]), bytes.fromhex(f[3]), int(f[4]), int(f[5]), data)
        except fepm.FepError as e:
            return 'FEPERROR %s' % str(e).replace('\n', ' ')
        except Exception as e:      # what would end pimm.py with a traceback
            return 'EXC %s: %s' % (e.__class__.__name__, str(e).replace('\n', ' '))
        if got is None:
            return 'NONE'
        return 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')

    def line(self):
        """the binary's next line; its last, DONE, read into self.done"""
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError('native_pim: the binary ended without DONE (%s)' % self.proc.wait())
        line = line.rstrip('\n')
        if line.startswith('DONE '):
            self.done = json.loads(line[5:])
        return line

    def run(self):
        """PIMOS until it has nothing left to do but wait; -> the packets
        for the PSI.  Stopped when the machine's run ended"""
        dev = self.dev
        if self.done is not None:
            raise Stopped(self.done['stop'])
        if self.asked_idle:
            if not dev.replies and not dev.idle():
                return []
            self.asked_idle = False
            self.answer('1')
        if self.asked_poll:
            self.asked_poll = False
            self.answer('1')
        quiet = 0
        while True:
            line = self.line()
            if self.done is not None:
                raise Stopped(self.done['stop'])
            if line == 'POLL':
                # PIMOS has more to do: what it sent so far goes to the PSI;
                # after PATIENCE slices with nothing sent and no line left to
                # type, the PSI's turn (OURS)
                quiet = 0 if dev.script else quiet + 1
                if getattr(dev, 'to_psi', None) or quiet >= self.PATIENCE:
                    self.asked_poll = True
                    out, dev.to_psi = dev.to_psi, []
                    return out
                self.answer('1')
                continue
            if line == 'ALARM':
                # a timer is armed (play.rs ALARMS): packets for the PSI, or
                # a line for a window that asks, go before it
                self.answer('1' if getattr(dev, 'to_psi', None)
                            or dev.script and 'getl' in dev.held.values() else '0')
                continue
            if line != 'IDLE':
                self.answer(self.request(line))
                continue
            to_psi = getattr(dev, 'to_psi', None)
            if not to_psi and dev.idle():
                self.answer('1')
                continue
            self.asked_idle = True
            if to_psi is None:
                return []
            out, dev.to_psi = to_psi, []
            return out

    def finish(self):
        """the run ended (IDLE answered 0 when it is open); -> DONE's dict"""
        if self.done is None and self.asked_idle:
            self.asked_idle = False
            self.answer('0')
            line = self.line()
            assert self.done is not None, line[:80]
        if self.done is None and self.asked_poll:
            # a run that goes on by itself is ended here (our own process)
            self.proc.kill()
            self.proc.wait()
            return dict(stop='still running (its goals never all wait)', instructions=None)
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.proc.wait()
        return self.done

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])


class NativePimN(NativePim):
    """The same on N PEs: PIMOS booted from slim.pkl (MULTICORE.md "Quick
    path", $M5_CACHE) on ref/native's N-PE System, its round-robin
    schedule (deterministic: a tape records it), and logged in by fep.py's
    scripted login; then the Fep an object of CLS and LINES typed.  For a
    program that throws its goals to another node (ExReps, IFS No.6: its
    README asks for a (pseudo) Multi-PSI, ntt92.kl1:79 `@node(1)`).
    POLL: rounds between two looks at the FEP (serve.rs drive), so that a
    program whose goals never all wait still talks to it."""

    QUOTA = 20000

    def __init__(self, slim, n, lines=(), cls=None, prepare=None, poll=50, heap_limit=24 * 2 ** 20):
        native = os.path.join(HERE, '..', 'ref', 'native')
        if native not in sys.path:
            sys.path.insert(0, native)
        os.environ.pop('PE_NATIVE_THREADS', None)
        import demo
        import m5_boot
        import pe_native
        import longrun_ipl as L
        pe_native.install()
        os.environ['M5_CACHE'] = slim
        blob, loaded, _info = m5_boot.slim(slim)
        self.demo = d = demo.Demo(blob, loaded, n, self.QUOTA, heap_limit)
        text, r = d.go([])
        if not text.endswith('Shell>> '):
            raise RuntimeError('native_pim: %d PEs: the boot ends %r (%r)' % (n, text[-80:], r.get('stop')))
        dev = self.dev = d.dev
        if cls is not None:
            dev.__class__ = cls
            dev.bridged, dev.to_psi = set(), []
        if prepare:
            prepare(dev)
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        dev.script = [('getl', ln) for ln in lines]
        self.log0, self.proc = len(dev.log), d.srv.proc
        self.asked_idle = self.asked_poll = False
        self.done = None
        self.answer('GO %s %s %d %d poll=%d' % (d.sid, d.srv.dir, self.QUOTA, 10 ** 12, poll))

    def line(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError('native_pim: the server ended (%s)' % self.proc.wait())
        line = line.rstrip('\n')
        if line == 'RAN':
            r = self.demo.summary()
            self.done = dict(stop=r['stop'] or 'raised %r' % (r['exc'],), instructions=r['instructions'],
                             reductions=r['reductions'])
        return line

    def finish(self):
        if self.done is None and self.asked_idle:
            self.asked_idle = False
            self.answer('0')
            self.line()
        self.demo.srv.close() if self.done is not None else self.proc.kill()
        return self.done or dict(stop='still running (its goals never all wait)', instructions=None)


def row_prepare(row, served=None):
    """ifs_sweep.run_row's preparation of a Fep for ROW"""
    import ifs_sweep as X

    def prepare(dev):
        got = X.serve(row)
        if served is not None:
            served.extend(got)
        X.install_listing()
        X.install_write_files(dev)
        X.install_window(dev)
    return prepare


def row_lines(row, served):
    """the lines ifs_sweep.run_row types for ROW"""
    import re
    import ifs_sweep as X
    kl1 = ','.join('"%s"' % n[:-4] for n in sorted(served) if n.endswith('.kl1'))
    typed = []
    for t in row['typed']:
        take = re.match(r'^\{TAKE (.+)\}$', t)
        typed += X.expand_take(take.group(1)) if take else [t.replace('{KL1}', kl1)]
    if not any('package' in t for t in typed):
        typed = [X.WORK] + typed
    return [t for t in typed if not any(re.search(x, t) for x in row.get('drop', ()))]


def sweep(snap, outdir, name, budget, heap):
    import ifs_sweep as X
    row, served = X.ROWS[name], []
    pim = NativePim(snap, prepare=row_prepare(row, served), budget=budget,
                    heap_limit=heap or row.get('heap_limit'))
    lines = row_lines(row, served)
    pim.type(*lines)
    try:
        pim.run()
    except Stopped:
        pass
    done = pim.finish()
    written = {p: fepm.unjis(b)[-20000:] for p, b in getattr(pim.dev, 'written', {}).items()}
    res = dict(name=name, served=served, typed=lines, stop=done['stop'],
               instructions=done['instructions'], run_s=done['run_s'], window=pim.window(),
               written=written, left=[ln for _k, ln in pim.dev.script])
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, name + '.json'), 'w') as f:
        json.dump(res, f)
    print('%-12s %d instr, %.0f s; stop %s; lines not typed %d' % (
        name, res['instructions'], res['run_s'], res['stop'][:200], len(res['left'])))


def main(argv):
    def opt(name, default):
        return int(argv[argv.index(name) + 1]) if name in argv else default
    if len(argv) > 4 and argv[1] == 'sweep':
        sweep(argv[2], argv[3], argv[4], opt('--budget', 3 * 10 ** 10), opt("--heap", 40_000_000))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
