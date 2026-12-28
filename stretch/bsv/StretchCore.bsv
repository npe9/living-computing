// StretchCore.bsv
//
// Top-level IBM 7030 core: the instruction unit with its 1Y/2Y
// buffers, the four-level look-ahead, and the E-box (StretchExecute's
// mkEBox), as per-clock rules gated by the harness's `step()` clock
// enable. See docs/microarchitecture_plan.md for the staged plan this
// implements and bsv/README.md for the model's scope.

package StretchCore;

import Vector::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchMemory::*;   // installed(): the address-invalid bound
                            // (rl_xmit used it; its body is mkXmitBox now)
import StretchIO::*;
import ConfigReg::*;
import StretchDiskSource::*;  // DiskIndex / ArcAddr / arcWords, for the
                               // disk arms of rl_io
import StretchTapeSource::*;  // TapeWords/TapeIndex and the TapeSource
                              // interface the tape transfer now goes
                              // through; imported names are not
                              // re-exported by StretchIO, so this is
                              // needed even though StretchIO uses them
import StretchDecode::*;
import StretchExecute::*;
import StretchIBox::*;       // mkInstrBuffers, classification, iboxHazard
import StretchLookAhead::*;  // mkLookAhead
import StretchLaParts::*;    // laParts: Table A-2's levels of an instruction
import StretchTiming::*;     // iboxCycles/eboxClocks/budgetClocks
import StretchXmitTiming::*; // xmitFirstBudget: a transmit's time, by destination
import StretchBranchTiming::*; // branchBudget: CB and index-indicator branches (A7 part 2)
import StretchStoreTiming::*;  // xoverStoreClocks: a crossing store's second LAAR period (A6)
import StretchIBoxStages::*;   // A8 (a): the I-box's register stages as modules
import StretchModifyTiming::*; // A8 (b): modifyClocks, the MOD sequencer's cycle
import StretchRecovery::*;     // A9 (a): recovery by levels

