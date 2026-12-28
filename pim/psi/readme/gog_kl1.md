# GOG, the parallel version (gog_kl1): a game on PIMOS and SIMPOS (2026-12-27)

GOG, the Go playing game system (parallel version; IFS No.53,
`exper-apps/pimos/gog-kl1.tar.Z`, ICOT 1992-93). Its thinking module is
48 KL1 modules on PIMOS; its I/O modules (the board, the windows, the
menus) are 228 ESP classes on the PSI. The FEP's string I/O links them, as
in MENDELS (`mendels_link.md`).

- Code: `psi/gog_kl1.py` (compile, install, live, replay).
- Test: `psi/test_gog_kl1.py`; the tapes `psi/gog_kl1_tapes/`.
- Injections: `tools/injections/gog_kl1.json`.
- The SIMPOS-only GOG is `gog_esp.md`. The I/O half is the same program;
  this archive's copy is a year older. The stand-ins made for No.52 serve
  both.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE: OPERATION.e's session runs to its documented end, every
step, with GOG thinking on 4 PIMOS PEs.** One sentence of it is matched
(RUNS-MATCHES): 6.3, "GOG displays which player has won".

| OPERATION.e | what runs |
|---|---|
| 1, 2 | PIMOS's login; at the Listener `take("setup.com").` loads `gog_y.exe` (48 modules) and runs `gog::gog`; the GOG menu comes up on the PSI |
| 3 | [DEMO]: the board, the setup and menu windows |
| 4 | [setup]: white "GOG", [do_it] |
| 5 | [start]: "1st move black", the clocks |
| 6.1 | each click places a stone; PIMOS analyses the board and answers with GOG's move, which is drawn, with its value and reason in the information window |
| 6.2 | [etc], [undo]: GOG's stone and the man's come off; PIMOS's board is made again without them |
| 6.3 | both players pass: territory, komi, "white 5.5 ahead" (`--route score`) |
| 6.4 | [end], "Really?", [yes]: the setup menu again |
| 7 | [exit]: back to the GOG menu |
| 8 | the menu's bottom left item: GOG closes its device, and PIMOS prints `End of take` and the Listener's prompt |

**The printed specification** (2026-12-28): TR-837 (1993) PDF p.103 (folio 98)
says the parallel version is built on the sequential one of fiscal 1990,
which TR-719/720 specify. This archive's ESP half holds TR-720's own
potential patterns and parameters (`psi/test_gog_search.py`
`test_specification_release`; `gog_esp.md` "The printed problems").
TR-837 Fig. 4.4-2 (PDF p.109, folio 104) and TR-718 Fig. 2 give PE 1 the managers
and the other PEs the workers, so "at least 2 PEs" below is the design.

GOG's moves in the pinned game: (16,17), (4,4), and after the undo (4,17),
(4,4), all from its joseki book with value 230.

**GOG against GOG** (`--route self`) plays on past the joseki into the
middle game (captures, `futokoro`, `nige`, `kiri` moves): 56, 78 and 56
moves in three runs (1.6 to 2.1 G instructions, 56 to 71 s of PIMOS). The
second run's play differs from the 37th move on: GOG hands work to
whichever PE is idle. All three end at the same defect of the held code
(next paragraph).

