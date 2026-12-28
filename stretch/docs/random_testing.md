# Random differential testing of the CPU

Net 2 of phase 2 in `completion_plan.md`. Written 2026-12-28, on `bsv/` and `emu/` as at 6814be70.

`tests/fuzz_cpu.py` makes random programs without input-output, runs each on the Bluespec model
and on the emulator following the manual, and at the halt compares **all of storage, words 0-31
(indicators included), the instruction counter and the enabled state**. The emulator was written
to follow the model: agreement is not proof, and each difference below was settled in the page
image of the Reference Manual (22-6530-2, printed page numbers).

    python3 tests/fuzz_cpu.py --build                      # about 18 minutes, one bsc
    python3 tests/fuzz_cpu.py --seed 1 --count 1000        # of every stage
    python3 tests/fuzz_cpu.py --show 20:prot:123           # one program again
    python3 tests/fuzz_cpu.py --reduce 20:prot:123 --deck out.strap
    python3 tests/fuzz_plant.py --work DIR --build ; python3 tests/fuzz_plant.py --work DIR

A name is SEED:STAGE:NUMBER and gives the same program as long as `fuzz_gen.py` is not changed.
Not registered in `run_tests.sh`.

## How it works

- **One build.** `tests/fuzz/StretchFuzzTb.bsv`, compiled outside `bsv/` into `tests/build-fuzz/`
  (not in git). `fuzz_model.cpp` resets the simulator once and forks it for each program, so none
  inherits a state, and reads the storage arrays directly, so a store that went astray is seen.
- **The emulator** is `emu/src` itself, driven in one process by `tests/fuzz/emu`.
- **Every program ends**: branches go forward, but for a COUNT AND BRANCH on a small count; caps
  stop the rest, and a run that both machines were stopped in is counted ("neither ended").
