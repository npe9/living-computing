// PimKl1Cu.bsv -- F5 CU milestone: the PIM/m memory unit (the CU) under the
// Bluespec PU.  Sources and the label of every parameter:
// ref/pu/readme/f5_cu.md "Parameters".
//
// What is documented (cited): a 1 K-word instruction cache and a 4 K-word
// data cache of 40-bit words (M92 p. 426, Fig. 2), both direct-mapped, no
// coherence protocol (TR659 p. 7 Table 4, OV92 p. 63 Table 4); the R stage
// reads operands from the data cache (M92 p. 428).  The same CU (1 K / 4 K
// direct-mapped, 610 K transistors, 1 um) is PSI-III's (Nakashima's 1991
// thesis, p. 123).
// What is INFERENCE (from PSI-I / PSI-II in the thesis, and the held
// microcode): 4-word lines; store back (write back) with write allocate;
// write_stack (CCF 16 / 17) at a line's first word allocates the line with
// no block load, elsewhere it is a plain write; a block load of BLOCK
// machine cycles; the victim's store-back after the block load.
// What is OURS: hits answer the next cycle; the I-cache refills through the
// data cache and a data-cache write drops the I-cache line holding the
// address (the coherence the held software would otherwise have to do,
// f5_cu.md "I / D"); the devices' writes to main memory (the driver's, at
// the idle goal) drop the lines holding them; flush (the bench, before the
// driver looks at memory) and invalidate-all (a memory loaded whole).
//
// Main memory is the Bluesim C store of PimKl1PuMem.c (OURS), read and
// written a line at a time by the CU only.  The functional effect of a
// request (fill, store-back, the word) happens when it is served; its
// timing is a count of machine cycles (one Bluesim cycle each) during which
// the CU answers nothing and serves nothing more.
//
// Bench instrumentation (OURS, like PV's kinds): per-word valid bits in a
// data-cache line, so that a line write_stack allocated without a block
// load stores back only the words written; the hardware has none, and the
// count of lines stored back with words never written (count 14) is what
// such a line would have clobbered.
package PimKl1Cu;

import RegFile::*;
import FIFOF::*;
import SpecialFIFOs::*;
import Vector::*;
import PimKl1Pu::*;

// pu_mem_read / pu_mem_write: PimKl1Pu.bsv's BDPI imports of the C store

// --- the parameters (f5_cu.md "Parameters")
Integer blockLoad = 15;   // machine cycles of a block load (INFERENCE: PSI-II's 6 x 155 ns / 65 ns)
Integer storeBack = 15;   // machine cycles of a victim's store-back, after the block load (INFERENCE)

