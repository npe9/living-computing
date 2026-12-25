# The diagnostics' own system: SSIP, KA UL1, JA UC1A, the DCP

IBM's supervisors and tape tools for the 7030's maintenance programs, transcribed
from listings held as scans. **These are IBM's programs, not reconstructions.**
Every machine-code row a page prints is compared with what the project's assembler
makes of the transcribed source (`strap/listing_oracle.py`). Runs described here
are on the functional emulator (`emu/`); none has been made on the Bluespec model.

| program | source | deck | rows checked | state |
|---|---|---|---|---|
| SSIP, JA UA1 | `ja_ua1_ssip.pdf` PDF pp.9-52 | `decks/ssip.strap` | 1,318, 0 differ | runs JB AF1C routines |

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
