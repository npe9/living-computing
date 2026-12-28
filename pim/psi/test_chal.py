#!/usr/bin/env python3
"""CHAL (IFS No.15, the hierarchical constraint logic programming
language, ICOT 1992) on kl0 with the SIMPOS stand-ins: psi/chal.py,
docs/apps_plan.md §4, psi/readme/chal.md.

The session is its README's (held, read in memory): the system menu's
CHAL item (INSTALL (3)), then in CHAL's window `['meeting.cal'].`,
`meeting:meeting1.`, `meeting:meeting2.` and `halt.`.  Each solution
CHAL prints after considering the soft constraints is the README's, line
for line as a set (RUNS-MATCHES on the answers).  What differs is listed
in psi/readme/chal.md and pinned here: the order of the lines and which
variable stands for another (the atom order: SIMPOS compares atoms by
their numbers, not modelled, kl0 orders them by name, OURS), the msec
(no clock) and the pathname putt writes.  The layout (the input on the
`?- ` line, the blank lines before ` yes`) is the README's since
2026-12-28, when putl/2 took its newline first (docs/simpos/putl_order.md).

Units: the reader, compiler, writer and machine rules the run needed,
each against its source (labels in the code).

Injections, OBSERVED (2026-12-08, pim-inject-run, 8/8 caught; spec
tools/injections/chal.json, python3 tools/inject_run.py ...):
  melt_heap: melt keeps heap vectors -> test_melt_stack_vectors,
    test_solutions_are_the_readme (no soft constraint solved)
  collate_atoms_reversed: atoms ordered Z..A -> test_before_soft, test_collate
  pool_no_system_ops: a pool without the system operators ->
    test_before_soft, test_listed_differences, test_pool_default,
    test_runs_to_halt, test_solutions_are_the_readme (the session never
    ends: its child process is killed at LIMIT s; with a SIGALRM in this
    process instead, the whole file hung past 900 s)
  window_putt_no_pool: window putt/2 without its pool -> test_before_soft
  putt_singletons_unnamed: a singleton written `_` (the CHAL-era rule) ->
    test_putt_repeated_variables
  identical_as_equal: `=:=` as blt 62 -> test_compiler_rules
  class_send_refused: `Class:m(#Class)` refused -> test_before_soft,
    test_listed_differences, test_named_class_send, test_runs_to_halt,
    test_solutions_are_the_readme
  putf_d_trailing: putf \\d writes a space after -> test_buffer_putf_putc_end,
    test_listed_differences
"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import chal  # noqa: E402
import espc  # noqa: E402
import esp_reader  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_files  # noqa: E402

_RUN = []


LIMIT = 300      # s; the session takes about 7 s (2026-12-08)


def session():
    """(stop, window text) of the README's session, run once in a child
    process (`psi/chal.py run`) killed after LIMIT s: a loop in the held
    code (e.g. a gett that never reads) fails the tests instead of hanging
    the suite.  A SIGALRM in this process did not stop such a loop
    (OBSERVED 2026-12-08, pool_no_system_ops: 900 s)"""
    if not _RUN:
        try:
            p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'chal.py'), 'run'],
                               capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            _RUN.append(('timeout after %d s' % LIMIT, ''))
            return _RUN[0]
        out = p.stdout
        if p.returncode != 0 or not out.startswith('stop: '):
            _RUN.append(('crashed: %s' % p.stderr[-500:], ''))
            return _RUN[0]
        stop, _, text = out.partition('\n')
        _RUN.append((stop[len('stop: '):], text[:-1] if text.endswith('\n') else text))
    return _RUN[0]


def readme_session():
    """the README's printed session, `?- ['meeting.cal'].` to `?- halt.`"""
    t = chal.text('README')
    i = t.index("?- ['meeting.cal'].")
    j = t.index('?- halt.', i)
    return t[i:j + len('?- halt.')]


