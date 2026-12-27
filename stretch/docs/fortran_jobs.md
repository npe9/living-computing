# FORTRAN jobs under MCP from cards

**Status 2026-12-24.** `B TYPE,GO,FORTRAN` and a deck of relocatable cards run
under IBM's MCP with nothing planted in storage or on the disk after IPL. All of
it on the functional emulator (`emu/run_job.py`); **not yet run on the Bluespec
model.** The BSS processor, the library and the compiler are RECONSTRUCTIONS.

    cd emu
    ./run_job.py --bss jobs/example4.cards      # C28-6379 p.17's Example 4 (stubs)
    ./run_job.py jobs/small.cards               # a FORTRAN source deck of ours
    ./run_job.py --reel PUL=PUL04156 \
        --tape-text 04156=../decks/fortran/ad0646577_chitran.tape4156 jobs/chitran.cards
    ./run_job.py jobs/kolmogorov.cards          # and jobs/bichi.cards
    ./check_fortran_jobs.py                     # all of them, against the reports

| job | what it prints, against the report | instructions, all jobs in the deck |
|---|---|---|
| CHITRAN | 324 of 350 lines exactly, the 26 others in a last digit (FREQ), as under the scaffold | 3,961,341 |
| Kolmogorov | the same lines and the same allowed differences as `check_fortran4_reports.py` | 1,987,072 |
| BI-CHI | the same | 3,919,091 |

**By default the FORTRAN compiler is the host's.** For a `TYPE,COMPILGO,FORTRAN`
deck `run_job.py` compiles on the host (`strap/fortran4`, `strap/strap2`), prints
that it did, and gives MCP the deck a compilation would have punched, as
`TYPE,GO,FORTRAN`. The chain of 7030 programs, LPC, the FORTRAN phases, SMAC, STRAP II, BSS (C22-6729
p.7), runs with `run_job.py --no-host`, and with stubs for the processors with
`--chain`: `docs/lpc.md`.

## How a GO,FORTRAN job goes

1. MCP's input program reads the JOB and TYPE cards. Job control rewrites
   `GO,FORTRAN` to a one-link chain, BSS (MCP listing p.271 ll.43-50), and
   fetches the processor-control area PCBSS (p.395 ll.44-56).
2. PCBSS's cards are read like a job's own (p.387 ll.15-21): the link's name, a
   LIM card, and an IOD card for TWS. MCP assigns that IOD all the free disk.
3. Resume load loads BSS from its type area and enters it.
4. BSS gets the communication region (`$FECRG`), gives MCP its table of exits
   (`$CHEX`), reads the deck card by card (`$SCR`) to the FORTRAN branch card, and
   writes it to TWS (`$LOC`, `$W`, `$WAIT`) in the arcs the loader reads: two words,
   then 34 cards. It fetches the library's directory and each subprogram that is
   called (`$FETCH`), prints the storage map (`$SPR`), leaves the relocation table
   at blank common's origin, stores the region (`$STRG`) and gives `$EOJ`.
5. MCP takes the program's limits and the arcs it occupies from the region
   (p.396 l.52 - p.397 l.9), reads any IOD and REEL cards from TWS, assigns them,
   and has resume load bring the program in by BSS's table. `*MAIN*` runs; its
   data cards are the ones after the branch card, by `$SCR`.

A BSS message sets the reject flag; MCP then goes on to the next job.

## Where the pieces come from

| piece | source |
|---|---|
| BSS reads system input and puts the subprograms on disk | C28-6379-0 p.7 |
| IOD and REEL cards reduce the program's storage | C28-6379-0 p.9 item 10; by how much, C22-6678-1 p.10: K + 7I + 9U + 2R + 1 words |
| the communication region, `$FECRG`, `$STRG`, `$CHEX` for each link | C22-6728-1 pp.208-209; the listing's p.171 |
| TWS is `$TWS`, "equivalent to TWS IOD, TRACK" | C22-6728-1 p.208 |
| the dictionary entry `))))))))` | C22-6728-1 p.235: "the last (dummy) entry", its address "rounded up to the nearest track" |

