// PimKl1CuClearTb.bsv -- F5 clear_D_Cache (2026-12-29): a directed Bluesim
// test of the CU's misc unit (bsv/PimKl1Cu.bsv mkPimCU), run by
// bsv/run_cu_clear.sh (in run_tests.sh).  ref/pu/readme/f5_cu.md
// "clear_D_Cache".
//
// TR-709 (the PIM/m cache chip): set_misc_command "set misc_command code in
// Command Register (MCR)" (PDF p. 15, printed 14); execute_misc_write
// "execute command which is set in MCR using address data from address bus
// and data from data bus" (PDF p. 16, printed 15); MCR 02 clear_D_Cache
// "invalidate date of DCM according to data of address bus, if the data of
// the block is renewed, the data is written back to main memory" (PDF p. 17,
// printed 16; code 00010 in Table 2, PDF p. 25).  The held new_module
// (1edc-1ede) issues it over a module's code after writing it, so that the
// I-cache, which refills from main memory, fetches the new code.
//
// The cases, each on its own line of the D-cache, the CU otherwise idle (no
// bench flush between, unlike the machine bench, whose flush before an event
// would hide a missing write-back):
//   A  new_module's case: old code in main memory, new code written through
//      the D-cache (a dirty line), set_misc_command 02, execute_misc_write at
//      the line; then four I fetches get the NEW words, count 18 stays 0,
//      the clear wrote the line back (counts 24, 25), took main memory for
//      a store-back (14 busy cycles beyond its first), and a D read of the
//      line is then a miss (the line was dropped) that reads the new word.
//   B  the same with no clear: the I fetch gets the OLD words from main
//      memory and count 18 counts the 4 stale words (the check the boot's
//      runs use: f5_machine prints it).
//   C  a clean line: cleared, no write-back; the next D read misses.
//   D  another tag at the line's index: nothing (the held line stays, dirty,
//      main memory old).
//   E  an MCR code the CU does not model (19, IPC): count 27, nothing else.
//   F  MCR 03 (the long new_module's, 2026-12-30; INFERENCE: the line at the
//      address's index whatever its tag): a dirty line of another tag at
//      the index is written back and dropped (counts 24, 25, 28); then the
//      I fetch of that line gets its new words from main memory.
//
// Injections, OBSERVED (bsv/run_cu_clear.sh --inject, 2026-12-30; every
// other check passed):
//   cu_clear_off    (the clear finds no line: a silent no-op, 02 and 03):
//                   18 FAIL: A's counts 25 and 13, its main-memory word, its
//                   4 I fetches (the old words), its count 18 (4), its
//                   D-read miss (a hit); C's D-read miss; F's count 25, its
//                   main-memory word, its 4 I fetches, its count 18 (4), its
//                   D-read miss
//   cu_clear_no_wb  (the line dropped, not written back): 12 FAIL: A's
//                   main-memory word, A's 4 I fetches, A's D read (the old
//                   word); F's main-memory word, its 4 I fetches, its D read
//                   (the old word); count 18 does not see it (the dirty
//                   line is gone)
//   cu_clear_idx_tag (MCR 03 tag-matched, as 02): 8 FAIL: F's count 25, its
//                   main-memory word, its 4 I fetches, its count 18 (4), its
//                   D-read miss
//   cu_i_through_d  (the I refill through the D-cache, the model before this
//                   step): 4 FAIL: B's 4 I fetches (the new words)
package PimKl1CuClearTb;

import StmtFSM::*;
import Vector::*;
import PimKl1Pu::*;
import PimKl1Cu::*;

