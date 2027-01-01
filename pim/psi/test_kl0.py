#!/usr/bin/env python3
"""Tests of the KL0 interpreter (psi/kl0.py) on the held compiled code.  OURS.

    python3 -I psi/test_kl0.py        (a few seconds; reads the .ptf files and
                                       pimos.tar.Z from the repo's archives in
                                       memory, extracts nothing)

1. The opcode table (psi/kl0_opcodes.tsv) is the dispatch: one handler per
   witnessed row, no handler without a row, every row with a witness.
   The four string rows (blt 0b, 1c, 23, 2b) run on their witness
   operands, new_string with S != T included (view_select_menu change/3).
   Step 3e's census semantics (Step3eCensus): slot constants and the
   uncaught raise.  Step 3e's rows (Step3eRows) run on held kappa code beside its held
   source where one runs (get_integer, $or$9, make_nest_vector), else on
   the handler.
2. pimfep##fep_command_code_table:convert/3, both ways, against the
   `fep#name => code` macros of PIMOS's pimos.vmac (measured 2026-11-24):
   96 names agree, 4 only in the FEP table, 8 only in PIMOS; code -> name
   misses 5 names whose code an earlier clause answers and cuts;
   convert(_,_) has no solution.
3. Paragraph classes against their held ESP source (p_icon.esp,
   p_itool.esp, p_buf.esp, version.esp): the results the source predicts.
   paragraph_version gives "3500" where the held source says "3200": the
   binary and the held source are different builds (pinned as a known
   skew, not a fault).
   scroll_bottom_icon's code/4 has two primaries, run as alternatives,
   and time_graph_window:go/1 refuses at its first SIMPOS send.  (The
   104 classes have no before- or after-demons: 14 methods have more
   than one primary, none has a demon.)
4. Slot initialisation (TM-388 §3.5 pp.49-50), on kappa alone against its
   held source: new/2 runs the slot-initialisation predicates (all 424
   held ones have arity 1, pinned), nested creation (an initialiser that
   creates a class with its own initialiser), two-goal initialisers, and
   `slot is Class` as a new instance (TM-388 p.49 (3)).
5. The census of the 104 classes that need no SIMPOS (103 with methods):
   each method called once with unbound arguments; totals and the refusal
   ranking pinned.

Discriminating (2026-11-24; each bug injected into kl0.py from a backup
copy, the observed failures recorded, the file restored from the backup):
  - unification: two integers always unify: only test_list_index_buffer
    fails (convert/3 indexes its codes through the hash table, not unify);
  - cut: d2 (cut_proceed) returns without cutting: test_cut fails and
    test_list_index_buffer errors (create/1 gives more than one solution);
  - an opcode: blt 41 subtract computes A_B - A_A: only
    test_predicate_num_switch_icon fails;
  - dispatch: the send takes the receiver from A0 instead of A_R:
    test_list_index_buffer and test_predicate_num_switch_icon error,
    test_census and test_simpos_refusal fail;
  - dispatch: the primaries tried in reverse order: test_two_primaries
    and test_census fail;
  - the register barrier: pmi dd/de cut to the current stack height
    instead of the barrier in A_A: only test_census fails (success 304,
    failure 10: pimmcsp##pseudo_csp_csbreak_address_table csp_mm_reg/3,
    whose source is not held, succeeds instead of failing).
Slot initialisation (2026-11-24, injected into kl0.py from a backup in the
session scratchpad, restored with cp and checked with cmp; both test files
run; observed):
  - a failing initialiser ignored (new/2 succeeds, the slot 0): only
    test_espc test_failure_fails_new fails;
  - the initialiser's value taken from A1, not A0: errors in
    test_hash_table, test_nested_new, test_two_goals, and in test_espc
    test_class_slot, test_instance_slots_and_after_demon,
    test_printed_process_slots, test_self, test_stream_runs; failures in
    test_fep_census and test_on_after_gets_further;
  - class slots initialised by code left 0: only test_espc test_class_slot;
  - one initial value per slot, shared by every instance: only
    test_nested_new;
  - `slot is Class` stores the class object: only test_slot_is_class
    (an error).
  (Rerun with the session's injection script after any change to the
  tests; the set above was observed on the final tests.)
String built-ins and :refute (2026-11-24, injected the same way into
kl0.py, and into espc.py for the last; both test files run; observed):
  - new_string puts the string in the T register: only
    test_string_cells (an error);
  - string_element reads element I+1: test_string_cells and test_espc
    test_string fail;
  - set_string_element does not store: test_string_cells and test_string
    fail;
  - string/3 gives the type as the length: test_string_cells fails,
    test_string errors;
  - :refute leaves the receiver in A0: only test_espc test_refute (an
    error);
  - espc's head-save fix reverted: test_espc test_string errors and
    test_counts fails;
  - espc emits new_string with L and S swapped: only test_espc
    test_string (an error);
  - espc gives string/3's two outputs one register: the compiler raises
    (not a refusal) on paragraph and kappa2, so every test_espc test
    that compiles them errors: two setUpClass,
    test_no_internal_refusal, test_only_witnessed_opcodes, test_kappa2,
    test_aspect_differences, test_counts, test_named_exact.
  - integer/1 (step 3c) refuses an unbound argument instead of failing:
    test_step3c_cells errors here; test_espc test_on_after_gets_further
    errors and test_fep_census fails.
  - search_character/5 (step 3c) starts one past B: nothing here;
    test_espc test_held_source fails.
Step 3d rows (2026-11-24, injected into kl0.py from a backup in the
session scratchpad, restored with cp and checked with cmp; both test
files run; observed):
  - vector_to_list (blt 6e) writes the list over A_V instead of A_L: only
    test_step3d_cells fails;
  - put_vector_4 (pmi b4) makes three elements: only test_step3d_cells
    fails (the compiled and held paragraph code fail alike, so test_espc's
    behaviour census does not see it);
  - put_variable_t (pmi a1) with A != X binds only A_A: only
    test_step3d_cells fails; the FEP census totals are unchanged.
Step 3e's pmi ca, if_not_constant (2026-11-24, injected into kl0.py with
the session's inject.py: backup, patch, both test files run, restored with
cp and checked with cmp; observed):
  - always jump (equal falls through no more): test_if_not_constant and
    test_census fail here; test_espc test_census (behaviour) and
    test_fep_census fail;
  - never jump: only test_if_not_constant here (set_all/5 has no try chain,
    so set_all_at fails); test_espc test_fep_census fails;
  - an unbound A0 jumps: test_if_not_constant and test_census here;
    test_espc test_fep_census;
  - the jump base cell + 2 instead of + 3: only test_if_not_constant.
Step 3e's blt f2, if_identical_f2 (2026-11-24, same method; observed):
  - inverted (jump when identical): only test_if_identical_f2 here;
    test_espc test_fep_census fails;
  - the jump base cell + 3 instead of + 2: test_if_identical_f2 here;
    test_espc test_fep_census.
Step 3e's rows 9a/9b, b1/b5/b6/b7, 50/51/54/55 and R != A for 40/49
(2026-11-24, same method, both test files run; observed):
  - 9a/9b skip a cell: test_interrupt_brackets here; test_espc
    test_fep_census errors;
  - b1 makes two elements, b6 five, b7 n - 1: test_vector_puts only (each);
  - (step 3f, 2026-11-25) b7 with A != 0 refused again: test_vector_puts
    errors; a non-zero second byte accepted: test_vector_puts fails;
    test_espc passes both times (the one moved census row is refused
    either way);
  - and as or, or as xor, shift_left by n - 1, shift_right by n - 1:
    test_bit_operations only (each);
  - shift_left wraps at 32 bits instead of refusing at 2**31:
    test_bit_operations only (test_kl0 alone run; first seen passing, when
    the test's overflow case refused at string_element instead, so the
    test now checks the refusal is shift_left's).  P5b step 3
    (2026-12-02) made that wrap the rule (32-bit two's complement:
    pimmcsp's parse_word b3 << 24 and area_address 10 << 28, kl0.py
    _word32); the test now pins the wrapped value, and shift_right on a
    negative is logical;
  - divide_immediate into A_A: test_result_register only; add into A_A:
    test_result_register and test_step3c_cells.
  test_espc passes under every injection but the first: its census pins
  see only the opcodes' presence, not their arithmetic.
  - (step 3g, 2026-11-25) multiply_constant with R != A refused again
    (blt 48, witness p_hwin.esp:233 `48 00 02 03`): test_result_register
    errors and test_census fails here; test_espc
    test_step3f_census_recipes fails (editor get_title/3 back at the
    operand refusal).
Step 3e's census semantics (2026-11-24, same method; observed):
  - slot constants not marked: test_census and test_slot_constant here;
    test_espc test_get_window;
  - marked but the dispatch ignores the mark: test_census and
    test_slot_constant here; test_espc passes (its FEP pin counts
    outcomes, not causes);
  - raise/2 not special (refused as SIMPOS again): test_uncaught_exception
    errors here; test_espc test_fep_census;
  - raise/2 fails instead: test_uncaught_exception here; test_espc
    test_fep_census.
The source check's opcode rows (2026-11-25, injected into kl0.py, restored
by cp from a backup and cmp-checked; observed):
  - blt 19 new_heap_vector refusing V != N again: test_result_register
    errors and test_census fails here; test_espc test_fep_census fails.
  The mnemonic renames (42-45, a4, a5, 24, 2b, blt 45/46/48/49) change
  only names and were not injected: Machine() raises ValueError for a
  table row with no handler of its name (kl0.py load), which the suite
  runs on every machine it builds.
String identity (2026-11-25; each injected into kl0.py or
standin/list_index.esp by the session's variant.py, restored by copy and
cmp-checked; both test files run; observed):
  - unify compares strings by content again: test_unify_and_identical
    only (test_espc passes: equal_key/2 compares contents anyway, and the
    census's arguments are unbound);
  - == (identical) compares strings by content again:
    test_unify_and_identical only;
  - list_index equal_key/2 reduced to unification: test_espc
    test_string_keys only;
  - string/3 refuses a non-string again: test_string_is_a_type_test
    errors and test_census fails here; test_espc test_list_index,
    test_hash_index and test_string_keys error (equal_key/2's type test
    is refused on an atom key) and test_fep_census fails.
Step 3g's switches (Step3gSwitches: pmi c6, ce, c3, c1, ff, tables
cd03/cd04; 2026-11-25; each injected into kl0.py or kl0_opcodes.tsv from
a backup, restored by cp and cmp-checked; both test files run; observed):
  - c6 sends a list to the atom path: test_get_bfs_list_only fails here;
    test_espc passes;
  - c6 sends a vector to the unbound target: test_receiver_send errors
    here; test_espc passes;
  - ce's key length N - 1: test_make_com errors and test_receiver_send
    fails here; test_espc test_fep_census and test_step3f_census_recipes
    fail;
  - ff's target cell + 3: test_get_bfs_list_only errors here; test_espc
    test_fep_census and test_step3f_census_recipes fail;
  - the hash register always A0: test_make_com and test_receiver_send
    error here; test_espc passes;
  - the pmi c3 row dropped: test_make_com and test_receiver_send error,
    test_census and test_handlers_are_the_table fail here; test_espc
    passes;
  - cc reading its constant with const_cell (no vector keys): only
    test_get_tap_type errors; test_espc passes.
Step 3h's rows (Step3hRows: pmi 34 get_vector_4, pmi 35 get_vector_5,
receiver.esp:669 and :680; 2026-11-25; injected into kl0.py or
kl0_opcodes.tsv from a backup, restored by cp and cmp-checked; both test
files run; observed):
  - pmi 34 taking 3 elements: test_get_vector_4 and
    test_nonzero_bytes_refused fail here; test_espc passes;
  - the pmi 35 row and its handler dropped: test_get_vector_5 and
    test_handlers_are_the_table fail, test_nonzero_bytes_refused errors
    here; test_espc test_fep_census and test_step3f_census_recipes fail;
  - the non-zero second/third byte refusal removed: only
    test_nonzero_bytes_refused fails; test_espc passes.
Step 3h's blt e1 (if_integer: p_what.esp:88, g_window.esp:147,
p_MAIN.esp:723; injected the same way; observed):
  - the branch inverted (jump on an integer): test_if_integer and
    test_census fail here; test_espc test_fep_census,
    test_step3f_census_recipes and test_step3h_scsi_mode fail;
  - the non-zero second byte refusal removed: only test_if_integer
    fails; test_espc passes.
Step 3i's rows (Step3iRows: pmi 3b get_val_var_list, pmi 6c
execute_local_switch; LOADER.ESP:118-126 and RDMSOPE.ESP:285-291;
2026-11-25; injected into kl0.py from a backup, restored by cp and
cmp-checked; both test files run; observed):
  - 3b not unifying the car with X_H: test_append and
    test_get_bfs_list_only fail here; test_espc passes;
  - 6c sending a list to its const target: test_append and
    test_get_bfs_list_only fail here; test_espc test_fep_census and
    test_step3f_census_recipes fail;
  - 6c refusing a c6 entry: test_get_bfs_list_only errors here; test_espc
    test_fep_census and test_step3f_census_recipes fail.
Step 3i's blt 00 atom and blt e0 if_atom (test_atom: as_pred.esp:419-422,
g_window.esp:146-149, bar2_h.esp:135; injected the same way; observed):
  - e0's branch inverted (jump on an atom): only test_atom fails; test_espc
    passes;
  - blt 00 succeeding on anything: only test_atom fails; test_espc passes.
Step 3i's pmi c8 switch_on_vector_else (test_switch_on_vector_else:
HLCSESITTK.ESP:408-424, BCMGETREC.ESP:124-160; injected the same way;
observed):
  - c8 sending an unbound argument to its vector path: test_census and
    test_switch_on_vector_else fail here; test_espc test_fep_census and
    test_step3f_census_recipes fail;
  - 6c into a c8 swapping the vector and else targets: only
    test_switch_on_vector_else fails; test_espc passes.
Step 3i's blt 1a new_stack_vector (test_new_stack_vector: mcd.esp:112-116,
KP_BFMOM.ESP:181-185; injected the same way; observed):
  - elements 0 instead of fresh variables: only test_new_stack_vector
    fails; test_espc passes;
  - V and N swapped: test_new_stack_vector errors here; test_espc
    test_fep_census and test_step3f_census_recipes fail.
Step 3i's pmi c9 fix ([] only to the first target; test_switch_on_list_nil:
cts_post.esp:18-21) and the new guards (injected the same way; observed):
  - c9 sending any atomic value to its first target: test_switch_on_list_nil
    fails here; test_espc test_fep_census and test_step3f_census_recipes
    fail;
  - the 6c targets-differ guard removed: only test_other_entries_refused
    errors; test_espc passes;
  - c8's zero-high-half guard removed: only test_switch_on_vector_else
    fails; test_espc passes.
Step 3i's blt 05 heap_vector (test_heap_vector: KPEXTENT.ESP:109-120;
injected the same way; observed):
  - the heap check dropped (any vector answers): only test_heap_vector
    fails; test_espc passes.
"""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402

A = K.Atom
_M = None


def machine():
    global _M
    if _M is None:
        _M = K.Machine(K.load_six())
    return _M


_KM = None


def kappa_machine():
    """A machine with package kappa loaded alone (shared: about 4 s)."""
    global _KM
    if _KM is None:
        lib = K.LB.Librarian()
        lib.load_held(pkgs=['kappa'])
        _KM = K.Machine(lib)
    return _KM


def send(m, recv, name, *args):
    """All solutions of :name(recv, args...): each the resolved ARGS."""
    regs = list(args) + [recv]
    return [[K.resolve(a) for a in args] for _ in m.solve_send(recv, name, regs)]


