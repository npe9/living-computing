# ICOT Parallel Inference Machine (1992)

The Parallel Inference Machine was the hardware culmination of Japan's
Fifth Generation Computer Systems project at ICOT. It was not one
machine but five experimental implementations (`PIM/p`, `/m`, `/c`,
`/k`, and `/i`) of a distributed-memory parallel computer for KL1, the
project's concurrent logic-programming kernel language. The first model
for this directory is **PIM/m**: a microprogrammable CISC processing
element compatible with Multi-PSI, connected as a two-dimensional mesh
of as many as 256 processing elements. The other four variants remain
comparative sources until PIM/m is reproduced. Beside it, the PSI side
recreates SIMPOS, the PSI's operating system, which PIMOS's front end
and many ICOT applications ran on.

**PIMOS on a multi-core computer:** [`MULTICORE.md`](MULTICORE.md) is
a short page for KL1 researchers. It runs ICOT's unchanged PIMOS 3.6 on
N PE threads, with ICOT's parallel n-queens programs typed at its shell.

**A tutorial:** [`docs/tutorial.md`](docs/tutorial.md) is a day at ICOT in
eight short sessions, from logging in to SIMPOS to running MENDELS across
the PSI and PIMOS, then what people did with these machines and where the
idea was going.

## Quick start: running the emulators

How to boot the held PIMOS 3.6 and run the n-queens programs on it;
[`docs/quickstart.md`](docs/quickstart.md) has the full version, with
the observed output of every step. Every command below was run from a
fresh clone on 2026-12-16, except the SIMPOS window (`tools/simpos.sh`).

You need Python 3 (3.15 was used; PyPy 3 is optional) and Rust/cargo.
You also need about 9 GB of disk, and a 64 GB machine for step 1 (36 GB
resident, 47 GB footprint at its peak, from a fresh clone on 2026-12-22).
Run everything from `pim/`. The checkpoints go outside the tree, in
`~/pim-checkpoints/`, because git does not ignore them.

1. **Make the link checkpoint (once).** The reference model runs the
   held IPL over the held PIMOS objects (`docs/nonlocal/pimosobj.tar.Z`,
   in git). It took 13 min, and the result is 1.1 GB; keep it out of
   git.

       mkdir -p ~/pim-checkpoints
       python3 ref/pimm/longrun_ipl.py --reference --save ~/pim-checkpoints/LINK.pkl

2. **Run n-queens on N PE threads** with the native emulator
   (`ref/native`, Rust). The programs are KLIC 2.002's
   `disttest/nq13.kl1` and `disttest/nqueen.kl1`, held in
   `docs/nonlocal/klic-2.002.tgz`. Their small PIMOS port edits are
   listed in `ref/pimm/s0_nq.py`; `python3 -I ref/pimm/s0_nq.py --port
   nq13` prints the port. `demo.py` boots PIMOS to `Shell>>`, types
   `compile`, `listener` and `main:main.` as a user would, and checks
   the answers for 12, 13 and 14 against KLIC's `cmpdir` (see
   [`docs/multicore_demo.md`](docs/multicore_demo.md)).

       cargo build --release --manifest-path ref/native/Cargo.toml
       export M5_CACHE=~/pim-checkpoints/slim.pkl
       pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 2 --goals cn,nq8 --det
       pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16
       pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --shell --n 16

   The last command leaves you at PIMOS's `Shell>>` on 16 PE threads,
   to type the steps yourself; [`MULTICORE.md`](MULTICORE.md) walks
   through them (`--file my.kl1` adds a program of your own).

   The second command printed `92` (8 queens; the expected count is
   DERIVED, since KLIC prints none) and `demo: PASS` in 14 s. The third
   printed nq13 `73712`, nq12 `14200`, nq14 `365596`, MGTP/N `unsat`
   and `demo: PASS`, in 23 s on 16 threads.

3. **Your own KL1 program.** On N threads, `demo.py --shell --file
   my.kl1` serves your file in PIMOS's home directory ([`MULTICORE.md`](MULTICORE.md)). Or type it in SIMPOS:
   `tools/simpos.sh --pimos ~/pim-checkpoints/LINK.pkl` (needs SDL2). Log in to PIMOS from
   the system menu, type the program in Pmacs and save it, then
   `compile` in PIMOS CONSOLE, then `listener &`. The steps are in
   [`psi/README.md`](psi/README.md) "KL1 development". On one PE without
   a window, `--type` lines are typed at the shell, and the held primer
   `sample1.kl1` runs in 27 s:

       python3 ref/pimm/longrun_ipl.py --load ~/pim-checkpoints/LINK.pkl --go --fep --type compile \
         --type '!package work' --type sample1 --type '!exit' --type listener \
         --type 'default_package(work).' --type 'sample1:sieve([1,2,3],E,O).'

