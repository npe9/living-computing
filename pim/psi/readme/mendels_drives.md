# `psi/`: MENDELS: the create step's drives and after (2026-11-28 to 2026-12-02, newest last)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 6663-7108 -->
**The create step's drives (2026-11-28).** The owner (2026-11-28,
in-session): "I think it's fine to write quickcheck style drives to
exercise the system and figure out what we need to implement. Better
than playing around with a half implemented gui." So `mendels_drive.py`
(OURS) drives MENDELS's bind phase from the create step's stop, one
action at each moment both sides are idle (mendels.PsiSide's `source`):
a click on a Top Menu item or a BIND-line item, a click on row K of the
pop-up last opened (the stand-in's temporary_menu opens at the mouse, 16
dots a row, OBSERVED), a name typed with RETURN, a click in the graphic
pane. Every action sequence and name is OURS input; the items are the
held menus'. Three uses:

    python3 -I psi/mendels_drive.py net                 the fixed net
    python3 -I psi/mendels_drive.py random SEED [N]     one seeded drive
    python3 -I psi/mendels_drive.py census FIRST COUNT [N] [--shrink]

The fixed net (`mendels_drive.NET`): an internal port p1, then a state s1,
each as manual.j §5 says ("[1] 図形エディタのcreateを★し，portを★ [2]
システムウィンドウで名前を入力 [3] 図形エディタ内の位置を決める", :338-340;
the state :346-348). A generated drive: N actions from
`random.Random(SEED)`. Its outcome is the stop's signature (process and
variable numbers dropped; for a run where every process waits, the
MENDELS frames the ESP device process waits in), and `--shrink` drops
actions greedily while the signature holds.

**What the drives found, and what was implemented.** Each of the same
kind as equal/2 (a built-in, a stand-in method, the reader), labelled:

- not/1 (and `\+`): espc refused it (19 MENDELS rows at the root, 11
  of kappa2, 7 of utter). KNOWN-PLAINTEXT: kappa2 VOL2.ESP:40
  `not(:mounted(Obj))` is kappa##kappaFLM_LOGICAL_volume $or$0/1
  @313-319, `c4 01 00 02` (try_me_else), `5f`, the send, `d6`
  (cut_env_fail), `c0` (trust_me), `f0`: `(G, !, fail ; true)` as a
  `$or$` of its own, numbered with the disjunctions in source order.
  `espc.expand_not` rewrites it so before split_repeat and number_ors.
- increment/2 and decrement/2: `Y = X + 1`, `Y = X - 1`
  (`espc.ARITH_BUILTINS`). increment KNOWN-PLAINTEXT: kappa2 hash.esp:312
  `increment(N,N1)` is pb_hash_stack reenter_one_by_one/6 @241-242 `a2
  00 02`, `blt 45 00 01 00` (add_constant), espc's cells for `N1 = N +
  1`; decrement INFERENCE, the mirror (subtract_constant, row 46).
- atomic/1: blt 14, a new kl0_opcodes.tsv row (167 rows). KNOWN-PLAINTEXT:
  kappa2 hash.esp:145 `atomic(Key),!,` is pb_hash_stack stack_hash/2
  @198 `14 00 00 00`; the held microcode's mnemonic table names 114
  ATMIC? (after NUMB? 113); the name PRINTED (program-e.tex:8916). Which
  terms it takes is INFERENCE (an atom or a number, DEC-10's atomic/1;
  not a string, OURS).
- retrieve_item/3 in the as_menu stand-in (extern.esp:131, :344
  `not(:retrieve_item(E_i_w,String,_))`): the item whose id is Id, failing
  when none has it; a string id matched by its characters (INFERENCE:
  the ESP manual's macro table says `==` compares strings by codes, and
  MENDELS's port ids are the names typed). USAGE selector, body OURS.
- get_mouse_dot_position/3 on the inferior pmacs_window: mendel_win.esp
  read_window/2 (:1118-1119) asks it of the window read/3 names as the
  source, here the system window mendel_pmacs (garnet_win.esp:733 asks
  the base). Its inner window's; a top pmacs_window's refused loudly
  (pimos_window inherits the row: the FEP census 1,560 -> 1,561 rows, the
  new one refused). INFERENCE, body OURS.
- `$` inside an atom in the stand-in reader (`test$p2` one atom).
  INFERENCE: extern.esp testname/2 (:408-414) reads `"test$"` joined to
  the name typed and goes on only when that reads; the ESP manual's
  notation table (program-e.tex:237-239) would not read it.

kappa2 against kappa.ptf, row by row against the equal/2 commit: 15,132
-> 15,181 compared, 1,783 -> 1,785 exact (kappaFLM_file illegal_check/2,
pb_pool_object get_all_sheet_name/2), no exact row lost; 'not/1',
'built-in increment/2' and 'built-in atomic/1' refusals 11, 6, 4 -> 0.
paragraph 1,717 -> 1,722 compared, 281 exact; utter 649 -> 685 compared,
133 -> 139 exact (qxt##objterm's six), none lost. MENDELS's package: 356
-> 209 refused. The scripted run, its tape and the live view are
unchanged (106 exchanges).

**The ranked gap list** (`census 1 40 8 --shrink`, 40 seeds of 8
actions, after the above). 34 seeds take all 8 actions and end with
MENDELS waiting: in a window's read (piping/2, bind_window/2,
system_io's name prompt, tsl_input), which is input, no gap; or, 3 seeds,
on a stream read straight from mendel_main, after the Top Menu's exit or
a phase change, whose menus (mendelmain.esp:465-470 `exit?`, :69-72
`Change phase ?`) are read as a last call. That those 3 are menu reads
and not the KL1 half's answer past the tape's end is INFERENCE; the
signature does not tell them apart. Ranked by what they block, the marker
loop first:

| stop | seeds | shortest |
|---|---|---|
| `set_marker_size/4` on the graphic window, from marker.esp read_marker/4 (:58-90) after create_marker. as_markers' set_marker_size/4, set_marker_position/4, draw_marker/2, erase_marker/2 and warp_mouse/3 are not stood in for an inferior window. Read from the source, not run: read_marker/4 then polls read_sense/2 in a `repeat` loop, as garnet_win.esp read_window/3 does (mendel_win.esp read_window/2 has the same poll commented out, :1115-1116, and reads with read/3) | 1, and the fixed net | pop-up row 4 (or), type `s1` |
| `directory:delete/4` not in the stand-in (path_name.esp delete_path_name/2 :116, from med_remake under garnet) | 2 | bind garnet, bind garnet, pop-up row 0 |
| gett/2 on text it cannot read: the stand-in reader refuses `in!` and `out?` loudly. The held code expects a failure: bind_win.esp buffer/2's second clause (`:error(#system_io,bind,2,[String]), !, fail`) and extern.esp testname/2 (:408-414, a name tested by reading it) go on to MENDELS's own error message when gett/2 fails. The names are OURS | 2 | pop-up row 0, type `in!`; pop-up row 5, type `out?` |
| setting.esp max_other/3 refused by espc: `MaxOther = (Class!x, Class!y)`, a slot inside a structure (the 'head term' refusals, 17 MENDELS rows at the root, the largest kind left) | 1 | pop-up row 0 (extern_port), type `p2` |

The fixed net stops at the first after its second action (the port's
name typed): **drawing any part of a net stops at set_marker_size/4**,
in the drives and for the owner in the live view alike.

**Decisions for the owner.** (1) Standing in the marker methods alone
would turn the loud stop into a read_sense/2 loop that never lets the
run go idle (a poll is always ready, so the drives' and the live view's
idle moments never come). Either read_sense/2 with nothing pending gives
the coordinator a turn (OURS), or the stand-in blocks until an event,
mouse moves included (INFERENCE that the screen is the same). Not done
here. (2) gett/2 on unreadable text: fail, as the held callers above
expect (INFERENCE), or keep refusing loudly; the reader is shared with
the login files' path, so not changed here.

The rest of MENDELS's refusals by root: 'head term' 17,
new_stack_vector/2 6, unbound input 4, minus/2 3, value 3, `=\=` 2,
divide_with_remainder/4 2 (blt 44 is a kl0 row; espc does not emit its
two cells), dynamic slot name 2, float constant 2, frozen/2 1,
arithmetic immediate 1.

Tests: `test_mendels_drive.py` (9 tests, about 45 s): the fixed net and
four shortest sequences pinned to their stops (EXTERN, GARNET,
BAD_NAME, MOUSE), seeds 4 and 15, the generator's determinism and its
actions' ranges, shrink() on a three-action sequence, retrieve_item/3 on
the extern port window's class (an atom id, a new string by its
characters, two misses); test_espc NotIncrementAtomic (not/1 and `\+`
cell for cell the hand-written `$or$`, increment and decrement as `+ 1`,
`- 1`, atomic/1 `blt 14`; on kl0, `[]` atomic; not/1 in a
slot-initialisation body) and test_kappa2, test_counts (the counts
above), test_fep_census and the two census tests after it (1,561 rows);
test_kl0 (167 rows); test_mendels test_package (209). psi/esp_census.py's
refused counts move with espc (not changed here). Injections, OBSERVED 2026-11-28
(`tools/inject_run.py tools/injections/mendels_drives.json`):

| injection | failed |
|---|---|
| not/1 left refused | test_cells, test_extern, test_kappa2, test_on_kl0, test_package, test_seeds, test_shrink, test_slot_init |
| not/1 without its cut (`G, true, fail ; true`) | test_cells, test_on_kl0, test_slot_init |
| increment/2 subtracts | test_cells, test_on_kl0 |
| decrement/2 adds | test_cells, test_on_kl0 |
| not/1 not expanded in slot-initialisation bodies | test_slot_init |
| atomic/1 takes a list | test_on_kl0 |
| retrieve_item/3 removed | test_extern, test_retrieve_item, test_seeds |
| retrieve_item/3 finds nothing | test_retrieve_item |
| retrieve_item/3: string ids by `==` (storage) | test_retrieve_item |
| pmacs_window get_mouse_dot_position/3 removed | test_mouse |
| its top form fails instead of refusing | test_fep_census |
| `$` not in atoms | test_extern, test_seeds |

(Re-run 2026-11-30, MENDELS's recommended gaps: all 12 caught; three gain
tests added since: "not/1 left refused" also test_garnet, test_in,
test_net, test_or; "retrieve_item/3 removed" and "`$` not in atoms" also
test_in.  Nothing lost.)

Labels: the drives, the net, the names and the generator OURS; the
signatures and the shrink OURS; not/1 and increment/2 KNOWN-PLAINTEXT,
decrement/2 INFERENCE; atomic/1 KNOWN-PLAINTEXT (the terms INFERENCE);
retrieve_item/3, get_mouse_dot_position/3 and `$` INFERENCE.

Open: the four stops above, the marker loop first (it is the drawing).

**The marker stop and after (2026-11-30).** The owner's two decisions
("Go"), carried out; narrative in the commit messages a29355b3, 222acd96
and the next.

- read_sense/2 (basic_window.esp, RECONSTRUCTED-FROM-MANUAL TM-125 p18):
  the next input's data, else `:give_way(#process)` (kl0.py
  process_give_way, OURS scheduling) and `'$$nil'`; MENDELS's polling
  loops run as written. No input from the idle hook: stop 'would
  suspend', signature `polls: ...`.
- Marker methods (as_markers.esp, INFERENCE): set_marker_size/4,
  set_marker_position/4, draw_marker/2, erase_marker/2, warp_mouse/3
  (coordinator.esp, OURS). Not done: a shown marker is not redrawn with
  its window; the live view does not warp the host pointer.
- gett/2 on unreadable text FAILS (mendels_simpos.py, INFERENCE from
  bind_win.esp buffer/2, extern.esp testname/2), the text named in the
  drive's signature. The login reader still refuses (test
  test_login_reader_still_loud); tape re-recorded identical, 106 of 106.
- as_graphics.esp (INFERENCE, drawing OURS): the graphic window's draw_*
  methods, draw_polygon/5, paint/5, kept and redrawn with the window.
- wildcard string/4 (mendels_simpos.py, INFERENCE), directory delete/4
  (simpos_files.py, HELD-SOURCE path_name.esp:116), espc hoist_slots (a
  slot read inside a structure, setting.esp:273, KNOWN-PLAINTEXT: two
  kappa2 predicates now exact, kappa2 15,181 -> 15,210 compared, 1,785 ->
  1,787 exact, paragraph 1,722 -> 1,728 compared, none lost): MENDELS
  refused 209 -> 193. not_equal/2 is not called; `=\=` stays refused
  (no witnessed cells).

The fixed net draws (port p1, state s1): docs/simpos/screens/
mendels_net.png. Live: `python3 tools/simpos_live.py live --program
mendels --pre psi/live_sessions/mendels_net.script --pimos COPY.pkl`.

Ranked gaps (census, 100 seeds, after the above): standard_output_file
create/3, MENDELS writing a file (3 seeds; med_util.esp:120); every other
seed waits for input or polls for a place.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_marker.json`):

| injection | failed |
|---|---|
| read_sense_no_give_way | test_in, test_move, test_net, test_or, test_poll, test_seeds |
| read_sense_blocks_until_event | test_in, test_move, test_poll, test_seeds |
| give_way_no_hook | test_move, test_net, test_or |
| warp_mouse_no_move | test_warp_mouse |
| marker_not_drawn | test_move |
| gett_refuses_again | test_bad_name, test_gett_fails, test_in, test_or |
| drawings_not_kept | test_net |
| arc_negative_angle_kept | test_net |
| wildcard_matches_all | test_wildcard |
| slot_hoist_off | test_compiled, test_extern, test_on_kl0, test_package, test_seeds |
| delete_removed | test_garnet |
| polygon_removed | test_or |
| paint_not_drawn | test_or |

(Re-run 2026-11-30, MENDELS's recommended gaps: 13/13 caught; two gain:
slot_hoist_off also test_garnet, delete_removed also test_mdl.  Nothing
lost.)

**MENDELS writes a file (2026-11-30).** The owner's decision ("go"):
standard_output_file stood in, writing into the PSI's simulated file
store (psi/simpos_fs.py's tree, the one the FEP bridge serves; ref/pimm
untouched).  No held archive defines the class (every IFS archive
searched; morphana's `_simpos/` has only a Unix `#standard_out`).

- psi/standin/standard_output_file.esp (attributes only) and kl0 models
  in psi/simpos_files.py, each with its LABELS entry: create/3 (a
  pathname string: absolute, `alias:name` or a bare name; a NEW
  binary_file, the next version of the name, INFERENCE TR-524 PDF p9; a
  missing parent FAILS, INFERENCE from the callers' next clauses,
  med_util.esp:117-124, tsl_input.esp:1144-1153), putl/2 and putl/1
  (newline 0x000a, INFERENCE as standard_io_buffer putl/2), putt/2 and
  close_output/1 (the text becomes the file's contents on close,
  INFERENCE window.md :1663; bodies OURS).  Callers: interf.esp:31-40,
  med_util.esp:117-136, tsl_input.esp:1147, cpro_sys.esp:159.
- putt/2's text (simpos_files.unparse) is KNOWN-PLAINTEXT: the held
  mendels/example1-3.med, which MENDELS's own save_file/7
  (med_remake.esp:411-418, `:putt(File, SaveData)`, `:putt(File, '.')`)
  wrote, are reproduced byte for byte from their read terms: no spaces,
  the comma term bare at the top and bracketed as a list element, the
  `.` bare.  Other atoms quoted, `-N`, `_`: OURS.  standard_io_buffer
  putt/2 (mendels_simpos.py) uses it too since 2026-11-30 (below).

What GARNET writes (test_mendels_drive.py GARNET_FILES):
`>sys>user>MENDELuser>TEMP>$current.med.1`, 28 bytes (14 codes),
`[],[""],[],[].` (an empty net; the same shape as example3.med).  It
then stops at bind_win.esp's `:setting_refresh(#draw_graphics, ..)`,
which espc refuses (draw_graph.esp: divide_with_remainder/4 has no
witnessed opcode; a float in a clause head).

Ranked gaps (census, 100 seeds, 8 actions, --shrink, after the above):
setting_refresh/2 (2 seeds, GARNET), object_mdl write_mdl/1 (1 seed, 75:
espc refuses `FreeMethL == []` with FreeMethL never bound, object_mdl.esp
:88, a slip in the held source; write_mdl/1 writes the .mdl through
cpro_sys tell/2, a standard_output_file); every other seed waits for
input or polls for a place.  Both need an owner decision on espc (an
unwitnessed opcode, as `=\=`; `==` on an unbound variable), not a
stand-in.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_output_file.json`; re-run after the next gaps
below, putl's newline now before the line, so putl_no_newline's old
text, putl_newline_after (the earlier layout) and
putl_newline_on_empty_file are of that code; test_mdl and
test_io_buffer_putt are new):

| injection | failed |
|---|---|
| create_not_stood_in | test_garnet, test_mdl, test_models_labelled, test_output_file |
| create_same_version | test_output_file |
| create_missing_parent_refuses | test_output_file |
| putl_no_newline | test_mdl, test_output_file |
| putl1_writes_nothing | test_output_file |
| putl_newline_after | test_mdl, test_output_file |
| putl_newline_on_empty_file | test_mdl, test_output_file |
| putt_ascii_codes | test_garnet, test_mdl, test_output_file |
| putt_comma_always_bracketed | test_garnet, test_io_buffer_putt, test_mdl, test_output_file, test_putt_known_plaintext, test_putt_save (2026-11-30) |
| putt_comma_never_bracketed | test_io_buffer_putt, test_output_file, test_putt_known_plaintext, test_putt_save (2026-11-30) |
| putt_symbol_atom_quoted | test_garnet, test_io_buffer_putt, test_mdl, test_output_file |
| close_writes_nothing | test_garnet, test_mdl, test_output_file |

**MENDELS's next gaps (2026-11-30).** The owner's five decisions ("Go"):

1. divide_with_remainder(X, Y, Q, R) compiles (espc.BUILTINS) to blt 44
   X Y Q and a cell whose high byte is R.  The brief called it
   unwitnessed; it is not: name and order PRINTED (program-e.tex
   :7194-7195, `X div Y` / `X mod Y`), the instruction KNOWN-PLAINTEXT
   (kl0_opcodes.tsv row 44, bar_v.esp:333), and the call form
   KNOWN-PLAINTEXT: with it espc's cells equal the held ones for kappa2
   tbd.esp:525-526 get_line_column/8 (Q and R named) and KP_BFMBHT.ESP
   :506 get_hash_value/3, eight kappa2 predicates exact in all.  kl0's
   signs: the quotient truncated toward zero, the remainder with the
   dividend's sign (INFERENCE: nothing held or printed states it; KLIC's
   C `/` and `%`, a hardware signed divide); a zero divisor refuses.
   (divide/3 and divide_constant still refuse a negative operand.)
2. A float in a head is a pool constant got by pmi 29 (espc.pool_term,
   kl0.build): KNOWN-PLAINTEXT inside a structure (kappa2 pb/kcm.esp:2756
   `{3.14}`, `29 01 ed 41` to the pool's svec [flt 0x4048f5c3]); a bare
   float the same, INFERENCE.  draw_graph.esp my_cos/2 and its $or$32/3
   compile; held paragraph##wshell_buffer create/2 (a pool float) runs.
3. `X == Y` with X found nowhere else (object_mdl.esp:88 `FreeMethL ==
   []`) puts X as a new variable (pmi a1 R R) and compares, so it fails.
   KNOWN-PLAINTEXT form: ICOT's compiler gave the same slip in
   KP_UPTSTR.ESP:95-98 (search_ch_loop/6's [a|List] clause) `pmi a1 06
   06` then the compare (@2af-2b1).  Ten kappa2 slips compile; `\==` and
   a variable bound later still refuse.
4. Owner-confirmed: the contents are written on close_output/1, and an
   existing name gets a new version (simpos_files.py labels, the
   stand-in's header).  No "G8" tag is written anywhere in pim/.
5. standard_io_buffer putt/2 writes simpos_files.unparse's text.  A
   functor that is no plain name is quoted (`'::'(mendel,example1)`,
   OURS): written bare, psi/esp_reader.py cannot read it back and the
   PIMOS-string path (test_adapter_off) took another branch.  The tape
   re-recorded (tools/mendels_retape.py) after all of this: 106
   exchanges, identical to psi/mendels_tapes/doc.json byte for byte.

Found on the way (both needed by the drives, both labelled):

- `==` (blt 62/65, kl0.same_term) compares lists and vectors element by
  element: vectors PRINTED (program-e.tex:7176-7177, "'==' succeeds
  only if the number of elements is equal and each element is '=='"),
  lists INFERENCE.  Before, kl0 compared them by storage, so
  tsl_input.esp:1000 `AllTSLString \== [empty]` held for a fresh
  [empty] and MENDELS wrote the atom `empty` as a TSL string.  Strings
  keep TM-388's storage rule.  The kl0 census moves only by the pool
  float (wshell_buffer create/2).
- standard_output_file putl writes the newline BEFORE its line, none on
  an empty file (simpos_files.output_line): KNOWN-PLAINTEXT, the held
  mendels/example1-3.mdl that write_mdl/3 wrote (`;\n\ndec\n
  fmethods(`, method lines `):-\n                true |`, `\nend.` with
  no newline after); the empty-file rule INFERENCE (the files begin
  `object` although write_mdl's first write is `:nl`).  putb/3 (the
  first Len characters, window.md :447 USAGE) and putc/2 (one
  character, PRINTED Giho 8609 p20) stood in.

Stops now (test_mendels_drive.py): GARNET past setting_refresh/2 to
`no method: instance mendel##one_all_data:refresh_data/1` (display_data
_manager's refresh_data/1 refused: start_xy_width_xy/4 calls minus/2);
MDL (seed 75 shrunk) writes `TEMP>$current.mdl.1`, 286 bytes, the empty
net's module, then mdl_check reads it back and stops at
standard_input_file get_parsing_operator/2.  Its junk section has one
empty line more than the held example3.mdl (junk [""] too): wt_string
([""],_) does not match a fresh [""] since strings unify by storage, so
ICOT's system matched it (open: an empty string, or the junk's origin).

