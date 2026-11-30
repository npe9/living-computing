// StretchEccTest.bsv -- the storage word's ECC code (StretchEcc.bsv),
// tested alone and exhaustively over positions: fidelity_plan.md A10,
// 2026-11-30.  Run by tests/run_ecc_test.sh.
//
// WHAT IT CHECKS, for each of four data words (0, all ones,
// 0x0123456789ABCDEF, 0xFEDCBA9876543210):
//   (a) the clean word checks clean and comes back unchanged;
//   (b) every one of the 72 single errors (64 data positions, 8 check
//       bits) is CORRECTED and the data comes back as written
//       (R23-9695 printed p.43, PDF 43; "The 7030 does correct single
//       ECC bit errors", printed p.45, PDF 45);
//   (c) every one of the 2,556 double errors is UNCORRECTABLE and the
//       data comes back unaltered ("A double-bit error is recognized
//       when the ECC bits differ but the parity bits are alike", p.45);
//   (d) the two p.45 coverage facts: every data position is covered by
//       at least two of C0-C32, and positions 0 and 32 differ.
// One summary line per word; any failure prints its position(s).
//
// INJECTIONS, OBSERVED (each reverted by the inverse patch):
//   see the table in tests/run_tests.sh above the run line.

package StretchEccTest;

import StretchTypes::*;
import StretchEcc::*;

function Bit#(72) enc(Word64 d) = {d, eccGen(d)};

(* synthesize *)
module mkEccTb(Empty);
  Reg#(Bit#(3))  wi    <- mkReg(0);   // which data word
  Reg#(Bit#(8))  i     <- mkReg(72);  // first flipped position, 0-71; 72 = clean
  Reg#(Bit#(8))  j     <- mkReg(72);  // second (j > i), or 72 = none
  Reg#(Bit#(32)) fails <- mkReg(0);
  Reg#(Bit#(32)) singles <- mkReg(0);
  Reg#(Bit#(32)) doubles <- mkReg(0);
  Reg#(Bool)     covDone <- mkReg(False);

  function Word64 wordOf(Bit#(3) k);
    case (k)
      0: return 0;
      1: return '1;
      2: return 64'h0123456789ABCDEF;
      default: return 64'hFEDCBA9876543210;
    endcase
  endfunction

  rule coverage (!covDone);
    // p.45: "each data bit is covered by at least two ECC bits", and
    // "position 32 ... distinguishing a data error in position 32 from a
    // data error in position 0".
    Bit#(32) bad = 0;
    for (Integer p = 0; p < 64; p = p + 1) begin
      Bit#(7) cov = {eccC0Covers(p) ? 1'b1 : 1'b0, eccPosCode(p)};
      if (countOnes(cov) < 2) begin
        $display("FAIL coverage: position %0d covered by %0d check bits", p, countOnes(cov));
        bad = bad + 1;
      end
    end
    if (eccPosCode(0) == eccPosCode(32)) begin
      $display("FAIL coverage: positions 0 and 32 have the same code");
      bad = bad + 1;
    end
    if (bad == 0) $display("PASS coverage: every data position covered twice, 0 and 32 distinct");
    fails <= fails + bad;
    covDone <= True;
  endrule

  rule sweep (covDone && wi < 4);
    Word64 d = wordOf(wi);
    Bit#(72) m = 0;
    if (i < 72) m[71 - i] = 1;
    if (j < 72) m[71 - j] = 1;
    Bit#(72) w = enc(d) ^ m;
    match {.o, .st} = eccCheck(w[71:8], w[7:0]);
    Bit#(32) f = 0;
    if (i == 72) begin
      if (st != EccClean || o != d) begin
        $display("FAIL word %0d clean: status %0d", wi, pack(st)); f = 1;
      end
    end else if (j == 72) begin
      if (st != EccCorrected || o != d) begin
        $display("FAIL word %0d single %0d: status %0d", wi, i, pack(st)); f = 1;
      end
    end else begin
      if (st != EccUncorrectable || o != w[71:8]) begin
        $display("FAIL word %0d double %0d,%0d: status %0d", wi, i, j, pack(st)); f = 1;
      end
    end
    fails <= fails + f;
    Bit#(32) sN = singles + ((i < 72 && j == 72) ? 1 : 0);
    Bit#(32) dN = doubles + ((i < 72 && j < 72) ? 1 : 0);
    // Order: clean (i=72), then for each i: single (j=72), then doubles
    // j = i+1 .. 71.
    if (i == 72) begin i <= 0; j <= 72; end
    else if (j == 72) begin
      if (i == 71) begin
        $display("WORD %0d: %0d singles and %0d doubles swept", wi, sN, dN);
        wi <= wi + 1; i <= 72; j <= 72; sN = 0; dN = 0;
      end else j <= i + 1;
    end else if (j == 71) begin i <= i + 1; j <= 72; end
    else j <= j + 1;
    singles <= sN;
    doubles <= dN;
  endrule

  rule finish (wi == 4);
    if (fails == 0) $display("ALL ECC TESTS PASSED");
    else $display("FAIL: %0d ECC TEST(S) FAILED", fails);
    $finish(0);
  endrule
endmodule

endpackage
