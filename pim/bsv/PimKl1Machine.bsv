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

// F5 pipeline second step (ref/pu/readme/f5_pipeline.md row 16): R and S
// take D's bundle while E still runs the instruction before, and hold the
// set-up (SLoad) until the boundary, where the bench loads it into E as F
// fetches the entry.  The interlock: the registers and cells R / S read are
// watched; one E writes after R / S read it makes the result stale (hazard:
// R / S again from the bundle once E has ended), and a write to the bundle's
// own two cells drops the bundle (stale: D fetches it again).
interface SStage;
  method Action req(DB b);
  method Bool busy;                     // holds a bundle (working or done), not being dropped
  method Bit#(32) bpc;                  // the bundle's address
  method PV bir;                        // the bundle's instruction cell (the idle test)
  method Bool done;
  method Bool hazard;                   // a register or cell it read was written since
  method Bool stale;                    // one of the bundle's two cells was written since D read it
  method Action redo;                   // R / S again from the bundle (when done)
  method Action abort;                  // drop the bundle (takes effect the next cycle)
  method ActionValue#(Tuple2#(SRes, SLoad)) resp;
  // F5 pipeline third step (f5_pipeline.md row 21): the held set-up as an
  // offer to E's eop word, while it is done, with nothing it read written
  // since and no stop (cur: the instruction E runs); else why not (Offer.why)
  method Offer offerFor(Bit#(32) cur);
endinterface

// SWait: a read is out to the CU; its answer lands in `got`, then `cont`
typedef enum { SIdle, SWait, SOpsReq, SOps, SWalk, SWalkR, SSet, SDone } SSt deriving (Bits, Eq);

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

// F5 CU milestone: the D stage reads the instruction cells through the CU's
// I-cache port, the dereference and a constant's cell through its D-cache
// (the R stage reads operands from the data cache, M92 p. 428),
// split-phase: a read goes out, the stage waits in SWait for the answer.
// F5 pipeline second step: through the CU's R / S port (sport), its own
// queue on the data cache, since R / S now reads while E runs.
module mkSStage#(PimCU cu, Kl1Pu pu)(SStage);
  RegFile#(Bit#(9), Bit#(8)) tgt <- mkRegFileFullLoad("build/pu/tgt.hex");
  // the A stage's next address where it is not the next cell (OURS:
  // state.A_STAGE_NEXT, the D-code cells' jumps): {valid, address}, by the low bits
  RegFile#(Bit#(10), Bit#(33)) anext <- mkRegFileFullLoad("build/pu/anext.hex");

  Reg#(SSt) st <- mkReg(SIdle);
  Reg#(Bit#(32)) pc <- mkReg(0);
  Reg#(PV) ir <- mkReg(pvNone);
  Reg#(PV) dpt <- mkReg(pvNone);
  Reg#(Bit#(9)) idx <- mkReg(0);
  Reg#(SDec) d <- mkRegU;
  Reg#(STags) tg <- mkRegU;
  Reg#(Walk) w1 <- mkRegU;
  Reg#(Walk) w2 <- mkRegU;
  Reg#(Bool) second <- mkReg(False);
  Reg#(PV) cellV <- mkReg(pvNone);
  Reg#(Bit#(16)) start <- mkReg(0);
  Reg#(Bit#(8)) stop <- mkReg(0);
  Reg#(PV) got <- mkRegU;
  Reg#(SSt) cont <- mkReg(SIdle);
  Reg#(SLoad) ld <- mkRegU;             // the set-up, held for the boundary
  Reg#(Bit#(8)) dstop <- mkReg(0);      // D's stop for the bundle (ssNoCell / ssClass)

  // the interlock's watch (F5 pipeline second step).  Port 0: R / S's own
  // rules and the methods; port 1: `track`, after E's commit, so that a
  // write in the cycle R / S read the register counts (R / S saw the old value)
  Array#(Reg#(Bit#(64))) wA <- mkCReg(2, 0);            // the An R / S reads
  Array#(Reg#(Bit#(32))) wR <- mkCReg(2, 0);            // the R registers R / S reads
  Array#(Reg#(Vector#(4, Bit#(32)))) ma <- mkCReg(2, replicate(0));   // the cells read
  Array#(Reg#(Bit#(3))) mn <- mkCReg(2, 0);             // how many (5: more than 4, any write counts)
  Array#(Reg#(Bool)) hz <- mkCReg(2, False);
  Array#(Reg#(Maybe#(Bit#(32)))) cellW <- mkCReg(2, Invalid);   // the bundle's address (its two cells)
  Array#(Reg#(Bool)) hzI <- mkCReg(2, False);
  Array#(Reg#(Bit#(2))) owed <- mkCReg(2, 0);           // answers owed to a dropped bundle
  Reg#(Bool) abortReq <- mkReg(False);

  function Action clearWatch;
    action wA[0] <= 0; wR[0] <= 0; mn[0] <= 0; hz[0] <= False; endaction
  endfunction

  function Action issue(Bool i, Bit#(32) a, SSt k);
    action
      MemReq r = MemReq { op: MRead, a: a, d: pvNone };
      cu.sport.req(r);
      cont <= k; st <= SWait;
      if (mn[0] < 4) begin
        let v = ma[0]; v[mn[0]] = a; ma[0] <= v; mn[0] <= mn[0] + 1;
      end
      else mn[0] <= 5;
    endaction
  endfunction
  rule gotD (st == SWait && cont != SWalkR && owed[0] == 0 && !abortReq);
    let c <- cu.sport.resp; got <= c; st <= cont;
  endrule
  // an answer owed to a dropped bundle
  rule dropResp (owed[0] != 0);
    let c <- cu.sport.resp; owed[0] <= owed[0] - 1;
  endrule
  // abort's effect, the cycle after: an answer still out is owed
  rule doAbort (abortReq);
    if (st == SWait) owed[1] <= owed[1] + 1;
    st <= SIdle; cellW[0] <= Invalid; hzI[0] <= False; clearWatch;
    abortReq <= False;
  endrule

  // E's writes against the watch (fires every cycle)
  (* fire_when_enabled, no_implicit_conditions *)
  rule track;
    match {.aw, .rw} = pu.regsWritten;
    Bool h = (aw & wA[1]) != 0 || (rw & wR[1]) != 0;
    if (pu.wrote matches tagged Valid .a) begin
      for (Integer i = 0; i < 4; i = i + 1)
        if (fromInteger(i) < mn[1] && ma[1][i] == a) h = True;
      if (mn[1] > 4) h = True;
      if (cellW[1] matches tagged Valid .c &&& (a == c || a == c + 1)) hzI[1] <= True;
    end
    if (h) hz[1] <= True;
  endrule

  Bit#(32) v = ir.v;
  Bit#(8) fx = v[23:16];
  Bit#(8) fy = v[15:8];
  Bit#(32) sx16 = signExtend(v[15:0]);
  Bit#(32) sx24 = signExtend(v[23:0]);
  Bit#(32) label = pc + 2 + sx16;

  function Action fail(Bit#(8) s);
    action stop <= s; st <= SDone; endaction
  endfunction

  // the constant's cell is an operand (the D-cache); the second instruction
  // cell comes with the instruction (the I-cache)
  rule doOpsReq (st == SOpsReq && !abortReq);
    issue(False, label, SOps);
  endrule

  // the operands the form names, and the second instruction cell (dpt_ir) or
  // a constant's cell
  rule doOps (st == SOps && !abortReq);
    cellV <= got;
    Bit#(8) sel = case (d.opsel) 0: fx; 1: fy; default: zeroExtend(v[28:24]); endcase;
    PV own = pu.peekA(truncate(sel));
    PV own2 = pu.peekA(truncate(fy));
    w1 <= walk0(own); w2 <= walk0(own2);
    second <= False;
    Bool two = d.form == FXy || d.form == FBn || d.form == FDff3 || d.form == FBnBody;
    Bool uses = !(d.form == FPlain && d.mdr < 4 && d.mar != 4 || d.form == FLabel || d.form == FLabelOdsf
                  || d.form == FLabelCell || d.form == FLabelMdr1 || d.form == FLabelMdr2 || d.form == FSpIr);
    // A[y] as it is held may be any marker (put_value); the S stage's tests need a value
    Bool anyKind = d.form == FPlain && !(d.odpf == 2 && d.immV) && d.mar != 4 || d.form == FBnBody;
    // the interlock's watch: the registers this form reads, here and in doSet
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
    wA[0] <= am; wR[0] <= rm;
    if (d.form == FNone) fail(ssForm);
    else if (uses && (sel > 63 || two && fy > 63)) fail(ssIndex);
    else if (uses && (own.k == KNone || two && own2.k == KNone)) fail(ssOperand);
    else if (uses && !anyKind && (own.k != KVal || two && own2.k != KVal)) fail(ssOperand);
    else begin
      Bool walk = case (d.form)
        FOdpf3, FFrr, FXy, FBn, FTag: True;
        FOdpf0: (own.tag == (d.imm | 1) && own.tag != d.imm);
        FXTdar: d.xderef;
        FPlain: (d.mdr >= 4 && d.odpf == 2 && d.immV && !sameTag(own.tag, d.imm));
        default: False;
      endcase;
      st <= walk && (isRef(own) || isRef(own2) && (d.form == FXy || d.form == FBn)) ? SWalk
            : d.form == FLabelCell ? SWalk : SSet;
    end
  endrule

  // the dereference, a pointer a cycle (and FLabelCell's second read, dpt_ir)
  // (F5 CU: a read goes to the CU only for a pointer followed, or
  // FLabelCell's second instruction cell; the walk's step on the answer is
  // doWalkR)
  rule doWalk (st == SWalk && !abortReq);
    Bool two = d.form == FXy || d.form == FBn;
    Walk w = second ? w2 : w1;
    if (d.form == FLabelCell) st <= SSet;          // F5 pipeline: dpt_ir came with D's bundle
    else if (!isRef(w.data)) begin
      if (two && !second) second <= True; else st <= SSet;
    end
    else issue(False, w.data.v, SWalkR);
  endrule

  // F5 pipeline: the step is taken on the answer itself, so a pointer costs
  // 2 cycles (the request, the answer), as the thesis's S stage (pp. 137-138)
  rule doWalkR (st == SWait && cont == SWalkR && owed[0] == 0 && !abortReq);
    Walk w = second ? w2 : w1;
    let c <- cu.sport.resp;
    if (c.k != KVal || w.n == 63) fail(ssChain);
    else begin
      Walk n = Walk { own: w.own, data: c, ptr: w.data, n: w.n + 1, any: w.any || c.tag[0] == 1,
                      first2: w.n == 0 ? (w.first2 || c.tag[0] == 1) : w.first2 };
      if (second) w2 <= n; else w1 <= n;
      st <= SWalk;
    end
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

  // R: from D's bundle; a constant's cell is read on the D port (SOpsReq),
  // otherwise the operands are read at once (SOps)
  method Action req(DB b) if (st == SIdle && !abortReq);
    pc <= b.pc; ir <= b.ir; dpt <= b.dpt; idx <= b.idx; d <= b.d; tg <= b.tg; dstop <= b.stop;
    cellW[0] <= tagged Valid b.pc; hzI[0] <= False; clearWatch;
    if (b.stop != 0) begin stop <= b.stop; st <= SDone; end
    else st <= b.d.form == FLabelCell ? SOpsReq : SOps;
  endmethod
  method Bool busy = st != SIdle && !abortReq;
  method Bit#(32) bpc = pc;
  method PV bir = ir;
  method Bool done = st == SDone && !abortReq;
  method Bool hazard = hz[0];
  method Bool stale = hzI[0];
  method Action redo if (st == SDone && !abortReq);
    clearWatch;
    if (dstop != 0) begin stop <= dstop; st <= SDone; end
    else st <= d.form == FLabelCell ? SOpsReq : SOps;
  endmethod
  method Action abort;
    abortReq <= True;
  endmethod
  method ActionValue#(Tuple2#(SRes, SLoad)) resp if (st == SDone && !abortReq);
    st <= SIdle; cellW[0] <= Invalid;
    return tuple2(SRes { start: start, stop: stop, idx: idx }, ld);
  endmethod
  method Offer offerFor(Bit#(32) cur);
    Bit#(4) why = st == SIdle || abortReq ? 1 : st != SDone ? 2 : hz[0] ? 3 : hzI[0] ? 4 : stop != 0 ? 5 : 0;
    return Offer { why: why, l: ld, start: start, cur: cur, npc: pc,
                   wA: wA[0], wR: wR[0], ma: ma[0], mn: mn[0] };
  endmethod
endmodule

endpackage