class Table(unittest.TestCase):
    def test_handlers_are_the_table(self):
        rows = K.load_table()
        keys = [(r['class'], r['opcode']) for r in rows]
        self.assertEqual(len(keys), len(set(keys)), 'an opcode with two rows')
        for r in rows:
            self.assertTrue(r['witness'].strip(), r)
            # step 3k (owner's rule of 2026-11-25): a row may be an
            # INFERENCE, labelled so in its status, its meaning and its
            # witness column; every other row is KNOWN-PLAINTEXT
            self.assertIn(r['status'], ('KNOWN-PLAINTEXT', 'INFERENCE'), r)
            if r['status'] == 'INFERENCE':
                self.assertIn('INFERENCE', r['meaning'], r)
        # the census built-ins' rows (2026-12-31, psi/readme/espc.md "The
        # census built-ins: kl0 rows"): 74 opcodes and 5 last-call forms,
        # all INFERENCE, after the others
        census = [(r['class'], r['opcode']) for r in rows if 'Census built-ins, 2026-12-31' in r['meaning']]
        self.assertEqual(len(census), 79)
        self.assertTrue(all(r['status'] == 'INFERENCE' for r in rows if (r['class'], r['opcode']) in census))
        self.assertEqual([(r['class'], r['opcode']) for r in rows
                          if r['status'] == 'INFERENCE' and (r['class'], r['opcode']) not in census],
                         # pmi 31 get_vector_1, blt e9 if_atomic: INFERENCE from
                         # the mnemonic table (F6 sixth milestone); blt e5 is
                         # KNOWN-PLAINTEXT on utter's CTS.esp:190/196; blt 07
                         # code, 0a location: CIL (2026-12-18), the mnemonic
                         # table's 107 CODE?, 10a LOC?; blt 1e new_object (F6
                         # fourteenth, 2026-12-22: the held nwOBJ words); blt
                         # 99 change_process (F6 fifteenth, 2026-12-24: chgPROC)
                         # blt 4c, 4e add_extended, multiply_extended (celplace,
                         # 2026-12-27: the mnemonic table's 14c, 14e)
                         [('pmi', '31'), ('blt', '1e'), ('blt', '4c'), ('blt', '4e'), ('blt', '0d'), ('blt', '6a'), ('blt', '53'), ('blt', '07'), ('blt', '0a'),
                          ('blt', '99'), ('blt', '94'), ('blt', 'e9'),
                          ('blt', '72'), ('blt', '73'), ('blt', '82'),
                          ('blt', '83'), ('blt', 'c1'), ('blt', 'c3'), ('blt', 'c4'), ('blt', '91'),
                          ('blt', '18'), ('blt', '12'), ('table', 'cd02'), ('blt', 'e7'),
                          ('blt', '81'), ('pmi', 'd9'), ('pmi', 'da'), ('pmi', 'd8'), ('pmi', 'fd'),
                          # exclusive_or_string_elements (TCP/IP, 2026-12-27)
                          ('blt', '5a')])
        # blt 6a search_string_difference: its shape KNOWN-PLAINTEXT, its
        # sign INFERENCE (decision F6-11, F6 tenth milestone), so the row is.
        # pmi fd jump_external: Utter (IFS No.48, 2026-12-09), a dynamic
        # predicate's stub (tour##tt_belief_system)
        # blt 81 level/1, pmi d9 relative_cut/1, pmi da
        # absolute_cut_and_fail/1: KNOV
        # (IFS No.21, 2026-12-09), kl0_opcodes.tsv's rows; blt 53
        # complement/2 and pmi d8 absolute_cut/1: CIL (IFS No.40, 2026-12-15)
        # c1, c4: P5b step 4 (area_top_pointer, area_size_limit); 91, c3:
        # P5b step 5 (system_register, area_size)
        m = machine()
        self.assertEqual(set(m.handlers), set(keys))
        ops = {n[3:] for n in dir(K.Machine) if n.startswith('op_')}
        self.assertEqual(ops, {r['mnemonic'] for r in rows})
        # 100 before step 3c's nine rows (blt 01 06 10 16 32 33 40 5c 68),
        # 109 before step 3d's four (blt 6e 34, pmi b0 b4), 113 before
        # step 3e's pmi ca and blt f2, 125 before step 3g's seven (pmi c1
        # c3 c6 ce ff, tables cd03 cd04), 132 before step 3h's pmi 34 35 and blt e1,
        # 135 before step 3i's pmi 3b, 6c, c8 and blt 00, e0, 1a, 05,
        # 142 before step 3k's blt 6f, 94 and 90, 145 before step 3m's
        # blt 42 and 43, 147 before step 3m's blt 35, 36, f4, f5 and pmi d6,
        # 152 before step 3m's pmi a8, 153 before step 3n's blt 30, pmi 36
        # and blt 0d (INFERENCE), 156 before window M4's blt 69
        # (not_equal_string, KNOWN-PLAINTEXT on kappa2 KP_UPT.ESP), 157
        # before window M8's rest's blt 44 (divide_with_remainder,
        # KNOWN-PLAINTEXT on paragraph bar_v.esp:333), 158 before pmi db
        # (relative_cut_and_fail, KNOWN-PLAINTEXT on kappa2 pb/hash.esp and
        # KP_MDMART.ESP, 2026-11-26), 159 before MENDELS's blt 3e freeze and
        # 3f melt (KNOWN-PLAINTEXT on paragraph p_vwin.esp:63 and
        # p_MAIN.esp:407, 2026-11-27), 161 before MENDELS's blt 6c
        # integer_to_floating_point and 6d floating_point_to_integer
        # (KNOWN-PLAINTEXT on paragraph c_bar_v.esp:249-253, 2026-11-27),
        # 163 before MENDELS's blt 13 number and e8 if_number (KNOWN-
        # PLAINTEXT on paragraph p_wshell.esp:181 and p_tgraph.esp:46-47,
        # 2026-11-27), 165 before MENDELS's pmi 30 get_vector_0
        # (KNOWN-PLAINTEXT on utter sancho1.esp:60 and kappa2
        # BCMLOGSEQ.ESP:541, 2026-11-28), 166 before blt 14 atomic
        # (KNOWN-PLAINTEXT on kappa2 pb/hash.esp:145, 2026-11-28), 167
        # before blt 47 minus (KNOWN-PLAINTEXT on kappa2 ROEDIT.ESP:93-94,
        # MENDELS's recommended gaps, 2026-11-30), 168 before blt 04
        # frozen (KNOWN-PLAINTEXT on kappa2 pcn.esp:3956, MENDELS's
        # census-30 gaps, 2026-12-01); 176 since P5b step 3 (2026-12-02):
        # blt 72, 73, 82, 83 (the CSP's machine built-ins), 18 new_atom, e7
        # if_bound and the table cd02, each an INFERENCE row; 178 since
        # P5b step 4 (2026-12-02): blt c1 area_top_pointer, c4
        # area_size_limit (INFERENCE rows, the CSP's machine built-ins);
        # 180 since P5b step 5 (2026-12-02): blt 91 system_register, c3
        # area_size; 182 since the Librarian step (2026-12-02): blt 0c list
        # (KNOWN-PLAINTEXT on kappa2 KP_UPTACC.ESP:224) and 02
        # floating_point (KNOWN-PLAINTEXT on kappa2 HLCJOINHSH.ESP:329);
        # 183 since P5b step 5 continued (2026-12-03): pmi 48
        # unify_integer_word (KNOWN-PLAINTEXT on kappa KP_MDMUCON.ESP:483-487);
        # 184 since kl1graph K2 (2026-12-03): blt 15 structure
        # (KNOWN-PLAINTEXT on kappa2 RDOTERM.ESP:516-520); 189 since KNOV
        # (2026-12-09): blt 31 vector_tail, 52 xor, 81 level, pmi d9
        # relative_cut, da absolute_cut_and_fail; 196 since Utter
        # (2026-12-09): pmi 28 get_integer_word, 2c get_var_varp_list, 2e
        # get_varp_varp_list, 3c get_val_varp_list, 6d
        # deallocate_execute_local_switch, blt 63 not_identical_63
        # (KNOWN-PLAINTEXT on utter's held source) and pmi fd jump_external
        # (INFERENCE); 200 since the F6 sixth milestone (2026-12-10): blt
        # e9 if_atomic, pmi 31 get_vector_1 (INFERENCE), f3
        # if_not_identical (KNOWN-PLAINTEXT, dev.esp:71), e5 if_list
        # (KNOWN-PLAINTEXT, utter CTS.esp:190/196); 202 since the F6 eighth
        # milestone (2026-12-11): blt 39 first_location, 2d
        # set_location_element (KNOWN-PLAINTEXT, utter QXT lib.esp
        # new_obj_term_cell/2); 203 since the F6 tenth milestone
        # (2026-12-12): blt 6a search_string_difference (INFERENCE: the
        # shape KNOWN-PLAINTEXT, the sign INFERENCE, decision F6-11); 204
        # with blt 12 value (KWIC question 4, INFERENCE beyond its operands);
        # 206 with CIL's blt 53 complement and pmi d8 absolute_cut (INFERENCE,
        # 2026-12-15, psi/readme/cil.md); 207 with blt 8a bind_hook
        # (KNOWN-PLAINTEXT on sancho2##sancho5 @118-11b, 2026-12-16,
        # psi/readme/cil.md); 209 with blt 07 code and blt 0a location
        # (INFERENCE, 2026-12-18, psi/readme/cil.md "The inspector"); 210
        # with blt 1e new_object (INFERENCE, the F6 fourteenth milestone,
        # 2026-12-22, ref/psi3/README.md: the kernel's new); 211 with blt
        # 99 change_process (INFERENCE, the F6 fifteenth milestone,
        # 2026-12-24, ref/psi3/README.md: the kernel's dispatcher)
        # 220 with Kappa-II's nine (2026-12-26, psi/readme/kappa2.md): blt 92
        # system_clock, 4d subtract_extended, 6b hash, 11 type, 57 58 5b 7d
        # 7f, KNOWN-PLAINTEXT on kappa2 against kappa.ptf
        # 222: blt 4c, 4e (INFERENCE, celplace, 2026-12-27)
        # 224: blt 89 on_backtrack, 8e reset_on_backtrack (Kappa-II, 2026-12-27)
        # 225: blt 5a (TCP/IP, 2026-12-27)
        # 304: the census built-ins' 79 (2026-12-31, psi/readme/espc.md)
        self.assertEqual(len(rows), 304)

    def test_if_identical_f2(self):
        # blt f2 (step 3e, 2026-11-24): g_window's two disjunctions, run
        # on the held code.  $or$0/3 (g_window.esp:15-17 `( Display ==
        # color,!, create_pairs(Win,ViewMode); true )`): color goes on into
        # create_pairs, which sends to the unbound window; anything else
        # jumps to `true`.  $or$1/3 (g_window.esp:24-27 `( ViewMode ==
        # act,!, :set_view(Win,pe_view) ; :set_gid(Win,Obj!g_id), ...)`):
        # act sends set_view/2, anything else reads the slot g_id
        m = machine()
        cid = 'paragraph##g_window'
        code = m.code(cid)
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}

        def run(name, d):
            try:
                return sum(1 for _ in m.solve((code, ps[(name, 3)].offset), [K.Var(), K.Var(), A(d)]))
            except K.Refusal as e:
                return e.detail.split(' of ')[0].split(' to ')[0]
        self.assertEqual([run('$or$0', d) for d in ('color', 'act', 'mono')],
                         ['send set_color_pair/3', 1, 1])
        self.assertEqual([run('$or$1', d) for d in ('color', 'act', 'mono')],
                         ['slot g_id', 'send set_view/2', 'slot g_id'])

    def test_if_list_get_vector_1(self):
        # F6 sixth milestone.  blt e5 if_list: list/1 as a test-and-branch
        # (utter CTS.esp:190/196 `( list(Value), !, true ; V = Value )`
        # compile to `e5 01 00 00`, KNOWN-PLAINTEXT; the first byte read
        # as the register, INFERENCE): a list cell goes on (cell + 1),
        # [] / atom / integer / unbound jump (cell + 2 + u8), a non-zero
        # second byte refuses.  pmi 31 get_vector_1 (INFERENCE, GVCT1;
        # papyrus nj_prover @278 `trans_parameter({N1},A1)`): a 1-element
        # vector reads, an unbound one is bound to a new 1-element vector
        # (write mode), a 2-element vector or a list fails
        # Injections, OBSERVED (tools/injections/kl0_if_list_get_vector_1.json,
        # with test_utter RepairRoute): if_list_inverted and if_list_reg_b
        # (register 0 for A) fail this test, test_repair_stop and
        # test_repair_output; get_vector_1_two (arity 2) fails this test
        m = machine()
        code = types.SimpleNamespace(id='test', cells={}, t=types.SimpleNamespace(symbols=[]))
        for x, want in ((K.Cons(1, K.NIL), 1), (K.NIL, 2 + 7), (A('a'), 2 + 7), (3, 2 + 7),
                        (K.Var(), 2 + 7), (K.Vec([1]), 2 + 7)):
            m.reset()
            m.x[1] = x
            m.op_if_list(code, 0, 1, 0, 7, 0)
            self.assertEqual(m.pc[1], want, x)
        with self.assertRaises(K.Refusal):
            m.op_if_list(code, 0, 1, 1, 7, 0)
        got = []
        m.fail = lambda: setattr(m, 'pc', 'fail')     # the shared machine: removed below
        try:
            for x in (K.Vec([20]), K.Vec([1, 2]), K.Cons(1, K.NIL), A('a')):
                m.reset()
                m.x[0] = x
                m.op_get_vector_1(code, 0, 0, 0, 0, 0)
                got.append(m.pc if m.pc == 'fail' else m.pc[1])
        finally:
            del m.fail
        self.assertEqual(got, [1, 'fail', 'fail', 'fail'])
        m.reset()
        v = m.x[0] = K.Var()
        m.op_get_vector_1(code, 0, 0, 0, 0, 0)
        t = K.deref(v)
        self.assertTrue(isinstance(t, K.Vec) and len(t.args) == 1, t)
        self.assertEqual(m.S[2], K.WRITE)
        for b, c in ((1, 0), (0, 1)):
            with self.assertRaises(K.Refusal):
                m.op_get_vector_1(code, 0, 0, b, c, 0)

    def test_location_rows(self):
        # F6 eighth milestone (2026-12-11).  qxt lib.esp new_obj_term_cell/2
        # (KNOWN-PLAINTEXT): new_heap_vector(Cell,1), first_location(Cell,
        # Loc) (blt 39 `39 00 00 00`), ..., set_location_element(Loc,
        # Instance) (blt 2d `2d 01 00 00`); blt 25 on a location reads the
        # element it names (syspsi LOCelm).  First_location names element
        # 0 of the vector (V and ^L told apart: `39 02 03 00`); the write
        # goes into that vector; a non-vector / non-location refuses.
        # Injections, OBSERVED 2026-12-11 (tools/injections/kl0_location.json,
        # with test_utter RepairRoute): loc_index_1 (first_location names
        # element 1), loc_set_copy (set_location_element writes into a
        # copy) and loc_read_off (blt 25's location arm removed) each fail
        # this test, test_repair_stop and test_repair_output
        m = machine()
        code = types.SimpleNamespace(id='test', cells={}, t=types.SimpleNamespace(symbols=[]))
        v = K.Vec([K.Var(), 7])
        m.reset()
        m.x[2] = v
        m.op_first_location(code, 0, 2, 3, 0, 0)
        loc = m.x[3]
        self.assertIsInstance(loc, K.Loc)
        self.assertEqual(m.pc[1], 1)
        m.x[0] = K.Atom('inst')
        m.op_set_location_element(code, 1, 3, 0, 0, 0)
        self.assertIs(K.deref(v.args[0]), m.x[0])
        self.assertEqual(v.args[1], 7)
        m.op_class_object(code, 2, 3, 4, 0, 0)
        self.assertIs(m.x[4], m.x[0])
        for op, x in (('op_first_location', K.Atom('a')), ('op_first_location', K.Var()),
                      ('op_set_location_element', v), ('op_set_location_element', K.Var())):
            m.x[5] = x
            with self.assertRaises(K.Refusal):
                getattr(m, op)(code, 0, 5, 6, 0, 0)

    def test_if_not_constant(self):
        # pmi ca (step 3e, 2026-11-24): the first-clause guard.  The handler
        # on its operands: unbound and equal fall through (cell + 2), any
        # other bound value jumps (cell + 3 + s16), R != 0 refuses
        m = machine()
        code = types.SimpleNamespace(id='test', cells={1: (1, 0x00, 0, 256)},
                                     t=types.SimpleNamespace(symbols=[]))
        for x, want in ((K.Var(), 2), (256, 2), (255, 3 + 5), (K.Atom('nil'), 3 + 5),
                        (K.Cons(1, K.NIL), 3 + 5)):
            m.reset()
            m.x[0] = x
            m.op_if_not_constant(code, 0, 0, 0, 5, 5)
            self.assertEqual(m.pc[1], want, x)
        with self.assertRaises(K.Refusal):
            m.op_if_not_constant(code, 0, 1, 0, 5, 0x01000005)
        lib = m.lib
        # no try chain: c_grade_ex.esp-style `set_all(0,P,H,N,M):-!;
        # set_all(C,...) :- ..., set_all(C-1,...);` (p_buf4.esp:98-102),
        # array_index_buffer set_all/5 @18a `ca 00 00 01`, integer 0,
        # `27 00 00 00`, `f0`.  set_all_at(B, 2) on a 3 x 4 buffer sets
        # element 2 of every row (p_buf4.esp:41-42)
        cid = 'paragraph##array_index_buffer'
        m.reset()
        b = K.make_instance(m, cid)
        co = lib.build(cid)
        rows = [K.Vec([0] * 4, heap=True) for _ in range(3)]
        b.slots[lib.slot_number(co, 'instance', 'root')] = K.Vec(rows, heap=True)
        b.slots[lib.slot_number(co, 'instance', 'size')] = 3
        self.assertEqual(len(send(m, b, 'set_all_at', 2)), 1)
        self.assertEqual([repr(K.resolve(r)) for r in rows], ['{0,0,1,0}'] * 3)
        # with a try chain: h draw_string/6 @122 (h.esp:189-190
        # `draw_string(nil,X,Y,List,List,Win):-!; draw_string(S,...) :-
        # type_check(S,S1),!, Font = Win!font, ...`).  nil and an unbound
        # first argument take clause 1 (List = List2, S bound to nil); a
        # string jumps to clause 2, which reads the unbound window's font
        cid = 'paragraph##h'
        code = m.code(cid)
        (p,) = [p for p in lib.templates[cid].locals if (p.name, p.arity) == ('draw_string', 6)]
        for s in (K.Atom('nil'), K.Var()):
            L, L2 = K.Var(), K.Var()
            args = [s, 1, 2, L, L2, K.Var()]
            sols = [(K.resolve(L) is K.resolve(L2), K.resolve(args[0])) for _ in m.solve((code, p.offset), args)]
            self.assertEqual(sols, [(True, K.Atom('nil'))], s)
        with self.assertRaises(K.Refusal) as e:
            list(m.solve((code, p.offset), [K.Str('ab'), 1, 2, K.Var(), K.Var(), K.Var()]))
        self.assertEqual(e.exception.cause, 'unbound receiver')

    def test_step3d_cells(self):
        # step 3d's rows on their witness operands, handlers alone
        # (2026-11-24)
        m = machine()
        A = K.Atom
        # dict_io.esp:55 `6e 00 03 00` (L over V) and BCMSEQUEN.ESP:432
        # `6e 03 00 00` (V in X3, the list out in A0 over the tail)
        for ops in ((0, 3, 0), (3, 0, 0), (0, 1, 2)):
            m.reset()
            m.x[ops[0]], m.x[ops[1]] = K.Vec([A('a'), 2, A('c')]), K.NIL
            m.op_vector_to_list(None, 0, *ops, None)
            self.assertEqual(repr(m.x[ops[2]]), '[a,2,c]', ops)
        m.reset()
        m.x[0], m.x[3] = K.Vec([]), K.NIL
        m.op_vector_to_list(None, 0, 0, 3, 0, None)
        self.assertIs(m.x[0], K.NIL)
        # a tail `_' (vrm.esp:595): the list ends in it (INFERENCE)
        m.reset()
        m.x[0], m.x[3] = K.Vec([1]), K.Var()
        tail = m.x[3]
        m.op_vector_to_list(None, 0, 0, 3, 0, None)
        self.assertEqual((m.x[0].args[0], m.x[0].args[1]), (1, tail))
        # unwitnessed: any other tail, a heap vector
        for v, t in ((K.Vec([1]), A('a')), (K.Vec([1], heap=True), K.NIL)):
            m.reset()
            m.x[0], m.x[3] = v, t
            with self.assertRaises(K.Refusal):
                m.op_vector_to_list(None, 0, 0, 3, 0, None)
        # p_tgraph.esp:299 `b4 03`, four unify_value_p, then `34 01 00 02`
        # + `integer 03000000`: set_subvector(Hv,0,4,{X,Y,W,H})
        m.reset()
        m.op_put_vector_4(None, 0, 3, 0, 0, None)
        v4 = m.x[3]
        self.assertEqual(len(v4.args), 4)
        for i, e in enumerate((10, 20, 30, 40)):
            m.unify(v4.args[i], e)
        # the operand cell after the instruction (only `cells` is read)
        code = types.SimpleNamespace(id='test', cells={1: (1, 0x00, 0, 0x03000000)})
        m.x[0], m.x[1], m.x[2] = 0, K.Vec([0] * 4, heap=True), 4
        m.pc = 'here'
        m.op_set_subvector(code, 0, 1, 0, 2, None)
        self.assertEqual([K.deref(e) for e in m.x[1].args], [10, 20, 30, 40])
        # typewin.esp:259 `b0 01`: {} in A1
        m.reset()
        m.op_put_vector_0(None, 0, 1, 0, 0, None)
        self.assertEqual((type(m.x[1]), m.x[1].args, m.x[1].heap), (K.Vec, [], False))
        # bar_v.esp:384 `45 00 01 06` and as_pred.esp:254 `46 04 0b 00`:
        # the result in another register than the operand
        m.reset()
        m.x[0], m.x[4] = 7, 30
        m.op_add_constant(None, 0, 0, 1, 6, None)
        m.op_subtract_constant(None, 0, 4, 11, 0, None)
        self.assertEqual((m.x[0], m.x[6], m.x[4]), (19, 8, 30))
        # p_tgraph.esp:70-72 `a1 00 02`: one new variable in A0 and X2
        m.reset()
        m.op_put_variable_t(None, 0, 0, 2, 0, None)
        self.assertIs(m.x[0], m.x[2])
        self.assertIsInstance(m.x[0], K.Var)

    def test_string_cells(self):
        # the string rows' witness operands, run on the handlers alone:
        # view_select_menu change/3 `a7 00 00 03`, `a7 01 00 10`,
        # `1c 04 00 01` (new_string(S,3,16), S out in A4); then
        # set_string_element / string_element / string on it
        m = machine()
        m.reset()
        m.x[0], m.x[1] = 3, 16
        m.op_new_string(None, 0, 4, 0, 1, None)
        s = m.x[4]
        self.assertEqual((type(s), s.type, s.codes(), m.x[1]), (K.Str, 16, [0, 0, 0], 16))
        m.x[2], m.x[3] = 1, 0x2121
        m.op_set_string_element(None, 0, 4, 2, 3, None)
        m.op_string_element(None, 0, 4, 2, 5, None)
        m.op_string(None, 0, 4, 6, 7, None)
        self.assertEqual((s.codes(), m.x[5], m.x[6], m.x[7]), ([0, 0x2121, 0], 0x2121, 3, 16))

    def test_step3c_cells(self):
        # the step 3c rows on their witness operands, handlers alone
        # (2026-11-24).  A test that fails leaves pc None (empty stack)
        m = machine()
        # h.esp:186 `40 01 00 01`: A1 := A1 + A0
        m.reset()
        m.x[0], m.x[1] = 5, 7
        m.op_add(None, 0, 1, 0, 1, None)
        self.assertEqual(m.x[1], 12)
        m.op_add(None, 0, 1, 0, 2, None)    # R != A: witnessed in step 3e
        self.assertEqual(m.x[2], 17)
        # `01 01`, `10 00`, `16 00`: type tests fail, never refuse
        for f, x, want in ((m.op_integer, 3, True), (m.op_integer, K.Var(), False),
                           (m.op_integer, K.Atom('a'), False), (m.op_unbound, K.Var(), True),
                           (m.op_unbound, 3, False), (m.op_bound, 3, True),
                           (m.op_bound, K.Var(), False)):
            m.reset()
            m.pc = 'here'
            m.x[0] = x
            f(None, 0, 0, 0, 0, None)
            self.assertEqual(m.pc is not None, want, (f.__name__, x))
        # `06 00 04`: stack_vector(SV, Size) on a stack vector, not a heap one
        for v, want in ((K.Vec([1, 2, 3]), 3), (K.Vec([1, 2], heap=True), None)):
            m.reset()
            m.pc = 'here'
            m.x[0] = v
            m.op_stack_vector(None, 0, 0, 4, 0, None)
            self.assertEqual(m.x[4] if m.pc is not None else None, want)
        # `68 04 01`, `33 00 02 09`
        m.reset()
        m.pc = 'here'
        m.x[4], m.x[1] = K.Str('ab'), K.Str('ab')
        m.op_equal_string(None, 0, 4, 1, 0, None)
        self.assertIsNotNone(m.pc)
        m.x[0], m.x[2] = K.Str('abcdef'), 4
        m.op_string_tail(None, 0, 0, 2, 9, None)
        self.assertEqual(repr(m.x[9]), "string#'ef'")
        m.pc = 'here'
        m.x[1] = K.Str('ac')
        m.op_equal_string(None, 0, 4, 1, 0, None)
        self.assertIsNone(m.pc)
        # window M4: blt 69 not_equal_string (`69 02 00 00`, KP_UPT.ESP:124),
        # equal_string's complement; pimos_window_editor set_font/4 tests a
        # font name against ""
        for s, want in (('ab', None), ('ac', 'next'), ('', 'next')):
            m.pc = 'here'
            m.x[4], m.x[1] = K.Str('ab'), K.Str(s)
            m.op_not_equal_string(None, 0, 4, 1, 0, None)
            self.assertEqual(m.pc and 'next', want, s)


