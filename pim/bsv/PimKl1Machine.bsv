// PimKl1Machine.bsv -- F5 (docs/pu_fast_plan.md): the machine around mkKl1Pu.
// The PIM/m PU runs KL1 code from its memory: the D stage (the instruction
// cell, its decode entry), the A stage (the next instruction's address in
// R04), the S stage (the operand set-up the entry's nano-code asks for, the
// dereference, the start address's row), then the held microinstructions of
// mkKl1Pu until the flow ends, and the next address again.  No tape: what a
// harness poked between two instructions in U4a is computed here.
//
// HELD: the microinstructions (mkKl1Pu), the decode table (start address,
//   tag immediate, nano-code: Fig. 3-22) and the TGT; build/pu/sdec.hex and
//   tgt.hex are made from them at build time and never committed.
// OURS / INFERENCE: how the S stage reads each entry.  It is ref/pu/setup.py's
//   `setup` with the families' wrappers (synth_check, synth_data), form by
//   form, each with the name setup.FORMS gives it; setup.py holds the
//   evidence for every one.  Which form and which word-scoped reading an
//   entry has is sdec.hex's, written by ref/pu/f5_machine.py from setup.py's
//   own tables, so the two cannot drift apart unseen.
// A start ref/pu does not model (SStageUnknown) stops the machine (SS_*).
package PimKl1Machine;

import RegFile::*;
import Vector::*;
import FIFOF::*;
import PimKl1Pu::*;
import PimKl1Cu::*;

typedef enum {
  FNone, FPlain, FOdpf3, FOdpf0, FOdpf7, FFrr, FXy, FLabel, FLabelOdsf, FLabelCell,
  FLabelMdr1, FLabelMdr2, FTag, FCollect, FXTdar, FXTdar0, FDff3, FBn, FBnBody, FSpIr
} Form deriving (Bits, Eq);

// one decode entry (ref/pu/f5_machine.py SDEC packs it, in this order)
typedef struct {
  Form form;
  Bit#(3) mdr;          // FPlain's MDR1: 0 none, 1 c16, 2 c24, 3 a24, 4 A[x], 5 A[y]
  Bit#(3) mar;          // its MAR1: 0 none, 1 R10 + x, 2 R10 + op, 3 R02 (sp), 4 A[x]
  Bit#(2) opsel;        // the S-stage operand: 0 x, 1 y, 2 op
  Bit#(16) start;
  Bool immV; Bit#(8) imm;
  Bit#(4) emo1; Bit#(6) emo2;
  Bit#(3) tcol;         // the TGT column TDAR takes (7 - TDPF)
  Bit#(3) odpf; Bit#(2) odsf;
  Bool c8;
  Bit#(2) cst;          // FTag's MDR2: 0 none, 1 a24, 2 c16, 3 A[y]
  Bit#(2) head;         // R(10 | EMO1) into: 0 none, 1 MAR1, 2 MAR2, 3 MDR2 (tag too)
  // setup.py's entry sets, one bit each
  Bool atEntry;         // S_OTHER_AT_ENTRY
  Bool m1odpf3;         // S_MAR1_ODPF3_ENTRIES
  Bool m1direct;        // S_MAR1_ODSF1, S_MAR1_ODSF2_ENTRIES
  Bool otherMrp;        // S_OTHER_ROW_MRP
  Bool other4;          // S_OTHER_ODPF4_ENTRIES
  Bool dmrb4;           // S_DIRECT_MRB_ODPF4_ENTRIES
  Bool mmrb4;           // S_MATCH_MRB_ODPF4
  Bool cmatch4;         // S_CHAIN_MATCH_ODPF4
  Bool xderef;          // X_TDAR_DEREF
  Bool collOther;       // COLLECT_OTHER_ROW_KINDS
  Bool g4direct;        // synth_data.FAMG_ODPF4_DIRECT
  Bool g4match;         // FAMG_ODPF4_MATCH
  Bool gmdr2y;          // FAMG_MDR2_Y
  Bool fama3;           // synth_check.FAMA3_BODIES
} SDec deriving (Bits);

// the tags an entry's word-scoped triples admit, one bit a tag
typedef struct {
  Bit#(64) t06;         // ODPF2_UNBOUND behind REFo
  Bit#(64) t07;         // behind REFx; FOdpf0: ODPF0_REFX
  Bit#(64) own;         // FPlain: FAMA3's other tags; FOdpf7: ODPF7_TAGS_RUN
} STags deriving (Bits);

