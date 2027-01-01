#!/usr/bin/env python3
"""Tests of the ESP compiler (psi/espc.py).  OURS.

    python3 -I psi/test_espc.py        (about 17 s of CPU; reads the held
                                        source and .ptf files in memory,
                                        extracts nothing)

1. Emission: every cell the compiler produces for paragraph's held source
   has a row in psi/kl0_opcodes.tsv, and nothing is refused as an
   internal error.
2. The language questions the compiler settled: `X =< Y` is blt 67 with
   the operands swapped (`>=` not); `X =\\= Y` is blt 65 X Y (since
   2026-12-01); `=:=` and an unknown built-in refuse, naming the construct.
3. Structure against paragraph.ptf (`espc.py check paragraph`): class
   aspects, the predicate counts and named exact matches pinned; no two
   predicates under one comparison key; every paired `$or$` has the
   held arity.
4. Behaviour: the compiled paragraph classes ALONE in a library (so every
   class a call reaches is compiled here) give test_kl0.py's answers;
   paragraph_version gives the held source's "3200" where paragraph.ptf
   gives "3500" (the known build skew).  On kl0's census of
   paragraph.ptf no method runs to a different outcome.
5. Macro banks (`with_macro`, TM-388 §3.7.3): expansion on a compiled
   example (own rules before the natures', a `:-` rule refusing its
   predicate), and kappa2's structure against kappa.ptf pinned (all 739
   classes compile; 1,485 predicates cell for cell, 1,361 before step
   3c's rows, 1,323 before the string built-ins).
6. Slot initialisation in kl0's new/2 on compiled classes (TM-388 §3.5
   pp.48-50): instance and class slots, a failing initialiser fails new,
   an unbound value refuses, an after-demon of new sees the slots.
7. Stand-ins (psi/standin/): every method carries a PRINTED or
   INTERPOLATED label (the owner's rule, 2026-11-24); `:self(#process,P)`
   gives one process instance, made by :new, which runs the printed
   slot initialisers of TM-100 Fig. 3.1 (four lists and a clock);
   pimfep##pimos_timer on_after/4, which refused at
   simpos##process:self/2, gets through the interpolated tag_catch/9
   (:refute, TM-388 p.46) and refuses at process:allow_forced_event/1;
   the interpolated string append/3 and copy/3, and the partial
   symbolizer's string_to_list/3 and list_to_string/3, run on the four
   string built-ins; tag_catch/5 sends put/2 to a stream through :refute;
   pimos_timer's class stream/2, which stopped at kl0's new/2 (the
   printed stream's slots are initialised by code), succeeds, and the
   printed put/2 and get/2 run first in, first out; kl0's census of
   pimfep and pimscsi is pinned.
8. Step 3c's stand-ins (2026-11-24): the printed channel's code-
   initialised post_queue slot overrides stream's, and the printed
   bounded_channel's plain slot overrides channel's, its printed
   bounded_post_queue's before- and after-demons taking and giving back
   the interpolated semaphore's tokens (a third put on a channel bounded
   at 2 fails until a get); list_index and hash_index on the entry
   layout kappa2's KPPOOL.ESP and SVHSH_IDX.ESP read; process create/3
   makes a dormant child of the calling process, and pimfep's own
   process/4 runs; the minimal standard_editor's get_window/2.
9. Step 3c's rows and HELD-SOURCE classes (2026-11-24): X+Y compiles
   (blt 40) and `(X+1)-X` reads X twice; the symbolizer's interpolated
   get_number/3 and get_number_string/3 on integers (a `.` refuses);
   morphana's _simpos/ name, e_string and pathname (ICOT Free Software,
   labelled HELD-SOURCE) run on substring/4, search_character/5 and
   string_tail/3, their remaining refusals pinned; pathname get_last/4's
   backward search refuses; on_after/4 now fails at integer/1 on an
   unbound argument and, given an integer, reaches alarm_watch (step
   3d: past it, to set_string_element on an unbound argument).
10. Step 3d's rows (2026-11-24): `{}` compiles to pmi b0, a four-element
   vector to pmi b4, and vector_to_list/3 and set_subvector/4 run.
   Step 3d's ten INTERPOLATED stand-ins: a class lock is undone on
   backtracking and nests; fep_device_table add_at/5 runs between
   :lock and :unlock; pimscsi cmt keeps a sender and a body;
   pmacs_window and its standard_editor point at each other; the FEP
   census is 1,265 methods, 665 success.
11. Step 3e (2026-11-24): the PRINTED as_program (TM-100 Fig. 3.3) with
   process's interpolated program stack (assign/resign_core/invoke), and
   kl0's rule that a missing primary under a stand-in ancestor stays
   SIMPOS; the FEP census pinned (1,403 methods, 782 success).  Then
   (test_step3e_node_and_editor) the interpolated network_node_name and
   pmacs_window's {editor, Class} option and activity slot; the FEP
   census pinned again (787 success, 16 exception).  Injected into the
   stand-ins from a backup copy, observed: node_name/2 answering 0, the
   option's atom misspelt, each fails only test_step3e_node_and_editor;
   the activity slot removed, or the unbound-options guard removed, each
   errors test_step3e_node_and_editor and fails test_fep_census.
12. Step 3f (2026-11-25, test_step3f_census_recipes): census receivers
   made by their held creators (kl0 RECIPES, OURS): the device creators
   stopped before activate/2, pimos_window's create_pimos_window/3 and
   its editor, remote_pimfep_executor through :new (its after-demon);
   the recipe census pinned (791 / 154 / 441 / 16 / 1, 101 slot
   constants) and the plain census unchanged (test_fep_census).
   Injected into kl0.py from a backup copy (session inject.py, restored
   by cp, cmp-checked), observed, test_kl0.py passing each time: the
   pimos_timer recipe dropped, errors (census slot constants 101 -> 105,
   the timer's goal/1, attention/1, loop_main/1, invoke/1); A0 left
   unbound, fails; no stop before activate/2, errors (the creator
   reaches process:status/3); the executor made by make_instance, fails.
   Each touches only test_step3f_census_recipes.  Re-run 2026-11-25
   against the tightened executor check (accept the string
   'pimos_scsi_fep_control', time 10; both are 0 from make_instance):
   test_step3f_census_recipes fails, nothing else.
   Then (test_step3f_library_and_symbolizer) kl0's library and
   symbolizer models and the string-I/O recipe; census pins 790 / 442
   plain, 792 / 440 and 85 slot constants with recipes.  Injected into
   kl0.py the same way, observed: assign/1 failing, fails
   test_fep_census, test_step3f_census_recipes and
   test_step3f_library_and_symbolizer; the own-package rule dropped,
   fails test_step3f_census_recipes and errors
   test_step3f_library_and_symbolizer; template_file succeeding, fails
   both step 3f tests; enter_atom reading its first argument as the
   string, fails test_step3f_census_recipes and errors
   test_step3f_library_and_symbolizer.  test_kl0.py passes each time.
   Then (test_step3f_window_protocol) pmacs_window's interpolated
   geometry, title and display methods; FEP census 1,420 methods (17 new,
   inherited by pimos_window), 807 / 442 plain and 809 / 440, 86 slot
   constants with recipes.  Injected into standin/pmacs_window.esp the
   same way, observed: get_position/3 answering y, x, fails only
   test_step3f_window_protocol; reshape/5 not setting the size, the
   same; activate/1 failing, fails test_fep_census,
   test_step3d_window_and_timer, test_step3f_census_recipes and
   test_step3f_window_protocol.  test_kl0.py passes each time.
13. Step 3g (2026-11-25, test_step3g_stream_see): stream see/2,
   try_to_see/2 and try_to_get/2 (INTERPOLATED, standin/stream.esp) and
   kl0's 'would suspend' refusal of process:suspend/2 (one process, no
   scheduler); a timer's loop_main/1 with one message on its input
   stream sees it, gets it and stops at blt 6f in disassemble/3.  The
   17 recipe-census rows that stopped at stream:see/2 now refuse 'would
   suspend' (test_step3f_census_recipes); the totals are unchanged.
   Injected from a backup copy, restored by cp, cmp-checked, observed
   (test_kl0.py passing each time): see/2 taking the object out
   (remove_object for see_object), fails only test_step3g_stream_see;
   try_to_see/2 waiting as see/2 does, errors only
   test_step3g_stream_see; try_to_get/2 leaving the object
   (see_object for remove_object), fails only test_step3g_stream_see;
   kl0's suspend/2 model removed (the printed body runs and fails),
   fails test_step3f_census_recipes, test_step3g_stream_see and
   test_stream_runs.
14. Step 3g (2026-11-25, test_step3g_requests): census requests (kl0
   REQUEST_ID = 16, request_args, COMMAND_RECEIVERS, ABORT_HANDLERS;
   the creators' device-id and output-stream positions read per
   creator, which corrects step 3f's pimos_file recipe).  Recipe census
   829 / 152 / 422, 96 slot constants (test_step3f_census_recipes).
   Injected into kl0.py from a backup copy, restored by cp,
   cmp-checked, observed (test_kl0.py passing each time unless said):
   the creators' device id left unbound: test_step3g_requests errors,
   test_step3f_census_recipes fails; pimos_file's stream back in A0
   with no open mode: test_step3f_census_recipes errors; the
   command-receiver check dropped (pimos_window's get_position/3 given
   a request): test_step3f_census_recipes and test_step3g_requests
   fail; blt 48 R != A refused again: test_step3f_census_recipes fails,
   and in test_kl0.py test_result_register errors and test_census
   fails.
15. Step 3g (2026-11-25): pmi c6/ce/c3/c1/ff and tables cd03/cd04
   (test_kl0.py Step3gSwitches, which lists the injections): plain FEP
   census 808 / 163 / 432, recipes 831 / 161 / 411.  ce's key length
   N - 1 and ff's target cell + 3 each fail test_fep_census and
   test_step3f_census_recipes here.
16. Step 3g (2026-11-25, test_step3g_invocation_stack): process
   invocation_stack/2 (INTERPOLATED).  Injected into standin/process.esp
   from a backup, restored by cp, cmp-checked, observed: answering a new
   empty list fails test_step3g_invocation_stack, test_fep_census and
   test_step3f_census_recipes; test_kl0.py passes.
17. Nested disjunctions (2026-11-26, NestedDisjunction): `(A ; B) ; C`
   is two $or$s as in the held code (espc.py alternatives/1), and kl0
   gives a $or$ its own cut barrier (TM-388 4.6 p.111); the injections
   are in the class header.

Discriminating (2026-11-24; each bug injected into espc.py from a backup
copy in the session scratchpad, the observed failures recorded, the file
restored with cp and checked with cmp):
  - parser: a disjunction keeps only its first alternative: test_counts
    and test_compiled_answers fail;
  - register allocation: the lowest free register starts at A1: the
    compiler raises (not a refusal) on paragraph, so every test that
    compiles it errors: setUpClass of Behaviour, test_counts,
    test_named_exact, test_aspect_differences and both Emission tests;
  - cut operand: d4 n = envsize instead of 8 + envsize: only test_counts
    fails (kl0 does not read d4's n, so behaviour is unchanged);
  - slot flag: the attribute flag 0x10 dropped: test_counts and
    test_aspect_differences fail;
  - demon kind: instance before and after swapped: test_counts and
    test_aspect_differences fail;
  - language: `=<` compiled without the operand swap: test_compare and
    test_compiled_answers fail (get_code's `Y =< Icon!height/2`).
  - macro bank: a bank's natures not inherited: test_expansion and
    test_kappa2 fail;
  - macro bank: an expansion not expanded again: test_expansion and
    test_kappa2 fail;
  - macro bank: the natures' rules tried before the bank's own: only
    test_expansion fails;
  - macro bank: rules with a `:-` tail applied as plain rules: only
    test_expansion fails;
  - stand-in label (injected into standin/stream.esp): get/2's PRINTED
    label reworded: only test_methods_labelled fails.
  - argument placement (step 3c, 2026-11-24): espc's clear_way fix
    reverted (an argument placed in a register that a later argument's
    move clears is read from the old register): only test_hash_index
    errors (its fill/3 loop stops after one bucket); `espc.py check` of
    paragraph, kappa2 and utter is unchanged with or without the fix;
  - list_index (injected into standin/list_index.esp): add_at/3 prepends
    instead of appending: test_list_index and test_hash_index fail;
  - semaphore (injected into standin/semaphore.esp): p_operation/1 takes
    a token without checking that one is left: only test_channel fails.
  - built-in inputs (step 3c): builtin() marks a variable's register as
    a value while later inputs are put, so `substring(S,H,T-H,P)` loses
    H: reverted, espc raises KeyError compiling e_string and paragraph:
    setUpClass of Behaviour and of Standins, test_counts,
    test_named_exact, test_aspect_differences, test_kappa2 and both
    Emission tests error;
  - arithmetic (step 3c): arith() does the same to Y in X-Y: reverted,
    the setUpClass of Behaviour, test_counts, test_named_exact,
    test_aspect_differences and both Emission tests error (KeyError) and,
    with `(X+1)-X` in Language's class, every Language test errors;
  - search_character (injected into kl0.py): the search starts one past
    B: only test_held_source fails (split of `ab>>c` and `>a`);
  - integer/1 (kl0.py): refuses an unbound argument instead of failing:
    test_on_after_gets_further errors and test_fep_census fails (here),
    test_step3c_cells errors (test_kl0.py);
  - stand-in label (standin/name.esp): ident/3's HELD-SOURCE label
    reworded: only test_methods_labelled fails.
  - `{}` (step 3d): espc's pmi b0 branch disabled, so `{}` is put as a
    pool constant: only test_step3d_vectors fails.  `espc.py check` does
    not see it (no predicate whose only difference is a `{}` is exact
    either way).
  - step 3d's stand-ins (each injected into standin/, restored by cp
    from a backup and cmp-checked): as_class_with_lock's :lock without
    its :unlock alternative: only test_step3d_lock fails; as_message
    get_sender/2 reading the receiver slot: only test_step3d_message
    fails; pmacs_window create/3 not setting the editor's window: only
    test_step3d_window_and_timer fails; common_network is_installed/1
    failing: only test_fep_census fails; with_lock's instance :lock
    without its :unlock alternative: only test_step3d_lock fails;
    message get_content/2 reading the sender slot: only
    test_step3d_message fails; alarm_watch wait/1 failing, and time
    set_count/2 failing: each only test_on_after_gets_further fails;
    network_listener_buffer create/4 failing, and trace trace/1
    failing: each test_step3d_window_and_timer and test_fep_census
    fail.
  - step 3e (same method, the session's inject.py; observed): kl0's
    stand-in-ancestor rule disabled: test_step3e_as_program and
    test_fep_census fail; process die/1 doing nothing, and no_program/1
    always failing: each only test_step3e_as_program fails.
  - source check (2026-11-25, observed): standin/pathname.esp put back
    to its committed text (`remove_or_local/6`), restored by cp from a
    backup and cmp-checked: only test_source_check_labels fails.
  - string identity (2026-11-25): the four injections (unify and ==
    by content again, equal_key/2 as unification, string/3 refusing a
    non-string) and what each fails in both files are in test_kl0.py's
    header.
  The injections into kl0.py's slot initialisation, the string
  built-ins and :refute, and espc's head-save fix, and what they fail
  here, are recorded in test_kl0.py's header.
"""
import collections
import glob
import os
import re
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import espc  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402

_CHECK = None
_LIB_SIX = None


def check():
    global _CHECK
    if _CHECK is None:
        _CHECK = espc.check('paragraph')
    return _CHECK


_KAPPA2 = None


def kappa2():
    """(held library, espc.check('kappa2')), computed once."""
    global _KAPPA2
    if _KAPPA2 is None:
        import librarian as LB
        lib = LB.Librarian()
        lib.load_held(pkgs=espc.PROGRAMS['kappa2'])
        _KAPPA2 = lib, espc.check('kappa2', lib)
    return _KAPPA2


def compile_one(text):
    ts, failed = espc.compile_text(text, 'user')
    assert not failed, failed
    (t,) = ts
    return t


def code(t, name):
    (p,) = [p for p in t.preds() if p is not None and p.name == name]
    return [(c[1], c[3] >> 24, (c[3] >> 16) & 255, (c[3] >> 8) & 255) for c in p.cells
            if c[1] in (0x20, 0x21)]



# draw_string 10, 100 'by op' with `reset` (reverse video) on the graphics
# window: the rectangle changed, x and y from the window's inside, width
# and height (OBSERVED 2026-12-13)
REVERSE_BY_OP = (10, 103, 55, 14)    # 5 cells of test_11, 11 x 14

class Emission(unittest.TestCase):
    def test_only_witnessed_opcodes(self):
        rows = {(r['class'], r['opcode']) for r in K.load_table()}
        ts, _failed = espc.compiled_program('paragraph')
        seen = set()
        for t in ts:
            for p in t.preds():
                if p is None:
                    continue
                for c in p.cells:
                    if c[1] in (0x20, 0x21):
                        seen.add(('pmi' if c[1] == 0x20 else 'blt', '%02x' % (c[3] >> 24)))
        self.assertEqual(seen - rows, set())
        self.assertGreater(len(seen), 40)

    def test_no_internal_refusal(self):
        for p in ('paragraph', 'utter'):
            r = espc.check(p) if p != 'paragraph' else check()
            self.assertNotIn('internal', r['refusals'], p)


class Language(unittest.TestCase):
    T = '''class t has
:le(C,X,Y) :- X =< Y;
:ge(C,X,Y) :- X >= Y;
:add(C,X,Y,Z) :- Z = X+Y;
:ne(C,X,Y) :- X =\\= Y;
:id(C,X,Y) :- X =:= Y;
:lt(C,X,Y) :- X < Y;
:nb(C,X) :- S =\\= X;
:inc(C,X,Z) :- Z = X+1;
:mul(C,X,Y,Z) :- Z = X*Y;
:quo(C,X,Y,Z) :- Z = X/Y;
:sub(C,X,Z) :- Z = (X+1)-X;
instance
:foo(O) :- frob(O);
end.'''

    def test_step3d_vectors(self):
        # step 3d (2026-11-24): `{}` is pmi b0 (typewin.esp:259
        # `:refute(PBEDIT,Item,{})` gives `b0 01`), not a pool constant; a
        # four-element vector is pmi b4 and four unify instructions
        # (p_tgraph.esp:299); vector_to_list/3 and set_subvector/4 run
        t = compile_one('''class v has
:r(C,P,I) :- :refute(P,I,{});
:four(C,A,B,D,E,L) :- vector_to_list({A,B,D,E},[],L);
:put(C,H) :- new_heap_vector(H,4), set_subvector(H,0,4,{1,2,3,4});
end.''')
        self.assertIn((0x20, 0xb0, 1, 0), code(t, 'r'))
        self.assertIn(0xb4, [c[1] for c in code(t, 'four') if c[0] == 0x20])
        m = K.Machine(espc.library([t]))
        (r,) = K.call_class_method(m, 'user##v', 'four', [1, 2, 3, 4, K.Var()])
        self.assertEqual(repr(r[4]), '[1,2,3,4]')
        (r,) = K.call_class_method(m, 'user##v', 'put', [K.Var()])
        self.assertEqual([K.deref(e) for e in r[0].args], [1, 2, 3, 4])

    def test_vector_bracketed_comma(self):
        # the MENDELS TSL-edges step (2026-12-04): a comma term the source
        # brackets inside a vector is ONE element, `{s,(A,B)}` two
        # elements (esplex.Paren, espc.flat_vector; HELD-SOURCE MENDELS
        # setting.esp:1305 `{state,(StatName,StatTp)}`, matched against
        # `{Tp,Nm}` with Nm = (StatName,StatTp)); an unbracketed
        # `{s,A,B}` stays three, and psi/esp_reader.py's runtime reader
        # (gett) reads `{s,(1,on)}` as two elements too
        t = compile_one('''class v2 has
:body(C,A,B,V) :- V = {s,(A,B)};
:head(C,{s,(A,B)},A,B);
:inlist(C,A,B,L) :- L = [{s,(A,B)}];
:left(C,A,B,V) :- V = {(A,B),c};
:flat(C,A,B,V) :- V = {s,A,B};
:conj(C,A,B) :- (A = 1, B = 2);
end.''')
        m = K.Machine(espc.library([t]))
        (r,) = K.call_class_method(m, 'user##v2', 'body', [1, 2, K.Var()])
        self.assertEqual(repr(K.deref(r[2])), '{s,{,,1,2}}')
        v = K.Vec([K.Atom('s'), K.Vec([K.Atom(','), 1, 2])])
        (r,) = K.call_class_method(m, 'user##v2', 'head', [v, K.Var(), K.Var()])
        self.assertEqual([K.deref(x) for x in r[1:]], [1, 2])
        (r,) = K.call_class_method(m, 'user##v2', 'inlist', [1, 2, K.Var()])
        self.assertEqual(repr(K.deref(r[2])), '[{s,{,,1,2}}]')
        (r,) = K.call_class_method(m, 'user##v2', 'left', [1, 2, K.Var()])
        self.assertEqual(repr(K.deref(r[2])), '{{,,1,2},c}')
        (r,) = K.call_class_method(m, 'user##v2', 'flat', [1, 2, K.Var()])
        self.assertEqual(repr(K.deref(r[2])), '{s,1,2}')
        # a bracketed conjunction in a body is still two goals
        (r,) = K.call_class_method(m, 'user##v2', 'conj', [K.Var(), K.Var()])
        self.assertEqual([K.deref(x) for x in r], [1, 2])
        import esp_reader
        rd = esp_reader.Reader(K, esp_reader.tokens('{s,(1,on)}'))
        self.assertEqual(len(K.deref(rd.term(1200)).args), 2)

    def test_compare(self):
        t = compile_one(self.T)
        # receiver last: X in A0, Y in A1.  X =< Y is `67 Y X`
        self.assertEqual(code(t, 'le'), [(0x21, 0x67, 1, 0), (0x20, 0xf0, 0, 0)])
        self.assertEqual(code(t, 'ge'), [(0x21, 0x67, 0, 1), (0x20, 0xf0, 0, 0)])
        self.assertEqual(code(t, 'inc')[0], (0x21, 0x45, 0, 1))
        # X =\\= Y is `65 X Y`, as `\\==` (MENDELS's phase drives,
        # 2026-12-01; TM-388 p.67 not_identical(X, Y); KNOWN-PLAINTEXT
        # paragraph bar_v draw_element/8 @38c `blt 65 09 0a 00` for
        # bar_v.esp:245 `Count =\\= 0`)
        self.assertEqual(code(t, 'ne'), [(0x21, 0x65, 0, 1), (0x20, 0xf0, 0, 0)])
        # S =\\= X with S written nowhere else: S put as a new variable
        # first (KNOWN-PLAINTEXT paragraph dev string_to_term/3 @b4
        # `pmi a1 03 03` for dev.esp:71 `S=\\=""`, where S is a singleton)
        nb = code(t, 'nb')
        self.assertEqual(nb[0][:2], (0x20, 0xa1))
        self.assertEqual(nb[1][:2], (0x21, 0x65))

    def test_compare_floats(self):
        # MENDELS's phase drives (2026-12-01): blt 67 (and 66) on two
        # floats compares their values (the collating sequence,
        # program-e.tex 7155-7179, PRINTED; INFERENCE that the machine
        # compares floats by value; KNOWN-PLAINTEXT that the held compiler
        # emits blt 67 on floats, paragraph grade_h set_ge_position1/5
        # @2cd); setting.esp:2933 compute_extmethod_line/5's `UpF >=
        # MaxMLnsCntF` met in the expand drive.  A float with an integer
        # refused until the edit-the-expanded-object step (2026-12-01):
        # now ordered by type, every integer below every float (PRINTED
        # TM-388 p.68 (iv); kl0.py Machine._ordered).  `=\\=` runs as blt
        # 65: atoms differ or not
        t = compile_one(self.T)
        m = K.Machine(espc.library([t]))
        f = K.Flt.of

        def ok(name, *args):
            return len(K.call_class_method(m, 'user##t', name, list(args))) == 1
        self.assertTrue(ok('ge', f(3.0), f(0.0)))
        self.assertFalse(ok('ge', f(0.0), f(3.0)))
        self.assertTrue(ok('ge', f(2.5), f(2.5)))
        self.assertTrue(ok('le', f(0.0), f(3.0)))
        self.assertTrue(ok('lt', f(0.5), f(3.0)))
        self.assertFalse(ok('lt', f(3.0), f(3.0)))
        self.assertFalse(ok('le', f(3.5), f(3.0)))
        self.assertTrue(ok('ge', 3, 0))
        self.assertTrue(ok('ge', f(-3.0), 0))
        self.assertFalse(ok('ge', 0, f(-3.0)))
        self.assertTrue(ok('lt', 5, f(-3.0)))
        # a float with an atom refused until CHAL (2026-12-08): now ordered
        # by type as the collating sequence says (kl0.py Machine._collate;
        # an atom below every number, TM-388 p.68)
        self.assertTrue(ok('ge', f(3.0), K.Atom('a')))
        self.assertFalse(ok('ge', K.Atom('a'), f(3.0)))
        # Utter (2026-12-09): an unbound variable is the least of the
        # collating sequence (TM-388 p.68, PRINTED; kl0 _unbound_least):
        # a float is not less than it.  Two variables are still refused
        self.assertTrue(ok('ge', f(3.0), K.Var()))
        self.assertFalse(ok('ge', K.Var(), f(3.0)))
        with self.assertRaises(K.Refusal):
            ok('ge', K.Var(), K.Var())
        self.assertTrue(ok('ne', K.Atom('buffer'), K.Atom('abort')))
        self.assertFalse(ok('ne', K.Atom('abort'), K.Atom('abort')))
        # two objects (owner decision 2026-12-10, "do recommended"; GOG's
        # score route, SHIKATSU.ESP:1008): by creation order (INFERENCE:
        # the tie break only needs some fixed order; kl0 _collate).  An
        # object with anything else is still refused
        o1, o2 = K.Instance('user##t', []), K.Instance('user##t', [])
        self.assertTrue(ok('lt', o1, o2))
        self.assertFalse(ok('lt', o2, o1))
        self.assertTrue(ok('ge', o2, o1))
        self.assertTrue(ok('ge', o1, o1))
        self.assertFalse(ok('lt', o1, o1))
        with self.assertRaises(K.Refusal):
            ok('ge', o1, 3)

    def test_refused_primary_loud(self):
        # gog_esp readme item 7 (owner decision 2026-12-10, "do
        # recommended"): a primary espc refused at compile is in its place
        # in the combined method as a loud refusal ('compile'), where
        # before the method ran without it and a call reaching it failed
        # silently.  p's own primary answers first (TM-388 p.43, the
        # primaries ORed in the class order); backtracking reaches q's.
        # A selector whose every primary was refused says so too.  (Until
        # 2026-12-15 the refused call was divide/3, which CIL's built-in
        # rows made a built-in, blt 43; a name no class or row has now)
        ts, failed = espc.compile_text('''class q has
:m(C, X) :- no_such_predicate(6, 2, X);
:k(C, X) :- no_such_predicate(6, 2, X);
end.
class p has
nature q;
:m(C, p);
end.''', 'user')
        self.assertEqual(failed, {})
        m = K.Machine(espc.library(ts))
        sols = m.solve_send(K.ClassRef('user##p'), 'm', [K.Var(), K.ClassRef('user##p')])
        self.assertTrue(next(sols))
        with self.assertRaises(K.Refusal) as e:
            next(sols)
        self.assertEqual(e.exception.cause, 'compile')
        self.assertIn('the primary of user##q was refused at compile (built-in no_such_predicate/3', e.exception.detail)
        with self.assertRaises(K.Refusal) as e:
            list(m.solve_send(K.ClassRef('user##p'), 'k', [K.Var(), K.ClassRef('user##p')]))
        self.assertEqual(e.exception.cause, 'compile')

    def test_frozen(self):
        # MENDELS's census-30 gaps (2026-12-01): frozen(X, _) is blt 04,
        # KNOWN-PLAINTEXT kappa2 pcn.esp:3956 held as pb_controller
        # $or$122/2 @4491 `blt 04 00 02 00` (X in A0, the second operand a
        # fresh register).  INFERENCE: a type test that succeeds on what
        # freeze/2 made of a list or a stack vector, fails on anything else
        # (MENDELS med_comm.esp:406-412 items_to_slots/2 tells a frozen
        # (SlotName, SlotDt) from the atom `empty`)
        t = compile_one('''class fz has
:ff(C,X,R) :- freeze(X,F), frozen(F,_), !, R = yes;
:ff(C,_,no);
:fv(C,X,R) :- frozen(X,_), !, R = yes;
:fv(C,_,no);
:fm(C,X,R) :- freeze(X,F), melt(F,M), frozen(M,_), !, R = yes;
:fm(C,_,no);
end.''')
        fv = code(t, 'fv')
        self.assertIn((0x21, 0x04, 0), [c[:3] for c in fv])
        m = K.Machine(espc.library([t]))

        def ask(sel, x):
            (r,) = K.call_class_method(m, 'user##fz', sel, [x, K.Var()])
            return K.deref(r[1]).name
        lst = K.Cons(K.Atom('s'), K.Cons(1, K.NIL))
        vec = K.Vec([K.Atom('s'), K.Var()])
        self.assertEqual([ask('ff', x) for x in (lst, vec, K.Atom('empty'), K.Vec([1], heap=True))],
                         ['yes', 'yes', 'no', 'no'])
        self.assertEqual([ask('fv', x) for x in (lst, vec, K.Atom('empty'))], ['no', 'no', 'no'])
        # melt's copy is not frozen data
        self.assertEqual([ask('fm', x) for x in (lst, vec)], ['no', 'no'])

    def test_refusals_name_the_construct(self):
        t = compile_one(self.T)
        got = {r[0][0]: r[1] for r in t.refusals}
        # X+Y compiles since step 3c (blt 40, 2026-11-24), X*Y since
        # 2026-11-25 (blt 42), X/Y since MENDELS's temporary_menu step
        # (2026-11-27; blt 43 with the quotient over the first operand,
        # KNOWN-PLAINTEXT paragraph color_line_v @3f6)
        # `=\\=` compiles since MENDELS's phase drives (2026-12-01), `=:=`
        # since CHAL (2026-12-08): blt 64, the ESP manual's identical(X,Y)
        # (PRINTED program-e.tex:7163; espc.COMPARE)
        self.assertEqual(got, {'foo': 'built-in frob/1'})
        self.assertIn((0x21, 0x64, 0, 1), code(t, "id"))
        self.assertEqual(code(t, 'quo')[0], (0x21, 0x43, 0, 1))

    def test_add_and_shared_operand(self):
        t = compile_one(self.T)
        # Z = X+Y: X (A0) copied to a free register, `40 r Y r`, the
        # result over the first operand as in h.esp:186 `40 01 00 01`
        self.assertIn(0x40, [c[1] for c in code(t, 'add') if c[0] == 0x21])
        # (X+1) - X: the right operand X stays X's register while the
        # left one reads it too (espc's arith(), step 3c; before the fix
        # it raised KeyError, so compiling T fails and with it every
        # Language test: injection, observed 2026-11-24)
        ops = [c[1] for c in code(t, 'sub') if c[0] == 0x21]
        self.assertEqual(ops[:2], [0x45, 0x41])
        m = K.Machine(espc.library([t]))
        (r,) = K.call_class_method(m, 'user##t', 'add', [3, 4, K.Var()])
        self.assertEqual(K.resolve(r[2]), 7)
        (r,) = K.call_class_method(m, 'user##t', 'sub', [5, K.Var()])
        self.assertEqual(K.resolve(r[1]), 1)

    def test_multiply(self):
        # Z = X*Y on two registers is blt 42 multiply with the result over
        # the first operand (kl0_opcodes.tsv row 42: paragraph##h layout/2
        # @73 `42 01 02 01`, h.esp:21), emitted since 2026-11-25.
        # Injection (observed 2026-11-25, espc.py from a copy, restored by
        # copy, cmp clean; full test_espc and test_kl0 runs): `*` emitted
        # as blt 40 add: this test FAILS (the opcode) and MacroBank
        # test_kappa2 FAILS (1,513 exact, not 1,514: the held cells of
        # with_kappaMDU_table_with_pp tab/3 have blt 42), nothing else;
        # test_kl0 OK
        t = compile_one(self.T)
        self.assertIn(0x42, [c[1] for c in code(t, 'mul') if c[0] == 0x21])
        m = K.Machine(espc.library([t]))
        (r,) = K.call_class_method(m, 'user##t', 'mul', [3, 4, K.Var()])
        self.assertEqual(K.resolve(r[2]), 12)


class EqualBuiltin(unittest.TestCase):
    """equal/2 (MENDELS bind_win.esp compare_name/2, 2026-11-28) compiles
    as `==`: PRINTED, program-e.tex:7161 (`X == Y` generates `equal(X,Y)`);
    KNOWN-PLAINTEXT, kappa##kappaMDM_parse @1072-1073 and @10bd-10be
    (KP_MDMPAS.ESP:1338, :1349: `blt 62`, the first argument first).
    espc.COMPARE_BUILTINS.  Injections, OBSERVED 2026-11-28
    (tools/inject_run.py tools/injections/espc_equal.json: this file and
    test_mendels.py run whole for each):
      equal/2 as `\\==` (blt 65)        -> test_cells, test_compare_name,
                                         test_on_kl0
      equal/2 with its operands swapped -> test_cells
      equal/2 as unification `=`        -> test_cells, test_on_kl0
      equal/2 removed (refused again)   -> test_cells, test_compare_name,
                                         test_kappa2, test_on_kl0,
                                         test_mendels test_package,
                                         test_replay
    Re-run 2026-11-30 (two patches moved to the current lines): as `\\==`,
    as `=` and removed each also fail MendelsNextGaps test_never_bound,
    removed test_divide_cells too (equal(Free,[]) in that class).
    test_kappa2 does not see the opcode: kappa2's equal/2 goals sit in
    `$or$`s that are not exact either way (the row that became exact,
    check_daisuu_operator/1, only calls one)."""
    T = '''class t has
:eq(C,X,Y) :- equal(X,Y);
:same(C,X,Y) :- X == Y;
:eqc(C,X) :- equal(X,'='), !;
:samec(C,X) :- X == '=', !;
:ok(C,N,A) :- compare_name(N,A);
local
compare_name(Name,Atom):- equal(Name,Atom), !, fail;
compare_name(_,_):- !;
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def test_cells(self):
        t = self.t
        self.assertEqual(t.refusals, [])
        # receiver last: X in A0, Y in A1; `62 X Y`, as `==`
        self.assertEqual(code(t, 'eq'), [(0x21, 0x62, 0, 1), (0x20, 0xf0, 0, 0)])
        self.assertEqual(code(t, 'eq'), code(t, 'same'))
        self.assertEqual(code(t, 'eqc'), code(t, 'samec'))

    def test_on_kl0(self):
        a, b = K.Atom('a'), K.Atom('b')
        call = lambda *xs: K.call_class_method(self.m, 'user##t', 'eq', list(xs))
        self.assertEqual(len(call(a, a)), 1)
        self.assertEqual(call(a, b), [])
        self.assertEqual(len(call(3, 3)), 1)
        v = K.Var()
        self.assertEqual(call(v, a), [])          # unbound: fails, binds nothing
        self.assertIsInstance(K.deref(v), K.Var)

    def test_compare_name(self):
        # bind_win.esp:447-452 without its :error/4: fails when the names
        # are the same, succeeds otherwise
        a, b = K.Atom('aa'), K.Atom('a')
        ok = lambda n, x: K.call_class_method(self.m, 'user##t', 'ok', [n, x])
        self.assertEqual(ok(a, a), [])
        self.assertEqual(len(ok(a, b)), 1)


class SlotInStructure(unittest.TestCase):
    """A slot read inside a structure got against a bound variable (MENDELS
    setting.esp max_other/3 :273 `MaxOther = (Class!max_other_x_normal,
    Class!max_other_y_normal)`, 2026-11-30): espc.hoist_slots reads each
    slot first into a register the structure's unify_value reads.
    INFERENCE (no held cells found).  Run on kl0: with MaxOther unbound,
    bound to the slots' values, bound to other values, and a list form.
    Injections, OBSERVED: psi/readme/mendels_drives.md "The marker stop and after"."""
    T = '''class t has
attribute x := 3, y := 4;
:m(C,X) :- X = (C!x, C!y);
:l(C,X) :- X = [C!x, a | C!y];
:p(C,X) :- A = C!x, B = C!y, X = (A, B);
:s(C) :- C!x := 3, C!y := 4;
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def test_compiled(self):
        self.assertEqual(self.t.refusals, [])

    def test_on_kl0(self):
        call = lambda sel, *xs: K.call_class_method(self.m, 'user##t', sel, list(xs))
        comma = lambda a, b: K.Vec([K.Atom(','), a, b])
        call('s')
        self.assertEqual(repr(call('m', K.Var())), repr(call('p', K.Var())))
        (r,) = call('m', K.Var())
        self.assertEqual(repr(K.deref(r[0])), repr(comma(3, 4)))
        self.assertEqual(len(call('m', comma(3, 4))), 1)
        self.assertEqual(call('m', comma(3, 5)), [])
        self.assertEqual(call('m', comma(4, 3)), [])
        (r,) = call('l', K.Var())
        self.assertEqual(repr(K.deref(r[0])), repr(K.Cons(3, K.Cons(K.Atom('a'), 4))))


class NotIncrementAtomic(unittest.TestCase):
    """not/1 as `(G, !, fail ; true)`, a $or$ of its own (espc.expand_not;
    KNOWN-PLAINTEXT kappa##kappaFLM_LOGICAL_volume initialize/5's $or$0/1
    @313-319, VOL2.ESP:40), and increment/2, decrement/2 as `Y = X + 1`,
    `Y = X - 1` (espc.ARITH_BUILTINS; increment KNOWN-PLAINTEXT
    kappa##pb_hash_stack @242 `blt 45 00 01 00`, hash.esp:312; decrement
    INFERENCE), and atomic/1 as blt 14 (KNOWN-PLAINTEXT kappa##pb_hash_stack
    stack_hash/2 @198, hash.esp:145; which terms INFERENCE), 2026-11-28,
    MENDELS's create step drives.  Injections,
    OBSERVED: psi/readme/mendels_drives.md "The create step's drives"."""
    T = '''class t has
:n(C,X) :- not(X == a);
:n2(C,X) :- \\+ X == a;
:alt(C,X) :- (X == a, !, fail ; true);
:inc(C,X,Y) :- increment(X,Y);
:inc2(C,X,Y) :- Y = X + 1;
:dec(C,X,Y) :- decrement(X,Y);
:dec2(C,X,Y) :- Y = X - 1;
:at(C,X) :- atomic(X);
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def test_cells(self):
        t = self.t
        self.assertEqual(t.refusals, [])
        # not/1 is the hand-written disjunction, cell for cell
        self.assertEqual(code(t, 'n'), code(t, 'alt'))
        self.assertEqual(code(t, 'n2'), code(t, 'alt'))
        cells = {p.name: [c[3] >> 24 for c in p.cells if c[1] in (0x20, 0x21)]
                 for p in t.preds() if p is not None}
        self.assertEqual(cells['$or$0'], cells['$or$2'])
        self.assertEqual(code(t, 'inc'), code(t, 'inc2'))
        self.assertEqual(code(t, 'inc')[0], (0x21, 0x45, 0, 1))
        self.assertEqual(code(t, 'dec'), code(t, 'dec2'))
        self.assertEqual(code(t, 'dec')[0], (0x21, 0x46, 0, 1))
        self.assertEqual(code(t, 'at')[0], (0x21, 0x14, 0, 0))

    def test_on_kl0(self):
        call = lambda sel, *xs: K.call_class_method(self.m, 'user##t', sel, list(xs))
        a, b = K.Atom('a'), K.Atom('b')
        self.assertEqual(call('n', a), [])
        self.assertEqual(len(call('n', b)), 1)
        v = K.Var()
        self.assertEqual(len(call('n', v)), 1)      # X == a fails on unbound X
        self.assertIsInstance(K.deref(v), K.Var)
        self.assertEqual(repr(call('inc', 4, K.Var())), '[[4, 5]]')
        self.assertEqual(repr(call('dec', 4, K.Var())), '[[4, 3]]')
        for x in (a, 3, K.Flt.of(1.5)):
            self.assertEqual(len(call('at', x)), 1, x)
        for x in (K.Var(), K.Cons(a, K.NIL), K.Vec([a, b])):
            self.assertEqual(call('at', x), [], x)
        self.assertEqual(len(call('at', K.NIL)), 1)      # [] is an atom here

    def test_slot_init(self):
        # not/1 in a slot-initialisation body (espc's second expand_not
        # call): not(fail) lets new/2 go on, not(true) makes it fail
        ts, failed = espc.compile_text('''class w has
instance
attribute (b := Y :- not(fail), Y = 2);
:get(O, B) :- B = O!b;
end.
class w2 has
instance
attribute (b := Y :- not(true), Y = 2);
end.''', 'user')
        self.assertFalse(failed)
        self.assertEqual([t.refusals for t in ts], [[], []])
        m = K.Machine(espc.library(ts))

        def new(cid):
            return [K.resolve(m.x[0]) for _ in m.solve_send(K.ClassRef(cid), 'new',
                                                           [K.Var(), K.ClassRef(cid)])]
        (o,) = new('user##w')
        regs = [K.Var(), o]
        self.assertEqual([K.resolve(regs[0]) for _ in m.solve_send(o, 'get', regs)], [2])
        self.assertEqual(new('user##w2'), [])


class MendelsNextGaps(unittest.TestCase):
    """MENDELS's next gaps (owner decisions 2026-11-30, "Go" on all five;
    psi/readme/mendels_drives.md "MENDELS's next gaps"):

      - divide_with_remainder(X, Y, Q, R) is blt 44 X Y Q and a cell whose
        high byte is R (espc.BUILTINS).  Name and order PRINTED
        (program-e.tex:7194-7195, the div/mod macros); the instruction
        KNOWN-PLAINTEXT (kl0_opcodes.tsv row 44, bar_v.esp:333); the call
        form KNOWN-PLAINTEXT too: espc's cells equal the held ones for
        kappa2 tbd.esp:525-526 get_line_column/8 (named Q and R) and
        KP_BFMBHT.ESP:506 get_hash_value/3 (void Q).  kl0 truncates the
        quotient toward zero, the remainder takes the dividend's sign
        (INFERENCE, kl0.op_divide_with_remainder);
      - a float in a head is a pool constant got by pmi 29 (espc.pool_term;
        KNOWN-PLAINTEXT inside a structure: kappa2 pb/kcm.esp:2756
        get_value_with_type/2's {3.14}; a bare float INFERENCE), built by
        kl0.build as a Flt;
      - `X == Y` with X a variable found nowhere else puts X as a new
        variable (pmi a1 R R) and compares, so it fails (Prolog's meaning;
        espc.never_bound_identity), as object_mdl.esp:88 needs; the form
        KNOWN-PLAINTEXT (kappa##kappaUPT_STRING_OPE search_ch_loop/6.11#2
        @2af, KP_UPTSTR.ESP:95, the same slip); a variable bound later
        still refuses; `\\==` (2026-11-30, "Do recommended") takes the
        same form and succeeds (that form for `\\==` INFERENCE);
      - `==` (blt 62/65, kl0.same_term) compares lists and vectors element
        by element (vectors PRINTED, program-e.tex:7176-7177; lists
        INFERENCE, tsl_input.esp:1000 `AllTSLString \\== [empty]`).

    Injections, OBSERVED 2026-11-30 (tools/inject_run.py
    tools/injections/mendels_next_gaps.json): psi/readme/mendels_drives.md "MENDELS's
    next gaps"."""
    T = '''class t has
:dwr(C,X,Y,Q,R) :- divide_with_remainder(X,Y,Q,R);
:md(C,X,Y,R) :- divide_with_remainder(X,Y,_,R);
:cos(C,A,F) :- my_cos(A,F);
:vf(C,V) :- vflt(V);
:free(C,X) :- ( Free == [], X = 1 ; X = 2 );
:free2(C,X) :- ( equal(Free,[]), X = 1 ; X = 2 );
:nfree(C,X) :- ( Free \\== [], X = 1 ; X = 2 );
:same(C,X,Y) :- X == Y;
local
my_cos(0.0,1.0) :- !;
my_cos(_,0.5);
vflt({3.14});
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def call(self, sel, *xs):
        return K.call_class_method(self.m, 'user##t', sel, list(xs))

    def test_divide_cells(self):
        t = self.t
        self.assertEqual(t.refusals, [])
        (p,) = [p for p in t.preds() if p is not None and p.name == 'dwr']
        cells = [(c[1], c[3]) for c in p.cells]
        # receiver last: X A0, Y A1: `44 00 01 Q`, then a cell `R 00 00 00`
        # (Q and R espc's own registers, then got into A2, A3)
        (i,) = [k for k, c in enumerate(cells) if c[0] == 0x21 and c[1] >> 24 == 0x44]
        self.assertEqual(cells[i][1] >> 8 & 0xffff, 0x0001)
        self.assertEqual((cells[i + 1][0], cells[i + 1][1] & 0xffffff), (0x00, 0))
        self.assertNotEqual(cells[i][1] & 0xff, cells[i + 1][1] >> 24)

    def test_divide_signs(self):
        got = {}
        for x, y in ((7, 2), (-7, 2), (7, -2), (-7, -2), (6, 3), (0, 5)):
            (sol,) = self.call('dwr', x, y, K.Var(), K.Var())
            got[(x, y)] = (K.deref(sol[2]), K.deref(sol[3]))
        self.assertEqual(got, {(7, 2): (3, 1), (-7, 2): (-3, -1), (7, -2): (-3, 1),
                               (-7, -2): (3, -1), (6, 3): (2, 0), (0, 5): (0, 0)})
        (sol,) = self.call('md', 17, 5, K.Var())
        self.assertEqual(K.deref(sol[2]), 2)
        # a zero divisor traps since decision 6 (2026-12-08; it refused
        # before): the held divide words' exception (ref/psi3 third milestone)
        with self.assertRaises(K.Trapped):
            self.call('dwr', 7, 0, K.Var(), K.Var())

    def test_divide_held(self):
        _lib, r = kappa2()
        rows = {(x[0], x[1]): x[2] for x in r['rows']}
        self.assertEqual(rows[('kappa##pb_table_display_definition_manager', 'get_line_column/8 25')], 'exact')
        self.assertEqual(rows[('kappa##kappaBFM_buffer_hash_table', 'get_hash_value/3 11')], 'exact')
        self.assertNotIn('built-in divide_with_remainder/4', r['refusals'])

    def test_float_head(self):
        bits = lambda x: K.deref(x).bits
        (sol,) = self.call('cos', K.Flt.of(0.0), K.Var())
        self.assertEqual(bits(sol[1]), K.Flt.of(1.0).bits)
        (sol,) = self.call('cos', K.Flt.of(0.5), K.Var())
        self.assertEqual(bits(sol[1]), K.Flt.of(0.5).bits)
        self.assertEqual(len(self.call('cos', K.Flt.of(0.0), K.Flt.of(1.0))), 1)
        # my_cos(0.0,1.0) gets both floats from the pool (pmi 29), as
        # my_cos(_,0.5) its one
        ops = [c[1] for c in code(self.t, 'my_cos')]
        self.assertEqual(ops.count(0x29), 3)
        self.assertNotIn(0xa8, ops)
        (sol,) = self.call('vf', K.Var())
        v = K.deref(sol[0])
        self.assertEqual(bits(v.args[0]), K.Flt.of(3.14).bits)

    def test_float_pool_held(self):
        # the held {3.14}: kcm.esp:2756, `29 01 ed 41` @12f5
        lib, _r = kappa2()
        ht = lib.templates['kappa##pb_kappa_command_manager']
        self.assertEqual(espc._pool_held(ht, 0x12f5 + 0xed41 - 0x10000), ('svec', [('flt', 0x4048f5c3)]))
        self.assertEqual(espc.pool_term(('vec', [('flt', 3.14)])), ('vec', [('flt', 0x4048f5c3)]))

    def test_never_bound(self):
        self.assertEqual(repr(self.call('free', K.Var())), '[[2]]')
        self.assertEqual(repr(self.call('free2', K.Var())), '[[2]]')
        # `\\==` on a never-bound variable (2026-11-30, "Do recommended"):
        # the same form, so it succeeds
        self.assertEqual(repr(self.call('nfree', K.Var())), '[[1], [2]]')   # no cut: both
        ors = [p.name for p in self.t.preds() if p is not None and p.name.startswith('$or$')]
        # the never-bound side is a new variable (pmi a1 R R), then blt 62
        # (65 for `\\==`)
        got = []
        for n in ors:
            ops = [c[1:] for c in code(self.t, n)]
            (a1,) = [c for c in ops if c[0] == 0xa1]
            self.assertEqual(a1[1], a1[2])
            (cmp,) = [c for c in ops if c[0] in (0x62, 0x65)]
            self.assertIn(a1[1], cmp[1:3])
            got.append(cmp[0])
        self.assertEqual(sorted(got), [0x62, 0x62, 0x65])
        for src in (':b(C,X) :- X2 == [], X2 = 1, X = X2;', ':n(C,X) :- X2 \\== [], X2 = 1, X = X2;'):
            ts, _failed = espc.compile_text('class u has\n%s\nend.' % src, 'user')
            self.assertEqual([r[1] for r in ts[0].refusals], ['unbound input'], src)

    def test_same_term(self):
        a = K.Atom('a')
        s = lambda x, y: len(self.call('same', x, y))
        self.assertEqual(s(K.Cons(a, K.NIL), K.Cons(a, K.NIL)), 1)
        self.assertEqual(s(K.Cons(a, K.NIL), K.Cons(K.Atom('b'), K.NIL)), 0)
        self.assertEqual(s(K.Vec([a, 1]), K.Vec([a, 1])), 1)
        self.assertEqual(s(K.Vec([a, 1]), K.Vec([a, 1, 2])), 0)
        self.assertEqual(s(K.Flt.of(2.5), K.Flt.of(2.5)), 1)
        x, y = K.Str(''), K.Str('')
        x.text = y.text = 'ab'
        self.assertEqual(s(x, y), 0)                     # strings: storage
        self.assertEqual(s(K.Cons(x, K.NIL), K.Cons(x, K.NIL)), 1)
        self.assertEqual(s(K.Var(), K.Var()), 0)


class MendelsSlotNeverBound(unittest.TestCase):
    """A slot read whose object is a variable found nowhere else in the
    clause (MENDELS's simulation step, 2026-12-03; espc.
    never_bound_slot_object): switch.esp:264-266 chkLink/2's `C =
    Class!flg` with Class not in its head (and sum's textname.v32:17
    `:get_textname(_,S) :- S = Class!textname;`, the same slip).  The
    object is put as a new variable (pmi a1 R R) and read by blt 27, so
    the clause compiles (before: 'unbound input', and its callers 'calls
    a refused local' up to get_sw_data/4) and refuses loudly only if it
    runs (kl0 'unbound receiver').  A variable bound later in the clause
    still refuses at compile time.

    Injections, OBSERVED 2026-12-03 (tools/injections/mendels_sim.json):
    the rule off (`fresh = set()`) fails test_compiles, test_loud,
    test_mendels_expand_mdl, test_package, test_mendels_anchor and
    test_mendels_drive test_simulation (the first firing stops at
    get_sw_data/4); the object put as the atom [] instead of a new variable
    fails test_compiles and test_loud."""
    T = '''class t has
attribute flg := 7;
:ok(C,X) :- X = C!flg;
:slip(_,X) :- X = Class!flg;
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def test_compiles(self):
        self.assertEqual(self.t.refusals, [])
        ops = [c[1:] for c in code(self.t, 'slip')]
        (a1,) = [c for c in ops if c[0] == 0xa1]
        self.assertEqual(a1[1], a1[2])
        (get,) = [c for c in ops if c[0] == 0x27]
        self.assertEqual(get[1], a1[1])          # blt 27's object: the new variable
        (sol,) = K.call_class_method(self.m, 'user##t', 'ok', [K.Var()])
        self.assertEqual(K.deref(sol[0]), 7)

    def test_loud(self):
        with self.assertRaises(K.Refusal) as e:
            K.call_class_method(self.m, 'user##t', 'slip', [K.Var()])
        self.assertEqual(e.exception.cause, 'unbound receiver')

    def test_bound_later_refuses(self):
        src = 'class u has\n:b(C,X) :- X = Obj!flg, Obj = C;\nend.'
        ts, _failed = espc.compile_text(src, 'user')
        self.assertEqual([r[1] for r in ts[0].refusals], ['unbound input'])


class DesqSource(unittest.TestCase):
    """The constructs the held desq sources use that espc refused or
    dropped (DESQ, IFS No.64, 2026-12-26; 995 predicates by the census's
    count of callers): a quoted operator name used infix, a symbol run
    standing as an argument, a float with an exponent, a variable first
    used as a built-in's input that only a later call or the head's own
    expression names, and the filler cell 0x7E7E as layout.

    Injections, OBSERVED 2026-12-26: a quoted atom never infix fails
    test_quoted_infix; the run split as before fails
    test_symbol_run_argument; 0x7E7E unmapped fails test_filler_cell; the
    exponent refused, or its sign lost, fails test_exponent; the
    never-bound rule off fails test_head_expression_only and
    test_never_bound_before_a_call."""

    def one(self, body):
        t = compile_one('class t has\n%s\nend.' % body)
        self.assertEqual(t.refusals, [])
        return K.Machine(espc.library([t]))

    def test_quoted_infix(self):
        # assertretract.esp:146 `Data '=..' [Predicate|Args]`
        d, nerr = espc.parse_text("class t has\n:p(_,D,F) :- D '=..' [F|_];\nend.")
        self.assertEqual((nerr, espc.source_refusals(d, 't')), (0, []))
        q = d[0]['clauses'][0]['body']
        d, _ = espc.parse_text("class t has\n:p(_,D,F) :- D =.. [F|_];\nend.")
        self.assertEqual(espc.strip_lines(q), espc.strip_lines(d[0]['clauses'][0]['body']))

    def test_symbol_run_argument(self):
        # operat1.esp:114 `:add_operator(Op_pool, :=:, xfx, 700)`; `X=-1`
        # (a run that opens an operand) still splits
        toks = [t[1] for t in espc.esplex.tokenize('a(O, :=:, x), X=-1, b(<:>)')]
        self.assertEqual(toks, ['a', '(', 'O', ',', ':=:', ',', 'x', ')', ',', 'X', '=', '-', '1',
                                ',', 'b', '(', '<:>', ')'])

    def test_exponent(self):
        # slong.esp:30 `ZZ1 < 1.0e-5, ZZ1 > -1.0e-5`
        m = self.one(':p(_,X,small) :- X < 1.0e-5, X > -1.0e-5, !;\n:p(_,_,large);')
        for x, want in ((0.000001, 'small'), (-0.000001, 'small'), (0.0001, 'large'), (-0.0001, 'large')):
            (sol,) = K.call_class_method(m, 'user##t', 'p', [K.Flt.of(x), K.Var()])
            self.assertEqual(K.deref(sol[-1]).name, want, x)

    def test_never_bound_before_a_call(self):
        # assertretract.esp:177-179's `Obj!next:= Obj1, insert(Obj1,...)`:
        # the clause compiles and the call gets an unbound argument
        m = self.one('attribute n := 0;\n:p(C,R) :- C!n := X, q(X,R);\nlocal\n'
                     'q(X,free) :- unbound(X), !;\nq(_,bound);')
        # the store itself is refused since F6-47 (2026-12-20); let through,
        # the call after it is reached
        with self.assertRaises(K.Trapped):
            K.call_class_method(m, 'user##t', 'p', [K.Var()])
        with mock.patch.object(K, 'UNBOUND_STORE_REFUSED', False):
            (sol,) = K.call_class_method(m, 'user##t', 'p', [K.Var()])
        self.assertEqual(K.deref(sol[-1]).name, 'free')

    def test_head_expression_only(self):
        # dval.esp:330-331 `t_var(X):- atom(X); t_var(-(X)):- atom(X);`: the
        # second clause compiles, and fails on its unbound X
        m = self.one(':p(_,X) :- t_var(X);\nlocal\nt_var(X) :- atom(X);\nt_var(-(X)) :- atom(X);')
        self.assertEqual(len(K.call_class_method(m, 'user##t', 'p', [K.Atom('a')])), 1)
        self.assertEqual(K.call_class_method(m, 'user##t', 'p', [3]), [])

    def test_head_expression_permanent(self):
        # qucomp/utilit.esp:192-214's clas/4, two definitions in one: the
        # first three clauses answer, and the clauses whose head
        # expressions `F-FV` are never bound before `X1=<F` compile
        m = self.one(':p(_,L,A,B) :- clas(3,L,A,B), !;\nlocal\n'
                     'clas(_,[],[],[]);\nclas(F,[X1|X],[X1|L],R):- X1=<F, clas(F,X,L,R);\n'
                     'clas(F,[X1|X],L,[X1|R]):- F<X1, clas(F,X,L,R);\n'
                     'clas(F-FV,[X1-X1V|X],[X1-X1V|L],R):- X1=<F, clas(F-FV,X,L,R);')
        (sol,) = K.call_class_method(m, 'user##t', 'p', [K.Cons(5, K.Cons(1, K.Cons(3, K.NIL))),
                                                         K.Var(), K.Var()])
        self.assertEqual([repr(K.deref(x)) for x in sol[-2:]], ['[1,3]', '[5]'])

    def test_comparison_as_data(self):
        # program-e.tex:7754 `p(X,Y) :- q(X = Y);` is `q(unify(X,Y));`;
        # henk.esp:93 get_op(not_less_than,X,Y,...); a back-quote keeps it
        m = self.one(':p(_,1,(a = b));\n:p(_,2,(a >= b));\n:p(_,3,(a > b));\n:p(_,4,(a =< b));\n'
                     ':p(_,5,`(a = b));\n:p(_,6,[``(a < b)]);\n:p(_,7,(a == b));\n'
                     ':p(_,8,N) :- N = 2, 1 < N;')
        got = {}
        for n in range(1, 9):
            (sol,) = K.call_class_method(m, 'user##t', 'p', [n, K.Var()])
            got[n] = repr(K.deref(sol[-1]))
        self.assertEqual(got, {1: '{unify,a,b}', 2: '{not_less_than,a,b}', 3: '{less_than,b,a}',
                               4: '{not_less_than,b,a}', 5: '{=,a,b}', 6: '[{<,a,b}]', 7: '{equal,a,b}', 8: '2'})

    def test_filler_cell(self):
        # predic.esp:2119, four 0x7E7E between `)` and `,`
        text, enc = espc.esplex.decode(b':p(_) :- q(1)\x1b$B~~~~\x1b(B, r;')
        self.assertEqual([t[1] for t in espc.esplex.tokenize(text)],
                         [':', 'p', '(', '_', ')', ':-', 'q', '(', '1', ')', ',', 'r', ';'])


class MendelsMinus(unittest.TestCase):
    """minus/2 (MENDELS's next gaps, owner decision 2026-11-30, "Do
    recommended"; psi/readme/mendels_drives.md "MENDELS's recommended gaps"): minus(X, Y)
    is blt 47 X Y 00, Y := -X.  The name HELD-SOURCE (cil
    src/cil_kl0.esp:166, 377) and the held microcode's mnemonic MINUS at
    147; the instruction KNOWN-PLAINTEXT (kappa2 ROEDIT.ESP:93-94, `-Length`
    held as `47 00 04 00` @97 and `47 00 00 00` @9b of
    kappa##kappaRDO_edit get_substring/4); the call by name compiling to it
    INFERENCE; floats INFERENCE (MENDELS's callers, sin_cos.esp:71
    `minus(Theta - 180.0, Theta2)`, pass them).

    Injections, OBSERVED 2026-11-30 (tools/inject_run.py
    tools/injections/mendels_recommended.json): psi/readme/mendels_drives.md "MENDELS's
    recommended gaps"."""
    T = '''class t has
:neg(C,X,Y) :- minus(X,Y);
:negx(C,X,Y) :- minus(X - 180.0,Y);
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def call(self, sel, *xs):
        return K.call_class_method(self.m, 'user##t', sel, list(xs))

    def test_minus_cells(self):
        self.assertEqual(self.t.refusals, [])
        # receiver last: X in A0, the result in a register of espc's own
        # (then got into A1): `47 00 R 00`
        (blt,) = [c for c in code(self.t, 'neg') if c[0] == 0x21 and c[1] == 0x47]
        self.assertEqual(blt[2], 0)
        (p,) = [p for p in self.t.preds() if p is not None and p.name == 'neg']
        (w,) = [c[3] for c in p.cells if c[1] == 0x21 and c[3] >> 24 == 0x47]
        self.assertEqual(w & 0xff, 0)

    def test_minus_values(self):
        (sol,) = self.call('neg', 7, K.Var())
        self.assertEqual(K.deref(sol[1]), -7)
        (sol,) = self.call('neg', -3, K.Var())
        self.assertEqual(K.deref(sol[1]), 3)
        (sol,) = self.call('neg', K.Flt.of(2.5), K.Var())
        self.assertEqual(K.deref(sol[1]).bits, K.Flt.of(-2.5).bits)
        (sol,) = self.call('negx', K.Flt.of(200.0), K.Var())
        self.assertEqual(K.deref(sol[1]).bits, K.Flt.of(-20.0).bits)
        self.assertEqual(len(self.call('neg', 4, -4)), 1)
        self.assertEqual(len(self.call('neg', 4, 4)), 0)
        # F6 fifth milestone (owner decision 2026-12-10): a non-number
        # operand of blt 40-49 traps illegal_input (W16 2, as the held
        # syspsi words for an unbound one; for blt 47 on an atom INFERENCE)
        with self.assertRaises(K.Trapped):
            self.call('neg', K.Atom('a'), K.Var())

    def test_minus_held(self):
        # every held blt 47 is `47 X R 00`: the witness's clause
        lib, _r = kappa2()
        ht = lib.templates['kappa##kappaRDO_edit']
        ws = [c[3] for p in ht.preds() if p is not None and p.name == 'get_substring'
              for c in p.cells if c[1] == 0x21 and c[3] >> 24 == 0x47]
        self.assertEqual(ws, [0x47000400, 0x47000000])


class UnaryMinus(unittest.TestCase):
    """`-X` on a non-constant (MENDELS's expand_mdl step, 2026-11-30;
    psi/readme/mendels_drives.md "expand_mdl/1 and unary minus"): the
    macro `-X` has the generating predicate minus(X, Y) and the expanded
    pattern Y (TM-388 §3.7.2 (2) table, p.69, PRINTED), so it is blt 47
    X R 00.  The witness KNOWN-PLAINTEXT: kappa2 ROEDIT.ESP:92-94, clause
    2 of kappa##kappaRDO_edit get_substring/4, held @97-@a0.  The register
    for R (X's own at its last use, else a fresh one, no copy first) is
    fitted to those two cells (OURS beyond them).  Before, espc refused
    it ('arithmetic -X', 7 kappa2 refusals).

    Injections, OBSERVED 2026-11-30 (tools/inject_run.py
    tools/injections/mendels_expand_mdl.json): see
    psi/readme/mendels_drives.md "expand_mdl/1 and unary minus"."""
    T = '''class t has
:neg(C,X,Y) :- Y = -X;
:neg2(C,X,Y) :- p(-X, X, Y);
:negs(C,X,Y) :- Y = -(X * 2);
local
get_substring(Length,String,Normalized_offset,Substring) :-
    new_string(Substring,-Length,16),
    get_substring_minus(-Length,0,Normalized_offset - 1,String,Substring);
get_substring_minus(_,_,_,_,_);
p(A, B, {A, B});
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def call(self, sel, *xs):
        return K.call_class_method(self.m, 'user##t', sel, list(xs))

    def test_compiled(self):
        self.assertEqual(self.t.refusals, [])

    def test_witness_cells(self):
        # the held clause, @97-@a0: 47000400 a7050010 1c040405 23040300
        # 47000000 46020102 a3040300 a3030100 a7010000 61......; espc
        # matches every cell but new_string's (`1c 05 04 05`: its S = T
        # form, psi/espc.py Body.builtin, an older open choice)
        (p,) = [p for p in self.t.preds() if p is not None and p.name == 'get_substring']
        ws = [c[3] for c in p.cells]
        self.assertEqual(ws[0], 0x47000400)
        self.assertEqual(ws[1], 0xa7050010)
        self.assertEqual(ws[3:9], [0x23050300, 0x47000000, 0x46020102,
                                   0xa3040300, 0xa3030100, 0xa7010000])

    def test_values(self):
        (sol,) = self.call('neg', 7, K.Var())
        self.assertEqual(K.deref(sol[1]), -7)
        (sol,) = self.call('neg', -3, K.Var())
        self.assertEqual(K.deref(sol[1]), 3)
        (sol,) = self.call('neg', K.Flt.of(2.5), K.Var())
        self.assertEqual(K.deref(sol[1]).bits, K.Flt.of(-2.5).bits)
        (sol,) = self.call('neg2', 5, K.Var())
        self.assertEqual(repr(K.deref(sol[1])), repr(K.Vec([-5, 5])))
        (sol,) = self.call('negs', 4, K.Var())
        self.assertEqual(K.deref(sol[1]), -8)


class BackQuote(unittest.TestCase):
    """The back-quote (MENDELS's expand_mdl step, 2026-11-30;
    psi/readme/mendels_drives.md "expand_mdl/1 and unary minus").
    TM-388 §3.7.2 (5) p.71, PRINTED: `(term) suppresses only the
    top-level macro of the term (the deeper ones are expanded); ``(term)
    suppresses every macro in it.  So `(Name/_) is the structure
    '/'(Name, _), not a division whose operand is void: espc refused
    MENDELS's held expand_mdl.esp:291-296 mk_pipe_meth/5 with "cannot put
    a void".  The reader gives `` as two nested back-quotes, read as one
    (OURS).  Before, espc made `(T) the structure {'`', T}.

    Injections, OBSERVED 2026-11-30: see the readme section above."""
    T = '''class t has
:mk(C,N,T,N2,Z,L) :- mk_pipe_meth(N,T,N2,Z,L);
:sq(C,A,B,X) :- X = `(A+B);
:sq_deep(C,A,X) :- same(`(f(A+1)), X);
:dq(C,A,X) :- X = ``(f(A+1));
:dq2(C,A,B,X) :- X = ``((A/B));
:hd(C,`(A/B),A,B);
local
same(X, X);
mk_pipe_meth(N, [], N, [], []);
mk_pipe_meth(N, [`(Name/_)|T], N2, [method(Name, [pipe(N)])|Z],
                                [{Name, N}|L]) :-
        !,
        mk_pipe_meth(N+1, T, N2, Z, L),
        !;
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        cls.m = K.Machine(espc.library([cls.t]))

    def call(self, sel, *xs):
        return K.call_class_method(self.m, 'user##t', sel, list(xs))

    def s(self, *xs):
        return K.Vec([K.Atom(x) if isinstance(x, str) else x for x in xs])

    def test_compiled(self):
        self.assertEqual(self.t.refusals, [])

    def test_mk_pipe_meth(self):
        a, b = K.Atom('a'), K.Atom('b')
        ports = K.Cons(self.s('/', 'a', 'x'), K.Cons(self.s('/', 'b', 'y'), K.NIL))
        (sol,) = self.call('mk', 3, ports, K.Var(), K.Var(), K.Var())
        n2, z, ll = (K.deref(x) for x in sol[2:5])
        self.assertEqual(n2, 5)
        meth = lambda nm, n: self.s('method', nm, K.Cons(self.s('pipe', n), K.NIL))
        self.assertEqual(repr(z), repr(K.Cons(meth(a, 3), K.Cons(meth(b, 4), K.NIL))))
        self.assertEqual(repr(ll), repr(K.Cons(K.Vec([a, 3]), K.Cons(K.Vec([b, 4]), K.NIL))))
        # a port that is not Name/_ does not match
        self.assertEqual(self.call('mk', 0, K.Cons(self.s('-', 'a', 'x'), K.NIL),
                                   K.Var(), K.Var(), K.Var()), [])

    def test_top_level_only(self):
        (sol,) = self.call('sq', 1, 2, K.Var())
        self.assertEqual(repr(K.deref(sol[2])), repr(self.s('+', 1, 2)))
        # the deeper macro is expanded: f(A+1) with A+1 computed
        (sol,) = self.call('sq_deep', 1, K.Var())
        self.assertEqual(repr(K.deref(sol[1])), repr(self.s('f', 2)))

    def test_double(self):
        (sol,) = self.call('dq', 1, K.Var())
        self.assertEqual(repr(K.deref(sol[1])), repr(self.s('f', self.s('+', 1, 1))))
        (sol,) = self.call('dq2', 6, 3, K.Var())
        self.assertEqual(repr(K.deref(sol[2])), repr(self.s('/', 6, 3)))

    def test_head(self):
        (sol,) = self.call('hd', self.s('/', 'p', 'q'), K.Var(), K.Var())
        self.assertEqual((repr(K.deref(sol[1])), repr(K.deref(sol[2]))), ("p", "q"))

    def test_mendels_expand_mdl(self):
        # the held chain compiles: expand_mdl/1 -> sub_obj/9 -> subObj/10
        # -> mk_pipe_meth/5 (expand_mdl.esp:291-296); MENDELS's package
        # refusals 123 -> 92 (expand_mdl.esp's chain and the
        # mdl_check classes' ``((OrNm/or)) heads); 92 -> 79 with `=\=` as blt 65; 79 -> 75
        # with frozen/2 as blt 04 (med_meth_command items_to_slots/2, its
        # $or$6/2 and slots_command/1's two, MENDELS's census-30 gaps); 75
        # -> 64 with a negative float constant and a negative arithmetic
        # operand (sin_cos.esp's 11, the edit-the-expanded-object step)
        import mendels
        _ts, r = mendels.compile_package()
        self.assertEqual([x for x in r['refused'] if x[0] == 'mendel##expand_mdl'], [])
        # 64 -> 8 with new_stack_vector/2 and slots named by a variable
        # (reduce.esp, db.esp, table.esp; the doit step, 2026-12-02); 8 -> 2
        # with a slot read of a never-bound object (switch.esp chkLink/2's
        # chain, MENDELS's simulation step, 2026-12-03); 2 -> 1 with
        # vector_tail/3 (KNOV, 2026-12-09: flat_mdl head_name_modify/3);
        # 1 -> 0 with DESQ's never-bound variable (2026-12-26)
        self.assertEqual(len(r['refused']), 0)


class RegisterCache(unittest.TestCase):
    """espc's register cache after a register is overwritten (2026-11-25).
    A free register may still be recorded as holding a cached copy of a
    permanent variable; a write into it that did not replace the record
    left the cache naming the register, and a later read of the variable
    took the new contents.  Two writers did that: slotset's put of the
    slot name (found by window M5: window_pane create/7, `add on w`), and
    a built-in's output register when the output is a constant (the
    register is read, not bound, so the stale record was restored).  The
    fix drops the record in Regs.lowest(), where every such register is
    handed out.

    In each clause below Z (A2) and the receiver O (A3) are permanent:
    they live across ok/1.  ok3/3 is the next call, so A0-A2 are its
    pending arguments and an arithmetic result goes to A3 or above.

    Injections (2026-11-25, observed; each from a copy of espc.py,
    restored by copy, cmp clean):
    - the whole fix reverted (full test_espc.py and test_kl0.py runs):
      test_slot_name_put ([3, 106, b]: `O!c := Z` stored the atom b, the
      slot name of `O!b := X + 6`, put in the register that cached Z) and
      test_builtin_output_to_constant ([0, 0, 5]: the element read into
      W's register, where W is 3) FAIL, nothing else; test_kl0 OK.  (On
      the same compiler `O!c := Z + 1` refused `add on b`, by a scratch
      run; the test stops at name1.)
    - only the eviction in Regs.lowest() removed, slotset's own record of
      the name kept (full test_espc.py run): only
      test_builtin_output_to_constant FAILS.
      Slotset's record is then redundant with the eviction (removing it
      alone fails nothing); it is kept so that the name's register is
      recorded where it is written."""
    T = '''class rc has
instance
attribute a := 0, b := 0, c := 0;
:name1(O, X, Y, Z) :- ok(O), O!a := Z, O!b := X + 6, O!c := Z, ok3(O, X, Y);
:name2(O, X, Y, Z) :- ok(O), O!a := Z, O!b := X + 6, O!c := Z + 1, ok3(O, X, Y);
:elem(O, X, Y, Z) :- ok(O), W = Z, vector_element(Y, 0, 5), O!c := W, ok3(O, W, Y), ok(W);
:get(O, A, B, C) :- A = O!a, B = O!b, C = O!c;
local
ok(_);
ok3(_, _, _);
end.'''

    @classmethod
    def setUpClass(cls):
        cls.t = compile_one(cls.T)
        assert not cls.t.refusals, cls.t.refusals

    def run_set(self, sel):
        m = K.Machine(espc.library([self.t]))
        cid = K.ClassRef('user##rc')
        (o,) = [K.resolve(m.x[0]) for _ in m.solve_send(cid, 'new', [K.Var(), cid])]
        m.reset()
        n = sum(1 for _ in m.solve_send(o, sel, [100, K.Vec([5, 6]), 3, o]))
        self.assertEqual(n, 1)
        m.reset()
        regs = [K.Var(), K.Var(), K.Var(), o]
        (got,) = [[K.resolve(r) for r in regs[:3]] for _ in m.solve_send(o, 'get', regs)]
        return got

    def test_slot_name_put(self):
        self.assertEqual(self.run_set('name1'), [3, 106, 3])
        self.assertEqual(self.run_set('name2'), [3, 106, 4])

    def test_builtin_output_to_constant(self):
        self.assertEqual(self.run_set('elem'), [0, 0, 3])

    def test_compare_reads_its_own_operand(self):
        # `X < X + 1`: the comparison marked X's register 'cmp' while Y
        # was put, so Y's read of X lost it: a KeyError for a temporary, a
        # TypeError at the allocate for a head argument not yet saved
        # (both observed on the compiler before 2026-11-25).  X's register
        # now keeps its record, as in arith().  Injection (observed, from
        # a copy, restored by copy, cmp clean; full test_espc.py): that
        # keeping reverted, only this test ERRORS
        t = compile_one('''class cmpx has
:temp(C, X) :- X < X + 1;
:temp2(C, X, Y) :- X + 1 > X, Y = X;
:head(C, X) :- X < X + 1, ok(X), ok(X);
local
ok(_);
end.''')
        self.assertEqual(t.refusals, [])
        m = K.Machine(espc.library([t]))
        for sel in ('temp', 'head'):
            self.assertEqual(len(K.call_class_method(m, 'user##cmpx', sel, [5])), 1)
        (r,) = K.call_class_method(m, 'user##cmpx', 'temp2', [5, K.Var()])
        self.assertEqual(K.resolve(r[1]), 5)


class Structure(unittest.TestCase):
    def test_counts(self):
        c = check()['counts']
        self.assertEqual((c['templates'], c['with source'], c['classes compiled']), (121, 109, 109))
        self.assertEqual([c['%s agree' % a] for a in ('natures', 'slots', 'methods', 'locals')],
                         [109, 108, 108, 109])
        self.assertEqual(c['demon sets agree'], 109)
        # 991 compared, 243 exact before the string built-ins (string/3,
        # new_string/3, string_element/3, set_string_element/3) and the
        # head-save fix (a permanent head variable after a structured
        # argument: 246 -> 247), 2026-11-24.  1051 / 247 before the step 3c
        # rows (add, type tests, string_tail, equal_string, substring,
        # search_character, stack_vector): no exact predicate lost.
        # 1234 / 256 before step 3d's rows (vector_to_list, set_subvector,
        # `{}` and four-element vectors): none lost.  1241 / 258 before
        # X*Y on two registers (blt 42, 2026-11-25): 39 refused predicates
        # compile, none exact, no compared one changes its class.  1280 /
        # 258 before window M10's key macros (mouse#B, key#N, control#"c",
        # pf#N: espc.py key_constant; row by row against the macros
        # disabled, 2026-11-26): as_view_select_window read/2 (p_menu.esp)
        # and time_graph_window read_com/2 compile (refused -> moves and
        # environment), and read/2's $or$s are compared (4 other, 3 held
        # only); none exact, no compared row changes its class.  But
        # read/2 nests five deep, and the held compiler puts its three
        # X-range disjunctions one level deeper than espc does
        # (read/2.35#1#1#1#1#1-3 held, #1#1#1#3 and #1#1#2 ours): so two
        # $or$s are paired with another arity and two are compiled only,
        # the first such rows.  FOUND (2026-11-26, a compile probe): espc
        # flattens a parenthesised disjunction that is an outer one's first
        # alternative, `(A ; B) ; C`, into ONE $or$ of three clauses
        # (espc.py flat/2 in disjunction/3; the probe `((Y<1,!,fail ;
        # Y>=1,!,fail) ; R=c)` gives the single local $or$0/2), and the
        # held rows (one level deeper, three leaves under it) fit the held
        # compiler keeping the inner $or$ its own predicate.  A cut is
        # local to its $or$, so this is a BEHAVIOURAL difference, not only
        # numbering: held, `A, !, X` with X failing fails the inner $or$
        # and C is still tried; ours, the cut commits past C.
        # FIXED 2026-11-26 (espc.py alternatives/1; NestedDisjunction):
        # 1,289 compared, 258 exact.  read/2's three X-range $or$s
        # (#1#1#1#1#1-3) are compared ('other', like the rest of read/2),
        # #1#1#1#1 and #1#1#1#2 pair at the held arity 3 (2 before), the
        # two compiled-only rows are gone, and #1#1 other -> moves and
        # environment.  Both invariants are back to 0.
        # MENDELS (2026-11-27; row by row against 83a23c04's espc.py): the
        # built-ins atom/1, heap_vector/2, freeze/2, melt/2, object/3,
        # not_equal_string/2 and repeat/0, and a component named
        # `Class$name` (as qxt##name_table new_expr/2 @4e): 1,289 -> 1,432
        # compared, 258 -> 263 exact.  No row lost: 54 predicates refused
        # before are compiled (23 moves and environment, 15 indexing and
        # other, 9 other, 4 exact, 3 clause order) and 89 of their $or$s
        # are compared (one exact)
        # MENDELS's temporary_menu step (2026-11-27; row by row against
        # ad5d7eae's espc.py and kl0_opcodes.tsv): vectors of 7 to 255
        # elements (b7), float constants (pmi a8 and a float cell), X/Y
        # on two registers (blt 43) and blt 6c/6d: 1,432 -> 1,710
        # compared, 263 -> 281 exact.  No exact row lost: 149 refused
        # rows compile (48 clause order, 41 moves and environment, 29
        # other, 16 indexing and other, 15 exact) and 131 of their $or$s
        # are compared (3 exact); 6 'held uses an unwitnessed opcode'
        # rows (6c) change class (4 compared, 2 '$or$ of a refused
        # predicate'); one new compiled-only row (below)
        # MENDELS's window mixins (2026-11-27; row by row against
        # 14bfb013): number/1 (blt 13, witnessed here at p_wshell.esp:181)
        # and its test-and-branch blt e8 (p_tgraph.esp:46-47) are rows:
        # 1,710 -> 1,717 compared, 281 exact.  time_graph get_time_data/2,
        # go/2 and make_data_list/6 and what_manipulator_shell extend/3
        # and history_exe/4 compile (refused before); their $or$s are
        # compared (2 'held uses an unwitnessed opcode' -> 1 other, 1
        # moves and environment); no exact row lost.  not/1 and atomic/1
        # (MENDELS's create step drives, 2026-11-28; row by row against the
        # equal/2 commit): 1,717 -> 1,722 compared, 281 exact (1 refused
        # row and 4 $or$s of a refused predicate now compared: 3 moves and
        # environment, 2 other); no exact row lost.  A slot read inside a
        # structure (espc hoist_slots, 2026-11-30; row by row against the
        # hoist off): 1,722 -> 1,728 compared, 281 exact (paragraph##v
        # init_graph/6 and four *_scale_* refused -> compared, 1 $or$);
        # no exact row lost.  A float in a head a pool constant (MENDELS's
        # next gaps, 2026-11-30; row by row against floats refused there):
        # 1,728 -> 1,730 compared, 281 -> 282 exact (wshell_buffer
        # create/2, which gets a float constant from the pool); no exact
        # row lost.  `=\\=` as blt 65 (MENDELS's phase drives, 2026-12-01;
        # row by row against the mapping removed): 1,730 -> 1,821
        # compared, 282 -> 292 exact (profiler_view_monitor goal/1 and
        # read/2, history_manipulator next_one/1, previous_one/1,
        # set_item/2 and update_pos/4, what_manipulator_shell analyze/3,
        # view_selector check_reshape/3 refused -> exact; grade_h
        # init/3.35#1 and #2 -> exact); no exact row lost.
        # new_stack_vector/2 (blt 1a) and slots named by a variable (the
        # doit step, 2026-12-02; row by row against 3857f846's espc.py):
        # 1,821 -> 1,834 compared, 292 -> 294 exact (array_index_buffer
        # get_contents_at/4 and get_partial_contents/4 refused -> exact);
        # no exact row lost.  list/1 (blt 0c), floating_point/1 (blt 02)
        # and area_top_pointer/3 (the Librarian step, 2026-12-02; row by row
        # against the three removed): 1,835 compared (1 refused -> moves and
        # environment), 294 exact; no exact row lost.  T5 (2026-12-03; row
        # by row against bd2704f8): set_substring/4 (blt 35), the register
        # form of arithmetic over 255, and the unify fix for `X = Y` with
        # both new (Y's occurrence counted twice): 1,868 compared (33
        # refused -> other / moves / indexing / clause order / registers),
        # 295 exact (1 under a $or$ -> exact); no exact row lost.  CHAL
        # (2026-12-08; row by row against aae9fed4's espc.py and esplex.py):
        # `mod`/`div` as blt 44 (before: compiled silently as structures),
        # the singleton input, `=:=`, list_to_vector/3, the reader fixes:
        # 1,870 compared (bar_v set_all/3 and set_y_max_all/5 refused ->
        # other), 295 exact; 27 other -> moves and environment and 2 other
        # -> registers (the `mod` rows of the bar and line classes); no
        # exact row lost.  txtstrct (2026-12-08; row by row against
        # dfe6cfab's espc.py): double_bytes# (37 refusals), the repeated
        # head temporary, cut_and_fail/0, add/3, subtract/3: 1,908
        # compared, 297 exact (time_graph_window black_paint/1 and
        # half_gray/1 refused -> exact); no exact row lost
        # ICOTEXT (2026-12-09; row by row against hoist_slots without
        # 'arith'): an expression inside a structure unified with a bound
        # variable evaluated first: 1,908 -> 2,114 compared, 297 -> 300
        # exact (scroll and scale draw_title/8, profiler_icon_image_lib
        # test/1 refused -> exact: the held cells evaluate it first too);
        # no exact row lost
        # e4 or c4 by the held rule and d0 in a local (2026-12-19, TryKind):
        # 300 -> 334 exact (all from moves and environment, 8 more ->
        # registers; no row moves the other way); class constants as
        # locations and GVCT4-6 (SmallVectorsAndClassConstants): 334 -> 336
        # argument registers kept in an e4 / e2 clause (2026-12-20,
        # ShallowArguments): 336 -> 347; a4 / a5 at every load (UnsafeLoads):
        # 347 -> 350.  No exact row lost, no row of either corpus moves back
        self.assertEqual((c['pred compared'], c['pred exact']), (2114, 350))
        self.assertEqual(c['key collisions'], 0)
        self.assertEqual(c['$or$ paired with another arity'], 0)
        # 0 -> 1 with the temporary_menu step: receiver send/3 compiles
        # whole now (its 5-element vectors), and espc makes 26 $or$s in it
        # where the held cells have 25.  #1-#25 pair with the same nesting
        # (#2#1, #3#1, #25#1#1-2: read_code's repeat and its disjunction
        # are #25); ours #26 is, by source order, the last disjunction in
        # send/3, set_what_items/5's `(Mode = pe, !, ... ; PredList1 =
        # PredList)` (receiver.esp:606; INFERENCE).  NOT RESOLVED: held
        # inlines it, merges it, or its source differs (the source is
        # version 3200, the .ptf 3500; test_aspect_differences)
        self.assertEqual(c['pred compiled only'], 1)

    def test_aspect_differences(self):
        # paragraph_version: the version slot, "3200" in the source and
        # "3500" in the .ptf; h_grade: two of its items do not parse
        rows = [(r[0], r[1]) for r in check()['rows'] if r[2] == 'aspect differs']
        self.assertEqual(rows, [('paragraph##paragraph_version', 'slots'),
                                ('paragraph##h_grade', 'methods')])

    def test_named_exact(self):
        got = {(r[0], r[1]): r[2] for r in check()['rows']}
        for cid, preds in (
                ('paragraph##icon_button', ['create/2 25', 'create/4 25', 'create/6 25',
                                            'set_position/3 35', 'set_size/3 35']),
                ('paragraph##list_index_buffer', ['add_first/3 35', 'add_last/3 35', 'count/2 35',
                                                  'create/2 25', 'get_contents/2 35',
                                                  'get_partial_contents/4 35', 'search/2 35',
                                                  'search_num/4 35'])):
            for p in preds:
                self.assertEqual(got[(cid, p)], 'exact', (cid, p))


class TryKind(unittest.TestCase):
    """F6 twelfth milestone (2026-12-19), FINDING: our compiler emitted e4 /
    e2 / e0 for every chain and dc for every neck cut.  On the held
    microcode e4 builds no choice point (0d41 keeps the alternative and the
    trail top in registers; ref/psi3/README.md), so a clause under it must
    cut before it allocates, calls or returns, and dc compares the barrier
    in A_arity, which only a send leaves there.  psi/kl0.py runs the pairs
    alike, so nothing showed it.  The rule is the held compiler's.

    Injections, OBSERVED: see ref/psi3/README.md, twelfth milestone.
    """

    FIRST = {0xe4: 'F', 0xc4: 'T'}

    @staticmethod
    def clauses(p_cells):
        """[(try op, the first op after it that commits, allocates, calls
        or returns)] for the clauses under e4 / e2."""
        out, pending = [], None
        for tag, op in p_cells:
            if tag != 0x20:
                continue
            if op in (0xe4, 0xe2):
                pending = op
            elif pending and (op == 0x5f or 0x60 <= op <= 0x7e or 0xd0 <= op <= 0xde or op in (0xf0, 0xf1)):
                out.append((pending, op))
                pending = None
            elif op in (0xe0, 0xc0, 0xfe):
                pending = None
        return out

    def cells(self, t):
        ps = sorted((p for p in t.preds() if p is not None), key=lambda p: p.offset)
        for p in ps:
            yield p, [(c[1], c[3] >> 24 if c[1] == 0x20 else None) for c in p.cells]

    def rule(self, ts):
        n, bad, dc, meth = 0, [], [], []
        for t in ts:
            for p, cells in self.cells(t):
                for op, first in self.clauses(cells):
                    n += 1
                    if first not in (0xd0, 0xd2, 0xd5):
                        bad.append((t.id, p.name, op, first))
                local = p.kind in (0x11, 0x12)
                if local and any(tag == 0x20 and op in (0xdc, 0xdd, 0xde) for tag, op in cells):
                    dc.append((t.id, p.name))
                if not local and any(tag == 0x20 and op == 0xe4 for tag, op in cells):
                    meth.append((t.id, p.name, p.kind))
        return n, bad, dc, meth

    def test_held(self):
        lib = espc.LB.Librarian()
        lib.load_held(pkgs=espc.PROGRAMS['paragraph'])
        n, bad, dc, meth = self.rule(lib.templates.values())
        self.assertGreater(n, 100)
        self.assertEqual((bad, dc, meth), ([], [], []))

    def test_standins(self):
        ts = []
        for f in sorted(glob.glob(os.path.join(espc.HERE, 'standin', '*.esp'))):
            with open(f, encoding='utf-8') as fh:
                got, _failed = espc.compile_text(fh.read(), 'user')
            ts += got
        n, bad, dc, meth = self.rule(ts)
        self.assertGreater(n, 100)
        self.assertEqual((bad, dc, meth), ([], [], []))


class ShallowArguments(unittest.TestCase):
    """F6 twelfth milestone (2026-12-20), FINDING 7 of ref/psi3/README.md: an
    e4 / e2 clause has no frame to give its arguments back from, so nothing
    that can fail may follow a write of a register below the arity.  The
    rule is the held compiler's; psi/kl0.py gives the arguments back, so it
    never showed that espc.py broke it.

    Injection, OBSERVED (2026-12-20): espc.SHALLOW_ARGS False fails
    test_standins and test_arithmetic, and nothing in the three classes
    beside this one; the counted boot (ref/psi3/kl0_count.py) stops at
    instruction 341.  TRY_KIND or LOCAL_CUT False fails test_standins too.
    """

    @staticmethod
    def writes(tag, lo, w):
        """(registers written, whether the instruction can only write)"""
        op, f = w >> 24, (w >> 16 & 255, w >> 8 & 255, w & 255)
        if tag == 0x60:
            return ([lo & 31], True) if lo & 0x80 else ([], False)
        if tag == 0x20:
            if 0xa0 <= op <= 0xb7:
                return [f[0]] + ([f[1]] if op == 0xa1 else []), True
            if op == 0x21:
                return [f[1]], True
            if op == 0x41:
                return [f[0]], False
            if op in (0x2b, 0x3b):
                return [f[1], f[2]], False
            return [], False
        if op in (0x27, 0x40, 0x41, 0x42, 0x43, 0x45, 0x46, 0x48, 0x49) or 0x50 <= op <= 0x55:
            return [f[2]], False
        if op in (0x25, 0x47):
            return [f[1]], False
        roles = next((r for o, r in espc.BUILTINS.values() if int(o, 16) == op), ())
        return [v for v, r in zip(f, roles) if r == 'out'], False

    def rule(self, ts):
        """(clauses under e4 / e2, writes of an argument register before the
        cut, those with something after them that can fail)"""
        n, moves, bad = 0, 0, []
        for t in ts:
            for p in t.preds():
                if p is None or p.kind not in (0x11, 0x12):
                    continue
                on, dirty = False, None
                for c in sorted(p.cells):
                    tag, lo, w = c[1], c[2], c[3]
                    if tag not in (0x20, 0x21, 0x60):
                        continue
                    op = w >> 24 if tag != 0x60 else None
                    if tag == 0x20 and op in (0xe4, 0xe2):
                        n, on, dirty = n + 1, True, None
                        continue
                    if tag == 0x20 and (0xd0 <= op <= 0xde or 0x5f <= op <= 0x7e or op in (0xe0, 0xc0, 0xf0, 0xf1, 0xfe)):
                        on = False
                    if not on:
                        continue
                    regs, only = self.writes(tag, lo, w)
                    if dirty is not None and not only:
                        bad.append((t.id, p.name, p.arity, dirty))
                        on = False
                        continue
                    if any(r < p.arity for r in regs):
                        moves += 1
                        dirty = c[0]
        return n, moves, bad

    def test_held(self):
        lib = espc.LB.Librarian()
        lib.load_held(pkgs=espc.PROGRAMS['paragraph'])
        n, moves, bad = self.rule(lib.templates.values())
        self.assertGreater(n, 1000)
        self.assertGreater(moves, 0)
        self.assertEqual(bad, [])

    def test_standins(self):
        ts = []
        for f in sorted(glob.glob(os.path.join(espc.HERE, 'standin', '*.esp'))):
            with open(f, encoding='utf-8') as fh:
                ts += espc.compile_text(fh.read(), 'user')[0]
        n, moves, bad = self.rule(ts)
        self.assertGreater(n, 1000)
        self.assertEqual((moves, bad), (0, []))

    def test_arithmetic(self):
        """X + 1 on a kept argument goes straight to a new register (held
        pimfep##pimfep_message_log next_position/3 `45 01 01 03`)."""
        got, failed = espc.compile_text("""class t has
:a(O, X, Y) :- p(X, Y);
local
p(X, Y) :- X + 1 > 9, !, Y = 0;
p(X, X);
end.""", 'user')
        self.assertFalse(failed)
        cells = [c[3] for p in got[0].preds() if p is not None and p.name == 'p' for c in p.cells if c[1] == 0x21]
        # X read in A0, the sum in a register from the arity (2) up
        self.assertEqual(cells[0] >> 8, 0x450001)
        self.assertGreaterEqual(cells[0] & 0xff, 2)


class UnsafeLoads(unittest.TestCase):
    """F6 twelfth milestone (2026-12-20), FINDING 5 of ref/psi3/README.md: the
    loads of a Y variable made by put_variable_p (espc.UNSAFE_KEPT has the
    held counts).

    Injection, OBSERVED (2026-12-20): espc.UNSAFE_KEPT False fails
    test_standins and test_receiver, and nothing in the three classes
    beside this one; the counted boot ends the same either way (only its
    word count moves), so the held compiler's cells are the evidence.
    """

    @staticmethod
    def after(ts):
        """Loads by a2 of a Y variable made by a0 with only a4 / a5 since,
        and a4 / a5 ones: counts"""
        c = collections.Counter()
        for t in ts:
            for p in t.preds():
                made = {}
                for x in sorted(p.cells) if p is not None else ():
                    if x[1] != 0x20:
                        continue
                    op, a, b = x[3] >> 24, x[3] >> 16 & 255, x[3] >> 8 & 255
                    if op in (0xe4, 0xe2, 0xe0, 0xc4, 0xc2, 0xc0, 0x5f, 0xf0, 0xf1, 0xfe):
                        made = {}
                    elif op == 0xa0:
                        made[b] = 'a0'
                    elif op == 0x44:
                        made.pop(a, None)
                    elif op == 0x22:
                        made.pop(b, None)
                    elif op in (0xa2, 0xa4, 0xa5) and b in made:
                        if made[b] == 'loaded':
                            c['%02x' % op] += 1
                        made[b] = 'loaded'
        return c

    def test_held(self):
        lib = espc.LB.Librarian()
        lib.load_held(pkgs=espc.PROGRAMS['paragraph'])
        c = self.after(lib.templates.values())
        self.assertGreater(c['a4'], 500)
        self.assertLess(c['a2'], 20)

    def test_standins(self):
        ts = []
        for f in sorted(glob.glob(os.path.join(espc.HERE, 'standin', '*.esp'))):
            with open(f, encoding='utf-8') as fh:
                ts += espc.compile_text(fh.read(), 'user')[0]
        c = self.after(ts)
        self.assertGreater(c['a4'], 100)
        self.assertEqual(c['a2'], 0)

    def test_receiver(self):
        got, failed = espc.compile_text("""class t has
:a(C) :- :new(#t, O), :b(O, X), :c(O, X);
end.""", 'user')
        self.assertFalse(failed)
        ops = [c[3] >> 16 for p in got[0].preds() if p is not None and p.name == 'a' for c in p.cells
               if c[1] == 0x20 and c[3] >> 24 in (0xa4, 0xa5)]
        # :b: O, the receiver, by a4; :c, the last call, its arguments from the
        # last register down: O, the receiver, by a4, then X by a5
        self.assertEqual([o >> 8 for o in ops], [0xa4, 0xa4, 0xa5])


class SmallVectorsAndClassConstants(unittest.TestCase):
    """F6 twelfth milestone (2026-12-19), FINDING: two more rules of the held
    compiler that our compiler did not keep and psi/kl0.py does not show.
    A vector of 0-6 elements is taken apart by GVCT0-GVCT6 (pmi 30-36),
    GVCT with its size (pmi 37) is for 7 and more: the held microcode's
    GVCT compares a size word and refuses a short vector (ref/psi3/
    README.md).  A class constant loaded into a register (pmi a9) is a
    location, followed by LOCelm (blt 25) on that register.

    Injections, OBSERVED (2026-12-19): espc.VEC_SIZED False fails test_ours
    alone of this class and TryKind; CLASS_LOC False fails
    test_class_constant_argument alone.
    """

    @staticmethod
    def small(ts):
        return [(t.id, p.name, c[3] & 0xffff) for t in ts for p in t.preds() if p is not None for c in p.cells
                if c[1] == 0x20 and c[3] >> 24 == 0x37 and c[3] & 0xffff < 7]

    def test_held(self):
        lib = espc.LB.Librarian()
        lib.load_held(pkgs=espc.PROGRAMS['paragraph'])
        self.assertEqual(self.small(lib.templates.values()), [])

    def test_ours(self):
        text = """class t has
:p(C, {a, B, C1, D}, {E, F, G, H, I, J, K}, R) :- :new(#t, R);
end."""
        got, failed = espc.compile_text(text, 'user')
        self.assertFalse(failed)
        self.assertEqual(self.small(got), [])
        ops = [(c[1], c[3] >> 24, c[3] & 0xffff) for p in got[0].preds() if p is not None and p.name == 'p'
               for c in p.cells if c[1] in (0x20, 0x21)]
        self.assertIn((0x20, 0x34, 0), ops)
        self.assertIn((0x20, 0x37, 7), ops)
        i = next(k for k, o in enumerate(ops) if o[:2] == (0x20, 0xa9))
        self.assertEqual(ops[i + 1][:2], (0x21, 0x25))

    def test_class_constant_argument(self):
        """A class constant as an argument; as a receiver (test_ours) another
        path of espc.py gives the LOCelm, so that one does not see CLASS_LOC."""
        for body in (':p(X, R) :- :foo(X, #t, R)', ':p(X) :- X == #t'):
            got, failed = espc.compile_text('class t has\n%s;\nend.' % body, 'user')
            self.assertFalse(failed)
            ops = [(c[1], c[3] >> 24, c[3] >> 16 & 255) for p in got[0].preds() if p is not None and p.name == 'p'
                   for c in p.cells if c[1] in (0x20, 0x21)]
            i = next(k for k, o in enumerate(ops) if o[:2] == (0x20, 0xa9))
            self.assertEqual(ops[i + 1], (0x21, 0x25, ops[i][2]), body)


class NestedDisjunction(unittest.TestCase):
    """`(A ; B) ; C` is two $or$s, the inner one called from the outer
    one's first clause; `A ; B ; C` and `A ; (B ; C)` are one $or$ of
    three clauses (espc.py alternatives/1: a disjunction's alternatives
    are its right spine).  MEASURED on the held code: every left-nested
    disjunction in the census sources (seven: paragraph p_menu.esp
    as_view_select_window :read/2; kappa2 stwin.esp pb_status_window
    :get_number/3 and :get_font/3, kappaMDM_parse parse_occ/3, kappaCCT
    copy_table/1, two in pb_bck_cell search_enzan_code/7) has the held
    $or$ paths and arities this rule gives (search_enzan_code's only
    where espc compiles them: the predicate is refused), and read/2's
    parenthesised right argument is one $or$ (held #1#1 has arity 3, a
    separate $or$ would share 4).  utter, psi/standin, the M10 held
    members, the printed listings and the ESP in the tests have none.

    It is behavioural because a cut is local to its $or$ (PRINTED:
    TM-388 4.6 p.111, PDF p.123, Example 2, and App. G pp.161-162: in
    Prolog the cut "cuts also" the clause's alternative, in ESP it does
    not).  kl0 gives a $or$ its own barrier since 2026-11-26 (it kept
    the caller's before, so a cut in any $or$ cut the clause).  The held
    stwin.esp get_number/3 is the case: `((equal_string(N,""),!,fail ;
    :get_number(#symbolizer,Number,N)) ; Number = abort)` answers
    `abort` on an empty line only if the cut stays in the inner $or$;
    held get_number/3.35#1 is c4 / call #1#1 / c0 / get abort, and #1#1
    holds the d5 (`!, fail`) and the send.

    Injections (2026-11-26, observed; each into the working file from a
    backup copy, restored by cp, cmp clean):
    - A, espc.py alternatives/1 returning flat(t, ';') again (the
      flattening): test_shape, test_cut_scope_on_kl0 (p at Y=0 gives
      `[]`), test_held_rows, Structure.test_counts (1,286) and
      MacroBank.test_kappa2 (12,963) fail; nothing else (110 run).
    - B, kl0.py call_local not entering a kind 0x12 predicate again (a
      $or$ keeps its caller's barrier): only test_cut_scope_on_kl0 fails
      (p at Y=0 gives `[]`); test_kl0.py passes (49 tests), so nothing
      else in either file depended on the clause-wide cut.
    """
    T = '''class t has
:p(C, Y, R) :- ((Y < 1, !, fail ; Y >= 5, R = b) ; R = c);
:q(C, Y, R) :- (Y < 1, !, fail ; Y >= 5, R = b ; R = c);
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts)
        (cls.t,) = ts
        cls.m = K.Machine(espc.library(ts))

    def test_shape(self):
        # p: $or$0 (two clauses, the first calling $or$1), $or$1 (two);
        # q: $or$2, three clauses
        t = self.t
        ors = {p.name: p for p in t.preds() if p is not None and p.kind == 0x12}
        self.assertEqual(sorted((n, p.arity) for n, p in ors.items()),
                         [('$or$0', 2), ('$or$1', 2), ('$or$2', 2)])
        choice = {n: [op for _tag, op, _a, _b in code(t, n)
                      if op in (0xe4, 0xe2, 0xe0, 0xc4, 0xc2, 0xc0)] for n in ors}
        # $or$0's first clause calls $or$1 and $or$2's second returns before
        # any cut: c4 chains (TryKind); $or$1's first is `Y < 1, !, fail`
        self.assertEqual(choice, {'$or$0': [0xc4, 0xc0], '$or$1': [0xe4, 0xe0],
                                  '$or$2': [0xc4, 0xc2, 0xc0]})
        self.assertEqual(sorted(v for v in espc.canonical(t).values() if '#' in v),
                         ['p/3.25#1', 'p/3.25#1#1', 'q/3.25#1'])

    def test_cut_scope_on_kl0(self):
        # Y=0: p's cut fails only the inner $or$, so R = c is still tried;
        # q's cut is in the one $or$ and commits past R = c.  Y=3 and Y=7
        # are controls (every rule agrees)
        got = {sel: [K.call_class_method(self.m, 'user##t', sel, [y, K.Var()]) for y in (0, 3, 7)]
               for sel in ('p', 'q')}
        self.assertEqual(repr(got['p']), '[[[0, c]], [[3, c]], [[7, b], [7, c]]]')
        self.assertEqual(repr(got['q']), '[[], [[3, c]], [[7, b], [7, c]]]')

    def test_held_rows(self):
        lib, r = kappa2()
        cid = 'kappa##pb_status_window'
        rows = {x[1]: x[2] for x in r['rows'] if x[0] == cid and '#' in x[1]}
        self.assertEqual(rows, {'get_number/3.35#1 12': 'moves and environment',
                                # ('registers' until ShallowArguments, 2026-12-20)
                                'get_number/3.35#1#1 12': 'exact',
                                'get_font/3.35#1 12': 'moves and environment',
                                'get_font/3.35#1#1 12': 'other'})
        ht, t = lib.templates[cid], r['templates'][cid]
        ch, cn = espc.canonical(ht), espc.canonical(t)
        hs = {ch[p.offset]: p for p in ht.preds() if p is not None}
        cs = {cn[p.offset]: p for p in t.preds() if p is not None}
        for k in ('get_number/3.35#1', 'get_number/3.35#1#1', 'get_font/3.35#1'):
            self.assertEqual(hs[k].arity, cs[k].arity, k)
            self.assertEqual(espc.semantic(espc.normal(t, cs[k], espc._pool_ours, cn)),
                             espc.semantic(espc.normal(ht, hs[k], espc._pool_held, ch)), k)
        # the outer $or$ calls the inner one, then `Number = abort`
        self.assertEqual(espc.semantic(espc.normal(t, cs['get_number/3.35#1'], espc._pool_ours, cn)),
                         [('call', 'get_number/3.35#1#1'), ('const', 'abort')])
        # paragraph read/2: the three X-range $or$s, one level deeper, compared
        got = {x[1]: x[2] for x in check()['rows'] if x[0] == 'paragraph##as_view_select_window'}
        for k in ('read/2.35#1#1#1#1#1 12', 'read/2.35#1#1#1#1#2 12', 'read/2.35#1#1#1#1#3 12'):
            self.assertEqual(got[k], 'other', k)


class IfThenElse(unittest.TestCase):
    """`C -> T ; E` is a $or$ whose clause is `C, !, T` (espc.py if_then);
    a chain `C1 -> T1 ; C2 -> T2 ; E` is one $or$ of three clauses; a last
    alternative `C -> T` with no else has an implicit `; true`; and
    relative_cut_and_fail(1) is pmi db (kl0_opcodes.tsv).

    Sources.  TM-388 prints `->` only as an operator (App. B p.142, PDF
    p.154: xfy 1040, below `;`); §5.2 pp.119-120 (PDF pp.131-132) says
    ESP has no IF THEN ELSE and writes it `Q :- P, !, S1 ; Q :- S2`.  The
    rest is the held code (kappa2):
    - IXMRSRHV.ESP `(Status = found -> Set_position = @rsr_mini_set_posi ;
      true)` is held point_forward_or_backward_RSR/8.11#1, e4 / get found /
      d0 / put 2047 / f0 / e0 / f0; ours is cell for cell the same (exact).
    - KP_BFMMM.ESP delete_buffer_object_1/5's three-way chain is one held
      $or$ (c4 .. d0 .. c2 .. d0 .. c0) of arity 4.
    - No else: IXMDELRSR.ESP flag_maintenance_HV/8 `(Info == empty -> true
      ; Info == first_set -> true ; Info == last_set -> true)` is held
      #1: three `f2` tests, each else to the next, the last else to a
      final `f0`: when no test holds the $or$ succeeds.  The same in
      IXMISRHV.ESP search_set_root_to_leaf2/8 (`f4 .. 01`, the else on
      `f1`) and PCPCLDAP.ESP make_new_info_list/5 (#1's else on `f0`).
      Not Prolog's `(C -> T)`, which fails.
    - The held compiler inlines a `->` into its caller when the
      disjunction is the clause's last goal and C is one test with a
      test-and-branch form (espc.py peels_into_caller; MEASURED: of the
      48 such disjunctions that are the only one of their caller, 41 are
      inlined by the count; apart from two with a two-test C, never one
      that is not last or whose C is not such a test).
      espc keeps the $or$ (the same answers); `check` does not pair that
      caller's $or$s ('under an inlined ->'), which it mispaired before.
    - relative_cut_and_fail(1): all three held uses (pb/hash.esp:168 and
      :344, KP_MDMART.ESP:58) are `a7 00 00 01, db 00 00 00` and the
      proceed; TM-388 4.6 p.112 (PDF p.124) prints its meaning.

    Injections (2026-11-26, observed; each into the working file from a
    backup copy, restored by cp, cmp clean): see the end of this class.
    """
    T = '''class t has
:p(C, X, R) :- (X < 1 -> R = a ; X < 5 -> R = b ; R = c);
:g(C, R) :- (gen(X), X > 1 -> R = X ; R = none);
:n(C, X, R) :- (X == a -> R = 1 ; X == b -> R = 2);
:h(C, X, R) :- hh(X, R);
:k(C, X, R) :- kk(X, R);
:hg(C, X, R) :- hgg(X, R);
:hi(C, X, R) :- hii(X, R);
local
gen(1); gen(2); gen(3);
hh(X, R) :- (X == 0, !, relative_cut_and_fail(1) ; R = one);
hh(_, two);
kk(X, R) :- (X == 0, !, fail ; R = one);
kk(_, two);
hgg(X, R) :- gen(_), (X == 0, !, relative_cut_and_fail(1) ; R = one);
hgg(_, two);
hii(X, R) :- (X == 0, gen(_), relative_cut_and_fail(1) ; R = one);
hii(_, two);
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
        (cls.t,) = ts
        cls.m = K.Machine(espc.library(ts))

    def run_(self, sel, *args):
        return K.call_class_method(self.m, 'user##t', sel, list(args) + [K.Var()])

    def or_of(self, path):
        (name,) = [n for n, p in self.t.or_path.items() if p == path]
        return name

    def test_shape(self):
        ops = lambda path: [op for _t, op, _a, _b in code(self.t, self.or_of(path))]
        # p: one $or$, three clauses; the two `->` clauses cut after the test
        p = ops('p/3.25#1')
        self.assertEqual([o for o in p if o in (0xe4, 0xe2, 0xe0, 0xd0)],
                         [0xe4, 0xd0, 0xe2, 0xd0, 0xe0])
        # n: the two `->` clauses and the implicit `true`, a lone proceed
        n = ops('n/3.25#1')
        self.assertEqual([o for o in n if o in (0xe4, 0xe2, 0xe0, 0xd0)],
                         [0xe4, 0xd0, 0xe2, 0xd0, 0xe0])
        self.assertEqual(n[-2:], [0xe0, 0xf0])
        # relative_cut_and_fail(1): the held search_and_get/5.11#1 tail
        h = code(self.t, self.or_of('hh/2.11#1'))
        i = [x[1] for x in h].index(0xdb)
        self.assertEqual(h[i - 1:i + 2], [(0x20, 0xa7, 0, 0), (0x20, 0xdb, 0, 0), (0x20, 0xf0, 0, 0)])
        # a bare `->` (no `;`) has no witness and still refuses
        ts, _f = espc.compile_text('class u has\n:r(C,X,R) :- (X == 1 -> R = 2);\nend.', 'user')
        self.assertEqual([(r[0][:2], r[1]) for r in ts[0].refusals], [(('r', 3), 'if-then-else ->')])

    def test_on_kl0(self):
        self.assertEqual(repr([self.run_('p', x) for x in (0, 3, 7)]),
                         '[[[0, a]], [[3, b]], [[7, c]]]')
        # the cut takes gen/1's other answers and the else with it
        self.assertEqual(repr(self.run_('g')), '[[2]]')
        got = [self.run_('n', K.Atom(a) if hasattr(K, 'Atom') else a) for a in ('a', 'b', 'c')]
        self.assertEqual(repr(got[:2]), '[[[a, 1]], [[b, 2]]]')
        # no test holds: n succeeds once, R unbound
        self.assertEqual(len(got[2]), 1)
        self.assertIsInstance(K.deref(got[2][0][1]), K.Var)

    def test_relative_cut_and_fail_on_kl0(self):
        # hh's $or$ cuts back to hh's caller level: hh's second clause goes
        # too, so h(0) fails; kk's `!, fail` cuts only its $or$ (TM-388
        # p.111), so k(0) still answers `two`.  X=1 is the control
        self.assertEqual(repr([self.run_('h', x) for x in (0, 1)]),
                         '[[], [[1, one], [1, two]]]')
        self.assertEqual(repr([self.run_('k', x) for x in (0, 1)]),
                         '[[[0, two]], [[1, one], [1, two]]]')
        # The level is the $or$'s caller's even after a call returned
        # before the $or$ (hgg: gen/1 leaves choice points) or inside the
        # clause before db (hii; held add_record/5.35#2#1#1 @533-536 sends
        # set_status/6 before its db): both fail at X=0
        self.assertEqual(repr([self.run_('hg', x) for x in (0, 1)]),
                         '[[], [[1, one], [1, one], [1, one], [1, two]]]')
        self.assertEqual(repr([self.run_('hi', x) for x in (0, 1)]),
                         '[[], [[1, one], [1, two]]]')

    def test_held_rows(self):
        lib, r = kappa2()
        rows = {(x[0], x[1]): x[2] for x in r['rows']}
        self.assertEqual(rows[('kappa##kappaIXM_RSR_heap', 'point_forward_or_backward_RSR/8.11#1 12')],
                         'exact')
        cid, k = 'kappa##kappaBFM_MDB_manager', 'delete_buffer_object_1/5.11#1'
        ht, t = lib.templates[cid], r['templates'][cid]
        ch, cn = espc.canonical(ht), espc.canonical(t)
        hp = [p for p in ht.preds() if p is not None and ch[p.offset] == k][0]
        cp = [p for p in t.preds() if p is not None and cn[p.offset] == k][0]
        self.assertEqual((hp.arity, cp.arity), (4, 4))
        cut_sends = lambda t_, p_, c_, pool: [x for x in espc.semantic(espc.normal(t_, p_, pool, c_))
                                              if x[0] in ('cut', 'send')][:6]
        self.assertEqual(cut_sends(t, cp, cn, espc._pool_ours), cut_sends(ht, hp, ch, espc._pool_held))
        # a caller whose `->` the held compiler inlined: its $or$s not paired
        for n in ('search_set2/11.11#1 12', 'search_set2/11.11#3 12', 'search_set/11.11#1 12'):
            self.assertEqual(rows[('kappa##kappaIXM_RSR_heap', n)], 'under an inlined ->', n)
        # a lifted head expression's variables are shared with a $or$:
        # REPDB.ESP count_element/5 (`No1 + No2` in the head) is held
        # #1 of arity 3; ours was 2 (No1 left out)
        cid = 'kappa##with_kappaREP_database'
        t = r['templates'][cid]
        (cp,) = [p for p in t.preds() if p is not None and espc.canonical(t)[p.offset] == 'count_element/5.11#1']
        self.assertEqual(cp.arity, 3)

    # Injections, observed (2026-11-26):
    # (each in a private copy of pim/psi; whole test_espc.py (114 tests)
    # and test_kl0.py (49) run each time, test_kl0 OK in all five)
    # - A, if_then returning `C, T` (no cut): test_held_rows ('other' !=
    #   'exact'), test_on_kl0 (p answers every later branch too),
    #   test_shape (no d0) and MacroBank.test_kappa2 (exact 1521 != 1530)
    #   FAIL, nothing else.
    # - B, the implicit `; true` dropped: test_on_kl0 (n(c) 0 answers)
    #   and test_shape FAIL, nothing else.
    # - C, kl0 op_relative_cut_and_fail cutting to self.b0 (the $or$'s
    #   own barrier, a plain `!, fail`): test_relative_cut_and_fail_on_kl0
    #   FAIL (h(0) answers [0, two]), nothing else.  Re-run after the hg/hi
    #   cases were added, with the h assertion deleted from the copy:
    #   the hg assertion FAILs (hg(0) answers [0, two]).
    # - D, peels_into_caller always False: test_held_rows ('moves and
    #   environment' != 'under an inlined ->') and MacroBank.test_kappa2
    #   (compared 13167 != 13133) FAIL, nothing else.
    # - E, add_clause's head_vars from the lifted values only:
    #   test_held_rows (count_element arity 2 != 3) and
    #   MacroBank.test_kappa2 (13131 != 13133) FAIL, nothing else.


class Behaviour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = espc.behave()

    def test_compiled_answers(self):
        c, h = self.r['calls']
        for k in c:
            self.assertNotIn('REFUSED', c[k], k)
            self.assertNotIn('STEP', c[k], k)
        A = 'inc_predicate_num', 'dec_predicate_num'
        sw = c['predicate_num_switch_icon create/3 + get_code/4']
        for y0, want in ((210, A[0]), (228, A[0]), (229, A[1]), (240, A[1])):
            self.assertIn('%d: [[105, %d, %s]]' % (y0, y0, want), sw)
        self.assertEqual(c['list_index_buffer battery'],
                         "[1, [[3]], [[[c,a,b]]], [[[{c,kc},{a,ka},{b,kb}]]], [[kb, b]], "
                         "[[kb, b, 3]], [[kc]], 1, [], [[2]], [[[c,b]]], [[1, 5, [{b,kb}]]], "
                         "[[5, 5, []]], [[kb, 2]]]")
        self.assertEqual(c['scroll_bottom_icon code/4'],
                         # the nature's bottom_predicate is dropped by the
                         # cut of its own clause (kl0.METHOD_CUT, 2026-12-27)
                         '[[[0, 0, scroll_bottom]], '
                         '[[0, 0, bottom_predicate]], [[0, 0, scroll_bottom]], []]')
        for k in c:
            if k != 'paragraph_version get_version/1':
                self.assertEqual(c[k], h[k], k)

    def test_version_skew(self):
        c, h = self.r['calls']
        self.assertEqual(c['paragraph_version get_version/1'], "[[string#'3200']]")
        self.assertEqual(h['paragraph_version get_version/1'], "[[string#'3500']]")

    def test_census(self):
        # step 3c (X+Y compiled): 88 / 87 / 46 / 6 before.  The new
        # `refused held only` is graph_status_element set/2: the held
        # code stops at pmi 36 (a 6-element vector, no row), the compiled
        # code succeeds.  Step 3d (`{}`, four-element vectors,
        # set_subvector): 92 / 86 / 42 / 7 before; array_index_buffer's and
        # wshell_buffer's put_contents_with_key/2 now compile and succeed
        # on both sides.  Step 3e's pmi ca (kl0): 94 / 86 / 40 / 7 before;
        # array_index_buffer's and wshell_buffer's set_all_at/2 and
        # reset_all_at/2 now run the held code too, and agree.  Step 3n
        # (pmi 36 rowed): graph_status_element create/3, get/2 and set/2
        # run the held code too and agree: 'refused held only' 3 -> 0.
        # MENDELS's next gaps (2026-11-30): kl0 builds a float pool
        # constant, so wshell_buffer create/2 runs on both sides and
        # agrees: 'both refused' 86 -> 85, 'same outcome' 101 -> 102.
        # The doit step (2026-12-02: espc's new_stack_vector/2 and slots
        # named by a variable): 'refused compiled only' 40 -> 36, 'same
        # outcome' 102 -> 106 (four rows now compile and agree).
        # txtstrct (2026-12-08): double_bytes# (program-e.tex:926-947)
        # compiles the profiler image classes' slot constants and
        # time_graph_window's paints: 'refused compiled only' 36 -> 1,
        # 'same outcome' 106 -> 141 (35 rows now run and agree)
        # Utter's less_than with an unbound operand (2026-12-09, the rows
        # of test_kl0 test_census): up_down_icon code/4 runs on both sides
        # and agrees ('both refused' 85 -> 84, 'same outcome' 141 -> 142);
        # list_index_buffer get_partial_contents/4: the held code stops
        # later (second/2 on a slot constant), the compiled code no longer
        # refuses ('both refused' 84 -> 83, 'refused held only' 0 -> 1)
        # F6 fifth milestone (kl0.py's illegal_input trap): the 18 rows of
        # test_kl0 test_census (paragraph icons' get_code/4 and draw/6)
        # trap on both sides ('both refused' 83 -> 65, 'same outcome' 142
        # -> 160; espc.behave records an exception as kl0.census_row does)
        # F6 seventh milestone (kl0.py's blt f4 / f5 compare as blt 66 / 67):
        # the one 'refused held only' row now agrees ('same outcome' 160 ->
        # 161; the held code ran past an f4 / f5 the compiled code does not
        # use)
        # F6-47 (2026-12-20): one more row traps on both sides (a store of
        # the census's unbound argument) before its refusal
        self.assertEqual(dict(self.r['census']), {'same outcome': 162, 'both refused': 64,
                                                  'refused compiled only': 1})


class CensusAliases(unittest.TestCase):
    """The census built-ins of 2026-12-31 that are kl0 rows under another
    name (espc.BUILTINS): number_to_single_floating_point/2 = blt 6c and
    number_to_integer/2 = blt 6d (HELD-SOURCE, cil src/cil_kl0.esp:68-69,
    "converted by esp compiler" from integer_to_floating_point and
    floating_point_to_integer), set_pcb/3 = blt 94 (INFERENCE, the
    mnemonic table's 194 stPCB beside pcb/3's 190 PCB).  Compiled, then run
    on kl0.

    Injections, OBSERVED 2026-12-31 (tools/injections/census_builtins.json):
    - alias_ntoint_as_ntosfl (number_to_integer/2 -> 6c): test_opcodes and
      test_on_kl0 fail;
    - alias_set_pcb_reads (set_pcb/3 -> 90 with an out operand):
      test_opcodes and test_on_kl0 fail."""
    T = '''class t has
:ni(C, X, Y) :- number_to_integer(X, Y);
:nf(C, X, Y) :- number_to_single_floating_point(X, Y);
:sp(C, N, I, V, R) :- set_pcb(N, I, V), pcb(N, I, R);
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
        (cls.t,) = ts
        cls.m = K.Machine(espc.library(ts))

    def test_opcodes(self):
        blt = lambda name: [op for t, op, _a, _b in code(self.t, name) if t == 0x21]
        self.assertEqual(blt('ni'), [0x6d])
        self.assertEqual(blt('nf'), [0x6c])
        self.assertEqual(blt('sp'), [0x94, 0x90])

    def test_on_kl0(self):
        run = lambda sel, *a: K.call_class_method(self.m, 'user##t', sel, list(a) + [K.Var()])
        self.assertEqual(repr(run('ni', K.Flt.of(3.75))), '[[3.75, 3]]')
        self.assertEqual(repr(run('ni', 7)), '[[7, 7]]')
        self.assertEqual(repr(run('nf', 2)), repr([[2, K.Flt.of_int(2)]]))
        self.assertEqual(repr(run('sp', 1, 5, 42)), '[[1, 5, 42, 42]]')


class KeyCodes(unittest.TestCase):
    """The key constant macros against TM-388 (ESP Guide, 1987) App. E
    "KEYBOARD CODE ENTRY TABLE", PDF pp.160-162 (folios 148-150), the
    values as printed (hex), read on the page images 2026-12-30 (owner
    decision 2026-12-30: adopt the table whole).  Through compiled ESP, so
    the macro expansion is what is checked.

    Injections, OBSERVED 2026-12-30 (tools/injections/keys.json,
    tools/inject_run.py; each caught, nothing else failed; the first four
    also fail test_euod.py HeldKeyTable test_jacmcm):
      keys_enter_ours    key#enter back to 16#8007        -> test_named_keys
      keys_pf_base_ours  PF_BASE back to 16#8100          -> test_pf_keys
      keys_meta_add      meta# as 16#8300 + the code      -> test_modified
      keys_ctlmeta_bit   control_meta# without the 80 bit -> test_modified
      keys_space_refused meta#" " refused (0x20 < o)      -> test_modified
      se_meta_range_ours standard_editor's meta range back to 16#8300..
                         -> test_pmacs.py test_execute_command_forms
    (keys_pf_base_ours plants 0x08100, a length unlike keys_enter_ours's:
    with the same size in the same second a stale espc .pyc reported
    test_named_keys for it once.)
    """
    SRC = """class t has
:named(C, L) :- L = [key#bell, key#bs, key#tab, key#lf, key#cr, key#esc, key#del, key#help,
                     key#abort, key#up, key#down, key#left, key#right, key#enter];
:pf(C, L) :- L = [pf#0, pf#8, pf#9, pf#10, pf#15, pf#18];
:modified(C, L) :- L = [meta#"a", meta#"A", meta#"0", meta#"<", meta#"~", meta#del, meta#bs, meta#" ",
                        control#"a", control#"@", control#"_",
                        control_meta#"a", control_meta#"Z", control_meta#"[",
                        keypad#"0", keypad#"9", keypad#",", keypad#"-", keypad#"."];
:mouse(C, L) :- L = [mouse#l, mouse#rr];
end."""

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.SRC, 'user')
        assert failed == {}, failed
        cls.m = K.Machine(espc.library(ts))

    def got(self, sel):
        return repr(K.call_class_method(self.m, 'user##t', sel, [K.Var()]))

    def test_named_keys(self):
        # p.162: bell 7, bs 8, tab 9, lf A, cr D, esc 1B, del 7F, help 88,
        # abort 89, up 8F, down 90, left 91, right 92, enter FF
        want = [0x07, 0x08, 0x09, 0x0A, 0x0D, 0x1B, 0x7F, 0x88, 0x89, 0x8F, 0x90, 0x91, 0x92, 0xFF]
        self.assertEqual(self.got('named'), repr([[want]]).replace(' ', ''))

    def test_pf_keys(self):
        # p.162: pf#N = 80 + N; so pf#8 = help, pf#9 = abort, pf#15 = up,
        # pf#18 = right (the table's aliases)
        self.assertEqual(self.got('pf'), repr([[[0x80, 0x88, 0x89, 0x8A, 0x8F, 0x92]]]).replace(' ', ''))

    def test_modified(self):
        # pp.160-162: meta = ASCII | 80 (a E1, A C1, 0 B0, < BC, ~ FE; the
        # named keys' meta column: del FF, bs 88); control = ASCII & 1F
        # (a 1, @ 0, _ 1F); control-meta = control | 80 (a 81, Z 9A, [ 9B);
        # keypad "0" B0, "9" B9, "," AC, "-" AD, "." AE
        # meta#" " (EUODHILOS def.esp:1390; the space not printed) A0 by
        # the same rule, INFERENCE
        want = [0xE1, 0xC1, 0xB0, 0xBC, 0xFE, 0xFF, 0x88, 0xA0, 0x01, 0x00, 0x1F, 0x81, 0x9A, 0x9B,
                0xB0, 0xB9, 0xAC, 0xAD, 0xAE]
        self.assertEqual(self.got('modified'), repr([[want]]).replace(' ', ''))

    def test_mouse(self):
        # p.162: mouse#l -> 'mouse#l' (an atom), as the held .ptf symbols
        self.assertIn('mouse#l', self.got('mouse'))
        self.assertIn('mouse#rr', self.got('mouse'))


class MacroBank(unittest.TestCase):
    """`with_macro` (TM-388 §3.7.3 pp.72-75): a bank's plain clause-level
    rules expand head arguments and body terms top-down; a bank inherits
    its natures' rules, its own first; an unmodelled rule form refuses
    the predicate that meets it."""
    T = '''add_operator(@,fx,100).
macro_bank mb0 has
@k0 => 7;
@k1 => 8;
end.
macro_bank mb has
nature mb0;
@k => 5;
@k0 => 99;
pair(X) => {X, @k};
cond(X) => X :- true;
end.
class t with_macro mb has
:a(C, X) :- X = @k;
:b(C, Y) :- Y = pair(2);
:c(C, Z) :- Z = @k0;
:d(C, Z) :- Z = cond(1);
:e(C, @k1);
end.'''

    def test_expansion(self):
        ts, failed = espc.compile_text(self.T, 'user')
        self.assertEqual(failed, {})
        (t,) = ts
        # `cond(X) => X :- true` was refused ('macro rule') until the
        # rule body was run at expansion (GOG, 2026-12-10, TM-388 p.73-74)
        self.assertEqual([(r[0][0], r[1]) for r in t.refusals], [])
        m = K.Machine(espc.library(ts))
        got = {sel: K.call_class_method(m, 'user##t', sel, [K.Var()])
               for sel in ('a', 'b', 'c', 'd', 'e')}
        self.assertEqual(repr(got), "{'a': [[5]], 'b': [[{2,5}]], 'c': [[99]], 'd': [[1]], "
                         "'e': [[8]]}")

    def test_kappa2(self):
        # espc.py check kappa2, 2026-11-24.  Before with_macro: 335 of 739
        # classes compiled (404 refused whole), 3,387 predicates compared,
        # 501 exact.  After: all 739 compile; 9,971 compared, 1,323 exact.
        # Of the exact ones, 822 are in the 406 classes with a bank, and
        # 109 of those have source clauses that a bank rule changed: the
        # expansion meets the held cells (structural witness).
        _lib, r = kappa2()
        c = r['counts']
        self.assertEqual((c['classes compiled'], c['class refused']), (739, 0))
        # with the string built-ins (step 3b): 10,641 compared, 1,361 exact
        # with the step 3c rows: 12,479 compared, 1,485 exact
        # with the step 3d rows: 12,816 compared, 1,513 exact (none lost)
        # with X*Y on two registers (blt 42, 2026-11-25): 12,871 compared,
        # 1,514 exact (with_kappaMDU_table_with_pp tab/3 newly exact; no
        # compared predicate changes its class)
        # with window M10's key macros (mouse#B, key#N, control#"c", pf#N;
        # row by row against them disabled, 2026-11-26): 12,963 compared,
        # 1,518 exact: kappaFMP_editor2 command/3, kappaFMP_kappa_file_
        # manipulator describe/3 and kappaLUU_load get_new_table_name/4
        # refused -> exact, kappaFMP_dump dumpLine/6.11#1 other -> exact;
        # none lost; 10 compared rows other -> moves and environment and
        # one other -> clause order, closer to the held cells
        # with `(A ; B) ; C` kept as two $or$s (2026-11-26,
        # NestedDisjunction; row by row against the flattening): 12,967
        # compared, 1,518 exact.  Six left-nested disjunctions: their new
        # inner $or$s are compared (get_number/3.35#1#1 registers,
        # get_font/3.35#1#1 other, parse_occ/3.35#1#1 other,
        # copy_table/1.11#2#1#1 clause order) and outer ones move closer
        # (get_number and get_font #1 other -> moves and environment,
        # copy_table/1.11#2#1 other -> clause order).  In pb_bck_cell's
        # refused search_enzan_code/7, #5#3#2#2#1#1 and #5#5#2#2#1#1 and
        # their #1s now pair at the held arity 6 (moves and environment,
        # 'other' or not compared before), while the held arity-9
        # #...#2#2#1s, paired with our flattened arity-6 $or$s before, are
        # now ours apart and refused (they call the refused
        # check_value_attribute/3), so they count as `$or$ of a refused
        # predicate`
        # with `->` compiled (2026-11-26, IfThenElse; row by row against
        # the commit before): 13,133 compared, 1,530 exact.  189 predicates
        # refused before compile (refused 5,021 -> 4,832; 'if-then-else
        # ->' 129 -> 0).  12 new exact rows: delete_MDBbuffer/5, check_occ/2
        # and get_child_info/5 (refused before) and nine $or$s compared as
        # 'other' before, e.g. point_forward_or_backward_RSR/8.11#1 (a
        # predicate refused at its `->` kept the $or$ clauses compiled
        # before the refusal, and they were compared).  116 rows are
        # 'under an inlined ->' (espc.py peels_into_caller): 41 compiled
        # only, 22 other and 4 more compared (mispaired) before.  A lifted
        # head expression's variables now count as the clause's (espc.py
        # add_clause): get_used_lpn/5 refused ('unbound input') -> moves
        # and environment, count_element/5.11#1 at the held arity 3.
        # MENDELS (2026-11-27; row by row against 83a23c04's espc.py):
        # 14,406 compared, 1,777 exact.  A component is named `Class$name`
        # (KNOWN-PLAINTEXT qxt##name_table new_expr/2 @4e): 129 rows
        # 'other' -> exact, 244 'other' -> moves and environment.  The
        # built-ins atom/1 (193 refusals before), heap_vector/2 (131),
        # melt/2 (149), freeze/2 (69), object/3 (38), not_equal_string/2
        # (7) and repeat/0 (74): 318 refused -> moves and environment, 87
        # -> exact, 149 -> other, 90 -> indexing and other, 44 -> clause
        # order; 17 + 7 + 3 + 2 'held uses an unwitnessed opcode' rows are
        # compared now (blt 3e/3f are rows of kl0_opcodes.tsv).  23 $or$
        # rows compared as 'other' before become '$or$ of a refused
        # predicate': their predicate gets further and stops at a refused
        # construct (vector_tail/3, new_stack_vector/2, ...).  No exact
        # row lost.  One new row: check_search_index_value/11.11#3, under
        # an inlined ->
        # MENDELS's temporary_menu step (2026-11-27; row by row against
        # ad5d7eae): 14,406 -> 15,113 compared, 1,777 -> 1,782 exact (5
        # refused -> exact); no exact row lost.  551 refused rows and 158
        # $or$s get further: 101 of them now stop at 'held uses an
        # unwitnessed opcode' (float comparisons and the rest, still not
        # rows), and one such row is compared (other); one 'other' ->
        # clause order; two new rows under an
        # inlined ->
        # MENDELS's window mixins (2026-11-27; row by row against
        # 14bfb013): number/1 (blt 13) is a row: kappaFMP_editor and
        # kappaFMP_editor2 get_number/3 compile (refused -> moves and
        # environment): 15,115 compared, 1,782 exact; no other row changes
        # equal/2 as `==` (2026-11-28; row by row against 300a0768): 15,132
        # compared, 1,783 exact.  'built-in equal/2' refusals 13 -> 0; 11
        # refused rows compile (kappaMDM_parse check_daisuu_operator/1 ->
        # exact, 10 -> moves and environment) and 6 $or$s of a refused
        # predicate are compared (4 other, 1 moves and environment, 1
        # held uses an unwitnessed opcode); they now stop at list/1 (+1)
        # and =\= (+1).  No exact row lost; paragraph and utter unchanged
        # not/1 as `(G, !, fail ; true)`, increment/2 as `Y = X + 1` and
        # atomic/1 as blt 14 (the create step drives, 2026-11-28; row by
        # row against the equal/2 commit): 15,181 compared, 1,785 exact
        # (kappaFLM_file illegal_check/2, FILE.ESP `not(integer(Page)),!`,
        # and pb_pool_object get_all_sheet_name/2 refused -> exact);
        # 'not/1' refusals 11 -> 0, 'built-in increment/2' 6 -> 0,
        # 'built-in atomic/1' 4 -> 0; 31 refused rows and 18 $or$s of a
        # refused predicate now compared (2 exact, 16 moves and
        # environment, 5 indexing and other, 3 unwitnessed, 2 clause
        # order, 3 other; the $or$s 15 other, 1 each moves, registers,
        # unwitnessed); 17 more source disjunctions; no exact row lost.
        # paragraph 1,717 -> 1,722 compared, 281 exact; utter 649 -> 685
        # compared, 133 -> 139 exact (qxt##objterm's six).  A slot read
        # inside a structure (espc hoist_slots, 2026-11-30; row by row
        # against the hoist off): 15,181 -> 15,210 compared, 1,785 ->
        # 1,787 exact (kappa##pb_manager create_all_window/1 and
        # kappa##kappaBCM_read_object get_access_type/2 refused -> exact;
        # 21 other refused rows and 6 $or$s now compared); no exact row lost.
        # MENDELS's next gaps (2026-11-30; row by row, each change alone
        # against the one before): divide_with_remainder/4 as blt 44
        # (100 refusals -> 0): 15,210 -> 15,399 compared, 1,787 -> 1,795
        # exact (get_line_column/8, get_hash_value/3, set_volume_size/2,
        # access_mdu_to_mdm/6 and the BCK/LUU read_file/3, write_file/3);
        # a float in a head a pool constant: 15,402 compared, no exact
        # change; `==` on a never-bound variable put as a new variable
        # ('unbound input' 50 -> 41, ten slips such as KP_UPTSTR.ESP:95):
        # 15,443 compared, 1,797 exact (search_ch/5, search_ch/6, whose
        # search_ch_loop/6 compiles now), 2 more rows under an inlined ->.
        # No exact row lost; utter 685 -> 718 compared, 139 -> 144 exact
        # (the floats: tour##tt_* five)
        # MENDELS's expand_mdl step (2026-11-30; row by row, each change
        # alone against the one before): the back-quote as TM-388 p.71
        # (`(T) suppresses T's top-level macro, ``(T) all of them):
        # 15,443 compared, 1,797 exact; 25 rows closer to the held cells
        # (pb_make_search_condition and_loop/4's $or$s 9 other ->
        # registers, 5 other -> moves and environment; the
        # kappaSDT/kappaSDT_process search_*_table/7 $or$s with
        # ``(... = ...) 3 other -> moves and environment, 3 other ->
        # clause order; kappa_update_tool goal/5 and four
        # pb_kappa_command_manager rows other -> moves and environment).
        # `-X` on a non-constant as blt 47 (TM-388 p.69; 'arithmetic -X'
        # refusals 7 -> 0): 15,452 compared, 1,797 exact (cut_extent/4,
        # delete_table/3 refused -> other; search_before/9 -> indexing
        # and other, its four $or$s compared, other; page_up/5 and its
        # $or$ -> moves and environment); move_string_elements/4
        # refusals 20 -> 22 (predicates that get further).  No exact row
        # lost; paragraph and utter unchanged.  The back-quote in a
        # with_macro class (MacroBank.expand: ``(T) left alone, `(T)
        # expanded below its functor, p.71; before, every such predicate
        # was refused, 'macro rule' 40 -> 0): 15,555 compared, 1,798 exact
        # (kp_kappa_pool make_condition_from_key/2, KP_POOLDSK.ESP:284-285
        # `Condition = ``(key = Key_string)`, refused -> exact: the held
        # cells build the structure {=, key, Key_string}, KNOWN-PLAINTEXT
        # for ``); 33 refused rows and 70 $or$s of a refused predicate now
        # compared; no exact row lost.  `=\\=` as blt 65 (MENDELS's phase
        # drives, 2026-12-01; row by row against the mapping removed):
        # 15,926 compared, 1,800 exact (kappaDBI_int_window item_input/2
        # refused -> exact, pb_controller command/5.11#18#1 -> exact); six
        # $or$s compared before are now '$or$ of a refused predicate'
        # (their callee chains now reach a deeper refusal, e.g. 'head
        # term'), 4 in kappa2; no exact row lost; utter 718 -> 731
        # compared, 144 -> 146 exact (qxt##objterm create/3, create/4).
        # frozen/2 as blt 04 (MENDELS's census-30 gaps, 2026-12-01; row by
        # row against the mapping removed): 15,932 compared, 1,801 exact
        # (pb_controller command/5.11#61, held $or$122/2 @4491, refused ->
        # exact; #62-#65 and #64#1, #65#1, '$or$ of a refused predicate'
        # before, now compared, not exact); no exact row lost.  A negative
        # float constant and a negative arithmetic operand (MENDELS's
        # edit-the-expanded-object step, 2026-12-01; espc num_term,
        # Body.arith): 15,935 compared, 1,801 exact (3 refused before, now
        # compared, not exact; only constructs refused before compile
        # differently, so no exact row can be lost).  new_stack_vector/2
        # (blt 1a) and slots named by a variable (the doit step,
        # 2026-12-02; row by row against 3857f846's espc.py): 16,124
        # compared, 1,809 exact (8 refused -> exact: pb_siki_make_cond
        # siki_make_cond/5, row 1a's witness's class, kappaBCK_timer and
        # kappaLUU_timer initialize/1, pb_controller and
        # pb_kappa_command_manager make_create_condition/5, pb_controller
        # make_element/3, kappa_pool make_schema/2,
        # kappaHLC_ext_selection chang_unique/3); no exact row lost; utter
        # 731 -> 748 compared, 146 -> 150 exact, none lost.  list/1 (blt
        # 0c), floating_point/1 (blt 02) and area_top_pointer/3 (the
        # Librarian step, 2026-12-02; row by row against the three
        # removed): 16,676 compared, 1,834 exact (20 refused -> exact and 5
        # more under $or$s, e.g. kappaHLC_join_hash get_key_value/2, row
        # 02's witness); no exact row lost.  T5 (2026-12-03; row by row
        # against bd2704f8): set_substring/4, the register form of
        # arithmetic over 255 and the `X = Y` unify fix: 17,537 compared,
        # 1,876 exact (41 refused -> exact, 1 under a $or$ -> exact); no
        # exact row lost
        # 02's witness); no exact row lost.  structure/1 (blt 15,
        # kl1graph K2, 2026-12-03): 16,677 compared (+1, a predicate
        # refused before on structure/1, now compiled, not exact), 1,834
        # exact; no exact row lost.  Merged (master f426ac3e, recomputed on
        # the combined tree): 17,538 compared (T5's 17,537 + K2's one),
        # 1,876 exact.  CHAL (2026-12-08; row by row against aae9fed4's
        # espc.py and esplex.py, the rules in Structure.test_counts):
        # 17,825 compared, 1,879 exact (refused -> exact:
        # kappaPCM_data_search make_occ_info/3, kappa_loader
        # load_classes/1, pb_sheet_object d_simple/5); refused rows 1,994 ->
        # 1,795 and $or$s of refused predicates 1,036 -> 946, now compared
        # or under an inlined -> (138 -> 142); 21,216 -> 21,218 rows; no exact row
        # lost.  utter: 32 refused -> exact, none lost: tt_tour_visual's
        # 28 slot initialisers (VIS.esp `draw_line1 := Line1 :-
        # stack_to_heap_vector([..], Line1)`, blt 3e) and qxt lib's four
        # set_*_location/2,3 (lib.esp:248-251 `set_vector_element(D, 1,
        # Location)`, Location nowhere else: the singleton input).
        # txtstrct (2026-12-08; row by row against dfe6cfab's espc.py):
        # 17,949 compared, 1,884 exact; refused -> exact: kappaFMP_editor
        # next_page/1, prior_page/1, with_kappaREP_table_record
        # record_next_page/1, record_prior_page/1,
        # kappa_ascii_to_jis_converter get_jis_code/2 (double_bytes#); 11
        # refused before for the repeated head temporary (head/0 marks
        # its argument register) and the cut_and_fail/0 users now
        # compared; no exact row lost (paragraph: black_paint/1,
        # half_gray/1 refused -> exact, none lost).  KNOV (2026-12-09; row
        # by row against 65d39f73's espc.py, esp_reader.py and kl0.py):
        # 19,515 compared, 1,996 exact; 112 -> exact (108 refused, 3 $or$s
        # of a refused predicate, 1 other); refused rows 1,728 -> 639: the
        # refusal causes went vector_tail/3 104 -> 0, and/3 93 -> 0,
        # subvector/4 91 -> 0, shift_left/3 56 -> 0, shift_right/3 36 -> 0,
        # or/3 26 -> 0 (espc's new built-ins over kl0's existing rows, and
        # blt 31), 'calls a refused local' 1,735 -> 746 after them, 'unbound
        # input' 12 -> 10 (loose_unbound), 'head term' 30 -> 35 and
        # complement/2 0 -> 3 (now reached); no compiled kappa2 row uses
        # level/1, relative_cut/1, absolute_cut_and_fail/1 or xor/3, so
        # none of them is witnessed here; 21,218 -> 21,219 rows (kappaPCM_set_string_converter
        # operation_end/5.11#1, under an inlined ->); no exact row lost
        # (paragraph: unchanged, 297 exact)
        # DISC (2026-12-09; row by row against the tree without
        # less_than/2 in COMPARE_BUILTINS): less_than(X, Y) by name compiled
        # as `X < Y` (blt 66): 19,527 compared, 1,998 exact; 13 rows
        # change, none lost: kappaHLC_struct make_schema_attri_cu/7 and
        # make_schema_attri_group_cu/8 refused -> exact (the held cells
        # agree: the call by name is blt 66), column_unnest/5, /7, /8
        # refused -> compared (moves and environment), make_outschema_cu/6
        # refused -> clause order, and 7 $or$ rows of them compared
        # ICOTEXT (2026-12-09; row by row against hoist_slots without
        # 'arith'): 184 rows change, 19,527 -> 19,711 compared, 1,998 ->
        # 2,000 exact (kappaPCM_replace_format create_replace_format/6,
        # kappaLUU_as_index_loader write_isr/3's $or$ refused -> exact);
        # no exact row lost
        # GOG's reader rule (2026-12-10: a backslash in a string is a
        # character, PRINTED program-e.tex:6762): kappa2's strings ending
        # `\"` no longer run on past their clause, so 13 more predicates
        # compile and are compared: 19,711 -> 19,724; exact unchanged
        # EUODHILOS (2026-12-10; row by row against e6efcefe): a newline
        # inside a string literal is code 10 and meta#"c" a constant (espc,
        # psi/readme/euod.md): refusal causes character 20 -> 0, constant
        # macro meta# 2 -> 0, calls a refused local 583 -> 559; 46 rows
        # leave refused (11 exact, 15 other, 13 indexing and other, 4
        # clause order) and 3 $or$ rows of them are compared: 19,724 ->
        # 19,770 compared, 2,000 -> 2,011 exact; no exact row lost
        # kl0's pool code reference (2026-12-12, F6 ninth milestone: pool
        # words 0c00 xxxx one cell, kl0._pterm POOL_CODE_REF; row by row
        # against the flag off): 7 rows leave 'other', all in classes whose
        # pool holds the form: kappaUPT_ACC_KP make_CON_data/5 -> exact,
        # 2 more of it and 4 of kappa_delete_record_tool -> registers,
        # moves and environment, clause order: 2,011 -> 2,012 exact
        # espc value/2 (blt 12) and new_atom/1 (blt 18) (F6 tenth milestone,
        # 2026-12-12, KWIC's question 4; row by row against the two rows
        # off): kappaPCM_sort_block add_record/6, estimate_record_length/9
        # and make_key_data/6 leave refused (other, moves and environment,
        # other), make_key_data/6.11#1 other -> moves and environment:
        # 19,770 -> 19,773 compared, exact unchanged.  term_code
        # str8_to_str16/1, the held value/2 use, stays refused (built-in
        # inhibit_interrupt/0), so the held cells do not check this row
        # CIL's built-in rows (2026-12-15: slot/3, set_slot/3, identical/2,
        # not_identical/2, divide/3, not_less_than/2, first_location/2,
        # set_location_element/2, the interrupt pair, search_string_
        # difference/3, system_register/2, complement/2; row by row against
        # them off): 78 rows leave refused (10 exact: kappaHLC_ext_selection
        # 6 operation predicates, kappaHLC_erase_duplicate erase_duplicate/4
        # twice, kappaMST top_manipulator/2, kappaHLC_struct row_nest/6; 26
        # moves and environment, 24 indexing and other, 18 other) and 41
        # $or$ rows of them are compared: 19,773 -> 19,892 compared, 2,012 ->
        # 2,022 exact; no exact row lost
        # e4 or c4 by the held rule and d0 in a local (2026-12-19, TryKind):
        # 2,022 -> 2,220 exact (198 from moves and environment; 90 more of
        # those -> registers; no row moves the other way)
        # Kappa-II's built-in rows (2026-12-26: hash/2, type/2, system_clock/2,
        # subtract_extended/4, word/3, set_word/3, substring/7, and_string,
        # move_string_elements/5 ...; row by row against 95ab25e5): 637
        # refused or uncompared rows are compared, 2,284 -> 2,310 exact (21
        # refused and 5 $or$ rows of them), no exact row lost
        # not_equal/2 and a computed cut level (seqanal, sme, 2026-12-27):
        # 19,892 -> 20,012 compared; no exact row lost or gained
        # beside argus_v's and desq's constructs, not_equal/2 as blt 63 (held):
        # 20,512 -> 20,558, exact unchanged (the integration, 2026-12-27)
        # on_backtrack/2 and reset_on_backtrack/1 compiled (deep sweep
        # follow-up, 2026-12-29): 20,558 -> 20,567 compared, exact unchanged
        self.assertEqual((c['pred compared'], c['pred exact']), (20567, 2310))
        # 2,220 -> 2,235: SmallVectorsAndClassConstants; -> 2,275:
        # ShallowArguments; -> 2,284: UnsafeLoads; none lost
        # 19,892 -> 19,931 compared, exact unchanged: 39 rows leave refused
        # with argus_v's and desq's constructs (2026-12-26)
        self.assertNotIn('built-in equal/2', r['refusals'])
        self.assertNotIn('not/1', r['refusals'])
        self.assertNotIn('built-in increment/2', r['refusals'])
        self.assertNotIn('built-in atomic/1', r['refusals'])
        # 116 -> 119 with MENDELS's built-ins: check_index_conditions/9.11#1
        # and check_search_index_value/11.11#2 ($or$ of a refused predicate
        # before) and the new #3; 119 -> 123 with the temporary_menu step:
        # kappaIXM_insert_rsr_data maintenance_STR/12.11#1 and #2 ($or$ of
        # a refused predicate before), kappaIXM_RSR_string_search
        # binary_search_RID_ele/8.11#2 and .35#2 (new rows); 125 -> 138
        # with T5 (2026-12-03): 8 $or$ of a refused predicate and 5 new
        # rows (their predicates no longer refused), row by row against
        # bd2704f8; 138 -> 142 with CHAL (2026-12-08): 4 $or$s of predicates
        # refused before (row by row against aae9fed4); 142 -> 144 with KNOV
        # (2026-12-09, row by row against 65d39f73):
        # kappaPCM_set_element_analyzer check_rid/3.11#1#1 ($or$ of a
        # refused predicate before) and kappaPCM_set_string_converter
        # operation_end/5.11#1 (a new row)
        self.assertEqual(c['pred under an inlined ->'], 144)
        # 89 -> 95 with on_backtrack/2 (deep sweep follow-up, 2026-12-29): the
        # goals' local predicates are named by bind_hook's rule (OURS), and the
        # held names differ, so 6 compiled rows pair with none and 6 held rows
        # stay held only: ours $exec_kappa/4$0,$1 (kappa_delete_record_tool)
        # against held $exec_kappa/4$2,$3; $close_table/1$0 against
        # $close_table/2$17 and $open_table/2$0 against $open_table/3$10
        # (kappaLUU_as_kappa_interface); $exec_kappa/5$0,$1 against
        # $exec_kappa/6$0,$1 (kappaUPT_ACC_KP).  The held names are a witness
        # for the naming rule (arity and counter); not yet followed
        self.assertEqual(c['pred compiled only'], 95)
        # 21 before the nesting fix; the three gone are copy_table/1.11#2#1
        # (held arity 2, ours 3) and the two search_enzan_code #...#2#2#1
        # (9, 6).  18 -> 10 with `->`, examined (psi/readme/espc.md
        # "If-then-else"): 4 were under an inlined `->` (now not paired),
        # 2 under an `unbound/1` test inlined (check_search_index_value/11
        # #1), 2 were espc's lifted-head bug (count_element/5.11#1,
        # get_used_lpn/5.11#1#1).  Of the 10 left, 9 are held code order:
        # first-argument indexing puts a list clause's code before the
        # `[]` clause's, and canonical() numbers held $or$s in code order
        # (search_ch_list_loop/8, search_delimiter_loop/5,
        # get_substring_value/6, set_item/2, get_table_option/3); one,
        # merge_occ_element/11.11#6, follows a clause espc's reader cannot
        # parse (PCPROPMG.ESP:508: `!` then a goal with no comma), so the later
        # $or$s shift by one.  None is an espc code generation bug.
        # 10 -> 14 with MENDELS's next gaps (2026-11-30), the same held
        # code order: divide_with_remainder/4 compiles the LUU index and
        # record loaders' get_next_lpn/5 (LUULOAD1.ESP:531), whose
        # first clause's $or$ (ours #1, 3 arguments) pairs with the held
        # #1, the second clause's (4); `==` on a never-bound variable
        # compiles KP_UPTSTR.ESP search_ch_loop/6, whose #1 and #2 pair
        # crosswise (6 and 7 arguments).  14 -> 15 with CHAL (2026-12-08,
        # against aae9fed4): kappaICM_table get_table_option/3, refused
        # before, now compiled; its $or$ #3 (5 arguments) pairs with the
        # held #3 (2): the held code numbers its $or$s otherwise.  15 -> 17
        # with ICOTEXT's expression inside a structure (2026-12-09, against
        # hoist_slots without 'arith'): the LUU index and record loaders'
        # get_next_lpn/5 $or$ #2, refused before, now compiled; it pairs
        # with the held #2 of another arity, as their #1 above
        # 17 -> 20 with not_equal/2 (2026-12-27): merge_occ_element/11's #5,
        # #5#1 and #8, refused before, shifted by one as its #6 above
        # 17 -> 20 with argus_v's and desq's constructs (2026-12-27, row by
        # row against master 7516255a: no exact row lost): kappaPCM_occ_
        # pool_merge merge_occ_element/11, refused before, now compiled;
        # three of its $or$s pair with held ones of another arity
        self.assertEqual(c['$or$ paired with another arity'], 20)
        # the held cells witness two of the key macros' values (espc.py
        # key_constant): KMACS2.ESP `:command(Self,mouse#r,kappa_menu)` is
        # exact only with mouse#r the atom named `mouse#r`, and DUMP.ESP
        # dumpLine/6's `Char == key#lf` only with key#lf = 10.  Injected
        # (scratch monkeypatch of key_constant, 2026-11-26): key#lf -> 11
        # loses exactly dumpLine/6.11#1 (1,517 exact); mouse#r named
        # `mouse#rx` loses exactly command/3 (1,517)
        exact = {(x[0], x[1]) for x in r['rows'] if x[2] == 'exact'}
        self.assertIn(('kappa##kappaFMP_editor2', 'command/3 35'), exact)
        self.assertIn(('kappa##kappaFMP_dump', 'dumpLine/6.11#1 12'), exact)
        self.assertIn(('kappa##kappaMDM_parse', 'check_daisuu_operator/1 11'), exact)
        self.assertIn(('kappa##kappaFLM_file', 'illegal_check/2 11'), exact)
        self.assertIn(('kappa##pb_pool_object', 'get_all_sheet_name/2 11'), exact)
        self.assertIn(('kappa##kp_kappa_pool', 'make_condition_from_key/2 11'), exact)
        # locals 736 -> 738 with GOG's reader rule (a backslash in a string
        # is a character, 2026-12-10): strings ending `\"` no longer
        # swallow the clauses after them, and 2 more classes' locals agree
        self.assertEqual([c['%s agree' % a] for a in ('natures', 'slots', 'methods', 'locals')],
                         [738, 738, 736, 738])
        # internal: 2 before step 3c (the PCM add_to_ele_by_search/10
        # pair); with substring/4 two IXM pic_up_log_data clauses reach the
        # same `temporary ... lost its register` (it is there with the
        # step 3c register fixes reverted too, so not theirs)
        # 'macro rule' 40 -> 0 with the back-quote read as TM-388 p.71
        # (every one was a back-quoted term), MENDELS's expand_mdl step.
        # internal 4 -> 0 (txtstrct, 2026-12-08): the repeated head
        # temporary's argument register is marked (ClauseCompiler.head),
        # the cause of all four `lost its register`
        self.assertEqual((r['refusals'].get('macro rule'), r['refusals'].get('internal', 0)), (None, 0))
        self.assertNotIn('with_macro', r['refusals'])


class SlotInit(unittest.TestCase):
    """kl0's new/2 runs compiled slot-initialisation predicates (TM-388
    §3.5 pp.49-50): instance slots at new, class slots when the class is
    generated (first class-slot access, OURS); a failing predicate makes
    new fail (and the class not generated); an unbound value refuses
    (TM-388 p.48: a slot cannot hold an unbound variable); an after-demon
    of new sees the initialised instance (TM-388 p.50)."""
    T = '''class t has
attribute (cs := V :- V = 5);
:get_cs(C, X) :- X = C!cs;
instance
attribute a := 1, (b := Y :- Y = 2), (c := Z :- Z = {Y, 3});
end.
class t2 has
after :new(C, O) :- O!a := 10;
instance
attribute a := 1, (b := Y :- Y = 2), (c := Z :- Z = {2, 3});
:get(O, A, B, C) :- A = O!a, B = O!b, C = O!c;
end.
class u has
instance
attribute (b := Y :- fail);
end.
class v has
attribute (cs := V :- fail);
:get_cs(C, X) :- X = C!cs;
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts)
        cls.m = K.Machine(espc.library(ts))

    def new(self, cid):
        m = self.m
        return [K.resolve(m.x[0]) for _ in m.solve_send(K.ClassRef(cid), 'new',
                                                       [K.Var(), K.ClassRef(cid)])]

    def test_instance_slots_and_after_demon(self):
        (o,) = self.new('user##t2')
        regs = [K.Var(), K.Var(), K.Var(), o]
        got = [[K.resolve(r) for r in regs[:3]] for _ in self.m.solve_send(o, 'get', regs)]
        self.assertEqual(repr(got), '[[10, 2, {2,3}]]')

    def test_failure_fails_new(self):
        self.assertEqual(self.new('user##u'), [])

    def test_unbound_refuses(self):
        with self.assertRaises(K.Refusal) as e:
            self.new('user##t')
        self.assertEqual(e.exception.cause, 'slot init unbound')

    def test_class_slot(self):
        (s,) = K.call_class_method(self.m, 'user##t', 'get_cs', [K.Var()])
        self.assertEqual(s, [5])
        with self.assertRaises(K.Refusal) as e:
            K.call_class_method(self.m, 'user##v', 'get_cs', [K.Var()])
        self.assertEqual(e.exception.cause, 'class not generated')


class Standins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = espc.standins()
        cls.plain = K.Machine(K.load_six())
        lib = K.load_six()
        for t in cls.ts:
            lib.add(t)
        cls.m = K.Machine(lib)

    def refusal(self, m, cid, section, sel):
        name, n = sel.rsplit('/', 1)
        n = int(n)
        m.reset()
        recv = K.ClassRef(cid) if section == 'class' else K.make_instance(m, cid)
        regs = [K.Var() for _ in range(n - 1)] + [recv]
        with self.assertRaises(K.Refusal) as e:
            any(True for _ in m.solve_send(recv, name, regs))
        return e.exception.cause, e.exception.detail

    def test_compiled_whole(self):
        self.assertEqual(sorted(t.id for t in self.ts), sorted([
            # LIA-net (2026-12-27, docs/lia_net.md)
            'simpos##access_status', 'simpos##as_server_program', 'simpos##as_talk',
            'simpos##connection_reply_packet_v1', 'simpos##connection_request_packet_v1', 'simpos##lia_command',
            'simpos##lib_handler', 'simpos##login_user_server', 'simpos##net_spawn_user',
            'simpos##network_address', 'simpos##network_address_table', 'simpos##network_cable',
            'simpos##network_group', 'simpos##network_listener', 'simpos##network_manager',
            'simpos##network_message', 'simpos##network_node', 'simpos##network_plug',
            'simpos##network_socket', 'simpos##network_spawn_entry', 'simpos##network_spawn_server',
            'simpos##network_timer', 'simpos##nline', 'simpos##talk',
            'simpos##talk_buttons', 'simpos##talk_input', 'simpos##talk_input_window',
            'simpos##talk_output', 'simpos##talk_session', 'simpos##user_process_profile',
            'simpos##abort_handler', 'simpos##alarm_watch', 'simpos##as_boot_program', 'simpos##as_class_with_lock',
            'simpos##as_event_handler',     # MENDELS (2026-11-27)
            'simpos##as_standard_io_window',  # MENDELS's doit step (2026-12-02)
            'simpos##as_graphics',          # MENDELS's fixed net drive (2026-11-30)
            'simpos##as_mouse_input', 'simpos##as_on_off_menu',  # kl1graph (K1, 2026-12-02)
            'simpos##essential_on_off_menu', 'simpos##standard_superior_window',  # kl1graph
            'simpos##as_message', 'simpos##as_program', 'simpos##as_resource',
            'simpos##binary_file', 'simpos##bitmap', 'simpos##boot_process',
            'simpos##binary_file_accessor', 'simpos##buffer', 'simpos##file_accessor',  # S9 / C4 (2026-12-10):
            'simpos##local_binary_file', 'simpos##local_logical_file',                 # TR-524 App. A's nine,
            'simpos##logical_file', 'simpos##logical_object', 'simpos##remote_binary_file',
            'simpos##binary_file_marker', 'simpos##physical_binary_file',              # the marker, the OURS physical file
            'simpos##bounded_channel', 'simpos##bounded_post_queue', 'simpos##buffer_region', 'simpos##channel',
            'simpos##choice_window_with_no_execute',  # DISC (2026-12-09)
            'simpos##menu_with_superior_input_buffer', 'simpos##superior_window',  # DISC (2026-12-09)
            'simpos##common_network', 'simpos##context', 'simpos##coordinator',
            'simpos##coordinator_program', 'simpos##date_time', 'simpos##debugger',
            'simpos##call_counter', 'simpos##login_program',    # T1, S24 (2026-12-10)
            'simpos##debugger_window', 'simpos##directory',
            'simpos##e_string', 'simpos##editor_command_interpreter', 'simpos##editor_text_buffer',
            'simpos##font', 'simpos##hash_index',
            'simpos##library_utility',      # MENDELS (2026-11-27)
            'simpos##kana_kanji_dictionary',    # Pmacs's kana-kanji conversion (2026-12-12)
            'simpos##kana_kanji_keyboard',      # the keyboard handler's conversion (2026-12-14)
            'simpos##list', 'simpos##list_index',
            'simpos##marker',       # window M8's markers (2026-11-26)
            'simpos##menu_pane',
            'simpos##message', 'simpos##monogyny_list_index', 'simpos##name', 'simpos##network_listener_buffer',
            'simpos##network_node_name', 'simpos##network_subsystem',
            'simpos##password_list', 'simpos##pathname',
            'simpos##pmacs', 'simpos##pmacs_program_editor',    # P1, the Pmacs program (2026-12-03)
            'simpos##pmacs_display',        # window M10 (2026-11-26)
            'simpos##pmacs_request',
            'simpos##pmacs_standard_editor',        # window M10
            'simpos##pmacs_window',
            'simpos##popup_standard_io_window', 'simpos##port', 'simpos##post_queue',
            'simpos##post_queue_for_message', 'simpos##process', 'simpos##process_clock',
            'simpos##save_memory', 'simpos##semaphore',
            'simpos##standard_choice_window',       # window M9 (2026-11-26)
            'simpos##standard_editor',
            'simpos##standard_input_file',
            'simpos##standard_input_text_buffer_accessor',   # MENDELS's EXPAND drive (2026-12-01)
            'simpos##standard_io_buffer',   # MENDELS (2026-11-27)
            'simpos##standard_io_window',
            'simpos##standard_output_file',  # MENDELS writes a file (2026-11-30)
            'simpos##status_band',
            'simpos##stream', 'simpos##string', 'simpos##symbolizer',
            'simpos##frozen_term', 'simpos##list_stack', 'simpos##monogyny_hash_index',  # P5b step 3
            'simpos##sound_generator', 'simpos##stop_watch', 'simpos##stream_set',      # (2026-12-02)
            'simpos##unix_file',
            'simpos##area',         # P5b step 5 (2026-12-02)
            'simpos##trap_process', 'simpos##as_trap_program',  # P5b step 5 continued (2026-12-03)
            'simpos##temporary_single_scrolling_menu', 'simpos##with_character',  # the performance meter (2026-12-18)
            'simpos##with_click_information',  # CHAL (2026-12-08)
            'simpos##as_multiple_column', 'simpos##popup_choice_window',     # txtstrct (2026-12-08)
            'simpos##cascade', 'simpos##list_bucket', 'simpos##list_tap',   # KNOV (2026-12-09)
            'simpos##standard_menu', 'simpos##standard_temporary_choice_window',  # KNOV
            'simpos##temporary_choice_window_with_no_execute',                    # KNOV
            'simpos##essential_window', 'simpos##menu', 'simpos##screen',        # Utter (2026-12-09)
            'simpos##standard_output_text_buffer_accessor',                       # Utter
            'simpos##with_border', 'simpos##with_label', 'simpos##with_margin', 'simpos##with_pmacs_window',
            'simpos##tcpip_network_subsystem', 'simpos##temporary_menu', 'simpos##time',
            'simpos##trace', 'simpos##user', 'simpos##waiting_frame', 'simpos##waiting_queue',
            'simpos##window', 'simpos##window_pane', 'simpos##with_link', 'simpos##with_lock', 'simpos##world'] + [
            # MENDELS's window mixins (2026-11-27, psi/readme/mendels_link.md MENDELS):
            # the mixins, composites, menus and helpers its start-up reaches
            'simpos##' + n for n in (
                'array', 'as_input', 'as_markers', 'as_menu', 'as_output', 'as_scrolling_menu',
                'as_superior', 'basic_window', 'essential_scrolling_menu',
                'essential_scrolling_menu_with_superior_input_buffer',
                'essential_window_with_superior_input_buffer', 'inferior_window', 'labeled_sash',
                'inferior_io_form',     # the standard_io_window inferior step (2026-11-27)
                'multi_column_menu', 'multi_column_menu_with_superior_input_buffer', 'operator_pool',
                'standard_temporary_menu', 'temporary_multi_column_menu',
                'temporary_standard_io_window', 'temporary_superior_window', 'temporary_window',
                'with_shared_window', 'with_superior_input_buffer')] + [
            # the Librarian step (2026-12-02, psi/readme/librarian_program.md):
            # the program, its command pane, the eleven natures the held 6.1
            # Librarian names, the macro expander and the yank buffers
            'simpos##' + n for n in (
                'librarian', 'librarian_command_menu', 'librarian_version', 'librarian_delete',
                'librarian_package', 'librarian_spy', 'librarian_reference', 'librarian_fdd',
                'librarian_subroutine', 'as_assert_utility', 'librarian_catalogue',
                'as_class_maker', 'compiler_error_reporter', 'esp_macro_expander',
                'esp_macro_expander_for_compiler', 'editor_yank_buffer',
                'named_yank_buffer_subsystem')] + [
            # the MENDELS TSL-edges step (2026-12-04): tsl_interf.esp's sets
            'simpos##set'] + [
            # ICOTEXT (2026-12-09, psi/readme/icotext.md)
            'simpos##' + n for n in (
                'standard_popup_menu', 'popup_window', 'standard_popup_choice_window',
                'with_icon', 'temporary_multiple_select_menu', 'window_subsystem',
                'choice_window')] + [
            # GRAPE (fuzclust, 2026-12-09, psi/readme/fuzclust.md)
            'simpos##' + n for n in (
                'network_login_user', 'standard_scrolling_menu',
                'multiple_select_scrolling_menu')] + [
            # GRAPE's loopback route (2026-12-10, psi/readme/fuzclust.md)
            'simpos##' + n for n in (
                'sdatagram', 'ndatagram', 'labeled_superior_window',
                'standard_temporary_window')] + [
            # GRAPE past the title window (2026-12-10): tree_window's
            # pane and the menu process's table
            'simpos##window_without_label', 'simpos##search_table',
            # GRAPE's similarity meter (2026-12-12): input_mat.clu:24
            'simpos##standard_popup_window',
            'simpos##as_input_buffer', 'simpos##standard_multi_column_menu',  # GOG (2026-12-10)
        'simpos##sash', 'simpos##with_bell', 'simpos##as_single_select',      # PAPYRUS (2026-12-10)
        'simpos##as_multiple_select', 'simpos##as_choice', 'simpos##with_no_execute_choice_item',
        'simpos##select_notifier', 'simpos##reshape_notifier', 'simpos##esp_operator_pool',
        'simpos##mathematical_functions', 'simpos##cascade_index',
        'simpos##messenger', 'simpos##port_set', 'simpos##standard_window',  # EUODHILOS (2026-12-10)
        # SIMPOS tools (2026-12-10, psi/readme/simpos_tools.md)
        'simpos##file_manipulator', 'simpos##file_type', 'simpos##librarian_commands',
        'simpos##librarian_transcript', 'simpos##class_descriptor',
        # the shell and debugger (2026-12-10, psi/readme/simpos_shell.md)
        'simpos##error_window', 'simpos##inspector', 'simpos##shell', 'simpos##shell_command',
        'simpos##shell_stream', 'simpos##shell_window',
        'simpos##sorted_sequence', 'simpos##window_icon',                   # ICOTEXT (2026-12-10)
        # seqanal, sme and celplace (2026-12-27)
        'simpos##priority_channel', 'simpos##priority_message', 'simpos##priority_port',
        'simpos##priority_post_queue', 'simpos##standard_multi_select_scrolling_menu',
        'simpos##standard_temporary_multi_column_menu', 'simpos##standard_temporary_scrolling_menu',
        'simpos##inferior_choice_form',
        'simpos##interpreter', 'simpos##interpreter_builtin', 'simpos##memory_manager',  # S6, S13 (2026-12-27)
        'simpos##debugger_listener_window',                                 # debugger menus (2026-12-13)
        'simpos##debugger_error', 'simpos##debugger_error_with_retry',      # the CAL debugger (2026-12-13)
        'simpos##debugger_gate', 'simpos##debugger_recorder', 'simpos##debugger_stop_watch',
        'simpos##as_debugger_goal_input', 'simpos##as_debugger_input_buffer_processing',
        'simpos##whiteboard',                                               # the whiteboard (2026-12-14)
        'simpos##as_pmacs_commands',                                        # Pmacs's further commands (2026-12-26)
        'simpos##spooler_manipulator', 'simpos##printer_spooler', 'simpos##as_spooler',
        'simpos##virtual_printer',                                          # the printer's spooler (2026-12-26)
        'simpos##printer', 'simpos##laser_printer', 'simpos##net_print', 'simpos##net_print_send',
        'simpos##net_print_receive',                                        # remote print, HARDCOPY (2026-12-27)
        'simpos##rs232c',                                                   # the serial line (2026-12-27)
        'simpos##as_process_manipulator', 'simpos##process_manipulator',
        'simpos##user_process_list', 'simpos##whiteboard_window',           # the process tools (2026-12-27)
        # the programs' print commands (2026-12-27, psi/readme/spooler.md)
        'simpos##format_printer', 'simpos##character', 'simpos##with_cwi', 'simpos##with_mouse_scroll',
        'simpos##standard_multi_select_menu',
        'simpos##pattern_editor',                                           # the font editor by its later name (2026-12-26)
        'simpos##librarian_menus',                                          # the Librarian's 5.0 menus (2026-12-26)
        # cbcdss (IFS No.69, 2026-12-27)
        'simpos##as_scroll', 'simpos##double_key_index', 'simpos##font_13',
        'simpos##standard_popup_multi_column_menu',
        'simpos##standard_popup_multi_select_scrolling_menu', 'simpos##standard_popup_scrolling_menu',
        'simpos##standard_temporary_multi_select_menu',
        'simpos##standard_temporary_multi_select_scrolling_menu', 'simpos##temporary_scrolling_menu',
        # GRAPE's later phases (2026-12-26, psi/readme/fuzclust.md)
        'simpos##chained_list', 'simpos##chained_pool', 'simpos##chained_sequence',
        'simpos##chained_set', 'simpos##chained_tap', 'simpos##list_index_tap',
        'simpos##with_cell_units',
        # EUODHILOS's sheet of thought (2026-12-26): a nature list only (its
        # three menus are cbcdss's and sme's above)
        'simpos##standard_popup_superior_window',
        # KWIC's keyword editor and COGITO's World Knowledge Editor
        # (2026-12-26): nature lists, with_two_labels's four title methods
        'simpos##as_lasting_resource', 'simpos##with_two_labels', 'simpos##as_turning_menu',
        # the magnetic tape system, the system tracer (REC-S17, S15, 2026-12-27)
        'simpos##fixed_length_tape_file', 'simpos##labeled_volume', 'simpos##mt_utility',
        'simpos##mt_utility_window', 'simpos##string_buffer', 'simpos##system_tracer',
        'simpos##tape_access_status', 'simpos##tape_device', 'simpos##tape_file', 'simpos##tape_file_tap',
        'simpos##tape_multi_volume', 'simpos##unlabeled_volume', 'simpos##variable_length_tape_file',
        'simpos##scrolling_on_off_menu',                                    # CIL's tracer (2026-12-27)
        ]))
        # the HELD-SOURCE classes (morphana _simpos/, step 3c) keep the
        # predicates espc refuses; every other stand-in compiles whole
        # (e_string's and name's sorts, refused at partition/4's
        # if-then-else, compile since `->` did, 2026-11-26); pathname's
        # append_names/3 and set_names/3 compile since set_substring/4 did
        # (T5, 2026-12-03)
        held = {}
        for t in self.ts:
            got = {r[0][:2]: r[1] for r in t.refusals}
            self.assertEqual(got, held.get(t.id, {}), t.id)

    def test_methods_labelled(self):
        # owner's rule (2026-11-24): each stand-in method is labelled
        # PRINTED or INTERPOLATED in the comment block just above it (its
        # first clause: a head indented at most 4, as the files are laid out;
        # a body goal is indented further).  Locals are not methods.  A
        # class carried over from held ICOT source (step 3c) labels each
        # method `HELD-SOURCE: file:line`.
        for t in self.ts:
            with open(os.path.join(espc.STANDIN, t.name + '.esp')) as f:
                lines = f.read().splitlines()
            for p in t.preds():
                if p is None or p.kind in (0x11, 0x12, 0x22, 0x32):
                    continue
                (i,) = [k for k, x in enumerate(lines)
                        if x.strip().startswith(tuple(r + ':%s(' % p.name for r in ('', 'before', 'after')))
                        and len(x) - len(x.lstrip()) <= 4][:1]
                j = i - 1
                block = []
                while j >= 0 and lines[j].strip().startswith('%'):
                    block.append(lines[j])
                    j -= 1
                self.assertTrue(any('PRINTED:' in x or 'INTERPOLATED' in x
                                    or re.search(r'HELD-SOURCE: \w+\.esp:\d+', x) for x in block),
                                (t.id, p.name))

    def test_pmacs_methods_labelled(self):
        # the Pmacs reconstruction (2026-11-27; owner's rule of 2026-11-27,
        # pim/tools/agent_rules.md): each stand-in method whose comment
        # block cites docs/simpos/subsystems/pmacs.md names where its
        # behaviour comes from: RECONSTRUCTED-FROM-MANUAL, INFERENCE or
        # OURS; and pmacs.md's selector table names each of them
        with open(os.path.join(HERE, '..', 'docs', 'simpos', 'subsystems', 'pmacs.md')) as f:
            doc = f.read()
        n = 0
        for t in self.ts:
            with open(os.path.join(espc.STANDIN, t.name + '.esp')) as f:
                lines = f.read().splitlines()
            for p in t.preds():
                if p is None or p.kind in (0x11, 0x12, 0x22, 0x32):
                    continue
                (i,) = [k for k, x in enumerate(lines)
                        if x.strip().startswith(tuple(r + ':%s(' % p.name for r in ('', 'before', 'after')))
                        and len(x) - len(x.lstrip()) <= 4][:1]
                j = i - 1
                block = []
                while j >= 0 and lines[j].strip().startswith('%'):
                    block.append(lines[j])
                    j -= 1
                text = ' '.join(x.strip('% ') for x in reversed(block))
                if 'pmacs.md' not in text:
                    continue
                n += 1
                with self.subTest(cls=t.id, method=p.name):
                    self.assertTrue(re.search(r'RECONSTRUCTED-\s*FROM-\s*MANUAL|INFERENCE|OURS', text))
                    self.assertIn('`%s/' % p.name, doc)
        # 39 since MENDELS's getl/2 (2026-11-27); 40 since MENDELS's
        # editor_text_buffer insert/2 (window mixins, 2026-11-27); 41 since
        # standard_editor written/3 (P1, the Pmacs program, 2026-12-03); 42
        # since standard_editor execute_command/2 (GOG, 2026-12-10); 85 since
        # the documented feature set (pmacs.md §9, 2026-12-11: 42 methods,
        # and show_menu/1, whose comment now cites §9); 86 since M-x
        # catalogue_and_save (§9.2 row X, owner decision 1, 2026-12-11); 96
        # since the kana-kanji conversion and the mark drawn (§9.2 row J,
        # §4.2, 2026-12-12: convert_region, status_band show_conversion,
        # kana_kanji_dictionary loaded/candidates/longest/romaji,
        # editor_text_buffer set_/clear_/get_input_start, window_pane
        # set_marks); 97 since the Pmacs follow-ups (pmacs.md §9.6,
        # 2026-12-14: window_pane set_underlines); 142 since the further
        # commands (pmacs.md §9.7, 2026-12-26: as_pmacs_commands.esp)
        self.assertEqual(n, 142)     # the methods whose block cites pmacs.md

    def test_source_check_labels(self):
        # docs/simpos/source_check_2026-11-24.md §5, applied 2026-11-25:
        # each corrected statement is pinned, and each stale one is absent.
        def text(name):
            with open(os.path.join(espc.STANDIN, name + '.esp')) as f:
                return f.read()
        must = {
            'time': ['MILLISECONDS', 'CH_CLOCK.ESP:60'],                 # P-s15
            'pathname': ['remote_or_local/6'],                            # P-s7
            'semaphore': ['no body of\n% TM-100', 'TR-056 p11 (PDF p13)'],  # P-s1
            'message': ['PRINTED (prose): TR-056 PDF p14'],               # P-s14
            'with_lock': ['functions.esp:763-836'],                       # P-s13
            'list_index': ['equal_key'],                                  # P-s2
            'trace': ['autoTracer.esp:23'],                               # P-s16
        }
        never = {
            'pathname': ['remove_or_local'],
            'stream': ['no stand-in yet'],
            'message': ['no part of\n% `message` is printed'],
            'as_message': ['no part of\n% `as_message` is printed'],
        }
        for name, xs in must.items():
            for x in xs:
                self.assertIn(x, text(name), name)
        for name, xs in never.items():
            for x in xs:
                self.assertNotIn(x, text(name), name)

    def test_self(self):
        (a,) = K.call_class_method(self.m, 'simpos##process', 'self', [K.Var()])
        (b,) = K.call_class_method(self.m, 'simpos##process', 'self', [K.Var()])
        self.assertIsInstance(a[0], K.Instance)
        self.assertIs(a[0], b[0])

    def test_on_after_gets_further(self):
        cid, sel = 'pimfep##pimos_timer', 'on_after/4'
        cause, detail = self.refusal(self.plain, cid, 'instance', sel)
        self.assertEqual(cause, 'simpos')
        self.assertIn('simpos##process:self/2', detail)
        # tag_catch/9 (interpolated, :refute) runs the timer's
        # do_on_after/3; with allow_forced_event/1 stood in (2026-11-24,
        # step 3c) it gets through to `01 02` @112, integer/1 on the third
        # argument (row blt 01, step 3c): unbound, it fails; an integer
        # took it on to alarm_watch:create/2, stood in at step 3d
        # (INTERPOLATED), and it now gets through to fep_message_assembler
        # @5b, set_string_element (blt 32) on an unbound argument
        m = self.m
        m.reset()
        recv = K.make_instance(m, cid)
        self.assertFalse(any(True for _ in m.solve_send(recv, 'on_after',
                                                        [K.Var(), K.Var(), K.Var(), recv])))
        m.reset()
        recv = K.make_instance(m, cid)
        with self.assertRaises(K.Refusal) as e:
            any(True for _ in m.solve_send(recv, 'on_after', [K.Var(), K.Var(), 10, recv]))
        self.assertEqual(e.exception.cause, 'unbound argument')
        self.assertIn('set_string_element', e.exception.detail)

    def strs(self, *xs):
        t = K.NIL
        for x in reversed(xs):
            t = K.Cons(K.Str(x), t)
        return t

    def test_string(self):
        # the interpolated string stand-in on the four witnessed string
        # built-ins (blt 0b, 1c, 23, 2b)
        m = self.m
        (r,) = K.call_class_method(m, 'simpos##string', 'append',
                                   [self.strs('ab', '::', 'c d'), K.Var()])
        s = r[1]
        self.assertEqual((repr(s), s.type, len(s.codes())), ("string#'ab::c d'", 16, 7))
        (r,) = K.call_class_method(m, 'simpos##string', 'append', [self.strs(), K.Var()])
        self.assertEqual(repr(r[1]), "string#''")
        (c,) = K.call_class_method(m, 'simpos##string', 'copy', [s, K.Var()])
        self.assertEqual(repr(c[1]), "string#'ab::c d'")
        self.assertIsNot(c[1], s)
        # the partial symbolizer: string_to_list/3 and list_to_string/3
        # (kap_serv.esp's space_delete/2 deletes 8481, the JIS space, from
        # the list between the two)
        (r,) = K.call_class_method(m, 'simpos##symbolizer', 'string_to_list', [K.Var(), s])
        codes = [K.resolve(x) for x in s.codes()]
        self.assertEqual(repr(r[0]), repr(codes).replace(' ', ''))
        lst = K.NIL
        for x in reversed([x for x in codes if x != 8481]):
            lst = K.Cons(x, lst)
        (r,) = K.call_class_method(m, 'simpos##symbolizer', 'list_to_string', [lst, K.Var()])
        self.assertEqual((repr(r[1]), r[1].type), ("string#'ab::cd'", 16))
        (r,) = K.call_class_method(m, 'simpos##symbolizer', 'list_to_string', [K.NIL, K.Var()])
        self.assertEqual(repr(r[1]), "string#''")

    def test_refute(self):
        # tag_catch/5 (interpolated) calls :refute(Object, Method, Args)
        # (TM-388 p.46): a put/2 sent to a stream through it
        m = self.m
        (p,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        (st,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        proc, st = p[0], st[0]
        m.reset()
        args = [st, K.Atom('put'), K.Vec([K.Atom('hello'), ]), K.Atom('abort'), proc]
        self.assertEqual(sum(1 for _ in m.solve_send(proc, 'tag_catch', args)), 1)
        regs = [K.Var(), st]
        self.assertEqual([repr(K.resolve(regs[0])) for _ in m.solve_send(st, 'get', regs)], ['hello'])

    def test_stream_runs(self):
        # pimos_timer's class stream/2 used to stop at kl0's new/2 (the
        # printed stream's slots are initialised by code); with new/2
        # running them and the post_queue / waiting_queue stand-ins it
        # succeeds
        cid, sel = 'pimfep##pimos_timer', 'stream/2'
        cause, detail = self.refusal(self.plain, cid, 'class', sel)
        self.assertIn('simpos##stream:create/2', detail)
        m = self.m
        m.reset()
        regs = [K.Var(), K.ClassRef(cid)]
        self.assertTrue(any(True for _ in m.solve_send(K.ClassRef(cid), 'stream', regs)))
        # the printed put/2 and get/2: first in, first out.  get on an
        # empty stream reaches process:suspend/2, which kl0 refuses since
        # step 3g ('would suspend': one process, no scheduler); before, the
        # printed suspend/2 failed for the census's process (status nil)
        # and the wait showed as a clean failure
        (s,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        st = s[0]
        self.assertEqual([x.cid for x in st.slots], ['simpos##post_queue', 'simpos##waiting_queue'])

        def send(name, *args):
            regs = list(args) + [st]
            return [[K.resolve(a) for a in args] for _ in m.solve_send(st, name, regs)]
        self.assertEqual(len(send('put', K.Atom('a'))), 1)
        self.assertEqual(len(send('put', 7)), 1)
        self.assertEqual(repr(send('get', K.Var())), '[[a]]')
        self.assertEqual(repr(send('get', K.Var())), '[[7]]')
        with self.assertRaises(K.Refusal) as cm:
            send('get', K.Var())
        self.assertEqual(cm.exception.cause, 'would suspend')

    def test_printed_process_slots(self):
        # :self(#process,P) makes the process with :new, which runs the
        # printed slot initialisers (TM-100 Fig. 3.1): four lists and a clock.
        # Since step 3i the first process is the boot process (a
        # boot_process, no slots of its own), activated: status `active`
        (a,) = K.call_class_method(self.m, 'simpos##process', 'self', [K.Var()])
        self.assertEqual(a[0].cid, 'simpos##boot_process')
        co = self.m.lib.build('simpos##process')
        self.assertEqual(len(co.instance_slots), len(self.m.lib.build('simpos##boot_process').instance_slots))
        got = {e.name: v for e, v in zip(co.instance_slots, a[0].slots)}
        for n in ('suspend_reasons', 'children_processes', 'invocation_stack', 'resources'):
            self.assertEqual(got[n].cid, 'simpos##list', n)
        self.assertEqual(got['clock'].cid, 'simpos##process_clock')
        self.assertEqual((got['mask_count'], repr(got['status'])), (0, 'active'))
        self.assertTrue(co.complete)

    def send(self, obj, name, *args):
        m = self.m
        m.reset()
        regs = list(args) + [obj]
        return [[K.resolve(a) for a in args] for _ in m.solve_send(obj, name, regs)]

    def test_channel(self):
        # the printed channel (TM-100 Fig. 3.7): its post_queue slot, code-
        # initialised, overrides stream's code-initialised slot of the same
        # name; create/2 and put/get are the printed stream's
        (c,) = K.call_class_method(self.m, 'simpos##channel', 'create', [K.Var()])
        ch = c[0]
        self.assertEqual([x.cid for x in ch.slots],
                         ['simpos##post_queue_for_message', 'simpos##waiting_queue'])
        self.assertEqual(len(self.send(ch, 'put', K.Atom('m1'))), 1)
        self.assertEqual(len(self.send(ch, 'put', K.Atom('m2'))), 1)
        self.assertEqual(repr(self.send(ch, 'get', K.Var())), '[[m1]]')
        # the printed bounded_channel (Fig. 3.10): a plain `attribute
        # post_queue;` overrides channel's initialiser, and create/3 fills
        # it with the printed bounded_post_queue (Fig. 3.11), whose
        # before-demon on add_object takes a token from the interpolated
        # semaphore and whose after-demon on remove_object gives it back
        (b,) = K.call_class_method(self.m, 'simpos##bounded_channel', 'create', [K.Var(), 2])
        bc = b[0]
        q = bc.slots[0]
        sem = q.slots[0]
        co = self.m.lib.build('simpos##semaphore')
        tokens = {e.name: v for e, v in zip(co.instance_slots, sem.slots)}['tokens']
        self.assertEqual((q.cid, sem.cid, tokens), ('simpos##bounded_post_queue', 'simpos##semaphore', 2))
        self.assertEqual(len(self.send(bc, 'put', K.Atom('a'))), 1)
        self.assertEqual(len(self.send(bc, 'put', K.Atom('b'))), 1)
        self.assertEqual(self.send(bc, 'put', K.Atom('c')), [])
        self.assertEqual(repr(self.send(bc, 'get', K.Var())), '[[a]]')
        self.assertEqual(len(self.send(bc, 'put', K.Atom('c'))), 1)
        self.assertEqual(repr(self.send(bc, 'get', K.Var())), '[[b]]')
        self.assertEqual(repr(self.send(bc, 'get', K.Var())), '[[c]]')

    def index_battery(self, ix):
        a, b, c, k1, k2 = (K.Atom(x) for x in ('a', 'b', 'c', 'k1', 'k2'))
        for o, k in ((a, k1), (b, k2), (c, k1)):
            self.assertEqual(len(self.send(ix, 'add_at', o, k)), 1)
        got = {}
        for sel, args in (('get_at', (K.Var(), k1)), ('get_contents', (K.Var(),)),
                          ('get_contents_with_key', (K.Var(),)), ('get_keys', (K.Var(),)),
                          ('get_contents_at', (K.Var(), k1)), ('remove_at', (K.Var(), k1)),
                          ('get_contents', (K.Var(),)), ('get_at', (K.Var(), k1)),
                          ('remove_at', (K.Var(), k1)), ('remove_at', (K.Var(), k1)),
                          ('get_at', (K.Var(), k2)), ('clear', ()), ('get_contents', (K.Var(),))):
            got.setdefault(sel, []).append(repr(self.send(ix, sel, *args)).replace(' ', ''))
        return got

    def test_list_index(self):
        # the interpolated list_index on the layout kappa2's KPPOOL.ESP and
        # SVHSH_IDX.ESP read: entries {Next,Object,Key} from `first`
        (r,) = K.call_class_method(self.m, 'simpos##list_index', 'create', [K.Var()])
        got = self.index_battery(r[0])
        self.assertEqual(got, {
            'get_at': ['[[a,k1]]', '[[c,k1]]', '[[b,k2]]'],
            'get_contents': ['[[[a,b,c]]]', '[[[b,c]]]', '[[[]]]'],
            'get_contents_with_key': ['[[[{a,k1},{b,k2},{c,k1}]]]'],
            'get_keys': ['[[[k1,k2,k1]]]'],
            'get_contents_at': ['[[[a,c],k1]]'],
            'remove_at': ['[[a,k1]]', '[[c,k1]]', '[]'],
            'clear': ['[[]]']})
        self.assertEqual(repr(r[0].slots[0]), '$$void')

    def test_hash_index(self):
        # the interpolated hash_index: a vector of `size` list_indexes
        # (SVHSH_IDX.ESP); the bucket of a key is OURS (bucket 0)
        (r,) = K.call_class_method(self.m, 'simpos##hash_index', 'create', [K.Var(), 5])
        h = r[0]
        co = self.m.lib.build('simpos##hash_index')
        slots = {e.name: v for e, v in zip(co.instance_slots, h.slots)}
        self.assertEqual((slots['size'], [x.cid for x in slots['vector'].args]),
                         (5, ['simpos##list_index'] * 5))
        got = self.index_battery(h)
        self.assertEqual(got['get_contents'], ['[[[a,b,c]]]', '[[[b,c]]]', '[[[]]]'])
        self.assertEqual(got['get_contents_with_key'], ['[[[{a,k1},{b,k2},{c,k1}]]]'])
        self.assertEqual(got['remove_at'], ['[[a,k1]]', '[[c,k1]]', '[]'])

    def test_string_keys(self):
        # strings unify only by storage (TM-388 PDF p79), so list_index's
        # equal_key/2 compares string keys by contents, as held callers need
        # (p_wshell.esp:102/:396 set and read "$from" with two literals);
        # other keys still by unification.  Each key below is a distinct
        # Str with the same contents as the one added.
        for cid, args in (('simpos##list_index', [K.Var()]), ('simpos##hash_index', [K.Var(), 3])):
            (r,) = K.call_class_method(self.m, cid, 'create', args)
            ix = r[0]
            R = lambda x: repr(x).replace(' ', '')
            self.assertEqual(len(self.send(ix, 'add_at', K.Atom('v1'), K.Str('$from'))), 1)
            self.assertEqual(len(self.send(ix, 'add_at', K.Atom('v2'), K.Atom('k'))), 1)
            self.assertEqual(R(self.send(ix, 'get_at', K.Var(), K.Str('$from'))), '[[v1,string#\'$from\']]', cid)
            self.assertEqual(self.send(ix, 'get_at', K.Var(), K.Str('$fro')), [], cid)
            self.assertEqual(R(self.send(ix, 'get_contents_at', K.Var(), K.Str('$from'))),
                             '[[[v1],string#\'$from\']]', cid)
            self.assertEqual(R(self.send(ix, 'get_at', K.Var(), K.Atom('k'))), '[[v2,k]]', cid)
            self.assertEqual(R(self.send(ix, 'remove_at', K.Var(), K.Str('$from'))),
                             '[[v1,string#\'$from\']]', cid)
            self.assertEqual(self.send(ix, 'get_at', K.Var(), K.Str('$from')), [], cid)

    def test_process_create(self):
        # the interpolated process create/3 (as pimfep's as_pimos_device
        # process/4 sends it) makes a dormant process whose parent is the
        # calling one; the slot accessors read and set it
        m = self.m
        (s,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        areas = K.NIL
        for x in reversed(['free', 'default', 'free', 'small']):
            areas = K.Cons(K.Atom(x), areas)
        (r,) = K.call_class_method(m, 'simpos##process', 'create', [K.Var(), areas])
        p = r[0]
        co = m.lib.build('simpos##process')
        got = {e.name: v for e, v in zip(co.instance_slots, p.slots)}
        self.assertEqual((repr(got['status']), got['parent_process']), ('dormant', s[0]))
        self.assertIsNot(p, s[0])
        self.assertEqual(len(self.send(p, 'set_sub_priority', 3)), 1)
        self.assertEqual(self.send(p, 'sub_priority', K.Var()), [[3]])
        self.assertEqual(len(self.send(p, 'allow_forced_event')), 1)
        # pimfep's own process/4 now runs to a solution
        regs = [K.Var(), K.Var(), K.Var(), K.ClassRef('pimfep##pimos_timer')]
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(regs[-1], 'process', regs)))

    def test_get_window(self):
        # the minimal standard_editor: get_window/2 gives the window slot,
        # 0 for an editor made with new/2, as the census makes it (step
        # 3d's pmacs_window:create/3 sets it; test_step3d_window_and_timer)
        cid = 'pimfep##pimos_window_editor'
        cause, detail = self.refusal(self.plain, cid, 'instance', 'get_window/2')
        self.assertIn('ancestors simpos##standard_editor', detail)
        m = self.m
        e = K.make_instance(m, cid)
        self.assertEqual(self.send(e, 'get_window', K.Var()), [[0]])
        cause, detail = self.refusal(m, cid, 'instance', 'show/3')
        self.assertEqual(cause, 'receiver a slot constant')

    def call(self, cid, sel, args):
        m = self.m
        m.reset()
        return [[repr(K.resolve(a)) for a in r] for r in K.call_class_method(m, cid, sel, args)]

    def test_symbolizer_numbers(self):
        # get_number/3 and get_number_string/3 (INTERPOLATED, step 3c) on
        # integer/1, X+Y and the immediate arithmetic rows
        sy = 'simpos##symbolizer'
        for s, n in (('0', 0), ('42', 42), ('-305', -305), ('1990', 1990)):
            self.assertEqual(self.call(sy, 'get_number', [K.Var(), K.Str(s)]),
                             [[str(n), "string#'%s'" % s]])
            self.assertEqual(self.call(sy, 'get_number_string', [n, K.Var()]),
                             [[str(n), "string#'%s'" % s]])
        for s in ('', '12a', '-'):
            self.assertEqual(self.call(sy, 'get_number', [K.Var(), K.Str(s)]), [])
        # a `.` or a number that is not an integer: not modelled, refused
        for sel, args in (('get_number', [K.Var(), K.Str('3.5')]),
                          ('get_number_string', [K.Atom('x'), K.Var()])):
            with self.assertRaises(K.Refusal) as e:
                self.call(sy, sel, args)
            self.assertIn('symbolizer:float_number/3', e.exception.detail)

    def test_held_source(self):
        # morphana's _simpos/ classes (HELD-SOURCE), on substring/4,
        # search_character/5 and string_tail/3 (step 3c rows)
        nm = 'simpos##name'
        f = K.Str('abc.esp.3')
        for sel, want in (('ident', 'abc'), ('type', 'esp'), ('version', '3'),
                          ('ident_type', 'abc.esp')):
            self.assertEqual(self.call(nm, sel, [f, K.Var()]),
                             [["string#'abc.esp.3'", "string#'%s'" % want]])
        sep = espc.jis_code('>')
        for s, want in (('a>bc>d', "'a',string#'bc',string#'d'"),
                        ('ab>>c', "'ab',string#'',string#'c'"), ('>a', "'',string#'a'")):
            # (the last two have the element at a search's first position)
            self.assertEqual(self.call('simpos##e_string', 'split', [K.Str(s), sep, K.Var()]),
                             [["string#'%s'" % s, str(sep), '[string#%s]' % want]])
        # pathname get_last/4 searches backwards (pathname.esp:53,
        # search_character from End down to 0): from the rear, the last
        # `>` (PRINTED for KL1, PIMOS manual e-builtin.tex:928-933; KL0
        # INFERENCE, MENDELS's census-30 seed 40 step, 2026-12-01); no `>`:
        # it fails, then `:` (a logical name), then the name alone
        for s, parent, name in (('a>b>c', 'a>b', 'c'), ('>c', '>', 'c'),
                                ('LN:x', 'LN:', 'x'), ('abc', '', 'abc')):
            self.assertEqual(self.call('simpos##pathname', 'get_last', [K.Str(s), K.Var(), K.Var()]),
                             [["string#'%s'" % x for x in (s, parent, name)]], s)

    def test_search_character_backwards(self):
        # the census-30 seed 40 step (2026-12-01): blt 5c with B > E
        # searches B down to E, both included, the highest match; none
        # fails; a bound outside the string refuses in either direction
        # (PRINTED for KL1, e-builtin.tex:928-937; KL0 INFERENCE)
        ts, failed = espc.compile_text('''class sc_driver has
:sc(C,S,B,E,P) :- search_character(S,B,E,#">",P);
end.''', 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib)
        c = K.ClassRef('simpos##sc_driver')

        def sc(s, b, e):
            m.reset()
            p = K.Var()
            r = [K.resolve(p) for _ in m.solve_send(c, 'sc', [K.Str(s), b, e, p, c])]
            return r[0] if r else None
        self.assertEqual(sc('a>b>c', 4, 0), 3)
        self.assertEqual(sc('a>b>c', 3, 1), 3)       # B included
        self.assertEqual(sc('a>b>c', 2, 1), 1)       # E included
        self.assertIsNone(sc('abc', 2, 0))
        self.assertEqual(sc('a>b>c', 0, 4), 1)       # forwards, the lowest
        for b, e in ((5, 0), (4, -1), (-1, 4), (0, 5)):
            with self.assertRaises(K.Refusal):
                sc('a>b>c', b, e)

    def test_step3d_lock(self):
        # as_class_with_lock (INTERPOLATED from kappa2 LOADER.ESP:133-153):
        # :lock has :unlock as its alternative, so backtracking into it
        # unlocks; locks nest (OURS: a count)
        ts, failed = espc.compile_text('''class lock_driver has
nature as_class_with_lock;
:held(C) :- :lock(C), :locked(C);
:failed_after(C) :- :lock(C), fail;
:nested(C,N) :- :lock(C), :lock(C), :unlock(C), :locked(C), N = C!lock_count;
end.''', 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib)
        cid = 'simpos##lock_driver'
        c = K.ClassRef(cid)

        def sols(sel, *args):
            m.reset()
            return [[K.resolve(a) for a in args] for _ in m.solve_send(c, sel, list(args) + [c])]
        self.assertEqual(len(sols('held')), 1)
        self.assertEqual(sols('locked'), [])        # held/1's lock undone on backtracking
        self.assertEqual(sols('failed_after'), [])
        self.assertEqual(sols('locked'), [])
        self.assertEqual(sols('nested', K.Var())[0], [1])
        # with_lock, the instance form, brackets fep_device_table's methods
        # (:lock first, a last-call :unlock): add_at/5 now runs to a solution
        m = self.m
        m.reset()
        t = K.make_instance(m, 'pimfep##fep_device_table')
        # (its arguments bound since F6-47, 2026-12-20: they go into a heap
        # vector, which takes no unbound variable)
        regs = [0, 1, 2, 3, t]
        self.assertTrue(any(True for _ in m.solve_send(t, 'add_at', regs)))
        m.reset()
        t = K.make_instance(m, 'pimfep##fep_device_table')
        self.assertTrue(any(True for _ in m.solve_send(t, 'lock', [t])))
        self.assertTrue(any(True for _ in m.solve_send(t, 'locked', [t])))
        # backtracking into an instance's :lock unlocks it (the alternative
        # clause, INFERENCE from the class form): exhaust lock/1, then the
        # table is no longer locked
        m.reset()
        t = K.make_instance(m, 'pimfep##fep_device_table')
        self.assertEqual(sum(1 for _ in m.solve_send(t, 'lock', [t])), 1)
        self.assertFalse(any(True for _ in m.solve_send(t, 'locked', [t])))

    def test_step3d_message(self):
        # as_message and message (INTERPOLATED from TR-056 p.12 and TM-100
        # Fig. 3.7): pimscsi##cmt, whose natures include simpos##message,
        # keeps a sender and a body
        m = self.m
        msg = K.make_instance(m, 'pimscsi##cmt')
        self.assertEqual(len(self.send(msg, 'set_sender', K.Atom('reply_channel'))), 1)
        self.assertEqual(repr(self.send(msg, 'get_sender', K.Var())), '[[reply_channel]]')
        self.assertEqual(len(self.send(msg, 'set_content', 42)), 1)
        self.assertEqual(repr(self.send(msg, 'get_content', K.Var())), '[[42]]')

    def test_step3d_window_and_timer(self):
        # pmacs_window (minimal): the window and its standard_editor point
        # at each other; the window protocol is not stood in
        m = self.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##pmacs_window', 'create', [K.NIL, K.Var()])
        w = r[1]
        (e,) = self.send(w, 'get_editor', K.Var())
        self.assertEqual(self.send(e[0], 'get_window', K.Var()), [[w]])
        cause, detail = self.refusal(m, 'pimfep##pimfep_message_log', 'class', 'dump_log/1')
        # step 3f: activate/1 is stood in; the text output (window.md
        # §2.4, putl/2) was not.  Window M4 stood in putl/2; its input,
        # getl/2, was not.  MENDELS (2026-11-27) stood in getl/2: dump_log/1
        # now waits in it for a key, on the window's input stream, and the
        # census process cannot be resumed
        self.assertIn('process suspend/2 on {stream,<simpos##stream>}', detail)
        # trace and network_listener_buffer: the pimfep callers run to a
        # solution (no tracer: OURS).  common_network's callers are
        # covered by test_fep_census only
        for cid, sel in (('pimfep##simpos_user_device', 'trace_string_io'),
                         ('pimfep##pimos_login_requester', 'buffer')):
            o = K.make_instance(m, cid)
            n = 1 if sel == 'trace_string_io' else 2
            regs = [K.Var() for _ in range(n - 1)] + [o]
            m.reset()
            self.assertTrue(any(True for _ in m.solve_send(o, sel, regs)), cid)

    def test_step3e_node_and_editor(self):
        # network_node_name (INTERPOLATED): both selectors give the one
        # name, OURS "psi"; fep_node_table's initiate/1 stores it
        m = self.m
        for sel in ('get_my_node', 'node_name'):
            m.reset()
            self.assertEqual(repr(K.call_class_method(m, 'simpos##network_node_name', sel, [K.Var()])),
                             "[[string#'psi']]", sel)
        o = K.make_instance(m, 'pimfep##fep_node_table')
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(o, 'initiate', [o])))
        # pmacs_window's {editor, Class} option (step 3e): pimos_window's
        # create_pimos_window/3 makes a window whose editor is a
        # pimos_window_editor, and sets its activity slot to 1; without
        # the option the editor is a standard_editor and activity 0
        m.reset()
        (r,) = K.call_class_method(m, 'pimfep##pimos_window', 'create_pimos_window', [K.Var(), K.Var()])
        w = r[1]
        co = m.lib.build(w.cid)
        s = {e.name: v for e, v in zip(co.instance_slots, w.slots)}
        self.assertEqual((s['editor'].cid, s['activity']), ('pimfep##pimos_window_editor', 1))
        self.assertEqual(self.send(s['editor'], 'get_window', K.Var()), [[w]])
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##pmacs_window', 'create', [K.Var(), K.Var()])
        co = m.lib.build(r[1].cid)
        s = {e.name: v for e, v in zip(co.instance_slots, r[1].slots)}
        self.assertEqual((s['editor'].cid, s['activity']), ('simpos##standard_editor', 0))

    def test_step3e_as_program(self):
        # as_program, PRINTED (TM-100 Fig. 3.3), with process's
        # add_program/2, remove_program/2, no_program/1 and die/1
        # (INTERPOLATED from it and TM-100 p11's prose)
        m = self.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##as_program', 'create', [K.Var()])
        prog = r[0]
        self.assertEqual(prog.cid, 'simpos##as_program')
        (s,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        proc = s[0]
        co = m.lib.build('simpos##process')
        k_status = m.lib.slot_number(co, 'instance', 'status')
        stack = proc.slots[m.lib.slot_number(co, 'instance', 'invocation_stack')]

        def contents():
            (c,) = self.send(stack, 'get_contents', K.Var())
            return repr(c[0])
        # the machine's one process is shared with the other tests: its
        # status and stack are put back whatever happens here
        saved = proc.slots[k_status]
        try:
            proc.slots[k_status] = K.Atom('ready')
            self.assertEqual(len(self.send(prog, 'assign')), 1)
            self.assertEqual((contents(), proc.slots[k_status]), ('[<simpos##as_program>]', K.Atom('ready')))
            # resign_core pops and leaves the process alive; resign on the
            # root program pops and kills it ("nil(=dead)")
            self.assertEqual(len(self.send(prog, 'resign_core')), 1)
            self.assertEqual((contents(), proc.slots[k_status]), ('[]', K.Atom('ready')))
            self.assertEqual(len(self.send(prog, 'invoke')), 1)
            self.assertEqual((contents(), proc.slots[k_status]), ('[]', K.Atom('nil')))
        finally:
            proc.slots[k_status] = saved
            self.send(stack, 'clear')
        # a held class inherits create/2: an instance of itself
        (r,) = K.call_class_method(m, 'pimfep##pimos_timer', 'create', [K.Var()])
        self.assertEqual(r[0].cid, 'pimfep##pimos_timer')
        # a demon-only combination with a stand-in ancestor stays SIMPOS:
        # the stand-in is part of the lost class (kl0, step 3e).  The
        # witness was pimos_window_editor carriage_return/1 until window
        # M4 gave standard_editor a carriage_return/1 primary (INFERENCE,
        # standard_editor.esp); simpos_user_device exit/1 is another
        cause, detail = self.refusal(m, 'pimfep##simpos_user_device', 'instance', 'exit/1')
        self.assertEqual(cause, 'simpos')
        self.assertIn('no primary in the held classes; stand-in ancestors simpos##as_program', detail)

    def test_fep_census(self):
        # kl0's census of pimfep and pimscsi (stand-ins loaded), 2026-11-24.
        # Before slot initialisation by code ran: 1,215 methods, 486
        # success, 50 failure, 679 refused (195 'slot init by code').
        # After it: 1,228, 501, 50, 677.  After the string built-ins
        # (blt 0b, 1c, 23, 2b), :refute and tag_catch: 515 success (14
        # methods that stopped at new_string/3), 51 failure (packet32
        # is_used/1, no longer refused), 662 refused.  After step 3c's
        # stand-ins (channel, list_index, hash_index, process create/3 and
        # the rest, standard_editor): 1,229 (pimos_window_editor's
        # get_window/2 is now a method), 605 success, 63 failure (12 that
        # refused now fail on an empty index or queue), 561 refused.  After
        # step 3c's rows (blt 01 integer, 06 stack_vector, 10, 16, 32, 33,
        # 40, 5c, 68) and the HELD-SOURCE classes: 607 success (packet and
        # packet32 get_message/2 through substring/4), 101 failure (38 that
        # refused now fail: the census's unbound arguments meet integer/1
        # or stack_vector/2, which fail on them), 521 refused.  Step 3d's
        # rows (blt 6e, 34, pmi b0, b4) left the totals alone (93 refused
        # methods stop later).  Step 3d's ten INTERPOLATED stand-ins
        # (as_class_with_lock, with_lock, as_message, message, trace,
        # common_network, network_listener_buffer, alarm_watch, time,
        # pmacs_window): 1,265 (36 inherited lock/unlock/locked methods,
        # 32 success, 4 locked/1 failure), 665 success (26 that refused),
        # 113 failure (8 that refused: tables empty after lock/1), 487
        # refused; no method moved out of success.  Step 3e's pmi ca: 666
        # success (remote_pimfep_executor check_status/3), 486 refused; 22
        # more refused methods stop later.  Step 3e's blt f2: 667 success
        # (pimos_window_editor abort_getl/1, cmt show_status/1), 120
        # failure (6 that refused), 478 refused; pimos_remote_login_
        # socket_table locked/1 moved from success to failure: add_at/3,
        # which runs before it, used to refuse at f2 with the table still
        # locked, and now fails and unlocks it (locked/1 fails on a fresh
        # machine with or without f2, like the other tables' locked/1).
        # Step 3e's PRINTED as_program, process's interpolated program
        # stack, and kl0's rule that a missing primary under a stand-in
        # ancestor stays SIMPOS: 1,403 methods (138 inherited: create/2,
        # assign/1, invoke/1, resign/1, resign_core/1: create/2 in 26 classes, the others in 28),
        # 782 success (109 of the new ones, and 6 create methods that
        # stopped at create/2), 121 failure (pimos_timer resign_core/1 on
        # the shared process's empty stack), 500 refused; no method left
        # success.  Step 3e's rows blt 9a/9b, pmi b1/b5/b6/b7, blt 50/51/
        # 54/55 and R != A for blt 40/49: 784 success (pimfep_message_log
        # log/2, cmt make_CDB/3), 123 failure (as_pimos_string_io_device
        # and pimos_remote_login_replier io/5, which refused at b1), 496
        # refused (32 more stop later); no method left success.  Step
        # 3e's census outcome 'exception': the 16 sends of
        # :raise(#undefined_method, ...) (scsi_low_if's class reset/
        # initialize/shutdown, unless overridden) leave refused, 480 refused.
        # The 139 sends to an integer still holding its slot's template
        # constant are refused as 'receiver a slot constant', not 'receiver
        # not an object' (14 remain: atoms none, nil).
        # Step 3e's stand-ins network_node_name and pmacs_window's
        # {editor, Class} option and activity slot: 787 success
        # (fep_node_table initiate/1, local_node_name/2, pimos_window
        # create_pimos_window/3), 477 refused (13 more stop later); no
        # method left success.  2026-11-25: blt 19 V != N witnessed
        # (FMT_CONV.ESP:13-16): packet32 initiate/1 goes on from its
        # new_heap_vector and runs into the step limit (476 refused).
        # 2026-11-25: strings unify by storage only (no row moves: the
        # census's arguments are unbound) and string/3 is a type test
        # that fails on a non-string: 33 methods leave refused (30 to
        # failure, 3 to success), 6 stop later (3 at a missing opcode, 3
        # at a slot constant), and pimos_file resign_core/1 leaves success
        # (a census order effect: alone, on a fresh machine, it fails
        # before and after).
        # 2026-11-25, step 3f: the library (assign/1, check_info/3,
        # get_class_object/3) and symbolizer enter_atom/3 models: 11
        # refused methods stop later, remote_stream create_to_fep/3 leaves
        # refused for success, create_from_fep/4 stops at an unbound
        # receiver; none leaves success.
        # 2026-11-25, step 3f: pmacs_window's geometry, title, font and
        # display methods (INTERPOLATED): 17 new methods, inherited by
        # pimos_window, all succeed; 3 pimfep_message_log rows stop later.
        rows = K.census_fep(K.fep_machine())
        out = {}
        for r in rows:
            out[r[3]] = out.get(r[3], 0) + 1
        # 2026-11-25, step 3g: pmi c6/ce/c3/c1/ff witnessed (RDMSOPE.ESP,
        # p_MAIN.esp, receiver.esp): 808 / 163 / 432 (login_server
        # device_abort/1 succeeds, checked alone; nine pimscsi methods fail
        # on the census's unbound first argument, as in the recipe census)
        # 2026-11-25, step 3h: pmi 34/35 witnessed (receiver.esp:669, :680):
        # 808 / 165 / 430.  Two rows leave refused for failure, both on the
        # census's unbound arguments (net_spawn_user take_ip_address/3 in
        # the e_string stand-in, scsi receive_command/3 at check_argument's
        # `string` clause, blt 0b on an unbound); two scsi_device rows stop
        # later, at an unbound receiver.  Not progress
        # step 3h: blt e1 witnessed (p_what.esp:88, g_window.esp:147):
        # 808 / 165 / 430 -> 809 / 165 / 429.  pimos_fep_initiation_table
        # set_scsi_init_list/2 succeeds (checked alone: the census's unbound
        # list becomes four non-integers, each stored as nil; unbound
        # probing, not progress); six rows stop later
        # step 3h: process:children/2 (INTERPOLATED): pimos_scsi_front_end
        # exit/1 succeeds (809 -> 810, 429 -> 428).  Checked alone: on the
        # census's front end fep_type is the template constant 0 (create/6
        # writes it, @50), so the shutdown branch is skipped, and the
        # census's process has no children.  A census artifact, not progress
        # step 3i: every row from freshly generated class objects (kl0
        # census_of; test_step3i_census_order): 810 / 165 / 428 -> 757 /
        # 219 / 427.  70 rows move, all order effects (each checked alone
        # on a new machine, psi/readme/espc_steps_3g-3i.md "Step 3i"): 54 resign/1 and
        # resign_core/1 rows fail on the row's own empty program stack;
        # two locked/1 fail unlocked; pseudo_scsi shutdown/1 and three
        # remote_login_replier rows refuse; create_socket/9 fails (no
        # program on its process's stack); four pimfep_message_log rows
        # succeed on the empty log (`none`), not progress
        # step 3i: pmi 3b and 6c witnessed (LOADER.ESP:118-126,
        # RDMSOPE.ESP:285-291): 757 / 219 / 427 -> 759 / 219 / 425.  The
        # five pseudo_scsi rows that stopped at 6c @13d run into local
        # command/2 (a c6 entry): command/2 and command_with_hook/2 succeed
        # (the census's unbound first argument takes clause 1,
        # `command([], _)`; unbound probing, not progress); send_data/4,
        # receive_data/4 and receive_command/3 stop at the unprinted
        # as_resource assigned/1
        # step 3i: blt 00 and e0 witnessed (g_window.esp:148, bar2_h.esp:135,
        # as_pred.esp:419-422): 759 / 219 / 425 -> 759 / 221 / 423.  cmt
        # and scsi transfer/6 go from blt e0 (scsi_communicator
        # include_item_1/3 @26b) to failure: the census's unbound item is
        # neither an integer nor an atom (unbound probing, not progress)
        # step 3i: pmi c8 witnessed (HLCSESITTK.ESP:408-424): 759 / 221 / 423
        # -> 763 / 221 / 419.  The four expand/7 (scsi_fep_macro,
        # scsi_macro, pseudo_scsi_macro, scsi_macro_core) succeed: the
        # census's unbound first argument takes c8's try chain and the
        # first clause's get_constant binds it (unbound probing, not
        # progress)
        # step 3i: blt 1a new_stack_vector (mcd.esp:112-116, KP_BFMOM.ESP:
        # 181-185): 763 / 221 / 419 -> 768 / 221 / 414.  melt_arguments/2
        # (cmt, scsi, scsi_communicator) and melt_method/3 (cmt, scsi)
        # succeed: valid_size is its template slot constant 0, so the
        # melted vector is {} (a census artifact, not progress);
        # scsi_communicator melt_method/3 stops at get_content/2, not in
        # the class
        # step 3i: pmi c9's first target is [] only (cts_post.esp:18-21):
        # 768 / 221 / 414 -> 767 / 221 / 415.  scsi shutdown/1 no longer
        # succeeds: scsi_low_if local check_status/3 @115 sent the atom
        # handler_dead to its nil target (@121 `d2`, past the get_nil @120);
        # it now takes the other target @125 and raises (scsi_error
        # raise/5, not held).  The success was the c9 fault, not progress
        # step 3j (psi/readme/boot_route.md "Step 3j"): 1,420 -> 1,466 rows: 46
        # inherited stand-in methods are new rows (as_program
        # entry_of_invoke/2 in 28 classes, all success; as_resource
        # assign/1, assigned/1 and resign/1 in 6, 6 success and 12
        # failure), none held.  Of the 1,420 held rows, 16 change: the 11
        # device creators' activate/2 pass status/3, entry_of_invoke/2 and
        # the context and stop at the ready queue, which the census's boot
        # process has not made (`add/2 to 0`, a slot constant), and the 5
        # pseudo_scsi rows pass assigned/1 (it fails: nothing assigned)
        # and stop at class_object of 1900544 on the not_assigned path.
        # Not progress: the held rows' outcomes are unchanged (767 / 221 /
        # 415 over the 1,420)
        # step 3l: simpos_user create/4 now fails at identify/4 (no user is
        # registered in a census row: the registry is a class slot, which
        # the census drops), where it was refused: not progress.  801 /
        # 234 / 414.  Step 3l, the window stand-ins: pimos_fep_superviser
        # log_size_input_window/2 makes its window (OURS) and succeeds; the
        # login requester's three rows move to get_number/2 on its
        # process's context, unset in a census row.  802 / 234 / 413
        # step 3m (row by row against 167ea83d): 1,466 -> 1,468 rows, the
        # message stand-in's create/2 inherited by pimscsi cmt and scsi
        # (nature simpos##message), both success: artifacts, not held.
        # Two held rows change outcome, refused -> success, both past
        # class_object/2 (kl0 dispatch, INTERPOLATED): replier io/4 and
        # scsi_handler exit/1.  Six rows move their stop.  806 / 234 / 411
        # step 3n (row by row against 2eda555c): 15 rows change.  Real:
        # pimos_scsi_front_end create/6 refused -> success (abort_handler,
        # set_area_limit_execution/7, set_package/2, grant_stream/2 stood
        # in, the path of the bridged run).  blt 0d object/3 rowed
        # (INFERENCE): its 10 rows go on, 3 to success (remote_stream
        # set_keepalive_option/1, scsi_handler class_deletion_hook/1,
        # scsi_load_test close/1) and 1 to failure (set_receive_timer/2);
        # traced, object/3 meets only a slot's initial value in these rows
        # (the atoms none and nil, or a census slot constant) and fails
        # on it: census artifacts, not progress; the other 6 go on to the
        # next stop.
        # monogyny_list_index stood in: simpos_user identify/4, regist/4
        # and setup_process/4 refused -> failure (identify/4: no user in a
        # census row's empty index; regist/4 and so setup_process/4 fail
        # too, the cause not traced).  exterminate_fep/1 moves to the
        # census's missing ready queue (exterminate/1 stood in).
        # 810 / 238 / 403
        # window M4/M6 (row by row against the branch's base 9031ff05,
        # 2026-11-25): 1,468 -> 1,483 rows, all 15 new rows inherited
        # from stand-ins, no row removed, no held row changes outcome:
        # with_lock's lock_with_hook/1 and unlock_with_hook/1 in the
        # three device tables (6, success); pmacs_window's new methods in
        # pimos_window: get_interpreter/2, has_been_reshaped/1,
        # selected/1, deselect_window/1, status_name/3 success,
        # contains/3 failure (no pane), input_data/2, typed/2, putl/2
        # refused (a census instance has no interpreter: slot constant).
        # pimos_window activate/1, show/1, flash/1 stay success (a window
        # not made by create/3 is not drawn, pmacs_window.esp open/1).
        # The editor's set_font/4 moves its stop from opcode blt 69 to
        # not_equal_string on the census's unbound font name.
        # 821 / 239 / 406
        # window M7's rest (2026-11-26): 1,483 -> 1,485 rows, pmacs_window's
        # set_permission/2 and has_been_selected/1 inherited by
        # pimos_window, both success; no other row changes.  823 / 239 / 406
        # window M9 (2026-11-26): pimfep superviser error_mode_menu/2
        # refused -> success (its held create_error_mode_menu/1 reaches
        # the new standard_choice_window stand-in; before, the class was
        # missing); rows unchanged.  824 / 239 / 405
        # window M10 (row by row against f825683e's stand-ins, 2026-11-26):
        # 1,485 -> 1,520 rows (1,521 below), all 35 new rows inherited from stand-ins, no
        # row removed, no held row changes outcome.  pimos_window gets 8 of
        # pmacs_window's new methods: clear_echo_area/1, echo/2, kill/1
        # success; current_buffer/2, menu_chosen/2, refresh/1,
        # right_click/3, set_input_buffer/2 refused at the census window's
        # unset interpreter (slot constant).  pimos_window_editor gets 27 of
        # standard_editor's: abort/1, control_x/3, exit/1, save_all_files/1,
        # show_menu/1 success; read_file/4 refused (unbound pathname); the
        # other 21 refused at the census editor's unset window (slot
        # constant).  The held select_buffer/4 moves its stop from
        # editor_text_buffer get_buffer_instance/3 (now stood in) to
        # set_input_buffer/2 on that unset window.  832 / 239 / 432.
        # Then set_input_position/1 (cal_pmacs run/4) inherited by
        # pimos_window, success: 1,521 rows, 833 / 239 / 432
        # The Pmacs reconstruction (2026-11-27, docs/simpos/subsystems/
        # pmacs.md; row by row against 07eb6448's stand-ins): 1,521 ->
        # 1,551 rows, all 30 new rows inherited, no row removed, no row
        # changes outcome.  pimos_window gets 9 of pmacs_window's new
        # methods: get_activate_window_count/2 success; exchange_window/1,
        # mouse_cell/3, split/1, unsplit/1, view_next_screen/1,
        # view_previous_screen/1 failure (one view, no display); left_click/3
        # and read_with_prompt/3 refused at the unset interpreter (slot
        # constant).  pimos_window_editor gets 21 of standard_editor's:
        # escape/3, push_to_yank/3, push_yank/2 success; top_yank/2, yank/1
        # failure (nothing killed); find_file/2, write_file/4 refused
        # (unbound pathname); the other 14 refused at the unset window
        # (slot constant).  837 / 247 / 450.
        # MENDELS (2026-11-27; row by row against 83a23c04): pmacs_window
        # getl/2 is stood in, so pimos_window inherits one row, refused at
        # its unset interpreter (slot constant): 1,552 rows, 837 / 247 /
        # 451.  pimfep_message_log dump_log/1, sorted_log/1 and
        # sorted_log_string/1 now wait in getl/2 (refused 'would suspend',
        # 'simpos' before); scsi reset/1-3 reach a slot constant (refused
        # 'opcode' before: blt 3e freeze and 3f melt are rows now).
        # MENDELS's window mixins (2026-11-27; row by row against 14bfb013):
        # pimos_fep_superviser log_menu/2 succeeds (it refused at
        # standard_temporary_menu create/3, now stood in): 838 / 247 / 450;
        # no other row changes outcome
        # MENDELS's method editor (2026-11-27; row by row against 9e08a35f,
        # stand-ins swapped, the rest the same): 6 new inherited rows, no
        # row changes outcome: pimos_window_editor c:create/4 success,
        # clear_buffer/3 refused (unbound receiver); pimos_window
        # assign_window/1 and resign_window/2 success, set_editor/2 and
        # show_buffer/1 refused at the unset interpreter (slot constant):
        # 1,558 rows, 841 / 247 / 453
        # MENDELS's system window (2026-11-27; row by row against 59939246,
        # stand-ins swapped, the rest the same): 2 new inherited rows, no
        # row changes outcome: pimos_window get_superior/2 success,
        # get_inside_size/3 refused (a top pmacs_window's is not stood in):
        # 1,560 rows, 842 / 247 / 454
        # MENDELS's create step drives (2026-11-28): 1 new inherited row,
        # pimos_window get_mouse_dot_position/3, refused (a top
        # pmacs_window's is not stood in); no row changes outcome: 1,561
        # rows, 842 / 247 / 455.  MENDELS's census-30 gaps (2026-12-01): 1
        # new inherited row, pimos_window get_activity/2, success
        # (pmacs_window.esp's: 0, not on the screen); no row changes
        # outcome: 1,562 rows, 843 / 247 / 455.  P5b step 3 (2026-12-02): 1
        # new inherited row, pimscsi scsi_device put_contents/2 (nature
        # list; standin/list.esp gained it for the CSP), success; no row
        # changes outcome: 1,563 rows, 844 / 247 / 455.  kl1graph (K1,
        # 2026-12-02): 3 new inherited rows, pimos_window set_name/2
        # success, name/2 failure (no name set) and gett/4 refused
        # (pmacs_window.esp's, for kl1graph's program window); no row
        # changes outcome: 1,566 rows, 845 / 248 / 456.  The Librarian step
        # (2026-12-02; row by row against 0d6cbe9f): 4 new inherited rows,
        # expand_definition/5 of pimfep scsi_fep_macro and pimscsi
        # scsi_macro, pseudo_scsi_macro, scsi_macro_core (nature
        # esp_macro_expander, now a stand-in), refused (unbound argument);
        # 3 rows refused -> failure: pimscsi cmt and scsi userif/3 (process
        # throwing_hook/7 now stood in), packet32 set_message/2 (blt 0c
        # list/1 now a row): 1,570 rows, 845 / 251 / 457.  P1 (2026-12-03;
        # row by row against bd2704f8): 1 new inherited row,
        # pimos_window_editor written/3 (standard_editor's echo of a save,
        # now a method), failure: 1,571 rows, 845 / 252 / 457.  CHAL
        # (2026-12-08; row by row against aae9fed4): 8 new inherited rows,
        # pimos_window's from the pmacs_window stand-in's new methods:
        # get/set_parsing_operator/2 and clear_buffer/1 success; putb/3,
        # putc/2, putf/3, putl/1, putt/2 refused (unbound arguments, no
        # interpreter); no row changes outcome: 1,579 rows, 848 / 252 / 462.
        # txtstrct (2026-12-08): 5 new inherited rows, pimos_window's
        # putf/2 (pmacs_window) and pimos_window_editor's goto_end/1,
        # delete_character_forward/1, delete_character_backward/1,
        # kill_line_forward/1 (standard_editor), refused (no buffer in
        # the census); the totals move by those 5 only (not compared row
        # by row): 1,584 rows, 848 / 252 / 467.  KNOV (2026-12-09; row by
        # row against 65d39f73): 8 new inherited rows, pimos_window's
        # gett/2, getc/2, putt/4 refused (unbound arguments, no key),
        # unquote_atom/1 and expose/1 success (pmacs_window), pimscsi
        # scsi_device's in/2 and get_at/3 failure (empty list), stick_tap/2
        # success (list); 1 row success -> refused: pimos_window
        # set_input_position/1 now reads the editor's point (no buffer in
        # this census; success with the recipes): 1,592 rows, 850 / 254 / 471.
        # Utter (2026-12-09; row by row against 2ab4c87a): 4 new inherited
        # rows, pimos_window's create_with_input/4, /5, background/2 and
        # set_label_font/2 (pmacs_window), success; 2 rows refused ->
        # success: pimscsi scsi and cmt version/3 (pmi 28 get_integer_word
        # now a row); pseudo_scsi_log_dump dump/1 still refused, now at the
        # process stand-in's standard_output/2 with no stream given (was:
        # the method not stood in): 1,596 rows, 856 / 254 / 469
        # Utter's less_than with an unbound operand (2026-12-09, row by row
        # against the tree before it, variable names normalised; TM-388
        # p.68, PRINTED): 13 rows refused ('unbound argument', not_less_than
        # on an unbound and 0 or 3) -> failure: pimscsi cmt and scsi
        # create/3, create/4, send_data/4, receive_data/4, request/4;
        # scsi_common_if create/3, create/4; packet set_size/2: 856 / 267 / 456
        # GRAPE (fuzclust, 2026-12-09; row by row against 30397203): one new
        # row, pimos_window_editor's inherited standard_editor
        # word_processor_mode/2, failure (integer/1 on the census's unbound
        # mode); nothing else: 1,597, 856 / 268 / 456
        # GOG (2026-12-10; row by row against 64ef1b76): 3 new inherited
        # rows, all refused, nothing else: pimos_window get_text_window/2
        # (pmacs_window, a top window: not stood in), pimos_window_editor
        # execute_command/2 and recenter/1 (standard_editor, a slot
        # constant): 1,600, 856 / 268 / 459
        # PAPYRUS (2026-12-10): 4 new inherited rows of pimos_window, all
        # success, nothing else: pmacs_window get_label_height/2,
        # set_echo_font/2, get_unparsing_operator/2, set_unparsing_operator/2
        # (stood in for papyrus): 1,604, 860 / 268 / 459
        # F6 fifth milestone (owner decision 2026-12-10, kl0.py: a
        # non-number operand of blt 40-49 traps illegal_input, W16 2, as the
        # held syspsi words; row by row against the tree before it): 1 row
        # refused ('unbound argument') -> exception: pimscsi scsi_handler
        # release_TMSG/2 (subtract on the census's unbound argument).  With
        # GOG's 3 rows (measured on the merged tree): 1,600, 856 / 268 / 458,
        # exception 17.  With PAPYRUS's 4 rows (merged tree, row by row
        # against master f695f4ad's kl0.py: the same 1 row): 1,604,
        # 860 / 268 / 458, exception 17
        # EUODHILOS (2026-12-10; row by row against e6efcefe, variable
        # names normalised): one row changed, none new: remote_pimfep_
        # executor message/3, refused at messenger show/2 (class not
        # loaded) -> failure past the new stand-in.  On the tree merged
        # with master 220bcd2c: 1,604, 860 / 269 / 457, exception 17
        # the shell and debugger (2026-12-10; row by row against master
        # 220bcd2c): 28 new inherited rows, all as_program get_arguments/2,
        # success; nothing else: 1,632, 888 / 268 / 458
        # Pmacs's documented features and M-x catalogue_and_save
        # (2026-12-11; row by row against master df033175): 50 new
        # inherited rows (48 standard_editor methods on pimos_window_editor,
        # pmacs_window's set_text_cells/3 and show_hidden_view/1 on
        # pimos_window), none gone, none changed: success +3
        # (put_whiteboard/2, romaji_mode/1, word_processor_mode/1), failure
        # +4 (whiteboard/2, from_whiteboard/1, set_text_cells/3,
        # show_hidden_view/1), refused +43, every one at the census's slot
        # constants (window or interpreter unset): 1,682, 891 / 273 / 500
        # CAL in ESP (2026-12-10, re-observed on master 795c71ae's tree, row
        # by row against master's stand-ins): 2 new inherited rows, nothing
        # else: pimos_window read/2 (pmacs_window, a slot-constant
        # original_buffer) and pimos_window_editor move_to_input_position/1
        # (standard_editor, get_interpreter/2 to a slot constant), both
        # refused: 1,684, 891 / 273 / 502
        # Pmacs's kana-kanji conversion (2026-12-12; the census's rows
        # listed): 1 new inherited row, nothing else: pimos_window_editor
        # convert_region/1 (standard_editor), refused at get_interpreter/2
        # to a slot constant: 1,685, 891 / 273 / 503
        # live fault (g) (2026-12-14): 1 new inherited row, nothing else:
        # pimos_window_editor buffer_pool/2 (standard_editor, OURS: the
        # system's pool), success: 1,686, 892 / 273 / 503
        # the whiteboard (2026-12-14): success -1, failure +1: the editor's
        # class put_whiteboard/2 now writes the coordinator's whiteboard,
        # whose write/2 refuses the census's unbound argument (DERIVED,
        # dmenu.esp:862); row by row against origin/master 841191de's
        # stand-ins (2026-12-15): pimfep##pimos_window_editor's row only,
        # nothing else: 1,685, 890 / 274 / 503
        # merged with master 36fbf0d3: both, 1,686, 891 / 274 / 503
        # CIL follow-ups (2026-12-16; the census's rows listed): 5 new rows
        # inherited by pimos_window from pmacs_window, nothing else:
        # set_key_assign/4, get_insert_code/2, input_window/2,
        # change_input_window/2 success, get1/2 refused (a slot constant):
        # 1,691, 895 / 274 / 504
        # Pmacs's further commands (pmacs.md §9.7, 2026-12-26): +55 rows,
        # all pimos_window_editor's inherited methods, no old row changed
        # and the MENDELS method editor's editor_waits/1 (2026-12-27): +1, failure
        # and pmacs_window's set_superior/2 (cbcdss, 2026-12-27): +1, success
        # TXTSTRCT's structure display (2026-12-27; row by row against
        # 249903ec's stand-ins): 1 new row, nothing else:
        # pimos_window_editor stops_on_last_line/1 (standard_editor, OURS),
        # refused (a slot constant): 1,692, 895 / 274 / 505
        # on_backtrack/2 (blt 89, Kappa-II, 2026-12-27; row by row against
        # 5471d881's kl0): pimscsi##cmt receive_command/3 only, refused at
        # that opcode before, now failure
        # EUODHILOS's sheet of thought (2026-12-26, row by row against
        # master 95ab25e5): 3 new rows inherited by pimscsi##scsi_device from
        # list, nothing else: add_after/3, add_before/3, remove_at/3, failure
        # (the census's unbound position is not an integer): 1,694, 895 /
        # 277 / 504
        # KWIC's editor and COGITO's wkm (2026-12-26, row by row against
        # d15b041b): pimfep##pimos_socket_manager inherits
        # as_lasting_resource's assign/1 (success), assigned/1 and resign/1
        # (failure), so pimos_socket_manager_table set_socket/5 refused ->
        # success; pimos_window_editor is_word_processor_mode/1 (failure):
        # 1,698, 897 / 280 / 503
        # LIA-net (2026-12-27; row by row against 5471d881): +10,
        # remote_pimfep_invoker's methods inherited from as_server_program;
        # 8 rows go past a class that was not there (net_spawn_user,
        # remote_stream, sline_fep, the invoker's goal/1): success +4,
        # failure +3, one still refused; none gone
        # gap G1 (2026-12-27, kl0.METHOD_CUT; row by row): pimos_file's and
        # pimos_directory's initiate/1, each `:- !, ..`, fail on the census's
        # empty object and no longer go on into as_pimos_device's: refused
        # (a slot constant) -> failure.  A failed open still reports
        # `error`: as_pimos_device goal/1's second clause (@50-5a, HELD)
        # puts it when initiate/1 fails (the inherited initiate/1 @5f put
        # one more before)
        # and sline_fep goal/1, invoke/1, which LIA-net's classes let past a
        # missing class: success -> failure, the same cut (integrate-2)
        # and its resign_window/1 (GRAPE's talk, 2026-12-27): +1, success
        # the printer system (2026-12-27): +10, as_resource assign/2 (7,
        # refused) and with_lock locked/2 (3, success); as_lasting_resource's
        # own resign/1, so pimos_socket_manager's failure -> success
        # F6-47 (2026-12-20; every changed row listed on cloud/integrate-3,
        # 2026-12-27): 313 rows now stop on the store of an unbound variable,
        # each the census's own argument: success -294, refused -18, failure
        # -1; nothing else changed
        # library get_class_object/3 fails on a class not loaded (PAPYRUS,
        # owner 2026-12-27; every changed row listed): the three rows it
        # refused, nothing else: nise_scsi_fep goal/1, exit/1 and invoke/1
        # (mpsicsp##nise_scsi) refused -> failure (goal/1 and invoke/1 were
        # success on the branch, without gap G1's cut)
        # with_lock locked/2 fails on an object not locked (KWIC's held lock/3,
        # cloud/integrate-3; every changed row listed): the three rows of
        # the printer system's above, success -> failure
        # EUODHILOS (2026-12-28): 1 row more, pmacs_window takes_middle/3, a failure
        self.assertEqual((len(rows), out), (1778, {'success': 614, 'failure': 296, 'refused': 537, 'exception': 330,
                                                   'step limit': 1}))
        eoi = [r[3] for r in rows if r[2] == 'entry_of_invoke/2']
        # 29 since LIA-net (2026-12-27): remote_pimfep_invoker's
        self.assertEqual((len(eoi), set(eoi)), (29, {'success'}))
        # assigned/1 is as_resource's alone (assign/1 is as_program's too);
        # 7 since as_lasting_resource (pimos_socket_manager, 2026-12-26)
        self.assertEqual(sorted(r[3] for r in rows if r[2] == 'assigned/1'), ['failure'] * 7)
        # slot constants 154 -> 157 in step 3l: the login requester's three
        # rows (get_number/2 to its process's unset context); 157 -> 154 in
        # window M0: font create/3 now reads its file, and the census mounts
        # no file system, so those three rows stop earlier, at directory
        # retrieve/3 (a stop of the census machine, not of the route);
        # 154 -> 158 in window M4: pimos_window input_data/2, typed/2,
        # putl/2 (new rows) and the editor's carriage_return/1 (was
        # 'simpos', now get_interpreter/2 to the census window's unset
        # editor slot) stop at the census's slot constants; 158 -> 185 in
        # window M10: the 26 new rows above and select_buffer/4; 185 -> 201
        # in the Pmacs reconstruction: the 16 slot-constant rows above;
        # 201 -> 205 for MENDELS: pimos_window getl/2 and scsi reset/1-3;
        # 205 -> 207 for MENDELS's method editor: pimos_window set_editor/2
        # and show_buffer/1 (new rows); 208 for kl1graph (K1, 2026-12-02):
        # pimos_window gett/4 (a new row); 209 for the Librarian step
        # (2026-12-02): pimscsi cmt out/2 gets past blt 0c (list/1, a row
        # now) to the census's slot constant; 212 for CHAL (2026-12-08):
        # pimos_window putc/2, putl/1, putt/2 (new rows, the pmacs_window
        # stand-in's; no interpreter in the census); 216 for txtstrct
        # (2026-12-08): 4 of its 5 new rows (pmacs_window putf/2,
        # standard_editor's new editor methods); 219 for KNOV (2026-12-09):
        # pimos_window gett/2 and getc/2 (new rows) and
        # set_input_position/1 (now reads the editor's buffer); 221 for GOG
        # (2026-12-10): pimos_window_editor execute_command/2, recenter/1;
        # 264 for Pmacs's features (2026-12-11): the 43 refused new rows above
        # 266 for CAL in ESP: pimos_window read/2,
        # pimos_window_editor move_to_input_position/1; 267 for Pmacs's
        # kana-kanji conversion (2026-12-12): pimos_window_editor
        # convert_region/1
        # 268 since CIL's get1/2 (2026-12-16, pimos_window: buffer/2 to a
        # slot constant)
        # LIA-net (2026-12-27): 3 more, remote_pimfep_invoker's
        # 321 since gap G1: the two initiate/1 rows above
        # 325 before F6-47 (2026-12-20): 15 of its rows above stop at a store
        # before it
        self.assertEqual(sum(1 for r in rows if r[4] == 'receiver a slot constant'), 310)
        self.assertEqual(sorted(r[2] for r in rows if r[0] == 'pimfep##pimos_login_requester'
                                and 'no file system is mounted' in r[5]),
                         ['goal/1', 'initiate/1', 'invoke/1'])
        self.assertNotIn('simpos##process:status/3', {K.simpos_target(r[5]) for r in rows})
        self.assertNotIn('slot init by code', {r[4] for r in rows})

    def test_step3f_census_recipes(self):
        # step 3f: receivers made by their held creators (kl0 RECIPES, OURS)
        m = K.fep_machine()
        # pimos_timer create_timer/9 stopped before activate/2: the device
        # has the two streams its creator made with stream/2 and the output
        # stream the recipe passed; device_id is REQUEST_ID, the A3 the
        # recipe passes since step 3g (unbound before)
        dev = K.RECIPES['pimfep##pimos_timer'](m)
        co = m.lib.build(dev.cid)
        s = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
        self.assertEqual([getattr(s[n], 'cid', s[n]) for n in
                          ('input_stream', 'output_stream', 'creation_status_stream')],
                         ['simpos##stream'] * 3)
        self.assertIsNot(s['input_stream'], s['creation_status_stream'])
        self.assertEqual(s['device_id'], K.REQUEST_ID)
        # pimos_file (step 3g): the stream is the output stream (A1, as
        # read_open/10 shifts the message), the open mode `read`, the id 16
        f = K.RECIPES['pimfep##pimos_file'](m)
        co = m.lib.build(f.cid)
        s = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, f.slots)}
        self.assertEqual((s['output_stream'].cid, s['open_mode'], s['device_id']),
                         ('simpos##stream', K.Atom('read'), 16))
        # the window's editor points back at it
        ed = K.RECIPES['pimfep##pimos_window_editor'](m)
        self.assertEqual(ed.cid, 'pimfep##pimos_window_editor')
        # remote_pimfep_executor through :new, so its after-demon on new/2
        # copies the class slot socket into accept: that slot's own
        # template constant, a string (one template constant for another)
        ex = K.RECIPES['pimfep##remote_pimfep_executor'](m)
        co = m.lib.build(ex.cid)
        s = {e.name: K.deref(v) for e, v in zip(co.instance_slots, ex.slots)}
        self.assertIsInstance(s['accept'], K.Str)
        self.assertEqual(s['accept'].text, 'pimos_scsi_fep_control')
        self.assertEqual(s['time'], 10)
        rows = K.census_fep(K.fep_machine(), recipes=K.RECIPES)
        by = {(r[0].split('##')[1], r[1], r[2]): r[3:] for r in rows}
        out = {}
        for r in rows:
            out[r[3]] = out.get(r[3], 0) + 1
        # step 3g: the requests (REQUEST_ID and the command's code) and
        # pimos_file's corrected recipe: 809 / 154 / 440 -> 829 / 152 / 422;
        # 10 editor replies reach the unset window process (slot
        # constants 86 -> 96)
        # step 3g: pmi c6/ce/c3/c1/ff and tables cd03/cd04 witnessed: 829 /
        # 152 / 422 -> 831 / 161 / 411.  The two successes (login_server
        # device_abort/1, abort_string_io/2) were checked alone on a fresh
        # machine; the nine failures (pimscsi cmt, scsi, scsi_communicator
        # check_argument/2, low_if/2, send_request/5, receive_request/5)
        # are not progress.  Step 3h traced the six low_if/send_request/
        # receive_request rows (test_step3h_scsi_mode): initiator methods
        # on a receiver in target mode (lun 0, an integer), held behaviour
        # step 3h: pmi 34/35 witnessed: 831 / 163 / 409 (the same four rows
        # as the plain census move)
        # step 3h: blt e1 witnessed: 831 / 163 / 409 -> 832 / 163 / 408 (the
        # same seven rows as the plain census)
        # step 3h: process:children/2: the same row, 833 / 163 / 407.
        # step 3h: pimos_tcpip_socket's recipe: 836 / 164 / 403, slot
        # constants 96 -> 93.  attention/1, bind/4 and flush/3 succeed
        # (each checked alone: a reply put on the output stream);
        # abort_loop/1 fails (try_to_see/2 on the empty input stream);
        # loop_main/1 waits in see/2 ('would suspend')
        # step 3i: every row from freshly generated class objects: 836 /
        # 164 / 403 -> 782 / 220 / 401, the same order effects as the
        # plain census (55 resign rows here, two remote_login_replier);
        # slot constants 93 -> 94 (pseudo_scsi_handler send_to_PE/2, which
        # met an earlier row's unbound value before)
        # step 3i: pmi 3b and 6c: the same five pseudo_scsi rows, 784 / 220
        # / 399 (two successes on an unbound argument, not progress); blt 00
        # and e0: the same two transfer/6 rows fail, 784 / 222 / 397; pmi
        # c8: the same four expand/7 succeed, 788 / 222 / 393; blt 1a: the
        # same six melt rows, 793 / 222 / 388; c9 [] only: scsi shutdown/1
        # raises, 792 / 222 / 389
        # step 3j: as in the plain census, 46 stand-in rows added (34
        # success, 12 failure) and 16 held rows changed (11 creators to
        # the missing ready queue, 5 pseudo_scsi past assigned/1): 826 /
        # 234 / 389, slot constants 94 -> 105
        # step 3k (row by row against master b62208d4, each checked alone
        # on a fresh machine): 4 rows change.  pimos_timer get_count/3 and
        # get_date_time/3 succeed (time:now/2, get_count/2 and date_time
        # INTERPOLATED, the reply's integer length word -1 from put_integer
        # sign-extended and stored in the 32-bit string: INFERENCE); the
        # editor's get_position/3 and get_inside_size/3 pass put_integer
        # `ffff` and stop at put/2 on the window's unset output stream (a
        # slot constant, the step 3g artifact).  828 / 234 / 387, slot
        # constants 105 -> 107.  Step 3l: simpos_user create/4 fails at
        # identify/4 (no registry in a census row): 828 / 235 / 386; the
        # window stand-ins, as in test_fep_census: 829 / 235 / 385.  Step
        # 3m: the two artifact rows of test_fep_census (success) and
        # scsi_handler exit/1 refused -> success (class_object/2); the
        # replier's io/4 moves to substring/7 16 -> 32 bits and to
        # set_string_element on an unbound argument.  832 / 235 / 384
        # step 3n (row by row against 2eda555c): 17 rows change: the 15
        # of test_fep_census, the same way, and substring/7 16 <-> 32 bits
        # (INFERENCE): the replier's io/5 refused -> success (a real move:
        # assemble/3 is the path of the bridged run), and the editor's
        # get_title/3 moves to put/2 on the window's unset output stream
        # (a slot constant, the step 3g artifact).  837 / 239 / 375
        # window M4/M6 (row by row against 9031ff05): the 15 new rows of
        # test_fep_census, here with recipes 13 success, contains/3 and
        # putl/2 failure; and two held rows refused -> success, both on
        # the console's path: pimos_window_editor getl/3 (getl_from_buffer
        # on the editor_text_buffer stand-in) and carriage_return/1
        # (standard_editor's primary, INFERENCE).  852 / 241 / 373
        # window M7's rest: + set_permission/2, has_been_selected/1 in
        # pimos_window (success), as in test_fep_census.  Window M9:
        # error_mode_menu/2 refused -> success, as there.  855 / 241 / 372
        # window M10 (row by row against f825683e's stand-ins): the 35 new
        # rows of test_fep_census, here (recipes: a window with an
        # interpreter, an editor with a window) 25 success, 9 failure
        # (backward_character/1, delete_backward_character/1,
        # delete_character/1, forward_character/1, insert/2, kill_line/1,
        # next_line/1, previous_line/1, select_buffer/1: the census
        # window's empty buffer has no character to move over or delete and
        # no other line, insert/2's unbound argument is not inserted, and
        # no buffer is in the pool to select) and
        # read_file/4 refused (unbound pathname); select_buffer/4 moves its
        # stop from get_buffer_instance/3 to put/2 on the window's unset
        # output stream (the step 3g artifact).  No held row changes
        # outcome.  880 / 250 / 373; set_input_position/1 (as in
        # test_fep_census) success: 1,521 rows, 881 / 250 / 373.
        # The Pmacs reconstruction (2026-11-27, row by row): the same 30
        # new rows as test_fep_census, no other row changes: 7 success
        # (clear_input/1, escape/3, get_activate_window_count/2,
        # left_click/3, mark/1, push_to_yank/3, push_yank/2), 18 failure
        # (an empty buffer, one view, nothing killed), 5 refused (the three
        # prompts at the census process's suspend, find_file/2 and
        # write_file/4 at the unbound pathname): 888 / 268 / 378.
        # MENDELS (2026-11-27, row by row): the rows of test_fep_census;
        # pimos_window getl/2 is refused at the census process's suspend:
        # 1,552 rows, 888 / 268 / 379.  MENDELS's window mixins (2026-11-27,
        # row by row against 14bfb013): log_menu/2 succeeds, as in
        # test_fep_census: 889 / 268 / 378.  MENDELS's method editor
        # (2026-11-27, row by row against 9e08a35f): the 6 rows of
        # test_fep_census, here set_editor/2 and show_buffer/1 succeed too
        # (the recipe's window has an interpreter): 1,558 rows, 894 / 268 /
        # 379; no other row changes outcome.  MENDELS's system window
        # (2026-11-27, row by row against 59939246): the 2 rows of
        # test_fep_census, the same outcomes: 1,560 rows, 895 / 268 / 380.
        # MENDELS's create step drives (2026-11-28): test_fep_census's new
        # row, refused here too: 1,561 rows, 895 / 268 / 381.  MENDELS's
        # census-30 gaps (2026-12-01): test_fep_census's new row, success
        # here too: 1,562 rows, 896 / 268 / 381.  P5b step 3 (2026-12-02):
        # test_fep_census's new row, success here too: 1,563, 897 / 268 / 381.
        # kl1graph (K1, 2026-12-02): test_fep_census's 3 new rows, the same
        # outcomes (gett/4 would suspend for a key): 1,566, 898 / 269 / 382
        # The Librarian step (2026-12-02): test_fep_census's 4 new rows and 3
        # refused -> failure, the same here: 1,570, 898 / 272 / 383.  P1
        # (2026-12-03): written/3, failure here too: 1,571, 898 / 273 / 383.
        # CHAL (2026-12-08): test_fep_census's 8 new rows; here putl/1 and
        # putt/2 succeed too (the recipe's window has an interpreter), putc/2
        # refuses at set_string_element (unbound code): 1,579, 903 / 273 / 386.
        # txtstrct (2026-12-08): the 5 new rows of test_fep_census, here 1
        # success, 3 failure, 1 refused; the other totals unchanged: 1,584,
        # 904 / 276 / 387.  KNOV (2026-12-09): test_fep_census's 8 new rows,
        # the same outcomes; set_input_position/1 success here (the
        # recipe's window has a buffer), unchanged: 1,592, 907 / 278 / 390.
        # Utter (2026-12-09; row by row against 2ab4c87a): the same 4 new
        # rows and 2 refused -> success as test_fep_census: 1,596, 913 /
        # 278 / 388.  Utter's less_than with an unbound operand
        # (2026-12-09): the 13 rows of test_fep_census, refused -> failure
        # here too: 913 / 291 / 375.  GRAPE (fuzclust, 2026-12-09): the one
        # row of test_fep_census, failure here too: 1,597, 913 / 292 / 375.
        # GOG (2026-12-10): test_fep_census's 3 new rows; with the recipes
        # recenter/1 succeeds (the recipe's window redraws), the other two
        # are refused: 1,600, 914 / 292 / 377
        # PAPYRUS (2026-12-10): test_fep_census's 4 new rows, success here
        # too: 1,604, 918 / 292 / 377
        # row of test_fep_census, failure here too: 1,597, 913 / 292 / 375
        # F6 fifth milestone: the one row of test_fep_census (scsi_handler
        # release_TMSG/2, illegal_input), refused -> exception here too;
        # with GOG's rows (merged tree): 1,600, 914 / 292 / 376, exception 17;
        # with PAPYRUS's (merged tree): 1,604, 918 / 292 / 376, exception 17
        # EUODHILOS (2026-12-10): test_fep_census's one row, refused ->
        # failure here too; merged with master 220bcd2c: 1,604, 918 / 293 /
        # 375, exception 17
        # the shell and debugger (2026-12-10; row by row against master
        # 220bcd2c): the same 28 get_arguments/2 rows, success: 1,632, 946
        # Pmacs's features (2026-12-11; row by row against master
        # df033175): test_fep_census's 50 new rows, none changed; with the
        # recipes' window and interpreter: success +11, failure +27 (the
        # moves and recases on the recipe's empty buffer), refused +12 (11
        # would suspend at a prompt's read, self_insert/2 on the census's
        # unbound code); slot constants unchanged: 1,682, 957 / 320 / 387
        # CAL in ESP: test_fep_census's 2 new rows; with the recipes
        # move_to_input_position/1 succeeds (the recipe's editor has a
        # buffer), read/2 waits for a key (would suspend): 1,684, 958 / 320
        # / 388
        # Pmacs's kana-kanji conversion (2026-12-12): test_fep_census's new
        # row; with the recipes convert_region/1 fails (no mark, no input
        # pending in the recipe's buffer): 1,685, 958 / 321 / 388
        # live fault (g) (2026-12-14): test_fep_census's new row
        # buffer_pool/2, success with the recipes too: 1,686, 959 / 321 / 388
        # the whiteboard (2026-12-14): test_fep_census's put_whiteboard/2
        # row, success -> failure here too: 1,685, 957 / 322 / 388
        # merged with master 36fbf0d3: both, 1,686, 958 / 322 / 388
        # CIL follow-ups (2026-12-16): test_fep_census's 5 new rows; with
        # the recipes get1/2 would suspend at the key read: 1,691, 962 /
        # 322 / 389
        # Pmacs's further commands (pmacs.md §9.7, 2026-12-26): +55 rows,
        # all pimos_window_editor's inherited methods, no old row changed
        # and the MENDELS method editor's editor_waits/1 (2026-12-27): +1, failure
        # and pmacs_window's set_superior/2 (cbcdss, 2026-12-27): +1, success
        # TXTSTRCT (2026-12-27): test_fep_census's new row, success with the
        # recipes; next_line/1 failure -> success (it adds the line on the
        # recipe's empty buffer): 1,692, 964 / 321 / 389
        # on_backtrack/2 (blt 89, Kappa-II, 2026-12-27; row by row against
        # 5471d881's kl0): pimscsi##cmt receive_command/3 only, refused at
        # that opcode before, now failure
        # EUODHILOS's sheet of thought (2026-12-26): test_fep_census's 3 new
        # list rows, failure here too: 1,694, 962 / 325 / 389
        # KWIC's editor and COGITO's wkm (2026-12-26): test_fep_census's 4
        # new rows and set_socket/5's refused -> success: 1,698, 964 / 328 / 388
        # LIA-net (2026-12-27): as in test_fep_census
        # and sline_fep goal/1, invoke/1, which LIA-net's classes let past a
        # missing class: success -> failure, the same cut (integrate-2)
        # F6-47 (2026-12-20; every changed row listed on cloud/integrate-3,
        # 2026-12-27): 325 rows now stop on the store of an unbound variable,
        # the census's own argument or a size our pmacs_window did not get
        # from an unset `inner': success -306, refused -18, failure -1.  The
        # six initiate/1, goal/1, invoke/1 rows of pimos_file and
        # pimos_directory have a pathname now and stop at the file system
        # get_class_object/3 (2026-12-27): test_fep_census's three rows, the same way
        # with_lock locked/2 fails on an object not locked (KWIC's held lock/3,
        # cloud/integrate-3; every changed row listed): test_fep_census's
        # three rows
        # EUODHILOS (2026-12-28): 1 row more, pmacs_window takes_middle/3, a failure
        self.assertEqual((len(rows), out), (1778, {'success': 684, 'failure': 370, 'refused': 381,
                                                   'exception': 342, 'step limit': 1}))
        slot_const = sum(1 for r in rows if r[4] == 'receiver a slot constant')
        # step 3l: 107 -> 110, as in test_fep_census; step 3n: 111, get_title/3;
        # window M0: 111 -> 108 (the login requester's three rows, as in
        # test_fep_census); window M4: 108 -> 114, the editor's
        # buffer_name/3, clear/3, reshape/7, reshape_by_mouse/3,
        # set_inside_size/5, set_size/3 go from 'simpos' (an unstood
        # pmacs_window or editor method) to put/2 on the window's unset
        # output stream (the step 3g artifact, as get_title/3); window M10:
        # 114 -> 115, select_buffer/4 (above); MENDELS: 115 -> 118, scsi
        # reset/1-3 (as in test_fep_census); the Librarian step: 118 -> 119,
        # pimscsi cmt out/2 (as in test_fep_census); GOG: 119 -> 120,
        # pimos_window_editor execute_command/2 (recenter/1 succeeds here);
        # KL1 development (2026-12-14): 120 -> 119, reshape_by_mouse/3 now
        # waits for the user's sweep (pmacs_window reshape/5 `manipulator`,
        # coordinator sweep_window/2): refused, would suspend
        # LIA-net (2026-12-27): 119 -> 122, remote_pimfep_invoker's goal/1,
        # invoke/1 and give_answer/3 (no process runs in the census)
        # F6-47 (2026-12-20): 122 -> 107, 15 of its rows above stop at a store
        # before it
        self.assertEqual(slot_const, 107)
        self.assertEqual(by[('pimos_window_editor', 'instance', 'reshape_by_mouse/3')][:2],
                         ('refused', 'would suspend'))
        self.assertEqual(by[('pimos_timer', 'instance', 'get_count/3')][0], 'success')
        self.assertEqual(by[('pimos_timer', 'instance', 'get_date_time/3')][0], 'success')
        self.assertEqual(by[('pimos_tcpip_socket', 'instance', 'loop_main/1')][:2], ('refused', 'would suspend'))
        self.assertEqual(by[('pimos_tcpip_socket', 'instance', 'bind/4')][0], 'success')
        # the four string-I/O programs, made by create_string_io/10
        # step 3g: a device's loop_main/1 waits in stream see/2 on its
        # empty input stream ('would suspend'), as do the 17 goal/1,
        # loop_main/1 and invoke/1 rows that stopped at see/2 before
        for c in K.STRING_IO_PROGRAMS:
            self.assertEqual(by[(c.split('##')[1], 'instance', 'loop_main/1')][:2],
                             ('refused', 'would suspend'), c)
        self.assertEqual(by[('as_pimos_string_io_device', 'instance', 'loop_main/1')][:2],
                         ('refused', 'receiver a slot constant'))
        # a device with a recipe goes on to the wait in see/2; the
        # abstract as_pimos_device (no creator) still refuses
        self.assertEqual(by[('pimos_timer', 'instance', 'loop_main/1')][:2],
                         ('refused', 'would suspend'))
        self.assertIn('stream', by[('pimos_timer', 'instance', 'loop_main/1')][2])
        # 17, and since step 3h pimos_tcpip_socket loop_main/1: 18; step
        # 3n: 19, the front end's exterminate_fep/1 (exterminate/1 stood
        # in, then the census's missing ready queue); window M4: 21,
        # pimos_window_process goal/1 and invoke/1 (were 'simpos' at
        # get_interpreter/2), now waiting in the command interpreter's
        # get on its input stream, the console's own wait; the Pmacs
        # reconstruction (2026-11-27): 24, read_with_prompt/3, find_file/1
        # and write_file/1 (the prompts' read, the census process's
        # suspend; test_step3f's 5 refused rows above); MENDELS's getl/2
        # (2026-11-27): 28, pimos_window getl/2 and pimfep_message_log
        # dump_log/1, sorted_log/1, sorted_log_string/1 (waiting for a key);
        # kl1graph (K1, 2026-12-02): 29, pimos_window gett/4 (its getl/2);
        # KNOV (2026-12-09): 31, pimos_window gett/2 and getc/2 (new rows,
        # waiting for a key); GRAPE past the title window (2026-12-10):
        # 32, pimmcsp pseudo_pe_process wait/1 (process wait/1 joined the
        # stand-in: the process suspends on post); Pmacs's features
        # (2026-12-11): 43, pimos_window_editor's 11 new prompting rows
        # (extended_command, set_package, set_size, set_variable,
        # bind_keyboard_macro, visit_file, search_forward, search_backward
        # and the three menu items set_font, set_echo_font,
        # set_window_size: each waits at its read in the echo line)
        # CAL in ESP: 44, pimos_window read/2 (new row, waiting for a key);
        # KL1 development (2026-12-14): 45, pimos_window_editor
        # reshape_by_mouse/3 (waiting for the user's sweep, above)
        # 46 since CIL's get1/2 (2026-12-16, pimos_window: the key read)
        self.assertEqual(sum(1 for r in rows if r[4] == 'would suspend'), 59)
        self.assertNotIn('simpos##stream:see/2', {K.simpos_target(r[5]) for r in rows})
        self.assertEqual(by[('as_pimos_device', 'instance', 'loop_main/1')][:2],
                         ('refused', 'receiver a slot constant'))
        # pimos_file: with the open mode `read` (step 3g), initiate/1 and
        # goal/1 reach the SIMPOS directory (step 3f's failure and
        # success were on a stream in the open-mode argument)
        # step 3l: the directory's retrieve/3 is modelled (INTERPOLATED,
        # kl0 directory_retrieve); the recipe gives no pathname, so it
        # refuses on the unbound one
        for sel in ('initiate/1', 'goal/1'):
            # (the recipe names the file since F6-47, 2026-12-20: they go on
            # to the file system the census does not mount)
            self.assertEqual(by[('pimos_file', 'instance', sel)][:2], ('refused', 'simpos'))
            self.assertIn('directory retrieve/3: no file system is mounted',
                          by[('pimos_file', 'instance', sel)][2])
        # step 3g: the device replies to the request REQUEST_ID
        for c in ('pimos_timer', 'pimos_directory', 'pimos_window_process', 'pimos_file',
                  'simpos_user_device', 'pimos_remote_login_replier', 'pimos_standard_io_window',
                  'pimos_remote_login_server'):
            self.assertEqual(by[(c, 'instance', 'attention/1')][0], 'success', c)
        self.assertEqual(by[('pimos_timer', 'instance', 'close/3')][0], 'success')
        self.assertEqual(by[('pimos_timer', 'instance', 'abort_timer/3')][0], 'success')
        # the editor reaches pimos_window's lost pmacs_window protocol
        # (get_interpreter/2 was not stood in; window M4 stood it in, and
        # clear/3 goes on to its reply, put/2 on the census window's unset
        # output stream, as get_title/3 below)
        self.assertEqual(by[('pimos_window_editor', 'instance', 'clear/3')],
                         ('refused', 'receiver a slot constant', 'send put/2 to 0 (a slot constant)'))
        # with the interpolated geometry and title (step 3f), get_title/3
        # runs through the window to its reply; with the request (step 3g)
        # and blt 48 R != A, the reply's assembly stops at blt 36;
        # set_size/3 at the has_been_reshaped/1 callback.  Step 3m: blt 36
        # rowed (substring/7); the assembler asks it for a 16-bit string
        # read as 32-bit elements (fep_message_assembler @122), unwitnessed.
        # Step 3n: 16 to 32 bits inferred; the reply is assembled and put on
        # the window's output stream, unset in a census row (a slot
        # constant, the step 3g artifact)
        self.assertEqual(by[('pimos_window_editor', 'instance', 'get_title/3')],
                         ('refused', 'receiver a slot constant', 'send put/2 to 0 (a slot constant)'))
        # set_size/3: past has_been_reshaped/1 since window M4, to its reply
        # F6-47 (2026-12-20): the census window's `inner' is unset, so our
        # pmacs_window has no height to store and stops there
        self.assertEqual(by[('pimos_window_editor', 'instance', 'set_size/3')],
                         ('exception', 'trap', "('illegal_input', 'an unbound variable stored in a slot height')"))
        # (the setter with the census's unbound argument: F6-47)
        self.assertEqual(by[('pimos_window', 'instance', 'set_output_stream/2')][:2], ('exception', 'trap'))

    def test_step3g_stream_see(self):
        # stream see/2, try_to_see/2, try_to_get/2 (step 3g, INTERPOLATED
        # from their held callers; standin/stream.esp)
        m = self.m
        m.reset()
        (s,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
        st = s[0]

        def send(name, *args):
            m.reset()
            regs = list(args) + [st]
            return [[K.resolve(a) for a in args] for _ in m.solve_send(st, name, regs)]
        # empty: try_to_see and try_to_get fail at once; see/2 would wait
        self.assertEqual(send('try_to_see', K.Var()), [])
        self.assertEqual(send('try_to_get', K.Var()), [])
        with self.assertRaises(K.Refusal) as cm:
            send('see', K.Var())
        self.assertEqual(cm.exception.cause, 'would suspend')
        send('put', K.Atom('a'))
        send('put', K.Atom('b'))
        # see/2 and try_to_see/2 give the oldest object and leave it
        self.assertEqual(repr(send('see', K.Var())), '[[a]]')
        self.assertEqual(repr(send('try_to_see', K.Var())), '[[a]]')
        self.assertEqual(repr(send('see', K.Var())), '[[a]]')
        # try_to_get/2 takes it out; then see/2 gives the next
        self.assertEqual(repr(send('try_to_get', K.Var())), '[[a]]')
        self.assertEqual(repr(send('see', K.Var())), '[[b]]')
        self.assertEqual(repr(send('get', K.Var())), '[[b]]')
        self.assertEqual(send('try_to_see', K.Var()), [])
        # a timer made by its creator, with one message on its input
        # stream: loop_main/1 sees it, gets it (the stream is empty after)
        # and goes on to its local refute/3.  Until step 3k it stopped at
        # fep_message_assembler disassemble/3's unwitnessed blt 6f; since
        # step 3k (blt 6f list_to_vector) the close request (60) runs to
        # its end: the device replies {16, 1}, sets its close flag and
        # loop_main/1 ends
        dev = K.RECIPES['pimfep##pimos_timer'](m)
        co = m.lib.build(dev.cid)
        sl = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
        inp, out = sl['input_stream'], sl['output_stream']
        msg = K.Str('', 32)
        msg.set_codes([16, 0, 60, 0])
        m.reset()
        self.assertEqual(len(list(m.solve_send(inp, 'put', [msg, inp]))), 1)
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(dev, 'loop_main', [dev])))
        self.assertEqual(repr(K.resolve(inp.slots[0].slots[0])), 'nil')       # the queue's chain, empty
        sl = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
        self.assertEqual(sl['close_flag'], K.Atom('closed'))
        m.reset()
        (reply,) = [K.deref(x) for x in [K.Var()] if any(True for _ in m.solve_send(out, 'get', [x, out]))]
        self.assertEqual(reply.codes(), [16, 0, 1, 0])

    def test_step3g_requests(self):
        # step 3g: census requests (kl0 REQUEST_ID, request_args, OURS
        # values in held-code positions).  A command handler of a class
        # with a recipe gets [Id, Code], the code from the held
        # fep_command_code_table convert/3; an abort handler [Id]; a
        # method of a class that receives no commands, nothing
        m = K.fep_machine()
        self.assertEqual(K.request_args(m, 'pimfep##pimos_timer', 'close', 3), [16, 60])
        self.assertEqual(K.request_args(m, 'pimfep##pimos_window_editor', 'get_title', 3), [16, 131])
        self.assertEqual(K.request_args(m, 'pimfep##simpos_user_device', 'abort_string_io', 2), [16])
        self.assertEqual(K.request_args(m, 'pimfep##pimos_window', 'get_position', 3), [])
        self.assertEqual(K.request_args(m, 'pimfep##pimos_timer', 'attention', 1), [])

        def replies(name, n):
            dev = K.RECIPES['pimfep##pimos_timer'](m)
            co = m.lib.build(dev.cid)
            sl = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
            lead = K.request_args(m, dev.cid, name, n)
            regs = lead + [K.Var() for _ in range(n - 1 - len(lead))] + [dev]
            self.assertTrue(any(True for _ in m.solve_send(dev, name, regs)))
            # the post queue's objects, oldest first: the chain of cells
            # {Object, Next} from `root' (post_queue.esp, F6-22)
            pq = sl['output_stream'].slots[0]
            pco = m.lib.build(pq.cid)
            ps = {e.name.split('$')[-1]: v for e, v in zip(pco.instance_slots, pq.slots)}
            got, cell = [], K.deref(ps['root'])
            while isinstance(cell, K.Vec):
                got.append(K.deref(cell.args[0]).codes())
                cell = K.deref(cell.args[1])
            return got
        # the replies the device puts on its output stream: {Id, Status} as
        # [Id, 0, Status, 0] (get_device_id/3 reads element 0,
        # get_command/3 element 2, disassemble/3 element 3)
        self.assertEqual(replies('attention', 1), [[16, 0, 3, 0]])
        self.assertEqual(replies('close', 3), [[16, 0, 1, 0], [16, 0, 903, 0]])

    def test_step3g_invocation_stack(self):
        # process:invocation_stack/2 (step 3g, INTERPOLATED: TM-100 Fig.
        # 3.1's slot; kappa-p kappaPITR.esp:13-14).  It answers the stack
        # list itself; held pimos_tcpip_socket create_socket/9 then takes
        # the calling program with get_first/2 (@4d-59) and stores it as
        # the device's fep_object before activate/2
        m = self.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##as_program', 'create', [K.Var()])
        prog = r[0]
        (s,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        proc = s[0]
        co = m.lib.build('simpos##process')
        stack = proc.slots[m.lib.slot_number(co, 'instance', 'invocation_stack')]
        cid = 'pimfep##pimos_tcpip_socket'

        def create_socket():
            (st,) = K.call_class_method(m, 'simpos##stream', 'create', [K.Var()])
            args = [K.Var() for _ in range(8)]
            args[0], args[3] = st[0], K.REQUEST_ID
            m.stop_before = {('activate', 2)}
            try:
                return [None for _ in m.solve_send(K.ClassRef(cid), 'create_socket', args + [K.ClassRef(cid)])]
            except K.CreatorStopped as e:
                dev = e.args[2][0]
                dco = m.lib.build(dev.cid)
                return {x.name.split('$')[-1]: K.deref(v) for x, v in zip(dco.instance_slots, dev.slots)}
            finally:
                m.stop_before = None
        # the census's process runs no program: get_first/2 fails on the
        # empty stack, so the creator fails (since step 3h the tcpip recipe
        # pushes a front end first: test_step3h_tcpip_recipe).  The
        # machine is shared: empty the stack first
        self.send(stack, 'clear')
        self.assertEqual(create_socket(), [])
        self.assertEqual(len(self.send(proc, 'add_program', prog)), 1)
        try:
            L = K.Var()
            self.assertEqual([K.resolve(L) is stack for _ in m.solve_send(proc, 'invocation_stack', [L, proc])],
                             [True])
            sl = create_socket()
            self.assertIs(sl['fep_object'], prog)
            self.assertIs(sl['fep_process'], proc)
            self.assertEqual(sl['device_id'], K.REQUEST_ID)
        finally:
            self.send(stack, 'clear')

    def test_step3i_census_order(self):
        # step 3i: each census row starts from freshly generated class
        # objects (kl0 census_of drops the class slots before every call),
        # so a row's outcome does not depend on the rows before it.  The
        # census run backwards (classes and each class's methods in the
        # opposite order) must give the same row, row for row, plain and
        # with recipes.  Variable names are normalised.
        # Injected (2026-11-25) from a backup, restored by cp, cmp-checked.
        # Observed:
        # - the reset line removed: this test, test_fep_census and
        #   test_step3f_census_recipes fail; test_kl0.py passes
        def norm(rows):
            return {r[:3]: (r[3], r[4], re.sub(r'_G\d+', '_G', r[5])) for r in rows}
        for recipes in (None, K.RECIPES):
            m = K.fep_machine()
            classes = [c for c in m.lib.templates if c.split('##')[0] in K.FEP_PACKAGES]
            fwd = norm(K.census_of(m, classes, recipes))
            bwd = norm(K.census_of(K.fep_machine(), classes, recipes, reverse=True))
            # step 3j: 46 stand-in rows; 3m: 2 (message create/2); window
            # M4/M6: 15 (test_fep_census)
            # window M10: 36 inherited methods; the Pmacs reconstruction
            # (2026-11-27): 30 (test_fep_census); MENDELS's getl/2: 1;
            # MENDELS's method editor (2026-11-27): 6; its system window: 2;
            # its create step drives (2026-11-28): 1; its census-30 gaps
            # (2026-12-01): 1; P5b step 3's list put_contents/2 (2026-12-02): 1
            # kl1graph (K1, 2026-12-02): 3 rows; the Librarian step's
            # expand_definition/5 (2026-12-02): 4; P1's written/3
            # (2026-12-03): 1; CHAL's pmacs_window methods (2026-12-08): 8
            # KNOV (2026-12-09): 8; GRAPE's word_processor_mode/2
            # (2026-12-09): 1; the shell's as_program get_arguments/2
            # (2026-12-10): 28; Pmacs's features (2026-12-11): 50;
            # Pmacs's convert_region/1 (2026-12-12): 1
            self.assertEqual(len(fwd), 1778)       # 1,777 before EUODHILOS's pmacs_window takes_middle/3, which fails (2026-12-28), 1,767 before the printer system's as_resource assign/2 and with_lock locked/2 (2026-12-27; resign/1 of pimos_socket_manager failure -> success), 1,766 before GRAPE's resign_window/1 (2026-12-27), 1,756 before LIA-net's as_server_program (2026-12-27), 1,749 before EUODHILOS's, KWIC's and COGITO's 7 (2026-12-26), 1,748 before TXTSTRCT's stops_on_last_line/1 (2026-12-27), 1,747 before cbcdss's set_superior/2 (2026-12-27), 1,746 before the MENDELS method editor's editor_waits/1 (2026-12-27; pimos_window, failure), 1,691 before Pmacs's further commands (2026-12-26), 1,686 before CIL's 5 (2026-12-16), 1,685 before live fault (g)'s buffer_pool/2, 1,682 before CAL's 2, 1,584 before KNOV's 8 new rows, 1,592 before Utter's 4, 1,597 before GOG's 3, 1,600 before PAPYRUS's 4, 1,604 before the shell's 28
            diff = sorted(k for k in fwd if fwd[k] != bwd.get(k))
            self.assertEqual(diff, [], recipes is not None)
        # the order effect step 3h left open: set_log_table/2's unbound
        # argument no longer reaches dump_log/1, which goes on to the
        # message window (pmacs_window putl/2, not stood in; window M4
        # stood it in, and the row goes on to getl/2, not stood in; MENDELS
        # stood getl/2 in, and the row waits in it for a key)
        by = norm(K.census_fep(K.fep_machine()))
        self.assertEqual(by[('pimfep##pimfep_message_log', 'class', 'dump_log/1')][:2],
                         ('refused', 'would suspend'))

    def test_step3i_boot(self):
        # step 3i, docs/simpos/boot_route.md B2: the boot process (TM-100
        # p6, p13; TR-056 p21; held pimmcsp##pseudo_pe_process release/1)
        # runs a boot program (as_boot_program, TM-100 p13) with the
        # printed as_program invoke/1.  boot_probe is an OURS test class.
        # Injections, observed at step 3i, before the step 3j tests existed
        # (2026-11-25; inject from a backup, restore by copy, cmp clean;
        # test_kl0.py stayed OK in all three; I1 and I3 not re-run since):
        #   I1 process.esp self/2 back to :new(Class, P): this test ERROR,
        #      test_printed_process_slots FAIL, nothing else.
        #   I2 the three boot_process_override SIMPOS_MODELS rows deleted:
        #      this test FAIL, nothing else.  Step 3j (two rows are now
        #      stand-ins; observed with the step 3j tests present): J9, the
        #      create/3 row deleted, this test FAIL, nothing else
        #      (test_kl0.py OK).
        #   I3 the dispatch inheritance walk disabled (models keyed on
        #      simpos##process no longer reach boot_process): this test
        #      passes; test_step3f_census_recipes, test_step3g_stream_see
        #      and test_stream_runs FAIL (the suspend/2 model is inherited).
        ts, failed = espc.compile_text('''class boot_probe has
nature as_boot_program;
instance
attribute seen_p, seen_b, seen_top, seen_status;
:goal(Prog) :- :self(#process, P), :get_instance(#boot_process, B),
    :invocation_stack(P, S), :get_first(S, Top),
    Prog!seen_p := P, Prog!seen_b := B, Prog!seen_top := Top,
    Prog!seen_status := P!status;
end.''', 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib)
        probe = K.ClassRef('simpos##boot_probe')
        boot = K.ClassRef('simpos##boot_process')

        def one(recv, sel, *args):
            m.reset()
            sols = [[K.deref(a) for a in args] for _ in m.solve_send(recv, sel, list(args) + [recv])]
            self.assertEqual(len(sols[:1]), 1, sel)
            return sols[0]
        (prog,) = one(probe, 'create', K.Var())          # printed as_program create/2
        self.assertEqual(prog.cid, 'simpos##boot_probe')
        one(prog, 'invoke')                              # printed invoke/1
        pco = m.lib.build('simpos##boot_probe')
        seen = {e.name: K.deref(v) for e, v in zip(pco.instance_slots, prog.slots)}
        p = seen['seen_p']
        # the program ran in the boot process, the sole boot_process
        self.assertEqual(p.cid, 'simpos##boot_process')
        self.assertIs(seen['seen_b'], p)
        self.assertIs(seen['seen_top'], prog)
        self.assertEqual(seen['seen_status'], K.Atom('active'))
        (b,) = one(boot, 'get_instance', K.Var())
        self.assertIs(b, p)
        # after invoke/1: the stack is empty and the printed resign/1 let
        # the process die (status nil, TM-100 p11)
        bco = m.lib.build('simpos##boot_process')
        st = {e.name: K.deref(v) for e, v in zip(bco.instance_slots, p.slots)}
        self.assertEqual(st['status'], K.Atom('nil'))
        self.assertEqual(len(one(st['invocation_stack'], 'empty')), 0)
        # boot_process's own :create/3 is refused (step 3j stood in create/2
        # and activate/2: test_step3j_supervisor)
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(boot, 'create', [K.Var(), K.Var(), boot]))
        self.assertEqual(cm.exception.cause, 'simpos')
        self.assertIn('overrides', cm.exception.detail)
        # a second process is made, its parent the boot process.  Step 3j:
        # its activate/2 passes status/3, entry_of_invoke/2 and the context,
        # and stops at the ready queue, which the boot process has not made
        # (it has not come under the supervisor: B3, test_step3j_supervisor)
        areas = K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(
            K.Atom('free'), K.Atom('[]')))))
        (p2, _a) = one(K.ClassRef('simpos##process'), 'create', K.Var(), areas)
        pco2 = m.lib.build('simpos##process')
        s2 = {e.name: K.deref(v) for e, v in zip(pco2.instance_slots, p2.slots)}
        self.assertEqual((p2.cid, s2['status']), ('simpos##process', K.Atom('dormant')))
        self.assertIs(s2['parent_process'], p)
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(p2, 'activate', [prog, p2]))
        self.assertEqual((cm.exception.cause, cm.exception.detail),
                         ('receiver a slot constant', 'send add/2 to 0 (a slot constant)'))
        # the held second call site of status/3: pimmcsp##pseudo_pe_process
        # release/1 @17a-17e, (dormant, on_release), before its
        # :get_instance(#boot_process, _) @17f-183
        m.reset()
        pe = K.make_instance(m, 'pimmcsp##pseudo_pe_process')
        m.stop_before = {('status', 3)}
        try:
            with self.assertRaises(K.CreatorStopped) as cm:
                any(True for _ in m.solve_send(pe, 'release', [pe]))
        finally:
            m.stop_before = None
        self.assertEqual(cm.exception.args[2][:2], [K.Atom('dormant'), K.Atom('on_release')])
        self.assertIs(cm.exception.args[2][2], pe)

    B3_PROBES = '''class b3_boot has
nature as_boot_program;
instance
attribute got, child, child_program, status_after, wait;
:goal(Prog) :-
    :create(#boot_process, B),
    :activate(B, Prog),
    :create(#stream, S),
    :create(#b3_child, C, S),
    :create(#process, P, [free,free,free,free]),
    :activate(P, C),
    :get(S, X),
    Prog!got := X, Prog!child := P, Prog!child_program := C,
    Prog!status_after := B!status,
    wait(Prog!wait);
local
wait(0) :- !;
wait(_) :- :create(#stream, S), :get(S, _);
end.
class b3_child has
nature as_program;
:create(Class, Obj, S) :- :create(Class, Obj), Obj!stream := S;
instance
attribute stream, seen_p, seen_top, seen_parent;
:goal(Obj) :- :self(#process, P), :invocation_stack(P, L), :get_first(L, Top),
    Obj!seen_p := P, Obj!seen_top := Top, Obj!seen_parent := P!parent_process,
    :put(Obj!stream, created);
end.'''

    B3N_EXTERMINATE = '''class b3n_x_boot has
nature as_boot_program;
instance
attribute got, child, child_program, after_seen := none, child_status;
:goal(Prog) :-
    :create(#boot_process, B),
    :activate(B, Prog),
    :create(#stream, S),
    :create(#b3n_x_child, C, S),
    :create(#process, P, [free,free,free,free]),
    :activate(P, C),
    :get(S, X),
    Prog!got := X, Prog!child := P, Prog!child_program := C,
    Prog!after_seen := C!after, Prog!child_status := P!status;
end.
class b3n_x_child has
nature as_program;
:create(Class, Obj, S) :- :create(Class, Obj), Obj!stream := S;
instance
attribute stream, after := 0;
:goal(Obj) :- :put(Obj!stream, created),
    :self(#process, P), :exterminate(P),
    Obj!after := yes;
end.'''

    def test_step3n_exterminate(self):
        # step 3n: a process that exterminates itself (as the held
        # pimos_scsi_front_end exit_program/1 @4da-4e2 does: `:self(#process,
        # P), :exterminate(P)`) is dead (status nil, standin/process.esp,
        # INTERPOLATED) and gives up the processor at once (kl0's
        # dispatcher, OURS): the goal after the exterminate never runs, and
        # the boot process, made ready by the child's put, runs on.  The
        # probes are OURS, in the shape of B3_PROBES.
        # Injection, observed (2026-11-25; kl0.py from a backup, restored
        # by copy, cmp clean): F10, kl0 'ifdead' does not give the
        # processor away: this test FAIL, and test_fep_census,
        # test_step3f_census_recipes and test_step3h_children FAIL (their
        # exterminate rows move); psi/test_fep_bridge.py stays OK.
        ts, failed = espc.compile_text(self.B3N_EXTERMINATE, 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib)
        sl = lambda o: {e.name: K.deref(v) for e, v in zip(m.lib.build(o.cid).instance_slots, o.slots)}
        m.reset()
        sols = []
        v = K.Var()
        for _ in m.solve_send(K.ClassRef('simpos##b3n_x_boot'), 'create', [v, K.ClassRef('simpos##b3n_x_boot')]):
            sols.append(K.deref(v))
            break
        (prog,) = sols
        m.reset()
        self.assertEqual(sum(1 for _ in m.solve_send(prog, 'invoke', [prog])), 1)
        s = sl(prog)
        self.assertEqual(s['got'], K.Atom('created'))
        self.assertEqual(s['after_seen'], 0)
        self.assertEqual(s['child_status'], K.Atom('nil'))

    def test_step3n_monogyny_list_index(self):
        # step 3n: monogyny_list_index (INFERENCE: a list_index holding one
        # object per key; pimfep##simpos_user regist/4 @4d-61 put_at/3,
        # identify/4 @66-72 get_at/3).  A second put_at/3 under a key
        # replaces the first; get_at/3 fails on a key never put.
        # Injection, observed (2026-11-25; standin/monogyny_list_index.esp
        # from a backup, restored by copy, cmp clean): M1, put_at/3 without
        # the removal: this test FAIL, nothing else in this file.
        m = self.m
        m.reset()
        ((i,),) = K.call_class_method(m, 'simpos##monogyny_list_index', 'create', [K.Var()])
        a, b = K.Str('pmpsi'), K.Str('pmpsi')
        self.assertEqual(len(self.send(i, 'put_at', K.Atom('first'), a)), 1)
        self.assertEqual(len(self.send(i, 'put_at', K.Atom('second'), b)), 1)
        self.assertEqual(repr(self.send(i, 'get_contents_with_key', K.Var())),
                         "[[[{second,string#'pmpsi'}]]]")
        self.assertEqual(repr(self.send(i, 'get_at', K.Var(), K.Str('pmpsi'))), "[[second, string#'pmpsi']]")
        self.assertEqual(self.send(i, 'get_at', K.Var(), K.Str('other')), [])

    def test_step3j_supervisor(self):
        # step 3j, docs/simpos/boot_route.md B3: the boot process comes under
        # the supervisor (its own :create and :activate, INTERPOLATED,
        # TR-056 p21) and a second process runs.  The probes are OURS, in
        # the shape of held kappa2 kernel/itr/ITRSES.ESP:111-116 and
        # utility/mop/MOPMANAGER.ESP:165-172 (CORRECTED step 3k: first
        # cited :162-168) with MOPKAPPA.ESP goal/1 (:31-37): the
        # parent makes a stream, a program holding it and a process
        # (create/3, [free,free,free,free]), activates the process with the
        # program and does :get on the stream; the child's goal :puts.
        # Everything they send is printed (process activate/2, suspend/2,
        # resume/2, stream put/2 and get/2, as_program invoke/1) or a
        # labelled stand-in (status/3, clear_masks/1, entry_of_invoke/2,
        # context, boot_process create/2 and activate/2), and the switch is
        # kl0's dispatcher (OURS).
        # Injections, observed (2026-11-25; from a backup, restored by copy,
        # cmp clean; test_kl0.py stayed OK in all):
        #   J1 status/3 does not set: this test FAIL, nothing else.
        #   J2 status/3 succeeds on a mismatch: this test FAIL, nothing else.
        #   J3 kl0 'yield' does not switch: this test and
        #      test_step3j_fep_device ERROR, nothing else.
        #   J4 entry {Program, goal}: the same two ERROR, nothing else.
        #   J5 boot activate/2 does not join the ready queue: the same two
        #      ERROR, nothing else.
        #   J7 the dispatcher does not set `current`: the same two ERROR.
        #   J8 no 63-context limit: this test FAIL, nothing else.
        #   J10 kl0 'exit' halts instead of dispatching: this test ERROR,
        #      nothing else.
        #   J13 clear_masks/1 a no-op (the direct check below): this test
        #      FAIL, nothing else.
        #   J14 context activate/1 a no-op: this test and
        #      test_step3j_fep_device ERROR, nothing else.
        #   J15 create/3 does not store the context: those two ERROR and
        #      test_step3i_boot FAIL, nothing else.
        ts, failed = espc.compile_text(self.B3_PROBES, 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib)
        sl = lambda o: {e.name: K.deref(v) for e, v in zip(m.lib.build(o.cid).instance_slots, o.slots)}

        def one(recv, sel, *args):
            m.reset()
            sols = [[K.deref(a) for a in args] for _ in m.solve_send(recv, sel, list(args) + [recv])]
            self.assertEqual(len(sols[:1]), 1, sel)
            return sols[0]
        (prog,) = one(K.ClassRef('simpos##b3_boot'), 'create', K.Var())
        one(prog, 'invoke')
        s = sl(prog)
        child, cprog = s['child'], s['child_program']
        c = sl(cprog)
        # the child ran in its own process, with its program on top of that
        # process's stack (TM-100 p6), its parent the boot process
        self.assertEqual(child.cid, 'simpos##process')
        self.assertIs(c['seen_p'], child)
        self.assertIs(c['seen_top'], cprog)
        boot = c['seen_parent']
        self.assertEqual(boot.cid, 'simpos##boot_process')
        # the parent's :get returned the child's :put
        self.assertEqual(s['got'], K.Atom('created'))
        # the boot process was ready (under the supervisor) after its get
        self.assertEqual(s['status_after'], K.Atom('ready'))
        # afterwards the child's program has ended: the printed resign/1
        # let it die (status nil), its stack empty
        cs = sl(child)
        self.assertEqual(cs['status'], K.Atom('nil'))
        self.assertEqual(len(one(cs['invocation_stack'], 'empty')), 0)
        # contexts: the boot process's is number 0, the child's 1; the
        # child's entry is {Program, invoke} (OURS).  It was active; since
        # 2026-12-01 the child's die/1 gives it back (process.esp
        # give_back_context/1), so it is released and its number free
        bs = sl(boot)
        # step 3k: create/3 sends :add_child (INTERPOLATED), so the child
        # is among the boot process's children
        self.assertEqual(self._walk(m.get_slot(bs['children_processes'], 'elements')), [child])
        self.assertEqual(sl(bs['context'])['number'], 0)
        cc = sl(cs['context'])
        self.assertEqual((cc['number'], cc['state']), (1, K.Atom('released')))
        # (the probe's boot program ends too, and its resign/1 lets the boot
        # process die: number 0 is released after the child's 1)
        self.assertEqual(self._walk(m.get_slot(K.ClassRef('simpos##context'), 'released')), [0, 1])
        self.assertIs(K.deref(cc['entry'].args[0]), cprog)
        # the ready queue: the child (added by activate/2; dead, it is not
        # taken out, since die/1 does not, and the dispatcher skips it),
        # then the boot process (taken out by the printed suspend/2, put
        # back at the end by the printed resume/2)
        self.assertEqual(m.ready_processes(), [child, boot])

        # status/3: dormant -> on_activate on a fresh process; a mismatch
        # fails and changes nothing (pseudo_pe_process $or$5/2 @3a9-3bc
        # needs the failure)
        areas = K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(
            K.Atom('free'), K.Atom('[]')))))
        (p3, _a) = one(K.ClassRef('simpos##process'), 'create', K.Var(), areas)
        m.reset()
        self.assertFalse(any(True for _ in m.solve_send(p3, 'status', [K.Atom('ready'), K.Atom('x'), p3])))
        self.assertEqual(sl(p3)['status'], K.Atom('dormant'))
        one(p3, 'status', K.Atom('dormant'), K.Atom('on_activate'))
        self.assertEqual(sl(p3)['status'], K.Atom('on_activate'))
        # so a second activate/2 fails at status/3 (the printed activate/2
        # has one clause)
        m.reset()
        self.assertFalse(any(True for _ in m.solve_send(p3, 'activate', [cprog, p3])))
        # clear_masks/1 (the printed activate/2's call): no mask nesting left
        m.set_slot(p3, 'mask_count', 3)
        one(p3, 'clear_masks')
        self.assertEqual(sl(p3)['mask_count'], 0)

        # step 3k: the printed create/2 with its PROCESS line CORRECTED to
        # Class (process.esp, the printed text kept in its comment) runs
        # the printed create_core/3: a dormant process whose parent is the
        # boot process, entered in the class slot instance_array (a heap
        # vector of 63 made by boot_process create/2, OURS) at its
        # context's number; the boot process is element 0.  create/3
        # (INTERPOLATED) makes no entry, so element 1 (the child) stays 0.
        # Injection, observed (2026-11-25): K13 the line put back as
        # printed (PROCESS): this test ERROR, nothing else.  K14 no
        # instance_array entry for the boot process: this test FAIL,
        # nothing else.  K15 any other request/3 succeeds silently: this
        # test FAIL, nothing else.  (The other-request check is the
        # release section below.)
        (p4,) = one(K.ClassRef('simpos##process'), 'create', K.Var())
        self.assertEqual((p4.cid, sl(p4)['status']), ('simpos##process', K.Atom('dormant')))
        self.assertIs(sl(p4)['parent_process'], boot)
        arr = K.deref(m.get_slot(K.ClassRef('simpos##process'), 'instance_array'))
        self.assertEqual(len(arr.args), 63)
        self.assertIs(K.deref(arr.args[0]), boot)
        self.assertEqual(K.deref(arr.args[1]), 0)
        self.assertIs(K.deref(arr.args[sl(sl(p4)['context'])['number']]), p4)

        # held pimmcsp##pseudo_pe_process release/1 @177-189: a dormant PE
        # process passes status/3 (dormant -> on_release) and reaches the
        # boot process's request/3; with status nil it fails.  Until step
        # 3k request/3 was refused; since step 3k (boot_process.esp,
        # INTERPOLATED) the boot process runs the PE process's held
        # release_core/1 (@1cf, $or$2/1 @33b-367): the context is taken
        # from the process and released, three control-block words are
        # cleared (blt 94, INFERENCE), the process leaves its parent's
        # children (remove_child/2, $or$3/1) and its parent, world and
        # user become nil.  The PE process is made here by new/2 (OURS
        # set-up: its held create/3 is not run), given a context and the
        # boot process as parent, as create_core/3 would
        # Injections, observed (2026-11-25, step 3k; from a backup,
        # restored by copy, cmp clean): see test_step3k_b4.
        pe = K.make_instance(m, 'pimmcsp##pseudo_pe_process')
        m.reset()
        self.assertFalse(any(True for _ in m.solve_send(pe, 'release', [pe])))
        (_n, _s, pctx) = one(K.ClassRef('simpos##context'), 'create', K.Var(), K.Var(), K.Var())
        m.set_slot(pe, 'context', pctx)
        m.set_slot(pe, 'parent_process', boot)
        one(boot, 'add_child', pe)
        self.assertIn(pe, self._walk(m.get_slot(sl(boot)['children_processes'], 'elements')))
        m.set_slot(pe, 'status', K.Atom('dormant'))
        m.pcb = {}
        one(pe, 'release')
        ps = sl(pe)
        self.assertEqual(ps['status'], K.Atom('on_release'))
        self.assertEqual((ps['context'], ps['parent_process'], ps['world'], ps['user']),
                         (K.Atom('nil'),) * 4)
        self.assertEqual(sl(pctx)['state'], K.Atom('released'))
        n = sl(pctx)['number']
        self.assertEqual(m.pcb, {(n, 24): 0, (n, 8): 0, (n, 12): K.Atom('nil')})
        kids = m.get_slot(sl(boot)['children_processes'], 'elements')
        self.assertNotIn(pe, [K.deref(k) for k in self._walk(kids)])
        # any other request refuses loudly
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(boot, 'request', [K.Atom('other'), pe, boot]))
        self.assertIn('unsupported_request', cm.exception.detail)

        # every process waits: the boot program waits on an empty stream
        # with nothing else ready (wait/1's second clause)
        (prog2,) = one(K.ClassRef('simpos##b3_boot'), 'create', K.Var())
        m.class_slots, m.saved = {}, {}
        m.set_slot(prog2, 'wait', 1)
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(prog2, 'invoke', [prog2]))
        self.assertEqual(cm.exception.cause, 'would suspend')
        self.assertIn('no process is ready', cm.exception.detail)

        # the 64th context is not made (TR-055 p5: 63 contexts)
        m.class_slots = {}
        made = [one(K.ClassRef('simpos##context'), 'create', K.Var(), K.Var(), K.Var())
                for k in range(63)]
        self.assertEqual([K.deref(n) for n, _s, _c in made], list(range(63)))
        C = K.ClassRef('simpos##context')
        m.reset()
        self.assertFalse(any(True for _ in m.solve_send(C, 'create', [K.Var(), K.Var(), K.Var(), C])))
        # 2026-12-01 (MENDELS compile step): a released context's number is
        # reused, the last released first (OURS order), and a context
        # released twice frees its number once.  So 63 at the same time,
        # not 63 in a run.  Injection, observed: see
        # tools/injections/mendels_compile.json
        one(made[40][2], 'release')
        one(made[40][2], 'release')
        one(made[7][2], 'release')
        got = [one(C, 'create', K.Var(), K.Var(), K.Var()) for k in range(2)]
        self.assertEqual([(K.deref(n), K.deref(st)) for n, st, _c in got], [(7, 7), (40, 40)])
        self.assertEqual(sl(got[0][2])['state'], K.Atom('inactive'))
        m.reset()
        self.assertFalse(any(True for _ in m.solve_send(C, 'create', [K.Var(), K.Var(), K.Var(), C])))

    def test_dead_process_gives_back_context(self):
        """2026-12-01 (MENDELS compile step): a process that dies
        (as_program resign/1 -> die/1) or is exterminated gives its
        context back (process.esp give_back_context/1, INTERPOLATED from
        held pimmcsp##pseudo_pe_process release_core $or$2/1 @33b-367),
        so a run whose processes come and go is not stopped by its 64th
        process.  Before, the 64th process creation of MENDELS's register
        drive failed and the held front end answered PIMOS 5 (device 88).
        Injections, observed: tools/injections/mendels_compile.json."""
        lib = K.load_six()
        for t in self.ts:
            lib.add(t)
        m = K.Machine(lib)

        def one(recv, sel, *args):
            m.reset()
            sols = [[K.deref(a) for a in args] for _ in m.solve_send(recv, sel, list(args) + [recv])]
            self.assertEqual(len(sols[:1]), 1, sel)
            return sols[0]
        areas = K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(K.Atom('free'), K.Cons(
            K.Atom('free'), K.Atom('[]')))))
        P = K.ClassRef('simpos##process')
        ps = []
        for k in range(70):
            (p, _a) = one(P, 'create', K.Var(), areas)
            ps.append(p)
            one(p, 'die' if k % 2 else 'exterminate')
            self.assertEqual(m.get_slot(p, 'status'), K.Atom('nil'))
            self.assertEqual(m.get_slot(m.get_slot(p, 'context'), 'state'), K.Atom('released'))
        # 70 processes made one after another (the boot process, made by
        # the first :self(#process, _), has no context here): the fresh
        # numbers in order, then the last released one again and again
        nums = [m.get_slot(m.get_slot(p, 'context'), 'number') for p in ps]
        self.assertEqual(nums, list(range(63)) + [62] * 7)
        # a process without a context (nil) dies with none to give back
        q = K.make_instance(m, 'simpos##process')
        m.set_slot(q, 'context', K.Atom('nil'))
        one(q, 'die')
        self.assertEqual(m.get_slot(q, 'status'), K.Atom('nil'))

    @staticmethod
    def _walk(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        return out

    B4_PROBES = '''class b4_boot has
nature as_boot_program;
instance
attribute r1, r2, req := 0;
:goal(Prog) :-
    :create(#boot_process, B),
    :activate(B, Prog),
    :create(#stream, Out),
    :create_timer(#b4_timer, Out, A1, A2, 16, A4, A5, A6, A7),
    :get(Out, R1), Prog!r1 := R1,
    request(Prog!req, Out, Prog);
local
request(0, _, _) :- !;
request(M, Out, Prog) :- Dev = #b4_timer!last, :input_stream(Dev, In), :put(In, M),
    :get(Out, R2), Prog!r2 := R2;
end.
class b4_timer has
nature pimfep##pimos_timer;
attribute last := 0;
:create(Class, Dev) :- :new(Class, Dev), Class!last := Dev;
end.'''

    def test_step3j_fep_device(self):
        # step 3j: a held FEP device creator run to its end under the
        # supervisor.  pimfep##pimos_timer create_timer/9 (@19-58) makes the
        # device and its process (process/4, create/3), activates it with
        # the printed activate/2 (@48), and then waits, :get on the device's
        # creation-status stream (@4c), for `normal` (@4e-4f) before it puts
        # the creation reply on the caller's stream (reply_message/2 @58).
        # The census stops these creators at the ready queue (its process is
        # not under the supervisor); here the boot program (OURS probe) comes
        # under it first.  b4_timer is an OURS subclass of the held
        # pimos_timer whose create/2 also records the device, so that the
        # probe can reach its input stream; every other method is held.
        # Injections, observed (2026-11-25, as in test_step3j_supervisor):
        #   J3, J4, J5, J7 (no switch on yield; entry {Program, goal}; boot
        #   activate/2 not queued; `current` not set): this test and
        #   test_step3j_supervisor ERROR, nothing else.
        ts, failed = espc.compile_text(self.B4_PROBES, 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib, max_steps=400000)
        sl = lambda o: {e.name.split('$')[-1]: K.deref(v)
                        for e, v in zip(m.lib.build(o.cid).instance_slots, o.slots)}
        (prog,) = K.call_class_method(m, 'simpos##b4_boot', 'create', [K.Var()])[0]
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(prog, 'invoke', [prog])))
        # the creation reply {16, 1} reached the boot program: the device
        # process ran its held goal/1 and put `normal`
        self.assertEqual(sl(prog)['r1'].codes(), [16, 0, 1, 0])
        # the device process now waits in see/2 on the device's input
        # stream (step 3g's interpolated see/2), suspended, the device on
        # top of its stack
        ((dp, _regs),) = m.saved.values()
        dev = m.get_slot(K.ClassRef('simpos##b4_timer'), 'last')
        d = sl(dp)
        self.assertEqual((dp.cid, d['status']), ('simpos##process', K.Atom('suspended')))
        self.assertIs(d['suspend_reason'], sl(dev)['input_stream'])
        self.assertIs(K.resolve(m.get_slot(d['invocation_stack'], 'elements')).args[0], dev)
        self.assertEqual(sl(dev)['device_id'], 16)
        # a request (OURS: close, code 60, as a 32-bit string, the type
        # disassemble/3 @93 requires) is taken by the device process.
        # Until step 3k it stopped at blt 6f (list_to_vector); step 3k's
        # B4 run of this request and of get_count and get_date_time is
        # test_step3k_b4

    def b4_run(self, code, setup=None):
        # step 3k: the B4 probe (B4_PROBES) on a fresh machine: the boot
        # program comes under the supervisor, makes a timer with the held
        # create_timer/9, then puts one request on the device's input
        # stream and :gets the reply.  -> (machine, program slots)
        ts, failed = espc.compile_text(self.B4_PROBES, 'simpos')
        self.assertFalse(failed)
        lib = K.load_six()
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib, max_steps=400000)
        (prog,) = K.call_class_method(m, 'simpos##b4_boot', 'create', [K.Var()])[0]
        m.class_slots, m.saved = {}, {}
        if setup:
            setup(m)
        req = K.Str('', 32)
        req.set_codes([16, 0, code, 0])
        m.set_slot(prog, 'req', req)
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(prog, 'invoke', [prog])))
        sl = {e.name.split('$')[-1]: K.deref(v)
              for e, v in zip(m.lib.build(prog.cid).instance_slots, prog.slots)}
        return m, sl

    def test_step3k_b4(self):
        # step 3k, docs/simpos/boot_route.md B4: a request to the timer
        # device process round-trips through the device under the
        # supervisor.  The boot program (OURS probe) comes under the
        # supervisor, the held pimos_timer create_timer/9 makes the device
        # and its process, and a request put on the device's input stream
        # is taken by the device's own process (held loop_main/1, refute/3,
        # fep_message_assembler disassemble/3 with blt 6f), handled by the
        # held command method and answered on the output stream (held
        # reply_message/2, assemble/3), which resumes the boot process.
        # The requests are PIMOS's timer commands (docs/fep_services.md
        # §2.4): 60 close, 301 get_count, 304 get_date_time.  The replies
        # are what PIMOS reads (§2.4, §6.2): {Id, 1}; {Id, 1, Count};
        # {Id, 1, Date, Time}, an integer argument after a length word -1
        # (scsi_fep.kl1:429-445).  The clock values are OURS (the stand-in
        # time and date_time read class slots; no clock is modelled).
        # Injections, observed (2026-11-25; each from a backup copy,
        # restored by copy, cmp clean):
        #   K1 list_to_vector swaps V and Tail (kl0.py): this test and
        #      test_step3g_stream_see ERROR; test_kl0 test_list_to_vector
        #      FAIL; nothing else.
        #   K2 list_to_vector builds a heap vector: test_kl0
        #      test_list_to_vector FAIL, nothing else (this file OK).
        #   K3 put_integer not sign-extended (u16 as before): this test
        #      ERROR, test_step3f_census_recipes FAIL; test_kl0
        #      test_census FAIL; nothing else.
        #   K4 resolve_value returns deref(t), uncopied: this test ERROR,
        #      test_step3j_supervisor FAIL, nothing else.
        #   K5 boot_process request/3 release does nothing:
        #      test_step3j_supervisor FAIL, nothing else.
        #   K6 date_time get_count/3 returns Time, Date: this test FAIL,
        #      nothing else.
        #   K7 set_pcb_entry does not record: test_step3j_supervisor FAIL,
        #      nothing else.
        #   K8 remove_child/2 a no-op: test_step3j_supervisor FAIL,
        #      nothing else.
        #   K9 context release/1 a no-op: test_step3j_supervisor FAIL,
        #      nothing else.
        #   K10 time now/2 ignores the clock: this test FAIL, nothing else.
        #   K11 a negative 32-bit string element not masked: this test
        #      FAIL, nothing else.
        #   K12 create/3 without add_child: test_step3j_supervisor FAIL,
        #      nothing else.
        #   test_kl0.py stayed OK in K4-K12.
        #   K4 re-run 2026-12-08 (resolve_value gained its shared-tail
        #      path; the stand-ins have grown since): this file 14 FAIL and
        #      2 ERROR (test_step3k_b4 [this test], test_win_m7_save_areas;
        #      FAIL test_step3f_window_protocol, test_step3j_supervisor,
        #      test_step3l_b7, test_step3m_keyboard, test_step3m_local_login,
        #      test_win_m4_console, m5_bridged_screen, m6_selection,
        #      m7_console_move, m8_copy, test_win_pmacs_syntax x4); test_kl0
        #      SlotListSharing 2 FAIL; test_mendels 13 FAIL 4 ERROR,
        #      test_boot_route 1 FAIL 1 ERROR, test_tutorial setUpClass.
        #   K4 since F6-22 (2026-12-20; resolve_value is gone): frozen_copy
        #      takes the list uncopied, tools/injections/kl0_slot_lists.json
        #      k4_frozen_uncopied, its observed set there.
        # 60 close: {16, 1}; the device process resigns its program and
        # dies (status nil); the boot process ends after its get
        m, s = self.b4_run(60)
        self.assertEqual(s['r1'].codes(), [16, 0, 1, 0])
        self.assertEqual(s['r2'].codes(), [16, 0, 1, 0])
        self.assertEqual(m.saved, {})
        # 301 get_count: {16, 1, Count}, Count after the length word -1
        m, s = self.b4_run(301, lambda m: m.set_slot(K.ClassRef('simpos##time'), 'clock', 1234))
        self.assertEqual(s['r2'].codes(), [16, 0, 1, 1, 0xffffffff, 1234])
        # the device process goes back to see/2 on its input stream,
        # suspended, and the boot process is ready again: the ready queue
        # kept it (step 3k's slot-store fix; a frozen list since F6-22)
        ((dp, _regs),) = m.saved.values()
        self.assertEqual((dp.cid, m.get_slot(dp, 'status')), ('simpos##process', K.Atom('suspended')))

        def dt(m):
            m.set_slot(K.ClassRef('simpos##date_time'), 'date', 33000)
            m.set_slot(K.ClassRef('simpos##date_time'), 'time', 45678)
        # 304 get_date_time: {16, 1, Date, Time}: two length words, then
        # the two integers in the order of get_count(D, Date, Time)
        m, s = self.b4_run(304, dt)
        self.assertEqual(s['r2'].codes(), [16, 0, 1, 2, 0xffffffff, 0xffffffff, 33000, 45678])

    def fs_machine(self, extra=''):
        # step 3l: the stand-ins (and EXTRA, OURS probes) on a fresh machine
        # with the file system of psi/simpos_fs.py mounted (OURS population
        # from the HELD psdpim archive and its HELD INSTALL placement)
        lib = K.load_six()
        ts = []
        if extra:
            ts, failed = espc.compile_text(extra, 'simpos')
            self.assertFalse(failed)
        for t in list(self.ts) + ts:
            lib.add(t)
        m = K.Machine(lib, max_steps=600000)
        FS.mount(m)
        return m

    @staticmethod
    def run_local(m, cid, off, args):
        # a held local predicate at @OFF run alone: its first solution's
        # arguments, 'fail', or ('refused', cause, detail)
        m.reset()
        try:
            for _ in m.solve((m.code(cid), off), args):
                return [K.resolve(a) for a in args]
        except K.Refusal as e:
            return ('refused', e.cause, e.detail)
        return 'fail'

    def test_step3l_b5(self):
        # step 3l, docs/simpos/boot_route.md B5: the directory.  The tree is
        # psi/simpos_fs.py's (OURS population; placement and contents HELD:
        # psdpim/INSTALL and the archive's members); retrieve/3 and /4 are
        # kl0 models (INTERPOLATED from the printed interfaces, TR-056 PDF
        # p22-p23, TR-524 PDF p9, p36-p37, and the held call sites); the
        # nodes are standin/directory.esp and binary_file.esp.
        # Injections, observed (2026-11-25, re-run at the step 3l window
        # commit fb5187d5 so later tests count; each from a backup copy,
        # restored by copy, cmp clean):
        #   L1 fs_walk ignores an explicit version (kl0.py): this test FAIL,
        #      nothing else.
        #   L2 a miss succeeds with the parent directory (kl0.py fs_walk
        #      returns the last node found): this test, test_step3l_b7 and
        #      test_step3l_b6_b8 FAIL, nothing else.
        #   L3 a file's full name without its version (simpos_fs.py
        #      mount): this test, test_step3l_b7 and test_step3l_b6_b8
        #      FAIL, nothing else.
        #   L4 binary_file not_directory/1 fails: this test FAIL, nothing
        #      else.
        #   L5 node_full_name/3 succeeds for any name
        #      (network_node_name.esp): this test, test_fep_census and
        #      test_step3f_census_recipes FAIL (the census row
        #      set_default_node/2 succeeds on its unbound name), nothing
        #      else.
        #   test_kl0.py stayed OK in L1-L5.
        D = K.ClassRef('simpos##directory')
        m = self.fs_machine()

        def retrieve(path, n=4):
            m.reset()
            obj, full = K.Var(), K.Var()
            regs = [obj, K.Str(path)] + ([full] if n == 4 else []) + [D]
            for _ in m.solve_send(D, 'retrieve', regs):
                return K.deref(obj), (K.deref(full).text if n == 4 else None)
            return None
        # the HELD login.com is at me: (>sys>user>pmpsi, INFERENCE), its
        # first line the stamp of the copy it was made from
        f, full = retrieve('>sys>user>pmpsi>login.com')
        self.assertEqual(f.cid, 'simpos##binary_file')
        self.assertEqual(full, '>sys>user>pmpsi>login.com.1')
        text = FS.text_of(m.get_slot(f, 'contents').codes())
        self.assertTrue(text.startswith('% icpsi277::>sys>csp>INSTALL.DIR>login.com.8,'), text[:60])
        self.assertIn('{"Login PIMOS", pimfep##pimos_login_requester}', text)
        self.assertEqual(m.get_slot(f, 'size'), 2448)
        # an explicit version; a version not held; a directory (no version)
        self.assertIs(retrieve('>sys>user>pmpsi>login.com.1')[0], f)
        self.assertIsNone(retrieve('>sys>user>pmpsi>login.com.2'))
        d, dfull = retrieve('>sys>csp>INSTALL.DIR')
        self.assertEqual((d.cid, dfull), ('simpos##directory', '>sys>csp>INSTALL.DIR'))
        self.assertEqual(retrieve('>sys>csp>INSTALL.DIR>pimfep.ptf', 3)[0].cid, 'simpos##binary_file')
        # a miss fails (the held callers' fallback clauses), as does a
        # path through a file or with an empty component
        for miss in ('>sys>user>pmpsi>nope.com', '>sys>user>pmpsi>login.com>x', '>sys>>csp',
                     'pimos:pimfep.image', 'login.com'):
            self.assertIsNone(retrieve(miss), miss)
        # the root (TR-056 PDF p22's printed :root(#directory, Root))
        m.reset()
        (root,) = K.call_class_method(m, 'simpos##directory', 'root', [K.Var()])[0]
        self.assertEqual(m.get_slot(root, 'full_name').text, '>')
        # held pimfep##pimos_file local check_file_size/1 @3d1: retrieve/3,
        # not_directory/1, size/2, size >= 1
        pf = 'pimfep##pimos_file'
        self.assertNotEqual(self.run_local(m, pf, 0x3d1, [K.Str('>sys>user>pmpsi>login.com')]), 'fail')
        self.assertEqual(self.run_local(m, pf, 0x3d1, [K.Str('>sys>csp>PIMOS.DIR')]), 'fail')
        self.assertEqual(self.run_local(m, pf, 0x3d1, [K.Str('>sys>nope')]), 'fail')
        # held pimos_fep_superviser local full_pathname/1 @1bc: clause 1
        # misses "pimos:pimfep.image" (no world defines pimos: yet, and the
        # image is not in the archive), so clause 2 asks the coordinator
        # for an image file name: until B6 (test_step3l_b6_b8) that send
        # refused (class not loaded); now no login file was read, the
        # coordinator has no such item, and full_pathname/1 fails
        r = self.run_local(m, 'pimfep##pimos_fep_superviser', 0x1bc, [K.Var()])
        self.assertEqual(r, 'fail')
        # held pimfep##net_spawn_user set_default_node/2 @29-36 with this
        # node's name (network_node_name's "psi", OURS): its full name is
        # stored; another name fails (INFERENCE: get_your_node/3's later
        # clauses take it as an IP address)
        m.reset()
        self.assertEqual(len(K.call_class_method(m, 'pimfep##net_spawn_user', 'set_default_node',
                                                 [K.Str('psi')])), 1)
        self.assertEqual(m.get_slot(K.ClassRef('pimfep##net_spawn_user'), 'default_spawn_node').text, 'psi')
        m.reset()
        self.assertEqual(K.call_class_method(m, 'pimfep##net_spawn_user', 'set_default_node',
                                             [K.Str('10.1.2.3')]), [])
        # nothing mounted: refused loudly
        m.class_slots = {}
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(D, 'retrieve', [K.Var(), K.Str('>sys'), D]))
        self.assertIn('no file system is mounted', cm.exception.detail)

    def login(self, m, name='pmpsi', password='pmpsi'):
        # step 3l, B7: the held pimfep##simpos_user create/4 (identify,
        # world, "me" := ["user:NAME"], default "me") and setup_process/2
        # on the calling process.  -> (simpos_user, process) or None
        m.reset()
        r = K.call_class_method(m, 'pimfep##simpos_user', 'create', [K.Str(name), K.Str(password), K.Var()])
        if not r:
            return None
        su = r[0][2]
        m.reset()
        (p,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])[0]
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(su, 'setup_process', [p, su])))
        return su, p

    def test_step3l_b7(self):
        # step 3l, docs/simpos/boot_route.md B7: login.  The held
        # pimfep##simpos_user create/4 and setup_process/2 run to their ends
        # on the stand-ins user, world and password_list (INTERPOLATED from
        # those held sends; the registry, the password and the rank OURS)
        # and pathname append/4 (HELD-SOURCE, its CESP conversion replaced
        # by an INFERENCE).  The logged-in process's world then resolves
        # `me:` (directory_retrieve, step 3l B5).
        # Injections, observed (2026-11-25, re-run at fb5187d5; each from
        # a backup copy, restored by copy, cmp clean):
        #   M1 identify/4 ignores the password (user.esp): this test FAIL,
        #      nothing else.
        #   M2 define/3 appends instead of prepending, so a redefinition
        #      does not shadow (world.esp): this test FAIL, nothing else.
        #   M3 retrieve ignores the world's default logical name (kl0.py):
        #      this test FAIL, nothing else.
        #   M4 pathname append/4 back to the port's convert_to_8: this test
        #      ERROR (cesp##string not loaded), test_step3l_b6_b8 and
        #      test_step3l_b8_prompt FAIL (login refused), nothing else.
        #   test_kl0.py stayed OK in M1-M4.
        m = self.fs_machine()
        D = K.ClassRef('simpos##directory')

        def full_name(path):
            m.reset()
            f = K.Var()
            for _ in m.solve_send(D, 'retrieve', [K.Var(), K.Str(path), f, D]):
                return K.deref(f).text
            return None
        # before login: no world, so me: and a bare name miss
        self.assertIsNone(full_name('me:login.com'))
        self.assertEqual(full_name('user:pmpsi>login.com'), '>sys>user>pmpsi>login.com.1')
        # a wrong password: identify/4 fails, so create/4 fails
        self.assertIsNone(self.login(m, password='wrong'))
        self.assertIsNone(self.login(m, name='nobody'))
        su, p = self.login(m)
        self.assertEqual(su.cid, 'pimfep##simpos_user')
        u = m.get_slot(p, 'user')
        self.assertEqual((u.cid, m.get_slot(u, 'name').text), ('simpos##user', 'pmpsi'))
        w = m.get_slot(p, 'world')
        self.assertIs(m.get_slot(su, 'world'), w)
        self.assertEqual(m.get_slot(w, 'default').text, 'me')
        pl = m.get_slot(p, 'password_list')
        self.assertEqual(m.get_slot(pl, 'access_mode'), K.Atom('general'))
        self.assertEqual([x.text for x in self._walk(m.get_slot(pl, 'passwords'))], ['pmpsi'])
        # the printed class form :world(#process, W) (TR-056 PDF p25)
        m.reset()
        self.assertIs(K.call_class_method(m, 'simpos##process', 'world', [K.Var()])[0][0], w)
        m.reset()
        self.assertIs(K.call_class_method(m, 'simpos##user', 'user', [K.Var()])[0][0], u)
        # me: = user:pmpsi = >sys>user>pmpsi; a bare name is under me:
        self.assertEqual(full_name('me:login.com'), '>sys>user>pmpsi>login.com.1')
        self.assertEqual(full_name('login.com'), '>sys>user>pmpsi>login.com.1')
        self.assertEqual(full_name('me:'), '>sys>user>pmpsi')
        self.assertIsNone(full_name('pimos:pimfep.image'))
        # a later define shadows an earlier one (login.com redefines "me")
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(
            w, 'define', [K.Str('me'), K.Cons(K.Str('>sys>csp'), K.NIL), w])))
        self.assertEqual(full_name('me:INSTALL.DIR'), '>sys>csp>INSTALL.DIR')
        self.assertIsNone(full_name('me:login.com'))

    B8_PROBES = '''class b8_boot has
nature as_boot_program;
instance
attribute events := 0;
:goal(Prog) :-
    :create(#boot_process, B), :activate(B, Prog),
    :create(#pimfep##simpos_user, "pmpsi", "pmpsi", SU),
    :self(#process, P), :setup_process(SU, P),
    :start(#coordinator),
    melt(Prog!events, Es), put_events(Es),
    :create(#stream, Idle), :get(Idle, _);
local
put_events([]) :- !;
put_events([E|Es]) :- :put(#coordinator!events, E), put_events(Es);
end.'''

    def boot_to_top(self, events, probes=None, boot='b8_boot', before=None):
        # step 3l, B2-B8 on one machine: the boot program (OURS probe) comes
        # under the supervisor (B3), logs in as pmpsi with the held
        # simpos_user create/4 and setup_process/2 (B7), starts the
        # coordinator process (B6, OURS), puts EVENTS on the coordinator's
        # stream (OURS: standing in for the mouse and the menu's answer)
        # and waits for ever on a stream of its own.  -> (machine, the
        # refusal that ended the run).  PROBES, BOOT: another boot program
        # (step 3m); BEFORE(m) runs on the machine before the boot
        m = self.fs_machine(self.B8_PROBES if probes is None else probes)
        if before:
            before(m)
        (prog,) = K.call_class_method(m, 'simpos##' + boot, 'create', [K.Var()])[0]
        t = K.NIL
        for e in reversed(events):
            t = K.Cons(e, t)
        m.set_slot(prog, 'events', t)
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(prog, 'invoke', [prog]))
        return m, cm.exception

    @staticmethod
    def jstr(text):
        s = K.Str('')
        s.text = text
        return s

    def test_step3l_b6_b8(self):
        # step 3l, docs/simpos/boot_route.md B6 and B8: from the boot process
        # to a program started from the system menu.  The coordinator
        # (standin/coordinator.esp, coordinator_program.esp: OURS, labelled)
        # reads the HELD login.com through standard_input_file gett/2 (the
        # reader OURS, psi/esp_reader.py), applies its `define` to the
        # world, holds its `menu` columns and answers information/3.  On
        # `invoke_system_menu` (the printed translation-table action, TR-046
        # PDF p28) and {select, "Login PIMOS"} (OURS) it starts the item's
        # class in a new process the way TM-134 p71 prints: create, create
        # (#process), activate.  The held pimfep##pimos_login_requester then
        # runs in that process (to its prompt: test_step3l_b8_prompt).
        # Injections, observed (2026-11-25, re-run at fb5187d5; each from
        # a backup copy, restored by copy, cmp clean):
        #   N1 gett/2 does not advance (kl0.py): this test and
        #      test_step3l_b8_prompt ERROR (kl0.StepLimit 600001: the login
        #      file is read for ever), nothing else.
        #   N2 a `define` item is taken as a user item (coordinator.esp):
        #      this test FAIL (pimos: unresolved), nothing else.
        #   N3 a select searches the menu, shown or not (coordinator.esp,
        #      the guard dropped too): this test FAIL (the no-menu select
        #      started a process), nothing else.
        #   N4 the reader's atoms without `##` (esp_reader.py): this test
        #      and test_step3l_b8_prompt FAIL (the reader refuses at `##`),
        #      nothing else.
        #   N5 information/3 succeeds with [] for an absent key
        #      (coordinator.esp): this test FAIL, nothing else.
        #   test_kl0.py stayed OK in N1-N5.
        login = self.jstr('Login PIMOS')
        m, r = self.boot_to_top([K.Atom('invoke_system_menu'), K.Vec([K.Atom('select'), login])])
        # the stop: until the window stand-ins (test_step3l_b8_prompt) the
        # held login requester's initiate/1 stopped at its first window
        # send, :create(#standard_io_window, Opts, W) (@af-b4); now every
        # process waits, the requester's last
        self.assertEqual(r.cause, 'would suspend')
        self.assertIn('no process is ready', r.detail)
        C = K.ClassRef('simpos##coordinator')
        # the login file was read: menu columns, user items, define
        menu = [self._walk(c) for c in self._walk(m.get_slot(C, 'menu'))]
        self.assertEqual([len(c) for c in menu], [7, 3])
        self.assertEqual([K.deref(i.args[0]).text for i in menu[1]],
                         ['Pseudo Multi-PSI', 'Login PIMOS', '(Pseudo)Multi-PSI Installer'])
        # the item's class: the term '##'(pimfep, pimos_login_requester) since
        # the F6 tenth milestone (esp_reader QUALIFIED_TERM); before, one atom
        self.assertEqual(K.class_atom_name(menu[1][1].args[1]), 'pimfep##pimos_login_requester')
        self.assertIsInstance(K.deref(menu[1][1].args[1]), K.Vec)
        m.reset()
        self.assertEqual(K.call_class_method(m, 'simpos##coordinator', 'information',
                                             [K.Atom('package'), K.Var()])[0][1], K.Atom('user'))
        m.reset()
        self.assertEqual(K.call_class_method(m, 'simpos##coordinator', 'information',
                                             [K.Atom('pimos_login_additional_function'), K.Var()]), [])
        D = K.ClassRef('simpos##directory')

        def full_name(path):
            m.reset()
            f = K.Var()
            for _ in m.solve_send(D, 'retrieve', [K.Var(), K.Str(path), f, D]):
                return K.deref(f).text
            return None
        self.assertEqual(full_name('pimos:'), '>sys>csp>PIMOS.DIR')
        self.assertEqual(full_name('sys:PIMM.PARAM'), '>sys>csp>SYSTEM.DIR>PIMM.PARAM.1')
        self.assertEqual(full_name('pmpsi:pimm.MEkbn'), '>sys>csp>PMPSI.DIR>pimm.MEkbn.1')
        # the started process: the coordinator's child, running the
        # requester (on top of its invocation stack), world inherited
        (p,) = self._walk(m.get_slot(C, 'started'))
        self.assertIs(m.running_process(), p)
        cp = m.get_slot(C, 'process')
        self.assertIs(m.get_slot(p, 'parent_process'), cp)
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        self.assertEqual(top.cid, 'pimfep##pimos_login_requester')
        self.assertIs(m.get_slot(p, 'world'), m.get_slot(cp, 'world'))
        # the coordinator waits on its stream, the boot process on its own
        self.assertEqual(m.get_slot(cp, 'status'), K.Atom('suspended'))
        # held pimos_fep_superviser full_pathname/1 now finds pimos: (the
        # login file's define) without the image, and the coordinator
        # has no pimfep_superviser_image_file_name item: it fails
        self.assertEqual(self.run_local(m, 'pimfep##pimos_fep_superviser', 0x1bc, [K.Var()]), 'fail')
        # a select with no menu shown starts nothing: every process waits
        m, r = self.boot_to_top([K.Vec([K.Atom('select'), self.jstr('Login PIMOS')])])
        self.assertEqual(r.cause, 'would suspend')
        self.assertIn('no process is ready', r.detail)
        self.assertEqual(m.get_slot(C, 'started'), K.NIL)

    def test_step3l_b8_prompt(self):
        # step 3l, B8 continued: the started pimfep##pimos_login_requester
        # runs its held initiate/1 and read/4 on the stand-ins
        # standard_io_window and font (OURS bodies, held selectors and
        # argument order) and process get_number/3 (INFERENCE), to its
        # first prompt, and waits in the window's read/2 for a FEP node
        # name.  The title is made by the held title_string/1 (symbolizer
        # and string stand-ins).
        # Injections, observed (2026-11-25, at fb5187d5; each from a backup
        # copy, restored by copy, cmp clean; N1, N4 and M4 fail this test
        # too, see their headers):
        #   P1 putl/2 keeps nothing (standard_io_window.esp): this test
        #      FAIL, nothing else.
        #   P2 read/2 succeeds at once with [] (standard_io_window.esp):
        #      this test and test_step3l_b6_b8 FAIL (a 'simpos' refusal
        #      past the prompt, not 'would suspend'), nothing else.
        #   P3 get_number/3 gives 0 (process.esp): this test FAIL ('Pimos
        #      remote login 0'), test_fep_census and
        #      test_step3f_census_recipes FAIL (the requester's census rows
        #      pass get_number: 803 / 830 successes), nothing else.
        #   P4 font create/3 takes (F, Name) (font.esp): this test FAIL
        #      (the window's font is a slot constant), test_fep_census and
        #      test_step3f_census_recipes FAIL (803 / 830), nothing else.
        #   test_kl0.py stayed OK in P1-P4.
        m, r = self.boot_to_top([K.Atom('invoke_system_menu'), K.Vec([K.Atom('select'), self.jstr('Login PIMOS')])])
        self.assertEqual(r.cause, 'would suspend')
        C = K.ClassRef('simpos##coordinator')
        (p,) = self._walk(m.get_slot(C, 'started'))
        self.assertIn('%r is suspended' % (p,), r.detail)
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        w = m.get_slot(top, 'window')
        self.assertEqual(w.cid, 'simpos##standard_io_window')
        self.assertEqual([K.deref(x).text for x in self._walk(m.get_slot(w, 'transcript'))],
                         ['Enter FEP node name--------->'])
        self.assertEqual(m.get_slot(w, 'shown'), 1)
        self.assertEqual(m.get_slot(w, 'active'), 1)
        self.assertEqual(m.get_slot(m.get_slot(w, 'font'), 'name').text, 'font:test_11.font')
        self.assertIs(m.get_slot(w, 'label_font'), m.get_slot(w, 'font'))
        n = m.get_slot(m.get_slot(p, 'context'), 'number')
        self.assertEqual(m.get_slot(w, 'title').text, 'Pimos remote login %d' % n)
        opts = self._walk(m.get_slot(w, 'options'))
        self.assertEqual(K.deref(K.deref(opts[1]).args[1]), K.Atom('manipulator'))
        self.assertEqual(m.get_slot(p, 'status'), K.Atom('suspended'))

    @staticmethod
    def keys(*lines):
        # step 3m: the coordinator events for LINES typed, each ended by
        # RETURN (13).  The codes are those of the model's 16-bit strings
        # (kl0 Str.codes, the inverse of ptfdump.ch): JIS X 0208, as the
        # held pool strings "local", "exit", "close" are stored.
        ev = []
        for line in lines:
            for c in K.Str(line).codes() + [13]:
                ev.append(K.Vec([K.Atom('key'), c]))
        return ev

    def login_dialogue(self, *lines, **boot):
        # step 3m: boot to the system menu, start Login PIMOS, type LINES.
        # -> (machine, refusal, requester process, requester, window,
        #     dialogue) where the dialogue is the window's history (OURS)
        # as ('put', text), ('typed', text) and ('event', beep), in order.
        # BOOT: boot_to_top's probes, boot and before
        login = self.jstr('Login PIMOS')
        m, r = self.boot_to_top([K.Atom('invoke_system_menu'), K.Vec([K.Atom('select'), login])]
                                + self.keys(*lines), **boot)
        C = K.ClassRef('simpos##coordinator')
        (p,) = self._walk(m.get_slot(C, 'started'))
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        w = m.get_slot(top, 'window')
        out, typed = [], []
        for e in reversed(self._walk(m.get_slot(w, 'history'))):
            if isinstance(e, K.Str):
                out.append(('put', e.text))
            elif isinstance(e, int) and e == 13:
                t = K.Str('')
                t.set_codes(typed)
                out.append(('typed', t.text))
                typed = []
            elif isinstance(e, int):
                typed.append(e)
            else:
                out.append(('event', e))
        return m, r, p, top, w, out

    def test_step3m_keyboard(self):
        # step 3m, docs/simpos/boot_route.md §4.5: keyboard input to a window
        # (OURS path, standard_io_window.esp, coordinator.esp: the
        # coordinator's keyboard stream read by the selected window; read/2
        # a character code, input_data/2, getl/2 to RETURN, echo inhibited
        # around the password) takes the held pimfep##pimos_login_requester
        # through its three prompts (read/4 @dc-12c, check_code/4,
        # read_password/3) and on into as_pimos_login_requester
        # login_request/4: get_fep_address/4 takes "local" as a local login,
        # create_message/3 builds the record (blt 42, 43: kl0_opcodes.tsv),
        # get_socket/3 makes its port (@4b9, standin/port.esp), and with no
        # login server running connect_server/4's
        # :local_server_socket(#pimos_remote_login_server, SS) fails (the
        # held class method @32-38 fails while the slot is `none`): the
        # requester writes "Network error." and waits (test_step3m_local_login
        # runs a server).  Until the port stand-in (step 3m) the run stopped
        # at :create(#simpos##port, P); K1-K5 were observed then.
        # Injections, observed (2026-11-25, re-run on the final step 3m tree;
        # each from a backup copy, restored by copy, cmp clean):
        #   K1 input_data/2 keeps nothing (standard_io_window.esp; the line
        #      becomes "ocal"), K2 the keyboard read before the window's own
        #      queue, K3 inhibit_echo/1 a no-op (the password echoed), K4
        #      getl/2 keeps the RETURN, K5 show/1 does not select the window
        #      (the first read waits for ever): each makes this test and
        #      test_step3m_local_login FAIL, nothing else.
        #   test_kl0.py stayed OK in K1-K5.
        m, r, p, req, w, d = self.login_dialogue('local', 'pimos', 'secret')
        self.assertEqual(d, [('put', 'Enter FEP node name--------->'), ('typed', 'local'),
                             ('put', 'Enter your PIMOS user name-->'), ('typed', 'pimos'),
                             ('put', 'Enter your PIMOS password--->'), ('put', 'Network error.'),
                             ('event', K.Atom('beep')), ('event', K.Atom('beep'))])
        # the password went to the requester's buffer, not to the history:
        # read_password's loop ($or$0/4 @32a-34c) stores each code, RETURN
        # too, and counts it, then stops at 13
        self.assertEqual(m.get_slot(req, 'password_counter'), 7)
        buf = K.deref(m.get_slot(req, 'string_buffer')).codes()
        self.assertEqual(buf[:7], K.Str('secret').codes() + [13])
        self.assertIs(m.get_slot(K.ClassRef('simpos##coordinator'), 'selected'), w)
        self.assertEqual(m.get_slot(w, 'echo'), K.Atom('on'))
        self.assertEqual([t.text for t in self._walk(m.get_slot(w, 'transcript'))], ['Network error.'])
        # no server: the requester has its port and waits for a key
        self.assertEqual(r.cause, 'would suspend')
        self.assertEqual(K.deref(m.get_slot(req, 'socket')).cid, 'simpos##port')
        self.assertEqual(m.get_slot(K.ClassRef('pimfep##pimos_remote_login_server'), 'local_server_socket'),
                         K.Atom('none'))
        # a node that is neither "local" nor known: get_fep_address/4's last
        # clause (@6e9-6ef) writes the error, and wait/1 (@15d-16e) beeps
        # twice, discards pending input and waits for a key (every process
        # waits)
        m, r, p, req, w, d = self.login_dialogue('nowhere', 'pimos', '')
        self.assertEqual(d[-4:], [('put', 'Enter your PIMOS password--->'), ('put', 'Unknown FEP node name.'),
                                  ('event', K.Atom('beep')), ('event', K.Atom('beep'))])
        self.assertEqual(d[1], ('typed', 'nowhere'))
        self.assertEqual(r.cause, 'would suspend')
        self.assertEqual(m.get_slot(w, 'beeps'), 2)
        self.assertEqual(m.get_slot(p, 'status'), K.Atom('suspended'))

    B3M_PROBES = B8_PROBES.replace('b8_boot', 'b3m_boot').replace(
        '    :start(#coordinator),',
        '    :create(#b3m_pimos, PP), :create(#process, P2), :activate(P2, PP),\n'
        '    :start(#coordinator),') + '''
class b3m_pimos has
nature as_program;
attribute last := 0, texts := [];
instance
attribute replier := 0, server := 0, r0 := 0, s0 := 0, ni := 0, stage := 0;
:goal(Prog) :-
    #b3m_pimos!last := Prog,
    :create(#pimfep##pimos_remote_login_replier, R), Prog!replier := R,
    :io(R, 0, "", R0), Prog!r0 := R0,
    :create(#pimfep##pimos_remote_login_server, S), Prog!server := S,
    :io(S, 0, "local", S0), Prog!s0 := S0,
    Prog!stage := listening,
    :io(S, 1, "  ", NI), Prog!ni := NI,
    Prog!stage := answered,
    melt(#b3m_pimos!texts, Ts), replies(Ts, R),
    Prog!stage := replied;
local
replies([], _) :- !;
replies([{C, T}|Ts], R) :- :io(R, C, T, _), replies(Ts, R);
end.'''

    @staticmethod
    def pimos_texts(texts):
        # step 3m: the probe's replier requests {Command, [ID] ++ Text} (ID 0)
        def before(m):
            out = K.NIL
            for c, text in reversed(texts):
                t = K.Str('')
                t.set_codes([0] + K.Str(text.replace('\n', '')).codes() + ([10] if text.endswith('\n') else []))
                out = K.Cons(K.Vec([c, t]), out)
            m.set_slot(K.ClassRef('simpos##b3m_pimos'), 'texts', out)
        return before

    # PIMOS's replier texts for a login that succeeds, docs/fep_services.md
    # §7 rows 3 and 9 (login.kl1:1007-1010, 1075-1090, 1215-1231)
    PIMOS_OK = [(1, 'Login procedure starts.'), (1, 'OK. Your initial program starts.\n'),
                (1, 'Good luck!\n'), (2, '')]

    def test_step3m_local_login(self):
        # step 3m, docs/simpos/boot_route.md §6: a LOCAL login from the held
        # requester to the held pimfep##pimos_remote_login_server on the same
        # PSI, and PIMOS's answer.  The probe b3m_pimos (OURS) stands in for
        # PIMOS's login.kl1 on the far side of the FEP wire: it makes the held
        # pimos_remote_login_replier and sends it io(0, "") (its initiate/1
        # initiates the held socket table; network_subsystem is not installed,
        # standin/network_subsystem.esp, so no listener), makes the server and
        # sends it io(0, "local") and the held io(1, "  "), whose answer NI is
        # what PIMOS's 620 io(1) gets (fep_services.md §7 rows 1-2), then the
        # replier texts of rows 3 and 9 for a login that succeeds.  The wire
        # itself (fep_message_assembler, the 620 frames) is not run.
        # On the way: the port (standin/port.esp: TM-100 Fig. 3.8's send/3 and
        # out_port, connect/2 both ways), message create/2, alarm_watch
        # on_after/5 and wait_and_return/2 (no clock: no timeout fires),
        # class_object/2 and class_name/2 (kl0 dispatch), and the rows blt 35
        # 36 f4 f5, pmi d6 a8 (kl0_opcodes.tsv).
        # Injections, observed (2026-11-25; each from a backup copy, restored
        # by copy, cmp clean; test_kl0.py OK unless named):
        #   C1 port connect/2 one way, C2 port send/3 to itself, C3
        #   wait_and_return/2 on the peer, C6 class_name/2 with the package,
        #   C9 substring/7 16->8 low byte first, C10 copy_string_elements
        #   rotated, C12 pmi d6 without its cut, C16 subtract into A: this
        #   test FAIL, nothing else.
        #   C4 message create/2 fails, C7 class_object/2 fails: this test,
        #   test_fep_census and test_step3f_census_recipes FAIL (C7 also
        #   test_kl0 test_census).
        #   C5 network_subsystem installed: this test ERROR (network_listener
        #   is lost), test_fep_census FAIL.
        #   C13 multiply adds, C14 divide swapped: this test and
        #   test_step3m_keyboard FAIL (the record's H and L).
        #   C8 pmi a8 truncated to 15 bits, C11 f5 strict, C15 f4 not
        #   strict: test_espc OK (not discriminated here); test_kl0
        #   Step3mRows FAIL (C8 ERROR), which was added for them
        m, r, p, req, w, d = self.login_dialogue('local', 'pimos', '', probes=self.B3M_PROBES,
                                                 boot='b3m_boot', before=self.pimos_texts(self.PIMOS_OK))
        self.assertEqual(d, [('put', 'Enter FEP node name--------->'), ('typed', 'local'),
                             ('put', 'Enter your PIMOS user name-->'), ('typed', 'pimos'),
                             ('put', 'Enter your PIMOS password--->'),
                             ('put', 'Your request is accepted.'),
                             ('put', 'Login procedure starts.'),
                             ('put', 'OK. Your initial program starts.<000a>'),
                             ('put', 'Good luck!<000a>'),
                             ('event', K.Atom('beep')), ('event', K.Atom('beep'))])
        self.assertEqual(r.cause, 'would suspend')
        pp = m.get_slot(K.ClassRef('simpos##b3m_pimos'), 'last')
        self.assertEqual(m.get_slot(pp, 'stage'), K.Atom('replied'))
        self.assertEqual(K.resolve(m.get_slot(pp, 'r0')).codes(), [])
        self.assertEqual(K.resolve(m.get_slot(pp, 's0')).codes(), [])
        # NI against ref/pimm/fep.py's login record (read-only import): the
        # same bytes, with RP the PSI user's password.  fep.LOGIN has RP ''
        # (OURS there); the probe logged in as pmpsi/pmpsi (B7): both OURS,
        # and they differ in RP only
        ni = K.resolve(m.get_slot(pp, 'ni'))
        got = b''.join(c.to_bytes(2, 'big') for c in ni.codes())
        fep = self.fep_module()
        self.assertEqual(got, fep.login_record(**dict(fep.LOGIN, rp='pmpsi')))
        self.assertNotEqual(got, fep.login_record(**fep.LOGIN))
        self.assertEqual(ni.codes()[:6], [0, 5, 5, 5, 5, 0])
        # the requester's last status is normal (its check_status/2 after
        # the close)
        self.assertEqual(m.get_slot(req, 'status'), K.Atom('normal'))
        # a key after the two beeps: wait/1 returns, exit_program/1 kills
        # the window and the requester's process ends
        m, r = self.boot_to_top([K.Atom('invoke_system_menu'),
                                 K.Vec([K.Atom('select'), self.jstr('Login PIMOS')])]
                                + self.keys('local', 'pimos', '', 'x'), probes=self.B3M_PROBES,
                                boot='b3m_boot', before=self.pimos_texts(self.PIMOS_OK))
        (p,) = self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'started'))
        self.assertEqual((r.cause, r.detail), ('would suspend', 'no process is ready: <simpos##process> has ended'))
        self.assertEqual(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')), K.NIL)

    @staticmethod
    def fep_module():
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'pimm_fep', os.path.join(HERE, '..', 'ref', 'pimm', 'fep.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_step3j_as_resource(self):
        # step 3j: as_resource assign/1, assigned/1, resign/1 (INTERPOLATED:
        # pseudo_scsi create/4 @71, close/1 @150-16d; kappa2 KP_POOL.ESP
        # check_resource :285-290; TM-100's slot `resources`).  The held
        # pseudo_scsi close/1 takes its assigned path only when the calling
        # process holds the scsi.
        # Injection, observed (2026-11-25, as in test_step3j_supervisor):
        #   J6 assigned/1 always succeeds: this test, test_fep_census and
        #   test_step3f_census_recipes FAIL, nothing else.
        #   J11 assign/1 a no-op: this test ERROR, nothing else.
        #   J12 resign/1 a no-op: the same three as J6 FAIL, nothing else.
        m = K.fep_machine()
        sc = K.make_instance(m, 'pimscsi##pseudo_scsi')

        def run(sel):
            m.reset()
            return any(True for _ in m.solve_send(sc, sel, [sc]))
        self.assertFalse(run('assigned'))
        # not assigned: close/1 takes error(soft, not_assigned, ...), which
        # stops at class_object on a pimscsi pool term (pools not relied on)
        m.reset()
        with self.assertRaises(K.Refusal) as cm:
            any(True for _ in m.solve_send(sc, 'close', [sc]))
        self.assertEqual((cm.exception.cause, cm.exception.detail), ('built-in', 'class_object of 1900544'))
        self.assertTrue(run('assign'))
        proc = m.running_process()
        held = K.resolve(m.get_slot(m.get_slot(proc, 'resources'), 'elements'))
        self.assertIs(held.args[0], sc)
        self.assertEqual(held.args[1], K.NIL)
        self.assertTrue(run('assigned'))
        # assigned: close/1's held path sets status closed and resigns
        self.assertTrue(run('close'))
        self.assertEqual(m.get_slot(sc, 'status'), K.Atom('closed'))
        self.assertEqual(K.resolve(m.get_slot(m.get_slot(proc, 'resources'), 'elements')), K.NIL)
        self.assertFalse(run('assigned'))
        self.assertFalse(run('resign'))

    def test_step3h_tcpip_recipe(self):
        # step 3h: pimos_tcpip_socket's recipe (kl0 _tcpip_socket): a front
        # end pushed by the printed as_program assign/1, create_socket/9
        # run to activate/2, the front end popped by resign_core/1
        m = K.fep_machine()
        (s,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        proc = s[0]
        pco = m.lib.build('simpos##process')
        stack = K.deref(proc.slots[m.lib.slot_number(pco, 'instance', 'invocation_stack')])
        self.send(stack, 'clear')
        dev = K.RECIPES[K.TCPIP](m)
        co = m.lib.build(dev.cid)
        sl = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
        self.assertEqual((sl['fep_object'].cid, sl['fep_process'], sl['device_id'], sl['output_stream'].cid),
                         (K.FRONT_END, proc, K.REQUEST_ID, 'simpos##stream'))
        # the stack is left as it was found
        self.assertEqual(K.resolve(stack.slots[0]), K.NIL)
        # attention/1 puts {Id, 3} on the output stream, as the timer's does
        q = K.resolve(sl['output_stream'].slots[0].slots[0])
        self.assertEqual(q, K.Atom('nil'))
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(dev, 'attention', [dev])))
        q = K.resolve(sl['output_stream'].slots[0].slots[0])
        self.assertEqual(K.deref(q.args[0]).codes(), [16, 0, 3, 0])

    def test_step3h_children(self):
        # process:children/2 (step 3h, INTERPOLATED: TM-100 Fig. 3.1's slot
        # children_processes; kappa2 FMP.ESP:621-625).  It answers the
        # slot's list; held pimos_scsi_front_end exterminate_child/0
        # (@50e-51e) takes its contents and sends exterminate/1 to each
        m = self.m
        m.reset()
        (s,) = K.call_class_method(m, 'simpos##process', 'self', [K.Var()])
        proc = s[0]
        co = m.lib.build('simpos##process')
        kids = proc.slots[m.lib.slot_number(co, 'instance', 'children_processes')]
        L = K.Var()
        self.assertEqual([K.resolve(L) is K.deref(kids) for _ in m.solve_send(proc, 'children', [L, proc])], [True])
        cid = 'pimfep##pimos_scsi_front_end'

        def exit1():
            m.reset()
            fe = K.make_instance(m, cid)
            try:
                return 'success' if any(True for _ in m.solve_send(fe, 'exit', [fe])) else 'failure'
            except K.Refusal as e:
                return e.detail
        self.send(kids, 'clear')
        try:
            # no children: exit/1 succeeds (its fep_type is the template
            # constant 0, which create/6 overwrites, @50: no shutdown branch)
            self.assertEqual(exit1(), 'success')
            # one child: the loop sends it exterminate/1 (not stood in
            # until step 3n).  Step 3n: exterminate/1 is stood in
            # (INTERPOLATED, standin/process.esp) and the child here is the
            # running census process itself: it becomes dead (nil) and the
            # dispatcher, giving the processor away, finds no supervisor
            st = m.get_slot(proc, 'status')
            self.assertEqual(len(self.send(kids, 'add_last', proc)), 1)
            self.assertEqual(exit1(), 'no ready queue (0 (a slot constant)): the supervisor is not started')
            self.assertEqual(m.get_slot(proc, 'status'), K.Atom('nil'))
        finally:
            self.send(kids, 'clear')
            m.set_slot(proc, 'status', st)

    def test_step3h_scsi_mode(self):
        # step 3h: the six pimscsi failures of step 3g, traced.  cmt and scsi
        # check their arguments in scsi_communicator check_arguments/2
        # (@130-147): each element goes to check_argument/2 (@93-10d).  The
        # `initiator` clause (@b7-bd) needs Obj!lun = initiator, which
        # scsi_common_if create/3 writes (@22-25); the `target` clause
        # (@be-c4) needs an integer lun, which create/4 writes (@46-49).
        # The census's new/2 instance keeps lun = 0, a target, as held
        # scsi_handler initiate_device/7 leaves the scsi it makes with
        # :new (@3cb-3d3, no lun written).  So low_if/2, send_request/5
        # and receive_request/5, which list `initiator`, fail through
        # @13f-147 (status software, detail arguments): held behaviour.
        m = self.m

        def run(cid, sel, lun):
            m.reset()
            o = K.make_instance(m, cid)
            if lun is not None:
                self.assertEqual(len(self.send(o, 'set_lun', lun)), 1)
            name, n = sel.split('/')
            try:
                r = 'success' if any(True for _ in m.solve_send(o, name, [K.Var() for _ in range(int(n) - 1)] + [o])) \
                    else 'failure'
            except K.Refusal as e:
                r = e.cause
            co = m.lib.build(cid)
            s = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, o.slots)}
            return r, s['status'], s['detail']
        sw = (K.Atom('software'), K.Atom('arguments'))
        for cid in ('pimscsi##cmt', 'pimscsi##scsi'):
            for sel in ('low_if/2', 'send_request/5', 'receive_request/5'):
                self.assertEqual(run(cid, sel, None), ('failure',) + sw, (cid, sel))
                # an initiator (lun := initiator by the held set_lun/2) gets
                # past `initiator`: low_if/2 to include_item_1/3 (@261), the
                # others to the unit check on the census's unbound unit.
                # Step 3h stopped low_if/2 at blt e0 @26b; since step 3i
                # (blt e0 witnessed) the unbound item is neither an integer
                # nor an atom, e1 and e0 both jump, and it fails: unbound
                # probing, not progress
                # Utter (2026-12-09): the unit check is a not_less_than on
                # the unbound unit, which now takes it as the least (TM-388
                # p.68): send_request/5 and receive_request/5 fail too
                want = 'failure'
                self.assertEqual(run(cid, sel, K.Atom('initiator'))[0], want, (cid, sel))
            # a target method: on lun 0 it reaches the unbound unit; on an
            # initiator it fails at `target` (@c3, integer(lun))
            # (failure since Utter's less_than change, 2026-12-09, as above)
            self.assertEqual(run(cid, 'send_data/4', None)[0], 'failure')
            self.assertEqual(run(cid, 'send_data/4', K.Atom('initiator')), ('failure',) + sw)

    def test_step3f_window_protocol(self):
        # pmacs_window's geometry, title and display methods (step 3f,
        # INTERPOLATED from window.md §2.1-2.3): a setter's value is read
        # back by its getter; reshape/5 sets position and size
        m = self.m
        m.reset()
        (r,) = K.call_class_method(m, 'simpos##pmacs_window', 'create', [K.NIL, K.Var()])
        w = r[1]
        self.send(w, 'set_position', 3, 4)
        self.assertEqual(self.send(w, 'get_position', K.Var(), K.Var()), [[3, 4]])
        self.send(w, 'reshape', 5, 6, 70, 80)
        self.assertEqual(self.send(w, 'get_position', K.Var(), K.Var()), [[5, 6]])
        self.assertEqual(self.send(w, 'get_size', K.Var(), K.Var()), [[70, 80]])
        self.send(w, 'set_text_size', 80, 24)
        self.assertEqual(self.send(w, 'get_text_size', K.Var(), K.Var()), [[80, 24]])
        t = K.Str('log')
        self.send(w, 'set_title', t)
        (g,) = self.send(w, 'get_title', K.Var())
        self.assertIs(g[0], t)
        for sel in ('activate', 'deactivate', 'show', 'hide', 'beep', 'flash'):
            self.assertEqual(self.send(w, sel), [[]], sel)

    def test_step3f_library_and_symbolizer(self):
        # SIMPOS's library and the symbolizer's atom table (kl0
        # SIMPOS_MODELS, INTERPOLATED, OURS)
        m = K.fep_machine()

        def call(cid, name, args):
            # the models are not templates: send directly (call_class_method
            # builds the class first)
            m.reset()
            regs = list(args) + [K.ClassRef(cid)]
            return [[K.resolve(a) for a in args] for _ in m.solve_send(K.ClassRef(cid), name, regs)]
        m.reset()
        self.assertEqual(len(call('simpos##library', 'assign', [])), 1)
        a = K.Atom('pimfep##pimos_timer')
        for kind, n in (('object', 1), ('template_file', 0)):
            m.reset()
            self.assertEqual(len(call('simpos##library', 'check_info', [a, K.Atom(kind)])), n)
        m.reset()
        self.assertEqual(len(call('simpos##library', 'check_info',
                                                 [K.Atom('no_such_class'), K.Atom('object')])), 0)
        m.reset()
        (r,) = call('simpos##library', 'get_class_object', [a, K.Var()])
        self.assertEqual(r[1].cid, 'pimfep##pimos_timer')
        # a bare name two loaded packages define, with no sending class
        # (a direct call): refused
        with self.assertRaises(K.Refusal):
            call('simpos##library', 'get_class_object',
                                [K.Atom('pimos_remote_login_replier'), K.Var()])
        m.reset()
        (r,) = call('simpos##symbolizer', 'enter_atom', [K.Var(), K.Str('abc')])
        self.assertIs(r[0], K.Atom('abc'))
        m.reset()
        with self.assertRaises(K.Refusal):
            call('simpos##symbolizer', 'enter_atom', [K.Var(), K.Var()])
        # create_string_io/10 makes the named program in pimfep (the
        # sender's package; pimmcsp has a class of the same name)
        dev = K.RECIPES['pimfep##pimos_remote_login_replier'](m)
        self.assertEqual(dev.cid, 'pimfep##pimos_remote_login_replier')
        co = m.lib.build(dev.cid)
        s = {e.name.split('$')[-1]: K.deref(v) for e, v in zip(co.instance_slots, dev.slots)}
        self.assertEqual([getattr(s[n], 'cid', s[n]) for n in
                          ('input_stream', 'output_stream', 'creation_status_stream')],
                         ['simpos##stream'] * 3)


class Window(unittest.TestCase):
    """Window milestones M0, M3 (core) and M5 (docs/simpos/
    window_environment_plan.md §5): the font file read, the window
    stand-ins drawing through the display device (psi/windev.py, OURS; the
    window manager is the ESP stand-in standin/window_pane.esp, OURS), and
    the Login PIMOS window as a LIVE run of the held requester draws it.
    The boot helpers are Standins' (step 3l/3m)."""

    @classmethod
    def setUpClass(cls):
        cls.ts = espc.standins()

    fs_machine = Standins.fs_machine
    boot_to_top = Standins.boot_to_top
    _walk = staticmethod(Standins._walk)
    keys = staticmethod(Standins.keys)
    jstr = staticmethod(Standins.jstr)
    pimos_texts = staticmethod(Standins.pimos_texts)
    B8_PROBES = Standins.B8_PROBES
    B3M_PROBES = Standins.B3M_PROBES
    PIMOS_OK = Standins.PIMOS_OK

    def test_win_m0_font(self):
        # M0: psdpim's FONT.DIR placed under font: (simpos_fs.py: HELD
        # INSTALL line, OURS directory >sys>font and alias), and font
        # create/3 reading it through the device (load_font/5, f822).
        # Injections: see test_win_m5_login_screen's header.
        import windev
        import winfb
        pop = {p: n for p, n, _c in FS.population()}
        fonts = sorted(p for p in pop if p.startswith('>sys>font>'))
        self.assertEqual(fonts, ['>sys>font>' + n for n in (
            'csp.icon', 'csppestate.font', 'performance.font', 'test_10.font',
            'test_11.font', 'test_11b.font', 'tiny_7.font')])
        self.assertEqual(FS.raw_of('>sys>font>test_11.font'), winfb.font_bytes())
        m = self.fs_machine()

        def create(name):
            m.reset()
            r = K.call_class_method(m, 'simpos##font', 'create', [K.Str(name), K.Var()])
            return r[0][1] if r else None
        f = create('font:test_11.font')
        self.assertEqual([m.get_slot(f, k) for k in ('id', 'width', 'height')], [0, 11, 14])
        self.assertEqual(m.get_slot(f, 'name').text, 'font:test_11.font')
        # test_11b: same header, different glyphs: a font the command set
        # cannot draw (winfb's freeze: font 0 only) gets an id of its own
        f = create('font:test_11b.font')
        self.assertEqual([m.get_slot(f, k) for k in ('id', 'width', 'height')], [1, 11, 14])
        f = create('font:test_10.font')
        self.assertEqual([m.get_slot(f, k) for k in ('id', 'width', 'height')], [2, 10, 11])
        # a name with no file fails (INFERENCE, the plan's M0 row); a file
        # that is not an f822 font fails too (csp.icon)
        self.assertIsNone(create('font:font_13.font'))
        self.assertIsNone(create('font:csp.icon'))
        # the 'A' of the file the device decoded: the plan §1.4's 48 dots
        fr = windev.device(m).frame
        self.assertEqual(fr.glyph(0, 0x2341, 0, 0, 3), winfb.OK)
        self.assertEqual(fr.count(), 48)

    def pane(self, m, x, y, cols, rows):
        m.reset()
        ((*_, p),) = K.call_class_method(m, 'simpos##window_pane', 'create', [x, y, cols, rows, 0, K.Var()])
        return p

    @staticmethod
    def send(m, obj, sel, *args):
        m.reset()
        return any(True for _ in m.solve_send(obj, sel, list(args) + [obj]))

    @staticmethod
    def jis(codes):
        s = K.Str('')
        s.set_codes(codes)
        return s

    def test_win_pane(self):
        # M3/M5, directed: window_pane.esp (OURS) on the device, alone.
        # The live route never fills its 40 x 7 window, so scrolling, wrap,
        # key#lf/key#cr, the label's cut and the missing-glyph box are
        # pinned here.  Every check reads the FRAMEBUFFER back
        # (windev.read_cells), not a shadow.  Injections: see
        # test_win_m5_login_screen's header.
        import windev
        import winfb
        m = self.fs_machine()
        p = self.pane(m, 100, 50, 10, 3)
        g = {k: m.get_slot(p, k) for k in ('x', 'y', 'w', 'h', 'left', 'top', 'iw', 'ih')}
        # 10 x 3 cells of 11 x 14, 2-dot border, 1-dot margins, a label
        # strip of 16 and a 1-dot rule (window_pane.esp's head)
        self.assertEqual(g, {'x': 100, 'y': 50, 'w': 116, 'h': 65, 'left': 103, 'top': 70,
                             'iw': 110, 'ih': 42})
        fr = windev.device(m).frame

        def text():
            return windev.read_cells(fr, g['left'], g['top'], 10, 3)

        def label():
            return windev.read_cells(fr, g['left'], g['y'] + 3, 10, 1)[0]
        # the empty pane: a 2-dot border and the rule, nothing else
        self.assertEqual(fr.count(), 116 * 65 - 112 * 61 + 112)
        self.assertTrue(self.send(m, p, 'set_title', K.Str('A title longer than the strip')))
        self.assertEqual(label(), 'A title lo')
        self.assertTrue(self.send(m, p, 'select'))
        self.assertEqual(text(), ['#', '', ''])
        self.assertTrue(self.send(m, p, 'put_string', K.Str('Hello')))
        self.assertEqual(text(), ['Hello#', '', ''])
        self.assertTrue(self.send(m, p, 'new_line'))
        # a line longer than the pane goes on in the next row
        self.assertTrue(self.send(m, p, 'put_string', K.Str('abcdefghijklmno')))
        self.assertEqual(text(), ['Hello', 'abcdefghij', 'klmno#'])
        # a newline on the last row scrolls: up one row, the last cleared
        self.assertTrue(self.send(m, p, 'new_line'))
        self.assertEqual(text(), ['abcdefghij', 'klmno', '#'])
        # key#lf (10) inside a string breaks the line; key#cr (13) returns
        self.assertTrue(self.send(m, p, 'put_string', self.jis(
            K.Str('xyz').codes() + [10] + K.Str('qq').codes() + [13] + K.Str('Z').codes())))
        self.assertEqual(text(), ['klmno', 'xyz', 'Z[q]'])
        # a code no font holds (16#2f21: JIS row 0x2f is empty, in test_11
        # and every font of its ladder, windev Device.partner) shows the
        # 0xffff box (a code test_11 lacks that the ladder holds, 16#2422,
        # is drawn since the font sweep, 2026-12-12: psi/test_font_sweep.py)
        self.assertTrue(self.send(m, p, 'put_code', 0x2f21))
        self.assertEqual(text(), ['klmno', 'xyz', 'Z<ffff>#'])
        self.assertEqual(fr.status.count(winfb.MISSING), 1)
        # deselect: the block cursor is erased (xor twice); select again
        self.assertTrue(self.send(m, p, 'deselect'))
        self.assertTrue(self.send(m, p, 'put_code', 0x2341))
        self.assertEqual(text(), ['klmno', 'xyz', 'Z<ffff>A'])
        self.assertTrue(self.send(m, p, 'clear'))
        self.assertEqual(text(), ['', '', ''])
        self.assertEqual(label(), 'A title lo')
        # the device's log is a winfb command stream: replayed, the same frame
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())
        self.assertTrue(self.send(m, p, 'erase'))
        # what lay under the pane (nothing: since the window clean-up
        # milestone, 2026-12-13, create/7 saves only the part over other
        # windows) is drawn back as the empty screen, its stipple
        # (save_memory.esp clear/5): 116 dots, each on the stipple's grid
        # (rows at multiples of 8); the blank frame it was saved from before
        self.assertEqual(fr.count(), 116)
        self.assertTrue(all(r == 0 for y, r in enumerate(fr.rows) if y % 8))

    # the live screens: keys typed (None: the password's first three
    # letters, not ended), the window's text read back from the frame, the
    # cursor's cell (col, row)
    SCREENS = {
        'name': (['local'], ['Enter FEP node name--------->local', '',
                             'Enter your PIMOS user name-->#', '', '', '', ''], (29, 2)),
        'password': (['local', 'pimos', None], ['Enter FEP node name--------->local', '',
                                                'Enter your PIMOS user name-->pimos', '',
                                                'Enter your PIMOS password--->#', '', ''], (29, 4)),
        'login': (['local', 'pimos', ''], ['Your request is accepted.', 'Login procedure starts.',
                                           'OK. Your initial program starts.', '', 'Good luck!',
                                           '#', ''], (0, 5)),
    }
    # re-pinned 2026-12-28: putl/2 writes its newline first
    # (docs/simpos/putl_order.md): each prompt keeps its typed reply on its
    # own line, a blank line before the next prompt, the cursor at the end
    # of the last line written
    # (sha256 of the frame's PBM, set dots), MEASURED 2026-11-25, with the
    # status band (window M6: 97,756 dots more in every stage, the band
    # and its box naming the window (its label since D2, 2026-12-11); then the band's date, 941
    # dots fewer, M6_PINS before it: see DATE); re-pinned 2026-12-28 (with
    # M5_PINS, M6_PINS, the BRIDGED and SHOT pins): putl/2 writes its newline
    # first (docs/simpos/putl_order.md), dot counts unchanged
    PINS = {
        'name': ('5448cb77f1a2494bc9b26ac7d82142d508f5eec53eed1fcc4c34bddd918673d6', 118766),
        'password': ('15153b317eae64a12e7adcfb0d4dfc84aa62256fcc2b95a2a3c8f058f0187588', 119835),
        'login': ('3647624f2976012271dc080625224caab5d8561ee08ef431dcbe6d5d1cf34995', 119529),
    }
    M6_PINS = {
        'name': ('7d2246e48754377fd660039c4d022a690a1c42f1b7c2fd49659f7f02d4543627', 119707),
        'password': ('8e606abbbfe0221fd4140a10f2c65564c577d23c6f8ea0589f2de4b8d6ac724d', 120776),
        'login': ('11219ad80d1691884202f6fc2555d05ff7224de11784029ee067b1bb35b2ef68', 120470),
    }

    # window M6, the date (status_band.esp): drawn white on black at the
    # right of the band's second row, from the PSI's date_time (day 33742,
    # time 0: date_time.esp).  Every frame with the band has 941 dots
    # fewer than before it (the 27 cells' glyphs inverted), and with the
    # date's rectangle set black again it equals its pin from before the
    # date (the M6_ pins): the date is all that changed.
    DATE = '20-May-93 Thursday 00:00:00'
    DATE_AT = (975, 974, 27 * 11, 14)

    def assert_date(self, fr, before):
        import windev
        import winfb
        x, y, w, h = self.DATE_AT
        g = winfb.Frame()
        g.rows = [r ^ ((1 << 1280) - 1) for r in fr.rows]
        self.assertEqual(windev.read_cells(g, x, y, 27, 1), [self.DATE])
        g.rows = list(fr.rows)
        g.command(winfb.FILL << 4 | 0, [x, y, w, h, 0, 0])
        self.assertEqual((windev.pbm_sha256(g), g.count()), before)
        self.assertEqual(fr.count(), before[1] - 941)
    # M5's pins, before the band: the same frames with the band's rows
    # (944-1023) cleared, so the window's own drawing is unchanged
    M5_PINS = {
        'name': ('fed2885fdda1afa14c4ee3b2a1d0126b18968ba7c52464a9c061275e4933bdc0', 23244),
        # the same frame as after 'local', 'pimos' alone: the password's
        # letters draw nothing (echo inhibited by the held read/4 @122)
        'password': ('841fb640c98ad224e4364670c23fad1180b73f599ed206435fe705458fba6b17', 24313),
        'login': ('d051bcda1c96dd4b1b96a1e85459f7d4dfaa2c0bb877c92ba66d694e4e07497e', 24007),
    }

    @staticmethod
    def band(fr, n=20):
        # window M6: the status band read back (status_band.esp): its two
        # rows white on black (read from the inverted frame), the box's
        # name (N cells) black on white
        import windev
        import winfb
        g = winfb.Frame()
        g.rows = [r ^ ((1 << 1280) - 1) for r in fr.rows]
        # (row 2's text stops short of the box at x 296, F3)
        return (windev.read_cells(g, 8, 952, 26, 1), windev.read_cells(g, 8, 974, 26, 1),
                windev.read_cells(fr, 307, 974, n, 1))

    def screen(self, keys):
        # boot -> system menu -> Login PIMOS -> KEYS, with the 3m probe for
        # PIMOS (OURS) on the far side.  -> (machine, window, device)
        import windev
        ev = [K.Atom('invoke_system_menu'), K.Vec([K.Atom('select'), self.jstr('Login PIMOS')])]
        for k in keys:
            if k is None:
                ev += [K.Vec([K.Atom('key'), c]) for c in K.Str('sec').codes()]
            else:
                ev += self.keys(k)
        m, r = self.boot_to_top(ev, probes=self.B3M_PROBES, boot='b3m_boot',
                                before=self.pimos_texts(self.PIMOS_OK))
        self.assertEqual(r.cause, 'would suspend')
        (p,) = self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'started'))
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        return m, p, m.get_slot(top, 'window'), windev.device(m)

    def test_win_m5_login_screen(self):
        # M5 (and M3's core): the Login PIMOS window drawn by a LIVE run.
        # Window M6's date (2026-11-25): every stage's pin moved by -941
        # dots (PINS; M6_PINS before the date), accounted by assert_date
        # (DATE): with the date's rectangle set black again the frame is
        # its M6 pin.
        # The boot of step 3l/3m (B8 probe, coordinator, the held login.com
        # menu) starts the HELD pimfep##pimos_login_requester; its held
        # initiate/1 and read/4 send create/3, set_font/2 (font:test_11.font,
        # now read from the placed HELD file), set_title/2, activate/1,
        # clear/1, show/1, putl/2, read/2, getl/2 to the standard_io_window
        # stand-in, which draws through window_pane.esp (OURS) and the
        # device (OURS) with the HELD font's glyphs.  Nothing here types the
        # strings: the prompts are the requester's pool strings, the replies
        # the 3m probe's (OURS stand-in for PIMOS, fep_services.md §7).
        # What is pinned, per stage: the window's text read back from the
        # frame by glyph matching, its label, its place, the cursor's
        # cell, and the frame's PBM sha256 and dot count; the device's
        # command log replays through winfb.run_stream to the same frame and
        # the PNG (windev.png_bytes) decodes back to it.  psi/winshot.py
        # writes these screens as PNGs.
        # Injections, observed (2026-11-25, before the step 3n merge; each
        # from a backup copy, restored by copy, cmp clean; the whole of
        # test_espc.py and test_kl0.py run each time, test_kl0 OK in all):
        #   W1 window_pane put_char draws every glyph at the row's left edge,
        #      not the cursor's dot (putl ignoring the cursor): the three
        #      stages of this test and test_win_pane FAIL, nothing else.
        #   W2 standard_io_window drawn_title draws nothing (the title
        #      not drawn): the three stages FAIL, nothing else.
        #   W3 windev glyph/6 keeps the code's low byte (a wrong code
        #      mapping: every glyph the 0xffff box): the three stages and
        #      test_win_pane FAIL, nothing else.
        #   W4 window_pane newline scrolls one row early (row + 2 < rows):
        #      the 'login' stage and test_win_pane FAIL, nothing else.
        #   W5 window_pane frame: a 1-dot border (the plan's M5 injection):
        #      the three stages and test_win_pane FAIL, nothing else.
        #   W6 standard_io_window echo draws with echo inhibited (the
        #      password shown): the 'password' stage FAILS, nothing else.
        #   W7 windev cell_of: width and height swapped: test_win_m0_font,
        #      the three stages and test_win_pane FAIL, nothing else.
        #   W8 simpos_fs: no `font` alias: test_win_m0_font ERROR, the three
        #      stages, test_step3l_b8_prompt, test_step3m_keyboard and
        #      test_step3m_local_login FAIL (the requester's font create/3
        #      fails, so its initiate/1 does), nothing else.
        #   W9 window_pane's cursor drawn by set, not exclusive_or (never
        #      erased): the three stages and test_win_pane FAIL, nothing
        #      else.
        # After the merge, test_win_m5_bridged_screen was checked against
        # W1-W9 alone (with test_fep_bridge.py): it FAILS in all but W6
        # (the bridged run's final screen has no password on it); W8 also
        # fails test_fep_bridge Scripted and Tape (the requester stops at
        # its font), test_fep_bridge OK otherwise.
        import windev
        import winfb
        for stage, (keys, lines, cell) in self.SCREENS.items():
            with self.subTest(stage=stage):
                m, p, w, dev = self.screen(keys)
                pane = m.get_slot(w, 'pane')
                g = [m.get_slot(pane, k) for k in ('x', 'y', 'w', 'h', 'cols', 'rows')]
                # 40 x 7 cells of test_11 (the held size option), centred on
                # the 1280 x 944 screen (OURS for the manipulator position)
                self.assertEqual(g, [417, 411, 446, 121, 40, 7])
                self.assertEqual((m.get_slot(pane, 'col'), m.get_slot(pane, 'row')), cell)
                n = m.get_slot(m.get_slot(p, 'context'), 'number')
                fr = dev.frame
                self.assertEqual(windev.read_cells(fr, 420, 414, 40, 1), ['Pimos remote login %d' % n])
                self.assertEqual(windev.read_cells(fr, 420, 431, 40, 7), lines)
                # nothing is drawn outside the window's rectangle and the
                # status band (window M6: rows 944-1023, its box naming
                # the requester's window, selected when shown) but the
                # empty screen's stipple (save_memory.esp clear/5, F4)
                inside = sum(bin((fr.rows[y] >> (1280 - 417 - 446)) & ((1 << 446) - 1)).count('1')
                             for y in range(411, 411 + 121))
                band = sum(bin(fr.rows[y]).count('1') for y in range(944, 1024))
                stip = sum(1 for y in range(0, 944, 8) for x in range(0 if y % 16 == 0 else 4, 1280, 8)
                           if not (417 <= x < 417 + 446 and 411 <= y < 411 + 121))
                self.assertEqual(inside + band + stip, fr.count())
                # the box: the selected window's label (decision D2 of
                # docs/simpos/interface_evidence.md, 2026-12-11; until then
                # `standard_io_window/1`)
                self.assertEqual(self.band(fr), (['USER : pmpsi'], ['SIMPOS Version V7'],
                                                 ['Pimos remote login 3']))
                self.assertEqual(set(fr.status), {winfb.OK})
                self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.PINS.get(stage))
                self.assertEqual(self.without_band(fr), self.M5_PINS.get(stage))
                self.assert_date(fr, self.M6_PINS.get(stage))
                self.assertEqual(winfb.run_stream(dev.stream_text()).pbm(), fr.pbm())
                self.assertEqual(windev.png_rows(windev.png_bytes(fr)), fr.rows)

    @staticmethod
    def without_band(fr):
        import windev
        import winfb
        g = winfb.Frame()
        g.rows = fr.rows[:944] + [0] * (len(fr.rows) - 944)
        return windev.pbm_sha256(g), g.count()

    # with the status band (window M6): 97,756 dots more than M5's pin,
    # M5_BRIDGED_PIN, which the frame with the band cleared still equals;
    # then the date (DATE): 941 fewer, M6_BRIDGED_PIN before it
    BRIDGED_PIN = ('cf925d59ba536cd1c1117021f9563f111d3c47ebb384ef7366cc96a75ca286ac', 119547)
    M6_BRIDGED_PIN = ('25829abcf636df98db0914d1713e408c92f1214c0826cbe24ca67e092823da76', 120488)
    M5_BRIDGED_PIN = ('cc775e7b285ef3385159246a07b64bde462a995bfacaa0671900401662f6bf2d', 24016)

    def bridged(self):
        # step 3n's run: the held requester logs into real PIMOS (pimm.py)
        # through the held pimfep, the PIMOS side replayed from the
        # committed tape (psi/fep_bridge.py replay, test_fep_bridge.py Tape)
        import fep_bridge
        stop, psi, left, _t = fep_bridge.replay(os.path.join(HERE, 'fep_bridge_tapes', 'login_pwd.json'))
        self.assertEqual((stop.cause, left), ('would suspend', []))
        return psi.m

    def test_win_m5_bridged_screen(self):
        # M5 on step 3n's bridged run: the same window, now holding PIMOS's
        # OWN replies (login.kl1, through the 620 wire and the held
        # pimos_remote_login_replier), not the 3m probe's.  Only the label's
        # number differs from the 'login' stage (this run's process is 8).
        # The committed PNGs of docs/simpos/screens/ decode to the pinned
        # frames.  Injections: see test_win_m5_login_screen's header (this
        # test FAILS in W1-W5 and W7-W9, OBSERVED; not in W6).
        # Window M6 (2026-11-25): the tape replays with its own user
        # (fep_bridge.tape_script: step 3m's menu select, so the window
        # is centred on the mouse's start, the old place); the frame has
        # the status band now.  M4's tape starts it with the mouse
        # (test_win_m4_console).
        import windev
        import winfb
        m = self.bridged()
        fr = windev.device(m).frame
        (p,) = self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'started'))
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        pane = m.get_slot(m.get_slot(top, 'window'), 'pane')
        self.assertEqual([m.get_slot(pane, k) for k in ('x', 'y', 'w', 'h', 'cols', 'rows')],
                         [417, 411, 446, 121, 40, 7])
        self.assertEqual(windev.read_cells(fr, 420, 414, 40, 1),
                         ['Pimos remote login %d' % m.get_slot(m.get_slot(p, 'context'), 'number')])
        self.assertEqual(windev.read_cells(fr, 420, 431, 40, 7), self.SCREENS['login'][1])
        self.assertEqual(self.band(fr), (['USER : pmpsi'], ['SIMPOS Version V7'],
                                         ['Pimos remote login 8']))
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.BRIDGED_PIN)
        self.assertEqual(self.without_band(fr), self.M5_BRIDGED_PIN)
        self.assert_date(fr, self.M6_BRIDGED_PIN)
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())
        self.assert_shots()

    def assert_shots(self):
        # the committed PNGs of docs/simpos/screens/ decode to the pinned
        # frames (psi/winshot.py writes them)
        import windev
        import winfb
        shots = os.path.join(HERE, '..', 'docs', 'simpos', 'screens')
        for name, pin in (('login_pimos_password', self.PINS['password']),
                          ('login_pimos_bridged', self.BRIDGED_PIN),
                          ('pimos_console', self.CONSOLE_PIN),
                          ('system_menu', self.MENU_PINS['boxed']),
                          ('menu_over_window', self.SHOT_PINS['over']),
                          ('create_kill_popup', self.SHOT_PINS['popup']),
                          ('rubber_band', self.SHOT_PINS['sweep']),
                          ('window_manipulator', self.SHOT_PINS['manip']),
                          ('manipulator_hide', self.SHOT_PINS['hidden']),
                          ('manipulator_reshape', self.SHOT_PINS['reshaped']),
                          ('manipulator_expand', self.SHOT_PINS['expand']),
                          ('manipulator_menu', self.SHOT_PINS['windows']),
                          ('notify_window', self.SHOT_PINS['notify']),
                          ('window_graphics', self.GRAPHICS_PIN),
                          ('window_graphics_rest', self.GRAPHICS_REST_PIN),
                          ('choice_window', self.CHOICE_PIN),
                          ('manipulator_attribute', self.SHOT_PINS['attribute']),
                          ('pmacs_editor', self.M10_PINS['pmacs']),
                          ('editor_menu', self.M10_PINS['editor_menu']),
                          ('pmacs_edit', self.M10_PINS['pmacs_edit'])):
            with open(os.path.join(shots, '%s.png' % name), 'rb') as f:
                g = winfb.Frame()
                g.rows = windev.png_rows(f.read())
            self.assertEqual((windev.pbm_sha256(g), g.count()), pin, name)

    # the M4 run's final screen (the tape's recorded screen since its live
    # re-recording, 2026-12-11); M6_CONSOLE_PIN before the date (DATE)
    CONSOLE_PIN = ('be1910137771cc89546120c5f31fa7986edabee735708f6aaa09403b9a10e633', 124883)
    M6_CONSOLE_PIN = ('2089597e94ed7f8afb41c46bc6442cf0ea92bd0c13dba18918c86662124a6145', 125824)

    def console(self):
        # window M4's run: PIMOS's shell window (104) bridged to the PSI,
        # replayed from the committed tape (test_fep_bridge.py Console)
        import fep_bridge
        stop, psi, left, t = fep_bridge.replay(
            os.path.join(HERE, 'fep_bridge_tapes', 'console_pwd.json'))
        self.assertEqual((stop.cause, left), ('would suspend', []))
        return psi, t

    def test_win_m4_console(self):
        # M4: PIMOS's console window drawn by a run whose every window
        # message is PIMOS's own (pimm.py, through the bridge, replayed
        # from psi/fep_bridge_tapes/console_pwd.json): 104, then 127
        # reshape (200, 200, 47 x 14), 130 "PIMOS CONSOLE", 132
        # font:test_11.font, 143 show, 111 "Shell>> ", 110 getl.  The PSI
        # runs them with the HELD pimfep##pimos_window_process (its
        # create_window/9, window_loop, put/2) and the HELD
        # pimfep##pimos_window / pimos_window_editor (kl1_message/2,
        # reshape, set_title, set_font, show, putb, flush, getl) on the
        # stand-ins pmacs_window, editor_text_buffer, buffer_region,
        # editor_command_interpreter, pmacs_request (OURS/INFERENCE,
        # their headers).  The user (OURS, fep_bridge.shell_events)
        # clicks in the console and types `pwd` RETURN: the getl's answer
        # is the editor's own (getl_from_buffer/3 after carriage_return's
        # after-demon), and PIMOS's reply is drawn after it.
        # Injections, OBSERVED (2026-11-25, after merging master 10884b99;
        # each from a backup copy, restored by copy, cmp clean; run each
        # time: test_espc.py Window, test_fep_bridge.py, test_kl0.py; the
        # rest of the window tests and test_fep_bridge OK unless listed):
        #   J1 kl0 blt 69 not_equal_string always fails: this test,
        #      test_fep_bridge Console.test_replay and test_kl0
        #      Table.test_step3c_cells FAIL.
        #   J2 pmacs_window set_font/2 drops the font (the plan's M4
        #      injection): this test ERROR (the font slot 0), nothing else:
        #      the dots are the same, test_11 being the device's default.
        #   J3 pmacs_window get_interpreter/2 answers the editor (the plan's
        #      M3 injection): this test, test_win_m6_selection and
        #      Console.test_replay FAIL.
        #   J4 standard_editor carriage_return/1 inserts no line end (code
        #      10): this test and Console.test_replay FAIL (the 110 is
        #      never answered).
        #   J5 coordinator: mouse#l on a window does nothing:
        #      test_win_m6_selection FAILS, nothing else.
        #   J6 coordinator: mouse#l selects the newest window, not the one
        #      under the mouse (the plan's M6 injection, in this form):
        #      test_win_m6_selection FAILS, nothing else.
        #   J7 menu_pane: the box drawn by set, not exclusive_or:
        #      test_win_m6_system_menu FAILS, nothing else.
        #   J8 status_band: the band 40 rows high, not 80: this test, the
        #      three stages of test_win_m5_login_screen,
        #      test_win_m5_bridged_screen and test_win_m6_system_menu FAIL.
        # Window M6's date (2026-11-25): this run's frame has 941 dots
        # fewer than CONSOLE_PIN had before it (now M6_CONSOLE_PIN), the
        # band's date; assert_date and DATE account for it.
        #   J9 pmacs_request: the argument read from the stored vector again
        #      (the backtracking bug, pmacs_request.esp's head): this test,
        #      test_win_m6_selection and Console.test_replay FAIL.
        import windev
        import winfb
        psi, t = self.console()
        m = psi.m
        fr = windev.device(m).frame
        C = K.ClassRef('simpos##coordinator')
        ws = self._walk(m.get_slot(C, 'windows'))
        self.assertEqual([w.cid for w in ws], ['pimfep##pimos_window', 'simpos##standard_io_window'])
        pane = m.get_slot(ws[0], 'pane')
        self.assertEqual([m.get_slot(pane, k) for k in ('x', 'y', 'w', 'h', 'cols', 'rows')],
                         [200, 200, 523, 219, 47, 14])
        # 132's font, through the held editor's set_font/4 (blt 69): the
        # window's font is the font object of font:test_11.font, 11 x 14
        # (the device's default is also test_11, so the dots alone would
        # not show a dropped font)
        f = m.get_slot(ws[0], 'font')
        self.assertEqual((f.cid, K.resolve(m.get_slot(f, 'name')).text,
                          m.get_slot(f, 'width'), m.get_slot(f, 'height')),
                         ('simpos##font', 'font:test_11.font', 11, 14))
        self.assertEqual(windev.read_cells(fr, 203, 203, 47, 1), ['PIMOS CONSOLE'])
        self.assertEqual(windev.read_cells(fr, 203, 220, 47, 4), [
            'Shell>> pwd',
            ' The value of task: directory is ">sys>user>pmp',
            'si" .',
            'Shell>> #'])
        self.assertEqual(windev.read_cells(fr, 203, 276, 47, 10), [''] * 10)
        # the login window is where the menu's click put it, untouched
        self.assertEqual(windev.read_cells(fr, 758, 547, 40, 1), ['Pimos remote login 8'])
        # the left button in the console selected it (window M6)
        self.assertIs(m.get_slot(C, 'selected'), ws[0])
        # the box: the selected window's label (decision D2, 2026-12-11:
        # `PIMOS CONSOLE`, PIMOS's 130; until then `pmacs_window/2`)
        self.assertEqual(self.band(fr, 14), (['USER : pmpsi'], ['SIMPOS Version V7'],
                                             ['PIMOS CONSOLE']))
        # the tape's script (fep_bridge.py): the login by the menu, the
        # shell's line after a click in the login window and one in the
        # console; the keys reach the console only by that last click
        self.assertEqual(t['script']['login'][:2], [['mouse', 'rr', 640, 560], ['mouse', 'l', 978, 605]])
        self.assertEqual(t['script']['shell'], [['mouse', 'l', 900, 620], ['mouse', 'l', 300, 300]]
                         + [['key', c] for c in K.Str('pwd').codes() + [13]])
        self.assertEqual(t['result']['user_at'], [6, 19])
        self.assertEqual((psi.user_at, psi.shell_at), (6, 19))
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.CONSOLE_PIN)
        self.assert_date(fr, self.M6_CONSOLE_PIN)
        # the tape's result: re-recorded live 2026-12-11 (LINK.pkl,
        # docs/simpos/interface_evidence.md "Tapes"), the frame this replay
        # draws (until then a frame from before the band's date)
        self.assertEqual(t['result']['screen'], dict(sha256=self.CONSOLE_PIN[0], dots=self.CONSOLE_PIN[1]))
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())
        self.assertEqual(windev.png_rows(windev.png_bytes(fr)), fr.rows)

    def test_win_m6_selection(self):
        # M6: mouse#l selects the window under the mouse, and the keys go
        # to the selected window.  The M4 run's script with the console
        # click left out: the click in the login window selects the
        # requester (its window, under the mouse), so `pwd` goes to it, not
        # to the console: the PSI never answers the console's 110 (no
        # {28, 1, "pwd"}), the console shows no echo, and the requester,
        # its wait/1 answered, exits (the band's box cleared).  PIMOS's
        # side is fed from the tape regardless (its later texts appear
        # unasked).  With mouse#l a no-op, or selecting the newest window
        # whatever is under the mouse, the keys reach the console and
        # this test fails (J5, J6 in test_win_m4_console's header).
        import json
        import fep_bridge as FB
        import windev
        with open(os.path.join(HERE, 'fep_bridge_tapes', 'console_pwd.json')) as f:
            t = json.load(f)
        psi = FB.PsiSide(script=dict(login=t['script']['login'],
                                     shell=[['mouse', 'l'] + list(FB.LOGIN_WINDOW_AT)]
                                     + FB.key_script('pwd')))
        tape, sent = list(t['exchanges']), []

        def exchange(out):
            sent.extend(FB.show(r) for r in out)
            return [bytes.fromhex(r) for r in tape.pop(0)['to_psi']] if tape else []
        self.assertEqual(psi.run(exchange).cause, 'would suspend')
        self.assertNotIn([28, 0, 1, FB.fepm.jis('pwd')], sent)
        fr = windev.device(psi.m).frame
        self.assertEqual(windev.read_cells(fr, 203, 220, 47, 1)[0][:9], 'Shell>>  ')
        C = K.ClassRef('simpos##coordinator')
        self.assertEqual([w.cid for w in self._walk(psi.m.get_slot(C, 'windows'))], ['pimfep##pimos_window'])
        self.assertEqual(psi.m.get_slot(C, 'selected'), 0)

    # window M6: (sha256, dots) of the boot screen with the system menu
    # open at fep_bridge.MENU_AT, and with "Login PIMOS" boxed
    MENU_PINS = {
        'open': ('0131f9b3851362fc14fff62ee11788d9234141cd578f39d9cb1edbf3605a18ae', 124014),
        'boxed': ('483128c432a309400e34f4e16bc45905f0c95b472420ad82dd42522a2d2d9c0f', 124306),
    }
    # before the band's date (DATE)
    M6_MENU_PINS = {
        'open': ('af9b2f267588f796b0b6aac1b1f7e88f8606d2f9b1680bf67ef856ac34db50b7', 124955),
        'boxed': ('4d980762d6ac09636944e83b76d89ef672e8d74d155aedc14101f345049b1f10', 125247),
    }

    def menu_run(self, *events):
        import fep_bridge
        import windev
        psi = fep_bridge.PsiSide()
        psi.user = list(events)
        stop = psi.run(lambda out: [])
        self.assertEqual(stop.cause, 'would suspend')
        return psi.m, windev.device(psi.m).frame

    def test_win_m6_system_menu(self):
        # M6: the system menu drawn when invoked, by the mouse (OURS event
        # form {mouse, Button, X, Y} / {move, X, Y}, coordinator.esp): the
        # right button opens it with its top-left at the mouse
        # (menu_pane.esp), titled SYSTEM MENU, the HELD me:login.com's
        # items in its two columns (7 + 3); moving onto an item boxes it
        # (exclusive_or, so moving off erases the box exactly); the left
        # button on "Login PIMOS" closes the menu and starts the HELD
        # pimfep##pimos_login_requester, whose window is centred on the
        # click.  Injections: test_win_m4_console's header (J7, J8).
        import fep_bridge as FB
        import windev
        x, y = FB.MENU_AT
        move = lambda px, py: K.Vec([K.Atom('move'), px, py])   # noqa: E731
        m, fr = self.menu_run(FB.mouse('rr', x, y))
        pin_open = (windev.pbm_sha256(fr), fr.count())
        self.assertEqual(pin_open, self.MENU_PINS['open'])
        self.assert_date(fr, self.M6_MENU_PINS['open'])
        M = m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane')
        self.assertEqual([K.resolve(m.get_slot(M, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                         [x, y, 499, 135, 581])
        self.assertEqual(windev.read_cells(fr, x + 3, y + 3, 11, 1), ['SYSTEM MENU'])   # left-aligned (F1)
        cols = [['debugger', 'pmacs', 'file ', 'librarian', 'shell', 'spooler', 'pattern editor'],
                ['Pseudo Multi-PSI', 'Login PIMOS', '(Pseudo)Multi-PSI Installer']]
        cx = x + 2
        for col, w in zip(cols, (176, 319)):
            for r, label in enumerate(col):
                lx = cx + (w - 11 * len(label)) // 2
                self.assertEqual(windev.read_cells(fr, lx, 581 + 16 * r + 1, len(label), 1),
                                 [label.rstrip()], label)
            cx += w
        # boxed: the item's 1-dot rectangle, column 2 row 2; since F2
        # (interface_evidence.md) it fits the item's text, `Login PIMOS`
        # (11 cells of 11 dots) and half a cell either side, centred in the
        # 319-dot column as the text is (menu_pane.esp box/2)
        m, fb = self.menu_run(FB.mouse('rr', x, y), move(*FB.LOGIN_ITEM_AT))
        self.assertEqual((windev.pbm_sha256(fb), fb.count()), self.MENU_PINS['boxed'])
        self.assert_date(fb, self.M6_MENU_PINS['boxed'])
        bx, by, bw, bh = x + 2 + 176 + (319 - 121) // 2 - 11 // 2, 581 + 16, 121 + 11, 16
        diff = [fr.rows[i] ^ fb.rows[i] for i in range(1024)]
        for yy in range(by, by + bh):
            span = ((1 << bw) - 1) if yy in (by, by + bh - 1) else (1 << (bw - 1)) | 1
            self.assertEqual(diff[yy], span << (1280 - bx - bw), yy)
        self.assertEqual(sum(bin(d).count('1') for d in diff), 2 * bw + 2 * (bh - 2))
        # moved off every item: the box erased, the frame the open menu's
        m, fo = self.menu_run(FB.mouse('rr', x, y), move(*FB.LOGIN_ITEM_AT), move(x + 10, y + 134))
        self.assertEqual((windev.pbm_sha256(fo), fo.count()), pin_open)
        # the left button on the item: the menu closed, the requester started
        m, fl = self.menu_run(FB.mouse('rr', x, y), FB.mouse('l', *FB.LOGIN_ITEM_AT))
        (p,) = self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'started'))
        self.assertEqual(m.get_slot(K.ClassRef('simpos##coordinator'), 'menu_pane'), 0)
        top = K.deref(K.resolve(m.get_slot(m.get_slot(p, 'invocation_stack'), 'elements')).args[0])
        pane = m.get_slot(m.get_slot(top, 'window'), 'pane')
        self.assertEqual([m.get_slot(pane, k) for k in ('x', 'y')], [755, 544])
        # the menu's rectangle left of the new window is the empty screen
        # again: nothing but its stipple (save_memory.esp clear/5, F4)
        self.assertEqual([(xx, yy) for yy in range(y, y + 135) for xx in range(x, 755)
                          if (fl.rows[yy] >> (1279 - xx) & 1)
                          != (yy % 8 == 0 and xx % 8 == (0 if yy % 16 == 0 else 4))], [])


    def test_standin_refusals_loud(self):
        # espc's refusals in a stand-in fail loud (espc.standins,
        # check_standin_refusals, 2026-11-25): only the listed HELD-SOURCE
        # bodies of KNOWN_STANDIN_REFUSALS are refused, every entry of the
        # list is still refused (none stale), and a new refusal, here
        # a variable as a goal (call/1), is a CompileRefusal naming
        # the predicate.  Until T5 (2026-12-03) the probe was date_time's
        # first get_value/8 (`/ 3600000`, an immediate above 255, which
        # now takes the register form), and the list held pathname's
        # append_names/3 and set_names/3 (set_substring/4 compiles since).
        # Injection, OBSERVED (2026-11-25, from a backup copy, restored by
        # copy, cmp clean): E1 check_standin_refusals a no-op: this test
        # FAILS, nothing else in this file or test_kl0.py.
        refused = {(t.id, k[0], k[1]) for t in self.ts for k, _w, _d in t.refusals}
        self.assertEqual(refused, espc.KNOWN_STANDIN_REFUSALS)
        text = """class probe_clock has
:hour(Class, T, H) :- T, H = 1;
end.
"""
        ts, failed = espc.compile_text(text, 'simpos')
        self.assertFalse(failed)
        with self.assertRaises(espc.CompileRefusal) as e:
            espc.check_standin_refusals(ts, 'probe_clock.esp')
        self.assertIn('simpos##probe_clock refuses hour/3: call/1', str(e.exception))

    def test_espc_swallowed_head(self):
        # espc fails loud on a clause whose head was swallowed by the
        # comment line before it (espc.compile_text: source_refusals,
        # swallowed_heads; 2026-11-25).  Until then the body compiled with
        # no complaint: in the method part as a local clause outside the
        # local part, dropped by the parser (`unparsed`, never reported);
        # in the local part as a clause headed by ','/2, or, for a body of
        # one goal, as a fact.  Each of the four forms below is now a
        # CompileRefusal; the stand-ins and every test program still
        # compile (standins() in setUpClass).  Injections, OBSERVED
        # (2026-11-25, from a backup copy, restored by copy, cmp clean):
        #   E2 source_refusals answers [] and swallowed_heads [] (the old
        #      behaviour): this test FAILS, nothing else in this file,
        #      test_kl0.py or test_fep_bridge.py.
        #   E3 swallowed_heads alone answers []: this test FAILS (the
        #      one-goal body in the local part, which only the source text
        #      shows), nothing else.
        def compiled(part, body):
            if part == 'local':
                text = "class t has\n:ok(C) :- true;\nlocal\n%s\nbar(_);\nbaz(_);\nend.\n" % body
            else:
                text = "class t has\n:ok(C) :- true;\n%s\nlocal\nbar(_);\nbaz(_);\nend.\n" % body
            return espc.compile_text(text, 'user')
        for part, body, why in (
                ('method', '% the head  :foo(C, X) :-\n        bar(X), baz(X);', 'outside the local part'),
                ('method', '% the head  :foo(C, X) :- !,\n        bar(X);', 'outside the local part'),
                ('local', '% the head  foo(X) :-\n        bar(X), baz(X);', 'a clause headed by ,/2'),
                ('local', '% the head  foo(X) :-\n        bar(X);', 'a comment ending as a clause head')):
            with self.assertRaises(espc.CompileRefusal, msg=body) as e:
                compiled(part, body)
            self.assertEqual(e.exception.construct, 'source')
            self.assertIn(why, str(e.exception))
        # the same with the head on its own line compiles
        ts, failed = compiled('local', '% the head\nfoo(X) :-\n        bar(X), baz(X);')
        self.assertFalse(failed)
        self.assertIn(('foo', 1), [(p.name, p.arity) for p in ts[0].preds() if p is not None])

    def test_win_m6_date(self):
        # M6, the band's date source: date_time get_value/8 and set_count/3
        # (INTERPOLATED from cil/src/ms_ist.esp:735-742, HELD-SOURCE; the
        # calendar OURS, day 0 = 01-Jan-1901 as PIMOS counts) against
        # Python's calendar, across 1901, the banner day 33742 (fep.py
        # DATE, the PSI's default), the leap day of 2000 and the end of a
        # day; the band's weekday (status_band.esp) is pinned through DATE
        # in every band pin.  Injections, OBSERVED (2026-11-25, re-run at
        # the final commit; from a backup copy, restored by copy, cmp
        # clean; Window, test_fep_bridge.py and test_kl0.py run, all else
        # OK):
        #   D1 the calendar counted from 1900: this test, the three M5
        #      stages, the bridged screen, M4, the system menu,
        #      test_win_m7_save_areas and test_win_m6_create_kill FAIL.
        #   D2 the weekday off by one ((N + 3) mod 7): the same set
        #      without this test (it does not read the weekday).
        import datetime
        sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
        import fep
        m = self.fs_machine()
        self.assertEqual([m.get_slot(K.ClassRef('simpos##date_time'), k) for k in ('date', 'time')],
                         [fep.DATE, 0])
        for d, t in ((0, 0), (33742, 0), (33742, 45296789), (36218, 1), (36524, 86399999),
                     (36583, 1), (40000, 0)):
            m.reset()
            ((D,),) = K.call_class_method(m, 'simpos##date_time', 'create', [K.Var()])
            m.reset()
            self.assertTrue(any(True for _ in m.solve_send(D, 'set_count', [d, t, D])))
            m.reset()
            regs = [K.Var() for _ in range(7)]
            self.assertTrue(any(True for _ in m.solve_send(D, 'get_value', regs + [D])))
            got = [K.resolve(v) for v in regs]
            dd = datetime.datetime(1901, 1, 1) + datetime.timedelta(days=d, milliseconds=t)
            self.assertEqual(got, [dd.year, dd.month, dd.day, dd.hour, dd.minute, dd.second,
                                   dd.microsecond // 1000], (d, t))
        self.assertEqual((datetime.date(1901, 1, 1) + datetime.timedelta(fep.DATE)).strftime('%d-%b-%y %A'),
                         self.DATE[:18])

    def later_run(self, first, *then):
        # window M6/M7: FIRST given at the first quiet moment (as
        # menu_run), each batch of THEN at the next one, after the
        # processes the batch before started have drawn (fep_bridge's
        # shell batch, its getl condition set, refilled from THEN).  ->
        # (machine, frame, the refusal that ended the run)
        import fep_bridge
        import windev
        psi = fep_bridge.PsiSide()
        psi.user, rest = list(first), [list(b) for b in then]

        def exchange(out):
            if rest and not psi.shell:
                psi.shell, psi.getl = rest.pop(0), True
            return []
        stop = psi.run(exchange)
        self.assertEqual((rest, psi.shell), ([], []))
        return psi.m, windev.device(psi.m).frame, stop

    # window M6/M7 screens (psi/winshot.py): the event batches (later_run)
    # and the frames' pins
    @staticmethod
    def shot_events():
        import fep_bridge as FB
        L = FB.mouse
        login = [L('rr', *FB.MENU_AT), L('l', *FB.LOGIN_ITEM_AT)]
        pop = [L('rr', 200, 150), L('l', 500, 195)]
        return dict(
            over=lambda: (login, [L('rr', 700, 500)]),
            popup=lambda: (login, pop),
            sweep=lambda: (login, pop + [L('l', 540, 220), L('l', 600, 500),
                                         K.Vec([K.Atom('move'), 900, 600])]),
            # window M7 (test_win_m7_manip): the manipulator open over
            # window 2; window 2 hidden under window 1; window 2 reshaped
            manip=lambda: (login, Window.manip_events()['two'], Window.manip_events()['menu']),
            hidden=lambda: (login, Window.manip_events()['two'], Window.manip_events()['hide']),
            reshaped=lambda: (login, Window.manip_events()['two'], Window.manip_events()['reshape']),
            # window M7's other items and permissions (test_win_m7_items,
            # test_win_m7_permissions): EXPAND; MENU's submenu; the
            # notify window of window 2, covered as it writes
            expand=lambda: (login, Window.manip_events()['two'], Window.manip_events()['move'],
                            Window.manip_events()['expand']),
            windows=lambda: (login, Window.manip_events()['two'], Window.manip_events()['windows']),
            notify=lambda: (login, Window.manip_events()['two'], Window.permission('notify'),
                            Window.manip_events()['late']),
            # window M9 (test_win_m9_attribute): the manipulator's
            # ATTRIBUTE sheet open on window 2
            attribute=lambda: (login, Window.manip_events()['two'], Window.manip_events()['attribute']))

    # PERMISSION's submenu items (manip_events' `permission`), for window 2
    @staticmethod
    def permission(name):
        import fep_bridge as FB
        i = ('out', 'wait', 'show', 'notify').index(name)
        return Window.manip_events()['permission'] + [FB.mouse('l', 760, 705 + 7 + 16 * i)]

    SHOT_PINS = {
        'over': ('bb432efc1f3f3023c7cb36767fdcd6a53f1bc37f561df9036ce02d9e92808c63', 121203),
        'popup': ('cbbe0c77f0547878e30ad05ce6f9ee7e66f5564b28dec1f1efb7e0f3bafa9528', 119193),
        'sweep': ('46bf0f84f6196055da27924eebd102d3f3cd8b5139343b68a418ea0066364dab', 118436),
        # window M7, the manipulator (test_win_m7_manip)
        # (window M9: nine items, ATTRIBUTE added; was e7201fee..., 106,491)
        'manip': ('2bcdc5032179cf1661c392eb8a8abc568080fb3f5395dadb4fedb1141246c7c6', 123200),
        'hidden': ('27f3ce47008597f076ee54fad6236ed9d08f05bacccfbee3b5bab7a0b3c61752', 120534),
        'reshaped': ('0f7d782da735df571def97d94b27b6b2eabddaf03336a49699fed802bbe0bf35', 120572),
        # window M7's other items and the notify window
        'expand': ('300dbfe638d9b7984eaf807680fe7521dee76e5d02db21324802b827908868df', 116736),
        'windows': ('fd95f74a1eed522c92d786be8c361b11a62f3f62077415a3961a613b7ccae309', 121696),
        'notify': ('c1f5e0076d7baf02b596b0171d980e1a72cb5bd2b1e3de077908959304fe1431', 122667),
        # window M9, the manipulator's ATTRIBUTE sheet (test_win_m9_attribute)
        'attribute': ('54a093a6d94a5c321af95a8e3eed686976611c80dec4a6ec72a7426609bc7f49', 122735),
    }

    def test_win_m6_create_kill(self):
        # M6, create and kill from the system menu (coordinator.esp head:
        # SCREENSHOT simpos.wmv@49-60, prolog.wmv@14-15, the sequence
        # INFERENCE; the sweep by two corners as TM-125 p8's RESHAPE,
        # PRINTED-INTERFACE).  With a Login PIMOS window shown, choosing
        # the item again opens a pop-up titled `Login PIMOS` with `create`
        # and `kill` at the mouse; `create`, a corner, a move: the outline
        # is exactly a 1-dot rectangle (exclusive_or) between the corner
        # and the mouse; the other corner: the outline erased and a second
        # held requester started, its window at the outline's top-left;
        # then `kill` on the same item: the newest requester is
        # exterminated and its window restores what it covered (the first
        # window), exactly.  Injections, OBSERVED (2026-11-25; each from a
        # backup copy, restored by copy, cmp clean; Window,
        # test_fep_bridge.py and test_kl0.py run, all else OK):
        #   R1 the outline's top edge drawn by set, not exclusive_or: this
        #      test FAILS, nothing else.
        #   R2 coordinator running/4 never finds a shown program (the item
        #      always starts it, no pop-up): this test ERRORS, nothing
        #      else.
        #   R3 window_pane ignores the swept placement (the window centred
        #      on the mouse): this test FAILS, nothing else.
        #   R4 coordinator cursor_aside/1 a no-op: this test FAILS,
        #      nothing else.
        # Found wrong by a probe then, fixed and pinned in window M7: keys
        # typed after `create` went first to the older requester
        # (test_win_m7_keyboard_focus); a kill under a newer window put
        # stale dots over it (test_win_m7_manip).  This test's pins did
        # not move.
        import fep_bridge as FB
        import windev
        import winfb
        L = FB.mouse
        mv = lambda px, py: K.Vec([K.Atom('move'), px, py])   # noqa: E731
        C = K.ClassRef('simpos##coordinator')
        x, y = FB.MENU_AT
        login = [L('rr', x, y), L('l', *FB.LOGIN_ITEM_AT)]
        m, before, _ = self.later_run(login)
        # the pop-up: the system menu at (200, 150), Login PIMOS (column 2,
        # row 2) at (500, 195)
        pop = [L('rr', 200, 150), L('l', 500, 195)]
        m, fp, stop = self.later_run(login, pop)
        self.assertEqual(stop.cause, 'would suspend')
        P = m.get_slot(C, 'menu_pane')
        self.assertEqual([K.resolve(m.get_slot(P, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                         [500, 195, 147, 55, 216])
        self.assertEqual(windev.read_cells(fp, 503, 198, 11, 1), ['Login PIMOS'])   # title left-aligned (F1)
        self.assertEqual(windev.read_cells(fp, 502 + 38, 217, 6, 1), ['create'])
        self.assertEqual(windev.read_cells(fp, 502 + 49, 233, 4, 1), ['kill'])
        self.assertEqual(K.resolve(m.get_slot(C, 'dialogue')).args[0], K.Atom('which'))
        self.assertEqual((windev.pbm_sha256(fp), fp.count()), self.SHOT_PINS['popup'])
        # create, the first corner, a move: the outline only
        corner = pop + [L('l', 540, 220), L('l', 600, 500)]
        m, f1, _ = self.later_run(login, corner)
        m, f2, _ = self.later_run(login, corner + [mv(900, 600)])
        self.assertEqual(f1.rows, before.rows)
        bw, bh = 301, 101
        for yy in range(500, 601):
            span = ((1 << bw) - 1) if yy in (500, 600) else (1 << (bw - 1)) | 1
            self.assertEqual(f1.rows[yy] ^ f2.rows[yy], span << (1280 - 600 - bw), yy)
        self.assertEqual(sum(bin(a ^ b).count('1') for a, b in zip(f1.rows, f2.rows)), 2 * bw + 2 * (bh - 2))
        self.assertEqual((windev.pbm_sha256(f2), f2.count()), self.SHOT_PINS['sweep'])
        # the other corner: the outline gone, the second window at (600,
        # 500), the same frame as with no move at all
        done = corner + [mv(900, 600), mv(1100, 700), L('l', 1000, 640)]
        m, fd, stop = self.later_run(login, done)
        self.assertEqual(stop.cause, 'would suspend')
        m0, fd0, _ = self.later_run(login, corner + [L('l', 1000, 640)])
        self.assertEqual(fd.rows, fd0.rows)
        ws = self._walk(m.get_slot(C, 'windows'))
        self.assertEqual(len(ws), 2)
        pane = m.get_slot(ws[0], 'pane')
        self.assertEqual([m.get_slot(pane, k) for k in ('x', 'y', 'w', 'h')], [600, 500, 446, 121])
        self.assertEqual(windev.read_cells(fd, 603, 503, 40, 1), ['Pimos remote login 6'])
        self.assertEqual(windev.read_cells(fd, 603, 520, 40, 2), ['Enter FEP node name--------->#', ''])
        self.assertEqual(self.band(fd)[2], ['Pimos remote login 6'])
        self.assertEqual(m.get_slot(C, 'placement'), K.NIL)
        # kill: the newest requester dead, its window gone, the first
        # window's dots back (its cursor taken off when the second was
        # drawn, coordinator cursor_aside/1; the band's box cleared)
        kill = [L('rr', 100, 100), L('l', 400, 145), L('l', 440, 188)]
        m, fk, stop = self.later_run(login, done, kill)
        self.assertEqual(stop.cause, 'would suspend')
        (w1,) = self._walk(m.get_slot(C, 'windows'))
        self.assertEqual([m.get_slot(m.get_slot(w1, 'pane'), k) for k in ('x', 'y')], [755, 544])
        p2 = self._walk(m.get_slot(C, 'started'))[0]
        self.assertEqual(m.get_slot(p2, 'status'), K.Atom('nil'))
        self.assertEqual(m.get_slot(C, 'selected'), 0)
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 2, [1077, 564, 11, 14, 0, 0])      # the cursor off
        want.command(winfb.FILL << 4 | 0, [296, 972, 440, 18, 0, 0])     # the box cleared (row 2, F3)
        self.assertEqual(fk.rows, want.rows)
        # the first window lies on the empty screen: no area (save_under's
        # rule since the window clean-up milestone, 2026-12-13; one before)
        self.assertEqual(len(self._walk(m.get_slot(K.ClassRef('simpos##save_memory'), 'used'))), 0)
        self.assertEqual(set(fk.status) | set(fd.status), {winfb.OK})

    @staticmethod
    def saves(m):
        import windev
        import winfb
        return [winfb.mnemonic(op, a) for op, a in windev.device(m).log
                if op >> 4 in (winfb.SAVE, winfb.RESTORE)]

    def test_win_m7_save_areas(self):
        # M7, save areas (save_memory.esp, OURS allocation; TM-225 p10 and
        # TM-126 p5 PROSE, window.md §4.1): a pop-up saves the dots under
        # it before it is drawn and restores them when it closes, through
        # winfb's save/restore (simpos##bitmap_display save/7, restore/3,
        # psi/windev.py; bsv/WinFbBox.bsv runs both in lockstep).  The
        # SYSTEM MENU is opened OVER the Login PIMOS window (its border,
        # label, prompt and the selected window's block cursor), so a
        # clear would not give back the frame.  The frame after open +
        # close equals the frame before the open, closed four ways: a click
        # off the items, with an item boxed first, a menu clamped at the
        # right edge, and a click on an item (shell: its class is not
        # loaded, so the start refuses loudly, after the restore).  The
        # window's own area stays in use; out of save memory is a loud
        # refusal (winfb BADSAVE), never a silent clear.
        # Injections, OBSERVED (2026-11-25, re-run at the final commit
        # with every window test in place; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   S1 menu_pane erase/1 clears its rectangle (fill reset, M6's
        #      way) instead of restoring: this test and
        #      test_win_m6_create_kill FAIL.
        #   S2 save_memory always gives slot 0 (a later save replaces an
        #      earlier one's entry): this test, test_win_m6_selection and
        #      test_win_m6_create_kill FAIL.
        #   S3 save_memory restores by exclusive_or, not copy: this test,
        #      test_win_pane, the three M5 stages, the bridged screen, M4,
        #      the system menu and test_win_m6_create_kill FAIL.
        import fep_bridge as FB
        import windev
        import winfb
        x, y = FB.MENU_AT
        login = [FB.mouse('rr', x, y), FB.mouse('l', *FB.LOGIN_ITEM_AT)]
        m, before, stop = self.later_run(login)
        self.assertEqual(stop.cause, 'would suspend')
        # (the Login PIMOS window, made on the empty screen, saves nothing
        # under it since the window clean-up milestone, 2026-12-13:
        # save_memory.esp save_under/6; a third save, slot 0, before)
        self.assertEqual(self.saves(m), ['save 0 640 560 499 135 0', 'restore 0 copy'])
        self.assertEqual(windev.read_cells(before, 758, 564, 40, 2),
                         ['Enter FEP node name--------->#', ''])
        # the menu at (700, 500) covers the window's left part: what is
        # under it is not blank (border, label, prompt, cursor; and since
        # 2026-12-11 the empty screen's stipple, F4: 3,005 before)
        under = sum(bin((before.rows[j] >> (1280 - 700 - 499)) & ((1 << 499) - 1)).count('1')
                    for j in range(500, 635))
        self.assertEqual(under, 3402)
        m, opened, stop = self.later_run(login, [FB.mouse('rr', 700, 500)])
        self.assertEqual(self.saves(m)[2:], ['save 0 700 500 499 135 0'])
        self.assertNotEqual(opened.rows, before.rows)
        self.assertEqual((windev.pbm_sha256(opened), opened.count()), self.SHOT_PINS['over'])
        move = lambda px, py: K.Vec([K.Atom('move'), px, py])   # noqa: E731
        for name, then, at in (
                ('off the items', [FB.mouse('l', 705, 505)], (700, 500)),
                ('boxed, then outside', [move(720, 525), FB.mouse('l', 1100, 900)], (700, 500)),
                ('clamped', [FB.mouse('l', 1100, 900)], (781, 520))):
            # the right button at (1100, 520) for the clamped menu
            m, closed, stop = self.later_run(login, [FB.mouse('rr', 1100 if name == 'clamped' else at[0], at[1])]
                                             + then)
            self.assertEqual(stop.cause, 'would suspend', name)
            # (slot 0 at word 0 since the window clean-up milestone,
            # 2026-12-13: the window under it holds no area; slot 1 at word
            # 3,388 before)
            self.assertEqual(self.saves(m)[2:], ['save 0 %d %d 499 135 0' % at, 'restore 0 copy'], name)
            self.assertEqual(closed.rows, before.rows, name)
            self.assertEqual(len(self._walk(m.get_slot(K.ClassRef('simpos##save_memory'), 'used'))),
                             0, name)
        # (the item was `librarian` until 2026-12-02, when the Librarian
        # program was made, psi/readme/librarian_program.md, then `shell`
        # until 2026-12-10, when the shell was made, psi/readme/
        # simpos_shell.md, then `spooler` until 2026-12-26, when the spooler
        # manipulator was made: now `pattern editor` (pattern_editor), the
        # last row, its class hidden for the test)
        import simpos_tools
        with simpos_tools.class_not_loaded('pattern_editor'):
            m, closed, stop = self.later_run(login, [FB.mouse('rr', 700, 500), FB.mouse('l', 720, 626)])
            # get_class_object/3 fails on it (owner 2026-12-27; a refusal
            # before): the menu closes, nothing starts, and the coordinator
            # goes on (the menu opens again)
            _m2, opened2, stop2 = self.later_run(login, [FB.mouse('rr', 700, 500), FB.mouse('l', 720, 626),
                                                         FB.mouse('rr', 700, 500)])
        self.assertEqual((stop.cause, stop2.cause), ('would suspend', 'would suspend'))
        self.assertEqual(closed.rows, before.rows)
        self.assertEqual(opened2.rows, opened.rows)
        # out of save memory: loud.  A full-screen area is 80 x 944 =
        # 75,520 words: more than the board's 65,536 (BADSAVE on a
        # board-sized device, winfb.BOARD_SAVE_WORDS), within the software
        # model's 1,310,720 (owner 2026-12-13, window.md "Save memory
        # size"); a seventeenth area is BADSAVE on both
        old = windev.SAVE_WORDS
        windev.SAVE_WORDS = winfb.BOARD_SAVE_WORDS
        try:
            m = self.fs_machine()
            with self.assertRaises(K.Refusal) as e:
                K.call_class_method(m, 'simpos##save_memory', 'save', [0, 0, 1280, 944, K.Var()])
            self.assertEqual(e.exception.detail, 'bitmap_display save/7: winfb status 4')
        finally:
            windev.SAVE_WORDS = old
        m = self.fs_machine()
        ((_x, _y, _w, _h, area),) = K.call_class_method(m, 'simpos##save_memory', 'save', [0, 0, 1280, 944, K.Var()])
        self.assertEqual(str(K.deref(area)), '[0,0,75520]')
        m = self.fs_machine()
        for i in range(16):
            K.call_class_method(m, 'simpos##save_memory', 'save', [0, 0, 16, 1, K.Var()])
        with self.assertRaises(K.Refusal) as e:
            K.call_class_method(m, 'simpos##save_memory', 'save', [0, 0, 16, 1, K.Var()])
        self.assertEqual(e.exception.detail, 'bitmap_display save/7: winfb status 4')
        # the refused command is logged (and refused again on a replay)
        self.assertEqual(self.saves(m)[-2:], ['save 15 0 0 16 1 15', 'save 16 0 0 16 1 16'])

    # window M7, the manipulator and keyboard focus (coordinator.esp "THE
    # STACK", "THE MANIPULATOR"; standard_io_window.esp "Window M7"): the
    # event batches (later_run) of test_win_m7_manip,
    # test_win_m7_keyboard_focus and psi/winshot.py.  Window 1 is the Login
    # PIMOS window at (755, 544); window 2, a second requester made by
    # create/kill's `create` at (600, 500), covers its top-left corner.
    # The middle button at (620, 560), on window 2, opens the manipulator
    # there: SHOW, HIDE, RESHAPE, MOVE, items 16 dots apart from y 581.
    @staticmethod
    def manip_events():
        import fep_bridge as FB
        L = FB.mouse
        mv = lambda px, py: K.Vec([K.Atom('move'), px, py])   # noqa: E731
        item = lambda i: L('l', 700, 588 + 16 * i)             # noqa: E731
        menu = L('m', 620, 560)
        return dict(
            login=[L('rr', *FB.MENU_AT), L('l', *FB.LOGIN_ITEM_AT)],
            two=[L('rr', 200, 150), L('l', 500, 195), L('l', 540, 220), L('l', 600, 500),
                 L('l', 1000, 640)],
            menu=[menu],
            hide=[menu, item(1)],
            show=[menu, item(0)],
            move=[menu, item(3), mv(300, 300), L('l', 100, 100)],
            # MOVE of the covered window 1: the manipulator opened on its
            # uncovered part (clamped at the right edge, at x 1056), MOVE
            move1=[L('m', 1100, 600), L('l', 1180, 676), L('l', 100, 100)],
            reshape=[menu, item(2), L('l', 100, 100), mv(300, 250), L('l', 500, 300)],
            reshape_band=[menu, item(2), L('l', 100, 100), mv(300, 250)],
            # window M7's other items: EXPAND of window 2 after its MOVE
            # to (100, 100) (the manipulator at (200, 150)); MENU's
            # submenu; EXIT
            expand=[L('m', 200, 150), L('l', 280, 171 + 7 + 16 * 4)],
            windows=[menu, item(5)],
            exit=[menu, item(9)],        # window M9: ATTRIBUTE is item 7; 2026-12-27: HARDCOPY 8
            # PERMISSION's submenu at (700, 684): out, wait, show, notify
            permission=[menu, item(6)],
            # window M9: ATTRIBUTE's sheet at (700, 700) (inside (703, 720),
            # cells 11 x 14): PERMISSION's `wait` (row 1, column 16),
            # do_it (row 2, column 2), abort (row 2, column 10)
            attribute=[menu, item(7)],
            attribute_wait=[L('l', 703 + 16 * 11 + 5, 720 + 14 + 7)],
            attribute_do_it=[L('l', 703 + 2 * 11 + 5, 720 + 28 + 7)],
            attribute_abort=[L('l', 703 + 10 * 11 + 5, 720 + 28 + 7)],
            # window 1 raised by a click while window 2 echoes `local`
            late=Standins.keys('local') + [L('l', 1100, 600)],
            # create/kill's `kill`: the newest requester (window 2)
            kill=[L('rr', 100, 100), L('l', 400, 145), L('l', 440, 188)],
            # window 2 made at (100, 100) by create/kill's sweep
            two_at_100=[L('rr', 200, 150), L('l', 500, 195), L('l', 540, 220), L('l', 100, 100),
                        L('l', 500, 300)])

    @staticmethod
    def stipple(dst, x, y, w, h):
        # the empty screen drawn back in a cleared rectangle: its stipple's
        # dots (save_memory.esp clear/5, interface_evidence.md F4: rows 8
        # apart, a dot every 8, odd rows offset 4), above the band
        for sy in range(y, min(y + h, 944)):
            if sy % 8 == 0:
                for sx in range(x + (((0 if sy % 16 == 0 else 4) - x) % 8), x + w, 8):
                    dst.rows[sy] |= 1 << (1279 - sx)

    @staticmethod
    def paste(dst, src, x, y, w, h, dx=None, dy=None):
        # the W x H dots of frame SRC at (X, Y) put into DST at (DX, DY)
        dx, dy = (x if dx is None else dx), (y if dy is None else dy)
        mask = (1 << w) - 1
        for j in range(h):
            bits = (src.rows[y + j] >> (1280 - x - w)) & mask
            row = dst.rows[dy + j] & ~(mask << (1280 - dx - w))
            dst.rows[dy + j] = row | (bits << (1280 - dx - w))

    def manip_check(self, m, fr, windows):
        # after a restack save memory holds each window's own area and
        # nothing else, every device command is OK, and the stream replays
        # to the same frame.  -> the windows, top first
        import windev
        import winfb
        C = K.ClassRef('simpos##coordinator')
        ws = self._walk(m.get_slot(C, 'windows'))
        self.assertEqual([[m.get_slot(m.get_slot(w, 'pane'), k) for k in ('x', 'y', 'w', 'h')] for w in ws],
                         windows)
        # since the window clean-up milestone (2026-12-13) a window over
        # the empty screen saves nothing (create/7 and lay/1 by save_under's
        # rule, save_memory.esp save_under/6, save_under_laid/7): every
        # area in use is a window's under (whole, or a cut form's inner),
        # and no window holds two
        used = sorted(K.resolve(a[0]) for a in
                      (self._walk(x) for x in self._walk(m.get_slot(K.ClassRef('simpos##save_memory'), 'used'))))
        held = []
        for w in ws:
            u = K.deref(m.get_slot(m.get_slot(w, 'pane'), 'under'))
            u = self._walk(u) if isinstance(u, K.Cons) else []
            if u and str(K.deref(u[0])) == 'cut':
                u = K.deref(u[5])
                u = self._walk(u) if isinstance(u, K.Cons) else []
            if u:
                held.append(K.resolve(u[0]))
        self.assertEqual(used, sorted(held))
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())
        return ws

    MANIP_W1 = [755, 544, 446, 121]
    MANIP_W2 = [600, 500, 446, 121]
    BOX_AT = (296, 972, 440, 18)   # row 2 at x 296 (status_band.esp, interface_evidence.md F3)

    def test_win_m7_keyboard_focus(self):
        # M7, keyboard focus (standard_io_window.esp, coordinator.esp):
        # each window reads its own input stream, and the coordinator puts
        # a key on the selected window's (typed/2).  Basis: the selected
        # window has the keyboard (PROSE TM-225 p11, TM-115 p111;
        # window.md §2.7, §4.1); a window is selected by showing it
        # (TM-225 p10-11) or by a left click on it (PRINTED TR-046 p28
        # `mouse#l` visit; PROSE TM-115 p111), which also brings it to the
        # top (INFERENCE, TM-225 p11: the selected window is the top of
        # the stack).  Until M7 every requester read the coordinator's one
        # keyboard stream, so after `create` the first key of `local` went
        # to the older requester, already waiting in get/2 (psi/readme/open.md "Open").
        # Keys typed while no window is selected go to the next one
        # selected (coordinator type_ahead/2, OURS).
        # Injections, OBSERVED: see test_win_m7_manip's header (F1b, F1,
        # F3, M1 and M6 fail this test; F2 fails the earlier ones).
        import fep_bridge as FB
        import windev
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')

        def history(m, w):
            return [h if isinstance(h, int) else h.text for h in reversed(self._walk(m.get_slot(w, 'history')))]
        local = K.Str('local').codes() + [13]
        prompt = ['Enter FEP node name--------->']
        then = prompt + local + ['Enter your PIMOS user name-->']
        m, fr, stop = self.later_run(E['login'], E['two'], self.keys('local'))
        self.assertEqual(stop.cause, 'would suspend')
        w2, w1 = self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
        self.assertEqual(history(m, w2), then)
        self.assertEqual(history(m, w1), prompt)
        self.assertEqual(windev.read_cells(fr, 603, 520, 40, 4), ['Enter FEP node name--------->local', '',
                                                                  'Enter your PIMOS user name-->#', ''])
        # a click on window 1's uncovered part: it comes to the top,
        # selected, and the next line is its own
        m, fr, stop = self.later_run(E['login'], E['two'], self.keys('local'),
                                     [FB.mouse('l', 1100, 600)] + self.keys('local'))
        self.assertEqual(stop.cause, 'would suspend')
        w1, w2 = self.manip_check(m, fr, [self.MANIP_W1, self.MANIP_W2])
        self.assertIs(m.get_slot(C, 'selected'), w1)
        self.assertEqual(history(m, w1), then)
        self.assertEqual(history(m, w2), then)
        self.assertEqual(windev.read_cells(fr, 758, 564, 40, 4), ['Enter FEP node name--------->local', '',
                                                                  'Enter your PIMOS user name-->#', ''])
        self.assertEqual(self.band(fr)[2], ['Pimos remote login 5'])

    def test_win_m7_manip(self):
        # M7, the window manipulator (coordinator.esp "THE MANIPULATOR",
        # "THE STACK"; window_pane.esp lift/1, lay/1, move_to/3).  Items
        # verbatim from TM-125 p8 (PRINTED-INTERFACE, window.md §4.4):
        # SHOW "show the whole of a partly shown window", HIDE "move it to
        # the bottom of the window list", RESHAPE "point at the top-left
        # and bottom-right corners with the mouse", MOVE "move by mouse";
        # the others are not offered (OURS).  It opens on the middle button
        # over a window, for that window (OURS: TM-125 puts it on the
        # system menu, whose held login.com items have no such entry; the
        # middle button moves a pimfep window, USAGE window.md §5.3).
        # Restacking keeps each hidden part in save areas and copies
        # between them and the frame (PROSE TM-225 p10, TM-126 p5,
        # window.md §4.1).  Each case is compared with a frame built
        # without the manipulator:
        #   - HIDE window 2: window 1 whole over it, selected (INFERENCE,
        #     TM-225 p11: the selected window is the top), window 2's
        #     cursor off: `two` with window 1's rectangle and the band's
        #     box from `before`, window 2's block cursor off;
        #   - SHOW after HIDE: exactly `two` (the plan's pin: HIDE then
        #     SHOW restores the covered window's dots);
        #   - kill window 2 while it lies under window 1 (psi/readme/open.md "Open"
        #     until M7: its save area put stale dots over window 1): the
        #     frame of a run that never made window 2, with the same line
        #     typed into window 1;
        #   - MOVE window 2 to (100, 100): the frame of a run that made it
        #     there;
        #   - MOVE the covered window 1 to (100, 100): `before` with window
        #     1 moved, window 2 whole from `two`, its cursor off;
        #   - output to covered window 2 (permission `out`): the frame of
        #     the same output written while window 2 was on top;
        #   - RESHAPE window 2 to (100, 100)-(500, 300): a new pane of
        #     35 x 12 cells there with its title and transcript (the held
        #     callback has_been_reshaped/1 sent after reshape/5,
        #     standard_io_window OURS bodies), and outside it the frame
        #     with window 2 gone.
        # After each, save memory holds the windows' own areas only, every
        # command is OK and the stream replays to the frame.
        # Window M7's rest (2026-11-26) moved this test's pins: the
        # manipulator has eight items, so its height is 87 -> 151 and the
        # `manip` screen changed; nothing else here moved.
        # Injections, OBSERVED (2026-11-26, at the final code; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, test_kl0.py OK in each, all else OK):
        #   F1b step 3m's keyboard back (typed/2 and the read on the
        #       coordinator's one stream, the read gated on selection, no
        #       type-ahead): test_win_m7_keyboard_focus and this test FAIL.
        #   F1  the same with M7's type-ahead kept (it then puts each key
        #       back on the stream it takes it from): M4, the bridged and
        #       login screens, M6 selection, the console move, keyboard
        #       focus and this test FAIL or ERROR, and test_fep_bridge.py
        #       test_replay and test_login_service_and_login.
        #   F2  type_ahead/2 a no-op: M4, the bridged and login screens, M6
        #       selection and the console move FAIL, and test_fep_bridge.py
        #       test_replay and
        #       test_login_service_and_login (their keys are queued before
        #       the requester's window is selected).
        #   F3  a selection does not raise its window: keyboard focus and
        #       this test FAIL.
        #   M1  lift/1 skips the save-area restore (the plan's injection):
        #       keyboard focus and this test FAIL.
        #   M2  take_off/2 lifts nothing (M6's kill): this test only.
        #   M3  HIDE lays the hidden window last, on top: this test only.
        #   M4  move_to/3 does not draw the old place's under-area back:
        #       this test and test_win_m7_console_move.
        #   M5  has_been_reshaped/1 draws no transcript: this test only.
        #   M6  the overlap test never finds one (nothing is lifted):
        #       keyboard focus and this test FAIL.
        #   M7  uncover/3 lifts nothing (no `out` permission): this test
        #       only (the covered-output case).
        #   M8  MOVE and RESHAPE send no has_been_reshaped/1:
        #       test_win_m7_console_move and this test (the RESHAPE).
        import windev
        import winfb
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')
        login = E['login']
        m, before, _ = self.later_run(login)
        m, two, _ = self.later_run(login, E['two'])
        w2, w1 = self.manip_check(m, two, [self.MANIP_W2, self.MANIP_W1])
        p2 = m.get_slot(w2, 'pane')
        cur2 = [m.get_slot(p2, 'cx'), m.get_slot(p2, 'cy'), 11, 14]
        self.assertEqual(cur2, [922, 520, 11, 14])
        # the manipulator, at the middle button
        m, menu, stop = self.later_run(login, E['two'], E['menu'])
        self.assertEqual(stop.cause, 'would suspend')
        P = m.get_slot(C, 'menu_pane')
        self.assertEqual([K.resolve(m.get_slot(P, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                         [620, 560, 224, 183, 581])     # window M9: 151 -> 167, ATTRIBUTE; 183, HARDCOPY
        self.assertEqual(windev.read_cells(menu, 620 + 3, 563, 18, 1), ['WINDOW MANIPULATOR'])   # left-aligned (F1)
        for i, label in enumerate(('SHOW', 'HIDE', 'RESHAPE', 'MOVE', 'EXPAND', 'MENU', 'PERMISSION',
                                   'ATTRIBUTE', 'HARDCOPY', 'EXIT')):
            n = len(label)
            self.assertEqual(windev.read_cells(menu, 622 + (220 - 11 * n) // 2, 582 + 16 * i, n, 1), [label])
        self.assertEqual((windev.pbm_sha256(menu), menu.count()), self.SHOT_PINS['manip'])
        # HIDE
        m, hidden, stop = self.later_run(login, E['two'], E['hide'])
        self.assertEqual(stop.cause, 'would suspend')
        w1h, w2h = self.manip_check(m, hidden, [self.MANIP_W1, self.MANIP_W2])
        self.assertIs(m.get_slot(C, 'selected'), w1h)
        want = winfb.Frame()
        want.rows = list(two.rows)
        want.command(winfb.FILL << 4 | 2, cur2 + [0, 0])
        self.paste(want, before, *self.MANIP_W1)
        self.paste(want, before, *self.BOX_AT)
        self.assertEqual(hidden.rows, want.rows)
        self.assertEqual((windev.pbm_sha256(hidden), hidden.count()), self.SHOT_PINS['hidden'])
        # SHOW after HIDE: the frame before the HIDE
        m, shown, stop = self.later_run(login, E['two'], E['hide'], E['show'])
        ws = self.manip_check(m, shown, [self.MANIP_W2, self.MANIP_W1])
        self.assertIs(m.get_slot(C, 'selected'), ws[0])
        self.assertEqual(shown.rows, two.rows)
        # kill the covered window 2, after a line typed into window 1
        m, alone, _ = self.later_run(login, self.keys('local'))
        m, killed, stop = self.later_run(login, E['two'], E['hide'], self.keys('local'), E['kill'])
        self.assertEqual(stop.cause, 'would suspend')
        self.manip_check(m, killed, [self.MANIP_W1])
        self.assertEqual(killed.rows, alone.rows)
        # output to a covered window (permission `out`, window_pane.esp's
        # head): the line typed into window 2 and the click raising window
        # 1 in one batch, so window 2 echoes and prompts while covered: the
        # frame of the same events in two batches (written before the raise)
        from fep_bridge import mouse
        m, late, stop = self.later_run(login, E['two'], self.keys('local') + [mouse('l', 1100, 600)])
        self.manip_check(m, late, [self.MANIP_W1, self.MANIP_W2])
        m, early, _ = self.later_run(login, E['two'], self.keys('local'), [mouse('l', 1100, 600)])
        self.assertEqual(late.rows, early.rows)
        # MOVE window 2 (the top one)
        m, moved, stop = self.later_run(login, E['two'], E['move'])
        self.manip_check(m, moved, [[100, 100, 446, 121], self.MANIP_W1])
        m, made, _ = self.later_run(login, E['two_at_100'])
        self.assertEqual(moved.rows, made.rows)
        # MOVE the covered window 1
        m, moved1, stop = self.later_run(login, E['two'], E['move1'])
        w1m, w2m = self.manip_check(m, moved1, [[100, 100, 446, 121], self.MANIP_W2])
        self.assertIs(m.get_slot(C, 'selected'), w1m)
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 1, self.MANIP_W1 + [0, 0])
        self.stipple(want, *self.MANIP_W1)
        self.paste(want, two, *self.MANIP_W2)
        want.command(winfb.FILL << 4 | 2, cur2 + [0, 0])
        self.paste(want, before, *self.MANIP_W1, dx=100, dy=100)
        self.assertEqual(moved1.rows, want.rows)
        # RESHAPE window 2: the outline (201 x 151), then the new pane
        m, band, _ = self.later_run(login, E['two'], E['reshape_band'])
        self.assertEqual(sum(bin(a ^ b).count('1') for a, b in zip(two.rows, band.rows)), 2 * 201 + 2 * (151 - 2))
        m, reshaped, stop = self.later_run(login, E['two'], E['reshape'])
        self.assertEqual(stop.cause, 'would suspend')
        w2r, _w1 = self.manip_check(m, reshaped, [[100, 100, 391, 191], self.MANIP_W1])
        q = m.get_slot(w2r, 'pane')
        self.assertEqual([m.get_slot(q, k) for k in ('cols', 'rows')], [35, 12])
        self.assertEqual(self._walk(m.get_slot(w2r, 'place')), [100, 100, 401, 201])
        self.assertEqual(windev.read_cells(reshaped, 103, 103, 35, 1), ['Pimos remote login 6'])
        self.assertEqual(windev.read_cells(reshaped, 103, 120, 35, 2), ['Enter FEP node name--------->#', ''])
        self.assertEqual(self.band(reshaped)[2], ['Pimos remote login 6'])
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 2, [1077, 564, 11, 14, 0, 0])      # window 1's cursor off
        self.paste(want, two, *self.BOX_AT)                              # the box names window 2
        self.paste(want, reshaped, 100, 100, 391, 191)
        self.assertEqual(reshaped.rows, want.rows)
        self.assertEqual((windev.pbm_sha256(reshaped), reshaped.count()), self.SHOT_PINS['reshaped'])

    def test_win_m7_console_move(self):
        # M7, MOVE and RESHAPE on PIMOS's console (the M4 run replayed from
        # its tape), whose window class is the HELD pimfep##pimos_window
        # on the pmacs_window stand-in: the manipulator sends reshape/5
        # (stand-in: the window's place) and has_been_reshaped/1, whose
        # stand-in body redraws the window at its new place (drawn_again:
        # a new pane, the buffer's text).  The tape's user script is fixed,
        # so after the replay the mouse events are given straight to the
        # coordinator's event/2 (OURS harness).  MOVE by the middle button
        # at (300, 300), MOVE at y 376, the place (100, 100): the frame
        # equals the replay's with the console's rectangle cleared and its
        # dots put at (100, 100); a new pane was made (has_been_reshaped/1
        # ran); the window's own place is (100, 100).  RESHAPE then to
        # (50, 50)-(400, 300): since window M7's text size, the console's
        # text size becomes the 31 x 16 cells that fit, and the buffer is
        # drawn again wrapped to it (until then the console moved with its
        # size kept, 523 x 219 at (50, 50): that pin moved).
        # Injections, OBSERVED: see test_win_m7_manip's header (F1, F2, M4
        # and M8 fail this test).
        import fep_bridge as FB
        import windev
        import winfb
        psi, _t = self.console()
        m = psi.m
        C = K.ClassRef('simpos##coordinator')
        fr = windev.device(m).frame
        before = winfb.Frame()
        before.rows = list(fr.rows)
        con, login = self._walk(m.get_slot(C, 'windows'))
        self.assertEqual(con.cid, 'pimfep##pimos_window')
        old = m.get_slot(con, 'pane')
        self.assertEqual([m.get_slot(old, k) for k in ('x', 'y', 'w', 'h')], [200, 200, 523, 219])
        L = FB.mouse

        def events(*evs):
            for ev in evs:
                K.call_class_method(m, 'simpos##coordinator', 'event', [ev])
        events(L('m', 300, 300), L('l', 380, 376), K.Vec([K.Atom('move'), 150, 150]), L('l', 100, 100))
        new = m.get_slot(con, 'pane')
        self.assertIsNot(new, old)
        self.manip_check(m, fr, [[100, 100, 523, 219], self.MANIP_W1])
        self.assertEqual((m.get_slot(con, 'x'), m.get_slot(con, 'y')), (100, 100))
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 1, [200, 200, 523, 219, 0, 0])
        self.stipple(want, 200, 200, 523, 219)
        self.paste(want, before, 200, 200, 523, 219, dx=100, dy=100)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(windev.read_cells(fr, 103, 103, 13, 1), ['PIMOS CONSOLE'])
        events(L('m', 300, 300), L('l', 380, 360), L('l', 50, 50), L('l', 400, 300))
        # RESHAPE to 351 x 251 dots: the text size the cells that fit,
        # (351 - 6) / 11 = 31 by (251 - 23) / 14 = 16 (pmacs_window
        # reshape/5, window M7); the pane 347 x 247; the buffer's text
        # drawn again in it, wrapped at 31 columns
        self.manip_check(m, fr, [[50, 50, 347, 247], self.MANIP_W1])
        self.assertEqual([m.get_slot(con, k) for k in ('columns', 'rows')], [31, 16])
        q = m.get_slot(con, 'pane')
        self.assertEqual([m.get_slot(q, k) for k in ('cols', 'rows')], [31, 16])
        self.assertEqual(windev.read_cells(fr, 53, 53, 13, 1), ['PIMOS CONSOLE'])
        self.assertEqual(windev.read_cells(fr, 53, 70, 31, 5), [
            'Shell>> pwd', ' The value of task: directory i', 's ">sys>user>pmpsi" .', 'Shell>> #', ''])
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 1, [200, 200, 523, 219, 0, 0])
        self.stipple(want, 200, 200, 523, 219)
        self.paste(want, fr, 50, 50, 347, 247)
        self.assertEqual(fr.rows, want.rows)

    def test_win_m7_permissions(self):
        # M7, output permission (coordinator.esp "OUTPUT PERMISSION";
        # window.md §4.1).  The four kinds are PROSE TM-125 p5-6 and
        # TM-225 p10-11 (①-④); the ATTRIBUTE dialogue lists them as `out
        # / wait / show / notify` (SCREENSHOT TM-125 p7 Fig. 4); held code
        # spells the create option `permission(out|show)` and sends
        # set_permission/2 (USAGE).  The manipulator's PERMISSION item
        # ("reset the window output permission by sub-menu", TM-125 p8)
        # sets window 2's.  In each case window 2 is selected, `local` is
        # typed into it and, in the same batch, a click raises window 1
        # over it (manip_events' `late`), so window 2 echoes while
        # covered:
        #   - wait (①, "the writer waits until the window is shown"): the
        #     frame is that of the click alone (`nokeys`: no echo), the
        #     writer is held back; SHOW then raises window 2 and the
        #     writer goes on: the frame of the keys typed with window 2 on
        #     top (`typed`);
        #   - show (③, "force the window shown, then write; this changes
        #     the selected window"): `typed` at once, window 2 selected,
        #     the band's box names it, and the next line goes to it;
        #   - notify (④, "a temporary window lets the user choose ① or ③
        #     by mouse"): a pop-up at the mouse titled with the window's
        #     title (OURS), `wait` and `show`; `show`: `typed`; `wait`:
        #     `nokeys`, the writer still held back (marked notified).
        # The look of the notify window is OURS (no source shows one); its
        # place (the mouse) is TM-125 p6-7's temporary window.
        # Injections, OBSERVED: see test_win_m7_items's header.
        import fep_bridge as FB
        import windev
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')
        L = FB.mouse
        login, two, late = E['login'], E['two'], E['late']
        # the submenu, at the mouse
        m, sub, stop = self.later_run(login, two, E['permission'])
        P = m.get_slot(C, 'menu_pane')
        self.assertEqual([K.resolve(m.get_slot(P, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                         [700, 684, 136, 87, 705])
        for i, label in enumerate(('out', 'wait', 'show', 'notify')):
            n = len(label)
            self.assertEqual(windev.read_cells(sub, 702 + (132 - 11 * n) // 2, 706 + 16 * i, n, 1), [label])
        self.assertEqual(windev.read_cells(sub, 700 + 3, 687, 10, 1), ['PERMISSION'])   # left-aligned (F1)
        for name in ('out', 'wait', 'show', 'notify'):
            m, _f, _s = self.later_run(login, two, self.permission(name))
            self.assertEqual(m.get_slot(self._walk(m.get_slot(C, 'windows'))[0], 'permission'), K.Atom(name))

        def waiters(m):
            return [K.resolve(self._walk(w)[2]) for w in self._walk(m.get_slot(C, 'waiters'))]
        for name in ('wait', 'show', 'notify'):
            perm = self.permission(name)
            m, nokeys, _ = self.later_run(login, two, perm, [L('l', 1100, 600)])
            m, typed, _ = self.later_run(login, two, perm, self.keys('local'))
            self.manip_check(m, typed, [self.MANIP_W2, self.MANIP_W1])
            m, fr, stop = self.later_run(login, two, perm, late)
            self.assertEqual(stop.cause, 'would suspend', name)
            if name == 'wait':
                self.manip_check(m, fr, [self.MANIP_W1, self.MANIP_W2])
                self.assertEqual(fr.rows, nokeys.rows)
                self.assertEqual(waiters(m), [K.Atom('wait')])
                m, fr, _ = self.later_run(login, two, perm, late, [L('m', 620, 560), L('l', 700, 588)])
                self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
                self.assertEqual((fr.rows, waiters(m)), (typed.rows, []))
            elif name == 'show':
                w2, _w1 = self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
                self.assertEqual(fr.rows, typed.rows)
                self.assertIs(m.get_slot(C, 'selected'), w2)
                self.assertEqual(self.band(fr)[2], ['Pimos remote login 6'])
                m, fr, _ = self.later_run(login, two, perm, late, self.keys('pimos'))
                self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
                self.assertEqual(windev.read_cells(fr, 603, 520, 40, 5),
                                 ['Enter FEP node name--------->local', '', 'Enter your PIMOS user name-->pimos',
                                  '', 'Enter your PIMOS password--->#'])
            else:
                M = m.get_slot(C, 'menu_pane')
                self.assertEqual([K.resolve(m.get_slot(M, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                                 [1034, 600, 246, 55, 621])
                self.assertEqual(windev.read_cells(fr, 1037, 603, 20, 1), ['Pimos remote login 6'])   # left-aligned (F1)
                self.assertEqual([windev.read_cells(fr, 1036 + 99, 622 + 16 * i, 4, 1)[0] for i in (0, 1)],
                                 ['wait', 'show'])
                self.assertEqual(waiters(m), [K.Atom('notified')])
                self.assertEqual(K.resolve(m.get_slot(C, 'dialogue')).args[0], K.Atom('notify'))
                self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.SHOT_PINS['notify'])
                m, fr, _ = self.later_run(login, two, perm, late, [L('l', 1100, 621 + 7 + 16)])
                self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
                self.assertEqual((fr.rows, waiters(m)), (typed.rows, []))
                m, fr, _ = self.later_run(login, two, perm, late, [L('l', 1100, 621 + 7)])
                self.manip_check(m, fr, [self.MANIP_W1, self.MANIP_W2])
                self.assertEqual((fr.rows, waiters(m)), (nokeys.rows, [K.Atom('notified')]))

    def test_win_m7_popup_over_writer(self):
        # M7, a window that writes under an open pop-up or a sweep's
        # outline (psi/readme/open.md "Open" until this test: the windows lifted for
        # the write drew back their under-areas over the menu, and text
        # was drawn into the exclusive_or outline).  Window 2 (permission
        # out) echoes `local` while window 1 covers it (manip_events'
        # `late`) and, in the same batch:
        #   - the system menu is opened over both at (620, 510): the frame
        #     equals the run where the menu is opened after the echo, and
        #     after a click off its items it equals `late` without the
        #     menu.  The pop-up is lifted first and laid back last
        #     (coordinator uncover/3, menu_pane lift/1, lay/1: a temporary
        #     window is "never hidden by an ordinary window" and saves
        #     what it covers, PROSE TM-125 p6-7);
        #   - MOVE of window 1 is begun, its outline across window 2's
        #     echo row (at (610, 540)): the
        #     frame equals the run where the outline is drawn after the
        #     echo (the outline is taken off around the write).
        # Injections, OBSERVED: see test_win_m7_items's header.
        import fep_bridge as FB
        E = self.manip_events()
        L = FB.mouse
        C = K.ClassRef('simpos##coordinator')
        login, two, late = E['login'], E['two'], E['late']
        rr = L('rr', 620, 510)
        m, a, _ = self.later_run(login, two, late + [rr])
        self.assertNotEqual(m.get_slot(C, 'menu_pane'), 0)
        # the menu's save and window 1's under where window 2 covers it
        # (3 before the window clean-up milestone, 2026-12-13: window 2's
        # whole under too)
        self.assertEqual(len(self._walk(m.get_slot(K.ClassRef('simpos##save_memory'), 'used'))), 2)
        m, b, _ = self.later_run(login, two, late, [rr])
        self.assertEqual(a.rows, b.rows)
        m, closed, _ = self.later_run(login, two, late + [rr], [L('l', 625, 515)])
        self.manip_check(m, closed, [self.MANIP_W1, self.MANIP_W2])
        m, plain, _ = self.later_run(login, two, late)
        self.assertEqual(closed.rows, plain.rows)
        sweep = [L('m', 1100, 600), L('l', 1180, 676), K.Vec([K.Atom('move'), 610, 540])]
        m, a, _ = self.later_run(login, two, late + sweep)
        self.assertEqual(self._walk(m.get_slot(C, 'outline')), [610, 540, 446, 121])
        m, b, _ = self.later_run(login, two, late, sweep)
        self.assertEqual(a.rows, b.rows)

    def test_win_m7_items(self):
        # M7, the manipulator's items after SHOW, HIDE, RESHAPE and MOVE,
        # in TM-125 p8's order (PRINTED-INTERFACE): EXPAND, MENU,
        # PERMISSION (test_win_m7_permissions), EXIT.  ATTRIBUTE (the
        # Fig. 4 choice window: window M9) and HARDCOPY (2026-12-27,
        # test_printing.py) have come since.  SUPERIOR / INFERIOR (no window hierarchy: every
        # window is the screen's inferior) are not offered (README).
        #   - EXPAND "expand the window size as large as possible but not
        #     hide another fully shown window": window 2, moved to (100,
        #     100) clear of window 1, grows to (0, 0)-(1280, 544), its
        #     bottom stopped by window 1 (OURS order: left, right, up,
        #     down): a pane of 115 x 37 cells; outside it the frame
        #     equals `before` with window 1's cursor off and the box
        #     naming window 2 (as RESHAPE's);
        #   - MENU "select the window using the submenu of windows list":
        #     a pop-up titled `WINDOWS` (OURS) listing the windows by
        #     title, top first; choosing window 1 selects and raises it:
        #     the frame of HIDE on window 2;
        #   - EXIT "exit from window manipulator": the frame before the
        #     manipulator opened.
        # Injections, OBSERVED (2026-11-26, at the final code; each from a
        # backup copy, restored by copy, cmp clean; Window,
        # test_fep_bridge.py and test_kl0.py run, all else OK):
        #   P1 wake/1 a no-op (a held-back writer never goes on):
        #      test_win_m7_permissions FAILS, nothing else.
        #   P2 held_back/3 lets `wait` write at once (as out):
        #      test_win_m7_permissions FAILS, nothing else.
        #   P3 held_back/3's `show` neither raises nor selects (it writes
        #      as out): test_win_m7_permissions FAILS, nothing else.
        #   P4 offer/1 never opens a notify window:
        #      test_win_m7_permissions ERRORS, nothing else.
        #   P5 uncover/3 leaves an open pop-up in place:
        #      test_win_m7_popup_over_writer FAILS, nothing else.
        #   P6 uncover/3 leaves the outline in place:
        #      test_win_m7_popup_over_writer FAILS, nothing else (first
        #      run with the outline at (600, 480): it crossed no echoed
        #      text and nothing failed; moved to (610, 540), across the
        #      echo row).
        #   P7 EXPAND finds no obstacle: this test FAILS, nothing else.
        #   P8 select_window/2 sends no has_been_selected/1:
        #      test_win_m7_has_been_selected FAILS, nothing else.
        #   P9 pmacs_window reshape/5 leaves the text size alone (M7's
        #      way): test_win_m7_console_move FAILS, nothing else.
        import fep_bridge as FB
        import windev
        import winfb
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')
        L = FB.mouse
        login, two = E['login'], E['two']
        m, before, _ = self.later_run(login)
        m, fr, stop = self.later_run(login, two, E['move'], E['expand'])
        self.assertEqual(stop.cause, 'would suspend')
        w2, _w1 = self.manip_check(m, fr, [[0, 0, 1271, 541], self.MANIP_W1])
        self.assertEqual(self._walk(m.get_slot(w2, 'place')), [0, 0, 1280, 544])
        q = m.get_slot(w2, 'pane')
        self.assertEqual([m.get_slot(q, k) for k in ('cols', 'rows')], [115, 37])
        self.assertEqual(windev.read_cells(fr, 3, 3, 40, 1), ['Pimos remote login 6'])
        self.assertEqual(windev.read_cells(fr, 3, 20, 40, 2), ['Enter FEP node name--------->#', ''])
        m, two_fr, _ = self.later_run(login, two)
        want = winfb.Frame()
        want.rows = list(before.rows)
        want.command(winfb.FILL << 4 | 2, [1077, 564, 11, 14, 0, 0])      # window 1's cursor off
        self.paste(want, two_fr, *self.BOX_AT)                           # the box names window 2
        self.paste(want, fr, 0, 0, 1271, 541)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.SHOT_PINS['expand'])
        # MENU
        m, fr, _ = self.later_run(login, two, E['windows'])
        M = m.get_slot(C, 'menu_pane')
        self.assertEqual([K.resolve(m.get_slot(M, k)) for k in ('x', 'y', 'w', 'h', 'items_top')],
                         [700, 668, 246, 55, 689])
        self.assertEqual(windev.read_cells(fr, 700 + 3, 671, 7, 1), ['WINDOWS'])   # left-aligned (F1)
        self.assertEqual([windev.read_cells(fr, 713, 690 + 16 * i, 20, 1)[0] for i in (0, 1)],
                         ['Pimos remote login 6', 'Pimos remote login 5'])
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.SHOT_PINS['windows'])
        m, fr, _ = self.later_run(login, two, E['windows'] + [L('l', 750, 689 + 7 + 16)])
        w1, _w2 = self.manip_check(m, fr, [self.MANIP_W1, self.MANIP_W2])
        self.assertIs(m.get_slot(C, 'selected'), w1)
        m, hidden, _ = self.later_run(login, two, E['hide'])
        self.assertEqual(fr.rows, hidden.rows)
        # EXIT
        m, fr, _ = self.later_run(login, two, E['exit'])
        self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
        self.assertEqual(fr.rows, two_fr.rows)

    PROBE_WINDOW = """
class probe_window has
nature standard_io_window;
instance
attribute seen := [];
after:has_been_selected(W) :- melt(W!seen, S), freeze([selected | S], F), W!seen := F;
end."""

    def test_win_m7_has_been_selected(self):
        # M7, the select notifier's callback has_been_selected/1
        # (window.md §2.1, §2.12: kappa pbwin's after-demon on it proves a
        # SIMPOS primary; paragraph profiler_view_window defines its own):
        # the coordinator sends it once a window becomes the selected one
        # (select_window/2), not again while it stays selected; the
        # stand-ins' default primary does nothing (OURS).  The receiver is
        # a test class with an after-demon, as kappa's (OURS harness: no
        # held window on the FEP route has one), made at (100, 100) after
        # the Login PIMOS run, its events given straight to the
        # coordinator's event/2.  show/1 selects it (one call), a click on
        # the Login PIMOS window selects that one (none), a click on the
        # probe selects it again (two), and a second click changes
        # nothing.
        # Injection, OBSERVED: P8 in test_win_m7_items's header.
        import fep_bridge as FB
        ts, failed = espc.compile_text(self.PROBE_WINDOW, 'simpos')
        self.assertEqual(failed, {})
        m, _fr, _ = self.later_run(self.manip_events()['login'])
        for t in ts:
            m.lib.add(t)
        m.reset()
        opts = K.Cons(K.Vec([K.Atom('position'), 100, 100]), K.NIL)
        ((_o, w),) = K.call_class_method(m, 'simpos##probe_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, w, 'show'))
        C = K.ClassRef('simpos##coordinator')

        def seen():
            return len(self._walk(m.get_slot(w, 'seen'))), m.get_slot(C, 'selected') is w

        def click(x, y):
            K.call_class_method(m, 'simpos##coordinator', 'event', [FB.mouse('l', x, y)])
            return seen()
        self.assertEqual(seen(), (1, True))
        self.assertEqual(click(1100, 600), (1, False))
        self.assertEqual(click(200, 150), (2, True))
        self.assertEqual(click(200, 150), (2, True))

    def test_win_m7_permission_change(self):
        # M7, a held-back writer woken when its window's permission changes
        # (coordinator wake/1: free when out or show), and the create
        # option.  Window 2 (wait) is covered while it echoes `local`
        # (manip_events' `late`); the manipulator on its uncovered part
        # then sets its permission:
        #   - out: the writer goes on at once into the covered window (the
        #     windows above lifted): the frame equals the run with `out`
        #     set before the echo, window 1 still on top, no waiter;
        #   - show: the writer goes on as show's (window 2 raised and
        #     selected), no waiter.
        # The create option permission(P) (window.md §4.1; USAGE 63 `out`,
        # 13 `show`), as ESP builds it {permission, P}: a standard_io_window
        # made with permission(wait) holds wait; an unknown one gives out.
        # pmacs_window does not read the option (OURS: no held pmacs caller
        # gives one); its set_permission/2 does set it.
        # A killed window's waiter is dropped (remove_window/2): window 2,
        # held back under `wait`, killed by create/kill's sweep leaves no
        # waiter and opens no notify window.
        # Injections, OBSERVED: see test_win_m8_markers's header (P10-P13).
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')
        login, two, late = E['login'], E['two'], E['late']
        wait, out, show = (self.permission(n) for n in ('wait', 'out', 'show'))

        def waiters(m):
            return [K.resolve(self._walk(w)[2]) for w in self._walk(m.get_slot(C, 'waiters'))]
        m, held, _ = self.later_run(login, two, wait, late)
        self.assertEqual(waiters(m), [K.Atom('wait')])
        m, fr, _ = self.later_run(login, two, wait, late, out)
        self.manip_check(m, fr, [self.MANIP_W1, self.MANIP_W2])
        self.assertEqual(waiters(m), [])
        m, plain, _ = self.later_run(login, two, out, late)
        self.assertEqual(fr.rows, plain.rows)
        self.assertNotEqual(fr.rows, held.rows)
        m, fr, _ = self.later_run(login, two, wait, late, show)
        w2, _w1 = self.manip_check(m, fr, [self.MANIP_W2, self.MANIP_W1])
        self.assertIs(m.get_slot(C, 'selected'), w2)
        self.assertEqual(waiters(m), [])
        # a killed window's waiter
        m, fr, _ = self.later_run(login, two, wait, late, E['kill'])
        self.assertEqual(len(self._walk(m.get_slot(C, 'windows'))), 1)
        self.assertEqual((waiters(m), m.get_slot(C, 'menu_pane')), ([], 0))
        # the create option
        for opt, want in ((K.Atom('wait'), 'wait'), (K.Atom('loud'), 'out')):
            opts = K.Cons(K.Vec([K.Atom('permission'), opt]), K.NIL)
            ((_o, w),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
            self.assertEqual(m.get_slot(w, 'permission'), K.Atom(want))

    PROBE_WRITER = """
class probe_writer has
nature standard_io_window;
instance
attribute partner := 0;
after:has_been_selected(W) :- P = W!partner, :putl(P, "selected");
end."""

    def test_win_m7_coordinator_writes(self):
        # M7's rest, the coordinator's own process is never held back
        # (coordinator.esp "OUTPUT PERMISSION", held_back/3's manager/1):
        # a window's has_been_selected/1 runs in the coordinator's process
        # (select_window/2, sent on a click), and here it writes into a
        # covered window whose permission is wait.  The receiver is a test
        # class whose after-demon on has_been_selected/1 puts a line on its
        # partner (OURS harness, as test_win_m7_has_been_selected: kappa
        # pbwin.esp:72 is the held after-demon on the selector; the
        # commented-out kappa sheet_obj.esp:433-438 draws in another window
        # from it).  The windows are made after the Login PIMOS run: A at
        # (100, 100) with permission(wait), shown, B over part of it
        # (activated, so A stays selected), the probe at
        # (700, 100) with A its partner; the probe is shown (show/1 selects
        # it) while `simpos##process`'s current process is the
        # coordinator's (OURS: the direct send stands for the coordinator
        # process's own event/2).  The line goes into A at once (B lifted
        # and laid back, its dots unchanged; A's uncovered columns show
        # it), with no waiter.  With the current process another one (any
        # writer), the same line waits (a waiter on A, kind wait).
        # Injection, OBSERVED: P13 in test_win_m8_markers's header.
        import windev
        A = K.Atom
        ts, failed = espc.compile_text(self.PROBE_WRITER, 'simpos')
        self.assertEqual(failed, {})
        m, _fr, _ = self.later_run(self.manip_events()['login'])
        for t in ts:
            m.lib.add(t)
        m.reset()
        fr = windev.device(m).frame
        C = K.ClassRef('simpos##coordinator')
        PC = K.ClassRef('simpos##process')

        def made(cid, x, y, *more):
            opts = K.NIL
            for o in reversed((K.Vec([A('position'), x, y]),) + more):
                opts = K.Cons(o, opts)
            ((_o, v),) = K.call_class_method(m, cid, 'create', [opts, K.Var()])
            return v
        a = made('simpos##standard_io_window', 100, 100, K.Vec([A('permission'), A('wait')]))
        self.assertTrue(self.send(m, a, 'show'))
        b = made('simpos##standard_io_window', 200, 130)
        self.assertTrue(self.send(m, b, 'activate'))      # A stays selected
        pb = m.get_slot(b, 'pane')
        bx, by, bw, bh = (m.get_slot(pb, k) for k in ('x', 'y', 'w', 'h'))
        under_b = self.block(fr, bx, by, bw, bh)
        probe = made('simpos##probe_writer', 700, 100)
        m.set_slot(probe, 'partner', a)
        current = m.get_slot(PC, 'current')
        m.set_slot(PC, 'current', m.get_slot(C, 'process'))
        try:
            self.assertTrue(self.send(m, probe, 'show'))
        finally:
            m.set_slot(PC, 'current', current)
        self.assertIs(m.get_slot(C, 'selected'), probe)
        self.assertEqual(self._walk(m.get_slot(C, 'waiters')), [])
        self.assertEqual(''.join(chr(c & 0xff) for c in self._walk(m.get_slot(a, 'transcript'))[0].codes()),
                         'selected')     # the ESP string's 16-bit codes, 16#"23xx"
        self.assertEqual(self.block(fr, bx, by, bw, bh), under_b)
        pa = m.get_slot(a, 'pane')
        cw = m.get_slot(pa, 'cw')
        seen = (bx - m.get_slot(pa, 'left')) // cw
        self.assertEqual(windev.read_cells(fr, m.get_slot(pa, 'left'), m.get_slot(pa, 'top'), seen, 1),
                         ['selected'[:seen]])
        # another process's write to A waits
        self.assertNotEqual(m.get_slot(PC, 'current'), m.get_slot(C, 'process'))
        with self.assertRaises(K.Refusal) as e:
            self.send(m, a, 'putl', K.Str('later'))
        self.assertEqual(e.exception.cause, 'would suspend')
        self.assertEqual([K.resolve(self._walk(v)[2]) for v in self._walk(m.get_slot(C, 'waiters'))],
                         [A('wait')])

    # window M8, graphics (standard_io_window.esp and window_pane.esp
    # "Window M8"): a window of 40 x 20 cells made at (100, 100) after the
    # Login PIMOS run (OURS harness, as test_win_m7_has_been_selected),
    # activated, not selected (so no cursor); its inside's top-left is
    # (103, 120), 440 x 280 dots
    GRAPHICS_AT = (103, 120)

    def graphics_window(self):
        m, _fr, _ = self.later_run(self.manip_events()['login'])
        m.reset()
        opts = K.Cons(K.Vec([K.Atom('position'), 100, 100]),
                      K.Cons(K.Vec([K.Atom('size'), K.Vec([K.Atom('ch'), 40]), K.Vec([K.Atom('ch'), 20])]),
                             K.NIL))
        ((_o, w),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, w, 'activate'))
        return m, w

    def held_draw_box(self, m, w, x, y, wd, ht):
        # the HELD paragraph##type_switch_icon local draw_box/5
        # (p_icon.esp:177-186: six draw_line commands in one
        # execute_graphics_command/2, widths 2 and 1, ops reset and set),
        # run on the compiled .ptf
        cid = 'paragraph##type_switch_icon'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        m.reset()
        return sum(1 for _ in m.solve((m.code(cid), ps[('draw_box', 5)].offset), [w, x, y, wd, ht]))

    def graphics_run(self):
        # the screen of psi/winshot.py's `graphics` stage: a black block,
        # the held icon box carved and drawn on it, a slanted line, a
        # string, a clipped fill and a transfer.  -> (machine, frame)
        import windev
        m, w = self.graphics_window()
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 10, 10, 40, 60, K.Atom('set')))
        self.assertEqual(self.held_draw_box(m, w, 60, 10, 19, 37), 1)
        self.assertTrue(self.send(m, w, 'draw_line', 100, 10, 199, 59))
        self.assertTrue(self.send(m, w, 'draw_string', 100, 80, K.Str('window M8')))
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 430, 270, 50, 50, K.Atom('set')))
        self.assertTrue(self.send(m, w, 'transfer', 60, 10, 220, 10, 19, 37, K.Atom('copy')))
        return m, windev.device(m).frame

    def test_win_m8_graphics(self):
        # M8, graphics (window.md §2.5; the plan's M8 row).  Each drawing
        # is checked against a frame built from winfb commands in Python:
        #   - draw_filled_rectangle/6 with set (a 40 x 60 block at (10,
        #     10) of the inside);
        #   - the HELD paragraph##type_switch_icon draw_box/5 at (60, 10),
        #     19 x 37 (p_icon.esp:177-186, the compiled .ptf run through
        #     execute_graphics_command/2): first over the black block
        #     (its two width-2 `reset` lines carve white, its four width-1
        #     `set` lines draw nothing new), then on white (the four set
        #     lines only: (19 + 18 + 37 + 35) dots);
        #   - draw_line/5 (1 dot, solid, exclusive_or: TM-125 p17's
        #     defaults), slanted: 100 dots; drawn twice, the frame is back
        #     (the plan's "XOR twice erases");
        #   - draw_string/4 at (100, 80): read back as text;
        #   - a fill at (430, 270), 50 x 50, cut to the inside: 10 x 10;
        #   - transfer/8 (copy) of the box to (220, 10);
        #   - get_mouse_position/3 after a move to (150, 160): (47, 40);
        #   - refused loudly: a dotted line, an unknown pattern (light_paint
        #     until M8's rest: test_win_m8_patterns), a slanted line leaving
        #     the inside, an unknown command (draw_bars; draw_arc until M8's
        #     rest: test_win_m8_shapes).
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   G1 draw_line/5's default op `set` instead of exclusive_or (the plan's
        #      injection): this test FAILS, nothing else.
        #   G2 no clipping of fills to the inside: this test FAILS, nothing else.
        #   G3 execute_graphics_command/2 skips each command: this test FAILS,
        #      nothing else.
        #   G4 a horizontal line's width ignored: this test FAILS, nothing else.
        import windev
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        want = winfb.Frame()
        want.rows = list(fr.rows)

        def fill(x, y, wd, ht, r):
            want.command(winfb.FILL << 4 | r, [X0 + x, Y0 + y, wd, ht, 0, 0])

        def box(x, y, wd, ht, carve):
            if carve:
                fill(x, y, wd, 2, 1)        # width 2 goes up from Y + 1
                fill(x, y, 2, ht, 1)
            fill(x, y + ht - 1, wd, 1, 0)
            fill(x + 1, y + ht - 2, wd - 1, 1, 0)
            fill(x + wd - 1, y, 1, ht, 0)
            fill(x + wd - 2, y + 2, 1, ht - 2, 0)
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 10, 10, 40, 60, K.Atom('set')))
        fill(10, 10, 40, 60, 0)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(self.held_draw_box(m, w, 10, 10, 19, 37), 1)
        box(10, 10, 19, 37, True)
        self.assertEqual(fr.rows, want.rows)
        n0 = fr.count()
        self.assertEqual(self.held_draw_box(m, w, 60, 10, 19, 37), 1)
        box(60, 10, 19, 37, False)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(fr.count() - n0, 19 + 18 + 37 + 35 - 4)     # the columns cross the two rows
        # the slanted line, exclusive_or: once 100 dots, twice none
        n0 = fr.count()
        self.assertTrue(self.send(m, w, 'draw_line', 100, 10, 199, 59))
        self.assertEqual(fr.count() - n0, 100)
        self.assertTrue(self.send(m, w, 'draw_line', 100, 10, 199, 59))
        self.assertEqual(fr.rows, want.rows)
        # a string at (100, 80): its glyphs test_11's bias, 3 rows, lower
        self.assertTrue(self.send(m, w, 'draw_string', 100, 80, K.Str('window M8')))
        self.assertEqual(windev.read_cells(fr, X0 + 100, Y0 + 83, 9, 1), ['window M8'])
        self.assertTrue(self.send(m, w, 'draw_string', 100, 80, K.Str('window M8')))
        self.assertEqual(fr.rows, want.rows)
        # a fill cut to the inside (440 x 280)
        n0 = fr.count()
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 430, 270, 50, 50, K.Atom('set')))
        self.assertEqual(fr.count() - n0, 100)
        fill(430, 270, 10, 10, 0)
        self.assertEqual(fr.rows, want.rows)
        # transfer/8: the box copied to (220, 10)
        self.assertTrue(self.send(m, w, 'transfer', 60, 10, 220, 10, 19, 37, K.Atom('copy')))
        want.command(winfb.COPY << 4 | 3, [X0 + 60, Y0 + 10, 19, 37, X0 + 220, Y0 + 10])
        self.assertEqual(fr.rows, want.rows)
        # the mouse
        K.call_class_method(m, 'simpos##coordinator', 'event', [K.Vec([K.Atom('move'), 150, 160])])
        m.reset()
        xy = [K.Var(), K.Var()]
        self.assertTrue(any(True for _ in m.solve_send(w, 'get_mouse_position', xy + [w])))
        self.assertEqual([K.resolve(v) for v in xy], [47, 40])
        # loud refusals; the frame unchanged
        for sel, args in (('draw_line', [0, 0, 10, 0, 1, K.Atom('dotted'), K.Atom('set')]),
                          ('draw_filled_rectangle', [0, 0, 5, 5, 0, K.Atom('zigzag'), K.Atom('set')]),
                          ('draw_line', [400, 0, 460, 30]),
                          ('execute_graphics_command', [K.Cons(K.Vec([K.Atom('draw_bars'), K.Vec([1, 2])]),
                                                               K.NIL)])):
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, sel, *args)
            self.assertIn('graphics_refused', str(e.exception.detail), sel)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())
        # the screen (psi/winshot.py `graphics`)
        m, fr = self.graphics_run()
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.GRAPHICS_PIN)

    GRAPHICS_PIN = ('474934e92fd173c2bff282d7575dd0e7fb0d04cbf6ab19ffee573943b95bf1ee', 121997)

    def test_win_m8_forms(self):
        # M8, the other argument forms of window.md §2.5 (each beside the
        # forms test_win_m8_graphics draws), checked against winfb-built
        # frames and dot counts:
        #   - draw_rectangle/5 (1 dot, solid, exclusive_or): the outline of
        #     30 x 20, 2*30 + 2*18 dots; twice, the frame is back;
        #   - draw_rectangle/8 with Line 2 and set: four fills inward;
        #     draw_rectangle/7 `filled` (IPSJ 36239 p5's style): the whole
        #     area, exclusive_or;
        #   - draw_line/6, the VARIANT: an integer is the width (3 dots,
        #     exclusive_or), an atom the op (`set`, 1 dot: drawn twice, it
        #     stays); draw_line/7 (Width, Style; exclusive_or);
        #   - draw_filled_rectangle/8 with pattern fix;
        #   - draw_string/5 both readings (an op name, or a font) and
        #     draw_string/6 (font, op), the font the HELD test_11 file
        #     (font create/3): read back as text;
        #   - the HELD paragraph##g_window local draw_list/8 (g_window.esp
        #     :130-158, the mono list: numbered draw_string commands of five
        #     elements, font and `set`) run on the compiled .ptf, its list
        #     given to execute_graphics_command/2 (its tail left unbound,
        #     as draw_list/8's last clause leaves it): "1 42", "2 7" at
        #     (21, 200) and (21, 218);
        #   - a slanted line leaving the inside, on a window covered by
        #     another, refuses BEFORE anything is lifted: the frame is
        #     unchanged and save memory holds no more areas than before.
        # Injections, OBSERVED: see test_win_m8_markers's header.
        import windev
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        want = winfb.Frame()
        want.rows = list(fr.rows)

        def fill(x, y, wd, ht, r):
            want.command(winfb.FILL << 4 | r, [X0 + x, Y0 + y, wd, ht, 0, 0])

        def drawn(sel, *args):
            n0 = fr.count()
            self.assertTrue(self.send(m, w, sel, *args), sel)
            return fr.count() - n0
        # rectangles
        self.assertEqual(drawn('draw_rectangle', 10, 10, 30, 20), 2 * 30 + 2 * 18)
        self.assertEqual(drawn('draw_rectangle', 10, 10, 30, 20), -(2 * 30 + 2 * 18))
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(drawn('draw_rectangle', 50, 10, 30, 20, 2, K.Atom('solid'), K.Atom('set')),
                         2 * 2 * 30 + 2 * 2 * 16)
        fill(50, 10, 30, 2, 0)
        fill(50, 28, 30, 2, 0)
        fill(50, 12, 2, 16, 0)
        fill(78, 12, 2, 16, 0)
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(drawn('draw_rectangle', 90, 10, 30, 20, 1, K.Atom('filled')), 600)
        self.assertEqual(drawn('draw_rectangle', 90, 10, 30, 20, 1, K.Atom('filled')), -600)
        # lines: draw_line/6's two readings, draw_line/7
        self.assertEqual(drawn('draw_line', 10, 50, 59, 50, 3), 150)
        fill(10, 48, 50, 3, 2)                  # width going up
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(drawn('draw_line', 10, 60, 59, 60, K.Atom('set')), 50)
        self.assertEqual(drawn('draw_line', 10, 60, 59, 60, K.Atom('set')), 0)
        fill(10, 60, 50, 1, 0)
        self.assertEqual(drawn('draw_line', 10, 70, 10, 89, 2, K.Atom('solid')), 40)
        fill(10, 70, 2, 20, 2)
        self.assertEqual(fr.rows, want.rows)
        # draw_filled_rectangle/8, pattern fix
        self.assertEqual(drawn('draw_filled_rectangle', 130, 10, 10, 10, 0, K.Atom('fix'), K.Atom('set')), 100)
        fill(130, 10, 10, 10, 0)
        self.assertEqual(fr.rows, want.rows)
        # strings: /5 an op, /5 a font, /6 a font and an op
        ((_n, font),) = K.call_class_method(m, 'simpos##font', 'create', [K.Str('font:test_11.font'), K.Var()])
        self.assertTrue(self.send(m, w, 'draw_string', 10, 100, K.Str('by op'), K.Atom('set')))
        self.assertTrue(self.send(m, w, 'draw_string', 10, 100, K.Str('by op'), K.Atom('set')))
        self.assertEqual(windev.read_cells(fr, X0 + 10, Y0 + 103, 5, 1), ['by op'])
        self.assertTrue(self.send(m, w, 'draw_string', 10, 120, K.Str('by font'), font))
        self.assertEqual(windev.read_cells(fr, X0 + 10, Y0 + 123, 7, 1), ['by font'])
        self.assertTrue(self.send(m, w, 'draw_string', 10, 120, K.Str('by font'), font))
        self.assertTrue(self.send(m, w, 'draw_string', 10, 140, K.Str('both'), font, K.Atom('exclusive_or')))
        self.assertEqual(windev.read_cells(fr, X0 + 10, Y0 + 143, 4, 1), ['both'])
        self.assertTrue(self.send(m, w, 'draw_string', 10, 140, K.Str('both'), font, K.Atom('exclusive_or')))
        # `reset` is reverse video (owner decision 10 (b), the window
        # clean-up milestone, 2026-12-13; until then it cleared the glyph's
        # dots and this frame was want's again): over "by op" the five
        # cells are set and the glyph's dots cleared, so the change is the
        # cells' whole rectangle
        pre = list(fr.rows)
        self.assertTrue(self.send(m, w, 'draw_string', 10, 100, K.Str('by op'), K.Atom('reset')))
        diff = [a ^ b for a, b in zip(pre, fr.rows)]
        ys = [y for y, d in enumerate(diff) if d]
        self.assertEqual(len({diff[y] for y in ys}), 1)
        d = diff[ys[0]]
        xs = sorted(1279 - k for k in range(1280) if d >> k & 1)
        self.assertEqual(xs, list(range(xs[0], xs[-1] + 1)))
        self.assertEqual((xs[0] - X0, ys[0] - Y0, len(xs), len(ys)), REVERSE_BY_OP)
        self.assertTrue(all(pre[y] & fr.rows[y] & d == 0 for y in ys))
        # the held g_window mono list
        cid = 'paragraph##g_window'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        m.reset()
        dl = K.Var()
        (dl,) = [K.resolve(dl) for _ in m.solve((m.code(cid), ps[('draw_list', 8)].offset),
                                                [10, 200, 1, K.Cons(42, K.Cons(7, K.NIL)), dl, font, 30, 280])]
        self.assertTrue(self.send(m, w, 'execute_graphics_command', dl))
        self.assertEqual(windev.read_cells(fr, X0 + 21, Y0 + 203, 4, 1), ['1 42'])
        self.assertEqual(windev.read_cells(fr, X0 + 21, Y0 + 221, 4, 1), ['2 7'])
        # the covered window's refused line
        m, w = self.graphics_window()
        opts = K.Cons(K.Vec([K.Atom('position'), 300, 200]), K.NIL)
        ((_o, w2),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, w2, 'activate'))
        C = K.ClassRef('simpos##coordinator')
        self.assertIs(self._walk(m.get_slot(C, 'windows'))[0], w2)
        fr = windev.device(m).frame
        rows = list(fr.rows)
        S = K.ClassRef('simpos##save_memory')
        used = len(self._walk(m.get_slot(S, 'used')))
        with self.assertRaises(K.Refusal) as e:
            self.send(m, w, 'draw_line', 400, 0, 460, 30)
        self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(len(self._walk(m.get_slot(S, 'used'))), used)

    # window M8's rest: the named patterns' looks (OURS, window_pane.esp
    # named/3), a word for each of 4 rows
    NAMED_PATTERNS = {'light_paint': [0x7777, 0xDDDD, 0x7777, 0xDDDD], 'dotted': [0xAAAA, 0, 0xAAAA, 0],
                      'mesh': [0xFFFF, 0x8888, 0x8888, 0x8888],
                      'small_mesh': [0xAAAA, 0x5555, 0xAAAA, 0x5555],
                      'left_hatch': [0x8888, 0x4444, 0x2222, 0x1111],
                      'right_hatch': [0x1111, 0x2222, 0x4444, 0x8888],
                      # window M8's stops (2026-11-26): density INFERENCE, dots OURS
                      'rough_dotted': [0x8888, 0, 0x2222, 0]}

    def pattern_dot(self, p, x, y):
        # the reference: pattern P's dot at inside (X, Y), the tile
        # anchored at the inside's top-left; a pattern string a 64 x 64
        # tile of 4 words a row (INFERENCE, standard_io_window.esp
        # "PATTERNS")
        if isinstance(p, K.Atom):
            wd = self.NAMED_PATTERNS[p.name][y % 4]
        else:
            wd = p.codes()[(y % 64) * 4 + (x % 64) // 16]
        return (wd >> (15 - x % 16)) & 1

    def pattern_fill(self, want, p, x, y, wd, ht, iw=440, ih=280):
        # the reference fill (set) of P over (X, Y, WD, HT) cut to the inside
        X0, Y0 = self.GRAPHICS_AT
        for yy in range(max(y, 0), min(y + ht, ih)):
            for xx in range(max(x, 0), min(x + wd, iw)):
                if self.pattern_dot(p, xx, yy):
                    want.rows[Y0 + yy] |= 1 << (1279 - X0 - xx)

    def held_patterns(self, m):
        # the HELD paragraph##bar_v local set_pattern/2 (bar_v.esp:333-362)
        # for N = 0..5, run on the compiled .ptf
        cid = 'paragraph##bar_v'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        out = []
        for n in range(6):
            m.reset()
            v = K.Var()
            (got,) = [K.resolve(v) for _ in m.solve((m.code(cid), ps[('set_pattern', 2)].offset), [n, v])]
            out.append(got)
        return out

    def test_win_m8_patterns(self):
        # M8's rest, fill patterns (window.md §2.5; standard_io_window.esp
        # "PATTERNS", window_pane.esp pattern_in/7): draw_filled_rectangle/8
        # with a pattern other than fix, drawn as styled lines of the
        # frozen device line (windev line/8, winfb's style operand).
        #   - the HELD bar_v set_pattern/2 (needs blt 44, kl0_opcodes.tsv)
        #     gives light_paint, a string, dotted and three strings for N
        #     = 0..5; each string is 256 words, the set_pattern1 words each
        #     four times running;
        #   - the HELD paragraph##g_window local draw_list_b/8 (g_window.esp
        #     :160-183, the mono bar list) with those six patterns and the
        #     numbers 1..6, its list given to execute_graphics_command/2:
        #     each 17 x 11 bar equals the reference (pattern_dot: a string
        #     read as a 64 x 64 tile, 4 words a row, INFERENCE), and its
        #     number is read back beside it;
        #   - the six named patterns and a rectangle cut at the inside's
        #     left edge, against a frame built dot by dot;
        #   - exclusive_or twice erases a patterned fill;
        #   - refused loudly: an unknown pattern name, a string not of 256
        #     words; the frame unchanged.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK; rerun at the final code with the
        # Window tests, the results below):
        #   G10 styled/6 does not turn the word by the piece's column:
        #       this test, test_win_m8_shapes (its light_paint disc) and
        #       test_win_m8_rest_screen FAIL, nothing else.
        #   G11 row_words/6 reads a pattern string 1 word a row: this test
        #       and test_win_m8_rest_screen FAIL, nothing else.
        #   G12 blt 44 puts the quotient where the remainder goes: this
        #       test and test_win_m8_rest_screen FAIL, nothing else
        #       (test_kl0's census does not run set_pattern/2's values).
        import windev
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        pats = self.held_patterns(m)
        self.assertEqual([p.name if isinstance(p, K.Atom) else len(p.codes()) for p in pats],
                         ['light_paint', 256, 'dotted', 256, 256, 256])
        self.assertEqual(pats[5].codes()[:8], [0x5555] * 4 + [0xAAAA] * 4)
        self.assertEqual(pats[1].codes()[:32], [0x1010] * 4 + [0] * 12 + [0x0101] * 4 + [0] * 12)
        # the held g_window mono bar list
        cid = 'paragraph##g_window'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        ((_n, font),) = K.call_class_method(m, 'simpos##font', 'create', [K.Str('font:test_11.font'), K.Var()])
        items = K.NIL
        for i in reversed(range(6)):
            items = K.Cons(pats[i], K.Cons(i + 1, items))
        m.reset()
        dl = K.Var()
        (dl,) = [K.resolve(dl) for _ in m.solve((m.code(cid), ps[('draw_list_b', 8)].offset),
                                                [10, 10, 1, items, dl, font, 30, 280])]
        self.assertTrue(self.send(m, w, 'execute_graphics_command', dl))

        def region(f, x, y, wd, ht):
            return [(f.rows[Y0 + y + j] >> (1280 - X0 - x - wd)) & ((1 << wd) - 1) for j in range(ht)]
        for i, p in enumerate(pats):
            y = 10 + 18 * i
            ref = winfb.Frame()
            self.pattern_fill(ref, p, 10, y + 3, 17, 11)
            self.assertEqual(region(fr, 10, y + 3, 17, 11), region(ref, 10, y + 3, 17, 11), i)
            # the glyph lies test_11's bias, 3 rows, below the string's Y
            # (since 2026-11-26), so its cell top meets the bar's
            self.assertEqual(windev.read_cells(fr, X0 + 33, Y0 + y + 3, 1, 1), [str(i + 1)])
        # the named patterns, and one cut at the left edge
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        want = winfb.Frame()
        want.rows = list(fr.rows)
        for i, name in enumerate(sorted(self.NAMED_PATTERNS)):
            p, x, y = K.Atom(name), 5 + i * 70, 5
            self.assertTrue(self.send(m, w, 'draw_filled_rectangle', x, y, 67, 83, 1, p, K.Atom('set')))
            self.pattern_fill(want, p, x, y, 67, 83)
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', -7, 100, 53, 61, 0, pats[4], K.Atom('set')))
        self.pattern_fill(want, pats[4], -7, 100, 53, 61)
        self.assertEqual(fr.rows, want.rows)
        # exclusive_or twice
        n0 = fr.count()
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 100, 100, 77, 50, 1, pats[5],
                                  K.Atom('exclusive_or')))
        self.assertEqual(fr.count() - n0, sum(self.pattern_dot(pats[5], x, y)
                                              for x in range(100, 177) for y in range(100, 150)))
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 100, 100, 77, 50, 1, pats[5],
                                  K.Atom('exclusive_or')))
        self.assertEqual(fr.rows, want.rows)
        # refusals
        bad = K.Str('')
        bad.set_codes([0x5555] * 16)
        for pt in (K.Atom('zigzag'), bad):
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, 'draw_filled_rectangle', 0, 0, 5, 5, 0, pt, K.Atom('set'))
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    def image_ref(self, want, codes, x, y, wd, ht):
        # the reference restore_image/6: WD x HT dots at inside (X, Y),
        # ceil(WD/16) words a row, MSB leftmost, opaque, a 1 white (the
        # saved words' sense since 2026-11-26)
        X0, Y0 = self.GRAPHICS_AT
        n = (wd + 15) // 16
        for j in range(ht):
            for i in range(wd):
                bit = 1 << (1279 - X0 - x - i)
                if (codes[j * n + i // 16] >> (15 - i % 16)) & 1:
                    want.rows[Y0 + y + j] &= ~bit
                else:
                    want.rows[Y0 + y + j] |= bit

    def test_win_m8_images(self):
        # M8's rest, images (window.md §2.5; standard_io_window.esp
        # "IMAGES", window_pane.esp image_in/6, bitmap.esp):
        #   - :get_plane_count(#bitmap, N) is 1, so the HELD
        #     profiler_icon_image_lib's class slot `color` (initialised by
        #     its color_check2/1) is 1, the monochrome path;
        #   - light_paint MEASURED: the HELD profiler_mono_selector_image
        #     (p_v_imag.esp:151-152, :228: fix set, light_paint reset, saved
        #     at (0, 0)) has 16#"7777" only on even rows and 16#"DDDD" only
        #     on odd ones: window_pane.esp's light_paint, the saved words
        #     being 1 = white (since 2026-11-26; it was read as the
        #     complement, 8888 and 2222, before);
        #   - restore_image/6 of the HELD profiler_icon_image3 (16 x 112)
        #     over a black block: opaque, equal to the reference; twice,
        #     the same frame;
        #   - the HELD paragraph##type_switch_icon :draw/6 (p_icon.esp:170
        #     -186: three draw_box/5 and :restore(#profiler_icon_image_lib,
        #     Win, image1, X+1, Y+24, 16, h1), whose restore/7 adjusts Y by
        #     get_label_height/2 - 24 and sends restore_image/6) equals the
        #     three held draw_box/5 and the reference image1 at (X+1, Y+24
        #     + 16 - 24); get_label_height/2 is 16;
        #   - refused loudly: an image leaving the inside, a string too
        #     short for its size; the frame unchanged.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK; rerun at the final code with the
        # Window tests, the results below):
        #   G13 image_in/6 draws transparent (no reset of the area): this
        #       test and test_win_m8_rest_screen FAIL, nothing else.  (G13
        #       predates 2026-11-26's 1 = white sense; the area is now set,
        #       so the injection's analogue is "no set of the area".)
        #   G14 get_plane_count/2 answers 3: this test FAILS and
        #       test_win_m8_rest_screen ERRORS, nothing else.
        import windev
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        self.assertEqual(K.call_class_method(m, 'simpos##bitmap', 'get_plane_count', [K.Var()]), [[1]])
        self.assertEqual(m.get_slot(K.ClassRef('paragraph##profiler_icon_image_lib'), 'color'), 1)

        def image(cid):
            ((s,),) = K.call_class_method(m, cid, 'get', [K.Var()])
            return s.codes()
        sel = image('paragraph##profiler_mono_selector_image')
        self.assertEqual(len(sel), 24 * 238)
        rows = {0x7777: set(), 0xDDDD: set()}
        for i, c in enumerate(sel):
            if c in rows:
                rows[c].add((i // 24) % 2)
        self.assertEqual(rows, {0x7777: {0}, 0xDDDD: {1}})
        lp = self.NAMED_PATTERNS['light_paint']
        self.assertEqual([0x7777, 0xDDDD], lp[:2])
        # restore_image/6, opaque over black
        img3 = image('paragraph##profiler_icon_image3')
        self.assertEqual(len(img3), 112)
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 0, 0, 40, 130, K.Atom('set')))
        want = winfb.Frame()
        want.rows = list(fr.rows)
        ((s3,),) = K.call_class_method(m, 'paragraph##profiler_icon_image3', 'get', [K.Var()])
        self.assertTrue(self.send(m, w, 'restore_image', s3, 10, 10, 16, 112))
        self.image_ref(want, img3, 10, 10, 16, 112)
        self.assertEqual(fr.rows, want.rows)
        self.assertTrue(self.send(m, w, 'restore_image', s3, 10, 10, 16, 112))
        self.assertEqual(fr.rows, want.rows)
        # the held icon's draw/6, against its own draw_box/5 and the image
        lh = K.Var()
        self.assertTrue(self.send(m, w, 'get_label_height', lh))
        self.assertEqual(K.resolve(lh), 16)
        ic = K.make_instance(m, 'paragraph##type_switch_icon')
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(ic, 'draw', [100, 20, 20, 84, w, ic])))
        m2, w2 = self.graphics_window()
        self.assertTrue(self.send(m2, w2, 'draw_filled_rectangle', 0, 0, 40, 130, K.Atom('set')))
        self.assertTrue(self.send(m2, w2, 'restore_image', s3, 10, 10, 16, 112))
        for k in range(3):
            self.assertEqual(self.held_draw_box(m2, w2, 100, 20 + 28 * k, 19, 28), 1)
        ref = winfb.Frame()
        ref.rows = list(windev.device(m2).frame.rows)
        self.image_ref(ref, image('paragraph##profiler_icon_image1'), 101, 20 + 24 + 16 - 24, 16, 84)
        self.assertEqual(fr.rows, ref.rows)
        # refusals
        rows = list(fr.rows)
        for args in ((s3, 430, 10, 16, 112), (s3, 10, 10, 16, 113)):
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, 'restore_image', *args)
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    # window M8's rest, shapes: the reference dots of window_pane.esp
    # shape_in/9 (OURS rules, its header), repeated here dot by dot
    SINE = [0, 18, 36, 54, 71, 89, 107, 125, 143, 160, 178, 195, 213, 230, 248, 265, 282, 299,
            316, 333, 350, 367, 384, 400, 416, 433, 449, 465, 481, 496, 512, 527, 543, 558, 573,
            587, 602, 616, 630, 644, 658, 672, 685, 698, 711, 724, 737, 749, 761, 773, 784, 796,
            807, 818, 828, 839, 849, 859, 868, 878, 887, 896, 904, 912, 920, 928, 935, 943, 949,
            956, 962, 968, 974, 979, 984, 989, 994, 998, 1002, 1005, 1008, 1011, 1014, 1016,
            1018, 1020, 1022, 1023, 1023, 1024, 1024]

    def unit(self, d):
        q, r = divmod(d % 360, 90)
        sr, cr = self.SINE[r], self.SINE[90 - r]
        return [(cr, sr), (-sr, cr), (-cr, -sr), (sr, -cr)][q]

    def shape_dots(self, rx, ry, wd, angles=None):
        # the dots (dx, dy) from the centre (dy down) of shape_in/9
        def h(r, y):
            x = r
            while x * x > r * r + r - y * y:
                x -= 1
            return x

        def half(a, b, hh):
            return a if b == 0 else a * hh // b
        ri = ry - wd
        sec = None
        if angles and angles[0] % 360 != angles[1] % 360:
            sec = (self.unit(angles[0]), self.unit(angles[1]),
                   (angles[1] - angles[0]) % 360 > 180)
        dots = set()
        for y in range(ry + 1):
            a = half(rx, ry, h(ry, y))
            b = None
            if wd > 0 and ri >= 0 and rx - wd >= 0 and y <= ri:
                b = half(rx - wd, ri, h(ri, y))
            for u in ([y] if y == 0 else [y, -y]):
                for x in range(-a, a + 1):
                    if b is not None and abs(x) <= b:
                        continue
                    if sec:
                        (c1, s1), (c2, s2), wide = sec
                        i1, i2 = c1 * u - s1 * x >= 0, c2 * u - s2 * x <= 0
                        if not ((i1 or i2) if wide else (i1 and i2)):
                            continue
                    dots.add((x, -u))
        return dots

    def rim(self, cx, cy, r, a):
        c, s = self.unit(a)
        return cx + (r * c + 512) // 1024, cy - (r * s + 512) // 1024

    def put_dots(self, want, cx, cy, dots, pattern=None, iw=440, ih=280):
        X0, Y0 = self.GRAPHICS_AT
        for dx, dy in dots:
            x, y = cx + dx, cy + dy
            if 0 <= x < iw and 0 <= y < ih and (pattern is None or self.pattern_dot(pattern, x, y)):
                want.rows[Y0 + y] |= 1 << (1279 - X0 - x)

    def put_line(self, want, x1, y1, x2, y2, wd, op=0):
        # draw_line_in/7's line, op OP (0 set, 2 exclusive_or): a fill when level or upright, else
        # the device line (windev line/7, style all ones).  The PSI's geometry
        # (psi/readme/window_m8-m11.md "The PSI's line geometry", since 2026-11-26): an
        # x-major line widens upward (the device's downward, so it is sent
        # Wd - 1 rows up), and a slanted line is sent from its second end
        # point, so the device's Bresenham rounds ties toward the first
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        if y1 == y2:
            want.command(winfb.FILL << 4 | op, [X0 + min(x1, x2), Y0 + y1 - wd + 1, abs(x2 - x1) + 1, wd, 0, 0])
        elif x1 == x2:
            want.command(winfb.FILL << 4 | op, [X0 + x1, Y0 + min(y1, y2), wd, abs(y2 - y1) + 1, 0, 0])
        else:
            up = wd - 1 if abs(x2 - x1) >= abs(y2 - y1) else 0
            want.command(winfb.LINE << 4 | op, [X0 + x2, Y0 + y2 - up, X0 + x1, Y0 + y1 - up, wd, 0xffff])

    def test_win_m8_shapes(self):
        # M8's rest, shapes (window.md §2.5; standard_io_window.esp
        # "SHAPES", window_pane.esp shape_in/9, fan_in/8, lines_in/5):
        # the selectors and argument orders PRINTED WINCS p3 and
        # PRINTED-INTERFACE TM-785 p40, the dots OURS, each drawing checked
        # against shape_dots/4 (the rules repeated dot by dot) or the winfb
        # commands of its lines:
        #   - draw_circle/7 (the HELD kappa make_copyright/2 arguments,
        #     MOPMANAGER.ESP:154 `(Window,16,22,10,1,solid,set)`, and a
        #     3-dot outline), draw_filled_circle/5, draw_ellipse/8,
        #     draw_filled_ellipse/7 cut to the inside;
        #   - draw_arc/9 280 to 40 (through 0: the TM-785 p40 angles),
        #     draw_elliptical_arc/10 95 to 170, draw_filled_fan/9 30 to 300
        #     (a sweep of 270, wider than 180);
        #   - draw_fan/9: the arc and its two slanted radii;
        #   - draw_filled_circle/7 with light_paint (pattern_dot/4's dots);
        #   - draw_graph/2 (the held kwic scrolls.esp:1135 form: a list of
        #     (X, Y)) open, draw_polygon/9 closed;
        #   - execute_graphics_command/2 with TM-785 p40's vectors
        #     draw_circle {CX, CY, R, W, St, Op} and draw_arc;
        #   - exclusive_or twice erases a filled fan and an arc;
        #   - refused loudly, the frame unchanged: style dotted, an integer
        #     (colour) op, a negative angle, width 0, a polygon leaving the
        #     inside, a fan whose radius leaves it, an unknown pattern.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK; rerun at the final code with the
        # Window tests, the results below):
        #   G15 the disc rule x*x + y*y =< R*R (no + R): this test and
        #       test_win_m8_rest_screen FAIL, nothing else.
        #   G16 a sweep over 180 degrees taken as narrow: this test and
        #       test_win_m8_rest_screen FAIL, nothing else.
        #   G17 no inner ellipse (every outline filled): this test and
        #       test_win_m8_rest_screen FAIL, nothing else.
        #   G18 the polygon not closed: this test and
        #       test_win_m8_rest_screen FAIL, nothing else.
        #   G19 draw_fan/9 without its first radius: this test FAILS,
        #       nothing else.
        #   G20 an outline's op not checked (an integer colour op sent on):
        #       this test FAILS, nothing else.
        #   G21 the second quadrant's cosine not negated: this test FAILS,
        #       nothing else.
        #   E3 TM-785 p40's six-element draw_filled_ellipse vector drawn
        #      (read as {CX, CY, RX, RY, Pattern, Op}), not refused: this
        #      test FAILS, nothing else (test_fep_bridge.py,
        #      test_kl0.py also run: OK).
        import windev
        import winfb
        A = K.Atom
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        want = winfb.Frame()
        want.rows = list(fr.rows)
        S, SET = A('solid'), A('set')

        def drawn(sel, *args):
            self.assertTrue(self.send(m, w, sel, *args), sel)
            self.assertEqual(fr.rows, want.rows, sel)
        self.put_dots(want, 16, 22, self.shape_dots(10, 10, 1))
        drawn('draw_circle', 16, 22, 10, 1, S, SET)
        self.put_dots(want, 60, 60, self.shape_dots(40, 40, 3))
        drawn('draw_circle', 60, 60, 40, 3, S, SET)
        self.put_dots(want, 160, 60, self.shape_dots(30, 30, 0))
        drawn('draw_filled_circle', 160, 60, 30, SET)
        self.put_dots(want, 300, 60, self.shape_dots(60, 25, 2))
        drawn('draw_ellipse', 300, 60, 60, 25, 2, S, SET)
        self.put_dots(want, 420, 260, self.shape_dots(40, 30, 0))
        drawn('draw_filled_ellipse', 420, 260, 40, 30, A('fix'), SET)
        self.put_dots(want, 60, 180, self.shape_dots(50, 50, 4, (280, 40)))
        drawn('draw_arc', 60, 180, 50, 280, 40, 4, S, SET)
        self.put_dots(want, 200, 180, self.shape_dots(60, 30, 3, (95, 170)))
        drawn('draw_elliptical_arc', 200, 180, 60, 30, 95, 170, 3, S, SET)
        self.put_dots(want, 340, 200, self.shape_dots(50, 50, 0, (30, 300)))
        drawn('draw_filled_fan', 340, 200, 50, 30, 300, 1, A('fix'), SET)
        # draw_fan/9: the arc, then the radii (slanted at 20 and 130)
        self.put_dots(want, 120, 240, self.shape_dots(30, 30, 1, (20, 130)))
        for a in (20, 130):
            x, y = self.rim(120, 240, 30, a)
            self.put_line(want, 120, 240, x, y, 1)
        drawn('draw_fan', 120, 240, 30, 20, 130, 1, S, SET)
        lp = A('light_paint')
        self.put_dots(want, 250, 250, self.shape_dots(25, 25, 0), lp)
        drawn('draw_filled_circle', 250, 250, 25, 1, lp, SET)
        # polylines: the graph open, the polygon closed
        pts = [(380, 100), (430, 100), (430, 140), (390, 130)]

        def plist(ps):
            out = K.NIL
            for x, y in reversed(ps):
                out = K.Cons(K.Vec([A(','), x, y]), out)
            return out
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.put_line(want, x1, y1, x2, y2, 1, 2)     # exclusive_or: the shared ends cancel
        drawn('draw_graph', plist(pts))
        tri = [(10, 100), (40, 100), (25, 130)]
        for (x1, y1), (x2, y2) in zip(tri, tri[1:] + tri[:1]):
            self.put_line(want, x1, y1, x2, y2, 2)
        drawn('draw_polygon', plist(tri), 0, 0, 400, 400, 2, S, SET)
        # execute_graphics_command/2 with TM-785 p40's vectors
        self.put_dots(want, 420, 20, self.shape_dots(15, 15, 1))
        self.put_dots(want, 420, 20, self.shape_dots(10, 10, 2, (280, 40)))
        cmds = K.Cons(K.Vec([A('draw_circle'), K.Vec([420, 20, 15, 1, S, SET])]),
                      K.Cons(K.Vec([A('draw_arc'), K.Vec([420, 20, 10, 280, 40, 2, S, SET])]), K.NIL))
        drawn('execute_graphics_command', cmds)
        # exclusive_or: once each dot, twice none
        rows = list(fr.rows)
        X = A('exclusive_or')
        self.assertTrue(self.send(m, w, 'draw_filled_fan', 200, 120, 20, 300, 60, 1, A('fix'), X))
        self.assertNotEqual(fr.rows, rows)
        self.assertTrue(self.send(m, w, 'draw_filled_fan', 200, 120, 20, 300, 60, 1, A('fix'), X))
        self.assertTrue(self.send(m, w, 'draw_arc', 60, 60, 40, 0, 180, 2, S, X))
        self.assertTrue(self.send(m, w, 'draw_arc', 60, 60, 40, 0, 180, 2, S, X))
        self.assertEqual(fr.rows, rows)
        for args in [('draw_circle', 100, 100, 10, 1, A('dotted'), SET),
                     ('draw_circle', 100, 100, 10, 1, S, 1),
                     ('draw_arc', 100, 100, 10, 0, -1, 1, S, SET),
                     ('draw_ellipse', 100, 100, 10, 5, 0, S, SET),
                     # a polygon that leaves the inside is cut at it since
                     # cbcdss (2026-12-27, window_pane.esp lines_in/5)
                     ('draw_fan', 100, 20, 40, 60, 120, 1, S, SET),
                     ('draw_filled_circle', 100, 100, 10, 1, A('zigzag'), SET),
                     # TM-785 p40's six-element draw_filled_ellipse vector,
                     # ambiguous (standard_io_window.esp command/4)
                     ('execute_graphics_command',
                      K.Cons(K.Vec([A('draw_filled_ellipse'), K.Vec([200, 50, 100, 1, A('fix'), SET])]), K.NIL))]:
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, *args)
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    def test_win_m8_stops_ellipse(self):
        # Window M8's stops, item 5 (docs/simpos/m8_stops.md §6, §7 step 1):
        # the held draw_filled_ellipse forms and the rough_dotted pattern.
        #   - /8 `(W, CX, CY, RX, RY, 0, fix, set|reset)`: the HELD icotext
        #     imi_draw_win.esp:250-253 node, its two calls with
        #     XX = 100, Y = 60, L = 3, FS = 16 transcribed (the class does
        #     not compile under espc: 52 of its predicates are refused),
        #     the shadow `set` 5 right and 3 down, the node `reset` over it;
        #   - /6 `(W, CX, CY, RX, RY, Op)`: the HELD gog CGS_DEMO.ESP:416
        #     form (its class needs gog's macro bank `moji`, not held), fix;
        #   - /8 with rough_dotted, and a draw_filled_rectangle/8 with it:
        #     pattern_dot's dots (density INFERENCE, dots OURS);
        #   - kappa2 pdim.esp:1081-1101 get_paint_pattern/2's five names are
        #     all patterns of the stand-in now (:pattern/2);
        #   - execute_graphics_command/2 with a seven-element vector: the /8;
        #   - TM-785 p40's six-element vector still refused loudly.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   S1 /8 drawn with fix whatever its pattern: this test FAILS,
        #      nothing else.
        #   S2 /6 drawn with exclusive_or whatever its op: first run, with
        #      the /6 drawn on white: NOTHING failed (xor = set there); the
        #      /6 is drawn over a half-black block since, and then this test
        #      FAILS, nothing else (Window run).
        #   S3 rough_dotted's rows 0 and 2 swapped: this test and
        #      test_win_m8_patterns FAIL, nothing else.
        import windev
        import winfb
        A = K.Atom
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        want = winfb.Frame()
        want.rows = list(fr.rows)
        SET, RESET, FIX = A('set'), A('reset'), A('fix')

        def drawn(sel, *args):
            self.assertTrue(self.send(m, w, sel, *args), sel)
            self.assertEqual(fr.rows, want.rows, sel)
        # icotext's node: XX + L*FS/2 = 124, Y + FS/2 + 4 = 72, (L+1)*FS/2 = 32,
        # (FS+L)/2 + 4 = 13
        XX, Y, L, FS = 100, 60, 3, 16
        cx, cy, rx, ry = XX + L * FS // 2, Y + FS // 2 + 4, (L + 1) * FS // 2, (FS + L) // 2 + 4
        self.put_dots(want, cx + 5, cy + 3, self.shape_dots(rx, ry, 0))
        drawn('draw_filled_ellipse', cx + 5, cy + 3, rx, ry, 0, FIX, SET)
        X0, Y0 = self.GRAPHICS_AT
        for dx, dy in self.shape_dots(rx, ry, 0):
            want.rows[Y0 + cy + dy] &= ~(1 << (1279 - X0 - cx - dx))
        drawn('draw_filled_ellipse', cx, cy, rx, ry, 0, FIX, RESET)
        self.assertGreater(fr.count(), 0)
        # gog's /6, set over a block that covers its left half (an op other
        # than set shows there)
        want.command(winfb.FILL << 4, [X0 + 250, Y0 + 30, 50, 61, 0, 0])
        drawn('draw_filled_rectangle', 250, 30, 50, 61, SET)
        self.put_dots(want, 300, 60, self.shape_dots(48, 24, 0))
        drawn('draw_filled_ellipse', 300, 60, 48, 24, SET)
        # rough_dotted
        rd = A('rough_dotted')
        for name in ('right_hatch', 'left_hatch', 'small_mesh', 'rough_dotted', 'dotted'):
            m.reset()
            self.assertTrue(K.call_class_method(m, 'simpos##window_pane', 'pattern', [A(name)]), name)
        self.put_dots(want, 100, 200, self.shape_dots(60, 30, 0), rd)
        drawn('draw_filled_ellipse', 100, 200, 60, 30, 1, rd, SET)
        self.pattern_fill(want, rd, 250, 150, 70, 50)
        drawn('draw_filled_rectangle', 250, 150, 70, 50, 1, rd, SET)
        self.assertEqual(sum(self.pattern_dot(rd, x, y) for x in range(16) for y in range(4)), 8)
        # execute_graphics_command/2: the seven-element vector is the /8
        self.put_dots(want, 380, 230, self.shape_dots(30, 20, 0), A('small_mesh'))
        drawn('execute_graphics_command',
              K.Cons(K.Vec([A('draw_filled_ellipse'), K.Vec([380, 230, 30, 20, 1, A('small_mesh'), SET])]), K.NIL))
        rows = list(fr.rows)
        with self.assertRaises(K.Refusal) as e:
            self.send(m, w, 'execute_graphics_command',
                      K.Cons(K.Vec([A('draw_filled_ellipse'), K.Vec([200, 0, 100, 1, A('dotted'), SET])]), K.NIL))
        self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    IW, IH = 440, 280                   # graphics_window's inside

    def flood4(self, fr, x, y):
        # the reference region of paint_in/5 (OURS): the dots 4-connected
        # to the inside's (x, y) with its value, inside the inside
        X0, Y0 = self.GRAPHICS_AT

        def dot(i, j):
            return (fr.rows[Y0 + j] >> (1279 - X0 - i)) & 1
        v, seen, todo = dot(x, y), set(), [(x, y)]
        while todo:
            i, j = todo.pop()
            if (i, j) in seen or not (0 <= i < self.IW and 0 <= j < self.IH) or dot(i, j) != v:
                continue
            seen.add((i, j))
            todo += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
        return seen

    def test_win_m8_stops_surface(self):
        # Window M8's stops, step 3 (docs/simpos/m8_stops.md §2, §7):
        # windows drawn on before they are shown, or never shown, draw into
        # a surface pane, an area of bitmap memory (window_pane.esp
        # create_surface/5; winfb's target, the 2026-11-26 extension;
        # coordinator.esp uncover/3 aims the device at it):
        #   - the HELD paragraph profiler_icon_image_lib make/3
        #     (p_imag.esp:111-129, run through its public
        #     make_image_class_file/3) runs go1-go6, each into a 500 x 400
        #     window it never activates (size(500, 400), label_flag(off),
        #     ...), killed after its save_image/6; the frame is unchanged,
        #     bitmap memory holds no area afterwards, and each image has the
        #     held image's length.  Its :write/4 is replaced by a harness
        #     model that keeps the string (OURS: the files are not wanted).
        #     EACH IMAGE EQUALS the held profiler_icon_image1..6 word for
        #     word (since 2026-11-26: the PSI's line geometry, the saved
        #     words' 1 = white, light_paint, the image origin (3, 8), the
        #     glyph bias and exclusive_or between areas, re-derived from
        #     these images: psi/readme/window_m8-m11.md "The PSI's line geometry");
        #   - kappa2 pdim.esp:579-606's order: a 61 x 64 window painted at
        #     (1, 1) before activate (light_paint), then activated: the shown
        #     inside holds the painted dots (cut to the cells that fit);
        #   - a surface pane's uncover/3 with no unpeel/2 after it (a drawing
        #     refused there), then a fill in a shown window: it lands on the
        #     frame (uncover/3 aims every shown pane at the frame);
        #   - a canvas past the bitmap memory refuses loudly at its first
        #     drawing: since 2026-12-13 (owner; window.md "Save memory
        #     size") 4,080 x 5,200 (1,326,000 words > the software model's
        #     1,310,720); until then icotext util_scroll.esp's 2000 x 2000
        #     (250,000 words > 65,536), which now fits;
        #   - copy/9 from a window never shown refuses loudly (surface_copy)
        #     with an op other than `copy` (any op until 2026-12-27).
        #   - the device's stream replays to the same frame AND bitmap
        #     memory (winfb.run_stream).
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   Q1 a shown pane's uncover/3 does not aim at the frame: this
        #      test FAILS (the fill after the unpeeled uncover lands in the
        #      area), nothing else.
        #   Q2 a surface not cleared on allocation: this test FAILS (the
        #      kappa2 check, the cause not looked into), nothing else.
        #   Q3 activate/1 does not copy the surface: this test FAILS,
        #      nothing else.
        #   Q4 kill/1 does not free a surface: this test ERRORS (INFERENCE,
        #      not checked: six 12,800-word areas outgrow 65,536), nothing else.
        #   L1 (2026-11-26) the tie-break flipped: line_in/7 sends a slanted
        #      line from (X1, Y1), so ties round away from the first end
        #      point: this test FAILS at image 4, 60 dots differing (the
        #      eight slope-1/2 arrow lines), test_win_m8_shapes FAILS (its
        #      put_line reference sends lines reversed) and
        #      test_win_m8_rest_screen FAILS (the pin), nothing else in
        #      Window (only Window run).
        import windev
        import winfb
        A = K.Atom
        SET = A('set')
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        d = windev.device(m)
        fr = d.frame
        before = list(fr.rows)
        got = {}
        key = ('paragraph##profiler_icon_image_lib', 'class', 'write', 4)

        def write(mm):
            got[K.deref(mm.x[2]).name] = list(K.deref(mm.x[0]).codes())
            return mm.proceed()
        K.SIMPOS_MODELS[key] = write
        try:
            L = K.NIL
            for i in range(6, 0, -1):
                L = K.Cons(K.Vec([A('profiler_icon_image%d' % i), K.Str('f%d' % i)]), L)
            m.reset()
            self.assertTrue(K.call_class_method(m, 'paragraph##profiler_icon_image_lib',
                                                'make_image_class_file', [K.Str('x'), L]))
        finally:
            del K.SIMPOS_MODELS[key]
        self.assertEqual(fr.rows, before)
        def ids():
            out, c = [], K.deref(m.get_slot(K.ClassRef('simpos##save_memory'), 'used'))
            while isinstance(c, K.Cons):
                out.append(K.deref(K.deref(c.args[0]).args[0]))
                c = K.deref(c.args[1])
            return out
        self.assertEqual([i for i in ids() if i < 0], [])     # no surface left
        for i in range(1, 7):
            ((h,),) = K.call_class_method(m, 'paragraph##profiler_icon_image%d' % i, 'get', [K.Var()])
            held = h.codes()
            mine = got['profiler_icon_image%d' % i]
            self.assertEqual(len(mine), len(held), i)
            # differing dots per image: none
            self.assertEqual(sum(bin(a ^ b).count('1') for a, b in zip(mine, held)), 0, i)
        # kappa2's order: paint before activate
        opts = K.Cons(K.Vec([A('size'), 61, 64]),
                      K.Cons(K.Vec([A('position'), 700, 500]), K.NIL))
        ((_o, v),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, v, 'paint', 1, 1, A('light_paint'), SET))
        self.assertEqual(fr.rows, before)
        self.assertTrue(self.send(m, v, 'activate'))
        P = m.get_slot(v, 'pane')
        L_, T_, iw, ih = (m.get_slot(P, k) for k in ('left', 'top', 'iw', 'ih'))
        self.assertEqual(m.get_slot(P, 'surface'), 0)
        for j in range(ih):
            for i in range(iw):
                self.assertEqual((fr.rows[T_ + j] >> (1279 - L_ - i)) & 1,
                                 self.pattern_dot(A('light_paint'), i, j), (i, j))
        # a surface pane's uncover with no unpeel, then a shown window's fill
        ((_o, u),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [K.NIL, K.Var()])
        self.assertTrue(self.send(m, u, 'draw_filled_rectangle', 0, 0, 10, 10, SET))
        U = m.get_slot(u, 'pane')
        self.assertNotEqual(m.get_slot(U, 'surface'), 0)
        m.reset()
        self.assertTrue(K.call_class_method(m, 'simpos##coordinator', 'uncover', [U, K.Var()]))
        self.assertIsNotNone(d.aim)
        rows = list(fr.rows)
        self.assertTrue(self.send(m, w, 'draw_filled_rectangle', 0, 0, 8, 1, SET))
        self.assertIsNone(d.aim)
        self.assertNotEqual(fr.rows, rows)
        self.assertEqual(fr.rows[Y0] >> (1280 - X0 - 8) & 0xff, 0xff)
        # icotext's canvas; copy from a window never shown, but with `copy`
        # (that one works since cbcdss, 2026-12-27: test_cbcdss.py
        # test_canvas_copied)
        opts = K.Cons(K.Vec([A('size'), 4080, 5200]), K.NIL)
        ((_o, big),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        rows = list(fr.rows)
        for obj, args in [(big, ('draw_filled_rectangle', 0, 0, 10, 10, SET)),
                          (w, ('copy', u, 0, 0, 20, 20, 10, 10, A('exclusive_or')))]:
            with self.assertRaises(K.Refusal) as e:
                self.send(m, obj, *args)
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(m.get_slot(big, 'pane'), 0)
        m.reset()
        self.assertEqual(K.call_class_method(m, 'simpos##save_memory', 'allocate', [1310721, K.Var()]), [])
        self.assertEqual(fr.rows, rows)
        self.assertTrue(self.send(m, u, 'kill'))
        self.assertEqual(m.get_slot(U, 'surface'), 0)
        self.assertEqual(set(fr.status), {winfb.OK})
        again = winfb.run_stream(d.stream_text())
        self.assertEqual(again.pbm(), fr.pbm())
        self.assertEqual(again.save, fr.save)

    def test_win_m8_stops_matrix(self):
        # Window M8's stops, step 4 (docs/simpos/m8_stops.md §5): copy/9's
        # matrix form `(W, DX, DY, Src, SX, SY, Width, Height, {A, B, C, D,
        # E, F})` (USAGE icotext util_scroll.esp:218-224; the row-major
        # 2 x 3 layout INFERENCE), whole scales only, nearest dot, opaque
        # (window_pane.esp magnify_in/10, OURS):
        #   - icotext's {2,0,0,0,2,0}: a 30 x 20 block of the graphics
        #     window (a disc and a line) drawn 60 x 40 at (200, 100), each
        #     destination dot the source dot (x'/2, y'/2), the rest of the
        #     frame unchanged;
        #   - {3,0,0,0,1,0} from a second window into the graphics window;
        #   - refused loudly, the frame unchanged: shear {1,1,0,0,1,0}, an
        #     offset {2,0,5,0,2,0}, a scale 0, a destination leaving the
        #     inside.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   M5 spread/6 sets dots X+1 .. X+A (one dot right): this test
        #      FAILS, nothing else.
        #   M6 each source row drawn once, not E times: this test FAILS,
        #      nothing else.
        import windev
        import winfb
        A = K.Atom
        SET = A('set')
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        self.assertTrue(self.send(m, w, 'draw_filled_circle', 12, 10, 8, SET))
        self.assertTrue(self.send(m, w, 'draw_line', 0, 19, 29, 0, 1, A('solid'), SET))

        def dot(rows, x, y):
            return (rows[y] >> (1279 - x)) & 1

        def magnified(before, sx, sy, wd, ht, dx, dy, a, e):
            want = list(before)
            for j in range(ht * e):
                for i in range(wd * a):
                    bit = 1 << (1279 - dx - i)
                    if dot(before, sx + i // a, sy + j // e):
                        want[dy + j] |= bit
                    else:
                        want[dy + j] &= ~bit
            return want
        before = list(fr.rows)
        self.assertGreater(sum(dot(before, X0 + i, Y0 + j) for i in range(30) for j in range(20)), 150)
        self.assertTrue(self.send(m, w, 'copy', 200, 100, w, 0, 0, 30, 20, K.Vec([2, 0, 0, 0, 2, 0])))
        self.assertEqual(fr.rows, magnified(before, X0, Y0, 30, 20, X0 + 200, Y0 + 100, 2, 2))
        opts = K.Cons(K.Vec([A('position'), 700, 100]),
                      K.Cons(K.Vec([A('size'), K.Vec([A('ch'), 10]), K.Vec([A('ch'), 3])]), K.NIL))
        ((_o, v),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, v, 'activate'))
        self.assertTrue(self.send(m, v, 'draw_filled_rectangle', 3, 2, 9, 5, SET))
        V = m.get_slot(v, 'pane')
        L, T_ = m.get_slot(V, 'left'), m.get_slot(V, 'top')
        before = list(fr.rows)
        self.assertTrue(self.send(m, w, 'copy', 300, 200, v, 0, 0, 20, 10, K.Vec([3, 0, 0, 0, 1, 0])))
        self.assertEqual(fr.rows, magnified(before, L, T_, 20, 10, X0 + 300, Y0 + 200, 3, 1))
        rows = list(fr.rows)
        for mat in ([1, 1, 0, 0, 1, 0], [2, 0, 5, 0, 2, 0], [0, 0, 0, 0, 2, 0]):
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, 'copy', 10, 10, w, 0, 0, 10, 10, K.Vec(mat))
            self.assertIn('graphics_refused', str(e.exception.detail))
        with self.assertRaises(K.Refusal) as e:
            self.send(m, w, 'copy', 400, 10, w, 0, 0, 30, 20, K.Vec([2, 0, 0, 0, 2, 0]))
        self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    def test_win_m8_stops_read(self):
        # Window M8's stops, step 2 (docs/simpos/m8_stops.md §3, §4, §7):
        # reading dots back on winfb's read (the 2026-11-26 extension, OURS
        # and owner-approved; psi/windev.py read/7, window_pane.esp
        # read_in/6, point_in/4, paint_in/5):
        #   - save_image/6 `(W, String, X, Y, Width, Height)` (USAGE
        #     paragraph p_imag.esp:198) fills the caller's string with the
        #     rectangle, ceil(Width/16) words a row, MSB leftmost, pad dots
        #     0, a 40-wide read (8 pad dots a row) over a filled disc and a
        #     line; again while another window covers part of it: the same
        #     words (uncover/3), the frame unchanged;
        #   - get_point_value/4 on a black and a white dot; set_point_value/4
        #     0 then 1 (TM-125 p17, PRINTED-INTERFACE: 0/1); since
        #     2026-11-26 the words and values are 1 = white (INFERENCE from
        #     the held paragraph images, psi/readme/window_m8-m11.md "The PSI's line
        #     geometry");
        #   - paint/5: gog DISPPBMS.esp:116-118's filled triangle
        #     (draw_polygon/2, then `:paint(W, X+10, Y+10, fix, set)`) and
        #     cil es_gin.esp:1752-1762's draw_triangle (three 1-dot lines,
        #     then two paints), both TRANSCRIBED (neither class compiles
        #     under espc: gog's wait/1 and dot_zahyo/4, cil's
        #     draw_line_in_window/8 are refused), each against flood4's
        #     4-connected region; kappa2 pdim.esp:606's `paint(W, 1, 1,
        #     Pattern, set)` with a pattern (its 0 dots leave the frame);
        #   - refused loudly, the frame unchanged: a read leaving the
        #     inside, a string too short, set_point_value 2, paint with an
        #     integer op.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py,
        # test_kl0.py and test_winfb.py run, all else OK):
        #   P1 the search's next rows widened by a dot each side, unclipped:
        #      this test ERRORS (the cause not looked into; P1b is the
        #      clipped form), nothing else.
        #   P1b the same, clipped to the inside (8-connected): this test
        #      ERRORS at gog's triangle, kl0 StepLimit 20,000,001 (the fill
        #      leaks through the one-dot diagonal into the whole inside),
        #      nothing else.
        #   P2 windev read/7 writes the words from element 1: this test
        #      FAILS, nothing else.
        #   P3 point_in/4 takes the word's last dot: this test FAILS,
        #      nothing else.
        #   P4 set_point_value 0 draws with set: this test FAILS, nothing
        #      else (P4 predates the 1 = white sense, under which 0 does
        #      draw with set; the inverse injection is the one that applies).
        #   P5 winfb's read sets each row's last pad dot: test_winfb
        #      test_read_words and test_read_clip and this test FAIL
        #      (test_winfb and Window run).
        #   P6 read_in/6 without uncover/3 and unpeel/2: this test FAILS
        #      (the covered save_image), nothing else.
        # Not covered: paint/5 on a covered window, and the cursor (the
        # graphics window is never selected).
        import windev
        import winfb
        A = K.Atom
        SET = A('set')
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        self.assertTrue(self.send(m, w, 'draw_filled_circle', 30, 20, 15, SET))
        self.assertTrue(self.send(m, w, 'draw_line', 0, 0, 59, 39, 1, A('solid'), SET))

        def want_words(x, y, wd, ht):
            n = (wd + 15) // 16
            out = []
            for j in range(ht):
                # the words are 1 = white (since 2026-11-26), pads 0
                v = ~(fr.rows[Y0 + y + j] >> (1280 - X0 - x - wd)) & ((1 << wd) - 1)
                v <<= 16 * n - wd
                out += [(v >> (16 * (n - 1 - k))) & 0xffff for k in range(n)]
            return out

        def saved(x, y, wd, ht, extra=0):
            st = K.Str('')
            st.set_codes([0x1234] * (((wd + 15) // 16) * ht + extra))
            self.assertTrue(self.send(m, w, 'save_image', st, x, y, wd, ht))
            return st.codes()
        before = list(fr.rows)
        got = saved(5, 3, 40, 30, 2)
        self.assertEqual(got[:-2], want_words(5, 3, 40, 30))
        self.assertEqual(got[-2:], [0x1234, 0x1234])
        self.assertGreater(sum(bin(c).count('1') for c in got[:-2]), 300)
        self.assertEqual(fr.rows, before)
        # covered: another window over part of the rectangle
        opts = K.Cons(K.Vec([A('position'), 120, 130]),
                      K.Cons(K.Vec([A('size'), K.Vec([A('ch'), 6]), K.Vec([A('ch'), 2])]), K.NIL))
        ((_o, v),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
        self.assertTrue(self.send(m, v, 'activate'))
        covered = list(fr.rows)
        self.assertNotEqual(covered, before)
        self.assertEqual(saved(5, 3, 40, 30), got[:-2])
        self.assertEqual(fr.rows, covered)
        K.call_class_method(m, 'simpos##coordinator', 'select_window', [w])
        # points
        V = K.Var()
        # values in the saved words' sense, 1 = white (since 2026-11-26)
        self.assertTrue(self.send(m, w, 'get_point_value', 30, 20, V))
        self.assertEqual(K.deref(V), 0)
        V = K.Var()
        self.assertTrue(self.send(m, w, 'get_point_value', 100, 100, V))
        self.assertEqual(K.deref(V), 1)
        self.assertTrue(self.send(m, w, 'set_point_value', 100, 100, 0))
        self.assertEqual((fr.rows[Y0 + 100] >> (1279 - X0 - 100)) & 1, 1)
        V = K.Var()
        self.assertTrue(self.send(m, w, 'get_point_value', 100, 100, V))
        self.assertEqual(K.deref(V), 0)
        self.assertTrue(self.send(m, w, 'set_point_value', 100, 100, 1))
        self.assertEqual((fr.rows[Y0 + 100] >> (1279 - X0 - 100)) & 1, 0)

        def painted(x, y, sel_args):
            region = self.flood4(fr, x, y)
            want = list(fr.rows)
            for i, j in region:
                want[Y0 + j] |= 1 << (1279 - X0 - i)
            self.assertTrue(self.send(m, w, 'paint', *sel_args))
            self.assertEqual(fr.rows, want)
            return region
        # gog's filled triangle at X = 200, Y = 50
        X, Y = 200, 50
        def plist(ps):
            out = K.NIL
            for x, y in reversed(ps):
                out = K.Cons(K.Vec([A(','), x, y]), out)
            return out
        self.assertTrue(self.send(m, w, 'draw_polygon', plist(
            [(X + 10, Y + 1), (X + 2, Y + 15), (X + 18, Y + 15), (X + 10, Y + 1)])))
        r = painted(X + 10, Y + 10, (X + 10, Y + 10, A('fix'), SET))
        self.assertTrue(30 < len(r) < 120, len(r))
        # cil's draw_triangle at X = 300, Y = 100 (H = 5)
        X, Y = 300, 100
        X2, Y2, Y3, X3 = X + 5, Y - 5, Y + 5, X + 5 - 2
        for a in [(X, Y, X2, Y2), (X, Y, X2, Y3), (X2, Y2, X2, Y3)]:
            self.assertTrue(self.send(m, w, 'draw_line', *a, 1, A('solid'), SET))
        for y in (Y + 2, Y - 2):
            r = painted(X3, y, (X3, y, A('fix'), SET))
            self.assertTrue(5 < len(r) < 60, len(r))
        # kappa2's paint/5 form with a pattern (pdim.esp:606 seeds an icon's
        # inside at (1, 1)): here the inside of an 80 x 50 outline at
        # (330, 200), seeded at its (1, 1); the pattern's 0 dots stay white.
        # (A region of the whole 440 x 280 inside, ~120,000 dots, passed
        # kl0's 20,000,000-step limit, MEASURED 2026-11-26: paint_in/5
        # tests dot by dot; psi/readme/open.md item.)
        self.assertTrue(self.send(m, w, 'draw_rectangle', 330, 200, 80, 50, 1, A('solid'), SET))
        rows = list(fr.rows)
        region = self.flood4(fr, 331, 201)
        self.assertEqual(len(region), 78 * 48)
        self.assertTrue(self.send(m, w, 'paint', 331, 201, A('small_mesh'), SET))
        for j in range(self.IH):
            for i in range(self.IW):
                d = (fr.rows[Y0 + j] >> (1279 - X0 - i)) & 1
                was = (rows[Y0 + j] >> (1279 - X0 - i)) & 1
                if (i, j) in region:
                    self.assertEqual(d, self.pattern_dot(A('small_mesh'), i, j), (i, j))
                else:
                    self.assertEqual(d, was, (i, j))
        rows = list(fr.rows)
        short = K.Str('')
        short.set_codes([0] * 5)
        for args in [('save_image', short, 0, 0, 16, 10),
                     ('save_image', K.Str(''), 430, 0, 40, 1),
                     ('set_point_value', 1, 1, 2),
                     ('paint', 1, 1, A('fix'), 1)]:
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w, *args)
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    def block(self, fr, x, y, w, h):
        # the dots of the screen rectangle, row by row
        return [(fr.rows[y + j] >> (1280 - x - w)) & ((1 << w) - 1) for j in range(h)]

    def test_win_m8_copy(self):
        # M8's rest, copy/9 between windows (window.md §2.5; USAGE icotext
        # util_scroll.esp:211 `(W, Src, SX, SY, DX, DY, Width, Height, Op)`,
        # the direction INFERENCE; window_pane.esp copy_in/9, OURS):
        #   - a 60 x 40 block of the graphics window (a filled circle and a
        #     line) copied into a second window at (20, 20) of its inside
        #     (exclusive_or onto the empty block): the block's dots there,
        #     the rest of both windows unchanged;
        #   - copied again with exclusive_or: the second window's block
        #     cleared (dots XOR themselves), the frame as before;
        #   - with copy into the second window while a third covers part
        #     of it: the third's dots unchanged, and once the second is
        #     selected (raised) its block shows the source's dots;
        #   - with exclusive_or while a fourth window covers part of the
        #     source: the fourth's dots unchanged, the copy cleared;
        #   - refused loudly, the frame unchanged: the other held form
        #     (an integer second argument: util_scroll.esp:218's matrix
        #     copy, here a rotation: step 4 stands in only scales), a
        #     source not shown (util_scroll's hide_window; with `copy` it
        #     works since cbcdss, 2026-12-27), an
        #     area leaving the inside, a colour (integer) op.
        # paint/5 (USAGE kappa2 pdim.esp:606) with an integer (colour) op is
        # refused loudly too (it was a STOP until step 2 of m8_stops.md;
        # test_win_m8_stops_read).
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK; rerun at the final code with the
        # Window tests, the results below):
        #   C1 copy_in/9 does not draw the destination's own dots back (D)
        #      before the copy goes on through Op: this test FAILS, nothing
        #      else.  (First run, with the first copy `copy` onto the empty
        #      block: NOTHING failed, since D does not matter to `copy`;
        #      the first copy is exclusive_or since.)
        #   C2 the copy drawn `copy` whatever Op: this test FAILS, nothing
        #      else.
        #   C3 the screen under the source's block (B) not drawn back: this
        #      test FAILS, nothing else.
        #   C4 the source saved without uncover/3 (its covers' dots
        #      copied): this test FAILS, nothing else.
        import windev
        import winfb
        A = K.Atom
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame

        def made(x, y, cols, rows):
            opts = K.Cons(K.Vec([A('position'), x, y]),
                          K.Cons(K.Vec([A('size'), K.Vec([A('ch'), cols]), K.Vec([A('ch'), rows])]), K.NIL))
            ((_o, v),) = K.call_class_method(m, 'simpos##standard_io_window', 'create', [opts, K.Var()])
            self.assertTrue(self.send(m, v, 'activate'))
            return v
        self.assertTrue(self.send(m, w, 'draw_filled_circle', 30, 20, 15, A('set')))
        self.assertTrue(self.send(m, w, 'draw_line', 0, 0, 59, 39, 1, A('solid'), A('set')))
        src = self.block(fr, X0 + 0, Y0 + 0, 60, 40)
        self.assertGreater(sum(bin(r).count('1') for r in src), 700)
        w2 = made(700, 100, 20, 10)
        P2 = m.get_slot(w2, 'pane')
        L2, T2 = m.get_slot(P2, 'left'), m.get_slot(P2, 'top')
        before = list(fr.rows)
        self.assertTrue(self.send(m, w2, 'copy', w, 0, 0, 20, 20, 60, 40, A('exclusive_or')))
        self.assertEqual(self.block(fr, L2 + 20, T2 + 20, 60, 40), src)
        want = winfb.Frame()
        want.rows = list(before)
        for j, r in enumerate(src):
            y = T2 + 20 + j
            want.rows[y] = want.rows[y] & ~(((1 << 60) - 1) << (1280 - L2 - 20 - 60)) | (r << (1280 - L2 - 20 - 60))
        self.assertEqual(fr.rows, want.rows)
        self.assertTrue(self.send(m, w2, 'copy', w, 0, 0, 20, 20, 60, 40, A('exclusive_or')))
        self.assertEqual(self.block(fr, L2 + 20, T2 + 20, 60, 40), [0] * 40)
        self.assertEqual(fr.rows, before)
        # a third window over part of the second
        w3 = made(760, 130, 10, 4)
        P3 = m.get_slot(w3, 'pane')
        x3, y3, wd3, ht3 = (m.get_slot(P3, k) for k in ('x', 'y', 'w', 'h'))
        over = self.block(fr, x3, y3, wd3, ht3)
        self.assertTrue(self.send(m, w2, 'copy', w, 0, 0, 20, 20, 60, 40, A('copy')))
        self.assertEqual(self.block(fr, x3, y3, wd3, ht3), over)
        self.assertNotEqual(self.block(fr, L2 + 20, T2 + 20, 60, 40), src)
        K.call_class_method(m, 'simpos##coordinator', 'select_window', [w2])
        self.assertEqual(self.block(fr, L2 + 20, T2 + 20, 60, 40), src)
        # a fourth window over part of the source block: copied with
        # exclusive_or onto its own copy, the second window's block clears,
        # the fourth's dots unchanged
        w4 = made(130, 125, 6, 2)
        P4 = m.get_slot(w4, 'pane')
        x4, y4, wd4, ht4 = (m.get_slot(P4, k) for k in ('x', 'y', 'w', 'h'))
        over = self.block(fr, x4, y4, wd4, ht4)
        self.assertTrue(self.send(m, w2, 'copy', w, 0, 0, 20, 20, 60, 40, A('exclusive_or')))
        self.assertEqual(self.block(fr, x4, y4, wd4, ht4), over)
        self.assertEqual(self.block(fr, L2 + 20, T2 + 20, 60, 40), [0] * 40)
        rows = list(fr.rows)
        (_o, hidden), = K.call_class_method(m, 'simpos##standard_io_window', 'create', [K.NIL, K.Var()])
        for args in [('copy', 0, 0, w, 0, 0, 60, 40, K.Vec([0, 1, 0, 1, 0, 0])),
                     ('copy', hidden, 0, 0, 20, 20, 60, 40, A('exclusive_or')),
                     ('copy', w, 0, 0, 200, 20, 60, 40, A('copy')),
                     ('copy', w, 0, 0, 20, 20, 60, 40, 1),
                     ('paint', 1, 1, A('light_paint'), 1)]:
            with self.assertRaises(K.Refusal) as e:
                self.send(m, w2, *args)
            self.assertIn('graphics_refused', str(e.exception.detail))
        self.assertEqual(fr.rows, rows)
        self.assertEqual(set(fr.status), {winfb.OK})
        self.assertEqual(winfb.run_stream(windev.device(m).stream_text()).pbm(), fr.pbm())

    def graphics_rest_run(self):
        # the screen of psi/winshot.py's `graphics_rest` stage (window M8's
        # rest): in the 40 x 20 graphics window, the HELD g_window bar
        # views (draw_list_b/8 with the held set_pattern/2 strings), the
        # HELD type_switch_icon draw/6 (boxes and its image), and the
        # shapes: a circle outline, an arc, a light_paint fan, a filled
        # ellipse, a polygon.  -> (machine, frame)
        import windev
        A = K.Atom
        m, w = self.graphics_window()
        pats = self.held_patterns(m)
        cid = 'paragraph##g_window'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        ((_n, font),) = K.call_class_method(m, 'simpos##font', 'create', [K.Str('font:test_11.font'), K.Var()])
        items = K.NIL
        for i in reversed(range(6)):
            items = K.Cons(pats[i], K.Cons(i + 1, items))
        m.reset()
        dl = K.Var()
        (dl,) = [K.resolve(dl) for _ in m.solve((m.code(cid), ps[('draw_list_b', 8)].offset),
                                                [10, 10, 1, items, dl, font, 30, 280])]
        self.assertTrue(self.send(m, w, 'execute_graphics_command', dl))
        ic = K.make_instance(m, 'paragraph##type_switch_icon')
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(ic, 'draw', [300, 20, 20, 84, w, ic])))
        S, SET = A('solid'), A('set')
        self.assertTrue(self.send(m, w, 'draw_circle', 380, 60, 40, 2, S, SET))
        self.assertTrue(self.send(m, w, 'draw_arc', 380, 60, 28, 280, 40, 3, S, SET))
        self.assertTrue(self.send(m, w, 'draw_filled_fan', 360, 200, 50, 30, 300, 1, A('light_paint'), SET))
        self.assertTrue(self.send(m, w, 'draw_filled_ellipse', 250, 230, 40, 20, A('fix'), SET))
        pts = K.NIL
        for x, y in reversed([(220, 130), (290, 130), (255, 180)]):
            pts = K.Cons(K.Vec([A(','), x, y]), pts)
        self.assertTrue(self.send(m, w, 'draw_polygon', pts, 0, 0, 400, 400, 2, S, SET))
        return m, windev.device(m).frame

    def test_win_m8_rest_screen(self):
        # the pinned frame of graphics_rest_run (psi/winshot.py
        # `graphics_rest`, docs/simpos/screens/window_graphics_rest.png)
        import windev
        m, fr = self.graphics_rest_run()
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.GRAPHICS_REST_PIN)

    GRAPHICS_REST_PIN = ('328c9fc6980169fb06f6030a909f985589a04ca12b3f763b4de8be7a4fa23996', 128234)

    def choice_run(self):
        # the screen of psi/winshot.py's `choice` stage (window M9): the
        # HELD pimfep superviser's error mode menu (error_mode_menu/2 on
        # the .ptf), error_mode set on, at (300, 200), activated, after the
        # Login PIMOS run.  -> (machine, frame, menu)
        import windev
        m, fr, _ = self.later_run(self.manip_events()['login'])
        m.reset()
        sup = K.make_instance(m, 'pimfep##pimos_fep_superviser')
        v = K.Var()
        self.assertTrue(self.send(m, sup, 'error_mode_menu', v))
        menu = K.resolve(v)
        self.assertTrue(self.send(m, menu, 'set_item_value', K.Atom('error_mode'), K.Atom('on')))
        self.assertTrue(self.send(m, menu, 'set_position', 300, 200))
        self.assertTrue(self.send(m, menu, 'activate'))
        return m, fr, menu

    CHOICE_PIN = ('c836439167906f17228dae5987dff95ebdcffc54fc5012ed8a9d1b5cf6953534', 119543)

    def test_win_m9_choice_screen(self):
        # the pinned frame of choice_run (psi/winshot.py `choice`,
        # docs/simpos/screens/choice_window.png); the committed PNGs
        # decode to their pins (assert_shots)
        import windev
        m, fr, _menu = self.choice_run()
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.CHOICE_PIN)
        self.assert_shots()

    # the error mode menu's outer size: 15 x 5 cells of the default font
    # (11 x 14 dots), window_pane.esp's layout (OURS)
    CHOICE_SIZE = (171, 93)

    def test_win_m9_attribute(self):
        # M9, the manipulator's ATTRIBUTE (TM-125 p8; Fig. 4's sheet;
        # coordinator.esp manipulate/3, choice_done/3): in the run of two
        # requester windows, the manipulator opened on window 2 and its
        # ATTRIBUTE item clicked: a choice window at the mouse, owned by
        # the coordinator, its PERMISSION field (OURS: Fig. 4's one field
        # the stand-ins keep) showing window 2's own `out` reversed.
        # `wait` clicked, then do_it: window 2's permission is wait, the
        # sheet is gone, and the frame is the run's before the
        # manipulator (the selected window's cursor back).  `wait`, then
        # abort: the permission stays out.  The events are the run's own
        # (later_run batches through the coordinator's stream).
        # Injections, OBSERVED: see test_win_m9_choice's header (M1-M4,
        # A1, E1, E2).
        E = self.manip_events()
        C = K.ClassRef('simpos##coordinator')
        login, two = E['login'], E['two']
        m, base, _ = self.later_run(login, two)
        m, sheet, _ = self.later_run(login, two, E['attribute'])
        M = K.resolve(m.get_slot(C, 'sheet'))
        (w2, s), = [self._walk(M)]
        self.assertEqual(s.cid, 'simpos##standard_choice_window')
        self.assertEqual(self._walk(m.get_slot(C, 'choices')), [s])
        P = m.get_slot(s, 'pane')
        self.assertEqual([m.get_slot(P, k) for k in ('x', 'y', 'left', 'top')], [700, 700, 703, 720])
        import windev
        self.assertEqual(windev.read_cells(sheet, 703, 720, 16, 1), ['WINDOW ATTRIBUTE'])
        self.assertEqual(windev.read_cells(sheet, 703 + 15 * 11, 734, 4, 1), ['wait'])
        self.assertEqual((windev.pbm_sha256(sheet), sheet.count()), self.SHOT_PINS['attribute'])
        # the sheet is owned by the coordinator's own process, so its
        # writes go through manager/1's bypass in this run
        owners = [self._walk(o) for o in self._walk(m.get_slot(C, 'owners'))]
        self.assertIn([s, K.deref(m.get_slot(C, 'process'))], owners)
        self.assertNotEqual(K.deref(m.get_slot(C, 'process')), 0)
        # the sheet is not a window the user arranges: a middle click on
        # it opens no manipulator, and MENU's submenu does not list it
        import fep_bridge as FB
        m, mid, _ = self.later_run(login, two, E['attribute'], [FB.mouse('m', 720, 740)])
        self.assertEqual(K.deref(m.get_slot(C, 'menu_pane')), 0)
        self.assertEqual(mid.rows, sheet.rows)
        m, _, _ = self.later_run(login, two, E['attribute'], E['windows'])
        Mp = K.deref(m.get_slot(C, 'menu_pane'))
        listed = [K.deref(K.deref(i).args[1]) for col in self._walk(m.get_slot(Mp, 'columns'))
                  for i in self._walk(col)]
        S2 = self._walk(m.get_slot(C, 'choices'))
        self.assertEqual(len(listed), 2)
        self.assertEqual(len(S2), 1)
        self.assertNotIn(S2[0], listed)
        m, done, _ = self.later_run(login, two, E['attribute'], E['attribute_wait'], E['attribute_do_it'])
        w2 = self.manip_check(m, done, [self.MANIP_W2, self.MANIP_W1])[0]
        self.assertEqual(m.get_slot(w2, 'permission'), K.Atom('wait'))
        self.assertEqual((m.get_slot(C, 'sheet'), self._walk(m.get_slot(C, 'choices'))), (K.NIL, []))
        self.assertEqual(done.rows, base.rows)
        m, kept, _ = self.later_run(login, two, E['attribute'], E['attribute_wait'], E['attribute_abort'])
        w2 = self.manip_check(m, kept, [self.MANIP_W2, self.MANIP_W1])[0]
        self.assertEqual(m.get_slot(w2, 'permission'), K.Atom('out'))
        self.assertEqual(kept.rows, base.rows)

    def test_win_m9_choice(self):
        # M9, the choice window (window.md §2.10, §3.4;
        # standard_choice_window.esp): the HELD pimfep superviser's error
        # mode menu.  After the Login PIMOS run, a pimos_fep_superviser
        # instance's held error_mode_menu/2 (the .ptf: it runs the held
        # local create_error_mode_menu/1 @48a, whose create/3 carries the
        # choice_list and label_flag(off)) gives the menu; then
        # refute_sub_command/2 @36c-3b0's sends (OURS harness: the sends
        # copied, the FEP object's own steps left out): set_item_value/3
        # error_mode on, get_size/3, set_position/3, activate/1:
        #   - the sheet: "   ERROR Mode", then the choose row with `on`
        #     reversed (OURS look), the button row " do_it  abort ";
        #   - a left click on `off` (the coordinator's event/2) reverses
        #     `off` instead, and the coordinator selects nothing;
        #   - a click on do_it, then read/2: [{error_mode, off}], the
        #     held `R = [{error_mode, V}]` shape;
        #   - deactivate/1: the frame as before activate/1 (the selected
        #     window's cursor back), no window or choice left in the
        #     coordinator;
        #   - activated again, `on` clicked (away from the held default
        #     off), do_it: [{error_mode, on}]; then abort clicked: read/2
        #     gives abort;
        #   - set_item_value/3 on a key the menu lacks refuses loudly.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK; rerun at the final code with the
        # Window tests, the results below):
        #   M1 a click on an option does not change the field's value:
        #      this test and test_win_m9_attribute FAIL, nothing else.
        #   M2 the coordinator sends a click on a choice window to a
        #      selection (no choose/3): this test ERRORS and
        #      test_win_m9_attribute FAILS, nothing else.
        #   M3 deactivate/1 does not give the selected window its cursor
        #      back: this test and test_win_m9_attribute FAIL, nothing
        #      else.
        #   M4 read/2 returns the fields' defaults, not their values (the
        #      plan's injection): first run, NOTHING failed (the one edit
        #      ended on the held default, off); with the edit to `on`
        #      added, this test and test_win_m9_attribute FAIL, nothing
        #      else.
        #   A1 ATTRIBUTE's do_it sets nothing (attribute_set/2 ignores the
        #      result): test_win_m9_attribute FAILS, nothing else.
        #   E1 a middle click on a choice window opens the manipulator on
        #      it (no not_choice/2): test_win_m9_attribute FAILS, nothing
        #      else (test_fep_bridge.py,
        #      test_kl0.py also run: OK).
        #   E2 MENU's listed/3 lists the choice windows:
        #      test_win_m9_attribute FAILS, nothing else
        #      (test_fep_bridge.py, test_kl0.py also run: OK).
        import fep_bridge as FB
        import windev
        A = K.Atom
        m, fr, _ = self.later_run(self.manip_events()['login'])
        m.reset()
        C = K.ClassRef('simpos##coordinator')
        sup = K.make_instance(m, 'pimfep##pimos_fep_superviser')
        v = K.Var()
        self.assertTrue(self.send(m, sup, 'error_mode_menu', v))
        menu = K.resolve(v)
        self.assertEqual(menu.cid, 'simpos##standard_choice_window')
        self.assertTrue(self.send(m, menu, 'set_item_value', A('error_mode'), A('on')))
        wv, hv = K.Var(), K.Var()
        self.assertTrue(self.send(m, menu, 'get_size', wv, hv))
        self.assertEqual((K.resolve(wv), K.resolve(hv)), self.CHOICE_SIZE)
        self.assertTrue(self.send(m, menu, 'set_position', 300, 200))
        before = list(fr.rows)
        self.assertTrue(self.send(m, menu, 'activate'))
        pane = m.get_slot(menu, 'pane')
        left, top, cw, ch = (m.get_slot(pane, k) for k in ('left', 'top', 'cw', 'ch'))

        def row(r, c0, n, inverted=()):
            # row R's cells C0.. read back, the INVERTED cells first
            # inverted again in a copy of the frame
            import winfb
            f = winfb.Frame()
            f.rows = list(fr.rows)
            for c, k in inverted:
                f.command(winfb.FILL << 4 | 2, [left + c * cw, top + r * ch, k * cw, ch, 0, 0])
            return windev.read_cells(f, left + c0 * cw, top + r * ch, n, 1)[0]
        self.assertEqual(row(0, 0, 13), '   ERROR Mode')
        self.assertEqual(row(2, 0, 11, [(5, 2)]), '     on off')
        self.assertNotEqual(row(2, 5, 2), 'on')
        self.assertEqual(row(4, 0, 14), ' do_it  abort')     # read_cells drops the trailing space

        def click(c, r):
            K.call_class_method(m, 'simpos##coordinator', 'event',
                                [FB.mouse('l', left + c * cw + cw // 2, top + r * ch + ch // 2)])
        selected = m.get_slot(C, 'selected')
        click(9, 2)
        self.assertEqual(row(2, 0, 11, [(8, 3)]), '     on off')
        self.assertEqual(row(2, 5, 2), 'on')
        self.assertIs(m.get_slot(C, 'selected'), selected)
        click(2, 4)
        r = K.Var()
        self.assertTrue(self.send(m, menu, 'read', r))
        self.assertEqual(repr(K.resolve(r)), repr(K.Cons(K.Vec([A('error_mode'), A('off')]), K.NIL)))
        self.assertTrue(self.send(m, menu, 'deactivate'))
        self.assertEqual(fr.rows, before)
        self.assertNotIn(menu, self._walk(m.get_slot(C, 'windows')))
        self.assertEqual(self._walk(m.get_slot(C, 'choices')), [])
        self.assertTrue(self.send(m, menu, 'activate'))
        # the field edited away from its default (the held default is
        # off): `on` clicked, then do_it
        click(6, 2)
        self.assertEqual(row(2, 0, 11, [(5, 2)]), '     on off')
        click(2, 4)
        r = K.Var()
        self.assertTrue(self.send(m, menu, 'read', r))
        self.assertEqual(repr(K.resolve(r)), repr(K.Cons(K.Vec([A('error_mode'), A('on')]), K.NIL)))
        click(10, 4)
        r = K.Var()
        self.assertTrue(self.send(m, menu, 'read', r))
        self.assertEqual(K.resolve(r), A('abort'))
        self.assertTrue(self.send(m, menu, 'kill'))
        self.assertEqual(fr.rows, before)
        with self.assertRaises(K.Refusal) as e:
            self.send(m, menu, 'set_item_value', A('colour'), A('on'))
        self.assertIn('choice_refused', str(e.exception.detail))

    def test_win_m8_markers(self):
        # M8, markers (window.md §2.6; standard_io_window.esp "MARKERS",
        # marker.esp): selectors PRINTED-INTERFACE TM-125 p17, bodies OURS.
        # create_marker/2 gives an undrawn 16 x 16 box at (0, 0), listed by
        # get_marker_list/2; draw_marker/2 draws its outline (60 dots,
        # exclusive_or), a second draw_marker/2 changes nothing;
        # move_marker/4 to (100, 50): the old place is clean, the outline
        # is there; set_marker_type/3 `line`: the diagonal, 16 dots;
        # set_marker_size/4 30 x 10: the line from (100, 50) to (129, 59),
        # 30 dots; erase_marker/2: the frame is back as before the marker;
        # a second erase changes nothing; create_marker/7 (the CESP
        # substitute's form) `reverse` 8 x 8 at (200, 100): 64 dots; an
        # unknown type refuses loudly.
        # Injections, OBSERVED (2026-11-26; each from a backup copy,
        # restored by copy, cmp clean; Window, test_fep_bridge.py and
        # test_kl0.py run, all else OK):
        #   G5 draw_marker/2 draws a drawn marker again: this test FAILS,
        #      nothing else.
        #   G6 move_marker/4 does not take the marker off first: this test
        #      FAILS, nothing else.
        #   G7 execute_graphics_command/2 does not know the five-element
        #      draw_string (g_window's): test_win_m8_forms ERRORS, nothing
        #      else.
        #   G8 draw_line_in/7 checks a slanted line after uncover/3 (the
        #      code before the fix): test_win_m8_forms FAILS, nothing else.
        #   G9 draw_line/6 takes every argument as the op:
        #      test_win_m8_forms ERRORS, nothing else.
        #   P10 wake/1's free/2 ignores a permission changed to out or
        #      show: test_win_m7_permission_change FAILS, nothing else.
        #   P11 remove_window/2 keeps a killed window's waiters:
        #      test_win_m7_permission_change FAILS, nothing else.
        #   P12 create/3 ignores the permission(P) option:
        #      test_win_m7_permission_change FAILS, nothing else.
        #   P13 the coordinator's own process held back like a writer
        #      (manager/1 bypass removed): first run (merge 20efface)
        #      NOTHING failed, no run on the route making the coordinator
        #      write into a covered window whose permission is not out.
        #      Since test_win_m7_coordinator_writes (a has_been_selected/1
        #      demon writing into a covered `wait` window from the
        #      coordinator's process): that test ERRORS (would suspend),
        #      nothing else.
        import windev
        import winfb
        X0, Y0 = self.GRAPHICS_AT
        m, w = self.graphics_window()
        fr = windev.device(m).frame
        before = list(fr.rows)
        mk = K.Var()
        self.assertTrue(self.send(m, w, 'create_marker', mk))
        mk = K.resolve(mk)
        self.assertEqual(fr.rows, before)
        ms = K.Var()
        self.assertTrue(self.send(m, w, 'get_marker_list', ms))
        self.assertEqual(self._walk(K.resolve(ms)), [mk])

        def drawn(sel, *args):
            n0 = fr.count()
            self.assertTrue(self.send(m, w, sel, mk, *args), sel)
            return fr.count() - n0
        self.assertEqual(drawn('draw_marker'), 60)
        self.assertEqual(drawn('draw_marker'), 0)
        want = winfb.Frame()
        want.rows = list(before)
        want.command(winfb.FILL << 4 | 2, [X0, Y0, 16, 16, 0, 0])
        want.command(winfb.FILL << 4 | 2, [X0 + 1, Y0 + 1, 14, 14, 0, 0])
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(drawn('move_marker', 100, 50), 0)
        want.rows = list(before)
        want.command(winfb.FILL << 4 | 2, [X0 + 100, Y0 + 50, 16, 16, 0, 0])
        want.command(winfb.FILL << 4 | 2, [X0 + 101, Y0 + 51, 14, 14, 0, 0])
        self.assertEqual(fr.rows, want.rows)
        self.assertEqual(drawn('set_marker_type', K.Atom('line')), 16 - 60)
        self.assertEqual(drawn('set_marker_size', 30, 10), 30 - 16)
        self.assertEqual([m.get_slot(mk, k) for k in ('x', 'y', 'w', 'h')], [100, 50, 30, 10])
        self.assertEqual(drawn('erase_marker'), -30)
        self.assertEqual(drawn('erase_marker'), 0)
        self.assertEqual(fr.rows, before)
        m2 = K.Var()
        self.assertTrue(self.send(m, w, 'create_marker', 200, 100, 8, 8, K.Atom('reverse'), m2))
        mk = K.resolve(m2)
        self.assertEqual(drawn('draw_marker'), 64)
        ms = K.Var()
        self.assertTrue(self.send(m, w, 'get_marker_list', ms))
        self.assertEqual(len(self._walk(K.resolve(ms))), 2)
        with self.assertRaises(K.Refusal) as e:
            self.send(m, w, 'create_marker', 0, 0, 8, 8, K.Atom('circle'), K.Var())
        self.assertIn('graphics_refused', str(e.exception.detail))

    # -- window M10 (2026-11-26): Pmacs proper ------------------------------
    # The held programs run whole on the stand-ins, each started as a user
    # would start a program: an item added to the system menu (OURS, as
    # the M6/M7 runs add events), chosen after the Login PIMOS run.  The
    # harness classes are OURS: an as_program heir whose goal/1 calls the
    # held entry, and for cal_pmacs the four methods its run/4 asks of the
    # cal program object (cal's own, not loaded).  exshow's class slot
    # `font` is read from `font:kanji_28.font`, which is not held: the run
    # gives that name a directory entry for the held test_11 font (OURS
    # substitute, made in the run only; without it the class is refused,
    # test_win_m10_exshow).
    M10_HARNESS = {
        'exshow': ('exshow', """class m10_exshow has
nature as_program;
instance
:goal(P) :- :go(#exec_show_tmp, "boot", "me:boot.init");
end."""),
        'cal': ('cal_pmacs', """class m10_cal has
nature as_program;
attribute saved := 0;
:keep(Class, B) :- Class!saved := B;
instance
% cal's program object's slot that run/4 sets to the Pmacs window and back
attribute cur_window := 0;
:goal(P) :- :run(#cal_pmacs, "me:boot.init", "me:user.cal", P);
:get_file_menu(P, P);
:get_pmacs_window(P, W) :-
    :create(#cal_pmacs_window, [title("cal"), size(500, 250), position(100, 100)], W);
:load_file_to_buffer(P, File, B) :-
    :create(#editor_text_buffer, B, "cal", 0),
    :retrieve(#directory, F, File, _),
    :load_file(B, F);
:save_buffer(P, File, B) :- :keep(#m10_cal, B);
end."""),
        # papyrus's my_buffer_selecter (my_select.esp.1) with its two other
        # natures, papyrus classes not loaded, as empty classes (OURS)
        'select': ('my_select', """class my_proof_editor has
end.
class my_mode_changer has
end.
class m10_select has
nature as_program;
instance
:goal(P) :-
    :create(#pmacs_window, [editor(#my_buffer_selecter), title("papyrus"),
                            size(500, 250), position(100, 100)], W),
    :create(#editor_text_buffer, B1, "one", 0),
    :create(#editor_text_buffer, B2, "two", 0),
    :set_input_buffer(W, B1),
    :activate(W),
    :get_interpreter(W, I),
    :command_interpret(I);
end."""),
    }
    M10_CLICK = (200, 150)          # inside every M10 program's window
    C_X, C_S, C_Z = 24, 19, 26

    @staticmethod
    def m10_key(c):
        return K.Vec([K.Atom('key'), c])

    @classmethod
    def m10_keys(cls, text):
        return [cls.m10_key(c) for c in K.Str(text).codes()]

    @staticmethod
    def m10_entry(m, d, name):
        got = [K.deref(e.args[1]) for e in Window._walk(m.get_slot(d, 'entries'))
               if K.deref(e.args[0]).text == name]
        return got[0] if got else None

    @staticmethod
    def m10_node(m, path):
        d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        for name in path.strip('>').split('>'):
            d = Window.m10_entry(m, d, name)
        return d

    def m10_start(self, m, prog, font):
        # the substitute font entry, the added menu item, and the events
        # that choose it
        import fep_bridge as FB
        if font:
            fd = self.m10_node(m, '>sys>font')
            t11 = self.m10_entry(m, fd, 'test_11.font')
            m.set_slot(fd, 'entries', K.Cons(K.Vec([K.Str('kanji_28.font'), t11]),
                                             m.get_slot(fd, 'entries')))
        C = K.ClassRef('simpos##coordinator')
        item = K.Vec([FB.jstr('M10'), K.Atom('m10_' + prog)])
        m.set_slot(C, 'menu', K.Cons(K.Cons(item, K.NIL), m.get_slot(C, 'menu')))
        return [K.Atom('invoke_system_menu'), K.Vec([K.Atom('select'), FB.jstr('M10')])]

    def pmacs_run(self, prog, *batches, font=True):
        # later_run with the held source and the harness compiled in, the
        # program started at the first quiet moment after the login, then
        # each of BATCHES at the next one, the first after a left click in
        # the window (it selects it).  -> (machine, frame, the refusal
        # that ended the run)
        import fep_bridge as FB
        import held
        import windev
        member, harness = self.M10_HARNESS[prog]
        psi = FB.PsiSide()
        m = psi.m
        for src in (held.member_text(member), harness):
            ts, failed = espc.compile_text(src, 'simpos')
            self.assertEqual(failed, {})
            for t in ts:
                m.lib.add(t)
        psi.user = [FB.mouse('rr', *FB.MENU_AT), FB.mouse('l', *FB.LOGIN_ITEM_AT)]
        rest = [lambda mm: self.m10_start(mm, prog, font)] + [list(b) for b in batches]
        if len(rest) > 1:
            rest[1] = [FB.mouse('l', *self.M10_CLICK)] + rest[1]

        def exchange(out):
            if rest and not psi.shell:
                b = rest.pop(0)
                psi.shell, psi.getl = list(b(m) if callable(b) else b), True
            return []
        stop = psi.run(exchange)
        self.assertEqual((rest, psi.shell), ([], []))
        return m, windev.device(m).frame, stop

    def m10_window(self, m):
        # the run's Pmacs window (the coordinator's pmacs_window or heir)
        ws = [w for w in self._walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))
              if 'pmacs' in w.cid]
        return ws[0] if ws else None

    def m10_rows(self, m, fr):
        # the window's text rows read back from the frame, reverse video
        # read as plain text: -> (rows, the set of reversed (row, column))
        import windev, winfb
        w = self.m10_window(m)
        P = m.get_slot(w, 'pane')
        left, top, cols, rows = (m.get_slot(P, k) for k in ('left', 'top', 'cols', 'rows'))
        fr, cut = self.m10_unruled(fr, left, top, cols, rows)
        cw, ch = windev.cell_of(winfb.test_11())
        out, rev = [], set()
        for r, line in enumerate(windev.read_cells(fr, left, top, cols, rows)):
            if r in cut and '?' in line:
                cells = (windev.read_cells(fr, left + c * cw, top + r * ch, 1, 1)[0] or ' '
                         for c in range(cols))
                line = ''.join(self.m10_cut_cell(fr, left + c * cw, top + r * ch) if x == '?' else x
                               for c, x in enumerate(cells)).rstrip()
            s, c, i = '', 0, 0
            while i < len(line):
                if line[i] == '[' and i + 2 < len(line) and line[i + 2] == ']':
                    s, i = s + line[i + 1], i + 3
                    rev.add((r, c))
                elif line[i] == '#':
                    s, i = s + ' ', i + 1
                    rev.add((r, c))
                else:
                    s, i = s + line[i], i + 1
                c += 1
            out.append(s.rstrip())
        return out, rev

    @staticmethod
    def m10_unruled(fr, left, top, cols, rows):
        # the Pmacs mode line's two rules (2026-12-11, P1 of
        # docs/simpos/interface_evidence.md, pmacs_display.esp rules/2): a
        # full-width rule on the last dot row of the row above the mode
        # line and on its own last dot row.  -> a copy of the frame with
        # each such pair cleared, and the rows whose last dot row was
        # cleared (their descenders are read past, m10_rows)
        import types, windev, winfb
        cw, ch = windev.cell_of(winfb.test_11())
        w = cols * cw
        mask = ((1 << w) - 1) << (winfb.W - left - w)
        out, cut = list(fr.rows), set()
        shift = winfb.W - left - w
        cells = {((1 << cw) - 1) << (shift + c * cw) for c in range(cols)}

        def ruled(v):
            # the rule, or the rule with one cell inverted by the block
            # cursor (its dots there then 0) -> the cursor cell's bits
            gap = mask & ~v
            return 0 if gap == 0 else gap if gap in cells else None
        for r in range(1, rows):
            y0, y1 = top + r * ch - 1, top + r * ch + ch - 1
            g0, g1 = ruled(out[y0]), ruled(out[y1])
            if g0 is not None and g1 is not None:
                # cleared; under the cursor the dots it inverted are 1 again
                out[y0] = (out[y0] & ~mask) | g0
                out[y1] = (out[y1] & ~mask) | g1
                cut |= {r - 1, r}
        return types.SimpleNamespace(rows=out), cut

    @staticmethod
    def m10_cut_cell(fr, px, py):
        # the glyph of the cell at (PX, PY) whose last dot row was cleared
        # under a rule: the font's glyphs matched without their last row
        import windev, winfb
        import ptfdump as P
        font = winfb.test_11()
        cw, ch = windev.cell_of(font)
        full = (1 << cw) - 1
        v = 0
        for j in range(ch):
            v = (v << cw) | ((fr.rows[py + j] >> (winfb.W - px - cw)) & full)
        hits = {code for (a, b, g), code in windev.glyph_table(font).items()
                if (a, b) == (cw, ch) and g & ~full == v}
        return P.ch(hits.pop()) if len(hits) == 1 else '?'

    def m10_buffer_text(self, m, w=None):
        w = w or self.m10_window(m)
        I = m.get_slot(w, 'interpreter')
        return self.m10_text(m, m.get_slot(I, 'buffer'))

    def m10_text(self, m, B):
        import simpos_fs
        v = K.Var()
        self.assertTrue(self.send(m, B, 'contents', v))
        return simpos_fs.text_of(K.resolve(v).codes())

    def m10_versions(self, m):
        # boot.init's versions in >sys>user>pmpsi: {version: (full name, text)}
        import simpos_fs
        d = self.m10_node(m, '>sys>user>pmpsi')
        out = {}
        for e in self._walk(m.get_slot(d, 'entries')):
            if K.deref(e.args[0]).text == 'boot.init':
                f = K.deref(e.args[1])
                out[m.get_slot(f, 'version')] = (m.get_slot(f, 'full_name').text,
                                                 simpos_fs.text_of(m.get_slot(f, 'contents').codes()))
        return out

    # the mode line of exshow's window (pmacs_display.esp, OURS layout from
    # the screenshots): 99 x 45 text cells (46 until 2026-12-11, when the
    # echo area became two rows, P2), buffer 1 "boot", the file
    M10_MODE = 'PMACS(fundamental)[99,45] *-1* boot >sys>user>pmpsi>boot.init.%d --Top--'
    M10_PINS = {
        'pmacs': ('e97b20724a743011d4f833375f3f1e289a0a7929a386f70c5aadfdb5c2d1386b', 130238),
        'editor_menu': ('7ff1735f90724d70a4c6d6292e591abc09bec1de4aa8f6fb03a5fd5781dc6b3e', 134987),
        # the Pmacs reconstruction (2026-11-27): test_win_pmacs_live's sequence
        'pmacs_edit': ('aac6bb462d388efe495c0b574933dd342c6ea7c665a33dc3b9573d594f7223d6', 166891),
    }

    @classmethod
    def m10_shots(cls):
        # the event batches of the two pinned M10 screens (psi/winshot.py
        # `pmacs` and `editor_menu`): exshow's window after `Hi`, C-n, `x`,
        # C-x C-s; the EDITOR MENU opened after `Hi`
        import fep_bridge as FB
        k = cls.m10_key
        return dict(pmacs=(cls.m10_keys('Hi') + [k(14)] + cls.m10_keys('x') + [k(cls.C_X), k(cls.C_S)],),
                    editor_menu=(cls.m10_keys('Hi'), [FB.mouse('r', 300, 200)]),
                    pmacs_edit=cls.pm_live())

    def test_win_m10_exshow(self):
        # M10: the HELD disc/exshow.esp (IFS source) runs whole on the
        # Pmacs stand-ins.  Its exec_show_tmp go/3 makes a pmacs_window
        # ([title("boot"), size(1100,700), position(0,0)]), creates the
        # buffer "boot" in the pool (create/4), read_file/4s me:boot.init
        # into it, set_input_buffer/2, activate/1, set_font/2 (its class
        # slot's font), flash/1, then command_interpret/1:
        #   - the screen: the file's lines, the mode line (plain between
        #     two rules since 2026-12-11, P1; reversed over the whole row
        #     before), the echo line `Read: >sys>user>pmpsi>boot.init.1`;
        #   - `Hi`, C-n, `x`, C-x C-s: the text edited at the point (C-n
        #     keeps the column, or the line's end), the new version
        #     boot.init.2 written with it, version 1 kept, the echo line
        #     `Written! ...boot.init.2`, the mode line naming version 2;
        #     the frame pinned (psi/winshot.py `pmacs`);
        #   - `Hi`, then C-x C-z: the loop ends and exshow kill/1s the
        #     window: off the coordinator's list, the program ended,
        #     nothing written;
        #   - without the substitute font entry the class is refused at its
        #     slot's initial value (when set_font/2 first reads it).
        # Injections, OBSERVED: the table after test_win_m10_keys.
        import windev
        X, S, Z = self.C_X, self.C_S, self.C_Z
        k = self.m10_key
        m, fr, stop = self.pmacs_run('exshow')
        self.assertEqual(stop.cause, 'would suspend')
        w = self.m10_window(m)
        self.assertEqual((w.cid, m.get_slot(w, 'title').text), ('simpos##pmacs_window', 'boot'))
        v = self.m10_versions(m)
        self.assertEqual(sorted(v), [1])
        name1, t1 = v[1]
        self.assertEqual(name1, '>sys>user>pmpsi>boot.init.1')
        lines = t1.split('\n')
        self.assertEqual(lines[1], '[')
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual(len(rows), 48)
        self.assertEqual(rows[:len(lines)], [ln[:99] for ln in lines])
        self.assertEqual(rows[45], self.M10_MODE % 1)
        self.assertEqual({c for r, c in rev if r == 45}, set())     # plain, not reversed (P1)
        self.assertEqual(rows[46], 'Read: >sys>user>pmpsi>boot.init.1')
        m, fr, stop = self.pmacs_run('exshow', *self.m10_shots()['pmacs'])
        want = ['Hi' + lines[0], '[x'] + lines[2:]
        self.assertEqual(self.m10_versions(m), {1: (name1, t1),
                                                2: ('>sys>user>pmpsi>boot.init.2', '\n'.join(want))})
        self.assertEqual(self.m10_buffer_text(m), '\n'.join(want))
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual(rows[:len(want)], want)
        self.assertIn((1, 2), rev)          # the cursor, after the x
        self.assertEqual(rows[45], self.M10_MODE % 2)
        self.assertEqual(rows[46], 'Written! >sys>user>pmpsi>boot.init.2')
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.M10_PINS['pmacs'])
        m, fr, stop = self.pmacs_run('exshow', self.m10_keys('Hi'), [k(X), k(Z)])
        self.assertIsNone(self.m10_window(m))
        self.assertIn('has ended', stop.detail)
        self.assertEqual(sorted(self.m10_versions(m)), [1])
        m, fr, stop = self.pmacs_run('exshow', font=False)
        self.assertEqual((stop.cause, stop.detail), ('class not generated', 'simpos##exec_show_tmp class '
                                                     'slot font: its initialisation fails'))

    def test_win_m10_keys(self):
        # M10, the default bindings (standard_editor.esp, OURS, gap G6) on
        # exshow's buffer: `ab`, C-b, C-d, C-e, DEL, `Z`, C-n, C-a, C-k,
        # C-k, `Q`, C-p, `R`, C-f, `S` give the text an Emacs gives (line
        # 1, `[`, killed with its newline; C-n and C-p keep the column or
        # take the line's end), shown on the screen; the mode line still
        # names version 1 (nothing saved).  Then the help key (bound to
        # nothing) echoes `Undefined key`, the text unchanged, and so does
        # C-x q (q bound in no prefix table).
        # Injections, OBSERVED: see the table below this test.
        k = self.m10_key
        ks = self.m10_keys
        seq = (ks('ab') + [k(2), k(4), k(5), k(127)] + ks('Z') + [k(14), k(1), k(11), k(11)] + ks('Q')
               + [k(16)] + ks('R') + [k(6)] + ks('S'))
        m, fr, stop = self.pmacs_run('exshow', seq)
        lines = self.m10_versions(m)[1][1].split('\n')
        self.assertEqual(lines[1], '[')
        want = ['aR' + lines[0][0] + 'S' + lines[0][1:-1] + 'Z', 'Q' + lines[2]] + lines[3:]
        self.assertEqual(self.m10_buffer_text(m), '\n'.join(want))
        rows, _rev = self.m10_rows(m, fr)
        self.assertEqual(rows[:len(want)], [ln[:99] for ln in want])
        self.assertEqual(rows[45], self.M10_MODE % 1)
        self.assertEqual(rows[46], 'Read: >sys>user>pmpsi>boot.init.1')
        m, fr, stop = self.pmacs_run('exshow', seq + [k(0x88)])
        self.assertEqual(self.m10_rows(m, fr)[0][46], 'Undefined key')
        self.assertEqual(self.m10_buffer_text(m), '\n'.join(want))
        m, fr, stop = self.pmacs_run('exshow', [k(self.C_X)] + ks('q'))
        self.assertEqual(self.m10_rows(m, fr)[0][46], 'Undefined key')

    def test_win_m10_scroll(self):
        # M10, the display's scrolling and the mode line's place field
        # (pmacs_display.esp scrolled/2, drop_lines/3, place/3, all OURS):
        # 50 RETURNs at the start of exshow's buffer (62 lines, 45 text
        # rows since 2026-12-11, P2; 46 before) put the point on line 50,
        # so the first shown line is 6 (the point's line the last row) and
        # the place `--9%--` (6 * 100 / 62); C-n x 6: line 12, `--19%--`
        # (two digits); C-n x 20
        # (the last line): `--Bot--`; then C-p x 60: line 1 above the
        # screen, the first shown line 1, `--1%--`; C-p: `--Top--`.  The
        # screen's rows are the buffer's lines from the first shown one.
        # Implemented, NOT exercised by any test: status_window(off) (no
        # mode line), a point past the last column (no cursor).
        # Injections, OBSERVED: the table after test_win_m10_keys (Q1, Q2).
        k = self.m10_key
        R = [k(13)] * 50
        mode = self.M10_MODE.replace(' --Top--', ' --%s--') % (1, '%s')
        for seq, top, place in ((R, 6, '9%'), (R + [k(14)] * 6, 12, '19%'),
                                (R + [k(14)] * 20, 17, 'Bot'),
                                (R + [k(14)] * 20 + [k(16)] * 60, 1, '1%'),
                                (R + [k(14)] * 20 + [k(16)] * 61, 0, 'Top')):
            m, fr, stop = self.pmacs_run('exshow', seq)
            lines = self.m10_buffer_text(m).split('\n')
            self.assertEqual(len(lines), 62)
            D = m.get_slot(self.m10_window(m), 'display')
            self.assertEqual(K.deref(m.get_slot(D, 'top')), top)
            rows, _rev = self.m10_rows(m, fr)
            shown = [ln[:99].rstrip() for ln in lines[top:top + 45]]
            self.assertEqual(rows[:45], shown + [''] * (45 - len(shown)))
            self.assertEqual(rows[45], mode % place)

    # Window M10 injections, OBSERVED (2026-11-26; each in a private copy
    # of psi/, the worktree untouched; test_espc.py, test_fep_bridge.py and
    # test_kl0.py run; all else OK):
    #   K1 C-d bound to backward_character: first run NOTHING failed (the
    #      keys test's sequence then killed the line, hiding the deleted
    #      character); the sequence was changed (C-d before C-e), then M10
    #      keys FAIL/ERROR, nothing else.
    #   S1 a save overwrites the latest version (kl0 new_version keeps the number; the plan's injection): M10 exshow, M10 menu (ERROR) FAIL/ERROR, nothing else.
    #   D1 the mode line drawn plain, not reversed: M10 exshow, M10 menu (its pinned frame) FAIL/ERROR, nothing else.
    #      (Superseded 2026-12-11: the plain mode line is now the drawing, P1;
    #      its injection is I6 of docs/simpos/interface_evidence.md, the
    #      mode line reversed again.)
    #   D2 a text row once drawn is never drawn again: M10 exshow, keys, menu, cal FAIL/ERROR, nothing else.
    #   M1 an EDITOR MENU item's value not given to the window: M10 menu; test_fep_census (menu_chosen/2 row success) FAIL/ERROR, nothing else.
    #   R1 the right button not routed to the window: M10 menu (ERROR) FAIL/ERROR, nothing else.
    #   V1 set_input_buffer/2 does not tell the interpreter: M10 exshow, menu; keys, cal, select (ERROR); test_fep_census FAIL/ERROR, nothing else.
    #   C1 the editor class from the option only (a subclass's slot ignored): M10 cal FAIL/ERROR, nothing else.
    #   P1 select_buffer/2's primary does nothing: M10 select; test_fep_census FAIL/ERROR, nothing else.
    #   X1 the window's datum as the term {data, X} again (the bug found): M4 console, M6 selection, M7 console move; test_fep_bridge.py Console FAIL/ERROR, nothing else.
    #   Q1 scrolled/2 never moves the first shown line: M10 scroll FAIL, nothing else.
    #   Q2 place/3's --Bot-- clause removed: M10 scroll FAIL, nothing else.

    # the EDITOR MENU's items (standard_editor.esp show_menu/1: verbatim
    # from IPSJ 36239 p5), opened by the right button at (300, 200)
    M10_MENU = ['ABORT', 'List Buffers', 'Save All Files', 'Set Font', 'Set Echo Font',
                'Set Window Size', 'From Whiteboard', 'To Whiteboard']

    @staticmethod
    def m10_item(i):
        # a left click on item I of the EDITOR MENU opened at (300, 200)
        # (its items from y 221, 16 dots each: menu_pane.esp's layout)
        import fep_bridge as FB
        return FB.mouse('l', 320, 221 + 16 * i + 8)

    def test_win_m10_menu(self):
        # M10, the EDITOR MENU (IPSJ 36239 p5, SCREENSHOT; window.md §2.11):
        # with exshow's window up and `Hi` typed, the right button on it
        # (the coordinator gives the window right_click/3; its input gets
        # mouse#r, bound to show_menu by standard_editor's table) opens a
        # pop-up titled EDITOR MENU at the mouse with the eight items, one
        # column (OURS); the frame pinned (psi/winshot.py `editor_menu`).
        #   - List Buffers: the menu closes, the echo line `Buffers: boot`;
        #   - Save All Files: the modified buffer written, version 2, echo
        #     `Written! ...boot.init.2`;
        #   - ABORT: the menu closes, nothing else (the frame as before the
        #     right button);
        #   - Set Font: the menu closes and the echo line prompts `Font:`,
        #     waiting for the font's name (set_font_by_menu/1, pmacs.md §9.2
        #     row E, 2026-12-11; before it the item was refused, not stood in);
        #   - a left click away from the menu closes it, no item chosen.
        # Injections, OBSERVED: the table after test_win_m10_keys.
        import fep_bridge as FB
        import windev
        C = K.ClassRef('simpos##coordinator')
        hi = self.m10_keys('Hi')
        right = [FB.mouse('r', 300, 200)]
        m, before, _ = self.pmacs_run('exshow', hi)
        before = list(before.rows)
        m, fr, stop = self.pmacs_run('exshow', *self.m10_shots()['editor_menu'])
        self.assertEqual(stop.cause, 'would suspend')
        M = m.get_slot(C, 'menu_pane')
        x, y, wd, it = (K.resolve(m.get_slot(M, k)) for k in ('x', 'y', 'w', 'items_top'))
        self.assertEqual((x, y, it), (300, 200, 221))
        self.assertEqual(windev.read_cells(fr, x + 3, y + 3, 11, 1), ['EDITOR MENU'])   # left-aligned (F1)
        for i, label in enumerate(self.M10_MENU):
            # each label centred (menu_pane.esp), so read at every offset
            self.assertTrue(any(label in windev.read_cells(fr, x + 2 + d, it + 16 * i + 1, (wd - 4) // 11, 1)[0]
                                for d in range(11)), label)
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.M10_PINS['editor_menu'])
        m, fr, stop = self.pmacs_run('exshow', hi, right, [self.m10_item(1)])
        self.assertEqual(K.deref(m.get_slot(C, 'menu_pane')), 0)
        self.assertEqual(self.m10_rows(m, fr)[0][46], 'Buffers: boot')
        m, fr, stop = self.pmacs_run('exshow', hi, right, [self.m10_item(2)])
        self.assertEqual(self.m10_rows(m, fr)[0][46], 'Written! >sys>user>pmpsi>boot.init.2')
        self.assertEqual(self.m10_versions(m)[2][1].split('\n')[0][:4], 'Hi% ')
        m, fr, stop = self.pmacs_run('exshow', hi, right, [self.m10_item(0)])
        self.assertEqual(K.deref(m.get_slot(C, 'menu_pane')), 0)
        self.assertEqual(fr.rows, before)
        m, fr, stop = self.pmacs_run('exshow', hi, right, [FB.mouse('l', 800, 100)])
        self.assertEqual(K.deref(m.get_slot(C, 'menu_pane')), 0)
        self.assertEqual(fr.rows, before)
        m, fr, stop = self.pmacs_run('exshow', hi, right, [self.m10_item(3)])
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual(K.deref(m.get_slot(C, 'menu_pane')), 0)
        self.assertEqual(self.m10_rows(m, fr)[0][46], 'Font:')

    def test_win_m10_cal(self):
        # M10, cal's Pmacs (HELD cal2.12/cal_pmacs.esp, IFS source): its
        # cal_pmacs_window (a pmacs_window whose `editor` slot is
        # #cal_pmacs_editor) gets a cal_pmacs_editor, so the held editor
        # class's own binding `:command(Editor,pf#11,cal_menu)` comes
        # before the stand-in defaults.  The held cal_pmacs run/4 runs
        # whole (its cal program object OURS, M10_HARNESS):
        # load_file_to_buffer, get_pmacs_window (title, size(500,250),
        # position(100,100): 44 x 14 text cells), set_input_buffer/2,
        # goto_beginning/1, set_input_position/1, activate/1,
        # command_interpret/1:
        #   - `ab` typed: the buffer's text, the default keys still bound;
        #   - pf#11: the held cal_menu/1 runs, and is refused at the class
        #     it creates, cal_op_menu (cal's, not loaded);
        #   - C-x C-z: the loop ends, run/4 deactivate/1s the window (off
        #     the screen), takes current_buffer/2 and save_buffer/3s it: the
        #     buffer kept by the harness has the edited text; the program
        #     ends.
        # Injections, OBSERVED: the table after test_win_m10_keys.
        k = self.m10_key
        m, fr, stop = self.pmacs_run('cal', self.m10_keys('ab'))
        w = self.m10_window(m)
        self.assertEqual((w.cid, K.deref(m.get_slot(w, 'editor')).cid),
                         ('simpos##cal_pmacs_window', 'simpos##cal_pmacs_editor'))
        self.assertEqual([m.get_slot(w, s) for s in ('x', 'y', 'columns', 'rows')], [100, 100, 44, 16])
        t1 = self.m10_versions(m)[1][1]
        self.assertEqual(self.m10_buffer_text(m), 'ab' + t1)
        rows, _rev = self.m10_rows(m, fr)
        self.assertEqual(rows[0], ('ab' + t1)[:44])
        self.assertEqual(rows[13][:36], 'PMACS(fundamental)[44,13] *-1* cal >')   # 13 text rows (P2)
        m, fr, stop = self.pmacs_run('cal', self.m10_keys('ab') + [k(0x80 + 11)])
        self.assertEqual(stop.detail, 'send simpos##cal_op_menu:create/2 (class class not loaded)')
        m, fr, stop = self.pmacs_run('cal', self.m10_keys('ab') + [k(self.C_X), k(self.C_Z)])
        self.assertIsNone(self.m10_window(m))
        self.assertIn('has ended', stop.detail)
        B = K.deref(m.get_slot(K.ClassRef('simpos##m10_cal'), 'saved'))
        self.assertEqual(self.m10_text(m, B), 'ab' + t1)

    def test_win_m10_select(self):
        # M10, papyrus's my_buffer_selecter (HELD demo/EDITOR/
        # my_select.esp.1, IFS source): a pmacs_standard_editor heir with
        # after-demons on select_buffer/1, select_buffer/2 and
        # list_buffers/1 (no primaries: SIMPOS's are combined with them,
        # window.md §2.12).  A pmacs_window made with
        # editor(#my_buffer_selecter), visiting buffer "one" of the pool
        # [two, one]: C-x b (select_buffer/1, the stand-in's next pooled
        # buffer) runs the stand-in primaries, the window now visits
        # "two", then the held after-demon of select_buffer/2, which is
        # refused at its first send, show_mode_menu/2 (papyrus's
        # my_mode_changer, not loaded: an empty class here).
        # Injections, OBSERVED: the table after test_win_m10_keys (P1).
        k = self.m10_key
        m, fr, stop = self.pmacs_run('select', [k(self.C_X)] + self.m10_keys('b') + [k(13)])
        w = self.m10_window(m)
        E = K.deref(m.get_slot(w, 'editor'))
        self.assertEqual(E.cid, 'simpos##my_buffer_selecter')
        I = m.get_slot(w, 'interpreter')
        self.assertEqual(m.get_slot(m.get_slot(I, 'buffer'), 'name').text, 'two')
        self.assertIn('my_buffer_selecter:show_mode_menu/2', stop.detail)

    def test_win_m10_dedit_compiles(self):
        # M10: cal's dedit.esp (HELD cal-esp deb2.12, the editor whose
        # control_c/control_x tables window.md §5.2 cites) compiles with the
        # key macros, one class, whole since `->` compiles (2026-11-26; its
        # exit/1, an if-then-else, was refused before); it is not run (its
        # editor class needs cal's other classes).
        import held
        ts, failed = espc.compile_text(held.member_text('dedit'), 'simpos')
        self.assertEqual(failed, {})
        self.assertEqual([t.refusals for t in ts], [[]])

    # -- the Pmacs reconstruction (2026-11-27) --------------------------------
    # docs/simpos/subsystems/pmacs.md: the selectors held code sends to a
    # Pmacs editor, reconstructed from the held manuals (ESP manual
    # overview PDF p25; PIMOS manual man15 PDF p72-76, p91; the KWIC
    # manual, an ICOT IFS application's) and the held call sites, the
    # gaps filled by Emacs analogy (INFERENCE) and labelled.  The held
    # papyrus editors (demo/EDITOR/my_syntax.esp.1, my_delete.esp.1,
    # my_point.esp.1, IFS source) run on the stand-ins through the M10
    # harness, their papyrus collaborators (not loaded) as OURS stubs in
    # the harness text, named here; cal_pmacs (test_win_m10_cal) sends no
    # selector this work added, so it is not driven again.
    PM_TEXT = ['a :- b.', 'c :- d.', 'e.', '']      # the proof text the harnesses insert
    M10_HARNESS = dict(M10_HARNESS, **{
        # my_syntax_checker (HELD) on an editor that is also a
        # pmacs_standard_editor; OURS: the checker papyrus's
        # syntax_checker would be, answering error(N) for the N in the
        # harness class's slot, and pf#1 .. pf#4 bindings that set N and
        # run the check
        'syntax': ('my_syntax', """class syntax_checker has
:check(Class, _, error(N)) :- N = #m10_syntax!num;
end.
class m10_syntax_editor has
nature my_syntax_checker, pmacs_standard_editor;
instance
:command(Editor, pf#1, check1);
:command(Editor, pf#2, check2);
:command(Editor, pf#3, check3);
:command(Editor, pf#4, check4);
:check1(Editor) :- :set_num(#m10_syntax, 1), :syntax_check_goal(Editor, []);
:check2(Editor) :- :set_num(#m10_syntax, 2), :syntax_check_goal(Editor, []);
:check3(Editor) :- :set_num(#m10_syntax, 3), :syntax_check_goal(Editor, []);
:check4(Editor) :- :set_num(#m10_syntax, 4), :syntax_check_goal(Editor, []);
end.
class m10_syntax has
nature as_program;
attribute num := 2;
:set_num(Class, N) :- Class!num := N;
instance
:goal(P) :-
    :create(#pmacs_window, [editor(#m10_syntax_editor), title("papyrus"),
                            size(500, 250), position(100, 100)], W),
    :create(#editor_text_buffer, B, "proof", 0),
    :insert_string(B, "a :- b."), :insert_code(B, key#lf),
    :insert_string(B, "c :- d."), :insert_code(B, key#lf),
    :insert_string(B, "e."), :insert_code(B, key#lf),
    :set_input_buffer(W, B), :activate(W),
    :get_interpreter(W, I), :command_interpret(I);
end."""),
        # my_proof_deleter (HELD, bound to C-c d) on a stub proof: OURS
        # stubs for papyrus's my_papyrus_press (empty), proof buffer,
        # goal and since block (the second line, `c :- d.`, chosen and
        # reversed), goal_operation and the main window's
        # ok_delete_since_block/1
        'delete': ('my_delete', """class my_papyrus_press has
end.
class goal_operation has
:remove_region_macro_since(Class, _, _);
end.
class m10_proof_buffer has
nature editor_text_buffer;
instance
attribute goal := 0;
:is_structure_mode(B);
:current_goal(B, G) :- G = B!goal;
:reset_read_only_mode(B);
:set_read_only_mode(B);
:reset_down_data(B);
end.
class m10_goal has
instance
attribute since := 0;
:is_reverse(G);
:get_since_block(G, S) :- S = G!since;
end.
class m10_since has
instance
attribute buffer := 0, nil := 0;
:nil(S) :- S!nil == 1;
:is_press(S) :- fail;
:position(S, 8, 15);
:size(S, 7);
:delete_text(S) :- :delete(S!buffer, 8, 15);
:set_nil(S) :- S!nil := 1;
end.
class m10_pmacs_proof_window has
nature pmacs_window;
instance
:ok_delete_since_block(W);
end.
class m10_delete has
nature as_program;
instance
:goal(P) :-
    :create(#m10_pmacs_proof_window, [editor(#my_proof_deleter), title("papyrus"),
                                size(500, 250), position(100, 100)], W),
    :create(#m10_proof_buffer, B, "proof", 0),
    :insert_string(B, "a :- b."), :insert_code(B, key#lf),
    :insert_string(B, "c :- d."), :insert_code(B, key#lf),
    :new(#m10_since, S), S!buffer := B,
    :new(#m10_goal, G), G!since := S, B!goal := G,
    :set_input_buffer(W, B), :activate(W),
    :get_interpreter(W, I), :command_interpret(I);
end."""),
        # my_goal_pointer (HELD, mouse#l bound to goal_with_mouse) with
        # OURS stubs: papyrus's my_proof_editor and my_assumption_menu
        # (empty) and a proof buffer not in structure mode, so the held
        # goal_with_mouse/1 fails after cursor_with_mouse/1 (a beep)
        'point': ('my_point', """class my_proof_editor has
end.
class my_assumption_menu has
end.
class m10_text_buffer has
nature editor_text_buffer;
instance
:is_structure_mode(B) :- fail;
end.
class m10_point has
nature as_program;
instance
:goal(P) :-
    :create(#pmacs_window, [editor(#my_goal_pointer), title("papyrus"),
                            size(500, 250), position(100, 100)], W),
    :create(#m10_text_buffer, B, "proof", 0),
    :insert_string(B, "a :- b."), :insert_code(B, key#lf),
    :insert_string(B, "c :- d."), :insert_code(B, key#lf),
    :insert_string(B, "e."), :insert_code(B, key#lf),
    :set_input_buffer(W, B), :activate(W),
    :get_interpreter(W, I), :command_interpret(I);
end."""),
    })

    def pm_state(self, m):
        # (the text, the point, the mark) of the buffer the run's window visits
        w = self.m10_window(m)
        B = m.get_slot(m.get_slot(w, 'interpreter'), 'buffer')
        mark = K.deref(m.get_slot(B, 'mark'))
        return (self.m10_text(m, B), K.deref(m.get_slot(B, 'point')),
                mark.name if isinstance(mark, K.Atom) else mark)

    def pm_echo(self, m, fr):
        # the echo area's first row (P2: two rows under the mode line)
        rows, _rev = self.m10_rows(m, fr)
        return rows[-2]

    def test_win_pmacs_syntax(self):
        # pmacs.md §4.2, §4.4: papyrus's HELD my_syntax_checker moves to
        # term N of the buffer (goto_beginning/1, mark/1, then N times
        # exchange_point/1, backward_character/1 twice, next_term/1),
        # shows `illegal syntax` (exception/2) and fails.  On the text
        # `a :- b.` / `c :- d.` / `e.` the reconstruction (next_term/1
        # makes the next term the region, point at its start, mark at its
        # end: INFERENCE) leaves, for N = 1, 2, 3, the point at the start
        # of term N and the mark at the start of term N + 1 (the end for
        # term 3); for N = 4 next_term/1 finds no term, move_to_term
        # fails, and the held syntax_check_result/2's second clause
        # succeeds: no message; the point is left where the fourth pass's
        # exchange_point/1 and backward_character/1 put it (17, after
        # `e`), the mark at term 3's start (16).
        # Injections, OBSERVED 2026-11-27 (each in a private copy of psi/,
        # the 11 Pmacs and M10 Window tests run; table in pmacs.md §6):
        # next_term/1's mark at the term's start: this test n=1..4 only;
        # exchange_point/1 keeping the mark: this test n=4 only;
        # term_region/3 scanning from inside a comment: this test n=1..3
        # only.  The other eight injections leave this test passing.
        k = self.m10_key
        for n, point, mark, echo in ((1, 0, 8, 'illegal syntax'), (2, 8, 16, 'illegal syntax'),
                                     (3, 16, 19, 'illegal syntax'), (4, 17, 16, 'Mark set')):
            with self.subTest(n=n):
                m, fr, stop = self.pmacs_run('syntax', [k(0x80 + n)])
                self.assertEqual(stop.cause, 'would suspend')
                self.assertEqual(self.pm_state(m), ('\n'.join(self.PM_TEXT), point, mark))
                self.assertEqual(self.pm_echo(m, fr), echo)

    def test_win_pmacs_delete(self):
        # pmacs.md §4.3: papyrus's HELD my_proof_deleter, C-c d (its own
        # binding): the chosen since block's text (`c :- d.`, read by
        # see_position/4) is pushed to the yank buffer (push_to_yank/3,
        # forward) and the block deleted by the stubs; then C-p and C-y
        # (the stand-in's yank/1) insert it at the start of line 1: the
        # text deleted from one place is yanked at another, the mark
        # before it, the point after it.
        k = self.m10_key
        m, fr, stop = self.pmacs_run('delete', [k(3)] + self.m10_keys('d'))
        self.assertEqual(stop.cause, 'would suspend')
        self.assertEqual(self.pm_state(m), ('a :- b.\n\n', 8, 'none'))
        Y = m.get_slot(K.ClassRef('simpos##standard_editor'), 'yanks')
        self.assertEqual([K.deref(y).text for y in self._walk(Y)], ['c :- d.'])
        m, fr, stop = self.pmacs_run('delete', [k(3)] + self.m10_keys('d') + [k(16), k(25)])
        self.assertEqual(self.pm_state(m), ('c :- d.a :- b.\n\n', 7, 0))

    def test_win_pmacs_point(self):
        # pmacs.md §4.6: papyrus's HELD my_goal_pointer binds mouse#l to
        # goal_with_mouse/1, whose first send is cursor_with_mouse/1.  A
        # second left click on the selected window (the first selects it)
        # gives the window mouse#l; the point goes to the cell clicked
        # (line 1, column 3 here: position 11), then the held method fails
        # at the stub buffer's is_structure_mode/1 (a beep) and the point
        # stays.  A click below the last line puts the point on the last
        # line (column 3, past its end: its end, 19).
        # Injection OBSERVED 2026-11-27 (pmacs.md §6): mouse_cell/3
        # ignoring the pane's top fails row=0 and row=1 of this test only.
        import fep_bridge as FB
        m, fr, stop = self.pmacs_run('point', [])
        P = m.get_slot(self.m10_window(m), 'pane')
        left, top, cw, ch = (K.deref(m.get_slot(P, s)) for s in ('left', 'top', 'cw', 'ch'))
        self.assertEqual(self.pm_state(m)[1], 19)
        for row, col, point in ((1, 3, 11), (0, 5, 5), (9, 3, 19)):
            with self.subTest(row=row):
                m, fr, stop = self.pmacs_run('point', [FB.mouse('l', left + col * cw + 1, top + row * ch + 1)])
                self.assertEqual(stop.cause, 'would suspend')
                self.assertEqual(self.pm_state(m)[1], point)

    PM_LIVE = None

    @classmethod
    def pm_live(cls):
        # the batch of psi/live_sessions/pmacs_edit.script (the pin
        # M10_PINS['pmacs_edit']): on exshow's window, C-x C-f
        # `me:usercom.init` RETURN (found), `Hi` (inserted at the start),
        # C-@ (the mark; Ctrl-2 or Ctrl-Space live, tools/simpos_live.py),
        # C-e, C-w (the first line's own text killed), C-n, C-e, C-y
        # (yanked at the second line's end), C-x C-w `me:new.esp` RETURN
        # (written), C-x 2 (two views)
        k = cls.m10_key
        ks = cls.m10_keys
        return ([k(cls.C_X), k(6)] + ks('me:usercom.init') + [k(13)]
                + ks('Hi') + [k(0), k(5), k(23), k(14), k(5), k(25)]
                + [k(cls.C_X), k(23)] + ks('me:new.esp') + [k(13)]
                + [k(cls.C_X)] + ks('2'),)

    def test_win_pmacs_live(self):
        # pmacs.md §4.2-4.8 on the HELD exshow's window with the default
        # bindings (standard_editor.esp):
        #   - mark, kill, yank: `Hi` typed at the start, C-@ (mark/1,
        #     `Mark set`), C-a, C-w (kill_region/1: `Hi` gone, the newest
        #     in the yank buffer), C-e, C-y: `Hi` at the first line's end;
        #   - find_file: C-x C-f, the prompt `Find File:` in the echo line
        #     with the path as typed, RETURN: buffer `usercom` (the file's
        #     identifier) made in the pool and visited, the file's text,
        #     `Read: >sys>user>pmpsi>usercom.init.1`; C-x C-f again on
        #     me:boot.init selects the buffer `boot` already visiting it;
        #   - write_file: C-x C-w `me:new.esp`: a new file new.esp.1 in
        #     >sys>user>pmpsi with the buffer's text, the buffer now that
        #     file's, `Written! >sys>user>pmpsi>new.esp.1`; the mode line
        #     names it; C-x C-w on me:usercom.init writes version 2;
        #   - two views (C-x 2): the 45 text rows (46 before P2, 2026-12-11)
        #     split 22 + mode line + 22, both mode lines plain between rules
        #     (P1), the same buffer in both; C-x o
        #     moves the cursor to the lower view; C-x 1 one view again;
        #   - the frame after pm_live's sequence (find, insert, mark,
        #     kill, yank, write, C-x 2) pinned (M10_PINS['pmacs_edit'],
        #     psi/live_sessions/pmacs_edit.script): `Hi` typed, the first
        #     line's own text killed and yanked at the second line's end,
        #     in new.esp.1.
        # Injections, OBSERVED 2026-11-27 (each in a private copy of psi/,
        # the 11 Pmacs and M10 Window tests run; table in pmacs.md §6):
        # push_to_yank/3 pushing nothing and yank/1 setting no mark: this
        # test and test_win_pmacs_delete; find_file/2 naming the buffer by
        # the whole pathname, write_file/4 without saved/2, the upper view
        # T/2 rows: this test only.  None fails an M10 test.
        import windev
        k = self.m10_key
        ks = self.m10_keys
        X = self.C_X
        lines = None
        m, fr, stop = self.pmacs_run('exshow', ks('Hi') + [k(0)])
        self.assertEqual(self.pm_echo(m, fr), 'Mark set')
        m, fr, stop = self.pmacs_run('exshow', ks('Hi') + [k(0), k(1), k(23), k(5), k(25)])
        text, point, mark = self.pm_state(m)
        lines = self.m10_versions(m)[1][1].split('\n')
        self.assertEqual(text.split('\n'), [lines[0] + 'Hi'] + lines[1:])
        self.assertEqual((point, mark), (len(lines[0]) + 2, len(lines[0])))
        # the prompt, typed and shown, not yet ended
        m, fr, stop = self.pmacs_run('exshow', [k(X), k(6)] + ks('me:use'))
        self.assertEqual(self.pm_echo(m, fr), 'Find File:me:use')
        m, fr, stop = self.pmacs_run('exshow', [k(X), k(6)] + ks('me:usercom.init') + [k(13)])
        w = self.m10_window(m)
        B = m.get_slot(m.get_slot(w, 'interpreter'), 'buffer')
        self.assertEqual(m.get_slot(B, 'name').text, 'usercom')
        self.assertEqual(self.pm_echo(m, fr), 'Read: >sys>user>pmpsi>usercom.init.1')
        F = self.m10_entry(m, self.m10_node(m, '>sys>user>pmpsi'), 'usercom.init')
        import simpos_fs
        self.assertEqual(self.m10_text(m, B), simpos_fs.text_of(m.get_slot(F, 'contents').codes()))
        m, fr, stop = self.pmacs_run('exshow', [k(X), k(6)] + ks('me:boot.init') + [k(13)])
        B = m.get_slot(m.get_slot(self.m10_window(m), 'interpreter'), 'buffer')
        self.assertEqual(m.get_slot(B, 'name').text, 'boot')
        self.assertEqual(len(self._walk(m.get_slot(K.ClassRef('simpos##editor_text_buffer'), 'pool'))), 1)
        m, fr, stop = self.pmacs_run('exshow', *self.pm_live())
        self.assertEqual(stop.cause, 'would suspend')
        rows, rev = self.m10_rows(m, fr)
        self.assertEqual(rows[-2], 'Written! >sys>user>pmpsi>new.esp.1')
        new = self.m10_entry(m, self.m10_node(m, '>sys>user>pmpsi'), 'new.esp')
        self.assertEqual((m.get_slot(new, 'version'), m.get_slot(new, 'full_name').text),
                         (1, '>sys>user>pmpsi>new.esp.1'))
        B = m.get_slot(m.get_slot(self.m10_window(m), 'interpreter'), 'buffer')
        self.assertEqual(simpos_fs.text_of(m.get_slot(new, 'contents').codes()), self.m10_text(m, B))
        first = simpos_fs.text_of(m.get_slot(F, 'contents').codes()).split('\n')
        self.assertEqual(self.m10_text(m, B).split('\n')[:2], ['Hi', first[1] + first[0]])
        self.assertEqual(rows[22][:28], 'PMACS(fundamental)[99,22] *-')
        self.assertTrue(rows[45].startswith('PMACS(fundamental)[99,22] *-2* usercom >sys>user>pmpsi>new.esp.1'))
        self.assertEqual({c for r, c in rev if r == 22}, set())     # plain (P1)
        self.assertEqual(rows[:22], rows[23:45])
        self.assertEqual((windev.pbm_sha256(fr), fr.count()), self.M10_PINS['pmacs_edit'])
        # D2 (interface_evidence.md §5): the box names the selected window
        # by its label; a retitle of the selected window (set_title/2 ->
        # coordinator retitled/2) names it again, box and label strip alike
        w = self.m10_window(m)
        P = m.get_slot(w, 'pane')
        self.assertEqual(self.band(fr)[2], ['boot ###############'])     # a 6-cell box, then the black band
        self.assertTrue(self.send(m, w, 'set_title', K.Str('notes')))
        self.assertEqual(windev.read_cells(fr, m.get_slot(P, 'left'), m.get_slot(P, 'y') + 3, 10, 1), ['notes'])
        self.assertEqual(self.band(fr)[2], ['notes ##############'])
        # a retitle of a window not selected leaves the box (both callers)
        for cls in ('pmacs_window', 'standard_io_window'):
            (r,) = K.call_class_method(m, 'simpos##' + cls, 'create', [K.NIL, K.Var()])
            self.assertTrue(self.send(m, r[1], 'set_title', K.Str('other')))
            self.assertEqual(self.band(fr)[2], ['notes ##############'], cls)
        m, fr, stop = self.pmacs_run('exshow', self.pm_live()[0] + [k(X)] + ks('o'))
        w = self.m10_window(m)
        self.assertEqual(K.deref(m.get_slot(w, 'active')).name, 'lower')
        self.assertEqual(K.deref(m.get_slot(m.get_slot(w, 'pane'), 'row')), 24)    # the point on line 1, the lower view from row 23
        m, fr, stop = self.pmacs_run('exshow', self.pm_live()[0] + [k(X)] + ks('1'))
        rows, _rev = self.m10_rows(m, fr)
        self.assertTrue(rows[45].startswith('PMACS(fundamental)[99,45] *-2* usercom'))
        m, fr, stop = self.pmacs_run('exshow', [k(X), k(6)] + ks('me:usercom.init') + [k(13)]
                                     + ks('Z') + [k(X), k(23)] + ks('me:usercom.init') + [k(13)])
        self.assertEqual(self.pm_echo(m, fr), 'Written! >sys>user>pmpsi>usercom.init.2')

    def test_win_pmacs_page_and_input(self):
        # pmacs.md §4.6, §4.9: C-v and ESC v (RECONSTRUCTED-FROM-MANUAL,
        # the KWIC manual: ctrl-V a page on, meta-V a page back) on
        # exshow's buffer made 62 lines by 50 RETURNs at its start (the
        # point on line 50, the first shown line 5, as test_win_m10_scroll):
        # C-v, the first shown line 5 + 46 = 51 and the point at its
        # start; C-v again: 51 + 46 is past the end, the send fails (a
        # beep), nothing moves; ESC v: back a page to line 5, the point at
        # the start of the page's last line, 50.  Then clear_input/1
        # (HELD selector, kappa2): inputs put in the window's interpreter
        # and not yet read are gone after it.
        # Injections OBSERVED 2026-11-27 (pmacs.md §6): view_previous_screen
        # going back one line fails the ESC v subtest only; the
        # interpreter's clear_input/1 dropping nothing fails this test only.
        k = self.m10_key
        R = [k(13)] * 50

        def state(m):
            w = self.m10_window(m)
            B = m.get_slot(m.get_slot(w, 'interpreter'), 'buffer')
            return (w, self.m10_text(m, B).split('\n'), K.deref(m.get_slot(m.get_slot(w, 'display'), 'top')),
                    K.deref(m.get_slot(B, 'point')))

        def start(lines, n):
            return len('\n'.join(lines[:n])) + 1

        # (2026-12-11, P2: 45 text rows, the first shown line 6, a page
        # 45: C-v to 51, ESC v back to 6, the point on line 50)
        for seq, top, line in ((R + [k(22)], 51, 51), (R + [k(22), k(22)], 51, 51),
                               (R + [k(22), k(27)] + self.m10_keys('v'), 6, 50)):
            with self.subTest(top=top, line=line, n=len(seq)):
                m, fr, stop = self.pmacs_run('exshow', seq)
                w, lines, t, point = state(m)
                self.assertEqual(len(lines), 62)
                self.assertEqual((t, point), (top, start(lines, line)))
        I = m.get_slot(w, 'interpreter')
        E = K.deref(m.get_slot(w, 'editor'))
        for x in (65, 66):
            self.assertTrue(self.send(m, I, 'input', x))
        S = m.get_slot(I, 'input')
        self.assertTrue(self.send(m, S, 'try_to_see', K.Var()))
        self.assertTrue(self.send(m, E, 'clear_input'))
        self.assertFalse(self.send(m, S, 'try_to_see', K.Var()))


class WriteMode(unittest.TestCase):
    """A structure built in write mode keeps its cells after a backtrack
    past it (kl0.py WRITE, MENDELS's register-yes drive, 2026-12-01):
    put_vector (`C!s := {a,b,_}`) and a get_ on an unbound variable
    (`X = {d,[e,_],_}`) write the new cells, no trailed binding, so the
    structure a slot kept is still {a,b,_} after the clause fails (before,
    {_,_,_}: tsl_input.esp add_empty/1's item, then write_mdl/3's putl/2
    of an unbound string).  Each holds a variable: a ground structure is
    a pool constant, not built (OBSERVED: with `{a,b,c}` the injection
    write_mode_trailed was not caught).  Not covered (open): unify_list's
    write path (espc builds a body's list first, by put_list, so the
    vector's cell takes it by _uval), and a head's nested structure
    against an unbound argument (unify_variable, then get_list on that
    register: still bound with a trail, OBSERVED with a probe
    `g({d,[e,_],_})`).  A variable older than the backtrack is
    still unbound by it (`u/2`).  INFERENCE (the WAM's write mode)."""
    T = '''class t has
attribute s := 0;
:k(C) :- C!s := {a, b, _}, fail;
:k(_);
:j(C) :- X = {d, [e, _], _}, C!s := X, fail;
:j(_);
:v(C, V) :- V = C!s;
:u(_, V) :- V = {a, _}, fail;
:u(_, _);
end.'''

    def test_write_mode_keeps_cells(self):
        t = compile_one(self.T)
        self.assertEqual(t.refusals, [])
        m = K.Machine(espc.library([t]))
        call = lambda sel, *xs: K.call_class_method(m, 'user##t', sel, list(xs))
        self.assertEqual(len(call('k')), 1)
        (r,) = call('v', K.Var())
        x = K.deref(r[0])
        self.assertEqual([repr(K.deref(e)) for e in x.args[:2]], ['a', 'b'])
        self.assertIsInstance(K.deref(x.args[2]), K.Var)
        self.assertEqual(len(call('j')), 1)
        (r,) = call('v', K.Var())
        x = K.deref(r[0])
        self.assertEqual(repr(K.deref(x.args[0])), 'd')
        lst = K.deref(x.args[1])            # [e, _]: built by unify_list, not a pool constant
        self.assertIsInstance(lst, K.Cons)
        self.assertEqual(repr(K.deref(lst.args[0])), 'e')
        v = K.Var()
        self.assertEqual(len(call('u', v)), 1)
        self.assertIsInstance(K.deref(v), K.Var)


class CensusRows(unittest.TestCase):
    """The census built-ins' kl0 rows (2026-12-31, psi/readme/espc.md "The
    census built-ins: kl0 rows"): espc.BUILTINS, LEVEL_CUTS succeed/1 and
    PMI_CALLS, each compiled to its kl0_opcodes.tsv row's instruction and,
    for the rows that execute, run on kl0.  The ones that refuse (no model of
    that hardware) are checked to refuse loudly.

    Injections, OBSERVED 2026-12-31 and 2027-01-01 (tools/injections/kl0_census_rows.json,
    19, with test_kl0 CensusRowsModel and test_esp_census Builtins; each
    failed exactly this set): vel_loc_element_0, succeed_one_level_higher,
    divide_extended_swapped, protection_key_ignored,
    search_backward_as_forward -> test_executes; apply_as_predicate_call ->
    test_calls, test_opcodes;
    epcb_at_start_code -> test_epcb; register_not_stored -> test_register;
    area_flags_read_size -> test_areas_and_system_register;
    census_pmi_calls_not_counted -> test_goal_rules_compile;
    io_get_byte_as_get_double_byte, area_set_size_as_limit,
    kill_process_as_change_process (one per family) ->
    test_builtins_are_their_rows; halt_as_trap -> that, test_opcodes,
    test_refuses; succeed_with_proceed -> test_opcodes;
    collect_free_pages_unified -> test_executes; convert_flt_no_location ->
    test_executes and test_kl0's test_held_convert_flt;
    overridden_od_obj_swapped, overridden_args_obj_swapped ->
    test_overridden_method (19 in all)."""
    T = '''class t has
:vl(C, V, L, X) :- new_heap_vector(V, 3), set_vector_element(V, 2, x), vector_element_location(V, 2, L), location_element(L, X);
:sl(C, V, X) :- new_stack_vector(V, 2), second_location(V, L), set_location_element(L, X);
:pr(C, K, V, R) :- new_protected_object(P, K, V), protected_type(P), protection_key(P, K), protected_value(P, K, R);
:ps(C, R) :- new_protected_object(P, 7, a), set_protected_value(P, 7, b), protected_value(P, 7, R);
:pw(C, R) :- new_protected_object(P, 7, a), protected_value(P, 8, R);
:pt(C, X) :- protected_type(X);
:dx(C, H, L, Y, Q, R) :- divide_extended(H, L, Y, Q, R);
:sf(C, B, E, P) :- search_characters_forward("hello", B, E, #"l", P);
:sb(C, B, E, P) :- search_characters_backward("hello", B, E, #"l", P);
:tr(C) :- trace_on, trace_off, mask_ecc_correction_interrupt(1);
:gc(C, M, P, N) :- collect_garbage(M), collect_free_pages(P), collect_stack_garbage(C, N);
:gp(C, P) :- collect_free_pages(P);
:ap2(C, Code, X, Y) :- apply(Code, {X, Y}), true;
:pc2(C, Code, X, Y) :- predicate_call(Code, X, Y);
:cm2(C, O, R) :- '$$call_method'(O, twice, {3, R}), true;
:ty(C, X) :- code_address(X);
:ty(C, X) :- module(X, _, _);
:eh(C, T) :- exception_hook(e, h), set_exception_handler_table(1, tab), exception_handler_table(1, T);
:io(C) :- put_byte(1, 2);
:io(C) :- get_byte(1, _);
:ha(C) :- halt(0);
:ap(C, Code, X, Y) :- apply(Code, {X, Y});
:pc(C, Code, X, Y) :- predicate_call(Code, X, Y), true;
:cm(C, O, R) :- '$$call_method'(O, twice, {3, R});
:twice(C, X, Y) :- add(X, X, Y);
:su(C, R) :- outer(R);
local
pair(X, Y) :- add(X, 1, Y);
outer(R) :- level(L), middle(L), R = after;
middle(L) :- inner(L), fail;
inner(L) :- succeed(L);
end.'''

    @classmethod
    def setUpClass(cls):
        ts, failed = espc.compile_text(cls.T, 'user')
        assert not failed and not any(t.refusals for t in ts), (failed, [t.refusals for t in ts])
        (cls.t,) = ts
        cls.m = K.Machine(espc.library(ts))

    def run_(self, sel, *a):
        try:
            return repr(K.call_class_method(self.m, 'user##t', sel, list(a)))
        except K.Refusal as e:
            return 'REFUSED %s' % e.cause

    def test_opcodes(self):
        ops = lambda name: [('%02x' % t, '%02x' % op) for t, op, _a, _b in code(self.t, name)
                            if op not in (0xa1, 0xa3, 0xa7, 0xf0, 0xf1, 0x23, 0x5f) or t == 0x21]
        self.assertIn(('21', '38'), ops('vl'))
        self.assertIn(('21', '3a'), ops('sl'))
        self.assertEqual([o for t, o in ops('pr') if t == '21'], ['1d', '08', '09', '26'])
        self.assertEqual([o for t, o in ops('dx') if t == '21'], ['4f'])
        self.assertEqual([o for t, o in ops('sf') if t == '21'], ['5e'])
        self.assertEqual([o for t, o in ops('sb') if t == '21'], ['5f'])
        self.assertEqual([o for t, o in ops('tr') if t == '21'], ['8f', '88', 'c6'])
        self.assertEqual([o for t, o in ops('gc') if t == '21'], ['cf', 'cd', 'ce'])
        self.assertEqual([(t, o) for t, o in ops('ap2') if o in ('65', '66')], [('20', '65')])
        self.assertEqual([(t, o) for t, o in ops('pc2') if o in ('67', '68')], [('20', '68')])
        self.assertEqual([(t, o) for t, o in ops('cm2') if o in ('70', '71')], [('20', '70')])
        self.assertEqual([o for t, o in ops('eh') if t == '21'], ['8b', 'b5', 'b4'])
        self.assertEqual([o for t, o in ops('ha') if t == '21'], ['bf'])
        # the calls: apply last with no environment is 66 EXEAPP; a call
        # followed by `true` is 67 CALPRE in an environment
        self.assertEqual([(t, o) for t, o in ops('ap') if o in ('65', '66')], [('20', '66')])
        self.assertEqual([(t, o) for t, o in ops('pc') if o in ('67', '68')], [('20', '67')])
        self.assertEqual([(t, o) for t, o in ops('cm') if o in ('70', '71')], [('20', '71')])
        # succeed ends its clause: no proceed after f4 (as the held cells)
        self.assertEqual([(t, o) for t, o, _a, _b in [(('%02x' % c[0]), '%02x' % c[1], 0, 0) for c in code(self.t, 'inner')]], [('20', 'f4')])
        # the two-cell built-ins: the fourth and fifth operands in the next cell
        (c4f,) = [c for p in self.t.preds() if p and p.name == 'dx' for i, c in enumerate(p.cells)
                  if c[1] == 0x21 and c[3] >> 24 == 0x4f]
        self.assertEqual(c4f[3] & 0xffffff, 0x000102)

    def test_executes(self):
        r = self.run_
        self.assertEqual(r('vl', K.Var(), K.Var(), K.Var()), '[[{0,0,x}, loc@2, x]]')
        self.assertTrue(r('sl', K.Var(), 5).endswith(',5}, 5]]'), r('sl', K.Var(), 5))
        self.assertEqual(r('pr', 3, K.Atom('v'), K.Var()), '[[3, v, v]]')
        self.assertEqual(r('ps', K.Var()), '[[b]]')
        self.assertEqual(r('pw', K.Var()), 'REFUSED built-in')
        self.assertEqual(r('pt', 3), '[]')
        self.assertEqual(r('dx', 1, 5, 2, K.Var(), K.Var()), '[[1, 5, 2, -2147483646, 1]]')
        self.assertEqual(r('dx', 0, 5, 0, K.Var(), K.Var()), 'REFUSED built-in')
        self.assertEqual(r('sf', 0, 4, K.Var()), '[[0, 4, 2]]')
        self.assertEqual(r('sb', 4, 0, K.Var()), '[[4, 0, 3]]')
        self.assertEqual(r('sf', 4, 4, K.Var()), '[]')
        self.assertEqual(r('tr'), '[[]]')
        got = r('gc', 1, K.Var(), K.Var())
        self.assertTrue(got.startswith('[[1, ') and got.count(',') == 2, got)
        self.assertEqual(r('gc', 4, K.Var(), K.Var()), 'REFUSED built-in')
        # the result register is not the argument's (cd 01, then A1 unified
        # with A0): an output is written, not unified with what was there
        self.assertRegex(r('gp', K.Var()), r'^\[\[\d+\]\]$')
        self.assertTrue(self.m.firmware_trace is False)
        self.assertEqual(r('ty', 3), '[]')
        self.assertEqual(r('eh', K.Var()), '[[tab]]')
        self.assertEqual(self.m.exception_hooks, {K.Atom('e'): K.Atom('h')})
        # succeed(L) from inner: middle (one level below outer) returns, so
        # its `fail` is not reached and outer goes on (FGCS'84 ANGC2-2 §3.3)
        self.assertEqual(r('su', K.Var()), '[[after]]')

    def test_calls(self):
        code_ = self.m.code('user##t')
        (pair,) = [p for p in code_.preds.values() if p.name == 'pair']
        ref = K.CodeRef(code_, pair.offset)
        self.assertEqual(self.run_('ap', ref, 4, K.Var()), '[[<code user##t @%x pair>, 4, 5]]' % pair.offset)
        self.assertEqual(self.run_('pc', ref, 9, K.Var()), '[[<code user##t @%x pair>, 9, 10]]' % pair.offset)
        self.assertEqual(self.run_('ap2', ref, 4, K.Var()), '[[<code user##t @%x pair>, 4, 5]]' % pair.offset)
        self.assertEqual(self.run_('pc2', ref, 9, K.Var()), '[[<code user##t @%x pair>, 9, 10]]' % pair.offset)
        self.assertEqual(self.run_('cm2', K.ClassRef('user##t'), K.Var()), '[[#user##t, 6]]')
        self.assertEqual(self.run_('ap', 3, 4, K.Var()), 'REFUSED built-in')
        self.assertEqual(self.run_('cm', K.ClassRef('user##t'), K.Var()), '[[#user##t, 6]]')

    def test_refuses(self):
        self.assertEqual(self.run_('io'), 'REFUSED machine')
        self.assertEqual(self.run_('ha'), 'REFUSED halt')

    def test_overridden_method(self):
        # pmi 76/77 in cil's order (owner decision 2027-01-01):
        # '$$call_overridden_method'(OD, Method, Args, Obj) runs OD's method
        # on Obj, as `p:val(Obj, ...)`: q overrides val/3, the call gets p's
        ts, failed = espc.compile_text('''class p has
:val(C, X, Y) :- add(X, 100, Y);
end.
class q has
nature p;
:val(C, X, Y) :- add(X, 1, Y);
:om(C, R) :- '$$call_overridden_method'(#p, val, {5, R}, C);
:om1(C, R) :- '$$call_overridden_method'(#p, val, {5, R}, C), true;
:mine(C, R) :- :val(C, 5, R);
:bad(C, R) :- '$$call_overridden_method'(nothing, val, {5, R}, C);
end.''', 'user')
        self.assertFalse(failed or any(t.refusals for t in ts))
        (q,) = [t for t in ts if t.id == 'user##q']
        self.assertEqual([('%02x' % t, '%02x' % o) for t, o, _a, _b in code(q, 'om') if o in (0x76, 0x77)],
                         [('20', '77')])
        self.assertEqual([('%02x' % t, '%02x' % o) for t, o, _a, _b in code(q, 'om1') if o in (0x76, 0x77)],
                         [('20', '76')])
        m = K.Machine(espc.library(ts))
        run = lambda sel: K.call_class_method(m, 'user##q', sel, [K.Var()])
        # the plain send: q's then p's, the primaries OR-combined (TM-388
        # 3.4); the overridden call: p's only
        self.assertEqual(repr(run('mine')), '[[6], [105]]')
        self.assertEqual(repr(run('om')), '[[105]]')
        self.assertEqual(repr(run('om1')), '[[105]]')
        with self.assertRaises(K.Refusal):
            run('bad')

    def test_builtins_are_their_rows(self):
        # every espc.BUILTINS entry whose opcode is a census row: the row's
        # mnemonic is the built-in's name and its operands' ^ marks are the
        # roles, in order (the operands past the third in the next cell)
        import re
        rows = {r['opcode']: r for r in K.load_table() if r['class'] == 'blt'
                and 'Census built-ins, 2026-12-31' in r['meaning']}
        mine = {k: v for k, v in espc.BUILTINS.items() if v[0] in rows}
        self.assertEqual(len(mine), 68)
        for (name, n), (op, roles) in sorted(mine.items()):
            r = rows[op]
            self.assertEqual(r['mnemonic'], name, (name, op))
            ops = re.sub(r'\([^)]*\)|next cell:|<< \d+|\|', ' ', r['operands'])
            marks = ['out' if t.startswith('^') else 'in' for t in re.findall(r'\^?[A-Za-z]\w*', ops)]
            self.assertEqual(marks, list(roles), (name, r['operands']))
        # the pmi rows: each PMI_CALLS opcode and its last-call form have rows
        pmi = {r['opcode'] for r in K.load_table() if r['class'] == 'pmi'}
        for op, exe in set(espc.PMI_CALLS.values()) | {espc.PREDICATE_CALL}:
            self.assertIn('%02x' % op, pmi)
            self.assertIn('%02x' % exe, pmi)
        self.assertIn('f4', pmi)


if __name__ == '__main__':
    unittest.main()