class StringIdentity(unittest.TestCase):
    """Strings unify only with the same stored string (2026-11-25): TM-388
    PDF p79 (folio 67), 'abc'='abc', == and =:= fail, equal_string/2
    succeeds; p117-119 Table 4-3; TM-115 PDF p97.  string/3 is a type test
    (TR-044 App. A.2 PDF p39)."""

    def test_unify_and_identical(self):
        m = machine()
        a, b = K.Str('abc'), K.Str('abc')
        m.reset()
        self.assertFalse(m.unify(a, b))
        self.assertTrue(m.unify(a, a))
        v = K.Var()
        self.assertTrue(m.unify(v, a))
        self.assertTrue(m.unify(v, a))
        self.assertFalse(m.unify(v, b))
        m.x[0], m.x[1], m.x[2] = a, b, a
        self.assertFalse(m.identical(0, 1))
        self.assertTrue(m.identical(0, 2))
        m.pc = 'here'
        m.op_equal_string(None, 0, 0, 1, 0, None)
        self.assertIsNotNone(m.pc)
        # a structure holding them: element-wise, so the same rule
        self.assertFalse(m.unify(K.Vec([a]), K.Vec([b])))
        self.assertTrue(m.unify(K.Vec([a]), K.Vec([a])))

    def test_empty_strings_unify(self):
        # MENDELS's recommended gaps (owner decision 2026-11-30): two EMPTY
        # strings of one element type unify (INFERENCE from the held
        # mendels/example3.mdl's junk section; psi/readme/mendels_drives.md "MENDELS's
        # recommended gaps"); `==` keeps the storage rule
        m = machine()
        m.reset()
        e1, e2 = K.Str(''), K.Str('')
        self.assertTrue(m.unify(e1, e2))
        self.assertTrue(m.unify(K.Cons(e1, K.NIL), K.Cons(K.Str(''), K.NIL)))
        self.assertFalse(m.unify(K.Str(''), K.Str('a')))
        self.assertFalse(m.unify(K.Str('', 8), K.Str('')))
        e3 = K.Str('x')
        e3.set_codes([])                                # emptied in place
        self.assertTrue(m.unify(e3, K.Str('')))
        # since the doit step (2026-12-02) `==` takes the same rule for
        # empty strings (tsl_input.esp:483, :653), and only for them
        self.assertTrue(K.same_term(K.Str(''), K.Str('')))
        self.assertFalse(K.same_term(K.Str('', 8), K.Str('')))
        self.assertFalse(K.same_term(K.Str('a'), K.Str('a')))
        self.assertFalse(K.same_term(K.Str(''), K.Str('a')))

    def test_string_is_a_type_test(self):
        m = machine()
        for x, ok in ((K.Str('ab'), True), (K.Var(), False), (3, False), (K.Atom('ab'), False)):
            m.reset()
            m.pc = 'here'
            m.x[0] = x
            m.op_string(None, 0, 0, 1, 2, None)
            self.assertEqual(m.pc is not None, ok, x)
            if ok:
                self.assertEqual(m.x[1], 2)


class Convert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = K.convert_report(machine())

    def test_against_pimos(self):
        st = {}
        for name, _f, _p, s in self.r['rows']:
            st.setdefault(s, []).append(name)
        self.assertEqual(len(st['equal']), 96)
        self.assertEqual(st['fep only'], ['all_device_end', 'creation_fail', 'device_end',
                                          'remote_echo_check'])
        self.assertEqual(st['pimos only'], ['deleted', 'listing', 'next_filename', 'packet_continued',
                                            'packet_last', 'remote_socket', 'symbol', 'window'])
        self.assertNotIn('differ', st)
        self.assertEqual(len(self.r['by_code']), 95)
        self.assertEqual(len(self.r['by_name']), 100)

    def test_cut(self):
        # every clause ends in a cut: one answer per code, earlier clause wins
        self.assertEqual(self.r['by_code'][3], ['control_c'])
        self.assertEqual(self.r['by_name']['attention'], [3])
        self.assertEqual(self.r['by_name']['euc'], [1])
        self.assertEqual(self.r['by_code'][1], ['normal'])
        self.assertEqual(self.r['shadowed'], ['attention', 'euc', 'jis', 'jiskanji', 'sjis'])
        self.assertEqual(self.r['both_unbound'], [])


class Paragraph(unittest.TestCase):
    def test_predicate_num_switch_icon(self):
        # p_itool.esp get_code: X=X0-Icon!x, Y=Y0-Icon!y; p_icon.esp code:
        # Y =< Icon!height/2 (height := 56) -> inc_predicate_num, else dec
        m = machine()
        cid = 'paragraph##predicate_num_switch_icon'
        (sol,) = K.call_class_method(m, cid, 'create', [100, 200, K.Var()])
        icon = sol[2]
        self.assertIsInstance(icon, K.Instance)
        got = {y0: send(m, icon, 'get_code', 105, y0, K.Var())[0][2].name
               for y0 in (210, 228, 229, 240)}
        self.assertEqual(got, {210: 'inc_predicate_num', 228: 'inc_predicate_num',
                               229: 'dec_predicate_num', 240: 'dec_predicate_num'})

    def test_list_index_buffer(self):
        m = machine()
        (sol,) = K.call_class_method(m, 'paragraph##list_index_buffer', 'create', [K.Var()])
        b = sol[0]
        V = K.Var
        self.assertEqual(len(send(m, b, 'clear')), 1)
        send(m, b, 'add_last', A('a'), A('ka'))
        send(m, b, 'add_last', A('b'), A('kb'))
        send(m, b, 'add_first', A('c'), A('kc'))
        self.assertEqual(send(m, b, 'count', V()), [[3]])
        self.assertEqual(repr(send(m, b, 'get_contents', V())), '[[[c,a,b]]]')
        self.assertEqual(repr(send(m, b, 'get_contents_with_key', V())),
                         '[[[{c,kc},{a,ka},{b,kb}]]]')
        self.assertEqual(repr(send(m, b, 'search', A('kb'), V())), '[[kb, b]]')
        self.assertEqual(repr(send(m, b, 'search_num', A('kb'), V(), V())), '[[kb, b, 3]]')
        self.assertEqual(repr(send(m, b, 'search', V())), '[[kc]]')
        self.assertEqual(len(send(m, b, 'remove', A('ka'))), 1)
        self.assertEqual(send(m, b, 'remove', A('ka')), [])
        self.assertEqual(send(m, b, 'count', V()), [[2]])
        self.assertEqual(repr(send(m, b, 'get_contents', V())), '[[[c,b]]]')
        self.assertEqual(repr(send(m, b, 'get_partial_contents', 1, 5, V())), '[[1, 5, [{b,kb}]]]')
        self.assertEqual(repr(send(m, b, 'get_partial_contents', 5, 5, V())), '[[5, 5, []]]')
        self.assertEqual(repr(send(m, b, 'remove_num', A('kb'), V())), '[[kb, 2]]')

    def test_two_primaries(self):
        # TM-388 §3.4: the primaries are alternatives.  scroll_bottom_icon's
        # own :code(_,_,_,scroll_bottom):-! and, from its nature
        # predicate_bottom_icon, :code(Icon,X,Y,Code):- Code=bottom_predicate
        # (p_icon2.esp).  The cut drops the nature's (METHOD_CUT), so the
        # icon has one code; a code that is not its own fails in the head,
        # before the cut, and the nature's clause answers.
        m = machine()
        m.reset()
        icon = K.new_instance(m.lib, 'paragraph##scroll_bottom_icon')
        got = {}
        for code in (K.Var(), A('bottom_predicate'), A('scroll_bottom'), A('other')):
            got[repr(code) if not isinstance(code, K.Var) else '_'] = [
                repr(s[2]) for s in send(m, icon, 'code', 0, 0, code)]
        self.assertEqual(got, {'_': ['scroll_bottom'],
                               'bottom_predicate': ['bottom_predicate'],
                               'scroll_bottom': ['scroll_bottom'], 'other': []})

    def test_simpos_refusal(self):
        # time_graph_window:go/1 sends :create/3 to itself; create/3 is not
        # in the held classes, and the class has simpos## ancestors
        m = machine()
        with self.assertRaises(K.Refusal) as e:
            K.call_class_method(m, 'paragraph##time_graph_window', 'go', [])
        self.assertEqual(e.exception.cause, 'simpos')
        self.assertIn('paragraph##time_graph_window:create/3', e.exception.detail)
        self.assertIn('simpos##inferior_window', e.exception.detail)

    def test_version_skew(self):
        m = machine()
        (sol,) = K.call_class_method(m, 'paragraph##paragraph_version', 'get_version', [K.Var()])
        self.assertEqual(sol[0], K.Str('3500'))     # version.esp: "3200"


class SlotInit(unittest.TestCase):
    """new/2 runs slot-initialisation predicates (TM-388 §3.5 pp.49-50).
    Held code, package kappa loaded alone, against its held source."""

    @classmethod
    def setUpClass(cls):
        cls.m = kappa_machine()

    def new(self, cid):
        m = self.m
        sols = []
        for _ in m.solve_send(K.ClassRef(cid), 'new', [K.Var(), K.ClassRef(cid)]):
            sols.append(K.resolve(m.x[0]))
        self.assertEqual(len(sols), 1, cid)
        inst = sols[0]
        co = m.lib.build(cid)
        return {e.name: v for e, v in zip(co.instance_slots, inst.slots)}

    def test_arity_one(self):
        # MEASURED: every slot-initialisation predicate (kind 0x22/0x32) of
        # the eleven packages has arity 1: the value, no receiver
        lib = K.LB.Librarian()
        lib.load_held()
        kinds = {}
        for t in lib.templates.values():
            for p in t.preds():
                if p is not None and p.kind in (0x22, 0x32):
                    kinds[(p.kind, p.arity)] = kinds.get((p.kind, p.arity), 0) + 1
        self.assertEqual(kinds, {(0x22, 1): 33, (0x32, 1): 391})

    def test_hash_table(self):
        # KP_MDMTBL.ESP: ( table := Table :- new_heap_vector(Table,128) )
        s = self.new('kappa##kappaMDM_hash_table')
        t = s['table']
        self.assertIsInstance(t, K.Vec)
        self.assertTrue(t.heap)
        self.assertEqual(t.args, [0] * 128)

    def test_nested_new(self):
        # KP_MDMAR.ESP: (work_hash1 := HT :- :create(#kappaMDM_hash_table,HT)),
        # (work_hash2 := ...same...), access_right_table,
        # (faot := FAOT :- new_heap_vector(FAOT,@max_faot_entry+1)), and
        # KP_MDM.MAC @max_faot_entry => 20.  create/2 (:new(Class,OBJ)) runs
        # the hash table's own initialiser: two distinct tables.
        s = self.new('kappa##kappaMDM_access_right')
        h1, h2 = s['work_hash1'], s['work_hash2']
        for h in (h1, h2):
            self.assertIsInstance(h, K.Instance)
            self.assertEqual(h.cid, 'kappa##kappaMDM_hash_table')
            self.assertEqual(h.slots[0].args, [0] * 128)
        self.assertIsNot(h1, h2)
        self.assertIsNot(h1.slots[0], h2.slots[0])
        self.assertEqual(s['faot'].args, [0] * 21)
        self.assertEqual(s['access_right_table'], 0)

    def test_two_goals(self):
        # KP_TBOSRUC.ESP: (ruc_table := RUCT :- new_heap_vector(RUCT,
        # @sdb_ruc_table_max_entry*2+1), set_vector_element(RUCT,0,1)), and
        # KAPPATBO.MAC @sdb_ruc_table_max_entry => 10
        s = self.new('kappa##kappaTBO_SDB_RUC_control')
        self.assertEqual(s['ruc_table'].args, [1] + [0] * 20)
        self.assertEqual((s['dbo'], s['bfm'], s['rct_lpn']), (0, 0, 0))


    def test_slot_is_class(self):
        # `slot is Class` stores a new instance (TM-388 p.49, (3)), made by
        # new/2, which runs that class's own initialisers.  HLCSELECT.ESP:
        # component ..., search_info_tree is kappaHLC_search_information_tree,
        # practice is kappaHLC_selection_practice; HLCSELSIT.ESP: attribute
        # ..., sit_hv_table is kappaHLC_SIT_HV_table, ...
        s = self.new('kappa##kappaHLC_selection')
        tree = s['kappa##kappaHLC_selection$search_info_tree']
        self.assertEqual(tree.cid, 'kappa##kappaHLC_search_information_tree')
        self.assertEqual(s['kappa##kappaHLC_selection$practice'].cid,
                         'kappa##kappaHLC_selection_practice')
        self.assertEqual(repr(s['kappa##kappaHLC_selection$supervisor']), 'nil')
        co = self.m.lib.build(tree.cid)
        t = {e.name: v for e, v in zip(co.instance_slots, tree.slots)}
        self.assertEqual(t['sit_hv_table'].cid, 'kappa##kappaHLC_SIT_HV_table')


class Step3eRows(unittest.TestCase):
    """Step 3e's rows (2026-11-24): blt 9a/9b, pmi b1/b5/b6/b7, blt 50/51/
    54/55, and R != A for blt 40 and 49 (psi/kl0_opcodes.tsv), on held code
    whose source is held where one runs, else on the handler."""

    def cell(self):
        return types.SimpleNamespace(id='test', cells={}, t=types.SimpleNamespace(symbols=[]))

    def local(self, m, cid, name, regs):
        code = m.code(cid)
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        out = []
        for _ in m.solve((code, ps[(name, len(regs))].offset), regs):
            out.append(K.resolve(regs[-1]))
        return out

    def test_interrupt_brackets(self):
        # blt 9a/9b are no-ops here (no interrupts are modelled): each goes
        # on to the next cell; pimfep_message_log log/2 (the 9a at @1f,
        # then its 9b) now runs to one solution
        m = machine()
        code = self.cell()
        for op in (m.op_inhibit_interrupt, m.op_allow_interrupt):
            m.reset()
            op(code, 7, 0, 0, 0, 0)
            self.assertEqual(m.pc[1], 8)
        m.reset()
        self.assertEqual(len(K.call_class_method(m, 'pimfep##pimfep_message_log', 'log', [3])), 1)     # (bound since F6-47: it is stored)

    def test_vector_puts(self):
        # pmi b1 on held code: HLCAPRSUB.ESP:425-427 make_nest_vector(2, a, F)
        # gives F = {{a}}
        km = kappa_machine()
        km.reset()
        (f,) = self.local(km, 'kappa##kappaHLC_projection_subschema_analyzer', 'make_nest_vector',
                          [2, A('a'), K.Var()])
        self.assertEqual(repr(f), '{{a}}')
        # b5, b6, b7 on the handler: a vector of n new elements in A_A, the
        # element pointer at its first element; b7 with A != 0 or a second
        # byte refuses
        m = machine()
        code = self.cell()
        for op, a, b, c, n in ((m.op_put_vector_1, 2, 0, 0, 1), (m.op_put_vector_5, 1, 0, 0, 5),
                               (m.op_put_vector_6, 1, 0, 0, 6), (m.op_put_vector_n, 0, 0, 12, 12),
                               (m.op_put_vector_n, 1, 0, 9, 9)):
            m.reset()
            op(code, 0, a, b, c, (a << 16) | (b << 8) | c)
            t = K.deref(m.x[a])
            self.assertIsInstance(t, K.Vec)
            self.assertEqual((len(t.args), t.heap, m.S[1], m.pc[1]), (n, False, 0, 1))
            self.assertIs(m.S[0], t.args)
        for a, b in ((0, 1), (1, 1)):
            with self.assertRaises(K.Refusal):
                m.op_put_vector_n(code, 0, a, b, 7, (a << 16) | (b << 8) | 7)
        # step 3f: b7 with A != 0, the witness's cells (KP_MDM.ESP:89
        # `:set_up(DBO,OBJuser,{MS_max,...,IHN})`, nine elements into A1)
        t = km.lib.templates['kappa##kappaMDM_manager']
        cells = {c[0]: c for p in t.preds() if p.name == 'set_up' and p.arity == 2 for c in p.cells}
        self.assertEqual(cells[0xe6][3], 0xb7010009)
        self.assertEqual([cells[o][3] >> 24 for o in range(0xe7, 0xf0)], [0x43] * 9)
        # @f2: a selector cell of arity 3 (set_up/3, the send at @f1)
        self.assertEqual(cells[0xf2][1:3], (1, 3))
        self.assertEqual(K.Code(km.lib, t).sym(cells[0xf2][3]), 'set_up')

    def test_bit_operations(self):
        km = kappa_machine()
        km.reset()
        s = K.Str('')
        s.set_codes([0x0001, 0x0203, 0x7fff, 0x8000, 0x0005])
        # shift_left and or on held code: CONVERTER.ESP:41-45 get_integer
        # is (H << 16) | L of two string elements
        got = [K.call_class_method(km, 'kappa##kappa_converter', 'get_integer', [s, i, K.Var()])[0][2]
               for i in (0, 1)]
        self.assertEqual(got, [0x00010203, 0x02037fff])
        # 0x8000 << 16 is the 32-bit word 0x80000000, a negative integer
        # (P5b step 3: KL0 integers are 32-bit two's complement, kl0.py
        # _word32 and op_shift_left; it refused before)
        got = K.call_class_method(km, 'kappa##kappa_converter', 'get_integer', [s, 3, K.Var()])[0][2]
        self.assertEqual(got, 0x80000005 - (1 << 32))
        # and on held code: TERMCODE.ESP:83-89 `( and(Count,1,0),!, Result =
        # Count ; Result = Count + 1 )`, $or$9/2
        self.assertEqual([self.local(km, 'kappa##term_code', '$or$9', [n, K.Var()]) for n in (4, 5)],
                         [[4], [6]])
        # shift_right on the handler (KP_TIMER.ESP:45 `55 00 01 00`), R != X
        m = machine()
        code = self.cell()
        m.reset()
        m.x[0], m.x[1] = 0x50000, 16
        m.op_shift_right(code, 0, 0, 1, 2, 0x000102)
        self.assertEqual((m.x[2], m.x[0]), (5, 0x50000))
        m.x[0], m.x[1] = 0b1100, 0b1010
        m.op_and(code, 0, 0, 1, 2, 0)
        m.op_or(code, 0, 0, 1, 3, 0)
        self.assertEqual((m.x[2], m.x[3]), (0b1000, 0b1110))
        # P5b step 3: negatives are 32-bit words (and, or); shift_right is
        # logical; a count of 32 still refuses
        for op, x, y, want in ((m.op_shift_right, -8, 1, 0x7ffffffc), (m.op_and, -1, 1, 1),
                               (m.op_or, 1, -1, -1), (m.op_shift_left, 0x40000000, 1, -(1 << 31)),
                               # KWIC (2026-12-27): bits past 31 lost, bit 31 no bar
                               (m.op_shift_left, -(1 << 31), 1, 0), (m.op_shift_left, -65536, 1, -131072),
                               (m.op_shift_left, 0x40000001, 2, 4)):
            m.x[0], m.x[1] = x, y
            op(code, 0, 0, 1, 2, 0)
            self.assertEqual(m.x[2], want, (op, x, y))
        for op, x, y in ((m.op_shift_left, 1, 32), (m.op_and, 1 << 32, 1)):
            m.x[0], m.x[1] = x, y
            with self.assertRaises(K.Refusal):
                op(code, 0, 0, 1, 2, 0)

    def test_result_register(self):
        # R != A for divide_constant (c_grade_ex.esp:26 `49 00 0a 07`) and
        # add (p_wwin.esp:420 `40 00 01 01`): the result lands in A_R, A_A
        # keeps its value
        m = machine()
        code = self.cell()
        m.reset()
        m.x[0] = 37
        m.op_divide_constant(code, 0, 0, 10, 7, 0x000a07)
        self.assertEqual((m.x[7], m.x[0]), (3, 37))
        m.x[0], m.x[1] = 5, 9
        m.op_add(code, 0, 0, 1, 1, 0x000101)
        self.assertEqual((m.x[1], m.x[0]), (14, 5))
        # V != N for new_heap_vector (FMT_CONV.ESP:13-16 `19 02 04 00`):
        # the vector lands in A_V, A_N keeps the length
        m.x[4] = 3
        m.op_new_heap_vector(code, 0, 2, 4, 0, 0x020400)
        self.assertEqual((len(m.x[2].args), m.x[2].heap, m.x[4]), (3, True, 3))
        # step 3g: R != A for multiply_constant (p_hwin.esp:233
        # `Y=<(Height*2)`, `48 00 02 03`): A3 := A0 * 2, A0 keeps Height
        m.x[0], m.x[3] = 7, 99
        m.op_multiply_constant(code, 0, 0, 2, 3, 0x000203)
        self.assertEqual((m.x[3], m.x[0]), (14, 7))
        # the witness's cells: the two products into the temporary A3, each
        # compared with Y (A1) by not_less_than(A3, A1)
        t = machine().lib.templates['paragraph##scroll_bar_icon']
        cells = {c[0]: c for p in t.preds() if p.name == '$or$0' and p.arity == 3 for c in p.cells}
        self.assertEqual([cells[o][3] for o in (0x282, 0x283, 0x288, 0x289)],
                         [0x48000203, 0x67030100, 0x48000303, 0x67030100])
        cells = {c[0]: c for p in t.preds() if p.name == 'code' and p.arity == 4 for c in p.cells}
        self.assertEqual([cells[o][3] for o in (0x14, 0x15)], [0x27030000, 0x49000400])


