// StretchIBoxStages.bsv
//
// THE I-BOX'S REGISTER STAGES AS MODULES (fidelity_plan.md A8 part (a),
// 2026-11-30; idiomatic-Bluespec rewrite, microarchitecture_plan.md §1c
// step 5g).  The preparation arm, rl_prepare in StretchCore, did the
// whole of an instruction's preparation in its own body: the Y-to-Z
// transfer and decode (the hoisted preparedAt), the index fetch and the
// modification (carryIndex, prepareExec), the word-boundary-crossing test
// (da2) and the bookkeeping of the preparation time (ibusy and the four
// hold registers beside it).  These are the stages the CE manual draws as
// separate sequencers (R23-9732 Figs 3.1.6-3.1.24, PDF 68-88; summarised
// in docs/ibox_la_spec.md §2.1 and §8) and Blosk draws as successive I-box
// cycles (TR00.722 pp.13-14, 31; Fig 6 "Y-Z transfer and index fetch").
// Each is now a module with an interface, instantiated once in
// mkStretchCore and flattened into it (the Piccolo mkCPU_Stage1/2/3
// shape: a stage takes the shared register files as module arguments),
// and rl_prepare is the orchestration that calls them:
//
//   mkYZTransfer   stage 1+4: Y-Z start, the four transfer sequencers
//                  (YR-ZL, YL-ZR, YL-ZL, YR-ZR: Figs 3.1.6-3.1.9) and
//                  decode (ZL DEC, Fig 3.1.17) -- the instruction at a
//                  half-word address out of 1Y/2Y, both halves of a
//                  full-word instruction, which may straddle the two.
//   mkIndexModify  stage 2+3+6: the index fetch ("XS READ P" at the
//                  transfer's phase E, Figs 3.1.6/3.1.8/3.1.9), the
//                  modification (MOD ZR / MOD ZL sequencers, Figs 3.1.10,
//                  3.1.15) and the word-boundary crossing (WBC + DEC,
//                  WBC TRIGGER, Figs 3.1.23-3.1.24): one bundle, ZMod,
//                  the instruction as the look-ahead level will carry it.
//   mkPrepSequencer the preparation time and its holds: the clocks the
//                  next preparation must still wait (`remaining`, was the
//                  core's ibusy), the decode after an index-store hold
//                  (redecodeAfterHold), and the indexed I-box operand's
//                  serial reads after it (xholdPc, serialPc, serialPaid).
//   mkIndexStore   index storage's write-back port: the index word an
//                  instruction leaves to be written in the next arm
//                  clock (was the core's pendingIdxWrite; rl_idx_write).
//   mkFetchAlert   the alerts of the instruction FETCH (A13, 2026-12-24):
//                  AD, IF, IJ for an instruction that is not executed.
//   mkIntEntry     an E-box-class instruction at the interruption address
//                  (A13, 2026-12-24): loaded, drained, returned from.
//
// >>> STRUCTURE ONLY, BYTE-IDENTICAL (the stages above mkFetchAlert). <<<  This is A8's part (a).  The
// stages are combinational value methods and action methods over the SAME
// registers the core held (same kinds: mkReg throughout, as there), read
// and written in the same clocks, so every clock is what it was: every
// HALTREPORT_ALL line of the suite is identical, in order, to master
// 580bea6b's (fidelity_plan.md §A8 records the run).  NO register, FIFO or wire
// was added BETWEEN the stages: the 7030's stages take successive I-box
// cycles (Blosk Fig 6: transfer + index fetch, then modification, then
// decode), but the model still does all of them in the level's load clock
// and charges their time afterwards as `remaining` (StretchTiming's
// iboxCycles).  Making the stages take their own clocks is part (b), and
// moves timing; it needs a page per clock (fidelity_plan.md §A8).
//
// Index storage itself (the 16 index words and word 17's timer path) is
// still StretchStorage's xreg, read through st.readIndex / snapshotIndex
// and written through st.writeIndex: mkIndexStore is the I-box's port onto
// it, not a move of the array.  Its destructive read and two-cycle write
// (Blosk p.11) are timing, part (b).

