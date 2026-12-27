# cbcdss ("CAR"): the case-based circuit designer on both machines

cbcdss (IFS No.69, `exper-apps/pimos/cbcdss.tar.Z`, ICOT 1992, "An
Experimental Circuit Design Support System") designs the block diagram of a
digital appliance from a base of earlier designs. Its KL1 half (60 `.kl1`:
retrieval, structure mapping, a production system compiled to a KL1 network)
runs on PIMOS; its ESP half (73 files, 114 classes: every window, menu,
editor and file) runs on the PSI, linked by string I/O to `car##car_top`
(car.kl1:20-65), as MENDELS and kl1graph are. Its manual is in the archive:
`car.doc`, 1,606 lines of Japanese (Shift-JIS), cited here by section.

Code: `psi/cbcdss.py` (install, live run, replay), `psi/cbcdss_simpos.py`
(string and character methods as kl0 models), `psi/cbcdss_standin/` (two
stand-ins whose names other applications define for themselves); tests
`psi/test_cbcdss.py`; recorded sessions `psi/cbcdss_tapes/`; screens
`docs/simpos/screens/cbcdss_*.png`.

    python3 -I psi/cbcdss.py compile [-v]
    python3 -I psi/cbcdss.py live PROMPT.pkl [--snap DIR] --session graphic \
        [--record TAPE] [--shots PREFIX]
    python3 -I psi/cbcdss.py replay psi/cbcdss_tapes/graphic.json.gz --shots P

Labels as in `tools/agent_rules.md`: HELD-SOURCE (the archive), PRINTED
(car.doc), INFERENCE, OURS.

## What runs (2026-12-27)

Before: `NEEDS-SIMPOS`, the budget spent in the compile (60,000,001
instructions); of the ESP half one class failed, 179 predicates were
refused, 12 SIMPOS classes were missing.

- **KL1**: 60/60 modules `Compile Succeeded` on PIMOS's own compiler,
  0 errors, 974,551,420 instructions (about 45 s on `ref/native`).
- **ESP**: 114 classes in the packages car 82, psc 4, retriever 7, sax 21
  (each file's `use_package`), 0 dropped, 0 failed, 0 refused.
- **Sessions**, each ending with EXIT and PIMOS back at `Shell>>`:

| session | car.doc | what is done |
|---|---|---|
| `initialize` | 3.1 | the case base REF10 read into the retriever |
| `analyze` | 3.2 | the problem analyzer: the held Aircon6.a_save loaded, `create` writes the problem file. **RUNS-MATCHES: it equals the authors' own Aircon6.anal, byte for byte** (48,912 codes) |
| `edit` | 3.2.3 | every analyzer command but `data_flow` on that problem: `save`, the specification table, the function hierarchy tree in its editor, `constraint`, `control` to its end. **RUNS-MATCHES: `save` writes the authors' Aircon6.a_save again** (104,994 codes) |
| `flow` | 3.2.3.3 | `data_flow`: the analysis made again, five rounds of shared components chosen, a target structure browsed and scrolled |
| `retrieve` | 3.3 | `case_mapping` of Aircon6 against the case base; solution candidates in ansCan.can |
| `translate` | 3.4.3.4, 3.4.3.7 | circuit.rule's 163 rules to KL1 modules, each compiled by PIMOS, relinked, unloaded as circuit.exe / .exeF |
| `combine` | 3.4.3 | that network loaded, candidate 1 selected, its own rules added (`demo_trans`), the starting fact made, `combination`: flows 1-4 verified, flow 6 fails, back to flow 4, and the program's own `解なし` (no solution). "As released", below |
| `named` | 3.4.3, 3.5.3 | the same with OUR facts file (`addstate`): 22 solutions; solution 1's block diagram made, shown, one block's source case beside it; "With the names joined", below. About 20 minutes |
| `refer` | 3.5.3.2, 3.5.3.4 | the last part of `named` alone, on the diagram files it made (`cbcdss_tapes/diagrams/`, OUR run's output) |
| `build` | 3.6.3.10 | `merge_case` of the held case base alone. **RUNS-MATCHES: every term read and written again, equal to the held REF10.case, code for code** (109,726) |
| `graphic` | 3.5 | the block diagram file of case REF10a made (`create`), drawn and scrolled (`monitor`), a block registered as faulty, the adviser's cause and result entered, the failure structure saved in smeant.dat |

car.doc prints no other result, so the other sessions are RUNS-NO-ORACLE.

## The coordinator: as released, no solution

Aircon6 has eight solution candidates. Each was selected and combined,
and each ends in the program's own `解なし`. In candidate 1, flows 1 to 4
pass. Flow 6 (the key signals, 20 of them) does not fit any stored circuit: `入力データの情報量不適合`, then `修正開始...失敗(修正知識なし)`, "no
modification knowledge".

The case base does hold the knowledge: 開始曲番設定回路's fix
入力インターフェース交換, "replace the input interface by a digital rotary
switch", on the condition `情報量(20)`, exactly flow 6's value. It is not
found because the release names cases in two ways (HELD-SOURCE):

- a goal names its case with the device, 録音用リモコン装置(開始曲番設定回路)
  (circuit.rule `組合せ入力情報量チェック失敗`);
- the fact made from the case base has the sub-circuit alone,
  開始曲番設定回路 (car.kl1:340 puts the case's list as it is;
  pre_trans.kl1 copy_adaptR/4 makes one fact a name);
- the rule `修正オペレータ生成` joins the two on `case`, so none is found.

Whether the authors ran a later version, or a case base with full names, is
not known. Nothing held is changed here.

### With the names joined (OURS input)

The coordinator's own `addstate` (car.doc 3.4.3.12) loads facts from a file.
`cbcdss.named_facts()` writes one: the starting fact and the case base's
three fixes, each under its full name. With it, candidate 1:

- flow 6 and flow 7: `情報量不適合`, `修正開始...成功`, `機能検証成功`; flow 8 is
  refused by that circuit (`修正不可能`) and takes another;
- flow 11 is repaired with the ROM fix;
- 22 solutions are listed, every flow with its circuit. The search ends at
  the 999-cycle limit `set_up` starts with. The table's `修正内容` column
  says `なし` for repaired flows too (OBSERVED, not traced);
- solution 1 chosen (`DO_IT`), its circuit data (112 blocks) goes to the PSI,
  which lays out and routes the block diagram: 5290 x 946 dots, the file
  first.out. This takes about 10 minutes here, nearly all in
  `car##matrix`, which squares a 112 x 112 matrix in ESP until it stops
  changing;
- `graphic`, `monitor`, `load`, `result` shows it. The right button on a
  block (3.5.3.4) names its source case; `yes` opens that case's own diagram
  beside it, and `show` gives the solution's reduced view. The program draws
  on a 2000 dot wide window and reduces that, so the reduced view has the
  diagram's left 2000 dots (HELD-SOURCE, circuit.esp show_circuit/2).

So the design cycle of car.doc, from the saved problem to a solution's block
diagram, runs to its end; what stops the released program is its naming.

## The held copy's damage

- `プラズマディスプレイ` is broken in specif.esp (two places) and
  material.the (one): a NUL and shifted bytes. The whole word is in
  st_s_menu.esp's copy of the same list; `cbcdss.archive()` repairs it in
  memory (OURS; the archive is not changed).
- failN.exe, the compiled rule network car.doc has the user `load`, has
  escape sequences inserted in it and is cut short inside its first module.
  It cannot load. Its list, failN.exeF, is whole: its first 163 rules are
  circuit.rule's 163, in order (`test_rules_are_the_object_s`). So the
  `translate` session makes the network from circuit.rule on PIMOS;
  its output is kept as `cbcdss_tapes/circuit.exe.gz` and `.exeF.gz` (OUR
  run's object, not ICOT's file) and the `combine` session loads that.
- kanji_28.font is not held: its name gives kanji_16.font (OURS-SUBSTITUTE,
  `fonts/README.md`).

## Choices to know about

- **More than 63 processes.** The translator opens its 163 module files at
  once, each a process of the PSI. TR-055 p5 prints a limit of 63. For
  cbcdss only, `simpos##context`'s `limit` is set to 255 (INFERENCE: the
  PSI-II or later machine the program was written for allowed more). Every
  other application keeps 63.
- **Priorities.** The translator depends on PIM/m's goal priorities; the
  emulator's one-PE `run` ignored them until `--priorities`
  (`ref/native/README.md`). Symptom: `translation` succeeded, but each rule
  variable got a name of its own (`unique(D)` ... `識別子,E` for one `A`),
  and the production system stopped silently after its third rule.
- **A predicate of 22 arguments.** The repair applies adact/22
  (adamain.kl1); the emulators' `apply` took 16 and takes 31 now.
- **A class made at run time.** The function editor writes ESP source for a
  class named by the root function (`class エアコンの... has`), catalogues it
  with `library_utility` and calls it (function.esp creClass/3). The buffer
  reader and the class maker take names in two-byte characters now.
- **Slots of SIMPOS's windows.** The program shows three things about the lost
  classes (HELD-SOURCE): a window has slots `width` and `height`; it has none
  called `font`, so basic_window's own is `window_font`; and a window with
  `with_superior_input_buffer` can be read itself, its buffer being the
  superior's.
- **Copies between windows.** The circuit window shows a block of a 2000 x
  2000 window that is never on the screen. The stand-ins copy its dots
  (`window_pane.esp` view_in/8); `show`'s reduced view is `expand/9`
  (`standard_io_window.esp`, the ratio's meaning INFERENCE).


## Open

- One session that ran candidates 5, 8, 3 and 2 one after the other went
  silent in the fourth `combination` (PIMOS idle, 4,279 goals waiting).
  Candidate 2 alone ends normally. Not diagnosed.
- control's special functions (3.2.3.4 (2)) are given up with `abort`, not
  filled in; new specifications and nouns (3.2.3.1 step 1 on) not entered.
- `store` (car.doc 3.7) cannot be picked: the release's own top menu makes it
  `no_select` (ioDevice.esp). Not driven:
  `browser` in retrieve, the coordinator's working-memory commands other
  than make, clearstate and addstate, `trace` past `how` (typed `how` waits
  for ever: inference.kl1 prints the unbound tail of its rule list,
  HELD-SOURCE).
- A frame drawn round a scrolled window (util_scr.esp gakubuchi/3) shows one
  of its four corner lines: the other three end one dot outside the window
  and the stand-in's copy keeps only lines wholly inside (OURS limit).
