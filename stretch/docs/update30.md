# UPDATE-30: the program that makes the MCP system tape

`decks/update30.strap` is **a reconstruction, 2026-12, from C22-6728 (MCP Systems
Analysis Guide) printed pp.215-233 and its next edition C22-6728-1 printed
pp.228-250**, all read in the page image. It is not IBM's code; none is known to
survive. Four conversion routines at its end ARE IBM's, copied from the March 1963
MCP listing (printed pp.259-264): Table 9 (p.239) says UPDATE-30 used MCP's
SAxIQS, SCAx and SBRK8, and GRAPHO (p.249) needs the fourth, SIQSA8.

It runs as an ordinary job under MCP. It reads the system on the disk (PROSA) and a
change deck, and writes a new master tape. **Checked on the emulator only; not yet
run on the Bluespec model** (two faults there stand in the way, below).

"p.N" is a page of C22-6728-1 here.

## Use

    cd stretch/emu && cargo build --release
    cd ../tests
    ./update30_host.py CHANGES --out NEW.tape     # a change deck, as emu/run_job.py takes cards
    ./update30_host.py --boot NEW.tape --job ../emu/jobs/hello.strap
    ./update30_host.py --old NEW.tape CHANGES --out NEWER.tape
    ./check_update30.py          # the system update,  about 1.5 minutes
    ./check_update30_lib.py      # the librarian,      about 1.5 minutes

A change deck is a date card (`xx/yy` in columns 10-14, `COMM` in 2-5 for more
typing) and then HED cards with their decks:

    B        HED,DEL,name                 delete the type area
    B        HED,REP,name                 replace it: the deck's card images, 15 words a card
    B        HED,ADD,name,LOAD            add it: the deck is loaded, and the area is its memory image
    B        HED,LIB,LSMACONE             the generator librarian; its commands and decks follow

The date card alone gives a new tape of the same system. The old system must have
`11E11BSP`, the bootstrap, as a type area (p.231), which `strap/prosa.py`'s tape has
not; `update30_host.py` adds it, with the dummy last entry `))))))))`.

## What has been shown, on the emulator

| | |
|---|---|
| no change | the 17,408 words of the generated system tape's PROSA come back, but for the date and the generator's filler after the last area, which UPDATE-30 clears; 420,000 instructions |
| the tape boots | MCP starts from it, types `12 MONTH 25 DAY`, and runs a job; the same update run on that system gives the same tape bit for bit |
| the whole MCP deck | the seven type areas of C22-6678-1 p.40 that we hold, each from its own binary deck, with the control cards behind the IPL program's: the same tape |
| changes | add, replace and delete, loaded and in card image; areas of 25,500 words; a dictionary of two arcs, 293 areas, 38 types; the change tape |
| the librarian | all seven commands against `strap/genlib.py`, both type areas word for word and every printed line; SMAC I's 78 generators; a library of 29,397 words; its whole error list |
| messages | see below |

Every new tape is compared word for word with `update30_host.master()`, a second
reckoning of the same pages in Python that shares nothing with the deck but its
author. That is weaker than IBM's printed output, of which none is held.

`check_update30_inject.py` plants bugs one at a time; the observed failures are in the
headers of the two checks.

## Messages

Run and compared with pp.230-231's text: change deck errors 1 to 14 and 16, with
all nine loader reasons; END OF REEL ON NEW MASTER TAPE; UNABLE TO FETCH CURRENT
BOOTSTRAP; every librarian error and all nine reasons for ERROR IN BINARY.

**Written, never run**, because nothing here makes the condition: REPEATED DATA ERRORS
ON DISK, REPEATED READ ERRORS ON CHANGE TAPE, I-O HARDWARE FAILURE and the retries
before them; UNABLE TO FETCH CURRENT DICTIONARY; NEW DIC BUFFER WAS EXCEEDED (2048
areas); NEW DIC IS MISFORMED.

## CHOSEN

