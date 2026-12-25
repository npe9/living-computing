// StretchMemCycleTest.bsv -- the memory unit's cycle and read time, measured
// on mkMBCU alone (fidelity_plan.md A11a).  Run by tests/run_memcycle_test.sh.
//
// A request is offered on every clock that `canAccept` allows it, so the
// spacing between accepted requests IS the unit's cycle.
//   phase 0  reads of one unit (words 100, 104, 108 ...)
//   phase 1  writes of one unit
//   phase 2  reads of four consecutive words: one a clock (Buchholz p.206,
//            "one every 0.3 usec"), and the fifth waits out unit 0's cycle
//   phase 3  one read, put -> the response waiting in the MBCU
//
// EXPECTED, from the pages (fidelity_plan.md A11a has the derivation): a
// unit is reselected 7 clocks (2.1 us) after it was last selected: the
// Busy trigger's 1800 ns (R23-9732 printed 1-3) and one bus slot.
package StretchMemCycleTest;

import StretchTypes::*;
import StretchMemory::*;

(* synthesize *)
module mkMemCycleTb(Empty);
  MBCU mbcu <- mkMBCU;
  Reg#(Bit#(32)) clk   <- mkReg(0);
  Reg#(Bit#(32)) last  <- mkReg(0);
  Reg#(Bit#(32)) first <- mkReg(0);
  Reg#(Bit#(3))  phase <- mkReg(0);
  Reg#(Bit#(4))  n     <- mkReg(0);
  Reg#(Bit#(32)) fails <- mkReg(0);
  Reg#(Bit#(5))  idle  <- mkReg(20);

  rule tick; clk <= clk + 1; endrule

  rule settle (idle != 0); idle <= idle - 1; endrule

  // Responses are taken as they come (all on tag 1), except phase 3's.
  rule take ((phase != 3 || idle != 0) && mbcu.respReady(1));
    let x <- mbcu.takeResp(1);
  endrule

  function Action check(String what, Bit#(32) got, Bit#(32) want) = action
    $display("%s %s: %0d clocks (want %0d)", got == want ? "ok  " : "BAD ", what, got, want);
    if (got != want) fails <= fails + 1;
  endaction;

  WordAddr a = (phase == 2) ? 100 + zeroExtend(n) : 100 + (zeroExtend(n) << 2);

  rule drive (phase < 3 && idle == 0 && mbcu.canAccept(a));
    mbcu.put(MemReq{ write: phase == 1, addr: a, data: 0, tag: 1, flip: 0 });
    last <= clk;
    if (n == 0) first <= clk;
    if (phase < 2 && n != 0) check(phase == 0 ? "read,  same unit" : "write, same unit", clk - last, 7);
    if (phase == 2 && n != 0 && n < 4) check("read, next unit", clk - last, 1);
    if (phase == 2 && n == 4) check("fifth read, back at the first unit", clk - first, 7);
    if (n == 4) begin n <= 0; phase <= phase + 1; idle <= 20; end
    else n <= n + 1;
  endrule

  rule one (phase == 3 && idle == 0 && n == 0);
    mbcu.put(MemReq{ write: False, addr: 100, data: 0, tag: 1, flip: 0 });
    last <= clk; n <= 1;
  endrule
  rule oneBack (phase == 3 && n == 1 && mbcu.respReady(1));
    check("put -> response waiting in the MBCU", clk - last, 7);
    phase <= 4;
  endrule

  rule done (phase == 4);
    if (fails == 0) $display("PASS: the memory unit's cycle"); else $display("%0d FAILED", fails);
    $finish(fails == 0 ? 0 : 1);
  endrule
endmodule
endpackage
