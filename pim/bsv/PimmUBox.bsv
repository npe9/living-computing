// PimmUBox.bsv -- U4b stage 1 (ref/pu/readme/u4b.md): the held KL1
// control store as a box of the PIM/m core.  A request is one KL1-B
// instruction of a stage-1 kind; the box does the S stage's set-up (the
// D/A/R/S stand-in of ref/pu/setup.py, OURS there, for the forms below
// only), runs the held micro-routine on the Bluespec PU (PimKl1Pu.bsv's
// mkKl1Pu, unchanged) from the held decode table's start address to its
// 'end', and answers with the one An write the routine made.
//
// Only in the build with PIMM_U4B defined (bsv/PimmStages.bsv,
// bsv/run_u4b_compare.sh); the default build does not instantiate it.
//
// Files, relative to the simulator's working directory, written by
// ref/pu/u4b.py hex (from the held archive, gitignored): build/pu/wcs.hex
// and build/pu/tgt.hex (mkKl1Pu's), build/pu/u4b_dcode.hex (the decode
// entries of the stage-1 kinds: valid, form, EMO2, start).
//
// Anything the routine does that PimmCore has no place for is a loud
// refusal (resp.ok False, the reason in why), never a fall-back to the
// hand-written path:
//   1 the PU stopped (its stop bits in stop; e.g. 63 an An index over 63)
//   2 a memory read or write          3 an An write that is not a value
//   4 a second An write               5 an R / W register write
//   6 a flag write                    7 more than 16 words
//   8 'end' with no An write          9 no decode entry for the cell
// The stage-1 kinds' routines are one word each (ref/pu/check_pu.py:
// 31da, 31cd, 31ce, 31cf) and write An only.
package PimmUBox;

import RegFile::*;
import FIFO::*;
import FIFOF::*;
import Vector::*;
import PimmTypes::*;
import PimKl1Pu::*;

// ref/pu/u4b.py FORM: what the S stage leaves in MDR1
typedef enum { UFNone, UFY, UFC16, UFA24 } UForm deriving (Bits, Eq);

typedef struct {
  Cell ins;       // the instruction cell
  Cell y;         // A[y] (PimmRegs r), for the form 'y'
} UReq deriving (Bits);

typedef struct {
  Bool ok;
  Bit#(8) n; Cell w;          // the An write
  Bit#(16) start;             // the entry
  Bit#(8) words;              // held words run
  Bit#(16) upc;               // the last word run (a refusal's)
  Bit#(4) why;
  Bit#(96) stop;
} UResp deriving (Bits);

interface PimmUBox;
  method Action req(UReq r);
  method ActionValue#(UResp) resp;
endinterface

// Stage 1: no memory behind the PU.  A read answers "never written" (the
// PU's POISON); a write is caught from the PU's result (PuRes.memw) and
// refused there.  Stage 2's CU adapter onto PimmMem goes here.
// (F5 CU, 2026-12-22: the PU's port is split-phase, PuMemPort; a read is
// answered the next cycle.)
module mkUBoxNoMem(PuMemPort);
  FIFOF#(PV) ans <- mkFIFOF;
  method Action req(MemReq r);
    if (r.op == MRead) ans.enq(pvNone);
  endmethod
  method ActionValue#(PV) resp;
    ans.deq; return ans.first;
  endmethod
endmodule

function Bit#(32) sx16(Bit#(16) v) = signExtend(v);