typedef struct { Bit#(16) start; Bit#(8) stop; Bit#(9) idx; } SRes deriving (Bits);
// the S stage's stops (SRes.stop)
Bit#(8) ssNoCell   = 1;   // the instruction cell was never written
Bit#(8) ssClass    = 2;   // its tag names no KL1 decode class
Bit#(8) ssForm     = 3;   // the decode entry is empty or has no form
Bit#(8) ssOperand  = 4;   // an operand not set, or not a value
Bit#(8) ssChain    = 5;   // a dereference reached a cell never written, or 64 pointers
Bit#(8) ssRow      = 6;   // SStageUnknown: a row ref/pu has not run
Bit#(8) ssIndex    = 7;   // An index over 63

// a dereference (setup.deref, chain_reports, last_pointer)
typedef struct {
  PV own; PV data;
  PV ptr;               // the last pointer followed
  Bit#(7) n;            // pointers followed
  Bool any;             // an MRB on among the words met
  Bool first2;          // an MRB on in the first two
} Walk deriving (Bits);

function Walk walk0(PV own) =
  Walk { own: own, data: own, ptr: pvNone, n: 0, any: own.tag[0] == 1, first2: own.tag[0] == 1 };
function Bool isRef(PV v) = v.k == KVal && v.tag[7:1] == 3;
function Bool sameTag(Bit#(8) a, Bit#(8) b) = a[7:1] == b[7:1];
function PV addr32(Bit#(32) v) = pv(0, v);
function PV orStale(PV v) = v.k == KNone ? pvStale : v;


// one pointer's cell taken: the walk's step (chain_reports)
function Walk step(Walk w, PV c) =
  Walk { own: w.own, data: c, ptr: w.data, n: w.n + 1, any: w.any || c.tag[0] == 1,
         first2: w.n == 0 ? (w.first2 || c.tag[0] == 1) : w.first2 };
function Bool twoOps(Form f) = f == FXy || f == FBn;      // two dereferences

// F5 pipeline: the D stage's bundle, an instruction decoded
typedef struct {
  Bit#(32) pc; PV ir; PV dpt; Bit#(9) idx; SDec d; STags tg;
  Bit#(8) stop;         // ssNoCell / ssClass, else 0
} DB deriving (Bits);

// D (M92 p. 428): the instruction cell and the instruction's second cell
// (dpt_ir) from the I-cache, and the decode table's entry.  It fetches ahead:
// when its bundle is taken it goes on at pc + 1 (the A stage's sequential
// address), while E runs the instruction before.  A redirect (start) drops
// what it fetched; answers still owed to the old address are thrown away.
// A cell E writes after D read it (snoop) makes the bundle stale.
interface DStage;
  method Action start(Bit#(32) pc);
  method Bool has(Bit#(32) pc);         // the bundle for pc is ready and not stale
  method Bool fetching(Bit#(32) pc);    // D is at pc and not stale (wait for it)
  method DB first;
  method Action deq;                    // take the bundle; D goes on at pc + 1
  method Action snoop(Bit#(32) a);
  method Action clear;                  // drop everything (an event); when quiet
  method Bool quiet;                    // no answer owed
  method Bool ready;                    // a bundle ready, not stale (whatever its address)
endinterface

module mkDStage#(PimCU cu)(DStage);
  RegFile#(Bit#(9), SDec) dec <- mkRegFileFullLoad("build/pu/sdec.hex");
  RegFile#(Bit#(9), STags) tags <- mkRegFileFullLoad("build/pu/stags.hex");
  Reg#(Bool) active <- mkReg(False);
  Reg#(Bit#(32)) fpc <- mkReg(0);
  Reg#(Bit#(2)) iss <- mkReg(0);        // requests made for fpc (2: both)
  Reg#(Bit#(2)) rcv <- mkReg(0);        // answers taken for fpc
  Reg#(Bit#(3)) drop <- mkReg(0);       // answers owed to an old address
  Reg#(PV) c0 <- mkRegU;
  Reg#(PV) c1 <- mkRegU;
  Reg#(Bool) stale <- mkReg(False);
  Wire#(Bit#(32)) snoopW <- mkDWire(0);
  PulseWire snoopP <- mkPulseWire;

  function Action go(Bit#(32) a);
    action
      drop <= drop + zeroExtend(iss - rcv);
      fpc <= a; iss <= 0; rcv <= 0; stale <= False; active <= True;
    endaction
  endfunction

  rule issue (active && iss < 2);
    cu.iport.req(MemReq { op: MRead, a: iss == 0 ? fpc : fpc + 1, d: pvNone });
    iss <= iss + 1;
  endrule
  rule got;
    let c <- cu.iport.resp;
    if (drop != 0) drop <= drop - 1;
    else begin
      if (rcv == 0) c0 <= c; else c1 <= c;
      rcv <= rcv + 1;
    end
  endrule
  // E's write to a cell D has read or asked for
  rule doSnoop (snoopP && active && (snoopW == fpc && iss != 0 || snoopW == fpc + 1 && iss == 2));
    stale <= True;
  endrule

  PV i = c0;
  Bit#(9) ix = { i.tag == 'h23 ? 1 : 0, i.v[31:24] };     // the class (2 or 3) and the opcode
  Bit#(8) bad = i.k != KVal ? ssNoCell : (i.tag != 'h22 && i.tag != 'h23) ? ssClass : 0;
  Bool isReady = active && rcv == 2 && !stale;

  method Action start(Bit#(32) a) = go(a);
  method Bool has(Bit#(32) a) = isReady && fpc == a;
  method Bool fetching(Bit#(32) a) = active && fpc == a && !stale;
  method DB first = DB { pc: fpc, ir: c0, dpt: c1, idx: ix, d: dec.sub(ix), tg: tags.sub(ix), stop: bad };
  method Action deq if (isReady) = go(fpc + 1);
  method Action snoop(Bit#(32) a);
    snoopW <= a; snoopP.send;
  endmethod
  method Action clear if (drop == 0 && iss == rcv);
    active <= False; iss <= 0; rcv <= 0; stale <= False;
  endmethod
  method Bool quiet = drop == 0 && iss == rcv;
  method Bool ready = isReady;
endmodule

// ---------------------------------------------------------------------
// R and S (F5 split, 2026-12-27; ref/pu/readme/f5_pipeline.md "The split"):
// two stages, each a module with its own latch (M92 p. 428; thesis pp. 121,
// 125-128, Fig. 3-21).  R takes D's bundle, reads the registers its form
// names, tests the dereference's root and asks for the first read (a pointer's
// cell, a constant's); S takes R's result, finishes the dereference (2 cycles
// a pointer), makes the set-up (SLoad) and holds it until E starts the
// instruction.  So R works on the instruction after next while S holds the
// next one and E runs.  The A stage's part (the operand address, the root's
// tag test: thesis p. 125) is R's here.  The bench moves the bundles.

// where a bundle is, past R's register read: SAns a pointer's cell is owed,
// SCell a constant's, SAsk the next pointer is to be asked for, SSet its
// operands are there, SDone set up (or stopped); SRedo: S's bundle is in R again
typedef enum { SIdle, SRedo, SAns, SCell, SAsk, SSet, SDone } SSt deriving (Bits, Eq);

// a read's tag: an answer whose tag no stage waits for (a dropped or remade
// bundle's) is thrown away
typedef Bit#(3) Tok;

// the bundle as R leaves it, the latch between R and S
typedef struct {
  DB b; SSt next; Tok tok;
  Walk w1; Walk w2; Bool second;        // the dereferences; second: w2's turn
  PV cellV;                             // a constant's cell
  Bit#(8) stop;                         // next SDone: why (ssNoCell .. ssIndex)
} RB deriving (Bits);

// the interlock's watch (row 16): the registers and cells read for a bundle.
// It moves with the bundle
typedef struct {
  Bit#(64) wA; Bit#(32) wR;               // the An / R registers read
  Vector#(4, Bit#(32)) ma; Bit#(3) mn;    // the cells read; how many (5: more than 4, any write counts)
} Seen deriving (Bits);
Seen seenNone = Seen { wA: 0, wR: 0, ma: replicate(0), mn: 0 };
function Seen seeCell(Seen s, Bit#(32) a);
  Seen r = s;
  if (s.mn < 4) begin r.ma[s.mn] = a; r.mn = s.mn + 1; end else r.mn = 5;
  return r;
endfunction

// the answer a bundle waits for
function RB onAnswer(RB r, PV c);
  RB n = r;
  Walk w = r.second ? r.w2 : r.w1;
  if (r.next == SCell) begin n.cellV = c; n.next = SSet; end
  else if (c.k != KVal || w.n == 63) begin n.stop = ssChain; n.next = SDone; end
  else begin
    if (r.second) n.w2 = step(w, c); else n.w1 = step(w, c);
    if (isRef(c)) n.next = SAsk;
    else if (twoOps(r.b.d.form) && !r.second && isRef(r.w2.data)) begin n.second = True; n.next = SAsk; end
    else n.next = SSet;
  end
  return n;
endfunction

// R's and S's reads, on the CU's R / S port (an answer comes in its request's order)
interface TagPort;
  method ActionValue#(Tok) req(Bit#(32) a);
  method Tok tok;                       // the next answer's tag
  method ActionValue#(PV) resp;
endinterface

module mkTagPort#(PimCU cu)(TagPort);
  Reg#(Tok) n <- mkReg(0);
  FIFOF#(Tok) order <- mkSizedFIFOF(4);   // fewer than the tags: none is out twice

  method ActionValue#(Tok) req(Bit#(32) a);
    cu.sport.req(MemReq { op: MRead, a: a, d: pvNone });
    order.enq(n); n <= n + 1;
    return n;
  endmethod
  method Tok tok = order.first;
  method ActionValue#(PV) resp;
    let c <- cu.sport.resp; order.deq;
    return c;
  endmethod
endmodule

// one stage's watch on E's writes
interface Watch;
  method Action open(Bit#(32) pc, Bool stl, Seen s);   // a bundle in; stl: its cells written already
  method Action see(Seen s);            // the bundle's registers read (again): what was read
  method Action seeMore(Bit#(32) a);    // one more cell
  method Seen seen;
  method Seen seenOut;                  // (after the stage's rules)
  method Bool hazard;                   // a register or cell read was written since
  method Bool hazardOut;
  method Bool stale;                    // one of the bundle's two cells was written since D read it
endinterface

// Ports: [0] the stage's rules, [1] the bundle's move out, [2] `track`, after
// E's commit: a write in the cycle the stage read the register, or took the
// bundle, counts (the stage saw the old value)
module mkWatch#(Kl1Pu pu)(Watch);
  Array#(Reg#(Seen)) sn <- mkCReg(3, seenNone);
  Array#(Reg#(Bit#(32))) cellA <- mkCReg(3, 0);
  Array#(Reg#(Bool)) hz <- mkCReg(3, False);
  Array#(Reg#(Bool)) hzI <- mkCReg(3, False);

  // (fires every cycle; an empty stage's flags mean nothing: open clears them)
  (* fire_when_enabled, no_implicit_conditions *)
  rule track;
    match {.aw, .rw} = pu.regsWritten;
    Seen s = sn[2];
    Bool h = (aw & s.wA) != 0 || (rw & s.wR) != 0;
    if (pu.wrote matches tagged Valid .a) begin
      for (Integer i = 0; i < 4; i = i + 1)
        if (fromInteger(i) < s.mn && s.ma[i] == a) h = True;
      if (s.mn > 4) h = True;
      if (a == cellA[2] || a == cellA[2] + 1) hzI[2] <= True;
    end
    if (h) hz[2] <= True;
  endrule

  method Action open(Bit#(32) pc, Bool stl, Seen s);
    cellA[0] <= pc; hzI[0] <= stl; hz[0] <= False; sn[0] <= s;
  endmethod
  method Action see(Seen s);
    sn[0] <= s; hz[0] <= False;
  endmethod
  method Action seeMore(Bit#(32) a);
    sn[0] <= seeCell(sn[0], a);
  endmethod
  method Seen seen = sn[0];
  method Seen seenOut = sn[1];
  method Bool hazard = hz[0];
  method Bool hazardOut = hz[1];
  method Bool stale = hzI[0];
endmodule

interface RStage;
  method Action req(DB b);              // D's bundle
  method Bool busy;                     // holds a bundle, not being dropped
  method Bit#(32) bpc;
  method Bool stale;                    // one of the bundle's two cells was written since D read it
  method Bool done;                     // its registers are read (this cycle's read counts)
  method ActionValue#(Tuple3#(RB, Seen, Bool)) resp;       // to S: the bundle, its watch, stale
  // S's bundle read again (the interlock): R's read circuits, before its own bundle
  method Action redo(DB b);
  method Maybe#(Tuple2#(RB, Seen)) redone;
  method Action abort;                  // drop the bundle (takes effect the next cycle)
  method Action abortRedo;              // drop S's, if one is being read again
  method Maybe#(Tok) wants;
endinterface

// sAsks: S asks the port for a pointer this cycle (S first: the older bundle)
module mkRStage#(TagPort port, Kl1Pu pu, Bool sAsks)(RStage);
  Reg#(Bool) full <- mkReg(False);
  Reg#(DB) own <- mkRegU;               // D's bundle
  Reg#(Maybe#(DB)) again <- mkReg(Invalid);
  Array#(Reg#(Bool)) made <- mkCReg(2, False);     // rb is the bundle's result
  Array#(Reg#(RB)) rb <- mkCRegU(2);
  Watch w <- mkWatch(pu);
  Reg#(Bool) abortReq <- mkReg(False);
  RWire#(Tuple2#(RB, Seen)) redoneW <- mkRWire;

  // the registers the form names, the root's tag test, the first read
  function ActionValue#(Tuple2#(RB, Seen)) read(DB b);
    actionvalue
      let d = b.d;
      Bit#(32) v = b.ir.v;
      Bit#(8) fx = v[23:16];
      Bit#(8) fy = v[15:8];
      Bit#(8) sel = case (d.opsel) 0: fx; 1: fy; default: zeroExtend(v[28:24]); endcase;
      PV a = pu.peekA(truncate(sel));
      PV a2 = pu.peekA(truncate(fy));
      Bool two = d.form == FXy || d.form == FBn || d.form == FDff3 || d.form == FBnBody;
      Bool uses = !(d.form == FPlain && d.mdr < 4 && d.mar != 4 || d.form == FLabel || d.form == FLabelOdsf
                    || d.form == FLabelCell || d.form == FLabelMdr1 || d.form == FLabelMdr2 || d.form == FSpIr);
      // A[y] as it is held may be any marker (put_value); the S stage's tests need a value
      Bool anyKind = d.form == FPlain && !(d.odpf == 2 && d.immV) && d.mar != 4 || d.form == FBnBody;
      // the interlock's watch: the registers this form reads, here and in S's doSet
      Bool pc2 = d.form == FPlain || d.form == FCollect;
      Bool useY = two || d.form == FOdpf0 && d.gmdr2y || d.form == FTag && d.cst == 3;
      Bool useR10 = d.form == FOdpf7 || pc2 && (d.mar == 1 || d.mar == 2);
      Bool useR02 = d.form == FSpIr || pc2 && d.mar == 3;
      Bool useHead = d.form == FLabel && d.head != 0 || d.form == FLabelOdsf && d.odsf == 1
                     || d.form == FLabelMdr1 || d.form == FLabelMdr2 || pc2 && d.head != 0;
      Bit#(64) am = 0; Bit#(32) rm = 0;
      if (uses) am[sel[5:0]] = 1;
      if (useY) am[fy[5:0]] = 1;
      if (useR10) rm['h10] = 1;
      if (useR02) rm[2] = 1;
      if (useHead) rm[{ 1'b1, d.emo1 }] = 1;
      Seen s = Seen { wA: am, wR: rm, ma: replicate(0), mn: 0 };
      RB r = RB { b: b, next: SSet, tok: 0, w1: walk0(a), w2: walk0(a2), second: False, cellV: pvNone, stop: 0 };
      Bit#(8) bad = b.stop != 0 ? b.stop
                  : d.form == FNone ? ssForm
                  : uses && (sel > 63 || two && fy > 63) ? ssIndex
                  : uses && (a.k == KNone || two && a2.k == KNone) ? ssOperand
                  : uses && !anyKind && (a.k != KVal || two && a2.k != KVal) ? ssOperand : 0;
      Bool walk = case (d.form)
        FOdpf3, FFrr, FXy, FBn, FTag: True;
        FOdpf0: (a.tag == (d.imm | 1) && a.tag != d.imm);
        FXTdar: d.xderef;
        FPlain: (d.mdr >= 4 && d.odpf == 2 && d.immV && !sameTag(a.tag, d.imm));
        default: False;
      endcase;
      if (bad != 0) begin r.stop = bad; r.next = SDone; end
      else if (d.form == FLabelCell || walk && (isRef(a) || twoOps(d.form) && isRef(a2))) begin
        Bool sec = !isRef(a);
        Bit#(32) at = d.form == FLabelCell ? b.pc + 2 + signExtend(v[15:0]) : sec ? a2.v : a.v;
        let t <- port.req(at);
        r.tok = t; r.second = d.form != FLabelCell && sec;
        r.next = d.form == FLabelCell ? SCell : SAns;
        s = seeCell(s, at);
      end
      return tuple2(r, s);
    endactionvalue
  endfunction

  Bool waits = full && made[0] && (rb[0].next == SAns || rb[0].next == SCell);

  // one read a cycle: S's bundle first when it is back, else R's own; its own
  // again when E wrote what it read (row 16 (a), (c)).  One circuit for both
  rule doRead (!sAsks && (isValid(again) || full && !abortReq && (!made[0] || w.hazard)));
    let x <- read(fromMaybe(own, again));
    if (isValid(again)) begin redoneW.wset(x); again <= Invalid; end
    else begin rb[0] <= tpl_1(x); made[0] <= True; w.see(tpl_2(x)); end
  endrule
  // the read's answer, when the bundle is still here
  rule doAnswer (waits && !w.hazard && !abortReq && port.tok == rb[0].tok);
    let c <- port.resp;
    rb[0] <= onAnswer(rb[0], c);
  endrule
  rule doAbort (abortReq);
    full <= False; made[0] <= False; abortReq <= False;
  endrule

  method Action req(DB b) if (!full && !abortReq);
    full <= True; own <= b; made[0] <= False;
    w.open(b.pc, False, seenNone);
  endmethod
  method Bool busy = full && !abortReq;
  method Bit#(32) bpc = own.pc;
  method Bool stale = w.stale;
  method Bool done = full && !abortReq && made[1] && !w.hazardOut;
  method ActionValue#(Tuple3#(RB, Seen, Bool)) resp if (full && !abortReq);
    full <= False;
    return tuple3(rb[1], w.seenOut, w.stale);
  endmethod
  method Action redo(DB b);
    again <= tagged Valid b;
  endmethod
  method Maybe#(Tuple2#(RB, Seen)) redone = redoneW.wget;
  method Action abort;
    abortReq <= True;
  endmethod
  method Action abortRedo;
    again <= Invalid;
  endmethod
  method Maybe#(Tok) wants = waits ? tagged Valid rb[0].tok : Invalid;
endmodule

interface SStage;
  method Bool empty;                    // takes R's bundle
  method Action req(RB r, Seen s, Bool stl);
  method Bool busy;                     // holds a bundle (working or done), not being dropped
  method DB bundle;
  method Bool done;
  method Bool hazard;                   // a register or cell read for it was written since
  method Bool stale;                    // one of the bundle's two cells was written since D read it
  method Action redo;                   // the bundle is in R again (the interlock) ...
  method Bool redoing;
  method Action reload(RB r, Seen s);   // ... and back
  method Action abort;                  // drop the bundle (takes effect the next cycle)
  method Bool asks;                     // S asks the port this cycle
  method Maybe#(Tok) wants;
  method ActionValue#(Tuple2#(SRes, SLoad)) resp;
  // F5 pipeline third step (f5_pipeline.md row 21): the held set-up as an
  // offer to E's eop word, while it is done, with nothing it read written
  // since and no stop (cur: the instruction E runs); else why not (Offer.why)
  method Offer offerFor(Bit#(32) cur);
endinterface

module mkSStage#(TagPort port, Kl1Pu pu)(SStage);
  RegFile#(Bit#(9), Bit#(8)) tgt <- mkRegFileFullLoad("build/pu/tgt.hex");
  // the A stage's next address where it is not the next cell (OURS:
  // state.A_STAGE_NEXT, the D-code cells' jumps): {valid, address}, by the low bits
  RegFile#(Bit#(10), Bit#(33)) anext <- mkRegFileFullLoad("build/pu/anext.hex");

  Array#(Reg#(SSt)) stC <- mkCReg(2, SIdle);   // [1]: a bundle in, in the cycle E takes the one before
  Reg#(SSt) st = stC[0];
  Reg#(RB) r <- mkRegU;                 // R's result, the dereference as it goes on
  Reg#(Bit#(16)) start <- mkReg(0);
  Reg#(Bit#(8)) stop <- mkReg(0);
  Reg#(SLoad) ld <- mkRegU;             // the set-up, held for the boundary
  Watch w <- mkWatch(pu);
  Reg#(Bool) abortReq <- mkReg(False);

  let ir = r.b.ir; let dpt = r.b.dpt; let pc = r.b.pc; let d = r.b.d; let tg = r.b.tg;
  let w1 = r.w1; let w2 = r.w2; let cellV = r.cellV;
  Bit#(32) v = ir.v;
  Bit#(8) fx = v[23:16];
  Bit#(8) fy = v[15:8];
  Bit#(32) sx16 = signExtend(v[15:0]);
  Bit#(32) sx24 = signExtend(v[23:0]);
  Bit#(32) label = pc + 2 + sx16;

  function Action take(RB x);
    action r <= x; st <= x.next; stop <= x.stop; endaction
  endfunction
  function Action fail(Bit#(8) s);
    action stop <= s; st <= SDone; endaction
  endfunction

  // the dereference, 2 cycles a pointer (thesis pp. 137-138): the request (the
  // first was R's), then the step on the answer; a constant's cell too
  rule doAsk (st == SAsk && !abortReq);
    let a = (r.second ? w2 : w1).data.v;
    let t <- port.req(a);
    RB n = r; n.tok = t; n.next = SAns;
    r <= n; st <= SAns; w.seeMore(a);
  endrule
  rule doAnswer ((st == SAns || st == SCell) && !abortReq && port.tok == r.tok);
    let c <- port.resp;
    take(onAnswer(r, c));
  endrule
  rule doAbort (abortReq);
    st <= SIdle; abortReq <= False;
  endrule

  rule doSet (st == SSet && !abortReq);
    let own = w1.own; let data = w1.data;
    let d2 = w2.data;
    Bool chained = w1.n != 0;
    Bool mrb = data.tag[0] == 1;
    Bit#(8) row5 = tgt.sub({ 3'd5, data.tag[5:0] });
    Bool unbound5 = row5 == 'h12;                                     // setup.UNBOUND_ROW5
    Bool mrp = w1.any;                                                // MRP_SOME_ON: the complement of SRP
    Bool col = chained && !w1.first2 && !(w1.n == 1 && unbound5);     // S_COL_ONE_UNBOUND
    Maybe#(Maybe#(Bit#(8))) tData = tagged Valid (tagged Valid tgt.sub({ d.tcol, data.tag[5:0] }));
    Maybe#(Maybe#(Bit#(8))) tOwn = tagged Valid (tagged Valid tgt.sub({ d.tcol, own.tag[5:0] }));
    PV last = addr32(w1.ptr.v);
    PV rhead = pu.peekR({ 1'b1, d.emo1 });
    PV r10 = pu.peekR('h10);
    PV r02 = pu.peekR(2);

    let an33 = anext.sub(truncate(pc));
    SLoad l = SLoad { ir: ir, dpt: dpt,
                      r04: pv('h26, pc[31:10] == 0 && an33[32] == 1 ? an33[31:0] : pc + 1),
                      c8: tagged Valid d.c8, mdr1: Invalid, mdr2: Invalid, mar1: Invalid, mar2: Invalid,
                      cond: Invalid, tdar: tagged Valid Invalid, mrp: tagged Valid Invalid, col: tagged Valid Invalid };
    Bit#(16) go = d.start;
    Bit#(8) bad = 0;
    Bool imm1 = own.tag == d.imm;                                     // own[0] == imm

    function Action noop = noAction;
    case (d.form)
      FOdpf3: begin                                                   // 's_odpf3': put_reused_structure
        Bool ok = sameTag(data.tag, d.imm);
        l.mdr1 = tagged Valid data;
        if (chained) l.mar1 = tagged Valid last;
        else if (ok && !mrb && d.m1odpf3) l.mar1 = tagged Valid addr32(data.v);
        l.tdar = tData;
        if (!ok) go = go | 4;
      end
      FOdpf0: begin                                                   // 's_odpf0'
        Bool twin = own.tag == (d.imm | 1) && !imm1;
        if (d.gmdr2y && twin) begin                                   // synth_data._setup_famg, FAMG_TWIN_OTHER
          l.mdr1 = tagged Valid own; l.tdar = tOwn; l.c8 = tagged Valid False;
          go = go | 4;
        end
        else if (imm1) begin                                          // ODPF0_OWN_ROW
          l.mar1 = tagged Valid addr32(own.v); l.mdr1 = tagged Valid pvStale;
        end
        else if (twin && tg.t07[data.tag[5:0]] == 1) begin            // ODPF0_REFX_ROW
          l.mdr1 = tagged Valid own; l.mar1 = tagged Valid addr32(own.v); l.tdar = tOwn;
          go = go | 4;
        end
        else if (sameTag(own.tag, d.imm)) bad = ssRow;
        else begin                                                    // ODPF0_OTHER_ROW
          l.mdr1 = tagged Valid own; l.mar1 = tagged Valid pvStale; l.tdar = tOwn;
          go = go | 4;
        end
        if (d.gmdr2y) begin                                           // FAMG_MDR2_Y, FAMG_OTHER_PTR
          let y = pu.peekA(truncate(fy));
          if (y.k == KNone || fy > 63) bad = ssOperand;
          l.mdr2 = tagged Valid y;
          if (go != d.start) begin l.mar1 = tagged Valid addr32(own.v); l.mar2 = tagged Valid addr32(own.v); end
        end
      end
      FOdpf7: begin                                                   // 's_odpf7': set_marked_value
        if (tg.own[own.tag[5:0]] == 0 || r10.k != KVal) bad = ssRow;
        l.mdr1 = tagged Valid own;
        l.mar1 = tagged Valid addr32(r10.v + zeroExtend(fx));
        l.cond = tagged Valid imm1;
      end
      FFrr: begin                                                     // 'f_r_r'
        l.mdr1 = tagged Valid data; l.mdr2 = tagged Valid addr32(zeroExtend(fx));
      end
      FXy, FDff3: begin                                               // 's_odpf3_xy', 's_odpf3_dff3'
        Bool ok = sameTag(data.tag, d.imm) && sameTag(d2.tag, d.imm);
        l.mdr1 = tagged Valid data; l.mdr2 = tagged Valid d2;
        l.cond = tagged Valid ok;
        if (!ok) go = go | 4;
      end
      FBn: begin                                                      // 's_odpf3_bn'
        l.mdr1 = tagged Valid data; l.mdr2 = tagged Valid d2; l.mar2 = tagged Valid d2;
      end
      FBnBody: begin                                                  // 's_bn_body'
        l.mar1 = tagged Valid own; l.mdr2 = tagged Valid w2.own;
      end
      FSpIr: begin                                                    // 'sp_ir': read_atom
        if (r02.k != KVal) bad = ssOperand;
        l.mar2 = tagged Valid addr32(r02.v); l.mdr2 = tagged Valid addr32(v);
        l.mdr1 = tagged Valid pvStale; l.mar1 = tagged Valid pvStale;
      end
      FLabel: begin
        l.mdr1 = tagged Valid addr32(label);
        if (d.head != 0 && rhead.k != KVal) bad = ssOperand;
        if (d.head == 1) l.mar1 = tagged Valid addr32(rhead.v);       // ENQ_HEAD
        if (d.head == 2) l.mar2 = tagged Valid addr32(rhead.v);
      end
      FLabelOdsf: begin
        l.mar1 = tagged Valid addr32(label);
        l.mdr2 = tagged Valid (d.odsf == 1 ? orStale(rhead) : pvStale);   // LABEL_ODSF_MDR2_EMO1
      end
      FLabelCell: begin                                               // put_structured_constant
        l.mdr1 = tagged Valid (cellV.k == KNone ? pvPoison : cellV);
        l.mar1 = tagged Valid addr32(label);
        if (cellV.k == KVal) l.cond = tagged Valid (cellV.tag == d.imm);
      end
      FLabelMdr1: begin
        l.mdr1 = tagged Valid addr32(label); l.mdr2 = tagged Valid orStale(rhead);
      end
      FLabelMdr2: begin                                               // execute, jump
        l.mdr2 = tagged Valid addr32(label); l.mdr1 = tagged Valid orStale(rhead);
      end
      FXTdar: begin                                                   // 'x_tdar': switch_on_non_vector ..
        l.mdr1 = tagged Valid data; l.mar2 = tagged Valid own;
        l.mar1 = tagged Valid (chained ? w1.ptr : pvStale);
        l.tdar = tData; l.mrp = tagged Valid (tagged Valid mrp); l.col = tagged Valid (tagged Valid col);
      end
      FXTdar0: begin                                                  // 'x_tdar0': b_vector, vector
        l.mdr1 = tagged Valid own; l.mar1 = tagged Valid pvStale; l.tdar = tOwn;
      end
      FTag: begin                                                     // 's_tag'
        Bool o6 = d.odpf == 6; Bool o4 = d.odpf == 4;
        Bool same = sameTag(data.tag, d.imm);
        Bool eq = data.tag == d.imm;
        Bool twin = data.tag == (d.imm | 1) && !eq;
        PV ay = pu.peekA(truncate(fy));
        if (d.g4direct && own.tag[7:1] != 3 && !sameTag(own.tag, d.imm)) begin   // FAMG_ODPF4_DIRECT
          l.mdr1 = tagged Valid own; l.mdr2 = tagged Valid addr32(sx16); l.mar1 = tagged Valid pvStale;
          l.cond = tagged Valid False;
          l.tdar = Invalid; l.mrp = Invalid; l.col = Invalid; l.c8 = Invalid;    // (nothing reset there)
          if (own.tag[0] == 1) begin l.mrp = tagged Valid (tagged Valid True); l.col = tagged Valid (tagged Valid False); end
          go = go | (own.tag[0] == 1 ? 20 : 16);
        end
        else begin
          l.mdr1 = tagged Valid data; l.mar2 = tagged Valid own;                 // S_TAG_MAR2
          if (chained) l.mar1 = tagged Valid last;
          else if (d.m1direct) l.mar1 = tagged Valid addr32(data.v);
          else if (o6) l.mar1 = tagged Valid pvStale;                            // S_MAR1_DIRECT_STALE
          case (d.cst)
            1: l.mdr2 = tagged Valid addr32(zeroExtend(v[23:0]));                // S_CONST
            2: l.mdr2 = tagged Valid addr32(sx16);
            3: begin l.mdr2 = tagged Valid ay; if (ay.k == KNone || fy > 63) bad = ssOperand; end
            default: if (o6) l.mdr2 = tagged Valid own;                          // S_MDR2_OWN
          endcase
          if (o6) begin
            l.tdar = tData;
            if (!chained) l.col = tagged Valid (tagged Valid False);             // S_REPORTS_DIRECT
          end
          l.cond = tagged Valid imm1;
          Maybe#(Maybe#(Bool)) rMrp = tagged Valid (tagged Valid mrp);
          Maybe#(Maybe#(Bool)) rCol = tagged Valid (tagged Valid col);
          Maybe#(Maybe#(Bool)) rOn = tagged Valid (tagged Valid True);
          Maybe#(Maybe#(Bool)) rOff = tagged Valid (tagged Valid False);
          Bit#(16) colBit = col ? 8 : 0;
          Bool m4 = o4 && chained && (twin && d.mmrb4 || eq && mrp && d.cmatch4);
          if (eq || (o6 || m4) && twin && chained) begin
            if ((o6 || m4 || d.g4match && eq) && chained && mrp) begin           // S_CHAIN_MATCH, FAMG_ODPF4_MATCH
              l.mrp = rMrp; l.col = rCol; go = go | 4 | colBit;
            end
          end
          else if (o6 && twin) begin                                             // S_MATCH_DIRECT_MRB
            l.mrp = rOn; l.col = rOff; go = go | 4;
          end
          else if (o6 && !same && !chained && !mrb) begin                        // S_OTHER_ROW
            if (d.otherMrp) l.mrp = rOff;
            if (!d.atEntry) go = go | 16;
          end
          else if (o4 && !chained && !same && data.tag[7:1] != 3 && !mrb && d.other4) go = go | 16;
          else if (o4 && !chained && !same && data.tag[7:1] != 3 && mrb && d.dmrb4) begin
            l.mrp = rOn; l.col = rOff; l.tdar = tData; go = go | 20;             // S_DIRECT_MRB_ODPF4_ENTRIES
          end
          else if (o6 && !same && !chained) begin                                // S_DIRECT_MRB_ROW
            l.mrp = rOn; l.col = rOff; go = go | 20;
          end
          else if ((o6 || o4) && !same && chained) begin                         // S_CHAIN_ROW
            l.mrp = rMrp; l.col = rCol; l.mar1 = tagged Valid w1.ptr;
            if (o4) l.tdar = tData;
            go = go | 16 | (mrp ? 4 : 0) | colBit;
          end
          else bad = ssRow;
        end
      end
      FCollect: begin                                                 // 'collect': collect_list
        if (own.tag == (d.imm | 1) && !imm1 && d.collOther) go = go | 4;
        else if (!imm1) bad = ssRow;
      end
      FPlain: begin
        case (d.mdr)
          1: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), sx16);
          2: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), sx24);
          3: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), zeroExtend(v[23:0]));
          4, 5: begin
            l.mdr1 = tagged Valid own;
            if (d.odpf == 2 && d.immV) begin
              if (sameTag(own.tag, d.imm)) l.cond = tagged Valid True;            // ODPF2_S_COND
              else if (own.tag[7:1] == 3) begin                                   // ODPF2_OTHER_ENTRY
                l.mdr1 = tagged Valid data; l.cond = tagged Valid False;
                Bit#(64) m = own.tag[0] == 1 ? tg.t07 : tg.t06;
                if (chained && m[data.tag[5:0]] == 1 && unbound5) go = go | 4;    // ODPF2_UNBOUND_ROW
              end
              else if (d.fama3 && tg.own[own.tag[5:0]] == 1) go = go | 4;         // FAMA3_ODPF2_ROW
              else bad = ssRow;
            end
          end
          default: noop;
        endcase
      end
      default: bad = ssForm;
    endcase
    if (d.form == FPlain || d.form == FCollect && imm1) begin
      case (d.mar)
        1: begin l.mar1 = tagged Valid addr32(r10.v + zeroExtend(fx)); if (r10.k != KVal) bad = ssOperand; end
        2: begin l.mar1 = tagged Valid addr32(r10.v + zeroExtend(v[27:24])); if (r10.k != KVal) bad = ssOperand; end
        3: begin l.mar1 = tagged Valid addr32(r02.v); if (r02.k != KVal) bad = ssOperand; end
        4: l.mar1 = tagged Valid addr32(own.v);
        default: noop;
      endcase
      if (d.head != 0 && rhead.k == KNone || (d.head == 1 || d.head == 2) && rhead.k != KVal) bad = ssOperand;
      case (d.head)                                                   // NANO_ODPF1, ODSF_MAR, ODSF_MDR
        1: l.mar1 = tagged Valid addr32(rhead.v);
        2: l.mar2 = tagged Valid addr32(rhead.v);
        3: l.mdr2 = tagged Valid rhead;
        default: noop;
      endcase
    end
    if (bad != 0) fail(bad);
    else begin
      ld <= l;                                  // loaded into E at the boundary (the bench)
      start <= go; stop <= 0; st <= SDone;
    end
  endrule

  method Bool empty = stC[1] == SIdle && !abortReq;
  method Action req(RB x, Seen s, Bool stl) if (stC[1] == SIdle && !abortReq);
    r <= x; stC[1] <= x.next; stop <= x.stop; w.open(x.b.pc, stl, s);
  endmethod
  method Bool busy = st != SIdle && !abortReq;
  method DB bundle = r.b;
  method Bool done = st == SDone && !abortReq;
  method Bool hazard = w.hazard;
  method Bool stale = w.stale;
  method Action redo if (st != SIdle && st != SRedo && !abortReq);
    st <= SRedo;
  endmethod
  method Bool redoing = st == SRedo && !abortReq;
  method Action reload(RB x, Seen s) if (st == SRedo && !abortReq);
    take(x); w.see(s);
  endmethod
  method Action abort;
    abortReq <= True;
  endmethod
  method Bool asks = st == SAsk;
  method Maybe#(Tok) wants = (st == SAns || st == SCell) && !abortReq ? tagged Valid r.tok : Invalid;
  method ActionValue#(Tuple2#(SRes, SLoad)) resp if (st == SDone && !abortReq);
    st <= SIdle;
    return tuple2(SRes { start: start, stop: stop, idx: r.b.idx }, ld);
  endmethod
  method Offer offerFor(Bit#(32) cur);
    Bit#(4) why = st == SIdle || abortReq ? 1 : st != SDone ? 2 : w.hazard ? 3 : w.stale ? 4 : stop != 0 ? 5 : 0;
    let s = w.seen;
    return Offer { why: why, l: ld, start: start, cur: cur, npc: pc, wA: s.wA, wR: s.wR, ma: s.ma, mn: s.mn };
  endmethod
endmodule

endpackage
