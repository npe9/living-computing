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

The rest of C22-6751 p.17's closed functions, and `**`, checked by
`tests/check_fortran_lib_math.py` (2026-12-24; run on the emulator, not yet
on the Bluespec model). CHITRAN calls none of them:

| fragment | entries | basis | oracle and measured worst |
|---|---|---|---|
| `exp.strap` | EXP; EXCAL, the kernel with its range closed, for the two below | kernel: C22-6578 Problem 4.11's code as printed; the rest RECONSTRUCTION | Decimal, bound 8 + 2\|x\| units; .59 of it. Overflow: FLIBER; underflow: 0 (CHOSEN) |
| `sincos.strap` | SIN, COS | cosine kernel: C22-6578 Problem 4.9 Method 1 as printed (its store corrected); reduction and sine series RECONSTRUCTION | Decimal, bound 6 units, also beside multiples of pi/2; 1.62 and 2.15. \|x\| >= 2.5E11: FLIBER (CHOSEN) |
| `tanh.strap` | TANH; needs `exp` | RECONSTRUCTION | Decimal, bound 8 units; 1.64 |
| `power.strap` | XPII integer\*\*integer, XPRI real\*\*integer, XPRR real\*\*real; XPRR needs `alog` and `exp`. Two argument words, return `B,2.0($15)` | RECONSTRUCTION, **names CHOSEN** | XPII bit for bit; XPRI 2(\|J\|+1) units; XPRR also against NECKLACE's printed R (11 of 11) and SP HT cells (46 of 46) |

**No closed helper for integer division, MOD, or integer multiplication.**
C22-6751 p.15 Fig. 2 makes MOD, AMOD, INT, IFIX, FLOAT, SIGN, DIM, MAX, MIN,
ABS and SQRT open functions, and p.24 has the generated code itself hold the
double-precision operations for an integer product. `power.strap`'s XPII
holds a checked in-line form of that product:
`L(U),I / D*(U),J / SHFL,38 / E-I(U),38` (magnitude modulo 2**38).

**A fragment's `DD(BU,...)` words need a CNOP before them** if code precedes
them: `DD(N)` is put on a full word by the assembler, `DD(BU,64)` is not.

## The job's beginning and ends (R3b, R3e)

Checked by `tests/check_fortran_iocs_job.py` behind a SCAFFOLD MCP (2026-12-24;
run on the emulator, not yet on the Bluespec model, and not under MCP).

| fragment | what |
|---|---|
| `init.strap` | FISIP, **a stand-in** for the initializing routine every main program calls first (C22-6751 p.23). FORTRAN's mask is not held: it stores MCP's own (bit 21, IF, alone) and a zero refill in `$X15`, so it changes nothing. `FIMSK` is the word to replace. |
| `stop.strap` | FIRET (RETURN in a main program: close files, `$EOJ`), FISTP (STOP: close files, `$ABEOJ`; FLIBER in a real deck), FIEOF (no card left: BI-CHI's last line, then FIRET). PAUSE is `B,$MCP / ,$HOLD` in line; END is no code. |

`tests/check_fortran_lib_missing.py` (host only) holds what the printed runs pin
about routines nobody has: LASL's splines and NWL's GRF.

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
a scale factor on input or a negative one under E, any other FORMAT letter.

**The printed forms are CHITRAN's, not p.11's examples.** p.11 prints
`-0.9321E 03`; the 7030 printed `.20400000E+02`. The conventions are:
- E rounds;
- F prints `0.305` but `-.5953`;
- zero prints `.00000000E 00` under E and `0.` under F7.0.

Four more came from NECKLACE, BI-CHI and Kolmogorov (2026-12-24,
`tests/check_fortran_iocs_forms.py`, every record of the three; run on the
emulator, not yet on the Bluespec model):
- P, the scale factor, as C22-6751 p.12 and NECKLACE's 1P8E14.6;
- a minus zero prints its sign (`-.000000E 00`, `-.000000`);
- F drops the 0 before the point when w has no column for it (F14.13);
- a blank E or F input field is a minus zero at NWL, a plus zero at LASL:
  `iocs_in.strap`'s IOBLZ, bit 0 (1, NWL's, by default).

**Input rounds to the nearest word** (2026-12-24): that makes CHITRAN's test 4
frequencies 40 of 40 as printed (they were 36).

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

## IOCS: binary disk as a pseudo tape (R3d item 3, `iocs_bin`)

Plan: `fortran_bss_plan.md` "R3d item 3", where the layout, the calls, the
file table and the one-buffer rule were written down as CHOSEN before
coding. The source, C22-6751 printed pp.14 and 24-27 (read in the page
images), gives the statements' meaning but no record layout.