class Decision6Integers(unittest.TestCase):
    """Owner decision 6 (2026-12-08, docs/pu_fast_plan.md): integers follow
    the held firmware.  A result outside [-2**31, 2**31) takes the
    exception (kl0.Trapped 'integer_overflow'); divide and divide_constant
    truncate toward zero; a zero divisor traps 'integer_zero_division'.
    MEASURED on the held syspsi words by ref/psi3/kl0_check.py --synth
    (third milestone, ref/psi3/README.md).  The edges that must NOT trap
    are tested beside the ones that must.
    Injections, OBSERVED (2026-12-08, pim-inject-run on a copy, restored
    by reversing the patch): see ref/psi3/README.md "Third milestone"."""

    LO, HI = -(1 << 31), (1 << 31) - 1

    def run2(self, op, x, y):
        m = machine()
        m.reset()
        m.x[0], m.x[1] = x, y
        getattr(m, 'op_' + op)(Step3eRows.cell(None), 0, 0, 1, 2, 0)
        return m.x[2]

    def runc(self, op, x, c):
        m = machine()
        m.reset()
        m.x[0] = x
        getattr(m, 'op_' + op)(Step3eRows.cell(None), 0, 0, c, 2, 0)
        return m.x[2]

    def traps(self, kind, f, *a):
        with self.assertRaises(K.Trapped) as cm:
            f(*a)
        self.assertEqual(cm.exception.kind, kind)
        # an uncaught exception, as Raised (census outcome 'exception')
        self.assertIsInstance(cm.exception, K.Raised)

    def test_overflow_edges(self):
        lo, hi = self.LO, self.HI
        self.assertEqual(self.run2('add', hi - 1, 1), hi)
        self.assertEqual(self.run2('add', lo, 0), lo)
        self.traps('integer_overflow', self.run2, 'add', hi, 1)
        self.traps('integer_overflow', self.run2, 'add', lo, -1)
        self.assertEqual(self.run2('subtract', lo + 1, 1), lo)
        self.traps('integer_overflow', self.run2, 'subtract', lo, 1)
        self.traps('integer_overflow', self.run2, 'subtract', 0, lo)
        self.assertEqual(self.run2('multiply', 46340, 46340), 2147395600)
        self.traps('integer_overflow', self.run2, 'multiply', 46341, 46341)
        self.assertEqual(self.run2('multiply', 1 << 30, -2), lo)
        self.traps('integer_overflow', self.run2, 'multiply', 1 << 30, 2)
        self.assertEqual(self.runc('add_constant', hi - 3, 3), hi)
        self.traps('integer_overflow', self.runc, 'add_constant', hi, 1)
        self.assertEqual(self.runc('subtract_constant', lo + 3, 3), lo)
        self.traps('integer_overflow', self.runc, 'subtract_constant', lo, 1)
        self.traps('integer_overflow', self.runc, 'multiply_constant', 0x40000000, 2)
        self.assertEqual(self.runc('multiply_constant', -0x40000000, 2), lo)

    def test_divide_truncates(self):
        # the held quotients (kl0_check --synth; second milestone's REFUSED
        # rows): -7 / 4 = -1, -10 / 3 = -3, -1 / -1 = 1, -2**31 / 4
        self.assertEqual(self.runc('divide_constant', -7, 4), -1)
        self.assertEqual(self.runc('divide_constant', -10, 3), -3)
        self.assertEqual(self.runc('divide_constant', self.LO, 4), -536870912)
        self.assertEqual(self.run2('divide', -1, -1), 1)
        self.assertEqual(self.run2('divide', 7, -2), -3)
        self.assertEqual(self.run2('divide', 0, -7), 0)
        self.assertEqual(self.run2('divide', self.LO, 1), self.LO)
        self.traps('integer_overflow', self.run2, 'divide', self.LO, -1)

    def test_zero_divisor(self):
        self.traps('integer_zero_division', self.run2, 'divide', 7, 0)
        self.traps('integer_zero_division', self.run2, 'divide', 0, 0)
        self.traps('integer_zero_division', self.runc, 'divide_constant', -7, 0)

    def test_census_outcome(self):
        # census_row reports a trap as an exception with cause 'trap'
        # a stand-in machine (machine() is shared: never patch it)
        m = types.SimpleNamespace(solve_send=lambda *a: iter([K.int32(1 << 31, 'add')]))
        r = K.census_row(m, 'paragraph##h', 'class', 'x', 1)
        self.assertEqual(r[3:5], ('exception', 'trap'))


class Step3eCensus(unittest.TestCase):
    """Step 3e's census semantics (2026-11-24): slot constants named as
    receivers, and the uncaught :raise(#undefined_method, ...)."""

    def test_slot_constant(self):
        # an integer slot's template constant is marked; arithmetic on it
        # gives plain ints; a send to it is refused with its own cause, a
        # send to any other integer as before
        m = machine()
        cid = 'paragraph##array_index_buffer'
        m.reset()
        b = K.make_instance(m, cid)
        co = m.lib.build(cid)
        size = b.slots[m.lib.slot_number(co, 'instance', 'size')]
        self.assertIsInstance(size, K.SlotConstant)
        self.assertEqual(size, 0)
        self.assertIs(type(size + 1), int)
        for recv, cause in ((size, 'receiver a slot constant'), (0, 'receiver not an object')):
            with self.assertRaises(K.Refusal) as e:
                m.dispatch(recv, 'put', 2)
            self.assertEqual(e.exception.cause, cause)

    def test_uncaught_exception(self):
        # scsi_low_if's class reset/1 raises unless overridden: cmt does not
        # override it, so the send ends in an uncaught exception whose
        # information is {Class, undefined_method, Class, {Method, Args, _}}
        m = machine()
        m.reset()
        with self.assertRaises(K.Raised) as e:
            K.call_class_method(m, 'pimscsi##cmt', 'reset', [])
        info = e.exception.info
        self.assertEqual(repr(info.args[1]), 'undefined_method')
        self.assertEqual(repr(info.args[3].args[0]), 'reset')
        rows = K.census_of(m, ['pimscsi##cmt'])
        out = dict((r[2], r[3]) for r in rows if r[1] == 'class')
        self.assertEqual((out['reset/1'], out['initialize/1']), ('exception', 'exception'))


class Step3gSwitches(unittest.TestCase):
    """pmi c6 switch_on_term, ce switch_on_vector, c3 retry, c1 trust, ff
    jump and the cd03/cd04 tables (step 3g), on held code beside its
    held source.  Each first-argument type is run, and the clauses it
    reaches are the ones the source says can match."""

    def run_local(self, m, cid, name, n, off, args):
        code = m.code(cid)
        (p,) = [p for p in m.lib.templates[cid].locals if (p.name, p.arity, p.offset) == (name, n, off)]
        m.reset()
        return [[K.resolve(a) for a in args] for _ in m.solve((code, p.offset), args)]

    def test_get_bfs_list_only(self):
        # RDMSOPE.ESP:285-291 `get_BFS_list_only([],[]):-!;
        # get_BFS_list_only([{_,Buffer_string}|Info_list],[Buffer_string|
        # BFS_list]):-!, ...; get_BFS_list_only(end,end);`, compiled into
        # kappaRDM_manager @6b7 (c6, cc [], cc end, fe, ff, e4 chain)
        m = kappa_machine()
        cid = 'kappa##kappaRDM_manager'
        run = lambda a0: self.run_local(m, cid, 'get_BFS_list_only', 2, 0x6b7, [a0, K.Var()])  # noqa: E731
        self.assertEqual(repr(run(K.NIL)), '[[[], []]]')
        self.assertEqual(repr(run(A('end'))), '[[end, end]]')
        self.assertEqual(run(A('foo')), [])            # atom, no clause: the cc chain's fe
        self.assertEqual(run(K.Vec([A('a')])), [])     # vector: ff to fe
        self.assertEqual(repr(run(K.Var())), '[[[], []]]')   # the e4 chain, clause 1 cuts
        # a list reaches clause 2 (@6c5 2b, past its e2).  Until step 3i it
        # stopped at the unrowed pmi 3b @6c9; now 3b and the recursive
        # pmi 6c @6cd (to this c6) run it to the end
        self.assertEqual(repr(run(K.Cons(K.Vec([1, A('s1')]), K.NIL))), '[[[{1,s1}], [s1]]]')
        two = K.Cons(K.Vec([1, A('s1')]), K.Cons(K.Vec([2, A('s2')]), A('end')))
        self.assertEqual(repr(run(two)), '[[[{1,s1},{2,s2}|end], [s1,s2|end]]]')
        # an integer takes the atom path (decision F6-6): the cc chain's fe
        self.assertEqual(run(5), [])
        for x in (K.Str('ab'),):
            with self.assertRaises(K.Refusal) as e:
                run(x)
            self.assertEqual(e.exception.cause, 'operand')
            self.assertIn('pmi c6 on', str(e.exception))

    def test_get_tap_type(self):
        # a `cc` chain on ce's register: kappa2 KP_MDMSCT.ESP:316-321
        # `get_tap_type(primitive,tap_primitive):-!; ...
        # get_tap_type(primitive(table),tap_primitive_table):-!;
        # get_tap_type(table(id),tap_table_id):-!; ...`, compiled into
        # kappaMDM_schema_table @1c2: c6, ce 00 02 @1ce, `cc 02 ..
        # primitive/2` -> @1e5, `cc 02 .. table/2` -> @1e9, fe
        m = kappa_machine()
        cid = 'kappa##kappaMDM_schema_table'

        def run(a0):
            return [repr(r[1]) for r in self.run_local(m, cid, 'get_tap_type', 2, 0x1c2, [a0, K.Var()])]
        self.assertEqual(run(A('primitive')), ['tap_primitive'])
        self.assertEqual(run(K.Vec([A('primitive'), A('table')])), ['tap_primitive_table'])
        self.assertEqual(run(K.Vec([A('table'), A('id')])), ['tap_table_id'])
        self.assertEqual(run(K.Vec([A('table'), A('x')])), [])
        self.assertEqual(run(K.Vec([A('foo'), 1])), [])
        # N counts: a 3-vector's key primitive/3 is not primitive/2
        self.assertEqual(run(K.Vec([A('primitive'), A('table'), A('z')])), [])

    def test_make_com(self):
        # p_MAIN.esp:479-689: twenty atom clauses (cd00 @471), seventeen
        # 3-vector clauses (ce @4bb, cd03 @4bd, the c3 chain @501, ff @512),
        # then two `make_com(Mes,code(window,Com),VS)` catch-alls (:663, :689)
        m = machine()
        cid = 'paragraph##view_selector'

        def first(a0):
            out = []
            code = m.code(cid)
            (p,) = [p for p in m.lib.templates[cid].locals if (p.name, p.arity) == ('make_com', 3)]
            m.reset()
            args = [a0, K.Var(), K.Var()]
            for _ in m.solve((code, p.offset), args):
                out.append([K.resolve(a) for a in args[:2]])
                break
            return repr(out)
        self.assertEqual(first(A('exit')), '[[exit, {code,exit,nil}]]')           # :479
        self.assertEqual(first(K.Vec([A('kill'), 1, 2])), '[[{kill,1,2}, {code,window,{kill,1,2}}]]')  # :579
        # element 0 unbound: the c3 chain, kill first in source order
        self.assertEqual(first(K.Vec([K.Var(), 1, 2])), '[[{kill,1,2}, {code,window,{kill,1,2}}]]')
        # an atom with no clause: the table misses to the catch-alls, whose
        # `Mes={Code,Wid,Gid}` fails
        self.assertEqual(first(A('zzz')), '[]')
        # a 3-vector with no clause: the catch-all :663 runs its body,
        # check_when_where(VS,Gid) on the unbound VS
        with self.assertRaises(K.Refusal) as e:
            first(K.Vec([A('zzz'), 1, 2]))
        self.assertEqual(e.exception.cause, 'unbound receiver')

    def test_receiver_send(self):
        # receiver.esp:38-686 (paragraph##receiver send/3 @11c: c6, cc
        # read_code, ff, ce 00 04, the cd04 table keyed Name/N)
        m = machine()
        cid = 'paragraph##receiver'
        co = m.lib.build(cid)

        def send3(msg):
            m.reset()
            o = K.Instance(cid, [K.Var() for _ in co.instance_slots])
            res = K.Var()
            for _ in m.solve_send(o, 'send', [msg, res, o]):
                sl = {e.name.split('$')[-1]: K.resolve(v) for e, v in zip(co.instance_slots, o.slots)}
                return repr(K.resolve(res)), sl
            return None, None
        r, sl = send3(K.Vec([A('goal_name'), K.Str('g')]))      # :54
        self.assertEqual((r, repr(sl['goal_name'])), ("string#'normal'", "string#'g'"))
        r, sl = send3(K.Vec([A('view_mode'), A('act')]))         # :46
        self.assertEqual((r, sl['view_mode'], sl['view']), ("string#'normal'", A('act'), A('pe_view')))
        r, sl = send3(K.Vec([A('view_mode'), A('other')]))       # :50, after :46 fails
        self.assertEqual((r, sl['view_mode'], isinstance(sl['view'], K.Var)), ("string#'normal'", A('other'), True))
        # the catch-all :686 for a vector key not in the table, an atom
        # other than read_code (ff), and a list (c6 lo16)
        for msg in (K.Vec([A('foo'), 1, 2]), A('zzz'), K.Cons(1, K.NIL)):
            self.assertEqual(send3(msg)[0], "string#'abnormal'", msg)
        # unbound, and element 0 unbound: both reach clause 1, color(Code)
        # (:38), whose first goal is a SIMPOS send
        for msg in (K.Var(), K.Vec([K.Var(), A('act')])):
            with self.assertRaises(K.Refusal) as e:
                send3(msg)
            self.assertIn('get_plane_count', str(e.exception), msg)
        # N counts element 0: the table's three init keys, by the handlers
        code = m.code(cid)
        for vec, want in (([A('init'), A('pe_view'), 1, 2], 0x219), ([A('init'), A('htree_view')], 0x21d),
                          ([A('init'), A('htree_view'), 1, 2, 3], 0x21f)):
            m.reset()
            m.x[0] = K.Vec(vec)
            c = code.cells[0x124]
            m.op_switch_on_vector(code, 0x124, 0, 4, 0, c[3])
            self.assertEqual((m.pc[1], m.x[4]), (0x126, K.Functor('init', len(vec))))
            m.op_hash_constant(code, 0x126, code.cells[0x126])
            self.assertEqual(m.pc[1], want, vec)
        # an integer takes the atom path (decision F6-6): the catch-all
        self.assertEqual(send3(7)[0], "string#'abnormal'")
        # a 2-vector whose element 0 is an integer gives the key 2 (decision
        # F6-10): not in the table, so the catch-all
        self.assertEqual(send3(K.Vec([3, 4]))[0], "string#'abnormal'")
        # what the handlers refuse (before F6-10, K.Vec([3, 4]))
        for msg in (K.Vec([K.ClassRef('simpos##process'), 4]),):
            with self.assertRaises(K.Refusal) as e:
                send3(msg)
            self.assertEqual(e.exception.cause, 'operand', msg)
        fake = types.SimpleNamespace(id='test', cells={1: (1, 0, 0, 5), 2: (2, 0, 0, 0x60000b)})
        with self.assertRaises(K.Refusal):
            m.op_switch_on_term(fake, 0, 0, 0, 0x1a, 0xc600001a)
        with self.assertRaises(K.Refusal):
            m.op_jump(fake, 0, 1, 0, 2, 0xff010002)


