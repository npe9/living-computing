// StretchModifyTiming.bsv
//
// >>> THE MODIFICATION'S TIME, FOR AN INDEX-ARITHMETIC INSTRUCTION
// (fidelity_plan.md A8 part (b) step 1, 2026-11-30). <<<
//
// An index-arithmetic instruction (DirIndex: LX, LV, LC, LR, SX, SV, SC,
// SR, V+, V+C, V+CR, KV, KC, R, RCZ, RNX) whose address field names an
// index register spends one more I-box cycle, the MOD sequencer's
// (R23-9732 Fig 3.1.10, MOD ZR, PDF 72, and Fig 3.1.15, MOD ZL, PDF 79:
// phase E gates the index value to the adder, phase E.M the sum to Z;
// docs/ibox_la_spec.md §2.1 item 3).  It follows the Y-to-Z transfer,
// which read the index word in the same cycle as the transfer (Fig
// 3.1.6's "XS READ P" at phase E; Blosk TR00.722 Fig 6, PDF 30, "Y-Z
// transfer and index fetch" in one cycle, the modification after it).
//
// ITS LENGTH, 2 clocks: Perf. Char. Vol. 1 printed p.3-18 (PDF 36), "each
// indexing operation requires 0.6 us" -- one I-box cycle (p.3-17, the
// I-box at 0.6 us a cycle), two clocks of 0.3 us.  The sentence is said
// of VFL decoding; A7 part 2 took it for the CB family's BRANCH ADDRESS
// INDEX columns (StretchBranchTiming's branchIndexClocks, 2) and the
// atlas confirmed it there.
//
// THE PAGE IT IS CHECKED ON: Perf. Char. Vol. 2 PDF 109 (printed 102),
// I-BOX INSTRUCTIONS.  Its EFFECTIVE columns are the DIRECT ones with the
// address indexed (atlas_oracle's generator indexes by $X5 = 0, so the
// address is the same and only the modification differs).  Printed
// effective minus direct, in 0.3 us clocks (external / internal / index
// operand): LX +2 / +2 / +2; LV LC LR +1.5 / +2 / +2; V+ V+C KV KC +2 /
// +2 / +2; RNX +2 (external only); SX +0.5 / +1 / +2; SV SC SR +0 / +0 /
// +2; R +0 / +0 / +2.  The model printed 0 in every column before this.
// After (atlas_oracle --pdf 109, own build dir): +2 everywhere except SX
// external +0.88 and SV SC SR external +0.50 -- the model's own store
// queue already hides part of the cycle there.  NOT MODELLED: the rest of
// the hiding in the store rows' external and internal columns.  Those
// direct cells are 2 to 9 clocks short of the page already (the store
// path, fidelity_plan.md A6), so there is no time in the model for the
// cycle to hide under; recorded in fidelity_plan.md §A8.
//
// Charged additively, at StretchCore's iboxBudget, as A7's not-taken
// branch-address index is.  An immediate (ImmIndex) has no address to
// modify and the page no effective column for it.  Branches keep their
// own term (branchBudget); the other I-box classes are not indexed on PDF
// 109 and are left as they were.  LVE IS EXCLUDED: PDF 110 (printed 103)
// prints its effective columns +0.5 / 0 / 0 clocks over the direct ones
// (8.89 / 9.04, 9.49 / 9.49, 7.68 / 7.68 us), so whatever LVE's chain of
// reads takes covers the cycle; SVA, on the same page, prints SV's pattern
// (+0 / +0 / +2: 6.33 / 6.93 on the index operand) and takes it.  It imports StretchTypes only, so its
// bench builds in seconds.

package StretchModifyTiming;

import StretchTypes::*;

Bit#(16) dirIndexModifyClocks = 2;

function Bit#(16) modifyClocks(DecodedInstr d);
  if (d matches tagged DirIndex .x &&& x.idx != 0 &&& x.code != dixop_LVE)
    return dirIndexModifyClocks;
  else return 0;
endfunction

// >>> THE BENCH, mkModifyTimingTb (tests/run_modify_timing_test.sh). <<<
// Six literal vectors: [0] LX indexed by $X5 -> 2; [1] the same LX
// unindexed -> 0; [2] SV indexed by $X1 -> 2; [3] SV unindexed -> 0;
// [4] an immediate (V+I) -> 0; [5] LVE indexed by $X1 -> 0.
// INJECTIONS, observed 2026-11-30,
// each reverted by the inverse patch:
//   dirIndexModifyClocks 2 -> 0:            FAIL [0] [2].
//   the `x.idx != 0` test dropped (True):   FAIL [1] [3].
//   the LVE exclusion dropped:              FAIL [5].
Integer nModifyVec = 6;

module mkModifyTimingTb(Empty);
  Reg#(Bit#(8)) idx   <- mkReg(0);
  Reg#(Bit#(8)) fails <- mkReg(0);

  function DecodedInstr vecOf(Bit#(8) i) =
    case (i)
      0: tagged DirIndex DixInstr { addr: 'o20000, j: 1, code: dixop_LX, idx: 5 };
      1: tagged DirIndex DixInstr { addr: 'o20000, j: 1, code: dixop_LX, idx: 0 };
      2: tagged DirIndex DixInstr { addr: 'o20000, j: 1, code: dixop_SV, idx: 1 };
      3: tagged DirIndex DixInstr { addr: 'o20000, j: 1, code: dixop_SV, idx: 0 };
      5: tagged DirIndex DixInstr { addr: 'o20000, j: 1, code: dixop_LVE, idx: 1 };
      default: tagged ImmIndex ImmInstr { imm: 8, j: 1, code: 4'b0100 };
    endcase;
  function Bit#(16) wantOf(Bit#(8) i) = (i == 0 || i == 2) ? 2 : 0;

  rule rl_check (idx < fromInteger(nModifyVec));
    Bit#(16) got = modifyClocks(vecOf(idx));
    if (got == wantOf(idx))
      $display("PASS modify_clocks[%0d] -> %0d", idx, got);
    else begin
      $display("FAIL modify_clocks[%0d]: got %0d, want %0d", idx, got, wantOf(idx));
      fails <= fails + 1;
    end
    idx <= idx + 1;
  endrule

  rule rl_finish (idx == fromInteger(nModifyVec));
    if (fails == 0) $display("ALL TESTS PASSED");
    else $display("%0d TEST(S) FAILED", fails);
    $finish(0);
  endrule
endmodule

endpackage
