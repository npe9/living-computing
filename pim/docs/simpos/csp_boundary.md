# The held console processor and the machine: P5b steps 1-3 (2026-12-02)

Milestone P5b ("the held console processor boots the machine",
`../pimos_roadmap.md` §9) replaces the OURS boot (`ref/pu/u3e_ipl.py`'s
loader, pimm.py's loader) with ICOT's `pimmcsp.ptf` run on `psi/kl0.py`.
This page is steps 1 and 2: the census of the held CSP on our
interpreter, and the place where it touches the machine, read from the
held code. Step 3 (§8) builds the model's first slice and runs `impl`.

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
| blt 81 | 20 | ^R | level/1 since KNOV (2026-12-09, `kl0_opcodes.tsv`, INFERENCE: the held microcode's mnemonic 181 LEVEL; `what_do_you_want/2` keeps the value in the slot `inspector_top_level`), not a machine access; first read here as reading the console: `csp_read_console_utility read_console/2` @23, `getc/2` @37, `getc/3` @50; `csp_inspector what_do_you_want/2` x11. cil names `read_console/1` (:217/430; binding INFERENCE) |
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
  blt 81 x15 (level/1 since KNOV, 2026-12-09: those rows now go on to
  a slot constant), blt 72 x7, blt 78 x1.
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

*Superseded for impl by §8 (step 3). `stop_watch`, the UNIX file read and
the `10 << 28` width are resolved there.*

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

*Its first slice is built in §8 (`psi/csp_machine.py`), with the 32-bit
width it needed.*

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

## 8. Step 3: impl runs (2026-12-02)

`python3 -I psi/csp_impl.py` runs the held boot command
`csp_boot_command impl/1` on kl0.py against the first slice of the §7
model (`psi/csp_machine.py`, OURS). It succeeds in 14,714,295 kl0 steps
(about 17 s), and the oracle is **EQUAL**:

- 100,866 blt 83 writes, all to context 1 (PE 0's), no address written
  twice;
- the 100,864 words of `pimm.MEkbn` at PE words 0x4200.. equal
  `asm/psdpim.py`'s reading of the file in tag and value;
- image 2 (0x6800 microinstructions at file word 0xba00), rebuilt from
  that memory, equals `asm/mekbn.py` `Firmware().img2`;
- two words fall outside the code area. `load_kl0/2` @183-1de sends
  `load_memory(6, H)` with a 10-byte header string: word 6 is the start
  address (0) and word 7 is the size (0x18a00). The test reads both from
  the file's own header and pins them. Reading word 6 as the start
  address is INFERENCE: the file's start field is 0, so a constant would
  match too. What the firmware makes of words 6 and 7 is OURS reading.

The boot command reports `completed(on, impl)`. All of this is pinned by
`psi/test_csp_impl.py`. Its injections are in
`tools/injections/csp_impl.json`; the results are listed in the test's
header.

**Where impl is entered.** `boot/1`, which runs boot.init's steps, was
sent once on the same build. It runs `clear` and then stops in `init`, at
the PIMM.PARAM reader (below). Its console shows `$boot`, `$clear` and
`$initialize`; it makes 8 writes and reports `completed(on, clear)`. So
impl is entered at `impl/1`, the highest point that runs. This is pinned
in `test_csp_impl.py` `test_boot_stops_in_init`.

**What runs as held code.**
- `impl/1`, from the boot command, and everything it sends:
  - `pseudo_csp_pes impl/3`, `one_of_pe/2`;
  - `csp_micro_loader load_kl0/2`: the UNIX open, the 1024-byte reads, the
    255-byte blocks, `get_5byte_data/6`;
  - `area_address/3`, `pseudo_mpc load_mm/6`, `parse_word/4`,
    `pseudo_memory write_pe_word/5`;
  - the load timer, the bell, `completed/3`.
- From the main program's initiators:
  - `initiate_streams/1`;
  - `csp_standard_io`, `csp_command_file_processor` and `pseudo_mpc`,
    with their creators and setters;
  - `pseudo_csp_pes create/5`, which reads `sys:PIMM.CONFIG` with the
    login's logical names.

**OURS wiring**, named step by step in `csp_impl.build`:
- **The main program.** It is made by `new/2`; its creator is SIMPOS
  process creation, which is not run.
- **The command input.** It is a recorder of the console text.
- **`csp_remote_csp_manager`.** It is skipped, because its window's
  `putf/3` is not stood in.
- **`csp_pe_state`.** It is a recorder of `completed/3`. The held
  `create/3` fails here before it reaches its window (`create_window/1`
  @158-193: fonts, `essential_window`). The failure comes at the end of
  `state_pes create_pes_y/6`'s clauses (@133-171), after
  `set_pe/3` → `hash_index add_at/3`. The cause was not traced; step 4
  may meet it too.
- **The boot menu, parser and split window.** They are skipped.
- **The slot `impl_file1`.** It is set to boot.init's path through the held
  `commands/2` clause `{impl_file1, File}` @473-477. No held reader of
  `boot.init` into these slots was found.
- **The class slot `pe_number_table` of `pseudo_pe_process`.** It is written
  here: a 0x41-element heap vector, PE n mapped to the model's context n+1.
  - Held, `pseudo_pe_process initiate/4` @32-66 makes the table and
    `generate_pe_processes/4` @2bc-2e2 fills it, one SIMPOS process per PE.
    Each process gets its context from `context create_for_pseudo_pe_process/7`
    and `create_core/4`; then come `pseudo_memory set_pe_system_area_top/3`
    (`memory_manager submit/3`, blt c3) and `activate/1` @18e (`add_program`,
    `suspend/2` to `pmp_scheduler`).
  - That code runs from `init/1` @1e1, `initiate_pseudo_multi_psi/1` and then
    `pseudo_multi_psi create/8`, which needs the network handler
    (`pimscsi##pseudo_scsi_handler`) and the KL1 network area.
  - This is the first held code toward ipl and start that is not yet run
    (below).

**The interface model's shape** (`csp_machine.PseudoPSI`, backend-agnostic):
- `read_pe_word`/`write_pe_word(ctx, addr, tag, value)` (blt 82/83). The
  backend is any object with `read`/`write`; `DictBackend` is the plain
  one. An unwritten read refuses loudly.
- `read_physical`/`write_physical` (blt 72/73). A read of a word neither
  written nor in `firmware` refuses loudly.
- `new_context(pe)`.
- The UNIX files, served read-only from the held archive (`FILES`: only
  boot.init's `pimm.MEkbn` path). psdpim/INSTALL puts the file in
  `>sys>csp>PMPSI.DIR` instead; the two held files disagree.
- Python models of `str_machine_id me_psi/1`, `unix_file open/4 read/3
  close/1`, `binary_file open/5` (the UNIX-path case fails), and
  `standard_io_buffer putf/putb/putc/getb`.

`attach(m)` sets `Machine.csp` and a per-machine model table. Unattached,
kl0's machine built-ins refuse as before, so the census does not see the
model. `memory_manager submit/3` was not needed: `get_code_area/2` is a
no-op outside area 14.

**kl0.py changes** (each a row or a note in `kl0_opcodes.tsv`):

| Change | What | Evidence |
|---|---|---|
| 32-bit integers (`_word32`) | `and`/`or` take negatives as two's-complement words; `shift_left` gives a negative when bit 31 is reached; `shift_right` on a negative is logical | INFERENCE from `parse_word/4`'s `b3 << 24` (10,528 of the file's words have bit 31 set) and `area_address/3`'s `10 << 28`, whose decode clause needs `>> 28 <= 15`. The loaded words check it. |
| `substring/4` (blt 32) | Now shares the string's storage (`SubStr`); it used to copy | INFERENCE: the loader fills its 65,535-byte load buffer only by `copy_string_elements` into successive substrings of it (`get_5byte_data/6`, `get_one_pack/5`, `get_code_from_buffer/4`). With a copy, every word after the first 51 loaded as 0. |
| blt 72/73/82/83 handlers | Dispatched to the model; they refuse when none is attached | Held mnemonics WORD, stWORD, GAWRD, stGAWRD |
| blt 18 new_atom | New handler | Held mnemonic nwATOM (`csp_parameters flatten1/9` @68b) |
| blt e7 if_bound | New handler | Held mnemonic jmpUBND, beside e6 jmpUUNB (`csp_pes` @34c) |
| table cd02 | New handler | The cdNN rule (`csp_boot_command commands/2` @338) |
| esp_reader | The default reader takes symbol-character atoms (`@`, `*` of PIMM.CONFIG's PE map) | INFERENCE |

The substring change made one held FEP behaviour visible.
`as_pimos_login_requester` puts a substring of its receive buffer and
reuses the buffer, so the window stand-in now keeps a copy of what is put
(`standard_io_window.esp` `drawn_copy/2`, OURS): a display draws at once.

**Stand-ins added** (each INTERPOLATED and labelled in its file):
- `stop_watch` create/2;
- `unix_file` (the class; its methods are models);
- `sound_generator` get/2, play/2;
- `list_stack` create/2;
- `frozen_term` freeze/3, melt/2;
- `monogyny_hash_index` (nature `hash_index`, plus put_at/3);
- `stream_set` create/2, add/2, try_to_get/2. try_to_get/2 fails on empty
  streams, and refuses when a stream is not empty, because the form of the
  result is not witnessed;
- `list` put_contents/2;
- `time` minus/3, get_value/5.

**clear and init.**
- `clear/2` succeeds and does nothing: `pseudo_csp_pes clear/2` is empty,
  as §3 says.
- `initialize/1`:
  - prints `$initialize`, `Setting System Parameters` and `Reading Parameter
    File : sys:PIMM.PARAM`;
  - writes 8 words to context 1, among them area-10 addresses such as
    0xa0000048 (the 32-bit width at work);
  - then stops in the reader of PIMM.PARAM at its radix integers
    (`16'15C00`, the `(10 : 16'0200)` notation). The default esp_reader
    has no radix integers. This is pinned in `test_csp_impl.py`.

**Next blockers toward ipl (step 4), ranked:**
1. The PIMM.PARAM reader: radix integers `16'...`. This is init's
   `syspara_init/1`, which boot.init runs before impl.
2. The pseudo PE processes: `initiate_pseudo_multi_psi/1` and
   `pseudo_multi_psi create/8`, with the stand-ins named above (SIMPOS
   `context`, `process create_core/4`, `memory_manager submit/3`,
   `area get_common_heap_area/3`, `pmp_scheduler`) and the network
   handler. They replace the OURS `pe_number_table`.
3. `load_kl1/2` (ipl) on the same path. It needs the `put/3` of
   `ihp`/`stadr`/`bmadr` through `pseudo_mpc write/7` and the files
   `pimm_ipl.kbn`/`.sym` in `csp_machine.FILES`.

The census moved with this step. The new totals are in `test_csp.py` and
`test_espc.py`, explained row by row there.

## 9. Step 4: ipl runs (2026-12-02)

`python3 -I psi/csp_ipl.py` runs the held boot command
`csp_boot_command ipl/1` on the same build as impl (§8). The slots
`ipl_file` and `sym_file` are set to boot.init's `pimos:pimm_ipl.kbn` and
`pimos:pimm_ipl.sym` through the held `commands/2` clauses @48d-49c (OURS
wiring, as for `impl_file1`). ipl succeeds in 1,843,397 kl0 steps (about
3 s). The same 18,303 writes come out when impl/1 runs first on the same
machine.

**What runs as held code.** `ipl/1` @95-c7 and everything it sends:
- `pes:parameter(boot, N)`, `get_pe/3`;
- the PE's `load_kl1/2` @5f: `open_file/5`, then `$or$4/4`'s SIMPOS
  branch @59d-5c7 (`binary_file` `open/5`, `size/2`, `new_buffer/3`,
  `read/1`, `get_data/2`, `close/1`);
- `load_kl1/5` @1df: the header's load address, size, start and module
  address; `pseudo_mpc get_code_area/3` -> `pseudo_memory
  set_code_area_top/3` @141-172; `put(ihp, ..)` @210; `put(stadr, ..)`
  @222; `load_5byte_mem/6` (one blt 83 per word); `$or$5/5`'s
  `put(bmadr, ..)` @609;
- `pes:parameter(symbol, _, File)`, `io:bang/1`, `completed(on, ipl)`.

The console shows `Loading File : pimos:pimm_ipl.kbn from  E0000000
(477C words)` and `KL1 Program was loaded`.

**The oracle** (`csp_ipl.oracle`). It compares both ways, and the last
write to each address counts.

| Cells | CSP (blt 83) | u3e_ipl.py's loader | File header (asm/kbn.py) |
|---|---|---|---|
| image e0000000-e000477b | 18,300 words | the same 18,300: **EQUAL** | - |
| bmadr a0000049 | {27 MOD, e0001e25} | not placed | module e0001e25 |
| ihp a000004a | {06 REF, e000477c} | {00 INT, e000c7cc} | load + size e000477c |
| stadr a000004b | {26 COD, e0001e81} | not placed | start e0001e81 |
| e000477c-e00081f9 | - | 903 cells (pimm.py's stubs, the bench goal) | - |

- **The first differing word is ihp.** u3e's value is OURS: `u3_goals.boot`
  writes pimm.py's own heap pointer after its traced run (u3_goals.py,
  "start's heap-top routine"). The CSP's authority is the end of the
  image, tagged REF.
- **stadr and bmadr** are "NOT loaded" by u3_goals (its '(10 : N)' note).
  The CSP puts them, with the values the header gives.
- **The tags** 06, 26 and 27 are the loader's own constants (@20e, @220,
  @607: `(Tag : Value)` terms for `put/3`).
- **The cells** sit at (10 : 73), (10 : 74) and (10 : 75), as
  `csp_system_address_table` names them (u3_goals.py's PARAM note).

Correcting u3e's harness belongs to ref/pu and is left to it: ihp, stadr,
bmadr, and the stubs it places where the CSP's heap starts. Step 5 meets
this.

**The .sym is not read by ipl.** `ipl/1` @b7-be hands `sym_file` to
`pes:parameter(symbol, _, File)`, which keeps it in `csp_parameters`'
slot `symbol` (pinned). Only the .kbn is opened.

**Added for step 4** (each labelled in its file):
- **`csp_machine.SIMPOS_FILES` and `place()`.** They put `pimm_ipl.kbn` and
  `.sym` (pimosobj.tar.Z `object/`) in `>sys>csp>PIMOS.DIR`. The placement
  is INFERENCE: login.com defines `pimos` as that directory and boot.init
  names the files there, but no held INSTALL line copies them.
- **`binary_file`.** `open/5` now also takes a SIMPOS path, resolved through
  the world by kl0's `fs_lookup`. `size/2`, `new_buffer/3`, `read/1` and
  `get_data/2` are new. All are INTERPOLATED; the selectors and argument
  orders are HELD (@5a3-5c7).
- **`memory_manager submit/3`.** INTERPOLATED. Only `set_pe_code_area_top
  {N, A}` is modelled: it sets the top of areas 12 and 14 of context N to
  A, which `set_code_area_top/3` reads back with blt c1 and checks.
- **`PseudoPSI.area_register` and `AREA_LIMIT`.** The limit is 0x4000 pages
  (OURS: 16 M words, M92 p. 426).

**kl0.py and shared changes** (merge hazards):

| Change | What | Evidence |
|---|---|---|
| blt c1 `area_top_pointer`, c4 `area_size_limit` | New rows and handlers, answered only by the model | Held mnemonics ARTOPPT, ARSZLMT (asm/pu_sysinit.py, whose pin moved from 169/135 to 171/137); cil `cil_kl0.esp`:93-94 |
| `esp_reader` radix integers | `R'Digits` is one integer token | PRINTED: ESP manual, ESPtex program-e.tex:250-251 (`16'FF10`) |
| `esp_reader` infix `:` | xfx 100, read only where a `:` follows an operand. That was a syntax error before, so nothing read before changes | PRINTED: program-e.tex:7848 |

**init and boot/1.**
- With the reader changes, init reads PIMM.PARAM and goes on to
  `pseudo_csp_pes set_kl1_heap_limit/2` @d5.
- It stops there at blt 91 @dd: SYSREG (the held mnemonic; cil
  `system_register/2`), register 4 of the CSP's own PSI-III. No held
  source gives its value.
- The heap limit it feeds is written through `pseudo_memory
  write_kl1_heap_limit/3` -> `pseudo_pe_process get_pe_process/4`. Those
  are the pseudo PE processes, which are not run.
- init writes 9 words. boot/1 runs clear and stops at the same place.
  Both are pinned in `test_csp_impl.py`.

Tests: `psi/test_csp_ipl.py` (in run_tests.sh). Injections:
`tools/injections/csp_ipl.json`; the results are in the test's header.

**Next blockers toward start (step 5), ranked:**
1. blt 91 SYSREG 4 needs a model value, labelled. Then
   `size_of_area5/2` and `write_kl1_heap_limit/3`, which need the pseudo
   PE processes.
2. The pseudo PE processes: `initiate_pseudo_multi_psi/1` ->
   `pseudo_multi_psi create/8`. They need SIMPOS `context`, `process
   create_core/4`, `memory_manager submit/3` for the system area (with
   blt c3 ARSIZE), `pmp_scheduler` and the SCSI handler. Running them
   retires the OURS `pe_number_table`, and init's remaining PARAM `put/3`s
   follow.
3. `csp_pe_state create/3` (state_pes create_pes_y/6, not traced).
4. `start(pimos, "20c")`. `pseudo_pe_process start_code/2` reads
   physical word 5 (blt 72), which no held firmware image in the model
   gives yet. ref/pu must also take the CSP-built state (ihp at the
   image's end, stadr, bmadr) in place of its harness values.

## 10. Step 5 begins: init past blt 91, the pseudo PE processes up to physical word 5 (2026-12-02)

**Item 1: blt 91, system register 4.** `pseudo_csp_pes set_kl1_heap_limit/2`
@d5-ef reads register 4 (`a7 00 00 04`, `91 00 00 00`), subtracts 120 and
`size_of_area5/2` (pages, 87 here), and `$or$0/3` @10a-11d keeps
PIMM.PARAM's `kl1_heap_limit` unless it exceeds half of that (1 if the
remainder is not positive).
- Meaning HELD-SOURCE: register 4 is the machine's memory and register 5
  its free memory, both in pages. IFS `exper-apps/pimos/examds.tar.Z`
  `examds/editor2/gc_checker.esp`:21-26 (`system_register(4,Sys4),
  system_register(5,Sys5), ... P is S5/S4*100.0, % free memory per system
  memory`); `kbms-clp/simpos/kappa2.tar.Z` `kappa2/user_if/pb/pcn.esp`:70-74
  prints the register-5 difference as `\qpages`. Mnemonic SYSREG in the
  held microcode's table (`asm/pu_sysinit.py`); cil names
  `system_register/2`.
- Value INFERENCE: 0x10000 pages, 64 Mw in 1024-word pages (the page
  size HELD-SOURCE: `csp_sys_init page_size/2` @120-121 divides a word
  count by 0x400, and `size_of_area5/2` goes through it), the PSI-III's
  largest memory (Nakashima's thesis p.123, `../psi_microword.md` §3b). No
  held word gives the CSP's own memory. `csp_machine.SYSTEM_REGISTERS`;
  kl0 row blt 91 `system_register` (INFERENCE).
- OBSERVED: init hands `write_kl1_heap_limit/3` PE 0's limit 0x800 (the
  PARAM's) and stops there @1f1-1f6 on `pseudo_multi_psi`'s unset class
  slots (`self_instance`, then `total_pe_count` of it). boot/1 stops at the
  same place (pseudo_memory @1f6; 19,286 and 19,832 kl0 steps). So
  `set_kl1_heap_limit/2` does not complete yet: that stop is a wiring
  stop, since `build()` does not run create/8, and create/8 is gated by
  word 5 (item 4). Pinned: `test_csp_impl.py` (`STOP_INIT`, `STOP_AT`,
  `test_kl1_heap_limit`); injections `csp_impl.json` 7/7.

**Item 2: `pseudo_multi_psi create/8`** (main `init/1` @1e1's
`initiate_pseudo_multi_psi/1` @140-166), run by `psi/csp_pmp.py` and pinned
by `psi/test_csp_pmp.py`. It runs as held code up to `pseudo_pe_process
set_start_code/2` @2af (blt 72 of physical word 5), from `activate/1` @199
for PE 0, in 4,687 kl0 steps. Added on the way, each labelled in its file:
- `area` (a new stand-in with the slots `process_no` and `in_use` only)
  and the model `area get_common_heap_area/3` (INTERPOLATED; `process_no`
  is the CSP's context 0, OURS);
- the `memory_manager submit/3` requests `allocate_kl1_network_area {P,
  3, Area, S}` and `set_pe_system_area_top {N, S}` (INTERPOLATED: each sets
  the area size that the caller reads back at once with blt c3);
- blt c3 `area_size` (kl0 row, INFERENCE; ARSIZE in the mnemonic table;
  cil `area_size/3`);
- `process is_terminal_process/1` fails (the model; `$or$0/1` @313-319 is
  `\+ is_terminal_process`; INFERENCE that the CSP's process is not one);
- `context create_for_pseudo_pe_process/7` and `process create_core/4`
  (stand-in methods, INTERPOLATED). Their orders are read from `$or$1/3`
  @31e-336: `(#context, Ctx, N, query, default, query, middle)`, then
  `create_core(#pseudo_pe_process, Process, Ctx, 7)`;
- OURS wiring in `csp_pmp.run()`: `:create(#boot_process, Boot)`. The boot
  process then holds context 0 and `#process!instance_array` exists, so
  PE 0's context is 1, the PseudoPSI's numbering.

OBSERVED:
- the network area is 13 pages, in area 3 of context 0;
- PE 0's system area is 87 pages, in area 10 of context 1;
- `total_pe_count` is 1 (PIMM.CONFIG's map names PE 0 only);
- `pe_number_table` is now the held vector (0x41 elements, `initiate/4`
  @4d-50), all 0. Its entry is written after `activate/1` (blt 28 @2de),
  past the stop.

**So the OURS `pe_number_table` is not retired**: `csp_impl.build()` still
writes it for impl and ipl.

The census `--csp` (no model attached) moves from 9,922 to 9,923 rows; the
new row is `create_core/4`, inherited by `pseudo_pe_process` and refused
when run alone. Two `get_common_heap_area/3` rows move from the simpos
category to the standin one (simpos 35 -> 33, standin 192 -> 194,
artefact 5,214 -> 5,215; `test_csp.py`). `esp_census.py --check` is
unchanged (41 rows).

**Item 3: `csp_pe_state create/3` fails on a font.**
- Its `create_window/1` @158-16b opens `font:tiny_7.font` and
  `font:csppestate.font` (both held, psdpim `FONT.DIR`) and
  `font:kanji_16.font`. That font is in none of the 326 tar archives under
  `docs/nonlocal/` (their listings searched for `kanji`).
- The font stand-in fails `create/3` for a missing file (INFERENCE,
  `standin/font.esp`). The failure backtracks through `state_pes
  create_pes_y/6`. Both 8 x 4 grids from `get_pes_configurations/6` are
  equal; the `[]` case @171 is the last failure seen, not the cause.
- With a throwaway `kanji_16.font` (test_11's bytes, in the test only),
  create/3 goes on and stops at `half_size/1` @325-32f, `simpos##library
  get_predicates/4` (a SIMPOS-version probe for `character to_hankaku`).
- `kanji_16.font` is a SIMPOS system font: held source names
  `>sys>font>kanji_16.font` (cal-esp `deb2.12/init.esp`:314-318, cited in
  kl0.py `pathname_remote_or_local`). MENDELS substitutes test_11's file
  for it (OURS, `mendels.py` `SUBSTITUTE_FONTS`).
- The CSP's model is not changed: the substitution would only move
  create/3 to the next refusal (`library get_predicates/4`), so the OURS
  PE_STATE recorder stays either way. Whether to adopt MENDELS's
  substitution for the CSP is an open decision.

**Item 4: physical word 5.** HELD-SOURCE cells give its role, not its
value. It is the base of a table of 0x100-word blocks, one per hardware
context:
- `pseudo_mpc read_pcb/4` @843-852 and `write_pcb/4` @8b4- address word 5
  + (N << 8) + I (blt 54 shift_left): the PCB, as blt 90/94 (I < 32 is
  `pseudo_pe_process pcb_entry/4`'s check);
- `pseudo_pe_process do_set_epcb/4` @2e7-2ef: + 0x40 + 0x100 N + I (the
  EPCB);
- `do_get_acb/4` @2f5-2fd and `do_set_acb/4` @305-: + 0xd8 (the ACB);
- `start_code/2` @2a0-2a8 and `set_start_code/2` @2ae-2b6: + 0x70, the
  start code. `activate/1` writes 0x200 there; boot.init's start gives
  "20c".

This matches TM-444 p35 (OCR): the PSI-II firmware keeps SIMPOS's PCBs in
its "System Area".
- Searched, no value found: the other blt 72/73 sites with a constant
  address (only 4a02 and the FEP buffer word a1), and
  `printed/NAMED_NOT_DEFINED.md` (the System Area layout is ABSENT).
- Not searched: the sysinit initialisation microprogram (0x5000-0x523f)
  and syspsi for a literal 5.

**Infeasible from held sources now.** One way to model it is an OURS base,
with kl0's PCB (blt 90/94) aliased onto the block. That choice is the open
decision; it gates `activate/1` and so the rest of `create/8`.

**Next blockers, ranked:** (all three moved on 2026-12-03, §11)
1. Word 5 (an owner decision: an OURS base, or a source). After it:
   `activate/1`'s `add_program/2`, `create_name/1`, `set_status/2` and
   `suspend/2` to `pmp_scheduler`; then create/8's `start_pe/2`,
   `get_fep_pe_instance/2` and `yield_trap_handler initiate/2`.
2. init's `write_kl1_heap_limit/3`, once create/8 completes.
3. For csp_pe_state: the window's `library get_predicates/4`, and a
   kanji_16 font.

## 11. Step 5 continued: word 5, create/8 whole, init whole, boot/1 to `$version` (2026-12-03)

Owner decisions (2026-12-03): (1) physical word 5: search the held
sysinit and syspsi first; if nothing gives it, an OURS base consistent
with kl0's PCB, the search recorded; (2) `kanji_16.font`: MENDELS's OURS
substitute, imported.

**Word 5, the search** (`psi/csp_pmp.py --word5`, `word5_search()`,
pinned by `test_csp_pmp.py` TestWord5):
- syspsi has 40 words that load MAR1/MAR2 := 5 (SC1F 5, the EM1
  immediate on S1, WRBF clear). By static flow (`asm/mekbn.flow`) they are
  reached from the KL0 entries PCB (blt 90, sysidat 190 -> 4410: 4417 loads
  5, 4418 reads), EPCB (blt 93 -> 445f: 4462-4463), chgPROC/chgPpop (4597),
  EXHTB/stEXHTB, TRAP (45dd), the area registers ARTOPPT/stARSZ,
  PHYADR/GAWRD (280e) and the collector colGRBG/colSKGB. So the firmware
  itself keeps the per-context blocks at [word 5]: the role, already
  HELD-SOURCE in the CSP's cells (§10 item 4), is confirmed in the
  firmware, and blt 90/94's PCB is the block's first 32 words.
- No writer: the one word that writes through a MAR loaded with 5 in the
  same word, 48ff (on stARSZ's path), writes the MAR of the word before by
  `ref/pu/pu.py`'s CCF rule (old[MAR]). sysinit's initialisation
  microprogram (5000-523f; 7000-705d has no memory operation) has 78
  memory operations; two take an immediate address from the word before
  (2b written at 503e, 8 read at 515d), none 5; the rest take register or
  ALU addresses, which only running sysinit would resolve (not modelled).
  The data at 5240-527f is masks, not a low-memory image.
- Listings and rassy: no source listing of syspsi or sysinit is held
  (HELD-BINARY-ONLY, `environment_audit.md` row 13); the sysinit mnemonic
  table (5b80-5f80) and message text name no address. The held reverse
  assembler rassy (pimmutil) was used through the field rules it gives
  (`pu.CCF_RASSY`, its sc1f/sd1f names), which is how the 40 readers and
  the one candidate writer above were classified; rassy names no physical
  address either.
- **Value OURS: 0x8000** (`csp_machine.CONTEXT_BLOCKS`), clear of the
  other physical words the CSP names (a1, 4a02); 64 blocks of 0x100 words.
  The PCB words (block word < 32) are kl0's `Machine.pcb`, one store
  (blt 72/73 there go to it; a PCB word never written refuses as blt 90
  does). The block's other words read {INT, 0} until written (OURS: as if
  the firmware's crePROC cleared the block; `set_start_code/2` @2b5 keeps
  the tag it reads). Outside the blocks an unwritten word still refuses.

**create/8 completes** (`test_csp_pmp.py`, 5,369 kl0 steps, now inside
`csp_impl.build()`): `set_start_code/2` writes PE 0's start code 0x200 at
8170; `activate/1` goes on through `add_program/2`, `create_name/1`,
`set_status/2`, `set_pe_status/2`, `suspend(pmp_scheduler)`; the held
`pe_number_table` gets PE 0 -> context 1 (blt 28 @2de); then
`get_pe_process_pool/2`, `get_fep_pe_instance/2`, and `yield_trap_handler
initiate/2`, which creates and activates a trap process. Contexts: 0 the
boot process, 1 PE 0 (suspended), 2 the trap process (ready). Stand-ins
added (each labelled in its file): `process create_name/1`, `set_status/2`,
`get_process/3` (the inverse of the printed `instance_array`),
`trap_process` (nature process; `activate/4` = the printed activate/2,
7 and 5 kept), `as_trap_program` (nature as_program), `list_stack push/2
pop/2 clear/1` (from kappa2 pdim.esp/cem.esp use).

**The OURS `pe_number_table` is retired**: `build()` now runs the boot
context (OURS, `boot_context()`) and the held `initiate_pseudo_multi_psi/1`
(init/1 @1e1). impl and ipl read PE 0's context (1) from the held table;
their pins are unchanged (impl EQUAL, ipl EQUAL, 14,714,295 / 1,843,408
steps). `PseudoPSI.new_context` is removed (the context stand-in numbers).

**init runs whole** (`test_csp_impl.py`): past `write_kl1_heap_limit/3`
@1f6 to `completed(on, init)`, 90 blt 83 writes, 48,922 kl0 steps. Two
changes on the way: kl0 row `pmi 48 unify_integer_word` (KNOWN-PLAINTEXT,
kappa KP_MDMUCON.ESP:483-487), and the reader takes a radix value with bit
31 set as the 32-bit word (PIMM.PARAM's `ihp 16'E0000000`, INFERENCE,
`esp_reader.number`). Oracle against `ref/pu/u3_goals.PARAM_PLAIN` (the
OURS transcription of how the CSP loads PIMM.PARAM): the plain cells
a2..d3 EQUAL; two differences, recorded, not acted on in ref/pu:
- the console break table (mode_control_word .. mm_compare_control_2b) is
  written at (10 : 70..97), a0000070.., not at plain 70..97 as u3_goals
  places it (u3_goals notes that 4cf7-4d02 reads plain 70);
- a0 (pmp_pes) is written 1; u3_goals' OURS `PARAM_A0` is 0.
init also writes (10 : 0) peno 0, (10 : 1) atomc 200, (10 : 48), (10 :
49..4b) bmadr/ihp/stadr from the PARAM (ipl overwrites them), a0-a7 and
the network table 30000000-30000007.

**boot/1** (`test_csp_impl.py`): with boot.init's files in the slots (OURS
wiring, as the impl and ipl runs) it runs `$clear`, `$initialize`,
`$impl` (EQUAL load), `$comm pmpsi:kl1pat` (the patch step: the model
records no file opened and no write for it; how the held command file
processor passes over a missing file is not traced; `pimm_patch.com` is
not held, so the step counts as skipped), `$ipl`, then **stops at `$version`: blt 78 @5c9** in
`pseudo_mpc read_wcs/4` (the second space, WCS 6800..7fff), 16,610,093
kl0 steps. Without the files it stops in impl at the class default
`pmpsi:kl1kp.kbn`.

**csp_pe_state**: with the substitute font (`csp_impl.substitute_fonts`,
`mendels.SUBSTITUTE_FONTS` imported) create/3 goes on and stops at
`simpos##library get_predicates/4` (half_size/1 @325-32f); the OURS
PE_STATE recorder stays.

**Census** (`kl0.py census --csp`, `test_csp.py`, row by row against
b7d8e862): 9,955 -> 9,964 rows (277 classes). 9 new inherited rows
(yield_trap_handler's 6 as_program methods through `as_trap_program`;
pseudo_pe_process's `get_process/3`, `create_name/1`, `set_status/2`): 5
success, 2 failure, 2 refused; 2 rows change refused -> success
(`invocation_counter create/2`, `external_reference create/7`: list_stack
`pop/2`). Outcomes 3,166/1,158/5,605/26 -> 3,173/1,160/5,605/26. The
unnamed-cell scan 85 -> 84 (pmi 48). The ESP census docs
(`esp_census.md`, `apps_plan.md` E5) regenerated: cal_esp and kwic_esp
each one fewer class send to a provided class with no such method.

**Shared files changed** (each additive): `psi/kl0.py`
`op_unify_integer_word`; `psi/kl0_opcodes.tsv` row pmi 48 (183 rows) and
a note on the blt 72 row; `psi/esp_reader.py` `number()` 32-bit wrap;
`psi/standin/process.esp` `create_name/1`, `set_status/2`,
`get_process/3`; `psi/standin/list_stack.esp` `push/2`, `pop/2`,
`clear/1`; new `psi/standin/trap_process.esp`, `as_trap_program.esp`;
pins in `test_kl0.py` (183), `test_csp.py`, `test_espc.py` (stand-in
list), `asm/pu_sysinit.py` (mnemonics kl0 176, 141, 56, 70).
`psi/mendels.py` is imported, not edited.

**Injections** (`tools/inject_run.py`, OBSERVED sets in the test
headers): `csp_pmp.json` 16 (8 new: pcb_alias_off, word5_base_moved,
block_words_refuse, set_status_not_queued, get_process_order_swapped,
trap_activate_dormant, font_not_substituted, word5_same_word_mar),
`csp_impl.json` 11 (4 new: radix_word_not_wrapped,
unify_integer_word_plus_one, list_stack_pop_fifo, build_skips_create8),
`csp_ipl.json` 10 (radix_as_decimal re-aimed at the new `number()`).

**Next blockers, ranked:**
1. blt 78 (`$version`, then start): WCS 6800..7fff at 30000+A /
   40000+A. The held syspsi holds those words; which half is at 30000 and
   the tag are INFERENCE (read_wcs/4's first clause reads B+2A into its
   fourth argument and B+2A+1 into its third, so 30000+A would be the low
   half). Then `start(pimos, "20c")`.
2. The trap path: the trap process is ready, but its `wait/1` /
   `cause/5` are not stood in; it has not been dispatched yet.
3. csp_pe_state: `library get_predicates/4`.
4. The two parameter-cell differences above, for ref/pu (u3_goals).

## 12. start_pimos/2 run on its own (2026-12-06)

`psi/csp_after_start.py` (pinned by `psi/test_csp_after_start.py`; the
account is `ref/pu/readme/u3e.md` "what the CSP sends after idle") sends
the pseudo `start_pimos/2` straight to the main program's pes, after the
held ipl/1, without going through boot/1:
- `start(pimos, 20c)` (boot.init): no packet; system_start's pe_state
  run(0), then a stop at `pseudo_pe_process alive/1`. The PE processes of
  section 10 are not built in that machine; wiring them in is the next
  step toward the start step.
- `start(pimos, 200)`: the front end's throw_goal_and_read/6 puts the
  goal packet (72 bytes) and the read packet (15 bytes) first, then the
  console line, then the same stop.
- Their OURS wiring: a recorder for the output network handler, putf/3
  with \d / \x (INFERENCE), and the main program's fep slot set to a
  held pimos_front_end.

*Corrected 2026-12-06 (§13): the PE processes were built (create/8 runs
in `csp_impl.build()` since §11); the stop was a missing stand-in method,
`process alive/1`.*

## 13. To the CSP's wait, and the delivery (2026-12-06)

The account is `ref/pu/readme/u3e.md` "the goal packet into the PE".
- **`simpos##process alive/1`** (`psi/standin/process.esp`, INTERPOLATED;
  held use: `pseudo_pe_process` set_pcb_entry/4 @cd and its EPCB / ACB
  siblings): alive until release/1 marks the process on_release. The
  census gains its row (9,969, success); no row changes outcome.
- **The control stream.** `pseudo_mpc candidate_pe/2` @15f puts on the
  stream init/1 hands mpc @1e2-1ed (`get_packet_stream/2`,
  `set_control_stream/2`); `csp_after_start.control_stream()` runs those
  sends (OURS: after ipl, alone of init's later steps).
- **Stops now:** 200 at `csp_stream_interface @127` (`stream_set get/2`,
  the CSP's wait in `pe_halt_wait_and_go/2`); 20c at
  `pseudo_csp_pes_control @153` (`get_pe/3` to the pes slot, a
  `monogyny_hash_index`).
- **The delivery** (`run_deliver()`, pinned by `check_deliver`): the
  held `pseudo_scsi_handler send_to_PE/2` (pseudo_multi_psi's slot
  network_handler, made by create/8) -> `pseudo_memory write_packet/3`:
  blt 72 of physical a1 (pmp_ncab), PE 0's entry at 30000004, the
  packets written one byte a word (blt 73) at 30001808.., write pointer
  3000185f. OURS / INFERENCE: physical a1, a2 and area 3 are PE 0's
  words (init writes them with blt 83), and the packets are handed to
  send_to_PE/2 directly (pseudo_multi_psi's draining process is not
  run).
