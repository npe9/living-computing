# Roadmap: from the KL1-B bench model to PIMOS running applications

Written 2026-11-19. This is the plan of record for "boot the original
PIMOS binaries on the model and run applications under it". It replaces
the five-step "Bluesim boot milestones" list that used to sit under
WP5.3 in `../plan.md`.

Every number below was measured on 2026-11-19 with the tools in
`../asm/`; the command is given where it is not obvious. Things not yet
measured are listed as unknowns, not estimated.

## 1. Where we are

**What survives.** `docs/nonlocal/pimosobj.tar.Z` holds the bootable
PIMOS 3.6 object set (file dates 1994-03-28): the IPL heap image
`pimm_ipl.kbn` (92,160 bytes) with its `.sym`/`.ldb` tables, eight
system module sets (`kernel`, `bios`, `library`, `macro`, `server`,
`shell`, `utility`, `debugger`), twelve patch sets, and the startup
files `pimos.ipl`, `pimos.conf`, `pimos.logins`, `pimos.groups`,
`*.com`. `pimos.tar.Z` holds the matching KL1 source (version string
`3.600` in `src/kernel/init/version.kl1`), including the whole
toolchain: compiler, assembler, loader, unloader. `pimosman.tar.Z` is
the manual.

**What the binaries are.** KL1-B abstract-machine code plus tagged
constants. `INSTALL` names the target as "PSI-II or PSI-UX", "Pseudo
PIM/M system or Pseudo Multi-PSI system": the files are copied to a
SIMPOS directory on a PSI and run by that machine's KL1 firmware.

**What executed KL1-B, and what survives of it.** On PIM/m and on the
PSI the KL1-B instructions were microcode. So were the goal scheduler
with priorities, suspension and resumption, garbage collection, the
shoen (task/resource/exception) mechanism, the built-in predicates,
external-module linkage, and the console and SCSI primitives. A search
on 2026-11-19 (`pimos_boot_requirements.md` §0.1) found three
survivors, now in `nonlocal/`:

- `psdpim.tar.Z`: the Pseudo PIM/m firmware itself, **binary only**,
  for a PSI-III under SIMPOS. No PSI emulator exists that we could
  find.
- `pdss.tar.Z`: **PDSS, a complete KL1-B interpreter in C** with the
  whole runtime, written by the same group to develop PIMOS. A sibling
  dialect: different save format and opcode numbering.
- `vpim.tar.Z`: the runtime of the other PIM models in PSL source,
  including the multi-PE parts.

So the runtime's behaviour can be read from source rather than
reconstructed from prose, but nothing runs our object set as it
stands. Mapping the PIM/m dialect onto PDSS's is now the main
uncertainty.

**Static census of the object set** (all 20 `.sav` files; details and
the per-opcode table in `pimos_boot_requirements.md`, reproduced by
`asm/census.py`):

| | |
|---|---|
| images that decode | 20 of 20, 502 modules (three failed until a decoder fix on 2026-11-19) |
| instruction words | 726,053 (corrected 2026-11-20: the first count left out 54,973 atom-form instructions) |
| predicates | 12,344 |
| unclassified words | 0 |
| distinct (tag, opcode) pairs used | 197, 13 of them quick forms commented out of the 1992 `inst_tab.kl1` (`put_vector_0..6`, `wait_vector_1..6`) |
| of those, with any arm in `PimKL1B.bsv` | 51 |

*(Note 2026-11-23: the 51 is the BENCH model, `bsv/PimKL1B.bsv`, by a
text match on its arms. The two models of the current work, the
reference `ref/pimm/pimm.py` and the core `bsv/Pimm*.bsv`, implement
128 instructions on both (`ref/pimm/README.md`, `bsv/README.md`
"State"). The counts are of different models, not a disagreement.)*

The 51 cover 73.4% of instruction words by static count, but that
figure flatters the model: several of the arms are stand-ins
(`try_me_else`, `fail`, `set_value`, `collect_value`, the no-op
`wait`), and the missing 146 are the ones that need a runtime. Most
used with no arm: `collect_vector` 26,833, `put_vector_2` 16,838,
`put_structured_constant` 11,628, `put_vector_3` 10,350, `save` 9,605,
`restore` 7,933, `wait_vector_2` 5,768, `write_marked_value` 5,082,
`collect_list` 4,219, `execute_external` 4,030, `put_reused_structure`
3,998, the other `*_marked_*` forms, `enqueue_goal_external` 2,096,
the vector and string built-ins, `display_console` 451.

**What `PimKL1B.bsv` is today.** A decode-and-semantics harness with
26 discriminating benches. It is not the base of a machine that can
hold PIMOS: 4,096-word code and heap memories, an 8-entry goal queue,
tag values of the model's own choosing, absolute labels where the
assembler emits relative ones, a backtracking choice-point stack
standing in for KL1's commit, no suspension, no priorities, no GC, and
one ~300-line `step()` method. The `.kbn` is a heap image carrying
the real tags, so the binaries will contradict these conventions on
contact. Adding opcodes one at a time to this module (the loop the
model has been in) is **off the critical path** from here.

## 2. Definition of done: a ladder of observable rungs

**The goal, as the owner stated it on 2026-11-23: "to recreate the
entire operating environment."** That is the installation, not PIMOS
alone: PIM/m running PIMOS and its applications, AND the PSI beside
it running SIMPOS as console processor and front-end processor. Done
is therefore R1..R9 below together with P0..P5 of section 9. Where
this document has our own program standing in for one of ICOT's (the
host-side front end, `ref/pimm/fep.py`), that is scaffolding on the
way and is labelled OURS; it is not an end state. A piece that cannot
be found is reconstructed from its sources at the best fidelity they
allow and labelled a reconstruction.

**Order of work (owner, 2026-11-23): "PIM/m, PSI and then the other
PIM machines."** First the PIM/m installation (R1..R9); then the PSI
with SIMPOS (section 9, P0..P5); then the other machines of the PIM
family (section 10). Searches and acquisitions for a later machine
may run at any time; building it waits its turn.

Each rung is a runnable check that goes into `run_tests.sh` (or a
longer `run_boot.sh` once runs exceed a few minutes).