def answers(text, goal):
    """{'before': [lines], 'after': [lines]} of GOAL's answer in TEXT"""
    i = text.index(goal)
    b = text.index('Before considering soft constraints', i)
    a = text.index('After considering soft constraints', b)
    s = text.index('solution\n', a)
    e = text.index('solutionend', s)
    lines = lambda x: [ln.strip() for ln in x.split('\n') if ln.strip()]
    return {'before': lines(text[b + 35:a]), 'after': lines(text[s + 9:e])}


class Package(unittest.TestCase):
    def test_compiles_whole(self):
        # the fourteen files cont_inc.esp includes, unedited: 19 classes,
        # nothing dropped, failed or refused (171 refused before the
        # 2026-12-08 reader and compiler rules)
        ts, rep = chal.compile_package()
        self.assertEqual(len(ts), 19)
        self.assertEqual((rep['dropped'], rep['failed'], rep['refused']), ([], {}, []))
        self.assertEqual(len(chal.include_order()), 14)

    def test_login_item(self):
        held = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
        self.assertIn('{"CHAL", chal##cal_start}', chal.login_com_text('x ' + held + ' y'))


class Session(unittest.TestCase):
    def test_runs_to_halt(self):
        stop, text = session()
        self.assertIn('has ended', stop)               # halt ends CHAL's process
        self.assertTrue(text.rstrip().endswith('halt.'))

    def test_solutions_are_the_readme(self):
        # RUNS-MATCHES: each solution after the soft constraints, as a set
        # of lines, is the README's
        _stop, text = session()
        rd = readme_session()
        for g in ('meeting:meeting1.', 'meeting:meeting2.'):
            ours, theirs = answers(text, g), answers(rd, g)
            self.assertEqual(sorted(ours['after']), sorted(theirs['after']), g)
            self.assertEqual(len(ours['after']), 12)

    def test_before_soft(self):
        # the hard constraints' answer: the README's equations, with each
        # variable class written by another member (the atom order, OURS):
        # the README writes p(tue) for c(tue), so here c(tue) = p(tue) is
        # `p(tue) = c(tue)`, and its p(wed)*p(tue) = 1++p(tue)++p(wed) is
        # `c(wed)*c(tue) = 1++c(tue)++c(wed)`
        _stop, text = session()
        rd = readme_session()
        for g in ('meeting:meeting1.', 'meeting:meeting2.'):
            ours, theirs = answers(text, g)['before'], answers(rd, g)['before']
            self.assertEqual(len(ours), len(theirs), g)
            self.assertIn('c(wed)*c(tue) = 1++c(tue)++c(wed) .', ours)
            self.assertIn('p(wed)*p(tue) = 1++p(tue)++p(wed) .', theirs)
            # the ground ones are the same
            ground = lambda ls: sorted(x for x in ls if re.match(r'^[a-z]\([a-z]+\) = [01] \.$', x))
            self.assertEqual(ground(ours), ground(theirs), g)
        self.assertIn('p(tue) = c(tue) .', answers(text, 'meeting:meeting1.')['before'])
        self.assertIn('c(tue) = p(tue) .', answers(rd, 'meeting:meeting1.')['before'])

    def test_listed_differences(self):
        # psi/readme/chal.md "The comparison": the pathname (get_fullpath_name
        # appends the current directory; the README shows the name alone),
        # 0 msec (no clock: standin/time.esp).  The layout is the README's
        # since 2026-12-28 (putl/2 writes its newline first,
        # docs/simpos/putl_order.md): the input on the `?- ` line, a blank
        # line before ` yes` (KNOWN-PLAINTEXT, the README)
        _stop, text = session()
        rd = readme_session()
        self.assertIn('">sys>user>pmpsi>meeting.cal" is generated.\n\n yes\n\n?- meeting:meeting1.', text)
        self.assertIn('"meeting.cal" is generated.\n\n yes\n\n?- meeting:meeting1.', rd)
        self.assertEqual(text.count('solutionend\n\n  0msec\n\n yes\n'), 2)
        self.assertEqual(len(re.findall(r'solutionend\n\n  \d+msec\n\n yes\n', rd)), 2)
        self.assertTrue(text.startswith("?- ['meeting.cal'].\n"))
        self.assertTrue(rd.startswith("?- ['meeting.cal'].\n"))


