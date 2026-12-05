# The 7030's two consoles: what the pages specify, what the model has

Owner's goal, 2026-11-30: block-level accuracy in the Bluespec, with the
FORTRAN and the console workflows. This file is the console half's
inventory. Every row is cited by printed page and PDF page; the "model"
column says what `bsv/` does today (updated with each milestone).

Labels used below: **BUILT** (in the model, with the deck or bench that
proves it), **NOT BUILT** (with the reason), **OURS** (a testbench input
standing for a human: a scripted operator, never machine behaviour),
**INFERENCE** (a reading the pages allow but do not state).

Sources:

- **Reference Manual 22-6530-2** (`docs/22-6530-2_7030RefMan.pdf`, no text
  layer; **PDF = printed + 3**). The 7152 Operator's Console is printed
  pp.149-156 = PDF 152-159, read first-hand at 130 dpi on 2026-11-30, every
  page. (The task brief called this "C22-6531"; C22-6531 is the 70-page
  STRAP/simulator manual. The console is in 22-6530-2.)
- **R23-9713, 7101 Maintenance Console, CE Manual of Instruction, 1961**
  (`docs/R23-9713_7101_Maint_Console_1961.pdf`, 49 pp, no text layer;
  **PDF = printed + 0**, printed numbers on pp.5, 7, 10, 14, 16, 19, 23-29,
  32-48). All 49 pages were read at 120 dpi by a reading agent whose
  page-by-page inventory is the index for §2. The pages this file builds
  from or quotes, **pp.19, 23, 24, 25, 26, 27, 28**, were re-read first-hand
  at 170 dpi; quotations from other pages are from that inventory and are
  marked *(index)*.
- MCP listing `docs/MCP_Mar63_001-249.pdf` (+7), printed pp.22-23, and
  `C22-6678-1` (+0) printed p.29, for how MCP uses the operator's console.

---

## 1. The IBM 7152 Operator's Console + 7623 Console Control