So **BSS does not write a dictionary entry**: IBM's system tape already had one,
and TWS starts at the arc it names.

CHOSEN, each argued in `decks/bss_7030.strap`'s header (M1-M7):
- BSS sits low in storage (001000), under the table it leaves at blank common.
- TWS is an ordinary IOD on PCBSS, because `$TWS`'s value is not in the 1963
  listing, whose tables start at reference number 1.
- The entry's size is the largest its field holds.
- The library's directory is a type area of its own, `LBDIRECT`.
- The upper limit is MCP's lower boundary, 214514, less the tables' words. The
  1964 page has Example 4's commons 323 words lower; its MCP is a later one.

## The compiled job's deck (`emu/fortran_job.py`)

C22-6751 pp.28-30: the IOD and REEL cards; the "binary deck produced by IOD
compilation"; the binary subprograms; the FORTRAN branch card; the data. The IOD
cards get their reference numbers and lose their exit field (p.25); pseudo-IODs
(`$READER` and so on) do not go to MCP.

CHOSEN:
- **What the IOD deck holds.** The page does not say. Here it is a subprogram
  `FIOD` that returns the address of IOCS's three tables: disk files, decimal tapes,
  pseudo-IODs (`emu/iocs_mcp.strap`). The library has an empty one for a job without
  IOD cards. `FISIP` has IOCS copy the tables.
- The library is eleven decks (`fortran_job.LIBRARY`), IOCS one of them.
- `FIODSK`, the disk under the binary READ and WRITE, is `$LOC` and `$RD` or `$W` of
  one 512-word arc, then `$WAIT`.
- At most eight files of a kind. A `DISK` IOD with no number gets all the disk (p.26);
  MCP judges its arcs.

Refused, with a message: SMAC subdecks, non-system printers, binary tapes (the
library has none), `TYPE,COMPILE`.

## Found on the way

1. **A PROSA of more than 39 arcs came off the system tape one word out** from arc
   39 on. The bootstrap reads 39 records at a time, the last by a control word
   without chaining, 512 of its 513 words (listing p.14); on a tape the gap takes the
   rest, but a reel image has no gaps. `run_job.py` leaves that word out;
   `strap/prosa.py`'s `tape_words()` still has it.
2. **A job's data ends at the next JOB card** (C22-6678-1 p.40). A program that reads to
   the end of its data in the last job of the deck gets stale cards from MCP's
   buffers, so `run_job.py` puts a JOB card after it. OPEN: p.38's `COMD,EOF`,
   "marks the end of the previous job in the system card reader", does not do it on
   the 1963 listing here (tried with 1 to 35 data cards).
3. CHITRAN's `REEL,PUL` has no container number, and MCP takes such a reel for a
   scratch tape, whose first read is rejected. `--reel PUL=PUL04156` is the operator's
   pencil.
4. **A REWIND makes the unit not ready until it ends with a channel signal**
   (Reference Manual p.132), on the model as on the emulator since 2026-12-26
   (`decks/io_rewind_signal.strap`); MCP waits for that signal. Before, the model sent
   none, and the next operation on the tape waited for ever under MCP. How long a rewind
   takes is not modelled: one timer pulse.
5. **A rejected job with only control cards takes the next job with it. This is MCP, not
   the model** (diagnosed 2026-12-26 on the emulator). The spooler's card scan
   (listing p.217, V SC7B / V SC0 / R SWITC) looks at a B card for JOB or COMD only when
   it is the first one after a card that is neither B nor T: R SWITC turns the test at
   V SC7B round each time. After `B JOB,BAD` / `B TYPE,NONSENSE` the next `B JOB` is in
   the same run of B cards, so it is never seen and its deck is never announced; the job
   after that one is. One data card anywhere in the bad job is enough to save the next
   (13 decks tried: lost in all 6 with only B and T cards between the JOB cards, run in all
   7 with another card). An accepted job always has such cards, its program.
