# What rebuilding the Stretch has taught us, and why to finish it

**Interim, 2026-12-25.** The machine is not complete. The owner's direction that day:
"We want to get it completely done." This file says what the work has shown so far,
and what each lesson asks us to do next.

## Why do it at all

The IBM 7030 survives as paper and museum pieces. No tape, card deck or disk image
of its software is held here, and no other modern working version turned up in a
quick search (not a proof that there is none).

Reading the paper is not enough. Again and again a page looked clear, or two pages
looked contradictory, until a program had to run. A working machine is the test of
whether we have understood the documents. Every part still missing is a part we
only think we understand.

## The lessons

### 1. Building it settles what reading cannot

IBM's documents give the memory's time as both 1.8 and 2.1 microseconds. It looked
like a conflict. It is two quantities: how long a unit is busy, and how soon it
can be selected again, one bus slot later. A 1958 memo on the bus control unit shows
the sequence; applying it to the shipped machine is our inference. The model had been
doing 2.4. With 2.1, 327 of the 345 printed timings that moved came closer
(`fidelity_plan.md` A11a).

*So:* finish the parts that still run on time allowances instead of mechanism.

### 2. IBM's own software is the best test

Small tests check what we thought of. MCP checks what we did not. Bringing it up
exposed faults our tests had missed (`boot_plan.md`, `NEXT.md`):

- "minus one" added one, so MCP waited for ever for an interruption;
- a WRITE left the wrong end address, so MCP retyped five words endlessly;
- a wrongly guessed branch went one table entry too far, so MCP misread every command;
- the look-ahead did not know that one kind of instruction stores, so a bit MCP had
  just set was lost.

*So:* run the rest of IBM's code: the exchange test, and the assembler and FORTRAN
as real jobs under MCP.

### 3. A test can pass because it cannot see

- Every early square-root test built its number the same way, so none could reach
  the faulty path. More of the same would never have found it
  (`microarchitecture_plan.md`, SRTE30).
- One check reported 3,066 matches, but compared only the first 8 of 12 characters.
- Our "nothing changed" comparison once saw only 388 of the suite's timing reports. Others,
  the MCP boot among them, had been cut from the log; the next full count was 434.

*So:* every test must catch a planted fault, and every coverage figure must say what
it does not cover.

### 4. A document you have cited is not a document you have read

The card code we needed was in the last appendix of one of our most-cited manuals.
We had derived it by hand instead, and got the punctuation wrong. A search for
"look-ahead" with a hyphen hid 310 uses of `LOOKAHEAD`. And a confident report that a
figure showed a certain data path sent a whole piece of work the wrong way: the figure
does not show it (`fidelity_plan.md` A9, "a misreading of Fig 3.2.27"). It applies to our own
notes too: while writing this we planned how to run IBM's exchange test, then found that
`bx0_exchange_decks.md` had worked it out in October.

*So:* check the page image before building on a claim, whoever makes it.

### 5. A better fit can be a worse model

A made-up formula once matched a page of timings better than IBM's own. The page turned
out to hold averages, and our base time was wrong by eight clocks. With that fixed,
IBM's formula was exact. Had we kept the better fit, we would never have found it
(`NEXT.md`, "A better fit that contradicts the source is a worse model").

*So:* never tune the model to the printed timings without a mechanism from a source.

### 6. IBM made mistakes too

By our reading, eight of the printed methods in chapter 2 of IBM's *Programming
Examples* hold eleven defects between them; at least one never ends. The Reference
Manual gives the longest disk seek as 265 ms on one page and 180 ms on the next
(`source_audit.md`, `disk_subsystem.md`). These rest on one reader each.

*So:* record contradictions instead of quietly choosing, and get a second reading
before publishing any of them.

### 7. There was more than one Stretch

The first machines and the later ones differed in forwarding, a multiplier register and
branch guessing. The best engineering manual describes a later one, and the model is
partly an earlier one (`reconstruction_plan.md` section 1).

*So:* keep both, as named options.

### 8. Lost software can be rebuilt, if it stays labelled

No full listing of the STRAP II assembler is held, only one page of its code and a sample
of its output, and nothing of the FORTRAN compiler. From IBM's
description of its insides, STRAP II now runs on the emulated 7030 and assembles its own
13,589 cards. CHITRAN, a 1960s research program, prints 324 of its report's 350 lines
exactly; the other 26 differ in a last digit.

That shows our versions work. It does not show they are IBM's. Every reconstruction says
so in its header and gives way if an original turns up.

*So:* keep looking for the originals.

### 9. The work that matters most is easy to put off

Small fixes always looked quicker than restructuring, and one function grew past 2,000
lines while the rewrite waited. Slow tests hid problems too: the suite took 5 h 25 min
until it was split, and now takes about 2 h 40 min.

*So:* the list below is in order, and the large items are not last.

## What "completely done" means

This definition and the order below are proposed; the owner has not confirmed them.

1. **The machine:** every row of the feature inventory (`microarchitecture_plan.md`
   section 1a) is done, or recorded as having no source. It now reads 8 done, 34 partial
   and 7 planned, of 49. It needs a refresh: it still calls the maintenance console
   unbuilt.
2. **The timing:** `fidelity_plan.md`'s rule. Every instruction family is within 1 clock
   of IBM's figures at the median, and 90% of each family within 3, on a fresh full
   measurement.
3. **The software:** IBM's documented jobs run from cards under MCP, with the
   assembler and compiler running on the 7030 too.
4. **The person:** someone can sit at a live operator's console and run a shift.
5. **The record:** every lost item has been searched for and asked for, and every
   reconstruction is labelled.

We cannot promise the lost originals. "Complete" means complete against what survives.

## The work left, in order

| | step | why |
|---|---|---|
| 1 | Done with this merge: `stretch-software-up` landed | the emulator, assembler, FORTRAN and the tutorial depend on it |
| 2 | Check, then fix, the 11 places where that branch's `model_vs_manual.md` reads the model as wrong; settle its 2 open ones; make tape REWIND signal when it finishes | that file says IBM's own code decides three of them; its test decks have not been run on the Bluespec model |
| 3 | A11: I/O that shares memory with running programs | the largest missing mechanism |
| 4 | IBM's exchange test BX-0, about forty named tests | it was worked by hand from the exchange's maintenance panel, so a test bench has to do the operator's part (`bx0_exchange_decks.md`) |
| 5 | The remaining partial rows of the inventory | lesson 1 |
| 6 | STRAP II, then FORTRAN, as jobs on the 7030 under MCP | lesson 8 |
| 7 | A live operator's console | today the operator is a script |
| 8 | Measure every timing page again; refresh the inventory | the last full run was in November |
| 9 | Publish | see below |

**Only the owner can do this one, and it can start now:** ask the Computer History Museum
for the items ranked in `archival_inventory.md` ("What still needs a CHM request"). First
are the missing arithmetic diagnostic JB AV1C and three timing programs. Ask too for the exchange tests JA EE3, JA NE4 and
JA ES1D, which `bx0_exchange_decks.md` ranks highest for the I/O instructions. A second
copy of the MCP listing would fill its missing page 329.

## Where to publish

*IEEE Annals of the History of Computing*, as a feature article of 5,000 to 8,000 words,
after step 8. The argument is lesson 1: what building a machine reveals that its documents
do not. Its anniversary issue on new perspectives takes shorter pieces from practitioners;
abstracts are due 1 August 2027. Both were read on the journal's site on 2026-12-25.

Before submitting: a proper search for other Stretch rebuilds, a second reader for
lesson 6, and every number here measured again.
