# The kind (a) applications: PIMOS with one or two ESP files

The shared part of five runners (`docs/apps_plan.md` §3 kind (a)):
[aligndp](aligndp.md), [alignsa](alignsa.md), [colodex](colodex.md),
[lsirout](lsirout.md), [dulcinea](dulcinea.md). Each application is an
`App` of `psi/pimos_esp.py`, whose docstring has the commands. The
machinery is MENDELS's ([mendels_link.md](mendels_link.md)); what differs:

- **Install first.** `install` types INSTALL's own compile and unload lines
  at PIMOS's shell and keeps the object file PIMOS wrote; `live` starts
  from the prompt again with that file served, and types the documented
  session.
- **PIMOS's windows are on the PSI** (104, as MENDELS's execute route):
  the Listener is swept with the mouse and typed in, and the
  application's own PIMOS windows stand beside its ESP window. Files stay
  fep.py's, as in the sweep; the ESP half's files are on the PSI.
- **Actions have gates** (docstring): a click or a line is given when the
  window it is for is waiting.
- **PIMOS runs in slices** (`PimSide.SLICE`, OURS): the PSI gets PIMOS's
  packets while PIMOS computes, so a display follows a long computation.

- **A process's windows go when it ends**, in this package only
  (`PROCESS_ENDED`): PRINTED by aligndp's DEMO ("then, disappear DEMO
  windows"); one rule for PIMOS's windows and the ESP half's is INFERENCE.
  The shared stand-ins keep them, an owner question
  ([mendels_drives.md](mendels_drives.md) "The closed PIMOS windows").
- **CTRL-C** reaches PIMOS through the held window's attention packet; from
  then on PIMOS's oldest goals run first ([alignsa.md](alignsa.md)).

## Runner settings, OURS

- `HEAP_INSURANCE` 4,000,000 cells for these runs (4,096 in pimm.py): the
  model collects only at a goal switch, and one goal of the compiler
  allocates more than that between two (dulcinea's stop in
  `docs/ifs_apps.md` §9). It changes when a collection is made, not what is
  computed. The model's default and its pins are untouched.
- `set_string_element` in place when the string's reference is single
  (`set_element_in_place`; the rule pimm.py's `set_vector_element` follows,
  M92 p. 430): with the copy, an unload of 152 modules did not end in 15
  minutes. lsirout's install gives the same object file, window and
  instruction count either way, 142,430 writes made in place.
- `PASSIVE_FRAMES` 65,536 (512, VPIM's bound, not PIM/m's): the compiler
  passes it on colodex's samples.

## The colour display

aligndp, alignsa and lsirout ran on a PSI with a colour display. The
stand-ins' frame is 1-bit, so these runs replace `standard_window`, in this
package only, by one drawn on through `colour_canvas.esp`: a canvas of
colour numbers kept by `psi/pimos_esp_simpos.py`, put on the frame by winfb
commands, its colours kept beside the frame ("the ink") for the PNGs. A
pair N gives colours N and N + 1 (INFERENCE from GRAPHIC.esp's comment).
`font_13`, used as a class object, answers its printed 13 x 19 cell; its
glyphs are test_11's (`psi/fonts/README.md`), 13 dots apart.

A window created with a size in dots and no position is put at (0, 0) here
(INFERENCE): dna3d.esp's window is then 548 dots high and dna1c.esp's 228,
just above the y = 550 and y = 230 where their KL1 halves put PIMOS's
windows.

## ref/pimm/pimm.py

Three pieces the applications met, `ref/pimm/ref_string_move.py`:
`move_string_elements` and `copy_string_elements` (alignsa), and a goal at
a priority not yet bound, which waits (aligndp; VPIM's `i_Enqueue_Sub`).
And, met by colodex and dulcinea, `ref/pimm/ref_merger_wait.py`: a
merger's input unified with a variable goals wait on or with another
merger's input, a list ending in either, and an output already bound, as
VPIM has them (HELD-SOURCE `f_reduce_merger_unify.psl.c`). A perpetual
suspension among them is reported by deadlock detection, as before, or
refused. The Bluespec core
and ref/native have none of these: ref/native refuses them loudly, and no
lockstep reaches them.

## Injections

`tools/injections/pimos_esp.json` (`tools/inject_run.py`), the observed
failures in each row's `expect`.
