"""PIMOS on ref/native for the PSI side (OURS; README.md "PIMOS and SIMPOS
together"): the class psi/mendels.py's live() uses as its PIM/m side
(PimSide: run(), dev, window(), the instructions), with the machine in
ref/native's binary instead of ref/pimm/pimm.py.

`pimnative run SNAP --pipe` asks its FEP, on a pipe, for every SCSI command
and, when nothing is left to run, whether a scripted event is due (IDLE).
psi/mendels.py's PimSide.run is the same loop up to that question
(ref/native/src/play.rs is play()'s, as it is), so an exchange with the PSI
is made there: the binary waits at IDLE while SIMPOS runs, and is answered
`1` (go on) when the PSI's packets have been queued.  The FEP is
psi/fep_bridge.py's BridgeFep on ref/pimm/fep.py, unchanged.
"""
import json
import os
import pickle
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
for _d in ('psi', os.path.join('ref', 'pimm'), 'asm'):
    if os.path.join(PIM, _d) not in sys.path:
        sys.path.insert(0, os.path.join(PIM, _d))
BINARY = os.environ.get('PIMNATIVE_BIN') or os.path.join(PIM, 'ref', 'native', 'target', 'release', 'pimnative')


class Counts:
    """what live() reads of pimm.py's machine: m.tr.instructions"""

    def __init__(self):
        self.tr = self
        self.instructions = 0


