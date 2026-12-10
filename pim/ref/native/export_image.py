#!/usr/bin/env python3
"""Export a pimm.py checkpoint (PROMPT.pkl) as the native emulator's
snapshot (OURS, multicore_plan.md S2 / A1).  Read-only on the pickle.

    pypy3 -I ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl OUTDIR

OUTDIR gets three files (format: ref/native/README.md "The snapshot"):

  mem.bin      the memory from the load address to hp, one little-endian
               u64 per cell: bit 63 set for a cell that is written
               (a dict key of pimm.py's _Mem), bits 32-39 the tag,
               bits 0-31 the value; 0 for a cell never written
  state.json   everything else of the machine that is machine state or
               that a run reads: registers, the argument and work
               registers, the counters and clocks, the heap pointer,
               the SCSI command that waits for the device, deadlock
               detection's tables, the stub table and the opcode-name
               tables the dispatch is built from
  fep.pkl      the FEP (ref/pimm/fep.py's Fep object), `loaded` and the
               checkpoint's info, pickled for the Python side
               (ref/native/fep_bridge.py), which keeps the FEP in Python

The checks: the machine is between runs (lockstep_shell.restore_ops's
assertions), memory below the heap is the image and the stubs, cell by
cell, and every cell is a (tag < 256, 32-bit value) pair.
"""
import json
import os
import pickle
import struct
import sys
import time
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
ASM = os.path.join(HERE, '..', '..', 'asm')
sys.path.insert(0, PIMM)
sys.path.insert(0, ASM)
import pimm  # noqa: E402
import kbndis  # noqa: E402
from census import atom_base  # noqa: E402

FORMAT = 1
PRESENT = 1 << 63


def cell(w):
    t, v = w
    if not (0 <= t < 256 and 0 <= v < 1 << 32):
        raise SystemExit('export: a word outside (u8, u32): %r' % (w,))
    return PRESENT | t << 32 | v


def word(w):
    return [w[0], w[1]] if w is not None else None


def name_tables(m):
    """The tables Machine.opname reads, by (tag, opcode): im.key's first
    name, the atom form's base name (census.atom_base), the function
    numbered opcodes' names (kbndis.functions) and the stub table's
    (Machine.optab)"""
    key = {'%d:%d' % k: v[0] for k, v in m.im.key.items() if k[0] in (0x22, 0x23)}
    atom = {}
    for op in range(256):
        try:
            b = atom_base(op)
        except ValueError:
            continue
        if (0x23, b) in m.im.key:
            atom[str(op)] = m.im.key[(0x23, b)][0]
    fns = {'%d:%d' % k: {str(x): nf[0] for x, nf in v.items()} for k, v in kbndis.functions().items()}
    optab = {'%d:%d' % k: v[0] for k, v in m.optab.items() if k[0] in (0x22, 0x23)}
    return dict(key=key, atom=atom, functions=fns, optab=optab)


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    pkl, out = argv[1], argv[2]
    t0 = time.time()
    with open(pkl, 'rb') as f:
        m, loaded, info = pickle.load(f)
    print('export: loaded %s in %.0f s' % (pkl, time.time() - t0), file=sys.stderr)
    # between runs (lockstep_shell.restore_ops)
    assert m.rq == 0 and m.mq == 0 and m.mwh == 0 and m.mwt == 0 and m.shoen == 0, 'not between runs'
    assert m.alarm_var is None and m.tick_skip == 0, 'an alarm armed'
    assert not getattr(m, 'heap_lo', None) and not m.gc_request, 'collected (R7G)'
    assert m.heap_alert_var is None and getattr(m, 'profile_record', None) is None
    assert type(m) is pimm.Machine and m.tr is None
    os.makedirs(out, exist_ok=True)
    load, hp = m.load, m.hp
    mem = m.mem
    cells = m.cells
    n = len(cells)
    for i in range(pimm.HEAP):
        if i < n:
            assert dict.get(mem, load + i) == list.__getitem__(cells, i), 'static cell %d' % i
        else:
            assert load + i not in mem, 'static cell %d written' % i
    lo_addr = min(mem)
    hi_addr = max(mem)
    assert lo_addr >= load and hi_addr < hp, (lo_addr, hi_addr, hp)
    buf = array('Q', bytes(8 * (hp - load)))
    gaps = hp - load
    get = dict.get
    for a in range(load, hp):
        w = get(mem, a)
        if w is not None:
            buf[a - load] = cell(w)
            gaps -= 1
    if sys.byteorder != 'little':
        buf.byteswap()
    with open(os.path.join(out, 'mem.bin'), 'wb') as f:
        buf.tofile(f)
    print('export: mem.bin %d cells, %d never written (%.0f s)' % (hp - load, gaps, time.time() - t0),
          file=sys.stderr)
    void, alone = m.dl_tables()
    scsi = []
    for c in m.scsi_waiting:
        scsi.append(dict(unit=c['unit'], lun=c['lun'], cdb=list(c['cdb']), length=c['length'],
                         dir=c['dir'], buf=list(c['buf']), word=word(c['word']), cdbw=word(c['cdbw']),
                         outs=[word(o) for o in c['outs']]))
    d = m.__dict__
    state = dict(
        format=FORMAT, load=load, size=m.size, hp=hp, heap=pimm.HEAP, image_cells=len(m.im.cells),
        code_cells=n, cells_gaps=gaps,
        reg=[word(w) for w in m.reg], argv=[word(w) for w in m.argv],
        wk=[word(w) for w in d['wk']] if 'wk' in d else None,
        sp=m.sp, sp_single=m.sp_single, pc=d.get('pc'),
        rq=m.rq, shoen=m.shoen, chain=m.chain, next_atom=m.next_atom,
        steps=m.steps, reductions=m.reductions, nsusp=m.nsusp,
        builtin_waits=m.builtin_waits, goal_waits=m.goal_waits,
        scsi_commands=m.scsi_commands, scsi_deferred=m.scsi_deferred, scsi_waiting=scsi,
        heap_limit=m.heap_limit, gc_count=getattr(m, 'gc_count', 0),
        dl_void=sorted(void), dl_alone=[[g, v] for g, v in alone.items()],
        stubs={k: dict(addr=v['addr'], dirs=v['dirs'], words=v['words'], fn=v.get('fn'))
               for k, v in m.stubs.items()},
        names=name_tables(m),
        instructions_per_tick=pimm.INSTRUCTIONS_PER_TICK,
        loaded=word(loaded), prompt=info.get('prompt'),
        pimm_sha=os.popen('git -C %s hash-object pimm.py' % PIMM).read().strip(),
    )
    with open(os.path.join(out, 'state.json'), 'w') as f:
        json.dump(state, f)
    with open(os.path.join(out, 'fep.pkl'), 'wb') as f:
        pickle.dump((m.fep, loaded, info), f, protocol=4)
    print('export: done in %.0f s: %s' % (time.time() - t0, out), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
