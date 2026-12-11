# F4 ahead: raise, the exception receive, rvwd, MRP, and boot/0 past its stop

A scouting page for the F4 line (`readme/f4.md`, `docs/pu_fast_plan.md`),
written 2026-12-10 while the main F4 agent models the seven-packet run at
proceed 201. **Everything here is a proposal.** No pin, no `pu.py` word set,
no `ref/pimf/`, `f4_count.py`, `f4_arms.py` or Bluespec file was changed.
The readings are switched on only inside the opt-in probe
`ref/pu/f4_ahead.py` (`--preset`, `--words=SET:hex,..`, `--jr6=hex,..`),
which is not in the suite. No microword is shown in hex (the repository is
public). Field values (EM1, JMPF, CNDF, ALF) are printed by
`python3 ref/pu/f4_ahead.py em1`; the register-transfer text of a word by
`python3 asm/mekbn.py --rtl ADDR N`.

Labels as everywhere in ref/pu: PRINTED (rassy or listing), HELD-SOURCE
(the held words or the held KL1 image), INFERENCE, OURS. VPIM is cited by
its member path inside the held `vpim.tar.Z`. PIMOS is cited by the held
`bios.kl1`. Neither is committed.

All commands below run from `pim/`.

## Summary

| routine | how far the held words ran alone | readings proposed | owner question |
|---|---|---|---|
| raise (1adc), under a child foster parent | to its end, 251 words, R04 = pc+1, packet sent | 4475 / 4479 / 4677 tag_to_value, 4476 jr := previous ALU, 4477 **six-bit** goto-jr, 4582 / 461d shift_left | none (decision 15 needs nothing on this route) |
| the exception packet's receive (type 0a, 1a3f) | to its end, 426 words, a report on the shoen's stream | 4042 jr := previous ALU, 4043 six-bit goto-jr, 410d / 4113 / 1f35 / 1a50 shift_left | the mask test differs from VPIM (FINDING 1) |
| read_variable_without_deref (345a) | 3 words on MRB off, held traps (6c21) on the shared rows | none: the held words decide | none |
| MRP at 2442 / 2440 | 8 cases: MRP False equal to pimf, MRP True differs | setup's S_OTHER_ROW gives MRP := False, COL := False (INFERENCE) | none |
| boot/0 held-only past 1805 | 167 instructions to code cell 2d2; with 2d2 laid, 410 instructions to the boot goal record's code cell 202 (unwritten, as u3_goals' PROBE 202) | 3364 select d → W1d; 2225 / 1c22 / 1c24 shift_left | lay 2d2 as decision 17 laid 2f1 (recommended) |

## 1. raise under a child foster parent (item 3, decision 15)

**State.** boot/0 is carried to instruction 130 (`f4_count.run`). Here R13 is
the child foster parent C = e00047f0, the first raise under a child that
boot/0 meets. The probe lays raise(0,1,2) on A0 {INT 5} (Tag), A1 {ATOM 3}
(Info), A2 {INT 7}. These are SYNTHETIC operands in the form of the
sweep's 35 raise segments (all INTo / ATOMo).

```
python3 ref/pu/f4_ahead.py raise                      # no readings: STOP 4475 (139 words)
python3 ref/pu/f4_ahead.py raise --preset raise       # 251 words, end, R04 = {COD, pc+1}
```

**Path, held words (HELD-SOURCE unless marked).**

1. 1adc: the operands are dereferenced through 0d87 / 0d88.
2. 1958-19f4: a three-cell info vector is built from the (10 : 3) free list,
   {INT procid 0, Info, A2}. Two new variables are made (NewCode,
   NewArgv). An apply goal record {GOAL, 2} is built with cells 1 / 2 REFo
   to the variables, cell 12 {COD, 2f1} (through 4eef-4ef4, the 3f1 arm),
   13 R12, 14 FP, 15 nil. The NewCode variable is hooked by that goal.
   This is the 2f1 decision 17 laid as OURS apply; raise only **writes**
   it, and 2f2 is never read on this route.
