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
not call them), the initializing routine (R3b) and IOCS (R3d).
