# stretch/emu -- a functional emulator for bringing decks up

A Rust program that runs an assembled STRAP deck in milliseconds, boots IBM's
MCP in a tenth of a second and runs card decks under it, so that software can
be debugged before it is built with `bsc`.

**This is a development aid, not a verdict.** The Bluespec model and its
suite (`tests/run_tests.sh`) are the oracle. The emulator models no time: it
has no clocks and no look-ahead, and it never prints a cycle count; a "step"
in its output is an instruction. A deck that passes here has still to be run
on the model. It is not registered in `run_tests.sh`.

## Use

    cd stretch/emu && cargo build --release          # no dependencies
    ./run_job.py --job HELLO jobs/hello.strap        # a job under MCP, see below
    ./run_deck.py ../decks/problem_2_1.strap StretchProblem21Tb \
        "DOG_rotated:32=0x91a2b3c4d5e6f780"          # run_program.sh's arguments
    ./run_deck.py DECK Name ... --trace              # every instruction, on stderr
    ./run_deck.py DECK Name ... --manual             # see "Manual and model"
    ./with_emu.sh check_bss_mcp_go.py                # one of tests/'s own checkers
    ./with_emu.sh run_mcp_start_test.sh              # or runners, any bench gen_tb.py makes
    ./sweep.sh [-v] [--manual] [TEXT ...]            # run_tests.sh's run_program.sh sections
    ./bench_sweep.py [-v] [-l] [TEXT ...]            # its other simulating sections
    ./check_jobs.py                                  # the decks of jobs/ under MCP
    ./inject.py [NUMBER ...]                         # are the checks discriminating?

`run_deck.py` does not parse arguments itself: it runs `gen_tb.py`'s own
command-line block with `generate()` replaced, so an argument means the same
in both places. The module name is accepted and ignored. Exit status: 0 pass,
1 fail or no halt, 2 the deck does not assemble, 3 UNSUPPORTED. (A Bluesim
bench exits 0 even when a check fails; `with_emu.sh` restores that for the
checkers that rely on it.)

`with_emu.sh` runs a checker in a temporary copy of the tree in which
`gen_tb.py` writes the emulator's input instead of a testbench and `bsc` is a
stand-in that "compiles" it (`bench_tb.py`, `fake_bsc.sh`). No bench is known
there by name. A hand-written Bluespec testbench, or a `-D` other than
`HOST_TAPE`, is UNSUPPORTED (exit 3).

Lines to look for besides PASS and FAIL:

* `SKIPPED ...` -- something with no counterpart here (`CYCLES`, cycle bounds,
  `MEMREADS`, ECC counts). Not checked, not a pass.
* `UNSUPPORTED ...` -- the run itself needs something that is not here.
* `NOTE ...` -- OP (operation invalid) came on; the interval timer was set; or
  the program met a case where the manual and the model differ.
* `STEPS=` is not used by `run_deck.py` (it counts clocks); `--cap=N` is an
  instruction cap. A bench's own step cap is taken as an instruction cap.

## Jobs under MCP

    ./run_job.py jobs/copy.cards

runs a deck of cards under IBM's MCP (the March 1963 listing as transcribed in
`decks/`). The first run builds the system tape with the suite's own
`gen_mcp_boot_tb.py`, runs IPL, and saves the machine where MCP waits for a
job card (`target/mcp/`); later runs start there and take well under a second
for these decks. A changed emulator, assembler or page boots again.

A card file is text, one card a line; `B JOB,NAME` and the other control cards
are laid out and punched as MCP takes them, and `*FILE` includes a deck. A
`.strap` file is assembled by the host STRAP II and goes in as punched (its
TYPE card included); `.bin` is binary cards, 15 words each. `run_job.py -h`
has the rest: `--tape REEL=FILE` and `--tape-text REEL=FILE` for a data reel,
`--punch FILE`, `--outpt FILE`, `--areas FILE` for more type areas on the system
tape.

**FORTRAN**, `docs/fortran_jobs.md`:

    ./run_job.py jobs/small.cards
    ./run_job.py --bss jobs/example4.cards
    ./check_fortran_jobs.py

A `TYPE,COMPILGO,FORTRAN` job is compiled ON THE HOST, and the output says so;
it enters MCP as `TYPE,GO,FORTRAN`, and the reconstructed BSS, MCP's own loader and
the program run on the emulated machine. `--chain` sends the deck in as it is,
through the reconstructed LPC and BSS with STUB processors (`docs/lpc.md`,
`./check_lpc.py`); the translation is still the host's, and the output says so.

What it prints: `CONSOLE` lines as MCP types them; then the output reel, which
is where MCP puts a job's printing and punching, decoded by printed p.210's
two record formats into `PRINTER` lines (the first character is the carriage
control) and `PUNCH` cards. There is no other printer or punch: the model has
none that MCP writes.

