#!/usr/bin/env python3
"""The instructions and the export table's wrap that the rows of
ifs_rows_uncovered.py asked for (2026-12-27), on pimm.py and pimm_pe.py,
no checkpoint:

    python3 -I ref/pimm/test_uncovered_ops.py

The same cases as ref/native/tests/tiny.rs a_string_shifted_over_itself,
the_guard_or, and tests/pes.rs export_entries_wrap_over_those_in_use,
a_chain_near_the_heap_limit_is_cut,
a_shoen_still_short_after_a_grant_asks_again and
a_merger_output_bound_already_is_unified.  A bare Machine is made here (memory, registers); `builtin` is replaced by
the call of the operation itself, so the stub's waiting is not checked.

Injected into a private copy, OBSERVED 2026-12-27 (python3 -B: a patch of
the same size in the same second is hidden by a stale .pyc):
  Pos1 taken for Pos2 in the shifting form    shift right, shift left
  `a | b` made `a ^ b`                        or
  no wrap past the last entry                 export wrap
  no test for an entry in use                 export wrap
  `self.slit_at = 0` removed from alloc       slit near the heap limit
  resource_low again only without priorities  a grant that leaves it short
  no arm for a bound merger output            merger output closed twice, bound to 5
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pimm      # noqa: E402
import pimm_pe   # noqa: E402
from pimm_layout import SH_STATUS, SH_GOAL, SH_RSC_HI, SH_RSC_LO, SH_RSC_FLAGS, STARTED   # noqa: E402

INT, ATOM = pimm.INT, pimm.ATOM


class Mem(list):
    def block(self, a, cells):
        self[a:a + len(cells)] = cells


def bare(cls):
    m = object.__new__(cls)
    m.mem = Mem([(INT, 0)] * 4096)
    m.load, m.size, m.hp = 0, 4096, 1024
    m.reg = [(INT, 0)] * 256
    return m


def shift(p1, n, p2):
    m = bare(pimm.Machine)
    old = m.make_string(8, list(b'abcdefgh'))
    v = m.alloc(4)
    m.mem[v:v + 4] = [(INT, p1), old, (INT, n), (INT, p2)]
    m.cells = [(0, 0), (0, 0)]
    out = []
    m.builtin = lambda name, regs, f, elements=None: out.extend(f((INT, 3), (pimm.VECT0 + 8, v)))
    m.i_string_operation(0, 0, 1, 2, 0)
    return [bytes(m.need_string(x)[1]).decode() for x in (out[0], old)]


def guard_or(a, b):
    m = bare(pimm.Machine)
    m.reg[0], m.reg[1] = a, b
    m.guard_fail = lambda: 'fail'
    return m.i_or(0, 0, 1, 2, 0) or m.reg[2]


def wrap():
    p = object.__new__(pimm_pe.PE)
    p.pe, p.exports, p.next_export = 1, {}, 1
    got = []

    def take():
        e = p.next_entry()
        p.exports[e] = 1
        got.append(e)
    for _ in range(5):
        take()
    for e in (1, 2, 4, 5):
        del p.exports[e]
    p.next_export = pimm_pe.ENTRIES - 1
    for _ in range(4):
        take()
    return got


def near_limit():
    """(gc_request, slit_at) after each of two allocs, the second into the
    last 2,048 cells under the heap limit"""
    p = bare(pimm_pe.PE)
    p.size = 1 << 20
    p.heap_limit, p.heap_lo, p.slit_at = 1 << 16, p.hp, 'far'
    out = []
    for n in ((1 << 16) - 4000, 2000):
        p.alloc(n)
        out.append((p.gc_request, p.slit_at))
    return out


def allow(left, goal):
    """the reports of allow_shoen_resource_report, and the flag after, for
    a started shoen with `left` resource and `goal` parked on it"""
    p = bare(pimm_pe.PE)
    p.prio, p.homes, p.fpi, sh, out = [], {}, {}, 2048, []
    p.ran = lambda what: None
    for k, v in ((SH_STATUS, STARTED), (SH_GOAL, goal), (SH_RSC_HI, left >> 32 & 0xffffffff),
                 (SH_RSC_LO, left & 0xffffffff), (SH_RSC_FLAGS, pimm.RSC_REPORT_DISALLOWED)):
        p.mem[sh + k] = (INT, v)
    p.reg[0] = (pimm.SHREC, sh)
    p.builtin = lambda name, regs, f: f((pimm.SHREC, sh))
    report = pimm.Machine.report
    pimm.Machine.report = lambda self, sh, code, car=None: out.append(code)
    try:
        p.i_allow_shoen_resource_report(0, 0, 1, 0, 0)
    finally:
        pimm.Machine.report = report
    return out, p.mem[sh + SH_RSC_FLAGS][1]


def closed(bound):
    """a merger closing (with []) an output already bound to `bound`"""
    p = bare(pimm_pe.PE)
    p.ran = lambda what: None
    p.mem[2048] = bound
    try:
        p.merger_output((pimm.REF, 2048), pimm.NIL)
    except Exception as e:
        return type(e).__name__
    return p.mem[2048]


def main():
    bad = []

    def check(what, got, want):
        if got != want:
            bad.append(what)
            print('FAIL %s: %r, not %r' % (what, got, want))
    check('shift right', shift(2, 5, 1), ['abbcdefh', 'abcdefgh'])
    check('shift left', shift(1, 6, 2), ['acdefghh', 'abcdefgh'])
    check('shift nothing', shift(0, 0, 0), ['abcdefgh', 'abcdefgh'])
    check('or', guard_or((INT, 0xc), (INT, 0xa)), (INT, 0xe))
    check('or of an atom', guard_or((ATOM, 0xc), (INT, 0xa)), 'fail')
    check('export wrap', wrap(), [1, 2, 3, 4, 5, pimm_pe.ENTRIES - 1, 1, 2, 4])
    check('slit near the heap limit', near_limit(), [(True, 'far'), (True, 0)])
    check('a grant that leaves it short', allow(-5, 8), ([7, 6], 1))
    check('a grant that is enough', allow(5, 8), ([7], 0))
    check('short, no goal parked', allow(-5, 0), ([7], 0))
    check('merger output closed twice', closed(pimm.NIL), pimm.NIL)
    check('merger output bound to 5', closed((INT, 5)), 'Fail')
    print('test_uncovered_ops: %s' % ('FAIL (%d)' % len(bad) if bad else 'PASS (12 checks)'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