class PimSide:
    """PIMOS from the prompt snapshot (ref/native/export_image.py) in the
    binary; the arguments and the FEP as psi/mendels.py's PimSide"""

    def __init__(self, snap, row, budget=200_000_000):
        import fep_bridge as FB
        import ifs_sweep as X
        import longrun_ipl as L
        import mendels as M
        with open(os.path.join(snap, 'fep.pkl'), 'rb') as f:
            dev, _loaded, _info = pickle.load(f)
        self.served = [p for p, _c in M.row_files(row)]
        dev.__class__ = type('MendelsFep', (FB.BridgeFep,), dict(BRIDGED=M.bridged_codes(row)))
        dev.bridged, dev.to_psi = set(), []
        dev.open_file = L.kernel_file
        dev.list_dir = L.home_listing
        dev.script = [('getl', ln) for ln in row['typed']]
        self.dev, self.log0 = dev, len(dev.log)
        self.m = Counts()
        self.done = None            # the binary's DONE record
        self.waiting = False        # the binary waits for an IDLE answer
        self.wall = 0.0             # seconds in run()
        self.budget = X.Budget
        self.proc = subprocess.Popen(
            [BINARY, 'run', snap, '--pipe', '--budget', str(budget), '--heap-limit', str(X.HEAP_LIMIT)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def tell(self, line):
        self.proc.stdin.write(line + '\n')
        self.proc.stdin.flush()

    def run(self):
        """psi/mendels.py PimSide.run: until nothing is left to run and no
        SCSI command finishes.  -> the packets PIMOS sent for the PSI"""
        t = time.perf_counter()
        try:
            return self._run()
        finally:
            self.wall += time.perf_counter() - t

    def _run(self):
        import fep as fepm
        dev = self.dev
        if self.done is not None:
            raise RuntimeError('PIMOS has stopped: %s' % self.done['stop'])
        if self.waiting:
            self.waiting = False
            self.tell('1')
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError('pimnative ended without DONE (status %s)' % self.proc.wait())
            f = line.rstrip('\n').split(' ')
            if f[0] == 'DONE':
                self.done = json.loads(line[5:])
                self.m.instructions = self.done['instructions']
                stop = self.done['stop']
                if stop.startswith('BUDGET: '):
                    raise self.budget(stop[8:])
                raise RuntimeError(stop)
            if f[0] == 'IDLE':
                if not dev.to_psi and dev.idle():
                    self.tell('1')
                    continue
                self.waiting = True
                out, dev.to_psi = dev.to_psi, []
                return out
            try:
                if f[0] == 'MAXBUF':
                    ans = str(dev.MAX_BUFFER)
                elif f[0] == 'CMD':
                    dev.ticks = int(f[6])
                    got = dev.command(int(f[1]), int(f[2]), bytes.fromhex(f[3]), int(f[4]), int(f[5]),
                                      b'' if f[7] == '-' else bytes.fromhex(f[7]))
                    ans = 'NONE' if got is None else 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')
                else:
                    raise RuntimeError('pimnative asks %r' % line[:80])
            except fepm.FepError as e:
                ans = 'FEPERROR %s' % str(e).replace('\n', ' ')
            self.tell(ans)

    def close(self):
        """end the binary: no event is left -> its DONE record (the
        instructions it ran)"""
        if self.done is None and self.proc.poll() is None:
            if self.waiting:
                self.waiting = False
                self.tell('0')
                line = self.proc.stdout.readline()
                if line.startswith('DONE '):
                    self.done = json.loads(line[5:])
                    self.m.instructions = self.done['instructions']
            self.proc.stdin.close()
            self.proc.wait()
        return self.done

    def window(self):
        self.close()
        return ''.join(t for _d, t in self.dev.log[self.log0:])


# ---------------------------------------------------------------- N PEs
class MultiPim:
    """PIMOS on N PE threads (ref/native's `serve`, ref/native/demo.py's
    Demo) behind psi/kl1dev.py's session: its PimSide's place, the device a
    Kl1DevFep (SIMPOS's files, windows and string I/O), booted from the
    slim machine (M5_CACHE, or LINK.pkl collected: ref/pimm/m5_boot.py).

    LIVE False: run() is blocking, the exchanges in turn as kl1dev's.  True
    (the launcher): PIMOS runs on a thread of its own while SIMPOS goes on;
    run() starts it and waits WAIT_S for packets, pending() says whether
    there are any.  LABEL: OURS, both; the machines ran apart."""
    WAIT_S = 0.004              # a quick answer is taken in the same exchange

    def __init__(self, link, n=4, live=False, heap=None):
        import shutil
        import tempfile
        import threading
        root = tempfile.mkdtemp(prefix='pim_demo_', dir=os.environ.get('PE_NATIVE_TMP') or None)
        os.environ['PE_NATIVE_TMP'] = root
        os.environ['PE_NATIVE_THREADS'] = '1'
        sys.path.insert(0, os.path.join(PIM, 'ref', 'native'))
        import fep as fepm
        import kl1dev
        import m5_boot as m5
        import m6_mgtpn as m6
        import pe_native
        import demo
        pe_native.install()
        blob, loaded, _info = m5.slim(link)
        plain = fepm.Fep

        def device(*a, **k):
            # Demo makes its FEP by this name
            fepm.Fep = plain
            k.pop('fs', None)
            d = kl1dev.Kl1DevFep(*a, **k)
            d.paths = []
            return d
        fepm.Fep = device
        try:
            self.demo = demo.Demo(blob, loaded, n, 1000000, heap or m6.HEAP_LIMIT)
        finally:
            fepm.Fep = plain
        self.dev, self.n, self.live = self.demo.dev, n, live
        self.stop_of = demo.stop_of
        self.m = Counts()
        self.wall, self.gos, self.reductions = 0.0, 0, [0] * n
        self.lock = threading.Condition()
        self.queue = []             # LIVE: the PSI's packets for PIMOS
        self.busy = False
        self.late = [False]         # a packet was given to a running PIMOS
        self.error = None
        self.root = root

        def end():
            try:
                pe_native._close()
            finally:
                shutil.rmtree(root, ignore_errors=True)
        import atexit
        atexit.register(end)
        if live:
            put = self.dev.from_psi
            self.put = put
            self.dev.from_psi = self.queue.append
            threading.Thread(target=self.work, daemon=True).start()

    def go(self):
        t = time.perf_counter()
        _text, r = self.demo.go([])
        self.wall += time.perf_counter() - t
        self.gos += 1
        self.m.instructions = sum(r['instructions'])
        self.reductions = r['reductions']
        stop = self.stop_of(r)
        if not stop.startswith('nothing left'):
            raise RuntimeError('PIMOS stopped: %s' % stop)

    def take(self):
        out, self.dev.to_psi = self.dev.to_psi, []
        return out

    def work(self):
        """LIVE: PIMOS's own thread"""
        late = self.late
        while True:
            with self.lock:
                while not self.busy:
                    self.lock.wait()
                q, self.queue[:] = list(self.queue), []
            try:
                for raw in q:
                    self.put(raw)
                before = len(self.dev.replies)
                self.go()
            except Exception as e:
                self.error = e
            with self.lock:
                # a packet given while the run was ending waits in the FEP:
                # another run takes it (unless PIMOS leaves it there)
                left = len(self.dev.replies)
                self.busy = self.error is None and (bool(self.queue) or 0 < left and (left != before or late[0]))
                late[0] = False
                self.lock.notify_all()

    def pending(self):
        return bool(self.dev.to_psi) or self.error is not None

    def run(self):
        if not self.live:
            self.go()
            return self.take()
        with self.lock:
            if self.queue or self.gos == 0:
                self.busy = True
                self.lock.notify_all()
            end = time.time() + (self.WAIT_S if self.gos else 300)
            while self.busy and not self.dev.to_psi and time.time() < end:
                # from_psi's packets reach a running PIMOS too: its PE 0
                # asks for them when it has nothing else to do
                while self.queue and self.gos:
                    self.late[0] = True
                    self.put(self.queue.pop(0))
                self.lock.wait(0.001)
        if self.error is not None:
            e, self.error = self.error, None
            raise e
        return self.take()