**The operator is a script, and ours**: it readies the reader when MCP first
waits for a job, mounts a blank reel when MCP stops for OUTPT, and stops when
MCP wants a card that is not there. The reader's hopper holds the whole deck
here; the model's holds 32 words and is refilled by hand, which the suite's
own benches still do.

What has run this way: `jobs/hello.strap` (prints two lines), two jobs in one
deck, and `jobs/copy.cards` (reads 25 data cards with `$SCR`, punches them
with `$SPU`, prints a line; then a second job). JOB, TYPE and the binary deck
go through MCP's own job control and loader, and `$EOJ` through its own end of
job. These three decks are OURS, not IBM's, and none has run on the Bluespec
model.

`jobs/` also has Example 4 of C28-6379 and three of the reports' FORTRAN decks,
CHITRAN, Kolmogorov and BI-CHI, whose printed output `check_fortran_jobs.py`
compares with the reports'.

For these runs, not for the suite's benches, a REWIND makes the unit not ready
and then ready with a channel signal (`rewindcs`), as Reference Manual p.132 says.
The Bluespec model sends no such signal, and MCP then holds the next operation on
that tape for ever.

## The clock is NOT 7030 time

MCP reads the time clock and sets the interval timer, so something has to step
them. Here one pulse of the oscillator (1,024 a second on the machine, Reference
Manual p.34) comes every **230 instructions**. CHOSEN: it is the Bluespec
model's average over MCP's IPL (3,255 clocks a pulse; 6,140,103 clocks for what
is 432,964 instructions here). An instruction the model takes 100 clocks over
counts the same as one it takes 2 over. It is deterministic.

Two pins of the suite hold a time, both "one second after IPL"
(`mcp_switch_words_became_bcd_zero`, `TIME AFTER CALIBRATION 00:00:01`). The
second was tried at other rates: it passes at 212 to 400 instructions a pulse
and fails at 180 and at 420, so its passing says only that the rate is of the
right size. `STRETCH_EMU_TIMER=N` changes the rate.

## What is in it

Every instruction format is decoded, and every operation the Bluespec model
executes is executed: index arithmetic, branches, `SIC`, `EX`/`EXIC`,
`T`/`SWAP`, `RNX`, `LVE`, integer and decimal VFL, conversions, connectives,
floating point, address monitoring, the interruption system, and the reader,
printer, tape, disk and console paths. I/O completes at once, which is
what a program sees on the model too, whose processor waits for a transfer.

Also what MCP and its benches need: IPL from a tape image; the host's reels
and 353 image as `bsv/host_tape.c` has them (same environment variables, file
format, messages and traces); the console's keys, keyboard, neutral keys,
lights and gongs; operator actions at the nth arrival at an address, reader
refills; stops, PC logs, the model's status-report and `OP SET` lines; and a
saved state (`src/state.rs`), which is the emulator's own format.

Not in it:

* **time**: `CYCLES` and every other clock count (see above for the timer);
* `MEMREADS`, ECC counts, planted ECC errors (`ECCFLIP=`), machine check;
* the maintenance console, and the model's build variants (`DISK_WRITE_STALL`);
* the one-millisecond limit (USA) as a time: an `LVE` chain ends after 1,000
  links instead, and an `EX` chain that does not end is UNSUPPORTED;
* a READ of the console keyboard for which no typing was scripted: the run
  stops there with a FAIL, where the model would wait for its step cap.

What the model has not, this has not either: overlap of the processor and a
transfer, records on tape, a Unit Not Ready reject for a unit not ready.

Storage never written reads `AAAA...`, as the Bluespec model's does, because
some pinned checks read it. That is nothing about the machine.

## Measured

`./sweep.sh`, 2026-12-25, the 432 `run_program.sh` sections of
`tests/run_tests.sh`, with the expected values pinned there:

| outcome | sections |
|---|---|
| PASS, every argument checked | 310 |
| PASS-PARTIAL, every check made passed, some argument SKIPPED | 120 |
| FAIL | 0 |
| UNSUPPORTED (`ecc_storage_word.strap`, `fetch_alerts.strap`: `ECCFLIP=`) | 2 |

Time per section: median 16 to 24 ms, nearly all of it assembling (on a shared
2-core machine; up to 85 ms under heavy load). The longest program tried,
`run_ja_bm6a.sh PASS`, is 1.7 million instructions and takes about half a
second.

