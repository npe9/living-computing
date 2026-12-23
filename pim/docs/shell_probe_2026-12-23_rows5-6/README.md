# Sessions for native_full_support rows 5 and 6 (and 30, 31, 41), 2026-12-23

The sessions of `../shell_probe_2026-12-23/` and `../shell_probe_2026-12-23b/`
that stopped on history recall and on files, run again after the FEP
stand-in learned the window's `ungetb` (`ref/pimm/fep.py` UNGETB) and the
user's files on the host (`ref/pimm/fep_fs.py`). None of them stops now.
PIMOS 3.6 is ICOT's, unchanged; every change is in the stand-in (OURS).

- `script_NAME.txt` the lines typed; `out_NAME.txt` what PIMOS wrote;
  `err_NAME.txt` the per-line summary on stderr; `files_NAME.txt` what the
  session left in its home on the host (each path, and the text of each
  file; a file kept as raw JIS is named, not printed).
- `run.sh NAME N [--file F ...]` runs one with a fresh, empty home
  (`--home`, a new directory under `$TMPDIR`, removed afterwards);
  `run_all.sh [NAME ...]` runs the list in `sessions.txt` with their
  `--file`s. Local paths in the outputs are written `<repo>`, `<tmp>`, `~`,
  and the session's home `<home>`.
- Run with `M5_CACHE=~/pim-checkpoints/pimos36-slim-c05ec9cb.pkl` (the
  released `slim.pkl`), 4 PE threads, ref/native built at this commit.

Copied unchanged from the first probe: `sh_1 sh_2 sh_3 sh_14 sh_25 sh_26
sh_32 sh_33 shell1_lswild lis_event2 lis_bang2 lis_ls` (and `where.kl1`).
From the second probe (`shell_probe_2026-12-23b/`, its scripts and test
modules `iotest.kl1 shtest.kl1 sq2.kl1 cmp.com pgtest.kl1 mactest.kl1`
copied here unchanged): `io1_dirpath dm_delete dm_deleted dm_undelete
dm_purge dm_expunge ld lc le lb4 lis_delete lis_undelete lis_purge
lis_expunge cp1 cp2 cp3 pg1`. New here: `sh_14a sh_32a sh_33a
lis_event2a lis_bang2a` (the recall sessions with the Return that accepts
the recalled line), `shell1_lswild_b` (shell1_lswild without the
`grep(":-") <= file(..) | lc` line, which kills the console for another
reason, row 13), `files1`, `files2` (a tour of the file commands).

## What each shows

