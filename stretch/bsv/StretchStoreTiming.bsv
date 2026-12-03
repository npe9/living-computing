// StretchStoreTiming.bsv -- the time a VFL field that crosses a word
// boundary costs beyond its one-word form (Vol. 2's WB XOVR columns): the
// SECOND OPERAND level's E-box time (step 2) and, for a to-memory
// operation, the SECOND STORE level's LAAR period (step 1).
// docs/fidelity_plan.md A6, 2026-11-30.
//
// This package is a clock table and nothing else: constants and two pure
// functions, charged by StretchCore (xoverFetchClocks at the two places a
// look-ahead level is charged its E-box time; xoverStoreClocks in
// laarRetire).  It imports StretchTypes only, so its bench
// (mkStoreTimingTb, tests/run_store_timing_test.sh) builds in seconds.
// Clocks are 0.3 us (docs/clock_unit.md).
//
// >>> THE MECHANISM, AND ITS SOURCES (each read on the page image). <<<
// - A crossing field has TWO operand levels and, if it stores, TWO store
//   levels.  Perf. Char. Vol. 1 Table A-2 (printed A-12, PDF 71): "For
//   all VFL operations, if opnd crosses over full word boundary, the no.
//   of LA opnd and/or store levels is doubled" (StretchLaParts).  So both
//   operand words are fetched AHEAD, by look-ahead (step 2: StretchCore's
//   `da2`, StretchLookAhead's second fetch), not by the E-box when the
//   level is removed, which is what the model did before.
// - A store level holds the ONE look-ahead address register.  Vol. 1
//   printed p.3-20 (PDF 38): "The look-ahead address register (LAAR) is
//   created for the purpose of containing the store address ... the LAAR
//   will remain 'busy' from the time of look-ahead loading until the
//   proper operand is available, is fetched, checked, and accepted by the
//   MBCU."  Buchholz, Planning a Computer System, §15.4-15.5 (printed
//   pp.241-242, Fig. 15.7, the instruction-unit counter's sequence): "Since
//   only one look-ahead address register is provided, the look-ahead unit
//   can handle only one store-type operation at a time"; "A store-type
//   instruction sequence must wait until the look-ahead address register
//   is free of any earlier store operation"; the counter "advance[s] from
//   level to level", loading in order.
// - So the second store level waits for the first word's release, and
//   the counter loads nothing behind it until then (StretchCore's
//   xoverLoadFreeAt); the second word then holds the LAAR for its own
//   period, and the next level needing the LAAR waits for it
//   (xoverLaarFreeAt; printed p.3-21, PDF 39: "Since there is only one
//   LAAR, if the latter is busy whenever the I-box decodes an instruction
//   requiring LAAR, a wait must occur until the LAAR is free for
//   reloading").  Printed p.3-18 (PDF 36): "VFL data with word boundary
//   crossover represent inefficient use of LA levels"; printed p.2-3 (PDF
//   10), Specifics 6-7: "All VFL stores are fetch-and-stores", and with
//   crossover "there will be over-exercising of the memory and [LA]".
//   Vol. 2 PDF 115 (printed 108) item 4, read in the page image
//   2026-12-02, PRINTS the second store level's wait: "VFL stores with
//   word boundary crossover involves a 'sequential store' situation.  The
//   second store level cannot be loaded into LA until the LAAR is no
//   longer busy processing the first store level."
//   That the counter's wait stops EVERY later load, not only later
//   stores, is RECONSTRUCTION from Fig. 15.7's in-order counter; the
//   atlas's homogeneous runs cannot tell the two apart (both were
//   measured), and decks/vfl_cross_store_laar.strap pins the difference.
//
// >>> WHAT THE PAGES PRINT. <<<  No page prints a level's own time or a
// LAAR period.  What they print is the difference a crossing makes, and
// it is a constant of the destination, not of the field
// (tests/atlas_data.py, block "-", median over the rows, clocks; Vol. 2
// PDF 143-169 and 116-142):
//
//                                  fetch-only    to-memory (ST SRD M+ M+MG CM)
//   EXTERNL WB XOVR - EXTERNL         +4.0          +30.2 fwd / +33.2 no fwd
//   INTERNL WB XOVR - INTERNL        +10.0          +22.2   (fwd pages only)
//
// >>> THE NUMBERS, ALL FITS. <<<
// - SECOND OPERAND LEVEL, 4 clocks (memory) / 10 (internal register,
//   address 3, 5-12), charged on the E-box time of every crossing level
//   that fetches (fetch-only and fetch-and-store alike).  FITTED on PDF
//   147 (L, forwarding) ni_ext_wbx and ni_int_wbx, block "-": with both
//   words fetched ahead and no term, every row was -4.00 / -10.0, and
//   with the term every row is within 0.1.  The other 18 fetch-only
//   families, the indexed columns and the INVERT blocks are held out.
//   The 4 is consistent with two 0.6 us steps -- printed p.3-18's "each
//   addition[al] level requires an additional 0.6 us" and the I-Checker's
//   0.6 us "E-box fetch operand error check" for the second word (printed
//   p.3-19 item 4) -- but that split is RECONSTRUCTION.  The 10 has none.
// - SECOND STORE LEVEL, 5 clocks (memory) / 11 (internal).  FITTED on
//   PDF 151 (ST, forwarding) ni_ext_wbx and ni_int_wbx, block "-", with
//   the operand term above in place.  (Step 1 fitted 9 / 21 when the
//   second operand word was still read at removal; with the 4 / 10 now
//   charged on every crossing fetch, the same cells give 5 / 11, measured,
//   residual unchanged.  Step 1's "9 = check 2 + memory cycle 7" split is
//   WITHDRAWN with it.)  The 11 equals the VFL decode charge 2 *
//   iboxCycles - 1, and the store family's indexed INTERNL WB XOVR is
//   left at -2.2, the indexed decode's 2 more: a redecode after the
//   internal LAAR release (the redecodeAfterHold pattern) would fit both,
//   but no page says the next decode waits for that release, so it is
//   recorded as a candidate, not built.
// - A second word in index storage (16-31) or word 13-15 gets the memory
//   figures.  No atlas cell crosses there; NO SOURCE for it.
// - The no-forwarding pages print the to-memory crossing 3 clocks slower.
//   Their field position is the generator's ASSUMPTION (FL//2 before the
//   boundary; atlas_oracle.md "What is assumed"), and the 3 is not
//   modelled.
package StretchStoreTiming;

