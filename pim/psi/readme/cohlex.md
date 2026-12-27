# `psi/`: Co-HLEX (IFS No.65) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). Co-HLEX lays
out a bipolar analogue circuit on a chip: places its transistors and
resistors and routes its wires (Hitachi and ICOT, 1992). The layout is KL1;
the dialogs and drawings are ESP. Archive
`docs/nonlocal/ifs/exper-apps/pimos/cohlex.tar.Z`. The run: `../cohlex.py`
on `../app_link.py`; the tape `../app_tapes/cohlex.json`; the test
`../test_cohlex.py`.

**State: done, RUNS-NO-ORACLE.** INSTALL and the README's session run to the
end: `problem:go12(cir1,16).`, the dialog three times (grey, `do_it`), the
circuit's tree, the first placement, the finished layout, and the program's
last line, `"finished co-HLEX"`. 10,761,013,635 PIMOS instructions, 6
minutes on `ref/native`.

| | here |
|---|---|
| devices in the archive's `Obj1.data` to `Obj4.data` | 144, all placed, no others |
| pieces, as resistors are split | 196, no two overlapping |
| chip | 1024 x 656 |
| nets: all, routed, not routed | 133, 100, 33 (the program's own count) |

- A net it could not route is drawn as straight diagonal lines. The figure
  ICOT printed has them too.
- **What there is to compare with**: ICOT's FGCS'92 demonstration handout
  (`docs/nonlocal/lit/fgcs/1992/FGCS92jp-demo/92jDEMO6.pdf`, p. 32-34)
  prints this program's tree and layout for a circuit of 46 devices. The
  drawings have the same parts and look. The archive's circuit is another
  (144 devices), so the figures are not an oracle. Nor is the count of 33:
  whether the real machine routed more is not known.

## What it needed

- **A marked bind** (`ref/native` `bind_marks`, on for this application
  only). A KL1 vector may be changed in place when only one reference to it
  is left; the MRB is the mark that says there are more. Our emulator loses
  that mark when a variable is given its value through a marked reference.
  Co-HLEX shares such a vector, one user changed it in place, and the other
  waited for ever: PIMOS stopped with nothing to run after the second
  drawing. ICOT's own PDSS keeps the mark (`ref/pdss/src/emulator/unify.c`,
  `Mrbof(reg)|mrb`); so does the held firmware where it binds a merger's
  input. With it the session runs to its end. `pimm.py` and the core still
  have the old rule: changing them moves their traces, an owner's decision.
- **One PE.** The argument stays 16; the goals for other PEs run on PE 0. On
  16 PEs, before the mark was found, the program stopped at a different
  place each run.
- **Two source changes** (OURS, `../cohlex.py` `mends`): two guards of
  `disp_tr_m.kl1` exchanged; the blank directory name of `filer.kl1` left
  out.
- **Windows**: `essential_window` `set_margins/5` and `set_label_height/2`;
  four more commands of `execute_graphics_command/2`; `warp_mouse/3` of a
  `menu`; a drawing operation given as a colour's number, drawn as `set` on
  this one-plane screen (INFERENCE).

## Not done

- The colour display (`color_mode` on): the screen here has one plane.
- `retry` and `move` in the drawing's menu are not driven.
