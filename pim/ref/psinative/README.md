# ref/psinative: a native engine for the KL0 machine (OURS)

SIMPOS on the PSI, as `psi/kl0.py` models it, with the instructions, the
screen, the loading of packages and the ESP compiler in Rust. The same
stand-ins, applications and tests run on it; `kl0.py`, `winfb.py`,
`windev.py`, `librarian.py` and `espc.py` stay the references, and this
computes what they compute. With
`ref/native` (PIMOS on the PIM/m) beside it, both machines of the ICOT
pair run on one computer, linked by the FEP.

Ported from `psi/kl0.py` blob `67478f3d665717dd115bd14f439fb155e9a2f043` and brought up, with the other
references, to `a5688b28822f4ee062a6da9c18e458e2126553e6` (its hook for this engine
included; "Brought up to integrate-3" below). A change to `kl0.py`'s instructions, `unify`, `bind`, `fail`,
`dispatch`, `run_combined` or `syn` needs the same change here;
`lockstep.py` finds where they part. A change to a SIMPOS model, a
stand-in or a refusal's text needs none: that code is run as it is.

## How to run it

You need Rust/cargo, CPython 3.12 or later and, for a window, SDL2
(`brew install sdl2 pkg-config`, `apt-get install libsdl2-dev pkg-config`).
From `pim/`:

```
ref/psinative/simpos.sh                      # SIMPOS live: the debugger's listener
ref/psinative/simpos.sh --start none         # the bare screen: right button twice for the menu
ref/psinative/simpos.sh --with-pimos --n 4   # PIMOS on 4 PEs behind it
```

`simpos.sh` builds what is missing. Its options and what to click and type
are `tools/simpos.sh`'s: [`psi/README.md`](../../psi/README.md) "Using
SIMPOS live".

Any other program that uses `kl0.py` runs on the engine with one variable:

```
cargo build --release --manifest-path ref/psinative/Cargo.toml
PSI_ENGINE=native python3 psi/chal.py run
PSI_ENGINE=native python3 psi/test_kl0.py
```

It does not run under PyPy (it is a CPython extension); `tools/simpos.sh`
still does, on `kl0.py`.

### PIMOS and SIMPOS together

`--with-pimos` needs PIMOS's boot image, `~/pim-checkpoints/slim.pkl`
(18 MB): [`MULTICORE.md`](../../MULTICORE.md) "Quick path" says where to
download it and its checksum. Without it, `LINK.pkl` is collected into one,
which needs far more memory.

1. PIMOS boots behind the empty SIMPOS screen; the window's title says when
   it is up (3 to 10 s).
2. Right button twice on the background: the system menu. `Login PIMOS`.
3. In the login window: `local`, RETURN, `pimos`, RETURN, RETURN.
   PIMOS CONSOLE opens with `Shell>>`.
