"""examds's PIMOS side on the native emulator (ref/native): the machine in the
binary, the FEP here, the packets for the PSI taken at its idle question.  OURS.

ref/native/fep_bridge.serve answers the binary's requests with fep.py's Fep; this
does the same with fep_bridge.BridgeFep (psi/), and stops at an IDLE request when
packets for the PSI are held (mendels.PimSide.run's place), so the PSI runs between
two of the binary's questions.  Nothing of the binary or of fep.py is changed."""
import json
import os
import pickle
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

BINARY = os.environ.get('PIMNATIVE_BIN') or os.path.join(HERE, '..', 'ref', 'native', 'target',
                                                         'release', 'pimnative')


def text(raw):
    """a written file's bytes as text (fep.unjis; an element below 20h itself)"""
    import fep as fepm
    return ''.join(chr(raw[i + 1]) if raw[i] == 0 and raw[i + 1] < 0x20 else fepm.unjis(raw[i:i + 2])
                   for i in range(0, len(raw), 2))


class NativePim:
    """PIMOS from SNAP (export_image.py's directory), TYPED at its prompt; run()
    is mendels.PimSide.run's contract: run until the packets for the PSI are the
    only thing left, and return them; [] when PIMOS waits for the PSI, or has ended"""

    def __init__(self, snap, typed, budget, heap_limit, bridged=(601,)):
        import fep_bridge as FB
        import ifs_sweep as X
        import longrun_ipl as L
        with open(os.path.join(snap, 'fep.pkl'), 'rb') as f:
            dev, _loaded, _info = pickle.load(f)
        dev.__class__ = type('ExamdsFep', (FB.BridgeFep,), dict(BRIDGED=bridged))
        dev.bridged, dev.to_psi = set(), []
        X.install_write_files(dev)
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        dev.script = [('getl', ln) for ln in typed]
        self.dev, self.log0 = dev, len(dev.log)
        self.proc = subprocess.Popen(
            [BINARY, 'run', snap, '--pipe', '--budget', str(budget), '--heap-limit', str(heap_limit)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.done, self.asked, self.first = None, False, None
        self.seen = self.continued = 0

    def say(self, ans):
        self.proc.stdin.write(ans + '\n')
        self.proc.stdin.flush()

    def start(self):
        """run() begun in a thread, up to the first packets for the PSI; the
        first run() waits for it and returns them"""
        import threading
        box = []

        def go():
            try:
                box.append(self.step())
            except Exception as e:      # given to the caller by run()
                box.append(e)
        t = threading.Thread(target=go, daemon=True)
        t.start()
        self.first = (t, box)

    def run(self):
        if self.first:
            (t, box), self.first = self.first, None
            t.join()
            if isinstance(box[0], Exception):
                raise box[0]
            if box[0]:
                return box[0]
        return self.step()

    # the listener's `!! Exception (N msec)? ` for a goal the program left
    # waiting for ever, found by a collection (e-listener.tex "Commands
    # Available for Input in Reporting Errors", its own example a batch GC's):
    # `c`, "executes the true goal (the goal to perform nothing) .. and
    # continues execution".  OURS input, typed for a deadlock only
    CONTINUED = '*** Deadlock detected during GC.'

    def go_on(self):
        win = self.window()[self.seen:]
        if not self.dev.script and win.endswith(' msec)? ') and '!! Exception (' in win[-40:] \
                and self.CONTINUED in win:
            self.seen += len(win)
            self.continued += 1
            self.dev.script = [('getl', 'c')]

    def step(self):
        import fep as fepm
        dev = self.dev
        if self.done is not None:
            return []
        if self.asked:                  # the IDLE question left open: the PSI has answered
            if not (dev.replies or dev.idle()):
                return []               # nothing new: the question stays open (`0` ends the run)
            self.asked = False
            self.say('1')
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError('pimnative ended without DONE (status %s)' % self.proc.wait())
            line = line.rstrip('\n')
            if line.startswith('DONE '):
                self.done = json.loads(line[5:])
                self.proc.stdin.close()
                self.proc.wait()
                return []
            f = line.split(' ')
            if f[0] == 'IDLE':
                self.go_on()
                if dev.to_psi:
                    self.asked = True
                    out, dev.to_psi = dev.to_psi, []
                    return out
                if not dev.idle():
                    self.asked = True
                    return []
                ans = '1'
            elif f[0] == 'MAXBUF':
                ans = str(dev.MAX_BUFFER)
            elif f[0] == 'CMD':
                dev.ticks = int(f[6])
                try:
                    got = dev.command(int(f[1]), int(f[2]), bytes.fromhex(f[3]), int(f[4]),
                                      int(f[5]), b'' if f[7] == '-' else bytes.fromhex(f[7]))
                    ans = 'NONE' if got is None else 'OK %d %s' % (got[0], got[1].hex() if got[1] else '-')
                except fepm.FepError as e:
                    ans = 'FEPERROR %s' % str(e).replace('\n', ' ')
            else:
                raise RuntimeError('pimnative asks %r' % line[:80])
            self.say(ans)

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])

    def finish(self):
        """the open idle question answered `0`: the machine's own end"""
        if self.asked:
            self.asked = False
            self.say('0')
            self.step()

    def stop(self):
        return self.done and self.done['stop']

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
