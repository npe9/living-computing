#!/usr/bin/env python3
"""The atom supply at u3e's stop 475 (U3e, F3 family (C), 2026-12-07;
ref/pu/readme/u3e.md "U3e, F3 family (C): the atom supply").

    python3 ref/pu/u3e_atom.py [-v]          the checks, pinned
    python3 ref/pu/u3e_atom.py --inject NAME

u3e's firmware-order run stops at 475, new_atom (cell 11188,
ipl_loader:set_ipl_atoms/3). (10 : 68) is {INT, 0} there: START's
20b4 writes it. 1e45 sees an empty supply and takes the slow arm
1e54 -> 4e4f -> 4e84. These checks answer the brief's two questions.

1. order: which runs first in the held boot, the IPL's first new_atom
   or top:go1/4's supply_atom_number(512, 15872, _)?
   - What runs: pimm.py runs the held ipl:boot0/0 from a fresh machine,
     the whole body, top:go/4 included. The device ref/pimm/fep.py is
     attached as ref_scsi.boot attaches it, serving the held pimos.ipl.
   - Checked: the first new_atom is cell 11188 at instruction
     ORDER_PINNED. Before it, no supply_atom_number runs, no cell of
     top:go/4 .. go_pimos1/2 (17361-17481) runs, and no priority
     instruction runs.
   - Why: boot0's KL1-B code (asm/kl1decomp.py ipl; 7835-7868) enqueues
     top:go before ipl_loader:load/4, and the goal stack is LIFO. So
     load/4's goals run before top:go is picked, and atom_table/1 ->
     set_ipl_atoms/3 needs nothing from the files.
   - Label: INFERENCE. pimm.py's order stands in for the firmware's. It
     agreed with the firmware's to u3e 1150, the first priority event
     (plan decision 4), and no priority instruction runs here before
     the new_atom.
   - Device timing (a SCSI command that waits) can only suspend the file
     goals. load/4 sits above top:go on the stack either way.

2. supply: supply_atom_number on the held words (entry 1e5c), from a
   copy of the firmware's own state at 475.
   - Call 1 is top:go1/4's (512, 15872). The arguments are HELD (the
     decompiled held binary, ref/pimm/lockstep_atom.py).
   - Call 2 is (24576, 8192), the decompiled atom_number_server/7's
     first answer {Next + Size, Size} from Next = 16384, Size = 8192.
   - Set-up form (None, None): OURS, as new_atom's. 1e5c's 0d87 / 0d88
     load A[x] / A[y] themselves.
   - What the held words do (pinned, SUPPLY_PINNED):
     - Call 1, the empty-supply arm 1e6d (1e64 branches on (10 : 68)'s
       tag):
       - (10 : 68) := {ATOM, X}, the next atom; (10 : 69) := Y, the
         count. So X is the block's first number and Y its count.
       - The chain at (10 : 67) is walked (1e70-1e76, a wake 4d1a per
         entry). START left it [] = {ATOM, 0}, so none is woken. It is
         left [].
       - Done := INT 0 at once.
     - Call 2, the full-supply arm 1e65:
       - (10 : 6a) / (10 : 6b) := {ATOM, X} / Y, a second block held
         behind the first.
       - Done is a fresh variable (A3 := {REF, f2000014}).
       - (10 : 67) := a hook {06, f2000013} on a new goal record:
         R1b's record e0004f48, code {COD, 210} (the firmware's low
         D-code block), R16 9 -> a.
     - So the first call ends at once and the client asks again. The
       second call is held, with Done bound later: "give me more"
       (lockstep_atom.py's reading). The binder is not run here.
   - Label: HELD words, MODEL-STARTED state (ref/pu's run to 475).
   - This settles X / Y for the first call: (first number, count).
     docs/pimm_semantics.md left it open.

What it does NOT settle (the blockers, ref/pu/readme/u3e.md):
- The new_atom slow arm reads [3200 + k]. No held writer of 3000-33ff
  was found.
- The firmware saves the goal there and does not hand out an atom.
  pimm.py hands one out at once.
Nothing here moves u3e's pins.

INJECTIONS (--inject NAME), OBSERVED 2026-12-07, each fails only the
checks named:
  - order_go_first: top:go/4 is spawned above boot0's goals (OURS
    order). Fails: order (top:go/4's cells run from instruction 0; the
    first new_atom moves to 61715).
  - xy_swapped: call 1 is given (15872, 512). Fails: supply_1 ((10 : 68)
    and (10 : 69) take each other's values). supply_2 still passes: the
    full-supply arm's writes do not read the first block.
  - supply_form_off: no set-up form for supply_atom_number. Fails:
    supply_1 and supply_2 (both stop: no set-up form).
"""
import contextlib
import copy
import io
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import u3e_ipl as E  # noqa: E402
import pimm  # noqa: E402