The microcode-level boot also reaches `Shell>>`: PIM/m's held microcode
boots the same PIMOS on `ref/pu` (stage F4) and on the Bluespec PU in
Bluesim (stage F5, `ref/pu/readme/f5_machine.md`). It stops at the
prompt (no program has been typed to it yet), and a Bluesim boot takes
about an hour, so the queens programs run on the emulators above.
PIMOS, its compiler and shell, and the queens programs are HELD
(ICOT's, unchanged). The emulators, the FEP stand-in that answers
PIMOS's console and files, the demo driver and the port edits are OURS
(`docs/quickstart.md` §6).

## Where things are (2026-12-09)

Start with the generated state, then the one page your task names:

- **What is missing, and what next**: [`docs/gaps.md`](docs/gaps.md), the
  single gap register (generated by `tools/gaps.py`): every gap of every
  track, typed BUILD / RECONSTRUCT / ACQUIRE, with its fill, the evidence
  that would close it, and the cross-track order.
- **The held microcode** (`ref/pu/`, the PU simulator; `ref/pimf/`, the
  firmware-level model): [`ref/pu/STATE.md`](ref/pu/STATE.md) (generated
  pins) and [`ref/pu/README.md`](ref/pu/README.md). The plan is
  [`docs/pu_fast_plan.md`](docs/pu_fast_plan.md) (F0-F6, the boot
  milestones B1-B3 and the boot-assumption register).
- **The Bluespec model** (`bsv/`): the PIM/m core (`Pimm*.bsv`, in
  lockstep with `ref/pimm/pimm.py`) and the PU on the held WCS
  (`PimKl1Pu.bsv`, U4a; the staged swap into the core, U4b,
  `ref/pu/readme/u4b.md`). FPGA fit is not a goal (owner, 2026-12-05:
  accuracy first); the board steps come last.
- **PIMOS and its applications** (`ref/pimm/`): the IFS sweep
  [`docs/ifs_apps.md`](docs/ifs_apps.md), every runnable item held
  [`docs/run_everything_plan.md`](docs/run_everything_plan.md), the
  speed work [`docs/speed_e1.md`](docs/speed_e1.md).
- **The PSI side, SIMPOS** (`psi/`, OURS reconstruction on held
  templates and stand-in classes): [`psi/README.md`](psi/README.md),
  MENDELS's pins in [`psi/MENDELS_STATE.md`](psi/MENDELS_STATE.md), the
  plan [`docs/simpos/README.md`](docs/simpos/README.md), the
  applications [`docs/apps_plan.md`](docs/apps_plan.md), what the
  manuals describe that is not held
  [`docs/recreation_plan.md`](docs/recreation_plan.md).
- **Tools** (`tools/`): `quick_checks.sh` (about a minute), the full
  suite `run_tests.sh` judged by `tools/suite_verdict.py`, the merge and
  state tools; rules for agents in
  [`tools/agent_rules.md`](tools/agent_rules.md).

The current state, in a few lines (details and numbers in the pages
above, which are checked against their pins):

- The held KL1 microprogram (`pimm.MEkbn` image 2) runs on `ref/pu/`
  and, word for word, on the Bluespec PU. The boot is reported as three
  milestones: B1, u3e's bench boot in `pimm.py`'s order; B2, the real
  `ipl:boot0` route counted against `ref/pimf/` with each OURS value in
  the register (F4); B3, the historically faithful boot, pending the
  original boot inputs (`ref/pu/readme/boot_assumptions.md`).
- PIMOS runs on `ref/pimm/pimm.py` to the shell and runs held
  applications (`docs/ifs_apps.md` §3, generated); E1 made the
  reference model several times faster under PyPy
  (`docs/speed_e1.md`).
- SIMPOS runs live in a window (`tools/simpos.sh`): the debugger's
  listener, Pmacs, the Librarian and the TM-134 tutorial; MENDELS and
  kl1graph (an ESP half on the PSI, a KL1 half on PIMOS); and four
  SIMPOS-only applications, CHAL, TXTSTRCT, KNOV and Utter
  (`psi/README.md` "Current state"). The kanji are a real 16-dot JIS
  font since 2026-12-09 (`psi/fonts/README.md`).

The model must match the original block diagram and descriptions; see
the historical-accuracy rule in [`plan.md`](plan.md). The primary-source
acquisition manifest is [`docs/README.md`](docs/README.md). What survives
of the other four PIMs and of Multi-PSI, with a verdict for each, is in
[`docs/other_pims.md`](docs/other_pims.md); multi-PE work is deferred
by the owner, except for the multi-core sidequest (PIMOS on N PE threads
of a multi-core host), whose scoping plan is
[`docs/multicore_plan.md`](docs/multicore_plan.md).

Sources: ICOT, *Proceedings of the International Conference on Fifth
Generation Computer Systems 1992*, especially Kazuo Taki, "Parallel
Inference Machine" and Nakashima et al., "Architecture and
Implementation of PIM/m"; ICOT Technical Report TR-324, *Parallel
Inference Machine Research*; the ICOT FGCS Museum's contemporary PIM
specification and archive. The proceedings and report are project or
project-author publications; each architectural claim must be checked
against the page image before it enters the model.
