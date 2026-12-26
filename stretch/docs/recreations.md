# The 7030's software: what runs, and what kind of thing each program is

2026-12-25. Three kinds, never to be confused:

* **ORIGINAL**: IBM's or a site's own program, transcribed from a printed listing
  and checked against the machine code printed beside it.
* **RECREATION**: written here in 2026 from a manual that describes the lost
  program. What the manual says is followed and cited; the rest is CHOSEN and
  listed in the program's own document. **Not IBM's code.** That a recreation
  works, or agrees with a specification written by the same reader, is not
  evidence about IBM's internals. Where IBM printed an output, that is the oracle.
* **NEW**: written here from a language's definition; not a recreation of the
  7030 version, whose internals are not documented.

All of it runs on the functional emulator (`emu/`). What has also run on the
Bluespec model is in `docs/bluespec_runs_2026-12-24.md`; **the programs marked +
have not.**

| program | kind | from | strongest evidence | document |
|---|---|---|---|---|
| MCP (March 1963) | ORIGINAL | its listing | printed code; boots and runs jobs | `boot_plan.md` |
| DCP (KA UA1) + | ORIGINAL | its listing, pp.19-154 | 4,991 rows, 0 differ; runs from its own tape | `diagnostic_system.md` |
| SSIP, UL1, UC1A + | ORIGINAL | their listings | 2,200 rows, 0 differ; run IBM's FP tests | `diagnostic_system.md` |
| CHITRAN, BI-CHI, Kolmogorov, NECKLACE, HOTFLO, IMSCAT, HAS | ORIGINAL | DTIC reports | the reports' printed output | `../decks/fortran/README.md`, `../decks/dtic/README.md` |
| STRAP II | RECREATION | C22-6729, C28-6129 | IBM's printed code and listing, C22-6678-1 p.48; assembles itself | `strap2_7030.md`, `strap2_7030_pass2.md` |
| STRAP II as an MCP job, relocation, listing + | RECREATION | the same | as above | `strap2_7030_pass2.md` |
| SMAC I and its libraries | RECREATION | J28-6128, C22-6728-1 | the MCP listing's generated code | `smac_7030.md` |
| FORTRAN IV, five phases + | RECREATION | C22-6751 (language), C22-6729 p.7 (phases) | CHITRAN's printed output. How IBM's compiler worked inside is NOT known | `fortran4_7030.md` |
| FORTRAN library, IOCS | RECREATION | C22-6751, C22-6578 | three decks' printed output | `../decks/fortran_lib/README.md` |
| BSS | RECREATION | C28-6379 | that manual's example 4 | `bss_loader_spec.md`, `fortran_jobs.md` |
| LPC (the chain) + | RECREATION | C22-6729, C22-6728-1 | none printed; the chain runs | `lpc.md` |
| UPDATE-30 and its librarian + | RECREATION | C22-6728-1 pp.228-250 | its tape boots MCP | `update30.md` |
| Restart + | RECREATION | C22-6728-1 pp.102-106 | MCP comes back equal to a tape start | `restart.md` |
| SPI I, SPI II, SPO, Symbolic Update, Tape Labeling (1401) + | RECREATION | C22-6728-1 pp.224-259 | IBM's MCP reads their tape | `p1401.md` |
| LISP 1.5 + | NEW | the LISP 1.5 Programmer's Manual | the manual's printed results; not MITRE's LISP | `lisp7030.md` |

Not recreated, and why: `docs/site_languages.md` (IVY, S2, COLASL). SMAC II:
`docs/smac2_notes.md`. The 704 and 709 simulators, BYU's SOS, Livermore's
FORTRAN and MCP extensions: no description of them is held.

To run a FORTRAN deck with nothing done on the host, from `stretch/emu` after
`cargo build --release`: `./run_job.py --no-host jobs/small.cards`.