3. 1960 → 1a5e-1a62: W19 := FP, the foster parent's import entry is read,
   W1b := 0a (packet type 10), then call 4693 (a send to our own PE into
   the ring at a0003000, pstr bit 20).
4. 1a63 (4755 / 4764), then 1a64 (4423): the weight-to-carry step. W1d is
   0, so weight 0 is sent, and the import entry's cell is rewritten
   unchanged.
5. 1a65: W15 := 10 hex = 16, VPIM's `_RAISED_EXCP`. 1a68: Tag 5 is sent as a word.
6. 1a69-1a6b: three terms go through the encoder 4473:
   - 4474: MAR1, W1d := term.
   - 4475: tag_to_value (JMPF 8: REFo → 4478 deref, 4479 tag_to_value again).
   - 4476: jr := the previous word's ALU result (the tag).
   - 4477: goto 44c0 | jr. The table 44c0-44ff has 64 entries, one per tag.
7. The encoder's arms:
   - Info vector, VECT3o → 44d6 → 4556: exported into wetb. The entry comes
     off the (10 : 1d) list (a0013c00). The term is sent as {EXVALo,
     (entry − wetb) + peno << 24}, where 4582 shifts by 18 hex = 24.
   - NewCode, HOOKo → 44ca → 4502: the variable's cell becomes {EHOOKo, rec}
     and is sent as {EXREFo, 00200001}.
   - NewArgv, UNDF → 44c8 → 4508: the cell becomes {EUNDFo} and is sent as
     {EXREFo, 00200002}. 461d shifts as 4582 does; 4617 adds 00200000.
8. 1a6c → 473b-4745 closes the packet, and 1ae3 ends the instruction.