class Step3hRows(unittest.TestCase):
    """pmi 34 and 35 (get_vector_4, get_vector_5), step 3h, run end to end
    on paragraph##receiver send/3, beside receiver.esp:669-681."""

    def send3(self, msg):
        """:send(Obj, Msg, Res) on a receiver whose slots are unbound:
        each init clause's body sends to Obj!d_map, unbound, so it refuses
        there with the body's message in A0 (or Res is returned)."""
        m = machine()
        cid = 'paragraph##receiver'
        co = m.lib.build(cid)
        m.reset()
        o = K.Instance(cid, [K.Var() for _ in co.instance_slots])
        res = K.Var()
        try:
            for _ in m.solve_send(o, 'send', [msg, res, o]):
                return 'result', repr(K.resolve(res))
            return 'failure', None
        except K.Refusal as e:
            return e.cause, repr(K.resolve(m.x[0]))

    def test_get_vector_4(self):
        # :669, :672, :675 `:send(Obj,init(V,PE,Wid),Res):-!, :send(Obj!d_map,
        # init(V,PE,Wid),Res)`: @b2f, @b3f, @b4f `34 00` read the head's
        # 4-vector; the body's `b4 00` rebuilds it
        for view in ('pe_view', 'overall_stack_view', 'stack_view'):
            self.assertEqual(self.send3(K.Vec([A('init'), A(view), 5, 6])),
                             ('unbound receiver', '{init,%s,5,6}' % view))
        # a view no clause names: the init/4 chain fails through, and the
        # catch-all :686 answers "abnormal"
        self.assertEqual(self.send3(K.Vec([A('init'), A('zzz_view'), 5, 6])),
                         ('result', "string#'abnormal'"))

    def test_get_vector_5(self):
        # :680 `:send(Obj,init(htree_view,{Id,Nid},Depth,Wid),Res)`: @b67 `35
        # 00`, then `32 00` on the {Id,Nid} it put in X0
        self.assertEqual(self.send3(K.Vec([A('init'), A('htree_view'), K.Vec([1, 2]), 3, 4])),
                         ('unbound receiver', '{init,htree_view,{1,2},3,4}'))
        # element 2 not a 2-vector: 32 fails, so does the clause
        self.assertEqual(self.send3(K.Vec([A('init'), A('htree_view'), 7, 3, 4])),
                         ('result', "string#'abnormal'"))

    def run_or(self, cid, name, args):
        m = machine()
        code = m.code(cid)
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}
        try:
            n = sum(1 for _ in m.solve((code, ps[(name, len(args))].offset), args))
            return n, [K.resolve(a) for a in args]
        except K.Refusal as e:
            return e.cause, e.detail.split(' (')[0]

    def test_if_integer(self):
        # blt e1 (step 3h): integer/1 as a test-and-branch.
        # what_manipulator $or$3/2 (p_what.esp:87-89 `(Code==exit,!;
        # integer(Code),!,:select(W,Code); Code==previous_page,!,
        # :previous_page(W); ...`), W unbound: an integer goes on to select/2
        # (@53b), anything else jumps to @53d, the previous_page test
        cid = 'paragraph##what_manipulator'
        self.assertEqual(self.run_or(cid, '$or$3', [A('exit'), K.Var()])[0], 1)
        self.assertEqual(self.run_or(cid, '$or$3', [5, K.Var()]),
                         ('unbound receiver', 'send select/2 to an unbound receiver'))
        self.assertEqual(self.run_or(cid, '$or$3', [A('previous_page'), K.Var()]),
                         ('unbound receiver', 'send previous_page/1 to an unbound receiver'))
        # an unbound Code is not an integer: e1 jumps, and it does not
        # reach select/2
        self.assertNotEqual(self.run_or(cid, '$or$3', [K.Var(), K.Var()])[1:],
                            ('send select/2 to an unbound receiver',))
        # A != 0: view_selector $or$11/5 (p_MAIN.esp:723 `(integer(N),
        # N>Max,!,F1=1,N1=Max;F1=F,N1=N)`, registers F, N, F1, Max, N1): a
        # non-integer N takes F1=F, N1=N (@a2e-a2f); an integer goes on
        # to blt f4 (N>Max; unrowed until step 3m): 3 > 9 is false, so
        # F1=F, N1=N; 12 > 9 gives F1=1, N1=Max
        cid = 'paragraph##view_selector'
        n, r = self.run_or(cid, '$or$11', [A('f'), A('t'), K.Var(), 9, K.Var()])
        self.assertEqual((n, r[2], r[4]), (1, A('f'), A('t')))
        n, r = self.run_or(cid, '$or$11', [A('f'), 3, K.Var(), 9, K.Var()])
        self.assertEqual((n, r[2], r[4]), (1, A('f'), 3))
        n, r = self.run_or(cid, '$or$11', [A('f'), 12, K.Var(), 9, K.Var()])
        self.assertEqual((n, r[2], r[4]), (1, 1, 9))
        m = machine()
        fake = types.SimpleNamespace(id='test', cells={})
        with self.assertRaises(K.Refusal):
            m.op_if_integer(fake, 0, 0, 1, 3, 0)

    def test_nonzero_bytes_refused(self):
        m = machine()
        fake = types.SimpleNamespace(id='test', cells={})
        for op, k in ((m.op_get_vector_4, 4), (m.op_get_vector_5, 5)):
            m.reset()
            m.x[0] = K.Vec([K.Var() for _ in range(k)])
            with self.assertRaises(K.Refusal) as e:
                op(fake, 0, 0, 1, 0, 0)
            self.assertEqual(e.exception.cause, 'operand')
            # A != 0 (receiver set_pred_pool/2 @11d0 `34 01`, h draw_string/6
            # @13d `35 01`): the register named is read
            m.reset()
            m.x[1] = K.Vec([K.Var() for _ in range(k)])
            op(fake, 0, 1, 0, 0, 0)
            self.assertEqual(m.pc, (fake, 1))


class Step3iRows(unittest.TestCase):
    """pmi 3b get_val_var_list and pmi 6c execute_local_switch (step 3i),
    on kappa##kappa_loader local append/3 @90 beside its held source,
    kappa2 utility/tool/LOADER.ESP:118-126:
        append([],[],[]):-!;
        append([],[O|Ol],[O|C]):-!, append([],Ol,C);
        append([D|Dl],O,[D|C]):- append(Dl,O,C);
    Each answer below is the one the source gives."""

    def append(self, *args):
        m = kappa_machine()
        cid = 'kappa##kappa_loader'
        (p,) = [p for p in m.lib.templates[cid].locals if (p.name, p.arity, p.offset) == ('append', 3, 0x90)]
        m.reset()
        return [repr([K.resolve(a) for a in args]) for _ in m.solve((m.code(cid), p.offset), list(args))]

    @staticmethod
    def lst(*xs):
        t = K.NIL
        for x in reversed(xs):
            t = K.Cons(x, t)
        return t

    def test_append(self):
        L, a, b, c = self.lst, A('a'), A('b'), A('c')
        self.assertEqual(self.append(K.NIL, K.NIL, K.Var()), ['[[], [], []]'])
        # clause 3 twice through 6c @94 (c9 list target), then clause 2's
        # 6c @a3 (c9 const target) and clause 1
        self.assertEqual(self.append(L(a, b), L(c), K.Var()), ['[[a,b], [c], [a,b,c]]'])
        self.assertEqual(self.append(K.NIL, L(a, b), K.Var()), ['[[], [a,b], [a,b]]'])
        # 3b unifies the car with X_H: a wrong third argument fails
        self.assertEqual(self.append(L(a), L(b), L(a, b)), ['[[a], [b], [a,b]]'])
        self.assertEqual(self.append(L(a), L(b), L(a, c)), [])
        self.assertEqual(self.append(L(b), L(b), L(a, b)), [])
        # an unbound first argument takes the c9's unbound target (e5 chain)
        self.assertEqual(self.append(K.Var(), K.NIL, L(a)), ['[[a], [], [a]]'])
        self.assertEqual(self.append(A('x'), K.NIL, K.Var()), [])

    def test_atom(self):
        # blt e0 (if_atom) and blt 00 (atom/1), step 3i, on paragraph code
        # beside its source; Step3hRows.run_or runs a local predicate
        run = Step3hRows('test_if_integer').run_or
        sym = 'send simpos##symbolizer:'
        # as_pred.esp:419 `( atom(Atom),! ; integer(Atom),!)`: e0 @1009
        cid = 'paragraph##as_draw_predicate'
        for x, n in ((A('a'), 1), (K.NIL, 1), (5, 1), (K.Str('ab'), 0), (K.Var(), 0)):
            self.assertEqual(run(cid, '$or$26', [x])[0], n, x)
        # as_pred.esp:421-422: an atom goes to get_atom_string/3, an integer
        # to get_number_string/3, anything else fails.  MENDELS window
        # mixins (2026-11-27): get_atom_string/3 is a kl0 model, so the
        # atom's string comes back (it was refused as SIMPOS before)
        self.assertEqual(run(cid, '$or$27', [A('a'), K.Var()]), (1, [A('a'), K.Str('a')]))
        self.assertEqual(run(cid, '$or$27', [5, K.Var()]), ('simpos', sym + 'get_number_string/3'))
        self.assertEqual(run(cid, '$or$27', [K.Str('ab'), K.Var()])[0], 0)
        # g_window.esp:146-149: e1 then blt 00 @709 on the same register
        cid = 'paragraph##g_window'
        self.assertEqual(run(cid, '$or$12', [A('a'), K.Var()]), (1, [A('a'), K.Str('a')]))
        self.assertEqual(run(cid, '$or$12', [5, K.Var()]), ('simpos', sym + 'get_number_string/3'))
        self.assertEqual(run(cid, '$or$12', [K.Str('ab'), K.Var()])[0], 0)
        # X != 0 (bar2_h.esp:135 @574 `00 02`): the register named is read
        m = machine()
        fake = types.SimpleNamespace(id='test', cells={})
        m.reset()
        m.x[0], m.x[2] = 5, A('x_name_value')
        m.op_atom(fake, 0, 2, 0, 0, 0)
        self.assertEqual(m.pc, (fake, 1))
        with self.assertRaises(K.Refusal):
            m.op_if_atom(fake, 0, 0, 1, 3, 0)

    def test_switch_on_vector_else(self):
        # pmi c8 (step 3i) on kappaHLC_SIT_taker optimum_set_left_set/7 @234
        # (HLCSESITTK.ESP:408-424: clause 1 `@anb`, clause 2 `_`), and the
        # 6c calls into the c8s of BCMGETREC.ESP:124-160 (both clauses a
        # vector), each first-argument type
        m = kappa_machine()

        def at(cid, off, x, op):
            code = m.code(cid)
            w = code.cells[off][3]
            m.reset()
            m.x[0] = x
            op(code, off, (w >> 16) & 255, (w >> 8) & 255, w & 255, w)
            return m.pc[1]
        cid = 'kappa##kappaHLC_SIT_taker'
        sw = m.op_switch_on_vector_else
        self.assertEqual(at(cid, 0x234, K.Var(), sw), 0x23d)                  # e4, both clauses
        self.assertEqual(at(cid, 0x234, K.Vec([A('@'), A('anb')]), sw), 0x236)  # ce
        for x in (A('foo'), 3, K.Cons(A('a'), K.NIL), K.Str('s')):
            self.assertEqual(at(cid, 0x234, x, sw), 0x250, x)                # clause 2
        cid = 'kappa##kappaBCM_get_primitive_record'
        ex = m.op_execute_local_switch
        for off, chain, fail in ((0x5d, 0x135, 0x17c), (0x54, 0x19e, 0x1c6)):
            self.assertEqual(at(cid, off, K.Var(), ex), chain)
            self.assertEqual(at(cid, off, K.Vec([A('t'), 1]), ex), chain)
            self.assertEqual(at(cid, off, A('foo'), ex), fail)
            self.assertEqual(at(cid, off, K.Cons(A('a'), K.NIL), ex), fail)
        with self.assertRaises(K.Refusal):
            sw(types.SimpleNamespace(id='test', cells={1: (0, 0x00, 0, 3)}), 0, 1, 0, 5, 0xc8010005)
        # a non-zero high half in W (no held use) refuses
        m.reset()
        m.x[0] = K.Var()
        with self.assertRaises(K.Refusal):
            sw(types.SimpleNamespace(id='test', cells={1: (0, 0x00, 0, 0x00010003)}), 0, 0, 0, 5, 0xc8000005)

    def test_new_stack_vector(self):
        # blt 1a (step 3i): kappa2 user_if/pb/mcd.esp:112-116 make_term/5
        # (pb_siki_make_cond @a3): new_stack_vector(Cond,3), then each
        # element unified with a constant or an argument; the last clause
        # (no cut in the source) gives Flag = 1
        m = kappa_machine()
        cid = 'kappa##pb_siki_make_cond'
        (p,) = [p for p in m.lib.templates[cid].locals if p.offset == 0xa3]

        def run(op):
            args = [A(op), A('age'), 30, K.Var(), K.Var()]
            m.reset()
            return [repr([K.resolve(a) for a in args][3:]) for _ in m.solve((m.code(cid), p.offset), args)]
        r = run('=')
        self.assertEqual((len(r), r[0]), (2, '[{=,age,30}, 0]'))
        self.assertTrue(r[1].startswith('[_G') and r[1].endswith(', 1]'), r[1])
        self.assertEqual(run('<')[0], '[{<,age,30}, 0]')
        self.assertEqual(len(run('foo')), 1)
        # V != N (KP_BFMOM.ESP:181-185 @93 `1a 02 00 00`): size in A0, vector to A2
        fake = types.SimpleNamespace(id='test', cells={})
        m.reset()
        m.x[0] = 21
        m.op_new_stack_vector(fake, 0, 2, 0, 0, 0)
        v = K.deref(m.x[2])
        self.assertEqual(len(v.args), 21)
        self.assertTrue(all(isinstance(K.deref(e), K.Var) for e in v.args))
        self.assertEqual(m.x[0], 21)
        with self.assertRaises(K.Refusal):
            m.op_new_stack_vector(fake, 0, 2, 0, 1, 0)

    def test_list_to_vector(self):
        # blt 6f (step 3k): list_to_vector(L, ^V, ^Tail), on held code.
        # kappaRDO_check check_list/1 @a4 (ROCHECK.ESP:119-121
        # `list_to_vector(List,_,Tail), Tail == []`): a proper list passes;
        # an improper one fails (its Tail is the terminator: INFERENCE)
        # Injections, observed (2026-11-25; from a backup, restored by
        # copy, cmp clean): K1 V and Tail swapped: this test FAIL (and
        # test_espc test_step3g_stream_see, test_step3k_b4 ERROR); K2 a
        # heap vector instead of a stack vector: this test FAIL, nothing
        # else in either file.
        m = kappa_machine()
        cid = 'kappa##kappaRDO_check'
        (p,) = [p for p in m.lib.templates[cid].locals if p.offset == 0xa4]

        def lst(*xs, tail=K.NIL):
            out = tail
            for x in reversed(xs):
                out = K.Cons(x, out)
            return out

        def ok(arg):
            m.reset()
            return len(list(m.solve((m.code(cid), p.offset), [arg])))
        self.assertEqual(ok(lst(A('a'), 1, A('b'))), 1)
        self.assertEqual(ok(lst(A('a'), tail=A('z'))), 0)
        self.assertEqual(ok(lst(A('a'), tail=K.Var())), 0)
        # kappaHLC_ext_selection delete_temp/1 @720-723 (HLCEXTSEL.ESP:
        # 170-173): the vector goes to stack_vector/2, so it is a stack
        # vector; with distinct registers as KP_UPTACC $or$9/2 @6eb `6f 01
        # 02 00`: L from A1, V to A2, Tail to A0
        fake = types.SimpleNamespace(id='test', cells={})
        m.reset()
        e = K.Var()
        m.x[1] = lst(A('x'), e, 7, tail=A('t'))
        m.op_list_to_vector(fake, 0, 1, 2, 0, 0)
        v = K.deref(m.x[2])
        self.assertIsInstance(v, K.Vec)
        self.assertFalse(v.heap)
        self.assertEqual([K.resolve(a) for a in v.args][0::2], [A('x'), 7])
        # the elements are the list's own terms (INFERENCE, KP_UPTACC
        # set_old_value_info binds through the vector)
        self.assertIs(v.args[1], e)
        self.assertEqual(K.deref(m.x[0]), A('t'))
        m.op_stack_vector(fake, 0, 2, 3, 0, 0)
        self.assertEqual(m.x[3], 3)
        # Tail of a proper list is []; an unbound L refuses
        m.x[0] = lst(1, 2)
        m.op_list_to_vector(fake, 0, 0, 0, 1, 0)
        self.assertEqual((len(K.deref(m.x[0]).args), K.deref(m.x[1])), (2, K.NIL))
        m.x[0] = K.Var()
        with self.assertRaises(K.Refusal):
            m.op_list_to_vector(fake, 0, 0, 0, 1, 0)

    def test_on_backtrack(self):
        # blt 89, 8e (Kappa-II, 2026-12-27), on the witness operands of
        # kappaLUU_as_kappa_interface @2a5 `89 00 01 00' and @2ac `8e 00
        # 00 00' (KNOWN-PLAINTEXT LUUKPIF.ESP:95-97): the goal of a point
        # backtracked past is woken with the values its variables had
        # there, before the alternative; one reset is not (INFERENCE).
        # Injection, observed (2026-12-27): held_now not used, the
        # vector kept as it is: this test FAIL, nothing else in test_kl0
        m = machine()
        # (a real code object: the native engine takes no other alternative)
        fake = K.Syn('test', [('fail',)] * 10)
        ref = K.CodeRef(fake, 0x74)
        for reset in (False, True):
            m.reset()
            kp = K.Var()                # older than the choice point
            m.trail, m.stack = [], []
            m.stack.append(K.Choice((fake, 9), m))
            m.bind(kp, A('kappa'))
            m.x[0], m.x[1] = ref, K.Vec([kp, K.Cons(A('gene'), K.NIL)])
            m.op_on_backtrack(fake, 0, 0, 1, 0, 0)
            if reset:
                m.op_reset_on_backtrack(fake, 0, 0, 0, 0, 0)
            m.fail()
            self.assertEqual(m.pc, (fake, 9))
            self.assertIsInstance(K.deref(kp), K.Var)       # the binding is undone
            self.assertEqual([(g, repr(a)) for g, a in m.wake or []],
                             [] if reset else [(ref, repr(K.Vec([A('kappa'), K.Cons(A('gene'), K.NIL)])))])
        m.reset()
        m.x[0] = 5
        with self.assertRaises(K.Refusal):
            m.op_reset_on_backtrack(fake, 0, 0, 0, 0, 0)

    def test_pcb(self):
        # blt 90 pcb(N, I, ^V) (step 3k): operands KNOWN-PLAINTEXT from
        # kappa2 LUUTIME.ESP:107 (kappaLUU_timer start_timer/2 @59-5d);
        # the value read is what blt 94 wrote (INFERENCE).  Run on the held
        # pimmcsp##pseudo_pe_process pcb_entry/4 @7b-84: PE number ->
        # context number through the class slot pe_number_table (OURS
        # contents here), index < 32, then blt 90.
        # Injections, observed (2026-11-25; from a backup, restored by
        # copy, cmp clean): K16 N and I swapped, unwritten words read 0:
        # this test FAIL, nothing else in test_kl0 or test_espc; K17 no
        # refusal for a word never written: this test ERROR (KeyError),
        # nothing else.  All three censuses re-run row by row: no row
        # changes (blt 90 is reached by no census row).
        m = machine()
        cid = 'pimmcsp##pseudo_pe_process'
        m.set_slot(K.ClassRef(cid), 'pe_number_table', K.Vec([5, 6, 7], heap=True))
        m.pcb = {(6, 24): 0, (6, 12): A('nil')}

        def read(pe, i):
            m.reset()
            v = K.Var()
            return [K.deref(v) for _ in m.solve((m.code(cid), 0x7b), [pe, i, v, K.ClassRef(cid)])]
        self.assertEqual(read(1, 24), [0])
        self.assertEqual(read(1, 12), [A('nil')])
        # index 32 fails the held check before the opcode
        self.assertEqual(read(1, 32), [])
        # a word never written refuses (the hardware words are not modelled)
        with self.assertRaises(K.Refusal):
            read(0, 3)
        # byte 1 N, byte 2 I, byte 3 V, as kappa's `90 00 01 00`
        fake = types.SimpleNamespace(id='test', cells={})
        m.x[2], m.x[1] = 6, 24
        m.op_pcb(fake, 0, 2, 1, 0, 0)
        self.assertEqual(m.x[0], 0)

    def test_heap_vector(self):
        # blt 05 heap_vector(V, ^N) (step 3i): KPEXTENT.ESP:109-120, on the
        # cells of check_last/1 @1d4 `05 00 00 00` and get_address/3 @19c
        # `05 01 02 00`; a heap vector answers its length, a stack vector,
        # an atom or an unbound variable fails (as blt 06 the reverse)
        m = kappa_machine()
        code = m.code('kappa##kappaFLM_extent_manager')
        hv = K.Vec([A('x'), A('end_of_extent')], heap=True)

        def at(off, reg, x):
            w = code.cells[off][3]
            m.reset()
            m.x[reg] = x
            m.handlers[('blt', '05')](code, off, (w >> 16) & 255, (w >> 8) & 255, w & 255, w)
            return m.pc
        self.assertEqual(at(0x1d4, 0, hv), (code, 0x1d5))
        self.assertEqual(m.x[0], 2)
        self.assertEqual(at(0x19c, 1, hv), (code, 0x19d))
        self.assertEqual(m.x[2], 2)
        for x in (K.Vec([A('x')]), A('a'), K.Var()):
            self.assertNotEqual(at(0x19c, 1, x), (code, 0x19d), x)
        with self.assertRaises(K.Refusal):
            m.op_heap_vector(types.SimpleNamespace(id='test', cells={}), 0, 1, 2, 1, 0)

    def test_switch_on_list_nil(self):
        # pmi c9's first target is [] only (step 3i): fts##post_cts local
        # post_cts_list/1 @5b (utter source/FTS/cts_post.esp:18-21
        # `post_cts_list([]):- !; post_cts_list([Tree|TRest]):- ...`) sends
        # [] to @66 `d2`, past the clause's get_nil @65.  A non-nil atom or
        # an integer must fail, as the source does
        lib = K.LB.Librarian()
        lib.load_held(pkgs=['fts'])
        m = K.Machine(lib)
        cid = 'fts##post_cts'
        (p,) = [p for p in lib.templates[cid].locals if (p.name, p.offset) == ('post_cts_list', 0x5b)]

        def n(x):
            m.reset()
            return sum(1 for _ in m.solve((m.code(cid), p.offset), [x]))
        self.assertEqual([n(x) for x in (K.NIL, A('foo'), 5, K.Str('s'))], [1, 0, 0, 0])
        self.assertEqual(n(K.Var()), 1)    # the try chain, clause 1 ([]) cuts

    def test_other_entries_refused(self):
        # a 6c whose entry is not a c9 or a c6 00 00 00, and a 6c whose
        # targets differ from its entry's (MEASURED: 297 and 183 held uses)
        m = machine()
        for e, w in ((0xc7000000, 0), (0xc9000005, 0x00170015)):
            code = types.SimpleNamespace(id='test', cells={
                0: (0, 0x20, 0, e), 1: (0, 0x00, 0, w),
                4: (0, 0x20, 0, 0x6c000000), 5: (0, 0x00, 0, 0xfffa0012), 6: (0, 0x00, 0, 0x000ffffb)})
            m.reset()
            m.x[0] = K.NIL
            with self.assertRaises(K.Refusal) as r:
                m.op_execute_local_switch(code, 4, 0, 0, 0, 0x6c000000)
            self.assertEqual(r.exception.cause, 'operand')


