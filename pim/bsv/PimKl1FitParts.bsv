// PimKl1FitParts.bsv -- the SYNTHESIS-ONLY stand-ins the F5 fit puts in
// place of the machine bench's Bluesim-only parts.  OURS.
//
// bsv/kl1_fit_src.py turns a commit's PimKl1MachineTb.bsv into
// PimKl1FitMachine.bsv (mkFitMachine): the bench's script loop, its
// instruction boundary and the stage orchestration exactly as committed,
// around the committed mkKl1Pu, mkDStage and mkSStage; only these are
// swapped in:
//   pu_io_next / pu_io_emit / pu_io_kind / pu_mem_snooped (BDPI)
//                        -> FitIo: a script word in, an XOR fold out
//   mkPuMemBdpi (the C store)  -> mkPuMemNone (no main memory)
//   mkPimCU (the CU)     -> mkFitCu: the same PimCU interface over a small
//                           LUT-RAM test memory
// so that yosys and nextpnr see the PU and its D, A, R and S stages whole,
// with nothing pruned.  The CU itself is not in the fit: its caches are
// RegFiles read in the cycle the request arrives through a bypass queue,
// which on the ECP5 can be neither block RAM (registered read) nor, at
// 4 K x 4 words, LUT RAM; ref/pu/readme/f5_timing.md "The CU".
//
// mkFitCu keeps the committed CU's queues: its request queues are the kind
// the commit's mkPimCU has (FITREQQ: kl1_fit_src.py puts mkFIFOF for the
// CU milestone, whose CU took a request the cycle after, and
// mkSizedBypassFIFOF(2) from the pipeline's first step on, whose CU serves
// a request in the cycle it is made); it serves one request a cycle (D
// port, then R / S, then I, as mkPimCU) from the test memory and answers
// through a FIFO (registered, as mkPimCU's).  So a path from E's or R / S's
// address into the CU's serve rule in the same cycle is in the fit, but
// with a 256-cell LUT RAM where mkPimCU has a tag array, a 20-bit tag
// compare and a 4 K-word data array: the CU side of such a path is a
// lower bound (f5_timing.md "The CU").  Nothing here is run.  Lines marked SPORT exist only for commits whose PimCU has the R / S
// port (F5 pipeline second step on); kl1_fit_src.py drops them otherwise.
// Lines marked HARVARD exist only for commits whose mkPimCU serves the I
// port beside the D-cache (the CU's Harvard step, f5_cu.md "Harvard"):
// the I port then reads its own copy of the test memory (mI, written by
// every D write), so srvI fires in the same cycle as srvD or srvS; lines
// marked ONEPORT exist only for the others (kl1_fit_src.py).
package PimKl1FitParts;

import RegFile::*;
import FIFOF::*;
import SpecialFIFOs::*;
import PimKl1Pu::*;
import PimKl1Cu::*;

typedef 8 FitMemBits;        // the test memory: 256 cells (4096 did not place, f5_ulx3s.md)

interface FitIo;
  method ActionValue#(Bit#(64)) next;               // pu_io_next: the script word
  method Action emit(Bit#(64) a, Bit#(64) b);       // pu_io_emit
  method Action kind(Bit#(32) idx);                 // pu_io_kind
  method ActionValue#(Bit#(64)) snooped;            // pu_mem_snooped
endinterface

// no main memory behind the CU stand-in (the bench's load / clear)
module mkPuMemNone(PuMem);
  method ActionValue#(PV) read(Bit#(32) a);
    return PV { k: KNone, tag: 0, v: a };
  endmethod
  method Action write(Bit#(32) a, PV d) = noAction;
  method Action clear = noAction;
  method Action load = noAction;
endmodule

typedef enum { FI, FD, FS } FitPort deriving (Bits, Eq);

module mkFitCu(PimCU);
  RegFile#(Bit#(FitMemBits), PV) m <- mkRegFileFull;
  RegFile#(Bit#(FitMemBits), PV) mI <- mkRegFileFull;   // HARVARD
  Reg#(Bit#(64)) servedI <- mkReg(0);                    // HARVARD
  FIFOF#(MemReq) qI <- FITREQQ;
  FIFOF#(MemReq) qD <- FITREQQ;
  FIFOF#(MemReq) qS <- FITREQQ;           // SPORT
  FIFOF#(PV) rI <- mkFIFOF;
  FIFOF#(PV) rD <- mkFIFOF;
  FIFOF#(PV) rS <- mkFIFOF;               // SPORT
  Reg#(Bit#(64)) served <- mkReg(0);

  function Action serve(FIFOF#(MemReq) q, FIFOF#(PV) r);
    action
      let x = q.first; q.deq;
      if (x.op == MRead) r.enq(m.sub(truncate(x.a)));
      else if (x.op == MWrite || x.op == MWriteStack) begin   // a misc command (clear_D_Cache): no cache here
        m.upd(truncate(x.a), x.d);
        mI.upd(truncate(x.a), x.d);                       // HARVARD
      end
      served <= served + 1;
    endaction
  endfunction

  (* descending_urgency = "srvD, srvS, srvI" *)    // SPORT
  rule srvD; serve(qD, rD); endrule
  rule srvS; serve(qS, rS); endrule       // SPORT
  rule srvI; serve(qI, rI); endrule                     // ONEPORT
  rule srvI;                                            // HARVARD
    let x = qI.first; qI.deq;                           // HARVARD
    rI.enq(mI.sub(truncate(x.a)));                      // HARVARD
    servedI <= servedI + 1;                             // HARVARD
  endrule                                               // HARVARD

  function PuMemPort port(FIFOF#(MemReq) q, FIFOF#(PV) r);
    return (interface PuMemPort;
              method Action req(MemReq x) = q.enq(x);
              method ActionValue#(PV) resp;
                r.deq; return r.first;
              endmethod
            endinterface);
  endfunction

  interface iport = port(qI, rI);
  interface dport = port(qD, rD);
  interface sport = port(qS, rS);         // SPORT
  method ActionValue#(PV) peek(Bit#(32) a);
    return m.sub(truncate(a));
  endmethod
  method Bool idle = !qI.notEmpty && !qD.notEmpty && !qS.notEmpty && !rI.notEmpty && !rD.notEmpty && !rS.notEmpty;
  method Bool drained = !qI.notEmpty && !qD.notEmpty && !qS.notEmpty;
  method Action flush = noAction;
  method Action invalidateAll = noAction;
  method Action snoop(Bit#(32) a) = noAction;
  method Action clearCounts = noAction;
  method Bit#(64) count(Bit#(5) i) = served;            // ONEPORT
  method Bit#(64) count(Bit#(5) i) = served + servedI;  // HARVARD
endmodule

endpackage
