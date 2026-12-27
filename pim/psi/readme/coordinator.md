# The Coordinator of TR-061: experts and meta-commands (RCN-coordinator, 2026-12-27)

TR-061 (Kurokawa and Tojo, 1984-04; `trtm/tr0061.pdf`, 13 PDF pages, in git,
all read on the image) describes the Coordinator as the kernel of the
programming system: it manages *experts*, processes with a window, a port
and a program. The later SIMPOS's coordinator, which the IFS applications
call, is the stand-in `standin/coordinator.esp`. This page checks that
stand-in against TR-061 and adds what it lacked.

| piece | file |
|---|---|
| the classes of Fig. 1, Fig. 2's table, the meta-commands | `psi/coordinator/experts.esp` (package `experts`) |
| two sample experts and the directory (OURS) | `psi/coordinator/sample.esp` |
| install, the drive | `psi/coordinator.py` |
| test (12), injections (13, all caught) | `psi/test_coordinator.py`, `tools/injections/coordinator.json` |
| screens | `docs/simpos/screens/coordinator_<n>_*.png` |

    python3 -I psi/coordinator.py run --png DIR

## The stand-in against TR-061

| TR-061 | the stand-in before | now |
|---|---|---|
| visit, by the mouse (PDF p7 1)) | a click selects a window | the same; on an expert's window through its table |
| create (2)), kill (3)) | system menu, `create` / `kill` pop-up | also an expert with its window and port; kill takes it from the pool |
| lull (4)), arouse (5)) | none | process suspend/2 and resume/2 (TM-100, PRINTED) with the reason `lulled` |
| memorize (6)), remember (7)) | none | the history table |
| broadcast (8)) | none | to every expert of an e_program |
| write (9)), read (10)) | the whiteboard object and a programs' use of it | the Coordinator sends the expert the command |
| invoke the system menu (11)) | mouse#rr | the same |
| the translation table (Fig. 2) | its rows fixed in the code | the PRINTED class, asked key by key; changed while running (PDF p9) |
| Help (PDF p9) | none | the table's meanings and the expert's own commands |
| the experts' directory (PDF p8) | login.com's items | an `e_program_directory`, changed while running |
| status | none | a line in the Coordinator's window |

`information/3`, `get_instance/2` and the whiteboard, which the IFS
applications call (IFS 19, 32, 47, 58, 69), are unchanged.

## The session

`coordinator.session()` first runs the page's example (PDF p7): `12+30` in
the interpreter, its program written to the whiteboard, read in the editor,
`30/40`, written back, read by the interpreter and executed: `= 52`. Then
each meta-command. A message broadcast to a lulled expert waits in its port
until arouse.

## Findings on the page

- Fig. 2 gives control#"s" twice: status, then invoke the system menu. The
  first clause answers, so the menu is on mouse#rr alone. Kept as printed.
- Fig. 2 leaves the program's name and the command of broadcast unbound: they
  are asked for in a window (OURS).
- "Before visiting the lulled expert, the user must send" arouse, but a key
  goes to the visited window's expert. So arouse takes the lulled expert
  under the mouse cursor, if there is one (INFERENCE, from visit).
- control#"m" (memorize) has RETURN's code in our keyboard, 13, a value of
  ours. The user table sends RETURN as a character and puts memorize on C-n.

## Labels

PRINTED: `default_translation_table`, with `;` added where a clause has a
body. RECONSTRUCTED-FROM-MANUAL: the classes, their is-a and has-a (Fig.
1), the eleven commands. INFERENCE: what `with_goal_demon` does (the expert
leaves the pool when its goal ends); the port's part in reading keys.
OURS: every message, the windows' places, the sample experts, C-o for
help.

## Shared files touched

`standin/coordinator.esp`: the slot `manager` with `:manage/2`, one clause at
the end of `handle/2`, one in `clicked/4`. Both do nothing until an expert
is made.