**Boundary** (printed by the run): R03 → {01, 7fdf}, R16 1 → 2, R19 / R1b
moved by the new cells, W1f gains bit 20 (the PE's own-packet flag), and
the flags gain slit_check and exsw00. R04 = {COD, pc+1}.

**Against VPIM** `vpim/src/functions/f_reduce_exception_handler.psl.c:699`
(f_Raise_Sub) and `vpim/src/functions/f_int_cl_send_control.psl.c:1937`
(f_Send_IntClMsg_Exception_Sub, its body at 1981):

| VPIM step | held words | status |
|---|---|---|
| build the info {procid, Info, …} | 1958-19f4 | matched |
| new NewCode / NewArgv variables, apply goal hooked on NewCode | 1958-19f4, 2f1 code cell | matched (the goal's code is 2f1) |
| exception number _RAISED_EXCP = 16 (`f_reduce_exception_handler.psl.c:2263`) | 1a65 W15 := 10 hex | matched |
| send %exception to the foster parent's PE, terms exported | 1a5e-1a6c, 4473 encoder | matched |
| weight carried with the message | 1a64 / 4423 sends W1d = 0 | **FINDING 2**: weight 0 here; whether a child FP's import carries weight later is not seen |
| child-count bookkeeping of the shoen | no held word on this route | **FINDING 3**: not seen in 251 words; may be on the receive side |

**Root foster parent** (`--fp root`, 70 words): 1a5e-1a60 → 1a5a, the
restore exit (R0c := {UNDF, W1b}, R04 := W0c). It STOPs with "end with 1
return pending", the same exit the masked receive takes (below).

**Decision 15** (2f2 unlaid). `--tag-var` lays Tag unbound: the
instruction suspends at 4d80-4d82 (the existing stop 4d82, 10 words). With
Tag an atom it goes to the exception routine 1920 (STOP 1927, CNDF 1, 15
words). Neither path reads 3f2 or 2f2. **Decision 15 needs nothing for
raise.**

**Readings proposed** (preset `raise`):

| word | EM1 | set | reading | label | discriminated by |
|---|---|---|---|---|---|
| 4475, 4479, 4677 | 01, 00, 10 | TAG_TO_VALUE_WORDS | tag_to_value, as 0b6c's | INFERENCE (rassy name tag_to_value PRINTED) | off: STOP 4475 |
| 4476 | 10 (= jr) | SPECIAL_DST_WORDS | jr := the previous word's ALU result | INFERENCE as decision 16 | the rival SPECIAL_DST_SAME runs to an end in 247 words with a different packet: discriminated only by a packet compare |
| 4477 | 11 | new, six-bit goto-jr | next := 44c0 \| (jr & 3f) | INFERENCE: the 64-entry table, one per tag | four bits (MULTIWAY_JR): trap 6c21 at 44c6 (143 words). Five bits: pu.py's MULTIWAY_JR5 guard stops at 4477; arithmetically **not discriminated**, since every tag met is under 20 hex |
| 4582, 461d | 18 | GSET_SHIFT_WORDS | shift_left a by 18 hex | INFERENCE as 0b0c | **not discriminated**: peno is 0 |

```
python3 ref/pu/f4_ahead.py raise --words=TAG_TO_VALUE_WORDS:4475,4479,4677 --words=GSET_SHIFT_WORDS:4582,461d \
    --words=SPECIAL_DST_WORDS:4476 --words=MULTIWAY_JR_WORDS:4477     # rival: 6c21
python3 ref/pu/f4_ahead.py raise --words=TAG_TO_VALUE_WORDS:4475,4479,4677 --words=GSET_SHIFT_WORDS:4582,461d \
    --words=SPECIAL_DST_SAME_WORDS:4476 --jr6=4477                    # rival: 247 words
```

The six-bit goto-jr is **new to pu.py**. It needs a new word set,
`MULTIWAY_JR6_WORDS`, with the Bluespec mirror. It does not re-open
decision 16 (4848). The probe's stand-in (`_install_jr6`) runs the word as
JR5 and widens the mask to 63.

**pimf arm** (proposal, for `ref/pimf/shoen.py raise_1adc`, which only
classifies today):

```
raise(Tag, Info, Argv):                      # VPIM f_Raise_Sub, f_reduce_exception_handler.psl.c:699
  if Tag unbound: suspend                    # held 4d80 (existing stop)
  if Tag not INT: exception routine 1920     # held
  info := new_vector3(INT procid 0, Info, Argv)           # (10 : 3) list
  NC, NA := new_var, new_var
  apply goal {GOAL,2}: [NC, NA], code {COD,2f1}, R12, FP, nil; hook NC
  if FP is the root: restore exit 1a5a                    # held, owner-visible stop
  send type 0a to FP's PE: weight W1d, 16, Tag, encode(info), encode(NC), encode(NA)
     encode(VECT) = export to wetb -> {EXVALo, idx + peno<<24}
     encode(HOOKo/UNDF var) = cell := {EHOOKo/EUNDFo, ..}; {EXREFo, 00200000 + idx}
  proceed to pc+1
```

## 2. The exception packet's receive (raise's other half)

`--receive` lays a proceed at the next pc on the post-raise state, so the
scheduler takes the packet out of the ring: type 0a → 4848 → 480a → 1a3f.

```
python3 ref/pu/f4_ahead.py raise --preset raise,receive --receive     # 426 words, end
python3 ref/pu/f4_ahead.py raise --preset raise,receive --receive --mask e0004917=fffffffa   # 293 words, STOP 1a5d
```

**Path.**

1. 1a3f reads the header through 4234 / 42d5 / 42d9.
2. Each term goes through the decoder 4040:
   - 42d9 reads the tag byte; 4041 ANDs it with 3f.
   - 4042: jr := the previous ALU result.
   - 4043: goto 4000 | jr. The table 4000-403f has 64 entries, so this is
     six bits again.
3. EXVALo / EXREFo → 4107:
   - 410a reads peno, 410b reads the id's PE byte, and 410c compares them.
   - 410d shift_left MDR1 by YR = 8 (410c's immediate; JMPF 8, the local arm is 4113).
   - 4113 shift_left by c, then 4114 shift_right_32m by 14: the index is
     extracted.
   - The export entry is read, freed by 1f2f-1f37, and the original term
     is restored.
4. 1a4e-1a52 is the mask test:
   - The mask is read at S + f (e0004917 for the shoen e0004908).
   - 1a51 ANDs it with the tag (CNDF 2, zero). On zero, 1a52 → 1a5e: the
     exception is forwarded to the parent foster parent.
   - Otherwise the report is made.
5. Firmware exceptions go through 1a4f-1a50, tag := 1 << number (1a50
   shift_left). raise skips this through 1a4e's JMPF 8.
6. The report is a VECT5 record {INT 2, INT 16, info, NewCode, NewArgv} at
   e0004838. It is consed onto the shoen's report stream (S + 7 is the
   tail; the old tail is bound by 2c38), through 1577 / 332a. This matches
   VPIM `vpim/src/structures/str_shoen_report.psl.c:37`
   (s_MakeExceptionReport: {_EXCEPTION_REP, num, info, code, argv}) and
   PIMOS `bios.kl1` line 126 (`exception(Type,Info,NewCode,NewArgv)`).

**Boundary** (end, R04 → the next goal e0003d6f = shoen:control/2): R13
moves to the shoen's FP record, A0 / A1 are set for the woken goal, and W1f
bit 20 is cleared. The full list is printed by the command.

**Readings proposed** (preset `receive`):

| word | EM1 | set | reading | label | discriminated by |
|---|---|---|---|---|---|
| 4042 | 10 | SPECIAL_DST_WORDS | jr := previous ALU | INFERENCE as 4476 | rival SAME: trap 6c21 (136 words) |
| 4043 | 10 | six-bit goto-jr | 4000 \| (jr & 3f) | INFERENCE | five bits: STOP at 4043 (134 words); four bits: not tried (tags 32-35 index past 15) |
| 410d, 4113, 1f35, 1a50 | 01, 0c, 01, 00 | GSET_SHIFT_WORDS | shift_left (410d by YR 8, 4113 by c, 1f35 by YR 1) | INFERENCE as 0b0c | 4113 / 4114 by indexes 1 and 2 (the two EXREFo terms decode to distinct cells); 410d, 1f35 alu-only, **not discriminated**; 1a50 not run by raise |

Rival commands (receive):

```
python3 ref/pu/f4_ahead.py raise --preset raise --receive --words=GSET_SHIFT_WORDS:410d,4113,1f35,1a50 \
    --words=SPECIAL_DST_SAME_WORDS:4042 --jr6=4043                  # 6c21, 136 words
python3 ref/pu/f4_ahead.py raise --preset raise --receive --words=GSET_SHIFT_WORDS:410d,4113,1f35,1a50 \
    --words=SPECIAL_DST_WORDS:4042 --words=MULTIWAY_JR5_WORDS:4043  # STOP 4043, 134 words
```

**FINDING 1 (mask test).** With mask = 1 or 4 and tag 5 (`--mask
e0004917=1`, `=4`), the held words **report**: mask & tag ≠ 0. VPIM
`vpim/src/structures/str_shoen_rec_ope.psl.c:2728` (s_IfExceptionMasked)
treats the exception as masked iff (mask & tag) ≠ tag, so it would forward
these. This rests on pu's CNDF 2 = zero reading at 1a51. Either PIM/m tests
"any bit" where VPIM tests "all bits", or CNDF 2 is misread. Recommendation:
follow the held words (any bit), and keep it as a FINDING until a mask
other than all-ones or zero is met on a counted run (the masks PIMOS
actually sets were not examined here).

**pimf arm** (receive, VPIM `vpim/src/functions/f_shoen_recv_message.psl.c:751`,
f_ShoenReceiveException_Sub):

```
recv type 0a (weight, num, tag, info, code, argv):
  terms := import each (EXVALo/EXREFo: own PE -> wetb[idx]'s term, entry freed)
  if num != 16: tag := 1 << num          # 1a4f-1a50
  if (S.mask & tag) == 0: forward to the parent FP (1a5e); at the root: restore exit 1a5a
  else: S.report_tail := [ {INT 2, INT num, info, code, argv} | new_tail ]
```

## 3. read_variable_without_deref (item 4)

```
python3 ref/pu/f4_ahead.py rvwd
```

Nine cases at ARMS_AT (f4_arms' state):

- **MRB off** (R02 LISTo), 345a-345c: the element is copied as it stands
  (A0 := UNDF / HOOKo / HOOKx / MHOOK / {20, 2}). This takes 3 words, with
  no tag test. HELD-SOURCE.
- **Shared** rows: INTx 35c4 and ATOMx 35c5. UNDF and HOOKo go to 35d2 →
  6c21, the firmware's own illegal-instruction trap.

Neither ranked TSV has an rvwd row, so the sweep closed it at the tenth
milestone. **Proposal:** pimf's plain arm admits any element as it stands
(today it refuses the non-REF rows as Unreached). The held words need no
reading. The trap rows are held traps, not stops. These rows are
unreachable in the firmware's layout, where an element is {REF, cell}. So
this is coverage, not a route item. pimm.py's rvwd is read_variable
(pimm.py lines 2882-2894).

## 4. The MRP flag at 2442 / 2440 (item 5, the sweep's top row)

2442 (EM1 1e) and 2440 (EM1 1f) are switch_on_* condition 7, MRP. For an
operand held **directly** with MRB off (VECT2o / LISTo, setup's S_OTHER_ROW
entry), setup leaves MRP unset.

```
python3 ref/pu/f4_ahead.py mrp          # held only, MRP forced each way
python3 ref/pu/f4_ahead.py mrp-pimf     # the 8 cases against pimf (syn_run): False equal, True DIFF
```

- MRP False: 2447 2442 2460-2461 241d, equal to pimf on all 8 cases.
- MRP True: through 24bc, which stamps A0's MRB on (pimf 14:…, held
  15:…), giving DIFF.

**Proposal:** S_OTHER_ROW sets MRP := mrp_flag(the operand's own MRB) =
False and COL := False. This is the same rule as X_TDAR_REPORTS /
S_DIRECT_MRB_ROW, and PDSS's deref takes MRB off. Label INFERENCE. It is a
change to `ref/pu/setup.py` only; pimf already agrees, and no pin moves
(the probe's `_install_mrp_direct` is the patch).

Injections to add with it (proposed names; the probe shows both outcomes):
- `mrp_direct_off`: MRP left unset, the stop at 2442 returns.
- `mrp_direct_true` (the rival): DIFF on A0's MRB (`mrp-pimf`, MRP True rows).

## 5. boot/0 past the counted stop, held words alone (item 2)

`beyond` carries boot/0 to its counted stop (1805; the held proceed there
ran 1681 words). It then runs held-only instructions, each next pc from
`routine_check.held_npc`. These are **not compared** with pimf.

```
python3 ref/pu/f4_ahead.py beyond -v --steps 5000                          # 167 instructions, STOP: code cell 2d2 never written
python3 ref/pu/f4_ahead.py beyond -v --steps 5000 --lay-2d2 --preset beyond  # 410 instructions, STOP: cell 202
python3 ref/pu/f4_ahead.py beyond --boot0 --steps 5000                     # boot0: 68 to 2d2; with --lay-2d2 --preset beyond: 148 to 202
```

**With no readings:** 167 instructions, with three suspends, the atom
server's goals and display_console of "Atom Server …". It stops at the
**code cell 2d2**, never written. This is the deferred new_atom goal
(decision 8's 3d2 → 2d2 relocation). No new word reading is needed to get
there.

**With 2d2 laid** (`--lay-2d2`: 2d2 := new_atom, continuation an OURS
proceed at 213, the form of decision 17's 2f1 / 212), three new_atom goals
run. The third create_shoen under D (instruction 179) STOPs at **3364**:
select d with WRBF clear, EM1 1d, JMPF 6. This is the shoen-record pool
(10 : a) refill, the known OPEN 3364.

Readings proposed (preset `beyond`):

| word | EM1 | set | reading | label | evidence |
|---|---|---|---|---|---|
| 3364 | 1d | LONG_EM1_FREE_W_WORDS | MAR1 := W1d (the refill's saved list head) | INFERENCE as 3452 / 0e0b | off: STOP 3364; with it create_shoen runs 415 words to its end |
| 2225 | 0a | GSET_SHIFT_WORDS | W1f shift_left by a (an event-bit test, CNDF 3) | INFERENCE as 21d8-21fb (same routine, shift_left already read) | off: STOP 2225 at instruction 198 (proceed 201) |
| 1c22, 1c24 | 0a, 0d | GSET_SHIFT_WORDS | the same test in suspend 1c00 | INFERENCE | off: STOP 1c22 at instruction 201 (otherwise) |

The 2225 / 1c22 / 1c24 rows are alu-only tests of W1f bits a and d. With
W1f = 00100000 the bits are clear either way, so they are **not
discriminated** beyond "the select is decided".

Then the run continues: create_shoen and start_shoen of a child shoen
(shoen:control/2, shoen:report/2 at e0003d6f / e0003dca), the shoen
monitors, and bios_monitor/3 (e0004539). Instruction 409, an `otherwise`
at e00020d5, suspends its goal (1c00), and the scheduler dequeues the next
goal record (2209-2217), e0004790, whose code word (cell 12) is
**{COD, 202}**; cell 202 is unwritten. That record is the **boot goal's own
record**: R14 at the boot's start is {HOOKo, e0004790} (u3_goals' BOOTREC),
and both pu and pimf hold {COD, 202} there before the counted run's first
instruction, so no instruction of this run wrote it (the CSP-built start
did). It is the same stop as `u3_goals.py`'s PROBE 202, whose cell
`PROBE_CELL_202` is HALT, labelled INFERENCE (OURS placement); the pc :=
202 sites of `dcode_sites.py` name the same cell. So with 2d2 laid and the
four readings, boot/0 runs on held words until the boot goal's record is
dispatched again. Reading that as "the boot goal is done, halt / idle" is
INFERENCE; what the firmware does at 202 is the existing u3_goals
question, not a new one.

Mis-stepped path, retracted. An earlier version of `beyond` took the next
pc after the cycles were dropped. It wandered into suspend's size multiway
1a29 / 1a2a, display_console's vector size 0eb5 and the dereference row
0dca. These are twins of decided words (preset `twins`), but **none is on
the route**, so they are not proposed.

**Owner question (recommendation first).** Lay code cell 2d2 as OURS
new_atom, continuation an OURS proceed at 213, in the form of decision 17
(boot_assumptions rows, injections `new_atom_unlaid` and
`new_atom_cont_off`). The alternative is to find a held write of 2d2. None
is known: decision 8 records 2d2 as the relocated 3d2.

## EM1 of every word relied on

EM1 is EM bits 15-10. It is printed by `python3 ref/pu/f4_ahead.py em1`.

| word | EM1 | | word | EM1 |
|---|---|---|---|---|
| 4475 | 01 | | 4113 | 0c |
| 4476 | 10 (jr) | | 4114 | 14 |
| 4477 | 11 | | 1f35 | 01 |
| 4479 | 00 | | 1a50 | 00 |
| 4677 | 10 | | 1a51 | 00 |
| 4582, 461d | 18 | | 1a52 | 06 |
| 4042 | 10 (jr) | | 2440 / 2442 | 1f / 1e |
| 4043 | 10 | | 3364 | 1d |
| 410d | 01 | | 2225, 1c22 / 1c24 | 0a, 0a / 0d |

## What this saves the main line

On the route, boot/0 after 1805 needs, in order:
1. the 2d2 lay (one owner decision);
2. 3364;
3. 2225 / 1c22 / 1c24;
4. then nothing more until the boot record's 202 (u3_goals' PROBE 202 question).

None of raise, the receive or MRP is needed on this route: an earlier,
mis-stepped version of the probe suggested so (see "Mis-stepped path").

raise and its receive are decoded end to end (needed when a counted run
meets an exception under a child FP). MRP and rvwd are settled as
proposals. That is an estimated **two to three milestones** of decode work
done ahead (raise + receive; the route past 1805 to 202; MRP / rvwd),
leaving their pimf arms, the pu.py sets (with `MULTIWAY_JR6_WORDS` and its
Bluespec mirror) and the counted comparison.
