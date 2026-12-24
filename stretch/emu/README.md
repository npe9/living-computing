# stretch/emu -- a functional emulator for bringing decks up

A Rust program that runs an assembled STRAP deck in milliseconds, so that a
deck can be debugged before it is built with `bsc`.

**This is a development aid, not a verdict.** The Bluespec model and its
suite (`tests/run_tests.sh`) are the oracle. The emulator models no time: it
has no clocks, no look-ahead and no interval timer, and it never prints a
cycle count. A deck that passes here has still to be run with
`tests/run_program.sh`. It is not registered in `run_tests.sh`.

## Use

    cd stretch/emu && cargo build --release          # no dependencies
    ./run_deck.py ../decks/problem_2_1.strap StretchProblem21Tb \
        "DOG_rotated:32=0x91a2b3c4d5e6f780"          # run_program.sh's arguments
    ./run_deck.py DECK Name ... --trace              # every instruction, on stderr
    ./run_deck.py DECK Name ... --manual             # see "Manual and model"
    ./sweep.sh [-v] [--manual] [TEXT ...]            # run_tests.sh's run_program.sh sections
    ./with_emu.sh check_smac7030.py                  # one of tests/'s own checkers
    ./with_emu.sh run_ja_bm6a.sh UPPER               # or runners
    ./inject.py [NUMBER ...]                         # is the sweep discriminating?

`run_deck.py` does not parse arguments itself: it runs `gen_tb.py`'s own
command-line block with `generate()` replaced, so an argument means the same
in both places. The module name is accepted and ignored. Exit status: 0 pass,
1 fail or no halt, 2 the deck does not assemble, 3 UNSUPPORTED. (A Bluesim
bench exits 0 even when a check fails; `with_emu.sh` restores that for the
checkers that rely on it.)

Lines to look for besides PASS and FAIL:

* `SKIPPED ...` -- an argument with no counterpart here (`CYCLES`, `MEMREADS`,
  `ECCCOR`, `ECCUNC`, console lamps `CL:`). Not checked, not a pass.
* `UNSUPPORTED ...` -- the run itself needs something that is not here.
* `NOTE ...` -- OP (operation invalid) came on; the interval timer was set; or
  the program met a case where the manual and the model differ.
* `STEPS=` is not used (it counts clocks). `--cap=N` is an instruction cap.

## What is in it

Every instruction format is decoded, and every operation the Bluespec model
executes is executed: index arithmetic, branches, `SIC`, `EX`/`EXIC`,
`T`/`SWAP`, `RNX`, `LVE`, integer and decimal VFL, conversions, connectives,
floating point, address monitoring, the interruption system, and the reader,
printer, tape, disk and console-write paths. I/O completes at once, which is
what a program sees on the model too, whose processor waits for a transfer.

Not in it:

* **time**: `CYCLES`, the interval timer and the time clock (word 1 holds
  what is stored in its left part and never steps);
* `MEMREADS`, ECC counts, planted ECC errors (`ECCFLIP=`), machine check;
* the console's keys, keyboard, neutral keys, lights and gongs;
* IPL, reader refills, host tape and disk images, channels with no unit;
* the one-millisecond limit (USA) as a time: an `LVE` chain ends after 1,000
  links instead, and an `EX` chain that does not end is UNSUPPORTED.

Storage never written reads `AAAA...`, as the Bluespec model's does, because
some pinned checks read it. That is nothing about the machine.

## Measured

`./sweep.sh`, 2026-12-23, the 412 `run_program.sh` sections of
`tests/run_tests.sh`, with the expected values pinned there:

| outcome | sections |
|---|---|
| PASS, every argument checked | 294 |
| PASS-PARTIAL, every check made passed, some argument SKIPPED | 113 |
| FAIL | 2 |
| UNSUPPORTED | 3 |