1. **The editions.** The March 1963 listing goes with C22-6728. Where the later one
   only adds (P CARD PRIOR TO IOCD CARDS, the check sum area) the addition is
   there, and does nothing if the change deck and PROSA do not ask for it. The NWIPL
   option is **not built**: the listed MCP does not set KSILO+1.30. The bootstrap's
   area is `11E11BSP`, the listing's PUNID; C22-6728 p.218 prints `11#11BSP`.
2. **The buffer** is 23,040 words (C22-6728 p.218). 39 arcs of it are written at a
   time, not 45, because the bootstrap reads 39 (listing p.14) and takes 512 words,
   not 513, of the 39th. On a real tape the 513th word is lost in the gap; a reel
   image has no gaps, so the 39th record is written with 512, and so is the last.
3. **The 513th word** of a record is the next arc's first. The pages give only the size.
4. **The buffer is cleared** before a deck is loaded: Fig. 130 says so and p.239 says the
   opposite. Uncleared, what a deck skips would hold the last deck's words.
5. **The dummy entry** `))))))))` has size zero, which MCP's DISK FETCH takes for no
   limit (listing p.315 ll.30-32). It is in the index too: Fig. 132 does not show
   that, but DISK FETCH finds nothing that is not.
6. **The date** goes into a copy of the bootstrap that is written to the disk as a new
   type area. Fig. 133 stores it in the buffer, which fails if the buffer fills inside
   the area's first four words.
7. **The check sum** is the sum of PROSA's words, modulo 2^64, its own word taken as
   zero; the arc count beside it is an address, n.0. p.235 gives neither.
8. **The change tape** has one card image a record (p.229 says only "a single file").
9. A blank half-word on a C or P card loads nothing and is stepped over. The "ignore"
   punch is not known: C OR P CARD MISPUNCHED. Hex A to F are 12-1 to 12-6.
10. The first binary card sets the sequence. A CHDIC overflow is found as it happens.
11. The wording of the title line, the dictionary's heading, octal for arc, word and
    size, and UPDATE TERMINATED.; the librarian's choices are G1-G9 of
    `strap/genlib.py`. Fig. 136's LIBRARY SIZE CHANGED message is not built: no text
    says when.
12. **A last `$FETCH` of the dictionary** before `$EOJ`. The listed DISK FETCH, asked
    twice running for one type area from the same first arc, does not locate the disk
    (listing pp.314-315, CFAST to CNOLOC) and reads on from where it is. The last area
    on PROSA is `22$EOJ`, and MCP fetches that next. Without the extra fetch the job
    ended in rubbish.

## Found on the way

* **REFILL sets the index indicators** (Reference Manual printed p.23). Neither the
  emulator nor the Bluespec did. MCP's system input walks its card buffers by it, so
  any `TYPE,GO` job with an IOD card hung. Fixed in the emulator.
  **The Bluespec still has it**: `StretchExecute.bsv`, the R / RCZ arm.
* **The disk's arc register after a READ that ends inside an arc** stands at the next arc:
  MCP counts it so (listing p.129 ll.14-24, "IF NOT, ROUND UP BY ONE"). The emulator
  and the Bluespec left it on the same arc, and the next area came from one arc too
  early. Fixed in the emulator. **The Bluespec still has it**: `StretchCore.bsv`,
  `setArcAddr(truncate(nxtIdx >> 9))`.
* A READ does not see a tape mark on the model or the emulator
  (`tape_unit_contract.md`'s build list, step 4), so `update30_host.py` cuts a reel at the
  mark that ends the file before MCP or the change-tape READ gets it.
* The listing's line 48 of p.131, `YFXAD SIC,YPREL` at 216440.00, is in no deck, so the
  word there is half empty and an AD interruption loops for ever instead of being
  reported.
* `strap/genlib.py` stopped in Python when a renamed generator was deleted in the same
  update. Fixed (its G9).

## Next

The NWIPL option and the processors' type areas (LPC, SMAC, STRAP II) need no change here.
The step after this is to run the two checks on the Bluespec model once the two faults
above are mended; the job is 420,000 instructions, about the length of MCP's IPL.
