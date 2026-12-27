# `psi/`: QUIXOTE (IFS No.11) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). QUIXOTE Ver.III
is ICOT's deductive object-oriented database: a server in KL1 (130 modules)
that a UNIX client reaches by a socket, with its persistence manager in ESP.
Archive `docs/nonlocal/ifs/kbms-clp/pimos/quixote.tar.gz`. The run:
`../quixote.py` on `../app_link.py`; the client `../quixote_client.py`; the
sockets `../../ref/pimm/fep_socket.py`; the SIMPOS methods it lacked
`../quixote_simpos.py`; the tapes `../app_tapes/quixote*.json`; the test
`../test_quixote.py`.

**State: the session runs to its documented end; RUNS-DIFFERS in one answer
of seven.** INSTALL's build (`qxtv3.com`, 0 `!ERROR!`), `qifServer
<=window("Server")`, a client on port 5678, both sample programs, the
persistence commands of the Qmacs manual's §5.2 on SIMPOS files, then
`shutdown` in the server's window: "Finished server" (the server's README 4).

| query | printed | here |
|---|---|---|
| `cider` 1, 2, 3 (`sample/cider.qxt`) | three answers | the same |
| `cider_demo` 1, 2 (IFS No.79, the KLIC version) | two answers | the same |
| `sumo` 2 (`sample/sumo.qxt`) | `X == 大関` | the same |
| `sumo` 1 | one answer: IF 現在:花田勝.成績 == 優勝 THEN X == 大関 | that answer, **and a second**: `X == Unbound` |

The second answer comes from one rule, the fact about 花田勝 that the module
inherits: it matches the query and says nothing of 番付. Why the sample's
server left it out is not known; the server's `&yes` and `&minimal` do not
change it. No sample says which server version printed it.

| persistence command | result |
|---|---|
| set the switch to `simpos`, store `cider` twice | versions 1 and 2 |
| `ls -l` | both versions, two revisions each |
| get the text | the 27 lines sent, version 2 |
| open the stored database, ask `cider` 1 | the printed answer |
| `purge` | version 2 alone, its six files under their names |
| `mkdir`, `cd`, `pwd`, `rm_all`, `ls` | as asked |

## The client (OURS)

The held client is GNU Emacs Lisp over a C parser on X11R5. `quixote_client.py`
speaks its protocol, in process: no real network. The terms it sends are the
held C parser's own output (`quixote_terms.json`; `quixote_parser.py --check`
builds the parser with gcc and compares).

## Found in the archive

- **`rmdir` ends the server.** `qxtIF.kl1`:138 sends `rmdir/3`, `qxtQFQS.kl1`:211
  takes `rmdir/4`: a reduction failure aborts the job. Not in the session.
- **`qxtv3.com` cannot link a first build.** `pm_client` and `qifServer` each
  name the other, and PIMOS loads neither without the other. Compiled once
  more in one command (`TOGETHER`, OURS), they load.
- `qf_PM_kappaIF`, the bridge to the KAPPA database, has 25 predicates espc
  refuses. It is not reached with the switch at `simpos`.

## What it needed

- **FEP sockets** (`fep_socket.py`, OURS): 801 to 812 and a socket's getb, putb,
  flush and close, as `docs/fep_services.md` reads them from PIMOS. Self test:
  26 checks.
- **The emulators** (`ref/pimm/pimm.py`, `ref/native`; test
  `ref/pimm/ref_merger_inputs.py`), from ICOT's own VPIM source (HELD-SOURCE):
  a merger's input met with a variable goals wait on, with a waiting goal, or
  with another input; `[]` on an output already `[]`; `apply` of up to 31
  arguments (16 before).
- **`--mark-bound`** (HELD-SOURCE, VPIM): a variable bound to another keeps the
  "shared" mark of either. Without it a stream given to a merger and to a goal
  reached the merger alone, and `sumo` stopped with a false deadlock. A switch,
  off elsewhere: it changes `ref_scsi.py`'s pinned counts.
- **`--set-in-place`**: the 1.7 MB `quixote.sav` unloads within the heap.
- **SIMPOS** (`quixote_simpos.py`, INFERENCE from the program's own calls):
  `directory` `remove/4` of a directory, `remove_with_wildcard/4`,
  `rename_with_wildcard/6`; an output file's operator pool.

## Running it

    python3 psi/quixote.py install SNAP DIR           # 2 minutes: DIR/quixote.sav
    python3 psi/quixote.py live SNAP --sav DIR/quixote.sav --record TAPE --log LOG
    python3 psi/quixote.py replay psi/app_tapes/quixote.json
    python3 psi/test_quixote.py                       # 4 s, no checkpoint
    python3 tools/inject_run.py tools/injections/quixote.json
    python3 ref/pimm/ref_merger_inputs.py

`SNAP` is `ref/native`'s export of the PIMOS checkpoint (`../../MULTICORE.md`).
The live run is 133,825,607 instructions, 12 s. The injections: 14, all caught
(OBSERVED 2026-12-27).
