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
    once before the run (the files served); BIND_MARKS: a bind keeps the
    reference's MRB as PDSS does (ref/native/src/machine.rs bind_marks)"""

    def __init__(self, snap, lines=(), cls=None, prepare=None, budget=10 ** 12, heap_limit=None, size=None,
                 bind_marks=False):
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
             '--heap-limit', str(heap_limit or X.HEAP_LIMIT)] + (['--size', str(size)] if size else []),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            env=dict(os.environ, PIMNATIVE_BIND_MARKS='1') if bind_marks else None)
        self.asked_idle = False     # an IDLE question left open
        self.done = None            # the binary's DONE line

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
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError('native_pim: the binary ended without DONE (%s)' % self.proc.wait())
            line = line.rstrip('\n')
            if line.startswith('DONE '):
                self.done = json.loads(line[5:])
                raise Stopped(self.done['stop'])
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
            line = self.proc.stdout.readline()
            assert line.startswith('DONE '), line[:80]
            self.done = json.loads(line[5:])
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.proc.wait()
        return self.done

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])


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
