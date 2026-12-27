# examds ("DILEX2"): the adaptive diagnostic system, both machines

examds (IFS No.67, `exper-apps/pimos/examds.tar.Z`, ICOT 1992,
適応型電子装置診断システム) finds the broken part of an electronic
device from a model of it, and learns from past failures which parts to
suspect first. A KL1 half (38 modules: the simulator, the suspect
calculation, the test patterns; 23 more for the learning) runs on PIMOS;
an ESP half (272 classes, the largest of the PIMOS applications) draws
the device and asks the operator on SIMPOS. They are linked by the FEP's
string I/O, as MENDELS is (`mendels_link.md`): PIMOS's 601 creates
`dilex2##supervisor`, and each 620 `io(Code, String)` is a question.

Code: `psi/examds.py` (install, sessions, replay, learning),
`psi/examds_native.py` (PIMOS on the native emulator with the FEP here),
`psi/examds_simpos.py` (SIMPOS methods as kl0 models, for this program's
machine only), `psi/examds_standin/` (SIMPOS classes only it needs); tests
`psi/test_examds.py`; tapes `psi/examds_tapes/`; screens
`docs/simpos/screens/examds_*.png`. Labels as in `tools/agent_rules.md`.

    export_image.py's directory SNAP of PROMPT.pkl first (ref/native/README.md)
    pypy3 psi/examds.py live SNAP --session packet|simulator [--record TAPE] [--shots PREFIX]
    pypy3 psi/examds.py replay TAPE --session packet|simulator [--shots PREFIX]
    python3 psi/examds.py learn SNAP [--record PIN]      the learning module, 16 s
    python3 psi/examds.py install SNAP | compile

## State

| Part | Before (2026-12-26) | Now | Oracle |
|---|---|---|---|
| KL1 half | 60M budget spent compiling the learning module; the diagnosis modules not tried | all 38 modules of `comp0.com` compile and relink; all 23 of `cmpMDL5gc.inf` | |
| ESP half | 269 classes, 7 items dropped, 21 predicates refused | 272 classes, 0 dropped, 0 refused | |
| Diagnosis module (`kl1_main:start(S).`) | not run | **RUNS-MATCHES**, to 終了 of the main menu | the seven outputs of the diagnosis are the authors' own recorded sequence |
| Learning module (`model_main`, `mdl`) | not run | **RUNS-MATCHES**, with one difference in the last digit (below) | the archive's `mdl_tree3`, `mdl_tree4`; the answer printed in `m_dmain5_g.kl1` |
| シミュレーター | not run | RUNS-NO-ORACLE, to its end | the answer follows from `sj_xpksw.kl1` |

## The diagnosis (`examds_tapes/packet.json`)

INSTALL.j's steps: the ESP catalogued, `take comp`, `take relink`, then
`:set_up_editor(#editor_main), :reset(#sub)` on the PSI and
`kl1_main:start(S).` in the KL1 listener. (`:run(#main)`, which INSTALL
says to abort at once, is not run: OURS.) The clicks are OURS; no
document scripts them.

1. 診断, 対象選択, `packet.cmp`: the packet switch drawn (a fault-tolerant
   telephone exchange: every part twice, one active, one standing by).
2. 入力値選択, `packet.p_11`: the input `[dsp,cps,pn(30)]` at port 0, the
   parts' states, and the learned knowledge.
3. 故障部品選択, the part `llc(2,0)`, the fault `llc_x1`.
4. 通常診断. PIMOS simulates the broken switch, which does not answer
   (`timed_out`), computes the suspects, and proposes test patterns; the
   operator confirms each in the sheet TPG結果 (`do_it`). After seven
   outputs the suspect list has one part, painted solid on the drawing:
   診断の結果、「llc(2,0)」が故障しているものと思われます。

**The oracle.** `editor_kl1/super.esp` holds three lists of switch outputs
from the authors' runs, used when the program replays a demonstration
(`get_output1`, `get_output3`, `get_output4`, by the mode names `db`,
`hyoka`, `keiken`). The seven outputs here, each test chosen by the program
from the answers before, are `get_output3`, all seven, in order. The file
does not say which part was broken in that run; ours was `llc(2,0)`, and
the program names it.

5. 実行モード設定: 経験知識 使う, 学習プログラム結果 利用する. A window shows
   the learned probability of each part (58.33 / 4 = 14.58 for each `llc`
   of the first group). 通常診断 again: the same part, in six outputs. These
   are `get_output4`'s five and one more (port 1, `timed_out`), with the
   failure counts of `packet.exp` as with the learned result; so no match is
   claimed for this mode.
6. 終了, Yes, 終了, Yes: `kl1_main` sends its last `io(2,"start")` and closes
   the device. Without a diagnosis before it the listener then prints
   `S =[io(1,"start",normal("exit")),io(2,"start",abnormal)]`; after one it
   prints nothing, since goals of the program are left suspended (OBSERVED;
   the held supervisor has no `io` 2, hence `abnormal`).

