"""The injections for pimm.py's body built-in exceptions and the guard and
unification changes of 2027-01-01 (docs/oracle_suite.md "Built-in
exceptions"): each a change to Machine made in this process only (the
method replaced before the checkpoint is loaded and the programs forked),
then oracle_suite's live run of the named programs into DIR.  The files
are not touched.  The pattern is wc_inject.py's.

    pypy3 -I ref/pimm/exc_inject.py INJ PROMPT.pkl DIR [--jobs N] [NAME ...]
        then python3 -I ref/pimm/oracle_suite.py --report DIR

The injections, with the programs each was run on and what was OBSERVED
(2027-01-01, the table in docs/oracle_suite.md):
  noraise  builtin_raise refuses, as before the change -> b_arith_e,
           b_logic_e, b_vector_e STOPS
  wrap     an add / subtract / multiply overflow wraps -> b_arith_e
           DIFFERS line 2
  kind     integer_overflow reported as illegal_input -> b_arith_e
           DIFFERS line 2
  shift    a shift count outside 0..31 taken modulo 32 -> b_logic_e
           DIFFERS line 2
  wcst     wait_constant of a structure succeeds -> check_cnst,
           jnon_type, wait_cnst DIFFERS
  getc     get_constant's failure refused -> get_cnst_e STOPS
  strg     two strings unify whatever their contents -> get_val_e
           DIFFERS line 7; atomfunc NOT caught (equal strings only)
  gsub     guard subtract wraps on overflow -> g_arith DIFFERS line 3
  raise0   raise with Tag 0 refused, as before -> b_raise_e, b_raise_s
           STOPS
  prio     calculate_priority_* out of range gives 0 -> b_pri_e
           DIFFERS line 2
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pimm  # noqa: E402
import oracle_suite  # noqa: E402

M = pimm.Machine


def inject(name):
    if name == 'noraise':
        def builtin_raise(self, e, operands, dirs, vals):
            raise pimm.Unimplemented(str(e))
        M.builtin_raise = builtin_raise
    elif name == 'wrap':
        M.int_result = staticmethod(lambda v, name: [(pimm.INT, v & 0xffffffff)])
    elif name == 'kind':
        old = M.int_result

        def int_result(v, name):
            try:
                return old(v, name)
            except pimm.BuiltinException as e:
                raise pimm.BuiltinException(str(e), pimm.EXC_ILLEGAL_INPUT, pos=1)
        M.int_result = staticmethod(int_result)
    elif name == 'shift':
        def i_b_shift_left(self, pc, x, y, z, c16):
            self.builtin('b_shift_left', [x, y, z], lambda a, b: [
                (pimm.INT, (self.need_int(a) << (self.need_int(b) & 31)) & 0xffffffff)])
        M.i_b_shift_left = i_b_shift_left
    elif name == 'wcst':
        def i_wait_constant(self, pc, x, y, z, c16):
            w, k = self.g_word(x), self.cells[pc + 1]
            if w is None:
                return self.guard_fail()
            if not self.atomic(w) and w[0] & ~1 != pimm.VECT0:
                return pc + 2
            if (w[0] & ~1, w[1]) != (k[0] & ~1, k[1]):
                return self.guard_fail()
            return pc + 2
        M.i_wait_constant = i_wait_constant
    elif name == 'getc':
        pimm.UNIFY_GOES_ON = tuple(n for n in pimm.UNIFY_GOES_ON if n != 'get_constant')
    elif name == 'strg':
        old = M.unify

        def unify(self, a, b):
            da, db = self.deref(a), self.deref(b)
            if da[0] & ~1 == pimm.STRG and db[0] & ~1 == pimm.STRG:
                return
            return old(self, a, b)
        M.unify = unify
    elif name == 'gsub':
        def i_subtract(self, pc, x, y, z, c16):
            a, b = self.g_int(x), self.g_int(y)
            if a is None or b is None:
                return self.guard_fail()
            self.reg[z] = (pimm.INT, (a - b) & 0xffffffff)
        M.i_subtract = i_subtract
    elif name == 'raise0':
        old = M.builtin_raise

        def builtin_raise(self, e, operands, dirs, vals):
            if str(e) == 'raise with tag 0':
                raise pimm.Unimplemented(str(e))
            return old(self, e, operands, dirs, vals)
        M.builtin_raise = builtin_raise
    elif name == 'prio':
        old = M.builtin_raise

        def builtin_raise(self, e, operands, dirs, vals):
            if str(e).startswith('calculate_priority_from_'):
                return [(pimm.INT, 0)]
            return old(self, e, operands, dirs, vals)
        M.builtin_raise = builtin_raise
    else:
        raise SystemExit('exc_inject: no injection %r' % name)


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
