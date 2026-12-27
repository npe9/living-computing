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
| `retrieve` | 3.3 | `case_mapping` of Aircon6 against the case base; solution candidates in ansCan.can |
| `translate` | 3.4.3.4, 3.4.3.7 | circuit.rule's 163 rules to KL1 modules, each compiled by PIMOS, relinked, unloaded as circuit.exe / .exeF |
| `combine` | 3.4.3 | COMBINE_PLACEHOLDER |
| `graphic` | 3.5 | the block diagram file of case REF10a made (`create`), drawn and scrolled (`monitor`), a block registered as faulty, the adviser's cause and result entered, the failure structure saved in smeant.dat |

car.doc prints no other result, so apart from the analyzer the sessions are
RUNS-NO-ORACLE.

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
- **Copies between windows.** The circuit window shows a block of a 2000 x
  2000 window that is never on the screen. The stand-ins copy its dots
  (`window_pane.esp` view_in/8); `show`'s reduced view is `expand/9`
  (`standard_io_window.esp`, the ratio's meaning INFERENCE).

