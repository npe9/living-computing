// StretchExecute.bsv
//
// Execute stage. Implements the subset of the IBM 7030 instruction set
// documented as in-scope in bsv/README.md: VFL binary integer L/ST/+/M+/K
// (Reference Manual 22-6530-2 pp.~86-95) with both standard address
// modification and progressive indexing (P in {1,2,3,5,6,7}, p.21),
// the sixteen Connectives (C/CM/CT, p.75-77, with p.75's byte-size
// expansion as of 2026-10-19 -- see StretchVFL's connExpand), direct
// and immediate index arithmetic
// (pp.22-27), count-and-branch and branch-on-indicator (pp.~26-27,
// pocket card X22-6533-1 "INDEX BRANCHING"/"INDICATOR BRANCHING"),
// unconditional branching, Store Zero / Refill, and forward non-swap
// Transmit with an IMMEDIATE COUNT OF ONE (the only count this model
// can honour -- Ref. Manual pp.30-31).
//
// Every decoded format/opcode NOT yet implemented -- decimal
// arithmetic, radix conversion, interrupts, EXIC, RNX/LVE/SVA, LVS,
// Transmit backward/swap/multi-word/direct-count -- sets indicator 15
// (OP, Operation Code Invalid) and otherwise acts as a no-op, and for
// Transmit that was only TRUE OF `backward` until 2026-09-22: see the
// Transmit arm and StretchTypes' Transmit comment.
//
// >>> THAT LIST IS NOW FOUR ITEMS LONG, 2026-10-28.  The sentence above
// is kept because it is the history; this is what is actually left. <<<
// Re-derived against the file rather than from the list:
//
//   decimal ARITHMETIC   -- still refused, and deliberately: see the
//                           `radixConv` guard, which exists to let the
//                           three conversions past the blanket refusal.
//   DCV (code 59)        -- BUILT 2026-11-16 (mkCvtBox; decks/
//                           vfl_dcv.strap).  It said "not built".
//   RNX                  -- decoded (`isValidDirIndexOp` admits
//                           `dixop_RNX`) but there is NO arm for it in
//                           this file, so it reaches the DirIndex
//                           default and sets OP.  This is the one
//                           entry on the original list still true as
//                           written.
//   backward SWAP        -- BUILT 2026-11-08; C22-6578 printed p.5
//                           Problem 1.2 prints SWAPBI.  This entry said
//                           "card-only" and that was false.  Three items
//                           are left.
//
// Everything else named above is built, with its arm: radix conversion
// (LCV, CV, LTRCV), interrupts (StretchCore's rl_interrupt), EXIC,
// LVE (`dixop_LVE`), SVA (`dixop_SVA`), LVS (code 1011), and Transmit
// multi-word and direct-count (`xmitCount`).
//
// EX (EXECUTE) LEFT THAT LIST on 2026-09-25 and EXIC did not.  The two
// share the subject-fetch machinery below (the `ExSubject` context, the
// EX arm's bail-out, mkEBox's subject swap, the EXE suppression in the
// five branch arms); what EXIC adds on top is its pseudo-instruction
// counter -- Ref. Manual printed p.50: "Bits 0-18 of the full-word
// addressed by bits 0-17 of the effective address are used as a
// pseudo-instruction counter... After the subject instruction has been
// fetched but prior to its execution, the pseudo-instruction counter is
// stepped" -- plus its two address restrictions (pseudo-IC not in 0-15,
// subject at 32.00 and above).  None of that is built; EXIC still
// reaches setOpInvalid, deliberately, so that the counter is not
// half-stepped by a partial implementation.
//
// Matching the documented
// real-machine behavior for an invalid/suppressed instruction
// (Reference Card, indicator class "S": "execution of instruction is
// suppressed"). See bsv/README.md "Scope" for the full accounting and
// citations.
//
// THIS LIST USED TO INCLUDE "floating point arithmetic beyond L/ST",
// "input-output" and "bit branching". All three are now implemented --
// the whole floating-point opcode table as of jb_af1c F218, I/O in the
// IoOp arm, bit branching in the BitBranch arm -- and the header had
// been contradicting the code (and its own `known` list) for some
// time. Found by a structural review, not by a test: a stale comment
// is exactly the thing a regression suite cannot catch.
//
// INDICATORS ARE WRITTEN EXACTLY ONCE PER INSTRUCTION. A plain
// register (which is what `indicators` is, see StretchStorage.bsv)
// accepts only one `<=` per rule; an instruction that changes several
// bits (e.g. RLZ/RZ/RGZ/RN together) cannot get there by calling a
// per-bit Action several times. So indicator updates here are pure
// functions Word64 -> Word64 threaded through a single local `ind`
// variable across the whole `case`, written back once via
// `st.setIndicatorBits(ind)` after it. See bsv/README.md "Toolchain"
// for how this was diagnosed (also the reason Transmit moves only one
// word, and VFL stores that would cross a word boundary are OP
// invalid: the underlying RegFile likewise accepts only one write per
// rule).

package StretchExecute;

import Vector::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchMemory::*;  // installed(): the address-invalid bound
import StretchIO::*;
import StretchPAU::*;          // PauReq/PauRsp/mkPAU: the parallel unit (FpReq/FpRsp, DivReq/DivRsp)
import StretchSAU::*;          // mkSAU, the serial arithmetic unit (2026-11-25,
                               // fidelity_plan A3): the serial adder's
                               // DecReq/DecRsp, the multiplier's VflReq/VflRsp
                               // and the converter's CvtReq/CvtRsp
import StretchDiskSource::*;   // DiskIndex / ArcAddr / arcWords, for
                                // the disk arms of the IoOp case
import StretchVFL::*;
import StretchALU::*;
import StretchDecode::*; // decodeHalfWord, for SIC's embedded branch
import StretchFP::*;     // single-precision floating-point arithmetic
import StretchXmitTiming::*;  // XmitTiming: a transmit's time, by destination (A7)

// THE OPERAND WORDS ONE INSTRUCTION MAY COLLECT BEFORE IT EXECUTES: THREE,
// 2026-11-17.  A VFL field may cross a word boundary (two words, printed
// p.56: "The storage word OR WORD PAIR which contains the addressed memory
// field is brought from storage") and a progressive operation may also
// refill its index (a third word, printed pp.21-22).  With two slots the
// model refused the combination with OP; nothing in the manual does.
typedef 3 NPrefetch;

// ---------------------------------------------------------------------
// Half-word branch evaluation, shared by the CountBranch / BranchInd /
// BranchOrMisc case arms of execute() and by SIC (Store Instruction
// Counter If), whose right half-word IS one of those three branches
// (Reference Manual p.41: "Bits 32-63 specify the half-word branch
// instruction used"). Pure: it reads storage/index state and returns
// what the branch WOULD do -- indicator word, index-register write,
// taken/target -- so the caller commits it, and SIC can additionally
// store the instruction counter on `taken`. Kept as a function rather
// than duplicating the CB/BI/B logic inside the Sic arm.
//
// `slot`: which prefetch slot a refilling CBR's own read lands in
// (0 today for every caller; parameterized so a caller that has
// already consumed slot 0 could pass 1). `readsUsed` reports how many
// slots the branch consumed once complete, so SIC can place its own
// target-word read in the NEXT slot instead of colliding with the
// refill word (the exact collision class docs/phase2_arm_inventory.md
// step 9 records for ST + refill).
// ---------------------------------------------------------------------
typedef struct {
  Maybe#(WordAddr) needsRead;
  Bit#(2)   readsUsed;
  Bool      doIdxWrite;
  Bit#(4)   idxWriteReg;
  IndexWord idxWriteVal;
  Word64    ind;
  Bool      taken;
  HWordAddr target;
  // BRANCH RELATIVE's `target` is a DISPLACEMENT, not an address: the
  // caller adds the stepped instruction counter.  evalBranch cannot,
  // having no fall-through in scope, so every caller must -- which is
  // why this flag exists rather than a second target field.
  Bool      relative;
  // FOR A SUBJECT INSTRUCTION ONLY (exeAlerts, 2026-12-24): `condMet`,
  // the condition for a successful branch, which stays visible when a
  // protected refill address suppressed the operation (`taken` is then
  // False; `target` holds the branch address all the same), and `alarm`,
  // the entry indicators with the refill address's DF and nothing else.
  // Ref. Manual printed p.52 (PDF 55): "the test for the refilling is
  // independent of the test for a successful branch."
  Bool      condMet;
  Word64    alarm;
} BranchOutcome deriving (Bits, Eq);

function BranchOutcome evalBranch(StretchStorage st, DecodedInstr d, Word64 ind0,
                                  Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount,
                                  Bit#(2) slot);
  BranchOutcome o = BranchOutcome {
    needsRead: tagged Invalid, readsUsed: 0, doIdxWrite: False, idxWriteReg: 0,
    idxWriteVal: IndexWord{addr:0, sign:0, flag:0, spare:0, count:0, refill:0},
    ind: ind0, taken: False, target: 0, relative: False,
    condMet: False, alarm: ind0 };
  case (d) matches

    // Count and Branch / Count, Branch and Refill.
    tagged CountBranch .cb: begin
      IndexWord x = st.readIndex(cb.j);
      // v (instruction bits 23-24), Reference Manual p.41 "Count and
      // Branch" table: 00 no incrementing; 01 "H Add half to value:
      // Add one in bit position 18"; 10 "+ Add one to value: Add one
      // in bit position 17"; 11 "- Subtract one from value: Subtract
      // one in bit position 17". The value field is a 24-bit bit
      // address (bit 23 = 1 bit), so bit 18 is 32 bits (a half-word)
      // and bit 17 is 64 (a word). An earlier version added 1/2/-2
      // raw bits (recorded in bsv/README.md as an unconfirmed
      // reading); I-Box 1's CBR+/CBR-/CBRH/CBRZ+/CBRZ-/CBRZH groups
      // (decks/ibox1_p46_p51_span.strap) hang at their
      // value tests under that mapping and pass under this one.
      Int#(25) delta = case (cb.v)
                          2'b01: 32;
                          2'b10: 64;
                          2'b11: -64;
                          default: 0;
                        endcase;
      SM128 val = SM128{sign: x.sign, mag: zeroExtend(x.addr)};
      SM128 dSM = SM128{sign: pack(delta<0), mag: zeroExtend(pack(abs(delta)))};
      SM128 newVal = smAdd(val, dSM);
      Bit#(18) newCount = x.count - 1;
      IndexWord x1 = IndexWord{addr: truncate(newVal.mag), sign: newVal.sign,
                       flag: x.flag, spare: x.spare, count: newCount, refill: x.refill};
      // Prefetch/bail-out shape, inlining maybeRefill's own
      // condition (doRefill && x1.count==0) rather than calling it.
      Bool doRefill = (cb.refill == 1) && (x1.count == 0);
      // DF'S MASK-DEPENDENT HALF for p.32's CLASS 3 -- see dfSuppresses.
      // ASKED HERE, BEFORE THE BAIL-OUT, and not beside the dfSignal
      // call inside it: that is the whole content of the placement.
      // Tested later, the refill read would already have been ISSUED
      // and its word landed in prefetch[slot] before the arm was
      // skipped, and printed p.45 for indicator 20 says "the fetch did
      // not take place".  Nothing downstream could see the difference,
      // so the wasted read would be silent -- the one shape this
      // project's own rule about green tests is aimed at.
      Bool refillSupp = doRefill && dfSuppresses(st, zeroExtend(x1.refill));
      Bool take = (cb.branchIfZero == 1) ? (newCount == 0) : (newCount != 0);
      o.condMet = take;
      if (take) o.target = effAddr19(st, cb.addr, {3'b0, cb.idx}); // K: X1 only
      if (doRefill) o.alarm = dfSignal(st, zeroExtend(x1.refill), ind0);
      if (refillSupp) begin
        // THE WHOLE COUNT-BRANCH-REFILL IS SUPPRESSED: no index write,
        // no index result indicators, and NO BRANCH.  printed p.52
        // names this instruction outright, which is better authority
        // than p.45's general "the entire operation was suppressed"
        // because it settles the BRANCH half rather than leaving it to
        // inference: "if a STORE INSTRUCTION COUNTER IF COUNT, BRANCH
        // AND REFILL is executed as the subject instruction of EXECUTE,
        // it is possible for (1) the condition for branching to be met,
        // (2) the effective SIC address to be invalid, (3) the effective
        // branch address and the refill address to be protected, and
        // (4) the count to reach zero... When, however, in this example,
        // the condition for branching is not met, THE ENTIRE SUBJECT
        // INSTRUCTION IS STILL SUPPRESSED but only indicator DF is
        // actuated (the DF mask bit is assumed to be one).  Indicator DF
        // is actuated since THE TEST FOR THE REFILLING IS INDEPENDENT OF
        // THE TEST FOR A SUCCESSFUL BRANCH."
        //
        // That last clause is also the manual's own endorsement of the
        // shape already here: `doRefill` is computed from the count
        // alone and never from `take`.
        //
        // o.ind IS BUILT FROM ind0, not from o.ind.  The placement
        // hazard the note below records -- the signal must come AFTER
        // `o.ind = setIndexResultIndicatorsF(ind0, x1)`, which assigns
        // from ind0 and would discard it -- simply does not arise on
        // this path, because suppression never calls that function.
        //
        // o.readsUsed stays at its initialiser 0: nothing was read, and
        // SIC places its own read in the slot AFTER it.
        //
        // o.taken stays False, so a SIC prefix's store is suppressed as
        // a CONSEQUENCE rather than by a second test -- which is the
        // other half of p.52's example, where the branch not being
        // taken is exactly why the SIC address is never encountered.
        o.ind = dfSignal(st, zeroExtend(x1.refill), ind0);
      end else if (doRefill && prefetchCount < slot + 1) begin
        o.needsRead = tagged Valid zeroExtend(x1.refill);
      end else begin
        IndexWord x2 = doRefill ? unpackIndexWord(prefetch[slot[0]]) : x1;
        o.readsUsed = doRefill ? 1 : 0;
        o.doIdxWrite = True; o.idxWriteReg = cb.j; o.idxWriteVal = x2;
        o.ind = setIndexResultIndicatorsF(ind0, x1); // per p.23: indicators reflect
                                                      // state *before* any refill.
        // DF, p.32 class 3, the other half of the sentence: "the
        // refill address used in INDEX REFILL OPERATIONS".  AFTER the
        // line above, not before it -- that one assigns from `ind0`
        // and would discard the signal.  Inside `doRefill`, for the
        // reason the R/RCZ arm's own note gives: a refill that does
        // not happen reads nothing.
        if (doRefill) o.ind = dfSignal(st, zeroExtend(x1.refill), o.ind);
        o.taken = take;
      end
    end

    // Branch on Indicator. Tests the indicator word as of entry to
    // execute() (ind0); its own `clear` still lands in the single
    // end-of-execute indicator write via o.ind.
    tagged BranchInd .bi: begin
      Bit#(7) indShift = 63 - zeroExtend(bi.indNum);
      Bit#(1) bitVal = ind0[indShift];
      Bool take = (bi.branchOn == 1) ? (bitVal == 1) : (bitVal == 0);
      if (bi.clear == 1) o.ind = setBit(ind0, bi.indNum, 0);
      if (take) begin
        o.taken = True;
        o.condMet = True;
        o.target = effAddr19(st, bi.addr, {3'b0, bi.idx});
      end
    end

    // Unconditional branching. B=010 BR=011 BE=000 BD=001 BEW=100
    // NOP=110.  BE/BD/BEW's interrupt-enable distinction IS modeled:
    // the arm below calls st.setIrqEnabled(True) for BE and BEW and
    // (False) for BD, and StretchCore has rl_interrupt.  (This comment
    // said "not modeled (no interrupt system in this implementation)"
    // until 2026-10-28; what is still unmodeled is BEW's WAIT, which
    // does not stop the clock here -- see rl_clock's note on printed
    // p.34.)  All four unconditional-branch codes other than NOP
    // branch. The misc
    // (Z/R/RCZ/EX) half of this format is NOT a branch and is handled
    // by execute()'s own BranchOrMisc arm; a caller only hands the
    // non-misc shape here.
    tagged BranchOrMisc .bm: begin
      // >>> HISTORY, 2026-10-28: BR IS IMPLEMENTED.  The paragraph below
      // is kept for its two primary sources and for the reasoning that
      // identified the displacement, but its conclusion -- "does not
      // implement it", "setOpInvalid is the honest state", "Nothing in
      // the suite uses BR" -- is superseded by the arm immediately
      // after it, which quotes printed p.40 verbatim, and by
      // decks/br_relative.strap. <<<
      //
      // BRANCH RELATIVE (code 011) is NOT an absolute branch, and this
      // model did not originally implement it -- so it failed loud
      // rather than branching to the wrong place.  Two primary sources:
      //
      //   * X22-6533 pocket card, UNCONDITIONAL BRANCHING: the codes are
      //     B 010000000, BR 011000000, BE 000000000, BD 001000000,
      //     BEW 100000000, NOP 110000000, and BR is named "Branch
      //     Relative" -- a distinct operation, not a spelling of B.
      //   * Reference Manual p.42: "A simple storage of the instruction
      //     counter without branching action is accomplished by STORE
      //     INSTRUCTION COUNTER IF BRANCH RELATIVE with a branch address
      //     of 0."  A branch address of 0 meaning NO BRANCHING ACTION is
      //     only possible if the address is a displacement.
      //
      // The base is almost certainly the stepped instruction counter:
      // p.39 says "after an instruction is fetched, but before its
      // execution, the instruction counter contents are stepped in
      // ordinary fashion... prior to any attempt to replace the
      // instruction counter contents", so during execution the counter
      // already holds the fall-through, and fall-through + 0 is exactly
      // "no branching action".  What is NOT established here is whether
      // the displacement is signed and in what units, so implementing it
      // would be a guess; setOpInvalid is the honest state until a deck
      // block or the Unconditional Branching page settles it.  Nothing
      // in the suite uses BR -- the opcode-coverage audit is what found
      // it -- so nothing regresses.
      if (!bm.misc && bm.code != 3'b110) begin
        o.taken = True;
        o.condMet = True;
        o.target = effAddr19(st, bm.addr, bm.idx);
        // BRANCH RELATIVE (011), p.40 verbatim: "This instruction
        // causes the absolute value of the effective address to be
        // added to the instruction counter contents.  Bits 0-18 of the
        // sum replace the instruction counter contents."  The base is
        // the STEPPED counter (p.39 steps it before execution), so
        // `target` is a displacement here and the caller adds the
        // fall-through; the 19-bit wrap IS "bits 0-18 of the sum".
        //
        // p.42 corroborates and is what broke the old absolute
        // reading: "a simple storage of the instruction counter
        // WITHOUT BRANCHING ACTION is accomplished by STORE
        // INSTRUCTION COUNTER IF BRANCH RELATIVE with a branch address
        // of 0."  Zero lands on the fall-through only if the base is
        // the stepped counter; absolute, it would branch to 0.0, which
        // p.39 calls an invalid branching address.
        //
        // p.40 says ABSOLUTE VALUE, and an effective address can only
        // go negative through index modification (p.20: the
        // instruction's address part is "a positive unsigned field").
        // Until 2026-11-18 effAddr19 wrapped a negative sum, so an
        // index-modified BR whose effective address went negative used
        // the wrapped value; it now returns the magnitude (effAddrSigned,
        // p.21), which is exactly p.40's absolute value.
        // decks/negative_effective_address.strap runs one.
        o.relative = (bm.code == 3'b011);
      end
    end

    default: o.ind = setOpInvalid(ind0); // not a half-word branch: fail loud
  endcase
  return o;
endfunction

// ---------------------------------------------------------------------
// Address-modification helpers (p.20-21 "Address Modification"): add
// the (signed) value field of index register `idx` to the instruction's
// raw address field; idx==0 means no modification. The carry out of the
// top bit is ignored ("this overflow bit... is ignored", p.21), which
// Bit#(n) wraparound gives for free.
// ---------------------------------------------------------------------

// STORAGE PROTECTION / ADDRESS MONITORING, for STORE-type references.
// Two areas: the permanently protected words, and the one the boundary
// registers name.
//
// p.31: "The monitoring of references to locations 0-31 is independent
// of the contents of the boundary registers.  Locations 1, 2, and 3 are
// referred to as the permanently protected area of storage.
// References to these locations always give an address monitoring
// signal, regardless of the contents of the boundary registers or the
// setting of the boundary control bit.  References to locations 0 and
// 4 through 31, inclusive, never cause an address monitoring signal."
//
// p.32 on a STORE: "Since this indicator [DS] is permanently masked
// on, storing in core storage is always suppressed, and the operation
// is always terminated."  DS is bit 19 and mask bits 0-19 are
// permanently one, so a store-type reference is ALWAYS suppressed --
// no mask-dependent branch, unlike DF and IF.
//
// Gated on the enable bit because p.45 defines the indicator as a
// store attempted "while the interruption system was enabled".
//
// THE BOUNDARY REGISTERS, now consulted.  p.31: "A core storage area
// is defined by placing an address in each of two address boundary
// registers.  This area includes the word specified by the address in
// the lower boundary register and all words in subsequent locations up
// to, but not including, the address in the upper boundary register...
// If it is equal or smaller, no words are contained in the core
// storage area.  The upper boundary and lower boundary registers are
// located in bits 0-17 and 32-49, respectively, of storage location 3.
//
// The boundary control bit, bit 57 of storage location 3, determines
// which condition will cause an address monitoring signal.  When the
// boundary control bit is zero, a signal is obtained for a comparand
// INSIDE the specified area.  When the boundary control bit is one, a
// signal is obtained for a comparand OUTSIDE the specified area."
//
// Note the order -- upper first, lower second -- and that the interval
// is HALF-OPEN: [lower, upper).  `upper <= lower` needs no separate
// guard; the comparison is already false for every address, which is
// what "no words are contained" means.
//
// THE 0-31 CARVE-OUT GATES THE BOUNDARY COMPARE; it does not sit
// beside it.  That is the word INDEPENDENT in the p.31 sentence quoted
// at the top of this comment, read strictly: for an address below 32
// the boundary registers are not consulted at all.
//
// Writing that as `permanent || boundary` would be wrong, and wrong in
// a way that matters here: with the control bit set (signal outside),
// words 4-31 are outside any area a program can name, so they would
// all signal -- and words 4-31 are exactly the special registers the
// 43 constant-address st.writeWord sites below write without a guard.
// The carve-out is what keeps that argument true, so it is structural,
// not decoration.
//
// AN ADDRESS-INVALID ADDRESS IS EXEMPT.  p.32: "An address which
// actuates indicator AD, address invalid, is not compared with the
// contents of the boundary registers and cannot actuate any of the
// address alarm indicators."  Uninstalled addresses are that class
// (StretchMemory's `installed`); the model does not yet raise AD for
// them, but it must not raise DS either, which without this clause a
// control bit of one would do for every one of them.
//
// ONE PREDICATE, USED AT EACH COMPUTED-ADDRESS STORE.  Of the 64
// st.writeWord sites in this file, 43 write a CONSTANT special-register
// address -- the accumulator halves, its sign byte, the zeros/ones
// counts, remainder, factor -- all in 4-31, which p.31 says never
// signal.  Only the computed-address stores can reach the monitored
// area, and they share this one function rather than repeating the
// rule.
//
// STILL NOT IMPLEMENTED, and each is its own piece of work.  Full
// operation TERMINATION for DS (p.32 terminates the whole operation;
// this suppresses only the store, so a BB whose write is suppressed
// still branches).  DF's MASK-DEPENDENT half is now IMPLEMENTED for
// p.32's class 1 AND for the six class-3 refill sites that are not
// progressive indexing -- see dfSuppresses below, which carries the
// scope statement and says which five are left and why p.53 makes
// them a different mechanism rather than an oversight.
// p.32's class 3 for DF, "the refill address used in
// index refill operations and the operations REFILL and REFILL ON
// COUNT ZERO" -- DONE.  All eleven refill reads in this file signal:
// R and RCZ on both their paths, CBR, V+CR, V+ICR, V-ICR, and the
// VFL-format ones that progressive indexing issues (L/+/K through
// their shared trailing block, ST/M+/CM inline).  Each sits INSIDE
// its own suppression gate, because a refill that is computed and
// then skipped reads nothing and p.32 monitors addresses "actually
// used".  Class 2 is moot and class 3's INDICATOR is complete.
// ITS TWO HALVES ARE NOT AT THE SAME PLACE, and "class 3 is DONE"
// above means the INDICATOR only: the SUPPRESSION is asked at six of
// those eleven -- CBR/CBRZ, V+CR, V+ICR, V-ICR and R/RCZ on both
// paths -- and deliberately not at the five progressive-indexing ones,
// which p.53 puts under TERMINATION instead.  dfSuppresses carries the
// list and the sentences.
//
// CLASS 1 HAS FIVE SITES, not four, and the earlier wording here that
// called it complete at four is corrected rather than deleted, because
// that claim is exactly the kind this project has watched propagate.
// The five are the four instruction formats listed above and p.52's
// read-only BRANCH ON BIT.  ALL FIVE NOW SIGNAL AND ALL FIVE
// SUPPRESS.  The fifth lives in the BitBranch arm rather than here,
// because p.52's rule for it is stated per-clause on the instruction's
// own bits 60-61 and its suppression has to sit beside the branch
// decision; the sentence is quoted in full there.
// And the straddling rule ("an instruction or data
// field which straddles a boundary always gives an address monitoring
// signal", p.31) for STORES: dfSignal's callers ask about both words
// of a crossing field, and SO DOES THE ST ARM'S CROSSING STORE, as of
// 2026-10-24 -- it compares w0 and w0+1 and signals DS if either
// objects.  This comment used to end "the store sites still compare
// one word each", which was true only while a crossing store was
// refused outright.  M+ and CM cross too, since 2026-11-06/11-17, and
// store through vflFieldStore (below), which compares both words of a
// crossing field and -- the CM gap closed 2026-11-17 -- the one word of
// a one-word CM, which had been stored with no test at all.
function Bool protViolates(StretchStorage st, WordAddr a) =
  protViolatesEn(st, a, st.monitoring());

// The same test against a GIVEN enable state rather than the current
// one -- for BE/BEW/BD's own branch target, whose enable state is the
// one the instruction leaves (see ifViolatesAfter).
function Bool protViolatesEn(StretchStorage st, WordAddr a, Bool enabled) =
  installed(a) && protAreaEn(st, a, enabled);

// The boundary test alone, for a location that need not exist: Ref.
// Manual printed p.51 item d and p.52's third example (PDF 54, 55) speak
// of an instruction address "both protected and invalid".
function Bool protAreaEn(StretchStorage st, WordAddr a, Bool enabled);
  Word64  b     = st.readBoundaries();
  WordAddr upper = b[63:46];   // IBM bits 0-17
  WordAddr lower = b[31:14];   // IBM bits 32-49
  Bit#(1)  ctl   = b[6];       // IBM bit 57
  Bool inArea = (a >= lower) && (a < upper);
  Bool signalled = (a < 32) ? (a >= 1 && a <= 3)
                            : ((ctl == 1) ? !inArea : inArea);
  return enabled && signalled;
endfunction

// ---------------------------------------------------------------------
// >>> VflCommit: THE VFL FAMILIES' WRITES, RETURNED AS DATA
// (fidelity_plan.md A2, 2026-11-24). <<<  The FpCommit pattern
// (ebox_roadmap.md step 2, "FIRST FAMILY: FLOATING POINT") applied to
// vflIntOp and connectiveOp.  Each family of VFL arms is a plain
// function (no Action) that fills this record where it used to call
// writeAcc / writeAccFlags / st.writeWord / st.writeWordTail /
// vflFieldStore; execute() is the one caller that applies it
// (commitVfl), in the same rule and the same execute() arm as before,
// so nothing moves in time.
//
// THE FIELDS ARE THE LIVE WRITE SITES, counted before the change:
// the accumulator trio (L/LWF, +/+MG, *, *+, /, LCV, CV, LTRCV, DCV,
// the CT/CM-to-accumulator connectives), the factor (LFT), the
// remainder (/), the transit word 15 (LTRCV, LTRS), and a field store
// -- its first word through writeWord and, for a crossing field whose
// second word is core storage, that word through writeWordTail (ST,
// SRD, M+/M+1/M+MG, CM).  A crossing field's second word BELOW 32 is
// not here: it was already returned (VflOutcome.tailWrite, written by
// rl_tail_write the next clock).  Nor are the connective counts
// (VflOutcome.connCounts, already applied by execute()) or the
// progressive index (vflPending).
//
// THE ACCUMULATOR SIGN BYTE IS COMPUTED BY THE FAMILY, from the sign
// byte as it stands before the rule (the value writeAcc read with
// st.readAccSign()), so the word is the one writeAcc wrote.
//
// NO TWO FIELDS NAME ONE WORD.  Every arm writes either the
// accumulator group (with at most one of remainder / factor / transit,
// words 13, 14, 15 -- all distinct from 8, 9, 10) or a
// field store, never both: the store arms (ST/SRD, M+, CM) write no
// accumulator word, and the accumulator arms store no field.  So the
// commit order cannot matter, as commitFp's note says of its own.
//
// SUPPRESSION DID NOT MOVE.  `store`/`storeTail` are Valid only where
// the arm's DS test (protViolates, or vflFieldStorePlan's for the
// shared field store) already permitted the write.
// ---------------------------------------------------------------------
typedef struct {
  Maybe#(Word64) accLeft;                        // word 8
  Maybe#(Word64) accRight;                       // word 9
  Maybe#(Word64) accSign;                        // word 10
  Maybe#(Word64) factor;                         // word 14
  Maybe#(Word64) remainder;                      // addrRemainder
  Maybe#(Word64) transit;                        // word 15
  Maybe#(Tuple2#(WordAddr, Word64)) store;       // st.writeWord
  Maybe#(Tuple2#(WordAddr, Word64)) storeTail;   // st.writeWordTail
} VflCommit deriving (Bits, Eq, FShow);

VflCommit vflNoCommit = VflCommit { accLeft: tagged Invalid,
                                    accRight: tagged Invalid,
                                    accSign: tagged Invalid,
                                    factor: tagged Invalid,
                                    remainder: tagged Invalid,
                                    transit: tagged Invalid,
                                    store: tagged Invalid,
                                    storeTail: tagged Invalid };

function Action commitVfl(StretchStorage st, VflCommit c);
  action
    if (c.accLeft   matches tagged Valid .v) st.writeWord(addrAccLeft, v);
    if (c.accRight  matches tagged Valid .v) st.writeWord(addrAccRight, v);
    if (c.accSign   matches tagged Valid .v) st.writeWord(addrAccSignByte, v);
    if (c.factor    matches tagged Valid .v) st.writeWord(addrFactor, v);
    if (c.remainder matches tagged Valid .v) st.writeWord(addrRemainder, v);
    if (c.transit   matches tagged Valid .v) st.writeWord(addrTransit, v);
    if (c.store     matches tagged Valid .t) st.writeWord(tpl_1(t), tpl_2(t));
    if (c.storeTail matches tagged Valid .t) st.writeWordTail(tpl_1(t), tpl_2(t));
  endaction
endfunction

// writeAccFlags / writeAcc (below), as record updates.  `sb` is the
// sign byte before the rule (st.readAccSign()).
function VflCommit vcAccFlags(VflCommit c, Word64 sb, SM128 v, Bit#(3) flags);
  VflCommit r = c;
  match {.hi, .lo} = packAcc(v.mag);
  r.accLeft  = tagged Valid hi;
  r.accRight = tagged Valid lo;
  r.accSign  = tagged Valid sbWith(sb, v.sign, flags);
  return r;
endfunction

function VflCommit vcAcc(VflCommit c, Word64 sb, SM128 v) =
  vcAccFlags(c, sb, v, sbFlags(sb));

// >>> ONE VFL FIELD STORE, ONE WORD OR TWO, WITH ITS PROTECTION TEST,
// 2026-11-17. <<<  Shared by the M+ family and CONNECT TO MEMORY (all
// four of CM's shapes: one word or crossing, with or without a refill).
// Before it, the M+ arm and the two CM paths each wrote their own copy,
// and CM's two ONE-WORD copies (writeFieldWithHi) made no protection
// test at all -- a CM into a protected word was stored and DS stayed off.
//
// Reference Manual printed p.32, "Address monitoring for Data Store
// includes: 1. The effective address of all store-type operations", and
// "A store-type operation is one in which the contents of an addressed
// storage location are subject to change" -- CM is one.  Same page: DS
// "is permanently masked on, storing in core storage is always
// suppressed, and the operation is always terminated."  printed p.31: "An
// instruction or data field which straddles a boundary always gives an
// address monitoring signal" -- so a crossing field compares both words.
//
// Returns True when the store was suppressed (the caller sets DS and,
// as ST's arm has since 2026-10-24, leaves the operation's result
// indicators and counts unset: p.32's "terminated").  A second word below
// 32 is handed back as the tail for rl_tail_write (ExecDone.tailWrite).
// `hi`/`lo` are the field's word(s) as read (lo unused for one word).
//
// SINCE A2 (2026-11-24) IT IS A PLAN, NOT A WRITE: vflFieldStorePlan
// returns the store as VflCommit fields (`store`, `storeTail`) on top of
// the record it is given, with the same DS predicate deciding them.
function Tuple3#(Bool, Maybe#(Tuple2#(WordAddr, Word64)), VflCommit)
    vflFieldStorePlan(StretchStorage st, VflCommit c, BitAddr ea, Bit#(7) len_,
                      Bit#(64) val, Word64 hi, Word64 lo);
    VflCommit r = c;
    WordAddr w0 = baWord(ea);
    Bit#(6)  off = baBit(ea);
    Bool fcross = fieldCrosses(ea, len_);
    Bool ds = protViolates(st, w0) || (fcross && protViolates(st, w0 + 1));
    Maybe#(Tuple2#(WordAddr, Word64)) tail = tagged Invalid;
    if (!ds) begin
      if (!fcross)
        r.store = tagged Valid tuple2(w0, insertFieldBits(hi, off, len_, val));
      else begin
        Tuple2#(Word64, Word64) np = insertFieldBitsPair(hi, lo, off, len_, val);
        r.store = tagged Valid tuple2(w0, tpl_1(np));
        if ((w0 + 1) < 32) tail = tagged Valid tuple2(w0 + 1, tpl_2(np));
        else r.storeTail = tagged Valid tuple2(w0 + 1, tpl_2(np));
      end
    end
    return tuple3(ds, tail, r);
endfunction

// A NEGATIVE EFFECTIVE ADDRESS IS USED BY ITS MAGNITUDE.  Fixed
// 2026-11-18; until then all three helpers (this, effAddr19, effAddr18)
// wrapped `raw - value` modulo 2**24, so an index whose magnitude
// exceeded the address part gave an address near the top of storage
// instead of the magnitude.  Reference Manual 22-6530-2, read in the
// page images:
//
//   printed p.21 (PDF 24): "The effective address which results from
//   an indexing operation always has 24 numeric bits and a sign. ...
//   only the applicable part of the effective address is used. ...
//   The effective address sign is not used in storage addressing or
//   immediate data fields. ... A negative effective address is not
//   considered to be invalid; its magnitude is used."
//   printed p.45 (PDF 48), indicator AD: "A negative effective address
//   is not invalid; the magnitude of such an address is used in the
//   operation."
//   printed p.20 (PDF 23), immediate addressing: "The sign of the
//   effective address is ignored."  printed p.56 (PDF 59), VFL
//   immediate: "The sign bit of the effective address is not used."
//   printed p.40 (PDF 43), BR: "the absolute value of the effective
//   address" is added to the instruction counter.
//   printed p.14 (PDF 17): "The entire signed 24-bit address, with
//   zeros inserted where instructions have fewer address bits,
//   participates in the algebraic addition ... Where less than 24
//   bits are needed in the effective address, the low-order bits are
//   dropped" -- so the magnitude is taken IN THE 24-BIT DOMAIN and the
//   word / half-word part is cut from it afterwards (effAddr18/19).
//   printed pp.20-21 (PDF 23-24): a carry out of the high-order bit
//   (positive index; "complement notation is used to obtain the
//   equivalent of negative instruction addresses") "is ignored" -- the
//   POSITIVE path still wraps, and must.
//
// The hardware agrees: TR00.722 (Stretch I-Unit Design, Mar 1960) PDF
// 17 -- the 24-bit index adder has "a controlled complementer on one
// input, with automatic recomplementing ability on the output" and
// detects "end around carries": a ones'-complement adder whose negative
// sums come out recomplemented, i.e. as sign and magnitude.
//
// ONE CLASS KEEPS THE SIGN: LOAD VALUE EFFECTIVE, printed p.28 (PDF
// 31): "Bits 0-24 of the index word specified by J are replaced by the
// effective value plus sign" -- so the LVE arm calls effAddrSigned and
// stores `.sign`.  Everything else takes `.mag` through effAddr24/19/18.
//
// CHOSEN, not read: the sign of a ZERO sum (index -k on address k).
// The pages do not say.  The end-around-carry adder above gives
// a + ~a = all ones with no end-around carry, i.e. a negative zero that
// is recomplemented, so a zero sum of a negative index is NEGATIVE
// here.  Only LVE can see it, and no deck pins it.
typedef struct { Bit#(1) sign; BitAddr mag; } SignedEA deriving (Bits, Eq, FShow);

function SignedEA effAddrSigned(StretchStorage st, BitAddr raw, Bit#(4) idx);
  if (idx == 0)
    return SignedEA { sign: 0, mag: raw };
  else begin
    IndexWord x = st.readIndex(idx);
    if (x.sign == 0)
      return SignedEA { sign: 0, mag: raw + x.addr };   // carry ignored
    else if (raw > x.addr)
      return SignedEA { sign: 0, mag: raw - x.addr };
    else
      return SignedEA { sign: 1, mag: x.addr - raw };   // recomplemented
  end
endfunction

function BitAddr effAddr24(StretchStorage st, BitAddr raw, Bit#(4) idx) =
  effAddrSigned(st, raw, idx).mag;

// THE SECOND INDEX OF A VFL INSTRUCTION (IBM bits 60-63) MODIFIES ITS
// LENGTH, BYTE SIZE AND OFFSET.  Reference Manual printed p.21 (PDF 24),
// read in the ink 2026-11-11: "In the variable field instructions, the
// 19 bits which form the length, byte size, and offset field are
// indexed as a single field.  Carries between parts of this field, if
// present, are not suppressed." And: "The index field I in the second
// half of the instruction may be used to modify bits 35-50 of the
// instruction.  On doing this, bit position 3 of the index word is
// aligned with bit position 35 of the instruction; the three high-order
// bits of the index word are ignored.  If the same index register is
// specified in both halves of an instruction while using progressive
// indexing, the value of the index register before modification will
// be used in indexing the second half of the instruction."
//
// So index bits 3-18 (addr[20:5]) add to {length, bs, offset} as one
// sixteen-bit field.  The register is read here, before the arm runs,
// so a progressive update of the same register cannot reach it.
// CHOSEN: the sign, bit 24, makes the addition a subtraction, as it
// does for an address (p.20); the page does not say.
//
// IT WAS DECODED AND DROPPED until this function: VflAddr.i2 was
// filled in and nothing read it, so an indexed length or offset ran as
// the unindexed one, silently.  MCP's loader found it -- printed p.323
// lines 47-50 convert an O card's six octal digits with
// "LF(BU,3),$LZC.4,($2)", $2 stepping the offset down by three, and
// p.324 line 3 stores the 18 bits at offset 46.
function VflAddr vflSecondIndex(StretchStorage st, VflAddr a);
  if (a.i2 == 0)
    return a;
  else begin
    IndexWord x = st.readIndex(a.i2);
    Bit#(16) f = {a.length, a.bs, a.offset};
    Bit#(16) d = x.addr[20:5];
    Bit#(16) r = (x.sign == 1) ? (f - d) : (f + d);
    VflAddr b = a;
    b.length = r[15:10];
    b.bs     = r[9:7];
    b.offset = r[6:0];
    return b;
  end
endfunction

// THE ADDITION HAPPENS IN THE 24-BIT BIT-ADDRESS DOMAIN, always.
// Reference Manual p.20-21: "The value field of the index is
// interpreted as a signed 24-bit field.  The address part of the
// instruction is interpreted as a positive unsigned field.  The length
// of the address field depends upon the instruction class.  THE MISSING
// LOW-ORDER BITS, IF ANY, ARE ALWAYS ASSUMED TO BE ZERO", and then
// (p.21) "The effective address which results from an indexing
// operation always has 24 numeric bits and a sign.  Depending upon the
// operation, a full-word, half-word, or bit-address may be required.
// In each case, ONLY THE APPLICABLE PART of the effective address is
// used.  The non-applicable part is ignored."
//
// So the INSTRUCTION's short address is what gets aligned -- extended
// with low-order zeros into the 24-bit domain -- and the index value
// goes in as-is.  The scaling lives in the programmer's constant, never
// in a hardware shift: ONE WORD IS AN INDEX VALUE OF 64 AND ONE
// HALF-WORD IS 32.  Corroborated by p.41's index-increment table, which
// equates "H add half to value" with "add one in bit position 18" and
// "+ add one to value" with bit position 17 -- weights 2**5 and 2**6
// over a value field whose bits are 0-23.
//
// These two helpers previously added the value STRAIGHT to a word or
// half-word address, which is wrong by 64x and 32x respectively.
// Nothing caught it because no transcribed deck indexes a
// floating-point or branch address at all -- the same fact that let
// mutation_score.py's branch-target-unmodified survive until
// branch_index_modified.strap existed.  effAddr24 had the ALIGNMENT
// right, because for it the instruction address is already a bit
// address and there is nothing to align -- but all three wrapped a
// negative sum instead of taking its magnitude until 2026-11-18 (see
// effAddrSigned); these two now take effAddr24's magnitude and cut
// the applicable part from it.
function HWordAddr effAddr19(StretchStorage st, HWordAddr raw, Bit#(4) idx);
  if (idx == 0)
    return raw;
  else begin
    BitAddr base = {raw, 5'b0};        // 19-bit half-word address -> bits 0-18
    BitAddr ea   = effAddr24(st, base, idx);   // the MAGNITUDE (see effAddrSigned)
    return ea[23:5];                   // only the applicable part
  end
endfunction

// The storage word an LVE reads: one level of the operation (p.32 item 2).
function WordAddr lveLevel(StretchStorage st, DixInstr dx) =
  (effAddr19(st, dx.addr, dx.idx))[18:1];

// WHERE AN LVE CHAIN GOES NEXT: when the half-word an LVE `dx` reads
// (from `w`, the word it fetched) is itself an LVE, that LVE's
// effective address; otherwise Invalid.  An LVE is a direct index
// instruction, half length, with a 19-bit half-word address -- the
// "everything else" case of the LVE arm's width rule, printed p.29 /
// jb_ax3a printed p.140 -- extended with low-order zeros and indexed
// by its own I field (printed p.21).
function Maybe#(BitAddr) lveChainTarget(StretchStorage st, DixInstr dx, Word64 w);
  HWordAddr ea = effAddr19(st, dx.addr, dx.idx);
  Bit#(32)  h  = (ea[0] == 0) ? w[63:32] : w[31:0];
  if (instrLen(h) != Full && h[8:4] == dixop_LVE)
    return tagged Valid effAddr24(st, {h[31:13], 5'b0}, h[3:0]);
  else
    return tagged Invalid;
endfunction

function WordAddr effAddr18(StretchStorage st, WordAddr raw, Bit#(4) idx);
  if (idx == 0)
    return raw;
  else begin
    BitAddr base = {raw, 6'b0};        // 18-bit word address -> bits 0-17
    BitAddr ea   = effAddr24(st, base, idx);   // the MAGNITUDE (see effAddrSigned)
    return ea[23:6];                   // only the applicable part
  end
endfunction

// ---------------------------------------------------------------------
// EXECUTION OPERATIONS (Reference Manual printed pp.49-50, PDF 52-53),
// read first-hand at 300 dpi.  The machinery is in three pieces and
// this is the first of them:
//
//   1. `exSubjectAddr` here -- WHERE the subject instruction lives.
//   2. execute()'s EX arm -- asks the E-box to fetch that word and
//      does nothing else.
//   3. mkEBox.resume() -- decodes the fetched word and installs the
//      SUBJECT as the held instruction, keeping the EX's own pc/len.
//
// p.50, EXECUTE: "Bits 0-18 of the effective address form the address
// of the location of a subject instruction that is fetched and
// executed.  Subject instructions of EXECUTE may occupy any addressable
// location."  BITS 0-18 IS A HALF-WORD ADDRESS, which is why this uses
// effAddr19 and not the effAddr24/baWord pair the Z and R arms beside
// EX use -- those two address a WORD and throw bit 18 away.  The deck
// settles it rather than the type: routine 1262 TEST 1CC's "EX,I62B6"
// prints machine code 24205.52, and octal pair 52 = 101010 has bit 18 =
// 1, so that subject sits at half-word 024205.40 (the reading is worked
// out in decks/ax5b_162_test1cc.strap's header).
//
// Returns Invalid for anything that is not an EXECUTE, which is how
// mkEBox tells "an operand word arrived" from "a subject instruction
// arrived": an EX is the only instruction whose bail-out read is a
// fetch of something to be DECODED rather than something to be USED.
// EXIC IS DELIBERATELY NOT RECOGNISED HERE and never will be -- see
// exicPsicAddr below, which is a different function for a reason that
// is not stylistic: EXIC's subject address is not a function of the
// instruction at all.  It is a function of a WORD THAT MUST BE FETCHED
// FIRST, so no `exSubjectAddr` case could compute it.
// ---------------------------------------------------------------------
function Maybe#(HWordAddr) exSubjectAddr(StretchStorage st, DecodedInstr d);
  case (d) matches
    tagged BranchOrMisc .bm:
      return (bm.misc && bm.code == 3'b010)
               ? tagged Valid effAddr19(st, bm.addr, bm.idx)
               : tagged Invalid;
    default: return tagged Invalid;
  endcase
endfunction

// EXECUTE INDIRECT AND COUNT -- WHERE THE PSEUDO-INSTRUCTION COUNTER
// LIVES.  Reference Manual printed p.50 (PDF 53), read first-hand at
// 300 dpi: "Bits 0-18 of the full-word addressed by BITS 0-17 of the
// effective address are used as a pseudo-instruction counter."
//
// BITS 0-17 IS A WORD ADDRESS -- ONE BIT NARROWER THAN EX'S -- so this
// is the Z / R / RCZ idiom (effAddr24 then baWord) and NOT effAddr19.
// Bit 18 of the effective address is thrown away, exactly as it is by
// the three arms beside this one.  The difference is the manual's own:
// EX says "bits 0-18 of the effective address" (a half-word: a subject
// instruction can begin in either half of a word), EXIC says "bits 0-17"
// (a full word: a pseudo-instruction counter cannot).
//
// Returns Invalid for anything that is not an EXIC.  In mkEBox it does
// double duty as the test "is the held instruction an EXIC that has not
// yet read its pseudo-IC", which is exactly the state HeldOp.exic being
// Invalid records; see the invariant stated there.
function Maybe#(WordAddr) exicPsicAddr(StretchStorage st, DecodedInstr d);
  case (d) matches
    tagged BranchOrMisc .bm:
      return (bm.misc && bm.code == 3'b011)
               ? tagged Valid baWord(effAddr24(st, {bm.addr, 5'b0}, bm.idx))
               : tagged Invalid;
    default: return tagged Invalid;
  endcase
endfunction

// WHAT execute() NEEDS TO KNOW when the instruction it is running is
// the SUBJECT of an execution operation rather than an instruction of
// the main program.  Two facts, and both of them are about rules the
// subject's own arm cannot see for itself:
//
// `under` -- p.49: "the subject instruction is not allowed to change
//   the state of the interruption system or replace the contents of the
//   instruction counter.  The execution exception indicator (EXE) is
//   turned on by any branch operation of a subject instruction in which
//   the condition for a successful branch is met.  When indicator EXE
//   is actuated, the branch and all associated operations are not
//   performed."  p.45 item 18 says how much is "all": "The subject
//   operation was suppressed."  So every arm that can branch asks this
//   flag and, when its condition is met, sets EXE and does NOTHING
//   ELSE -- not the branch, not BD's disabling, not CBR's counting and
//   refilling, not SIC's store, not BRANCH ON BIT's bit change.
//
// `ifSig` -- the accumulated p.32 class-1 alarm for the SUBJECT
//   LOCATIONS of the chain, computed by mkEBox because only the E-box
//   sees every level.  It has to be carried rather than recomputed
//   here: execute()'s indicator word is DISCARDED on every call that
//   bails for a read (see the function's tail), and every level of a
//   multi-level EX is exactly such a call, so an intermediate level's
//   alarm would otherwise be lost.
//
// `lveTimedOut` -- not a subject fact, but carried here for the same
//   reason `ifSig` is: it is decided by mkEBox, which alone sees time
//   pass across the levels of a LOAD VALUE EFFECTIVE chain, and only
//   the LVE arm acts on it.  resume()'s chain shape has the story.
typedef struct {
  Bool under;
  Bool ifSig;
  Bool lveTimedOut;
  Bool lveDf;        // DF came on at an earlier level of an LVE chain (mask zero)
} ExSubject deriving (Bits, Eq, FShow);

// A held instruction that is itself an execution operation: resume()'s
// time limit (indicator USA) and nothing else asks it.
function Bool isExecuteOp(DecodedInstr d);
  case (d) matches
    tagged BranchOrMisc .bm: return bm.misc && (bm.code == 3'b010 || bm.code == 3'b011);
    default: return False;
  endcase
endfunction

// AN I-BOX OPERAND WHOSE UNCORRECTABLE ERROR IS IDENTIFIED WITH THE
// INSTRUCTION (IJ), not left to MK: R23-9732 Table 3.7.7 (printed 7-11, PDF
// 215), the rows EXID, DX not RN, R, RCZ, EX OP, EXID OP, ICR and ICR-I.
// READINGS: "DX" the direct index operations, "ICR-I" the immediate index
// ones with a refill.  LEFT AT MK: T, SWAP, RN and SIC's (Table 3.7.2,
// printed 7-6, PDF 210, gives them NIDC); BRANCH ON BIT and a bare CBR,
// which neither table names.
function Bool identifiedOperand(DecodedInstr d);
  case (d) matches
    tagged BranchOrMisc .bm: return bm.misc;      // EX, EXIC, R, RCZ (Z reads nothing)
    tagged DirIndex .x:      return x.code != dixop_RNX;
    tagged ImmIndex .*:      return True;
    default:                 return False;
  endcase
endfunction

// The branch code no branch has (110, evalBranch): it changes nothing.
DecodedInstr noOperation = tagged BranchOrMisc { addr: 0, code: 3'b110, misc: False, idx: 0 };

ExSubject notSubject = ExSubject { under: False, ifSig: False,
                                   lveTimedOut: False, lveDf: False };

// WHAT AN EXIC IN FLIGHT HAS TO REMEMBER, and every field is here
// because mkEBox cannot recompute it later.
//
// `psAddr` -- where the pseudo-instruction counter lives.  Recomputing
//   it from the instruction would mean calling exicPsicAddr a third
//   time, three clocks after the first; the EX arm's note explains why
//   no index-register write can intervene today, but carrying the
//   answer makes the step independent of that argument.
// `psWord` -- the pseudo-IC word AS READ.  The step is a
//   READ-MODIFY-WRITE of bits 0-18 only: p.50 says "bits 0-18 ... are
//   used as a pseudo-instruction counter", so bits 19-63 (an index
//   word's sign, flag, count and refill fields, if that is what the
//   program keeps there) must come back unchanged.
// `sa` -- bits 0-18 of psWord: the subject instruction's HALF-WORD
//   location, and the value the step increments.
// `haveW0` / `w0` -- a full-length subject beginning in a right
//   half-word straddles two storage words and needs a second read
//   (the shape EX met first, 1262 TEST 1CC's I62B6).  The first word
//   is kept HERE rather than in `prefetch`, because `prefetch` still
//   holds the pseudo-IC word that the EXIC arm re-reads on every call.
typedef struct {
  WordAddr  psAddr;
  Word64    psWord;
  HWordAddr sa;
  Bool      haveW0;
  Word64    w0;
} ExicCtx deriving (Bits, Eq, FShow);

// readHW/readHWWithWord/writeHW (the internal-read variants of this
// section) were removed once every caller had migrated to the
// prefetch/bail-out mechanism in execute() -- see
// docs/phase2_arm_inventory.md step 9 and git history for what they
// looked like. writeHWWithWord below (no internal read) remains live.

// Write a half-word back into a word the caller already has on hand
// (via execute()'s own prefetch mechanism) -- no internal read.
// Precondition: `w` is the word most recently read at `ha`'s word
// address, and nothing else wrote that word in between (same
// precondition writeFieldWithHi has for its own `hi` parameter).
function Action writeHWWithWord(StretchStorage st, HWordAddr ha, Bit#(32) v, Word64 w) =
  action
    WordAddr wa = ha[18:1];
    Word64 neww = (ha[0] == 0) ? {v, w[31:0]} : {w[63:32], v};
    st.writeWord(wa, neww);
  endaction;

// A half-word store whose target is word 11, the INDICATOR REGISTER.
// The store is FOLDED into `ind`, the Word64 the shared tail writes via
// setIndicatorBits.  It was written this way when st.writeWord(11) was a
// no-op.  writeWord(11) has taken a store since 2026-11-16 (StretchStorage
// indStW, Reference Manual printed p.37), and this arm does not call it,
// so the fold is still the only write.  It uses the
// same technique the BB arm already uses for a single bit (see the
// `bw == 11` case), generalised to a half-word.
//
// Reference Card footnote c: only indicator bits 0-19 are read-only.
// The high half (IBM 32-63, BSV 31:0) is therefore unrestricted; the
// low half (IBM 0-31) may write only IBM 20-31, which is BSV 43:32 =
// nh[11:0], so IBM 0-19 = BSV 63:44 is preserved.
//
// WITNESSED BY: ja_ax1a p.25's IBIN35 block, which sets XL by hand with
// SV,$X1,$IND+.32 because no index operation touches XL. Only the HIGH
// half is exercised by that deck; the low-half arm is written to the
// footnote rather than to a listing, and is marked here as such so the
// difference in evidence is visible.
function Bool isIndicatorHW(HWordAddr ha) = (ha[18:1] == addrIndicators);

function Word64 foldIndicatorHW(Word64 ind, HWordAddr ha, Bit#(32) nh) =
  (ha[0] == 1) ? {ind[63:32], nh}                    // IBM 32-63, all writable
               : {ind[63:44], nh[11:0], ind[31:0]};  // IBM 0-19 read-only

// ---------------------------------------------------------------------
// Accumulator as a 128-bit sign-magnitude value (see StretchALU.bsv
// header for the documented simplification).
// ---------------------------------------------------------------------

// Plain function again, not ActionValue: addrAccLeft/addrAccRight are
// compile-time constants, always Reg-backed (StretchStorage.bsv's
// dedicated readAccLeft/readAccRight accessors), so there's no
// request/response round trip to wait on here -- see
// docs/phase2_arm_inventory.md.
function SM128 readAcc(StretchStorage st) = accToSM(st.readAccLeft(), st.readAccRight(), st.readAccSign());

// THE SIGN BYTE CAN ONLY BE WRITTEN ONCE PER RULE, which is not a
// style preference.  execute() is one rule and `st.writeWord` is one
// method, so calling it twice is a G0004 scheduling conflict that
// stops the build outright:
//
//   Rule `RL_rl_exec_resume' uses methods that conflict in parallel:
//     st_accSignByte.write(...) and st_accSignByte.write(...)
//
// LCV needs a sign byte whose FLAG BITS ARE CLEARED -- printed p.72,
// "the four low-order bits of the sign byte register are cleared" --
// where every other operation preserves them.  So it needs its own
// single write, not a correction applied after vcAcc.  Writing it
// the obvious way first is how the rule above got learned.
//
// SINCE A2 (2026-11-24) there is no Action form: the VFL arms that wrote
// the accumulator through writeAcc / writeAccFlags fill VflCommit with
// vcAcc / vcAccFlags instead, and commitVfl makes the one write of each
// word.  The rule above still holds there -- each of the three words
// has one writeWord call site in commitVfl.

// Floating-point arithmetic result indicators (p.85): RLZ/RZ/RGZ from
// the fraction result's sign and zero-ness, RN = negative.
function Word64 setResultIndicatorsFp(Word64 ind, FpNum v);
  Bool z = (v.frac == 0);
  Word64 i1 = setBit(ind, ind_RLZ, pack(!z && v.sign == 1));
  Word64 i2 = setBit(i1,  ind_RZ,  pack(z));
  Word64 i3 = setBit(i2,  ind_RGZ, pack(!z && v.sign == 0));
  return setBit(i3, ind_RN, v.sign);
endfunction

// Exponent range indicators (permanent: only turned on here).
function Word64 setRangeIndicators(Word64 ind, Bit#(5) bits);
  Word64 i = ind;
  if (bits[4] == 1) i = setBit(i, ind_XPFP, 1);
  if (bits[3] == 1) i = setBit(i, ind_XPO, 1);
  if (bits[2] == 1) i = setBit(i, ind_XPH, 1);
  if (bits[1] == 1) i = setBit(i, ind_XPL, 1);
  if (bits[0] == 1) i = setBit(i, ind_XPU, 1);
  return i;
endfunction

// ---------------------------------------------------------------------
// Pure indicator-bit helpers (see file header for why these are pure
// functions on Word64 rather than Actions).
// ---------------------------------------------------------------------

function Word64 setBit(Word64 w, Bit#(6) n, Bit#(1) v);
  Bit#(7) sh = 63 - zeroExtend(n);
  Word64 mask = (64'b1 << sh);
  return (v == 1) ? (w | mask) : (w & ~mask);
endfunction

function Word64 setOpInvalid(Word64 ind) = setBit(ind, ind_OP, 1);

// IS AN ADDRESS ALARM MASKED FOR INTERRUPTION?  p.32: with the mask
// bit ONE "the operation is terminated and an interruption occurs";
// with it ZERO "the indicator is set, but the operation proceeds".
// IBM bit n is BSV bit 63-n, and the mask's bits 0-19 are permanently
// one (StretchStorage forces them), which is exactly why DS needs no
// mask test anywhere -- it is always masked on.
//
// MOVED ABOVE dfSignal (it used to sit below ifSignal) so the three
// functions that read it -- dfSuppresses here, and IF's mask gate at
// execute()'s commit point -- can all name it, and so the file reads
// generic-helper / DF pair / IF pair.  No change of meaning.
function Bool maskedOn(StretchStorage st, Bit#(6) n) =
  st.readMask()[63 - n] == 1;

// DF, THE DATA-FETCH ADDRESS ALARM (indicator 20).  Same comparand as
// DS: p.32 separates the two by the KIND of reference, not by the
// address, so this shares protViolates rather than restating its
// rules, its 0-31 carve-out, its enable gate or its AD exemption.
//
// p.32: "When an address alarm is caused by a data address used in a
// fetch-type operation, indicator DF is turned on.  If the DF mask bit
// is one, the data fetch is suppressed and the operation terminated.
// If the DF mask bit is zero, the operation proceeds normally.  A
// fetch-type operation is one in which the contents of an addressed
// storage location are read out for use but are not subject to
// change."
//
// WHY THIS READS NO MASK BIT.  The indicator is turned on either way
// -- the mask decides only what happens NEXT -- so setting it is
// mask-independent, and p.52's list of what a suppression must NOT
// exclude names "indicators DF and IF when their mask bits are zero"
// outright.  The mask-dependent half is dfSuppresses below.
//
// WHERE IT IS CALLED, and why not at the single read.  Every operand
// word this file reads leaves through one st.readWordReq in mkEBox,
// and signalling there would be wrong: a read-modify-write STORE (VFL
// ST/M+, SX/SV/SC/SR, SVA, CM, BB's bit change) reads its word through
// that same path, and p.32 puts those on the DS side -- their contents
// ARE "subject to change".  So the call sites below are gated by
// operation, one per instruction format.
// refillDfNote: A VFL STORE'S PROGRESSIVE REFILL RAISES DF ONLY WHEN THE
// REFILL HAPPENS, AND A DS ALARM ON THE FIELD'S STORE MEANS IT DOES NOT
// (2026-11-17).  printed p.22: "If an exception condition is detected
// during the variable field length portion of the operation, the entire
// operation will be suppressed" -- the index part, refill and all.
// printed p.32, "Addresses Monitored": "All storage addresses actually
// used by the CPU in the course of an operation are subject to address
// monitoring.  If an address which is associated with an operation is not
// actually used, it will not be monitored"; Data Fetch item 3 is "the
// refill address used in index refill operations".  So the four inline
// refill shapes of ST (one word, crossing), M+ and CM raise DF beside the
// index hand-back, under the same !DS guard, and not up front as they did
// until 2026-11-17.  (The model reads the refill word before it knows the
// store's DS -- the prefetch order -- but a word read and never used is
// not "actually used"; the read itself is a model artifact of that order.)
function Word64 dfSignal(StretchStorage st, WordAddr a, Word64 ind) =
  protViolates(st, a) ? setBit(ind, ind_DF, 1) : ind;

// DF'S MASK-DEPENDENT HALF: the fetch does not happen and the whole
// operation is SUPPRESSED.  Same comparand as dfSignal, one extra
// term -- the mask bit -- so the two are always asked about the same
// address, which is what keeps "indicator on, operation suppressed"
// from drifting into "indicator on, operation half done".
//
// p.32: "If the DF mask bit is one, the data fetch is suppressed and
// the operation terminated.  If the DF mask bit is zero, the operation
// proceeds normally."  p.45 item 20 says it again, from the indicator
// side and without the loose word: "If the corresponding mask bit was
// one, the fetch did not take place, and THE ENTIRE OPERATION WAS
// SUPPRESSED.  If the mask bit was zero, the operation was completed
// normally."
//
// SUPPRESSED, NOT TERMINATED, and the difference is not pedantry.
// p.32 is the storage-protection chapter using "terminated" loosely;
// the INSTRUCTION SEQUENCING chapter defines the three words, and
// Figure 11 (printed p.43, the Indicator List) gives DF class
// "P,S*,C" with the footnote "*Class S when mask is one; otherwise
// Class C" -- S is suppressed, C is completed.  p.51: "the execution
// of the instruction in progress is either carried through to
// completion or entirely suppressed... When neither is possible,
// however, execution of the instruction is terminated", and p.52-53
// give termination exactly three ways in, none of which is a plain
// masked-on DF.  So mask-zero DF is Class C (what dfSignal alone
// already models) and mask-one DF is Class S.
//
// WHAT SUPPRESSION STILL LEAVES BEHIND, p.52, which reads as an
// exhaustive list: "the suppression of an instruction must necessarily
// exclude the following operations: 1. The actuation of those
// indicators, associated with the instruction, of Class S, and
// indicators DF and IF when their mask bits are zero.  2. The
// actuation of indicators that were caused by conditions unrelated to
// the instruction in execution.  3. The stepping of the instruction
// counter.  4. The changing of the state of the interruption system
// which occurred as specification of BRANCH ENABLED, BRANCH DISABLED,
// or BRANCH ENABLED AND WAIT."
//
// Item 1 is why the call sites below signal DF and THEN suppress,
// never the other way round.  Item 3 is free here: none of the four
// sites touches `next`, so the fall-through address execute() computed
// on entry survives untouched and the instruction counter steps.
// Items 2 and 4 name nothing these four arms do.
//
// AND THE REST IS AN INFERENCE, labelled as such.  The list is framed
// as everything that survives, so by closure the result indicators,
// the progressive-index update and a direct-index load's index-result
// indicators are all suppressed, and that is what the call sites do.
// The manual never says so in those words.  The deck cannot settle it
// either: routine 1260 TEST 8C case 4 re-actuates the indicators with
// a fresh LX before testing them, precisely so its answer does not
// depend on what a suppressed operation left behind.
//
// WHERE THIS IS ASKED: at p.32's CLASS 1 -- "the effective address of
// all fetch-type operations with a direct address", i.e. the same four
// opcode-gated sites dfSignal's own note lists -- AND AT SIX OF THE
// ELEVEN CLASS-3 REFILL SITES.  The split inside class 3 is not a
// convenience, it is two different mechanisms, and it holds:
//
//  * SUPPRESSED HERE: the refills of R, RCZ, CBR, V+CR, V+ICR and
//    V-ICR.  These are NOT progressive indexing.  printed p.32's class
//    3 names "the refill address used in index refill operations and
//    the operations REFILL and REFILL ON COUNT ZERO" as its own
//    category, so printed p.45 item 20's "the fetch did not take
//    place, and the entire operation was suppressed" reaches them
//    directly.  And printed p.52 settles the one part p.45 leaves to
//    inference -- whether a suppressed count-branch-refill still
//    BRANCHES -- by working the case: a protected refill address with
//    the DF mask one on a STORE INSTRUCTION COUNTER IF COUNT, BRANCH
//    AND REFILL leaves "the entire subject instruction... still
//    suppressed but only indicator DF... actuated", "since the test
//    for the refilling is independent of the test for a successful
//    branch."  Quoted in full at the evalBranch site.
//  * NOT SUPPRESSED HERE, and deliberately so: the five
//    PROGRESSIVE-INDEXING refills in the VFL and connective formats.
//    printed p.53 gives them their own rule, and it is the third entry
//    under EXECUTION TERMINATED, not under EXECUTION SUPPRESSED: "An
//    alert of Class S during progressive indexing suppresses only the
//    indexing portion of the operation."  That is a DIFFERENT
//    mechanism from this one -- terminate, not suppress -- it needs a
//    partial-effect path the model does not have, and it is separate
//    work.  A scope decision, not an oversight.
//
// WHAT SUPPRESSION MEANS AT EACH OF THE SIX, since "the entire
// operation" names different state at each: for R, RCZ, CBR, V+CR,
// V+ICR and V-ICR the index register keeps its old value and no index
// result indicators are set; for CBR the branch does not happen
// either, and a SIC prefixed to it therefore stores nothing; for R and
// RCZ on the external-memory path the destination is the storage word
// at the effective address, which is not rewritten.  The DF indicator
// is set at every one of them first -- p.52 item 1 -- and `next` is
// left alone at every one of them, so the instruction counter still
// steps (p.52 item 3).
//
// THE FIFTH CLASS-1 SITE IS THE BitBranch ARM, not a call from here,
// and it is IMPLEMENTED.  p.52 gives BRANCH ON BIT a rule of its own
// in three clauses -- quoted in full at the arm -- because the
// read-only case (instruction bits 60 and 61 both zero) is a FETCH
// while the modifying case is DS's store.  The arm calls dfSignal and
// dfSuppresses exactly as the four sites above do, on the bit word;
// what it adds is p.52's "the instruction is suppressed without a test
// of the addressed bit", which has to sit beside the branch decision
// and so cannot live in a predicate here.  Tested by
// decks/df_bb_readonly.strap.
function Bool dfSuppresses(StretchStorage st, WordAddr a) =
  maskedOn(st, ind_DF) && protViolates(st, a);

// THE ALERTS OF ONE WORD OF A TRANSMIT OR SWAP, 2026-12-25
// (docs/model_vs_manual.md 5, 9): whether the operation ends here, and the
// indicators.  AD for an uninstalled address (p.45 item 16), nothing else
// (p.32).  SWAP: every address is monitored as a fetch and as a store (p.33
// items 4), so a protected one is DS and DF "and the operation is
// terminated" (p.33).  TRANSMIT: DS for the receiving word; DF for the
// sending one (p.33 item 5), which ends it only if DF is masked on (p.32).
// CHOSEN: with the receiving word protected too, DS alone, the transfer
// having ended there; no page takes both.
function Tuple2#(Bool, Word64) xmitAlerts(StretchStorage st, WordAddr src, WordAddr dst,
                                          Bool swap, Word64 ind);
  Bool s = protViolates(st, src);
  Bool d = protViolates(st, dst);
  if (!installed(src) || !installed(dst)) return tuple2(True, setBit(ind, ind_AD, 1));
  else if (swap && (s || d)) return tuple2(True, setBit(setBit(ind, ind_DS, 1), ind_DF, 1));
  else if (d) return tuple2(True, setBit(ind, ind_DS, 1));
  else return tuple2(dfSuppresses(st, src), dfSignal(st, src, ind));
endfunction

// THE INDEX PART OF A PROGRESSIVE OPERATION WHOSE REFILL IS DUE, 2026-12-25
// (docs/model_vs_manual.md 7): the indicators it leaves, and whether the
// index register is written at all.  DF comes on for a protected refill
// address.  With DF masked on "only this portion will be suppressed, the
// variable field length portion having been executed already" (Ref. Manual
// printed p.22; p.53 item 3): no value, count or refill change and no index
// indicators.  Until then the refill was made whatever the mask.
function Tuple2#(Bool, Word64) refillIndexPart(StretchStorage st, IndexWord px1, Word64 ind);
  WordAddr rf = zeroExtend(px1.refill);
  Bool stops = dfSuppresses(st, rf);
  return tuple2(!stops, dfSignal(st, rf, stops ? ind : setIndexResultIndicatorsF(ind, px1)));
endfunction

// >>> WHICH VFL AND CONNECTIVE OPERATIONS DF APPLIES TO: ONE PREDICATE,
// ASKED BY BOTH StretchIBox.prepareExec AND execute(), 2026-11-18. <<<
//
// Until this date the two disagreed.  prepareExec called EVERY
// non-immediate VflInt and connective operation "completes without
// fetch" under a masked-on DF, while execute() signalled and suppressed
// DF only for a seven-code list (L, LWF, +, K, LFT, LTRS, *+) and for
// C/CT.  So a protected `*` with DF's mask one was loaded with no
// operand address, and the E-box then read the protected word itself,
// multiplied by it and never set DF (found by reading the code;
// decks/cwf_df_fetch_type.strap confirmed it, measured before the fix).
//
// THE RULE IS PRINTED p.32's DEFINITION, NOT A LIST OF OPCODES.
// Reference Manual 22-6530-2 printed p.32 (PDF 35), read in the page
// image: "When an address alarm is caused by a data address used in a
// fetch-type operation, indicator DF is turned on ... A fetch-type
// operation is one in which the contents of an addressed storage
// location are read out for use but are not subject to change by the
// operation", and of DS: "A store-type operation is one in which the
// contents of an addressed storage location are subject to change."
// "Address monitoring for Data Fetch includes: 1. The effective address
// of all fetch-type operations with a direct address."  Printed p.45
// item 20 (PDF 48): "If the corresponding mask bit was one, the fetch
// did not take place, and the entire operation was suppressed."  So
// every VFL operation that reads an addressed storage field and leaves
// it alone is fetch-type, read off each operation's own page:
//
//   +, +MG       printed p.60 (PDF 63): "The addressed operand is
//                algebraically added to the [magnitude of the] contents
//                of the accumulator"
//   L, LWF       printed p.61 (PDF 64): "The numeric part of the
//                addressed operand is placed in the accumulator"
//   K, KF, KE, KFE, KR, KFR   printed pp.65-67 (PDF 68-70): "compared
//                with the addressed operand ... Neither operand is
//                changed by the operation"
//   *            printed p.68 (PDF 71): "the product of the addressed
//                operand and the accumulator field"
//   /            printed p.70 (PDF 73): "divided by the addressed
//                storage field"
//   LFT, *+, LTRS   in execute()'s fetch list before this change (their
//                pages were not re-read for it)
//   LCV, LTRCV   printed pp.72-73 (PDF 75-76): "the storage operand is
//                converted", "The addressed storage field is converted"
//
// STORE-TYPE, DS AND NEVER DF ON THE FIELD: ST, SRD, M+, M+MG, M+1 and
// connective CM -- the field is "subject to change".  Their arms read
// the word for the read-modify-write and signal DS at the write; the
// DF mask has nothing to say about them, so their level fetches the
// word whatever DF's mask is.  Perf. Char. Vol. 1 printed p.2-3 item 6
// (PDF 10), read in the page image: "All VFL stores are fetch-and-stores."
// Whether a PROTECTED store still fetches is not printed; CHOSEN to match
// what execute() does (it reads the word, then signals DS at the write).
// The shipped machine's NOOP tag on a DS alarm (spec_lookahead.md 2.7)
// may mean it skips that read; the read count cannot say which is right.
//
// NO STORAGE OPERAND AT ALL: CV (printed p.73) and DCV (printed p.74,
// PDF 77): "A field from the accumulator is converted".  Neither is
// monitored, and neither fetches (fetchesOperand).  p.74's programming
// note, read in the page image: "The effective address of the first
// half-word, the byte size field, and the length field are not normally
// used by either the CONVERT or the CONVERT DOUBLE operations and are
// ignored" -- so neither raises AD on its address either (vflIntOp's
// adSupp; DCV's exemption is new 2026-11-18 and NO DECK PINS IT).
//
// A CROSSING FIELD asks about both words (p.31: a field which straddles
// a boundary "always gives an address monitoring signal"); prepareExec
// used to ask about the first word only.
//
// KE, KFE AND KR WITH THEIR CONDITION FALSE are still fetch-type here
// (p.65: "the comparison is not performed"): p.32 classes the
// OPERATION, and nothing printed says such a KE does not address its
// field.  CHOSEN reading.
typedef enum { VflRefFetch, VflRefStore, VflRefNone } VflRef deriving (Bits, Eq, FShow);

// Every one of the twenty-four codes (strap/opcodes.py VFL_INT_CODES)
// named; an undecoded code is VflRefNone, so it is never monitored as a
// fetch by default -- decode refuses it before execute() sees it.
function VflRef vflRef(Bit#(6) code);
  case (code)
    6'b000001, 6'b100001,                      // +, +MG
    6'b000101, 6'b100101,                      // L, LWF
    6'b010001, 6'b110001, 6'b010011,           // K, KF, KE
    6'b110011, 6'b010101, 6'b110101,           // KFE, KR, KFR
    6'b011001, 6'b011101,                      // *, /
    6'b001011, 6'b111001, 6'b111101,           // LFT, *+, LTRS
    6'b000011, 6'b100011:                      // LCV, LTRCV
      return VflRefFetch;
    6'b001101, 6'b101101,                      // ST, SRD
    6'b001001, 6'b101001, 6'b101011:           // M+, M+MG, M+1
      return VflRefStore;
    6'b011011, 6'b111011:                      // CV, DCV
      return VflRefNone;
    default:
      return VflRefNone;
  endcase
endfunction

// >>> AND THE FLOATING-POINT OPERATIONS, 2026-11-18. <<<  The same
// printed p.32 (PDF 35) definitions, and printed p.51 item a (PDF 54)
// names the case outright: "In ADD TO MEMORY, when the operand in
// storage is protected, only indicator DS will be actuated.  Indicator
// DF will remain unchanged."  FP M+ (printed p.88, PDF 91): "The
// exponent and fraction of the sum replace bits 0-59 of the storage
// word"; M+MG (printed p.89, PDF 92): "Same operation as ADD TO MEMORY
// except ...", "the sum replaces the addressed storage operand".  So
// both are STORE-type although they read their word.  Every other FP
// operation that reads its word leaves it alone (fetch-type); ST, SRD,
// SLO and SRT store without reading; SHF and E+I address nothing
// (pp.101-102).  Until this, execute() signalled and suppressed DF for
// M+ and M+MG (`known && !isStoreClass`) and StretchIBox.prepareExec made
// EVERY FP code complete without fetch when dfSuppresses held.  Both now
// ask this one function (decks/fp_mplus_ds_not_df.strap).
function Bool fpFetchType(Bit#(7) c) =
     c == fpop_PLUS || c == fpop_PLUS_MG || c == fpop_L || c == fpop_LWF
  || c == fpop_K || c == fpop_KMG || c == fpop_KR || c == fpop_KMGR
  || c == fpop_STAR || c == fpop_D_STAR || c == fpop_LFT || c == fpop_STAR_PLUS
  || c == fpop_SLASH || c == fpop_D_SLASH || c == fpop_R_SLASH
  || c == fpop_E_PLUS || c == fpop_DL || c == fpop_DLWF
  || c == fpop_D_PLUS || c == fpop_D_PLUS_MG || c == fpop_F_PLUS;

// The connectives: CM replaces the storage field (store-type); C and CT
// read it and leave it alone (printed p.76: CT's result "is not placed
// anywhere"), so both are fetch-type.
function Bool connFetchType(Bit#(5) suffix) = (suffix != conn_CM);

// THE SHARED QUESTION.  `fetchType` is vflRef(code) == VflRefFetch or
// connFetchType(suffix); immediate addressing has no storage operand
// ("with a direct address", p.32).
function Bool vflDfApplies(Bool fetchType, Bool immediate) = fetchType && !immediate;

// Does DF's mask-dependent half suppress this field?  Both words of a
// crossing field.
function Bool fieldDfSuppresses(StretchStorage st, BitAddr ea, Bit#(7) len_) =
  dfSuppresses(st, baWord(ea))
  || (fieldCrosses(ea, len_) && dfSuppresses(st, baWord(ea) + 1));

// And its mask-independent half: the indicator, both words.
function Word64 fieldDfSignal(StretchStorage st, BitAddr ea, Bit#(7) len_, Word64 ind);
  Word64 r = dfSignal(st, baWord(ea), ind);
  if (fieldCrosses(ea, len_)) r = dfSignal(st, baWord(ea) + 1, r);
  return r;
endfunction

// IF, THE INSTRUCTION-FETCH ADDRESS ALARM (indicator 21), and so far
// only p.32's CLASS 2: "Address monitoring for Instruction Fetch
// includes... 2. The branch address of all successful branch
// operations."
//
// p.32: "When an address alarm is caused by the location of the
// instruction which is to be executed next, indicator IF is turned
// on... If the branch address of a successful branch operation is such
// that control would pass into a protected area, the entire branch
// operation, including any counting, bit changing, or index
// alteration, is suppressed.  The address boundaries are ignored if
// the mask bit is zero."
//
// THAT LAST SENTENCE IS AMBIGUOUS AND THE DECK SETTLES IT.  Read
// alone it could mean the indicator does not set at all when the mask
// bit is zero.  It does set: routine 1260 TEST 8C case 3 is titled
// "ENABLE MASK 0 FETCH OK IND ON NO INT" and its error text is
// "-INSTRUCT FETCH BELOW LB FAILS TO SET IF, NO INT, MASK 0,
// ENABLED." -- the deck ERRORS if IF fails to set with the mask at
// zero.  So the sentence attaches to the BRANCH SUPPRESSION just
// before it, not to the indicator, which also matches the general
// rule two paragraphs earlier: "if the mask bit is zero, the
// indicator is set, but the operation proceeds."  The suppression is
// the mask-dependent half and is NOT implemented; see protViolates.
//
// A TARGET BELOW 32 IS AD'S BUSINESS, NOT IF'S.  p.45 on indicator
// AD: "Branching to an address below 32 also actuates the indicator."
// And p.32: an address which actuates AD "cannot actuate any of the
// address alarm indicators."  So the `a >= 32` guard is not an
// optimisation of protViolates' carve-out -- it is a different rule,
// and without it a branch to the permanently protected words 1-3
// would raise IF where the machine raises AD.  (Until 2026-11-18 this
// model raised AD for such a branch nowhere, so it raised NEITHER; the
// branch arms now ask branchAddrInvalid, below, and set AD.)
function Bool ifViolates(StretchStorage st, WordAddr a) =
  (a >= 32) && protViolates(st, a);

function Word64 ifSignal(StretchStorage st, WordAddr a, Word64 ind) =
  ifViolates(st, a) ? setBit(ind, ind_IF, 1) : ind;

// >>> A BRANCH TARGET IS MONITORED IN THE ENABLE STATE THE BRANCH
// LEAVES, 2026-11-06. <<<  Reference Manual printed p.40: BRANCH
// ENABLED "enables the interruption mechanism, and then performs the
// same operation as BRANCH"; BRANCH DISABLED "disables the
// interruption mechanism, and then performs the same operation as
// BRANCH".  Monitoring is "ineffective" while disabled (printed p.32,
// PDF p.35), so for these two the target is judged AFTER the change.
// The model read the enable register BEFORE BE's own write landed, and
// MCP's IPL ends in exactly the case that tells them apart: printed
// p.34 line 44, "BE,32.0", run disabled, into word 32 -- which line
// 25 has just filled with the trap BD,SDISIC+.32 and p.36 lines 39-40
// fence with bounds 32-33.  Judged disabled, the branch went through,
// the trap ran, and MCP typed TYPE 16 ("a successful branch to
// location 32.0", C22-6678-1 printed p.54).  Judged enabled, the
// branch is suppressed (p.32) and IF interrupts, which is how MCP is
// entered: C22-6678-1's error 01 is "an IF interrupt, and the contents
// of the instruction counter -.32 is not a B,$MCP".
function Bool ifViolatesAfter(StretchStorage st, WordAddr a, Bool enabled) =
  (a >= 32) && protViolatesEn(st, a, enabled);

// >>> A BRANCH TO AN INVALID ADDRESS IS SUPPRESSED AND SETS AD,
// 2026-11-18. <<<  Reference Manual 22-6530-2, read in the page images:
//
//   printed p.21 (PDF 24): "When an effective word address is obtained
//   which does not correspond to a core storage location that is
//   physically available in a particular installation, indicator AD,
//   address invalid, is turned on.  An instruction with an invalid data
//   address is executed as a NO OPERATION instruction.  A branch
//   instruction with an invalid address is also executed as a NO
//   OPERATION."
//   printed p.39 (PDF 42): "The addresses between 0.0 and 31.32 are
//   invalid branching addresses.  All other available 19-bit addresses
//   are valid."
//   printed p.45 item 16 (PDF 48): "The affected instruction is executed
//   as a NO OPERATION.  Branching to an address below 32 also actuates
//   the indicator."
//   printed p.51 item c (PDF 54): "An effective branch address that is
//   both invalid and protected will cause only the actuation of
//   indicator AD.  Indicator IF will remain unchanged because an
//   instruction has not been fetched."
//   printed p.52 (PDF 55): AD is a Class S alert -- "the execution of an
//   instruction in progress will be suppressed" -- and "the suppression
//   of an instruction must necessarily exclude ... 1. The actuation of
//   those indicators, associated with the instruction, of Class S ...
//   4. The changing of the state of the interruption system which
//   occurred as specification of BRANCH ENABLED, BRANCH DISABLED, or
//   BRANCH ENABLED AND WAIT."
//
// So the TWO HALVES of "invalid" are this one predicate: a word below 32
// (p.39) or a word not installed (p.21).  Every branch arm asks it of
// the FINAL target (BR's is fall-through + displacement, p.40) and, if
// it holds, does nothing but set AD: no branch, no count or refill (CB,
// CBR), no indicator clear (the B..Z forms), no bit change (BB), no
// counter store (SIC).  BE/BD/BEW STILL change the enable state, by
// p.52 item 4 -- that is what "suppressed" excludes.
//
// ONLY A SUCCESSFUL BRANCH IS ASKED, and that is a reading, stated: p.21
// says "a branch instruction with an invalid address" without a
// condition.  p.45 says "BRANCHING to an address below 32", and p.52's
// worked example (SIC + CBR under EXECUTE) says the invalid SIC address
// and the protected branch address "are encountered because the
// condition for branching is met.  When, however, ... the condition for
// branching is not met, ... only indicator DF is actuated."  So an
// untaken conditional branch (and NOP) with an invalid address field
// runs as it always did -- counts, clears, changes its bit -- and sets
// no AD.  decks/branch_invalid_address.strap pins both sides.
//
// UNDER EXECUTE the same example has the subject's condition met
// actuate "EXE, AD, IF, and DF" together, so a subject branch whose
// target is invalid sets AD beside EXE (the arms' EXE paths below).
// (IF beside EXE, and DF, are the same example's: exeAlerts below, since
// 2026-12-24.)
//
// NOT HERE: EX/EXIC subject locations (p.50 lets EX's subject sit
// anywhere, EXIC's has its own 32 rule in its arm), and p.52's "third
// example", the instruction counter stepped past the end of storage,
// which is sequential fetch, not a branch -- unbuilt, docs/NEXT.md.
function Bool branchAddrInvalid(HWordAddr t) =
  (t[18:1] < 32) || !installed(t[18:1]);

// The target a taken BranchOutcome names: BR's is relative (p.40).
function HWordAddr branchTarget(BranchOutcome o, HWordAddr fallthrough) =
  o.relative ? (fallthrough + o.target) : o.target;

// >>> A SUBJECT INSTRUCTION'S SUCCESSFUL BRANCH: EXE AND EVERYTHING ELSE
// IT ENCOUNTERS, 2026-12-24 (fidelity_plan.md A13). <<<  Ref. Manual
// printed p.52 (PDF 55): "Since an instruction is fully interpreted before
// it can be suppressed, more than one alert of Class S can be caused by
// the instruction", and its example, SIC + CBR as the subject of EXECUTE
// with the condition met, the SIC address invalid, the branch and refill
// addresses protected and the count zero: "the entire subject instruction
// [is] suppressed and ... all the indicators EXE, AD, IF, and DF"
// actuated.  The branch address raises AD if invalid, else IF if
// protected, never both (printed p.51 item c, PDF 54).  It is judged in
// the enable state as it stands: a BE / BD subject's own change is one of
// the suppressed actions (printed p.49, PDF 52) -- INFERENCE, no page
// states the monitoring of a branch that EXE stopped.
function Word64 exeAlerts(StretchStorage st, HWordAddr target, Word64 ind);
  Word64 w = setBit(ind, ind_EXE, 1);
  return branchAddrInvalid(target) ? setBit(w, ind_AD, 1)
                                   : ifSignal(st, target[18:1], w);
endfunction

// >>> THE LOCATION OF A SUBJECT INSTRUCTION THAT CANNOT BE FETCHED,
// 2026-12-24 (A13). <<<  Asked by the EX and EXIC arms before the subject
// is read: Valid the indicators when the operation is suppressed there.
//   both protected and invalid  printed p.51 item d (PDF 54): "indicator
//     IF will be actuated.  Indicator AD will not be actuated ... unless
//     the IF mask bit is zero."
//   invalid only                AD (printed p.45 item 16; p.21).
//   protected, IF mask one      IF; "the fetch did not take place" and the
//     operation is suppressed (printed p.45 item 21).  EX ONLY: for EXIC
//     printed p.53 example 2 (PDF 56) has the pseudo-instruction counter
//     "already ... stepped", so its subject is fetched, the counter
//     stepped, and mkEBox.resume's `stop` ends it.
// An EXIC whose subject location is invalid leaves its pseudo-IC
// unstepped: INFERENCE from printed p.50 ("After the subject instruction
// has been fetched but prior to its execution, the pseudo-instruction
// counter is stepped"), the same as its below-32.00 case.  Below 32.00 an
// EX's subject is never monitored (printed p.50).
function Maybe#(Word64) subjectStops(StretchStorage st, HWordAddr sa, Bool exic, Word64 ind);
  WordAddr a = sa[18:1];
  // The subject's location is monitored even from the dispatch clock of a
  // first-level operation, disabled or not (p.50's first exception).
  Bool prot  = a >= 32 && protAreaEn(st, a, st.irqEnabled() || execOpExceptions);
  Bool ifOn  = maskedOn(st, ind_IF);
  Word64 wIF = setBit(ind, ind_IF, 1);
  if (!installed(a))
    return tagged Valid (prot ? (ifOn ? wIF : setBit(wIF, ind_AD, 1))
                              : setBit(ind, ind_AD, 1));
  else if (prot && ifOn && !exic) return tagged Valid wIF;
  else return tagged Invalid;
endfunction

// A taken branch whose final target is invalid.
function Bool branchAdSuppressed(BranchOutcome o, HWordAddr fallthrough) =
  o.taken && branchAddrInvalid(branchTarget(o, fallthrough));

// THE ARITHMETIC RESULT INDICATORS OF AN INTEGER OPERATION, BOTH RADICES
// (one function since 2026-11-16).  Reference Manual printed p.47 (PDF
// 50), read in the page image, defines them once for every
// non-comparative arithmetic operation:
//
//   "56. Result Less than Zero (RLZ).  The result of the integer or
//    floating-point arithmetic operation just executed was non-zero and
//    negative."
//   "57. Result Zero (RZ).  The result ... was zero."
//   "58. Result Greater than Zero (RGZ).  ... was non-zero and positive"
//   "59. Result Negative (RN).  The result of the non-comparative
//    arithmetic operation just executed was negative WHETHER ZERO OR
//    NOT.  This indicator is turned off by a non-comparative arithmetic
//    operation whose result is positive, whether zero or not"
//
// So RN is the sign bit.  printed p.60 (PDF 63), ADD's example 4, shows it
// -- "4. ADD, L (532+) offset 8 bits ... 00000-  Result zero  Result
// negative" -- and p.60 fixes when a zero is negative: "On any operation
// in which the result in the accumulator is all zero, the sign remains as
// it was before the operation began."  The decimal arms had this since
// G2.3 stage 1 as `setResultIndicatorsDec`; the BINARY arms turned RN off
// for every zero, which p.47 does not allow -- found by the decimal work,
// recorded in docs/NEXT.md, and changed here with the two folded into one
// (decks/vfl_binary_add_indicators.strap B1, B3, B4, B9).
// setResultIndicatorsFp above already read RN as the sign.
function Word64 setResultIndicatorsF(Word64 ind, SM128 v);
  Bool z = (v.mag == 0);
  Word64 i1 = setBit(ind, ind_RLZ, pack(v.sign == 1 && !z));
  Word64 i2 = setBit(i1,  ind_RZ,  pack(z));
  Word64 i3 = setBit(i2,  ind_RGZ, pack(v.sign == 0 && !z));
  return setBit(i3, ind_RN, v.sign);
endfunction

// >>> A REFILL STILL TO COME HOLDS THE OPERATION, 2026-11-16. <<<
// Reference Manual printed pp.21-22, Progressive Indexing: "An operation
// in which progressive indexing is specified is executed in two parts.
// The variable field length part of the operation is prepared and then
// the index modification portion of the operation is performed."  The
// VFL part happens ONCE.  In this model an arm that writes the
// accumulator (or the factor or transit register) commits that write on
// the execute() run that makes it, and a progressive operation whose
// index must be refilled then bails from the shared trailing block for
// the refill word and is run AGAIN -- so before this guard binary +,
// +MG, *, *+, / and C0110 applied themselves twice, reading their own
// first result as the accumulator operand (decks/
// vfl_progressive_refill_once.strap, measured: 5+3 gave 11, 100/7 gave
// 2).  Every arm that reaches the shared trailing block now does nothing
// while this is true; the trailing block asks for the refill word (the
// third word, after a crossing field's two).  The
// decimal arms had this test already, written out in place; it is
// shared now.
//
// (Until 2026-11-17 this was also true whenever readsUsed was 2 -- a
// crossing field -- and the trailing block then refused the operation:
// the prefetch held two words.  It holds three now (NPrefetch), so a
// crossing field's refill word is the third.)
//
// A refill that DF, masked on, suppresses is never asked for, so nothing
// waits for it: "the variable field length portion having been executed
// already" (Ref. Manual printed p.22).  Until 2026-12-26 this still said
// true, and L(V+ICR) with its refill word protected loaded nothing
// (decks/mvm_lve_refill_df.strap, measured).
function Bool vflRefillOutstanding(StretchStorage st, IndexWord px1, Bool needsRefill,
                                   Bit#(2) prefetchCount, Bit#(2) readsUsed) =
  needsRefill && !dfSuppresses(st, zeroExtend(px1.refill)) && prefetchCount < readsUsed + 1;

// Data flags, printed p.59: "set according to the data flag bits, if any,
// of the storage operand", and off if none were obtained from storage.
function Word64 setDataFlagsF(Word64 ind, Bit#(3) f);
  Word64 i1 = setBit(ind, ind_TF, f[2]);
  Word64 i2 = setBit(i1,  ind_UF, f[1]);
  return setBit(i2, ind_VF, f[0]);
endfunction

function Word64 setAccCmpIndicatorsF(Word64 ind, Cmp3 c);
  Word64 i1 = setBit(ind, ind_AL, pack(c == CmpLow));
  Word64 i2 = setBit(i1,  ind_AE, pack(c == CmpEqual));
  Word64 i3 = setBit(i2,  ind_AH, pack(c == CmpHigh));
  return i3;
endfunction

function Word64 setIndexResultIndicatorsF(Word64 ind, IndexWord x);
  Bool z = (x.addr == 0);
  Word64 i1 = setBit(ind, ind_XF,   x.flag);
  Word64 i2 = setBit(i1,  ind_XCZ,  pack(x.count == 0));
  Word64 i3 = setBit(i2,  ind_XVLZ, pack(x.sign == 1 && !z));
  Word64 i4 = setBit(i3,  ind_XVZ,  pack(z));
  Word64 i5 = setBit(i4,  ind_XVGZ, pack(x.sign == 0 && !z));
  return i5;
endfunction

// The compare operations set the index FLAG as well as the three
// comparison indicators -- Ref. Manual p.24 for KV and KC ("The
// index-flag and index-comparison indicators are set in each of the last
// two operations; the index result indicators are not set in these
// operations") and p.25 for KVI, KVNI and KCI in the same words.  This
// helper used to set only XL/XE/XH, so all five compares left XF stale.
// NOW PINNED by decks/cmp_sets_index_flag.strap -- it was not
// when the fix landed, and mutation_score.py's cmp-leaves-flag survived
// the whole suite until that program was written.
function Word64 setIndexCmpIndicatorsF(Word64 ind, IndexWord x, Cmp3 c);
  Word64 i0 = setBit(ind, ind_XF, x.flag);
  Word64 i1 = setBit(i0,  ind_XL, pack(c == CmpLow));
  Word64 i2 = setBit(i1,  ind_XE, pack(c == CmpEqual));
  Word64 i3 = setBit(i2,  ind_XH, pack(c == CmpHigh));
  return i3;
endfunction

// Connectives (p.76 "Connectives", Figure 20): unlike RLZ/RZ/RGZ/RN for
// arithmetic results (setResultIndicatorsF), a connective's result has
// no sign -- it's a raw bit pattern, not a signed magnitude. p.77:
// "Result Greater than Zero (RGZ): turned on if the result field
// contains any one-bit. Result Less than Zero (RLZ); Result Negative
// (RN): turned off by the connective operations." Result Zero (RZ) is
// the complement of RGZ here (all-zero vs. any-one-bit); To-Memory
// Operation (MOP) is on for CONNECT TO MEMORY, off for CONNECT/CONNECT
// FOR TEST. The left-zeros/all-ones counts (word 7) this same section
// describes are NOT implemented -- see bsv/README.md "Scope".
function Word64 setConnectiveIndicatorsF(Word64 ind, Bool isMOP, Bool resultZero);
  Word64 i1 = setBit(ind, ind_MOP, pack(isMOP));
  Word64 i2 = setBit(i1,  ind_RLZ, 0);
  Word64 i3 = setBit(i2,  ind_RN,  0);
  Word64 i4 = setBit(i3,  ind_RGZ, pack(!resultZero));
  Word64 i5 = setBit(i4,  ind_RZ,  pack(resultZero));
  return i5;
endfunction

// The sixteen connectives (p.76 Figure 20): result bit i = f(m_i, a_i)
// where f is chosen by `conn`'s 4 bits, one per (m,a) combination --
// conn[3]=result for (m=0,a=0), conn[2]=(0,1), conn[1]=(1,0),
// conn[0]=(1,1) (matches Figure 20's own bit order exactly, e.g.
// conn=4'b0110 gives (notM&a)|(m&notA) = m XOR a = "m (+) a", listed
// there as connective 6). A minterm-sum over the whole word at once,
// relying on the caller (readField/the accumulator-field mask) to have
// already zeroed every bit outside the real field -- so bits beyond
// the field's length don't need separate masking here.
//
// WIDENED TO 128 BITS, 2026-10-19, because printed p.75's byte
// expansion makes the operands wider than the storage field: a
// 21-bit field at byte size 3 is seven EIGHT-bit bytes, 56 bits of
// accumulator (StretchVFL's connExpand).  The caller masks both
// operands with connExpand's participation mask, so this still needs
// no masking of its own.
function Bit#(128) applyConnective(Bit#(4) conn, Bit#(128) m, Bit#(128) a);
  Bit#(128) notM = ~m;
  Bit#(128) notA = ~a;
  Bit#(128) r = 0;
  if (conn[3] == 1) r = r | (notM & notA);
  if (conn[2] == 1) r = r | (notM & a);
  if (conn[1] == 1) r = r | (m & notA);
  if (conn[0] == 1) r = r | (m & a);
  return r;
endfunction

// Immediate operand per p.~90 "Immediate Addressing": the instruction's
// 24-bit address field supplies the *leftmost* len_ bits of the
// operand, zero-filled on the right if len_ > 24.
// -------------------------------------------------------------------
// PROGRESSIVE-INDEX BOOKKEEPING, p.21 "Progressive Indexing". After
// the effective address is taken from the index register's own value
// field, the instruction's address part -- reused as a plain positive
// increment, not an address -- is added (P 1-3) or subtracted (P 5-7)
// back into that value field; the count field goes down for every P
// but 1 and 5; and P 3/7 refill when that count reaches zero.
//
// Computed from Reg-only state (the index register and the
// instruction's own fields) with no BRAM dependency at all, so an arm
// that also writes storage -- VFL ST/M+, connective CM -- can learn
// BEFORE it acts whether a refill read will also be needed, and defer
// its write rather than issue a write and a refill's readWordReq in
// the same execute() call (see vflWriteArmHandled).
//
// VflInt and Connective carried character-identical copies of this,
// differing only in which arm's `a` they read -- which is the same
// VflAddr type in both. Both call here now.
// -------------------------------------------------------------------
function Tuple2#(IndexWord, Bool) progressiveIndex(VflAddr a, IndexWord x);
  Bool sub = (a.p >= 5);
  SM128 val = SM128{sign: x.sign, mag: zeroExtend(x.addr)};
  SM128 inc = SM128{sign: (sub ? 1 : 0), mag: zeroExtend(a.addr)};
  SM128 sum = smAdd(val, inc);
  IndexWord px = IndexWord{addr: truncate(sum.mag), sign: sum.sign,
                           flag: x.flag, spare: x.spare, count: x.count, refill: x.refill};
  Bit#(3) low = a.p - (sub ? 4 : 0);
  if (low != 1) px.count = px.count - 1;
  Bool progressive = (a.p != 0 && a.p != 4);
  return tuple2(px, progressive && (low == 3 && px.count == 0));
endfunction

function Bit#(64) immediateOperand(Bit#(24) addr, Bit#(7) len_);
  if (len_ <= 24) begin
    Bit#(7) sh = 24 - len_;
    return zeroExtend(addr >> sh);
  end else begin
    Bit#(7) sh = len_ - 24;
    Bit#(64) wide = zeroExtend(addr);
    return wide << sh;
  end
endfunction

// maybeRefill and progressiveIncrement (conditional index-refill
// logic, Reference Manual p.21-22) were removed once every caller had
// migrated to the prefetch/bail-out mechanism, each inlining this same
// "add/subtract, count down, refill on count zero" logic directly at
// its own call site (VflInt and Connective's shared progressive-
// indexing post-blocks; ImmIndex's V+ICR/V-ICR; CountBranch;
// DirIndex's V+/V+C/V+CR) rather than sharing a function -- the
// prefetch/needsRead state these bail-outs read and write is local to
// execute()'s own body, so a shared helper would need the same
// parameters threaded through it anyway. See
// docs/phase2_arm_inventory.md step 9 and git history for what these
// two looked like before removal.

// ---------------------------------------------------------------------
// Top-level execute: consumes one decoded instruction, performs its
// side effects on `st`, and returns the next instruction counter
// (half-word address). `pc` is the address of the instruction just
// fetched; `len` says whether it was one or two half-words.
// ---------------------------------------------------------------------

// Returns (next PC, an optional pending index-register write for
// progressive indexing, an optional started-but-not-yet-drained
// input-output word transfer, an optional BRAM-eligible read this
// call couldn't complete without). See the VflInt case below for why
// the index write is *returned* rather than performed here (and
// StretchCore.step for where it's actually realized); the IoOp case
// below explains the analogous reason for the transfer descriptor.
//
// `prefetch`/`prefetchCount`: the per-case-arm staging mechanism for
// the BRAM storage migration (docs/phase2_arm_inventory.md). An arm
// that needs a BRAM-eligible read checks `prefetchCount` FIRST, before
// doing anything else: if the value it needs isn't available yet, it
// sets the 4th return element (`needsRead`) to that address and does
// NOTHING further -- no writes, no `ind`/`next`/`doIdxWrite`/
// `vflPending`/`ioStart` mutation -- so the shared bail-out check at
// the very end of this function (right before the final commit) can
// safely return every output at its function-ENTRY value. This is
// what makes calling `execute()` more than once for the same
// instruction safe (unlike the rejected "call execute() twice"
// shortcut, which would have re-fired every write on a second call):
// the FIRST call, when it bails, performs literally zero side effects,
// so there's nothing to double-fire. StretchCore's run latch drives this:
// call with `prefetchCount=0`; on `needsRead=Valid(a)`, issue
// `st.readWordReq(a)`, park (remembering `pc`/`len`/`di`), and on the
// next call pass a `prefetch` with one more slot filled and
// `prefetchCount` incremented. Bound at 2 slots -- the confirmed
// worst case for any arm converted so far (a crossing field's `w0`/
// `w0+1`, or one field read plus one progressive-indexing refill read)
// -- NOT a general bound for every arm this project might ever
// convert; a THIRD simultaneous read (e.g. a crossing field combined
// with a refill in the SAME arm) is a known, not-yet-encountered gap,
// flagged here rather than silently mishandled should it arise.
// ---------------------------------------------------------------------
// The floating-point operations that read NO storage operand: ST, SRT,
// SRD, SLO, SHF and E+I.  execute()'s Fp arm already drew this seam for
// itself -- these are the ones handled BEFORE the prefetch requirement,
// precisely because none of them fetches an operand -- so lifting them
// out is a move, not a redesign.
//
// The only state crossing the boundary is the indicator word, in and
// out; everything else the group does is a write through `st`.  That is
// what made this the right first cut of a 2,270-line function: ten
// values in, one out, and no participation in needsRead, the deferred
// index write, or the I/O start.  The one-write-per-instruction rule
// for `indicators` (see this file's header) is untouched -- `ind` is
// still a value threaded to a single commit in the caller.
//
// The Fp payload is an anonymous struct inside DecodedInstr, so the two
// sign-modifier bits are passed as themselves rather than as `fp`.
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------
// THE FLOATING-POINT COMMIT RECORD -- step 2's first family.
//
// docs/ebox_roadmap.md step 2: "arithmetic should not mutate global
// architectural state halfway through its own calculation."  The
// measurement that picked this family: of the 88 direct architectural
// writes left in this file, 44 are floating point and every one of
// them is a writeWord.  fpStoreClass is the first 10.
//
// WHAT THE RECORD BUYS, and it is not tidiness: fpStoreClass is now a
// PURE FUNCTION.  It had exactly two kinds of `st` use -- ten
// writeWord and four readAccRight -- plus four protViolates(st, ea).
// The reads became one parameter each, so the function no longer
// mentions `st` at all and can be exercised without instantiating
// storage.  That is the property step 2 is actually for.
//
// HOISTING THE READ IS SAFE, AND IT HAD TO BE CHECKED RATHER THAN
// ASSUMED.  st.readAccRight() moved from four points inside the arms
// to one unconditional call at the single call site.  A value method
// returns the register as of the START of the clock and writeWord
// lands at the end of it, so every arm saw the pre-write value before
// and sees the same pre-write value now.  What did change: the read is
// unconditional where it used to sit inside arms that may not be
// taken, which is a new combinational read in the schedule.  Measured
// -- elaborating mkStretchCore before and after gives 133 warnings
// each, differing only in which struct a (G0024) *unfolding progress*
// message happened to name at the 300,000-step mark, and neither build
// reaches the next report at 400,000.
//
// WHAT THE SUITE CAN AND CANNOT WITNESS.  A clean 518-section run shows
// NO SECTION REGRESSED.  It does not by itself show byte-identity,
// because run() echoes only each section's last twenty lines plus its
// FAIL lines -- the same blind spot that hid ten probe failures on
// 2026-10-27.  The byte-identical evidence is narrower on purpose: the
// floating-point sections' FULL output, captured before and after this
// change and diffed.
//
// AND commitFp'S OWN MAPPING IS NOT PINNED BY StretchFpCommitTest.
// That file checks which fields an arm fills; it cannot check that
// commitFp sends accLeft to word 8 rather than to word 9, because
// doing so needs storage -- which is the very thing it refuses to
// instantiate.  The mapping's oracle is the printed F212/F213/F219
// decks, and the measurement that keeps that from being an assumption
// is an injection which swaps two writes inside commitFp and requires
// a named FP section to fail.
//
// FOUR FIELDS, NOT SIX.  The family's other half (fpArithClass) also
// writes addrFactor, addrRemainder and calls setLeftZerosCount; those
// fields are NOT declared here.  A field nothing sets is a field no
// injection can catch, so each one arrives with the arm that fills it.
//
// THE ARMS CANNOT ALIAS, which is why committing at the end is safe.
// fpStoreClass's six arms are mutually exclusive, and each one either
// writes the computed address `ea` (ST, SRT, SRD, SLO) or the
// accumulator trio (SHF, E+I) -- never both.  So no two fields can
// name the same word and the commit order cannot matter.  ONE
// EXCEPTION, AND IT IS HANDLED BEFORE THE COMMIT: `ea` may be 8, the
// accumulator's left half.  fpStoreToLoc8 (below) turns such a store
// into accLeft/accSign fields first (Reference Manual printed p.80), so
// commitFp still never writes a word twice.
//
// SUPPRESSION DID NOT MOVE.  All four `ea` writes were the `else` of
// the DS protection test (see protViolates and the p.31-32 discussion
// above).  They still are: `store` is Valid only where that predicate
// already permitted the write, so a suppressed store stays suppressed
// and DS is still set by the same line.  Relocating that decision is
// separate work with its own suite run.
// ---------------------------------------------------------------------
typedef struct {
  Maybe#(Word64) accLeft;                    // word 8
  Maybe#(Word64) accRight;                   // word 9
  Maybe#(Word64) accSign;                    // word 10
  Maybe#(Word64) factor;                     // word 14
  Maybe#(Word64) remainder;
  Maybe#(Bit#(7)) leftZerosCount;            // st.setLeftZerosCount
  Maybe#(Tuple2#(WordAddr, Word64)) store;   // the computed-address store
  // NOT A WRITE: A REQUEST.  The three divide arms (/, R/, D/) of
  // fpArithClass report here the dividend and divisor fractions they
  // need divided; commitFp ignores it.  execute() sends it to the
  // divide box (ExecDispatch's NeedBox) when it has no answer yet, and
  // on the re-run hands the answer in as fpArithClass's `divQR` --
  // the request is then still reported, and simply not acted on.
  // Invalid for every other opcode and for a zero divisor, which is
  // p.93's "further processing of the division is suspended" as
  // structure: nothing is sent.
  Maybe#(DivReq) divReq;
  // NOT A WRITE EITHER: the floating-point box's request (2026-11-19,
  // plan §1c step 5f), exactly as divReq is the divider's.  `*`, `D*`
  // and `*+` report here the multiply they need (mkFpBox,
  // StretchPAU.bsv), and since stage 2 `+`, `+MG`, `M+`, `M+MG`, `D+`,
  // `D+MG` and `F+` the add datapath they need (none when the
  // preparation answers by itself: flagged operands, an exponent
  // difference over 95); execute() bails on it with NeedBox when it has no
  // answer, and on the re-run hands the answer in as fpArithClass's
  // `fpAns`.  commitFp ignores it.
  Maybe#(FpReq) fpReq;
} FpCommit deriving (Bits, Eq, FShow);

// THE FLOATING-POINT VIEW OF LOCATION 8, both directions (Reference
// Manual printed p.80, quoted at fpArithClass; "This rule applies to
// operations of both fetch and store type").  A floating-point word
// at address 8 is accumulator bits 0-59 followed by sign byte bits
// 4-7.  The sign byte is IBM bits 0-7 of word 10, model bits 63:56,
// so its bits 4-7 are model bits 59:56.
function Word64 fpLoc8Operand(WordAddr ea, Word64 w, Word64 accS) =
  (ea == addrAccLeft) ? {w[63:4], accS[59:56]} : w;

// THE STORE SIDE.  A floating-point store whose effective address is 8
// puts the stored word's bits 0-59 into accumulator bits 0-59 and its
// bits 60-63 (sign and flags) into sign byte bits 4-7; accumulator bits
// 60-63 "remain unchanged" (p.80: "For all floating-point
// single-precision operations, they remain unchanged"), and so do the
// sign byte's zone bits 0-3.  p.96's "unless used as the effective
// address" (SRD) is this case.  Settled from p.80, 2026-11-16: such a
// store DOES set $SB.
//
// A pure rewrite of the commit record, so the accumulator and sign
// byte each still take ONE write (writeAccFlags' note on why that
// matters).  Where an arm also fills accLeft/accSign (none does today
// together with a store; fpStoreClass's arms never do both), the store
// lands on top of those values -- it is the instruction's last word.
function FpCommit fpStoreToLoc8(FpCommit f, Word64 accL, Word64 accS);
  FpCommit r = f;
  if (f.store matches tagged Valid .t &&& tpl_1(t) == addrAccLeft) begin
    Word64 v  = tpl_2(t);
    Word64 l0 = fromMaybe(accL, f.accLeft);
    Word64 s0 = fromMaybe(accS, f.accSign);
    r.accLeft = tagged Valid ({v[63:4], l0[3:0]});
    r.accSign = tagged Valid ({s0[63:60], v[3:0], s0[55:0]});
    r.store   = tagged Invalid;
  end
  return r;
endfunction

function Action commitFp(StretchStorage st, FpCommit fpc);
  action
    if (fpc.accLeft  matches tagged Valid .v) st.writeWord(addrAccLeft, v);
    if (fpc.accRight matches tagged Valid .v) st.writeWord(addrAccRight, v);
    if (fpc.accSign  matches tagged Valid .v) st.writeWord(addrAccSignByte, v);
    if (fpc.factor   matches tagged Valid .v) st.writeWord(addrFactor, v);
    if (fpc.remainder matches tagged Valid .v) st.writeWord(addrRemainder, v);
    if (fpc.leftZerosCount matches tagged Valid .v) st.setLeftZerosCount(v);
    if (fpc.store    matches tagged Valid .t) st.writeWord(tpl_1(t), tpl_2(t));
  endaction
endfunction


function Tuple2#(Word64, FpCommit)
    fpStoreClass(Bit#(7) c, Bit#(1) absSign, Bit#(1) invSign,
                 WordAddr ea, FpNum acc, Word64 accL,
                 Word64 accS, Word64 accR0, Bool normalized, Bool noisy,
                 Bool protViol, Word64 ind0);
    Word64 ind = ind0;
    FpCommit fpc = FpCommit { accLeft: tagged Invalid,
                              accRight: tagged Invalid,
                              accSign: tagged Invalid,
                              factor: tagged Invalid,
                              remainder: tagged Invalid,
                              leftZerosCount: tagged Invalid,
                              store: tagged Invalid,
                              divReq: tagged Invalid,
                              fpReq: tagged Invalid };
    Bool isST   = (c == fpop_ST);
    Bool isSRD  = (c == fpop_SRD);
    Bool isSLO  = (c == fpop_SLO);
    Bool isSHF  = (c == fpop_SHF);
    Bool isEplI = (c == fpop_E_PLUS_I);
    if (isST) begin
      FpNum v = fpApplySignMods(acc, absSign, invSign);
      // STORE NORMALIZES.  p.90, verbatim: "When normalized
      // operation is specified, the 48-bit operand fraction in the
      // accumulator is normalized before being placed in storage.
      // If the noisy mode is also specified, ones enter the
      // low-order fraction bit positions as they are shifted left
      // on normalization.  Normalization is suppressed when the 48
      // fraction bits are zero."  And on the next paragraph: "When
      // the exponent flag is 1, in the accumulator operand,
      // normalization, if specified, is suppressed... Thus, for
      // values with initially flagged exponent, the value in
      // storage is the same value as appears in the accumulator."
      //
      // This arm applied the sign modifiers and wrote, with no
      // normalization at all.  jb_af1c F219G catches it: ST(N) of
      // FPK77, fraction 000000000007, must store FK122's
      // ffffffffffff at -43.  Forty-eight bits, not ninety-six, for
      // the same reason LOAD is -- there is no 96-bit intermediate
      // here for noisy ones to fall into.
      Bool gen = False;
      if (normalized && v.ef == 0 && v.frac != 0) begin
        let {f48, adj} = fpNormalize48(v.frac, True, noisy);
        let {vn, g} = fpMakeExp(signExtend(fpExp(v)) + adj, f48, v.sign, v.flags);
        v = vn; gen = g;
      end
      if (protViol) ind = setBit(ind, ind_DS, 1);
      else fpc.store = tagged Valid tuple2(ea, fpToWord(v));
      ind = setBit(ind, ind_MOP, 1);
      ind = setResultIndicatorsFp(ind, v);
      // "If an EF of 1 is generated during normalization, the
      // exponent range indicator XPU is turned on."
      ind = setRangeIndicators(ind, fpRangeBits(v, gen, !gen && v.ef == 1));
    end else if (c == fpop_SRT) begin // SRT (STORE ROOT, pp.93, 95)
      // A store, so like ST it needs no operand fetch and is
      // handled before the prefetch requirement below.
      FpSqrtResult r = fpSqrt(acc, absSign, invSign, normalized);
      // "As with other store operations, the accumulator flag bits,
      // sign byte register bits 5-7, are placed in the flag bit
      // positions, bits 61-63 of the addressed storage location."
      if (protViol) ind = setBit(ind, ind_DS, 1);
      else fpc.store = tagged Valid tuple2(ea, { r.res.ef, r.res.em, r.res.es,
                                                 r.res.frac, r.res.sign,
                                                 sbFlags(accS) });
      // "The entire accumulator and its sign byte remain unchanged."
      ind = setBit(ind, ind_MOP, 1);
      ind = setResultIndicatorsFp(ind, r.res);
      ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
      if (r.ir) ind = setBit(ind, ind_IR, 1);
      ind = setBit(ind, ind_ZM, 0);
    end else if (isSRD) begin
      // STORE ROUNDED (p.96). "The contents of the accumulator
      // after rounding are placed in the location specified by the
      // effective address." Rounding adds one to the accumulator
      // fraction AT BIT POSITION 60, which in the 96-bit IBM 12-107
      // fraction is frac[47] (IBM bit n is frac[107-n]); that gives
      // a 96-bit sum and a possible overflow bit, and "the 48
      // low-order bits are discarded" -- the kept half is IBM 12-59,
      // sum[95:48], which is exactly the fraction fpdFromWord puts
      // a single-precision word into.
      //
      // Nothing here writes the accumulator: "the entire accumulator
      // and its sign byte register remain unchanged throughout the
      // operation unless used as the effective address."
      Word64 accR = accR0;
      FpDouble da = fpdFromAcc(accL, accR, accS);
      Bit#(97) sum  = {1'b0, da.frac} + (97'b1 << 47);
      Bit#(1)  ovf  = sum[96];
      Bit#(48) hi48 = sum[95:48];
      // "The sign of the accumulator, as changed by the sign
      // modifiers, is placed in storage bit 60. The accumulator flag
      // bits are placed in storage bits 61-63."
      Bit#(1) msign = fpApplySignMods(acc, absSign, invSign).sign;
      FpNum out; Bool lc = False; Bool gen = False;
      if (da.ef == 1) begin
        // "If the value of the operand lies in the XFP or XFN range,
        // the rounding process is performed, but the exponent is not
        // changed. Normalization, if specified, is suppressed. If,
        // as a result of rounding, the fraction has an overflow bit
        // set, the overflow bit is lost."
        out = FpNum { ef: da.ef, em: da.em, es: da.es, frac: hi48,
                      sign: msign, flags: da.flags };
        lc = (ovf == 1) && !normalized;
      end else begin
        // Unnormalized: "the 48 high-order bits of the sum are placed
        // in storage bits 12-59. The overflow bit does not enter
        // storage but sets the lost carry indicator (LC) on."
        // Normalized: "the 48-bit sum is then normalized... Low-order
        // zeros are always supplied in the case of the left shift.
        // Noisy mode does not affect this operation" -- hence the
        // False for noisy whatever NM says. Feeding the 48-bit sum
        // as {hi48, 48'd0} makes fpNormalize96Wide's left shift a
        // zero-filled 48-bit shift and its overflow case the same
        // right-shift-one; its lostCarry is already "ovf and not
        // normalized", which is the rule both paragraphs describe.
        let {w96, adj, l} = fpNormalize96Wide(ovf, {hi48, 48'd0}, normalized, False);
        let {o, g} = fpMakeExp(signExtend(fpExp(fpdHead(da))) + adj,
                               w96[95:48], msign, da.flags);
        out = o; gen = g; lc = l;
      end
      if (protViol) ind = setBit(ind, ind_DS, 1);
      else fpc.store = tagged Valid tuple2(ea, fpToWord(out));
      // "These indicators are set as in ADD TO MEMORY": MOP, the
      // arithmetic result four, LC, the exponent range five, ZM.
      ind = setBit(ind, ind_MOP, 1);
      ind = setResultIndicatorsFp(ind, out);
      if (lc) ind = setBit(ind, ind_LC, 1);
      ind = setRangeIndicators(ind, fpRangeBits(out, gen, da.ef == 1));
      ind = setBit(ind, ind_ZM, 0);
    end else if (isSLO) begin
      // STORE LOW ORDER (p.97). "The low-order part of a
      // double-length accumulator fraction with appropriate
      // exponent is placed in the location specified by the
      // effective address." The fraction is accumulator bits
      // 60-107 -- frac[47:0] of the 96-bit IBM 12-107 fraction --
      // and "the exponent is obtained by subtracting 48 from the
      // exponent in bits 0-11 of the accumulator".
      //
      // As with SRD, nothing here writes the accumulator: "the
      // entire accumulator and sign byte register remain unchanged
      // throughout the operation unless used as the effective
      // address."
      Word64 accR = accR0;
      FpDouble da = fpdFromAcc(accL, accR, accS);
      Bit#(48) lo48 = da.frac[47:0];
      // "The accumulator sign, as modified by the sign modifiers,
      // and the accumulator flag bits, sign byte register bit
      // positions 4-7, are placed in bits 60-63 of the storage
      // word."
      Bit#(1) msign = fpApplySignMods(acc, absSign, invSign).sign;
      FpNum out; Bool gen = False;
      if (da.ef == 1) begin
        // "When the exponent, accumulator bit positions 0-11, is
        // flagged, the same exponent is set with the low-order
        // fraction when stored. The indicator settings are for
        // propagated flags. For this case normalization, if
        // specified, is suppressed."
        out = FpNum { ef: da.ef, em: da.em, es: da.es, frac: lo48,
                      sign: msign, flags: da.flags };
      end else begin
        // Unnormalized: "the low-order exponent and fraction remain
        // unchanged". Normalized: shifted left until a one is
        // leftmost, with noisy mode entering ONES from the right --
        // fpNormalize48, not fpNormalize96Wide, because SLO has no
        // low half for the latter's fill to land in.
        //
        // The -48 can underflow into a GENERATED flag, and p.97 is
        // explicit that this case differs from the propagated one:
        // "normalization, if specified, in this case does occur".
        // That is why the shift happens BEFORE fpMakeExp decides
        // whether a flag was generated, rather than being
        // suppressed by it.
        let {f48, adj} = fpNormalize48(lo48, normalized, noisy);
        let {o, g} = fpMakeExp(signExtend(fpExp(fpdHead(da))) - 48 + adj,
                               f48, msign, da.flags);
        out = o; gen = g;
      end
      if (protViol) ind = setBit(ind, ind_DS, 1);
      else fpc.store = tagged Valid tuple2(ea, fpToWord(out));
      // "The above indicators are set as in STORE": MOP, the
      // arithmetic result four, the exponent range four, ZM. Note
      // p.97 lists no LOST CARRY for SLO -- there is no carry out
      // of a shift -- unlike SRD.
      ind = setBit(ind, ind_MOP, 1);
      ind = setResultIndicatorsFp(ind, out);
      ind = setRangeIndicators(ind, fpRangeBits(out, gen, da.ef == 1));
      ind = setBit(ind, ind_ZM, 0);
    end else if (isSHF) begin
      // Shift Fraction (p.102): shift the accumulator fraction in
      // the direction and amount given by effective-address bits
      // 0-11 -- amount in bits 0-10 (ea[17:7]), direction in bit 11
      // (ea[6]), 0 left and 1 right -- with that direction bit read
      // as the SIGN of the shift and so "subject to modification by
      // the sign modifiers". Bits to the right of the effective
      // address (ea[5:0]) are ignored; jb_af1c F212A25 patches them
      // to ones with a CM1111 and demands the shift is unaffected.
      //
      // "Only accumulator bits 12-107 participate in the shifting;
      // all other accumulator bits remain unchanged" -- so this is
      // a 96-BIT shift across BOTH accumulator halves, not the
      // 48-bit one this arm used to do. The old version read and
      // wrote only accLeft, which left the low half untouched and
      // could never set LC from a bit that started there; jb_af1c
      // F212A12 (SHFL 107 with the low half loaded from FPK34,
      // demanding a zero result and LC ON via BZLC) is the row
      // that catches it. The exponent is not changed by this
      // operation, and neither is the sign byte.
      Word64 accRs = accR0;
      FpDouble ds = fpdFromAcc(accL, accRs, accS);
      Bit#(11) amt = ea[17:7];
      Bit#(1) dir = ea[6];
      if (absSign == 1) dir = 0;
      if (invSign == 1) dir = ~dir;
      // A shift of 96 or more clears the fraction either way, and
      // capping here keeps the "what fell off the top" expression
      // below from underflowing 96 - amt. amt is 11 bits, so 107
      // (F212A12/A24) and anything up to 2047 land in this case.
      Bit#(11) sh = (amt > 96) ? 96 : amt;
      FpDouble v = ds;
      Bool lc = False;
      if (dir == 0) begin
        // "If a one bit is shifted left beyond accumulator bit
        // position 12, it is lost and the lost carry indicator is
        // set to one." The bits that pass bit 12 are the top `sh`
        // of the fraction. At sh == 0 the shift loses nothing:
        // >> 96 is zero in BSV, which is the answer we want.
        // COVERAGE LIMIT, RE-MEASURED 2026-09-10 against the full
        // 242-section suite: nothing transcribed requires LC to be
        // OFF after a LEFT shift. Forcing `lc = True` here leaves
        // EVERY section green, so the sh == 0 case below (which
        // leans on BSV's >> 96 being zero) is unguarded.
        //
        // The earlier note said "F212D1, still to transcribe, is an
        // LC row". F212D1 has since been transcribed and it does not
        // close this: its three sub-cases all drive LC ON (ones
        // leaving IBM 12), never off. A12 wants it on too; A24 is
        // the LC-off row but shifts RIGHT, where this branch never
        // runs.
        //
        // NO BLOCK IS KNOWN TO CLOSE IT, and the two candidates
        // this note has named were both wrong. F212D1 was named
        // before it was transcribed and turned out to drive LC ON.
        // The PAU GATES ROUTINE's SHF0 loop was named next, because
        // it does `SHF(U),0` -- a shift of exactly zero, which is
        // the fragile case -- but reading pp.180-181 shows every
        // block of that routine branches only on RZ from its two CT
        // compares. Nothing in it tests LC at all, so it cannot see
        // this.
        //
        // THE RULE THAT COST TWICE: a pointer to a future block must
        // name the BRANCH that would fail, not just the operation
        // that would differ. `SHF(U),0` differs; `BZB,$RZ` does not
        // look at what differs.
        //
        // What would close it is a left shift whose top `sh` bits
        // are zero, followed by a branch on LC being off. F212's
        // LC-off row (A24) shifts RIGHT; F212D1's three sub-cases
        // all drive it on. Left unowned rather than pointed at
        // again.
        lc = ((ds.frac >> (96 - sh)) != 0);
        v.frac = ds.frac << sh;
        // p.102: "The operation is not affected by the
        // normalization modifier. No noisy mode one bits are
        // entered on left shift if noisy mode is specified." This
        // arm used to OR ones into the vacated positions under
        // `noisy`, which the manual rules out; "zeros are inserted
        // in the bit positions which are vacated" with no
        // exception. NOW DIAGNOSTIC-PINNED, which it was not when
        // this comment was first written: every SHF in F212 is (U)
        // and none of it selects noisy mode, so nothing transcribed
        // then would have caught it -- but jb_af1c F219A1A is a
        // SHF(N) with noisy mode on, carrying the printed comment
        // "TEST NOT AFFECTED BY NOISY MODE" on both of its
        // compares and demanding FPK0's zeros in the low half. An
        // injection that fills the vacated positions halts it at
        // 021726.40.
      end else begin
        // "A one bit shifted right beyond accumulator bit position
        // 107 is lost, but no indicator is turned on" -- so no LC
        // on this side. F212A24 (SHFR 107) checks exactly that
        // with BLC,SERS "ERROR IF LC INDICATOR ON".
        v.frac = ds.frac >> sh;
      end
      fpc.accLeft = tagged Valid fpdAccLeft(v);
      fpc.accRight = tagged Valid fpdAccRight(v, accRs);
      fpc.accSign = tagged Valid sbWith(accS, ds.sign, sbFlags(accS));
      FpNum vind = fpdHead(v);
      vind.frac = (v.frac == 0) ? 0 : 48'b1;
      ind = setBit(ind, ind_MOP, 0);
      ind = setResultIndicatorsFp(ind, vind);
      if (lc) ind = setBit(ind, ind_LC, 1);
      ind = setRangeIndicators(ind, fpRangeBits(vind, False, vind.ef == 1));
      ind = setBit(ind, ind_ZM, 0);
    end else if (isEplI) begin
      // Add Immediate to Exponent (p.102): bits 0-11 of the
      // effective address form a 12-bit exponent added to the
      // accumulator's exponent; fraction unchanged, normalized if
      // specified. Does not address storage.
      // p.102 makes this E+ exactly: "The operation is the same as
      // ADD TO EXPONENT, except that the addend is bits 0-11 of the
      // effective address."  So Figure 32, the ES normalization
      // rule and the 96-bit fraction all apply here too, and
      // jb_af1c F213-X drives them here the way F213A drove them
      // through E+.  The addend carries its own ES, and E+I has no
      // storage operand, so there are no sign modifiers in play.
      FpNum imm = FpNum { ef: ea[17], em: ea[16:7], es: ea[6], frac: 0, sign: 0, flags: 0 };
      Word64 accR = accR0;
      FpDouble da = fpdFromAcc(accL, accR, accS);
      FpDouble v = da; Bool gen = False; Bool prop = False;
      if (da.ef == 1 || imm.ef == 1) begin
        FpNum w = fpExpRangeWinner(fpdHead(da), imm);
        v.ef = w.ef; v.em = w.em; v.es = w.es;
        prop = True;
      end else begin
        // The sign modifiers act on the ADDEND's exponent sign,
        // and only here: p.102's "the sign modifiers are ignored
        // if either one or both of the exponents are in the XFP or
        // XFN range" applies to E+I as much as to E+, so the range
        // test above sees the UNMODIFIED immediate.  jb_af1c
        // F213-XB is the block that drives this ("THE SIGN
        // MODIFIERS APPLY TO THE SIGN OF THE EXPONENT ONLY"); its
        // sixteen sub-tests are all N-range, so they pin the
        // application but not the ignoring -- F213B's B10/B11 are
        // what pin that, for E+.
        FpNum oe = imm;
        if (absSign == 1) oe.es = 0;
        if (invSign == 1) oe.es = ~oe.es;
        Int#(14) e = signExtend(fpExp(fpdHead(da))) + signExtend(fpExp(oe));
        let {h0, g} = fpMakeExp(e, 48'b0, da.sign, da.flags);
        v.ef = h0.ef; v.em = h0.em; v.es = h0.es; gen = g;
        if (normalized && v.frac != 0 && (v.ef == 0 || v.es == 0)) begin
          let {w96, adj, lc} = fpNormalize96Wide(0, v.frac, True, noisy);
          let {h1, g2} = fpMakeExp(fpExpFull(fpdHead(v)) + adj, 48'b0, v.sign, v.flags);
          v.ef = h1.ef; v.em = h1.em; v.es = h1.es; v.frac = w96;
          gen = gen || g2;
        end
      end
      fpc.accLeft = tagged Valid fpdAccLeft(v);
      fpc.accRight = tagged Valid fpdAccRight(v, accR);
      fpc.accSign = tagged Valid sbWith(accS, v.sign, sbFlags(accS));
      ind = setBit(ind, ind_MOP, 0);
      FpNum vind = fpdHead(v);
      vind.frac = (v.frac == 0) ? 0 : 48'b1;
      ind = setResultIndicatorsFp(ind, vind);
      ind = setRangeIndicators(ind, fpRangeBits(vind, gen, prop));
      ind = setBit(ind, ind_ZM, 0);
    end
    return tuple2(ind, fpc);
endfunction

// ---------------------------------------------------------------------
// The floating-point operations that DO read a storage operand: the
// loads, the adds, the compares, the multiplies, the divides, LFT, *+
// and E+.  The other half of the seam fpStoreClass took -- everything
// execute()'s Fp arm reaches only after the prefetch requirement is
// satisfied, which is exactly the set that needs an operand word.
//
// Same boundary as fpStoreClass with one value added, the operand word
// itself.  Measured before the cut: over 688 lines, zero references to
// needsRead, doIdxWrite, idxWriteVal, ioStart or io.; thirty-seven
// writes through `st`; eighty-nine assignments to `ind`; and the only
// DecodedInstr fields used are the two sign-modifier bits.  The
// prefetch bail-out stays in the caller, because deciding to ask for a
// read is the caller's business -- this function is only ever entered
// once the word is in hand.
// ---------------------------------------------------------------------
function Tuple2#(Word64, FpCommit)
    fpArithClass(Bit#(7) c, Bit#(1) absSign, Bit#(1) invSign,
                 WordAddr ea, FpNum acc, Word64 accL,
                 Word64 accS, Word64 accR0, Word64 factor0,
                 Bool normalized, Bool noisy,
                 Bool protViol, Word64 operandW, Word64 ind0,
                 Tuple2#(Bit#(49), Bit#(49)) divQR, FpRsp fpAns);
    Word64 ind = ind0;
    // LOCATION 8 AS THE OPERAND.  Reference Manual printed p.80: "in
    // floating-point instructions when address 8 is used as the
    // effective operand address, accumulator bit positions 0-59 and
    // sign byte register bit positions 4-7 are used as the operand.
    // The four sign byte bits replace the four low-order bits of the
    // accumulator operand.  Bits 60-63 of the accumulator do not serve
    // as operand bits."  Printed p.37 says the same.  The word still
    // makes its round trip through storage (lookupSpecial(8)), so the
    // timing is untouched; only its low four bits are swapped here.
    // Store-side half: fpStoreToLoc8, below commitFp.
    Word64 operand = fpLoc8Operand(ea, operandW, accS);
    FpCommit fpc = FpCommit { accLeft: tagged Invalid,
                              accRight: tagged Invalid,
                              accSign: tagged Invalid,
                              factor: tagged Invalid,
                              remainder: tagged Invalid,
                              leftZerosCount: tagged Invalid,
                              store: tagged Invalid,
                              divReq: tagged Invalid,
                              fpReq: tagged Invalid };
    FpNum opnd0 = fpFromWord(operand);
    FpNum opnd = fpApplySignMods(opnd0, absSign, invSign);
    ind = setBit(ind, ind_TF, opnd0.flags[2]);
    ind = setBit(ind, ind_UF, opnd0.flags[1]);
    ind = setBit(ind, ind_VF, opnd0.flags[0]);
    case (c)
      fpop_L, fpop_LWF: begin // L / LWF
        FpNum v = opnd;
        v.flags = (c == fpop_LWF) ? opnd0.flags : 0;
        Bool gen = False;
        if (normalized && v.ef == 0 && v.frac != 0) begin
          // FORTY-EIGHT BITS, NOT NINETY-SIX.  This is a
          // 48-bit fraction with no 96-bit intermediate, so
          // noisy mode's one-bits belong IN it; routing through
          // fpNormalize96 put them in a low half that is then
          // discarded, leaving zeros where the shifted-in ones
          // belong.  jb_af1c F219C1 catches it -- FPK77's
          // fraction is 000000000007, forty-five leading zeros,
          // and the answer wanted is ffffffffffff where the
          // 96-bit route gives e00000000000.
          //
          // DL and DLWF are deliberately NOT changed: for LOAD
          // DOUBLE the vacated positions ARE real accumulator
          // bits 60-107, so fpNormalize96Wide is right there.
          let {f48, adj} = fpNormalize48(v.frac, True, noisy);
          let {vn, g} = fpMakeExp(signExtend(fpExp(v)) + adj, f48, v.sign, v.flags);
          v = vn; gen = g;
        end
        fpc.accLeft = tagged Valid fpAccLeft(v, accL);
        fpc.accSign = tagged Valid fpSignByte(v, accS);
        ind = setBit(ind, ind_MOP, 0);
        ind = setResultIndicatorsFp(ind, v);
        ind = setRangeIndicators(ind, fpRangeBits(v, gen, !gen && v.ef == 1));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_LFT: begin // LFT (LOAD FACTOR, p.98)
        // "The operand specified by the effective address is
        // placed in the factor register, FT.  The accumulator
        // does not participate in the operation and remains
        // unchanged."  So this is LOAD with word 14 as the
        // destination and no sign byte: exponent and fraction to
        // FT bits 0-59, the sign-modified sign to FT bit 60, and
        // "FT bits 61-63 are set to zero" -- which is why
        // v.flags is cleared rather than taken from the operand
        // the way LWF takes it.  fpMakeExp passes flags through
        // unaltered, so the zero survives the normalized path.
        //
        // FT IS THE ONLY REGISTER NO OTHER OPERATION TOUCHES:
        // p.98, "LOAD FACTOR is the only operation which changes
        // the contents of FT as an integral part of its
        // performance.  FT is not changed by any other operation
        // unless it is addressed explicitly."
        FpNum v = opnd;
        v.flags = 0;
        Bool gen = False;
        // "If a shift of 48 or more is required, normalization is
        // suppressed and the order of magnitude zero is stored in
        // bits 0-59."  A 48-bit fraction needs a shift of 48 or
        // more exactly when it is ZERO -- any one-bit is within
        // 47 places of the top -- so LOAD's `frac != 0` guard is
        // that rule, not merely an optimization: a zero fraction
        // skips normalization and keeps the operand's own
        // exponent, which is what an order-of-magnitude zero is.
        if (normalized && v.ef == 0 && v.frac != 0) begin
          // FORTY-EIGHT BITS, NOT NINETY-SIX.  This is a
          // 48-bit fraction with no 96-bit intermediate, so
          // noisy mode's one-bits belong IN it; routing through
          // fpNormalize96 put them in a low half that is then
          // discarded, leaving zeros where the shifted-in ones
          // belong.  jb_af1c F219C1 catches it -- FPK77's
          // fraction is 000000000007, forty-five leading zeros,
          // and the answer wanted is ffffffffffff where the
          // 96-bit route gives e00000000000.
          //
          // DL and DLWF are deliberately NOT changed: for LOAD
          // DOUBLE the vacated positions ARE real accumulator
          // bits 60-107, so fpNormalize96Wide is right there.
          let {f48, adj} = fpNormalize48(v.frac, True, noisy);
          let {vn, g} = fpMakeExp(signExtend(fpExp(v)) + adj, f48, v.sign, v.flags);
          v = vn; gen = g;
        end
        fpc.factor = tagged Valid fpToWord(v);
        ind = setBit(ind, ind_MOP, 0);
        ind = setResultIndicatorsFp(ind, v);
        // p.98 lists XPU alongside XPFP/XPH/XPL where LOAD's list
        // has only the first three -- LOAD cannot drive an
        // exponent down, LFT's normalization can.  fpRangeBits
        // already derives XPU from `generated && es == 1`, so the
        // call is LOAD's unchanged and the difference is in which
        // inputs can reach it, not in the function.
        ind = setRangeIndicators(ind, fpRangeBits(v, gen, !gen && v.ef == 1));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_DL, fpop_DLWF: begin // DL / DLWF (p.96)
        // LOAD DOUBLE "is the same as LOAD except that the
        // accumulator bits 60-107 are set to zero": the exponent
        // and fraction replace bits 0-59, bits 60-107 -- the low
        // half of the double-precision 96-bit fraction -- are
        // cleared, and bits 108-127 remain unchanged. DLWF
        // additionally takes the addressed operand's flag bits
        // into the sign byte's bits 5-7 (and the TF/UF/VF
        // indicators), where DL zeroes them; that is the same
        // difference L and LWF already have.
        //
        // In the accumulator's 128 magnitude bits, IBM bit n is
        // bit 127-n, so the fraction's low half lands as the
        // left half's bits 60-63 and the right half's 64-107,
        // and 108-127 are the right half's low 20 bits.
        //
        // Normalization is over the WHOLE 96-bit fraction. With
        // the low half zero the shift can still only be up to 47
        // places (the leading one is in the high half), so the
        // exponent adjustment matches LOAD's -- but noisy mode
        // does differ: its one-bits go into the vacated
        // low-order positions, which here are real accumulator
        // bits 60-107 rather than bits that fall off the end.
        // That is why this uses fpNormalize96Wide.
        FpNum v = opnd;
        v.flags = (c == fpop_DLWF) ? opnd0.flags : 0;
        Bit#(96) f96 = {v.frac, 48'b0};
        Bool gen = False;
        if (normalized && v.ef == 0 && v.frac != 0) begin
          let {w96, adj, lc} = fpNormalize96Wide(0, f96, True, noisy);
          let {vn, g} = fpMakeExp(signExtend(fpExp(v)) + adj, w96[95:48], v.sign, v.flags);
          v = vn; gen = g; f96 = w96;
        end
        Word64 accR = accR0;
        fpc.accLeft = tagged Valid ({ v.ef, v.em, v.es, v.frac, f96[47:44] });
        fpc.accRight = tagged Valid ({ f96[43:0], accR[19:0] });
        fpc.accSign = tagged Valid fpSignByte(v, accS);
        ind = setBit(ind, ind_MOP, 0);
        ind = setResultIndicatorsFp(ind, v);
        ind = setRangeIndicators(ind, fpRangeBits(v, gen, !gen && v.ef == 1));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_D_PLUS, fpop_D_PLUS_MG: begin // D+ / D+MG (p.95)
        // ADD DOUBLE works on the accumulator's whole 96-bit
        // fraction, IBM bits 12-107, against a storage operand
        // extended with 48 low-order zeros. Bits 108-127 are
        // outside the fraction and are carried through
        // untouched, exactly as for DL.
        Word64 accR = accR0;
        FpDouble da = fpdFromAcc(accL, accR, accS);
        FpDouble db = fpdFromWord(operand);
        db.sign = opnd.sign;   // the sign modifiers, already applied
        // THE ADD'S DATAPATH IS THE FP BOX'S (2026-11-19, §1c step 5f
        // stage 2, StretchPAU.bsv): the preparation runs here and either
        // answers (flagged operands, a difference over 95) or asks the box,
        // whose answer comes back as fpAns -- the multiply's shape below.
        FpdAddPrep ap = fpAddDoublePrep(da, db, normalized, noisy, c == fpop_D_PLUS_MG);
        if (ap.viaDp)
          fpc.fpReq = tagged Valid (tagged FpAdd FpAddReq { dp: ap.dp, ctx: ap.ctx, dbl: True });
        FpdResult r = ap.viaDp ? fpRspDouble(fpAns) : ap.early;
        // ADD DOUBLE TO MAGNITUDE keeps the accumulator's OWN
        // sign whatever the sum did -- "the sign remains
        // unchanged" for a positive sum, and for a forced zero
        // "the sign and exponent of the accumulator operand
        // remain equal to the original" (p.95). fpAddDouble
        // forced a.sign positive to decide the forced zero, so
        // put the real one back here, exactly as the +MG arm
        // does with acc.sign.
        if (c == fpop_D_PLUS_MG) r.res.sign = sbSign(accS);
        fpc.accLeft = tagged Valid fpdAccLeft(r.res);
        fpc.accRight = tagged Valid fpdAccRight(r.res, accR);
        // ADD leaves sign byte bits 0-3 and 5-7 alone and replaces
        // only bit 4 with the sum's sign (p.86), and D+ is "similar
        // to ADD". Take the flag bits from accS and say so, rather
        // than from r.res: on the unflagged path r.res.flags is
        // the accumulator's own and the two agree, but the FLAGGED
        // path returns one operand WHOLE, so when the survivor is
        // the storage operand r.res.flags is ITS flags. jb_af1c
        // F208C2 is exactly that case -- an all-ones accumulator
        // (flags 111) plus FPK0 (flags 000) -- and the listing
        // demands 111 afterward. The TF/UF/VF INDICATORS are a
        // separate thing and do come from the addressed operand
        // (p.87, set above for every FP op with an operand).
        fpc.accSign = tagged Valid sbWith(accS, r.res.sign, sbFlags(accS));
        ind = setBit(ind, ind_MOP, 0);
        // The result indicators only ever ask whether the result
        // fraction is zero and what its sign is, so they are fed
        // a narrow view whose fraction is zero exactly when the
        // 96-bit one is.
        FpNum vind = fpdHead(r.res);
        vind.frac = (r.res.frac == 0) ? 0 : 48'b1;
        ind = setResultIndicatorsFp(ind, vind);
        if (r.lc) ind = setBit(ind, ind_LC, 1);
        if (r.ls) ind = setBit(ind, ind_LS, 1);
        if (r.psh) ind = setBit(ind, ind_PSH, 1);
        ind = setRangeIndicators(ind, fpRangeBits(vind, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_F_PLUS: begin // F+ (ADD TO FRACTION, p.101)
        // "The operation is the same as ADD DOUBLE except that
        // the exponent of the operand in the accumulator is used
        // for both the addressed operand and the operand in the
        // accumulator." So the storage operand keeps its
        // fraction, its sign -- modified by the sign modifiers
        // before the addition, exactly as for D+ -- and its own
        // data FLAGS; only ef/em/es are replaced.
        //
        // p.101 also says "when the accumulator operand is a
        // value in the XFP or XFN range, the fraction addition
        // is not performed." That needs no arm of its own:
        // forcing the accumulator's exponent onto the storage
        // operand puts BOTH operands in the SAME range with
        // EQUAL exponents, and fpAddDouble's like-flagged
        // TIE-BREAK -- `(fpExp(hb) > fpExp(ha)) ? b : a`, which
        // overwrites the range ladder above it rather than
        // being an else on it -- then returns `a`, the
        // accumulator, because the comparison is strict.
        // jb_af1c F212XA1-XA3 (an XFP accumulator) and XA7-XA9
        // (XFN) are exactly that case and demand the
        // accumulator back untouched; relaxing the `>` to `>=`
        // halts XA1 at 016654.40. F+ is the only op that makes
        // the two exponents equal, so those six rows are the
        // only cover that comparison has at equality.
        // Conversely XA4 pairs an N accumulator with an XFP
        // OPERAND and DOES demand the addition -- which is why
        // the exponent must be forced BEFORE the range test,
        // not after; dropping the substitution halts XA4 at
        // 016676.40.
        Word64 accR = accR0;
        FpDouble da = fpdFromAcc(accL, accR, accS);
        FpDouble db = fpdFromWord(operand);
        db.sign = opnd.sign;   // the sign modifiers, already applied
        db.ef = da.ef; db.em = da.em; db.es = da.es;
        // The datapath is the FP box's, as for D+ above.
        FpdAddPrep ap = fpAddDoublePrep(da, db, normalized, noisy, False);
        if (ap.viaDp)
          fpc.fpReq = tagged Valid (tagged FpAdd FpAddReq { dp: ap.dp, ctx: ap.ctx, dbl: True });
        FpdResult r = ap.viaDp ? fpRspDouble(fpAns) : ap.early;
        fpc.accLeft = tagged Valid fpdAccLeft(r.res);
        fpc.accRight = tagged Valid fpdAccRight(r.res, accR);
        // Sign byte: bit 4 from the sum, flags from accS. NOTE
        // that for F+, unlike D+, sbFlags(accS) and r.res.flags
        // are provably the SAME thing: fpAddDouble's unflagged
        // path builds its result with `flags: a.flags` always,
        // and the exponent substitution above makes any flagged
        // pair like-flagged with EQUAL exponents, so the
        // tie-break returns `a`. There is no F+ input that can
        // separate them, and jb_af1c F212XC1 does not, despite
        // addressing an operand whose flag bits are 111 against
        // a just-zeroed accumulator ("MEM FLAGS+7") -- injecting
        // r.res.flags here leaves XC green. accS is written for
        // uniformity with D+, where the two DO differ (its
        // flagged path can return the storage operand whole) and
        // where F208C2 pins the choice.
        fpc.accSign = tagged Valid sbWith(accS, r.res.sign, sbFlags(accS));
        ind = setBit(ind, ind_MOP, 0);
        FpNum vind = fpdHead(r.res);
        vind.frac = (r.res.frac == 0) ? 0 : 48'b1;
        ind = setResultIndicatorsFp(ind, vind);
        // F212XA6 adds 000000000001_ffffffffffff to
        // ffffffffffff_000000000000 and demands high 000...0,
        // low fff...f, an UNCHANGED exponent of +2 and LC ON:
        // the carry out of the 96-bit fraction is simply lost.
        if (r.lc) ind = setBit(ind, ind_LC, 1);
        // LS is reachable for F+ -- an exact cancellation gives a
        // zero result fraction with non-zero operands -- but no
        // row in F212-X produces one. PSH is not reachable at
        // all: fpAddDouble computes it from |ea - eb|, and the
        // substitution above forces that difference to zero, so
        // `adiff > 48` is never true (nor is the `adiff > 95`
        // early return). The line stays anyway, because keeping
        // this arm shaped like D+'s is worth more than pruning
        // dead uniformity -- but it is dead, not merely untested.
        if (r.ls) ind = setBit(ind, ind_LS, 1);
        if (r.psh) ind = setBit(ind, ind_PSH, 1);
        ind = setRangeIndicators(ind, fpRangeBits(vind, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_PLUS, fpop_PLUS_MG: begin // + / +MG
        // THE ADD'S DATAPATH IS THE FP BOX'S (2026-11-19, §1c step 5f
        // stage 2, StretchPAU.bsv): the preparation runs here and either
        // answers (flagged operands, a difference over 95) or asks the box,
        // whose answer comes back as fpAns -- the multiply's shape below.
        FpAddPrep ap = fpAddPrep(acc, opnd, normalized, noisy, c == fpop_PLUS_MG, False);
        if (ap.viaDp)
          fpc.fpReq = tagged Valid (tagged FpAdd FpAddReq { dp: ap.dp, ctx: ap.ctx, dbl: False });
        FpResult r = ap.viaDp ? fpRspSingle(fpAns) : ap.early;
        // ADD TO MAGNITUDE (p.88): only the accumulator's MAGNITUDE
        // takes part, and the result keeps the accumulator's own
        // sign -- a forced zero included. jb_af1c F205B checks the
        // sign byte after every +MG/+MGA/-MG/-MGA: bit 1 whenever
        // the accumulator was loaded with LN, whatever the sum.
        if (c == fpop_PLUS_MG) r.res.sign = acc.sign;
        fpc.accLeft = tagged Valid fpAccLeft(r.res, accL);
        // Sign byte bits 5-7 are the accumulator's own, for the
        // same reason as D+ below: p.86 is ADD's own page and says
        // bits 0-3 and 5-7 "remain unchanged", but fpAdd's FLAGGED
        // path returns one operand WHOLE, so r.res.flags is the
        // STORAGE operand's whenever that operand is the survivor.
        // Proven for D+ by jb_af1c F208C2; NOT proven here, because
        // jb_af1c has no "TEST UNCHANGED REGISTERS" routine for
        // plain ADD -- F203 ends at F203B, the exponent-range
        // indicator test, and F204 begins straight after. F205C
        // checks +MG's sign byte bits 0-3 only, not 5-7.
        fpc.accSign = tagged Valid sbWith(accS, r.res.sign, sbFlags(accS));
        ind = setBit(ind, ind_MOP, 0);
        ind = setResultIndicatorsFp(ind, r.res);
        if (r.lc) ind = setBit(ind, ind_LC, 1);
        if (r.ls) ind = setBit(ind, ind_LS, 1);
        if (r.psh) ind = setBit(ind, ind_PSH, 1);
        ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_M_PLUS, fpop_M_PLUS_MG: begin // M+ / M+MG
        FpNum a = acc;
        FpNum b = opnd0; if (absSign == 1) b.sign = 0;
        // ADD MAGNITUDE TO MEMORY (p.89): "the accumulator operand
        // sign is assumed positive BEFORE the negative sign
        // modification occurs". The negative-sign modifier here
        // is the one the M-MG mnemonic sets (invSign), NOT
        // the (N) in M+MG(N), which is the normalization
        // modifier: M-MG adds a NEGATIVE accumulator operand,
        // not the negation of whatever sign it was loaded with.
        // (fpAdd leaves this to the caller for the to-memory
        // direction; see its header.)
        if (c == fpop_M_PLUS_MG) a.sign = 0;
        if (invSign == 1) a.sign = ~a.sign;
        // The datapath is the FP box's, as for + above.
        FpAddPrep ap = fpAddPrep(b, a, normalized, noisy, c == fpop_M_PLUS_MG, True);
        if (ap.viaDp)
          fpc.fpReq = tagged Valid (tagged FpAdd FpAddReq { dp: ap.dp, ctx: ap.ctx, dbl: False });
        FpResult r = ap.viaDp ? fpRspSingle(fpAns) : ap.early;
        FpNum v = r.res; v.flags = opnd0.flags;
        // ADD MAGNITUDE TO MEMORY keeps the ADDRESSED operand's own
        // original sign, whatever the sum's: only its magnitude took
        // part. The mirror of p.88's rule for the accumulator-
        // changing direction -- "in an ADD TO MAGNITUDE operation,
        // the sign byte register bit position 4 never changes" --
        // and of the +MG line above. It covers the forced zero
        // (p.83: "the unmodified original fraction sign of the
        // addressed operand in ADD MAGNITUDE TO MEMORY", which is
        // opnd0's, NOT b's after the absolute modifier) and the
        // ordinary sum alike. jb_af1c F206B19/B24: M+MGA and M-MGA
        // of a NEGATIVE memory operand, whose sign A makes positive
        // for the arithmetic; the sum is positive, and the sign
        // stored is still the negative one. Storing the sum's sign
        // halted at B19's BB.
        if (c == fpop_M_PLUS_MG) v.sign = opnd0.sign;
        if (protViol) ind = setBit(ind, ind_DS, 1);
        else fpc.store = tagged Valid tuple2(ea, fpToWord(v));
        ind = setBit(ind, ind_MOP, 1);
        ind = setResultIndicatorsFp(ind, v);
        if (r.lc) ind = setBit(ind, ind_LC, 1);
        if (r.ls) ind = setBit(ind, ind_LS, 1);
        if (r.psh) ind = setBit(ind, ind_PSH, 1);
        ind = setRangeIndicators(ind, fpRangeBits(v, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, 0);
      end
      fpop_K, fpop_KMG, fpop_KR, fpop_KMGR: begin // K / KMG / KR / KMGR
        Bool magnitude = (c == fpop_KMG || c == fpop_KMGR);
        Bool range = (c == fpop_KR || c == fpop_KMGR);
        Int#(2) cmp = fpCompare(acc, opnd, magnitude, normalized, noisy);
        ind = setBit(ind, ind_MOP, 0);
        Int#(13) ea_ = fpExp(acc), eb_ = fpExp(opnd);
        Int#(14) d = signExtend(ea_) - signExtend(eb_);
        if ((acc.ef == 0 && opnd.ef == 0 && ((d > 48) || (d < -48)))
            || fpPshFlagged(acc, opnd, False)) ind = setBit(ind, ind_PSH, 1);
        if (!range) begin
          ind = setBit(ind, ind_AL, pack(cmp < 0));
          ind = setBit(ind, ind_AE, pack(cmp == 0));
          ind = setBit(ind, ind_AH, pack(cmp > 0));
        end else if (ind[63 - ind_AH] == 1 && cmp < 0) begin
          // KR/KMGR (Compare for Range), Ref. Manual pp.91-92: with AH
          // on and the accumulator low, AE "is set to one" and AH "is
          // set to zero"; AL is never changed.  Otherwise nothing
          // changes: AH "remains one if the accumulator operand is
          // equal or high", and AE is left on if it was (the VFL form's
          // note, PDF p.70).  jb_af1c F202G7 takes its error exit if AH
          // is still on (decks/fp_compare_f202g1_10.strap); F202G11-18
          // agree (decks/fp_compare_f202g.strap).
          ind = setBit(ind, ind_AE, 1);
          ind = setBit(ind, ind_AH, 0);
        end
      end
      fpop_STAR: begin // *
        // THE MULTIPLY IS THE FP BOX'S (2026-11-19, StretchPAU.bsv):
        // `fpAns` is its answer, the whole of what fpMul returned, and
        // fpReq is what it is asked.  On the evaluation that produces the
        // request fpAns is zeros and everything below is DISCARDED by
        // execute(), which bails before committing (the divide's shape).
        fpc.fpReq = tagged Valid (tagged FpMul FpMulReq { a: acc, b: opnd,
                      normalized: normalized, noisy: noisy, dbl: False });
        FpResult r = fpRspSingle(fpAns);
        fpc.accLeft = tagged Valid fpAccLeft(r.res, accL);
        fpc.accSign = tagged Valid fpSignByte(r.res, accS);
        ind = setBit(ind, ind_MOP, 0);
        ind = setResultIndicatorsFp(ind, r.res);
        ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, pack(r.zm));
      end
      fpop_SLASH: begin // / (DIVIDE, pp.93-94)
        // "The operand in the left half of the accumulator, the
        // dividend, is divided by the addressed operand, the
        // divisor. ... The quotient exponent and fraction replace
        // accumulator bits 0-59.  Accumulator bits 60-127 remain
        // unchanged.  The quotient sign replaces the accumulator
        // sign in bit position 4 of the sign byte register.  No
        // remainder is retained by this operation."
        //
        // So the accumulator's RIGHT word is never written, and
        // fpAccLeft carries IBM 60-63 through -- the same shape
        // MULTIPLY has, and the reason / needs no readAccRight.
        //
        // THE DIVISION ITSELF IS THE DIVIDE BOX'S (2026-11-15): `divQR`
        // is its answer, and r.boxDvd/boxDvs are what it is asked to
        // divide.  On the evaluation that produces the request divQR
        // is zeros and everything below is computed and DISCARDED by
        // execute(), which bails before committing.
        FpDivResult r = fpDiv(acc, opnd, normalized, noisy, divQR);
        ind = setBit(ind, ind_MOP, 0);
        if (!r.zd)
          fpc.divReq = tagged Valid DivReq { dvd: r.boxDvd, dvs: r.boxDvs,
                                              fpFixed: r.boxFixed, fpDbl: False };
        if (r.zd) begin
          // p.93: "When division is suppressed because of a zero
          // divisor, the accumulator and the sign byte register
          // remain unchanged.  The data flag and MOP indicators
          // will be set but the arithmetic result and exponent
          // range indicators are not changed."  Nothing is
          // written -- not even the same value back -- and ZM is
          // left alone too, since p.94 turns ZM off "except for
          // the case of a zero divisor".
          ind = setBit(ind, ind_ZD, 1);
        end else begin
          fpc.accLeft = tagged Valid fpAccLeft(r.res, accL);
          fpc.accSign = tagged Valid fpSignByte(r.res, accS);
          // LZC is IBM bits 17-23 of word 7 and shares that word
          // with the all-ones count at 44-50, which has to
          // survive; IBM bit n is model bit 63-n, so 17-23 is
          // [46:40].  p.94: the count "remains available for
          // program use until the LZC is changed by integer
          // multiplication, LOAD TRANSIT, division or connective
          // operations".  NOTHING IN F217 READS IT, nor PF which
          // is derived from it -- both are manual-only here.
          fpc.leftZerosCount = tagged Valid r.lzc;
          ind = setResultIndicatorsFp(ind, r.res);
          ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
          if (r.pf) ind = setBit(ind, ind_PF, 1);
          ind = setBit(ind, ind_ZM, 0);
        end
      end
      fpop_R_SLASH: begin // R/ (RECIPROCAL DIVIDE, p.94)
        // "The operand specified by the effective address, the
        // dividend, is divided by the operand in the left half of
        // the accumulator, the divisor.  The sign of the dividend
        // is modified by the sign modifiers prior to the
        // division. ... The division process is the same as the
        // process described in DIVIDE with the exception of the
        // interchange of the operands used for dividends and
        // divisor."
        //
        // So the whole of R/ is fpDiv with its two arguments the
        // other way round.  The sign modifiers still land on the
        // ADDRESSED operand, which here is the dividend rather
        // than the divisor, and `opnd` already carries them.
        FpDivResult r = fpDiv(opnd, acc, normalized, noisy, divQR);
        ind = setBit(ind, ind_MOP, 0);
        if (!r.zd)
          fpc.divReq = tagged Valid DivReq { dvd: r.boxDvd, dvs: r.boxDvs,
                                              fpFixed: r.boxFixed, fpDbl: False };
        if (r.zd) begin
          // The zero divisor is now the ACCUMULATOR's fraction.
          // Nothing is written, as in DIVIDE; jb_af1c F217XA8
          // checks it from that side, asking that "the divisor
          // remains in the accumulator".
          ind = setBit(ind, ind_ZD, 1);
        end else begin
          fpc.accLeft = tagged Valid fpAccLeft(r.res, accL);
          // Spelled out rather than fpSignByte'd, because for R/
          // the result's flag bits come from the DIVIDEND, which
          // is the storage operand -- the accumulator's own flags
          // are what must survive, as everywhere else.  For / the
          // two happen to coincide.
          fpc.accSign = tagged Valid sbWith(accS, r.res.sign, sbFlags(accS));
          fpc.leftZerosCount = tagged Valid r.lzc;
          ind = setResultIndicatorsFp(ind, r.res);
          ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
          if (r.pf) ind = setBit(ind, ind_PF, 1);
          ind = setBit(ind, ind_ZM, 0);
        end
      end
      fpop_D_SLASH: begin // D/ (DIVIDE DOUBLE, p.94)
        // "The quotient exponent and fraction replace accumulator
        // bits 0-60.  Accumulator bits 61-107 are set to zero.
        // The sign of the quotient replaces the accumulator sign.
        // Accumulator bits 108-127 remain unchanged.  The
        // remainder is placed in the remainder register, RM
        // address 13.  The original accumulator sign becomes the
        // sign of the remainder RM register bit 60.  The flag
        // bits 61-63 of the remainder register are set to zero."
        //
        // So the accumulator's left word carries the exponent,
        // FORTY-EIGHT quotient bits and then the FORTY-NINTH in
        // IBM 60, with 61-63 zero; the right word is zeroed
        // through IBM 107 and keeps 108-127.  That 49th bit is
        // what makes the field 0-60 rather than DIVIDE's 0-59,
        // and jb_af1c F217WA checks it in every sub-test.
        Word64 accR = accR0;
        FpDouble da = fpdFromAcc(accL, accR, accS);
        FpDivDblResult r = fpDivDouble(da, opnd, normalized, noisy, divQR);
        ind = setBit(ind, ind_MOP, 0);
        if (!r.zd)
          fpc.divReq = tagged Valid DivReq { dvd: r.boxDvd, dvs: r.boxDvs,
                                              fpFixed: r.boxFixed, fpDbl: True };
        if (r.zd) begin
          // As in DIVIDE: nothing is written and the result and
          // range indicators are left alone.
          ind = setBit(ind, ind_ZD, 1);
        end else begin
          fpc.accLeft = tagged Valid
                       ({ r.res.ef, r.res.em, r.res.es, r.res.frac, r.q49, 3'b0 });
          fpc.accRight = tagged Valid ({ 44'b0, accR[19:0] });
          fpc.accSign = tagged Valid fpSignByte(r.res, accS);
          // RM: exponent and fraction in bits 0-59, the ORIGINAL
          // accumulator sign in bit 60, flags 61-63 zero.
          fpc.remainder = tagged Valid
                       ({ r.rem.ef, r.rem.em, r.rem.es, r.rem.frac, r.rem.sign, 3'b0 });
          fpc.leftZerosCount = tagged Valid r.lzc;
          FpNum vind = r.res;
          vind.frac = (r.res.frac == 0 && r.q49 == 0) ? 0 : 48'b1;
          ind = setResultIndicatorsFp(ind, vind);
          ind = setRangeIndicators(ind, fpRangeBits(r.res, r.generated, r.propagated));
          if (r.pf) ind = setBit(ind, ind_PF, 1);
          if (r.lc) ind = setBit(ind, ind_LC, 1);
          if (r.ru) ind = setBit(ind, ind_RU, 1);
          ind = setBit(ind, ind_ZM, 0);
        end
      end
      fpop_D_STAR: begin // D* (multiply double, p.97): "the same
                        // as MULTIPLY, except that the 96-bit
                        // product fraction is placed in
                        // accumulator bits 12-107" -- so where *
                        // keeps the product's high half and drops
                        // the rest, D* keeps all of it, and IBM
                        // 60-63 (which * preserves) become part
                        // of the result fraction.
        // Accumulator bits 108-127 lie outside the product field
        // and survive; fpdAccRight carries oldRight[19:0]
        // through.  jb_af1c F214XB1/XB2 check exactly that, with
        // a CT0101/CT1010 over R 44-63 = IBM 108-127.
        //
        // The MULTIPLIER is taken as the 48-bit accumulator
        // fraction of bits 12-59, as under MULTIPLY, on the
        // reading that p.97 changes only where the product GOES.
        // NOTHING IN F214-X CHECKS THAT, and structurally cannot:
        // every XA sub-test enters with IBM 60-107 already zero
        // (INJ1, which never wrote the right word, still passed
        // XA1's low-half check against zero), and with a zero low
        // half a 96-bit multiplier gives the identical product;
        // XB's accumulator low half is NOT zero but XB inspects
        // only IBM 108-127 and the sign byte. Manual-only until a
        // later block loads the low half with DL and multiplies.
        Word64 accR = accR0;
        // The product is the FP box's, as for `*` above.
        fpc.fpReq = tagged Valid (tagged FpMul FpMulReq { a: acc, b: opnd,
                      normalized: normalized, noisy: noisy, dbl: True });
        FpdResult r = fpRspDouble(fpAns);
        fpc.accLeft = tagged Valid fpdAccLeft(r.res);
        fpc.accRight = tagged Valid fpdAccRight(r.res, accR);
        fpc.accSign = tagged Valid sbWith(accS, r.res.sign, r.res.flags);
        ind = setBit(ind, ind_MOP, 0);
        // The indicators want a 48-bit stand-in; only "is the
        // fraction zero" matters and that is a 96-bit question.
        FpNum rind = fpdHead(r.res);
        rind.frac = (r.res.frac == 0) ? 0 : 48'b1;
        ind = setResultIndicatorsFp(ind, rind);
        ind = setRangeIndicators(ind, fpRangeBits(rind, r.generated, r.propagated));
        ind = setBit(ind, ind_ZM, pack(r.zm));
      end
      fpop_STAR_PLUS: begin // *+ (MULTIPLY AND ADD, pp.98-99)
        // "The operand in the FT register, designated as the
        // multiplicand, is multiplied by the operand specified by
        // the effective address, designated as the multiplier.
        // The product is added to the contents of the
        // accumulator, bits 0-107.  The sum exponent and fraction
        // replace accumulator bits 0-107.  The sign of the sum
        // replaces the accumulator sign, sign byte register bit
        // 4.  Accumulator bits 108-127 remain unchanged."
        //
        // So it is fpMulDouble feeding fpAddDouble, and the
        // manual says so: "the intermediate product fraction
        // remains unnormalized throughout the addition" and
        // "subsequent to the multiplication, an addition is
        // performed similar to that described in ADD DOUBLE".
        //
        // THE ARGUMENT ORDER OF THE MULTIPLY IS LOAD-BEARING, and
        // it is the one place *+ differs from MULTIPLY.  p.99:
        // "When both operands are in the XFP range or both in the
        // XFN range, the product exponent is the exponent of the
        // operand specified by the EFFECTIVE ADDRESS" -- where
        // Fig.32, and so fpMul and D*, give it to the accumulator
        // side.  fpExpRangeWinner resolves a same-range pair to
        // its FIRST argument, so passing (opnd, ftv) is exactly
        // that rule and nothing else in fpMulDouble is
        // asymmetric: the sign is an xor, the fraction a product,
        // and the unflagged exponent a sum.
        //
        // Note this is NOT only a tie-break here.  p.99 gives the
        // effective address the exponent whenever both operands
        // share a flagged range, whatever their magnitudes --
        // which is why the rule cannot be expressed by ordering
        // the arguments to a comparison.
        Word64 accR = accR0;
        FpDouble da = fpdFromAcc(accL, accR, accS);
        FpNum ftv = fpFromWord(factor0);
        // Normalization and noisy mode belong to the ADDITION
        // only: p.99, "the intermediate product fraction remains
        // unnormalized throughout the addition", and noisy's
        // one-bits enter "during the left shifting associated
        // with normalization" of the sum.
        // The product is the FP box's (StretchPAU.bsv), unnormalized as
        // p.99 says; the addition below is still this arm's.
        // SINCE fidelity_plan.md A4 step 3 (2026-11-26) THE ADDITION IS
        // THE UNIT'S TOO: one chained request (FpMulAdd), and fpAns is the
        // sum.  `pauChainMulAdd := False` restores the arm's fpAddDouble.
        FpMulReq  mq = FpMulReq { a: opnd, b: ftv, normalized: False, noisy: False, dbl: True };
        fpc.fpReq = tagged Valid (pauChainMulAdd
                      ? tagged FpMulAdd FpMulAddReq { mul: mq, acc: da,
                                                      normalized: normalized, noisy: noisy }
                      : tagged FpMul mq);
        FpdResult m = fpRspDouble(fpAns);
        FpdResult r = pauChainMulAdd ? m : fpAddDouble(da, m.res, normalized, noisy, False);
        fpc.accLeft = tagged Valid fpdAccLeft(r.res);
        fpc.accRight = tagged Valid fpdAccRight(r.res, accR);
        // The sign byte takes the sum's sign and the ACCUMULATOR's
        // flag bits, as ADD DOUBLE does -- so r.res.flags never
        // reaches storage and m.res.flags (which fpMulDouble takes
        // from its first argument, here the storage operand) is
        // inert.  Said explicitly because it looks like it matters.
        fpc.accSign = tagged Valid sbWith(accS, r.res.sign, sbFlags(accS));
        ind = setBit(ind, ind_MOP, 0);
        FpNum vind = fpdHead(r.res);
        vind.frac = (r.res.frac == 0) ? 0 : 48'b1;
        ind = setResultIndicatorsFp(ind, vind);
        if (r.lc) ind = setBit(ind, ind_LC, 1);
        if (r.ls) ind = setBit(ind, ind_LS, 1);
        if (r.psh) ind = setBit(ind, ind_PSH, 1);
        // p.99's generated/propagated rule falls out of the
        // composition rather than needing code.  "Generated if all
        // operands are initially in the N range" is fpAddDouble's
        // unflagged path (gen from fpMakeExp, propagated False);
        // "or if the intermediate product has a value in the XFN
        // range with a propagated exponent flag while the
        // accumulator operand is in the N range but the sum has EF
        // of 1, ES of 1 owing to final normalization" is its
        // FLAGGED path, where an unflagged survivor still
        // normalizes and fpMakeExp reports the underflow -- and
        // fpRangeBits' propagated arm requires es == 0, so an
        // es == 1 result falls through to the generated one.
        // "All other cases lead to a propagated EF of 1" is
        // r.propagated = (res.ef == 1).  Nothing in F216A checks
        // an indicator, so none of this is covered there.
        ind = setRangeIndicators(ind, fpRangeBits(vind, r.generated, r.propagated));
        // p.99: "If the final result, after addition, is an order
        // of magnitude zero with exponent greater than -1024 this
        // indicator will be turned on, otherwise, if on, it will
        // be turned off."  Unlike MULTIPLY's ZM this carries no
        // `normalized` term.
        ind = setBit(ind, ind_ZM,
                     pack((r.res.frac == 0) && (fpExpFull(vind) > -1024)));
      end
      fpop_E_PLUS: begin // E+ (add to exponent, p.102): the
                        // addressed operand's exponent (its sign
                        // subject to the sign modifiers) is added
                        // to the accumulator's exponent; fraction
                        // and sign of the operand are ignored.
        // NORMALIZATION HERE IS 96-BIT.  p.102: "When normalized
        // operation is specified, the accumulator exponent and
        // fraction bits 12-107 are normalized.  Accumulator bits
        // 108-127 and the sign byte register remain unchanged."
        // jb_af1c F213A12 is what forces it: a high half of
        // 000fffffffff over a low half of ffffffffffff, and after
        // a normalized E+ the listing demands high ffffffffffff
        // (FK57) and LOW fffffffff000 (FK48) -- the twelve
        // leading zeros leave the whole IBM 12-107 fraction,
        // pulling the low half up, and the exponent drops by 12
        // from +1073 to FK57's +1061.  A13 checks it again
        // independently with a shift of 10.  This arm used to
        // normalize {frac, 48'b0} and never wrote addrAccRight.
        Word64 accR = accR0;
        FpDouble da = fpdFromAcc(accL, accR, accS);
        FpDouble v = da; Bool gen = False; Bool prop = False;
        if (da.ef == 1 || opnd0.ef == 1) begin
          // "When the exponents of either or both operands lie in
          // the XFP or XFN range, the rules for exponent handling
          // follow the definitions given under MULTIPLY" -- Fig.32
          // -- and "when either operand has EF of 1, the result
          // will have a propagated EF of 1 and normalization, if
          // specified, is suppressed. In this case the result
          // fraction is the original accumulator fraction."
          //
          // THE RANGE TEST USES THE UNMODIFIED OPERAND. p.102:
          // "the sign modifiers are ignored if either one or both
          // of the exponents are in the XFP or XFN range" -- and
          // es is exactly what separates XFP from XFN, so applying
          // a modifier first would RECLASSIFY the operand and pick
          // the wrong winner.
          //
          // The winner's exponent is taken WHOLE rather than
          // recomputed: routing it through fpMakeExp would
          // re-derive ef/em/es from an integer, and jb_af1c
          // F213A3 pairs the XFP boundary value +2047 with an XFN
          // -2047 precisely there.
          FpNum w = fpExpRangeWinner(fpdHead(da), opnd0);
          v.ef = w.ef; v.em = w.em; v.es = w.es;
          prop = True;
        end else begin
          FpNum oe = opnd0;
          if (absSign == 1) oe.es = 0;
          if (invSign == 1) oe.es = ~oe.es;
          Int#(14) e = signExtend(fpExp(fpdHead(da))) + signExtend(fpExp(oe));
          let {h0, g} = fpMakeExp(e, 48'b0, da.sign, da.flags);
          v.ef = h0.ef; v.em = h0.em; v.es = h0.es; gen = g;
          // "When both operands have EF of 0, the result exponent
          // may have a GENERATED EF of 1. For this case
          // normalization, if specified, occurs if ES is 0 and is
          // suppressed if ES is 1." So a generated EF only
          // suppresses normalization on the NEGATIVE side; the
          // arm previously suppressed it for either sign.
          if (normalized && v.frac != 0 && (v.ef == 0 || v.es == 0)) begin
            let {w96, adj, lc} = fpNormalize96Wide(0, v.frac, True, noisy);
            // fpExpFull, not fpExp: at this point v's exponent may
            // already carry a GENERATED EF (A12's +1073 is held as
            // EF 1 / EM 49), and the shift has to come off the
            // whole value, not off the ten-bit field.
            let {h1, g2} = fpMakeExp(fpExpFull(fpdHead(v)) + adj,
                                     48'b0, v.sign, v.flags);
            v.ef = h1.ef; v.em = h1.em; v.es = h1.es; v.frac = w96;
            gen = gen || g2;
          end
        end
        fpc.accLeft = tagged Valid fpdAccLeft(v);
        fpc.accRight = tagged Valid fpdAccRight(v, accR);
        fpc.accSign = tagged Valid sbWith(accS, v.sign, sbFlags(accS));
        ind = setBit(ind, ind_MOP, 0);
        FpNum vind = fpdHead(v);
        vind.frac = (v.frac == 0) ? 0 : 48'b1;
        ind = setResultIndicatorsFp(ind, vind);
        ind = setRangeIndicators(ind, fpRangeBits(vind, gen, prop));
        ind = setBit(ind, ind_ZM, 0);
      end
      default: ind = setOpInvalid(ind);
    endcase
    return tuple2(ind, fpc);
endfunction

// What a completed instruction hands back to the instruction unit.
// (Declared here, above execute(), because BSV needs a typedef before
// its first use.)
typedef struct {
  HWordAddr next;                              // next instruction address
  Maybe#(Tuple2#(Bit#(4), IndexWord)) idxWrite; // progressive indexing's part 2
  Maybe#(IoXfer) ioStart;                      // an RD/W transfer to service
  Maybe#(XmitXfer) xmitStart;                  // a multi-word TRANSMIT
  // A TRANSMIT THAT MOVED ITS FIRST WORD, and so is charged the transmit
  // loop's time rather than budgetClocks' (StretchXmitTiming.bsv,
  // fidelity_plan.md A7, 2026-11-27): the first word's receiving address
  // and whether the count was immediate.  Invalid for everything else,
  // SWAP and a refused (DS) first word included.
  Maybe#(XmitTiming) xmitTiming;
  // A CROSSING VFL FIELD'S SECOND WORD WHEN THAT WORD IS BELOW 32 (a
  // special register or an index register), 2026-11-17.  The first word
  // went through writeWord in the instruction's own clock; a second
  // writeWord in the same rule is the one-write-per-rule conflict, and
  // writeWordTail drains to core storage only.  So the instruction unit
  // makes this write in an off-pipe rule of its own (rl_tail_write) the
  // next clock, through writeWord and its special-address dispatch,
  // before anything else is armed -- the progressive index write
  // included, which p.22 puts after the VFL part.
  Maybe#(Tuple2#(WordAddr, Word64)) tailWrite;
  // THE BRANCH SUCCEEDED, whatever its target (fidelity_plan.md A7 part
  // 2, 2026-11-28).  StretchCore used to read "taken" off the address,
  // next != the fall-through, so a successful branch to the next
  // instruction counted as no branch at all.  The 7030 does not look at
  // the address: "All successful branch instructions require the fetch
  // of new instructions.  The instructions previously buffered into 1Y
  // and 2Y are invalidated" (Perf. Char. Vol. 1 printed p.3-23 item 6,
  // PDF 41), and Vol. 2's branch page times exactly that case, "each
  // instruction called for a branch to the next instructions" (printed
  // p.104, PDF 111, the CONSEC columns of PDF 112).  True when `next`
  // was set to a branch target (every arm that sets one below), False
  // when the branch was suppressed (EXE, AD, IF) or not successful.
  Bool branched;
  // THE CORE-STORAGE WORD A STORE-ROW INSTRUCTION WROTE IN THIS CLOCK
  // (fidelity_plan.md A9 step 8, 2026-12-04): a TRANSMIT's first word
  // (its receiving address) and RNX's store of the old index word at the
  // old name -- Table A-2's "stores" (Perf. Char. Vol. 1 printed A-10, PDF
  // 69).  Reported in the clock of the write so that the instruction unit
  // can hold it in a store level (StretchCore `storeRowLevels`,
  // StretchStorage captureStore's same-clock contract).  Invalid for
  // every other instruction and when the store was suppressed.
  Maybe#(WordAddr) rowStore;
} ExecDone deriving (Bits, Eq, FShow);

// >>> WHAT execute() HANDS BACK IS A SUM, AND IT USED TO BE SPELLED AS
// A PRODUCT. <<<  This was
//
//     typedef Tuple5#(HWordAddr, Maybe#(Tuple2#(Bit#(4), IndexWord)),
//                     Maybe#(IoXfer), Maybe#(WordAddr),
//                     Maybe#(XmitXfer)) ExecResult;
//
// read through `tpl_1`..`tpl_5`, with a comment explaining that a fifth
// member had been APPENDED rather than inserted so that `needsRead`
// would stay `tpl_4` and no call site would have to change.  That is
// protocol debt describing itself.
//
// THE TUPLE COULD REPRESENT STATES execute() NEVER PRODUCES -- complete
// AND requesting an operand, or an I/O transfer to start alongside an
// unsatisfied read.  The two `return`s at the foot of execute() show
// what it actually produces: one fills four members and leaves
// `needsRead` Invalid; the other sets `next` to `pc` and forces the
// other three to Invalid *because it is a different answer*.
//
// So they are variants.  `NeedOperand` is the address
// `StretchIBox`'s `operandTarget` computes purely; `Complete` carries
// the finished instruction's effects.  The combinations that cannot
// happen are now unrepresentable rather than merely unproduced.
//
// AND THIS IS WHAT UNBLOCKS DELETING THE PROBE.  `docs/ebox_roadmap.md`
// records the measurement: the probe was smuggling TWO answers through
// one `Maybe#(WordAddr)` -- "I need word A", and "I am already
// finished", which AD, OP, DF-suppression and the crossing store can
// each cause.  "Completes immediately" is a real outcome, and it needs
// a variant of its own before the preparation arm can stop asking
// execute() to discover it.
//
// AND A THIRD ANSWER, 2026-11-15: "I NEED THE DIVIDER".  `NeedBox` is
// the NeedOperand bail generalised from a storage word to a multi-cycle
// arithmetic box (the Flute shape: CPU_Stage2 issues `req` to
// RISCV_MBox once, is BUSY while `!valid`, then takes the word).  The
// divide arms return it with the dividend and divisor when execute()'s
// `boxResult` argument is Invalid; mkEBox issues the request to its one
// mkDivBox, holds the instruction exactly as it does for a read, and
// re-runs execute() with the quotient and remainder in `boxResult`.
// THE CONTRACT IS NeedOperand's: nothing is written on the run that
// bails.  It is enforced the same way, too -- the arm sets `needsRead`
// alongside `needsBox`, so every one of the `!isValid(needsRead)`
// guards that already protect a read bail protects this one, and the
// foot of execute() returns NeedBox rather than NeedOperand when
// `needsBox` is Valid.  (The address in that `needsRead` is a
// placeholder and is never used: every consumer between an arm and
// the foot tests validity only.  Checked by grep when this was added.)
//
// TWO BOXES SINCE 2026-11-16: the divider and the DECIMAL ADDER
// (StretchSAU.bsv, mkDecBox).  A request names which box it is for
// and the answer comes back tagged the same way; an arm that asked the
// divider takes `divOf(boxResult)` and one that asked the decimal adder
// `decOf(boxResult)`.  mkEBox remembers which box the held instruction
// waits on (`boxKind`).
//
// THREE SINCE 2026-11-16: the RADIX CONVERTER (StretchSAU.bsv,
// mkCvtBox), for CONVERT DOUBLE; an arm that asked it takes
// `cvtOf(boxResult)`.
//
// FOUR SINCE 2026-11-18: the VFL ARITHMETIC BOX (StretchSAU.bsv,
// mkVflBox), vflIntOp's datapath moved out class by class; stage 1 is
// the binary multiply of `*` and `*+`.  An arm that asked it takes
// `vflOf(boxResult)`.
//
// FIVE SINCE 2026-11-19: the FLOATING-POINT BOX (StretchPAU.bsv,
// mkFpBox), fpArithClass's datapath moved out class by class; stage 1 is
// the multiply of `*`, `D*` and `*+`.  An arm that asked it takes
// `fpOf(boxResult)`.  boxKindOf is Bit#(3) for it, and mkEBox's
// `boxKind` with it.
//
// THREE OF THE FIVE ARE ONE UNIT SINCE 2026-11-25 (fidelity_plan.md A3
// half (a)): the decimal adder, the converter and the VFL multiplier are
// the three request classes of mkSAU (StretchSAU.bsv), one module with
// one state machine.  The tags below and boxKindOf's numbers are KEPT
// per class: the arms read their answers by class, and StretchCore's
// boxReleases releases the level for the adder (1) and the multiplier
// (3) but not the converter (2).  mkEBox maps 1, 2 and 3 to the one
// unit's request, responseReady and response.
typedef union tagged {
  DivReq BoxDiv;
  DecReq BoxDec;
  CvtReq BoxCvt;
  VflReq BoxVfl;
  FpReq  BoxFp;
} BoxReq deriving (Bits, Eq, FShow);

typedef union tagged {
  DivRsp RspDiv;
  DecRsp RspDec;
  CvtRsp RspCvt;
  VflRsp RspVfl;
  FpRsp  RspFp;
} BoxRsp deriving (Bits, Eq, FShow);

function Maybe#(FpRsp) fpOf(Maybe#(BoxRsp) r);
  if (r matches tagged Valid (tagged RspFp .d)) return tagged Valid d;
  else return tagged Invalid;
endfunction

function Maybe#(VflRsp) vflOf(Maybe#(BoxRsp) r);
  if (r matches tagged Valid (tagged RspVfl .d)) return tagged Valid d;
  else return tagged Invalid;
endfunction

function Maybe#(CvtRsp) cvtOf(Maybe#(BoxRsp) r);
  if (r matches tagged Valid (tagged RspCvt .d)) return tagged Valid d;
  else return tagged Invalid;
endfunction

// The converter's binary-to-decimal answer is 32 digits; every arm keeps
// the low twenty-four (96 bits) -- DCV's "maximum of 24 significant
// digits" (printed p.74), and more than CV's 48 bits or LCV's and
// LTRCV's 64 can make -- and counts the significant ones for Partial
// Field: the position of the highest non-zero digit, as the inline
// binaryToBcd counted them.
Bit#(128) cvtMask96 = (128'd1 << 96) - 1;
function Bit#(7) cvtSigDigits(Bit#(128) dig);
  Bit#(7) nd = 0;
  for (Integer k = 0; k < 24; k = k + 1)
    if (dig[4*k+3:4*k] != 4'd0) nd = fromInteger(k) + 1;
  return nd;
endfunction

// Which box a request is for: 0 the divider, 1 the decimal adder, 2 the
// radix converter, 3 the VFL arithmetic box, 4 the floating-point box.
function Bit#(3) boxKindOf(BoxReq r);
  case (r) matches
    tagged BoxDec .*: return 1;
    tagged BoxCvt .*: return 2;
    tagged BoxVfl .*: return 3;
    tagged BoxFp  .*: return 4;
    default:          return 0;
  endcase
endfunction

function Maybe#(DivRsp) divOf(Maybe#(BoxRsp) r);
  if (r matches tagged Valid (tagged RspDiv .d)) return tagged Valid d;
  else return tagged Invalid;
endfunction

function Maybe#(DecRsp) decOf(Maybe#(BoxRsp) r);
  if (r matches tagged Valid (tagged RspDec .d)) return tagged Valid d;
  else return tagged Invalid;
endfunction

typedef union tagged {
  ExecDone Complete;
  WordAddr NeedOperand;
  BoxReq   NeedBox;
} ExecDispatch deriving (Bits, Eq, FShow);

// ---------------------------------------------------------------------
// VFL INTEGER ARITHMETIC (binary mode only; decimal is out of scope,
// see file header), lifted whole out of execute().
//
// The boundary was measured before it was cut, as with the two Fp
// classes.  Over 300 lines this arm touches, of execute()'s own
// locals, exactly three: needsRead, vflPending and ind -- so those
// three are the return channel and nothing else crosses.  It never
// mentions doIdxWrite, idxWriteVal, ioStart, io., next, fallthrough,
// pc or len; of storage it uses only readIndex and writeWord.
//
// needsRead is read as well as written here (the trailing
// progressive-index block is guarded on `!isValid(needsRead)`, so an
// arm that has already asked for a read suppresses it), which is why
// it is threaded through rather than merely returned.
//
// SINCE A2 (2026-11-24) IT WRITES NOTHING.  Its opcode arms are family
// functions (vflLoadAddFamily ... vflDecimalFamily, below VflArm), each a
// plain function returning its writes as a VflCommit; vflIntOp keeps the
// shared preamble, the dispatch, the unimplemented-code arm (its $display
// is the one Action left) and the progressive-index block, and hands the
// commit back in VflOutcome.commit for execute() to apply.
// ---------------------------------------------------------------------
typedef struct {
  Maybe#(WordAddr) needsRead;
  Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending;
  Word64 ind;
  // THE CONNECTIVE COUNTS, RETURNED RATHER THAN WRITTEN.  Word 7 is
  // reachable two ways inside one rule -- writeWord's addr-7 case
  // (how the floating-point division arms put the left-zeros count
  // there, and where an ordinary store to word 7 lands) and the
  // connective's own counters -- and bsc cannot order those through
  // writeWord's address dispatch; it calls them a conflict in
  // rl_au_remove however the register is split or its ports are
  // assigned.  Handing the value back lets the caller do the single
  // write AFTER connectiveOp has finished all of its own, which is
  // unambiguous to the scheduler and is also what Reference Manual
  // printed p.76 asks for: "The counts are set AT THE END of the
  // connective operations, so their previous values may be used as
  // operands in the operation."
  //
  // vflIntOp shares this type; of its arms only LOAD TRANSIT AND SET
  // (and decimal *, *+, /, which are its action) sets the counts --
  // printed p.67, the effective offset to the all-ones counter and two
  // bits of the left zeros counter.
  Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts;
  // "I need the divider" -- see ExecDispatch's NeedBox.  When Valid,
  // needsRead is Valid too (a placeholder), so the bail is suppressed
  // by the same guards a read bail is.  Only vflIntOp's divide arm
  // sets it.
  Maybe#(BoxReq) needsBox;
  // A crossing store's second word when it is below 32: see ExecDone.
  Maybe#(Tuple2#(WordAddr, Word64)) tailWrite;
  // Everything else the instruction writes (VflCommit); execute()
  // applies it with commitVfl.
  VflCommit commit;
} VflOutcome;

// ---------------------------------------------------------------------
// >>> THE VFL FAMILIES AS FUNCTIONS (fidelity_plan.md A2, 2026-11-24). <<<
// vflIntOp was one 2200-line ActionValue whose thirteen opcode arms
// wrote the accumulator, the factor, the remainder, the transit word and
// storage directly.  Each family is now a plain function -- no Action;
// it may READ storage through `st`'s value methods (readAcc, readFactor,
// protViolates), as readAcc itself does -- that takes what vflIntOp's
// preamble computed (VflCtx) and the running state of the call (VflArm),
// and returns that state with its writes in `commit` (VflCommit, above).
// vflIntOp dispatches on the opcode and hands the commit back in
// VflOutcome; execute() applies it.
//
// THE ARM BODIES MOVED VERBATIM.  Each family function first binds the
// names the arms used as vflIntOp locals (vi, ea, len_, needsRead, ind,
// ...), so an arm's text is the text it had inside vflIntOp, except
// where it wrote: `writeAcc(st, v)` became `vc = vcAcc(vc, accSb, v)`,
// and so on, one line for one line.
// ---------------------------------------------------------------------
typedef struct {
  Bit#(6) opKey;        // the code vflIntOp dispatches on (LTRS for decimal *, *+, /)
  VflInstr vi;
  Vector#(NPrefetch, Word64) prefetch;
  Bit#(2) prefetchCount;
  Maybe#(BoxRsp) boxResult;
  Bool radixConv;
  Bool isProgressive;
  Bit#(7) len_;
  Bit#(4) bsz;
  Bool immediate;
  IndexWord xIdx;
  BitAddr ea;
  Bit#(8) offSh;
  IndexWord vflPx1;
  Bool vflNeedsRefill;
} VflCtx;

typedef struct {
  Maybe#(WordAddr) needsRead;
  Maybe#(BoxReq) needsBox;
  Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending;
  Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts;
  Maybe#(Tuple2#(WordAddr, Word64)) tailWrite;
  Word64 ind;
  Bool vflOk;
  Bit#(2) vflReadsUsed;
  Bool vflWriteArmHandled;
  VflCommit commit;
} VflArm;

// ---------------------------------------------------------------------
// THE VFL OPERAND FETCH, ONCE (2026-11-18, plan §1c step 5e stage 2).
// Nine of vflIntOp's arms -- L/LWF, +/+MG, *, LFT/*+, /, KR/KFR, LCV,
// LTRCV, and LTRS (which also serves decimal *, *+ and /) -- began with the same 22-line ladder, verbatim: an immediate
// operand is the address field itself; otherwise the field is taken from
// the words the look-ahead or earlier bails have collected, one word if
// it does not cross a word boundary and two if it does, and a field not
// yet in hand names the word to read next.  It is pure (no storage, no
// Action), so it is a function and not a box; lifting it out changes no
// hardware, only how often it is written down.
//
// THE CONTRACT EACH CALL SITE KEEPS, which is what the inlined ladder did:
//   * `raw` is the field when it is in hand and 0 when it is not;
//   * `used` is how many prefetch slots the field took (1 or 2), and 0
//     for an immediate operand or a field not yet in hand -- vflReadsUsed's
//     initial value, so the caller may assign it unconditionally;
//   * `read` is Valid with the word to read when the field is not in
//     hand: the first word, or the second of a crossing field once the
//     first is in prefetch[0].  The caller sets needsRead only then, so a
//     needsRead an earlier step set is never cleared.
// connectiveOp's C/CT/CM main path uses it too (2026-11-19): its ladder
// was the same one, written a tenth time.
// ST and M+ do not use it: their RMW reads are interleaved with the store
// (their arms say why), in the one order vflRmwNextRead states.
// ---------------------------------------------------------------------
typedef struct {
  Bit#(64)         raw;
  Bit#(2)          used;
  Maybe#(WordAddr) read;
} VflFetch;

function VflFetch vflFetchOperand(Bool immediate, BitAddr ea, Bit#(7) len_,
                                  Vector#(NPrefetch, Word64) prefetch,
                                  Bit#(2) prefetchCount);
  VflFetch f = VflFetch { raw: 0, used: 0, read: tagged Invalid };
  if (immediate)
    f.raw = immediateOperand(ea, len_);
  else begin
    WordAddr w0  = baWord(ea);
    Bit#(6)  off = baBit(ea);
    if (!fieldCrosses(ea, len_)) begin
      if (prefetchCount >= 1) begin
        f.raw  = extractFieldBits(prefetch[0], 0, off, len_);
        f.used = 1;
      end else
        f.read = tagged Valid w0;
    end else begin
      if (prefetchCount >= 2) begin
        f.raw  = extractFieldBits(prefetch[0], prefetch[1], off, len_);
        f.used = 2;
      end else if (prefetchCount == 1)
        f.read = tagged Valid (w0 + 1);
      else
        f.read = tagged Valid w0;
    end
  end
  return f;
endfunction

// ---------------------------------------------------------------------
// THE READ-MODIFY-WRITE ORDER OF READS, ONCE (2026-11-19, plan §1c step
// 5e).  The arms that write their field back -- ST and SRD (three
// ladders, by crossing and refill), M+/M+MG/M+1, and the CM connective's
// refill path -- read their words in one order: the field's first word,
// its second if the field crosses, then the progressive refill word, and
// write only when all are in hand (vflWriteArmHandled's reason).  Each
// wrote the same choice of the next word to read; this is it.  `have` is
// prefetchCount, and the caller asks only while `have` is below
// vflRmwNeed's count, so the refill address is never chosen for a field
// word.  Pure, like vflFetchOperand: a function, not a box.
// ---------------------------------------------------------------------
function Bit#(2) vflRmwNeed(Bool crosses, Bool refill) =
  (crosses ? 2 : 1) + (refill ? 1 : 0);

function WordAddr vflRmwNextRead(Bit#(2) have, WordAddr w0, Bool crosses,
                                 WordAddr refill) =
  (have == 0) ? w0 : (have == 1 && crosses) ? (w0 + 1) : refill;

// THE LOAD AND ADD FAMILY (A2): L, LWF, + and +MG, moved verbatim from
// vflIntOp.  Writes: the accumulator (VflCommit's trio).
// >>> THE PASSES mkSAU STEPS FOR L, LWF, + AND +MG (fidelity_plan.md A3
// (b), 2026-11-25). <<<  SauAddSteps (StretchSAU.bsv) from the field as
// carried: the data bytes x/y and the sign byte's pass (StretchVFL's
// vflBytes, the count eboxClocks' row uses), where the carry is looked at
// after the field (Table 3's z), and the bytes below it (os/r, for the
// recomplement).  Binary: the data's top bit is the offset plus x, and
// os/r is the offset in 8-bit bytes, rounded up.  Decimal: the offset is
// a whole digit (printed p.57, its two low-order bits ignored), the data
// is x/y digits from there, and os/r is the offset in 4-bit bytes.
function SauAddSteps vflBinAddSteps(VflCtx cx, Bool mg);
  VflBytes vb = vflBytes(cx.len_, cx.bsz, cx.vi.m.unsign == 0, False);
  return SauAddSteps { passes: vb.b0 + vb.s, top: cx.offSh + vb.x,
                       osb: (cx.offSh + 7) >> 3, b0: vb.b0, mg: mg,
                       cls: SauStAdd, early: False };
endfunction

function SauAddSteps vflDecAddSteps(VflCtx cx, Bit#(8) offDec, Bool mg);
  VflBytes vb = vflBytes(cx.len_, cx.bsz, cx.vi.m.unsign == 0, True);
  Bit#(8) od = offDec >> 2;
  return SauAddSteps { passes: vb.b0 + vb.s, top: od + vb.b0,
                       osb: od, b0: vb.b0, mg: mg,
                       cls: SauStAdd, early: False };
endfunction

// >>> THE PASSES mkSAU STEPS FOR THE OTHER DECIMAL CLASSES (fidelity_plan.md
// A3 (b) step 2 on, 2026-11-25). <<<  The M+ family's, the K family's and
// SRD's round's requests carry the field COMPACTED: digit 0 of `a` and `b`
// is the field's low digit (decCompact), so the field's data digits are
// 0 .. x/y - 1 and the carry is looked at from digit x/y (`top`).  The
// passes are the field's data bytes and its sign byte's (vflBytes, the
// count eboxClocks' rows use).  `cls` names the Table 3 equation
// (StretchSAU's SauStepCls); `early` is the compare's sign decision.
function SauAddSteps vflDecFieldSteps(VflCtx cx, SauStepCls cls, Bool early);
  VflBytes vb = vflBytes(cx.len_, cx.bsz, cx.vi.m.unsign == 0, True);
  return SauAddSteps { passes: vb.b0 + vb.s, top: vb.b0, osb: 0, b0: vb.b0,
                       mg: False, cls: cls, early: early };
endfunction

function VflArm vflLoadAddFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b000101, 6'b100101: begin // L (Load), LWF -- first arm converted to the
            // prefetch/bail-out staging (docs/phase2_arm_inventory.md).
            // Every other arm below still calls readField/readHW/
            // maybeRefill directly (the OLD, still-synchronous
            // st.readWord path) -- unconverted, unaffected, working
            // exactly as before.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            // >>> DECIMAL LOAD AND LOAD WITH FLAG, 2026-11-16: AN ADD TO
            // ZERO, THROUGH mkDecBox. <<<  Reference Manual printed p.61:
            // "The numeric part of the addressed operand is placed in the
            // accumulator as specified by the offset", modifiers "as in
            // ADD"; printed p.58: only each byte's four low-order bits,
            // "the accumulator is always composed of integral 4-bit
            // bytes"; printed p.57: the offset is "a multiple of four by
            // ignoring the two low-order bits".  PF "as in ADD" (p.60):
            // digits overlapping the left end are dropped and PF comes on.
            //
            // WHY THE ADDER, AND NOT WIRES: C22-6578 printed p.14's
            // Method 4 says "The decimal load operation behaves like a
            // decimal 'add to zero' operation", and printed p.15, comment
            // (b), says what that does to a byte that is not a digit: "In
            // the decimal load the 4-bit bytes will not be altered if they
            // contain what appears to be decimal information.  Otherwise,
            // carry propagation and assimilation will occur.  The byte
            // (1 1 1 1)2, for instance, will become (0101)2 with a carry
            // to the higher byte."  So the operand goes to the box with a
            // zero accumulator, and mkDecBox's digit step (15 -> 5, carry
            // one) is that sentence.  The box is asked once every read,
            // the refill included, is in hand: the accumulator write
            // commits on the run that makes it (see + below).
            if (!isValid(needsRead) && vi.m.decimal == 1) begin
              SM128 sm = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              Bit#(8) offDec = offSh & 8'hFC;
              match {.ldDig, .ldHi} = decCompact(sm.mag[63:0], bsz);
              Bool ldPf = ldHi || (offDec != 0 && (ldDig >> (8'd128 - offDec)) != 0);
              if (vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
                // the trailing block asks for the refill word (or refuses)
              end else if (decOf(boxResult) matches tagged Valid .dr) begin
                SM128 shifted = SM128 { sign: sm.sign, mag: dr.r };
                Bit#(3) flags = immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign);
                vc = vcAccFlags(vc, accSb, shifted, (vi.code == 6'b100101) ? flags : 0);
                ind = setDataFlagsF(ind, flags);
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, shifted);
                if (ldPf) ind = setBit(ind, ind_PF, 1);
              end else begin
                needsBox  = tagged Valid (tagged BoxDec DecReq { a: 0, b: ldDig << offDec, sub: False, binary: False,
                                                                 steps: vflDecAddSteps(cx, offDec, False) });
                needsRead = tagged Valid 0;
              end
            end else if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 sm = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              // PF "as in ADD" (printed p.61; p.60's rule), 2026-11-16:
              // the operand shifted wide, any bit past the left end
              // dropped and reported (decks/vfl_binary_add_indicators.strap
              // B11, B12).  Until then the shift dropped them silently.
              Bit#(256) ldWide = zeroExtend(sm.mag) << offSh;
              SM128 shifted = SM128 { sign: sm.sign, mag: truncate(ldWide) };
              // Printed p.57: LOAD WITH FLAG places the flag bits in the
              // three rightmost bits of the sign byte register, and LOAD
              // sets those three positions to zero.
              Bit#(3) flags = immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign);
              vc = vcAccFlags(vc, accSb, shifted, (vi.code == 6'b100101) ? flags : 0);
              ind = setDataFlagsF(ind, flags);
              ind = setBit(ind, ind_MOP, 0);
              ind = setResultIndicatorsF(ind, shifted);
              if ((ldWide >> 128) != 0) ind = setBit(ind, ind_PF, 1);
            end
          end
          6'b000001, 6'b100001: begin // + (Add) and +MG (Add to Magnitude)
            // "-" is + with invert=1, and "-MG" is +MG with invert=1.
            // Same prefetch/bail-out shape as L above.
            //
            // ADD TO MAGNITUDE, Reference Manual printed p.60, and
            // like its to-memory twin it is three sentences:
            //
            //   "The addressed operand is algebraically added to the
            //   MAGNITUDE of the contents of the accumulator with
            //   specified offset.  **The accumulator operand is
            //   assumed positive for purposes of the addition
            //   itself.**  If the result is positive, the sum is
            //   placed into the accumulator.  **If the result is
            //   negative, the ENTIRE ACCUMULATOR IS CLEARED TO
            //   ZERO.**  In either case the content of the
            //   accumulator sign byte register is not changed."
            //
            // Modifiers and indicators, printed p.61: "Unsigned;
            // Negative Sign; Radix.  These modifiers operate as in
            // ADD", and "Lost Carry (LC); Partial Field (PF); Data
            // Flags (TF, UF, VF); To-Memory Operation (MOP);
            // Arithmetic Result (RLZ, RZ, RGZ, RN) ... set as in
            // ADD".  So unlike M+MG, the negative sign modifier here
            // belongs to the STORAGE operand -- p.60 under ADD:
            // "This modifier designates whether the sign of the
            // storage operand is taken as-is or is inverted" -- and
            // that is the half of printed p.57's table headed
            // TO-ACCUMULATOR OPERATION.  fieldToSM already applies
            // it, so nothing changes on that side.
            //
            // FIGURE 12 ON p.61 IS THE PROOF, and it is IBM's own
            // worked example rather than my reading of the prose.
            // "Given two 64-bit unsigned binary numbers x and y, put
            // the larger of the two in the accumulator":
            //
            //     L  (BU, 64, 8), X, 0
            //     -MG(BU, 64, 8), Y, 0     note 1
            //     +  (BU, 64, 8), Y, 0     note 2
            //
            //   note 1: result is x-y if x >= y, 0 if x < y
            //   note 2: result is x   if x >= y, y if x < y
            //
            // Note 1 is the whole operation: the accumulator's
            // magnitude |x| plus the inverted storage operand -y,
            // clamped to zero when that goes negative.  The deck
            // decks/plus_mg.strap runs Figure 12 itself.
            //
            // "ENTIRE ACCUMULATOR" MEANS ENTIRE, including the bits
            // below the offset, which is why this clears `mag`
            // outright rather than masking a field.  p.60 says the
            // same thing about ADD two paragraphs earlier: "all
            // add-type operations operate upon the contents of the
            // entire accumulator ... When this occurs, the whole
            // contents of the accumulator may be changed, including
            // the part below the offset."
            Bool magnitude = (vi.code == 6'b100001);
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && vi.m.decimal == 1) begin
              // >>> DECIMAL ADD AND ADD TO MAGNITUDE, 2026-11-16. <<<
              // Reference Manual printed p.60 (PDF 63), ADD, Radix: "In
              // decimal arithmetic, four-bit bytes are used, only the four
              // low-order bits of each byte in the addressed operand
              // participate in the operation, and a carry occurs from one
              // byte to the next when a sum byte exceeds 9.  In decimal
              // operations, the two low-order bits of the effective
              // offset are ignored and considered zero."  Indicators,
              // same page: "Lost Carry (LC).  This indicator is actuated
              // if information is lost because a carry attempts to
              // propagate beyond the left end of the accumulator.
              // Partial Field (PF).  This indicator is turned on if
              // significant bits of the data field from storage overlap
              // the left end of the accumulator ... the high-order bits
              // of the result are dropped.  A partial field condition
              // will not cause a lost carry indication."  (The BINARY
              // arm below sets both by the same rule since 2026-11-16.)
              //
              // THE SUM IS mkDecBox's (StretchSAU.bsv), asked for by
              // the NeedBox bail once every word this instruction reads
              // is in hand -- INCLUDING a progressive refill: the
              // accumulator write below commits on the run that makes
              // it, so the box is asked only on a run that cannot bail
              // again afterwards.  (With a refill still to come this run
              // does nothing and the trailing block asks for the word;
              // with a crossing field AND a refill the trailing block
              // refuses the operation with OP, before anything is
              // written.)
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              Bit#(8) offDec = offSh & 8'hFC;
              match {.dDig, .dHi} = decCompact(opnd.mag[63:0], bsz);
              Bit#(128) dSh = dDig << offDec;
              Bool dPf = dHi || (offDec != 0 && (dDig >> (8'd128 - offDec)) != 0);
              SM128 acc = readAcc(st);
              SM128 accUsed = magnitude ? SM128 { sign: 0, mag: acc.mag } : acc;
              Bool dSub = (accUsed.sign != opnd.sign);
              if (vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
                // the trailing block asks for the refill word (or refuses)
              end else if (decOf(boxResult) matches tagged Valid .dr) begin
                // smAdd's sign rule, in the box's terms (StretchDecBox's
                // header): like signs keep the accumulator's; unlike signs
                // keep it when |acc| >= |operand| -- so an all-zero sum
                // keeps it, p.60's "the sign remains as it was" -- and
                // take the operand's otherwise.
                SM128 sum = SM128 { sign: (!dSub || dr.carry) ? accUsed.sign : opnd.sign,
                                    mag: dr.r };
                SM128 stored = magnitude
                  ? SM128 { sign: acc.sign, mag: (sum.sign == 0) ? sum.mag : 0 }
                  : sum;
                vc = vcAcc(vc, accSb, stored);
                ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, stored);
                if (!dSub && dr.carry) ind = setBit(ind, ind_LC, 1);
                if (dPf) ind = setBit(ind, ind_PF, 1);
              end else begin
                needsBox  = tagged Valid (tagged BoxDec DecReq { a: accUsed.mag, b: dSh, sub: dSub, binary: False,
                                                                 steps: vflDecAddSteps(cx, offDec, magnitude) });
                needsRead = tagged Valid 0;
              end
            end else if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              // PARTIAL FIELD AND LOST CARRY, 2026-11-16 (this arm set
              // neither until then; the decimal arm above did).  printed
              // p.60, ADD: PF "is turned on if significant bits of the
              // data field from storage overlap the left end of the
              // accumulator ... the high-order bits of the result are
              // dropped.  A partial field condition will not cause a lost
              // carry indication.  However, both conditions may arise
              // during the execution of a single instruction"; LC "is
              // actuated if information is lost because a carry attempts
              // to propagate beyond the left end of the accumulator".
              // printed p.61 sets both for +MG "as in ADD".  So PF is
              // judged on the operand shifted WIDE, and LC on the carry
              // out of the 128-bit sum of what is left -- a like-signed
              // add, since an unlike-signed one is a subtraction and
              // cannot carry out (decks/vfl_binary_add_indicators.strap
              // B5-B10).
              // The rule is binAccAdd's (StretchALU.bsv), shared with *+;
              // the sum itself is now mkDecBox's (below).
              SM128 acc = readAcc(st);
              // "assumed positive for purposes of the addition itself"
              SM128 accUsed = magnitude ? SM128 { sign: 0, mag: acc.mag } : acc;
              // THE SUM IS THE SERIAL ADDER'S, mkDecBox in BINARY mode
              // (2026-11-19, plan §1c step 5e stage 3).  Buchholz printed
              // p.208: "variable-field-length (binary or decimal) add
              // operations ... are executed by the serial unit", and
              // p.209: "A decimal-correction circuit is switched into the
              // data path when decimal addition or subtraction is
              // specified" -- one adder, so the binary add asks the box
              // the decimal arm above asks, with the correction off.  The
              // alignment and PF stay here (binAlign, binAccAdd's first
              // half); the box adds magnitudes, complementing for unlike
              // signs, and its carry gives smAdd's sign rule and the LC:
              // like signs, the carry out of bit 127; unlike, True iff
              // acc >= operand, which keeps the accumulator's sign.
              // binAccAdd itself stays for *+ (its sum follows the
              // multiply box's answer, and a second box trip would lose
              // the product the PF is judged on).
              match {.addSh, .bPf} = binAlign(opnd, offSh);
              Bool bSub = accUsed.sign != addSh.sign;
              if (decOf(boxResult) matches tagged Valid .br) begin
                SM128 sum = SM128 { sign: (!bSub || br.carry) ? accUsed.sign : addSh.sign,
                                    mag: br.r };
                Bool bLc = !bSub && br.carry;
                // "If the result is positive, the sum is placed into
                // the accumulator.  If the result is negative, the
                // entire accumulator is cleared to zero.  In either
                // case the content of the accumulator sign byte
                // register is not changed."  The sign kept is the
                // accumulator's own, both ways -- which also satisfies
                // p.60's closing rule, "on any operation in which the
                // result in the accumulator is all zero, the sign
                // remains as it was before the operation began".
                SM128 stored = magnitude
                  ? SM128 { sign: acc.sign,
                            mag: (sum.sign == 0) ? sum.mag : 0 }
                  : sum;
                vc = vcAcc(vc, accSb, stored);
                // "set according to the contents of the ENTIRE
                // accumulator when the operation is complete" (p.60,
                // Arithmetic Result).  A cleared accumulator whose sign
                // byte stays minus reads RZ AND RN: printed p.47's RN is
                // "negative whether zero or not".  (Until 2026-11-16 this
                // comment argued the opposite, that "the sign remains as
                // it was" required RN off; that sentence is about the
                // sign kept, not the indicator, and the decimal arm's
                // A10 already pinned RZ RN for the same case.)
                ind = setResultIndicatorsF(ind, stored);
                if (bLc) ind = setBit(ind, ind_LC, 1);
                if (bPf) ind = setBit(ind, ind_PF, 1);
              end else begin
                needsBox  = tagged Valid (tagged BoxDec DecReq { a: accUsed.mag, b: addSh.mag,
                                                                 sub: bSub, binary: True,
                                                                 steps: vflBinAddSteps(cx, magnitude) });
                needsRead = tagged Valid 0;
              end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE COMPARE FAMILY (A2, with load and add): K, KF, KE, KFE, KR and KFR,
// moved verbatim from vflIntOp.  Writes: none (indicators only).
function VflArm vflCompareFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b010001, 6'b110001,  // K (Compare), KF (Compare Field)
          6'b010011, 6'b110011,  // KE, KFE (Compare [Field] if Equal)
          6'b010101, 6'b110101: begin // KR, KFR (Compare [Field] for Range)
            // >>> KE, KFE, KR AND KFR SHARE THIS ARM, 2026-11-16 (G2.3
            // stage 2), BOTH RADICES. <<<  Reference Manual printed
            // pp.65-67, read in the page images.  COMPARE IF EQUAL (p.65):
            // "If the accumulator-equal indicator is off when this
            // operation is interpreted, the comparison is not performed
            // and the comparison result indicators are not changed.
            // Otherwise, the operation is executed exactly as is
            // COMPARE."  COMPARE FOR RANGE (p.66): "If the
            // accumulator-high indicator is off when this operation is
            // interpreted, the comparison is performed and the comparison
            // result indicators are not changed.  Otherwise, the
            // operation is identical to COMPARE except for the setting of
            // the comparison result indicators.  If the accumulator
            // operand is equal to or higher than the storage operand, the
            // accumulator-high indicator is left on.  If the accumulator
            // operand is less than the storage operand, the AE indicator
            // is turned on, and AH is turned off."  KFE and KFR are the
            // same on COMPARE FIELD (pp.66-67).  The data flags and MOP
            // are "set as in COMPARE" in every case -- the condition
            // guards only the comparison result indicators -- which is
            // how KE's "comparison is not performed" is read here: the
            // operand is still fetched (its flags are reported) and the
            // result is not used.  CHOSEN; no page says whether a KE with
            // AE off sets the data flags.
            //
            // The codes' low bits: bit 1 (code 0100x1x) marks the
            // conditional ones, and KE/KR differ in bit 2 -- 010011 KE,
            // 010101 KR (strap/opcodes.py, from the pocket card).
            // -> AL/AE/AH.  Same prefetch/bail-out shape as L above.
            //
            // COMPARE FIELD, Reference Manual printed p.65, verbatim:
            //
            //   "A field in the accumulator is algebraically compared
            //   with the addressed operand.  **This accumulator field
            //   is the same length in bytes as the field from storage
            //   exclusive of the sign byte**, and its location is
            //   specified by the offset in the usual manner.  **The
            //   actual accumulator sign is not used by the operation.
            //   A positive sign is assumed for the accumulator
            //   field.**  The sign of the storage field is used as
            //   modified by the sign modifiers.  The comparison
            //   result indicators are set to describe the accumulator
            //   field as compared with the storage field.  Neither
            //   operand is changed by the operation.  The arithmetic
            //   result indicators are not affected."
            //
            // AND THE PROGRAMMING NOTE ON THE SAME PAGE IS THE WHOLE
            // DIFFERENCE FROM K: "The field comparison operations are
            // the only arithmetic operations that do not treat the
            // entire accumulator contents as a single quantity.
            // Comparisons are made between fields of equal length in
            // numeric bytes.  For this reason, **no indication is
            // given in these operations if there is a one-bit in the
            // accumulator to the left of the field** which is being
            // compared with the storage operand."
            //
            // So K takes everything left of the offset with its real
            // sign; KF takes a bounded field with a forced positive
            // sign and ignores whatever is above it.
            //
            // ARRIVED VIA MCP, printed p.17 line 30: "KF(BU,48),
            // X IOCD" -- the compare that decides whether a card
            // image IS an IOCD card, and so the first of the two
            // operations standing between MCP and knowing what
            // devices it has (docs/boot_plan.md A2).
            Bool fieldCmp = (vi.code[5] == 1);
            Bool condEq    = (vi.code[4:0] == 5'b10011);   // KE, KFE
            Bool condRange = (vi.code[4:0] == 5'b10101);   // KR, KFR
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              SM128 acc = readAcc(st);
              Cmp3 c = CmpEqual;
              if (fieldCmp) begin
                // "the same length in bytes as the field from storage
                // EXCLUSIVE OF THE SIGN BYTE" -- and fieldToSM has
                // already stripped that byte off `opnd.mag`, so the
                // two numeric parts are the same width by
                // construction.  A length at or below the sign byte
                // leaves no numeric part at all; comparing zero
                // against zero is what that degenerates to and the
                // guard keeps the subtraction from wrapping.
                Bit#(7) numBits = (vi.m.unsign == 1) ? len_
                                : ((len_ > zeroExtend(bsz)) ? (len_ - zeroExtend(bsz)) : 0);
                // numBits is at most `len_`, and effLength caps that
                // at 64, so a 128-bit mask never saturates and needs
                // no guard.
                Bit#(128) nmask = (128'b1 << numBits) - 1;
                // "A positive sign is assumed for the accumulator
                // field", and the mask is what implements "no
                // indication is given ... if there is a one-bit in
                // the accumulator to the left of the field".
                SM128 accF = SM128 { sign: 0, mag: (acc.mag >> offSh) & nmask };
                c = smCompare(accF, opnd);
              end else begin
                // COMPARE, p.65: "The contents of the accumulator
                // **LEFT OF THE SPECIFIED OFFSET** are algebraically
                // compared with the addressed operand.  **The bits to
                // the right of the offset do not participate in the
                // comparison.**"
                //
                // This arm used to shift the OPERAND left by the
                // offset and compare it against the whole
                // accumulator.  That gives the same answer whenever
                // the accumulator's low `offset` bits are zero, and a
                // different one when they are not: those bits then
                // break a tie the page excludes them from.  Measured,
                // accumulator 0x101 against an eight-bit 1 at offset
                // 8 -- the manual says equal, the old code said the
                // accumulator was high.
                //
                // NOTHING IN THE SUITE CAUGHT IT and nothing could:
                // at offset 0, or whenever the high parts already
                // differ, the two readings agree, and that covers
                // every K in several hundred listing-verified
                // sections.  decks/compare_offset.strap was written
                // to FAIL first and did.
                //
                // The same page's other clause needs no code: "if
                // the field length and offset are such that
                // high-order positions of the storage field compare
                // with positions to the left of the left end of the
                // accumulator, the accumulator field is extended by
                // adding zeros to its left" -- which a 128-bit
                // magnitude does for free.
                SM128 accSh = SM128 { sign: acc.sign, mag: acc.mag >> offSh };
                c = smCompare(accSh, opnd);
              end
              // >>> DECIMAL K, KF, KE, KFE, KR, KFR, 2026-11-16. <<<
              // "Radix.  These modifiers operate as in ADD" (p.65): four-
              // bit bytes, the offset's two low-order bits ignored.  And
              // the Programming Note, item 4: "The comparison is performed
              // by making a subtraction and testing the result.  A decimal
              // digit with byte size less than four is handled as in any
              // other subtraction."  So the decimal magnitudes go to
              // mkDecBox as a subtraction: no end carry means the
              // accumulator's is the smaller, an all-zero difference means
              // equal.  Signs as smCompare's (p.65 item 1: "+x > +y > +0 =
              // -0 > -y > -x").  Compare writes no storage and no
              // accumulator, so the box may be asked on any run that has
              // the operand; a later refill bail just asks it again.
              Bit#(8) offDec = offSh & 8'hFC;
              match {.kDig, .kHi} = decCompact(opnd.mag[63:0], bsz);
              Bit#(7) kNum = (vi.m.unsign == 1) ? len_
                           : ((len_ > zeroExtend(bsz)) ? (len_ - zeroExtend(bsz)) : 0);
              Bit#(128) kAccMag = fieldCmp
                ? ((acc.mag >> offDec) & decDigitMask(decDigitCount(kNum, bsz)))
                : (acc.mag >> offDec);
              Bit#(1) kAccSign = fieldCmp ? 0 : acc.sign;
              Bool ah0 = (ind[63 - ind_AH] == 1);
              Bool skipCmp = condEq && !(ind[63 - ind_AE] == 1);
              if (vi.m.decimal == 1 && !skipCmp) begin
                Bit#(1) as_ = (kAccMag == 0) ? 0 : kAccSign;
                Bit#(1) bs_ = (kDig == 0 && !kHi) ? 0 : opnd.sign;
                if (decOf(boxResult) matches tagged Valid .kr) begin
                  // magnitude order from the subtraction (a digit beyond
                  // the 32nd makes the storage operand the larger)
                  Cmp3 m = kHi ? CmpLow
                         : (kr.r == 0) ? CmpEqual
                         : kr.carry ? CmpHigh : CmpLow;
                  c = (as_ != bs_) ? ((as_ == 1) ? CmpLow : CmpHigh)
                    : (as_ == 0) ? m
                    : (m == CmpLow) ? CmpHigh : (m == CmpHigh) ? CmpLow : CmpEqual;
                end else begin
                  // STEPPED (fidelity_plan.md A3 (b) step 3, 2026-11-25),
                  // except the immediate compares, whose row takes the
                  // address field's bytes out (eboxClocks) and keeps half
                  // (a)'s contract.  `early`: the signs alone decide it.
                  needsBox  = tagged Valid (tagged BoxDec DecReq { a: kAccMag, b: kDig, sub: True, binary: False,
                                steps: immediate ? sauNoSteps
                                     : vflDecFieldSteps(cx, fieldCmp ? SauStCmpF : SauStCmp, as_ != bs_) });
                  needsRead = tagged Valid 0;
                end
              end
              if (skipCmp) begin
                // KE/KFE with AE off: comparison indicators unchanged
              end else if (condRange && !ah0) begin
                // KR/KFR with AH off: comparison indicators unchanged
              end else if (condRange) begin
                if (c == CmpLow) begin
                  ind = setBit(ind, ind_AE, 1);
                  ind = setBit(ind, ind_AH, 0);
                end
              end else
                ind = setAccCmpIndicatorsF(ind, c);
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE STORE FAMILY (A2), part 1: ST and SRD, moved verbatim from vflIntOp.
// Writes: the field store (VflCommit's store and storeTail).
function VflArm vflStoreFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b001101, 6'b101101: begin // ST (Store) and SRD (Store
            // Rounded) -- prefetch/bail-out shape,
            // inlining writeField's own internal RMW read rather
            // than calling it.
            //
            // >>> SRD IS THIS ARM WITH ONE ADD IN FRONT OF IT, 2026-11-16.
            // <<<  Reference Manual 22-6530-2 printed p.64 (PDF 67), read
            // in the page image: "The field from the accumulator is
            // rounded by adding to its magnitude one-half of the proper
            // radix in the position to the right of the offset. ...  This
            // rounded field replaces the addressed storage field.  If a
            // signed operation is specified, the contents of the
            // accumulator sign byte register replace the rightmost byte
            // ... The contents of the accumulator and the sign byte
            // register are not changed by this operation.  The
            // accumulator sign is ignored in the actual rounding
            // process."  Unsigned, negative sign: "as in STORE".  So
            // everything below -- field insertion, the sign byte, the
            // crossing and refill paths, protection, the immediate
            // refusal (p.56: "If immediate addressing is specified in a
            // to-memory operation, the operation is not performed and
            // ... OP") -- is STORE's, and SRD adds only `srdRound`.
            //
            //   * Binary (p.64, Radix): "a binary one is added to the
            //     field from the accumulator in the bit position
            //     immediately to the right of the specified offset."
            //     Added to the MAGNITUDE, 129 bits wide so a carry out of
            //     the accumulator's left end is kept for a field that
            //     reaches past it.  "A STORE ROUNDED with zero offset
            //     specified is equivalent to a STORE": offset 0 adds
            //     nothing (there is no bit to its right).
            //   * Decimal SRD is REFUSED with OP above (decimalStoreU is
            //     code 001101 only): its "four-bit byte with value five"
            //     is a decimal addition, and decimal arithmetic is
            //     unbuilt.  decks/vfl_srd.strap pins the refusal.
            //   * LC (p.64): "turned on when the rounding process causes
            //     a carry to be propagated beyond the left end of the
            //     field stored."  Read as the carry out of the NUMERIC
            //     width (field length, less the sign byte when signed),
            //     docs/spec_factor.md 4.6 -- the sign byte is not
            //     rounded, it is the sign byte register's.
            //   * PF "as in STORE" (p.63: "any one-bit in the accumulator
            //     to the left of the last bit position stored") is read
            //     from the accumulator AS IT IS, unrounded, because the
            //     operation does not change it; the carry is LC's.  The
            //     arithmetic result indicators are "set according to the
            //     data field stored", which is the rounded field.  Both
            //     are CHOSEN readings, recorded in docs/spec_factor.md
            //     4.6 and docs/NEXT.md.
            //
            // >>> A STORE MAY NOW CROSS A WORD BOUNDARY, 2026-10-24,
            // AND MCP IS THE SOURCE THAT SAYS IT MUST. <<<
            //
            // This arm used to read "guaranteed non-crossing (checked
            // just above), so exactly 1 read, same as SV/SC/SR", and
            // the check above it called setOpInvalid on any crossing
            // field.  That was never a documented restriction -- it
            // was the one-write-per-rule toolchain limit this file's
            // header records, in the same breath as "Transmit moves
            // only one word", which was the same limit and was lifted
            // the same way.
            //
            // MCP printed p.43 line 49 is the primary source: its
            // Hollerith-to-BCD converter stores 6-bit characters
            // progressively, "ST(V+I)(BU,6,6),.6($5)", and sixty-four
            // is not a multiple of six -- character ten of every card
            // lands at bits 60-65 of the output word.  With the store
            // refused, IBM's own card reader produced TEN characters
            // out of eighty: a suppressed VFL operation also skips its
            // progressive index advance (see vflOk), so the output
            // pointer stuck at bit 60 and the remaining seventy
            // characters were all refused at the same place.  The
            // measurement is in tests/gen_mcp_boot_tb.py's
            // mcp_ucbf1_0/mcp_ucbf1_1/mcp_ucbf2_0, which were written
            // before this arm was.
            //
            // HOW TWO WORDS GET WRITTEN IN ONE RULE.  They do not:
            // StretchStorage's writeWordTail parks the second word in
            // a REGISTER, which memCtl drains into the store queue on
            // the following clock, and the core refuses to arm
            // anything while it waits (busyXfer).  writeWord takes a
            // wire and writeWordTail a register, so calling both in
            // one execute() is not the G0004 conflict a second
            // writeWord would be.
            //
            // >>> NEITHER OF THE TWO REFUSALS BELOW IS LEFT, 2026-11-17. <<<
            // A tail below word 32 goes out through ExecDone.tailWrite
            // (written by the instruction unit's rl_tail_write the next
            // clock, through writeWord's special-address dispatch), and a
            // crossing field with a refill reads its third word into the
            // third prefetch slot (NPrefetch).  Printed p.56: "The storage
            // word or word pair which contains the addressed memory field
            // is brought from storage ... the result replaces the storage
            // operand in the bit positions specified by the address and
            // field length.  Data to the right or left of the specified
            // field in storage are never affected"; printed p.34 lists
            // every case in which addresses 1-15 are not valid word
            // addresses, and a data store is not among them.  What the
            // two used to say, kept for the record:
            //
            //   * A TAIL BELOW WORD 32.  The tail is drained to the
            //     store queue, which is the core-storage path, and
            //     does not run writeWord's special-address dispatch.
            //     Words 0-31 are the machine's registers.
            //   * A CROSSING FIELD THAT ALSO NEEDS A REFILL.  That
            //     wants THREE reads -- both words of the field and the
            //     refill word.  (Until 2026-11-17 `prefetch` held two
            //     and this was refused here, before the write; it holds
            //     three now, NPrefetch.)
            //
            // (Until 2026-11-17 M+, code 010001 below, kept the old
            // refusal, since nothing measured needed it; bsv/README.md's
            // scope list carries it with the date.)  The CM connective crosses
            // since 2026-11-06 (connectiveOp's "CM MAY CROSS" note).
            Bool stCrosses = fieldCrosses(ea, len_);
            WordAddr stW0 = baWord(ea);
            if (immediate) begin
              ind = setOpInvalid(ind);
              vflOk = False;
            end else begin
              SM128 acc = readAcc(st);
              // srdRound: zero for ST and for SRD at offset 0 (see the
              // arm's header).
              Bool isSrd = (vi.code == 6'b101101);
              Bit#(129) srdRound = (isSrd && offSh != 0)
                                     ? (129'd1 << (offSh - 1)) : 0;
              Bit#(129) srdSum = zeroExtend(acc.mag) + srdRound;
              Bit#(128) unrounded = acc.mag >> offSh;
              SM128 shifted = SM128 { sign: acc.sign, mag: truncate(srdSum >> offSh) };
              Bit#(1) fsign = (vi.m.invert == 1) ? ~shifted.sign : shifted.sign;
              // A decimal offset is limited to digit positions by ignoring
              // its two low-order bits (printed p.57).
              //
              // >>> DECIMAL SIGNED STORE AND DECIMAL STORE ROUNDED,
              // 2026-11-16. <<<  Printed p.63, STORE, Radix: "In a decimal
              // STORE, the byte size refers to the size of each byte in
              // the storage field, including the sign byte if the
              // operation is signed.  Each 4-bit byte of the accumulator
              // replaces the four low-order bits of each byte of the
              // storage field except the sign byte."  The sign byte is
              // binary STORE's ("a sign byte of proper size is obtained
              // from the accumulator sign byte register and, after
              // modification by the negative sign modifier, ... replaces
              // the rightmost byte"), so the signed field is the numeric
              // bytes above smToField's sign byte.  PF, same page: "a
              // non-zero byte to the left of the high-order byte
              // stored" -- of the NUMERIC part, so decStorePF is given
              // the numeric length.
              //
              // SRD, printed p.64, Radix: "If a decimal operation is
              // specified, a four-bit byte with value five is added to
              // the four-bit byte immediately to the right of the offset
              // in the field from the accumulator.  Carries are
              // propagated as in any decimal addition."  That addition is
              // mkDecBox's: asked for at the write sites below, after
              // every read (nothing is written on the run that bails).
              // "A STORE ROUNDED with zero offset specified is equivalent
              // to a STORE": a decimal offset below four is digit offset
              // zero, so no box.  PF from the unrounded accumulator and LC
              // from the round's carry past the stored field, as binary
              // SRD reads them (its note above).
              Bit#(8) offDec = offSh & 8'hFC;
              Bool decStore = (vi.m.decimal == 1);
              Bool decRound = decStore && isSrd && offDec != 0;
              Bool decAsk = decRound && !isValid(decOf(boxResult));
              DecRsp decRsp = validValue(decOf(boxResult));
              Maybe#(BoxReq) decReq = tagged Valid (tagged BoxDec DecReq {
                a: acc.mag, b: 128'd5 << (offDec - 4), sub: False, binary: False,
                // STEPPED (fidelity_plan.md A3 (b) step 4): the round's
                // cycles, StretchSAU's sauRndPasses.
                steps: SauAddSteps { passes: fromInteger(sauRndPasses), top: 0, osb: 0, b0: 0,
                                     mg: False, cls: SauStRnd, early: False } });
              Bit#(128) decAccU = acc.mag >> offDec;
              Bit#(128) decAcc = (decRound ? decRsp.r : acc.mag) >> offDec;
              Bit#(7) decNumLen = (vi.m.unsign == 1) ? len_
                : ((len_ > zeroExtend(bsz)) ? (len_ - zeroExtend(bsz)) : 0);
              Bit#(128) decAbove = ~decDigitMask(decDigitCount(decNumLen, bsz));
              Bool decLc = decRound && (decRsp.carry
                                        || ((decAcc & decAbove) != (decAccU & decAbove)));
              Bit#(64) decDigitsF = decStoreField(decAcc, bsz, st.readAccSign()[63:56]);
              Bit#(64) decField = (vi.m.unsign == 1) ? decDigitsF
                : smToField(SM128{sign: fsign, mag: zeroExtend(decDigitsF)}, len_, bsz, 0,
                            storeSignByte(st.readAccSign()[63:56], bsz));
              Bit#(64) packedField = decStore ? decField
                : smToField(SM128{sign:fsign, mag:shifted.mag}, len_, bsz, vi.m.unsign,
                            storeSignByte(st.readAccSign()[63:56], bsz));
              // The indicators of printed p.63, set where the store is
              // done.  The sign, as modified by the negative sign
              // modifier, counts "whether it is stored or not".
              //
              // Binary: "any one-bit in the accumulator to the left of the
              // last bit position stored" for PF, and the data field stored
              // leaves out a signed field's sign byte.
              function Word64 binStoreInd(Word64 i0);
                Bit#(8) w8 = (vi.m.unsign == 1) ? zeroExtend(len_)
                  : ((len_ > zeroExtend(bsz)) ? zeroExtend(len_) - zeroExtend(bsz) : 0);
                Bit#(128) above = shifted.mag >> w8;
                Bit#(128) stored = shifted.mag & ~(above << w8);
                Word64 i1 = setResultIndicatorsF(i0, SM128{sign:fsign, mag:stored});
                Word64 i2 = setBit(i1, ind_MOP, 1);
                // PF from the accumulator as it stands (unrounded; for ST
                // the two are the same).  LC: SRD's carry left the
                // numeric width -- the bits above it differ only if the
                // round carried into them.  ST never sets it (p.64: "The
                // lost carry indicator cannot be turned on by a STORE").
                Bit#(128) aboveAcc = unrounded >> w8;
                Word64 i3 = (aboveAcc != 0) ? setBit(i2, ind_PF, 1) : i2;
                return (above != aboveAcc) ? setBit(i3, ind_LC, 1) : i3;
              endfunction
              function Word64 decStoreInd(Word64 i0);
                Bit#(64) lenMask = (decNumLen == 64) ? '1 : ((64'd1 << decNumLen) - 1);
                Bit#(64) stored = decDigitsF & decStoreNumeric(bsz) & lenMask;
                Word64 i1 = setResultIndicatorsF(i0, SM128{sign:fsign, mag:zeroExtend(stored)});
                Word64 i2 = setBit(i1, ind_MOP, 1);
                Word64 i3 = decStorePF(decAccU, bsz, decNumLen) ? setBit(i2, ind_PF, 1) : i2;
                return decLc ? setBit(i3, ind_LC, 1) : i3;
              endfunction
              WordAddr w0 = stW0;
              Bit#(6) off = baBit(ea);
              if (stCrosses) begin
                // Two reads, then one write and one tail write.
                //
                // BOTH WORDS ARE COMPARED FOR PROTECTION, which is
                // p.31's straddling rule on the store side -- "an
                // instruction or data field which straddles a
                // boundary always gives an address monitoring
                // signal" -- and is why the comment beside
                // protViolates no longer says "the store sites still
                // compare one word each".
                //
                // WITH A REFILL (2026-11-17) the refill word is the third
                // read, and the write waits for it, as the one-word
                // refill path below does (vflWriteArmHandled's reason).
                // Without one, vflWriteArmHandled stays False: the shared
                // trailing block's progressive advance writes no storage
                // (it hands the index back through vflPending).
                // DF, p.32 class 3, is raised below with the refill, and
                // only when the store was not suppressed (refillDfNote).
                if (vflNeedsRefill) vflWriteArmHandled = True;
                Bit#(2) stNeed = vflRmwNeed(True, vflNeedsRefill);
                if (prefetchCount >= stNeed && decAsk) begin
                  needsBox  = decReq;
                  needsRead = tagged Valid 0;
                end else if (prefetchCount >= stNeed) begin
                  Bool dsHi = protViolates(st, w0);
                  Bool dsLo = protViolates(st, w0 + 1);
                  // DS suppresses the ENTIRE operation, its index part too
                  // (printed p.22: "If an exception condition is detected
                  // during the variable field length portion of the
                  // operation, the entire operation will be suppressed";
                  // p.32: "the operation is always terminated").
                  if (dsHi || dsLo) begin
                    ind = setBit(ind, ind_DS, 1);
                    vflOk = False;
                  end else begin
                    Tuple2#(Word64, Word64) np =
                      insertFieldBitsPair(prefetch[0], prefetch[1], off,
                                          len_, packedField);
                    vc.store = tagged Valid tuple2(w0, tpl_1(np));
                    if ((w0 + 1) < 32) tailWrite = tagged Valid tuple2(w0 + 1, tpl_2(np));
                    else vc.storeTail = tagged Valid tuple2(w0 + 1, tpl_2(np));
                    ind = decStore ? decStoreInd(ind) : binStoreInd(ind);
                  end
                  vflReadsUsed = 2;
                  if (vflNeedsRefill && !(dsHi || dsLo)) begin   // p.22: an exception in the VFL part suppresses the entire operation
                    match {.rfGo, .rfInd} = refillIndexPart(st, vflPx1, ind);   // refillDfNote
                    if (rfGo) vflPending = tagged Valid tuple2(vi.a.i1, unpackIndexWord(prefetch[2]));
                    ind = rfInd;
                  end
                end else
                  needsRead = tagged Valid vflRmwNextRead(prefetchCount, w0, True,
                                                          zeroExtend(vflPx1.refill));
              end
              else if (!vflNeedsRefill) begin
                if (prefetchCount >= 1 && decAsk) begin
                  needsBox  = decReq;
                  needsRead = tagged Valid 0;
                end else if (prefetchCount >= 1) begin
                  if (protViolates(st, w0)) begin
                    ind = setBit(ind, ind_DS, 1);
                    vflOk = False;   // p.22: an exception in the VFL part suppresses the entire operation
                  end else begin
                    vc.store = tagged Valid tuple2(w0, insertFieldBits(prefetch[0], off, len_, packedField));
                    ind = decStore ? decStoreInd(ind) : binStoreInd(ind);
                  end
                  vflReadsUsed = 1;
                end else
                  needsRead = tagged Valid vflRmwNextRead(prefetchCount, w0, False, 0);
              end else begin
                // A refill is also needed: defer the write until
                // BOTH reads (this field's word and the refill word)
                // are in hand, so no execute() call ever issues a
                // write and a new read request at once. See
                // vflWriteArmHandled's own comment above.
                vflWriteArmHandled = True;
                // DF, p.32 class 3: raised below with the refill, and
                // only when the store was not suppressed (refillDfNote).
                if (prefetchCount >= 2 && decAsk) begin
                  needsBox  = decReq;
                  needsRead = tagged Valid 0;
                end else if (prefetchCount >= 2) begin
                  if (protViolates(st, w0)) ind = setBit(ind, ind_DS, 1);   // p.22: an exception in the VFL part suppresses the entire operation
                  else begin
                    vc.store = tagged Valid tuple2(w0, insertFieldBits(prefetch[0], off, len_, packedField));
                    ind = decStore ? decStoreInd(ind) : binStoreInd(ind);
                    match {.rfGo, .rfInd} = refillIndexPart(st, vflPx1, ind);   // refillDfNote
                    if (rfGo) vflPending = tagged Valid tuple2(vi.a.i1, unpackIndexWord(prefetch[1]));
                    ind = rfInd;
                  end
                end else
                  needsRead = tagged Valid vflRmwNextRead(prefetchCount, w0, False,
                                                          zeroExtend(vflPx1.refill));
              end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE STORE FAMILY (A2), part 2: M+, M+1 and M+MG (add to memory), moved
// verbatim from vflIntOp.  Writes: the field store, through
// vflFieldStorePlan (VflCommit's store and storeTail).
function VflArm vflMemAddFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b001001, 6'b101011, 6'b101001: begin // M+, M+1, M+MG
            // (Add One to Memory) -- prefetch/bail-out shape,
            // inlining readFieldWithHi/writeFieldWithHi's own logic
            // rather than calling them: guaranteed non-crossing
            // (checked just above), exactly 1 read.
            //
            // M+1 SHARES THIS ARM BECAUSE IT IS M+ WITH ONE OPERAND
            // REPLACED.  X22-6533 (docs/X22-6533_7030_PocketCard.pdf)
            // gives "M+  Add to Memory  abc001001" and "M+1  Add One
            // to Memory  abc101011" adjacently; the difference is the
            // addend, not the addressing, the field handling, the
            // refill path, the DF class-3 signal or the protection
            // check.  Duplicating fifty lines to change one term
            // would have been the larger risk.
            //
            // "ONE" IS ONE UNIT OF THE FIELD.  fieldToSM returns the
            // field right-justified in `mag` (unsigned: mag = raw;
            // signed: mag = raw >> byteSize, sign byte stripped), so
            // the addend is SM128{sign:0, mag:1} and takes no offset
            // shift -- offSh exists to align the ACCUMULATOR, and M+1
            // has no accumulator operand.
            //
            // ARRIVED VIA MCP.  decks/mcp_bootstrap_p2.strap line
            // 34 is the fourth instruction of IBM's operating system
            // and the model used to set Operation Code Invalid on it
            // (docs/NEXT.md 6a).
            Bool addOne = (vi.code == 6'b101011);
            // ADD MAGNITUDE TO MEMORY, Reference Manual printed p.62,
            // and the whole operation is two sentences there:
            //
            //   "The magnitude of the accumulator field as specified
            //   by the offset is algebraically added to the addressed
            //   operand.  **A positive sign is assumed for the
            //   accumulator field** before the negative sign modifier
            //   is applied.  The actual accumulator sign is not used
            //   or changed by the operation.  **If the sum has the
            //   same sign as the sign of the storage operand, it
            //   replaces that operand in storage.  If the sum is of
            //   opposite sign, ZERO BYTES replace the numeric part of
            //   the storage field.**  In either case the sign byte,
            //   if any, of the storage operand is not changed."
            //
            // Figure 13 on the same page, "Sign Condition Results",
            // tabulates it for every combination and the two rules
            // reproduce the whole "Add Magnitude to Memory" block:
            // storage 3- with accumulator 5+ gives 0-, storage 5-
            // with 3+ gives 2-, and every unsigned row is a plain
            // magnitude sum with the storage sign kept.
            //
            // FOR MCP'S OWN USE IT IS SIMPLER THAN THAT.  printed
            // p.5 lines 15 and 17 are "M+MG(BU,48,8)" and
            // "M+MG(BU,8,8)" -- BINARY UNSIGNED -- and p.62 says
            // "unsigned storage fields are considered positive", so
            // both operands are positive, the sum agrees in sign, and
            // the operation is a plain add.  The opposite-sign rule
            // is still implemented because the manual states it and
            // Figure 13 pins it.
            //
            // ARRIVED VIA MCP, like M+1 before it: the ERROR ROUTINE
            // uses these two adds to write the failing address into
            // its console message, and with the operation refused the
            // message printed its own placeholder, "000000.0".
            Bool magnitude = (vi.code == 6'b101001);
            // >>> A CROSSING FIELD IS NOT REFUSED, 2026-11-17. <<<  This
            // was `immediate || fieldCrosses(ea, len_)`, a model limit
            // (one write per rule) and never a documented one: printed
            // p.56 brings "the storage word or word pair which contains
            // the addressed memory field" from storage, and "In integer
            // arithmetic operations that affect storage, such as STORE
            // and ADD TO MEMORY, the result replaces the storage operand
            // in the bit positions specified by the address and field
            // length."  The pair is read and written as ST's crossing
            // store does it (mCross below).
            if (immediate) begin
              ind = setOpInvalid(ind);
              vflOk = False;
            end else begin
              WordAddr w0 = baWord(ea);
              Bit#(6) off = baBit(ea);
              Bool mCross = fieldCrosses(ea, len_);
              SM128 acc = readAcc(st);
              // M+1's addend is +1 or -1: Reference Manual printed
              // p.62-63, read in the ink, "A plus or minus one is
              // algebraically added to the addressed storage field",
              // and the negative sign modifier "specifies the sign of
              // the one to be added ... if it is one, a minus one is
              // added".  STRAP spells that M-1.  This was {sign: 0}
              // until 2026-11-07, so MCP's p.198 line 25
              // "M-1(BU,18),S Q K($9) -REDUCE Q K" ADDED one, and the
              // interrupt queue count rose on every unstack until
              // K UNSTC waited forever on an empty queue
              // (docs/boot_plan.md, "M-1 ADDED ONE").
              SM128 accSh = addOne
                ? SM128 { sign: vi.m.invert, mag: 1 }             // M+1 / M-1
                : magnitude
                ? SM128 { sign: vi.m.invert, mag: acc.mag >> offSh } // M+MG
                : SM128 { sign: acc.sign ^ vi.m.invert,            // M+
                          mag: acc.mag >> offSh };
              // WHERE THE NEGATIVE SIGN MODIFIER LANDS, and the
              // manual answers it for the whole class rather than
              // for one operation.  Reference Manual printed p.57,
              // "Sign Control": "bit 52 designates whether the sign
              // of the UNREPLACED operand is taken as-is or inverted
              // ...  if the result is placed in the accumulator, bit
              // 52 determines the use of the sign of the operand
              // from storage; IF THE RESULT IS PLACED IN STORAGE,
              // BIT 52 DETERMINES THE USE OF THE ACCUMULATOR SIGN."
              // The table beneath it spells out all four cases under
              // "TO-MEMORY OPERATION": 01 and 11 invert the
              // ACCUMULATOR sign and leave the storage field's
              // alone, while 10 and 11 (bit 51, the unsigned
              // modifier) are what make the storage field unsigned.
              //
              // SO THE STORAGE OPERAND IS READ WITHOUT THE INVERT
              // for every operation in this arm -- M+ as much as
              // M+MG -- and the bit goes on the accumulator instead.
              // p.62 says the same thing again for M+MG alone: "the
              // accumulator sign is considered positive when the
              // negative sign modifier is zero and negative when the
              // modifier is one", on top of the assumed-positive
              // rule, which is why M+MG's arm starts from 0 and M+'s
              // from the real sign.
              //
              // NOTHING IN THE SUITE EXERCISES THIS, and it cannot:
              // the VFL path of strap_asm.py has no spelling for the
              // negative sign modifier at all (C22-6531 Appendix A
              // footnote 4's N suffix is unimplemented, and the
              // written-minus "M-"/"M-MG" forms are recognised only
              // for the floating-point operations).  So the change
              // is inert today and rests entirely on p.57.  It is
              // still worth making: the previous code would have
              // silently subtracted the wrong operand's sign the
              // moment a spelling arrived.  docs/NEXT.md carries the
              // spelling as its own item.
              //
              // M+1'S ADDEND TAKES THE MODIFIER: its own definition
              // (printed p.63, "Negative Sign. This modifier specifies
              // the sign of the one to be added") was read on
              // 2026-11-07 and settles what this comment used to leave
              // open.  The STORAGE operand follows the class rule below,
              // as for every to-memory operation.
              Bit#(1) opndInvert = 0;
              // >>> DECIMAL M+, M+1 AND M+MG, 2026-11-16. <<<  Computed
              // here once, for both write sites below (each uses
              // prefetch[0] as the field's word).  Reference Manual
              // printed p.61, ADD TO MEMORY, Radix: "In a decimal
              // operation, the field is processed in four-bit bytes.  If
              // the byte size ... is greater than four, only the four
              // low-order bits of each byte participate ... The
              // high-order bits of each byte are not changed by the
              // operation" (decMergeField).  Indicators, printed p.62:
              // "Lost Carry (LC).  This indicator is actuated by a carry
              // beyond the leftmost digit, either binary or decimal, of
              // the addressed field.  This indicator is also turned on if
              // the result of an unsigned operation is negative.  In such
              // a case, the magnitude of the result is stored in storage.
              // Partial Field (PF).  This indicator is turned on if there
              // are non-zero digits ... in the accumulator to the left of
              // the highest order digit that is participating"; and the
              // Programming Note: "the length of the accumulator field
              // between the specified offset and the left end of the
              // accumulator can be less than the number of bits from the
              // storage operand ... the accumulator operand is lengthened
              // ... by the addition of high-order zeros."  Printed p.59
              // adds, for a short high-order byte, that LC comes on "only
              // if the corresponding result byte from the processing unit
              // is greater than nine" -- the carry out of the top DIGIT,
              // which is what dCarryOut tests.  M+1 has no accumulator
              // operand and "the partial field indicator is not affected"
              // (printed p.63).
              //
              // The sum is mkDecBox's, asked for at the write site below
              // -- after every read, the refill included -- so nothing
              // is written on the run that bails.
              Bit#(64) mRaw = extractFieldBits(prefetch[0], mCross ? prefetch[1] : 0, off, len_);
              SM128 dOpnd = fieldToSM(mRaw, len_, bsz, vi.m.unsign, opndInvert);
              Bit#(7) dNumBits = (vi.m.unsign == 1) ? len_
                               : ((len_ > zeroExtend(bsz)) ? (len_ - zeroExtend(bsz)) : 0);
              Bit#(128) dMask = decDigitMask(decDigitCount(dNumBits, bsz));
              Bool dWide = (decDigitCount(dNumBits, bsz) >= 32);
              match {.mDig, .mHi} = decCompact(dOpnd.mag[63:0], bsz);
              Bit#(128) dAccF = acc.mag >> (offSh & 8'hFC);
              SM128 dAccSh = addOne
                ? SM128 { sign: vi.m.invert, mag: 1 }
                : magnitude
                ? SM128 { sign: vi.m.invert, mag: dAccF & dMask }
                : SM128 { sign: acc.sign ^ vi.m.invert, mag: dAccF & dMask };
              Bool dPf = !addOne && ((dAccF & ~dMask) != 0);
              Bool dSub = (dOpnd.sign != dAccSh.sign);
              Maybe#(BoxReq) dReq = tagged Valid (tagged BoxDec
                                      DecReq { a: mDig, b: dAccSh.mag, sub: dSub, binary: False,
                                              steps: vflDecFieldSteps(cx, addOne ? SauStOne : SauStMem, False) });
              Bool dDec = (vi.m.decimal == 1);
              Bool dAsk = dDec && !isValid(decOf(boxResult));
              DecRsp dr = validValue(decOf(boxResult));
              SM128 dSum = SM128 { sign: (!dSub || dr.carry) ? dOpnd.sign : dAccSh.sign,
                                   mag: dr.r & dMask };
              Bool dCarryOut = !dSub && (dWide ? dr.carry : ((dr.r & ~dMask) != 0));
              SM128 dStored = magToMemory(magnitude, dSum, dOpnd);
              Bool dLc = dCarryOut || (vi.m.unsign == 1 && dStored.sign == 1);
              Bit#(64) dOldNum = (vi.m.unsign == 1) ? mRaw : (mRaw >> bsz);
              Bit#(64) dNewNum = decMergeField(dStored.mag, dOldNum, bsz);
              Bit#(64) dField = (vi.m.unsign == 1) ? dNewNum
                : smToField(SM128 { sign: dStored.sign, mag: zeroExtend(dNewNum) },
                            len_, bsz, 0, mRaw);
              function Word64 decMInd(Word64 i0);
                Word64 i1 = setDataFlagsF(i0, fieldFlags(mRaw, bsz, vi.m.unsign));
                Word64 i2 = setBit(i1, ind_MOP, 1);
                // "set according to the algebraic sum" (M+, p.62) / "the
                // final result stored" (M+MG, p.62): dStored is both.
                Word64 i3 = setResultIndicatorsF(i2, dStored);
                Word64 i4 = dLc ? setBit(i3, ind_LC, 1) : i3;
                return dPf ? setBit(i4, ind_PF, 1) : i4;
              endfunction
              // THE READS, THE BOX AND THE WRITE, for a field in one word
              // or two, with or without a refill (2026-11-17; it was one
              // word only).  The words come in order -- the field's
              // first word, its second if it crosses, then the refill
              // word -- and the write waits for all of them, so no run
              // of execute() both writes and asks for a read
              // (vflWriteArmHandled's reason).  The decimal sum is
              // mkDecBox's, asked for after the last read.
              Bit#(2) mReads = mCross ? 2 : 1;
              Bit#(2) mNeed  = vflRmwNeed(mCross, vflNeedsRefill);
              // DF, p.32 class 3: raised below with the refill, and only
              // when the store was not suppressed (refillDfNote).
              if (vflNeedsRefill) vflWriteArmHandled = True;
              if (prefetchCount < mNeed) begin
                needsRead = tagged Valid vflRmwNextRead(prefetchCount, w0, mCross,
                                                        zeroExtend(vflPx1.refill));
              end else if (dAsk) begin
                needsBox  = dReq;
                needsRead = tagged Valid 0;
              end else begin
                Bit#(64) mField = dField;
                Bool bLc = False;
                Bool bPf = False;
                SM128 bStored = dStored;
                if (!dDec) begin
                  SM128 opnd = fieldToSM(mRaw, len_, bsz, vi.m.unsign, opndInvert);
                  // binMemAdd (StretchALU.bsv): the p.59/p.62 LC and PF.
                  BinMemAdd bm = binMemAdd(magnitude, addOne, vi.m.unsign,
                                           opnd, accSh, dNumBits);
                  bStored = bm.stored;
                  bLc = bm.lc;
                  bPf = bm.pf;
                  mField = smToField(bm.stored, len_, bsz, vi.m.unsign, mRaw);
                end
                // Both words compared when the field crosses, p.31's
                // straddling rule (vflFieldStore).  On DS the store is
                // suppressed and, as in ST's arm, the result indicators
                // are not set -- p.32, "the operation is always
                // terminated" (2026-11-17; until then M+ set MOP, LC, PF
                // and the result indicators over a suppressed store).
                match {.mDs, .mTail, .mDsVc} = vflFieldStorePlan(st, vc, ea, len_, mField,
                                                      prefetch[0], prefetch[1]);
                vc = mDsVc;
                tailWrite = mTail;
                if (mDs) begin
                  ind = setBit(ind, ind_DS, 1);
                  vflOk = False;            // p.22: an exception in the VFL part suppresses the entire operation
                end else if (dDec) ind = decMInd(ind);
                else begin
                  ind = setDataFlagsF(ind, fieldFlags(mRaw, bsz, vi.m.unsign));
                  ind = setBit(ind, ind_MOP, 1);
                  if (bLc) ind = setBit(ind, ind_LC, 1);
                  if (bPf) ind = setBit(ind, ind_PF, 1);
                  // "set according to the FINAL RESULT STORED"
                  // (p.62's Arithmetic Result line), which for M+MG
                  // is not always the sum.
                  ind = setResultIndicatorsF(ind, bStored);
                end
                vflReadsUsed = mReads;
                if (vflNeedsRefill && !mDs) begin   // p.22: an exception in the VFL part suppresses the entire operation
                  match {.rfGo, .rfInd} = refillIndexPart(st, vflPx1, ind);   // refillDfNote
                  if (rfGo) vflPending = tagged Valid tuple2(vi.a.i1, unpackIndexWord(prefetch[mReads]));
                  ind = rfInd;
                end
              end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE MULTIPLY AND DIVIDE FAMILY (A2): *, LFT, *+ and / (binary; their
// decimal forms are LOAD TRANSIT AND SET's action, vflDecimalFamily), moved
// verbatim from vflIntOp.  Writes: the accumulator, the factor (LFT) and
// the remainder (/).
function VflArm vflMulDivFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b011001: begin // * (Multiply)
            // MULTIPLY, Reference Manual printed p.68, and the
            // binary half of the operation is two sentences:
            //
            //   "If binary is specified, the product of the addressed
            //   operand and the accumulator field specified by the
            //   offset is placed into the CLEARED ACCUMULATOR AT
            //   OFFSET 20.  Neither operand may exceed 48 SIGNIFICANT
            //   NUMERIC BITS.  If decimal is specified, this operation
            //   has the same action as LOAD TRANSIT AND SET, except
            //   that the two high-order bits of the left zeros counter
            //   are set to zeros."
            //
            // OFFSET 20 IS A CONSTANT, NOT THE INSTRUCTION'S OFFSET.
            // The offset field selects the ACCUMULATOR OPERAND -- the
            // field whose low-order bit sits at the offset, exactly as
            // in ADD -- and then the product is deposited at a FIXED
            // position, 20, wherever that operand came from.  Reading
            // "at offset 20" as "at the offset, 20 being an example"
            // is the easy mistake and it is wrong: p.71 confirms the
            // constant independently, "DCV is used instead of CV
            // because of the offset of 20", i.e. the 96-bit product
            // MULTIPLY leaves behind is the same fixed 20/96 field
            // that CONVERT DOUBLE reads, whose "implied offset of 20
            // and ... length is 96 numeric bits" is stated on p.70.
            // 20 + 96 = 116, so the product cannot overflow the
            // 128-bit accumulator and no truncation arises.
            //
            // 48 x 48 IS WHY THE PRODUCT IS 96 BITS.  "Neither operand
            // may exceed 48 significant numeric bits" is not advice:
            // printed p.68 under Partial Field says what happens when
            // it is exceeded, "only the 48 low-order bits of the
            // oversized operand are used in the operation.  If the
            // accumulator operand was oversized, the higher-order bits
            // are lost."  So the model truncates to 48 and raises PF
            // rather than refusing, and the truncation is of the LOW
            // 48 bits -- the high bits are what is discarded.
            //
            // DECIMAL IS REFUSED ABOVE, with the rest of the decimal
            // VFL set: the decimal action is LOAD TRANSIT AND SET's,
            // which the model does not implement either, and p.68's
            // own Programming Note describes decimal MULTIPLY as an
            // automatic subroutine entry via the decimal-transit
            // indicator rather than a multiplication.
            //
            // ARRIVED VIA MCP.  decks/mcp_bootstrap_p72.strap uses
            // "*(BU,24)" inside the channel-assignment arithmetic and
            // the model set Operation Code Invalid on it, which is the
            // OP refusal docs/NEXT.md records being chased from the
            // boot trail.  Both that use and IBM's own worked example
            // (C22-6578 Problem 2.10, docs/vfl_arith_spec.md) are
            // BINARY UNSIGNED, so the signed product's sign is stated
            // nowhere in the corpus and exercised nowhere in it; the
            // algebraic product below is the conventional reading of
            // "Unsigned; Negative Sign.  These modifiers operate as in
            // ADD" and is marked here as the one unverified detail.
            //
            // Same prefetch/bail-out shape as + above.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              SM128 acc = readAcc(st);
              // "the accumulator field specified by the offset"
              Bit#(128) accOp = acc.mag >> offSh;
              // THE 48 x 48 PRODUCT IS mkVflBox's (StretchSAU.bsv,
              // 2026-11-18): the PAU's multiplier, twelve multiplier bits
              // a clock, reached by the NeedBox bail exactly as decimal
              // + reaches mkDecBox.  Every write and every indicator is
              // on the answered run; the run that asks writes nothing.
              if (vflOf(boxResult) matches tagged Valid .mr) begin
                ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
                ind = setBit(ind, ind_MOP, 0);
                // "either operand exceeds 48 significant bits in length"
                if ((accOp >> 48) != 0 || (opnd.mag >> 48) != 0)
                  ind = setBit(ind, ind_PF, 1);
                Bit#(96) prod = mr.prod;
                // "placed into the CLEARED accumulator at offset 20" --
                // cleared means cleared, so every other accumulator bit
                // goes to zero, including the bits below 20 and the ones
                // the accumulator operand itself came from.
                SM128 res = SM128 { sign: acc.sign ^ opnd.sign,
                                    mag: zeroExtend(prod) << 20 };
                vc = vcAcc(vc, accSb, res);
                // "Arithmetic Result (RLZ, RZ, RGZ, RN).  In a binary
                // operation, these indicators are set as in ADD."
                ind = setResultIndicatorsF(ind, res);
              end else begin
                needsBox  = tagged Valid (tagged BoxVfl (tagged VflMul
                              VflMulReq { mcand: accOp[47:0], mpr: opnd.mag[47:0] }));
                needsRead = tagged Valid 0;
              end
            end
          end
          6'b001011, 6'b111001: begin // LFT (Load Factor), *+ (Multiply and Add)
            // Reference Manual printed p.69 (PDF p.72), read at the
            // ink.  LOAD FACTOR: "The factor register (FT) is cleared.
            // A four-bit sign byte, in which the leftmost bit is the
            // sign of the addressed storage operand as modified by the
            // negative sign modifier, is placed in the four low-order
            // bits of FT.  The remaining three bits of this sign byte
            // are zero.  The numeric part of the addressed operand is
            // positioned to the left of this sign byte in FT."  PF if
            // the numeric part has more than 60 significant bits;
            // result indicators "according to the contents of the
            // factor register"; "The accumulator contents are not
            // affected ... The offset has no meaning".
            //
            // MULTIPLY AND ADD, binary: "the multiplicand field in the
            // factor register (FT) is multiplied by the addressed
            // storage operand.  Neither multiplicand nor multiplier
            // may exceed 48 significant numeric bits.  The product is
            // algebraically added to the accumulator contents as
            // specified by the offset."  PF if either factor exceeds
            // 48 bits (the 48 low-order bits are used), or if product
            // bits pass the accumulator's left end; FT is unchanged.
            // Decimal *+ never reaches this arm: it is LOAD TRANSIT AND
            // SET's action (p.69) and is dispatched to the LTRS arm.
            //
            // ARRIVED VIA MCP: printed p.95 lines 49 and 55 and p.96
            // lines 1-2, MOVE's table layout -- "LFT,TIODCT(TMXA)
            // -NUMBER OF IODS TO FACTOR REG" then "*I+,TFLLGN,46 -ADD
            // FILE AREA TABLE LENGHT".  Both set OP until 2026-11-06.
            //
            // Lost Carry "as in ADD": binAccAdd, ADD's own rule, since
            // 2026-11-16.  Same prefetch/bail-out shape as + above.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              if (vi.code == 6'b001011) begin
                // >>> DECIMAL LFT, BUILT 2026-11-16 (G2.3). <<<  printed
                // p.69, LOAD FACTOR's Modifiers: "Unsigned; Negative
                // Sign; Radix.  These modifiers operate as in ADD."  So
                // a decimal operand's bytes become four-bit digits (ADD's
                // Radix, printed p.60, and p.58: "each byte of the storage
                // operand is converted to a four-bit byte ... by the
                // addition of high-order zeros" -- the zones dropped), and
                // the numeric part placed left of the sign byte is those
                // digits: LTRS's arm does the same for the transit
                // register (decCompact).  PF's "more than 60 significant
                // bits" is then more than fifteen digits.  No DTR: p.69
                // names none for LFT.  CHOSEN, as LTRS's: a digit that is
                // not a digit goes in as its four bits.
                Bit#(128) numSrc = opnd.mag;
                Bool numHi = False;
                if (vi.m.decimal == 1) begin
                  match {.dg, .dhi} = decCompact(opnd.mag[63:0], bsz);
                  numSrc = dg; numHi = dhi;
                end
                if (numHi || (numSrc >> 60) != 0) ind = setBit(ind, ind_PF, 1);
                Bit#(60) num = truncate(numSrc);
                vc.factor = tagged Valid ((zeroExtend(num) << 4)
                                         | (zeroExtend(opnd.sign) << 3));
                ind = setResultIndicatorsF(ind,
                        SM128 { sign: opnd.sign, mag: zeroExtend(num) });
              end else begin
                Word64 ft = st.readFactor();
                Bit#(60) mcand = truncate(ft >> 4);
                Bit#(1)  ftSign = ft[3];
                if ((mcand >> 48) != 0 || (opnd.mag >> 48) != 0)
                  ind = setBit(ind, ind_PF, 1);
                // THE PRODUCT IS mkVflBox's, as for `*` (that arm's note):
                // the run that asks writes nothing -- the accumulator write
                // below is on the answered run only, and the indicators
                // set above are discarded with the bail (execute()'s foot
                // returns before setIndicatorBits).
                if (vflOf(boxResult) matches tagged Valid .mr) begin
                  Bit#(96) prod = mr.prod;
                  // "Lost Carry (LC).  In a binary operation, this
                  // indicator is set as in ADD" (printed p.69, read in the
                  // page image), and the product's PF "if the offset is
                  // such that significant bits of the product attempt to
                  // combine with accumulator positions to the left of the
                  // left end of the accumulator" -- ADD's PF, the product
                  // being the addend.  So the add is ADD's own rule,
                  // binAccAdd.  (Until 2026-11-16 this set PF but no LC.)
                  BinAccAdd ba = binAccAdd(readAcc(st),
                                   SM128 { sign: ftSign ^ opnd.sign,
                                           mag: zeroExtend(prod) }, offSh);
                  vc = vcAcc(vc, accSb, ba.sum);
                  ind = setResultIndicatorsF(ind, ba.sum);
                  if (ba.lc) ind = setBit(ind, ind_LC, 1);
                  if (ba.pf) ind = setBit(ind, ind_PF, 1);
                end else begin
                  needsBox  = tagged Valid (tagged BoxVfl (tagged VflMul
                                VflMulReq { mcand: mcand[47:0], mpr: opnd.mag[47:0] }));
                  needsRead = tagged Valid 0;
                end
              end
              // "To-Memory Operation (MOP) ... set as in ADD", and ADD
              // turns it off (p.60).
              ind = setBit(ind, ind_MOP, 0);
            end
          end
          6'b011101: begin // / (Divide)
            // DIVIDE, Reference Manual printed p.70, and the binary
            // operation is one long paragraph there:
            //
            //   "If a binary operation is specified, the ENTIRE
            //   ACCUMULATOR CONTENTS TO THE LEFT OF THE OFFSET are
            //   divided by the addressed storage field.  Accumulator
            //   positions to the right of the offset are ignored.  At
            //   the completion of the operation, the quotient is
            //   placed in the CLEARED ACCUMULATOR AT THE SPECIFIED
            //   OFFSET, and the remainder with sign is placed in the
            //   REMAINDER REGISTER (RM).  Both dividend and divisor
            //   are treated as integers, and only the integral part
            //   of the quotient is developed.  The length of the
            //   dividend to the left of the offset cannot exceed 96
            //   significant bits, and the divisor cannot exceed 48
            //   significant numeric bits.  THE SIGN OF THE QUOTIENT
            //   REPLACES THE SIGN BIT IN THE ACCUMULATOR SIGN BYTE
            //   REGISTER.  Bits 60-63 of RM form a four-bit remainder
            //   sign byte with bit 60, the sign bit, SET TO THE
            //   ORIGINAL ACCUMULATOR SIGN.  Bits 61-63 are set to
            //   zero.  Bits 0-59 of RM are replaced by the integer
            //   remainder with the LOW-ORDER REMAINDER BIT IN BIT
            //   POSITION 59 of the remainder register."
            //
            // THE OFFSET IS NOT A CONSTANT HERE, WHICH IS THE WHOLE
            // DIFFERENCE FROM MULTIPLY.  `*` selects its accumulator
            // operand by the offset and then deposits at a fixed 20;
            // `/` selects its dividend by the offset and deposits the
            // quotient BACK AT THAT SAME OFFSET.  The CE manual
            // R23-9694 printed p.121 states it twice over: "the
            // rightmost bit of the quotient is always found at the
            // offset specified in the instruction.  The bits to the
            // right of the offset are zero."
            //
            // AND THE CE MANUAL ADDS A RULE THE REFERENCE MANUAL DOES
            // NOT HAVE, printed p.121 under Zero Divisor: "If the
            // divisor contains over 48 bits, but THE LOW-ORDER 48
            // BITS ARE ZERO, both the PF and ZD indicators are turned
            // on."  So the zero test is on the TRUNCATED divisor, not
            // on the field as written -- a 49-bit divisor of 2**48
            // divides by zero.  Testing the untruncated value would
            // pass every obvious test and be wrong exactly there.
            //
            // THE TWO SIGNS GO TO DIFFERENT PLACES AND THAT IS NOT A
            // TYPO.  The accumulator's sign byte receives the
            // QUOTIENT's sign; RM's four-bit sign byte receives the
            // ORIGINAL ACCUMULATOR's sign, because the remainder of
            // an integer division carries the dividend's sign and the
            // dividend came from the accumulator.  A reader who
            // "fixes" these to agree breaks the remainder.
            //
            // "AS IN MULTIPLY, THIS OPERATION IS ACTUALLY PERFORMED
            // BY PAU" (R23-9694 printed p.121), which is where the 96
            // and the 48 come from, the same way they do for `*`:
            // they are the double-precision and single-precision
            // fraction lengths of the floating-point unit.  See
            // docs/vfl_arith_spec.md.
            //
            // ARRIVED VIA MCP.  printed p.24 lines 21 and 24 are the
            // time conversion, "/I(BU,6), 60, -60" twice -- divide
            // the 26-bit time clock by sixty for seconds, then again
            // for minutes -- and the OP locator put the model's first
            // refusal of the whole boot at 001213.00, which is line
            // 21.  The offset is -60, seven-bit two's complement 68,
            // and line 19's "L(BU,26), $TC, -60" put the clock there.
            //
            // Same prefetch/bail-out shape as + and * above.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              SM128 acc = readAcc(st);
              // "the entire accumulator contents TO THE LEFT OF the
              // offset ... positions to the right of the offset are
              // ignored"
              Bit#(128) dividend = acc.mag >> offSh;
              // "more than 96 significant bits in the accumulator to
              // the left of the offset, or ... the divisor exceeds 48
              // significant bits.  In such a case, only the low-order
              // 96 or 48 bits are used"
              if ((dividend >> 96) != 0 || (opnd.mag >> 48) != 0)
                ind = setBit(ind, ind_PF, 1);
              Bit#(96) dvd = truncate(dividend);
              Bit#(96) dsr = zeroExtend(opnd.mag[47:0]);
              if (dsr == 0) begin
                // "turned on if the binary divisor is zero.  THE
                // DIVISION IS NOT ATTEMPTED, and both the accumulator
                // and the remainder register remain unchanged."  So
                // this arm writes nothing at all -- not the
                // accumulator, not RM, and not the arithmetic result
                // indicators, which printed p.70 says "describe the
                // quotient" and there is no quotient.
                ind = setBit(ind, ind_ZD, 1);
              end else if (divOf(boxResult) matches tagged Invalid) begin
                // >>> THE DIVISION ITSELF IS NOT DONE HERE ANY MORE,
                // 2026-11-15. <<<  This arm used to compute
                // `dvd / dsrSafe` and `dvd % dsrSafe` in place: a
                // 96-bit combinational divide and remainder by a
                // variable divisor, measured alone at 118,755 LUT4 +
                // 22,896 CCU2C -- twice the ULX3S this model has to
                // fit.  It now asks mkEBox's divide box for them
                // (ExecDispatch's NeedBox) and is re-run when they
                // arrive.  "AS IN MULTIPLY, THIS OPERATION IS ACTUALLY
                // PERFORMED BY PAU" (R23-9694 printed p.121): the box
                // is that unit, and the floating-point divides share
                // it.
                //
                // NOTHING IS WRITTEN ON THIS RUN.  `ind` (PF, the data
                // flags, MOP) is discarded with the bail and
                // recomputed on the re-run, exactly as on a read bail;
                // needsRead is the placeholder that makes every
                // existing bail guard apply (see ExecDispatch).
                //
                // THE ZERO DIVISOR NEVER GETS HERE, which is p.70's
                // "THE DIVISION IS NOT ATTEMPTED" as structure: no
                // request is made.  (It is also why the old
                // `dsrSafe = (dsr == 0) ? 1 : dsr` is gone.  That was
                // there because both sides of a BSV `if` are
                // elaborated and Bluesim's wide `/` trapped with a
                // floating point exception on the discarded side; a
                // restoring loop has nothing to trap on.)
                needsBox  = tagged Valid (tagged BoxDiv DivReq { dvd: dvd, dvs: dsr[47:0],
                                                                     fpFixed: 0, fpDbl: False });
                needsRead = tagged Valid 0;
              end else begin
                Bit#(96) q    = validValue(divOf(boxResult)).q;
                Bit#(96) rem_ = zeroExtend(validValue(divOf(boxResult)).rem);
                // "the quotient is placed in the cleared accumulator
                // at the specified offset", and the quotient's sign
                // "replaces the sign bit in the accumulator sign byte
                // register".  writeAcc writes exactly that bit and
                // keeps the byte's flags.
                SM128 quot = SM128 { sign: acc.sign ^ opnd.sign,
                                     mag: zeroExtend(q) << offSh };
                vc = vcAcc(vc, accSb, quot);
                // RM, to the bit.  IBM numbers from the left, this
                // model's Bit#(64) from the right, so IBM bit k is
                // BSV bit 63-k: the remainder's low-order bit at IBM
                // 59 is BSV 4, and the sign bit at IBM 60 is BSV 3.
                // The slice rem_[59:0] cannot lose anything -- a
                // remainder is strictly less than its divisor and the
                // divisor is at most 48 bits -- so sixty bits is
                // twelve more than it can ever need.
                Bit#(64) remBits = zeroExtend(rem_[59:0]);
                Bit#(64) rmSign  = zeroExtend(acc.sign);
                vc.remainder = tagged Valid ((remBits << 4) | (rmSign << 3));
                ind = setResultIndicatorsF(ind, quot);
              end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE CONVERSION FAMILY (A2), part 1: LCV and CV, moved verbatim from
// vflIntOp.  Writes: the accumulator.
function VflArm vflConvertFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b000011: begin // LCV (Load Converted)
            // Reference Manual printed pp.71-73.  Same
            // prefetch/bail-out shape as L above; the storage
            // operand "is defined by the effective address, field
            // length, and byte size in the same manner as in integer
            // arithmetic" (p.72, Field Definition), immediate
            // addressing included.
            //
            // ARRIVED VIA MCP, printed p.17 line 34:
            // "LCV(DU,8,4),$LZC+.3,46  -CONVERT TO OCTAL NUMBER" --
            // the radix conversion that turns an IOCD card's
            // Hollerith channel digits into a channel number, and
            // the LAST of the two operations standing between MCP
            // and knowing what devices it has (docs/boot_plan.md
            // A2).  Eight bits at byte size four is two decimal
            // digits.
            //
            // BOTH DIRECTIONS ARE BUILT: decimal-to-binary here, and
            // binary-to-decimal in the arm below (both now mkCvtBox), which
            // printed p.32 line 6's "LCV(BU,18),$13 -CONVERT CHANNEL
            // TO DECIMAL" uses.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              // THE CONVERSION IS mkCvtBox's (StretchSAU.bsv), 2026-11-17,
              // as DCV's is: asked for once every word this instruction
              // reads is in hand, by the NeedBox bail, and NOTHING is
              // written or set on the run that bails -- the data flags
              // included, which is why they are set inside the branch
              // that has the answer.  The field is the same either way;
              // what the box is given depends on the radix.  A binary
              // field goes as its value; a decimal one as four-bit digits
              // (decFieldDigits: the bytes "converted to byte size four",
              // p.73), with its digit count kept here for PF.
              Bool    lcvSigned = (vi.m.unsign == 0);
              Bit#(7) lcvNum    = !lcvSigned ? len_
                                : ((len_ > zeroExtend(bsz)) ? (len_ - zeroExtend(bsz)) : 0);
              Bit#(64) lcvMask  = (lcvNum >= 64) ? 64'hFFFFFFFFFFFFFFFF
                                                 : ((64'b1 << lcvNum) - 1);
              Bit#(64) lcvNumeric = !lcvSigned ? raw : (raw >> bsz);
              match {.lcvDg, .lcvNd} = decFieldDigits(lcvNumeric & lcvMask, lcvNum, bsz);
              Bool lcvToDec = (vi.m.decimal == 0);
              Bit#(128) lcvIn = lcvToDec ? zeroExtend(lcvNumeric & lcvMask)
                                         : zeroExtend(lcvDg);
              if (cvtOf(boxResult) matches tagged Invalid) begin
                needsBox  = tagged Valid (tagged BoxCvt CvtReq { toDec: lcvToDec, v: lcvIn,
                                       steps: SauCvtSteps { fixed: vflCvtFieldPasses(vi.code, len_, bsz, vi.m.unsign == 0, !lcvToDec), accS: False } });
                needsRead = tagged Valid 0;   // the bail's placeholder (see NeedBox)
              end else begin
              CvtRsp cr = validValue(cvtOf(boxResult));
              // DATA FLAGS, 2026-11-16 (this arm never set them).
              // printed p.73 (PDF 76), LOAD CONVERTED, read in the page
              // image: "Data Flags (TF, UF, VF); To-Memory Operation
              // (MOP); Arithmetic Result (RLZ, RZ, RGZ, RN).  These
              // indicators are set as in ADD"; printed p.72: "In a radix
              // conversion operation using a storage operand, these
              // indicators are set according to the data flag bits, if
              // any, of the storage operand.  Any operation that
              // normally affects these indicators will turn them off if
              // the unsigned modifier is designated" -- fieldFlags.
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              if (vi.m.decimal == 0) begin
                // BINARY TO DECIMAL, printed p.72's Radix: "If binary
                // is specified, the storage operand is converted from
                // binary to decimal, with the decimal result in byte
                // size four."  This direction was refused until the
                // inline binaryToBcd existed (now mkCvtBox); it is the
                // direction MCP needs.  At most 64 bits is at most twenty
                // digits, inside the box's twenty-four kept.
                Bool    signed_ = lcvSigned;
                Bit#(4) signIdx = (bsz > 4) ? 3 : (bsz - 1);
                Bit#(1) sgn = (!signed_ ? 0 : raw[signIdx]) ^ vi.m.invert;
                Bit#(128) dig = cr.r & cvtMask96;
                Bit#(7)   nd  = cvtSigDigits(dig);
                SM128 conv = SM128 { sign: sgn, mag: zeroExtend(dig) << offSh };
                // p.72: LCV clears the sign byte's four low-order
                // bits, unlike CV and DCV -- one write, see
                // writeAccFlags above.
                vc = vcAccFlags(vc, accSb, conv, 3'b000);
                // p.72's shared PF rule: "turned on if a radix
                // conversion operation does not use all of the
                // operand data provided ... if significant result
                // bits extend beyond the left end of the
                // accumulator".
                if ((zeroExtend(nd) * 4) + offSh > 128)
                  ind = setBit(ind, ind_PF, 1);
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, conv);
              end else begin
                // A signed decimal field's sign byte is its RIGHTMOST
                // byte and is inside `len_` (p.56), so shift it off
                // and convert what remains (lcvNumeric/lcvNum above).
                Bool    signed_ = lcvSigned;
                // "The sign bit in the sign byte register is set
                // according to the sign of the data as affected by
                // the sign modifiers" (p.72).  Unsigned fields are
                // positive before the negative modifier is applied,
                // as in ADD (p.60).
                // THE SIGN IS NOT AT THE TOP OF THE BYTE FOR THE
                // WIDE BYTE SIZES.  Reference Manual printed p.36
                // tabulates every byte size against its "POSITION IN
                // SIGN BYTE REGISTER", and S is at position 4 in ALL
                // EIGHT ROWS: size 4 is "S T U V" at positions 4-7,
                // but size 8 is "Z Z Z Z S T U V" -- four ZONE bits
                // first.  So within the field the sign is the
                // leftmost NON-ZONE bit: bit (bsz-1) while bsz <= 4,
                // and bit 3 from there on.  This read `raw[bsz - 1]`
                // and so took a ZONE bit as the sign for byte sizes
                // five through eight.
                //
                // NOTHING IN THE CORPUS EXERCISES IT -- every MCP
                // `LCV` is unsigned, so no existing test could catch
                // it, which is exactly why it is worth a deck.
                Bit#(4) signIdx = (bsz > 4) ? 3 : (bsz - 1);
                Bit#(1) rawSign = !signed_ ? 0 : raw[signIdx];
                Bit#(1) sgn     = rawSign ^ vi.m.invert;
                Bit#(128) cvVal    = cr.r;
                Bit#(7)   cvDigits = lcvNd;
                // "The accumulator is cleared and the converted field
                // is placed into it at the specified offset."
                SM128 conv = SM128 { sign: sgn, mag: cvVal << offSh };
                // "THE FOUR LOW-ORDER BITS OF THE SIGN BYTE REGISTER
                // ARE CLEARED.  The sign bit in the sign byte
                // register is set according to the sign of the data
                // as affected by the sign modifiers" (printed p.72,
                // read at the ink).  writeAcc writes the sign and
                // KEEPS the flags, which is right for CV and DCV --
                // printed pp.73-74 say "all other positions of the
                // sign byte register remain unchanged" -- and wrong
                // here.  LCV is the one conversion that clears them.
                //
                // The four low-order bits of the register are IBM
                // bits 4-7, which sbWith splits into the sign (IBM 4)
                // and the three flag bits (IBM 5-7).
                vc = vcAccFlags(vc, accSb, conv, 3'b000);
                // p.73: PF "is also actuated if the storage field
                // exceeds 15 decimal digits ... Meaningless results
                // are then obtained."
                if (cvDigits > 15) ind = setBit(ind, ind_PF, 1);
                // and p.73's FIRST PF sentence, which has no radix in it:
                // "This indicator is actuated when significant bits of
                // the converted field extend beyond the left end of the
                // accumulator.  In such a case, the accumulator is filled
                // up to its left end, and higher-order bits are lost."
                // Until 2026-11-16 the decimal-to-binary direction tested
                // only the fifteen digits.
                if (((zeroExtend(cvVal) << offSh) >> 128) != Bit#(256)'(0))
                  ind = setBit(ind, ind_PF, 1);
                // "To-Memory Operation (MOP) ... set as in ADD", and
                // ADD turns it off (p.60).
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, conv);
              end
              end   // the box's answer
            end
          end
          6'b011011: begin // CV (Convert)
            // CONVERT, Reference Manual printed p.73, read at the ink:
            //
            //   "A field from the accumulator is converted as an
            //   integer from binary to decimal or from decimal to
            //   binary depending on the setting of the radix
            //   modifier.  If the original field is binary, it is
            //   obtained at an IMPLIED OFFSET OF 68 and its length is
            //   48 NUMERIC BITS.  The decimal result is loaded into
            //   the CLEARED ACCUMULATOR AT THE SPECIFIED OFFSET.  If
            //   the original field is decimal, it is obtained at the
            //   specified offset.  The binary result, which can be a
            //   maximum of 48 significant bits, is loaded into the
            //   cleared accumulator AT OFFSET 68.  The sign modifiers
            //   operate on the sign bit in the sign byte register;
            //   ALL OTHER POSITIONS OF THE SIGN BYTE REGISTER REMAIN
            //   UNCHANGED."
            //
            // 68 IS NOT ARBITRARY and printed p.74 says so outright:
            // "the 48-bit binary field at offset 68 used in CONVERT
            // corresponds to the fraction field of a single-precision
            // floating point number".  IBM bits 12-59 are offsets
            // 115 down to 68.  See docs/vfl_arith_spec.md.
            //
            // THERE IS NO STORAGE OPERAND.  printed p.72: "In the
            // accumulator conversion operations, CONVERT and CONVERT
            // DOUBLE, no storage operand is required, and the word
            // address, bit address, length, and byte size fields of
            // the instruction are not normally used."  So this arm
            // has no prefetch, no bail-out and no crossing-field
            // case -- it cannot fail to read.
            //
            // ARRIVED VIA MCP.  printed p.24 line 25 is
            // "CV(BU),$L,16", the second blocker of the boot after
            // the divide, at 001217.00.  Lines 19-24 put the hours at
            // offset 68 with three instructions, which is exactly
            // where this reads.
            // No storage operand, but a progressive CV still refills:
            // held until the refill word is in hand, as every arm here.
            //
            // THE CONVERSION IS mkCvtBox's, 2026-11-17 (DCV's arm below
            // has the shape): the bail asks it, the re-run takes the
            // answer, nothing is written on the run that bails.
            if (!vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
            SM128 acc = readAcc(st);
            // "the accumulator sign is taken as-is ... as positive
            // ... inverted" (p.73's Modifiers)
            Bit#(1) sgn = (vi.m.unsign == 1 ? 0 : acc.sign) ^ vi.m.invert;
            Bit#(48) cvSrc    = acc.mag[115:68];
            Bit#(64) cvDigits = truncate(acc.mag >> offSh);
            Bit#(128) cvIn = (vi.m.decimal == 0) ? zeroExtend(cvSrc)
                           : zeroExtend(cvDigits & 64'h0FFFFFFFFFFFFFFF);
            if (cvtOf(boxResult) matches tagged Invalid) begin
              needsBox  = tagged Valid (tagged BoxCvt CvtReq { toDec: vi.m.decimal == 0, v: cvIn,
                                     steps: SauCvtSteps { fixed: vflCvtFieldPasses(vi.code, len_, bsz, vi.m.unsign == 0, vi.m.decimal == 1), accS: True } });
              needsRead = tagged Valid 0;   // the bail's placeholder (see NeedBox)
            end else if (vi.m.decimal == 0) begin
              CvtRsp cr = validValue(cvtOf(boxResult));
              // Binary to decimal.  "Higher-order bits (positions
              // 0-11 of the accumulator) are ignored and lost.  NO
              // INDICATION OF THIS LOSS IS RETAINED" -- a silent
              // truncation, unusual enough in this manual to be
              // worth doing deliberately.
              // 48 bits is at most fifteen digits.
              Bit#(128) dig = cr.r & cvtMask96;
              Bit#(7)   nd  = cvtSigDigits(dig);
              SM128 res = SM128 { sign: sgn, mag: zeroExtend(dig) << offSh };
              vc = vcAcc(vc, accSb, res);
              if ((zeroExtend(nd) * 4) + offSh > 128)
                ind = setBit(ind, ind_PF, 1);
              ind = setBit(ind, ind_MOP, 0);
              ind = setResultIndicatorsF(ind, res);
            end else begin
              // Decimal to binary.  "The original decimal field is
              // assumed to be byte size four" (p.73).  THE MANUAL IS
              // SILENT ON ITS LENGTH -- the length field is ignored
              // and no digit count is stated -- so fifteen digits is
              // taken, which is the most that can yield the stated
              // maximum of 48 significant bits.  Recorded as a
              // reading, not a quotation.  (cvIn above: the fifteen
              // low digits at the offset, the box converts them.)
              CvtRsp cr = validValue(cvtOf(boxResult));
              Bit#(128) val = cr.r;
              SM128 res = SM128 { sign: sgn, mag: (val & 128'hFFFFFFFFFFFF) << 68 };
              vc = vcAcc(vc, accSb, res);
              if ((val >> 48) != 0) ind = setBit(ind, ind_PF, 1);
              ind = setBit(ind, ind_MOP, 0);
              ind = setResultIndicatorsF(ind, res);
            end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE CONVERSION FAMILY (A2), part 2: LTRCV and DCV, moved verbatim from
// vflIntOp.  Writes: the transit word (LTRCV) and the accumulator (DCV).
function VflArm vflConvertTransitFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b100011: begin // LTRCV (Load Transit Converted)
            // LOAD TRANSIT CONVERTED, printed p.73, read at the ink:
            //
            //   "The addressed STORAGE field is converted as an
            //   integer ... The TRANSIT REGISTER, STORAGE LOCATION
            //   15, IS CLEARED.  The four low-order bits of the
            //   transit register form a sign byte in which the
            //   leftmost bit is the sign of the addressed storage
            //   operand as modified by the negative sign modifier.
            //   The remaining three bits of the sign byte are zero.
            //   The converted field is placed in the transit register
            //   POSITIONED TO THE LEFT OF THE FOUR-BIT SIGN BYTE.
            //   THE ACCUMULATOR IS NOT ALTERED BY THIS OPERATION, AND
            //   THE OFFSET FIELD OF THE INSTRUCTION IS IGNORED."
            //
            // THE OFFSET IS IGNORED, which is why `offSh` appears
            // nowhere below.  MCP writes 0 there on printed p.24
            // lines 26 and 28 -- the one value that cannot mislead.
            //
            // THE LAYOUT IS RM's LAYOUT.  Four sign bits at IBM
            // 60-63 with the sign at 60, payload above: in this
            // model's Bit#(64) that is (digits << 4) | (sign << 3),
            // the same shape the DIVIDE arm writes into the remainder
            // register.  MCP then reads "$TR+.52" for eight bits --
            // IBM 52-59, exactly the two byte-size-four digits
            // immediately above the sign byte, and minutes and
            // seconds never need three.
            //
            // Same prefetch/bail-out shape as LCV, because the
            // operand is a storage field just as LCV's is.
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              Bool    signed_ = (vi.m.unsign == 0);
              Bit#(7) sbBits  = zeroExtend(bsz);
              Bit#(7) numBits = !signed_ ? len_
                              : ((len_ > sbBits) ? (len_ - sbBits) : 0);
              Bit#(64) mask   = (numBits >= 64) ? 64'hFFFFFFFFFFFFFFFF
                                                : ((64'b1 << numBits) - 1);
              Bit#(64) valRaw = (!signed_ ? raw : (raw >> bsz)) & mask;
              Bit#(4) signIdx = (bsz > 4) ? 3 : (bsz - 1);
              Bit#(1) sgn = (!signed_ ? 0 : raw[signIdx]) ^ vi.m.invert;
              // THE CONVERSION IS mkCvtBox's, 2026-11-17 (LCV's arm has
              // the note): binary goes as its value, decimal as four-bit
              // digits with the field's digit count kept here.
              match {.ltDg, .ltNd} = decFieldDigits(valRaw, numBits, bsz);
              Bit#(128) ltIn = (vi.m.decimal == 0) ? zeroExtend(valRaw) : zeroExtend(ltDg);
              if (cvtOf(boxResult) matches tagged Invalid) begin
                needsBox  = tagged Valid (tagged BoxCvt CvtReq { toDec: vi.m.decimal == 0, v: ltIn,
                                       steps: SauCvtSteps { fixed: vflCvtFieldPasses(vi.code, len_, bsz, vi.m.unsign == 0, vi.m.decimal == 1), accS: False } });
                needsRead = tagged Valid 0;   // the bail's placeholder (see NeedBox)
              end else begin
              CvtRsp cr = validValue(cvtOf(boxResult));
              Bit#(128) payload = 0;
              Bit#(7)   ndig    = 0;
              if (vi.m.decimal == 0) begin
                payload = cr.r & cvtMask96; ndig = cvtSigDigits(payload);
              end else begin
                payload = cr.r; ndig = ltNd;
              end
              // WHAT THE TRANSIT REGISTER HOLDS, printed p.73 (PDF 76),
              // read in the page image: "In the former case [a binary-
              // to-decimal result over 15 digits] the result is placed in
              // the transit register up to its left end.  In the latter
              // case [a decimal-to-binary result over 48 bits], only the
              // 48 low-order bits of the result are placed in the
              // transit register."  Until 2026-11-16 the decimal-to-
              // binary direction kept sixty bits and the result
              // indicators read the untruncated value.
              Bit#(128) trMag = payload & ((vi.m.decimal == 0)
                                  ? 128'hFFFFFFFFFFFFFFF : 128'hFFFFFFFFFFFF);
              Bit#(64) trDig  = truncate(trMag);
              Bit#(64) trSign = zeroExtend(sgn);
              vc.transit = tagged Valid ((trDig << 4) | (trSign << 3));
              // p.73: PF if a binary-to-decimal result exceeds 15
              // significant decimal digits, or a decimal-to-binary
              // result exceeds 48 significant bits -- "This indicator is
              // also actuated if the storage field specified in a
              // decimal-to-binary conversion exceeds 15 decimal digits.
              // Meaningless results are then obtained" (that sentence
              // was not tested until 2026-11-16; LCV's arm tested it).
              Bool pfTr = (vi.m.decimal == 0) ? (ndig > 15)
                                              : ((payload >> 48) != 0 || ndig > 15);
              if (pfTr) ind = setBit(ind, ind_PF, 1);
              // Data flags "set as in ADD" (p.73), which this arm did
              // not set until 2026-11-16 -- see LCV's arm.
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              // "Arithmetic Result ... set according to the final
              // result in the TRANSIT REGISTER" -- not the
              // accumulator, which this operation never touches.
              ind = setResultIndicatorsF(ind,
                      SM128 { sign: sgn, mag: trMag });
              end   // the box's answer
            end
          end
          6'b111011: begin // DCV (Convert Double), BUILT 2026-11-16 (G2.3)
            // CONVERT DOUBLE, Reference Manual printed p.74 (PDF 77), read
            // in the page image:
            //
            //   "A field from the accumulator is converted as an integer
            //   from binary to decimal or from decimal to binary depending
            //   on the setting of the radix modifier.  If the original
            //   field is binary, it is obtained at an implied offset of 20
            //   and its length is 96 numeric bits.  However, no more than
            //   80 significant bits can be converted without causing a
            //   partial field condition.  The decimal result, which can be
            //   a maximum of 24 significant digits, is loaded into the
            //   cleared accumulator at the specified offset.  If the
            //   original field is decimal, it is obtained at the specified
            //   offset.  The binary result, which can be a maximum of 96
            //   significant bits, is loaded into the cleared accumulator
            //   at offset 20.  The sign modifiers operate on the sign bit
            //   in the sign byte register; all other positions of the sign
            //   byte register remain unchanged."
            //
            // Modifiers "as in CONVERT"; Radix: "Higher-order bits
            // (positions 0-11 of the accumulator) are ignored and lost.
            // No indication of this loss is retained. ... The original
            // decimal field is assumed to be byte size four."
            // PF: "actuated if the converted field exceeds 96 significant
            // bits in either type of conversion.  The 96 low-order bits of
            // the result are obtained, and higher-order bits are lost.
            // The indicator is also actuated in a binary-to-decimal
            // conversion if significant bits of the decimal result extend
            // beyond the left end of the accumulator when this field is
            // loaded into the accumulator at the specified offset."
            // MOP, RLZ/RZ/RGZ/RN "set as in ADD"; the data flags "are not
            // affected by CONVERT or CONVERT DOUBLE" (printed p.72).
            //
            // SO IT IS CV's ARM (above) WITH 20/96 FOR 68/48, and the
            // conversion itself in mkCvtBox (StretchSAU.bsv): asked for
            // by the NeedBox bail, nothing written on the run that bails.
            //
            // CHOSEN: the decimal field is every digit from the offset to
            // the accumulator's left end ((128 - offset)/4 of them, at most
            // 32).  The page does not give its length (the length field
            // is "ignored"), and Perf. Char. Vol. 1's glossary (printed
            // p.3-10) defines Table 3's DCV D-B term S as "Accumulator
            // field specified by the offset minus all leading zero's" --
            // a field the offset bounds on one side only.  CV's arm took
            // fifteen digits for its own reason; this is not that.
            //
            // ORACLE: Reference Manual Figure 19 (printed p.74), the
            // radix-conversion example, run whole in decks/vfl_dcv.strap.
            if (!vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
            SM128 acc = readAcc(st);
            Bit#(1) sgn = (vi.m.unsign == 1 ? 0 : acc.sign) ^ vi.m.invert;
            Bool toDec = (vi.m.decimal == 0);
            Bit#(128) cvtIn = toDec ? zeroExtend(acc.mag[115:20]) : (acc.mag >> offSh);
            if (cvtOf(boxResult) matches tagged Valid .cr) begin
              Bit#(128) mask96 = (128'd1 << 96) - 1;
              if (toDec) begin
                // The low 24 digits are the result; any digit above them
                // is "the converted field exceeds 96 significant bits".
                Bit#(128) dig = cr.r & mask96;
                Bit#(7) nd = cvtSigDigits(dig);
                Bit#(9) top = (zeroExtend(nd) * 4) + zeroExtend(offSh);
                SM128 res = SM128 { sign: sgn, mag: dig << offSh };
                vc = vcAcc(vc, accSb, res);
                if ((cr.r >> 96) != 0 || top > 128)
                  ind = setBit(ind, ind_PF, 1);
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, res);
              end else begin
                SM128 res = SM128 { sign: sgn, mag: (cr.r & mask96) << 20 };
                vc = vcAcc(vc, accSb, res);
                if ((cr.r >> 96) != 0) ind = setBit(ind, ind_PF, 1);
                ind = setBit(ind, ind_MOP, 0);
                ind = setResultIndicatorsF(ind, res);
              end
            end else begin
              // STEPPED (fidelity_plan.md A3 (b) step 5): B-D with Table 3's
              // s and u/8 from the data.  D-B is NOT stepped from the data:
              // its s/4 is held at the fitted 1 (3 passes with the
              // equation's 2).  At the CHOSEN field above, the atlas's
              // accumulator (+1 at offset 20, PDF 113) gives s/4 = 6 at the
              // first DCV and more at each repetition, against PDF 139 /
              // 166's flat 18 clocks at every field: MEASURED, 96 cells
              // +55.8 away.  The field or the term is wrong; which is open.
              needsBox  = tagged Valid (tagged BoxCvt CvtReq { toDec: toDec, v: cvtIn,
                                     steps: SauCvtSteps { fixed: vflCvtFieldPasses(vi.code, len_, bsz, vi.m.unsign == 0, !toDec) + (toDec ? 0 : 1),
                                                          accS: toDec } });
              needsRead = tagged Valid 0;   // the bail's placeholder (see NeedBox)
            end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

// THE DECIMAL FAMILY (A2): LOAD TRANSIT AND SET, which is also the action
// of decimal *, *+ and / (printed pp.68-70; vflIntOp's ltrsAction), moved
// verbatim from vflIntOp.  Writes: the transit word; the counts go back
// through connCounts as before.
function VflArm vflDecimalFamily(StretchStorage st, VflCtx cx, VflArm a0);
    VflInstr vi = cx.vi;
    Vector#(NPrefetch, Word64) prefetch = cx.prefetch;
    Bit#(2) prefetchCount = cx.prefetchCount;
    Maybe#(BoxRsp) boxResult = cx.boxResult;
    Bool radixConv = cx.radixConv;
    Bool isProgressive = cx.isProgressive;
    Bit#(7) len_ = cx.len_;
    Bit#(4) bsz = cx.bsz;
    Bool immediate = cx.immediate;
    IndexWord xIdx = cx.xIdx;
    BitAddr ea = cx.ea;
    Bit#(8) offSh = cx.offSh;
    IndexWord vflPx1 = cx.vflPx1;
    Bool vflNeedsRefill = cx.vflNeedsRefill;
    Maybe#(WordAddr) needsRead = a0.needsRead;
    Maybe#(BoxReq) needsBox = a0.needsBox;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = a0.vflPending;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = a0.connCounts;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = a0.tailWrite;
    Word64 ind = a0.ind;
    Bool vflOk = a0.vflOk;
    Bit#(2) vflReadsUsed = a0.vflReadsUsed;
    Bool vflWriteArmHandled = a0.vflWriteArmHandled;
    VflCommit vc = a0.commit;
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc
        case (cx.opKey)
          6'b111101: begin // LTRS (Load Transit and Set), and decimal *, *+, /
            // LOAD TRANSIT AND SET, Reference Manual printed p.67 (PDF 70),
            // read in the page image:
            //
            //   "The transit register (location 15), the left zeros
            //   counter, and the all-ones counter are cleared.  A four-bit
            //   sign byte, in which the leftmost bit is set to the sign of
            //   the addressed storage operand as modified by the negative
            //   sign modifier, is placed in the four low-order bits of the
            //   transit register.  The remaining three bits of this sign
            //   byte are zero.  The numeric part of the addressed operand
            //   is positioned immediately to the left of this sign byte in
            //   the transit register.  The effective offset specified by
            //   the instruction is placed in the all-ones counter (bits
            //   44-50 of location 7).  The two high-order bits of the left
            //   zeros counter (bits 17-18 of location 7) are set to ones."
            //
            // and p.68 (PDF 71): BTR or DTR "depending on the value of the
            // radix modifier"; PF if the numeric part "contains more than
            // 60 significant bits ... the transit register is loaded up to
            // its left end.  Higher-order bits are lost"; data flags and
            // MOP "as in ADD"; RLZ/RZ/RGZ/RN "according to the contents of
            // the transit register".  The same page's table gives the two
            // left-zeros bits: MULTIPLY 00, DIVIDE 01, MULTIPLY AND ADD
            // 10, LOAD TRANSIT AND SET 11.  The accumulator is not touched.
            //
            // THE EFFECTIVE OFFSET is vi.a.offset as vflSecondIndex left
            // it (the second half's I field, printed p.21).  All seven
            // bits, in decimal too: p.60's "two low-order bits ... ignored"
            // is ADD's (CHOSEN; decks/vfl_ltrs.strap).
            //
            // A DECIMAL OPERAND'S NUMERIC PART IS LOADED AS FOUR-BIT
            // DIGITS, zones dropped (decCompact): "Radix.  This modifier
            // operates as in ADD" (p.68), and ADD's decimal operand "is
            // converted to a four-bit byte for processing" (p.58).  CHOSEN;
            // the page does not show a decimal transit register.
            //
            // THE COUNTS go back through connCounts and are written by the
            // caller after this function's own writes -- the connectives'
            // route to location 7 (VflOutcome's comment).
            VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
            Bit#(64) raw = vf.raw;
            vflReadsUsed = vf.used;
            if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
            if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
              SM128 opnd = fieldToSM(raw, len_, bsz, vi.m.unsign, vi.m.invert);
              Bit#(128) num = opnd.mag;
              Bool numHi = False;
              if (vi.m.decimal == 1) begin
                match {.dg, .dhi} = decCompact(opnd.mag[63:0], bsz);
                num = dg; numHi = dhi;
              end
              Bit#(60) n60 = truncate(num);
              vc.transit = tagged Valid ((zeroExtend(n60) << 4)
                                        | (zeroExtend(opnd.sign) << 3));
              Bit#(2) lzHigh = case (vi.code)
                                 6'b011001: 2'b00;   // *
                                 6'b011101: 2'b01;   // /
                                 6'b111001: 2'b10;   // *+
                                 default:   2'b11;   // LTRS
                               endcase;
              connCounts = tagged Valid tuple2({lzHigh, 5'b0}, vi.a.offset);
              ind = setDataFlagsF(ind, immediate ? 0 : fieldFlags(raw, bsz, vi.m.unsign));
              ind = setBit(ind, ind_MOP, 0);
              if (numHi || (num >> 60) != 0) ind = setBit(ind, ind_PF, 1);
              SM128 trv = SM128 { sign: opnd.sign, mag: zeroExtend(n60) };
              if (vi.m.decimal == 1) begin
                ind = setBit(ind, ind_DTR, 1);
                ind = setResultIndicatorsF(ind, trv);
              end else begin
                ind = setBit(ind, ind_BTR, 1);
                ind = setResultIndicatorsF(ind, trv);
              end
            end
          end
          default: begin end   // vflIntOp dispatches only this family's codes here
        endcase
    return VflArm { needsRead: needsRead, needsBox: needsBox,
                    vflPending: vflPending, connCounts: connCounts,
                    tailWrite: tailWrite, ind: ind, vflOk: vflOk,
                    vflReadsUsed: vflReadsUsed,
                    vflWriteArmHandled: vflWriteArmHandled, commit: vc };
endfunction

function ActionValue#(VflOutcome)
    vflIntOp(StretchStorage st, VflInstr vi,
             Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, Word64 ind0,
             Maybe#(BoxRsp) boxResult);
  actionvalue
    Maybe#(WordAddr) needsRead = tagged Invalid;
    Maybe#(BoxReq) needsBox = tagged Invalid;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = tagged Invalid;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = tagged Invalid;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = tagged Invalid;
    VflCommit vc = vflNoCommit;   // the families' writes (VflCommit)
    Word64 ind = ind0;

      Bool isProgressive = (vi.a.p != 0 && vi.a.p != 4);
      // THE DECIMAL BIT DOES NOT MEAN THE SAME THING FOR A RADIX
      // CONVERSION, and this guard used to refuse LCV because of it.
      // Reference Manual printed p.71, "Radix Conversion Operations",
      // under Format: "In this case, **bit 53, the radix modifier,
      // describes the format of the ORIGINAL field** and also
      // determines the type of conversion, binary to decimal or
      // decimal to binary."  p.72 says it again: "If this bit is
      // zero, the original field is binary; if this bit is one, the
      // original field is decimal."
      //
      // So for LCV the bit is not "do decimal arithmetic" -- it is
      // which way to convert, and a decimal-to-binary LOAD CONVERTED
      // is the ONLY thing it can mean.  Refusing it was refusing the
      // operation's normal case.
      //
      // Decimal ARITHMETIC is still unimplemented and still refused;
      // only code 000011, LCV, is let past here.
      // LCV, CV and LTRCV are the radix conversion operations:
      // the decimal modifier SELECTS A DIRECTION for them rather
      // than asking for decimal arithmetic, so the blanket refusal
      // below must let all three past.  (DCV, code 59, the fourth, is
      // built since 2026-11-16; the refusal itself is gone, below.)
      Bool radixConv = (vi.code == 6'b000011)     // LCV
                    || (vi.code == 6'b011011)     // CV
                    || (vi.code == 6'b100011);    // LTRCV
      // A DECIMAL UNSIGNED STORE WAS BUILT on 2026-11-08, because MCP's
      // $TIME needs it (printed p.300 line 33, "ST(DU,63,8),0.0($1)",
      // reached from the CLOCK command).
      //
      // >>> DECIMAL ADDITION, LOAD AND STORE ARE BUILT SINCE 2026-11-16
      // (G2.3 stage 1). <<<  The list of what this gate lets past is
      // StretchVFL's vflDecimalBuilt, which the I-box's prepareExec asks
      // too; `radixConv` above is kept for the arms that test it.  The
      // decimal sums go through mkDecBox (StretchSAU.bsv) by the
      // NeedBox bail; see each arm's DECIMAL note.
      //
      // >>> AND THE GATE IS GONE, 2026-11-16: with decimal LFT and DCV
      // built, every one of the twenty-four VFL integer codes executes
      // in both radices, so `vflDecimalBuilt` was true of every code
      // StretchDecode admits and the refusal it guarded could not fire.
      // It was removed here and in the I-box's prepareExec in one
      // change (decks/vfl_decimal_refused.strap now pins decimal LFT
      // executing, where it pinned the refusal). <<<
      // >>> PROGRESSIVE INDEXING WITH X0 IS OP, AND THAT IS PRINTED,
      // not inferred -- cited 2026-10-29, having been an uncited
      // refusal in both VFL arms until then. <<<  Reference Manual
      // printed p.21 (PDF 24), read at the ink:
      //
      //   "In progressive indexing, the value field, bits 0-24 of the
      //   index specified by I, is used as the effective address.  IF
      //   PROGRESSIVE INDEXING WITH INDEX REGISTER X0 IS SPECIFIED,
      //   INDICATOR OP (OPERATION CODE INVALID) IS SET."
      //
      // Index field 0 means "no indexing" for ordinary addressing --
      // see effAddr24's `if (idx == 0) return raw` -- and progressive
      // indexing has no register to advance, so the machine refuses it.
      // Pinned by decks/vfl_progressive_index0.strap.
      if (isProgressive && vi.a.i1 == 0)
        ind = setOpInvalid(ind);
      else begin
        Bit#(7) len_ = effLength(vi.a.length);
        Bit#(4) bsz  = effByteSize(vi.a.bs);
        Bool immediate = (vi.a.p == 4);
        IndexWord xIdx = st.readIndex(vi.a.i1);
        BitAddr ea = isProgressive ? xIdx.addr : effAddr24(st, vi.a.addr, vi.a.i1);
        Bit#(8) offSh = zeroExtend(vi.a.offset);
        Bool vflOk = True; // p.21: a suppressed VFL op (ST/M+
                            // immediate-or-crossing) skips the
                            // progressive increment too.
        Bit#(2) vflReadsUsed = 0; // how many prefetch slots THIS
                            // arm's own (non-immediate) read already
                            // consumed once it completes -- the
                            // progressive-indexing block below reads
                            // this to pick up at the next free slot
                            // for its own refill read, instead of
                            // colliding with (and silently reading
                            // stale data from) whatever slot this
                            // arm already used. Found via xw_refill's
                            // regression failure: ST's RMW read and
                            // the refill read both defaulted to
                            // prefetch[0]/prefetchCount>=1, so the
                            // refill read was never actually issued.
        Bool vflWriteArmHandled = False; // ST/M+ set this when THEY
                            // resolve their own progressive update
                            // inline (see their arms below) instead
                            // of via the shared trailing block --
                            // required because st.writeWord and a
                            // refill's readWordReq both route through
                            // storage's single BRAM port's
                            // request.put, and bsc (correctly)
                            // refuses two request.put call sites in
                            // one execute() invocation (G0004) even
                            // when they're on provably-exclusive
                            // paths across different case arms --
                            // found when this fix's first version hit
                            // exactly that conflict in RL_stepRnx.

        // Progressive-index bookkeeping, computed up front from
        // Reg-only state (xIdx, the instruction's own fields) -- no
        // BRAM dependency at all. Arms that also write to storage
        // (ST/M+) need to know BEFORE they act whether a refill read
        // will also be required, so they can defer their write until
        // both reads are in hand rather than writing immediately and
        // then also trying to issue a refill request in the same
        // execute() call.
        Tuple2#(IndexWord, Bool) vflPx = progressiveIndex(vi.a, xIdx);
        IndexWord vflPx1 = tpl_1(vflPx);
        Bool vflNeedsRefill = tpl_2(vflPx);

        // DF, p.32 class 1: "the effective address of all fetch-type
        // operations with a direct address".  L, + (and - , which is
        // + with invert) and K read their field and leave it alone;
        // ST and M+ write it back, so their read belongs to a STORE
        // and signals DS at the write below.  That distinction is why
        // this is gated by opcode instead of sitting at the one
        // readWordReq all of them funnel through.
        //
        // IMMEDIATE ADDRESSING HAS NO STORAGE OPERAND -- p.32 says
        // "with a direct address" -- so it is excluded rather than
        // monitored against the instruction's own address field.
        //
        // BOTH WORDS OF A CROSSING FIELD.  p.31: "an instruction or
        // data field which straddles a boundary always gives an
        // address monitoring signal."  This model compares one word
        // address at a time, so a crossing field asks twice, which is
        // that rule for the two-word case.
        //
        // RUN ON EVERY CALL, including the one that bails out for the
        // operand read: that call's `ind` is discarded (execute()
        // returns entry values when needsRead is Valid), and the
        // resuming call reaches this line again with the same `ea`.
        //
        // >>> WHICH CODES: vflRef, SHARED WITH StretchIBox.prepareExec,
        // 2026-11-18. <<<  This was a seven-code list (L, LWF, +, K, LFT,
        // LTRS, *+) that left out +MG, KF, KE, KFE, KR, KFR, *, /, LCV and
        // LTRCV, every one of them fetch-type by p.32's definition; see
        // vflRef's note for the pages.  decks/cwf_df_fetch_type.strap.
        Bool dfApplies = vflDfApplies(vflRef(vi.code) == VflRefFetch, immediate);
        Bool dfSupp = False;
        if (dfApplies) begin
          ind = fieldDfSignal(st, ea, len_, ind);
          dfSupp = fieldDfSuppresses(st, ea, len_);
        end

        // DF'S MASK-DEPENDENT HALF, p.45 item 20: "If the
        // corresponding mask bit was one, the fetch did not take
        // place, and the entire operation was suppressed."  ENTIRE,
        // so the guard goes round the opcode dispatch AND round the
        // shared progressive-index block below it, not just round the
        // read: no readWordReq is issued, no accumulator write, no
        // result indicators, no progressive update and no class-3
        // refill signal, because none of those addresses is then
        // "actually used" (p.32).  `next` is untouched, which is
        // p.52's item 3 -- the instruction counter still steps.
        //
        // WHICH RULE THIS IS, since two of them reach this arm.  The
        // alert here arises on the operand FETCH, so it is p.32 class
        // 1 and Figure 11's Class S -- full suppression.  It is NOT
        // p.53's "an alert of Class S during progressive indexing
        // suppresses only the indexing portion", which is a different
        // (and unimplemented) rule for an alert raised on the REFILL
        // address further down.  A progressive L whose data address is
        // protected loses its indexing too, because the whole
        // operation goes, not because of that sentence.
        //
        // >>> ADDRESS INVALID, 2026-11-18: the same "nothing at all". <<<
        // Reference Manual printed p.21 (PDF 24): "When an effective word
        // address is obtained which does not correspond to a core storage
        // location that is physically available in a particular
        // installation, indicator AD, address invalid, is turned on.  An
        // instruction with an invalid data address is executed as a NO
        // OPERATION instruction."  printed p.45 item 16 (PDF 48) says it
        // of "the effective operand address of the instruction just
        // attempted".  Only the Fp arm asked installed() before this; a
        // VFL L at (8)400000.0 read zero (StretchMemory's answer past
        // installed core) and never set AD, and a progressive store there
        // still advanced its index (decks/cwf_address_invalid.strap), while
        // the I-box's prepareExec already called it "completes without
        // fetch".
        // Immediate addressing names no storage word, and CV's operand is
        // the accumulator (fetchesOperand's note), so neither is asked.
        // The FIRST word only: a crossing field whose second word alone is
        // uninstalled is not handled here (CHOSEN, no deck reaches it).
        // (CV and DCV: vflRef's VflRefNone -- DCV, printed p.74, has no
        // storage operand either, and was asked until 2026-11-18.)
        Bool adSupp = !immediate && vflRef(vi.code) != VflRefNone
                   && !installed(baWord(ea));
        if (adSupp) ind = setBit(ind, ind_AD, 1);
        if (dfSupp || adSupp) begin
          // suppressed: deliberately nothing at all
        end else begin
        // DECIMAL *, *+ AND / ARE LOAD TRANSIT AND SET (printed p.68:
        // "If decimal is specified, this operation has the same action
        // as LOAD TRANSIT AND SET, except that the two high-order bits
        // of the left zeros counter are set to zeros"; p.69 *+ "10";
        // p.70 DIVIDE "01"), so they are dispatched to LTRS's arm, which
        // reads vi.code for those two bits.
        Bool ltrsAction = (vi.code == 6'b111101)
                       || (vi.m.decimal == 1 && (vi.code == 6'b011001     // *
                                              || vi.code == 6'b111001     // *+
                                              || vi.code == 6'b011101));  // /
        // What the family functions take (VflCtx, VflArm): the values
        // above, and this call's running state as it stands here.
        VflCtx cx = VflCtx { opKey: ltrsAction ? 6'b111101 : vi.code,
                             vi: vi, prefetch: prefetch,
                             prefetchCount: prefetchCount,
                             boxResult: boxResult, radixConv: radixConv,
                             isProgressive: isProgressive, len_: len_,
                             bsz: bsz, immediate: immediate, xIdx: xIdx,
                             ea: ea, offSh: offSh, vflPx1: vflPx1,
                             vflNeedsRefill: vflNeedsRefill };
        VflArm armIn = VflArm { needsRead: needsRead, needsBox: needsBox,
                                vflPending: vflPending,
                                connCounts: connCounts,
                                tailWrite: tailWrite, ind: ind,
                                vflOk: vflOk, vflReadsUsed: vflReadsUsed,
                                vflWriteArmHandled: vflWriteArmHandled,
                                commit: vc };
        case (cx.opKey)
          6'b000101, 6'b100101,
          6'b000001, 6'b100001: begin // vflLoadAddFamily
            VflArm fr = vflLoadAddFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b001101, 6'b101101: begin // vflStoreFamily
            VflArm fr = vflStoreFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b011001,
          6'b001011, 6'b111001,
          6'b011101: begin // vflMulDivFamily
            VflArm fr = vflMulDivFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b001001, 6'b101011, 6'b101001: begin // vflMemAddFamily
            VflArm fr = vflMemAddFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b010001, 6'b110001, 6'b010011, 6'b110011, 6'b010101, 6'b110101: begin // vflCompareFamily
            VflArm fr = vflCompareFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b000011,
          6'b011011: begin // vflConvertFamily
            VflArm fr = vflConvertFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b100011,
          6'b111011: begin // vflConvertTransitFamily
            VflArm fr = vflConvertTransitFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          6'b111101: begin // vflDecimalFamily
            VflArm fr = vflDecimalFamily(st, cx, armIn);
            needsRead = fr.needsRead;   needsBox = fr.needsBox;
            vflPending = fr.vflPending; connCounts = fr.connCounts;
            tailWrite = fr.tailWrite;   ind = fr.ind;   vflOk = fr.vflOk;
            vflReadsUsed = fr.vflReadsUsed;
            vflWriteArmHandled = fr.vflWriteArmHandled;   vc = fr.commit;
          end
          default: begin
            $display("StretchCore:   OP site = vflIntOp/unimplemented-code  code=%b decimal=%0d",
                     vi.code, vi.m.decimal);
            ind = setOpInvalid(ind);
            vflOk = False;
          end
        endcase

        // The progressive-index write-back is threaded out to a
        // SEPARATE return channel (`vflPending`, realized as a real
        // `st.writeIndex` call by the CALLER, StretchCore.step) --
        // not folded into this function's own `doIdxWrite` (used by
        // every other format below). Reason: L/ST/+/M+ each already
        // call `st.writeWord` (via writeAcc/writeField) from inside
        // this same `case (vi.code)`; once two or more of those
        // arms ALSO conditionally call `st.writeIndex` (even via the
        // shared `doIdxWrite` local), bsc's scheduler reports
        // spurious G0004 write/write conflicts between arms that
        // are mutually exclusive by construction. No other format
        // in this file has an arm that both writes general storage
        // and writes an index register, so this is the first place
        // that combination arises -- isolating the index write into
        // a value returned from (rather than performed inside) this
        // function was the fix that survived bisection (see the
        // exploratory diagnosis in git history / session notes: the
        // same code, with the write left inside this function,
        // reproduced the conflict even reduced to just two
        // memory-writing VflInt arms with all other sites removed).
        // Guarded on needsRead too, not just isProgressive/vflOk:
        // if the arm above bailed out waiting on a BRAM-eligible
        // read, this must NOT run -- it would set vflPending and
        // mutate ind despite the instruction not actually having
        // completed, breaking the bail-out contract (see execute()'s
        // own header comment: nothing after a bail may touch the
        // shared outputs).
        if (!isValid(needsRead) && isProgressive && vflOk && !vflWriteArmHandled) begin
          // L/+/K's shared progressive-index completion: their own
          // read (if any) never collides with a refill read (they
          // only write to Regs -- accumulator/indicators -- not
          // storage), so this can safely bail for the refill itself
          // when needed. ST/M+ instead resolve their own progressive
          // update inline in their arms above (vflWriteArmHandled),
          // since THEIR completion is a storage write that cannot
          // share an execute() call with a new read request -- see
          // vflWriteArmHandled's own comment. vflPx1/vflNeedsRefill
          // computed once, up front, before the case (see there).
          begin
            // (A crossing field plus a refill was refused here with OP
            // until 2026-11-17: it needed a third prefetch slot, which
            // NPrefetch now provides.)
            // DF, p.32 class 3.  INSIDE this else, not beside the
            // test above it: that arm suppresses the whole operation
            // (a crossing-field read plus a refill would need a third
            // prefetch slot), so no refill read happens there, and
            // p.32 monitors addresses "actually used".  Gated on
            // vflNeedsRefill because this block runs for EVERY
            // progressive VFL operation, refill or not.
            if (vflNeedsRefill) ind = dfSignal(st, zeroExtend(vflPx1.refill), ind);
            // Masked on, DF suppresses the index part (refillIndexPart), and
            // the refill word is not read.
            if (vflNeedsRefill && dfSuppresses(st, zeroExtend(vflPx1.refill))) begin
              // suppressed: the index register and its indicators stand
            end else if (vflNeedsRefill && prefetchCount < vflReadsUsed + 1) begin
              needsRead = tagged Valid zeroExtend(vflPx1.refill);
            end else begin
              Bit#(2) slot = vflReadsUsed;
              IndexWord px2 = vflNeedsRefill ? unpackIndexWord(prefetch[slot]) : vflPx1;
              vflPending = tagged Valid tuple2(vi.a.i1, px2);
              ind = setIndexResultIndicatorsF(ind, vflPx1); // pre-refill state, p.21
            end
          end
        end
        end  // DF suppression (mask 1): the whole arm, dispatch and
             // progressive-index block alike, is skipped.  Written as
             // a bare `end` rather than by re-indenting 350 lines --
             // the same shape the floating-point arm's `end // AD
             // guard` already uses below.
      end
    return VflOutcome{needsRead: needsRead, vflPending: vflPending, ind: ind,
                      connCounts: connCounts, needsBox: needsBox,
                      tailWrite: tailWrite, commit: vc};
  endactionvalue
endfunction

// ---------------------------------------------------------------------
// CONNECTIVES (the sixteen boolean functions), lifted whole out of
// execute().
//
// ITS BOUNDARY IS EXACTLY vflIntOp'S, which is why it returns the same
// VflOutcome rather than a type of its own: over 155 lines it touches
// needsRead, vflPending and ind and nothing else of execute()'s
// locals -- no doIdxWrite, no idxWriteVal, no ioStart, no io., no
// next, no fallthrough, no pc, no len -- and of storage only readIndex
// and writeWord.  The two VFL-format arms ask the caller for the same
// three things because they share the format, and the shared type says
// so.
//
// needsRead is threaded rather than returned for the same reason it is
// in vflIntOp: the trailing progressive-index block reads it.
// ---------------------------------------------------------------------

// CONNECT TO MEMORY'S END, shared by its refill path and its main path
// (2026-11-17).  printed p.76: "In CONNECT TO MEMORY, the counts are made
// on the result field after it is converted to the byte size of the
// storage operand" and "The counts are set at the end of the connective
// operations"; MOP on, RZ / RGZ from the stored field (p.76).  When the
// store was suppressed for DS (vflFieldStore) the operation is
// terminated (p.32): DS on, and neither the counts nor the indicators.
function Tuple2#(Word64, Maybe#(Tuple2#(Bit#(7), Bit#(7))))
    cmFinish(Word64 ind, Bool ds, Bit#(64) result, Bit#(7) len_);
  Bit#(8)   w = zeroExtend(len_);
  Bit#(128) v = zeroExtend(result) & ((128'b1 << w) - 1);
  return ds ? tuple2(setBit(ind, ind_DS, 1), tagged Invalid)
            : tuple2(setConnectiveIndicatorsF(ind, True, result == 0),
                     tagged Valid tuple2(connLeftZeros(v, w), connAllOnes(v)));
endfunction

// A connective's counts put over its crossing tail when the tail is word
// 7 (printed p.76, the counts "are set at the end of the connective
// operations"; p.36, bits 17-23 and 44-50 of location 7).  See the
// Connective arm in execute() and StretchStorage's commitCounts.
function Maybe#(Tuple2#(WordAddr, Word64))
    countsOverTail(Maybe#(Tuple2#(WordAddr, Word64)) tw,
                   Maybe#(Tuple2#(Bit#(7), Bit#(7))) counts);
  Maybe#(Tuple2#(WordAddr, Word64)) r = tw;
  if (tw matches tagged Valid {.a, .v} &&& a == addrLeftZerosCount)
    if (counts matches tagged Valid {.l, .o})
      r = tagged Valid tuple2(a, { v[63:47], l, v[39:20], o, v[12:0] });
  return r;
endfunction

function ActionValue#(VflOutcome)
    connectiveOp(StretchStorage st, ConnInstr cn,
                 Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, Word64 ind0,
                 HWordAddr pc);
  actionvalue
    Maybe#(WordAddr) needsRead = tagged Invalid;
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = tagged Invalid;
    Maybe#(Tuple2#(Bit#(7), Bit#(7))) connCounts = tagged Invalid;
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = tagged Invalid;
    Word64 ind = ind0;
    VflCommit vc = vflNoCommit;          // its writes (VflCommit), A2
    Word64 accSb = st.readAccSign();   // what writeAcc read: see vcAcc

      Bool isProgressive = (cn.a.p != 0 && cn.a.p != 4);
      Bool immediate = (cn.a.p == 4);
      // >>> PROGRESSIVE INDEXING WITH X0 IS OP, AND THAT IS PRINTED,
      // not inferred -- cited 2026-10-29, having been an uncited
      // refusal in both VFL arms until then. <<<  Reference Manual
      // printed p.21 (PDF 24), read at the ink:
      //
      //   "In progressive indexing, the value field, bits 0-24 of the
      //   index specified by I, is used as the effective address.  IF
      //   PROGRESSIVE INDEXING WITH INDEX REGISTER X0 IS SPECIFIED,
      //   INDICATOR OP (OPERATION CODE INVALID) IS SET."
      //
      // Index field 0 means "no indexing" for ordinary addressing --
      // see effAddr24's `if (idx == 0) return raw` -- and progressive
      // indexing has no register to advance, so the machine refuses it.
      // Pinned by decks/vfl_progressive_index0.strap.
      if (isProgressive && cn.a.i1 == 0) begin
        $display("StretchCore:   OP site = conn/progressive-with-index-0");
        ind = setOpInvalid(ind);
      end else if (cn.suffix == conn_CM && immediate) begin
        // CM + immediate: "Immediate addressing is not possible in
        // operations whose result is placed in storage... the
        // operation is not performed and the OP indicator is turned
        // on" (p.56) -- same rule already enforced for VflInt's
        // ST/M+ above.
        $display("StretchCore:   OP site = conn/CM-immediate");
        ind = setOpInvalid(ind);
      end else begin
        Bit#(7) len_ = effLength(cn.a.length);
        // THE BYTE SIZE, WHICH THIS ARM USED TO IGNORE ENTIRELY.
        // Reference Manual printed p.75 makes it the whole shape of a
        // connective: a storage byte narrower than eight bits is
        // zero-extended to eight before the connective is applied,
        // and the accumulator operand is "composed of as many bytes
        // as there are in the addressed storage field" -- eight bits
        // each.  See StretchVFL's connExpand for the quotations and
        // for why byte size eight comes out bit-identical to the flat
        // field this arm used before.
        Bit#(4) bsEff = effByteSize(cn.a.bs);
        IndexWord xIdx = st.readIndex(cn.a.i1);
        BitAddr ea = isProgressive ? xIdx.addr : effAddr24(st, cn.a.addr, cn.a.i1);
        // THE OFFSET IS TAKEN LITERALLY, IN BITS, and that is a
        // SETTLED QUESTION with a refutation behind it -- do not
        // "fix" it by rounding to a byte boundary.
        //
        // The rounding is tempting and three strands seemed to
        // support it.  p.75's own sentence admits it ("Any offset may
        // be specified and the field is processed in eight-bit bytes
        // STARTING WITH THE OFFSET"); p.57 states the exact
        // structural analogue for decimal, as a property of the
        // machine rather than of the programmer ("the offset is
        // limited to these digit positions and hence to a multiple of
        // four by ignoring the two low-order bits of the offset");
        // and MCP's own error routine only prints a correct address
        // under it -- printed p.5 line 12's "LF(BU,21,3),X ERR AD,1"
        // carries offset ONE while lines 15 and 17 consume the result
        // at offsets 8 and 0, which want the seven result bytes
        // byte-aligned.  Measured on the bootstrap: literal, the
        // console's seven digit slots receive 0, 0, 0, 12, 12, 4, 8,
        // every digit exactly doubled; rounded, they receive
        // 0, 0, 0, 6, 6, 2, 4, the address.
        //
        // **IT WAS BUILT THAT WAY AND THE FULL SUITE KILLED IT: 56
        // SECTIONS, ALL OF jb_af1c AND THE PAU GATES.**  The
        // floating-point diagnostic checks every result with
        // "CT0110(BU,60),ROS,4" -- a connective at OFFSET 4 -- and
        // the comparison only works if those four bits are honoured.
        // IBM's own diagnostic is a far stronger oracle than a
        // three-strand inference, and it says the offset is bits.
        //
        // So MCP's console address comes out doubled, and that is now
        // an open question about MCP's four-instruction sequence
        // rather than about this line.  docs/NEXT.md carries it with
        // both measurements.
        Bit#(8) offSh = zeroExtend(cn.a.offset);
        Bool vflOk = True; // p.21/22: a suppressed VFL-format op skips
                            // the progressive increment too, same
                            // rule as VflInt.
        Bit#(2) vflReadsUsed = 0; // see VflInt's identical field above
                            // for why this exists (xw_refill bisection).
        Bool vflWriteArmHandled = False; // see VflInt's identical field
                            // above -- CM (the only suffix here that
                            // writes to storage) sets this when it
                            // resolves its own progressive update
                            // inline, same reason as VflInt's ST/M+.

        // Progressive-index bookkeeping, hoisted up front for the
        // same reason as VflInt's identical block: CM needs to know
        // BEFORE it reads/writes whether a refill will also be
        // needed, so it can defer its write rather than issue one in
        // the same execute() call as a refill's readWordReq.
        Tuple2#(IndexWord, Bool) vflPx = progressiveIndex(cn.a, xIdx);
        IndexWord vflPx1 = tpl_1(vflPx);
        Bool vflNeedsRefill = tpl_2(vflPx);

        // DF, p.32 class 1 -- see vflIntOp's fuller note above.  CT's
        // result "is not placed anywhere" (p.76) and C's goes to the
        // accumulator, so both are fetch-type; CM writes the field
        // back and is not.
        Bool dfSupp = False;
        // (connFetchType / vflDfApplies / fieldDf*: shared with
        // StretchIBox.prepareExec since 2026-11-18, see vflRef.)
        if (vflDfApplies(connFetchType(cn.suffix), immediate)) begin
          ind = fieldDfSignal(st, ea, len_, ind);
          dfSupp = fieldDfSuppresses(st, ea, len_);
        end

        // DF'S MASK-DEPENDENT HALF -- see dfSuppresses, and vflIntOp's
        // identical guard, for the sourcing.  connectiveOp carries its
        // OWN copy of the trailing progressive-index block, so this
        // needs its own guard for exactly the reason the class-3 work
        // needed its own signal here: a check on vflIntOp's says
        // nothing about this one.
        //
        // ADDRESS INVALID (printed p.21, p.45 item 16) -- see vflIntOp's
        // identical guard, 2026-11-18, for the sourcing; this arm needs
        // its own for the same reason the DF guard does.
        Bool adSupp = !immediate && !installed(baWord(ea));
        if (adSupp) ind = setBit(ind, ind_AD, 1);
        if (dfSupp || adSupp) begin
          // suppressed: deliberately nothing at all
        end else begin
        // >>> CM MAY CROSS A WORD BOUNDARY, 2026-11-06, AND MCP IS
        // AGAIN THE SOURCE THAT SAYS IT MUST. <<<  Printed p.78 line
        // 42, "SF(BU,40,8),TREELX" at 004542.00, is CONNECT TO MEMORY
        // 0101 (the store connective, assembled 004435.50 80 050000.12
        // F0 and checked by tests/verify_mcp_bootstrap_p78.py) of
        // forty bits at bit 40: bits 40-79 of the pair.  Refused, it
        // left OP set through the rest of IPL, and MCP's body, once it
        // enabled interrupts, typed "MCP ERROR- ... OP INTERRUPT AT
        // ABOVE LOCATION".  It is now written the way ST's crossing
        // store is (vflIntOp's ST arm): both words read, the field
        // inserted across the pair, the head through writeWord and the
        // tail through writeWordTail (or, below word 32, tailWrite).
        // (A CM crossing field whose second word is below 32, or which
        // also needs a refill, was refused here with OP until 2026-11-17,
        // for ST's two reasons; both are built, as in ST's arm.)
        if (cn.suffix == conn_CM && vflNeedsRefill) begin
          // CM with a refill also pending: deferred-write shape, same
          // as VflInt's ST -- own field word first, refill second,
          // write only once both are in hand (see vflWriteArmHandled's
          // comment above for why this can't share the generic
          // C/CT/CM read-then-dispatch path below). CM is
          // non-crossing and non-immediate here (crossing-with-refill
          // and immediate are forced invalid above), so its own read is
          // always exactly 1 slot.
          vflWriteArmHandled = True;
          // DF, p.32 class 3: raised below with the refill, and only
          // when the store was not suppressed (refillDfNote).  CM's own
          // field word gets no DF: it is read and written back, so p.32
          // puts it on the DS side.
          WordAddr w0 = baWord(ea);
          Bit#(6) off = baBit(ea);
          // A crossing field reads both its words before the refill word
          // (2026-11-17; the third prefetch slot).
          Bool cmCross = fieldCrosses(ea, len_);
          Bit#(2) cmReads = cmCross ? 2 : 1;
          if (prefetchCount >= vflRmwNeed(cmCross, True)) begin
            Word64 mHiWord = prefetch[0];
            Bit#(64) m = extractFieldBits(prefetch[0], cmCross ? prefetch[1] : 0, off, len_);
            SM128 acc = readAcc(st);
            // Byte-expanded, p.75 -- same three lines as the main
            // C/CT/CM site below.  CM's result is then contracted
            // back to the storage byte size before it is written and
            // before Result Zero is judged ("In CONNECT TO MEMORY,
            // the counts are made on the result field AFTER it is
            // converted to the byte size of the storage operand").
            match {.mVec, .maskVec, .*} = connExpand(m, len_, bsEff);
            Bit#(128) aVec = (acc.mag >> offSh) & maskVec;
            Bit#(128) rVec = applyConnective(cn.conn, mVec, aVec) & maskVec;
            Bit#(64) result = connContract(rVec, len_, bsEff);
            // The store, one word or two, with p.32's protection test
            // (vflFieldStore; the one-word store had none until
            // 2026-11-17), and the counts and indicators as the main path
            // below sets them (cmFinish) -- this path set no counts at
            // all until 2026-11-17, though p.76 makes them part of every
            // connective.
            match {.cmDs, .cmTail, .cmDsVc} = vflFieldStorePlan(st, vc, ea, len_, result,
                                                    mHiWord, prefetch[1]);
            vc = cmDsVc;
            tailWrite = cmTail;
            match {.cmInd, .cmCounts} = cmFinish(ind, cmDs, result, len_);
            ind = cmInd;
            connCounts = cmCounts;
            if (!cmDs) begin   // p.22: an exception in the VFL part suppresses the entire operation
              match {.rfGo, .rfInd} = refillIndexPart(st, vflPx1, ind);   // refillDfNote
              if (rfGo) vflPending = tagged Valid tuple2(cn.a.i1, unpackIndexWord(prefetch[cmReads]));
              ind = rfInd;
            end
          end else
            needsRead = tagged Valid vflRmwNextRead(prefetchCount, w0, cmCross,
                                                    zeroExtend(vflPx1.refill));
        end else begin
          Bit#(64) m = 0;
          Word64 mHiWord = 0; // valid only for CM (the only suffix
                               // that writes back); see below.
          Word64 mLoWord = 0;  // and the second word, when CM's field
                               // crosses into it.
          // THE OPERAND FETCH IS vflFetchOperand's (2026-11-19, plan §1c
          // step 5e): C/CT/CM all share it, and since 2026-11-06 all
          // three may take the two-read crossing path (CM's "MAY CROSS"
          // note above).  CM is still guaranteed !immediate by the check
          // further above, and keeps the words it read for the write
          // back: the first whenever the field is in hand, the second
          // when it crosses.  (The CM read-modify-write path above has
          // its own ladder: its refill word is read with the field's.)
          VflFetch vf = vflFetchOperand(immediate, ea, len_, prefetch, prefetchCount);
          m = vf.raw;
          vflReadsUsed = vf.used;
          if (vf.read matches tagged Valid .ra) needsRead = tagged Valid ra;
          if (cn.suffix == conn_CM && vf.used >= 1) mHiWord = prefetch[0];
          if (cn.suffix == conn_CM && vf.used == 2) mLoWord = prefetch[1];
          if (!isValid(needsRead) && !vflRefillOutstanding(st, vflPx1, vflNeedsRefill, prefetchCount, vflReadsUsed)) begin
            SM128 acc = readAcc(st);
            // p.75's byte expansion.  `maskVec` marks exactly which
            // bits take part: every bit of every full byte, and only
            // the in-field bits of a short high-order byte.  At byte
            // size eight it is the low `len_` bits -- the old
            // `fieldMask` -- so nothing here moves for the thirty-odd
            // connective sections already in the suite.
            match {.mVec, .maskVec, .*} = connExpand(m, len_, bsEff);
            Bit#(128) aVec = (acc.mag >> offSh) & maskVec;
            Bit#(128) rVec = applyConnective(cn.conn, mVec, aVec) & maskVec;
            // CONNECT and CONNECT FOR TEST judge the result at byte
            // size eight; CONNECT TO MEMORY judges it after the
            // contraction (p.76, "Counts and Indicators").
            Bit#(64) result = connContract(rVec, len_, bsEff);
            Bool resultZero = (cn.suffix == conn_CM) ? (result == 0) : (rVec == 0);
            Bool cmDs = False;   // CM's store suppressed for DS (vflFieldStore)


            case (cn.suffix)
              conn_C: begin // C: result replaces the accumulator
                              // field; the rest of the accumulator is
                              // unchanged (p.76 "In CONNECT... The
                              // remainder of the accumulator remains
                              // unchanged").  The field is now the
                              // EXPANDED one -- seven eight-bit bytes
                              // for MCP's LF(BU,21,3), not 21 bits.
                Bit#(128) fieldMask128 = maskVec << offSh;
                Bit#(128) resultSh = rVec << offSh;
                SM128 merged = SM128 { sign: acc.sign,
                                        mag: (acc.mag & ~fieldMask128) | resultSh };
                vc = vcAcc(vc, accSb, merged);
              end
              conn_CM: begin
                // One word or two, both compared when the field crosses
                // (p.31), and -- since 2026-11-17 -- the one-word store
                // compared too (p.32); see vflFieldStore.
                match {.ds, .tw, .dsVc} = vflFieldStorePlan(st, vc, ea, len_, result,
                                                  mHiWord, mLoWord);
                vc = dsVc;
                cmDs = ds;
                if (ds) vflOk = False;   // p.22: an exception in the VFL part suppresses the entire operation
                tailWrite = tw;
              end
              conn_CT: begin end // CT: result discarded, indicators only
              default: ind = setOpInvalid(ind); // unreachable: StretchDecode's
                                                 // isConnSuffix only admits these
                                                 // three patterns; kept for bsc's
                                                 // exhaustiveness check, same style
                                                 // as VflInt's own default arm above.
            endcase

            // THE COUNTS, printed pp.75-76.  "In CONNECT and CONNECT
            // FOR TEST, the counts are made on the result field with
            // byte size eight.  In CONNECT TO MEMORY, the counts are
            // made on the result field after it is converted to the
            // byte size of the storage operand."
            //
            // SET AT THE END, which is both what printed p.76 says
            // -- "the counts are set at the end of the connective
            // operations, so their previous values may be used as
            // operands in the operation" -- and what the model does:
            // StretchStorage's commitCounts takes the counts over a
            // CONNECT TO MEMORY field store into word 7 in the same
            // clock, and countsOverTail puts them into a word-7 tail.
            if (cn.suffix == conn_CM) begin
              // CM's end is cmFinish's, shared with the refill path above.
              match {.cmInd, .cmCounts} = cmFinish(ind, cmDs, result, len_);
              ind = cmInd;
              connCounts = cmCounts;
            end else begin
              Bit#(8) cntWidth = topBitPlus1(maskVec);
              Bit#(128) cntVal = rVec & ((128'b1 << cntWidth) - 1);
              connCounts = tagged Valid tuple2(connLeftZeros(cntVal, cntWidth),
                                               connAllOnes(cntVal));
              ind = setConnectiveIndicatorsF(ind, False, resultZero);
            end
          end
        end

        if (!isValid(needsRead) && isProgressive && vflOk && !vflWriteArmHandled) begin
          // C/CT's shared progressive-index completion (CM resolves
          // its own inline above -- see vflWriteArmHandled). Reuses
          // vflPx1/vflNeedsRefill computed up front; same shape as
          // VflInt's identical trailing block.
          begin
            // (A crossing field plus a refill was refused here with OP
            // until 2026-11-17: it needed a third prefetch slot, which
            // NPrefetch now provides.)
            // DF, p.32 class 3 -- the same reshape vflIntOp's
            // identical block carries, and for the same reason: the
            // arm above suppresses the whole operation, so no refill
            // read happens there.
            if (vflNeedsRefill) ind = dfSignal(st, zeroExtend(vflPx1.refill), ind);
            // Masked on, DF suppresses the index part (refillIndexPart), and
            // the refill word is not read.
            if (vflNeedsRefill && dfSuppresses(st, zeroExtend(vflPx1.refill))) begin
              // suppressed: the index register and its indicators stand
            end else if (vflNeedsRefill && prefetchCount < vflReadsUsed + 1) begin
              needsRead = tagged Valid zeroExtend(vflPx1.refill);
            end else begin
              Bit#(2) slot = vflReadsUsed;
              IndexWord px2 = vflNeedsRefill ? unpackIndexWord(prefetch[slot]) : vflPx1;
              vflPending = tagged Valid tuple2(cn.a.i1, px2);
              ind = setIndexResultIndicatorsF(ind, vflPx1); // pre-refill state, p.21
            end
          end
        end
        end  // DF suppression (mask 1) -- see vflIntOp's matching end
      end
    return VflOutcome{needsRead: needsRead, vflPending: vflPending, ind: ind,
                      connCounts: connCounts, needsBox: tagged Invalid,
                      tailWrite: tailWrite, commit: vc};
  endactionvalue
endfunction

// ---------------------------------------------------------------------
// DIRECT INDEX ARITHMETIC (p.22-23), lifted whole out of execute().
//
// A THIRD SHAPE OF BOUNDARY, and worth saying why there are three
// rather than one.  The Fp classes return only indicators.  The two
// VFL-format arms return indicators, a read request, and a deferred
// index write of their own kind (vflPending).  This one returns
// indicators, a read request, and the SHARED deferred index write --
// doIdxWrite, idxWriteReg, idxWriteVal -- which is a different channel
// from vflPending and exists for the reason the caller's own comment
// gives: bsc will not take two st.writeIndex call sites in one
// execute() invocation, so VflInt's progressive update needed a
// channel of its own and everything else shares this one.
//
// Measured before cutting: over 138 lines this arm never mentions
// vflPending, ioStart, io., next, fallthrough, pc or len, and of
// storage uses only readIndex and writeHWWithWord.
// ---------------------------------------------------------------------
typedef struct {
  Maybe#(WordAddr) needsRead;
  Bool             doIdxWrite;
  Bit#(4)          idxWriteReg;
  IndexWord        idxWriteVal;
  Word64           ind;
  Maybe#(WordAddr) rowStore;    // RNX's store at the old name (ExecDone.rowStore)
} IndexOutcome;

function ActionValue#(IndexOutcome)
    dirIndexOp(StretchStorage st, DixInstr di_,
               Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, Word64 ind0,
               Bool lveTimedOut);
  actionvalue
    Maybe#(WordAddr) needsRead = tagged Invalid;
    Maybe#(WordAddr) rowStore = tagged Invalid;
    Bool doIdxWrite = False;
    Bit#(4) idxWriteReg = 0;
    IndexWord idxWriteVal = IndexWord{addr:0, sign:0, flag:0, spare:0, count:0, refill:0};
    Word64 ind = ind0;

      HWordAddr ea = effAddr19(st, di_.addr, di_.idx);
      IndexWord x = st.readIndex(di_.j);
      // Reference Manual p.24: "The index-flag and index-result
      // indicators are set in all of the preceding direct index
      // arithmetic operations [LX/LV/LC/LR/SX/SV/SC/SR/V+/V+C/V+CR].
      // The index-comparison indicators are unchanged." -- and p.23:
      // they "describe the index after the index modification is
      // completed". So loads set them from the NEW index word and
      // stores from the (unchanged) current one. Before this was
      // added only V+/V+C/V+CR set them; caught by I-Box 1's
      // SIC-B,ZIND block (p.50-51), which tests XF/XCZ/XVGZ/XVLZ/
      // XVZ straight after an LX.
      // DF, p.32 class 1 -- see vflIntOp's fuller note above.  The
      // loads and the compares read a half-word and leave it alone;
      // SX/SV/SC/SR and SVA write it back, so their read belongs to a
      // store and signals DS at the write.  A half-word never crosses
      // a word boundary, so one address is the whole question here.
      // LVE is p.32's class 2: "The effective address at each level".  This
      // asks about the level `di_` names; mkEBox's resume() installs each
      // further level as an LVE of its own address, so each is asked here,
      // and an earlier one's DF arrives in ExSubject.lveDf.  "The specified
      // index is not loaded and remains unchanged" (p.33).
      Bool dixFetchType = (di_.code == dixop_LX) || (di_.code == dixop_LV)
                       || (di_.code == dixop_LC) || (di_.code == dixop_LR)
                       || (di_.code == dixop_KV) || (di_.code == dixop_KC)
                       || (di_.code == dixop_V_PLUS)
                       || (di_.code == dixop_V_PLUS_C)
                       || (di_.code == dixop_V_PLUS_CR)
                       || (di_.code == dixop_LVE);
      // AD, p.45 item 16 and p.21: "An instruction with an invalid data
      // address is executed as a NO OPERATION instruction."
      Bool dfSupp = !installed(ea[18:1]);
      if (dfSupp) ind = setBit(ind, ind_AD, 1);
      else if (dixFetchType) begin
        ind = dfSignal(st, ea[18:1], ind);
        dfSupp = dfSuppresses(st, ea[18:1]);
      end

      // DF'S MASK-DEPENDENT HALF -- see dfSuppresses.  This is the arm
      // routine 1260 TEST 8C case 4 actually exercises: its offending
      // fetch is "LV,$X3,I60AD3" with DF's mask bit stored one, and
      // its error text if the value arrives anyway is "-FETCHED ABOVE
      // UB WITH MASK 1 AND SYSTEM ENABLED."  Suppressing the whole
      // case means the index register keeps its old value, no
      // index-result indicators are set, and V+CR's refill (class 3,
      // below) is never reached -- the deck's own probe is the index
      // VALUE, not the indicators, which is why it can ask that.
      if (dfSupp) begin
        // suppressed: deliberately nothing at all
      end else begin
      case (di_.code)
        dixop_LX: begin // LX -- prefetch/bail-out shape (same as
          // VflInt L/K/+ above). Half-word reads never cross a word
          // boundary (a half-word always fits within the one word
          // it addresses), so this and every other DirIndex
          // read-only arm below needs exactly 0-1 reads, never 2.
          if (prefetchCount >= 1) begin
            idxWriteReg = di_.j; doIdxWrite = True;
            idxWriteVal = unpackIndexWord(prefetch[0]);
            ind = setIndexResultIndicatorsF(ind, idxWriteVal);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_SX: begin // SX
          if (protViolates(st, ea[18:1])) ind = setBit(ind, ind_DS, 1);
          else st.writeWord(ea[18:1], packIndexWord(x));
          ind = setIndexResultIndicatorsF(ind, x);
        end
        dixop_LV: begin // LV
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            idxWriteReg = di_.j; doIdxWrite = True;
            idxWriteVal = IndexWord{addr:h[31:8], sign:h[7:7], flag:x.flag,
                                            spare:x.spare,
                                            count:x.count, refill:x.refill};
            ind = setIndexResultIndicatorsF(ind, idxWriteVal);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_SV: begin // SV -- prefetch/bail-out shape: unlike the
          // read-only arms above, this writes back using the SAME
          // read's response (a genuinely dependent chain), but
          // since writes stay single-cycle throughout this whole
          // migration, resuming with prefetch[0] available is
          // enough to both compute and issue the write in one go --
          // no second bail needed.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            begin
              Bit#(32) nh = {x.addr, x.sign, h[6:0]};
              if (isIndicatorHW(ea)) ind = foldIndicatorHW(ind, ea, nh);
              else if (protViolates(st, ea[18:1])) ind = setBit(ind, ind_DS, 1);
              else writeHWWithWord(st, ea, nh, prefetch[0]);
            end
            ind = setIndexResultIndicatorsF(ind, x);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_LC: begin // LC
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            idxWriteReg = di_.j; doIdxWrite = True;
            idxWriteVal = IndexWord{addr:x.addr, sign:x.sign, flag:x.flag,
                                            spare:x.spare,
                                            count:h[31:14], refill:x.refill};
            ind = setIndexResultIndicatorsF(ind, idxWriteVal);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_SC: begin // SC -- same shape as SV above.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            begin
              Bit#(32) nh = {x.count, 7'b0, h[6:0]};
              if (isIndicatorHW(ea)) ind = foldIndicatorHW(ind, ea, nh);
              else if (protViolates(st, ea[18:1])) ind = setBit(ind, ind_DS, 1);
              else writeHWWithWord(st, ea, nh, prefetch[0]);
            end
            ind = setIndexResultIndicatorsF(ind, x);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_LR: begin // LR
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            idxWriteReg = di_.j; doIdxWrite = True;
            idxWriteVal = IndexWord{addr:x.addr, sign:x.sign, flag:x.flag,
                                            spare:x.spare,
                                            count:x.count, refill:h[31:14]};
            ind = setIndexResultIndicatorsF(ind, idxWriteVal);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_SR: begin // SR -- same shape as SV above.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            begin
              Bit#(32) nh = {x.refill, 7'b0, h[6:0]};
              if (isIndicatorHW(ea)) ind = foldIndicatorHW(ind, ea, nh);
              else if (protViolates(st, ea[18:1])) ind = setBit(ind, ind_DS, 1);
              else writeHWWithWord(st, ea, nh, prefetch[0]);
            end
            ind = setIndexResultIndicatorsF(ind, x);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_V_PLUS, dixop_V_PLUS_C, dixop_V_PLUS_CR: begin // V+ / V+C / V+CR --
          // prefetch/bail-out shape with up to 2 SEQUENTIAL reads:
          // readHW's own half-word read (prefetch[0]), then, only
          // for V+CR when the count reaches zero, a second refill
          // read (prefetch[1]) -- the first arm converted needing 2
          // reads for a genuinely sequential reason (a value from
          // the first read decides whether a second is needed at
          // all), distinct from VflInt's crossing case (2 reads
          // always needed together for one field). Same 2-slot
          // prefetch bound covers both shapes.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            SM128 opnd = SM128{sign: h[7], mag: zeroExtend(h[31:8])};
            SM128 val  = SM128{sign: x.sign, mag: zeroExtend(x.addr)};
            SM128 sum  = smAdd(val, opnd);
            IndexWord x1 = IndexWord{addr: truncate(sum.mag), sign: sum.sign, flag: x.flag,
                                      spare: x.spare,
                                      count: x.count, refill: x.refill};
            if (di_.code != dixop_V_PLUS) x1.count = x1.count - 1;
            Bool needsRefill = (di_.code == dixop_V_PLUS_CR) && (x1.count == 0);
            // DF, p.32 class 3 -- see evalBranch's note.  This is a
            // SECOND monitored address for the same instruction: the
            // half-word operand was already asked about above, through
            // dixFetchType, and this is the refill source.
            if (needsRefill) ind = dfSignal(st, zeroExtend(x1.refill), ind);
            // DF'S MASK-DEPENDENT HALF for class 3 -- see dfSuppresses,
            // and evalBranch's note for why the test precedes the
            // bail-out.  NESTED INSIDE THE CLASS-1 GATE ABOVE AND ABOUT
            // A DIFFERENT ADDRESS: `dfSupp` already asked about the
            // operand half-word at `ea`, and reaching here means that
            // one did not suppress.  This asks about the refill source,
            // the second monitored address of the same instruction, and
            // when it fires the index register keeps its old value and
            // no index result indicators are set.
            if (needsRefill && dfSuppresses(st, zeroExtend(x1.refill))) begin
              // suppressed: deliberately nothing at all
            end else if (needsRefill && prefetchCount < 2) begin
              needsRead = tagged Valid zeroExtend(x1.refill);
            end else begin
              IndexWord x2 = needsRefill ? unpackIndexWord(prefetch[1]) : x1;
              idxWriteReg = di_.j; doIdxWrite = True;
              idxWriteVal = x2;
              ind = setIndexResultIndicatorsF(ind, x1); // reflects state before any refill, p.23
            end
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_KV: begin // KV
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            SM128 opnd = SM128{sign: h[7], mag: zeroExtend(h[31:8])};
            SM128 val  = SM128{sign: x.sign, mag: zeroExtend(x.addr)};
            ind = setIndexCmpIndicatorsF(ind, x, smCompare(val, opnd));
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_KC: begin // KC
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            Cmp3 c = (x.count == h[31:14]) ? CmpEqual : (x.count < h[31:14]) ? CmpLow : CmpHigh;
            ind = setIndexCmpIndicatorsF(ind, x, c);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_LVE: begin // LVE (Load Value Effective) -- INDIRECT
          // ADDRESSING.  Reference Manual printed p.29, read
          // first-hand:
          //
          //   "Even though the instruction class of the final
          //    instruction is determined in order to obtain the
          //    proper effective address, the instruction operation is
          //    not executed. ... The index register in which the
          //    final effective address is to be stored is specified
          //    by the index field J of the original LOAD VALUE
          //    EFFECTIVE instruction.  The fields J of all subsequent
          //    instructions encountered in the operation are
          //    ignored."
          //
          // and printed p.21 for how the address part becomes a
          // 24-bit effective address: "the address part of the
          // instruction, extended with the necessary low-order zeros,
          // is the effective address."
          //
          // MCP's BOOTSTRAP IS WHAT MADE THIS NECESSARY, and it uses
          // exactly one level.  Printed p.3's FIND IPL CHANNEL walks
          // the channels by adding one to the channel field of its
          // own CCW instruction and then does
          //
          //     LVE,15,X1 CCW   - OBTAIN NUMBER OF IPL CHANNEL
          //
          // -- read the CCW it has been modifying, compute THAT
          // instruction's effective address, and keep it.  Every
          // later "0($15)" on pp.3-6 then addresses the channel the
          // IPL came in on.  Measured before this arm existed: the
          // model no-opped the LVE, $15 kept the index word printed
          // p.2's core-sizing loop left in it, SPFL went to channel
          // zero, and the bootstrap stored X ER 05B's address in
          // X ERR AD and printed "UNRJ IN SPACING OVER EOF".
          //
          // THE ADDRESS WIDTH IS NOT GUESSED.  It is the same six-way
          // rule StretchDecode's svaReplaceAddr already applies, from
          // jb_ax3a printed p.140: bits 24-27 = 1000 means a 24-bit
          // bit address; bits 26-27 = 10 means floating point, 18
          // bits, a word address; everything else is 19 bits, a half
          // word address.  Writing it as the three-way test below
          // rather than calling svaReplaceAddr keeps the two in the
          // same shape without pretending one is derived from the
          // other -- SVA replaces a field, this one extracts it.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            Bit#(5) hcode = h[8:4];
            Bool targetIsLve = (instrLen(h) != Full) && (hcode == dixop_LVE);
            if (targetIsLve && !lveTimedOut)
              // A CHAINED TARGET NEVER REACHES HERE UNTIMED: mkEBox's
              // resume() follows the chain itself ("LVE CHAIN" there)
              // and calls execute() with a chained target only once a
              // millisecond has passed.  If one does arrive, the
              // operation is refused out loud rather than silently
              // truncated to one level, as it was before the chain
              // existed.
              ind = setOpInvalid(ind);
            else begin
              BitAddr a = (instrLen(h) == Full) ? h[31:8]
                        : (h[5:4] == 2'b10)     ? {h[31:14], 6'b0}
                        :                         {h[31:13], 5'b0};
              SignedEA sfea = effAddrSigned(st, a, h[3:0]);
              BitAddr fea = sfea.mag;
              idxWriteReg = di_.j; doIdxWrite = True;
              // The VALUE field only (bits 0-24), like LV: p.29 says
              // the final effective address "is placed in the index
              // register", and names only the index flag and index
              // result indicators as the other things that change.
              //
              // THE SIGN IS THE EFFECTIVE ADDRESS'S OWN, read 2026-11-18
              // in the page image, printed p.28 (PDF 31): "Bits 0-24 of
              // the index word specified by J are replaced by the
              // effective value PLUS SIGN of the instruction found at
              // the location specified by the effective address", and
              // again "The final effective value plus sign is placed in
              // the index register".  p.21's "the effective address
              // sign is not used in storage addressing or immediate
              // data fields" is about USING an address; LVE stores one
              // as a value, sign and all.  Until 2026-11-18 this arm
              // stored sign 0 on the belief -- wrong, see effAddrSigned
              // -- that effAddr24 returned a magnitude it did not.  So
              // an LVE whose target indexes negative now loads the
              // magnitude with sign 1 (and XVLZ follows it).
              idxWriteVal = IndexWord{addr:fea, sign:sfea.sign, flag:x.flag,
                                              spare:x.spare,
                                              count:x.count, refill:x.refill};
              ind = setIndexResultIndicatorsF(ind, idxWriteVal);
              // THE TIME-OUT, printed p.29: "the LOAD VALUE EFFECTIVE
              // operation will be terminated, if still active, after one
              // millisecond and indicator USA, unended sequence of
              // addresses, will be turned on.  At time of termination,
              // the final effective address is placed in the index
              // register specified by the J field of the original
              // instruction."  `fea` is the last effective address the
              // chain formed -- that of the LVE just read.  WHICH
              // address "final" means is not settled by the page: the
              // location being read and the address computed from it
              // differ for a chain of two or more, and agree for a
              // one-word loop; decks/lve_chain_usa.strap tests only
              // the latter, so the choice is untested.
              if (targetIsLve) ind = setBit(ind, ind_USA, 1);
            end
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_SVA: begin // SVA (Store Value in Address), Ref. Manual
          // p.29: "The first 18, 19, or 24 bits of the value field of
          // the index word specified by J replace the address field of
          // the instruction specified by the effective address."
          //
          // THE WIDTH COMES FROM THE TARGET, not from SVA: p.29
          // "Address Insertion" -- "The length of the address field is
          // determined from the instruction operation code". That rule
          // is svaReplaceAddr, beside instrLen in StretchDecode, where
          // its whole story lives: jb_ax3a p.140's six-case length tag,
          // why the test is on BITS rather than on decodeHalfWord, and
          // the 768 half-words the two disagree about. It is a function
          // and not inline here so that StretchSvaWidthSweep can sweep
          // the code the model runs rather than a copy of it.
          //
          // The index register is NOT modified; "the index flag and
          // index result indicators are set according to the contents
          // of the index register specified by J", so this takes the
          // store shape (indicators from the unchanged x), like SV.
          if (prefetchCount >= 1) begin
            Bit#(32) h = (ea[0] == 0) ? prefetch[0][63:32] : prefetch[0][31:0];
            Bit#(32) nh = svaReplaceAddr(h, x.addr);
            if (isIndicatorHW(ea)) ind = foldIndicatorHW(ind, ea, nh);
            else if (protViolates(st, ea[18:1])) ind = setBit(ind, ind_DS, 1);
            else writeHWWithWord(st, ea, nh, prefetch[0]);
            ind = setIndexResultIndicatorsF(ind, x);
          end else
            needsRead = tagged Valid ea[18:1];
        end
        dixop_RNX: begin // RNX (Rename), BUILT 2026-11-16 (G2.3 list).
          // Reference Manual printed p.27 (PDF 30), read in the page
          // image:
          //
          //   "The index word in the index register specified by the
          //   field J is stored in the location addressed by the refill
          //   field of X0.  The refill field of X0 is then replaced by
          //   bits 0-17 of the effective address.  The remaining bits
          //   of X0 remain unchanged.  Next, the index word specified
          //   by J is replaced by the word in core storage addressed by
          //   the new refill field of X0.  When either the old or the
          //   new name of the index refers to one of the locations
          //   0-31, the instruction is executed as no-operation and
          //   indicator AD is set.  If the interrupt system is enabled
          //   and if the old name is both out of bounds and invalid,
          //   the AD and DS indicators are set.  If the new name is
          //   both out of bounds and invalid, the AD and DF indicators
          //   are set.  The index flag and index result indicators are
          //   set according to the new contents of the index register
          //   specified by J."
          //
          // THREE WRITES AND A READ, through three channels so that no
          // state is written twice in one rule:
          //   * the store of the old XJ at the OLD name goes through
          //     writeWordTail.  The old name is >= 32 here (0-31 is
          //     the no-op), so it is core storage, which is the only
          //     place the tail register drains to;
          //   * X0's new refill goes through writeWord at word 16 (the
          //     storage dispatch's index arm, StretchStorage);
          //   * XJ's new word goes through the shared deferred index
          //     write, applied by the core in a LATER rule, so when
          //     J = 0 it lands after, and replaces, the refill write --
          //     which is the page's order ("Next, the index word ...").
          // The read (the word at the NEW name) is made first, before
          // either store.  When the two names are one word the page's
          // order has XJ reload what it just stored, so that case
          // takes the old XJ, not the fetched word.
          //
          // CHOSEN, and unexercised by any deck: "out of bounds" is
          // read as the storage-protection test (protViolates, which
          // is already gated on the interrupt system being enabled)
          // and the instruction is then a no-op as for 0-31.  The page
          // names the indicators only.  "Invalid" is not separately
          // tested.
          //
          // ORACLES: jb_ax4b routine 1244 TEST 4 (the 1-31 no-op walk,
          // decks/ibox4_rnx_run.strap) and C22-6578 Problem 1.8, whose
          // nine-statement simulation must agree with the real thing
          // word for word (decks/rnx.strap).
          IndexWord x0 = st.readIndex(0);
          WordAddr oldName = zeroExtend(x0.refill);
          WordAddr newName = ea[18:1];
          if (oldName < 32 || newName < 32)
            ind = setBit(ind, ind_AD, 1);
          else if (protViolates(st, oldName))
            ind = setBit(setBit(ind, ind_AD, 1), ind_DS, 1);
          else if (protViolates(st, newName))
            ind = setBit(setBit(ind, ind_AD, 1), ind_DF, 1);
          else if (prefetchCount >= 1) begin
            st.writeWordTail(oldName, packIndexWord(x));
            rowStore = tagged Valid oldName;    // Table A-2's "store" (ExecDone.rowStore)
            IndexWord nx0 = x0;
            nx0.refill = truncate(newName);
            if (di_.j != 0) st.writeWord(addrIndexBase, packIndexWord(nx0));
            idxWriteReg = di_.j; doIdxWrite = True;
            idxWriteVal = (newName == oldName) ? x : unpackIndexWord(prefetch[0]);
            ind = setIndexResultIndicatorsF(ind, idxWriteVal);
          end else
            needsRead = tagged Valid newName;
        end
        default: ind = setOpInvalid(ind); // unreachable: isValidDirIndexOp
      endcase
      end  // DF suppression (mask 1) -- see vflIntOp's matching end
    return IndexOutcome{needsRead: needsRead, doIdxWrite: doIdxWrite,
                        idxWriteReg: idxWriteReg, idxWriteVal: idxWriteVal,
                        ind: ind, rowStore: rowStore};
  endactionvalue
endfunction

// ---------------------------------------------------------------------
// IMMEDIATE INDEX ARITHMETIC, lifted whole out of execute().
//
// ITS BOUNDARY IS IDENTICAL TO dirIndexOp'S, so it returns the same
// IndexOutcome: needsRead, the shared deferred index write, and the
// indicators.  That is the second pair of arms to come out sharing a
// return type, after the two VFL-format ones, and for the same reason
// -- they are two spellings of one instruction format, so they ask the
// caller for the same things.
//
// Count-and-branch is NOT here: CB/CBR/CBZ/CBRZ are their own arm and
// go through evalBranch, which is why nothing in these ninety-four
// lines touches `next` or `fallthrough` even though the immediate
// index forms look as though they might.
// ---------------------------------------------------------------------
function ActionValue#(IndexOutcome)
    immIndexOp(StretchStorage st, ImmInstr ii,
               Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, Word64 ind0);
  actionvalue
    Maybe#(WordAddr) needsRead = tagged Invalid;
    Maybe#(WordAddr) rowStore = tagged Invalid;
    Bool doIdxWrite = False;
    Bit#(4) idxWriteReg = 0;
    IndexWord idxWriteVal = IndexWord{addr:0, sign:0, flag:0, spare:0, count:0, refill:0};
    Word64 ind = ind0;

      IndexWord x = st.readIndex(ii.j);
      // Reference Manual p.25, per operation: the 19-bit address part
      // is NOT a raw integer. Value operations (LVI/LVNI/V+I.../KVI/
      // KVNI) use "the address part, bits 0-18, of the instruction"
      // as bits 0-18 OF THE VALUE FIELD, "bits 19-24 set to zero"
      // (or "zeros added to bits 19-24") -- i.e. the field is the
      // word-and-half part of a bit address, value = field << 5.
      // Count/refill operations (LCI/LRI/C+I/C-I/KCI) use "bits 0-17
      // of the address part" -- the field's TOP 18 bits. An earlier
      // version used the raw 19-bit field for values and its LOW 18
      // bits for counts; caught by tests/verify_ibox1_listing.py,
      // where I-Box 1's "LCI,$X1,4" prints as 4.03 02 (count 4 in
      // bits 0-17), then confirmed against p.25.
      Bit#(24) immVal24 = {ii.imm, 5'b0};
      Bit#(18) imm18 = ii.imm[18:1];
      SM128 immSM = SM128{sign: 0, mag: zeroExtend(immVal24)};
      SM128 val = SM128{sign: x.sign, mag: zeroExtend(x.addr)};
      case (ii.code)
        4'b0001: begin // LVI
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: immVal24, sign: 0,
                   flag: x.flag, spare: x.spare, count: x.count, refill: x.refill};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b1001: begin // LVNI
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: immVal24, sign: 1,
                   flag: x.flag, spare: x.spare, count: x.count, refill: x.refill};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b0010: begin // LCI
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: x.addr, sign: x.sign,
                   flag: x.flag, spare: x.spare, count: imm18, refill: x.refill};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b0011: begin // LRI
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: x.addr, sign: x.sign,
                   flag: x.flag, spare: x.spare, count: x.count, refill: imm18};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b0000: begin // C+I
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: x.addr, sign: x.sign, flag: x.flag,
                   spare: x.spare,
                   count: x.count + imm18, refill: x.refill};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b1000: begin // C-I
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: x.addr, sign: x.sign, flag: x.flag,
                   spare: x.spare,
                   count: x.count - imm18, refill: x.refill};
          // THE IMMEDIATE INDEX OPERATIONS SET THE INDEX FLAG AND
          // RESULT INDICATORS.  Ref. Manual p.25, directly after this
          // operation: "The index flag and index result indicators are
          // set in all of the preceding immediate index arithmetic
          // operations. The index comparison indicators are not
          // changed."  LVI, LVNI, LCI, LRI, C+I and C-I all omitted it.
          //
          // C-I was found first, by the deck: jb_ax4b routine 1238
          // test 3 does C-I then BXCZ back to back, and without this
          // the loop never terminates (a step cap spinning at
          // 005553.40).  The other five were then corrected on the
          // manual's sentence, which names them all; no deck block in
          // the suite yet reads their indicators.
          //
          // WHICH WORD: the manual does not say before or after.  The
          // RESULT is used, as LV/LC/LR do with their new word, and
          // the p.25 programming note supports it -- "to set the index
          // flag and index result indicators according to the status
          // of an index without modifying that index", use V+I with a
          // zero address, which only makes sense if the indicators
          // report the index as it stands after the operation.
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        4'b0101, 4'b0110, 4'b0111: begin // V+I / V+IC / V+ICR --
          // prefetch/bail-out shape, inlining maybeRefill's own
          // condition (doRefill && x1.count==0) rather than calling
          // it, since only the ICR variant can ever need the read.
          SM128 sum = smAdd(val, immSM);
          IndexWord x1 = IndexWord{addr: truncate(sum.mag), sign: sum.sign,
                           flag: x.flag, spare: x.spare, count: x.count, refill: x.refill};
          if (ii.code != 4'b0101) x1.count = x1.count - 1;
          if (ii.code == 4'b0111 && x1.count == 0) begin
            // DF, p.32 class 3 -- see evalBranch's note.  The
            // immediate index operations read NO operand, so unlike
            // V+CR above this refill address is the only storage
            // address the instruction uses at all.
            ind = dfSignal(st, zeroExtend(x1.refill), ind);
            // DF'S MASK-DEPENDENT HALF -- see dfSuppresses, and
            // evalBranch's note for why the test precedes the bail-out.
            // There is no class-1 gate above this one to nest inside,
            // for the same reason the signal's own note gives: the
            // refill source is the ONLY storage address V+ICR uses.
            if (dfSuppresses(st, zeroExtend(x1.refill))) begin
              // suppressed: deliberately nothing at all
            end else if (prefetchCount >= 1) begin
              idxWriteReg = ii.j; doIdxWrite = True;
              idxWriteVal = unpackIndexWord(prefetch[0]);
              ind = setIndexResultIndicatorsF(ind, x1);
            end else
              needsRead = tagged Valid zeroExtend(x1.refill);
          end else begin
            idxWriteReg = ii.j; doIdxWrite = True;
            idxWriteVal = x1; ind = setIndexResultIndicatorsF(ind, x1);
          end
        end
        4'b1101, 4'b1110, 4'b1111: begin // V-I / V-IC / V-ICR --
          // same shape as V+I/V+IC/V+ICR above.
          SM128 diff = smAdd(val, SM128{sign: ~immSM.sign, mag: immSM.mag});
          IndexWord x1 = IndexWord{addr: truncate(diff.mag), sign: diff.sign,
                           flag: x.flag, spare: x.spare, count: x.count, refill: x.refill};
          if (ii.code != 4'b1101) x1.count = x1.count - 1;
          if (ii.code == 4'b1111 && x1.count == 0) begin
            // DF, p.32 class 3 -- same as V+ICR above.
            ind = dfSignal(st, zeroExtend(x1.refill), ind);
            // DF's mask-dependent half -- same as V+ICR above.
            if (dfSuppresses(st, zeroExtend(x1.refill))) begin
              // suppressed: deliberately nothing at all
            end else if (prefetchCount >= 1) begin
              idxWriteReg = ii.j; doIdxWrite = True;
              idxWriteVal = unpackIndexWord(prefetch[0]);
              ind = setIndexResultIndicatorsF(ind, x1);
            end else
              needsRead = tagged Valid zeroExtend(x1.refill);
          end else begin
            idxWriteReg = ii.j; doIdxWrite = True;
            idxWriteVal = x1; ind = setIndexResultIndicatorsF(ind, x1);
          end
        end
        4'b0100: ind = setIndexCmpIndicatorsF(ind, x, smCompare(val, immSM)); // KVI
        4'b1100: ind = setIndexCmpIndicatorsF(ind, x, smCompare(val, SM128{sign:~immSM.sign, mag:immSM.mag})); // KVNI
        4'b1010: begin // KCI
          Cmp3 c = (x.count==imm18) ? CmpEqual : (x.count<imm18) ? CmpLow : CmpHigh;
          ind = setIndexCmpIndicatorsF(ind, x, c);
        end
        4'b1011: begin // LVS -- LOAD VALUE WITH SUM
          // MULTIPLE INDEXING, Reference Manual printed p.28, and the
          // whole operation is on that one page.  THE ADDRESS FIELD
          // IS NOT AN ADDRESS:
          //
          //   "In multiple indexing, bits 0-15 of the address part of
          //   the instruction are used to indicate which index
          //   registers participate in the operation.  When bit
          //   position n contains a one, the register Xn
          //   participates."
          //
          //   "The address parts, bits 0-24, of the index registers
          //   which participate are added and replace bits 0-24 of
          //   the index word specified by J.  The addition is
          //   algebraic, taking into account the sign, bit 24, of all
          //   quantities.  **Bits 25-63 of the index word specified
          //   by J remain unchanged.**"
          //
          //   "The index flag and index result indicators are set
          //   according to the new contents of the index register
          //   specified by J."
          //
          // BIT ORDER.  IBM bit n of a 19-bit field has weight
          // 2^(18-n), so Xn's mask bit is ii.imm[18-n] -- the same
          // rule strap_asm.py's LVS encoder uses in the other
          // direction, and tests/verify_lvs_encoding.py is what says
          // that reproduces MCP's two printed instances.
          //
          // WHICH BITS ARE IGNORED, and the page disagrees with
          // itself.  The prose says "Bits 16-19 ... are ignored";
          // bit 19 is the high bit of J in the SAME page's format
          // diagram and in X22-6533's IMMEDIATE INDEX ARITHMETIC row.
          // Figure and pocket card agree against the sentence, so the
          // mask is bits 0-15 and 16-18 are ignored.  Reading only
          // n < 16 below implements exactly that, and the assembler
          // records the same discrepancy at its own LVS arm.
          //
          // "NO ADDRESS MODIFICATION IS AVAILABLE FOR THIS
          // OPERATION" (same page), which is why nothing here indexes
          // the instruction: there is no I field to apply.
          //
          // THE EMPTY MASK FALLS OUT RATHER THAN BEING SPECIAL-CASED.
          // "If bits 0-15 of the address part of the instruction are
          // all zero, the value field of the index register specified
          // by J is cleared" -- and an empty sum is +0, which is what
          // the accumulator starts at.
          SM128 lvsAcc = SM128{sign: 0, mag: 0};
          for (Integer n = 0; n < 16; n = n + 1)
            if (ii.imm[18 - n] == 1) begin
              IndexWord xn = st.readIndex(fromInteger(n));
              lvsAcc = smAdd(lvsAcc,
                             SM128{sign: xn.sign, mag: zeroExtend(xn.addr)});
            end
          idxWriteReg = ii.j; doIdxWrite = True;
          idxWriteVal = IndexWord{addr: truncate(lvsAcc.mag),
                                  sign: lvsAcc.sign,
                                  flag: x.flag, spare: x.spare,
                                  count: x.count, refill: x.refill};
          ind = setIndexResultIndicatorsF(ind, idxWriteVal);
        end
        default: ind = setOpInvalid(ind); // no immediate-index code
                                           // is left unimplemented;
                                           // the arm is exhaustive and
                                           // this catches a decode bug
      endcase
    return IndexOutcome{needsRead: needsRead, doIdxWrite: doIdxWrite,
                        idxWriteReg: idxWriteReg, idxWriteVal: idxWriteVal,
                        ind: ind, rowStore: rowStore};
  endactionvalue
endfunction

// ---------------------------------------------------------------------
// INPUT/OUTPUT operations, lifted whole out of execute().
//
// THE ONLY ARM THAT REACHES THE I/O INTERFACE, so the only extracted
// function that takes a StretchIO as well as a StretchStorage -- and
// that is the whole of what makes its boundary a fourth shape.  What
// it returns is needsRead, ioStart and the indicators: a started
// transfer is threaded out rather than performed inline because a
// block can be many words and this function, like every other arm, may
// call st.writeWord (or io.writePrinterWord) only once per invocation.
//
// Measured before cutting: over 151 lines it never mentions
// doIdxWrite, idxWriteVal, vflPending, next, fallthrough or pc; the
// single `len` hit is inside a comment.
// ---------------------------------------------------------------------
// >>> CHANNEL BUSY REJECT (CBJ), 2026-12-24 (fidelity_plan.md A13). <<<
// Ref. Manual printed p.118 (PDF 121): the status bits "remain set in the
// control word, and another attempt to turn on the indicators is made a
// short time later.  While the status bits are in the control word, further
// instructions for this channel are rejected by means of a channel busy
// reject."  Printed p.112 (PDF 115) and p.44 item 8 (PDF 47) say the same:
// "waiting to make a program interruption".  Figure 40 (printed p.123, PDF
// 126): READ, WRITE, CONTROL and LOCATE, not RELEASE nor COPY CONTROL
// WORD.  The other half, a channel still transferring, cannot be met: the
// model holds the CPU while a transfer runs (StretchCore busyXfer).
//
// A program that runs DISABLED must therefore give RELEASE SEOP between
// operations: "RELEASE SEOP can be used to turn off EPGK, UK, EE, CS as well
// as any previously set EOP bits in the control word" (printed p.121, PDF
// 124).  Five of the project's own decks did not and were given it,
// 2026-12-24.  MCP's bootstrap and its P1 run meet no channel busy reject.
Bool channelBusyReject = True;
Bool tapeNotReadyReject = True;   // UNRJ for the selected tape unit; the switch
function Bool busyRejects(Bit#(3) base, ControlWord cw) =
  (base == 3'b000 || base == 3'b001 || base == 3'b010 || base == 3'b011)
  && {cw.epgk, cw.uk, cw.ee, cw.eop, cw.cs} != 0;

typedef struct {
  Maybe#(WordAddr) needsRead;
  Maybe#(IoXfer)   ioStart;
  Word64           ind;
} IoOutcome;

function ActionValue#(IoOutcome)
    ioOpExec(StretchStorage st, StretchIO io, IoInstr io_,
             Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, Word64 ind0);
  actionvalue
    Maybe#(WordAddr) needsRead = tagged Invalid;
    Maybe#(IoXfer) ioStart = tagged Invalid;
    Word64 ind = ind0;

      Bit#(4) op4 = io_.op;
      Bool seop = (op4[2] == 1); // SEOP: suppress EOP on completion
      Bit#(3) base = {op4[3], op4[1], op4[0]}; // 000=RD 001=W 010=CTL
                                                 // 011=LOC 100=CCW 101=REL
      BitAddr effA1 = effAddr24(st, io_.addr1, io_.i1);
      WordAddr chAddr = zeroExtend(effA1[11:5]); // IBM bits 12-18 of
                                                   // the 24-bit
                                                   // channel-address
                                                   // field (p.111) --
                                                   // NOT offset by 32;
                                                   // the field itself
                                                   // holds the actual
                                                   // channel number.
      DeviceKind kind = kindOf(chAddr);
      Bool readerCh  = (kind == DevReader);
      Bool printerCh = (kind == DevPrinter);
      Bool tapeCh    = (kind == DevTape);
      Bool diskCh    = (kind == DevDisk);
      Bool consoleCh = (kind == DevConsole);
      // "AN INSTRUCTION IS RECEIVED THAT THE SELECTED UNIT IS NOT
      // DESIGNED TO PERFORM" -- Reference Manual printed p.113's own
      // words for Exchange Program Check, and the shape every arm
      // below uses for a control function the addressed unit does not
      // have.  EPGK IS NOT OP: Operation Code Invalid is about the
      // instruction's OPCODE, and a CONTROL whose FUNCTION code the
      // unit does not implement has a perfectly valid opcode.  This
      // model used to conflate them, which mattered the moment MCP's
      // ERROR ROUTINE started running: printed p.5 line 28 issues
      // "CTL(SEOP),0.0($X1),0.0  -ILLEGAL IO CONTROL CODE"
      // DELIBERATELY, to find out which channels answer at all, and
      // then tests CBJ and UNRJ.  A machine that answers OP tells it
      // nothing.
      function Action programCheck();
        action
          ControlWord cw = io.readChanCW(chAddr);
          cw.epgk = 1;   // and no EOP: "EPGK and EOP are never on
                         // together" (printed p.116; p.114).  Until
                         // 2026-12-28 every arm here gave both
                         // (decks/io_epgk_no_eop.strap).
          io.writeChanCW(chAddr, cw);
        endaction
      endfunction
      function Action acceptControl();
        action
          ControlWord cw = io.readChanCW(chAddr);
          if (!seop) cw.eop = 1;
          io.writeChanCW(chAddr, cw);
        endaction
      endfunction

      WordAddr effA2 = (effAddr19(st, io_.addr2, io_.i2))[18:1];
      // "AN ATTEMPT IS MADE TO LOCATE TO OR PROCESS DATA TO OR FROM A DISK
      // ARC WITH AN ARC ADDRESS GREATER THAN 4095": Exchange Check Reject,
      // printed p.159 (PDF 162), cause 3.  LOCATE's whole right address is
      // compared, so a one in positions 32-37, which "must be 0 bits"
      // (p.160), is such an address too.  The last arc is the source's: 4095
      // on the host build's 353, 1 on the two-arc disk of the unit tests.
      // decks/io_disk_arc_end.strap.
      WordAddr diskArcs = truncate(io.diskCapacity() >> 9);
      Bool arcReject = diskCh
        && ((base == 3'b011 && effA2 >= diskArcs)
            || ((base == 3'b000 || base == 3'b001) && zeroExtend(io.arcAddr()) >= diskArcs));

      // ADDRESS INVALID.  Printed p.111 (PDF 114): "In the case of
      // input-output instructions, this indicator is turned on if the right
      // effective address of a READ, WRITE or COPY CONTROL WORD is 0 through
      // 31 or exceeds the largest address of main storage.  When an error
      // causing the AD indication is found, the processing of the instruction
      // is terminated.  The unit is never started and the contents of the
      // channel's control word location in the exchange storage are not
      // altered."  Printed p.158 has it for the disk.  So nothing below runs.
      // THE OTHER READING: printed p.113, EPGK's cause 4, lists "specifying in
      // a READ or WRITE a control word address that exceeds the available core
      // storage", and p.113 right column has a unit that is then started.
      // p.111 is taken: it states the test and what it leaves, and p.158 puts
      // it in the CPU, before the exchange has the instruction.
      // INFERENCE: tested before the rejects, which are the exchange's.
      // decks/io_address_invalid.strap.
      Bool cwAddrBad = (base == 3'b000 || base == 3'b001 || base == 3'b100)
                       && (effA2 < 32 || !installed(effA2));

      if (cwAddrBad) begin
        ind = setBit(ind, ind_AD, 1);
      end else if (!channelInstalled(chAddr) || arcReject) begin
        // EXCHANGE CHECK REJECT (printed p.112 and the fuller
        // statement in the indicator chapter): "an error was detected
        // by the exchange in the course of testing and setting up the
        // present instruction.  This reject may indicate equipment
        // malfunction or ATTEMPTED SELECTION OF A CHANNEL WHICH IS
        // NOT AVAILABLE TO THE PROGRAMMER.  The instruction is not
        // executed, and the indicator is actuated before the computer
        // proceeds to the next instruction."
        //
        // THE MANUAL DRAWS THE LINE THIS ARM USED TO MISS: an
        // unavailable channel "is one that is NOT INSTALLED in the
        // particular system.  It DOES NOT INCLUDE channels that are
        // installed but are not operative because no units have been
        // provided for them."  Both used to land on UNRJ below, under
        // a comment reasoning from "none of this model's three
        // devices is ever installed anywhere else" -- written when
        // there were three, and there are now five.
        //
        // See channelInstalled in StretchIO.bsv for the range and its
        // two sources.
        ind = setBit(ind, ind_EKJ, 1);
      end else if (kind == DevNone && (base == 3'b000 || base == 3'b001 || base == 3'b010)) begin
        // Unit Not Ready Reject (p.112): the channel IS installed --
        // so this is not an exchange check -- but no unit is provided
        // for it, which leaves the unit-ready status bit zero.  "An
        // instruction was given for a unit which was not ready to be
        // operated ... The instruction is not executed."  No control
        // word anywhere is touched.
        // READ, WRITE AND CONTROL ONLY: Figure 40 (printed p.123) has "No"
        // for LOCATE, RELEASE and COPY CONTROL WORD, and pp.120-122 say so of
        // each.  IBM's Diagnostic Control Program finds the units a machine
        // has by the last two, on every channel from 32 up (KA UA1 PDF p.28,
        // "NOT AVAILABLE, DELETE FROM TABLE").
        // decks/io_unitless_channel.strap.
        ind = setBit(ind, ind_UNRJ, 1);
      end else if (tapeNotReadyReject && tapeCh && (base == 3'b000 || base == 3'b001 || base == 3'b010)
                   && io.readChanCW(chAddr).unitReady == 0) begin
        // THE SELECTED TAPE UNIT IS NOT READY (2026-12-26): no reel mounted,
        // rewinding, or unloaded.  Figure 40 (printed p.123): READ, WRITE and
        // CONTROL only; printed p.112: before CBJ in priority.
        ind = setBit(ind, ind_UNRJ, 1);
        $display("StretchCore: unit not ready reject, channel %0d", chAddr);
      end else if (channelBusyReject && (busyRejects(base, io.readChanCW(chAddr))
                    || (base == 3'b011 && kind == DevNone && io.unitlessBusy(chAddr)))) begin
        // CHANNEL BUSY REJECT: see busyRejects.  After UNRJ, because only
        // the reject of highest priority is given (printed p.112).
        ind = setBit(ind, ind_CBJ, 1);
        $display("StretchCore: channel busy reject, channel %0d", chAddr);
      end else begin
        case (base)
          3'b010: begin // CTL (Control)
            // Printed p.120 (PDF 123): "The code specifying the control
            // function appears in the rightmost byte of the address, bits 42
            // through 49.  Only this byte is sent to the unit; the rest of the
            // right effective address is ignored."
            // decks/io_control_codes.strap.
            Bit#(8) ctlCode = effA2[7:0];
            if (consoleCh) begin
              // THE OPERATOR'S CONSOLE HAS FOUR CONTROL FUNCTIONS and
              // Reference Manual printed p.150 lists all of them:
              //   016  Reserved Light Off
              //   017  Reserved Light On
              //   116  Check Light On
              //   177  "Sound Gong.  This function causes a clearly
              //        audible gong to sound a single stroke."
              // All four are ACCEPTED (their lamp and gong state is
              // below).  THE ACCEPTANCE IS THE
              // POINT: MCP's ERROR ROUTINE identifies the console by
              // issuing GONG and checking that EPGK did NOT come on
              // (printed p.5 lines 45-51, "IF CONSOLE * NO EPGK"), so
              // "this unit performs 177" IS the console's signature.
              //
              // 177 ON A 729 IV IS BACKSPACE FILE -- same octal,
              // different device -- which is what a per-device
              // control table means and why this arm dispatches on
              // the unit before the code.
              // SINCE 2026-11-30 THE LIGHTS AND THE GONG HAVE STATE
              // (StretchIO's consoleControl; docs/console.md §1.4): the
              // reserved and check lights, and a count of gong strokes.
              // The EOP is still given at once -- p.151, "given
              // immediately upon the initiation of the operation, even
              // though the striking of the gong takes place some time
              // later" -- so nothing here waits.
              case (ctlCode)
                8'o16, 8'o17, 8'o116, 8'o177: begin
                  acceptControl();
                  io.consoleControl(zeroExtend(ctlCode));
                end
                default: programCheck();
              endcase
            end else if (!tapeCh) begin
              // THE CARD READER'S CODES (printed p.139): 016 and 017 Reserved
              // Light Off and On, 057 ECC Mode, 116 Check Light On, 157
              // No-ECC Mode.  THE PRINTER'S (p.145): 016, 017, 116.  Accepted
              // with their EOP; the lights and the ECC mode are NOT MODELLED
              // (no program can see the lights, and no ECC column is on the
              // model's cards).  Any other code, and every code for the disk
              // (p.159), is p.113's EPGK, not OP -- see programCheck.
              Bool standard = case (ctlCode)
                                8'o16, 8'o17, 8'o116: (readerCh || printerCh);
                                8'o57, 8'o157:        readerCh;
                                default:              False;
                              endcase;
              if (standard) acceptControl();
              else programCheck();
            end else begin
              // p.111: CONTROL's right effective address carries a
              // raw function code, NOT a core-storage word address
              // -- ctlCode here is that code as-is (strap_asm.py's
              // IO_OP branch deliberately skips the >>6 word-address
              // conversion for CTL/LOC; see its own comment).
              case (ctlCode)
                8'o136, 8'o137: begin // REWIND / REWIND AND UNLOAD
                                          // (p.132) -- see StretchIO.bsv
                                          // for what differs after it.
                  io.setTapePos(0);
                  ControlWord cw = io.readChanCW(chAddr);
                  // AT THE LOAD POINT there is nothing to rewind: Figure 41
                  // (printed p.138), "CS & EOP", and "CS" for REWIND SEOP;
                  // printed p.137, the signal comes 8 microseconds before the
                  // EOP.  The unit is ready again by then.
                  // decks/io_rewind_unreleased.strap.  (137 there: p.137 says
                  // the same of it and p.132 "No channel signal is given";
                  // p.132 is kept.)
                  if (ctlCode == 8'o136 && io.tapePos() == 0) cw.cs = 1;
                  else io.tapeRewind(ctlCode == 8'o137);   // not ready; 136: then ready, with CS
                  if (!seop) cw.eop = 1;
                  io.writeChanCW(chAddr, cw);
                end
                // THE TAPE CONTROL'S STATE-SETTING FUNCTIONS, Reference
                // Manual printed p.132 (PDF 135, read in the ink): 016
                // Remove End of Tape Condition, 036 High Density Mode, 037
                // Low Density Mode, 056 Erase Long Gap ("the tape control
                // is set so that the next WRS or WTM ... places on tape a
                // blank gap"), 057 ECC Mode and Odd Parity, 156 No-ECC Mode
                // and Even Parity, 157 No-ECC Mode and Odd Parity.  "An
                // end-of-operation is given upon the completion of every
                // instruction unless the instruction is of the SEOP type."
                // They set modes this model's word-level tape does not
                // keep (no density, no parity track, no gaps, no end-of-tape
                // strip), so each is ACCEPTED with its EOP and nothing
                // else; the state itself is NOT MODELLED.  Until 2026-11-19
                // they program-checked (EPGK), and MCP's write routine
                // (printed pp.152-154, KMODE / KDENST) sets the density and
                // mode before every tape WRITE: the output EOJ's $W on CT11
                // ended in EPGK (tests/check_bss_mcp_go.py, stage 7;
                // decks/io_tape_control_modes.strap).
                8'o16, 8'o36, 8'o37, 8'o56, 8'o57, 8'o156, 8'o157:
                  acceptControl();
                8'o117: begin // WRITE TAPE MARK (p.132, PDF 135, read in
                  // the ink): "A standard tape mark (0001111) denoting
                  // end of file is written on tape."  Under the page's
                  // general rule it ends with EOP unless it is SEOP.
                  //
                  // A ONE-WORD TRANSFER WITH NO CORE SIDE.  The mark is
                  // the one word this model's tape already recognises as
                  // a mark (tapeMarkWord, which SPACE FILE stops on), and
                  // it is written through the same IoXfer machinery a W
                  // uses, at the persistent tape position, which then
                  // advances by one.  zeroFill is the existing "this
                  // phase reads nothing from core" flag (the disk's
                  // p.160 tail); on a tape StretchCore's rl_io writes the
                  // mark word in its place.  The control word is the
                  // channel's own, as for SPACE FILE: CONTROL's right
                  // address is a function code (p.111).
                  //
                  // MCP asked for it: the output EOJ's $WEF (printed
                  // p.156 l.14, "CTL,0.0($14),(8)117.  -WEF COMMAND")
                  // was program-checked until 2026-11-19
                  // (decks/io_tape_mark.strap).
                  ControlWord cw = io.readChanCW(chAddr);
                  cw.seop = 1;
                  io.writeChanCW(chAddr, cw);
                  ioStart = tagged Valid IoXfer {
                    ch: chAddr, isWrite: True,
                    memAddr: 0,              // nothing is read
                    devIdx: io.tapePos(),
                    remaining: 1,
                    suppressEop: seop, skip: False, untilMark: False,
                    zeroFill: True, fresh: True, badFill: False };
                end
                8'o176: begin // BACKSPACE BLOCK (p.132)
                  ControlWord cw = io.readChanCW(chAddr);
                  if (io.tapePos() == 0) begin
                    // "the tape cannot be moved... beyond the load
                    // point. Any backspace instructions given with
                    // the tape in this position are terminated with
                    // an exchange-program-check indication" (p.136).
                    cw.epgk = 1;   // alone: Figure 41, printed p.138
                  end else begin
                    io.setTapePos(io.tapePos() - 1);
                    if (!seop) cw.eop = 1;
                  end
                  io.writeChanCW(chAddr, cw);
                end
                8'o77: begin // SPACE FILE (p.132): "forward past a
                  // tape mark; EE and EOP given".
                  //
                  // THIS IS A TRANSFER, NOT A JUMP, and that is the
                  // substantive difference from REWIND and BACKSPACE
                  // BLOCK above.  Those two know where to go and set
                  // the position outright.  SPACE FILE has to LOOK --
                  // a real 729 moves the tape until it reads a mark,
                  // and a file- or SD-backed source cannot be searched
                  // combinationally anyway.  So it starts the same
                  // IoXfer machinery RD and W use, with untilMark set,
                  // and StretchCore's rl_io walks the tape one word per
                  // cycle exactly as a READ does.
                  //
                  // THE CONTROL WORD IS THE CHANNEL'S OWN.  Unlike
                  // RD/W, CONTROL's right effective address is a
                  // function code and not a control-word address
                  // (p.111), so there is nothing to fetch: the
                  // in-flight status goes in the control word already
                  // in the exchange.  SEOP is set at issue for the
                  // same reason RD/W set it -- MCP's printed p.3 line
                  // 45 spins on bit 24 until the operation completes.
                  ControlWord cw = io.readChanCW(chAddr);
                  cw.seop = 1;
                  io.writeChanCW(chAddr, cw);
                  ioStart = tagged Valid IoXfer {
                    ch: chAddr, isWrite: False,
                    memAddr: 0,              // nothing is stored
                    devIdx: io.tapePos(),
                    // No count bounds a SPACE FILE; the mark does, or
                    // the end of the reel does (the capacity arm in
                    // rl_io, which also gives End Exception).
                    remaining: 19'h40000,
                    suppressEop: seop, skip: False, untilMark: True,
                    zeroFill: False, fresh: True, badFill: False };
                end
                default: programCheck();          // SPACE BLOCK,
                                                     // BACKSPACE FILE,
                                                     // density/ECC/
                                                     // parity/light
                                                     // functions --
                                                     // real p.130-132
                                                     // codes this
                                                     // model does not
                                                     // implement; see
                                                     // StretchIO.bsv.
              endcase
            end
          end
          3'b011: if (kind == DevNone) begin
            // LOCATE to a channel with no control unit to answer it: accepted,
            // and nothing ever ends it ("If ... a LOCATE has been issued to a
            // channel with an inoperative control unit ... the RELEASE cannot
            // free the channel", printed p.121).  So the next LOCATE is a
            // Channel Busy Reject until an IPL resets the exchange.
            ControlWord cw = io.readChanCW(chAddr);
            cw.seop = seop ? 1 : 0;
            io.writeChanCW(chAddr, cw);
            io.unitlessLocate(chAddr);
          end else begin // LOC (Locate)
            if (!diskCh) begin
              // ON THE EXCHANGE, LOCATE IS SELECT UNIT -- C22-6531
              // Appendix A printed p.57 lists them as one operation,
              // "E LOC Locate (same as Select Unit)".
              //
              // IT SELECTS ONE UNIT OF A CONTROL THAT HAS SEVERAL,
              // and in this model only the tape has several (the 7613
              // carries up to eight 729 IVs, one active at a time).
              // So a tape channel ACCEPTS it and every other unit
              // program-checks, which is precisely the test MCP's
              // ERROR ROUTINE makes: printed p.5 line 36 is
              // "LOC(SEOP),0.0($X1),0.0  -TEST IF TAPE CHANNEL" and
              // line 42 branches on EPGK being clear with the comment
              // "-TEST IF TAPE UNIT".  **The absence of a program
              // check is how MCP recognises a tape.**
              //
              // WHICH unit gets selected is not modelled, because
              // this model has one unit per channel; the right
              // effective address is ignored here rather than
              // decoded.  Named as a gap in bsv/README.md.
              // WHICH unit IS now modelled for its READY bit (2026-11-19):
              // the selection address is bits 47-49 of the instruction,
              // printed p.120 (PDF 123, read in the ink) -- the low three
              // bits of the right effective word address.  The control
              // word's unit-ready bit is then the selected unit's
              // (StretchIO.selectTapeUnit; decks/io_tape_unit_ready.strap).
              // Since 2026-12-04 the selected unit also picks the reel
              // (StretchIO "THE REELS"; per-unit in a host build).
              if (tapeCh) begin
                io.selectTapeUnit(effA2[2:0]);
                acceptControl();
              end
              else programCheck();
            end else begin
              // ON A DISK, LOCATE IS A SEEK, and it is the whole of
              // disk addressing.  Reference Manual printed p.160:
              // "The right effective address, bit positions 32
              // through 49, of the instruction specifies the arc
              // address.  Positions 32-37 must be 0 bits while
              // positions 38-49 specify the arc address."
              //
              // effA2 is the 18-bit word address formed from EA bits
              // 32-49, so bits 38-49 -- the arc -- are its low twelve
              // and bits 32-37 are its high six.
              //
              // A one in bits 32-37 never gets here: it is an arc address
              // greater than 4095, EKJ (arcReject above).
              io.setArcAddr(truncate(effA2));
              // "the operation is completed" -> EOP, unless SEOP.
              // printed p.160 gives LOCATE the ordinary EOP/SEOP
              // treatment (§3.7 of docs/disk_subsystem.md).
              ControlWord cw = io.readChanCW(chAddr);
              if (!seop) cw.eop = 1;
              io.writeChanCW(chAddr, cw);
            end
          end
          3'b101: begin // REL (Release)
            ControlWord cw = io.readChanCW(chAddr);
            cw.epgk = 0; cw.uk = 0; cw.ee = 0; cw.cs = 0; cw.seop = 0;
            // "the EOP indication is immediately turned on" (p.120-121)
            // -- EXCEPT for RELEASE SEOP, where the manual is explicit
            // that "no EOP indication is ever given at the completion
            // of a RELEASE SEOP" (p.121).
            // It also turns off "any previously set EOP bits" (p.121).
            cw.eop = seop ? 0 : 1;
            io.writeChanCW(chAddr, cw);
          end
          3'b100: // CCW (Copy Control Word): no EOP indication given
                   // (p.122), so the control word here is left alone.
            // THE STORE IS MADE IN A PROTECTED AREA TOO, and DS stays off
            // (2026-12-28): printed p.112, "The data-store and data-fetch
            // indicators are never turned on by an input-output operation.
            // Address monitoring is not effective on input-output
            // operations"; p.122's own list for this instruction has no DS.
            // decks/io_ccw_protected.strap.
            begin
              ControlWord cc = io.readChanCW(chAddr);
              // THE DISK GIVES TWO FIELDS ONLY: printed p.158, "In executing
              // COPY CONTROL WORD, only the data word address and word count
              // fields will be returned to core storage"; p.161, "The disk
              // synchronizer does not have control word storage".  Its status
              // is seen through the report (p.118) alone.
              if (diskCh) begin
                ControlWord two = unpack(0);
                two.dataAddr = cc.dataAddr; two.count = cc.count;
                cc = two;
              end
              st.writeWord(effA2, packControlWord(cc));
            end
          3'b000, 3'b001: begin // RD, W
            // THE CONSOLE IS WRITE-ONLY HERE, AND THAT IS A KNOWN
            // DEVIATION rather than a modelling choice.  Reference
            // Manual printed p.150: "A READ instruction received by
            // the console with the keyboard not enabled is
            // automatically terminated when the three words scanned
            // from the switches have been sent to the exchange" --
            // the console switches are three words and a READ returns
            // them, which is how MCP's IPL takes the time and date
            // the operator sets in binary keys 0-23 and 32-55
            // (C22-6678-1 printed p.29).
            //
            // >>> THIS USED TO READ "Nothing on the path that runs
            // today reads them, so the three-word switch image is
            // not built and a READ here program-checks instead.
            // When the IPL needs the switches this is the line to
            // change, and the capacity in StretchCore's rl_io is 3."
            // MCP'S IPL NEEDED THEM ON 2026-10-22.  Printed p.22
            // line 5 is "RD(SEOP),0.0($15),X DCW 2" with
            // "X DCW 2 = CW,X LR IN,3,0" -- three words, p.150's
            // word weight exactly -- and the refusal landed EXCHANGE
            // PROGRAM CHECK and END OF OPERATION in the control
            // word, bits 19 and 22, both inside the five that
            // printed p.3 line 27's "CT0011(BU,5),X IPL BS+.19"
            // tests.  The run ended in MCP's error routine.
            //
            // THE THREE PIECES WENT IN IN THIS ORDER, AND THE ORDER
            // IS NOT ARBITRARY: StretchIO's switchImg, then rl_io's
            // DevConsole read arm and its capacity of 3, then this
            // line.  Doing this line ALONE was measured first, as
            // the injection for the boot test's control-word check:
            // the read then succeeded out of the CARD READER's
            // image, four checks failed and MCP took card words for
            // the operator's options.  Permitting is not
            // implementing. <<<
            Bool wrongUnit = (base == 3'b000)
              ? (!readerCh && !tapeCh && !diskCh
                 && !consoleCh)                     // RD: + the console
              : (!printerCh && !tapeCh && !diskCh
                 && !consoleCh);                    // W: + the console
            // Exchange Program Check (p.113): "an instruction is received that
            // the selected unit is not designed to perform, such as a READ
            // given to a printer".  "Note that when a READ or WRITE is issued
            // to a unit that cannot perform it, the control word for the
            // addressed channel still is fetched" -- so the wrong unit is
            // dealt with below, after that.
            if (prefetchCount >= 1) begin
              // Prefetch/bail-out shape, same as every other
              // single-read arm -- this completes step 8
              // (docs/phase2_arm_inventory.md), the last remaining
              // execute() case arm.
              ControlWord cw0 = unpackControlWord(prefetch[0]);
              // p.121: "At the time an SEOP instruction is given, the
              // SEOP bit in the control word is set to one.  As the
              // result of this, the EOP bit in the control word (and
              // therefore in the indicator register) is not turned on
              // unless it is accompanied by unit check or end
              // exception."  The suppression itself was already
              // modelled through IoXfer.suppressEop; this makes the
              // BIT observable, which is what every real driver polls.
              // StretchCore's transfer FSM clears it on completion --
              // see docs/NEXT.md 5o for why that half is sourced the
              // way it is.
              cw0.seop = seop ? 1 : 0;
              // ITS STATUS BITS ARE NOT THE UNIT'S: printed p.107, "When
              // obtaining a control word from core storage, the exchange
              // ignores these bits and treats them as if they were zero."
              // (decks/mvm_unit_ready.strap.  Bit 18: readChanCW.)
              cw0.epgk = 0; cw0.uk = 0; cw0.ee = 0; cw0.eop = 0; cw0.cs = 0;
              // THE DISK DISCARDS THREE QUARTERS OF THE CONTROL WORD,
              // and it has to be done HERE, before the exchange adopts
              // it, because rl_io reads chain and skip back out of the
              // adopted word.  Reference Manual printed p.158: "No use
              // is made of control word flag bits or refill field and
              // they are discarded after checking the control word
              // error correction and check bits.  Only the data word
              // address field and word count field of the control word
              // are retained and used by the disk synchronizer."
              //
              // Zeroing them rather than ignoring them makes the
              // discard OBSERVABLE: a COPY CONTROL WORD after a disk
              // transfer shows what the synchronizer actually kept,
              // which is what printed p.161 says it returns ("the data
              // word address and word count fields... placed in a
              // full-word format").
              if (diskCh) begin
                cw0.chain = 0; cw0.multiple = 0; cw0.skip = 0;
                cw0.refill = 0;
              end
              if (wrongUnit) begin
                cw0.epgk = 1;   // and no EOP (p.114); the operation is over
                cw0.seop = 0;
              end
              io.writeChanCW(chAddr, cw0); // exchange adopts the
                                            // requested control word
                                            // (p.106: "the exchange
                                            // obtains the specified
                                            // control word... and
                                            // stores it in the
                                            // exchange").
              // p.107 "Zero Initial Word Count": count==0 means 2^18,
              // representable here since `remaining` is 19 bits.
              Bit#(19) rem0 = (cw0.count == 0) ? 19'd262144 : zeroExtend(cw0.count);
              // A CONSOLE WRITE STARTS WITH ITS LIGHTS OUT (2026-11-30).
              // Reference Manual printed p.156: "At the start of every
              // WRITE operation, all the display positions and lights are
              // turned off", and printed p.155: "The first three words of
              // the output message addressed to the console are
              // interpreted by the binary lights and the numerical
              // display."  StretchIO counts the operation's words from here.
              if (consoleCh && base == 3'b001) io.consoleWriteBegin();
              if (!wrongUnit) ioStart = tagged Valid IoXfer {
                ch: chAddr, isWrite: (base == 3'b001),
                memAddr: cw0.dataAddr,
                // THE TAPE AND THE READER BOTH CONTINUE; THE
                // PRINTER RESTARTS.  A tape's head stays where the
                // last operation left it (StretchIO.bsv "TAPE
                // POSITION") and a card reader FEEDS -- the 7503
                // pulls the next card from the hopper, so two
                // successive READs must return successive cards, not
                // the same card twice (StretchIO.bsv "CARD FEED").
                // The printer has no position because this model has
                // no record structure for a printed line.
                // THE DISK'S CURSOR IS AN ARC, NOT A WORD.  Printed
                // p.161: "Associated with each disk is an arc address
                // register.  As successive arcs are used, this
                // register is increased by one for each arc."  A
                // transfer therefore starts at the FIRST WORD OF THE
                // ARC the register names -- arc * 512 -- and not
                // wherever the previous transfer stopped, which is the
                // tape's rule and not this one.
                // THE CONSOLE PRINTER KEEPS ITS PLACE, like the
                // card reader and unlike the printer stand-in: a
                // console does not go back to the top of the page for
                // every message, and MCP's error routine writes one
                // message as a CHAIN of control words (printed p.8's
                // X MS CW1 then X MSG CW), so consecutive writes that
                // restarted would print on top of each other.
                // AND THE CONSOLE'S TWO DIRECTIONS START IN
                // DIFFERENT PLACES.  A WRITE continues down the paper
                // from consolePos, per the paragraph above; a READ
                // scans the three-word SWITCH register, which has no
                // position -- p.150 calls them "the three words
                // scanned from the switches", so a second READ gets
                // the same three and the origin is always zero.
                //
                // THIS LINE WAS MISSED ONCE AND THE MODEL SAID SO IN
                // ONE WORD.  Without it a console READ starts at
                // consolePos, which after the date message is 8, and
                // 8 is past the switch register's capacity of 3 --
                // so rl_io's "unit runs out of material" arm fired
                // before a single word moved.  The control word came
                // back 0x00870400000C0000: END EXCEPTION on, data
                // word address still X LR IN, COUNT STILL 3.  A
                // transfer that moved nothing and reported why.
                devIdx: tapeCh    ? io.tapePos()
                      : readerCh  ? zeroExtend(io.readerPos())
                      : consoleCh ? ((base == 3'b001)
                                       ? zeroExtend(io.consolePos()) : 0)
                      : diskCh    ? (zeroExtend(io.arcAddr())
                                     * fromInteger(arcWords))
                      : 0,
                remaining: rem0, suppressEop: seop, untilMark: False,
                zeroFill: False, fresh: True, badFill: False,
                // SKIP (p.107) only has meaning on READ -- "on writing,
                // the flag is meaningless and is ignored" -- so it's
                // only threaded through when this is an RD; a WRITE
                // ignores cw0.skip regardless of what's in memory.
                skip: (base == 3'b000) && (cw0.skip == 1) };
            end else
              needsRead = tagged Valid effA2;
          end
        endcase
      end
    return IoOutcome{needsRead: needsRead, ioStart: ioStart, ind: ind};
  endactionvalue
endfunction

function ActionValue#(ExecDispatch)
    execute(StretchStorage st, StretchIO io, HWordAddr pc, InstrLen len, DecodedInstr di0,
            Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount,
            Maybe#(HWordAddr) intIC, ExSubject ex,
            Maybe#(BoxRsp) boxResult) =
  actionvalue
    // "I need a box" (ExecDispatch's NeedBox).  Whenever this is
    // Valid, needsRead is too.
    Maybe#(BoxReq) needsBox = tagged Invalid;
    // A crossing VFL store's second word below 32 (ExecDone.tailWrite).
    Maybe#(Tuple2#(WordAddr, Word64)) tailWrite = tagged Invalid;
    // An instruction at an effective interruption address carries the
    // interrupted program's instruction counter, which "is not stepped
    // during execution of either interruption instruction" (Reference
    // Manual printed p.48) -- see the Sic arm, which stores it.
    Bool atIntAddr = isValid(intIC);
    Maybe#(WordAddr) needsRead = tagged Invalid;
    // WHEN `ex.under` IS TRUE, `pc` AND `len` ARE THE EXECUTE'S, NOT
    // THE SUBJECT'S, and that is the whole of p.49's instruction-counter
    // rule: "When an execution operation is initiated in the main
    // program, the instruction counter is stepped in normal fashion as
    // in all operations of the main program.  However, it is never
    // stepped during the execution of any subject instruction even if
    // the subject instruction is again one of the execution
    // instructions."  mkEBox installs the subject under the EX's own
    // pc/len, so `fallthrough` is the half-word after the EXECUTE at
    // every level of the chain, and StretchCore's commitNext -- which
    // reads pc/len back out of the E-box -- steps past the EXECUTE and
    // nothing else.  p.52 item 3 of what a suppression must exclude
    // ("the stepping of the instruction counter") is the same rule seen
    // from the other side.
    HWordAddr fallthrough = pc + ((len == Full) ? 2 : 1);
    HWordAddr next = fallthrough;
    Bool branched = False;   // ExecDone.branched: set with every branch target below
    Word64 ind = st.readIndicators();
    // THE OP LOCATOR, docs/NEXT.md's recommended tool rather than
    // another probe.  `ind` is committed exactly once per instruction,
    // at this function's single `st.setIndicatorBits(ind)` below, so
    // comparing the committed word against this entry snapshot names
    // the instruction that set OP -- which the OP TRAIL CANNOT: that
    // trail reports the INSTRUCTION UNIT's pc, and this model has a
    // look-ahead, so getPC() can be running ahead of the operation
    // that set the bit.  See the 2026-10-23 attempt in docs/NEXT.md
    // for why a one-instruction probe deck did not settle it.
    //
    // Bit 48 is IBM indicator 15, OP: setBit shifts by 63 - n.
    //
    // IT REPORTS THE RISING EDGE ONLY, AND THAT IS DELIBERATE AFTER A
    // MISTAKE WORTH RECORDING.  A version of this ran the arms with OP
    // CLEARED and ORed the entry value back at the commit, so that
    // every refusal printed and not merely the first -- which is what
    // produced the census in docs/NEXT.md.  It was reverted the same
    // day because IT IS NOT BEHAVIOUR-NEUTRAL: the indicator-branch
    // arm reads `ind0[63 - bi.indNum]` at a DYNAMIC index, so a
    // program that branches on indicator 15 reads the very bit that
    // version cleared.  decks/swap_scope.strap and the VFL
    // cross-store deck both do, and both ran past their step cap.
    //
    // The reasoning that justified it was "`ind_OP` appears once in
    // this file and nothing reads it" -- a grep for a NAME used to
    // conclude something about a BEHAVIOUR.  The bit is read by
    // number, not by name.
    //
    // So a refusal raised while OP is already high still leaves no
    // edge here.  To take a full census, instrument a scratch build;
    // do not change what the arms see.
    Word64 indEntry = ind;
    // The enable state this instruction leaves -- changed only by
    // BE/BEW/BD below; see ifViolatesAfter.
    Bool enAfter = st.irqEnabled();

    // IF, p.32 CLASS 1: "The location of each instruction to be
    // executed with the exception of the single instructions at the
    // effective interruption address which are executed when an
    // interruption occurs."  `atIntAddr` is that exception, and it is
    // why this needs a parameter at all: rl_prepare knows it as
    // isValid(intPC) and execute() cannot see it.
    //
    // WHY HERE AND NOT AT THE FETCH.  The instruction buffers prefetch
    // ahead speculatively (StretchIBox's 1Y/2Y), and p.32 monitors the
    // location of instructions TO BE EXECUTED -- a word fetched and
    // then thrown away by a taken branch must not raise IF.  Every
    // dispatch path passes the instruction's own `pc` here, so this is
    // the one place that sees exactly the executed ones.
    //
    // AND NOT IN rl_prepare EITHER, which is the other obvious site:
    // setting the indicator there would make a second writer of
    // `indicators` in a rule that already calls execute(), the G0004
    // shape StretchStorage's own comments describe.
    //
    // Run on EVERY call including the ones that bail for an operand
    // read -- that call's `ind` is discarded and the resuming call
    // reaches this line again with the same `pc`.
    // (In the enable state proper: `pc` is the main program's instruction,
    // an EXECUTE's own location included, not part of p.50's exception.)
    Bool ifHere = !atIntAddr && ifViolatesAfter(st, pc[18:1], st.irqEnabled());
    if (ifHere) ind = setBit(ind, ind_IF, 1);
    // AND WITH IF MASKED ON IT IS NOT EXECUTED, 2026-12-25
    // (docs/model_vs_manual.md 8): "the interruption occurs before execution
    // of the instruction causing the indication" (p.32); "the entire
    // operation was suppressed" (p.45 item 21).  It runs as the branch code
    // that does nothing, so the counter steps past it (p.52 item 3).
    DecodedInstr di = (ifHere && maskedOn(st, ind_IF)) ? noOperation : di0;

    // THE SAME CLASS 1, FOR A SUBJECT INSTRUCTION'S OWN LOCATION.
    // `pc` above is the EXECUTE's location, deliberately (see
    // `fallthrough`); the subject's location is a different address and
    // p.32 class 1 -- "the location of each instruction to be executed"
    // -- covers it too, because a subject instruction IS executed.
    // mkEBox evaluates it, one level at a time, and hands the answer
    // in; the reason it is not evaluated here is in ExSubject's comment.
    //
    // AND THE BELOW-32 CARVE-OUT IS WHY `ifViolates` IS THE RIGHT
    // PREDICATE FOR IT, which is not the same as it being the same
    // rule.  p.50 on EXECUTE: "An effective address of EXECUTE that is
    // below 32.00 (including addresses between 1.00 and 3.32) is not
    // monitored by the address monitoring mechanism; that is, indicator
    // IF cannot be actuated by these addresses."  ifViolates' own
    // `a >= 32` guard exists for a DIFFERENT reason -- p.45 on AD,
    // "branching to an address below 32 also actuates the indicator",
    // plus p.32's "an address which actuates AD cannot actuate any of
    // the address alarm indicators" -- so for a BRANCH below 32 the
    // machine raises AD instead of IF.  For an EXECUTE below 32 it
    // raises NEITHER: p.50 says the subject "may occupy any addressable
    // location", so there is no invalid address to report.  The two
    // rules happen to agree on the numeric test and disagree on what
    // else happens.  The branch arms raise AD for a branch below 32
    // since 2026-11-18 (branchAddrInvalid) -- and deliberately NOT
    // here: this call site must never ask that predicate.
    if (ex.ifSig) ind = setBit(ind, ind_IF, 1);
    if (ex.lveDf) ind = setBit(ind, ind_DF, 1);   // an earlier LVE level's, mask zero

    // INDEX-REGISTER WRITES ARE DEFERRED TO ONE CALL, EXACTLY LIKE
    // INDICATORS ABOVE, for every format EXCEPT VflInt's progressive
    // indexing (see that case's own comment for why it's different):
    // every other arm below that used to call `st.writeIndex(...)`
    // directly now instead sets this local variable, and the single
    // real write happens once, at the very bottom of this function --
    // free, by the same reasoning as `ind`'s single `setIndicatorBits`
    // call, since it's plain local-variable assignment across many
    // mutually-exclusive arms, not a method call site.
    Bool doIdxWrite = False;
    Bit#(4) idxWriteReg = 0;
    IndexWord idxWriteVal = IndexWord{addr:0, sign:0, flag:0, spare:0, count:0, refill:0};
    Maybe#(Tuple2#(Bit#(4), IndexWord)) vflPending = tagged Invalid;

    // A started RD/W transfer, similarly threaded out rather than
    // performed inline: a block can be many words, and this function
    // (like every other execute() arm) may only call st.writeWord (or,
    // for a WRITE, io.writePrinterWord) once per invocation -- see the
    // IoOp case below.
    Maybe#(IoXfer) ioStart = tagged Invalid;
    // The same shape for a multi-word TRANSMIT: the first word is
    // moved by the arm itself and the rest by StretchCore's rl_xmit.
    Maybe#(XmitXfer) xmitStart = tagged Invalid;
    Maybe#(XmitTiming) xmitTiming = tagged Invalid;
    // A store row's word written this clock (ExecDone.rowStore).
    Maybe#(WordAddr) rowStore = tagged Invalid;

    case (di) matches

      // -----------------------------------------------------------
      // VFL integer arithmetic (binary mode only; decimal is out of
      // scope, see file header). P in {0,4} is standard address
      // modification (direct/immediate); P in {1,2,3,5,6,7} is
      // progressive indexing (Reference Manual p.21 "Progressive
      // Indexing"): the effective address is the index register's own
      // value field directly (no addition of the instruction's
      // address part), and *afterward* the instruction's address
      // part -- reused as a plain positive increment, not an address
      // -- is added (P 1-3) or subtracted (P 5-7) into that same
      // index register's value field, optionally counting down (2/3,
      // 6/7) and refilling on count zero (3, 7). "If progressive
      // indexing with index register X0 is specified, indicator OP
      // ... is set" (X0 is the fixed no-index sentinel, not a usable
      // register here).
      // -----------------------------------------------------------
      tagged VflInt .vi: begin
        VflInstr vi2 = vi;
        vi2.a = vflSecondIndex(st, vi.a);
        VflOutcome vo <- vflIntOp(st, vi2, prefetch, prefetchCount, ind, boxResult);
        needsRead  = vo.needsRead;
        needsBox   = vo.needsBox;
        vflPending = vo.vflPending;
        ind        = vo.ind;
        tailWrite  = vo.tailWrite;
        commitVfl(st, vo.commit);   // the arms' writes (VflCommit)
        // LTRS's counts (location 7), after vflIntOp's own writes: see
        // VflOutcome's connCounts comment and the Connective case below.
        if (vo.connCounts matches tagged Valid {.lzcv, .aocv})
          st.setConnectiveCounts(lzcv, aocv);
      end

      // -----------------------------------------------------------
      // Direct index arithmetic (p.22-23).
      // -----------------------------------------------------------
      tagged DirIndex .di_: begin
        IndexOutcome xo <- dirIndexOp(st, di_, prefetch, prefetchCount, ind,
                                      ex.lveTimedOut);
        needsRead   = xo.needsRead;
        rowStore    = xo.rowStore;
        doIdxWrite  = xo.doIdxWrite;
        idxWriteReg = xo.idxWriteReg;
        idxWriteVal = xo.idxWriteVal;
        ind         = xo.ind;
      end

      // -----------------------------------------------------------
      // Immediate index arithmetic (pocket card "IMMEDIATE INDEX
      // ARITHMETIC"; semantics extrapolated from the direct forms
      // above plus the mnemonic table -- see bsv/README.md "Scope").
      // -----------------------------------------------------------
      tagged ImmIndex .ii: begin
        IndexOutcome xo <- immIndexOp(st, ii, prefetch, prefetchCount, ind);
        needsRead   = xo.needsRead;
        doIdxWrite  = xo.doIdxWrite;
        idxWriteReg = xo.idxWriteReg;
        idxWriteVal = xo.idxWriteVal;
        ind         = xo.ind;
      end

      // -----------------------------------------------------------
      // Half-word branches: Count and Branch (CB/CBR), Branch on
      // Indicator, Unconditional. All three evaluate through
      // evalBranch (above) so that SIC, whose right half is one of
      // them, executes the identical logic -- see the Sic arm below.
      // -----------------------------------------------------------
      tagged CountBranch .*: begin
        BranchOutcome o = evalBranch(st, di, ind, prefetch, prefetchCount, 0);
        needsRead = o.needsRead;
        if (o.needsRead matches tagged Invalid) begin
          // EXE, p.49, and this arm is the one the manual NAMES: "the
          // suppressed actions include... the counting and refilling in
          // COUNT, BRANCH AND REFILL".  So `doIdxWrite` -- which is
          // exactly the count and the refill -- is not taken either,
          // and neither is `o.ind`, which carries the index result
          // indicators of a count that p.45 item 18 says never
          // happened ("The subject operation was suppressed").
          // AD (branchAddrInvalid): suppressed, so no count or refill.
          Bool adSupp = branchAdSuppressed(o, fallthrough);
          if (adSupp) ind = setBit(ind, ind_AD, 1);
          if (ex.under && o.condMet)
            ind = exeAlerts(st, branchTarget(o, fallthrough), o.alarm);
          else if (!adSupp) begin
            ind = o.ind; doIdxWrite = o.doIdxWrite;
            idxWriteReg = o.idxWriteReg; idxWriteVal = o.idxWriteVal;
            if (o.taken) begin next = branchTarget(o, fallthrough); branched = True; end
          end
        end
      end

      tagged BranchInd .*: begin
        BranchOutcome o = evalBranch(st, di, ind, prefetch, prefetchCount, 0);
        // EXE, p.49.  `o.ind` is dropped here, not merged, and that
        // decision is an INFERENCE, flagged rather than smoothed: it
        // carries BRANCH ON INDICATOR's own `clear` (the BZ forms), and
        // the manual's list of suppressed actions -- BD's disabling,
        // BE/BEW's enabling, CBR's counting and refilling -- ends "and
        // so on" without naming the clear.  p.45 item 18's "The subject
        // operation was suppressed" is what tips it, since the clear is
        // part of the operation.  NO DECK WITNESS: routine 1262 TEST
        // 1CC's first subject class IS an EX of a branch-on-indicator,
        // but it sits on PDF p.92, which the transcription
        // (decks/ax5b_162_test1cc.strap) cuts away at I6225 --
        // its header says so in as many words.
        // AD (branchAddrInvalid): suppressed, so a B..Z form's clear
        // does not happen either.
        Bool adSupp = branchAdSuppressed(o, fallthrough);
        if (adSupp) ind = setBit(ind, ind_AD, 1);
        if (ex.under && o.condMet)
          ind = exeAlerts(st, branchTarget(o, fallthrough), o.alarm);
        else if (!adSupp) begin
          ind = o.ind;
          if (o.taken) begin next = branchTarget(o, fallthrough); branched = True; end
        end
      end

      // -----------------------------------------------------------
      // Unconditional branching / Store Zero / Refill.
      // -----------------------------------------------------------
      tagged BranchOrMisc .bm: begin
        if (!bm.misc) begin
          // THE ENABLE BIT, p.40: BRANCH ENABLED (000) enables the
          // interrupt system, BRANCH DISABLED (001) disables it,
          // BRANCH ENABLED AND WAIT (100) enables.  All three act
          // UNCONDITIONALLY and BEFORE the branch, so even a
          // suppressed one still changes the bit.  B (010), BR (011)
          // and NOP (110) leave it alone.
          //
          // AND THAT IS p.52's RULE, not just a convenience.  Its
          // list of what survives a suppressed instruction ends with
          // "the changing of the state of the interruption system
          // which occurred as specification of BRANCH ENABLED, BRANCH
          // DISABLED, or BRANCH ENABLED AND WAIT."  Acting before the
          // branch is what makes that true here.
          //
          // (This comment used to end "there is no interruption
          // mechanism, and BE/BD/BEW remain identical AS BRANCHES."
          // The mechanism exists now -- StretchCore's rl_interrupt --
          // and BEW's WAIT is still unimplemented, which is a
          // different claim.  See docs/NEXT.md item 3.)
          //
          // AND THE ENABLE CHANGE MOVED *BELOW* evalBranch on
          // 2026-09-25, which is a real reordering and not tidying.
          // p.49 on EXE: "the subject instruction is not allowed to
          // change the state of the interruption system... The
          // suppressed actions include the disabling in BRANCH
          // DISABLED, the enabling in BRANCH ENABLED or BRANCH ENABLED
          // AND WAIT."  st.setIrqEnabled is an Action and cannot be
          // taken back later in the same call, so the EXE decision has
          // to be made before it -- which means evalBranch has to run
          // first.  Safe: evalBranch's BranchOrMisc arm reads the
          // instruction and the index registers only, never the enable
          // bit, so moving it ahead cannot change what it returns.
          // Routine 1262 TEST 1CC's I6227 and I6232 probes are the
          // deck's own test of exactly this pair of suppressions.
          BranchOutcome o = evalBranch(st, di, ind, prefetch, prefetchCount, 0);
          // AD (branchAddrInvalid): suppressed -- but the enable change
          // still happens, p.52 item 4, so only the branch is skipped.
          Bool adSupp = branchAdSuppressed(o, fallthrough);
          if (adSupp) ind = setBit(ind, ind_AD, 1);
          if (ex.under && o.condMet)
            ind = exeAlerts(st, branchTarget(o, fallthrough), o.alarm);
          else begin
            case (bm.code)
              3'b000, 3'b100: begin st.setIrqEnabled(True);  enAfter = True;  end // BE, BEW
              3'b001:         begin st.setIrqEnabled(False); enAfter = False; end // BD
              default:        noAction;
            endcase
            if (o.taken && !adSupp) begin next = branchTarget(o, fallthrough); branched = True; end
          end
        end else begin
          case (bm.code)
            3'b100: begin // Z (Store Zero)
              WordAddr zw = baWord(effAddr24(st, {bm.addr,5'b0}, bm.idx));
              if (zw == 11)
                // Store Zero to the INDICATOR register clears the
                // settable bits 20-63 (bits 0-19 are read-only, p.41).
                // Folded into `ind`, written when writeWord(11) was a
                // no-op (it is not since 2026-11-16, StretchStorage
                // indStW; this arm never calls it) -- the
                // Word64 the shared tail writes once via
                // setIndicatorBits), keeping IBM bits 0-19 = BSV 63:44.
                // This is the diagnostic's `Z,$IND` reset before a test.
                ind = ind & 64'hFFFFF00000000000;
              else if (!installed(zw))
                // ADDRESS INVALID, Reference Manual printed p.21 --
                // NOT p.20, which this file and
                // docs/microarchitecture_plan.md both cited:
                //
                //   "When an effective word address is obtained which
                //    does not correspond to a core storage location
                //    that is physically available in a particular
                //    installation, indicator AD, address invalid, is
                //    turned on.  An instruction with an invalid data
                //    address is executed as a NO OPERATION
                //    instruction.  A branch instruction with an
                //    invalid address is also executed as a NO
                //    OPERATION.  A negative effective address is not
                //    considered to be invalid; its magnitude is used."
                //
                // MCP's BOOTSTRAP IS WHAT FOUND THIS MISSING, and it
                // needs it to do something no diagnostic deck in this
                // corpus does: SIZE CORE STORAGE BY RUNNING OFF THE
                // END OF IT.  Printed p.2 lines 36-39 are
                //
                //     X CLSTO  Z,0.0($15)      -CLEAR ONE WORD
                //              BADZ,$+1.0      -IF DONE CLEARING STORAGE
                //              CB+,$15,X CLSTO -ADVANCE AND RETURN
                //              SV,15,X S ROOF  -TEMPORARILY SAVE 7030 SIZE
                //
                // -- a loop with NO TERMINATING COUNT.  The only thing
                // that ends it is AD coming on, which BADZ then tests
                // and clears; X S ROOF is where the machine's size
                // comes from.  Without this guard the model ran the
                // loop past 98,304 words, wrapped the 24-bit address
                // field, and began clearing from the bottom again --
                // measured, twelve million steps in, with index 15's
                // value back at word 6.
                //
                // ONLY THE Z ARM IS GUARDED HERE.  The rule is
                // general and the floating-point arm already applies
                // it; every other class is still open and
                // docs/microarchitecture_plan.md records that.  A
                // blanket guard would have to decide, for each class,
                // which "addresses" are data addresses and which are
                // not -- the FP arm's own SHF and E+I exclusions are
                // that question answered once -- and inventing those
                // answers without a witness is what AGENTS.md rule 4
                // forbids.
                ind = setBit(ind, ind_AD, 1);
              else
                if (protViolates(st, zw)) ind = setBit(ind, ind_DS, 1);
                else st.writeWord(zw, 0);
            end
            3'b000, 3'b001: begin // R / RCZ -- Refill, and Refill on
              // Count Zero.  Ref. Manual p.26: the operand is the
              // index word AT THE EFFECTIVE ADDRESS, and that word's
              // REFILL field (bits 46-63) names the word which
              // replaces it.  RCZ acts only if its count (28-45) is
              // zero.
              //
              // THIS USED TO READ bm.idx AND IT WAS WRONG.  bm.idx is
              // hw[3:0], IBM bits 28-31 -- the register that MODIFIES
              // the address, which Z three arms down correctly feeds
              // through effAddr24.  Reading it as the OPERAND meant
              // "R,$X15" refilled index register 0 from index register
              // 0's refill field and never touched $X15.  The listing
              // is unambiguous: jb_ax4b p.58 assembles "R,$X15" to
              // 37.02 00, address 037 = word 31 = $X15, idx = 0.
              // MEASURED, not merely read: routine 1238's test 1
              // halted at SERS with SEN = 005313.00, its first check,
              // "REFILLED X15 FROM LOCN 1 INSTEAD OF LOCN 20".
              // AND A REFILL ADDRESS OF 1-15 IS SUPPRESSED, which the
              // routine's own header states -- "NOPING IF RF IS FROM 1
              // TO 15" -- and test 2 pins from BOTH sides:
              //
              //   TEST 2G  "CHK REFILL FRM LOCN 0"      word 0 DOES
              //            refill, from the permanently protected
              //            zero; its failure text is "FAILED TO
              //            REFILL FRM LOCN 0"
              //   TEST 2H  "CHK NO REFILL FRM LOCNS 1 THROUGH 17"
              //            (octal, so 1-15) -- suppressed, failure
              //            text "DID REFILL"
              //
              // So the obvious spelling, `refill < 16`, is WRONG: it
              // would pass 2H and fail 2G. Zero refills; only 1-15 are
              // gated. Both cases are in ibox4_refill_nop, together,
              // for exactly that reason.
              //
              // THE INDEX INDICATORS (2026-12-28).  Printed p.26 (PDF 29):
              // "The index flag and index result indicators are set according
              // to the original contents of the word at the effective
              // address"; for RCZ, the index-count-zero indicator "may be used
              // to find out whether the refill operation took place", so they
              // are set when it did not, too.  Printed p.23 says the same.
              // MCP reads a chain of card buffers by it: "R,VT1", "BXF,VREQ4"
              // (listing p.221 ll.31-32).  Not under AD (no operation), nor
              // when DF suppresses.  decks/refill_index_indicators.strap.
              function Bool refillLegal(Bit#(18) rf) =
                (rf == 0) || (rf >= 16);
              WordAddr rw = baWord(effAddr24(st, {bm.addr, 5'b0}, bm.idx));
              if (!installed(rw)) ind = setBit(ind, ind_AD, 1);   // p.45 item 16: no operation
              else if (rw >= addrIndexBase && rw < addrIndexBase + 16) begin
                Bit#(4) j = truncate(rw - addrIndexBase);
                IndexWord x = st.readIndex(j);
                if ((bm.code == 3'b000 || x.count == 0) && refillLegal(x.refill)) begin
                  // DF, p.32 class 3: "the refill address used in
                  // index refill operations and the operations REFILL
                  // and REFILL ON COUNT ZERO."  INSIDE this gate, not
                  // before it -- a refill that RCZ's count suppresses,
                  // or that refillLegal suppresses, reads nothing, and
                  // p.32 monitors "storage addresses actually used".
                  ind = dfSignal(st, zeroExtend(x.refill), ind);
                  // DF'S MASK-DEPENDENT HALF -- see dfSuppresses, and
                  // evalBranch's note for why the test precedes the
                  // bail-out.  R and RCZ are the two operations printed
                  // p.32's class 3 NAMES, so p.45 item 20's "the fetch
                  // did not take place, and the entire operation was
                  // suppressed" applies to them with nothing else in
                  // between: the whole operation here IS the refill, so
                  // suppressing it leaves the index register untouched.
                  // INSIDE both existing gates, unchanged: a refill
                  // that refillLegal or RCZ's count already suppresses
                  // reads nothing, so there is nothing for the mask to
                  // suppress either.
                  if (dfSuppresses(st, zeroExtend(x.refill))) begin
                    // suppressed: deliberately nothing at all
                  end else if (prefetchCount >= 1) begin
                    ind = setIndexResultIndicatorsF(ind, x);
                    idxWriteReg = j; doIdxWrite = True;
                    idxWriteVal = unpackIndexWord(prefetch[0]);
                  end else
                    needsRead = tagged Valid zeroExtend(x.refill);
                end else ind = setIndexResultIndicatorsF(ind, x);
              end else begin
                // ANYWHERE ELSE the index word is an ordinary storage
                // word, so it takes TWO SEQUENTIAL reads -- the same
                // shape V+CR has, and for the same reason: a value
                // from the first read decides the address of the
                // second.
                //
                //   prefetch[0]  the index word at the effective
                //                address, whose refill field names
                //   prefetch[1]  the word that replaces it
                //
                // Driven by routine 1238 test 2, whose first two cases
                // are exactly this: "TEST 2A - OP ADR IS EM, RF ADR IS
                // EM" and "TEST 2B - OP ADR IS EM, RF ADR IS XS".
                if (prefetchCount == 0)
                  needsRead = tagged Valid rw;
                else begin
                  IndexWord x = unpackIndexWord(prefetch[0]);
                  if ((bm.code == 3'b000 || x.count == 0) && refillLegal(x.refill)) begin
                    // DF, p.32 class 3 -- see the sibling gate above.
                    // `rw` itself gets no DF: it is read here and
                    // WRITTEN below, so p.32 puts it on the DS side,
                    // and the protViolates call below is where it is
                    // answered.
                    ind = dfSignal(st, zeroExtend(x.refill), ind);
                    // DF's mask-dependent half -- see the sibling gate
                    // above.  The DESTINATION on this path is the
                    // storage word `rw`, not an index register, so
                    // suppression here means that word is NOT rewritten
                    // and keeps whatever it held.
                    //
                    // AND A CORNER THIS DELIBERATELY DOES NOT DECIDE,
                    // labelled rather than guessed.  If `rw` is ALSO
                    // protected, the arm below would have set DS, and
                    // skipping it drops that.  p.52 item 1 argues the
                    // other way -- a suppression "must necessarily
                    // exclude... the actuation of those indicators,
                    // associated with the instruction, of Class S" --
                    // and p.52's own worked example actuates four
                    // indicators on one suppressed instruction.  But
                    // p.32 opens "if an address which is associated
                    // with an operation is NOT ACTUALLY USED, it will
                    // not be monitored", and a suppressed R stores
                    // nowhere.  Neither reading is witnessed by any
                    // deck this project has read, and no program in the
                    // suite reaches the combination (it needs enabled +
                    // DF mask one + `rw` protected + refill protected),
                    // so this takes the same uniform shape as every
                    // other suppression site rather than inventing a
                    // rule.  Stated here, and in docs/NEXT.md.
                    if (dfSuppresses(st, zeroExtend(x.refill))) begin
                      // suppressed: deliberately nothing at all
                    end else if (prefetchCount >= 2) begin
                      ind = setIndexResultIndicatorsF(ind, x);
                      if (protViolates(st, rw)) ind = setBit(ind, ind_DS, 1);
                      else st.writeWord(rw, prefetch[1]);
                    end else
                      needsRead = tagged Valid zeroExtend(x.refill);
                  end else ind = setIndexResultIndicatorsF(ind, x);
                end
              end
            end
            3'b010: begin // EX (EXECUTE), Reference Manual printed p.50
              // "Bits 0-18 of the effective address form the address of
              // the location of a subject instruction that is fetched
              // and executed."
              //
              // THIS ARM ONLY ASKS FOR THE FETCH.  It sets needsRead
              // and touches nothing else, so the E-box's ordinary
              // operand bail-out carries it: mkEBox issues the read,
              // holds this EX, and on the next clock decodes the word
              // and installs the SUBJECT as the held instruction under
              // this EX's own pc and len.  execute() is a pure function
              // that BSV inlines, so it cannot call itself and a second
              // instantiation would be a second writer of storage in
              // one rule (the G0004 shape StretchStorage's comments
              // describe); the bail/resume path costs one clock that
              // any operand fetch already costs and needs neither.
              //
              // `exSubjectAddr` above computes the same address and is
              // what mkEBox uses -- one function, two callers, so the
              // half-word-address reading cannot drift between them.
              //
              // THE TWO CALLS SEE THE SAME INDEX REGISTER, and that is
              // a CONSEQUENCE OF THE DRAIN rather than a coincidence.
              // StretchIBox's iboxHazard returns True for this arm, so
              // an EX is not dispatched until every look-ahead level
              // has retired; StretchCore's rl_prepare then blocks on
              // ebox.busyFor(OwnerIbox) while the EX is held, so no new
              // level can load; pendingIdxWrite is necessarily Invalid
              // at dispatch (rl_idx_write outranks rl_prepare), so
              // progressive indexing's second step cannot interleave;
              // and rl_recover's restoreIndex is reachable only from
              // rl_au_remove, which needs a level. No rule that writes
              // an index register can fire between the two calls.
              //
              // NO INDICATOR IS SET HERE, and none could be: a call
              // that bails has its `ind` discarded (see this function's
              // tail).  The subject's own location is monitored on the
              // call that finally runs the subject, through
              // ExSubject.ifSig.
              //
              // Reached exactly once per EXECUTE, with prefetchCount 0:
              // mkEBox replaces the held instruction before this arm
              // could see a collected word, so there is no
              // "prefetchCount >= 1" branch to write.
              let sa = validValue(exSubjectAddr(st, di));
              if (subjectStops(st, sa, False, ind) matches tagged Valid .w) ind = w;
              else needsRead = tagged Valid sa[18:1];
            end
            3'b011: begin // EXIC (EXECUTE INDIRECT AND COUNT), p.50
              // "Bits 0-18 of the full-word addressed by bits 0-17 of
              // the effective address are used as a pseudo-instruction
              // counter.  The contents of the pseudo-instruction
              // counter address the location of a subject instruction
              // that is fetched and executed."
              //
              // TWO BAIL-OUTS, ONE PER INDIRECTION, and that is the
              // whole of what this arm does.  EX has one (fetch the
              // subject); EXIC has two (fetch the pseudo-IC, then fetch
              // the subject it names).  Everything that happens BETWEEN
              // them -- the address checks aside -- is mkEBox's, because
              // it needs state this pure function does not have.
              //
              //   prefetchCount 0  the pseudo-IC has not been read
              //   prefetchCount 1  prefetch[0] IS the pseudo-IC word
              //
              // Reached at most twice per EXIC: mkEBox replaces the held
              // instruction with the SUBJECT before a third call could
              // happen, so there is no "prefetchCount >= 2" branch.
              WordAddr pw = validValue(exicPsicAddr(st, di));
              if (prefetchCount == 0) begin
                if (pw < 16)
                  // p.50: "Pseudo-instruction counters may occupy any
                  // of the index registers as well as main core storage
                  // locations but cannot occupy locations addressed
                  // between 0 and 15."  (That sentence finishes at the
                  // TOP OF THE RIGHT COLUMN of PDF p.53, where the "15."
                  // looks like a list number and is not.)  p.45 item 16
                  // says what an address "invalid for the specified
                  // operation" does: "Address Invalid (AD) ... The
                  // affected instruction is executed as a NO
                  // OPERATION."  So: AD, and nothing else at all -- no
                  // fetch, no step.  That is routine 1262 TEST 3A's
                  // three error messages exactly ("-NO INTERRUPT...",
                  // "-AD NOT SET...", "-INSTRUCT NOT NOPED...").
                  //
                  // THE BOUNDARY IS THE MANUAL'S, NOT THE DECK'S, and
                  // the two do not agree.  1262 TEST 3A's messages all
                  // say "LESS THAN 15"; the manual says "between 0 and
                  // 15".  No row discriminates -- the deck's pseudo-IC
                  // is word 9, illegal under either reading -- so this
                  // takes the manual (AGENTS.md rule 4) and the reading
                  // "0 through 15 inclusive", which is also the only
                  // one the machine's own storage map supports: 0-15 are
                  // the special registers and 16-31 are the index
                  // registers, which the same sentence expressly
                  // ALLOWS.  Recorded in docs/NEXT.md; a deck row with
                  // a pseudo-IC at word 15 would decide it.
                  ind = setBit(ind, ind_AD, 1);
                else if (protViolates(st, pw))
                  // THE EXIC'S EFFECTIVE ADDRESS IS A DATA STORE
                  // ADDRESS, and printed p.32 (PDF 35) names this
                  // instruction to say so.  "Address monitoring for
                  // Data Store includes: ... 5. The effective address
                  // of EXECUTE INDIRECT AND COUNT."  It is NOT in the
                  // Data Fetch list, and the same page says why: "A
                  // fetch-type operation is one in which the contents
                  // of an addressed storage location are read out for
                  // use but are not subject to change" -- and a
                  // pseudo-IC is read out AND changed.
                  //
                  // SO THE WHOLE OPERATION IS TERMINATED, not just the
                  // store, and that is stated twice.  p.32: "When an
                  // address alarm is caused by a data address used in a
                  // store-type operation, indicator DS is turned on.
                  // Since this indicator is permanently masked on,
                  // storing in core storage is always suppressed, and
                  // the operation is always terminated."  p.45 item 19:
                  // "The operation was suppressed."  Terminating HERE,
                  // before the pseudo-IC is even read, is what
                  // "suppressed" means; the alternative -- set DS, skip
                  // the store, run the subject anyway -- would execute
                  // a subject with an unstepped pseudo-IC, which is
                  // precisely the state rule (c) of 1262 TEST 2B exists
                  // to catch.
                  //
                  // THE TEST IS UNGUARDED, exactly as the Z arm's is:
                  // protViolates carries p.32's own enable gate and its
                  // 1-3 carve-out, and no `>= 32` guard belongs here
                  // (that guard is an INSTRUCTION-fetch rule; see
                  // ifViolates).  ONE CORNER IS UNWITNESSED AND SAID
                  // RATHER THAN SMOOTHED: p.32 spells the suppression
                  // "storing in CORE STORAGE is always suppressed",
                  // while p.50 expressly lets a pseudo-IC live in an
                  // index register.  The boundary test is applied
                  // uniformly here; no source read for this work says
                  // what the boundary registers do to a register-
                  // resident pseudo-IC, and no deck row reaches it.
                  ind = setBit(ind, ind_DS, 1);
                else
                  needsRead = tagged Valid pw;
              end else begin
                // The pseudo-IC has arrived.  Bits 0-18 of it are the
                // subject's half-word location (IBM bit 0 = BSV 63).
                HWordAddr sa = prefetch[0][63:45];
                if (sa[18:1] < 32)
                  // p.50, the sentence that finishes at the top of the
                  // right column: "Subject instructions of EXECUTE
                  // INDIRECT AND COUNT may occupy any available
                  // locations with addresses 32.00 and greater."  A
                  // DIFFERENT RULE FROM THE ONE ABOVE and a different
                  // boundary -- 1262 TEST 3A puts the pseudo-IC below
                  // 15, TEST 3B leaves it legal and puts the SUBJECT
                  // below 32 -- and both are p.45 item 16's "invalid
                  // for the specified operation ... executed as a NO
                  // OPERATION".  Note what is NOT done: the pseudo-IC
                  // is not stepped, because the step happens "after the
                  // subject instruction has been fetched" and no
                  // subject is fetched.
                  //
                  // AND THIS IS WHY EX'S OWN CONTRAST HOLDS.  EX's
                  // subject "may occupy any addressable location"
                  // (same page), so a low subject is legal there and
                  // illegal here.  The two arms must not share a guard.
                  //
                  // (Below 32.00 nothing is monitored for IF, so p.51
                  // item (d)'s "both protected and invalid" is only for
                  // a location past the end of storage: subjectStops.)
                  ind = setBit(ind, ind_AD, 1);
                else if (subjectStops(st, sa, True, ind) matches tagged Valid .w)
                  ind = w;
                else
                  needsRead = tagged Valid sa[18:1];
              end
            end
            default: ind = setOpInvalid(ind);
          endcase
        end
      end

      // -----------------------------------------------------------
      // SIC (Store Instruction Counter If), Reference Manual p.41-42:
      // a full word whose bits 32-63 are an ordinary half-word branch
      // (B/BR/BE/BD/BEW/NOP, CB family, or Branch on Indicator). The
      // branch executes with its own normal semantics; "it is executed
      // [the store] if and only if the associated branching is
      // successful. When it is executed, it causes the instruction
      // counter contents to be stored in bits 0-18 of the half-word
      // specified by bits 0-18 of the effective storage address. Other
      // bits of the half-word are not disturbed. The stored
      // instruction counter contents always address the instruction
      // whose location is next higher in storage than the branch
      // instruction to which SIC is prefixed" -- i.e. `fallthrough`.
      // "The instruction counter may be stored in any available
      // location with 19-bit address 16.0 or above" (p.42): below
      // that, AD (address invalid) is set and nothing is stored.
      // SIC + NOP is "a valid full-word NO OPERATION; the counter is
      // not stored" -- falls out of `taken` being False for NOP.
      //
      // Read-modify-write of the target half-word uses the prefetch/
      // bail mechanism, in the slot AFTER any refill read the inner
      // CBR consumed (o.readsUsed): first any inner read, then the
      // target word, then commit everything in one call. Never issues
      // the write in the same call as a bail (phase2 step 9 rule).
      // The only st.writeWord call site for SIC lives in this one arm,
      // syntactically exclusive with every other arm's writes.
      // -----------------------------------------------------------
      tagged Sic .s: begin
        DecodedInstr inner = decodeHalfWord(s.inner);
        BranchOutcome o = evalBranch(st, inner, ind, prefetch, prefetchCount, 0);
        if (o.needsRead matches tagged Valid .*) begin
          needsRead = o.needsRead;
        end else if (ex.under && o.condMet) begin
          // (Until 2026-12-24 this dropped the refill address's DF and
          // left the SIC address unexamined; printed p.52's example, this
          // very instruction, actuates EXE, AD, IF and DF: exeAlerts.)
          //
          // EXE, p.49, DECIDED HERE AND NOT AT THE COMMIT POINT, and
          // the placement is the point: SIC stores "if and only if the
          // associated branching is successful", and reading the target
          // half-word to modify it is the next thing this arm would do.
          // p.45 item 18 says the subject operation "was suppressed",
          // so the read for a store that never happens must not be
          // issued at all -- hence before the `needsRead` below rather
          // than after it.  (BRANCH ON BIT is the opposite case and its
          // arm says so: there the condition cannot be known until the
          // bit word has been read, so its EXE test comes after.)
          ind = exeAlerts(st, branchTarget(o, fallthrough), o.alarm);
          // "The invalid effective SIC address [is] encountered because
          // the condition for branching is met" (p.52).  Valid is "any
          // available location with 19-bit address 16.0 or above" (p.42).
          HWordAddr xha = effAddr24(st, s.addr, s.idx)[23:5];
          if (xha < 32 || !installed(xha[18:1])) ind = setBit(ind, ind_AD, 1);
          else if (protViolates(st, xha[18:1]))  ind = setBit(ind, ind_DS, 1);
        end else if (branchAdSuppressed(o, fallthrough)) begin
          // AD (branchAddrInvalid): the whole SIC is suppressed -- no
          // counter store (its word is not even read), no inner count
          // or refill -- but an inner BE/BD/BEW still changes the
          // enable state, p.52 item 4, as in the BranchOrMisc arm.
          ind = setBit(ind, ind_AD, 1);
          if (inner matches tagged BranchOrMisc .ib &&& !ib.misc)
            case (ib.code)
              3'b000, 3'b100: begin st.setIrqEnabled(True);  enAfter = True;  end // BE, BEW
              3'b001:         begin st.setIrqEnabled(False); enAfter = False; end // BD
              default:        noAction;
            endcase
        end else begin
          BitAddr ea = effAddr24(st, s.addr, s.idx);
          HWordAddr ha = ea[23:5];
          if (o.taken && ha >= 32 && prefetchCount < o.readsUsed + 1) begin
            needsRead = tagged Valid ha[18:1];
          end else begin
            ind = o.ind;
            // The inner CB's index-register write goes through the
            // deferred second-step path (vflPending / StretchCore's
            // pendingIdxWrite), NOT doIdxWrite: bsc rejects a
            // general-storage write and an index-register write in the
            // same rule invocation with a spurious G0004 conflict --
            // bsv/README.md "Toolchain" item 7, the exact reason
            // progressive indexing's write is deferred the same way.
            // Same observable result: the write lands on the next
            // step() call, before the next instruction fetches.
            if (o.doIdxWrite) vflPending = tagged Valid tuple2(o.idxWriteReg, o.idxWriteVal);
            if (o.taken) begin
              next = branchTarget(o, fallthrough);
              branched = True;
              // >>> AN INNER BE/BD/BEW CHANGES THE ENABLE STATE HERE
              // TOO, 2026-11-06. <<<  The Reference Manual's
              // interruption-table scheme is "an unconditional STORE
              // INSTRUCTION COUNTER IF BRANCH DISABLED instruction to
              // the subroutine" (printed p.49), and MCP's table is
              // exactly that: printed p.111 lines 2-3, "SIC,STIC" /
              // "BD,SIFAE" at 215050.  This arm took the branch and
              // dropped the disable, so MCP's IF analyzer ran ENABLED,
              // and printed p.117 line 7's STM -- run "FOR LASL LRL"
              // (line 8), whose OP C22-6728-1 printed p.277 says MCP
              // resets -- interrupted instead.  The unconditional
              // branch arm's own case, and its EXE suppression (handled
              // above), are the model for this one.
              if (inner matches tagged BranchOrMisc .ib &&& !ib.misc)
                case (ib.code)
                  3'b000, 3'b100: begin st.setIrqEnabled(True);  enAfter = True;  end // BE, BEW
                  3'b001:         begin st.setIrqEnabled(False); enAfter = False; end // BD
                  default:        noAction;
                endcase
              if (ha < 32)
                ind = setBit(ind, ind_AD, 1);
              else begin
                Word64 w = prefetch[o.readsUsed[0]];
                HalfWord32 old = (ha[0] == 0) ? w[63:32] : w[31:0];
                // The stored address is the INSTRUCTION COUNTER's: at an
                // effective interruption address that is the interrupted
                // program's, not this table word's fall-through (printed
                // p.48, "The instruction counter is not stepped during
                // execution of either interruption instruction").  MCP's
                // table is SIC,STIC / BD,SIFAE (printed p.111 lines 2-3),
                // and its IF analyzer reads the word at that counter
                // -.32 for a B,$MCP (printed p.117 line 11); storing
                // 215051.00 made it type TYPE 1.
                HalfWord32 hwv = {fromMaybe(fallthrough, intIC), old[12:0]};
                Word64 w2 = (ha[0] == 0) ? {hwv, w[31:0]} : {w[63:32], hwv};
                // >>> NOT MONITORED WHEN THE INNER BRANCH IS BD,
                // 2026-11-19. <<<  After an inner BD the system is
                // disabled and "core storage protection ... does not
                // take place" (printed p.31), so the store is made: the
                // RECONSTRUCTION that lets MCP's SIT+21 (SIC,STIC /
                // BD,SIFAE, printed p.111) trap a PP whose boundaries
                // protect STIC.  protViolates alone (the state before the
                // BD) suppressed it and raised DS.  Only the BD direction
                // is changed: the store is tested if the system is
                // enabled both before and after the branch, so SIC with
                // BE/BEW from the disabled state still stores, as before
                // (no page decides that case).  ifViolatesAfter is the
                // same reading for the branch target.
                // decks/sic_bd_protected_store.strap.
                if (protViolatesEn(st, ha[18:1], st.irqEnabled() && enAfter))
                  ind = setBit(ind, ind_DS, 1);
                else st.writeWord(ha[18:1], w2);
              end
            end
          end
        end
      end

      // -----------------------------------------------------------
      // Transmit (forward or backward; T only, not SWAP). Copies
      // whole words from the effective address of addr1 to the
      // effective (word-truncated) address of addr2.
      //
      // SIMPLIFICATION: real Transmit moves `count` words (from index
      // register J's count field, or J itself for immediate count --
      // pocket card "TRANSMIT OPERATIONS" modifier legend), streamed
      // over multiple cycles on the real machine. This single-rule-
      // firing model can only issue one write to storage per
      // instruction (a single-write-port memory -- see
      // bsv/README.md "Toolchain"/"Scope"), so it moves exactly one
      // word regardless of `count` and does not decrement/refill J.
      // Multi-word Transmit is a documented gap, not a silent one.
      // -----------------------------------------------------------
      tagged Transmit .t: begin
        // WHAT THIS ARM CAN HONOUR: one word, forward, not a swap.
        // Everything else sets OP and no-ops, which is what
        // bsv/README.md's "decoded but not executed" list has always
        // CLAIMED for "Transmit backward/SWAP/multi-word" and what
        // only `backward` actually did until 2026-09-22.
        //
        // THE COUNT. Reference Manual pp.30-31: the count is index J's
        // bits 28-45 (0 meaning 2^18), or -- with the immediate
        // modifier, bit 56 -- instruction bits 51-54, where **0 MEANS
        // SIXTEEN**. So "one word" is exactly immCount=1 and j=1;
        // j=0 is a sixteen-word transmit and must NOT pass. A DIRECT
        // count lives in an index register this arm never reads, so no
        // direct count can be honoured at all and all of them set OP --
        // conservative by construction: it refuses a direct count of
        // one that it would in fact have executed correctly, rather
        // than executing a direct count of n as one word.
        //
        // SWAP was the silent case. The decoder used to discard bit
        // 57, so a forward SWAP arrived here as a Transmit and this
        // arm moved one word and set nothing -- demonstrated on
        // 2026-09-22 with "SWAPI,1,SRC,DST", which left SRC alone and
        // copied it into DST with OP clear. Unreachable from STRAP
        // until strap_asm gained TRANSMIT_CODES the same day.
        // MULTI-WORD TRANSMIT, 2026-10-18.  The paragraph above is
        // kept because it is the history, but it is no longer what
        // this arm does: a FORWARD, UNIDIRECTIONAL transmit of any
        // count now executes, immediate or direct.
        //
        // THE COUNT, Reference Manual printed p.30, read whole:
        //
        //   immediate (bit 56 = 1): "the full word count is specified
        //   by instruction bits 51-54.  A zero count field indicates
        //   the maximum count of 16 full words."
        //
        //   direct (bit 56 = 0): "the field J, bits 51-54, specifies
        //   an index register.  The count field, bits 28-45, of the
        //   index word in this register is used as a full word count.
        //   A count field of zero is interpreted as 2^18... such a
        //   count is never valid.  It is not detected, however, until
        //   the data transmission actually encounters an invalid or
        //   protected address."  And: "A zero J field refers to
        //   location 16, X0" -- so J = 0 is a real register here, not
        //   "no index".
        //
        // NOTHING IS WRITTEN BACK.  Same page: "The count field in
        // the index register is not changed as a result of the
        // operation, and the index result indicators are not
        // affected."  So this arm reads the count and forgets the
        // register, which is why there is no idxWrite here.
        //
        // SWAP STILL SETS OP.  Its two-way interchange is a
        // different datapath.  "NOTHING EXECUTES ONE" WAS TRUE UNTIL
        // 2026-10-23: MCP printed p.40 lines 24 and 28 are
        // "SWAPI,3,$11,Y UX SAV", three words from the UNCODE
        // subroutine's normal exit, with line 33's matched
        // "TI,3,Y UX SAV,$11" carrying A0 where the SWAPs carry E0.
        // So this is now an UNBUILT ARM WITH A DOCUMENTED CALLER,
        // the shape backward transmission was in before it was
        // built.  The boot run does not reach p.40 yet -- S CA6 on
        // printed p.43 comes first -- so the refusal still stands,
        // and a refusal
        // that is documented beats a half-built interchange.
        Bit#(19) xmitCount = (t.immCount == 1)
          ? ((t.j == 0) ? 19'd16 : zeroExtend(t.j))
          : ((st.readIndex(t.j).count == 0)
               ? 19'h40000 : zeroExtend(st.readIndex(t.j).count));
        // SWAP ALONE STILL SETS OP.  Its two-way interchange is a
        // different datapath -- p.30: "At the same time, the full
        // words of the area which starts at the right effective
        // address are transmitted to the area which starts at the
        // left effective address" -- and nothing in the corpus
        // executes one.  BACKWARD IS BUILT (2026-10-22), because MCP
        // printed p.19 line 41 is "TB,3,0.0($11),0.0($13)  -MOVE
        // BIASED CTS" and without it the channel status table is
        // never relocated.
        // >>> FORWARD SWAP IS BUILT, 2026-10-23, and the paragraphs
        // above are kept because they are the history. <<<
        //
        // Reference Manual printed p.30: "...AT THE SAME TIME, the
        // full words of the area which starts at the right effective
        // address are transmitted to the area which starts at the
        // left effective address."  An exchange needs two reads and
        // two writes per word; this arm has one write and one
        // prefetch.  SO A SWAP MOVES NO WORD HERE AT ALL -- every
        // word of it, the first included, is rl_xmit's, which runs
        // three clocks per word and reads both ends before writing
        // either.  That asymmetry with Transmit (whose first word IS
        // moved here) is deliberate and is the whole reason the swap
        // branch does not share the prefetch path below.
        //
        // BACKWARD SWAP IS STILL REFUSED, and the reason is now
        // narrow enough to state: NOTHING IN THE CORPUS ENCODES ONE.
        // tests/verify_ax4b_1246_modifiers_listing.py calls SWAPB and
        // SWAPBI "card-only" -- named on the pocket card and written
        // by no deck -- so building them would be manual-derived with
        // no oracle to check against.  rl_xmit's sign handling would
        // carry them unchanged the day one turns up.
        //
        // WHAT CHECKS THE FORWARD FORM is IBM's own diagnostic:
        // jb_ax4b routine 1246 TEST 2C zeroes the source, puts a
        // pattern in the destination, swaps one word, and fails with
        // "-SWAP FAILS TO ALTER ORIGINAL WD / -AND THEREFORE ACTS
        // LIKE TRANSMIT" if the source is still zero.
        //
        // >>> BACKWARD SWAP IS BUILT, 2026-11-08: THE REFUSAL ABOVE WAS
        // WRONG ABOUT THE CORPUS. <<<  C22-6578 prints it: printed p.5
        // Problem 1.2 Method 1, "SWAPBI, 2, DOG + 1.0, CAT + 1.0".  The
        // instruction's addresses are the LAST word of each area and
        // rl_xmit steps both down, exactly as for TB (p.30); nothing
        // else differs.  decks/problem_1_2.strap and problem_1_3.strap.
        if (t.swap == 1) begin
          WordAddr srcBase = baWord(effAddr24(st, t.addr1, t.i1));
          WordAddr dstBase = (effAddr19(st, t.addr2, t.i2))[18:1];
          xmitStart = tagged Valid XmitXfer {
            src: srcBase, dst: dstBase,
            remaining: xmitCount,
            backward: (t.backward == 1), swap: True };
        end else begin
          // Prefetch/bail-out shape: reads srcBase, writes the SAME
          // value verbatim to dstBase once available -- a dependent
          // chain (the write's data IS the read's response), same
          // shape as ST/M+/CM above.
          WordAddr srcBase = baWord(effAddr24(st, t.addr1, t.i1));
          WordAddr dstBase = (effAddr19(st, t.addr2, t.i2))[18:1];
          // The first word's alerts, before it is read; mkXmitBox asks the
          // same of the rest (xmitAlerts).
          match {.xStop, .xInd} = xmitAlerts(st, srcBase, dstBase, False, ind);
          ind = xInd;
          if (xStop) noAction;
          else if (prefetchCount >= 1) begin
            begin
              st.writeWord(dstBase, prefetch[0]);
              rowStore = tagged Valid dstBase;   // Table A-2's first store (ExecDone.rowStore)
              // ITS TIME IS THE DESTINATION'S (StretchXmitTiming.bsv,
              // Table 9), decided here from the address just written:
              // the transmit may overwrite the very index register its
              // address was modified by, so it is not recomputed later.
              xmitTiming = tagged Valid XmitTiming {
                immediate: (t.immCount == 1), dst: dstBase };
              // THE FIRST WORD IS MOVED HERE AND THE REST BY rl_xmit,
              // one per clock, because this model writes storage once
              // per rule.  p.30: "the sending and receiving addresses
              // of each successive word transmitted are obtained by
              // incrementing the previous addresses by one", so the
              // continuation starts one past each.
              if (xmitCount > 1)
                // p.30 again: backward decrements instead.  The
                // instruction's own addresses are the starting pair
                // EITHER WAY -- "the starting addresses specified in
                // the instruction are therefore the addresses of the
                // LAST word in each of the two storage areas" -- so
                // the first word is moved at srcBase/dstBase above
                // and only the step changes sign.
                xmitStart = tagged Valid XmitXfer {
                  src: (t.backward == 1) ? srcBase - 1 : srcBase + 1,
                  dst: (t.backward == 1) ? dstBase - 1 : dstBase + 1,
                  remaining: xmitCount - 1,
                  backward: (t.backward == 1), swap: False };
            end
          end else
            needsRead = tagged Valid srcBase;
        end
      end

      // -----------------------------------------------------------
      // Everything else this decoder recognizes structurally but does
      // not execute.
      // -----------------------------------------------------------
      // -----------------------------------------------------------
      // Connectives (p.75-77 "Connectives"): sixteen bitwise boolean
      // functions of a storage field `m` and an accumulator field `a`
      // of the same length, selected by `conn` (Figure 20). Which of
      // the three connective operations to perform is NOT a separate
      // decoded tag -- it's `suffix`, IBM bits 55-59 of the same
      // instruction word (X22-6533 pocket card "CONNECTIVES" table):
      //   xxxx00111 = C  (Connect: result -> accumulator field)
      //   xxxx01111 = CM (Connect to Memory: result -> storage field)
      //   xxxx10111 = CT (Connect for Test: result discarded, only
      //                    indicators set)
      // Same addressing (direct/immediate/progressive, p.75 "Format":
      // "The connective operations use basically the same full-word
      // instruction format as the integer arithmetic operations...
      // Immediate addressing is also handled the same way") and same
      // deferred-index-write mechanism as VflInt above, for the same
      // reason: C/CM write general storage (writeAcc/writeField, both
      // go through st.writeWord) in the same arm that would write an
      // index register under progressive indexing.
      //
      // SCOPE: byte size is assumed to be 8 (BS=0, the default, and
      // the manual's own recommendation: "To combine a group of bits
      // in storage with the same number of contiguous bits in the
      // accumulator, a byte size of eight should be specified. This
      // avoids the addition of high-order zeros..."). The <8-byte-size
      // conversion p.75 "Byte Size" describes (each short byte padded
      // to 8 bits with high-order zeros before combining) is NOT
      // implemented -- effByteSize's result is decoded but unused
      // here. Partial Field (PF) and the left-zeros/all-ones counts at
      // word 7 are also not implemented, consistent with the rest of
      // this file (PF isn't implemented for VflInt either). Not
      // exercised by any program yet with BS!=8.
      tagged Connective .cn: begin
        ConnInstr cn2 = cn;
        cn2.a = vflSecondIndex(st, cn.a);
        VflOutcome co <- connectiveOp(st, cn2, prefetch, prefetchCount, ind, pc);
        needsRead  = co.needsRead;
        vflPending = co.vflPending;
        ind        = co.ind;
        // A CONNECT TO MEMORY whose crossing tail is word 7: the tail is
        // written the next clock (rl_tail_write), through writeWord, which
        // since 2026-11-17 loads the counters (StretchStorage's
        // commitCounts).  printed p.76, "The counts are set at the end of
        // the connective operations": so the counts go into the tail word
        // here and win over the stored bits there.
        tailWrite  = countsOverTail(co.tailWrite, co.connCounts);
        commitVfl(st, co.commit);   // the arms' writes (VflCommit)
        // The counts, written HERE rather than inside connectiveOp --
        // see VflOutcome's own comment.  After the function has done
        // every write of its own, which is both what the scheduler
        // needs and what printed p.76's "set at the end" says.
        if (co.connCounts matches tagged Valid {.lzcv, .aocv})
          st.setConnectiveCounts(lzcv, aocv);
      end
      tagged Fp .fp: begin
        // Floating point, single precision (StretchFP.bsv, Reference
        // Manual pp.78-94). The accumulator operand is the left half in
        // the machine's own format (exponent + fraction in bits 0-59,
        // sign and flags in the sign byte register). Every operation
        // but ST reads its storage operand first (prefetch/bail).
        WordAddr ea = effAddr18(st, fp.addr, fp.idx);
        // Address Invalid (Reference Manual p.20): an effective word
        // address beyond the installed core (StretchMemory's
        // InstalledWords = 98304, six units) sets AD and the
        // instruction "is executed as a NO OPERATION". A floating-point
        // instruction always addresses a full word, so this one guard
        // covers L/ST and every arithmetic op below -- except SHF and
        // E+I, whose "address" is a shift spec / immediate exponent
        // and is explicitly not boundary-monitored (Reference Manual
        // pp.101-102).
        if (!installed(ea) && fp.code != fpop_SHF && fp.code != fpop_E_PLUS_I)
          ind = setBit(ind, ind_AD, 1);
        else begin
        Bool normalized = (fp.unnorm == 0);
        Bool noisy = (ind[63 - ind_NM] == 1);
        FpNum acc = fpFromAcc(st.readAccLeft(), st.readAccSign());
        Word64 accL = st.readAccLeft();
        Word64 accS = st.readAccSign();
        Bit#(7) c = fp.code;
        Bool isST = (c == fpop_ST);
        Bool isSRD = (c == fpop_SRD);  // STORE ROUNDED (p.96)
        Bool isSLO = (c == fpop_SLO);  // STORE LOW ORDER (p.97)
        // (A note here used to say divide was "deferred to the
        // multi-cycle arithmetic unit... decodes but does not execute".
        // /, R/, D/ and SRT are all implemented now.  SRT is still
        // combinational, for the same reason fpMul is.  THE THREE
        // DIVIDES ARE NOT, since 2026-11-15: their 96 restoring steps
        // are done by mkEBox's divide box (StretchPAU.bsv), reached
        // by the NeedBox bail below, because three inlined copies of
        // fpDivFrac did not fit the FPGA.  The real machine's divide
        // really is iterative -- about 3.5 quotient bits per cycle,
        // Buchholz p.213 -- but the box's rate is NOT yet that: the
        // instruction's TIME is still the cycle budget in
        // StretchTiming, with the box's clocks taken out of it.)
        Bool isSHF = (c == fpop_SHF);
        Bool isEplI = (c == fpop_E_PLUS_I);  // E+I (add immediate to exponent)
        // The no-operand store group, lifted into fpStoreClass above.
        Bool isStoreClass = isST || isSRD || isSLO || isSHF || isEplI
                            || (c == fpop_SRT);
        Bool known = (c == fpop_PLUS || c == fpop_PLUS_MG || c == fpop_L || c == fpop_LWF
                   || c == fpop_M_PLUS || c == fpop_M_PLUS_MG || isST
                   || c == fpop_K || c == fpop_KMG || c == fpop_KR || c == fpop_KMGR
                   || c == fpop_STAR || c == fpop_D_STAR || c == fpop_LFT || c == fpop_STAR_PLUS
                   || c == fpop_SLASH || c == fpop_D_SLASH || c == fpop_R_SLASH
                   || c == fpop_SRT
                   || c == fpop_E_PLUS || isEplI || isSHF
                   || c == fpop_DL || c == fpop_DLWF
                   || c == fpop_D_PLUS || c == fpop_D_PLUS_MG
                   || c == fpop_F_PLUS
                   || isSRD || isSLO);                     // SRD / SLO
        // DF, p.32 class 1 -- see vflIntOp's fuller note above.  The
        // arithmetic class is exactly the floating-point group that
        // fetches an operand word; the store class (ST/SRT/SRD/SLO/
        // SHF/E+I) reads none, which is why it was lifted out into
        // fpStoreClass in the first place.
        // M+ and M+MG are NOT in it since 2026-11-18: store-type, DS at
        // their write (the note above fpFetchType).
        Bool dfSupp = False;
        if (fpFetchType(c)) begin
          ind = dfSignal(st, ea, ind);
          dfSupp = dfSuppresses(st, ea);
        end

        // DF'S MASK-DEPENDENT HALF -- see dfSuppresses.  Only the
        // arithmetic class can reach it (the store class fetches
        // nothing, and an unknown code has already been decided), so
        // this rides on the same fpFetchType(c) the signal
        // does.  Suppressed means: no readWordReq for the operand, no
        // fpArithClass call, so the accumulator, the result
        // indicators, MOP and the exponent-range indicators are all
        // left as they were.  The AD guard outside stays outside: an
        // address which actuates AD "cannot actuate any of the address
        // alarm indicators" (p.32), so an uninstalled address never
        // gets this far.
        if (dfSupp) begin
          // suppressed: deliberately nothing at all
        end
        else if (!known)
          ind = setOpInvalid(ind);   // every floating-point operation is now implemented
        else if (isStoreClass) begin
          // One commit point: the pure function decides, commitFp writes.
          let {indSt, fpc} = fpStoreClass(c, fp.absSign, fp.invSign, ea, acc,
                                          accL, accS, st.readAccRight(),
                                          normalized, noisy,
                                          protViolates(st, ea), ind);
          ind = indSt;
          commitFp(st, fpStoreToLoc8(fpc, accL, accS));
        end else if (prefetchCount < 1)
          needsRead = tagged Valid ea;
        else begin
          // One commit point, as for fpStoreClass above.
          //
          // THE DIVIDES GO ROUND TWICE.  With no box result in hand,
          // /, R/ and D/ come back carrying fpcA.divReq -- the
          // fractions to divide -- and this arm BAILS on it exactly as
          // it bails for the operand above: nothing is committed and
          // `ind` is not taken (needsRead is the placeholder that
          // makes execute()'s bail guards apply; see ExecDispatch).
          // mkEBox runs the box and re-runs the instruction with the
          // quotient and remainder, which go in as divQR.  A zero
          // divisor makes no request (p.93: "further processing of
          // the division is suspended") and completes at once.
          Tuple2#(Bit#(49), Bit#(49)) divQR = tuple2(0, 0);
          if (divOf(boxResult) matches tagged Valid .b)
            divQR = tuple2(b.q[48:0], {1'b0, b.rem});
          // THE MULTIPLIES GO ROUND TWICE TOO, since 2026-11-19: `*`,
          // `D*` and `*+` come back carrying fpcA.fpReq, and bail on it
          // the same way for the FP box (StretchPAU.bsv), whose answer
          // goes in as fpAns.  So do the adds (stage 2, the same day):
          // `+`, `+MG`, `M+`, `M+MG`, `D+`, `D+MG`, `F+`.
          FpRsp fpAns = fromMaybe(unpack(0), fpOf(boxResult));
          let {indAr, fpcA} = fpArithClass(c, fp.absSign, fp.invSign, ea, acc,
                                           accL, accS, st.readAccRight(),
                                           st.readFactor(),
                                           normalized, noisy,
                                           protViolates(st, ea),
                                           prefetch[0], ind, divQR, fpAns);
          if (fpcA.divReq matches tagged Valid .rq &&& !isValid(divOf(boxResult))) begin
            needsBox  = tagged Valid (tagged BoxDiv rq);
            needsRead = tagged Valid 0;
          end else if (fpcA.fpReq matches tagged Valid .rq &&& !isValid(fpOf(boxResult))) begin
            needsBox  = tagged Valid (tagged BoxFp rq);
            needsRead = tagged Valid 0;
          end else begin
            ind = indAr;
            commitFp(st, fpStoreToLoc8(fpcA, accL, accS));
          end
        end
        end  // AD guard
      end
      // -----------------------------------------------------------
      // Input-Output (Reference Manual "IBM 7619 Exchange", pp.104-127,
      // and "External Units", pp.129-149; see StretchIO.bsv's file
      // header for the full scope statement this case implements
      // against -- synchronous single-block transfer, three fixed
      // simulated devices, RD/W/CCW/REL/CTL, LOC not implemented).
      // -----------------------------------------------------------
      tagged IoOp .io_: begin
        IoOutcome oo <- ioOpExec(st, io, io_, prefetch, prefetchCount, ind);
        needsRead = oo.needsRead;
        ioStart   = oo.ioStart;
        ind       = oo.ind;
      end
      // -----------------------------------------------------------
      // BRANCH ON BIT (Reference Manual p.41). Test one bit anywhere
      // in storage at the effective bit address; if its value matches
      // bb.modAbc[0] (the branch-condition bit, IBM bit 62 -- 1 for
      // BB*, 0 for BZB*) the branch is taken. Then, WHETHER OR NOT the
      // branch was taken, the tested bit is set per bb.modAbc[2:1]
      // (IBM bits 60-61): 00 unchanged, 01 set to zero, 10 inverted,
      // 11 set to one. Read-modify-write, so it uses the two-phase
      // needsRead/prefetch path (same shape as BranchOrMisc's Refill):
      // phase 1 (prefetchCount==0) requests the word; phase 2 tests
      // the bit, decides the branch, and writes the word back.
      // 00 (unchanged) issues NO write -- avoiding a phantom store-
      // close-to-fetch hazard. Bit numbering: IBM bit p in a word is
      // BSV index 63-p (StretchTypes.bsv), matching insertFieldBits'
      // shiftAmt=64-off-len for len==1.
      //
      // BB on the INDICATOR register (word 11): p.41 says "BRANCH ON BIT
      // may also be used to test and change the contents of positions
      // 20-63 of the indicator register". Written when a plain
      // st.writeWord(11) was a no-op (until 2026-11-16; it now goes
      // through StretchStorage's indStW), the write below still
      // special-cases word 11 and folds the modified bit into `ind`
      // instead -- see that arm. Verified by bb_indicator.strap
      // (BB1,$AH sets AH, then BB,$AH branches on it); it unblocks
      // jb_af1c F202G's `BB1,$AH` before its KR range compares. Other
      // read-only locations ("remain unchanged when there is any attempt
      // to change them", p.41) are not modeled; special registers 0-31
      // are Reg-backed.
      //
      // Store-close-to-fetch and index consistency (StretchCore.bsv):
      //   * BB is NOT isEboxClass, so it is never loaded into a look-
      //     ahead level and storeTarget() is deliberately NOT extended
      //     to it (a case there would be dead code). Instead iboxHazard
      //     hits its default (h=True), so BB waits for the whole look-
      //     ahead to DRAIN before it executes -- a strictly stronger
      //     guarantee than the level-to-level storeAddr interlock. BB's
      //     read of its bit word thus never sees an un-retired earlier
      //     store.
      //   * The phase-1 and phase-2 effAddr24 calls read the same index
      //     bb.i1: a parked instruction is the look-ahead head (the
      //     E-box holds it with owner OwnerLA), levels retire head-first, and the only writer
      //     of index ahead of time is wrong-guess recovery, which
      //     resolves before any younger instruction reaches the head --
      //     so nothing rewrites bb.i1 between park and re-entry.
      //   * KNOWN-UNTESTED sub-case: a BB store followed immediately by
      //     an E-box LOAD of the same word. Same class as SIC (also
      //     non-Ebox, also writes storage, also absent from
      //     storeTarget), whose store-then-execute path IS validated
      //     via recentStore(); no program exercises the BB variant yet.
      tagged BitBranch .bb: begin
        BitAddr  ba = effAddr24(st, bb.addr1, bb.i1);
        WordAddr bw = baWord(ba);
        // p.52: "an invalid effective bit address in BRANCH ON BIT causes the
        // actuation of indicator AD and the suppression of the instruction,
        // since no bit can be tested to complete its execution."
        if (!installed(bw)) ind = setBit(ind, ind_AD, 1);
        else if (prefetchCount >= 1) begin
          Bit#(6) sh     = 63 - baBit(ba);
          Bit#(1) tested = prefetch[0][sh];
          Bit#(2) mod = bb.modAbc[2:1];
          // OPERATION TERMINATION, p.32, and the deviation protViolates'
          // own note has named since DS was written: "this suppresses
          // only the store, so a BB whose write is suppressed still
          // branches."  It no longer does.
          //
          // p.32 on DS: "Since this indicator is permanently masked on,
          // storing in core storage is always suppressed, AND THE
          // OPERATION IS ALWAYS TERMINATED."  The branch is part of the
          // operation, so a BRANCH ON BIT whose bit-change is suppressed
          // must not take its branch either.  p.32 says the same thing
          // in the other direction for IF, which is the corroboration
          // that the machine really does suppress a whole branch rather
          // than just its store: "the entire branch operation, including
          // any counting, bit changing, or index alteration, is
          // suppressed".
          //
          // TWO CONDITIONS, and both are load-bearing -- MEASURED, not
          // assumed.  A BB with mod == 00 CHANGES NOTHING, so it is not
          // a store-type operation at all and must still branch;
          // ds_terminates_branch.strap's first block is the one that
          // holds that, and it exists because the injection dropping
          // this `changes` term SURVIVED against the program's first
          // version.  protViolates carries the enable gate, so a
          // disabled machine branches and stores as before, which is
          // what lets that program set up a protected word at all.
          //
          // A `bw != 11` TERM WAS HERE AND CAME BACK OUT.  Word 11 is
          // the indicator register and its write is folded into `ind`
          // rather than issued to storage -- but protViolates ALREADY
          // returns False for it (11 is below 32 and outside 1-3, so
          // p.31's carve-out answers it), and the injection dropping
          // the term changed nothing.  A guard whose own comment has to
          // explain why it is redundant is decoration; protViolates is
          // the single authority on which addresses signal.
          Bool changes = (mod != 2'b00);
          Bool storeViolates = changes && protViolates(st, bw);
          // DF'S FIFTH CLASS-1 SITE, and the one the other four could
          // not reach.  Printed p.52 (PDF 55), read at 300 dpi; the
          // sentence wraps into the first two lines of p.53, which is
          // where clause 3 ends.  "Another example is that, since a
          // protected effective bit address in BRANCH ON BIT could
          // result in the destruction of information, alert DS or DF
          // may occur if: 1. The addressed bit is not specified to
          // remain unconditionally unchanged; that is, bits 60 and 61
          // of the instruction are not both zero.  The instruction is
          // suppressed without a test of the addressed bit, and
          // indicator DS is actuated.  2. The addressed bit is
          // specified to remain unconditionally unchanged, and the DF
          // mask bit is one.  The instruction is suppressed without a
          // test of the addressed bit, and indicator DF is actuated.
          // 3. The addressed bit is specified to remain unconditionally
          // unchanged, and the DF mask bit is zero.  Indicator DF is
          // actuated but does not cause suppression of the
          // instruction."
          //
          // `changes` IS LITERALLY p.52'S TEST.  StretchDecode takes
          // modAbc from w[3:1] and IBM bit n is BSV bit 63-n, so
          // modAbc[2:1] is IBM bits 60-61 and modAbc[0] is IBM 62, the
          // branch condition.  "bits 60 and 61 are not both zero" is
          // therefore `changes` and "specified to remain
          // unconditionally unchanged" is `!changes` -- the same term
          // DS already uses, read from the other side.  A read-only BB
          // is not a store-type operation, which is why DS must NOT
          // fire for it; p.52 is the manual saying, for this
          // instruction by name, that it is a fetch-type one instead.
          //
          // SO CLAUSE 3 IS ONE LINE AND CLAUSE 2 IS A TERM.  dfSignal
          // is the indicator and reads no mask bit -- that is the whole
          // of clause 3, and it is what a read-only BB against a
          // protected word raised NOTHING of before this.  dfSuppresses
          // is the mask, and that is clause 2.  Both are the shared
          // helpers the other four class-1 sites call, asked about the
          // same address, so this site cannot drift away from them.
          if (!changes) ind = dfSignal(st, bw, ind);
          // "SUPPRESSED WITHOUT A TEST OF THE ADDRESSED BIT", which
          // p.52 says of clause 1 as well as clause 2 -- so this gate
          // carries storeViolates too, and that half is a CORRECTION,
          // not new coverage.  The arm already refused the branch and
          // the bit change when storeViolates fired, but it still
          // computed the branch condition from the tested bit and
          // still signalled IF from the target of a branch p.52 says
          // was never decided.  The same page rules exactly that out
          // in the AD case, in so many words: "an invalid effective
          // bit address in BRANCH ON BIT causes the actuation of
          // indicator AD and the suppression of the instruction, since
          // no bit can be tested to complete its execution.  INDICATOR
          // IF CANNOT BE ACTUATED."  No test, no successful branch; no
          // successful branch, nothing for p.32's class 2 to monitor.
          //
          // WHAT IS DELIBERATELY NOT GATED ON IT: clause 1's own DS
          // actuation, which stays inside the bit-change block below,
          // and the instruction counter -- `next` keeps the
          // fall-through execute() computed on entry, which is p.52
          // item 3, "the stepping of the instruction counter".
          //
          // A MODEL ARTIFACT, stated rather than left to be found: the
          // suppressed instruction has still READ its bit word, because
          // this arm only runs once the prefetch has arrived.  Nothing
          // architectural depends on it -- the read has no side effect
          // and DF is the alarm for it -- but a cycle-accurate version
          // of this would have to decide before the fetch, not after.
          Bool noTest = storeViolates || (!changes && dfSuppresses(st, bw));
          HWordAddr tgt = effAddr19(st, bb.addr2, {3'b0, bb.idx}); // K: X1 only
          Bool wouldBranch = (tested == bb.modAbc[0]);
          // TWO NAMES, because p.52 distinguishes two things: the bit
          // says branch (`wouldBranch`, which the comments below name
          // with that meaning) and the machine was allowed to look
          // (`takeBranch`).  Everything downstream of the test hangs
          // off the second.
          // A THIRD NAME, and it is p.49's: EXE.  "The execution
          // exception indicator (EXE) is turned on by any branch
          // operation of a subject instruction in which the condition
          // for a successful branch is met.  When indicator EXE is
          // actuated, the branch and all associated operations are not
          // performed."  The condition is `wouldBranch && !noTest` --
          // the machine looked AND the bit said branch -- so `exeHit`
          // hangs off the same pair `takeBranch` did, and `takeBranch`
          // now excludes it so that every existing consumer (the IF
          // signal, the IF suppression, `next`) is suppressed without
          // restating the rule five times.  The bit change is gated
          // separately below because it does not hang off takeBranch.
          //
          // DECIDED AFTER THE READ, deliberately, and the SIC arm says
          // the same thing from the other side: a BRANCH ON BIT's
          // condition cannot be known until its bit word has arrived,
          // so the operand read is issued before EXE can be decided.
          // That is the one read an EXE-suppressed subject still makes,
          // and p.52's own account of a suppressed subject allows it
          // -- "an alert of Class S during... the execution of a
          // subject instruction of EXECUTE... may not cause full
          // suppression of the instruction."
          //
          // THIS IS THE ARM ROUTINE 1262 TEST 1CC ACTUALLY DRIVES:
          // "EX,I62B5" (condition met -> EXE, no branch) and
          // "EX,I62B6" (condition not met -> no EXE, nothing suppressed,
          // control to the instruction after the EX).
          Bool exeHit = ex.under && wouldBranch && !noTest;
          if (exeHit) ind = exeAlerts(st, tgt, ind);
          // AD (branchAddrInvalid), on the same "the machine looked and
          // the bit said branch" pair: the whole BB is suppressed, so
          // neither the branch nor the bit change happens.  Beside EXE
          // under EXECUTE (p.52's example), as in the other arms.
          Bool adSupp = wouldBranch && !noTest && branchAddrInvalid(tgt);
          if (adSupp) ind = setBit(ind, ind_AD, 1);
          Bool takeBranch = wouldBranch && !noTest && !exeHit && !adSupp;
          // IF, p.32's BIT CHANGING -- the third of the three things a
          // protected branch target suppresses, and the one
          // execute()'s shared commit point cannot reach: "the entire
          // branch operation, including any counting, bit changing, or
          // index alteration, is suppressed."  BRANCH ON BIT issues its
          // st.writeWord HERE, before that point, so the decision has
          // to be made here too -- the same reason `storeViolates`
          // above sits in this arm rather than at the commit.
          //
          // AND THE INDICATOR IS SET HERE FOR THE SAME REASON.  The
          // commit point signals IF on `next != fallthrough`; suppress
          // the branch and that test is false, so it would never fire.
          // Setting it here keeps "the indicator sets whatever the mask
          // says" true (p.45, and TEST 8C case 3's own error text).
          Bool ifSuppress = takeBranch && maskedOn(st, ind_IF)
                            && ifViolates(st, tgt[18:1]);
          if (takeBranch) ind = ifSignal(st, tgt[18:1], ind);
          if (takeBranch && !ifSuppress) begin
            next = tgt;
            branched = True;
          end
          // NOT gated on noTest, and the omission is the point: clause
          // 1's DS actuation is inside this block, and storeViolates --
          // noTest's own first term -- already stops the write.
          // `!exeHit` is the EXE half of "all associated operations are
          // not performed": the bit change does NOT hang off
          // takeBranch (a BB1 sets its bit whether or not it branches),
          // so suppressing it needs its own term.  A subject BB whose
          // condition is NOT met is not suppressed at all and still
          // changes its bit, which is why this is `exeHit` and not
          // `ex.under`.
          if (changes && !ifSuppress && !exeHit && !adSupp) begin
            Bit#(1) nb = case (mod)
                           2'b01: 1'b0;      // set to zero
                           2'b10: ~tested;   // invert (negate)
                           2'b11: 1'b1;      // set to one
                           default: tested;
                         endcase;
            if (bw == 11) begin
              // BB changing an INDICATOR-register bit (p.41: positions
              // 20-63). Fold the modified bit into `ind` (the shape
              // from when writeWord(11) was a no-op, before 2026-11-16)
              // -- the Word64 the shared tail writes once
              // via setIndicatorBits -- instead. prefetch[0] read back
              // the indicator value (lookupSpecial(11)=indicators), so
              // it equals `ind` here; bits 0-19 are read-only, left as
              // is. Unblocks jb_af1c F202G's BB1,$AH before its KRs.
              if (baBit(ba) >= 20)
                ind = insertFieldBits(ind, baBit(ba), 1, zeroExtend(nb));
            end else
              if (storeViolates) ind = setBit(ind, ind_DS, 1);
              else st.writeWord(bw, insertFieldBits(prefetch[0], baBit(ba), 1,
                                               zeroExtend(nb)));
          end
        end else
          needsRead = tagged Valid bw;
      end
      tagged Unimplemented: ind = setOpInvalid(ind);
      tagged Invalid:       ind = setOpInvalid(ind);

    endcase

    if (needsRead matches tagged Invalid) begin
      // IF, p.32 class 2, in ONE place for every branch arm in this
      // function: "the branch address of all successful branch
      // operations".  `next` differs from `fallthrough` exactly when a
      // branch was taken, which is what "successful" means here, so
      // this catches BranchInd, BitBranch, the unconditional branches,
      // count-and-branch and SIC's fused branch uniformly rather than
      // repeating the rule in each arm.
      //
      // ONE CASE IT CANNOT SEE, stated rather than left to be found: a
      // branch whose target IS its own fall-through address is
      // indistinguishable from not branching.  Such a branch is a
      // no-op in every other respect too, so the only loss is the
      // alarm it would raise -- and its target is the next instruction,
      // which p.32 class 1 will monitor once class 1 exists.
      // (Since A7 part 2, 2026-11-28, `branched` below does tell such a
      // branch from a fall-through, for the instruction unit's timing and
      // restart.  This test is deliberately left on the address: moving
      // it would change which programs raise IF, a behaviour change that
      // has no deck and is not part of a timing step.)
      if (next != fallthrough) begin
        if (ifViolatesAfter(st, next[18:1], enAfter)) ind = setBit(ind, ind_IF, 1);
        // p.32, THE BRANCH-SUPPRESSION CLAUSE: "If the branch address
        // of a successful branch operation is such that control would
        // pass into a protected area, the entire branch operation,
        // INCLUDING ANY COUNTING, BIT CHANGING, OR INDEX ALTERATION,
        // is suppressed."  That enumeration is the specification, and
        // the sentence after it -- "The address boundaries are ignored
        // if the mask bit is zero" -- is what gates it on the mask.
        // (The deck settles that the INDICATOR still sets with the
        // mask at zero; see ifSignal's note.)
        //
        // WHAT IS SUPPRESSED HERE, and what is not, said plainly.
        // Suppressed: the branch itself, and the INDEX ALTERATION --
        // both the shared deferred index write (count-and-branch's
        // count and refill) and VflInt's progressive update.  NOT yet
        // suppressed: BIT CHANGING, because BRANCH ON BIT issues its
        // st.writeWord inside its own arm, before this point.  DS
        // already has that shape solved one arm over (`storeViolates`
        // in the BitBranch case), and doing the same for IF needs the
        // branch-target test moved into that arm.  Stated rather than
        // left as a silent third of the sentence.
        if (maskedOn(st, ind_IF) && ifViolatesAfter(st, next[18:1], enAfter)) begin
          next = fallthrough;
          branched = False;
          doIdxWrite = False;
          vflPending = tagged Invalid;
        end
      end
      if (doIdxWrite) st.writeIndex(idxWriteReg, idxWriteVal);
      // The OP locator's report (see `indEntry` at the top of this
      // function).  Bit 48 is IBM indicator 15, OP: setBit shifts by
      // 63 - n.  Rising edge only -- see the note above.
      if (ind[48] == 1 && indEntry[48] == 0)
        $display("StretchCore: OP SET by the instruction at half-word %0d", pc);
      st.setIndicatorBits(ind);
      return tagged Complete ExecDone{ next: next, idxWrite: vflPending,
                                       ioStart: ioStart, xmitStart: xmitStart,
                                       xmitTiming: xmitTiming,
                                       tailWrite: tailWrite, branched: branched,
                                       rowStore: rowStore };
    end else begin
      // Bailed out partway through: the arm that set `needsRead` did
      // so before touching any of these, so returning the function-
      // ENTRY values here (not whatever partial computation produced)
      // is correct by construction -- see this function's own header
      // comment.
      // ... and the same holds for a box bail, which is why it rides
      // on needsRead (ExecDispatch's NeedBox has the argument).
      if (needsBox matches tagged Valid .rq)
        return tagged NeedBox rq;
      else
        return tagged NeedOperand validValue(needsRead);
    end
  endactionvalue;

// ---------------------------------------------------------------------
// The E-box as a single shared MODULE (idiomatic-Bluespec rewrite step
// 1, microarchitecture_plan.md §1c). `execute` above is the whole
// execute datapath as one function; BSV inlines functions, so calling
// it directly at StretchCore's four call sites is un-idiomatic (the
// "weird Verilog" the owner flagged). Wrapping it in a module
// instantiated once and calling its `exec` method is the mkFBox/mkMBox
// shape from Bluespec's Piccolo/Flute: the datapath lives in a
// singleton sub-module and the pipeline just calls its method. The four
// call sites are mutually-exclusive branches of step(), so they share
// this one instance's method port. (This step alone is behavior-neutral
// scaffolding; step 2 makes the FP/VFL datapath multi-cycle boxes.)
// (ExecDone and ExecDispatch are declared above execute(), which needs them.)

// Who dispatched the operation the E-box is holding: the instruction
// unit directly (an I-box-class instruction executing in preparation)
// or the look-ahead (the head level, removed into the arithmetic unit).
typedef enum { OwnerIbox, OwnerLA } ExecOwner deriving (Bits, Eq, FShow);

// Step 5c (plan §1c): the E-box as a request/busy/result box, the
// mkFBox shape. `start` runs the instruction; if it completes in the
// clock, the result comes back at once (Valid); if it needs an operand
// word from core storage, the box issues the read, holds the
// instruction (pending/prefetch/prefetchCount/owner -- the bail/resume
// state that used to live in StretchCore) and reports busy until
// `resume` -- called by the instruction unit once `canResume` -- has
// collected the word and re-run it, possibly bailing again for a
// second word. `exec` is the bare one-shot datapath, kept for the
// preparation arm's side-effect-free operand-address probe.
// The held instruction, as a named struct rather than a tuple: EXECUTE
// added a fifth field (the execution-operation context) and a Tuple5 of
// unlabelled positions was already the wrong shape at four.
typedef struct {
  HWordAddr    pc;         // THE EXECUTE'S pc while a subject is held
  InstrLen     len;        // ... and the EXECUTE'S length
  DecodedInstr di;         // the instruction actually being run
  Maybe#(HWordAddr) intIC;  // p.32's interruption-address exemption,
                             // and the interrupted IC (execute())
  ExSubject    ex;         // notSubject unless `di` is a subject instruction
  // THE INVARIANT, and resume() orders its dispatch on it: `exic` is
  // Valid IF AND ONLY IF `di` is an EXIC whose pseudo-instruction
  // counter has already been read.  It is cleared the moment the
  // subject replaces `di`, so a second-level EXIC starts with its own
  // Invalid and builds its own, and an EX that is the subject of an
  // EXIC is an ordinary EX with `exic` Invalid.
  Maybe#(ExicCtx) exic;
  Bit#(32)     t0;         // mkEBox's `clock` when start() took it
} HeldOp deriving (Bits, Eq, FShow);

interface EBox;
  method ActionValue#(Maybe#(ExecDone))
    start(HWordAddr pc, InstrLen len, DecodedInstr di,
          Vector#(NPrefetch, Word64) prefetch, Bit#(2) prefetchCount, ExecOwner owner,
          Maybe#(HWordAddr) intIC);
  method Bool busy();                 // holding an instruction that waits on a read
  method Bool busyFor(ExecOwner o);   // ... dispatched by o
  method Bool canResume();            // busy and the read has answered
                                      // (or an EXIC subject is ready to run,
                                      //  or the divide box has its result)
  // Clocks the held instruction has spent waiting on the divide box
  // since the request (0 if it is not waiting on it).  The instruction
  // unit reads this in the clock it calls resume() and takes it off
  // the E-box budget it then charges, so the box's time is INSIDE the
  // instruction's time rather than added to it.
  method Bit#(16) boxClocks();
  // THE DATA-DEPENDENT PART OF A FLOATING-POINT DIVIDE'S TIME, read in
  // the same clock as boxClocks (2026-11-17): Table 2's terms that
  // depend on the operands (pre-shifts, reduction loops, remainder
  // complement, D/'s remainder normalization), over and above
  // eboxClocks' zero-divisor floor.  The divide box computes it
  // (mkPAU's divide walk, StretchPAU.bsv); 0 for the VFL divide, whose
  // time is eboxClocks' fit.  SINCE 2026-11-26 (fidelity_plan.md A4 step
  // 3) also the floating-point class's Table 2 add terms -- pre-shift,
  // normalization, recomplement, forced zero -- for `*+`'s sum and the
  // plain adds, and `*+`'s Fig. 3.8.13 "accumulator exponent smaller"
  // path: mkPAU.fpExtra, behind StretchPAU.bsv's switches.  0 for every
  // other instruction.
  method Bit#(16) boxCharge();
  // THE SERIAL UNIT'S OWN TIME (fidelity_plan.md A3 (b), 2026-11-25),
  // read in the same clock as boxClocks: Valid when the held instruction
  // waits on mkSAU's adder for a STEPPED add (SauAddSteps), and then the
  // clocks the unit's passes took (mkSAU.ownClocks).  StretchCore charges
  // it in place of the eboxClocks row's byte term, and takes no box clocks
  // off for it.  Invalid for every other instruction.
  method Maybe#(Bit#(16)) boxOwnClocks();
  // THE LEVEL RELEASE (2026-11-19, plan §1c step 5f stage 2): True while
  // the held instruction is a look-ahead level's and is waiting on the FP
  // box (boxKind 4) and nothing else.  While it is, start() may be called
  // for an I-BOX instruction "beside" it: see start().
  method Bool fpBoxWaiting();
  // ... AND FOR EVERY BOX (2026-11-23): Valid boxKind while the held
  // instruction is a look-ahead level's waiting on a box and nothing else
  // (0 divider, 1 decimal adder, 2 converter, 3 VFL multiplier, 4 FP).
  // StretchCore decides which kinds release their level (its per-box
  // switches); start()'s beside contract is the same for all.
  method Maybe#(Bit#(3)) laBoxWaiting();
  // THE UNITS' TERMINATION (fidelity_plan.md A5 step 1, 2026-11-26; the
  // note at mkSAU's terminated()).  terminate() hands the clocks a
  // completed look-ahead instruction still owes to the unit that owns it:
  // mkPAU for a floating-point instruction, mkSAU for every other one
  // (VFL, connective, I/O, and the branch level's Blosk fig.10 time).
  // CHOSEN: which unit holds the time changes no clock while the head
  // waits on both (unitsTerminated); it says where the time will live
  // when the units overlap (ebox_roadmap.md step 8).
  method Action terminate(Bool fp, Bit#(16) n);
  method Action holdTerm();
  method Bool unitsTerminated();
  method Tuple3#(HWordAddr, InstrLen, DecodedInstr) pending();   // the held instruction
  // The completed instruction (Invalid while it is still held) and THE
  // CORE-STORAGE WORD AN EXIC's PSEUDO-IC STEP WROTE IN THIS CLOCK
  // (fidelity_plan.md A9 step 8: Table A-2's EXIC "N stores", one per
  // execution level), reported in the clock of the write so that the
  // instruction unit can hold it in a store level (StretchCore
  // `storeRowLevels`).  Invalid in every other clock.
  method ActionValue#(Tuple2#(Maybe#(ExecDone), Maybe#(WordAddr))) resume();
endinterface

module mkEBox #(StretchStorage st, StretchIO io) (EBox);
  // The held instruction: Invalid when nothing is in flight. prefetch/
  // prefetchCount are the operand words collected so far, so the next
  // run of execute() picks up with one more slot filled (execute()'s
  // header comment has the contract).
  // The flag rides in `held` with the instruction: resume() re-runs
  // execute() for the SAME instruction, so it must answer p.32's
  // interruption-address exemption the same way both times.
  //
  // "THE SAME INSTRUCTION" IS NO LONGER ALWAYS TRUE, and EXECUTE is
  // why.  When the held instruction is an EX, the word that arrives is
  // not an operand but a SUBJECT INSTRUCTION, and resume() REPLACES
  // `di` with it -- keeping `pc` and `len`, which stay the EXECUTE's so
  // that the instruction counter steps past the EXECUTE and nothing
  // else (p.49; execute()'s `fallthrough` comment has the sentence).
  Reg#(Maybe#(HeldOp)) held <- mkReg(tagged Invalid);
  Reg#(Vector#(NPrefetch, Word64)) prefetch      <- mkReg(replicate(0));
  Reg#(Bit#(2))            prefetchCount <- mkReg(0);
  Reg#(ExecOwner)          owner         <- mkReg(OwnerIbox);

  // THE ONE CLOCK EXECUTE INDIRECT AND COUNT COSTS THAT EXECUTE DOES
  // NOT, and it is forced by the machine model rather than chosen.
  // Printed p.50: "After the subject instruction has been fetched but
  // PRIOR TO ITS EXECUTION, the pseudo-instruction counter is stepped."
  // The step is a storage write; so is much of what a subject
  // instruction does; and an interface method may be called only ONCE
  // per rule, so the two cannot share a clock.  When resume() writes
  // the step it therefore installs the subject and stops, setting this
  // flag; canResume() then lets the instruction unit call resume()
  // again with no read outstanding, and that call runs the subject.
  //
  // THE FLAG IS STICKY, DELIBERATELY: if rl_exec_resume loses the next
  // clock to rl_recover or rl_io, the subject is still there to be run.
  // Nothing else in the machine can observe the extra clock -- `held`
  // stays Valid throughout, so ebox.busy() blocks the interruption arm
  // and the look-ahead arm, and canResume() blocks rl_prepare, exactly
  // as they are blocked while a read is outstanding.
  Reg#(Bool)               subjReady     <- mkReg(False);

  // THE PARALLEL ARITHMETIC UNIT (StretchPAU.bsv, mkPAU; fidelity_plan.md
  // A4, 2026-11-26), INSTANTIATED ONCE (the mkFBox/mkRISCV_MBox shape):
  // one module for what were the divide box (mkDivBox, 2026-11-15; boxKind
  // 0) and the floating-point box (mkFpBox, 2026-11-19; boxKind 4).  It is
  // the third thing a held instruction can be waiting for.  (The text below
  // is the divide box's, and holds for every class of both units.)
  // execute() returns NeedBox with a dividend and a divisor; start()
  // or resume() hands them to the box and holds the instruction
  // exactly as for a read; canResume() answers when the box has
  // finished; resume() takes the quotient and remainder and re-runs
  // execute() with them.
  //
  // `boxWait` SAYS WHICH HANDSHAKE THE HELD INSTRUCTION IS IN.  While
  // it is set there is no read outstanding (the operand word, if any,
  // was collected before execute() could ask for the box and is still
  // in `prefetch`), so resume() must NOT call st.readWordResp().
  //
  // THE RESULT IS GOOD FOR ONE RUN ONLY, deliberately.  If the re-run
  // bails again for a read (a progressive-index refill after the
  // divide) and comes back a third time, it gets `Invalid` and asks
  // the box again with whatever the operands then are -- which is
  // precisely what the combinational arm did on every run, so the
  // behaviour is unchanged in that corner too.
  PAU                      pau           <- mkPAU;
  // THE SERIAL ARITHMETIC UNIT (StretchSAU.bsv, mkSAU; fidelity_plan.md
  // A3, 2026-11-25), one module for what were the decimal adder
  // (mkDecBox, 2026-11-16), the radix converter (mkCvtBox, the same day)
  // and the VFL multiplier (mkVflBox, 2026-11-18).  `boxKind` (boxKindOf:
  // 0 the PAU's divider, 1 the SAU's adder, 2 its converter, 3 its
  // multiplier, 4 the PAU's floating-point class) says which the held
  // instruction is waiting on, and which view of the unit's answer it
  // takes.  It is meaningful only while `boxWait` is set.
  SAU                      sau           <- mkSAU;
  // The floating-point class (mkFpBox until 2026-11-26) is boxKind 4,
  // which is why boxKind is three bits wide.
  Reg#(Bit#(3))            boxKind       <- mkReg(0);
  Reg#(Bool)               boxWait       <- mkReg(False);
  Reg#(Bit#(32))           boxT0         <- mkReg(0);

  // A FREE-RUNNING CLOCK, for the one rule in the machine that is
  // stated in TIME: printed p.29's one-millisecond bound on a LOAD
  // VALUE EFFECTIVE chain.  1 ms is lveLimit clocks of this model's
  // 0.3 us (StretchMemory.bsv's clock).  Wrap-around is harmless: only
  // differences of it are taken.
  Reg#(Bit#(32))           clock         <- mkReg(0);
  Bit#(32)                 lveLimit      = 3334;   // 3334 x 0.3 us >= 1 ms

  rule rl_clock;
    clock <= clock + 1;
  endrule

  method ActionValue#(Maybe#(ExecDone))
      start(HWordAddr pc, InstrLen len, DecodedInstr di,
            Vector#(NPrefetch, Word64) pf, Bit#(2) cnt, ExecOwner o, Maybe#(HWordAddr) intIC);
    // A freshly dispatched instruction is never itself a subject: the
    // instruction unit only ever hands over instructions of the main
    // program.  An EX dispatched here bails immediately for its subject
    // word and becomes the held instruction; resume() takes it from
    // there.
    // >>> BESIDE A HELD FP-BOX INSTRUCTION, 2026-11-19 (ANY BOX SINCE
    // 2026-11-23). <<<  The core calls start() while `held` is occupied
    // only for an I-box instruction, and only while laBoxWaiting() names a
    // box that releases its level (StretchCore's boxReleases, rl_prepare).  That instruction runs if it COMPLETES at once; if it
    // would bail (a read, a box) it is REFUSED -- nothing is asked,
    // nothing is held, `held` is untouched -- and returns Invalid, which
    // the caller knows from having seen laBoxWaiting() first.  execute()
    // commits nothing on a bail, so a refused run has no effect.
    Bool beside = isValid(held);
    if (!beside && isExecuteOp(di)) st.execOpBegin;
    let r <- execute(st, io, pc, len, di, pf, cnt, intIC, notSubject,
                     tagged Invalid);
    case (r) matches
      tagged NeedOperand .a &&& beside: return tagged Invalid;
      tagged NeedBox .* &&& beside: return tagged Invalid;
      tagged NeedOperand .a: begin
        if (identifiedOperand(di)) st.readWordReqId(a); else st.readWordReq(a);
        held <= tagged Valid HeldOp{pc: pc, len: len, di: di,
                                    intIC: intIC, ex: notSubject,
                                    exic: tagged Invalid, t0: clock};
        prefetch <= pf;
        prefetchCount <= cnt;
        owner <= o;
        return tagged Invalid;
      end
      tagged NeedBox .rq: begin
        // The look-ahead supplied the operand (or it was immediate),
        // so the first thing this instruction waits for is the box.
        case (rq) matches
          tagged BoxDiv .d: pau.request(tagged PauDiv d);
          tagged BoxDec .d: sau.request(tagged SauAdd d);
          tagged BoxCvt .d: sau.request(tagged SauCvt d);
          tagged BoxVfl .d: sau.request(tagged SauMul d);
          tagged BoxFp  .d: pau.request(tagged PauFp d);
        endcase
        boxKind <= boxKindOf(rq);
        boxWait <= True;
        boxT0   <= clock;
        held <= tagged Valid HeldOp{pc: pc, len: len, di: di,
                                    intIC: intIC, ex: notSubject,
                                    exic: tagged Invalid, t0: clock};
        prefetch <= pf;
        prefetchCount <= cnt;
        owner <= o;
        return tagged Invalid;
      end
      tagged Complete .d: return tagged Valid d;
    endcase
  endmethod

  method Bool busy() = isValid(held);
  method Bool busyFor(ExecOwner o) = isValid(held) && owner == o;
  // `subjReady` is the EXIC step's own clock: see its declaration.  It
  // is an alternative to the read handshake, not an addition to it --
  // when it is set there is no outstanding read, because the subject
  // word was consumed on the clock the step was written.
  // ... and `boxWait` is a third alternative, likewise exclusive of the
  // read: see its declaration.
  method Bool canResume() = isValid(held)
                            && (subjReady
                                || (boxWait ? ((boxKind == 1 || boxKind == 2 || boxKind == 3) ? sau.responseReady()
                                                                                              : pau.responseReady())
                                            : st.responseReady()));
  method Bit#(16) boxClocks() = boxWait ? truncate(clock - boxT0) : 0;
  method Bool fpBoxWaiting() = isValid(held) && boxWait && boxKind == 4 && owner == OwnerLA;
  method Maybe#(Bit#(3)) laBoxWaiting() = (isValid(held) && boxWait && owner == OwnerLA)
                                          ? tagged Valid boxKind : tagged Invalid;
  method Bit#(16) boxCharge() = (boxWait && boxKind == 0 && pau.responseReady())
                                ? pauDivRsp(pau.response()).fpExtra
                                : (boxWait && boxKind == 4 && pau.responseReady())
                                  ? pau.fpExtra() : 0;
  method Maybe#(Bit#(16)) boxOwnClocks() = (boxWait && (boxKind == 1 || boxKind == 2) && sau.responseReady())
                                           ? sau.ownClocks() : tagged Invalid;
  method Tuple3#(HWordAddr, InstrLen, DecodedInstr) pending();
    let h = validValue(held);
    // `pc` and `len` are the EXECUTE's while a subject is held, which
    // is exactly what StretchCore's commitNext must see (p.49).  `di`
    // is the instruction actually in flight, which is what the timing
    // budget should be charged against.
    return tuple3(h.pc, h.len, h.di);
  endmethod

  // RESUME HAS FIVE SHAPES NOW, and they are ordered on HeldOp's
  // invariant (`exic` Valid iff `di` is a mid-flight EXIC):
  //
  //   1. `subjReady`        -- no word to collect; an EXIC's subject
  //                            was installed and its pseudo-IC stepped
  //                            on the previous clock.  Run it.
  //   2. `h.exic` Valid     -- the word is an EXIC's SUBJECT.  Decode
  //                            it, STEP THE PSEUDO-IC, install, defer.
  //   3. an EXECUTE held    -- the word is an EX's SUBJECT (the swap
  //                            EX brought in).
  //   4. an EXIC held with  -- the word is the PSEUDO-IC itself; hand
  //      no context yet        it back to the arm in prefetch[0].
  //   5. anything else      -- the word is an ORDINARY OPERAND.
  //
  // ONE execute() CALL SITE, unchanged and non-negotiable: BSV inlines
  // functions, so a second call is a second instantiation of the whole
  // datapath and a second st.writeWord writer in one rule.  For the
  // same reason the step's write and execute()'s own writes are put in
  // the two arms of ONE if/else below, where bsc can see they are
  // exclusive, rather than left to be proved so by analysis.
  method ActionValue#(Tuple2#(Maybe#(ExecDone), Maybe#(WordAddr))) resume();
    let h = validValue(held);

    // By default the arrived word is an OPERAND: re-run the same held
    // instruction with one more prefetch slot filled.  This is what
    // every instruction but an execution operation does.
    DecodedInstr       rdi  = h.di;
    ExSubject          rex  = h.ex;
    Maybe#(ExicCtx)    rexic = h.exic;
    Vector#(NPrefetch, Word64) rpf  = prefetch;
    Bit#(2)            rcnt = prefetchCount;
    // AND THESE TWO ARE NEVER REASSIGNED, which is the point of naming
    // them.  Even when `rdi` below becomes the subject instruction,
    // `rpc`/`rlen` stay the EXECUTE's -- printed p.49: the instruction
    // counter "is never stepped during the execution of any subject
    // instruction even if the subject instruction is again one of the
    // execution instructions."  Assigning the subject's own location
    // here is the one-line bug that makes an execution operation
    // relinquish control, which is what routine 1262 TEST 1A (EX) and
    // TEST 2A (EXIC) are named for; the model programs' "WRONG" traps
    // exist to catch exactly that.
    HWordAddr          rpc  = h.pc;
    InstrLen           rlen = h.len;
    // `defer` = hold for another clock instead of running execute();
    // `more` = ... because a further word has been asked for.
    Bool               defer    = False;
    Bool               more     = False;
    WordAddr           moreAddr = 0;
    // The pseudo-IC step, as data rather than as an Action -- see the
    // header note on the single writeWord site.
    Maybe#(Tuple2#(WordAddr, Word64)) stepWrite = tagged Invalid;

    // SHAPE 0, 2026-11-15: THE DIVIDE BOX HAS ANSWERED.  No word
    // arrived and none is outstanding; the held instruction is re-run
    // exactly as it stands -- same `di`, same `ex`, same prefetch --
    // with the quotient and remainder.  It comes FIRST and bypasses
    // every `h.di`-keyed shape below: those interpret an arriving
    // storage word, and here there is none.  (It cannot coincide with
    // `subjReady`: that is set only on the clock an EXIC's subject is
    // installed, and the subject has not run yet, so it has not asked
    // for the box.)
    Maybe#(BoxRsp)     rbox = tagged Invalid;

    Bool badWord = False;   // the arriving word was uncorrectable, and identified (IJ)

    if (boxWait) begin
      rbox = tagged Valid (boxKind == 1 ? tagged RspDec sauDecRsp(sau.response())
                         : boxKind == 2 ? tagged RspCvt sauCvtRsp(sau.response())
                         : boxKind == 3 ? tagged RspVfl sauVflRsp(sau.response())
                         : boxKind == 4 ? tagged RspFp pauFpRsp(pau.response())
                                        : tagged RspDiv pauDivRsp(pau.response()));
      // `boxWait` is cleared below, in the arms of the dispatch that do
      // not ask for a box again -- ONE write per arm.  Clearing it here
      // and setting it again in the NeedBox arm was two writes bsc
      // could no longer prove exclusive once there were two boxes: a
      // decimal answer leaves divOf(rbox) Invalid, so a divide request
      // looked reachable on the same run.
    end else if (subjReady) begin
      // SHAPE 1.  Nothing arrived and nothing is outstanding: `held`
      // already IS the subject, with an empty prefetch, and the step
      // was written last clock.  Fall straight through to execute().
      subjReady <= False;
    end else begin
      badWord = st.operandBad() && identifiedOperand(h.di);
      Word64 v <- st.readWordResp();
      Vector#(NPrefetch, Word64) pf = prefetch;
      pf[prefetchCount] = v;
      Bit#(2) cnt = prefetchCount + 1;
      rpf = pf;
      rcnt = cnt;

      if (h.exic matches tagged Valid .c) begin
        // SHAPE 2.  THE SUBJECT OF AN EXECUTE INDIRECT AND COUNT has
        // arrived (or, when c.haveW0, its second storage word).  `v` is
        // used directly and `pf` is ignored: prefetch[0] still holds the
        // pseudo-IC word, which the EXIC arm reads on every call.
        Word64     w0  = c.haveW0 ? c.w0 : v;
        HalfWord32 hw0 = (c.sa[0] == 0) ? w0[63:32] : w0[31:0];
        InstrLen   slen = instrLen(hw0);
        if (slen == Full && c.sa[0] == 1 && !c.haveW0) begin
          // A FULL-LENGTH SUBJECT STARTING IN A RIGHT HALF-WORD
          // straddles two storage words and needs a second read before
          // it can be decoded at all -- and therefore before its LENGTH
          // can size the step.  (EX met this first; 1262 TEST 1CC's
          // I62B6 is the shape.)
          defer = True; more = True; moreAddr = c.sa[18:1] + 1;
          rexic = tagged Valid ExicCtx{ psAddr: c.psAddr, psWord: c.psWord,
                                        sa: c.sa, haveW0: True, w0: v };
        end else begin
          Maybe#(HalfWord32) hw1 =
            (slen == Half) ? tagged Invalid
                           : tagged Valid ((c.sa[0] == 0) ? w0[31:0] : v[63:32]);
          rdi = decode(hw0, hw1);
          // p.32 class 1 for the subject's location, OR-ed into what
          // earlier levels found -- identical to EX's, and for EXIC the
          // `a >= 32` guard inside ifViolates is p.32's OWN wording
          // rather than a different rule that agrees numerically:
          // "Address monitoring for Instruction Fetch includes: ... 3.
          // The location of the subject instruction of the EXECUTE and
          // EXECUTE INDIRECT AND COUNT operations WHEN THIS LOCATION IS
          // IN MAIN STORAGE."  Addresses 0-31 are the special and index
          // registers, not main storage.  (For EXIC the guard is in any
          // case unreachable: the arm has already raised AD and
          // no-opped anything below 32.  EX needs a different argument
          // for the same guard and its arm gives one.)
          rex = ExSubject { under: True,
                            ifSig: h.ex.ifSig || ifViolates(st, c.sa[18:1]),
                            lveTimedOut: False, lveDf: False };
          // The subject starts with an EMPTY prefetch: the words
          // collected so far were the pseudo-IC and the subject-
          // instruction fetch, not the subject's operand.
          rpf = replicate(0);
          rcnt = 0;
          // The level is over: a second-level EXIC builds its own
          // context from its own arm (HeldOp's invariant).
          rexic = tagged Invalid;

          // THE STEP.  Printed p.50, read first-hand at 300 dpi: "After
          // the subject instruction has been fetched but prior to its
          // execution, the pseudo-instruction counter is stepped.  If
          // the subject instruction is half-length, the pseudo-
          // instruction counter is stepped ONCE; if full-length,
          // TWICE."  One step is one HALF-WORD, i.e. +1 in bits 0-18 --
          // which is +32 in an index word's 24-bit value field, because
          // bit 18 carries weight 2^5 there.  That is why routine 1262
          // TEST 2B's four half-length classes check the stepped
          // counter with "V+I,$X2,0.32" and its FULL WD VFL class
          // checks it with "V+I,$X2,1.0".
          //
          // BITS 19-63 ARE PRESERVED, which is why psWord is carried:
          // the manual gives bits 0-18 to the counter and says nothing
          // about the rest, and the deck's own pseudo-IC I62PSI is
          // written "LX,$X0,0" -- an INDEX WORD, whose count and refill
          // fields live down there.
          //
          // p.50 again, on levels: "When EXECUTE INDIRECT AND COUNT is
          // a subject instruction in a multi-leveled execution
          // operation, EACH pseudo-instruction counter involved is
          // appropriately stepped between the fetching and executing of
          // its corresponding subject instruction."  That falls out:
          // each level runs this branch once, with its own ctx.
          HWordAddr step = (slen == Half) ? 1 : 2;
          stepWrite = tagged Valid tuple2(c.psAddr,
                                          { c.sa + step, c.psWord[44:0] });
          defer = True;          // ... and the write costs this clock
          if (!badWord) subjReady <= True;     // ... so the subject runs on the next
        end
      end else if (exSubjectAddr(st, h.di) matches tagged Valid .sa) begin
        // SHAPE 3.  THE EX SUBJECT SWAP, Reference Manual printed p.49:
        // "If an execution operation specifies an execution instruction
        // as its subject instruction, the subject instruction of the
        // second-level execution operation is obtained.  If this, in
        // turn, is still another execution instruction, the procedure is
        // carried to succeeding levels until an instruction that is not
        // an execution instruction is obtained."  That is a loop, not a
        // recursion, and this is the loop: the held instruction is
        // replaced, one level per clock, until it is not an EXECUTE.
        // Depth is therefore unbounded in the model, but not the time:
        // USA ends the chain after one millisecond (`stop`, below; built
        // 2026-12-24, fidelity_plan.md A13).
        //
        // hw0 ALWAYS COMES FROM SLOT 0, never from the word that just
        // arrived: on the second visit below, `v` is the subject's SECOND
        // half-word and pf[0] is still the first.
        HalfWord32 hw0 = (sa[0] == 0) ? pf[0][63:32] : pf[0][31:0];
        InstrLen slen = instrLen(hw0);
        if (slen == Full && sa[0] == 1 && cnt < 2) begin
          // A FULL-LENGTH SUBJECT STARTING IN A RIGHT HALF-WORD straddles
          // two storage words, so it needs a second read.  Not a corner
          // case invented here: routine 1262 TEST 1CC's I62B6 is
          // "BB,$X0+.01,I6238", a full word, at 024205.40 -- and the EX
          // that names it prints octal pair 52, bit 18 = 1.
          defer = True; more = True; moreAddr = sa[18:1] + 1;
        end else begin
          Maybe#(HalfWord32) hw1 =
            (slen == Half) ? tagged Invalid
                           : tagged Valid ((sa[0] == 0) ? pf[0][31:0] : pf[1][63:32]);
          rdi  = decode(hw0, hw1);
          // p.32 class 1 for THIS level's subject location, OR-ed into
          // whatever earlier levels found -- never overwritten, because an
          // intermediate EXECUTE's own subject location is monitored just
          // as much as the last one's and its indicator word was thrown
          // away when it bailed.  ifViolates carries p.50's below-32
          // carve-out; execute()'s own comment says why that is the right
          // predicate and not the same rule.
          rex  = ExSubject { under: True,
                             ifSig: h.ex.ifSig || ifViolates(st, sa[18:1]),
                             lveTimedOut: False, lveDf: False };
          // The subject starts with an EMPTY prefetch: the words collected
          // so far were the subject-instruction fetch, not its operand.
          rpf  = replicate(0);
          rcnt = 0;
        end
      end else if (h.di matches tagged DirIndex .dx &&& dx.code == dixop_LVE
                   // a level DF stops (p.33) goes no further: the arm ends it
                   &&& !dfSuppresses(st, lveLevel(st, dx))
                   &&& lveChainTarget(st, dx, pf[0]) matches tagged Valid .nea)
      begin
        // LVE CHAIN.  Printed p.29: the operation "which extends the
        // indirect addressing to another level, is always executed" --
        // the half-word just read is itself an LVE, so its effective
        // address is formed and the half-word THERE is read, until it
        // is not an LVE; "the index register in which the final
        // effective address is to be stored is specified by the index
        // field J of the original LOAD VALUE EFFECTIVE instruction.
        // The fields J of all subsequent instructions encountered in
        // the operation are ignored."  So the held instruction becomes
        // an LVE of the new address with the ORIGINAL J and no index
        // (the index was spent forming `nea`), and reads again: one
        // level per read, the same loop shape as the EX swap above.
        //
        // AND IT ENDS IN TIME.  p.29: chains can "form a loop. As a
        // result, the computer cannot finish its operation and no
        // interruption is accepted. ... the LOAD VALUE EFFECTIVE
        // operation will be terminated, if still active, after one
        // millisecond".  `held` stays Valid throughout, so busy()
        // blocks the interruption arm exactly as p.29 says.  Once
        // lveLimit clocks have passed since start(), execute() runs
        // with lveTimedOut and the LVE arm stores and turns on USA.
        // MCP DEPENDS ON THE CHAIN: printed p.159 line 8 is
        // "LVE,0,K IOD RN-.32", whose target, printed p.177 line 15,
        // is itself an LVE -- its address filled from the IOD by
        // p.177 line 11's SVA -- and p.177 lines 17-18 clear USA and
        // AD after it whatever the chain did.
        if (clock - h.t0 >= lveLimit)
          rex = ExSubject { under: h.ex.under, ifSig: h.ex.ifSig,
                            lveTimedOut: True, lveDf: h.ex.lveDf };
        else begin
          rex  = ExSubject { under: h.ex.under, ifSig: h.ex.ifSig, lveTimedOut: False,
                             lveDf: h.ex.lveDf || protViolates(st, lveLevel(st, dx)) };
          rdi  = tagged DirIndex DixInstr{ addr: nea[23:5], j: dx.j,
                                           code: dixop_LVE, idx: 0 };
          rpf  = replicate(0);
          rcnt = 0;
          defer = True; more = True; moreAddr = nea[23:6];
        end
      end else if (exicPsicAddr(st, h.di) matches tagged Valid .pw) begin
        // SHAPE 4.  THE PSEUDO-INSTRUCTION COUNTER has arrived, for an
        // EXIC that has not got one yet (HeldOp's invariant).  Record
        // what the step will need, and let the EXIC arm re-run with the
        // word in prefetch[0]: it checks "32.00 and greater" and asks
        // for the subject fetch, or raises AD and finishes.
        rexic = tagged Valid ExicCtx{ psAddr: pw, psWord: v, sa: v[63:45],
                                      haveW0: False, w0: 0 };
      end
      // SHAPE 5 -- an ordinary operand -- is the defaults, untouched.
    end

    // >>> AN EXECUTION OPERATION SUPPRESSED BEFORE ITS SUBJECT RUNS,
    // 2026-12-24 (fidelity_plan.md A13). <<<  Asked only where a subject
    // has just been installed (shapes 1 and 3) or an EXIC is about to ask
    // for one (shape 4): never on a clock that owes a pseudo-IC its step
    // (`defer`).  The operation ends with its indicator, the
    // instruction counter stepped past it, and every pseudo-IC already
    // stepped left so (Ref. Manual printed p.52 item 3 and p.53 item 2b,
    // PDF 55-56).
    //   USA  printed p.45 item 17 (PDF 48): an EXECUTE or EXECUTE
    //        INDIRECT AND COUNT "has been in progress for longer than one
    //        millisecond ... The operation is terminated wherever it may
    //        be and the program proceeds."  Only while the chain is still
    //        looking for a subject: a subject that is not an execution
    //        operation runs.
    //   IF   printed p.53 examples 2 and 4 (PDF 56): "A protected effective
    //        subject instruction address of EXECUTE INDIRECT AND COUNT
    //        will cause the actuation of indicator IF and the suppression
    //        of the instruction except for the stepping of the pseudo-
    //        instruction counter that has already been stepped", when the
    //        IF mask bit is one (printed p.45 item 21, p.51).  With the
    //        mask zero IF comes on and the subject runs (execute()).
    //   IJ   the arriving word was uncorrectable (identifiedOperand; Ref.
    //        Manual printed p.44 item 2, PDF 47): the whole instruction is
    //        a NO OPERATION, an EXIC's counter not stepped (its subject
    //        never arrived).
    Word64 stop = 0;
    if (badWord) stop = setBit(stop, ind_IJ, 1);
    else if (!defer && !boxWait) begin
      if (rex.ifSig && maskedOn(st, ind_IF)) stop = setBit(stop, ind_IF, 1);
      if (isExecuteOp(rdi) && clock - h.t0 >= lveLimit) stop = setBit(stop, ind_USA, 1);
    end

    if (stop != 0) begin
      // An earlier level's alarm with the mask zero, or the execution
      // operation's own location's, which execute() would have raised.
      if (rex.ifSig || (!isValid(h.intIC) && ifViolatesAfter(st, rpc[18:1], st.irqEnabled())))
        stop = setBit(stop, ind_IF, 1);
      st.setIndicatorBits(st.readIndicators() | stop);
      held <= tagged Invalid;
      return tuple2(tagged Valid ExecDone{ next: rpc + ((rlen == Full) ? 2 : 1),
                                           idxWrite: tagged Invalid, ioStart: tagged Invalid,
                                           xmitStart: tagged Invalid, xmitTiming: tagged Invalid,
                                           tailWrite: tagged Invalid, branched: False,
                                           rowStore: tagged Invalid }, tagged Invalid);
    end else if (defer) begin
      if (stepWrite matches tagged Valid .t) st.writeWord(tpl_1(t), tpl_2(t));
      if (more) st.readWordReqId(moreAddr);   // a subject's second word, or an LVE level
      held <= tagged Valid HeldOp{pc: rpc, len: rlen, di: rdi,
                                  intIC: h.intIC, ex: rex, exic: rexic,
                                  t0: h.t0};
      prefetch <= rpf;
      prefetchCount <= rcnt;
      return tuple2(tagged Invalid, isValid(stepWrite) ? tagged Valid tpl_1(validValue(stepWrite)) : tagged Invalid);
    end else begin
      let r <- execute(st, io, rpc, rlen, rdi, rpf, rcnt, h.intIC, rex, rbox);
      case (r) matches
      tagged NeedBox .rq: begin
        // The operand word has just arrived (or a subject has just
        // been installed) and the instruction now needs the divider:
        // read first, then the box.  The word stays in `prefetch`.
        case (rq) matches
          tagged BoxDiv .d: pau.request(tagged PauDiv d);
          tagged BoxDec .d: sau.request(tagged SauAdd d);
          tagged BoxCvt .d: sau.request(tagged SauCvt d);
          tagged BoxVfl .d: sau.request(tagged SauMul d);
          tagged BoxFp  .d: pau.request(tagged PauFp d);
        endcase
        boxKind <= boxKindOf(rq);
        boxWait <= True;
        boxT0   <= clock;
        held <= tagged Valid HeldOp{pc: rpc, len: rlen, di: rdi,
                                    intIC: h.intIC, ex: rex,
                                    exic: rexic, t0: h.t0};
        prefetch <= rpf;
        prefetchCount <= rcnt;
        return tuple2(tagged Invalid, tagged Invalid);
      end
      tagged NeedOperand .a: begin
        if (identifiedOperand(rdi)) st.readWordReqId(a); else st.readWordReq(a);
        boxWait <= False;
        // Rewritten rather than left alone: on a subject swap `rdi` and
        // `rex` are new, and on an ordinary operand arrival they are
        // exactly what was already there.
        held <= tagged Valid HeldOp{pc: rpc, len: rlen, di: rdi,
                                    intIC: h.intIC, ex: rex,
                                    exic: rexic, t0: h.t0};
        prefetch <= rpf;
        prefetchCount <= rcnt;
        return tuple2(tagged Invalid, tagged Invalid);
      end
      tagged Complete .d: begin
        held <= tagged Invalid;
        boxWait <= False;
        return tuple2(tagged Valid d, tagged Invalid);
      end
      endcase
    end
  endmethod

  method Action terminate(Bool fp, Bit#(16) n);
    if (fp) pau.terminate(n); else sau.terminate(n);
  endmethod
  method Action holdTerm();
    pau.holdTerm();
    sau.holdTerm();
  endmethod
  method Bool unitsTerminated() = pau.terminated() && sau.terminated();

endmodule

endpackage
