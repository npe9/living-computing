// StretchMaintConsoleTest.bsv -- the 7101 maintenance console's built
// controls (StretchMaintConsole.bsv), driven the way R23-9713 says a CE
// drives them, on a real mkStretchCore.  fidelity_plan.md A12,
// docs/console.md §2.  Run by tests/run_maint_console_test.sh.
//
// EVERY PRESS IS OURS (a scripted CE).  The sequence:
//   1. pulse switches with Maintenance Mode off do nothing (p.19: F49
//      "supplies voltage to the pulse switches").
//   2. the panel keys' output under all nine set-up positions (p.24).
//   3. a three-instruction program STORED into storage with Store and
//      Consecutive Store (p.27), and a word stored into index storage.
//   4. Display and Consecutive Display (p.27): 1Y, X, 2Y, W.
//   5. Display of an internal address: no storage reference ("internal
//      storage addresses are not displayed", p.27).
//   6. Enter Instruction: the panel keys into 1Y, nothing else (p.27).
//   7. Start Clock runs the stored program (p.25); a Store while it runs
//      is refused (the INFERENCE in StretchMaintConsole.bsv); Stop Clock;
//      Display shows what the program stored.
// THE INSTRUCTION-UNIT CONTROLS (2026-12-05, fidelity_plan.md A12 step 2):
//   8. a ten-instruction program (below) stored with Store; (a) run
//      straight; (b) Program Halt, then p.28's Single Operation + 1-pulses,
//      one instruction a press (I-box, FP levels, a guessed BRZ, a
//      crossing full-word VFL, a taken B), checking the counter after
//      each, that further pulsing has no effect (p.26), and the results
//      equal the straight run's; (c) one single operation, then Program
//      Start, then 3-pulses to the end (p.26 "effective indefinitely");
//      (d)(e) the whole program by 1-pulses and by 3-pulses, the counts
//      pinned as MEASURED (below); a pulse refused while the clock runs.
//   9. Enter Instruction executed, p.28's five steps exactly (no Program
//      Halt press): LVI $2,7 | V+I $2,9 entered at the counter's word,
//      the left half first, then storage's next word; the stored word at
//      the counter is not run.
//  10. Repeat Instruction (p.23): V+I $1,1 | V+I $1,2 in the panel keys,
//      by single operation, then continually under Program Start (X1
//      checked against the counter), then p.23's cross-over (L(BU,8) with
//      its left half in keys 32-63) decoding as one full word.
//  11. Multiple Operation (p.23) at 10 a second (p.28): three single
//      operations in two periods (666,666 clocks) and a bit.
//  12. Disable Lookahead (p.23): one level runs the program to the same
//      results, slower; all four off, nothing starts (INFERENCE).
//  13. The index-storage test (p.24, p.27): F61 with F63 from W = 30
//      (wraps to 16), F61 alone, F62 with F63 over a wrap (every word
//      unchanged), stopping when the switch goes off, A16 refused while
//      the clock runs.
// Index values are in half-word units: an immediate 1 is bit 32 of the
// value field (0x0000200000000000).
//
// MEASURED, and pinned (pulsed_1_count 101, pulsed_3_presses 35): the
// straight run takes 109 running clocks (111 from the Start Clock press to
// the bench seeing the halt), 101 1-pulses, 35 3-pulses.  NOT CLOCK-EXACT,
// because StretchMemory's `tick` counts a unit's busy and read time on
// every simulator clock, stopped or not, so a reference in flight
// finishes in the stopped clocks (docs/console.md §3).  Single-operation
// stepping takes 119 (the trigger drains between instructions).  A move
// of these pins needs a cause.
//
// The instruction counter is set by the bench (core.setPC): R23-9713
// names no key that sets it (docs/console.md §2.7).
//
// THE STEPPING PROGRAM (sections 8, 12), assembled by strap/strap_asm.py:
//         SLC, (8)200.0
//   START LVI, $1, 5.0
//         L(N), FA
//         +(N), FB
//         ST(N), FC
//         BRZ, BAD
//         L(BU,8), VA
//         ST(BU,8), VC
//         B, NEXT
//   BAD   BEW, $
//   NEXT  SX, $1, 165
//         BEW, $
//         SLC, (8)240.0
//   FA    DD(BU,64), 0      (and FB, FC, VA, VC; FA, FB, VA stored by the
//                            bench, OURS)
// words 128-134 = sp0-sp6 below; START = half-word 256, BEW = 268.
// The panel-key words (enterVal, repeatVal, multiVal, crossVal) are the
// same assembler's half words, recombined.
//
// THE PROGRAM, assembled by strap/strap_asm.py from
//         SLC, (8)100.0
//   START LVI, $1, 5.0
//         SX,  $1, 120
//         BEW, $
// gives word 64 = 0x00014301001E0310, word 65 = 0x0010500000000000,
// START = half-word 128.
//
// INJECTIONS, OBSERVED (each reverted by its exact inverse patch, or, for
// sections 8-13, made on a scratch copy): see the table in
// tests/run_tests.sh above the run line.  Every one of the ten made for
// sections 8-13 is caught; three of them as a watchdog hang.