4. The menu's `pmacs`, swept with two left clicks, for a KL1 source; `C-x
   C-w sample1.kl1` saves it where PIMOS finds it.
5. In PIMOS CONSOLE: `compile`, `!package work`, `sample1`, `!exit`, then
   `listener &`; sweep the Listener's window the same way.
6. In the Listener: `default_package(work).`, then a goal.

A 4-PE System holds 4 heaps of 24M cells; `--heap CELLS` makes them
smaller. PIMOS runs on threads of its own, so SIMPOS's windows go on while
a KL1 goal runs.

The same session runs headless, with its answers checked, and so does
typing in Pmacs while PIMOS computes:

```
python3 ref/psinative/both.py drive --n 4 [--live] [--png DIR]
python3 ref/psinative/both.py busy --n 2
```

The screen at its end:
[`docs/simpos/screens/psinative_both_1_listener.png`](../../docs/simpos/screens/psinative_both_1_listener.png).

PIMOS's attention key (Control-C at `demo.py --shell`) is not wired to
SIMPOS's keyboard, so the only tried way out of a goal that never ends is
to close the session.

## The boundary

Some 75 Python files hold `kl0.py`'s terms and registers in their hands:
the SIMPOS models (files, windows, fonts, the library), the screen
(`psi/windev.py`), the FEP side (`psi/fep_bridge.py`, `psi/mendels.py`),
the applications' sessions and the tests. So the cut is made inside
`kl0.Machine`, at the instruction, and not at a process or a pipe.

| Rust (`src/`) | Python (`psi/`, as it was) |
|---|---|
| the instruction loop, every KL0 instruction, unification, binding, the trail | a refusal, a trap, an operand pattern the engine does not cover: `kl0.py`'s own `op_` handler runs it |
| registers, environments, continuations, choice points, cut barriers | the SIMPOS models, called with the machine as they always were |
| variables and the terms the instructions make | the terms' classes (`Cons`, `Vec`, `Str`, `Instance`, ...) |
| the built-ins, ESP sends, combined methods, slots, `new/2` from constant slots | which process runs next (`kl0.py`'s dispatcher), the idle hook |
| saving and restoring a process's registers | |
| **the screen**: the frame, the save memory, the surfaces and every command of `psi/winfb.py`; 15 of the 20 `bitmap_display` selectors of `psi/windev.py`, from the registers to the dots; the PBM, and a PNG's lines | `read/7`, `save_words/2` and the three selectors that name or load a font; a code no font holds; the live view's messages to the viewer (`tools/simpos_live.py`); zlib |
| **fonts**: an f822 file decoded, glyphs drawn from its strip | the scaled partner font (`windev.scaled_font`), made once when first needed |
| **loading**: `.Z` archives, `.ptf` packages, templates, constant pools, method and slot tables (`asm/ptfdump.py`, `psi/librarian.py`) | tar (`tarfile`); the inheritance order (`linearise`); a class whose record is irregular (1 of 1,455) |
| **the ESP compiler**: ISO-2022-JP text, the lexer, the reader, class definitions, macro banks with their bodies, every cell, pool and table of `psi/espc.py` | the refusal of a whole source text, include files, `espc.py`'s reports |
| | the SIMPOS models of files, disks and the library; the FEP and the SCSI link |

The windows themselves (panes, scrolling, cursors, menus, the manipulator)
are ESP stand-ins (`psi/standin/`): KL0 instructions, which the engine runs,
down to `bitmap_display`.

**Where this departs from `ref/native`.** `ref/native` is a separate
program with a heap of its own words. This is a CPython extension module,
and its heap is Python's: a list cell is the `kl0.Cons` object it always
was, read and written in place through its slots. That is what lets every
model, application and test work unchanged, with nothing copied between
the two sides. The price is speed: an object costs more to make than a
word. It also takes one crate from crates.io (`pyo3-ffi`, the
declarations of Python's C interface): 0.30 since 2026-12-27, for CPython
3.15 (0.27 refused anything past 3.14).

An instruction arm changes nothing until it knows it can finish, so what it
cannot do goes to `kl0.py`'s handler with the machine as it was, and
refuses with `kl0.py`'s words. `prof.py` counts these: in CHAL's session,
1,532 of 6,456,673 instructions.

The screen, the loader and the compiler keep the same rule: what one of them
does not cover it leaves, nothing changed, to the reference's own code, on
the same dots and the same objects. So `Frame.rows`, `.save` and `.status`,
a `Template` and its `Pred`s, a class definition's lists are what they were
to every program that reads them.

### When a reference changes

`loading.py` `PORTED` holds the SHA-256 of `winfb.py`, `windev.py`,
`librarian.py`, `held.py`, `ptfdump.py`, `espc.py`, `esplex.py` and
`espscan.py` as they were ported, their comments and blank lines left out.
One that has changed since runs itself again, slower and right, until the
change is made in `src/` too. `test_psinative.py` Ported (in
`tools/quick_checks.sh`) fails and names it. Then: make the change in the
file below, run `espc_check.py` (loading and compiling) or
`test_psinative.py Screen` (drawing) and `lockstep_all.py`, and put what
`python3 ref/psinative/loading.py pins` prints into `PORTED`.

### A class catalogued again (2026-12-27)

A class that had run, been edited and been catalogued again went on running
its old code: the method caches were dropped only when the old code was
freed, and the engine keeps code that has run. The library's templates are
watched now (`src/state.rs` es_lib). Found by session 2 of
[`docs/tutorial.md`](../../docs/tutorial.md), which answered 12 here and 14
on `kl0.py`; `test_psinative.py` Recatalogued.

### Brought up to integrate-2 (2026-12-27)

What the references had gained on `cloud/integrate-1` and in F6 eighteenth,
in `src/` since:

- the reach of a cut in a combined method: `kl0.METHOD_CUT`, a primary's and
  a demon's go back to the send (gap G1);
- Kappa-II's parts of a heap vector (`kl0.HeapPart`) and its strings read
  again with another element size: the arms leave these to `kl0.py`, and
  its new built-ins too;
- the sends `kl0.ESP_ROUTED` names, decided by their guard each time;
- `espc.py`'s and `esplex.py`'s new forms, all but two of a macro rule
  (`P => E when G :- Body`, an argument with a variable in it; examds),
  which are left to `espc.py` with the unit they are in;
- a frame with more than the board's 16 save slots.
- Kappa-II's `on_backtrack/2` (blt 89): its entry in the trail, whose goal is
  woken after the failure that undoes it (gap-kappa2).
- `dispatch` replaced on one machine, not on the class: SIMPOS's TCP/IP
  (`psi/tcpip.py`) when a run starts, and the debugger's tracer
  (`psi/simpos_shell.py`) within one, which says so with `hooks_changed`.
  Before, the tracer showed no send below a typed goal here.
- `espc.py`'s vectors in a macro rule's body (KWIC's search; a new vector's
  variables are left to `espc.py`), `or_string_elements/5` and
  `complement_string_elements/3`; an 8-bit constant's type or elements.

Again 2026-12-27 (cloud/held-oracles): `esplex.jis_decode`'s user's own codes
(EUODHILOS), in `src/compile.rs`; `espc.py`'s macro rule vectors as merged from
apps-leftovers need no change here. `espc_check.py`: all 50 the same;
`lockstep_all.py`: 370,849,628 instructions, no difference.
On cloud/integrate-4 (2026-12-28), `espc.py` as merged: all 50 the same;
`lockstep_all.py` 371,456,321 instructions, no difference.
On the deep sweep follow-up (2026-12-29): `espc.py`'s `on_backtrack/2`
(blt 89, a local predicate for the goal as `bind_hook`'s) and
`reset_on_backtrack/1` (blt 8e), ported to `src/espc.rs`;
`test_psinative.py` Loading.test_standins the same (interpreter.esp uses
both). `espc_check.py`: all 50 the same; `lockstep_all.py`: 371,674,876
instructions, no difference.

The kernel's `new` is `kl0.py`'s default since F6 seventeenth, and its two
steps that are not KL0 instructions of a kind held here (the values, blt
1e) are `kl0.py`'s: two of its steps for every object made.

### Brought up to integrate-3 (2026-12-27)

The stricter held words (decisions F6-45 to F6-47, `ref/psi3/README.md`): a
frozen list is no list to `list/1` and `jmpULST`, and is refused by a list
pattern, a switch, unify and `==`; an unbound variable is not stored in a slot
or a heap vector; `melt/2` runs here for a frozen term only, and `freeze/2` of a
variable (`kl0.FrozenVar`) is left to `kl0.py`. Their four switches must be at
their defaults.

### Kept on purpose, because it shows

- Variables are numbered as `kl0.py` numbers them (`_G123` is printed in
  refusals), so an environment's variables are numbered when it is made
  though they are only built when used.
- A cell is decoded at its first execution, not when its class is loaded:
  an atom's number, which `get_atom_token/3` answers and CAL orders terms
  by, is the order atoms are first made in.
- What a program puts in the place of `Machine.fail`, `Machine.dispatch` or
  `kl0.new_instance` is called (`test_psinative.py` Seams).

### Known differences

- `kl0.py` unifies terms by Python recursion, a list's length included, and
  stops with RecursionError at Python's limit (1,000, or the 50,000 espc
  sets). The engine takes a list of any length and stops with the same
  error at 20,000 nested cars.
- The switches `kl0.py` keeps for its injections (`WRITE`, `SWV_N_KEY`, ...)
  must be at their defaults; otherwise the engine refuses to load.
- A checkpoint cannot be made of a machine on the engine (`kl0.Var` does
  not pickle), nor a pickle of a `winfb.Frame`.
- `Frame.dst` and `.src` take an area of the save memory or None; anything
  else is refused where `winfb.py` would fail at the next command.

## Files

| File | |
|---|---|
| `src/obj.rs` | terms, variables, environments, the barrier chain |
| `src/state.rs` | a process's registers, and `m.x`, `m.pc`, ... as Python sees them |
| `src/code.rs` | cells decoded, combined methods, the send caches |
| `src/exec.rs` | the instruction loop, unification, calls, choice points |
| `src/builtins.rs` | the `blt` cells |
| `src/num.rs` | 32-bit integers and floats (`cargo test`) |
| `src/raster.rs` | the screen's dots, no Python in it (`cargo test`) |
| `src/draw.rs` | `winfb.Frame`'s state, fonts, `windev.py`'s selectors |
| `src/ptf.rs`, `src/load.rs` | archives and packages read; templates, pools, method tables made |
| `src/esp.rs` | the ESP lexer and reader, class definitions |
| `src/espc.rs`, `src/macros.rs` | the compiler; a macro rule's own body |
| `src/compile.rs` | definitions and templates to and from Python |
| `psinative.py` | puts the engine under `kl0.Machine` |
| `draw.py`, `loading.py` | put the screen, the loader and the compiler in the references' places |
| `simpos.sh` | SIMPOS live, alone or with PIMOS |
| `both.py`, `pimos.py` | PIMOS on `ref/native` for the PSI side; the primer's session |
| `mendels_both.py` | MENDELS's linked route on both emulators |
| `lockstep.py`, `lockstep_all.py` | the engine against `kl0.py` |
| `run_tests.py` | the PSI tests on either backend, in parallel |
| `test_psinative.py` | this directory's own checks (a minute) |
| `espc_check.py` | the reader and the compiler against `espc.py`, on every held program |
| `screens.py` | every session's screens on both, and the committed ones |
| `bench.py`, `prof.py` | speed; what is left to Python |

Changed outside this directory (all of it before the screen and the loading
came here, which needed no hook): `psi/kl0.py` calls `psinative.install` when
`PSI_ENGINE=native` (six lines, nothing otherwise), and `psi/simpos_shell.py`
`resume` uses the engine's loop when there is one.

## Lockstep

```
python3 ref/psinative/lockstep.py [--every N] PROGRAM [ARG ...]
python3 ref/psinative/lockstep_all.py [-j N] [NAME ...]
```

`lockstep.py` runs any Python program that uses `kl0.py` twice at once, on
both, and compares before every instruction of every machine it makes: the
cell, the steps counted, the heights of the choice-point stack and the
trail, the cut barrier, and the number of variables made so far. At every
N-th instruction it compares the whole register state, each term written
out to depth 6. It prints the first difference with both sides' registers.
Then it compares what the two runs printed.

The screen and the loading are in it too. After every command drawn on any
frame: the command, its operands, its status, the CRC of the rows it may
touch and four on each side, and that of the area drawn on or saved; every
50th command, of all the frame; every 200th, of the whole save memory. At every class loaded: its whole template, every cell.
When the program ends: every class of every library built, its order, its
combined methods, its slots and their hash tables. It stops at the first
difference, as for an instruction.

Measured 2026-12-27: **472,837,580 instructions, 1,309,438 commands drawn,
27,070 classes loaded and as many tabled, no difference.**

| Program | Instructions | Commands drawn | Whole registers at |
|---|---|---|---|
| SIMPOS's boot to the command level and a dialogue there (`debugger_dialogue`) | 180,538 | 2,080 | every one |
| the other 12 `psi/live_sessions` (menus, manipulator, Pmacs, MENDELS) | 12,257,771 | 73,426 | 1 in 1,009 |
| CHAL (`psi/chal.py run`) | 6,455,483 | 4,536 | 1 in 101 |
| CAL in ESP (`psi/cal_esp.py run`) | 11,623,305 | 75,084 | 1 in 1,009 |
| KNOV (`psi/knov.py run`) | 60,801,343 | 938,274 | 1 in 1,009 |
| CIL, its start; its installation and session (`cil:session`, 22 minutes) | 334,844,360 | 8,146 | 1 in 1,009 |
| GOG, ICOTEXT, Utter, Papyrus, KWIC | 28,124,838 | 145,000 | 1 in 1,009 |
| the TM-134 tutorial | 10,765,349 | 47,836 | 1 in 1,009 |
| MENDELS's tape `doc`, the KL1 primer's tape | 7,548,207 | 15,056 | 1 in 1,009 |
| `psi/test_kl0.py` | 236,386 | 0 | 1 in 1,009 |

(GOG's 12 minutes are its registers written out, not its screen.)

A combined method's own steps have no cell and are not compared one by
one: what they did is compared at the next instruction.

It finds planted faults (`--inject`: a variable, a register, a choice point,
a dot, a word of the save memory, a cell of a class, two methods exchanged;
`test_psinative.py`).

## The screen, the loader and the compiler by themselves

```
python3 ref/psinative/test_psinative.py Screen Loading Ported
python3 ref/psinative/espc_check.py [-j N] [standins | held:PROGRAM | ARCHIVE ...]
python3 ref/psinative/screens.py [-j N] [NAME ...]
```

- **Screen**: `winfb.py`'s own bench streams and twelve more random ones, on
  both sizes of save memory, all the dots compared after every command.
- **Loading**: the six packages every session loads, with their constants,
  records and method tables; the archives against `gzip -dc`; the fonts; the
  stand-ins and `tests/rare.esp` (what no stand-in holds) compiled.
- **`espc_check.py`**: every held ESP program read and compiled by both.
  Measured 2026-12-27: **50 programs, 2,955,229 cells, no
  difference** (6 minutes with 4 jobs): the stand-ins, the three
  known-plaintext programs, the 46 IFS archives with ESP in them, each file
  by itself and each program as one unit. Four of those units (not the
  sessions' own selections of them) are left whole to `espc.py`, which stops
  on them with a KeyError.
- **`screens.py`**: every session's own `--png`, on both, byte for byte, and
  the committed screens among them. Measured 2026-12-27: **589 PNGs in 50 sessions the same on
  both**; 343 of the 479 committed screens are among them, dot for dot. The
  other 136 these sessions do not draw, on `kl0.py` either: MENDELS's (drawn
  inside `psi/test_mendels.py` and `test_mendels_drive.py`, which compare
  them, on the engine too), photographs of the live view, and screens of an
  older state of an application. `both.py drive`'s 26 frames are the same
  with SIMPOS on `kl0.py`.

Sixteen faults planted in `src/`, one at a time, each found (2026-12-27,
OBSERVED): in the screen, a line's style from the wrong end, a copy not read
whole first, a save's pad dots cleared, an area's pad dots written, a pitch of
256 taken, a PNG not inverted (`Screen`); in the loading, a hash table a cell
short, a pool's code reference read as two, `after` demons in source order, a
slot's last declaration winning (`Loading.test_packages`); in the compiler,
the double back-quote split, a bracketed comma's mark lost, the receiver not
put last, `a5` for a receiver, the shallow arguments not kept clear, a
disjunction numbered under the wrong parent (`Loading.test_standins`).

## MENDELS on both emulators

```
pypy3 -I ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl SNAP     # once
python3 ref/psinative/mendels_both.py SNAP [doc tsl tsl_save port execute]
```

PIMOS runs from the prompt snapshot in `ref/native`'s binary, SIMPOS on the
engine, `psi/fep_bridge.py`'s FEP between them; each exchange is recorded
and compared with the pinned tape in `psi/mendels_tapes`.

Measured 2026-12-27, all five tapes:

| Tape | Exchanges | Against the tape | Seconds (PIMOS's share) |
|---|---|---|---|
| `doc` | 251 | the whole recording, byte for byte | 5.4 (2.3) |
| `tsl` | 253 | every exchange | 5.6 (2.4) |
| `tsl_save` | 258 | every exchange | 6.0 (2.5) |
| `port` | 308 | every exchange | 9.6 (2.9) |
| `execute` | 324 | every exchange | 12.2 (3.1) |

In the last four the recording's final `screen` and `where` differ from the
tape's. The engine is not the cause: with `--kl0`, `psi/kl0.py` as the PSI
gives the same recording as the engine, byte for byte. Those four tapes
were recorded before the dispatcher moved into the stand-in (decision
F6-28, 2026-12-26), and only `doc` was recorded again.

## The PSI tests on the engine

```
python3 ref/psinative/run_tests.py native        # or kl0, or both; test names to choose
```

Measured 2026-12-27: **1,013 tests in 47 files run on the engine, none
failed, 5 skipped.** On `kl0.py` the counts are the same. Four of the
skipped need a PIMOS checkpoint named in the environment; the fifth is
skipped for its length (`TXTSTRCT_FULL=1`; it passes on the engine, in
44 s).

## Speed

```
python3 ref/psinative/bench.py [--pypy pypy3]
```

Measured 2026-12-27 on a 4-core cloud machine with nothing else running, the
least of three runs. "Loop" is the time in the run loop, the SIMPOS models
and the screen included; "process" is the whole program, with the sources
compiled. "Before" is the engine with the screen, the loading and the
compiler still in Python, on the same machine.

| | Instructions | Loop: kl0.py | PyPy | before | engine | against kl0.py | PyPy | Process: kl0.py | PyPy | before | engine | against kl0.py | PyPy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| naive reverse, 120 elements | 1.5 M | 1.29 s | 0.55 s | 0.06 s | 0.07 s | **19x** | 8x | 1.69 s | 0.76 s | 0.22 s | 0.26 s | **6.5x** | 2.9x |
| CHAL's session | 6.5 M | 8.89 s | 5.96 s | 0.85 s | 0.61 s | **15x** | 10x | 11.13 s | 11.24 s | 2.81 s | 1.40 s | **7.9x** | 8.0x |
| a Pmacs edit | 1.0 M | 2.27 s | 2.81 s | 0.44 s | 0.12 s | **19x** | 23x | 4.12 s | 7.79 s | 2.23 s | 0.78 s | **5.3x** | 10x |
| the tutorial, typed | 10.8 M | 14.07 s | 10.51 s | 1.39 s | 0.59 s | **24x** | 18x | 15.80 s | 15.23 s | 3.13 s | 1.10 s | **14x** | 14x |
| CAL in ESP's session | 11.6 M | 21.59 s | 11.03 s | 2.36 s | 0.86 s | **25x** | 13x | 25.29 s | 18.04 s | 5.12 s | 1.66 s | **15x** | 11x |

- Pure KL0 runs at 22 M instructions a second, where `kl0.py` does 1.1 M;
  a session now gains as much.
- SIMPOS's start to the debugger's listener, as a whole process: 2.59 s on
  `kl0.py`, 1.91 s before (0.63 s with its packages and stand-ins kept on
  disk), **0.55 s** now, with nothing kept.
- A key in the linked session (`both.py drive --live`, 2 PEs), from the press
  to the next quiet moment: median 10.4 ms on `kl0.py`, 0.7 ms before,
  **0.5 ms** now.
- While a KL1 goal of 60 M reductions runs on PIMOS's 2 PEs, a key in Pmacs
  takes 5.5 ms (`both.py busy`; 6.1 ms before).
