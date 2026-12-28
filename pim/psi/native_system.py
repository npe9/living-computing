"""PIMOS 3.6 on N PEs of the native emulator as the PIM/m side of a linked
application run (psi/app_link.py; native_pim.NativePim's interface: dev,
type(), run(), finish(), window()).  OURS, 2026-12-27.

Why beside native_pim.py, which plays one PE from the prompt's snapshot:
  - the program places goals on other nodes (seqanal's search runs on the
    nodes 1 to PE), or
  - it never waits, so PIMOS is never idle and its packets would never reach
    the PSI: here PIMOS runs in slices (serve.rs `GO ... slice:R`), the FEP
    polled after each round, and run() gives the PSI what there is.
PIM/m's goal priorities are kept (src/sched.rs), and the schedule is the
deterministic round-robin, so a run gives the same packets every time.

PIMOS is booted from slim.pkl (MULTICORE.md "Quick path"; M5_CACHE), with
fep.py's scripted login, in about a second."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'ref', 'native'),
           os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.append(_p)     # last: ref/native has a fep_bridge.py of its own

SLIM = os.path.expanduser('~/pim-checkpoints/slim.pkl')
# one round: this many goal switches a PE; a slice: this many rounds (OURS)
QUOTA, ROUNDS = [int(x) for x in os.environ.get("NS_SLICE", "1000,40").split(",")]


class NativeSystem:
    """N: the PEs; LINES typed at the shell; CLS, PREPARE as NativePim's.
    PIMOS boots and logs in with fep.py answering everything; CLS (the codes
    bridged to the PSI) from the shell's first prompt on"""

    def __init__(self, n, lines=(), cls=None, prepare=None, heap_limit=None):
        os.environ.setdefault('M5_CACHE', SLIM)
        os.environ.setdefault('PE_NATIVE_TMP', tempfile.mkdtemp(prefix='native_system_'))
        import demo
        import m5_boot as m5
        import m6_mgtpn as m6
        import pe_native
        pe_native.install()
        blob, loaded, _info = m5.slim('none')
        self.demo = demo.Demo(blob, loaded, n, 1000000, heap_limit or m6.HEAP_LIMIT)
        self.dev = dev = self.demo.dev
        if prepare:
            prepare(dev)
        import longrun_ipl as L
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        self.log0, self.done = 0, None
        text, _r = self.demo.go([])
        if not text.endswith('Shell>> '):
            raise RuntimeError('native_system: no prompt after the boot: %r' % text[-200:])
        if cls is not None:
            dev.__class__ = cls
            dev.bridged, dev.to_psi = set(), []
        self.log0 = len(dev.log)
        self.type(*lines)

    def type(self, *lines):
        self.dev.script += [('getl', ln) for ln in lines]

    def run(self):
        """PIMOS on until it waits, or a slice's end with packets for the
        PSI; -> the packets"""
        import native_pim as N
        d = self.demo
        if self.done is not None:
            raise N.Stopped(self.done['stop'])
        while True:
            d.srv.ask('GO %s %s %d %d slice:%d' % (d.sid, d.srv.dir, QUOTA, 10 ** 12, ROUNDS),
                      fep=self.dev, tape=d.s.pes[0].scsi_tape)
            r = d.last = d.summary()
            if r.get('exc'):
                self.done = dict(stop=json.dumps(r['exc']), instructions=sum(r['instructions']))
                raise N.Stopped(self.done['stop'])
            out = getattr(self.dev, 'to_psi', None) or []
            if out:
                self.dev.to_psi = []
            if out or r['stop'] != 'slice':
                self.slices = 0
                return out
            self.slices = getattr(self, 'slices', 0) + 1
            if self.slices % 100 == 0 and os.environ.get('APP_LINK_VERBOSE'):
                print('  %d slices: instructions %r, reductions %r, waiting %r, collections %r' % (
                    self.slices, r['instructions'], r['reductions'], r['nsusp'], r['collections']),
                    file=sys.stderr, flush=True)

    def finish(self):
        r = self.demo.last
        return self.done or dict(stop=r['stop'], instructions=sum(r['instructions']),
                                 reductions=r['reductions'])

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])