package StretchMaintConsoleTest;

import StmtFSM::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchCore::*;
import StretchMaintConsole::*;

(* synthesize *)
module mkMaintConsoleTb(Empty);
  StretchCore core <- mkStretchCore;
  StretchMaintConsole mc <- mkStretchMaintConsole(core);
  Reg#(Bit#(32)) fails <- mkReg(0);
  Reg#(Bit#(32)) n <- mkReg(0);

  function Action check(String label, Word64 got, Word64 want) =
    action
      if (got == want) $display("PASS %s = 0x%016h", label, got);
      else begin
        $display("FAIL %s = 0x%016h, expected 0x%016h", label, got, want);
        fails <= fails + 1;
      end
    endaction;

  Word64 keys = 64'h00000000FFFF0000;
  Word64 w64 = 64'h00014301001E0310;
  Word64 w65 = 64'h0010500000000000;
  Word64 x2v = 64'h0000500000000000;   // an index word, value 1.0 (OURS)

  // ---- sections 8-13 (2026-12-05): the stepping program and its words,
  // assembled by strap/strap_asm.py (the header) ----
  Word64 sp0 = 64'h0001430100280060;
  Word64 sp1 = 64'h00284020002880e0;
  Word64 sp2 = 64'h00215cc20028c080;
  Word64 sp3 = 64'h0400105000290080;
  Word64 sp4 = 64'h040010d000216800;
  Word64 sp5 = 64'h0021500000294310;
  Word64 sp6 = 64'h0021900000000000;
  Word64 fpVal = 64'h0048000000000000;  // FA = FB (OURS: a normalized FP word)
  Word64 vaVal = 64'hA500000000000000;  // VA (OURS)
  Word64 x1Mark = 64'h00ABC00000000000; // X1 marker (OURS)
  Word64 enterVal  = 64'h0000e50100012505;  // LVI $2,7      | V+I $2,9
  Word64 repeatVal = 64'h0000230500004305;  // V+I $1,1      | V+I $1,2
  Word64 multiVal  = 64'h0000230500002305;  // V+I $1,1      | V+I $1,1
  Word64 crossVal  = 64'h040010500028c080;  // L(BU,8),VA: right half | left half
  function Word64 idxVal(WordAddr a) = 64'h0000000000001600 + zeroExtend(a);
  // The index address c cycles after 30, wrapping in 16-31.
  function WordAddr istFrom30(Bit#(16) c);
    Bit#(4) lo = truncate(c + 14);
    return 16 + zeroExtend(lo);
  endfunction
  // X1 after V+I $1,1 | V+I $1,2 repeated from half word 256 to pc.
  function Word64 repeatWant(HWordAddr pc);
    Bit#(24) k = zeroExtend(pc) - 256;
    Bit#(24) v = (k >> 1) * 3 + ((k[0] == 1) ? 1 : 0);
    return {v << 5, 40'h0};   // half-word units: an immediate 1 is bit 32
  endfunction
  Reg#(Bit#(32)) t0 <- mkReg(0);
  Reg#(Bit#(32)) straightClk <- mkReg(0);
  Reg#(Bit#(32)) oneLevelClk <- mkReg(0);
  Reg#(Bit#(32)) pulseTotal <- mkReg(0);
  Reg#(Word64) fcS <- mkReg(0);
  Reg#(Word64) vcS <- mkReg(0);
  Reg#(Word64) xsS <- mkReg(0);
  Reg#(Bit#(16)) istC <- mkReg(0);
  Reg#(Bit#(16)) istR <- mkReg(0);
  Reg#(Bit#(8)) i <- mkReg(0);

  function Stmt displayAt(WordAddr a) = seq
    mc.setAddressKeys(a);
    mc.pressDisplay();
    await(!mc.busy());
  endseq;
  function Stmt storeAt(WordAddr a, Word64 v) = seq
    action mc.setAddressKeys(a); mc.setPanelKeys(v); endaction
    await(core.mem.writeReady());
    mc.pressStore();
  endseq;
  function Stmt pulseN(UInt#(2) k) = seq
    mc.pressPulse(k);
    await(!mc.pulsing());
  endseq;
  // p.28's stepping: Single Operation, then 1-pulses until the CPU is in
  // the program halt status again.
  Stmt stepOne = seq
    mc.pressSingleOperation();
    while (!core.haltStatus()) seq
      action mc.pressPulse(1); pulseTotal <= pulseTotal + 1; endaction
      await(!mc.pulsing());
    endseq
  endseq;

  Stmt seq_ = seq
    // 1. no maintenance mode: refused, nothing moves
    mc.setAddressKeys(64);
    mc.pressDisplay();
    check("no_maint_mode_refused", zeroExtend(mc.refusedPresses()), 1);
    check("no_maint_mode_w_unchanged", zeroExtend(mc.regW()), 0);
    mc.setMaintenanceMode(True);

    // 2. p.24's table
    mc.setPanelKeys(keys);
    mc.setPanelKeySetup(SetupUp, SetupUp);
    check("setup_up_up_zeros", mc.panelKeys(), 0);
    mc.setPanelKeySetup(SetupUp, SetupNormal);
    check("setup_up_normal_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupUp, SetupDown);
    check("setup_up_down_or_1010", mc.panelKeys(), keys | 64'hAAAAAAAAAAAAAAAA);
    mc.setPanelKeySetup(SetupNormal, SetupUp);
    check("setup_normal_up_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupNormal, SetupNormal);
    check("setup_normal_normal_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupNormal, SetupDown);
    check("setup_normal_down_or_1010", mc.panelKeys(), keys | 64'hAAAAAAAAAAAAAAAA);
    mc.setPanelKeySetup(SetupDown, SetupUp);
    check("setup_down_up_or_0101", mc.panelKeys(), keys | 64'h5555555555555555);
    mc.setPanelKeySetup(SetupDown, SetupNormal);
    check("setup_down_normal_or_0101", mc.panelKeys(), keys | 64'h5555555555555555);
    mc.setPanelKeySetup(SetupDown, SetupDown);
    check("setup_down_down_ones", mc.panelKeys(), '1);
    mc.setPanelKeySetup(SetupNormal, SetupNormal);

    // 3. store the program, and an index word
    mc.setAddressKeys(64);
    mc.setPanelKeys(w64);
    mc.pressStore();
    mc.setPanelKeys(w65);
    mc.pressConsecutiveStore();
    check("consec_store_w_advanced", zeroExtend(mc.regW()), 65);
    check("store_x_is_panel_keys", mc.regX(), w65);
    mc.setAddressKeys(18);              // index storage, X2
    mc.setPanelKeys(x2v);
    mc.pressStore();

    // 3b. Store into internal storage (word 15, the transit register,
    // Ref. Man. p.34): p.27 "for internal storage ... into the desired
    // register".  The console cannot display it (p.27), so the bench
    // reads it back through the storage interface itself.
    mc.setAddressKeys(15);
    mc.setPanelKeys(64'h0F0E0D0C0B0A0908);
    mc.pressStore();
    core.mem.readWordReq(15);
    action
      let v <- core.mem.readWordResp();
      check("store_internal_transit", v, 64'h0F0E0D0C0B0A0908);
    endaction
    mc.setPanelKeys(x2v);              // X holds the index word again for 4.
    mc.setAddressKeys(18);
    mc.pressStore();

    // 4. display, consecutive display
    mc.setAddressKeys(64);
    mc.pressDisplay();
    await(!mc.busy());
    check("display_1y", mc.reg1Y(), w64);
    check("display_x", mc.regX(), w64);
    check("display_2y_old_x", mc.reg2Y(), x2v);
    check("display_w", zeroExtend(mc.regW()), 64);
    mc.pressConsecutiveDisplay();
    await(!mc.busy());
    check("consec_display_1y", mc.reg1Y(), w65);
    check("consec_display_2y", mc.reg2Y(), w64);
    check("consec_display_w", zeroExtend(mc.regW()), 65);
    mc.setAddressKeys(18);
    mc.pressDisplay();
    await(!mc.busy());
    check("display_index_storage_x2", mc.regX(), x2v);

    // 5. an internal address is not displayed
    mc.setAddressKeys(5);
    mc.pressDisplay();
    check("internal_not_displayed_x", mc.regX(), x2v);
    check("internal_not_displayed_busy", mc.busy() ? 1 : 0, 0);
    check("internal_w_loaded", zeroExtend(mc.regW()), 5);

    // 6. enter instruction
    mc.setPanelKeys(64'h1234000000005678);
    mc.pressEnterInstruction();
    check("enter_instruction_1y", mc.reg1Y(), 64'h1234000000005678);
    check("enter_instruction_x_untouched", mc.regX(), x2v);

    // 7. run it
    core.setPC(128);
    mc.pressStartClock();
    action
      mc.setAddressKeys(200);
      mc.pressStore();                  // refused: the clock is running
    endaction
    check("store_refused_while_running", zeroExtend(mc.refusedPresses()), 2);
    await(core.halted());
    mc.pressStopClock();
    mc.setAddressKeys(120);
    mc.pressDisplay();
    await(!mc.busy());
    // SX stores the whole index word: X1 was zero, LVI set its value to
    // 5.0 (bit address 320 = 0x000140) in the value field, bits 0-23
    // (pocket card).
    check("program_result_displayed", mc.regX(), 64'h0001400000000000);

    // ================================================================
    // THE INSTRUCTION-UNIT CONTROLS (2026-12-05, fidelity_plan.md A12).
    // 8. the stepping program, stored with Store / Consecutive Store.
    mc.pressProgramStart();             // (the trigger is off at reset)
    action mc.setAddressKeys(128); mc.setPanelKeys(sp0); endaction
    mc.pressStore();
    mc.setPanelKeys(sp1);
    mc.pressConsecutiveStore();
    mc.setPanelKeys(sp2);
    mc.pressConsecutiveStore();
    mc.setPanelKeys(sp3);
    mc.pressConsecutiveStore();
    mc.setPanelKeys(sp4);
    mc.pressConsecutiveStore();
    mc.setPanelKeys(sp5);
    mc.pressConsecutiveStore();
    mc.setPanelKeys(sp6);
    mc.pressConsecutiveStore();
    storeAt(160, fpVal);                // FA
    storeAt(161, fpVal);                // FB
    storeAt(163, vaVal);                // VA
    check("stepping_program_stored_refused", zeroExtend(mc.refusedPresses()), 2);

    // 8a. straight: Start Clock, run to the BEW, Stop Clock.  The result
    // words are zeroed first: storage never written reads as Bluesim's
    // 0xAA fill.
    storeAt(162, 0);
    storeAt(164, 0);
    storeAt(165, 0);
    core.setPC(256);
    action mc.pressStartClock(); t0 <= n; endaction
    await(core.halted());
    action mc.pressStopClock(); straightClk <= n - t0; endaction
    displayAt(162);
    fcS <= mc.regX();
    displayAt(164);
    vcS <= mc.regX();
    displayAt(165);
    xsS <= mc.regX();
    check("straight_x1_stored", xsS, 64'h0001400000000000);
    check("straight_pc_at_bew", zeroExtend(core.getPC()), 268);
    $display("INFO straight run: %0d clocks to the BEW; FC 0x%016h, VC 0x%016h", straightClk, fcS, vcS);
    storeAt(162, 0);
    storeAt(164, 0);
    storeAt(165, 0);

    // 8b. Program Halt, then Single Operation + 1 Pulse per p.28, one
    // instruction at a time (p.26).
    mc.pressProgramHalt();
    core.setPC(256);
    stepOne;                            // LVI (I-box, half word)
    check("single_op_1_pc", zeroExtend(core.getPC()), 257);
    check("single_op_1_halt_status", core.haltStatus() ? 1 : 0, 1);
    // p.26: "At the completion of the instruction further pulsing has no
    // effect."
    pulseN(3);
    pulseN(3);
    check("further_pulsing_no_effect_pc", zeroExtend(core.getPC()), 257);
    displayAt(17);
    check("single_op_1_x1", mc.regX(), 64'h0001400000000000);
    stepOne;                            // L(N) (E-box level)
    check("single_op_2_pc", zeroExtend(core.getPC()), 258);
    stepOne;                            // +(N)
    stepOne;                            // ST(N)
    stepOne;                            // BRZ (a guessed branch level)
    check("single_op_5_pc", zeroExtend(core.getPC()), 261);
    stepOne;                            // L(BU,8) (full word, crossing)
    check("single_op_6_pc", zeroExtend(core.getPC()), 263);
    stepOne;                            // ST(BU,8)
    stepOne;                            // B, NEXT (taken)
    check("single_op_8_pc", zeroExtend(core.getPC()), 267);
    stepOne;                            // SX
    stepOne;                            // BEW, $
    pulseN(3);
    check("single_op_10_pc", zeroExtend(core.getPC()), 268);
    displayAt(162);
    check("stepped_fc_as_straight", mc.regX(), fcS);
    displayAt(164);
    check("stepped_vc_as_straight", mc.regX(), vcS);
    displayAt(165);
    check("stepped_x_as_straight", mc.regX(), xsS);
    $display("INFO single-operation run: %0d pulses in all (straight: %0d clocks)", pulseTotal, straightClk);
    storeAt(162, 0);
    storeAt(164, 0);
    storeAt(165, 0);

    // 8c. p.26: "program start is depressed after the clock is stopped.
    // Now, the 1-pulse, 2-pulse and 3-pulse buttons are effective
    // indefinitely."  One single operation, then Program Start, then
    // 3-pulses to the BEW.
    core.setPC(256);
    stepOne;
    mc.pressProgramStart();
    while (!core.halted()) pulseN(3);
    check("program_start_pc_at_bew", zeroExtend(core.getPC()), 268);
    displayAt(162);
    check("program_start_fc_as_straight", mc.regX(), fcS);
    displayAt(165);
    check("program_start_x_as_straight", mc.regX(), xsS);

    // 8d. THE PULSES AGAINST THE STRAIGHT RUN: no trigger, the clock
    // stopped, the whole program by 1-pulses, counted (MEASURED; the header
    // says what it shows).
    storeAt(162, 0);
    storeAt(164, 0);
    storeAt(165, 0);
    core.setPC(256);
    pulseTotal <= 0;
    while (!core.halted()) seq
      action mc.pressPulse(1); pulseTotal <= pulseTotal + 1; endaction
      await(!mc.pulsing());
    endseq
    $display("INFO 1-pulse run: halted after %0d pulses (straight: %0d clocks from the Start Clock press to the await)", pulseTotal, straightClk);
    displayAt(164);
    check("pulsed_vc_as_straight", mc.regX(), vcS);
    displayAt(165);
    check("pulsed_x_as_straight", mc.regX(), xsS);
    check("pulsed_1_count", zeroExtend(pulseTotal), 101);
    // 8e. The same by 3-pulses (C24): a third as many presses (MEASURED).
    storeAt(165, 0);
    core.setPC(256);
    pulseTotal <= 0;
    while (!core.halted()) seq
      action mc.pressPulse(3); pulseTotal <= pulseTotal + 1; endaction
      await(!mc.pulsing());
    endseq
    $display("INFO 3-pulse run: halted after %0d presses", pulseTotal);
    displayAt(165);
    check("pulsed_3_x_as_straight", mc.regX(), xsS);
    check("pulsed_3_presses", zeroExtend(pulseTotal), 35);
    // A pulse press is refused while the clock runs (p.25).
    istR <= mc.refusedPresses();
    mc.pressStartClock();
    mc.pressPulse(1);
    mc.pressStopClock();
    check("pulse_refused_while_running", zeroExtend(mc.refusedPresses()), zeroExtend(istR) + 1);

    // 9. Enter Instruction, executed by Single Operation (p.27-28): two
    // half words into 1Y, the left first; the stored word at the counter
    // (LVI $1,5.0 | L(N),FA) is not executed, and the next word comes from
    // storage again.
    // p.28's sequence exactly: no Program Halt press (8d left it off).
    storeAt(17, x1Mark);
    storeAt(18, 0);
    core.setPC(256);
    mc.setPanelKeys(enterVal);          // LVI $2,7 | V+I $2,9
    mc.pressEnterInstruction();
    stepOne;
    displayAt(18);
    check("entered_left_half_x2", mc.regX(), 64'h0000e00000000000);   // 7 half words
    check("entered_left_half_pc", zeroExtend(core.getPC()), 257);
    stepOne;
    displayAt(18);
    check("entered_right_half_x2", mc.regX(), 64'h0002000000000000);  // 16
    stepOne;                            // +(N),FB from storage word 129
    check("entered_then_storage_pc", zeroExtend(core.getPC()), 259);
    displayAt(17);
    check("entered_stored_word_not_run_x1", mc.regX(), x1Mark);

    // 10. Repeat Instruction (p.23): the panel keys in place of storage's
    // words.  Single Operation "executes the instruction in the panel
    // keys"; Program Start "continually".
    storeAt(17, 0);
    mc.setPanelKeys(repeatVal);         // V+I $1,1 | V+I $1,2
    mc.setRepeatInstruction(True);
    core.setPC(256);
    stepOne;
    displayAt(17);
    check("repeat_single_op_1_x1", mc.regX(), 64'h0000200000000000);  // 1 half word
    stepOne;
    stepOne;                            // word 129 is the panel keys too
    displayAt(17);
    check("repeat_single_op_3_x1", mc.regX(), 64'h0000800000000000);  // 4
    check("repeat_single_op_3_pc", zeroExtend(core.getPC()), 259);
    mc.pressProgramStart();
    action mc.pressStartClock(); t0 <= n; endaction
    await(n - t0 >= 300);
    mc.pressProgramHalt();              // p.25: stop "and allow manual intervention"
    await(core.haltStatus());
    mc.pressStopClock();
    displayAt(17);
    // every half word from 256 to the counter ran: +1 left, +2 right
    check("repeat_continual_x1_matches_pc", mc.regX(), repeatWant(core.getPC()));
    check("repeat_continual_ran_on", (core.getPC() > 276) ? 1 : 0, 1);
    // p.23's cross-over: "the left-half of a full-word instruction may be
    // placed in panel keys 32-63 and the right half in panel keys 0-31".
    mc.setPanelKeys(crossVal);          // L(BU,8),VA split across the word
    core.setPC(257);
    stepOne;
    check("repeat_crossover_full_word_pc", zeroExtend(core.getPC()), 259);
    mc.setRepeatInstruction(False);

    // 11. Multiple Operation F58 (p.23) at the Multi-Op key's 10
    // instructions per second (p.28): held for two periods and a bit, three
    // single operations.
    storeAt(17, 0);
    mc.setPanelKeys(multiVal);          // V+I $1,1 | V+I $1,1
    mc.setRepeatInstruction(True);
    core.setPC(256);
    mc.pressStartClock();
    action mc.setMultipleOperation(True); t0 <= n; endaction
    await(n - t0 >= 2 * 333333 + 1000);
    mc.setMultipleOperation(False);
    await(n - t0 >= 2 * 333333 + 2000);
    await(core.haltStatus());
    mc.pressStopClock();
    displayAt(17);
    check("multi_op_three_in_two_periods", mc.regX(), 64'h0000600000000000);  // 3
    mc.setRepeatInstruction(False);
    mc.pressProgramStart();

    // 12. Disable Lookahead F52-F55 (p.23; bypassed, R23-9732 printed 1-5).
    // Three levels off: the program runs on one, slower, to the same result.
    mc.setDisableLookahead(4'b0111);
    core.setPC(256);
    action mc.pressStartClock(); t0 <= n; endaction
    await(core.halted());
    action mc.pressStopClock(); oneLevelClk <= n - t0; endaction
    displayAt(162);
    check("one_level_fc_as_straight", mc.regX(), fcS);
    displayAt(164);
    check("one_level_vc_as_straight", mc.regX(), vcS);
    $display("INFO one look-ahead level: %0d clocks (four: %0d)", oneLevelClk, straightClk);
    check("one_level_slower", (oneLevelClk > straightClk) ? 1 : 0, 1);
    // All four off: no level can be loaded, so nothing starts (INFERENCE).
    mc.setDisableLookahead(4'b1111);
    core.setPC(256);
    action mc.pressStartClock(); t0 <= n; endaction
    await(n - t0 >= 2000);
    mc.pressStopClock();
    check("all_levels_off_nothing_starts", zeroExtend(core.getPC()), 256);
    mc.setDisableLookahead(0);

    // 13. The index-storage test (p.24, p.27).  Index words 16-31 hold
    // 0x...1600 + their address.
    mc.setAddressKeys(16);
    mc.setPanelKeys(idxVal(16));
    mc.pressStore();
    for (i <= 17; i <= 31; i <= i + 1) seq
      mc.setPanelKeys(idxVal(zeroExtend(i)));
      mc.pressConsecutiveStore();
    endseq
    displayAt(30);                      // W = 30
    mc.setIndexTestRead(True);
    mc.setIndexTestAdvance(True);
    mc.pressStartIndexTest();
    await(mc.indexTestCycles() >= 5);
    mc.setIndexTestRead(False);
    await(!mc.indexTestOn());
    // W advanced by one a cycle from 30, wrapping in 16-31; X holds the
    // last word read.
    istC <= mc.indexTestCycles();
    check("ist_read_advance_w", zeroExtend(mc.regW()), zeroExtend(istFrom30(istC)));
    check("ist_read_advance_x", mc.regX(), idxVal(istFrom30(istC - 1)));
    // after the switch is off, no further cycles
    action t0 <= n; endaction
    await(n - t0 >= 50);
    check("ist_stops_when_switch_off", zeroExtend(mc.indexTestCycles()), zeroExtend(istC));
    // F61 without F63: the same address every cycle.
    displayAt(20);
    mc.setIndexTestAdvance(False);
    mc.setIndexTestRead(True);
    mc.pressStartIndexTest();
    await(mc.indexTestCycles() >= istC + 3);
    mc.setIndexTestRead(False);
    await(!mc.indexTestOn());
    check("ist_no_advance_w", zeroExtend(mc.regW()), 20);
    check("ist_no_advance_x", mc.regX(), idxVal(20));
    // F62 with F63, over more than one wrap: the words are unchanged.
    displayAt(16);
    mc.setIndexTestAdvance(True);
    mc.setIndexTestWrite(True);
    action istC <= mc.indexTestCycles(); mc.pressStartIndexTest(); endaction
    await(mc.indexTestCycles() >= istC + 20);
    mc.setIndexTestWrite(False);
    await(!mc.indexTestOn());
    for (i <= 16; i <= 31; i <= i + 1) seq
      displayAt(zeroExtend(i));
      action
        if (mc.regX() != idxVal(zeroExtend(i))) begin
          $display("FAIL ist_write_cycles_word_%0d = 0x%016h", i, mc.regX());
          fails <= fails + 1;
        end
      endaction
    endseq
    $display("PASS ist_write_cycles_checked (%0d cycles)", mc.indexTestCycles() - istC);
    // A16 needs the CPU stopped (p.27).
    istR <= mc.refusedPresses();
    mc.pressStartClock();
    mc.setIndexTestRead(True);
    mc.pressStartIndexTest();
    mc.pressStopClock();
    mc.setIndexTestRead(False);
    check("ist_refused_while_running", zeroExtend(mc.refusedPresses()), zeroExtend(istR) + 1);

    action
      if (fails == 0) $display("ALL TESTS PASSED");
      else $display("%0d TEST(S) FAILED", fails);
      $finish(0);
    endaction
  endseq;

  mkAutoFSM(seq_);

  rule watchdog;
    n <= n + 1;
    if (n == 3000000) begin
      $display("FAIL watchdog: the sequence did not finish");
      $finish(1);
    end
  endrule
endmodule

endpackage
