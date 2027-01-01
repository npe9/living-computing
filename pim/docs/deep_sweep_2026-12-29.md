# Deep documentation sweep, 2026-12-29

On 2026-12-29 the owner asked us to "get everything we can from the documentation". The
first sweeps (`trtm_sweep_TR_2026-12-28.md`, `trtm_sweep_TM_2026-12-28.md`) sorted each
report by its title and by OCR of PDF pages 1-3. This pass goes further:

1. It OCRs every page of every held report, one text file per page.
2. It matches that text against every open label in `pim/`.
3. It reads the best hits, and the known leftovers, on the page image.

Only this document was written. No model code changed, and no other doc was edited. §4
lists the lines that need editing; the owners of those files make the edits.

Labels:

| label | meaning |
|---|---|
| READ | the lead viewed the page image |
| READ (sub, checked) | a helper agent read the page image, and the lead viewed the same page again |
| READ (sub) | a helper agent viewed the image; the lead did not view it again |
| OCR | tesseract text only |

Every repo file:line below was checked mechanically: the line holds the term named.

## 1. Coverage (snapshot 2026-12-29 11:35)

**Where the output is.** `~/pim-lit-ocr/<source>/<report>/pNNN.txt`. It is outside the
repo and must not be committed, because the sources carry no redistribution terms.

**How it was made.**

- Image pages: rendered with `pdftoppm` at 200 dpi in grey, then
  `tesseract -l jpn+eng --psm 3`.
- Text-layer PDFs (more than 200 characters on pp. 1-3): `pdftotext -layout`.
- Earlier OCR from the 12-28 sweeps was reused where it covered a page: the TM full set
  at 200 dpi, the TR set and the TM pp. 1-2 set at 150 dpi.

| source | reports | pages | pages done | reports whole | reports with some pages |
|---|---|---|---|---|---|
| `pim-lit/.../lit/trtm` (the 2,194 TR/TM scans) | 2194 | 37060 | 6036 | 412 | 1758 |
| held `fgcs/` (image) | 902 | 6099 | 0 | 0 | 0 |
| held `ipsj/` (image) | 199 | 773 | 0 | 0 | 0 |
| held `ipsj/` (text layer) | 1 | 9 | 9 | 1 | 1 |
| held `journals/` (image) | 2 | 24 | 0 | 0 | 0 |
| held `journals/` (text layer) | 59 | 4400 | 4400 | 59 | 59 |
| held `theses/` (image / text layer) | 1 / 7 | 3 / 663 | 0 / 663 | 0 / 7 | 0 / 7 |
| held `web/` (image / text layer) | 127 / 9 | 1579 / 581 | 0 / 581 | 0 / 9 | 0 / 9 |
| **total** | **3501** | **51191** | **11689** | **488** | **1834** |

The held `trtm/` PDFs (578) are not counted separately: each has the same SHA-256 as its
`pim-lit` copy, so the first row covers them. Held `records/` contains no PDFs.

**The OCR is still running.** It runs detached at `nice -n 19`, with at most 4 tesseract
workers. The cap drops to 2 while the 1-minute load average is above 30, and other suites
have kept it there all day.

- Rate: 1,376 pages/h at 2 workers (measured).
- Left: about 39,500 pages, roughly 29 hours.
- Order:
  1. the leftovers named in the brief;
  2. TR/TMs whose titles match the PSI / SIMPOS / PIMOS / KL1 keywords;
  3. the other TR/TMs;
  4. the held image-only literature, journals last.

**Tools** (outside the repo, in `~/pim-lit-ocr/bin/`):

| tool | what it does |
|---|---|
| `mkjobs.py` | builds `jobs.tsv` from `inventory.tsv` and seeds the reused OCR |
| `ocr_driver.py` | the worker; resumable, because a page whose `.txt` exists is skipped |
| `textpass.py` | writes the text-layer pages |
| `queries.py` | builds the query set (§2) |
| `match.py` | ranks the hits (§2) |
| `named.py` | greps for the titles listed as not held |
| `coverage.py` | prints the table above |

**Log and PID.** The log is `~/pim-lit-ocr/ocr.log`, with PROGRESS lines every 10 minutes.
The PID is in `~/pim-lit-ocr/PIDS`; the driver leads its own process group.

**Commands.**

- Stop: `kill -- -$(cat ~/pim-lit-ocr/PIDS)`.
- Resume:
  `cd ~/pim-lit-ocr && nohup perl -e 'use POSIX qw(setsid); setsid(); exec @ARGV' nice -n 19 python3 bin/ocr_driver.py >> ocr.out 2>&1 &`,
  then write the new PID to `PIDS`.