interface StretchCore;
  // step() advances the core exactly one clock: every rule in
  // mkStretchCore is gated on the pulse it sends, so nothing moves while
  // the harness is loading storage or reading results. halted() is True
  // once an instruction has branched to its own address (the "BEW, $"
  // halt idiom, C22-6531 p.14 -- "$" is the location counter, so this
  // targets the instruction itself) and stays so until setPC. Runners
  // that assemble and load real STRAP programs poll it to stop instead
  // of using a fixed step count -- see stretch/tests/gen_tb.py, whose
  // run rule is `(!core.halted()) stepCount++` with the run latch up,
  // so the
  // step count at halt is the program's clock count on this model.
  //
  // What one clock does is the per-arm story in the rules below. Two
  // instruction kinds span several clocks in ways worth naming here:
  //
  // A progressive-indexing VFL instruction (Reference Manual p.21)
  // takes TWO clocks to complete -- the manual's own words: "An
  // operation in which progressive indexing is specified is executed in
  // two parts." The first does everything except the index-register
  // write-back and does NOT advance the PC; the second (with no new
  // instruction fetched, rl_idx_write) performs just that write and
  // then advances the PC.
  //
  // An RD or W input-output instruction (Reference Manual "IBM 7619
  // Exchange", pp.104-127) similarly takes MULTIPLE clocks: the first
  // fetches the control word, starts the transfer, and DOES advance the
  // PC (matching the manual: "the computer then proceeds to the
  // execution of the next instruction"), but every subsequent clock
  // moves exactly one more word of the block and fetches nothing new
  // until the whole block has moved -- see rl_io below and
  // StretchIO.bsv's file header for why this makes the transfer
  // synchronous from the program's point of view (no genuine CPU/IO
  // overlap) even though the real hardware overlaps them. Neither
  // mechanism can halt (a taken branch is the only way next==pc, and
  // neither progressive indexing nor an I/O transfer branches).
  // >>> THE MACHINE'S RUN LATCH, NOT A PER-CLOCK POKE FROM THE HARNESS.
  // <<<  `start` raises it, `stop` drops it, and every rule below is
  // gated on it AND on not having halted.  Reference Manual printed
  // p.34 -- "The timer runs whenever the machine is operating" -- is a
  // description of exactly this latch, which is why the oscillator
  // pulse is generated under the same gate.
  method Action start();
  method Action stop();
  method Bool   halted();    // the last clock's instruction branched to itself
  // HALTED AND NOTHING CAN WAKE IT.  A BEW,$ with the interruption
  // system enabled is a WAIT, not a stop: an I/O transfer in flight,
  // a control word holding status the exchange will report (printed
  // p.118), or an interruption being taken will move the counter.
  // MCP waits exactly this way (printed p.198 line 47, p.269 line 30).
  // halted() stays the old predicate for every program that ends in
  // BEW,$ and means it; a harness that has to run an operating system
  // stops on idle() instead.
  method Bool   idle();
  method HWordAddr getPC();
  method Action setPC(HWordAddr a);
  // Press INITIAL PROGRAM LOAD and let a unit raise a channel signal:
  // Reference Manual printed p.126.  See the method body.
  method Action iplStart();
  method Action iplKey();                     // the key; the unit's channel signal follows
  // THE 7101 MAINTENANCE CONSOLE'S HOOKS (R23-9713 pp.23-27; the note
  // above yz in mkStretchCore).  Driven by StretchMaintConsole.bsv.
  method Action programHalt(Bool on);        // D26 sets, D24 resets the trigger
  method Action singleOperation();           // B26: one instruction past it
  method Bool   haltStatus();                // stopped under it, nothing in flight
  method Action panelWord(Maybe#(Word64) w); // F56: 1Y/2Y take the panel keys
  method Action enterInstruction(Word64 w);  // A26: 1Y for the counter's word
  method Action disableLookahead(Bit#(4) d); // F52-F55, one bit a level
  interface StretchStorage mem;  // direct access for test setup/inspection
  interface StretchIO io;        // simulated device access for test
                                  // setup/inspection -- see StretchIO.bsv
endinterface

// ---- INTERRUPTION RECOVERY (plan §1c 5f, 2026-11-20) ----
// What the instruction unit must be able to give back if the level it
// belongs to raises an interruption, or (a guessed branch) was guessed
// wrong: since A9 (fidelity_plan.md, 2026-11-30) not a record of the
// index words and indicators but the RECOVERY LEVELS loaded after the
// level (StretchRecovery.bsv: each holds the old contents of what
// changed), found from the level's LevelMark -- its position among them
// and the counts of I-box starts, stores and foreign indicator rises at
// its load.

// The level that last completed in the E-box, with its mark: the
// candidate "operation during which the indicator is turned on"
// (Ref. Manual printed p.48) for an interruption that becomes due in the
// next two clocks (StretchStorage's interruptDue() is latched behind the
// indicator write).  keepX names index words the level ITSELF wrote after
// its load (progressive indexing's part 2, a store or tail write into
// words 16-31), which recovery must not undo; ownInd says it set the
// index indicators itself (progressive indexing), so they are kept too.
typedef struct {
  HWordAddr pc;
  InstrLen  len;
  LevelMark rec;
  Bit#(16)  keepX;
  Bool      ownInd;
  Bit#(32)  at;
} RetiredLevel deriving (Bits);

(* synthesize *)
module mkStretchCore(StretchCore);
  StretchStorage st <- mkStretchStorage;
  StretchIO ioDev <- mkStretchIO;
  // Idiomatic-Bluespec rewrite step 1 (plan §1c): the execute datapath
  // as ONE shared sub-module, not a function inlined at each call site
  // (the mkFBox/mkMBox shape). Its start()/resume() call sites below are
  // mutually-exclusive arms of the rule ladder, so they share this one
  // instance's method ports. See StretchExecute's mkEBox comment.
  // (This said "the four ebox.exec call sites" and "branches of step()";
  // `exec` was the preparation probe and is gone, and step() is now a
  // run latch -- see rl_prepare and `running`.)
  EBox ebox <- mkEBox(st, ioDev);
  // Step 5b: the instruction buffers (1Y/2Y + IC controls) and the
  // four-level look-ahead are stage modules of their own
  // (StretchIBox.bsv, StretchLookAhead.bsv), the mkCPU_Stage shape;
  // the rules below orchestrate them.
  InstrBuffers ibuf <- mkInstrBuffers(st);
  LookAhead    la   <- mkLookAhead(st);
  // A9 step 7: the pre-clearing test level of T / SWAP / RNX (the note at
  // preClearLevels; StretchLookAhead's mkPreClear).
  PreClear     pre  <- mkPreClear;
  // >>> T, SWAP AND RNX: "LA IS PRE-CLEARED BY FIRST LEVEL" (fidelity_plan.md
  // A9 step 7, 2026-12-03). <<<  Table A-2 sheet 1 (printed A-10, PDF 69,
  // the page image) gives each a test level first, then its store(s), then
  // a NOOP; the sources and the READING are at StretchLookAhead's
  // mkPreClear.  THE MODEL: the I-box loads the test level at the tail
  // (rl_preclear, one arm clock, in rl_prepare's place, behind any older
  // levels: it is the level that clears them), and the instruction starts
  // (rl_prepare) only once that level has been processed at the head
  // (rl_ilev_timer, iboxLevelClocks, which waits out the interruption
  // window) and retired (rl_store_retire).  An interruption an older level
  // raises is then taken with the test level housecleaned and the
  // instruction not yet started: its stores are never made ahead.  Before
  // this step a transmit started as soon as the look-ahead had drained,
  // which could be inside the two clocks before the older level's
  // interruption was seen (intWin), and its stores reached the `stored`
  // backstop in rl_int_recover (decks/int_recovery_levels.strap case B).
  // The store levels themselves (one a word, TR00.722 p.37) are built
  // since A9 step 8, independently of this switch: `storeRowLevels`.  The
  // final NOOP is the level the
  // transmit / RNX already loads when it starts (loadIboxLevel, A9 step 3).
  // `preClearLevels` is the switch (False: the instruction starts once the
  // look-ahead has drained, as before).  OFF: A MEASURED STOP (A9 step 7
  // (b), 2026-12-03, fidelity_plan.md).  Switched on, the data the pages
  // give are reached (decks/preclear_test_level.strap's header,
  // int_recovery_levels case B recovered), and the atlas is unchanged, but
  // the CYCLES of sections that run T / TI with older work in the E-box
  // move by -1 to +98 clocks (LTRS, decimal LFT, binary M+, MCP's IPL):
  // the transmit now starts after its test level has been processed,
  // which waits for the E-box's units to terminate (rl_ilev_timer), and
  // no page read says whether a transmit may start before an older VFL
  // operation has terminated.  SWAP and RNX move by their Table 9 / Table
  // 4 "LA dr", which their budgets do not charge.
  Bool preClearLevels = False;
  // A TRANSMIT'S TEST LEVEL IS PART OF ITS OWN I-BOX TIME.  Its fixed part
  // (StretchXmitTiming's xmitFixedClocks) holds Table 9's "LA dr" -- "LA
  // is emptied before the actual transmission of information" (Perf.
  // Char. Vol. 1 PDF 105, printed 98) -- in a remainder FIT to atlas PDF
  // 107; the pre-clearing test level is that emptying.  So the transmit's
  // I-box clock starts at the first clock its test level is the head of
  // the look-ahead (every older level gone: the clock a drain let it start
  // before; the load clock when the look-ahead was empty, mkPreClear's
  // headAt), and the clocks until it starts are taken off its budget
  // ("budget - elapsed", as rl_exec_resume charges an instruction that
  // read first).  MEASURED (A9 step 7, atlas PDF 102-112, switch on):
  // charged on top, every one of the 47 generated T / TI cells moved by
  // exactly +4.0 clocks; credited from the load clock, the atlas is
  // unchanged but sections with older work move DOWN (decimal add -191);
  // from the clock rl_ilev_timer begins the level, or from the first
  // head clock only, every T / TI cell moves +1.0; as built, the atlas is
  // byte-identical to the switch-off tree.  Not SWAP (its budget is
  // budgetClocks', Blosk fig.9, and holds no "LA dr", which Table 9
  // (cont'd) prints for every S, printed 3-15, PDF 33) nor RNX (Table 4's
  // "LAdr" is not charged: StretchTiming).
  function Bool preClearCredits(DecodedInstr d, HWordAddr pc);
    Bool r = False;
    if (d matches tagged Transmit .t &&& t.swap == 0) r = preClearLevels && pre.cleared(pc);
    return r;
  endfunction
  function Bool preClears(DecodedInstr d);
    Bool r = False;
    case (d) matches
      tagged Transmit .*: r = True;
      tagged DirIndex .x: r = (x.code == dixop_RNX);
      default: r = False;
    endcase
    return r;
  endfunction
  // A8 (a), 2026-11-30: the I-box's preparation stages as modules
  // (StretchIBoxStages.bsv): the Y-to-Z transfer and decode, and the index
  // fetch + modification + word-boundary crossing.  rl_prepare calls them.
  //
  // >>> THE 7101 MAINTENANCE CONSOLE'S HOOKS (fidelity_plan.md A12,
  // 2026-12-05; docs/console.md §2.3, §2.5; R23-9713 pp.23-28). <<<  The
  // console itself is StretchMaintConsole.bsv, outside the core; these are
  // the trigger and gates its switches reach.  AT RESET EVERY ONE IS OFF
  // AND THE CORE RUNS EXACTLY AS WITHOUT THEM: consoleHolds is False,
  // laCap is 4 (laFull is la.count() == 4), and the lookup below is
  // ibuf.lookup.  All ConfigRegs, for `running`'s reason (a G0004 between
  // the console's methods and the rules that read them).
  //   PROGRAM HALT TRIGGER (D26 sets, D24 Program Start resets, p.25): "the
  //     program halt trigger that suppresses lookahead loading, allowing the
  //     instruction unit to fill up and wait for lookahead".  Here: no
  //     instruction is started (rl_prepare's gate, prepWouldAct,
  //     preClearWants); one already started finishes, owed levels included.
  //   SINGLE OPERATION (B26, p.26): "Each depression of this switch allows
  //     one instruction to be executed ... by allowing only one level of
  //     lookahead to be filled".  A request / seen pair (restartSeq's
  //     pattern): each press lets rl_prepare start ONE instruction past the
  //     trigger, and turns the trigger on (p.28's stepping sequence presses
  //     no Program Halt: INFERENCE).  One instruction, not one level: an
  //     I-box instruction that
  //     owes further levels (iboxMultiLevels) loads them too (INFERENCE:
  //     p.26 says both "one instruction" and "one level").
  //   PANEL WORD (Repeat Instruction F56, p.23): "gate the contents of the
  //     panel keys into registers 1Y and 2Y alternately"; every word the
  //     instruction buffers deliver is the panel word instead of storage's.
  //     The fetch itself still runs (address, timing), only its word is
  //     replaced.  So a full word, two half words, and p.23's cross-over
  //     (left half in keys 32-63, right half in keys 0-31) all follow from
  //     the ordinary decode.
  //   ENTERED INSTRUCTION (Enter Instruction A26, p.27): "set into register
  //     1Y ... The instruction may be executed by depressing the single
  //     operation start switch ... The left half of register 1Y is operated
  //     upon first."  1Y here is the word the I-box holds for the counter's
  //     word: it is the entered word until the counter leaves that word.
  //     WHICH address the I-box takes it for is not on the page: the
  //     counter's word (INFERENCE).
  //   DISABLE LOOKAHEAD 1-4 (F52-F55, p.23): "suppresses the operation of
  //     its respective level".  R23-9732 printed 1-5 (PDF 276), step 7:
  //     "bypass other lookahead levels by means of LA disable switches" --
  //     a disabled level is bypassed and the machine runs on the others.
  //     The model's levels are a ring of positions, not numbered hardware,
  //     so a bypassed level is one slot fewer: laCap.  Which physical
  //     level a slot is has no effect the model can show (INFERENCE).
  Reg#(Bool)     progHalt  <- mkConfigReg(False);
  Reg#(Bit#(8))  opReq     <- mkConfigReg(0);    // written by singleOperation
  Reg#(Bit#(8))  opSeen    <- mkConfigReg(0);    // written by rl_prepare
  Reg#(Maybe#(Word64)) panelW <- mkConfigReg(tagged Invalid);
  Reg#(Word64)   enterW    <- mkConfigReg(0);
  Reg#(WordAddr) enterAt   <- mkConfigReg(0);
  Reg#(Bit#(8))  enterReq  <- mkConfigReg(0);    // written by enterInstruction
  Reg#(Bit#(8))  enterSeen <- mkConfigReg(0);    // written by rl_ic_controls
  Reg#(Bit#(4))  laDisabled <- mkConfigReg(0);
  Bit#(3) laCap = 4 - zeroExtend(pack(countOnes(laDisabled)));
  Bool laFull = la.count() >= laCap;
  // THE INITIAL PROGRAM LOAD KEY (printed pp.125-126), in three steps:
  //   iplKeyed    pressed: no instruction is started, rl_io drops the transfer
  //               at its next word, and when nothing is in flight rl_prepare
  //               resets the exchange and disables the interruption system
  //   iplWaiting  "The exchange is set to interpret the next channel signal in
  //               a special way": the first one starts the load
  //   iplHold     from the key to the initial-start signal.  A load that fails
  //               leaves it on: "the input-output unit comes to a stop.  In
  //               order to restart ... the key has to be pressed again".
  // iplStart() is the bench's key and signal in one, for a machine just
  // powered on; it sets none of these, so nothing of its timing moved.
  Reg#(Bool) iplKeyed   <- mkConfigReg(False);
  Reg#(Bool) iplHold    <- mkConfigReg(False);
  Reg#(Bool) iplWaiting <- mkReg(False);
  Bool consoleHolds = (progHalt && opReq == opSeen) || iplHold;
  Bool entered = enterReq != enterSeen;
  function Maybe#(Word64) consoleLookup(WordAddr w);
    Maybe#(Word64) r = ibuf.lookup(w);
    if (panelW matches tagged Valid .p &&& isValid(r)) r = tagged Valid p;
    if (entered && w == enterAt) r = tagged Valid enterW;
    return r;
  endfunction
  InstrBuffers ibufC = (interface InstrBuffers;
                          method Action advance(WordAddr pcw, Bool restart) = ibuf.advance(pcw, restart);
                          method Maybe#(Word64) lookup(WordAddr w) = consoleLookup(w);
                          method Bool bad(WordAddr w) = ibuf.bad(w);
                        endinterface);
  // A started instruction uses up one Single Operation (rl_prepare's four
  // start sites).  With the trigger off the pair is kept level.
  function Action opStarted() =
    action
      opSeen <= progHalt ? opSeen + 1 : opReq;
    endaction;
  YZTransfer   yz     <- mkYZTransfer(ibufC);
  IndexModify  idxmod <- mkIndexModify(st);
  FetchAlert   falert <- mkFetchAlert(st, ibufC, yz);   // A13: AD / IF / IJ of the fetch
  IntEntry     intE   <- mkIntEntry;                    // A13: an E-box-class interruption instruction
  // The harness's clock enable and the halt flag it polls (see the
  // rules section below for the contract).
  // A ConfigReg for ioPending's reason: every rule's guard reads it, and
  // as a plain Reg that ordered all of them before `start`, which with
  // rl_io_report among them made start/iplStart in one harness rule a
  // G0004.  The value read is the start-of-clock latch either way.
  Reg#(Bool) running   <- mkConfigReg(False);   // the run latch; see `start`/`stop`
  Reg#(Bool) haltedReg <- mkReg(False);
  Reg#(HWordAddr) pcReg <- mkReg(0);
  // Index storage's write-back port (was pendingIdxWrite; A8 (a),
  // StretchIBoxStages): rl_idx_write's word.
  IndexStore ixs <- mkIndexStore(st);
  // A crossing VFL store's second word below 32 (ExecDone.tailWrite),
  // written by rl_tail_write before anything else is armed.
  Reg#(Maybe#(Tuple2#(WordAddr, Word64))) pendingTailWrite <- mkReg(tagged Invalid);
  // A ConfigReg so that rl_io_report's read of it is not ordered against
  // iplStart, which writes it: the read is the start-of-clock value
  // either way, which is all the report asks ("has the operation
  // terminated?").  Made with `running` below while removing a G0004
  // between start and iplStart; `running` was the one that cleared it,
  // and whether this one alone was also needed was not measured.
  Reg#(Maybe#(IoXfer)) ioPending <- mkConfigReg(tagged Invalid);
  // A MULTI-WORD TRANSMIT (or any SWAP) still to drain, the
  // memory-to-memory sibling of ioPending: the transmit loop's box
  // (StretchIBox.bsv mkXmitBox, 2026-11-27, fidelity_plan.md A7), which
  // holds the transfer, its read-staging flag, SWAP's phases and the
  // loop's period.  Started by the instruction that set ExecDone's
  // xmitStart; stepped by rl_xmit below.
  XmitBox xbox <- mkXmitBox(st);
  // The instruction whose transfer the box drains (its store levels name
  // it: `storeRowLevels`, A9 step 8).  Written at every xbox.start.
  Reg#(Tuple3#(HWordAddr, InstrLen, DecodedInstr)) xmitOwner <- mkRegU;
  function Action startXmit(HWordAddr pc, InstrLen len, DecodedInstr di, XmitXfer xs) =
    action
      xbox.start(xs);
      xmitOwner <= tuple3(pc, len, di);
    endaction;

  // THE I-BOX BUDGET A COMPLETED INSTRUCTION LEAVES, at both places one
  // completes outside a look-ahead level (rl_prepare's dispatch and
  // rl_exec_resume's non-LA branch).  A TRANSMIT THAT MOVED ITS FIRST
  // WORD is charged the transmit loop's time by destination
  // (StretchXmitTiming.xmitFirstBudget: Table 9's fixed part and the first
  // word's loop, fidelity_plan.md A7, 2026-11-27); its later words are
  // paced in mkXmitBox while `ibusy` stands still (the note on `ib`).
  // A COUNT AND BRANCH (not CBR) and A BRANCH ON AN INDEX INDICATOR are
  // charged StretchBranchTiming.branchBudget (fidelity_plan.md A7 part 2,
  // 2026-11-28: Table 8's 16 / 14 clocks, PDF 112's branch-address index
  // and the fitted BXL times); `tk` is ExecDone.branched (branchTaken).
  // A SIC-wrapped one keeps budgetClocks (Table 8's SIC columns have no
  // atlas cell; recorded open in fidelity_plan.md A7).
  // Everything else, SWAP included, keeps budgetClocks.
  function Bit#(16) iboxBudget(DecodedInstr d, Bool tk, ExecDone o);
    Bit#(16) r = budgetClocks(d, tk);
    if (o.xmitTiming matches tagged Valid .t) r = xmitFirstBudget(t);
    else if (d matches tagged CountBranch .x &&& x.refill == 0)
      r = branchBudget(BtCountBranch, x.idx == 1, tk);
    else if (d matches tagged BranchInd .x &&& indexIndicator(x.indNum))
      r = branchBudget(BtIndexIndicator, x.idx == 1, tk);
    else
      r = r + modifyClocks(d);   // A8 (b): the MOD sequencer's cycle (StretchModifyTiming)
    return r;
  endfunction

  // ---- The interruption mechanism (Ref. Manual p.48) ----
  // Valid while THE ONE instruction at the effective interruption
  // address is in flight, holding that address.  Its Validity is what
  // makes the instruction counter stand still: p.48, "the instruction
  // counter is stepped neither before nor during the execution of the
  // instruction at the effective interruption address; however, the
  // instruction counter can be replaced as the result of a successful
  // branching operation."  So pcReg is not touched while this is
  // Valid, and commitNext below makes the one decision -- branched, or
  // fell through -- in one place.
  Reg#(Maybe#(HWordAddr)) intPC <- mkReg(tagged Invalid);
  Reg#(Bool) xSeen <- mkConfigReg(False);   // the note at xEnd

  // (The 1Y/2Y buffers and their IC controls: `ibuf`, StretchIBox.bsv.)
  // Restart requests (branch taken inside step(); setPC from outside)
  // as sequence numbers, so each register has exactly one writer.
  Reg#(Bit#(8)) branchSeq  <- mkReg(0);   // written in step()'s branch paths
  Reg#(Bit#(8)) restartSeq <- mkReg(0);   // written by setPC
  Reg#(Bit#(8)) restartSeen <- mkReg(0);  // written at the top of step()
  Reg#(Bit#(8)) branchSeen  <- mkReg(0);
  // (The four-level look-ahead ring: `la`, StretchLookAhead.bsv.)
  // ---- Stage 3c (plan §6d): the not-taken guess. A branch on an
  // arithmetic indicator is loaded as a branch level; the instruction
  // unit continues down the fall-through path, loading a recovery level
  // for each change it makes (rlev). When the arithmetic unit reaches the
  // level the indicators are final: guess right, retire; guess wrong,
  // cancel the younger levels and, on the next clock (`recover`), store
  // back what the recovery levels after the branch hold, reset the
  // instruction counter to the target and refetch.
  Reg#(Bool)                 guessPending <- mkReg(False);
  // (The branch level's slot is remembered in recoverSlot for rl_recover,
  // which reads its LevelMark.)
  Reg#(Maybe#(HWordAddr))    recover      <- mkReg(tagged Invalid);
  Reg#(Bit#(2))              recoverSlot  <- mkReg(0);
  // ---- INTERRUPTION RECOVERY (see LevelMark / RetiredLevel above) ----
  // Perf. Char. Vol. 1 printed p.3-22 (PDF 40): each I-box instruction
  // loads a level, which "may be an index recovery level containing the
  // old contents of an index register to enable the restoration in case
  // of unexpected interruptions"; printed p.3-24 (PDF 42): "All changes in
  // the index registers and/or index indicators due to the advance
  // processing by the I-box must now be undone ... The correct instruction
  // counter value is also shipped back to the I-box.  The interruption
  // action is quite similar to branch recovery".  Since A9 (2026-11-30)
  // the model keeps those RECOVERY LEVELS (StretchRecovery.bsv): each
  // holds the old contents of what changed, and a look-ahead level
  // remembers its position among them.  NOT their occupancy: they take
  // no look-ahead slot (docs/spec_lookahead.md's correction to plan §6d;
  // docs/NEXT.md "AN INTERRUPTION RAISED BY A LEVEL" item 6).
  RecoveryLevels             rlev         <- mkRecoveryLevels(st);
  Reg#(Bit#(8))              advSeq       <- mkReg(0);   // I-box instructions started (rl_prepare)
  Reg#(Bit#(8))              storeSeq     <- mkReg(0);   // ... of them, stores into storage (isIboxStore)
  Reg#(Maybe#(RetiredLevel)) lastRet      <- mkReg(tagged Invalid);
  // A recovery owed but not yet made (the clock the interruption became
  // due, something -- an I-box instruction held for its operand, part 2 of
  // a progressive level -- was still in the way).  Request/acknowledge
  // counts so each register has one writer; ConfigReg so the watcher
  // (rl_int_watch) can be ordered after the arms that read them.
  Reg#(Bit#(8))              intRecReq    <- mkConfigReg(0);
  Reg#(Bit#(8))              intRecAck    <- mkReg(0);
  Reg#(Bool)                 intDuePrev   <- mkConfigReg(False);
  // WHOSE INDICATOR IS IT.  interruptDue() names an entry, not who turned
  // the indicator on; the recovery is only for the level that completed.
  // rl_int_watch counts (otherSeq) every non-index indicator that rose in
  // a clock other than the one just after a level's completion, or in that
  // clock when an I-box instruction had started beside the completion
  // (iboxAt): an I-box instruction run ahead, an I/O report, the timer.
  // If one has risen since the level's load, recovering would move the
  // counter back before an instruction that already raised its own
  // indicator, and the routine's return would raise it again; so then no
  // recovery (taken after the drain, as before).  Conservative: a level's
  // rise that ever lands in another clock loses its recovery, never the
  // reverse -- except an I-box instruction finishing a read in the very
  // clock a level completes, which is counted as the level's.
  Reg#(Bit#(8))              otherSeq     <- mkConfigReg(0);
  Reg#(Word64)               indPrev      <- mkReg(0);
  Reg#(Bit#(32))             iboxAt       <- mkReg('1);
  // THE E-BOX'S TIME IS THE UNITS' (fidelity_plan.md A5 step 1,
  // 2026-11-26).  What a completed look-ahead instruction still owes is
  // handed to mkSAU or mkPAU as their termination (ebox.terminate) and
  // headReady waits on ebox.unitsTerminated(); until A5 it was a
  // countdown register here, decremented only in a clock in which one of
  // the instruction-unit arms below fired.  That rule is kept exactly:
  // each arm sends eArm, and in the clock after one with no arm the
  // units' count is held (rl_term_hold).  The clocks with no arm are a
  // crossing store's parked tail with nothing else pending (busyXfer by
  // st.storeTailPending() alone) and the clocks the core is stopped.
  PulseWire      eArm     <- mkPulseWire;
  Reg#(Bool)     eArmPrev <- mkReg(True);

  // Stage 2b timing registers (the budgets: StretchTiming.bsv).
  Reg#(Bit#(32)) clk      <- mkReg(0);   // clocks since reset
  // The 1,024-per-second oscillator's divider: Bresenham on the exact
  // rational 78125/24 clocks per tick (StretchTiming.bsv's
  // oscPulseNumer/oscPulseDenom, where the derivation and the choice of
  // an exact rational over a rounded integer period are written out).
  Reg#(Bit#(17)) oscAcc   <- mkReg(0);
  Reg#(Bit#(32)) startClk <- mkReg(0);   // dispatch clock of the current instruction
  // The preparation time and its holds (was ibusy, redecodeAfterHold,
  // xholdPc, serialPaid, serialPc; A8 (a), StretchIBoxStages): `pseq.remaining`
  // is the clocks the next preparation must still wait.
  PrepSequencer pseq <- mkPrepSequencer;
  // THE LAAR AFTER ITS STORE LEVEL HAS RETIRED (StretchIBox's
  // laarInternal note has the source, Perf. Char. Vol. 1 printed
  // pp.3-20/3-21).  A store level holds the LAAR while it is pending
  // (laarHeldByLevel); at its removal the model commits the store at
  // once and only CHARGES the E-box time, so the "proper operand is
  // available" only the E-box countdown clocks later, and is then "checked" -- the
  // I-checker's 0.6 us "store operand error check and check code
  // conversion" (printed p.3-19, items 5 and 3) -- and "accepted by the
  // MBCU" (st.storesPending()).  laarFreeAt is the clock the first two
  // are done.  xstoreFreeAt is the same instant for a store into index
  // storage (words 1, 2, 16-31: indexStorageWord below), which in
  // addition stops ALL decoding: "A store into index storage is a time-
  // consuming operation. Whenever such an instruction is decoded, since
  // the next instruction may make use of the new index contents, the
  // I-box does no further decoding until the new index contents arrives"
  // (printed p.3-21).
  Reg#(Bit#(32)) laarFreeAt   <- mkReg(0);
  Reg#(Bit#(32)) xstoreFreeAt <- mkReg(0);
  // >>> A CROSSING VFL STORE: TWO STORE LEVELS THROUGH THE ONE LAAR,
  // 2026-11-30 (fidelity_plan.md A6 step 1). <<<  A store whose field
  // crosses a word boundary has two store levels (Table A-2's note), and
  // the one LAAR takes store levels one at a time (printed p.3-20;
  // Buchholz §15.4-15.5, Fig. 15.7).  StretchStoreTiming has the sources
  // and the numbers.  Two holds, both set by laarRetire:
  //   xoverLoadFreeAt -- the first word's LAAR release.  Until then the
  //     instruction's second store level is still waiting for the LAAR,
  //     and the instruction-unit counter, which loads levels in order and
  //     waits at a store level for the LAAR (Fig. 15.7), loads nothing
  //     behind it: rl_prepare starts nothing while a crossing store is in
  //     a level (xoverPending) or before this clock.  RECONSTRUCTION of
  //     the scope (the counter's wait stops every later load, not only
  //     later stores); the alternative is the bench injection in
  //     decks/vfl_cross_store_laar.strap.
  //   xoverLaarFreeAt -- the second word's release, xoverStoreClocks
  //     later.  A level that needs the LAAR (a store of any class, or an
  //     internal fetch) is not loaded before it.
  // Separate from laarFreeAt, which only FP levels wait on: a VFL store's
  // own (first) period is inside the VFL E-box fits (StretchIBox's
  // laarInternal note), the second word's is not.  This is NOT the
  // ruled-out "hold store levels until laarFreeAt" (A5 part 4): no level
  // is held at removal; only later loads wait.
  Reg#(Bit#(32)) xoverLoadFreeAt <- mkReg(0);
  Reg#(Bit#(32)) xoverLaarFreeAt <- mkReg(0);
  // >>> AFTER THE INDEX-STORE HOLD, THE NEXT INSTRUCTION IS DECODED,
  // 2026-11-17. <<<  "the I-box does no further decoding until the new
  // index contents arrives" (printed p.3-21): the decode of the
  // instruction after the store BEGINS when the hold ends; it does not
  // run under it.  The model charges a decode as `ibusy` after the
  // level it gates is loaded (rl_prepare), so by the time a store level
  // reaches removal that countdown has long run out and the next
  // instruction was loaded the clock the hold ended -- a VFL ST into
  // $X0-$X3 came out 12.3 clocks under PDF 124's I-BOX column (14.3
  // indexed).  laarRetire sets this for a VFL or connective store into
  // index storage; rl_prepare then charges the prepared instruction's
  // own decode (2 * iboxCycles - 1, as at a load) before loading it.
  // NOT FOR FLOATING POINT: the FP store path into index storage is
  // StretchTiming's laarStorePost(16..31) = 17, a FIT on PDF 48's I-BOX
  // column that already contains whatever followed the hold there, so
  // charging the decode too would count it twice (and move PDF 48 and
  // 69, whose M+ indexed column another change owns).
  // (redecodeAfterHold: pseq.redecode, in mkPrepSequencer)
  // THE LEVEL RELEASE's one-clock yield (2026-11-19; see yieldToPrepare
  // above armPrepare).  Set in the clock a box's resume yields to
  // rl_prepare (the FP box; since 2026-11-23 any box that releases its
  // level, boxReleases), cleared when the resume fires: one yield per box
  // request.
  Reg#(Bool)     resumeYielded <- mkReg(False);
  // THE CLOCK THE E-BOX FINISHES ITS CURRENT INSTRUCTION: the removal
  // clock + the charge + 1 (an E-box time of N occupies N + 1 clocks,
  // StretchTiming's removal-clock note).  Read by headReady for an FP
  // level whose operand is an internal register (fpInternalFetch).
  Reg#(Bit#(32)) eboxDoneAt   <- mkReg(0);
  // AFTER THE INDEX-STORE DECODE HOLD, AN INDEXED I-BOX OPERAND'S TWO
  // READS OF INDEX STORAGE ARE IN SERIES, 2026-11-17.  `xholdPc` names
  // the instruction rl_prepare held behind a store into INDEX STORAGE
  // (xstoreFreeAt, or a pending level storing into words 1, 2, 16-31 --
  // not STORE WAIT's indicator and mask words, which printed p.3-21's
  // hold does not name).  When that same instruction is prepared out of
  // the hold, is FP, indexed, and fetches its operand from index storage,
  // it first spends its index read (fpIndexedIboxClocks, 0.6 us, printed
  // p.3-18) and its operand's I-Checker pass (fpIboxCheckClocks, 0.6 us,
  // printed p.3-19 item 2) before its level is loaded -- RECONSTRUCTION,
  // the reasoning is at fpHoldSerialClocks (StretchTiming).  `serialPaid`
  // is what was spent that way, for the instruction `serialPc`, taken off
  // its level's own `ibusy` at the load so the preparation is not charged
  // twice.  Both are tagged by the instruction's address, and cleared by
  // every preparation and by rl_recover and rl_interrupt, so a prepared
  // instruction that is discarded leaves nothing behind for another.
  // (xholdPc, serialPaid, serialPc: pseq.heldAt / holdAt / paySerial /
  // paidFor / discard, in mkPrepSequencer)

  // ioPending's own read-staging flag (docs/phase2_arm_inventory.md
  // conversion order, step 3): only a W-direction (memory->device)
  // word needs a genuine BRAM-eligible read (st.memAddr); RD-direction
  // (device->memory) only ever calls st.writeWord, which stays
  // single-cycle, so this flag is meaningless (and left False) for
  // RD-direction transfers. Separate Reg rather than a new IoXfer
  // field (StretchTypes.bsv) -- confined to this FSM's own bookkeeping
  // in StretchCore.bsv, same reasoning as fetchPending living here
  // rather than folded into pcReg.
  Reg#(Bool) ioReadIssued <- mkReg(False);
  // The same staging flag, for the DEVICE side of an RD-direction tape
  // transfer.  ioReadIssued stages the MEMORY read a W-direction
  // transfer needs; this one stages the TAPE read an RD-direction
  // transfer needs, now that a tape source is allowed to take time
  // (StretchTapeSource.bsv).  Two flags rather than one because the
  // two reads are on opposite sides of the transfer and a single
  // transfer never needs both.
  Reg#(Bool) ioTapeReqIssued <- mkReg(False);
  // The disk's equivalent of ioTapeReqIssued: a platter read is a
  // request and a later response, so the rule has to remember that it
  // already asked.  Separate from the tape's because a transfer is
  // one device at a time and sharing the flag would couple two
  // devices that have nothing to do with each other.
  Reg#(Bool) ioDiskReqIssued <- mkReg(False);
  // Set while a CHAINED control word is being fetched from core
  // storage.  Figure 36 (RefMan printed p.109) says that when the
  // count reaches zero with the chain flag on and the block has not
  // ended, the exchange refills the control word and continues; the
  // refill is a core-storage READ, so like every other read in this
  // rule it needs a request/wait/collect staging flag of its own.
  Reg#(Bool) ioRefillIssued <- mkReg(False);

  // A TERMINATED WRITE LEAVES THE DATA WORD ADDRESS TWO PAST THE NEXT
  // WORD.  Reference Manual printed p.124's table: WRITE, "A_n+2", where
  // A_n = 1 + the address of the last word written.  It comes from the
  // Exchange's two-word buffer, and MCP's commentator depends on it:
  // printed p.309 line 2, "V-I,JXTEM,2.0 -REDUCE CW BY 2".  This model
  // moves one word at a time, so only the state a program can see after
  // the operation ends is reproduced (StretchIO.bsv's header).
  WordAddr writeEndLead = 2;

  // ---- INITIAL PROGRAM LOAD (Reference Manual printed p.126) -------
  // iplActive is set by iplStart() and cleared when the load
  // completes.  iplEntry holds the data word address of the REFILLED
  // control word -- the one the tape's first word becomes -- captured
  // at the refill rather than read back at the end, because by then
  // the exchange's copy has walked its dataAddr past the program.
  Reg#(Bool)     iplActive <- mkReg(False);
  Reg#(UInt#(3)) ioScan    <- mkReg(0);   // rl_io_report's scanner
  Reg#(WordAddr) iplEntry  <- mkReg(0);
  // The fixed control word of printed p.126, step 1.
  ControlWord iplFixedWord = ControlWord {
    dataAddr: 4, unitReady: 1, epgk: 0, uk: 0, ee: 0, eop: 0, cs: 0,
    seop: 0, chain: 1, multiple: 0, skip: 0, count: 1, refill: 4 };
  // It is still in use.
  Reg#(Bool)     iplFixed  <- mkReg(False);
  // The console WRITE in progress met an END code in the multiple-block mode:
  // its next word begins a new WRITE, whose first three light the lamps.
  Reg#(Bool)     conRestart <- mkReg(False);

  // A DEVICE-TO-CORE STORE.  Every READ-direction store below goes
  // through here.  The one that differs is the IPL read's store into
  // word 4: Reference Manual printed p.126 (PDF p.129), step 3, "The
  // first word read from the unit is stored in the special core storage
  // location referred to by means of address 4", and printed p.35 (PDF
  // p.38), "After an initial program load, this location contains the
  // first word read from the input unit" -- while "Any store to location
  // 4 causes it to contain a 0", which is what writeWord does with it
  // (StretchStorage.bsv).  So that one word takes the exchange's own
  // path, loadWord4, and the chain refill from location 4 then reads the
  // control word.  Any other store, including a non-IPL READ aimed at
  // word 4 (printed p.34 item 4 forbids it; the model does not refuse
  // it), is an ordinary writeWord.
  // A location "to which it does not have access (locations 0 through 31,
  // or locations having addresses above the maximum available address in a
  // particular installation)" (printed p.113) is not stored: rl_io's badData
  // ends the operation with EPGK, and a skipping READ goes on.
  function Bool exchangeMay(WordAddr a) = (a >= 32 && installed(a));
  function Action devStore(WordAddr a, Word64 v);
    action
      if (iplFixed && a == addrMaintenanceBits) st.loadWord4(v);
      else if (exchangeMay(a)) st.writeWord(a, v);
    endaction
  endfunction

  // (An instruction waiting on an operand read is held by the E-box
  // itself -- ebox.busy/busyFor/canResume/pending/resume, step 5c --
  // with the owner tag saying whether the instruction unit dispatched
  // it directly or the look-ahead did.)

  // THE ONE PLACE AN INSTRUCTION'S NEXT ADDRESS IS COMMITTED, so the
  // interruption's "do not step the instruction counter" rule is
  // written once rather than at each completion site.  Ordinarily this
  // is just `pcReg <= next`.  While the interruption instruction is in
  // flight it is not: p.48 says the instruction counter is not stepped
  // for it, "however, the instruction counter can be replaced as the
  // result of a successful branching operation" -- so a fall-through
  // leaves pcReg pointing where it already pointed (at the instruction
  // that had not yet run when the interruption was taken), and a taken
  // branch replaces it.
  //
  // Fall-through is recognised as "next is the address after this
  // instruction", which is exactly how the rest of this file already
  // tells a taken branch from a sequential completion (see the `taken`
  // computations below).
  //
  // IT ALSO OWNS branchSeq, the fetch-stream restart, and that is not
  // tidiness -- it is forced.  Written as a write here PLUS the callers'
  // own `if (taken) branchSeq <= ...`, bsc rejects both callers with
  // G0004, "uses methods that conflict in parallel": two writes to one
  // register from a function call and a statement beside it cannot be
  // ordered, even though two plain assignments could.  So the question
  // "did the instruction stream jump?" has to be answered in the same
  // place as "where does it go next?", which is where it belonged.
  //
  // A SUCCESSFUL BRANCH TO THE NEXT INSTRUCTION IS A BRANCH (A7 part 2,
  // 2026-11-28): `taken` is ExecDone.branched as well as a jump, so the
  // stream restarts and the Y buffers are refilled as for any successful
  // branch (Perf. Char. Vol. 1 printed p.3-23 item 6, PDF 41; the note on
  // ExecDone.branched).  branchTaken() is the one test every caller uses.
  // NOT UNDER AN INTERRUPTION (intPC valid): there the address test is
  // kept.  The model computes a relative branch in the free instruction
  // (C22-6578 Problem 1.7's "SIC, 2000.0; BR, 0", relative to the
  // instruction counter, which p.48 says is not stepped) as the free
  // instruction's own fall-through, and "not taken" is what leaves pcReg
  // at the interrupted program.  With `branched` it replaced pcReg with
  // EIA + 1 and decks/problem_1_7.strap never returned (observed in the
  // suite, 2026-11-28).  The restart there is unconditional anyway.
  function Bool branchTaken(HWordAddr pc, InstrLen len, ExecDone o) =
    o.branched || (o.next != pc + ((len == Full) ? 2 : 1));

  function Action commitNext(HWordAddr pc, InstrLen len, ExecDone o);
    action
      HWordAddr next = o.next;
      Bool taken = branchTaken(pc, len, o);
      if (intPC matches tagged Valid .ip) begin
        if (next != pc + ((len == Full) ? 2 : 1)) pcReg <= next;   // "replaced as the result of a
                                    //  successful branching operation"
        intPC <= tagged Invalid;
        // Always a restart: the stream jumps back to the instruction
        // counter, the mirror of the jump INTO the interruption.
        branchSeq <= branchSeq + 1;
      end else begin
        pcReg <= next;
        if (taken) branchSeq <= branchSeq + 1;
      end
    endaction
  endfunction

  // Dispatch a freshly decoded I-box-class instruction to the E-box
  // (no operand words yet). Either it completes in this clock,
  // committing exactly as execute() always did, or the E-box holds it
  // for its operand read and the resume arm finishes it.
  // WHAT COUNTS AS A HALT, and why a self-branch is not always one.
  //
  // `halted()` exists for the `BEW, $` idiom -- BRANCH ENABLED AND
  // WAIT to its own address -- which is how every program in this
  // corpus says it is finished, and the harness polls it to stop
  // stepping.  "Branched to its own address" is the test.
  //
  // A COUNT AND BRANCH TO ITS OWN ADDRESS IS A DELAY LOOP, NOT A
  // HALT, and MCP printed p.4 line 32 is one:
  //
  //     LCI,0,(8)377777.0        (131,071 into index 0's count)
  //     CB,0,$                   -- count down, branch to itself
  //
  // the wait after RELEASE DISK.  It branches to its own address
  // 131,071 times and then falls through, so a machine stopped there
  // has not finished: it has been interrupted mid-wait.  Before this
  // test existed the MCP boot run ended after ONE decrement, with
  // 131,070 still in the count, and everything printed pp.15-18 do
  // was unreachable behind it.
  //
  // THE DISCRIMINATOR IS THE INSTRUCTION, NOT THE STATE.  A count
  // branch makes progress by construction -- it writes the index
  // register whether or not it branches -- so no other test is
  // needed, and testing the count instead would make `halted` depend
  // on a value the decision site does not have.
  function Bool isHalt(DecodedInstr di, HWordAddr next, HWordAddr pc);
    Bool selfBranch = (next == pc);
    Bool counting = (case (di) matches
                       tagged CountBranch .*: True;
                       default: False;
                     endcase);
    return selfBranch && !counting;
  endfunction

  // A retiring store level releases the LAAR once its operand has been
  // produced (the E-box charge `e`, which occupies e + 1 clocks: see
  // StretchTiming's removal-clock note) and checked (laarCheckClocks),
  // and -- for a floating-point store that fetched nothing (ST, SRD, SLO,
  // SRT) -- once the store path's fitted remainder has run
  // (StretchTiming's laarStorePost, where the fit and its held-out pages
  // are).  A store into index storage also holds all decoding until then,
  // for every class.  Only FP levels take the LAAR (StretchIBox's
  // laarInternal note says why).
  // INDEX STORAGE, for the decode hold below: "$IT, $TC and $0 through $15
  // are in index storage", while "an internal operand address is ...
  // address 3, or an address between 5 and 12 inclusive" (Perf. Char.
  // Vol. 1 printed p.3-20).  So words 1, 2 and 16-31 -- NOT the indicators
  // (11) or the mask (12), which STORE WAIT (storeWaitWord, Fig. 3.1.24)
  // covers but which are internal registers.  Until 2026-11-17 the hold
  // tested storeWaitWord (decks/vfl_cross_special_words.strap: 404 with
  // it, 389 with this set).
  // A crossing store waiting in a level (xoverLoadFreeAt's note).
  function Bool xoverPending(Vector#(4, LaLevel) lv);
    Bool r = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (lv[k].valid && isValid(lv[k].storeAddr2)) r = True;
    return r;
  endfunction
  function Bool indexStorageWord(WordAddr w) = (w == 1 || w == 2 || (w >= 16 && w <= 31));
  // >>> STORE-CLOSE-TO-FETCH FORWARDING, CASE (3), 2026-12-02
  // (fidelity_plan.md A6). <<<  Each source read in its page image:
  // - Perf. Char. Vol. 1 printed p.3-22 (PDF 40): "ST (n), 1007. / * (n),
  //   1007. ... The I-box comparison with the LAAR shows that the operand
  //   will be in the LA prior to its arrival at the memory.  A forwarding
  //   mechanism is activated to make the store operand available to the
  //   fetch level.  Further LA loading in the I-box is delayed until the
  //   forwarding is completed."
  // - Buchholz §15.4 (printed pp.240-241, PDF 265-266) and Fig. 15.7
  //   (printed p.242, PDF 267): "the data fetch is canceled and the operand
  //   field is forwarded from the tagged level.  This forwarding process
  //   saves memory references".
  // - Vol. 2 PDF 115 (printed 108) item 5: "'Store-close-to-fetch'
  //   forwarding is present for consecutive 'to memory' VFL instructions
  //   with no word boundary crossover."
  // MODEL: a level that fetches core-storage word `a` (32 and up) and
  // whose newest hazard (waitFor) is an E-box store level storing exactly
  // `a`, neither field crossing, is marked `fwd`.  It still waits for that
  // level (the store is made when it retires); it then takes the word the
  // store queued (st.forwardedStore, the clock after) instead of fetching
  // it, so no memory read is made.  While a `fwd` level has no operand,
  // nothing more is loaded (fwdPending, in rl_prepare's chain and in
  // prepWouldAct).  NO DURATION is printed for the forwarding; the model's
  // is the one clock from the store to the level, CHOSEN.  The pages
  // print forwarding and no-forwarding alike on every non-crossing
  // to-memory column (fidelity_plan.md A6, 2026-12-02), so forwarding
  // may move no atlas cell -- that is the check, not a fit.
  // Excluded, each by a page: a crossing field (item 5); an E-box
  // register fetch (7-15), which waits for the newest level with no
  // address compared (no LAAR compare exists for it); an I-box store
  // level (its case is (2), the I-box operand, or a held store).
  // MEASURED SWITCHED ON, 2026-12-02, and LEFT OFF (fidelity_plan.md A6
  // step 3): the FP to-memory pages do not move, but 85 cells of the VFL
  // forwarding pages (PDF 144, 146, 153, 168, ext columns) get up to 1.25
  // clocks faster, which the pages, printing forwarding and no-forwarding
  // alike, do not show.  The switch on is decks/store_fetch_forwarding's
  // observed injection (CYCLES 220 -> 221, MEMREADS 18 -> 16).
  Bool storeFetchForwarding = False;
  function Bool fwdPending(Vector#(4, LaLevel) lv);
    Bool r = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (lv[k].valid && lv[k].fwd) r = True;
    return r;
  endfunction

  function Action laarRetire(LaLevel h, Bit#(16) e) =
    action
      if (fpLaarStore(h.di, h.storeAddr) matches tagged Valid .sa) begin   // LFT: word 14 (StretchIBox)
        Bool fp = isFpInstr(h.di);
        // The fitted store path: for a store that fetched nothing (ST,
        // SRD, SLO, SRT), and -- 2026-11-17 -- for ANY FP store into index
        // storage.  "A store into index storage is a time-consuming
        // operation" (printed p.3-21) is said of the destination, not of
        // the operation, so M+ and M+MG into $X9-$X12 take it too.  Their
        // memory and internal stores still do not: PDF 69 prints M+ to
        // memory BELOW ST (StretchTiming's laarStorePost note).  And --
        // 2026-11-17 -- LFT, whose store is into $FT (word 14, memory;
        // StretchIBox's fpLaarStore), takes the memory remainder too.
        Bool indexDest = (sa >= 16 && sa <= 31);
        Bit#(32) t = clk + zeroExtend(e) + 1 + fromInteger(laarCheckClocks)
                   + ((fp && (!isValid(h.da) || indexDest || isFpLft(h.di))) ? zeroExtend(laarStorePost(sa)) : 0);   // LFT: see above
        if (fp) laarFreeAt <= t;
        if (h.storeAddr2 matches tagged Valid .sb)
          begin
            xoverLoadFreeAt <= t;
            xoverLaarFreeAt <= t + zeroExtend(xoverStoreClocks(sb));
          end
        if (indexStorageWord(sa)) xstoreFreeAt <= t;
        if (indexStorageWord(sa) && !fp) pseq.setRedecode;
      end
    endaction;

  // Returns (completed in this clock, halted, branched, the store row's
  // word written this clock: ExecDone.rowStore).
  function ActionValue#(Tuple4#(Bool, Bool, Bool, Maybe#(WordAddr))) startExecute(HWordAddr pc, InstrLen len, DecodedInstr di,
                                           Maybe#(HWordAddr) intIC) =
    actionvalue
      let r <- ebox.start(pc, len, di, replicate(0), 0, OwnerIbox, intIC);
      // A TRANSMIT'S I-BOX TIME STARTS AT ITS TEST LEVEL (preClearCredits).
      Bit#(32) from = preClearCredits(di, pc) ? pre.headAt : clk;
      startClk <= from;
      if (r matches tagged Valid .o) begin
        commitNext(pc, len, o);
        ixs.post(o.idxWrite);
        pendingTailWrite <= o.tailWrite;
        ioPending <= o.ioStart;
        if (o.xmitStart matches tagged Valid .xs) startXmit(pc, len, di, xs);
        // >>> A SWAP THAT RUNS SAYS SO. <<<  The question "does any
        // program in this corpus execute a SWAP?" stayed open for
        // four commits and was answered with an indicator trail that
        // can MISS one: tests/gen_tb's op_trail counts RISING EDGES
        // of OP, and a refusal raised while OP is already high leaves
        // no edge.  This cannot be missed, and it is cheap -- it
        // prints only when a swap actually starts.
        if (o.xmitStart matches tagged Valid .xs &&& xs.swap)
          $display("StretchCore: SWAP started at half-word %0d, %0d words", pc, xs.remaining);
        Bool taken = branchTaken(pc, len, o);
        Bit#(16) b0 = iboxBudget(di, taken, o);
        Bit#(32) waited = clk - from;            // 0 but for a transmit after its test level
        pseq.charge((waited >= zeroExtend(b0)) ? 0 : b0 - truncate(waited));   // completed in the dispatch clock
        return tuple4(True, isHalt(di, o.next, pc), taken, o.rowStore);
      end else
        return tuple4(False, False, False, tagged Invalid);
    endactionvalue;

  // =====================================================================
  // Idiomatic-Bluespec rewrite step 4 (docs/microarchitecture_plan.md
  // §1c): the instruction unit's per-clock work as RULES, not one
  // monolithic step() method. The harness no longer supplies a pulse
  // per clock at all: it raises the machine's RUN LATCH once with
  // `start()` and drops it with `stop()`, and every rule below is gated
  // on `stepping` (= `running && !haltedReg`). No rule fires while the
  // harness is loading storage or reading results, because the latch is
  // down; and a halted machine stops itself rather than waiting to stop
  // being poked.
  //
  // The rules and how they relate, cycle by cycle:
  //   rl_clock        -- the clock counter.
  //   rl_la_fetch     -- look-ahead: collect arrived operands, issue one
  //                      fetch. Every clock. Writes the levels through
  //                      CReg port 0.
  //   rl_ic_controls  -- the 1Y/2Y instruction-buffer controls. Every
  //                      clock. Reads the Y buffers the preparation arm
  //                      also reads (pre-clock values, hence ConfigReg).
  //   then exactly ONE of the six decision arms, the old if/else-if
  //   ladder, each reading the levels through CReg port 1 (i.e. AFTER
  //   this clock's operand arrivals, as the ladder did):
  //   rl_recover      -- wrong-way branch recovery.
  //   rl_io           -- one word of an in-flight RD/W transfer.
  //   rl_idx_write    -- part 2 of a progressive-indexing instruction.
  //   rl_exec_resume  -- an E-box instruction's operand read arrived.
  //   rl_au_remove    -- the arithmetic unit removes the head level.
  //   rl_prepare      -- the instruction unit prepares the next
  //                      instruction (I-box class executes here).
  // The `halted` result the harness used to get back from step() is
  // now a register the executing arms write (True iff the instruction
  // branched to its own address), read through `halted()`; the harness
  // polls it in its run rule's guard, so the step count at halt is
  // unchanged (verified by the CYCLES<= bounds in the suite).
  //
  // Same-clock ordering, made explicit where the old single method had
  // it implicitly: the levels are mkCReg(2) so rl_la_fetch's arrivals
  // (port 0) are visible to the arms (port 1); the units' termination
  // counts down in every arm's clock (eArm); every other register is read in its
  // pre-clock state by every rule, as before.
  // >>> THE I-BOX'S PREPARATION TIME RUNS WHILE THE E-BOX WORKS,
  // 2026-11-17. <<<  `ibusy` used to count down only in rl_prepare's own
  // `ibusy != 0` arm.  The arms are mutually exclusive, so every clock
  // in which the E-box side took the decision -- rl_au_remove removing
  // a level, rl_exec_resume finishing a level's operand read,
  // rl_idx_write writing a progressive level's index -- stopped the
  // I-box's clock as well.  On a homogeneous stream that is one clock
  // per instruction, the removal of the level just prepared: a VFL
  // decode of 3.6 us (iboxCycles 6, 12 clocks) measured 14 clocks a
  // copy (docs/atlas_oracle.md, "Closing the residuals" items 4 and 7),
  // where the immediate compares of PDF 177-182 print 12.  The I-box
  // and the E-box are separate units (Vol. 1 printed p.3-17: the I-box
  // decodes ahead "while" the E-box executes), so the preparation time
  // now counts down in those three arms too, as the E-box countdown counts down in
  // every arm.
  //
  // NOT in rl_io, rl_xmit or rl_tail_write, deliberately.  A transfer or
  // a multi-word transmit holds the storage port and is the instruction
  // still in progress (a transmit's per-word time is its own, Blosk
  // fig.9), so letting its budget run under the drain would shorten T.
  // Since A7 (2026-11-27) this is what makes a transmit's time add up:
  // its budget (iboxBudget, F + the first word's loop) stands still while
  // mkXmitBox paces the other words, each at its own loop time (Table 9),
  // so n words cost F + n loops.  rl_tail_write is the crossing-store path
  // (WB XOVR), left as it was.  rl_recover sets its own.
  // (`ib`, the I-box preparation time counting down, is pseq.next; an
  // arm's `ibusy <= ib` is pseq.runOn.)

  Bool armRecover  = isValid(recover);
  Bool armIo       = !armRecover && isValid(ioPending);
  // A MULTI-WORD TRANSMIT BLOCKS THE SAME ARMS AN I/O TRANSFER DOES,
  // and for the same reason: it owns the storage write port for as
  // many clocks as it has words left, so nothing else may execute
  // while it drains.  It is ordered AFTER rl_io in this chain because
  // the two cannot coexist -- a transmit is started by an instruction
  // and an instruction cannot start while a transfer is draining --
  // but the ordering is written down rather than assumed.
  Bool armXmit     = !armRecover && !isValid(ioPending) && xbox.busy;
  // A CROSSING VFL FIELD'S TAIL WRITE IS THE THIRD THING THAT MAKES
  // THE MACHINE BUSY, 2026-10-24.  StretchStorage's writeWordTail
  // parks the second word of the store for one clock; while it waits,
  // nothing may be armed, because a newly armed instruction's own
  // write would arrive at the store queue on the clock the tail needs
  // and one of the two would be lost.  Exactly the stall a multi-word
  // transfer gets, for exactly the reason.
  //
  // IT DOES NOT NEED TO BE IN armXmit.  A transmit and a crossing
  // store cannot overlap: a transfer blocks arming through this same
  // boolean, so no ST executes while one drains, and the clock after a
  // crossing ST nothing can be armed either -- so the transmit box cannot
  // become busy while a tail is pending.  Written down rather than
  // assumed, as with rl_io's ordering above.
  //
  // AND A FOURTH, 2026-11-17: a crossing store's second word below 32,
  // which rl_tail_write makes through writeWord (ExecDone.tailWrite).
  // Being in busyXfer is what puts it before rl_idx_write: the VFL part
  // of a progressive operation first, its index after (printed p.22).
  Bool busyXfer    = isValid(ioPending) || xbox.busy
                     || st.storeTailPending() || isValid(pendingTailWrite);
  // A REPORT IS STILL OWED on some channel: a control word holds a
  // status bit the exchange has not yet promoted (printed p.118).
  // Read by idle() only.
  function Bool cwHasStatus(WordAddr ch);
    ControlWord c = ioDev.readChanCW(ch);
    return {c.epgk, c.uk, c.ee, c.eop, c.cs} != 0;
  endfunction
  Bool statusWaiting = cwHasStatus(chanDisk) || cwHasStatus(chanReader)
                    || cwHasStatus(chanPrinter) || cwHasStatus(chanTape)
                    || cwHasStatus(chanConsole) || isValid(ioDev.unitlessStatus());

  // >>> THE GATE IS `running` ALONE, AND `!haltedReg` IS DELIBERATELY
  // NOT IN IT. <<<  The first version of this gate was
  // `running && !haltedReg`, to stop a halted machine in the same clock
  // the old harness stopped poking it.  StretchSmoke's scheduling
  // tripwire refused it:
  //
  //     FAIL rl_exec_resume is blocked by core rule(s): rl_clock
  //     FAIL rl_prepare     is blocked by core rule(s): rl_clock
  //
  // -- because `rl_clock` would then READ `haltedReg` through its guard
  // while `rl_exec_resume` and `rl_prepare` WRITE it, so bsc must order
  // the clock ahead of them.  `tick`, being a PulseWire, carried no such
  // dependency.  A gate that silently serialises the clock against the
  // instruction unit is worse than the extra clocks it was buying.
  //
  // WHAT THE EXTRA CLOCKS COST: after the machine halts the harness
  // needs two phases to notice and drop the latch (`afterRun`, then
  // `stopRun`), so the core re-executes its halt -- a branch to its own
  // address, which stores nothing -- for those clocks.  The CYCLES
  // bounds and windows are unaffected because they assert on the
  // HARNESS's `stepCount`, which stops the moment `run`'s
  // `!core.halted()` guard goes false.

  Bool armIdx      = !armRecover && !busyXfer && ixs.pending;
  Bool armTail     = !armRecover && !isValid(ioPending) && !xbox.busy
                     && isValid(pendingTailWrite);
  Bool resumeReady = ebox.canResume();
  // (armResume itself is defined below yieldToPrepare, which it waits for.)
  Bool armResumeBase = !armRecover && !busyXfer && !ixs.pending && resumeReady;
  // (A branch level has no operand and is removed as soon as it is the
  // head with the E-box free, i.e. once every earlier level has retired.)
  // >>> THE E-BOX MUST BE FREE OF AN I-BOX INSTRUCTION TOO, 2026-11-14. <<<
  // This used to test only `!ebox.busyFor(OwnerLA)`.  An I-box
  // instruction run ahead down a guessed branch's fall-through (an LV
  // reading its index word) can still be waiting on its read when the
  // branch level reaches the head.  Removed then, a wrong guess's
  // `recover` set the counter to the target, and on the next clock
  // rl_exec_resume finished the LV and committed ITS next address over
  // it, so the fall-through ran as if the guess had been right -- and
  // the LV's index write landed after the snapshot was restored.
  // decks/strap2_7030.strap's TBMOV backward loop ("KI(BU,24),0;
  // BZAE,TBMB1" then TBMVX "LV,$3,TBMLK; B,0($3)") lost its second step
  // that way whenever the LV's read was slow enough
  // (tests/check_strap2_7030_tabman.py, found by a memory trace).  A
  // held I-box instruction also cannot share the box with a level that
  // needs an operand: start() would overwrite `held`.
  // >>> AN FP INTERNAL OPERAND IS THE E-BOX'S RESULT, FETCHED AND
  // CHECKED THROUGH THE STORE MECHANISM, 2026-11-17. <<<  Perf. Char.
  // Vol. 1 printed p.3-20 (PDF 38, read in the page image): "The I-box,
  // upon decoding an instruction whose fetch operand is an internal
  // register, uses the LAAR to store the internal operand address. This
  // is because the needed operand is not available during the decoding
  // stage, and the mechanism for internal operand fetch already exists
  // for the handling of store instructions."  So the operand is there
  // only when the instruction before it has finished in the E-box, and
  // it then takes the store path: checked by the I-Checker (0.6 us,
  // printed p.3-19 items 4 and 8) and moved as a store into an internal
  // register is.  The model commits a level's result at its removal and
  // charges the E-box time after, so the level's fetch had the value
  // long before the 7030 would, and its operand cost nothing.  Now the
  // head is not removed until fpInternalOperandClocks after the E-box
  // finishes (StretchTiming, where the number is: the check plus the
  // store path into an internal register that PDF 79's $R column fitted
  // for ST -- the same mechanism, and no new fitted number).  FP only,
  // as the LAAR (StretchIBox's laarInternal note says why).
  // THE OPERAND ADDRESS NEEDS THE ONE LAAR, 2026-11-17: the I-box "uses
  // the LAAR to store the internal operand address" (printed p.3-20), and
  // "since there is only one LAAR, if the latter is busy ... a wait must
  // occur until the LAAR is free for reloading" (printed p.3-21).  So the
  // internal fetch starts when the E-box is done AND the LAAR is free of
  // the store before it (laarFreeAt).  Only a to-memory operation (LFT,
  // M+, M+MG) leaves a store behind it in a homogeneous run; + and L
  // from $R are unchanged.
  Bit#(32) intFrom = (laarFreeAt > eboxDoneAt) ? laarFreeAt : eboxDoneAt;
  // And, 2026-11-17, a VFL or connective head level whose operand is an
  // internal register, by vflInternalOperandClocks (StretchTiming, where
  // the atlas's INTERNL columns give the number).  That one is timed from
  // the E-box alone, NOT intFrom: the VFL and connective charges are fits
  // that already contain their LAAR queuing (StretchIBox's
  // vflInternalFetch note).
  Bool intWait     = (fpInternalFetch(la.headLevel())
                      && clk < intFrom + zeroExtend(fpInternalOperandClocks))
                  || (vflInternalFetch(la.headLevel())
                      && clk < eboxDoneAt + zeroExtend(vflInternalOperandClocks));
  // LFT from memory or index storage waits for the LAAR here, at the head,
  // not at its load (StretchIBox's lftDeferredLaar).
  Bool lftWait     = la.count() != 0 && !la.headLevel().branch
                     && lftDeferredLaar(la.headLevel().di, la.headLevel().da)
                     && clk < laarFreeAt;
  Bool headReady   = la.count() != 0 && ebox.unitsTerminated() && !ebox.busy() && !intWait && !lftWait
                     && !la.headLevel().ibox              // rl_store_retire's
                     && (!isValid(la.headLevel().da) || isValid(la.headLevel().data))
                     && (!isValid(la.headLevel().da2) || isValid(la.headLevel().data2));
  Bool armRemoveBase = !armRecover && !busyXfer && !ixs.pending
                       && !resumeReady && headReady;

  // ---- THE INTERRUPTION MECHANISM (Ref. Manual p.48) ----
  //
  // "Thus, interruption requires the mask bit to be 1, the indicator
  // bit to be 1, and the mechanism to be enabled."  All three are
  // tested inside StretchStorage, which owns all three registers, and
  // arrive here as one latched Maybe: see interruptDue() there for why
  // reading `mask` from a core rule breaks the smoke test's loader
  // rather than this file.
  Maybe#(Tuple2#(Bit#(6), WordAddr)) intDue = st.interruptDue();

  // >>> AN INTERRUPTION THE LATCH HAS NOT SEEN YET, 2026-12-26. <<<
  // interruptDue() is latched a clock behind the indicator, mask and enable
  // registers, and in that clock the I-box went on starting instructions.  A
  // BD started there disabled the system first and the interruption was lost;
  // any other I-box instruction there ran before an interruption no recovery
  // covers.  Ref. Manual printed p.48 (PDF 51): interruption comes "before
  // execution of the next instruction".  So while the three conditions hold
  // and the latch does not show them yet, the I-box starts nothing
  // (armPrepare's hold below, yieldToPrepare).  WHEN the interruption is
  // taken, and what the recovery gives back, still go by the latch.  Not
  // inside the interruption instruction (intPC): the rest of the masked set
  // stays on while it runs.  `intRisingHolds` is the switch.
  Bool intRisingHolds = True;
  Bool intRising = intRisingHolds && !isValid(intDue) && !isValid(intPC) && st.irqEnabled()
                   && (st.readIndicators() & st.readMask()) != 0;

  // WHEN IT FIRES.  p.48 says it twice, and the second is the sharper
  // one.  "Interruption Action": "Interruption is permitted after the
  // execution of an instruction is completed, terminated, or suppressed
  // and before execution of the next instruction" -- an INSTRUCTION
  // boundary.  "Mask Register", same page: "occurrence of the
  // corresponding condition will cause program interruption AT THE END
  // OF THE OPERATION DURING WHICH THE INDICATOR IS TURNED ON."  So the
  // interruption belongs to the operation that set the indicator, and
  // must precede the next one.
  //
  // THIS USED TO FIRE LATER, AND THE LATENESS WAS MEASURED.  The
  // condition was the same list plus the E-box countdown at zero.  That is the
  // CHARGED TIME of the instruction just removed from a look-ahead
  // level -- the E-box's cycle budget, not a structural busy -- and
  // rl_prepare does NOT wait for it (it gates on `ibusy`, and a
  // retirement hands it no `ibusy`).  So every I-box instruction that
  // fitted inside the budget ran before the interruption could be
  // taken.  `la.count() == 0 && !ebox.busy()` is the structural
  // condition and it is kept; a retired instruction is functionally
  // complete, which is what p.48 asks about.
  //
  // MEASURED, on decks/int_timing_bracket.strap -- a VFL ST whose
  // store is suppressed, bracketed BE / ST / BD the way jb_ax5b routine
  // 1260 brackets every provoked interruption.  With the old condition
  // the interruption needed THREE instructions of slack before the BD
  // to be taken at all, where p.48 allows zero and the deck leaves one;
  // with fewer, the BD disabled the system first and the pending
  // interruption evaporated (StretchStorage's intDueCalc returns
  // Invalid the moment irqEn goes false).  The halt addresses, and the
  // injection that puts the E-box countdown at zero back and returns the program to
  // 004110.40, are in that program's own header and in docs/NEXT.md
  // item 3.
  //
  // THE OTHER CANDIDATE WAS RULED OUT BY MEASUREMENT, not by argument.
  // interruptDue() is latched a clock behind the indicator write, and
  // that looked like a second cause; with the E-box countdown already dropped, the
  // bracket program passes with the latch in place.  StretchStorage is
  // therefore untouched and its "no program can observe it" note on the
  // latch still stands.
  //
  // WHAT THE RECOVERY COVERS, AND WHAT IT DOES NOT (2026-11-20).  An
  // I-box-class instruction that ran AHEAD of the level raising the
  // interruption is now undone -- its index words, its index indicators
  // and the instruction counter -- by rl_int_recover (the "INTERRUPTION
  // RECOVERY: WHEN" note below armResume), and younger levels are
  // cancelled, with any I-box store held in a store level among them
  // (never made).  NOT when an I-box store was MADE ahead -- into words
  // 0-31, T/SWAP, RNX (taken late after the drain, as before), and not for an interruption
  // with any other cause (an I/O report, the timer, an I-box
  // instruction's own indicator): those still wait for the levels to
  // drain here.  docs/NEXT.md "AN INTERRUPTION RAISED BY A LEVEL".
  // (run_tests.sh's two notes on interruption timing -- in the
  // df_data_fetch_alarm section and the interrupt_pg0 one -- still
  // describe the OLD behaviour and are stale.)
  // ---- THE INSTRUCTION BEING PREPARED (hoisted from rl_prepare, 2026-11-19) ----
  // While the interruption instruction is in flight, THAT is the
  // instruction being prepared; pcReg is left pointing at the
  // instruction the interruption displaced (p.48).
  Vector#(4, LaLevel) prepNl = la.levels();
  HWordAddr prepPc = fromMaybe(pcReg, intPC);
  // The Y-to-Z transfer and decode: mkYZTransfer (A8 (a); the body that
  // was preparedAt here).
  // ... unless its own fetch raised an alert: then rl_fetch_alert disposes
  // of it and nothing else may see it as prepared (A13, 2026-12-24).
  Maybe#(Tuple2#(InstrLen, Word64)) prepAlert = falert.at(prepPc, isValid(intPC));
  Maybe#(Tuple2#(InstrLen, DecodedInstr)) prepPrepared =
    isValid(prepAlert) ? tagged Invalid : yz.at(prepPc);
  function Bool progressiveIn(Vector#(4, LaLevel) nl);
    Bool r = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (nl[k].valid && hasProgressive(nl[k].di)) r = True;
    return r;
  endfunction
  Bool prepProgressivePending = progressiveIn(prepNl);
  // >>> STORE CLOSE TO FETCH, FOR AN INSTRUCTION WORD, 2026-11-17. <<<
  // Perf. Char. Vol. 1 printed p.3-21 (PDF 39): "One such conflict is a
  // store into a location corresponding to a prefetched instruction ...
  // When such a store is decoded, I-box invalidates the prefetched
  // instructions and waits until the correct information is available."
  // The model had the invalidation (mkInstrBuffers' program store
  // compare) but only when the store is MADE, at the level's removal; an
  // instruction prepared out of 1Y/2Y before that ran as it was
  // assembled.  So: do not prepare an instruction whose word (either
  // word, for a full-word one) a pending level stores.  CHOSEN: the 7030
  // waits at the decoding of the store; the model waits at the
  // instruction in the stored word, which holds back the same
  // instructions.  Exposed when the preparation floor was fixed (`ib`):
  // the 7030 STRAP II TABMAN's "ST(BU,6),TBEN4+.35" three instructions
  // before TBEN4, and C22-6578 Problem 2.9's "ST(BU,4),SV+0.19" into the
  // very next instruction, both ran the unmodified instruction
  // (decks/store_into_prepared_instr.strap).
  //
  // AND FOR THE CLOCK AFTER THE STORE IS MADE.  The level retires in the
  // clock its store enters the store queue; StretchStorage reports it
  // through recentStore() on the next clock, and only then does
  // rl_ic_controls invalidate the Y word (a ConfigReg, seen the clock
  // after).  In between, the level is gone and the stale word is still
  // in 1Y/2Y, so a store to the word reported this clock holds the
  // preparation too.  Measured: without this term the deck's W0 still
  // came back stale.
  function Bool storesInto(WordAddr w);
    Bool r = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (levelStores(prepNl[k], w)) r = True;
    if (st.recentStore() matches tagged Valid .rs &&& rs == w) r = True;
    return r;
  endfunction
  function Bool instrStoredAt(HWordAddr pc, Maybe#(Tuple2#(InstrLen, DecodedInstr)) prepared);
    HWordAddr pcNext = pc + 1;
    Bool r = storesInto(pc[18:1]);
    if (prepared matches tagged Valid {.plen, .*} &&& plen == Full &&& storesInto(pcNext[18:1]))
      r = True;
    return r;
  endfunction
  Bool prepInstrStored = instrStoredAt(prepPc, prepPrepared);

  // ---- THE LEVEL RELEASE: THE FP BOX'S RESUME YIELDS ONE CLOCK (2026-11-19) ----
  //
  // WHAT IT RECOVERS.  With the floating-point add inline (before plan
  // §1c step 5f stage 2) a level's add completed in its removal clock, and
  // the next clock was rl_prepare's: the I-box started the instruction
  // behind it at once.  With the add in mkFpBox the removal clock issues
  // the request, the box answers, and the NEXT clock is rl_exec_resume's,
  // which takes the arm rl_prepare would have had; and while the box holds
  // the level, rl_prepare would not start an I-box instruction anyway
  // (`!ebox.busyFor(OwnerLA)`: one `held`).  Measured: the 981 CYCLES pin
  // of decks/fp_mplus_ds_not_df.strap went to 985, the NOP behind each add
  // a clock late.  So, in the clock the box has ANSWERED, and only then:
  //
  //   the resume YIELDS -- once per request (resumeYielded) -- if
  //   rl_prepare would START AN I-BOX INSTRUCTION this clock (the ladder
  //   rl_prepare walks: no I-box budget left, no interruption due, the
  //   store queue free, no store wait, nothing storing into the
  //   instruction, and iboxHazard clear), and rl_prepare may start that
  //   one instruction BESIDE the held level.  mkEBox's start() runs it only
  //   if it completes at once, and refuses it (no effect) if it would need
  //   a read or a box of its own: there is one `held`.  The resume fires
  //   the clock after.  The E-box's time is unchanged by the wait:
  //   rl_exec_resume charges ebudget - boxK, and boxK counts the yielded
  //   clock.
  //
  // WHY ONLY THEN, AND ONLY ONE (2026-11-20).  An I-box instruction started
  // beside the level commits before the level's indicators are set, so an
  // interruption the level raises is taken after it -- and the 7030 does
  // not let that be seen: "All changes in the index registers and/or index
  // indicators due to the advance processing by the I-box must now be
  // undone" (Perf. Char. Vol. 1 printed p.3-24, PDF 42, of wrong-branch
  // recovery and of interruption, listed together on p.3-23, PDF 41: "The
  // interruption action is quite similar to branch recovery"); Buchholz
  // §15.6 (printed pp.246-247, PDF 271-272): the look-ahead's
  // housecleaning restores every index word the instruction unit modified
  // and returns that unit "to the point in the program at which
  // interruption occurred"; Ref. Manual printed p.9 (PDF 12), look-ahead
  // "makes the machine appear as if it were dealing with only one
  // instruction at a time".  Since 2026-11-20 the model undoes the
  // index words, index indicators and counter (rl_int_recover); until the
  // store level (deferIboxStores, the same day) it could NOT undo a
  // store an I-box instruction made ahead (it then took the interruption
  // late, after the drain).  So from 2026-11-20 to 2026-11-23 the release
  // was confined to the overlap the model ALREADY had with the add inline
  // (the 981 pin, now 1056: the recovery re-runs what ran ahead of the
  // deck's five DS levels; with the recovery window injected off it is 981
  // again, 2026-11-20): one instruction, in the clock after the result was
  // formed.  SINCE 2026-11-23 THE HOLD CLOCKS ARE OPEN TOO (besideHold,
  // below armResume; liftHoldClocks is its switch): with the store level
  // the confinement's reason is gone.  The Vol. 2 atlas is byte-identical
  // with it; it gives back fp_box_release_interlock 1153 -> 1142,
  // fp_box_interrupt_landing 426 -> 425 and int_recovery_resume 612 -> 611
  // (each restored with liftHoldClocks := False); decks/fp_box_hold_store
  // .strap pins an SX started there.  SINCE 2026-11-23 (stage 3) THE SAME
  // FOR THE DIVIDER, THE DECIMAL ADDER AND THE VFL MULTIPLIER (boxReleases,
  // below, one switch each; decks/div_box_release, dec_box_release,
  // vfl_box_release).
  //
  // THE INTERLOCK.  The held level stays in the look-ahead (la.retireHead
  // is in rl_exec_resume), so iboxHazard sees it exactly as it sees any
  // pending level: an I-box instruction that reads the accumulator, the
  // factor or the indicator words (eboxRegister), or branches on a non-
  // index indicator, or stores where the level stores, still waits.
  // AN I-BOX STORE'S STORE LEVEL: the switch and the word (the note at
  // storeNeedsLevel, below).
  Bool deferIboxStores = True;
  // >>> EVERY I-BOX INSTRUCTION LOADS A LOOK-AHEAD LEVEL, AND THE LEVEL
  // TAKES E-BOX TIME (fidelity_plan.md A9 step 3, 2026-12-01). <<<
  // Perf. Char. Vol. 1 printed pp.3-22/3-23 (PDF 40-41), "I-box
  // Instructions" item 2: "Each I-box instruction results in one (sometimes
  // more) level of LA being loaded.  This is done to enable the convenient
  // up-dating of certain indicators and to allow interruption action (if
  // needed) to take place in step with other interruptions.  The loaded
  // level may be an index recovery level containing the old contents of an
  // index register ...  It takes 0.9 to 1.2 us to process an LA level
  // corresponding to I-box instructions.  This time cannot be overlapped by
  // concurrent E-box action."  Item 1: "Some I-box instructions require the
  // emptying of the LA" (iboxHazard's drain now waits for these levels too).
  // THE MODEL.  An I-box instruction completed outside the interruption
  // instruction (intPC) loads ONE level at the tail when it completes
  // (loadIboxLevel): its held store level if it has one (holdStoreInLevel),
  // otherwise a level holding no store, kind LaIxRec or LaNoop (Table A-2's
  // names; descriptive, iboxLevelKind).  The old index contents stay in
  // StretchRecovery's levels (A9 (a)); the slot carries the occupancy and the
  // time only.  No slot, no dispatch: an I-box instruction waits while the
  // look-ahead is full.  At the head, once the E-box has finished every
  // older level (no LA-owned instruction in the E-box, units terminated), the
  // level is processed for `iboxLevelClocks` clocks, the last of them its
  // retirement (rl_store_retire), and no E-box level is removed meanwhile.
  // 3 clocks = 0.9 us, the page's lower figure: CHOSEN.  No page splits the
  // 0.9-1.2 us by level kind; R23-9732 Fig 3.2.19 (PDF 111) draws the I-box
  // levels' transfer-indicator timer phases (E.M-bar, E.M, M) without a
  // duration (docs/ibox_la_spec.md, the Fig 3.2.19 table).
  // `iboxLevels` is the switch (False: the levels as before A9 step 3).
  // LANDED TRUE in A9 step 4 (2026-12-01): every moved halt report and
  // re-pinned CYCLES / MEMREADS pin is attributed in fidelity_plan.md §A9
  // step 4, by the classes an instrumented scratch build counted (a level
  // processed between two E-box levels; the look-ahead full of I-box levels;
  // a drain, a halt or an interruption waiting behind them; an I-box store
  // held in a store level only because they were pending).  Three decks were
  // reshaped so that they discriminate again (int_recovery_levels case B,
  // int_recovery_index_stores case 6, vfl_box_release case T).  Table A-2's
  // "sometimes more" (B/BR/BE/NOP, BEW, SIC BEW, the taken SIC CB/CBR) is
  // built behind `iboxMultiLevels` below (A9 step 5); BD, SIC BD, RNX,
  // T/SWAP and EXIC are recorded there, not built.
  Bool iboxLevels = True;
  Bit#(32) iboxLevelClocks = 3;
  // >>> TABLE A-2'S SECOND AND LATER I-BOX LEVELS (fidelity_plan.md A9
  // step 5, 2026-12-02). <<<  Perf. Char. Vol. 1 Table A-2 sheet 2
  // (printed A-11, PDF 70; read in the page image, docs/spec_lookahead.md
  // 1.7) gives the branches more than one level:
  //   B, BR, BE, NOP      NOOP, test
  //   BD                  test, NOOP        "LA pre-cleared"  (NOT BUILT, below)
  //   BEW                 NOOP, 2 test levels
  //   SIC BEW             store, 2 test levels
  //   SIC CB, SIC CBR     IX Rec., Store    "SIC store level will not
  //     if branch taken                      exist if branch is not taken"
  // (test = LAOP 00 "TEST LEVEL", R23-9732 Fig 3.2.19 legend, PDF 111;
  // docs/ibox_la_spec.md 2.3.)  THE MODEL: the instruction's FIRST level is
  // the one loadIboxLevel / holdStoreInLevel already loads when it
  // completes; iboxExtraLevels says how many more it owes, and
  // rl_ilev_extra loads them at the tail, ONE A CLOCK, each into a free
  // slot, in the clocks that follow (la.load takes one level a clock).
  // Until they are loaded the I-box starts nothing new (rl_prepare,
  // prepWouldAct) and no interruption is taken (armInterrupt): the
  // instruction is not finished loading.  rl_ilev_extra takes rl_prepare's
  // place in the arm chain (armIlevExtra) and runs the preparation
  // sequencer's countdown on, so a level loaded during the instruction's
  // own I-box time costs nothing extra.  Each extra level is an I-box level
  // like the first: processed `iboxLevelClocks` at the head (rl_ilev_timer),
  // retired by rl_store_retire.  Its time has no page of its own: the
  // first level's 3 clocks, CHOSEN.  "LA pre-cleared" (BD) is the drain
  // iboxHazard already makes before every unconditional branch but NOP
  // (Perf. Char. Vol. 1 printed p.3-18, PDF 36: "BD ... empty the LA
  // completely"; the drain before B / BR / BE / BEW is the model's own,
  // older choice).  ORDER, SIC CB taken: the model loads the held store
  // level first and the IX Rec. level second, the reverse of the table's
  // listing -- the store is captured against the tail slot in its
  // completion clock (holdStoreInLevel), and the times are equal.
  // RECORDED, NOT BUILT: BD's second level (NOOP) -- the deck tried
  // (decks/ibox_multi_level_time.strap) does not see it: the BD's own
  // I-box time, which StretchTiming already charges as "+2 LA drains"
  // (iboxCycles 11, Perf. Char. Vol. 1 Tables 4-9 "BD = 2 LA drains",
  // docs/spec_lookahead.md 2.2 item 6), outlasts both levels' processing
  // there (measured: 479 with and without it).  That building it would
  // count that time twice is INFERRED, not sourced.  SIC BD's
  // "pre-cleared by 2 test levels" (the levels column prints one store;
  // whether two test levels are loaded besides it is not said).  RNX,
  // T / SWAP, EXIC: their store levels are `storeRowLevels`' (A9 step 8).
  // SEEN since A9 step 6 (4): BR and the taken SIC CBR have deck cases
  // (decks/ibox_multi_level_time, rows C8 and C9: each level dropped gives
  // 594, not 597).  SIC BEW: n = 1 and n = 0 both give 594, so any change
  // from n = 2 is caught, but the deck cannot tell one extra level from
  // none; that the other's time hides inside the SIC's own I-box time is
  // INFERRED, not traced.
  // `iboxMultiLevels` is the switch (False: one level per I-box instruction).
  // Switched on and measured in A9 step 5 part 3 (47 of 447 halts moved,
  // classed by wait counters); LANDED ON in A9 step 6 (2026-12-03), once
  // the six moves part 3 could not explain were traced (five the
  // look-ahead's lowest-slot-first fetch order, one the look-ahead full),
  // step 4's injections were re-run switched on (all caught; the divider
  // deck's case S reshaped), and the two clears and the interrupt gate
  // were tried (docs/fidelity_plan.md A9 step 6).
  Bool iboxMultiLevels = True;
  function Tuple2#(Bit#(2), LaKind) iboxExtraLevels(DecodedInstr d, Bool taken, Bool heldStore);
    Bit#(2) n = 0;
    LaKind k = LaTest;
    case (d) matches
      tagged BranchOrMisc .x &&& (!x.misc):
        case (x.code)
          3'b010, 3'b011, 3'b000, 3'b110: n = 1;               // B, BR, BE, NOP: + test
          3'b001: begin n = 0; k = LaNoop; end                 // BD: + NOOP, RECORDED NOT BUILT (above)
          3'b100: n = 2;                                       // BEW: + 2 test levels
          default: n = 0;
        endcase
      tagged Sic .x: begin
        DecodedInstr inner = decodeHalfWord(x.inner);
        case (inner) matches
          tagged BranchOrMisc .y &&& (!y.misc && y.code == 3'b100): n = 2;   // SIC BEW: + 2 test levels
          tagged CountBranch .*: if (taken) begin                // SIC CB / CBR taken: + the other level
            n = 1; k = heldStore ? LaIxRec : LaStore;
          end
          default: n = 0;
        endcase
      end
      default: n = 0;
    endcase
    return tuple2(iboxMultiLevels ? n : 0, k);
  endfunction
  // The levels the I-box still owes the instruction it last completed
  // (rl_ilev_extra), and the level it loads for each.
  Reg#(Bit#(2)) ilevOwed      <- mkReg(0);
  Reg#(LaLevel) ilevOwedLevel <- mkRegU;
  // The word an I-box store writes, as indexed now, any word; Invalid for
  // every other instruction (iboxStoreWord below drops words 0-31).
  function Maybe#(WordAddr) iboxStoreAddr(DecodedInstr d);
    Maybe#(WordAddr) w = tagged Invalid;
    case (d) matches
      tagged DirIndex .x:
        if (x.code == dixop_SX || x.code == dixop_SV || x.code == dixop_SC
            || x.code == dixop_SR || x.code == dixop_SVA) begin
          HWordAddr ea = effAddr19(st, x.addr, x.idx);
          w = tagged Valid ea[18:1];
        end
      tagged BranchOrMisc .x:
        if (x.misc && x.code == 3'b100)                                   // Z
          w = tagged Valid baWord(effAddr24(st, {x.addr, 5'b0}, x.idx));
      tagged Sic .x: begin
        BitAddr ea = effAddr24(st, x.addr, x.idx);
        w = tagged Valid ea[23:6];
      end
      default: w = tagged Invalid;
    endcase
    return w;
  endfunction
  // The core-storage word an I-box store writes, as indexed now; Invalid
  // for every other instruction and for a word below 32.
  function Maybe#(WordAddr) iboxStoreWord(DecodedInstr d);
    Maybe#(WordAddr) w = iboxStoreAddr(d);
    if (w matches tagged Valid .a &&& a < 32) w = tagged Invalid;
    return w;
  endfunction
  // >>> A STORE INTO AN INDEX WORD IS GIVEN BACK BY THE RECOVERY LEVELS
  // (fidelity_plan.md A9 part (b), 2026-11-30). <<<  An I-box store whose
  // word is 16-31 (SX, SV, SC, SR, SVA, Z or SIC into $X0-$X15) changes
  // an index register, and a recovery level holds the old contents
  // (StretchRecovery's journal loads one for every change of the index
  // words): Perf. Char. Vol. 1 printed p.3-22 (PDF 40), "an index
  // recovery level containing the old contents of an index register to
  // enable the restoration in case of unexpected interruptions"; printed
  // p.3-24 (PDF 42), "All changes in the index registers ... due to the
  // advance processing by the I-box must now be undone".  So it is not
  // counted as a store MADE ahead (storeSeq), and an interruption behind
  // it is recovered: decks/int_recovery_levels.strap case A, and
  // decks/int_recovery_index_stores.strap for SV, SC, SR, SVA, Z and SIC.
  // Until A9 (b) it was counted, and the interruption was taken late.
  // THE MECHANISM IS THE MACHINE'S (A9 (b) step 2, 2026-12-01; each page
  // read in its image): the I box writes index storage itself, at once --
  // Perf. Char. Vol. 1 Tables 4, 6, 7, 8 (printed pp.3-11..3-14, PDF 29-32)
  // time every one of these "to XS" with no LAAR term, and R23-9732 Fig
  // 3.2.27 (PDF 119) routes no I-box store (LAOP 33) into index storage --
  // and a pseudo-store level holds the old contents.  The SCC steps past it
  // (LF on, Fig 3.2.25, PDF 117) unless it was no-op'd or housecleaned
  // (LF reset, Figs 3.2.19, 3.2.22; PDF 111, 114), and then writes the old
  // contents back, the oldest first, nullifying the younger ones to the
  // same index word (Fig 3.2.27, 35.31.03.1): StretchRecovery's `since`.
  // What stays MODEL: the old contents sit in a recovery level, not in a
  // look-ahead slot, and are stored back in one clock, not by the SCC
  // level by level (fidelity_plan.md §A9).  `indexStoresByLevels` is the
  // switch.
  Bool indexStoresByLevels = True;
  function Bool storeGivenBack(DecodedInstr d);
    Bool r = False;
    if (iboxStoreAddr(d) matches tagged Valid .a &&& a >= 16 &&& a <= 31) r = indexStoresByLevels;
    return r;
  endfunction
  // LVE READS A CHAIN OF WORDS (Ref. Manual printed p.29), and iboxHazard
  // tests only the first, so while a store level is pending an LVE could
  // read a held word as storage still has it.  Before the store level the
  // write was in the store queue, which holds every read off.  So an LVE
  // waits for the store levels.  A MODEL rule, the narrowest that keeps
  // the chain from reading a held word; the pages give LVE a look-ahead
  // drain only with its address in index storage (Perf. Char. Vol. 1
  // Tables 4-9, IR column; docs/spec_lookahead.md 2.2 item 6, 3.6).  It
  // costs decks/negative_effective_address.strap 15 clocks (812 -> 827
  // with it removed; tests/run_tests.sh at the run line).
  function Bool lveBehindStore(DecodedInstr d, Vector#(4, LaLevel) nl);
    Bool st_ = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (nl[k].valid && nl[k].ibox && isValid(nl[k].storeAddr)) st_ = True;   // a store level, not an I-box level (iboxLevels)
    Bool lve = False;
    if (d matches tagged DirIndex .x &&& x.code == dixop_LVE) lve = True;
    return lve && st_;
  endfunction
  // The instruction being prepared waits for its pre-clearing test level
  // (the note at preClearLevels).
  function Bool preClearHolds(DecodedInstr d, HWordAddr pc) =
    preClearLevels && !isValid(intPC) && preClears(d) && !pre.cleared(pc);
  Bool prepPreClears = case (prepPrepared) matches
                         tagged Valid {.*, .pd}: preClears(pd);
                         default: False;
                       endcase;
  Bool intWin = st.irqEnabled() && isValid(lastRet)
                && (clk - validValue(lastRet).at) >= 1 && (clk - validValue(lastRet).at) <= 2;
  Bool intRise = isValid(intDue) && !intDuePrev && !isValid(intPC);
  Bool intRecWanted = (intRecReq != intRecAck) || (intRise && intWin);
  // >>> AN EXECUTION OPERATION WAITS OUT AN OLDER LEVEL'S INTERRUPTION
  // (fidelity_plan.md A9 step 7 (c), 2026-12-04). <<<  EX / EXIC already
  // drain the look-ahead before they start (iboxHazard's EX/EXIC note), but
  // the model lets the I-box prepare in the two clocks after a level
  // completed, before its interruption is seen (intWin), and recovery then
  // gives back what ran there (rl_int_recover).  An execution operation's
  // subject may be ANY instruction (Ref. Manual printed p.49, PDF 52), and
  // EXIC steps its pseudo-IC in core storage before the subject runs
  // (printed p.50, PDF 53): neither the step nor a subject's accumulator,
  // transmit or I/O effect is held by a recovery level, so recovery left
  // the pseudo-IC stepped (MEASURED 2026-12-03, a scratch probe of
  // int_recovery_levels case B with an EXIC; decks/int_recovery_exic.strap
  // cases 1-4).  The pages require the interruption to be taken after the
  // older instruction and before the next (printed p.48, PDF 51; p.49:
  // the counter holds "the location plus one" of the interrupting
  // instruction) with the advance undone (Perf. Char. Vol. 1 printed
  // p.3-24, PDF 42).  THE MODEL: EX / EXIC do not start inside that window
  // nor while a recovery is owed (intRecWanted), so the interruption lands
  // first and the operation has not begun.  MODEL, not a page's mechanism:
  // no page read says how the 7030 holds an execution operation back from
  // an older level's interruption (Table A-2 gives EXIC "N stores", store
  // levels, built since A9 step 8 (`storeRowLevels`): MEASURED with this gate
  // off, they hold the step but not a non-index subject's effect, so both
  // stay).  `execOpsWaitWindow` is the
  // switch (False: they start in the window, as before).
  Bool execOpsWaitWindow = True;
  function Bool isExecOp(DecodedInstr d);
    Bool r = False;
    if (d matches tagged BranchOrMisc .x &&& x.misc &&& (x.code == 3'b010 || x.code == 3'b011)) r = True;
    return r;
  endfunction
  function Bool execOpWaits(DecodedInstr d) =
    execOpsWaitWindow && isExecOp(d) && !isValid(intPC) && (intWin || intRecWanted);
  function Bool prepWouldAct();
    Bool r = False;
    if (prepPrepared matches tagged Valid {.len, .di}) begin
      Bool branchLevel = False;   // rl_prepare loads these into a level instead
      if (di matches tagged BranchInd .bi &&& !indexIndicator(bi.indNum)) branchLevel = True;
      // An E-box-class instruction or an indicator branch's guess does not
      // yield: measured, that also moved Perf. Char. Vol. 2's M+ EXTERNAL
      // columns (atlas PDF 100-101) further from the printed times.
      if (!isEboxClass(di) && !branchLevel)
        r = !consoleHolds                       // the program halt trigger (A12)
            && !iboxHazard(st, guessPending, di, prepNl)
            && !(deferIboxStores && isValid(iboxStoreWord(di)) && laFull)
            && !(iboxLevels && laFull)   // its level needs a slot (A9 step 3)
            && ilevOwed == 0                      // the last one's levels are loaded (A9 step 5)
            && !lveBehindStore(di, prepNl)
            && !preClearHolds(di, prepPc)         // its test level first (A9 step 7)
            && !execOpWaits(di)                   // EX / EXIC: the window first (A9 step 7 (c))
            && !(storeFetchForwarding && fwdPending(prepNl));   // case (3): loading waits
    end
    return r;
  endfunction
  // >>> EVERY BOX RELEASES ITS LEVEL, 2026-11-23 (plan §1c 5f stage 3). <<<
  // The FP box's release (yieldToPrepare, besideHold below) for the
  // divider (FP and VFL divide), the decimal adder (VFL decimal add) and
  // the VFL multiplier as well.  The pages make no exception by unit:
  // Perf. Char. Vol. 1 printed p.3-16 (PDF 34), "the local autonomy of
  // the major units: ... the I-box, the look-ahead (LA), the E-box",
  // "Each major unit is responsible for processing at top speed as long
  // as there is data to process", "temporary delays up to several us in
  // one unit can be tolerated without slowing down the entire pipe line";
  // printed p.3-18 (PDF 36), "The processing time of I-box instructions
  // can be largely overlapped by concurrent E-box action".  The E-box is
  // one unit to these pages, its serial (VFL, decimal) and parallel (FP,
  // multiply, divide) parts alike.  The radix converter (DCV, boxKind 2)
  // is left confined: not in this step.  One switch per box; each is the
  // attributing injection for what it moves.
  Bool releaseDivBox = True;
  Bool releaseDecBox = True;
  Bool releaseVflBox = True;
  Bool boxReleases = case (ebox.laBoxWaiting()) matches
                       tagged Valid 4: True;                 // FP box (2026-11-19)
                       tagged Valid 0: releaseDivBox;
                       tagged Valid 1: releaseDecBox;
                       tagged Valid 3: releaseVflBox;
                       default:        False;
                     endcase;
  Bool yieldToPrepare = resumeReady && boxReleases && !resumeYielded
                        && !ebox.busyFor(OwnerIbox) && pseq.remaining == 0
                        && !isValid(intDue) && !intRising && !isValid(intPC)
                        && st.writeReady() && !storeWait(prepNl) && !(clk < xstoreFreeAt)
                        && !pseq.redecode && !prepInstrStored
                        && prepWouldAct();
  Bool armResume   = armResumeBase && !yieldToPrepare;
  // AND IN THE BOX'S HOLD CLOCKS (2026-11-23, plan §1c 5f stage 2): an
  // I-box instruction may start beside the level the FP box (since stage
  // 3, any box that releases: boxReleases) holds while the box works, not
  // only in the clock it answered.  The confinement's
  // reason is gone: what such an instruction does is given back if the
  // held level interrupts (rl_int_recover), and a store it makes waits in
  // a store level (deferIboxStores) -- the undo the 7030 does (Perf.
  // Char. Vol. 1 printed p.3-24; Buchholz §15.6), which the confinement
  // stood in for (the FP box's release note).  `liftHoldClocks` is the
  // switch (part a).
  Bool liftHoldClocks = True;
  Bool besideHold = liftHoldClocks && boxReleases && !resumeReady;
  // An instruction mkEBox's start() REFUSES beside a held level (one that
  // needs a read or a box) has had no effect, so it is not counted as an
  // advance and holds nothing: it is offered again next clock.
  // `uncountRefused` is the switch (part b).
  Bool uncountRefused = True;

  // ---- INTERRUPTION RECOVERY: WHEN (plan §1c 5f, 2026-11-20) ----
  // Buchholz §15.6 (printed p.246, PDF 271): "As soon as the arithmetic-
  // bus counter senses an interrupt, the instruction unit and arithmetic
  // unit are signaled to stop preparing and executing more instructions";
  // the levels after it are housecleaned, "the old contents of the index
  // word" put back for each level "for which the instruction unit has
  // previously modified an index word", and (printed p.247, PDF 272) "the
  // proper instruction-counter setting is sent to the instruction unit to
  // return that unit to the point in the program at which interruption
  // occurred".  In the model the indicator a level sets reaches
  // interruptDue() two clocks after the level completes (StretchStorage
  // latches it; measured with a $display on decks/int_recovery_resume.strap
  // case F: completion at clock 478, the rise at 480), so:
  //   intWin       -- the two clocks after a level completed with the
  //                   system enabled: the next level is NOT removed into
  //                   the E-box (it may be the one the interruption must
  //                   keep from executing); the I-box may still prepare,
  //                   which recovery undoes.  NO DECK REACHES THIS HOLD
  //                   (injected away, 2026-11-20: nothing in the three
  //                   recovery decks moves): a completing level charges
  //                   the E-box countdown, and headReady waits for it, so a younger
  //                   level is removed in the window only after a level
  //                   charged 0 or 1 clock.  Kept for that case.
  //   intRecWanted -- an interruption became due inside that window (or
  //                   did earlier and the recovery is still owed).
  // An interruption due for any other reason (an I/O report, the timer,
  // an I-box instruction's own indicator, or one already due at the
  // level's completion) is taken as before, after the levels drain.
  // (intWin, intRise and intRecWanted are defined above prepWouldAct,
  // which reads them through execOpWaits: the note at execOpsWaitWindow.)

  // ---- AN I-BOX STORE GOES INTO A STORE LEVEL (plan §1c 5f, 2026-11-20) ----
  // THE PAGES.  Perf. Char. Vol. 1 printed p.3-20 (PDF 38): "All 'to-
  // memory' operations involving the main memory from the 7030 CPU are
  // prepared by the I-box and accomplished by the look-ahead", and "In
  // the case of I-box store type instructions (SX, SV, SC, SR, SVA, R,
  // RXZ, T, SWAP, etc.) the store operands are already available during
  // I-box processing time and can be converted to ECC check bits during
  // shipment to LA"; Table A-2 (PDF 69, docs/spec_lookahead.md 1.7): SX,
  // Z, SV, SC, SR, SVA and a taken SIC each load a "store" level.
  // Buchholz §15.3 (printed p.240, PDF 265): the store-check counter
  // "designates the next level from which an operand is to be sent to
  // storage" -- the ring counters advance level by level, in order -- and
  // §15.5 (printed p.246, PDF 271): "The arithmetic-bus counter first
  // tests whether an interrupt is waiting, which would cause the present
  // sequence to be abandoned".  So a store an I-box instruction made
  // AHEAD of an older level reaches storage only after that level, and an
  // interruption the older level raises housecleans it first: "The
  // instruction and look-ahead units may be working on instructions which
  // may never recur after the interruption and which, therefore, should
  // leave no traces" (§15.1, printed p.230, PDF 255).
  // THE MODEL.  An I-box store into core storage that completes while a
  // level is pending (or in the interruption window after one completed,
  // or with a recovery owed) is still executed as before, but its write
  // is held (StretchStorage captureStore) in a STORE LEVEL loaded at the
  // tail: kind LaStore, ibox, storeAddr = the word.  It is the look-ahead's
  // like any level -- younger readers wait for it (levelHolds, waitFor,
  // the instruction-word compare), a drain waits for it, cancelAll
  // housecleans it (its store is then never made) -- and rl_store_retire makes the store
  // when it reaches the head, outside the window, as the E-box removal
  // waits.  No E-box time, and no I-box time beyond the arm clock: the
  // "0.9 to 1.2 us to process an LA level corresponding to I-box
  // instructions" (printed p.3-22, PDF 40) is charged only with
  // `iboxLevels` on (A9 step 3; landed on in step 4): then `iboxLevelClocks` at the
  // head (rl_ilev_timer), for this level and for every other I-box level.  NOT HELD: a store into
  // words 0-31 (written at once, as before; words 7-15 wait on a pending
  // level by iboxHazard, the index words 16-31 are given back by the
  // recovery levels, words 1-6 are not), and the LAAR is not modelled
  // for it (Table A-2 says "yes"; the model's one LAAR is FP-only).
  // T/SWAP, RNX and EXIC's step: held since A9 step 8 (`storeRowLevels`).
  // deferIboxStores is the switch the attributing injection turns off.
  // (deferIboxStores and iboxStoreWord are above prepWouldAct.)
  Bool storeNeedsLevel = deferIboxStores && !isValid(intPC)
                         && (la.count() != 0 || intWin || intRecWanted);
  // In the clock the I-box store completes: hold it in a store level.
  function Action holdStoreInLevel(HWordAddr pc, InstrLen len, DecodedInstr d, WordAddr w) =
    action
      la.load(LaLevel{valid: True, kind: LaStore, ibox: True, di: d, pc: pc, len: len, da: tagged Invalid,
                      data: tagged Invalid, fetchIssued: False, da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
                      branch: False, target: 0, storeAddr: tagged Valid w,
                      storeAddr2: tagged Invalid, carry: LaCarry{addr: 0, lbo: 0}});
      st.captureStore(la.tail(), w);
    endaction;
  // >>> THE STORE ROWS: T / SWAP, RNX AND EXIC HOLD EACH STORED WORD IN A
  // STORE LEVEL (fidelity_plan.md A9 step 8, 2026-12-04). <<<  Perf. Char.
  // Vol. 1 Table A-2 sheet 1 (printed A-10, PDF 69, the page image): RNX
  // "test, store, NOOP"; T and SWAP "test, stores, NOOP", "Each N is
  // doubled in SWAP"; EXIC "N stores".  TR00.722 p.37 (PDF 39): each
  // transmitted word is loaded as a store level, and a final level holds
  // the IC and indicators.  The store reaches storage when its level
  // reaches the store-check counter, and an interruption an older level
  // raises housecleans it (Buchholz §15.3, §15.6; the note above).
  // THE MODEL (behind `storeRowLevels`).  Each instruction reports the
  // core-storage word it writes IN THE CLOCK IT WRITES IT: the transmit's
  // first word and RNX's store in ExecDone.rowStore, every later word of a
  // T / SWAP from mkXmitBox's step (two a word for SWAP, its phases 1 and
  // 2), and EXIC's pseudo-IC step from mkEBox.resume.  The core holds the
  // word in a store level loaded at the tail in that clock (holdStoreInLevel,
  // StretchStorage captureStore, which since this step also catches RNX's
  // writeWordTail) when a level is needed -- for the instruction's own
  // first store as for SX (storeNeedsLevel: an older level pending, the
  // interruption window, a recovery owed), and for a transmit's later
  // words also while an earlier held store of it is still pending, so the
  // stores reach storage in order.  A store level is an I-box level
  // (`iboxLevelClocks` at the head, rl_ilev_timer) and is retired by
  // rl_store_retire.  THE FALLBACK: with the look-ahead full the word is
  // written at once and counted as a store MADE ahead (storeSeq), so an
  // interruption behind it meets the `stored` backstop, as before.  Words
  // 0-31 are never held (StretchStorage writes them to registers at once):
  // 16-31 are given back by the recovery levels, 0-15 are counted as made.
  // When the instruction's first store is held, its final NOOP level is
  // owed and loaded after (rl_ilev_extra): Table A-2's order, stores then
  // NOOP.  A SWAP loads its NOOP when it starts, before its stores (its
  // first store comes from the box), as before this step.
  // DURING THE TRANSFER (the store-level parts of busyXfer): a held store at
  // the head may retire between the box's words (retireBesideXmit; the box
  // does not step in that clock, so a release never meets the box's
  // write); the box does not read or write a word held in a pending level
  // until it has retired (xmitWaitsHeld: a word moved twice in one
  // transmit, T,n,A,A+1, must read what the transmit stored, Ref. Manual
  // printed p.30); and an interruption owed is taken between two words
  // (recoverBesideXmit), housecleaning the held stores and dropping the
  // rest of the transfer (xbox.abort), the instruction counter returned to
  // the transmit -- or, if any of its words was made (the fallback), not
  // recovered (`stored`) and the transfer goes on.  These three are what
  // keep the box from waiting for ever on a level that waits on a recovery
  // that waits on the box.
  // NOT BUILT: a store level for every word whether or not a level is
  // needed (the table's occupancy; Table 9's loop time, fit to atlas PDF
  // 107, already holds the transmit's time, and A9 step 7 (b) MEASURED a
  // level's time charged on top as +4.0 on every T cell); T / SWAP's LAAR
  // "N times" (the model's one LAAR is FP-only); EXIC's LAAR, printed "No
  // times" (ambiguous).  `storeRowLevels` is the switch (False: these
  // stores are written at once and T / SWAP / RNX are counted as made when
  // they start, as before).  LANDED TRUE in A9 step 8 (2026-12-05): switched
  // on, 451 of the suite's 453 halt reports were identical; the two that
  // moved are the backstop decks (int_recovery_levels case B,
  // preclear_test_level), now at the pages' values, their read and clock
  // moves TRACED to the recovery (fidelity_plan.md §A9 step 8).  Reached
  // there only by a FIRST store with a recovery owed: a transmit, SWAP or
  // RNX reads before it stores, so the latch clocks have passed, and an
  // owed interruption is taken before a SWAP's first write.  The later-word
  // paths (xmitWaitsHeld, retireBesideXmit, the fallback, SWAP's second
  // store) are built and NOT REACHED by any deck (injections NOT CAUGHT,
  // tests/run_tests.sh at decks/store_row_levels).
  Bool storeRowLevels = True;
  function Bool rowInstr(DecodedInstr d);
    Bool r = False;
    case (d) matches
      tagged Transmit .*: r = True;
      tagged DirIndex .x: r = (x.code == dixop_RNX);
      default: r = False;
    endcase
    return r;
  endfunction
  // A store row's word: held only in core storage; counted as made unless
  // the recovery levels give it back (16-31).
  function Bool rowHoldable(Maybe#(WordAddr) w) = isValid(w) && validValue(w) >= 32;
  function Bool rowCounts(Maybe#(WordAddr) w) =
    isValid(w) && !(indexStoresByLevels && validValue(w) >= 16 && validValue(w) <= 31);
  Vector#(4, LaLevel) laNow = la.levels();
  function Bool heldStoreAt(WordAddr w);
    Bool r = False;
    for (Integer k = 0; k < 4; k = k + 1)
      if (laNow[k].valid && laNow[k].ibox &&& laNow[k].storeAddr matches tagged Valid .a &&& a == w) r = True;
    return r;
  endfunction
  Bool heldStorePending = False;
  for (Integer k = 0; k < 4; k = k + 1)
    if (laNow[k].valid && laNow[k].ibox && isValid(laNow[k].storeAddr)) heldStorePending = True;
  // The instruction's own store (first word, RNX, EXIC's step) ...
  function Bool rowHolds(Maybe#(WordAddr) w) =
    storeRowLevels && rowHoldable(w) && storeNeedsLevel && !laFull;
  // ... and a transmit's later words.
  Bool xmitNeedsLevel = storeRowLevels && deferIboxStores && !isValid(intPC)
                        && (intWin || intRecWanted || heldStorePending);
  // THE I-BOX LEVEL WITH NO STORE (iboxLevels, the note at deferIboxStores).
  // Its kind is descriptive only (LaLevel's note): IX Rec. for an
  // instruction that can change an index word, NOOP (indicator transfer
  // only) otherwise.  Table A-2 (printed A-10..A-12, PDF 69-71) is not
  // transcribed row by row here: the split is by instruction class.
  function LaKind iboxLevelKind(DecodedInstr d);
    LaKind k = LaNoop;
    case (d) matches
      tagged DirIndex .x:   k = (x.code == dixop_SX || x.code == dixop_SV || x.code == dixop_SC
                                 || x.code == dixop_SR || x.code == dixop_SVA) ? LaNoop : LaIxRec;
      tagged ImmIndex .x:   k = LaIxRec;
      tagged CountBranch .x: k = LaIxRec;
      tagged Sic .x:        k = LaIxRec;
      default:              k = LaNoop;
    endcase
    // a store into an index word changes an index register
    if (iboxStoreAddr(d) matches tagged Valid .a &&& a >= 16 &&& a <= 31) k = LaIxRec;
    return k;
  endfunction
  function Action loadIboxLevel(HWordAddr pc, InstrLen len, DecodedInstr d) =
    action
      la.load(LaLevel{valid: True, kind: iboxLevelKind(d), ibox: True, di: d, pc: pc, len: len, da: tagged Invalid,
                      data: tagged Invalid, fetchIssued: False, da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
                      branch: False, target: 0, storeAddr: tagged Invalid,
                      storeAddr2: tagged Invalid, carry: LaCarry{addr: 0, lbo: 0}});
    endaction;
  // In the clock an I-box instruction loads its first level: what it owes
  // besides (iboxMultiLevels; rl_ilev_extra loads them).  `held`: the first
  // level is a held store level.
  function Action oweIboxLevels(HWordAddr pc, InstrLen len, DecodedInstr d, Bool taken, Bool held, Bool rowHeld) =
    action
      match {.n0, .k0} = iboxExtraLevels(d, taken, held);
      // A store row whose first store is held owes its final NOOP
      // (`storeRowLevels`): Table A-2's "stores, NOOP".
      Bit#(2) n = rowHeld ? 1 : n0;
      LaKind  k = rowHeld ? LaNoop : k0;
      if (n != 0) begin
        ilevOwed <= n;
        ilevOwedLevel <= LaLevel{valid: True, kind: k, ibox: True, di: d, pc: pc, len: len, da: tagged Invalid,
                                 data: tagged Invalid, fetchIssued: False, da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
                                 branch: False, target: 0, storeAddr: tagged Invalid,
                                 storeAddr2: tagged Invalid, carry: LaCarry{addr: 0, lbo: 0}};
      end
    endaction;
  // The clock the head I-box level began its processing (rl_ilev_timer).
  // A ConfigReg: rl_prepare reads it (armStoreRetire is in armPrepare) and
  // the timer, which reads registers rl_prepare writes, writes it; a plain
  // Reg made the two conflict and the timer starved rl_prepare.
  Reg#(Maybe#(Bit#(32))) ilevFrom <- mkConfigReg(tagged Invalid);
  Bool ilevDone = !iboxLevels
                  || (isValid(ilevFrom) && clk - validValue(ilevFrom) + 1 >= iboxLevelClocks);
  Bool headStore = la.count() != 0 && la.headLevel().ibox;
  // THE STORE-LEVEL PARTS OF A TRANSFER (`storeRowLevels`, the note there):
  // the box draining is the only transfer in progress ...
  Bool onlyXmit = xbox.busy && !isValid(ioPending) && !st.storeTailPending() && !isValid(pendingTailWrite);
  // ... a held store at the head retires between its words ...
  Bool retireBesideXmit = storeRowLevels && onlyXmit && la.count() != 0
                          && isValid(la.headLevel().storeAddr);
  // ... an interruption owed is taken between two words ...
  Bool recoverBesideXmit = storeRowLevels && onlyXmit && xbox.quiet;
  // ... and the box does not touch a word a pending level holds.
  Bool xmitWaitsHeld = False;
  if (xbox.current matches tagged Valid .xc)
    xmitWaitsHeld = storeRowLevels && xbox.quiet
                    && (heldStoreAt(xc.src) || (!xbox.phase2 && heldStoreAt(xc.dst)));
  Bool armStoreRetire = !armRecover && (!busyXfer || retireBesideXmit) && !ixs.pending
                        && !resumeReady && headStore && !intWin && !intRecWanted
                        && (st.writeReady() || !isValid(la.headLevel().storeAddr))
                        && ilevDone;
  Bool armIntRecover = intRecWanted && !armRecover && (!busyXfer || recoverBesideXmit) && !ixs.pending
                       && !ebox.busy();
  Bool armRemove   = armRemoveBase && !intWin && !intRecWanted;

  // >>> THE END OF AN EXECUTION OPERATION WHILE DISABLED, 2026-12-24
  // (execOpExceptions; Ref. Manual printed p.50, PDF 53). <<<  "At the
  // completion, termination, or suppression of an execution operation,
  // interruption is always permitted", and "further interruptions cannot
  // occur until either the system is enabled or another execution
  // operation is completed".  st.execOpOn is set at the operation's
  // dispatch (mkEBox.start) and is still on when it, its transfer and its
  // index write are done: that is the boundary (xEnd).  If no masked
  // indicator is on, rl_exec_end takes the flag down and nothing else
  // happens: no clock is lost, and rl_exec_over has already ended the
  // monitoring for whatever is dispatched in this clock.  If one is,
  // rl_prepare waits for the interrupt latch (xSeen: one clock, so the
  // latch has seen the operation's own indicators) and rl_interrupt takes
  // that one interruption, the enable bit untouched.
  Bool xEnd  = execOpExceptions && st.execOpOn() && !ebox.busy() && !busyXfer && !ixs.pending;
  Bool xWant = xEnd && !st.irqEnabled() && (st.readIndicators() & st.readMask()) != 0;
  Maybe#(Tuple2#(Bit#(6), WordAddr)) dueNow =
    isValid(intDue) ? intDue : ((xWant && xSeen) ? st.interruptDueAny() : tagged Invalid);
  Bool armInterrupt = !armRecover && !busyXfer && !ixs.pending
                      && !resumeReady && !headReady && !intRecWanted
                      && !isValid(intPC)          // one instruction, then done
                      && la.count() == 0 && !ebox.busy() && pseq.remaining == 0
                      && ilevOwed == 0            // the instruction's levels all loaded (A9 step 5)
                      && isValid(dueNow);
  Bool armPrepareSlot = !armRecover && !busyXfer && !ixs.pending && !armIntRecover
                     && !armStoreRetire
                     && (!resumeReady || yieldToPrepare) && (!headReady || (armRemoveBase && !armRemove))   // removal held by intWin only
                     && !armInterrupt;
  // An interruption wanted at the end of an execution operation, disabled,
  // holds rl_prepare (xWant); with none wanted no clock is lost.
  // The levels the operation still owes are loaded first (an EXIC's store
  // levels, rl_ilev_extra): the interruption waits for them to drain.
  // Enabled, an interruption the latch does not show yet holds it the same
  // way (intRising, the note at intDue).
  Bool armExecHold = armPrepareSlot && (xWant || intRising) && !(ilevOwed != 0 && !laFull);
  Bool armPrepareBase = armPrepareSlot && !armExecHold;
  // AN OWED I-BOX LEVEL (iboxMultiLevels, the note at iboxExtraLevels) is
  // loaded in rl_prepare's place: the I-box is still loading the
  // instruction it completed.  Needs a free slot; while there is none the
  // I-box waits (rl_prepare's ilevOwed branch).
  Bool armIlevExtra = armPrepareBase && ilevOwed != 0 && !laFull;
  // THE PRE-CLEARING TEST LEVEL (the note at preClearLevels)
  // is loaded in rl_prepare's place too, when rl_prepare would otherwise
  // reach the instruction (the ladder it walks: the same terms), with a
  // free slot, and once per instruction.
  Bool preClearWants = preClearLevels && !isValid(intPC) && prepPreClears && !consoleHolds
                       && !pre.pending && !pre.cleared(prepPc)
                       && !laFull && ilevOwed == 0
                       && !ebox.busyFor(OwnerIbox) && pseq.remaining == 0 && !isValid(intDue)
                       && st.writeReady() && !xoverPending(prepNl) && !(clk < xoverLoadFreeAt)
                       && !(storeFetchForwarding && fwdPending(prepNl))
                       && !storeWait(prepNl) && !(clk < xstoreFreeAt)
                       && !pseq.redecode && !prepInstrStored;
  Bool armPreClear = armPrepareBase && !armIlevExtra && preClearWants;
  // THE FETCH ALERT AND THE E-BOX-CLASS INTERRUPTION INSTRUCTION, in
  // rl_prepare's place too (A13, 2026-12-24; rl_fetch_alert, rl_int_ebox).
  Bool prepEbox = case (prepPrepared) matches
                    tagged Valid {.*, .pd}: isEboxClass(pd);
                    default: False;
                  endcase;
  Bool drained  = la.count() == 0 && !ebox.busy() && ilevOwed == 0 && !guessPending;
  Bool storesIn = st.writeReady() && !st.storesPending() && !(clk < laarFreeAt) && !(clk < xstoreFreeAt)
                  && !(clk < xoverLoadFreeAt) && !(clk < xoverLaarFreeAt);
  Bool armFetchAlert = armPrepareBase && !armIlevExtra && isValid(prepAlert) && !intE.active
                       && drained && storesIn && pseq.remaining == 0
                       && (isValid(intPC) || !isValid(intDue)) && !intWin && !intRecWanted
                       && !prepInstrStored && !consoleHolds;
  Bool armIntEbox = armPrepareBase && !armIlevExtra && isValid(intPC) && (intE.active || prepEbox);
  Bool armPrepare  = armPrepareBase && !armIlevExtra && !armPreClear && !armFetchAlert && !armIntEbox;

  (* fire_when_enabled *)
  // THE CLOCKS THE E-BOX'S TIME DOES NOT COUNT (eArm's note).
  rule rl_eclk;
    eArmPrev <= eArm;
  endrule
  rule rl_term_hold (!eArmPrev);
    ebox.holdTerm();
  endrule

  // THE I-BOX LEVEL'S PROCESSING AT THE HEAD (iboxLevels, the note at
  // deferIboxStores): it starts when the level is the head and the E-box has
  // finished every older level, and cannot overlap E-box action.  Writes only
  // ilevFrom; never in rl_store_retire's clock, which clears it.
  rule rl_ilev_timer (running && iboxLevels && !armStoreRetire);
    Bool headI = la.count() != 0 && la.headLevel().ibox;
    if (!headI) begin
      if (isValid(ilevFrom)) ilevFrom <= tagged Invalid;
    end
    else if (!isValid(ilevFrom) && !ebox.busyFor(OwnerLA) && ebox.unitsTerminated()
             && !intWin && !intRecWanted && !armRecover)
      ilevFrom <= tagged Valid clk;
  endrule

  // THE CLOCK A PRE-CLEARING TEST LEVEL REACHES THE HEAD (preClearCredits):
  // every older level has left, the clock a drain (iboxHazard) let the
  // instruction start before A9 step 7.
  rule rl_preclear_head (running && pre.pending && la.count() != 0
                         && la.headLevel().kind == LaTest && preClears(la.headLevel().di));
    pre.atHead(clk);
  endrule

  // THE SECOND AND LATER LEVELS OF A MULTI-LEVEL I-BOX INSTRUCTION
  // (iboxMultiLevels, the note at iboxExtraLevels): one a clock, at the
  // tail.  The preparation sequencer's countdown runs on, as in every arm.
  // Injections, OBSERVED with the switch on (A9 step 5 part 3, scratch
  // copies): no slot test (armIlevExtra without la.count() < 4) -- the
  // divider box-release deck 921 -> 910 and CONNECT TO MEMORY 539 -> 512,
  // caught (part 3, on the divider deck's old shape).  Re-tried on the
  // landed tree (A9 step 6 (7), the divider deck reshaped): the divider
  // deck fails wherel (0x0211c... for 0x02116...), CONNECT TO MEMORY fails
  // d8_29_then_31 and da_61_then_59 -- caught, by data checks on both.
  // NOT CAUGHT: rl_prepare's owed-level stall removed (tried on
  // the multi-level, CWF DF, divider and CM decks); armInterrupt's
  // ilevOwed test removed, and either `ilevOwed <= 0` clear removed
  // (tried on DS/BB, I/O status, branch guess, int_recovery_store and
  // _levels -- all xfull 0, where a level is owed one clock, so the decks
  // least able to catch them).  Tried in A9 step 6 (5) on decks with
  // xfull > 0 and int > 0: the recovery clear removed is CAUGHT
  // (cwf_df_fetch_type 6886 -> 6938, vfl_refill_df 1513 -> 1554); the
  // wrong-guess clear removed is CAUGHT by decks/ilev_guess_clear (154 ->
  // 155); armInterrupt's ilevOwed test is never reached (a probe: 0 times
  // in the whole suite), kept as the rule, recorded unreached.
  // INFERRED why the stall is redundant: a level stays owed only while
  // the look-ahead is full, when the next instruction has no slot either.
  rule rl_ilev_extra (running && armIlevExtra);
    la.load(ilevOwedLevel);
    ilevOwed <= ilevOwed - 1;
    pseq.runOn;
    eArm.send;
  endrule

  // THE PRE-CLEARING TEST LEVEL OF T / SWAP / RNX (the note at
  // preClearLevels): loaded at the tail, LaTest, an I-box level like
  // any other (processed at the head by rl_ilev_timer, retired by
  // rl_store_retire, housecleaned by cancelAll).
  rule rl_preclear (running && armPreClear);
    match {.plen, .pdi} = validValue(prepPrepared);
    la.load(LaLevel{valid: True, kind: LaTest, ibox: True, di: pdi, pc: prepPc, len: plen, da: tagged Invalid,
                    data: tagged Invalid, fetchIssued: False, da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
                    branch: False, target: 0, storeAddr: tagged Invalid,
                    storeAddr2: tagged Invalid, carry: LaCarry{addr: 0, lbo: 0}});
    pre.loaded(prepPc, (la.count() == 0) ? tagged Valid clk : tagged Invalid);
    pseq.runOn;
    eArm.send;
  endrule

  rule rl_clock (running);
    clk <= clk + 1;
    // ---- THE OSCILLATOR PULSE ----
    // Reference Manual printed p.34: "The timer runs whenever the
    // machine is operating, which includes also the execution of BRANCH
    // ENABLED AND WAIT."  `stepping` IS this model's "the machine is
    // operating" signal -- a run latch the harness raises once and
    // never while it is loading the program image or reading results --
    // so the pulse is generated here rather than by a free-running rule
    // inside StretchStorage, which would count the timer down through
    // gen_tb.py's loader (one clock per word, thousands of them) and
    // hand the first instruction a timer that was already stale.  BEW
    // does not stop the clock in this model (it is a self-branch the
    // harness leaves running), so p.34's named case needs nothing extra.
    Bit#(17) acc = oscAcc + fromInteger(oscPulseNumer);
    if (acc >= fromInteger(oscPulseDenom)) begin
      acc = acc - fromInteger(oscPulseDenom);
      st.oscillatorPulse();
      if (!isValid(ioPending)) ioDev.tapeClock;   // a rewind ends (StretchIO)
    end
    oscAcc <= acc;
  endrule

  // ---- Look-ahead: collect arrived operands, issue one fetch ----
  // (No fire_when_enabled on this rule or rl_ic_controls: they share the
  // look-ahead / Y-buffer bus channels with the exported `mem`
  // interface, and at the synthesized boundary bsc must assume the
  // harness could call those methods while the latch is up. It never
  // does -- it reads only between phases -- but that is a harness
  // fact, not something the scheduler can prove here.)
  rule rl_la_fetch (running);
    la.collect();
  endrule

  // ---- IC controls: run every clock, alongside the instruction FSM ----
  rule rl_ic_controls (running);
    Bool restart = (restartSeq != restartSeen) || (branchSeq != branchSeen);
    // While the interruption instruction is in flight the fetch stream
    // follows IT, not the instruction counter -- the counter is
    // deliberately standing still (p.48).
    HWordAddr fetchPC = fromMaybe(pcReg, intPC);
    ibuf.advance(fetchPC[18:1], restart);
    // The entered instruction's word is used up once the counter leaves it
    // (the console's hooks, above yz).  Not on a restart: a setPC made
    // before the entry is still pending in the first clock.
    if (entered && fetchPC[18:1] != enterAt) enterSeen <= enterReq;

    if (restart) begin
      restartSeen <= restartSeq;
      branchSeen <= branchSeq;
    end
  endrule

  // UNDO THE I-BOX'S ADVANCE: the index words and the index indicators
  // as they stood at a level's load (both recoveries; Perf. Char. Vol. 1
  // printed p.3-24, PDF 42: "All changes in the index registers and/or
  // index indicators due to the advance processing by the I-box must now
  // be undone"), stored back from the recovery levels loaded after it
  // (StretchRecovery's `since`).  keepX / keepInd leave what the level
  // itself wrote.  A recovery level it needs that the model no longer
  // keeps FAILS LOUD (StretchRecovery's RecDepth).
  function Action undoAdvance(LevelMark m, Bit#(16) keepX, Bool keepInd) =
    action
      RecUndo u = rlev.since(m.pos);
      if (u.lost) begin
        $display("FAIL StretchCore: recovery needs a recovery level the model no longer keeps (StretchRecovery RecDepth)");
        $finish(1);
      end
      Bit#(16) unchanged = 0;
      for (Integer j = 0; j < 16; j = j + 1) unchanged[j] = pack(!isValid(u.x[j]));
      st.restoreIndex(map(fromMaybe(0), u.x), keepX | unchanged);   // keepX's words are left as they are
      rlev.restored;
      if (!keepInd) begin
        Word64 ind = st.readIndicators();
        st.setIndicatorBits((ind & ~indexIndMask) | (fromMaybe(ind, u.ind) & indexIndMask));
      end
    endaction;

  // What a completing level wrote into the index words itself (RetiredLevel).
  function Bit#(16) ownIndexWrites(LaLevel h, ExecDone o);
    Bit#(16) k = 0;
    if (o.idxWrite matches tagged Valid {.j, .*}) k[j] = 1;
    if (o.tailWrite matches tagged Valid {.a, .*} &&& a >= 16 &&& a <= 31) k[a - 16] = 1;
    if (h.storeAddr matches tagged Valid .a &&& a >= 16 &&& a <= 31) k[a - 16] = 1;
    if (h.storeAddr2 matches tagged Valid .a &&& a >= 16 &&& a <= 31) k[a - 16] = 1;
    return k;
  endfunction
  // An E-box-class instruction's look-ahead level, from what mkIndexModify
  // made of it.  Its hazards (waitFor, fwd) are the loader's to fill in.
  function LaKind eboxLevelKind(DecodedInstr di, PreparedExec prep);
    Maybe#(LaParts) lparts = laParts(di, prep.crosses, hasProgressive(di));
    LaKind lkind = Whole;
    if (lparts matches tagged Valid .lp &&& lp.n == 1) lkind = lp.kinds[0];
    return lkind;
  endfunction
  function LaLevel eboxLevel(DecodedInstr di, HWordAddr pc, InstrLen len, ZMod zm, LaKind lkind) =
    LaLevel{valid: True, kind: lkind, ibox: False, di: di, pc: pc, len: len, da: zm.da,
            data: tagged Invalid, fetchIssued: False, da2: zm.da2, data2: tagged Invalid,
            fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
            branch: False, target: 0, storeAddr: zm.prep.storeAddr,
            storeAddr2: zm.prep.storeAddr2, carry: zm.carry};

  function Action noteRetired(LaLevel h, ExecDone o) =
    action
      // The interruption instruction's own level leaves no recovery point:
      // the instruction counter was never stepped for it (rl_int_ebox).
      lastRet <= intE.active ? tagged Invalid
                 : tagged Valid RetiredLevel{pc: h.pc, len: h.len, rec: rlev.mark(la.head()),
                                           keepX: ownIndexWrites(h, o),
                                           ownInd: isValid(o.idxWrite), at: clk};
    endaction;

  // The interruption's own watcher: the edge of interruptDue() and the
  // owed recovery (intRecReq).  Reads what the arms write and writes only
  // ConfigRegs the arms read, so it sits after them in the clock.
  (* fire_when_enabled *)
  rule rl_int_watch (running);
    intDuePrev <= isValid(intDue);
    Word64 indNow = st.readIndicators();
    indPrev <= indNow;
    Bool levelClock = isValid(lastRet) && clk == validValue(lastRet).at + 1
                      && iboxAt != validValue(lastRet).at;
    if ((indNow & ~indPrev & ~indexIndMask) != 0 && !levelClock)
      otherSeq <= otherSeq + 1;
    if (intRise && intWin && !armIntRecover) intRecReq <= intRecReq + 1;
  endrule

  // >>> INTERRUPTION RECOVERY, 2026-11-20 (plan §1c 5f). <<<  The level
  // that completed last (lastRet) raised an interruption: as for a wrong
  // branch, cancel the younger levels, give back the index words and index
  // indicators the I-box changed after that level was loaded, and return
  // the instruction counter to the instruction after it; rl_interrupt then
  // takes the interruption there (Ref. Manual printed p.48: "at the end of
  // the operation during which the indicator is turned on", "before
  // execution of the next instruction").  Nothing to give back (nothing
  // prepared after the level): no effect.
  // A STORE TO CORE STORAGE an I-box instruction made ahead (SX, SV, SC,
  // SR, SVA, Z, SIC) is in a store level since 2026-11-20 (the note at
  // deferIboxStores) and is housecleaned with the younger levels: never
  // made.  A store into an index word (16-31) is given back by the
  // recovery levels since A9 (b) (storeGivenBack; the machine's own
  // pseudo-store route, R23-9732 Figs 3.2.19-3.2.27).  NOT GIVEN BACK: an
  // I-box store MADE ahead -- into words 0-15, a store row's fallback
  // with the look-ahead full (`storeRowLevels`; before A9 step 8 every
  // T/SWAP/RNX, which decks/int_recovery_levels.strap case B reached), or
  // any store while
  // deferIboxStores is off -- so when one has started since the level's
  // load there is no recovery at all (`stored`, below); and any indicator
  // other than the index ones.  No time is charged for the housecleaning: no page found
  // gives a number for it (Perf. Char. Vol. 1 PDF 11 and 63 list its
  // steps only), so the I-box's own countdown runs on.
  rule rl_int_recover (running && armIntRecover);
    intRecAck <= intRecReq;
    let r = validValue(lastRet);
    HWordAddr nxt = r.pc + ((r.len == Full) ? 2 : 1);
    Bool advanced = advSeq != r.rec.adv;
    Bool stored   = storeSeq != r.rec.sto;
    Bool foreign  = otherSeq != r.rec.oth;
    if (foreign)
      // SOMETHING ELSE RAISED AN INDICATOR since the level's load (the
      // WHOSE INDICATOR note at otherSeq): no recovery, taken after the
      // drain as before 2026-11-20.
      $display("StretchCore: interruption at half-word %0d NOT recovered: an indicator rose outside the level's completion", nxt);
    else if (stored)
      // AN I-BOX STORE WAS MADE AHEAD (one not held in a store level, the
      // note above): it cannot be taken back, and returning the counter
      // would run it (and what led to it) AGAIN when the routine returns
      // -- "LX / V+I / SX" behind the level would count twice.  So no
      // recovery: the interruption is taken after the levels drain, late,
      // as before 2026-11-20 (the wrong-way recovery never meets this:
      // iboxHazard holds an I-box store while a guess is pending).  The
      // backstop since the store level (docs/NEXT.md); REACHED by
      // decks/int_recovery_levels.strap case B (a TI), A9 (b), until A9
      // step 8 held the TI's store (`storeRowLevels`): no suite section
      // prints this line since (its log windows, run s8onrun).
      $display("StretchCore: interruption at half-word %0d NOT recovered: an I-box store ran ahead", nxt);
    else if (advanced || la.count() != 0 || pcReg != nxt) begin
      if (advanced) undoAdvance(r.rec, r.keepX, r.ownInd);
      la.cancelAll();      // with any store levels: their stores are never made
      if (storeRowLevels && xbox.busy) xbox.abort;   // and the rest of a transfer they held (A9 step 8)
      ilevOwed <= 0;       // and any level the youngest instruction still owed (A9 step 5)
      pre.forget;          // and a pre-clearing test level (A9 step 7)
      guessPending <= False;
      pcReg <= nxt;
      // THE REFETCH COSTS TWO CLOCKS THE PAGES DO NOT GIVE: rl_interrupt
      // follows and restarts the fetch at the routine, throwing this one
      // away (MEASURED, injection: without this restart
      // fp_box_interrupt_landing runs 424 clocks / 36 reads, every other
      // pin unchanged; with it 426 / 40).  Kept because without it pcReg
      // moves with no restart, and nothing guarantees an interruption then
      // follows (an index indicator undone here may have been its cause).
      // docs/NEXT.md "AN INTERRUPTION RAISED BY A LEVEL" item 5.
      branchSeq <= branchSeq + 1;
      pseq.discard;
      $display("StretchCore: interruption recovery to half-word %0d (index %s, %0d younger level(s) cancelled)",
               nxt, advanced ? "restored" : "unchanged", la.count());
    end
    eArm.send;
    pseq.runOn;
    haltedReg <= False;
  endrule

  // THE STORE LEVEL REACHES THE STORE-CHECK COUNTER: its held store goes
  // to storage, in order (the note at deferIboxStores).  Not in the two
  // clocks after a level completed, nor with a recovery owed: the level
  // ahead of it may yet be the one an interruption belongs to.
  rule rl_store_retire (running && armStoreRetire);
    if (isValid(la.headLevel().storeAddr)) st.releaseCaptured(la.head());   // a no-op / IX Rec. level holds no store
    if (la.headLevel().kind == LaTest && preClears(la.headLevel().di))
      pre.retired;          // a pre-clearing test level: the instruction may start (A9 step 7)
    la.retireHead();
    if (iboxLevels) ilevFrom <= tagged Invalid;
    eArm.send;
    if (!xbox.busy) pseq.runOn;   // not under a transfer (rl_xmit's rule: the note on `ib`)
    haltedReg <= False;
  endrule

  (* mutually_exclusive = "rl_recover, rl_io, rl_tail_write, rl_idx_write, rl_exec_resume, rl_au_remove, rl_prepare, rl_int_recover, rl_store_retire, rl_fetch_alert, rl_int_ebox, rl_exec_hold" *)
  rule rl_recover (running && armRecover);
    // Wrong-way recovery (Perf. Char. p.3-23): undo the index
    // registers and index indicators the I-box changed ahead, take the
    // branch, and refetch. Charged as the branch's own execution
    // cycles again plus the refill the restart costs.
    let tgt = validValue(recover);
    undoAdvance(rlev.mark(recoverSlot), 0, False);
    pcReg <= tgt;
    branchSeq <= branchSeq + 1;
    recover <= tagged Invalid;
    pseq.charge(12);
    pseq.discard;    // the prepared instruction is discarded
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_io (running && armIo);
    // Service one word of an in-flight RD/W transfer. See this
    // interface's step() doc above and StretchIO.bsv's file header.
    // Capacity is device-kind-dependent: the tape's TapeWords is
    // deliberately smaller than the reader/printer's DeviceWords
    // (see StretchIO.bsv) so this is where that distinction has to
    // be made, not a single shared constant.
    let x = validValue(ioPending);
    DeviceKind kind = kindOf(x.ch);
    // THE TAPE'S CAPACITY NOW COMES FROM THE SOURCE, not from a
    // typedef: a file- or SD-backed source holds a reel, and the End
    // Exception test ("the unit runs out of material", p.121) has to
    // ask it rather than assume the 16-word register image.  The
    // reader and printer are still fixed-size Vectors in StretchIO.
    Bit#(25) capacity = (kind == DevTape)
      ? zeroExtend(ioDev.tapeCapacity())
      // THE DISK'S CAPACITY COMES FROM ITS SOURCE TOO, and for the
      // same reason the tape's does: a 353 is 2^21 words (Reference
      // Manual printed p.157) and the small source in
      // StretchDiskSource.bsv is two arcs.  Running off the end is
      // Exchange Program Check (printed p.159; the arm below).
      : (kind == DevDisk) ? zeroExtend(ioDev.diskCapacity())
      // THE CONSOLE HAS TWO CAPACITIES, one per direction.  A WRITE
      // walks the paper, DeviceWords of it; a READ scans the switch
      // register, and Reference Manual printed p.150 says how many
      // there are -- "a word weight of 3", and a READ "is
      // automatically terminated when the three words scanned from
      // the switches have been sent to the exchange".  That end is the end
      // of a block and no End Exception; the arms above this rule's others
      // (conBlockEnd) see to it before the capacity test.
      // WITH THE KEYBOARD ENABLED there is no such limit (2026-11-30):
      // printed p.154, "When the keyboard is enabled, a console block may
      // be of any length; the length is not defined by the unit" -- the
      // words after the third come from the keyboard (the arm below).
      : (kind == DevConsole && !x.isWrite)
          ? (ioDev.consoleKbdInUse() ? '1
                                        : fromInteger(valueOf(ConsoleSwitchWords)))
      // and the WRITE never runs out.  A 7152 typewriter's paper is
      // continuous, so a console write never ends in End Exception
      // for lack of paper.  Until 2026-11-07 it ended at ConsoleWords,
      // a chosen model buffer, and MCP's acknowledgement of
      // COMD,CLOCK hit that end and retried 13,457 times
      // (docs/boot_plan.md, "THE COMMAND PACKAGE RUNS").  Every typed
      // word now goes to the log as it is typed (CONSOLE_TYPED below);
      // consoleImg keeps the last ConsoleWords of them, wrapping.
      : (kind == DevConsole)
          ? '1
      : fromInteger(valueOf(DeviceWords));
    // EXCHANGE PROGRAM CHECK, printed p.113 cause 4: the next data word's
    // address is one the exchange has no access to.  Printed p.109: with the
    // skip flag on "the program can specify any address above 31", existing
    // or not.  The IPL's own first word is the one that goes below 32
    // (location 4, printed p.126).  decks/io_address_invalid.strap.
    Bool badData = !x.untilMark && !x.zeroFill && !iplFixed
                   && (x.skip ? x.memAddr < 32 : !exchangeMay(x.memAddr));
    // THE INITIAL-START SIGNAL, printed p.126 step 5 (the note at the final arm).
    function Action iplStarts();
      action
        if (iplActive) begin
          pcReg     <= {iplEntry, 1'b0};
          iplActive <= False;
          if (iplHold) begin
            iplHold <= False;
            // Whatever the instruction buffers hold is the old program's.
            branchSeq <= branchSeq + 1;
          end
        end
      endaction
    endfunction
    // A LOAD THAT ENDS OTHERWISE than by the initial-start signal: the machine
    // stays stopped until the key is pressed again (printed p.126).
    function Action iplFails();
      action
        if (iplActive) begin iplActive <= False; iplHold <= True; end
      endaction
    endfunction
    if (iplKeyed && !ioRefillIssued && !ioReadIssued && !ioTapeReqIssued && !ioDiskReqIssued) begin
      // The INITIAL PROGRAM LOAD key: "All input-output operations on the
      // exchange are terminated" (printed p.125).
      ioPending <= tagged Invalid;
      iplActive <= False;
      conRestart <= False;
    end else if (ioRefillIssued) begin
      // A CHAINED CONTROL WORD IS IN FLIGHT.  This arm is first in the
      // rule on purpose: the End Exception test below looks at devIdx
      // against the device's capacity, and devIdx has already been
      // advanced past the word that exhausted the old count, so that
      // test would fire spuriously while the refill is still pending.
      if (!st.responseReady()) begin
        noAction;
      end else begin
        Word64 ncwW <- st.readWordResp();
        ControlWord n = unpackControlWord(ncwW);
        ioRefillIssued <= False;
        // p.126: "Location 4 at this time should contain another
        // control word specifying the address at which the word
        // immediately following should be stored."  That address is
        // also where the CPU starts, so capture it now, before the
        // transfer walks it forward.
        // THE FIRST CONTROL WORD ONLY: the start is at the address "of the
        // control word in core storage location 4" (step 5), and a load may
        // chain on from it.  Until 2026-12-28 every refill set this, and a
        // chained load started at its last one's
        // (decks/ipl_chain.strap).
        if (iplFixed) iplEntry <= n.dataAddr;
        iplFixed <= False;
        // Printed p.107: the status bits of a control word from storage are
        // "as if they were zero", and the exchange keeps the status it has.
        ControlWord o = ioDev.readChanCW(x.ch);
        n.epgk = o.epgk; n.uk = o.uk; n.ee = o.ee; n.eop = o.eop;
        n.cs = o.cs; n.seop = o.seop;
        ioDev.writeChanCW(x.ch, n);
        // p.123: "If the count field in the control word is zero
        // initially, it is interpreted as 2**18."  remaining is
        // Bit#(19) for exactly this.
        ioPending <= tagged Valid IoXfer {
          ch: x.ch, isWrite: x.isWrite,
          memAddr: n.dataAddr, devIdx: x.devIdx,
          remaining: (n.count == 0) ? 19'h40000 : zeroExtend(n.count),
          suppressEop: x.suppressEop, skip: (n.skip == 1),
          untilMark: x.untilMark, zeroFill: x.zeroFill, fresh: False, badFill: x.badFill };
      end
    end else if (kind == DevConsole && !x.isWrite && x.devIdx == 3
                 && !ioDev.consoleKbdInUse()) begin
      // THE THREE SWITCH WORDS ARE THE BLOCK, with the keyboard not enabled
      // (printed p.150, p.154), and here the count is not used up.  Figure 36
      // (printed p.109): "End operation" with the multiple flag off -- an
      // ordinary end, not the End Exception given until 2026-12-28 -- and
      // "Restart and continue" with it on, "subsequent reading is limited to
      // repeated scanning of the console switches".
      // decks/io_console_read_block.strap.
      ControlWord cw = ioDev.readChanCW(x.ch);
      if (cw.multiple == 1) begin
        let r = x;
        r.devIdx = 0;
        ioPending <= tagged Valid r;
      end else begin
        if (!x.suppressEop) cw.eop = 1;
        cw.seop = 0;
        ioDev.writeChanCW(x.ch, cw);
        ioDev.consoleReadEnded();
        ioPending <= tagged Invalid;
        iplStarts;
      end
    end else if (x.devIdx >= capacity) begin
      // "the unit runs out of material" (p.121): End Exception, not
      // Unit Check -- the block ends early; whatever was already
      // moved stays moved, and the control word reflects exactly
      // that (dataAddr/count as of the last word actually
      // transferred, since this cycle transfers nothing).
      //
      // THE ARC ADDRESS REGISTER is left past the last arc, since that arc
      // was used up ("increased by one for each arc", printed p.161); a READ
      // or WRITE with no LOCATE is then EKJ (StretchExecute's arcReject).
      //
      // ioDiskReqIssued needs no clearing on this path.  The arm sits
      // ABOVE the request arms, so the flag is False whenever a word
      // begins, and a word that reaches here has not been requested.
      ControlWord cw = ioDev.readChanCW(x.ch);
      // (Not for a WRITE TAPE MARK: its control word is the channel's
      // own and it moves no data, so there is no lead to add.)
      if (x.isWrite && !(kind == DevTape && x.zeroFill))
        cw.dataAddr = cw.dataAddr + writeEndLead;
      // THE DISK: "A nonexistent disk address is encountered by attempting
      // to read or write beyond arc 4095" is EPGK (printed p.159, cause 3),
      // and there is no End Exception on a disk (its lists on pp.160-161).
      // Without EOP, as p.114 has it for the exchange ("never on
      // simultaneously"); the disk's own pages do not say.
      if (kind == DevDisk) cw.epgk = 1;
      else begin
        // THE LAST CARD, printed p.140 (PDF 143): "If this operation is in the
        // single-block mode, the end-exception indication is always
        // accompanied by the usual EOP.  In the multiple-block mode, the EOP
        // indication is given only if this card is the one that would have
        // normally caused end of operation.  Otherwise, only end exception
        // occurs."  Under SEOP too (printed p.116).  The end of a reel stands
        // here for the tape mark, whose rule is the same (printed p.135);
        // p.133's UK at the physical end needs blocks.
        // decks/io_ee_and_eop.strap.
        cw.ee = 1;
        if (cw.multiple == 0) cw.eop = 1;
      end
      cw.seop = 0;   // completion: see rl_io's other terminal arm
      if (kind == DevDisk) ioDev.setArcAddr(truncate(x.devIdx >> 9));
      ioDev.writeChanCW(x.ch, cw);
      ioPending <= tagged Invalid;
      iplFails;
    end else if (kind == DevConsole && !x.isWrite && x.devIdx >= 3
                 && !ioDev.consoleKbdReady()) begin
      // A KEYBOARD WORD NOT YET KEYED (2026-11-30): the READ waits for the
      // operator, as long as it takes -- printed p.154, "the length is not
      // defined by the unit".  Reachable only with the keyboard enabled
      // (the capacity above is 3 otherwise), so no keyboard-disabled READ
      // and no WRITE ever takes this arm.
      noAction;
    end else if (!st.writeReady()) begin
      // The store queue is full: the exchange waits for the memory
      // bus before moving the next word (a RD-direction word is a
      // store; the W-direction path is also held so the two
      // directions keep the same per-word pacing).
      noAction;
    end else if (x.isWrite && badData && kind == DevDisk
                 && (x.fresh || x.devIdx[8:0] != 0)) begin
      // "In the case of a WRITE instruction to the disk unit with a data word
      // address too high, the DS writes zeros in the arc specified in the
      // locate register.  The EPGK indicator is delayed until the write zeros
      // operation is completed" (printed p.159).  Words already moved stay:
      // "The operation proceeds normally until the invalid address is
      // detected."  An arc boundary reached with every arc whole owes nothing.
      ControlWord cw = ioDev.readChanCW(x.ch);
      cw.dataAddr = x.memAddr + 1;
      ioDev.writeChanCW(x.ch, cw);
      let f = x;
      f.zeroFill = True; f.badFill = True;
      f.remaining = 19'd512 - zeroExtend(x.devIdx[8:0]);
      ioPending <= tagged Valid f;
    end else if (x.isWrite && badData) begin
      // The word before was the last.  "The control word at the time of
      // termination refers to the core storage location following the one that
      // is responsible"; the count is of the words not moved (the page does
      // not give it for a WRITE).  "If the error is such that no data can be
      // fetched for a WRITE, a word consisting of zeros is recorded at the
      // unit" (printed p.113).
      if (x.fresh) begin
        if (kind == DevTape) begin
          ioDev.writeTapeWord(truncate(x.devIdx), 0);
          ioDev.setTapePos(truncate(x.devIdx + 1));
        end else if (kind == DevConsole) begin
          ioDev.writeConsoleWord(truncate(x.devIdx), 0);
          ioDev.setConsolePos(truncate(x.devIdx + 1));
          $display("CONSOLE_TYPED %016h", 64'd0);
        end else if (kind == DevPrinter)
          ioDev.writePrinterWord(truncate(x.devIdx), 0);
      end
      ControlWord cw = ioDev.readChanCW(x.ch);
      cw.dataAddr = x.memAddr + 1;
      cw.epgk = 1;   // and no EOP: "never on simultaneously" (printed p.114)
      cw.seop = 0;
      if (kind == DevDisk) ioDev.setArcAddr(truncate(x.devIdx >> 9));
      conRestart <= False;
      ioDev.writeChanCW(x.ch, cw);
      ioPending <= tagged Invalid;
    end else if (x.isWrite && !x.zeroFill && !ioReadIssued) begin
      // W-direction (memory->device), first visit to this word:
      // issue the read request and wait. ioPending/x are left
      // untouched (same devIdx/memAddr/remaining next call), so the
      // NEXT call's `x` still names this same word once the
      // response is ready.
      st.readWordReq(x.memAddr);
      ioReadIssued <= True;
      if (conRestart) ioDev.consoleWriteBegin();
      conRestart <= False;
    end else if (x.isWrite && !x.zeroFill && !st.responseReady()) begin
      // W-direction: the memory read is in flight; wait for it.
      noAction;
    end else if (kind == DevDisk && x.isWrite && !ioDev.diskCanWrite()) begin
      // W-direction disk: the source cannot take a word this clock
      // (an SDRAM or card back end; StretchDiskSource.bsv canWrite).
      // Wait with the word in hand rather than lose it: the memory
      // response stays in its register until the arm below collects
      // it.  The zero-fill tail waits the same way.
      noAction;
    end else if (kind == DevDisk && !x.isWrite && !ioDiskReqIssued) begin
      // RD-direction disk, first visit to this word.  Same two-arm
      // request/wait shape as the tape below, and for the same
      // reason: a real platter is not combinational and an SD-backed
      // source will be many clocks.
      //
      // NO SKIP ARM HERE.  Printed p.158: the disk "makes no use of
      // control word flag bits", and StretchExecute zeroes skip in
      // the control word the synchronizer adopts, so x.skip is always
      // False on a disk transfer.
      ioDev.diskReadReq(truncate(x.devIdx));
      ioDiskReqIssued <= True;
    end else if (kind == DevDisk && !x.isWrite && !ioDev.diskRespReady()) begin
      noAction;
    end else if (kind == DevTape && !x.isWrite && !x.skip
                 && !ioTapeReqIssued) begin
      // RD-direction tape, first visit to this word: ask the tape
      // source for it and wait.  As with the W-direction memory read
      // above, ioPending/x are left untouched, so the next call's `x`
      // still names this same word.
      //
      // Under SKIP no request is issued at all: p.107's flag
      // suppresses the core-storage write, and with nothing to store
      // there is nothing to fetch -- the position still advances
      // below, which is the part the manual does require.
      ioDev.tapeReadReq(truncate(x.devIdx));
      ioTapeReqIssued <= True;
    end else if (kind == DevTape && !x.isWrite && !x.skip
                 && !ioDev.tapeRespReady()) begin
      // RD-direction tape: the device read is in flight; wait for it.
      // A register-backed source makes this one clock.  An SD-backed
      // one will make it many, and the point of the arm is that
      // nothing above here has to care.
      noAction;
    end else begin
      // Either RD-direction (tape response now ready to collect, or a
      // reader/printer, which are still combinational) or W-direction
      // with the memory read response now ready to collect.
      // Set by the tape branch below when the word it just
      // collected IS a tape mark.  A LOCAL, not a register: a
      // register written here would not be readable until the next
      // clock, and the termination test twenty lines down has to see
      // it in THIS rule firing.
      Bool markJustRead = False;
      // Set by the console arm when the keyboard word just stored closed
      // on END or ERASE (a local for the same reason as markJustRead).
      KbdTerm kbdT = KbdTermNone;
      // Set when the word just typed held an END code.  Printed p.155 (PDF
      // 158), "Format": "In the single-block mode the end code causes the
      // WRITE operation to be terminated with an end-of-operation regardless
      // of whether or not the word count has reached zero.  In the
      // multiple-block mode ... a new WRITE is immediately initiated at the
      // console with the next full word in core storage as long as the count
      // is not zero."  Not in the first three words, which "are interpreted
      // by the binary lights and the numerical display".
      Bool conEnd = False;
      if (kind == DevDisk) begin
        DiskIndex di = truncate(x.devIdx); // safe: checked against
                                            // diskCapacity above
        if (x.isWrite) begin
          if (x.zeroFill) begin
            // THE TAIL OF A SHORT WRITE, printed p.160.  No core read
            // was issued for this word (the two W-direction arms
            // above skip themselves when zeroFill is set), so there
            // is no response to collect and nothing to collect it
            // from -- this phase writes zeros and advances, full stop.
            ioDev.writeDiskWord(di, 64'd0);
          end else begin
            Word64 v <- st.readWordResp();
            ioDev.writeDiskWord(di, v);
          end
        end else begin
          Word64 dv <- ioDev.diskReadResp();
          devStore(x.memAddr, dv);
        end
      end else if (kind == DevTape) begin
        TapeIndex ti = truncate(x.devIdx); // safe: confirmed < TapeWords above
        if (x.isWrite && x.zeroFill) begin
          // WRITE TAPE MARK (StretchExecute, CTL 117, printed p.132):
          // no core read was issued -- the W-direction arms above skip
          // themselves under zeroFill -- and the word written is the
          // mark SPACE FILE stops on.
          ioDev.writeTapeWord(ti, tapeMarkWord);
        end else if (x.isWrite) begin
          Word64 v <- st.readWordResp();
          ioDev.writeTapeWord(ti, v);
        end else if (!x.skip) begin
          Word64 tv <- ioDev.tapeReadResp();
          // A SPACE FILE READS AND DISCARDS.  It has to read -- that
          // is how it sees the mark -- but it is a CONTROL operation
          // and moves nothing into core.  SKIP suppresses the store
          // without issuing the read at all; this suppresses the
          // store while still issuing it, which is a different thing
          // and is why it is not spelled as SKIP.
          if (!x.untilMark) devStore(x.memAddr, tv);
          markJustRead = (tv == tapeMarkWord);
        end
        // Tape position PERSISTS across instructions (StretchIO.bsv
        // "TAPE POSITION"), unlike the reader/printer's devIdx which
        // is always instruction-local -- so unlike the reader/printer
        // branch below, tape also has to write its position back
        // every cycle, not just at the end of the transfer. Advances
        // even under SKIP: the manual says the flag only suppresses
        // the core-storage write, not the device's own motion.
        ioDev.setTapePos(truncate(x.devIdx + 1));
      end else begin
        DeviceIndex di = truncate(x.devIdx); // safe: confirmed < DeviceWords above
        if (x.isWrite) begin
          Word64 v <- st.readWordResp();
          // THE CONSOLE PRINTER AND THE PRINTER STAND-IN DIFFER IN
          // ONE THING: the console keeps its place across
          // instructions (StretchIO.bsv's consolePos), because a
          // console does not restart at the top of the page for each
          // message and MCP writes one message as a chain of control
          // words.
          if (kind == DevConsole) begin
            ioDev.writeConsoleWord(truncate(x.devIdx), v);
            ioDev.setConsolePos(truncate(x.devIdx + 1));
            $display("CONSOLE_TYPED %016h", v);
            Vector#(8, Bit#(8)) bytes = unpack(v);
            conEnd = ioDev.consoleOutWords() == 3 && elem(conCodeEnd, bytes);
          end else
            ioDev.writePrinterWord(di, v);
        end else if (kind == DevConsole) begin
          // THE CONSOLE'S READ SIDE SCANS THE SWITCHES, and it had to
          // be its own arm: without this the `else` below served a
          // console READ out of the CARD READER's image and moved the
          // card reader's cursor, which was measured on 2026-10-22 as
          // the injection for this very change -- the control word
          // came back with a data word address of X LR IN + 3 and no
          // status bit at all.
          //
          // Reference Manual printed p.150: "A READ instruction
          // received by the console with the keyboard not enabled is
          // automatically terminated when the three words scanned
          // from the switches have been sent to the exchange."
          //
          // NOTHING ADVANCES.  They are SCANNED, so a second READ
          // gets the same three words; the bound is the capacity test
          // above, not a cursor.  SKIP is honoured the way every
          // other READ honours it (p.107: the flag suppresses the
          // core-storage write, not the device).
          //
          // THE KEYBOARD (2026-11-30, docs/console.md §1.5).  Past the
          // third word the READ is reading what the operator keys
          // (printed p.154: the READ, "after scanning the three words
          // from the console switches, then makes the keyboard active so
          // that a message can be keyed"); the wait arm above has made
          // sure a word is ready.  END and ERASE end the operation below.
          // DOES THIS WORD END THE READ?  Its count runs out with no
          // chain to follow, or (keyboard) it closed on END or ERASE.
          Bool conLast = badData || (x.remaining == 1)
                         && (ioDev.readChanCW(x.ch).chain == 0);
          if (x.devIdx < 3) begin
            if (!x.skip)
              devStore(x.memAddr, ioDev.consoleSwitchWord(truncate(x.devIdx)));
            if (x.devIdx == 2) ioDev.consoleSwitchesRead(conLast);
            if (conLast) ioDev.consoleReadEnded();
          end else begin
            if (!x.skip) devStore(x.memAddr, ioDev.consoleKbdWord());
            ioDev.consoleKbdTake();
            kbdT = ioDev.consoleKbdTerm();
            if (conLast || kbdT != KbdTermNone) ioDev.consoleReadEnded();
          end
        end else begin
          if (!x.skip)
            devStore(x.memAddr, ioDev.readerWord(di));
          // THE CARD FEEDS whether or not the word was stored: SKIP
          // suppresses the core-storage write, not the device's own
          // motion, which is exactly the rule the tape branch above
          // already follows.  StretchIO.bsv "CARD FEED".
          ioDev.setReaderPos(truncate(x.devIdx + 1));
        end
      end
      // else: SKIP flag set on a READ (p.107) -- the device cursor
      // and memory address still advance below exactly as if the
      // word had been transferred, but core storage is left
      // untouched for this word.
      ioReadIssued <= False;
      ioTapeReqIssued <= False;
      ioDiskReqIssued <= False;
      Bit#(19) rem1 = x.remaining - 1;
      // ONE PAST THE WORD JUST MOVED, and its offset inside its arc.
      // Both are needed twice below -- to decide whether a short disk
      // WRITE still owes its arc a zero-filled tail (printed p.160)
      // and to park the arc address register where printed p.161 says
      // successive arcs leave it.
      Bit#(25) nxtIdx = x.devIdx + 1;
      Bit#(9)  arcOff = nxtIdx[8:0];
      ControlWord cw = ioDev.readChanCW(x.ch);
      // Figure 36 with the multiple flag on: "Restart and continue" while the
      // count is not zero, and "Chain, restart and continue".
      if (conEnd && cw.multiple == 1 && (rem1 != 0 || cw.chain == 1)) conRestart <= True;
      // A SPACE FILE moves no data, so it leaves the control word's
      // data address and count alone; RD and W walk both forward.
      // SO DOES A ZERO FILL: the fill is not data, and a count that
      // included it would tell the program it had written more than
      // it asked to.
      if (!x.untilMark && !x.zeroFill) begin
        cw.dataAddr = x.memAddr + 1;
        cw.count = truncate(rem1);
      end
      if (badData) begin
        // A READ into a location it may not store (a WRITE went out above):
        // the word is taken from the unit and lost, and the control word's
        // address is the one after it (printed p.113).
        cw.epgk = 1;   // and no EOP (printed p.114)
        cw.seop = 0;
        if (kind == DevDisk) ioDev.setArcAddr(truncate((nxtIdx + 511) >> 9));
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Invalid;
        iplFails;
      end else if (x.untilMark && markJustRead) begin
        // SPACE FILE, p.132: "forward past a tape mark; EE and EOP
        // given".  The position is already one past the mark -- the
        // setTapePos above advances every cycle -- so all that is
        // left is the status the bootstrap tests.  MCP printed p.3
        // lines 45-47 wait for SEOP to clear, REQUIRE EE, and require
        // EPGK clear, then REL(SEOP) to clear EE and EOP again.
        //
        // EE ON A NORMAL COMPLETION is p.132's wording and MCP's own
        // control flow agreeing: "EE and EOP given" attaches End
        // Exception to the FUNCTION, and printed p.3 line 46's
        // BZBZ,X IPL BS+.21 branches to "ERROR IN SPACING" when EE is
        // ZERO.  MCP would not require an error condition to proceed.
        //
        // UNDER SEOP TOO: printed p.116, the EOP bit "is not turned on upon
        // completion of the operation unless a UK or EE indication
        // accompanies the EOP indication", and "spacing over a tape mark (EE
        // and EOP)" is the page's own example of one that does
        // (decks/io_ee_and_eop.strap).
        cw.ee = 1;
        cw.eop = 1;
        cw.seop = 0;
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Invalid;
      end else if (x.untilMark) begin
        // Not a mark: keep going, and do NOT let the count run out.
        ioPending <= tagged Valid IoXfer {
          ch: x.ch, isWrite: x.isWrite, memAddr: x.memAddr,
          devIdx: x.devIdx + 1, remaining: 19'h40000,
          suppressEop: x.suppressEop, skip: x.skip, untilMark: True,
          zeroFill: False, fresh: False, badFill: False };
      end else if (kbdT != KbdTermNone) begin
        // THE OPERATOR ENDED THE MESSAGE (2026-11-30).  Printed p.150,
        // END: "In the single-block mode this causes the operation to be
        // terminated with an end-of-operation indication"; ERASE
        // "terminates the READ operation with an end-exception
        // indication ... accompanied by end-of-operation unless the
        // multiple block flag in the control word is on", under SEOP too
        // (printed p.116).  END in the multiple-block mode ends the operation
        // here as in the single one (docs/console.md §3).  The word holding the
        // code was stored, its missing bytes zero (printed p.109), and the
        // control word counts it like any other.
        if (kbdT == KbdTermErase) begin
          cw.ee = 1;
          if (cw.multiple == 0) cw.eop = 1;
        end else if (!x.suppressEop) cw.eop = 1;
        cw.seop = 0;   // completion, as rl_io's other terminal arms
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Invalid;
        iplStarts;
      end else if (conEnd && cw.multiple == 0) begin
        // Figure 36, printed p.109, end of block with the multiple flag off:
        // "End operation", whatever the count and the chain flag.
        // decks/mvm_console_end.strap.
        if (!x.suppressEop) cw.eop = 1;
        cw.dataAddr = cw.dataAddr + writeEndLead;
        cw.seop = 0;   // completion, as rl_io's other terminal arms
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Invalid;
      end else if (rem1 == 0 && kind == DevDisk && x.isWrite
                   && !x.zeroFill && arcOff != 0) begin
        // THE SHORT WRITE OWES ITS ARC A TAIL.  Reference Manual
        // printed p.160: "The data written need not be a multiple of
        // the number of words contained in an arc.  In this case,
        // however, the remainder of the last arc will be
        // automatically filled with zeros."
        //
        // The data phase is over -- its control word is written out
        // here, unchanged from here on -- and the transfer continues
        // in fill mode for the (512 - arcOff) words left in the arc.
        // Nothing is read from core during it and the control word is
        // not touched again, so a COPY CONTROL WORD afterwards shows
        // the data the program asked for and not the fill.
        cw.dataAddr = cw.dataAddr + writeEndLead;
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Valid IoXfer {
          ch: x.ch, isWrite: True, memAddr: x.memAddr,
          devIdx: nxtIdx,
          remaining: 19'd512 - zeroExtend(arcOff),
          suppressEop: x.suppressEop, skip: False,
          untilMark: False, zeroFill: True, fresh: False, badFill: False };
      end else if (rem1 == 0 && cw.chain == 1
                   && !(kind == DevTape && x.zeroFill)) begin
        // (A WRITE TAPE MARK never chains: its control word is the
        // channel's own, not one it fetched, so its chain flag is
        // whatever the last transfer left there.)
        // FIGURE 36, printed p.109, row (multiple 0, chain 1, count
        // zero, end of block NO): "Chain and continue".  This model
        // has no record structure yet, so it never reports end of
        // block -- which is exactly the row IPL needs, and is why
        // chaining can be built before records (docs/NEXT.md 5k).
        // The row it gets wrong is (0,0,0,No), "Disconnect, then end
        // op.", where a real end of block would give "End operation":
        // a difference in whether a disconnect signal is sent, not in
        // whether the transfer completes.
        //
        // This is THE IPL BLOCKER.  RefMan printed p.126's fixed
        // control word is chain 1, count 1, refill 4: it reads one
        // word off the tape into location 4, and "since the fixed
        // control word is then exhausted, its refill address causes
        // the next control word to be fetched from location 4" --
        // which is the word just read, MCP's own CW(CR).  With chain
        // ignored the machine read that one word and stopped.
        //
        // A REFILL ADDRESS OUT OF REACH, printed p.113: "All data specified by
        // the old control word are transferred normally, and the exchange at
        // the time of program interruption contains the old control word with
        // a count of zero."
        Bool badRefill = !iplFixed && !exchangeMay(cw.refill);
        if (badRefill) begin
          cw.epgk = 1;   // and no EOP (printed p.114)
          cw.seop = 0;
          if (x.isWrite) cw.dataAddr = cw.dataAddr + writeEndLead;
          iplFails;
        end else begin
          st.readWordReq(cw.refill);
          ioRefillIssued <= True;
        end
        ioDev.writeChanCW(x.ch, cw);
        // ioPending stays valid so the refill arm above resumes; its
        // remaining/memAddr are placeholders, overwritten from the
        // new control word when it arrives.
        ioPending <= badRefill ? tagged Invalid : tagged Valid IoXfer {
          ch: x.ch, isWrite: x.isWrite, memAddr: x.memAddr + 1,
          devIdx: x.devIdx + 1, remaining: 0,
          suppressEop: x.suppressEop, skip: x.skip,
          untilMark: x.untilMark, zeroFill: x.zeroFill, fresh: False, badFill: x.badFill };
      end else if (rem1 == 0) begin
        if (x.badFill) cw.epgk = 1;
        else if (!x.suppressEop) cw.eop = 1;
        if (x.isWrite && !x.zeroFill) cw.dataAddr = cw.dataAddr + writeEndLead;
        // THE ARC ADDRESS REGISTER, printed p.161: "Associated with
        // each disk is an arc address register.  As successive arcs
        // are used, this register is increased by one for each arc."
        // AN ARC ONLY PARTLY READ IS USED UP TOO (2026-12-28; until then the
        // register stayed on it).  The page's RELEASE rule ("left at the
        // address of the last arc used unless transmission of that arc has
        // been completed") is for a transfer a RELEASE cut short.  IBM's MCP
        // decides the rest: it counts a request's arcs, "IF NOT, ROUND UP BY
        // ONE" (listing p.129 ll.14-24), and gives the next READ no LOCATE.
        // decks/io_disk_partial_read.strap.  After a zero-filled WRITE the
        // index is arc-aligned already.
        if (kind == DevDisk) ioDev.setArcAddr(truncate((nxtIdx + 511) >> 9));
        // THE SEOP STATUS BIT IS CLEARED AT COMPLETION, and this half
        // of the rule is NOT a quotation.  Reference Manual p.121 was
        // read whole: it says the bit is set when an SEOP instruction
        // is given, and says nothing about clearing it.  What settles
        // it is that IBM's own code cannot work otherwise.  MCP's
        // bootstrap, printed p.3 line 45, prints
        //     000076.00  000041.30 80  000074.34 02
        //                              BB,X IPL BS+.24,X 8 1
        // which this assembler reproduces bit-for-bit, so the
        // instruction is BB -- branch when the bit is ONE
        // (strap/opcodes.py BB_CODES) -- and its target is the CCW two
        // rows above.  The loop therefore spins while bit 24 is set.
        // Without a clear it never terminates.  ka_ul1's tape-write
        // routine is a second, independent witness.  Usage-based
        // evidence, recorded as such in docs/NEXT.md 5o.
        cw.seop = 0;
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Invalid;
        // ---- the initial-start signal, p.126 steps 4 and 5 --------
        // "the exchange sends an initial start signal to the
        // computer... The computer, upon receipt of the initial-start
        // signal, fetches and executes the instruction in the location
        // specified by the data word address field of the control word
        // in core storage location 4."
        //
        // A DOCUMENTED DEPARTURE.  p.126 continues: "The address of
        // this instruction, however, is NOT placed in the instruction
        // counter."  This sets the PC to it anyway.  The difference is
        // unobservable for any legal IPL program, because the same
        // page requires that "the first instruction of a program
        // loaded by means of the initial program loading technique
        // must be BRANCH DISABLED" -- a BD replaces the instruction
        // counter itself, so what the PC held beforehand cannot
        // matter.  MCP's bootstrap obeys this: printed p.2 line 24 is
        // "X IPL BS  BD,X BEGIN  -DISABLE AND START IPL".  Modelling
        // the true rule needs the EX subject-swap in mkEBox.resume()
        // and buys nothing until a program breaks the requirement.
        iplStarts;
      end else begin
        ioDev.writeChanCW(x.ch, cw);
        ioPending <= tagged Valid IoXfer {
          ch: x.ch, isWrite: x.isWrite, memAddr: x.memAddr + 1,
          devIdx: x.devIdx + 1, remaining: rem1,
          suppressEop: x.suppressEop, skip: x.skip,
          untilMark: x.untilMark, zeroFill: x.zeroFill, fresh: False, badFill: x.badFill };
      end
    end
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_xmit (running && armXmit && !armStoreRetire && !armIntRecover && !xmitWaitsHeld);
    // One clock of an in-flight multi-word TRANSMIT or SWAP: the
    // transmit loop's box does the word (StretchIBox.bsv mkXmitBox,
    // where the Reference Manual printed p.30 reading, the per-word
    // protection and address-invalid checks, SWAP's three phases and,
    // since 2026-11-27, the loop's period by destination now live).
    // This rule is the off-pipe arm that owns the machine while it
    // drains; armXmit above proves it exclusive with the others.
    let w <- xbox.step;
    // THE WORD IT WROTE THIS CLOCK, held in a store level when one is
    // needed (`storeRowLevels`), or written: the fallback, counted as a
    // store made ahead, when the look-ahead is full.  A word written with
    // no level needed is not counted (no older level can be recovered
    // past it), which also keeps a long transfer from wrapping the 8-bit
    // count.
    if (storeRowLevels &&& w matches tagged Valid .a) begin
      match {.opc, .olen, .odi} = xmitOwner;
      if (rowHoldable(w) && xmitNeedsLevel && !laFull)
        holdStoreInLevel(opc, olen, odi, a);
      else if (rowCounts(w) && xmitNeedsLevel)
        storeSeq <= storeSeq + 1;
    end
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_tail_write (running && armTail);
    // The second word of a crossing VFL store whose second word is a
    // special or index register (ExecDone.tailWrite): the one-clock
    // stall core storage's tail gets (writeWordTail), through writeWord
    // so that the register's own store rules apply.
    let t = validValue(pendingTailWrite);
    st.writeWord(tpl_1(t), tpl_2(t));
    pendingTailWrite <= tagged Invalid;
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_idx_write (running && armIdx);
    // Part 2 of a progressive-indexing instruction: nothing was
    // fetched this call, and PC already advanced on part 1.
    ixs.writeBack;
    eArm.send;
    pseq.runOn;   // the I-box's clock runs on (see `ib`)
    haltedReg <= False;
  endrule

  rule rl_exec_resume (running && armResume);
    // The E-box's held instruction gets its operand word: let the box
    // collect it and re-run (it may bail again for a second word);
    // on completion, retire the level or advance the instruction
    // counter according to who dispatched it.
    let ep = ebox.pending();
    HWordAddr pc       = tpl_1(ep);
    InstrLen len        = tpl_2(ep);
    DecodedInstr di     = tpl_3(ep);
    Bool fromLA = ebox.busyFor(OwnerLA);
    Bit#(16) ebn = 0;   // (was the countdown, always 0 here: see eArm's note)
    Bool done = False;
    // Clocks this instruction has spent in the divide box (0 for every
    // instruction that did not use it), read BEFORE resume() clears the
    // wait.  See the charge below.
    Bit#(16) boxK = ebox.boxClocks();
    // ... and the data-dependent part of a floating-point divide's
    // time, which only the box knows (mkEBox.boxCharge; 0 for every
    // other instruction).  Added to the budget on both paths below.
    Bit#(16) boxX = ebox.boxCharge();
    // ... and, for a STEPPED add (fidelity_plan.md A3 (b), 2026-11-25),
    // the serial unit's own clocks: Valid only then.  See the charge.
    Maybe#(Bit#(16)) sauOwn = ebox.boxOwnClocks();
    Bool charged = False;     // a look-ahead level completed: ebn is its charge
    Bool chargeFp = False;
    resumeYielded <= False;
    match {.r, .stepW} <- ebox.resume();
    if (r matches tagged Valid .o) begin
      ixs.post(o.idxWrite);
      pendingTailWrite <= o.tailWrite;
      ioPending <= o.ioStart;
      if (o.xmitStart matches tagged Valid .xs) startXmit(pc, len, di, xs);
      if (o.xmitStart matches tagged Valid .xs &&& xs.swap)
        $display("StretchCore: SWAP started at half-word %0d, %0d words", pc, xs.remaining);
      if (fromLA) begin
        // A look-ahead level's instruction finished: retire it.
        // Timed off the level's instruction AS DECODED, as rl_au_remove
        // times it: the box holds the carried one, whose length the
        // second index may have changed.
        //
        // THE DIVIDE BOX'S CLOCKS COME OFF THE BUDGET, 2026-11-15, so
        // that moving the divide out of execute() into an iterative
        // box keeps the E-box's time.  (Not every instruction's time:
        // while the box runs, the held level stops I-box instructions
        // that used to overlap the countdown.  Measured on eight FP
        // decks, +1 to +16 clocks; StretchPAU.bsv's header has the
        // table.)  The budget is
        // charged from completion; a divide used to complete in the
        // clock it started and now completes `boxK` clocks later
        // (mkDivBox: 4), so charging the whole budget again would
        // lengthen every divide by that much.  Whether the box's own
        // count should REPLACE the table is a later, sourced step.
        //
        // IF THE BOX EVER TAKES LONGER THAN THE BUDGET the difference
        // cannot be absorbed and the instruction really is longer;
        // that is reported, not hidden.  It can only happen when this
        // rule lost clocks to rl_recover, rl_io or rl_idx_write while
        // the result waited.  The VFL divide's budget (66 clocks up)
        // dwarfs the box's 4; a floating-point divide's budget is
        // 5 + fpExtra = Table 2's fixed terms + 2 per reduction loop,
        // and the box walks ONE loop a clock, so the budget is always
        // more than twice the box's clocks (2026-11-17).
        //
        // The OTHER branch needs no such term: an I-box-dispatched
        // instruction is charged `budget - elapsed` from its own start
        // clock, which already contains the box's time.
        //
        // >>> EXCEPT WHERE THE SERIAL UNIT OWNS ITS TIME (fidelity_plan.md
        // A3 (b), 2026-11-25). <<<  A stepped add (L, LWF decimal; +, +MG
        // both radices) has spent the unit's passes, 2 clocks each with
        // Table 3's z and recomplement (mkSAU), in the box.  That IS the
        // row's byte term, so the row is charged without it
        // (sauRowWithUnit, the row with the unit's own clocks in place of
        // the term it steps, less those clocks) and NOTHING is taken off:
        // what is left of the row -- its fixed part -- runs from the
        // answer, as the termination does on the machine.  Since step 2
        // the decimal M+ family is stepped too (and, as they follow, the
        // K family and SRD's round).  The unit's time is not bounded by
        // the row, so there is no overrun to report.
        DecodedInstr hdi = la.headLevel().di;
        Bit#(16) ebudget = eboxClocks(hdi) + boxX;
        if (sauOwn matches tagged Valid .u)
        begin
          Bit#(16) rw = sauRowWithUnit(hdi, u);
          ebn = (rw > u) ? rw - u : 0;
        end
        else begin
          if (boxK > ebudget)
            $display("StretchCore: A BOX OVERRAN THE E-BOX BUDGET at half-word %0d: %0d clocks against %0d",
                     pc, boxK, ebudget);
          ebn = (boxK >= ebudget) ? 0 : ebudget - boxK;
        end
        // + the second operand level of a crossing field (A6 step 2)
        ebn = ebn + xoverFetchClocks(la.headLevel().da2);
        laarRetire(la.headLevel(), ebn);
        noteRetired(la.headLevel(), o);
        la.retireHead();
        charged = True;
        chargeFp = isFpInstr(hdi);
      end else begin
        commitNext(pc, len, o);
        // An I-box store that read its word first (SV, SC, SR, SVA, SIC)
        // completes here: held in a store level, or counted as made.
        Bool rowHeld = rowHolds(o.rowStore);   // a store row's first store held (`storeRowLevels`)
        if (iboxLevels && !isValid(intPC))   // the levels after its first (A9 step 5)
          oweIboxLevels(pc, len, di, branchTaken(pc, len, o),
                        isValid(iboxStoreWord(di)) && storeNeedsLevel, rowHeld);
        if (iboxStoreWord(di) matches tagged Valid .w &&& storeNeedsLevel)
          holdStoreInLevel(pc, len, di, w);
        else if (rowHeld)
          holdStoreInLevel(pc, len, di, validValue(o.rowStore));
        else begin
          if (isValid(iboxStoreWord(di))) storeSeq <= storeSeq + 1;
          else if (storeRowLevels && rowInstr(di) && rowCounts(o.rowStore))
            storeSeq <= storeSeq + 1;    // a store row counts the word it made
          // ITS LEVEL (iboxLevels), as at a dispatch that completes.  The
          // slot was free at the dispatch, and nothing is loaded while the
          // read is out (rl_prepare waits on busyFor(OwnerIbox)).
          if (iboxLevels && !isValid(intPC)) begin
            if (laFull)
              $display("FAIL StretchCore: an I-box level at %0d finds the look-ahead full", pc);
            else loadIboxLevel(pc, len, di);
          end
        end
        Bool taken = branchTaken(pc, len, o);
        Bit#(32) elapsed = clk - startClk;
        // A stepped add's unit time replaces the row's byte term here as
        // well (the note on the other branch); `elapsed` already holds it.
        Bit#(16) budget = iboxBudget(di, taken, o) + boxX;
        if (sauOwn matches tagged Valid .u)
          budget = budgetClocks(di, taken) - eboxClocks(di) + sauRowWithUnit(di, u);
        pseq.charge((elapsed >= zeroExtend(budget)) ? 0 : budget - truncate(elapsed));
        done = isHalt(di, o.next, pc);
      end
    end
    // EXIC'S PSEUDO-IC STEP, written in this clock (mkEBox.resume reports
    // it): held in a store level when one is needed (`storeRowLevels`;
    // Table A-2's EXIC "N stores", one per execution level), or counted as
    // made ahead when the look-ahead is full.  With `execOpsWaitWindow` no
    // level is pending and no window open when an EXIC runs, so the hold
    // is not reached on the current tree (fidelity_plan.md A9 step 8).
    else if (storeRowLevels &&& stepW matches tagged Valid .sw2) begin
      if (rowHolds(stepW)) holdStoreInLevel(pc, len, di, sw2);
      else if (rowCounts(stepW) && storeNeedsLevel) storeSeq <= storeSeq + 1;
    end
    if (charged) ebox.terminate(chargeFp, ebn);
    eArm.send;
    if (fromLA) begin
      pseq.runOn;   // a level's read: the I-box's clock runs on (see `ib`)
      eboxDoneAt <= clk + zeroExtend(ebn) + 1;
    end
    haltedReg <= done;
  endrule

  rule rl_au_remove (running && armRemove);
    // Remove the head level into the arithmetic unit: its operand
    // (if any) is present, so the E-box runs with it pre-supplied;
    // any further read it needs, the box holds it for (resume arm).
    Bit#(16) ebn = 0;   // (was the countdown, always 0 here: see eArm's note)
    Bool charged = False;
    LaLevel h = la.headLevel();
    Vector#(NPrefetch, Word64) pf = replicate(0);
    Bit#(2) cnt = 0;
    if (h.data matches tagged Valid .d) begin pf[0] = d; cnt = 1; end
    if (h.data2 matches tagged Valid .d2) begin pf[1] = d2; cnt = 2; end
    // THE INSTRUCTION AS THE LEVEL CARRIES IT: the indexing the I-box
    // did when the level was loaded, not a second indexing against the
    // registers as they are now (LaCarry, StretchTypes; Buchholz §15.3).
    // A branch level is not an E-box class and comes back unchanged.
    DecodedInstr xdi = carriedInstr(h.di, h.carry);
    let r <- ebox.start(h.pc, h.len, xdi, pf, cnt, OwnerLA,
                          intE.active ? tagged Valid pcReg : tagged Invalid);   // p.32's IF exemption (rl_int_ebox)
    if (h.branch) begin
      // The guessed branch, now with final indicators (a branch never
      // waits on an operand, so the result is here).
      let o = validValue(r);
      Bool taken = branchTaken(h.pc, h.len, o);
      guessPending <= False;
      if (taken) begin
        // Wrong guess: cancel every younger level, recover next clock.
        // THE TARGET IS THE ONE COMPUTED AT THE GUESS, not o.next: the
        // E-box has just recomputed the address from the index registers
        // as they are now, and the instruction unit may have changed them
        // running ahead (MCP printed p.362 lines 41-42, "BAE,JTABL(JX1)"
        // then "CBH,JX1,ZLOOK4"; decks/la_guess_target_index.strap).
        // `taken` is ExecDone.branched since A7 part 2 (2026-11-28): the
        // E-box's test of the indicator, not the address it recomputed, so
        // a successful branch whose target is the fall-through (Vol. 2
        // PDF 112's CONSEC columns, GENER's BAL) is recovered too.
        la.cancelAll();
        ilevOwed <= 0;     // a level owed by a cancelled instruction is never loaded (A9 step 5)
        pre.forget;        // nor a pre-clearing test level kept (A9 step 7)
        recover <= tagged Valid h.target;
        recoverSlot <= la.head();
      end else
        la.retireHead();
      ebn = 2 * 6;   // Blosk fig.10: decode + five execution cycles
      charged = True;
    end else if (r matches tagged Valid .o) begin
      ixs.post(o.idxWrite);
      pendingTailWrite <= o.tailWrite;
      ioPending <= o.ioStart;
      if (o.xmitStart matches tagged Valid .xs) startXmit(h.pc, h.len, h.di, xs);
      if (o.xmitStart matches tagged Valid .xs &&& xs.swap)
        $display("StretchCore: SWAP started at half-word %0d, %0d words", h.pc, xs.remaining);
      // + the second operand level of a crossing field (A6 step 2,
      // StretchStoreTiming's xoverFetchClocks)
      ebn = eboxClocks(h.di) + xoverFetchClocks(h.da2);
      charged = True;
      laarRetire(h, ebn);
      noteRetired(h, o);
      la.retireHead();
    end
    // else: the E-box holds the level's instruction for its operand read.
    if (charged) ebox.terminate(!h.branch && isFpInstr(h.di), ebn);
    eArm.send;
    eboxDoneAt <= clk + zeroExtend(ebn) + 1;
    pseq.runOn;   // the I-box's clock runs on (see `ib`)
    haltedReg <= False;
  endrule

  // Take the interruption.  Which indicator and which address were
  // decided in StretchStorage's intDueCalc (leftmost masked indicator;
  // EIA = interruption address + N, in WORDS, p.48); what is left here
  // is the part that belongs to the instruction unit -- turn that
  // indicator off, point the fetch stream at the routine, and stop the
  // instruction counter.
  // THE EXCHANGE'S STATUS REPORT, Reference Manual printed p.118, read in
  // the ink: "When an operation concerning an external unit has been
  // terminated and at least one of these five status bits in the control
  // word is on, the exchange attempts to set up the corresponding
  // indicator or indicators and thus cause an interruption of the
  // program.  All of the status indicators for a particular channel are
  // set up as a group at one time.  At the same time, the address of the
  // channel causing the interruption is entered into the channel address
  // register."  StretchStorage.ioReportReady is the page's two
  // conditions; this rule is the scanner.
  //
  // MCP NEEDS IT.  Its disk request (printed p.159 lines 41-46) marks
  // channel 0 operating and issues LOCATE; only the receptor, K GATE
  // (printed p.123 line 6), clears the mark, and only an EOP
  // interruption reaches K GATE.  Without this rule MCP retried the
  // request 16,255 times (docs/boot_plan.md).
  //
  // ONE CHANNEL PER CLOCK, ascending and wrapping -- p.118: "subsequent
  // priorities are assigned in the order of ascending channel addresses,
  // looping around to the lowest address once the highest address of the
  // installation is reached".  The installation is the five channels
  // StretchIO has, and after them the unitless channels together.  NOT MODELLED: "when an input-output instruction is
  // issued, the scanner is set to the channel to which the instruction
  // is addressed" -- it orders reports only when two channels wait at
  // once -- and p.119's few-cycle delay behind data transfers.
  //
  // NOT WHILE AN INTERRUPTION IS BEING ENTERED.  rl_interrupt turns the
  // indicator off a clock before the table word runs, and MCP's table
  // word is SIC / BD (printed p.110 lines 25-34), so for that clock and
  // the next the indicators are clear and the system still enabled.
  // p.118's condition 2 exists "to prevent the destruction of the
  // contents of the channel address register ... before the subroutine
  // ... has had time to interrogate the channel address register"; the
  // hardware meets it by the table word disabling before anything else
  // runs, and this guard is that.
  rule rl_io_report (st.ioReportReady() && !isValid(intPC) && !armInterrupt);
    WordAddr ch = case (ioScan)
                    0: chanDisk;
                    1: chanReader;
                    2: chanPrinter;
                    3: chanTape;
                    4: chanConsole;
                    // a channel with no unit, whose RELEASE gave an EOP
                    default: fromMaybe(chanConsole, ioDev.unitlessStatus());
                  endcase;
    ControlWord cw = ioDev.readChanCW(ch);
    Bit#(5) s = {cw.epgk, cw.uk, cw.ee, cw.eop, cw.cs};
    // "has been terminated": a transfer still under way reports later,
    // at its own end (p.118: the indicators "can be turned on ... only
    // after termination of the current operation").
    Bool inFlight = case (ioPending) matches
                      tagged Valid .x: (x.ch == ch);
                      default: False;
                    endcase;
    if (s != 0 && !inFlight) begin
      ioDev.clearStatus(ch);
      st.ioStatus(tagged Valid tuple2(s, truncate(ch)));
      $display("StretchCore: I/O status report, channel %0d, EPGK UK EE EOP CS = %b", ch, s);
    end else begin
      st.ioStatus(tagged Invalid);   // p.119: ready, so CA reads zero
      ioScan <= (ioScan == 4 && !isValid(ioDev.unitlessStatus()) || ioScan == 5) ? 0 : ioScan + 1;
    end
  endrule

  // The boundary's flags (xEnd's note).  Not an arm: it runs beside them.
  rule rl_exec_over (running && xEnd);
    st.execOpOver;
  endrule

  rule rl_exec_end (running && xEnd);
    if (xWant && !armInterrupt) xSeen <= True;
    else begin
      xSeen <= False;
      st.execOpEnd;
    end
  endrule

  // ... and, in rl_prepare's place, the clocks it is held: the
  // instruction unit's and the units' times run on.
  rule rl_exec_hold (running && armExecHold);
    pseq.runOn;
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_interrupt (running && armInterrupt);
    let {n, eia} = validValue(dueNow);

    // "After this leftmost indicator has been turned off" -- and only
    // that one: the rest of the masked set stays on and interrupts
    // again, in priority order, before the instruction counter's own
    // next instruction runs (p.48's programming note).
    st.setIndicatorBits(setBit(st.readIndicators(), n, 0));

    HWordAddr epc = {eia, 1'b0};
    intPC <= tagged Valid epc;
    pre.forget;      // an instruction cleared for starts again from its test level (A9 step 7)
    // The instruction stream jumps, so the Y buffers must refill from
    // the new address.  That is what branchSeq does for a taken branch
    // (rl_ic_controls turns a change into `restart`), and an
    // interruption is the same discontinuity: nothing else in this
    // model reaches forward to fetch an address of its own.
    branchSeq <= branchSeq + 1;
    pseq.discard;    // see xholdPc: nothing left for another instruction

    // p.48: the fetch of THIS instruction cannot turn on IF "even
    // though it might lie in the protected area of core storage".
    // (Printed pp.48-49, PDF 51-52.)  The exemption is not made here: it
    // is made where IF is signalled.  `intPC` travels with the
    // instruction as execute()'s `intIC`, and execute() skips the
    // class-1 ifSignal for an instruction at the interruption address
    // (`atIntAddr`).  p.32 (PDF 35) states the same exemption from the
    // protection side.  (Until 2026-12-24 this said "IF is not
    // implemented at all", which had been false since IF was built.)

    // The charged time of the instruction just removed from a level
    // keeps draining across this clock, exactly as it does in every
    // other arm: taking the interruption early (see armInterrupt above)
    // must not also stop the clock the E-box was charged.  Before that
    // change this rule could not fire while the E-box countdown non-zero, so it never
    // had to decrement it.
    //
    // NOTHING IN THE SUITE TESTS THIS LINE, and that is said here
    // rather than left to be discovered.  No injection removes it, and
    // none could be caught: the three CYCLES<= benchmarks never enable
    // the interruption system, and every test that does interrupt
    // checks a halt address rather than a clock count.
    eArm.send;
  endrule

  // >>> THE INSTRUCTION'S OWN FETCH RAISED AN ALERT, 2026-12-24
  // (fidelity_plan.md A13; the pages are at mkFetchAlert). <<<  AD, IF or IJ
  // comes on, the instruction is suppressed, and the counter steps past
  // it (or, at the interruption address, stays where p.48 leaves it:
  // commitNext).  Only when every older level has completed and no
  // interruption of theirs is owed: an older instruction's wrong guess or
  // interruption means this one was never reached.  TIME: the two clocks
  // the interrupt latch needs, so that the interruption comes before the
  // next instruction (printed p.48); no page gives the suppressed fetch a
  // time.
  rule rl_fetch_alert (running && armFetchAlert);
    match {.len, .bits} = validValue(prepAlert);
    st.setIndicatorBits(st.readIndicators() | bits);
    commitNext(prepPc, len, ExecDone{next: prepPc + ((len == Full) ? 2 : 1), idxWrite: tagged Invalid,
                                     ioStart: tagged Invalid, xmitStart: tagged Invalid,
                                     xmitTiming: tagged Invalid, tailWrite: tagged Invalid,
                                     branched: False, rowStore: tagged Invalid});
    opStarted;
    pseq.charge(2);
    eArm.send;
    haltedReg <= False;
  endrule

  // >>> AN E-BOX-CLASS INSTRUCTION AT THE INTERRUPTION ADDRESS, 2026-12-24
  // (fidelity_plan.md A13; the pages and the choices are at mkIntEntry). <<<
  // It is loaded into a look-ahead level alone, pcReg untouched, and intPC
  // stays valid until it has retired; then the stream returns to pcReg.
  // (Until then a display said "not implemented" and it was skipped.)
  rule rl_int_ebox (running && armIntEbox);
    if (intE.active) begin
      if (drained) begin
        if (intE.settled) begin
          intE.finish;
          intPC <= tagged Invalid;
          branchSeq <= branchSeq + 1;   // commitNext's restart: back to the counter
        end else
          intE.settle;
      end
      pseq.runOn;
    end else if (pseq.remaining != 0)
      pseq.runOn;
    else if (drained && storesIn && !intWin && !prepInstrStored && !consoleHolds) begin
      match {.len, .di} = validValue(prepPrepared);
      ZMod zm = idxmod.modify(di);
      la.load(eboxLevel(di, prepPc, len, zm, eboxLevelKind(di, zm.prep)));
      rlev.setMark(la.tail(), LevelMark{pos: rlev.pos, adv: advSeq, sto: storeSeq, oth: otherSeq});
      intE.loaded;
      pseq.charge(2 * iboxCycles(di, False) - 1 + fpIboxCheckClocks(di, zm.da)
                  + fpIndexedIboxClocks(di, zm.da) - vflImmIndexedSaving(di));   // as rl_prepare's load
      opStarted;
    end
    eArm.send;
    haltedReg <= False;
  endrule

  rule rl_prepare (running && armPrepare);
    // Preparation: transfer the next instruction from the Y buffers
    // (both halves of a full-word instruction, which may straddle
    // 1Y/2Y); an E-box-class instruction is loaded into a look-ahead
    // level, an I-box-class one executes here once the levels have
    // drained. Stall until the word(s) are buffered and checked.
    Vector#(4, LaLevel) nl = prepNl;
    Bool done = False;
    // The instruction being prepared and the tests on it below were
    // computed in this rule until 2026-11-19; they are module-level now
    // (prepPc ... prepInstrStored, above armPrepare) so that a box's
    // resume can ask whether this rule would start an I-box instruction
    // (yieldToPrepare).  The same expressions, read in the same clock.
    HWordAddr pc = prepPc;
    Maybe#(Tuple2#(InstrLen, DecodedInstr)) prepared = prepPrepared;
    Bool progressivePending = prepProgressivePending;
    Bool instrStored = prepInstrStored;
    if (yieldToPrepare) resumeYielded <= True;
    if (ebox.busyFor(OwnerIbox))
      noAction;             // an I-box instruction is waiting on its operand read
    else if (pseq.remaining != 0)
      pseq.runOn;          // previous instruction's time budget still running
    else if (ilevOwed != 0)
      noAction;            // its owed level waits for a free slot (rl_ilev_extra, A9 step 5)
    else if (isValid(intDue) && !isValid(intPC))
      // >>> AN INTERRUPTION IS DUE: START NOTHING NEW, 2026-11-18. <<<
      // Ref. Manual p.48: interruption comes "AT THE END OF THE OPERATION
      // DURING WHICH THE INDICATOR IS TURNED ON" and "before execution of
      // the next instruction".  rl_interrupt waits for the levels to
      // drain (armInterrupt); until now rl_prepare went on starting
      // instructions while they drained, and an I-box instruction so
      // started was committed for good (since 2026-11-20 rl_int_recover
      // undoes what ran ahead of the level that raised it, but nothing
      // started after the interruption is due is ever undone).  The 7030 undoes such an instruction's index
      // change from its IX Rec. level (Perf. Char. Vol. 1 Table A-2, PDF
      // 69-71, the LX row's "IX Rec." level, docs/spec_lookahead.md 1.7;
      // App. A, PDF 63: "Recovery information is shipped back to the
      // I-box"; printed page numbers not checked).  Not starting it has the same
      // architectural effect.  FOUND 2026-11-18: the VFL internal-operand
      // wait (intWait) held C22-6578 Problem 2.12's "CM1111(BU,1),
      // $SB+0.7" four clocks, long enough for "LX, $2, 19.0" behind it to
      // run before the $VF interruption its LWF had raised, and ENDCYC
      // then stored through the new $2 (16 of the hundred transposed words wrong).
      // Levels ALREADY loaded still execute, as before -- unless the
      // interruption was raised by the level that just completed, when
      // rl_int_recover cancels them first.
      noAction;
    else if (!st.writeReady())
      noAction;   // a storing instruction could find the queue full: wait
    else if (xoverPending(nl) || clk < xoverLoadFreeAt)
      // A crossing store's second store level waits for the LAAR, and
      // nothing is loaded behind it (xoverLoadFreeAt's note).
      noAction;
    else if (storeFetchForwarding && fwdPending(nl))
      // "Further LA loading in the I-box is delayed until the forwarding
      // is completed" (storeFetchForwarding's note).
      noAction;
    else if (storeWait(nl) || clk < xstoreFreeAt)
      // STORE WAIT (R23-9732 Figs 3.1.13, 3.1.20, 3.1.24; StretchIBox's
      // storeWait): a pending level stores into an index register, the
      // indicators or the mask, and nothing is prepared until it has.
      // (xholdPc: only the index-storage hold of printed p.3-21.)
      begin
        Bool xs = clk < xstoreFreeAt;
        for (Integer k = 0; k < 4; k = k + 1) begin
          if (nl[k].valid &&& nl[k].storeAddr matches tagged Valid .sa &&& indexStorageWord(sa)) xs = True;
          if (nl[k].valid &&& nl[k].storeAddr2 matches tagged Valid .sb &&& indexStorageWord(sb)) xs = True;
        end
        if (xs) pseq.holdAt(pc);
      end
    else if (pseq.redecode &&& prepared matches tagged Valid {.rlen, .rdi}) begin
      // The decode p.3-21 says waits for the index store (the note at
      // redecodeAfterHold): this clock is its first, as at a load.  Only
      // for an E-box-class instruction: an I-box instruction's budget
      // (budgetClocks, charged from its dispatch) already serializes its
      // own decode, so its dispatch at the hold's end IS its decode's
      // start, and charging the decode here would count it twice.
      // (Merged with batch26's xholdPc, 2026-11-18: an FP indexed operand
      // from index storage held behind a VFL store into index storage
      // would take both this decode and fpHoldSerialClocks.  No deck or
      // atlas row reaches that combination; stated, not measured.)
      if (isEboxClass(rdi))
        pseq.charge(2 * iboxCycles(rdi, False) - 1);
      pseq.clearRedecode;
    end
    else if (instrStored)
      noAction;   // a pending level stores into this instruction (above)
    else if (consoleHolds) begin
      // THE PROGRAM HALT TRIGGER (the console's hooks, above yz): no
      // instruction is started until Program Start or Single Operation.
      // Or the INITIAL PROGRAM LOAD key's hold, whose steps are here.
      if (iplKeyed && la.count() == 0 && !ebox.busy() && ilevOwed == 0) begin
        // Printed p.125: "1. The execution of any program by the computer is
        // terminated.  2. The interruption system is temporarily disabled.
        // 3. All input-output operations on the exchange are terminated.
        // 4. All control words in the exchange are reset to zero.  5. The
        // exchange is set to interpret the next channel signal in a special
        // way.  6. All input-output units are reset to initial power-on
        // status": ready units stay ready, and "the control unit is reset to
        // select the unit with the selection address 0".  (The instruction in
        // execution is finished, not cut off: p.126 lets no program see it.)
        // The disk is not on the exchange and is left alone.
        ioDev.iplReset;
        ioDev.selectTapeUnit(0);
        ioDev.consoleReadEnded();
        st.setIrqEnabled(False);
        intPC <= tagged Invalid;
        iplKeyed <= False;
        iplWaiting <= True;
      end else if (iplWaiting &&& ioDev.channelSignalled() matches tagged Valid .ch) begin
        // "The first channel signal received ... starts initial program
        // loading, but it does not turn on the CS status bit": the fixed
        // control word has it off.  The READ goes on from where the unit
        // stands.  A unit that cannot read gives EPGK (p.113), and the load
        // is not successful.
        iplWaiting <= False;
        ControlWord fixed = iplFixedWord;
        if (ioDev.isPrinter(ch)) fixed.epgk = 1;
        else begin
          ioPending <= tagged Valid IoXfer {
            ch: ch, isWrite: False, memAddr: 4,
            devIdx: ioDev.isTape(ch) ? ioDev.tapePos()
                  : ioDev.isReader(ch) ? zeroExtend(ioDev.readerPos()) : 0,
            remaining: 1, suppressEop: True, skip: False, untilMark: False,
            zeroFill: False, fresh: True, badFill: False };
          iplActive <= True;
          iplFixed <= True;
        end
        ioDev.writeChanCW(ch, fixed);
      end
    end
    // (An E-box-class instruction at the interruption address is
    // rl_int_ebox's since 2026-12-24, A13; it never reaches this rule.)
    else if (prepared matches tagged Valid {.len, .di} &&& isEboxClass(di)) begin
      if (!laFull && !progressivePending) begin
        // ONE derivation of this instruction's addresses, used for both
        // the operand read below and the level's storeAddr further
        // down -- see StretchIBox's prepareExec.
        //
        // AND IT IS DERIVED FROM THE INSTRUCTION AS THE LEVEL WILL
        // CARRY IT, 2026-11-15: the index registers are read here, once
        // (carryIndex), and the E-box is later handed this same
        // instruction with its index fields cleared (rl_au_remove), so
        // `da`, `storeAddr` and the address executed at are one
        // derivation.  See LaCarry in StretchTypes.
        //
        // A8 (a), 2026-11-30: the index fetch, the modification and the
        // word-boundary crossing are mkIndexModify's (StretchIBoxStages),
        // one bundle; the notes on each stay here, at their use.
        ZMod zm = idxmod.modify(di);
        LaCarry carry = zm.carry;
        PreparedExec prep = zm.prep;
        Maybe#(WordAddr) da = zm.da;
        // >>> A CROSSING FIELD'S SECOND WORD IS FETCHED AHEAD TOO, 2026-11-30
        // (fidelity_plan.md A6 step 2). <<<  Table A-2's note (printed
        // A-12, PDF 71): "if opnd crosses over full word boundary, the no.
        // of LA opnd and/or store levels is doubled" -- the second word is
        // an operand level of its own, fetched by look-ahead like the
        // first, not read by the E-box when the level is removed.  `da2`
        // is that word; StretchLookAhead fetches it after the first, the
        // head waits for both (headReady), and rl_au_remove hands both to
        // the E-box (prefetch slots 0 and 1, the order vflFetchOperand and
        // vflRmwNextRead read them in).  Its time is xoverFetchClocks
        // (StretchStoreTiming).
        Maybe#(WordAddr) da2 = zm.da2;   // (mkIndexModify)
        // THE ONE LAAR (StretchIBox's laarInternal note): a level that
        // stores, or fetches an internal register, is not loaded while
        // another holds it or its last store is not yet accepted.
        Bool laarBusy = laarHeldByLevel(nl) || clk < laarFreeAt || st.storesPending();
        Bit#(16) serialNow = (pseq.heldAt == tagged Valid pc) ? fpHoldSerialClocks(di, da) : 0;
        if (isFpInstr(di) && !lftDeferredLaar(di, da)
            && needsLaar(fpLaarStore(di, prep.storeAddr), da) && laarBusy)
          noAction;
        else if (needsLaar(fpLaarStore(di, prep.storeAddr), da) && clk < xoverLaarFreeAt)
          noAction;   // a crossing store's second word holds the LAAR (xoverLaarFreeAt)
        else if (serialNow != 0) begin
          // Out of the index-store hold: the indexed I-box operand's reads
          // first (xholdPc above), then the load.
          pseq.paySerial(pc, serialNow);
        end
        else
        // >>> THE PROBE IS GONE, 2026-10-29. <<<  This used to call
        // `ebox.exec` with no operands so that `execute()` would bail
        // out with the address it wanted, and then treat a non-bail as
        // "classified as fetching but completed" and commit the
        // instruction inline.  Execution was therefore both a
        // supposedly side-effect-free query and the operation that
        // commits architectural effects, and every arm had to do no
        // irreversible work before noticing an operand was missing --
        // a contract no type enforced.
        //
        // Both of the probe's answers are now pure, and both were
        // PROVEN against it across the whole corpus before it was
        // removed (docs/ebox_roadmap.md):
        //
        //   the ADDRESS      -- `prep.operandAddr`, not one
        //                       disagreement in 5621 checks;
        //   "ALREADY DONE"   -- `prep.completesWithoutFetch`, zero
        //                       disagreements in 5621 checks, with its
        //                       six causes enumerated by measurement:
        //                       the decimal refusal, progressive with
        //                       index 0, M+/CM crossing a word
        //                       boundary, DF suppression, and AD.
        //
        // An instruction that will finish without reading now simply
        // gets a level with NO operand address, exactly like ST and
        // every other non-fetching E-box instruction, and is dispatched
        // through `ebox.start()` in the ordinary way.  The inline
        // completion path and its "classification mismatch" message are
        // gone with it -- there is no longer a classification to
        // mismatch.
        begin
          // Store-close-to-fetch (plan stage 3a note): if this level
          // fetches word `a`, wait for the NEWEST earlier level that
          // stores to `a` -- every current level is program-earlier
          // than this new one (the tail), and they retire head-first, so
          // waiting for the newest such store covers all older ones.
          //
          // The same wait covers a fetch of one of the E-BOX's OWN
          // registers -- words 7-15, the zeros/ones counts, the
          // accumulator and its sign byte, the indicators, mask,
          // remainder and factor. storeTarget() reports only stores to
          // storage, deliberately: an FP load or add writes the
          // accumulator, not memory. But a VFL or connective
          // instruction may ADDRESS those words, and then the value it
          // wants is one an unretired earlier level is still going to
          // write. There is no address to compare against, so any
          // level fetching 7-15 waits for the newest earlier level,
          // whatever that level does -- the E-box on the real machine
          // is one unit and cannot hand out its accumulator ahead of
          // the operation still in it. Found by jb_af1c F207C1:
          // DL(U),FPK1 immediately followed by CT0011(BU,3),10.5,
          // which read the sign byte as it was BEFORE the load zeroed
          // its flag bits; three half-words of separation and the same
          // pair passes.
          Maybe#(Bit#(2)) wf = tagged Invalid;
          if (da matches tagged Valid .a) begin
            Bool wfound = False;
            for (Integer i = 0; i < 4; i = i + 1) begin
              Bit#(2) pos = la.tail() - 1 - fromInteger(i);
              // (An I-box level with no store (iboxLevels) is not waited
              // for: the I-box instruction did its work at its dispatch.)
              Bool hz = nl[pos].valid
                        && !(nl[pos].ibox && !isValid(nl[pos].storeAddr))
                        && (levelStores(nl[pos], a)
                            || eboxRegister(a)
                            // and the second word of a crossing field
                            // (da2), fetched ahead since A6 step 2:
                            // decks/vfl_cross_fetch_second_word.strap
                            || (isValid(da2) && (levelStores(nl[pos], a + 1) || eboxRegister(a + 1))));
              if (!wfound && hz) begin wf = tagged Valid pos; wfound = True; end
            end
          end
          // Forwarded rather than fetched (storeFetchForwarding's note).
          Bool fwd = False;
          if (wf matches tagged Valid .wp &&& da matches tagged Valid .a)
            fwd = storeFetchForwarding && a >= 32 && !isValid(da2)
                  && !nl[wp].ibox && nl[wp].storeAddr == tagged Valid a
                  && !isValid(nl[wp].storeAddr2);
          // THE LEVEL'S KIND (fidelity_plan.md A5 part 2, 2026-11-27): an
          // instruction Table A-2 gives ONE level (StretchLaParts: FP op +
          // opnd, op + count, the FP store class) is loaded as that level,
          // so the model's level and the table's are the same object for
          // it.  Every other instruction is still one `Whole` level -- its
          // parts are not split yet (laParts has them; nothing allocates by
          // them).  DESCRIPTIVE: no rule reads `kind` (LaLevel's note).
          LaKind lkind = eboxLevelKind(di, prep);
          LaLevel lv = eboxLevel(di, pc, len, zm, lkind);
          lv.waitFor = wf;
          lv.fwd = fwd;
          la.load(lv);
          rlev.setMark(la.tail(), LevelMark{pos: rlev.pos, adv: advSeq, sto: storeSeq, oth: otherSeq});
          pcReg <= pc + ((len == Full) ? 2 : 1);
          // Its preparation time, OF WHICH THIS CLOCK IS THE FIRST
          // (2026-11-17): `ibusy` clocks follow the load, so a
          // decode of N clocks is N - 1 here.  Before, the load clock
          // came on top and a VFL decode of 3.6 us (12 clocks) took 13,
          // 14 with the removal clock `ib` now gives back.  An I-box
          // operand also passes the I-Checker (fpIboxCheckClocks).
          Bit#(16) prepClk = 2 * iboxCycles(di, False) - 1
                             + fpIboxCheckClocks(di, da)
                             + fpIndexedIboxClocks(di, da)
                             - vflImmIndexedSaving(di);   // no word-boundary test (StretchTiming)
          Bit#(16) paid = pseq.paidFor(pc);
          pseq.charge((prepClk > paid) ? prepClk - paid : 0);
          pseq.discard;
          opStarted;
        end
      end
    end else if (prepared matches tagged Valid {.len, .di} &&& di matches tagged BranchInd .bi
                 &&& !indexIndicator(bi.indNum) &&& !isValid(intPC)) begin
      // A branch on an arithmetic indicator: guess not taken (plan
      // §6d). Load it as a branch level with its target, mark its
      // position among the recovery levels (rlev), and carry on down
      // the fall-through path. One guess at a time.
      if (!guessPending && !laFull && !progressivePending) begin
        la.load(LaLevel{valid: True, kind: Whole, ibox: False, di: di, pc: pc, len: len, da: tagged Invalid,
                        data: tagged Invalid, fetchIssued: False, da2: tagged Invalid, data2: tagged Invalid, fetch2Issued: False, waitFor: tagged Invalid, fwd: False,
                        branch: True, target: effAddr19(st, bi.addr, {3'b0, bi.idx}),
                        storeAddr: tagged Invalid, storeAddr2: tagged Invalid,
                        carry: LaCarry{addr: 0, lbo: 0}});
        rlev.setMark(la.tail(), LevelMark{pos: rlev.pos, adv: advSeq, sto: storeSeq, oth: otherSeq});
        guessPending <= True;
        pcReg <= pc + ((len == Full) ? 2 : 1);
        opStarted;
        pseq.charge(2 * 6);   // the branch's four-level load (Blosk p.39)
        pseq.discard;
      end
    end else if (prepared matches tagged Valid {.len, .di}) begin
      // I-box class: execute ahead of pending levels unless a hazard
      // (plan §6c) says wait; never while the arithmetic unit's own
      // instruction is mid-flight (it owns the resume path).
      // (or BESIDE a level a box holds -- the FP box, and since 2026-11-23
      // the divider, decimal adder and VFL multiplier (boxReleases) -- in
      // the clock the resume yields or the hold clocks: the level release,
      // above yieldToPrepare; mkEBox refuses an instruction that would bail.)
      // An I-box store that will need a store level waits for a free one.
      Maybe#(WordAddr) sw = iboxStoreWord(di);
      if ((!ebox.busyFor(OwnerLA) || yieldToPrepare || besideHold)
          && !iboxHazard(st, guessPending, di, nl)
          && !(isValid(sw) && storeNeedsLevel && laFull)
          && !(iboxLevels && !isValid(intPC) && laFull)   // LA full stalls the I-box (A9 step 3)
          && !preClearHolds(di, pc)                                 // its test level first (A9 step 7)
          && !execOpWaits(di)                                       // EX / EXIC: the window first (A9 step 7 (c))
          && !lveBehindStore(di, nl)) begin
        match {.completed, .d1, .tk, .rs} <- startExecute(pc, len, di,
                              isValid(intPC) ? tagged Valid pcReg : tagged Invalid);
        Bool rowHeld = completed && rowHolds(rs);   // its first store held (`storeRowLevels`)
        done = d1;
        Bool refused = uncountRefused && ebox.busyFor(OwnerLA) && !completed;
        if (!refused) begin
          opStarted;
          if (preClearLevels && preClears(di)) pre.started;   // its test level consumed (A9 step 7)
          advSeq <= advSeq + 1;   // the I-box has advanced (interruption recovery)
          iboxAt <= clk;          // ... in this clock (rl_int_watch)
          // storeSeq counts the I-box stores MADE ahead (not held in a
          // level); one that reads first is counted, or held, when it
          // completes (rl_exec_resume).
          if (completed && iboxLevels && !isValid(intPC))   // the levels after its first (A9 step 5)
            oweIboxLevels(pc, len, di, tk, isValid(sw) && storeNeedsLevel, rowHeld);
          if (completed &&& sw matches tagged Valid .w &&& storeNeedsLevel)
            holdStoreInLevel(pc, len, di, w);
          else if (rowHeld)
            holdStoreInLevel(pc, len, di, validValue(rs));
          else begin
            if (storeRowLevels && rowInstr(di)) begin
              if (rowCounts(rs)) storeSeq <= storeSeq + 1;   // a store row counts the word it made
            end
            else if (isIboxStore(di) && (completed || !isValid(sw)) && !storeGivenBack(di))
              storeSeq <= storeSeq + 1;
            // ITS LEVEL (iboxLevels): loaded at completion; one that reads
            // first loads it in rl_exec_resume.
            if (completed && iboxLevels && !isValid(intPC)) loadIboxLevel(pc, len, di);
          end
          pseq.discard;
        end
      end
    end
    eArm.send;
    haltedReg <= done;
  endrule

  method Action start();
    running <= True;
  endmethod

  method Action stop();
    running <= False;
  endmethod
  method Bool halted() = haltedReg;
  method Bool idle() = haltedReg && !(st.irqEnabled() &&
                         (isValid(ioPending) || statusWaiting || armInterrupt || isValid(intPC)));

  method HWordAddr getPC() = pcReg;
  method Action setPC(HWordAddr a);
    pcReg <= a;
    restartSeq <= restartSeq + 1;
    haltedReg <= False;
  endmethod

  // p.126: "The exchange automatically stores in the control word
  // location for the channel responsible for the channel signal a
  // fixed control word with the following contents: Data word address
  // = 4, Chain flag = 1, Multiple flag = 0, Skip flag = 0, Count = 1,
  // Refill address = 4", and then "initiates a READ for the indicated
  // channel, using the fixed control word".
  //
  // THE CHANNEL SIGNAL IS NOT SEPARATELY MODELLED.  StretchIO has one
  // tape unit on its own channel with no not-ready/ready transition
  // to raise one, and p.126 says loading works "only from a unit
  // having the selection address 0" -- which is what that unit is.
  // So this method is the key press and the signal together.  Item 7
  // of docs/NEXT.md 5k remains open for the multi-unit case.
  //
  // suppressEop is True because p.126 says "The EOP as well as the EE
  // indications, however, are not turned on upon the completion of
  // the operation."
  method Action iplStart();
    ioDev.writeChanCW(chanTape, iplFixedWord);
    ioPending <= tagged Valid IoXfer {
      ch: chanTape, isWrite: False, memAddr: 4, devIdx: 0,
      remaining: 1, suppressEop: True, skip: False, untilMark: False,
      zeroFill: False, fresh: False, badFill: False };
    iplActive <= True;
    iplFixed <= True;
  endmethod

  // The INITIAL PROGRAM LOAD key alone; a unit's channel signal
  // (StretchIO operatorSignal, operatorReadyTape) then starts the load.
  method Action iplKey();
    iplKeyed <= True;
    iplHold <= True;
  endmethod

  method Action programHalt(Bool on);
    progHalt <= on;
  endmethod
  // Single Operation turns the trigger on and lets one instruction past it
  // (INFERENCE: p.28's stepping sequence presses no Program Halt, and p.26's
  // "further pulsing has no effect" needs the machine to stop again).
  method Action singleOperation();
    progHalt <= True;
    opReq <= opReq + 1;
  endmethod
  // Under the trigger halted() lasts one clock only (rl_prepare writes
  // haltedReg <= done every clock it fires): a bench stepping with the
  // console waits on haltStatus(), not halted().
  method Bool haltStatus() = consoleHolds && !armRecover && !busyXfer && !ixs.pending
                             && !resumeReady && !headReady && la.count() == 0
                             && !ebox.busy() && pseq.remaining == 0 && ilevOwed == 0;
  method Action panelWord(Maybe#(Word64) w);
    panelW <= w;
  endmethod
  method Action enterInstruction(Word64 w);
    enterW <= w;
    enterAt <= pcReg[18:1];
    enterReq <= enterReq + 1;
  endmethod
  method Action disableLookahead(Bit#(4) d);
    laDisabled <= d;
  endmethod

  interface mem = st;
  interface io = ioDev;
endmodule

endpackage