An exchange unit (Ref. Man. printed p.149 = PDF 152): "the console is
treated as an input-output device which is connected to the computer via
the exchange. Thus, all functions on the console are fully under stored
program control. More than one console may be attached." The model puts
one at channel 35 (`StretchIO.bsv` `chanConsole`; the reason it is 35 is
MCP's channel hunt, see that file).

"The console has a byte weight of zero and a word weight of 3" (printed
p.150 = PDF 153). "Facilities needed for maintenance of the computer are
provided separately and are not part of the operator's console" -- that is
§2's 7101.

### 1.1 The three input words and the three output words (Figure 48, printed p.155 = PDF 158; Format, printed p.156 = PDF 159)

| Word | READ (input) | WRITE (output) | Source |
|---|---|---|---|
| 1 | the 64 **binary key-lights** (bits 0-31 upper row, 32-63 lower row) | the 64 binary key-lights | p.151 "Binary Keys and Key-Lights" |
| 2 | the 16 **numerical switch** columns, 4 bits each, leftmost column bits 0-3 | the 16-position **numerical display** | p.151 "Numerical Switches", "Numerical Display" |
| 3 | bytes 0-3: the 32 **binary switches** (or pluggable entries); bytes 4, 5, 6: the left, centre, right **digital potentiometers**, leftmost bit of each byte zero; byte 7: **FF with the keyboard enabled, FE (END code) disabled** | bytes 0-3: the 32 **binary lights** and pluggable exits; bytes 4-7 "NOT DISPLAYED" | p.152, Fig. 48 p.155, p.156 "Format" |
| 4 on | keyboard characters (only with the keyboard enabled) | console printer (typewriter) | p.154, p.155 |

Quotations behind the table:

- Key-lights, p.151: "The bits corresponding to the states of the 64 binary
  key-lights make up the first input word when a READ instruction is issued
  and the first output word when a WRITE instruction is issued." The key
  "has a toggle action with a center neutral position and two extreme
  latching positions ... When latched in either position, it holds the light
  on or off so that it cannot be changed by the computer. When the key is in
  the neutral position, the corresponding light can be set on or off by a
  WRITE instruction."
- Numerical switches, p.151: "When a READ instruction is issued, the setting
  of the 16 numerical switches makes up the 64 bits of the second input
  word, from left to right, the four bits of the leftmost column occupying
  bit positions 0 through 3." Digits 0-9 are 0000-1001; "When no digit key
  is depressed, the output for the column is encoded 1111."
- Binary switches, p.152: "the settings of the binary switches make up the
  first four bytes of the third input word, from left to right"; latching
  only, no neutral.
- Digital potentiometers, p.152: three 128-position rotary switches; "the
  settings of the digital potentiometers constitute the rightmost seven bits
  of the fifth, sixth, and seventh bytes of the third input word. The
  leftmost bit in each byte is zero."
- Unused byte, p.156: "For the unused byte, the console provides all ones
  when the keyboard is enabled and the end code, bits 1111 1110 when it is
  disabled."
- Numerical display, p.151: "the contents of the second output word are
  displayed in the numerical display, from left to right, starting with bits
  0 through 3 for the leftmost digit." Codes (p.152 table): 0000-1001 digits,
  1010 decimal point, 1011 minus, 1100-1111 blank.
- Binary lights, p.152: "the contents of the first four bytes of the third
  output word are displayed in the binary lights ... The lights remain on
  until turned off by another WRITE instruction."
- p.156: "At the start of every WRITE operation, all the display positions
  and lights are turned off. Consequently, if a WRITE has fewer than three
  words, the display positions and lights corresponding to words not written
  remain turned off." "The second half of the third word is ignored."
- p.156: "All bit combinations can be used freely in the first three words
  of an output message"; function codes and forbidden characters are
  examined "only when it is directed to the console printer".

**Which word the numerical switches scan into is settled by p.151 ("the
second input word"), and MCP's own code agrees bit for bit.** MCP printed
p.23 line 49 is `LCV(DU,8),XLRIN+1.24,46 -CONVERT CHANNEL NUMBER`: eight
decimal bits from word 2 bit 24, which is columns 7 and 8 (bits 24-27,
28-31) -- C22-6678-1 printed p.29's "columns 7 and 8 the channel number".
Line 53 `BB,XLRIN+1.60,XIO5 -YES* IF ENTIRE CHANNEL DOWN` tests the top bit
of column 16 and line 55 `L(BU,3),XLRIN+1.61 -ENTER UNIT NUMBER` takes its
low three bits: **a column with no digit pressed reads 1111 (p.151), so an
operator who leaves column 16 blank sets bit 60 and tells MCP the whole
channel is down**, while a digit 0-7 names one unit. Two documents that do
not cite each other.

### 1.2 Keys (printed p.150 = PDF 153 unless noted)

| Key | What the page says | Model |
|---|---|---|
| Power On / Power Off | "These keys are standard." | NOT BUILT: no power model |
| Signal | "when the unit is ready generates a channel-signal and disables the keyboard ... inoperative when the unit is in the not-ready status." p.149: "A READ operation following depression of the signal key is terminated by the console when the words of switch inputs have been read." | BUILT 2026-11-30: `operatorConsoleKey(ConKeySignal)`, CS and keyboard disabled, wait light on (decks/console_keyboard.strap) |
| Ready | "puts the unit in the ready status ... same function as the start key on standard units, except that it does not automatically generate a channel-signal indication." | NOT BUILT: console is always ready |
| Not Ready | "the same as the stop key on standard units ... If the console is reading or writing at the time ... the operation is interrupted, but no interrupt indication is sent ... resumed again when the unit returns to the ready status." | NOT BUILT |
| Enter | "*enables* the keyboard and generates a channel-signal indication. If the keyboard has been enabled, it becomes *active* when the subsequent READ operation has completed reading of the three words from the console switches." "enables the keyboard and generates a channel-signal regardless of any reading or writing currently taking place ... ineffective when the console is in the not-ready status."  | BUILT 2026-11-30: `operatorConsoleKey(ConKeyEnter)`, CS, keyboard enabled, active after the READ's three switch words (decks/console_keyboard.strap) |
| End | "when the keyboard is active (the enter light is on) enters the END function code, locks and disables the keyboard, and turns off the enter light. In the single-block mode this causes the operation to be terminated with an end-of-operation indication, while in the multiple-block mode subsequent reading is limited to repeated scanning of the console switches. Depression of the key at any other time disables the keyboard if it previously has been enabled, but does not send the end function code or any other signal." | BUILT 2026-11-30 for the single-block mode (FE closes the word, zero fill, EOP); the multiple-block mode is NOT BUILT (no control word bit for it in the model) |
| Erase | "when the keyboard is active enters an ERASE function code, terminates the READ operation with an end-exception indication, locks and disables the keyboard, and turns off the enter light. During writing on the console printer, the key immediately terminates the WRITE operation with an end-exception indication. In both cases the end-exception is accompanied by end-of-operation unless the multiple block flag in the control word is on." Inoperative otherwise. | BUILT 2026-11-30 for READ (F7, EE+EOP, single-block); ERASE during a WRITE is NOT BUILT (the console WRITE is instant in the model) |
| Ribbon Shift | modifies the character code (three high-order bits, character-dependent; Figure 47, printed p.154) so it prints in the ribbon-shift colour | NOT BUILT: character codes are OURS-typed bytes; the RS table is not transcribed |
| Initial Program Load, Emergency Power Off | p.149: "mounted at the central console ... not an integral part of every console" | IPL is `StretchCore.iplStart` (Ref. Man. p.126), a bench call |

### 1.3 Lights (printed p.150)

| Light | Page | Model |
|---|---|---|
| Power On, Ready, Check, Reserved | "These lights are standard." Check and Reserved are set by CONTROL 116 / 016 / 017 (§1.4) | Check and Reserved BUILT 2026-11-30 (`consoleCheckLight`, `consoleReservedLight`, decks/console_write_lights.strap); Power On and Ready NOT BUILT (always on) |
| Enter | "indicates that the keyboard is active. The light goes off when the keyboard becomes inactive." | BUILT 2026-11-30 (`consoleEnterLight`) |
| Wait | "goes on when the signal or enter key is depressed and is turned off by completion of the first three words of a READ operation ... An audible click is generated each time the wait light is turned off." p.152: a 34th output jack "parallels the wait light". | BUILT 2026-11-30 (`consoleWaitLight`); the click and the jack NOT BUILT |
| Running, Inactive | p.149: the central console "will contain two lights reflecting the status of the system: a RUNNING and an INACTIVE light" | NOT BUILT |

### 1.4 CONTROL codes (printed p.150-151)

016 Reserved Light Off, 017 Reserved Light On, 116 Check Light On ("These
functions are standard"), 177 Sound Gong. p.151: "The end-of-operation
indication signalling the completion of the SOUND GONG control operation is
given immediately upon the initiation of the operation, even though the
striking of the gong takes place some time later. The unit is subsequently
available for another instruction. If a number of SOUND GONG control
instructions are given so that the next instruction follows immediately
after the end of operation because of the preceding one, the gong sounds at
its maximum rate of approximately once per second." p.152: a 33rd output
jack "furnishes a momentary current whenever the gong is sounded".

Model: `StretchExecute.bsv`'s console CONTROL arm accepts all four (EOP
immediately) and program-checks any other code; MCP's console hunt depends
on that (MCP printed p.5 lines 45-51). Since 2026-11-30 the reserved and
check lights and a gong-stroke count are kept (`consoleControl`,
decks/console_write_lights.strap); the once-per-second gong rate and the
jack are NOT BUILT.

### 1.5 READ (printed pp.150, 153-154)

- Keyboard not enabled: "A READ instruction received by the console with
  the keyboard not enabled is automatically terminated when the three words
  scanned from the switches have been sent to the exchange" (p.150). p.154:
  "the block length is limited by the console to three words, and in the
  single-block mode the operation is automatically terminated ... When the
  multiple mode of reading is specified, the operation is repeated until the
  count in the control word is exhausted. As before, only the console
  switches are sensed and each block is limited to three words."
- Keyboard enabled (Enter pressed): "The subsequent READ instruction, after
  scanning the three words from the console switches, then makes the
  keyboard active so that a message can be keyed ... a console block may be
  of any length; the length is not defined by the unit. To indicate the end
  of the message, the operator normally presses the end key. In the single
  mode this terminates the READ operation, disabling the keyboard" (p.154).
  "Whenever a character or a keyboard function key is depressed, the
  corresponding 8-bit code is sent to the exchange and from there to core
  storage." "Both the end and erase keys generate a corresponding function
  code to be sent to the exchange before terminating the operation."
- "The keyboard is disabled by the termination of the subsequent READ
  operation or by the completion of the first block of such operation if the
  multiple mode is used. If no data transfer follows the enabling, the
  keyboard is disabled by the next depression of the signal or end key"
  (p.154).
- Function codes (p.151 table): 1111 0111 Erase (decoded Blank on writing),
  1111 1011 Tabulate, 1111 1100 Backspace, 1111 1101 Carriage Return,
  1111 1110 End.
- A partial last word: exchange rule, printed p.109: "on reading, the
  missing bytes of the last word are filled with zeros."

Model: the switch READ is built (2026-10-22): `switchImg`, three words,
scanned not consumed, `DevConsole` arm in `StretchCore.rl_io`. A READ asking
for more than three words ends on the End Exception arm (the model's choice,
recorded in `rl_io`; the page says "automatically terminated" and gives no
status). Word 3's byte 7 and the potentiometer bytes' zero bits are NOT
composed by the device (the bench's word is returned as set). Keyboard NOT
BUILT.

### 1.6 WRITE (printed pp.155-156)

"The first three words of the output message addressed to the console are
interpreted by the binary lights and the numerical display. The remainder
of the message, regardless of its length, is always used to actuate the
console printer mechanism." The three control functions carriage return,
backspace, tabulate act on the printer; "The keyboard is locked while
printing under computer control is in progress." Line length "83
characters" maximum, set by margin controls; no indication of line end is
given. **"In the single-block mode the end code causes the WRITE operation
to be terminated with an end-of-operation regardless of whether or not the
word count has reached zero."** In multiple-block mode a new WRITE starts
with the next full word, its first three words again going to the lights.
"the end code itself does not cause any printing or spacing. If the erase
code is sent from the computer during writing, it is decoded as blank."
Figure 49 (p.156): the redundant character codes and what they print.

Model: every word of a WRITE goes to the testbench's paper record
(`consoleImg`, `CONSOLE_TYPED`), including the first three; position
persists across WRITEs (`consolePos`). No lights or display; no END-code
termination.

**The END code on WRITE is the one specified behaviour that would move
existing pins.** MCP's error routine (printed p.5 line 52 through
`X MS CW1`, printed p.8 line 34: `CW,X ZEROS,3` chained to the ten-word
`X MSG CW`) writes three zero words -- the lights and display, turned off
-- and then a ten-word message whose sixth word carries FE: the baseline
suite log (`a10c.log` lines 701-710, the PAST T MOVE run) shows
`2d333500fe000000` followed by four more typed words. On the machine the
WRITE stops at the FE; in the model it moves four more words. See §3.

### 1.7 Other inputs and outputs (printed p.152)

32 pluggable entry positions (a plug replaces the binary switch: open = 0,
closed = 1); a 33rd entry jack "causes a channel signal to be sent to the
computer whenever a connection is made between its terminals" (does not
disable the signal key). 32 pluggable exit positions paralleling the binary
lights; a 33rd exit pulses with the gong, a 34th parallels the wait light.
Model: NOT BUILT as separate inputs; a pluggable entry is the same bit as
its binary switch, so a bench setting word 3 covers it.

### 1.8 Keyboard and printer mechanism (printed pp.153-154)

44 character keys and shift; 175 distinct codes with shift and ribbon
shift; bit 0 of a non-ribbon-shift code is 0, bit 7 is case shift; 89-code
set "shown in the Appendix" (the IQS set MCP uses, `strap/charsets.py`).
Repeat action on space bar, carriage return (line feed only), backspace.
"All of the keys, including the character keys, are locked whenever the
console is in the ready status but the keyboard is not active." No typing
rate and no printer character rate are given on these pages. Model: NOT
BUILT (the keyboard is a scripted byte source when built; its pacing is
OURS).

### 1.9 How MCP uses the console (the workflow to drive)

- IPL options, C22-6678-1 printed p.29: time in binary keys 0-23, date in
  32-55; key 28 Suppress Messages, 29 I/O Status Report, 30 Rejected Job
  Count Report, 31 Abnormal MCP Mode Report.
- MCP printed p.22 line 5, `XIO RD(SEOP),0.0($15),X DCW 2` with
  `X DCW 2 = CW,X LR IN,3,0`: "GET IPL OPTIONS", three words.
- MCP printed p.23 lines 30-56, the I/O STATUS REPORT loop, taken when key
  29 is latched: `W(SEOP)` a request message; `CCW` and spin on CS
  (`BZB,XIPLBS+.23,XIOA`, line 39) -- the operator sets the numerical
  switches and presses ENTER (or SIGNAL); `REL(SEOP)` "CLEAR CS STATUS BIT"
  (line 40); `RD(SEOP),0.0($15),XDCW2` "GET CHANNEL AND UNIT NOT AVAILABLE"
  (line 44); `BZB,XLRIN+.29,X20B` "IF DONE OUT" (line 48) -- the operator
  ends the loop by unlatching key 29 before the last ENTER; otherwise
  columns 7-8 name the channel and column 16 the unit or (blank) the whole
  channel (lines 49-56).

Model: the boot bench (`tests/gen_mcp_boot_tb.py`) runs the all-zero
options case (MCP's "NO TIME ENTERED", printed p.22 line 12) with markers
in words 2 and 3. Since 2026-11-30 `tests/run_mcp_ipl_options_test.sh`
drives nonzero options: time 10:30:00 and date 11/30/63 in the keys, key 29,
numerical switches channel 34 unit 3; the operator (OURS) answers the
request by unlatching key 29 and pressing ENTER. MCP marks the unit not
available and, since the P1 deck needs it, stops with "IO ASSIGNMENTS CAN
NOT BE MADE" (printed p.27 lines 12-13). Option keys 28, 30 and 31 are not
exercised. TRACED 2026-12-05 (page images, MCP_Mar63_001-249 PDF 37 and
40): key 30 is tested at printed p.30 line 6, location 001554.00,
`BZB,X LR IN+.30,X MODE 1 - IF JOBS ARE TO BE REJECTED` (the "MCP IPL
REJECT REPORT", which then reads the count from numerical-switch columns
10-11, `X LR IN+1.36`/`+1.40`, lines 7-13); key 31 at p.30 line 19,
001564.00, `X MODE1 BZB,X LR IN+.31,X 32 - IF NON-INSTALLATION MCP MODE`
(the "MCP MODE REPORT", which writes "SPECIFY MCP OPERATING MODE",
lines 27-34); key 28 at printed p.33 line 53, 001712.40,
`BB,X LR IN+.28,X 37 8 - BRANCH IF SUPPRESS MESSAGES`. All three come after
p.27's stop in listing order; whether control reaches them in this
bench's run was not run, and the reject and mode reports need operator
answers (OURS) this bench does not script. Not built: a bench for them. The date/time acceptance check
(no "DATE/TIME INVALID") is proven: with month 13 in the keys
(`MCP_OPT_DATE=133063`, OURS) MCP types "DATE/TIME INVALID RETRY VIA COMD,
CLOCK" (printed p.24 line 32) and that check alone fails.

---

## 2. The IBM 7101 CPU Maintenance Console (R23-9713)

What it is, p.5: the console "enables detection of CPU malfunctions in
minimum time. It provides visual indications for monitoring control lines
and following data flow. Switches and keys on the console allow the
operator to simulate automatic operation manually. These operations can be
simulated at machine speeds or, in most cases, at a single step rate."
*(index)* p.14: "the console uses only non-logic circuits, such as
indicator drivers, lights, and switches" -- every lamp is a copy of a CPU
trigger; nothing latches in the console. p.16: the detailed sequences of
the manual controls are in R23-9698/R23-9699 (Instruction Unit), which this
project does not hold.

Panel 3's manual controls: two switch types, p.16 *(index)*:
"telephone-type" level switches (a steady level) and "pulse-type" switches
("a single pulse of short duration that initiates a series of computer
operations"; one pulse per press, 0.750 µs).

### 2.1 Data entry (printed p.19, first-hand; p.24, first-hand)

| Control | What the page says | Model |
|---|---|---|
| Panel keys D29-D60, B29-B60 (64) | p.19: "64 telephone-type switches ... a zero when in the normal (straight out) position and a one when in the down position. The panel key set-up switches (F65 and F66) override panel switches in the zero position." "used as the data input when storing into core storage, as an instruction source for enter instruction operations, and as a data source for storage address 4 when in the test mode." | BUILT 2026-11-30: `setPanelKeys` (StretchMaintConsole.bsv) |
| Panel Key Set-up 10 / 01 (F65, F66), three positions each | p.24's table: up/up zeros; down/down ones; 10 down (01 up or normal): OR with 1010...; 01 down (10 up or normal): OR with 0101...; every other combination "No effect." Pattern origin: "starting with the panel key zero, the information is 1010....etc." | BUILT 2026-11-30: `setPanelKeySetup`, all nine rows checked |
| Address keys F31-F48 (18) | p.19: "used to enter the address into the CPU during manual display and store operations. The outputs of these switches are gated into register W" | BUILT 2026-11-30: `setAddressKeys`, into W |
| Maintenance Mode F49 | p.19: "supplies voltage to the pulse switches ... enables the panel key gating controls in the storage bus control for manual operations, the program controlled references to storage address 04, and the error injection circuits. This switch disables the boundary compare circuits." | BUILT 2026-11-30: no pulse switch acts with it off (checked) |

### 2.2 Display and store (printed p.27, first-hand)

| Control | What the page says | Model |
|---|---|---|
| Display A18 | address keys "to the storage bus addressing controls via register W"; the word into register 1Y "with its ECC bits", through the I checker into register X "corrected ... with the instruction unit parity"; "The previous contents of register X have entered register 2Y." "Index storage words are displayed in a similar manner, but internal storage addresses are not displayed since they have individual indicators on the console panel." | BUILT 2026-11-30: 1Y, X, 2Y = old X, W (checked); 1Y's ECC bits NOT BUILT |
| Consecutive Display A20 | as Display, but "the contents of register W is increased by 1"; "the contents of register X is gated into register 2Y before the new word is received" | BUILT 2026-11-30 (checked) |
| Store A22 | address from the address keys; "The contents of the panel switches ... are gated to the storage-out bus, into register 1Y, through the I checker, and into register X"; then to index storage, or "through the I checker to a level of lookahead with ECC bits" and stored, or for internal storage "from the lookahead level to the transfer-out bus and, with VFL parity, into the desired register" | BUILT 2026-11-30 through the storage interface's writeWord (external, index and internal storage checked) |
| Consecutive Store A24 | "the same as store except that the address ... is obtained by increasing the contents of register W [and] by 1" | BUILT 2026-11-30 (checked) |
| Enter Instruction A26 | "The contents of the panel switches are set into register 1Y with instruction unit parity. No other action is produced by this switch. The instruction may be executed by depressing the single operation start switch ... The left half of register 1Y is operated upon first." | BUILT 2026-11-30: into 1Y only (checked). Executed by Single Operation BUILT 2026-12-05: `core.enterInstruction`, the I-box's 1Y for the counter's word (INFERENCE: which address is not on the page), left half first; the next word comes from storage (checked) |

No timing is given for any of them.

### 2.3 Clock, start/stop, stepping (printed pp.25-26, 28, first-hand)

| Control | What the page says | Model |
|---|---|---|
| Start Clock D20 | "allows controlled clock pulses to be distributed to the CPU." | the core's run latch, `StretchCore.start` (bench) |
| Stop Clock D22 | "stops distribution of the controlled clock pulses." | `StretchCore.stop` (bench) |
| Program Start D24 | "allows the CPU to resume high-speed operation, by resetting the program halt trigger." | BUILT 2026-12-05: `pressProgramStart`, `core.programHalt(False)` |
| Program Halt D26 | "turns on the program halt trigger that suppresses lookahead loading, allowing the instruction unit to fill up and wait for lookahead. Normally, it is depressed in order to stop the program in arithmetic mode and allow manual intervention. Upon entry into arithmetic mode, the first arithmetic instruction will be executed, after which the CPU will stop in arithmetic mode in the normal program halt status." | BUILT 2026-12-05: `pressProgramHalt`, the core's program halt trigger: rl_prepare starts no instruction, what has started finishes; `core.haltStatus()` is "the normal program halt status" (nothing in flight). "Arithmetic mode" is not modelled (the model has no mode separate from running) |
| AXXB Mode C18 | with the clock stopped, "controlled pulses to be distributed at one-third their normal frequency. This mode is terminated upon depression of clock stop." | NOT BUILT: the model's clock is a count, with no frequency for a third of it to change |
| 1 / 2 / 3 Pulse C20 / C22 / C24 | "a single controlled clock pulse either A or B, depending upon the status of the clock"; two (A-B or B-A); three (A-B-A or B-A-B). "The clock must be stopped before this control is effective." | BUILT 2026-12-05: `pressPulse(n)`, the run latch up for exactly n clocks, one clock being one A-or-B pulse (`clock_unit.md`); refused while the clock runs. The A/B phase is not modelled. MEASURED: NOT CLOCK-EXACT against a straight run (§3) |
| Single Operation B26 | "Each depression of this switch allows one instruction to be executed. This is accomplished by allowing only one level of lookahead to be filled as a result of switch operation. Thus, the instruction unit remains full and the arithmetic units execute each instruction as it is loaded into lookahead from the instruction unit." Stepping procedure: stop clock, single operation, then 1/2/3 pulse; "At the completion of the instruction further pulsing has no effect." With program start after the clock is stopped, "the 1-pulse, 2-pulse and 3-pulse buttons are effective indefinitely. At any time upon depression of start clock, high-speed operation is resumed." | BUILT 2026-12-05: `pressSingleOperation`, `core.singleOperation`: one instruction past the trigger (one, not one level: an I-box instruction's owed levels load too, INFERENCE). p.28's procedure stepped over ten instructions (I-box, FP, a guessed branch, a crossing full word, a taken branch); further pulsing has no effect; Program Start then pulses run on (checked). Single Operation turns the trigger on and lets one instruction past it (INFERENCE: p.28's sequence presses no Program Halt, and p.26's "further pulsing has no effect" needs the machine to stop again); the Enter Instruction bench section follows p.28's five steps exactly |
| Multi-Op key | p.28: "When the Multi-Op key on the CPU maintenance console is held down, it causes instructions to single step at a rate of 10 instructions per second." (No location given; p.23's Multiple Operation F58 is presumably it.) | BUILT 2026-12-05 as F58 at that rate: 333,333 clocks of 0.3 µs a step, counted in the console's own clock |
| Multiple Operation F58 | p.23: "the same effect as repeated depressions of the single operation switch ... repeated continually whenever this switch is in the down position" | BUILT 2026-12-05: `setMultipleOperation`, a single operation at the switch going down and every 0.1 s after; three in two periods (checked) |
| Repeat Instruction F56 | p.23: "gate the contents of the panel keys into registers 1Y and 2Y alternately; it does not initiate any operation. With this switch down, depressing of the program start key causes the CPU to continually execute the contents of the panel keys instead of instructions from storage; depressing of single operation executes the instruction in the panel keys." Full word, two half words, or a boundary cross-over (left half in keys 32-63, right half in 0-31); a branch target "should be between 64 and 2047; this will allow continuous panel key fetching." | BUILT 2026-12-05: `setRepeatInstruction`, `core.panelWord`: every word the instruction buffers deliver is the panel keys' output (the fetch still runs; its word is replaced). Single operation executes it, Program Start repeats it (checked: X1 against the counter), and p.23's cross-over decodes as one full word (checked). The 64-2047 range is stated but not explained by the page; the model substitutes at any address |

### 2.4 Resets and IPL (printed pp.25-26, first-hand)

| Control | What the page says | Model |
|---|---|---|
| Master Reset D14 | "a control reset and an error reset to all units of the CPU and to the storage bus." | NOT BUILT |
| Error Trigger Reset D16 | "an error reset to the bus error latches and the local error triggers throughout the CPU." | NOT BUILT |
| Computer Reset D18 | "a reset to the CPU and the lookahead request trigger in the storage bus. During this reset, clock pulses are not distributed to the CPU." | NOT BUILT |
| Initial Program Load A14 | the 7152's, the exchange maintenance console's and this one "all produce the same results": the instruction in execution terminated, nothing restored; interruption system temporarily disabled; all I/O terminated; all exchange control words reset to zero; "The exchange is set to interpret the next channel signal in a special way"; "The contents of the instruction counter buffer are transferred to the instruction counter register if the depression of IPC occurs in arithmetic mode." (Handwritten pencil notes on this page are illegible.) | `StretchCore.iplStart` (Ref. Man. p.126) |
| Pulsed Mode Computer Reset F69 / Master Reset F70 | p.24-25: a reset "approximately every millisecond. After the reset, the clock is started, an enter instruction operation is performed, and a program start is initiated." | NOT BUILT |

### 2.5 Feature inhibits and error stops (printed pp.23-24, first-hand)

| Control | What the page says | Model |
|---|---|---|
| Disable Time Clock Advance F50 | "suppresses time clock advance when in the down position." | NOT BUILT |
| Disable Interrupt F51 | "prevents all interrupts that normally result from action of the indicator register, including those from forced enable in execute instructions." | NOT BUILT |
| Disable Lookahead 1-4 F52-F55 | "Each of these switches suppresses the operation of its respective level of lookahead." R23-9732 printed 1-5 (PDF 276) step 7, timing the MEM SEL LA pulses with a Load in both panel-key half words, Master Reset, Start Clock, Start Program: "bypass other lookahead levels by means of LA disable switches" | BUILT 2026-12-05: `setDisableLookahead`, `core.disableLookahead`: a disabled level is bypassed and the machine runs on the others, a capacity (`laCap`; which physical level is not visible in the model, INFERENCE). One level: same results, 129 clocks against 111 (checked slower); all four: nothing starts (INFERENCE) |
| Time Clock Test F57 | "allows the time clock to run as in normal operation while the CPU is stopped." | NOT BUILT |
| Inhibit Scan F59, Error Stop F60 | the four-row table on p.23 (scan / clock stop on a detected error) | NOT BUILT |
| Scan Test F67, Ring Reset B14, Ring Step B16, Scan B18 | the indicator scanner (detail in R23-9711, not held) | NOT BUILT |
| Error Injection On B20 / Off B22 | p.26: "turns on [off] bit 58 in the upper-boundary register"; p.38 *(index)*: bits 0-8 of word 3 select which check bits are inverted | NOT BUILT |

### 2.6 The index-storage test (printed p.24, p.27, first-hand)

- F61 Read: "successive read cycles from the index storage. The information
  read out is checked by the I checker, and an error trigger is turned on
  when an error is detected. The test operation is initiated by the start
  index storage test key and is conditioned by maintenance mode."
- F62 Write: "successive read and write cycles from index storage.
  Information that is read is checked for error."
- F63 Address Advance: "the index storage address to be advanced by one
  during each cycle of the index storage test."
- F64 Error Stop: "terminates the index storage test operation when an
  error is detected. The test continues when the error trigger is reset and
  the start index storage test switch is depressed."
- A16 Start Index Storage Test: "When the CPU is stopped, this switch
  initiates a series of index storage read or read-and-write cycles ... The
  test cycles are terminated by turning off the level switch at F61 or F62
  or by a stop-on-error condition."

Not specified: the starting address (presumably register W, not said), the
write data, the cycle count or rate, where the error shows.

Model: BUILT 2026-12-05 in `StretchMaintConsole.bsv` (the storage
interface, as Display), with each unspecified point an INFERENCE: the
first address is W made an index address (16 + its low four bits; p.27
has W feed "the index address bus"), F63 advances it within the 16 index
words, wrapping; the word read goes to 1Y and X as in Display; F62's write
puts back the word just read; one cycle when the last is done. Checked:
F61 with F63 from 30 (wraps to 16), F61 alone (W stays), F62 with F63
over a wrap (every word unchanged), the test stops when the switch goes
off, A16 refused while the clock runs. F64 (Error Stop) is held but NOT
BUILT in effect: the model's index storage has no check bits, so the I
checker never finds an error to stop on.

### 2.7 Indicators, format rollers, power and marginal check (*(index)*)

Panels 1 and 2 carry lamp regions for the PAU, SAU, arithmetic checker,
look-ahead, instruction unit, I checker, storage bus and clock (pp.7, 9);
**no individual lamp is named anywhere in the manual**. Panel 3 shows
registers 1Y and 2Y (0-31, 32-63) with two format rollers between them
(pp.10-11, 29-31: bits 24-27 = 1000 marks a full-word instruction's left
half). Power sequencing (p.33: five-second blower groups, crank-up
autotransformer, index-storage supply dropped first, about four seconds
before the logic supplies), marginal check of +6 V and -12 V per frame
(p.35), blown-fuse lights, the voltmeter. Model: NOT BUILT; there is no
electrical model, and a lamp is a view of a register the model has or
lacks, not a control.

---

## 3. Built, not built, and why

(Updated as each milestone lands; see the git log for the commits.)

**Operator's console, BUILT 2026-11-30** (`bsv/StretchIO.bsv`'s console
state, its single writer `commitConsole`; `rl_io`'s DevConsole arm in
`bsv/StretchCore.bsv`):
- the composed word 3: the potentiometers' leading zero bits and the
  FF/FE keyboard byte (p.152, p.156);
- the latched/neutral key-lights: a neutral key's light is what WRITE
  last set (p.151), set per key by the bench (`CNEUTRAL=`);
- ENTER enables the keyboard and gives CS; SIGNAL gives CS and disables
  it; the keyboard is active after the next READ's three switch words;
- the keyboard READ after the switch words, one typed code per clock
  (the 10 characters/second of p.154 is NOT modelled); END closes the
  word with zero fill (p.109) and EOP, ERASE with EE+EOP, single-block;
- the wait and enter lights;
- WRITE words 1-3 to the key-lights, the numerical display and the
  binary lights, all turned off at the start of each WRITE (p.155);
  words 4 on still go to the paper record, which keeps every word
  received, display words included, so the indexed MCP console checks
  do not move;
- CONTROL 016/017/116/177: the reserved and check lights, a gong-stroke
  count.
Decks: `decks/console_write_lights.strap` and
`decks/console_keyboard.strap`. Operator actions are bench inputs
(`CON=`, `CSW=`), labelled OURS.

**MCP's IPL with options set** (§1.9): `tests/run_mcp_ipl_options_test.sh`
(the `McpIplOptionsTb` branch of `tests/gen_mcp_boot_tb.py`) runs the P1
deck's machine with the time and date keys, key 29 and nonzero numerical
switches set before IPL, and answers "MAKE YOUR IO STATUS REPORT IF ANY"
by unlatching key 29 and pressing ENTER.

**The MCP boot bench's word-2 marker.** `gen_mcp_boot_tb.py` sets
numerical switch word 1 to 0x5A5A..., which has 1010 digits no switch
can make (a column reads 0-9 or 1111). It is kept: that path of MCP
does not read it, and it marks the word in the dump. Its word 3 check
is now the composed 0xA5A5A5A5252525FE.

**Not to be built without a decision: END on WRITE (§1.6).** It is
specified (p.155) and MCP's error message depends on it to stop printing,
but it changes the word count of at least the PAST T MOVE run's console
WRITE, so it would move that run's `HALTREPORT_ALL` memreads (and possibly
cycles) -- a timing change, which this task was asked not to make.

**Operator's console, NOT BUILT:** Ready/Not Ready (the console is always
ready), the multiple-block mode (no control word bit for it), ERASE
during a WRITE, the 10 characters/second keyboard and printer timing,
ribbon shift, the click, the pluggable hub entries and exits beyond the
bits they share with the switches and lights.

**Maintenance console, BUILT 2026-11-30** as `bsv/StretchMaintConsole.bsv`,
a module outside the core driving `core.mem`, `core.start` and
`core.stop` (R23-9713 p.14 and p.19: the console is switches gated onto
existing CPU paths). Bench `bsv/StretchMaintConsoleTest.bsv`, run by
`tests/run_maint_console_test.sh`: panel keys with the set-up switches
(all nine positions of p.24's table), address keys, Maintenance Mode,
Display, Consecutive Display, Store, Consecutive Store (external,
index and internal storage checked), Enter Instruction (into 1Y only), Start Clock and
Stop Clock, with W, 1Y, 2Y and X visible. The rule that display and store
are refused while the clock runs is an INFERENCE.

**Maintenance console, the instruction-unit controls, BUILT 2026-12-05**
(`fidelity_plan.md` A12 step 2). Six small `StretchCore` methods, all off
at reset (the note above `yz` in `StretchCore.bsv`): `programHalt`,
`singleOperation`, `haltStatus`, `panelWord`, `enterInstruction`,
`disableLookahead`. `StretchMaintConsole.bsv` drives them: Program Halt
D26 / Program Start D24, Single Operation B26, 1/2/3 Pulse C20-C24,
Multiple Operation F58 (the Multi-Op key, 10 a second), Repeat Instruction
F56, Enter Instruction's execution, Disable Lookahead F52-F55, and the
index-storage test F61-F64 / A16 (in the console, through `core.mem`).
Bench sections 8-13 of `bsv/StretchMaintConsoleTest.bsv`; observed
injections in its header and in `tests/run_tests.sh`.

**THE PULSES ARE NOT CLOCK-EXACT (MEASURED 2026-12-05).** The step program
(ten instructions) runs to its BEW in 111 clocks from the Start Clock press
to the bench seeing the halt (MEASURED; 109 running clocks is DERIVED,
111 - 2 for the press and the await), in 101 1-pulses, and in 35 3-pulses
(up to 105 clocks); single-operation stepping takes 119. The results are
the same every way (checked). Cause, READ FROM THE CODE and not proven by
an injection: `StretchMemory`'s `tick` counts a unit's busy and read time
on every simulator clock, stopped or not (the SAU/PAU's own rules are not
gated on the run latch either); a storage reference in flight while the
CPU clock is stopped finishes in the stopped clocks.

Under the trigger `halted()` lasts one clock only (`rl_prepare` writes it
every clock it fires); a bench stepping with the console waits on
`haltStatus()`. Disable Lookahead was run with one level and with none;
two and three levels were not run. That the 7030's storage, a separate unit, did the same is
plausible and NOT SOURCED. The counts are pinned in the bench as
measured.

**Maintenance console, NOT BUILT, with the reason** (also
`fidelity_plan.md` A12): AXXB Mode (the model's clock has no frequency);
the A/B phase of a pulse (one model clock is one pulse slot,
`clock_unit.md`, with no phase); "arithmetic mode" (the model has no mode
apart from running); F64's error stop and the error triggers (index
storage and the I checker have no check circuits); the feature inhibits
F50, F51, F57 and the error stops F59, F60 (no check circuits, no scanner);
Master, Error Trigger and Computer Reset and the pulsed modes F69/F70
(R23-9713 p.25 gives what each resets, not the state that is reset; the
CPU-side sequences are in R23-9698/R23-9699, not held, p.16). 1Y's ECC
check bits are not visible (the storage interface returns the corrected
word). Power, marginal check, the scanner and the format rollers are
electrical.

**END on WRITE (§1.6), still not built, 2026-12-05.** Sourced (p.155),
but it is `StretchIO.bsv`'s console WRITE, which the FORTRAN session owns
at this date, and it moves the PAST T MOVE run's pins (above).