Ranked gaps (census, `mendels_drive.py census 1 100 8 --shrink`, after
the above): one_all_data refresh_data/1 (2 seeds, GARNET's: minus/2, a
built-in with no row), standard_input_file get_parsing_operator/2 (1
seed, 75: mdl_check reading the .mdl back); the other 97 seeds wait for
input (piping/2, system_io, bind_window, ...) or poll for a place.

MENDELS refused 193 -> 136 (divide_with_remainder 193 -> 189, floats
-> 141, `==` -> 136).  kappa2 exact 1,787 -> 1,797, paragraph 281 ->
282, utter 139 -> 144; no exact predicate lost.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_next_gaps.json`; test_espc.py's
MendelsNextGaps, test_kappa2, test_counts, test_census, test_kl0's
census, test_mendels's package and adapter_off, test_mendels_drive.py):

| injection | failed |
|---|---|
| dwr_not_a_builtin | test_divide_cells, test_divide_held, test_divide_signs, test_garnet, test_kappa2, test_package |
| dwr_floor | test_divide_signs |
| dwr_outputs_swapped | test_divide_signs |
| flt_not_ground | test_census, test_counts, test_divide_cells, test_float_head, test_garnet, test_kappa2, test_package |
| flt_pool_not_built | test_census, test_float_head |
| never_bound_refused | test_divide_cells, test_kappa2, test_mdl, test_never_bound, test_package |
| never_bound_also_not_identical | test_never_bound |
| never_bound_any_first_use | test_adapter_off, test_bad_name, test_extern, test_garnet, test_in, test_kappa2, test_mdl, test_mouse, test_move, test_net, test_never_bound, test_or, test_poll, test_retrieve_item, test_same_term, test_seeds, test_shrink |
| same_term_lists_by_storage | test_mdl, test_same_term |
| putb_whole_string | test_output_file |
| putc_not_stood_in | test_mdl, test_output_file |
| io_buffer_putt_comma_bracketed | test_io_buffer_putt |
| functor_symbol_bare | test_adapter_off, test_io_buffer_putt |

(2026-11-30, the round below: never_bound_also_not_identical is dropped,
`\==` taking the form is now the real behaviour; never_bound_refused's
patch moved to the NEVER_BOUND_OPS line.)

**MENDELS's recommended gaps (2026-11-30).** The owner's six decisions
("Do recommended"), each with its evidence class:

| # | change | evidence |
|---|---|---|
| 1 | two EMPTY strings of one element type unify (kl0.Machine.unify); `==` keeps the storage rule | INFERENCE from KNOWN-PLAINTEXT: the held mendels/example3.mdl's junk section (junk [""]) has no line for its string, so object_mdl.esp wt_string([""],_) matched a fresh [""] on ICOT's system |
| 2 | minus(X, Y) is blt 47 X ^Y (espc.BUILTINS, kl0 op_minus, kl0_opcodes.tsv row 47) | the instruction KNOWN-PLAINTEXT (asked for as an inference; a witness turned up): kappa2 ROEDIT.ESP:92-94 `-Length` is kappa##kappaRDO_edit get_substring/4 @97 `47 00 04 00`, @9b `47 00 00 00`; 30 held blt 47 cells, all `47 X R 00`.  Name HELD-SOURCE (cil src/cil_kl0.esp:166,377) and the held microcode's mnemonic MINUS at 147.  The call by name compiling to it INFERENCE; floats INFERENCE |
| 3 | standard_input_file get/set_parsing_operator/2 (standin/standard_input_file.esp) | OURS body, as standard_io_buffer's; selector USAGE (mdl_ckutil.esp:230-288 from mdl_check.esp:66; window.md §3) |
| 4 | a never-bound `\==` side is put as a new variable (pmi a1 R R), then blt 65: it succeeds (espc NEVER_BOUND_OPS) | the form KNOWN-PLAINTEXT for `==` (KP_UPTSTR.ESP:95); for `\==` INFERENCE: no held singleton (kappa2, paragraph, utter rows unchanged) |
| 5 | the held example1-3.save are a second unparse check, read back byte for byte (test_putt_save); esp_reader reads `-N` | KNOWN-PLAINTEXT (MENDELS's own files; `(0,-1)`); they end with no `.`; which predicate wrote them is not located in the held source (their body is data_io.esp save_data/2's), so putt/2 as their writer is INFERENCE from the layout |
| 6 | standard_io_buffer putl/2 writes the newline BEFORE its line, none on an empty buffer | the layout KNOWN-PLAINTEXT for standard_output_file (the held .mdl); for the buffer INFERENCE.  Every held MENDELS caller resets the buffer before one putl/2 (bind_win.esp:347, esp_device.esp:158,165, extern.esp:717,1236,1438, ...).  The PRINTED example (program-e.tex 6733-6745) still holds |

Results.  MENDELS refused 136 -> 123 (all from minus/2; `\==` moves
none); kappa2 exact 1,797 -> 1,797 (4 rows move from "held uses an
unwitnessed opcode" to "other"), paragraph 282, utter 144: no exact row
lost, by row set.  esp_census rows examds, seqanal, euod, fuzclust and
cil move with minus/2 (--write).  The tape re-recorded: 106 exchanges,
identical to psi/mendels_tapes/doc.json byte for byte.

Stops now (test_mendels_drive.py): GARNET runs the garnet command to its
end (display_data_manager refresh_data/1 compiles) and MENDELS waits in
bind's read (GARNET_STOP); test_shrink moved to EXTERN, since GARNET's
first two actions now reach the same wait.  MDL (seed 75 shrunk) writes
the .mdl (284 bytes, its end example3.mdl's: MDL_HELD_JUNK), passes
get_parsing_operator/2 and set_mdl_operator/1's pool, and stops in
gett/4: psi/esp_reader.py has no `;` (or `object`, `dec`, ...), a loud
refusal.  The next gap there is an operator-aware reader that consults
the pool.

GARNET_FRAME pins the frame at that wait (153,439 dots); GARNET's first
two actions alone reach the same wait with another frame (153,071), so
the pin shows the third action's work.  The empty net does not give
minus/2 a value that shows: of the minus injections only the refusal
(minus_not_a_builtin) fails test_garnet; minus_no_negation and
minus_float_refused fail MendelsMinus only (OBSERVED).  `\==` moves no
MENDELS refusal: its three "unbound input" refusals are db realloc/1,
flat_mdl get_port_name_list/2 and switch_data chkLink/2, none a `\==`;
no MENDELS predicate needs the `\==` form today.

Not done here: `-X` on a non-constant still refuses in espc.classify
(espc.py "unary minus on a non-constant"), though the witness above shows
ICOT compiled it to blt 47; the two kappa2 rows that moved to "other"
(kappaMDM_table_update delete_table/3.35#2, kappaRDO_term_converter
get_integer_info/2) hold blt 47 where espc emits something else.  asm/pu_sysinit.py's mnemonic-table pin moves
kl0 (161, 131, 53, 64) -> (162, 132, 53, 64) with row 47 (MINUS a hit);
asm/ was out of this round's scope, so that one-line pin is the lead's.

Ranked gaps (census, `mendels_drive.py census 1 100 8 --shrink`, after
the above): one loud stop is left, standard_input_file gett/4 on the .mdl
(1 seed, 75: psi/esp_reader.py without the operator pool, `;` the first
token it cannot read).  The other 99 seeds end waiting for input or
polling: piping/2's read (46), system_io in bind (15), bind's read (12,
GARNET's now among them), e_i_w_controler (8), phase_window (5),
mendel_main (3), gett/2 failing on OURS names (`in!`, `out?`: 6), and
one each elsewhere.  No seed stops at one_all_data refresh_data/1 or at
get_parsing_operator/2 any more.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_recommended.json`; test_espc.py's MendelsMinus,
MendelsNextGaps, test_kappa2, test_counts, test_census, test_mendels_drive.py,
test_mendels's io_buffer_printed, package and adapter_off, test_kl0's
census and StringIdentity, test_esp_census.py):

| injection | failed |
|---|---|
| empty_strings_by_storage | test_empty_strings_unify, test_mdl |
| empty_strings_any_type | test_empty_strings_unify |
| minus_not_a_builtin | test_garnet, test_mendels_anchor, test_minus_cells, test_minus_values, test_package |
| minus_no_negation | test_minus_values |
| minus_float_refused | test_minus_values |
| never_bound_ne_refused | test_divide_cells, test_never_bound |
| input_file_no_parsing_operator | test_mdl |
| reader_no_negative | test_putt_save |
| buffer_putl_newline_after | test_bad_name, test_gett_fails, test_in, test_io_buffer_printed, test_or |

(9 of 9 caught; the tree byte-identical after, `git status` clean.)

<!-- end verbatim -->

**MENDELS's operator pool (2026-11-30).** Handoff pim-2026-11-30b item
2: standard_input_file gett reads with the file's operator pool.

- The pool: kl0.py input_pool hands the reader the entries of the file's
  pool (standin/operator_pool.esp, newest first) once
  get_parsing_operator/2 made one; psi/esp_reader.py read_terms(K, text,
  pool) reads with them (OpReader: prefix fx/fy, infix xfx/xfy/yfx,
  postfix xf/yf, one name holding several; symbol-character atoms; `-N`
  after an operand is the infix `-`, INFERENCE; an operator read as an
  atom has its highest priority, OURS; the parse the standard
  operator-precedence one with backtracking, OURS).  Without a pool
  nothing changes (the login files, the debugger, standard_io_buffer).
- The tables HELD-SOURCE, MENDELS's own: mdl_ckutil.esp:230-288
  set_mdl_operator/1 (57 operators, `;` both xfy and xf) and
  mdl_input.esp:49-62 set_op/1 (those, with object/dec/body/junk/meth
  replaced by fx 1180 / fy 1120: 54).  Seed 75 reaches set_op/1's:
  phase.esp:67-75 expand_mdl/0 is write_mdl, `:set(#mdl_input)` (read/3:
  gett/4 on the .mdl), `:expand_mdl(#expand_mdl)`.  (The stop was
  described above as mdl_check's read; it is mdl_input's, which sends
  mdl_check's set_mdl_operator/1 first.)
- The term shapes KNOWN from held source: mdl_ckutil.esp:39-61
  mdl_to_division/3 (`{object,{dec,Dv,_}}`, `{body,_,{meth,_}}`) under the
  first pool, mdl_input.esp:121-180 set_data/4 (`object(';'({_,OM,IP,OP},
  Tail))`, `dec(Dec)`, `';'(fmethods(F),Tail)`, `body(SubObj)`) under the
  second; the three held example*.mdl and the empty net's .mdl read to
  them (test_mendels_drive.py test_mdl_held_read, MDL_READ,
  MDL_INPUT_READ).
- The default pool stays empty (OURS): no held SIMPOS body gives it and
  the ESP manual's system-operator table is not on disk here.  INFERENCE
  that SIMPOS's was not empty: mdl_ckutil.esp:290-294 add_operator/4 falls
  back to remove_operator then add_operator.
- Open then: standard_io_buffer gett/2 does not consult its pool (extern.esp
  :99-102 adds `!`, `?`, `$` there; consulting it would move the pinned
  `gett/2 failed on 'in!'` stops: an owner decision); a syntax error with
  a pool still refuses loudly (mdl_check.esp ck_gett/4's second clause
  suggests gett/4 fails there: an owner decision).  Both decided
  2026-12-01 (owner, in-session: "Yes to both"): see "The two
  operator-pool decisions" at the end of this page.

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.

Stop now (test_mendels_drive.py MDL_STOP, seed 75 shrunk, 3 actions):
gett/4 reads the .mdl with set_op/1's pool (test_mdl checks the pool),
read/3's first clause runs to its end (set_data/4, method_outmethod/2,
freeze/2: mdl_input's data slot holds the empty net's
`[[],[],[],[],[],{states,[],[]},[],[],[]]`, test_mdl MDL_INPUT_DATA;
only that clause sets it), and MENDELS stops at `no method: class
mendel##expand_mdl:expand_mdl/1 is not in the class`: espc refuses
expand_mdl/1, which calls sub_obj/9 -> subObj/10 -> mk_pipe_meth/5
(expand_mdl.esp:291-296, a backquoted `(Name/_)` in a head, `N+1` as an
argument: "cannot put a void").

Ranked gaps (census, `mendels_drive.py census 1 100 8 --shrink`, after
the above): one loud stop, expand_mdl/1 refused by espc (1 seed, 75).
The other 99 as before: piping/2's read (46), system_io in bind (15),
bind's read (12), e_i_w_controler (8), phase_window (5), mendel_main (3),
gett/2 failing on OURS names (`in!`, `out?`: 6), one each elsewhere.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_operator_pool.json`; test_mendels_drive.py,
test_mendels's package and adapter_off):

| injection | failed |
|---|---|
| pool_ignored | test_mdl |
| postfix_dropped | test_mdl_held_read, test_reader_operators |
| xfy_read_as_yfx | test_mdl, test_mdl_held_read, test_reader_operators |
| priorities_ignored | test_mdl, test_mdl_held_read, test_reader_operators |
| oldest_entry_wins | test_reader_operators |
| minus_digits_always_a_number | test_reader_operators |
| pool_applied_without_pool | test_mdl_no_pool_still_loud |

(6 of 6 caught; the tree byte-identical after.)

**expand_mdl/1 and unary minus (2026-11-30).** Seed 75 stopped at
`no method: class mendel##expand_mdl:expand_mdl/1 is not in the class`:
espc refused mk_pipe_meth/5 (expand_mdl.esp:291-296), so expand_mdl/1,
sub_obj/9 and subObj/10 were refused with it.  The cause was the
back-quote, not `N+1`: an arithmetic argument already compiled (TM-388
p.71's own example: `q((X-2)-(Y-3))` -> subtract, subtract, subtract,
then q).  espc made `(Name/_) the structure {'`', Name/_} and then tried
to compute the division, whose operand is void ("cannot put a void").

| # | change | evidence |
|---|---|---|
| 1 | `(T) is T with only its top-level macro suppressed: `(Name/_) is the structure '/'(Name, _); T's arguments are expanded as usual (espc.classify, quoted()) | PRINTED: TM-388 §3.7.2 (5) "Suppression of macro expansion", p.71 (PDF p.83, no text layer: page image read): "`(term) Suppresses expansion of only top-level macros in the term. The deeper-level macros are expanded", with `q(`((X-2)-(Y-3)))` -> subtract(X,2,A), subtract(Y,3,B), q(A-B) |
| 2 | ``(T) suppresses every macro in T; the reader gives `` as two nested back-quotes, read as the one symbol | PRINTED, same page: "``(term) Suppresses expansion of macros in the term and treats the term as is".  The two-nested reading OURS.  KNOWN-PLAINTEXT for ``: kappa2 KP_POOLDSK.ESP:284-285 `Condition = ``(key = Key_string)` (kp_kappa_pool make_condition_from_key/2) is exact against the held cells with it (refused before) |
| 3 | the back-quote in a with_macro class: MacroBank.expand leaves ``(T) alone and expands `(T) only below T's functor (it refused the predicate before, 'macro rule') | p.71 as above; the bank expansion's top-down order TM-388 §3.7 (espc's already) |
| 4 | `-X` on a non-constant is blt 47 X R 00 (classify 'neg', Body.negate): R is X's register at X's last use, else PREFER or the lowest free one, with no copy first | PRINTED: TM-388 §3.7.2 (2) "Arithmetic operations" table, p.69 (PDF p.81, page image): object pattern `-X`, generating predicate minus(X, Y), expanded pattern Y, "Reverse sign".  KNOWN-PLAINTEXT: kappa2 ROEDIT.ESP:92-94 (get_substring/4 clause 2) held @97 `47 00 04 00` (Length still live: a fresh register) and @9b `47 00 00 00` (its last use: over itself); espc now emits both and every other cell of that clause but new_string's (`1c 05 04 05` for the held `1c 04 04 05`, espc's S = T form, an older open choice).  The register rule beyond those two cells OURS |

Results.  MENDELS's package refusals 123 -> 92 (`(T) 123 -> 101,
expand_mdl.esp's chain among them; `` 101 -> 92, the mdl_ckgp/mdl_cksyn
``((OrNm/or)) heads, 'head term' 3 -> 0; `-X` moves none in MENDELS).
kappa2, row by row, each change alone against the one before: `(T) and
`` 15,443 compared, 1,797 exact, 25 rows closer (other -> registers 9,
-> moves and environment 13, -> clause order 3: pb_make_search_condition
and_loop/4's $or$s, kappaSDT search_data_table/7's, kappa_update_tool
goal/5, four pb_kappa_command_manager rows); `-X` 15,452 compared, 1,797
exact ('arithmetic -X' 7 -> 0: cut_extent/4, delete_table/3, the row the
recommended-gaps round named, search_before/9 and its four $or$s,
page_up/5 and its $or$); the bank back-quote 15,555 compared, 1,798 exact
('macro rule' 40 -> 0, every one a back-quote; make_condition_from_key/2
refused -> exact; 33 refused rows and 70 $or$s now compared).  No exact
row lost; paragraph 1,730/282 and utter 718/144 unchanged.  esp_census
(--write): refused 15,464 -> 13,931 over all rows; 'arithmetic -X' gone
from every row (cil 849 -> 587, gog_esp 1,107 -> 930, gog_kl1 924 ->
767, cal_esp 889 -> 443, chal 295 -> 192, examds, seqanal, euod,
fuzclust, ...).  Pins moved: test_espc test_kappa2 (15,555, 1,798;
'macro rule' none), test_mendels test_package and test_esp_census
test_mendels_anchor (92).

Stop now (test_mendels_drive.py MDL_STOP, seed 75 shrunk, 3 actions):
expand_mdl/1 runs to its end (expand_mdl.esp:22-45: melt, the or/out/
methods, sub_obj/9, :setting_refresh(#draw_graphics, Graph), its junk
slot `[end,[]]` and data slot `[[],[],[],[],[],[]]`, MDL_EXPAND_SLOTS),
phase.esp resume_graph/5 runs, and MENDELS waits in the phase window's
read: `waits: mendel##phase_window < mendel##bind_window`, no longer a
loud stop.  Seed 75 with 8 and 16 actions ends there too; with 30, in
piping/2's read.

