// StretchMemory.bsv -- the 7030's core memory units and memory bus
// control unit, stage 1 of docs/microarchitecture_plan.md.
//
// SOURCES. Buchholz, Planning a Computer System (1962) §14.1 (p.202):
// "The core memory consists of several units of 16,384 words,
// operating on a 2.1-µsec read-write cycle. Each unit is self-contained
// and has its own clock, addressing circuits, data registers, and
// checking circuits. A typical 7030 system may have six memory units.
// To achieve a high degree of overlap, addresses are interleaved. The
// first four units share a block of 65,536 addresses, so that four
// consecutive word addresses lie in four different memory units. The
// next two units share a block of 32,768 addresses with two-way
// interleaving." §14.3 (pp.205-206): "The memory bus unit monitors the
// requests for storing in or fetching from memory and sets up a
// priority scheme ... the exchange and disk synchronizer will get
// highest priority, followed by the CPU. In the CPU the operand-fetch
// mechanism, the look-ahead unit, has priority over the instruction-
// fetch mechanism [OVERRULED for floating-point levels, 2026-11-17:
// StretchStorage's memCtl, after R23-9732 Fig. 3.1.21 and Blosk p.30].
// Altogether the memory bus unit receives requests
// from and assigns priority to eight different channels. Since access
// to a memory unit can be independently initiated from several
// sources, a busy condition can exist. Here again, the memory bus
// tests for the busy conditions and delays the requesting unit until
// the desired memory unit is ready. The return address identifying the
// requesting unit is remembered, and the information is forwarded when
// it becomes available. Requests for stores and fetches can be
// processed at a rate of one every 0.3 µsec. If no busy or priority
// conditions exist, the time to return the word to the requesting unit
// is 1.6 µsec, a direct function of the memory read-out time." Blosk,
// TR00.722 p.19: every external fetch "involve[s] sending an 18 bit
// word address and a three bit return address to the bus control
// unit."
//
// TIME BASE. One Bluespec clock = one E-box cycle = 0.3 µs (7030
// Performance Characteristics vol.1 p.3-2, "the basic machine cycles,
// which is presently 0.3 microsecond"). So a memory unit is busy for
// 7 clocks per access (2.1 µs, one selection to the next) and presents read data 5 clocks after
// accepting the request (~1.6 µs, the read-out time); the remainder of
// the cycle is the destructive-read regeneration during which the unit
// cannot accept another request.
//
// SCOPE OF THIS STAGE. One requester (the CPU's StretchStorage, which
// serializes the core's reads and queues its writes); the arbiter's
// eight-channel priority scheme becomes real when the look-ahead and
// the exchange are separate requesters (plan stages 3 and later). No
// ECC modeling (the I checker's cycle is charged in the instruction
// unit, stage 2). [SUPERSEDED 2026-11-30, fidelity_plan.md A10: the
// storage word now carries its eight ECC bits (StretchEcc.bsv); a unit
// holds 72 bits, the check bits are generated on a write and checked
// in `route` on the way out -- see "THE CHECK" below.  The I checker's
// cycle is still charged in the instruction unit, so no timing moved.]
// Addresses at or beyond the installed 98,304 words
// (six units) are "nonexistent": reads return 0, writes are dropped
// (the real machine's address-invalid indication is not yet modeled).

package StretchMemory;

import BRAM::*;
import Vector::*;
import DefaultValue::*;
import StretchTypes::*;
import StretchEcc::*;

typedef 6     NumUnits;
typedef 16384 UnitWords;
typedef Bit#(14) UnitIndex;
typedef 98304 InstalledWords;            // 4 x 16K interleaved + 2 x 16K interleaved
// >>> THE CYCLE IS RESELECT TO RESELECT, 2026-12-25 (fidelity_plan.md A11a).
// <<<  2.1 us (Buchholz printed pp.3, 17, 202) is 7 clocks between two
// selections of one unit.  It is the Busy trigger's 1800 ns (R23-9732 printed
// 1-3, PDF 274), 6 clocks, plus the one bus slot in which the next request
// wins priority once Busy is off: L. O. Ulfsparre, "Sigma Bus Control Unit",
// Sigma Computer Memo #20, Dec. 1958 (CHM 102632590), Fig. 2 (PDF 18), draws
// exactly that with its 0.2 us slot (busy 1.8, reselect at 2.0).  Until this
// date `busy` was loaded with 7 and the unit was reselected every 8 clocks.
// tests/run_memcycle_test.sh measures it.
Integer memCycleClocks = 7;              // 2.1 us at 0.3 us per clock
Integer memReadClocks  = 5;              // ~1.6 us read-out

