# PAPYRUS (papyrus): the ninth SIMPOS-only application (2026-12-10)

PAPYRUS, the program generation system (IFS No.23,
`solver-prover/simpos/papyrus.tar.Z`, ICOT 1992), is a proof editor for
constructive logics on PSI-II under SIMPOS 7. You type a theorem, expand
its proof (by hand, or with a prover program), and extract a program.

- Code: `psi/papyrus.py` (install, run, report). The stand-ins are in
  `psi/standin/`.
- Test: `psi/test_papyrus.py`. Injections: `tools/injections/papyrus.json`.
- The archive is read in memory only. Nothing from it is in the
  repository. The test pins ASCII fragments and counts. Without the
  archive on disk, the session tests are skipped.

Labels as in `tools/agent_rules.md`.

## Verdict

**2026-12-27: PAPYRUS runs with its execution system, to the manual's
end.** Manual 3.9 whole, 3(b)'s execute on P_TERM on PIMOS, and 3.7's C-x
C-z; and ICOT's own saved proofs `imp_test` and `primes` loaded, extracted
and executed. RUNS-MATCHES for imp_test's program against the one ICOT
saved (HELD) and for 3.9's against the printed extraction rules (p28);
RUNS-NO-ORACLE for the rest: the manual prints no program and no execution
window. See "The execution system (P_TERM on PIMOS)" below. Save, press
and Delete match the proof ICOT saved ("Save, press and Delete"). What follows is the state before it.