typedef 4 LineW;          // words a line (INFERENCE: PSI-I p. 72; new_module's misc commands a 4 words)
// I-cache 1 K words: 256 lines; D-cache 4 K words: 1024 lines
typedef Bit#(8) IIx;
typedef Bit#(22) ITg;
typedef Bit#(10) DIx;
typedef Bit#(20) DTg;
function IIx iIdx(Bit#(32) a) = a[9:2];
function ITg iTag(Bit#(32) a) = a[31:10];
function DIx dIdx(Bit#(32) a) = a[11:2];
function DTg dTag(Bit#(32) a) = a[31:12];
function Bit#(2) wOff(Bit#(32) a) = a[1:0];
function Bit#(32) lineOf(Bit#(32) a) = { a[31:2], 2'b0 };

typedef struct { Bool v; ITg t; } IMeta deriving (Bits);
typedef struct { Bool v; DTg t; Bool dirty; Vector#(LineW, Bool) wv; } DMeta deriving (Bits);

// the C store's packing (PimKl1PuMem.c): [43:40] kind, [39:32] tag, [31:0] value
function PV unpackCell(Bit#(64) d) = PV { k: unpack(truncate(d[43:40])), tag: d[39:32], v: d[31:0] };
function Bit#(64) packCell(PV d);
  Bit#(4) kk = zeroExtend(pack(d.k));
  return {20'b0, kk, d.tag, d.v};
endfunction

typedef enum { QIRead, QDRead, QDWrite, QDWriteStack, QSnoop, QFlush, QInvAll, QClear, QSRead } QK deriving (Bits, Eq);
typedef struct { QK k; Bit#(32) a; PV d; } Q deriving (Bits);

// the counts (count(i)); f5_cu.md "Counts"
Integer cIHit = 0;  Integer cIMiss = 1;  Integer cDRHit = 2;  Integer cDRMiss = 3;
Integer cDRPart = 4; Integer cDWHit = 5; Integer cDWMiss = 6; Integer cDWStk = 7;
Integer cWb = 8;    Integer cFlushWb = 9; Integer cIInvD = 10; Integer cSnoop = 11;
Integer cSnoopDirty = 12; Integer cStall = 13; Integer cStkHole = 14; Integer cServed = 15;
Integer cStkLive = 16; Integer cBlock = 17;
// 18: I-refill words taken from a dirty D line that differ from main memory
// (what a refill from memory alone would have got wrong); 19: busy cycles
// with a request or an answer waiting (the cycles a requester waits beyond
// a hit's); 13: the busy cycles beyond a request's first
Integer cIFromD = 18; Integer cWait = 19;
typedef 20 NCount;

interface PimCU;
  interface PuMemPort iport;        // the D stage: instruction cells
  interface PuMemPort dport;        // the E stage's memory operations
  // F5 pipeline second step: the R / S stage's reads (the dereference, a
  // constant's cell), its own queue and answers, on the data cache, so that
  // R / S may read while E runs (f5_pipeline.md row 16)
  interface PuMemPort sport;
  method ActionValue#(PV) peek(Bit#(32) a);   // the bench: the cell as the PU would read it; no effect
  method Bool idle;
  method Bool drained;              // every request served (its effect made); busy cycles may remain
  method Action flush;              // store back every dirty data line (lines stay, clean)
  method Action invalidateAll;      // every line of both caches dropped (memory loaded whole), the counts cleared
  method Action snoop(Bit#(32) a);  // a device wrote main memory at a
  method Action clearCounts;
  method Bit#(64) count(Bit#(5) i);
endinterface

(* synthesize *)
module mkPimCU(PimCU);
  RegFile#(IIx, IMeta) iMeta <- mkRegFileFull;
  RegFile#(DIx, DMeta) dMeta <- mkRegFileFull;
  Vector#(LineW, RegFile#(IIx, PV)) iData <- replicateM(mkRegFileFull);
  Vector#(LineW, RegFile#(DIx, PV)) dData <- replicateM(mkRegFileFull);

  // F5 pipeline: a bypass queue, so that a request is served in the cycle it
  // is made and a hit answered the next cycle (the 'Hit' row of f5_cu.md;
  // with a plain FIFO the answer came a cycle later, hidden while the PU
  // took several cycles a word); two deep, as before
  FIFOF#(Q) rq <- mkSizedBypassFIFOF(2);
  // F5 pipeline: the I port's reads queue apart (the D stage fetches ahead
  // while E makes its requests); the CU still serves one request a cycle,
  // the D port's first (OURS: one array access a cycle)
  FIFOF#(Q) rqI <- mkSizedBypassFIFOF(2);
  // F5 pipeline second step: R / S's reads queue apart too, served after E's
  // requests and before the I port's (OURS, the owner's decision of
  // 2026-12-24 keeps the D port first: f5_pipeline.md row 18); E's requests
  // made before an R / S read are served before it, so R / S reads memory as
  // E's earlier writes left it
  FIFOF#(Q) rqS <- mkSizedBypassFIFOF(2);
  FIFOF#(PV) iResp <- mkFIFOF;
  FIFOF#(PV) dResp <- mkFIFOF;
  FIFOF#(PV) sResp <- mkFIFOF;
  // the timing, against a free-running cycle count: the next request is
  // served at busyTo, the held answer goes out at respAt
  Reg#(Bit#(64)) now <- mkReg(0);
  Reg#(Bit#(64)) busyTo <- mkReg(0);
  Reg#(Bit#(64)) respAt <- mkReg(0);
  Reg#(Bit#(64)) waited <- mkReg(0);        // count 19
  Reg#(Bool) haveResp <- mkReg(False);
  Reg#(Bit#(2)) respTo <- mkReg(0);        // whose the held answer is: 0 the D port, 1 I, 2 R / S
  Reg#(PV) respV <- mkRegU;
  // the sweeps: 1 flush, 2 invalidate all; a line a cycle (OURS, bench)
  Reg#(Bit#(2)) sweep <- mkReg(2);          // invalid at reset: the arrays are not cleared
  Reg#(DIx) sx <- mkReg(0);
  Vector#(NCount, Reg#(Bit#(64))) cnt <- replicateM(mkReg(0));

  function Action bump(Integer i, Bit#(64) n) = cnt[i]._write(cnt[i] + n);

  // the line of D-cache index ix with its words, stored back to memory ->
  // {a word never written (write_stack's line), and one over a cell that
  // holds a value: a store-back of the hardware's whole line would clobber it}
  function ActionValue#(Bit#(2)) storeLine(DIx ix, DMeta m);
    actionvalue
      Bit#(32) base = { m.t, ix, 2'b0 };
      Bit#(2) holes = 0;
      for (Integer i = 0; i < valueOf(LineW); i = i + 1)
        if (m.wv[i]) pu_mem_write(base | fromInteger(i), packCell(dData[i].sub(ix)));
        else begin
          let c <- pu_mem_read(base | fromInteger(i));
          holes = holes | (c != 0 ? 3 : 1);
        end
      return holes;
    endactionvalue
  endfunction

  Bool busy = now < busyTo;
  (* fire_when_enabled, no_implicit_conditions *)
  rule clock;
    now <= now + 1;
  endrule
  rule waiting (busy && (haveResp || rq.notEmpty || rqS.notEmpty || rqI.notEmpty));
    waited <= waited + 1;
  endrule

  rule answer (haveResp && now >= respAt);
    case (respTo) 1: iResp.enq(respV); 2: sResp.enq(respV); default: dResp.enq(respV); endcase
    haveResp <= False;
  endrule

  rule doSweep (sweep != 0);
    if (sweep == 1) begin
      let m = dMeta.sub(sx);
      if (m.v && m.dirty) begin
        let h <- storeLine(sx, m);
        m.dirty = False;
        dMeta.upd(sx, m);
        bump(cFlushWb, 1);
        if (h != 0) bump(cStkHole, 1);
        if (h[1] == 1) bump(cStkLive, 1);
      end
    end
    else begin
      dMeta.upd(sx, DMeta { v: False, t: 0, dirty: False, wv: replicate(False) });
      if (sx < 256) iMeta.upd(truncate(sx), IMeta { v: False, t: 0 });
    end
    sx <= sx + 1;
    if (sx == maxBound) sweep <= 0;
  endrule

  rule serve (sweep == 0 && !busy && !haveResp && (rq.notEmpty || rqS.notEmpty || rqI.notEmpty));
    Q q = ?;
    if (rq.notEmpty) begin q = rq.first; rq.deq; end
    else if (rqS.notEmpty) begin q = rqS.first; rqS.deq; end
    else begin q = rqI.first; rqI.deq; end
    let a = q.a;
    DIx dx = dIdx(a);
    IIx ix = iIdx(a);
    let o = wOff(a);
    let dm = dMeta.sub(dx);
    let im = iMeta.sub(ix);
    Bool dLine = dm.v && dm.t == dTag(a);              // the D-cache holds a's line
    Bool iLine = im.v && im.t == iTag(a);
    Bit#(32) base = lineOf(a);
    Vector#(NCount, Bit#(64)) inc = replicate(0);
    inc[cServed] = 1;
    case (q.k)
      QIRead: begin
        if (iLine) begin iResp.enq(iData[o].sub(ix)); inc[cIHit] = inc[cIHit] + 1; end
        else begin
          // the block load, each word from the D-cache when it holds it (OURS coherence)
          Vector#(LineW, PV) ln = newVector;
          for (Integer i = 0; i < valueOf(LineW); i = i + 1) begin
            let c <- pu_mem_read(base | fromInteger(i));
            ln[i] = dLine && dm.wv[i] ? dData[i].sub(dx) : unpackCell(c);
            if (dLine && dm.wv[i] && dm.dirty && packCell(dData[i].sub(dx)) != c) inc[cIFromD] = inc[cIFromD] + 1;
            iData[i].upd(ix, ln[i]);
          end
          iMeta.upd(ix, IMeta { v: True, t: iTag(a) });
          respV <= ln[o]; respTo <= 1; haveResp <= True;
          respAt <= now + fromInteger(blockLoad - 1); busyTo <= now + fromInteger(blockLoad);
          inc[cStall] = fromInteger(blockLoad - 1);
          inc[cIMiss] = inc[cIMiss] + 1;
        end
      end
      QDRead, QDWrite, QDWriteStack, QSRead: begin
        Bool wr = q.k != QDRead && q.k != QSRead;
        Bool sR = q.k == QSRead;
        Bool hit = dLine && dm.wv[o];
        DMeta nm = dm;
        Vector#(LineW, Maybe#(PV)) put = replicate(Invalid);
        UInt#(8) cost = 0;
        Bool load = False;
        if (!dLine) begin
          // a miss: the victim stored back (after the block load: busy), the line loaded
          if (dm.v && dm.dirty) begin
            let h <- storeLine(dx, dm);
            inc[cWb] = inc[cWb] + 1;
            if (h != 0) inc[cStkHole] = inc[cStkHole] + 1;
            if (h[1] == 1) inc[cStkLive] = 1;
            cost = fromInteger(storeBack);
          end
          nm = DMeta { v: True, t: dTag(a), dirty: False, wv: replicate(False) };
          if (q.k == QDWriteStack && o == 0) inc[cDWStk] = inc[cDWStk] + 1;   // no block load (PSI-II p. 111)
          else begin load = True; if (wr) inc[cDWMiss] = 1; else inc[cDRMiss] = 1; end
        end
        else if (!hit && !wr) begin load = True; inc[cDRPart] = inc[cDRPart] + 1; end   // a write_stack line's unwritten word
        else if (wr) inc[cDWHit] = 1; else inc[cDRHit] = 1;
        if (load) begin
          for (Integer i = 0; i < valueOf(LineW); i = i + 1)
            if (!nm.wv[i]) begin
              let c <- pu_mem_read(base | fromInteger(i));
              put[i] = tagged Valid unpackCell(c);
              nm.wv[i] = True;
            end
          cost = cost + fromInteger(blockLoad);
          inc[cBlock] = 1;
        end
        PV word = isValid(put[o]) ? validValue(put[o]) : dData[o].sub(dx);
        if (wr) begin
          put[o] = tagged Valid q.d;
          nm.wv[o] = True; nm.dirty = True;
          // a data write drops the I-cache line holding the cell (OURS coherence)
          if (iLine) begin iMeta.upd(ix, IMeta { v: False, t: 0 }); inc[cIInvD] = inc[cIInvD] + 1; end
        end
        for (Integer i = 0; i < valueOf(LineW); i = i + 1)
          if (put[i] matches tagged Valid .v) dData[i].upd(dx, v);
        dMeta.upd(dx, nm);
        if (!wr) begin
          if (!load) begin if (sR) sResp.enq(word); else dResp.enq(word); end
          else begin
            respV <= word; respTo <= sR ? 2 : 0; haveResp <= True;
            respAt <= now + fromInteger(blockLoad - 1);
          end
        end
        // a write miss: the microinstruction goes on; the CU is busy (PSI-I p. 72-73)
        if (cost != 0) begin busyTo <= now + zeroExtend(pack(cost)); inc[cStall] = zeroExtend(pack(cost)) - 1; end
      end
      QSnoop: begin
        if (iLine) begin iMeta.upd(ix, IMeta { v: False, t: 0 }); inc[cSnoop] = inc[cSnoop] + 1; end
        if (dLine) begin
          if (dm.dirty) inc[cSnoopDirty] = inc[cSnoopDirty] + 1;          // never after a flush
          dMeta.upd(dx, DMeta { v: False, t: 0, dirty: False, wv: replicate(False) });
          inc[cSnoop] = inc[cSnoop] + 1;
        end
      end
      QFlush: begin sweep <= 1; sx <= 0; end
      QInvAll: begin sweep <= 2; sx <= 0; end
      default: noAction;                              // QClear: the counts, below
    endcase
    Bool clr = q.k == QClear || q.k == QInvAll;
    for (Integer i = 0; i < valueOf(NCount); i = i + 1)
      if (clr) cnt[i] <= 0; else if (inc[i] != 0) cnt[i] <= cnt[i] + inc[i];
    if (clr) waited <= 0;
  endrule

  // pt: 0 the D port, 1 I, 2 R / S (reads only)
  function PuMemPort port(Integer pt, FIFOF#(PV) rs);
    return (interface PuMemPort;
      method Action req(MemReq r);
        QK k = pt == 1 ? QIRead : pt == 2 ? QSRead
               : case (r.op) MRead: QDRead; MWrite: QDWrite; default: QDWriteStack; endcase;
        if (pt == 1) rqI.enq(Q { k: k, a: r.a, d: r.d });
        else if (pt == 2) rqS.enq(Q { k: k, a: r.a, d: r.d });
        else rq.enq(Q { k: k, a: r.a, d: r.d });
      endmethod
      method ActionValue#(PV) resp;
        rs.deq; return rs.first;
      endmethod
    endinterface);
  endfunction

  interface iport = port(1, iResp);
  interface dport = port(0, dResp);
  interface sport = port(2, sResp);
  method ActionValue#(PV) peek(Bit#(32) a);
    let dm = dMeta.sub(dIdx(a));
    let c <- pu_mem_read(a);
    return dm.v && dm.t == dTag(a) && dm.wv[wOff(a)] ? dData[wOff(a)].sub(dIdx(a)) : unpackCell(c);
  endmethod
  method Bool idle = !rq.notEmpty && !rqS.notEmpty && !rqI.notEmpty && !busy && !haveResp && sweep == 0;
  method Bool drained = !rq.notEmpty && !rqS.notEmpty && !rqI.notEmpty && sweep == 0;
  method Action flush = rq.enq(Q { k: QFlush, a: 0, d: pvNone });
  method Action invalidateAll = rq.enq(Q { k: QInvAll, a: 0, d: pvNone });
  method Action snoop(Bit#(32) a) = rq.enq(Q { k: QSnoop, a: a, d: pvNone });
  method Action clearCounts = rq.enq(Q { k: QClear, a: 0, d: pvNone });
  method Bit#(64) count(Bit#(5) i) = i == fromInteger(cWait) ? waited : cnt[i];
endmodule

endpackage