Ranked gaps (census, `mendels_drive.py census 1 100 8 --shrink`, after
the above): no loud stop in 100 seeds.  All 100 wait for input or poll:
piping/2's read (46), system_io in bind (15), bind's read (12),
e_i_w_controler (8), phase_window under mendel_main (5), mendel_main (3),
gett/2 failing on OURS names (`in!` 3, `out?` 3), and one each elsewhere
(seed 75's phase_window < bind_window among them).  The next loud stop
needs other drives (longer, or the phase menu's items after expand_mdl).

Not done here: `X = f(A+1)` (an arithmetic macro inside a structure
unified with a variable) still refuses as 'head term' (seen while
testing `(f(A+1)); TM-388 p.64 puts its generating predicate before the
goal).  asm/pu_sysinit.py's mnemonic-table pin (row 47) stays the lead's.

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.

Injections, OBSERVED 2026-11-30 (`tools/inject_run.py
tools/injections/mendels_expand_mdl.json`; test_espc.py's UnaryMinus,
BackQuote, MendelsMinus, test_kappa2; test_mendels_drive.py's test_mdl,
test_seeds, test_garnet; test_mendels's test_package;
test_esp_census.py's test_mendels_anchor):

| injection | failed |
|---|---|
| backquote_kept_as_structure | test_compiled, test_double, test_head, test_kappa2, test_mdl, test_mendels_anchor, test_mendels_expand_mdl, test_mk_pipe_meth, test_package, test_top_level_only |
| double_backquote_read_as_two | test_compiled, test_double, test_kappa2, test_mendels_anchor, test_mendels_expand_mdl, test_package |
| double_backquote_shallow | test_compiled, test_double |
| single_backquote_deep | test_top_level_only |
| bank_backquote_refused | test_kappa2 |
| unary_minus_refused | test_compiled, test_kappa2, test_values, test_witness_cells |
| unary_minus_copies_first | test_witness_cells |
| unary_minus_never_in_place | setUpClass (UnaryMinus's compile), test_kappa2, test_minus_held |

(8 of 8 caught; the tree byte-identical after.)  Tried, not kept:
bank_double_backquote_expanded (MacroBank.expand expanding inside ``(T)
as if it were `(T)) fails nothing: no kappa2 bank rule matches inside a
held `` term, so no test can catch it on the held source.


**MENDELS's phase drives (2026-12-01).** The 100-seed census (8
actions) had no loud stop; seed 75 waited in phase.esp resume_graph/5's
`exit?` menu after expand_mdl.  Drives that follow the manual further:

- After expand_mdl, the `exit?` menu's `yes` (a screen prompt, OURS
  input: `popup` 0) returns to piping/2's read; manual.j:223 [3] the
  graphic editor's exit then reaches the Top Menu (phase.esp top_menu/0);
  manual.j:279-284 (5) execute there writes MENDELS's own `ERR: Current
  is root` (mendelmain.esp phase/2 execute's second clause: the empty net
  has no current part) and the Top Menu waits again; manual.j:260 (3) tsl, `Change
  phase?` yes, waits in tsl_input.  No loud stop on these.
- EXPAND (test_mendels_drive.py, pinned), manual.j:226-230
  《作成中のオブジェクトの修正》 with the library's example1: a click in
  the graphic pane closes the open `create` menu (OURS), [2] the
  library's first row (the new fixed-only action `('library', K)`,
  mendels_drive.py; rows OBSERVED at (60, 293 + 16 K)), [3] select (its
  menu's first item, lib_win.esp:17-23), [4] a click places the part
  (drawn: a circle named example1), [5] the part, then expand
  (graph_win.esp:27-35 subobj's fourth item).  manual.j:236-240 ((2):
  a part reused is made "exactly as" an atomic object) is why a library
  part is a fair first object.

| # | stop | change | evidence |
|---|---|---|---|
| 1 | `no method: class mendel##top_down:expand/3 is not in the class` (espc refused top_down.esp:238-246 read_load_menu/3's `Command2 =\= abort`, 'no witness of what it compiles to', and expand/3, expand_process/3, set_expand_display_data/4 with it) | `X =\= Y` compiles to blt 65 X Y, as `X \== Y`; its never-bound side (a variable written nowhere else) is put as a new variable first, as for `==`/`\==` | PRINTED: TM-388 p.67 (PDF p.79, page image) table: `X =\= Y` generating predicate not_identical(X, Y); program-e.tex:7161-7168.  KNOWN-PLAINTEXT: paragraph bar_v.esp:245 `Count =\= 0,!,` is held as bar_v draw_element/8 @38b-38c `pmi a7 0a 00 00`, `blt 65 09 0a 00`; as_pred.esp (as_draw_predicate) has ten `=\=` and no `\==`/`==`, and its held code ten blt 65 and no other compare.  The never-bound form: paragraph dev.esp:71 `S=\="",!,` (S a singleton) held as dev string_to_term/3 @b4-b6 `pmi a1 03 03`, `pmi a9 04 ff 59`, `blt f3 03 04 13` (the test-and-branch form, which espc does not emit; not added to BRANCH_TESTS: no held `C -> T` with `=\=` peeled) |
| 2 | `built-in: not_less_than on 0, 3` (mendel##setting @2690: setting.esp:2932-2936 compute_extmethod_line/5, `UpF >= MaxMLnsCntF` on two floats) | blt 66 and 67 on two floats compare their values; a float with an integer still refuses; f4/f5 stay integer-only (no float use reached) | PRINTED: the comparison macros are the collating sequence (program-e.tex:7155-7179; TM-388 p.68 (iv) lists floating-point numbers in the order of types).  KNOWN-PLAINTEXT that ICOT's compiler emits blt 67 on floats: paragraph grade_h set_ge_position1/5 @2c5-2cd (grade_h_n.esp:192 `MaxF*(DNumF-1.0)/DNumF =< CountF`: pmi a8 float 1.0, blt 41, 42, 43, `blt 67 01 00 00`).  Comparing by value INFERENCE.  blt 66 on floats is reached too (setting.esp:2936 `MCntF > ...`: float_less_than_refused fails test_expand) |
| 3 | `simpos: send simpos##standard_input_text_buffer_accessor:create/3 (class class not loaded)` | recorded, not passed: the ranked gap | the method editor saves its PMACS buffers on expand (med_show.esp:371-373 editor_strings/2 -> med_pmacs.esp:288-300 reread/1, then getb/2's getl/2, end_of_input/1, close_input/1); no held source or template gives the class body (docs/simpos/required/classes.tsv: create/3; close_input/1, gett/2, set_parsing_operator/2; the librarian's 1,455 held templates have none); its output twin (med_pmacs.esp:201 standard_output_text_buffer_accessor) likely sits right behind it.  A stand-in over the pmacs_window stand-in's current_buffer/2 would be INFERENCE |

Results.  espc, row by row against the `=\=` mapping removed:
paragraph 1,730 -> 1,821 compared, 282 -> 292 exact (8 refused rows
and 2 $or$s -> exact: profiler_view_monitor goal/1, read/2,
history_manipulator next_one/1, previous_one/1, set_item/2,
update_pos/4, what_manipulator_shell analyze/3, view_selector
check_reshape/3, grade_h init/3.35#1 and #2); kappa2 15,555 -> 15,926
compared, 1,798 -> 1,800 exact (kappaDBI_int_window item_input/2,
pb_controller command/5.11#18#1); utter 718 -> 731 compared, 144 -> 146
exact (qxt##objterm create/3, create/4).  No exact row lost.  Six $or$s
compared before are now '$or$ of a refused predicate' (4 kappa2, 2
paragraph; checked on view_selector make_com/3.11#19 only: its compiled
$or$ now calls a chain refused deeper, update/4's 'head term').  MENDELS's package refusals 92 ->
79.  esp_census (--write): refused 13,931 -> 12,725 over all rows
(comparison `=\=` gone from every row; mendels 92 -> 79, gog_kl1 767 ->
434, celplace 147 -> 110, ...; kappa_p 69 -> 71, refusals met deeper).  Pins moved: test_espc test_counts (1,821, 292), test_kappa2
(15,926, 1,800), Language (`=\=` compiles, `=:=` the refused comparison),
BackQuote test_mendels_expand_mdl and test_mendels test_package and
test_esp_census test_mendels_anchor (79).

Census (`census 1 100 8 --shrink`) after: unchanged, no loud stop, every
seed waits or polls (piping/2's read 46, system_io in bind 15, bind's read
12, e_i_w_controler 8, phase_window under mendel_main 5, mendel_main 3,
`in!` 3, one each elsewhere).  A longer census (`census 1 100 30
--shrink`) finds loud stops the 8-action one
cannot reach:
7 of 100 seeds stop loudly, 4 gaps, ranked (the same seeds and
signatures after this step's changes; the rest wait or poll: piping/2's
read 41, bind's read 11, system_io in bind 7, ...):

| seeds | stop | shortest (shrunk) | where |
|---|---|---|---|
| 3 (78, 73, 1) | `built-in: equal_string on empty` | `popup` 0 (extern_port), a name, a click | equal_string/2 given the atom `empty`, not a string (kl0.py _str refuses; whether blt 68 fails or errs on a non-string is not witnessed) |
| 2 (first 61) | `send mendel##med_pmacs_window:get_activity/2` (no stand-in) | a click, bind utility, method_editor (`popup` 3), bind clear | the window's get_activity/2: MENDELS calls it from marker.esp:464, graph_sel.esp:3221, med_mesg.esp:86, lib_win.esp:878, garnet_win.esp:774; no window stand-in has it, no held body |
| 1 (68) | `no method: med_meth_command:slots_command/1` (espc refuses it) | a click, bind utility, method_editor, Top Menu bind | espc refuses slots_command/1 via $or$6/2 -> items_to_slots/2, which calls frozen/2 (med_comm.esp:407; 'built-in frozen/2': no witnessed opcode) |
| 1 (40) | `send essential_window_with_superior_input_buffer:get_offsets/3` | a click, garnet, its third item | a SIMPOS window method with no stand-in |

The EXPAND stop (standard_input_text_buffer_accessor) is reached by no
seed: it needs the library pane, which generated() does not click.

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_phase_drives.json`; test_espc.py's Language,
test_kappa2, test_counts, test_mendels_expand_mdl; test_mendels_drive.py
test_expand, test_mdl; test_mendels test_package; test_esp_census
test_mendels_anchor):

| injection | failed |
|---|---|
| neq_refused | test_compare, test_compare_floats, test_counts, test_expand, test_kappa2, test_mendels_anchor, test_mendels_expand_mdl, test_package, test_refusals_name_the_construct |
| neq_as_62 | test_compare, test_compare_floats |
| neq_never_bound_not_fresh | test_compare, test_counts, test_kappa2, test_refusals_name_the_construct |
| float_not_less_than_refused | test_compare_floats, test_expand |
| float_not_less_than_inverted | test_compare_floats (and test_expand since the edit-the-expanded-object step: EXPAND's frame now draws example1's net) |
| float_less_than_refused | test_compare_floats, test_expand |

(6 of 6 caught; the tree byte-identical after.)  Three specs this step's
refactor left stale were re-targeted: mendels_expand_seed40.json
putt4_names_ignored (putt/4's unparse line), mendels_output_file.json
create_missing_parent_refuses (create/3's parent test moved into
new_version) and close_writes_nothing (copy/3 has the same line).  Those
three and putt_ascii_codes re-run serially (OBSERVED 2026-12-01): each
caught; their failed sets grew with the newer tests and the specs'
`expect` now record them (create_missing_parent_refuses adds
test_file_utility_copy; putt_ascii_codes adds test_key_tree_save,
test_register_yes; close_writes_nothing adds test_key_tree_save,
test_pool_syntax_error_fails, test_putt4_names, test_register_yes).
never_bound_ne_refused caught as documented.

Not done here: `X = f(A+1)` ('head term') unchanged.


**MENDELS's census-30 gaps (2026-12-01).** The longer census
(`mendels_drive.py census 1 100 30 --shrink`, OURS input) on 2eb566f1
had 7 loud stops in 100 seeds, 4 gaps.  Each, from its shrunk drive
(test_mendels_drive.py CENSUS30, test_census30_gaps):

| gap (seeds) | cause | change | evidence |
|---|---|---|---|
| `built-in: equal_string on empty` (3: 78, 73, 1) | not kl0: the as_menu stand-in's delete_item/2 compared the item labels with the atom `empty` | delete_item/2 (as_menu.esp, temporary_menu.esp) removes by label when given a string, by item id otherwise; nothing matching, it succeeds and keeps the menu | PRINTED-INTERFACE TM-125 p15 `:delete_item(Menu,Item_string)`; the id match INFERENCE (USAGE): extern.esp:167 `:delete_item(E_i_w,empty)` before every add, med_comm.esp:401-403 `:retrieve_item(Menu,empty,_), :delete_item(Menu,empty)` (its item `{"** empty **",common,empty,_,off}`, :396), obj_editor.esp:520, draw_style.esp:520 `'$empty'`.  blt 68 on a non-string still refuses (unwitnessed) |
| `send med_pmacs_window:get_activity/2` (2: 61) | no stand-in had get_activity/2 | get_activity/2: 1 while activated, else 0 (basic_window.esp and standard_io_window.esp from their `active` slot; pmacs_window.esp from being on the screen, the inner window's for the inferior form; its `activity` slot, which held pimfep sets, is not read) | INFERENCE (USAGE): MENDELS marker.esp:464, :489, graph_sel.esp:3221, garnet_win.esp:774, lib_win.esp:878, med_mesg.esp:86, :95, :104 test `== 1` / `== 0`; knov src/system/cg.esp:158, eg.esp:146, :174 `( :get_activity(W,0), :activate(W) ; :show(W) )`; classes.tsv lists it under standard_io_window.  No printed or held body (gaps.md G12) |
| `no method: med_meth_command:slots_command/1` (1: 68) | espc refused `frozen(F,_)` (med_comm.esp:407 items_to_slots/2) | frozen/2 compiles to blt 04 (in, out); kl0 blt 04 succeeds on what freeze/2 made of a list or a stack vector (the copy marked, OURS), fails on anything else, the second operand a new variable.  Then the slots list (a temporary_menu, med_comm.esp:13-30) needed retrieve_all_items/2 (:237) and retrieve_item/3 (:401): added as as_menu.esp's | KNOWN-PLAINTEXT: kappa2 user_if/pb/pcn.esp:3955-3960 `( frozen(Value,_l),!, melt(Value,Value1) ; Value1 = Value )` is held as kappa##pb_controller $or$122/2 @4491 `blt 04 00 02 00`, `pmi d0`, `blt 3f 00 00 00`, the only blt 04 in the eleven held templates (MEASURED); espc now emits the same cells.  PRINTED that freeze/2 converts a list or stack vector to "a special format on the heap" (program-e.tex:1913); the type test INFERENCE (as blt 05, 0d) |
| `send essential_window_with_superior_input_buffer:get_offsets/3` (1: 40) | no stand-in had get_offsets/3, nor (the next send) get_margins/5 | basic_window.esp get_offsets/3: the inside's left and top inset (border + margin; border + label + margin); get_margins/5: each margin, 1 dot when on.  Then, on the same drive: as_graphics.esp draw_string/6 (draw_style.esp:225), as_superior.esp read_sense/6 (garnet_win.esp:743, read/6 without waiting, Source '$$nil' when nothing is pending), basic_window.esp get_mouse_marker/2 and reset_mouse_marker/2 (garnet_win.esp:829-843, :911, :966-970; the number kept, 1 at first) and get_mouse_position/3 (:745; the dot divided by the inside units) | get_offsets/3 INFERENCE from its two held uses: kwic-esp src/inEditor1.esp:54-56 sizes a superior as inside + 2 OX wide and inside + OX + OY high; MENDELS draw_style.esp:470-476 fxfy_to_xy/3 subtracts the border and the margin from OX, OY.  get_margins/5 PRINTED-INTERFACE TM-125 p16 set_margins/5 and Table 1 (1 dot), the getter's order the CESP substitute with_margin.esp:21-34.  draw_string/6 USAGE (window.md §2.5, paragraph c_p_meter).  read_sense/6 INFERENCE (read/6 as read_sense/2 is read/2).  The mouse marker numbering is unknown (gaps.md G13): kept, not drawn.  get_mouse_position/3 window units, window.md §2 (IPSJ 36239 p5) |

Results.  Census 30 (`census 1 100 30 --shrink`): 7 loud stops (4 gaps)
-> 1 loud stop (1 gap): seed 40, which went
furthest, now stops at `built-in: search_character backwards 35..0:
unwitnessed` (kl0 blt 5c searching backwards, no held witness of that
direction; shortest: a graphic click, garnet, its third item, Top Menu
bind; pinned as CENSUS30 search_backwards, the recorded next gap).  The
other 99 seeds wait or poll (piping/2's read 41, bind's read 11,
system_io in bind 7, mendel_main 6, tsl_input 5, the method editor's
med_window 3 (new: the get_activity/2 and slots seeds), ...; the
`gett/2 failed on 'in!'`/`'out?'` annotations unchanged).  Census 8 (`census 1 100 8 --shrink`): unchanged,
signature for signature (no loud stop; piping 46, system_io in bind 15,
bind's read 12, e_i_w_controler 8, phase_window 5, mendel_main 3, ...).
espc: kappa2 15,926 -> 15,932 compared, 1,800 -> 1,801 exact
(pb_controller command/5.11#61, the held $or$122/2, refused -> exact;
#62-#65, #64#1, #65#1, '$or$ of a refused predicate' before, now
compared, not exact); paragraph (1,821 / 292) and utter (731 / 146)
unchanged; no exact row lost (row by row against the mapping removed).
MENDELS's package refusals 79 -> 75 (med_meth_command items_to_slots/2,
its $or$6/2, slots_command/1's two).  esp_census (--write): refused
12,725 -> 12,718 (mendels 79 -> 75, papyrus 370 -> 367); unspecified
SIMPOS methods 277 -> 276 distinct.  The FEP census gains one inherited
row, pimfep##pimos_window get_activity/2, success (1,561 -> 1,562 rows;
842 -> 843 success); kl0_opcodes.tsv 168 -> 169 rows.  Pins moved:
test_espc test_kappa2, test_fep_census, test_step3f_census_recipes,
test_step3i_census_order, test_mendels_expand_mdl; test_kl0
test_handlers_are_the_table; test_mendels test_package; test_esp_census
test_mendels_anchor.

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_census30_gaps.json`; test_mendels_drive.py
test_census30_gaps, test_menu_delete_item,
test_window_activity_and_offsets; test_espc.py test_frozen, test_kappa2,
test_mendels_expand_mdl; test_kl0.py test_handlers_are_the_table):

| injection | failed |
|---|---|
| delete_item_label_only (as_menu.esp) | test_menu_delete_item |
| temporary_menu_delete_label_only | test_menu_delete_item |
| activity_always_1 (basic_window.esp) | test_census30_gaps, test_window_activity_and_offsets |
| pmacs_activity_missing | test_census30_gaps |
| frozen_never (kl0 blt 04 always fails) | test_frozen |
| frozen_on_any_vector | test_frozen |
| frozen_refused_by_espc | test_census30_gaps, test_frozen, test_kappa2, test_mendels_expand_mdl |
| offsets_without_label | test_window_activity_and_offsets |
| draw_string6_refused | test_census30_gaps |
| mouse_marker_missing | test_census30_gaps, test_window_activity_and_offsets |
| mouse_position_in_dots | test_window_activity_and_offsets |
| read_sense6_missing | test_census30_gaps |

(12 of 12 caught; the tree byte-identical after.)  The delete_item and
frozen_never injections do not move the drives' stops (MENDELS goes on
with the empty item kept, or with no slots), so only the direct tests
catch them.


**The two operator-pool decisions (owner-confirmed 2026-12-01).** The
owner, in-session 2026-12-01, "Yes to both", on the two questions left
open above.

(a) standard_io_buffer gett/2 reads with its operator pool.  Held
extern.esp:99-102 asks e_i_w_controler's buffer for its pool and adds
`!` and `?` (xf 200) and `$` (xfx 200) before reading a port name with
gett/2 (:1238 string_to_term, :719 listChk).  psi/mendels_simpos.py
read_one now takes the pool (kl0 input_pool, the same table
standard_input_file uses, psi/esp_reader.py), so `in!` reads as `!(in)`
and `out?` as `?(out)`; a buffer whose pool was never asked for reads as
before.  MENDELS's shared buffer, mendel##buffer's (buffer.esp:10-12
`:create(#standard_io_buffer,Buffer)`, read through `:buffer(#buffer,
Buf)` by bind_win.esp:346-349, system_io.esp:130, garnet_ed.esp:453 and
others), never asks for one (the held get_parsing_operator/2 sends are
extern.esp:99 and flat_data.esp:50 only): `in!` or `out?` typed there
still fails gett, annotated as before.
LABEL: HELD-SOURCE (extern.esp:99-102), the reader OURS.

Results.  The IN drive (extern_port `in!`) stops at the same place
without the `[gett/2 failed on 'in!']` annotation (test_in).  Census 8:
the seeds annotated `gett/2 failed` 6 -> 4 (piping's read `in!` 3 -> 2;
the marker_input poll's `out?` now plain), the rest signature for
signature unchanged, no loud stop.  Census 30: annotated seeds 17 -> 11,
loud stops unchanged (1, seed 40, search_character backwards).  Where
the remaining annotations come from, OBSERVED (a spy on kl0 input_pool,
the buffer whose read failed found among the class slots) on census 8's
three shortest annotated drives (the OR-method `in!` drive and two
bind-window `out?` drives): every failed read is at mendel##buffer's
buffer, with no pool; e_i_w_controler's buffer, read with its pool of
3, no longer fails.  (The commit that made this change, 20fd583e, says
18 -> 11: miscounted, 17.)  The tape: 106 exchanges, byte-identical.
esp_census unchanged (no ESP code changed).

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_gett_pool.json`; test_mendels_drive.py
test_gett_pool, test_in, test_gett_fails, test_login_reader_still_loud,
test_mdl_no_pool_still_loud, test_mdl):

| injection | failed |
|---|---|
| buffer_pool_not_read (gett reads with no pool) | test_gett_pool, test_in |
| buffer_pool_ops_ignored (the pool's operators dropped) | test_gett_pool, test_in |

(2 of 2 caught; the tree byte-identical after.)

(b) A syntax error read with a pool FAILS gett/2.  Held MENDELS
mdl_check.esp:65-76 ck_gett/4 reads the .mdl with set_mdl_operator/1's
pool; its second clause, reached when gett/4 fails, closes the file and
reports MENDELS's own syntax message (`:situation_message(#mendel_error,
Message)`, `:put_error(..., gett, [], [Message])`, Gett_Fg = 1).  kl0.py
input_terms now reads a pooled file up to its first term that does not
read (psi/esp_reader.py read_terms(..., upto_error=True)); gett/2 returns
the terms before it, then fails (the error kept in m.unread, so a drive
that ends there names it), and end_of_input/1 is not true at it.  A file
read with no pool asked for (the login files, the debugger) is still
refused loudly.  LABEL: HELD-SOURCE (ck_gett/4's second clause);
INFERENCE that SIMPOS's gett/4 failed there rather than raising an
exception MENDELS caught (no held body); the reader OURS.

Results.  No drive reads a pooled file with a syntax error yet (the held
example*.mdl and MDL_TEXT read whole): census 8 and census 30
unchanged signature for signature (as after (a)); the tape 106 exchanges, byte-identical; esp_census unchanged
(no ESP code changed).  test_pool_syntax_error_fails: a file `a. b c.
d.` with a pool gives `a`, then gett/2 fails, end_of_input/1 fails; the
same file without a pool is refused.

Injections, OBSERVED 2026-12-01 (the same file,
tools/injections/mendels_gett_pool.json, test_pool_syntax_error_fails
added to its tests):

| injection | failed |
|---|---|
| pool_syntax_error_refused (a pooled syntax error refused, as before) | test_pool_syntax_error_fails |
| pool_syntax_error_at_end (end_of_input/1 true at the error) | test_pool_syntax_error_fails |
| no_pool_also_fails (no pool: read up to the error too) | test_pool_syntax_error_fails |

(3 of 3 caught, with (a)'s 2: 5 of 5; the tree byte-identical after.)


**The EXPAND drive's accessor and census-30 seed 40 (2026-12-01).**
Two gaps: the EXPAND drive's stop and the last loud stop of census 30.

(1) `standard_input_text_buffer_accessor` (psi/standin/, new).  The
method editor saves its PMACS buffers on expand (med_show.esp:371-373
editor_strings/2 -> med_pmacs.esp:288-300 reread/1, then getb/2's
getl/2, end_of_input/1, close_input/1).  No body is printed or held.
The stand-in reads a text buffer as standard_input_file reads a file:
from position 0 (the buffer's point not moved), one line per getl/2
without its code 10, as a new 16-bit string (editor_text_buffer.esp's
search/5 and see_position/4), the last line the rest of the text, then
getl/2 FAILS; end_of_input/1 true at the buffer's end; close_input/1
releases nothing.  LABEL: INFERENCE.  USAGE: MENDELS med_pmacs.esp
:222-300 (create/3 with the buffer FIRST; a getl loop ended by getl's
failure, getb/2's third clause); euod DEF/def.esp:851 print_buffer/3
puts the accessor in the slot print_file/2 fills with a
standard_input_file (:791-793, :844), and get_print_lines1/3 (:874-880)
reads it with getl/2 until that fails, `string(Line, Length, 16)` on
each line, printed with no newline of its own; papyrus
demo/EDITOR/my_reader.esp.1:21-37 (create/3 on current_buffer/2, gett/2
until it fails, close_input/1).  INFERENCE noted: MENDELS
line_string/3's first clause strips a code 10 from a line read at the
end of input, so SIMPOS's getl/2 may have given one there; this one
never does, so that clause never applies.  Not stood in: gett/2 and
set_parsing_operator/2 (papyrus only; refused loudly if sent).

EXPAND (test_mendels_drive.py EXPAND_STOP) now passes the reread (the
buffers are empty in this drive: getl/2 fails at once, OBSERVED with a
probe) and waits in piping/2's read with the part expanded (`waits:
mendel##mendel_window < mendel##piping`, 6 of 6 actions): no loud stop.
manual.j:231 [6] (edit the expanded object as a general one) and
:242-245 (utility, reduce) are next by the manual; `bind utility`,
`popup 0` (reduce) after EXPAND waits in graphic_select under
bind_register (OBSERVED once, not pinned: no drive follows it yet).
The output twin
(standard_output_text_buffer_accessor, med_pmacs.esp:201 putb/2) is
not reached.  test_text_buffer_accessor tests the stand-in directly
(empty, `ab LF cd`, `ab LF cd LF`, `LF LF x`).

(2) Census 30 seed 40: kl0 blt 5c `search_character` with B > E.
The save the Top Menu bind makes (key_tree.esp save/2) reaches
pathname get_last/4 (HELD-SOURCE pathname.esp:53 searches End down to 0
for `>`).  blt 5c with B > E now searches from the rear, B down to E,
both included: the highest position holding the code; none found
fails, as forwards.  PRINTED for KL1's built-in of the same name and
arguments: the PIMOS manual (pimosman.tar.Z Eman/e-builtin.tex:928-933)
"If End is less than Start, it searches from the rear"; HELD VPIM
(vpim.tar.Z src/functions/f_reduce_string_ope.psl.c f_SearchCharacter,
1991: start > end -> f_SearchCharBackward_Sub).  For KL0 INFERENCE by
that analogy, which the held SIMPOS pathname.esp needs: get_local_last/4
takes the text after the LAST `>` as the name, and its next clauses
(`LN:Name`, `Name`) are reached only when the search fails (test_espc
test_held_source: `a>b>c` -> `a>b`, `c`; `>c` -> `>`, `c`; `LN:x` ->
`LN:`, `x`; `abc` -> ``, `abc`).  Other held ESP callers read it the
same way (USAGE): cbcdss psData.esp:74-78 make_factInfoFilePath/2
searches S-1 down to 0 for `.`, then Pos-1 down to 0 for the next `.`
and keeps the text before it (a name with its `.type.version` cut);
gog-esp CGS_UTIL.ESP:237-241 getpos/4 (the last `>`, else the last
`:`, else a third clause: failure when none).  A bound outside the
string refuses in either direction (the KL1 manual's exception,
e-builtin.tex:936-937; test_search_character_backwards).  Searched
and silent: the ESP manual (ESPtex program-e.tex, program-j.tex: no
search_character entry); TM-388 not held as text.  KLIC's
search_character (End excluded, klic.tex) is a later, different
built-in, not used.

The same save then needed two more methods, both stood in:
- symbolizer get_variable/5 (standin/symbolizer.esp): Var the variable
  Name already has in the table, VarsOut = VarsIn; else a new entry
  {Name, Var} at the table's head.  LABEL: INFERENCE.  USAGE: MENDELS
  key_tree.esp:884-893 and :929-933, field_tree.esp:761-764 (`"N"` +
  the number, then writeq/4 with the table); cal-esp deb2.12/dmenu.esp
  :992-994 (`X = Args` after: the table holds the variable) and
  :806-809 (a name taken by another value fails); knov
  src/system/assum_n.esp:356-359.  The entry's shape OURS (cal's
  variable-list items `{Str, Val}`, dmenu.esp:721, the nearest held).
- standard_output_file putt/4 (psi/simpos_files.py output_putt4): the
  term as putt/2 writes it, the table's variables as their names,
  VarsOut = VarsIn.  KNOWN-PLAINTEXT: the drive writes tree.key and
  tree.obj byte for byte as the held mendels/tree.key (`[(root,N0),[]]`)
  and tree.obj (test_key_tree_save).

Results.  Census 30 (100 seeds of 30, seed by seed before and after,
OURS input): loud stops 1 -> 0; seed 40 now polls in the garnet window
(`polls: mendel##garnet_window < mendel##library_window <
mendel##bind_window < mendel##piping`), every other seed's signature
unchanged (counted on the full signature, a `[gett/2 failed ...]`
annotation apart: piping/2's read 45, bind's read 11, system_io in bind
7, mendel_main 7, tsl_input 5, ...; with annotations 11 seeds more,
as after the operator-pool decisions).  Census 8 (100 seeds): unchanged,
signature for signature, no loud stop.  CENSUS30 search_backwards is
pinned at the new stop.  espc unchanged (no ESP compile changed):
MENDELS refusals 75, esp_census refused 12,718, kappa2 1,801 exact.
esp_census (--write): classes provided 71 -> 72 distinct, missing 269
-> 268 (the accessor); five rows' sends to a provided class with no
such method one fewer each (get_variable/5); unspecified SIMPOS methods
276 distinct, unchanged.

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_expand_seed40.json`; test_mendels_drive.py
test_text_buffer_accessor, test_expand, test_census30_gaps,
test_key_tree_save, test_symbolizer_get_variable; test_espc.py
test_held_source, test_search_character_backwards):

| injection | failed |
|---|---|
| accessor_keeps_newline (getl/2 keeps the code 10) | test_text_buffer_accessor |
| accessor_starts_at_point (reads from the buffer's point) | test_text_buffer_accessor |
| accessor_end_always (end_of_input/1 always true) | test_text_buffer_accessor |
| accessor_missing (no create/3) | test_expand, test_text_buffer_accessor |
| backwards_refused (blt 5c B > E refused, as before) | test_census30_gaps, test_held_source, test_key_tree_save, test_search_character_backwards |
| backwards_end_excluded (E not searched) | test_held_source, test_search_character_backwards |
| backwards_lowest_first (the lowest match from the rear range) | test_held_source, test_search_character_backwards |
| bounds_forward_only (the old guard: B >= length or E < 0 with B > E not refused) | test_search_character_backwards |
| get_variable_always_new (a known name gets a new variable) | test_symbolizer_get_variable |
| putt4_names_ignored (named variables written `_`) | test_key_tree_save |

(10 of 10 caught; the tree byte-identical after.)  The accessor's
behaviour is caught only by the direct test: the EXPAND drive's buffers
are empty.  get_variable_always_new does not move the save (each name
is asked once there), so only the direct test catches it.

**Editing the expanded object (manual.j:231 [6]) and reduce (2026-12-01).**
The brief: manual.j:231 《作成中のオブジェクトの修正》 [6] "一般のオブジェクト
の作成の処理手順の[2]〜[6]を実行", then :242-245 《オブジェクト１階層の移動》
(Top Menu bind, utility, reduce).

(0) The EXPAND drive had expanded an EMPTY object.  PARTS held nothing
(mendels.py placed only tree.*), so top_down.esp:217-224
set_expand_display_data/4 found neither example1.save nor .mdl and took
load_expand_data/5's `data` clause: an empty pane (OBSERVED).  The
twelve example*.kl1/.med/.mdl/.save files are now placed in
>sys>user>MENDELuser>PARTS as install.e:55-58 says (HELD placement;
mendels.HELD_FILES; test_mendels.py test_parts_placed).  Expand then
reads example1.save (read_file/2, top_down.esp:468-473) and four gaps
showed, one after the other:
- the reader refused `a clause without its end`: register_pro/2
  (top_down.esp:673-682) writes the .save with `:write` = putt/2
  (cpro_sys.esp:28, :195-196) and no `.`; the held example1-3.save end
  `]]]`.  psi/esp_reader.py now takes the end of the input as the end of
  the last term.  LABEL: INFERENCE (HELD-SOURCE the writer and
  read_file/2's `:read` = gett/4, cpro_sys.esp:22, :103-105;
  KNOWN-PLAINTEXT the held files).  The alternative, gett/4 failing,
  would give end_of_file and make expand fall to the .mdl: MENDELS could
  never reload the layout it saved.  A last clause that does not read
  is refused as before;
- `mathematical_functions_jba:atan/3 is not in the class`: espc refused
  sin_cos.esp's `-0.001`, `-0.0001` (a negative float constant; now read
  as `-I.D`, INFERENCE, as a negative integer) and `X2 is X * -1` (a
  negative arithmetic operand; now put in a register and the register
  form used, OURS layout; an operand above 255 still refuses).  MENDELS
  refusals 75 -> 64; esp_census refused 12,718 -> 12,612 (docs/esp_census.md,
  apps_plan.md E5 rewritten); kappa2 15,932 -> 15,935 compared, 1,801
  exact (unchanged: only constructs refused before compile differently);
- `less_than on 0, 1.57`: my_atan/2 (sin_cos.esp:181-187) tests `X > 0`
  on a float.  An integer and a float now compare by the order of types,
  every integer below every float.  PRINTED: TM-388 p.68 (PDF p.80) "(iv)
  Comparison of different data types ... (less) undefined variable - atom
  - integer number - floating-point number - vector - string (greater)",
  "not made on any logical basis but just for convenience"; the ESP
  manual program-e.tex:7176 "Do not compare size if X and Y data types
  are different".  So `X > 0` holds for a negative float too (kl0.py
  Machine._ordered); other mixed pairs still refuse;
- the links were silently lost (the net drawn without arcs):
  data_meth.esp:541-544 makes a 7-element link array and :406 puts a
  6-element list into it (then :408 put_at index 5); the array stand-in
  failed a list of another length, so set_link_data/3 failed and
  restore_link/2 went on without the link.  A shorter list now puts its
  elements from index 0 and keeps the rest.  LABEL: INFERENCE (USAGE
  data_meth.esp:406-408).
And standard_output_file putt/2 wrote a kl0 slot constant as its repr
(`1 (a slot constant)`): now its value (simpos_files.unparse; OURS fix).

EXPAND now shows example1's net, t1, t2, s0 (on), the four links with
their arrows (docs/simpos/screens/mendels_expand.png, EXPAND_FRAME), and
data_main save_data/2 gives the held example1.save's SaveL back byte for
byte (KNOWN-PLAINTEXT).  Still `waits: mendel_window < piping`; the
method editor's reread still meets empty buffers (getl/2 once, OBSERVED).

(1) [6]: manual.j:220-223 holds steps [1]-[3] only, so "[2]〜[6]" runs
[2] and [3] (manual.e has no such section).  [2] one §5 creation, an
internal port p1 (:338-340; OURS name and place (1000, 650)); [3] the
BIND title's exit (:223).  EDIT (test_mendels_drive.py): MENDELS leaves
the bind phase (the Top Menu's bind no longer reversed) and waits in the
Top Menu's read, `waits: mendel_window < phase_window < mendel_main`:
the manual's result.

(2) :242-245: [1] Top Menu bind (no "change phase?" menu: no phase was
open), [2] utility (its menu: reduce, special_reduce, expand_mdl,
method_editor), [3] reduce.  The object was changed by [6], so
register.esp:67-78 reduce/2 asks `register?` yes/no (graph_sel.esp:1899,
select_yes_no/3; register.esp:67-71 skips the question when
check_data/2 finds the object unchanged).  The manual names no answer
at :242-245, so REDUCE stops there:
`waits: mendel##graphic_select < mendel##bind_register`.  (manual.j:43
says objects are registered in the parts library, but not at this
step: answering is an owner decision.)  The cause checked (REDUCE_UP):
reduce on the expanded object unchanged asks nothing and moves one level
up, as manual.j:557 says ("１つ上の階層へ移る"): the parent net shows
example1 as a subobject and MENDELS waits in piping/2's read (frame
pinned).  EDIT's frame is pinned too (the port p1 shows).

