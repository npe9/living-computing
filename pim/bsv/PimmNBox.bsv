// PIM/m core: the merger box.  merge(In, ^Out) "creates a built-in
// constant time merger" (PIMOS manual).  Since 2026-12-01 the merger is
// the firmware's (owner decision "Replace"; pimm.py i_merge and
// merger_bind, the arms read on the held KL1 microcode by
// ref/pu/u3e_merger.py, ref/pu/readme/u3e.md "The merger replacement"):
// a merger input is a cell {MGHOK, R}, R a five-cell record
//   R + 0 the output, R + 1 {GOAL, n} the number of inputs,
//   R + 2 {FPREC, the foster parent} (here the current shoen's record, 0
//   the root), R + 3 {MOD, m}, R + 4 {INTo, pc - m} (the merge
//   instruction's module and offset),
// and the merger acts when its input cell is unified (the data box
// answers UMerge instead of writing the cell).
//
//   create(out, m, off)  the record and the input cell off the heap (six
//                        cells: R, then the cell at R + 5), the current
//                        shoen's count + 1; answered NMade, a = {REFo, cell}
//   act(strm, w)         strm a reference to an input cell, w what it is
//                        unified with: pimm.py merger_bind, step for step,
//                        in the same order of cells taken and written.
//                        Answered by a sequence of results, each but the
//                        last (NDone or NUnimp) followed by resume once
//                        the exec stage has done its part:
//                          NWake a     the output was waited on: wake a.val
//                          NGoal a b   a ready goal of $merger_unify(a, b)
//                                      of the current shoen (a vector's
//                                      element, or a list to an output that
//                                      is another merger's input; the
//                                      firmware's {COD, 210}, OURS code)
//                          NEnd fp     a merger closed: one less on shoen
//                                      fp's count (the shoen box's ended)
//
// The firmware's free lists are not modelled (pimm.py has none).  A
// merger goal for a foster parent other than the current shoen, and a
// foster parent not running, are refused here (NUnimp; pimm.py takes the
// first, census 2026-12-01: only in m4_shoen, which has no Bluespec run).
// pimm.py's dereference is followed: it stops at UNDF, HOOK and MGHOK, and
// a reference with its MRB on on the way marks the result.
package PimmNBox;

import FIFO::*;
import Vector::*;
import PimmGen::*;
import PimmTypes::*;
import PimmMem::*;
import PimmGBox::*;

typedef enum { NDone, NWake, NGoal, NEnd, NUnimp, NMade } NKind deriving (Bits, Eq);
typedef struct { NKind k; Cell a; Cell b; Addr fp; } NResult deriving (Bits);

