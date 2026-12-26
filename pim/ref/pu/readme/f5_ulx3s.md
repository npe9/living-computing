# F5 on the ULX3S: the fit, and what the whole boot on the board needs

The machine of `f5_machine.md` (`bsv/PimKl1Pu.bsv` `mkKl1Pu` running the
held PIM/m microcode, `bsv/PimKl1Machine.bsv` `mkSStage` with the held
decode table) on the ULX3S's ECP5 LFE5U-85F (CABGA381, speed 6, 25 MHz
oscillator, 32 MB SDRAM). Owner, 2026-12-20: "get the processor working
on the ulx3s and try that", then: the board comes after the split-phase
memory unit and device bus (F5 second milestone) land in Bluesim. So this
page is **stage 1 only: synthesis, place and route, and the sizes**. No
board was touched (no lock taken, nothing loaded, no serial port, no SD).

## Stage 1: the fit (2026-12-20)

(Committed 2026-12-25 from the uncommitted work of 2026-12-20, by the
timing analysis of `f5_timing.md`. The flow this section describes was
written for the PU before the CU and the pipeline: a `PuMem` read that
answers in its own cycle, the tops `mkKl1FitExt` / `mkKl1FitLut`. Its
files were not committed and are superseded: `bsv/run_kl1_fit.sh`,
`bsv/PimKl1Fit.bsv` and `bsv/Kl1FitTop.v` are now the flow of
`f5_timing.md`, which builds the committed machine bench at any commit.
The numbers below are the 2026-12-20 run's, kept as its record; the
current sizes and Fmax are in `f5_timing.md`.)

`bsv/run_kl1_fit.sh` (MANUAL; not in `run_tests.sh`). Yosys 0.51,
nextpnr-ecp5 0.6, bsc 2026.01. It built `bsv/PimKl1Fit.bsv` (OURS), a
synthesis-only top: `PimKl1MachineTb`'s script and instruction loop
around `mkKl1Pu` and `mkSStage`, the BDPI calls replaced by a 64-bit
script input and an XOR fold of every word the bench would emit (so that
nothing is pruned), and the per-entry counts left out. The held stores
come from `f5_machine.tables()` into `build/f5_machine/tables` at build
time; every netlist, config and log under `build/kl1_fit` holds held
words and is gitignored.

| Top | Data memory | LUT4 | FF | DP16KD | Other |
|---|---|---|---|---|---|
| `mkKl1FitExt` (yosys only) | outside the chip's logic: address out, data in, the same cycle | 44,159 | 9,550 | 119 | 603 CCU2C, 4,784 PFUMX, 731 L6MUX21 |
| `kl1_fit_top` (`bsv/Kl1FitTop.v` around `mkKl1FitLut`), placed and routed | 256 cells in LUT RAM | 45,260 logic + 1,408 RAM = 48,560 of 83,640 (58%) | 9,644 of 83,640 (11%) | 119 of 208 (57%) | 352 DPR16X4 |
| the same with 4,096 cells in LUT RAM | | 64,895 logic + 22,528 RAM: **does not place** (RAM LUTs 215%, all LUT4 119%) | | | 5,632 DPR16X4 |

Fmax, `kl1_fit_top`, seed 1: not recorded (the 2026-12-20 run's log was
not kept, and the page was left with a placeholder). For the same PU
before the CU, the nearest measured figure is the CU milestone's
(a14e19c2) in `f5_timing.md`.

The block RAM (yosys's own mapping, per memory):

| Store | Size | DP16KD | How it reads |
|---|---|---|---|
| WCS (HELD) | 32K x 64 | 114 | `wcs.sub(upc)`: yosys moves the `upc` register into the block RAM's address register (`memory_dff`: "merged address FF"), so the RegFile read stays cycle-for-cycle what Bluesim runs. 114 rather than 128: the data bits `mkKl1Pu` never reads are not kept (every one of the 64 bits is 1 in some held word, so these are bits the PU does not decode, not dropped words) |
| decode entries `sdec` (HELD start / immediate / nano, `setup.py` forms) | 512 x 75 | 2 | read into the register `d` (output register merged) |
| `stags` (word-scoped tags) | 512 x 192 | 2 | into `tg` (output register merged) |
| A stage `anext` (OURS) | 1024 x 33 | 1 | address register merged |
| tag table `tgt` (HELD), two copies | 512 x 8 | 0 | addressed from a cell's tag in the same cycle: LUT ROM |

No wrapper Verilog was needed for the held stores: `bsv/RegFileLoad.v`
(the bsc RegFileLoad with a default image yosys can read) is used as is.

### What does not fit, and why

- **The data memory cannot be block RAM behind today's `PuMem`.**
  `PuMem.read` is an ActionValue that answers in the cycle it is called,
  with an address computed in that cycle; a DP16KD read is registered.
  Only distributed RAM can answer that way, and the ECP5 85F has 10,455
  RAM-capable slices' worth of LUT RAM: 256 cells place, 4,096 do not.
  The brief's "data memory in BRAM" therefore waits for the split-phase
  memory unit (F5 second milestone, another agent); the 256-cell top
  exists only to get a placed design and an Fmax.
- **What block RAM is left for a test memory once the unit lands:** 208 -
  119 = 89 DP16KD. A cell is 43 bits in the bench (`PV`: 3-bit kind, 8-bit
  tag, 32-bit value); 41 bits are enough on the board (40 bits and a
  "never written" bit). In the 2K x 9 shape, five blocks hold 2,048 cells
  of 45 bits: 17 such groups = 85 blocks = **34,816 cells**, plus a page map
  for the 32-bit addresses.
- **That is less than the start image.** `f4_count`'s start (instruction 0
  of ipl:boot/0) has 42,044 cells in 28 pages of 4,096 (1,044 pages of 64
  cells; 283 of 256). A board stretch from instruction 0 out of block RAM
  alone therefore needs either the SDRAM or a start image cut to the cells
  the stretch touches (ref/pu can list them), with a loud stop on any other
  cell. That cut is the first item of stage 2.

