# Restart (33RESTRT): MCP brought back from the disk

`decks/restart.strap` and `decks/restart_boot.strap` are **a reconstruction, 2026-12,
from C22-6728-1 (MCP Systems Analysis Guide) printed pp.102-106, Figures 52-55, and
C22-6678-1 (MCP Reference Manual) printed pp.31-32 and 52**, read in the page image.
They are not IBM's code; none is known to survive. One subroutine, SA6IQS, is IBM's,
copied from the March 1963 listing (printed p.260).

**Checked on the emulator only; not yet run on the Bluespec model.**

"p.N" is a page of C22-6728-1 here.

## It is not a checkpoint restart

`docs/reading_notes/7030_software_census.md` calls it one, and the plan for this work
asked for a job that takes a checkpoint, is lost and is resumed. **The pages do not
describe that.** "The Restart program is used to reinitialize the system without recourse
to the master IPL tape once the IPL program has written the system on the disk in the PROSA
area and has placed MCP in core storage" (p.102). It saves what the lost system had not
yet typed, printed or punched, and starts MCP again. The job that was running is gone; it
is run again from its cards. Neither manual has a checkpoint pseudo-operation, and the
listed MCP has none. Nothing was invented to fill the gap.

So what is shown instead is what the pages promise: a job is running with output still
in MCP's buffers; the system is lost; Restart writes that output, checks PROSA, brings MCP
back from the disk; and the next job runs.

## What it does

1. The bootstrap takes the instruction counter, saves the lower registers, finds 33RESTRT in
   the dictionary, reads its track to octal 1000 and gives it control. Without 33RESTRT on
   the disk it halts at a `B,$` (Fig. 52).
2. `$ READ FROM DISK OK.` and `$ IPL OCCURRED DURING JOB LOSTJOB  IN BYPASS   MODE WITH IC =
   200006.00.` (Fig. 53).
3. It reads the console's binary keys. Set them before starting:

   | key | |
   |---|---|
   | 63 | type what the commentator had not typed |
   | 62 | write the print and punch buffers on the output tape, two tape marks, rewind and unload (Fig. 54) |
   | 61 | dump: **not built**; it says so and goes on |
   | 60 | do not check PROSA's sum |

4. Disk IPL (Fig. 55): it asks for the IPL options and waits for the console's signal; looks
   for the IPL bootstrap, the check sum and the last entry in the dictionary; adds up
   PROSA and compares; `$ CHECK SUM INCORRECT` and `$ IPL THE TAPE`, and a halt, if the disk is
   contaminated; else MCP is put in storage again and the IPL program runs.

To put it on a system, give UPDATE-30 (`update30.md`) the change deck

    B        HED,ADD,33RESTRT,LOAD        and the binary deck of restart.strap
    B        HED,ADD,))))))).,LOAD        and a deck of two words, for the check sum

`tests/check_restart.py` does all of it: `restart()` there is the operator.

## What has been shown, on the emulator

`cd stretch/tests && ./check_restart.py`, 12 to 40 seconds, ALL CHECKS PASSED:

* **The MCP that Restart starts is the one the tape starts, word for word**, octal 214400 to
  the end of storage, but for the few words the clock changes. For this comparison the check gives
  $6 and $7 the counts that the tape IPL leaves in them, because MCP saves
  them with the other registers. Below MCP, nothing of the lost job is left.
* The lines and cards that come out are those of the same job when it is not lost, with
  each of MCP's buffers partly filled, full, and on its way to the tape; with the output tape
  mounted, and not yet mounted.
* 21 bugs were injected into copies of the two decks; each is caught (header of the check).
* The next job prints, punches and types what it does under the tape IPL's MCP. A
  second Restart works too.
* One bit wrong anywhere tried on the disk's PROSA is found, and stops it.
* From the first instruction to MCP's wait for a job is 448,000 instructions; the tape
  IPL is about 433,000. 33RESTRT is 566 words.

**Written, never run**, because the emulator does not make the condition: `$ PUT A RING IN TP
NOW UNLOADING AND READY IT.`; `$ UK` and `$ EKJ ON TP WRITE, OUTPUT SKIPPED.`; an error
on the disk; an output tape on a channel other than 34; a mode other than BYPASS.

## What the listed MCP lacks, and what was done

The guide documents a later MCP than the March 1963 listing. IBM's MCP deck is not altered.

| the guide | the listing | here |
|---|---|---|
| Restart bootstrap "in main leg of MCP" at YSICADD (p.102), reached with keys 12 and 27, INITIAL PROGRAM LOAD and the console's signal (C22-6678-1 p.31) | no YSICADD; no Restart | a deck of its own for octal 40, as if loaded from the card reader |
| Internal Restart, `SIC,YIPLREQ; BD,YIPLREQ` (p.102) | no YIPLREQ | **not built**: nothing in the listed MCP would call it |
| a dictionary in core storage | not kept | read from PROSA |
| a bootstrap with a disk side, XVDK and PG5 (p.102) | reads a tape only (listing pp.2-17) | Restart does what the bootstrap does between its tape READ and X13 (listing p.17 l.5), with the listing's own instructions, and enters the IPL program there |
| XVDK gets the arc count from the last entry | SDKMCP is counted as the arcs go to the disk (p.16 l.29) | SDKMCP from the IPL area's own count (p.15 l.16) |

## CHOSEN

1. **The initial program load.** The emulator's IPL key reads the tape channel only. The
   check puts the bootstrap's words in storage and does what its first full word does,
   STORE INSTRUCTION COUNTER IF and BRANCH DISABLED, by which "the original contents of
   the instruction counter can be made available" (Reference Manual p.126). There is no
   self-loading card format yet.
2. Two tracks are read for 33RESTRT, not one (p.102), because UPDATE-30 may put an area
   across a track's end.
3. Which buffer is older is taken from MCP's output buffer pointers (listing p.204
   ll.3-11), and the transmission index is used only when it points into the other
   one: inside a call for output it is out of date.
4. The rest of a print buffer is blanked, and a punch buffer's zeroed, by the listing's own
   end-of-job code (p.204 ll.18-24, p.202 ll.26-27).
5. A tape is taken to be mounted if its unit is ready. **A newly mounted reel is written
   from where it stands**: the label that Fig. 54 spaces over is not looked at.
6. The wording of the message that asks for the IPL options (no page gives it), and the
   spacing of all of them. The type 16 error is worded as C22-6678-1 p.52 has the others.
7. The check sum's form is UPDATE-30's (`update30.md`, CHOSEN 7).

## OPEN

* **"BACKSPACE A FILE"** (Fig. 54, VJBACKS), for an output tape that is mounted and
  verified. On the tape as the listed MCP writes it, that would go back over output already
  written, and the next WRITE would destroy it. It is left out. Either the
  later MCP keeps a trailer or marks on the tape between writes, or the figure
  means something the text does not say.
* The dump, key 61 (C22-6678-1 p.32 has its limits, formats and units, and Fig. 53 its
  loop). It needs the dump program's line formats, which that page only names.

## Next

The dump, then a self-loading form of the bootstrap once the emulator can take INITIAL PROGRAM
LOAD from the card reader (Reference Manual p.126: the first full word goes to location 4).
On the Bluespec model this waits for the two faults in `update30.md`, since the system
tape is made by UPDATE-30.
