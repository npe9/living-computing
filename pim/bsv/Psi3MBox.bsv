// Psi3MBox.bsv -- the memory box: E's split-phase port onto the memory unit,
// with the trail buffer (docs/psi3_hw_spec.md 5).  A binding write (CCF 18-1b,
// unify_write) pushes the cell's ADDRESS, undo (05) pops it and writes the
// cell a word made from the address, reset_TRB (06) empties it.  Address
// entries are PRINTED for the PIM/m CU (TR-709 PDF p. 26 Table 3 "Trail
// Buffer 16 entry x 32 bit"; PDF p. 10 "the address data pops to the address
// bus from TRBDR, and the variable is reset by the address data"), which
// PSI-III shares by INFERENCE (docs/pimm_pipeline_spec.md section 8).  The
// reset word's tag is not printed: lundf in the local stack, gundf elsewhere
// (INFERENCE, as ref/psi3/kl0_count.py trb_reset_word).  Until 2026-12-29 an
// entry also held the cell's old word (OURS).
package Psi3MBox;

import FIFOF::*;
import RegFile::*;
import PimKl1Pu::*;
import Psi3Types::*;

// OURS: the papers print 16 entries (TR-709 and the thesis) and 32 (Giho91).
// The counted boot never holds more than 10; one method of the held census,
// which kl0_count lets run with no reset, holds 1,818
typedef Bit#(11) TIx;
typedef 2048 TrbSize;

// the word undo writes at a (kl0_count.trb_reset_word): {lundf, a} in the
// local stack c0000000 up to the trail e0000000, {gundf, a} elsewhere
function PV trbResetWord(Bit#(32) a);
  Bit#(8) t = (a >= 'hc0000000 && a < 'he0000000) ? 'h05 : 'h04;   // lundf : gundf
  return pv(t, a);
endfunction

// the memory unit behind the box: XRead answers the cell; writes answer nothing
interface Psi3MemPort;
  method Action req(XOp op, Bit#(32) a, PV d);
  method ActionValue#(PV) resp;
endinterface

interface Psi3MBox;
  method Action req(XOp op, Bit#(32) a, PV d);
  method ActionValue#(PV) data;                       // a read's answer
  method Bit#(16) depth;                               // read_TRB_top
  method Maybe#(Tuple2#(Bit#(32), PV)) newest;        // what undo would write
  method Action trbClear;
  method Action trbPush(Bit#(32) a);
endinterface

module mkPsi3MBox#(Psi3MemPort mem)(Psi3MBox);
  RegFile#(TIx, Bit#(32)) ta <- mkRegFileFull;
  Reg#(Bit#(16)) n <- mkReg(0);
  TIx top = truncate(n - 1);

  method Action req(XOp op, Bit#(32) a, PV d);
    case (op)
      XRead, XWrite, XWriteStack: mem.req(op, a, d);
      XUnify: begin mem.req(XWrite, a, d); ta.upd(truncate(n), a); n <= n + 1; end
      XUndo: begin mem.req(XWrite, ta.sub(top), trbResetWord(ta.sub(top))); n <= n - 1; end
      XReset: n <= 0;
    endcase
  endmethod
  method ActionValue#(PV) data;
    let v <- mem.resp;
    return v;
  endmethod
  method Bit#(16) depth = n;
  method Maybe#(Tuple2#(Bit#(32), PV)) newest = n == 0 ? Invalid : tagged Valid tuple2(ta.sub(top), trbResetWord(ta.sub(top)));
  method Action trbClear = n._write(0);
  method Action trbPush(Bit#(32) a);
    ta.upd(truncate(n), a); n <= n + 1;
  endmethod
endmodule

// BLUESIM ONLY (Psi3PuMem.c): ref/psi3's flat memory, a hit's one-cycle answer
import "BDPI" function Action psi3_mem_write(Bit#(32) a, Bit#(64) d);
import "BDPI" function ActionValue#(Bit#(64)) psi3_mem_read(Bit#(32) a);
function Bit#(64) packPV(PV d);
  Bit#(4) kk = zeroExtend(pack(d.k));
  return {20'b0, kk, d.tag, d.v};
endfunction
module mkPsi3MemFlat(Psi3MemPort);
  FIFOF#(PV) rs <- mkFIFOF;
  method Action req(XOp op, Bit#(32) a, PV d);
    if (op == XRead) begin
      let o <- psi3_mem_read(a);
      rs.enq(PV { k: unpack(o[42:40]), tag: o[39:32], v: o[31:0] });
    end
    if (op != XRead) psi3_mem_write(a, packPV(d));
  endmethod
  method ActionValue#(PV) resp;
    rs.deq; return rs.first;
  endmethod
endmodule

endpackage