- **The verdict.** A difference is run against a copy of the emulator with the KNOWN faults put in
  (`KNOWN` in `fuzz_cpu.py`), then again on the model with one look-ahead level instead of four
  (`disableLookahead`, the console's keys F52-F55): if it goes, what ran ahead was not kept apart.
  What is left is NEW, is reduced, and makes the exit status 1.
- **When a fault is fixed**, take its entry out of `KNOWN`. "known fault not seen" counts programs in
  which the model agrees with the manual and the entry does not.

## What was run

Seed 20, 8,000 programs of each stage, 128,000 in 357 s: **358 programs a second** on 4 cores (model and three
emulator runs, generating and comparing included). **No unexplained difference.** Seeds 1 to 13 ran about 400,000 more
on earlier drafts of the generator; the differences below come from all of them.

| stage | what | known (R, 7-9) | late (1, 2, known) | digit > 9 | 3-6 | neither ended | skipped | NEW | programs/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fp | all 29 floating-point operations, normalized and not, sign modifiers, noisy mode | 136 | 0 | 0 | 0 | 13 | 0 | 0 | 554 |
| vfl | binary VFL, all 24 operations | 98 | 0 | 0 | 1 | 2 | 0 | 0 | 488 |
| dec | decimal VFL | 199 | 0 | 268 | 0 | 4 | 0 | 0 | 461 |
| conn | C, CM, CT, all 16 connectives | 113 | 0 | 0 | 0 | 8 | 0 | 0 | 524 |
| index | direct and immediate index arithmetic, LVE, SVA, RNX, R, RCZ, Z | 554 | 0 | 0 | 0 | 15 | 0 | 0 | 583 |
| prog | progressive indexing, all six codes | 41 | 0 | 45 | 1 | 1 | 0 | 0 | 499 |
| branch | B, BR, BI, CB, CBR, BB, SIC | 38 | 0 | 0 | 1 | 163 | 2 | 0 | 314 |
| xmit | T and SWAP, overlaps, backward | 85 | 0 | 0 | 0 | 303 | 733 | 0 | 419 |
| ex | EX, EXIC of any of the above | 196 | 1 | 5 | 0 | 17 | 18 | 0 | 334 |
| sic | SIC with each branch | 39 | 0 | 0 | 0 | 36 | 0 | 0 | 486 |
| addr | uninstalled and special words, table | 152 | 9 | 40 | 0 | 31 | 20 | 0 | 336 |
| prot | protected areas, IF, DF, DS, table | 147 | 17 | 45 | 0 | 363 | 15 | 0 | 180 |
| intr | enabled, a table, random masks | 152 | 21 | 49 | 0 | 46 | 24 | 0 | 311 |
| mix | everything | 144 | 19 | 49 | 0 | 130 | 19 | 0 | 256 |
| hazard | everything on three words and three index registers | 171 | 4 | 46 | 1 | 53 | 17 | 0 | 272 |
| recov | index instructions behind an interrupting operation | 370 | 41 | 26 | 1 | 49 | 0 | 0 | 326 |
| all | 128000 programs | 2635 | 112 | 573 | 5 | 1234 | 848 | 0 | 358 |

Coverage of that run (`fuzz_gen.coverage`): every operation, those with an immediate or progressive form in it as well,
at least 33 times (the rarest: SIC with one given indicator branch); binary VFL and connectives with all 8 byte sizes, 64
lengths and 128 offsets at least 261 times each, decimal at least 31 times. Data are weighted to the edges:
exponents near each other and near 1023, flags, zero and one-bit fractions, noisy mode, counts of 0 to 5.

## The differences

Decks are in `tests/fuzz/decks/`. Each holds the listing and both results in its header, and was
checked by assembling it and running it on both machines in the tester's own benches. `emu/run_deck.py` runs them;
`tests/run_program.sh` takes the same format and was not tried.

### New: the model is wrong

**1. KC and LVE count as stores, so an interruption comes one instruction late.**
`late_kc`: `KMG 1027.0` (raises TF, masked on); `KC,$X3,1030.0`. `late_lve`: the same with L and LVE.

| | counter SIC stored | indicators |
|---|---|---|
| model | 769.32, the KC executed | XH on |
| emulator | 769.0 | XH off |

Page 48: "interruption at the end of the operation during which the indicator is turned on ... before
execution of the next instruction." Cause: `isIboxStore` (`StretchIBox.bsv:800`) takes every
direct index code with its high bit on for a store; KC (11001) and LVE (11011) have it. So `rl_int_recover`
gives up ("an I-box store ran ahead"). KV is right. Seen after each of the eight floating-point
operations tried; not after VFL L, +, * and K.

**2. An EX or EXIC just before the interrupting operation: late again, and a store is made.**
`late_after_exic`: `EXIC` of a `K`; `L 1027.0` (raises TF); `ST 1042.0`. Model: counter 770.0,
the ST executed. Emulator: 769.32. Page 48, as above. The model reports "an indicator rose
outside the level's completion": the subject's own result indicators are taken for a foreign one
(`otherSeq`, `StretchCore.bsv:2121`). NEXT.md item 8 calls that guard unreached; this reaches it.

**3. AD stays on from the wrong side of a guessed branch.**
`wrong_path_ad`: `CT1100`; `BZRN,770.0` (taken); `LX,$X3,106000.0` (skipped). Model: AD on.
Emulator: off. Pages 21 and 45 (item 16): AD is for an instruction "just attempted"; this one never was. The
interruption it causes is false, since AD is always masked on. A `CB` to an invalid address does it too; SX, LVE
and B do not. Cause: `undoAdvance` (`StretchCore.bsv:2060`) gives back only the index indicators.

**4. An operation that fetches word 11 gets the index indicators of a LATER instruction.**
`fetch_indicators`: `L(BU,64,8),11.0`; `V+I,$X3,2.32`. Model: XVGZ of the V+I is in the accumulator
(right half ...1040). Emulator: ...0040. Page 37: "its contents at the start of execution of that instruction are
obtained." No interruption is needed. The hazard test looks at index instructions that read an E-box
register (`eboxRegister`), not at the reverse.

**5. The model hangs in a TRANSMIT from 31 to 32.**
`hang_ti_31_32`: interruptions enabled; `L 1027.0`; `TI, 31.0, 32.0` of 2 words. Model: never ends. Emulator:
words 32 and 33 = word 31. Page 30: each word's addresses are the last ones plus one, so the second word is
the one just stored. It needs the enabled system, two words or more, and a floating-point or
crossing VFL operation directly before; one NOP between and it ends. 32 to 33 and 1040 to 1041 end too. Probable
cause, not proven: `xmitWaitsHeld` (`StretchCore.bsv:1843`) waits for a store level that is not at the head.

**6. A zero exponent loses its minus sign.**
`minus_zero_srd`: SRD(U), accumulator `0018...0`: model stores `0008...0`, emulator `0018...0`.
Page 96: the contents "after rounding" are stored, and rounding changes the fraction only.
`minus_zero_add`: `+(N)` of `0010...0` and an XFN number: model `0000...0`, emulator `0010...0`. Page 87:
the result "is the operand in the N range"; page 82: a zero fraction is not normalized. The same in M+, +MG, M+MG, D+, D+MG, *+.
All 29 operations were tried against ten operands each way: no other differs. Compare case 13 of `model_vs_manual.md` (SRT).
No page speaks of a minus zero exponent by name.

### New: the emulator is wrong, the model right

**7. Decimal M+, M+MG, M+1 with byte size 1 lose the digits past the 32nd.**
`emu_byte_size_1`: M+1(DU,64,1) on `f000...0`: model `f000...1`, emulator `0000...1`. Page 62: the
accumulator operand is lengthened "by the addition of high-order zeros"; the storage digits stay.

**8. An interruption table that is not in storage is executed as zeros, `BE,0`.**
`emu_table_uninstalled`: IA = 150000; an EX raises AD while disabled. Model: no operation, halts, disabled. Emulator:
enables the system and is interrupted for ever. Page 45 item 16: the "location of the instruction next due for
execution" is not provided: AD, and NO OPERATION.

### New: the page does not decide

**9. Decimal M+1 to a signed field with no digit** (length not above the byte size).
`dec_one_no_digit`: M+1(D,8,8) on 0: model LC on, emulator off (RN can differ too). Pages 59 and 62: LC is "a
decimal carry beyond the leftmost decimal digit of the addressed field"; this field has none. The
model's own binary M+1 leaves LC off.

### Known before

- **R and RCZ do not set the index indicators**: page 23; the model is wrong (`update30.md`). `r_indicators`.
- **An index instruction run ahead raises AD, DS or XF itself, before the older operation raises its indicator**: the
  interruption is one or more instructions late. Page 48; the model is wrong (`completion_plan.md` 1c, NEXT.md item 4).
  `late_ad_ahead`, `late_xf_ahead`. It is silent: the model does not even report a missed recovery.
- **A digit above nine** in K, KF, M+1 and others: no page says (NEXT.md). `digits_above_nine`.
- **Case 10** of `model_vs_manual.md`, met now and then.

Faults the two machines SHARE cannot be seen here. The CPU items of phase 1a (SIC to an uninstalled word, a field that
crosses into one, the second word of an execute subject) never showed, as expected.

## Is it discriminating?

`fuzz_plant.py`, 2026-12-28: 40 faults, one at a time, in scratch copies: 16 in the model (one build, each
switched by an environment variable) and 24 in the emulator. **40 of 40 caught**, 35 of them within 1,100 programs.
The first round, before the stages `hazard` and `recov` and before branches to invalid addresses, caught 37:
it missed M11, M15 and E16, and the generator was extended for them. So 40 of 40 is not an independent score. M15
is caught once in 46,332 programs: the tester is weak on faults one clock wide.

| | fault | programs until caught |
|---|---|---|
| M1 | FP: a noisy normalizing shift leaves the first vacated place zero | 53 (`plant:index:3`; 3 in 320) |
| M2 | FP: XPL misses exponents 64 to 127 | 16 (`plant:recov:0`; 4 in 320) |
| M3 | VFL compare: minus zero is below plus zero | 1074 (`plant:vfl:67`; 1 in 320) |
| M4 | connectives: the left-zeros count of a zero result is 0 | 6 (`plant:prog:0`; 13 in 320) |
| M5 | decimal: a digit sum of ten makes no carry | 30 (`plant:mix:1`; 15 in 320) |
| M6 | VFL: the data flags of a 3-bit sign byte are one place off | 44 (`plant:prot:2`; 7 in 320) |
| M7 | VFL: a minus second index is added | 38 (`plant:prog:2`; 5 in 320) |
| M8 | addresses: a difference below zero is not recomplemented | 24 (`plant:xmit:1`; 3 in 320) |
| M9 | protection: the upper boundary is inside the area | 364 (`plant:prot:22`; 3 in 320) |
| M10 | progressive indexing: V-ICR and V+ICR do not refill at count zero | 38 (`plant:prog:2`; 13 in 320) |
| M11 | recovery: a word changed twice ahead gets back its second-to-last contents | 6144 (`plant:recov:383`; 1 in 320) |
| M12 | index indicators: minus zero is XVLZ | 624 (`plant:recov:38`; 2 in 320) |
| M13 | decimal store: PF does not see the first digit past the field | 1651 (`plant:dec:103`; 1 in 320) |
| M14 | TRANSMIT: a protected SWAP source is not seen | 169 (`plant:ex:10`; 1 in 320) |
| M15 | storage: a read goes ahead of the store made in the same clock | 46332 (`plant:prot:2895`; 1 in 320) |
| M16 | instruction fetch: a store into a prefetched word is not noticed | 3652 (`plant:conn:228`; 1 in 320) |
| E1 | FP add: PSH at 48 or more, not more than 48 | 112 (`plant:recov:6`; 1 in 320) |
| E2 | FP: SRD's rounding one is a place too low | 241 (`plant:fp:15`; 1 in 320) |
| E3 | FP: SLO's exponent is 47 less | 5 (`plant:index:0`; 3 in 320) |
| E4 | FP: SHF right by 96 or more leaves the fraction | 177 (`plant:fp:11`; 1 in 320) |
| E5 | KR sets AE when AH is off | 54 (`plant:prog:3`; 9 in 320) |
| E6 | VFL *: the product stands at offset 19 | 2 (`plant:vfl:0`; 7 in 320) |
| E7 | VFL /: the remainder's sign is plus | 50 (`plant:vfl:3`; 6 in 320) |
| E8 | VFL ST binary: no PF | 18 (`plant:vfl:1`; 8 in 320) |
| E9 | VFL: a crossing field's second word is not stored | 2 (`plant:vfl:0`; 46 in 320) |
| E10 | LCV: PF one digit late | 5529 (`plant:ex:345`; 1 in 320) |
| E11 | connective: a partial high byte takes part whole | 4 (`plant:conn:0`; 44 in 320) |
| E12 | V+CR: indicators after the refill, not before | 98 (`plant:vfl:6`; 2 in 320) |
| E13 | SVA into a half-word instruction keeps one address bit | 379 (`plant:addr:23`; 2 in 320) |
| E14 | RNX does not name the new word in $X0 | 37 (`plant:index:2`; 5 in 320) |
| E15 | CB: V+1/2 adds a whole word | 78 (`plant:mix:4`; 8 in 320) |
| E16 | BB: the bit is set although the branch address is invalid | 1007 (`plant:hazard:62`; 1 in 320) |
| E17 | SIC stores the address of itself, not of the next | 10 (`plant:sic:0`; 34 in 320) |
| E18 | a backward TRANSMIT goes forward | 24 (`plant:xmit:1`; 23 in 320) |
| E19 | SWAP writes one side only | 8 (`plant:xmit:0`; 31 in 320) |
| E20 | EXIC: the counter is stepped by a full word always | 9 (`plant:ex:0`; 21 in 320) |
| E21 | EX: a branch does not set EXE | 9 (`plant:ex:0`; 9 in 320) |
| E22 | an uninstalled FP operand is not AD | 11 (`plant:addr:0`; 3 in 320) |
| E23 | a second interruption indicator is lost with the first | 15 (`plant:hazard:0`; 55 in 320) |
| E24 | an EX in the disabled state permits no interruption at its end | 9 (`plant:ex:0`; 23 in 320) |

## Not covered

- Input-output, the timer, and BEW as a wait. Word 1 is compared without the time clock, and not at all after 3,200 clocks.
- A TRANSMIT of more than 1,000 words: skipped (half a million clocks and more).
- States at a halt only. Programs that neither machine ends (about 1 in 100) are not compared.
- Interruption tests in which a late interruption (above) is expected: a second fault in the same program would be
  taken for it. 23 of that class were reduced and their listings read: all were 1, 2, 3, 8 or the known one
  (of a dozen more only the instructions' names were looked at). To be run again when those are fixed.
- A one-millisecond LVE or EX chain (USA), storage check, clock counts.
- `BZ..Z,$`: both benches call a branch to itself a halt, though one that clears its indicator would go on.

**Hooks that would help**, in `bsv/`, not made: a way to hold the oscillator, so that word 1 can be compared; and a report
when an interruption is due but no recovery is tried, so that the known late class is told apart exactly.
