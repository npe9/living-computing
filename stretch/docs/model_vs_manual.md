# Where the Bluespec model and the Reference Manual disagree

**2026-12-25: of cases 1 to 13 every one but 10 is fixed**, in `bsv/StretchFP.bsv`,
`bsv/StretchExecute.bsv` and the emulator's default, and their decks are in
`tests/run_tests.sh`. Cases 14 to 19 came with the recreations; 14, 16 and 17 were fixed 2026-12-28, the others are open. A section marked FIXED describes the model as it was.
Settled on the way:

- **PSH in ADD TO MEMORY** (case 2) follows p.89's own sentence: an N and an
  XFN operand must also be more than 48 apart. ADD, ADD DOUBLE and COMPARE
  follow p.87, which does not ask that.
- **LC from D/(U)** was also wrong when the 49-bit remainder had leading zeros.
  Figure 30 example 3 prints -2.000 with L. `decks/fp_div_double_lost_bit.strap`.
  A NORMALIZED division never sets LC (case 11).

The specification for the fixes. Written 2026-12-24 by the diagnostics
stream; `bsv/` was not changed. **IBM's own code decides cases 1, 12, 13, 14, 16 and 17**, all
against the model (14 to 17, and 19, were added 2026-12-25). The list began as the "Manual and model"
table of `emu/README.md`, which had been read mostly in OCR text. Every
passage below was read in the PAGE IMAGE of 22-6530-2 (PDF page = printed
page + 3).

Each case says what the page says, what the model does and where, what IBM's
own code expects if any code held here reaches the case, and which deck
decides it. The decks are `decks/mvm_*.strap`: hand-written, expected values
worked from the page, **failing on the model until its case is
fixed, and registered in `tests/run_tests.sh` with the fix**.

"Observed" results are the functional emulator's: its default follows the
Bluespec by construction, `--manual` follows the page. **No deck here has been
run on the Bluespec model itself**; what is said of the model is read from the
cited lines.