- Re-rank once more pages land:
  `python3 ~/pim-lit-ocr/bin/queries.py <pim> && python3 ~/pim-lit-ocr/bin/match.py 0.01`.

## 2. The query set (phase 2)

**Sites.** `queries.py` reads every tracked `.md`, `.tsv` and `.txt` file in `pim/`,
except `nonlocal/lit` and the sweep docs. It keeps each line carrying one of these labels:

- INFERENCE, INFERRED, OURS, INTERPOLATED, UNKNOWN;
- not held, CITED-ONLY, owner question, owner decision;
- RECONSTRUCTED-FROM-MANUAL, USAGE.

That gives **14,516 sites**.

**Terms.** From the sites it extracts **6,683 terms**:

- `class:selector/arity` pairs;
- back-quoted tokens;
- snake_case names of 6 or more characters;
- ALLCAPS mnemonics;
- kana/kanji runs of 3 or more characters.

Dictionary words and the label words themselves are dropped. A snake_case term must match
literally, underscore included, because "as_input" otherwise matches English prose.

**Score.** A page scores Σ log(1+sites) · idf over its terms. Terms found on more than 1%
of pages are dropped.

**Titles.** `named.py` searched separately for 16 titles (「…」 / "…") named as not held.
It found only the TM-078 / TM-090 papers below; its other hits were false matches in
reference lists.

**What the ranking surfaced.** Today's text is mostly pp. 1-3. On it the ranking led to:

- TR-792 (MENDELS ZONE), and from it the other MENDELS reports;
- TM-078 4E-3 and 1B-5;
- TM-503 ch. 6;
- the KL1-B listings of TR-497 and TR-445.

Two kinds of term still inflate some pages: generic WAM names (`put_value`,
`try_me_else`) and PIMOS resource words in rows already marked DONE (`resource_low`).
Next pass, count a page only for terms with df ≤ 4 whose site is not in a DONE row.

## 3. Findings, ranked

Grades follow the TM sweep:

- HIGH: decides or replaces an INFERENCE / OURS / not-held row.
- MED: adds printed detail to an open row.
- LOW: lineage or corroboration.

