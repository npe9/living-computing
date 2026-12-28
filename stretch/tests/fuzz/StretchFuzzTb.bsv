// StretchFuzzTb.bsv -- the one testbench of tests/fuzz_cpu.py.
//
// It holds no program.  fz_next() (fuzz_model.cpp, in C++) hands it one
// word to load a clock, then the start address; fz_done() is told how the run
// ended.  The C++ side forks at the first fz_next(), so every program starts
// from the same power-on state of the whole model, and reads the storage
// arrays itself at the end.  Built outside bsv/, in tests/build-fuzz/.
package StretchFuzzTb;

import StretchTypes::*;
import StretchStorage::*;
import StretchCore::*;

// {kind 2, address 18, data 64}: kind 1 load, 2 start (data = half-word), 3 cap (data = clocks,
// and in its bits 32-35 the look-ahead levels to disable, console keys F52-F55)
import "BDPI" function ActionValue#(Bit#(96)) fz_next();
import "BDPI" function Action fz_reg(Bit#(32) i, Bit#(64) v);
import "BDPI" function Action fz_done(Bit#(32) halted, Bit#(32) pc, Bit#(32) irq, Bit#(32) cycles);

(* synthesize *)
module mkStretchFuzzTb(Empty);
  StretchCore core <- mkStretchCore;
  Reg#(Bit#(4))  phase  <- mkReg(0);
  Reg#(Bit#(32)) cap    <- mkReg(20000);
  Reg#(Bit#(32)) cycles <- mkReg(0);
  Reg#(Bit#(32)) settle <- mkReg(0);
  Reg#(Bit#(6))  regNo  <- mkReg(0);
  Reg#(Bool)     hlt    <- mkReg(False);
  Reg#(Bit#(32)) pc     <- mkReg(0);
  Reg#(Bool)     irq    <- mkReg(False);
  // The word from fz_next() is held a clock: the loader's writeWord and
  // setPC are then in different rules, as in gen_tb.py's bench.
  Reg#(Maybe#(Bit#(96))) held <- mkReg(tagged Invalid);

  rule fetch (phase == 0 && !isValid(held));
    let w <- fz_next();
    held <= tagged Valid w;
  endrule
  rule load (phase == 0 &&& held matches tagged Valid .w &&& w[95:94] == 1 &&& core.mem.writeReady());
    if (w[81:64] == 4) core.mem.loadWord4(w[63:0]);
    else core.mem.writeWord(w[81:64], w[63:0]);
    held <= tagged Invalid;
  endrule
  rule setCap (phase == 0 &&& held matches tagged Valid .w &&& w[95:94] == 3);
    cap <= w[31:0];
    core.disableLookahead(w[35:32]);
    held <= tagged Invalid;
  endrule
  // Storage has taken everything before the program starts.
  rule drain (phase == 0 &&& held matches tagged Valid .w &&& w[95:94] == 2 &&& !core.mem.storesPending());
    phase <= 1;
  endrule
  rule setStart (phase == 1);
    core.setPC(truncate(validValue(held)));
    core.start();
    phase <= 2;
  endrule

  rule run (phase == 2 && !core.halted() && cycles < cap);
    cycles <= cycles + 1;
  endrule
  rule afterRun (phase == 2 && (core.halted() || cycles == cap));
    hlt <= core.halted();
    pc  <= zeroExtend(core.getPC());
    irq <= core.mem.irqEnabled();
    phase <= 3;
  endrule
  rule stopRun (phase == 3);
    core.stop();
    phase <= 4;
  endrule
  rule settling (phase == 4);
    settle <= settle + 1;
    if ((settle > 24 && !core.mem.storesPending()) || settle > 400) phase <= 5;
  endrule
  rule regReq (phase == 5);
    core.mem.readWordReq(zeroExtend(regNo));
    phase <= 6;
  endrule
  rule regResp (phase == 6 && core.mem.responseReady());
    let v <- core.mem.readWordResp();
    fz_reg(zeroExtend(regNo), v);
    regNo <= regNo + 1;
    phase <= regNo == 31 ? 7 : 5;
  endrule
  rule finish (phase == 7);
    fz_done(hlt ? 1 : 0, pc, irq ? 1 : 0, cycles);
    phase <= 8;
  endrule
endmodule

endpackage
