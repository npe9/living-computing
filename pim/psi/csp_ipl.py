#!/usr/bin/env python3
"""Milestone P5b step 4 (2026-12-02): the held console processor
(pimmcsp.ptf on psi/kl0.py) runs its boot command `ipl` against the
interface model psi/csp_machine.py, and the PE memory it writes (blt 83)
is compared, word for word, with what ref/pu/u3e_ipl.py's loader places.

    python3 -I psi/csp_ipl.py             run it, print the outcome
    python3 -I psi/csp_ipl.py --impl      run impl/1 first on the same machine

WHAT RUNS (labels as psi/csp_impl.py: HELD = the held CSP's own code;
OURS = wiring done here)

The machine and the main program are csp_impl's (csp_impl.machine(),
csp_impl.build(): the same OURS wiring, listed there).  Added here:
  - OURS  pimm_ipl.kbn and .sym placed in >sys>csp>PIMOS.DIR
          (csp_machine.place, SIMPOS_FILES: the placement INFERENCE from
          boot.init's "pimos:pimm_ipl.kbn" and login.com's define of pimos);
  - OURS  the slots ipl_file and sym_file set to boot.init's values through
          the held csp_boot_command commands/2 clauses {ipl_file, F} @48d-
          494 and {sym_file, F} @495-49c, as impl_file1 is for impl (no held
          reader of boot.init into these slots was found, csp_impl.py).
Then the boot command `ipl/1` runs as held code (csp_boot_command @95-c7):
get_mpc/get_pes/get_io, `$ipl`, pes:parameter(boot, PE number),
pes:get_pe/3, PE:load_kl1(ipl_file) (csp_micro_loader load_kl1/2 @5f,
open_file/5 -> $or$4/4's SIMPOS branch: binary_file open/5, size/2,
new_buffer/3, read/1, get_data/2, close/1; load_kl1/5 @1df: the header's
load address, size, start and module address, pseudo_mpc get_code_area/3
-> pseudo_memory set_code_area_top/3 (blt c4, memory_manager submit/3,
blt c1), put(ihp, ..), put(stadr, ..), load_5byte_mem/6 -> blt 83 per
word, $or$5/5's put(bmadr, ..)), pes:parameter(symbol, _, sym_file),
io:bang/1, completed(on, ipl).

The .sym file is NOT read by ipl: ipl/1 @b7-be hands its name to
pes:parameter/4, which keeps it in csp_parameters' slot `symbol` (OBSERVED,
pinned in psi/test_csp_ipl.py); only the .kbn is opened.

THE ORACLE (two-sided; the last write to each address counts)

u3e_ipl.py's loader is pimm.py's Machine (ref/pimm/pimm.py __init__: the
image's cells at load + i, then pimm.py's built-in stubs, OURS, and the
bench goal on the heap from load + 0x8000), plus u3_goals.boot's
parameter cells; for the IPL's three, `ihp` (10 : 4a) is pimm.py's own
heap pointer as an INT (u3_goals.py "start's heap-top routine", U2
boot_heap_top; OURS there), and `stadr`, `bmadr` are "NOT loaded"
(u3_goals.py, the '(10 : N)' note).  So:
  - image: the 18,300 cells at e0000000.. compared both ways;
  - the parameter cells: compared with u3e where it places one (ihp), and
    with asm/kbn.py's reading of the file's header (load + size, start,
    module; independent of the CSP's parse) for all three;
  - cells only one side places are listed (u3e's stubs and goal heap).
OBSERVED 2026-12-02: the image EQUAL, 18,300 of 18,300; the first
differing word is ihp at a000004a: the CSP puts {06, e000477c} (REF, the
end of the image), u3e's harness {00, e000c7cc} (INT, pimm.py's heap
pointer after its run).  stadr {26, e0001e81} and bmadr {27, e0001e25}
are the file header's start and module address; u3e places neither.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import kl0 as K  # noqa: E402
import csp_machine as CM  # noqa: E402
import csp_impl as I  # noqa: E402

# HELD: psdpim/SYSTEM.DIR/boot.init, its ipl line
# `ipl(on, "pimos:pimm_ipl.kbn", "pimos:pimm_ipl.sym")`
IPL_FILE = 'pimos:pimm_ipl.kbn'
SYM_FILE = 'pimos:pimm_ipl.sym'
# The cells of PIMM.PARAM's names (10 : N), address (10 << 28) + N:
# pimmcsp##csp_system_address_table (HELD-SOURCE, u3_goals.py's PARAM note):
# bmadr 73, ihp 74, stadr 75 (decimal)
PARAM_BASE = 0xa0000000
IHP, STADR, BMADR = PARAM_BASE + 74, PARAM_BASE + 75, PARAM_BASE + 73
TAG_REF, TAG_COD, TAG_MOD = 0x06, 0x26, 0x27    # asm/kbn.py TAGS: REFo, COD, MOD


def machine(max_steps=50000000):
    """csp_impl's machine with the IPL's files placed.  -> (m, psi)."""
    m, psi = I.machine(max_steps)
    CM.place(m, psi)
    return m, psi


def set_boot_slot(m, main, key, path):
    """boot.init's value into slot KEY of the main program, through the
    held csp_boot_command commands/2 clause {KEY, File} (OURS wiring, as
    csp_impl.set_impl_file)."""
    code = m.code('pimmcsp##csp_boot_command')
    ps = {(p.name, p.arity): p for p in m.lib.templates['pimmcsp##csp_boot_command'].locals}
    regs = [K.Vec([K.Atom(key), K.Str(path)]), main]
    try:
        for _ in m.solve((code, ps[('commands', 2)].offset), regs):
            break
    except K.Refusal as e:
        raise I.Stopped('commands/2', 'refused %s: %s' % (e.cause, e.detail))
    got = K.deref(m.get_slot(main, key))
    if not isinstance(got, K.Str) or got.text != path:
        raise I.Stopped('commands/2', 'slot %s is %r' % (key, got))
    return got


def run(max_steps=50000000, log=None, impl_first=False):
    """Build, set the files, (impl/1,) ipl/1.  -> dict(outcome, psi, m,
    main, steps, seconds, impl_writes)."""
    m, psi = machine(max_steps)
    out = dict(psi=psi, m=m, impl_writes=0)
    t = time.time()
    try:
        main = I.build(m, log)
        out['main'] = main
        if impl_first:
            I.set_impl_file(m, main)
            I.send(m, main, 'impl', [])
            out['impl_writes'] = len(psi.writes)
        set_boot_slot(m, main, 'ipl_file', IPL_FILE)
        set_boot_slot(m, main, 'sym_file', SYM_FILE)
        if log:
            log('OURS  ipl_file := "%s", sym_file := "%s" (boot.init) via held commands/2 @48d-49c'
                % (IPL_FILE, SYM_FILE))
        steps0 = m.steps
        I.send(m, main, 'ipl', [])
        out['outcome'] = 'success'
        out['ipl_steps'] = m.steps - steps0
    except I.Stopped as e:
        out['outcome'] = str(e)
    out['steps'] = m.steps
    out['seconds'] = time.time() - t
    return out


def header():
    """asm/kbn.py's reading of pimm_ipl.kbn's header (the oracle for the
    parameter cells, independent of the CSP): -> dict(load, size, start,
    module)."""
    import kbn
    got = kbn.decode(kbn.image())[0]
    return dict(load=got['load'], size=got['size'], start=got['start'], module=got['module'])


def u3e_placement():
    """What ref/pu/u3e_ipl.py's loader places: -> dict(image={addr: (tag,
    value)}, extra={addr: ..} (pimm.py's other cells before the first
    instruction), ihp=(tag, value) (u3_goals.boot's cell (10 : 4a), the
    heap pointer of pimm.py's machine after its traced run, U3.run))."""
    sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pu'))
    import u3e_ipl as E
    m0 = E.ipl_machine()
    n = len(m0.im.cells)
    image = {a: (t, v & 0xffffffff) for a, (t, v) in ((a, m0.mem[a]) for a in range(m0.load, m0.load + n))}
    extra = {a: m0.mem[a] for a in m0.mem.keys() if not m0.load <= a < m0.load + n}
    m, _snap, _steps, _ = E.ipl_trace()
    return dict(image=image, extra=extra, ihp=(E.pimm.INT, m.hp & 0xffffffff), load=m0.load, size=n)


def oracle(psi, u3e=None, hdr=None, since=0):
    """Compare the blt 83 writes from index SINCE on (the last write to
    each address) with u3e's placement and the file header.  -> dict."""
    u3e = u3e if u3e is not None else u3e_placement()
    hdr = hdr if hdr is not None else header()
    got, ctxs = {}, set()
    for ctx, a, t, v in psi.writes[since:]:
        ctxs.add(ctx)
        got[a & 0xffffffff] = (t, v & 0xffffffff)
    img = u3e['image']
    missing = sorted(a for a in img if a not in got)
    differ = sorted(a for a in img if a in got and got[a] != img[a])
    params = {IHP: (TAG_REF, (hdr['load'] + hdr['size']) & 0xffffffff),
              STADR: (TAG_COD, hdr['start']), BMADR: (TAG_MOD, hdr['module'])}
    outside = sorted(a for a in got if a not in img and a not in params)
    param_got = {a: got.get(a) for a in params}
    u3e_ihp = u3e['ihp']
    first = None
    for a in sorted(set(img) | {IHP}):
        want = img.get(a) if a in img else u3e_ihp
        if got.get(a) != want:
            first = (a, got.get(a), want)
            break
    return dict(writes=len(psi.writes) - since, addresses=len(got), contexts=sorted(ctxs),
                image=len(img), missing=missing, differ=differ, outside=outside,
                image_equal=not missing and not differ,
                params=param_got, params_as_header=param_got == params, header_params=params,
                u3e_ihp=u3e_ihp, ihp_equal_u3e=got.get(IHP) == u3e_ihp,
                u3e_only=len(u3e['extra']), first_difference=first,
                stadr_bmadr_in_u3e=False)


def _w(w):
    return '-' if w is None else '%02x:%08x' % w


def main(argv):
    log = print if '--steps' in argv else None
    r = run(log=log, impl_first='--impl' in argv)
    print('ipl: %s (%d steps, %.0f s)' % (r['outcome'], r['steps'], r['seconds']))
    psi = r['psi']
    o = oracle(psi, since=r['impl_writes'])
    print('blt 83: %d writes, %d addresses, contexts %s' % (o['writes'], o['addresses'], o['contexts']))
    print('image vs u3e_ipl loader: %d cells, missing %d, differ %d -> %s' % (
        o['image'], len(o['missing']), len(o['differ']), 'EQUAL' if o['image_equal'] else 'NOT EQUAL'))
    for a, w in sorted(o['params'].items()):
        name = {IHP: 'ihp', STADR: 'stadr', BMADR: 'bmadr'}[a]
        print('  %-5s %08x  CSP %s  file header %s  u3e %s' % (
            name, a, _w(w), _w(o['header_params'][a]), _w(o['u3e_ihp']) if a == IHP else 'not placed'))
    print('outside the image and the three cells: %d; u3e-only cells (stubs, goal heap): %d'
          % (len(o['outside']), o['u3e_only']))
    f = o['first_difference']
    print('first differing word: %s' % ('none' if f is None else '%08x CSP %s, u3e %s' % (f[0], _w(f[1]), _w(f[2]))))
    print('memory requests: %s; files opened: %s' % (psi.requests, psi.opened))
    print('completed/3: %s' % (K.resolve(psi.completed),))
    return 0 if r['outcome'] == 'success' and o['image_equal'] and o['params_as_header'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