The tape re-recorded (tools/mendels_retape.py): 106 exchanges, identical
to psi/mendels_tapes/doc.json byte for byte.  Census 8 (100 seeds): no
loud stop, the same distribution as before (piping 47, system_io 15,
bind 12, e_i_w_controler 8, phase_window 5, ...).  Census 30 (100 seeds):
0 loud (piping 45, bind 11, mendel_main 7, system_io 7, tsl_input 5,
...; the comparison with before covers the loud count and the head of
the distribution only: no full before-run was made).

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_edit_expanded.json`; test_mendels_drive.py
test_expand, test_edit_expanded, test_reduce, test_reader_end_of_input,
test_mixed_compare, test_negative_float_and_immediate,
test_array_put_contents_shorter; test_mendels.py test_parts_placed,
test_package; test_espc.py test_compare_floats, test_mendels_expand_mdl):

| injection | failed |
|---|---|
| parts_not_placed (PARTS empty, as before) | test_edit_expanded, test_expand, test_parts_placed, test_reduce |
| reader_end_refused (no term ended by the end of input) | test_edit_expanded, test_expand, test_reader_end_of_input, test_reduce |
| mixed_compare_refused (integer with float refused, as before) | test_compare_floats, test_edit_expanded, test_expand, test_mixed_compare, test_reduce |
| mixed_compare_by_value (by value, not by type) | test_compare_floats, test_mixed_compare |
| negative_float_refused (`-0.001` refused, as before) | test_edit_expanded, test_expand, test_mendels_expand_mdl, test_negative_float_and_immediate, test_package, test_reduce |
| negative_operand_refused (`X * -1` refused, as before) | test_edit_expanded, test_expand, test_mendels_expand_mdl, test_mixed_compare, test_negative_float_and_immediate, test_package, test_reduce |
| array_exact_length (put_contents needs the full length, as before) | test_array_put_contents_shorter, test_expand |
| putt_slot_constant_repr (a slot constant written as its repr) | test_expand |

(8 of 8 caught; the tree byte-identical after; parts_not_placed re-run
after EDIT's and REDUCE_UP's frames were pinned: before, with
signatures only, test_edit_expanded and test_reduce passed on an empty
object.)  The three phase-drive kl0 float injections
(tools/injections/mendels_phase_drives.json) were re-targeted at
Machine._ordered's callers, the lines they patched being rewritten.

**Register yes (2026-12-01).**  The owner's decision (2026-12-01):
answer the REDUCE drive's `register?` YES (register the edited object
in the parts library, manual.j:43).  Labelled OURS input citing that
decision (test_mendels_drive.py REGISTER_ASKS, REGISTER).

(1) What MENDELS asks after yes.  bind_win.esp:1004 select_utility(reduce)
calls register.esp reduce/2; yes takes its third clause, regist_1/2
(:133-150): read_register/6, then mv_file_to_TEMP/3 twice, write_mdl,
write_object_code, CompDt = compile1(...).  read_register/6 asks four
more things the manual does not name.  Each is answered with what
MENDELS offers (the least input), labelled OURS, not the owner's:
- `continue?` after "WAR: extern-data is empty" (ck_extern_list/3,
  :300-306; example1 has no external port and p1 is internal): yes.
  No would make read_register fail, and reduce would then do nothing.
- `object name>` offering `example1` (read_object_name/1, current_object/1):
  RETURN.
- `continue?` after "WAR: 'example1' already exist" (ck_object_name/2):
  yes.
- `title>` offering `Example No. 1`: RETURN.
Each of the four stops is pinned with its frame.  The strict stop (the
first `continue?`, 15 actions, where the manual names nothing) therefore
stays pinned whatever the owner decides about these answers.

(2) Three gaps on the way, each closed:
- `file_utility:copy/3` (class not loaded): mv_file_to_TEMP/3 keeps
  PARTS>example1.mdl and .kl1 as TEMP>$current.* before overwriting them.
  The new kl0 model is simpos_files.utility_copy.  LABEL: INFERENCE.
  HELD-SOURCE callers: register.esp mv_file_to_TEMP/3 and
  mv_file_to_PARTS/3, and cal-esp cal2.12/file.esp:290-304, whose comment
  says File's contents are copied to New_file.  To is a new version of
  its name, as create/3 makes.  A missing source fails, and so does a
  missing parent.  The list form (euod, cil and gog-esp send `[From]`,
  `[To]`) refuses loudly.
- `standard_io_buffer putl/2 of _`: write_mdl/3's tsl_data/2 read the TSL
  windows' items as five unbound variables.  tsl_input.esp add_empty/1
  had :add_item'd `{"** empty **",common,empty,_,off}` during expand.
  kl0 built a structure's cells as new variables bound with a trail, so
  expand's later backtrack emptied the item the menu's slot still held.
  kl0 now writes a new structure's cells in write mode, as the WAM does,
  with no trailed binding (kl0.py WRITE).  LABEL: INFERENCE.  The PSI's
  unify instructions are TM-444's, but their write mode is not printed
  in what we hold.  test_espc.py WriteMode: a ground structure is a pool
  constant and is not built, so the test's structures each hold a
  variable.  Covered: unify_value/unify_constant into a new structure's
  cell (_uval, injected).  Not covered, open: unify_list's write path
  (no test reaches it: a body's list is built first by put_list), and a
  head's nested structure against an unbound argument (unify_variable,
  then get_list on that register), still bound with a trail (OBSERVED
  with a probe).
- putt/4 wrote a variable its table does not name as `_`, so obj_code.esp
  ck_method/2's fresh Ans came out `check_method(t1,[1],_)`.  It is now
  named `A`.  KNOWN-PLAINTEXT: the held example1-3.kl1, which
  write_object_code/1 wrote through writeq/4 with gett/4's empty table.
  The names after `A` (`B`, ...), skipping a name the table has, and
  VarsOut adding the new entries are INFERENCE
  (simpos_files.putt4_names).

(3) What it wrote, checked against the held files (test_register_yes):
- TEMP>$current.mdl.1 and TEMP>$current.kl1.1: the held example1.mdl and
  example1.kl1 byte for byte.  These are copies of what install placed in
  PARTS.
- PARTS>example1.kl1.1: the held example1.kl1 byte for byte
  (KNOWN-PLAINTEXT).  p1 is internal, so the object code does not change.
- PARTS>example1.mdl.1: the held example1.mdl with one difference,
  `ports([]);` becomes `ports([p1([])]);`, the port the edit made.
  delete_path_name/2 expunges the old PARTS files first, so both new
  files are version 1.
- The system window says "creating MENDEL-source... creating
  object-code... compiling object-code..."
  (docs/simpos/screens/mendels_register.png, REGISTER_FRAME).

(4) The stop.  The ESP device answers PIMOS's io with
`compile1(example1,[example1,example2,example3])`.  This is
esp_device.esp ck_exit/1: the KL1 side's turn, main.kl1:108-118
call_KL1/2 and mdl_compiler:compile_objectcode/3.  The drive's PIMOS is
the tape, which ends before that exchange, so every process waits
(REGISTER_STOP, 19 of 19 actions).  The library entry
(set_register_object/6) and reduce_graphic/0 (the move up a level) come
only after PIMOS answers compiled1 (regist_2/2, after_regist/2,
mendelmain.esp phase/2), so they are not reached.  The manual's next step
after :245 (《オブジェクト多階層の移動》 and then §(3) tsl, :247-262) is not
reached either.

One live attempt (PIMOS live from PROMPT.pkl, this drive as the PSI's
input; a scratch probe, not pinned): the KL1 side ran and stopped as
follows.
- 140 exchanges, 7,982,539 PIMOS instructions.
- mdl_compiler read compile.param (answered 5, not there) and mendel.pac
  (`package("mendel")`).
- It created two mendel##esp_utility devices in one exchange for
  `set_MENDEL_directory` (devices 81 and 82, both answered 1), then two
  more in one exchange for file_name("parts", ...) and ("temp", ...)
  (devices 87 and 88).
- The PSI answered device 88's create with 5; device 87 got the temp
  io and answered TEMP's path.
- PIMOS's shell then printed "Unification failure occurred !!  Term1:
  normal([io(0,"parts",C)],B,A)  Term2: abnormal ... Job 4 was aborted":
  esp_util.kl1 directory_name/2's create answered `abnormal`.
Why the PSI answers 5 to device 88's create, when the earlier pair in
one exchange both succeeded, is open (the next gap).  A pinned live drive would also need
mendels.live() to take a drive source.

Census (100 seeds each, seed by seed against a before-run on d9dcaa27,
OURS input): census 8 and census 30 each identical, signature and actions given for every seed (0 loud; of 8: piping 47, system_io 15, bind 12, ...; of 30: piping 48, bind 12, system_io 11, mendel_main 9, ...).  The tape re-recorded
(tools/mendels_retape.py): 106 exchanges, identical to psi/mendels_tapes/doc.json byte for byte.

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_register_yes.json`; test_mendels_drive.py
test_register_yes, test_file_utility_copy, test_putt4_names,
test_key_tree_save, test_reduce, test_expand; test_espc.py WriteMode,
SlotInStructure):