interface PimmNBox;
  method Action create(Cell out, Addr modA, Bit#(32) off);
  method Action act(Cell strm, Cell w);
  method Action resume;
  method ActionValue#(NResult) result;
endinterface

Bit#(8) tag_MGOAL = 8'h3c;          // the record's count word (the held microcode's write at merge)

typedef enum {
  NIdle, NWait,
  NCr1, NCr2, NCr3, NCr4, NCr5, NCr6, NCr7, NCr8, NCr9,
  NDf,                                                      // the dereference
  NB1, NB2, NB3, NB4, NB5, NB6, NB7,                        // bind: the input, the parent, strmx
  NM1, NM2c, NM3c, NM4c, NM5c, NM6c, NM7c, NM2r, NM8, NM9,   // a message
  NT0, NT1, NT2, NT3,                                       // the input's tail
  NO1, NO2, NOg,                                            // the output
  NC0, NC1, NC2, NC3, NUnw,                                 // an input closed
  NV0, NV1, NV2, NV3, NV4, NV5, NV6, NVL1, NVL2                  // a vector
} NState deriving (Bits, Eq);

module mkPimmNBox#(MemPort mem, PimmGBox gbox)(PimmNBox);
  Reg#(NState)   st     <- mkReg(NIdle);
  Reg#(NState)   after  <- mkRegU;     // NWait: where resume goes
  FIFO#(NResult) resQ   <- mkFIFO;
  Addr shCount  = fromInteger(lay_SH_COUNT);
  Addr shStatus = fromInteger(lay_SH_STATUS);

  // the request
  Reg#(Cell)     strm   <- mkRegU;     // the reference that reached the input cell
  Reg#(Addr)     inCell <- mkRegU;     // the input cell (a new one after strmx)
  Reg#(Addr)     rec    <- mkRegU;     // its record
  Reg#(Cell)     v      <- mkRegU;     // the value bound to the input
  Reg#(Cell)     cOut   <- mkRegU;     // create: the output
  Reg#(Addr)     cMod   <- mkRegU;
  Reg#(Bit#(32)) cOff   <- mkRegU;
  Reg#(Addr)     obj    <- mkRegU;
  // the dereference: dw followed, dOn a REFx on the way; the result in
  // dRes and, for a reference, its cell in dCell; then st := dRet
  Reg#(Cell)     dw     <- mkRegU;
  Reg#(Bool)     dOn    <- mkRegU;
  Reg#(Cell)     dRes   <- mkRegU;
  Reg#(Cell)     dCell  <- mkRegU;
  Reg#(NState)   dRet   <- mkRegU;
  // a message
  Reg#(Addr)     cons   <- mkRegU;
  Reg#(Bool)     copy   <- mkRegU;
  Reg#(Cell)     cdr    <- mkRegU;     // the cdr cell as read (the reuse arm's tail)
  Reg#(Cell)     carV   <- mkRegU;
  Reg#(Addr)     newc   <- mkRegU;
  Reg#(Cell)     varR   <- mkRegU;     // {REFo, the new variable}
  Reg#(Addr)     outCons <- mkRegU;
  // the output: oldOut bound to ow, then st := oRet
  Reg#(Cell)     oldOut <- mkRegU;
  Reg#(Cell)     ow     <- mkRegU;
  Reg#(NState)   oRet   <- mkRegU;
  // the foster parents of the mergers closed, their ends still to come
  Vector#(8, Reg#(Addr)) fps <- replicateM(mkRegU);
  Reg#(UInt#(4)) nfp    <- mkReg(0);
  // a vector
  Reg#(Addr)     vBase  <- mkRegU;
  Reg#(Bit#(32)) vN     <- mkRegU;
  Reg#(Bit#(32)) vK     <- mkRegU;

  Bit#(32) curFp = gbox.shoen == 0 ? 0 : absAddr(gbox.shoen);

  function Action answer(NKind k, Cell a, Cell b, Addr fp, NState next);
    action
      resQ.enq(NResult { k: k, a: a, b: b, fp: fp });
      after <= next;
      st <= (k == NDone || k == NUnimp || k == NMade) ? NIdle : NWait;
    endaction
  endfunction
  Action done = answer(NDone, ?, ?, ?, NIdle);
  Action unimp = answer(NUnimp, ?, ?, ?, NIdle);

  function Action deref(Cell w, NState ret);
    action
      dRet <= ret;
      if (isRef(w)) begin
        dw <= w;
        dOn <= w.tag[0] == 1;
        mem.read(cellAddr(w));
        st <= NDf;
      end
      else begin
        dRes <= w;
        st <= ret;
      end
    endaction
  endfunction

  rule derefStep (st == NDf);
    let c <- mem.data;
    if (isUnboundCell(c)) begin
      dRes <= dOn ? marked(dw) : dw;
      dCell <= c;
      st <= dRet;
    end
    else if (isRef(c)) begin
      dOn <= dOn || c.tag[0] == 1;
      dw <= c;
      mem.read(cellAddr(c));
    end
    else begin
      dRes <= dOn ? marked(c) : c;
      st <= dRet;
    end
  endrule

  // ---- create: R, R + 1 .. R + 4, the input cell R + 5; the count
  rule cr1 (st == NCr1);
    let a <- gbox.allocResult;
    obj <= a;
    mem.write(a, cOut);
    st <= NCr2;
  endrule
  rule cr2 (st == NCr2);
    mem.write(obj + 1, mkCell(tag_MGOAL, 1));
    st <= NCr3;
  endrule
  rule cr3 (st == NCr3);
    mem.write(obj + 2, mkCell(tag_FPREC, curFp));
    st <= NCr4;
  endrule
  rule cr4 (st == NCr4);
    mem.write(obj + 3, mkCell(tag_MOD, absAddr(cMod)));
    st <= NCr5;
  endrule
  rule cr5 (st == NCr5);
    mem.write(obj + 4, intC(cOff));
    st <= NCr6;
  endrule
  rule cr6 (st == NCr6);
    mem.write(obj + 5, mkCell(tag_MGHOK, absAddr(obj)));
    if (gbox.shoen == 0) answer(NMade, mkCell(tag_REFo, absAddr(obj + 5)), ?, ?, NIdle);
    else st <= NCr7;
  endrule
  rule cr7 (st == NCr7);
    mem.read(gbox.shoen + shCount);
    st <= NCr8;
  endrule
  rule cr8 (st == NCr8);
    let c <- mem.data;
    mem.write(gbox.shoen + shCount, intC(c.val + 1));
    answer(NMade, mkCell(tag_REFo, absAddr(obj + 5)), ?, ?, NIdle);
  endrule

  // ---- bind: the record, then what the input meets
  rule b1 (st == NB1);
    let c <- mem.data;
    rec <= cellAddr(c);
    deref(v, NB2);
  endrule

  rule b2 (st == NB2);
    let x = dRes;
    if (isRef(x)) begin
      if (cellAddr(x) == inCell) done;                       // 'self'
      else if (dCell.tag == tag_UNDF) begin                  // 'var': the variable := {REF, the input}
        mem.write(cellAddr(x), mkCell(tag_REFo | ((x.tag | strm.tag) & 1), absAddr(inCell)));
        done;
      end
      else unimp;                                            // a waited-on variable, another input
    end
    else begin
      v <= x;
      mem.read(rec + 2);                                     // the parent check (3cff / 3de7)
      st <= NB3;
    end
  endrule

  rule b3 (st == NB3);
    let c <- mem.data;
    if (c.val == 0 || c.val == curFp) st <= NB5;
    else begin
      mem.read(cellAddr(c) + shStatus);
      st <= NB4;
    end
  endrule

  rule b4 (st == NB4);
    let c <- mem.data;
    if (c.val != fromInteger(lay_STARTED)) unimp;            // not running: not decoded
    else st <= NB5;
  endrule

  // 'strmx' (3e35-3e40): the old cell := the value MRB on (an atom too), a new input cell
  rule b5 (st == NB5);
    if (strm.tag[0] == 1) begin
      Cell x = v.tag < 8'h20 ? mkCell(v.tag | 1, v.val) : v;
      v <= x;
      mem.write(inCell, x);
      gbox.alloc(1);
      st <= NB6;
    end
    else st <= NB7;
  endrule

  rule b6 (st == NB6);
    let a <- gbox.allocResult;
    inCell <= a;
    mem.write(a, mkCell(tag_MGHOK, absAddr(rec)));
    st <= NB7;
  endrule

  // what the value is
  rule b7 (st == NB7);
    Bit#(8) t = v.tag & 8'hfe;
    if (t == tag_LISTo) begin
      cons <= cellAddr(v);
      mem.read(cellAddr(v) + 1);
      st <= NM1;
    end
    else if ((t == tag_ATOMo && v.val == 0) || t == tag_VECT0o) st <= NC0;   // [] and {}
    else if (t >= tag_VECT0o + 2 && t <= tag_VECT0o + 12) begin
      vBase <= cellAddr(v);
      vN <= zeroExtend((t - tag_VECT0o) >> 1);
      st <= NV0;
    end
    else if (t == tag_VECT0o + 14) begin                      // 7 or more: the descriptor
      mem.read(cellAddr(v));
      st <= NVL1;
    end
    else unimp;                                               // illegal_merger_input: not decoded
  endrule

  // ---- a message: v a list (cons its cell)
  rule m1 (st == NM1);
    let c <- mem.data;
    cdr <= c;
    // copied when MRB on ('listx'), or when the cdr cell holds the
    // variable itself (pimm.py's in-cons variable, OURS)
    Bool cp = v.tag[0] == 1 || c.tag == tag_UNDF || isHook(c);
    copy <= cp;
    if (cp) begin
      mem.read(cons);
      st <= NM2c;
    end
    else begin
      gbox.newVar;
      st <= NM2r;
    end
  endrule

  // the copying arm: the car taken and marked in place (pimm.py taken(mark=True))
  rule m2c (st == NM2c);
    let c <- mem.data;
    if (isUnboundCell(c)) carV <= mkCell(tag_REFx, absAddr(cons));
    else begin
      carV <= marked(c);
      if (marked(c) != c) mem.write(cons, marked(c));
    end
    st <= NM3c;
  endrule

  rule m3c (st == NM3c);
    if (!isUnboundCell(cdr)) mem.write(cons + 1, marked(cdr));   // the old cdr cell marked
    gbox.alloc(2);
    st <= NM4c;
  endrule

  rule m4c (st == NM4c);
    let a <- gbox.allocResult;
    newc <= a;
    mem.write(a, carV);
    st <= NM5c;
  endrule

  rule m5c (st == NM5c);
    gbox.newVar;
    st <= NM6c;
  endrule

  rule m6c (st == NM6c);
    let r <- gbox.newVarResult;
    varR <= r;
    mem.write(newc + 1, r);
    outCons <= newc;
    st <= NM8;
  endrule

  // the reuse arm ('reuse', 3d01-3d0c): the cons is the output's
  rule m2r (st == NM2r);
    let r <- gbox.newVarResult;
    varR <= r;
    mem.write(cons + 1, r);
    outCons <= cons;
    st <= NM8;
  endrule

  // the record's output word := the new variable; the old output := the cons
  rule m8 (st == NM8);
    mem.read(rec);
    st <= NM9;
  endrule

  rule m9 (st == NM9);
    let c <- mem.data;
    mem.write(rec, varR);
    oldOut <= c;
    ow <= mkCell(tag_LISTo, absAddr(outCons));
    oRet <= NT0;
    st <= NO1;
  endrule

  // ---- the input's tail (3d87-3d89, then 3c43 again)
  rule t0 (st == NT0);
    if (copy) begin
      mem.read(cons + 1);
      st <= NT1;
    end
    else deref(cdr, NT2);
  endrule

  rule t1 (st == NT1);
    let c <- mem.data;
    if (c.tag == tag_UNDF || isHook(c)) begin                 // the variable in the cell itself (OURS)
      dRes <= mkCell(tag_REFx, absAddr(cons + 1));
      dCell <= c;
      st <= NT2;
    end
    else deref(marked(c), NT2);
  endrule

  rule t2 (st == NT2);
    let x = dRes;
    Bit#(8) t = x.tag & 8'hfe;
    if (isRef(x)) begin
      if (dCell.tag != tag_UNDF) unimp;                       // not a plain variable: not read
      else begin
        mem.write(cellAddr(x), mkCell(tag_REFo | (x.tag & 1), absAddr(inCell)));
        done;
      end
    end
    else begin
      // bound: back to the dispatch (3d89 -> 3c43) as an input value:
      // 'tail_list' a message, 'tail_nil' the close, 'tail_vect2' the
      // vector arm (2026-12-01, PIMOS after the link), else loud
      v <= x;
      st <= NB7;
    end
  endrule

  // ---- the output: oldOut := ow, then oRet
  rule o1 (st == NO1);
    deref(oldOut, NO2);
  endrule

  rule o2 (st == NO2);
    let o = dRes;
    if (!isRef(o)) unimp;                                     // 'out_bound': not decoded
    else if (dCell.tag == tag_MGHOK && (ow.tag & 8'hfe) == tag_LISTo) begin
      // 'out_input': the goal ({LIST, cons}, {REF, the other input})
      mem.read(cellAddr(dCell) + 2);
      st <= NOg;
    end
    else if (dCell.tag == tag_MGHOK) begin
      // [] to another merger's input ('nil_out_input'): that merger's
      // bind of [] (the parent check, strmx, its close)
      strm <= o;
      inCell <= cellAddr(o);
      rec <= cellAddr(dCell);
      v <= ow;
      mem.read(cellAddr(dCell) + 2);
      st <= NB3;
    end
    else begin
      mem.write(cellAddr(o), ow);
      if (isHook(dCell)) answer(NWake, dCell, ?, ?, oRet);    // 'out_hook': its goals woken
      else st <= oRet;
    end
  endrule

  rule og (st == NOg);
    let c <- mem.data;
    if (c.val != curFp) unimp;                                // another shoen's merger: not here
    else answer(NGoal, ow, mkCell(tag_REFo, absAddr(cellAddr(dRes))), ?, oRet);
  endrule

  // ---- an input closed ('nil'): count - 1; at 0 the output := [] and the end
  rule c0 (st == NC0);
    mem.read(rec + 1);
    st <= NC1;
  endrule

  rule c1 (st == NC1);
    let c <- mem.data;
    Bit#(32) n = c.val - 1;
    if (n != 0) begin
      mem.write(rec + 1, mkCell(tag_MGOAL, n));
      st <= NUnw;
    end
    else begin
      mem.read(rec + 2);
      st <= NC2;
    end
  endrule

  rule c2 (st == NC2);
    let c <- mem.data;
    if (nfp == 8) unimp;                                      // a chain of more than 8 mergers
    else begin
      fps[nfp] <= c.val == 0 ? 0 : cellAddr(c);
      nfp <= nfp + 1;
      mem.read(rec);
      st <= NC3;
    end
  endrule

  rule c3 (st == NC3);
    let c <- mem.data;
    oldOut <= c;
    ow <= mkCell(tag_ATOMo, 0);
    oRet <= NUnw;
    st <= NO1;
  endrule

  // the ends, the innermost merger's first (pimm.py's recursion)
  rule unw (st == NUnw);
    if (nfp == 0) done;
    else begin
      nfp <= nfp - 1;
      answer(NEnd, ?, ?, fps[nfp - 1], NUnw);
    end
  endrule

  // ---- a vector ('vect2'): count + n - 1, then from the last element a
  // new input cell and a goal of $merger_unify(element, input)
  rule vl1 (st == NVL1);
    let c <- mem.data;
    vBase <= cellAddr(c);
    mem.read(cellAddr(v) + 1);
    st <= NVL2;
  endrule

  rule vl2 (st == NVL2);
    let c <- mem.data;
    vN <= c.val;
    st <= NV0;
  endrule

  rule v0 (st == NV0);
    mem.read(rec + 1);
    st <= NV1;
  endrule

  rule v1 (st == NV1);
    let c <- mem.data;
    mem.write(rec + 1, mkCell(tag_MGOAL, c.val + vN - 1));
    st <= NV2;
  endrule

  rule v2 (st == NV2);
    mem.read(rec + 2);
    st <= NV3;
  endrule

  rule v3 (st == NV3);
    let c <- mem.data;
    vK <= vN;
    if (vN != 0 && c.val != curFp) unimp;                    // another shoen's merger: not here
    else st <= NV4;
  endrule

  rule v4 (st == NV4);
    if (vK == 0) done;
    else if (v.tag[0] == 1) begin
      // the vector MRB on ('listx_tail_vect2', 'vect2x'): the element cell
      // marked in place first, as pimm.py; a variable in the cell is
      // left there (OURS: the firmware moves it onto the merger's input
      // cell, 'vect2x_cellvar', not decoded past 4d25)
      mem.read(vBase + truncate(vK - 1));
      st <= NV6;
    end
    else begin
      gbox.alloc(1);
      st <= NV5;
    end
  endrule

  rule v6 (st == NV6);
    let c <- mem.data;
    if (marked(c) != c) mem.write(vBase + truncate(vK - 1), marked(c));
    gbox.alloc(1);
    st <= NV5;
  endrule

  rule v5 (st == NV5);
    let a <- gbox.allocResult;
    mem.write(a, mkCell(tag_MGHOK, absAddr(rec)));
    vK <= vK - 1;
    answer(NGoal, mkCell(tag_REFo | (v.tag & 1), absAddr(vBase + truncate(vK - 1))),
           mkCell(tag_REFo, absAddr(a)), ?, NV4);
  endrule

  method Action create(Cell o, Addr m, Bit#(32) off) if (st == NIdle);
    cOut <= o;
    cMod <= m;
    cOff <= off;
    gbox.alloc(6);
    st <= NCr1;
  endmethod

  method Action act(Cell s, Cell w) if (st == NIdle);
    strm <= s;
    inCell <= cellAddr(s);
    v <= w;
    nfp <= 0;
    mem.read(cellAddr(s));
    st <= NB1;
  endmethod

  method Action resume if (st == NWait);
    st <= after;
  endmethod

  method ActionValue#(NResult) result;
    resQ.deq;
    return resQ.first;
  endmethod
endmodule

endpackage
