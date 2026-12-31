# Recreation plan: what the manuals and papers describe that we do not hold

Written 2026-12-02, at the owner's request: "figure out what you're
missing from the manuals and papers and make plans to recreate what you
can from that". The same day the owner added: "start with the basics,
like the librarian and pmacs first. We want the system usable so you can
use it in a tutorial." Section 1 answers that second request and comes
first. This is a reading and planning document. No model code was
changed for it.

It consolidates and updates the following, and does not redo them:
- `environment_audit.md` §4-§8;
- `icot_software_survey.md` §4-§6;
- `apps_plan.md` §6;
- `literature_gaps.md` ("Could not find", "Most worth obtaining", App. D "Ranked");
- `psi_acquisition.md`;
- `pimos_roadmap.md` §5 and §9;
- `simpos/README.md` §4;
- `simpos/subsystems/` (`gaps.md`, `finds.md`, `pmacs.md`, `librarian.md`, `shell.md`).

Where one of these is out of date, §4 says so.

**Scope.** Only things we do **not** hold. Plans for running the items we
do hold belong to the run-everything plan (`docs/run_everything_plan.md`,
being written in parallel by another agent) and are only pointed to here.
The other PIM machines and Multi-PSI are covered by `other_pims.md`;
their lost firmware, back ends and object sets are not repeated here.

**Fidelity.** The target is ICOT's environment, never a tool of ours put
in its place (memory "Fidelity goal"). The owner allows two things:
- inferring missing bodies, opcodes and formats;
- reverse-engineering lost SIMPOS programs from held manuals.

Every recreation is labelled with one of the `pim/tools/agent_rules.md`
labels: RECONSTRUCTED-FROM-MANUAL (page cited), PRINTED, HELD-SOURCE,
INFERENCE or OURS. An item whose only documentation is a name or an
abstract gets the verdict **not**, plus an acquisition lead. We do not
write an OURS program and call it the lost one.

**How citations are marked.**
- **(read)**: opened in this session, on the page or line cited. Every
  top-10 item, cheap win and "wrongly listed as lost" claim was checked
  this way.
- **(via X)**: as recorded in the project document X, not re-opened here.
- PDF page numbers are page indexes of the PDF. Folios, the numbers
  printed on the page, are given as "folio".

## 0. Field key

Each entry in §3 carries these fields:
- **Layer**: M (PIM/m hardware and firmware), O (PIMOS), H (PSI hardware
  and firmware), S (SIMPOS), E (ESP and KL0 language pieces), A
  (applications). Documents (layer D) are not entries: they are §7's list, numbered a1-a5.
- **What**: what the item is.
- **Docs**: the documents that describe it, with file and page or section.
- **Completeness**: name / interfaces / behaviour / screens / fragments /
  full listing.
- **Today**: what stands in for it now: a stand-in (with its file),
  OURS, or nothing.
- **Route / oracle**: how to recreate it, and what printed output, figure
  or transcript would show the recreation is right.
- **Size**: in agent milestones, one milestone being one brief's worth of
  work. XS is under 1, S is 1, M is 2-3, L is 4-6, XL is more than 6.
- **Unblocks**: the held programs or rungs that need it.
- **Verdict**: one of three.
  - **recreatable**: a held text or screen specifies it well enough that
    an oracle can tell right from wrong.
  - **partial**: only interfaces or callers specify it, or only part of
    it is specified.
  - **not**: name or abstract only.
- **Score U/D/S**: U is how much it unblocks (1-5), D is how completely
  it is documented (1-5), and S is the size as a number (XS 1, S 2, M 3,
  L 5, XL 8). The ranking in §5 is by U×D÷S, with one override: the
  owner's tutorial order (§1).

## 1. Tutorial-usable SIMPOS (owner, 2026-12-02)

### 1.1 The tutorial chosen

The acceptance script is **TM-134, "ESPプログラミング" (ESP
Programming), §6.4-§6.7**, which runs from folio 55 to folio 68 (PDF pages 59-72),
`nonlocal/lit/trtm/tm0134.pdf` (read). TM-134 is a 1985 programming text
for SIMPOS 1.0 on the PSI-I. Its §6.5 "プログラム作成・実行のマシン操作"
(machine operations for creating and running a program, folio 62) is a
beginner's walk-through. Its steps are:
1. log in;
2. open the system menu;
3. type the program in the editor and save it;
4. catalogue and compile it with the Librarian;
5. run it from the debugger;
6. kill the program and shut down.

The program it uses is **printed whole**:
- Example 14, class `trigonometric_function`: folio 50 (PDF p54). It is
  printed with a numeric oracle: `sin(0.785398)` gives `0.707105`.
- Class `with_user_window`: folio 58 (PDF p62).
- Class `hypocycloid_drawer`: folio 60-61 (PDF p64-65).
- The `as_program` (process) variant of `hypocycloid_drawer`: folio 66
  (PDF p70).

Two screen hard copies are the end-to-end oracles:
- **Fig. 6-3** (folio 64, PDF p68). It shows two `< Hypocycloid >`
  windows, ratio 3 and ratio 4. Beside them is the window `debugger_3`
  with the dialogue `:- :new(#hypocycloid_drawer,Object1).` `> Success !!`
  `:- :initiate(Object1,351).` and so on. Its `Variable Window` reads
  `Object1 = $hypocycloid_drawer, Object2 = $hypocycloid_drawer;`.
- **Fig. 6-4** (folio 67, PDF p71). It shows a ratio-6 hypocycloid
  under `Ratio(2,3...<299)= 6` and the prompt `Any key(End=^Z)?`, with
  the Pmacs save line `...cycloid_drawer.esp > write end` at its foot.
  Beside it is the `<< Librarian Text >>` window, reading `Printed.`,
  `Input Class Name.`, `@ hypocycloid_drawer`, then `Input` / `@ hypo...`
  / `Regist...` / `Compil...` pairs repeated. Also visible: a
  manipulator menu (`abort`, `parent`, `refresh`, `make`), the window
  `file_manipulator_1`, and `debugger_1` with the process-form dialogue
  and its Variable Window `Cyc = $hypocycloid_drawer, Proc = $process;`.

Every oracle string in this section was re-read at 200 dpi (PDF p54,
p68 and p71 cropped). That covers the two prompts, `351`, the Variable
Window lines, the Librarian Text lines, and `0.707105`.

Why TM-134 and not another source:
- It is the only held walk-through that goes from an empty screen to a
  running program, with source and screens printed.