| # | Report, PDF page (folio) | As printed | What it decides; our file:line | Grade | Label |
|---|---|---|---|---|---|
| 1 | **TR-792** p.24 (23) Fig. 8 "MENDELS ZONE" (Uchihira et al., 1992); p.14 (13) | **Screen.** MENDELS ZONE **Ver. 5.0**, with a whole net: ports `inport!`/`outport?`; places resist, arm, exposure, development, sleep; methods in, get_r, put_e, get_e, put_d, out, r_to_e, e_to_d. **TSL pane:** `domain([in, get_r, put_e, get_e, put_d, out])`, with title buttons `clear save doit exit`. **Formula pane:** `□◇(get_r∨put_e∨get_e∨put_d)`, `□(in⇒¬in∪out)`, `□(out⇒¬out∪in)`. **Message window:** `file name>Robot.tsl`, `*: Current TSL string: empty`. **p.14** gives the lift system's LPTL in text: `GF(open∨up∨down)`, `G(((c_req(k)∨f_req(k))∧G(¬c_can(k)∧¬f_can(k)))⊃F open(k))`. **Glyphs:** the screen font's "o" looks like "e", so `Robot`/`inport`/`outport` are normalised readings. The second operator of formula 1 is ◇ or ○ (blurred at 300 dpi); ◇ fits p.14's `GF` | A second printed TSL pane, and the first that shows its net and file name. It adds an option to the owner question at `psi/readme/mendels_drives.md:2134`. Today the TSL input is OURS `domain(['t1(example1,1)'])` (`:1783`). The new option: draw the printed Robot net and type the printed domain and formulas. It also gives `Robot.tsl` as a save name, and the pane layout is an oracle | HIGH | READ (300 dpi crops) |
| 2 | **TR-500** p.11 (10) (Uchihira et al., 1989, 「ペトリネットに基づく並行プログラミング言語」) | Three examples. "t1 and t2 fire alternately" `= □(t1⊃○(¬t1Ut2))∧□(t2⊃○(¬t2Ut1))`. A firing ban `□(t1⊃○□¬t2)`. Deadlock bound to happen `◇□¬t`. p.12: `□(t1⊃○(¬(t3∨t1)Ut2))∧□(t3⊃○(¬(t1∨t3)Ut4))` | Our OURS formula `□(t1⇒○(¬t1∪t2))` (`mendels_drives.md:2168`, recommendation (b) at `:2134`) is the **first half of this printed conjunction**, over the same names t1, t2. Typing the whole conjunction makes the formula PRINTED. It is a 1989 (MENDEL/88) paper, so the spellings follow the held 5.0 operator table (`:2085`), not the 1989 ASCII (C14) | HIGH | READ (sub, checked) |
| 3 | **TR-792** p.22 Fig. 6 "Transformation from a matrix to a net" | A complete small net. External port `input` feeds method `get` (state free→busy, slot `write:X`, port `pop:X`, guard `X>0`, body `true`). Method `put` (busy→free, slot `read:X`, port `push:Y` to the external `output`, guard `true`, body `Y:=X+1`). Slot `data`; state `free` starts with a token | A printed net that ends, which could replace the OURS port net (`psi/MENDELS_STATE.md:16`, "a net that ends"). Writing it as held mdl `method/8` text is INFERENCE (C13) | HIGH | READ (sub) |
| 4 | **TM-078** p.46-47 (23): Sato, Watanabe, Hori, Ueda, Chikayama, 「SIMPOSのシステム・トレーサ」, IPSJ 29th, 1984 | **Traps:** two firmware traps, the KL0 step trap (after each user predicate's head unification and at each built-in's end) and the clause trap (after a named clause's head). **Modes:** five, set per process: **step, clause, procedure, spy, off**. **Trace line:** `<5> (20) (SUCCESS) (2) test(atom, 1, {0, 0, 0})`, giving process number, level, success/fail, clause number or built-in, predicate and arguments. **Process:** the tracer runs as a separate process, loaded by IPL and started by a terminal interrupt. **Other functions:** it displays and changes memory and registers, converts atom names to numbers, and shows slots | This is the "Sato et al. 1984" that TR-087 cites. TR-087 p.13's reference list (OCR) reads "Sato, Y., Watanabe, I., Hori, A., Ueda, N., Chikayama, T. System Tracer of SIMPOS. Proceedings of The 29th annual conference". `psi/readme/system_tracer.md:25` says it is not held. The INFERENCE command words and line form in `psi/standin/system_tracer.esp:12-13` (step/skip/leap/fail, ports) differ from what is printed | HIGH | READ (sub, checked) |
| 5 | **TM-090** p.48 (24) 4E-5 (Ishibashi and Chikayama, debugger/interpreter) | **Clauses:** `interpret((X,Y)):-!,interpret(X),interpret(Y); interpret((X;Y)):-!,(interpret(X);interpret(Y)); interpret(Pred):-!,execute(Pred);`, `execute(unify(X,Y)):-!,unify(X,Y); execute(first(X,Y)):-!,first(X,Y);`, `execute(on_backtrack(X)):-!,on_backtrack(interpret(X)); execute(bind_hook(X,Y)):-!,bind_hook(X,interpret(Y));`. **Call form:** `:interpret(#interpreter, :goal(#example,Args))`, the same for compiled and interpretive code. **Cut:** a pseudo level for the multi-level cut, with built-ins `level`, `absolute_cut`, `relative_cut`, `succeed` | `psi/standin/interpreter.esp:3` says no part is printed. `:24` refuses on_backtrack, but the page shows how it runs. Settles most of `docs/simpos/subsystems/gaps.md:225` (row 20, interpret/2 INFERENCE) | HIGH | READ (sub, checked) |
| 6 | **TM-354** p.1-2 (675-676) 6B-6 (Nakashima, Tateno, Kimura; KL0 control built-ins on PSI-II) | **Built-ins:** `bind-hook(X,Goals)`, `exception-hook(Exception,Handler)`, `on-backtrack(Goals,Id)` (like `(true ; Goals, fail)`, but a cut does not remove it), `reset-on-backtrack(Id)` (Id = the created alternative's identifier), `absolute-cut(Level)`, `level(Lev)`. **Example:** `set-slot-and-trail`. **Implementation:** a control block on the global stack, its pointer on the trail; selective trail removal skips the tagged pointers. A bind-hook binding sets a trap, taken at the instruction boundary; the compiler appends `end-of-bind-hook-handler` | Confirms on_backtrack/2 and absolute_cut/1 are built-ins, as `docs/gaps.md:427` and `:444` ask. Prints on_backtrack's rule and Id's meaning, against `psi/kl0_opcodes.tsv:225`. Bears on the bind-hook row `kl0_opcodes.tsv:214` | HIGH | READ (sub, checked p.1) |
| 7 | **TM-353** p.1 (673) Fig. 2 (ESP support firmware on PSI-II) | **Object:** [HVCT pointer to the descriptor, slots 0..N-1]. **Descriptor**, in order: size M (CDSC); object size N; method-table mask (INT); method-table pointer; slot-table mask; slot-table pointer (printed "Method Table" again, likely a misprint); a user area. **Table:** a size, then index entries {Num, Entry Address}, then Num pairs {Key, Slot No. / Method Code Address}. Key = atom number + arity, masked; a hit takes 1-2 probes | The descriptor word order that `docs/simpos/layers/KL0.md:274` calls UNKNOWN, for PSI-II. The bucket index (direct chaining) answers the open question in `KL0.md:267` (against PSI-I's open addressing, TM-090 p.37). Lineage for `psi/librarian.py:77` | HIGH (PSI-II lineage) | READ (sub) |
| 8 | **TM-211** p.2 (6) Fig. 5(b) | `jump_on_non_same_constant Ai,C,Lab` "branches to Lab when Ai cannot be unified with C" | An unbound argument falls through. `psi/kl0_opcodes.tsv:33` marks that case INFERENCE | HIGH | READ (sub) |
| 9 | **TM-078** p.33 (16) 4E-3 Fig. 2-3 (1984) | **Stream classes:** as_stream→stream; stream_set; channel; channel_set; port→channel; port_set→channel_set; **priority_channel**→as_priority_stream; priority_port. **Mixins:** as_priority_stream, with_bounded_buffer, as_finite_stream, with_see_request ("see an object without taking it out"). **Fig. 3:** `class priority_port_with_bounded_buffer nature as_priority_stream, with_bounded_buffer, port; end.` | Contradicts `psi/standin/priority_channel.esp:3`, which says no report names the class. `psi/standin/port_set.esp:5` marks port_set as a SIMPOS class by INFERENCE; it is printed. Supports see/2 as a peek, on the mixin in 1984 | HIGH | READ (sub, 300 dpi) |
| 10 | **TM-078** p.34-35 (17) 4E-4 Fig. 1 (pool) | **Hierarchy:** as_pool ← as_index, as_bucket, as_sequence, bag. list_index and hash_index are indexes; array and list are sequences; array_bucket and **list_bucket** are buckets; set is a bag. **Positions:** start at 0; a bucket position is `[position1,…,positionN]`. bag keeps duplicates, set drops them | `psi/standin/list_bucket.esp:5` guesses a class "lost from KNOV's archive"; it is a SIMPOS class. Its `[N\|Rest]` path INFERENCE is confirmed | HIGH | READ (sub, 300 dpi) |
| 11 | **TM-090** p.53 (26) 4E-3 Edips; p.50-51 (25) 4E-4 transducer | **Macros** in clause syntax: `aaa_replace :- search('aaa'), !, replace(@), aaa_replace. aaa_replace.` `@` is an argument typed while the macro runs. Macros may not use meta-commands (undo, macro definition, mode switch). **Grammar:** BNF with regular right-hand sides, e.g. `digit ::= "0" \| … \| "9"`. Six token kinds; precedence is written `relation > operator`, also `>>`/`<<` | Replaces OURS rows `psi/readme/edips.md:38` (grammar form) and `:40` (the macro form `macro(t,[...])`). Contradicts `psi/edips.py:192` (`mode` allowed in a macro) | HIGH | READ (sub) |
| 12 | **TM-078** p.45 (22) 4E-9 §4, Fig. 2 (the lower half, not read on 12-28) | **File:** an FD class file is a header, a code part and an indirect-word part. **Code word:** an 8-bit tag plus 32-bit data. The top 2 (GC) tag bits relocate at IPL: `00xxxxxx` absolute, `10xxxxxx` relative, `01xxxxxx` an IWT element position. **Pair:** (IWT entry position, value to set). **IWT:** in main memory; a class keeps its entries across recompiles; KL0 follows the indirect pointers by tag | Adds the relocation codes and the pair format to the TM sweep's 4E-9 row (row 5). `docs/simpos/layers/FORMATS.md:175-176` still says "not held" | MED | READ |
| 13 | **TM-078** p.30-31 (15) 4E-2 resource management (1984) | **Processes:** `processor` (1 instance), `context` (63, one per PCB); PCB/EPCB; 4 ACBs. **Memory:** `area` (256: heap or one of 4 stack kinds); `page-map`; process creation in 4 steps. **Devices:** `disk-with-lrucache`, `flexible-disk`, `bitmap-display`, `keyboard`, `mouse`, `printer`, `console-CRT`, the control class `device-handler`, and **`io-message`**. An upper layer takes an io-message, fills in its parameters and buffer, sends it through the supervisor channel, and gets it back on completion | The first printed protocol for the io_message family. `docs/gaps.md:355` (CLS-disk_io_message) says no held report names it; 4E-2 names `io-message`, not the disk subclass | MED | READ |
| 14 | **TR-686** p.7 Fig. 14 | **Formulas:** `□(setLIFTstop ⊃ (¬setDirection U getDirection))`, `□(setFloorstop ⊃ (¬setDirection U getDirection))`, `□(setLIFTstop ⊃ ○◇getDirection)`, `□(setFloorstop ⊃ ○◇getDirection)`. **Automaton:** 5 states, as printed | An input/output pair for the tableau with no net needed. But the prover is Honiden's SA/Ada tool, which is not shown to be MENDELS's tableau | MED | READ (sub) |
| 15 | **TM-627** p.1-2 (1988, 5M-6) | A 2-philosopher MENDEL net. TSL `□(r11⇔○r12) ∧ □(r21⇔○r22) ∧ □◇(s11∨s12) ∧ □◇(s21∨s22)`. An 11-node model graph. The synthesized `trans(n(1),n(2),[],r11)` … list | Net, formula and automaton printed together, in MENDEL/88 notation (C15) | MED | READ (sub) |
| 16 | **TR-449** p.17 Fig. 6 (the 1989 UI); p.8, p.12 | **System Window:** `tsl>[]<>(fire([s11]) # fire([s12]))`. **TSL pane:** `domain(fire, [r11, …, s22])`, title `… save clear undo doit exit`. **p.8:** ASCII operators `~ & # => <=> [] <> @ $` | Shows formulas typed at `tsl>` in the System Window, as manual.j §4(3)[4] says. Bears on the keyboard-spelling question (`mendels_drives.md:2085`) as an older release (C14) | MED | READ (sub) |
| 17 | **TR-789** p.5 Fig. 4 | **Plant expert system, action part.** Methods データベース初期化 (DB init), データベース更新 (DB update), 変化点検出 (find changes), 評価知識候補選択 (select candidate knowledge), 評価知識決定 (decide knowledge), 知識評価 (evaluate knowledge), マクロ展開 (macro expansion). Place プラントデータベース (plant database); input and output ports | Probably the shape of the unheld exp92 net behind FGCS'92 demo 18 (`mendels_drives.md:2119`). Matching the labels to init_act, renew_DB, find_changes, trigger_klgs, eval_klgs is INFERENCE | MED | READ (sub) |
| 18 | **TM-1241** p.3; TR-792 p.5 | The method text form `method(name, exchange_term, in_states, out_states, in_slots, out_slots, in_ports, out_ports, priority) :- guard \| body;`, with a worked `method(move, …, normal) :- N1>0, … \| N2:=N1+1, …;` | A printed method body for the OURS DETAIL edit (C13) | MED | READ (sub) |
| 19 | **TM-090** p.40-41 (20) 4E-10 exceptions | Exceptions are classes under `event` (error, help, misc.). Each process keeps a stack-like `situation` of (class, handler) pairs. The handler is found by inheritance; if it fails, the next is tried, ending at event's default. catch/throw works by remote cut + fail; on_backtrack restores the situation | The catcher side of `docs/simpos/subsystems/gaps.md:226` (row 21), for the 1985 design | MED | READ (sub) |
| 20 | **TM-078** p.36-37 (18) 4E-5 world | A directory holds (name, object) entries plus dates, pathname and permission; paths look like `a1>b1>c1`. A permanent directory keeps a directory file on disk and acts as its cache | `docs/gaps.md:372` says no held report documents permanent_directory | MED | READ (sub) |
| 21 | **TM-503** p.58-68 (57-67) ch. 6 (PIMOS 1, 1988) | **Messages:** a KL1 vector; element 1 is the message ID, the last element the next message. FEP→body carries only integers and strings. **Meta-device:** `window/file/timer/ipl/symbol(?x,^status,?cdr)`. **Streams:** `listing` / `deleted` return a `next_filename` stream, ending fep#nil + fep#eod, then fep#abnormal. `getl` past the buffer answers `fep#continue`. **Timer:** `get_count` is ms since midnight | Confirms the vector form that `docs/fep_services.md:136` calls INFERENCE. Gives PIMOS-1 senders for 230, 234, 236, 400 and 500, which `fep_services.md:293-294` lists without one: a version difference | MED | READ (sub) |
| 22 | **TM-503** p.54-56 (53-55) | 64 PEs and up to 4 FEPs. The CSP loads IPL code into every PE over the maintenance bus and **sets the network path table** | Multi-PSI lineage for `docs/gaps.md:102` (BOOT-16's producer) | MED | READ (sub) |
| 23 | **TM-261** p.1-2 (7-8) | **"D_code (Designated Code)"**: firmware-use instruction sequences in a fixed memory area, called by the unification firmware. Also: next_element with a 4-word structure frame; the TI trace flag; `tracer(Opcode,Id,Code,Argvect,Cadr)` | Expands "D-code", which `docs/gaps.md:94` uses without defining | MED | READ (sub) |
| 24 | **TM-213** p.1-2 (9-10) | **Address:** 3-bit area, 19-bit page, 10-bit offset (1K-word pages), with per-process table bases. **Gray page:** the **last** physical page given to each area; the three stack gray pages are shared | Supports the page-map INFERENCE in the crePROC notes (`ref/psi3/README.md`). Contradicts the 12-28 sweep (C1) | MED | READ (sub) |
| 25 | **TM-232** p.2 (6) | "The dedicated PSI-II assembler, made with the ported general assembler, is also ready on PSI" | So a TR-021-form machine-definition file existed for PSI-II: the premise of MC-ACQ-1 (`docs/gaps.md:150`) | MED | READ (sub) |
| 26 | **TM-572** p.1-2 (31-32) | `jump_unless_less_than`; `fast_mode` with `fast_try`/`fast_retry`/`fast_trust`; `get_variable_t`, `get_value_t`, `put_value_t`; Kcomp times | A second print of the fast family (TM-661), and the PSI-II mnemonic for `psi/kl0_opcodes.tsv:43` | MED | READ (sub) |
| 27 | **TM-090** p.54-55 (27) 4E-2; p.44-45 (22) 4E-7; p.42-43 (21) 4E-8 | **1985 login menu:** [experts] debugger, editor, file-manager; [media] window-manipulator, network-manager; [etc.] login, help. Login ends the previous user's experts. **Compiler:** ESP compiler + composer + KL0 compiler; source registered as `ClassName.ESP`. **Manipulator menu:** SHOW, HIDE, SHOW(MENU), SELECT(MENU), RESHAPE, MOVE, EXPAND | Dated rows for the menu table in `docs/simpos/subsystems/shell.md`, for `librarian.md:194-203`, for `window.md`, and for `subsystems/gaps.md:228` (row 23) | MED | READ (sub) |
| 28 | **TR-556** p.3, p.5 | Reductions are the only resource. A report is sent when consumption **nears** the limit | Against `docs/pimm_semantics.md:680` (OURS: "when none is left"); agrees with VPIM's supply unit | MED | READ (sub) |
| 29 | **TR-327** p.8-9 (7-8) | Cache commands R, W, DW (direct write, no fetch), ER (exclusive read), RP, LR, UW, U; states EM/EC/SM/S/I | A cross-check for the TR-709 CU codes (another agent's item) | MED | READ (sub) |
| 30 | **TR-741** p.10 Fig. 6, p.10/15; **TR-879** p.25, p.28 | **Nets:** the Robot net as a sketch, with the deadlock trace get_r → put_e → get_r and `f = GF(get_r ∨ put_e ∨ get_e ∨ put_d)`. **Screens:** the title bar reads "… Ver. 4.0"; the message window shows `*: Current TSL string:empty` | Adds the net layout and deadlock trace to row 1. Supports "Ver. 4.0" for the FGCS-era figure (`mendels_drives.md:2162`) | LOW | READ (sub) |
| 31 | **TR-353** p.5 (4) §4.2 (Chikayama, 1988) | A resource a process holds (an open file, a DB lock) is registered with the process object. When the process ends, process management sends each resource the same "release" message (the selector is not printed) | Agrees with `psi/standin/as_resource.esp:9-41`. A second print, with TR-285, for "Termination cleanup is not stood in" (`:41`); still no selector | LOW | READ |
| 32 | **TR-353** p.6-7 (5-6) | The window system first ran in July 1984, taking seconds per echoed character. By FGCS'84 it was over 100× faster, partly (≈3×) from ESP firmware support. A method call costs ≈3 local calls | History | LOW | READ |
| 33 | **TM-078** p.11 (8) 1B-5 (PSI-I firmware, 1984) | **Built-ins:** `initialize_process` (process number, start code, first of the 4 stack areas); `set_process_control_block` (a 4-word PCB vector and a process number); `change_process` (unconditional switch); `trap` (a 4-word cause vector and an interrupt index). **Interrupts** are polled at KL0 predicate boundaries | PSI-I lineage for `psi/kl0_opcodes.tsv:172` and `:176` (set_pcb_entry INFERENCE; PSI-I's PCB is 4 words, PSI-III indexes up to 31) | LOW | READ |
| 34 | **TM-078** p.40-41 (20) 4E-7 network (1984) | node / socket / cable / plug. Three modes: machine; process ports/channels; remote objects through a proxy object and process (after CMU ACCENT) | Already in `docs/lia_net.md:111-121` (4D-9, 1986) | LOW | READ |
| 35 | **Lineage only.** TM-210, TM-263, TM-211 p.1, TM-503 ch. 4 / p.69-71 / p.89-90, TM-626, TM-144, TM-1241 p.5 | PSI-II word = 2 GC bits + 6 type bits + 32 data bits; 1024 opcodes; KL1-B (1987); FEP classes; MRB = one tag bit; 1988 GARNET prompts; MENDEL (1985) | Already covered (`psi3_hw_spec.md:69-71`, `KL0.md:28`) | LOW | READ (sub) |

**Nothing relevant on reading:**

- PSI-I hardware and performance: TR-045, 052, 075, 112, 142, 219.
- Multi-PSI (deferred): TR-393, 487, 563.
- PIM caches, overlapping TR-327: TR-247, 436, 656.
- TR-493: KL1-B on PIM; the VPIM source is held.
- Already in `literature_gaps.md:1398`: TR-354, TR-907.
- TR-569 p.64-66: a KL1 utility list.
- TR-760 / TR-779 (twins): match only DONE rows.
- TR-785: Metis algebraic specification, text only.
- TM-623, TM-625: overview figures.

**Caution:** each number has a TR and a TM PDF, and they are unrelated. For example
`tm0500` and `tm0785` are not the MENDELS reports.

## 4. Contradictions (our file:line against the page)

| # | Our line | What it says | What the page says |
|---|---|---|---|
| C1 | `docs/trtm_sweep_TM_2026-12-28.md:33` | a gray page "heads every area" | TM-213 p.2: it is the **last** physical page given to each area; the 3 stack gray pages are shared |
| C2 | `psi/readme/system_tracer.md:25` | Sato et al. 1984 is not held | It is held: TM-078 p.46-47 (row 4) |
| C3 | `psi/standin/interpreter.esp:3`, `:24` | no part is printed; on_backtrack is refused | TM-090 p.48 prints interpret/execute, including `on_backtrack(interpret(X))` |
| C4 | `psi/standin/priority_channel.esp:3` | "no report names it" | TM-078 p.33 Fig. 2 names it |
| C5 | `psi/kl0_opcodes.tsv:225` | Id is "a number (OURS)"; "no held text prints its rule" | TM-354 prints the rule; Id identifies the created alternative |
| C6 | `docs/gaps.md:427`, `:444` | "confirm it is a built-in" | TM-354 calls on-backtrack/2 and absolute-cut/1 built-ins (組込述語) |
| C7 | `psi/edips.py:192`; `psi/readme/edips.md:40` | `mode` is allowed in macros; macros are `macro(t,[...])` (OURS) | TM-090 p.53: macros are clauses, with no meta-commands |
| C8 | `docs/gaps.md:372` | permanent_directory: no held report documents it | TM-078 p.36-37 does |
| C9 | `docs/simpos/subsystems/gaps.md:59`, `:116`; `docs/simpos/layers/FORMATS.md:175-176`; `docs/named_not_held.md:388-392`; `docs/simpos/subsystems/file_system.md:406-407` | 4E-6 / 4E-9 / 4E-2 / 4E-7 / 4E-8 (IPSJ 29th) are not held | All are in TM-078 (pp. 38, 44, 30, 40, 42). Already noted on 12-28; the lines are unchanged |
| C10 | `docs/named_not_held.md:315` | TR-061 is CITED-ONLY | It is on disk and used (`reconstruction_survey.md:163`) |
| C11 | `docs/pimm_semantics.md:680` | the report is sent when none is left (OURS) | TR-556 p.5: when consumption nears the limit |
| C12 | `psi/kl0_opcodes.tsv:176` | TR-044 prints `set_process_control_block(Process, PCB)` | TM-078 p.11 says "the PCB data (4-word vector) and the process number", which does not fix the order. Undecided |
| C13 | held `example1.mdl`, as in `psi/test_mendels_drive.py:1166` | `method(t1,[s0],[s0],[],[],[],[],exp)`: 8 arguments, priority `exp`/`nor` | TM-1241 p.3 and TR-792 p.5 print 9 arguments: an `exchange_term`, and priority spelled `normal`/`express`. The held `object_mdl.esp:1296` maps `priority(express,exp)`. A version difference, or the held text omits the exchange term; not checked |
| C14 | `psi/readme/mendels_drives.md:2085` (the held 5.0 operator table `** @@ <> ~~ && ### =>`, one-argument `domain([…])`) | — | TR-449 (1989) types `[] <> @ ~ & # =>` with `domain(fire,[…])`. An older release, so its spellings are not input for 5.0 |
| C15 | — | — | TM-627 p.2 and TR-449 p.12 print different node numberings and edge lists for what may be the same 2-philosopher net. Neither is a fixed oracle until the nets are matched |

Not a contradiction: `docs/fep_services.md:293-294` (no PIMOS 3.6 sender for 230 / 234 /
236 / 400 / 500) and TM-503, where PIMOS 1 uses them. That is a version difference.

## 5. Pages that look relevant but could not be read (for a later pass)

A page is listed here for either reason:

- its image is illegible at 300 dpi;
- it is a hit page whose OCR is mostly noise (fewer than about 40% recognisable words or
  kana), and it was not opened.

| Page | What is unreadable |
|---|---|
| TM-078 p.43 Fig. 1 | The 1984 file class hierarchy (`as_instance_*_file`, `instance_heap_file`, `instance_table_file`, `directory_file`, ...). Too faded to read at 300 dpi. It bears on the `CLS-*` file rows and `file_system.md`; needs a better scan |
| TR-792 p.25-29 (Fig. 9, 11, 13, 14) | The lift-system nets and matrices. TM-1241 p.7: lift nets at 96 ppi |
| TR-449 p.21-22 (Fig. 10) | The nets |
| TR-785 p.3 | — |
| TM-210 Fig. 2 | The dispatch memory size (3K or 8K) and the MIR bit numbers. *Since read (2026-12-31) on its held twin IPSJ 113880 PDF p.2 (folio 150), at 400 dpi: 3K, MIR 52..0 (`pu_acquisition_targets.md`)* |
| TM-353 Fig. 2 | The second word's tag, and the sixth word's label |
| TM-503 p.64 Table 6.1 | Rotated, with tight cells. *Corrected 2026-12-31: PDF p.65 (folio 64), and it is the `#pimos_binary_file` file-version open table, not an FEP message table; since read on the image (`deep_sweep_phase2_followup_2026-12-30.md` §B)* |
| TM-090 p.53 Fig. 1(E) and p.73 | Small print. *Corrected 2026-12-31: Fig. 1 (A)-(E) is on PDF p.52 (TM-090-26); since read on the image (`deep_sweep_phase2_kl0_edips_2026-12-30.md` item 14)* |
| TM-078 p.33 | The line style from priority_port to priority_channel |
| TR-327 p.10-11 (Table 2) and TR-478 p.5-6 | Read in OCR only. *Corrected 2026-12-31: TR-478 pp.5-6 are the merger (Figs 2-3, and Fig. 1's clauses on p.6), not the cache; p.6 since read on the image (`deep_sweep_phase2_followup_2026-12-30.md` §B). TR-327 p.11 Table 2: phase 2 row 24 and C17* |

Japanese pages in general: tesseract at 200 dpi mangles kanji (the OCR of TM-078 p.42 is
about half noise), so a grep for a Japanese term misses many pages. Before any "not
found" claim, OCR the candidate pages again at 300 dpi.

## 6. What is left

- Let the OCR finish (§1). Then run `queries.py` and `match.py` again and read the new
  top pages, using the df ≤ 4 / not-DONE rule from §2.
- The edits in §4, each by the owner of its file. The MENDELS rows (1-3, 14-18, 30) need
  an owner choice first: which printed net and formula replace the OURS ones.
- The held image-only FGCS, IPSJ and web literature is queued after the TR/TMs. It was
  searched before with `tools/ocr_grep.py`, so it comes later.
