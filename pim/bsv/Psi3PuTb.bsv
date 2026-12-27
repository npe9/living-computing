// Psi3PuTb.bsv -- the lockstep bench (bsv/run_psi3_lockstep.sh).  It plays
// a script ref/psi3/kl0_bsv.py wrote from kl0_check's samples or kl0_count's
// runs: between two KL0 instructions the harness's pokes (OURS: the S stage's
// set-up, the model's side of memory and registers), then RUN entry.  From
// there the PU sequences itself: no poke comes inside an instruction.  Each
// word's record is printed for the comparison.
// Script word: [63:56] op, [55:48] index, [47:44] kind, [43:40] aux,
// [39:32] tag, [31:0] value (ref/pu/u4_lockstep.OP, and the ops from 16 up).
package Psi3PuTb;

import Vector::*;
import PimKl1Pu::*;
import Psi3Types::*;
import Psi3Seq::*;
import Psi3MBox::*;
import Psi3Pu::*;
import Psi3PuShow::*;

import "BDPI" function ActionValue#(Bit#(64)) psi3_script();
import "BDPI" function Action psi3_mem_clear();
import "BDPI" function Action psi3_mem_space(Bit#(32) n);

(* synthesize *)
module mkPsi3PuTb(Empty);
  Psi3MemPort mem <- mkPsi3MemFlat;
  Psi3MBox mbox <- mkPsi3MBox(mem);
  Psi3Pu pu <- mkPsi3Pu(mbox);
  Reg#(Bit#(32)) memA <- mkReg(0);
  Reg#(Bit#(20)) since <- mkReg(0);                   // cycles since the last script word

  // ref/psi3 stops an instruction at 200,000 words; a PU that never ends one
  // (an injection) ends the run here, short of the script's end
  rule hang (since == 'hfffff);
    $display("HANG");
    $finish(0);
  endrule

  rule show;
    let r <- pu.result;
    // a read's MDR and its record are one value
    PRes o = r;
    for (Integer i = 0; i < 8; i = i + 1)
      if (r.memr matches tagged Valid {.*, .v} &&& r.wr[i] matches tagged Valid .x &&& x.k == KNone)
        o.wr[i] = tagged Valid v;
    showPRes(o);
  endrule

  (* preempts = "play, waits" *)
  rule waits;
    since <= since + 1;
  endrule

  rule play (pu.idle);
    since <= 0;
    let w <- psi3_script;
    Bit#(8) op = w[63:56]; Bit#(8) idx = w[55:48]; Bit#(4) kk = w[47:44]; Bit#(4) aux = w[43:40];
    PV v = PV { k: unpack(truncate(kk)), tag: w[39:32], v: w[31:0] };
    case (op)
      0: begin $display("END words %0d cycles %0d", pu.words, pu.cycles); $finish(0); end
      1: begin pu.regs.reset; pu.start; mbox.trbClear; psi3_mem_clear; $display("RUN %0d", w[31:0]); end
      2, 3, 4, 5, 'h0d, 'h12: pu.regs.poke(op, idx, v);
      6: memA <= w[31:0];
      7: psi3_mem_write(memA, packPV(v));
      8: pu.sequencer.pokeCond(kk == 0 ? CNone : w[0] == 1 ? CTrue : CFalse);
      9: pu.sequencer.pokeCC(CCyc { k: aux == 0 ? TNone : TS, cyc: 0 });
      'h0a: pu.sequencer.pokeTdar(Tdar { k: kk == 0 ? TNone : TS, cyc: 0, b: w[39:32] });
      'h0b: pu.regs.pokeFlag(truncate(idx), kk == 0 ? Invalid : tagged Valid (w[0] == 1));
      'h13: pu.regs.pokeMode(unpack(w[1:0]));
      'h16: psi3_mem_space(w[31:0]);                 // the running process's memory, 80000000 up
      'h17: pu.start;                                // the instruction boundary
      'h18: pu.run(w[15:0], w[47:16]);
      'h19: mbox.trbClear;
      'h1a: mbox.trbPush(memA, v);
      default: begin $display("BAD script op %h", op); $finish(1); end
    endcase
  endrule
endmodule

endpackage