| Rung | Observable | Oracle |
|---|---|---|
| R1 | Every word of all 20 `.sav` files and the `.kbn` decodes or is itemised | round-trip: re-encode with the transcribed `encoder.kl1` rules, byte-identical |
| R2 | One predicate from a real PIMOS module, loaded from its `.sav`, runs to completion with arguments we construct and returns the right answer | expected value computed independently (by hand for the first; by KLIC 2.002 for the rest) |
| R3 | The same, for a predicate that suspends and is resumed | same |
| R4 | The IPL image starts and loads the module list in `pimos.ipl` | the IPL's own "Link Modules" line on the console |
| R5 | Boot log | "Link Modules ..." then "PIMOS V 3.600 20-May-93": `pim:go/4` displays `"PIMOS "` and `pimos_version:console_title` (`pimos/src/bios/boot/bios.kl1` the `:- default` branch, `kernel/init/version.kl1`: "3.600", "20-May-93"). Corrected 2026-11-23: this row asked for the manual's sequence "PIMOS booting ... / V 3.600 ... / SCSI UNITS FOUND" (`e-sysman.tex`), which is a V3.0 Multi-PSI transcript; "booting" is in no held 3.6 object file, searched 2026-11-23 as 8-bit text and as two-byte JIS (controls: "pimos" is found as 8-bit text in the bios and server files, "Version" as JIS in three; "SCSI" is found as JIS, a phrase with spaces was not searched for), and the source has the SCSI line commented out (`bios/boot/scsi_man.kl1`). Which branch the binary was compiled from is to be seen when it runs. *Note 2026-11-23: the version module at least agrees with the source. "20-May-93" occurs once in `pimm_kernel360E.sav` as a two-byte JIS string, and the reference model's run prints it. The objects' "3.600:25-Nov-93" is the base files' comment date, a different artefact (`binary_reverse_engineering.md` §2)* |
| R6 | Login and a shell prompt; a shell command that only needs the kernel runs | the manual's transcript for that command (`e-shell.tex`). *Status 2026-11-24: the first half reached on the reference model: `longrun_ipl.py --load FILE --go --fep` logs in through the stand-in's scripted login (`fep_services.md` §7.5: Node "local", user `pimos` of the held `pimos.logins`) and the shell writes `Shell>> ` to the window `PIMOS CONSOLE`, 8,587,092 instructions (8,586,110 before the merger timing change below), its `getl` held (`binary_reverse_engineering.md` 1.4). Second half reached on the reference model (2026-11-24): `--type LINE` types lines into the held `getl` (fep.py's event list, OURS); `shutdown` (the one command the manual prints whole, `e-sysman.tex`:121-144) runs to `PIMOS END********` (8,766,339 instructions) after the merger was made to pass messages on in the order of the unifications on both models (the merger's list, `pimm_semantics.md` merge, `lockstep_merge.py`; before it a wait cycle through the user table stopped the run) and `fep.py` answered the string-I/O window `pimos_standard_io_window` that `shutdown_body`'s third branch opens; the console matches the manual's lines but for `User Server End` (the held source's text) for `login Server End`, the resource count, and the console's own prefixes; the prompt is the source's `Really(yes/no)?` where the manual prints `Really(yes/no) ?` (`binary_reverse_engineering.md` 1.4, "A command typed", line by line). A second command, `cat <= file("pimos:pimos.groups")`, reads the file through `pimos:` and writes it to the window. On the Bluespec core (2026-11-24): both commands, in lockstep with the reference from a machine saved at the prompt (`longrun_ipl.py --save-prompt`, `bsv/run_pimm_shell.sh`, `lockstep_shell.py`): `shutdown`/`yes` to `PIMOS END********`, 878,180 trace lines identical (instructions 8,587,092 to 8,766,339), and the `cat` to `Shell>> ` again, 731,110 lines (to 8,760,685); and the whole of `go()` from the machine saved after the link (PIMOS's start, the login, the shell, `shutdown`/`yes`), 8,766,339 instructions, 20,107,047 lines (with the login ID 0 of P-f3: 8,766,319 instructions, 20,107,017 lines, every count 20 instructions lower) identical (21 min). Outside the suite (the saved machines are not in git). Not run: `shutdown_body`'s first branch, a telnet login's (`binary_reverse_engineering.md` 1.4, "Why the first branch is not run")* |
| R7 | An application already inside the images runs | first choice: the PIMOS compiler compiling a one-clause module, because its output can be compared with our own decode of the same module. *Status 2026-11-24: twelve command lines past the shell run from the prompt on the reference and in lockstep on the core (`bsv/run_pimm_apps.sh`, `binary_reverse_engineering.md` 1.4, "Commands past the shell"): `pwd`, `echo` of a string, a list and a new atom, `usage(echo)`, `help`, `who`, `set hl`/`history`, `rs`, `versions` (the held source's "Module not found"), and the compiler itself: `compile` prints the primer's `** KL1 Compiler **` and `COMPILE> `, and a missing file gives its error. Compiling the primer's `sample1` needs a home-file service (OURS), then stops at a merger input of a vector of seven or more (not implemented on either model), and past that at `wait_value` on an element tag the model does not wait on (a probe, not in the suite). 2026-11-25: the home-file service is in (`sample1.kl1` from the primer, 221/222 in `fep.py` and the FEP emulator); `compile_sample1` reads the file in lockstep and stops at the long-vector merge on both models; then the long-vector merge (both models, `lockstep_merge.py`), and it stopped at the `wait_value` on vectors of vectors (`keyed_bag` `if_empty/4`); then VPIM's general passive unification (both models, `PimmPBox.bsv`, `lockstep_pstruct.py`), and it stopped at a 1-bit string (`refused: new_string(15, 1)`, the compiler's `reg.kl1`); then 1-bit strings, the unary `string_operation` and `module_element` (both models, `lockstep_s1.py`, `lockstep_melem.py`), and the compile runs to its end in lockstep, 973,759 instructions: `Compile Succeeded : sample1`, then PIMOS's `module registration error` for the login user `pimos` where the primer prints `"nak::sample1" Loaded` (`binary_reverse_engineering.md` 1.4, "R7, the compile against the primer"). With the compiler's `!package work` first (APPS `compile_work`, in lockstep, 1,008,832 instructions) it ends `"work:: sample1" Loaded`; the module made is the source's three clauses, and run as a goal on the reference (`ref/pimm/r7_sieve.py`, OURS how it is started) `sieve([1,2,3],E,O)` gives the primer's `E = [2]`, `O = [1,3]`. 2026-11-25, R7L (R7's Listener step; the tag in the code's comments): the Listener runs it as the primer does, in lockstep (APPS `listener_sieve`, 1,575,086 instructions, 7,144,906 trace lines): `listener`, `default_package(work).`, `sample1:sieve([1,2,3],E,O).` answers ` E =[2]` and ` O =[1,3]` at `[2] ` (the held unparser's spacing, not the primer's typeset `E = [2]`: `binary_reverse_engineering.md` 1.4). On the way: the shoen's resource (it starts with none and reports `resource_low`, VPIM's `_INIT_SHOEN_RESOURCE`), `string_less_than`/`string_not_less_than`, the extended-float guards on other arguments, and a string unified with itself; and `ts` past `set_timer`'s alarm to its task table (APPS `ts`). 2026-11-25, R7P (R7's pipe step): pipes run in lockstep (APPS `pipe_echo`, `pipe_three`, `pipe_grep`: `echo("a b c") | lc`, three stages, and the primer's `grep(":-") <= file("sample1.kl1") | lc` with `=> window("out")`, `$$$ Line = 5 $$$`, 465,694 instructions, 2,038,170 trace lines). The primer's line as printed fails in the held PIMOS itself, not in either model: `task_std_handler:in_outInter` answers `make_branch(out_inter)` with `out` (`kernel/stdio/stdhdl.kl1`:299-305, the binary agrees), so the last stage's stdio vector has no `inter` and `invoke_std_handler/3` fails; one atom changed on the reference makes it count 5 (`ref/pimm/r7p_pipe.py`; APPS `pipe_primer` pins the held failure; `binary_reverse_engineering.md` 1.4, "R7P, the pipe"). 2026-11-25, R7G (R7's garbage-collection step): `collect_garbage`'s microcode (`02d5`-`02d7`) only asks; a copying collector at the next goal switch on the reference (`ref/pimm/pimm_gc.py`, INFERENCE/OURS by ANALOGY with VPIM's, TM-1044 ch. 11), checked by `ref/pimm/r7g_gc.py`: `gc`, compile, `gc`, the Listener's sieve, the same run with and without the collections, the heap 77.86M cells to 1.88M (`binary_reverse_engineering.md` 1.4, "`gc`"). 2026-11-25, R7 `ls`: the home directory listed through 204/237, the reply's form INFERENCE from PIMOS's reader (`fep.listing`; `fep_services.md` U7), in lockstep (APPS `ls`, ` >sys>user>pmpsi>sample1.kl1.1`) and on the FEP emulator. Then `gc` on the core (`bsv/PimmGcBox.bsv`, the same collection step for step): APPS `gc` and `gc_listener` in lockstep, both `K gc` lines' checksums identical, every later line too (7,880,429 lines). 2026-11-25, R7G stage 5: a collection when memory runs out, a heap limit L as a machine parameter (INFERENCE/OURS from `M92` p. 430, PIMM.PARAM's `kl1_heap_limit`, TR-469 pp. 5-6 and VPIM's 4096-word insurance): past L - 4096 a collection is asked for at the next goal switch, past L after a collection the run ends, as does a collection leaving no room (`gc: memory shortage`); in lockstep, APPS `listener_sieve_limit` (L = 2,952,727: listener_sieve's run instruction for instruction with five collections, all the limit's), `ts_limit`, `ts_short`, `ts_heap_full` (`binary_reverse_engineering.md` 1.4, `gc` item 5). Stage 6: with the limits placed for it, a collection with a parked goal, the merger's `mwh` and `mq` lists, an armed alarm and a `to_processor` goal (APPS `pipe_three_limit` too), each path discriminated by an injection. R7, the Listener's pools: the primer's bag, keyed_bag and keyed_set examples (APPS `listener_pools`, 967,660 instructions), every value the primer's, keyed_bag's `get_all` order the hash's (OURS)* |
| R8 | A KL1 program from source: `fact.kl1`, `nrev.kl1`, `qsort.kl1`, `kkqueen.kl1` from `pkl1.tar.Z`, compiled by PIMOS's own compiler on the model, then run | results equal KLIC 2.002's on the same source. *Status 2026-11-25: reached for the four, in lockstep on both models (`bsv/run_pimm_apps.sh`, APPS `pkl1_fact`, `pkl1_nrev`, `pkl1_qsort`, `pkl1_kkqueen`): each compiled into the package `work` by the held compiler from the home directory and run through the Listener, `fact(10)` 3628800, `nrev` of [1..8] reversed, `qsort` of ten sorted, `go(9)` 352, every answer KLIC 2.002's (our build of the held source, OURS, not in the suite) and 352 also the number `kkqueen.kl1`'s header prints. As distributed the files are refused by the held compiler (APPS `pkl1_held`: `public declaration not found` for every module, `builtin:print` undefined), so each is compiled as `NAME_r8.kl1`, the least change it takes (OURS: a `:- public` line, the `top` module with KLIC's builtin I/O dropped); PIMOS is not patched (`binary_reverse_engineering.md` 1.4, "R8, the pkl1 samples"). Not run: the samples' own `top` modules (they need pkl1's `builtin:readint`/`print`), `tak`, `life`, `lips`, `cd`. 2026-11-26, R8's second half: the other four run too, in lockstep (APPS `pkl1_tak` ` A = 7` for tak(18,12,6), `pkl1_cd` count_down(1000) ends without a failure, `pkl1_lips` make_list(30), repeat(3) and its nrev, `pkl1_life` life(5,6,6,2,2) ` N = 19`), and the samples' own larger inputs, nrev's 30 and qsort's 50 (`pkl1_nrev30`, `pkl1_qsort50`, `print_length` raised at the Listener, INFERENCE); every answer KLIC 2.002's on the same `NAME_r8.kl1` text (`docs/pkl1/klic_oracle/oracle_r8b.out`). None of the four is refused for a cause other than the first four's. The unadapted file's drop is traced (`ref/pimm/r8_entry_trace.py`): it happens at the loader's `flush/6`, entered with `abnormal`. The `top` modules stay unrun by decision: `builtin:` is resolved inside the compiler (`newnorm.kl1`:656), so a stand-in module cannot be reached without patching PIMOS or rewriting the samples' calls (`binary_reverse_engineering.md` 1.4, "R8, the other four"). R8 is done*. |
| R9 | A period application (candidates in §6) | its published result. *Chosen 2026-11-26: MGTP/G (IFS No.22, `docs/nonlocal/ifs/solver-prover/pimos/MGTP/mgtp.tgz`, held, ICOT Free Software), the parallel Model Generation Theorem Prover in KL1 for PIMOS. Why this one: it is written for PIMOS itself (`:- public`, `:- with_macro pimos`), so it needs no adaptation; it is small (four files, 2,568 lines); its manual (`mgtp/manualE.tex`) prints the whole procedure on PIMOS's own tools (the compiler's `!attach clause clause_trans_o` preprocessor, the shell's `relink(hyper_o)`, the Listener's `hyper_o:do(N,^M)`), which exercises more of PIMOS than R8 did; and it prints checkable results: the N-Queens axioms, whose models are the N-Queens solutions (4 for N = 6, a known count), and a table of reduction counts for N = 6..10 (18,759 for N = 6 on MGTP/G/MERC), a number the model counts too. The other §6 candidates have no printed value to check against (the FGCS'92 PIM/m figures are times; Distributed Pool and Kappa-P need several nodes or a new host protocol). Done (2026-11-26) for MGTP/G/MERC on 6- and 8-Queens and MGTP/G/MERC/PF on 6-Queens, in lockstep on both models (APPS `mgtp_q6`, `mgtp_q8`, `mgtp_pf6`; `docs/binary_reverse_engineering.md` 1.4, "R9, MGTP/G"): the four files and the axioms are home files (the manual's 8-Queens as printed, `manualE.tex`:214-224, and the same cut to 6, OURS), and the manual's procedure is typed as printed. It needed one instruction case: `mark_element` on a list cell (Position 0 the car, 1 the cdr: PIMOS's own compiler emits it so, `library/compiler/body.kl1`:437-460), now on both models (`pimm.py`, `PimmVBox.bsv`, `lockstep_mklist.py`, proven discriminating on both). The answers: 4 models for 6-Queens and 92 for 8, each an N-Queens solution and all of them (checked against a brute-force solver); 21,497 reductions for N = 6 and 438,279 for 8 on MERC (the manual: 18,759 and 384,567), 11,048 for 6 on PF (10,949). Part of the difference is ours: our merger stub's runs count as reductions (3,801 of MERC 6's, 214 of PF 6's); without them 17,696 and 10,834. The rest has no source (the manual names no machine or version). The held PIMOS refuses the manual's `relink(hyper_o)` (`library/utility/relink.kl1` looks the atom up in the shell's package `pimos`; the module is `work::hyper_o`), and the qualified `relink(work::hyper_o)` resolves from `pimos`; neither is needed, the load of `mgtp` having linked `hyper_o`. Not patched. Open: whether the stubs' runs should count as reductions (a change of every row's resource accounting); 9- and 10-Queens (the manual's other columns, 1.9M and 9.6M reductions), not run*. |

R8 is "PIMOS running applications" in the plain sense and is the
target of this plan. R9 and everything in §7 are follow-ons.

## 3. Decisions for the owner

These change the shape of the work. The plan proceeds on the stated
default until overruled.

1. **A KL1-B machine is firmware-equivalent, not PIM/m hardware.**
   `plan.md`'s historical-accuracy rule says every module must trace to
   a PIM/m block diagram. The PIM/m processing element is a
   microprogrammed CISC (`PimPU`); the microcode that made it a KL1
   machine is lost. A Bluespec module that executes KL1-B directly is
   therefore a reconstruction of the *firmware's behaviour*, and must
   be labelled so everywhere. *Default: build it, as a separate,
   clearly labelled layer (`PimKL1B*`), and keep `PimPU` as the
   hardware-accurate element. Rewriting the runtime as microcode for
   `PimPU` is not planned unless the microcode is found.*
2. **One PE first.** The object set targets a pseudo-parallel single
   machine, and R1-R8 need only one. *Default: single PE; the mesh
   (already built: `PimMesh.bsv`) is joined in §7.*
3. **A software lockstep model as scaffold.** Finding out what the lost
   firmware did will take many boot attempts. A plain-software
   executable spec of the same machine (same state, same step
   boundaries), run in lockstep against the Bluesim model with a trace
   diff, makes each attempt seconds instead of minutes and gives the
   Bluespec an oracle. *Default: yes, in `pim/ref/`, labelled as
   scaffold; the Bluespec model stays the deliverable and every rung
   in §2 is claimed only on the Bluespec model. PDSS is the natural
   starting point for it.* *2026-11-20: PDSS builds and runs KL1 programs
   on the development machine (`ref/pdss/`, in `run_tests.sh`).* Bluesim steps/second
   is unmeasured; Phase 0 measures it and this decision is revisited
   with the number.
4. **How authentic the I/O is.** The real machine fetched files through
   a front-end processor (a PSI running SIMPOS) over SCSI; the patch
   set includes `fepsv`, `scsifep` and `tel`, and `pimos.conf` names a
   default FEP per task. *Default: a host-side FEP stand-in that speaks
   the documented protocol (`pimos/protocol/*.prt`, `src/server`,
   `src/vm/`) to the unmodified PIMOS, serving a directory of files;
   SIMPOS itself is out of scope.* **Changed 2026-11-23**: the owner
   asked in-session for SIMPOS and the PSI to be in the plan ("Do we
   have simpos in the plan?", then "Add psi to the plan too"). The
   stand-in stays the way to R5..R8; the real front end is section 9.

## 4. Phases

*`binary_reverse_engineering.md` (2026-11-20) answers what reverse
engineering the binary-only components takes: the IPL image decompiles
to KL1 (`asm/kl1decomp.py`), the `.sav` set matches the held (patched)
source by predicate set (`asm/savsrc.py`), the compiled ESP packages'
container is parsed (`asm/ptfdump.py`) with the KL0 opcodes unnamed,
and the firmware's own reverse assembler is held as compiled ESP.*

*`gap_analysis.md` (2026-11-20) is the measured inventory of what is
still missing against these phases, and the order to close it in. Its
main finding for this section: `ipl:boot/0` calls `shoen:execute/4`
at its first step, so R4 needs code objects, inter-module calls, a
minimal shoen and the front-end emulation, not only more
instructions.*

Order is by what boot executes, not by static frequency. Each phase
ends in a gate; do not start the next before the gate is observed.

### Phase 0 - Ground truth (no model changes)

1. **Firmware search.** *Done 2026-11-19: PDSS, VPIM and the psdpim
   binary found; Phase 2 takes the port branch, from PDSS. See
   `pimos_boot_requirements.md` §0.1.* Find anything that executes KL1-B: the PSI-UX
   pseudo-parallel system the PIMOS README says "is distributed as a
   part of the ICOT Free Software", PDSS, VPIM (the C runtime used for
   PIM/p, /c, /i), PSI microcode listings. Look in the IFS index via
   its mirror, the Museum TR/TM lists, bitsavers, and the KLIC
   distribution's own references. Fetch TR-373 and TM-1203 (already in
   the manifest's candidate list) and read them for the runtime's
   structure. **Outcome decides Phase 2's branch:** *port* a surviving
   runtime's semantics, or *reconstruct* from TR-246, TR-389, the
   manual's `e-builtin.tex`, the compiler (`instrtbl.kl1`, `mactbl.kl1`)
   and KLIC's runtime as a cross-check.
2. **Finish the decoder.** *Done 2026-11-19, see
   `pimos_boot_requirements.md`: the first suspect below was right,
   the second was not (those words are predicate heads).* Fix the three failing images. Classify the
   33 unknown opcode values: real 1994 additions (the commented-out
   `put_vector_2` family in `inst_tab.kl1` is the first suspect for
   `0x3a`-`0x3e`) or table/constant words misread as code (suspect for
   `0x02`-`0x07`, which sit where `switch_on_constant` and
   `hash_on_constant` tables would be).
3. **The `.kbn`.** *Done 2026-11-20 (`asm/kbn.py`,
   `pimos_boot_requirements.md` §0.3): load address `0xE0000000`, 20
   modules, every cell placed, the machine's data tags from
   `kbnheap.kl1`.* Base address, cell layout, entry point, and the real
   tag values, from `src/library/kbn/`, `pimm_ipl.sym`/`.ldb` and the
   bytes.
4. **Address units.** *Done 2026-11-20: one address is one cell;
   labels are `target - (here + 2)` in cells.* The assembler computes labels as
   `target - (here + 2)`; settle what unit that is in a loaded image
   (the open `savaddr.py` question).
5. **Runtime inventory.** *Done 2026-11-20 (`asm/inventory.py`): 245
   mnemonics once sub-functions are broken out; the IPL image alone
   uses 144, including shoen, priority and module-object instructions,
   so no boot stage runs on the bench model's level of machine.* From the census and the source: every
   built-in (`f_r_r`, `f_r_r_r`, `r4`-`r7` types), every instruction
   that touches goals, priorities, shoen, MRB marks, external modules,
   the console and SCSI. One table: name, count in the images, source
   of its semantics, status.
   *Name map against PDSS done 2026-11-20 (`asm/namemap.py`): 125 of
   197 have a one-to-one PDSS counterpart by name and register count;
   18, carrying 29% of uses, are PIM/m's implicit-position structure
   and constant instructions that PDSS splits per position or type;
   50 are absent. A PDSS port is a translation layer, not a
   renumbering.*
6. **What I/O boot needs.** *Instruction level done 2026-11-20: the
   IPL needs a console sink and `scsi_init`/`scsi_command`; the SCSI
   exchange itself is open until the IPL is disassembled (Phase 1).*
   Read `bios/boot/*.kl1`, `src/vm/*.kl1` and
   `pimos.conf` to list every device operation between power-on and the
   shell prompt.
7. **Measure Bluesim.** *Done 2026-11-20: about 14 million steps per
   second for the bench model; speed does not shape the plan.* Steps per second of the current model on an
   existing bench.

*Gate (R1):* all images decode with zero unexplained words;
`docs/pimos_boot_requirements.md` holds items 2-6 with counts.

### Phase 1 - The machine's foundation

Rebuild the KL1-B layer on the binaries' own conventions, in the
stage/box structure the repository asks of Bluespec processors:

- the real tagged word and tag values;
- relative labels and real address units;
- memory behind a request/response interface, sized for the images
  (the kernel set alone is 408 KB of 16-bit words);
- goal records, the prioritised ready queue, `enqueue_goal`/`execute`/
  `proceed`, replacing the 8-entry queue and the choice-point stand-in
  with KL1 commit semantics (`try_me_else`/`otherwise`/`suspend`);
- full dereference chains;
- a loader path: `.sav` -> linked memory image (atom table, predicate
  table, module references), produced on the host for now;
- fetch/decode, execute, and the multi-cycle units (unifier, structure
  builder, arithmetic) as separate modules; the software lockstep model
  alongside (decision 3).

The 26 existing benches are ported to the new conventions and stay
green; their injection records are re-observed, not copied.

*Gate (R2):* a real predicate from a PIMOS module runs and returns the
right answer. *Amended 2026-11-20:* first from the IPL image, which is
already linked (`jis_to_ascii:convert_element/2`, then
`convert_loop/4`, then `convert/2`; source `bios/boot/jtoa.kl1`), with
PDSS running the same source as the answer oracle; the `.sav` loader
follows. *2026-11-20: `convert_element/2` runs from the image on the
host reference model (`ref/pimm/`) and agrees with its source on all
65,536 keys. Not R2: R2 is claimed on the Bluespec model only. PDSS
cannot be the oracle for this predicate, because its `#"X"` is ASCII
where PIMOS's is 16-bit JIS; the oracle is the source text.*
*Later the same day: **R2's first step is met on Bluespec.** The new
core (`bsv/Pimm*.bsv`: memory, data box, hash box, fetch and execute
stages) runs `convert_element/2` from the image for every 16-bit key,
an atom and an unbound argument, and its trace is identical, line for
line (2,015,622 lines), to the reference model's, which agrees with the
source (`bsv/run_pimm_lockstep.sh`). Still owed for R2 proper:
`convert_loop/4` and `convert/2` on Bluespec, and a predicate loaded
from a `.sav`. Goal records, the ready queue and hooks are now memory
cells in both models, and suspension and wake-up are in lockstep.*
*Then: **the whole module runs on Bluespec.** `convert/2`, through
`convert_loop/4` and `convert_element/2`, from the image, turns 16-bit
strings into the 8-bit strings its source gives (full-width
"PIMOS 3.6" among them), in lockstep with the reference model
(`ref/pimm/lockstep_conv.py`). That is the amended R2 gate for the IPL
image; what R2 still owes is a predicate loaded from a `.sav`.*
*2026-11-23: **R2 is met as written.** `hasher:hash/3`
(`pimm_patch_hash360E.sav`; source `src/utility/pool/hash.kl1`) is
loaded by the IPL's own `load_file/9`, reader, checksum and atom
table, and then run from the module object in the heap on both
models (`ref/pimm/lockstep_run.py`); its answers for integers, an
atom, a string, a list and a vector are those the KL1 source gives
(for the atom and the string the source says `builtin:hash`, whose
function here is PDSS's, not known to be PIM/m's).
The test stands in for the file's buffers and starts the goal
itself: the IPL's linker (`ipl_link_table`) and a call between
loaded modules are not run yet.*
*The same day, towards R4: `ipl_loader:load/4` runs whole on both
models for a list of ONE file (`ref/pimm/lockstep_link.py`): the
console is given "IPL loading", the file's name and "Link Modules
...", and the IPL's linker answers `abnormal` with "Undefined Module
Found" and the module the file calls and does not hold. R4 itself
needs the list in `pimos.ipl`; a second file of 41,359 words was
tried on the reference model alone and needs 1.29 M cells (about 31
a file word, 0.9 M of them goal and suspension records never reused);
the unification of two vectors it also needs is in
(`lockstep_unif.py`), and so is the memory (2^27 cells): that file
loads and links on both models (`lockstep_link.py` part 2).
On the reference model alone, 2026-11-23, the twenty files of the
held `pimos.ipl`, in its order, load and link NORMALLY (73 M cells,
fifteen minutes); `predicate_to_code` then gives the code of
`pim:go/4` and the answer is `normal(Atoms, Modules, Comments, Code)`:
10,032 atoms, 480 modules; eight modules are in two files and each
ends as its later file's (`ref/pimm/longrun_ipl.py --reference`).
`top:go_pimos1/2` applies that code (`apply`, `lockstep_apply.py`).
On BOTH models the twenty-file load and link agree for
444,335,847 trace lines (`bsv/run_pimm_longrun.sh`, re-run 2026-12-02 under the firmware's merger; 448,194,526 on 2026-11-24 under the stand-in merger rule, every check passing; 447,739,516 on 2026-11-23 before the merger timing change, which moved the count): R4 on the
Bluespec core. On the reference model alone `pim:go/4` then gives the
console "PIMOS V 3.600 20-May-93" (R5's banner line; started by the
bench outside any shoen, with an unbound BootInfo:
`longrun_ipl.py --reference --go`) and stops at `scsi_where`.
*Later, 2026-11-23 (rung S0, `docs/scsi_plan.md`): BootInfo made by the
IPL's own `make_boot_info/1`, the FEP device attached (`--go --fep`):
12,912 instructions, the kernel's bus scan done (TEST UNIT READY and
INQUIRY to unit 7, TEST UNIT READY to 5..0, answered as `fep.py`
says), the console still the banner alone; the stop is R6's way:
`enqueue_goal_to_processor` with an unbound processor
(`scsi_manager:check_lpid_pool/7`, `Goal@node(Cluster)`, Cluster not
yet given by its pool), `docs/binary_reverse_engineering.md` 1.4.*
*2026-11-24: that goal waits for the number (from VPIM); seven more
stops passed (1.4's table): 23,348 instructions, the syslog's
`append_open` the first FEP message, the stop `jump`.  Then (a fresh
cache) six more: 65,482 instructions, the timer device made, the stop
`subtract_bignum` on a bignum our clock at 0 made.  Then, the clock
advancing (one tick every 423 instructions), seven more: 92,797
instructions, the stop `fep_attributes` (240), whose values only the
FEP has.  Then the login and the shell (2026-11-24, following
`docs/fep_services.md` §6 and §7): `fep.py` answers 240 (Dir `">"`),
the `pimos:` files from the held object, the string-I/O devices of
the login service, the window calls, and holds the server's `io(1)`
and the window's `getl`; `longrun_ipl.py` gives the device its
scripted event (the login of §7.5) when PIMOS idles; eleven more
instructions on both models (`lockstep_login.py`,
`lockstep_shoen3.py`, `lockstep_alt.py`). 8,587,072 instructions
with the login ID 0 (P-f3, 2026-11-24; 8,587,092 with the ID 1, 8,586,110 before the merger timing change of 2026-11-24):
the local login service starts, the tcpip one is refused, the login
`pimos` (user `pmpsi`) is accepted, the window `PIMOS CONSOLE` is
made and the shell writes `Shell>> ` to it; the run ends with its
`getl` held, 1,220 goals waiting (1.4): R5's console lines and the first half of
R6. A typed `shutdown` then `yes` runs to `PIMOS END********`, and
`cat <= file("pimos:pimos.groups")` shows the file (2026-11-24; 1.4,
"A command typed"): R6's second half on the reference model.*
The linker reports ONE
undefined module, the first it meets: a normal link needs every
module the files name.*

### Phase 2 - The runtime

The port branch: semantics from PDSS's C (VPIM for what PDSS lacks),
mapped by name onto the PIM/m table, with the PIMOS binaries deciding
wherever the dialects differ. In dependency order:

1. suspension and resumption (`wait`, `suspend`, hooking goals on
   variables, waking on bind) - *gate R3*;
2. structures: vectors, strings, structured constants, the
   `put_/write_/collect_` families and the MRB (`*_marked_*`) forms
   with reuse (`put_reused_structure`, `collect_*`);
3. the built-ins, in the order the boot trace hits them;
4. `save`/`restore`, `execute_external`/`enqueue_goal_external` and
   module linkage;
5. shoen, priorities and exceptions (the IPL starts PIMOS "at priority
   4050"); the shoen's first stage (`create_shoen`, `start_shoen`,
   termination) is on both models, `ref/pimm/lockstep_shoen.py`, and
   its second (`shoen_statistics`, `remove_shoen`, the image's monitors
   to `Shut = shut`), `ref/pimm/lockstep_shoen2.py`, and its third
   (a reduction failure and `raise` reported as `exception(..)` to the
   innermost shoen whose mask accepts, the handler's NewCode/NewArgv
   run as the replacing goal; `stop_shoen`, start after stop,
   `abort_shoen`; `current_processor`), `ref/pimm/lockstep_shoen3.py`;
   resource limits (R7L, 2026-11-25: `add_shoen_resource`,
   `allow_shoen_resource_report`, `resource_low` on both models: a
   shoen starts with none, VPIM `_INIT_SHOEN_RESOURCE` 0; each run
   takes twice its reductions from the shoen and every one above it,
   manual e-shoen.tex:42; a goal taken with none left parks and,
   once until allowed again, reports `resource_low`; the threshold,
   none left, is OURS, VPIM's being one supply unit; `pimm_semantics.md`
   "Shoen", `lockstep_shoen*.py`), while profiling and the
   unification failure are not;
6. garbage collection - only when a run exhausts memory; until then
   size memory to avoid it and record that. (2026-11-25, R7G: a
   copying collector when `collect_garbage` asks, on the reference,
   `ref/pimm/pimm_gc.py`, and on the core, `bsv/PimmGcBox.bsv`, in
   lockstep (APPS `gc`, `gc_listener`). R7G stages 5 and 6: a
   collection when the heap reaches its limit, and every root moved,
   on both models in lockstep, APPS `*_limit`, `ts_short`,
   `ts_heap_full`; not modelled: MRB reclamation and the free pools.)

Each item gets directed benches with observed injections, and a
predicate-level test against real PIMOS code.

*Gate:* the kernel's initialisation predicate runs to its first device
request.

### Phase 3 - Boot

1. Console (`display_console`) to the testbench's stdout.
2. The loader path the IPL itself uses, in two tiers as before:
   (A) modules preloaded into memory, IPL entered after the fetch;
   (B) the IPL fetches them through the SCSI/FEP interface.
3. The FEP stand-in (decision 4): enough of the protocol for the boot
   file service.

*Gates:* R4, then R5.

### Phase 4 - A usable PIMOS

*(What the FEP must answer from the banner to a shell, sourced from PIMOS: `docs/fep_services.md`.)*

1. The rest of the FEP services: login, files, the window/terminal the
   shell wants (`pimos.logins`, `login.com`, `shell.com`).
2. Whatever the shell, the servers and the library hit next in the
   trace.
3. GC, if not already forced.

*Gates:* R6, then R7.

### Phase 5 - Applications

Compile and run the `pkl1` samples under PIMOS on the model; compare
with KLIC 2.002. *Gate:* R8. Then one period application (R9).

## 5. Named unknowns

*Literature search, 2026-11-20 (`literature_gaps.md`): what is in print
and on the ICOT mirrors for each unknown below, for PIM/m and the other
PIMs, with a table of where our invented runtime layouts disagree with
the documented siblings. Two leads change the plan's options: the
64-bit microinstruction field layout is published (TR-733 fig. 4), so
the Pseudo PIM/m firmware we hold (`pimm.MEkbn`) may be readable, and
with it the machine's real goal-record, suspension and GC layouts;
and `psdpim`'s `PIMM.PARAM` and `boot.init` give the firmware's memory
map and the boot sequence (clear, init, impl, patch, ipl, start).
Neither binary has been decoded.*

*Same day, first reading (`pseudo_pimm_firmware.md`,
`asm/psdpim.py --check`): the firmware file's head is the decode
table, one entry per opcode, agreeing with `kl1_encoding.md` in both
directions; `wait_different_value` and `scsi_transfer` are not in the
firmware; the console text gives the field order of the shoen record
(24), the foster-parent record (14), and the import/export entries (the multiple
suspension record's menu offers `prev`, `next`, `goal`, `rival`, not
established as fields). `scsi_transfer`, used once in the object set,
is the only instruction PIMOS uses that this firmware lacks. A second
pass (`pseudo_pimm_microcode.md`, `asm/mekbn.py --check`) found where
each microinstruction is and which decode-entry bits are its address,
so the goal, suspension and scheduling routines can now be located;
none has been read.*

*A third pass, same day (`pseudo_pimm_microcode.md` sections 7-13):
the branch kinds (jump, call, return, end of instruction, short
relative) and two register-select fields are verified, and `suspend`
is seen to allocate first through a `HOOK`-stamping allocator and the
multiple-waiter code from a 4-cell allocator with `HOOK`, `DREF` and
`MHOOK` stamps. The record layouts were NOT recovered: the memory
datapath fields (where a read or write takes its address and data)
are not worked out, and that is the next step.*

*A fourth pass, 2026-11-20 (`pseudo_pimm_microcode.md` sections
14-20): the memory datapath is settled (read strobe, write strobe,
address step, the work registers, write timing), verified on held-out
code in both images. The multiple-suspension record's four fields and
their tags are read: `{DREF, variable}`, a next-waiter link, `{HOOK,
goal record}`, `{MHOOK, next record of the same goal}`; their cell
order (prev, next, goal, rival, as the console menu has it) depends on
one addressing rule that is supported but not verified. The goal
record is only partly read (16 cells is an inference; arity, priority
and the goal stack entry table not recovered). Next: verify that
addressing rule on a layout known from elsewhere.*

| Unknown | Resolved in |
|---|---|
| Does any KL1-B firmware or emulator survive? | resolved: PDSS (C source, sibling dialect), VPIM (PSL source), psdpim (the real firmware, binary) |
| How far the PIM/m dialect differs from PDSS's, instruction by instruction | by name: done (`asm/namemap.py`); by operand order and behaviour: Phase 1, from the eight IPL modules that have source |
| `.kbn` base address, layout, entry | resolved (Phase 0.3): in the file's header; `asm/kbn.py` |
| The machine's tag values, including unbound, reference and hook | resolved: `debugger/inspector/tagtbl.kl1` names 59 tags; the meaning of the low `o`/`x` bit is inferred (MRB) |
| The 33 opcode values absent from the 1992 table | resolved: 13 real quick forms; the rest were predicate-head and float words |
| Label address units | resolved (Phase 0.4): cells; `target - (here + 2)` |
| Why `library`, `macro`, `patch_macro` do not parse | resolved: tagged float constants in the GC area |
| The built-ins' exact behaviour where the manual is silent | Phase 2, by trace against PIMOS's own use of them |
| Bluesim throughput, and so the wall-clock cost of a boot | measured (Phase 0.7): about 14 million steps/s for the bench model |
| How much of the FEP protocol the boot and shell need | Phase 0.6 |
| Whether the IPL image expects state left by the PSI's own loader | Phase 3 |

## 6. Acquisition list

- KL1-B firmware or emulators: acquired 2026-11-19 (`pdss`, `vpim`,
  `psdpim`). Still wanted: any PSI-III emulator or microcode listing.
- TR-373 "KL1 no jitsugen houshiki to heiretsu OS no kijutsu" and
  TM-1203 "KL1 ni yoru PIMOS no jitsugen ni tsuite" (URLs in
  `nonlocal/MANIFEST.md` §3). *Held since 2026-11-20:
  `nonlocal/lit/trtm/tr0373.pdf`, `tm1203.pdf` (`LIT_MANIFEST.md`;
  note 2026-11-23).*
- `pimosman.ps.Z` (the typeset manual; we hold only the LaTeX).
  *`icot_software_survey.md` (2026-11-20) found it on the AIST mirror,
  with the PIMOS 1.5 and 3.0 manuals, the primer and the ESP manuals;
  that survey is the full inventory of ICOT software held, public and
  lost, and its section 5 is the acquisition list. Not fetched yet.*
  *Corrected 2026-11-23: all of these were fetched as data on
  2026-11-20 with the whole IFS tree, `nonlocal/ifs/symbolic-proc/pim-psi/pimosman.ps.Z`,
  `nonlocal/ifs/manuals/pimos/`, `nonlocal/ifs/manuals/esp/`
  (`nonlocal/IFS_MANIFEST.md`).*
- Multi-PSI KL1 implementation reports (the distributed
  implementation, export/import tables, weighted reference counts) for
  §7.
- Database software as an R9 candidate: `icot_databases.md` (a survey,
  2026-11-20) covers how ICOT did databases and what survives. The
  nearest candidates, in its order of feasibility: PIMOS pools (already
  in PIMOS), Distributed Pool (IFS, 10,947 lines of KL1, needs several
  nodes and no I/O), then Kappa-P (IFS, 151,683 lines of KL1) on one
  node with pages kept by the front end, which needs a host shim for an
  8-operation page-file protocol and the PIMOS KL1 compiler, since it
  ships as source for PIMOS 3.4/3.45. Not fetched; nothing tried.
  *(Note 2026-11-23: now held as data, nothing tried:
  `nonlocal/ifs/symbolic-proc/klic-apps/d-pool/dpool_pimos.tgz`,
  `nonlocal/ifs/kbms-clp/pimos/kappa-p.tar.Z`.)*
- Period KL1 applications for R9: the benchmarks the FGCS'92 PIM/m
  paper reports, and the IFS KL1 programs (theorem provers, puzzle
  and search benchmarks) once the IFS index is reachable.

## 7. After R8

- Multiple PEs: goal distribution (`@node` pragmas), inter-PE messages
  over the existing mesh, distributed unification and the export
  tables. Needs its own firmware evidence. *2026-11-26: the evidence
  survey, the rungs M1..M7 and their oracles are `multi_pe.md`. In
  brief: the PIM/m firmware's message bytes are lost; the held Pseudo
  PIM/m archive is configured as a multi-PE (Pseudo Multi-PSI) system,
  an 8 x 4 PE grid with one PE in use, and its console names the 26
  message kinds with their codes (VPIM's numbering); PIMOS's tag table
  holds VPIM's exported-variable and external-cell tags; `@node` is
  the one instruction 23:65; the oracles are PIMOS's own `seqgc` and
  `gc` commands and the primer's `sample9`. M1 is reached on the
  reference model (`ref/pimm/pimm_pe.py`, `m1_gc.py`, `multi_pe.md`
  §5); the core stays one PE until M7. M2-M6 followed on the reference
  the same day; M6 is MGTP/N's model-distributed prover (IFS No. 91)
  run from the prompt on 1, 2, 5 and 6 PEs, `unsat` on every one as
  its INSTALL.j prints for five worker nodes (`m6_mgtpn.py`, a long
  runner; Ncalc and Delta depend on the schedule).*
- The IFS applications. *2026-11-26: every held IFS application for
  PIMOS run on the reference model by its own documentation and sorted
  (`ifs_apps.md`; `ref/pimm/ifs_sweep.py`, `ifs_rows.py`, the outcome
  table pinned and checked in `run_tests.sh`). 46 applications: none
  matches its printed result (MGTP/G runs and differs, R9's count), 10
  stop, 2 stop at float, laputa and 10 of the 23 NEEDS-SIMPOS were still
  compiling at their budget, 7 need another host. The ranking of first
  stops: `set_constant` (the integer 32768 as a goal's argument, an
  instruction the model lacks) blocks 14, reached by every take typed at
  the Listener; float 5 first and 8 in all; `wait_value on a structure`
  5 in all; a second PE (`enqueue_goal_to_processor`) 3; `wait_value` of
  a variable with itself 3. All 16 held objects no other row loads
  load; mendels' KL1 half runs to its prompt, the first SIMPOS
  demonstration candidate. That sweep ran before the floating-point
  merge, which added `set_constant` (23:10) and the float built-ins.
  2026-11-27, the rerun on master bc9a6dd3: both stops are gone (no row
  stops at set_constant or float). 8 stop, 0 at float, 4 spend their
  budget (laputa, ppss, colodex, rodin), 2 run with no oracle (objects;
  multialign, whose take now loads `pia_s2.exe`), 2 differ (MGTP/G, as
  before), 23 NEEDS-SIMPOS (16 still compiling), 7 another host; 20
  undetermined in all, from 11. First stops now: `wait_value on a
  structure` 5 (ldlib, dulcinea, consort, desq, kappa_p), a second PE 2
  first and 4 in all (mmi joins mgtp_n, H9-07, multialign), then one
  each, among them `get_heap_size` on the one-PE reference (H9-07),
  the runner's 50M-cell heap limit (rodin's take typed out), a
  Listener syntax error on GDCC's documented query, editalign's FEP
  socket. Not yet built.
  2026-11-27, later: `wait_value` on a module, a code or a shoen's
  handle (VPIM `klb_equal`, `f_EqualStruct`) and `get_heap_size` on
  one PE built (`ref_wait_value.py`); the ten rows pinned there rerun
  and merged (`--summary --update`). Met as a module against 0 or an
  atom at a macro file's load. Next stops: ldlib a variable with
  itself, dulcinea a goal failure inside a shoen, consort and desq the
  FEP pathname (221) on a written file, kappa_p its budget, h907_nseq
  `set_heap_alert`. Counts unchanged (STOPS 8, NEEDS-SIMPOS 23); first
  stops now four tied at 2 (`ifs_apps.md` 4).
  2026-11-27, later still: `wait_value` of a variable with itself
  waits (VPIM `klb_equal`), `@node` on the one-PE reference makes the
  goal here (PDSS, KLIC on one node; a declared difference from PIM/m's
  range_overflow, kept on `pimm_pe.py`), and `set_heap_alert` (VPIM
  `kblt_b_set_heap_alert`) built (`ref_node_alert.py`); the eleven rows
  pinned there rerun and merged. Next: H9-07's four rows
  `enqueue_goal_with_priority` of 12 arguments, mmi the guard `list`,
  ldlib a syntax error on `misc.kl1`, mssd a float built-in waiting
  with no stub; mgtp_n, multialign_run, aya+alt their budgets. STOPS 7,
  BUDGET 5; first stops now two tied at 2, then one each.
  2026-11-27, last: `enqueue_goal_with_priority` of more than 11
  arguments spread as `enqueue_goal`'s (PIMOS compiler `newnorm.kl1`
  907-909), the guard `list`, and a failed body unification inside a
  shoen reported as `unification_failure` (`ref_prio_list.py`); the
  shoen failure of cohlex and dulcinea was the runner's directory
  service (no root `>`, which the shell's wildcard expansion walks
  from), and the runner now serves the root and the way down, 237
  with a wildcard, versioned opens, `..` and 221 on a written file
  (`services_check`). The twelve rows rerun and merged: the H9-07
  rows, dulcinea, cohlex, consort and desq now spend their budgets;
  mmi meets `enqueue_goal_to_processor` of 13 arguments with the node
  unbound. STOPS 5, BUDGET 7; every first stop now one each.*
- Timing: only where a published figure exists (`plan.md` evidence
  gate 4).
- FPGA: memory budget for the images on the ULX3S, and the SD card as
  the block device.

## 9. The PSI and SIMPOS (added 2026-11-23, at the owner's request)

On the real installation the machine beside PIM/m was a PSI running
SIMPOS: it was the console processor (clear, init, load microcode,
IPL, start) and the front-end processor that served files, windows,
timers, string I/O and sockets to PIMOS over SCSI. The plan above
replaces it with a host-side stand-in (decision 4; `ref/pimm/fep.py`
is its first piece). This section is the plan for the real thing, and
since the owner's statement of the goal (section 2) it is part of
what done means, not an optional extra. It does not block R1..R8,
and it is a different machine: the PSI executes
KL0, not KL1-B. By the repository's scope rule the work belongs in a
sibling directory of its own (`psi/`) once it starts; until then this
section and `docs/` hold the research.

**What is held** (all binary; `icot_software_survey.md` items 1, 3,
9, 10, 17 and `binary_reverse_engineering.md` 4 and 5):

- `PMPSI.DIR/syspsi`: a PSI-III control store, 32,768 x 64-bit words,
  the KL0/SIMPOS microcode; `sysidat`, the KL0 decode table (read);
  `sysinit`, not characterised.
- `pimm.MEkbn`: the Pseudo PIM/m KL1 firmware as PSI-III microcode.
- `pimmcsp.ptf` (281 ESP classes), `pimfep.ptf`, `pimscsi.ptf`:
  the console and front-end software, compiled ESP built against
  SIMPOS; their calls into `simpos##...` classes dangle.
- `paragraph.ptf` with its ESP source: the known plaintext for the
  compiled-ESP format.
- SIMPOS fonts and an icon.

**What is not held, and was not found:** SIMPOS itself (source or
binary), the ESP compiler and runtime, any KL0 firmware source, a
PSI hardware description at the level of the microinstruction, a PSI
emulator.

**Rungs** (each observable, as section 2's are):

| Rung | What is seen | Needs |
|---|---|---|
| P0 | An acquisition report: what of SIMPOS, ESP, the PSI-II/III hardware manuals and KL0 exists anywhere, with terms | a search (started 2026-11-23); nothing else |
| P1 | The PSI-III microinstruction format read from `syspsi`: fields, sequencing, the decode through `sysidat`, checked against whatever hardware description P0 finds | P0's hardware papers; the control store |
| P2 | A PSI-III datapath model that runs the held microcode from its entry far enough to decode KL0 instructions | P1 |
| P3 | Compiled ESP (`.ptf`) loaded and one method of a held class run, `paragraph`'s source as the oracle | P2, the `.ptf` format (`binary_reverse_engineering.md` 4) |
| P4 | SIMPOS boots | **SIMPOS itself, which is not held.** Without it this rung cannot be reached and P5 falls back to stubs of the SIMPOS classes the FEP calls, labelled OURS |
| P5 | The held `pimfep.ptf` serves the PIM/m model's SCSI link in place of `fep.py`, and `pimmcsp.ptf` performs the boot | P3, and P4 or its stubs; the SCSI device interface on the core |

**The gate is P0.** If no SIMPOS is found, P4 becomes a
reconstruction: the SIMPOS classes the held console and front-end
software call are rebuilt from the SIMPOS and ESP documentation P0
finds, each labelled a reconstruction with its source, starting with
the ones `pimfep.ptf` and `pimmcsp.ptf` name; the document lists
which classes are ICOT's code and which are rebuilt. If a PSI-II (not III)
artifact is all that is found, the microcode held here does not run
on it.

**P5 split into P5a and P5b (owner, 2026-12-01: "Make it a milestone.
The goal is to get everything working.").** Done for pim/ stays the
whole environment: every held program running, ICOT's own code
wherever it is held, stand-ins only where nothing is held.

- **P5a, the held front end serves PIMOS.** `pimfep.ptf` / `pimscsi.ptf`
  on `psi/kl0.py` answer PIMOS on `ref/pimm/pimm.py` (in progress: the
  boot route, login and the MENDELS runs go through the held
  `pimos_scsi_front_end`; `fep_bridge.py` is OURS wiring only). Measure:
  `kl0.py census --fep` methods succeeding, and every FEP service PIMOS
  uses answered by held code, not by a stand-in.
- **P5b, the held console processor boots the machine.** Today the boot
  is OURS: `ref/pu/u3e_ipl.py` (`ipl_loader:load/4`) and pimm.py's own
  loader place the IPL image. P5b replaces them with ICOT's
  `pimmcsp.ptf` (281 classes; `csp_boot_menu`, `csp_micro_loader`,
  `csp_ipl`, ...) run on kl0.py. Steps, each its own commit:
  1. *Census.* Every `pimmcsp` method run as `census --fep` does
     (a `--csp` mode), ranked by what refuses: unnamed opcodes, SIMPOS
     classes (`required/ptf_class_refs.tsv`), the machine interface.
  2. *The boundary.* Read from the held code where the CSP touches the
     machine (control-store writes, memory writes, register reads such
     as `register_halt`, start/stop), cite each call, and write the
     interface as a model in front of ref/pu and pimm.py. Pseudo-PE
     classes (`pseudo_memory`, `pseudo_pe_process`) are read first:
     whether they are the CSP's view of the PSI-III or a simulation is
     to be decided from the code, not assumed.
  3. *impl.* `pseudo_csp_pes impl/3` -> `load_kl0/2` loads `pimm.MEkbn`
     into the PE's code area as memory (blt 83 writes; on the pseudo
     machine `load_wcs` is a no-op, see the 2026-12-02 note below); the
     words it writes equal the file's, image 2 at the place
     `asm/mekbn.py` gives, word for word.
  4. *ipl.* `csp_micro_loader load_kl1/2` (not `csp_ipl`, which loads the
     CSP's own classes) loads `pimm_ipl.kbn` and `.sym` and puts `ihp`,
     `stadr`, `bmadr`; the memory and registers it writes equal what
     `u3e_ipl.py`'s loader places, word for word.
     Any difference is the CSP's authority, not ours: the OURS loader is
     corrected or retired, and kept only as a checker.
  5. *start.* The CSP starts the machine and the U3e run proceeds from
     the CSP-built state with the same pins. `patch` is run if
     `pimm_patch.com` is found (it is named by `boot.init` and not held;
     until then the step is recorded as skipped, never stood in).
  6. *Inspectors.* `csp_goal_record_inspector`, `csp_susp_record_inspector`
     and `csp_shoen_traverse` read the firmware's records on a pinned
     run; their output is an oracle for the record layouts (the merger
     record, goal records) that are INFERENCE today.
  Done: the boot menu's commands (clear, init, impl, ipl, start) run as
  held code from power-on to PIMOS's first FEP packet, with SIMPOS
  stand-ins labelled and listed, and the OURS loader no longer on the
  boot path. Track in `ref/pu/STATE.md` once step 1 lands.
  *2026-12-02: steps 1 and 2 done, `simpos/csp_boundary.md`
  (`psi/csp_scan.py`, pinned by `psi/test_csp.py`). Read from the held
  code, three premises above change: the pseudo PEs are SIMPOS processes
  on the CSP's own PSI-III (a view, not a simulation); in the pseudo
  machine `impl` writes no control store (`pseudo_mpc load_wcs/6` is a
  no-op) but loads `pimm.MEkbn` into the PE's code area as memory
  (`load_kl0/2`, blt 83); and `ipl` is `csp_micro_loader load_kl1/2`,
  while `csp_ipl` loads the CSP's own classes. Steps 3 and 4's oracles are
  restated there (§7).*
  *2026-12-02: step 3 done (`simpos/csp_boundary.md` §8,
  `psi/csp_impl.py` on the model `psi/csp_machine.py`, pinned by
  `psi/test_csp_impl.py`): the held `impl/1` runs from the boot command
  and loads `pimm.MEkbn` into PE 0's memory, 100,864 words at 0x4200
  EQUAL to the file and image 2 equal to `asm/mekbn.py`; OURS wiring
  stands in for the main program's creator, the PE-state window and the
  pseudo PE processes' `pe_number_table`. Next (step 4): init's
  PIMM.PARAM reader (radix integers), then the pseudo PE processes
  (`pseudo_multi_psi create/8`), then `load_kl1/2`.*
  *2026-12-02: step 4 done to its oracle (`simpos/csp_boundary.md` §9,
  `psi/csp_ipl.py`, pinned by `psi/test_csp_ipl.py`): the held `ipl/1`
  runs from the boot command; `load_kl1/2` opens `pimos:pimm_ipl.kbn`
  through SIMPOS `binary_file` (models), sets the code area's top
  (blt c4/c1, a modelled memory-manager request) and writes 18,303
  words: the image's 18,300 EQUAL to `ref/pu/u3e_ipl.py`'s loader, and
  `bmadr`, `ihp`, `stadr` as the file header gives them. First
  differing word: `ihp` (a000004a), the CSP's {REF, e000477c} (the
  image's end) against u3e's OURS {INT, e000c7cc} (pimm.py's heap
  pointer); u3e places neither `stadr` nor `bmadr`, and 903 cells of its
  own stubs where the CSP's heap starts. The `.sym` is named, not read.
  init now reads PIMM.PARAM (radix integers, infix `:`, PRINTED in the
  ESP manual) and stops at blt 91 (SYSREG) in `set_kl1_heap_limit/2`.
  Next (step 5): the system register and the pseudo PE processes
  (`pseudo_multi_psi create/8`), so init and `boot/1` run whole; then
  `start` from the CSP-built state.*
  *2026-12-02: step 4's correction done (`ref/pu/readme/u3e.md` "The
  CSP-built start"): `u3e_ipl.py` writes the CSP's bmadr, ihp and stadr
  (tags included) and the boot's heap-top routine reads ihp from them;
  pimm.py's stubs are no longer in ref/pu's memory and pimm.py's heap
  (the bench goal, OURS) moved to load + 100000, above the firmware's.
  The same pins (347 of 1,157, STOP 349); test_csp_ipl: no differing
  word, 506 u3e-only cells (the bench goal). The OURS loader is now the
  checker the step asked for; the bench goal stays the stand-in for
  ipl:boot0 until `start` runs the IPL's own boot.*
  *2026-12-02: step 5 begun (`simpos/csp_boundary.md` §10). blt 91
  system register 4 is modelled (meaning HELD-SOURCE, IFS gc_checker.esp:
  memory in pages; value 64 Mw INFERENCE), so init and boot/1 pass
  `set_kl1_heap_limit/2` and stop at `write_kl1_heap_limit/3` on
  `pseudo_multi_psi`'s unset slots (`test_csp_impl.py`). `pseudo_multi_psi
  create/8` runs as held code (`psi/csp_pmp.py`, `test_csp_pmp.py`) up to
  `activate/1`'s `set_start_code/2`, which reads physical word 5: the base
  of the per-context PCB/EPCB/ACB/start-code blocks (HELD-SOURCE cells),
  whose value no held source gives. That value is the open decision, and
  until it is made the OURS `pe_number_table` stays. `csp_pe_state
  create/3` fails because `font:kanji_16.font` is not held.*
  *2026-12-03: step 5 continued (`simpos/csp_boundary.md` §11), on the
  owner's two decisions. Word 5: the held firmware was searched first
  (`psi/csp_pmp.py --word5`): syspsi reads it in 40 words, from the PCB
  (blt 90) and EPCB entries, chgPROC, TRAP, the area registers and the
  collector, so the per-context blocks are the firmware's (role
  confirmed); no held word writes it, so its value is OURS, 0x8000, with
  kl0's PCB aliased onto each block's first 32 words. `pseudo_multi_psi
  create/8` then runs whole and is part of `csp_impl.build()`: the OURS
  `pe_number_table` is retired (the held table maps PE 0 to context 1;
  impl and ipl unchanged, EQUAL). init runs whole (90 writes; its
  parameter cells equal `ref/pu/u3_goals.PARAM_PLAIN` but for the
  console break table, written at (10 : 70..97), and a0 = 1), and boot/1
  runs clear, init, impl, the patch step (no file), ipl, and stops at
  `$version` on blt 78 (WCS 6800..7fff, not modelled). kanji_16.font is
  MENDELS's OURS substitute, imported; csp_pe_state create/3 then stops at
  `library get_predicates/4`.*
  *2026-12-06: step 5, the goal packet into the PE (`ref/pu/readme/u3e.md`
  "the goal packet into the PE"). `start(pimos, 200)` runs to the CSP's
  wait (`stream_set get/2`) once `process alive/1` is stood in; the held
  `send_to_PE/2` writes the goal and read packets into PE 0's network
  buffer (`psi/csp_after_start.py`); the firmware's receive routine is
  46eb (`ref/pu/u3e_packet.py`), which stops on START's network set-up
  (20a9-20c0, not run in u3e) before it reads the packet. stadr's reader
  is `execute_first_predicate` (2032). The u3e pins do not move.*

## 10. The other PIM machines (added 2026-11-23, third in order)

After PIM/m and the PSI: the other machines of the family, PIM/p,
PIM/c, PIM/i and PIM/k, and Multi-PSI (built from PSI-II
processors). Each would be its own sibling directory when its turn
comes. What is held and documented for each, and what has not been
searched for, is in `environment_audit.md` (area L). Two things
already held bear on them: VPIM (a PIM-family runtime, `vpim.tar.Z`)
and the PIMOS source tree, which carries per-machine variants; the
`INSTALL` of the held 3.6 objects names "Pseudo Multi-PSI" beside
"Pseudo PIM/M". The audit's searches reported on 2026-11-26:
`other_pims.md` gives the per-machine tables and verdicts. Multi-PSI/V2
ranks first. At the KL1-B and system level it is PIM/m with a mesh
network and a network-attached FEP, and PIMOS 3.6 can be rebuilt for it
with three configuration switches changed. Its rungs, MP0..MP6, are in
that document's §4. *2026-11-26: MP1(a) done and MP1(b) not (Multi-PSI
set aside by the owner). The held compiler on the model rebuilt 23 of 25
PIMOS 3.6 files, 20 of them equal to the held code but for the header
and orders (`ref/pimm/mp1_rebuild.py`, `other_pims.md` §4).* PIM/p,
PIM/i, PIM/c and PIM/k follow in that order.
Each is a reconstruction (OURS) gated on the lost VPIM toolchain.

## 8. What stops now

The one-opcode-per-commit loop on the current `PimKL1B.bsv`. Its
benches stay in the suite; no further instructions are added to that
module except to support a Phase 0 measurement.

## 11. SCSI

The plan for the SCSI link and the front-end processor, rungs S0..S7
(the kernel's FEP conversation, a device box on the Bluespec core,
the bench's device tape, lockstep of the IPL's file service, the real
IPL by SCSI, `pim:go/4` past `scsi_init`, a live FEP, the real FEP):
`scsi_plan.md`.