* FAIL `interval_timer_steps.strap` and `problem_1_7.strap`: both set the
  interval timer and wait for it, and it does not step here. Left as FAIL
  (with a NOTE) rather than reclassified.
* UNSUPPORTED `ecc_storage_word.strap` (`ECCFLIP=`), `console_keyboard.strap`
  (`CON=`), `console_write_lights.strap` (`CNEUTRAL=`).

Time per section: median 24 ms, at most 90 ms, nearly all of it assembling
(on a shared 2-core machine; under load the median was 28 to 44 ms). The
longest program tried, `run_ja_bm6a.sh PASS`, is 1.7 million instructions and
takes about half a second.

`with_emu.sh`, every check passed: `check_smac7030.py` (the 7030 SMAC),
`check_strap2_7030.py` and its `_bopser _getfld _main _main2` to `_main11
_mqddpa _optab _tabman` (the 7030 STRAP II against the host's),
`check_bss_example4.py`, `check_fortran_iocs_bin/_in/_out.py`,
`check_fortran_lib.py`; and `run_ja_bm6a.sh UPPER` and `PASS`, `run_ja_bp6a.sh
B3`, `A4` and `LOOP`, `run_ja_bb6b.sh CHECK` and `PASS`. The benches built by
other generators (MCP boot, the loaders, `gen_io_tb.py` and the like) do not
go through `run_program.sh` and have not been tried.

## Is the sweep discriminating?

`inject.py` plants one bug at a time in a copy of the source and lists the
sections that stop passing. Observed 2026-12-23, all thirteen caught; the
work tree is never touched, so there is nothing to revert:

| # | bug | lost | sections (`Stretch...Tb`) |
|---|---|---|---|
| 1 | LVNI loads a plus sign | 3 | IndexResultInd Lvs Ibox1Lvni |
| 2 | CBR never refills | 12 | DfRfSupp DfRfx PauShfR12 P15M1 P15 BuchB3 BuchB4 P38P P38N P38 IboxSpan IboxCbr |
| 3 | VFL: the second I field is ignored | 12 | VflSecondIdx VflLtrs Ax4b2AI4817 Ax4b2AI4819 Ax4b2AI4820 Ax4b2AI4821 P23 P24 BuchB7 P46M2 P46M3 P46M3N5 |
| 4 | a crossing field's second word is not stored | 17 | VflCrossStore CmCross VflProgX0 VflCrossMem VflDecRef VflPackCross VflStoreCrossFetch VflCrossStoreWait VflCrossProtect VflCrossSpecial VflWord7Store VflCrossLaar ... (17 in all) |
| 5 | a decimal carry is lost | 5 | VflDecAdd VflCrossMem P23M4 P28K8 P28C |
| 6 | connective 0100 and 0010 exchanged | 41 | DfSupp CmCross VflSecondIdx VflCrossMem P17Card P17Chan ConnCnt VflConvert VflCrossSpecial VflWord7Store ConnBs FpMgCD ... (41 in all) |
| 7 | FP: PSH at 48 or more, not more than 48 | 3 | P39M1L P39M1E P39M2L |
| 8 | FP: noisy mode shifts zeros in when normalizing | 5 | FpNoisyA FpNoisyB FpNoisyC FpNoisyD FpNoisyE |
| 9 | D/: the 49th quotient bit is always 0 | 1 | FpNoisyD |
| 10 | the interrupting indicator is not turned off | 36 | Prot ProtBnd DsTerm IfBr DfBbIfDs DfBbRo DfRfSupp DfSupp Df DfRf IoStatus IoChanSig ... (36 in all) |
| 11 | the upper boundary is inside the protected area | 1 | ProtBnd |
| 12 | a program store into word 4 keeps its data | 1 | MaintBitsStore |
| 13 | the left-zeros count is one too many | 7 | VflSecondIdx P17Card P17Chan ConnCnt VflCrossSpecial VflWord7Store BuchB5 |

## Where the rules come from

**Nearly everything is ported from the Bluespec** (`StretchDecode`,
`StretchExecute`, `StretchALU`, `StretchVFL`, `StretchFP`, `StretchSAU`,
`StretchStorage`, `StretchIO`, `StretchCore`), and the page numbers in the
source comments are the ones those files cite. So agreement between the two is
NOT independent evidence that a rule is right: a misreading in the Bluespec is
a misreading here. What the sweep shows is that the port is faithful.

After porting, these pages of the Reference Manual (22-6530-2, printed
numbers) were read, in `docs/ocr/`'s text, against the code: 20-22 (indexing,
progressive indexing), 32-33 (address monitoring), 45 (indicators 15-22),
52-53 (suppression and termination), 60, 62-64 (`+`, `M+`, `M+MG`, `M+1`,
`ST`, `SRD`), 87, 89 (indicators), 91-93, 95, 98-100, 103 (in part). Page 92
was also read as a page image. Every other rule is ported and unread: in
particular the encodings, index arithmetic (23-30), `SIC`/`BB`/`EX`, the VFL
compares, multiplies and conversions, the connectives, `L`/`ST`/`SRD`/`SLO`/
`SHF`/`E+` in floating point, and all of I/O. The decimal `L` that assimilates
a non-digit is C22-6578 p.15, as `StretchExecute.bsv` quotes it.