class Step3mRows(unittest.TestCase):
    """blt f4, f5 and pmi a8 (step 3m) on paragraph##h set_x_unit0/2
    @208 beside its held source h.esp:78-140 (`0=<X_Max, 100>=X_Max,!,
    X_Unit=10; 100<X_Max, 200>=X_Max,!, X_Unit=20; ...; 20000<X_Max,
    50000>=X_Max,!, X_Unit=5000; 50000<X_Max, 100000>=X_Max,!,
    X_Unit=10000; ...`).  Each boundary takes the clause the source
    says.  Injections, observed (2026-11-25, from a backup of kl0.py,
    restored by copy, cmp clean): see psi/readme/boot_route.md "Step 3m" (C8, C11,
    C15)."""

    def unit(self, x):
        m = machine()
        cid = 'paragraph##h'
        (p,) = [p for p in m.lib.templates[cid].locals if (p.name, p.arity) == ('set_x_unit0', 2)]
        m.reset()
        out = K.Var()
        for _ in m.solve((m.code(cid), p.offset), [x, out]):
            return K.resolve(out)
        return 'fail'

    def test_set_x_unit0(self):
        # f5 (>=) at the boundary: 100 is clause 1's, 200 clause 2's
        self.assertEqual([self.unit(x) for x in (0, 100, 101, 200, 201)], [10, 10, 20, 20, 50])
        # pmi a8: 50000 and 100000 are word constants (a7 holds 16 bits)
        self.assertEqual([self.unit(x) for x in (40000, 50000, 50001, 100000, 100001)],
                         [5000, 5000, 10000, 10000, 20000])
        # below the first clause no clause matches
        self.assertEqual(self.unit(-1), 'fail')

    @staticmethod
    def branch(op, x, y, c=3):
        """blt f4 / f5 on a bare machine: 'on', 'jump' or the Refusal's cause"""
        m = K.Machine.__new__(K.Machine)
        m.x = {0: x, 1: y}
        went = []
        m.nxt = lambda code, off, k=1: went.append('on')
        m.pc = None
        try:
            getattr(m, op)(None, 0, 0, 1, c, 0)
        except K.Refusal as e:
            return e.cause
        return went[0] if went else ('jump' if m.pc == (None, 2 + c) else m.pc)

    def test_f4_f5_compare_as_66_67(self):
        # F6 seventh milestone: the held jmpULET / jmpILET non-integer arms
        # are LESST's / noLESST's word for word (ref/psi3 kl0_check --cmp),
        # so f4 / f5 compare as blt 66 / 67: two floats by value (utter's
        # fts##estimate @359, 5.0 < 4.0), an integer below a float, an
        # unbound operand the less; two unbound refuse.  Injections
        # (OBSERVED 2026-12-11, python3 tools/inject_run.py
        # tools/injections/kl0_f4_floats.json, 3 of 3 caught): f4 back on
        # _int: this test and test_utter test_repair_stop (and
        # test_repair_output since the F6 eighth milestone's longer route,
        # re-observed 2026-12-11); f5 back on _int:
        # this test and test_census (scroll_bar_icon code/4 refused again);
        # f4 on floats reversed: this test, test_repair_output, _stop
        f = K.Flt.of
        lt, nlt = 'op_if_less_than', 'op_if_not_less_than'
        self.assertEqual([self.branch(lt, f(5.0), f(4.0)), self.branch(lt, f(4.0), f(5.0)),
                          self.branch(lt, f(-2.0), f(-1.0)), self.branch(lt, 3, f(-1.0)),
                          self.branch(lt, K.Var(), 3), self.branch(lt, 2, 3)],
                         ['jump', 'on', 'on', 'on', 'on', 'on'])
        self.assertEqual([self.branch(nlt, f(5.0), f(4.0)), self.branch(nlt, f(4.0), f(5.0)),
                          self.branch(nlt, 3, K.Var()), self.branch(nlt, 2, 3)],
                         ['on', 'jump', 'on', 'jump'])
        self.assertEqual(self.branch(lt, K.Var(), K.Var()), 'unbound argument')

    def test_if_less_than_strict(self):
        # blt f4 strict: view_selector $or$11/5 (p_MAIN.esp:723 `N>Max`)
        # with N = Max takes the second branch, F1=F, N1=N
        cid = 'paragraph##view_selector'
        n, r = Step3hRows.run_or(Step3hRows(), cid, '$or$11', [A('f'), 9, K.Var(), 9, K.Var()])
        self.assertEqual((n, r[2], r[4]), (1, A('f'), 9))
        n, r = Step3hRows.run_or(Step3hRows(), cid, '$or$11', [A('f'), 10, K.Var(), 9, K.Var()])
        self.assertEqual((n, r[2], r[4]), (1, 1, 9))


class Step3nRows(unittest.TestCase):
    """Step 3n's rows on held code: pmi 36 get_vector_6, blt 0d object/3
    (INFERENCE) and blt 30 subvector.
    Injections, observed (2026-11-25, kl0.py from a backup, restored by
    copy, cmp clean; the failures of this file):
      N1 get_vector_6 takes 5 elements: test_get_vector_6 ERROR (no
         solution for the 6-vector) and Census.test_census FAIL.
      N2 (F9) object/3 always fails: test_object FAIL.
      N3 object/3 always succeeds: test_object FAIL.
      N4 subvector copies the elements as fresh variables:
         test_subvector FAIL."""

    def test_get_vector_6(self):
        # paragraph##graph_status_element create/3 @19 `36 00`, then six
        # unify_variable_p (p_MAIN.esp:202 `:create(C,{View,Type,From,Num,
        # To,Wid},Obj)`): a 6-vector is taken, a 5-vector is not
        m = machine()
        cid = 'paragraph##graph_status_element'
        m.reset()
        (s,) = K.call_class_method(m, cid, 'create', [K.Vec([1, 2, 3, 4, 5, 6]), K.Var()])
        self.assertEqual(K.deref(s[1]).cid, cid)
        m.reset()
        self.assertEqual(K.call_class_method(m, cid, 'create', [K.Vec([1, 2, 3, 4, 5]), K.Var()]), [])

    def test_object(self):
        # pimscsi##scsi_dummy_handler local initiate/2 @2d: try_me_else,
        # `0d 00 02 03` on A0, cut, proceed: an object takes clause 1 and
        # succeeds; an integer goes to clause 2, which fails here (the
        # census machine has no handler class objects).  No source is held
        # for pimscsi, so this pins the INFERENCE (an object, not an
        # integer, passes), it does not witness it
        m = machine()
        cid = 'pimscsi##scsi_dummy_handler'
        ps = {(p.name, p.arity): p for p in m.lib.templates[cid].locals}

        def run(a0):
            m.reset()
            return sum(1 for _ in m.solve((m.code(cid), ps[('initiate', 2)].offset), [a0, K.Var()]))
        self.assertEqual(run(K.ClassRef(cid)), 1)
        self.assertEqual(run(5), 0)

    def test_subvector(self):
        # kappa##kappaHLC_builtin_common except_unique/2 @1f3-209
        # (HLCCMPS.ESP:169-176): the new vector's head and tail are
        # subvectors unified with the old one's, so the new vector holds
        # the old elements only if a subvector shares its vector's terms
        km = kappa_machine()
        cid = 'kappa##kappaHLC_builtin_common'
        ps = {(p.name, p.arity): p for p in km.lib.templates[cid].locals}
        v = K.Var()
        km.reset()
        got = [repr(K.resolve(v)) for _ in km.solve((km.code(cid), ps[('except_unique', 2)].offset),
                                                    [K.Vec([A(x) for x in 'abcde']), v])]
        self.assertEqual(got, ['{a,b,{unique,no},d,e}'])


class Census(unittest.TestCase):
    def test_census(self):
        rows = K.census(K.Machine(K.load_six()))
        self.assertEqual(len(rows), 530)
        self.assertEqual(len({r[0] for r in rows}), 103)
        out = {}
        for r in rows:
            out[r[3]] = out.get(r[3], 0) + 1
        # step 3e's pmi ca: 4 refused methods now succeed (array_index_buffer
        # and wshell_buffer set_all_at/2, reset_all_at/2) and 1 fails
        # (csp_fep_main_program get/4); was 216 / 303 / 11
        # 2026-11-25: blt 19 new_heap_vector with V != N witnessed
        # (FMT_CONV.ESP:13-16): the 7 methods refused there go on; three
        # succeed (booking_table, local_node_manager, remote_cell_table
        # create/2), the others stop later
        # 2026-11-25: string/3 a type test (fails on an unbound argument):
        # csp_default_write write/2 goes on and runs into the step limit
        # step 3g: pmi c3 witnessed: pe_registers register_type/3 succeeds
        # step 3i: pmi c8 witnessed (HLCSESITTK.ESP:408-424): of its 8 rows
        # 6 succeed (csp_user_command create/5 and set_command_name/2 in
        # pimmcsp, set_command_name/2 in mpsicsp, rasm_one_word/3,
        # graphics_item set_item/2 and get_item/2).  Each reaches the c8
        # only with the census's unbound argument, which takes the try
        # chain and the first clause binds it: unbound probing, not progress
        # step 3k: put_integer's immediate sign-extended (INFERENCE):
        # csp_deref_utility deref/4 succeeds (checked alone on a fresh
        # machine; with the census's unbound arguments, unbound probing,
        # not progress) and collect_vars/5 goes on to `no method` get/4
        # step 3m (row by row against 167ea83d): pimmcsp
        # dummy_kl1_value_cell free/1 refused -> success, past the
        # instance class_object/2 (kl0 dispatch, INTERPOLATED; no source
        # held).  Nine rows move their stop past blt f4 / f5 (to an
        # unbound argument or receiver, the census's own)
        # step 3n (row by row): pmi 36 get_vector_6 witnessed on
        # paragraph##graph_status_element create/3 itself (p_MAIN.esp:202):
        # its create/3, get/2 and set/2 refused -> success.  The census's
        # unbound arguments take the get_vector's write mode: unbound
        # probing, but past an opcode that was missing.  MENDELS's next
        # gaps (2026-11-30, row by row): kl0.build makes a float pool
        # constant a Flt: paragraph##wshell_buffer create/2 refused
        # ('pool', kind 'flt') -> success; blt 62/65 comparing lists and
        # vectors element by element (kl0.same_term) moves no row
        # Utter (2026-12-09, row by row against 2ab4c87a): 8 rows refused
        # -> success, 1 moves its stop: pmi a6 with A != Y
        # (as_csp_user_command create/6, csp_user_command create/5); pmi
        # 6c into a c7 entry (csp_csbreak_address_table csp_mm_reg/3 and
        # csp_logical_register/3, kl1_tag integer_to_mnemonic/3,
        # mnemonic_to_integer/3, is_cdesc/2); blt 63 (state_pe stop/3
        # success, run/3 on to an unbound receiver, the census's own)
        # Utter's less_than with an unbound operand (2026-12-09, row by row
        # against the tree before it, variable names normalised; blt 66 / 67
        # take the variable as the less, TM-388 p.68, PRINTED): 4 rows.
        # up_down_icon code/4 refused -> success; scsi_common_if create/3
        # and create/4 refused -> failure; list_index_buffer
        # get_partial_contents/4 stops later (second/2 on a slot constant)
        # F6 fifth milestone (owner decision 2026-12-10: a non-number
        # operand of blt 40-49 traps illegal_input, W16 2, as the held
        # syspsi words; row by row against the tree before it): 18 rows
        # refused 'unbound argument' -> exception, all paragraph icons:
        # get_code/4 (subtract, 10) and draw/6 (subtract 5, divide_with_
        # remainder 2, divide_constant 1) - the rows ref/psi3's 16 FINDING
        # samples came from
        # F6 seventh milestone (blt f4 / f5 compare as blt 66 / 67): the
        # not_less_than row paragraph##scroll_bar_icon code/4 (f5 on an
        # integer and an unbound variable, the less) succeeds: refused 165
        # -> 164, success 332 -> 333
        # gap G1 (2026-12-27, METHOD_CUT; row by row): pseudo_csp_address_table
        # csp_mm_reg/3 success -> failure (avoid_reg/1's cut and fail met by
        # the census's unbound name, test_held_avoid_reg)
        # F6-47 (2026-12-20; every changed row listed): 89 rows now stop on
        # the store of an unbound variable, each the census's own argument:
        # success -82, refused -2, and 5 that were exceptions before
        self.assertEqual(out, {'refused': 162, 'success': 250, 'failure': 15, 'step limit': 1,
                               'exception': 102})
        # the one method the register cut (pmi dd/de) decides here: it fails
        # cleanly with unbound arguments (no source held)
        (r,) = [r for r in rows if r[:3] == ('pimmcsp##pseudo_csp_csbreak_address_table',
                                              'instance', 'csp_mm_reg/3')]
        self.assertEqual(r[3], 'failure')
        rank = {}
        for r in rows:
            if r[3] == 'refused':
                k = K.refusal_key(r[4], r[5])
                rank[k] = rank.get(k, 0) + 1
        # the string built-ins (blt 0b, 2b) take two methods further:
        # csp_default_write write/2 to string/3 on an unbound argument,
        # state_pe reflesh/3 to a draw_string/6 sent to an unbound receiver.
        # unbound/1 (blt 10, step 3c) takes the three `blt 10` methods on:
        # two to an unbound argument, one to a method not loaded
        self.assertEqual(rank, {
            # step 3h: blt e1 witnessed: 10 csp_pe_control rows go on to a
            # slot their class lacks ('no slot' 30 -> 40), 4 state_pe rows to
            # blt f4 (4 -> 8)
            # step 3k: put_integer sign-extended: csp_deref_utility's two
            # `ffff` rows leave 'operand' (9 -> 7); deref/4 succeeds,
            # collect_vars/5 goes on to 'no method' get/4 (56 -> 57).
            # Injection K3 (u16 as before), observed: this test FAIL (and
            # test_espc test_step3k_b4 ERROR, test_step3f_census_recipes
            # FAIL), nothing else.
            # step 3m: blt f4, f5 rowed: of their 9 rows, 4 state_pe go on
            # to an unbound receiver (20 -> 24), 5 to an unbound argument
            # of if_less_than / if_not_less_than (23 -> 28); pimmcsp
            # dummy_kl1_value_cell free/1 succeeds past class_object/2
            # ('no method' 57 -> 56)
            # window M8's rest: blt 44 divide_with_remainder rowed: of its 4
            # rows (time_bottom_icon, time_top_icon draw/6 and draw/2), the
            # two draw/6 go on to a divide_with_remainder of an unbound
            # argument ('unbound argument' 28 -> 30), the two draw/2 to an
            # execute_graphics_command/2 sent to an unbound receiver
            # ('unbound receiver' 24 -> 26)
            # Utter (2026-12-09): state_pe run/3 goes past blt 63 to a send
            # to an unbound receiver (26 -> 27)
            'no method': 56, 'no slot': 40, 'built-in': 24, 'unbound receiver': 26,
            # step 3d: subtract_immediate with R != A is witnessed, so six
            # methods go further; five stopped at divide_immediate (R != A)
            # and up_down_icon code/4 at an unbound argument.  Step 3e:
            # divide_immediate and add with R != A are witnessed, so the six
            # draw/2 go further: four stop at multiply_immediate (R != A,
            # still unwitnessed), two at a draw_line/8 sent to an unbound
            # window (scroll_bar_icon, up_down_icon)
            # step 3e: the 8 sends to an integer still holding its slot's
            # template constant are named so (the census makes receivers
            # with new/2, not through their creators)
            # 2026-11-25: blt 19 V != N witnessed: 'operand' 14 -> 7; of the
            # 7, three succeed, two stop at an unbound new_heap_vector length
            # ('unbound argument' 21 -> 23), dummy_kl1_value_cell unify/2 at a
            # slot constant (8 -> 9), wshell_buffer create/2 at a float pool
            # constant ('pool' 1)
            # string/3 a type test: 'unbound argument' 23 -> 22
            # step 3g: multiply_constant R != A witnessed (p_hwin.esp:233):
            # the four draw/2 (predicate_top/bottom_icon, scroll_top/
            # bottom_icon) go on to an execute_graphics_command/2 sent to
            # an unbound receiver: 'operand' 7 -> 3, 'unbound receiver'
            # 16 -> 20
            # step 3i: pmi 6c rowed; its 5 rows here (mpsicsp
            # csp_csbreak_address_table, kl1_tag) enter a switch other than
            # c9 / c6 00 00 00 and refuse as 'operand' (3 -> 8)
            # step 3i: pmi c8: mpsicsp csp_user_command create/5 goes on to
            # pmi a6 ('operand' 8 -> 9), graphics_item match/2 to an
            # equal_string on an unbound argument (22 -> 23)
            # MENDELS's next gaps (2026-11-30): the one 'pool' row
            # (wshell_buffer create/2, a float constant) succeeds
            # Utter (2026-12-09): pmi 6c into a c7 entry (the 5 rows of
            # step 3i) and pmi a6 with A != Y (2 rows, csp_user_command
            # create/5, as_csp_user_command create/6) succeed: 'operand'
            # 7 -> 0
            # Utter's less_than with an unbound operand (2026-12-09): the
            # three not_less_than rows of an unbound argument (up_down_icon
            # code/4, scsi_common_if create/3, /4) run on: 'unbound
            # argument' 30 -> 27; get_partial_contents/4 stays 'built-in'
            # (less_than -> second/2 on a slot constant)
            # F6 fifth milestone (kl0.py's illegal_input trap): the 18
            # rows of the census above leave 'unbound argument' for an
            # exception: 27 -> 9
            # F6 seventh milestone: scroll_bar_icon code/4 (f5 as blt 67)
            # succeeds: 9 -> 8
            'receiver a slot constant': 8, 'unbound argument': 8})
            # step 3n: pmi 36 rowed: its 3 rows succeed (the count above)
            # step 3g: pmi c3 (retry) witnessed: pe_registers
            # register_type/3 succeeds (its unbound first argument takes
            # the first clause, nifr); refused 207 -> 206
            # Utter: blt 63 rowed ('missing opcode blt 63' 2 -> 0), state_pe
            # stop/3 succeeds and run/3 is counted above