| Session | What happens now |
|---|---|
| sh_14 | `!!` with `hl` = 0 puts back an empty line; `cn` then runs |
| sh_14a | `set hl=20`, `cn`, `!!` shows `Shell>> cn`; the empty line runs it; `!!` then ` &` runs `cn &` (status: `3 --> running cn`) |
| sh_32 | `!cn` shows `cn`, and the next typed line `cn` is appended: `cncn`, `Module not found !! ( cncn:go )`. That is the manual's "already input character string" (e-shell.tex 374-397): the recalled line is edited, not run |
| sh_32a | the same with an empty line after `!cn`: `cn` runs again |
| sh_33 | `!2`: event 2 is not in the history (events count from the first line typed), so an empty line is put back; `cn` runs |
| sh_33a | `history` lists events 4-6; `!4` puts back `cn`, `!pw` puts back `pwd`; each runs on the empty line after it |
| lis_event2, lis_bang2 | `!!.` and `!2.` put back `where: go(L) .` at the Listener; the next typed line `X = alive.` is appended to it: `*** Syntax Error ***` |
| lis_event2a, lis_bang2a | with an empty line after the recall: the goal runs again, ` L =[{0,4},{1,4},{2,4},{3,4}]` |
| sh_3 | `cat => file("note.txt")`, a line, an empty line: written; `files_sh_3.txt` has `note.txt.1` |
| sh_1, sh_2 | `mkdir("newdir")` makes the directory; `rmdir("pmpsi")` still says `No such directory` (there is no `pmpsi` inside the home) |
| sh_25, sh_26 | `pushd ">sys>user"`, `dirs`, `pwd`, `popd`; `cd ">sys"`, `ls` lists `>sys>user>` |
| shell1_lswild | `ls("*.kl1")`, `ls("nq*")` list the matching home files; then as before up to the pipe that kills the console (row 13) |
| shell1_lswild_b | the rest of it: `history`; `!!` puts back `history` and the next line typed is appended to it (`historyset prompt ...`, a syntax error, as in sh_32); `mkdir`, `ls`, `rmdir`, `cat => file("note.txt")`, `ls("note*")` |
| lis_ls | `listing("*.kl1", F).` answers the list |
| files1 | mkdir twice (`File exists`), cd into it, two versions of `note.txt`, `ls("*.*.*")`, read `note.txt` and `note.txt.1` back, a copy with `<=` and `=>`, `rmdir` of a full directory (`Directory not empty`) |
| files2 | at the Listener: `delete`, `deleted.`, `undelete`, `purge.`, `expunge.`, `attributes`, then `rmdir` and `ls("w*")` (`no match w*`) |
| io1_dirpath | `pathname/1` on a directory device: `normal("PSI::>sys>user>pmpsi")` |
| dm_* | the directory device messages: `delete("zz*")` abnormal (nothing to delete), `deleted("*.*")` abnormal (none), `undelete` and `purge` normal, `expunge` normal (e-ioctrl.tex 800-842) |
| ld, lc, le, lb4 | (le's last three lines, after `exit.` typed at `Shell>>`, which ends the top shell, get 0 reductions: the script's own end, not a stop) the Listener's `cd.`, `cd(O2, ">sys")`, `pushd.`, `popd.`, `listing`, `attributes`, `deleted.`, `def`/`con`, `pwd(D)` |
| lis_delete etc. | `delete("zz_nothing.x").` gives `delete: Abnormal!!`; `undelete(..)` `undelete: Abnormal!!` (the Listener asks `deleted` first); `purge.`, `expunge.` answer quietly |
| cp1, cp2, cp3 | the compiler's `!ls` lists the directory (row 41); `!keep` writes `compile.param.1`, `!klb sq2` writes `sq2.klb.1`; `!cd`, `!pwd` |
| pg1 | `unload` writes `pgtest.sav.1` (kept as raw JIS: it is not text) |

## The choices (OURS unless cited)

- **ungetb** (`fep.py` UNGETB): `{Id, 1}`; the string is shown in the
  window and becomes the start of the next getl's line; what is typed
  next follows it, and its Return ends the line. HELD: the request
  (bios/fep_module/win_dvc.kl1 435-439), its senders (shell.kl1
  comRead/13, listener buffer.kl1 manager/10), the PSI's handler
  (pimos_window_editor ungetb/4: insert_string into the input region,
  fep_services.md 6.2), the manual's wording (e-shell.tex 374-397).
- **Where the files live**: `--home DIR`, or a new directory per session
  under `~/pim-checkpoints/home/`, removed at the end if nothing was
  written (`demo.py` shell()). `demo.py`'s goals use a `home` inside the
  run's temp dir. Never inside the repository.
- **The tree, versions, text, wildcards, deleting**: `ref/pimm/fep_fs.py`'s
  module docstring. In short: `>a>b` is `HOME/a/b`; a file is
  `name.type.N`; text is kept as ASCII/EUC-JP when that gives the same
  JIS bytes back, else raw behind `ESC $ B`; `*` is any run of
  characters; delete moves to `.deleted/`.
- **A directory's pathname** (221) has the node in front,
  `PSI::>sys>user>pmpsi`, as a file's does. PIMOS's code expects it: the
  shell's `cd` strips what precedes `::` (shell/main/utils.kl1
  get_simpos_pathname/2) and the compiler's `!ls` lists files only when
  the answer does not begin with `>` (library/utility/fileutil.kl1
  ls_patterns/10: with `>sys>...` it printed the directory alone, which
  was row 41's symptom when tried). The manual's con/1 sample prints
  `>sys>user>me>SAMPLE` without a node (e-listener.tex); so the
  Listener's `cd`/`pwd` here print `PSI::>...`, where the sample shows
  none. The code is followed.
