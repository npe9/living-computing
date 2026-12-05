#!/usr/bin/env python3
"""write_constant's injections (pimm.py Machine.i_write_constant, docs/
pimm_semantics.md "write_constant"): each a change to the instruction,
made in this process only (the class's method replaced before the
checkpoint is loaded and the programs forked), then oracle_suite's live
run of the named programs into DIR.  The files are not touched.  The
pattern is dl_inject.py's.

    pypy3 -I ref/pimm/wc_inject.py INJ PROMPT.pkl DIR [--jobs N] [NAME ...]
        then python3 -I ref/pimm/oracle_suite.py --report DIR

The injections, OBSERVED 2026-12-04 on the 8 programs that run
write_constant (t_write_cnst and the seven _e tests; the table in
docs/oracle_suite.md "Injections"):
  skip   one cell, not two: the constant cell decoded as the next
         instruction -> all 8 STOPS (`pc N is not an instruction:
         00:7fffffff` in b_arith_e, b_func_e; `30:...` a float in the
         other float tests; `00:5a5a5a5a` in b_logic_e)
  nosp   the structure pointer not moved on -> all 8 runs crash (FAILED,
         a KeyError in taken() reading a cell never written: 7 through
         apply, the _e tests' argument vector; write_cnst through
         read_variable, a list read in a head)
  cell   the opcode cell written, not the constant -> t_write_cnst STOPS
         (`wait_constant on a structure`); b_arith_e and b_f_arith_e
         stop earlier, and b_f_func1_e on another value, each refusing
         the opcode cell (tag 23h, `(35, 536870912)`) as a built-in's
         argument; the other four as unchanged
  int0   an integer constant written as 0, a float kept -> NOT CAUGHT:
         all 8 identical to the real run (outcome, stop, instructions).
         The two-cell integer form reaches only the _e tests, whose
         cases that read it (b_arith_e add00-add03, b_logic_e's
         16#"5A5A5A5A") print `a` or `*` either way here; recorded
         untested
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pimm  # noqa: E402
import oracle_suite  # noqa: E402

M = pimm.Machine


def inject(name):
    if name == 'skip':
        def i_write_constant(self, pc, x, y, z, c16):
            self.mem[self.sp] = self.cells[pc + 1]
            self._sp += 1
    elif name == 'nosp':
        def i_write_constant(self, pc, x, y, z, c16):
            self.mem[self.sp] = self.cells[pc + 1]
            return pc + 2
    elif name == 'cell':
        def i_write_constant(self, pc, x, y, z, c16):
            self.mem[self.sp] = self.cells[pc]
            self._sp += 1
            return pc + 2
    elif name == 'int0':
        def i_write_constant(self, pc, x, y, z, c16):
            k = self.cells[pc + 1]
            self.mem[self.sp] = (pimm.INT, 0) if k[0] & ~1 == pimm.INT else k
            self._sp += 1
            return pc + 2
    else:
        raise SystemExit('wc_inject: no injection %r' % name)
    M.i_write_constant = i_write_constant


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        return 2
    inject(a[0])
    oracle_suite.run(a[1:])
    return oracle_suite.report([a[2]])


if __name__ == '__main__':
    sys.exit(main())