import StretchTypes::*;

// "An internal operand address is ... address 3, or an address between 5
// and 12 inclusive" (Perf. Char. Vol. 1 printed p.3-20, PDF 38); the same
// test as StretchIBox's laarInternal, repeated so this package needs
// StretchTypes only.
function Bool storeInternalWord(WordAddr a) = (a == 3 || (a >= 5 && a <= 12));

// The second operand level's E-box time, in clocks (FITS: the note above).
Bit#(16) xoverFetchMemClocks = 4;    // FIT, PDF 147 L ni_ext_wbx
Bit#(16) xoverFetchIntClocks = 10;   // FIT, PDF 147 L ni_int_wbx

// The second store level's LAAR period after the first word's release, in
// clocks (FITS: the note above).
Bit#(16) xoverStoreMemClocks = 5;    // FIT, PDF 151 ST ni_ext_wbx
Bit#(16) xoverStoreIntClocks = 11;   // FIT, PDF 151 ST ni_int_wbx

// The extra E-box time of a level whose field crosses into word `second`
// (Invalid: the field does not cross, or the level fetches nothing).
function Bit#(16) xoverFetchClocks(Maybe#(WordAddr) second);
  Bit#(16) r = 0;
  if (second matches tagged Valid .w)
    r = storeInternalWord(w) ? xoverFetchIntClocks : xoverFetchMemClocks;
  return r;
endfunction

// The extra LAAR time of a store level whose field crosses into word
// `second`.
function Bit#(16) xoverStoreClocks(WordAddr second) =
  storeInternalWord(second) ? xoverStoreIntClocks : xoverStoreMemClocks;

// >>> THE BENCH, mkStoreTimingTb (tests/run_store_timing_test.sh). <<<
// Thirteen literal vectors.  [0]-[7] xoverStoreClocks: second words 3, 5,
// 8, 12 (internal: 11), 4, 13, 16, 32 (memory: 5 -- 4 is the interval
// timer, between the two internal ranges; 13 and 16 are the edges either
// side of them).  [8]-[12] xoverFetchClocks: Invalid (0), 9 and 12
// (internal: 10), 13 and 32 (memory: 4).
// INJECTIONS, observed 2026-11-30, each reverted by the inverse patch
// (file byte-identical after each):
//   xoverStoreIntClocks 11 -> 5 (no internal store term): FAIL [0]-[3].
//   storeInternalWord without word 3:                    FAIL [0] only.
//   the internal range 5-11 instead of 5-12:             FAIL [3] [10].
//   the two store constants swapped:                     FAIL [0]-[7].
//   xoverFetchMemClocks 4 -> 0 (the operand term dropped): FAIL [11] [12].
//   the fetch term charged with no second word:          FAIL [8] only.
Integer nStoreVec = 13;

module mkStoreTimingTb(Empty);
  Reg#(Bit#(8)) idx   <- mkReg(0);
  Reg#(Bit#(8)) fails <- mkReg(0);

  function WordAddr wordOf(Bit#(8) i) =
    case (i)
      0: 3;  1: 5;  2: 8;  3: 12;
      4: 4;  5: 13; 6: 16; 7: 32;
      9: 9;  10: 12; 11: 13; default: 32;
    endcase;
  function Bit#(16) gotOf(Bit#(8) i) =
    (i < 8) ? xoverStoreClocks(wordOf(i))
            : xoverFetchClocks((i == 8) ? tagged Invalid : tagged Valid wordOf(i));
  function Bit#(16) wantOf(Bit#(8) i) =
    case (i)
      0, 1, 2, 3: 11;
      4, 5, 6, 7: 5;
      8: 0;
      9, 10: 10;
      default: 4;
    endcase;

  rule rl_charge (idx < fromInteger(nStoreVec));
    Bit#(16) got = gotOf(idx);
    String what = (idx < 8) ? "xover_store" : "xover_fetch";
    if (got == wantOf(idx))
      $display("PASS %s[%0d] second word %0d -> %0d", what, idx, wordOf(idx), got);
    else begin
      $display("FAIL %s[%0d] second word %0d: got %0d, want %0d",
               what, idx, wordOf(idx), got, wantOf(idx));
      fails <= fails + 1;
    end
    idx <= idx + 1;
  endrule

  rule rl_finish (idx == fromInteger(nStoreVec));
    if (fails == 0) $display("ALL TESTS PASSED");
    else $display("%0d TEST(S) FAILED", fails);
    $finish(0);
  endrule
endmodule

endpackage
