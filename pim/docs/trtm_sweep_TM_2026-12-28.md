# Sweep of the ICOT Technical Memoranda (TM) for the models (2026-12-28)

The brief: sweep the 1,303 `tm*.pdf` that the 2026-12-27/28 fetch put on disk
(`pim/docs/nonlocal/lit/trtm/`, disk-only, gitignored; the copy read was the fetch worktree's,
`~/pim-lit/pim/docs/nonlocal/lit/trtm/`) for anything that changes or adds to the models.
A second agent sweeps the TR files. Research only: no model code was changed.

Skipped as already covered: `literature_review_2026-12-27.md` (its TM rows are INDEX there; the
ones read here are re-labelled below), the trtm-read findings (TM-644, TM-657, TM-1086), and
every TM that a repo document already cites by page (139 of the 1,303, for example TM-100,
TM-112, TM-115, TM-125, TM-134, TM-161, TM-388, TM-444, TM-862, TM-1021, TM-1022).

Labels, as in the literature review:
- **READ**: the page image was viewed in this pass (cited as PDF page).
- **OCR**: tesseract `jpn+eng` text of the page only; the image was not checked. Never used for
  a top-ten row.
- **INDEX**: title only (TMlist.html, or the `.idx` titles in `literature_gaps.md` App. D 1.5).
- **INFERENCE**: this note's own conclusion.

Machine and era are named on every row. PSI-I (1984-85), PSI-II / Multi-PSI/V2 (1986-89) and
PIMOS 1.x (1988) are not the PSI-III / PIM/m / PIMOS 3.6 we model. A difference from our model
is history unless the row says otherwise.

Value: **HIGH** = could replace an OURS / INFERENCE part or settle an open row; **MED** = an
oracle or a cross-check; **LOW** = background.

## (a) Ranked findings

