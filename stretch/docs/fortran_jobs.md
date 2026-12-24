# FORTRAN jobs under MCP from cards

**Status 2026-12-24.** `B TYPE,GO,FORTRAN` and a deck of relocatable cards run
under IBM's MCP with nothing planted in storage or on the disk after IPL. All of
it on the functional emulator (`emu/run_job.py`); **not yet run on the Bluespec
model.** The BSS processor, the library and the compiler are RECONSTRUCTIONS.

    cd emu && ./run_job.py --bss jobs/example4.cards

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
| the dictionary entry `))))))))` | C22-6728-1 p.235 (OCR, not the ink): UPDATE-30's last, dummy entry, at the track after PROSA |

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
