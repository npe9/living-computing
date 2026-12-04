// StretchLookAhead.bsv
//
// The four-level look-ahead as a stage module (idiomatic-Bluespec
// rewrite step 5b, docs/microarchitecture_plan.md §1c): it owns the
// level ring and its head/tail/count, collects arriving operands and
// issues fetches every clock (collect), and gives the core's decision
// arms the levels plus the three things they do to them -- retire the
// head, load a new level at the tail, cancel everything on a wrong
// branch guess.

package StretchLookAhead;

import Vector::*;
import StretchTypes::*;
import StretchStorage::*;

interface LookAhead;
  method Action collect();                  // every clock: gather arrivals, issue one fetch
  method Vector#(4, LaLevel) levels();      // the levels after this clock's arrivals
  method Bit#(2) head();
  method Bit#(2) tail();
  method Bit#(3) count();
  method LaLevel headLevel();
  method Action retireHead();               // free the head, release levels waiting on it
  method Action load(LaLevel lv);           // a new level at the tail
  method Action cancelAll();                // wrong guess: every level, tail = head
endinterface

// Retire the head level: free it, release any level waiting on it.
function Vector#(4, LaLevel) releaseHead(Vector#(4, LaLevel) nl, Bit#(2) head);
  nl[head].valid = False;
  for (Integer k = 0; k < 4; k = k + 1)
    if (nl[k].waitFor matches tagged Valid .w &&& w == head) nl[k].waitFor = tagged Invalid;
  return nl;
endfunction