| injection | failed |
|---|---|
| copy_missing (no file_utility copy/3) | test_file_utility_copy, test_register_yes |
| copy_empty_contents (To left empty) | test_file_utility_copy, test_register_yes |
| copy_missing_source_succeeds | test_file_utility_copy |
| putt4_unnamed_underscore (unnamed variables `_`, as before) | test_putt4_names, test_register_yes |
| putt4_names_ignore_table (a taken name reused) | test_putt4_names |
| write_mode_trailed (cells bound and trailed, as before) | test_register_yes, test_write_mode_keeps_cells |

esp_census (--write): classes provided 72 -> 73 distinct, missing 268 -> 267
(file_utility, a kl0 model now); the rows sending file_utility's other
selectors (delete/3, delete_file/3, ...) count them as sends to a provided
class with no such method (kl1graph 7 -> 9, kappa2 40 -> 42, euod 8 -> 9,
cil 46 -> 50).  espc unchanged (no ESP compile changed).

(6 of 6 caught; the tree byte-identical after.)  Two stale specs fixed
in passing: mendels_output_file.json putt_ascii_codes (its `old` now
names putt/2's line; putt/4 has the same line) and
mendels_recommended.json never_bound_ne_refused (NEVER_BOUND_OPS gained
`=\=`).


**Compile step (2026-12-01).**  The register drive's compile1 carried
through PIMOS, live, and MENDELS on to the manual's next step.

(1) Why the PSI refused device 88.  The live probe of "Register yes"
had PIMOS's mdl_compiler create two `mendel##esp_utility` devices in one
exchange (87, 88) and get 1 and 5.  Traced on a replay of that probe
(the PSI side alone, fed its packets): pimos_string_io_invoker
create_string_io/10 -> as_pimos_device process/4 (@1a-29, `:create(#process,
P, [free,default,free,small])`) -> process create/3 -> context create/4,
whose `Number < 63` failed: the stand-in context (INTERPOLATED, step 3j)
gave numbers 0, 1, 2, ... and never reused one, so device 88's process
was the run's 64th, with 53 of the 63 already dead (status nil).  The
held pimos_scsi_front_end create_device/4 then answers the device id with
status 5 (its clause after the one whose `:refute(Class, Name, Args)`
failed, @454-479; docs/fep_services.md §6.1 and the reply rule).  So the 5
was the held FEP's correct answer to a stand-in's limit.  TR-055 PDF p5
says 63 contexts "executing at the same time".  The fix: a process that
dies (die/1, from as_program resign/1) or is exterminated gives its
context back (process.esp give_back_context/1, INTERPOLATED from held
pimmcsp##pseudo_pe_process release_core/1 $or$2/1 @33b-367, `:release(Ctx)`
@35f-361), and context create/4 takes a released number when no fresh
one is left (context.esp; which number, OURS: the fresh ones first, so a
run that never needs a 64th context numbers its processes as before,
then the last released).  A context released twice frees its number
once.  63 live at once still fail.  test_espc.py
test_dead_process_gives_back_context, test_step3j_supervisor (its child's
context is now released, and its numbers reused).

(2) The live recording.  mendels.live() and `mendels.py live` take a
drive (`--actions FILE`, psi/mendels_drive.py's actions, given after the
picks); the recording keeps them (`actions`), and
tools/mendels_retape.py passes a pin's `actions` on, so a re-tape
re-records the same run.  The tape (psi/mendels_tapes/doc.json) is now
194 exchanges, recorded live from PROMPT.pkl with the drive
test_mendels_drive.SPECIAL (23 actions).  The first 106 exchanges are
byte-identical to the pin before (the scripted run, test_mendels.SCRIPTED,
where a replay with no drive stops).  PIMOS ran 9,378,557 instructions to
the stop (7,406,240 before; 9,446,257 when first recorded on aa01f938,
9,378,557 since the tape was re-recorded on the firmware merger,
6aa1e127).  PIMOS's KL1 runs on ref/pimm/pimm.py, so
this recording depends on its merger; a change to
the merger may call for a re-tape (tools/mendels_retape.py).

(3) What PIMOS did (OBSERVED, the tape; test_mendels STRINGS_IO_COMPILE,
FILES_IO_COMPILE):
- The answer compile1(example1,[example1,example2,example3]) on device 50.
- mdl_compiler (mdl_comp.kl1:16-27 compile_objectcode/3) asked
  esp_utility for its directories (81-82 set_MENDEL_directory; 87 "temp"
  and 88 "parts", now both 1; later "temp" and "system").
- It looked up compile.param twice (5: none).
- It read PARTS>example1.kl1 (732 bytes, the file MENDELS wrote) after
  probing .aya/.mac/.kl1/.pkl1/.sav (5 each).
- It compiled it: "Compile Succeeded : example1", "mendel:: example1"
  Updated.
- It deleted and wrote SYSTEM>mdllibrary.exe (2,146 bytes, unload:do/5)
  and TEMP>compiler.msg (792 bytes, test_mendels_drive.COMPILE_MSG).
- It answered compiled1(example1,[example1,example1,example2,example3],normal).
  example1 comes twice because register.esp regist_1/2 sends
  `[ObjNm|ObjNmL]`, and saving_objects/2 keeps every loaded module.
- The shell's console shows no error (it ends "Relink Succeeded").
The library mdllibrary.exe is NOT the held mendels/mdllibrary.exe (1,632
bytes): it holds four modules to the held three (example1 twice), in
the order 1, 2, 3 to the held 3, 1, 2.  example1, compiled here, records
its source path without the node prefix `tspsi579::` that the held file
gives all three; example2 and example3, loaded from the held library,
keep it.  So the object library is checked by its structure, not as
KNOWN-PLAINTEXT.  No other object file is written: compile:compile
updates the module in memory (the .sav lookups are reads, answered 5).

(4) MENDELS after compiled1.  The REGISTER drive (19 actions) now stops
at mdl_check after_KL1compiler/1: TEMP>compiler.msg shown in the system
window and `*: please return` (scroll_read/1), where the manual names
nothing (REGISTER_STOP, docs/simpos/screens/mendels_register.png,
moved from the stop before the compile).  RETURN is OURS input (getl/2 of
any line, the least input; COMPILE, 20 actions).  Then regist_2/2:
set_register_object/6 failed at first, with "ERR: not register" and
"*: regist aborted", and the library window emptied.  The cause: the held
pimfep##as_pimos_device loop is failure-driven, `repeat, see, get, refute,
command == 60, !` ($or$1/3 @215-22b).  So once the ESP device's io
answered compile1, everything bound under that io was undone: the
whole MENDELS session since loaded_library.  The stand-in menus kept
their items as pure data, which the ESP manual forbids ("The slot can
contain only atomic data and inpure data. Pure data has its value
released by backtracking", program-e.tex:1899).  Every item came back
`{_,common,_,_,_}`, and draw_style add_object/1's delete_item/2 on
`example1` emptied the list and failed.  The fix: as_menu add_item/3 and
add_items/3, and basic_window's items_list option, keep a freeze/melt
copy (as_menu.esp impure_items/2; LABEL OURS, the rule PRINTED; held
MENDELS freezes its own data the same way, esp_device.esp:35-40).  MENDELS
reads items back only by retrieve_item/3 and retrieve_all_items/2, so the
copy's new unbound variables lose nothing it uses.  With it:
- the library entry, "*: regist end";
- PARTS>example1.med.1 and SYSTEM>tree.key.1 the held files byte for
  byte (KNOWN-PLAINTEXT);
- PARTS>example1.save.1 and SYSTEM>tree.obj.1 the held ones with the
  edit's port p1 and nothing else;
- reduce_graphic/0, the move one level up (manual.j:242-245): the editor
  shows example1 as one object, and MENDELS waits in piping/2's read
  (COMPILE_STOP, docs/simpos/screens/mendels_compile.png;
  test_compile).
No packet goes to PIMOS after the RETURN.

(5) The manual's next step, manual.j:247-251 《オブジェクト多階層の移動》
(SPECIAL, 23 actions, the tape's drive):
- [1] the Top Menu's bind (already the bind phase: no `change phase?`,
  the frame unchanged);
- [2] the graphic editor's utility (its pop-up: reduce, special_reduce,
  expand_mdl, method_editor);
- [3] special_reduce;
- [4] "上位へ移動する階層の数をシステムウィンドウで入力": MENDELS asks
  `back to the level>` (register.esp read_reduce_level/1) and waits.
The manual names no number, so the drive stops there (SPECIAL_STOP,
docs/simpos/screens/mendels_level.png, test_special_reduce): the owner's
decision (a number, or skip to §(3) tsl, :260).

Census (100 seeds each, seed by seed against a before-run on aa01f938,
OURS input): census 8 and census 30 each byte-identical, signature and actions given for every seed (0 loud).  The tape's 88 new exchanges move no seed: a drive leaves the tape where its packets differ, and none sends compile1.

Injections, OBSERVED 2026-12-01 (`tools/inject_run.py
tools/injections/mendels_compile.json`):

| injection | failed |
|---|---|
| context_no_reuse (no released number taken: the stop before) | test_compile, test_dead_process_gives_back_context, test_register_yes, test_special_reduce, test_step3j_supervisor |
| die_keeps_context (die/1 gives no context back) | test_dead_process_gives_back_context, test_step3j_supervisor |
| exterminate_keeps_context | test_dead_process_gives_back_context |
| release_twice_frees_twice (no `\== released` guard) | test_step3j_supervisor |
| menu_items_pure (impure_items/2 the identity: the menus as before) | test_compile, test_special_reduce |

(5 of 5 caught, each as documented; the tree byte-identical after.)
Neither die_keeps_context nor exterminate_keeps_context alone stops the
tape's run (OBSERVED; which path frees the contexts the run reuses is not
traced); context_no_reuse, which reuses none, does.

**The tsl step (2026-12-02).**  The owner's decision (2026-12-01): leave
special_reduce's `back to the level>` (manual.j:251) pinned (SPECIAL)
and drive §4 (3) 《定理証明による同期部の作成（ｔｓｌフェーズ）》,
manual.j:254-267, only as far as the manual names the input.

(1) The drive (test_mendels_drive.TSL, 25 actions: COMPILE then five
clicks; OURS input, each the item the manual names):
- [1] (:260) "Top Menuのtslを★．（change phase?にはYesを★）": the Top
  Menu's tsl opens `Change phase ?` (Yes, No; mendel_main waits), Yes:
  the tsl phase, Top Menu's tsl inverted, tsl_input waits for a pick.
- [2] (:261) "TSLウィンドウ中の**empty**を★し，メニュー中のappendを★":
  `** empty **` in the pane under the TSL title (`TSL clear save doit
  exit`; manual.j:146-151, "こちらはドメインの設定部").  The bottom-left
  pane, "こちらは制約の入力部" (:155), also shows `** empty **`; the
  manual's diagram does not settle which one "TSLウィンドウ中" means, and
  the drive takes the one under the title (OURS).  Its menu: empty /
  append delete modify show (manual.j:495-503); append opens
  `append`: file, keyboard (tsl_input.esp:63).
- [3] (:262) "メニュー中のkeyboardを★": keyboard.
- [4] (:263) "システムウィンドウ中でTSL式を入力": the system window shows
  `*: Current TSL string: empty` and prompts `tsl>`: tsl_input.esp
  append_TSL_by_type(keyboard, ...) (:478-484) -> read_TSL/5
  (:1121-1127, `:prompt(SysWin,12)`, `:read_string(SysWin, ...)`), and
  MENDELS waits in system_io's read (TSL_STOP,
  docs/simpos/screens/mendels_tsl.png; TSL_STEPS pins each click's
  stop and frame).
A new drive action: `('tsl', K)`, row K of that pane (mendels_drive.py
TSL_ROW0, (60, 539 + 16 K), OBSERVED), fixed sequences only, as
`library`.

(2) The stop.  manual.j names no TSL formula (nor manual.e, readme.j/e,
install.*: the only TSL text in the held documents is the phase's
procedure and the menu list), so the drive stops at `tsl>`: the
owner's decision.  Candidates, HELD-SOURCE comments only, not driven:
tsl_input.esp:497 (`append_TSL(empty,file,domain,#tsl_input,
"domain([2])")`) and :1118 (`read_TSL("○a","")`).  A RETURN alone
(the empty string) would end the keyboard loop without a formula
(append_TSL("",...) :500, `TSLString == ""` :483), which is not what
the manual asks.

(3) What it touched.  No stand-in method is sent on this path that the
COMPILE drive does not send (OBSERVED: every send to a psi/standin class
or a kl0 SIMPOS_MODELS entry, 486 distinct in each).  No file is
written (the eight COMPILE wrote).  PIMOS is sent nothing: recorded live
from PROMPT.pkl with this drive (tools/mendels_retape.py on a pin
carrying the TSL actions), the tape is 196 exchanges, the first 194
byte-identical to the 194-exchange tape (SPECIAL's), the two more empty;
PIMOS's instructions to the stop unchanged (9,378,557); the live end
frame is the replay's (TSL_FRAME).  The tape now keeps TSL as its
`actions`; SPECIAL still replays to its stop and frame on it.

(4) mdllibrary.exe (open from the compile step).  This drive sends PIMOS
nothing, so it does not touch the library.  The held code settles the
count and the order: register.esp regist_1/2 (:136-148) sends
`compile1(ObjName, ObjNameL)` with all_objectname/1, every object in the
library, and mdl_comp.kl1 compile_objectcode/3 (:16-22) saves
`[ObjNm|ObjNmL]` through saving_objects/3 (:102-120), which keeps every
module whose status is normal, duplicates and all.  Re-registering
example1, already in the library, therefore unloads example1 twice
(HELD-SOURCE, as observed).  The held file's three modules in the order
3, 1, 2 are what the same code gives when example3 is registered new
into a library of example1 and example2: [example3 | [example1,
example2]] (INFERENCE: the held library was written by the authors'
registration of example3).  The header's fourth byte, 03 held and 04
here, goes with the module count (INFERENCE).  The node prefix
`tspsi579::` is the authors' PSI's node name in the source path the
compiler recorded; our PSI gives full pathnames without a node (as
test_mendels's `Load File : >sys>user>MENDEL>mendel.exe.1`), so example1,
compiled here, has none (open, not fixed: what node name the PSI
should give is not witnessed beyond the held file).

Census (100 seeds each, seed by seed against a before-run on 6aa1e127,
OURS input): census 8 and census 30 each byte-identical, signature,
actions given and actions for every seed (0 loud: census 8 98 waits and
2 polls, census 30 99 waits and 1 poll).  The tape's two new exchanges
move no seed, and generated() makes no `tsl` action.

Injections, OBSERVED 2026-12-02 (`tools/inject_run.py
tools/injections/mendels_tsl.json`):

| injection | failed |
|---|---|
| tsl_row_off (TSL_ROW0 (60, 600)) | test_library_fixed_only, test_tsl |
| tsl_as_library (`tsl` clicks the library's rows) | test_library_fixed_only, test_tsl |
| tape_other_row (the tape's drive clicks row 1) | test_tsl |
| menu_items_pure (as_menu.esp impure_items/2 the identity) | test_special_reduce, test_tsl |

(4 of 4 caught, each as documented; the tree byte-identical after.)

**The doit step (2026-12-02).**  The owner's decision (2026-12-02): type
`domain([2])` at `tsl>`, from the held comment tsl_input.esp:497
(`append_TSL(empty,file,domain,#tsl_input,"domain([2])")`), OURS input,
in the domain pane (the one under `TSL clear save doit exit`) as in [2].

(1) The drive (test_mendels_drive.DOIT, 28 actions: TSL, then three):
- [4] (:263) `domain([2])` and RETURN: append_TSL_by_type(keyboard, ...)
  (:478-484) adds it to the domain pane and loops: `tsl>` again.  The
  loop ends only when read_TSL/5 (:1121-1127) gives "" (:483
  `TSLString == ""`), which ck_TSL/5's first clause (:651-654, a blank
  line, `TSLString2 == ""`) returns; so the input ends with a RETURN
  alone, OURS input dictated by the held loop (the manual names none).
  Before kl0's change below that RETURN gave `ERR: grammar error ''`
  and `tsl>` came back.
- [5] (:264) "doit★によりTSL式をタブロー法で実行": the TSL title's
  doit (a new drive action `('tsltitle', ITEM)`, TSL_TITLE_ITEMS from
  mendel_win.esp create_tsl_title/6 :456-467, places OBSERVED on
  mendels_tsl.png; fixed sequences only).  doit_command/2 (:366-392)
  writes TEMP>main_to_tab.tsl (`ptl.`, `atomic_propositions([2]).`,
  `formulas([]).`) and fmnet_data's TEMP>fmnet.tsl; mendel_main sends
  PIMOS `tableau` (main.kl1 call_KL1/2 :103-108); PIMOS runs
  tableau_main (reads both, writes TEMP>tableau.std, 626 bytes, five
  edges, all `unsat`) and creates the ESP device main_reduce
  (tableau.kl1 call_esp_reduce2/2 :69-74), whose io/4 (main_reduce.es)
  reads tableau.std and runs reduce.esp :go/5: the "MENDEL Program
  Adjustment" io_win (500 x 500 at (50, 50)) shows `Tableau Method
  Ends`, `<< NFA -> DFA >>`, `<< STD Renaming >>`, `<< Myhill-Nerode
  Simplification >>`, `<< STD Renaming >>` and asks `ok?` (reduce.esp
  :39-41, `:tprompt`, `:input`: a term ended by `.` and RETURN, its
  value discarded).  MENDELS waits there: the last waiting process is
  main_reduce's io/4 in reduce's go/5 in as_standard_io_window's gett/2
  (DOIT_STOP, DOIT_CHAIN; docs/simpos/screens/mendels_doit.png,
  DOIT_FRAME).  DOIT_STEPS pins the two typed lines' stops and frames.

(2) The stop.  The manual names nothing typed at `ok?`: [6] (:265)
says a menu appears when the tableau ends and to pick exit there; that
menu is tsl_interf.esp's tableau_graph/2, which comes only after
main_reduce answers PIMOS and PIMOS sends `tableau_exit`.  So the drive
stops at `ok?`: the owner's decision (any term ended by `.` serves:
reduce.esp discards it).  After it, [7] "適当に★" names no item either.

(3) What it needed (each the smallest the held code asked for):
- kl0 same_term: two EMPTY strings of one element type are `==`
  (INFERENCE, as unify's rule of 2026-11-30): the held MENDELS code has
  33 `X == ""` / `X \== ""` tests comparing a string read or built at
  run time with a fresh literal; under the storage rule every one fails
  (or its `\==` holds) whatever was typed.  bind_win.esp's create name
  prompts are among them (see the census below).
- espc: new_stack_vector/2 (blt 1a, kl0_opcodes.tsv row 1a,
  KNOWN-PLAINTEXT, kl0 has it since step 3i; reduce.esp:384
  heap_to_stack/2), and `Obj!X` / `Obj!X := V` with X a variable: the
  name's register loaded from the variable instead of a put_atom (blt
  27/2f take the name in a register, KNOWN-PLAINTEXT; a variable's value
  there INFERENCE; reduce.esp:405-410 get_var/set_var).  MENDELS's
  refused predicates went from 64 to 8 (reduce 27 -> 0, db 26 -> 1, table
  4 -> 0; db realloc/1's held `new_heap_vector(Obj!content, New)` has its
  arguments swapped and is not called; switch_data 6 and flat_mdl 1
  unchanged).
- psi/mendels_simpos.py: `:is_special(#character, C)` (io_win.esp:103
  write/2), INTERPOLATED: C an integer in the JIS special range
  8481..8567 (kappa2 kernel/rdo/RDO.MAC:373-374; the selector
  HELD-SOURCE kappa2 typewin.esp:382), failing on anything else
  (INFERENCE).
- psi/standin/as_standard_io_window.esp (new): putc/2 (key#cr a new
  row, io_win.esp:30's nl/1, INFERENCE), putt/2 (a standard_io_buffer's
  putt, reread, getl, as MENDELS's own to_string), draw_cursor/1 (not
  drawn, OURS), gett/2 (codes read and echoed up to RETURN after a full
  stop, window.md "terminated by full stop and return", Giho 8609 p20;
  the body OURS).

(4) PIMOS.  Recorded live from PROMPT.pkl with this drive
(tools/mendels_retape.py on a pin carrying DOIT), the tape is 249
exchanges, the first 196 byte-identical to the 196-exchange tape (TSL's);
PIMOS's instructions to the stop 10,284,955 (9,378,557 before: the
tableau, 906,398 more); the live end frame is the replay's
(DOIT_FRAME).  test_mendels pins the new string and file I/O
(STRINGS_IO_DOIT, FILES_IO_DOIT).  The tape keeps DOIT as its
`actions`; SPECIAL and TSL still replay to their stops and frames on it.

Census (100 seeds each, seed by seed against a before-run on 3857f846,
OURS input): census 8 differs in 3 seeds (5, 90, 97), census 30 in 1
(60); the loud/wait counts are unchanged (census 8: 98 waits and 2
polls; census 30: 99 and 1).  Each changed seed types an empty name
(`('type', '')`) at a bind create prompt, whose stop before was that
prompt asked again (`waits: mendel##system_io < mendel##bind_window`):
bind_win.esp select_create/2 (:266-298) tests `String2 \== ""` and
otherwise abandons the create (`; true`), which under the storage rule
never happened.  Now the create is abandoned and MENDELS waits for the
next pick (seeds 5, 97, 60: `mendel##mendel_window < mendel##piping`;
seed 90: `mendel##bind_window < mendel##piping`), the held behaviour.
Census 8's ranks: piping 49 (47 before), bind 13 (12), system_io 12
(15).  test_mendels_drive's pinned seeds (SEEDS) and CENSUS30 drives
are unchanged.  test_mendels_drive test_register_yes now sees the
tape's `tableau` after compiled1 on the ESP device, and test_mendels
test_package 8 refused (64 before).

Injections, OBSERVED 2026-12-02 (`tools/inject_run.py
tools/injections/mendels_doit.json`):

| injection | failed |
|---|---|
| empty_strings_by_storage (kl0 same_term's empty-string rule off) | test_doit |
| doit_at_save (TSL_TITLE_ITEMS doit at save's place) | test_doit, test_library_fixed_only |
| no_new_stack_vector (espc's BUILTINS row removed) | test_doit |
| slot_name_atom_only (espc refuses `Obj!X` with X a variable again) | test_doit |
| is_special_always (the character model always succeeds) | test_doit |
| gett_no_wait (gett/2 reads `.` without waiting) | test_doit |
| tape_save_not_doit (the tape's drive clicks save) | test_doit |

(7 of 7 caught, each as documented; the tree byte-identical after.)

**The ok step (2026-12-02).**  The owner's decision (2026-12-02): type
`ok.` at reduce.esp's `ok?` (OURS input; reduce.esp :go/5 discards the
term, `:input(#reduce!msg_class,_)`), then go on to [6]'s menu and its
exit.

(1) The drive (test_mendels_drive.OK, 29 actions: DOIT, then `ok.` and
RETURN).  as_standard_io_window gett/2 reads `ok.` (the line ends in
`.`), reduce.esp :go/5 kills the Program Adjustment window, and
main_reduce.es io/4 writes TEMP>tab_to_main.std (write_file/3) and
answers PIMOS `ok`.  The file (OBSERVED, OK_WRITTEN):
`omega_automaton.`, `methods([]).`, `start_node(1).`,
`omega_nodes([]).`, and no edge.  The tableau's edges (tableau.std, the
doit step's) are five: the dummy e(0,1,..) read_file/3 drops, and four
labelled `invisible`, which trans_edge_form2/3 makes `m(..)`, an
invisible method; reduce.esp takes `m(..)` edges as epsilon moves
(setof_eps_act/3, :185) and builds the DFA from `g(..)` transitions only
(:156, :227), so the reduced automaton has a start node and no
transition (HELD-SOURCE reading).  Why the tableau marks all four
invisible is not in the held .kl1 files: tableau.kl1 reads
atomic_propositions([2]) and formulas([]), and no held .kl1 holds the
word `invisible` (the compiled tableau in mendel.exe does); INFERENCE:
`domain([2])` names neither method t1 nor t2.  (Corrected 2026-12-04:
the rule IS held, in the graph module's source mendels/graph_omg_pe.k
:209-227, a `.k` file the search above missed; the inference holds.  See
"The TSL edges" below.)

(2) PIMOS (live): it closes main_reduce's device and sends `tableau_exit`
to the main ESP device (main.kl1 call_KL1/2 :104-108; test_mendels
STRINGS_IO_OK); the tsl phase runs tsl_input go/3's second clause with
tableau_exit (tsl_input.esp:137-140): tsl_interf.esp tableau_graph/2
(TEMP>$current.med, `[],[],[],[].`, is written there, OBSERVED; by its
save_graph/5, INFERENCE), reads tab_to_main.std, and data_chk/2 gives [] (list_chk2/1
refuses a lone start_node).  show_menu/3's first clause (:114-119)
writes `WAR: TSL graph data not exist` (system_io.esp:288) in the system
window, sets the next phase to tsl and opens no menu; tsl_input waits for
a pick in the TSL windows (OK_STOP `waits: mendel##mendel_window <
mendel##tsl_input`; docs/simpos/screens/mendels_ok.png, OK_FRAME, the
live end frame the same).

(3) The stop.  manual.j:265 [6] "タブロー法実行が終了するとメニューが現れる
ので，exitを★して，TSLフェーズをexit": the menu it names (tsl_interf's
show_graph: ` graph `, `  mdl  `, ` exit  `) does not appear for this
input, so its exit cannot be picked, and [7] (:266, "TSL式から状態遷移図が
作成されるとメニューが現れるので適当に★") is not reached.  The drive
stops; no exit is improvised (the TSL title's exit or the Top Menu
would be a step the manual does not name here).  Open for the owner: a
TSL input whose automaton has edges (the held code's only examples are
tsl_input.esp's comments, `domain([1])`, `domain([2])`, `[**a]`, `@@a`,
:159 :181 :363 :497; the archive holds no .tsl file), or leaving the
tsl phase another way.

(4) Nothing new was needed on the PSI side or in kl0/espc.  The tape,
recorded live from PROMPT.pkl with OK, is 251 exchanges, the first 249
byte-identical to the doit step's; PIMOS's instructions to the stop
10,306,138 (10,284,955 before: 21,183 more).  test_mendels pins
EXCHANGES 251, ACTIONS 29, INSTRUCTIONS, STRINGS_IO_OK (no new file
I/O) and TAPE_FRAME; DOIT, TSL and SPECIAL still replay to their stops
and frames on the new tape (test_doit now checks the tape's actions
start with DOIT); test_register_yes sees `tableau_exit` in after
`tableau` out.

Injections, OBSERVED 2026-12-02 (`tools/inject_run.py
tools/injections/mendels_ok.json`):

| injection | failed |
|---|---|
| ok_without_full_stop (the drive types `ok`, no `.`) | test_ok |
| full_stop_jis_not_ending (gett/2's `.` test misses JIS 8485) | test_ok |
| tape_without_ok (the tape's drive ends at doit) | test_ok, test_tape |
| tableau_exit_renamed (PIMOS's `tableau_exit` on the tape renamed) | test_ok, test_register_yes, test_tape |

(4 of 4 caught, each as documented; the tree byte-identical after.  An
injection on gett/2's ASCII `.` (46) was not caught: the drive's keys are
JIS (fep_bridge key_script, K.Str codes), so it was replaced by the JIS
one.)

The recommended-gaps injections re-run, OBSERVED 2026-12-02 on this
step's tree (`tools/inject_run.py tools/injections/mendels_recommended.json`,
the same tests as the 2026-11-30 table in "MENDELS's recommended gaps",
which stays as it was then).  All 9 caught; 6 sets differ from that
table, and the spec's `expect` lists are now these:

| injection | failed |
|---|---|
| empty_strings_by_storage | test_doit, test_empty_strings_unify, test_mdl, test_ok |
| empty_strings_any_type | test_empty_strings_unify |
| minus_not_a_builtin | test_compile, test_doit, test_edit_expanded, test_expand, test_garnet, test_mdl, test_mendels_anchor, test_minus_cells, test_minus_values, test_negative_float_and_immediate, test_ok, test_package, test_reduce, test_register_yes, test_special_reduce, test_tsl |
| minus_no_negation | test_minus_values |
| minus_float_refused | test_compile, test_doit, test_edit_expanded, test_expand, test_minus_values, test_ok, test_reduce, test_register_yes, test_special_reduce, test_tsl |
| never_bound_ne_refused | test_divide_cells, test_never_bound |
| input_file_no_parsing_operator | test_compile, test_doit, test_mdl, test_ok, test_pool_syntax_error_fails, test_register_yes, test_special_reduce, test_tsl |
| reader_no_negative | test_compile, test_doit, test_edit_expanded, test_expand, test_ok, test_putt_save, test_reader_end_of_input, test_reduce, test_register_yes, test_special_reduce, test_tsl |
| buffer_putl_newline_after | test_bad_name, test_gett_fails, test_io_buffer_printed, test_or |

The extra failures are the drives added since 2026-11-30, each built on
the one before (EXPAND, then edit/reduce, register, compile, special,
tsl, doit, ok): a fault that stops EXPAND stops every later drive.
reader_no_negative was kept as it is, not narrowed: it removes the
reader's negative integers, and EXPAND reads the held example1.save
(data_io.esp restore_data/2), whose `,-1)` the reader then cannot read,
so the later drives fail for the same fault the injection claims
(test_putt_save reads the same three .save files directly);
test_reader_end_of_input reads a negative too.  buffer_putl_newline_after
no longer fails test_in (the IN drive's stop holds with the newline
after); the cause was not traced, and test_bad_name, test_gett_fails,
test_io_buffer_printed and test_or still catch it.


**The execute step (2026-12-02).** This is manual.j:279-285 §4 (5),
「変換（ｅｘｅｃｕｔｅフェーズ）」, plan E0 and E1
(psi/readme/mendels_execute_plan.md, whose E0 section has the full
trace). The drive starts from COMPILE_STOP, not from the tsl route.

(1) Execute needs an object other than the root. At COMPILE_STOP
reduce_graphic/0 has moved up to the root `****`, and execute says `ERR:
Current is root` (mendelmain.esp:522-529; EXECUTE_ROOT,
docs/simpos/screens/mendels_execute_root.png). So the drive (EXECUTE, 25
actions, all OURS input) does this:
- expands example1 again: a click at (700, 400), then pop-up row 3,
  expand;
- answers top_down's load menu (expand / file / buffer, read_load_menu/3,
  asked because example1 was expanded before) with `file`;
- clicks the Top Menu's execute;
- answers `Change phase ?` with Yes, as the manual says for bind and tsl.

(2) What MENDELS then does (OBSERVED):
- It writes the system window's messages 2, 3, 9 and 7.
- It writes TEMP>interface.kl1.1 (interf.esp) and TEMP>fmnet.dat.1
  (link_data.esp). Both are pinned whole (EXECUTE_INTERFACE,
  EXECUTE_FMNET).
- The ESP device answers PIMOS's io on device 50 with
  `execute([example1])`.
- The tape has no answer to that packet (it diverges at exchange 195,
  after the empty idle ones), so every process waits (EXECUTE_STOP,
  docs/simpos/screens/mendels_execute_stop.png).

No FEP request comes between the click and the answer: the files go to the
PSI's own store. The held interface.kl1 is a stub, not this writer's
output for any net: the writer pads its header and writes one-line clauses
for an empty table. So the file is compared with held anchors only: the
held example1.kl1's and fmparts.kl1's public lists, and the five terms
fmnet.kl1 reads.

(3) Three gaps closed:
- **esplex** (asm/simpos_census/esplex.py) split `****` (mendelmain.esp:480)
  into four infix `*`. That dropped phase(Class,execute), and inside
  example1 execute said `ERR: Current is root` as well. A symbol run now
  stays whole when splitting it would put an infix-only operator after
  its first part, as DEC-10 Prolog reads a symbol-character run (OURS).
  - KNOWN-PLAINTEXT: utter's fts##basic pp/2 `write(---->)` now compiles
    to its held template (test_librarian PLAIN utter 874 -> 875).
  - Census: dropped 485 -> 471 (mendels 17 -> 16), refused 11,729 ->
    11,727 (esp_census --write).
- **standard_io_buffer putt/3** (interf.esp:377-381): putt/4 without
  VarsOut (INFERENCE); a variable the table does not name refuses (OURS).
  It is unit-tested in test_mendels test_io_buffer_putt3. The drive
  itself writes only atoms with an empty table.
- **mendels.py's phase/2 watch** (OURS) refused at the root, while
  choice points left by the clause's sends were still above B0. It now
  fires only when none is left.

(4) The side item: `buffer_putl_newline_after` (mendels_recommended.json)
no longer fails test_in.
- The ok-step merge 0d276d56 changed no code, and the tape's first 249
  exchanges are identical, so neither is the cause.
- The cause is the operator pool (2026-12-01, extern.esp:99-102). With
  it, gett/2 reads the typed `in!` as `!(in)`, so the IN drive's
  signature carries no unread text, and the injected trailing newline
  no longer shows in it.
- With the pool turned off (Machine.input_pool returning None, in a
  private copy), IN's signature becomes `[gett/2 failed on 'in!']`,
  and `'in!\n'` under the injection: test_in would catch it again.
- BAD_NAME and OR still read unreadable text (`out?`, `in!` read without
  a pool), so they still catch it.

(5) E2, PIMOS live: psi/mendels_tapes/execute.json, recorded from a
PROMPT.pkl built in the agent's own scratchpad (it re-records doc.json
byte for byte). PIMOS compiles TEMP>interface.kl1 ("Compile Succeeded :
interface") and relinks ("Relink Succeeded"). Then execute.kl1 go/2 fails
on relink:do's `normal([...])`, where the V3.0 manual prints the atom
`normal` (e-proginfo.tex:476-477). The job aborts with no shell window.
MENDELS gets `execute_exit([example1],normal([...]))`, shows
compiler.msg, and has no phase/2 clause for that result
(test_execute_live, docs/simpos/screens/mendels_execute_relink.png). The
owner's decision is (a) a KL1 shim, (b) a PIMOS change, or (c) stop here:
psi/readme/mendels_execute_plan.md "E2". (History: the owner took (a) on
2026-12-03, and execute.json was re-recorded on the execute route; see
mendels_execute_plan.md "E2 finished, E3, E4".)

Injections, OBSERVED 2026-12-02 (`tools/inject_run.py
tools/injections/mendels_execute.json`; 5 of 5 caught, the tree
byte-identical after):

| injection | failed |
|---|---|
| symbol_run_split_as_before (esplex splits `****` again) | test_execute, test_known_plaintext, test_mendels_anchor, test_package |
| putt3_missing | test_execute, test_io_buffer_putt3 |
| putt3_table_ignored | test_io_buffer_putt3 |
| putt3_unnamed_written (no refusal) | test_io_buffer_putt3 |
| phase_watch_ignores_b0 (the watch as before) | test_execute |


**The TSL edges (2026-12-04).**  The owner's decision (2026-12-04):
"write a tiny OURS .tsl input, labelled OURS (no held .tsl exists), that
gives reduce.esp an automaton with visible g(..) edges, so manual.j §4
(3) [6]'s display menu (graph, mdl, exit) and [7] are reached".  The
input is not a file: one domain line typed at `tsl>` (manual.j:262-263
[3]-[4], keyboard), as the doit step typed `domain([2])`, and no
formula.  OURS:

    domain(['t1(example1,1)'])

(1) The rule, HELD-SOURCE.  The tableau's graph module is held as source,
mendels/graph_omg_pe.k (module `graph`, compiled into mendel.exe, which
shell.com1 loads and relinks).  For each method the net can fire,
generate_new_node_net/6 (:209-214) asks prim:member(MID, APL).
generate_new_node_net2/7's `yes` clause (:216-222) decomposes it with
decomp.kl1 decomp_main(single, [MID], F, EL); for no formula that is
d(single,AP,true) (:100-101), `e([AP],[],[])`, so the label is
l([MID],[]).  Its `no` clause (:223-227) labels it l([MID],invisible).
APL is main_to_tab.tsl's atomic_propositions, the domain lines' elements
(tsl_input.esp domain_elements/2 :392-397, written at :382).  MID is the
flat method's name (fmnet_data.esp put_number/3 :204-208), OBSERVED in
TEMP>fmnet.tsl as `m('t1(example1,1)',[0,1],[0,1])` and
`m('t2(example1,1)',...)`.  domain([2]) names neither, so the doit
step's four edges were all invisible.  main_reduce.es trans_edge_form2/3
(:79-82) then makes l([AP],invisible) `m(AP)` (an epsilon move) and any
other one-AP label `g(AP)`.  ck_only_domain/2 (tsl_input.esp:721-724)
takes any non-empty list of atomic terms, so the quoted atom is a legal
domain.  INFERENCE: that the PSI's putt/2 writes it back quoted
(psi/simpos_files.unparse's quoting is OURS); tsl_interf.esp edge_chk/1
needs the automaton's method read back as an atom (`atom(M)`), which a
putt that did not quote would break.  OBSERVED (tsl.json): tableau.std
has t1's edges e(1,1,..) and e(2,1,..) visible, l(['t1(example1,1)'],[],..),
and t2's invisible; tab_to_main.std is `methods(['t1(example1,1)'])`,
`start_node(1)`, `omega_nodes([1])`, `e(1,1,'t1(example1,1)')`: one
state and one self-loop (t2's epsilon moves merge node 2 into node 1).

(2) [6]-[7] (tsl_interf.esp tableau_graph/2).  data_chk/2 keeps the edge,
so show_menu/3's second clause (:120-127) shows the `display` menu at
the mouse (mendels_tsl_menu.png).  graph (row 0): graphic/5 collects the
methods and states (two simpos `set`s), pipe_data/3 and graph_data/4
build the drawing, and draw_graphics setting_refresh/2 draws the start
state (marked) and t1, linked both ways (mendels_tsl_graph.png).
display/5's third clause repeats, so the menu comes back.  exit (row 2):
graphic/5 gives exit, resume_graphics/5 puts the net back, tsl_input.esp
reread_tsl/3 gives NextStage top, and MENDELS waits for a Top Menu pick
(EDGES_STOP; mendels_tsl_exit.png, the same as the live end frame).  The
manual's [6] "exitを★して，TSLフェーズをexit" and [7] "メニューが現れるので
適当に★" are read as this one menu: picked once (graph, [7]), then exit
([6]).  The held code shows no other menu here.  mdl and [8] save are
not driven.

(3) New on the PSI side, found on the way (each stopped loudly before):
- simpos `set` (psi/standin/set.esp): create/3, add/2, clear/1,
  get_contents/2.  Only prose is printed (TR-056 p8: a set is a bag with
  no duplicates); the order of the contents is OURS (first added) and
  fixes the graph's layout.
- A bracketed comma term inside a vector is ONE element.  `{state,
  (StatName,StatTp)}` (setting.esp:1305, mk_CData/3) must equal the key
  `{Tp,Nm}` that sch_line/6 builds from `(Tp,Nm,_)`.  espc read it as
  three elements, so partners_AvLnP/5 (:869-877) found no partner and
  divided 0 by 0.  Now esplex marks a bracketed comma (esplex.Paren) and
  espc.flat_vector stops at it.  A conjunction in a body is flattened as
  before, and psi/esp_reader.py's runtime reader already read
  `{s,(1,on)}` as two elements.  Only setting.esp:1305 has this form in
  MENDELS and the stand-ins (scanned).  doc.json, execute.json and
  port.json were re-recorded on this tree: byte-identical.  test_espc
  test_vector_bracketed_comma.
- get_atom_string/3 fails on an integer (INFERENCE from draw_graph.esp
  line_color/3 :1295-1303, whose first clause asks the string of a
  state's name, here a node number, and whose second clause gives black).

(4) The tape.  psi/mendels_tapes/tsl.json, recorded live from PROMPT.pkl
(route doc) with EDGES (31 actions): 253 exchanges, the first 215 the
same as doc.json's; PIMOS 10,304,511 instructions to the stop.  Every
goal waits; the main ESP device's io that brought tableau_exit is not
answered, since the Top Menu waits inside it.  Re-recorded:
byte-identical.  doc.json keeps domain([2]) and its `WAR: TSL graph
data not exist` stop.  Tests: test_mendels_drive test_edges_steps (each
prefix's stop, frame and screen; the three files) and test_edges_live
(the tape).  Since DISC's owner decision (b) (2026-12-09, a scrolling menu's
inside size in characters; psi/readme/disc.md) the TSL menu wraps the
string onto a second line: the three replayed frames and screens moved
(224 dots more each; stops, files and every exchange the same), while
the tape keeps its live 2026-12-04 screen (EDGES_LIVE_SCREEN) until it
is re-recorded on a re-made PROMPT.pkl.

Injections, OBSERVED 2026-12-04 (`tools/inject_run.py
tools/injections/mendels_edges.json`):

| injection | failed |
|---|---|
| vector_paren_flattened (espc's brace back to flat/1) | test_edges_steps, test_vector_bracketed_comma |
| get_atom_string_integer_refused | test_edges_steps |
| set_duplicates_kept (set add/2 keeps a second 1) | test_edges_steps |
| drive_domain_names_no_method (`domain([2])` again) | test_edges_live, test_edges_steps |
| drive_picks_mdl_not_graph (row 1 for row 0) | test_edges_live, test_edges_steps |

(5 of 5 caught, each as documented; the tree byte-identical after.)  One
more was tried and dropped: set_order_reversed (add/2 puts the element
first) is NOT caught, since this graph has one method and one state, so
no order shows; the OURS order stays undiscriminated.

[7]'s mdl and [8] save: done 2026-12-09 (tape tsl_save.json; the
section "TSL [7] mdl and [8] save" below).

## kanji_16 drawn (2026-12-09)

`font:kanji_16.font` is now a real 16-dot JIS font (`psi/kanji_font.py`;
held grape_16 glyphs, Shinonome 16 for level 2), so every MENDELS window
opened in it draws kanji and 16-dot cells.  Every drive's stop and
exchange count is unchanged; the frame pins moved (31 PNGs, 47 sha
pins in test_mendels, test_mendels_drive, test_live and the four tapes'
`screen`).  Each re-pinned frame was checked against the run with the
old substitution (test_11's file under kanji_16's name): the
changed dots all lie in the cells of glyph commands only one run drew,
and the other device commands are equal but for (a) extra clear fills
of a text pane that scrolls sooner with 16-dot lines (the drive screens)
and (b) the icotext mixin's title line 2 dots taller.  Two changes
followed from the cell:
- `standin/as_menu.esp` drawn_items/10 (OURS look): an item is drawn
  when its font line fits, its row's 2 spare dots cut to the inside.
  The method editor's title strip is 16 dots inside (a test_11 line plus
  2); with an 18-dot row nothing was drawn there.
- CENSUS30 `slots_command`: its last click, the Top Menu `bind` place
  (491, 29), fell on the method editor title's `slots` in test_11's
  cells; `slots` is now x 708-788, so the drive clicks (748, 29) and
  reaches the same stop.

## TSL [7] mdl and [8] save (2026-12-09)

PROMPT.pkl was rebuilt first (docs/oracle_suite.md "The checkpoint"),
and the four tapes re-recorded from it by tools/mendels_retape.py
(`--pin` for tsl, execute, port): doc.json 251, tsl.json 253,
execute.json 324, port.json 308 exchanges, each **identical byte for
byte**. The stand-ins changed since the last recording (kanji_16,
editor_text_buffer, coordinator, the queues) changed nothing PIMOS sees.

Then manual.j §4 (3) [7]-[8] (:266-267), the last tsl steps not driven:
test_mendels_drive.SAVE (36 actions), tape psi/mendels_tapes/tsl_save.json.

- [7] "a menu appears; pick as you like": after graph (EDGES), mdl (the
  display menu's row 1). tsl_interf.esp graphic/5 (:144-154) rebuilds the
  net, sets the automaton as edge data, writes it as the MDL object
  `'$current'` (TEMP>$current.mdl, `states(['$e1'],['$e1'])`, body
  `example1([],[],[])`; .kl1 and .med beside it) and expands it: the
  graphic pane shows the state `$e1` over example1
  (mendels_tsl_mdl.png). The menu comes back; exit restores the net, the
  same frame as EDGES's exit.
- [8] "to save only the TSL text to another file, pick save in the TSL
  window and type a file name": the Top Menu's tsl, then the TSL title's
  save. tsl_input.esp save_command/0 (:274-282) asks `file name>` on the
  system window (open_file/3 :1087-1095); the OURS name `pnet.tsl` is
  typed; the domain line is written to USER>pnet.tsl
  (`domain(['t1(example1,1)'])`, no newline: write_string, the held
  code's) and `*: save end` (system_io.esp:407) shown
  (mendels_tsl_save.png); tsl_input waits for the next pick.
- The Top Menu's tsl is clicked TWICE (OBSERVED). `ok.` was typed in
  MENDELS's system window (mendel##io_win, the selected window then),
  which is removed after it: from SAVE[:29] to SAVE[:32] the
  coordinator's `selected` is 0 (traced; the display menu's picks go to
  the menu, not to clicked/4). So the first click on MENDELS's base
  window only selects it (the status band's box `basic_window/4`) by the OURS
  coordinator rule (standin/coordinator.esp clicked/4, pmacs.md §4.6:
  "the first one only selects"). The second enters the tsl phase with no
  `Change phase ?`. A single click leaves the save click to open
  `Change phase ?` instead. Whether SIMPOS passed a selecting click on
  to the window: see "The selecting click: the manuals searched" at the
  end of this page (the rule is PRINTED for SIMPOS 1.0; the later
  releases are not settled, so the OURS rule stays, as the owner's
  2026-12-09 decision).
- PIMOS is not asked again: tsl_save.json is tsl.json's 253 exchanges and
  5 empty ones (one per extra idle moment), PIMOS 10,304,511
  instructions as EDGES.

Tests: test_mendels_drive test_save_steps (each prefix's stop and frame,
the two screens, the files written) and test_save_live (the tape).
Since DISC's owner decision (b) (a scrolling menu's inside in characters,
merged 2026-12-09) the replayed frames and the two screens moved as
EDGES's did (224 dots more each; stops, files and exchanges the same);
the tape keeps its recorded screen (SAVE_LIVE_SCREEN) until it is
re-recorded on the current stand-ins.
Injections (tools/injections/mendels_save.json, tools/inject_run.py),
OBSERVED (3 of 3 caught, as documented):

| injection | failed |
|---|---|
| drive_tsl_clicked_once (the selecting click dropped) | test_save_live, test_save_steps |
| drive_picks_graph_not_mdl (row 0 for row 1) | test_save_live, test_save_steps |
| first_click_not_only_selects (coordinator clicked/4 passes the first click on) | test_save_steps |

MENDELS's §4 is now driven to its end on all three routes but for the
spc pane (a TSL formula: the manual names none) and the closed PIMOS
windows left on the PSI (mendels_execute_plan.md "The port net", Open).

## The selecting click: the manuals searched (2026-12-10)

The owner (2026-12-09): search the manuals first; if they do not settle
it, keep the OURS select-only rule and record it. The question: when a
click selects (raises) a window that was not selected, does SIMPOS pass
that click on to the window as well?

What the held pages say (each page image read):
- **PRINTED, SIMPOS 1.0 (May 1985).** TM-112 PDF p9-10 (folios 5-6),
  §3.1 "Selecting windows": "A click of the mouse in a window may have
  two different meanings: 1. if the window is the currently selected
  window, the click will be a message to the font editor. 2. if the
  window is not the currently selected window, the click will be a
  message to the window manager. If it is a single left click, the
  window manager will select this window as the new currently selected
  window. Otherwise, the window manager will simply ignore the message."
  The exercise after it ("Select each window at least twice. Try ... to
  avoid sending any message to the font editor when doing it") confirms
  that the selecting click does not reach the program. TM-115 PDF p111
  (folio 106, §7.3.1) states the same limitation ("it is not possible
  for a program to read an input from a window which is not selected")
  and adds: "The next release of the window system will allow the user
  to read from a window which is not selected."
- **PROSE, the later releases, not decisive.** TM-126 PDF p7 (June
  1985): when the mouse cursor is on a window fully visible on the
  screen, the click goes to that window. TM-225 PDF p11 (folio 10,
  August 1986) §6 (3): keyboard input goes to the one selected window,
  which "the user can change freely with the mouse"; mouse input goes to
  the window under the mouse marker. Neither says whether the click that
  changes the selection is delivered too. TM-883 PDF p16 (May 1990,
  PIMOS quick manual §3.6): "click the left button on the CSP command
  window to select it, then type Control-C". This is the same two-step
  use, but it is silent on the click itself.
- **Searched, no rule found.** OCR of the held TR/TM and FGCS PDFs
  (`tools/ocr_grep.py`: "(not|un) selected window", "select(s) the
  window", selected/click in English, 選択/クリック, セレクト/クリック).
  Also the text members of all 364 held archives (34,165 members:
  `has_been_selected|select_notifier`, "first click|selecting
  click|click ... unselected", クリック...選択). The hits are
  select_notifier users (paragraph p_vwin.esp, kappa2 pbwin.esp and
  basewin.esp, UIWIN.DOC) and application manuals (argus-v, sme). None
  states what the window system does with the selecting click. The
  SIMPOS window system's own source is not held.

**Result.** The OURS rule (standin/coordinator.esp clicked/4: the first
click on an unselected window only selects it) is the printed rule of
SIMPOS 1.0. Whether the later release that MENDELS ran on (1992) still
consumed the click is not printed: TM-115's "next release" and TM-225's
"mouse input goes to the window under the marker" leave it open. Per
the owner's 2026-12-09 decision the rule stays (OURS, with the 1.0 basis
PRINTED), and SAVE keeps its two clicks. No frame, tape or test moved.

One difference from TM-112 is noted but not changed (a stand-in, which
another agent owns): coordinator.esp double_clicked/4 *selects* an
unselected window on a double click. TM-112 p10 says the window manager
ignores any click on an unselected window that is not a single left one.

## MENDELS's last two items (2026-12-10)

Two items are left in §4: the closed PIMOS windows, and a formula in
the TSL window's spc pane. For each, this section gives what the held
sources decide and then the owner question. Nothing was driven and no
tape moved.

### The closed PIMOS windows

On the port route, PIMOS sends abort (70) and close (60, `fep#close`,
ref/pimm/fep.py:21) to the port window and to the shell's window. Both
windows stay in the coordinator's list and on the screen
(mendels_execute_plan.md "The port net", Open).

HELD (pimfep.ptf, read with `python3 -I asm/ptfdump.py pimfep CLASS
[--list]`; sends as the dump lists them):
- `as_pimos_device` close/3 sends only reply_message/2 and
  set_close_flag/2.
- `pimos_window_editor`'s close/3 after-demon sends get_window/2 and
  input_data/2. That puts an event on the window's input, which wakes a
  waiting reader; it does not remove the window.
- `pimos_window` close/1 (@59) is `dc 01; fe`, i.e. `:close(W) :- !,
  fail;` (the form KNOWN-PLAINTEXT from kappa2 check_eov/1,
  kl0_opcodes.tsv dc). The PIMOS window refuses SIMPOS's own close.
- `pimos_window_process` goal/1 puts `normal` on the creation status
  and runs window_loop/3. After that loop it sends nothing to the
  window. abort_loop/1 is `:- !, fail` as well.
- Across all 47 pimfep classes, the only kill/1, hide/1 or deactivate/1
  sends are elsewhere: PIMOS's own hide/deactivate commands, the FEP
  superviser's windows, the message log's and network-error windows,
  the scratch window that pimos_window_process get_max_size/6 kills,
  the login requester, and
  pimos_standard_io_window kill_window/1. pimos_standard_io_window is
  not the class of these two windows.

So the held FEP never erases a PIMOS window when PIMOS closes it. What
SIMPOS does when the window's process ends is not held. The SIMPOS
process and window classes are not held, and pimosman's I/O chapters
(Eman/e-io.tex, e-ioctrl.tex) say nothing about the window after
close.

**Owner question.** Options:
- (a) Keep: the closed windows stay on the screen, as now.
- (b) OURS: the coordinator removes a PIMOS window when its device is
  closed.
- (c) OURS: the window is hidden (deactivated) on close.

(b) and (c) change stand-ins (pmacs_window/coordinator, owned by the
SIMPOS apps agent) and re-pin the port route's frames.
**Recommendation: (a).** The held FEP code does nothing to the window
on close, and the held class refuses SIMPOS's close. The only unknown
is SIMPOS's process-end handling, and no held page says the windows
vanished.

### The spc pane: a TSL formula

manual.j §4 (3) [4] says to type "a TSL formula" in the system window.
It names none, so the route types only the domain line (EDGES: the
owner's decision, 2026-12-04). The held sources decide the syntax:
- **HELD-SOURCE, tsl_input.esp:1413-1431**: the operator table.

  | meaning | typed (user-interface) | internal |
  |---|---|---|
  | always | □ | `**` |
  | next | ○ | `@@` |
  | eventually | ◇ | `<>` |
  | not | ¬ | `~~` |
  | until | ∪ | `$` |
  | and | ∧ | `&&` |
  | or | ∨ | `###` |
  | implies | ⇒ | `=>` |

  The precedences are at :16-43 (fy 50 for the unary operators; xfy 70,
  100, 120, 150 for the binary ones). Both sets are put in the TSL
  buffer's operator pool (:66-104), so either spelling parses.
- type_TSL/2 (:707-708): any term that is not `domain(..)` goes to the
  spc pane.
- spc_to_internal/3 and change_spc_operator/2 (:770-829) turn the typed
  operators into the internal ones. An internal spelling passes
  unchanged (the last clause). Two named forms are built in: `halt`
  becomes `◇halt ∧ □(halt ⇒ ○□halt)`, and `finite(P)` becomes the
  formula at :823-828.
- tableau.kl1:105-175 reads the domain and the spc list from
  TEMP>main_to_tab.tsl; cg_or2/2 rewrites `=>` as `~~P # Q`.
- **SCREENSHOT, FGCS'92 demo 18 (lit/fgcs/1992/FGCS92jp-demo/
  92jDEMO18.pdf PDF p4, 図2, pane [6]; read at 300 dpi, small print).**
  The text under the figure says "the user describes the ordering
  constraint in [6] in temporal logic". The pane holds three formulas
  over the power-plant example's methods:
  `□(append_datas ⇒ ○(¬renew_DB ∪ find_changes))`,
  `□(append_datas ⇒ ○(¬trigger_klgs ∪ renew_DB))`,
  `¬append_datas ∪ init_act`. The ∪ glyph prints like `U`. The domain
  pane above it shows `domain([init_act, append_datas, find_changes,
  renew_DB, trigger_klgs, eval_klgs])`. That net (exp92) is not in the
  archive: its only nets are example1-3.mdl.

**Owner question.** Which formula to type for our net. Options:
- (a) None. Keep the domain-only TSL, as now.
- (b) OURS, on the printed pattern, for example1 on the EDGES route.
  For example: domain `domain(['t1(example1,1)','t2(example1,1)'])` and
  `□('t1(example1,1)' ⇒ ○(¬'t1(example1,1)' ∪ 't2(example1,1)'))`
  ("after t1 fires, t1 does not fire again until t2 has"). Typed with
  the user-interface symbols if the PSI keyboard path can give their
  JIS codes, else with the internal spelling (`**`, `=>`, `@@`, `~~`,
  `$`), which parses the same.
- (c) The held built-in `halt` or `finite(P)` as the spc line. It is
  held, but what it means for example1 is not printed.

**Recommendation: (b).** It follows the one printed use of the pane
(the FGCS'92 screen), and it exercises the tableau on a real
constraint. It is a new drive and a new tape (pim-mendels-retape), so
it would be a milestone of its own.

(d), added by the deep sweep (docs/deep_sweep_2026-12-29.md row 1): the
printed Robot set of TR-792 p.24 Fig. 8. **Owner's decision, 2026-12-29:
adopt (d).** Done the same day: "The Robot set (2026-12-29)" below. (b)
stays as it was run on 2026-12-27 (CONSTRAIN, an OURS formula), kept as a
regression pin.

## The TSL formula, proved and run (2026-12-27)

The steps of manual.j §4 that were left: the method editor (§4 (1)
《詳細の作成》), special_reduce's number (§4 (2) [4]), a TSL formula (§4 (3)
[4]) and a data format other than `window` (§4 (4) [3]). All input is OURS
(the manual names none); the steps are the manual's. Pinned in
test_mendels_drive: FORMULAS, LEVEL, DETAIL, CONSTRAIN, LIST.

**The TSL panes against the printed screen.** FORMULAS types the domain
line and the three formulas of the one printed TSL window (SCREENSHOT,
FGCS'92 demo 18, 92jDEMO18.pdf p4 図2, pane [6]). The panes show the same
text in the same form (`mendels_tsl_formulas.png`): operators infix, a
space after `□` and `○` before a bracket and between `⇒` and `○`, none
elsewhere, and a long row cut at the inside's characters less 2. The row
breaks differ, as our panes are narrower or wider than the printed ones
(next paragraph). The figure's net (exp92) is not held, so it is not
proved.

**FINDING, the default font's width.** The left column is as wide as the
EXTERN title's items in the default font (mendel_win.esp create_port_title/6,
30 characters and 6 dots of sash). test_11, OURS for the unheld font_13,
is 11 dots wide: 336. The printed screen's left column measures about 399
of 1280 dots, and 30 x 13 + 6 = 396: font_13's cell is 13 dots wide
(INFERENCE; the figure is Ver. 4.0, the held source 5.0). It also explains
sp_between_string/3's 15 + `window` = 21 characters, exactly what a
396-dot pane of kanji_16 shows less 2; ours shows 18, so EXTERN's
`window` and `list` lose their last characters. Not changed: the default
font is every SIMPOS screen's (owner question).

**The formula proved.** CONSTRAIN opens example1, edits t1 in the method
editor, and asks for `□(t1⇒○(¬t1∪t2))`: after t1 fires, it does not fire
again until t2 has. PIMOS's tableau returns two states: e(1,1,t2),
e(1,2,t1), e(2,1,t2), which is the formula's automaton
(`mendels_formula_graph.png`). MENDELS's mdl makes it part of the program
(`mendels_formula_mdl.png`): t1 takes `$e1` to `$e2`, and t2 becomes
`$t2_1` ($e1 to $e1) or `$t2_2` ($e2 to $e1) under an or-method. The names
are the open object's own (`t1`), as in the printed figure. A subobject's
name ('t1(example1,1)') is proved as well, but object_mdl.esp
loop_method_list/7 gives the arbiter to the object's own methods only, so
that program has its states and no method.

**The program run.** Registered, compiled by PIMOS, expanded, executed
(§4 (5)-(6)). Every t1 is followed by `$t2_2`, the transition that leaves
the state t1 entered, and `$t2_2` follows nothing else (72 firings
under the budget). example1 without the formula takes turns too
(execute.json), so the evidence is which transition fires, not the turns.

**The list format.** LIST sets `in!` to the list `[a,b]`: no port window
opens, m1 fires twice, `$blink-end`, and `exit` closes the shell
(18,011,053 instructions, 302 exchanges).

What was missing on the PSI side:

| gap | now | label |
|---|---|---|
| tsl_input.esp change_spc_operator/2: ten clauses dropped, so PIMOS got `□`, `⇒` and decomp.kl1 failed | esplex reads a quoted atom as the declared operator it names, where the text was a syntax error (16 items dropped, now 1) | HELD-SOURCE |
| no key for `□` | a character outside ASCII is typed as its JIS code (med_editor.esp:50-57 binds PF keys that enter the same codes) | OURS |
| `¬t1∪t2` read as one name | a two-byte cell the pool has as an operator is a token | SCREENSHOT |
| putt/2 wrote `'□'('⇒'(..))` | the buffer writes with its parsing pool, as get_unparsing_operator/2 already answered | SCREENSHOT |
| change_top_item/2 | as_menu, the item's row first | INFERENCE |
| the first row's next character shown twice at a break | a scrolling menu's last cell left free | SCREENSHOT |
| typed keys never reached the method editor | a key goes to the clicked pane's own waiting editor loop | OURS |
| edits never saved: med_show.esp items_to_In_Out_L/5 reads five elements where the items had four | retrieve_all_items/2 gives five, the fifth the status now | HELD-SOURCE (also EUODHILOS ruled2.esp:561-588) |
| PIMOS's `[ormethod(or1/or,[..],t2)]` not read, so the or-method never lit | a buffer whose pool was never asked for falls back on the system operators, for text that failed before | HELD-SOURCE use, INFERENCE |
| draw_line/8 `dotted` (links) | as_graphics, dots as long as the line is wide | PRINTED style, pitch OURS |

HELD-SOURCE oddity, left alone: expand_mdl.esp:364-371 states/5 marks only
the first initial state on, so mdl draws `$e1` without its token. The .mdl
and the run have both.

Tapes: constrain.json (431 exchanges, budget 24,000,000; at 20,000,000 the
net has not started firing) and list.json
are new. The five older ones, recorded again: doc 251, tsl 253, tsl_save
258, port 308, execute 324 exchanges, every one identical; the screens differ in the menus' last cell only.

Injections: tools/injections/mendels_formula.json (13).

manual.j §4 is now driven to its end, so MENDELS is RUNS-NO-ORACLE; the two
TSL panes match the one printed screen that shows them. The manual's own
screens (§3, §6) are ruled sketches of the panes and menus, not captures.

### The Robot set (2026-12-29)

The owner's decision (2026-12-29, on the deep sweep's row 1: "adopt"): the
TSL input is the printed Robot set of **TR-792 p.24 Fig. 8** (Uchihira et
al., 1992; MENDELS ZONE Ver. 5.0), read on the page image at 400 dpi.
Pinned in `psi/test_mendels_robot.py` (5 tests; tapes
`psi/mendels_tapes/robot.json`, 384 exchanges, and `robot_next.json`, 391;
injections `tools/injections/mendels_robot.json`).

**What is printed, and typed as printed.** The object Robot (LIBRARY
`Robot  Robot sy...`, the name field `>Robot`); EXTERN's six rows
`inport! outport? get_e get_r put_d put_e`; the methods in, out, r_to_e,
e_to_d; the places sleep (one token), resist, arm, exposure, development;
the domain `domain([in, get_r, put_e, get_e, put_d, out])`; the formulas
`□ ◇ (get_r∨put_e∨get_e∨put_d)`, `□ (in⇒ ¬in∪out)`, `□ (out⇒ ¬out∪in)`;
the file name `Robot.tsl`. Our EXTERN pane and formula pane show the same
rows as the page; the domain pane wraps at other columns (the font_13
FINDING above).

**What is not printed (INFERENCE).** On the page resist, arm, exposure and
development are subprocesses (big circles, names inside, dotted lines to
Robot's external methods: TR-792 p.6's synchronous links); their nets are
not on the page. TR-741 p.10 Fig. 6 draws the subprocesses of an earlier
Ver. 4.0 Robot, with two Trans processes instead of r_to_e and e_to_d. The
drive draws the net FLAT, the four subprocesses as state elements, the
arm's methods moving the one token resist -> arm -> exposure -> arm ->
development (`mendels_robot_net.png`). Building the hierarchical net
(four subprocess classes from TR-741 Fig. 6, then their P-/M-plug links)
is the open item; it is listed in docs/deep_sweep_followup_2026-12-29.md.
Also INFERENCE: the title `Robot system` (printed cut, `Robot sy`) and
typing `'Robot'` quoted (the held bind_win.esp check_atom/1 refuses the
variable Robot: `ERR: 'Robot' not match`, OBSERVED).

**FINDING: no automaton for the printed formulas.** With formulas 2 and 3 as
printed, PIMOS's tableau (held tableau.kl1) returns an empty automaton
(`methods([])`, `omega_nodes([])`), and after reduce's `ok?` (the "MENDEL
Program Adjustment" window, `mendels_robot_adjust.png`) MENDELS writes
`WAR: TSL graph data not exist` (`mendels_robot_tsl.png`). Why is not
shown here: in plain LTL the three formulas are satisfiable (in and out
never firing, get_r and put_e forever), so the cause lies in how the
held tableau or MENDELS's reduce reads the formulas with the net
(INFERENCE: its until needs `out` at the instant `in` fires, and the
net's own constraints then leave no fair run; not traced). The page shows the input before doit, so it does not say what
the 1992 run gave. TR-500 p.10 (read on the page image) prints "t1 and t2
fire alternately" as `□(t1⊃○(¬t1Ut2))∧□(t2⊃○(¬t2Ut1))`, with ○.

**ROBOT_NEXT: TR-500's form.** The same drive with formulas 2 and 3
written in TR-500's form (t1 = in, t2 = out): the tableau gives a 5-state
automaton (e(1,4,in), e(4,2,get_r), e(2,3,put_e), e(2,5,put_d), out back
to 1, ...; `mendels_robot_graph.png`), and mdl makes it part of the
program: states $e1..$e5, or-methods for out and get_e
(`mendels_robot_mdl.png`); saved to Robot.tsl. Not registered, compiled
or executed here (CONSTRAIN did that for example1).

**Owner question.** Which run is the route of record for TSL phase [4]:
- (a) the printed formulas, giving the empty automaton (the FINDING);
- (b) ROBOT_NEXT, the printed domain and formula 1 with 2-3 in TR-500's
  printed alternation form.

**Owner's decision, 2026-12-30 ("do recommended"): keep both pinned;
later TSL phases follow ROBOT_NEXT (TR-500's form).** No hierarchical
Robot net for now (the subprocess nets of TR-741 Fig. 6 are Ver. 4.0).

**Recommendation (as made): keep both pinned, (b) as the route of record.** (a) is
the page's text and shows the held tableau's verdict; (b) uses only
printed forms, and is the run that goes on to [6]-[8].

CONSTRAIN's OURS formula `□(t1⇒○(¬t1∪t2))` (2026-12-27) is the first
conjunct of TR-500 p.10's printed form; it stays OURS as typed.