| # | case | decided by | verdict |
|---|---|---|---|
| 1 | KR/KMGR leave AH on when the accumulator is low | page AND IBM's F202G7 | **fixed 2026-12-25** |
| 2 | PSH with an N and an XFN operand, in ADD and COMPARE | page | **fixed 2026-12-25** |
| 3 | an underflowed product is normalized | page, twice | **fixed 2026-12-25** |
| 4 | the D/(N) remainder is normalized one place at most | page and its Figure 30 | **fixed 2026-12-25** |
| 5 | a protected TRANSMIT source; DF in SWAP | page | **fixed 2026-12-25** |
| 6 | a protected level of LVE | page | **fixed 2026-12-25** |
| 7 | DF at a progressive index's refill | page, twice | **fixed 2026-12-25** |
| 8 | the next instruction protected (IF masked on) | page | **fixed 2026-12-25** |
| 9 | an uninstalled operand of index, R/RCZ, BB, T | page AND IBM's KA UA1 | **fixed 2026-12-25** |
| 10 | normalized single-precision sum, high 48 bits zero | page, against one remark in C22-6578 | the text is clear; the witnesses are not |
| 11 | LC from a dropped 49th remainder bit, normalized D/ | p.101 and Figure 30, against p.99 (the owner's choice) | **fixed 2026-12-25** |
| 12 | M+ of two operands with the same flagged exponent | page AND IBM's F204A9 | **fixed 2026-12-25** |
| 13 | SRT of a number whose exponent is minus zero | IBM's random root test; no page says | **fixed 2026-12-25** |
| 14 | Unit Ready is lost when a WRITE or READ adopts its control word | page AND IBM's SSIP | **fixed 2026-12-28** |
| 15 | a branch to an address below 32 | the page and IBM's SSIP disagree | OPEN |
| 16 | where a chained INITIAL PROGRAM LOAD starts | page AND IBM's JA UC1A | **fixed 2026-12-28** |
| 17 | a console WRITE goes on past its END code | page AND IBM's JA UC1A | **fixed 2026-12-28** |
| 18 | an exchange program check seen while disabled | the page and IBM's KA UA1 disagree | OPEN |
| 19 | tape has no blocks: READ, SPACE BLOCK, BACKSPACE BLOCK, ERASE LONG GAP | page AND IBM's KA UA1 | build it, or keep the stand-ins |

The command lines are run from `stretch/emu`; on the model, replace
`./run_deck.py` by `../tests/run_program.sh`. `W4300` is the result word at
octal 4300, and so on; each deck's header says what each one is.

## 1. COMPARE FOR RANGE and the AH indicator -- FIXED

**Page.** p.91: "Accumulator Equal (AE). This indicator is set to one if the
accumulator operand is low when compared with the addressed operand", AL "is
not changed". p.92, top of the left column: "Accumulator High (AH). This
indicator remains one if the accumulator operand is equal or high ... This
indicator is set to zero when the accumulator operand is low". KMGR's
indicators "are set as in COMPARE FOR RANGE" (p.92).

**Model.** `StretchExecute.bsv`, the `fpop_K, fpop_KMG, fpop_KR, fpop_KMGR`
arm: AE := low; "AL and AH are NOT changed". The comment cites p.91 only; the
AH paragraph is over the page.

**IBM's code decides it.** `jb_af1c` F202G7 (PDF p.44, 012022.40-012026.00)
turns AH on, makes the accumulator low (FK22, N range, against FK23, XFP), and
takes the error exit if AE is off **and if AH is still on**: `BZAE,SERS` then
`BAH,SERS`. Transcribed bit-exact in `decks/fp_compare_f202g1_10.strap`.
Observed: `--manual` reaches PASS; the default stops at SERS from the BAH.

    ./run_deck.py ../decks/fp_compare_f202g1_10.strap FpCmpG1 "PC=10301"
    ./run_deck.py ../decks/mvm_kr_ah.strap Mvm W4300:0o4300=4 W4301:0o4301=2 W4302:0o4302=2 W4303:0o4303=1 W4304:0o4304=1 W4305:0o4305=2

Observed by default: W4302 and W4305 are 3 (AE and AH). When the accumulator
is NOT low the page does not say that AE is cleared, only that it is set when
low. The model writes it either way. After a COMPARE that left AH on, AE is
already off, so no ordinary program can tell; the page's wording favours
leaving it alone, and no deck here pins that.

## 2. PREPARATORY SHIFT GREATER THAN 48 with an XFN operand -- FIXED

**Page.** p.87, ADD: "When both operands are values in the N range and the
algebraic difference of the exponents is greater than 48, **or if one operand
is a value in the N range while the other operand is a value in the XFN
range**, this indicator is turned on"; not for XFP with N or XFN, nor for two
of the same flagged range. p.91: COMPARE sets PSH "as in ADD", and KR (p.91)
and KMGR (p.92) likewise. p.89, ADD TO MEMORY, words it "or if one operand is
in the N range while the other operand is a value in the XFN range **and** the
algebraic difference of exponents is greater than 48": an N and an XFN
operand less than 49 apart are ambiguous there. DERIVED: the clause belongs to
both halves of the sentence only in p.89; read ADD by p.87.

**Model.** `StretchFP.bsv` `fpAddPrep`: the flagged-operand branch (`a.ef == 1
|| b.ef == 1`) returns before `r.psh` is set (the assignment is `adiff > 48` in
the unflagged path); `fpAddDoublePrep` has the same shape. The compare arm of
`StretchExecute.bsv` asks for `acc.ef == 0 && opnd.ef == 0`.

**IBM's code** does not decide it. F201D15 has PSH off for XFP with N, as the
page and the model both say. F201D18 and D19 add an N and an XFN operand but
test only the exponent range indicators.

    ./run_deck.py ../decks/mvm_psh_xfn.strap Mvm W4300:0o4300=1 W4301:0o4301=1 W4302:0o4302=0 W4303:0o4303=0 W4304:0o4304=1 W4305:0o4305=0 W4306:0o4306=1

Its operands are 1025 apart, so p.87 and p.89 both ask for PSH. Observed by
default: W4300, W4301, W4304, W4306 are 0. With `--manual` W4304 is still 0:
**the emulator's `--manual` does not have the COMPARE half of this case**
(`exec.rs`, the `K | KMG | KR | KMGR` arm).

## 3. A product whose exponent sum underflows -- FIXED

**Page.** p.92, MULTIPLY: "With underflow, when EF of 1 and ES of 1 are part
of the result exponent, normalization of the result fraction, if specified, is
suppressed in order to prevent occurrence of a double carry." pp.97-98,
MULTIPLY DOUBLE: "If the product exponent, from operands both in the N range,
has EF of 1 and ES of 1, prior to post-normalization, normalization, if
specified, is suppressed. The XPU indicator is turned on ... if the generated
EF is 1 and ES is 0, normalization of the product fraction, if specified,
occurs". So the test is on the exponent SUM, before normalization: a sum of
-1023 is still normalized, and may then underflow.

**Model.** `StretchFP.bsv` `fpMulProd` and `fpMulDoubleProd`: `e` is the sum,
and `fpNormalize96` / `fpNormalize96Wide` are applied whatever it is.

**IBM's code.** No multiply block transcribed here reaches it (the F207-F216
runs never raise the emulator's note).

    ./run_deck.py ../decks/mvm_mul_underflow.strap Mvm W4300:0o4300=0x9611000000000000 W4301:0o4301=1 W4302:0o4302=0x9611000000000000 W4303:0o4303=1 W4304:0o4304=0x7d78000000000000 W4305:0o4305=0 W4306:0o4306=0x8058000000000000 W4307:0o4307=1

Observed by default: W4300 and W4302 are 9678000000000000 (exponent -1203).

## 4. The remainder of a normalized DIVIDE DOUBLE -- FIXED

**Page.** p.99: "In normalized operation, the entire remainder is normalized".
p.100: "When normalized operation is specified, the remainder is normalized
and placed in RM bit positions 0-59"; "Normalization, if specified, occurs. If
the final remainder exponent has a generated EF of 1 and ES of 1, the
remainder underflow indicator (RU) is turned on" (to p.101), so RU follows the
normalization. With a propagated EF of 1 in the quotient "normalization of the
remainder fraction, if specified, is suppressed" and so is RU. Figure 30,
p.101, example 3 (divisor .101, dividend .110011) prints the remainder as
-2.000 with L unnormalized and **-5.100** normalized: three places.

**Model.** `StretchFP.bsv` `fpDiv`: with no quotient overflow `remFrac =
rem[47:0]` as it stands; after an overflow at most one place ("left at one
place deliberately rather than guessed"). Figure 30 is the witness that
comment asks for. A zero remainder is not normalized (F217WA4), as now.

**IBM's code.** F217WA4 and F219Y, already in the suite, pin the zero and the
49-bit remainder; neither has a leading zero to remove.

    ./run_deck.py ../decks/mvm_div_double_rem.strap Mvm W4300:0o4300=0x0008000000000000 W4301:0o4301=0x0bd8000000000000 W4302:0o4302=0 W4303:0o4303=0x000c000000000000 W4304:0o4304=0x0b38000000000000 W4305:0o4305=0 W4306:0o4306=0x000c000000000000 W4307:0o4307=0x0610000000000400 W4310:0o4310=0 W4311:0o4311=0x76dc000000000000 W4312:0o4312=0x81f8000000000000 W4313:0o4313=1

Observed by default: W4301, W4304, W4312 unnormalized, W4313 (RU) 0.

## 5. Address monitoring of TRANSMIT's source and of SWAP -- FIXED

**Page.** p.33, items 4 and 5 of "Address monitoring for Data Fetch": "All
addresses encountered during the SWAP operation" and "Each address from which
data are obtained in the TRANSMIT operation". p.33: "If any address encountered
during the SWAP operation is in a protected area of storage, indicators DS and
DF are both turned on and the operation is terminated"; p.53 example 1 says the
same, with "suppression of both the data fetch and the data store at that
location, and suppression of all transmissions that follow". p.52: earlier
words stay moved. p.32: with DF's mask zero the fetch proceeds, DF being on.

**Model.** `StretchExecute.bsv`, the `tagged Transmit` arm: only `dstBase` is
asked of `protViolates`, for the first word; `StretchIBox.bsv`, the transmit
box: `protBad` is the destination, or either end of a SWAP, and sets `ind_DS`
alone. Nothing asks DF of a TRANSMIT's source.

**IBM's code.** None reaches it: no transcribed listing sets a boundary around
a T or SWAP.

    ./run_deck.py ../decks/mvm_xmit_protect.strap Mvm W4300:0o4300=1 W4301:0o4301=2 W4302:0o4302=72 W4303:0o4303=73 W4304:0o4304=9007199254740992 W4305:0o4305=2 W4306:0o4306=82 W4307:0o4307=81 W4310:0o4310=3 W4311:0o4311=27021597764222976 W4312:0o4312=1 W4313:0o4313=81 W4314:0o4314=3 W4315:0o4315=4 W4316:0o4316=1 W4317:0o4317=0

Observed by default: all four words are moved, no DF; the SWAP gives DS alone.

## 6. Address monitoring of LVE's levels -- FIXED

**Page.** p.32, item 2 for Data Fetch: "The effective address at each level of
the LOAD VALUE EFFECTIVE operation with the exception of the final effective
address which is loaded into the specified index register." p.33: "terminated
at any level because of DF, the specified index is not loaded and remains
unchanged. The index flag and index result indicators remain as set before".

**Model.** `StretchExecute.bsv`, the direct index arm: LVE is not in
`dixFetchType`, and the comment there says the "per-level DF monitoring is
still not modelled"; the chain is followed in mkEBox's resume().

**IBM's code.** `jb_ax4b` routine 1256 tests LVE with no boundary set.

    ./run_deck.py ../decks/mvm_lve_refill_df.strap Mvm W4300:0o4300=47006321111990278 W4301:0o4301=9007199254740992 W4302:0o4302=47006321111990278 W4303:0o4303=9007199254740992 W4304:0o4304=99 W4305:0o4305=9007199254740992 W4306:0o4306=153826074772637953

W4300-W4303 are this case. Observed by default: X1 is loaded, no DF.

## 7. DF, masked on, at a progressive index's refill -- FIXED

**Page.** p.22: "if an exception condition is detected during the index
modification portion of the operation, only this portion will be suppressed,
the variable field length portion having been executed already." p.53, item 3:
"An alert of Class S during progressive indexing suppresses only the indexing
portion of the operation." DERIVED: "the indexing portion" is the whole of it,
so the index keeps its value and count as well as its refill field.

**Model.** `StretchExecute.bsv`: every VFL and connective refill site calls
`dfSignal` for `vflPx1.refill` and never `dfSuppresses`, so DF comes on and the
index is refilled. (V+ICR, CBR, R and RCZ do ask `dfSuppresses`.)

**IBM's code.** None.

The deck is case 6's; W4304-W4306 are this case. Observed by default: W4306 is
the refilled index word.

## 8. The next instruction is in protected storage -- FIXED

**Page.** p.32: "When an address alarm is caused by the location of the
instruction which is to be executed next, indicator IF is turned on. If the
indicator is masked for interruption, the interruption occurs **before
execution** of the instruction causing the indication". p.45 item 21: "If the
corresponding mask bit was one, the fetch or branch did not take place and the
entire operation was suppressed. If the mask bit was zero, the instruction was
executed normally." p.52: stepping past the limit of storage is AD, "The
instruction is suppressed"; a protected address is IF instead.

**Model.** `StretchExecute.bsv`: `if (!atIntAddr) ind = ifSignal(st, pc[18:1],
ind)` turns IF on, and the instruction is then executed whatever the mask. (A
successful BRANCH into the area is suppressed correctly.)

**IBM's code.** None.

    ./run_deck.py ../decks/mvm_ifetch.strap Mvm W4300:0o4300=0 W4301:0o4301=1 W4302:0o4302=351843720888320 W4303:0o4303=1 W4304:0o4304=1

Observed by default: W4300 is 5.0, the protected instruction having run. The
part that runs off the end of storage passes either way: the void word reads as
zero, a `BE,0`, which is AD by itself. So the AD half has no deck that
discriminates.

## 9. An operand past the end of storage -- FIXED

**Page.** p.21: "When an effective word address is obtained which does not
correspond to a core storage location that is physically available in a
particular installation, indicator AD, address invalid, is turned on. An
instruction with an invalid data address is executed as a NO OPERATION
instruction." p.45 item 16 says it of "the effective operand address of the
instruction just attempted". p.52: "an invalid effective bit address in BRANCH
ON BIT causes the actuation of indicator AD and the suppression of the
instruction, since no bit can be tested to complete its execution. Indicator IF
cannot be actuated."

**Model.** `installed()` is asked by the VFL, connective, floating-point, Z,
branch-target and later-transmit-word paths only. The direct index operations,
R and RCZ, the BIT address of BB, and a T's first word read zero from
uninstalled storage and drop a store, with AD off.

**IBM's code.** Routine 1260's AD block (`decks/ax5b_16082_op_ad.strap`) uses a
path that already asks, and passes.

    ./run_deck.py ../decks/mvm_uninstalled_data.strap Mvm W4300:0o4300=1 W4301:0o4301=1 W4302:0o4302=1 W4303:0o4303=1 W4304:0o4304=1 W4305:0o4305=1 W4306:0o4306=1 W4307:0o4307=1 W4310:0o4310=47006321111990278 W4311:0o4311=47006321111990278 W4312:0o4312=0 W4313:0o4313=77

Observed by default: AD only from Z (W4303); X1 is loaded with zeros; BZB
branches; the T writes zeros. RCZ, SV/SC/SR, LC/LR, KV/KC, V+ and SVA are the
same path and are not each tested.

**IBM's code needs it** (added 2026-12-25). The Diagnostic Control Program finds the
end of storage with `LR,$X1,0($X1)` in steps of 4,096 words and then back one word at
a time, waiting for AD (`BZAD,$-1.0`, KA UA1 PDF p.32, 4762.0-4766.0). Before the
fix AD never came and it never ended; now it stops at 98,303, the last word:
`tests/check_dcp_start.py`, "last word of storage".

## 10. A normalized single-precision sum with nothing in its high 48 bits

`docs/NEXT.md`, "C22-6578 CHAPTER 3" item 5, has this case and its deck,
`decks/problem_3_fp_add_low_half_zero.strap`. Read again in the image, p.87
says it twice: "This normalization is not performed if the overflow bit and
high-order 48 bits of the intermediate sum are zero", and under LS, "the final
sum fraction is zero and a normal order of magnitude zero is produced with no
further normalization, if specified, or exponent change". p.89 repeats the LS
paragraph for ADD TO MEMORY.

NEXT.md wanted a third witness from `jb_af1c`. **There is none:** no `decks/fp_*.strap` run
raises the emulator's note for the case, and those now cover F200-F219 whole
(PDF pp.8-174). The routines after them (the PAU gates and adder tests, pp.180-223)
are not transcribed and might still hold one.

## 11. LC and the 49th bit of a normalized remainder -- FIXED

Found while reading for case 4. p.99: "**In either case**, the remainder
exponent and fraction are stored ... If the low-order 49th bit dropped in
storing is a one, the lost carry indicator (LC) is turned on." p.101, LC under
INDICATORS: "turned on if a 49-bit remainder is obtained, **when unnormalized
division is specified**, and the low-order bit which was one was dropped."
Figure 30 example 1 marks L on the unnormalized remainder (-2.101) and not on
the normalized one (-2.101), the same bit being lost. So two places say
unnormalized only and one can be read as both. The model (`remDropped` in
`fpDiv`) turns LC on for both, and its comment says that no block pins it.
The owner chose p.101 and the figure, the more specific, on 2026-12-25.
`decks/fp_div_double_lost_bit.strap`, L3 and L4.

## 12. ADD TO MEMORY with two operands of the same flagged exponent -- FIXED

**Page.** p.87, ADD: "If the operands have both exponents in the XFP range or
both in the XFN range, the result is the operand in the same range having the
algebraically larger exponent. When both operands have the same exponent, **the
operand initially in the accumulator is the result.**" p.89, ADD TO MEMORY:
flagged operands "are added ... in accordance with the rules specified under
ADD".

**Model.** `StretchFP.bsv` `fpAddPrep`: `res = (fpExp(b) > fpExp(a)) ? b : a`.
For ADD `a` is the accumulator and the tie is right. For M+ and M+MG
(`accIsB`) `a` is the STORAGE operand, so the tie goes the wrong way. The
emulator has the same line (`fp.rs`, `add_flagged`), and its `--manual` too.

**IBM's code decides it.** `jb_af1c` F204A9 (PDF p.54, 012403.00-012407.40):
storage FK25 = 1577777777777777777760, accumulator FK30 =
1577617777777777777760, both of exponent -1791; `M+(U),ROS`; then
`CT0110(BU,64),ROS,64` takes the error exit unless storage now equals the
accumulator. Transcribed bit-exact in `decks/fp_arith_f204a1_9.strap`.

    ./run_deck.py ../decks/fp_arith_f204a1_9.strap FpMemA "PC=10772"

Observed, default and `--manual`: stops at SERS from A9. With the tie given to
the accumulator when `accIsB`, in a copy of the emulator, it reaches PASS and
all 123 sections of the sweep that match `fp_` still pass.

## 13. STORE ROOT of a number whose exponent is minus zero -- FIXED

**Page.** None says it. p.95: "The exponent is divided by two." p.83 says that
a floating-point operation leaves a minus zero exponent *in the accumulator*
only after a divide by zero, and that "a minus 0 exponent can be stored by an
unnormalized FLOATING POINT STORE which specifies no sign modification"; SRT,
which stores in memory, is not mentioned.

**Model.** `StretchFP.bsv` `fpSqrt`: the exponent goes through an integer and
`fpMakeExp`, so minus zero becomes plus zero. The emulator's `sqrt` is the same.

**IBM's code decides it.** `jb_af1c` PDF pp.281-282
(`decks/fp_srt_random.strap`, bit-exact) compares SRT(U) on 64,000
pseudo-random numbers with a root taken by VFL subtraction, all sixty bits. Its
own exponent arithmetic halves the magnitude and keeps the sign bit. Radicand
001d12bdc8d64968, pass 5945, is the first with exponent -0: SRT gives
000e76773ab484e0 and the program wants 001e76773ab484e0. There are 24 such
radicands in the 64,000. The listing carries an ink correction for a slip in
the program that first shows at pass 4001 and would show 21 times, so the test
was run on a machine to that depth. DERIVED: the machine kept the sign.

Only SRT(U) is decided. SRT(N) of the same number, after a shift, and what the
other operations do with minus zero are not.

    cd stretch/emu; ./with_emu.sh check_fp_srt_random.py 5945      # fails today
    ./with_emu.sh check_fp_srt_random.py ALL                       # after the fix

With the sign kept when the operand's exponent magnitude is zero and its flag
off, in a copy of the emulator, all 64,000 agree with IBM's root and with
Python's.

## 14. Unit Ready and the control word a WRITE or READ brings -- FIXED

**Page.** p.107 (PDF 110), bits 18 to 24: "When obtaining a control word from
core storage, the exchange ignores these bits and treats them as if they were
zero. Inside the exchange, however, these same bit positions are used to retain
the status bits which indicate the status of the unit." And bit 18: "This bit is
on whenever the unit is in condition to accept an instruction from the computer
or is executing an operation."

**Model.** `StretchExecute.bsv`, the RD/W arm: `io.writeChanCW(chAddr, cw0)`
stores the word from core storage whole, after setting only SEOP. So bit 18 is
whatever the program's control word had, nearly always 0, and COPY CONTROL WORD
says "not ready" from the first WRITE on. The tape channel is right, because
`readChanCW` replaces the bit there (`StretchIO.bsv` line 1205); the console, the
reader, the printer and the disk are not. The emulator has the same rule
(`io.rs`, `cw = Cw(self.read(a2))`), `--manual` too. Bits 19-23 differ too: they are
to be ignored, and the model keeps them.

**IBM's code decides it.** SSIP copies the console's control word before every
message and isolates bit 18 by shifting ("LEFT SHIFT ONE, TO GET UNIT READY
BIT", `ja_ua1_ssip` PDF p.25, 002000.40-002014.00; the interrupt printout the
same, "THERE IS A UNIT ON C39", p.43, 002475.40-002503.40). When it is off,
nothing is typed. Its control words have zeros there (002100.00). Under the
model's rule SSIP types its first message and no other.

    ./run_deck.py ../decks/mvm_unit_ready.strap MvmReady A:0o4300=64 B:0o4301=64 C:0o4302=64 D:0o4303=64 E:0o4304=64 F:0o4305=64 G:0o4306=68

**So does JA UC1A, for bits 19-23 as well.** Its tape writing program, when the card
reader runs out in the middle of a READ, copies the channel's control word, waits
for the operator, RELEASEs the channel and goes on with `RD(SEOP),RDR,CWTEM`, CWTEM
being the copy with End Exception and Channel Signal on in it (PDF p.16,
433.40-437.40). A machine that kept them would see End Exception again after a good
READ. `tests/check_uc1a_tape.py` had a patch at 437.40 for it.

Observed before the fix, on the model: B 0, and C, D, E and G 126 (the word's own bits kept).
SSIP, the DCP and UC1A now run without their stand-ins for this.

## 15. A branch to an address below 32 -- OPEN

**Page.** p.45 (PDF 48), AD: "The affected instruction is executed as a NO
OPERATION. Branching to an address below 32 also actuates the indicator."

**Model and emulator.** A `B,0.0` turns AD on and the next instruction is executed.

**IBM's code.** SSIP's "stop on error", sense switch 33, is (PDF p.18,
001613.40-001615.40)

    K(BU,64,8),DSEN       the error's address, into a register to be looked at
    B,0.0
    BADZ,SIP8             * HANG UP HERE WITH SW 33 DOWN ******
    B,SIP8

and its write-up says "An error halt (SSW33 active) requires a manual branch from
the maintenance bits to continue" (PDF p.5, printed p.7). On the model the
branch falls through, `BADZ` turns AD off and SSIP goes on: **switch 33 does not
stop**. The page read strictly gives the model's behaviour, and the two rows after
the branch are only of use if it can fall through. Three readings, none decided:
the 7101's maintenance mode stopped the machine there (the write-up: "Programmed
halts in SSIP may be bypass" when that switch is off, PDF p.3); or the branch was
taken and the processor sat at location 0; or the machine of February 1961 did not
yet do what the manual of 1961 and later says. R23-9694 (OCR, "6.2.1") adds only
"Instructions cannot be executed from location 0".

## 16. Where a chained INITIAL PROGRAM LOAD starts -- FIXED

**Page.** p.126 (PDF 129), step 5: "The computer, upon receipt of the initial-start
signal, fetches and executes the instruction in the location specified by the data
word address field of the control word in core storage location 4." Location 4 holds
the first word read (step 3), whatever control words follow it in a chain.

**Model.** `StretchCore.bsv` line 2284, `if (iplActive) iplEntry <= n.dataAddr`, runs
at every refill, so a chained load starts at its LAST control word's address. The
emulator is the same (`io.rs`, `x.ipl = Some(cw.addr())`). The remark at `iplEntry`
describes one refill, the case the model was tried with.

**IBM's code decides it.** Every record of the maintenance tape begins with
`CW(CCR),64.,RL-1,CW2-CW1+64.` (JA UC1A, PDF p.19, 577.0): it loads the control
routine at 100(8) and chains to the program's own control word. "Each record on the
Maintenance Tape consists of the control routine and the maintenance program, and is
of the IPL format" (PDF p.6), and the control routine must be entered first, at its
BD. On the model the program is entered instead.

    ./with_emu.sh check_uc1a_tape.py       # "the reel starts at 100"

`decks/ipl_chain.strap` (tests/gen_ipl_tb.py) is the model's own: before the fix it was entered at
the last control word's address.

## 17. A console WRITE goes on past its END code -- FIXED

**Page.** p.155 (PDF 158): "In the single-block mode the end code causes the WRITE
operation to be terminated with an end-of-operation regardless of whether or not the
word count has reached zero."

**Model.** Not built; `docs/console.md` 1.6 says so and what pins would move. The
emulator is the same.

**IBM's code needs it.** JA UC1A types each program's number and name with
`CW(CR),$-CW1+65.` (PDF p.20, 751.0), a count of zero: 2^18 words, ended by the FE
after the name. `check_uc1a_tape.py` gives its running copy a count.

    ./run_deck.py ../decks/mvm_console_end.strap MvmConEnd A:0o4300=3 B:0o4301=0 C:0o4302=3 D:0o4303=0 E:0o4304=0 F:0o4305=2188 CL:lamps:keylights=6 CL:disp:display=7 CNEUTRAL=0xffffffffffffffff

Observed before the fix, on the model: A 0, all eight words were taken; F, a count of 0, went on
past the END; the lamps and display had later words.

## 18. An exchange program check while the system is disabled -- OPEN

**Page.** p.118 (PDF 121): the input-output status indicators "can be set up only if both
of the following conditions are satisfied", the second being that the interruption
system is enabled; a program that stays disabled gets the status bits "by means of COPY
CONTROL WORD". EPGK is one of the five.

**Model and emulator.** As the page says.

**IBM's code.** The Diagnostic Control Program starts with `BD,$+1` ("DISABLE INRPT
SYST", KA UA1 PDF p.24, 4374.0) and enables nowhere on the way to its search for
low-speed channels (PDF pp.28-30, 4615.0-4712.4). There it tells one kind of unit from
another by giving each channel LOCATE, READ, GONG and CARD RUN OUT, all SEOP, and
branching on the indicator EPGK in the very next instruction, with no COPY CONTROL WORD:

    4632.40  LOC(SEOP),0($X1),0($X3)
    4633.40  BEPGKZ,F1A4H              * NOT TAPE CHANNEL

On the model the branch is never taken and every channel tried is entered as a tape.
Two readings, not decided: the exchange set EPGK at once for an instruction it could not
accept, as it does EKJ, UNRJ and CBJ, enabled or not; or this part of the program of
February 1962 did not work (its write-up has the operator name the channels that differ
from a built-in table, so it was not used in every start). With the four tests replaced
by COPY CONTROL WORD and a test of bit 19 the same code finds the model's reader,
printer, tape (eight units) and console: `./with_emu.sh check_dcp_start.py`, "probe".

## 19. Tape has no blocks

**Page.** p.132 (PDF 135), octal 076, Space Block: "The tape is moved forward one block to
the next gap, without reading or writing", with end exception if the block is a tape mark;
176 the same backward; 056, Erase Long Gap: before the next block or mark there is "a blank
gap of eight and one-half inches".

**Model.** A reel is a row of words (`StretchTapeSource.bsv`, `StretchTypes.bsv` "THIS MODEL
HAS NO RECORDS"). A READ goes on until its count is out, over the end of the block and over
tape marks; 176 goes back one word; 076 gives EPGK; 056 leaves no room. The headers there say
so: this is a known omission, not a mistake. The emulator is the same, but for `--manual`,
which has SPACE BLOCK and ends a READ at a tape mark; the stand-ins below are for the
default, and `check_dcp_tape.py --manual` does not pass with them.

**IBM's code needs it.** The Diagnostic Control Program reads every record with a count larger
than any (60000 octal words, KA UA1 PDF p.138, 15242.0; 40000, p.44, 5637.0; 14000, p.139,
15427.0), and knows the end of the file by a READ that meets a tape mark and gets EE and EOP
together (p.135, 15124.4). It spaces over its caller (15065.4), backspaces to read again
(15717.0, 6406.4), and erases a gap (14776.4) so that the DCP, two words longer the second time
(p.134, 15101.4), can be written over the first copy.

`check_dcp_tape.py` stands in for each of these; its header lists them. With blocks in the
model all of them can go, except the channel numbers, and the DCP's error recovery,
repositioning, updating and duplicating of tapes could be run.

    ./with_emu.sh check_dcp_tape.py

## For the emulator

* Done 2026-12-24: `--manual` has case 2 in the COMPARE arm, and cases 12 and
  13 (`emu/check_manual.py`). The remarks above that it lacks them were true
  when written.
* Everything else in the README's table was confirmed in the page images.
