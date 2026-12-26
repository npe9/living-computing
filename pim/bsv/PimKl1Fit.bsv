// PimKl1Fit.bsv -- the SYNTHESIS-ONLY top of the F5 fit and timing flow
// (bsv/run_kl1_fit.sh, ref/pu/readme/f5_timing.md).  OURS.
//
// Not a board design and not run anywhere.  mkFitMachine is the committed
// machine bench (PimKl1MachineTb.bsv, transformed by bsv/kl1_fit_src.py:
// the PU, the D / A / R / S stages and the bench's orchestration rules as
// committed), with the BDPI calls replaced by a 64-bit script input and an
// XOR fold of every word the bench would emit, so that nothing is pruned.
// The data memory is mkFitCu (PimKl1FitParts.bsv), not the CU.
package PimKl1Fit;

import PimKl1FitParts::*;
import PimKl1FitMachine::*;

interface Kl1Fit;
  (* always_ready *) method Action script(Bit#(64) w);   // the driver's next script word
  (* always_ready *) method Bit#(64) digest;             // the XOR fold of every emitted word
endinterface

(* synthesize *)
module mkKl1Fit(Kl1Fit);
  RWire#(Bit#(64)) inW <- mkRWire;
  Reg#(Bit#(64)) dig <- mkReg(0);
  Reg#(Bit#(64)) kd <- mkReg(0);

  FitIo io = (interface FitIo;
                method ActionValue#(Bit#(64)) next if (inW.wget matches tagged Valid .w);
                  return w;
                endmethod
                method Action emit(Bit#(64) a, Bit#(64) b);
                  dig <= { dig[62:0], dig[63] } ^ a ^ b;
                endmethod
                method Action kind(Bit#(32) i);
                  kd <= { kd[62:0], kd[63] } ^ zeroExtend(i);
                endmethod
                method ActionValue#(Bit#(64)) snooped if (inW.wget matches tagged Valid .w);
                  return w;
                endmethod
              endinterface);
  Empty m <- mkFitMachine(io);

  method Action script(Bit#(64) w) = inW.wset(w);
  method Bit#(64) digest = dig ^ kd;
endmodule

endpackage