(* synthesize *)
module mkPimKl1CuClearTb(Empty);
  PimCU cu <- mkPimCU;
  Reg#(UInt#(16)) fails <- mkReg(0);
  Reg#(UInt#(16)) passes <- mkReg(0);
  Reg#(Bit#(32)) i <- mkReg(0);
  Vector#(29, Reg#(Bit#(64))) c0 <- replicateM(mkReg(0));   // counts at a case's start

  function PV oldW(Bit#(32) a) = pv('h10, 'hA000_0000 | a);
  function PV newW(Bit#(32) a) = pv('h11, 'hB000_0000 | a);
  function Bool same(PV x, PV y) = x.k == y.k && x.tag == y.tag && x.v == y.v;

  function Action check(String what, Bool ok);
    action
      if (ok) begin passes <= passes + 1; $display("PASS %s", what); end
      else begin fails <= fails + 1; $display("FAIL %s", what); end
    endaction
  endfunction
  function Action checkPV(String what, PV got, PV want);
    action
      if (same(got, want)) passes <= passes + 1;
      else begin
        fails <= fails + 1;
        $display("FAIL %s: got %h:%h kind %0d, want %h:%h", what, got.tag, got.v, pack(got.k), want.tag, want.v);
      end
    endaction
  endfunction
  function Bit#(64) d(Integer k) = cu.count(fromInteger(k)) - c0[k];
  function Action checkD(String what, Integer k, Bit#(64) want);
    action
      if (d(k) == want) passes <= passes + 1;
      else begin fails <= fails + 1; $display("FAIL %s: count %0d moved %0d, want %0d", what, k, d(k), want); end
    endaction
  endfunction
  Reg#(UInt#(6)) j <- mkReg(0);
  // the counts, one a cycle (count is one port)
  Stmt snap = seq
    for (j <= 0; j < 29; j <= j + 1) action c0[j] <= cu.count(pack(truncate(j))); endaction
  endseq;

  // main memory: the line at a holds the old words
  function Stmt oldLine(Bit#(32) a) = seq
    for (i <= 0; i < 4; i <= i + 1) action pu_mem_write(a + i, packCell(oldW(a + i))); endaction
  endseq;
  function Stmt dWriteLine(Bit#(32) a) = seq
    for (i <= 0; i < 4; i <= i + 1) cu.dport.req(MemReq { op: MWrite, a: a + i, d: newW(a + i) });
    await(cu.idle);
  endseq;
  function Stmt clearAt(Bit#(5) code, Bit#(32) a) = seq
    cu.dport.req(MemReq { op: MSetMisc, a: 0, d: pv('h10, zeroExtend(code)) });
    cu.dport.req(MemReq { op: MExecMiscW, a: a, d: pv('h10, 0) });
    await(cu.idle);
  endseq;
  function Stmt iFetch(String what, Bit#(32) a, Bool wantNew) = seq
    for (i <= 0; i < 4; i <= i + 1) seq
      cu.iport.req(MemReq { op: MRead, a: a + i, d: pvNone });
      action
        let v <- cu.iport.resp;
        checkPV(what, v, wantNew ? newW(a + i) : oldW(a + i));
      endaction
    endseq
    await(cu.idle);
  endseq;
  function Stmt dRead(String what, Bit#(32) a, PV want) = seq
    cu.dport.req(MemReq { op: MRead, a: a, d: pvNone });
    action let v <- cu.dport.resp; checkPV(what, v, want); endaction
    await(cu.idle);
  endseq;

  Bit#(32) la = 'h0001_2000;    // A
  Bit#(32) lb = 'h0001_3010;    // B
  Bit#(32) lc = 'h0001_4020;    // C
  Bit#(32) ld = 'h0001_5030;    // D, and ld + 'h1000: the same index, another tag
  Bit#(32) le = 'h0001_6040;    // E
  Bit#(32) lf = 'h0001_7050;    // F, cleared by index from lf + 'h3000 (another tag)

  mkAutoFSM(seq
    pu_mem_clear;
    oldLine(la); oldLine(lb); oldLine(lc); oldLine(ld); oldLine(le);
    await(cu.idle);                                   // the reset sweep

    // A: new code written, cleared, fetched
    dWriteLine(la);
    snap;
    clearAt(2, la);
      checkD("A clear_D_Cache counted (24)", cClrD, 1);
      checkD("A the dirty line written back (25)", cClrWb, 1);
      checkD("A the store-back's busy cycles beyond the first (13)", cStall, 14);
      checkD("A set_misc_command counted (26)", cMiscSet, 1);
    action
      Bit#(64) m <- pu_mem_read(la + 3);
      check("A main memory holds the new word after the clear", m == packCell(newW(la + 3)));
    endaction
    snap;
    iFetch("A I fetch after clear_D_Cache gets the new code", la, True);
      checkD("A no stale I-refill word (18)", cIFromD, 0);
      checkD("A one I miss", cIMiss, 1);
    snap;
    dRead("A D read after the clear gets the new word", la + 1, newW(la + 1));
    checkD("A that D read is a miss: the line was dropped", cDRMiss, 1);

    // B: no clear: the I-cache refills the old code from main memory
    dWriteLine(lb);
    snap;
    iFetch("B I fetch with no clear gets main memory's old words", lb, False);
    checkD("B count 18 counts the 4 stale words", cIFromD, 4);

    // C: a clean line
    dRead("C D read (a miss, a clean line)", lc, oldW(lc));
    snap;
    clearAt(2, lc);
      checkD("C clear_D_Cache counted", cClrD, 1);
      checkD("C a clean line is not written back", cClrWb, 0);
      checkD("C no busy cycles", cStall, 0);
    snap;
    dRead("C D read after the clear", lc, oldW(lc));
    checkD("C that D read is a miss", cDRMiss, 1);

    // D: another tag at the index: nothing
    dWriteLine(ld);
    snap;
    clearAt(2, ld + 'h1000);
    checkD("D clear_D_Cache counted", cClrD, 1);
    checkD("D the held line (another tag) not written back", cClrWb, 0);
    action
      Bit#(64) m <- pu_mem_read(ld);
      check("D main memory still old", m == packCell(oldW(ld)));
    endaction
    snap;
    dRead("D the held line still there", ld, newW(ld));
    checkD("D that D read is a hit", cDRHit, 1);

    // E: an MCR code not modelled
    dWriteLine(le);
    snap;
    clearAt('h19, le);
      checkD("E not modelled counted (27)", cMiscOther, 1);
      checkD("E no clear", cClrD, 0);
      checkD("E nothing written back", cClrWb, 0);

    // F: MCR 03, the line at the index, whatever its tag
    oldLine(lf);
    dWriteLine(lf);
    snap;
    clearAt(3, lf + 'h3000);
    checkD("F a clear counted (24)", cClrD, 1);
    checkD("F by index (28)", cClrIdx, 1);
    checkD("F the other tag's dirty line written back (25)", cClrWb, 1);
    action
      Bit#(64) m <- pu_mem_read(lf + 2);
      check("F main memory holds the new word", m == packCell(newW(lf + 2)));
    endaction
    snap;
    iFetch("F I fetch after the index clear gets the new code", lf, True);
    checkD("F no stale I-refill word (18)", cIFromD, 0);
    dRead("F D read after the clear", lf, newW(lf));
    checkD("F that D read is a miss: the line was dropped", cDRMiss, 1);

    $display("cu_clear: %0d checks passed, %0d failed", passes, fails);
    if (fails == 0) $display("cu_clear: PASS");
  endseq);
endmodule

endpackage