| file | what | checked by |
|---|---|---|
| `iocs_bin.strap` | `IOBWS` / `IOBWI` / `IOBWE` (WRITE (u) list), `IOBRS` / `IOBRI` / `IOBRE` (READ (u) list, the rest of a record spaced over), `IOREW` (REWIND u: the file's first arc), `IOEFL` and `IOBSP` (END FILE u, BACKSPACE u, since 2026-12-24). One R3a call per list item. | `tests/check_fortran_iocs_bin.py` |

The loading deck defines two more things for it:
- FIOTAB, the disk IODs: unit, first arc, arcs reserved, and the file's
  position and end of data;
- FIODSK, which reads or writes one 512-word arc. Here it is a memory
  image; step 3 puts the model's disk under it.

**The layout (CHOSEN).** A record is a run of segments. Each segment is a
control word and its words, all in one arc, and a record goes on into the
next arc. The control word holds three fields: value = the segment's
words; count = 1 first, 2 last, 4 pseudo tape mark (END FILE); refill =
the previous segment's words, for BACKSPACE.

**What fails loud** (FLIBER):
- writing past the reserved arcs (p.26);
- a READ at or past the end of the data;
- a list longer than its record;
- a READ or WRITE of a unit with no disk IOD. A REWIND of one goes to the
  deck's `FIOREW` (since item 4's second slice): `REWIND TAPE` is
  `iocs_tape`'s IOTREW, and this check's deck points FIOREW at IOERR, so
  its REWIND 99 still fails loud.

END FILE and BACKSPACE of a unit with no disk IOD go to the deck's `FIOEFL` and
`FIOBSP`, as REWIND goes to `FIOREW`. BACKSPACE at the file's start, and a READ
that meets the mark, fail loud.

**The oracle.** CHITRAN's binary sequence is replayed, with READ(10) and
WRITE(12) alternating as in CHI. Checked on the model:
- tests 4 and 8's MEAN / SD lines and RANGE lines, printed as
  transcribed;
- the pooled FREQUENCY column, counted on the model from the words
  READ(12) brought back. Test 8 matches 40 of 40.
- every word read back, bit for bit;
- the image, parsed as the layout;
- synthetic records across arcs, and each fail-loud case once.

10.05M model steps.

**FINDING, settled 2026-12-24:** test 4's pooled column differed in rows 12-13
and 36-37 until `iocs_in.strap` rounded its input to the nearest word; now all
40 cells are as printed. So `decks/fortran/README.md`'s "fingerprint of 7030
floating point" was the input conversion's rounding. (On the emulator; not yet
re-run on the Bluespec model.)