(* synthesize *)
module mkPimmUBox(PimmUBox);
  PuMemPort nomem <- mkUBoxNoMem;
  Kl1Pu   pu    <- mkKl1Pu(nomem);
  RegFile#(Bit#(9), Bit#(32)) dcode <- mkRegFileFullLoad("build/pu/u4b_dcode.hex");
  FIFOF#(UReq) inQ  <- mkFIFOF;
  FIFO#(UResp) outQ <- mkFIFO;
  Reg#(UInt#(2)) ph    <- mkReg(0);
  Reg#(Bit#(16)) start <- mkRegU;
  Reg#(Bit#(8))  words <- mkReg(0);
  Reg#(Maybe#(Tuple2#(Bit#(8), Cell))) aw <- mkReg(Invalid);

  let r = inQ.first;
  // the D stage: class 2 (GMI, tag 22) or 3 (KLB, tag 23), the opcode byte
  Bool known = r.ins.tag == 8'h22 || r.ins.tag == 8'h23;
  Bit#(9) idx = { r.ins.tag[0], r.ins.val[31:24] };
  Bit#(32) d = dcode.sub(idx);
  UForm form = unpack(d[25:24]);
  Bit#(8) emo2 = zeroExtend(d[21:16]);

  function Action answer(Bool ok, Bit#(8) n, Cell w, Bit#(16) u, Bit#(4) why, Bit#(96) s, Bit#(8) k);
    action
      outQ.enq(UResp { ok: ok, n: n, w: w, start: start, words: k, upc: u, why: why, stop: s });
      inQ.deq;
      ph <= 0;
    endaction
  endfunction

  rule reset0 (ph == 0 && inQ.notEmpty);
    pu.reset;
    ph <= 1;
  endrule

  // the S stage (setup.setup for the four forms): IR, MDR1; nothing else
  // is set up (TDAR none, the chain reports cleared: reset does both)
  rule sStage (ph == 1);
    if (!known || d[31] == 0) begin
      start <= 0;
      outQ.enq(UResp { ok: False, n: 0, w: ?, start: 0, words: 0, upc: 0, why: 9, stop: 0 });
      inQ.deq;
      ph <= 0;
    end
    else begin
      pu.pokeIr(pv(r.ins.tag, r.ins.val), False);
      case (form)
        UFY:   pu.pokeWr(wMDR1, pv(r.y.tag, r.y.val));
        UFC16: pu.pokeWr(wMDR1, pv(emo2, sx16(r.ins.val[15:0])));
        UFA24: pu.pokeWr(wMDR1, pv(emo2, zeroExtend(r.ins.val[23:0])));
        default: noAction;
      endcase
      start <= d[15:0];
      words <= 0;
      aw <= Invalid;
      ph <= 2;
    end
  endrule

  rule go (ph == 2);
    pu.exec(start, False);
    ph <= 3;
  endrule

  // one word's result: collect the An write, refuse anything else
  rule word (ph == 3);
    let x <- pu.result;
    Bit#(8) k = words + 1;
    words <= k;
    Bit#(4) why = 0;
    Maybe#(Tuple2#(Bit#(8), Cell)) a = aw;
    for (Integer i = 0; i < 4; i = i + 1)
      if (x.regw[i] matches tagged Valid .e) begin
        if (e.n == NA) begin
          if (e.v.k != KVal) why = 3;
          else if (isValid(a)) why = 4;
          else a = tagged Valid tuple2(e.i, mkCell(e.v.tag, e.v.v));
        end
        else why = 5;
      end
    if (isValid(x.memr) || isValid(x.memw)) why = 2;
    if (isValid(x.flagw)) why = 6;
    if (x.stop != 0) why = 1;
    aw <= a;
    if (why != 0) answer(False, 0, ?, x.upc, why, x.stop, k);
    else if (x.next matches tagged Valid .nx) begin
      if (k >= 16) answer(False, 0, ?, x.upc, 7, 0, k);
      else pu.exec(nx, True);
    end
    else if (a matches tagged Valid {.n, .w}) answer(True, n, w, x.upc, 0, 0, k);
    else answer(False, 0, ?, x.upc, 8, 0, k);
  endrule

  method Action req(UReq q) = inQ.enq(q);
  method ActionValue#(UResp) resp;
    outQ.deq;
    return outQ.first;
  endmethod
endmodule

endpackage
