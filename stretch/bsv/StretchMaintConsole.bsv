// StretchMaintConsole.bsv -- the IBM 7101 CPU MAINTENANCE CONSOLE's manual
// controls, as far as R23-9713 specifies them and as far as they reach
// the machine without going through the instruction unit or look-ahead.
// fidelity_plan.md A12; docs/console.md §2 (every control, built or not,
// with its page).  Source: R23-9713, "7101 Maintenance Console", CE Manual
// of Instruction, 1961 (docs/R23-9713_7101_Maint_Console_1961.pdf; printed
// page = PDF page), pp.19, 23-28 read first-hand at 170 dpi.
//
// A SEPARATE MODULE OUTSIDE THE CORE, and that is the manual's own
// arrangement: printed p.14 (index), "the console uses only non-logic
// circuits, such as indicator drivers, lights, and switches"; printed
// p.19, the panel keys' "outputs ... are gated to the storage out-bus by
// AND circuits located in a storage bus frame", the address keys' "into
// register W by AND circuits located in the instruction unit frame".  So
// the console is switches wired to the CPU's existing paths, and here it
// is a module that drives the core's existing interfaces: the storage
// interface (`core.mem`) for display and store, the run latch
// (`core.start` / `core.stop`) for the clock.
// Nothing inside mkStretchCore changed for the 2026-11-30 controls; the
// 2026-12-05 ones use the six console methods it gained (below).
//
// WHAT IS BUILT (each press is a testbench input -- OURS, the CE):
//   panel keys D29-D60/B29-B60 and the set-up switches F65/F66 (p.19,
//     p.24's nine-row table); address keys F31-F48 (p.19); Maintenance
//     Mode F49, which "supplies voltage to the pulse switches" (p.19), so
//     no pulse switch here does anything with it off;
//   Display A18, Consecutive Display A20, Store A22, Consecutive Store
//     A24, Enter Instruction A26 (p.27), with registers W, 1Y, 2Y and X;
//   Start Clock D20 and Stop Clock D22 (p.25), the core's run latch.
// Initial Program Load A14 is NOT a method here: p.26 says it produces
// "the same results" as the 7152's, which is StretchCore.iplStart, and
// the MCP boot benches already drive that.
// SINCE 2026-12-05 (fidelity_plan.md A12, second step), the controls that
// act on the instruction unit and look-ahead, through the core's console
// hooks (StretchCore.bsv, the note above `yz`; each is one small method):
//   Program Halt D26 / Program Start D24 (p.25): the core's program halt
//     trigger (core.programHalt);
//   Single Operation B26 (p.26) and Multiple Operation F58 (p.23, the
//     Multi-Op key of p.28): core.singleOperation, F58 repeating it at
//     p.28's "10 instructions per second";
//   1 / 2 / 3 Pulse C20 / C22 / C24 (p.25): the run latch up for exactly
//     1, 2 or 3 clocks, one clock being one A-or-B pulse
//     (docs/clock_unit.md);
//   Repeat Instruction F56 (p.23): the panel keys into 1Y/2Y in place of
//     storage's words (core.panelWord);
//   Enter Instruction A26's execution (p.27-28): core.enterInstruction,
//     executed by Single Operation;
//   Disable Lookahead 1-4 F52-F55 (p.23): core.disableLookahead;
//   the index-storage test, F61 Read, F62 Write, F63 Address Advance, F64
//     Error Stop and A16 Start (p.24, p.27), here in the console: it uses
//     the storage interface, as Display does.
// WHAT IS NOT, and why: docs/console.md §2-§3 and fidelity_plan.md A12.
//
// THE REGISTERS ARE THE CONSOLE'S VIEW, NOT THE I-BOX'S.  1Y, 2Y, X and W
// are instruction-unit registers on the real machine (p.27); the model's
// I-box has no registers by those names, so this module keeps its own
// copies of what p.27 says they hold after each manual operation.  They
// are what a CE would read off panel 3, and nothing in the core reads
// them.  1Y "contains the original word from core storage with its ECC
// bits": the check bits are not shown (the storage interface returns the
// corrected word; NOT BUILT), so 1Y and X show the same data.
//
// TIMING: R23-9713 gives none for display or store.  Each is one storage
// request through `core.mem`, taking what the storage model takes, with
// the clock stopped.  THE CLOCK-STOPPED INTERLOCK IS AN INFERENCE:
// p.25's Program Halt exists "to stop the program ... and allow manual
// intervention", and p.26-27 put the other manual operations after a
// stop; no page says display or store is refused while running.  Here a
// press while the clock runs is ignored and counted (`refusedPresses`),
// because a manual storage request racing the running core's own would
// be a model artifact, not a 7030 behaviour.