module mkLookAhead #(StretchStorage st) (LookAhead);
  // ---- Stage 3a: the look-ahead (docs/microarchitecture_plan.md §6,
  // Buchholz ch.15, Cocke & Kolsky §III.C). Four levels in a ring;
  // E-box-class instructions (VFL, connectives, floating point) leave
  // the instruction unit into a level with their operand address, the
  // levels' fetches are issued ahead through their own bus channels,
  // and the arithmetic unit removes levels in order, executing each
  // once its operand is present. A level whose operand address equals
  // that of an earlier unretired level waits for that level to retire
  // before fetching (a store ahead of a load to the same word: the
  // LAAR's job, here done conservatively for any earlier level). In
  // this first cut an I-box-class instruction waits for the levels to
  // drain before executing (no recovery levels yet), and so does a
  // load behind a progressive-indexing instruction, whose index
  // register is modified only at execution.
  // Two ports (mkCReg): port 0 is collect() (the core's every-clock
  // rl_la_fetch), port 1 every other method (called from the core's
  // decision arms, which run after it in the same clock) -- the one
  // intra-clock ordering the old monolithic step() relied on, now
  // explicit.
  Vector#(4, Array#(Reg#(LaLevel))) la <- replicateM(mkCReg(2, LaLevel{valid: False, kind: Whole, ibox: False, di: tagged Invalid,
        pc: 0, len: Half, da: tagged Invalid, data: tagged Invalid, fetchIssued: False,
        da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False,
        waitFor: tagged Invalid, fwd: False, branch: False, target: 0, storeAddr: tagged Invalid,
        storeAddr2: tagged Invalid, carry: LaCarry{addr: 0, lbo: 0}}));
  function Vector#(4, LaLevel) laRead(Integer port);
    Vector#(4, LaLevel) v = newVector;
    for (Integer k = 0; k < 4; k = k + 1) v[k] = la[k][port];
    return v;
  endfunction
  function Action laWrite(Integer port, Vector#(4, LaLevel) v) =
    action
      for (Integer k = 0; k < 4; k = k + 1) la[k][port] <= v[k];
    endaction;
  Reg#(Bit#(2)) laHead  <- mkReg(0);
  Reg#(Bit#(2)) laTail  <- mkReg(0);
  Reg#(Bit#(3)) laCount <- mkReg(0);

  method Action collect();
    Vector#(4, LaLevel) nl = laRead(0);
    for (Integer k = 0; k < 4; k = k + 1)
      if (nl[k].valid && nl[k].fetchIssued && !isValid(nl[k].data) && st.laReady(fromInteger(k))) begin
        let d <- st.laResp(fromInteger(k));
        nl[k].data = tagged Valid d;
      end
      else if (nl[k].valid && nl[k].fetch2Issued && !isValid(nl[k].data2) && st.laReady(fromInteger(k))) begin
        let d <- st.laResp(fromInteger(k));
        nl[k].data2 = tagged Valid d;
      end
    // STORE-CLOSE-TO-FETCH FORWARDING (case (3); StretchCore's
    // storeFetchForwarding note has the sources).  A level marked `fwd`
    // waited for the store level ahead of it (waitFor); that level's
    // store was made in the clock it retired, so on the first clock after
    // the release the word is st.forwardedStore(), and the level takes it
    // from there: no memory fetch is made.  If the store level stored
    // nothing to this word (a suppressed store), the level falls back to
    // an ordinary fetch, issued below in the same clock.
    for (Integer k = 0; k < 4; k = k + 1)
      if (nl[k].valid && nl[k].fwd && !isValid(nl[k].waitFor) && !isValid(nl[k].data)) begin
        if (st.forwardedStore() matches tagged Valid {.fa, .fd} &&& nl[k].da == tagged Valid fa)
          nl[k].data = tagged Valid fd;
        nl[k].fwd = False;
      end
    Bool issuedLa = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (!issuedLa && nl[k].valid && isValid(nl[k].da) && !nl[k].fetchIssued && !isValid(nl[k].waitFor)
          && !isValid(nl[k].data) && !nl[k].fwd) begin
        // An FP level yields the bus to a waiting instruction fetch
        // (StretchStorage memCtl; R23-9732 Fig. 3.1.21).
        Bool isFp = False;
        if (nl[k].di matches tagged Fp .*) isFp = True;
        st.laReq(fromInteger(k), validValue(nl[k].da), isFp);
        nl[k].fetchIssued = True;
        issuedLa = True;
      end
      // A crossing field's second operand word (`da2`, StretchCore's A6
      // step 2 note), on the same channel once the first has arrived.
      else if (!issuedLa && nl[k].valid && isValid(nl[k].da2) && isValid(nl[k].data) && !nl[k].fetch2Issued) begin
        st.laReq(fromInteger(k), validValue(nl[k].da2), False);
        nl[k].fetch2Issued = True;
        issuedLa = True;
      end
    laWrite(0, nl);
  endmethod

  method Vector#(4, LaLevel) levels() = laRead(1);
  method Bit#(2) head() = laHead;
  method Bit#(2) tail() = laTail;
  method Bit#(3) count() = laCount;
  method LaLevel headLevel() = laRead(1)[laHead];

  method Action retireHead();
    laWrite(1, releaseHead(laRead(1), laHead));
    laHead <= laHead + 1; laCount <= laCount - 1;
  endmethod

  method Action load(LaLevel lv);
    for (Integer k = 0; k < 4; k = k + 1)
      if (fromInteger(k) == laTail) la[k][1] <= lv;
    laTail <= laTail + 1; laCount <= laCount + 1;
  endmethod

  method Action cancelAll();
    Vector#(4, LaLevel) nl = laRead(1);
    for (Integer k = 0; k < 4; k = k + 1) nl[k].valid = False;
    laWrite(1, nl);
    laTail <= laHead; laCount <= 0;
  endmethod
endmodule

// ---- THE PRE-CLEARING TEST LEVEL: mkPreClear (fidelity_plan.md A9 step
// 7, 2026-12-03) ----
//
// Perf. Char. Vol. 1 Table A-2 sheet 1 (printed A-10, PDF 69, read in the
// page image) gives RNX "test, store, NOOP" and T, SWAP "test, stores,
// NOOP", each with the comment "LA is pre-cleared by first level";
// printed p.3-18 (PDF 36): "The following instructions empty the LA
// completely: T, TI, SWAP, SWAP I, RNX, BD."  The test level is LAOP 00
// (R23-9732 Fig 3.2.19 legend, PDF 111; docs/ibox_la_spec.md 2.3), the
// level at which the look-ahead tests for an interruption in step with
// the instructions ahead of it (Perf. Char. Vol. 1 printed p.3-22, PDF
// 40: the I-box levels exist "to allow interruption action (if needed)
// to take place in step with other interruptions"; Buchholz §15.5,
// printed p.246, PDF 271: "The arithmetic-bus counter first tests
// whether an interrupt is waiting").  The stores are I-box store levels
// (LAOP 33, "I BOX REAL STORE"), one a word, loaded by the transmit loop
// (TR00.722 printed p.37, PDF 39: each word "is immediately loaded into
// lookahead ... the level contains the word to be transmitted, the store
// memory address"), and a final level holds "the advanced IC value and
// any final indicators" (the NOOP).
// READING (the pages give the level order and the comment, not a
// sequence chart): "pre-cleared by first level" is read as the I-box
// loading the test level and starting the instruction's stores only once
// that level has been processed and has left the look-ahead -- the
// look-ahead is then empty, and an interruption an older level raised has
// been taken at the test level, which is housecleaned with the rest.
//
// This box holds that state for the core: which instruction's test level
// is in the look-ahead (`loaded`), and whether it has been processed and
// retired (`cleared`).  The core's rl_preclear loads the level (one arm
// clock); rl_store_retire retires it as every I-box level (the
// iboxLevelClocks at the head first); rl_prepare starts the instruction
// only when `cleared` names it, and `started` consumes it.  Any
// housecleaning of the levels, and an interruption taken, forget it
// (`forget`): the instruction is prepared again from scratch.
interface PreClear;
  method Bool   pending;                  // a test level is in the look-ahead
  method Bool   cleared(HWordAddr pc);    // pc's test level was processed and retired
  method Bit#(32) headAt;                 // the first clock it was the head (every older level gone)
  method Action loaded(HWordAddr pc, Maybe#(Bit#(32)) headNow);
                                          // rl_preclear loaded pc's test level (Valid clk: into an empty look-ahead)
  method Action atHead(Bit#(32) c);       // it is the head in clock c (the first call is kept)
  method Action retired;                  // the test level left the head
  method Action started;                  // the instruction starts: consumed
  method Action forget;                   // housecleaned, or an interruption taken
endinterface

module mkPreClear (PreClear);
  Reg#(Maybe#(HWordAddr)) forPc <- mkReg(tagged Invalid);
  Reg#(Bool)              done  <- mkReg(False);
  Reg#(Bit#(32))          hd    <- mkReg(0);
  Reg#(Bool)              seen  <- mkReg(False);
  // The methods only raise wires, and one rule of the box's own applies
  // them after the core's arms have read the registers: so the box adds
  // no ordering between the core's rules (each method is called by arms
  // that are exclusive already, and `forget`, called by several, is an
  // OR).
  RWire#(Tuple2#(HWordAddr, Maybe#(Bit#(32)))) loadW <- mkRWire;
  RWire#(Bit#(32))  headW    <- mkRWire;
  PulseWire         retireW  <- mkPulseWire;
  PulseWire         startW   <- mkPulseWire;
  PulseWire         forgetW  <- mkPulseWireOR;

  (* fire_when_enabled, no_implicit_conditions *)
  rule rl_apply;
    if (forgetW || startW) begin
      forPc <= tagged Invalid;
      done  <= False;
    end
    else if (loadW.wget matches tagged Valid {.pc, .*}) begin
      forPc <= tagged Valid pc;
      done  <= False;
    end
    else if (retireW && isValid(forPc))
      done <= True;
    if (loadW.wget matches tagged Valid {.*, .h}) begin
      seen <= isValid(h);
      if (h matches tagged Valid .c) hd <= c;
    end
    else if (headW.wget matches tagged Valid .c &&& !seen) begin
      hd   <= c;
      seen <= True;
    end
  endrule

  method Bool pending = isValid(forPc) && !done;
  method Bool cleared(HWordAddr pc) = done && forPc == tagged Valid pc;
  method Bit#(32) headAt = hd;
  method Action loaded(HWordAddr pc, Maybe#(Bit#(32)) headNow) = loadW.wset(tuple2(pc, headNow));
  method Action atHead(Bit#(32) c) = headW.wset(c);
  method Action retired = retireW.send;
  method Action started = startW.send;
  method Action forget  = forgetW.send;
endmodule

endpackage