function Bool installed(WordAddr a) = (a < fromInteger(valueOf(InstalledWords)));

// Interleave map (Buchholz §14.1): four-way over the first 65,536
// words, two-way over the next 32,768.
function Bit#(3) unitOf(WordAddr a);
  if (a < 65536) return {1'b0, a[1:0]};
  else return {2'b10, a[0]};
endfunction

function UnitIndex indexOf(WordAddr a);
  if (a < 65536) return a[15:2];
  else begin
    Bit#(18) rel = a - 65536;
    return rel[14:1];
  end
endfunction

// Return tag (Blosk p.19: "a three bit return address to the bus
// control unit ... indicates which Y register in this I unit, or which
// of the four lookahead levels is to receive the word"). Here: 0 =
// the operand channel (execute()'s own follow-up reads and the
// testbenches), 1 = 1Y, 2 = 2Y, 3-6 = look-ahead levels 1-4.
typedef Bit#(3) RetTag;
typedef 7 NumTags;   // 0 operand, 1-2 = 1Y/2Y, 3-6 = look-ahead levels 1-4
// `flip`: a TEST HOOK (OURS), zero on every real request.  A write
// stores {data, eccGen(data)} XOR flip, so a deck can plant a word whose
// check bits do not match it -- the maintenance-console stand-in for a
// core plane that dropped a bit.  IBM position n (0-71) is bit 71-n.
// StretchStorage.writeWordFault is its only non-zero source.
typedef struct { Bool write; WordAddr addr; Word64 data; RetTag tag; Bit#(72) flip; } MemReq deriving (Bits, Eq, FShow);

// ---------------------------------------------------------------------
// One 16K-word memory unit.
// ---------------------------------------------------------------------
interface MemoryUnit;
  method Bool free();                              // can accept a request this clock
  method Action request(Bool write, UnitIndex idx, Bit#(72) data, RetTag tag);
  method Bool dataReady();                         // read data presented
  method RetTag dataTag();
  method ActionValue#(Bit#(72)) takeData();
endinterface

module mkMemoryUnit(MemoryUnit);
  BRAM_Configure cfg = defaultValue;
  cfg.latency = 1;
  BRAM1Port#(UnitIndex, Bit#(72)) ram <- mkBRAM1Server(cfg);

  Reg#(Bit#(4))        busy    <- mkReg(0);   // clocks left in the current cycle
  Reg#(Bit#(4))        readDue <- mkReg(0);   // clocks until read data is presented
  Reg#(Bit#(72))         raw     <- mkReg(0);   // BRAM read-out, held until due
  Reg#(Maybe#(Bit#(72))) dataOut <- mkReg(tagged Invalid);
  Reg#(RetTag)         tagReg  <- mkReg(0);   // return tag of the read in progress

  RWire#(Tuple4#(Bool, UnitIndex, Bit#(72), RetTag)) reqW <- mkRWire;
  PulseWire takeW <- mkPulseWire;

  rule drain;
    let v <- ram.portA.response.get();
    raw <= v;
  endrule

  // ram.portA.request.put carries an implicit "request FIFO not
  // full" condition; with at most one request per 7 clocks it is
  // always true, so it is left in the rule's guard rather than
  // asserted away.
  (* fire_when_enabled *)
  rule tick;
    if (reqW.wget matches tagged Valid {.wr, .idx, .d, .t}) begin
      ram.portA.request.put(BRAMRequest{ write: wr, responseOnWrite: False,
                                          address: idx, datain: d });
      busy    <= fromInteger(memCycleClocks - 1);   // + this clock = the period
      readDue <= wr ? 0 : fromInteger(memReadClocks);
      tagReg  <= t;
    end else begin
      if (busy != 0) busy <= busy - 1;
      if (readDue > 1) readDue <= readDue - 1;
      else if (readDue == 1) readDue <= 0;
    end
    // Present read data when due; a take clears it (a take and a new
    // presentation never coincide: one read outstanding per unit).
    if (readDue == 1) dataOut <= tagged Valid raw;
    else if (takeW) dataOut <= tagged Invalid;
  endrule

  method Bool free() = (busy == 0);
  method Action request(Bool write, UnitIndex idx, Bit#(72) data, RetTag tag);
    reqW.wset(tuple4(write, idx, data, tag));
  endmethod
  method Bool dataReady() = isValid(dataOut);
  method RetTag dataTag() = tagReg;
  method ActionValue#(Bit#(72)) takeData();
    takeW.send();
    return validValue(dataOut);
  endmethod
endmodule

// ---------------------------------------------------------------------
// Memory bus control unit (single requester for now -- see header).
// ---------------------------------------------------------------------
interface MBCU;
  method Bool canAccept(WordAddr a);      // target unit free (nonexistent: always)
  method Action put(MemReq r);            // only when canAccept(r.addr)
  method Bool respReady(RetTag t);        // a response for tag t is waiting
  method ActionValue#(Word64) takeResp(RetTag t);
  // >>> HOW MANY READS STORAGE HAS ACCEPTED, 2026-11-18. <<<  A count
  // of the read requests `put` here since reset -- installed or not,
  // from every channel memCtl issues (operand, 1Y/2Y instruction fetch,
  // look-ahead levels).  For the testbench only (gen_tb's MEMREADS=):
  // a refused or no-op'd operation is "executed as a NO OPERATION"
  // (Ref. Manual printed p.21, p.45 items 15, 16, 20), and whether the
  // level fetched its operand anyway is invisible to every check but
  // this one when nothing waits on the fetch.  Words 0-31 are
  // register-backed (StretchStorage's lookupSpecial) and never reach
  // here, so they are not counted.
  method Bit#(32) readCount();
  // >>> THE ECC CHECK'S OUTCOMES, 2026-11-30 (fidelity_plan.md A10). <<<
  // uncorrectedNow: set for the one clock after a read returned a word
  // the check found uncorrectable (a register, so a reader in another
  // rule needs no ordering against `route`).  StretchStorage ORs it into
  // indicator MK.  The two counts are for the testbench only (gen_tb's
  // ECCCOR= / ECCUNC=): a corrected single error gives the program NO
  // indication (R23-9695 printed p.43; Ref. Manual printed p.128), and
  // the machine "recorded [it] on a maintenance output device"
  // (Buchholz, Planning a Computer System, §14.5) -- the count and the
  // "ECC CORRECTED" line `route` prints stand in for that device (OURS).
  // One bit per return tag; and, beside a response still waiting in its
  // slot, whether the check found THAT word uncorrectable (2026-12-24, A13:
  // the identifiable route's IJ needs the word, not the clock).
  method Bit#(NumTags) uncorrectedNow();
  method Bool respBad(RetTag t);
  method Bit#(32) eccCorrectedCount();
  method Bit#(32) eccUncorrectableCount();
endinterface

// >>> NEVER-WRITTEN CORE READS AS IT ALWAYS DID, AND CLEAN (OURS). <<<
// Every deck reads some words it never wrote (instruction prefetch past
// a program's end, look-ahead fetches), and a unit's BRAM powers on
// holding a pattern, not a codeword: Bluesim's is 'hAAAA... over all 72
// bits (MEASURED 2026-11-30: an unwritten word 1293 read back raw as
// aaaaaaaaaaaaaaaaaa; bsc's BRAM2.v uses the same pattern, and
// StretchDiskSource.bsv met it first).  Before the check bits existed
// such a read delivered 64'hAAAA_AAAA_AAAA_AAAA and nothing else; with
// them, it was "uncorrectable" and raised MK (measured the same day:
// four in StretchSmoke, words 35, 39, 44, 46).  So the check byte is
// STORED XORed with a constant chosen to make the power-on pattern a
// codeword -- `eccPowerOnBias` below -- and un-XORed before the check.
// The code itself is unchanged, every written word is checked exactly
// as R23-9695 gives it, and an unwritten word reads as before, clean.
// What the real machine's core held before its first write is on no
// page this project holds.  Model choice, labelled.  ON THE BOARD: a
// yosys BRAM powers on at zero, not 'hAA..., so a synthesized core needs
// this constant recomputed for 0 (eccGen(0)), or a memory init file of
// the pattern, before unwritten reads are clean there too.
Word64  eccPowerOnData = 64'hAAAA_AAAA_AAAA_AAAA;
Bit#(8) eccPowerOnBias = 8'hAA ^ eccGen(eccPowerOnData);

module mkMBCU(MBCU);
  Vector#(NumUnits, MemoryUnit) units <- replicateM(mkMemoryUnit);
  // One response slot per return tag (a requester has at most one
  // read outstanding per tag). Reads of nonexistent addresses answer
  // 0 through the same slots.
  Vector#(NumTags, Reg#(Maybe#(Word64))) resp <- replicateM(mkReg(tagged Invalid));
  RWire#(MemReq) putW <- mkRWire;
  Vector#(NumTags, PulseWire) takeW <- replicateM(mkPulseWire);
  Reg#(Bit#(32)) reads <- mkReg(0);   // readCount() below
  Reg#(Bit#(32)) eccCor <- mkReg(0);
  Reg#(Bit#(32)) eccUnc <- mkReg(0);
  Reg#(Bit#(NumTags)) uncNow <- mkReg(0);
  Vector#(NumTags, Reg#(Bool)) respUnc <- replicateM(mkReg(False));
  // The word address of each unit's read in progress, for the
  // maintenance record's message only.
  Vector#(NumUnits, Reg#(WordAddr)) unitAddr <- replicateM(mkReg(0));

  (* fire_when_enabled, no_implicit_conditions *)
  rule route;
    Vector#(NumTags, Maybe#(Word64)) r = readVReg(resp);
    for (Integer t = 0; t < valueOf(NumTags); t = t + 1)
      if (takeW[t]) r[t] = tagged Invalid;
    // Collect every unit presenting data this clock into its tag's slot.
    //
    // >>> THE CHECK (fidelity_plan.md A10, 2026-11-30). <<<  Every word
    // leaving storage for the CPU passes the I checker, which "check[s]
    // and correct[s] memory words (instructions and operands)" and is
    // "time-shared between the I unit and lookahead" (Blosk, TR00.722
    // printed pp.15-16, PDF 17-18); Perf. Char. Vol. 1 printed p.3-19
    // (PDF 37) lists its uses, "Instruction word error check", "I-box
    // data error check", "E-box fetch operand error check".  So the
    // check is applied here, to every channel, combinationally: the
    // checker's 0.6 us is already inside the I-box and look-ahead
    // charges this model pins, and its CONFLICTS are not modelled (A10
    // in fidelity_plan.md says why).  A single error is corrected and
    // the program told nothing; an uncorrectable one is passed on
    // unaltered and raises MK or IJ (StretchStorage.commitIndicators).
    //
    // The core plane is NOT rewritten with the corrected word: the
    // unit regenerates from its own data register (Buchholz §14.1: each
    // unit "has its own clock, addressing circuits, data registers, and
    // checking circuits"), and the correction is made downstream in the
    // I checker, so a planted error is corrected again on every read.
    // INFERENCE from where the pages put the checker.
    Bit#(32) cor = 0;
    Bit#(32) unc = 0;
    Bit#(NumTags) uncTags = 0;
    Vector#(NumTags, Bool) ru = readVReg(respUnc);
    for (Integer i = 0; i < valueOf(NumUnits); i = i + 1)
      if (units[i].dataReady()) begin
        let w <- units[i].takeData();
        match {.d, .st} = eccCheck(w[71:8], w[7:0] ^ eccPowerOnBias);
        if (st == EccCorrected) begin
          cor = cor + 1;
          $display("ECC CORRECTED single error, word %0d", unitAddr[i]);
        end else if (st == EccUncorrectable) begin
          unc = unc + 1;
          $display("ECC UNCORRECTABLE error, word %0d, channel %0d: IJ if an instruction or an identified I-box operand is used, else MK (fidelity_plan.md A10, A13)", unitAddr[i], units[i].dataTag());
          uncTags[units[i].dataTag()] = 1;
        end
        r[units[i].dataTag()] = tagged Valid d;
        ru[units[i].dataTag()] = (st == EccUncorrectable);
      end
    eccCor <= eccCor + cor;
    eccUnc <= eccUnc + unc;
    uncNow <= uncTags;
    if (putW.wget matches tagged Valid .q) begin
      if (!q.write) reads <= reads + 1;
      if (installed(q.addr)) begin
        // The check bits are generated on the way in (the I checker or
        // the exchange, R23-9695 printed p.43); `flip` is the test hook.
        Bit#(72) w = {q.data, eccGen(q.data) ^ eccPowerOnBias} ^ q.flip;
        units[unitOf(q.addr)].request(q.write, indexOf(q.addr), w, q.tag);
        if (!q.write) unitAddr[unitOf(q.addr)] <= q.addr;
      end
      else if (!q.write)
      begin
        r[q.tag] = tagged Valid 0;
        ru[q.tag] = False;
      end
    end
    writeVReg(resp, r);
    writeVReg(respUnc, ru);
  endrule

  method Bool canAccept(WordAddr a);
    return !installed(a) || units[unitOf(a)].free();
  endmethod
  method Action put(MemReq r);
    putW.wset(r);
  endmethod
  method Bool respReady(RetTag t) = isValid(resp[t]);
  method ActionValue#(Word64) takeResp(RetTag t);
    takeW[t].send();
    return validValue(resp[t]);
  endmethod
  method Bit#(32) readCount() = reads;
  method Bit#(NumTags) uncorrectedNow() = uncNow;
  method Bool respBad(RetTag t) = respUnc[t];
  method Bit#(32) eccCorrectedCount() = eccCor;
  method Bit#(32) eccUncorrectableCount() = eccUnc;
endmodule

endpackage