package StretchMaintConsole;

import StretchTypes::*;
import StretchStorage::*;
import StretchCore::*;

// A three-position set-up switch, p.24: "Both switches (01 and 10) have
// three set positions -- up, down, normal."
typedef enum { SetupUp, SetupNormal, SetupDown } SetupPos deriving (Bits, Eq, FShow);

// The 1010... pattern "starting with the panel key zero" (p.24): IBM bit
// 0 is the Bluespec MSB, so key 0 = bit 63.
Word64 pattern10 = 64'hAAAAAAAAAAAAAAAA;
Word64 pattern01 = 64'h5555555555555555;

// p.24's table, exactly (Switch 01, Switch 10, Action):
//   up up: zeros;  down down: ones;
//   01 down with 10 up or normal: OR with 0101;
//   10 down with 01 up or normal: OR with 1010;
//   every other combination: "No effect."
function Word64 panelKeyOutput(Word64 keys, SetupPos s01, SetupPos s10);
  if (s01 == SetupUp && s10 == SetupUp)         return 0;
  else if (s01 == SetupDown && s10 == SetupDown) return '1;
  else if (s01 == SetupDown)                     return keys | pattern01;
  else if (s10 == SetupDown)                     return keys | pattern10;
  else                                           return keys;
endfunction

interface StretchMaintConsole;
  // Level switches and keys (telephone type, p.16/p.19): they hold a level.
  method Action setPanelKeys(Word64 keys);
  method Action setPanelKeySetup(SetupPos s01, SetupPos s10);
  method Action setAddressKeys(WordAddr a);
  method Action setMaintenanceMode(Bool on);
  // Pulse switches (p.25-27): one press, one pulse.
  method Action pressDisplay();            // A18
  method Action pressConsecutiveDisplay(); // A20
  method Action pressStore();              // A22
  method Action pressConsecutiveStore();   // A24
  method Action pressEnterInstruction();   // A26
  method Action pressStartClock();         // D20
  method Action pressStopClock();          // D22
  method Action pressProgramStart();       // D24
  method Action pressProgramHalt();        // D26
  method Action pressSingleOperation();    // B26
  method Action pressPulse(UInt#(2) n);    // C20 / C22 / C24: n = 1, 2, 3
  method Action pressStartIndexTest();     // A16
  // Level switches acting on the instruction unit and look-ahead (p.23-24).
  method Action setRepeatInstruction(Bool down);    // F56
  method Action setMultipleOperation(Bool down);    // F58
  method Action setDisableLookahead(Bit#(4) down);  // F52-F55, bit k = level k+1
  method Action setIndexTestRead(Bool down);        // F61
  method Action setIndexTestWrite(Bool down);       // F62
  method Action setIndexTestAdvance(Bool down);     // F63
  method Action setIndexTestErrorStop(Bool down);   // F64
  // What panel 3 shows.
  method Word64 reg1Y();
  method Word64 reg2Y();
  method Word64 regX();
  method WordAddr regW();
  method Word64 panelKeys();     // the panel keys' output lines (p.24)
  method Bool busy();            // a display/store is in progress
  method Bit#(16) refusedPresses();
  method Bool pulsing();         // a 1/2/3 pulse press is still being given
  method Bit#(16) indexTestCycles();   // index-storage test cycles made
  method Bool indexTestOn();     // the test was started and is not stopped
endinterface

// p.28, Multi-Op: "single step at a rate of 10 instructions per second".
// One clock is 0.3 us (docs/clock_unit.md), so 0.1 s is 333,333 clocks
// (333,333.3; the fraction dropped).  Counted in the console's own clock,
// which runs whether or not the CPU's is stopped (p.14: the console is
// switches, and the key is held by a person).
Integer multiOpPeriod = 333333;

module mkStretchMaintConsole#(StretchCore core)(StretchMaintConsole);
  Reg#(Word64)   keys     <- mkReg(0);
  Reg#(SetupPos) set01    <- mkReg(SetupNormal);
  Reg#(SetupPos) set10    <- mkReg(SetupNormal);
  Reg#(WordAddr) addrKeys <- mkReg(0);
  Reg#(Bool)     maint    <- mkReg(False);
  Reg#(Word64)   y1       <- mkReg(0);
  Reg#(Word64)   y2       <- mkReg(0);
  Reg#(Word64)   x        <- mkReg(0);
  Reg#(WordAddr) w        <- mkReg(0);
  Reg#(Bool)     clockOn  <- mkReg(False);   // what Start/Stop Clock last did
  Reg#(Bool)     waitResp <- mkReg(False);   // a display's storage read is out
  Reg#(Bit#(16)) refused  <- mkReg(0);
  // The instruction-unit controls (2026-12-05).
  Reg#(Bool)     repeatSw <- mkReg(False);   // F56
  Reg#(Bool)     multiSw  <- mkReg(False);   // F58
  Reg#(Bit#(19)) multiCnt <- mkReg(0);
  Reg#(Bit#(4))  disLa    <- mkReg(0);       // F52-F55
  PulseWire      pwSingle <- mkPulseWire;    // B26 pressed this clock
  RWire#(Bool)   rwHalt   <- mkRWire;        // D26 (True) / D24 (False) pressed
  Reg#(UInt#(2)) pulses   <- mkReg(0);       // pulses still to give
  Reg#(Bool)     pulseRun <- mkReg(False);   // the latch is up for them
  // The index-storage test (F61-F64, A16).
  Reg#(Bool)     istRd    <- mkReg(False);
  Reg#(Bool)     istWr    <- mkReg(False);
  Reg#(Bool)     istAdv   <- mkReg(False);
  Reg#(Bool)     istErr   <- mkReg(False);
  Reg#(Bool)     istOn    <- mkReg(False);
  Reg#(Bool)     istRead  <- mkReg(False);   // a test read is out
  Reg#(Maybe#(Word64)) istWrite <- mkReg(tagged Invalid);   // its write-back
  Reg#(Bit#(16)) istCycles <- mkReg(0);

  Word64 pk = panelKeyOutput(keys, set01, set10);

  // "internal storage addresses are not displayed since they have
  // individual indicators on the console panel" (p.27): words 0-15.
  // Index storage, words 16-31, "are displayed in a similar manner".
  function Bool internalAddr(WordAddr a) = (a < 16);

  // A manual storage operation may start: maintenance mode on (p.19), the
  // clock stopped (the INFERENCE in the header), nothing in progress.
  Bool canManual = maint && !clockOn && !waitResp && pulses == 0 && !istOn;

  function Action display(WordAddr a, Bool consecutive);
    action
      if (!canManual) refused <= refused + 1;
      else begin
        w <= a;
        // p.27: "The previous contents of register X have entered register
        // 2Y" (display); for consecutive display "the contents of register
        // X is gated into register 2Y before the new word is received".
        y2 <= x;
        if (!internalAddr(a)) begin
          core.mem.readWordReq(a);
          waitResp <= True;
        end
      end
    endaction
  endfunction

  function Action store(WordAddr a);
    action
      if (!canManual || !core.mem.writeReady()) refused <= refused + 1;
      else begin
        // p.27: "The contents of the panel switches ... are gated to the
        // storage-out bus, into register 1Y, through the I checker, and
        // into register X"; then to index storage, or through look-ahead
        // to the storage-in bus, or for internal storage "with VFL parity,
        // into the desired register".  The storage interface's writeWord
        // is that last step for all three: it dispatches words 0-31 to the
        // internal registers and index storage itself.
        w <= a;
        y1 <= pk;
        x <= pk;
        core.mem.writeWord(a, pk);
      end
    endaction
  endfunction

  rule rl_display_resp (waitResp && !istRead && core.mem.responseReady());
    let v <- core.mem.readWordResp();
    // p.27: "register 1Y contains the original word from core storage
    // with its ECC bits, while register X contains the corrected word".
    y1 <= v;
    x <= v;
    waitResp <= False;
  endrule

  // ---- The instruction-unit controls (2026-12-05) ----
  // The level switches F56 and F52-F55 hold a level on the core's lines
  // every clock.  NOT conditioned on Maintenance Mode: p.19 names the pulse
  // switches, the panel-key gating "in the storage bus control for manual
  // operations", address 4 and error injection, not these (INFERENCE).
  // Repeat Instruction gates the panel keys' OUTPUT lines (the set-up
  // switches included, p.24: "appear on the output lines").
  (* fire_when_enabled, no_implicit_conditions *)
  rule rl_level_switches;
    core.panelWord(repeatSw ? tagged Valid pk : tagged Invalid);
    core.disableLookahead(disLa);
  endrule

  // Single Operation (B26) and Multiple Operation (F58): F58 "has the same
  // effect as repeated depressions of the single operation switch" (p.23),
  // the first at the switch's going down, then every multiOpPeriod clocks.
  // One rule drives the core's trigger, so its two writers never meet.
  rule rl_halt_ctl (maint && (isValid(rwHalt.wget) || pwSingle || (multiSw && multiCnt == 0)));
    if (rwHalt.wget matches tagged Valid .h) core.programHalt(h);
    else core.singleOperation();
  endrule
  rule rl_multi_count (multiSw);
    multiCnt <= (multiCnt == fromInteger(multiOpPeriod - 1)) ? 0 : multiCnt + 1;
  endrule

  // 1 / 2 / 3 Pulse (p.25): the latch is raised, and dropped again after
  // exactly `pulses` clocks (core.start takes effect the next clock).
  rule rl_pulse_start (pulses != 0 && !pulseRun);
    core.start();
    pulseRun <= True;
  endrule
  rule rl_pulse_run (pulseRun);
    if (pulses == 1) begin core.stop(); pulseRun <= False; end
    pulses <= pulses - 1;
  endrule

  // THE INDEX-STORAGE TEST (p.24 F61-F64, p.27 A16).  What the pages give:
  // read cycles (F61) or read-and-write cycles (F62), "conditioned by
  // maintenance mode", started "When the CPU is stopped" by A16, the
  // address "advanced by one during each cycle" with F63, ended "by
  // turning off the level switch at F61 or F62 or by a stop-on-error
  // condition"; the word read "is checked by the I checker".  What they
  // do not give, and what is chosen here (each an INFERENCE):
  //   - the first address is register W, made an index address (16 + its
  //     low four bits): p.27 has W feed "the index address bus";
  //   - the address advances within index storage's 16 words, wrapping;
  //   - the word read goes, as in Display, into 1Y and through the I
  //     checker into X;
  //   - F62's write puts back the word just read (a read-and-write cycle,
  //     like a core storage regeneration); no page names its data;
  //   - one cycle at a time, each when the last is done; no rate is given.
  // F64 is held but has nothing to act on: the model's index storage has
  // no check bits, so the I checker never finds an error (NOT BUILT).
  WordAddr istAddr = 16 + zeroExtend(w[3:0]);
  rule rl_ist_issue (istOn && (istRd || istWr) && !istRead && !isValid(istWrite)
                     && maint && !clockOn && !waitResp);
    core.mem.readWordReq(istAddr);
    istRead <= True;
  endrule
  rule rl_ist_stop (istOn && !istRd && !istWr && !istRead && !isValid(istWrite));
    istOn <= False;   // F61 and F62 both off: the test ends
  endrule
  function Action istNext() =
    action
      istCycles <= istCycles + 1;
      if (istAdv) w <= (istAddr == 31) ? 16 : istAddr + 1;
      else w <= istAddr;
    endaction;
  rule rl_ist_resp (istRead && core.mem.responseReady());
    let v <- core.mem.readWordResp();
    y1 <= v;
    x <= v;
    istRead <= False;
    if (istWr) istWrite <= tagged Valid v;
    else istNext;
  endrule
  rule rl_ist_write (istWrite matches tagged Valid .v &&& core.mem.writeReady());
    core.mem.writeWord(istAddr, v);
    istWrite <= tagged Invalid;
    istNext;
  endrule

  method Action setPanelKeys(Word64 k);
    keys <= k;
  endmethod
  method Action setPanelKeySetup(SetupPos s01, SetupPos s10);
    set01 <= s01; set10 <= s10;
  endmethod
  method Action setAddressKeys(WordAddr a);
    addrKeys <= a;
  endmethod
  method Action setMaintenanceMode(Bool on);
    maint <= on;
  endmethod

  method Action pressDisplay();
    display(addrKeys, False);
  endmethod
  method Action pressConsecutiveDisplay();
    // "the contents of register W is increased by 1" (p.27)
    display(w + 1, True);
  endmethod
  method Action pressStore();
    store(addrKeys);
  endmethod
  method Action pressConsecutiveStore();
    // "obtained by increasing the contents of register W [and] by 1"
    store(w + 1);
  endmethod
  method Action pressEnterInstruction();
    // p.27: "The contents of the panel switches are set into register 1Y
    // with instruction unit parity.  No other action is produced by this
    // switch."  "The instruction may be executed by depressing the single
    // operation start switch" (p.27): the core's 1Y for the counter's word
    // (core.enterInstruction), executed by Single Operation.
    if (!maint) refused <= refused + 1;
    else begin y1 <= pk; core.enterInstruction(pk); end
  endmethod
  method Action pressStartClock();
    // p.25: "allows controlled clock pulses to be distributed to the CPU."
    if (!maint || waitResp || pulses != 0 || istOn) refused <= refused + 1;
    else begin core.start(); clockOn <= True; end
  endmethod
  method Action pressStopClock();
    // p.25: "stops distribution of the controlled clock pulses."
    if (!maint) refused <= refused + 1;
    else begin core.stop(); clockOn <= False; end
  endmethod
  method Action pressProgramStart();
    // p.25: "allows the CPU to resume high-speed operation, by resetting
    // the program halt trigger."
    if (!maint) refused <= refused + 1;
    else rwHalt.wset(False);
  endmethod
  method Action pressProgramHalt();
    // p.25: "turns on the program halt trigger that suppresses lookahead
    // loading".
    if (!maint) refused <= refused + 1;
    else rwHalt.wset(True);
  endmethod
  method Action pressSingleOperation();
    // p.26: "Each depression of this switch allows one instruction to be
    // executed."  The core's singleOperation turns the trigger on and lets
    // one instruction past it; p.28's stepping sequence presses it with the
    // clock stopped and then pulses.
    if (!maint) refused <= refused + 1;
    else pwSingle.send;
  endmethod
  method Action pressPulse(UInt#(2) n);
    // p.25: "The clock must be stopped before this control is effective."
    if (!maint || clockOn || pulses != 0 || n == 0) refused <= refused + 1;
    else pulses <= n;
  endmethod
  method Action pressStartIndexTest();
    // p.27: "When the CPU is stopped, this switch initiates a series of
    // index storage read or read-and-write cycles".
    if (!maint || clockOn || pulses != 0 || waitResp || istOn) refused <= refused + 1;
    else istOn <= True;
  endmethod
  method Action setRepeatInstruction(Bool down);
    repeatSw <= down;
  endmethod
  method Action setMultipleOperation(Bool down);
    multiSw <= down;
  endmethod
  method Action setDisableLookahead(Bit#(4) down);
    disLa <= down;
  endmethod
  method Action setIndexTestRead(Bool down);
    istRd <= down;
  endmethod
  method Action setIndexTestWrite(Bool down);
    istWr <= down;
  endmethod
  method Action setIndexTestAdvance(Bool down);
    istAdv <= down;
  endmethod
  method Action setIndexTestErrorStop(Bool down);
    istErr <= down;
  endmethod
  method Bool pulsing() = pulses != 0;
  method Bit#(16) indexTestCycles() = istCycles;
  method Bool indexTestOn() = istOn;
  method Word64 reg1Y() = y1;
  method Word64 reg2Y() = y2;
  method Word64 regX() = x;
  method WordAddr regW() = w;
  method Word64 panelKeys() = pk;
  method Bool busy() = waitResp;
  method Bit#(16) refusedPresses() = refused;
endmodule

endpackage
