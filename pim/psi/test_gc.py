#!/usr/bin/env python3
"""The garbage collector over kl0's heap model (S13, 2026-12-27):
psi/psigc.py, TM-1021.

    python3 -I psi/test_gc.py

Modes: TM-1021 Table 3 (what each mode collects, where it leaves NHB), the
heap trail, a missed root's loud stop.  Stacks: the trail squeezed with
choice points left, every solution still right.  Policy: 3.2's choice of
mode, the trigger.  Programs: an ESP program that makes garbage and keeps
structures, run with a collection after every few blocks, STRICT (nothing
kept for the host's sake), against the same run with none.

Injections, OBSERVED (tools/injections/gc.json, tools/inject_run.py):
  barrier_off              test_heap_trail, test_same_results
  heap_trail_not_marked    test_heap_trail, test_same_results
  every_write_entered      test_not_entered
  registers_not_a_root     test_same_results, test_trigger
  environments_not_a_root  test_same_results
  class_slots_not_a_root   test_few_freed_then_all, test_heap_trail, test_not_entered, test_same_results, test_table_3
  mode_2_moves_nhb         test_heap_trail, test_table_3
  mode_3_keeps_nhb         test_heap_trail, test_table_3
  not_destroyed            test_swept_is_loud
  host_holds_ignored       test_held_by_the_host
  trail_index_not_moved    test_choice_points_moved
  host_var_dropped         test_reachable_is_kept
  trail_not_squeezed       test_choice_points_moved, test_trail_squeezed
  code_does_not_matter     test_modes_chosen
  few_freed_ignored        test_few_freed_then_all
  no_trigger               test_trigger
  dropped_cells_not_counted test_trail_squeezed
  free_pages_not_counted   test_held_gc_checker
  code_not_in_the_heap     test_table_1
  menu_item_counts_only    test_garbage_collection_and_after_shut_down
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.pop('PSI_GC', None)
os.environ.pop('PSI_GC_EVERY', None)    # this file forces its own collections
import espc  # noqa: E402
import kl0 as K  # noqa: E402
import psigc  # noqa: E402

H = psigc.HEAP[0]
MM = 'simpos##memory_manager'
SRC = """class work has
attribute kept := 0;
:garbage(_, N, S) :- waste(N, 0, S);
:keep(C, N, S) :- new_heap_vector(V, N), C!kept := V, fill(V, N), sum(V, N, 0, S);
:again(C, N, S) :- V = C!kept, waste(50, 0, _), sum(V, N, 0, S);
:late(C, N, X) :- V = C!kept, new_heap_vector(W, 2), set_first(W, N), set_first(V, W),
        waste(50, 0, _), first(V, U), first(U, X);
