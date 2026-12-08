#!/usr/bin/env python3
"""The census route (boot0_shell.py's), as an importable driver: pimm.py
(a MODEL) on the held ipl:boot0/0 with the device attached, from the
start to the first "Shell>>" on the device's log.  boot0_shell.py is the
census's own instrumented copy; this module makes the same machine and
runs the same loop, with hooks, for F4's segmented runs
(ref/pu/f4_segments.py).  Same OURS as boot0_shell.py: getb_unit 1 -> 2
at the first open that is not the IPL's list or a .sav; m.ahead = True;
the alarm skip / idle loop as longrun_ipl.go.

The instruction index N is boot0_shell.py's: one per opname call (the
census's numbering: first new_atom 61,255; "Shell>>" 201,655,693).
Checked by `python3 route.py --marks` (pypy3 advised): it prints the
index of the first new_atom, of the first supply_atom_number and of
"Shell>>" on this driver, to compare with census_shell/summary.txt.
"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
for d in (os.path.join(PIM, 'ref', 'pimm'), os.path.join(PIM, 'asm')):
    if d not in sys.path:
        sys.path.insert(0, d)
import pimm  # noqa: E402
import fep as fepm  # noqa: E402
import ref_scsi as rs  # noqa: E402
import lockstep_ipll as ipll  # noqa: E402
import lockstep_cons as cons  # noqa: E402
import lockstep_file as lfile  # noqa: E402
import longrun_ipl as lr  # noqa: E402


class Counted(pimm.Machine):
    """pimm.Machine counting instructions as the census does (n: the
    index of the next instruction)"""
    n = 0

    def opname(self, pc):
        self.n += 1
        return pimm.Machine.opname(self, pc)


class _Tr(list):
    def append(self, s):
        pass

    def many(self, c, n):
        pass


pimm.TERSE.add(_Tr)


class Log(list):
    """the device's log; marks the first "Shell>>" (instruction index)"""
    shell = None

    def __init__(self, m):
        list.__init__(self)
        self.m = m

    def append(self, item):
        list.append(self, item)
        if self.shell is None and 'Shell>>' in str(item[1]):
            self.shell = self.m.n


def make(cls=Counted):
    """-> (m, dev): the machine with boot0's goal spawned and the device
    attached, as boot0_shell.py makes them"""
    m = cls()
    m.ahead = True
    m.tr = _Tr()
    list_bytes = rs.words_bytes(ipll.list_words())

    def open_file(path):
        name = cons.ascii_of(struct.unpack('>%dH' % (len(path) // 2), path))
        if name == rs.LIST:
            return list_bytes
        if name.startswith(rs.DIR):
            if name not in rs.FILES:
                rs.FILES[name] = rs.words_bytes(lfile.file_words(name[len(rs.DIR):]))
            return rs.FILES[name]
        if dev.getb_unit != 2:
            dev.getb_unit = 2
        return lr.kernel_file(path)

    dev = m.fep = fepm.Fep(open_file, list_dir=lr.home_listing)
    dev.log = Log(m)
    m.spawn(pimm.predicate(m.im, 'ipl', 'boot0/0'), [])
    return m, dev


def drive(m, dev, limit=10 ** 12, until=None):
    """boot0_shell.py's loop -> the stop reason.  until(m): a test after
    each run() return (True ends the drive, 'until')"""
    skips = 0
    try:
        while True:
            try:
                m.run(limit=limit)
            except pimm.Suspend:
                pass
            if dev.log.shell is not None:
                return 'Shell>> logged; machine dry'
            if until is not None and until(m):
                return 'until'
            if m.scsi_poll():
                skips = 0
                continue
            if m.alarm_var is not None:
                skips += 1
                if skips > 100:
                    return '100 alarms in a row'
                m.alarm_skip()
                continue
            skips = 0
            if not dev.idle():
                return 'nothing left to run, %d goals waiting' % m.nsusp
    except RuntimeError as e:
        return 'RuntimeError %s' % e
    except pimm.Unimplemented as e:
        return 'refused: %s' % e


def marks():
    """the census marks on this driver (instruction indexes)"""
    got = {}

    class M(Counted):
        def opname(self, pc):
            name = Counted.opname(self, pc)
            for w in ('new_atom', 'supply_atom_number'):
                if w not in got and name.startswith(w):
                    got[w] = self.n - 1
            return name
    t0 = time.process_time()
    m, dev = make(M)
    stop = drive(m, dev)
    print('first new_atom %s, first supply_atom_number %s, "Shell>>" logged at %s; stop %s;'
          ' %d instructions, %.0f s CPU' % (got.get('new_atom'), got.get('supply_atom_number'),
                                            dev.log.shell, stop, m.n, time.process_time() - t0))


if __name__ == '__main__':
    if '--marks' in sys.argv:
        marks()