| # | Report, PDF page | Machine / era | What it gives | Affects | Label | Value |
|---|---|---|---|---|---|---|
| 1 | **TM-661** pp. 4-5 (Fig. 4-6, Tables 3-4), p. 9 | PSI-II, 1989 | The neck-cut optimisation brings a second choice-point family: `fast-try Next/3`, `fast-retry Last`, `fast-trust`. In "fast mode" the backtrack state lives in dedicated registers, not on the stack. `cut-me` cancels it in a different way in fast mode, and an exception in fast mode first builds the normal frame. Fig. 6 prints compiled code (`fast-try`, `get-variable-t`, `get-value-t`, `cut-me`, `put-value-t`, `execute q/2`, ...); Fig. 4 prints `jump-unless-less-than X1 X2 Else`. The compiler has levels 0-3 (Table 4). SIMPOS 3.2 was compiled with neither optimisation, 4.2 with if-then-else, and 5.0 with both (p. 9, OCR). Table 3 gives timings at a 166.7 ns cycle: nrev30 1.53 ms; qsort50 3.86 / 3.01 ms; 8queen 29.0 / 21.8 ms | `psi/kl0_opcodes.tsv:22-35`: the "second encodings" c4/c5/c2/c0/c3/c1 of try_me_else / try / retry_me_else / trust_me / retry / trust, "the difference is UNKNOWN". See (b) 2 | READ (pp. 4-5); OCR (p. 9) | HIGH |
| 2 | **TM-849** pp. 1-2 | Multi-PSI/V2 (PSI-II), 1989 | "Microlint", the microcode checker. It prints the **symbolic microassembler source form**: `label_first: mar := r0d, read(mar, mdr), if (zero) goto jump_label.` (fields separated by commas, the step closed by a period, an optional label). It shows the interface-declaration comments `::* (input: mdr). ::* (output: r0d). ::* (work: mar, mdr).`, a `return` field, register names `r0d`, `mar`, `mdr`, and a 16 K-word WCS. It also shows the checker's intermediate code (`block(subD_example, [...])`) | gaps.md MC-ACQ-1 / MC-ACQ-2 (machine-definition file, listings): the first printed sample of ICOT's own microcode notation for this family. `binary_reverse_engineering.md:1862`, `environment_audit.md:226/676` list TM-849 as unread or title-only | READ | HIGH |
| 3 | **TM-352** p. 1 (+ TM-351 PDF pp. 3-4, "PSI-II GC (1)") | PSI-II, 1987 | Three GC built-ins in the firmware. `collect_free_pages(^Page)` returns the free real pages of every process and area and outputs their count. `collect_garbage` collects the 3 stack areas of every process and the shared heap. `collect_stack_garbage(Process)` collects one process's 3 stacks, and can run alongside other processes because heap pointers are treated as atomic. A "Gray Page" (1 K words) is the LAST real page given to each area (corrected 2026-12-29, deep sweep C1: this row said it "heads every area"; TM-213 p.2 §4.2-4.3, read on the page image, prints "the last physical page allotted to each area", marked by a gray bit in the address table; the heap's gray page becomes the new page and an unused page the next gray page, while the three stack areas each have one gray page shared by all processes, whose contents move to the new page); reaching it raises a real-page trap at an instruction boundary, and the memory manager calls the three built-ins in that order. The method is mark and Morris compaction in one pass, with a "ring" work area (p. 2, OCR) | gaps.md `BLT-collect_free_pages_1`, `BLT-collect_garbage_1`, `BLT-collect_stack_garbage_2` (BUILD, "espc lacks it: needed by cil"); REC-S13. The arities differ: /1, /1 and /2 held, against 1, 0 and 1 printed (PSI-II); see (b) 5 | READ (p. 1) | HIGH |
| 4 | **TM-756** (469 pp.) volume map: pp. 2-5 overview, 6-~49 master dictionary, ~50-141 CIL (p. 134 "CIL-BUILTIN のメソッド"), **142-284 LAX** (p. 147 ch. 1 overview, p. 167 ch. 2 operation, **p. 251 ch. 3 "LAX の文法"**), **285-364 SAX** (p. 288 ch. 4 grammar writing, language specification), 365-469 sentence generation (p. 420 ch. 3 rules, p. 447 dictionary procedure) | LTB 1.1, PSI-II / SIMPOS, 1989-03 | The operating manual of every LTB processor, printed whole: LAX's grammar and dictionary format, SAX's grammar language, CIL's built-in methods, the generator's rules | ICOTEXT's LAX and SAX stand-ins (OURS; owner decision 4 of 2026-12-27 holds new OURS work until TM-756 is read); KWIC; CIL hooks (OURS). It also raises the reconstruction grade of LTB (HELD-PART in `named_not_held.md`) | READ (title pages 142, 147, 251, 285, 365; the rest OCR) | HIGH |
| 5 | **TM-078** pp. 28-47: the IPSJ 29th (1984) SIMPOS series. p. 28 OS overview; **p. 30 4E-2 resource management**; p. 32 4E-3 process and stream; p. 34 4E-4 pool; p. 36 4E-5 world (directories); **p. 38 4E-6 window subsystem**; **p. 40 4E-7 network subsystem**; **p. 42 4E-8 file subsystem**; **p. 44 4E-9 IPL**; p. 46 system tracer | PSI-I / SIMPOS, 1984 | The five papers `named_not_held.md` §5 and `simpos/subsystems/file_system.md` list as NOT HELD are in it. **4E-9** (pp. 44-45, READ) gives the IPL order. The CSP does the hardware set-up and loads the firmware into WCS; the firmware sets up the Prolog-interpreter and single-process environment; the CSP loads the booter `SYSIPL` from an IBM-format floppy; the booter loads the class files named in `IPLLIST`, then the patch classes in `PATCHLST`, then initialises, sets up multi-process, optionally starts the system tracer, and initialises the subsystems. Class files on FD are relocatable: the two GC bits of each tag are used for relocation at IPL, and an indirect word table (IWT) links classes and lets a patch class replace a class whole (Fig. 3) | REC-S14 (IPL, `boot_process.esp` INTERPOLATED); `docs/simpos/layers/FORMATS.md` §4; `named_not_held.md:388-392`; `file_system.md:406-407`; S9, S16 | READ (titles pp. 28-46; 4E-9 pp. 44-45a) | HIGH |
| 6 | **TM-860** pp. 8, 10-11 (App. A, App. B) | GRAPE, 1989 (SIG paper) | App. A: the similarity matrix must be symmetric and max-min transitive. Theorem 1: it then takes at most n distinct values; Theorem 2 is the three-element condition. App. B: the algorithm that **merges two similarity matrices**: c_ij = (a_ij + b_ij)/2, with 0 for an unset entry; sort C descending; then copy values largest-first into D, closing transitivity as it goes (d_jk := d_ij if d_ij = d_ik, else min(d_ij, d_ik)). p. 8: each user supplies at most n values, not n(n-1)/2 | `psi/readme/fuzclust.md:41` (fuzzy/4 reconstructed as the max-min closure, Zadeh): App. A confirms that method from GRAPE's own authors. :414 / :653 (`average_matrix/3`, held, "Arith. Mean"): App. B is a printed oracle for the group merge. **Negative:** nothing on `make_oyako_relation/2` or the later phases | READ (p. 11); OCR (pp. 8, 10) | HIGH |
| 7 | **TM-090** p. 70 4E-1 overview; p. 54 4E-2 coordinator; p. 52 4E-3 editor (Edips); p. 50 4E-4 transducer; p. 48 4E-5 debugger / interpreter; **p. 46 4E-6 library**; p. 44 4E-7 compiler; p. 42 4E-8 window manipulator; p. 40 4E-10 error handling / help; p. 72 4E-11 kana-kanji conversion; **p. 36 1C-1 object support in PSI**; p. 22 PSI performance evaluation (2) | PSI-I / SIMPOS, 1985 | The whole SIMPOS programming-system series, as the review's INDEX row said. **4E-6** (p. 46, READ): the library holds each class in three forms. *Source* is in term form. *Template* holds the superclass names, referenced class names, slot information, and each predicate's interpretive code and machine code; it is compiled without inheritance analysis. *Object descriptor* holds the class object plus the inheriting, referenced, inherited-by and referenced-by names. Inheritance analysis turns templates into the class object; each form has its own file; related classes load automatically. **1C-1** (pp. 36-37, READ): see #8 | REC-S1 / S2 (Librarian), E1 (espc's template, OURS host compile), S4 / S6, S21; `psi/readme/espc.md`. Mostly corroboration: the template is already HELD material | READ (title pages; 4E-6 p. 46; 1C-1 pp. 36-37) | MED |
| 8 | **TM-090** pp. 36-37 (1C-1) | PSI-I, 1985 | The object layout: an object is a heap vector [descriptor, a pointer to the object descriptor, slot 1..N]; the object descriptor holds two heap-vector pointers, to the slot table and to the method table. Both tables are hashed by the name's atom number, and on a collision **the first empty entry after the hashed one** is used. Built-ins: `method-call(Object, Method, Arity, Args...)`, `overridden-method-call(MethodTable, Method, Arity, Args...)`, `slot/3`, `set-slot/3` (not undone on backtracking). Costs: about 20 steps of table overhead per send (3.6 table accesses on average); a slot access averages 1.3 accesses and about 40 steps (8 µs) | `docs/simpos/layers/KL0.md:262-275` ("collisions use direct chaining", TH App. A; "UNKNOWN: the descriptor word layout"); kl0's `call_method`. See (b) 1 | READ | MED |
| 9 | **TM-503** ch. 6 (PDF pp. 54-70) and ch. 7 contents (p. 3) | Multi-PSI/V2, PIMOS 1, 1988 | The boot (§6.2.1, PDF pp. 54-56). The CSP powers on, initialises, loads IPL code into every PE over the maintenance bus, and sets the network path tables. The FEP runs as a child process of the CSP (SIMPOS), and a "request stream" already joins the FEP and the main body. There are three shoen: one in the FEP (virtual), one in the body, and their parent. IPL loads PIMOS through the FEP from an IPL device, a kind of file device, and then PIMOS initialises. §6.3 prints the FEP message set: meta-devices `window/file/timer/ipl/symbol`; the window manager's `create`, `create_with_buffer`, `get_max_size`; the file manager's `read_open`, `write_open`, `append_open`, `directory`; window commands (`getl`, `putb`, `flush`, `beep`, `set_inside_size`, `set_position(_by_mouse)`, `set_title`, `get_font`, ...); file commands (`getb` with `fep#eod`, `undelete`, `purge`, `deleted`, `expunge`); and `reset(?Abort, ^Attention, ^Status, ?Cdr)` on every stream. Statuses are `fep#normal / abnormal / aborted` and `fep#nil`, plus `fep#control_c`. §6.4 gives the FEP classes (`as_physical_device`, `kl1_value_cell`, `external_reference`, `booking_table`). Ch. 7 covers the KL1 compiler: MRB-GC instruction generation, register allocation, MRB management, clause indexing | `docs/fep_services.md` (from held 3.6 source, stronger); `ref/pimm/fep.py`; P5b CSP boot; BOOT-16 / BOOT-22. TM-1253 (OCR) records that PIMOS 3 replaced this Multi-PSI FEP interface with a low-level SCSI interface ("BIOS"), so the differences are history. The class names match the held `pimmcsp` | OCR | MED |
| 10 | **TM-212** p. 1 (ZEUS) | PSI-II, 1986 | ZEUS, the PSI-II microprogram simulator, runs on TOPS-20 (DEC-2060). Register and tag mnemonics sit in a separate table file so the microprogram specification can change without recompiling the simulator. It has six modules, among them a **disassembler** (逆アセンブル部) and an assembler part | gaps.md MC-ACQ-4 (the DEC-20 simulator): it was real, table-driven, and disassembled. Nothing printed of the fields | READ (p. 1 top) | MED |
| 11 | **TM-078** pp. 2-19, the 1B series "PSI firmware": 1B-1 micro-interpreter (p. 2), 1B-2 basic control (p. 4), 1B-3 unification (p. 6), 1B-4 data types (p. 8), 1B-5 interrupts and process management (p. 10), **1B-6 microprogram simulator** (p. 12), 1B-7 I/O and interrupt control (p. 14), 1B-8 system control and RAS (p. 16), 1B-9 console processor (CSP) structure (p. 18, with Table 1 "Console Interface Registers") | PSI-I, 1984 | 1B-6 (READ p. 12): the first simulator is in PASCAL, about 340 modules and 6,000 steps, on the DEC-2060, at about 400 microsteps per CPU second, with traces, breaks and logging. 1B-2 (OCR): four stacks (control, local, global, trail); local frames in a two-word scratchpad buffer, alternated, with tail-recursion folding | Background for F6 (PSI-III KL0 microcode, REC-H1) and MC-ACQ-4; the CSP register table for M5 / the CSP path (PSI-I, not PIM/m) | READ (titles; p. 12); OCR (rest) | MED |
| 12 | **TM-078** pp. 38-39 (4E-6, the window subsystem) | PSI-I, 1984 | A window manager runs as a background process between user processes and the bitmap, keyboard and mouse handlers. There are "parts" classes and "finished" classes built by selective inheritance; the window hierarchy has the screen at its root and no central manager. Output to a hidden window takes one of four modes, chosen per window: WAIT, NOTIFY, OUTPUT, SHOW. Keyboard input goes to the selected window, mouse input to the window under the cursor. There are menu windows, one kind of which vanishes after a selection. **Negative:** two pages, no mixin ownership table | `simpos/subsystems/gaps.md` G3 / G11 / G15 / G25 and `recreation_plan.md:1211` wait on 4E-6 for mixin ownership: **it does not have it**. The four modes cross-check TR-057 p. 6's output matrix (`printed/listings/TR-057_p06.txt`) | READ | MED |
| 13 | **TM-1253** (10 pp.) | PIMOS 1-3, 1993 | The PIMOS memoir. PIMOS 1 did all low-level I/O in the FEP; 1.5-2 added the remote features; 3 replaced the Multi-PSI FEP interface with a low-level SCSI one, wrapped as a "BIOS". The kernel was rewritten three times. The PIM file system writes a log area before the data, and its **directory-structured second stage was designed but never delivered**. A listener spy was first prototyped with the shoen trace exception | REC-O1 (PIMOS internal file system, RECONSTRUCT); TM-1254 (directory management, already cited) describes a stage that was not shipped | OCR | MED |
| 14 | **TM-268** p. 1 | PSI-II, 1987 | A 64-word two-port register file (PSI-I had 1 K words); 16 K × 53-bit WCS; 1 K-word pages; 8000-gate CMOS gate arrays | Already known (53 bits, 16 K) except the 64-word register file: a cross-check for the PSI-III register map | READ | LOW |
| 15 | **TM-104** (10 pp.) | PSI-I, 1985 | if-then-else built into the conditional built-ins (`not_equal`, `not_identical`, `not_less_than`, ...): about 20 firmware steps added, 37 / 36 microsteps of control at 200 ns per step; measured on quick sort, window output (3,193 ms) and the Harmonizer | `psi/kl0_opcodes.tsv` `if_*` rows (KNOWN-PLAINTEXT): the lineage of the two-way-branch built-ins | OCR | LOW |
| 16 | **TM-339** p. 1 (5N-9, IPSJ 35th) | PSI, 1987 | Colour for the PSI bitmap display: a 20-inch CRT, 1280 × 1024, 60 Hz non-interlaced, 16 million colours, and the SIMPOS changes it needed | REC-H4 (PSI devices) / window hardware: our display is monochrome. No repo document names it | READ (title area) | LOW |
| 17 | **TM-1141** | PSI/UX, 1991 | The IJCAI-91 booklet's lineage page: PSI-1 with SIMPOS V1 at 35 KLIPS; PSI-2 with SIMPOS V2 at 330 KLIPS; PSI-3 / UX with SIMPOS V7 at 1.4 MLIPS (KL0) | Lineage only | OCR | LOW |
| 18 | **TM-119** p. 18 (PSI garbage collector), p. 28 (PSI performance evaluation (3): the micro-interpreter's dynamic characteristics); **TM-151** p. 32 (an FGHC subset on PSI in ESP), p. 54 (online KWIC), p. 66 (Multi-PSI overview) | PSI-I, 1985-86 | Of the IPSJ 31st and 32nd collections, these are the only papers on our subject. The rest is PIM-R, CHI, Delta, KBMS PHI and KORE | S13 (PSI-I GC), KWIC | READ (titles) | LOW |
| 19 | **TM-832** pp. 1-2 | SIMPOS 5.0, 1989 | The Librarian's customisation: the top menu, the `menu_list := [...]` file and the three-part structure | **Duplicate**: this is IPSJ 118681, whose Fig. 2 `psi/standin/librarian_menus.esp:14` and `psi/tutorial/librarian.init` already transcribe | READ | LOW |
| 20 | TM-1227, TM-1222, TM-1271, TM-1286, TM-1268, TM-1219, TM-1197, TM-1062 | PIM/m, 1991-93 | Application timings on PIM/m (64-256 PEs). TM-1227 gives MGTP runs of 9-13 ms on the pseudo Multi-PSI; TM-1222 gives an order-12 run of 3 h 19 min on PIM/m-256 | REC-A6 (FGCS'92 PIM/m benchmarks) and the multi-PE deferral: no single-PE cycle data | OCR | LOW |
| 21 | **TM-898** (30 pp.; PDF pp. 3-8 OCRed) | Multi-PSI/V2, KL1 system 1.12, 1989-90 | "KL1 course text, basic data for hackers": the cost of each basic KL1 operation, relative to one append reduction (130 KLIPS per PE). Its chapters cover unification, built-ins, goal suspension, priority, distributing goals and data across PEs, MRB, and the merger. It lists the work of one append reduction step by step | REC-M4 (timing): a sibling relative-cost table for the firmware lineage the Pseudo PIM/m image comes from. A check for pimf / ref/pu step counts once the PU counts cycles | OCR | MED |

Settled, as the brief asked: **TM-985** (Fileman) and **TM-161** (the general-purpose assembler's
PSI port) are already read and cited by page (`named_not_held.md:401`, 46 page citations of
TM-161). **TM-119 / TM-351** hold the PSI-I collector (TM-119 p. 18) and the PSI-II collector
(TM-351 pp. 3-4, TM-352). **TM-860** and **TM-503** are rows 6 and 9.

Held but never cited by page, and worth a full read next. All are PSI-II firmware, 2 pp. each,
on disk before this fetch. TM-261 (PSI-II firmware), TM-353 (ESP support firmware), TM-354 (KL0
control built-ins), TM-213 (memory and process management), TM-210 / TM-211 (PSI-II
architecture, optimisation), TM-572 (PSI-II performance), TM-232 (assembler port), TM-263
(KL1 abstract instructions, 1987). Their page-1 OCR is in the scratch set, but only
TM-212, TM-268 and TM-849 were read in this pass.

## (b) Contradictions with our current model

1. **Method-table collisions.** `docs/simpos/layers/KL0.md:266` says "collisions use direct
   chaining" (TH App. A, PSI-II era). TM-090 PDF p. 37 (READ), for PSI-I in 1985, says that on
   a collision "the first empty entry after the hashed position is used": open addressing.
   The descriptor (two heap-vector pointers, to the slot table and the method table) does not
   conflict with KL0.md:265's "base and mask". The machines differ, so this is a lineage
   difference to record. Whichever rule the PSI-III follows is decided by held `syspsi` /
   class objects, not by either paper.
2. **The "second encoding" choice points.** `psi/kl0_opcodes.tsv:22` (c4), `:23` (c0), `:27`
   (c5), `:28` (c2), `:34` (c3), `:35` (c1) say "the difference is UNKNOWN". TM-661 pp. 4-5
   (READ) says the PSI-II instruction set has two choice-point families: the ordinary one and
   the neck-cut `fast-try / fast-retry / fast-trust`. INFERENCE: c4/c5/c2/c0/c3/c1 are the fast
   family. TM-661 prints mnemonics, not opcodes, so this is not KNOWN-PLAINTEXT. A test on held
   code would settle it. If the inference holds, then in every held predicate whose
   choice-point chain uses the c-series, each clause but the last has only built-ins (no user
   call) before its first cut, and no e-series chain has that shape for all its clauses. Also,
   "n" in c4/c5 should equal the predicate's arity (`fast-try Next/3` for p/3; the tsv's "arity+1
   in 204 of 1,713 uses" needs that check).
3. **Status lines that are now stale (documents, not models).**
   Integration round 5 (2026-12-29, docs/integrate_5.md): the first three were
   corrected by cloud/trtm-read (70bf603d4), the 4E-6 lines in `simpos/subsystems/gaps.md`
   and `recreation_plan.md` in the round itself; the TM-849 / TM-212 lines are left.
   - `docs/simpos/layers/FORMATS.md:175-176`: "IPL Scheme of SIMPOS, IPSJ 29th 4E-9 ... **not
     held**". Held: TM-078 PDF pp. 44-45.
   - `docs/named_not_held.md:388-392`: 4E-8, 4E-2 and 4E-7 of 1984 named as not held. They are in
     TM-078 PDF pp. 42, 30, 40.
   - `docs/simpos/subsystems/file_system.md:406-407`: the same three as NOT HELD.
   - `docs/simpos/subsystems/gaps.md` G3 / G11 / G15 / G25 and `docs/recreation_plan.md:1211`
     name 4E-6 as their source. It is held (TM-078 PDF pp. 38-39) and does not answer them (row 12).
   - `docs/binary_reverse_engineering.md:1862-1863` and `docs/environment_audit.md:226, 426, 676`
     list TM-849 / TM-212 as unread or title-only. Both are now read (rows 2, 10).
4. **GRAPE's merge, not a contradiction.** `psi/readme/fuzclust.md:41` reconstructs fuzzy/4 as
   the max-min transitive closure, and TM-860 App. A requires exactly that property. App. B's
   descending assignment also yields a max-min transitive matrix (INFERENCE). One check on held
   code: does the held `average_matrix/3` (`fuzclust.md:414`) only average, as the README's
   "Arith. Mean" suggests, or also repair transitivity as App. B does? If it only averages, the
   closure in our fuzzy/4 does App. B's Step 4 work: consistent.
5. **GC built-in arities.** The census rows (`docs/gaps.md:450-452`) name collect_free_pages/1,
   collect_garbage/1 and collect_stack_garbage/2 (held PSI-III `builtin` class of CIL). TM-352
   (PSI-II, 1987) prints `collect_free_pages(^Page)` (1), `collect_garbage` (0) and
   `collect_stack_garbage(Process)` (1). INFERENCE: the PSI-III versions add one argument each
   to the last two (a status or count). The semantics in row 3 still apply, and the extra
   argument stays to be read from held callers.

No row contradicts the PIM/m PU / CU model (`ref/pu`, `bsv/`): no new TM in this set prints
PIM/m microinstruction fields or timing beyond what TM-850 / TM-862 / TM-1022 / TM-1159 gave.

## (c) Counts and method

- **On disk:** 1,303 `tm*.pdf`. All are image-only scans: `pdftotext` returns only form
  feeds for every one.
- **Triaged: 1,303.** 915 by their TMlist.html title. The 388 unlisted convention papers were
  triaged by their `.idx` titles (`literature_gaps.md` App. D 1.5) and by tesseract OCR of PDF
  pages 1-2, which is the whole paper for a 2-page convention paper. Page 1-2 OCR was run on
  1,073 reports: the 1,053 not in `LIT_MANIFEST.md`, plus 20 held firmware memoranda.
- **Coverage check:** 139 of the 1,303 are already cited by page in a repo document. They were
  skipped unless named in the brief.
- **Full OCR (every page):** 34 reports. TM-078, 090, 119, 151, 503, 860, 661, 1141, 829, 351,
  430, 520, 620, 799, 856, 1308, 1253, 721, 1205, 104, 1240, 1062, 1197, 1219, 1222, 1223,
  1227, 1268, 1271, 1286, 736, 771, 659, 660. TM-898 was OCRed on PDF pp. 3-8. TM-756 was OCRed on 48 of its 469 pages: 2-14
  and the 35 sparsest pages, the title pages, found by ink density.
- **Read (page images viewed): 27 reports in their body or on a named page.** TM-078, 090,
  860, 352, 351, 661, 849, 212, 268, 832, 756 (title pages), plus the title areas of TM-014 to
  023, 285, 339, 429, 461, 549, 119 (21 papers), 151 (35 papers). About 45 further convention
  papers were read in their title area (TM-269 to 365, 536 to 538, 769 to 852, 1001 to 1228).
  Everything else here is OCR or INDEX, as labelled.
- **Not done:**
  - TM-756's LAX chapter 3 (pp. 251-282) and SAX chapter 4 (pp. 288-364): only the titles were read.
  - TM-078's 4E-2 / 4E-7 / 4E-8 bodies, and the lower half of p. 45 (the FD file format).
  - TM-090's other programming-system papers, read beyond their titles.
  - TM-898 past PDF p. 8 (row 21), TM-1058 (KL1 workshop, 183 pp.) and TM-404 (network
    news guide).
  - The SIMPOS user-interface papers TM-143 / 181 / 225 / 229. These are heavily cited already;
    their screens were not compared.
  - The bundles TM-080 / 132 / 150.
  - The held PSI-II firmware set listed under (a).
- Scratch (OCR text, page images) is in this session's scratchpad. It is not kept, and can be
  re-made with `pdftoppm -r 200 | tesseract -l jpn+eng`.

## Follow-up (2026-12-29)

- (b) 2, the choice-point families: settled, and **the other way round** from the inference
  above. The held PSI-III microcode's mnemonic table (`asm/pu_sysinit.py --mnemonics`,
  HELD-SOURCE) names e4 FTRYM, e2 FRETRYM, e0 FTRUSTM, e5 FTRY, e3 FRETRY, e1 FTRUST and c4 TRYM,
  c2 RETRYM, c0 TRUSTM, c5 TRY, c3 RETRY, c1 TRUST: the **e-series** is TM-661's fast family. The
  held-code test, run 2026-12-29 (`tools/choice_census.py`, all eleven held packages): every
  one of 5,808 e chains (13,617 clauses but the last) cuts (d0 / d2 / d5) before any allocate,
  call, execute or proceed, with n equal to the arity in all, and no method has an e chain;
  of 7,935 c chains only 62 have that shape. That is TM-661 Table 2's first condition (PDF
  p. 4, page image read); the second (no argument register destroyed before the cut) is
  espc.py SHALLOW_ARGS's measurement. F = fast stays INFERENCE (TM-661 is PSI-II). The twelve
  rows of `psi/kl0_opcodes.tsv` now say so.
- (b) 1, method-table collisions: `docs/simpos/layers/KL0.md` §5 annotated. The PSI-III model's
  tables are laid as the held dispatch 03a0-03ba reads them, a run of pairs per hash value
  (chaining, as TH App A for PSI-II); TM-090's open addressing is PSI-I's.
- TR-709 follow-ups: `docs/pimm_pipeline_spec.md` §8 ("Which machine", 8.6, 8.13) and §10;
  `docs/psi3_hw_spec.md` §5; `ref/pu/pu.py` MISC_NOP_WORDS (MCR 02 = clear_D_Cache).
