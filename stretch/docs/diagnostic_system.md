# The diagnostics' own system: SSIP, KA UL1, JA UC1A, the DCP

IBM's supervisors and tape tools for the 7030's maintenance programs, transcribed
from listings held as scans. **These are IBM's programs, not reconstructions.**
Every machine-code row a page prints is compared with what the project's assembler
makes of the transcribed source (`strap/listing_oracle.py`). Runs described here
are on the functional emulator (`emu/`); none has been made on the Bluespec model.

| program | source | deck | rows checked | state |
|---|---|---|---|---|
| SSIP, JA UA1 | `ja_ua1_ssip.pdf` PDF pp.9-52 | `decks/ssip.strap` | 1,318, 0 differ | runs JB AF1C routines |
| Loader and tape write, KA UL1 | `ka_ul1_load_and_tape_write_util.pdf` PDF pp.7-18 | `decks/ul1.strap` | 432, 0 differ | loads a punched deck, writes an IPL tape that runs |
| Maintenance tape control, JA UC1A, and TP LD1, JA UD1A | `ja_uc1a_maintenance_tape.pdf` PDF pp.11-21 | `decks/uc1a.strap` | 450, 0 differ | makes a tape of SSIP and JB AF1C and runs them from it |
| Diagnostic Control Program, KA UA1, 46 of 134 pages | `ka_ua1_diagnostic_ctl_pgm.pdf` PDF pp.19-37, 58-82, 94, 106 | `decks/dcp_start.strap` | 1,640, 0 differ | starts; supervises a program in storage; cannot yet read one or print |

How the pages were read: rendered at 200 dpi (scans are 400), the text rows cut
out of the double-spaced page, deskewed and stacked, two pages a picture, and read
as pictures; noisy rows again at 400 dpi. The print is large (10 characters an inch)
and clean. The codes typed from the page then met the assembler; what differed was
looked at again.

## 1. SSIP

**What it is** (PDF pp.2-5). A maintenance program stores its section's identity
in DPET13 (1437.0) and branches to IDF1; checks something; on an error does
`SIC,SEN; B,SERS`; and at the end of a routine `SIC,SENn; B,SSW`, where the word
after SENn is the loop address. SSIP reads the sense switches, which are the
maintenance bits (word 4, bits 32-39), restores the interrupt table, mask, timer,
boundaries and indicators, and goes back.

| bit | effect of a one (PDF p.4) | on the emulator |
|---|---|---|
| 32 | suppress error print out | as written |
| 33 | stop on error | **does not stop**: `model_vs_manual.md` case 15, OPEN |
| 34 | repeat each test 100 times and print the number of errors | the count is of 101 passes for a test that fails, by SSIP's own code |
| 35 | repeat the current test for ever | loops (seen with a planted error) |
| 36 | print out section identity | as written; and the first identity is always typed, because the switch's copy is assembled on |
| 37, 39 | not in the card version; spare | |
| 38 | start each test enabled | as written; JB AF1C's routines start with a BD of their own |

**What it types**, from IBM's own F200-F202 with one bit of a constant spoiled:

    F200                       identity
    F200 010021.0              an error; the address after the SIC
    F200 010021.0 0101         switches 32 and 34
    F200 010327.0   AD         an interruption (planted)
    IN SEQ AT / F200 010326.4 / OUT OF SEQ AT / 010001.4      the monitor (planted)

These are the write-up's formats ("1200 005673.4", "1200 005677.0 0059",
"1200 005317.4 IJ", PDF p.3). One difference: its example of an indicator has two
letters, and SSIP types at most three, so XPFP comes out "XPF" (LV at 2474.40 takes
24 bits). For switch 34 the write-up says the address is the last branch to ERS or
SSW; the code (DPET is stored only at 1605.40) gives the last ERROR's.

    cd stretch/emu; ./with_emu.sh check_ssip_run.py --long

**What stands between this and a machine**, all in `tests/diag_image.py`:

* SSIP and the test are put in storage by the bench. IBM loaded them from cards:
  SSIP's first word, 1300.0, is the control word that does it.
