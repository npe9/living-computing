// PimKl1Cu.bsv -- F5 CU milestone: the PIM/m memory unit (the CU) under the
// Bluespec PU.  Sources and the label of every parameter:
// ref/pu/readme/f5_cu.md "Parameters".
//
// What is documented (cited): a 1 K-word instruction cache and a 4 K-word
// data cache of 40-bit words (M92 p. 426, Fig. 2), both direct-mapped, no
// coherence protocol (TR659 p. 7 Table 4, OV92 p. 63 Table 4); the R stage
// reads operands from the data cache (M92 p. 428).  The same CU (1 K / 4 K
// direct-mapped, 610 K transistors, 1 um) is PSI-III's (Nakashima's 1991
// thesis, p. 123).  Both caches have 4-word blocks (Giho91 pp. 108-109
// (1160-1161)) and are accessed concurrently, the I-cache beside the D-cache
// (thesis pp. 121, 142; Giho 65(6) p. 606): the F5 CU Harvard step
// (2026-12-25) serves an I request and a D-cache request in one cycle, over
// one shared main memory.  Each cache's 2-set 64-entry TLB (Giho91) is not
// modelled: addresses are physical.
// What is INFERENCE (from PSI-I / PSI-II in the thesis, and the held
// microcode): store back (write back) with write allocate (a "Write Back"
// block in Giho91 Fig. 8 is a figure label only);
// write_stack (CCF 16 / 17) at a line's first word allocates the line with
// no block load, elsewhere it is a plain write; a block load of BLOCK
// machine cycles; the victim's store-back after the block load.
// What is OURS: hits answer the next cycle; a data-cache write drops the
// I-cache line holding the address (f5_cu.md "A D write over an I-cache
// line"); the devices' writes to main memory (the driver's, at
// the idle goal) drop the lines holding them; flush (the bench, before the
// driver looks at memory) and invalidate-all (a memory loaded whole).
// F5 clear_D_Cache (2026-12-29): the I-cache refills from main memory only
// (INFERENCE: no source says what an I miss reads; the held software's
// clear_D_Cache over new code is needed only if it reads main memory).
// The held software keeps the two caches coherent itself: new_module's
// 1edc-1ede put 02 in the misc command register (MCR) and issue
// execute_misc_write over the module's code, a line a command; MCR 02 is
// clear_D_Cache, "invalidate date of DCM according to data of address bus,
// if the data of the block is renewed, the data is written back to main
// memory" (TR-709 PDF p. 17, printed 16; Table 2, PDF p. 25).  CITED: the
// command and its effect.  INFERENCE: its cycles (a dirty line's store-back
// takes main memory for storeBack cycles, as a victim's; a clean or absent
// line one cycle, as a hit), which TR-709 does not give.
// MCR 03 (2026-12-30): a new_module whose code is 1000h words or longer
// puts 03 in MCR (1ed9's MDR1, EM2 3) and issues 1025 execute_misc_write a
// 4-word step apart (1024 from the loop at 1edd, one at 1ede; observed): over
// 4096 words, the D-cache's whole size (4 K words), from the code's first
// word, the 1025th at the first word's index again.  Code 00011 is not in TR-709's Table 2 ("part of
// the miscellaneous command set").  INFERENCE: 03 clears the D line at the
// address's index whatever its tag (written back if dirty, dropped), so
// that 1024 of them clear the whole D-cache; a tag-matched clear over only
// the first 4096 of the code's words would leave the rest.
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

typedef 4 LineW;          // words a line (CITED: Giho91 pp. 108-109, 4 words a block, both caches)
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

typedef enum { QIRead, QDRead, QDWrite, QDWriteStack, QSnoop, QFlush, QInvAll, QClear, QSRead,
               QSetMisc, QExecMiscW } QK deriving (Bits, Eq);