## Stage 4: the whole boot on the board, with sizes

Measured on `ref/pu`'s checkpoint at 200,200,000 (the last before the
idle stop at `Shell>> `): **5,901,333 cells**, in 1,460 pages of 4,096
cells, addresses 0x10 to 0x1_0000_003a; 5,870,029 of them in the heap,
0xe0000000-0xe059924c, contiguous but for 128 holes; the other 31,304 in
small regions (from 0x0, 0x30000000, 0xa0000000, 0xf2000000, 0xf3000000,
and one cell at 0x1_0000_0000, above the 32 bits `PuMem`'s address carries: in ref/pu's memory, not looked into here). Tags reach 60, so a tag fits
6 bits and an 8-bit tag field has room for "never written".

| Piece | Size | Where on the board |
|---|---|---|
| WCS, decode, stags, anext | 119 DP16KD (2.0 Mbit) | block RAM, as fitted above |
| PU + S stage logic | 44K LUT4, 9.6K FF | 53% / 11% of the chip |
| Data memory, packed 40 bits a cell | 1,460 pages x 4,096 x 5 B = 29.9 MB (the heap alone 5,870,157 x 5 B = 29.3 MB) | SDRAM (32 MB = 33.5 MB decimal): fits, about 3.6 MB to spare, only packed (two cells in five 16-bit words) |
| Data memory, 48 bits a cell (3 SDRAM words) | 35.9 MB | does not fit |
| Data memory, 64 bits a cell (as the Bluesim store) | 47.8 MB | does not fit |
| Page map | 1,460 pages of 4,096 cells used; the SDRAM holds 1,638 such pages packed, so 11-bit slot numbers. A flat map of the 2^20 page numbers is too big; two levels (the address's top byte picks one of the seven regions, then that region's own table) need about 1,460 x 11 bits | block RAM, 1-2 DP16KD |
| A cache in front of the SDRAM | per block left (89 - 2 for the map) | block RAM |
| FEP | the SD-card emulator (`PimmFepUlx3s.bsv`) reads `pimos:` from the card | the card is read-only by the board rules: whatever the boot writes through the FEP (append_open 203's file, the console log) must be kept in SDRAM or block RAM, not on the card |

Time: every microinstruction takes `mkKl1Pu`'s Fetch, Ph1, Ph2, Seq and
Commit and one cycle for the result to come back through the machine
loop (6 clocks), and every instruction the S stage's 5-7 more (DERIVED
from the rule state machine, not measured on a clock). The boot's
1,094,520,003 microinstructions and 200,226,415 instructions are then
about 8.0 G clocks: **about 5.3 minutes at 25 MHz**, before the SDRAM's
wait states (a miss costs about 10 clocks at 25 MHz), against 38 minutes
in Bluesim.

What blocks the whole boot on the board, in order:
1. The split-phase memory unit (`PuMem` with a request and a response),
   so that the data memory can be block RAM, a cache, or the SDRAM
   (F5 second milestone, in progress elsewhere).
2. The devices answering on the board: today they are Python at the idle
   goal (`f5_machine.py` with `f4_count`); on the board they are the
   SD-card FEP emulator plus a writable store for what the boot writes.
3. The SDRAM layout above (packed 40-bit cells, a page map) behind the
   memory unit; the existing controller (`PimSdramStore.bsv`, the
   flute-lx50 SDRAM controller) at 25 MHz.
4. Loading the start image (42,044 cells) into SDRAM over the UART:
   about 210 KB packed, 20 s at 115,200 baud.

## Open, for the owner

- Whether a board stretch from instruction 0 may run from a start image
  cut to the cells that stretch touches (block RAM only, no SDRAM), or
  should wait for the SDRAM path.