package StretchIBoxStages;

import ConfigReg::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchDecode::*;
import StretchMemory::*;   // installed
import StretchExecute::*;  // protAreaEn, setBit
import StretchIBox::*;     // InstrBuffers, carryIndex, prepareExec, fetchesOperand

// ---- Stage 1: the Y-to-Z transfer and decode ----
interface YZTransfer;
  // The instruction at half-word `pc`, decoded, when its word(s) are in
  // 1Y/2Y and checked; Invalid while a word is still to come.
  method Maybe#(Tuple2#(InstrLen, DecodedInstr)) at(HWordAddr pc);
endinterface

module mkYZTransfer #(InstrBuffers ibuf) (YZTransfer);
  method Maybe#(Tuple2#(InstrLen, DecodedInstr)) at(HWordAddr pc);
    Maybe#(Tuple2#(InstrLen, DecodedInstr)) prepared = tagged Invalid;
    if (ibuf.lookup(pc[18:1]) matches tagged Valid .w0) begin
      HalfWord32 hw0 = (pc[0] == 0) ? w0[63:32] : w0[31:0];
      InstrLen len = instrLen(hw0);
      if (len == Half)
        prepared = tagged Valid tuple2(len, decode(hw0, tagged Invalid));
      else begin
        HWordAddr pc1 = pc + 1;
        if (ibuf.lookup(pc1[18:1]) matches tagged Valid .w1) begin
          HalfWord32 hw1 = (pc1[0] == 0) ? w1[63:32] : w1[31:0];
          prepared = tagged Valid tuple2(Full, decode(hw0, tagged Valid hw1));
        end
      end
    end
    return prepared;
  endmethod
endmodule

// ---- Stages 2, 3 and 6: index fetch, modification, word-boundary crossing ----
// What the I-box hands the look-ahead for an E-box-class instruction: ONE
// derivation of its addresses (the operand read, the level's storeAddr),
// from the instruction as the level will carry it -- the index registers
// read once (carryIndex, 2026-11-15) and the E-box later handed the same
// instruction with its index fields cleared (rl_au_remove).
typedef struct {
  LaCarry          carry;   // the index fetch: what the index words gave
  PreparedExec     prep;    // the modification: the instruction's addresses
  Maybe#(WordAddr) da;      // the operand word the look-ahead fetches
  // THE WORD-BOUNDARY CROSSING (A6 step 2, 2026-11-30): a crossing field's
  // second word is an operand level of its own, fetched ahead like the
  // first (Table A-2's note, printed A-12, PDF 71: "if opnd crosses over
  // full word boundary, the no. of LA opnd and/or store levels is
  // doubled"); WBC TRIGGER's "W 0-17 TO MAB" (Fig 3.1.24).
  Maybe#(WordAddr) da2;
} ZMod deriving (Bits, Eq, FShow);

interface IndexModify;
  method ZMod modify(DecodedInstr di);
endinterface

module mkIndexModify #(StretchStorage st) (IndexModify);
  method ZMod modify(DecodedInstr di);
    LaCarry carry = carryIndex(st, di);
    let prep = prepareExec(st, carriedInstr(di, carry));
    Maybe#(WordAddr) da = tagged Invalid;
    if (fetchesOperand(di) && !prep.completesWithoutFetch)
      da = prep.operandAddr;
    Maybe#(WordAddr) da2 = tagged Invalid;
    if (da matches tagged Valid .a0 &&& prep.crosses) da2 = tagged Valid (a0 + 1);
    return ZMod{carry: carry, prep: prep, da: da, da2: da2};
  endmethod
endmodule