typedef struct { QK k; Bit#(32) a; PV d; } Q deriving (Bits);

// the counts (count(i)); f5_cu.md "Counts"
Integer cIHit = 0;  Integer cIMiss = 1;  Integer cDRHit = 2;  Integer cDRMiss = 3;
Integer cDRPart = 4; Integer cDWHit = 5; Integer cDWMiss = 6; Integer cDWStk = 7;
Integer cWb = 8;    Integer cFlushWb = 9; Integer cIInvD = 10; Integer cSnoop = 11;
Integer cSnoopDirty = 12; Integer cStall = 13; Integer cStkHole = 14; Integer cServed = 15;
Integer cStkLive = 16; Integer cBlock = 17;
// 18: I-refill words where the D-cache held the word dirty and different
// from main memory (the I-cache refills from main memory: the word it got is
// stale; 0 when the software's clear_D_Cache wrote the code back); 19: busy cycles
// with a request or an answer waiting (the cycles a requester waits beyond
// a hit's); 13: the busy cycles beyond a request's first
Integer cIFromD = 18; Integer cWait = 19;
// F5 CU Harvard step: 20 cycles an I request and a D-cache request were
// both served; 21 cycles an I miss and a D miss (or store-back) both wanted
// main memory (the D-cache's went first); 22 / 23 the cycles an I / D miss
// waited for main memory held by the other cache's miss
Integer cDual = 20; Integer cBothMiss = 21; Integer cIMemWait = 22; Integer cDMemWait = 23;
// F5 clear_D_Cache: 24 clear commands (MCR 02 or 03); 25 of them that wrote
// a dirty line back; 26 set_misc_command; 27 execute_misc_write with an MCR
// code not modelled (no effect; f5_machine fails a run where it is not 0);
// 28 of count 24, those with MCR 03 (the line at the index, INFERENCE)
Integer cClrD = 24; Integer cClrWb = 25; Integer cMiscSet = 26; Integer cMiscOther = 27;
Integer cClrIdx = 28;
typedef 29 NCount;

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
  // the I-cache: its tags (a RegFile written only by an I refill) and its
  // valid bits (a register, so that an I refill and a D write's drop of
  // another I line may both land in one cycle); the D-cache as before
  RegFile#(IIx, ITg) iTagF <- mkRegFileFull;
  Reg#(Bit#(256)) iV <- mkReg(0);
  RegFile#(DIx, DMeta) dMeta <- mkRegFileFull;
  Vector#(LineW, RegFile#(IIx, PV)) iData <- replicateM(mkRegFileFull);
  Vector#(LineW, RegFile#(DIx, PV)) dData <- replicateM(mkRegFileFull);

  // F5 pipeline: a bypass queue, so that a request is served in the cycle it
  // is made and a hit answered the next cycle (the 'Hit' row of f5_cu.md;
  // with a plain FIFO the answer came a cycle later, hidden while the PU
  // took several cycles a word); two deep, as before
  FIFOF#(Q) rq <- mkSizedBypassFIFOF(2);
  // F5 pipeline: the I port's reads queue apart (the D stage fetches ahead).
  // F5 CU Harvard step (2026-12-25, the owner's "yes"): the I-cache serves
  // its port in the same cycle as the D-cache serves E or R / S (CITED:
  // thesis p. 121, p. 142; Giho 65(6) p. 606; f5_cu.md "Harvard")
  FIFOF#(Q) rqI <- mkSizedBypassFIFOF(2);
  // F5 pipeline second step: R / S's reads queue apart too, served on the
  // D-cache after E's requests (OURS, kept: f5_pipeline.md row 18); E's
  // requests made before an R / S read are served before it, so R / S reads
  // memory as E's earlier writes left it
  FIFOF#(Q) rqS <- mkSizedBypassFIFOF(2);
  FIFOF#(PV) iResp <- mkFIFOF;
  FIFOF#(PV) dResp <- mkFIFOF;
  FIFOF#(PV) sResp <- mkFIFOF;
  // the timing, against a free-running cycle count.  Each cache has its own:
  // it serves its next request at xBusyTo, its held answer goes out at
  // xRespAt.  Main memory (the block loads and store-backs) is shared: it is
  // free again at memFree (f5_cu.md "Shared memory")
  Reg#(Bit#(64)) now <- mkReg(0);
  Reg#(Bit#(64)) iBusyTo <- mkReg(0);
  Reg#(Bit#(64)) dBusyTo <- mkReg(0);
  Reg#(Bit#(64)) memFree <- mkReg(0);
  Reg#(Bit#(64)) iRespAt <- mkReg(0);
  Reg#(Bit#(64)) dRespAt <- mkReg(0);
  Reg#(Bit#(64)) waited <- mkReg(0);        // count 19
  Reg#(Bool) iHave <- mkReg(False);
  Reg#(Bool) dHave <- mkReg(False);
  Reg#(Bool) dRespS <- mkReg(False);        // the D-cache's held answer is R / S's (else E's)
  Reg#(PV) iRespV <- mkRegU;
  Reg#(PV) dRespV <- mkRegU;
  // the sweeps: 1 flush, 2 invalidate all; a line a cycle (OURS, bench)
  Reg#(Bit#(2)) sweep <- mkReg(2);          // invalid at reset: the arrays are not cleared
  Reg#(DIx) sx <- mkReg(0);
  Vector#(NCount, Reg#(Bit#(64))) cnt <- replicateM(mkReg(0));
  // the misc command register (TR-709 PDF p. 15, printed 14: set_misc_command
  // "set misc_command code in Command Register (MCR)"); 5 bits (Table 2)
  Reg#(Bit#(5)) mcr <- mkReg(0);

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
  function Bit#(64) maxT(Bit#(64) x, Bit#(64) y) = x > y ? x : y;

  Bool iBusy = now < iBusyTo;
  Bool dBusy = now < dBusyTo;
  (* fire_when_enabled, no_implicit_conditions *)
  rule clock;
    now <= now + 1;
  endrule

  // One rule a cycle for the whole CU: the held answers, the sweep, the
  // D-cache's request and the I-cache's request.  One rule, so that the I
  // refill's look at the D-cache (OURS coherence) and a D write's drop of an
  // I line have a fixed same-cycle order (below) and neither cache blocks
  // the other in the schedule.
  rule serve;
    Vector#(NCount, Bit#(64)) inc = replicate(0);
    // main memory's times, from registers only: memAt the cycle it is next
    // free; atD[k] the cycle it is free again after a D request whose memory
    // use is k (0 none, 1 the victim's store-back, 2 the block load, 3 both),
    // atDI[k] after an I block load behind it.  The D and I requests' tag
    // compares then only select among these (no adder after a compare)
    Bit#(64) memAt = maxT(now, memFree);
    Vector#(4, Bit#(64)) atD = cons(memAt, cons(memAt + fromInteger(storeBack),
                                 cons(memAt + fromInteger(blockLoad),
                                 cons(memAt + fromInteger(storeBack + blockLoad), nil))));
    function Bit#(64) plusBl(Bit#(64) x) = x + fromInteger(blockLoad);
    Vector#(4, Bit#(64)) atDI = map(plusBl, atD);
    // ... and the bench's counts of them, also from registers only, so that
    // after a compare there is a select and the count's one add, as before
    function Bit#(64) beyond(Bit#(64) x) = x - now - 1;
    function Bit#(64) since(Bit#(64) x) = x - now;
    function Bit#(64) less1(Bit#(64) x) = x - 1;
    Vector#(4, Bit#(64)) stD = map(beyond, atD);     // a D request's busy cycles beyond its first
    Vector#(4, Bit#(64)) stI = map(beyond, atDI);    // an I miss's, behind a D use k
    Vector#(4, Bit#(64)) stDI = zipWith(\+ , stD, stI);
    Vector#(4, Bit#(64)) wI = map(since, atD);       // an I miss's wait for main memory
    Vector#(4, Bit#(64)) atDI1 = map(less1, atDI);   // an I miss's answer
    Bit#(64) wD = memAt - now;                       // a D miss's wait for main memory
    Bit#(2) dk = 0;
    Bit#(64) wt = 0;
    if (dBusy && (dHave || rq.notEmpty || rqS.notEmpty)) wt = wt + 1;
    if (iBusy && (iHave || rqI.notEmpty)) wt = wt + 1;

    // --- the held answers (a miss's word, at its time).  The answer FIFOs'
    // fullness is left to the enq's implicit condition (-aggressive-conditions),
    // as before: an explicit notFull here would order the CU's methods
    // against the PU's answer deq and close a cycle in the bench's schedule
    if (iHave && now >= iRespAt) begin iResp.enq(iRespV); iHave <= False; end
    if (dHave && now >= dRespAt) begin
      if (dRespS) sResp.enq(dRespV); else dResp.enq(dRespV);
      dHave <= False;
    end

    // --- the I-cache's request: the look-up (I state only)
    let ia = rqI.first.a;
    IIx ix = iIdx(ia);
    let io = wOff(ia);
    IMeta im = IMeta { v: iV[ix] == 1, t: iTagF.sub(ix) };
    Bool iLine = im.v && im.t == iTag(ia);
    Bool iGo = sweep == 0 && !iBusy && !iHave && rqI.notEmpty;
    Bool iFill = iGo && !iLine;

    // --- the D-cache's request: E's first, then R / S's (row 18, kept)
    Bool eq = rq.notEmpty;
    Q q = eq ? rq.first : rqS.first;
    let a = q.a;
    DIx dx = dIdx(a);
    let o = wOff(a);
    let dm = dMeta.sub(dx);
    Bool dLine = dm.v && dm.t == dTag(a);              // the D-cache holds a's line
    Bool isCtl = q.k == QSnoop || q.k == QFlush || q.k == QInvAll || q.k == QClear;
    // a bench operation waits for both caches to be quiet, as before
    Bool dGo = sweep == 0 && !dBusy && !dHave && (eq || rqS.notEmpty)
               && (!isCtl || (!iBusy && !iHave && !iGo));
    // the I line at the D request's index as it stands after this cycle's
    // I refill (a D write drops it: OURS coherence)
    IIx dix = iIdx(a);
    Bool iFillHere = iFill && ix == dix;
    Bool iLineD = iFillHere ? iTag(ia) == iTag(a) : (iV[dix] == 1 && iTagF.sub(dix) == iTag(a));
    Maybe#(IIx) iDrop = Invalid;
    Bit#(32) base = lineOf(a);
    Bool clr = False;
    if (sweep != 0) begin
      if (sweep == 1) begin
        let m = dMeta.sub(sx);
        if (m.v && m.dirty) begin
          let h <- storeLine(sx, m);
          m.dirty = False;
          dMeta.upd(sx, m);
          inc[cFlushWb] = 1;
          if (h != 0) inc[cStkHole] = 1;
          if (h[1] == 1) inc[cStkLive] = 1;
        end
      end
      else dMeta.upd(sx, DMeta { v: False, t: 0, dirty: False, wv: replicate(False) });
      sx <= sx + 1;
      if (sx == maxBound) sweep <= 0;
    end
    else if (dGo) begin
      if (eq) rq.deq; else rqS.deq;
      inc[cServed] = 1;
      case (q.k)
        QDRead, QDWrite, QDWriteStack, QSRead: begin
          Bool wr = q.k != QDRead && q.k != QSRead;
          Bool sR = q.k == QSRead;
          Bool hit = dLine && dm.wv[o];
          DMeta nm = dm;
          Vector#(LineW, Maybe#(PV)) put = replicate(Invalid);
          UInt#(8) cost = 0;
          Bool load = False;
          Bool vict = False;
          if (!dLine) begin
            // a miss: the victim stored back (after the block load: busy), the line loaded
            if (dm.v && dm.dirty) begin
              let h <- storeLine(dx, dm);
              inc[cWb] = 1;
              if (h != 0) inc[cStkHole] = 1;
              if (h[1] == 1) inc[cStkLive] = 1;
              cost = fromInteger(storeBack); vict = True;
            end
            nm = DMeta { v: True, t: dTag(a), dirty: False, wv: replicate(False) };
            if (q.k == QDWriteStack && o == 0) inc[cDWStk] = 1;   // no block load (PSI-II p. 111)
            else begin load = True; if (wr) inc[cDWMiss] = 1; else inc[cDRMiss] = 1; end
          end
          else if (!hit && !wr) begin load = True; inc[cDRPart] = 1; end   // a write_stack line's unwritten word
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
            if (iLineD) begin iDrop = tagged Valid dix; inc[cIInvD] = 1; end
          end
          for (Integer i = 0; i < valueOf(LineW); i = i + 1)
            if (put[i] matches tagged Valid .v) dData[i].upd(dx, v);
          dMeta.upd(dx, nm);
          // main memory: a block load or a store-back waits until it is free
          // (the I-cache's earlier miss may hold it); a D miss takes it before
          // an I miss of the same cycle (INFERENCE: f5_cu.md "Harvard")
          dk = { pack(load), pack(vict) };
          if (!wr) begin
            if (!load) begin if (sR) sResp.enq(word); else dResp.enq(word); end
            else begin
              dRespV <= word; dRespS <= sR; dHave <= True;
              dRespAt <= memAt + fromInteger(blockLoad - 1);
            end
          end
          // a write miss: the microinstruction goes on; the CU is busy (PSI-I p. 72-73)
          if (cost != 0) begin
            dBusyTo <= atD[dk];
            inc[cStall] = stD[dk];
            inc[cDMemWait] = wD;
          end
        end
        // set_misc_command (CCF 0e): the data bus's code into MCR
        QSetMisc: begin mcr <= q.d.v[4:0]; inc[cMiscSet] = 1; end
        // execute_misc_write (CCF 1f): MCR's command at the address bus.
        // MCR 02, clear_D_Cache (TR-709 PDF p. 17): the line at a dropped,
        // written back first if dirty; a line not held: nothing.  MCR 03
        // (INFERENCE, above): the line at a's index, whatever its tag
        QExecMiscW: begin
          if (mcr == 2 || mcr == 3) begin
            inc[cClrD] = 1;
            if (mcr == 3) inc[cClrIdx] = 1;
            Bool held = mcr == 3 ? dm.v : dLine;          // MCR 03: whatever its tag
            if (held) begin
              Bool vict = False;
              if (dm.dirty) begin
                let h <- storeLine(dx, dm);
                inc[cClrWb] = 1;
                if (h != 0) inc[cStkHole] = 1;
                if (h[1] == 1) inc[cStkLive] = 1;
                vict = True;
              end
              dMeta.upd(dx, DMeta { v: False, t: 0, dirty: False, wv: replicate(False) });
              // the store-back holds main memory and the D-cache (INFERENCE: a victim's cycles)
              if (vict) begin
                dk = 1;
                dBusyTo <= atD[1];
                inc[cStall] = stD[1];
                inc[cDMemWait] = wD;
              end
            end
          end
          else inc[cMiscOther] = 1;
        end
        QSnoop: begin
          if (iLineD) begin iDrop = tagged Valid dix; inc[cSnoop] = 1; end
          if (dLine) begin
            if (dm.dirty) inc[cSnoopDirty] = 1;          // never after a flush
            dMeta.upd(dx, DMeta { v: False, t: 0, dirty: False, wv: replicate(False) });
            inc[cSnoop] = inc[cSnoop] + 1;
          end
        end
        QFlush: begin sweep <= 1; sx <= 0; end
        QInvAll: begin sweep <= 2; sx <= 0; end
        default: noAction;                              // QClear: the counts, below
      endcase
      clr = q.k == QClear || q.k == QInvAll;
    end

    // --- the I-cache's request, served in the same cycle as the D-cache's
    // (CITED: thesis pp. 121, 142; Giho 65(6) p. 606).  The refill looks at
    // the D-cache as it stood before this cycle's D request (OURS order; a D
    // write in this cycle to the refilled line drops it again, above)
    Bit#(256) ivN = sweep == 2 ? 0 : iV;
    Maybe#(Bit#(64)) iMemTo = Invalid;
    if (iGo) begin
      rqI.deq;
      inc[cServed] = inc[cServed] + 1;
      if (dGo && sweep == 0) inc[cDual] = 1;
      if (iLine) begin iResp.enq(iData[io].sub(ix)); inc[cIHit] = 1; end
      else begin
        // the block load from main memory (F5 clear_D_Cache: the held
        // software writes new code back with clear_D_Cache before running it);
        // count 18 the words a dirty D line held otherwise
        DIx idx = dIdx(ia);
        let idm = dMeta.sub(idx);
        Bool dLineI = idm.v && idm.t == dTag(ia);
        Bit#(32) ibase = lineOf(ia);
        Vector#(LineW, PV) ln = newVector;
        for (Integer i = 0; i < valueOf(LineW); i = i + 1) begin
          let c <- pu_mem_read(ibase | fromInteger(i));
          ln[i] = unpackCell(c);
          if (dLineI && idm.wv[i] && idm.dirty && packCell(dData[i].sub(idx)) != c) inc[cIFromD] = inc[cIFromD] + 1;
          iData[i].upd(ix, ln[i]);
        end
        iTagF.upd(ix, iTag(ia));
        ivN[ix] = 1;
        // main memory: after this cycle's D miss, if any (INFERENCE, above)
        Bit#(64) e = atDI[dk];
        if (dk != 0) inc[cBothMiss] = 1;            // this cycle's D miss took it first
        iRespV <= ln[io]; iHave <= True;
        iRespAt <= atDI1[dk];
        iBusyTo <= e; iMemTo = tagged Valid e;
        inc[cStall] = dk != 0 ? stDI[dk] : stI[0];
        inc[cIMemWait] = wI[dk];
        inc[cIMiss] = 1;
      end
    end
    if (iDrop matches tagged Valid .k) ivN[k] = 0;
    iV <= ivN;
    if (iMemTo matches tagged Valid .e) memFree <= e;
    else if (dk != 0) memFree <= atD[dk];
    for (Integer i = 0; i < valueOf(NCount); i = i + 1)
      if (clr) cnt[i] <= 0; else if (inc[i] != 0) cnt[i] <= cnt[i] + inc[i];
    if (clr) waited <= 0; else if (wt != 0) waited <= waited + wt;
  endrule

  // pt: 0 the D port, 1 I, 2 R / S (reads only)
  function PuMemPort port(Integer pt, FIFOF#(PV) rs);
    return (interface PuMemPort;
      method Action req(MemReq r);
        QK k = pt == 1 ? QIRead : pt == 2 ? QSRead
               : case (r.op) MRead: QDRead; MWrite: QDWrite; MWriteStack: QDWriteStack;
                             MSetMisc: QSetMisc; default: QExecMiscW; endcase;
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
  method Bool idle = !rq.notEmpty && !rqS.notEmpty && !rqI.notEmpty && !iBusy && !dBusy && !iHave && !dHave
                     && sweep == 0;
  method Bool drained = !rq.notEmpty && !rqS.notEmpty && !rqI.notEmpty && sweep == 0;
  method Action flush = rq.enq(Q { k: QFlush, a: 0, d: pvNone });
  method Action invalidateAll = rq.enq(Q { k: QInvAll, a: 0, d: pvNone });
  method Action snoop(Bit#(32) a) = rq.enq(Q { k: QSnoop, a: a, d: pvNone });
  method Action clearCounts = rq.enq(Q { k: QClear, a: 0, d: pvNone });
  method Bit#(64) count(Bit#(5) i) = i == fromInteger(cWait) ? waited : cnt[i];
endmodule

endpackage