**Injections, OBSERVED 2026-12-03** (B1-B9, every one caught; the failure
sets are in the test's header). They are:
- B1, no arc read at a statement's start;
- B2, the first table entry always;
- B3, no control word at an arc crossing;
- B4, no reserved-arcs check (the record spills into unit 15's arc);
- B5, no space-over;
- B6, no refill field;
- B7, no write-back at a WRITE's end;
- B8, no end-of-data check;
- B9, REWIND keeps the refill count.

**Next (step 3, not built):** the model's disk (`io_disk_image`,
`decks/io_disk*.strap`) under FIODSK, one arc per channel command. The
first arcs come from MCP's `$CHEX` with item 4.

## IOCS: the decimal tape through MCP (R3d item 4, `iocs_tape`)

Plan: `fortran_bss_plan.md` "R3d item 4" (readings, CHOSEN rules, and the
first slice BUILT, with what was MEASURED). Under MCP from the post-IPL
image, CHITRAN's `5D IOD,TAPE,,,,EVEN,,SAVE` and its REEL card go through
IBM's own job control. Then `READ(TAPE,100) IDENT` and the run-time FORMAT
read of sample 1 go through MCP's `$CHEX`, `$RD` and `$WAIT`.

| file | what | checked by |
|---|---|---|
| `iocs_tape.strap` | `IOTGET`, the deck's FIOGET for a decimal tape unit: it finds the unit in FIOREF, gives `$CHEX` with IOCS's table of exits (IOTOE: four `$RET`s, Fig. 4) on the first operation, then `$RD` and `$WAIT`. It judges the status after the wait (EOP alone, else FLIBER) and turns the record's 80 BCD frames into IOCS's A8 record. `IOTREW`, the deck's FIOREW for a decimal tape: `$CHEX` if first, then `$REW` (C22-6678-1 p.45), no `$WAIT`. | `tests/check_fortran_iocs_tape.py` |
| `iocs_scr.strap` | `IOSGET`, the deck's FIOGET when it has a system reader: for unit 0 (a READ with no unit, C22-6751 p.13) MCP's `$SCR` of one card (C22-6678-1 pp.19-20, the shape of MCP's own YTCSR, listing p.384), then the 80 twelve-bit columns become A8 through IOSTAB (C22-6678-1 Appendix F's punches with `strap2/a8.py`'s codes, generated from `strap/cards.py` and checked against it). Other units go to the deck's `FIOGTT` (IOTGET). The end return and a punch not in Appendix F fail loud. **RUN** since 2026-12-04: CHITRAN's `READ 400,FORM` and `READ 100` through it, in a job MCP's input program started (see below). | `tests/check_fortran_iocs_tape.py` |

Since 2026-12-24, behind a SCAFFOLD MCP only (`tests/check_fortran_iocs_units.py`,
on the emulator), not under MCP and not yet on the Bluespec model:
- `iocs_tape.strap` also has IOTPUT (WRITE (u,f), `$W`), IOTEFL (`$WEF`), IOTBSP
  (`$BSP`) and IOTCLS (the job's end: a tape mark on each decimal tape whose last
  activity was a WRITE);
- `iocs_unit.strap`: IOUGET and IOUPUT, the deck's FIOGET and FIOPUT, choose the
  device by the unit's value: 0 the reader or `$SPR`, 1.0 `$SPU` (PUNCH f), a
  pseudo-IOD in the deck's FIOPSD, else a decimal tape;
- `iocs_scr.strap`'s end return goes to the deck's FIOEOF (`stop.strap`'s FIEOF).

A deck that links everything defines: FIOPUT B,IOUPUT; FIOGET B,IOUGET; FIOGTT
B,IOTGET; FIOREW B,IOTREW; FIOEFL B,IOTEFL; FIOBSP B,IOTBSP; FIOCLS B,IOTCLS;
FIOEOF B,FIEOF; FLIBER B,FISTP; FIODSK; and the tables FIOTAB (disk), FIOREF
(decimal tape), FIOPSD (pseudo-IODs). `check_fortran_iocs_units.py` is the example.

REWIND u (C22-6751 p.14) is one entry, `iocs_bin`'s `IOREW`, chosen at run
time: a disk IOD is rewound in FIOTAB; any other unit goes to the deck's
hook `FIOREW`, IOTREW for a deck with a decimal tape, IOERR for one
without. The check replays CHITRAN line 72's `REWIND TAPE` after sample
1, then reads sample 1 again: the same IDENT and the same 150 words. MCP's
calls after the rewind are `REW`, IOTOE's signal-exit `$RET` (the CS,
"$REW completed"), then the records again.

The loading deck's table, CHOSEN: `FIOREF` is the count n.0, then two
words per decimal tape IOD:
- the unit, as a FORTRAN integer;
- its reference number, n.0 (p.25 rule 3, so 5D is 1), with bit 63 set
  once `$CHEX` has been given.

SCAFFOLD:
- the read count is 8 words, because the model's tape has no gaps;
- the rewind's channel signal comes from the bench (the model's REWIND
  sends none), at IOTREW's return from `$REW`;
- the go job's trap log is lengthened to 200 traps in this test's
  assembly;
- the IOD and REEL cards are on TWS;
- IOCS sits at 150000, entered from *MAIN*; the bench parks it outside PP
  memory and the go job's stub moves it there as the BSS processor is
  entered, after stage 3's PP clear (which reaches the LIM card's 214513);
- with `R3D4_READER=0`, the old seam, NOBS, FORM and TAPE are planted;
  in the default seam nothing a card carries is planted, but the unit-10
  leg (line 45's WRITE(10), line 116's READ(10)) is not replayed: NOBS is
  sample 1's word as its card was read (no disk IOD in this job's FIOTAB).

FORM and TAPE come through the system reader (`IOSGET`, MCP's `$SCR`)
since 2026-12-04 (plan: "R3d item 4, the system reader, steps 2-3 with
per-unit reels: DONE").  The job is started from the reader by MCP's own
input program (deck JOB `CHITRAN`, TYPE, FORM, the control card); its
spool lines make one of BSS's `$SPR` lines (the eleventh the stub counts,
measured) a `$W` to the OUTPT reel.  Each
tape unit can have its own reel (an owner decision, 2026-12-04;
`bsv/StretchIO.bsv` "THE REELS"), so OUTPT (the common reel) and tape 4156
(unit 2's own reel) are two reels.  The go job's stub passes MCP-level
calls and the channel interruptions to MCP and returns to the BSS
processor only from ARET1 (p.201 l.54); the `$W` is held, OUTPT readied,
the print record written (152 words), and CHITRAN's two READs take their
cards through `$SCR` before the tape reads.

Since step 4 (2026-12-04, plan: "the system reader, step 4") ALL six of
CHITRAN's data cards come through `$SCR`: FORM, the control card, POOLID,
the pool card (READ 101 under `(5X,15I5/((16I5)))`, NOINTP = 1) and both
samples' control cards (the DO 200 loop, lines 41-45), so NOBS = 150 is
read from sample 1's card (line 43).  The reader keeps its 32 words; the
operator refills it with two cards at each of the spooler's three waits
(224526.00), each after MCP types SERVICE THE CARD READER.

Not planted since 2026-12-03: SMAXUB.  The go job now runs its stage 2,
and IBM's YLIMC (MCP listing p.272 l.45) writes it from the PC area's LIM
card (plan: "R3d item 4, third slice").

CHOSEN: the reel number 04156, because the printed `REEL,PUL` is a scratch
reel to MCP. The injections OBSERVED are in the test's header.