Each diagnosis leaves goals of `hyoka_calc` waiting for ever. When PIMOS
collects garbage, late in the session, its listener reports them one by one
(`*** Deadlock detected during GC.`, then `!! Exception (N msec)?`). The
runner answers `c`, the listener's *continue* (the PIMOS manual,
e-listener.tex, whose own example of several errors is a batch collection's),
and only at that prompt: seven times in the tape (`continued`).

## The learning (`examds_tapes/learn.json`)

INSTALL step 9 and `mdl_demo/ReadMe.doc`; KL1 alone, 388,844,360
instructions with the compile.

- `mdl:run(3,[0],"obs_DB2.dat",..)` and `mdl:run(4,[0],"packet.dat",..)`
  write `mdl_DB>mdl_tree3` and `mdl_tree4`. Both are the archive's files of
  those names (July 1992), character for character.
- `model_main:run/7` on `obs_DB3.dat` gives the attributes, the 32
  observations and `init_tree([32,16,..` printed as a comment above the
  predicate. The two sums differ in the seventh digit: 1.320850E+2 and
  7.175532E+1 here, 1.320849E+2 and 7.175531E+1 printed. Not explained: a
  difference of the logarithm or of a rounding in single precision
  (INFERENCE).
- **A bug of the distribution.** `m_file.kl1` takes every line feed out of a
  term before reading it, so the copyright banner of `%` lines that the
  distribution put on each data file in October 1992 turns the whole file
  into one comment, and `mdl:run` fails on the archive as it is (OBSERVED).
  The runner serves the data to `mdl:run` without `%` comments (OURS);
  `model_main:run` reads the files as they are.
- ReadMe.doc's own command gives its work to PEs 1 to 9. With one PE none is
  left (`check_pe_list/3`) and it computes without end (8G instructions
  spent), so the goals here name PE 0. On
  four PE threads (`examds.py learn-pes LINK.pkl`) it is typed as printed and
  answers: `init_tree([800,100,..`, the 100 kinds and 800 observations of
  `obs_DB.dat`. ReadMe.doc prints no answer: no oracle.

## The simulator (`examds_tapes/simulator.json`)

シミュレーター, 対象選択, 入力 (ファイル, `packet.p_11`, 確定), 状態変更
(ファイル), 実行: PIMOS answers `[ccp(3,0),act]` at port 0, the controller of
telephone 30 giving its name and state, and the wires are drawn as the
message passes. Then 終了 and the main menu's 終了; the listener prints the
whole stream.

## Stops and gaps

- **full_adder** cannot be diagnosed: 入力値選択 opens
  `mdl_data>full_adder.mdl`, and the archive has `packet.mdl` only (HELD
  absence). It loads and is drawn.
- Not driven: エディター, 属性表示, 診断情報, 自動評価型診断 (disabled by the
  KL1 version itself), the learning's window front end (`m_top:run11`, which
  logs in to a second PSI by `init.mdl`).
- `learn_control.esp` is lost: named by the catalogue's classes, not in the
  archive. `examds_standin/learn_control.esp` has the selectors that others
  send; the learning it started is refused loudly.
- `kanji_28.font` is not held; `kanji_16.font` is drawn for it
  (OURS-SUBSTITUTE).

## Changes to the program (all in `psi/examds.py`)

- `MEND`: `packet_u.KL1` check_state3/7 builds a structure in its guard,
  which PIMOS 3.6's compiler refuses (the program is for 3.0); the
  unification is moved to the body.
- `RENAMED`, `MDL_RENAMED`: files the archive carries under cut-off names.
- `SLOT_NAMES`: two attribute names that are also private slots of our window
  stand-in are renamed through the package.

## What it needed

espc, the reader and kl0, each with a test in `test_examds.py` Constructs:
NUL padding after the last `end.`; `` `! ``; goals under a back-quote; `(-:)`
as an atom; the macro rule `P => E when G :- Body`; macro arguments with
variables, carried through (this also compiles 30 predicates of KWIC);
`class_id/2` of a class object; floats written `5.833333E+1`;
`floating_point_to_integer/2` of an integer (the held microcode names the
opcode `NtoINT`).

Stand-ins, in class Standins and Sheet: a list_index keeps lists (frozen);
hash_index `stick_tap/2`, `empty/1`; menu items by column, and
`change_item/3` by attribute; dotted lines, and slanted lines cut at the
pane; choice windows filled after they are made, and the no-execute form;
`alive/1`, `set_mouse_marker/2`, `put_line/2`.

Three switches, on for this program only (`SWITCHES`): a hidden window stays
activated; the region of a paint is found by the host (65M steps
otherwise); a redraw of 33 windows lifts each once. `test_switches` checks
that the last two change no dot. The display's save slots are 256 for it (16
on the board).

PIMOS: a merger's input unified with a variable goals wait on, which
`mdl:run` met. The fix is the one of branch `cloud/pimos-kl1-apps`
(9622cdfb, from held VPIM source), taken unchanged.