class Units(unittest.TestCase):
    def setUp(self):
        self.m = K.Machine(espc.library([]))

    def test_putt_repeated_variables(self):
        # unparse: every variable named (A, B, ...) in order of first
        # occurrence, a singleton too (txtstrct, 2026-12-08: KNOWN-PLAINTEXT
        # the held 1002_2.init; it was `_` for a singleton before)
        x, y = K.Var(), K.Var()
        t = K.Vec([K.Atom('f'), x, y, x])
        self.assertEqual(simpos_files.unparse(K, t), 'f(A,B,A)')

    def test_putt_operators(self):
        a, b, c = K.Atom('a'), K.Atom('b'), K.Atom('c')
        V = lambda *xs: K.Vec(list(xs))
        u = lambda t: simpos_files.unparse(K, t)
        self.assertEqual(u(V(K.Atom(':-'), a, V(K.Atom(','), b, c))), 'a:-b,c')
        self.assertEqual(u(V(K.Atom(':'), a, V(K.Atom('='), b, 1))), 'a:(b=1)')
        self.assertEqual(u(V(K.Atom('public'), V(K.Atom(','), a, b))), 'public a,b')       # reads back: `,` 1000 < public's 1150
        self.assertEqual(u(V(K.Atom('-'), 1)), '-(1)')
        self.assertEqual(u(V(K.Atom('#'), a)), '#a')
        self.assertEqual(u(V(K.Atom(':'), a, V(K.Atom('='), b, c, a))), "a:'='(b,c,a)")
        self.assertEqual(u(K.Cons(V(K.Atom('->'), a, b), K.NIL)), '[(a->b)]')
        self.assertEqual(u(V(K.Atom('::'), a, b)), "'::'(a,b)")

    def test_pool_default(self):
        # a pool starts with the system operators: meeting.cal's first
        # clause reads with only CHAL's own added (esp_reader module doc)
        got = esp_reader.read_terms(K, ':- public meeting1/0, meeting2/0.', pool=[('::=', 'xfx', 200)])
        self.assertEqual(repr(got), '[{:-,{public,{,,{/,meeting1,0},{/,meeting2,0}}}}]')
        self.assertEqual(repr(esp_reader.read_terms(K, 'f(public, mode).', pool=[])),
                         '[{f,public,mode}]')

    def test_melt_stack_vectors(self):
        # what stack_to_heap_vector/2 (freeze) made, not any heap vector
        # (the held words give that back itself, F6-22)
        v = K.frozen_copy(K.Vec([K.Atom('a'), K.Vec([K.Atom('b')])]))
        out = K.melted_copy(v, {})
        self.assertFalse(out.heap)
        self.assertFalse(out.args[1].heap)

    def test_collate(self):
        C = K.Machine._collate
        V = lambda *xs: K.Vec(list(xs))
        self.assertEqual(C(V(K.Atom('c'), K.Atom('mon')), V(K.Atom('c'), K.Atom('tue'))), -1)
        self.assertEqual(C(V(1, 2), V(1)), 1)                  # length first
        self.assertEqual(C(K.Atom('x'), 3), -1)                # atom < integer
        self.assertEqual(C(V(1), V(1)), 0)
        self.assertIsNone(C(K.Var(), 1))

    def test_named_class_send(self):
        T = '''class u has
:m(C, X) :- u:n(#u, X);
:n(C, X) :- X = 7;
end.'''
        ts, failed = espc.compile_text(T, 'user')
        self.assertEqual((failed, ts[0].refusals), ({}, []))
        m = K.Machine(espc.library(ts))
        (sol,) = K.call_class_method(m, 'user##u', 'm', [K.Var()])
        self.assertEqual(K.deref(sol[0]), 7)
        # another receiver: a send naming the class (decision F6-7, F6
        # ninth milestone; refused at compile before), which kl0 refuses
        # at run time when the receiver's class does not have u in its order
        ts, _f = espc.compile_text('class v has\n:m(C, X) :- u:n(#v, X);\nend.', 'user')
        self.assertEqual(ts[0].refusals, [])
        ts2, _f = espc.compile_text(T, 'user')
        m = K.Machine(espc.library(ts + ts2))
        with self.assertRaises(K.Refusal):
            K.call_class_method(m, 'user##v', 'm', [K.Var()])

    def test_buffer_putf_putc_end(self):
        # standard_io_buffer putf/3 (control.esp show_watch/2's format),
        # putc/2, putl/1, end_of_input/1 (psi/apps_simpos.py)
        m = K.Machine(espc.library(espc.standins(['standard_io_buffer', 'operator_pool'])))
        (r,) = K.call_class_method(m, 'simpos##standard_io_buffer', 'create', [K.Var()])
        b = K.deref(r[0])

        def send(name, *args):
            return [[K.resolve(a) for a in args] for _ in m.solve_send(b, name, list(args) + [b])]

        def s(text):
            x = K.Str('')
            x.text = text
            return x
        send('putf', s('\\n\\2b\\dmsec\\n'), K.Cons(1011, K.NIL))
        send('putc', 10)
        send('putl')
        (got,) = send('text_string', K.Var())
        self.assertEqual(K.deref(got[0]).codes()[0], 10)          # the newline code
        self.assertEqual(K.deref(m.get_slot(b, 'text')).text, '\n  1011msec\n\n\n')
        with self.assertRaises(K.Refusal):
            send('putf', s('\\Z'), K.NIL)
        self.assertEqual(len(send('end_of_input')), 0)
        send('reset')
        self.assertEqual(len(send('end_of_input')), 1)

    def test_reader_rules(self):
        # the esplex rules CHAL needed (asm/simpos_census/esplex.py)
        src = '''class t has
:a(C, X) :- X = (,);
:b(C, X) :- X = ``(f(Y));
end.'''
        ts, failed = espc.compile_text(src, 'user')
        self.assertEqual((failed, ts[0].refusals), ({}, []))
        m = K.Machine(espc.library(ts))
        (sol,) = K.call_class_method(m, 'user##t', 'a', [K.Var()])
        self.assertEqual(repr(K.deref(sol[0])), ',')

    def test_compiler_rules(self):
        src = '''class t has
:md(C, X, Y) :- Y = (X + 1) mod 3;
:dv(C, X, Y) :- Y = X div 2;
:id(C, X) :- X =:= X;
:id2(C, X, Y) :- X =:= Y;
:un(C, X) :- unify(X, 4);
:sg(C) :- unbound(Z);
end.'''
        ts, failed = espc.compile_text(src, 'user')
        self.assertEqual((failed, ts[0].refusals), ({}, []))
        m = K.Machine(espc.library(ts))
        call = lambda n, *a: K.call_class_method(m, 'user##t', n, list(a))
        self.assertEqual(K.deref(call('md', 5, K.Var())[0][1]), 0)
        self.assertEqual(K.deref(call('dv', 7, K.Var())[0][1]), 3)
        self.assertEqual(len(call('id', K.Atom('a'))), 1)
        # =:= is identical/2, blt 64 (espc COMPARE; kl0 runs 64 as 62)
        (p,) = [p for p in ts[0].preds() if p is not None and p.name == 'id2']
        self.assertIn(0x64, [c[3] >> 24 for c in p.cells if c[1] == 0x21])
        self.assertEqual(K.deref(call('un', K.Var())[0][0]), 4)
        self.assertEqual(len(call('sg')), 1)


if __name__ == '__main__':
    unittest.main()
