# `decks/fortran_lib/`: the FORTRAN IV runtime library routines CHITRAN calls

Plan: `docs/reading_notes/fortran_bss_plan.md` R3 (R3a is the calling
convention) and "Next" item N2. Checked by `tests/check_fortran_lib.py`,
which runs all of them on the model in one deck behind a generated driver.

Each file is a **library fragment**: STRAP source with no SLC and no END,
entered by the 7030 FORTRAN convention as ruled in R3a:

- the caller: `CNOP` / `LVI,$15,$+1.0` (or `SIC,$X15`) / `B,TVname` /
  `VF,a1;VF,a2` per argument / `ST(U),result`;
- the callee: reads a1 by `LV,$r,k.0($15)`, leaves a FUNCTION's result in
  `$L`, restores the index registers it changes, returns `B,n.0($15)`;
- on an argument it cannot take it restores its registers and branches to
  `FLIBER`, which the loading deck defines (under MCP, the bad stop).

| routine | CHITRAN's use (deck lines of `ad0646577_chitran.cards`) | basis | oracle |
|---|---|---|---|
| SQRT | T6, T9-T11, CHI's SDEV | **no file**: an open (in-line) function, C22-6751 p.15 Fig. 2; the driver compiles `L(N),x / SRT(N),$L` | Decimal sqrt, 1 unit; CHITRAN's 8 printed STANDARD DEVIATIONs |
| `alog.strap` | T2-T5 | kernel: C22-6578 Problem 4.10's printed code (IBM's 7030 example, not IBM's library), Q corrected; entry/exit RECONSTRUCTION | Decimal ln, 4 units of the larger part; CHITRAN's LN X listings (273 cells) |
| `atan.strap` | T9-T11 | RECONSTRUCTION throughout | host atan, 4 units (no printed value: the run used transformations 1-2) |
| `freq.strap` | TRAN line 293 | RECONSTRUCTION of Phi, with C22-6578 Problem 4.11's printed EXP code as kernel; **not NWL's FREQ** | host Phi, 32 units of 2^-49; Kolmogorov's printed F(J) to 2.5E-6; CHITRAN's THEO FR column |
| `bool.strap` | CHI lines 99-106 | RECONSTRUCTION: `LWF(U)`, because LOAD zeroes the flag bits (Reference Manual printed p.88) | all 64 bits through the caller's `ST(U)`; the printed heading |

Not here: EXP, SIN, COS and TANH (on C22-6751 p.17's list, but CHITRAN does
not call them), the initializing routine (R3b), and IOCS's binary disk and
MCP paths (R3d items 3-4).

## IOCS: formatted output and input (R3d items 1 and 2)

Plan: `fortran_bss_plan.md` "R3d for CHITRAN". IBM's IOCS* (1567 words in
C28 p.17's map) is not held, and neither is its calling sequence, so
everything here is RECONSTRUCTION. It is written to C22-6751 printed
pp.10-13, read in the ink, and to CHITRAN's printed output.

| file | what | checked by |
|---|---|---|
| `iocs_fmt.strap` | The FORMAT scanner: E F I A H X and `/`; `n(...)` groups two deep; the rescan from the last top-level group; p.12's end rule. The record is the 17-word `$SPR` line, its carriage byte translated from p.13's characters to C22-6678-1 p.20's codes. One scanner serves compile-time and run-time FORMATs, all kept as A8 text. | both tests |
| `iocs_out.strap` | `IOWS` / `IOWI` / `IOWE`: PRINT, one R3a call per list item. E, F, I and A are converted by exact powers of ten. | `tests/check_fortran_iocs_out.py` |
| `iocs_in.strap` | `IORS` / `IORI` / `IORE`: READ, the same calls. F, I and E input by p.13's rules (blanks are zeros, 14 digits kept, a punched point overrides d, an exponent by E or sign); A copies the low w characters | `tests/check_fortran_iocs_in.py` |

**The calls are CHOSEN**, one per list item, each by the R3a convention.
That way an implied DO's limit can be a variable read earlier in the same
list (READ 101's NOINTP). The deck that loads IOCS defines three things:
- FIOPUT, the printer (here a capture; under MCP, `$SPR`);
- FIOGET, the reader and the tape (here card and tape images);
- FLIBER, the error exit.

Errors fail loud through FLIBER: a field too narrow, an exponent past 99,
P scale factors, any other FORMAT letter.

**The printed forms are CHITRAN's, not p.11's examples.** p.11 prints
`-0.9321E 03`; the 7030 printed `.20400000E+02`. The conventions are:
- E rounds;
- F prints `0.305` but `-.5953`;
- zero prints `.00000000E 00` under E and `0.` under F7.0.

One more convention, measured on the output: **a zero decimal exponent
prints with the sign of the binary exponent** (INFERENCE). That is `+00`
for |x| >= 1/2 and `-00` below, and all 9 such cells agree. The scaling
CHOSEN in `iocs_out.strap` produces it.

**Model steps.**
- Output: the suite run takes 13.4M steps; `--full` takes 27.7M steps for
  all 350 lines. The 65A1 bar charts dominate, at about 1500 steps per
  list item.
- Input: 1.9M steps.
**Injections, OBSERVED 2026-12-02** (`check_fortran_iocs_out.py --sub`, a
temporary copy; the fragments on disk untouched). Every one is caught.
"Findings" counts the independent fields that differ, 32 when nothing is
wrong in the suite's line set:
- O1, E without the rounding 1/2: 6 FAILs. These are the pinned-findings
  check (419 findings, every E15.8 observation `.20399999E+02`), the CARRY
  and power-of-ten synthetics, and the three after-error prints.
- O2, the E exponent sign always `+`: 2 FAILs, 41 findings. The 9 `E-00`
  and `E-01` cells (`.31952035E-00`, `.73316853E-01`) and the synthetic
  `.10000000E-00`.
- O3, F gives a negative below 1 its `0`: 2 FAILs, 34 findings. Lines 153-154
  (`-.5953`, `-.1203`) and the synthetic `-.00`.
- O4, no `$SPR` Double translation for carriage `0`: 62 FAILs, the literal
  text of every line printed with a `0` carriage.
- O5, the rescan from the FORMAT's start, not the last group: 5 FAILs.
  FIOPUT is called 223 times, there are the synthetic group/rescan records,
  and the next print is wrong too. CHITRAN's own output never rescans
  under PRINT.
- O6, no field-width check: 1 FAIL, FLIBER reached 2 times, not 3. This is
  F3.1 of 123.45.
- O7, I rounds instead of truncating: 5 FAILs, the synthetic -47.6 to -48
  and -0.7 to 1, and the after-error prints. CHITRAN prints no fractional
  value under I.

Input injections (I1-I6) and their observed sets: `check_fortran_iocs_in.py`'s
header.
