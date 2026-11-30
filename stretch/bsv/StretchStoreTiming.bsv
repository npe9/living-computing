// StretchStoreTiming.bsv -- the store path's time where the VFL E-box fits
// do not hold it: the SECOND STORE WORD of a VFL field that crosses a word
// boundary (Vol. 2's WB XOVR columns).  docs/fidelity_plan.md A6 step 1,
// 2026-11-30.
//
// This package is a clock table and nothing else: constants and one pure
// function, charged by StretchCore's laarRetire (xoverLoadFreeAt /
// xoverLaarFreeAt).  It imports StretchTypes only, so its bench
// (mkStoreTimingTb, tests/run_store_timing_test.sh) builds in seconds.
// Clocks are 0.3 us (docs/clock_unit.md).
//
// >>> THE MECHANISM, AND ITS SOURCES (each read on the page image). <<<
// - A crossing field has TWO store levels.  Perf. Char. Vol. 1 Table A-2
//   (printed A-12, PDF 71): "For all VFL operations, if opnd crosses over
//   full word boundary, the no. of LA opnd and/or store levels is
//   doubled" (StretchLaParts).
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
//   That the counter's wait stops EVERY later load, not only later
//   stores, is RECONSTRUCTION from Fig. 15.7's in-order counter; the
//   atlas's homogeneous runs cannot tell the two apart (both were
//   measured, below), and decks/vfl_cross_store_laar.strap pins the
//   difference.
//
// >>> WHAT THE PAGES PRINT. <<<  No page prints a LAAR period.  What
// they print is the difference a crossing makes, and it is a constant of
// the destination, not of the field (tests/atlas_data.py, block "-",
// median over the rows, clocks; Vol. 2 PDF 143-169 and 116-142):
//
//                                  fetch-only    to-memory (ST SRD M+ M+MG CM)
//   EXTERNL WB XOVR - EXTERNL         +4.0          +30.2 fwd / +33.2 no fwd
//   INTERNL WB XOVR - INTERNL        +10.0          +22.2   (fwd pages only)
//
// Before this step the model charged a crossing store only its second
// word's read (the E-box's bail for it), and the store family's WB XOVR
// cells were 20 clocks under the page on EXTERNL and 22 on INTERNL
// (fidelity_plan.md A6, the before/after tables).
//
// >>> THE NUMBERS. <<<
// - MEMORY, 9 clocks.  FIT on PDF 151 (ST, forwarding) ni_ext_wbx, block
//   "-": median residual -0.19 with 9 (measured; with 20 it was +10.80,
//   so the counter's wait alone gives about 11 and the second word's own
//   period the rest).  9 is laarCheckClocks + memCycleClocks: the
//   I-Checker's 0.6 us "store operand error check" (printed p.3-19 item
//   5) and one 2.1 us memory cycle for the MBCU to accept the word.  That
//   split is RECONSTRUCTION; the number is the fit.
// - INTERNAL REGISTER (address 3, 5-12), 21 clocks.  FIT on PDF 151
//   ni_int_wbx, block "-" (20 gave -1.23).  No split: the page's internal
//   crossing costs 4 less in all than the external one, but the model's
//   internal path before the second word is cheaper than its external
//   one, so the remainder here is larger.  The sentence "no memory bus
//   request is needed, and the LAAR is freed sooner" (printed p.3-20, of
//   an internal operand address) says the opposite of what a bare
//   comparison of 21 and 9 suggests; the 21 is a FIT of what is left,
//   not a LAAR period.
// - Every other page, column and block is held out (fidelity_plan.md A6).
// - A second word in index storage (16-31) or word 13-15 gets the memory
//   figure.  No atlas cell crosses there; NO SOURCE for it.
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

// The second word's LAAR period after the first word's release, in clocks
// (FITS: the note above).
Bit#(16) xoverStoreMemClocks = 9;    // FIT, PDF 151 ni_ext_wbx; = check 2 + memory cycle 7
Bit#(16) xoverStoreIntClocks = 21;   // FIT, PDF 151 ni_int_wbx

// The extra LAAR time of a store level whose field crosses into word
// `second`.
function Bit#(16) xoverStoreClocks(WordAddr second) =
  storeInternalWord(second) ? xoverStoreIntClocks : xoverStoreMemClocks;

// >>> THE BENCH, mkStoreTimingTb (tests/run_store_timing_test.sh). <<<
// Eight literal vectors: second words 3, 5, 8, 12 (internal: 21), 4, 13,
// 16, 32 (memory: 9 -- 4 is the interval timer, between the two internal
// ranges; 13 and 16 are the edges either side of them).
// INJECTIONS, observed 2026-11-30, each reverted by the inverse patch
// (file byte-identical after each):
//   xoverStoreIntClocks 21 -> 9 (no internal term):  FAIL [0] [1] [2] [3].
//   storeInternalWord without word 3:                 FAIL [0] only.
//   the internal range 5-11 instead of 5-12:          FAIL [3] only.
//   the two constants swapped in xoverStoreClocks:    FAIL [0]-[7], all eight.
Integer nStoreVec = 8;

module mkStoreTimingTb(Empty);
  Reg#(Bit#(8)) idx   <- mkReg(0);
  Reg#(Bit#(8)) fails <- mkReg(0);

  function WordAddr wordOf(Bit#(8) i) =
    case (i)
      0: 3;  1: 5;  2: 8;  3: 12;
      4: 4;  5: 13; 6: 16; default: 32;
    endcase;
  function Bit#(16) wantOf(Bit#(8) i) = (i < 4) ? 21 : 9;

  rule rl_charge (idx < fromInteger(nStoreVec));
    Bit#(16) got = xoverStoreClocks(wordOf(idx));
    if (got == wantOf(idx))
      $display("PASS xover_store[%0d] second word %0d -> %0d", idx, wordOf(idx), got);
    else begin
      $display("FAIL xover_store[%0d] second word %0d: got %0d, want %0d",
               idx, wordOf(idx), got, wantOf(idx));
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