**FINDING: GOG's KL1 half can choose an occupied point.** After white's
(3,18) PIMOS raises `Unification failure> white With> empty` (the fourth
argument of `ten:put_stone/4`'s `set_color(Po,empty,C)`, goten.kl1:800),
and the PSI waits for ever for the answer. Asked by GOG's own `get_ten`
and `get_cv` just before (OBSERVED 2026-12-27): PIMOS's board is the
PSI's, stone for stone, and of all the occupied points only (3,18) still
holds a candidate value, `joseki` 180. nextmv.kl1's
`reset_joseki_area2/8` gives every point of an active joseki's area its
joseki and henten values as the candidate value, with no look at the
colour, and `get_max_value` then takes it. The ESP original looks
(NEXT_MOVE.ESP `max_value3`, `:get_color(Po2,empty)`). So it is the held
program's, not the model's; the held source is left as it is.

## Before, and what was wrong

The row stood at NEEDS-SIMPOS: the KL1 half spent the sweep's 60 M
instructions in `make.com`'s compile, and the ESP half had never run.
`apps_plan.md` §3's "1,105 predicates refused" is of 2026-11-26: espc's
work since then left 7, all in the sound editor (`bytes#`, no value table
held; none since 2026-12-27). No espc change was needed.

| stop | cause | done |
|---|---|---|
| `make.com`: `heap full` in `unload:package`, whatever the limit | a chain of reductions with no goal switch was never collected (`unload_file/10` copies its buffer for each word of `jskdat`'s table) | `ref/native/src/sched.rs`: a pending collection ends the chain, VPIM's slit check (HELD-SOURCE `f_event_handler_main.psl.c` 273) |
| `port:receive/2` not there | GOG's two ends of the link | `port.esp` (PRINTED-INTERFACE TR-056 p.12) |
| `suuji.font` would not load | this release keeps the two fonts in 32-bit words, without the f822 magic | `gog_kl1.f822` (DERIVED: byte for byte gog-esp's file) |
| `joseki.dat` unreadable | 16-bit JIS words here, ASCII in gog-esp | `gog_kl1.joseki_text` |
| `set_icon/2` on the GOG menu | the 1992 source sets it on a `standard_multi_column_menu` with no nature option | `with_icon` among its natures (HELD-SOURCE usage) |
| after [do_it] a second setup window; after [yes] a second game | how far a method's cut reaches, and choice points left in the stand-ins (next section) | `kl0.py` `METHOD_CUT`, cuts in the stand-ins |
| `putf`: `\6.6.4f`, `\.10>s`, `\3.3<d` | directives not taken | `apps_simpos.py` (INFERENCE from GOG's own uses) |
| the board stayed after [exit] | `resign/1` and `kill/2` of the window's own buffer | `editor_text_buffer.esp` (INFERENCE) |

GOG needs at least 2 PEs. On one, `gog:go/1` starts no idle worker
(`server_y.kl1` `idle_manager(~(Np-1),..)`) and the first analysis never
answers (OBSERVED: a held limit, not a stop of ours).

## How far a method's cut reaches

**The question.** A class may define a method that its nature also
defines. The two are alternatives. Does a cut in the child's clause also
drop the inherited one?

**The answer the sources give: yes.**

- PRINTED: the ESP manual (`program-e.tex` 6186-6227, Example 1) shows a
  class that inherits `:p(_,1)` and defines `:p(_,2)`, and one class
  holding both clauses, joined by "Same meaning". In one class a cut in
  the one drops the other.
- PRINTED: its Example 4 (6338-6356): `after :q(_,_) :- !` on an inherited
  `q` with three answers leaves one, "because it is cut by the rear daemon
  method". So a combined method's cut goes back to the send.
- HELD, consistent with it: a method's cuts take the barrier the send
  leaves in register A_arity (`pmi dc`, `dd`, `de`); a local's take its own
  (`d0`).
- HELD, GOG depends on it: DISPBIG2.ESP overrides `create_set_up/1`,
  `display_really/1` and others by `Obj!big_d_flag=yes,!, ...`, and
  DISPBIG.ESP:134-139 `get_items_list/3` by `:-!`. With the other reading
  the documented [setup] opens a second window and [end] [yes] starts a
  second game.

**What is done.** Since 2026-12-27 (gap G1) this is the default for every
program: `kl0.METHOD_CUT` holds 'primary' beside 'after', and the switch
this program had (`cut_to_send`) is gone. The held CSP's `start(0)`, which
had seemed to need the narrower reading, was a fault of that reading. The
evidence and the owner question: `gog_esp.md` "The cut of a primary" and 8b.

**The cut after `repeat`** (KNOV's open question, `knov.md` "FINDING"):
answered. All 282 `repeat` blocks in the eleven held packages are `$or$`
predicates, and every cut in them is `d3` (79), `d4` (121) or `d6` (1), to that
`$or$`'s own barrier (MEASURED 2026-12-27, `psi/librarian.py` over
`held.PTF`). None uses a relative cut. espc's `split_repeat` is right, and
KNOV's second Exit is what the PSI did.

The stand-ins' own leftover choice points were ours to remove: list
helpers whose empty-list clause had no cut, and overriding methods with
none (`choice_window:create/3`, `message:create/2`, `as_output:clear/1`).

## The link

- `commu.kl1:34-35` asks PIMOS for a string I/O device `cgs##cgs_fep`;
  the 601 reaches the PSI, whose held `pimos_string_io_invoker` makes the
  class. FEP.ESP starts the GOG menu in a process of its own and passes
  each message through a pair of ports.
- `io(2)` asks the PSI for a command (`create`, `create_ten`, `move`,
  `make_phase`, `next_move`, `initiate_ten`, `end`); `io(1)` gives an
  answer. Both ends code terms as 16-bit words with the held encoders.
- PIMOS runs on `ref/native` (one thread a PE), the PSI on kl0; one runs
  while the other waits (OURS). The files, windows and timer are
  `fep.py`'s; only the 601 device is the PSI's (OURS: MENDELS's file step
  is not needed here, and `gog_y.exe` would be in the tape).
- The clocks are gog_esp's virtual clock: one second for each click, none
  for PIMOS's packets (OURS). The times in the information window are
  PIMOS's own.

## Running it

    cargo build --release --manifest-path ref/native/Cargo.toml
    # slim.pkl: MULTICORE.md "Quick path"
    python3 psi/gog_kl1.py install                 # make.com, about 30 s
    python3 psi/gog_kl1.py live --route game       # about 45 s
    python3 psi/gog_kl1.py live --route self       # GOG against GOG
    python3 -I psi/gog_kl1.py replay psi/gog_kl1_tapes/game.json

## Screens

`docs/simpos/screens/`: `gog_kl1_1_link.png` (the GOG menu, started from
PIMOS), `gog_kl1_2_setup.png`, `gog_kl1_3_m2.png` (GOG has answered twice),
`gog_kl1_4_undo.png`, `gog_kl1_5_end.png`, `gog_kl1_6_score.png`.

## Injections

`cut_to_step_only` (METHOD_CUT emptied), OBSERVED 2026-12-27 (gap G1):
test_cut_to_send, test_information, test_replay, test_score, test_screens.
The others of the spec were not re-run then.

## Open

- **The occupied joseki point** (owner, 2026-12-26, "do recommended"):
  the held program is left as it is (a full self-played game is not in its
  documentation). Not taken: a labelled OURS adapter to nextmv.kl1, as
  MENDELS's relink adapter is, that skips occupied points.
- The sound editor compiles whole since 2026-12-27 (`double_bytes#{..}`,
  seqanal's and sme's); it is not driven. It is reached from the system
  menu's "Sound", not from the game.
- Not driven: the GOG menu's other tools (対局, 解析用対局, the pattern,
  joseki and tesuji editors), [save], [analyze], a remote game (`rs232c`,
  `as_server_program`: not stood in).
- The kanji_28 and font_13 substitutions are gog_esp's (owner decision 2).
