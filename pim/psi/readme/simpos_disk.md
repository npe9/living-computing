# SIMPOS as a development environment for its own apps (2026-12-14)

The owner (2026-12-14): "Will the apps source code be in the environment
so I can improve/change them?" Now it is: the sources of the applications
that run and of our stand-ins are files in SIMPOS's tree, the tree is kept
on a host directory across sessions, and an app edited in Pmacs is
recompiled by the Librarian in the same session and is still edited in
the next. Everything here is OURS (the file system's on-disk side is lost,
`docs/simpos/subsystems/file_system.md` §4.1); the code is
`simpos_disk.py` (also the host-side `ls`, `cat`, `put` and `demo`
commands), its test `test_simpos_disk.py`. Screens:
`docs/simpos/screens/simpos_disk_*.png` (`python3 -I psi/simpos_disk.py
demo --png DIR`).

## 1. The sources in the tree

| Where (OURS place) | What | How many |
|---|---|---|
| `>sys>user>pmpsi>src>APP>...` (`me:src>APP>`) | the ESP members (by content, `esp_census.esp_files`) of the 14 SIMPOS applications that run (`docs/run_everything_plan.md` rows E: DONE or PARTIAL): cal_esp, chal, cil (since 2026-12-15), disc, euod, fuzclust, gog_esp, icotext, knov, kwic_esp, papyrus, sum, txtstrct, utter | 1,017 files, 12 MB |
| `>sys>src>standin>NAME.esp` | our stand-ins, `standin/*.esp` | 226 files |

A member's path keeps its archive directories (`/`, and a nested archive's
`!`, become `>`); papyrus's `buffer_goal.esp.1` keeps its version 1, every
other member is version 1. Not placed: kappa2 and cil (NOT-RUN rows) and
the PIMOS-side archives.

The bytes. A SIMPOS text file is 16-bit JIS words (the held psdpim
`login.com`, MEASURED): an ASCII letter is its full-width code. The held
members are ISO-2022-JP; `codes_from_jis` reads them pair by pair (no
Unicode detour), so the file in SIMPOS holds the held codes. Measured on
the 1,017 (985 before cil was placed, 2026-12-15): the NUL bytes padding the end of 76 members (the Unix copy's
block padding; the held catalogue refuses them: CHAL `pre.esp` stopped at
`second on <0000>...`) are left out (OURS, `unpadded`); writing the codes
back as ISO-2022-JP gives the unpadded member byte for byte for 888; the
other 129 differ only in what SIMPOS's form cannot record (which escape the
Unix copy used to leave two-byte mode, `ESC ( J` or `ESC ( H`, 101 of them
icotext; a full-width letter or comma written in two-byte mode, the same
code as the ASCII one). Two-byte pairs that are not JIS (papyrus
`0x005d`, euod `0x0104`) are kept as their codes. The stand-ins (UTF-8)
read back to their text exactly but one (a full-width comma in a comment).
Six characters in stand-in comments (`«»`, `①`-`④`) have no JIS X 0208
code and are kept as their JIS X 0213 plane-1 codes (OURS).

The contents are read on first use (`LazyStr`), and the list of files is
indexed once (about 6 s) into `$SIMPOS_CACHE` (default
`~/.cache/simpos-live/src_index.json`, derived data), so a boot with the
sources takes the same 1 s as before.

## 2. The host disk