class SlotListSharing(unittest.TestCase):
    """What a slot and a heap vector may hold, and freeze/2 and melt/2
    (decision F6-22, 2026-12-20): a list that is not frozen is refused, as
    the held words refuse it (ref/psi3/kl0_count.py runs the same cases on
    them).  _struct_copy's sharing (speed, OURS): a list with no variable
    and no vector in it is shared by the next freeze, not copied.
    Injections, OBSERVED (2026-12-20, each into kl0.py, restored with cp
    and checked with cmp; this class run; each FAILs the test named and
    nothing else):
      S1 a cell marked whatever its car: test_variable_car_not_shared.
      S2 the marked fast path off: test_marked_tail_shared.
      S3 the list stored, as before F6-22: test_list_refused.
      S4 heap vectors copied, as before: test_heap_shared.
      S5 to_slot([X|L], F) in list.esp, as first written:
         test_unbound_not_made_a_list.
    The decoded-cell cache (exec1 by pc, the same date) is pinned by
    test_trace_sees_every_cell: a warm run (cells decoded) shows the trace
    hook every cell a cold run does.  Injections, OBSERVED (2026-12-08,
    test_kl0, test_espc, test_mendels, test_boot_route, test_tutorial run):
      D1 the cached path taken with a trace hook set: this test FAIL,
         nothing else (before this test, nothing caught it).
      D2 the cache keyed by the offset only (cells of two classes mixed):
         most tests of all five files fail or error."""

    def test_marked_tail_shared(self):
        q = K.melted_copy(K.frozen_copy(K.Cons(1, K.Cons(2, K.NIL))), {})
        self.assertIsNone(getattr(q, 'frozen', None))
        f = K.frozen_copy(K.Cons(0, q))
        self.assertIs(K.deref(f.args[1]), q)
        self.assertIs(K.frozen_copy(f), f)
        self.assertEqual(repr(f), '[0,1,2]')

    def test_variable_car_not_shared(self):
        x, y = K.Var(), K.Var()
        t = K.frozen_copy(K.Cons(x, K.Cons(K.Cons(y, K.NIL), K.Cons(x, K.NIL))))
        x.ref, y.ref = 7, 5                  # bound after: the copy has its own
        a, b = K.melted_copy(t, {}), K.melted_copy(t, {})
        v = a.args[0]
        self.assertIsInstance(K.deref(v), K.Var)
        self.assertIs(K.deref(v), K.deref(a.args[1].args[1].args[0]))      # the sharing kept
        self.assertIsNot(K.deref(v), K.deref(b.args[0]))                   # each melt its own
        self.assertIsInstance(K.deref(K.deref(a.args[1].args[0]).args[0]), K.Var)

    def test_heap_shared(self):
        # HELD: {18, A} and {1d, A} inside a list come back as they were
        h, f = K.Vec([1], heap=True), K.frozen_copy(K.Vec([2]))
        m = K.melted_copy(K.frozen_copy(K.Cons(h, K.Cons(f, K.Cons(K.Vec([3]), K.NIL)))), {})
        self.assertIs(m.args[0], h)
        self.assertIs(m.args[1].args[0], f)
        self.assertFalse(m.args[1].args[1].args[0].heap)
        self.assertIs(K.melted_copy(h, {}), h)

    def test_list_refused(self):
        l = K.Cons(1, K.NIL)
        for what in ('slot', 'set_first'):
            with self.assertRaises(K.Trapped) as e:
                K.heap_value(l, what, 's')
            self.assertEqual(e.exception.info[0], 'illegal_input')
        f = K.frozen_copy(l)
        self.assertIs(K.heap_value(f, 'slot', 's'), f)        # its mark kept
        self.assertIs(K.heap_value(K.NIL, 'slot', 's'), K.NIL)

    def test_unbound_not_made_a_list(self):
        # a pool given an unbound variable leaves it unbound: the stand-ins'
        # to_slot/2 tests list/1 and has no list in its head
        m, v, o = K.fep_machine(), K.Var(), K.Var()
        seen = []
        for _ in m.solve_send(K.ClassRef('simpos##list'), 'create', [o, K.ClassRef('simpos##list')]):
            # (since F6-47, 2026-12-20, the store itself is refused; a head
            # [X|L] would bind V to a list and store that)
            with self.assertRaises(K.Trapped):
                for _ in m.solve_send(K.deref(o), 'put_contents', [v, K.deref(o)]):
                    pass
            seen.append(type(K.deref(v)))
        self.assertEqual(seen, [K.Var])

    def test_trace_sees_every_cell(self):
        recv = K.ClassRef('paragraph##paragraph_version')

        def traced(m):
            seen = []
            m.trace = lambda code, c: seen.append((code.id, c[0]))
            try:
                self.assertEqual(len(send(m, recv, 'get_version', K.Var())), 1)
            finally:
                m.trace = None
            return seen
        cold = traced(K.Machine(machine().lib))      # nothing decoded yet
        warm = K.Machine(machine().lib)
        send(warm, recv, 'get_version', K.Var())     # every cell decoded
        self.assertGreater(len(warm.dec), 0)
        self.assertGreaterEqual(len(cold), 4)
        self.assertEqual(traced(warm), cold)


class HeldStricter(unittest.TestCase):
    """The four cases of 2026-12-20 where the held KL0 words are stricter than
    kl0.py (docs/pu_fast_plan.md F6-45 to F6-48; ref/psi3/kl0_count.py runs
    the same cases on the held words).  Injections:
    tools/injections/kl0_held_stricter.json, OBSERVED there."""
    PROG = """class zh has
:new_one(C,O) :- :new(C,O);
:make_queue(C,Q) :- :create(#post_queue,Q);
instance
attribute s := nil;
:melt(O,X,R) :- melt(X,R);
:pattern(O,[A|_],A);
:is_list(O,X) :- list(X);
:same(O,X,X);
:equal(O,X,Y) :- X == Y;
:store(O,X) :- O!s := X;
:first(O,X) :- new_heap_vector(V,2), set_first(V,X);
:pair(O,{A,_},A);
:heap(O,V) :- new_heap_vector(V,2), set_first(V,5), set_second(V,6);
:frz(O,X,R) :- freeze(X,F), O!s := F, melt(O!s,R);
:isf(O,X) :- freeze(X,F), frozen(F,_);
end.
"""
    _m = None

    @classmethod
    def setUpClass(cls):
        import espc
        ts, failed = espc.compile_text(cls.PROG, 'simpos')
        assert not failed, failed
        cls.m = K.fep_machine()
        for t in ts:
            cls.m.lib.add(t)
        cls.o = K.make_instance(cls.m, 'simpos##zh')

    def go(self, sel, *args):
        self.m.reset()
        return sum(1 for _ in self.m.solve_send(self.o, sel, list(args) + [self.o]))

    def trap(self, sel, *args):
        with self.assertRaises(K.Trapped) as e:
            self.go(sel, *args)
        self.assertEqual(e.exception.kind, 'illegal_input')

    def test_melt_not_frozen(self):
        # F6-45
        self.trap('melt', K.Cons(1, K.NIL), K.Var())
        self.trap('melt', K.Vec([1]), K.Var())
        for t in (K.frozen_copy(K.Cons(1, K.NIL)), K.NIL, 3, K.Vec([1], heap=True)):
            self.assertEqual(self.go('melt', t, K.Var()), 1)

    def test_frozen_list_read(self):
        # F6-46: a pattern, unify and == stop loud; list/1 fails
        f, l = K.frozen_copy(K.Cons(1, K.NIL)), K.Cons(1, K.NIL)
        for sel, args in (('pattern', (f, K.Var())), ('same', (f, l)), ('equal', (f, l))):
            with self.assertRaises(K.Refusal) as e:
                self.go(sel, *args)
            self.assertEqual(e.exception.cause, 'frozen list', sel)
        self.assertEqual((self.go('is_list', f), self.go('is_list', l)), (0, 1))
        self.assertEqual((self.go('same', f, f), self.go('equal', f, f)), (1, 1))     # the same word

    def test_unbound_stored(self):
        # F6-47
        self.trap('store', K.Var())
        self.trap('first', K.Var())
        for t in (K.NIL, 3, K.Vec([1], heap=True)):
            self.assertEqual(self.go('store', t), 1)

    def test_unbound_frozen_is_stored(self):
        # freeze/2 of an unbound variable gives a frozen term (PRINTED,
        # program-e.tex:1913; held words alike, kl0_count cases 27 to 29),
        # which a slot takes and melt/2 gives back as a new variable
        v, r = K.Var(), K.Var()
        self.assertEqual((self.go('frz', v, r), self.go('isf', K.Var())), (1, 1))
        self.m.reset()
        next(self.m.solve_send(self.o, 'frz', [v, r, self.o]))
        self.assertIsInstance(K.deref(r), K.Var)
        self.assertIsNot(K.deref(r), K.deref(v))
        # ICOT's own use: scsi_low_if reset/2 makes the result variable,
        # scsi_communicator @242-243 freezes it and stores it.  The run
        # goes on to the unset channel, its stop before F6-47
        row = K.census_row(K.fep_machine(), 'pimscsi##scsi', 'class', 'reset', 1)
        self.assertEqual(row[3:5], ('refused', 'receiver a slot constant'))

    def test_stack_vector_still_stored(self):
        # F6-47, stopped: CAL's held text stores {"root"} (cal-esp
        # astrnd.esp:70), though the held words refuse it
        self.assertEqual(self.go('store', K.Vec([1])), 1)

    def test_heap_vector_matches(self):
        # F6-48, open: kl0.py still takes a heap vector apart by a pattern,
        # which the held GVCT2 does not
        v = K.Var()
        self.assertEqual(self.go('heap', v), 1)
        self.m.reset()
        self.assertEqual(self.go('pair', K.Vec([5, 6], heap=True), K.Var()), 1)

    def test_queue_keeps_the_callers_freezing(self):
        # post_queue gives a list back melted, and what the caller froze
        # itself frozen (GRAPE msgport.grape:30-36)
        m, q = self.m, K.Var()
        m.reset()
        next(m.solve_send(K.ClassRef('simpos##post_queue'), 'create', [q, K.ClassRef('simpos##post_queue')]))
        q = K.deref(q)
        for t in (K.Cons(1, K.NIL), K.frozen_copy(K.Cons(2, K.NIL))):
            m.reset()
            next(m.solve_send(q, 'add_object', [t, q]))
        got = []
        for _ in range(2):
            m.reset()
            r = K.Var()
            next(m.solve_send(q, 'remove_object', [r, q]))
            got.append((repr(K.deref(r)), getattr(K.deref(r), 'frozen', False)))
        self.assertEqual(got, [('[1]', False), ('[2]', True)])

    def test_slot_sends_are_the_slot(self):
        # get_slot/3 and set_slot/3: the slot's own word (GRAPE
        # ctl.grape:73-74 melts after get_slot/3)
        m, o = self.m, self.o
        f = K.frozen_copy(K.Cons(1, K.NIL))
        m.reset()
        self.assertTrue(any(True for _ in m.solve_send(o, 'set_slot', [K.Atom('s'), f, o])))
        r = K.Var()
        m.reset()
        next(m.solve_send(o, 'get_slot', [K.Atom('s'), r, o]))
        self.assertIs(K.deref(r), f)
        m.reset()
        with self.assertRaises(K.Trapped):
            any(True for _ in m.solve_send(o, 'set_slot', [K.Atom('s'), K.Cons(1, K.NIL), o]))


class F6NinthMilestone(unittest.TestCase):
    """The F6 ninth milestone's kl0.py rows (owner decisions F6-6..F6-9,
    2026-12-11, "do recommended"; ref/psi3/README.md "Ninth milestone",
    docs/pu_fast_plan.md).  Injections, OBSERVED 2026-12-11
    (tools/injections/kl0_f6_ninth.json, by tools/inject_run.py, this file
    and psi/test_espc.py run):
      swt_int_refuses (c6 refuses an integer, as before F6-6):
        test_c6_integer_takes_constant_target, test_get_bfs_list_only,
        test_receiver_send (their integer arms), nothing else.
      write_keeps_var (unify_value writes the bound Var, as before F6-8):
        test_write_mode_stores_value, nothing else.
      named_send_refused (a tag-02 selector refuses, as before F6-7):
        test_named_class_send, nothing else.
      named_send_as_receiver_class (the receiver's own class dispatched,
        the name ignored): test_named_class_send, nothing else.
      atom_token_unmodelled (no get_atom_token/3 model):
        test_get_atom_token, nothing else."""

    class Stub:
        id = 'stub'

        def __init__(self, cells):
            self.cells = cells

    def test_c6_integer_takes_constant_target(self):
        # F6-6: base for an integer (syspsi SWT 0ce6 -> 0ce5, the atom row's
        # end); a string still refuses
        m = K.Machine(machine().lib)
        m.reset()
        code = self.Stub({11: (11, 0x00, 0, 5), 12: (12, 0x00, 0, 0x0007000b)})
        for t, want in ((1, 13), (A('a'), 13), (K.Var(), 13 + 7), (K.Cons(1, K.NIL), 13 + 0xb),
                        (K.Vec([A('f'), 1]), 13 + 5), (-3, 13)):
            m.x[0] = t
            m.op_switch_on_term(code, 10, 0, 0, 0, 0xc6000000)
            self.assertEqual(m.pc, (code, want), t)
        m.x[0] = K.Str('s')
        with self.assertRaises(K.Refusal):
            m.op_switch_on_term(code, 10, 0, 0, 0, 0xc6000000)

    def test_change_process(self):
        # F6 fifteenth milestone: change_process/1 compiles to blt 99, the
        # operand register in the first byte (espc's row; the held chgPROC
        # reads it there, ref/psi3/kl0_chg.py); a non-integer N takes the
        # firmware's exception (4625, code 1, as illegal_input); an integer
        # asks the dispatcher, which this library has not (no #process).
        # Injections, OBSERVED (2026-12-24): espc's ('change_process', 1)
        # row removed -> this test fails (compile_text reports the goal);
        # op_change_process's integer test removed -> errors (a Refusal, not
        # the Trapped)
        m, _ = self._lib('''class c has
:go(C, N) :- change_process(N);
end.''')
        code = m.code('user##c')
        self.assertEqual([c[3] & 0xffffff for c in code.cells.values() if c[1] == 0x21 and c[3] >> 24 == 0x99],
                         [0x000000])
        with self.assertRaises(K.Trapped):
            list(m.solve_send(K.ClassRef('user##c'), 'go', [K.Atom('a'), K.ClassRef('user##c')]))
        with self.assertRaises(K.Refusal):
            list(m.solve_send(K.ClassRef('user##c'), 'go', [1, K.ClassRef('user##c')]))

    def _lib(self, src):
        import espc
        ts, failed = espc.compile_text(src, 'user')
        self.assertEqual(failed, {})
        return K.Machine(espc.library(ts)), ts

    def test_write_mode_stores_value(self):
        # F6-8: a structure built from a bound variable keeps the value
        # after a backtrack unbinds it (CAL in ESP's FINDING 4)
        m, _ = self._lib('''class w has
:go(C, E) :- val(X), E = {X, X};
local
val(7);
end.''')
        e = K.Var()
        raw = [K.deref(e).args for _ in m.solve_send(K.ClassRef('user##w'), 'go', [e, K.ClassRef('user##w')])]
        # the cells hold the value itself, not the bound variable (which a
        # backtrack would unbind)
        self.assertEqual([type(x) for x in raw[0]], [int, int])

    def test_named_class_send(self):
        # F6-7: `b:m(#a, X)` runs b's combined method with #a as the
        # receiver; a plain send runs a's own first
        import espc
        m, ts = self._lib('''class b has
:m(C, X) :- X = b;
:who(C, X) :- X = C;
end.
class a has
nature b;
:m(C, X) :- X = a;
:t(C, X, Y) :- b:m(C, X), b:who(C, Y);
:u(C, X) :- :m(C, X);
end.''')
        a = [t for t in ts if t.id == 'user##a'][0]
        tags = [c[1] for p in a.preds() if p is not None for c in p.cells]
        self.assertIn(0x02, tags)            # the named selector cell
        x, y = K.Var(), K.Var()
        r = K.ClassRef('user##a')
        sols = [(K.resolve(x), K.resolve(y)) for _ in m.solve_send(r, 't', [x, y, r])]
        self.assertEqual(sols[0], (A('b'), r))
        x = K.Var()
        self.assertEqual([K.resolve(x) for _ in m.solve_send(r, 'u', [x, r])][0], A('a'))
        # a receiver whose class does not have the named class refuses
        m2, _ = self._lib('''class b has
:m(C, X) :- X = b;
end.
class c has
:t(C, X) :- b:m(C, X);
end.''')
        with self.assertRaises(K.Refusal):
            list(m2.solve_send(K.ClassRef('user##c'), 't', [K.Var(), K.ClassRef('user##c')]))

    def test_get_atom_token(self):
        # F6-9: the atom's interning number, 1 up in the order made
        m = K.Machine(machine().lib)
        m.reset()
        new1, new2 = A('f6_ninth_token_one'), A('f6_ninth_token_two')
        t1, t2 = K.Var(), K.Var()
        r = K.ClassRef('simpos##symbolizer')
        m.x[0], m.x[1], m.x[2] = new1, t1, r
        m.cont = ('halt',)
        m.dispatch(r, 'get_atom_token', 3)
        m.x[0], m.x[1], m.x[2] = new2, t2, r
        m.dispatch(r, 'get_atom_token', 3)
        self.assertEqual(K.deref(t2), K.deref(t1) + 1)
        self.assertEqual(K.deref(t1), list(K.Atom.table).index('f6_ninth_token_one') + 1)
        m.x[0], m.x[1] = 5, K.Var()
        with self.assertRaises(K.Refusal):
            m.dispatch(r, 'get_atom_token', 3)


