// Psi3MBox.bsv -- the memory box: E's split-phase port onto the memory unit,
// with the trail buffer (docs/psi3_hw_spec.md 5).  A binding write (CCF 18-1b,
// unify_write) pushes the buffer, undo (05) takes the newest entry back,
// reset_TRB (06) empties it.  An entry holds the cell's address and the word
// it held before (OURS, as kl0_count.py: the papers name the address alone).
package Psi3MBox;

import FIFOF::*;
import RegFile::*;
import PimKl1Pu::*;
import Psi3Types::*;

// OURS: the papers print 16 entries (thesis, PSI-III) and 32 (PIM/m).  The
// counted boot never holds more than 10; one method of the held census, which
// kl0_count lets run with no reset, holds 1,818
typedef Bit#(11) TIx;
typedef 2048 TrbSize;

// the memory unit behind the box: XRead answers the cell, XUnify writes and
// answers the word the cell held; writes answer nothing
interface Psi3MemPort;
  method Action req(XOp op, Bit#(32) a, PV d);
  method ActionValue#(PV) resp;
endinterface

interface Psi3MBox;
  method Action req(XOp op, Bit#(32) a, PV d);
  method ActionValue#(PV) data;                       // a read's answer
  method Bit#(16) depth;                               // read_TRB_top
  method Maybe#(Tuple2#(Bit#(32), PV)) newest;        // what undo would write (its word known)
  method Bool ready;                                  // no unify_write's old word is outstanding
  method Action trbClear;
  method Action trbPush(Bit#(32) a, PV old);
endinterface

module mkPsi3MBox#(Psi3MemPort mem)(Psi3MBox);
  RegFile#(TIx, Bit#(32)) ta <- mkRegFileFull;
  RegFile#(TIx, PV) td <- mkRegFileFull;
  // the latest old word to arrive, on its way into td: the word that undoes a
  // write right after it finds it here
  Array#(Reg#(Maybe#(Tuple2#(TIx, PV)))) hold <- mkCReg(3, Invalid);
  Reg#(Bit#(16)) n <- mkReg(0);
  FIFOF#(Maybe#(TIx)) order <- mkUGFIFOF;         // the answers due: a read's, or an entry's old word
  Array#(Reg#(Bit#(2))) due <- mkCReg(2, 0);          // old words outstanding
  TIx top = truncate(n - 1);
  PV newestOld = hold[1] matches tagged Valid {.i, .v} &&& i == top ? v : td.sub(top);

  rule oldWord (order.notEmpty && isValid(order.first));
    let v <- mem.resp;
    hold[0] <= tagged Valid tuple2(validValue(order.first), v);
    order.deq;
    due[0] <= due[0] - 1;
  endrule
  rule fill (hold[2] matches tagged Valid {.i, .v});
    td.upd(i, v);
  endrule

  method Action req(XOp op, Bit#(32) a, PV d) if (order.notFull);
    case (op)
      XRead: begin mem.req(op, a, d); order.enq(tagged Invalid); end
      XWrite, XWriteStack: mem.req(op, a, d);
      XUnify: begin
        mem.req(op, a, d);
        ta.upd(truncate(n), a); n <= n + 1;
        order.enq(tagged Valid truncate(n)); due[1] <= due[1] + 1;
      end
      XUndo: begin mem.req(XWrite, ta.sub(top), newestOld); n <= n - 1; end
      XReset: n <= 0;
    endcase
  endmethod
  method ActionValue#(PV) data if (order.notEmpty && !isValid(order.first));
    order.deq;
    let v <- mem.resp;
    return v;
  endmethod
  method Bit#(16) depth = n;
  method Maybe#(Tuple2#(Bit#(32), PV)) newest = n == 0 ? Invalid : tagged Valid tuple2(ta.sub(top), newestOld);
  method Bool ready = due[1] == 0;
  method Action trbClear = n._write(0);
  method Action trbPush(Bit#(32) a, PV old);
    ta.upd(truncate(n), a); hold[1] <= tagged Valid tuple2(truncate(n), old); n <= n + 1;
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
    if (op == XRead || op == XUnify) begin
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