`tools/simpos.sh` keeps SIMPOS's files in `~/simpos-disk/` (`--disk DIR`
to choose, `--no-disk` for the tree in memory only, as before). The
directory mirrors the tree: `>sys>user>pmpsi>a.esp` version 3 is
`sys/user/pmpsi/a.esp.3`, its bytes the codes as 16-bit words (the held
text files' own form). `python3 -I psi/simpos_disk.py ls` lists it,
`cat FILE` prints a file as UTF-8, `put TEXT FILE.N` writes one.

- Versions are kept: every save is the next version, none is removed
  (TR-524 PDF p9, folio 8: versions are preserved until the user purges
  them): the file manipulator's `purge` (below) removes the old ones.
- A file dropped in with no version (`a.esp`, UTF-8) is adopted at the
  next start: it becomes the next version of its name, the original moves
  to `.adopted/`.
- A disk file deleted in SIMPOS (the file manipulator's delete) moves to
  `.deleted/`. Undelete across sessions is not stood in.
- **Purge** (2026-12-15, the owner's "do recommended"): the file
  manipulator's fifth command, `purge`, keeps only the newest version of
  each name in the listed directory and says `Purged !`. RECONSTRUCTED-
  FROM-MANUAL: TM-401 PDF p11 (folio 10) (7) ファイル・パージ機能, "of the
  files in the remote side's current directory, all same-name files other
  than the latest version can be erased from the local side", the 1987
  manipulator's, beside its separate expunge of deleted files; TR-524 PDF
  p9: versions are kept until the user purges them. INFERENCE: the same
  on the local directory (TM-401 lists it among the remote-access
  functions). The manuals put it in the file manipulator; the shell's
  pages (docs/simpos/subsystems/shell.md) name no purge. The selector is the held `:purge(Directory)` (kappa2
  `KAPPA_PURGE.ES:21`), a model in `simpos_files.py`; its place in the
  column (under TM-134's four printed commands) and the words OURS. On
  the host a purged disk version moves to `.deleted/`; a purged held or
  placed version (which the archive would bring back) is recorded in
  `.removed` (one `PATH.VERSION` a line) and left out at every later
  start (remove the line to have it back; the disk's own files are never
  hidden by it). The same holds, since this change, for a held file
  deleted or renamed in SIMPOS (before, it came back at the next start).
- Boot mounts the held tree (`simpos_fs.py`), then the sources, then the
  disk on top. The tree is never written into the repository.

**The replay rule.** The live view takes back a refused batch by booting
again and replaying every batch taken before it. So the disk is read once,
when the process starts, and every boot of the process mounts that same
snapshot; nothing is written as it happens. At each idle moment (every
batch before it ran without a refusal) `Disk.sync` compares the tree with
the tree as it booted (each file object and its contents, by identity)
and writes each new or changed `PATH.VERSION`, unless the disk already
holds those bytes. A refused batch never reaches an idle moment, so it is
never written; a replay remakes the same files with the same versions on
the same snapshot, and finds them on the disk. Live, the sync runs at most
every 0.25 s (it walks about 1,230 files, 3 ms), and once more when the
window closes. Files put in the directory during a session appear at the
next start. Two live sessions on one disk at once are not guarded.

## 3. Changing an app: the loop

Driven headless by `test_simpos_disk.py` (Loop), and by hand the same way
(`readme`'s index, "Using SIMPOS live", has the walkthrough):

1. Pmacs: C-x C-f `me:src>chal>control.esp`; edit; C-x C-s (version 2,
   on the host disk at the next idle moment).
2. Librarian: Execute
   `[make_package(chal,simpos),use_package(chal),fxd("me:src>chal>cont_inc.esp")].`
   The held catalogue (`ds_bep.esp`, HELD COPY) reads the tree, and its
   `include`s take the newest version of each file, so the edited
   `control.esp` is compiled.
3. Start CHAL: its window is titled `CAL EDITED (solver: solver)`.
4. Next session (same disk): version 2 is there; the same Execute gives
   the edited title again.

A stand-in the same way: edit `>sys>src>standin>file_manipulator.esp`,
Execute `[use_package(simpos),fxd(">sys>src>standin>file_manipulator.esp")].`
(the held catalogue replaces the stand-in class in the running session),
and the menu's `file` opens `files_EDITED_1`.

**Precedence.** SIMPOS itself always takes the newest version, so an edit
wins in the session and after. What is compiled on the host at boot
follows the same rule: `espc.standins()` takes a stand-in's newest disk
version over `standin/NAME.esp` (when it compiles whole; else the
repository's, and the launcher prints why), so the second session opens
`files_EDITED_1` with no Librarian step; `chal.py` compiles the edited
CHAL members. `tools/simpos.sh --held` (`SIMPOS_HELD=1`) boots without the
edits. Not wired: the other apps' drive modules (`cal_esp.py`, `knov.py`,
...) still compile the held text host-side (their own repairs, e.g.
euod's `REPAIRS`, fuzclust's marker, are applied there, so the placed
text is the held one, not what those drives compile); in a live session
they are loaded through the Librarian from the tree, which takes the
edits. PAPYRUS runs from the held `.pak` files, so its edited sources take
effect only after a Librarian catalogue of them. A repository stand-in
that changes after a user edited it is shadowed by the edit until the
edit's `.N` files are removed (the launcher names each edit it boots).

## 4. Tests and injections

`test_simpos_disk.py` (about 90 s, in `../run_tests.sh`): Sources
(1,017 placed, codes equal, 888 byte-exact, 76 padded, the stand-ins),
Loop (CHAL and the file manipulator, two sessions each, `--held`, an
edit that does not compile), TakeBack (`simpos_live.sessions` with two
take-backs: keep.txt.1 and .2 written once each, no .3 from the batch that
saved and was refused), DropIn (adopted, deleted to `.deleted/`), Purge (the manipulator's
purge over two sessions: disk versions to `.deleted/`, the held
`login.com.1` to `.removed`).

Injections, OBSERVED: the test's header (`tools/injections/simpos_disk.json`).

Screens (`docs/simpos/screens/simpos_disk_<n>_<step>.png`, from `demo`):
1 `source` (Pmacs on `me:src>chal>control.esp`), 2 `saved` (the title
line edited, version 2), 3 `compiled` (the Librarian's Execute
catalogued CHAL from the tree), 4 `chal_edited` (`CAL EDITED (solver:
solver)`), 5 `next_session` (the same, a new session on the same disk),
6 `standin_saved`, 7 `standin_edited` (`files_EDITED_1` after Execute),
8 `standin_next_session` (`files_EDITED_1` compiled at boot).

## 5. Open

- Undelete across sessions; the MENDELS session (`--program mendels`)
  and the KL1 development session (`--pimos`, `psi/kl1dev.py`
  Kl1DevSession) run without the disk and sources, as before: their run
  loops have their own exchange (no sync), and PIMOS's view of `me:`
  through the FEP stays the taped one. Attaching it there means a sync
  call in Kl1DevSession's exchange and a retape.
- The other drive modules' boot-time precedence (section 3).
