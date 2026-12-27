# `psi/`: MENDELS history (2026-11-28): the load answer, the title, the FEP store, the Top Menu, create

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 5933-6662 -->
**The load answer step: phase/2 settled (2026-11-28).** The question
the system window step left: why the held phase/2 (mendelmain.esp:
382-389) has clauses for `loaded_library(normal)` and
`loaded_library(abnormal)` only, while PIMOS sends
`loaded_library(normal([mendel:: example1, ...]))`.

Answer, from the held sources:
- **PRINTED: the PIMOS manual says load:do/4 answers a bare `normal`.**
  PIMOS Manual V3.0, November 1991 (pimosman.tar.Z, Eman/e-cover1.tex),
  Eman/e-proginfo.tex:494-497: "The atom normal will be returned in the
  argument Status if the loading completes normally, and the atom
  abnormal will be returned otherwise". unload:do/5 beside it (:504-507)
  is documented as `normal(FullPathName)`, so the difference is the
  manual's, not a shorthand.
- **HELD: MENDELS names PIMOS 3.0.** install.e:22-24 ("OS Version: SIMPOS
  7.1, PIMOS 3.0"), dated 1992-07-17.
- **HELD: MENDELS's KL1 half reduces `normal(X)` to `normal` everywhere
  but here.** main.kl1:116-120 (compile1) and :135-139 (save_library)
  turn `normal(SaveObjNmL)` into a bare `normal` before the ESP half;
  :140-144 (load_library) passes load:do's Status as it is, matching the
  manual's bare atom.
- **HELD and OBSERVED: the PIMOS we run answers `normal(Loaded)`.** The
  held 4.0 source, src/library/loader/modtbl.kl1:274-277 check_flush
  (`Status = normal(Loaded)`, the `Package::Module` list), which load.kl1
  :57 check_status matches; the PIMOS 3.6 objects this repository runs
  (pimosobj.tar.Z object/pimm_*360E.sav, `ref/pimm/longrun_ipl.py`:302-320)
  give the same, OBSERVED.
- **Searched, nothing reduces it:** every `:- module load` and every
  load:do caller in pimos.tar.Z and the 348 IFS/ICOT archives (the only
  other `load` module is strtgysh's unrelated vload.kl1:5); MENDELS's
  KL1 and ESP halves; the V3.0 manual (read); man15.ps and man30.j.ps
  (IFS manuals/pimos) searched as PostScript strings only.

So it is a version mismatch: MENDELS was written to the V3.0 manual's
load:do/4, and the loader we run returns the module list. That PIMOS
3.0's own loader answered a bare `normal` is INFERENCE (its code is not
held). Note too that `::` is not an ESP system operator (program-e.tex:
7816-7850), so SIMPOS's reader most likely could not have read the term
PIMOS sends at all.

**The fix, an OURS adapter** (`mendels.adapt_load_answer`,
`LOAD_ADAPTER`): on the PSI side, after the exchange (the tape keeps
PIMOS's own string) and before `:io/4`, an io (620) whose string is
exactly `loaded_library(normal([Package:: Module, ...]))` is replaced by
the packet MENDELS's own held no-file branch makes PIMOS send
(mdl_comp.kl1:43-54 `Result = normal`), `io(0, "loaded_library(normal)")`,
OBSERVED byte for byte by a live run with no mdllibrary.exe served and
pinned in test_mendels (`LOAD_ANSWER_PACKET`). Any other
`loaded_library(...)` string is refused loudly. The held KL1 and ESP code
is not edited. The no-file route is not the main line: it departs from
install.e:60 and readme.e:200, which place mdllibrary.exe in SYSTEM.

**field_tree's "file not exist" is held behaviour.** The archive has no
`tree.field`, readme.e:198-202 lists SYSTEM as mdllibrary.exe, tree.key
and tree.obj only, and field_tree save/2 writes no file when the tree is
empty (field_tree.esp:639-640, `Class!top == 0`). The message's path,
`>sys>user>MENDELuser>SYSTEM>tree.field`, is the SYSTEM prefix under
which tree.obj and tree.key restore (object_lib.esp:340-346). Nothing is
missing from our tree and no path is wrong.

**The run now** takes phase/2's `loaded_library(normal)` clause: mdl_check
after_KL1compiler/0 opens TEMP>compiler.msg, which the distribution does
not have (readme.e: TEMP "no files"; in a scratch run with a file placed
there the file was found and read instead, so the path is right), so mdl_check open_file/3
reports it: the system window's second line, `ERR: error '"compiler.msg"'
not exist` ("error" is message_type/2's catch-all message_string/2,
mdl_ckutil.esp:197, since `file` has no entry). phase(top) then waits in
phase_window top_menu/0's read. With the main process waiting, kl0 runs
the mendel_title process (the order is kl0's scheduling, OURS): sent
"exit" by esp_control/2, it writes " end" to its screen (title.esp
show/1), a standard_io_window created with `permission(show)` and now
under the base. The coordinator raises a covered `show` window before the
write (TM-225 p11 (3); OBSERVED chain: window_pane put_string, coordinator
uncover/3, held_back/3, select_window, raise, lift_all, window_pane
lift/1, save_memory save/6) and so lifts the base
whole. **The new stop:**

    simpos: bitmap_display save/7: winfb status 4

save/7 of slot 2, the base's 1,280 x 944 at (0,0), at base 9,128: 75,520
words, more than save memory's 65,536 (two areas of 4,564 already in
use). This is the need `../docs/simpos/subsystems/window.md` §7 predicted
("the base itself hidden or lifted whole"). Two ways on, not taken here:
save memory moved to the board's SDRAM with the frozen-format change, or
a lift that saves only the hidden part of the covered window (TM-225 p10
"all or its hidden part"). Past it, title.esp's `:read(Screen,_)` waits
for "please return" to be answered anyway. Screen:
`../docs/simpos/screens/mendels_zone.png` (the live run's the same). The
21 exchanges and their strings are unchanged; the tape is re-recorded
live from a copy of PROMPT.pkl.

What was added:
- **`{}` in a head or `X = {}` is the empty vector** (espc get_value:
  pmi 30 get_vector_0, a new row of `kl0_opcodes.tsv`, KNOWN-PLAINTEXT:
  sancho2##sancho1 find_p_role/3 @140 `30 01` for sancho1.esp:60's head
  `find_p_role(Obj,{},Case)`, and kappaBCM_logical_sequence_read $or$0/2
  @2f6 `30 01` for BCMLOGSEQ.ESP:541 `Tail_value = {}`; the held KL0
  microcode's mnemonic table names 030 GVCT0, `asm/pu_sysinit.py`'s pin
  159/129 -> 160/130). Before it the head and `=` forms were the atom
  '{}' while the put form was already pmi b0, and MENDELS's
  mdl_ckutil.esp:150-160 message_type/2 (`NMesgTp = {}`, then a head
  `message_type({},"")`) recursed until the step limit. `{}` inside a
  structure is still the atom (OURS, not witnessed).
- **symbolizer get_ch_string_string/3** (kl0 model): INTERPOLATED order
  from med_util.esp:211-224 to_string/3, whose clauses write a datum by
  type (an atom by get_quoted_atom_string/3, a number by
  get_number_string/3, an object by get_object_string/3); INFERENCE: the
  string as a term writer would write it, in double quotes, a quote
  doubled (the quoting OURS; system_io's own to_string passes a string
  as it is, and its templates quote, so the bare text is the other
  reading).
- **the load adapter** above, OURS.

Labels of this step: 1 PRINTED (the manual's load:do/4), 2 KNOWN-
PLAINTEXT (pmi 30's witnesses), 2 INFERENCE (PIMOS 3.0's loader; the
string quoting), 1 INTERPOLATED (get_ch_string_string's order), 2 OURS
(the adapter; `{}` inside a structure). The census is unchanged row by
row (1,560 rows against 91626d98, `kl0.py census --fep`).

Injections, OBSERVED (`test_mendels.py` run whole for each, the file
restored by copy and compared with cmp)
(10; the third was NONE until test_empty_vector gained a one-element
vector, then caught as shown):

| injection | failed |
|---|---|
| espc: `{}` got as the atom (no pmi 30) | test_empty_vector, test_library_restored, test_replay |
| kl0 get_vector_0 always fails | test_empty_vector, test_replay |
| kl0 get_vector_0 matches any vector * | test_empty_vector |
| mendels: LOAD_ADAPTER off | test_adapter_refusal_stops, test_replay |
| adapter answers loaded_library(abnormal) | test_load_adapter, test_replay |
| adapter passes an unknown loaded_library string (no refusal) | test_adapter_refusal_stops, test_load_adapter |
| get_ch_string_string: the bare text | test_ch_string_string, test_replay |
| get_ch_string_string not modelled | test_ch_string_string, test_replay |
| esp_reader: `::` not an operator | test_adapter_off, test_reader_package_colon |
| mendels.py: the phase/2 watch off | test_adapter_off |

(The `::` and watch rows of the earlier steps now fail test_adapter_off,
not test_replay: the run reaches them only with the adapter off.)

Open: the save memory decision above. Making the stand-ins retry-safe is
not needed on this path (phase/2 succeeds, call_esp/3's repeat is not
retried). With a scratch compiler.msg placed in TEMP the run was refused
by standard_input_file ("reader: a clause without its end"); which call
of after_KL1compiler/0's read loop refused was not traced (not on the
held run's path). (Settled by the next step: option (b).)

**The title raise step: a lift saves only the part (2026-11-28).** The
lead's decision on the save memory question: option (b) of
`../docs/simpos/subsystems/window.md` §7, a lift that saves only the
part of each window that becomes hidden (TM-225 p10, PROSE: a hidden
window's image, "all of it or its hidden part", is kept in a save area),
as the frames already did when drawn (save_under/6). SAVE_WORDS (65,536),
winfb's frozen format and bsv/WinFbBox.bsv are unchanged: only winfb's
existing fill, save and restore are sent.

The mechanism (OURS, every selector and body; labelled in the files):
- `coordinator.esp` lift_all_in/2: a restack for a pane P (raise, HIDE,
  kill, output to a covered window: peel/3, uncover/3, lowered/4) changes
  dots only inside P's rectangle. A FRAME (a pane whose under is save
  memory's cut form, `[cut, X, Y, W, H, Inner, Box]`, Box new in this
  step) is lifted only over the PART: P's rectangle grown by every
  frame's box (the device restores a save area whole), one part for the
  whole restack (a frame's box holds every window below it), so a pane
  lifted later sees under the part only what is lifted. Other panes (create/7) are lifted whole, as before.
- `window_pane.esp` lift_in/2: the frame's own dots in the part saved,
  what is under it there drawn back (`save_memory.esp` lift_under/6: the
  part cleared, the box's area restored); `part` holds
  `[Image, X, Y, W, H]`, or `[]` when the part misses the frame. lay/1
  of such a frame recomputes its under, the cut form over the windows now
  below it in the stack (save_under_below/7), and restores the image.

**On MENDELS's path** the title screen (446 x 163 at (417, 390), a
create/7 pane) lies under the base (a frame, its box the title screen's
rectangle). The raise saves 4,564 words of the base (slot 2 at 9,128),
the title screen's image (slot 1) and its new under (slot 0), each 4,564
words: save memory's high-water mark over the run is 13,692 words (the
whole lift, OBSERVED with master's stand-ins and save
memory enlarged, reaches word 160,168). The base's new under is `[cut, 0, 0, 1280, 944, 0,
none]` (nothing below it now); at the stop save memory holds one area,
`[0, 0, 4564]`, the title screen's under. The frame is the same as the
whole lift's, dot for dot (same sha256). Then title.esp show/1 runs on:
" end", background/2 white, "please return", clear_buffer/1, and its
`:read` (title.esp:57) waits. **The new stop:**

    would suspend: no process is ready: <simpos##process> is suspended

every process waiting: the title screen's read, the Top Menu's read
(phase(top)), the FEP; on the PIMOS side the MENDELS job has been
aborted (below). Screen: `../docs/simpos/screens/mendels_title_raised.png`
(the live run's the same, PNG byte for byte).

**"please return" is not answered.** No held document scripts it:
readme.e:33-39 (and readme.j's 起動 section) prescribe only the user
path; manual.e/manual.j and install.e/install.j say nothing of the
title screen. A RETURN justified only by the screen's own prompt would
be ours, so the read is an honest stop.

**PIMOS goes on.** With the PSI side no longer refused, the live run
gives 7 more exchanges (21 -> 28; the first 21 identical): device 62
closed; esp_device/3's set_MENDEL_directory (package.kl1:15-19, 134-145)
and esp_utility directory_name("temp") (esp_util.kl1:30-50, answered
`>sys>user>MENDELuser>TEMP>`) for mdl_comp.kl1 wt_message/1 (172-200),
which deletes and writes TEMP>compiler.msg with load:do's messages
after the load; the loader's device (42) closed. Then del_file/3 asks
PIMOS's file service for the directory `>sys>user>MENDELuser>TEMP`
(mdl_comp.kl1:187-197, `directory(RootS, normal(FD_S,_,_))`); the
runner's FEP (fep.py, the sweep's home files) does not have the PSI's
directories and answers `abnormal`, the pattern fails, and PIMOS aborts
the MENDELS job (OBSERVED, PIMOS's console at the end of the tape:
`Unification failure occurred !! ... Term1 : normal([delete("compiler.msg",D),expunge(C)],B,A)
Term2 : abnormal`, `Job 4 was aborted .`; test_tape). So the KL1 half
is dead at the stop, and no compiler.msg is written. On the real system
PIM's FEP was the PSI, whose file system has that directory (install.e
Step 1), so this is our harness's gap (OURS: PIMOS's files and SIMPOS's
are two stores here), the next thing to fix on the PIMOS side. The
order: the ESP half read TEMP>compiler.msg before the KL1 half began to
write it. In the held code that is a race (end_pipe/3, main.kl1:162-164,
waits only for load:do's Result, and wt_message/1 runs beside it), but
here the order is also the bridge's: PIMOS runs only when the PSI asks
for an exchange (OURS), so the pinned `ERR: error '"compiler.msg"' not
exist` of the load answer step may not be what the real system showed
(open).

**kl0's process order matters for this stop.** The title process runs
only when the main process waits (kl0's scheduling, OURS). Had it run at
esp_control/2's `:exit` (esp_device.esp:99-104, before resume/0), its
screen would have been uncovered: no raise, no lift, " end" and "please
return" written at once, and resume/0's zone drawn over it, its read
waiting under the base, unselected.

Tests: test_replay (the stop, the frame, the stack, save memory, the
raise's three saves), test_frame_part (two standard_io_windows under a
temporary_superior_window and a second frame beside it: write while
covered, raise, four kills; each frame pinned and OBSERVED equal to
master's whole lift, each save at most the frame's 1,521-word box, where
the whole lift saves 5,000). The census is unchanged row by row (1,560
rows; only fresh variables' numbers differ, against master's stand-ins).

Injections, OBSERVED (`test_mendels.py` run whole for each, the file
restored by copy and compared with cmp, `git diff` clean):

| injection | failed |
|---|---|
| frames lifted whole (lifted_in/2 always lift/1) | test_frame_part, test_replay |
| the part not grown by a frame's box | test_frame_part |
| lift_in/2: the pane whole as the part | test_frame_part, test_replay |
| lift_under/6: the whole screen cleared | test_frame_part, test_replay |
| lift_under/6: Inner not drawn back | test_frame_part, test_replay |
| save_under_below/7: nothing below | test_frame_part |
| save_under_below/7: every window, not only those below | test_frame_part, test_replay |
| lay/1 of a part: the frame's dots not drawn back | test_frame_part |
| lift_in/2: a missed frame lifted whole | test_frame_part |

(A tenth, whole_below/4, a growth of the part by a frame's overlap with
the whole-lifted panes below it, was NONE and is removed: a frame's box
already holds every window below it, made over them by save_under/6 and
remade by save_under_below/7, and a window outside the box could not be
saved by growing the part anyway, since the frame's under has no record
of it.)

Past the read (READ, not run): title.esp:58 sends `:hide(Screen)` to a
top standard_io_window, which the stand-in refuses loudly
(standard_io_window.esp:384, `not_stood_in(W, hide_of_a_top_window)`),
before any restack.

Labels of this step: the lift mechanism OURS (lift_all_in/2, lift_in/2,
lay/1's part clause, lift_under/6, save_under_below/7: 5 selectors or
predicates, each `INTERPOLATED (selector and body OURS)` with TM-225 p10
PROSE as its basis); 2 HELD (title.esp's read waiting; PIMOS's abort on
del_file/3's directory answer, OBSERVED); 2 INFERENCE (the compiler.msg
race in the held code; that the real FEP served the directory); 1 OURS
(the FEP's two stores, the cause of the abort).

Open: raising a frame ITSELF (selecting the base, say) still lifts it
whole (coordinator raised/2), 75,520 words for the base. The RETURN at
the title screen. PIMOS's directory requests for the PSI's MENDELuser
tree (the job abort). The compiler.msg order above. (The job abort and
the order: settled by the next step.)

**The FEP store step: PIMOS's files are the PSI's (2026-11-28).** On the
real system PIM/m's FEP was the PSI, so PIMOS's files were SIMPOS's.
Here they were two stores: fep.py answered every file request from the
sweep runner's home files, which had no `>sys>user>MENDELuser>TEMP`. So
del_file/3's 204 was answered 5 and PIMOS aborted the MENDELS job. Now a
device PIMOS makes by 201-205 is the PSI's, as one made by 601 already
was (`mendels.BRIDGED`; fep_bridge.BridgeFep's rule, by command code: no
path is looked at). The held pimfep##pimos_file and pimos_directory
(`../docs/fep_services.md` §6.2 and §7.9's addendum) answer it from the
PSI's tree. The KL1 files are placed there as install.e's "Copied Files"
places them (`mendels.row_files`: the doc route's mendel.exe,
mendel.pac in KL1 and mdllibrary.exe in SYSTEM). Their codes are the
bytes fep.py gave PIMOS (test_row_files), so PIMOS reads what it read
before. The sweep's serve, listing and write services are no longer
installed for this run. Devices opened before the checkpoint stay
fep.py's: the syslog's 203, and 240, which the checkpoint asked once
(OURS).

What was added:
- **`simpos_files.py`**, kl0 models of the SIMPOS methods the held
  handlers send. Their selectors and argument order are the cells'
  (OBSERVED by running the handlers; each docstring names the call site),
  and the bodies are OURS. Directory: delete_with_wildcard/3 (matching
  files moved to the directory's `deleted` list; `*` a wildcard, OURS),
  expunge/1, parent_directory/5 (DirPath HELD-SOURCE cil ds_bep.esp:3116;
  Dir and It INFERENCE from the held remove/2). binary_file: make_only/3
  (fails on a taken name, INFERENCE from write_open/4's fallback),
  open/3, accessor/2 (the file its own accessor; TR-524 App. A prints the
  nature), request_data_size/2, write_data/2, write_next/1, close/1,
  owner_name/2, update_user_name/2 (pmpsi), creation_date/2,
  modification_date/2, link_counter/2 (1). date_time: get_string/3
  (DD-Mon-YY and HH:MM:SS, the form PIMOS's reader takes, INFERENCE).
  standard_input_file: getb/3, getl/2 (MENDELS mdl_check.esp:100) and
  end_of_input/1 in two readings. A stream from which a term was read is
  at its end when every term is read, as before; any other is at its end
  when every character is read (OURS), so a fresh stream on an object
  file is not parsed as terms. Stand-ins: standard_input_file `file/2`,
  binary_file `full_pathname/2` (no host prefix, so PIMOS's console reads
  `Load File : >sys>user>MENDEL>mendel.exe.1`; fep.py gave `PSI::`).
  Labels: 23 models, each INTERPOLATED (selector HELD), in
  `simpos_files.LABELS` (test_models_labelled).
- **kl0's strings** (`Str`). Before, a 16-bit code of row 0x23 that has
  no JIS letter (0x2321-0x232f, 0x233a-0x2340, 0x235b-0x2360,
  0x237b-0x237e) was kept as its ASCII letter and read back as the row
  0x21 punctuation: 0x2323 came back 0x2174. mendel.exe's bytes reached
  PIMOS altered, and it refused them, `!ERROR! illegal unloaded file
  (Checksum Error)` (OBSERVED). Such a code is now kept as its `<xxxx>`
  token. A string also keeps its codes, as well as its text, and
  set_string_element/3 changes one code in place. Before, a 4,001-
  character getb answer, which the held fep_message_assembler copies
  element by element, took about 15 s (MEASURED); the live run now takes
  85 s, as before this step.

**The run now.** PIMOS loads mendel.exe (all 76,098 bytes, through the
held pimos_file), relinks, loads mdllibrary.exe and sends loaded_library.
del_file/3's 204 on TEMP is answered 1. Its 231 of compiler.msg is
answered 5 (no such file: pimos_directory delete/4's `\== []`), which
PIMOS's `delete(FileNmS,_)` takes, and its 235 is answered 1.
wt_message/1 then asks for the directory name again (devices 69-73) and
write-opens TEMP>compiler.msg, putting the loader's four lines (276
bytes) into the PSI's TEMP (test_replay reads them back).
**The job no longer aborts**: PIMOS's console ends at `Relink Succeeded`,
and the KL1 half waits for the ESP half's answer to loaded_library. The
loader's stream (42) is not closed; before, the abort closed it. The PSI
side is unchanged: the same stop (every process waits: the title
screen's read, the Top Menu's read, the FEP) and the same frame
(`../docs/simpos/screens/mendels_title_raised.png`; the live run's PNG is
the same byte for byte). Tape re-recorded live from a copy of PROMPT.pkl:
**28 -> 103 exchanges, none of the old ones identical** (the first now
carries mendel.exe's 201). The string I/O has the same messages, but for
69-73 and 42's close, interleaved differently (the file requests are
exchanges too). `mendels.files_io` lists the file devices (FILES_IO in
test_mendels).

**"compiler.msg not exist" stays.** The ESP half opens TEMP>compiler.msg
(mdl_check after_KL1compiler/0) in the exchange that delivers
loaded_library (74). PIMOS's 204 comes at 82 and its 202 at 99, so the
system window still says `ERR: error '"compiler.msg"' not exist`, and
the file is there afterwards. In the held code, wt_message/1's write
needs set_MENDEL_directory, two directory_name round trips, 204, 231 and
235 before its 202, while end_pipe/3 (main.kl1:162-164) sends the answer
as soon as load:do's Result is bound. So the write trails the answer by
about eight FEP round trips. That the real system also showed "not
exist" at this point is INFERENCE: the order here is still the
bridge's (PIMOS runs only when the PSI asks for an exchange, OURS).

Other users of fep.py: unchanged by construction. `ref/pimm` and
`fep_bridge.BridgeFep.BRIDGED` are not edited, so the IFS sweep, the FEP
emulator and the fep_bridge tapes keep their FEP; their outputs were
diffed before and after (below).

Injections, OBSERVED (12; `test_mendels.py` run whole for each, the
file restored by copy and compared with cmp; the table is also in
`test_mendels.py`'s header):

| injection | failed |
|---|---|
| mendels.BRIDGED back to (601,) | test_routes, test_tape |
| TEMP not in INSTALLED_DIRS | test_adapter_off, test_adapter_refusal_stops, test_library_restored, test_replay |
| write_next/1 drops the data | test_replay, test_write_then_read |
| delete_with_wildcard: every file matches | test_delete_and_expunge |
| expunge/1 a no-op | test_delete_and_expunge, test_replay |
| kl0 Str: ptfdump.ch's lossy letter for row 0x23 | test_object_bytes |
| end_of_input/1: terms only | test_adapter_off, test_adapter_refusal_stops, test_library_restored, test_object_bytes, test_path_dialog, test_replay, test_write_then_read |
| getb/3: N one less | the same seven |
| link_counter/2 answers 2 | test_adapter_off, test_adapter_refusal_stops, test_library_restored, test_path_dialog, test_replay, test_write_then_read |
| make_only/3: a taken name not refused | test_write_over_a_file |
| row_files: text not home_bytes (a space added) | test_adapter_off, test_adapter_refusal_stops, test_library_restored, test_path_dialog, test_replay, test_row_files |
| get_string/3: the month after | the same six as link_counter |

The Str and row_files rows were NONE in a first form (the Str round trip
was tested only through the live run; raw bytes equal home_bytes for the
doc route's files). A round-trip check was added to test_object_bytes and
the row_files injection changed.

Labels of this step: 23 models INTERPOLATED (selector HELD, bodies OURS;
3 of them with HELD-SOURCE witnesses: cil, kappa2, MENDELS); 3 INFERENCE
(parent_directory's Dir and It, make_only failing on a taken name, the
date form); OURS: the routing by code, the tree's placement of the
archive's bytes, the two readings of end_of_input, the `deleted` list.

Open: remove/3 and undelete/3 (a write over an existing file) were not
stood in and refused; they are since 2026-12-27 (cbcdss). The RETURN at the title screen (settled by the
next step). Raising a frame itself still lifts it whole.

**The title step: the RETURN, and on to the Top Menu (2026-11-28).** The
lead's decision: the title screen asks for RETURN itself ("please
return", title.esp:55-57), so the user gives one. `mendels.TITLE_LINES`
(OURS input, as a driver clause is) is a second batch of keys, one
RETURN (13). It is typed at the next moment both sides are idle (no
process ready, PIMOS with nothing for the PSI), and only while the
coordinator's selected window is a standard_io_window whose newest line
is "please return" (`mendels.asks_return`, OURS). It goes on the
coordinator's event stream, the path the live view's keyboard takes
(`../tools/simpos_live.py`), and the coordinator gives it to the selected
window (coordinator.esp key/3): the read is not poked.

title.esp:58 then hides the screen. TM-125 PDF p16 (printed page 15,
PRINTED-INTERFACE): "hide the window on the superior window. The part
where no other window is exist will be kept as displayed". The stand-in
reads this as the manipulator's HIDE (TM-125 p8: "Put the partially
shown window to the bottom of the list of windows"; INFERENCE).
standard_io_window.esp hide/1 of a top window sends the new
`:hide_window(#coordinator, W)`, the coordinator's hide/2 (body OURS:
lowered, its uncovered dots left as they are, the new top window
selected). title.esp:59 kills it. One fix on the way (OURS): a
standard_io_window killed or deactivated now leaves the stack before the
windows above it are laid back (coordinator.esp take_away/2, sent by
standard_io_window.esp gone/1). With take_off/2, a frame laid over it
(save_under_below/7) still saved the empty screen where it had been
(4,564 words of the base, OBSERVED). take_off/2 itself is unchanged: a
reshape draws the window again in its place in the stack.

**The run now.** The RETURN is typed at exchange 103. The title screen
goes under the base and is killed, the base is selected, and the title
process ends. **The new stop:**

    would suspend: no process is ready: <simpos##process> has ended

MENDELS's ESP device process (mendel_esp_device io/4, in mendel_main)
waits in phase.esp top_menu/0's `:read_window(#mendel_window, ...)`
(:91; manual.j:127, 158: every command is a mouse click, and the Top
Menu's phase names change the phase). The others wait as before: the
loader's device, three med_pmacs_input processes, the coordinator and
the FEP. The screen
is `../docs/simpos/screens/mendels_zone.png`, byte for byte: the zone
with the base selected. The moment of the RETURN is still
`mendels_title_raised.png`. Save memory: the five saves after the RETURN
are each the title screen's 4,564-word rectangle. The peak stays at
13,692 words, and at the stop save memory is empty (the base's under is
`[cut, ..., 0, none]`). SAVE_WORDS is unchanged. Raising a frame itself
is not on this path: after the hide the base is already on top, so
raise/2 does nothing. Tape re-recorded live from a copy of PROMPT.pkl:
**103 -> 104 exchanges**. The first 103 are identical, and the new one
is empty both ways (the KL1 half waits for the ESP half). The live
screen is the replay's, PNG byte for byte.

**Why it stops here.** readme.e/.j and manual.e (a narration of the
demonstration video) script no session. manual.j §4 (lines 212-294)
gives procedures, for example "[1] Top Menuのbindを★ (change phase?にはYesを★)",
but it names no object, data or order for a run. Which one to follow is
the lead's choice.

Tests: test_replay (the RETURN's exchange and window, the frame then, the
saves after it, the stop's frame, the held method waiting, the stack,
save memory), test_tape (104, TITLE_AT, the empty last exchange),
test_hide_top (a top standard_io_window over a frame and half outside
it: hidden, then killed; frame, stack, selection and save memory).

Injections, OBSERVED (`test_mendels.py` run whole for each, the file
restored by copy and compared with cmp; also in `test_mendels.py`'s
header):

| injection | failed |
|---|---|
| take_away/2: W left on the stack until remove_window/2 (as take_off/2) | test_hide_top, test_replay |
| hide/1 of a top window refused (as before) | test_hide_top, test_replay |
| hide/1 a no-op | test_hide_top, test_replay |
| hide/1 as deactivate/1 (off the screen) | test_hide_top, test_replay |
| hide_window/2: lowered, the selection kept | test_hide_top, test_replay |
| asks_return always true (the RETURN at any idle moment) | test_path_dialog |
| asks_return: another prompt (the RETURN never typed) | test_replay |

Weak spot: the key's code is not told apart (title.esp:57's `:read(Screen,_)`
takes any code), and the tape is static, so test_tape catches none of
these; the live test (MENDELS_LIVE) re-runs PIMOS.

Labels of this step: 1 OURS input (TITLE_LINES, and its gate
asks_return); hide/1 of a top window RECONSTRUCTED-FROM-MANUAL (TM-125
PDF p16; the reading as HIDE INFERENCE from p8; the body OURS);
hide_window/2 and take_away/2 INTERPOLATED (selectors and bodies OURS); 2 HELD (title.esp:57-59 run, phase.esp:91's read waiting).

Open: the Top Menu's first pick (manual.j §4, the lead's choice; done
in the next step). Raising a frame itself still lifts it whole (not on
this path). The other stand-ins' kills (basic_window, pmacs_window,
choice windows) still use take_off/2. remove/3 and undelete/3.

**The Top Menu's first pick, and MENDELS in the live view (2026-11-28).**
The lead's decision is manual.j §4 (:212-294) in its printed order, its
first procedure: §4 (1) 原子オブジェクト作成, 《一般のオブジェクトの作成》,
step [1] (:221) "bindフェーズへ移動するため，Top Menuのbindを★（change
faze?にはYesを★）". `mendels.TOP_PICKS` (OURS input, as TITLE_LINES is)
is one left click on the Top Menu's `bind`, at (491, 29). That is the
item's place as the held create_phase_window/6 (mendel_win.esp:522-539)
lays the menu out in the as_menu stand-in's look: the second column,
x 459-524, y 22-37. The click is given on the coordinator's event stream
at the next idle moment after the RETURN, and only while the held read
of phase.esp:91 waits (`mendels.top_menu_waits`, OURS gate). The base's
buffer takes it, and phase(phase, bind) moves to the bind phase. No
"change phase?" menu comes from the top phase: check(top, _, 1)
(mendelmain.esp:305) and chk_shori(_, _, 1) (:348-351) set the phase
without asking, so no Yes is clicked. phase(bind) sets the item on (the
stand-in reverses it) and enters piping/2.

**The new stop:**

    would suspend: no process is ready: <simpos##process> is suspended

MENDELS's ESP device process waits in piping.esp piping/2's
`:read_window` (:25-27), the bind phase's loop (`mendels.bind_waits`).
The screen is `../docs/simpos/screens/mendels_bind.png`: the zone with
`bind` reversed and nothing else changed. No save is made, the stack is
the base alone, and save memory is empty. Tape re-recorded live from a
copy of PROMPT.pkl: **104 -> 105 exchanges**. The first 104 are
identical, and the new one is empty both ways (the bind phase asks PIMOS
nothing). The live screen is the replay's, PNG byte for byte.

**Why it stops here.** Step [2] (:222) is "図形エディタのcreate等により，
MENDELネットを作成（→MENDELネット作成）". §4 names no net, and the section
it points to (:326-373, outside §4) names no port, method or state, no
name ("システムウィンドウで名前を入力") and no position. A probe past it,
OBSERVED and not taken: a click on BIND's `create` is refused, because
espc refuses the held bind_window/2 (`calls a refused local`) through
compare_name/2's built-in equal/2, which has no witnessed opcode. Note
for the lead: the brief named the example libraries (example1-3), but
§4's first procedure does not touch the library. Its second,
《作成中のオブジェクトの修正》 (:225-231), does: "[2] 部品ライブラリ中に作成
されたオブジェクトを★ [3] メニューの中のselectを★".

**The live view.** `../tools/simpos_live.py live --program mendels`
runs MENDELS on the viewer (`MendelsSession`, OURS). The path dialog's
two lines and the RETURN are scripted as in `mendels.py`. After about
5 s the viewer shows the zone with the Top Menu waiting. The person's
clicks then go on the same event stream at the same idle moments
(`mendels.PsiSide`'s `source`, in place of TOP_PICKS). PIMOS is played
from the tape while the PSI's packets match it; past that PIMOS sends
nothing, and the viewer's title says so. With `--pimos PROMPT.pkl`
(give it a copy), PIMOS itself runs (about 90 s to the Top Menu). Its
event file starts `S mendels`. Session `live_sessions/mendels_top_menu.
script` is the smoke check.

Tests: test_mendels test_replay (the pick at exchange 104 on the zone;
the stop's frame, which differs from the zone exactly in the item's
rectangle; no save; the piping read waiting, none in phase_window; the
item's status [[bind,on]]), test_tape (105, picks_at, the two empty
exchanges), test_top_menu_gate (the gate true at the title step's stop,
false at the path dialog and at the new stop), test_live (MENDELS_LIVE:
picks_at and the frames). test_live.py test_live_mendels runs the
session through the live path: the frame rebuilt from the protocol
equals BIND_FRAME and the PNG. test_live_mendels_winview does the same
through the real winview, headless: its --dump and the --record's
replay.

Injections, OBSERVED (`test_mendels.py` and `test_live.py` run whole for
each, the file restored by copy and compared with cmp; also in
`test_mendels.py`'s header). The tape is static, so test_tape catches
none, and the first is caught only by the direct gate test:

| injection | failed |
|---|---|
| top_menu_waits always true | test_top_menu_gate |
| top_menu_waits always false (the pick never given) | test_replay, test_top_menu_gate |
| the pick on the `Top Menu:` label (no_select, (400, 29)) | test_replay, test_top_menu_gate |
| PsiSide: the live source's batch dropped | test_live_mendels, test_live_mendels_winview |
| simpos_live make_session: mendels run as a plain Session | test_live_mendels, test_live_mendels_winview |
| as_menu set_item_status/3 kept, not drawn (no reversal) | test_replay, test_live_mendels, test_live_mendels_winview |

Labels of this step: 1 OURS input (TOP_PICKS, and its gate
top_menu_waits; the position OBSERVED from the stand-in's layout);
MendelsSession and the source hook OURS; 2 HELD (phase.esp:91's read
takes the item_id, mendelmain.esp check/3 and phase(bind) run,
piping.esp:25-27's read waiting); set_item_status/3's reversal INFERENCE
(as_menu, as before).

Open: §4 (1) step [2] (no net named), and with it equal/2 (espc: no
witnessed opcode; it refuses bind_window/2). Raising a frame itself, and
the take_off/2 kills (not on this path). (Both of the first two taken
up in the next step.)

**The graphic editor's `create`, and equal/2 (2026-11-28).** The owner's
decision (2026-11-28): the owner draws the MENDEL net in the live view;
agents do not choose one. So this step makes `create` usable and stops
where the drawing begins.

*equal/2.* bind_win.esp compare_name/2 (:447-452) is
`equal(Name,Atom), :error(...), !, fail; compare_name(_,_):-!;`, and
every bind_window/2 clause reaches it (select_create/2 through
loop_port_name/3, loop_method_name/2, loop_state_name/2), so espc
refused 15 rows of the class bind_window (bind_window/2 itself,
compare_name/2, and the predicates and `$or$`s between). What it means, PRINTED: the 1990 ESP manual's macro
table (IFS manuals/esp ESPtex program-e.tex:7159-7162, "Collating
sequence": pattern `X == Y`, "predicate for generation" `equal(X,Y)`;
`X \== Y` is not_equal(X,Y), `X =:= Y` identical(X,Y)), and
overview-e.tex:2808 ("Check whether X and Y are logically equivalent").
How it compiles, KNOWN-PLAINTEXT (`ptfread.py kappa kappaMDM_parse`
against kappa2 KP_MDMPAS.ESP): :1338's `equal(OPE,'\=')`, the last
alternative of `$or$85/1`, is `put r1 '\='; blt 62 00 01` @1072-1073,
and :1349's `equal(OPE , '=')` is `put r1 '='; blt 62 02 01` @10bd-10be:
row 62 of kl0_opcodes.tsv, the row `==` already compiles to, the first
argument first. In the held test-and-branch form :786 and :790's
`equal(OPE,'='),!,` give `blt f0 03 07 09` @bb0, @bbc beside :782's
`OPE == 'and',!,` as `blt f2 03 07 09` @ba4 (espc emits no f0/f2; its
`(X == Y, !, A ; B)` is a `$or$`). So equal/2 is no new opcode: espc
compiles it as `==` (`espc.COMPARE_BUILTINS`), and kl0 runs it on the
existing op_identical. Held uses: 23 source lines of kappa2 hold an
`equal(` goal, and MENDELS the one. not_equal/2 (43 lines of kappa2,
none in MENDELS) is left refused: its compiled form is not checked here. Note (open, not changed here): kl0's row 62 compares
strings by storage (TM-388 p79, p119), where the manual's table says
`==` compares strings by character codes and vectors element by element;
compare_name/2 compares atoms, where every reading agrees.

kappa2 against kappa.ptf, row by row against 300a0768: 15,115 -> 15,132
compared, 1,782 -> 1,783 exact (kappaMDM_parse check_daisuu_operator/1
refused -> exact), 10 refused -> moves and environment, 6 `$or$`s of a
refused predicate compared; 'built-in equal/2' refusals 13 -> 0; no exact
row lost; paragraph and utter unchanged. MENDELS's package: 371 -> 356
refused, the 15 bind_window rows.

*The click.* Step [2] (manual.j:222) is "図形エディタのcreate等により，
MENDELネットを作成". The graphic editor's title is the BIND line,
`BIND clear create flash garnet utility exit` (:135; :324 every element
but a subobject is made by "the BIND window's title commands"), and every
recipe of §5 starts with the same click, "[1] 図形エディタのcreateを★"
(:329, :338, :346, :354, :371), before it names what to make. So the run
gives that click (`mendels.BIND_CREATE_AT`, the second of TOP_PICKS,
OURS input), at the next idle moment after the bind pick while
piping/2's read waits (`bind_waits`). Its place: the bind title's inside
is (338, 42), 938 x 16, OBSERVED at the bind step's stop
(inside_rectangle/5 of the stand-in); in the as_menu stand-in's look
(each column its longest item plus one cell each side, 11-dot cells)
`BIND `, `clear` and ` ` are 77, 77 and 33 dots, so `create` is x
525-612, y 42-57, centre (569, 50). piping.esp push_window_process(bind,
create) sends bind_window(#bind_window, create) (:63-66), which shows
the component `create`, a temporary_menu titled `create` with
extern_port, extern_method, port, method, or, state (bind_win.esp:15-23),
and reads it (:110-113).

**The new stop:**

    would suspend: no process is ready: <simpos##process> is suspended

MENDELS's ESP device process waits in bind_window/2's read of the
`create` menu, under piping/2 (`mendels.bind_menu_waits`). The screen is
`../docs/simpos/screens/mendels_create.png`: the bind step's frame with
the pop-up at the click, (569, 50), 169 x 119, and nothing else changed;
one save (the pop-up's under, 1,309 words). Tape re-recorded live from a
copy of PROMPT.pkl: **105 -> 106 exchanges**, the first 105 identical,
the new one empty both ways; live = replay (the tape's screen is the
replay's frame).

**Why it stops here.** The item chosen in that menu, the name typed for
it in the system window ("[2] システムウィンドウで名前を入力") and its place
("[3] 図形エディタ内の表示位置を決める") are the net: the owner's. Nothing
further was needed to open the editor and take a click.

**The owner's command** (from `pim/`; give it a copy of PROMPT.pkl):

    python3 -I tools/simpos_live.py live --program mendels \
        --pre psi/live_sessions/mendels_create.script --pimos COPY.pkl

`--pre` replays the session `live_sessions/mendels_create.script` (start
mendels, the bind click, the create click) before the viewer's own
events, so the viewer opens on the `create` menu and the owner's clicks
go on from there. Without `--pimos`, PIMOS is played from the tape, and
past its end it sends nothing (the viewer's title says so); drawing a
net asks the system window for a name, which is the PSI's, but anything
that reaches the KL1 half needs `--pimos`.

Tests: test_espc EqualBuiltin (cells equal to `==`'s and `blt 62 X Y`;
on kl0: equal atoms succeed, unequal and unbound fail, binding nothing;
compare_name/2's shape) and test_kappa2 (the counts above,
check_daisuu_operator/1 exact). test_mendels test_replay (picks at 104
and 105, BIND at the second pick, CREATE_FRAME and the PNG, the pop-up
the only change, its one save, the menu's item ids, the read waiting),
test_bind_stop (the bind step's stop, given the first pick alone),
test_tape (106, picks_at, three empty exchanges), test_top_menu_gate
(bind_waits true at the bind stop, false at the create stop), test_live
(MENDELS_LIVE). test_live.py test_live_mendels_create (the session
through the live path: CREATE_FRAME and the PNG) and
test_live_mendels_create_winview (the owner's command above through the
real winview, headless: its --dump and the --record's replay).

Injections, OBSERVED 2026-11-28 (`tools/inject_run.py` on
`tools/injections/espc_equal.json`, test_espc and test_mendels run whole
for each; and `mendels_create.json`, test_mendels and test_live run
whole):

| injection | failed |
|---|---|
| equal/2 as `\==` (blt 65) | test_cells, test_compare_name, test_on_kl0 |
| equal/2 with its operands swapped | test_cells |
| equal/2 as unification `=` | test_cells, test_on_kl0 |
| equal/2 removed (refused again) | test_cells, test_compare_name, test_kappa2, test_on_kl0, test_package, test_replay |

(Re-run 2026-11-30, MENDELS's recommended gaps, two patches moved to the
current espc lines: each injection also fails test_never_bound (its
`equal(Free,[])` clause, since 2026-11-30) except the operands swap, and
"removed" also test_divide_cells; nothing lost.)
| the create click on `clear` ((453, 50)) | test_replay |
| the create click gated on top_menu_waits | test_replay, test_top_menu_gate |
| bind_menu_waits always false | test_live_mendels_create, test_replay |
| temporary_menu read/2 answers abort | test_disc_loop, test_euod_pick, test_live_mendels_create, test_replay, test_top_menu_gate |

test_kappa2 does not see equal/2's opcode: kappa2's equal/2 goals sit in
`$or$`s that are not exact either way. The Top Menu step's three
injections (`mendels_top_menu.json`) re-run: all caught, test_bind_stop
now among the failed (psi/test_mendels.py's head).

Labels of this step: equal/2's meaning PRINTED (program-e.tex:7161,
overview-e.tex:2808), its compiled form KNOWN-PLAINTEXT (kappaMDM_parse
@1072-1073, @10bd-10be); the create click OURS input (BIND_CREATE_AT, its
place OBSERVED from the stand-in's layout, as the bind click's), its gate
bind_waits OURS; bind_menu_waits OURS (a test probe); HELD:
push_window_process/2, bind_window/2 and the `create` component run, the
menu's read waiting.

Open: the net itself (the owner's, in the live view). kl0's string and
vector `==` (above). not_equal/2 (above). Raising a frame itself, and the take_off/2 kills
(not on this path).

<!-- end verbatim -->