## Manual and model

That reading found cases where the page and the Bluespec model disagree. The
emulator does what the MODEL does, because that is what a deck is judged on,
and prints a NOTE when a program meets one. `--manual` does what the page says.
None of these has been changed in the Bluespec; they are for its maintainers.

| case | page | model |
|---|---|---|
| FP `KR`/`KMGR`, accumulator low, AH on | AE on **and AH off** (the AH paragraph is at the top of p.92; the model's comment cites p.91 only). Not low: AE unchanged | AH stays on; AE is written either way |
| uninstalled data word: direct index operations, `R`/`RCZ`, `BB`, a `T`'s first word | AD, no operation (pp.21, 45; p.52 for `BB`) | reads 0, stores nothing, no AD |
| protected source of a `T` | DF (p.33) | not monitored |
| protected address in a `SWAP` | DS and DF (pp.33, 53) | DS |
| protected level of an `LVE` | DF at each level (pp.32-33) | not monitored (its comment says so) |
| DF, masked on, at a progressive index's refill | the indexing is suppressed (pp.22, 53) | the index is refilled |
| next instruction protected with IF masked on, or past the end of storage | suppressed; AD past the end (pp.32, 52) | executed |
| `+` family, one operand N and the other XFN | PSH on (p.87; p.89 adds "greater than 48") | PSH left alone |
| normalized 48-bit sum with only low-order bits left | order-of-magnitude zero, LS (p.87) | normalized; known, UNSETTLED in `docs/NEXT.md` |
| product whose exponent sum underflows | not normalized (p.92) | normalized |
| normalized `D/` remainder | normalized (p.100) | not normalized, beyond one place after a quotient overflow |

Twenty sections of the sweep meet one of these. With `--manual` the sweep gives
292 PASS, 113 PASS-PARTIAL, 4 FAIL, 3 UNSUPPORTED: only two pins tell the page
from the model, `storage_protection_boundary.strap` (it stores by `BB1` past
the end of storage and expects no AD) and `problem_3_8_no_eplus.strap` (the
unsettled low-half sum). The FP `KR` and PSH cases are met by IBM's own
`jb_af1c` blocks, which pass either way, so those do not decide them; no
section meets any of the other cases.

## Files

`run_deck.py` (driver), `sweep.sh`/`sweep.py`, `with_emu.sh`, `inject.py`,
`src/decode.rs`, `src/machine.rs` (state, storage, monitoring, interruption),
`src/exec.rs`, `src/vfl.rs`, `src/fp.rs`, `src/io.rs`, `src/main.rs` (its input
format is in the header).