- The manual written for this job, the "Operations" volume of the
  SIMPOS manual set (its "Basic operations" section is exactly "entering,
  compiling, debugging and executing a sample ESP source program"), is
  **not held**. `ESPtex/overview-e.tex:186-240` (read) lists the four
  volumes; only the Overview and Programming volumes are in `ESPtex.tar.Z`.

Two secondary scripts, for later SIMPOS versions:
- TM-785 p3 and TM-786 p4-5 (1989, SIMPOS 5.0): the login file, the
  Librarian's `Execute` with `Command>fdd("x.com")`, and the shell's
  `$ call pkg##class` (via `simpos/subsystems/notes/trtm_progsys.md`,
  `librarian.md` §5.3).
- TM-229 p6 (1986): the programming cycle in prose, which is edit, then
  register with the Librarian, then debug, then inspect (via
  `notes/trtm_progsys.md`).

**A version caution.**
- TM-134 is SIMPOS 1.0. Its Librarian is a prompt dialogue, and its
  selectors are 1985 ones.
- The held `login.com` (`psdpim/INSTALL.DIR/login.com.8`, Oct 1989, read)
  lists the experts `debugger`, `pmacs`, `file_manipulator`, `librarian`,
  `shell`, `spooler_manipulator` and `pattern_editor`.
- **Owner decision needed:** should the screens follow TM-134 (SIMPOS
  1.0, 1985) or the held era (1989-94, SIMPOS 5-7)?
  - The proposal is that the class names follow the held packages, and
    the tutorial's words and layout follow TM-134.
  - In that case each mapping between the two (for example a 1985
    selector to its held-era form) is labelled INFERENCE.
  - The alternative is to show the held-era Librarian menu (TM-181 p4;
    the museum video's `librarian_1` and its 9-item menu,
    `notes/video.md`) and treat TM-134's screens as content-only
    oracles.

### 1.2 The steps, and where each stands today

| # | TM-134 step (folio) | Oracle | Today | Needs |
|---|---|---|---|---|
| T1 | (1) Log in: user name, password; an unregistered user logs in as `me`/`me` (62) | screen returns to blank, footer `USER : me` (via `notes/trtm_progsys.md`) | **WORKS (2026-12-10)**: `tutorial.py --me` boots to a typed login (`fep_bridge.BOOT_TYPED`, `standin/login_program.esp`): prompts `user     > ` / `password > ` (gog-esp INSTALL.e's 7.x transcript, INFERENCE for 1.0), the password not echoed; `me`/`me` is the unregistered general user (`standin/user.esp` identify/4, RECONSTRUCTED-FROM-MANUAL); the screen blank, footer `USER : me`; screen `docs/simpos/screens/tutorial_me_login.png`; `psi/test_tutorial_me.py`. The default boot still logs in `pmpsi` (every pin kept). `psi/readme/pmacs_program.md` "T1 and T6" | none |
| T2 | (2) Two right clicks open the system menu; pick debugger, editor or librarian (62) | TM-143 p3, TM-181 p3 and TM-229 p5 menu screenshots | WORKS (window M6; `psi/live_sessions/system_menu.script`); items come from the held `login.com` | none |
| T3 | (3) Choose the editor, sweep a window with the mouse (left click, move, left click), type the three classes, save to a disk file (62) | the saved text equals TM-134's printed source; the save message `<file> > write end` (TM-229 p6, via notes) | **WORKS (2026-12-03, P1)**: the system menu's `pmacs` starts `psi/standin/pmacs.esp`; the window is swept by the mouse (coordinator `swept/5`, RECONSTRUCTED-FROM-MANUAL), the three files are typed key by key and saved with C-x C-w / C-x C-f / C-x C-s; each saved version equals the printed source's runnable copy; the echo `hypocycloid_drawer.esp > write end` (Fig. 6-4, PRINTED); scripted by `psi/tutorial.py`, pinned by `psi/test_tutorial.py`, screens `docs/simpos/screens/tutorial_pmacs_*.png`; `psi/readme/pmacs_program.md` | the double-click time vs the sweep (the typing cost: a gap buffer since 2026-12-03, the typed drive 95 s -> 31 s) |
| T4 | (4) Choose the Librarian, then Catalogue and Compile in the order `trigonometric_function`, `with_user_window`, `hypocycloid_drawer` (62) | Fig. 6-4's Librarian Text (`Printed.`, `Input Class Name.`, `@ name`, `Regist...`, `Compil...`); TM-143 p3's `Cataloguing "escher.esp"...`, `<class>`, `<class> end.` (via notes) | **WORKS (2026-12-02, L1-L3)**: `psi/standin/librarian.esp` from the system menu, a Command pane (TM-143's twelve items) and `<< Librarian Text >>`; Catalogue runs the HELD COPY 6.1 `library_utility` catalogue (`Catalogging "..."...`, the class name), Compile reaches `psi/espc.py` through `:compile(#library, Name)` (OURS hook); scripted from login by `psi/tutorial.py`, pinned by `psi/test_tutorial.py`, screens `docs/simpos/screens/tutorial_*.png`; `psi/readme/librarian_program.md`. The files are typed in Pmacs since P1 (2026-12-03); the 1.00 words after `Regist`/`Compil` and the second question are INFERENCE | Print since 2026-12-03 (`Printed.`, Fig. 6-4's first line; T7); the other nine commands; L4 |
| T5 | (5) Choose the debugger; `:- :new(#hypocycloid_drawer,Obj).`, then `:- :initiate(Obj).` or `:initiate(Obj,Radius).`; the object's window takes the keyboard (63) | Fig. 6-3; `> Success !!`; the Variable Window lines | **WORKS as Fig. 6-3 prints it (2026-12-03), with the caption's manipulator move since 2026-12-14** (the second window to (344, 7), MEASURED on the figure; `psi/readme/pmacs_program.md` "Fig. 6-3's move"): `:new(#hypocycloid_drawer,Object1).`, `:initiate(Object1,351).`, ratio 3 (`Ratio(2,3,..<350)= 3`, three cusps), then `:new(...,Object2).`, `:initiate(Object2).`, ratio 4 (`<199)= 4`, four cusps), each `> Success !!`, the Variable Window's two lines; both windows at the top-left corner (folio 64's caption, PRINTED). Within the 65,536-word save memory (peak 61,131): the 1985 window's and Pmacs's panes save only the hidden part (TM-225 p10; `window_pane.esp` create_hidden_part/7, lift_over/2, OURS). `psi/readme/pmacs_program.md` "Fig. 6-3 as printed" | the move overlaps the old place and saves the pane's image: it fits the software model's 1,310,720 words, not the board's 65,536 (a move clear of the old place is a frame-to-frame copy) |
| T6 | (6) Kill from the system menu; `shut down` removes every window (63) | prose | **WORKS (2026-12-10)**: in the `--me` session the system menu's debugger, `kill` (the debugger's and its objects' windows vanish: the screen is again the one before the debugger started), then `shut down` (coordinator.esp shut_down/1, RECONSTRUCTED-FROM-MANUAL: every program's process exterminated, every window killed top first, no event taken after; the screen is again the one right after login); the held archives hold no SIMPOS shut down (grepped); screen `tutorial_me_shut_down.png` | the system items appear only after a typed login (the default boot's menu, and its pins, unchanged) |
| T7 | §6.6 the process form: `:create(#hypocycloid_drawer,300,Cyc)`, `:create(#process,Proc)`, `:activate(Proc,Cyc)`; ^Z kills it (65-67) | Fig. 6-4 | **WORKS on the tutorial class (2026-12-03)**: a second session (`tutorial.py --t7`): the Librarian's Print (`Printed.`), the file edited in Pmacs into folio 66's process form and saved as version 2, catalogued and compiled again (the text pane ends as Fig. 6-4's 21 lines), the debugger's three goals, ratio 6: six cusps and `Any key(End=^Z)?`; control-Z kills the window. `psi/readme/pmacs_program.md` "T7" | none |
| T8 | §6.7 keeping data across runs in class slots with an after demon (68) | prose, Fig. 6-5 | the class-slot machinery exists (loader, kl0) | nothing new; a check |

So, measured against TM-134:
- T1 (`me`/`me`, the footer) and T6 (kill, shut down) work, in the
  `--me` session (2026-12-10).
- T2 works.
- T3 works (P1, 2026-12-03).
- T4 works (L1-L3, 2026-12-02).
- T5 works as Fig. 6-3 prints it (2026-12-03), within the 65,536-word
  save memory.
- T7 works on the tutorial class as Fig. 6-4 shows it (2026-12-03).

### 1.3 Milestone order: Librarian and Pmacs first

Each milestone is one brief, and is committed with its test.

1. **TA: transcribe TM-134's program.** This is examples 13 and 14,
   `with_user_window`, both forms of `hypocycloid_drawer`, and the
   dialogues of Figs. 6-3 and 6-4, into `docs/simpos/printed/listings/`
   (PRINTED, folio cited per line).
   - Run it today with host `espc` plus kl0, as a test, so that steps
     T5/T7 run on the real tutorial program.
   - The oracles are the sin and exp values (folio 49-50) and the Fig.
     6-3 Variable Window.
   - Size S. It needs float arithmetic in kl0. TM-134 folio 49 gives the
     float format: a 24-bit mantissa in 16-base, 6 significant digits,
     range 10^-78 to 10^75.
2. **L1: the Librarian as a program.**
   - Class `simpos##librarian`, started by the held `login.com` item.
   - Its window `librarian_<n>` with the command menu. Take TM-134's 1.0
     prompt dialogue for the tutorial, and the 2.10 nine-item menu (TM-181
     p4: Check, Catalogue, Compile, Uncompile, Save, Load, Delete, Execute,
     Utility) for the held-era look. Which of the two is the default is
     recorded as INFERENCE.
   - Text pane messages as printed (TM-134 Fig. 6-4; TM-143 p3).
   - For the held-era look, the oracles are the museum video's
     `librarian_1` and its 9-item menu (`notes/video.md`).
   - Check `docs/simpos/window_environment_plan.md` first. It names
     Librarian sources (line 19) but has no Librarian milestone, so L1
     does not duplicate it.
   - Size M.
3. **L2: Catalogue with SIMPOS's own reader.**
   - Run the **HELD COPY** of the SIMPOS 6.1 `librarian_read_term`
     (`cil/src/ds_bep.esp:2331-3121`, stamped
     `icpsi123::>sys>user>soft>librarian>READ.esp.7, 26-Feb-88`) on kl0.
     It reads a source file, splits it into classes and catalogues them.
   - The OURS parts:
     - the four methods CIL stubbed (`compile`, `uncompile`,
       `abolish_interpretive_code`, `abolish_compiled_code`;
       `ds_bep.esp:3358-3361`, read);
     - **the eleven natures that the copy names but does not define**
       (S2: `librarian_version`, `_delete`, `_package`, `_spy`,
       `_reference`, `_fdd`, `_subroutine`, `as_assert_utility`,
       `librarian_catalogue`, `as_class_maker`,
       `compiler_error_reporter`), stood in as each is reached.
   - How much espc refuses in `ds_bep.esp` alone is not counted. cil as
     a whole has 464 refused predicates (`apps_plan.md:133`); measure the
     file first.
   - The oracle is the class list printed while cataloguing.
   - Size L (with S2). This is also cheap win C3.
4. **L3: Compile in the system.** The Librarian's `Compile` calls the
   ESP compiler. That compiler is lost (E1), so:
   - the compile step is `psi/espc.py`, reached through one labelled OURS
     hook;
   - the template-to-object step is the **HELD COPY**
     `librarian_class_generator` (`ds_bep.esp:1777-2326`), run in place
     of `psi/librarian.py` where it agrees;
   - `librarian.py` stays as the reference that checks the generator.
   - Oracles: `Regist...` and `Compil...` on screen, and the compiled
     class answering T5.
   - Size L.
   - **Status 2026-12-02: TA, L1, L2 and L3 done** (`psi/readme/
     librarian_program.md`). TA: `docs/simpos/printed/listings/
     tm0134_p53.esp` (Example 13, exponent/2, folio 49), `_p54.esp`,
     `_p62.esp`, `_p64-65.esp`, `_p70.esp` and the two figures' text
     `tm0134_p68_p71_figs.txt` (PRINTED, misprints kept); runnable copies
     of the three tutorial classes, with marked corrections, in
     `psi/tutorial/` (Example 13 is clauses, not a class: not run). L2 runs the held 6.1 classes unedited (0
     refusals in ds_bep.esp:1776-3518) with stand-ins for the missing
     natures and library methods; the class object is made by espc, not
     by the held `librarian_class_generator` (L3's second half, left
     open). Compiled `trigonometric_function` answers sin(0.785398) =
     0.7071066 (TM-134: 0.707105). `with_user_window` and
     `hypocycloid_drawer` compile with refused predicates (an arithmetic
     immediate over 255, `set_substring/4`); both compile since T5 (2026-12-03).
     ERA (ASSUMPTION, the lead's recommendation pending the owner): the
     held 6.1 classes with TM-134's words and TM-143's command names.
5. **P1: the Pmacs program.** DONE 2026-12-03 (`psi/readme/pmacs_program.md`): all of the below, with the EDITOR MENU as pmacs.md §4.2 has it (8 items).
   - Class `simpos##pmacs`, for the `login.com` item, wrapping the
     existing editor stand-ins.
   - The window is swept by mouse.
   - The EDITOR MENU items from TM-229 p6 (ABORT, List Buffers, Save All
     Files, Set Font, Set Same Font, Set Window Size, To Whiteboard).
   - The `Find File:` and `Write File:` dialogues (`pmacs.md` §8, item 8).
   - Oracle: typing TM-134's source and saving it gives a file equal to
     the transcription of step 1.
   - Size M.
6. **T-run: the whole tutorial, live.**
   - Steps T1-T7 by a script `psi/live_sessions/tm134.script`, ending at
     a screen compared with Fig. 6-3 and Fig. 6-4 element by element
     (window titles, prompts, `> Success !!`, Variable Window text, the
     hypocycloid's cusp count: ratio 3 gives 3 cusps, ratio 4 gives 4).
   - Plus `me`/`me` and `shut down` (XS each).
   - Size S.
   - **Status 2026-12-10:** T1-T7 run as scripted drives (`psi/tutorial.py`,
     its `--t7` and `--me` sessions; `psi/test_tutorial.py`,
     `psi/test_tutorial_me.py`; §1.2), not as one live
     `tm134.script`.
7. **Then**, in the owner's "basics" order:
   - the shell (S7: `$ call`, TM-786 p5);
   - the file manipulator (S8, shown open in Fig. 6-4);
   - the full debugger (S4: trace, spy, leash, from the held DERIVED CAL
     debugger);
   - the inspector (S5, names only);
   - TM-785/786's 5.0 session as the second script, with `Execute` and
     `fdd` dropped: there is no floppy.
   - **Status 2026-12-10:** the shell (S7), the file manipulator (S8),
     the debugger's tracer, spy points and error window (S4, from the
     manuals, not from deb2.12) and the inspector (S5) run
     (`psi/readme/simpos_shell.md`, `psi/readme/simpos_tools.md`); the
     5.0 session as a second script is not made.

What `psi/test_librarian.py` covers today: the **loader** only. It covers
TM-388's linearisation examples, the method-combination tables, the slot
rules, the held templates and the known-plaintext check
(`test_librarian.py:79-278`). The interactive Librarian and the
in-system catalogue and compile (L1-L3, 2026-12-02) are covered by
`psi/test_tutorial.py`, and Execute, Save, Load, Classes and Info
(2026-12-10) by `psi/test_simpos_files.py`.

The Librarian stand-in, `psi/standin/library_utility.esp`, has these six
methods for MENDELS's loader, and nothing more: create/2,
get_packages_with_wildcard/3, set_output/2, get_classes/4,
get_classes_with_wildcard/5 and load/2. Its load/2 and set_output/2
follow the HELD COPY (`ds_bep.esp:1829-2001, 3189-3203`).

## 2. What the documents say the environment contains (the enumeration)

Entries come from the documents' own component lists, not from the
earlier lost-lists:

- **SIMPOS**: `ESPtex/overview-e.tex:1047-1482` (read).
  - The kernel: memory management with automatic GC, which can also be
    started from the system menu; device management (disk, floppy,
    magnetic tape, printer, bitmap display); the KL0-level **tracer**;
    and the **IPL** in user, developer and system modes.
  - The supervisor: process management, user management, pools.
  - I/O management: window, file, network, **magnetic tape** and
    **printer** systems.
  - The programming system: Pmacs, the debugger and inspector, the
    Librarian, the I/O manipulators (**file**, **window**, **process**,
    **spooler**, **magnetic tape**), document processing, the **font
    editor** and the **graphics editor**.
  - The system-menu items by version, from TM-143 p3, TM-181 p3 and
    TM-229 p5 (via `notes/trtm_progsys.md`), add: generalist, terminal,
    whiteboard, kana-kanji initiate, edips, user process list, and the
    demos Escher, Oekaki, Queens, Squares and Bounce.
- **PIMOS**: the chapters of the held manual
  (`pimosman.tar.Z: Eman/e-*.tex`, chapter list read) against the held
  3.6 source (`pimos.tar.Z`, directory list read).
  - By directory names only, every chapter's program appears to be in
    the source, including the performance meter (`src_util/pmeter`,
    `pmeter_c`) and ParaGraph.
  - Nothing was checked at the level of a chapter's individual commands.
  - What PIMOS lacks is outside the release (O1-O3).
- **CSP and FEP**:
  - the primer's boot panel (`primer25.tex`; via `literature_gaps.md` §9);
  - `boot.init` and `PIMM.PARAM` (held);
  - TM-1213 (via `literature_gaps.md` §8a);
  - TM-1021 and TM-1022, the PIM/m front-end processor (read: they are
    SIMPOS's GC on the PSI-III, and the PSI-III's benchmark timings).

## 3. The entries

### 3.1 PIM/m hardware and firmware (layer M)

The KL1 microcode itself is **held**: `pimm.MEkbn`, run by `ref/pu`
(§4 W1). What follows is what the papers describe beyond it.

**M1. Real-machine firmware beyond the Pseudo PIM/m image.**
- Layer: M.
- What: the inter-PE parts (network unit, message handling) and the
  real-hardware differences.
- Docs: TR-742; TM-849 (Microlint checker); TM-850; `M92` pp. 425-435
  (via `environment_audit.md` §2).
- Completeness: prose.
- Today: image 2 on ref/pu and the Bluespec PU, one PE.
- Route / oracle: none beyond the held image. Multi-PE is deferred by
  the owner (memory "pim priorities: Multi-PSI deferred").
- Size: XL. Unblocks: multi-PE rows (deferred).
- Verdict: **partial**. U1 D2 S8.

**M2. `pimm_patch.com`.**
- Layer: M.
- What: the patch command file named in `boot.init`.
- Docs: `boot.init` (name only).
- Completeness: name.
- Today: the patch step is skipped.
- Route / oracle: none. Record its absence.
- Size: n/a. Unblocks: exact firmware state.
- Verdict: **not**. U1 D1.

**M3. PIM/m network packet format and routing.**
- Layer: M.
- Docs: `M92` p. 427; TM-850; the sibling Multi-PSI TR-715 Fig. 2
  (via `literature_gaps.md` App. A 6.1).
- Completeness: mechanism, no format.
- Today: `PimMesh.bsv` (MODEL).
- Route / oracle: from TR-715, labelled sibling INFERENCE, when multi-PE
  starts.
- Size: L. Unblocks: multi-PE (deferred).
- Verdict: **partial**. U1 D2 S5.

**M4. Timing.**
- Layer: M.
- What: PIM/m stage latencies and caches; the PSI-III pipeline.
- Docs: `M92`; TM-850. **TM-1022** (read) gives the PSI-III's 5-stage
  pipeline D/A/R/S/E, the trail buffer, the undo hardware, and tables of
  benchmark times in ms, PSI-III against PSI-II.
- Completeness: tables.
- Today: none.
- Route / oracle: TM-1022's table is a timing oracle for H1 once the PU
  counts cycles.
- Size: M. Unblocks: cycle claims.
- Verdict: **partial**. U1 D3 S3.

**M5. The real PIM/m CSP and its maintenance path.**
- Layer: M.
- Docs: TM-1213 (via `literature_gaps.md` §8a); IPSJ 122850.
- Completeness: prose.
- Today: the held **pseudo** CSP `pimmcsp.ptf` boots under P5b.
- Route / oracle: none needed beyond P5b. Record the differences.
- Size: n/a. Unblocks: nothing held.
- Verdict: **not** (as a real-machine program). U1 D2.
- **Since 2026-12-27**: a stand-in, `psi/csp_console.py`, OURS: the held
  package's commands, help and panel texts, TM-671's command form and
  status panel, TM-1213's maintenance path, over the held CSP's `impl`
  and `ipl` and a PIMOS on `ref/pimm` ([`csp_console.md`](csp_console.md)).

The firmware's resource defaults (the shoen allowance and threshold) and
its GC triggers are not printed (`environment_audit.md` §8.3). The held
image's own routines are the route, per the U-rungs of
`pu_microcode_plan.md`. This is execution of held code, not recreation.

### 3.2 PIMOS (layer O)

**O1. PIMOS internal file system.**
- Layer: O.
- Docs: FGCS'92 pp. 278-285; TM-1254, held, cited only in survey rows
  (via `icot_databases.md` §6.4).
- Completeness: design prose.
- Today: the FEP serves `pimos:`.
- Route / oracle: a new program from the paper, labelled. Low value: the
  installation used FEP files.
- Size: L. Unblocks: an on-PIM-disk configuration only.
- Verdict: **partial**. U1 D2 S5.
- **Since 2026-12-27**: built, OURS, from the two papers:
  [`../ref/pimosfs/README.md`](../ref/pimosfs/README.md). It runs on
  PIMOS as a KL1 program on a SCSI disk; Kappa-P's held `pimos:` back end
  uses it through `request(pimos_file, ...)`.

**O2. IPL module source.**
- Layer: O.
- Docs: none. The objects are held.
- Today: decompiled objects (`binary_reverse_engineering.md` §1.3).
- Route / oracle: readability only. The held object is the program.
- Verdict: **not needed**.

**O3. PIMOS 1.x-3.5 code, the CAL-built `.kbn` era, and the UNIX "PIM interface software" (Bristol).**
- Layer: O.
- Docs: `man15`, `man30.j` §6.1, `primer25` (held); `AIST/Museum/IExchange/ie-J.html`
  (via `icot_software_survey.md` §4.1).
- Completeness: manuals and names.
- Today: 3.6.
- Route / oracle: none.
- Verdict: **not**. U1 D1.

### 3.3 PSI hardware and firmware (layer H)

**H1. A PSI-III datapath that runs the held `syspsi`.**
- Layer: H.
- What: rung P2. This is the same PU chip as PIM/m (TM-862).
- Docs: Nakashima's thesis Fig. 3-25 (`psi_microword.md`); TR-733
  Fig. 4; TM-858; TM-862; TM-1022 (pipeline, read).
- Completeness: format and behaviour.
- Today: `kl0.py` (OURS) runs KL0; since F6 (2026-12-07 to 12-11) the
  held `syspsi` runs beside it on ref/pu's PU (`ref/psi3/kl0_pu.py`):
  999 census samples of 17 kinds, all equal to kl0.py
  (`ref/psi3/kl0_check.py --suite`; `ref/psi3/README.md` "Current
  state"). `ref/pu`'s own pinned runs still cover 0 of 5,213 non-zero
  syspsi words (`ref/pu/STATE.md`).
- Route / oracle: U5 of `pu_microcode_plan.md`. The oracle is kl0.py's
  answers on the known-plaintext methods.
- Size: XL. Unblocks: ICOT's KL0 in place of OURS, for every ESP program.
- Verdict: **recreatable** (from held binary plus docs). U4 D3 S8.

**H2. KL0 opcodes not yet witnessed, and the full built-in set.**
- Layer: H.
- Docs: `sysidat` (held decode table); TM-444; TR-265. The 1985 "KL0
  組込述語説明書" and the 1988 "PSI/SIMPOS KL0説明書" are not held.
- Completeness: partial.
- Today: `kl0_opcodes.tsv`, 206 rows (183 KNOWN-PLAINTEXT, 23
  INFERENCE, 2026-12-15: CIL's blt 53 complement and pmi d8
  absolute_cut), checked against the held mnemonic table
  (`ref/psi3/sysidat.py --names`). The built-in names come from cil's
  `class builtin` (HELD COPY, 176 name/arity pairs). The built-ins the
  SIMPOS-only applications call and espc lacks have one row each in
  `gaps.md` (`BLT-*`, from `esp_census.md`).
- Route / oracle: H1 defines them. Until then, known plaintext.
- Size: M. Unblocks: each refused method.
- Verdict: **partial**. U3 D3 S3.

**H3. `sysinit`.**
- Layer: H.
- Docs: none.
- Completeness: binary, its map read.
- Today: the map (`asm/pu_sysinit.py`, `docs/pu_microcode_inference.md`
  5): init microcode at 5000, three tag tables (5280 is KL0's, F6
  second milestone, `ref/psi3/README.md`), the mnemonic table at 5b81,
  the decode-table copy at 6800. What the init microcode at 5000
  initialises is open.
- Route / oracle: read it after H1.
- Verdict: **partial** (the map read; the init microcode not). U1 D1.

**H4. PSI devices.**
- Layer: H.
- What: the bitmap display, keyboard, mouse, disk, floppy, magnetic
  tape, printer, LAN, sound.
- Docs: `ESPtex/overview-e.tex:576-830` (PSI hardware specification
  tables, read); Mitsubishi Denki Giho PSI II and PSI/UX articles (held,
  via `LIT_MANIFEST.md` §1.7).
- Completeness: specifications.
- Sound (2026-12-27): `sound_generator` plays to WAV files (`psi/readme/sound.md`); the serial line, `psi/readme/rs232c.md`.
- Today: display and keyboard (`winfb`, `winview`); disk as host files
  (`psi/simpos_fs.py`). Floppy, tape and printer: none.
- Route / oracle: devices only as the programs need them (no held
  program needs tape). Printer: see S18.
- Size: M. Unblocks: S17, S18.
- Verdict: **partial**. U1 D3 S3.

### 3.4 SIMPOS (layer S)

SIMPOS as software is lost. Fragments are held; see §4 W2.

**S1. The Librarian (interactive program).**
- Layer: S.
- Docs:
  - TM-134 folio 62, 67 Fig. 6-4 (read);
  - TM-143 p3; TM-181 p4; TM-229 p6; TM-785 p3; TM-786 p4-5;
    IPSJ 118681 Fig. 2 (`menu_list`); IPSJ 36239 p5 (the catalogue
    dialogue) (all via `librarian.md` §1, §5);
  - `ESPtex/program-e.tex:5250-5935` (packages, read);
  - TM-388 pp. 92-101;
  - HELD COPY `cil/src/ds_bep.esp:1777-3518` (read: three SIMPOS 6.1
    classes).
- Completeness: behaviour, screens and source fragments.
- Today: **the program runs** (L1-L3, 2026-12-02,
  `psi/readme/librarian_program.md`, `psi/test_tutorial.py`):
  `standin/librarian.esp` from the system menu, Catalogue (the HELD COPY
  6.1 library_utility), Compile (espc through an OURS hook) and Print;
  since 2026-12-10 Execute, Save, Load, Classes and Info
  (`psi/readme/simpos_tools.md` §2, `psi/test_simpos_files.py`). Check,
  Uncompile, Delete and Predicates answer `not stood in.`; the class
  object is made by espc, not by the held `librarian_class_generator`
  (L3's second half). The host loader `psi/librarian.py` (OURS) stays
  the reference. Since 2026-12-26 also in its 5.0 form, with the menus of IPSJ 118681, packages and environments (`psi/readme/simpos_tools.md` §2b).
- Route / oracle: §1.3 L1-L3. Oracles: Fig. 6-4, TM-143 messages, and
  the loader's own results as a cross-check.
- Size: L.
- Unblocks: tutorial T4; installing all 15 SIMPOS applications (their
  INSTALL files catalogue into packages, e.g. CHAL, `apps_plan.md` §4);
  CHAL's run-time `make_class_object`.
- Verdict: **recreatable**. U5 D4 S5.

**S2. The Librarian's other natures (folded into §1.3 L2).**
- Layer: S.
- What: `librarian_version`, `_delete`, `_package`, `_spy`,
  `_reference`, `_fdd`, `_subroutine`, `as_assert_utility`,
  `librarian_catalogue`, `as_class_maker` and `compiler_error_reporter`.
- Docs: names in the held copy; partial behaviour in `librarian.md` §3,
  §5.
- Completeness: interfaces.
- Today: the eleven stood in since L2 (2026-12-02,
  `psi/readme/librarian_program.md`; INTERPOLATED: names HELD COPY,
  bodies OURS): librarian_catalogue's three methods and as_class_maker
  make_all_classes/2; the other nine are empty natures, refusing loud
  when a send reaches them.
- Route / oracle: from callers and `librarian.md`, as each is reached.
- Size: M. Unblocks: Librarian commands beyond the tutorial.
- Verdict: **partial**. U2 D2 S3.

**S3. Pmacs (the program and the editor).**
- Layer: S.
- Docs:
  - `pmacs.md` §1-§8 (ESP overview `overview-e.tex:1300ff`, PIMOS
    `man15`, the KWIC manual, held call sites);
  - TM-229 p6, p7-8 (menu screenshot; kana-kanji);
  - TM-181 p4; TM-225 p7;
  - TM-639 p8: Pmacs, 93 classes, about 14,300 lines (via
    `notes/trtm_progsys.md`).
- Completeness: behaviour and screens.
- Today: **the documented feature set runs** (2026-12-11, `pmacs.md`
  §9, `psi/test_pmacs.py`: 21 capabilities, 20 implemented, among them
  the CIL manual's printed command list, M-x set_package and
  catalogue_and_save); the program since P1 (2026-12-03,
  `psi/readme/pmacs_program.md`, `psi/test_tutorial.py`):
  `simpos##pmacs` (`standin/pmacs.esp`) from the system menu, the window
  swept by mouse, the EDITOR MENU's 8 items, Find File / Write File /
  C-x C-s with TM-134's save echo `<name> > write end`, over the editor
  stand-ins (`standard_editor`, `pmacs_window`, `pmacs_display`,
  `editor_text_buffer`, `editor_command_interpreter`,
  `pmacs_standard_editor`), every selector held code sends (window M10).
- Since 2026-12-12 all 21 documented features run (`pmacs.md` §9.2):
  kana-kanji conversion of a region or while typing, sequential or
  batch, next candidate or a menu (IPSJ 114007 §4, the museum video),
  with SKK-JISYO as the dictionary (OURS-SUBSTITUTE, `psi/skk_jisyo/`);
  the mark and the input start drawn in reverse video (owner decision 2,
  `pmacs.md` §4.2).
- Open (`pmacs.md` §9.3): the rest of the "over 100 commands" (the list
  is not printed); the 「 cursor (the block cursor is kept). Since 2026-12-26 111 bound commands (`pmacs.md` §9.7).
- Route / oracle: §1.3 P1, then the open items, each from `pmacs.md`.
  Oracles: TM-229 p6's menu; TM-134 T3 (the saved file equals the
  transcription).
- Size: M.
- Unblocks: tutorial T3; papyrus and cal run whole; every SIMPOS
  application's text windows (TM-229 p5: every character window is a
  Pmacs window).
- Verdict: **recreatable** (RECONSTRUCTED-FROM-MANUAL plus INFERENCE).
  U5 D3 S3.

**S4. The debugger in full.**
- Layer: S.
- What: trace, spy, leash, the Debugger Menu, the state window, the
  whiteboard.
- Docs:
  - TM-181 p4-5 (trace line), TM-126 p6, TM-125 p23, TR-057 p8,
    TM-229 p7 (via `notes/trtm_progsys.md`);
  - **DERIVED source**: `cal-esp/deb2.12/` (27 `.esp` files, read by
    listing; stamped `<SIMPOS.E.DEBUGGER>SAVE.ESP.3, 14-Apr-87`), with
    its manual `cal-esp/deb_jman/debug.tex` (1992, SIMPOS 7.0) (via
    `finds.md` §3, §5a).
- Completeness: fragments and behaviour.
- Today: the listener plus, since 2026-12-10, the tracer, spy points,
  the inspector and the error window (`psi/readme/simpos_shell.md` "The
  debugger", `psi/test_simpos_shell.py`): TM-181 p4-5's `trace.` and its
  CALL / EXIT / FAIL lines with step, skip_predicate, leap, fail and
  no_trace; `spy(Sel).` (TM-229 p7); TM-181 p5's error window word for
  word. RECONSTRUCTED-FROM-MANUAL from the manuals, not compiled from
  deb2.12. The leash, the Debugger Menu, the state window and the
  whiteboard items followed (2026-12-13, -14), and on 2026-12-26 the trace
  below a typed send in interpretive classes, a gate per port, the Spy
  window whole, break, the inputs and a settings file. Not built: the
  clause ports and built-in goals.
- Route / oracle: compile deb2.12 with espc. Strip the CAL edits (dated
  1990-91), labelled. The oracle is debug.tex's menus and the trace line
  of TM-181 p4.
- Size: L.
- Unblocks: the tutorial's debugging; the "Debugger Menu" items.
- Verdict: **recreatable** (DERIVED). U3 D4 S5.

**S5. The inspector.**
- Layer: S.
- Docs: TM-229 p7 = IPSJ 36239 p6 (prose and the 2.50 screen). The
  operation manual's 「インスペクタ」 is cited by debug.tex and not held.
- Completeness: one screen and its prose.
- Today: `inspect(V).` in the debugger (2026-12-10,
  `standin/inspector.esp`, `psi/readme/simpos_shell.md`,
  `psi/test_simpos_shell.py`) opens a pop-up `Inspector`: the object,
  one item per slot `name = value`, `exit`, descending into an object
  slot (RECONSTRUCTED-FROM-MANUAL from that screen; the pop-up form and
  the typed goal OURS). `from_WB` since
  2026-12-14; changing a value, `parameters`, `break` and the objects of
  the Memory pane since 2026-12-26.
- Route / oracle: the screen above; more only from §7 (a3), the 1988
  操作説明書.
- Verdict: **partial** (was **not** until the 2.50 screen was read,
  2026-12-10). U2 D2.

**S6. The interpreter class (`:interpret(#interpreter, Term)`).**
- Layer: S.
- Docs: the built-in table HELD COPY `cil/src/cil_kl0.esp:74` (via
  `finds.md` §2); TM-225 p7 (interpretive against compiled code); call
  sites in CHAL.
- Completeness: interfaces plus the built-in table.
- Today: **runs** (2026-12-27, `psi/readme/interpreter_gc.md`): 106 of the
  held table's 187 built-ins, sends, macros, cuts by level, `bind_hook`, an
  interpreted class's asserted facts and rules; CAL's ESP goals, KWIC's
  `comm/4` and CIL's control built-ins run through it.
- Route / oracle: a meta-interpreter over kl0, OURS body, with the held
  built-in table. The oracle is CHAL's README session.
- Size: M.
- Unblocks: CHAL (`apps_plan.md` §4.2); interpretive code in the
  debugger.
- Verdict: **partial**. U3 D2 S3.

**S7. The shell.**
- Layer: S.
- What: prompt `$`, command `call`.
- Docs: `shell.md` (TM-786 p5, TM-225 p7, TM-388 p82).
- Completeness: behaviour, thin.
- Today: **runs** (2026-12-10, `psi/readme/simpos_shell.md`,
  `psi/test_simpos_shell.py`): `simpos##shell` from the system menu,
  `shell_1` with the `$ ` prompt, `call Pkg##Class` (TM-786 p5), `alias`
  (kwic's INSTALL), the login file's `shell_transient` (kappa2),
  arguments and `{ file` as get_arguments/2 delivers them, each command
  in its own process; each method graded. Open: built-ins beyond the
  held ones (simpos_shell.md open decision 1).
- Route / oracle: from `shell.md` §8's documented 49% of methods. The
  oracle is TM-786 p5's `$ call pkg##class`.
- Size: M. Unblocks: the 5.0 session; program start by name.
- Verdict: **partial**. U3 D2 S3.

**S8. The file manipulator.**
- Layer: S.
- Docs: menu names (TM-143, TM-181, TM-229); the window
  `file_manipulator_1` in Fig. 6-4 (read); IPSJ 36239 p7 (the 2.50
  listing and the file pop-up's eleven items, SCREENSHOT); IPSJ 114016
  (what each item does, PRINTED table); window.md and shell.md rows.
- Completeness: name and screens.
- Today: **runs** (2026-12-10, `psi/readme/simpos_tools.md` §1,
  `psi/test_simpos_files.py`): `standin/file_manipulator.esp` from the
  system menu lists a directory as IPSJ 36239 p7 prints it and opens
  directories; a file's pop-up copies, renames, deletes, describes,
  counts words, dumps, or types it in a Pmacs window; `copy to fdd`,
  `pattern search` and `to whiteboard` answer `not stood in.`
  (SCAFFOLDING: no program held). Pattern search since 2026-12-26.
- Route / oracle: from screens only, so most of it would be OURS.
- Size: M. Unblocks: file handling by hand in a tutorial.
- Verdict: **partial** (thin). U3 D1 S3.

**S9. File-system classes.**
- Layer: S.
- What: TR-524 App. A's nine, `binary_file`, `local_binary_file`,
  `logical_file`, `local_logical_file`, `logical_object`,
  `binary_file_accessor`, `file_accessor`, `remote_binary_file`,
  `buffer` (corrected 2026-12-10: the list here before named `file`,
  `as_file`, `directory_file` and `index`, which are TM-065 / TR-059 /
  TR-056 classes, `as_file` NAMED only in App. A).
- Docs: TR-524 App. A (PRINTED-SOURCE for nine classes, PDF p37ff;
  `printed/classes.tsv`); the CESP port `morphana/_simpos/bfiles.esp`
  (via `finds.md` §5a.3).
- Completeness: full listings for the class layer. The disk format is
  prose (TR-524).
- Today: **done for the nine** (`psi/test_simpos_fs_classes.py`):
  stood in from App. A (2026-12-10,
  `psi/readme/simpos_fs_classes.md`; PRINTED natures and methods; elided methods a held
  caller needs from the CESP port, HELD-SOURCE, or INFERENCE); ROAM and
  the file manager are OURS local-only glue; the on-disk side
  (`physical_binary_file`, `simpos_fs.py`) stays OURS. `directory.esp`
  is unchanged (no App. A body; Table 3 names only).
  `test_simpos_fs_classes.py` runs TR-524's p12-p14 examples.
- Route / oracle: transcribe the TR-524 classes (local ones; the ROAM
  remote dispatch is stubbed) and put `simpos_fs` under them. The oracle
  is TR-524's printed bodies, plus Pmacs save and find-file unchanged.
- Size: M. Unblocks: fidelity of every file use.
- Verdict: **recreatable**. U3 D4 S3.

**S10. The window system's mixin structure.**
- Layer: S.
- Docs:
  - PRINTED `bare_window`, `with_border`, `with_label` and
    `window_with_border_and_label` (TM-065 pp. 15-16), none stood in
    under its own name;
  - TM-125 (about 45 methods with no owner);
  - which mixin owns which method is unknown (`gaps.md` rank 1);
  - the settling manual, 「SIMPOSプログラミング説明書(II) 入出力編」, is
    not held.
- Completeness: fragments and interfaces.
- Today: windows M0-M11 (`basic_window.esp`, mostly OURS).
- Route / oracle: re-base `basic_window` on the four printed mixins (C5).
  The rest waits for D-entries.
- Size: M. Unblocks: fidelity of every window.
- Verdict: **partial**. U3 D3 S3.

**S11. Supervisor pieces printed but not stood in.**
- Layer: S.
- What: `event`, `tap`, `buffer`, `interrupt_process`,
  `as_permanent_object`, `as_bucket`; pools.
- Docs: TM-100, TR-056, TR-059 (`printed/classes.tsv`).
- Completeness: full or partial listings.
- Today: nothing. No held caller has needed them so far.
- Route / oracle: transcribe when a caller needs one.
- Size: S each. Unblocks: none yet.
- Verdict: **recreatable**. U1 D4 S2.

**S12. Process dispatch, scheduler and user management.**
- Layer: S.
- Docs: TM-100 (not the dispatch); ESP overview supervisor figure;
  TM-229 p5 (the login file).
- Completeness: behaviour.
- Today: `process.esp` (PRINTED plus INTERPOLATED), kl0's single
  scheduler, `user.esp`/`password_list.esp` (OURS user `pmpsi`); since
  2026-12-10 the typed login (`login_program.esp`, OURS) and `me`/`me`,
  the unregistered general user (TM-134 folio 62), and `shut down`
  (coordinator.esp, TM-134 folio 63).
- Route / oracle: as the tutorial needs. T1 `me`/`me` done (2026-12-10).
- Size: S. Unblocks: T1.
- Verdict: **partial**. U2 D3 S2.

**S13. The kernel's memory manager and GC on the PSI-III.**
- Layer: S.
- What: `collect_stack_garbage`, `collect_garbage`, `collect_free_pages`,
  the generational new-area/old-area GC with the NHB pointer.
- Docs: **TM-1021** (read): measurements (Tables 1-5), execution modes
  1-3, and the system-menu item "garbage collection" (TM-181 p3).
- Completeness: design plus measurements.
- Today: **runs** (2026-12-27, `psi/psigc.py`,
  `psi/readme/interpreter_gc.md`): TM-1021's old and new area, heap trail,
  modes 1-3 and choice of mode over kl0's heap; the system-menu item
  collects and shows the figures.
- Route / oracle: TM-1021 (Table 3's modes, Table 1's area names); every
  PSI test run with collections forced.
- Size: S. Unblocks: the system-menu item.
- Verdict: **partial**. U1 D3 S2.

**S14. IPL and boot modes.**
- Layer: S.
- What: user, developer and system modes; the IPL from floppy written in
  ESP.
- Docs: `overview-e.tex` kernel table (read); `simpos/README.md` §4.6.
- Completeness: prose.
- Today: `boot_process.esp` (INTERPOLATED), boot route B3-B8.
- Route / oracle: nothing more is needed for the tutorial.
- Verdict: **partial**. U1 D2.

**S15. The KL0 tracer.**
- Layer: S.
- Docs: `overview-e.tex` kernel table (one line); TR-087 PDF p11 §5.4 (a
  paragraph: "the system tracer").
- Completeness: name and one paragraph.
- Today: built 2026-12-27 (`psi/readme/system_tracer.md`, `psi/test_system_tracer.py`): a separate process that traces another at the KL0 level, ports and instructions; its commands are the ESP debugger's by INFERENCE.
- Verdict: **partial** (was **not**). U1 D1.

**S16. The network.**
- Layer: S.
- What: PSI-NET, TCP/IP sockets, TELNET, FTP, ROAM.
- Docs: TM-430 p3 (prose); TR-283 (ROAM semantics, complete); IPSJ
  TELNET/FTP papers (IPSJ 4E-7, 4E-9, held, read in part,
  `simpos/subsystems/notes/ipsj.md`); "Down-sized PSI/SIMPOS TCP/IP
  Network System Manual" (cited `Eman/e-network.tex:56,80`, not held).
- Completeness: behaviour for ROAM, prose for the rest.
- Today: LIA-net (PSI-NET) runs, with Talk and the lia login to PIMOS
  (2026-12-27, `docs/lia_net.md`); `tcpip_network_subsystem` and
  `common_network` (INTERPOLATED, minimal).
- Route / oracle: read the IPSJ papers first. ROAM only if a
  remote-file caller appears.
- TCP/IP, FTP, TELNET, mail, ROAM and the files of other PSIs run since
  2026-12-27 (`docs/simpos/tcpip.md`, `psi/test_tcpip.py`).
- Size: L. Unblocks: pimscsi's socket services (P5a).
- Verdict: **partial**. U2 D2 S5.

**S17. The magnetic tape system and manipulator.**
- Layer: S.
- Docs: `overview-e.tex` I/O table (ANSI/JIS labelled and unlabelled); IPSJ
  36239 p7 (the manipulator's menu); Kappa-II's calls (IFS No.12,
  `TGTSMT.ESP`, `BCKFIF.ESP`: the classes and selectors, HELD usage).
- Completeness: name, one paragraph, one screen, an interface by its use.
- Today: built 2026-12-27 (`psi/readme/magnetic_tape.md`, `psi/test_magtape.py`): the tape classes and the manipulator on a tape image; ICOT's compiled Kappa-II tape code writes and reads one. Not built: a file over several volumes, the package `cmt`.
- Verdict: **partial** (was **not**). U1 D1.

**S18. The printer system and spooler manipulator.**
- Layer: S.
- What: the held `login.com` item `spooler_manipulator`; HARDCOPY.
- Docs: `overview-e.tex` (format control, spooling); menu names.
- Completeness: name and one paragraph.
- Today: runs (2026-12-26/27, `psi/readme/spooler.md`; `psi/test_printer.py`, `test_spooler.py`, `test_printing.py`): the queue on the disk, the spooler's process, the manipulator, HARDCOPY, `printer`, `format_printer`, `hard_copy/9`, pages as PNG files; EUODHILOS, Kappa-II, KWIC and COGITO print through it. No code of it is held. Not built: a real circuit under remote print (it waits for LIA-net).
- Route / oracle: IPSJ 33rd convention 4D-12 (`lit/ipsj/114017_KJ00001330823.pdf` pp. 1-2, read 2026-12-12): `virtual_printer`, `printer_spooler` inheriting `as_spooler`, a management file that survives shut-down, the manipulator's four functions; `overview-e.tex` 1271-1273, 1432-1435. Survey grade B (`reconstruction_survey.md`, 2026-12-12).
- Verdict: **partial** (was **not** until the 4D-12 paper was read, 2026-12-12). U1 D2.

**S19. The font editor.**
- Layer: S.
- Docs: TM-115 (the font editor report; `notes/tm115.md`). The `.font`
  format family f822 is decoded; the held `psdpim/FONT.DIR` holds 6
  fonts and an icon.
- Completeness: behaviour and screens.
- Today: built 2026-12-14 (psi/readme/font_editor.md): system-menu item, char and pattern modes, TM-112's first trip, an edit saved and read back equal; ROTATE, REFLECT, DRAW LINE, FLOPPY not implemented, as in TM-112. Since 2026-12-27 DRAW follows the mouse and the middle button moves the box.
- Route / oracle: from TM-115's screens and dialogues. The oracle is
  TM-115 plus the held fonts read back.
- Size: L. Unblocks: no held program.
- Verdict: **recreatable**. U1 D3 S5.

**S20. The pattern editor (held `login.com` item), graphics editor, Edips (structure editor), document processing, kana-kanji conversion.**
- Layer: S.
- Docs:
  - Edips: TR-057 p9, TM-126 p6 (menu and status line);
  - kana-kanji: TM-229 pp. 7-8 (prose);
  - document processing: the "Japanese document edition" manual (volume
    4), not held;
  - pattern and graphics editors: names only.
- Completeness: name to prose.
- Today: Edips built in part 2026-12-27 (psi/readme/edips.md): the screens' window, menu and messages, both modes, the transducer, macros and undo; the graphics editor taken to be the PSI graphics tool (psi/readme/drawing.md); the pattern editor taken to be the font editor under its later name (`psi/standin/pattern_editor.esp`, owner 2026-12-26). Document processing: nothing.
- Route / oracle: none faithful except Edips' menu.
- Survey grade B (`reconstruction_survey.md`, 2026-12-12): Edips (TR-087 p. 8, TM-126 p. 6, the video's `edips` window); the graphics editor (`overview-e.tex` 1467-1469) is probably the PSI graphics tool of TM-785, a full manual (INFERENCE; register row RCN-graphics_tool).
- Verdict: **partial** (Edips and the graphics editor; the pattern editor and document processing stay names). U1 D2.

**S21. Window manipulator, process manipulator, user process list, whiteboard.**
- Layer: S.
- Docs: TM-143, TM-181, TM-229 menus; TM-181 p3.
- Completeness: screens.
- Today: the window manipulator is stood in (M7). The whiteboard (2026-12-14,
  `psi/standin/whiteboard.esp`, shell.md §2.5): the coordinator's object, Pmacs's
  From/To Whiteboard, the Debugger Menu's items, the inspector's from_WB, the file
  manipulator's to whiteboard, control#"r"/"w" in the line readers, and the OURS
  macOS clipboard bridge. Since 2026-12-27 the system menu has its item, the
  user process list and the process manipulator (`psi/readme/simpos_tools.md`
  §1b, `psi/test_procman.py`). Their windows are OURS: no picture is held.
- Route / oracle: from the texts (TM-181 p3, fuzclust README, TM-100 Fig. 3.1).
- Size: S each. Unblocks: system-menu completeness.
- Verdict: **partial** (the windows' look; `window manipulator`, `network`, `kanakan initiate`, `login` as menu items). U1 D2 S2.

**S22. System fonts (`>sys>font>kanji_16.font` etc.).**
- Layer: S.
- Docs: names in `required/pathnames.tsv`; the format decoded for f822.
- Completeness: name and format.
- Today: `psi/fonts/kanji_16.font` (2026-12-09, `psi/fonts/README.md`):
  held grape_16 glyphs for level 1 and rows 21-2e (INFERENCE: the system
  kanji_16), OURS-SUBSTITUTE Shinonome 16 for level 2; kanji_24 and
  kanji_28 not built (`gaps.md` rows FONT-*).
- Route / oracle: none faithful for kanji. Use the held psdpim fonts
  where they fit.
- Survey grade B (`reconstruction_survey.md`, 2026-12-12): the format is decoded and the fonts rule (owner, 2026-12-12) names the glyph sources; the FONT-* rows carry the work.
- Verdict: **partial**. U2 D2.

**S23. The `#` constants' numeric values (`key#`, `mouse#`, `pf#`, `control#`).**
- Layer: S.
- Docs: `cil_esp.esp:120-254` (the families, no values); `gaps.md`
  rank 2.
- Completeness: interfaces.
- Today: PRINTED values (2026-12-30): TM-388 (ESP Guide, 1987) App. E
  "KEYBOARD CODE ENTRY TABLE", pp.160-162, in `psi/espc.py` key_constant
  (owner decision 2026-12-30, adopt whole; `docs/simpos/subsystems/
  window.md` §3.5). Only `key#etx` stays OURS. That the later releases kept
  the 1987 table is INFERENCE.
- Route / oracle: the print; held `.ptf` code that compares a read code
  with a constant (kl0) would confirm it for the held release.
- Size: S. Unblocks: every read site (more than 600 uses).
- Verdict: **done** (printed). U3 D2 S2.

**S24. `stop_watch` and the call counter.**
- Layer: S.
- Docs: **`ESPtex/program-e.tex:10018-10045`** (read; the method table:
  create, start, stop, reset, show; measurement cannot span two days).
  The call counter is in the same section, §"Evaluation method"
  (program-e.tex:9993ff).
- Completeness: interfaces and behaviour.
- Today: both stood in, the counting not wired (2026-12-10,
  `psi/test_tutorial_me.py`): `stop_watch.esp` has the table's five methods
  (since CHAL, 2026-12-08), RECONSTRUCTED-FROM-MANUAL, with no clock
  (time.esp's slot); the "not printed" claim was corrected then (§4 W3).
  `call_counter.esp` (2026-12-10): the table's 38 selectors; the settings
  (PRINTED defaults) kept and read back, start/stop/reset; the counting
  itself, its lists, sorts and outputs refuse loudly (the interpreter
  is not wired to the counter). Example 2's selectors disagree with the
  table in four places (recorded in the file's header). A probe
  (2026-12-10) with kl0's trace hook and the predicate entry offsets
  counts Example 2's run as printed (partition/local/4 15,
  quicksort/local/3 11, quicksort/cmp/3 1); the printed total (81, from
  the RATE column) is not explained by the three rows (27).
- Route / oracle: C1. Example 2's printed output (partition/local/4 15,
  quicksort/local/3 11, quicksort/cmp/3 1) is the oracle; the counts are
  reachable (above), the wiring is open (a Python model; the trace hook
  is shared with mendels.py).
- Size: XS. Unblocks: the kappa2 SVCTL timer, pimmcsp's load_timer.
- Verdict: **recreatable**. U2 D4 S1.

### 3.5 ESP and KL0 language pieces (layer E)

**E1. The ESP compiler inside SIMPOS.**
- Layer: E.
- Docs: TM-388 App. A (grammar); the ESP manual (`program-e.tex`); code
  generation by known plaintext only.
- Completeness: language full; code generation partial.
- Today: `psi/espc.py` (OURS, host).
- Route / oracle: keep espc as the labelled OURS compile behind L3. The
  oracle is cell-for-cell agreement with held `.ptf` (243 of 991
  paragraph predicates and more, `psi/readme/espc.md`).
- Size: L (closing the unwitnessed constructs). Unblocks: every compile.
- Verdict: **partial** (the real compiler is not documented at code
  level). U5 D3 S5.

**E2. The after-demon order.**
- Layer: E.
- Docs: TR-044 and TM-388 against the thesis (`layers/ESP.md`).
- Completeness: a conflict.
- Today: a switch.
- Route / oracle: a held class whose behaviour depends on the order.
- Size: XS once found.
- Verdict: **partial**. U2 D3 S1.

**E3. Common ESP 3.3.**
- Layer: E.
- Docs: `ifs/INFO` cesp pages.
- Completeness: name.
- Today: nothing.
- Route / oracle: `ifs/INFO.tar.Z` member `cesp` (read 2026-12-12), "A guide to converting ESP programs to CESP programs": environment (SUN4, SunOS 4.x, X11R4), the built-in differences (`heap_vector` / `stack_vector` as `impure_vector` / `pure_vector`, operators, I/O). The CESP Language Manual it cites is not held. A CESP mode of espc, checked by the held CESP packages (IFS 14, 37, 43). Survey grade B (`reconstruction_survey.md`, 2026-12-12).
- Verdict: **partial**. U1 D2.

### 3.6 Applications (layer A)

**A1. TM-134's tutorial program.**
- Layer: A.
- What: examples 13, 14 and 16, `with_user_window`, `hypocycloid_drawer`
  and its `as_program` form.
- Docs: TM-134 folio 49-50, 58, 60-61, 66 (read).
- Completeness: **full listing plus screens and values**.
- Today: **the whole tutorial runs** (T1-T7, §1.2; `psi/test_tutorial.py`,
  `psi/test_tutorial_me.py`): transcribed (TA, 2026-12-02), typed in
  Pmacs and saved (T3), catalogued and compiled (T4), run from the
  debugger as Fig. 6-3 prints it (T5) and in the process form as
  Fig. 6-4 (T7, 2026-12-03); since 2026-12-10 from the `me`/`me` login
  (T1) to `shut down` (T6). Since 2026-12-14 also the manipulator move
  in Fig. 6-3's caption: the second window moved to (344, 7), MEASURED on
  the figure (`psi/readme/pmacs_program.md` "Fig. 6-3's move").
- Route / oracle: transcribe (§1.3 TA). Figs. 6-3 and 6-4; sin and exp
  values.
- Size: S. Unblocks: tutorial T5, T7.
- Verdict: **recreatable**. U5 D5 S2.

**A2. Other printed example programs.**
- Layer: A.
- What:
  - the ESP manual's sorting program on a tree structure
    (`program-e.tex:1992-3651`, read by heading);
  - the user example code printed in TM-115, TM-785, TM-786, TM-181,
    TM-143, TM-229 and TM-388 (via `finds.md` §5b);
  - the demo programs named in TM-229 p5 (Escher, Oekaki, Queens,
    Squares, Bounce), which are names only except `escher.esp` in TM-143
    p3's catalogue messages.
- Completeness: full listings for the manual and report examples; names
  for the demos.
- Today: nothing.
- Route / oracle: transcribe as second-tutorial material. The printed
  results are the oracles.
- Size: S each. Unblocks: tutorial chapters 2 and up.
- Verdict: **recreatable** (examples); demos **not**. U3 D4 S2.

**A3. SAM, IFS 27 (computer algebra, ESP on SIMPOS, 600 KB).**
- Layer: A.
- Docs: abstract only, `ifs/_catalogue/abst/027.html` (read: features
  list, "manual (Japanese)").
- Completeness: abstract.
- Today: reconstructed 2026-12-27 (`psi/readme/sam.md`, `psi/sam_esp/`, `psi/test_sam.py`): 16 ESP classes run from the system menu; the algebra from the algorithm reports, every printed result in the reports in git matched; the language and command names INFERENCE (the 5L-10 paper and the thesis were not reachable).
- Route / oracle: acquisition. The commented path
  `solver-prover/simpos/sam.tar.Z` gives HTTP 500 and 404
  (`IFS_MANIFEST.md`).
- Search 2026-12-09 (READ; files in `nonlocal/LIT_MANIFEST.md`,
  addendum 2026-12-09):
  - Probably never released. The CMU AI Repository's ICOT mirror
    (updated 1995-02-13,
    https://www.cs.cmu.edu/Groups/AI/areas/icot/reasonng/0.html) lists
    `*preparing* [27] SAM`, as does the Prime Time Freeware for AI 1-1
    CD (`lit/web/archive.org/`).
  - The Wayback captures of `AITEC/IFS/IFS-abst/027.html` (1998-05-29,
    1999-02-18) already print `[??K]`. The full icot.or.jp capture
    index has no `tar.Z` and no `solver-prover` path.
  - Archive.org, Software Heritage, CiNii, NDL and JSSAC have no
    record of the source or the manual.
  - Paper, HELD: IPSJ 39th National Convention 1989, 5L-10, p.118,
    「PSI上の数式処理システムSAM」 (`lit/ipsj/117096_KJ00001335366.pdf`,
    image only). Authors: 竹島卓 and 野呂正行 (Fujitsu), with 須永知之,
    塚本有子 and 井深克憲 (Fujitsu SSL). It describes a Prolog-like
    user language and up to 80 MB of PSI-II main memory.
  - History, HELD: 竹島卓's thesis (Kobe 2005, 乙2848, §3.3.2
    pp. 59-64, `lit/theses/kobe_D2002848_takeshima.pdf`).
    - ICOT contracted Fujitsu IIAS in 1985 for a PSI demonstration
      system aimed at Risch integration. SAM was finished in March
      1989; its distinctive feature was factorisation over algebraic
      extension fields.
    - The group then restarted in C, and that engine became Risa/Asir
      (1990). Risa/Asir succeeds SAM but holds no SAM code.
  - Algorithm reports, HELD: TR-155, 181, 194, 329, 365 and 463, and
    TM-418, 475 and 698.
  - Who might still hold a copy (named, not contacted): 野呂正行
    (Rikkyo, the Risa/Asir author), 竹島卓, 横山和弘 (Rikkyo), Fujitsu
    SSL's delivery tapes, and JIPDEC/AITEC's IFS deposit tapes.
- Survey grade B (`reconstruction_survey.md`, 2026-12-12): reduced, from the algorithm reports and the 5L-10 paper; no user manual is held.
- Verdict: **partial** (the algorithms; the user language from one page). U1 D2.

**A4. QUTE, IFS 26.**
- Layer: A.
- What: a UNIX program, not this machine.
- Docs: FGCS'84 `fgcs/1984/FGCS84en-proc/84eFLP1-2.pdf` (9 pp.): syntax, semantics, examples. Survey grade A (`reconstruction_survey.md`; TR-106, the operating manual); not this machine (DEC-2060).
- Today: built 2026-12-27 (`psi/readme/qute.md`): a standalone interpreter (host OURS); TR-106's debugger session and its seven programs run.
- Route / oracle: TR-106's printed sessions and results; an original from a holder would replace it.
- Verdict: **partial** (the language and top level from the manual; the DEC-10 Prolog host is not here).

**A5. The CAL cross system.**
- Layer: A.
- Docs: `man30.j` §6.1; the commented `login.com` item `cal##cal_manipulator`.
- Completeness: name.
- Verdict: **not**; no program needs it.

**A6. The FGCS'92 PIM/m benchmarks.**
- Layer: A.
- What: pentomino is not found; best-path's `bp` module is not held; the
  15-puzzle is held as a KLIB version that is not proven to be the
  paper's.
- Docs: via `environment_audit.md` §7.
- Route / oracle: search the TRs for printed text before calling any of
  them lost.
- Printed text found (survey grade B (`reconstruction_survey.md`, 2026-12-12)): FGCS'92 `92ePIM-2.pdf` pp. 8-9 (the programs, problem sizes, speed-up figures), TM-1260 p. 30, TR-742 pp. 9-11, TR-799 pp. 11, 20-22.
- Verdict: **partial** (pentomino and best-path rebuilt from the descriptions; the figures and the problems' known answers as oracle).
- **Rebuilt 2026-12-27** (`fgcs92_benchmarks.md`): both programs run on
  PIMOS and agree with independent programs of ours; the speed-up figures
  are not reproduced.

**A7. helic2's missing files (about 390 of 590) and rodin's modules (4 of 111 recovered).**
- Layer: A.
- Route / oracle: check new HELIC-II (IFS No.100) for helic2's files
  first (`apps_plan.md` §2). This is a check inside held archives, not
  recreation.
- Verdict: **unknown**.

## 4. Listed as lost, but held (or held in part), and other corrections

**W1. The PIM/m KL1 microcode.**
- Listed as lost: "LOST", "None" in `environment_audit.md` §2 row 4,
  §4.1 rank 1, §8.3; and `icot_software_survey.md` §4.
- In fact: `psdpim/PMPSI.DIR/pimm.MEkbn` is held. It is the Pseudo PIM/m
  KL1 firmware, executing on `ref/pu` and the Bluespec PU
  (`ref/pu/STATE.md`). TM-862 says the PSI-III and the PIM/m PE are one
  chip (memory "PIM/m real microcode").
- What is lost is only what is specific to the real machine, beyond the
  pseudo image (M1, M2).

**W2. "SIMPOS (all forms)".**
- Listed as lost in `environment_audit.md` §4.2 rank 1 and
  `icot_software_survey.md` §4.
- Fragments are held:
  - the SIMPOS 6.1 Librarian classes `librarian_class_generator`,
    `librarian_read_term` and `library_utility` (COPY, patched;
    `cil/src/ds_bep.esp:1774-3518`, read);
  - the `world` classes `pathname` (stamped `simpos7D`), `name` and
    `e_string` (`morphana/_simpos/`, CESP-ported; via `finds.md` §5a);
  - the interpreter's KL0 built-in table (`cil/src/cil_kl0.esp:74`);
  - the SIMPOS debugger, DERIVED (`cal-esp/deb2.12/`, read by listing).
- `pathname`, `name` and `e_string` are used. The Librarian and debugger
  copies are not run (§1.3 L2-L3, S4).

**W3. `psi/standin/stop_watch.esp`'s claim.**
- The file said: "no part of `stop_watch` is printed or held"
  (corrected by CHAL, 2026-12-08: the five methods, PRINTED).
- In fact the ESP manual prints its method table
  (`ESPtex/program-e.tex:10018-10045`, read). `finds.md` §5a.4 recorded
  this on 2026-11-24.

**W4. `hypocycloid_drawer` "printed only in part, TM-134 PDF p70".**
- Where the claim is made: `docs/simpos/boot_route.md:749`;
  `psi/readme/boot_route.md:711`.
- PDF p70 (folio 66) is indeed partial. It is the process (`as_program`)
  form, and its text says it describes "only the range modified or
  added" (改造・追加の範囲のみ記述する).
- The base class it modifies is printed whole at folio 60-61 (PDF
  p64-65). Its helpers are printed too: `with_user_window` at folio 58
  (PDF p62) and `trigonometric_function` at folio 50 (PDF p54).
- So both forms can be rebuilt exactly: the base, plus the folio-66
  changes.
- Read this session from page images at 55-70 dpi, with the oracle
  strings at 200 dpi. The transcription (TA) must read the code at
  250-300 dpi.

**W5. (A note, not a correction.)**
- `apps_plan.md` §7 says "sample2 is missing (`compile_missing`)" and
  also says to transcribe the samples from the primer.
- The primer prints `sample2` (`primer25.tex:679-701`, read), so it is
  a transcription target, not lost. It belongs to the held-items plan.

**W6. The ESP manuals.**
- Where the claim is made: `environment_audit.md` §2 row 14.
- Corrections:
  - The project has read the ESP manual (environment_audit.md §7, later
    the same day); "not opened" in row 14 is out of date.
  - Row 14 says "volumes 1 and 3 of 4". The held `ESPtex`
    (`overview-e.tex`, `program-e.tex`) is volume 1 (Overview) and
    volume 3 (Programming), so that part is right.
  - Volume 2 (Operations) and volume 4 (Japanese document edition) are
    not held (`overview-e.tex:186-240`, read). Volume 2 is the manual
    most wanted for §1 (§7 a1).

**W7. TM-1021 and TM-1022, listed as "held, unread".**
- Where the claim is made: `environment_audit.md` §5.3.
- Read now: they are about the PSI-III as PIM/m's front end.
  - TM-1021: SIMPOS's GC (S13).
  - TM-1022: the pipeline and benchmark timings (M4).
- Both are cited in the project only in survey and manifest rows (grep).

**W8. The PSI microinstruction format.**
- Listed as missing in `environment_audit.md` §4.2 rank 4, "no format
  document exists".
- That was already superseded by §7 of the same document (Nakashima's
  thesis). Repeated here because §4.2 still reads as lost.

## 5. Ranking

The owner's basics come first (lead's relay, 2026-12-02: "the librarian
and pmacs first ... usable ... in a tutorial"). The top of the order is
§1.3's tutorial chain, in dependency order. After it, the rest goes by
U×D÷S.

| Rank | Entry | U×D÷S | One line |
|---|---|---|---|
| 1 | A1 TM-134 tutorial program | 12.5 | Printed whole with screens and values; transcribing it turns T5/T7 into the real tutorial (TA) |
| 2 | S1 Librarian (with S2) | 4.0 | Screens, messages and SIMPOS 6.1 source copies held; no program today; gates T4 and every application install (L1-L2) |
| 3 | E1 in-system compile hook | 3.0 | Librarian `Compile` reaching espc (labelled OURS) and the held class generator (L3) |
| 4 | S3 Pmacs program | 5.0 | Editor stand-ins exist; `simpos##pmacs` and its menu complete T3 (P1) |
| 5 | S12 login and user (`me`/`me`, `shut down`) | 3.0 | XS items that finish T1 and T6 of the tutorial (done 2026-12-10) |
| 6 | S9 file-system classes | 4.0 | TR-524 App. A prints nine classes; today an OURS representation under Pmacs's saves |
| 7 | S8 file manipulator | 1.0 | Open in Fig. 6-4; "file handling" for a tutorial; thin documentation, mostly OURS |
| 8 | S4 debugger in full | 2.4 | DERIVED SIMPOS debugger source plus its 1992 manual, held and unused |
| 9 | S7 shell | 2.0 | `$ call`; the second (5.0) tutorial |
| 10 | S24 stop_watch and call counter | 8.0 | ESP manual table; stop_watch done (2026-12-08), call_counter's table stood in without counting (2026-12-10; counting open) |

Next, by score: A2 printed examples (6.0, the second tutorial), (S23 `#`
constants: done 2026-12-30, TM-388 App. E), S10 window mixins (3.0), H2 (3.0), S6 interpreter
(2.0, CHAL), S11 (2.0, no caller), H1 (1.5), S19 (0.6). E2 (6.0) waits
for a witness.

## 6. Cheap fidelity wins (a held manual or source specifies something we stand in for)

| # | Stand-in today | Held specification | Size |
|---|---|---|---|
| C1 | PARTIAL: `stop_watch.esp` five methods (2026-12-08); `call_counter.esp` 38 selectors, settings kept, counting refused (2026-12-10; the trace-hook route counts Example 2 as printed, not wired) | `program-e.tex:10018-10045` method table; call counter §"Evaluation method" (`program-e.tex:10073-10290`) | XS |
| C2 | `debugger.esp` (listener only, no cal-esp citation) | `cal-esp/deb2.12/` DERIVED SIMPOS debugger, 27 files; `deb_jman/debug.tex` | L |
| C3 | Librarian catalogue/generate: `psi/librarian.py` OURS, `library_utility.esp` 6 methods | HELD COPY `ds_bep.esp:1777-3518` (`librarian_class_generator`, `librarian_read_term`, 35-method `library_utility`) | M |
| C4 | done 2026-12-10: the nine App. A classes stood in (`psi/readme/simpos_fs_classes.md`); `directory.esp` stays INTERPOLATED | TR-524 App. A printed file classes; `morphana/_simpos/bfiles.esp` | M |
| C5 | `basic_window.esp` (14 PRINTED, 117 OURS labels) | TM-065 pp. 15-16 printed `bare_window`, `with_border`, `with_label`, `window_with_border_and_label` | M |
| C6 | tutorial run on `pimos_login_requester` | TM-134's own program (A1) | S |
| C7 | DONE (2026-12-10 the item; 2026-12-27 it collects and shows the figures, S13) | TM-1021 (GC modes, area table); label TM-181 p3 | S |
| C8 | DONE (2026-12-10): `me`/`me` typed at `login_program.esp`, footer `USER : me`; `pmpsi` kept for the boot route | TM-134 folio 62: `me`/`me` for unregistered users; footer `USER : me` | XS |

## 7. Documents referenced in what we hold but not held (acquisition gaps)

**(a) Not searched by exact title, searchable online: worth a search.**
- a1. The ESP/SIMPOS manual set's volume 2, "Operations", and volume 4,
  "Japanese document edition" (`overview-e.tex:186-240`).
  - Volume 2 is the beginner tutorial, the best replacement for TM-134
    in §1.
  - The English titles were never queried. The CiNii and NDL queries
    were Japanese and generic.
- a2. 「PSI/SIMPOS エディタ説明書」, the Pmacs manual (ICOT 1988, cited
  `cil/man/biblio.tex:84-97`). Recorded in
  `simpos/subsystems/sweep_2026-11-24.md:218`, but no search by this
  exact title is on record.
- a3. 「… 操作説明書(I)(II)(III)」 and 「… KL0説明書」 (ICOT 1988, same
  citation; same state).
- a4. "Down-sized PSI/SIMPOS TCP/IP Network System Manual" and "PSI
  Network System Manual" (`Eman/e-network.tex:56,80`). Recorded in
  `sweep_2026-11-24.md`; not searched.
- a5. IPSJ 29th convention paper 4E-6 (window classes, `gaps.md` rank 1).
  HELD since 2026-12-28 (TM-078 PDF pp.38-39; trtm_sweep_TM row 12): it does
  not name the mixins' owners, so rank 1 stays open.
  The IPSJ repository was searched by keyword
  (`web_search2_2026-11-24.md:181`), not for this paper's number.

**(b) Not online: ask the holder (owner action).**
- JAIST Library, five 1985 manuals: the CSP operating manual (MP7003-1),
  KL0 built-ins, SIMPOS operating, SIMPOS user's, and SIMPOS 1.5 changes
  (`literature_gaps.md` App. D Item 8 supplement B).
  - The SIMPOS user's manual (MP3001-1) would hold Pmacs's 1985 key
    bindings (`gaps.md` row 7).
- National Diet Library and Kawasaki library: TR/TM numbers with no PDF
  (App. D "Consolidated").
- The PIM/m at the National Museum of Nature and Science, and whatever
  media came with it.
- ETL's `espclass`, its CESP re-creation of 12 SIMPOS window classes
  (IPSJ 122601, `finds.md` §5). Ask the authors.

**(b) On paper at a named library: owner action (a visit or a request).**
- JAIST Library, five 1985 manuals: the CSP operating manual (MP7003-1),
  KL0 built-ins, SIMPOS operating, SIMPOS user's, and SIMPOS 1.5 changes
  (`literature_gaps.md` App. D Item 8 supplement B).
- National Diet Library and Kawasaki library: TR/TM numbers with no PDF
  (App. D "Consolidated").
- The PIM/m at the National Museum of Nature and Science, and whatever
  media came with it.

**(c) Searched twice or more: stop searching, keep the record.**
- SIMPOS software itself.
- The ESP system.
- CESP.
- KL0 or KL1 microcode source.
- `pimm_patch.com`.
- "Multi-PSI/V2 Console System (CSP) Operating Manual", "PIMOS 2.5
  Manual", "(Pseudo) Multi-PSI System Administration Manual", "Basic
  PSI/SIMPOS Operating Manual (1),(2)", "Basic System Administration
  Manual for PSI/SIMPOS Systems".
- QUTE and SAM.
- 「SIMPOSプログラミング説明書(II) 入出力編」 / 「ESPプログラミング説明書－入出力管理編」:
  no record in CiNii Books, NDL, Google Books or the IPSJ repository
  (`web_search2_2026-11-24.md:168-197`).
- 「小型化PSI/SIMPOS …説明書」, the 3.1, 5.0 and 8.0 editions: CiNii
  `小型化PSI` gave 0, and the JAIST OPAC was searched
  (`web_search2_2026-11-24.md:179`, `search_machines_2026-11-24b.md:109`).

Sources: `icot_software_survey.md` §4, §6; `literature_gaps.md` App. D;
`psi_acquisition.md` §1, §9, §12-§16.

Contacting holders (Mitsubishi Electric, JAIST, JIPDEC, the authors) is
outside the repository and needs the owner.

## 8. Counts (from §3's Verdict fields)

| Layer | entries | recreatable | partial | not | other |
|---|---|---|---|---|---|
| M | 5 | 0 | 3 (M1, M3, M4) | 2 (M2, M5) | 0 |
| O | 3 | 0 | 1 (O1) | 1 (O3) | 1 (O2, not needed) |
| H | 4 | 1 (H1, from held binary plus docs) | 3 (H2, H3, H4) | 0 | 0 |
| S | 24 | 7 (S1, S3, S4, S9, S11, S19, S24) | 16 (S2, S5, S6, S7, S8, S10, S12, S13, S14, S15, S16, S17, S18, S20, S21, S22) | 0 | 1 (S23, done: printed 2026-12-30) |
| E | 3 | 0 | 3 (E1, E2, E3) | 0 | 0 |
| A | 7 | 2 (A1, A2) | 3 (A3, A4, A6) | 1 (A5) | 1 (A7, unknown) |
| all | 46 | 10 | 29 | 4 | 3 |

Notes on the table:
- S20 counts as partial (Edips and the graphics editor). S18, S20, S22, E3, A3, A4 and A6 moved from "not" to partial on 2026-12-12, after `reconstruction_survey.md` found held text for each. S15 and S17 moved on 2026-12-27, when both were built.
- A2's demo programs are "not". Its printed examples are recreatable.