* The typewriter is wired in as channel 39 (so is JA BM6A's); the model's console
  is channel 35. The running copy's sixteen I/O instructions are changed. CHOSEN.
* Bit 18 of SSIP's four console control words is set, to stand in for a rule of
  the exchange that the model lacks (`model_vs_manual.md` case 14). Without it SSIP
  types one message and then finds the console "not ready".
* The operator's paper is read as Reference Manual p.156 says: a message ends at
  its END code. The model types on past it (`docs/console.md` 1.6).

The I-Box and floating-point decks still carry their stand-ins for SSIP (SSW
returns, SERS halts), which is right for them: each is one block.

## 2. KA UL1, loader and tape write

A PUNFUL deck of 319 words that goes in front of a deck punched by STRAP, is read by
INITIAL PROGRAM LOAD from the card reader, and loads the deck behind it (PDF p.1).
It reads origin, flow and branch cards with their sequence numbers and check sums,
and C (correction), P (patch), T (sequence break) and N cards. With maintenance
switch 37 on it writes what it has loaded on tape as one IPL record.

`tests/check_ul1_tape.py` does all of that with a deck of 158 cards: SSIP and
JB AF1C F200-F202, assembled and punched by the project's STRAP II. UL1 accepts
every card, so a second IBM program agrees with that punch about the card's layout
(the first is MCP's loader). It writes 8,725 words, unloads the tape and starts the
program, which types "F200". Then the reel is IPLed on a new machine and the
diagnostic runs from it to its end:

    cd stretch/emu; ./with_emu.sh check_ul1_tape.py

Not exercised: C, P, T and N cards, skip and zero, the clearing of storage.

* **UL1 loses the first card's words from the tape** unless some card leaves its
  location counter at the program's first word. It takes the lowest location after
  each card (UPDMIC, 420.0), not before. The run shows it: the tape begins at 1313,
  not 1300. The check puts an origin card with no data in front (OURS). Whether
  IBM's punch put one out for the first SLC is not known.
* The record's control word counts itself, so an IPL asks for one word more than
  follows it, with the multiple flag on. The model has no record gaps and reads on;
  how a machine finished that IPL is OPEN.
* IPL is only from the tape channel in the model, so UL1 is put in storage as its own
  IPL would leave it (OURS). Its reader, `$RDR`, is channel 36; the model's is 32.
* UL1 clears words 0-31, the switches among them, and then reads the switches. That
  is right on a machine whose word 4 is the panel's keys; in the model a program
  store leaves word 4 zero, so the run sets switch 32 (do not clear).

## 3. The maintenance tape: TP LD1 and its control routine

One listing holds two programs. **TP LD1** (JA UD1A, in 77-540) reads a control card
and a program's PUNFUL deck, puts branches back to the control routine at the exits
the card names, and writes both on tape. The **control routine** (JA UC1A, assembled at
577-760, run at 100-260) heads every record: it reads maintenance switches 0-31, moves
the tape to a program asked for, types its number and name and starts it; when the
program takes its exit branch it goes on to the next. The last record rewinds.

`tests/check_uc1a_tape.py` makes a tape of SSIP and JB AF1C (F200-F202), IBM's
programs 0 and 1, with SSIP's control card as its write-up gives it (exit at 1310.0),
and compares the reel, 6,365 words, with the records worked out from the listing. Then
a new machine runs it:

    00. SSIP
    01. SMFF1C
    F200
    F201
    F202
    00. SSIP                (the tape has been rewound)
    01. SMFF1C

    cd stretch/emu; ./with_emu.sh check_uc1a_tape.py

How SSIP is "run" as a program of its own: it is entered at SSW with nothing to do. The
exit branch has been put in SEN, where SSIP looks for the address of the test that
called it; so it takes the control routine for the test and returns to it, and stays in
storage for the programs after it.

The four stand-ins this takes are in the check's header; three of them are findings
about the model (`model_vs_manual.md` cases 14, 16, 17). Not exercised: going back to an
earlier program (the model's BACKSPACE BLOCK goes back one word, since it has no
records on tape), pass counts, manual intervention, updating a tape, tape errors. The
changes of September 7, 1961 on the form at PDF p.10 are described, not made.

**A by-product for the assembler:** the listing prints the codes of five I/O
function operations that `strap_asm.py`'s `IO_FUNCTION_OPS` leaves out "until a listing
prints one": HD 036, ERG 056, WEF 117, ODDNEC 157, BS 176 (all with SEOP).

## 4. The Diagnostic Control Program

KA UA1, by J.C. Hannigan, February 26, 1962, "for 7030/7950 EDP system", the successor of
SSIP and of the maintenance tape's routine: it picks programs from a tape or cards, by
schedule or singly, supervises them, and prints.

**Size.** PDF pp.19-152, storage 4000-16500 (octal), about 5,170 printed rows (counted by
ink, not read). Map, from the first rows of every page:

| PDF pp. | section | in `dcp_start` |
|---|---|---|
| 19-23 | entries, control registers, communication registers | yes |
| 24-37 | F1, F1A: control halts, equipment, storage size; F1B's first page | yes |
| 38-46 | F1B1 read from cards | |
| 47-57 | F1B2 read from tape, F1B7 schedule | |
| 58-62 | F1C-F1F, F2: start or abandon a program, make its check sums | yes |
| 63-75 | F3-F6: returns and check sums, passes, termination, interruptions | yes |
| 76 | G1A-G1H loops | yes |
| 77-82 | G1J-G1L switches, G2 halts | yes |
| 83-93 | G3-G5: display, compare and store, memory compare | |
| 94 | G6 indicators | yes |
| 95-128 | H1-H7 print routines | p.106, constants |
| 129-130 | compool (`dcp_maintenance_compool.strap`) | addresses |
| 131-152 | J, utility | |

Five names are undefined in IBM's own assembly (X6, F1BH2, F1BH3, F2BI5, H6BCON, PDF
p.18); it gave them 16501-16505.

**What runs: the start-up**, from EDCP1 to F1B1, 1,084 instructions, with the three C cards
of the write-up's example (by hand, PDF p.16) in 4160-4162. `tests/check_dcp_start.py`:

* Without C cards it stops at the initial control halt, number 1 in the display.
* With them: K1, surveillance, single step from cards; the control registers are as the
  page names their bits, the equipment words are the K1 table's, storage ends at
  98,303 and is cleared from 20000, and the switches of the operator's console are read.
* Its tables give the channels of real machines: "AEC" (reader 36 and 35, punch 38,
  console 39, printer 37, tapes on three channels), Harvest (45, 44, 43, 42, tapes on
  eight), K1, K2, K3-K5.
* Asked to try channels 32-35, it finds out by itself that the model has a reader, a
  printer, a tape with eight units and a console there, with one stand-in (case 18).

    cd stretch/emu; ./with_emu.sh check_dcp_start.py

**What runs: a program under it.** `tests/check_dcp_run.py` puts a two-block program of
OURS in storage, in the form the listing asks for, and starts the DCP with IBM's bit for
"bypass reading". The DCP sums its blocks, starts it, checks at each return that it came
from the right place and that the next block is unchanged, counts three passes on the
console's display, sends it to its last address and goes to read the next program. The
lines it asks its print routines for:

    TEST OF OURS
     K1 MACHINE  DCP1 MOD 0  SUR  SSC  OC
        PROGRAM FINISHED.

and, with a fault planted in the program, "**A CHECKSUM FAILURE OCCURRED AT CHECKSUM BLOCK
STARTING AT ADDRESS" 20020.0, "**A CONTINUITY FAILURE OCCURRED. PROGRAM RETURNED CONTROL
AT" 20043.0 ". SHOULD HAVE BEEN LOCATION" 20026.0, "INTERRUPT LOCATION" 20024.4
"INDICATOR  AD". The print routines H1, G4 and H6 are not transcribed: stand-ins note
the control words they are given, and the check reads the characters those point at.

    cd stretch/emu; ./with_emu.sh check_dcp_run.py

**Next.** H1 (PDF pp.95-105) prints these lines; then F1B1 (pp.38-46), the card loader,
for which the project's STRAP II punches the deck (section 2). With those the DCP
needs no stand-in for reading a program from cards and running it. After them G4
(pp.84-91) and H6 (within pp.109-128) for error messages. No diagnostic written for the DCP
(heading words ACA-AIDNTB) is among the transcribed decks.

Observations about IBM's code. The reserved light is turned on for the maintenance
console and off for the operator's; the comments beside it say the opposite (5006.0-
5010.0). And the shift that closes gaps in the channel lists (4746-4761) moves the seven
channel bits only: a tape channel's unit bits stay behind, and its old place is not
cleared, so a shifted channel is listed twice. The
interruption routine takes one word off the location "IF INRT IND 6,7,8" (the three
input-output rejects) but compares 6.0 and 8.0 with an index that steps half a word an
indicator (10056.4-10060.4): it does so for indicators 12 to 16 instead.