:object(_, X) :- :new(#work, O), O!value := 5, waste(50, 0, _), X = O!value;
:frozen(C, X) :- freeze([1, {2, "ab"}, [3, 4]], F), C!kept := F, waste(50, 0, _),
        melt(C!kept, [_, {_, S}, [Y, Z]]), string(S, L, _), X = Y + Z + L;
:pick(_, X, Y) :- one(X), waste(20, 0, _), two(Y), X + Y > 4;
:collect(_, M, X) :- one(X), :collect_garbage(#memory_manager, M), X > 1;
:after(_, N, S) :- build(N, [S | _]), :collect_garbage(#memory_manager, 1);
instance
attribute value := 0;
local
build(0, []) :- !;
build(N, [N | L]) :- build(N - 1, L);
waste(0, S, S) :- !;
waste(N, S0, S) :- new_heap_vector(V, 3), set_first(V, N), first(V, X), waste(N - 1, S0 + X, S);
fill(_, 0) :- !;
fill(V, N) :- new_heap_vector(W, 1), set_first(W, N), set_vector_element(V, N - 1, W), fill(V, N - 1);
sum(_, 0, S, S) :- !;
sum(V, N, S0, S) :- vector_element(V, N - 1, W), first(W, X), sum(V, N - 1, S0 + X, S);
one(1); one(2); one(3);
two(1); two(2); two(3);
end.
"""
_TS = []


def machine():
    m = K.Machine(K.LB.Librarian(), max_steps=10000000)
    if not _TS:
        _TS.extend(espc.standins(['memory_manager']))
        ts, failed = espc.compile_text(SRC, 'user')
        assert not failed and not any(t.refusals for t in ts), failed
        _TS.extend(ts)
    for t in _TS:
        m.lib.add(t)
    m.reset()
    return m


def call(m, name, *args):
    return [[repr(x) for x in r] for r in K.call_class_method(m, 'user##work', name, list(args))]


@unittest.skipIf(H is None, 'no heap model: PSI_GC=off, or the engine of ref/psinative')
class Base(unittest.TestCase):
    def setUp(self):
        self.keep = (H.every, H.limit, psigc.STRICT[0], list(H.machines))
        H.machines.clear()                  # the other tests' machines are not this one's
        H.old, H.new, H.trail, H.stats, H.last, H.old_words = {}, {}, {}, [], None, 0
        H.words = H.count = H.asked = 0
        H.every, H.limit = 0, 1 << 60
        psigc.STRICT[0] = True
        self.m = machine()

    def tearDown(self):
        H.every, H.limit, psigc.STRICT[0] = self.keep[:3]
        H.machines.clear()

    def slot(self):
        return self.m.class_slots['user##work']


class Modes(Base):
    def heap(self, *args):
        """a heap vector held by the class slot `kept`"""
        v = K.Vec(list(args), heap=True)
        call(self.m, 'garbage', 1, K.Var())     # the class made
        self.m.set_slot(K.ClassRef('user##work'), 'kept', v)
        return v

    def test_table_3(self):
        v = self.heap(1, 2)
        K.Vec([9], heap=True)                   # dead
        s = H.collect(2)                        # the new area, NHB unchanged
        self.assertIn(id(v), H.new)
        self.assertGreater(s['freed'], 0)
        H.collect(3)                            # the new area, NHB := the top
        self.assertEqual((list(H.old), H.new), ([id(v)], {}))
        self.m.set_slot(K.ClassRef('user##work'), 'kept', 0)
        H.collect(2)
        H.collect(3)
        self.assertIn(id(v), H.old)             # an old cell that died: a new-area GC leaves it
        s = H.collect(1)                        # the whole heap
        self.assertEqual((H.old, H.new, s['freed']), ({}, {}, 3))

    def test_heap_trail(self):
        v = self.heap(0, 0)
        H.collect(3)
        w = K.Vec([7], heap=True)
        self.m.x[0], self.m.x[1], self.m.pc = v, w, (None, 0)
        self.m.op_set_first(None, 0, 0, 1, 0, 0)
        self.assertEqual(list(H.trail), [id(v)])
        self.m.op_set_first(None, 0, 0, 1, 0, 0)    # the GC bit: once
        self.assertEqual(list(H.trail), [id(v)])
        self.m.x.clear()
        H.collect(2)
        self.assertEqual(K.deref(v.args[0]).args, [7])
        self.assertEqual(list(H.trail), [id(v)])    # NHB unchanged: it still points to the new area
        H.collect(3)
        self.assertEqual((H.trail, id(w) in H.old), ({}, True))

    def test_not_entered(self):
        # a write that points nowhere new is not entered
        v = self.heap(0, 0)
        H.collect(3)
        self.m.x[0], self.m.x[1], self.m.pc = v, 5, (None, 0)
        self.m.op_set_first(None, 0, 0, 1, 0, 0)
        self.assertEqual(H.trail, {})

    def test_swept_is_loud(self):
        dead = K.Vec([1], heap=True)
        H.collect(1)
        with self.assertRaises(psigc.Swept):
            dead.args[0]

    def test_held_by_the_host(self):
        # not STRICT: a block Python holds, and what it points to, is kept
        psigc.STRICT[0] = False
        part = K.Vec([3], heap=True)
        part_id = id(part)
        mine = K.Vec([part], heap=True)
        del part
        K.Vec([4], heap=True)
        s = H.collect(1)
        self.assertEqual((s['held'], s['blocks']), (2, 1))
        self.assertEqual((mine.args[0].args, id(mine.args[0])), ([3], part_id))

    def test_cycle_is_garbage(self):
        psigc.STRICT[0] = False
        a = K.Vec([0], heap=True)
        a.args[0] = K.Vec([a], heap=True)
        del a
        self.assertEqual(H.collect(1)['blocks'], 2)


class Stacks(Base):
    def test_trail_squeezed(self):
        # 200 calls bind variables no choice point can undo
        self.assertEqual(call(self.m, 'after', 200, K.Var())[0][1], '200')
        self.assertGreater(H.last['trail_dropped'], 200)
        self.assertLess(H.last['after']['trail'], 5)
        # the figures: the entries and the cells only they reached are counted before
        self.assertEqual(H.last['before']['trail'] - H.last['after']['trail'], H.last['trail_dropped'])
        self.assertGreater(H.last['before']['global'] - H.last['after']['global'], 200)

    def test_solutions_after(self):
        for mode in (1, 2, 3):
            with self.subTest(mode):
                self.assertEqual([r[1] for r in call(self.m, 'collect', mode, K.Var())], ['2', '3'])

    def test_reachable_is_kept(self):
        # a variable the choice point's registers reach stays on the trail,
        # so that backtracking unbinds it; so does one only the host holds
        # (a caller's argument); one nothing holds goes
        m = self.m
        v, mine, dead = K.Var(), K.Var(), K.Var()
        m.x[0] = v
        m.stack.append(K.Choice((None, 0), m))
        for x in (v, dead, mine):
            m.bind(x, 1)
        del dead, x
        H.collect(1)
        self.assertEqual(m.trail, [v, mine])
        m.fail()
        self.assertEqual((v.ref, mine.ref), (None, None))

    def test_choice_points_moved(self):
        # entries under the oldest choice point go, and each choice point's
        # place on the trail moves down with what is left
        m = self.m
        a, b, c = K.Var(), K.Var(), K.Var()
        m.bind(a, 1)
        m.x[0], m.x[1] = b, c
        m.stack.append(K.Choice((None, 0), m))
        m.bind(b, 1)
        m.stack.append(K.Choice((None, 0), m))
        m.bind(c, 1)
        H.collect(1)
        self.assertEqual((m.trail, [ch.trail for ch in m.stack]), ([b, c], [0, 1]))
        m.fail()
        self.assertEqual((a.ref, b.ref, c.ref), (1, 1, None))
        m.cut_to(1)
        m.fail()
        self.assertEqual((a.ref, b.ref), (1, None))

    def test_on_backtrack(self):
        # Kappa-II's on_backtrack/2 (integrate-2, 2026-12-27): its goal and
        # the goal's variables are reached from the trail alone, and its ID
        # still names it when the entries under it have gone
        for reset in (False, True):
            m = machine()
            code = K.Syn('test', [('fail',)])
            old, inner = K.Var(), K.Vec([K.Atom('gene')], heap=True)
            m.bind(old, 1)                  # under the choice point: goes
            m.stack.append(K.Choice((code, 0), m))
            m.x[0], m.x[1] = K.CodeRef(code, 0), K.Vec([inner])
            m.op_on_backtrack(code, 0, 0, 1, 2, 0)
            i = m.x[2]
            m.x.clear()
            del inner
            H.collect(1)
            self.assertEqual(len(m.trail), 1)
            if reset:
                m.x[0] = i
                m.op_reset_on_backtrack(code, 0, 0, 0, 0, 0)
            m.fail()
            self.assertEqual([repr(a) for _g, a in m.wake or []], [] if reset else ['{{gene}}'])

    def test_machines_at_once(self):
        # two PSIs of a TCP/IP net run in two threads: nothing is collected
        # while both are there (psi/tcpip.py run; integrate-2, 2026-12-27)
        other = machine()
        self.m.tcpnet = object()
        self.assertEqual(H.collect(1)['n'], 1)
        other.tcpnet = object()
        self.assertEqual(H.collect(1)['n'], 1)          # the figures of the one before
        self.assertEqual(len(H.stats), 1)


class Policy(Base):
    def test_modes_chosen(self):
        call(self.m, 'keep', 4, K.Var())
        H.manage()
        self.assertEqual(H.last['mode'], 1)         # OURS: the first is of everything
        call(self.m, 'garbage', 100, K.Var())
        H.manage()
        self.assertEqual(H.last['mode'], 2)         # no new code
        ts, _ = espc.compile_text('class more has\n:a(_);\nend.\n', 'user')
        self.m.lib.add(ts[0])
        call(self.m, 'garbage', 100, K.Var())
        H.manage()
        self.assertEqual(H.last['mode'], 3)         # code made since

    def test_few_freed_then_all(self):
        H.manage()
        n = len(H.stats)
        self.live = K.Vec([K.Vec([i], heap=True) for i in range(50)], heap=True)
        call(self.m, 'garbage', 1, K.Var())
        self.m.set_slot(K.ClassRef('user##work'), 'kept', self.live)
        H.manage()
        self.assertEqual([s['mode'] for s in H.stats[n:]], [2, 1])

    def test_trigger(self):
        H.limit = 2000
        self.assertEqual(call(self.m, 'garbage', 3000, K.Var())[0][1], str(3000 * 3001 // 2))
        self.assertGreater(len(H.stats), 3)
        self.assertLess(sum(map(H.size, H.new.values())), 4000)     # kept near the limit


class Programs(Base):
    CALLS = [('garbage', 300), ('keep', 20), ('again', 20), ('late', 6), ('object',), ('frozen',),
             ('pick', K.Var), ('keep', 5), ('again', 5)]

    def run_all(self):
        self.m = machine()
        return [call(self.m, c[0], *[a() if a is K.Var else a for a in c[1:]], K.Var()) for c in self.CALLS]

    def test_same_results(self):
        want = self.run_all()
        for every in (1, 3, 10):
            with self.subTest(every):
                H.every, n = every, len(H.stats)
                self.assertEqual(self.run_all(), want)
                got = H.stats[n:]
                self.assertGreater(len(got), 20)
                self.assertEqual({s['mode'] for s in got}, {1, 2, 3})
                self.assertGreater(sum(s['freed'] for s in got), 1000)
                H.every = 0


class Held(Base):
    """IFS No.67 examds editor2/gc_checker.esp, the held program that starts
    a collection: when system register 5 is under a tenth of register 4 it
    shows a menu and sends :start_gc(#memory_manager)"""
    STUBS = ('class temporary_menu has\n:create(_, _, 1);\nend.\n'
             'class font_def has\nattribute k16_font := 0;\nend.\n')

    def test_held_gc_checker(self):
        for d in ('../tools', '../ref/pimm', '../asm'):
            sys.path.insert(0, os.path.join(HERE, d))
        import ifs_sweep
        try:
            src = dict(ifs_sweep.archive('exper-apps/pimos/examds.tar.Z'))['examds/editor2/gc_checker.esp']
        except OSError as e:
            self.skipTest('archive not on disk: %s' % e)
        text = espc.esplex.decode(src)[0].replace(':show(Menu)', 'true').replace(':read(Menu,_)', 'true')
        for src, package in ((self.STUBS, 'simpos'), (text, 'user')):
            ts, failed = espc.compile_text(src, package)
            self.assertFalse(failed or [r for t in ts for r in t.refusals])
            for t in ts:
                self.m.lib.add(t)
        call(self.m, 'garbage', 100, K.Var())
        memory = psigc.MEMORY

        def check():
            n = len(H.stats)
            self.assertEqual(len(K.call_class_method(self.m, 'user##gc_checker', 'check_memory', [])), 1)
            return len(H.stats) - n
        try:
            self.assertEqual(check(), 0)                    # memory enough
            psigc.MEMORY = 1 + (H.code_words() + H.words) // psigc.PAGE
            self.assertEqual(check(), 1)                    # under a tenth free
            self.assertEqual(H.last['mode'], 1)
        finally:
            psigc.MEMORY = memory


class Figures(Base):
    def test_table_1(self):
        call(self.m, 'keep', 4, K.Var())
        s = H.collect(1)
        t = psigc.table(s)
        self.assertEqual([r[0] for r in t[1:6]],
                         ['システムエリア', 'ヒープエリア', '全グローバルスタック', '全ローカルスタック', '全トレールスタック'])
        for i in (1, 2):
            self.assertAlmostEqual(sum(float(r[i]) for r in t[1:6]), 100, delta=0.05)
        code = H.code_words()
        self.assertEqual(s['after']['heap'], code + (1 + 4) + 4 * 2)    # keep/3's five vectors
        self.assertEqual(s['before']['heap'] - s['after']['heap'], s['freed'])


if __name__ == '__main__':
    unittest.main()