// ---- The preparation sequencer's time and holds ----
// The registers' own notes (what each hold is for, and its page) stay at
// their uses in StretchCore: redecodeAfterHold at laarRetire and above
// rl_prepare's decode branch; xholdPc / serialPc / serialPaid at
// fpHoldSerialClocks (StretchTiming) and rl_prepare's load.
interface PrepSequencer;
  // The clocks the next preparation must still wait (was `ibusy`), and
  // what it is one clock on (was `ib`).
  method Bit#(16) remaining;
  method Bit#(16) next;
  method Action   runOn;                      // remaining <= next
  method Action   charge(Bit#(16) n);         // remaining <= n
  // The decode after an index-store hold (printed p.3-21).
  method Bool     redecode;
  method Action   setRedecode;
  method Action   clearRedecode;
  // The instruction held behind a store into index storage, and the
  // serial reads of an indexed I-box operand paid out of that hold.
  method Maybe#(HWordAddr) heldAt;
  method Action   holdAt(HWordAddr pc);
  method Bit#(16) paidFor(HWordAddr pc);      // serialPaid for that pc, else 0
  method Action   paySerial(HWordAddr pc, Bit#(16) n);
  method Action   discard;                    // no held or paid instruction
endinterface

module mkPrepSequencer (PrepSequencer);
  Reg#(Bit#(16))          ibusy             <- mkReg(0);
  Reg#(Bool)              redecodeAfterHold <- mkReg(False);
  Reg#(Maybe#(HWordAddr)) xholdPc           <- mkReg(tagged Invalid);
  Reg#(Bit#(16))          serialPaid        <- mkReg(0);
  Reg#(Maybe#(HWordAddr)) serialPc          <- mkReg(tagged Invalid);

  Bit#(16) ib = (ibusy != 0) ? ibusy - 1 : 0;

  method Bit#(16) remaining = ibusy;
  method Bit#(16) next = ib;
  method Action runOn;
    ibusy <= ib;
  endmethod
  method Action charge(Bit#(16) n);
    ibusy <= n;
  endmethod

  method Bool redecode = redecodeAfterHold;
  method Action setRedecode;
    redecodeAfterHold <= True;
  endmethod
  method Action clearRedecode;
    redecodeAfterHold <= False;
  endmethod

  method Maybe#(HWordAddr) heldAt = xholdPc;
  method Action holdAt(HWordAddr pc);
    xholdPc <= tagged Valid pc;
  endmethod
  method Bit#(16) paidFor(HWordAddr pc) = (serialPc == tagged Valid pc) ? serialPaid : 0;
  method Action paySerial(HWordAddr pc, Bit#(16) n);
    ibusy <= n - 1;
    serialPaid <= n;
    serialPc <= tagged Valid pc;
    xholdPc <= tagged Invalid;
  endmethod
  method Action discard;
    xholdPc <= tagged Invalid;
    serialPc <= tagged Invalid;
  endmethod
endmodule

// ---- Index storage's write-back port ----
// Part 2 of a progressive-indexing instruction (and any instruction whose
// ExecDone carries an idxWrite): the index word is written in the next arm
// clock, rl_idx_write, which nothing else may share (the core's armIdx).
interface IndexStore;
  method Bool   pending;
  method Action post(Maybe#(Tuple2#(Bit#(4), IndexWord)) w);
  method Action writeBack;
endinterface

module mkIndexStore #(StretchStorage st) (IndexStore);
  Reg#(Maybe#(Tuple2#(Bit#(4), IndexWord))) pendingIdxWrite <- mkReg(tagged Invalid);

  method Bool pending = isValid(pendingIdxWrite);
  method Action post(Maybe#(Tuple2#(Bit#(4), IndexWord)) w);
    pendingIdxWrite <= w;
  endmethod
  method Action writeBack;
    let p = validValue(pendingIdxWrite);
    st.writeIndex(tpl_1(p), tpl_2(p));
    pendingIdxWrite <= tagged Invalid;
  endmethod
endmodule

// ---- The alerts of the instruction fetch (fidelity_plan.md A13) ----
// Valid when the instruction at `pc` is NOT to be executed because of its
// own fetch: the indicator bits, and the length the instruction counter
// steps by.  Asked by the core for the instruction it is about to prepare,
// so a word fetched ahead and never reached raises nothing.
//
//   AD  the location does not exist.  Ref. Manual printed p.52 (PDF 55):
//       "when the instruction counter contents are stepped in normal
//       fashion beyond the limit of storage addresses, the instruction
//       counter addresses a void location and indicator AD is actuated.
//       If the address is protected, indicator IF is actuated, instead.
//       The instruction is suppressed."  R23-9732 printed 7-2 (PDF 206)
//       has AD for an address out of bounds "during instruction fetch",
//       the interruption instruction's included.
//   IF  that sentence's protected case.  Not at the interruption address,
//       whose fetch cannot turn on IF (printed p.48, PDF 51): AD there.
//   IJ  the word was uncorrectable: R23-9732 printed 7-1 item d (PDF 205)
//       and Table 3.7.9 (printed 7-13, PDF 217).  Ref. Manual printed
//       p.44 item 2 (PDF 47): the instruction is "executed as though it
//       were a NO OPERATION" and the counter "contains the address of the
//       next instruction".
//
// CHOSEN, no page: a void first word steps the counter a HALF-word (its
// length bits do not exist); an instruction whose second word alone is
// void steps by its own full word; an uncorrectable word's length is read
// from the bits as they arrived.  At one location AD / IF come before IJ
// (a void word is not read).
interface FetchAlert;
  method Maybe#(Tuple2#(InstrLen, Word64)) at(HWordAddr pc, Bool atIntAddr);
endinterface

module mkFetchAlert #(StretchStorage st, InstrBuffers ibuf, YZTransfer yz) (FetchAlert);
  function Word64 voidAlert(WordAddr a, Bool atIntAddr) =
    (!atIntAddr && a >= 32 && protAreaEn(st, a, st.irqEnabled())) ? setBit(0, ind_IF, 1)
                                                                 : setBit(0, ind_AD, 1);
  method Maybe#(Tuple2#(InstrLen, Word64)) at(HWordAddr pc, Bool atIntAddr);
    HWordAddr pc1 = pc + 1;
    WordAddr  a0  = pc[18:1];
    WordAddr  a1  = pc1[18:1];
    Maybe#(Tuple2#(InstrLen, Word64)) r = tagged Invalid;
    if (!installed(a0)) r = tagged Valid tuple2(Half, voidAlert(a0, atIntAddr));
    else if (yz.at(pc) matches tagged Valid {.len, .*}) begin
      if (len == Full && !installed(a1)) r = tagged Valid tuple2(Full, voidAlert(a1, atIntAddr));
      else if (ibuf.bad(a0) || (len == Full && ibuf.bad(a1)))
        r = tagged Valid tuple2(len, setBit(0, ind_IJ, 1));
    end
    return r;
  endmethod
endmodule

// ---- An E-box-class interruption instruction (fidelity_plan.md A13) ----
// Ref. Manual printed p.49 (PDF 52): the instruction at the interruption
// address "may be of any type"; printed p.48 (PDF 51): the instruction
// counter is not stepped for it.  An E-box-class one goes through a
// look-ahead level like any other, alone: `loaded` when its level is
// loaded, `active` until it has retired and the interruption it may itself
// raise is visible (`settle`, two clocks: the indicator's commit and the
// interrupt latch, StretchStorage intDueCalc), then `finish`, and the core
// returns to the interrupted program's counter.  CHOSEN: alone, and the
// two clocks; no page gives this instruction's look-ahead occupancy.
interface IntEntry;
  method Bool   active;
  method Action loaded;
  method Bool   settled;
  method Action settle;
  method Action finish;
endinterface

module mkIntEntry (IntEntry);
  Reg#(Bool)    on    <- mkConfigReg(False);
  Reg#(Bit#(2)) wait_ <- mkReg(0);
  method Bool active = on;
  method Action loaded;
    on <= True;
    wait_ <= 2;
  endmethod
  method Bool settled = wait_ == 0;
  method Action settle;
    wait_ <= wait_ - 1;
  endmethod
  method Action finish;
    on <= False;
  endmethod
endmodule

endpackage
