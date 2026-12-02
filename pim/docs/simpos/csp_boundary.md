# The held console processor and the machine: P5b steps 1-2 (2026-12-02)

Milestone P5b ("the held console processor boots the machine",
`../pimos_roadmap.md` §9) replaces the OURS boot (`ref/pu/u3e_ipl.py`'s
loader, pimm.py's loader) with ICOT's `pimmcsp.ptf` run on `psi/kl0.py`.
This page is steps 1 and 2: the census of the held CSP on our
interpreter, and the place where it touches the machine, read from the
held code. Nothing here builds the interface model (steps 3-5).

Labels: **HELD-SOURCE** (a held cell, cited `class pred @cell`; listings by
`psi/fepread/ptfread.py pimmcsp CLASS`), **MEASURED** (a number a tool
prints, pinned in `psi/test_csp.py`), **INFERENCE**, **OURS**.

Tools: `python3 -I psi/kl0.py census --csp` (the census, as `--fep`),
`python3 -I psi/csp_scan.py census|scan|boundary` (the ranking and the
static scan), `python3 -I psi/test_csp.py` (the pins, in `run_tests.sh`).

## 1. What the Pseudo PIM/m is, decided from the code

The question the roadmap left open: are `pseudo_memory` and
`pseudo_pe_process` the CSP's view of a PSI-III running the firmware, or
a simulation? **Answer: a view, of the same PSI-III the CSP itself runs
on.** Each pseudo PE is a SIMPOS process whose hardware context runs the
KL1 firmware; the CSP reaches it by context number. The multi-PE layer
(scheduling the PE processes in turn, the packets between them and to
the FEP) is ESP code in `pimmcsp` (`pseudo_multi_psi`). The evidence:

- `pseudo_pe_process` has natures `pseudo_pe_process simpos##process`
  (HELD-SOURCE, template). Its creator `$or$1/3` @322-32a sends
  `simpos##context:create_for_pseudo_pe_process/7`, a SIMPOS context
  creator made for it, then `create_core/4`. SIMPOS itself knows about
  pseudo PEs (`context` is a SIMPOS class; SIMPOS is not held, so the
  creator's body is not either).
- `pseudo_memory read_pe_word/5` @177-186: `get_pe_process_number/3` on
  `pseudo_pe_process`, then **blt 82** with the context number and the
  address (followed by the cell `integer 1000000`). `write_pe_word/5`
  @1a3-1b2 the same with **blt 83** (`integer 3000000`). A PE's memory is
  read by context number, through a built-in, not out of an ESP heap
  structure (HELD-SOURCE; the meaning of 82/83 is INFERENCE).
- The PCB of a PE's context: `pseudo_pe_process` `pcb_entry/4` @82 **blt
  90**, `set_pcb_entry/4` @d1 and `$or$2/1` @34b-35e **blt 94** (context
  number, `priority`, ... written into the hardware PCB on release).
  `start_code/2` @2a0-2a8 and `set_start_code/2` @2ae-2b6 read physical
  word 5 (blt 72), add `70` and `100 * N`, and read/write that word (blt
  72/73): the start code sits in a per-context table whose base is
  physical word 5 (HELD-SOURCE cells; "per-context table" INFERENCE).
- `pseudo_multi_psi` (natures `pseudo_multi_psi simpos##as_program`) is a
  SIMPOS program: slots `ready_pe_count`, `stop_pe_list`,
  `waiting_pe_list`, `first_candidate_reduction_limit`,
  `scheduler_status`; it sends `start_pe/1`, `stop_pe/1`, `resume/2`,
  `suspend/2`, `set_reduction_limit/2`, `send_to_PE/2`, `send_to_FEP/1`
  (HELD-SOURCE, skeleton). `pseudo_pe_process activate/1` @18e-1b0 ends
  in `suspend(pmp_scheduler)`. The PE processes take turns on one PSI-III
  under this scheduler (INFERENCE from the selectors).
- The KL1 microprogram is in PSI memory, not in the WCS proper.
  `pseudo_mpc read_wcs/4` @5af-5bf: for an address A with 0 <= A < 6800
  it reads physical word 4a02, then the word that one points to (B), and
  returns the two words at B + 2A and B + 2A + 1 (blt 72 x4). 6800 is the
  KL1 microprogram's size: `asm/mekbn.py` `IMG2_LEN = 0x6800`, and image 2
  of `pimm.MEkbn` is file words `0xba00 + 2A`, `+1` (MEASURED,
  `../pseudo_pimm_microcode.md`). So the microinstruction table the CSP
  reads has the file's layout (INFERENCE; that B is the code area plus
  0xba00 is not read). For 6800 <= A < 8000 the second clause @5c0-5d0
  uses **blt 78** at 30000 + A and 40000 + A: a second space, where the
  WCS addresses 6800..7fff live, among them 7ff8, the halt word
  `register_halt` reads (below).
- `pimm.MEkbn` and "dynamically swapped" (`../icot_software_survey.md`
  row "Firmware") fit: the KL0 firmware (`syspsi`) owns the real WCS and
  the KL1 microprogram is swapped in from that memory table when a PE
  context runs (INFERENCE; no held text says how the swap is done).

So for us: the "machine" behind the CSP is **one PSI-III with several
hardware contexts**, each a PE. `ref/pu` models one such PE's KL1
firmware on the PSI-III datapath; `ref/pimm/pimm.py` models PIM/m at the
KL1 level. The interface model (§7) sits where the built-ins and the
SIMPOS process and memory classes are.

## 2. The boundary: every machine-touching cell

`python3 -I psi/csp_scan.py boundary` lists them one per cell (MEASURED:
108 cells; `test_csp.py Scan.test_machine`). Every cell kl0 has no
handler for was located by predicate (`csp_scan.py scan`) and read; the
ones that touch the machine are in `csp_scan.MACHINE`, the other 89 are
not (§4). By opcode, with the shape
the cells show (operand bytes A B R) and what they suggest:

| Built-in | Cells | Shape (HELD-SOURCE) | Meaning (INFERENCE) |
|---|---|---|---|
| blt 72 | 42 | A, ^B, ^R: `72 04 00 04` reads at X4 into X4, X0 overwritten | read physical word at A_A: tag to A_B, value to A_R. cil `src/cil_kl0.esp`:203/416 has a 3-argument built-in `physical_word/3` (HELD-SOURCE name, binding to 72 INFERENCE) |
| blt 73 | 16 | A, B, C: `73 00 04 03` after `a7 04 00 00` | write physical word: address, tag, value; `set_physical_word/3` (cil :242/450, binding INFERENCE) |
| blt 78 | 4 | as 72 | read in the second space: `read_self/6` 48 `gevc`, 49 `mcr`; `read_wcs/4` 30000+A, 40000+A |
| blt 79 | 5 | as 73 | write there: `write_self/5` 48 `gevc`, 4a `set_mcr`, 4b `reset_mcr`; `write_wcs/4` @8a0-8a5 |
| blt 82 | 3 | N, A, then `integer 1000000` | read word A of context N's memory (`read_pe_word/5` @182, `reduction_limit/2` @208, `set_reduction_limit/2` @252) |
| blt 83 | 2 | N, A, V, then `integer 3000000` | write it (`write_pe_word/5` @1b0, `set_reduction_limit/2` @256) |
| blt 90 | 2 | N, I, ^V | PCB word (named, KNOWN-PLAINTEXT, `kl0_opcodes.tsv`) |
| blt 94 | 6 | N, I, V | set PCB word (named, INFERENCE, `kl0_opcodes.tsv`) |
| blt 81 | 20 | ^R | read the console: `csp_read_console_utility read_console/2` @23, `getc/2` @37, `getc/3` @50; `csp_inspector what_do_you_want/2` x11. cil names `read_console/1` (:217/430; binding INFERENCE) |
| blt 93 | 1 | N, I, ^R, then `integer 1000000` | read an EPCB word of context N, tag and value (`pseudo_pe_process epcb_entry/5` @72, the same trailer as blt 82) |
| blt 91 | 1 | ^R (`a7 00 00 04` first) | a system value by index 4, then `size_of_area5/2` (`pseudo_csp_pes set_kl1_heap_limit/2` @dd) |
| blt c4, c1, c3 | 2, 2, 2 | X, area, ^R | an area value of a context: c4 @152/155 (areas c, e) before `memory_manager submit(set_pe_code_area_top)`, c1 @163/166 after it, c3 @54 (area a) after `set_pe_system_area_top` and @22a (3) after `allocate_kl1_network_area` (`pseudo_memory`) |

Where they are (MEASURED, by predicate):

- `pseudo_mpc` (21): `read_wcs/4` @5b5-5ce (72 x4, 78 x2), `write_wcs/4`
  @88b-8a5 (72 x2, 73 x2, 79 x2), `read_self/6` @418-421, `write_self/5`
  @437-443, `read_pcb/4` @844-852, `write_pcb/4` @8b5-8c5.
- `pseudo_memory` (36): the PE word pair above, and the FEP network
  buffer in physical memory: `buffer_full/2` @60-66, `buffer_empty/2`
  @24b-251, `lock_buffer/2` @6e-74, `unlock_buffer/2` @7b-81,
  `write_packet/3` @8c-c3, `read_receive_buffer/2` @e4-137,
  `fill_buffer/3`, `fill_buffer0/3`, `fill_packet/5`. The Pseudo PIM/m's
  link to its FEP (`pimscsi##pseudo_scsi_handler`, named in
  `pseudo_csp_main_program`'s `other_names`) is a buffer in PSI memory,
  not SCSI (HELD-SOURCE cells; the string "FEP Network Read Buffer out of
  bounds." is pool 13/14).
- `pseudo_pe_process` (23): PCB (90 x2, 94 x6), start code (72/73 x7),
  ACB and EPCB words (`do_get_acb/4`, `do_set_acb/4`, `do_set_epcb/4`, 72/73
  x6; `epcb_entry/5` 93 x1), the reduction limit (82 x2, 83 x1).
- `pseudo_memory` also holds the area reads c1/c3/c4 (6) and
  `pseudo_csp_pes` the blt 91 (1).
- `csp_mpsi_data_converter convert_flt/2` @4e3-4ec (73 x1): makes a
  one-element vector (`blt 19` @4e4), takes the address of its element 0
  (`blt 38 00 01 01` @4e6, unnamed), writes a word with the tag of `flt`
  there (blt 73 @4e9) and reads the element back (`blt 20` @4eb): a tag
  conversion through the CSP's own heap, not the PE's machine (INFERENCE;
  it is counted with the machine cells only because it is blt 73).

The SIMPOS classes the CSP manages the PEs through (`csp_scan.py scan`,
114 sends whose nearest class reference is one of them; receiver pairing
INFERENCE): `memory_manager:submit/3` x3 (`pseudo_memory`
`set_pe_system_area_top/3` @51, `set_code_area_top/3` @160
`set_pe_code_area_top`, `get_kl1_network_area_environment/2` @222
`allocate_kl1_network_area`), `area:get_common_heap_area/3`,
`memory:release_common_heap_environment/2`,
`context:create_for_pseudo_pe_process/7`, `boot_process:get_instance/2`
(the `release` request @177-189), `process:get_process/3`,
`get_number/3`, `create/2-3`, `self/2`; and on instances `suspend/2`,
`resume/2`, `alive/1`, `status/3`, `terminate/1`.

Register reads go through the address tables: `csp_system_address_table
mreg/2` (the names `initsar pmp_pes pmp_ncab ... srhtb sridhtb`, already
used by `ref/pu/u3_goals.py`) and `csp_mm_reg/3`, then `pseudo_mpc
read/8` and `write/7`, whose local `read/7` @1ab switches on `mm`,
`epcb`, `pcb`, `acb`, `rf`, `wcs`, ... to the cells above.
`csp_halt_interrupt register_halt/2` @42f-445 reads register `wcs` at
`a7 01 7f f8` (@43c, 7ff8) with get/4, ands it with ff (@441-442) and
keys `register_halt/3` @44a on it (also cited in `ref/pu/pu.py`); 7ff8 is
in `read_wcs/4`'s second space (blt 78).

**The other direction, PE to CSP** (HELD-SOURCE cells, the links between
them INFERENCE):

- `yield_trap_handler` (natures `yield_trap_handler simpos##as_trap_program`)
  `initiate/2` @17-45 creates a `simpos##trap_process` and activates it;
  its `loop/1` @71 / `$or$0/2` @7f-a1 `wait/1`s, reads the trap's
  `cause/5`, `suspend(pmp_scheduler)`s, copies the four-word `pmp_vector`
  (blt 34 with trailer 3000000 @98) and puts it on `pseudo_multi_psi`'s
  `pmp_stream`. A PE's yield trap reaches the scheduler so.
- `pseudo_multi_psi` puts `halt` (@4ca, @4e6) on the CSP's interrupt
  stream; `pseudo_csp_interrupt_processor process_interrupt/4` @2f switches
  on `halt`, `status`, `all_pe_idle`, `no_longer_idle`,
  `illegal_pe_number`; `halt` sends `get_pes/2` and `pes_halt_interrupt/5`,
  which ends in `register_halt` (above). `pseudo_csp_interrupt_macro
  expand/7` names the causes the firmware can report: `gc_end`,
  `gc_mem_short`, `firmware_error`, `halt_inst`, `console_halt`,
  `read_word`, `display_word`, `get_ascii`, `put_string`, `cstrace_trap`,
  `spyed_pred_found`, ... (`ptfread --keys`).
- `simpos##interrupt_process:create/2` and `trap_process:create/2` are
  SIMPOS classes, not stood in (census `simpos` rows).

## 3. The boot commands traced

The console's command dispatcher is `csp_command_processor command/7`
@f9, a hash switch: `boot`->245, `clear`->253, `impl`->261,
`initialize`->26c, `ipl`->277, `go`->191, ... (HELD-SOURCE). Each sends
the like-named method of `csp_boot_command`, whose locals are:

| Command | `csp_boot_command` local | Sends (HELD-SOURCE) | Pseudo PIM/m |
|---|---|---|---|
| boot | `boot/1` @115 | `boot/3` per step: clear, init, impl, patch, ipl, start, in that order (@120-14d) | runs `boot.init`'s steps |
| clear | `clear/2` @cc | `get_pes/2`, `pes:clear/2` | `pseudo_csp_pes clear/2` @53 is empty: nothing |
| init | `initialize/1` @f0 | `get_mpc/2`, `pes:initialize/3` | `pseudo_csp_pes initialize/3` @59: `one_of_pe`, `put(pmp_stat, ...)`, `syspara_init/1`, `netinit/1` |
| impl | `impl/1` @2a5 | `pes:impl/3` with `impl_file`, `impl_file1` | `pseudo_csp_pes impl/3` @7b: `one_of_pe/2`, then the PE's **`load_kl0/2`** with `impl_file1` |
| patch | `patch/1` @25a | `patch_file/2`, `get_command_file_processor/2`, `patch_exe/2` | a command file (`pimm_patch.com`, not held: skipped, never stood in) |
| ipl | `ipl/1` @95 | `get_pe/3`, the PE's **`load_kl1/2`** with `ipl_file`, then `parameter(symbol, sym_file)` | the same |
| start | `start/1` @67 / `start_pimos/1` @2cd (`start(pimos, "20c")`) | `hex_to_dec/3`, `pes:start/2` / `start_pimos/2` (with `get(pmp_stat)`, `one_of_pe`, `title/4`) | `pseudo_mpc start_pe/2` @11d puts `{start_pe, PEs}` on `control_stream`; `pseudo_multi_psi start_pe/2` @17e, `$or$4/7` @5f9 sends the PE process `start_pe/1` |

Three findings change the roadmap's steps 3 and 4:

1. **In the pseudo machine, `impl` writes no control store.** The real
   PIM/m path is `csp_pes impl/3` @113 -> `csp_micro_loader load_micro/2`
   -> `load_5byte_wcs/6` / `load_2byte_wcs/5` -> `load_wcs/3` x2 ->
   `csp_pes_accessor load_wcs/3` @2fb -> the PE's `mpc` slot
   `load_wcs/6`. For the Pseudo PIM/m that is `pseudo_mpc load_wcs/6`
   @110-111: `get normal; proceed`, a no-op (HELD-SOURCE, pinned
   `Held.test_pseudo_mpc_load_wcs_is_a_no_op`). Instead
   `pseudo_csp_pes impl/3` sends **`load_kl0/2`**, which loads the file
   into the PE's code area as memory: `get_code_area/2`, then
   `load_memory/3` -> `csp_pes_accessor load_memory/3` (`area_address/3`,
   the `mpc` slot's `load_mm/6`) -> `pseudo_mpc load_mm/6` @18d ->
   `write_word/4` @3b7 -> `pseudo_memory write_pe_word/5` -> blt 83.
   `boot.init` agrees: `impl(on,"(Don't care on Pseudo)",
   "/usr/psi/pimos/kl1/pimm.MEkbn")`: the first file (the real machine's
   `.mbn`) is "Don't care on Pseudo"; `pimm.MEkbn` is the second, and the
   class's own default for it is `pmpsi:kl1kp.kbn` (`csp_boot_command`
   pool 9, HELD-SOURCE, pinned `test_boot_command_defaults`).
2. **`ipl` is `csp_micro_loader load_kl1/2`, not `csp_ipl`.**
   `csp_ipl` is the SIMPOS program that loads the CSP's own classes
   (`load_all_classes/2` @15-27 makes a process; `goal/1` @2c-30 sends
   `load_classes/1` to its `which` slot; `csp_main_program`'s
   `ipl_class` slot names it). `load_kl1/5` @1df gets the code area,
   puts registers `ihp`, `stadr`, `bmadr` (`put/3` @212, @224, @60b-61d),
   `version_maintenance/3`, and `load_5byte_mem/6` -> `load_memory/3`.
3. Both loaders read the file from the UNIX side: `$or$4/4` @59d-5f8
   tries `simpos##binary_file open/5` and else `str_machine_id me_psi/1`,
   `library get_class_object(simpos##unix_file)`, `open/4`,
   `read_unixfile/2`; the header is read by `get_code_from_buffer/4` and
   `get_dec_num/3` (four-byte fields, @12d-147 for `.mbn`, @187-1b6 for
   `.kbn`), the body as 5-byte words (`get_5byte_data/6`).

## 4. The census (step 1)

`kl0.census_csp()`: every method of pimmcsp's classes, each called once
with unbound arguments on a fresh machine, stand-ins loaded, receivers
by `new/2`. pimmcsp has 281 class records; 4 have no method at all
(L 16: `csp_boot_choice_window`, `csp_break_scrolling_menu`,
`csp_schedule_rule_menu`, `pseudo_pe`), so 277 classes give rows.

MEASURED, pinned in `test_csp.py Census` (after this step's one
stand-in method, §6; the baseline before it in brackets):

- 9,922 rows: 3,106 success [2,852], 1,088 failure [1,014], 5,702
  refused [6,033], 26 step limit [23].
- By category (`csp_scan.category`): run 4,194 [3,866], artefact 5,010
  [3,582], standin 313 [2,119], machine 164 [155], simpos 110 [89],
  files 91 [83], opcode 40 [28].
- Artefacts are stops of the census's receivers, not of the CSP: 2,090
  slot constants, 1,607 "no method" and 456 "no slot" (2,032 of those
  2,063 are supplied by a pimmcsp class that inherits the class run
  alone, MEASURED by `csp_scan.supplied`), unbound receivers and
  arguments. The CSP's classes are mixins composed into a few
  concrete ones (`pseudo_csp_pes` = `pseudo_csp_address_table` +
  `pseudo_csp_command` + `pseudo_csp_halt_interrupt` + `csp_pes`, the
  last itself carrying the micro loader and accessors), so most methods
  only run inside the object graph the main program builds.
- Machine: 141 rows stop at `area_address/3`'s `shift_left 10 by 28`
  (10 << 28 = a0000000 does not fit the 31-bit integers kl0 has
  witnessed; `ref/pu/u3_goals.py area_address` takes it as a0000000);
  blt 81 x15, blt 72 x7, blt 78 x1.
- Opcodes kl0 has no row for, reached: pmi 00 x19 (`csp_goal_converter`
  @180), pmi 31 x5 (`csp_command_processor command/7` @bd, the console's
  dispatcher, and `csp_command_table` @2a5; between rows 30
  `get_vector_0` and 32 `get_vector_2`, so probably `get_vector_1`,
  INFERENCE, not witnessed), blt 7d x2 (after a message string, before
  fail: `mpsi_csp_main_program` @194), blt 63 x2 (`state_pe` @114).
  blt e7 x9 (`csp_pes get_pe/3` @34c, the first cell: a test-and-branch
  like the named e0/e1, INFERENCE; `get_pe/3` is on ipl's path).
  The static scan finds 89 such cells besides the machine set
  (`Scan.test_unnamed`), each read: pmi 31 x32 (`get_vector_1`, above),
  pmi f4 x15 (the inspectors' command loops), blt 53 x9 (bitwise
  complement before `and` in `csp_cstrace_mode_control`), pmi 6d x8, blt
  f3 x6, blt 7f/bf x2 each (after the "out of bounds" message in
  `read_receive_buffer/2`, an error report), and single cells; none of
  them reads or writes a PE (INFERENCE from the cells around each).
- SIMPOS not stood in, reached (top): `stop_watch:create/2` 28,
  `monogyny_hash_index:create/3` 26, `sound_generator:get/2` 11,
  `logical_packet:create/3` 11, `stream_set:create/2` 10,
  `library:make_class_object/2` 6, `list_stack`, `date:now/2`,
  `area:get_common_heap_area/3`, `str_machine_id:me_psi/1`,
  `memory:release_common_heap_environment/2`. Stand-in methods missing:
  `list:put_contents/2` 124, `standard_io_buffer:get_unparsing_operator/2`
  114, `time:plus/3` 21, `process:get_process/3` 8. All are in
  `required/ptf_class_refs.tsv` with pimmcsp among their packages.

## 5. What blocks impl, ipl and start, ranked

From the static call closure of each command and each first stop of the
census's directed rows (`Census.test_boot_path_first_stops`); an
over-approximation, since no boot command has been run end to end:

1. **The CSP's object graph.** Every boot command first sends
   `get_pes/2`, `get_mpc/2`, `get_io/2` to the composed main program
   (`pseudo_mpsi_csp_main_program`), whose initiators stop at SIMPOS:
   `go/1` and `initiate_streams/1` at `stream_set:create/2`,
   `initiate_csp_main/1` at `sound_generator:get/2`,
   `initiate_command_input/1` at `date:now/2`, the manager's `goal/1` at
   `library:make_class_object/2`, `pseudo_multi_psi create/8` at
   `area:get_common_heap_area/3`, `pseudo_csp_pes create/5` at
   `list:put_contents/2`. These are stand-in work (SIMPOS classes), not
   machine work.
2. **pmi 31 in the console dispatcher** (`command/7`, 24 cells): it is
   the first cell after `get r0, clear` (@254) and the other clauses of
   commands that take an argument (A4 a one-element vector, so
   `get_vector_1`, INFERENCE), not of `boot`, `impl`, `initialize` or
   `ipl` (@245-280 have none). It blocks typed `clear ...`, `go ...` and
   the like, not the `boot.init` route, which `boot/1` @115 runs by local
   calls through `boot/3` @157. Kappa2's held code uses pmi 31 199 times
   with source held: a witness is likely there.
3. **impl and ipl, the loaders:** `stop_watch:create/2` (the load timer,
   `init/1` @ba) first; for ipl, `csp_pes get_pe/3`'s blt e7 (@34c)
   before it; then the UNIX file read (`binary_file`,
   `str_machine_id`, `unix_file`, the census mounts no file system);
   `memory_manager:submit/3` (`set_pe_code_area_top`); `area_address/3`
   (the 10 << 28 width); then the machine: blt 83 for every word, and
   `put/3` of `ihp`/`stadr`/`bmadr` through `pseudo_mpc write/7`.
4. **start:** `list:put_contents/2` (`prepare_list/2` @3e1 in
   `pseudo_mpc start_pe/2`); the `control_stream` to a running
   `pseudo_multi_psi`; `pseudo_pe_process` creation
   (`context:create_for_pseudo_pe_process/7`, `boot_process`), the PCB
   (blt 90/94), the start code (physical word 5 + 70 + 100*N, blt
   72/73), `suspend`/`resume` under `pmp_scheduler`.
5. **register_halt and the inspectors (step 6):** blt 78 (WCS 6800..7fff)
   and blt 72 through word 4a02 (the microinstruction table).

## 6. Stand-in added in this step, and its injection

- `standin/time.esp` `set_value/5` (INTERPOLATED, labelled in the file):
  count := ((H*60+M)*60+S)*1000+Ms, from gog-kl1 `LOGOUT.ESP`:163
  `:get_value(Time,Ji,Fun,Byou,Milli)` (hours, minutes, seconds,
  milliseconds), `PLAYSLOT.ESP`:84 `:set_value(Time,0,0,S,M)` and
  `DISP_KIFU.ESP`:32 `:set_value(Time,0,0,0,100)` ("for read wait
  loop"). It was the first stop of 1,840 census rows: `csp_communicate`
  slot `time/1` @1e-2b initialises a time so, and `csp_pes` and its
  users inherit it. Moved rows: success +254, failure +74, standin
  -1,806; the rows that now stop later stop mostly at slot constants
  (artefact +1,428). The FEP census pin (`test_espc.py
  test_fep_census`) does not move: pimfep's one sender,
  `pimos_scsi_front_end $or$1/3` @971 (a one-second wait in the exit
  path), is not reached by it.
- Injections, OBSERVED (`python3 tools/inject_run.py
  tools/injections/csp_census.json`): 4 of 4 caught, each failing exactly
  its expected set (listed in `test_csp.py`'s header): the stand-in's
  scale and its removal, the machine category, a MACHINE row dropped.
- With the stand-in in, `tools/quick_checks.sh` failed only on
  `test_csp.py`'s then-unupdated pins (27 of 28 checks passed, the MENDELS,
  FEP-bridge and boot-route tests among them).

## 7. The interface model for steps 3-5 (proposed, OURS)

The CSP needs, under kl0.py, a model of one PSI-III with N pseudo-PE
contexts, answering exactly the calls of §2 and nothing else:

- **Per-PE memory** for blt 82/83 (context number, address -> tag, value),
  backed by `ref/pu`'s memory for the PE it runs and by pimm.py's heap
  image where ref/pu is not used. Addresses arrive as `area_address/3`
  values (A << 28 | N), so the model needs the 32-bit unsigned width kl0
  does not yet witness (the 141 rows).
- **Physical memory** for blt 72/73: word 5 (the per-context table: start
  code at +70+100N; PCB-like words read by `read_pcb/4`), word 4a02 (the
  pointer to the microinstruction table), the FEP buffer of
  `pseudo_memory`. Each read the CSP makes of a
  word it did not write is a question for the held firmware (`syspsi`,
  `sysinit`) and is to be refused loudly until read from it.
- **The second space** for blt 78/79: 48 `gevc`, 49 `mcr`, 4a/4b
  `set_mcr`/`reset_mcr`, and WCS 6800..7fff at 30000+A / 40000+A,
  mapped onto `ref/pu`'s special registers (wcs0-2, mcr, the halt word
  7ff8 that `cmp_console` already compares with `register_halt`).
- **The PCB** (blt 90/94) and EPCB (blt 93) per context, as kl0 records
  the PCB today; the area values c1/c3/c4 and blt 91 answered from the
  memory-manager stand-in's own allocation.
- **The PE-to-CSP path**: a trap from the PE model (yield, halt
  instruction, firmware error) delivered as `trap_process` `cause/5` to
  `yield_trap_handler`, and `halt` to the interrupt processor, so that
  `register_halt` reads 7ff8 as `cmp_console` does today.
- **SIMPOS process and memory services** as stand-ins: `memory_manager
  submit/3` (`set_pe_code_area_top`, `set_pe_system_area_top`,
  `allocate_kl1_network_area`), `context:create_for_pseudo_pe_process/7`,
  `area:get_common_heap_area/3`, and process `suspend`/`resume` driving
  the PE model's run and stop. These are where "start" becomes "the U3e
  run proceeds".
- **Files**: the UNIX reads of `pimm.MEkbn`, `pimm_ipl.kbn`, `.sym`, served
  from the held archive.

Revised oracles (replacing the roadmap's wording, which assumed the real
machine's path): step 3 (impl) compares the words `load_kl0/2` writes
through blt 83 with `pimm.MEkbn`'s file words placed at the code area,
and image 2 at word 0xba00 of it with `asm/mekbn.py`, word for word;
step 4 (ipl) compares `load_kl1/2`'s blt 83 writes and its `ihp`, `stadr`,
`bmadr` register puts with `u3e_ipl.py`'s placement; step 5 starts the
context through `start_pe` and the start code at `20c`.
