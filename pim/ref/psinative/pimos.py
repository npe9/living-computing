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