`./bench_sweep.py`, the 161 other sections that simulate, 2026-12-25: 120 pass, 21 more
with something SKIPPED, 19 are UNSUPPORTED, and `check_ul1_tape.py` FAILS. Its operator
refills the card reader with a channel signal while IBM's UL1 runs disabled, so the next
READ meets a waiting status bit and is a channel busy reject (Reference Manual p.118). The
Bluespec has that rule too since A13; the check is older than it. Wall time is on the same machine with six agents at
work (load 8 to 15), and is nearly all Python: assembling and merging MCP's
pages, most of it remembered between runs (`asm_cache.py`; the first run after
a change of `strap/*.py` takes some 20 seconds of processor time more).

| section | wall | instructions | Bluespec clocks, where recorded |
|---|---|---|---|
| `run_mcp_boot.sh` | 9 s | 432,964 | 6,140,103; "about three minutes" (`run_tests.sh`) |
| `run_mcp_decode_test.sh` | 8 s | 431,977 | |
| `run_mcp_assign_test.sh`, ASSIGN / past T MOVE | 11 / 9 s | 433,032 / 433,958 | |
| `run_mcp_p1deck_test.sh` | 12 s | 457,048 | |
| `run_mcp_ipl_options_test.sh` | 12 s | 451,500 | |
| `run_mcp_start_test.sh` | 10 s | 530,023 | 8,127,106 |
| `run_disk_image_test.sh` | 16 s | | |
| `run_loader_deck.sh`, eight modes | 4 to 7 s each | 7 to 4,172 | 110 to 76,579 |
| `check_bss_mcp_load.py` | 14 s | | |
| `check_bss_mcp_go.py` (its own IPL and four more runs) | 26 s | | 4,869,430 in stage 7 alone |
| `check_fortran_iocs_tape.py` | 26 s | | |
| `run_mcp_p17.sh`, four modes | 3 to 4 s each | | |
| IPL, tape, reels, disk, card, reader-printer benches | 4 to 5 s each | | |

The emulator itself takes 0.05 s of processor time for the longest of these
IPLs. Clocks are the figures in the tests' and docs' own comments; only one
Bluesim wall time is recorded in the repository.

Also passing: every `run_ja_*.sh` stage in the suite, `check_bss_example4.py`,
`check_fortran_lib.py`, `check_fortran_iocs_in/_out/_bin.py`, the `verify_*`
programs that run a deck, `run_add_family.sh`, `run_scf_test.sh` and the
`run_fp_*` tests, `check_smac7030.py` and every `check_strap2_7030*.py`. A
checker that reads its bench's output itself does not pass on the SKIPPED
lines, so its PASS does not cover its cycle bounds.

UNSUPPORTED: 18 hand-written Bluespec testbenches (the box, timing, ECC,
fixture and maintenance-console tests) and `run_disk_stall_test.sh`
(`-D DISK_WRITE_STALL`).

## Is the sweep discriminating?

`inject.py` plants one bug at a time in a copy of the source and lists the
sections that stop passing. Observed 2026-12-24, all caught, 1 to 13 with the
sections of 2026-12-23; the work tree is never touched, so there is nothing to
revert:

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
| 10 | the interrupting indicator is not turned off | 37 | Prot ProtBnd DsTerm IfBr DfBbIfDs DfBbRo DfRfSupp DfSupp Df DfRf IoStatus IoChanSig ... (37 in all) |
| 11 | the upper boundary is inside the protected area | 1 | ProtBnd |
| 12 | a program store into word 4 keeps its data | 1 | MaintBitsStore |
| 13 | the left-zeros count is one too many | 7 | VflSecondIdx P17Card P17Chan ConnCnt VflCrossSpecial VflWord7Store BuchB5 |
| 14 | `BEW` never waits for an interruption | 1 | BewWait |
| 15 | p.50: nothing is monitored under a disabled EX | 8 | BrInv ExicSubj ExicAddr ExExe ExBind ExUsa ExDis Ax5b162C |
| 16 | p.52: a subject's branch address raises no IF | 1 | ExAlert |
| 17 | p.51 d: a void, protected subject location is AD alone | 1 | ExAlert |
| 18 | no channel busy reject | 1 | IoBusy |
| 19 | RELEASE SEOP leaves a waiting EOP | 5 | TapeModes TapeMark ConLights ConKbd IoBusy |
| 20 | an EX chain has no time limit | 1 | ExUsa |

Numbers 21 to 30 are judged by `run_ipl_test.sh`, `check_tape_reels.py`,
`run_tape_test.sh`, `run_mcp_start_test.sh` and `check_jobs.py` instead of the
sweep. Observed 2026-12-24 (failing checks in each):

| # | bug | ipl | reels | tape | MCP start | jobs |
|---|---|---|---|---|---|---|
| 21 | the oscillator never pulses | | | | 1 | |
| 22 | the oscillator is eight times as fast | | | | 1 | |
| 23 | a chained control word is not fetched | 5 | | 4 | 10 | 19 |
| 24 | IPL's word 4 is stored as a program stores it | 6 | | | 10 | 19 |
| 25 | every unit uses the common reel | | 14 | | | |
| 26 | a WRITE ends one word further, not two | | | 2 | 8 | 19 |
| 27 | the end of the medium is not reported | | | 2 | 5 | 19 |
| 28 | the operator's channel signal is lost | | | | | 19 |
| 30 | a card is read twice | | | | | 11 |

