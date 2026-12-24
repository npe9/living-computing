# Quick start: running the emulators

This page is for a reader who has just cloned the public repository and
wants to see PIMOS run, with the n-queens programs on it. Every command
below was run on 2026-12-16 from a fresh `git clone` of master 614a93d7
(cloned from the local copy; the same commit is on GitHub's master),
except the ones marked "not run" (the SIMPOS windows, the full suite).
The machine was an Apple M4 Max (16 cores, 64 GB) shared with other jobs (load
average 8-35). The times are from that run, so an idle machine should
be faster. `README.md` "Quick start" is the short form of this page.

## 1. Prerequisites

| What | Used here | Notes |
|---|---|---|
| Python 3 | CPython 3.15.2 | runs the IPL link and the single-PE runs. No older version was tried for this page |
| PyPy 3 (optional) | PyPy 8.1.1 (Python 3.12) | `demo.py` as its docs show it; under CPython the small run also passed (15.8 s). `tools/simpos.sh` uses PyPy when it is installed |
| Rust and cargo | 1.102 nightly | builds `ref/native`, the multi-PE emulator. A stable toolchain was not tried |
| SDL2 and pkg-config | Homebrew sdl2 2.32.10 | needed only for the SIMPOS window viewer, `tools/winview` |
| Disk | about 7 GB for the clone, plus 1.1 GB for `LINK.pkl` | the repository holds the held archives in `docs/nonlocal/` |
| Memory | 28 GB peak resident while making `LINK.pkl` on 2026-12-16; 36 GB resident (47 GB footprint) from a fresh clone on 2026-12-22, so plan on a 64 GB machine; 13-17 GB for each run from it | |

Every command below runs from `pim/`. The checkpoints are kept outside
the tree, in `~/pim-checkpoints/` (the path the other docs use), because
git does not ignore them:

    git clone https://github.com/npe9/living-computing
    cd living-computing/pim
    mkdir -p ~/pim-checkpoints

## 2. The link checkpoint, LINK.pkl (made once)

Every PIMOS run starts from the same saved machine: the state just after
the held IPL has loaded and linked the held PIMOS 3.6 objects
(`docs/nonlocal/pimosobj.tar.Z`, which is in git). The reference model
runs the IPL to make it:

    python3 ref/pimm/longrun_ipl.py --reference --save ~/pim-checkpoints/LINK.pkl

OBSERVED: 794 s, 28 GB peak resident (2026-12-16). A fresh clone of
c05ec9cb on 2026-12-22 took 1437 s at load average about 100 (977 s of
CPU), peaking at 36.1 GB resident and a 47.3 GB footprint; then
`demo.py --n 16` under plain CPython printed nq13 73712, nq12 14200,
nq14 365596, MGTP/N unsat and `demo: PASS`, and printed the same again
with only `slim.pkl` (the LINK path argument pointing at no file). The run ends with `pimm longrun
ipl: PASS (... 20 files loaded and linked ... 'atoms': 10032,
'modules': 480 ...)`. `LINK.pkl` is 1,140,020,832 bytes; keep it out of
git.

## 3. PIMOS on N PE threads, and the n-queens programs

**Where the programs are.** The n-queens programs are KLIC 2.002's
distributed tests, held in `docs/nonlocal/klic-2.002.tgz` (ICOT Free
Software, NO WARRANTY):

- `klic-2.002/disttest/nq13.kl1`: 13 queens, with the work placed on
  PEs by `current_node`.
- `klic-2.002/disttest/nqueen.kl1`: N queens.
- The expected answers: `disttest/cmpdir/nqueen12.out`, `nqueen13.out`
  and `nqueen14.out`.

They are read from the tarball at run time. A few small edits, ours,
let them compile under PIMOS:

- a `:- public` declaration;
- `@lower_priority` written as `@priority($,-1)`;
- for `nqueen.kl1`, the board size passed as an argument and the output
  sent through PIMOS.

`ref/pimm/s0_nq.py` "THE PORTS" lists every edit. To see a port exactly
as PIMOS gets it:

    python3 -I ref/pimm/s0_nq.py --port nq13     # nq12 is nqueen.kl1

**Run them.** `docs/multicore_demo.md` has the full account, the checks
and a timing table.

    cargo build --release --manifest-path ref/native/Cargo.toml
    export M5_CACHE=~/pim-checkpoints/slim.pkl
    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 2 --goals cn,nq8 --det
    pypy3 ref/native/demo.py ~/pim-checkpoints/LINK.pkl --n 16

OBSERVED:

- **The build:** 17 s.
- **The small run** (2 PEs, deterministic, 8 queens): `demo: PASS (N =
  2, 4 steps, 13.6 s in all)`, answer `92`. KLIC prints no answer for 8
  queens, so this expected count is DERIVED (`s0_nq.py`); the cmpdir
  files cover 12, 13 and 14. That time includes making
  `slim.pkl` (17 MB) from `LINK.pkl`; later runs reuse it.
- **The full run** (16 OS threads, every goal): `demo: PASS (N = 16, 9
  steps, 23.2 s in all)`, 14 GB peak. The answers:

  | Goal | Answer | Time |
  |---|---|---|
  | `cn` | `16` | |
  | nq13 | `73712` | 2.4 s |
  | nq12 | `14200` | 0.3 s |
  | nq14 | `365596` | 14.2 s |
  | MGTP/N | `unsat` | |

`demo.py` boots PIMOS on N PEs to `Shell>>` and types at the shell as a
user would:

1. `cn`, the held command that prints the number of PEs.
2. `compile`, then `!package work`, `klicshim`, `nq13_s0` and `!exit`.
3. `listener`, then at the Listener `default_package(work).` and
   `main:main.`.
4. The same for `nqueen.kl1` with 12 and with 14, and for MGTP/N, which
   needs N >= 6.

It compares the answers for 12, 13 and 14 byte for byte with KLIC's
`cmpdir` files. A
miss prints a `FAIL` line and exits with status 1. `--window FILE`
writes the console text PIMOS produced, for example:

    ---- nq13: typed ['main:main.']
    73712
     153117247 reductions

## 4. Your own KL1 program

On N PE threads, `ref/native/demo.py LINK.pkl --shell --n N --file
my.kl1` serves your file as `my.kl1` in PIMOS's home directory and
leaves you at `Shell>>` (`MULTICORE.md`; tested 2026-12-18 with a
three-line module, `X = 42`). The rest of this section is for the
single-PE runs. The
FEP stand-in serves a fixed home directory, `HOME_FILES` in
`ref/pimm/longrun_ipl.py`. It holds the PIMOS primer's `sample1.kl1`,
the pkl1 samples and the MGTP files. `add_home_file()` in that file adds
a file only inside the Python process that calls it. Two routes work.

**Route 1: type the program in SIMPOS, then compile it with PIMOS
(interactive).** This is how a Pseudo Multi-PSI user worked, following
the PIMOS 2.5 primer.

    tools/simpos.sh --pimos ~/pim-checkpoints/LINK.pkl

A window opens, with SIMPOS on the PSI side and PIMOS behind it. Then:

1. From the system menu, choose `Login PIMOS`. Answer `local`, then
   `pimos`, then an empty password.
2. Open `pmacs`, type your program, and save it with C-x C-w
   `NAME.kl1`.
3. In `PIMOS CONSOLE`, type `compile`, then `!package work`, `NAME` and
   `!exit`.
4. Type `listener &`. In the Listener, type `default_package(work).`,
   then your goal.

`psi/README.md` "KL1 development" goes through it step by step, with
what each step prints. That session, run headless as a check (no
window):

    python3 -I psi/kl1dev.py drive ~/pim-checkpoints/LINK.pkl

OBSERVED: 32 s, 17 GB peak. The Listener's text shows the primer's
answers ` E =[2]`, ` O =[1,3]`. After the program is edited in Pmacs and
recompiled (`"work:: sample1" Updated`), it shows ` E =[1,3]`,
` O =[2]`. Not run: the window session itself (`tools/simpos.sh
--pimos`). Only its viewer build was checked: 0.4 s,
`winview build: ... (SDL2 2.32.10)`.

**Route 2: scripted lines at the shell, on one PE (the Python reference
model).** Each `--type` line is typed into the shell's window after the
login, in order. This command compiles and runs the primer's held
`sample1.kl1`:

    python3 ref/pimm/longrun_ipl.py --load ~/pim-checkpoints/LINK.pkl --go --fep \
      --type compile --type '!package work' --type sample1 --type '!exit' \
      --type listener --type 'default_package(work).' \
      --type 'sample1:sieve([1,2,3],E,O).'

OBSERVED: 27 s, 17 GB peak. The output includes `fep text ...: ' E
=[2]\n O =[1,3]\n\n'` and ends `pimm longrun ipl --load: PASS`.

In both routes, `!package work` is our addition. The login user `pimos`
has no package of its own, and the held compiler refuses the package
`pimos`.

## 5. Other entry points

- **`ref/pimm/pimm.py`**, the single-PE KL1-B reference model. It is a
  library with no command line of its own; `longrun_ipl.py` (above)
  drives it.
- **`tools/simpos.sh`** without `--pimos` runs SIMPOS alone, live in a
  window: the debugger's listener, Pmacs, the Librarian and the TM-134
  tutorial (`psi/README.md` "Using SIMPOS live").
  - It builds the SDL2 viewer on first use (`tools/winview/build.sh`).
  - It keeps files saved in SIMPOS in `~/simpos-disk`. Use `--disk DIR`
    or `--no-disk` to change that.
  - Not run for this page.
- **The microcode level**: the held PIM/m microprogram on the PU
  simulator (`ref/pu/`, `ref/pimf/`, plan stage F4). This is still in
  progress, and the boot does not yet reach `Shell>>`
  (`ref/pu/STATE.md`).
- **`run_tests.sh`** is the full regression suite (long; judge its log
  with `tools/suite_verdict.py`; not run for this page).
  `tools/quick_checks.sh` runs the short checks: about a minute
  documented, 31 min observed on 2026-12-16 under load.

## 6. What is held and what is ours

**HELD** means ICOT's own material, kept unchanged:

- the PIMOS 3.6 objects: the IPL, the kernel, the KL1 compiler, the
  shell and the Listener;
- the n-queens sources and their expected answers;
- MGTP/N;
- the PIM/m microprogram.

**OURS** means what this project wrote:

- the KL1-B emulators, `ref/pimm/pimm.py` and `ref/native`;
- the inter-PE protocol;
- the FEP stand-in, `ref/pimm/fep.py`, which answers PIMOS's console and
  file requests;
- the demo driver;
- the port edits and the klicshim;
- the SIMPOS stand-in classes.

The docs label every value and rule this way: OURS, INFERENCE, DERIVED,
HELD-SOURCE and so on (`tools/agent_rules.md` "Sources and the public
repo"). For the demo, see the table in `docs/multicore_demo.md` "What
runs". For the microcode boot, see the register in
`ref/pu/readme/boot_assumptions.md`.