**RUNS-NO-ORACLE from manual 3.1 ("PAPYRUS" in the system menu) through
manual 3.9 step 1 (the definition window, seT up) and step 2(a)-(b) (Load,
structure mode, the Prover call), DO IT, "Proving success !!", the types
of a and b asked, and the proof pressed (`*1.` before goal 1).** The
stop of the F6 eleventh milestone (2026-12-12), the main text pane drawn
blank after the prover, is fixed (window clean-up milestone, 2026-12-13:
basic_window.esp show/1 no longer clears an inferior already shown;
psi/readme/window_m8-m11.md). **Manual 3.9 is now driven to its last
step (filter-class milestone, 2026-12-14; FINDINGS "The filter classes"):**
Extract (STRUCTURE menu) writes "Extracting start ..." and "end." (manual
3.5) through the filter classes system_filter##nj (start route) and
system_filter##implication_logic (manual route), RECONSTRUCTED-FROM-MANUAL
(not held), and execute writes "Put program to executor ..." and "fail!":
the held p_term_execute put/2 needs the P_TERM execution system's device
open, which nothing here starts (manual p30: "if the execution system is
created"). The manual names no step after execute. After the press the
pane shows `*1.` (since 2026-12-14, the Pmacs follow-ups,
docs/simpos/subsystems/pmacs.md §9.6 (d): pmacs_window refresh/1
redisplayed the window's first buffer, not the proof buffer the editor
visits; prover_do_it, extract and execute each +48 dots, the `*`). The
stops before
it (pmi 31, pmi c6, pmi ce, the unread held clauses) are recorded in
the route bullets below.

Two routes are scripted (`psi/papyrus.py --route`):

- **`manual`** (manual 3.9, owner decision 2):
  - deFinition opens the DATA BASE MANIPULATOR. Macro, Compile,
    `me:demo>MACRO>implication_i.mac`, user `system`, class
    `implication_logic`, RETURN for the nature: "compile succeed. end of
    compile" (1(a)i-iv). The class list then shows `implication_logic`
    under `user : system`.
  - Type and Extract compile the same way (`implication_i.def` with
    Macro> `implication_logic`, `implication_i.ext`). Exit.
  - seT up (two clicks: the first only selects the window), default: the
    setup sheet shows the papyrus.init values (logic `system(nj)`, prover
    `call_nj`, parameters `{20}`). The logic field is set to
    `implication_logic`, do_it (1(c)).
  - Load, `implication`, `a=>(a=>b)=>b`, RETURN, RETURN (the type and ext
    definition classes are made from class terms, decision 1), `prop` for
    a, `prop` for b (2(a)). Structure mode: the STRUCTURE menu (Delete,
    refresh, Prover, tRee, Extract, execute, press).
  - A right click on goal 1 (2(b)), Prover: " - prover - Please input by
    prover menu." and the label menu (DO IT, ABORT, CLEAR, ALL ON). DO IT:
    "Proving start ...".
  - **The stop:** `opcode: pmi 31 (papyrus##nj_prover @278)`, called from
    `call_nj @60` and `my_prover @1a3`. @278 is the first cell of the
    held `trans_parameter/2` (PROVER/nj.esp.1:359,
    `trans_parameter({N1},A1)`), whose first argument is the prover
    parameters `{20}`. This is an owner question for kl0.py (F6's file),
    below.
  - **Since the F6 sixth milestone's rows reached master (merged
    2026-12-11 with the F6 eighth milestone):** pmi 31 is get_vector_1
    (decision 1 below, done by F6), and the prover runs on. The stop is
    now `operand: papyrus##nj_prover @879: pmi c6 on int: only unbound,
    atom, list and vector are witnessed`, from `nj_prover @614`, `@32`,
    `call_nj @60`. @878 is the held `big/2` (PROVER/nj.esp.1:170-177;
    `big(1,_):-!,fail;` is its second clause): `e4 02 00 19`, then pmi c6
    switch_on_term on A0, an integer. kl0.py's c6 row refuses an integer
    (not witnessed). The cc chain after it (@87c `cc 00 00 14`, the
    integer 1) suggests an integer takes the constant target as an atom
    does (INFERENCE, not adopted: a kl0.py question for F6). The screens'
    dots are unchanged (test_manual_route).
  - **Since the F6 ninth milestone (2026-12-11, decision F6-6):** an
    integer takes c6's constant target. Witnesses: syspsi's SWT words
    (the integer's case row 0ce6 is the atom row's word, ending at the
    atom row's end) and the held compiler's layout (integer keys in c6's
    constant chain here, in mu_prover @1011, tree_editor @dd and pimscsi);
    ref/psi3/README.md "Ninth milestone". The prover runs past big/2. The
    stop is now `operand: papyrus##nj_prover @15c: pmi ce, element 0
    {=>,{a,1},{b,1}}: only unbound or an atom is witnessed`, from
    `call_nj @60`, `my_prover @1a3`: a switch_on_vector on a vector whose
    element 0 is itself a vector. kl0.py's ce row takes only an unbound
    or atom element 0; what takes the miss target is unsettled (a kl0.py
    question for F6). The screens' dots are unchanged.
  - **Since the F6 tenth milestone (2026-12-12, decision F6-10):** a
    bound element 0 that is not an atom gives ce the key N, the vector's
    length, as an integer (the held compiler's integer keys after a ce,
    kappa PCPADDCOMP.ESP:602 / PCPOROPE.ESP:107, and alpha_unify/3's own
    `cc 03` with 2 here; syspsi EVCT's element-0 rows; ref/psi3/README.md
    "Tenth milestone"). alpha_unify/3 (nj.esp.1:235-253) runs, and the
    prover finishes: the INPUT pane shows "Proving success !!", then
    "undefined type :" / "ain" and the prompt "1;1Input Type >", where
    the editor waits for a key (the run's end: every process waits; no
    kl0 stop). What the manual expects after DO IT was not compared
    (open). Screen `docs/simpos/screens/papyrus_17_prover_do_it.png`.
  - The prover was handed `{[], a=>((a=>b)=>b)}` (the term
    `{=>,a,{=>,{=>,a,b},b}}`, OBSERVED with a send trace), with
    `cap_type##implication` as Sigma and `system_macro##nj` as Macro.
    nj_prover's own clauses match `F=>G` (nj.esp.1:49), so the shape is
    what it reads.
  - **Since the F6 eleventh milestone (2026-12-12, decision F6-16):**
    the "undefined type : ain" above was "undefined type : a in 1;1"
    (the "a" / "in" line break is the cosmetic one below): the `prop`
    typed at Load for a had gone to the theorem itself, because `=>` was
    not expanded (the macro class stays `system(nj)`, and its held data
    was not read), so `a` was never given a type. kl0 now reads the
    clauses held in the .pak records (`kl0.load_held_clauses`, FINDINGS
    below): `system_macro##nj` has `A => B <- (=>)^A^B`, Load asks the
    type of a, then of b, as manual 3.9 2(a)vi-vii prints, and
    `cap_type##implication` holds data(a,prop), data(b,prop). After DO IT
    the prover writes "Proving success !!" and the main editor waits for
    a key. **New stop (FINDING, the window stand-ins):** the main text
    pane is drawn blank after the prover. The held
    `set_result_to_buffer/4` (my_prover.esp:183-195) presses the new
    since block and puts the press mark `*` before goal 1
    (my_press.esp:83-86), then `show/1`s the text window. The proof
    buffer's text is intact: `*1.` / `a=>(a=>b)=>b.` (25 codes, MEASURED
    with a dump of the papyrus##proof_buffer after DO IT), the held press
    mark before goal 1. So the blank is the stand-ins' drawing: the text
    window is an inferior of main_editor_window, which the coordinator's
    raise does not restack, and its pane is not redrawn. A click in the
    pane does not redraw it; `refresh` (STRUCTURE menu) stops at
    `papyrus##main_text_window:message/2` (no stand-in). Manual 3.9 step
    3 (Extract, execute) is next.
  - **Since the window clean-up milestone (2026-12-13)** the pane keeps
    goal 1, and Extract stopped at `library get_class_object/3:
    system_filter##implication_logic is not loaded` (my_extract.esp
    current_filter/2).
  - **Since the filter-class milestone (2026-12-14):** Extract (3(a))
    writes "Extracting start ..." and "end."; the held cc_trans realize/4
    turns the proof term into lambda(X,lambda(Y,app(X,Y))) (app(Y,X) here until 2026-12-27) with
    cap_ext##implication (which inherits system_ext##implication_logic),
    the reconstructed filter keeps it (already normal), and the buffer's
    set_program/2 stores it (OBSERVED with a send trace). execute (3(b))
    writes "Put program to executor ..." and "fail!". The editor then
    waits for a key (the run's end). Screens papyrus_18_extract.png,
    papyrus_19_execute.png.
- **`start`** (papyrus.init's logic `system(nj)`, no step 1): Load, the
  name, the theorem, RETURN, RETURN. Until the F6 eleventh milestone:
  "undefined type : true", `prop`, "Error : apply(true,a=>(a=>b)=>b)",
  because the held nj type data was not read. Now (the held clauses
  read) the route is the manual route's from Load: a and b typed `prop`,
  structure mode, Prover, DO IT, "Proving success !!" with nj's own type
  and macro data, and the same blank pane. Since the filter-class
  milestone (2026-12-14) Extract goes through system_filter##nj and
  execute ends as on the manual route; the program is the same. Load no
  longer writes "filter class(system(nj)) does not exist." (the held
  editor_lib.esp load_system_main/6 warning), so from Load on the two
  routes draw the same dots.

The macro class stays `system(nj)` on the manual route, as the manual's
1(c) sets only the logic. Setting it to `implication_logic` too (tried)
changes nothing up to the stop.

## The execution system (P_TERM on PIMOS), 2026-12-27

`psi/papyrus_link.py` (harness `psi/app_link.py`), test
`psi/test_papyrus_link.py`, tapes `psi/app_tapes/papyrus_manual.json`,
`papyrus_imp_test.json`, `papyrus_primes.json`.

    python3 psi/papyrus_link.py primes live SNAP --record TAPE --shots OUT
    python3 psi/papyrus_link.py primes replay psi/app_tapes/papyrus_primes.json

SNAP is `ref/native/export_image.py`'s of PROMPT.pkl (50 s once). A live
run takes 20 s (manual), 8 s (imp_test), about 110 s (primes: Load draws
the proof's 19,000 characters).

**The route (HELD, INSTALL's last part).** At PIMOS's shell `cd`,
`load("plib")`, `load("papyrus")` (both `Load Succeeded`, 14 modules),
`listener &`; in the Listener `program_executor.`, which opens the string
I/O device `papyrus##p_term_execute` (601) and asks it for a program (620).
Execute puts the extracted program there. P_TERM opens its EXECUTION
WINDOW, prints `Program term = ...`, opens a window for each port of the
program, runs it, prints `*** end of execution ***`, and on RETURN closes
them and asks for the next program. OURS: `setenv task:package=work`
typed first (the package `pimos` refuses the modules, as for every IFS
row), and the directory `P_TERM>KL1_SAV`, where INSTALL's step 2 puts the
files; its `cd "demo>KL1_SAV"` names no directory of that tree. The
Listener, the EXECUTION WINDOW and the ports are windows of the PSI (104),
swept with the mouse where the program asks (the places OURS).

| session | program | result |
|---|---|---|
| manual (3.9) | `lambda(X,lambda(Y,app(X,Y)))` | the printed rules' (p28: imp_intro `lambda(C,E)`, imp_elim^C^D `app(D,C)`) |
| imp_test | `lambda($$atom$B249,lambda($$atom$B24C,app($$atom$B249,$$atom$B24C)))` | RUNS-MATCHES: equal to the program saved in cap_proof##imp_test, atom for atom |
| primes | `[in(win),app(mu(lambda(..` | 2 3 4 5 9 7 0 typed in `win` (OURS): `2357` in `win2`, `OK` in `win3` |

`primes` is a proof in the logic mu, the one INSTALL means ("If you use
the logic mu, and want to execute a program which is extracted from the
proof of logic mu"). Its program keeps the primes so far in a list, writes
a number no member divides, and ends at 0. The 2026-12-14 text of this page
gives 3.9's program as app(Y,X); that was read when every new_atom/1 had
one name, and is wrong (the logic system(nj), route `start`, has the other
rule, `imp_elim^A^B <- app(A,B)`, EXT/nj.ext).

**What stopped it, and the fixes** (all in shared files unless named):

1. *new_atom/1's name.* Every new atom was `$new_atom`, so a program sent
   as text lost which variable was which. HELD: cap_proof.pak holds 29
   names `$$atom$B2C4` (`$$atom$`, four hexadecimal capitals, runs of
   consecutive numbers), and s_evaluate.kl1 tests for `'$$atom$B995'`.
   Now so (kl0.py op_new_atom); the count from C000 OURS.
2. *A fact's answer is of stack vectors* (kl0.py dynclause,
   load_held_clauses; apps_simpos.py assert/retract). They were heap
   vectors, and the held system_filter##mu's replace/4 substitutes through
   stack_vector/2 only: primes' program kept the proof's variable `v_1`
   and PIMOS stopped with `illegal_input_at_arg2` at the second number.
3. *getl/2 of a standard_io_buffer fails with nothing unread*
   (mendels_simpos.py). It gave "" for ever; HELD: prover_menu.esp and
   manipulator.esp getl_all/2 read until it fails (Load of a proof with
   lemmas did not end). Not told apart: an empty line written last.
4. *Sweeps queue* (standin/coordinator.esp sweep_window/2). P_TERM asks
   for all its port windows at once; the last one took the dialogue and the
   others waited for ever. First asked, first swept (OURS).
5. *The installed classes are saved* (librarian_simpos.py check/3,
   Machine.saved_classes). HELD: INSTALL 6. So Load finds a held proof.
6. *get_class_object/3 fails on a class that is not there* (kl0.py).
   HELD evidence, open decision 5.
7. *return_to_original_buffer/1* for 3.7's C-x C-z (papyrus_link.py,
   RECONSTRUCTED-FROM-MANUAL 3.7: "the buffer created at activation of
   PAPYRUS").

**OBSERVED, not changed.** The EXECUTION WINDOW stays on the PSI after
PIMOS closes its device (60): the held front end answers 1 and keeps the
window, as MENDELS's closed PIMOS windows stay.

**The manual's other menu items**, tried once each on the loaded imp_test
(2026-12-27, not pinned): Utility, lemmA, Mode and tRee open their menus
without a stop (what follows inside them was not tried); Help shows the
held help.txt and refresh runs (papyrus.STANDIN_ADDS). Save, press and
Delete: below.

Injections: `tools/injections/papyrus_link.json`, the observed sets in it.

## Save, press and Delete, 2026-12-27

Test `psi/test_papyrus_edit.py` (about 20 s); routes `save`, `press`,
`press_open`, `press_all`, `delete` of `papyrus.py run --route`. The oracle
is HELD: cap_proof##imp_test, the 25 fields ICOT's Save wrote, with the
proof's text and the place of every goal and reason in it.

| done to the loaded proof | saved |
|---|---|
| Save (3.3.5) | RUNS-MATCHES: ICOT's 25 fields |
| goal 1;1;1's reason pressed, opened, Save | the same text and places; the program given up (the held reset_down_data/1) |
| goal 1;1;1's reason pressed, Save | its text gone, `*1;1;1.`, every other place moved with its text |
| Delete, yes, Save | the reason gone |

The goal tree is compared after moving each reason's place from beside the
goal's to the reason's end: ICOT saved this proof with an older PAPYRUS, whose
form the held stack_goal.esp reads as "%%%%old format".

Fixed: library_utility catalogue/3 puts a class in the package set_package/2
gave (Save's class went to `user`), and assert/3 with a bare name means the
class just catalogued (INFERENCE); the text buffer's
regions follow the text put in and cut out, also through a narrowing
(standin/editor_text_buffer.esp; the rule at a region's start HELD USAGE,
my_press.esp and my_pdl_print.esp); buffer_region replace/2; delete/3 with
its third place unbound; size/2.

**TR-809 (2026-12-28).** "PAPYRUS" (ICOT, 1992; read as page images) works
manual 3.9's example and prints the finished proof (Fig. 11). RUNS-MATCHES:
route `proved` runs 3.9 whole, opens the proof the held prover made and saves
it; its 21 lines are the figure's but for the blank below
(`test_papyrus_edit.py` Figure11). ICOT's saved imp_test is the figure letter
for letter, the indents not compared. Its files for the example (folio 16 and
Fig. 10, folio 17) are the held implication_i ones but for this: the class is
named implication_logic (as here, by the manual), its program rule for
imp_intro gives `lam(C,E)` where the held file has `lambda(C,E)`, and the held
type file has bot and not_elim too. It prints no execution window and nothing
on "fail!".

**FINDING: a blank before a bracket.** ICOT's text has `          (a=>b)=>b.`
and `a=> (a=>b)=>b.`: SIMPOS's writer puts a blank before the bracket of an
operand, also where a line begins with one. Ours does not, so the whole
proof pressed and opened is one character shorter (open decision 8).

Injections: `tools/injections/papyrus_edit.json`, the observed sets in it.

## The run

`python3 -I psi/papyrus.py run [--route start|manual] [--png DIR]
[--report]`; `start` about 3 s, `manual` about 10 s.

The installation (INSTALL, HELD) is done before login:

- The ten held `.pak` files are loaded by `psi/librarian.py`.
- The text files are put under `me:demo`.
- login.com gets the define, `package :- papyrus.` and the PAPYRUS item
  (the places are OURS).
- The five fonts are placed through `fuzclust.f822_of`.
- `manual` only: the expansion rule class (manual 3.9 1(b)) is compiled
  from the held `RULE/implication_i.esp` text, with its class name
  replaced by `implication_logic`, into `system_pr_ref`, and added to the
  library before login. OURS: the manual has the user compile it with
  the Librarian; that window is not scripted here.
- Both routes (since 2026-12-14): the filter classes system_filter##nj
  and ##implication_logic (`psi/papyrus_esp/system_filter.esp`,
  RECONSTRUCTED-FROM-MANUAL, FINDINGS) are compiled into `system_filter`
  and added to the library before login (OURS time).

The scripts (`SESSION`, `TRUE`, `AB`, `STEP1`, `PROVE` in papyrus.py; the
coordinates MEASURED on the drawn screens). A click in INPUT before
typing is OURS (the keys go to the window last clicked, see the key
routing below).

## FINDINGS

- **The filter classes (filter-class milestone, 2026-12-14).** The held
  system_filter.pak holds one class, `mu`, while system_type, system_ext,
  system_macro and system_pr_ref each hold `nj` and `implication_i`
  (MEASURED, `papyrus.py packages`). The manual's "filter class" (p16:
  "Name of the filter that converts the extracted program ... The
  initial value is that for "logic"", PRINTED) and 3.8.2 (p26-27:
  `:evaluate(Class,Program,Out)`, "Optimize the extracted program", the
  package user name + "_filter", PRINTED) give the classes' names,
  package and interface. RECONSTRUCTED-FROM-MANUAL in
  `psi/papyrus_esp/system_filter.esp`, compiled into system_filter by
  `papyrus.filter_classes` before login (OURS time). The body is
  INFERENCE: each hands the program to the held system_filter##mu's
  `:evaluate` (P_TERM/ESP/mu_filter.esp), whose evaluator takes exactly
  the term language EXT/nj.ext produces (lambda, app, proj(N) on
  [pair,A,B], [l,[A,nop]] / [r,[nop,A]], select, mu(lambda(..)) from
  wf_ind, nop); EXT/implication_i.ext produces only lambda and app. It
  runs on kl0 unchanged: test_filter_classes reduces app(lambda(x,x),c)
  to c, app(proj(2),[pair,a,b]) to a, select(l,a,b) to a, and keeps
  manual 3.9's program.
- **The rival reading: no filter at all (owner decision 5 below).** The
  held caller has a fallback: my_extract.esp `filter(_,Program,Program)
  :- !;` after `filter/3`'s clause through current_filter/2, which ends
  in `:get_class_object(#library,Package##Class,Object)`. With the
  shipped papyrus.init (logic system(nj)), the held Load already warns
  "filter class(system(nj)) does not exist." and goes on (editor_lib.esp
  load_system_main/6; manual p23 3.3.6 "If there is no relevant file, a
  warning message is output"; manual 3.9 step 1 builds macro, type, ext
  and rule classes, never a filter). So the 1992 system probably ran
  Extract with no filter class, through that fallback, which needs
  get_class_object to FAIL on a class not loaded. kl0 raises there
  (`library get_class_object/3: ... is not loaded`; fail or raise is not
  known, gaps.md librarian row 1), and the system menu's refused items
  rely on the raise. OBSERVED in a private copy (a scratch hook making
  that one miss fail, nothing committed): Extract writes "end." and
  stores the same program and execute
  writes "fail!", as with the reconstructed classes. The two readings
  differ only on a program with a redex (not manual 3.9's).
- **The INPUT pane's line breaks are a stand-in fault, with a PRINTED
  witness.** Fig. 18 (manual p23, a screenshot) shows "Loading proof ...
  End." on one line: the held my_load.esp writes it as
  `:write_line(PE,"Loading proof ...")` then `:write_string(PE," End.")`,
  and write_line is input_editor.esp's `:putl(Window,String)`. So in this
  window putl starts the line and the next putb continues it. Our
  pmacs_window stand-in ends the line instead, which gives "Create" /
  "type definition.Nature >>", "end of" / "compile", "a" / "in" and
  "end.Put program to executor ..." (the cosmetic entry below). Not fixed
  here: pmacs_window.esp is shared window code another agent is editing.
- **The STRUCTURE menu's last item.** Fig. 17 and Fig. 18 (manual p22-23)
  end the STRUCTURE menu with `macrO`; the held EDITOR/structure.esp
  (and papyrus.pak) has `press`. The screenshots are of an earlier build
  than the 1992 code; ours draws the held menu.
- **What 3.3.4 5(e) shows after DO IT.** "When automatic theorem proving
  ends successfully, the results are output" (manual p22): the proof in
  the main pane. The held set_result_to_buffer/4 presses it (`*1.`), and
  our pane shows `*1.` (fixed 2026-12-14 in the Pmacs stand-in, pmacs.md
  §9.6 (d); before, `1.`).
- **The held asserted clauses (read since the F6 eleventh milestone,
  decision F6-16).** The logics' type, ext and macro data, the held
  proofs and lemmas are held as one block per clause after each class's
  template (MEASURED, 309 blocks in 26 classes of the ten packages):
  a code object `1b00, L, h1, h2, id` whose one predicate is the clause
  compiled (`pmi c2` try_me_else, the head code, `f0` proceed or `fe`
  fail, `fd` JMPEXT on to the next clause), then its trailer with the
  clause as a term after `1b00 n 1d00` (each variable occurrence numbered
  apart, so the term does not show the sharing) and its constants (the
  pool, cells 5..). The last block of each predicate is `P(_,..) :- fail`.
  `kl0.load_held_clauses` reads a ground clause from its term (124) and
  runs a clause with variables once from its held code on fresh
  arguments (155), checked against the term's shape, into kl0's dynamic
  store (30 chain ends skipped). HELD (the term, the code); the storage
  OURS. The record's order is the source's reversed (TYPE/nj.def's prop
  .. wf_ind is held wf_ind .. prop); the clauses are tried in the
  chain's order, which is the source's: every clause's `pmi fd` lands on
  its cell 4, the `8c00 off id` link to the clause before it in the record
  (309 of 309), the template's on its pool cell `8c00 n` (30), and the
  last block names itself, the chain's head (INFERENCE; kl0.py "The 8c00
  word"). The session's own compile of TYPE/implication_i.def asserts in
  the source's order too. Rival: the record's order
  (`kl0.HELD_CLAUSES_RECORD_ORDER`; the routes do not tell them apart, the
  test's key sequence does). The compiled heads hold no
  ``(X): HELD evidence for `apps_simpos.unquoted`'s reading of assert/3.
  Pinned by test_held_clauses.
- **pmi 31 is `get_vector_1`, with a held-source witness (INFERENCE).**
  `docs/simpos/csp_boundary.md` inferred pmi 31 from the console
  dispatcher's code shape. Here the source is held: nj_prover @278 is the
  first cell of `trans_parameter({N1},A1)` (PROVER/nj.esp.1:359), a
  one-element vector in the head's first argument. Open decision 1.
- **Pmacs's own table did not bind the mouse buttons (INFERENCE).** The
  held `my_text_editor` (EDITOR/my_editor.esp.1:7-27) inherits
  `pmacs_standard_editor` through its second nature, `my_term_reader`,
  ahead of `my_proof_expander` -> `my_goal_pointer`. With TM-388's
  depth-first order (`psi/librarian.py`), a `pmacs_standard_editor`
  binding of `mouse#r` would shadow `my_goal_pointer`'s
  `:command(Editor,mouse#r,reverse_goal)` (my_point.esp.1:14-15), the
  manual's "right click on the formula". So the defaults moved out of
  standard_editor's table into the interpreter (below).
- **`class_id/2` and `package_name/2`** are session models in papyrus.py
  (INFERENCE, USAGE editor_cc.esp.1:245-248, library.esp.1:190-191), on
  every held papyrus class and every class added in the session. Both
  belong in kl0.py, as methods of class `class`.
- **The eleven "missing app classes" are not missing.** The census counts
  match, proof_tree, eval_top, type_parse, goal_menu, subgoals_menu,
  variable_menu, assumption_menu, goal_number_window, my_pmacs and
  string_utility as app classes it could not find. All eleven are in the
  held `papyrus.pak.1`, and their sources are in the archive (ML/, TREE/,
  UTILITY/). MEASURED 2026-12-10 with asm/ptfdump. Nothing of the
  application is lost. The census misses them because their source file
  names differ from the class names. This is for `esp_census.py`'s owner.
- **The code run is ICOT's own compiled objects** (the held .pak files,
  as utter.py runs its .ptf), not our compilation.
  - kl0 reads a held class's constant pool from its ptfdump record,
    found through `held.PTF`. The .pak files are nested in source.tar and
    are not in that table, so `papyrus.install` enters their records into
    `kl0._RECORDS` itself. This is OURS and belongs in kl0.py, which is
    the F6 agent's file.
  - **`package_name/2`** (a method of every class, sent by the held
    `papyrus##editor_library`, demo/EDITOR/editor_lib.esp.1:9-13,
    119-130) is a session-only model in `papyrus.py` (INFERENCE, the
    answer an atom as `class_name/2`'s). It also belongs in kl0.py.
- **Four opcodes in papyrus.pak had no kl0 row** (rows since the F6
  sixth milestone, 2026-12-10: e5 if_list KNOWN-PLAINTEXT, f3
  if_not_identical KNOWN-PLAINTEXT, e9 if_atomic and pmi 31
  get_vector_1 INFERENCE; psi/kl0_opcodes.tsv):
  - blt e5 (rule_pat_printer)
  - blt e9 (ml_parser)
  - blt f3 (my_papyrus_lemma)
  - pmi 31 (nj_prover)

  The `manual` route reaches pmi 31 (its stop, above); the others are not
  reached.
- `<NEW-THEOREM>` comes from `library_utility check/3` (stood in, below):
  it answers `file none` for every class, so no proof file exists for
  `implication`.
- Cosmetic, not fixed: the INPUT and compile panes break lines where the
  held code does not ("end of" / "compile", "a" / "in"). It is the
  putl/putb order in the stand-in writer. The setup sheet cuts
  `implication_logic` at its width (the sheet is not widened, OURS).
  Goal 1 is not drawn in reverse video when selected (region types are
  kept, not drawn).

## Stand-ins and models added or changed

All in `psi/standin/` unless named. Each is labelled in its file.

### New classes

The papyrus classes that were opaque natures, by count:

- **sash** (8): `border_flag` and `margin_flag` on.
  RECONSTRUCTED-FROM-MANUAL, TM-125 p10 "border and margins". The main
  menu now has its border, as in Fig. 4.
- **with_bell** (14): `beep/1` counts the bells. INFERENCE from the name
  and the held `:beep` sends.
- **as_single_select** (14): empty. TM-125 p11. The single selection is
  as_menu's own here.
- **as_multiple_select**, **as_choice**: empty. TM-125 p11, the name and
  the role only.
- **with_no_execute_choice_item**, **select_notifier**,
  **reshape_notifier**: empty. INFERENCE from the name; no route reaches
  them.
- **esp_operator_pool**: nature operator_pool, `create/2`. INFERENCE from
  the call sites in papyrus, euod, kwic-esp and sum.
- **mathematical_functions**: `max/3`, `min/3` over a list, answering a
  float. INFERENCE: the held callers convert with
  `floating_point_to_integer`.
- **cascade_index**: `create/3`, `add_at/3`, `get_at/3`, `remove_at/3`,
  `remove/3`. INTERPOLATED from demo/EDITOR/macro_pool.esp.1.

### Changed classes

- **pmacs_window**:
  - a window made in a superior with `nature([with_superior_input_buffer])`
    has its command loop read the buffer its superior's input reaches.
    INFERENCE, TM-125 p11; txtstrct's `create_with_input/4` rule;
  - `buffer_class(Class)` create option;
  - `get/set_unparsing_operator/2`, `get_label_height/2`,
    `set_echo_font/2`.
- **basic_window**: a key goes to the input buffer of the window last
  clicked, when that window keeps a buffer of its own (OURS; TM-125 p18
  "the selected window"). See the key routing note below.
- **standard_output_text_buffer_accessor**: the unparsing and parsing
  pools, `putl/1,2`, `putb/3`, `close_output/1`. INFERENCE from
  pretty.esp.1 and pmacs_pretty.esp.1.
- **standard_io_buffer** (and `psi/mendels_simpos.py` putt/2): a buffer
  given an unparsing pool writes with it. This is what gives
  `a=>(a=>b)=>b.` rather than `a=>((a=>b)=>b).`: `=>` is xfy 700 in
  papyrus's pool, xfx 1099 in ESP's.
- `psi/apps_simpos.py` window_written: the same rule for a window.
- **editor_text_buffer**: `set_region/5`, `remove_region/2` (buffer_region
  objects, not drawn). INFERENCE from pdl_print.esp.1:236-239.
- **as_menu**: `background/2`, `enable_menu_help_click/1`.
- **operator_pool**: `remove_operator` remembers the removed names. Models
  in `psi/apps_simpos.py` for `operator/4`, `is_prefix/2`, `is_infix/2`.
- **editor_command_interpreter**: `get_editor/2`.
- `psi/librarian_simpos.py`:
  - **library_utility `check/3`**: the Check screen's labels
    (librarian.md §3.2, §5.5). `file none`, `object present` for a
    loaded class. OURS.
  - **`make_package/3`**: enters the package in the library's table.

### Added in the second milestone (2026-12-10, decisions 1-2)

- `psi/librarian_simpos.py`:
  - `make_class_template_from_internal_format/4` on a class TERM (decision
    1): `class_term_text` writes `{class,{has,Name,Body}}` back as ESP
    text (`simpos_files.unparse`; the section words `instance`/`local` on
    their own lines; OURS), then the text goes the way a catalogued
    file's goes (espc). INFERENCE.
  - `catalogue_current`: the class being catalogued settles a bare name
    that two packages hold (`cap_type##implication`,
    `cap_ext##implication`). INFERENCE.
  - wrappers on kl0's `get_class_object/3` (a `'##'(P,N)` term read as
    the atom `P##N`) and `check_info/3` (a bare name that the class being
    catalogued has). kl0.py is not edited.
- `psi/apps_simpos.py`: library_utility `term_to_string/3`,
  `string_to_term/3` (the setup sheet's fields, set_up_window.esp.1),
  `get_class_names/4`; `assert/3`, `retract/3` take the ``(X) the held
  code passes as X (`unquoted`); `dyn_class` takes a `'##'` term.
- `psi/esp_reader.py`: a `(` after a space following a prefix operator
  starts its operand, not an argument list: `define (=>):prop->...`
  reads as `define((=>):...)` (KNOWN-PLAINTEXT TYPE/*.def, INFERENCE).
- **library_utility**: `set_package/2`, `get_package/2` (manipulator.esp.1).
- **as_superior**: `read_with_code/3` (data_base_window).
- **editor_text_buffer**: `set_read_only_mode/1`,
  `reset_read_only_mode/1` (kept, not enforced); set_region/5 gives the
  region its type.
- **buffer_region**: `get_type/2`, `set_type/2`, `inside_of/2` (start
  excluded, finish included, from as_region's `Pos+1`), `get_size/2`,
  `set_start_position/2` (as_region.esp.1).
- **basic_window**: `right_click/3` goes to the deepest window under it
  (an inferior form's to its pmacs window); `input_buffer/2`; with no key
  owner, a key goes first to an inferior whose own buffer a reader waits
  on, which then becomes the key owner (KNOV's hypotheses line).
- **as_input**: `read/2` reads the buffer the window's input goes to, the
  superior's when it shares it (with_superior_input_buffer, TM-125 p11):
  the held `prover_menu` is read for the DO IT its label menu delivers.
- **pmacs_window**: an inferior form not sharing its superior's buffer
  reads its keys from its own buffer (`own_key`); `mouse_cell/3` for an
  inferior form (**inferior_io_form** `cell_at/5`, the screen row taken
  as the buffer line: wrong once the form scrolls, OURS).
- **editor_command_interpreter** / **standard_editor**: `mouse#r`
  (show_menu) and `mouse#l` (cursor_with_mouse) are the interpreter's
  defaults after every class's command/3 (FINDING above).
- `psi/papyrus.py`: `class_id/2` (above), the rule class, the routes.

**Key routing (basic_window typed/2).** The held input_editor_window is a
standard_superior_window with its own buffer. It reads its INPUT pane with
`getl/2`, while the top window (proof_editor_window) is the one selected.
The rule (OURS, INFERENCE from TM-125 p18 "the selected window"):

- A click on a window whose buffer owner is not the top window records
  that owner as the top window's key owner.
- A key goes to the key owner only while a process waits on its buffer.
  The keys that follow such a key go there too, until the next click,
  because the reader is resumed by the first key.
- Otherwise the key goes to the top window, as before.

The first form (every key to the clicked owner) broke KNOV (5 tests): its
sheets' menus keep buffers nobody reads once the item is taken, and its
answers are typed to the top window's reader. With the waiting-reader
condition, KNOV passes unchanged.

## Owner decisions (2026-12-10)

Taken on the first milestone's recommendations (the brief, 2026-12-10):

1. **Classes made at run time from a term:** the Librarian model writes
   the `{class,{has,Name,Body}}` term back as ESP text, compiles it with
   espc and catalogues it (each step labelled), and `assert`/`retract` on
   a class are stood in for `dynamic data/2` as far as the route needs.
   Done (stand-ins below).
2. **Manual step 1 first:** define `implication_logic` in the definition
   window, then make it the default logic, before Load. Done (route
   `manual`).
3. **kanji_16:** ours is kept, not the held `kanji_16.font.1`.

GOG's decisions 8 and 10 are recorded on `psi/readme/gog_esp.md`.

## Open decisions (recommendation first)

1. **pmi 31 in kl0.py (the stop; F6's file).** Recommendation: add pmi 31
   as `get_vector_1` (unify the argument with a one-element vector),
   INFERENCE from two sites: nj_prover's `trans_parameter({N1},A1)`
   (PROVER/nj.esp.1:359, source held) and the console dispatcher's shape
   (`docs/simpos/csp_boundary.md`). The prover is then the next step of
   manual 3.9 2(b). The alternative is to stop PAPYRUS here.
2. **The held asserted clauses (the nj logic's data).** Done at the F6
   eleventh milestone (decision F6-16, FINDINGS above): read by
   `kl0.load_held_clauses` from papyrus.install, the sharing from the
   held code. The template pins do not move (a separate reader).
3. **`class_id/2`, `package_name/2` and the .pak records into kl0.py**
   when F6 hands kl0.py back. Recommendation: move them (methods of class
   `class`; `_RECORDS` entries for nested .pak files).
4. **The cap fonts' conversion** (`fuzclust.f822_of`). Recommendation:
   keep.
5. **get_class_object/3 on a class not loaded: fail or raise (filter-class
   milestone, 2026-12-14).** The held my_extract.esp fallback
   `filter(_,Program,Program)` and the held Load's "filter class(...) does
   not exist." warning say the 1992 Extract ran with no filter class, so
   get_class_object failed there (FINDINGS). The brief's reconstruction
   (the filter classes, done) makes Extract run either way. Recommendation:
   keep the reconstructed classes (they are what manual p16 and 3.8.2
   describe, and they reduce nj's programs), and decide fail-or-raise in
   kl0.py separately (F6's file), as a library question: fail would also
   change the system menu's refused items (spooler, pattern editor) from a
   loud refusal to a silent no-op.
   **Evidence, 2026-12-27:** it failed. The held proof cap_proof##imp_test
   names the filter class system(nil), which no package holds, and carries
   its extracted program, so ICOT's Extract went on past the missing class,
   which my_extract.esp does only when get_class_object/3 fails. **Done
   2026-12-27** (owner, "Do recommended"): it fails in every session; a
   system-menu item whose class is not there starts nothing.
6. **The P_TERM execution system (execute's "fail!").** The held KL1
   P_TERM (P_TERM/KL1, KL1_SAV/papyrus.sav) runs on PIMOS and opens the
   string-io device p_term_execute reads (pimfep as_pimos_string_io_device).
   Recommendation: bring it up after the window and Pmacs work, through the
   PIMOS bridge, as its own milestone; the manual marks it optional (p30).
   **Done 2026-12-27** ("The execution system").
7. **Save and press.** Done 2026-12-27 ("Save, press and Delete").
8. **The blank before a bracketed operand** (FINDING there).
   Recommendation: do it in the shared term writer, `(` after an operator or
   at the start written ` (`, as its own step: it changes what every
   application's window shows, so their pins move together.
   **Evidence, 2026-12-28:** TR-809 Fig. 11 (PDF p.19, folio 18) prints
   `a=> (a=>b)=>b.`, as the held text has it: PRINTED and HELD agree. The same
   recommendation.

## Screens

`docs/simpos/screens/`, route `start`:

- `papyrus_1_menu.png`: the system menu with PAPYRUS.
- `papyrus_2_papyrus.png`: the PROOF EDITOR (manual Fig. 4).
- `papyrus_3_load.png`: ` - load - `, `Theorem Name >>`.
- `papyrus_4_name.png`: `implication`, `<NEW-THEOREM>`, `Input theorem >>`.
- `papyrus_5_theorem.png`: goal 1 `a=>(a=>b)=>b.`, "filter
  class(system(nj)) does not exist.Create type definition.Nature >>".
- `papyrus_6_type_class.png`, `papyrus_7_ext_class.png`: the two
  RETURNs; "Create ext definition.Nature >>".
- `papyrus_8_type_a.png`: "undefined type : a in 1", `prop`, then the
  prompt for b (F6 eleventh milestone; before, `papyrus_8_type_true.png`,
  "undefined type : true" and "Error : apply(true,a=>(a=>b)=>b)").

Route `manual` (a selection of its 30 stages):

- `papyrus_9_definition.png`: the DATA BASE MANIPULATOR.
- `papyrus_10_macro_nature.png`: the macro compile, "compile succeed.".
- `papyrus_11_macro_done.png`: `implication_logic` in the class list.
- `papyrus_12_ext_done.png`: the extract compile done.
- `papyrus_13_setup_default.png`: the default setup sheet.
- `papyrus_14_setup_logic.png`: logic set to `implication_logic` (cut at
  the sheet's width).
- `papyrus_15_type_b.png`: a, b typed `prop`; the STRUCTURE menu.
- `papyrus_16_prover.png`: " - prover - Please input by prover menu.", the
  label menu DO IT / ABORT / CLEAR / ALL ON.
- `papyrus_17_prover_do_it.png`: "Proving start ...", "Proving success
  !!", and the main pane keeping the pressed goal `*1.` and the theorem
  (the `*` since 2026-12-14, pmacs.md §9.6 (d); window clean-up
  milestone, 2026-12-13; drawn blank at the F6 eleventh, and at the tenth
  "undefined type : a in 1;1" and its prompt). Manual route.
- `papyrus_18_extract.png`: "Extracting start ...", "end." (manual 3.9
  step 3(a), 3.5; the filter-class milestone, 2026-12-14; before, the stop
  at system_filter##implication_logic).
- `papyrus_19_execute.png`: "Put program to executor ...", "fail!" (3(b),
  3.6; no P_TERM execution system).

With the execution system (psi/papyrus_link.py, 2026-12-27):

- `papyrus_20_execution_window.png`: 3.9 3(b), the program in P_TERM's
  EXECUTION WINDOW, "end." in the INPUT pane.
- `papyrus_21_primes_loaded.png`: the held proof primes, its two lemmas.
- `papyrus_22_primes_run.png`: the ports `win`, `win2` (2357), `win3` (OK).
- `papyrus_23_ended.png`: after C-x C-z.
- `papyrus_24_held_proof.png`: the held proof imp_test.
- `papyrus_25_save.png`: Save. `papyrus_26_pressed.png`: goal 1;1;1's
  reason pressed. `papyrus_27_deleted.png`: Delete, yes.

`papyrus_5_theorem.png` to `papyrus_7_ext_class.png` were re-rendered at the
filter-class milestone: Load no longer writes "filter class(system(nj))
does not exist." Compared with the manual's figures: the PROOF EDITOR's
panes, menus and the INPUT / VARIABLE / ASSUMPTION / LEMMA POOL titles are
Fig. 17-18's (p22-23); the differences are the INPUT pane's line breaks
(a stand-in, FINDINGS), the STRUCTURE menu's `press` for `macrO` (the held
code's), and the unpressed `1.` (the redisplay).

The first milestone's `papyrus_6_superclass_stop.png` is gone: that stop
is passed.

## Pins moved, second milestone (against f695f4ad)

- `test_papyrus` test_route: the `start` route goes past the old stop
  (class terms catalogued) to "Error : apply(true,...)" and the editor's
  wait; stages `type_class`, `ext_class`, `type_true`. New
  test_manual_route pins the `manual` route's 32 stages, the stop pmi 31
  at `nj_prover @278`, and each stage's dot count. New unit tests:
  test_term_string, test_library_utility_package, test_region_type,
  test_class_term_text.
- `test_csp`: 10,996 to 11,012 rows, row by row against f695f4ad, none
  changed or gone. 12 rows are basic_window `input_buffer/2` (failure:
  those windows have no buffer), 4 are as_superior `read_with_code/3`
  (refused, `get/2` on a slot constant). So success / failure / refused
  go 3,858 / 1,369 / 5,739 to 3,858 / 1,381 / 5,743, and the categories
  run +12, artefact +4.  Merged with F6 fifth (master 3f9f448b, kl0.py's
  illegal_input trap: 31 rows refused -> exception), re-observed row by
  row against master: the same 16 rows and nothing else, so 3,858 /
  1,381 / 5,712, exception 32; run 5,271, artefact 5,458. test_papyrus
  (both routes), knov, mendels, kl1graph, utter, txtstrct and chal pass
  unchanged on the merged tree (kl0.py's loud refusals move no PAPYRUS
  pin).
- `test_mendels` test_sys_refused: getl/2 on a plain pmacs window inside
  a superior now reads its keys from its inferior form's own buffer (the
  test puts them there); it read the superior's before. MENDELS's own
  system window is a with_superior_input_buffer window and reads the
  superior's as before (test_mendels_drive passes unchanged).
- Every other PSI test passes unchanged, run after the change: espc,
  esp_census, mendels_drive, utter, txtstrct, chal, tutorial, live,
  librarian, kl0, fuzclust, gog_esp, winfb, winscan, knov, kl1graph.
- esp_census, run_everything, gaps and state `--write` then `--check`
  PASS; QC_WIN=1 quick_checks PASS (51); the full suite PASS (21
  expected) by suite_verdict on 78fa05b7.

## Pins moved, first milestone (row by row against e4342c6c)

- `test_espc` test_compiled_whole: the 11 new stand-in classes.
- `test_espc` fep census (test_fep_census, test_step3f_census_recipes,
  test_step3i_census_order): 1,600 to 1,604 rows. The 4 new rows are
  pimos_window's inherited pmacs_window get_label_height/2,
  set_echo_font/2, get_unparsing_operator/2 and set_unparsing_operator/2,
  all success. Nothing else changed.
- `test_csp`: 10,973 to 10,996 rows. The 23 new rows are inherited new
  stand-in methods, all success: as_menu background/2 (7) and
  enable_menu_help_click/1 (3); the four pmacs_window methods above (3
  each); with_bell beep/1 (1). 114 rows that stopped at
  standard_io_buffer get_unparsing_operator/2 (not stood in) now stop
  later (80 no slot, 28 a slot-constant receiver, 6 no method). So the
  categories move (run +23, standin -114, artefact +114), the standin
  category's top key changes, and the mixin-supplied count goes from
  (2,090, 2,057) to (2,176, 2,143).
- Every other PSI test passes unchanged: gog_esp, fuzclust, icotext,
  txtstrct, disc, knov, chal, utter, kl0, esp_census, mendels, librarian,
  tutorial, live, kl1graph, winfb, winscan, mendels_drive, fep_bridge.
  The sash border appears on held fuzclust, icotext and kappa2 classes too;
  their tests pin no dots that change.

## Injections

Filter-class milestone (2026-12-14): `tools/injections/papyrus_filter.json`
(OBSERVED, `python3 tools/inject_run.py tools/injections/papyrus_filter.json`,
3 of 3 caught as documented): nj_filter_identity and
implication_filter_identity (the class returns its input) fail
test_filter_classes only (manual 3.9's program is already normal, so the
routes cannot tell); filter_classes_not_installed fails test_manual_route
and test_route (Extract stops at get_class_object).

`tools/injections/papyrus.json` re-run the same day (OBSERVED, 35 of 35
caught as the file now documents): the start route goes the manual
route's way from Load since the F6 eleventh milestone, so the injections
that failed only test_manual_route (right_click_not_routed,
mouse_r_in_editor_table, cell_at_row_off, shared_buffer_not_read,
read_only_mode_missing, region_type_missing) fail test_route too; the
models read at import (tools_simpos) make make_package_missing fail
setUpClass and the live-machine tests (test_filter_classes,
test_held_clauses) too; class_term_not_written's line was refreshed
(cells_as_chars, F6 tenth); get_class_object_term_not_read is dropped:
NOT caught, because kl0's library_get_class_object reads a `##` term
itself since the F6 tenth milestone (class_atom_name), so
librarian_simpos's wrapper is no longer the only reader. The 2026-12-10
list below is kept as history.

F6 eleventh milestone (2026-12-12): `tools/injections/kl0_f6_eleventh.json`
(OBSERVED): held_clauses_off, clause_link_off_by_one, clause_pool_base_13
and clause_args_unshared fail test_held_clauses, test_manual_route and
test_route; held_clauses_record_order fails test_held_clauses only (the
routes do not tell the two orders apart).

Run by `python3 tools/inject_run.py tools/injections/papyrus.json`,
2026-12-10, after the second milestone: all 35 caught as documented
(OBSERVED), the failed tests. The first milestone's 13 now fail
test_manual_route too where they failed test_route. Re-run 2026-12-11
after the F6 eighth milestone moved the manual route's stop: 35 caught,
34 as documented; make_package_missing now fails setUpClass (the Units
class) where it failed test_library_utility_make_package, because
psi/tools_simpos.py (the SIMPOS tools merge) reads the make_package
model at import. The expect set is updated.

- records_not_entered: test_manual_route, test_route
- superior_input_not_shared: test_manual_route, test_route
- keys_not_to_clicked_window: test_manual_route, test_route
- keys_without_a_reader (with psi/test_knov.py): test_ends,
  test_fig_4_13_hypotheses, test_fig_4_15_atms,
  test_infer_contra_modify, test_verification
- library_utility_check_missing: test_library_utility_check,
  test_manual_route, test_route
- make_package_missing: setUpClass (Units), test_manual_route,
  test_route (test_library_utility_make_package until 2026-12-11)
- accessor_unparsing_missing: test_manual_route, test_route
- buffer_ignores_unparsing_pool: test_buffer_unparsing_pool,
  test_manual_route, test_route
- set_region_missing: test_manual_route, test_region, test_region_type,
  test_route
- sash_flags_off: test_manual_route, test_route
- cascade_remove_at_fails: test_cascade_index
- max_answers_integer: test_manual_route,
  test_mathematical_functions_max, test_route
- esp_operator_pool_not_a_pool: test_buffer_unparsing_pool,
  test_esp_operator_pool
- class_term_not_written: test_manual_route, test_route
- catalogue_current_ignored: test_manual_route, test_route
- get_class_object_term_not_read: test_manual_route, test_route
- check_info_bare_name_kept: test_manual_route
- session_class_no_class_id: test_manual_route
- no_rule_class: test_manual_route
- term_to_string_missing: test_manual_route, test_term_string
- string_to_term_missing: test_manual_route, test_term_string
- get_class_names_missing: test_manual_route
- backquote_kept: test_manual_route, test_route
- reader_lpar_ignored: test_manual_route
- read_only_mode_missing: test_manual_route, test_region_type
- region_type_missing: test_manual_route, test_region_type
- inside_of_start_included: test_region_type
- right_click_not_routed: test_manual_route
- mouse_r_in_editor_table: test_manual_route
- cell_at_row_off: test_manual_route
- shared_buffer_not_read: test_manual_route
- own_key_not_first: test_manual_route
- read_with_code_missing: test_manual_route
- package_not_kept: test_library_utility_package, test_manual_route
- keys_not_to_waiting_inferior (with psi/test_knov.py): test_ends,
  test_fig_4_13_hypotheses, test_fig_4_15_atms,
  test_infer_contra_modify, test_verification