Run again with the FORTRAN jobs and Example 4 in the checks, 2026-12-24: all
caught. Number 29 is now a rewound unit that never signals, which only
`check_fortran_jobs.py chitran` catches (5 FAIL). The table's other rows are the
earlier run's.

(19 in the last column is every check: MCP or its jobs did not run.) An
earlier number 14, dropping only the "status is waiting" half of the test that
keeps a waiting machine running, was NOT caught by anything: the status is
reported before that test is made, so it hardly ever matters.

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
| uninstalled data word: direct index operations, `R`/`RCZ`, `BB`, a `T`'s first word | AD, no operation (pp.21, 45; p.52 for `BB`) | reads 0, stores nothing, no AD |
| protected source of a `T` | DF (p.33) | not monitored |
| protected address in a `SWAP` | DS and DF (pp.33, 53) | DS |
| protected level of an `LVE` | DF at each level (pp.32-33) | not monitored (its comment says so) |
| DF, masked on, at a progressive index's refill | the indexing is suppressed (pp.22, 53) | the index is refilled |
| next instruction protected with IF masked on | suppressed (pp.32, 52) | executed |
| `+` family, one operand N and the other XFN | PSH on (p.87; p.89 adds "greater than 48"); `K`, `KMG`, `KR`, `KMGR` "as in ADD" (p.91) | PSH left alone |
| Unit Ready in COPY CONTROL WORD; status bits in a control word from storage | the unit's own state; ignored (p.107; IBM's SSIP and UC1A) | bit 18 as the program's word had it; kept |
| a chained INITIAL PROGRAM LOAD | starts at the first control word's address (p.126 step 5; UC1A) | at the last one's |
| the END code in a console WRITE | ends it, or in the multiple-block mode begins it anew (p.155; UC1A) | goes on to the count |
| a tape mark met by a READ; CONTROL 076, SPACE BLOCK | EE, with EOP but in the multiple mode, and nothing stored (p.135); one block passed (p.132) | a word of data; EPGK |
| a READ of part of an arc | no page is clear; MCP's own reckoning (listing p.129 ll.14-24) has the arc address register on the next arc | on that arc |
| normalized 48-bit sum with only low-order bits left | order-of-magnitude zero, LS (p.87) | normalized; known, UNSETTLED in `docs/NEXT.md` |
| product whose exponent sum underflows | not normalized (p.92) | normalized |
| normalized `D/` remainder | normalized (p.100) | not normalized, beyond one place after a quotient overflow |

`docs/model_vs_manual.md` has the pages and a deck for each; `check_manual.py`
runs them both ways, and `with_emu.sh --manual CHECKER` runs a checker so. Its
cases 1, 12 and 13 (`KR` turning AH off, `M+` of equal flagged exponents, `SRT(U)`
of a minus zero exponent) are the model's rule since 2026-12-25 and the default
here. 27 sections of the sweep meet one of the others. With `--manual` the sweep
gives 305 PASS, 119 PASS-PARTIAL, 6 FAIL, 2 UNSUPPORTED. The six pin the model's
value where the page has another: `storage_protection_boundary` (a `BB1` past the end
of storage, no AD), `problem_3_8_no_eplus` (the unsettled low-half sum),
`console_keyboard` (Unit Ready off in a copied control word), and `io_tape_mark`,
`io_tape_control_modes` and `io_channel_busy_reject` (a tape mark read as a word).

`run_job.py` asks for the tape rules (`tapemarks`, `rewindcs`) and for one of the disk
(`arcused`) without `--manual`, because MCP needs them.

**Ahead of the model by default** (found by running MCP; the page image read again): `R`
and `RCZ` set the index indicators from the index before the refill (p.23). The Bluespec does not.

## Files

`run_job.py`, `check_jobs.py`, `jobs/` (jobs under MCP); `run_deck.py`
(driver), `sweep.sh`/`sweep.py`; `with_emu.sh`, `bench_tb.py`, `fake_bsc.sh`,
`bench_sweep.py` (the suite's other benches); `asm_cache.py`; `inject.py`;
`src/decode.rs`, `src/machine.rs` (state, storage, monitoring, interruption,
the clock, the operator), `src/exec.rs`, `src/vfl.rs`, `src/fp.rs`,
`src/io.rs`, `src/state.rs` (saved states), `src/main.rs` (its input format is
in the header). `target/` holds the build, `asm-cache.sqlite` and `mcp/`, the
booted MCPs; all of it can be deleted.
