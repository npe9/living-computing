#!/usr/bin/env python3
"""PIMOS on N PEs of the native emulator as the PIM/m side of a linked
application run: native_pim.NativePim's interface (dev, type, run, finish,
window) over ref/native/demo.py's System.  OURS.  For the programs whose
documentation asks for a machine of many processors (strtgysh: 64).

Booted from the LINK checkpoint (~/pim-checkpoints/LINK.pkl, or LINK=PATH),
not from PROMPT.pkl, which is one PE's: PIMOS boots on N PEs, one OS thread
a PE, and logs in as fep.LOGIN says.  So a live run is not repeated
instruction for instruction (threads); its tape is, by the PSI side alone.

How the PSI's packets meet a machine that is never idle: PIMOS's run is
one GO of the server, on a Python thread.  run() ends when PIMOS has sent
the PSI a packet: PE 0 then waits in its FEP command until the PSI has
answered (the other PEs go on).  What the PSI sends while goals run is
announced by the server's attention file, on which PE 0 polls its waiting
SCSI commands (src/threads.rs ATTENTION_REQ), as the real FEP's interrupt
would have it do."""
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'ref', 'native')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import native_pim as N  # noqa: E402

LINK = os.environ.get('LINK') or os.path.expanduser('~/pim-checkpoints/LINK.pkl')


def share_cells(heap_rest):
    """the N Python copies of the loaded machine hold one set of cell
    objects (a copy is about 1.1 M cells; 64 whole ones passed 15 GB), and
    every PE but 0, where the Shell and the compiler run, has HEAP_REST
    cells.  -> undo"""
    import pimm_pe
    setup, first = pimm_pe.PE.setup, {}

    def shared(self, system, k):
        mem = self.mem
        if not first:
            first.update((a, (a, w)) for a, w in mem.items())
        else:
            same = []
            for a, w in mem.items():
                f = first.get(a)
                same.append(f if f is not None and f[1] == w else (a, w))
            dict.clear(mem)
            dict.update(mem, same)
        got = setup(self, system, k)
        if k:
            self.heap_limit = heap_rest
        return got
    pimm_pe.PE.setup = shared

    def undo():
        pimm_pe.PE.setup = setup
        first.clear()
    return undo


class ManyPim:
    def __init__(self, n, lines=(), cls=None, prepare=None, heap_limit=24 << 20, heap_rest=16 << 20,
                 insurance=None, vectors_single=False, budget=10 ** 12, link=LINK):
        os.environ['PE_NATIVE_THREADS'] = '1'
        os.environ['PE_NATIVE_ATTENTION'] = '1'
        if vectors_single:
            os.environ['PIMNATIVE_VECTOR_MRB_OFF'] = '1'    # src/machine.rs new_vector_mrb
        if insurance:
            os.environ['PIMNATIVE_HEAP_INSURANCE'] = str(insurance)
        import demo
        import longrun_ipl as L
        import m5_boot as m5
        import pe_native
        pe_native.install()
        blob, loaded, _info = m5.slim(link)
        undo = share_cells(heap_rest)
        try:
            self.demo = d = demo.Demo(blob, loaded, n, 1000000, heap_limit)
        finally:
            undo()
        self.n, self.budget, dev = n, budget, d.dev
        d.go([])                    # the boot, the login, the Shell's prompt
        if cls is not None:
            dev.__class__ = cls
        dev.bridged, dev.to_psi = set(), []
        if prepare:
            prepare(dev)
        dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
        dev.script = [('getl', ln) for ln in lines]
        self.dev, self.log0 = dev, len(dev.log)
        self.at = threading.Condition()
        self.going, self.held, self.error, self.closing = False, False, None, False
        command = dev.command

        def handed(*a):
            """a FEP command, on the GO's thread; the PSI's turn after one
            that gave it a packet"""
            got = command(*a)
            if getattr(dev, 'to_psi', None):
                with self.at:
                    self.held = True
                    self.at.notify_all()
                    while self.held and not self.closing:
                        self.at.wait()
            return got
        dev.command = handed

    def type(self, *lines):
        self.dev.script += [('getl', ln) for ln in lines]

    def _go(self):
        d = self.demo
        try:
            d.srv._ask('GO %s %s %d %d' % (d.sid, d.srv.dir, 1000000, self.budget),
                       fep=self.dev, tape=d.s.pes[0].scsi_tape)
        except BaseException as e:
            self.error = e
        with self.at:
            self.going = False
            self.at.notify_all()

    def run(self):
        """PIMOS until it has a packet for the PSI, or nothing left to do
        but wait; -> the packets"""
        with self.at:
            if self.going:
                self.held = False
                self.at.notify_all()
                if self.dev.replies:
                    open(self.demo.srv.attn, 'w').close()
            else:
                if not self.dev.replies and not self.dev.idle():
                    return []
                self.going = True
                threading.Thread(target=self._go, daemon=True).start()
            while self.going and not self.held:
                self.at.wait()
        if self.error is not None:
            raise N.Stopped(repr(self.error))
        if not self.going:
            r = self.demo.last = self.demo.summary()
            if r.get('exc') is not None:
                raise N.Stopped(repr(r['exc']))
            if r['anomalies']:
                raise N.Stopped('anomalies: %r' % (r['anomalies_first'],))
        out, self.dev.to_psi = self.dev.to_psi, []
        return out

    def finish(self):
        """-> the last GO's summary, in the one-PE run's words"""
        r = self.demo.last
        out = dict(stop='still running' if self.going else r.get('stop') or repr(r.get('exc')), instructions=sum(r['instructions']),
                   reductions=r['reductions'], still_going=self.going)
        if self.going:
            self.demo.srv.proc.kill()       # ours: the server this object started
        return out

    def window(self):
        return ''.join(t for _d, t in self.dev.log[self.log0:])


if __name__ == '__main__':
    p = ManyPim(int(sys.argv[1]))
    p.type('cn')
    p.run()
    print(p.window())
    print(json.dumps(p.finish()))