U3, PU, SU = E.U3, E.PU, E.SU

# ---- 1. order -------------------------------------------------------------
NEW_ATOM_CELL = 11188           # ipl_loader:set_ipl_atoms/3's new_atom (u3e's 475)
TOP_CELLS = range(17361, 17482)  # top:go/4 .. top:go_pimos1/2 (asm/kl1decomp.py top)
ORDER_LIMIT = 62000
ORDER_PINNED = 61255            # instruction index of the first new_atom (0-based)
PRIORITY_OPS = ('enqueue_goal_with_priority', 'calculate_priority_from_minimum',
                'calculate_priority_from_current')
GO_FIRST = [False]              # injection order_go_first


class _Trace(list):
    def append(self, s):
        if s[0] == 'I':
            list.append(self, int(s.split()[1]))


def order():
    """pimm.py on the held ipl:boot0/0, the device attached as
    ref_scsi.boot attaches it -> (first new_atom index or None, names
    before it that should not be there)."""
    import ref_scsi as rs
    import lockstep_ipll as ipll
    import lockstep_cons as cons
    import lockstep_file as lfile
    import fep as fepm
    m = pimm.Machine()
    m.tr = _Trace()
    list_bytes = rs.words_bytes(ipll.list_words())

    def open_file(path):
        name = cons.ascii_of(struct.unpack('>%dH' % (len(path) // 2), path))
        if name == rs.LIST:
            return list_bytes
        if name.startswith(rs.DIR):
            if name not in rs.FILES:
                rs.FILES[name] = rs.words_bytes(lfile.file_words(name[len(rs.DIR):]))
            return rs.FILES[name]
        return None
    m.fep = fepm.Fep(open_file)
    m.spawn(pimm.predicate(m.im, 'ipl', 'boot0/0'), [])
    if GO_FIRST[0]:
        m.spawn(pimm.predicate(m.im, 'top', 'go/4'), [m.new_var() for _ in range(4)])
    try:
        while len(m.tr) < ORDER_LIMIT:
            try:
                m.run(limit=ORDER_LIMIT)
            except pimm.Suspend:
                pass
            if not m.scsi_poll():
                break
    except RuntimeError as e:
        if 'step limit' not in str(e):
            raise
    first, bad = None, []
    for i, pc in enumerate(m.tr):
        name = m.opname(pc)
        if name == 'new_atom':
            first = i
            break
        if name == 'supply_atom_number' or name in PRIORITY_OPS or pc in TOP_CELLS:
            bad.append('%s at %d (cell %d)' % (name, i, pc))
    return first, first is not None and m.tr[first] == NEW_ATOM_CELL, bad


# ---- 2. supply ------------------------------------------------------------
CALLS = [(512, 15872), (16384 + 8192, 8192)]   # HELD: top:go1/4; the server's first answer
XY_SWAPPED = [False]                           # injection xy_swapped
FORM = [(None, None)]                          # OURS, as new_atom's (injection supply_form_off)
SUPPLY_PINNED = {
    'supply_1': (23, None, [
        'M a0000068 00:00000000 -> 02:00000200',
        'M a0000069 00:00ff0000 -> 00:00003e00',
        'R03 3c:ffffffff -> 00:00000002',
        'A03 STALE -> 00:00000000']),
    'supply_2': (45, None, [
        'M a0000067 02:00000000 -> 06:f2000013',
        'M a000006a 00:00000000 -> 02:00006000',
        'M a000006b - -> 00:00002000',
        'M e0004f48 11:e0004f58 -> 3c:00000002',
        'M e0004f49 06:f2000011 -> 06:f2000013',
        'M e0004f4a 00:00003fff -> 06:f2000014',
        'M e0004f54 26:e000345e -> 26:00000210',
        'M e0004f55 00:00000000 -> 00:ffffffff',
        'M e0004f57 0a:e00047f0 -> 02:00000000',
        'M f2000013 11:f2000014 -> 0a:e0004f48',
        'M f2000014 11:f2000015 -> 08:00000000',
        'R03 00:00000002 -> 00:0000000d',
        'R15 3c:00ffffa3 -> 3c:00ffffa2',
        'R16 00:00000009 -> 00:0000000a',
        'R19 11:f2000013 -> 11:f2000015',
        'R1b 0a:e0004f48 -> 11:e0004f58',
        'A03 STALE -> 06:f2000014']),
}


def _fmt(w):
    return E.fmt_w(w) if w is not None else '-'


class _Done(Exception):
    pass


def _one(q, x, y):
    """Run supply_atom_number(x, y, ^A3) on q -> (words, stop, writes):
    memory, R and A writes (the W latches are scratch, not pinned)."""
    q.ir = (0x22, 0xb9 << 24 | 1 << 16 | 2 << 8 | 3)
    q.an[1], q.an[2], q.an[3] = (pimm.INT, x), (pimm.INT, y), PU.STALE
    mem0, r0, an0, n0 = dict(q.mem), dict(q.r), dict(q.an), len(q.trace)
    stop = None
    try:
        q.run(SU.setup(q, 'supply_atom_number'), limit=2000)
    except (PU.Unmodelled, KeyError) as e:
        stop = str(e)
    w = ['M %x %s -> %s' % (a, _fmt(mem0.get(a)), _fmt(q.mem.get(a)))
         for a in sorted(set(q.mem) | set(mem0)) if q.mem.get(a) != mem0.get(a)]
    for nm, d, d0 in (('R', q.r, r0), ('A', q.an, an0)):
        w += ['%s%02x %s -> %s' % (nm, n, _fmt(d0.get(n)), _fmt(d.get(n)))
              for n in sorted(set(d) | set(d0)) if d.get(n) != d0.get(n)]
    return len(q.trace) - n0, stop, w


def supply():
    """The two calls, one after the other, on a copy of the firmware's
    state at u3e's first new_atom -> {name: (words, stop, writes)}."""
    got = {}
    orig = SU.setup
    had = 'supply_atom_number' in SU.FORMS
    if FORM[0] is not None and not had:
        SU.FORMS['supply_atom_number'] = FORM[0]

    def setup(p, name):
        if SU.base(name) == 'new_atom':
            q = copy.deepcopy(p)
            for k, (x, y) in enumerate(CALLS):
                if k == 0 and XY_SWAPPED[0]:
                    x, y = y, x
                got['supply_%d' % (k + 1)] = _one(q, x, y)
            raise _Done()
        return orig(p, name)

    SU.setup = setup
    U3.PARAM_OURS[E.VECTOR_LIMIT_N] = E.VECTOR_LIMIT[0]
    for k, v in zip(E.ATOM_SUPPLY_N, E.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                U3.run(False, prog='ipl')
            except _Done:
                pass
    finally:
        SU.setup = orig
        U3.PARAM_OURS.pop(E.VECTOR_LIMIT_N, None)
        for k in E.ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
        if not had:
            SU.FORMS.pop('supply_atom_number', None)
    return got


def checks(verbose=False):
    res = []
    first, cell_ok, bad = order()
    ok = first == ORDER_PINNED and cell_ok and not bad
    res.append(('order', ok, 'first new_atom at instruction %s (cell %d), pinned %d; before it'
                ' no supply_atom_number, top:go cell or priority instruction%s'
                % (first, NEW_ATOM_CELL, ORDER_PINNED,
                   '' if not bad else ': ' + '; '.join(bad[:3]))))
    got = supply()
    for name, (words, stop, writes) in sorted(SUPPLY_PINNED.items()):
        g = got.get(name)
        ok = g == (words, stop, writes)
        detail = ('%d words, stop %s, %d writes' % (g[0], g[1], len(g[2]))) if g else 'not run'
        res.append((name, ok, detail + ('' if ok else ' (pinned %d words, stop %s, %d writes)'
                                         % (words, stop, len(writes)))))
        if g and (verbose or not ok):
            for ln in g[2]:
                res.append(('    ' + ln, True, '' if ln in writes else 'NOT PINNED'))
    return res


INJECT = {
    'order_go_first': lambda: GO_FIRST.__setitem__(0, True),
    'xy_swapped': lambda: XY_SWAPPED.__setitem__(0, True),
    'supply_form_off': lambda: FORM.__setitem__(0, None),
}


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    res = checks('-v' in argv)
    bad = 0
    for name, ok, detail in res:
        bad += not ok
        print('%s %s: %s' % ('ok  ' if ok else 'FAIL', name, detail))
    n = len([r for r in res if not r[0].startswith('  ')])
    print('u3e atom: %d checks, %s' % (n, 'PASS' if not bad else 'FAIL %d' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