class F6TenthMilestone(unittest.TestCase):
    """The F6 tenth milestone's kl0.py rows (decisions F6-10..F6-12 and the
    brief's items, 2026-12-12, "do recommended"; ref/psi3/README.md "Tenth
    milestone", docs/pu_fast_plan.md).  Injections, OBSERVED 2026-12-12
    (tools/injections/kl0_f6_tenth.json, by tools/inject_run.py, this file
    run):
      swv_n_key_off (ce refuses a non-atom element 0, as before F6-10):
        test_ce_non_atom_element_0, test_receiver_send (its K.Vec([3, 4])
        pin), nothing else.
      ssd_sign_swapped (the rival sign): test_search_string_difference,
        nothing else.
      strct_string_fails (structure/1 fails on a string, as before):
        test_structure_string, nothing else.
      list_car_trailed (pmi 3b binds a fresh car with a trailed bind, as
        before): test_get_val_var_list_write_mode, nothing else.
      ntosfl_float_refuses (blt 6c refuses a float, as before F6-12):
        test_ntosfl_float, nothing else.
    KWIC's questions (added 2026-12-12, after KWIC's merge), OBSERVED with
    psi/test_kwic_esp.py run too (re-observed after KWIC's second round
    merged: its test names test_sheet / test_dbm, and OURS_BUILTINS on, so
    espc's rows show only with the flag off, test_builtins_off):
      qualified_atom (the reader's pkg##name one atom, as before):
        test_reader_qualified_term, test_unparse_qualified_term;
        test_kwic_esp test_dbm, test_dtc, test_sheet.
      class_term_off (the library lookups take atoms only):
        test_class_atom_name; test_kwic_esp test_dbm, test_sheet,
        test_start_route.
      class_name_simpos_only (class_name/2 refused outside simpos):
        test_kwic_esp test_sheet, test_start_route.
      espc_value_missing, espc_new_atom_missing (no espc row):
        test_kwic_esp test_builtins_off.
      value_executes (blt 12 gives its operand back): test_value.
      unparse_hash_op_dropped (`##` not among the write operators):
        test_unparse_qualified_term.
      espc_value_missing, espc_new_atom_missing (no espc row):
        test_kwic_esp test_compile, test_dbm_refused, test_dbm_stop."""

    class Stub:
        id = 'stub'

        def __init__(self, cells):
            self.cells = cells

    def _m(self):
        m = K.Machine(machine().lib)
        m.reset()
        return m

    def test_ce_non_atom_element_0(self):
        # F6-10: papyrus nj_prover alpha_unify/3 @15c `ce 00 03 00`, W
        # 0x00dd000a: element 0 unbound -> base + lo16; an atom -> Name/N;
        # an integer, vector, list, string or float -> the integer N
        m = self._m()
        code = self.Stub({11: (11, 0x00, 0, 0x00dd000a)})
        cases = ((K.Var(), 12 + 0xa, None), (A('=>'), 12, K.Functor('=>', 2)),
                 (0, 12, 2), (K.Vec([A('=>'), A('a'), A('b')]), 12, 2),
                 (K.Cons(1, K.NIL), 12, 2), (K.Str('s'), 12, 2), (K.Flt.of_int(3), 12, 2))
        for e, pc, key in cases:
            m.x[0], m.x[3] = K.Vec([e, 1]), None
            m.op_switch_on_vector(code, 10, 0, 3, 0, 0xce000300)
            self.assertEqual(m.pc, (code, pc), e)
            if key is not None:
                self.assertEqual(m.x[3], key, e)
        m.x[0] = K.Vec([0, 1, 2])
        m.op_switch_on_vector(code, 10, 0, 3, 0, 0xce000300)
        self.assertEqual(m.x[3], 3)
        m.x[0] = K.Vec([K.ClassRef('simpos##process'), 1])
        with self.assertRaises(K.Refusal):
            m.op_switch_on_vector(code, 10, 0, 3, 0, 0xce000300)

    def test_ce_held_layout(self):
        # KNOWN-PLAINTEXT: kappa get_min_max_rid_from_to_info/4 (PCPADDCOMP.
        # ESP:602 `({0,0},...)`) and or_operation/11 (PCPOROPE.ESP:107
        # `({0,_,_},...)`) test the integers 2 and 3 in the cc after their ce
        import os
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fepread'))
        import ptfread as R
        cls = {c.name: c for c in R.load('kappa')}
        for cname, pname, n in (('kappaPCM_add_to_normal', 'get_min_max_rid_from_to_info', 2),
                                ('kappaPCM_or_operation', 'or_operation', 3)):
            hits = []
            for p in cls[cname].preds:
                if p.name != pname:
                    continue
                cs, _sp, _bad = R.cells_of(cls[cname], p)
                hits += [cs[k:k + 4] for k, c in enumerate(cs)
                         if c[1] == 0x20 and isinstance(c[3], int) and c[3] >> 24 == 0xce]
            self.assertEqual(len(hits), 1, pname)
            _ce, _w, cc, key = hits[0]
            self.assertEqual(cc[3] >> 24, 0xcc)
            self.assertEqual((key[1], key[3]), (0x00, n))

    def test_search_string_difference(self):
        # F6-11: the first differing index k, or ~k when S orders first;
        # equal strings fail
        m = self._m()
        code = self.Stub({})
        for s, t, want in (('abc', 'abd', ~2), ('abd', 'abc', 2), ('ab', 'abc', ~2),
                           ('abc', 'ab', 2), ('xbc', 'abc', 0), ('abc', 'xbc', ~0)):
            m.x[0], m.x[1], m.x[2] = K.Str(s), K.Str(t), None
            m.op_search_string_difference(code, 10, 0, 1, 2, 0x6a000102)
            self.assertEqual((m.pc, m.x[2]), ((code, 11), want), (s, t))
        m.stack = []
        m.x[0], m.x[1] = K.Str('abc'), K.Str('abc')
        m.op_search_string_difference(code, 10, 0, 1, 2, 0x6a000102)
        self.assertIsNone(m.pc)

    def test_structure_string(self):
        # syspsi STRCT?'s tag-3 row ends, as the list / vector row
        m = self._m()
        code = self.Stub({})
        for t, ok in ((K.Str('s'), True), (K.Vec([1]), True), (K.Cons(1, K.NIL), True),
                      (A('a'), False), (1, False)):
            m.stack = []
            m.x[0] = t
            m.op_structure(code, 10, 0, 0, 0, 0x15000000)
            self.assertEqual(m.pc, (code, 11) if ok else None, t)

    def test_get_val_var_list_write_mode(self):
        # pmi 3b on an unbound A: the new list's car holds the value, not a
        # trailed binding of a fresh variable (F6-8's gap)
        m = self._m()
        code = self.Stub({})
        v = K.Var()
        m.bind(v, 7)
        m.x[0], m.x[1] = K.Var(), v
        m.op_get_val_var_list(code, 10, 0, 1, 2, 0x3b000102)
        car = K.deref(m.x[0]).args[0]
        self.assertIs(type(car), int)
        self.assertEqual(car, 7)

    def test_value(self):
        # blt 12 value/2 (KWIC question 4): an address (a string, an
        # unbound variable) is refused; since F6-21 (F6 eleventh
        # milestone) an integer gives itself and an atom its number
        m = self._m()
        code = self.Stub({})
        # (F6EleventhMilestone.test_value_word).  Kappa-II (2026-12-26): a
        # string gives the address of its descriptor (kappa##term_code
        # str8_to_str16/1, the cells of test_value_held_cells), which
        # word/3 and set_word/3 then read and change
        m.x[1] = K.Var()
        with self.assertRaises(K.Refusal):
            m.op_value(code, 10, 1, 2, 0, 0x12010200)
        s = m.x[1] = K.Str('s')
        m.op_value(code, 10, 1, 2, 0, 0x12010200)
        self.assertIsInstance(m.x[2], K.StrAddr)
        # and a substring's descriptor rewritten reads the same storage by
        # the new size (KP_BFMOM.ESP string_type_16_to_32)
        r = K.Str('')
        r.set_codes([9, 0, 1, 0, 3, 9])
        sub = K.SubStr(r, 2, 4)
        with self.assertRaises(K.Refusal):          # not on a 32-bit place
            m.retype_string(K.SubStr(r, 1, 4), 0x05000002)
        m.retype_string(sub, 0x05000002)
        self.assertEqual(sub.code_list(), [0x10000, 0x30009])
        sub.set_code(0, 0x20005)
        self.assertEqual(r.code_list(), [9, 0, 2, 5, 3, 9])
        m.retype_string(sub, 0x04000004)
        self.assertEqual(sub.code_list(), [2, 5, 3, 9])

    def test_value_held_cells(self):
        # KNOWN-PLAINTEXT: kappa##term_code str8_to_str16/1 @108 `12 01 01
        # 00`, then word/3 (blt 72) on the result (TERMCODE.ESP:185-186)
        lib = K.LB.Librarian()
        lib.load_held(pkgs=['kappa'])
        code = K.Code(lib, lib.templates['kappa##term_code'])
        self.assertEqual([code.cells[o][1:4:2] for o in (0x108, 0x109, 0x116)],
                         [(0x21, 0x12010100), (0x21, 0x72010102), (0x21, 0x12020200)])

    def test_class_atom_name(self):
        # KWIC questions 1-2: a class name as an atom or a '##' term
        q = K.Vec([A('##'), A('yourei_v2'), A('sysLoader')])
        self.assertEqual(K.class_atom_name(q), 'yourei_v2##sysLoader')
        self.assertEqual(K.class_atom_name(A('simpos##window')), 'simpos##window')
        self.assertIsNone(K.class_atom_name(K.Vec([A('#'), A('c')])))
        m = self._m()
        m.x[0], m.x[1] = K.Vec([A('##'), A('simpos'), A('process')]), A('object')
        m.stack = []
        m.pc = None
        m.cont = None
        try:
            m.library_check_info()
        except K.Refusal as e:
            self.fail(e)

    def test_reader_qualified_term(self):
        # KWIC question 1: an unquoted pkg##name reads as '##'(pkg, name)
        # (HELD: kwic-esp dtCompiler.esp:100-104); a quoted one stays an atom
        import esp_reader
        t, q = esp_reader.read_terms(K, "declaration_class(db29s##declaration_table). 'a##b'.")
        self.assertEqual(repr(K.deref(t).args[1]), repr(K.Vec([A('##'), A('db29s'), A('declaration_table')])))
        self.assertEqual(K.deref(q), A('a##b'))

    def test_unparse_qualified_term(self):
        # F6-13: putt/2's text for the term '##'(pkg, name) is the text it
        # was read from: `##` is a system operator (xfx 50, esp_reader
        # SYSTEM_OPS), written as one by unparse's operator arm, so a read
        # then a write gives pkg##name back (before, the reader gave one
        # atom, written bare)
        import esp_reader
        import simpos_files
        (t,) = esp_reader.read_terms(K, "{\"KWIC\", yourei_v2##sysLoader}.")
        self.assertEqual(simpos_files.unparse(K, t), '{"KWIC",yourei_v2##sysLoader}')

    def test_ntosfl_float(self):
        # F6-12: a float gives itself; an integer converts as before
        m = self._m()
        code = self.Stub({})
        f = K.Flt.of_int(16)
        m.x[0] = f
        m.op_integer_to_floating_point(code, 10, 0, 1, 0, 0x6c000100)
        self.assertIs(m.x[1], f)
        m.x[0] = 3
        m.op_integer_to_floating_point(code, 10, 0, 1, 0, 0x6c000100)
        self.assertEqual(m.x[1].bits, K.Flt.of_int(3).bits)



class F6EleventhMilestone(unittest.TestCase):
    """The F6 eleventh milestone's kl0.py readings (docs/pu_fast_plan.md
    F6-16..F6-21).  F6-16 / F6-17 (the held clauses and their 8c00 links)
    are pinned by psi/test_papyrus.py test_held_clauses.  Injections,
    OBSERVED 2026-12-12 (tools/injections/kl0_f6_eleventh.json, 11 of 11
    caught as documented, with test_papyrus, test_cal_esp, test_gog_esp):
      held_clauses_off, clause_link_off_by_one, clause_pool_base_13,
        clause_args_unshared: test_papyrus test_held_clauses,
        test_manual_route, test_route.
      held_clauses_record_order: test_papyrus test_held_clauses.
      symbolizer_unbound_refuses: test_symbolizer_unbound_fails;
        test_cal_esp test_commands, test_retrieve_answers_no, test_route,
        test_tree_drawings; test_csp test_categories, test_totals (two
        census rows, refused -> failure).
      input_system_ops_off: test_input_system_ops; test_cal_esp
        test_commands, test_route, test_tree_drawings.
      input_tab_layout_off: test_file_text_tab.
      value_refuses: test_value_word.
      putf_tilde_not_a_modifier, putf_nmd_removed: test_gog_esp
        test_score_route."""

    def _m(self):
        m = K.Machine(machine().lib)
        m.reset()
        return m

    def test_value_word(self):
        # F6-21: an integer's value part is itself, an atom's its number
        m = self._m()
        code = F6TenthMilestone.Stub({})
        m.x[1] = 77
        m.op_value(code, 10, 1, 2, 0, 0x12010200)
        self.assertEqual(m.x[2], 77)
        a = A('f6_eleventh_value_atom')
        m.x[1] = a
        m.op_value(code, 10, 1, 2, 0, 0x12010200)
        self.assertEqual(m.x[2], K.Atom.numbers[a.name])

    def test_symbolizer_unbound_fails(self):
        # F6-18 (cal2.12 control.esp:324-328): an unbound atom fails
        m = self._m()
        m.x[0], m.x[1] = K.Var(), K.Var()
        m.cp = None
        failed = []
        m.fail = lambda: failed.append(1)
        m.symbolizer_get_atom_string()
        self.assertEqual(failed, [1])

    def test_file_text_tab(self):
        # F6-20: a tab is layout between terms and the code 9 in a string
        import esp_reader
        d = K._decode
        codes = d('a("x') + [9] + d('y").') + [0x0a] + d('b(1,') + [9] + d('2).')
        t = esp_reader.read_terms(K, K.file_text(codes), None)
        self.assertEqual(K.deref(K.deref(t[0]).args[1]).codes(), d('x') + [9] + d('y'))
        self.assertEqual(K.deref(t[1]).args[1:], [1, 2])

    def test_input_system_ops(self):
        # F6-19: a file with no pool that does not read with the login
        # files' operators reads with the system operators (CAL's saved
        # context tree, `x^2`)
        import esp_reader
        txt = '{alg, [x^2 = 2]}. '
        with self.assertRaises(ValueError):
            esp_reader.read_terms(K, txt, None)
        mm = self._m()
        fl = K.Instance('t_file', [])
        mm.get_slot = lambda o, n: (fl if n == 'file' else K.Str(txt) if n == 'contents' else 0)
        mm.input_pool = lambda i: None
        terms, _pos, err = mm.input_terms(object())
        self.assertIsNone(err)
        self.assertEqual(len(terms), 1)


class MethodCut(unittest.TestCase):
    """The cut in a part of a combined method (kl0 METHOD_CUT: after, owner
    decision 2026-12-26; primary, gap G1, 2026-12-27)."""
    SRC = """class ex3 has
:q(_,1);
:q(_,2);
:q(_,3);
end.
class ex4 has
nature ex3;
after:q(_,_) :- !;
end.
class ex5 has
nature ex3;
:q(_,0) :- !;
end.
class ex6 has
nature ex3;
:q(_,0);
end.
class ex7 has
nature ex3;
:q(_,0) :- one(_), !;
:q(_,9);
local
one(1);
one(2);
end.
class ex8 has
nature ex3;
:q(_,X) :- own(X);
local
own(0) :- !;
own(9);
end.
class ex9 has
nature ex3;
:q(_,_) :- !, fail;
end.
"""

    def solutions(self, cls):
        import espc
        m = K.fep_machine()
        ts, failed = espc.compile_text(self.SRC, 'user')
        self.assertEqual(failed, {})
        for t in ts:
            m.lib.add(t)
        return [r[0] for r in K.call_class_method(m, 'user##' + cls, 'q', [K.Var()])]

    def test_after_demon(self):
        # ESPtex program-e.tex:6324-6339, Example 4 (PRINTED): ex3 leaves
        # alternatives, ex4 none, "cut by the rear daemon method"
        self.assertEqual(len(self.solutions('ex3')), 3)
        self.assertEqual(len(self.solutions('ex4')), 1)

    def test_primary(self):
        # TM-388 p.43 (p1;p2;p3;fail): with no cut the inherited one is an
        # alternative
        self.assertEqual(self.solutions('ex6'), [0, 1, 2, 3])
        # a primary's cut drops it: ESPtex program-e.tex 6186-6227, "Same
        # meaning" as one class with both clauses (dc, the neck; dd / de
        # after a call), whether the clause then succeeds or fails
        self.assertEqual(self.solutions('ex5'), [0])
        self.assertEqual(self.solutions('ex7'), [0])
        self.assertEqual(self.solutions('ex9'), [])
        # a local's cut is its own
        self.assertEqual(self.solutions('ex8'), [0, 1, 2, 3])

    def test_held_avoid_reg(self):
        # HELD, pseudo_csp_csbreak_address_table (pimmcsp) csp_mm_reg/3 @55:
        # `avoid_reg(Name), !, fail` before its own table, and avoid_reg/1
        # @1ae has one fact, float_mask, which its own table (mreg/2 @68)
        # does not hold and the inherited csp_system_address_table does.  So
        # the clause does something only if its cut drops the inherited
        # primary
        m = machine()

        def reg(cls, name):
            m.reset()
            o = K.new_instance(m.lib, 'pimmcsp##' + cls)
            return len(send(m, o, 'csp_mm_reg', A(name), K.Var()))
        self.assertEqual([reg('pseudo_csp_address_table', n) for n in ('float_mask', 'wr0b')], [0, 1])
        self.assertEqual(reg('csp_system_address_table', 'float_mask'), 1)

    def test_held_cuts(self):
        # MEASURED over the eleven held packages (psi/method_cuts.py): the
        # compiler gives a primary only the cuts to the barrier it was
        # passed in A_arity, a demon or a local only those to its own
        import method_cuts
        got = {k: sum(v.values()) for k, v in method_cuts.counts()[0].items()}
        self.assertEqual(got, {('primary', 'given'): 8005, ('local', 'own'): 21323, ('or', 'own'): 7034,
                               ('before', 'own'): 20, ('after', 'own'): 36})


class CensusRowsModel(unittest.TestCase):
    """The census built-ins' rows that psi/csp_machine.py answers (2026-12-31,
    psi/readme/espc.md "The census built-ins: kl0 rows"): blt 78/79 the
    register space, blt 93 the EPCB (word 5's block + 0x40 + I, where
    do_set_epcb/4 writes it), blt c0/c2/c7-cb the area values, blt 95 the
    system registers.  With no model attached each refuses as blt 72 does
    (cause 'opcode', 'no PSI machine model attached').

    Injections, OBSERVED 2026-12-31 (tools/injections/kl0_census_rows.json):
    epcb_at_start_code fails test_epcb, register_not_stored test_register,
    area_flags_read_size test_areas_and_system_register (and nothing else
    here); the rest of the file's 11 fail test_espc CensusRows or
    test_esp_census Builtins (listed in CensusRows' header)."""

    def setUp(self):
        import csp_machine as CM
        self.CM = CM
        self.m = K.Machine(K.load_six())
        self.m.reset()
        # an operand cell after the instruction at 0 (blt 93's fourth operand)
        self.code = types.SimpleNamespace(id='test', cells={1: (1, 0x00, 0, 0x05000000)},
                                          t=types.SimpleNamespace(symbols=[]))

    def test_no_model(self):
        for op in (self.m.op_register, self.m.op_epcb, self.m.op_area_flags, self.m.op_set_system_register):
            with self.assertRaises(K.Refusal) as e:
                op(self.code, 0, 0, 1, 2, 0)
            self.assertEqual(e.exception.cause, 'opcode')
            self.assertIn('no PSI machine model attached', e.exception.detail)

    def test_register(self):
        m, c = self.m, self.code
        psi = self.CM.attach(m)
        m.x[0], m.x[1], m.x[2] = 0x48, 3, 77
        m.op_set_register(c, 0, 0, 1, 2, 0)
        m.x[3] = 0x48
        m.op_register(c, 0, 3, 4, 5, 0)
        self.assertEqual((m.x[4], m.x[5]), (3, 77))
        m.x[3] = 0x49
        with self.assertRaises(K.Refusal) as e:
            m.op_register(c, 0, 3, 4, 5, 0)
        self.assertEqual(e.exception.cause, 'machine')
        self.assertEqual(psi.registers, {0x48: (3, 77)})

    def test_epcb(self):
        m, c = self.m, self.code
        CM = self.CM
        psi = CM.attach(m)
        # do_set_epcb/4's word: block of context 2, + 0x40 + 7
        psi.write_physical(CM.CONTEXT_BLOCKS + 2 * CM.CONTEXT_BLOCK + 0x40 + 7, 1, 99)
        m.x[0], m.x[1] = 2, 7
        m.op_epcb(c, 0, 0, 1, 4, 0)
        self.assertEqual((m.x[4], m.x[5]), (1, 99))
        self.assertEqual(m.pc[1], 2)          # two cells
        m.x[1] = 0xac                         # epcb_entry/5's bound
        with self.assertRaises(K.Refusal):
            m.op_epcb(c, 0, 0, 1, 4, 0)

    def test_held_convert_flt(self):
        # held cells: pimmcsp##csp_mpsi_data_converter convert_flt/2 @4da-4ed
        # (a 1-vector, blt 38 its element 0's location, blt 73 writes the
        # word with kl0_tag's flt tag through it, blt 20 reads the element):
        # the integer's bits come back as a float (IEEE single 3fc00000 = 1.5)
        m = self.m
        code = m.code('pimmcsp##csp_mpsi_data_converter')
        y = K.Var()
        self.assertEqual(sum(1 for _ in m.solve((code, 0x4da), [0x3fc00000, y])), 1)
        self.assertEqual(repr(K.resolve(y)), '1.5')

    def test_areas_and_system_register(self):
        m, c = self.m, self.code
        psi = self.CM.attach(m)
        m.x[0], m.x[1], m.x[2] = 1, 12, 0x30
        m.op_set_area_flags(c, 0, 0, 1, 2, 0)
        m.x[2] = 0x400
        m.op_set_page_map_base(c, 0, 0, 1, 2, 0)
        m.x[2] = 0x500
        m.op_move_page_map(c, 0, 0, 1, 2, 0)
        m.x[2] = 64
        m.op_set_area_size(c, 0, 0, 1, 2, 0)
        m.x[2] = 128
        m.op_set_area_size_limit(c, 0, 0, 1, 2, 0)
        got = []
        for op in (m.op_area_flags, m.op_page_map_base, m.op_area_size, m.op_area_size_limit):
            op(c, 0, 0, 1, 3, 0)
            got.append(m.x[3])
        self.assertEqual(got, [0x30, 0x500, 64, 128])
        m.x[1] = 13
        with self.assertRaises(K.Refusal) as e:
            m.op_area_flags(c, 0, 0, 1, 3, 0)
        self.assertIn('blt c0', e.exception.detail)
        m.x[0], m.x[1] = 9, 5
        m.op_set_system_register(c, 0, 0, 1, 0, 0)
        m.x[0] = 9
        m.op_system_register(c, 0, 0, 0, 0, 0)
        self.assertEqual(m.x[0], 5)
        self.assertEqual(psi.system_register(4), self.CM.SYSTEM_REGISTERS[4])


if __name__ == '__main__':
    unittest.main()
